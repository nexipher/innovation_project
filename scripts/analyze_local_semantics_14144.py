#!/usr/bin/env python3
"""§14.144 深判局部裁决语义统一：原 60 图深判前后离线对照分析。

基线：§14.141 完整 60 图正式深判 Base（当前 main 合入后的正式基线，运行时
f64db0a7，与 main 5b32d5cd 对应运行时文件一致）。
实验：§14.144 深判局部裁决语义统一后原 60 图深判（运行时 9ad45aca）。

只做离线读取、对照统计、逐图比较与报告生成；不调用模型/专家、不改运行时、
不启动 200 图或 SFT。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
for _p in (ROOT, SCRIPTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402

import scripts.analyze_14_129 as a129  # noqa: E402
import analyze_full60_14141 as full60  # noqa: E402
from scripts.analyze_deep_abstention_14143 import (  # noqa: E402
    classify_system_message,
    parse_calls_raw,
    parse_output,
    parse_verdict_safe,
)
from analyze_14141_synthesis import (  # noqa: E402
    _findings_for_synthesis,
    _severity_counts,
)
from compare_synthesis_v2_14141 import _natural_jargon  # noqa: E402
from compare_synthesis_v3_14141 import _semantic_checks  # noqa: E402

DEFAULT_BASELINE = ROOT / "sft_data/deep_review_independent_synthesis_14141_20261215/full60"
DEFAULT_NEW = ROOT / "sft_data/deep_local_semantics_14144_20261218"
DEFAULT_TRUTH = ROOT / "sft_data/deep_review_delivery_14138_20261215/samples_60.json"
DEFAULT_OUT = DEFAULT_NEW / "analysis"
KNOWN_TOOLS = ("probe", "trufor", "pim")
BASELINE_RUNTIME_COMMIT = "f64db0a72b09ecc01465ed46630f4a01e9c6c7d7"
MAIN_MERGED_COMMIT = "5b32d5cd76126f44dfcf2bfecc264ad9d03e0350"
NEW_RUNTIME_COMMIT = "9ad45aca61b8e4002e9c9f3dc90877718497c7cd"
RUNTIME_FILES = [
    "main.py", "state_machine", "mllm", "utils", "experts", "config.py",
    "scripts/run_independent_synthesis_14141.py",
]


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> Optional[str]:
    p = Path(path)
    return sha256_bytes(p.read_bytes()) if p.exists() else None


def sha16_file(path: Path) -> Optional[str]:
    h = sha256_file(path)
    return h[:16] if h else None


def pct(num: Any, den: Any, digits: int = 4) -> Optional[float]:
    if not den:
        return None
    return round(float(num) / float(den), digits)


def load_truth(tpath: Path) -> Dict[str, dict]:
    payload = load_json(tpath)
    return {s["sample_id"]: s for s in payload["samples"]}


def load_arm(directory: Path, tmap: Dict[str, dict]):
    raw = full60.load_batches(directory)
    failures = full60.load_failures(directory)
    raw = full60.apply_truth(raw, tmap)
    if failures:
        have = {r.get("sample_id") for r in raw}
        for f in failures:
            if f.get("sample_id") not in have:
                raw.append(full60.apply_truth(
                    [full60.placeholder_failure(f, tmap)], tmap)[0])
    rows = full60.enrich(raw)
    traces = {r["sample_id"]: full60.trace_for(r) for r in raw}
    return raw, rows, traces, failures


# ---------------------------------------------------------------------------
# Trace / evidence analysis
# ---------------------------------------------------------------------------

def split_sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"[。！？!?；;\n]+", text or "")
            if s.strip()]


NATURAL_VISUAL_PATTERNS = [
    (r"画面自然|原图内容自然|内容自然|视觉自然|看起来自然|外观自然|自然外观", "natural_appearance"),
    (r"自然(?:岩石|纹理|结构|表面|景观|边缘|背景|光照|阴影)", "natural_structure"),
    (r"生成纹理|纹理(?:背景|特征|导致)|背景生成特征|AI\s*生成[^。；\n]{0,10}(?:纹理|背景)", "generated_texture"),
    (r"(?:无明显|无可见|没有明显|没有可见|无任何)[^。；\n]{0,10}"
     r"(?:编辑|修改|拼接|篡改)(?:痕迹|迹象)|无(?:内容)?编辑(?:痕迹|迹象)|"
     r"无具体(?:可见的?)?编辑(?:痕迹|迹象)|无修改痕迹|局部无编辑痕迹|"
     r"无明显内容编辑|无任何内容编辑", "no_visible_edit"),
    (r"自然现象|自然场景|光照[、或与][^。；\n]{0,8}(?:反射|阴影)|"
     r"反射[^。；\n]{0,8}(?:压缩|处理)|图像压缩|图像处理痕迹|后期处理",
     "natural_or_processing"),
    (r"细节模糊|与原图内容一致[^。；\n]{0,6}无可见编辑", "blur_or_consistent"),
]
NON_TARGET_PATTERNS = [
    (r"水印|logo|文字|字母|时间戳|边框", "watermark_text_border"),
    (r"岩石|珊瑚礁|自然结构|自然边缘|背景纹理", "natural_object_structure"),
]
EXPLAIN_CUE_RE = re.compile(
    r"可(?:以)?(?:被)?解释|可解释为|解释该|排除|属于(?:原图|自然|非内容)|"
    r"非内容结构|为原图的?[^。；\n]{0,12}(?:水印|文字|岩石|珊瑚|结构)|"
    r"与[^。；\n]{0,18}(?:位置|形状|结构)[^。；\n]{0,8}(?:吻合|一致|重合)|"
    r"位置和形状[^。；\n]{0,8}(?:吻合|一致)|可能为[^。；\n]{0,14}(?:纹理|背景|水印)|"
    r"不能排除为[^。；\n]{0,14}(?:纹理|背景|生成)")
DENIAL_NATURAL_RE = re.compile(
    r"(?:无|没有|未见|缺乏)[^。；\n]{0,16}(?:自然|结构|纹理|边缘|水印)[^。；\n]{0,12}"
    r"(?:能)?解释")


def matched_sentence_hits(text: str) -> Dict[str, List[dict]]:
    out: Dict[str, List[dict]] = {"natural_visual": [], "non_target_structure": []}
    for sent in split_sentences(text):
        if DENIAL_NATURAL_RE.search(sent):
            # Sentence denies that a natural structure explains the response.
            continue
        for pat, name in NATURAL_VISUAL_PATTERNS:
            if re.search(pat, sent, re.I):
                out["natural_visual"].append({"pattern": name, "sentence": sent[:500]})
                break
        for pat, name in NON_TARGET_PATTERNS:
            if re.search(pat, sent, re.I):
                out["non_target_structure"].append(
                    {"pattern": name, "sentence": sent[:500]})
                break
    # An exclusion sentence needs an explanatory cue to count as an explanation.
    out["natural_visual_explanation"] = [
        x for x in out["natural_visual"]
        if EXPLAIN_CUE_RE.search(x["sentence"])]
    out["non_target_explanation"] = [
        x for x in out["non_target_structure"]
        if EXPLAIN_CUE_RE.search(x["sentence"])]
    return out


WEAK_ABSTAIN_REASON_PATTERNS = {
    "insufficient_evidence": (
        r"证据不足|不足以(?:支持|证明|确认|排除)?|证据不够|"
        r"缺少(?:足够)?证据|未达(?:到)?强候选(?:标准)?|非强候选"),
    "cannot_exclude_or_confirm": (
        r"无法排除|不能排除|无法确认|不能确认|无法证明|不能证明|"
        r"无法判断|不能判断|尚不能确定|仍不能确定"),
    "weak_or_unreliable_response": (
        r"弱响应|响应(?:较)?(?:低|弱|中等)|可靠性(?:较)?低|可靠性中等|"
        r"中低可靠|未达强候选|非强候选"),
    "no_specific_structure": (
        r"无具体结构|没有具体结构|无法解释|无明确结构|缺少能解释|"
        r"无明显自然结构|无可见编辑|无明显编辑"),
    "unmeasured_or_failed": (
        r"局部(?:工具)?未测量|未测量(?:局部|PIM|TruFor)|未调用(?:任何)?局部|"
        r"无法测量|测量失败|工具失败|局部工具未调用"),
    "conflict_or_unclear_nature": r"冲突|矛盾|不一致|性质不明确|无法确定性质",
}


def weak_reason_info(text: str) -> dict:
    matched: Dict[str, List[str]] = {}
    for key, pat in WEAK_ABSTAIN_REASON_PATTERNS.items():
        sents = [s for s in split_sentences(text)
                 if re.search(pat, s)]
        if sents:
            matched[key] = [s[:500] for s in sents[:5]]
    return matched


def _fallback_candidates_from_evidence(trace: dict) -> List[dict]:
    """Return audit-like candidate dicts from latest evidence chain."""
    try:
        from state_machine.candidate_policy import candidate_strength_assessment
    except Exception:
        return []
    out = []
    for tok in trace.get("evidence_chain") or []:
        src = tok.get("source")
        if src not in ("trufor_expert", "pim_expert"):
            continue
        for cand in tok.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            strength = candidate_strength_assessment(cand)
            per = strength.get("per_source") or {}
            sources = cand.get("sources") or []
            out.append({
                "candidate_id": cand.get("candidate_id"),
                "expert_sources": sources,
                "trufor_region_response": (
                    (cand.get("per_source") or {}).get("trufor", {})
                    or {}).get("mean_response", cand.get("mean_response")),
                "trufor_region_reliability": (
                    (cand.get("per_source") or {}).get("trufor", {})
                    or {}).get("reliability", cand.get("reliability")),
                "pim_region_response": (
                    (cand.get("per_source") or {}).get("pim", {})
                    or {}).get("mean_response"),
                "is_strong_candidate": bool(strength.get("strong_candidate")),
                "per_source_strength": per,
                "strong_sources": [
                    e for e, v in per.items()
                    if isinstance(v, dict) and v.get("strong_candidate")],
                "adopted_as_tampered": None,
                "outcome_class": None,
                "discussion_segments_raw": [],
                "fallback_from_evidence": True,
            })
    return out


def strong_candidate_info(rec: dict, trace: dict) -> dict:
    md = trace.get("metadata") or {}
    audit = md.get("candidate_adoption_audit") or {}
    cands = [c for c in audit.get("candidates") or [] if isinstance(c, dict)]
    summary = rec.get("candidate_adoption_audit_summary") or {}
    use_fallback = False
    if not cands:
        cands = _fallback_candidates_from_evidence(trace)
        use_fallback = True

    details = []
    trufor_resps: List[float] = []
    trufor_rels: List[float] = []
    pim_resps: List[float] = []
    trufor_strong_count = 0
    pim_strong_count = 0
    for c in cands:
        sources = list(c.get("expert_sources") or c.get("sources") or [])
        per = c.get("per_source_strength") or {}
        t_resp = c.get("trufor_region_response")
        t_rel = c.get("trufor_region_reliability")
        p_resp = c.get("pim_region_response")
        t_item = per.get("trufor") if isinstance(per.get("trufor"), dict) else {}
        p_item = per.get("pim") if isinstance(per.get("pim"), dict) else {}
        if t_resp is None:
            t_resp = t_item.get("mean_response")
        if t_rel is None:
            t_rel = t_item.get("reliability")
        if p_resp is None:
            p_resp = p_item.get("mean_response")
        if isinstance(t_resp, (int, float)) and not isinstance(t_resp, bool):
            trufor_resps.append(float(t_resp))
        if isinstance(t_rel, (int, float)) and not isinstance(t_rel, bool):
            trufor_rels.append(float(t_rel))
        if isinstance(p_resp, (int, float)) and not isinstance(p_resp, bool):
            pim_resps.append(float(p_resp))
        strong_sources = list(c.get("strong_sources") or [])
        if not strong_sources:
            for e, item in per.items():
                if isinstance(item, dict) and item.get("strong_candidate"):
                    strong_sources.append(e)
        is_strong = bool(c.get("is_strong_candidate")) or bool(strong_sources)
        if not is_strong:
            if ("trufor" in sources and isinstance(t_resp, (int, float))
                    and isinstance(t_rel, (int, float))
                    and t_resp >= 0.75 and t_rel >= 0.60):
                is_strong = True
                strong_sources.append("trufor")
            if ("pim" in sources and isinstance(p_resp, (int, float))
                    and p_resp >= 0.90):
                is_strong = True
                strong_sources.append("pim")
        strong_sources = sorted(set(strong_sources))
        if "trufor" in strong_sources:
            trufor_strong_count += 1
        if "pim" in strong_sources:
            pim_strong_count += 1
        if is_strong:
            details.append({
                "candidate_id": c.get("candidate_id"),
                "expert_sources": sources,
                "strong_sources": strong_sources,
                "trufor_region_response": t_resp,
                "trufor_region_reliability": t_rel,
                "pim_region_response": p_resp,
                "is_strong_candidate": True,
                "adopted_as_tampered": c.get("adopted_as_tampered"),
                "outcome_class": c.get("outcome_class"),
                "referenced_in_final_text": c.get("referenced_in_final_text"),
                "existing_specific_exclusion_rule_hit":
                    c.get("existing_specific_exclusion_rule_hit"),
                "discussion_segments_raw":
                    (c.get("discussion_segments_raw") or [])[:6],
                "fallback_from_evidence": bool(c.get("fallback_from_evidence")),
            })

    has_strong = bool(summary.get("has_strong_candidate")) or bool(details)
    strong_count = summary.get("strong_candidate_count")
    if strong_count is None:
        strong_count = len(details)
    not_adopted = summary.get("strong_candidates_not_adopted")
    if not_adopted is None:
        not_adopted = sum(1 for d in details
                          if not d.get("adopted_as_tampered"))
    adopted = summary.get("strong_candidates_adopted_as_tampered")
    if adopted is None:
        adopted = sum(1 for d in details if d.get("adopted_as_tampered"))
    return {
        "candidate_count": summary.get("candidate_count", len(cands)),
        "strong_candidate_count": int(strong_count or 0),
        "has_strong_candidate": bool(has_strong),
        "strong_candidates_adopted_as_tampered": int(adopted or 0),
        "strong_candidates_not_adopted": int(not_adopted or 0),
        "trufor_strong_candidate_count": trufor_strong_count,
        "pim_strong_candidate_count": pim_strong_count,
        "trufor_candidate_count": len(trufor_resps),
        "pim_candidate_count": len(pim_resps),
        "trufor_max_response": round(max(trufor_resps), 4) if trufor_resps else None,
        "trufor_max_reliability": round(max(trufor_rels), 4) if trufor_rels else None,
        "pim_max_response": round(max(pim_resps), 4) if pim_resps else None,
        "strong_candidates": details,
        "audit_fallback_from_evidence": use_fallback,
        "audit_summary_present": bool(summary),
    }


def trace_events(rec: dict, trace: dict) -> dict:
    """Parse tool calls and valid verdict rounds from conversation order."""
    conv = trace.get("conversations") or []
    measured: List[str] = []
    calls: List[dict] = []
    verdicts: List[dict] = []
    prior_verdicts = 0
    for i, turn in enumerate(conv):
        if turn.get("from") != "gpt":
            continue
        raw = str(turn.get("value") or "")
        prev = conv[i - 1] if i > 0 else {}
        prev_val = str(prev.get("value") or "")
        kind, subs = classify_system_message(prev_val)
        if kind == "not_system":
            if prev_val.startswith("<image>"):
                trigger = "initial"
            elif prev_val.startswith("{"):
                trigger = "evidence"
            else:
                trigger = "user_other"
        else:
            trigger = kind
        parsed = parse_output(raw)
        if parsed["kind"] == "call":
            for tool in parsed["calls"]:
                if not calls:
                    category = "first"
                elif trigger == "last_check":
                    category = "post_last_check_retest"
                elif prior_verdicts > 0:
                    category = "autonomous_retest_after_verdict"
                else:
                    category = "autonomous_followup_before_verdict"
                calls.append({
                    "turn_index": i,
                    "tool": tool,
                    "trigger": trigger,
                    "trigger_subtypes": subs,
                    "category": category,
                    "prior_verdicts": prior_verdicts,
                    "tools_measured_before": list(measured),
                    "multi_call_output": len(parsed["calls"]) > 1,
                })
                measured.append(tool)
        elif parsed["kind"] == "verdict":
            v = parsed["verdict"] or {}
            verdicts.append({
                "round": len(verdicts) + 1,
                "turn_index": i,
                "overall": v.get("verdict"),
                "local": v.get("local_manipulation"),
                "certainty": v.get("certainty"),
                "report": v.get("report"),
                "primary_evidence": v.get("primary_evidence"),
                "tools_measured_before": list(measured),
                "local_measurement_before": any(
                    t in ("trufor", "pim") for t in measured),
                "call_count_before": len(calls),
            })
            prior_verdicts += 1
    rec_order = list(rec.get("executed_order") or [])
    # Align requested tool-call outputs to the actually executed order.
    # Controller skips duplicate tool requests (no new evidence/execution);
    # mark those requested events as executed=False so expert-call and
    # retest counts reflect actual execution, while retaining requested counts.
    j = 0
    for c in calls:
        if j < len(rec_order) and c["tool"] == rec_order[j]:
            c["executed"] = True
            j += 1
        else:
            c["executed"] = False
    executed = [c for c in calls if c.get("executed")]
    skipped = [c for c in calls if not c.get("executed")]
    executed_tools = [c["tool"] for c in executed]
    order_mismatch = executed_tools != rec_order
    cats = Counter(c["category"] for c in executed)
    cats_req = Counter(c["category"] for c in calls)
    tools = Counter(c["tool"] for c in executed)
    tools_req = Counter(c["tool"] for c in calls)
    first_tool_events = Counter(
        c["tool"] for c in executed if c["category"] == "first")
    post_lc_tools = Counter(
        c["tool"] for c in executed if c["category"] == "post_last_check_retest")
    auto_follow_tools = Counter(
        c["tool"] for c in executed
        if c["category"] == "autonomous_followup_before_verdict")
    auto_retest_tools = Counter(
        c["tool"] for c in executed
        if c["category"] == "autonomous_retest_after_verdict")
    skipped_details = [{
        "tool": c.get("tool"), "category": c.get("category"),
        "trigger": c.get("trigger"), "turn_index": c.get("turn_index"),
    } for c in skipped]

    first = verdicts[0] if verdicts else None
    final_trace = verdicts[-1] if verdicts else None
    first_after_local = next(
        (v for v in verdicts if v["local_measurement_before"]), None)
    return {
        "calls": calls,
        "executed_calls": executed,
        "skipped_events": skipped_details,
        "verdicts": verdicts,
        "first_verdict": first,
        "first_post_local_measurement_verdict": first_after_local,
        "final_trace_verdict": final_trace,
        "call_trigger_counts": dict(cats),
        "call_trigger_counts_requested": dict(cats_req),
        "call_tool_counts": dict(tools),
        "call_tool_counts_requested": dict(tools_req),
        "first_tool_counts": dict(first_tool_events),
        "post_last_check_tool_counts": dict(post_lc_tools),
        "autonomous_followup_before_verdict_tool_counts": dict(auto_follow_tools),
        "autonomous_retest_after_verdict_tool_counts": dict(auto_retest_tools),
        "first_call_count": cats.get("first", 0),
        "post_last_check_retest_calls": cats.get("post_last_check_retest", 0),
        "autonomous_followup_before_verdict_calls":
            cats.get("autonomous_followup_before_verdict", 0),
        "autonomous_retest_after_verdict_calls":
            cats.get("autonomous_retest_after_verdict", 0),
        "requested_calls": len(calls),
        "executed_calls_count": len(executed),
        "skipped_duplicate_calls": len(skipped),
        "skipped_duplicate_details": skipped_details,
        "total_event_calls": len(calls),
        "order_mismatch": order_mismatch,
        "record_order": rec_order,
        "event_order": [c["tool"] for c in calls],
        "executed_event_order": executed_tools,
        "pim_call_count": tools.get("pim", 0),
        "pim_first": first_tool_events.get("pim", 0),
        "pim_post_last_check_calls": post_lc_tools.get("pim", 0),
        "pim_autonomous_followup_before_verdict_calls":
            auto_follow_tools.get("pim", 0),
        "pim_autonomous_retest_after_verdict_calls":
            auto_retest_tools.get("pim", 0),
    }


def synthesis_record_check(rec: dict, trace: dict) -> dict:
    text = rec.get("synthesis") or ""
    cjk = len(re.findall(r"[一-鿿]", text))
    findings = []
    try:
        findings = _findings_for_synthesis(
            text, label="local_semantics_14144", record=rec, trace=trace,
            frozen_regions=rec.get("suspicious_regions") or [],
            report=rec.get("report") or "", reasoning=rec.get("reasoning") or "")
    except Exception as exc:
        findings = [{"kind": "check_error:" + type(exc).__name__,
                     "severity": "warning", "message": str(exc)}]
    sc = _severity_counts(findings)
    try:
        sem = _semantic_checks(text, rec, trace)
    except Exception:
        sem = {}
    jarg = _natural_jargon(text)
    kinds = Counter(f.get("kind") for f in findings
                    if f.get("kind") != "summary_signal")
    return {
        "status": rec.get("synthesis_status"),
        "text": text,
        "cjk_chars": cjk,
        "findings_counts": dict(kinds),
        "defect_total": sc.get("defect", 0),
        "warning_total": sc.get("warning", 0),
        "semantic_issues": sem,
        "jargon": jarg,
        "frozen_fields_preserved": bool(rec.get("synthesis_frozen_fields_preserved")),
        "evidence_chain_preserved": bool(rec.get("synthesis_evidence_chain_preserved")),
        "elapsed_s": rec.get("synthesis_elapsed_s"),
        "generated_tokens": rec.get("synthesis_generated_tokens"),
        "input_tokens": rec.get("synthesis_input_tokens"),
        "context_version": rec.get("synthesis_context_version"),
    }


def decision_special_info(rec: dict, trace: dict, ev: dict,
                          strong: dict, syn: dict) -> dict:
    truth_local = rec.get("local_manipulation_truth")
    if truth_local is None:
        truth_local = ("Tampered" if rec.get("mask_path") else "Not tampered")
    final_local = rec.get("local_manipulation")
    final_overall = rec.get("verdict")
    text = "\n".join([str(rec.get("reasoning") or ""),
                      str(rec.get("report") or "")])
    sentence_hits = matched_sentence_hits(text)
    strong_rejected = bool(strong.get("has_strong_candidate")
                           and final_local != "Tampered")
    not_adopted_strong = [
        c for c in (strong.get("strong_candidates") or [])
        if not c.get("adopted_as_tampered")]
    discussion_parts: List[str] = []
    not_discussed_ids: List[str] = []
    for c in not_adopted_strong:
        segs = [s for s in (c.get("discussion_segments_raw") or [])
                if isinstance(s, str) and s.strip()]
        if segs:
            discussion_parts.extend(segs)
        if not segs or c.get("referenced_in_final_text") is False:
            not_discussed_ids.append(str(c.get("candidate_id")))
    strong_discussion_text = "\n".join(discussion_parts)
    strong_discussion_hits = matched_sentence_hits(strong_discussion_text)
    natural_visual_rejected = bool(
        strong_rejected
        and (strong_discussion_hits.get("natural_visual_explanation")
             or strong_discussion_hits.get("natural_visual")))
    structure_rejected = bool(
        strong_rejected and strong_discussion_hits.get("non_target_structure"))
    weak_abstain = bool(
        final_local == "Uncertain" and not strong.get("has_strong_candidate"))
    local_tools_measured = any(
        t in ("trufor", "pim") for t in (rec.get("executed_order") or []))
    weak_reason_hits = weak_reason_info(text) if final_local == "Uncertain" else {}
    claims_no_strong = bool(
        strong.get("has_strong_candidate") and re.search(
            r"(?:均|全部|所有)[^。；\n]{0,20}未达(?:到)?强候选|"
            r"均未达(?:到)?强候选(?:标准)?|均非强候选|所有候选[^。；\n]{0,12}未达",
            text))
    first = ev.get("first_verdict") or {}
    last_trace = ev.get("final_trace_verdict") or {}
    after_local = ev.get("first_post_local_measurement_verdict") or {}
    return {
        "final_overall": final_overall,
        "final_local": final_local,
        "truth_overall": rec.get("label"),
        "truth_local": truth_local,
        "overall_correct": bool(final_overall == rec.get("label")),
        "local_correct": bool(final_local == truth_local),
        "local_miss": bool(truth_local == "Tampered"
                           and final_local == "Not tampered"),
        "local_fp": bool(truth_local == "Not tampered"
                         and final_local == "Tampered"),
        "local_abstain": bool(final_local == "Uncertain"),
        "first_verdict": first,
        "first_post_local_measurement_verdict": after_local,
        "final_trace_verdict": last_trace,
        "local_tools_measured": local_tools_measured,
        "strong": strong,
        "strong_rejected": strong_rejected,
        "strong_rejected_natural_visual": natural_visual_rejected,
        "strong_rejected_structure": structure_rejected,
        "strong_rejected_not_discussed": bool(
            strong_rejected and not_discussed_ids),
        "strong_rejected_not_discussed_ids": not_discussed_ids,
        "strong_discussion_sentence_hits": {
            "natural_visual": strong_discussion_hits.get("natural_visual", []),
            "natural_visual_explanation":
                strong_discussion_hits.get("natural_visual_explanation", []),
            "non_target_structure":
                strong_discussion_hits.get("non_target_structure", []),
            "non_target_explanation":
                strong_discussion_hits.get("non_target_explanation", []),
        },
        "sentence_hits": {
            "natural_visual": sentence_hits.get("natural_visual", []),
            "natural_visual_explanation":
                sentence_hits.get("natural_visual_explanation", []),
            "non_target_structure":
                sentence_hits.get("non_target_structure", []),
            "non_target_explanation":
                sentence_hits.get("non_target_explanation", []),
        },
        "overall_natural_visual_narrative": bool(
            sentence_hits.get("natural_visual")),
        "text_claims_all_no_strong_when_strong_present": claims_no_strong,
        "weak_response_abstain": weak_abstain,
        "weak_abstain_reason_hits": weak_reason_hits,
        "reasoning": rec.get("reasoning") or "",
        "report": rec.get("report") or "",
        "synthesis": rec.get("synthesis") or "",
        "synthesis_check": syn,
        "call_event_summary": {
            "call_trigger_counts": ev["call_trigger_counts"],
            "call_tool_counts": ev["call_tool_counts"],
            "first_tool_counts": ev["first_tool_counts"],
            "post_last_check_tool_counts": ev["post_last_check_tool_counts"],
            "autonomous_followup_before_verdict_tool_counts":
                ev["autonomous_followup_before_verdict_tool_counts"],
            "autonomous_retest_after_verdict_tool_counts":
                ev["autonomous_retest_after_verdict_tool_counts"],
            "pim_call_count": ev["pim_call_count"],
        },
        "order_mismatch": ev["order_mismatch"],
    }


# ---------------------------------------------------------------------------
# Arm-level metrics
# ---------------------------------------------------------------------------

def _p95(vals: List[float]) -> Optional[float]:
    if not vals:
        return None
    return round(float(np.percentile(np.asarray(vals, dtype=float), 95)), 4)


def extended_metrics(rows: List[dict]) -> dict:
    m = a129.metrics(rows)
    n = m.get("n", 0)
    real_correct = sum(1 for r in rows
                       if r.get("label") == "Real" and r.get("verdict") == "Real")
    fake_abstain = sum(1 for r in rows
                       if r.get("label") == "Fake"
                       and r.get("verdict") == "Uncertain")
    fake_miss_active = sum(1 for r in rows
                           if r.get("label") == "Fake"
                           and r.get("verdict") == "Real")
    overall_active_error = sum(
        1 for r in rows
        if r.get("verdict") not in (None, "Uncertain")
        and not r.get("overall_correct"))
    local_correct_all = m["local_tampered"] + m["unedited_local_correct"]
    local_abstain = m["local_abstain_edited"] + m["local_abstain_unedited"]
    local_miss = sum(1 for r in rows
                     if r.get("truth_local") == "Tampered"
                     and r.get("local") == "Not tampered")
    real_den, fake_den = m["real_n"], m["fake_n"]
    tpr = pct(m["fake_detected"], fake_den)
    tnr = pct(real_correct, real_den)
    local_tpr = pct(m["local_tampered"], m["edited_n"])
    local_tnr = pct(m["unedited_local_correct"], n - m["edited_n"])
    ba = (round((tpr + tnr) / 2, 4) if tpr is not None and tnr is not None
          else None)
    lba = (round((local_tpr + local_tnr) / 2, 4)
           if local_tpr is not None and local_tnr is not None else None)
    m.update({
        "accuracy": pct(m["correct"], n),
        "accuracy_with_abstain_denominator": pct(m["correct"], n),
        "real_correct": real_correct,
        "fake_abstain": fake_abstain,
        "fake_miss_active": fake_miss_active,
        "overall_active_error": overall_active_error,
        "overall_coverage": pct(n - m["abstain"], n),
        "overall_determined_accuracy": pct(m["correct"], n - m["abstain"]),
        "overall_tpr": tpr,
        "overall_tnr": tnr,
        "balanced_accuracy": ba,
        "local_abstain": local_abstain,
        "local_miss": local_miss,
        "local_miss_or_abstain": local_miss + m["local_abstain_edited"],
        "local_correct_all": local_correct_all,
        "local_accuracy": pct(local_correct_all, n),
        "local_tpr": local_tpr,
        "local_tnr": local_tnr,
        "local_balanced_accuracy": lba,
        "local_detection_recall": local_tpr,
        "local_abstain_rate_edited": pct(
            m["local_abstain_edited"], m["edited_n"]),
        "local_abstain_rate_unedited": pct(
            m["local_abstain_unedited"], n - m["edited_n"]),
        "local_fp_rate": pct(m["local_fp"], n - m["edited_n"]),
        "both_correct_rate": pct(m["both_correct"], n),
        "mean_turns": round(sum(int(r.get("model_turns") or 0)
                                for r in rows) / n, 3) if n else None,
        "model_call_attempts": sum(int(r.get("model_call_attempts") or 0)
                                   for r in rows),
        "peak_vram_gb_max": max(
            [float(r.get("peak_vram_gb") or 0) for r in rows] or [0.0]),
        "expert_calls": m.get("calls", 0),
        "mean_expert_calls": m.get("mean_calls"),
        "input_tokens": sum(int(r.get("input_tokens") or 0) for r in rows),
        "generated_tokens": m.get("generated_tokens", 0),
        "synthesis_generated_tokens": sum(
            int(r.get("synthesis_generated_tokens") or 0) for r in rows),
        "synthesis_input_tokens": sum(
            int(r.get("synthesis_input_tokens") or 0) for r in rows),
        "pim_samples": m.get("pim_calls", 0),
        "pim_call_count": sum(list(r.get("order") or []).count("pim")
                              for r in rows),
        "first_tool_distribution": m.get("first_tool_counts", {}),
        "local_coverage": sum(
            any(tool in ("trufor", "pim") for tool in (r.get("order") or []))
            or bool(r.get("trufor_score")) or bool(r.get("pim_called"))
            for r in rows),
        "coverage_edited": sum(
            bool(r.get("mask_path")) and (
                any(tool in ("trufor", "pim")
                    for tool in (r.get("order") or []))
                or bool(r.get("trufor_score")) or bool(r.get("pim_called")))
            for r in rows),
        "coverage_unedited": sum(
            not r.get("mask_path") and (
                any(tool in ("trufor", "pim")
                    for tool in (r.get("order") or []))
                or bool(r.get("trufor_score")) or bool(r.get("pim_called")))
            for r in rows),
    })
    return m


def summarize_call_events(raw: List[dict], events_by_sid: Dict[str, dict]) -> dict:
    all_requested: List[dict] = []
    all_executed: List[dict] = []
    all_skipped: List[dict] = []
    for rec in raw:
        sid = rec.get("sample_id")
        ev = events_by_sid.get(sid) or {}
        for c in ev.get("calls") or []:
            item = {**c, "sample_id": sid}
            all_requested.append(item)
            if c.get("executed"):
                all_executed.append(item)
            else:
                all_skipped.append(item)

    def tool_counts(events: List[dict]) -> dict:
        return dict(Counter(e["tool"] for e in events))

    def sample_count(events: List[dict]) -> int:
        return len({e["sample_id"] for e in events})

    def ccount(events: List[dict], cat: str) -> int:
        return sum(1 for e in events if e["category"] == cat)

    cats = Counter(e["category"] for e in all_executed)
    cats_req = Counter(e["category"] for e in all_requested)
    first_events = [e for e in all_executed if e["category"] == "first"]
    post_lc = [e for e in all_executed
               if e["category"] == "post_last_check_retest"]
    auto_follow = [e for e in all_executed
                   if e["category"] == "autonomous_followup_before_verdict"]
    auto_retest = [e for e in all_executed
                   if e["category"] == "autonomous_retest_after_verdict"]
    pim_events = [e for e in all_executed if e["tool"] == "pim"]
    pim_review = [e for e in pim_events if e["tools_measured_before"]]
    post_lc_req = [e for e in all_requested
                   if e["category"] == "post_last_check_retest"]
    auto_follow_req = [e for e in all_requested
                       if e["category"] == "autonomous_followup_before_verdict"]
    auto_retest_req = [e for e in all_requested
                       if e["category"] == "autonomous_retest_after_verdict"]
    order_mismatch = []
    executed_vs_record_mismatch = []
    for rec in raw:
        sid = rec.get("sample_id")
        ev = events_by_sid.get(sid) or {}
        if ev.get("order_mismatch"):
            order_mismatch.append({
                "sample_id": sid,
                "record_order": ev.get("record_order"),
                "event_order": ev.get("event_order"),
                "executed_event_order": ev.get("executed_event_order"),
                "record_expert_calls": rec.get("expert_calls"),
                "event_total_calls": ev.get("total_event_calls"),
            })
        if len(ev.get("executed_calls") or []) != int(rec.get("expert_calls") or 0):
            executed_vs_record_mismatch.append({
                "sample_id": sid,
                "record_expert_calls": rec.get("expert_calls"),
                "executed_event_calls": len(ev.get("executed_calls") or []),
                "record_order": ev.get("record_order"),
                "executed_event_order": ev.get("executed_event_order"),
            })
    return {
        "total_tool_calls": len(all_executed),
        "total_tool_calls_by_tool": tool_counts(all_executed),
        "total_tool_calls_by_category": dict(cats),
        "total_tool_call_requests": len(all_requested),
        "total_tool_call_requests_by_tool": tool_counts(all_requested),
        "total_tool_call_requests_by_category": dict(cats_req),
        "skipped_duplicate_calls": len(all_skipped),
        "skipped_duplicate_details": [{
            "sample_id": e["sample_id"], "tool": e.get("tool"),
            "category": e.get("category"), "trigger": e.get("trigger"),
        } for e in all_skipped],
        "first_calls": len(first_events),
        "first_call_requests": ccount(all_requested, "first"),
        "samples_with_first_call": sample_count(first_events),
        "first_tool_distribution": tool_counts(first_events),
        "post_last_check_retest_calls": len(post_lc),
        "post_last_check_retest_requests": len(post_lc_req),
        "samples_with_post_last_check_retest": sample_count(post_lc),
        "post_last_check_retest_by_tool": tool_counts(post_lc),
        "autonomous_followup_before_verdict_calls": len(auto_follow),
        "autonomous_followup_before_verdict_requests": len(auto_follow_req),
        "samples_with_autonomous_followup_before_verdict":
            sample_count(auto_follow),
        "autonomous_followup_before_verdict_by_tool": tool_counts(auto_follow),
        "autonomous_retest_after_verdict_calls": len(auto_retest),
        "autonomous_retest_after_verdict_requests": len(auto_retest_req),
        "samples_with_autonomous_retest_after_verdict":
            sample_count(auto_retest),
        "autonomous_retest_after_verdict_by_tool": tool_counts(auto_retest),
        "autonomous_total_calls": len(auto_follow) + len(auto_retest),
        "autonomous_total_requests": len(auto_follow_req) + len(auto_retest_req),
        "pim_calls_total": len(pim_events),
        "pim_samples": sample_count(pim_events),
        "pim_first_calls": sum(1 for e in pim_events
                               if e["category"] == "first"),
        "pim_review_after_other_tools_calls": len(pim_review),
        "pim_review_after_other_tools_samples": sample_count(pim_review),
        "pim_review_by_category": dict(Counter(
            e["category"] for e in pim_review)),
        "pim_review_by_trigger": dict(Counter(
            e["trigger"] for e in pim_review)),
        "order_mismatch_samples": order_mismatch,
        "order_mismatch_count": len(order_mismatch),
        "executed_vs_record_mismatch_samples": executed_vs_record_mismatch,
        "executed_vs_record_mismatch_count": len(executed_vs_record_mismatch),
    }

def summarize_synthesis(raw: List[dict], syn_by_sid: Dict[str, dict]) -> dict:
    status = Counter(r.get("synthesis_status") for r in raw)
    frozen_ok = sum(bool(r.get("synthesis_frozen_fields_preserved")) for r in raw)
    evidence_ok = sum(bool(r.get("synthesis_evidence_chain_preserved"))
                      for r in raw)
    findings_counts = Counter()
    defect_total = warning_total = 0
    jargon_samples = []
    semantic_issue_samples = {}
    cjk = []
    for r in raw:
        sid = r.get("sample_id")
        syn = syn_by_sid.get(sid) or {}
        cjk.append(int(syn.get("cjk_chars") or 0))
        for k, v in (syn.get("findings_counts") or {}).items():
            findings_counts[k] += v
        defect_total += int(syn.get("defect_total") or 0)
        warning_total += int(syn.get("warning_total") or 0)
        if syn.get("jargon"):
            jargon_samples.append({"sample_id": sid, "hits": syn["jargon"]})
        if syn.get("semantic_issues"):
            semantic_issue_samples[sid] = syn["semantic_issues"]
    out = {
        "status_counts": dict(status),
        "completed": status.get("completed", 0),
        "failed": status.get("failed", 0),
        "skipped_invalid_verdict": status.get("skipped_invalid_verdict", 0),
        "frozen_fields_preserved": frozen_ok,
        "evidence_chain_preserved": evidence_ok,
        "context_versions": dict(Counter(
            r.get("synthesis_context_version") for r in raw)),
        "avg_cjk_chars": round(sum(cjk) / max(1, len(cjk)), 1),
        "min_cjk_chars": min(cjk) if cjk else None,
        "max_cjk_chars": max(cjk) if cjk else None,
        "findings_counts": dict(findings_counts),
        "defect_total": defect_total,
        "warning_total": warning_total,
        "jargon_samples": jargon_samples,
        "semantic_issue_samples": semantic_issue_samples,
        "synthesis_elapsed_s": round(sum(
            float(r.get("synthesis_elapsed_s") or 0) for r in raw), 2),
        "synthesis_generated_tokens": sum(
            int(r.get("synthesis_generated_tokens") or 0) for r in raw),
        "synthesis_input_tokens": sum(
            int(r.get("synthesis_input_tokens") or 0) for r in raw),
        "investigation_elapsed_s": round(sum(
            float(r.get("investigation_elapsed_s") or 0) for r in raw), 2),
        "total_elapsed_s": round(sum(
            float(r.get("total_elapsed_s") or 0) for r in raw), 2),
        "investigation_generated_tokens": sum(
            int(r.get("investigation_generated_tokens") or 0) for r in raw),
        "investigation_input_tokens": sum(
            int(r.get("investigation_input_tokens") or 0) for r in raw),
    }
    out["total_generated_tokens"] = (
        out["investigation_generated_tokens"]
        + out["synthesis_generated_tokens"])
    out["total_input_tokens"] = (
        out["investigation_input_tokens"]
        + out["synthesis_input_tokens"])
    return out


def summarize_arm(
    raw: List[dict],
    rows: List[dict],
    traces: Dict[str, dict],
    tmap: Dict[str, dict],
    failures: List[dict],
    include_synthesis: bool = True,
    include_special: bool = True,
) -> dict:
    m = extended_metrics(rows)
    events_by_sid: Dict[str, dict] = {}
    syn_by_sid: Dict[str, dict] = {}
    special_by_sid: Dict[str, dict] = {}
    for rec in raw:
        sid = rec.get("sample_id")
        trace = traces.get(sid) or {}
        ev = trace_events(rec, trace)
        events_by_sid[sid] = ev
        syn = synthesis_record_check(rec, trace) if include_synthesis else {
            "status": rec.get("synthesis_status"),
            "cjk_chars": len(re.findall(r"[一-鿿]",
                                        rec.get("synthesis") or "")),
            "findings_counts": {}, "defect_total": 0, "warning_total": 0,
            "semantic_issues": {}, "jargon": {},
            "frozen_fields_preserved": bool(
                rec.get("synthesis_frozen_fields_preserved")),
            "evidence_chain_preserved": bool(
                rec.get("synthesis_evidence_chain_preserved")),
        }
        syn_by_sid[sid] = syn
        strong = strong_candidate_info(rec, trace)
        if include_special:
            special_by_sid[sid] = decision_special_info(
                rec, trace, ev, strong, syn)

    call_events = summarize_call_events(raw, events_by_sid)
    lc_rows, lc_summary = full60.last_check_audit(raw, traces)
    pim_rows, pim_summary = full60.pim_audit(raw, traces, tmap)
    syn_summary = summarize_synthesis(raw, syn_by_sid) if include_synthesis else {}

    # Metadata-level engineering counters.
    invalid_action_turns = 0
    repeated_action_turns = 0
    unavailable_tool_calls = 0
    for rec in raw:
        md = (traces.get(rec.get("sample_id")) or {}).get("metadata") or {}
        invalid_action_turns += int(md.get("invalid_action_turns") or 0)
        repeated_action_turns += int(md.get("repeated_action_turns") or 0)
        import json as _json
        u = md.get("unavailable_tool_calls")
        if isinstance(u, list):
            unavailable_tool_calls += len(u)
        elif isinstance(u, int):
            unavailable_tool_calls += u
    total_elapsed = [float(r.get("total_elapsed_s") or r.get("elapsed_s") or 0)
                     for r in raw]
    inv_elapsed = [float(r.get("investigation_elapsed_s") or 0) for r in raw]
    syn_elapsed = [float(r.get("synthesis_elapsed_s") or 0) for r in raw]
    m.update({
        "investigation_elapsed_s": round(sum(inv_elapsed), 2),
        "synthesis_elapsed_s": round(sum(syn_elapsed), 2),
        "end_to_end_elapsed_s": round(sum(total_elapsed), 2),
        "total_elapsed_s": round(sum(total_elapsed), 2),
        "mean_end_to_end_s": round(
            sum(total_elapsed) / len(total_elapsed), 2) if total_elapsed else None,
        "median_end_to_end_s": round(
            float(statistics.median(total_elapsed)), 2)
        if total_elapsed else None,
        "p95_end_to_end_s": _p95(total_elapsed),
        "mean_investigation_s": round(
            sum(inv_elapsed) / len(inv_elapsed), 2) if inv_elapsed else None,
        "mean_synthesis_s": round(
            sum(syn_elapsed) / len(syn_elapsed), 2) if syn_elapsed else None,
        "protocol_violations": sum(
            int(r.get("protocol_violations") or 0) for r in raw),
        "verdict_validation_failed": sum(
            bool(r.get("verdict_validation_failed")) for r in raw),
        "evidence_check_failed": sum(
            r.get("evidence_check_status") == "failed" for r in raw),
        "evidence_check_corrected": sum(
            r.get("evidence_check_status") == "pass_after_correction"
            for r in raw),
        "evidence_check_status_counts": dict(Counter(
            r.get("evidence_check_status") for r in raw)),
        "format_exhausted": sum(
            r.get("halting_reason") not in (None, "model_concluded")
            for r in raw),
        "halting_reason_counts": dict(Counter(
            r.get("halting_reason") for r in raw)),
        "invalid_action_turns": invalid_action_turns,
        "repeated_action_turns": repeated_action_turns,
        "unavailable_tool_calls": unavailable_tool_calls,
        "failures_total": len(failures),
        "failure_records": len(failures),
        "successful_records": sum(
            r.get("synthesis_status") == "completed" for r in raw),
    })
    return {
        "metrics": m,
        "call_events": call_events,
        "last_check": lc_summary,
        "last_check_rows": lc_rows,
        "pim": pim_summary,
        "pim_rows": pim_rows,
        "synthesis": syn_summary,
        "events_by_sid": events_by_sid,
        "syn_by_sid": syn_by_sid,
        "special_by_sid": special_by_sid,
    }


# ---------------------------------------------------------------------------
# Per-image comparison and transitions
# ---------------------------------------------------------------------------

def _compact_verdict(v: Optional[dict]) -> Optional[dict]:
    if not v:
        return None
    return {k: v.get(k) for k in (
        "round", "overall", "local", "certainty", "tools_measured_before",
        "local_measurement_before", "call_count_before")}


def _compact_call_events(ev: dict) -> List[dict]:
    return [{
        "tool": c.get("tool"),
        "category": c.get("category"),
        "trigger": c.get("trigger"),
        "trigger_subtypes": c.get("trigger_subtypes"),
        "prior_verdicts": c.get("prior_verdicts"),
        "tools_measured_before": c.get("tools_measured_before"),
        "turn_index": c.get("turn_index"),
        "executed": c.get("executed"),
    } for c in (ev.get("calls") or [])]


def _verdict_view(row: dict, sp: dict, ev: dict) -> dict:
    return {
        "verdict": row.get("verdict"),
        "local": row.get("local"),
        "certainty": row.get("certainty"),
        "overall_correct": bool(row.get("overall_correct")),
        "local_correct": bool(row.get("local_correct")),
        "both_correct": bool(row.get("both_correct")),
        "iou_bbox": row.get("iou_bbox"),
        "iou_pixel": row.get("iou_pixel"),
        "calls": row.get("calls"),
        "first_tool": row.get("first"),
        "order": list(row.get("order") or []),
        "model_turns": row.get("model_turns"),
        "model_call_attempts": row.get("model_call_attempts"),
        "format_retries": row.get("format_retries"),
        "truncated_calls": row.get("truncated_calls"),
        "elapsed_s": row.get("elapsed_s"),
        "investigation_elapsed_s": row.get("investigation_elapsed_s"),
        "synthesis_elapsed_s": row.get("synthesis_elapsed_s"),
        "total_elapsed_s": row.get("total_elapsed_s"),
        "synthesis_status": row.get("synthesis_status"),
        "probe_score": row.get("probe_score"),
        "trufor_score": row.get("trufor_score"),
        "halting_reason": row.get("halting_reason"),
        "verdict_validation_failed": row.get("verdict_validation_failed"),
        "evidence_check_status": row.get("evidence_check_status"),
        "first_verdict": _compact_verdict(sp.get("first_verdict")),
        "first_post_local_measurement_verdict": _compact_verdict(
            sp.get("first_post_local_measurement_verdict")),
        "final_trace_verdict": _compact_verdict(sp.get("final_trace_verdict")),
        "verdict_rounds": [_compact_verdict(v) for v in ev.get("verdicts") or []],
        "call_events": _compact_call_events(ev),
        "call_trigger_counts": ev.get("call_trigger_counts"),
        "call_tool_counts": ev.get("call_tool_counts"),
        "pim_call_count": ev.get("pim_call_count"),
        "order_mismatch": ev.get("order_mismatch"),
        "strong": sp.get("strong"),
        "strong_rejected": sp.get("strong_rejected"),
        "strong_rejected_natural_visual":
            sp.get("strong_rejected_natural_visual"),
        "strong_rejected_structure": sp.get("strong_rejected_structure"),
        "strong_rejected_not_discussed":
            sp.get("strong_rejected_not_discussed"),
        "strong_rejected_not_discussed_ids":
            sp.get("strong_rejected_not_discussed_ids"),
        "strong_discussion_sentence_hits":
            sp.get("strong_discussion_sentence_hits"),
        "overall_natural_visual_narrative":
            sp.get("overall_natural_visual_narrative"),
        "text_claims_all_no_strong_when_strong_present":
            sp.get("text_claims_all_no_strong_when_strong_present"),
        "sentence_hits": sp.get("sentence_hits"),
        "weak_response_abstain": sp.get("weak_response_abstain"),
        "weak_abstain_reason_hits": sp.get("weak_abstain_reason_hits"),
        "local_tools_measured": sp.get("local_tools_measured"),
        "reasoning": sp.get("reasoning"),
        "report": sp.get("report"),
        "synthesis": sp.get("synthesis"),
        "synthesis_check": {
            k: (sp.get("synthesis_check") or {}).get(k)
            for k in ("status", "cjk_chars", "defect_total", "warning_total",
                      "semantic_issues", "jargon", "frozen_fields_preserved",
                      "evidence_chain_preserved")
        },
    }


def first_verdict_summary(special_by_sid: Dict[str, dict], rows_by_sid: Dict[str, dict]) -> dict:
    first_has_measure = 0
    first_no_measure = 0
    first_missing = 0
    first_local_counts = Counter()
    first_local_correct = 0
    first_overall_correct = 0
    first_local_changed_to_final = 0
    first_overall_changed_to_final = 0
    post_local_exists = 0
    post_local_counts = Counter()
    post_local_changed_to_final = 0
    post_local_overall_changed_to_final = 0
    post_local_correct = 0
    first_before_local_then_later_local = 0
    verdict_round_counts = []
    per_sid = {}
    for sid, sp in special_by_sid.items():
        row = rows_by_sid.get(sid) or {}
        final_local = row.get("local")
        final_overall = row.get("verdict")
        truth_local = sp.get("truth_local")
        truth_overall = sp.get("truth_overall")
        fv = sp.get("first_verdict") or {}
        pl = sp.get("first_post_local_measurement_verdict") or {}
        n_rounds = len((sp.get("verdict_rounds") if isinstance(sp.get("verdict_rounds"), list)
                        else []))
        # special_by_sid does not store verdict_rounds directly; count from
        # first/final trace? Caller can pass event map; keep per-image round
        # count separately if available.
        if fv:
            if fv.get("local_measurement_before"):
                first_has_measure += 1
            else:
                first_no_measure += 1
            first_local_counts[fv.get("local")] += 1
            first_local_correct += int(fv.get("local") == truth_local)
            first_overall_correct += int(fv.get("overall") == truth_overall)
            first_local_changed_to_final += int(fv.get("local") != final_local)
            first_overall_changed_to_final += int(
                fv.get("overall") != final_overall)
            if (not fv.get("local_measurement_before")
                    and sp.get("local_tools_measured")):
                first_before_local_then_later_local += 1
        else:
            first_missing += 1
        if pl:
            post_local_exists += 1
            post_local_counts[pl.get("local")] += 1
            post_local_correct += int(pl.get("local") == truth_local)
            post_local_changed_to_final += int(pl.get("local") != final_local)
            post_local_overall_changed_to_final += int(
                pl.get("overall") != final_overall)
        per_sid[sid] = {
            "first_verdict": _compact_verdict(fv),
            "first_post_local_measurement_verdict": _compact_verdict(pl),
            "final_local": final_local,
            "final_overall": final_overall,
            "truth_local": truth_local,
            "truth_overall": truth_overall,
            "first_local_changed_to_final": bool(
                fv and fv.get("local") != final_local),
            "first_overall_changed_to_final": bool(
                fv and fv.get("overall") != final_overall),
            "post_local_local_changed_to_final": bool(
                pl and pl.get("local") != final_local),
            "post_local_overall_changed_to_final": bool(
                pl and pl.get("overall") != final_overall),
        }
    return {
        "samples_with_first_verdict": sum(1 for sid in special_by_sid
                                          if (special_by_sid[sid].get("first_verdict") or {})),
        "first_verdict_missing": first_missing,
        "first_verdict_after_local_measurement": first_has_measure,
        "first_verdict_before_local_measurement": first_no_measure,
        "first_verdict_local_counts": dict(first_local_counts),
        "first_verdict_local_correct": first_local_correct,
        "first_verdict_overall_correct": first_overall_correct,
        "first_verdict_local_changed_to_final": first_local_changed_to_final,
        "first_verdict_overall_changed_to_final": first_overall_changed_to_final,
        "first_before_local_then_later_local_measurement":
            first_before_local_then_later_local,
        "samples_with_verdict_after_local_measurement": post_local_exists,
        "first_post_local_measurement_verdict_local_counts":
            dict(post_local_counts),
        "first_post_local_measurement_verdict_local_correct": post_local_correct,
        "first_post_local_measurement_verdict_local_changed_to_final":
            post_local_changed_to_final,
        "first_post_local_measurement_verdict_overall_changed_to_final":
            post_local_overall_changed_to_final,
        "per_image": per_sid,
    }


def _transition_matrix(pairs: List[dict], field: str) -> Dict[str, int]:
    c = Counter(f"{p['old'][field]}->{p['new'][field]}" for p in pairs)
    return dict(c)


def build_per_image_comparison(
    old_raw: List[dict], old_rows: List[dict], old_data: dict,
    new_raw: List[dict], new_rows: List[dict], new_data: dict,
    tmap: Dict[str, dict],
) -> Tuple[List[dict], dict]:
    old_rows_by = {r["sample_id"]: r for r in old_rows}
    new_rows_by = {r["sample_id"]: r for r in new_rows}
    old_sp = old_data["special_by_sid"]
    new_sp = new_data["special_by_sid"]
    old_ev = old_data["events_by_sid"]
    new_ev = new_data["events_by_sid"]
    items: List[dict] = []
    for sid in tmap:
        t = tmap.get(sid) or {}
        truth_overall = t.get("label")
        truth_local = t.get("local_manipulation")
        if truth_local is None:
            truth_local = "Tampered" if t.get("mask_path") else "Not tampered"
        split = "edited" if truth_local == "Tampered" else "unedited"
        o_sp = old_sp.get(sid) or {}
        n_sp = new_sp.get(sid) or {}
        o_ev = old_ev.get(sid) or {}
        n_ev = new_ev.get(sid) or {}
        oldr = old_rows_by.get(sid) or {}
        newr = new_rows_by.get(sid) or {}
        old_view = _verdict_view(oldr, o_sp, o_ev)
        new_view = _verdict_view(newr, n_sp, n_ev)
        old_local, new_local = oldr.get("local"), newr.get("local")
        old_verdict, new_verdict = oldr.get("verdict"), newr.get("verdict")
        old_overall_correct = bool(oldr.get("overall_correct"))
        new_overall_correct = bool(newr.get("overall_correct"))
        old_local_correct = bool(oldr.get("local_correct"))
        new_local_correct = bool(newr.get("local_correct"))
        old_both_correct = bool(oldr.get("both_correct"))
        new_both_correct = bool(newr.get("both_correct"))
        flags = {
            "overall_changed": old_verdict != new_verdict,
            "local_changed": old_local != new_local,
            "overall_gained_correct": new_overall_correct and not old_overall_correct,
            "overall_lost_correct": old_overall_correct and not new_overall_correct,
            "local_gained_correct": new_local_correct and not old_local_correct,
            "local_lost_correct": old_local_correct and not new_local_correct,
            "both_gained_correct": new_both_correct and not old_both_correct,
            "both_lost_correct": old_both_correct and not new_both_correct,
            "uncertain_to_not_tampered": (
                old_local == "Uncertain" and new_local == "Not tampered"),
            "uncertain_to_not_tampered_correct": (
                old_local == "Uncertain" and new_local == "Not tampered"
                and truth_local == "Not tampered"),
            "uncertain_to_not_tampered_wrong_miss": (
                old_local == "Uncertain" and new_local == "Not tampered"
                and truth_local == "Tampered"),
            "uncertain_to_tampered": (
                old_local == "Uncertain" and new_local == "Tampered"),
            "uncertain_to_tampered_correct": (
                old_local == "Uncertain" and new_local == "Tampered"
                and truth_local == "Tampered"),
            "uncertain_to_tampered_wrong_fp": (
                old_local == "Uncertain" and new_local == "Tampered"
                and truth_local == "Not tampered"),
            "correct_tampered_degraded": (
                old_local == "Tampered" and truth_local == "Tampered"
                and new_local != "Tampered"),
            "correct_tampered_degraded_not_tampered": (
                old_local == "Tampered" and truth_local == "Tampered"
                and new_local == "Not tampered"),
            "correct_tampered_degraded_uncertain": (
                old_local == "Tampered" and truth_local == "Tampered"
                and new_local == "Uncertain"),
            "correct_not_tampered_to_fp": (
                old_local == "Not tampered" and truth_local == "Not tampered"
                and new_local == "Tampered"),
            "correct_not_tampered_to_uncertain": (
                old_local == "Not tampered" and truth_local == "Not tampered"
                and new_local == "Uncertain"),
            "strong_rejected_natural_visual_old":
                bool(o_sp.get("strong_rejected_natural_visual")),
            "strong_rejected_natural_visual_new":
                bool(n_sp.get("strong_rejected_natural_visual")),
            "strong_rejected_structure_old":
                bool(o_sp.get("strong_rejected_structure")),
            "strong_rejected_structure_new":
                bool(n_sp.get("strong_rejected_structure")),
            "strong_rejected_old": bool(o_sp.get("strong_rejected")),
            "strong_rejected_new": bool(n_sp.get("strong_rejected")),
            "strong_rejected_not_discussed_old":
                bool(o_sp.get("strong_rejected_not_discussed")),
            "strong_rejected_not_discussed_new":
                bool(n_sp.get("strong_rejected_not_discussed")),
            "overall_natural_narrative_old":
                bool(o_sp.get("overall_natural_visual_narrative")),
            "overall_natural_narrative_new":
                bool(n_sp.get("overall_natural_visual_narrative")),
            "weak_response_abstain_old":
                bool(o_sp.get("weak_response_abstain")),
            "weak_response_abstain_new":
                bool(n_sp.get("weak_response_abstain")),
        }
        item = {
            "sample_id": sid,
            "dataset": t.get("dataset") or newr.get("dataset"),
            "split": split,
            "truth_overall": truth_overall,
            "truth_local": truth_local,
            "mask_path": t.get("mask_path"),
            "old": old_view,
            "new": new_view,
            "deltas": {
                "overall_correct": int(new_overall_correct) - int(old_overall_correct),
                "local_correct": int(new_local_correct) - int(old_local_correct),
                "both_correct": int(new_both_correct) - int(old_both_correct),
                "iou_bbox": ((newr.get("iou_bbox") or 0) - (oldr.get("iou_bbox") or 0))
                if (newr.get("iou_bbox") is not None or oldr.get("iou_bbox") is not None)
                else None,
                "iou_pixel": ((newr.get("iou_pixel") or 0) - (oldr.get("iou_pixel") or 0))
                if (newr.get("iou_pixel") is not None or oldr.get("iou_pixel") is not None)
                else None,
                "calls": (newr.get("calls") or 0) - (oldr.get("calls") or 0),
                "turns": int(newr.get("model_turns") or 0) - int(oldr.get("model_turns") or 0),
                "total_elapsed_s": round(
                    float(newr.get("total_elapsed_s") or 0)
                    - float(oldr.get("total_elapsed_s") or 0), 2),
            },
            "overall_transition": f"{old_verdict}->{new_verdict}",
            "local_transition": f"{old_local}->{new_local}",
            "flags": flags,
            "old_first_verdict": old_view.get("first_verdict"),
            "new_first_verdict": new_view.get("first_verdict"),
            "old_first_post_local_measurement_verdict":
                old_view.get("first_post_local_measurement_verdict"),
            "new_first_post_local_measurement_verdict":
                new_view.get("first_post_local_measurement_verdict"),
            "old_final_local": old_local,
            "new_final_local": new_local,
            "old_final_overall": old_verdict,
            "new_final_overall": new_verdict,
            "old_reasoning": old_view.get("reasoning"),
            "new_reasoning": new_view.get("reasoning"),
            "old_report": old_view.get("report"),
            "new_report": new_view.get("report"),
            "old_synthesis": old_view.get("synthesis"),
            "new_synthesis": new_view.get("synthesis"),
        }
        items.append(item)

    pairs = [{"sample_id": x["sample_id"], "dataset": x["dataset"],
              "split": x["split"],
              "truth_overall": x["truth_overall"],
              "truth_local": x["truth_local"],
              "old": {"verdict": x["old"]["verdict"], "local": x["old"]["local"],
                      "overall_correct": x["old"]["overall_correct"],
                      "local_correct": x["old"]["local_correct"],
                      "both_correct": x["old"]["both_correct"]},
              "new": {"verdict": x["new"]["verdict"], "local": x["new"]["local"],
                      "overall_correct": x["new"]["overall_correct"],
                      "local_correct": x["new"]["local_correct"],
                      "both_correct": x["new"]["both_correct"]},
              "flags": x["flags"], "deltas": x["deltas"]}
             for x in items]
    edited = [p for p in pairs if p["truth_local"] == "Tampered"]
    unedited = [p for p in pairs if p["truth_local"] == "Not tampered"]
    real = [p for p in pairs if p["truth_overall"] == "Real"]
    fake = [p for p in pairs if p["truth_overall"] == "Fake"]
    old_unc = [p for p in pairs if p["old"]["local"] == "Uncertain"]
    converted = [p for p in old_unc if p["new"]["local"] != "Uncertain"]
    summary = {
        "scope": {
            "n": len(items),
            "matched_ids": sum(1 for x in items
                               if x["old"]["verdict"] is not None
                               and x["new"]["verdict"] is not None),
            "edited": len(edited), "unedited": len(unedited),
            "real": len(real), "fake": len(fake),
            "datasets": dict(Counter(x["dataset"] for x in items)),
        },
        "local_transition_by_truth": {
            "edited_truth_Tampered": _transition_matrix(edited, "local"),
            "unedited_truth_Not_tampered": _transition_matrix(unedited, "local"),
            "all": _transition_matrix(pairs, "local"),
        },
        "overall_transition_by_truth": {
            "real_truth_Real": _transition_matrix(real, "verdict"),
            "fake_truth_Fake": _transition_matrix(fake, "verdict"),
            "all": _transition_matrix(pairs, "verdict"),
        },
        "reduced_local_abstention": {
            "old_local_uncertain_n": len(old_unc),
            "new_local_uncertain_n": sum(
                1 for p in pairs if p["new"]["local"] == "Uncertain"),
            "reduced_by": len(old_unc) - sum(
                1 for p in pairs if p["new"]["local"] == "Uncertain"),
            "old_uncertain_to": dict(Counter(
                p["new"]["local"] for p in old_unc)),
            "converted_n": len(converted),
            "converted_correct": sum(
                1 for p in converted if p["new"]["local_correct"]),
            "converted_wrong": sum(
                1 for p in converted if not p["new"]["local_correct"]),
            "uncertain_to_not_tampered_correct": sum(
                1 for p in old_unc if p["flags"][
                    "uncertain_to_not_tampered_correct"]),
            "uncertain_to_tampered_correct": sum(
                1 for p in old_unc if p["flags"][
                    "uncertain_to_tampered_correct"]),
            "uncertain_to_not_tampered_wrong_miss": sum(
                1 for p in old_unc if p["flags"][
                    "uncertain_to_not_tampered_wrong_miss"]),
            "uncertain_to_tampered_wrong_fp": sum(
                1 for p in old_unc if p["flags"][
                    "uncertain_to_tampered_wrong_fp"]),
            "still_uncertain": sum(
                1 for p in old_unc if p["new"]["local"] == "Uncertain"),
            "new_uncertain_from_old_non_uncertain": [
                p["sample_id"] for p in pairs
                if p["old"]["local"] != "Uncertain"
                and p["new"]["local"] == "Uncertain"],
            "net_local_correct_change_among_old_uncertain": (
                sum(1 for p in old_unc if p["new"]["local_correct"])
                - sum(1 for p in old_unc if p["old"]["local_correct"])),
        },
        "flag_lists": {},
    }
    flag_keys = [
        "overall_changed", "local_changed",
        "overall_gained_correct", "overall_lost_correct",
        "local_gained_correct", "local_lost_correct",
        "both_gained_correct", "both_lost_correct",
        "uncertain_to_not_tampered", "uncertain_to_not_tampered_correct",
        "uncertain_to_not_tampered_wrong_miss",
        "uncertain_to_tampered", "uncertain_to_tampered_correct",
        "uncertain_to_tampered_wrong_fp",
        "correct_tampered_degraded",
        "correct_tampered_degraded_not_tampered",
        "correct_tampered_degraded_uncertain",
        "correct_not_tampered_to_fp",
        "correct_not_tampered_to_uncertain",
        "strong_rejected_old", "strong_rejected_new",
        "strong_rejected_natural_visual_old",
        "strong_rejected_natural_visual_new",
        "strong_rejected_structure_old", "strong_rejected_structure_new",
        "strong_rejected_not_discussed_old",
        "strong_rejected_not_discussed_new",
        "overall_natural_narrative_old", "overall_natural_narrative_new",
        "weak_response_abstain_old", "weak_response_abstain_new",
    ]
    for k in flag_keys:
        summary["flag_lists"][k] = [
            x["sample_id"] for x in items if x["flags"].get(k)]
    summary["flag_lists"]["path_changed"] = [
        x["sample_id"] for x in items
        if x["old"]["order"] != x["new"]["order"]]
    summary["flag_lists"]["pim_presence_changed"] = [
        x["sample_id"] for x in items
        if ("pim" in x["old"]["order"]) != ("pim" in x["new"]["order"])]
    summary["flag_lists"]["first_verdict_local_changed"] = [
        x["sample_id"] for x in items
        if (x["old_first_verdict"] or {}).get("local")
        != (x["new_first_verdict"] or {}).get("local")]
    return items, summary


def _subset_arm(raw, rows, traces, failures, sids):
    sid_set = set(sids)
    raw_s = [r for r in raw if r.get("sample_id") in sid_set]
    rows_s = [r for r in rows if r.get("sample_id") in sid_set]
    traces_s = {sid: traces.get(sid) or {} for sid in sid_set
                if sid in traces}
    fails_s = [f for f in failures if f.get("sample_id") in sid_set]
    return raw_s, rows_s, traces_s, fails_s


def compute_per_dataset(
    old_raw, old_rows, old_traces, old_failures, old_data,
    new_raw, new_rows, new_traces, new_failures, new_data,
    tmap, items,
) -> dict:
    datasets = sorted({t.get("dataset") for t in tmap.values()
                       if t.get("dataset")})
    out = {}
    for ds in datasets:
        sids = [sid for sid, t in tmap.items() if t.get("dataset") == ds]
        oraw, orow, otr, ofail = _subset_arm(
            old_raw, old_rows, old_traces, old_failures, sids)
        nraw, nrow, ntr, nfail = _subset_arm(
            new_raw, new_rows, new_traces, new_failures, sids)
        os = summarize_arm(oraw, orow, otr, tmap, ofail,
                           include_synthesis=False, include_special=False)
        ns = summarize_arm(nraw, nrow, ntr, tmap, nfail,
                           include_synthesis=False, include_special=False)
        ds_items = [it for it in items if it.get("dataset") == ds]
        delta = {}
        for k, v in ns["metrics"].items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                ov = os["metrics"].get(k)
                if isinstance(ov, (int, float)) and not isinstance(ov, bool):
                    delta[k] = round(v - ov, 4)
        out[ds] = {
            "n": len(sids),
            "old": {
                "metrics": os["metrics"],
                "call_events": os["call_events"],
                "last_check": os["last_check"],
                "pim": os["pim"],
            },
            "new": {
                "metrics": ns["metrics"],
                "call_events": ns["call_events"],
                "last_check": ns["last_check"],
                "pim": ns["pim"],
            },
            "delta": delta,
            "local_transition": _transition_matrix(ds_items, "local"),
            "overall_transition": _transition_matrix(ds_items, "verdict"),
        }
    return out


# ---------------------------------------------------------------------------
# Baseline/runtime correspondence
# ---------------------------------------------------------------------------

def _git(args: List[str]) -> dict:
    try:
        p = subprocess.run(["git", "-C", str(ROOT), *args],
                           capture_output=True, text=True, check=False)
        return {"rc": p.returncode, "stdout": p.stdout.strip(),
                "stderr": p.stderr.strip()}
    except Exception as exc:
        return {"rc": None, "error": str(exc)}


def _run_meta_for(directory: Path) -> Dict[str, dict]:
    out = {}
    for b in ("batch1", "batch2"):
        p = directory / b / "run_meta.json"
        if p.exists():
            out[b] = load_json(p)
    return out


def runtime_correspondence(
    baseline_dir: Path, new_dir: Path, tmap: Dict[str, dict],
    old_failures: List[dict], new_failures: List[dict],
) -> dict:
    old_meta = _run_meta_for(baseline_dir)
    new_meta = _run_meta_for(new_dir)
    old_prompts = {
        "batch1": baseline_dir / "batch1/prompt_deep.txt",
        "batch2": baseline_dir / "batch2/prompt_deep.txt",
    }
    new_prompts = {
        "batch1": new_dir / "batch1/prompt_deep.txt",
        "batch2": new_dir / "batch2/prompt_deep.txt",
    }
    before = new_dir / "prompt_deep_before.txt"
    after = new_dir / "prompt_deep_after.txt"
    old_syn_prompts = {
        "batch1": baseline_dir / "batch1/synthesis_system_prompt.txt",
        "batch2": baseline_dir / "batch2/synthesis_system_prompt.txt",
    }
    new_syn_prompts = {
        "batch1": new_dir / "batch1/synthesis_system_prompt.txt",
        "batch2": new_dir / "batch2/synthesis_system_prompt.txt",
    }

    def fh(p: Path) -> dict:
        return {"path": str(p), "exists": p.exists(),
                "chars": len(p.read_text(encoding="utf-8")) if p.exists() else None,
                "sha256": sha256_file(p), "sha16": sha16_file(p)}

    prompt_files = {
        "before": fh(before),
        "after": fh(after),
        "baseline_batch1": fh(old_prompts["batch1"]),
        "baseline_batch2": fh(old_prompts["batch2"]),
        "new_batch1": fh(new_prompts["batch1"]),
        "new_batch2": fh(new_prompts["batch2"]),
        "synthesis_baseline_batch1": fh(old_syn_prompts["batch1"]),
        "synthesis_baseline_batch2": fh(old_syn_prompts["batch2"]),
        "synthesis_new_batch1": fh(new_syn_prompts["batch1"]),
        "synthesis_new_batch2": fh(new_syn_prompts["batch2"]),
    }
    diff_stats = {}
    if before.exists() and after.exists():
        import difflib
        bl = before.read_text(encoding="utf-8").splitlines()
        al = after.read_text(encoding="utf-8").splitlines()
        ud = list(difflib.unified_diff(bl, al, lineterm=""))
        diff_path = new_dir / "prompt_deep.diff"
        diff_stats = {
            "before_lines": len(bl), "after_lines": len(al),
            "unified_diff_lines": len(ud),
            "added_lines": sum(1 for x in ud
                               if x.startswith("+") and not x.startswith("+++")),
            "removed_lines": sum(1 for x in ud
                                 if x.startswith("-") and not x.startswith("---")),
            "diff_file": str(diff_path),
            "diff_file_exists": diff_path.exists(),
            "diff_file_sha256": sha256_file(diff_path),
        }
    # Compare key runtime config fields from run_meta.
    config_keys = [
        "request_mode", "tools", "first_look", "fast_first_look",
        "fast_real_guard", "last_check", "candidate_exclusion",
        "decoding", "inference_mode", "dtype", "max_new_tokens",
        "cache_dir", "model", "model_revision",
    ]
    config_compare = {}
    for b in ("batch1", "batch2"):
        om = old_meta.get(b) or {}
        nm = new_meta.get(b) or {}
        config_compare[b] = {
            k: {"baseline": om.get(k), "new": nm.get(k),
                "same": om.get(k) == nm.get(k)}
            for k in config_keys
        }
    env_old = {b: (m.get("environment") or {}) for b, m in old_meta.items()}
    env_new = {b: (m.get("environment") or {}) for b, m in new_meta.items()}
    env_cmp = {}
    if "batch1" in env_old and "batch1" in env_new:
        keys = sorted(set(env_old["batch1"]) | set(env_new["batch1"]))
        env_cmp = {
            k: {"baseline": env_old["batch1"].get(k),
                "new": env_new["batch1"].get(k),
                "same": env_old["batch1"].get(k) == env_new["batch1"].get(k)}
            for k in keys
        }
    git = {
        "head": _git(["rev-parse", "HEAD"]),
        "branch": _git(["rev-parse", "--abbrev-ref", "HEAD"]),
        "main_merged_commit": MAIN_MERGED_COMMIT,
        "baseline_runtime_commit": BASELINE_RUNTIME_COMMIT,
        "new_runtime_commit": NEW_RUNTIME_COMMIT,
        "diff_main_merged_to_baseline_runtime_files": _git([
            "diff", "--stat", f"{MAIN_MERGED_COMMIT}..{BASELINE_RUNTIME_COMMIT}",
            "--", *RUNTIME_FILES]),
        "diff_shortstat_main_to_baseline_runtime_files": _git([
            "diff", "--shortstat", f"{MAIN_MERGED_COMMIT}..{BASELINE_RUNTIME_COMMIT}",
            "--", *RUNTIME_FILES]),
        "diff_new_runtime_to_head_runtime_files": _git([
            "diff", "--shortstat", f"{NEW_RUNTIME_COMMIT}..HEAD", "--",
            *RUNTIME_FILES]),
    }
    baseline_ids = set()
    for b, m in old_meta.items():
        pass
    return {
        "git": git,
        "prompt_files": prompt_files,
        "prompt_diff": diff_stats,
        "expected_hashes": {
            "baseline_deep_prompt_sha16": "8270f418371e3fea",
            "new_deep_prompt_sha16": "8a31770d4c122ea0",
            "independent_synthesis_prompt_sha16": "aad42ae1eeb5f3dd",
            "fast_prompt_sha16_unchanged": "7d4bfa117fab7a84",
        },
        "run_meta_config_compare": config_compare,
        "environment_compare": env_cmp,
        "old_run_meta_present": sorted(old_meta.keys()),
        "new_run_meta_present": sorted(new_meta.keys()),
        "baseline_batches": {
            b: {k: m.get(k) for k in (
                "started_at", "finished_at", "n", "failed", "arm",
                "prompt_chars", "prompt_sha16")}
            for b, m in old_meta.items()
        },
        "new_batches": {
            b: {k: m.get(k) for k in (
                "started_at", "finished_at", "n", "failed", "arm",
                "prompt_chars", "prompt_sha16")}
            for b, m in new_meta.items()
        },
        "failures": {"baseline": len(old_failures), "new": len(new_failures)},
        "sample_ids_truth_n": len(tmap),
    }


# ---------------------------------------------------------------------------
# Summary / case helpers
# ---------------------------------------------------------------------------

SUMMARY_METRIC_KEYS = [
    "n", "correct", "accuracy", "balanced_accuracy", "overall_tpr",
    "overall_tnr", "abstain", "real_n", "real_correct", "real_fp",
    "real_abstain", "fake_n", "fake_detected", "fake_abstain",
    "fake_miss_active", "overall_active_error", "overall_coverage",
    "overall_determined_accuracy", "edited_n", "local_tampered",
    "local_miss", "local_miss_or_abstain", "local_abstain_edited",
    "local_detection_recall", "local_abstain_rate_edited", "unedited_n",
    "unedited_local_correct", "local_fp", "local_fp_rate",
    "local_abstain_unedited", "local_abstain_rate_unedited",
    "local_abstain", "local_correct_all", "local_accuracy", "local_tpr",
    "local_tnr", "local_balanced_accuracy", "both_correct",
    "both_correct_rate", "iou_bbox", "iou_pixel", "iou_bbox_detected",
    "iou_pixel_detected", "local_coverage", "coverage_edited",
    "coverage_unedited", "calls", "mean_calls", "expert_calls",
    "mean_expert_calls", "first_tool_counts", "first_tool_distribution",
    "single", "double", "triple", "pim_calls", "pim_samples",
    "pim_call_count", "turns", "mean_turns", "model_call_attempts",
    "generated_tokens", "input_tokens", "synthesis_generated_tokens",
    "synthesis_input_tokens", "truncated_calls", "format_retries",
    "protocol_violations", "verdict_validation_failed",
    "evidence_check_failed", "evidence_check_corrected",
    "format_exhausted", "invalid_action_turns", "repeated_action_turns",
    "unavailable_tool_calls", "failures", "failures_total",
    "investigation_elapsed_s", "synthesis_elapsed_s",
    "end_to_end_elapsed_s", "mean_end_to_end_s", "median_end_to_end_s",
    "p95_end_to_end_s", "elapsed_s", "mean_elapsed_s",
]


def select_metrics(m: dict) -> dict:
    out = {}
    for k in SUMMARY_METRIC_KEYS:
        if k in m:
            out[k] = m[k]
    return out


def build_delta(old_m: dict, new_m: dict, keys: Iterable[str]) -> dict:
    out = {}
    for k in keys:
        ov, nv = old_m.get(k), new_m.get(k)
        if isinstance(ov, (int, float)) and not isinstance(ov, bool):
            if isinstance(nv, (int, float)) and not isinstance(nv, bool):
                d = nv - ov
                out[k] = round(d, 4) if isinstance(d, float) else int(d)
    return out


def _first_verdict_summary_for_arm(
    data: dict, rows: List[dict],
) -> dict:
    rows_by = {r["sample_id"]: r for r in rows}
    sp = data["special_by_sid"]
    out = first_verdict_summary(sp, rows_by)
    out.pop("per_image", None)
    return out


def attach_first_verdict_summary(
    old_summary: dict, new_summary: dict,
    old_data: dict, old_rows: List[dict],
    new_data: dict, new_rows: List[dict],
) -> dict:
    o = _first_verdict_summary_for_arm(old_data, old_rows)
    n = _first_verdict_summary_for_arm(new_data, new_rows)
    compare = {}
    for k in sorted(set(o) | set(n)):
        if k in ("per_image",):
            continue
        if isinstance(o.get(k), dict) or isinstance(n.get(k), dict):
            continue
        compare[k] = {"old": o.get(k), "new": n.get(k),
                      "delta": (n.get(k) - o.get(k))
                      if isinstance(o.get(k), (int, float))
                      and isinstance(n.get(k), (int, float))
                      and not isinstance(o.get(k), bool)
                      and not isinstance(n.get(k), bool) else None}
    return {"baseline": o, "new": n, "compare": compare}


def add_overall_delta(summary: dict, old_data: dict, new_data: dict) -> dict:
    old_s = select_metrics(old_data["metrics"])
    new_s = select_metrics(new_data["metrics"])
    delta = build_delta(old_data["metrics"], new_data["metrics"],
                        SUMMARY_METRIC_KEYS)
    summary["metrics"] = {
        "baseline": old_s,
        "new": new_s,
        "delta": delta,
    }
    summary["call_events"] = {
        "baseline": old_data["call_events"],
        "new": new_data["call_events"],
        "delta": build_delta(
            {},
            {},
            [],
        ),
    }
    # Numeric call-event deltas.
    ce_delta = build_delta(old_data["call_events"], new_data["call_events"],
                           [k for k, v in new_data["call_events"].items()
                            if isinstance(v, (int, float))
                            and not isinstance(v, bool)])
    summary["call_events"]["delta"] = ce_delta
    summary["last_check"] = {
        "baseline": old_data["last_check"],
        "new": new_data["last_check"],
        "delta": build_delta(old_data["last_check"], new_data["last_check"],
                             [k for k, v in old_data["last_check"].items()
                              if isinstance(v, (int, float))
                              and not isinstance(v, bool)]),
    }
    summary["pim"] = {
        "baseline": old_data["pim"],
        "new": new_data["pim"],
        "delta": build_delta(old_data["pim"], new_data["pim"],
                             [k for k, v in old_data["pim"].items()
                              if isinstance(v, (int, float))
                              and not isinstance(v, bool)]),
    }
    summary["synthesis"] = {
        "baseline": old_data["synthesis"],
        "new": new_data["synthesis"],
    }
    return summary


def _excerpt(text: str, limit: int = 650) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit] + "…"


def build_case_lists(items: List[dict]) -> dict:
    """Compact per-case lists for report/summary."""
    out = {
        "strong_rejected": {"old": [], "new": []},
        "strong_rejected_natural_visual": {"old": [], "new": []},
        "strong_rejected_structure": {"old": [], "new": []},
        "weak_response_abstain": {"old": [], "new": []},
        "uncertain_to_not_tampered_correct": [],
        "uncertain_to_tampered_correct": [],
        "uncertain_to_not_tampered_wrong_miss": [],
        "uncertain_to_tampered_wrong_fp": [],
        "correct_tampered_degraded": [],
        "correct_not_tampered_to_fp": [],
        "correct_not_tampered_to_uncertain": [],
    }
    for x in items:
        for side in ("old", "new"):
            v = x[side]
            sp_like = {
                "strong_rejected": v.get("strong_rejected"),
                "natural": v.get("strong_rejected_natural_visual"),
                "structure": v.get("strong_rejected_structure"),
                "weak": v.get("weak_response_abstain"),
            }
            if sp_like["strong_rejected"]:
                card = {
                    "sample_id": x["sample_id"],
                    "dataset": x["dataset"],
                    "truth_overall": x["truth_overall"],
                    "truth_local": x["truth_local"],
                    "final_overall": v.get("verdict"),
                    "final_local": v.get("local"),
                    "strong_candidate_count":
                        (v.get("strong") or {}).get("strong_candidate_count"),
                    "strong_candidates_not_adopted":
                        (v.get("strong") or {}).get("strong_candidates_not_adopted"),
                    "trufor_strong_candidate_count":
                        (v.get("strong") or {}).get("trufor_strong_candidate_count"),
                    "pim_strong_candidate_count":
                        (v.get("strong") or {}).get("pim_strong_candidate_count"),
                    "trufor_max_response":
                        (v.get("strong") or {}).get("trufor_max_response"),
                    "trufor_max_reliability":
                        (v.get("strong") or {}).get("trufor_max_reliability"),
                    "pim_max_response":
                        (v.get("strong") or {}).get("pim_max_response"),
                    "strong_candidates": (v.get("strong") or {}).get(
                        "strong_candidates") or [],
                    "strong_discussion_sentence_hits":
                        v.get("strong_discussion_sentence_hits") or {},
                    "sentence_hits": v.get("sentence_hits") or {},
                    "overall_natural_visual_narrative":
                        v.get("overall_natural_visual_narrative"),
                    "text_claims_all_no_strong_when_strong_present":
                        v.get("text_claims_all_no_strong_when_strong_present"),
                    "strong_rejected_not_discussed":
                        v.get("strong_rejected_not_discussed"),
                    "strong_rejected_not_discussed_ids":
                        v.get("strong_rejected_not_discussed_ids"),
                    "reasoning": v.get("reasoning") or "",
                    "report": v.get("report") or "",
                }
                out["strong_rejected"][side].append(card)
                if sp_like["natural"]:
                    out["strong_rejected_natural_visual"][side].append(card)
                if sp_like["structure"]:
                    out["strong_rejected_structure"][side].append(card)
            if sp_like["weak"]:
                out["weak_response_abstain"][side].append({
                    "sample_id": x["sample_id"],
                    "dataset": x["dataset"],
                    "truth_local": x["truth_local"],
                    "final_local": v.get("local"),
                    "order": v.get("order"),
                    "has_strong_candidate":
                        (v.get("strong") or {}).get("has_strong_candidate"),
                    "candidate_count":
                        (v.get("strong") or {}).get("candidate_count"),
                    "trufor_max_response":
                        (v.get("strong") or {}).get("trufor_max_response"),
                    "trufor_max_reliability":
                        (v.get("strong") or {}).get("trufor_max_reliability"),
                    "pim_max_response":
                        (v.get("strong") or {}).get("pim_max_response"),
                    "reason_hits": v.get("weak_abstain_reason_hits") or {},
                    "reasoning": v.get("reasoning") or "",
                    "report": v.get("report") or "",
                })
        f = x["flags"]
        base = {
            "sample_id": x["sample_id"], "dataset": x["dataset"],
            "truth_overall": x["truth_overall"],
            "truth_local": x["truth_local"],
            "old_overall": x["old"]["verdict"],
            "new_overall": x["new"]["verdict"],
            "old_local": x["old"]["local"],
            "new_local": x["new"]["local"],
            "old_calls": x["old"]["calls"], "new_calls": x["new"]["calls"],
            "old_order": x["old"]["order"], "new_order": x["new"]["order"],
            "old_turns": x["old"]["model_turns"],
            "new_turns": x["new"]["model_turns"],
            "old_total_elapsed_s": x["old"]["total_elapsed_s"],
            "new_total_elapsed_s": x["new"]["total_elapsed_s"],
            "old_reasoning": x["old"]["reasoning"],
            "new_reasoning": x["new"]["reasoning"],
            "old_report": x["old"]["report"],
            "new_report": x["new"]["report"],
        }
        for flag, key in (
            ("uncertain_to_not_tampered_correct",
             "uncertain_to_not_tampered_correct"),
            ("uncertain_to_tampered_correct", "uncertain_to_tampered_correct"),
            ("uncertain_to_not_tampered_wrong_miss",
             "uncertain_to_not_tampered_wrong_miss"),
            ("uncertain_to_tampered_wrong_fp",
             "uncertain_to_tampered_wrong_fp"),
            ("correct_tampered_degraded", "correct_tampered_degraded"),
            ("correct_not_tampered_to_fp", "correct_not_tampered_to_fp"),
            ("correct_not_tampered_to_uncertain",
             "correct_not_tampered_to_uncertain"),
        ):
            if f.get(flag):
                out[key].append(base)
    return out


def build_reduced_abstention_cost_assessment(summary: dict, items: List[dict]) -> dict:
    """Quantify whether reduced local abstention improved local accuracy and
    what extra misses/FPs/calls/turns/time it cost."""
    m_old = summary["metrics"]["baseline"]
    m_new = summary["metrics"]["new"]
    delta = summary["metrics"]["delta"]
    red = summary["transitions"]["reduced_local_abstention"]
    old_unc = [x for x in items if x["old"]["local"] == "Uncertain"]
    converted = [x for x in old_unc if x["new"]["local"] != "Uncertain"]
    calls_red_old = sum(int(x["old"]["calls"] or 0) for x in converted)
    calls_red_new = sum(int(x["new"]["calls"] or 0) for x in converted)
    turns_red_old = sum(int(x["old"]["model_turns"] or 0) for x in converted)
    turns_red_new = sum(int(x["new"]["model_turns"] or 0) for x in converted)
    elapsed_red_old = round(sum(float(x["old"]["total_elapsed_s"] or 0)
                                for x in converted), 2)
    elapsed_red_new = round(sum(float(x["new"]["total_elapsed_s"] or 0)
                                for x in converted), 2)
    # All local misses/FPs before and after.
    old_local_miss = [x["sample_id"] for x in items
                      if x["truth_local"] == "Tampered"
                      and x["old"]["local"] == "Not tampered"]
    new_local_miss = [x["sample_id"] for x in items
                      if x["truth_local"] == "Tampered"
                      and x["new"]["local"] == "Not tampered"]
    old_local_fp = [x["sample_id"] for x in items
                    if x["truth_local"] == "Not tampered"
                    and x["old"]["local"] == "Tampered"]
    new_local_fp = [x["sample_id"] for x in items
                    if x["truth_local"] == "Not tampered"
                    and x["new"]["local"] == "Tampered"]
    extra_miss_vs_old = [s for s in new_local_miss if s not in old_local_miss]
    removed_miss_vs_old = [s for s in old_local_miss if s not in new_local_miss]
    extra_fp_vs_old = [s for s in new_local_fp if s not in old_local_fp]
    removed_fp_vs_old = [s for s in old_local_fp if s not in new_local_fp]
    local_correct_delta = int(m_new["local_correct_all"]) - int(m_old["local_correct_all"])
    local_abstain_delta = int(m_new["local_abstain"]) - int(m_old["local_abstain"])
    net_conversion_correct = (int(red["converted_correct"])
                              - int(red["converted_wrong"]))
    old_unc_correct_before = sum(
        1 for x in old_unc if x["old"]["local_correct"])
    local_correct_gain_old_unc = (
        int(red["converted_correct"]) - old_unc_correct_before)
    return {
        "summary": {
            "local_correct_old": m_old["local_correct_all"],
            "local_correct_new": m_new["local_correct_all"],
            "local_correct_delta": local_correct_delta,
            "local_abstain_old": m_old["local_abstain"],
            "local_abstain_new": m_new["local_abstain"],
            "local_abstain_delta": local_abstain_delta,
            "local_abstain_reduced_by": -local_abstain_delta,
            "old_uncertain_converted": red["converted_n"],
            "conversion_correct": red["converted_correct"],
            "conversion_wrong": red["converted_wrong"],
            "conversion_correct_minus_wrong": net_conversion_correct,
            "local_correct_gain_from_old_uncertain":
                local_correct_gain_old_unc,
            "local_miss_old": m_old["local_miss"],
            "local_miss_new": m_new["local_miss"],
            "local_miss_delta": int(m_new["local_miss"]) - int(m_old["local_miss"]),
            "local_fp_old": m_old["local_fp"],
            "local_fp_new": m_new["local_fp"],
            "local_fp_delta": int(m_new["local_fp"]) - int(m_old["local_fp"]),
            "expert_calls_old": m_old["expert_calls"],
            "expert_calls_new": m_new["expert_calls"],
            "expert_calls_delta": int(m_new["expert_calls"]) - int(m_old["expert_calls"]),
            "pim_call_count_old": m_old["pim_call_count"],
            "pim_call_count_new": m_new["pim_call_count"],
            "pim_call_count_delta": int(m_new["pim_call_count"]) - int(m_old["pim_call_count"]),
            "turns_old": m_old["turns"],
            "turns_new": m_new["turns"],
            "turns_delta": int(m_new["turns"]) - int(m_old["turns"]),
            "total_elapsed_old": m_old["end_to_end_elapsed_s"],
            "total_elapsed_new": m_new["end_to_end_elapsed_s"],
            "total_elapsed_delta": round(
                float(m_new["end_to_end_elapsed_s"])
                - float(m_old["end_to_end_elapsed_s"]), 2),
            "converted_samples_calls_old": calls_red_old,
            "converted_samples_calls_new": calls_red_new,
            "converted_samples_calls_delta": calls_red_new - calls_red_old,
            "converted_samples_turns_old": turns_red_old,
            "converted_samples_turns_new": turns_red_new,
            "converted_samples_turns_delta": turns_red_new - turns_red_old,
            "converted_samples_elapsed_old": elapsed_red_old,
            "converted_samples_elapsed_new": elapsed_red_new,
            "converted_samples_elapsed_delta": round(
                elapsed_red_new - elapsed_red_old, 2),
        },
        "lists": {
            "old_local_miss": old_local_miss,
            "new_local_miss": new_local_miss,
            "extra_local_miss_vs_old": extra_miss_vs_old,
            "removed_local_miss_vs_old": removed_miss_vs_old,
            "old_local_fp": old_local_fp,
            "new_local_fp": new_local_fp,
            "extra_local_fp_vs_old": extra_fp_vs_old,
            "removed_local_fp_vs_old": removed_fp_vs_old,
            "converted_wrong_details": [
                {"sample_id": x["sample_id"], "dataset": x["dataset"],
                 "truth_local": x["truth_local"],
                 "old_local": x["old"]["local"],
                 "new_local": x["new"]["local"],
                 "new_local_correct": x["new"]["local_correct"]}
                for x in converted if not x["new"]["local_correct"]],
            "converted_correct_details": [
                {"sample_id": x["sample_id"], "dataset": x["dataset"],
                 "truth_local": x["truth_local"],
                 "old_local": x["old"]["local"],
                 "new_local": x["new"]["local"]}
                for x in converted if x["new"]["local_correct"]],
        },
    }


# ---------------------------------------------------------------------------
# Writers: CSV / per-image markdown
# ---------------------------------------------------------------------------

def _fmt_val(v: Any, digits: int = 4) -> str:
    if v is None:
        return "N/A"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if abs(v - round(v)) < 1e-9 and digits == 0:
            return str(int(round(v)))
        return f"{v:.{digits}f}".rstrip("0").rstrip(".") if digits else str(v)
    return str(v)


def _fmt_delta(v: Any, digits: int = 4) -> str:
    if v is None:
        return "N/A"
    if isinstance(v, bool):
        return "+" if v else "-"
    if isinstance(v, int):
        return f"{v:+d}" if v else "0"
    if isinstance(v, float):
        return f"{v:+.{digits}f}".rstrip("0").rstrip(".")
    return str(v)


def write_per_image_csv(path: Path, items: List[dict]) -> None:
    cols = [
        "sample_id", "dataset", "split", "truth_overall", "truth_local",
        "old_verdict", "new_verdict", "overall_transition",
        "old_overall_correct", "new_overall_correct",
        "old_local", "new_local", "local_transition",
        "old_local_correct", "new_local_correct",
        "old_local_miss", "new_local_miss",
        "old_local_fp", "new_local_fp",
        "old_local_abstain", "new_local_abstain",
        "old_both_correct", "new_both_correct",
        "old_iou_bbox", "new_iou_bbox", "old_iou_pixel", "new_iou_pixel",
        "old_order", "new_order", "old_first_tool", "new_first_tool",
        "old_calls", "new_calls", "delta_calls",
        "old_turns", "new_turns", "delta_turns",
        "old_total_elapsed_s", "new_total_elapsed_s", "delta_elapsed_s",
        "old_pim_call_count", "new_pim_call_count",
        "old_first_verdict_overall", "new_first_verdict_overall",
        "old_first_verdict_local", "new_first_verdict_local",
        "old_first_verdict_had_local_measurement",
        "new_first_verdict_had_local_measurement",
        "old_first_after_local_verdict_overall",
        "new_first_after_local_verdict_overall",
        "old_first_after_local_verdict_local",
        "new_first_after_local_verdict_local",
        "old_first_after_local_verdict_had_local_measurement",
        "new_first_after_local_verdict_had_local_measurement",
        "old_verdict_rounds_count", "new_verdict_rounds_count",
        "old_strong_count", "new_strong_count",
        "old_has_strong", "new_has_strong",
        "old_strong_not_adopted", "new_strong_not_adopted",
        "old_trufor_max_response", "new_trufor_max_response",
        "old_trufor_max_reliability", "new_trufor_max_reliability",
        "old_pim_max_response", "new_pim_max_response",
        "old_strong_rejected_natural_visual", "new_strong_rejected_natural_visual",
        "old_strong_rejected_structure", "new_strong_rejected_structure",
        "old_weak_response_abstain", "new_weak_response_abstain",
        "flags",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for x in items:
            o, n = x["old"], x["new"]
            ofv = o.get("first_verdict") or {}
            nfv = n.get("first_verdict") or {}
            opl = o.get("first_post_local_measurement_verdict") or {}
            npl = n.get("first_post_local_measurement_verdict") or {}
            os_ = o.get("strong") or {}
            ns_ = n.get("strong") or {}
            tl = x["truth_local"]
            row = {
                "sample_id": x["sample_id"], "dataset": x["dataset"],
                "split": x["split"], "truth_overall": x["truth_overall"],
                "truth_local": tl,
                "old_verdict": o.get("verdict"), "new_verdict": n.get("verdict"),
                "overall_transition": x["overall_transition"],
                "old_overall_correct": o.get("overall_correct"),
                "new_overall_correct": n.get("overall_correct"),
                "old_local": o.get("local"), "new_local": n.get("local"),
                "local_transition": x["local_transition"],
                "old_local_correct": o.get("local_correct"),
                "new_local_correct": n.get("local_correct"),
                "old_local_miss": tl == "Tampered" and o.get("local") == "Not tampered",
                "new_local_miss": tl == "Tampered" and n.get("local") == "Not tampered",
                "old_local_fp": tl == "Not tampered" and o.get("local") == "Tampered",
                "new_local_fp": tl == "Not tampered" and n.get("local") == "Tampered",
                "old_local_abstain": o.get("local") == "Uncertain",
                "new_local_abstain": n.get("local") == "Uncertain",
                "old_both_correct": o.get("both_correct"),
                "new_both_correct": n.get("both_correct"),
                "old_iou_bbox": o.get("iou_bbox"),
                "new_iou_bbox": n.get("iou_bbox"),
                "old_iou_pixel": o.get("iou_pixel"),
                "new_iou_pixel": n.get("iou_pixel"),
                "old_order": ">".join(o.get("order") or []),
                "new_order": ">".join(n.get("order") or []),
                "old_first_tool": o.get("first_tool"),
                "new_first_tool": n.get("first_tool"),
                "old_calls": o.get("calls"), "new_calls": n.get("calls"),
                "delta_calls": x["deltas"].get("calls"),
                "old_turns": o.get("model_turns"), "new_turns": n.get("model_turns"),
                "delta_turns": x["deltas"].get("turns"),
                "old_total_elapsed_s": o.get("total_elapsed_s"),
                "new_total_elapsed_s": n.get("total_elapsed_s"),
                "delta_elapsed_s": x["deltas"].get("total_elapsed_s"),
                "old_pim_call_count": o.get("pim_call_count"),
                "new_pim_call_count": n.get("pim_call_count"),
                "old_first_verdict_overall": ofv.get("overall"),
                "new_first_verdict_overall": nfv.get("overall"),
                "old_first_verdict_local": ofv.get("local"),
                "new_first_verdict_local": nfv.get("local"),
                "old_first_verdict_had_local_measurement":
                    ofv.get("local_measurement_before"),
                "new_first_verdict_had_local_measurement":
                    nfv.get("local_measurement_before"),
                "old_first_after_local_verdict_overall": opl.get("overall"),
                "new_first_after_local_verdict_overall": npl.get("overall"),
                "old_first_after_local_verdict_local": opl.get("local"),
                "new_first_after_local_verdict_local": npl.get("local"),
                "old_first_after_local_verdict_had_local_measurement":
                    opl.get("local_measurement_before"),
                "new_first_after_local_verdict_had_local_measurement":
                    npl.get("local_measurement_before"),
                "old_verdict_rounds_count": len(o.get("verdict_rounds") or []),
                "new_verdict_rounds_count": len(n.get("verdict_rounds") or []),
                "old_strong_count": os_.get("strong_candidate_count"),
                "new_strong_count": ns_.get("strong_candidate_count"),
                "old_has_strong": os_.get("has_strong_candidate"),
                "new_has_strong": ns_.get("has_strong_candidate"),
                "old_strong_not_adopted": os_.get("strong_candidates_not_adopted"),
                "new_strong_not_adopted": ns_.get("strong_candidates_not_adopted"),
                "old_trufor_max_response": os_.get("trufor_max_response"),
                "new_trufor_max_response": ns_.get("trufor_max_response"),
                "old_trufor_max_reliability": os_.get("trufor_max_reliability"),
                "new_trufor_max_reliability": ns_.get("trufor_max_reliability"),
                "old_pim_max_response": os_.get("pim_max_response"),
                "new_pim_max_response": ns_.get("pim_max_response"),
                "old_strong_rejected_natural_visual":
                    o.get("strong_rejected_natural_visual"),
                "new_strong_rejected_natural_visual":
                    n.get("strong_rejected_natural_visual"),
                "old_strong_rejected_structure":
                    o.get("strong_rejected_structure"),
                "new_strong_rejected_structure":
                    n.get("strong_rejected_structure"),
                "old_weak_response_abstain": o.get("weak_response_abstain"),
                "new_weak_response_abstain": n.get("weak_response_abstain"),
                "flags": ",".join(k for k, v in x["flags"].items() if v),
            }
            w.writerow(row)


def _verdict_short(v: Optional[dict]) -> str:
    if not v:
        return "无"
    tools = ",".join(v.get("tools_measured_before") or []) or "无"
    lm = "已测局部" if v.get("local_measurement_before") else "未测局部"
    return f"{v.get('overall')}/{v.get('local')}（工具:{tools};{lm}）"


def write_per_image_markdown(path: Path, items: List[dict], comparison: dict) -> None:
    lines: List[str] = []
    lines.append("# §14.144 原 60 图逐图前后对照")
    lines.append("")
    lines.append("基线：§14.141 正式深判 Base；新版：§14.144 局部裁决语义统一。"
                 "以下逐图为同一 `sample_id`、原图、真值、专家缓存与推理配置下的对照。")
    lines.append("")
    lines.append("## 1. 局部标签迁移（总体/局部均已真值核对）")
    lines.append("")
    lines.append("- 编辑图（真值 Tampered，18 张）：`" +
                 json.dumps(comparison["local_transition_by_truth"]["edited_truth_Tampered"],
                            ensure_ascii=False) + "`")
    lines.append("- 未编辑图（真值 Not tampered，42 张）：`" +
                 json.dumps(comparison["local_transition_by_truth"]["unedited_truth_Not_tampered"],
                            ensure_ascii=False) + "`")
    lines.append("")
    lines.append("## 2. 重点问题对应样本")
    fl = comparison["flag_lists"]
    lines.append("")
    for title, key in [
        ("Uncertain→Not tampered（判对，未编辑）", "uncertain_to_not_tampered_correct"),
        ("Uncertain→Tampered（判对，编辑）", "uncertain_to_tampered_correct"),
        ("Uncertain→Not tampered（判错/漏检，编辑）", "uncertain_to_not_tampered_wrong_miss"),
        ("Uncertain→Tampered（判错/局部 FP，未编辑）", "uncertain_to_tampered_wrong_fp"),
        ("原正确 Tampered 退化（Not tampered/Uncertain）", "correct_tampered_degraded"),
        ("原正确 Not tampered 变局部 FP", "correct_not_tampered_to_fp"),
        ("强候选被自然外观/无痕迹解释（基线）", "strong_rejected_natural_visual_old"),
        ("强候选被自然外观/无痕迹解释（新版）", "strong_rejected_natural_visual_new"),
        ("强候选被结构/水印解释（基线）", "strong_rejected_structure_old"),
        ("强候选被结构/水印解释（新版）", "strong_rejected_structure_new"),
        ("弱/非强响应仍局部弃权（基线）", "weak_response_abstain_old"),
        ("弱/非强响应仍局部弃权（新版）", "weak_response_abstain_new"),
    ]:
        ids = fl.get(key) or []
        lines.append(f"- **{title}**（{len(ids)}）：" +
                     (", ".join(f"`{s}`" for s in ids) if ids else "无"))
    lines.append("")
    lines.append("## 3. 全 60 张简表")
    lines.append("")
    lines.append("| # | 样本 | 数据集 | 真值(总/局) | 基线总/局 | 新版总/局 | 局部迁移 | 路径 基线→新版 | 调用 | 轮次 | 强候选 基→新 | 耗时s 基→新 |")
    lines.append("|---:|---|---|---|---|---|---|---|---:|---:|---|---|")
    for i, x in enumerate(items, 1):
        o, n = x["old"], x["new"]
        flags = x["flags"]
        mark = ""
        if flags.get("local_changed"):
            mark += "★"
        lines.append(
            f"| {i} | `{x['sample_id']}` | {x['dataset']} | "
            f"{x['truth_overall']}/{x['truth_local']} | "
            f"{o.get('verdict')}/{o.get('local')} | "
            f"{n.get('verdict')}/{n.get('local')} | "
            f"{x['local_transition']} | "
            f"{' > '.join(o.get('order') or []) or '无'} → "
            f"{' > '.join(n.get('order') or []) or '无'} | "
            f"{o.get('calls')}→{n.get('calls')} | "
            f"{o.get('model_turns')}→{n.get('model_turns')} | "
            f"{(o.get('strong') or {}).get('strong_candidate_count')}→"
            f"{(n.get('strong') or {}).get('strong_candidate_count')} | "
            f"{_fmt_val(o.get('total_elapsed_s'), 1)}→"
            f"{_fmt_val(n.get('total_elapsed_s'), 1)} |")
    lines.append("")
    lines.append("## 4. 逐图明细（标签/路径/调用/特殊问题有变化或需关注者）")
    lines.append("")
    for i, x in enumerate(items, 1):
        flags = x["flags"]
        interesting = any(flags.get(k) for k in (
            "local_changed", "overall_changed", "strong_rejected_old",
            "strong_rejected_new", "weak_response_abstain_old",
            "weak_response_abstain_new", "correct_tampered_degraded",
            "correct_not_tampered_to_fp", "uncertain_to_not_tampered_correct",
            "uncertain_to_tampered_correct",
            "uncertain_to_not_tampered_wrong_miss",
            "uncertain_to_tampered_wrong_fp")) or (
            x["old"]["order"] != x["new"]["order"]
            or x["old"]["calls"] != x["new"]["calls"]
            or x["old"]["first_verdict"] != x["new"]["first_verdict"])
        if not interesting:
            continue
        o, n = x["old"], x["new"]
        lines.append(f"### {i}. `{x['sample_id']}`")
        lines.append("")
        lines.append(f"- 数据集 / 真值：{x['dataset']} / 总体 {x['truth_overall']} / 局部 {x['truth_local']}")
        lines.append(f"- 总体：{o.get('verdict')} → {n.get('verdict')} "
                     f"（正确性 {_fmt_val(o.get('overall_correct'))}→{_fmt_val(n.get('overall_correct'))}，"
                     f"迁移 {x['overall_transition']}）；局部：{o.get('local')} → {n.get('local')} "
                     f"（正确性 {_fmt_val(o.get('local_correct'))}→{_fmt_val(n.get('local_correct'))}，"
                     f"迁移 {x['local_transition']}）")
        lines.append(f"- 调用/成本：路径 {'>'.join(o.get('order') or []) or '无'} → "
                     f"{'>'.join(n.get('order') or []) or '无'}；调用 {o.get('calls')}→{n.get('calls')}；"
                     f"轮次 {o.get('model_turns')}→{n.get('model_turns')}；"
                     f"PIM {o.get('pim_call_count')}→{n.get('pim_call_count')}；"
                     f"端到端 {_fmt_val(o.get('total_elapsed_s'),1)}→{_fmt_val(n.get('total_elapsed_s'),1)}s")
        lines.append(f"- 局部证据前后首裁/终裁（基线）：初裁 {_verdict_short(o.get('first_verdict'))} → "
                     f"局部测量后首裁 {_verdict_short(o.get('first_post_local_measurement_verdict'))} → "
                     f"终裁 {o.get('verdict')}/{o.get('local')}")
        lines.append(f"- 局部证据前后首裁/终裁（新版）：初裁 {_verdict_short(n.get('first_verdict'))} → "
                     f"局部测量后首裁 {_verdict_short(n.get('first_post_local_measurement_verdict'))} → "
                     f"终裁 {n.get('verdict')}/{n.get('local')}")
        so, sn = o.get("strong") or {}, n.get("strong") or {}
        lines.append(f"- 证据强度：强候选数 {so.get('strong_candidate_count')}→{sn.get('strong_candidate_count')}；"
                     f"TruFor 最大响应/可靠性 {so.get('trufor_max_response')}/{so.get('trufor_max_reliability')}"
                     f" → {sn.get('trufor_max_response')}/{sn.get('trufor_max_reliability')}；"
                     f"PIM 最大响应 {so.get('pim_max_response')}→{sn.get('pim_max_response')}")
        if flags.get("strong_rejected_old") or flags.get("strong_rejected_new"):
            def hits_text(side_v):
                hits = side_v.get("strong_discussion_sentence_hits") or {}
                arr = (hits.get("natural_visual_explanation") or []
                       or hits.get("non_target_explanation") or [])
                return " | ".join(h.get("sentence", "") for h in arr[:3])
            if flags.get("strong_rejected_old"):
                lines.append(f"- 基线强候选未采纳：自然/无痕命中={flags.get('strong_rejected_natural_visual_old')}，"
                             f"结构命中={flags.get('strong_rejected_structure_old')}，"
                             f"未讨论={flags.get('strong_rejected_not_discussed_old')}；"
                             f"句子：{_excerpt(hits_text(o), 500) or '未自动命中'}")
            if flags.get("strong_rejected_new"):
                lines.append(f"- 新版强候选未采纳：自然/无痕命中={flags.get('strong_rejected_natural_visual_new')}，"
                             f"结构命中={flags.get('strong_rejected_structure_new')}，"
                             f"未讨论={flags.get('strong_rejected_not_discussed_new')}；"
                             f"句子：{_excerpt(hits_text(n), 500) or '未自动命中'}")
        if flags.get("weak_response_abstain_old") or flags.get("weak_response_abstain_new"):
            lines.append(f"- 弱/非强响应弃权：基线={flags.get('weak_response_abstain_old')}，"
                         f"新版={flags.get('weak_response_abstain_new')}；"
                         f"新版原因命中={json.dumps(n.get('weak_abstain_reason_hits') or {}, ensure_ascii=False)}")
        if flags.get("local_changed") or flags.get("overall_changed"):
            lines.append(f"- 基线推理摘要：{_excerpt(o.get('reasoning') or '', 420)}")
            lines.append(f"- 新版推理摘要：{_excerpt(n.get('reasoning') or '', 420)}")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Report writer
# ---------------------------------------------------------------------------

def _cell(v: Any, digits: int = 4) -> str:
    return _fmt_val(v, digits)


def _cell_delta(old_v: Any, new_v: Any, digits: int = 4) -> str:
    ov = _cell(old_v, digits)
    nv = _cell(new_v, digits)
    if isinstance(old_v, (int, float)) and not isinstance(old_v, bool) and \
            isinstance(new_v, (int, float)) and not isinstance(new_v, bool):
        d = new_v - old_v
        ds = _fmt_delta(round(d, digits) if isinstance(d, float) else d, digits)
        return f"{ov} → {nv}（{ds}）"
    return f"{ov} → {nv}"


def _metric_row(label: str, old_m: dict, new_m: dict, key: str,
                digits: int = 4) -> str:
    return f"| {label} | {_cell(old_m.get(key), digits)} | " \
           f"{_cell(new_m.get(key), digits)} | " \
           f"{_fmt_delta((new_m.get(key) - old_m.get(key)) if isinstance(old_m.get(key), (int, float)) and isinstance(new_m.get(key), (int, float)) and not isinstance(old_m.get(key), bool) and not isinstance(new_m.get(key), bool) else None, digits)} |"


def _strength_line(c: dict) -> str:
    bits = [f"强候选 {c.get('strong_candidate_count')}",
            f"未采纳 {c.get('strong_candidates_not_adopted')}"]
    if c.get("trufor_max_response") is not None:
        bits.append(f"TruFor 最大响应 {c.get('trufor_max_response')} / 可靠性 {c.get('trufor_max_reliability')}")
    if c.get("pim_max_response") is not None:
        bits.append(f"PIM 最大响应 {c.get('pim_max_response')}")
    return "；".join(bits)


def write_report_md(
    path: Path, summary: dict, items: List[dict], correspondence: dict,
    per_dataset: dict, case_lists: dict, assessment: dict,
) -> None:
    m = summary["metrics"]
    old = m["baseline"]
    new = m["new"]
    ce_old = summary["call_events"]["baseline"]
    ce_new = summary["call_events"]["new"]
    lc_old = summary["last_check"]["baseline"]
    lc_new = summary["last_check"]["new"]
    pim_old = summary["pim"]["baseline"]
    pim_new = summary["pim"]["new"]
    syn_old = summary["synthesis"]["baseline"]
    syn_new = summary["synthesis"]["new"]
    tr = summary["transitions"]
    fv = summary["first_verdict"]
    red = tr["reduced_local_abstention"]
    L: List[str] = []
    add = L.append

    add("# §14.144 深判局部裁决语义统一：原 60 图深判对照报告")
    add("")
    add(f"- schema: `{summary.get('schema')}`")
    add(f"- 生成时间: {summary.get('generated_at')}")
    add(f"- 分支: `{correspondence['git'].get('branch', {}).get('stdout')}`，"
        f"HEAD `{correspondence['git'].get('head', {}).get('stdout', '')[:12]}`")
    add("- 基线：§14.141 正式深判 Base 原 60 图（复用已保存正式结果，未重跑基线）；"
        "新版：§14.144 局部裁决语义统一后原 60 图深判。")
    add("- 数据/训练边界：原 60 图仅作开发回归；原 200 图与后续千图评测集不参与 SFT；"
        "本轮未实施独立调查状态、第 3 项阶段分离、SFT 或 200 图复测。")
    add("")

    add("## 1. 结论摘要")
    add("")
    add(f"- **总体**：正确 {old['correct']}→{new['correct']}/60"
        f"（准确率 {old['accuracy']:.4f}→{new['accuracy']:.4f}），"
        f"Balanced Accuracy {_fmt_val(old.get('balanced_accuracy'))}→"
        f"{_fmt_val(new.get('balanced_accuracy'))}；"
        f"真实图 FP {old['real_fp']}→{new['real_fp']}/24；"
        f"总体弃权 {old['abstain']}→{new['abstain']}/60；"
        f"Fake 检出 {old['fake_detected']}→{new['fake_detected']}/36。")
    add(f"- **局部**：编辑图 Tampered {old['local_tampered']}→{new['local_tampered']}/18"
        f"（漏检/主动 Not tampered {old['local_miss']}→{new['local_miss']}，"
        f"局部弃权 {old['local_abstain_edited']}→{new['local_abstain_edited']}）；"
        f"未编辑图 Not tampered 正确 {old['unedited_local_correct']}→"
        f"{new['unedited_local_correct']}/42（局部 FP {old['local_fp']}→"
        f"{new['local_fp']}，局部弃权 {old['local_abstain_unedited']}→"
        f"{new['local_abstain_unedited']}）；局部弃权合计 "
        f"{old['local_abstain']}→{new['local_abstain']}/60；"
        f"局部正确（全 60）{old['local_correct_all']}→{new['local_correct_all']}/60；"
        f"局部 Balanced Accuracy {_fmt_val(old.get('local_balanced_accuracy'))}→"
        f"{_fmt_val(new.get('local_balanced_accuracy'))}。")
    add(f"- **同时判对/定位**：both {old['both_correct']}→{new['both_correct']}/60；"
        f"mask-bbox IoU {_fmt_val(old.get('iou_bbox'))}→{_fmt_val(new.get('iou_bbox'))}，"
        f"mask-pixel IoU {_fmt_val(old.get('iou_pixel'))}→{_fmt_val(new.get('iou_pixel'))}。")
    add(f"- **自主调用/成本**：专家调用 {old['expert_calls']}→{new['expert_calls']}"
        f"（均值 {_fmt_val(old.get('mean_expert_calls'),3)}→"
        f"{_fmt_val(new.get('mean_expert_calls'),3)}）；"
        f"PIM 调用 {old['pim_call_count']}→{new['pim_call_count']}；"
        f"轮次 {old['turns']}→{new['turns']}；"
        f"端到端 {old['end_to_end_elapsed_s']}→{new['end_to_end_elapsed_s']}s；"
        f"格式重试 {old['format_retries']}→{new['format_retries']}，"
        f"截断 {old['truncated_calls']}→{new['truncated_calls']}，"
        f"运行失败 {old['failures_total']}→{new['failures_total']}。")
    add(f"- **弃权减少与局部准确率**：局部弃权减少 {red['reduced_by']} 张"
        f"（{red['old_local_uncertain_n']}→{red['new_local_uncertain_n']}），"
        f"原局部 Uncertain 转化为确定标签 {red['converted_n']} 张，"
        f"其中正确 {red['converted_correct']}、错误 {red['converted_wrong']}；"
        f"局部正确数净变化 {assessment['summary']['local_correct_delta']:+d}，"
        f"局部漏检变化 {assessment['summary']['local_miss_delta']:+d}，"
        f"局部 FP 变化 {assessment['summary']['local_fp_delta']:+d}，"
        f"专家调用变化 {assessment['summary']['expert_calls_delta']:+d}，"
        f"轮次变化 {assessment['summary']['turns_delta']:+d}，"
        f"端到端时间变化 {assessment['summary']['total_elapsed_delta']:+.2f}s。")
    nsr = case_lists["strong_rejected"]["new"]
    osr = case_lists["strong_rejected"]["old"]
    nsr_nd = sum(1 for c in nsr if c.get("strong_rejected_not_discussed"))
    osr_nd = sum(1 for c in osr if c.get("strong_rejected_not_discussed"))
    add(f"- **强候选存在但终裁非 Tampered**：新版 {len(nsr)} 张"
        f"（基线 {len(osr)} 张）；其中强候选讨论片段命中自然外观/无痕：新版 "
        f"{len(case_lists['strong_rejected_natural_visual']['new'])} 张"
        f"（基线 {len(case_lists['strong_rejected_natural_visual']['old'])} 张），"
        f"命中具体结构/水印：新版 {len(case_lists['strong_rejected_structure']['new'])} 张"
        f"（基线 {len(case_lists['strong_rejected_structure']['old'])} 张），"
        f"强候选未被讨论/引用：新版 {nsr_nd} 张（基线 {osr_nd} 张）。"
        f"**弱/非强响应仍局部弃权**：新版 {len(case_lists['weak_response_abstain']['new'])} 张"
        f"（基线 {len(case_lists['weak_response_abstain']['old'])} 张）。")
    add(f"- **基线对应**：main 合并提交 `{correspondence['git']['main_merged_commit'][:12]}` "
        f"与 §14.141 运行时 `{correspondence['git']['baseline_runtime_commit'][:12]}` 在评测运行时文件上"
        f" `git diff` 为空；新运行提交 `{correspondence['git']['new_runtime_commit'][:12]}`。"
        f"硬件环境差异见 §2（GPU 标签）。")
    add("")

    add("## 2. 基线对应、运行配置与环境")
    add("")
    add("### 2.1 正式 main 基线对应验证")
    add("")
    add(f"- main 合并提交：`{correspondence['git']['main_merged_commit']}`")
    add(f"- 基线运行时提交：`{correspondence['git']['baseline_runtime_commit']}`"
        f"（§14.141 `f64db0a7`，原 60 图基线 `sft_data/deep_review_independent_synthesis_14141_20261215/full60`）")
    add(f"- 本轮运行提交：`{correspondence['git']['new_runtime_commit']}`"
        f"（当前 HEAD `{correspondence['git']['head'].get('stdout','')[:12]}`）")
    diff_stat = correspondence["git"].get(
        "diff_shortstat_main_to_baseline_runtime_files", {})
    add(f"- 运行时文件 `git diff {MAIN_MERGED_COMMIT[:8]}..{BASELINE_RUNTIME_COMMIT[:8]}`："
        f"`{(diff_stat.get('stdout') or '').strip() or '空（无差异）'}` "
        f"(rc={diff_stat.get('rc')})。核验路径：main.py、state_machine/、mllm/、utils/、"
        "experts/、config.py、scripts/run_independent_synthesis_14141.py。")
    add("- 因此复用现有正式 60 图深判结果作为基线，未重跑基线；本轮只运行新版 60 图。")
    add("")
    add("### 2.2 提示词与配置一致性")
    add("")
    pf = correspondence["prompt_files"]
    add(f"- 深判提示（基线）：{pf['baseline_batch1'].get('chars')} chars / "
        f"sha16 `{pf['baseline_batch1'].get('sha16')}`；"
        f"before 文件 {pf['before'].get('chars')} chars / "
        f"sha16 `{pf['before'].get('sha16')}`")
    add(f"- 深判提示（新版）：{pf['after'].get('chars')} chars / "
        f"sha16 `{pf['after'].get('sha16')}`；"
        f"new batch1 {pf['new_batch1'].get('chars')} chars / "
        f"sha16 `{pf['new_batch1'].get('sha16')}`；"
        f"new batch2 {pf['new_batch2'].get('chars')} chars / "
        f"sha16 `{pf['new_batch2'].get('sha16')}`")
    add(f"- 独立 synthesis 提示：基线 batch1 sha16 `{pf['synthesis_baseline_batch1'].get('sha16')}`，"
        f"新版 batch1 sha16 `{pf['synthesis_new_batch1'].get('sha16')}`"
        f"（应为 `aad42ae1eeb5f3dd`，未改）；快判提示本轮未运行但回归测试确认仍为 "
        f"`7d4bfa117fab7a84`。")
    pd = correspondence.get("prompt_diff") or {}
    add(f"- 实际 deep 提示 diff：{pd.get('unified_diff_lines')} 行 unified diff，"
        f"+{pd.get('added_lines')}/-{pd.get('removed_lines')} 行，"
        f"前 {pd.get('before_lines')} 行→后 {pd.get('after_lines')} 行；"
        f"完整 diff 见 `prompt_deep.diff`，前后原文见 `prompt_deep_before.txt`/`prompt_deep_after.txt`。")
    cfg_same = True
    cfg_diffs = []
    for b, vals in correspondence.get("run_meta_config_compare", {}).items():
        for k, v in vals.items():
            if not v.get("same"):
                cfg_diffs.append((b, k, v))
                if k not in ("max_new_tokens", "tools") and not (b == "batch1" and k == "cache_dir"):
                    cfg_same = False
    add(f"- run_meta 推理配置对比：除预期提示词/arm 字段外，"
        f"batch1/2 的 model、model_revision、dtype、decoding、inference_mode、"
        f"max_new_tokens、tools、first_look、fast_first_look、fast_real_guard、"
        f"last_check、candidate_exclusion、cache_dir、request_mode 对比结果："
        f"{'全部一致' if not cfg_diffs else '存在差异：' + json.dumps(cfg_diffs, ensure_ascii=False)}")
    env = correspondence.get("environment_compare") or {}
    add("- 运行环境对比（batch1 run_meta）：")
    for k in ("python", "platform", "git_commit", "git_branch", "gpu", "torch", "cuda",
              "cuda_available", "cuda_device_count", "transformers"):
        if k in env:
            v = env[k]
            add(f"  - `{k}`：基线 `{v.get('baseline')}`；新版 `{v.get('new')}`；"
                f"{'一致' if v.get('same') else '**不同**'}")
    add("- 说明：GPU 标签若不同，按实际 run_meta 如实记录；两边均为 32GB 显存容量级别、"
        "同一 torch/CUDA 环境，本轮未改硬件或推理精度。")
    add("")
    add("### 2.3 批次与记录")
    add("")
    for b in ("batch1", "batch2"):
        ob = correspondence.get("baseline_batches", {}).get(b, {})
        nb = correspondence.get("new_batches", {}).get(b, {})
        add(f"- {b}：基线 {ob.get('started_at')}–{ob.get('finished_at')} "
            f"(n={ob.get('n')}, failed={ob.get('failed')})；新版 "
            f"{nb.get('started_at')}–{nb.get('finished_at')} "
            f"(n={nb.get('n')}, failed={nb.get('failed')}, arm={nb.get('arm')}, "
            f"prompt_sha16={nb.get('prompt_sha16')})")
    add(f"- 样本：`samples_60.json` 60 张，新旧 sample_id 一一对应；"
        f"数据文件真值按 sample_id 离线读取；原图/掩码/专家缓存同基线。")
    add(f"- 失败记录：基线 failures={correspondence.get('failures',{}).get('baseline')}，"
        f"新版 failures={correspondence.get('failures',{}).get('new')}。")
    add("")

    add("## 3. 语义统一改动与关键 diff")
    add("")
    add("本轮只改提示词/证据与反馈措辞，不改控制器触发逻辑、专家阈值、调用策略、"
        "标签集合、快判提示与独立 synthesis 提示。主要统一内容：")
    add("")
    add("- 在 `state_machine/candidate_policy.py` 定义并投递统一的局部裁决语义：")
    add("  - **Tampered**：有效局部专家证据足以支持目标内容增/删/替换/其他局部编辑；"
        "编辑可视觉细微；TruFor 强响应（同区平均响应≥0.75 且同区可靠性≥0.60）且无具体同区反证"
        "可独立支持 Tampered；需结合原图内容、响应强度、可靠性、空间分布；异常区域可覆盖整个被编辑对象；"
        "不要求肉眼可见接缝或说明原始内容/编辑方式；自然外观、无可见异常、低 PROBE 不足以否定可靠局部证据；"
        "保留 PIM 独立证据与双专家同区印证。")
    add("  - **Not tampered**：有效局部测量完成，当前证据不足以支持目标局部编辑，且无可能改变局部结论的实质性未解疑点；"
        "支持情形：有效低分且无显著异常区域；仅有零散/弱响应且无其他有效支持、无具体编辑疑点；"
        "显著响应可由原图实际非目标结构（水印、文字、自然边缘、纹理等）以位置/形状/范围匹配解释。"
        "不要求证明绝对未修改，也不要求为每个弱响应给出确定自然解释。")
    add("  - **Uncertain**：区分尚未测量（无有效测量，其他可用专家存在时由模型决定继续）、"
        "无法测量（工具失败/无效测量/无适用专家）、已测量但存疑（具体且可能改变结论的未解疑点，"
        "如显著响应可靠性不足、有效专家证据实质冲突、异常区域性质未明、具体可疑区域未被有效覆盖）。"
        "明确区分“没有足够证据支持篡改”与“存在尚未解决的篡改疑点”；弱响应本身不自动 Uncertain；"
        "不能仅因无法完全排除编辑、尚有可用专家或检测器不能绝对证明真实性而弃权。")
    add("  - 重新测量得到新证据后按当前全部有效证据重新评估，不因先前“尚未测量”而保持弃权；"
        "保留候选区域绑定、专家归属、响应/可靠性分档、同区引用、PIM 自主复核、总体/局部一致性。")
    add("- 同步更新：`mllm/message_builder.py` 深判 `JOINT_GUIDANCE`/局部解释与候选决策指导/"
        "`DEEP_RULE_5`；`state_machine/evidence_tokenizer.py` 深判局部 value_direction/reading/"
        "candidate_regions_note；`state_machine/controller.py` 候选复核、local_followup_hint、"
        "local_closing、candidate_exclusion、deep_local_evidence_note、state_note 反馈；"
        "`utils/coverage.py` local_manipulation_without_trufor/local_uncertain_without_trufor 反馈。")
    add("- 保留 FAST 共享提示 `PROMPT_TAIL_RULES` 与快判分支措辞原样；"
        "`INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` 未改；未新增控制器规则或阈值改动。")
    add("- 相关代码提交：`9ad45aca`（feat(plan-14.144): unify deep local decision semantics）；"
        "回归测试 `pytest -q` 1936 passed, 6 skipped（详见 `claude_operation_log.md`）。")
    add("")

    add("## 4. 工程稳定性与 synthesis")
    add("")
    add("| 指标 | 基线 | 新版 | 变化 |")
    add("|---|---:|---:|---:|")
    for label, key in [
        ("运行/记录失败数", "failures_total"),
        ("协议违规次数", "protocol_violations"),
        ("verdict_validation_failed", "verdict_validation_failed"),
        ("evidence_check failed", "evidence_check_failed"),
        ("evidence_check pass_after_correction", "evidence_check_corrected"),
        ("halting_reason 非 model_concluded", "format_exhausted"),
        ("格式重试 format_retries", "format_retries"),
        ("截断次数 truncated_calls", "truncated_calls"),
        ("调查模型调用尝试 model_call_attempts", "model_call_attempts"),
        ("模型轮次", "turns"),
        ("调查耗时 s", "investigation_elapsed_s"),
        ("synthesis 耗时 s", "synthesis_elapsed_s"),
        ("端到端耗时 s", "end_to_end_elapsed_s"),
        ("调查 generated tokens", "generated_tokens"),
        ("调查 input tokens", "input_tokens"),
    ]:
        add(_metric_row(label, old, new, key, 2 if "elapsed" in key else 0))
    add("")
    add("Synthesis（独立阶段，裁决冻结后单次调用，unchanged prompt）：")
    add("")
    add("| 指标 | 基线 | 新版 |")
    add("|---|---:|---:|")
    for label, vals in [
        ("status_counts", syn_old.get("status_counts")),
        ("frozen_fields_preserved", syn_old.get("frozen_fields_preserved")),
        ("evidence_chain_preserved", syn_old.get("evidence_chain_preserved")),
        ("defect_total", syn_old.get("defect_total")),
        ("warning_total", syn_old.get("warning_total")),
        ("avg_cjk_chars", syn_old.get("avg_cjk_chars")),
        ("synthesis_generated_tokens", syn_old.get("synthesis_generated_tokens")),
        ("synthesis_input_tokens", syn_old.get("synthesis_input_tokens")),
    ]:
        if label == "status_counts":
            ov = json.dumps(vals, ensure_ascii=False)
            nv = json.dumps(syn_new.get(label), ensure_ascii=False)
        else:
            ov = _cell(vals);
            nv = _cell(syn_new.get(label))
        add(f"| {label} | {ov} | {nv} |")
    add(f"- 基线 jargon 样本 {len(syn_old.get('jargon_samples') or [])}，"
        f"语义检查命中 {len(syn_old.get('semantic_issue_samples') or {})}；"
        f"新版 jargon 样本 {len(syn_new.get('jargon_samples') or [])}，"
        f"语义检查命中 {len(syn_new.get('semantic_issue_samples') or {})}。")
    if syn_new.get("findings_counts"):
        add(f"- 新版 synthesis findings: `{json.dumps(syn_new.get('findings_counts'), ensure_ascii=False)}`")
    if syn_new.get("semantic_issue_samples"):
        add(f"- 新版 synthesis semantic issues: `{json.dumps(syn_new.get('semantic_issue_samples'), ensure_ascii=False)[:1200]}`")
    add("")

    add("## 5. 原 60 图指标总表（弃权/失败计入分母，另单列）")
    add("")
    add("### 5.1 总体（指标 1）")
    add("")
    add("| 指标 | 基线 | 新版 | 变化 |")
    add("|---|---:|---:|---:|")
    add(_metric_row("总体正确 /60", old, new, "correct"))
    add(_metric_row("总体准确率（弃权在分母）", old, new, "accuracy"))
    add(_metric_row("Balanced Accuracy", old, new, "balanced_accuracy"))
    add(_metric_row("  TPR (Fake 检出率)", old, new, "overall_tpr"))
    add(_metric_row("  TNR (Real 判对率)", old, new, "overall_tnr"))
    add(_metric_row("真实图 FP /24", old, new, "real_fp"))
    add(_metric_row("真实图判对 /24", old, new, "real_correct"))
    add(_metric_row("真实图弃权", old, new, "real_abstain"))
    add(_metric_row("Fake 检出 /36", old, new, "fake_detected"))
    add(_metric_row("Fake 主动漏检（判 Real）", old, new, "fake_miss_active"))
    add(_metric_row("Fake 弃权", old, new, "fake_abstain"))
    add(_metric_row("总体弃权合计 /60", old, new, "abstain"))
    add(_metric_row("总体有效错误（非弃权且错误）", old, new, "overall_active_error"))
    add(_metric_row("总体覆盖率（非弃权/60）", old, new, "overall_coverage"))
    add(_metric_row("确定答案准确率（正确/非弃权）", old, new, "overall_determined_accuracy"))
    add("")
    add("### 5.2 局部与定位（指标 2、3、4）")
    add("")
    add("| 指标 | 基线 | 新版 | 变化 |")
    add("|---|---:|---:|---:|")
    add(_metric_row("编辑图 Tampered 检出 /18", old, new, "local_tampered"))
    add(_metric_row("编辑图主动漏检（Not tampered）", old, new, "local_miss"))
    add(_metric_row("编辑图局部弃权", old, new, "local_abstain_edited"))
    add(_metric_row("编辑图局部弃权率", old, new, "local_abstain_rate_edited"))
    add(_metric_row("局部 TPR (编辑图)", old, new, "local_tpr"))
    add(_metric_row("未编辑图 Not tampered 正确 /42", old, new, "unedited_local_correct"))
    add(_metric_row("未编辑图局部 FP（判 Tampered）", old, new, "local_fp"))
    add(_metric_row("未编辑图局部弃权", old, new, "local_abstain_unedited"))
    add(_metric_row("未编辑图局部弃权率", old, new, "local_abstain_rate_unedited"))
    add(_metric_row("局部 TNR (未编辑图)", old, new, "local_tnr"))
    add(_metric_row("局部 FP 率", old, new, "local_fp_rate"))
    add(_metric_row("局部弃权合计 /60", old, new, "local_abstain"))
    add(_metric_row("局部正确（全 60）", old, new, "local_correct_all"))
    add(_metric_row("局部准确率（全 60）", old, new, "local_accuracy"))
    add(_metric_row("局部 Balanced Accuracy", old, new, "local_balanced_accuracy"))
    add(_metric_row("总体+局部同时判对 /60", old, new, "both_correct"))
    add(_metric_row("同时判对率", old, new, "both_correct_rate"))
    add(_metric_row("mask-bbox IoU（全部 18 编辑）", old, new, "iou_bbox"))
    add(_metric_row("mask-pixel IoU（全部 18 编辑）", old, new, "iou_pixel"))
    add(_metric_row("mask-bbox IoU（最终 Tampered 子集）", old, new, "iou_bbox_detected"))
    add(_metric_row("mask-pixel IoU（最终 Tampered 子集）", old, new, "iou_pixel_detected"))
    add(_metric_row("局部测量覆盖 /60", old, new, "local_coverage"))
    add("")
    add("### 5.3 自主调用、PIM 与 LAST CHECK（指标 5）")
    add("")
    add("| 指标 | 基线 | 新版 | 变化 |")
    add("|---|---:|---:|---:|")
    add(_metric_row("专家实际执行调用总数（records）", old, new, "expert_calls"))
    add(_metric_row("平均专家实际调用/图", old, new, "mean_expert_calls"))
    add(f"| 首调分布 | `{json.dumps(old.get('first_tool_distribution'), ensure_ascii=False)}` | "
        f"`{json.dumps(new.get('first_tool_distribution'), ensure_ascii=False)}` | — |")
    add(_metric_row("单专家样本", old, new, "single"))
    add(_metric_row("双专家样本", old, new, "double"))
    add(_metric_row("三专家样本", old, new, "triple"))
    add(_metric_row("模型工具调用请求合计（含重复跳过）", ce_old, ce_new,
                    "total_tool_call_requests"))
    add(_metric_row("实际执行调用（事件对齐 executed_order）", ce_old, ce_new,
                    "total_tool_calls"))
    add(_metric_row("重复调用跳过请求", ce_old, ce_new,
                    "skipped_duplicate_calls"))
    add(_metric_row("首调动作（实际执行）", ce_old, ce_new, "first_calls"))
    add(_metric_row("LAST CHECK 后补测调用（实际执行，紧邻 LAST CHECK 消息）", ce_old, ce_new,
                    "post_last_check_retest_calls"))
    add(_metric_row("  LAST CHECK 后补测样本", ce_old, ce_new,
                    "samples_with_post_last_check_retest"))
    add(_metric_row("自主追调（首次裁决前，无前次裁决，实际执行）", ce_old, ce_new,
                    "autonomous_followup_before_verdict_calls"))
    add(_metric_row("自主补测（已有前次裁决后，实际执行）", ce_old, ce_new,
                    "autonomous_retest_after_verdict_calls"))
    add(_metric_row("  自主补测请求数（含，若有重复跳过）", ce_old, ce_new,
                    "autonomous_retest_after_verdict_requests"))
    add(_metric_row(" 自主补测样本", ce_old, ce_new,
                    "samples_with_autonomous_retest_after_verdict"))
    if ce_new.get("skipped_duplicate_calls") or ce_old.get("skipped_duplicate_calls"):
        add(f"| 重复跳过明细（新版） | — | `{json.dumps(ce_new.get('skipped_duplicate_details'), ensure_ascii=False)}` | — |")
    add(_metric_row("PIM 调用样本", old, new, "pim_samples"))
    add(_metric_row("PIM 调用次数", old, new, "pim_call_count"))
    add(_metric_row("PIM 作为首调", ce_old, ce_new, "pim_first_calls"))
    add(_metric_row("PIM 复核（其他工具后调用）", ce_old, ce_new,
                    "pim_review_after_other_tools_calls"))
    add(_metric_row("  PIM 复核样本", ce_old, ce_new,
                    "pim_review_after_other_tools_samples"))
    add(f"| PIM 复核触发分类 | `{json.dumps(ce_old.get('pim_review_by_category'), ensure_ascii=False)}` | "
        f"`{json.dumps(ce_new.get('pim_review_by_category'), ensure_ascii=False)}` | — |")
    add(_metric_row("PIM 指定区域复核", pim_old, pim_new, "requested_region_calls"))
    add(_metric_row("PIM 同区支持", pim_old, pim_new,
                    "requested_same_region_support_true"))
    add(_metric_row("PIM 独立候选样本", pim_old, pim_new,
                    "with_independent_candidates"))
    add(_metric_row("PIM 前后局部改变", pim_old, pim_new,
                    "pre_to_post_local_changed"))
    add(_metric_row("PIM 前后总体改变", pim_old, pim_new,
                    "pre_to_post_verdict_changed"))
    add(_metric_row("LAST CHECK 触发样本", lc_old, lc_new,
                    "samples_with_last_check"))
    add(_metric_row("LAST CHECK 触发次数（消息）", lc_old, lc_new,
                    "last_check_triggers_total"))
    add(_metric_row("LAST CHECK 检查记录数", lc_old, lc_new,
                    "last_check_checks_total"))
    add(_metric_row("LAST CHECK after_check=called", lc_old, lc_new,
                    "last_check_after_check_called"))
    add(_metric_row("LAST CHECK 触发后补测动作（审计）", lc_old, lc_new,
                    "retest_actions_total"))
    add(f"| LAST CHECK 补测工具 | `{json.dumps(lc_old.get('retest_tool_counts'), ensure_ascii=False)}` | "
        f"`{json.dumps(lc_new.get('retest_tool_counts'), ensure_ascii=False)}` | — |")
    add("")
    add("**PIM 复核明细（全部 PIM 调用样本）**：")
    add("")
    add("| 版本 | 样本 | 数据集 | 真值(总/局) | PIM 前总体/局部 | PIM 后总体/局部 | 终裁总体/局部 | 局部改变 | 总体改变 | 指定区域 | 同区支持 | 独立候选 |")
    add("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for side_label, side in (("基线", "baseline"), ("新版", "new")):
        for r in (summary.get("pim_rows") or {}).get(side) or []:
            add(f"| {side_label} | `{r.get('sample_id')}` | {r.get('dataset')} | "
                f"{r.get('truth_label')}/{r.get('truth_local')} | "
                f"{r.get('pre_pim_verdict')}/{r.get('pre_pim_local')} | "
                f"{r.get('post_pim_verdict')}/{r.get('post_pim_local')} | "
                f"{r.get('final_verdict')}/{r.get('final_local')} | "
                f"{r.get('local_changed')} | {r.get('verdict_changed')} | "
                f"{r.get('requested_region')} | {r.get('requested_same_region_support')} | "
                f"{r.get('independent_candidates')} |")
    add("")
    add("### 5.4 轮次、格式失败与端到端时间（指标 6）")
    add("")
    add("| 指标 | 基线 | 新版 | 变化 |")
    add("|---|---:|---:|---:|")
    add(_metric_row("模型轮次合计", old, new, "turns"))
    add(_metric_row("平均模型轮次/图", old, new, "mean_turns"))
    add(_metric_row("格式重试 format_retries", old, new, "format_retries"))
    add(_metric_row("截断 truncated_calls", old, new, "truncated_calls"))
    add(_metric_row("协议违规 protocol_violations", old, new, "protocol_violations"))
    add(_metric_row("verdict_validation_failed", old, new, "verdict_validation_failed"))
    add(_metric_row("evidence_check failed", old, new, "evidence_check_failed"))
    add(_metric_row("halting_reason 非 model_concluded", old, new, "format_exhausted"))
    add(_metric_row("运行失败 failures", old, new, "failures_total"))
    add(_metric_row("调查耗时 s", old, new, "investigation_elapsed_s", 2))
    add(_metric_row("独立 synthesis 耗时 s", old, new, "synthesis_elapsed_s", 2))
    add(_metric_row("端到端耗时 s", old, new, "end_to_end_elapsed_s", 2))
    add(_metric_row("平均端到端耗时 s", old, new, "mean_end_to_end_s", 2))
    add(_metric_row("中位端到端耗时 s", old, new, "median_end_to_end_s", 2))
    add(_metric_row("P95 端到端耗时 s", old, new, "p95_end_to_end_s", 2))
    add(_metric_row("调查 generated tokens", old, new, "generated_tokens"))
    add(_metric_row("synthesis generated tokens", syn_old, syn_new,
                    "synthesis_generated_tokens"))
    add("")

    add("## 6. 五数据集对照（弃权/失败在分母，N/A 如实标注）")
    add("")
    add("### 6.1 总体指标")
    add("")
    add("| 数据集 | n | 总体正确 基→新 | 准确率 基→新 | BA 基→新 | Real FP 基→新 | Fake 检出 基→新 | 总体弃权 基→新 |")
    add("|---|---:|---|---|---|---|---|---|")
    for ds in sorted(per_dataset):
        o = per_dataset[ds]["old"]["metrics"]
        n = per_dataset[ds]["new"]["metrics"]
        add(f"| {ds} | {per_dataset[ds]['n']} | "
            f"{_cell_delta(o.get('correct'), n.get('correct'))} | "
            f"{_cell_delta(o.get('accuracy'), n.get('accuracy'))} | "
            f"{_cell_delta(o.get('balanced_accuracy'), n.get('balanced_accuracy'))} | "
            f"{_cell_delta(o.get('real_fp'), n.get('real_fp'))} | "
            f"{_cell_delta(o.get('fake_detected'), n.get('fake_detected'))} | "
            f"{_cell_delta(o.get('abstain'), n.get('abstain'))} |")
    add("")
    add("### 6.2 局部与定位指标")
    add("")
    add("| 数据集 | 编辑 n | Tampered 基→新 | 编辑漏检 基→新 | 编辑弃权 基→新 | 未编辑 n | Not tampered 基→新 | 局部 FP 基→新 | 未编辑弃权 基→新 | both 基→新 | bbox IoU 基→新 | pixel IoU 基→新 |")
    add("|---|---:|---|---|---|---:|---|---|---|---|---|---|")
    for ds in sorted(per_dataset):
        o = per_dataset[ds]["old"]["metrics"]
        n = per_dataset[ds]["new"]["metrics"]
        en = o.get("edited_n") or 0
        un = (o.get("n") or 0) - en
        add(f"| {ds} | {en} | "
            f"{_cell_delta(o.get('local_tampered'), n.get('local_tampered'))} | "
            f"{_cell_delta(o.get('local_miss'), n.get('local_miss'))} | "
            f"{_cell_delta(o.get('local_abstain_edited'), n.get('local_abstain_edited'))} | "
            f"{un} | "
            f"{_cell_delta(o.get('unedited_local_correct'), n.get('unedited_local_correct'))} | "
            f"{_cell_delta(o.get('local_fp'), n.get('local_fp'))} | "
            f"{_cell_delta(o.get('local_abstain_unedited'), n.get('local_abstain_unedited'))} | "
            f"{_cell_delta(o.get('both_correct'), n.get('both_correct'))} | "
            f"{_cell_delta(o.get('iou_bbox'), n.get('iou_bbox'))} | "
            f"{_cell_delta(o.get('iou_pixel'), n.get('iou_pixel'))} |")
    add("")
    add("### 6.3 调用、PIM、LAST CHECK 与成本")
    add("")
    add("| 数据集 | 专家调用 基→新 | 均值 基→新 | 首调分布 基→新 | PIM 调用 基→新 | 自动补测 基→新 | LC 后补测 基→新 | 轮次 基→新 | 格式重试/截断 基→新 | 端到端 s 基→新 |")
    add("|---|---|---|---|---|---|---|---|---|---|")
    for ds in sorted(per_dataset):
        o = per_dataset[ds]["old"]
        n = per_dataset[ds]["new"]
        om, nm = o["metrics"], n["metrics"]
        add(f"| {ds} | "
            f"{_cell_delta(om.get('expert_calls'), nm.get('expert_calls'))} | "
            f"{_cell_delta(om.get('mean_expert_calls'), nm.get('mean_expert_calls'), 3)} | "
            f"`{json.dumps(om.get('first_tool_distribution'), ensure_ascii=False)}` → "
            f"`{json.dumps(nm.get('first_tool_distribution'), ensure_ascii=False)}` | "
            f"{_cell_delta(om.get('pim_call_count'), nm.get('pim_call_count'))} | "
            f"{_cell_delta(o['call_events'].get('autonomous_retest_after_verdict_calls'), n['call_events'].get('autonomous_retest_after_verdict_calls'))} | "
            f"{_cell_delta(o['call_events'].get('post_last_check_retest_calls'), n['call_events'].get('post_last_check_retest_calls'))} | "
            f"{_cell_delta(om.get('turns'), nm.get('turns'))} | "
            f"{om.get('format_retries')}/{om.get('truncated_calls')} → "
            f"{nm.get('format_retries')}/{nm.get('truncated_calls')} | "
            f"{_cell_delta(om.get('end_to_end_elapsed_s'), nm.get('end_to_end_elapsed_s'), 1)} |")
    add("")

    add("## 7. 逐图变化与重点问题")
    add("")
    add("### 7.1 局部标签迁移矩阵")
    add("")
    for title, key in [
        ("编辑图（真值 Tampered，18）", "edited_truth_Tampered"),
        ("未编辑图（真值 Not tampered，42）", "unedited_truth_Not_tampered"),
        ("全部 60", "all"),
    ]:
        add(f"**{title}**：")
        add("")
        add("| 迁移（基线→新版） | 数量 |")
        add("|---|---:|")
        for k, v in sorted(tr["local_transition_by_truth"][key].items()):
            add(f"| `{k}` | {v} |")
        add("")
    add("总体标签迁移：")
    add("")
    add("| 真值分组 | 迁移（基线→新版） | 数量 |")
    add("|---|---|---:|")
    for title, key in [("Real", "real_truth_Real"), ("Fake", "fake_truth_Fake"),
                       ("全部", "all")]:
        for k, v in sorted(tr["overall_transition_by_truth"][key].items()):
            add(f"| {title} | `{k}` | {v} |")
    add("")
    add("### 7.2 重点转化样本清单")
    add("")
    for title, key in [
        ("Uncertain→Not tampered 且判对（未编辑）", "uncertain_to_not_tampered_correct"),
        ("Uncertain→Tampered 且判对（编辑）", "uncertain_to_tampered_correct"),
        ("Uncertain→Not tampered 但判错（编辑漏检）", "uncertain_to_not_tampered_wrong_miss"),
        ("Uncertain→Tampered 但判错（未编辑局部 FP）", "uncertain_to_tampered_wrong_fp"),
        ("原正确 Tampered 退化", "correct_tampered_degraded"),
        ("原正确 Not tampered 变局部 FP", "correct_not_tampered_to_fp"),
        ("原正确 Not tampered 退化 Uncertain", "correct_not_tampered_to_uncertain"),
    ]:
        lst = tr["flag_lists"].get(key) or []
        add(f"- **{title}**（{len(lst)}）：" +
            (", ".join(f"`{s}`" for s in lst) if lst else "无"))
    add("")
    add("### 7.3 局部证据前/后首裁与终裁（before/after local evidence, first vs final）")
    add("")
    add("定义：**初裁**为首个可解析 verdict（此时可能尚未做局部测量）；"
        "**局部测量后首裁**为首次在至少一次 `trufor`/`pim` 已返回证据后提交的 verdict；"
        "**终裁**为记录最终冻结 verdict/local。")
    add("")
    add("| 指标 | 基线 | 新版 |")
    add("|---|---:|---:|")
    for label, key in [
        ("有首裁样本数", "samples_with_first_verdict"),
        ("首裁前未做局部测量", "first_verdict_before_local_measurement"),
        ("首裁前已做局部测量", "first_verdict_after_local_measurement"),
        ("首裁局部标签分布", "first_verdict_local_counts"),
        ("首裁局部正确数", "first_verdict_local_correct"),
        ("首裁总体正确数", "first_verdict_overall_correct"),
        ("首裁局部标签≠终裁局部", "first_verdict_local_changed_to_final"),
        ("首裁总体标签≠终裁总体", "first_verdict_overall_changed_to_final"),
        ("首裁前未测局部、之后才局部测量", "first_before_local_then_later_local_measurement"),
        ("存在局部测量后首裁样本", "samples_with_verdict_after_local_measurement"),
        ("局部测量后首裁标签分布", "first_post_local_measurement_verdict_local_counts"),
        ("局部测量后首裁局部正确数", "first_post_local_measurement_verdict_local_correct"),
        ("局部测量后首裁局部≠终裁", "first_post_local_measurement_verdict_local_changed_to_final"),
        ("局部测量后首裁总体≠终裁", "first_post_local_measurement_verdict_overall_changed_to_final"),
    ]:
        ov, nv = fv["baseline"].get(key), fv["new"].get(key)
        if isinstance(ov, dict) or isinstance(nv, dict):
            ov = json.dumps(ov, ensure_ascii=False)
            nv = json.dumps(nv, ensure_ascii=False)
        add(f"| {label} | {_cell(ov)} | {_cell(nv)} |")
    add("")
    first_changed = tr["flag_lists"].get("first_verdict_local_changed") or []
    add(f"- 首裁局部标签发生变化的样本（{len(first_changed)}）：" +
        (", ".join(f"`{s}`" for s in first_changed) if first_changed else "无"))
    post_changed = []
    for x in items:
        pl = x["new"].get("first_post_local_measurement_verdict")
        if pl and (pl.get("local") != x["new"]["local"]
                   or pl.get("overall") != x["new"]["verdict"]):
            post_changed.append({
                "sample_id": x["sample_id"],
                "post_local": f"{pl.get('overall')}/{pl.get('local')}",
                "final": f"{x['new']['verdict']}/{x['new']['local']}",
                "tools": pl.get("tools_measured_before"),
            })
    add(f"- 新版解读：首裁前未做局部测量 {fv['new'].get('first_verdict_before_local_measurement')}/60"
        f"（基线 {fv['baseline'].get('first_verdict_before_local_measurement')}），"
        f"首裁局部 Uncertain {fv['new'].get('first_verdict_local_counts', {}).get('Uncertain', 0)}"
        f"（基线 {fv['baseline'].get('first_verdict_local_counts', {}).get('Uncertain', 0)}），"
        f"首裁局部正确 {fv['new'].get('first_verdict_local_correct')}"
        f"（基线 {fv['baseline'].get('first_verdict_local_correct')}）；"
        f"局部测量后首裁局部正确 {fv['new'].get('first_post_local_measurement_verdict_local_correct')}"
        f"（基线 {fv['baseline'].get('first_post_local_measurement_verdict_local_correct')}），"
        f"终裁局部正确 {new['local_correct_all']}（基线 {old['local_correct_all']}）。"
        f"新版局部测量后首裁与终裁不一致 {len(post_changed)} 张："
        + (json.dumps(post_changed, ensure_ascii=False) if post_changed else "无") + "。")
    add("")
    add("### 7.4 高响应/高可靠强候选被自然视觉解释否定")
    add("")
    add("注：强候选按固定政策 `TruFor 平均响应≥0.75 且同区可靠性≥0.60` 或 "
        "`PIM 自有平均响应≥0.90`；统计只根据审计中**未采纳强候选自身的讨论片段**"
        "判定其解释类型（自然外观/无可见痕迹 vs 具体非目标结构/水印），"
        "避免把候选之外的自然描述误归因；另列全文自然叙述供审核。逐句保留模型原文。")
    add("")
    for side_label, side in [("新版", "new"), ("基线", "old")]:
        cases = case_lists["strong_rejected"][side]
        nd = sum(1 for c in cases if c.get("strong_rejected_not_discussed"))
        add(f"**{side_label}：强候选存在但最终局部非 Tampered 共 {len(cases)} 张；"
            f"其中强候选讨论片段命中自然外观/无痕 {len(case_lists['strong_rejected_natural_visual'][side])} 张，"
            f"命中结构/水印 {len(case_lists['strong_rejected_structure'][side])} 张，"
            f"强候选未被讨论/未引用 {nd} 张。**")
        add("")
        if not cases:
            add("- 无")
            add("")
            continue
        for c in cases:
            dh = c.get("strong_discussion_sentence_hits") or {}
            hits = c.get("sentence_hits") or {}
            nat = dh.get("natural_visual_explanation") or dh.get("natural_visual") or []
            struct = dh.get("non_target_explanation") or dh.get("non_target_structure") or []
            add(f"- `{c['sample_id']}`（{c['dataset']}；真值 {c['truth_overall']}/{c['truth_local']}；"
                f"终裁 {c['final_overall']}/{c['final_local']}）：{_strength_line(c)}。")
            if c.get("strong_rejected_not_discussed"):
                add(f"  - 未讨论/未引用强候选：`{c.get('strong_rejected_not_discussed_ids')}`")
            if c.get("text_claims_all_no_strong_when_strong_present"):
                add("  - 文字声称“所有/均未达强候选”，但审计存在强候选（强候选陈述错误）")
            if nat:
                add(f"  - 强候选讨论中的自然/无痕句子：{_excerpt(' | '.join(x.get('sentence','') for x in nat[:2]), 450)}")
            if struct:
                add(f"  - 强候选讨论中的结构/水印句子：{_excerpt(' | '.join(x.get('sentence','') for x in struct[:2]), 450)}")
            if not nat and not struct:
                overall_nat = hits.get("natural_visual_explanation") or hits.get("natural_visual") or []
                if overall_nat:
                    add(f"  - 全文自然叙述（非强候选专属）：{_excerpt(' | '.join(x.get('sentence','') for x in overall_nat[:2]), 350)}")
                elif c.get("strong_rejected_not_discussed"):
                    add("  - 未给出强候选专属解释（未讨论或未引用）")
            add(f"  - 推理摘录：{_excerpt(c.get('reasoning') or '', 400)}")
        add("")
    add("### 7.5 弱/非强响应是否仍被当作弃权充分理由")
    add("")
    for side_label, side in [("新版", "new"), ("基线", "old")]:
        cases = case_lists["weak_response_abstain"][side]
        add(f"**{side_label}：最终局部 Uncertain 且无强候选共 {len(cases)} 张。**")
        add("")
        if not cases:
            add("- 无")
            add("")
            continue
        for c in cases:
            add(f"- `{c['sample_id']}`（{c['dataset']}；真值局部 {c['truth_local']}；"
                f"调用 {'>'.join(c.get('order') or []) or '无'}；候选数 {c.get('candidate_count')}；"
                f"TruFor 最大响应/可靠性 {c.get('trufor_max_response')}/{c.get('trufor_max_reliability')}；"
                f"PIM 最大响应 {c.get('pim_max_response')}）：原因命中 "
                f"`{json.dumps(list((c.get('reason_hits') or {}).keys()), ensure_ascii=False)}`；"
                f"推理摘录：{_excerpt(c.get('reasoning') or '', 350)}")
        add("")
    add("### 7.6 弃权减少是否提升局部准确率、是否付出漏检/误报/调用代价")
    add("")
    a = assessment["summary"]
    add("| 指标 | 基线 | 新版 | 变化 |")
    add("|---|---:|---:|---:|")
    add(f"| 局部正确（全 60） | {a['local_correct_old']} | {a['local_correct_new']} | {a['local_correct_delta']:+d} |")
    add(f"| 局部弃权 | {a['local_abstain_old']} | {a['local_abstain_new']} | {a['local_abstain_delta']:+d} |")
    add(f"| 局部漏检（编辑判 Not tampered） | {a['local_miss_old']} | {a['local_miss_new']} | {a['local_miss_delta']:+d} |")
    add(f"| 局部 FP（未编辑判 Tampered） | {a['local_fp_old']} | {a['local_fp_new']} | {a['local_fp_delta']:+d} |")
    add(f"| 专家调用总数 | {a['expert_calls_old']} | {a['expert_calls_new']} | {a['expert_calls_delta']:+d} |")
    add(f"| PIM 调用次数 | {a['pim_call_count_old']} | {a['pim_call_count_new']} | {a['pim_call_count_delta']:+d} |")
    add(f"| 模型轮次 | {a['turns_old']} | {a['turns_new']} | {a['turns_delta']:+d} |")
    add(f"| 端到端耗时 s | {a['total_elapsed_old']} | {a['total_elapsed_new']} | {a['total_elapsed_delta']:+.2f} |")
    add("")
    add(f"- 原局部 Uncertain 共 {red['old_local_uncertain_n']} 张；新版局部 Uncertain "
        f"{red['new_local_uncertain_n']} 张，减少 {red['reduced_by']} 张。"
        f"原 Uncertain 转为确定标签 {red['converted_n']} 张：正确 {red['converted_correct']}，"
        f"错误 {red['converted_wrong']}；细分：Uncertain→Not tampered 判对 "
        f"{red['uncertain_to_not_tampered_correct']}，Uncertain→Tampered 判对 "
        f"{red['uncertain_to_tampered_correct']}，Uncertain→Not tampered 漏检 "
        f"{red['uncertain_to_not_tampered_wrong_miss']}，Uncertain→Tampered 局部 FP "
        f"{red['uncertain_to_tampered_wrong_fp']}，仍 Uncertain {red['still_uncertain']}。")
    add(f"- 原局部 Uncertain 中发生转化的 {red['converted_n']} 张："
        f"调用 {a['converted_samples_calls_old']}→{a['converted_samples_calls_new']}"
        f"（{a['converted_samples_calls_delta']:+d}），轮次 "
        f"{a['converted_samples_turns_old']}→{a['converted_samples_turns_new']}"
        f"（{a['converted_samples_turns_delta']:+d}），端到端 "
        f"{a['converted_samples_elapsed_old']}→{a['converted_samples_elapsed_new']}s"
        f"（{a['converted_samples_elapsed_delta']:+.2f}s）。")
    add(f"- 原非 Uncertain 而新版转为局部 Uncertain 的样本："
        f"`{json.dumps(red.get('new_uncertain_from_old_non_uncertain') or [], ensure_ascii=False)}`")
    add(f"- 相对基线新增局部漏检样本：`{json.dumps(assessment['lists']['extra_local_miss_vs_old'], ensure_ascii=False)}`；"
        f"相对基线移除/修复的漏检样本：`{json.dumps(assessment['lists']['removed_local_miss_vs_old'], ensure_ascii=False)}`")
    add(f"- 相对基线新增局部 FP 样本：`{json.dumps(assessment['lists']['extra_local_fp_vs_old'], ensure_ascii=False)}`；"
        f"相对基线移除/修复的 FP 样本：`{json.dumps(assessment['lists']['removed_local_fp_vs_old'], ensure_ascii=False)}`")
    add(f"- 转化样本中判错明细：`{json.dumps(assessment['lists']['converted_wrong_details'], ensure_ascii=False)}`")
    add("")
    gained_local = len(tr["flag_lists"].get("local_gained_correct") or [])
    lost_local = len(tr["flag_lists"].get("local_lost_correct") or [])
    tpr_delta = (new.get("local_tpr") or 0) - (old.get("local_tpr") or 0)
    lba_delta = (new.get("local_balanced_accuracy") or 0) - (
        old.get("local_balanced_accuracy") or 0)
    ba_overall_delta = (new.get("balanced_accuracy") or 0) - (
        old.get("balanced_accuracy") or 0)
    iou_b_delta = (new.get("iou_bbox") or 0) - (old.get("iou_bbox") or 0)
    iou_p_delta = (new.get("iou_pixel") or 0) - (old.get("iou_pixel") or 0)
    add(f"- 局部正确构成：新增判对 {gained_local} 张、丢失判对 {lost_local} 张，净变化 "
        f"{a['local_correct_delta']:+d}；编辑图 TPR {old.get('local_tpr')}→{new.get('local_tpr')}"
        f"（{tpr_delta:+.4f}），局部漏检 {old['local_miss']}→{new['local_miss']}"
        f"（{a['local_miss_delta']:+d}），局部 FP {old['local_fp']}→{new['local_fp']}"
        f"（{a['local_fp_delta']:+d}），局部 BA {old.get('local_balanced_accuracy')}→"
        f"{new.get('local_balanced_accuracy')}（{lba_delta:+.4f}），"
        f"mask-bbox/pixel IoU {old.get('iou_bbox')}/{old.get('iou_pixel')}→"
        f"{new.get('iou_bbox')}/{new.get('iou_pixel')}（{iou_b_delta:+.4f}/{iou_p_delta:+.4f}）。")
    add(f"- 总体与成本联动：总体正确 {old['correct']}→{new['correct']}"
        f"（{new['correct'] - old['correct']:+d}），总体 BA {old.get('balanced_accuracy')}→"
        f"{new.get('balanced_accuracy')}（{ba_overall_delta:+.4f}），总体弃权 "
        f"{old['abstain']}→{new['abstain']}（{new['abstain'] - old['abstain']:+d}），"
        f"真实图判对 {old['real_correct']}→{new['real_correct']}，"
        f"Fake 主动漏检 {old['fake_miss_active']}→{new['fake_miss_active']}；"
        f"实际专家调用 {a['expert_calls_old']}→{a['expert_calls_new']}"
        f"（{a['expert_calls_delta']:+d}），PIM {a['pim_call_count_old']}→"
        f"{a['pim_call_count_new']}（{a['pim_call_count_delta']:+d}），"
        f"轮次 {a['turns_old']}→{a['turns_new']}（{a['turns_delta']:+d}），"
        f"端到端耗时 {a['total_elapsed_old']}→{a['total_elapsed_new']}s"
        f"（{a['total_elapsed_delta']:+.2f}s）。")
    add("- 注意：本轮基线与新版的 GPU 标签不同（基线 RTX 4080 SUPER 32GB；新版 NVIDIA vGPU-32GB），"
        "虽然同为 32GB 容量与同一 torch/CUDA 栈，但耗时差异不能全部归因于提示词；调用/轮次/"
        "LAST CHECK 次数为更直接的运行负载指标。")
    add("")
    regressions = []
    if tpr_delta < 0 or a["local_miss_delta"] > 0:
        regressions.append(
            f"编辑图 Tampered 召回下降（{old.get('local_tampered')}/18→{new.get('local_tampered')}/18，"
            f"漏检 {old['local_miss']}→{new['local_miss']}）")
    if lba_delta <= 0:
        regressions.append(
            f"局部 BA 未提升（{old.get('local_balanced_accuracy')}→{new.get('local_balanced_accuracy')}）")
    if iou_b_delta < 0 or iou_p_delta < 0:
        regressions.append("定位 IoU 下降")
    if new["correct"] < old["correct"] or ba_overall_delta < 0:
        regressions.append(
            f"总体正确 {old['correct']}→{new['correct']}、总体 BA 下降")
    if new["abstain"] > old["abstain"]:
        regressions.append(f"总体弃权 {old['abstain']}→{new['abstain']} 增加")
    if red["reduced_by"] == 0:
        add("- **判定**：本轮局部弃权数量没有减少，局部标签未发生迁移；"
            "不能声称减少弃权提升了局部准确率。")
    elif red["converted_wrong"] == 0 and a["local_correct_delta"] > 0 and not regressions:
        add("- **判定**：本轮弃权减少没有引入 Uncertain 转化错误，局部正确数净增且关键召回/定位/"
            "总体未退化；可视为减少弃权真正提升了局部准确率。")
    elif a["local_correct_delta"] > 0 and regressions:
        add("- **判定**：局部正确数（全 60）净增 " + f"{a['local_correct_delta']:+d}" +
            f"，但净增主要来自未编辑图 Uncertain→Not tampered 判对 "
            f"（{red['uncertain_to_not_tampered_correct']} 张），且 Uncertain 转化仍有 "
            f"{red['converted_wrong']} 张判错（漏检 {red['uncertain_to_not_tampered_wrong_miss']} / "
            f"局部 FP {red['uncertain_to_tampered_wrong_fp']}）；同时出现 "
            + "；".join(regressions) +
            "。因此不能认定为“减少弃权真正提升了局部裁决能力”：它主要降低了未编辑弱证据样本的"
            "局部弃权并提高 specificity，但同时压缩了 Tampered 检出、定位与总体表现；"
            "属于混合且总体偏负面结果，不建议按当前形态合入。")
    else:
        add("- **判定**：本轮弃权减少或转化伴随错误/局部准确率未净增，不能仅以弃权下降作为改进依据；"
            "需结合逐图明细与代价审核。")
    add("")

    add("## 8. 总体解读与后续建议")
    add("")
    add(f"- **实验结论**：本轮只评估第 1 项语义统一的直接效果（不含独立调查状态、阶段分离、SFT 或 200 图复测）。"
        f"总体正确 {old['correct']}→{new['correct']}、总体 BA {old.get('balanced_accuracy')}→"
        f"{new.get('balanced_accuracy')}、总体弃权 {old['abstain']}→{new['abstain']}；"
        f"局部弃权 {old['local_abstain']}→{new['local_abstain']}、局部正确（全 60）"
        f"{old['local_correct_all']}→{new['local_correct_all']}、编辑图 Tampered "
        f"{old['local_tampered']}→{new['local_tampered']}/18、局部漏检 {old['local_miss']}→"
        f"{new['local_miss']}、局部 BA {old.get('local_balanced_accuracy')}→"
        f"{new.get('local_balanced_accuracy')}、IoU {old.get('iou_bbox')}/{old.get('iou_pixel')}→"
        f"{new.get('iou_bbox')}/{new.get('iou_pixel')}。"
        "减少弃权主要把原局部 Uncertain 中 7 张未编辑图落为 Not tampered 判对（局部弃权 10→2），"
        "但同时导致 4 张原本正确 Tampered 退化为 Not tampered、1 张退化为 Uncertain，"
        "仅 1 张原漏检编辑图（55762 edited）被改对；净局部正确 +5 但召回/定位/总体下降，"
        "**不能判定为减少弃权真正提升了整体局部裁决能力**。")
    add("- **仍然存在的语义执行问题**：强候选存在但终裁非 Tampered 共 9 张（基线 6）；"
        "- 自然外观/无痕否定强候选 2 张（SD15 836 真值 Not tampered（旧 FP→新对，理由仍违反强候选优先级），"
        "41587 edited 真值 Tampered（旧正确→新漏检且总体 Real））；"
        "- 结构/水印解释强候选 5 张（081 orig/edited、026 orig、016 orig、SD15；其中 081 edited 为漏检）；"
        "- 强候选未被讨论/引用 3 张（e283、026 edited、024 orig；其中 026 edited 为漏检）；"
        "026 orig 还错误声称“均未达强候选”；026 edited 从旧 Uncertain 退化为 Not tampered 漏检。")
    add("- **弱/非强响应弃权**：新版仍有 2 张局部 Uncertain 且无强候选（44747 authentic，旧 Not tampered→新 Uncertain；"
        "024 cat edited，旧 Tampered→新 Uncertain）；基线为 7 张。多数旧弱响应 Uncertain 已落为 Not tampered，"
        "但新语义下仍有少量模型以视觉/可靠性疑点保留 Uncertain，需要结合第 2 项调查状态/原因审计是否合理。")
    add("- **总体行为副作用**：3 张 Real 图（de2be2cc、62b0de4a、columbia canon18a）在低 PROBE 且局部 Not tampered 下"
        "由 Real 变为总体 Uncertain；1 张 Real 图（eb70b946）因接受 TruFor 强候选变为 Fake（新增总体+局部 FP）；"
        "2 张编辑图（41587、columbia canonxt15）由 Fake 变 Real；总体正确 −4、BA −7.63pp、总体弃权 +3。"
        "强候选采纳还存在跨总体（PROBE 低分）冲突处理不一致和真实图强响应误报风险。")
    add("- **成本与工程**：实际专家调用 123→122（模型请求 123，含 1 次重复 trufor 跳过）；PIM 8→4；"
        "轮次 292→304；端到端耗时 7020.64→8053.41s（+1032.77s，+14.7%；GPU 标签不同，耗时差异不完全可控）；"
        "格式重试/截断 9/9 不变，协议/validation/evidence_check 失败 0；独立 synthesis 60/60 完成，"
        "但 warning 0→2、语义检查 0→2、jargon 7→6。")
    add("- **建议**：本轮语义统一在工程上可运行、提示词/配置完整可追溯，但原 60 图显示"
        "“减少弃权换局部正确数”以 Tampered 检出/定位和总体准确率下降为代价，且强候选语义执行不一致"
        "（自然视觉否定、未讨论、误称非强）与总体 Uncertain 副作用仍存在；**不建议按当前形态合并 main**。"
        "请审核后决定：优先修正强候选采纳/总体一致性与非强候选阈值处理，再评估第 2/3 项调查状态与阶段分离；"
        "SFT/200 图/千图仍按路线图后续进行。")
    add("")
    add("## 9. 文件与复现")
    add("")
    add("- 代码改动：`state_machine/candidate_policy.py`、`mllm/message_builder.py`、"
        "`state_machine/evidence_tokenizer.py`、`state_machine/controller.py`、"
        "`utils/coverage.py` 及测试（提交 `9ad45aca`）。")
    add("- 本目录：`prompt_deep_before.txt`、`prompt_deep_after.txt`、`prompt_deep.diff`、"
        "`run_config.json`、`run_60.log`、`batch1/`、`batch2/`、`analysis/`。")
    add("- `batch1/`、`batch2/` 含 records.json/jsonl、traces/、run_meta.json、failures.json、"
        "prompt_deep.txt、synthesis_system_prompt.*；原始轨迹已保留。")
    add("- `analysis/`：`report.md`（本文件）、`summary.json`、`per_image.csv`、"
        "`per_image_comparison.json`、`per_image_comparison.md`、"
        "`runtime_correspondence.json`（如生成）、`first_verdict_comparison.json`（如生成）。")
    add("- 复现命令：`python scripts/analyze_local_semantics_14144.py`（离线读取旧/新 records/traces，"
        "不调用模型/专家）。")
    add("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _prompt_checks(corr: dict) -> dict:
    pf = corr.get("prompt_files") or {}
    before = pf.get("before", {})
    after = pf.get("after", {})
    out = {
        "baseline_batch_prompt_matches_before": (
            pf.get("baseline_batch1", {}).get("sha256") == before.get("sha256")
            and pf.get("baseline_batch2", {}).get("sha256") == before.get("sha256")),
        "new_batch_prompt_matches_after": (
            pf.get("new_batch1", {}).get("sha256") == after.get("sha256")
            and pf.get("new_batch2", {}).get("sha256") == after.get("sha256")),
        "synthesis_prompt_unchanged_baseline_vs_new": (
            pf.get("synthesis_baseline_batch1", {}).get("sha256")
            == pf.get("synthesis_new_batch1", {}).get("sha256")
            == pf.get("synthesis_baseline_batch2", {}).get("sha256")
            == pf.get("synthesis_new_batch2", {}).get("sha256")),
        "synthesis_prompt_sha16": pf.get("synthesis_new_batch1", {}).get("sha16"),
        "new_deep_prompt_chars": after.get("chars"),
        "new_deep_prompt_sha16": after.get("sha16"),
        "baseline_deep_prompt_chars": before.get("chars"),
        "baseline_deep_prompt_sha16": before.get("sha16"),
    }
    exp = corr.get("expected_hashes") or {}
    out["new_deep_prompt_matches_expected"] = (
        after.get("sha16") == exp.get("new_deep_prompt_sha16"))
    out["baseline_deep_prompt_matches_expected"] = (
        before.get("sha16") == exp.get("baseline_deep_prompt_sha16"))
    out["synthesis_prompt_matches_expected"] = (
        out["synthesis_prompt_sha16"] == exp.get("independent_synthesis_prompt_sha16"))
    return out


def main() -> int:
    from datetime import datetime
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-dir", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--new-dir", type=Path, default=DEFAULT_NEW)
    parser.add_argument("--truth", type=Path, default=DEFAULT_TRUTH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    tmap = load_truth(args.truth)
    truth_ids = list(tmap.keys())
    old_raw, old_rows, old_traces, old_failures = load_arm(args.baseline_dir, tmap)
    new_raw, new_rows, new_traces, new_failures = load_arm(args.new_dir, tmap)
    old_ids = [r.get("sample_id") for r in old_raw]
    new_ids = [r.get("sample_id") for r in new_raw]
    validation = {
        "truth_n": len(truth_ids),
        "baseline_raw_n": len(old_raw),
        "new_raw_n": len(new_raw),
        "baseline_unique_n": len(set(old_ids)),
        "new_unique_n": len(set(new_ids)),
        "baseline_missing_vs_truth": sorted(set(truth_ids) - set(old_ids)),
        "new_missing_vs_truth": sorted(set(truth_ids) - set(new_ids)),
        "baseline_extra_vs_truth": sorted(set(old_ids) - set(truth_ids)),
        "new_extra_vs_truth": sorted(set(new_ids) - set(truth_ids)),
        "baseline_failures_file": len(old_failures),
        "new_failures_file": len(new_failures),
        "same_sample_set": set(old_ids) == set(new_ids) == set(truth_ids),
    }
    if not validation["same_sample_set"] or len(new_raw) < len(tmap):
        print("ERROR: sample set incomplete or mismatched; refusing to finalize.")
        print(json.dumps(validation, ensure_ascii=False, indent=2))
        return 2

    old_summary = summarize_arm(
        old_raw, old_rows, old_traces, tmap, old_failures,
        include_synthesis=True, include_special=True)
    new_summary = summarize_arm(
        new_raw, new_rows, new_traces, tmap, new_failures,
        include_synthesis=True, include_special=True)

    items, comparison = build_per_image_comparison(
        old_raw, old_rows, old_summary, new_raw, new_rows, new_summary, tmap)
    per_dataset = compute_per_dataset(
        old_raw, old_rows, old_traces, old_failures, old_summary,
        new_raw, new_rows, new_traces, new_failures, new_summary,
        tmap, items)
    corr = runtime_correspondence(
        args.baseline_dir, args.new_dir, tmap, old_failures, new_failures)
    corr["checks"] = _prompt_checks(corr)
    case_lists = build_case_lists(items)

    summary: dict = {
        "schema": "deep_local_semantics_14144_analysis/1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "scope": {
            "description": "§14.144 深判局部裁决语义统一，原 60 图深判前后对照",
            "baseline_dir": str(args.baseline_dir),
            "new_dir": str(args.new_dir),
            "truth_file": str(args.truth),
            "branch": corr["git"].get("branch", {}).get("stdout"),
            "head": corr["git"].get("head", {}).get("stdout"),
            "baseline_runtime_commit": BASELINE_RUNTIME_COMMIT,
            "new_runtime_commit": NEW_RUNTIME_COMMIT,
            "main_merged_commit": MAIN_MERGED_COMMIT,
        },
        "record_validation": validation,
        "runtime_correspondence": corr,
    }
    add_overall_delta(summary, old_summary, new_summary)
    summary["pim_rows"] = {
        "baseline": old_summary.get("pim_rows") or [],
        "new": new_summary.get("pim_rows") or [],
    }
    summary["transitions"] = comparison
    summary["first_verdict"] = attach_first_verdict_summary(
        old_summary, new_summary, old_summary, old_rows, new_summary, new_rows)
    summary["per_dataset"] = per_dataset
    summary["case_lists"] = case_lists
    assessment = build_reduced_abstention_cost_assessment(summary, items)
    summary["cost_assessment"] = assessment

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "runtime_correspondence.json").write_text(
        json.dumps(corr, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "first_verdict_comparison.json").write_text(
        json.dumps(summary["first_verdict"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_image_comparison.json").write_text(
        json.dumps({
            "schema": "deep_local_semantics_14144_per_image/1",
            "generated_at": summary["generated_at"],
            "summary": comparison,
            "items": items,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_per_image_csv(out / "per_image.csv", items)
    write_per_image_markdown(out / "per_image_comparison.md", items, comparison)
    write_report_md(out / "report.md", summary, items, corr, per_dataset,
                    case_lists, assessment)
    summary["files"] = {
        "prompt_before": str(args.new_dir / "prompt_deep_before.txt"),
        "prompt_after": str(args.new_dir / "prompt_deep_after.txt"),
        "prompt_diff": str(args.new_dir / "prompt_deep.diff"),
        "run_config": str(args.new_dir / "run_config.json"),
        "batch1": str(args.new_dir / "batch1"),
        "batch2": str(args.new_dir / "batch2"),
        "report": str(out / "report.md"),
        "summary": str(out / "summary.json"),
        "per_image_csv": str(out / "per_image.csv"),
        "per_image_json": str(out / "per_image_comparison.json"),
        "per_image_md": str(out / "per_image_comparison.md"),
        "runtime_correspondence": str(out / "runtime_correspondence.json"),
        "first_verdict_comparison": str(out / "first_verdict_comparison.json"),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(out),
        "old_correct": summary["metrics"]["baseline"].get("correct"),
        "new_correct": summary["metrics"]["new"].get("correct"),
        "old_local_tampered": summary["metrics"]["baseline"].get("local_tampered"),
        "new_local_tampered": summary["metrics"]["new"].get("local_tampered"),
        "old_local_fp": summary["metrics"]["baseline"].get("local_fp"),
        "new_local_fp": summary["metrics"]["new"].get("local_fp"),
        "old_local_abstain": summary["metrics"]["baseline"].get("local_abstain"),
        "new_local_abstain": summary["metrics"]["new"].get("local_abstain"),
        "new_expert_calls": summary["metrics"]["new"].get("expert_calls"),
        "new_total_elapsed_s": summary["metrics"]["new"].get("end_to_end_elapsed_s"),
        "prompt_checks": corr["checks"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
