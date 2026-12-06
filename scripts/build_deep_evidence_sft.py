#!/usr/bin/env python3
"""Build 36 deep local-evidence SFT trajectories for the next LoRA round.

Sources are prior train-split candidate/deep-local traces only; the 60-image
regression set and prior validation/test sources stay isolated.  The actual
expert returns, original image and delivered evidence turns are preserved.
Only the target assistant turn (the turn after local evidence) is supervised.
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "sft_data/deep_evidence_sft_20261206"

from scripts.deep_evidence_targets import (  # noqa: E402
    DIRECT_CLOSE,
    FINAL_OVERALL_NOTES,
    PROVENANCE_DIRECT_CLOSE,
    TARGET_SPECS,
)
from utils.joint_verdict import (  # noqa: E402
    OVERALL_OUTPUT_SCHEMA,
    OVERALL_WHOLE_SEMANTICS,
)

CAND = "sft_data/sft_candidates_20261127/traces"
DEEP = "sft_data/sft_deep_local_20261202"
COV = DEEP + "/coverage_contrast/traces"
REG = DEEP + "/trufor_region_20261202/traces"

# class, sample_id, trace, target ("final" or "call_pim" or "custom_call")
CASES = [
    # 1. Strong evidence for editing: final local Tampered / overall Fake.
    ("strong_edited", "autosplice__54029__1__q95", f"{CAND}/forensic_sft_session_20261128_112124_54029_1.json", "final"),
    ("strong_edited", "autosplice__55310__1__q95", f"{CAND}/forensic_sft_session_20261128_112152_55310_1.json", "final"),
    ("strong_edited", "autosplice__45749__1__q95", f"{CAND}/forensic_sft_session_20261128_112152_45749_1.json", "final"),
    ("strong_edited", "autosplice__69868__0__q95", f"{CAND}/forensic_sft_session_20261128_112152_69868_0.json", "final"),
    ("strong_edited", "autosplice__48251__0__q95", f"{CAND}/forensic_sft_session_20261128_112153_48251_0.json", "final"),
    ("strong_edited", "autosplice__45914__2__q95", f"{CAND}/forensic_sft_session_20261128_112156_45914_2.json", "final"),
    ("strong_edited", "autosplice__64223__2__q95", f"{CAND}/forensic_sft_session_20261128_112156_64223_2.json", "final"),
    ("strong_edited", "autosplice__72548__1__q95", f"{CAND}/forensic_sft_session_20261128_112157_72548_1.json", "final"),
    ("strong_edited", "autosplice__40745__1__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092910_40745_1.json", "final"),
    ("strong_edited", "autosplice__48152__0__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092911_48152_0.json", "final"),
    ("strong_edited", "autosplice__56646__0__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092911_56646_0.json", "final"),
    ("strong_edited", "autosplice__71090__1__q95", f"{COV}/forensic_sft_session_20261202_145425_71090_1.json", "final"),

    # 2. Specific same-region counter-evidence: local Not / Uncertain.
    ("counter_evidence", "autosplice__51186__authentic__q95", f"{CAND}/forensic_sft_session_20261128_112153_51186.json", "final"),
    ("counter_evidence", "autosplice__65547__authentic__q95", f"{CAND}/forensic_sft_session_20261128_112153_65547.json", "final"),
    ("counter_evidence", "autosplice__40323__authentic__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092910_40323.json", "final"),
    ("counter_evidence", "autosplice__60480__authentic__q95", f"{REG}/forensic_sft_session_20261202_155117_60480.json", "final"),
    ("counter_evidence", "autosplice__41158__authentic__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092910_41158.json", "final"),
    ("counter_evidence", "autosplice__45713__authentic__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092842_45713.json", "final"),
    # Replacement for the peacock SD14 image: real AutoSplice authentic photo
    # with a high TruFor peak on the eyeglass frame / hat brim, train split and
    # outside the 60-image regression set.
    ("counter_evidence", "autosplice__67006__authentic__q95", f"{CAND}/forensic_sft_session_20261128_112155_67006.json", "final"),
    ("counter_evidence", "genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95", f"{CAND}/forensic_sft_session_20261128_112159_96d68646-b0a2-450e-ac0a-a5a1b58aa6c8.json", "final"),
    ("counter_evidence", "genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95", f"{CAND}/forensic_sft_session_20261128_112200_b3cfabea-3cae-414b-a9e7-37f421542552.json", "final"),
    ("counter_evidence", "genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95", f"{CAND}/forensic_sft_session_20261128_112200_e4ce4d06-00f7-456f-a17e-6049516d9668.json", "final"),
    ("counter_evidence", "autosplice__44608__authentic__q95", f"{REG}/forensic_sft_session_20261202_155144_44608.json", "final"),
    ("counter_evidence", "autosplice__57332__authentic__q95", f"{CAND}/forensic_sft_session_20261128_112155_57332.json", "final"),

    # 3. Still ambiguous: call PIM after a partial TruFor return, or final Uncertain.
    ("ambiguous_evidence", "autosplice__60430__1__q95", f"{COV}/forensic_sft_session_20261202_145424_60430_1.json", "call_pim"),
    ("ambiguous_evidence", "autosplice__68120__2__q95", f"{COV}/forensic_sft_session_20261202_145424_68120_2.json", "call_pim"),
    ("ambiguous_evidence", "autosplice__62150__1__q95", f"{COV}/forensic_sft_session_20261202_145425_62150_1.json", "call_pim"),
    ("ambiguous_evidence", "autosplice__56257__2__q95", f"{REG}/forensic_sft_session_20261202_155116_56257_2.json", "call_pim"),
    ("ambiguous_evidence", "autosplice__73185__1__q95", f"{REG}/forensic_sft_session_20261202_155116_73185_1.json", "call_pim"),
    ("ambiguous_evidence", "autosplice__49342__0__q95", f"{REG}/forensic_sft_session_20261202_155117_49342_0.json", "call_pim"),
    # These two traces already ended after TruFor.  Their delivered evidence is
    # enough to close directly, so they are kept as real direct-close controls;
    # the rejected scripted PIM calls are recorded in scripted_call_review.json.
    ("ambiguous_evidence", "autosplice__55749__0__q95", f"{COV}/forensic_sft_session_20261202_145425_55749_0.json", "final"),
    ("ambiguous_evidence", "autosplice__45722__1__q95", f"{REG}/forensic_sft_session_20261202_155117_45722_1.json", "final"),
    ("ambiguous_evidence", "autosplice__45883__1__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092911_45883_1.json", "final"),
    ("ambiguous_evidence", "autosplice__52769__authentic__q95", f"{CAND}/forensic_sft_session_20261128_112155_52769.json", "final"),
    ("ambiguous_evidence", "autosplice__70684__authentic__q95", f"{CAND}/forensic_sft_session_20261128_112156_70684.json", "final"),
    ("ambiguous_evidence", "autosplice__55107__0__q95", f"{REG}/forensic_sft_session_20261202_155116_55107_0.json", "final"),
]


def _load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _tool_name(token: dict) -> str | None:
    raw = str(token.get("call_id") or token.get("source") or "")
    for name in ("probe", "trufor", "pim"):
        if raw.startswith(name):
            return name
    return None


def _evidence_summary(trace: dict) -> dict:
    out = {}
    target_regions = (trace.get("final_verdict") or {}).get("suspicious_regions") or []
    fallback_bbox = (target_regions[0].get("bbox")
                     if target_regions and isinstance(target_regions[0], dict) else None)
    for token in trace.get("evidence_chain") or []:
        name = _tool_name(token)
        if not name:
            continue
        regions = token.get("candidate_regions") or []
        top = regions[0] if regions else {}
        stats = token.get("map_stats") or {}
        layout = token.get("model_image_layout") or {}
        crop = layout.get("original_crop") or {}
        artifact_bbox = crop.get("region_normalized_1000")
        out[name] = {
            "score": token.get("raw_metric"),
            "bbox": (top.get("bbox_normalized_1000")
                     or artifact_bbox or fallback_bbox),
            "mean_response": top.get("mean_response"),
            "reliability": top.get("reliability"),
            "candidate_count": len(regions),
            "anomaly_peak": stats.get("anomaly_peak"),
            "peak_normalized_1000": stats.get("anomaly_peak_normalized_1000"),
            "high_response_fraction": stats.get("high_response_fraction"),
            "confidence_mean": stats.get("confidence_mean"),
            "low_confidence_fraction": stats.get("low_confidence_fraction"),
        }
    return out


def _rel_image(path: str) -> str:
    match = re.match(r"^.*?/(dataset|sft_data|traces)/(.*)$", str(path))
    return f"{match.group(1)}/{match.group(2)}" if match else str(path)


def _truth(ground_truth: str, path: str):
    if ground_truth == "Real":
        return "Real", "Not tampered"
    if "GenImage_q95" in path:
        return "AI-generated", "Not tampered"
    if "Forged_" in path:
        return "Real", "Tampered"
    return "Real", "Tampered"


def _find_call(trace: dict, tool: str) -> int:
    for index, turn in enumerate(trace["conversations"]):
        if turn.get("from") == "gpt" and f"<call_{tool}" in turn.get("value", ""):
            return index
    raise SystemExit(f"no {tool} call in trace")


def _merge_verdict(original: dict | None, spec: dict) -> dict:
    verdict = copy.deepcopy(original or {})
    verdict.update(spec.get("updates") or {})
    # New deep schema: the model never writes this compatibility field; the
    # controller fills it from the adopted overall verdict.
    verdict.pop("whole_image_generation", None)
    verdict["report"] = spec["report"]
    verdict.pop("synthesis", None)
    if "synthesis" in spec:
        verdict["synthesis"] = spec["synthesis"]
    if "region" in spec:
        if spec["region"] is None:
            verdict["suspicious_regions"] = []
        else:
            regions = copy.deepcopy(verdict.get("suspicious_regions") or [])
            if not regions:
                regions = [{"bbox": spec["region"].get("bbox"), "evidence": []}]
            merged = dict(regions[0])
            merged.update(spec["region"])
            verdict["suspicious_regions"] = [merged] + regions[1:]
    return verdict


def _render_final(reasoning: str, verdict: dict) -> str:
    return ("<reasoning>\n" + reasoning.strip() + "\n</reasoning>\n"
            "<verdict>\n" + json.dumps(verdict, ensure_ascii=False) + "\n</verdict>")


def _strip_whole_sentences(text: str) -> str:
    """Keep local evidence sentences; drop the old whole-generation claims."""
    kept = []
    for sentence in re.split(r"(?<=[。；])", text or ""):
        if not sentence.strip():
            continue
        if re.search(r"PROBE|整图|整帧|AI-generated|whole_image", sentence):
            continue
        kept.append(sentence.strip())
    return "".join(kept)


def _overall_truth(source_whole: str, local_truth: str) -> str:
    if local_truth == "Tampered" or source_whole == "AI-generated":
        return "Fake"
    if source_whole == "Real" and local_truth == "Not tampered":
        return "Real"
    return "Uncertain"


def _final_with_note(original_verdict: dict | None, note: str,
                     fallback_reasoning: str = "",
                     local_summary: str = "") -> tuple[dict, str]:
    verdict = copy.deepcopy(original_verdict or {})
    verdict.pop("whole_image_generation", None)
    verdict["report"] = note
    reasoning = _strip_whole_sentences(fallback_reasoning)
    reasoning = (reasoning + " " + note).strip()
    synthesis = _strip_whole_sentences(local_summary)
    if not synthesis:
        synthesis = _local_summary(verdict)
    verdict["synthesis"] = (synthesis + " " + note).strip()
    return verdict, _render_final(reasoning, verdict)


def _local_summary(verdict: dict) -> str:
    local = (verdict or {}).get("local_manipulation")
    if local == "Tampered":
        return "局部专家证据和同区原图支持目标区域存在编辑。"
    if local == "Not tampered":
        return "局部专家证据未支持目标区域存在编辑。"
    return "局部证据仍不足以确认或排除编辑。"


def build_case(case):
    cls, sid, trace_path, kind = case
    trace = _load(trace_path)
    gpt_indices = [i for i, t in enumerate(trace["conversations"])
                   if t.get("from") == "gpt"]
    if kind == "final":
        target_index = gpt_indices[-1]
        conversations = trace["conversations"][:target_index + 1]
    elif kind == "call_pim":
        target_index = _find_call(trace, "pim")
        conversations = trace["conversations"][:target_index + 1]
    else:
        raise ValueError(kind)

    target_text = conversations[target_index]["value"]
    target_gpt_count = sum(1 for t in conversations[:target_index + 1]
                           if t.get("from") == "gpt")
    image_path = _rel_image(trace["image_path"])
    ground_truth = trace["ground_truth"]
    whole_truth, local_truth = _truth(ground_truth, image_path)
    summary = _evidence_summary(trace)
    from utils.parser import Parser

    spec = TARGET_SPECS.get(sid)
    target_verdict = None
    target_action = "verdict"
    target_provenance = "real_trace_target"
    if spec and spec.get("mode") == "call_pim":
        target_text = spec["call_text"]
        target_action = "call_pim"
        target_provenance = spec["provenance"]
    elif spec and spec.get("mode") == "final":
        original = Parser.parse_verdict(target_text)
        if not original:
            raise SystemExit(f"{sid}: original target is not a parseable verdict")
        target_verdict = _merge_verdict(original, spec)
        note = FINAL_OVERALL_NOTES[sid]
        target_verdict["report"] = note
        local_summary = _strip_whole_sentences(spec.get("report") or "")
        if not local_summary:
            local_summary = _local_summary(target_verdict)
        target_verdict["synthesis"] = (local_summary + " " + note).strip()
        reasoning = _strip_whole_sentences(spec["reasoning"])
        target_text = _render_final((reasoning + " " + note).strip(),
                                    target_verdict)
        target_provenance = spec["provenance"]
    else:
        original = Parser.parse_verdict(target_text)
        if not original:
            raise SystemExit(f"{sid}: target is not a parseable verdict")
        note = FINAL_OVERALL_NOTES.get(sid, "")
        if not note:
            raise SystemExit(f"{sid}: no new-schema overall note")
        reasoning = Parser.parse_reasoning(target_text) or ""
        local_summary = original.get("synthesis") or original.get("report") or ""
        target_verdict, target_text = _final_with_note(
            original, note, reasoning, local_summary)
        if sid in DIRECT_CLOSE:
            target_provenance = DIRECT_CLOSE[sid]
        else:
            target_provenance = "real_trace_target"
        target_verdict["report"] = note

    context_calls = []
    for turn in conversations[:target_index]:
        if turn.get("from") != "gpt":
            continue
        for name, _bbox in Parser.executable_calls(turn.get("value", ""),
                                                   {"probe", "trufor", "pim"}):
            context_calls.append(name)
    return {
        "sample_id": sid,
        "class": cls,
        "source_trace": trace_path,
        "source_image": image_path,
        "image_path": image_path,
        "ground_truth": ground_truth,
        # Source truth (old whole-image-generation field) and the new overall
        # truth are different: an authentic photograph with a later local edit
        # has source_whole_truth=Real but overall_truth=Fake.
        "source_whole_truth": whole_truth,
        "whole_truth": whole_truth,
        "overall_truth": _overall_truth(whole_truth, local_truth),
        "local_truth": local_truth,
        "context_calls": context_calls,
        "evidence": summary,
        "target_kind": kind,
        "target_action": target_action,
        "target_provenance": target_provenance,
        "target_revised": bool(spec),
        "output_schema": OVERALL_OUTPUT_SCHEMA,
        "whole_image_generation_semantics": OVERALL_WHOLE_SEMANTICS,
        "controller_whole_image_generation": (
            (target_verdict or {}).get("verdict")
            if target_action == "verdict" else None),
        "target_assistant_index": target_gpt_count - 1,
        "target_text": target_text,
        "target_verdict": target_verdict,
        "conversations": conversations,
    }


def main() -> int:
    if len(CASES) != 36:
        raise SystemExit(f"expected 36 cases, got {len(CASES)}")
    counts = {}
    for case in CASES:
        counts[case[0]] = counts.get(case[0], 0) + 1
    if counts != {"strong_edited": 12, "counter_evidence": 12,
                  "ambiguous_evidence": 12}:
        raise SystemExit(f"bad class counts: {counts}")
    records = [build_case(case) for case in CASES]
    OUT.mkdir(parents=True, exist_ok=True)

    review_path = OUT / "scripted_call_review.json"
    if review_path.exists():
        review = json.loads(review_path.read_text(encoding="utf-8"))
        by_sid = {row["sample_id"]: row for row in review.get("calls") or []}
        for record in records:
            if record["sample_id"] in by_sid:
                record["scripted_call_review"] = by_sid[record["sample_id"]]
    (OUT / "candidates.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    def pct(value):
        return "—" if value is None else f"{float(value) * 100:.2f}%"

    def region(name):
        item = (record.get("evidence") or {}).get(name) or {}
        if not item:
            return "—"
        value = (item.get('mean_response')
                 if item.get('mean_response') is not None else item.get('score'))
        stats = (f"peak {item.get('anomaly_peak')}, high {pct(item.get('high_response_fraction'))}, "
                 f"conf {item.get('confidence_mean')}")
        return f"{item.get('bbox')} / {value} / {stats}"

    lines = ["# Deep evidence SFT candidates (36)", "",
             "| # | class | sample | source truth | model overall | controller whole field | model local | bbox | target action | target provenance | evidence (TruFor / PIM) |",
             "|---:|---|---|---|---|---|---|---|---|---|---|"]
    for index, record in enumerate(records, 1):
        tv = record.get("target_verdict") or {}
        regions = tv.get("suspicious_regions") or []
        bbox = regions[0].get("bbox") if regions else "—"
        overall = tv.get("verdict") if tv else "—"
        local = tv.get("local_manipulation") if tv else "—"
        controller = record.get("controller_whole_image_generation") or "—"
        ctx = "→".join(record["context_calls"]) or "无"
        lines.append(f"| {index} | {record['class']} | `{record['sample_id']}` | "
                     f"{record['source_whole_truth']} | {overall} | {controller} | "
                     f"{local} | {bbox} | {record['target_action']} | "
                     f"{record['target_provenance']} | TruFor {region('trufor')} / "
                     f"PIM {region('pim')} |")
    lines += ["", "所有来源为 prior train split；60 图回归集、prior validation/test "
              "源图不在此清单。目标轮是局部专家返回后的 assistant turn，"
              "只有该轮进入 loss。新版模型目标只写总体 verdict、局部结论、定位和依据；"
              "`controller whole field` 是控制器按同一 verdict 填写的兼容字段。"
              "`source truth` 是原始拍摄/生成来源真值，和新的总体真伪是两件事。"
              "`target_provenance` 区分真实轨迹原答复、基于同一轨迹修订的答复和"
              "真实单专家直接结案；两条原拟写 PIM 调用的审核记录在 "
              "`scripted_call_review.json`。", ""]
    (OUT / "candidate_list.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "counts": counts,
                      "targets": {kind: sum(1 for r in records if r["target_kind"] == kind)
                                  for kind in ("final", "call_pim")},
                      "provenance": {kind: sum(1 for r in records
                                               if r["target_provenance"] == kind)
                                     for kind in sorted({r["target_provenance"]
                                                         for r in records})}},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
