#!/usr/bin/env python3
"""Replay the last conclusion on fixed expert measurements.

Baseline uses the e517167e system prompt and the recorded candidate package.
Modified uses the enriched per-source/overlap candidate package, the new
candidate-evidence rule, and the controller-generated tool status.  No expert
is called again; the trace's expert returns and images are the fixed evidence.
"""

from __future__ import annotations

import argparse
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
from state_machine.candidate_regions import build_candidates  # noqa: E402
from state_machine.controller import _normalize_measured_tool_status  # noqa: E402
from state_machine.evidence_tokenizer import EvidenceTokenizer  # noqa: E402
from utils.parser import Parser  # noqa: E402

CACHE = Path("/root/autodl-tmp/innovation_project/"
             "sft_data/deep_eval24_20261202/cache")
CONCLUDE = (
    "[System: 同一组专家测量已固定，本轮不再调用任何专家。请只基于已收到的"
    "原始图、证据 token 和图像直接输出一个 <verdict>；不要输出 <call_x>，"
    "也不要改写或补造专家分数。]"
)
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
    candidates = _candidate_package(trace)
    result = {}
    for token in trace.get("evidence_chain") or []:
        if token.get("source") in ("trufor_expert", "pim_expert"):
            clone = dict(token)
            clone["candidate_regions"] = candidates
            result[token.get("source")] = clone
    return result


def _clean_history(trace: dict, enriched: bool) -> list[dict]:
    turns = trace.get("conversations") or []
    if not turns or turns[0].get("from") != "user":
        raise ValueError("trace has no opening user turn")
    indices = {0}
    seen = set()
    replacements = _enriched_tokens(trace) if enriched else {}
    for index, turn in enumerate(turns):
        if turn.get("from") != "user":
            continue
        token = _token_from_turn(turn)
        source = token.get("expert")
        if not source or source in seen:
            continue
        seen.add(source)
        if index and turns[index - 1].get("from") == "gpt":
            indices.add(index - 1)
        indices.add(index)
        if (index + 1 < len(turns)
                and turns[index + 1].get("from") == "user"
                and str(turns[index + 1].get("value", "")).startswith(
                    "[System: 本会话状态")):
            indices.add(index + 1)
    history = []
    for index in sorted(indices):
        turn = turns[index]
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


def _modified_instruction(status: dict) -> str:
    return (
        "[System: 固定证据复验：专家测量和工具结果已经固定，本轮不再调用任何"
        "专家。" + status["text"] +
        " 请按候选证据决策规则，为每个 material 候选写一行 "
        "`cX=支持编辑|可解释|仍存疑`，引用 candidate_id 和 per_source/overlap "
        "的实际数值，再输出 <verdict>。输出前必须检查："
        "(1) whole_image_generation=AI-generated 时 verdict 必须是 Fake，"
        "不能因局部 Not/Uncertain 改成 Real；"
        "(2) TruFor 同区可靠性 <0.5 且热点没有具体原图结构解释时，"
        "local_manipulation 必须是 Uncertain，不能写 Not tampered；"
        "(3) TruFor mean>=0.5、同区 reliability>=0.7 且存在真实 "
        "TruFor/PIM overlap 时，候选是正向局部证据，不能选 Not tampered "
        "（除非它正好是可见的非内容水印），只能 Tampered 或 Uncertain；"
        "高可靠响应不能被一句“看起来自然”否决。"
        "不要输出 <call_x>；不要改写专家数值；不要再复述工具调用状态，"
        "控制器状态已给出。]"
    )


def _run_arm(client: Qwen3VLClient, trace: dict, arm: str,
             enriched: bool, system_prompt: str, status: dict) -> dict:
    client.system_prompt = system_prompt
    history = _clean_history(trace, enriched=enriched)
    history.append({
        "from": "user",
        "value": (_modified_instruction(status) if arm == "modified"
                  else CONCLUDE),
    })
    raw = client.generate(trace["image_path"], history)
    attempts = [raw]
    for _ in range(1):
        if "<call_" not in raw:
            break
        history.append({"from": "gpt", "value": raw})
        history.append({"from": "user", "value": NO_CALL})
        raw = client.generate(trace["image_path"], history)
        attempts.append(raw)
    verdict = Parser.parse_verdict(raw) or {}
    if arm == "modified":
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
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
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
    new_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep", first_look=False)
    client = Qwen3VLClient(
        system_prompt=new_prompt, inference_mode="non-thinking",
        do_sample=False, temperature=0.0, max_new_tokens=1024,
        local_files_only=True)
    records = {"baseline": [], "modified": []}
    for index, case in enumerate(cases, 1):
        trace = _load(ROOT / case["trace"])
        baseline_prompt = (trace.get("metadata", {}).get("system_prompt")
                           or {}).get("text") or new_prompt
        status = _status(trace)
        for arm, enriched, prompt in (
                ("baseline", False, baseline_prompt),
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
        "baseline": "e517167e",
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "cases": len(cases),
        "experts_rerun": False,
        "candidate_package": "modified per_source/overlap for modified arm",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
