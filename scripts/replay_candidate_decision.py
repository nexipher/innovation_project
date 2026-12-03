#!/usr/bin/env python3
"""Replay the last conclusion on fixed expert measurements.

Both arms share the same recorded evidence rounds and fixed expert
measurements.  Each turn gets only the candidates supported by the experts
returned at that point: TruFor's turn has TruFor-only candidates; the joint
package and overlap appear only on PIM's turn.  Baseline uses the c7d6e880
formal system prompt and its recorded candidate hints; modified uses the
current formal system prompt and re-sends the same candidate hints with the
current shared evidence policy.  The modified arm may receive the one allowed
policy LAST CHECK when it closes Not tampered against a strong same-region
candidate or a low-reliability hotspot; the baseline keeps the c7d6 behavior.
No expert is called again; the trace's expert returns and images are the fixed
evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from experts.pim import PIMExpert  # noqa: E402
from experts.trufor import TruForExpert  # noqa: E402
from mllm.message_builder import build_forensic_prompt  # noqa: E402
from mllm.qwen3_client import Qwen3VLClient  # noqa: E402
from state_machine.candidate_policy import (  # noqa: E402
    CANDIDATE_EVIDENCE_POLICY_CN,
)
from state_machine.candidate_regions import build_candidates  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _candidate_policy_gap,
    _normalize_measured_tool_status,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer  # noqa: E402
from utils.parser import Parser  # noqa: E402

CACHE = Path("/root/autodl-tmp/innovation_project/"
             "sft_data/deep_eval24_20261202/cache")
NO_CALL = (
    "[System:  fixed-evidence replay：不要调用工具。请直接输出 <verdict>；"
    "不要输出任何 <call_x>。]"
)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _token_from_turn(turn: dict) -> dict:
    try:
        return json.loads(turn.get("value") or "{}")
    except ValueError:
        return {}


def _status(trace: dict) -> dict:
    chain = trace.get("evidence_chain") or []
    measured = []
    for token in chain:
        measured.append({
            "tool": token.get("call_id") or token.get("source"),
            "evidence_id": token.get("evidence_id"),
        })
    failed = list((trace.get("metadata") or {}).get("failed_tools") or [])
    not_called = list((trace.get("metadata") or {}).get("untried_tools") or [])
    measured_text = "、".join(
        f"{item['tool']}({item['evidence_id']})" for item in measured) or "无"
    failed_text = "、".join(failed) or "无"
    not_called_text = "、".join(not_called) or "无"
    return {
        "measured": measured,
        "failed": failed,
        "not_called": not_called,
        "text": (f"工具状态：已测量 {measured_text}；失败 {failed_text}；"
                 f"未调用 {not_called_text}。"),
    }


def _maps(trace: dict) -> dict:
    image = cv2.imread(trace["image_path"])
    if image is None:
        raise FileNotFoundError(trace["image_path"])
    height, width = image.shape[:2]
    maps = {}
    if any(t.get("source") == "trufor_expert"
           for t in trace.get("evidence_chain") or []):
        expert = TruForExpert(
            weights_path="/root/autodl-tmp/third_party/TruFor/"
                         "pretrained_models/trufor.pth.tar",
            results_dir=str(CACHE / "trufor_raw"))
        path = expert.result_path(expert.cache_key(image))
        if os.path.exists(path):
            arrays = np.load(path)
            maps["trufor_expert"] = {
                "map": arrays["map"], "conf": arrays["conf"]}
    if any(t.get("source") == "pim_expert"
           for t in trace.get("evidence_chain") or []):
        expert = PIMExpert(results_dir=str(CACHE / "pim_raw"))
        path = expert._cache_path(expert._cache_key(image))
        if os.path.exists(path):
            maps["pim_expert"] = {
                "map": np.load(path)["map_uint8"].astype(np.float32) / 255.0,
                "conf": None}
    return maps


def _candidate_package(trace: dict) -> list[dict]:
    maps = _maps(trace)
    image = cv2.imread(trace["image_path"])
    height, width = image.shape[:2]
    evidence_ids = {
        token.get("source"): token.get("evidence_id")
        for token in trace.get("evidence_chain") or []
        if token.get("source")}
    previous = next(
        (token.get("candidate_regions")
         for token in reversed(trace.get("evidence_chain") or [])
         if token.get("candidate_regions")), [])
    return build_candidates(
        maps, height, width,
        source_labels={"trufor_expert": "trufor", "pim_expert": "pim"},
        evidence_ids=evidence_ids,
        previous=previous)


def _enriched_tokens(trace: dict) -> dict:
    """Rebuild candidates with only the experts returned by each turn.

    TruFor's evidence turn must not see PIM candidates or overlap statistics
    that did not exist yet; the joint package appears only on PIM's turn.
    """
    maps = _maps(trace)
    image = cv2.imread(trace["image_path"])
    height, width = image.shape[:2]
    evidence_ids = {
        token.get("source"): token.get("evidence_id")
        for token in trace.get("evidence_chain") or []
        if token.get("source")}
    previous = []
    seen = set()
    result = {}
    for token in trace.get("evidence_chain") or []:
        source = token.get("source")
        if source in ("trufor_expert", "pim_expert"):
            seen.add(source)
            subset = {name: payload for name, payload in maps.items()
                      if name in seen}
            candidates = build_candidates(
                subset, height, width,
                source_labels={"trufor_expert": "trufor", "pim_expert": "pim"},
                evidence_ids=evidence_ids,
                previous=previous)
            previous = candidates
            clone = dict(token)
            clone["candidate_regions"] = candidates
            result[source] = clone
    return result


def _clean_history(trace: dict, enriched: bool) -> list[dict]:
    """Return the recorded conversation, dropping only the stored conclusion.

    The final assistant turn is the old verdict; it is replaced by a fresh
    generation.  All earlier turns, including controller hints that were
    delivered with the last evidence, are part of the same history for both
    arms.  Only the evidence tokens are rebuilt so TruFor's turn cannot see
    PIM candidates that had not returned yet.
    """
    turns = trace.get("conversations") or []
    if not turns or turns[0].get("from") != "user":
        raise ValueError("trace has no opening user turn")
    end = len(turns)
    while end and turns[end - 1].get("from") == "gpt":
        end -= 1
    if not end or turns[end - 1].get("from") != "user":
        raise ValueError("trace does not end with a user prompt before the verdict")
    replacements = _enriched_tokens(trace) if enriched else {}
    history = []
    for turn in turns[:end]:
        item = {"from": turn.get("from", "user"),
                "value": turn.get("value", "")}
        if turn.get("image_paths"):
            item["image_paths"] = list(turn["image_paths"])
        if (enriched and turn.get("from") == "user"
                and item["value"].startswith("{")):
            source = _token_from_turn(turn).get("expert")
            replacement = replacements.get(source)
            if replacement is not None:
                item["value"] = EvidenceTokenizer.to_json(
                    EvidenceTokenizer.model_visible(replacement))
        history.append(item)
    return history


def _apply_current_candidate_policy(history: list[dict]) -> None:
    """Re-send the recorded candidate hint with the current shared policy.

    The baseline keeps the c7d6 hint verbatim.  The modified arm replays the
    current formal rule: the controller prepends the same local-evidence
    policy that is used after a retest and in the per-region LAST CHECK.
    """
    marker = "候选只是证据引用，不是标签。]"
    for item in history:
        value = str(item.get("value") or "")
        if not value.startswith("[System: 复核后候选核对提示："):
            continue
        head = "新增或更新候选 "
        if head not in value:
            continue
        start = value.index(head) + len(head)
        end = value.find("。若准备判", start)
        if end < 0:
            end = value.find("。证据不足", start)
        if end < 0:
            continue
        candidates = value[start:end]
        item["value"] = (
            "[System: 复核后候选核对提示：本次局部专家返回了新增或更新候选 "
            + candidates + "。" + CANDIDATE_EVIDENCE_POLICY_CN
            + " " + marker)


def _last_check_note(flagged: list[dict], modified: bool) -> str:
    parts = []
    for item in flagged:
        candidate = item["candidate"]
        sources = "/".join(str(source) for source in
                           (candidate.get("sources") or []))
        trufor = (candidate.get("per_source") or {}).get("trufor") or {}
        reliability = trufor.get("reliability")
        if modified:
            mean = trufor.get("mean_response")
            overlap = candidate.get("overlap") or {}
            parts.append(
                f"{candidate.get('candidate_id')}（bbox "
                f"{candidate.get('bbox_normalized_1000')}，来源 "
                f"{sources or '未知'}，TruFor mean "
                f"{mean if mean is not None else '不可用'}，可靠性 "
                f"{reliability if reliability is not None else '不可用'}，"
                f"PIM overlap "
                f"{overlap.get('high_response_pixels') or 0} px / IoU "
                f"{overlap.get('mask_iou') if overlap else '无'}）")
        else:
            parts.append(
                f"{candidate.get('candidate_id')}（bbox "
                f"{candidate.get('bbox_normalized_1000')}，来源 "
                f"{sources or '未知'}，可靠性 "
                f"{reliability if reliability is not None else '不可用'}）")
    if modified:
        middle = CANDIDATE_EVIDENCE_POLICY_CN
        if any(item["reason"] == "strong_same_region_evidence"
               for item in flagged):
            middle += (
                " 该候选已满足强同区条件（TruFor mean≥0.5、可靠性≥0.7、"
                "PIM 实际重叠>0）。仅指出树木、草地、天空、地形、背景或"
                "纹理等场景类别，不算具体同区反证；若不能指出一个具体可见"
                "物体、边界或文字的边界与热区吻合，按规则必须判局部 "
                "Tampered，不能判 Not tampered 或 Uncertain。")
        if any(item["reason"] == "low_reliability" for item in flagged):
            middle += (
                " 这些候选的 TruFor 同区可靠性低于 0.5，且没有可见水印/"
                "接缝解释；按规则证据不足、疑点未解，局部应为 Uncertain，"
                "不要改成 Tampered 或 Not tampered。只有能指出一个具体可见"
                "水印/接缝的边界与热区吻合时，才可判 Not tampered；手绘纹理、"
                "木纹、自然背景不算具体反证。")
    else:
        middle = ("请结合该区域的原图内容、专家响应和可用可靠性"
                  "说明排除依据；若证据不足，可保留 Uncertain；")
    return (
        "[System: LAST CHECK（深判 Not tampered 候选复核）："
        "你准备判定局部无编辑，但以下高响应候选没有得到同"
        "区域的排除依据：" + "；".join(parts) + "。" + middle
        + " 若需要补测，只输出一个 <call_x>；若仍要 Not "
        "tampered，请具体说明这些候选为何不影响局部结论。"
        "最终结论仍由你决定。]")


def _overall_consistency_note(verdict: dict) -> str | None:
    """One closing-coverage correction for a definite Fake dimension."""
    if (verdict.get("whole_image_generation") == "AI-generated"
            and verdict.get("verdict") in ("Real", "Uncertain")):
        return (
            "[System: 结案一致性复核：whole_image_generation=AI-generated，"
            "按规则总体 verdict 必须是 Fake，不能写成 Real 或 Uncertain。请"
            "保持 local_manipulation 与复核前完全一致：Uncertain 保持 Uncertain，"
            "不要改成 Tampered 或 Not tampered；Tampered 保持 Tampered；只把"
            "总体改为 Fake。若你认为整图分项本身不可靠，请把 "
            "whole_image_generation 改为 Uncertain 并在报告中说明矛盾，但不得"
            "改动局部标签。最终标签仍由你决定。]")
    if (verdict.get("local_manipulation") == "Tampered"
            and verdict.get("verdict") in ("Real", "Uncertain")):
        return (
            "[System: 结案一致性复核：local_manipulation=Tampered，按规则总体 "
            "verdict 必须是 Fake，不能写成 Real 或 Uncertain。请保持 "
            "whole_image_generation 和 local_manipulation 不变，只把总体改为 "
            "Fake；不要把局部 Tampered 改成 Uncertain 或 Not tampered。若你"
            "认为局部分项本身不可靠，请先把该分项改为 Uncertain 并在报告中"
            "说明矛盾。最终标签仍由你决定。]")
    return None


def _generate_with_retry(client: Qwen3VLClient, image_path: str,
                         history: list[dict]) -> tuple[str, list[str]]:
    raw = client.generate(image_path, history)
    attempts = [raw]
    while "<call_" in raw and len(attempts) < 2:
        history.append({"from": "gpt", "value": raw})
        history.append({"from": "user", "value": NO_CALL})
        raw = client.generate(image_path, history)
        attempts.append(raw)
    return raw, attempts


def _run_arm(client: Qwen3VLClient, trace: dict, arm: str,
             enriched: bool, system_prompt: str, status: dict) -> dict:
    client.system_prompt = system_prompt
    history = _clean_history(trace, enriched=enriched)
    if arm == "modified":
        _apply_current_candidate_policy(history)
    candidates = _candidate_package(trace)
    raw, attempts = _generate_with_retry(client, trace["image_path"], history)
    verdict = Parser.parse_verdict(raw) or {}
    last_check = None
    gap_dict = (_candidate_policy_gap(raw, candidates, verdict)
                if arm == "modified" else None)
    gap = ([{"candidate": candidate, "reason": reason["reason"]}
            for candidate, reason in zip(gap_dict["candidates"],
                                          gap_dict["reasons"])]
           if gap_dict else [])
    if gap:
        before = {
            "whole": verdict.get("whole_image_generation"),
            "local": verdict.get("local_manipulation"),
            "overall": verdict.get("verdict"),
        }
        note = _last_check_note(gap, modified=True)
        history.append({"from": "user", "value": note})
        raw2, attempts2 = _generate_with_retry(
            client, trace["image_path"], history)
        attempts += attempts2
        verdict2 = Parser.parse_verdict(raw2) or {}
        last_check = {
            "triggered": True,
            "reasons": [
                {"candidate_id": item["candidate"].get("candidate_id"),
                 "reason": item["reason"]}
                for item in gap],
            "note": note,
            "before": before,
            "after": {
                "whole": verdict2.get("whole_image_generation"),
                "local": verdict2.get("local_manipulation"),
                "overall": verdict2.get("verdict"),
            },
        }
        raw = raw2
        verdict = verdict2
    consistency_check = None
    if arm == "modified":
        note = _overall_consistency_note(verdict)
        if note:
            before = {
                "whole": verdict.get("whole_image_generation"),
                "local": verdict.get("local_manipulation"),
                "overall": verdict.get("verdict"),
            }
            history.append({"from": "user", "value": note})
            raw2, attempts2 = _generate_with_retry(
                client, trace["image_path"], history)
            attempts += attempts2
            verdict2 = Parser.parse_verdict(raw2) or {}
            consistency_check = {
                "triggered": True,
                "before": before,
                "after": {
                    "whole": verdict2.get("whole_image_generation"),
                    "local": verdict2.get("local_manipulation"),
                    "overall": verdict2.get("verdict"),
                },
                "note": note,
            }
            raw = raw2
            verdict = verdict2
    measured_tools = [item["tool"] for item in status["measured"]]
    report, report_fixes = _normalize_measured_tool_status(
        str(verdict.get("report") or ""), measured_tools)
    synthesis, synthesis_fixes = _normalize_measured_tool_status(
        str(verdict.get("synthesis") or ""), measured_tools)
    if report:
        verdict["report"] = status["text"] + " " + report
    else:
        verdict["report"] = status["text"]
    if "synthesis" in verdict:
        verdict["synthesis"] = synthesis
    verdict["tool_status"] = status
    verdict["tool_status_corrections"] = report_fixes + synthesis_fixes
    return {
        "sample_id": trace.get("id") or trace.get("image_path"),
        "image_path": trace["image_path"],
        "truth": trace.get("ground_truth"),
        "arm": arm,
        "raw": raw,
        "attempts": attempts,
        "parsed": verdict,
        "calls_written": [name for name, _ in Parser.executable_calls(raw)],
        "status": status,
        **({"last_check": last_check} if last_check else {}),
        **({"consistency_check": consistency_check}
           if consistency_check else {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline-prompt-file", type=Path, default=None,
                        help="formal prompt text for the c7d6 baseline arm")
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault(
        "PIM_WEIGHTS",
        "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")

    cases = _load(Path(args.selection))["cases"]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    baseline_file = (args.baseline_prompt_file.read_text(encoding="utf-8")
                     if args.baseline_prompt_file else None)
    new_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep", first_look=False)
    client = Qwen3VLClient(
        system_prompt=new_prompt, inference_mode="non-thinking",
        do_sample=False, temperature=0.0, max_new_tokens=1024,
        local_files_only=True)
    records = {"baseline": [], "modified": []}
    for index, case in enumerate(cases, 1):
        trace = _load(ROOT / case["trace"])
        baseline_prompt = (baseline_file
                           or (trace.get("metadata", {}).get("system_prompt")
                               or {}).get("text")
                           or new_prompt)
        status = _status(trace)
        for arm, enriched, prompt in (
                ("baseline", True, baseline_prompt),
                ("modified", True, new_prompt)):
            record = _run_arm(client, trace, arm, enriched, prompt, status)
            record["sample_id"] = case["sample_id"]
            records[arm].append(record)
            v = record["parsed"]
            print(f"[{index}/{len(cases)} {arm}] {case['sample_id']} "
                  f"whole={v.get('whole_image_generation')} "
                  f"local={v.get('local_manipulation')} "
                  f"overall={v.get('verdict')} "
                  f"calls={record['calls_written']}",
                  flush=True)
    for arm in ("baseline", "modified"):
        (out / f"{arm}.json").write_text(
            json.dumps(records[arm], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "candidate_decision_replay/1",
        "baseline": "c7d6e880",
        "baseline_prompt": (str(args.baseline_prompt_file)
                            if args.baseline_prompt_file else "trace"),
        **({"baseline_prompt_sha256": hashlib.sha256(
                baseline_file.encode("utf-8")).hexdigest(),
            "baseline_prompt_chars": len(baseline_file)}
           if baseline_file else {}),
        "modified_prompt_sha256": hashlib.sha256(
            new_prompt.encode("utf-8")).hexdigest(),
        "modified_prompt_chars": len(new_prompt),
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "cases": len(cases),
        "experts_rerun": False,
        "candidate_package": ("per-turn per_source/overlap rebuilt for both "
                              "arms from fixed maps"),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
