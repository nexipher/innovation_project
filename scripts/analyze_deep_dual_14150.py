#!/usr/bin/env python3
"""§14.150 first-call / stopping / action-consistency analysis (16-image A/B/C).

A = §14.141 formal main baseline (reused baseline_16.json)
B = §14.147 dual-target historical records (reused)
C = §14.150 optimized investigation policy (new pilot3 + rest13 runs)

Read-only over existing model runs.  Produces combined C records, prompt
before/after originals + tokens, per-image three-group table/CSV/JSON, PIM
necessity A-D offline comparison (ratings from §14.148, never fed to model),
text-action contradiction audit, focus cases with raw MLLM outputs,
summary.json and report.md.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_SPEC = importlib.util.spec_from_file_location(
    "analyze_deep_dual_14147",
    ROOT / "scripts" / "analyze_deep_dual_14147.py")
old = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(old)  # type: ignore[union-attr]
base = old.base

A_BASELINE = ROOT / "sft_data/deep_phased_investigation_14146_20261218/baseline_16.json"
B_DIR = ROOT / "sft_data/deep_dual_investigation_14147_20261218"
C_DIR = ROOT / "sft_data/deep_dual_investigation_14150_20261219"
RUN_DIRS = [C_DIR / "runs" / "pilot3", C_DIR / "runs" / "rest13"]
OUT = C_DIR / "analysis"
SAMPLES_PATH = C_DIR / "samples_16.json"
A_REPLAY_PATH = (ROOT / "sft_data/investigation_state_14145_20261218/"
                 "analysis/per_sample_14141.json")
NECESSITY_PATH = (ROOT / "sft_data/offline_analysis_14148_20261218/"
                  "analysis/pim_necessity.json")
FIRSTCALL_PATH = (ROOT / "sft_data/offline_analysis_14148_20261218/"
                  "analysis/first_call_analysis.json")
CONTRIB_PATH = (ROOT / "sft_data/offline_analysis_14148_20261218/"
                "analysis/pim_contribution.json")

load_json = base.load_json
sha16 = base.sha16
mean = base.mean
median = base.median
p95 = base.p95
prompt_item = base.prompt_item
judgment_metrics = base.judgment_metrics
autonomy_metrics = base.autonomy_metrics
cost_metrics = base.cost_metrics
load_trace = base.load_trace
evidence_summary = base.evidence_summary

FOCUS_IDS = [
    "autosplice__44747__edited",
    "autosplice__67476__edited",
    "mnw__Real__DIV2K_valid_HR__0858__q95",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "autosplice__51724__authentic",
    "autosplice__51724__edited",
    "eb_gen_024_cat__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "eb_gen_026_bird__original",
    "eb_gen_026_bird__edited",
]
FOCUS_REASONS = {
    "autosplice__44747__edited": "强 TruFor 高可靠能否直接采纳并结束，避免低价值补测",
    "autosplice__67476__edited": "响应明显但可靠性不足，是否保留合理 PIM 复核",
    "mnw__Real__DIV2K_valid_HR__0858__q95": "低图级异常、无明确局部疑点，能否避免低价值补测",
    "columbia__canonxt_kodakdcs330_sub_19__edited": "保留局部专家首调与合理单专家结案",
    "autosplice__51724__authentic": "明确局部疑点是否优先局部专家、Suspected Region 是否一致",
    "autosplice__51724__edited": "文字判断与工具动作一致性（历史“无需调用 PIM”却调用）",
    "eb_gen_024_cat__edited": "明确局部疑点是否优先局部专家及局部判断/定位",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": "明确局部疑点是否优先局部专家及真图局部误报",
    "mnw__Real__DIV2K_valid_HR__0824__q95": "减少复核是否导致新误判/漏检",
    "eb_gen_026_bird__original": "减少 PIM 复核是否导致新误判/漏检（original）",
    "eb_gen_026_bird__edited": "减少 PIM 复核是否导致新误判/漏检（edited）",
}

TOOLS = ("probe", "trufor", "pim")
_TOOL_ALT = {"probe": "(?:probe|PROBE)", "trufor": "(?:trufor|TruFor|TRUFOR)",
             "pim": "(?:pim|PIM)"}


def _clean(v: str) -> str:
    return re.sub(r"\s+", " ", (v or "")).strip().strip("`*\"'。.;； ")


_FIELD_RE = re.compile(
    r"(?im)^[\s>*`\-]*"
    r"(Visual\s+Observation|视觉观察|疑似异常|Suspected\s+Anomalies|"
    r"可疑区域|Suspected\s+Region|工具目标\s*(?:与|&|和)\s*假设|"
    r"工具目标|Tool\s+Target\s*(?:&|and|与)\s*Hypothesis)"
    r"[\s*`]*[:：]\s*")
_FIELD_CANON = {
    "visual observation": "Visual Observation",
    "视觉观察": "Visual Observation",
    "suspected anomalies": "Suspected Anomalies",
    "疑似异常": "Suspected Anomalies",
    "suspected region": "Suspected Region",
    "可疑区域": "Suspected Region",
    "tool target & hypothesis": "Tool Target & Hypothesis",
    "tool target and hypothesis": "Tool Target & Hypothesis",
    "tool target 与 hypothesis": "Tool Target & Hypothesis",
    "工具目标与假设": "Tool Target & Hypothesis",
    "工具目标": "Tool Target & Hypothesis",
}


def parse_planning_fields(raw: str) -> dict:
    """Extract the four unified Structure-A planning fields from a raw turn."""
    text = raw or ""
    matches = list(_FIELD_RE.finditer(text))
    if not matches:
        # Fallback without line anchoring for outputs that place fields inline
        pat = re.compile(
            r"(Visual\s+Observation|视觉观察|Suspected\s+Anomalies|疑似异常|"
            r"Suspected\s+Region|可疑区域|Tool\s+Target\s*(?:&|and|与)\s*Hypothesis|"
            r"工具目标\s*(?:与|&|和)?\s*假设|工具目标)\s*[:：]\s*", re.I)
        matches = list(pat.finditer(text))
    fields: Dict[str, str] = {}
    for i, m in enumerate(matches):
        key_raw = re.sub(r"\s+", " ", m.group(1)).strip().lower()
        key = _FIELD_CANON.get(key_raw) or _FIELD_CANON.get(key_raw.replace("&", "&"))
        if not key:
            # normalize variants
            if "visual" in key_raw or "视觉" in key_raw:
                key = "Visual Observation"
            elif "anomal" in key_raw or "异常" in key_raw:
                key = "Suspected Anomalies"
            elif "region" in key_raw or "区域" in key_raw:
                key = "Suspected Region"
            else:
                key = "Tool Target & Hypothesis"
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        val = text[m.end():end]
        if key == "Tool Target & Hypothesis":
            val = re.split(r"</planning>|</reasoning>|<\|", val, maxsplit=1)[0]
        else:
            val = re.split(r"</planning>|</reasoning>|<call_|</call_|<\|", val,
                           maxsplit=1)[0]
        fields.setdefault(key, val.strip())
    return fields


def classify_suspected_region(value: Optional[str]) -> dict:
    raw = value or ""
    v = _clean(raw)
    if not v:
        return {"raw": raw, "kind": "missing", "bbox": None, "full_frame": False}
    low = v.lower()
    if (low.startswith("none") or re.fullmatch(
            r"(?:none|无|没有|无明显|无明确|不适用|n/?a)", low)):
        return {"raw": raw, "kind": "none", "bbox": None, "full_frame": False}
    bboxes = re.findall(r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*\]", v)
    if bboxes:
        bbox = [int(x) for x in bboxes[0]]
        full = bbox == [0, 0, 1000, 1000] or (
            bbox[0] <= 0 and bbox[1] <= 0 and bbox[2] >= 1000 and bbox[3] >= 1000)
        return {"raw": raw, "kind": "bbox", "bbox": bbox, "full_frame": full}
    return {"raw": raw, "kind": "text", "bbox": None, "full_frame": False}


_ANOM_CUE = re.compile(
    r"(异常|不自然|模糊|拼接|重复|缺失|添加|删除|替换|重绘|编辑|篡改|"
    r"融合不自然|不连续|不一致|可疑|伪造|畸变|生成感|疑似|错位|"
    r"断裂|突兀|异常区域|不协调|人工|后期|"
    r"unnatural|not\s+natural|inconsistent|not\s+consistent|implausible|"
    r"artificial|suspicious|tamper|manipulat|repaint|synthetic|composite|"
    r"duplicat|missing|seam|anomal|mismatch|distort|digital\s+placement|"
    r"possible\s+(?:digital|local)?\s*edit|sharp\s+and\s+clean|"
    r"staged|overly\s+smooth)", re.I)
_NEG_PREFIX = re.compile(
    r"^(?:但|不过|然而|而|且|同时|并且|另外|此外|but|however|yet|although|"
    r"though|still|also)[\s,，:：]*", re.I)
_NEG_CLAUSE = re.compile(
    r"(?i)^(?:none|无|没有|未见|未发现|不存在|未观察到|未呈现|无明显|没有明显|"
    r"未见明显|未发现明显|未观察到明显|未呈现明显|not\b|no\b|without\b|"
    r"nothing\b|n/?a\b|no\s+obvious|no\s+visible|no\s+clear)")
_NEG_ANY = re.compile(
    r"(无明显|没有明显|未见明显|未发现明显|无明显可见|无可见|no\s+(?:obvious|visible|clear|significant)"
    r"|not\s+(?:obvious|visible)|without\s+(?:any|obvious|visible))", re.I)
_EXAMPLE_START = re.compile(r"^(?:如|例如|比如|包括|such as|e\.g\.|for example|including)", re.I)
_EN_EXAMPLE = re.compile(r"^(?:如|例如|比如|such as|e\.g\.|for example)", re.I)


def classify_anomalies(value: Optional[str]) -> dict:
    raw = value or ""
    v = _clean(raw)
    if not v:
        return {"raw": raw, "kind": "missing"}
    if v.lower() in ("none", "n/a", "无"):
        return {"raw": raw, "kind": "none"}
    clauses = [c.strip() for c in re.split(r"[，。；;,.!?！？]", v) if c.strip()]
    pos, neg = [], []
    prev_neg = False
    for c in clauses:
        stripped = _NEG_PREFIX.sub("", c).strip()
        is_neg = bool(_NEG_CLAUSE.search(stripped) or _NEG_ANY.search(stripped))
        if prev_neg and _EXAMPLE_START.search(stripped):
            neg.append(c)
            prev_neg = True
            continue
        if is_neg:
            neg.append(c)
            prev_neg = True
        elif _ANOM_CUE.search(stripped):
            pos.append(c)
            prev_neg = False
        else:
            prev_neg = False
    if pos:
        return {"raw": raw, "kind": "concrete", "positive_clauses": pos}
    if neg or not _ANOM_CUE.search(v):
        return {"raw": raw, "kind": "none", "negative_clauses": neg}
    return {"raw": raw, "kind": "other"}


def region_consistency(region: dict, anomalies: dict,
                       visual: Optional[str] = None) -> str:
    rk = region.get("kind")
    ak = anomalies.get("kind")
    if ak == "concrete" and rk == "none":
        return "concrete_anomaly_with_region_none"
    if ak == "concrete" and rk == "bbox" and region.get("full_frame"):
        return "concrete_anomaly_with_full_frame_region"
    if ak == "concrete" and rk in ("bbox", "text"):
        return "concrete_anomaly_with_region"
    if ak == "none" and rk == "none":
        return "no_anomaly_region_none"
    if ak == "none" and rk in ("bbox", "text"):
        return "no_anomaly_with_region"
    if rk == "missing" or ak == "missing":
        return "missing_field"
    return "other"


def _tool_hits(text: str) -> List[str]:
    t = text or ""
    hits = []
    for tool in TOOLS:
        if re.search(rf"(?i)(?<![a-z]){_TOOL_ALT[tool]}(?![a-z])", t) or (
                f"call_{tool}" in t.lower()):
            hits.append(tool)
    return hits


def _negated_tool_mentions(text: str) -> List[dict]:
    out = []
    t = text or ""
    for tool in TOOLS:
        alt = _TOOL_ALT[tool]
        pats = [
            re.compile(
                rf"(?:无需|不需要|不必|不用|没有必要|无须)(?:再|额外|继续|重复)?"
                rf"[^，。\n；;]{{0,8}}(?:调用|使用|补测|复核|执行|查看)?"
                rf"[^，。\n；;]{{0,12}}{alt}"),
            re.compile(
                rf"{alt}[^，。\n；;]{{0,12}}(?:无需|不需要|不必|不用|没有必要|无须)"
                rf"(?:再|额外)?[^，。\n；;]{{0,6}}(?:调用|使用|补测|复核|执行)?"),
            re.compile(
                rf"(?i)\b(?:no\s+need|not\s+necessary|unnecessary|do\s+not\s+need)"
                rf"\s+to\s+(?:call|use|retest|run|consult)[^.\n;]{{0,12}}{alt}"),
            re.compile(
                rf"(?i)\bdo\s+not\s+(?:call|use|retest|run|consult)[^.\n;]{{0,12}}{alt}"),
        ]
        for pat in pats:
            for m in pat.finditer(t):
                out.append({"tool": tool, "match": m.group(0),
                            "excerpt": t[max(0, m.start() - 50):m.end() + 50]})
    # de-duplicate by (tool, span-ish text)
    seen = set()
    uniq = []
    for x in out:
        k = (x["tool"], x["match"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq


def _affirmative_need_call(text: str) -> List[dict]:
    out = []
    t = text or ""
    for tool in TOOLS:
        alt = _TOOL_ALT[tool]
        pats = [
            re.compile(
                rf"(?<!不)(?<!无)(?:需要|仍需|应该|应当|必须|下一步|接下来|"
                rf"计划|打算|将要?|决定)(?:再|继续|额外)?[^，。\n；;]{{0,8}}"
                rf"(?:调用|补测|复核|使用|查看)[^，。\n；;]{{0,12}}{alt}"),
            re.compile(
                rf"{alt}[^，。\n；;]{{0,12}}(?<!不)(?:仍需|需要|应当|应该|必须)"
                rf"(?:再|继续|额外)?[^，。\n；;]{{0,6}}(?:调用|补测|复核|使用)?"),
        ]
        for pat in pats:
            for m in pat.finditer(t):
                ctx_before = t[max(0, m.start() - 12):m.start()]
                if re.search(r"(无需|不需要|不必|不用|无需再|没有必要|无法|不能|不打算|并不)", ctx_before):
                    continue
                out.append({"tool": tool, "match": m.group(0),
                            "excerpt": t[max(0, m.start() - 50):m.end() + 50]})
    seen, uniq = set(), []
    for x in out:
        k = (x["tool"], x["match"])
        if k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq


def audit_text_action(raw_turns: List[dict]) -> dict:
    events, planning_mismatch = [], []
    for t in raw_turns:
        raw = t.get("raw_output") or ""
        action = t.get("action_type")
        tool = t.get("tool")
        if action == "expert_call" and tool in TOOLS:
            neg = [x for x in _negated_tool_mentions(raw) if x["tool"] == tool]
            for x in neg:
                events.append({
                    "turn": t.get("turn"), "action_type": action,
                    "tool": tool, "category": "negated_called_tool",
                    "match": x["match"], "excerpt": x["excerpt"],
                })
            fields = parse_planning_fields(raw)
            hyp = fields.get("Tool Target & Hypothesis", "")
            hyp_tools = _tool_hits(hyp)
            if hyp_tools and tool not in hyp_tools:
                planning_mismatch.append({
                    "turn": t.get("turn"), "action_type": action,
                    "tool": tool, "category": "planning_names_other_tool",
                    "mentioned_tools": hyp_tools,
                    "hypothesis": hyp[:500],
                })
        elif action in ("finish_investigation", "finish") or t.get("finish"):
            aff = _affirmative_need_call(raw)
            for x in aff:
                events.append({
                    "turn": t.get("turn"), "action_type": action,
                    "tool": x["tool"], "category": "finish_but_text_says_call_needed",
                    "match": x["match"], "excerpt": x["excerpt"],
                })
    return {
        "strict_contradictions": events,
        "strict_contradiction_count": len(events),
        "strict_contradiction_samples_turns": sorted({
            (e.get("turn"), e.get("category"), e.get("tool")) for e in events},
            key=lambda x: (x[0] if x[0] is not None else -1, str(x[1]))),
        "planning_mismatches": planning_mismatch,
        "planning_mismatch_count": len(planning_mismatch),
    }


def _first_turn_index(raw_turns: List[dict], predicate) -> Optional[int]:
    for i, t in enumerate(raw_turns):
        if predicate(t):
            return i
    return None


def augment_15150(rec: dict, row: dict, arm: str) -> dict:
    """Attach first-call / region / PIM / stopping / text-action audit fields."""
    trace = old.load_trace(rec)
    trs = rec.get("phase_turn_records") or (rec.get("phase_protocol") or {}).get(
        "turn_records") or []
    raw_turns = old._raw_turns_with_actions(trace, trs)
    raw_by_turn = {t.get("turn"): t for t in raw_turns}

    first_call_turn = next(
        (t for t in raw_turns if t.get("action_type") == "expert_call"
         and t.get("tool") in TOOLS), None)
    first_raw = (first_call_turn or {}).get("raw_output") or ""
    fields = parse_planning_fields(first_raw)
    region = classify_suspected_region(fields.get("Suspected Region"))
    anomalies = classify_anomalies(fields.get("Suspected Anomalies"))
    visual = fields.get("Visual Observation")
    visual_info = classify_anomalies(visual or "")
    hyp = fields.get("Tool Target & Hypothesis", "")
    hyp_tools = _tool_hits(hyp)
    first_tool = (first_call_turn or {}).get("tool") or row.get("first_tool")
    first_neg = [x for x in _negated_tool_mentions(first_raw)
                 if x["tool"] == first_tool]
    first_reason_state = (
        "missing" if not hyp else
        "contradicted" if first_neg else
        "unspecified" if not hyp_tools else
        "consistent" if first_tool in hyp_tools else "mismatch")

    # Finish events with pre-finish measured-call counts.
    measured_before = 0
    calls_seen = []
    finish_events = []
    for t in raw_turns:
        if t.get("action_type") == "expert_call" and t.get("tool") in TOOLS:
            if t.get("call_outcome", "measured") != "duplicate_skipped":
                measured_before += 1
                calls_seen.append(t.get("tool"))
        if t.get("action_type") == "finish_investigation" or t.get("finish"):
            finish_events.append({
                "turn": t.get("turn"),
                "context": t.get("context"), "phase": t.get("phase"),
                "active_review": t.get("active_review"),
                "pre_call_count": measured_before,
                "pre_tools": list(calls_seen),
                "reason": row.get("first_finish_reason") if (
                    finish_events == [] and row.get("first_finish_turn") ==
                    t.get("turn")) else None,
                "raw_output": t.get("raw_output"),
            })
    # attach finish reasons from records (exact turn match / order fallback)
    rec_finishes = rec.get("finish_investigation") or []
    for i, fe in enumerate(finish_events):
        matched = next((f for f in rec_finishes
                        if f.get("turn") == fe.get("turn")), None)
        if matched is None and i < len(rec_finishes):
            matched = rec_finishes[i]
        if matched:
            fe["reason"] = matched.get("reason")
            fe["phase_before"] = matched.get("phase_before")
            fe["phase_after"] = matched.get("phase_after")
            fe["global_status"] = matched.get("global_status")
            fe["local_status"] = matched.get("local_status")
            fe["measured_tools"] = matched.get("measured_tools")
            fe["had_pending_review"] = matched.get("had_pending_review")

    # PIM turns and timing relative to the first LAST CHECK return.
    snaps = rec.get("investigation_snapshots") or []
    return_turns = [int(s.get("model_turn")) for s in snaps
                    if s.get("node") == "last_check_return_to_investigation"
                    and s.get("model_turn") is not None]
    first_return_turn = min(return_turns) if return_turns else None
    pim_turns = [t for t in raw_turns
                 if t.get("action_type") == "expert_call"
                 and t.get("tool") == "pim"
                 and t.get("call_outcome", "measured") != "duplicate_skipped"]
    pim_detail = []
    for t in pim_turns:
        raw = t.get("raw_output") or ""
        f = parse_planning_fields(raw)
        turn_no = t.get("turn")
        timing = ("proactive_before_first_formal"
                  if first_return_turn is None or (
                      turn_no is not None and int(turn_no) < first_return_turn)
                  else "passive_after_last_check_return")
        pim_detail.append({
            "turn": turn_no, "context": t.get("context"),
            "phase": t.get("phase"), "timing": timing,
            "region": f.get("Suspected Region"),
            "anomalies": f.get("Suspected Anomalies"),
            "hypothesis": f.get("Tool Target & Hypothesis") or raw[-600:],
            "raw_output": raw,
        })
    pim_proactive = [x for x in pim_detail
                     if x["timing"] == "proactive_before_first_formal"]
    pim_passive = [x for x in pim_detail
                   if x["timing"] == "passive_after_last_check_return"]

    # First formal pre-call count (calls before the first formal verdict turn).
    first_formal_turn = row.get("first_formal_verdict_turn")
    pre_formal_calls = [
        t for t in raw_turns
        if t.get("action_type") == "expert_call" and t.get("tool") in TOOLS
        and t.get("call_outcome", "measured") != "duplicate_skipped"
        and (first_formal_turn is None or t.get("turn") is None
             or int(t["turn"]) < int(first_formal_turn))]
    audit = audit_text_action(raw_turns)
    final_conflict = bool(
        row.get("local_manipulation") == "Tampered"
        and row.get("verdict") != "Fake")
    row.update({
        "first_planning_fields": fields,
        "first_planning_raw": first_raw,
        "suspected_region_info": region,
        "suspected_anomalies_info": anomalies,
        "suspected_region_consistency": region_consistency(
            region, anomalies, visual),
        "visual_observation_info": visual_info,
        "visual_region_consistency": region_consistency(
            region, visual_info, visual),
        "any_concrete_anomaly_region_none": bool(
            region.get("kind") == "none" and (
                anomalies.get("kind") == "concrete"
                or visual_info.get("kind") == "concrete")),
        "first_call_hypothesis": hyp,
        "first_call_hyp_tools": hyp_tools,
        "first_call_reason_state": first_reason_state,
        "first_call_reason_consistent": bool(
            first_reason_state in ("consistent", "unspecified")
            and not first_neg),
        "first_call_negations": first_neg,
        "pre_first_formal_calls_count": len(pre_formal_calls),
        "pre_first_formal_call_tools": [t.get("tool") for t in pre_formal_calls],
        "pre_first_formal_ge2_calls": len(pre_formal_calls) >= 2,
        "finish_events_detail": finish_events,
        "finish_events_pre_call_distribution": dict(Counter(
            e.get("pre_call_count") for e in finish_events)),
        "first_finish_after_1_call": bool(
            finish_events and finish_events[0].get("pre_call_count") == 1),
        "first_finish_after_2_calls": bool(
            finish_events and finish_events[0].get("pre_call_count") == 2),
        "pim_call_count": len(pim_detail),
        "pim_calls_detail": pim_detail,
        "pim_call_turns": [x.get("turn") for x in pim_detail],
        "pim_proactive_call_count": len(pim_proactive),
        "pim_passive_call_count": len(pim_passive),
        "pim_proactive_sample": bool(pim_proactive),
        "pim_passive_sample": bool(pim_passive),
        "pim_first_call": bool(first_tool == "pim"),
        "pim_reasons": [{
            "turn": x["turn"], "timing": x["timing"],
            "context": x["context"], "hypothesis": x["hypothesis"],
        } for x in pim_detail],
        "text_action_audit": audit,
        "text_action_strict_contradictions": audit["strict_contradiction_count"],
        "text_action_planning_mismatches": audit["planning_mismatch_count"],
        "final_label_conflict": final_conflict,
        "verdict_validation_failed_flag": bool(
            rec.get("verdict_validation_failed")
            or (rec.get("verdict_validation") or {}).get("status") == "failed"
            or (rec.get("final_verdict") or {}).get("verdict_validation_failed")),
    })
    return row


def _metric_delta(a, b, digits=4):
    return old._metric_delta(a, b, digits)


def load_14148_ratings() -> tuple:
    nec = load_json(NECESSITY_PATH)
    first = load_json(FIRSTCALL_PATH)
    contrib = load_json(CONTRIB_PATH)
    nec_by_id = {r["sample_id"]: r for r in nec["rows"]}
    first_by_id = {r["sample_id"]: r for r in first["rows"]}
    contrib_by_id = {r["sample_id"]: r for r in contrib["rows"]}
    return nec, first, contrib, nec_by_id, first_by_id, contrib_by_id


def _pct(n, d):
    return f"{n}/{d}" + (f"（{n / d * 100:.1f}%）" if d else "")


def _trunc(text: Optional[str], n=400) -> str:
    s = re.sub(r"\s+", " ", text or "").strip()
    return s if len(s) <= n else s[:n] + "…"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    samples_payload = load_json(SAMPLES_PATH)
    samples = samples_payload["samples"]
    sample_by_id = {s["sample_id"]: s for s in samples}
    order = [s["sample_id"] for s in samples]
    baseline_by_id = {r["sample_id"]: r for r in load_json(A_BASELINE)["records"]}
    replay = {r["sample_id"]: r for r in load_json(A_REPLAY_PATH)}
    b_records = {r["sample_id"]: r for r in load_json(B_DIR / "records.json")}

    run_metas, c_by_id = [], {}
    for rd in RUN_DIRS:
        meta_p, rec_p = rd / "run_meta.json", rd / "records.json"
        if not meta_p.exists() or not rec_p.exists():
            raise SystemExit(f"missing C run artifacts: {rd}")
        meta = load_json(meta_p)
        run_metas.append({"dir": str(rd.relative_to(C_DIR)), "meta": meta})
        for rec in load_json(rec_p):
            sid = rec["sample_id"]
            if sid in c_by_id:
                raise SystemExit(f"duplicate sample across C runs: {sid}")
            c_by_id[sid] = rec
    missing = [sid for sid in order if sid not in c_by_id]
    if missing:
        raise SystemExit(f"missing C records: {missing}")
    c_recs = [c_by_id[sid] for sid in order]
    b_recs = [b_records[sid] for sid in order]
    a_recs = [baseline_by_id[sid] for sid in order]

    (C_DIR / "records.json").write_text(
        json.dumps(c_recs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (C_DIR / "records.jsonl").open("w", encoding="utf-8") as fh:
        for rec in c_recs:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    failures = []
    for item in run_metas:
        failures.extend(item["meta"].get("failures") or [])
    (C_DIR / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    b_traces = [load_trace(r) for r in b_recs]
    c_traces = [load_trace(r) for r in c_recs]

    rows_a, rows_b, rows_c = [], [], []
    for sid, a_rec, b_rec, c_rec in zip(order, a_recs, b_recs, c_recs):
        sample = sample_by_id[sid]
        ra = old.augment_phase_row(a_rec, base.enrich_a(a_rec, sample, replay.get(sid) or {}), "A")
        rb = old.augment_phase_row(b_rec, base.enrich_b(b_rec, sample), "B")
        rc = old.augment_phase_row(c_rec, base.enrich_b(c_rec, sample), "C")
        ra = augment_15150(a_rec, ra, "A")
        rb = augment_15150(b_rec, rb, "B")
        rc = augment_15150(c_rec, rc, "C")
        rows_a.append(ra); rows_b.append(rb); rows_c.append(rc)
    by_a = {r["sample_id"]: r for r in rows_a}
    by_b = {r["sample_id"]: r for r in rows_b}
    by_c = {r["sample_id"]: r for r in rows_c}
    recs_by_arm = {"A": {r["sample_id"]: r for r in a_recs},
                   "B": b_records, "C": c_by_id}

    nec, first, contrib, nec_by_id, first_by_id, contrib_by_id = load_14148_ratings()

    # Per-image merged JSON + CSV.
    per_image = []
    for sid in order:
        a, b, c = by_a[sid], by_b[sid], by_c[sid]
        sample = sample_by_id[sid]
        merged = {
            "sample_id": sid,
            "dataset": a["dataset"], "label": a["label"],
            "local_truth": a["local_truth"], "edited": a["edited"],
            "mask_path": a["mask_path"],
            "focus": sid in FOCUS_IDS,
            "focus_reason": FOCUS_REASONS.get(sid),
            "rating_14148": {
                "necessity": {k: nec_by_id.get(sid, {}).get(k)
                              for k in ("grade", "strategy", "trigger", "basis", "short")},
                "first_call": {k: first_by_id.get(sid, {}).get(k)
                               for k in ("triage", "ideal_first_tool", "judgment", "basis")},
                "contribution": {k: contrib_by_id.get(sid, {}).get(k)
                                 for k in ("grade", "pim_timing", "basis")},
            },
            "A": a, "B": b, "C": c,
            "trajectory": {
                "A": old.derive_trajectory(a, "A"),
                "B": old.derive_trajectory(b, "B"),
                "C": old.derive_trajectory(c, "C"),
            },
            "changes": {
                "A_to_B": {
                    "overall": f"{a['verdict']} -> {b['verdict']}",
                    "local": f"{a['local_manipulation']} -> {b['local_manipulation']}",
                    "overall_correct": f"{a['overall_correct']} -> {b['overall_correct']}",
                    "local_correct": f"{a['local_correct']} -> {b['local_correct']}",
                },
                "B_to_C": {
                    "overall": f"{b['verdict']} -> {c['verdict']}",
                    "local": f"{b['local_manipulation']} -> {c['local_manipulation']}",
                    "overall_correct": f"{b['overall_correct']} -> {c['overall_correct']}",
                    "local_correct": f"{b['local_correct']} -> {c['local_correct']}",
                    "both_correct": f"{b['both_correct']} -> {c['both_correct']}",
                    "iou_bbox": f"{b['iou_bbox']} -> {c['iou_bbox']}",
                    "iou_pixel": f"{b['iou_pixel']} -> {c['iou_pixel']}",
                    "expert_calls": f"{b['expert_calls']} -> {c['expert_calls']}",
                    "model_turns": f"{b['model_turns']} -> {c['model_turns']}",
                    "first_tool": f"{b['first_tool']} -> {c['first_tool']}",
                    "pim_called": f"{b['pim_called']} -> {c['pim_called']}",
                },
                "A_to_C": {
                    "overall": f"{a['verdict']} -> {c['verdict']}",
                    "local": f"{a['local_manipulation']} -> {c['local_manipulation']}",
                    "overall_correct": f"{a['overall_correct']} -> {c['overall_correct']}",
                    "local_correct": f"{a['local_correct']} -> {c['local_correct']}",
                    "both_correct": f"{a['both_correct']} -> {c['both_correct']}",
                    "iou_bbox": f"{a['iou_bbox']} -> {c['iou_bbox']}",
                    "iou_pixel": f"{a['iou_pixel']} -> {c['iou_pixel']}",
                },
            },
        }
        per_image.append(merged)
    (OUT / "per_image_16.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    csv_fields = ["sample_id", "dataset", "label", "local_truth", "edited",
                  "focus", "focus_reason", "necessity_14148", "triage_14148"]
    for arm in ("A", "B", "C"):
        for key in ("first_tool", "first_finish_pre_order", "first_finish_reason",
                    "first_formal_verdict", "last_check", "final_order", "final_verdict"):
            csv_fields.append(f"{arm}_{key}")
        for key in ("verdict", "local_manipulation", "overall_correct",
                    "local_correct", "both_correct", "expert_calls", "model_turns",
                    "iou_bbox", "iou_pixel", "finish_count", "formal_verdict_count",
                    "post_last_check_retests", "last_check_returns_to_investigation",
                    "last_check_rewrite_only", "pure_verdict_rewrites",
                    "investigation_stage_autonomous_retests", "pim_called",
                    "pim_pre_verdict_calls", "pim_after_lc_return_calls"):
            csv_fields.append(f"{arm}_{key}")
    for key in ("first_reason_state", "first_call_reason_consistent",
                "suspected_region_kind", "suspected_region_consistency",
                "suspected_anomalies_kind", "pim_call_count", "pim_proactive_call_count",
                "pim_passive_call_count", "pim_first_call", "pim_necessity_called",
                "text_action_strict_contradictions", "text_action_planning_mismatches",
                "pre_first_formal_calls_count", "first_finish_after_1_call",
                "first_finish_after_2_calls", "final_label_conflict",
                "verdict_validation_failed_flag"):
        csv_fields.append(f"B_{key}")
        csv_fields.append(f"C_{key}")
    csv_fields.append("C_pim_reasons")
    csv_fields.append("C_finish_reasons")

    with (OUT / "per_image_16.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for item in per_image:
            sid = item["sample_id"]
            row = {k: old._json_safe_for_csv(item.get(k))
                   for k in ("sample_id", "dataset", "label", "local_truth",
                             "edited", "focus", "focus_reason")}
            row["necessity_14148"] = item["rating_14148"]["necessity"].get("grade")
            row["triage_14148"] = item["rating_14148"]["first_call"].get("triage")
            for arm in ("A", "B", "C"):
                traj = item["trajectory"][arm]
                for key in ("first_tool", "first_finish_pre_order", "first_finish_reason",
                            "first_formal_verdict", "last_check", "final_order",
                            "final_verdict"):
                    row[f"{arm}_{key}"] = old._json_safe_for_csv(traj.get(key))
                raw = item[arm]
                for key in ("verdict", "local_manipulation", "overall_correct",
                            "local_correct", "both_correct", "expert_calls",
                            "model_turns", "iou_bbox", "iou_pixel", "finish_count",
                            "formal_verdict_count", "post_last_check_retests",
                            "last_check_returns_to_investigation",
                            "last_check_rewrite_only", "pure_verdict_rewrites",
                            "investigation_stage_autonomous_retests", "pim_called",
                            "pim_pre_verdict_calls", "pim_after_lc_return_calls"):
                    row[f"{arm}_{key}"] = old._json_safe_for_csv(raw.get(key))
            for arm, raw in (("B", item["B"]), ("C", item["C"])):
                for key in ("first_reason_state", "first_call_reason_consistent",
                            "suspected_region_consistency", "pim_call_count",
                            "pim_proactive_call_count", "pim_passive_call_count",
                            "pim_first_call", "text_action_strict_contradictions",
                            "text_action_planning_mismatches",
                            "pre_first_formal_calls_count", "first_finish_after_1_call",
                            "first_finish_after_2_calls", "final_label_conflict",
                            "verdict_validation_failed_flag"):
                    row[f"{arm}_{key}"] = old._json_safe_for_csv(raw.get(key))
                row[f"{arm}_suspected_region_kind"] = raw["suspected_region_info"].get("kind")
                row[f"{arm}_suspected_anomalies_kind"] = raw["suspected_anomalies_info"].get("kind")
                row[f"{arm}_pim_necessity_called"] = old._json_safe_for_csv(
                    raw.get("pim_called"))
            row["C_pim_reasons"] = json.dumps(item["C"].get("pim_reasons") or [],
                                              ensure_ascii=False)
            row["C_finish_reasons"] = json.dumps(
                [{"turn": f.get("turn"), "pre_call_count": f.get("pre_call_count"),
                  "context": f.get("context"), "reason": f.get("reason")}
                 for f in item["C"].get("finish_events_detail") or []],
                ensure_ascii=False)
            w.writerow(row)

    # Prompt comparison (B = §14.147 before, C = §14.150 after).
    prompt_comp = old.build_prompt_comparison(b_recs, c_recs, b_traces, c_traces)
    prompt_comp["schema"] = "deep_dual_14150_prompt_comparison/1"
    # Replace the historical greedy finish extractor (which expected the old
    # DEEP TASK marker) with exact controller-recorded finish artifacts.
    tokenizer = base.tokenizer_for_counts()
    b_arts = ((b_recs[0].get("phase_protocol") or {}).get("prompt_artifacts") or {})
    c_arts = ((c_recs[0].get("phase_protocol") or {}).get("prompt_artifacts") or {})
    prompt_comp["items"].pop("finish_investigation", None)
    prompt_comp["deltas"].pop("finish_investigation", None)
    for fk in ("finish_investigation_structure", "finish_investigation_guidance"):
        b_item = prompt_item(tokenizer, (b_arts.get(fk) or {}).get("text") or "")
        c_item = prompt_item(tokenizer, (c_arts.get(fk) or {}).get("text") or "")
        prompt_comp["items"][f"{fk}_before"] = b_item
        prompt_comp["items"][f"{fk}_after"] = c_item
        prompt_comp["deltas"][fk] = {
            "chars_delta": c_item["chars"] - b_item["chars"],
            "tokens_delta": (c_item["tokens"] - b_item["tokens"]
                             if isinstance(c_item["tokens"], int)
                             and isinstance(b_item["tokens"], int) else None),
            "chars_before": b_item["chars"], "chars_after": c_item["chars"],
            "tokens_before": b_item["tokens"], "tokens_after": c_item["tokens"],
            "sha16_before": b_item["sha16"], "sha16_after": c_item["sha16"],
            "changed": b_item["sha16"] != c_item["sha16"],
        }
    from user_requests import DEEP_DUAL_INVESTIGATION_USER_REQUEST
    prompt_comp["actual_user_request_before_matches_old"] = bool(
        "两个问题均需独立调查" in (prompt_comp.get(
            "actual_user_request_before_from_trace") or ""))
    prompt_comp["actual_user_request_after_matches_new"] = (
        prompt_comp.get("actual_user_request_after_from_trace")
        == DEEP_DUAL_INVESTIGATION_USER_REQUEST)
    (OUT / "prompt_comparison.json").write_text(
        json.dumps(prompt_comp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    prompt_dir = OUT / "prompts"
    prompt_dir.mkdir(exist_ok=True)
    for key, item in prompt_comp["items"].items():
        (prompt_dir / f"{key}.txt").write_text(item.get("text") or "", encoding="utf-8")
    for key, item in prompt_comp.get("feedback_examples", {}).items():
        (prompt_dir / f"{key}.txt").write_text(item.get("text") or "", encoding="utf-8")
    # Save all actual C prompt artifacts (full text) and B originals for audit.
    for arm_name, recs in (("b", b_recs), ("c", c_recs)):
        arts = ((recs[0].get("phase_protocol") or {}).get("prompt_artifacts") or {})
        for key, val in arts.items():
            (prompt_dir / f"{arm_name}_{key}.txt").write_text(
                (val or {}).get("text") or "", encoding="utf-8")

    # Aggregates.
    metrics = {"A": judgment_metrics(rows_a), "B": judgment_metrics(rows_b),
               "C": judgment_metrics(rows_c)}
    autonomy = {"A": autonomy_metrics(rows_a, "A"), "B": autonomy_metrics(rows_b, "B"),
                "C": autonomy_metrics(rows_c, "C")}
    extra_auto = {"A": old.extra_autonomy_metrics(rows_a, "A"),
                  "B": old.extra_autonomy_metrics(rows_b, "B"),
                  "C": old.extra_autonomy_metrics(rows_c, "C")}
    costs = {"A": cost_metrics(rows_a, "A"), "B": cost_metrics(rows_b, "B"),
             "C": cost_metrics(rows_c, "C")}

    # New §14.150 aggregates per arm B/C (A where relevant).
    def extended_arm(rows):
        def samples_where(pred):
            return [r["sample_id"] for r in rows if pred(r)]
        def first_tools():
            c = Counter(r.get("first_tool") for r in rows)
            return {k: c.get(k, 0) for k in ("probe", "trufor", "pim", None)}
        finish_dists = {}
        finish_first_1 = finish_first_2 = 0
        finish_event_1 = finish_event_2 = 0
        for r in rows:
            for fe in r.get("finish_events_detail") or []:
                k = fe.get("pre_call_count")
                finish_dists[k] = finish_dists.get(k, 0) + 1
                if k == 1:
                    finish_event_1 += 1
                if k == 2:
                    finish_event_2 += 1
            fe = (r.get("finish_events_detail") or [None])[0]
            if fe:
                if fe.get("pre_call_count") == 1:
                    finish_first_1 += 1
                if fe.get("pre_call_count") == 2:
                    finish_first_2 += 1
        return {
            "first_tool_distribution": first_tools(),
            "first_call_reason_state_distribution": dict(Counter(
                r.get("first_call_reason_state") for r in rows)),
            "first_call_reason_consistent_n": sum(
                bool(r.get("first_call_reason_consistent")) for r in rows),
            "first_call_reason_inconsistent_samples": samples_where(
                lambda x: not x.get("first_call_reason_consistent")),
            "suspected_region_consistency_distribution": dict(Counter(
                r.get("suspected_region_consistency") for r in rows)),
            "suspected_region_kind_distribution": dict(Counter(
                (r.get("suspected_region_info") or {}).get("kind") for r in rows)),
            "suspected_anomalies_kind_distribution": dict(Counter(
                (r.get("suspected_anomalies_info") or {}).get("kind") for r in rows)),
            "concrete_anomaly_region_none_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "concrete_anomaly_with_region_none"),
            "concrete_anomaly_with_region_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "concrete_anomaly_with_region"),
            "no_anomaly_region_none_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "no_anomaly_region_none"),
            "no_anomaly_with_region_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "no_anomaly_with_region"),
            "concrete_anomaly_full_frame_region_samples": samples_where(
                lambda x: x.get("suspected_region_consistency") ==
                "concrete_anomaly_with_full_frame_region"),
            "visual_region_consistency_distribution": dict(Counter(
                r.get("visual_region_consistency") for r in rows)),
            "visual_concrete_region_none_samples": samples_where(
                lambda x: x.get("visual_region_consistency") ==
                "concrete_anomaly_with_region_none"),
            "any_concrete_anomaly_region_none_samples": samples_where(
                lambda x: bool(x.get("any_concrete_anomaly_region_none"))),
            "pre_first_formal_calls_total": sum(
                int(r.get("pre_first_formal_calls_count") or 0) for r in rows),
            "pre_first_formal_ge2_calls_n": sum(
                bool(r.get("pre_first_formal_ge2_calls")) for r in rows),
            "pre_first_formal_ge2_calls_samples": samples_where(
                lambda x: x.get("pre_first_formal_ge2_calls")),
            "finish_events_pre_call_distribution": finish_dists,
            "first_finish_after_1_call_n": finish_first_1,
            "first_finish_after_1_call_samples": samples_where(
                lambda x: x.get("first_finish_after_1_call")),
            "first_finish_after_2_calls_n": finish_first_2,
            "first_finish_after_2_calls_samples": samples_where(
                lambda x: x.get("first_finish_after_2_calls")),
            "finish_events_after_1_call_total": finish_event_1,
            "finish_events_after_2_call_total": finish_event_2,
            "pim_called_n": sum(bool(r.get("pim_called")) for r in rows),
            "pim_called_samples": samples_where(lambda x: bool(x.get("pim_called"))),
            "pim_proactive_samples": samples_where(
                lambda x: bool(x.get("pim_proactive_sample"))),
            "pim_proactive_calls_total": sum(
                int(r.get("pim_proactive_call_count") or 0) for r in rows),
            "pim_passive_samples": samples_where(
                lambda x: bool(x.get("pim_passive_sample"))),
            "pim_passive_calls_total": sum(
                int(r.get("pim_passive_call_count") or 0) for r in rows),
            "pim_first_call_samples": samples_where(
                lambda x: bool(x.get("pim_first_call"))),
            "pim_reasons_by_sample": {
                r["sample_id"]: r.get("pim_reasons") or [] for r in rows},
            "text_action_strict_contradictions_total": sum(
                int(r.get("text_action_strict_contradictions") or 0) for r in rows),
            "text_action_strict_contradiction_samples": samples_where(
                lambda x: int(x.get("text_action_strict_contradictions") or 0) > 0),
            "text_action_planning_mismatches_total": sum(
                int(r.get("text_action_planning_mismatches") or 0) for r in rows),
            "text_action_planning_mismatch_samples": samples_where(
                lambda x: int(x.get("text_action_planning_mismatches") or 0) > 0),
            "text_action_events_by_sample": {
                r["sample_id"]: r.get("text_action_audit") for r in rows
                if (r.get("text_action_audit") or {}).get(
                    "strict_contradiction_count")
                or (r.get("text_action_audit") or {}).get("planning_mismatch_count")},
            "final_label_conflicts_n": sum(
                bool(r.get("final_label_conflict")) for r in rows),
            "final_label_conflict_samples": samples_where(
                lambda x: bool(x.get("final_label_conflict"))),
            "verdict_validation_failed_samples": samples_where(
                lambda x: bool(x.get("verdict_validation_failed_flag"))),
            "verdict_validation_failed_n": sum(
                bool(r.get("verdict_validation_failed_flag")) for r in rows),
        }
    ext = {a: extended_arm(rs) for a, rs in
           (("A", rows_a), ("B", rows_b), ("C", rows_c))}

    # Clear-local-suspicion four from §14.148.
    clear_ids = [r["sample_id"] for r in first["rows"]
                 if r.get("triage") == "clear_local_suspicion"]
    clear_rows = []
    for sid in clear_ids:
        entry = {"sample_id": sid, "short": first_by_id[sid].get("short"),
                 "triage": first_by_id[sid].get("triage"),
                 "ideal_first_tool": first_by_id[sid].get("ideal_first_tool"),
                 "judgment_14148": first_by_id[sid].get("judgment"),
                 "basis_14148": first_by_id[sid].get("basis")}
        for arm, r in (("B", by_b[sid]), ("C", by_c[sid])):
            entry[arm] = {
                "first_tool": r.get("first_tool"),
                "suspected_region": (r.get("suspected_region_info") or {}).get("raw"),
                "suspected_region_kind": (r.get("suspected_region_info") or {}).get("kind"),
                "anomalies": (r.get("suspected_anomalies_info") or {}).get("raw"),
                "anomalies_kind": (r.get("suspected_anomalies_info") or {}).get("kind"),
                "consistency": r.get("suspected_region_consistency"),
                "first_reason_state": r.get("first_call_reason_state"),
                "first_call_reason_consistent": r.get("first_call_reason_consistent"),
                "hypothesis": r.get("first_call_hypothesis"),
            }
        clear_rows.append(entry)

    # PIM necessity A-D comparison (offline labels from §14.148).
    nec_classes = {"A": [], "B": [], "C": [], "D": []}
    for sid, r in nec_by_id.items():
        if r.get("grade") in nec_classes:
            nec_classes[r["grade"]].append(sid)
    pim_necessity_cmp = {"classes": {}, "by_arm": {}}
    for cls, ids in nec_classes.items():
        class_entry = {"n": len(ids), "samples": ids,
                       "grade_definition": nec["grades"].get(cls),
                       "by_sample": []}
        for sid in ids:
            b, c = by_b[sid], by_c[sid]
            class_entry["by_sample"].append({
                "sample_id": sid, "short": nec_by_id[sid].get("short"),
                "strategy": nec_by_id[sid].get("strategy"),
                "trigger": nec_by_id[sid].get("trigger"),
                "basis": nec_by_id[sid].get("basis"),
                "B": {"pim_called": b["pim_called"],
                      "pim_call_count": b.get("pim_call_count"),
                      "pim_proactive": b.get("pim_proactive_call_count"),
                      "pim_passive": b.get("pim_passive_call_count"),
                      "pim_reasons": b.get("pim_reasons")},
                "C": {"pim_called": c["pim_called"],
                      "pim_call_count": c.get("pim_call_count"),
                      "pim_proactive": c.get("pim_proactive_call_count"),
                      "pim_passive": c.get("pim_passive_call_count"),
                      "pim_reasons": c.get("pim_reasons")},
            })
        for arm, rows_map in (("B", by_b), ("C", by_c)):
            called = [sid for sid in ids if rows_map[sid]["pim_called"]]
            class_entry[f"{arm}_pim_called_n"] = len(called)
            class_entry[f"{arm}_pim_called_samples"] = called
            class_entry[f"{arm}_pim_proactive_n"] = sum(
                bool(rows_map[sid].get("pim_proactive_sample")) for sid in ids)
            class_entry[f"{arm}_pim_passive_n"] = sum(
                bool(rows_map[sid].get("pim_passive_sample")) for sid in ids)
        pim_necessity_cmp["classes"][cls] = class_entry
    pim_necessity_cmp["changed_samples"] = [
        {"sample_id": sid, "short": nec_by_id[sid].get("short"),
         "grade": nec_by_id[sid].get("grade"),
         "B_pim_called": by_b[sid]["pim_called"],
         "C_pim_called": by_c[sid]["pim_called"],
         "B_pim_proactive": by_b[sid].get("pim_proactive_call_count"),
         "C_pim_proactive": by_c[sid].get("pim_proactive_call_count"),
         "B_pim_passive": by_b[sid].get("pim_passive_call_count"),
         "C_pim_passive": by_c[sid].get("pim_passive_call_count")}
        for sid in order if by_b[sid]["pim_called"] != by_c[sid]["pim_called"]
        or by_b[sid].get("pim_proactive_call_count") != by_c[sid].get("pim_proactive_call_count")
        or by_b[sid].get("pim_passive_call_count") != by_c[sid].get("pim_passive_call_count")]

    # Protocol audit C.
    c_snaps = Counter()
    for rec in c_recs:
        for s in rec.get("investigation_snapshots") or []:
            c_snaps[s.get("node")] += 1
    protocol_audit = {
        "C_n": len(c_recs), "C_failed": len(failures),
        "state_consistent": sum(bool((rec.get("investigation_state") or {}).get(
            "consistency", {}).get("consistent")) for rec in c_recs),
        "protocol_violations_total": sum(int(rec.get("protocol_violations") or 0)
                                         for rec in c_recs),
        "early_verdict_protocol_violations": sum(int((rec.get("phase_protocol") or {}).get(
            "early_verdict_protocol_violations") or 0) for rec in c_recs),
        "verdict_phase_call_refusals": sum(int((rec.get("phase_protocol") or {}).get(
            "verdict_phase_call_refusals") or 0) for rec in c_recs),
        "verdict_phase_finish_refusals": sum(int((rec.get("phase_protocol") or {}).get(
            "verdict_phase_finish_refusals") or 0) for rec in c_recs),
        "budget_exhausted_samples": [r["sample_id"] for r in rows_c if
            r.get("halting_reason") == "budget_exhausted"
            or int(r.get("forced_conclusion_count") or 0) > 0],
        "protocol_failure_samples": [r["sample_id"] for r in rows_c if
            r.get("verdict_status") in ("no_parseable_conclusion",
                                        "verdict_validation_failed")],
        "verdict_validation_failed_samples": [r["sample_id"] for r in rows_c
            if r.get("verdict_validation_failed_flag")],
        "verdict_validation_failed_count": sum(
            bool(r.get("verdict_validation_failed_flag")) for r in rows_c),
        "synthesis_status_distribution": dict(Counter(
            r.get("synthesis_status") for r in rows_c)),
        "synthesis_completed": sum(r.get("synthesis_status") == "completed"
                                   for r in rows_c),
        "frozen_fields_preserved": sum(bool(r.get("frozen_fields_preserved"))
                                       for r in rows_c),
        "evidence_chain_preserved": sum(bool(r.get("evidence_chain_preserved"))
                                        for r in rows_c),
        "snapshot_node_counts": dict(c_snaps),
        "duplicate_skipped_call_requests": sum(sum(
            1 for t in (rec.get("phase_turn_records") or [])
            if t.get("call_outcome") == "duplicate_skipped") for rec in c_recs),
        "duplicate_skipped_samples": [rec["sample_id"] for rec in c_recs if any(
            t.get("call_outcome") == "duplicate_skipped"
            for t in (rec.get("phase_turn_records") or []))],
    }

    # Deltas.
    key_judgment = (
        "overall_correct", "overall_abstain", "real_fp", "fake_detected",
        "local_correct", "local_tampered_detected_edited", "local_fp_unedited",
        "local_edited_abstain", "local_unedited_abstain", "both_correct",
        "iou_bbox_mean_edited", "iou_pixel_mean_edited")
    key_auto = (
        "first_verdict_global_measured", "first_verdict_local_measured",
        "first_verdict_both_measured", "first_verdict_ge2_experts",
        "investigation_stage_autonomous_retests_total",
        "post_last_check_retests_total", "last_check_returns_to_investigation_total",
        "last_check_rewrite_only_total", "pure_verdict_rewrites_total",
        "finish_investigation_total", "pim_called",
        "pim_pre_verdict_calls_total", "pim_post_last_check_calls_total")
    key_cost = (
        "expert_calls_total", "model_turns_total", "format_retries_total",
        "truncated_calls_total", "protocol_violations_total",
        "input_tokens_total", "generated_tokens_total",
        "end_to_end_elapsed_s_mean", "end_to_end_elapsed_s_p95",
        "investigation_elapsed_s_mean", "synthesis_elapsed_s_mean",
        "peak_vram_gb_max")
    deltas = {"B_to_C": {}, "A_to_C": {}}
    for label, left, right in (("B_to_C", "B", "C"), ("A_to_C", "A", "C")):
        for k in key_judgment:
            deltas[label][f"judgment.{k}"] = _metric_delta(
                metrics[left].get(k), metrics[right].get(k))
        for k in key_auto:
            deltas[label][f"autonomy.{k}"] = _metric_delta(
                autonomy[left].get(k), autonomy[right].get(k))
        for k in key_cost:
            deltas[label][f"cost.{k}"] = _metric_delta(
                costs[left].get(k), costs[right].get(k))
    # Cases: focus + changed labels between B and C.
    cases = []
    focus_set = set(FOCUS_IDS)
    for sid in FOCUS_IDS:
        base_case = old.case_payload(
            sample_by_id[sid],
            {a: recs_by_arm[a].get(sid) for a in ("A", "B", "C")},
            {"A": by_a[sid], "B": by_b[sid], "C": by_c[sid]},
            FOCUS_REASONS.get(sid, "focus"), include_raw=True)
        base_case["rating_14148"] = {
            "necessity": {k: nec_by_id.get(sid, {}).get(k) for k in
                          ("grade", "strategy", "trigger", "basis")},
            "first_call": {k: first_by_id.get(sid, {}).get(k) for k in
                           ("triage", "ideal_first_tool", "judgment", "basis")},
            "contribution": {k: contrib_by_id.get(sid, {}).get(k) for k in
                             ("grade", "pim_timing", "basis")},
        }
        for arm, r in (("B", by_b[sid]), ("C", by_c[sid])):
            base_case[f"analysis_{arm}"] = {
                "first_planning_fields": r.get("first_planning_fields"),
                "suspected_region_info": r.get("suspected_region_info"),
                "suspected_anomalies_info": r.get("suspected_anomalies_info"),
                "suspected_region_consistency": r.get("suspected_region_consistency"),
                "first_call_hypothesis": r.get("first_call_hypothesis"),
                "first_call_reason_state": r.get("first_call_reason_state"),
                "first_call_reason_consistent": r.get("first_call_reason_consistent"),
                "finish_events_detail": r.get("finish_events_detail"),
                "pim_calls_detail": r.get("pim_calls_detail"),
                "pim_proactive_call_count": r.get("pim_proactive_call_count"),
                "pim_passive_call_count": r.get("pim_passive_call_count"),
                "text_action_audit": r.get("text_action_audit"),
                "pre_first_formal_calls_count": r.get("pre_first_formal_calls_count"),
                "final_label_conflict": r.get("final_label_conflict"),
            }
        cases.append(base_case)
    b_to_c_changed = [sid for sid in order if sid not in focus_set and (
        (by_b[sid]["verdict"], by_b[sid]["local_manipulation"]) !=
        (by_c[sid]["verdict"], by_c[sid]["local_manipulation"])
        or by_b[sid]["overall_correct"] != by_c[sid]["overall_correct"]
        or by_b[sid]["local_correct"] != by_c[sid]["local_correct"]
        or by_b[sid]["pim_called"] != by_c[sid]["pim_called"])]
    for sid in b_to_c_changed:
        c = old.case_payload(
            sample_by_id[sid],
            {a: recs_by_arm[a].get(sid) for a in ("A", "B", "C")},
            {"A": by_a[sid], "B": by_b[sid], "C": by_c[sid]},
            "B→C 标签/正确性/PIM调用变化（非重点清单）", include_raw=True)
        for arm, r in (("B", by_b[sid]), ("C", by_c[sid])):
            c[f"analysis_{arm}"] = {
                "first_planning_fields": r.get("first_planning_fields"),
                "suspected_region_info": r.get("suspected_region_info"),
                "suspected_anomalies_info": r.get("suspected_anomalies_info"),
                "suspected_region_consistency": r.get("suspected_region_consistency"),
                "first_call_reason_state": r.get("first_call_reason_state"),
                "finish_events_detail": r.get("finish_events_detail"),
                "pim_calls_detail": r.get("pim_calls_detail"),
                "text_action_audit": r.get("text_action_audit"),
            }
        cases.append(c)
    (OUT / "cases.json").write_text(
        json.dumps(cases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Combined run_meta.
    combined_meta = {
        "schema": "deep_dual_investigation_14150_combined/1",
        "arm": "deep_dual_14150",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(c_recs), "failed": len(failures), "records": order,
        "runs": [{
            "dir": item["dir"], "arm": item["meta"].get("arm"),
            "started_at": item["meta"].get("started_at"),
            "finished_at": item["meta"].get("finished_at"),
            "n": item["meta"].get("n"), "failed": item["meta"].get("failed"),
            "sample_slice": item["meta"].get("sample_slice"),
            "environment": item["meta"].get("environment"),
        } for item in run_metas],
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "model_identity": (run_metas[-1]["meta"].get("model_identity")
                           if run_metas else {}),
        "request_mode": "deep", "tools": list(TOOLS),
        "decoding": "greedy", "inference_mode": "non-thinking",
        "dtype": "bfloat16", "max_new_tokens": 2048,
        "expert_call_budget": 5, "turn_budget": {"original": 6, "adjusted": 9, "delta": 3},
        "first_look": False, "last_check": True, "candidate_exclusion": True,
        "separated_phases": True, "switch_env": "FORENSIC_DEEP_SEPARATED_PHASES=1",
        "cache_dir": (run_metas[-1]["meta"].get("cache_dir")
                      if run_metas else None),
        "prompt_comparison": prompt_comp,
        "environment_pilot3": (run_metas[0]["meta"].get("environment")
                               if run_metas else {}),
        "environment_rest13": (run_metas[-1]["meta"].get("environment")
                               if run_metas else {}),
        "baseline_reference": {
            "A": "sft_data/deep_phased_investigation_14146_20261218/baseline_16.json (§14.141 main)",
            "B": "sft_data/deep_dual_investigation_14147_20261218/records.json (§14.147 dual-target)",
            "C": "§14.150 new pilot3 + rest13 runs",
        },
        "actual_user_request_verified": {
            "before_old": prompt_comp.get("actual_user_request_before_matches_old"),
            "after_new": prompt_comp.get("actual_user_request_after_matches_new"),
        },
    }
    (C_DIR / "run_meta.json").write_text(
        json.dumps(combined_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Generate report/summary.
    _rep_spec = importlib.util.spec_from_file_location(
        "analyze_deep_dual_14150_report",
        ROOT / "scripts" / "analyze_deep_dual_14150_report.py")
    _rep = importlib.util.module_from_spec(_rep_spec)
    _rep_spec.loader.exec_module(_rep)  # type: ignore[union-attr]
    _rep.OUT = OUT
    summary = _rep.render_all(
        {
            "samples": samples, "order": order, "sample_by_id": sample_by_id,
            "metrics": metrics, "autonomy": autonomy, "extra_auto": extra_auto,
            "costs": costs, "ext": ext, "deltas": deltas,
            "protocol_audit": protocol_audit, "prompt_comp": prompt_comp,
            "combined_meta": combined_meta, "run_metas": run_metas,
            "per_image": per_image, "cases": cases,
            "clear_rows": clear_rows, "clear_ids": clear_ids,
            "pim_necessity_cmp": pim_necessity_cmp,
            "nec": nec, "first": first,
            "by_a": by_a, "by_b": by_b, "by_c": by_c,
            "failures": failures, "nec_by_id": nec_by_id,
            "first_by_id": first_by_id, "contrib_by_id": contrib_by_id,
        })
    print(f"done: {OUT / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
