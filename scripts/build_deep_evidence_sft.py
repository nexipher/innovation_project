#!/usr/bin/env python3
"""Build 36 deep local-evidence SFT trajectories for the next LoRA round.

Sources are prior train-split candidate/deep-local traces only; the 60-image
regression set and prior validation/test sources stay isolated.  The actual
expert returns, original image and delivered evidence turns are preserved.
Only the target assistant turn (the turn after local evidence) is supervised.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "sft_data/deep_evidence_sft_20261206"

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
    ("counter_evidence", "genimage__SD14__084_sdv4_00020__q95", f"{DEEP}/traces/forensic_sft_session_20261202_092909_084_sdv4_00020.json", "final"),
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
    ("ambiguous_evidence", "autosplice__55749__0__q95", f"{COV}/forensic_sft_session_20261202_145425_55749_0.json", "custom_call"),
    ("ambiguous_evidence", "autosplice__45722__1__q95", f"{REG}/forensic_sft_session_20261202_155117_45722_1.json", "custom_call"),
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
        out[name] = {
            "score": token.get("raw_metric"),
            "bbox": top.get("bbox_normalized_1000", fallback_bbox),
            "mean_response": top.get("mean_response"),
            "reliability": top.get("reliability"),
            "candidate_count": len(regions),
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


def _custom_pim_call(trace: dict) -> str:
    summary = _evidence_summary(trace)
    tf = summary.get("trufor") or {}
    bbox = tf.get("bbox") or [0, 0, 1000, 1000]
    mean = tf.get("mean_response")
    rel = tf.get("reliability")
    return (
        "<planning>\n"
        f"Suspected Region: {bbox}\n"
        "Visual Observation: 目前只有局部专家返回的高响应候选，热区覆盖与内容边界仍需同区第二证据核对。\n"
        f"Suspected Anomalies: TruFor 在 {bbox} 的 mean_response={mean}，"
        f"reliability={rel}；当前覆盖/可靠性不足以单独支持 Tampered，也不能据此排除编辑。\n"
        "Tool Target & Hypothesis: <call_pim></call_pim> —— 请 PIM 对同一区域补一次热图证据，"
        "用于判断该响应是内容边界还是局部编辑。\n"
        "</planning>\n<call_pim></call_pim>"
    )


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
    elif kind == "custom_call":
        # Keep evidence up to the last user turn before the final answer, then
        # add one explicit PIM call as the supervised target.
        target_index = gpt_indices[-1]
        prefix = trace["conversations"][:target_index]
        while prefix and prefix[-1].get("from") != "user":
            prefix.pop()
        target = {"from": "gpt", "value": _custom_pim_call(trace)}
        conversations = prefix + [target]
        target_index = len(conversations) - 1
    else:
        raise ValueError(kind)

    target_text = conversations[target_index]["value"]
    target_gpt_count = sum(1 for t in conversations[:target_index + 1]
                           if t.get("from") == "gpt")
    image_path = _rel_image(trace["image_path"])
    ground_truth = trace["ground_truth"]
    whole_truth, local_truth = _truth(ground_truth, image_path)
    summary = _evidence_summary(trace)
    target_verdict = None
    target_action = "verdict"
    if kind != "call_pim" and kind != "custom_call":
        from utils.parser import Parser
        target_verdict = Parser.parse_verdict(target_text)
        if not target_verdict:
            raise SystemExit(f"{sid}: target is not a parseable verdict")
    else:
        target_action = "call_pim"
    from utils.parser import Parser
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
        "whole_truth": whole_truth,
        "local_truth": local_truth,
        "context_calls": context_calls,
        "evidence": summary,
        "target_kind": kind,
        "target_action": target_action,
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
    (OUT / "candidates.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = ["# Deep evidence SFT candidates (36)", "",
             "| # | class | sample | source | context calls | TruFor bbox / score-or-mean / reliability | PIM bbox / score-or-mean / reliability | target | conclusion |",
             "|---:|---|---|---|---|---|---|---|---|"]
    for index, record in enumerate(records, 1):
        tv = record.get("target_verdict") or {}
        target = (f"verdict {tv.get('verdict')}/{tv.get('whole_image_generation')}/"
                  f"{tv.get('local_manipulation')}" if tv else "call PIM")
        ctx = "→".join(record["context_calls"]) or "无"
        def region(name):
            item = (record.get("evidence") or {}).get(name) or {}
            if not item:
                return "—"
            value = (item.get('mean_response')
                     if item.get('mean_response') is not None else item.get('score'))
            return f"{item.get('bbox')} / {value} / {item.get('reliability')}"
        lines.append(f"| {index} | {record['class']} | `{record['sample_id']}` | "
                     f"`{record['source_trace']}` | {ctx} | {region('trufor')} | "
                     f"{region('pim')} | {record['target_action']} | {target} |")
    lines += ["", "所有来源为 prior train split；60 图回归集、prior validation/test "
              "源图不在此清单。目标轮是局部专家返回后的 assistant turn，"
              "只有该轮进入 loss。", ""]
    (OUT / "candidate_list.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "counts": counts,
                      "targets": {kind: sum(1 for r in records if r["target_kind"] == kind)
                                  for kind in ("final", "call_pim", "custom_call")}},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
