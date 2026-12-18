#!/usr/bin/env python3
"""§14.145 offline replay: independent investigation state & abstention audit.

Replays the existing traces of:
  * §14.141 formal deep Base on the original 60 images (main branch data);
  * §14.143 33 diagnosed G trajectories (existing raw data worktree).

It reconstructs global/local investigation state at the first submitted
verdict and at final close, audits abstention reasons, and verifies state
consistency against the real evidence/execution records.  No model or expert
is called; no runtime decision, prompt, tool permission, threshold or label is
changed.

Use only for offline audit.  Outputs:
  sft_data/investigation_state_14145_20261218/analysis/
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experts.capabilities import CapabilityRegistry, load_registry  # noqa: E402
from state_machine.abstention_reasons import classify_abstention_reasons  # noqa: E402
from state_machine.investigation_state import (  # noqa: E402
    InvestigationTracker,
    STATUS_MEASURED,
    STATUS_UNAVAILABLE,
    STATUS_UNMEASURED,
)
from utils.parser import Parser  # noqa: E402

DEFAULT_OUT = ROOT / "sft_data/investigation_state_14145_20261218/analysis"
OUT_ROOT = ROOT / "sft_data/investigation_state_14145_20261218"
FULL60 = ROOT / "sft_data/deep_review_independent_synthesis_14141_20261215/full60"
RAW_14142 = Path("/root/autodl-tmp/innovation_project_base200_raw_14142")
G_RAW_REL = "sft_data/base200_full_comparison_14142_20261216"
TRUTH_60 = ROOT / "sft_data/deep_review_delivery_14138_20261215/samples_60.json"
TRUTH_200 = ROOT / "sft_data/base200_full_comparison_14142_20261216/samples_200.json"
REF_14143 = OUT_ROOT / "reference_14143_selection.json"
KNOWN_TOOLS = ("probe", "trufor", "pim")


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256_file(path: Path) -> Optional[str]:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def parse_verdict_safe(raw: str) -> Optional[dict]:
    verdict = Parser.parse_verdict(raw or "")
    if verdict:
        return verdict
    m = re.search(r"<verdict>\s*(.*?)\s*</verdict>", raw or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


def parse_calls_raw(raw: str) -> List[str]:
    try:
        calls, _verdicts, _unclosed, _stripped = Parser._scan_top_level(
            raw or "", known_tools=KNOWN_TOOLS)
        return [str(name) for name, _bbox in calls]
    except Exception:
        return re.findall(r"<call_([A-Za-z0-9_\-]+)>", raw or "")


def parse_output(raw: str) -> dict:
    calls = parse_calls_raw(raw)
    verdict = parse_verdict_safe(raw)
    reasoning = Parser.parse_reasoning(raw or "") or ""
    planning = Parser.parse_planning(raw or "") or ""
    if calls:
        return {"kind": "call", "calls": calls, "verdict": None,
                "reasoning": reasoning, "planning": planning}
    if verdict is not None and (verdict.get("verdict")
                                or verdict.get("local_manipulation")):
        return {"kind": "verdict", "calls": [], "verdict": verdict,
                "reasoning": reasoning, "planning": planning}
    return {"kind": "other", "calls": [], "verdict": None,
            "reasoning": reasoning, "planning": planning}


def classify_prev_user(value: str) -> str:
    val = value or ""
    if val.startswith("<image>"):
        return "initial"
    if val.startswith("{"):
        return "evidence"
    if val.startswith("[System: LAST CHECK"):
        return "last_check"
    if val.startswith("[System: 局部证据复核提示"):
        return "local_followup_hint"
    if val.startswith("[System: 深判局部证据提示"):
        return "deep_local_hint"
    if val.startswith("[System: 本会话状态"):
        return "state"
    if val.startswith("[System:"):
        return "other_system"
    return "other"


def canonical_tool(registry: CapabilityRegistry, name: str) -> str:
    if not name:
        return ""
    binding = registry.binding(str(name)) or registry.binding_for_source(str(name))
    return binding.call_id if binding else str(name)


def served_tools_from_trace(trace: dict, registry: CapabilityRegistry) -> dict:
    meta = trace.get("metadata") or {}
    out: Dict[str, str] = {}
    tb = meta.get("tool_bindings") or {}
    if isinstance(tb, dict):
        for call_id, info in tb.items():
            if isinstance(info, dict):
                source = info.get("expert") or info.get("source_name")
            else:
                source = info
            if call_id and source:
                out[str(call_id)] = str(source)
    if not out:
        for source in meta.get("available_experts") or []:
            binding = registry.binding_for_source(str(source))
            if binding is not None:
                out[binding.call_id] = str(source)
    if not out:
        for tok in trace.get("evidence_chain") or []:
            if not isinstance(tok, dict):
                continue
            source = tok.get("source")
            call_id = tok.get("call_id") or (
                registry.call_id_for_source(source) if source else None)
            if call_id and source:
                out[str(call_id)] = str(source)
    if not out:
        out = {
            "probe": "probe_dino_expert",
            "trufor": "trufor_expert",
            "pim": "pim_expert",
        }
    return out


def _extract_notice_tool(text: str, pattern: str) -> Optional[str]:
    m = re.search(pattern, text or "")
    if not m:
        return None
    return m.group(1).strip("`[]()（） ")


FAILURE_NOTICE_PATTERNS = [
    r"工具\s*`([^`]+)`\s*执行失败",
    r"工具\s*([A-Za-z0-9_\-]+)\s*执行失败",
]
DUPLICATE_NOTICE_PATTERNS = [
    r"工具\s*`([^`]+)`\s*已在本会话",
    r"工具\s*([A-Za-z0-9_\-]+)\s*已在本会话",
]
UNAVAILABLE_NOTICE_PATTERNS = [
    r"本次会话不提供\s*`?([A-Za-z0-9_\-]+)`?",
]


def _snapshot_compact(tracker: InvestigationTracker) -> dict:
    snap = tracker.snapshot(include_history=False)
    g = snap["global_investigation"]
    l = snap["local_investigation"]
    return {
        "global_status": g["status"],
        "local_status": l["status"],
        "global_measured_tools": list(g["measured_tools"]),
        "local_measured_tools": list(l["measured_tools"]),
        "global_available_tools": list(g["available_tools"]),
        "local_available_tools": list(l["available_tools"]),
        "global_failed_tools": list(g["failed_tools"]),
        "local_failed_tools": list(l["failed_tools"]),
    }


def replay_one(
    record: dict,
    trace: dict,
    registry: CapabilityRegistry,
    *,
    dataset_label: str,
) -> dict:
    """Replay one trace; return per-sample audit record."""
    conv = trace.get("conversations") or []
    served = served_tools_from_trace(trace, registry)
    tracker = InvestigationTracker(registry, served)

    pending: List[dict] = []
    calls: List[dict] = []
    verdicts: List[dict] = []
    prior_verdicts = 0
    first_verdict = None
    first_post_local = None
    skipped_notice_count = 0
    orphan_evidence_count = 0

    for turn_index, turn in enumerate(conv):
        if turn.get("from") == "gpt":
            raw = str(turn.get("value") or "")
            prev_val = str(conv[turn_index - 1].get("value") or "") \
                if turn_index > 0 else ""
            trigger = classify_prev_user(prev_val)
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
                    event = {
                        "tool": canonical_tool(registry, tool),
                        "raw_tool": tool,
                        "trigger": trigger,
                        "category": category,
                        "prior_verdicts": prior_verdicts,
                        "turn_index": turn_index,
                        "executed": False,
                        "outcome": None,
                    }
                    calls.append(event)
                    pending.append(event)
            elif parsed["kind"] == "verdict":
                v = parsed["verdict"] or {}
                compact = _snapshot_compact(tracker)
                round_rec = {
                    "round": len(verdicts) + 1,
                    "turn_index": turn_index,
                    "overall": v.get("verdict"),
                    "local": v.get("local_manipulation"),
                    "certainty": v.get("certainty"),
                    **compact,
                }
                verdicts.append(round_rec)
                if first_verdict is None:
                    first_verdict = round_rec
                if first_post_local is None and compact["local_status"] == STATUS_MEASURED:
                    first_post_local = round_rec
                prior_verdicts += 1
        elif turn.get("from") == "user":
            val = str(turn.get("value") or "")
            # Evidence JSON delivered to the model.
            if val.startswith("{"):
                try:
                    obj = json.loads(val)
                except Exception:
                    obj = None
                if isinstance(obj, dict) and obj.get("evidence_id") and (
                        obj.get("expert") or obj.get("call_id") or obj.get("source")):
                    tool = obj.get("call_id") or obj.get("expert") or obj.get("source")
                    tool = canonical_tool(registry, str(tool))
                    pending_event = next(
                        (e for e in pending if e["tool"] == tool), None)
                    if pending_event is not None:
                        pending.remove(pending_event)
                        pending_event["executed"] = True
                        pending_event["outcome"] = (
                            "failed" if obj.get("status") == "failed" else "measured")
                    else:
                        orphan_evidence_count += 1
                    if obj.get("status") == "failed":
                        tracker.record_failure(
                            tool,
                            failure_kind="evidence_failed",
                            reason="delivered evidence status=failed",
                            turn=turn_index)
                    else:
                        tracker.record_measurement(
                            tool,
                            evidence_id=str(obj.get("evidence_id")),
                            token=obj,
                            turn=turn_index)
                continue
            # Controller notices about execution failures.
            for pat in FAILURE_NOTICE_PATTERNS:
                tool_name = _extract_notice_tool(val, pat)
                if tool_name:
                    tool = canonical_tool(registry, tool_name)
                    pending_event = next(
                        (e for e in pending if e["tool"] == tool), None)
                    if pending_event is not None:
                        pending.remove(pending_event)
                        pending_event["executed"] = True
                        pending_event["outcome"] = "failed"
                    tracker.record_failure(
                        tool, failure_kind="execution_error",
                        reason="工具执行失败通知", turn=turn_index)
                    break
            else:
                # Duplicate skipped by controller.
                skip_tool = None
                for pat in DUPLICATE_NOTICE_PATTERNS:
                    skip_tool = _extract_notice_tool(val, pat)
                    if skip_tool:
                        break
                if skip_tool or "已跳过执行" in val:
                    skipped_notice_count += 1
                    tool = canonical_tool(registry, skip_tool) if skip_tool else None
                    pending_event = next(
                        (e for e in pending if tool is None or e["tool"] == tool),
                        None)
                    if pending_event is not None:
                        pending.remove(pending_event)
                        pending_event["executed"] = False
                        pending_event["outcome"] = "skipped_duplicate"
                    continue
                # Unavailable tool notice.
                unavailable_tool = None
                for pat in UNAVAILABLE_NOTICE_PATTERNS:
                    unavailable_tool = _extract_notice_tool(val, pat)
                    if unavailable_tool:
                        break
                if unavailable_tool:
                    tool = canonical_tool(registry, unavailable_tool)
                    pending_event = next(
                        (e for e in pending if e["tool"] == tool), None)
                    if pending_event is not None:
                        pending.remove(pending_event)
                        pending_event["outcome"] = "tool_unavailable"
                    continue

    # Any pending requests with no result were not executed.
    for event in pending:
        event["outcome"] = event.get("outcome") or "no_result"

    # --- termination facts and final close state -------------------------
    fv = trace.get("final_verdict") or {}
    meta = trace.get("metadata") or {}
    halting_reason = (record.get("halting_reason")
                      or meta.get("halting_reason")
                      or fv.get("policy_reason"))
    verdict_status = fv.get("verdict_status") or record.get("verdict_status")
    verdict_validation_failed = bool(
        fv.get("verdict_validation_failed")
        or record.get("verdict_validation_failed"))
    last_check_unresolved = (
        fv.get("last_check_unresolved")
        or record.get("last_check_unresolved")
        or [])
    validation = fv.get("verdict_validation") or record.get("verdict_validation") or {}
    validation_budget = any(
        isinstance(chk, dict) and chk.get("reason") == "budget_exhausted"
        for chk in (validation.get("checks") or []))
    last_check_budget = any(
        isinstance(item, dict) and item.get("reason") == "budget_exhausted"
        for item in last_check_unresolved)
    budget_exhausted = bool(
        halting_reason == "budget_exhausted"
        or validation_budget or last_check_budget)
    format_failure = bool(
        verdict_status == "no_parseable_conclusion"
        or verdict_validation_failed
        or halting_reason in ("format_failure", "loop_protection"))
    tracker.record_termination(
        halting_reason or None,
        turn=len(verdicts),
        verdict_status=verdict_status,
        format_failure=format_failure,
        budget_exhausted=budget_exhausted,
        details={
            "protocol_violations": int(
                meta.get("protocol_violations")
                or record.get("protocol_violations") or 0),
            "format_failure_turns": int(
                meta.get("format_failure_turns")
                or record.get("format_failure_turns") or 0),
            "invalid_action_turns": int(
                meta.get("invalid_action_turns")
                or record.get("invalid_action_turns") or 0),
        })
    evidence_chain = trace.get("evidence_chain") or []
    final_snapshot = tracker.snapshot(
        budget_exhausted=budget_exhausted,
        termination_reason=halting_reason or None,
        turn=len(verdicts),
        evidence_chain=evidence_chain,
    )
    # Model text used only for semantic-reason auditing.
    model_reasoning = (record.get("reasoning")
                       or fv.get("reasoning") or "")
    model_report = (record.get("report") or fv.get("report") or "")
    if not model_reasoning:
        for turn in reversed(conv):
            if turn.get("from") != "gpt":
                continue
            parsed = parse_output(str(turn.get("value") or ""))
            if parsed.get("verdict") is not None and (
                    parsed.get("reasoning") or parsed.get("planning")):
                model_reasoning = parsed.get("reasoning") or parsed.get("planning")
                break
    if not model_reasoning:
        for turn in reversed(conv):
            if turn.get("from") != "gpt":
                continue
            parsed = parse_output(str(turn.get("value") or ""))
            if parsed.get("reasoning") or parsed.get("planning"):
                model_reasoning = parsed.get("reasoning") or parsed.get("planning")
                break
    overall_label = fv.get("verdict") or record.get("verdict")
    local_label = fv.get("local_manipulation") or record.get("local_manipulation")
    failed_tool_calls = (record.get("failed_tool_calls")
                         or meta.get("failed_tool_calls") or [])
    abstention = classify_abstention_reasons(
        overall_label=overall_label,
        local_label=local_label,
        investigation_state=final_snapshot,
        verdict_status=verdict_status,
        verdict_validation_failed=verdict_validation_failed,
        halting_reason=halting_reason,
        budget_exhausted=budget_exhausted,
        format_failure=format_failure,
        model_reasoning=model_reasoning,
        model_report=model_report,
        objective_context={
            "format_failure_turns": int(
                meta.get("format_failure_turns")
                or record.get("format_failure_turns") or 0),
            "invalid_action_turns": int(
                meta.get("invalid_action_turns")
                or record.get("invalid_action_turns") or 0),
            "protocol_violations": int(
                meta.get("protocol_violations")
                or record.get("protocol_violations") or 0),
            "termination_reason": halting_reason,
        },
        last_check_unresolved=last_check_unresolved,
        failed_tool_calls=failed_tool_calls,
    )

    # Verify states against actual evidence/executed order.
    successful_tools = [
        canonical_tool(registry, str(tok.get("call_id") or tok.get("source") or ""))
        for tok in evidence_chain
        if isinstance(tok, dict) and tok.get("status", "measured") != "failed"
        and (tok.get("call_id") or tok.get("source"))
    ]
    failed_tools = [
        canonical_tool(registry, str(tok.get("call_id") or tok.get("source") or ""))
        for tok in evidence_chain
        if isinstance(tok, dict) and tok.get("status") == "failed"
        and (tok.get("call_id") or tok.get("source"))
    ]
    exec_order = record.get("executed_order")
    order_consistent = True
    if isinstance(exec_order, list):
        # executed_order in runner is usually evidence-token order (success
        # plus failed token if present); compare successful tools if lengths
        # differ only by failed tokens.
        order_consistent = sorted(successful_tools) == sorted(
            canonical_tool(registry, str(t)) for t in exec_order)

    # Retest counts (executed only).
    def _cnt(events, category):
        return sum(1 for e in events
                   if e.get("executed") and e.get("category") == category)

    executed_calls = [e for e in calls if e.get("executed")]
    category_counts = Counter(e["category"] for e in executed_calls)
    requested_counts = Counter(e["category"] for e in calls)

    first = first_verdict or {}
    post_local = first_post_local or {}
    return {
        "dataset": dataset_label,
        "sample_id": record.get("sample_id") or trace.get("id"),
        "truth_overall": record.get("label", record.get("truth_overall")),
        "truth_local": record.get("truth_local", record.get("local_manipulation_truth")),
        "final_verdict": overall_label,
        "final_local": local_label,
        "verdict_status": verdict_status,
        "halting_reason": halting_reason,
        "budget_exhausted": budget_exhausted,
        "format_failure": format_failure,
        "first_verdict": first,
        "first_post_local_verdict": post_local,
        "verdict_history": verdicts,
        "first_global_status": first.get("global_status"),
        "first_local_status": first.get("local_status"),
        "first_global_measured_tools": first.get("global_measured_tools", []),
        "first_local_measured_tools": first.get("local_measured_tools", []),
        "first_global_available_tools": first.get("global_available_tools", []),
        "first_local_available_tools": first.get("local_available_tools", []),
        "first_definite_overall_before_measured": bool(
            first.get("overall") in ("Real", "Fake")
            and first.get("global_status") != STATUS_MEASURED),
        "first_definite_local_before_measured": bool(
            first.get("local") in ("Tampered", "Not tampered")
            and first.get("local_status") != STATUS_MEASURED),
        "first_local_before_local_measured": bool(
            first and first.get("local_status") != STATUS_MEASURED),
        "first_local_label": first.get("local"),
        "first_overall_label": first.get("overall"),
        "post_local_overall_label": post_local.get("overall"),
        "post_local_local_label": post_local.get("local"),
        "changed_first_to_post_local_overall": bool(
            first and post_local
            and first.get("overall") != post_local.get("overall")),
        "changed_first_to_post_local_local": bool(
            first and post_local
            and first.get("local") != post_local.get("local")),
        "changed_first_to_final_overall": bool(
            first and first.get("overall") != overall_label),
        "changed_first_to_final_local": bool(
            first and first.get("local") != local_label),
        "changed_post_local_to_final_overall": bool(
            post_local and post_local.get("overall") != overall_label),
        "changed_post_local_to_final_local": bool(
            post_local and post_local.get("local") != local_label),
        "final_global_status": final_snapshot["global_investigation"]["status"],
        "final_local_status": final_snapshot["local_investigation"]["status"],
        "final_global_measured_tools": final_snapshot["global_investigation"]["measured_tools"],
        "final_local_measured_tools": final_snapshot["local_investigation"]["measured_tools"],
        "final_global_failed_tools": final_snapshot["global_investigation"]["failed_tools"],
        "final_local_failed_tools": final_snapshot["local_investigation"]["failed_tools"],
        "final_global_available_tools": final_snapshot["global_investigation"]["available_tools"],
        "final_local_available_tools": final_snapshot["local_investigation"]["available_tools"],
        "final_global_can_retest": final_snapshot["global_investigation"]["can_retest"],
        "final_local_can_retest": final_snapshot["local_investigation"]["can_retest"],
        "state_consistency": final_snapshot.get("consistency") or {},
        "state_consistent": bool((final_snapshot.get("consistency") or {}).get("consistent")),
        "order_consistent": bool(order_consistent),
        "successful_tools_from_evidence": successful_tools,
        "failed_tools_from_evidence": failed_tools,
        "call_events": calls,
        "calls_executed": len(executed_calls),
        "calls_requested": len(calls),
        "category_executed": dict(category_counts),
        "category_requested": dict(requested_counts),
        "first_calls": _cnt(calls, "first"),
        "post_last_check_retest_calls": _cnt(calls, "post_last_check_retest"),
        "autonomous_followup_before_verdict_calls": _cnt(
            calls, "autonomous_followup_before_verdict"),
        "autonomous_retest_after_verdict_calls": _cnt(
            calls, "autonomous_retest_after_verdict"),
        "skipped_duplicate_calls": sum(
            1 for e in calls if e.get("outcome") == "skipped_duplicate"),
        "skipped_notice_count": skipped_notice_count,
        "orphan_evidence_count": orphan_evidence_count,
        "abstention_reasons": abstention,
        "overall_abstention_kind": abstention["overall"]["abstention_kind"],
        "overall_primary_reason": abstention["overall"]["primary_reason"],
        "overall_reasons": [r["code"] for r in abstention["overall"]["reasons"]],
        "local_abstention_kind": abstention["local"]["abstention_kind"],
        "local_primary_reason": abstention["local"]["primary_reason"],
        "local_reasons": [r["code"] for r in abstention["local"]["reasons"]],
        "final_snapshot": final_snapshot,
        "model_reasoning_chars": len(model_reasoning or ""),
        "model_report_chars": len(model_report or ""),
    }


def load_14141_records() -> List[Tuple[dict, dict]]:
    out = []
    for b in ("batch1", "batch2"):
        recs = load_json(FULL60 / b / "records.json")
        for rec in recs:
            tp = Path(rec["trace_path"])
            if not tp.is_absolute():
                tp = ROOT / tp
            out.append((rec, load_json(tp)))
    return out


def load_14143_records(selection_ids: Iterable[str]) -> List[Tuple[dict, dict]]:
    wanted = set(selection_ids)
    raw_root = RAW_14142
    exp = raw_root / G_RAW_REL
    found = {}
    for batch in (1, 2, 3, 4):
        p = exp / f"batch{batch}/G_auto_deep/records.json"
        if not p.exists():
            continue
        for rec in load_json(p):
            if rec.get("sample_id") in wanted:
                found[rec["sample_id"]] = rec
    out = []
    for sid in selection_ids:
        rec = found.get(sid)
        if rec is None:
            continue
        tp = Path(rec.get("trace_path") or "")
        cand = [tp] if tp.is_absolute() else [raw_root / tp, exp / tp]
        trace = {}
        for c in cand:
            if c.exists():
                trace = load_json(c)
                break
        out.append((rec, trace))
    return out


def _pct(num, den):
    return round(num / den, 4) if den else None


def aggregate(samples: List[dict]) -> dict:
    n = len(samples)

    def status_pair(s):
        return f"{s.get('first_global_status')}|{s.get('first_local_status')}"

    first_global = Counter(s.get("first_global_status") for s in samples)
    first_local = Counter(s.get("first_local_status") for s in samples)
    final_global = Counter(s.get("final_global_status") for s in samples)
    final_local = Counter(s.get("final_local_status") for s in samples)
    first_measured_global_tools = Counter(
        ">".join(s.get("first_global_measured_tools") or []) or "none"
        for s in samples)
    first_measured_local_tools = Counter(
        ">".join(s.get("first_local_measured_tools") or []) or "none"
        for s in samples)
    overall_kinds = Counter(s.get("overall_abstention_kind") for s in samples)
    local_kinds = Counter(s.get("local_abstention_kind") for s in samples)
    overall_primary = Counter(
        s.get("overall_primary_reason") for s in samples
        if s.get("overall_primary_reason"))
    local_primary = Counter(
        s.get("local_primary_reason") for s in samples
        if s.get("local_primary_reason"))

    def reason_lists(key, kind_key="overall_abstention_kind"):
        out = defaultdict(list)
        for s in samples:
            if s.get(kind_key) == "model_active_abstention":
                out[s.get(key)].append(s["sample_id"])
        return {k: v for k, v in sorted(out.items()) if k}

    first_definite_overall = [
        s for s in samples if s.get("first_definite_overall_before_measured")]
    first_definite_local = [
        s for s in samples if s.get("first_definite_local_before_measured")]
    final_definite_overall = [
        s for s in samples
        if s.get("final_verdict") in ("Real", "Fake")
        and s.get("final_global_status") != STATUS_MEASURED]
    final_definite_local = [
        s for s in samples
        if s.get("final_local") in ("Tampered", "Not tampered")
        and s.get("final_local_status") != STATUS_MEASURED]
    before_local = [
        s for s in samples if s.get("first_local_before_local_measured")]
    post_local_exists = [
        s for s in samples if s.get("first_post_local_verdict")]

    def trans(pairs, field_old, field_new):
        return dict(Counter(
            f"{a}->{b}" for a, b in pairs))

    local_first_to_post = trans(
        [(s.get("first_local_label"), s.get("post_local_local_label"))
         for s in before_local if s.get("post_local_local_label")],
        "", "")
    overall_first_to_post = trans(
        [(s.get("first_overall_label"), s.get("post_local_overall_label"))
         for s in before_local if s.get("post_local_overall_label")],
        "", "")
    local_first_to_final = trans(
        [(s.get("first_local_label"), s.get("final_local"))
         for s in samples if s.get("first_local_label")], "", "")
    overall_first_to_final = trans(
        [(s.get("first_overall_label"), s.get("final_verdict"))
         for s in samples if s.get("first_overall_label")], "", "")
    local_post_to_final = trans(
        [(s.get("post_local_local_label"), s.get("final_local"))
         for s in post_local_exists], "", "")
    overall_post_to_final = trans(
        [(s.get("post_local_overall_label"), s.get("final_verdict"))
         for s in post_local_exists], "", "")

    executed_categories = Counter()
    for s in samples:
        executed_categories.update(s.get("category_executed") or {})
    requested_categories = Counter()
    for s in samples:
        requested_categories.update(s.get("category_requested") or {})
    autonomous_total = (executed_categories.get("autonomous_followup_before_verdict", 0)
                        + executed_categories.get("autonomous_retest_after_verdict", 0))
    post_lc = executed_categories.get("post_last_check_retest", 0)
    auto_after = executed_categories.get("autonomous_retest_after_verdict", 0)
    auto_before = executed_categories.get("autonomous_followup_before_verdict", 0)
    samples_with_auto = sum(
        1 for s in samples if (s.get("autonomous_followup_before_verdict_calls") or 0)
        + (s.get("autonomous_retest_after_verdict_calls") or 0) > 0)
    samples_with_post_lc = sum(
        1 for s in samples if (s.get("post_last_check_retest_calls") or 0) > 0)
    return {
        "n": n,
        "first_verdict": {
            "samples_with_first_verdict": sum(
                1 for s in samples if s.get("first_verdict")),
            "global_status_counts": dict(first_global),
            "local_status_counts": dict(first_local),
            "status_pair_counts": dict(Counter(status_pair(s) for s in samples)),
            "global_measured_at_first_verdict": sum(
                1 for s in samples
                if s.get("first_global_status") == STATUS_MEASURED),
            "local_measured_at_first_verdict": sum(
                1 for s in samples
                if s.get("first_local_status") == STATUS_MEASURED),
            "first_global_measured_tools": dict(first_measured_global_tools),
            "first_local_measured_tools": dict(first_measured_local_tools),
            "first_local_before_local_measured": len(before_local),
            "first_definite_overall_before_global_measured": {
                "count": len(first_definite_overall),
                "samples": [{
                    "sample_id": s["sample_id"],
                    "first_overall": s.get("first_overall_label"),
                    "global_status": s.get("first_global_status"),
                    "measured_tools": s.get("first_global_measured_tools"),
                } for s in first_definite_overall],
            },
            "first_definite_local_before_local_measured": {
                "count": len(first_definite_local),
                "samples": [{
                    "sample_id": s["sample_id"],
                    "first_local": s.get("first_local_label"),
                    "local_status": s.get("first_local_status"),
                    "measured_tools": s.get("first_local_measured_tools"),
                } for s in first_definite_local],
            },
            "first_overall_label_counts": dict(Counter(
                s.get("first_overall_label") for s in samples)),
            "first_local_label_counts": dict(Counter(
                s.get("first_local_label") for s in samples)),
        },
        "final_close": {
            "global_status_counts": dict(final_global),
            "local_status_counts": dict(final_local),
            "status_pair_counts": dict(Counter(
                f"{s.get('final_global_status')}|{s.get('final_local_status')}"
                for s in samples)),
            "global_measured_tools": dict(Counter(
                ">".join(s.get("final_global_measured_tools") or []) or "none"
                for s in samples)),
            "local_measured_tools": dict(Counter(
                ">".join(s.get("final_local_measured_tools") or []) or "none"
                for s in samples)),
            "global_failed_tools": dict(Counter(
                ">".join(s.get("final_global_failed_tools") or []) or "none"
                for s in samples)),
            "local_failed_tools": dict(Counter(
                ">".join(s.get("final_local_failed_tools") or []) or "none"
                for s in samples)),
            "final_definite_overall_without_measured": {
                "count": len(final_definite_overall),
                "samples": [{
                    "sample_id": s["sample_id"],
                    "final_overall": s.get("final_verdict"),
                    "global_status": s.get("final_global_status"),
                    "measured_tools": s.get("final_global_measured_tools"),
                } for s in final_definite_overall],
            },
            "final_definite_local_without_measured": {
                "count": len(final_definite_local),
                "samples": [{
                    "sample_id": s["sample_id"],
                    "final_local": s.get("final_local"),
                    "local_status": s.get("final_local_status"),
                    "measured_tools": s.get("final_local_measured_tools"),
                } for s in final_definite_local],
            },
            "consistency": {
                "consistent_samples": sum(
                    1 for s in samples if s.get("state_consistent")),
                "inconsistent_samples": sum(
                    1 for s in samples if not s.get("state_consistent")),
                "order_consistent_samples": sum(
                    1 for s in samples if s.get("order_consistent")),
                "mismatches": [
                    {"sample_id": s["sample_id"],
                     "state_consistency": s.get("state_consistency")}
                    for s in samples if not s.get("state_consistent")],
            },
        },
        "retest": {
            "executed_categories": dict(executed_categories),
            "requested_categories": dict(requested_categories),
            "executed_total": sum(executed_categories.values()),
            "requested_total": sum(requested_categories.values()),
            "samples_with_post_last_check_retest": samples_with_post_lc,
            "samples_with_autonomous_retest_any": samples_with_auto,
            "autonomous_retest_calls_executed": autonomous_total,
            "autonomous_followup_before_verdict_calls": auto_before,
            "autonomous_retest_after_verdict_calls": auto_after,
            "post_last_check_retest_calls": post_lc,
            "autonomous_vs_last_check_retest_ratio_any": _pct(
                autonomous_total, autonomous_total + post_lc),
            "autonomous_after_verdict_vs_last_check_ratio": _pct(
                auto_after, auto_after + post_lc),
            "last_check_retest_share": _pct(post_lc, autonomous_total + post_lc),
            "skipped_duplicate_calls": sum(
                int(s.get("skipped_duplicate_calls") or 0) for s in samples),
            "skipped_notice_events": sum(
                int(s.get("skipped_notice_count") or 0) for s in samples),
        },
        "abstention": {
            "overall_kind_counts": dict(overall_kinds),
            "local_kind_counts": dict(local_kinds),
            "overall_primary_reason_counts": dict(overall_primary),
            "local_primary_reason_counts": dict(local_primary),
            "overall_reason_samples": reason_lists(
                "overall_primary_reason", "overall_abstention_kind"),
            "local_reason_samples": reason_lists(
                "local_primary_reason", "local_abstention_kind"),
            "overall_all_reason_counts": dict(Counter(
                code for s in samples for code in (s.get("overall_reasons") or []))),
            "local_all_reason_counts": dict(Counter(
                code for s in samples for code in (s.get("local_reasons") or []))),
            "model_active_overall": sum(
                1 for s in samples
                if s.get("overall_abstention_kind") == "model_active_abstention"),
            "model_active_local": sum(
                1 for s in samples
                if s.get("local_abstention_kind") == "model_active_abstention"),
            "system_failure_overall": sum(
                1 for s in samples
                if s.get("overall_abstention_kind") == "system_execution_failure"),
            "system_failure_local": sum(
                1 for s in samples
                if s.get("local_abstention_kind") == "system_execution_failure"),
        },
        "before_after_local_evidence": {
            "samples_first_verdict_before_local_measured": len(before_local),
            "samples_with_post_local_verdict": len(post_local_exists),
            "first_to_post_local_local_transitions": local_first_to_post,
            "first_to_post_local_overall_transitions": overall_first_to_post,
            "first_to_final_local_transitions": local_first_to_final,
            "first_to_final_overall_transitions": overall_first_to_final,
            "post_local_to_final_local_transitions": local_post_to_final,
            "post_local_to_final_overall_transitions": overall_post_to_final,
            "samples_changed_local_after_local_measurement": [
                s["sample_id"] for s in samples
                if s.get("changed_first_to_final_local")],
            "samples_changed_overall_after_local_measurement": [
                s["sample_id"] for s in samples
                if s.get("changed_first_to_final_overall")],
            "per_sample_first_post_final": [{
                "sample_id": s["sample_id"],
                "first_global_status": s.get("first_global_status"),
                "first_local_status": s.get("first_local_status"),
                "first_overall": s.get("first_overall_label"),
                "first_local": s.get("first_local_label"),
                "post_local_overall": s.get("post_local_overall_label"),
                "post_local_local": s.get("post_local_local_label"),
                "final_overall": s.get("final_verdict"),
                "final_local": s.get("final_local"),
            } for s in samples],
        },
    }


def _prompt_hashes(dataset: str) -> dict:
    if dataset == "14141":
        paths = [FULL60 / "batch1/prompt_deep.txt",
                 FULL60 / "batch2/prompt_deep.txt"]
    else:
        exp = RAW_14142 / G_RAW_REL
        paths = [exp / f"batch{b}/G_auto_deep/prompt_deep.txt"
                 for b in (1, 2, 3, 4)]
    out = []
    for p in paths:
        h = sha256_file(p)
        if h:
            out.append({"path": str(p), "sha256": h,
                        "sha16": h[:16],
                        "chars": len(p.read_text(encoding="utf-8"))})
    return {
        "prompt_files": out,
        "unique_sha16": sorted({x["sha16"] for x in out}),
        "all_known_baseline": bool(out) and all(
            x["sha16"] == "8270f418371e3fea" for x in out),
        "all_chars": sorted({x["chars"] for x in out}),
    }


def write_per_sample_csv(path: Path, samples: List[dict]) -> None:
    cols = [
        "dataset", "sample_id", "truth_overall", "truth_local",
        "final_verdict", "final_local", "verdict_status", "halting_reason",
        "budget_exhausted", "format_failure",
        "first_overall_label", "first_local_label",
        "first_global_status", "first_local_status",
        "first_global_measured_tools", "first_local_measured_tools",
        "first_global_available_tools", "first_local_available_tools",
        "first_definite_overall_before_measured",
        "first_definite_local_before_measured",
        "first_local_before_local_measured",
        "post_local_overall_label", "post_local_local_label",
        "changed_first_to_post_local_overall",
        "changed_first_to_post_local_local",
        "changed_first_to_final_overall", "changed_first_to_final_local",
        "changed_post_local_to_final_overall",
        "changed_post_local_to_final_local",
        "final_global_status", "final_local_status",
        "final_global_measured_tools", "final_local_measured_tools",
        "final_global_failed_tools", "final_local_failed_tools",
        "final_global_available_tools", "final_local_available_tools",
        "state_consistent", "order_consistent",
        "overall_abstention_kind", "overall_primary_reason", "overall_reasons",
        "local_abstention_kind", "local_primary_reason", "local_reasons",
        "calls_executed", "calls_requested", "first_calls",
        "post_last_check_retest_calls",
        "autonomous_followup_before_verdict_calls",
        "autonomous_retest_after_verdict_calls",
        "skipped_duplicate_calls",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for s in samples:
            row = {}
            for c in cols:
                v = s.get(c)
                if isinstance(v, (list, dict)):
                    v = json.dumps(v, ensure_ascii=False)
                row[c] = v
            w.writerow(row)


def write_report(path: Path, summary: dict, samples: dict) -> None:
    L: List[str] = []
    add = L.append
    add("# §14.145 独立调查状态实验：离线回放审计报告")
    add("")
    add(f"- 生成时间：{summary['generated_at']}")
    add("- 范围：§14.141 原 60 图正式深判 Base 轨迹 + §14.143 33 张诊断 G 轨迹；离线回放，不调用模型/专家。")
    add("- 数据与提示词未改：运行时提示词/策略/阈值/LAST CHECK/独立 synthesis 保持不变；状态与弃权原因为并行记录，不改变最终标签。")
    add("")
    add("## 1. 设计摘要")
    add("")
    add("- **维度与能力**：`global_investigation` 对应 `whole_image_origin`（默认 probe），`local_investigation` 对应 `local_manipulation`（默认 trufor/pim）；由能力登记表决定，不按专家类名硬编码。")
    add("- **状态**：`Unmeasured`（无有效测量且有适用工具可调用）/ `Measured`（至少一份有效测量）/ `Unavailable`（无有效测量且无适用工具可完成）。")
    add("- **转换规则**：任一有效测量→`Measured`（后续失败/低可靠/冲突不覆盖）；工具失败且仍有其他适用工具→保持 `Unmeasured`；所有适用工具失败或无适用工具→`Unavailable`；预算耗尽只单独记录，不改变状态；`can_retest = 仍有剩余适用工具 且 未预算耗尽`。")
    add("- **独立记录**：每个维度含 `status / measured_tools / measured_experts / measurements(evidence_id) / failed_tools / failed_experts / failures / available_tools / available_experts / served_tools / last_change / last_status_change / can_retest / evidence_quality / history`；质量字段与状态分开。")
    add("- **弃权原因**：保持最终 verdict 与 local_manipulation 标签不变；并行记录 `abstention_reasons`，区分模型主动弃权与系统执行失败；客观原因来自调查状态/终止/执行记录，语义原因来自模型最终 reasoning/report 文本线索审计，无法确定记 `other`。")
    add("")
    add("## 2. 回放数据与一致性")
    add("")
    for ds, label in (("14141", "§14.141 原 60 图"), ("14143", "§14.143 33 张诊断")):
        sec = summary["datasets"][ds]
        add(f"### {label}（n={sec['n']}）")
        add("")
        ph = sec["prompt_hashes"]
        add(f"- 提示词哈希核验：`{json.dumps(ph['unique_sha16'], ensure_ascii=False)}`，"
            f"chars `{ph['all_chars']}`，是否全部为基线 8270f418371e3fea：{ph['all_known_baseline']}")
        fc = sec["final_close"]["consistency"]
        add(f"- 调查状态与真实证据/执行记录一致性：一致 {fc['consistent_samples']}/{sec['n']}，"
            f"不一致 {fc['inconsistent_samples']}，executed_order 一致 {fc['order_consistent_samples']}/{sec['n']}。")
        if fc["inconsistent_samples"]:
            add(f"- 不一致明细：`{json.dumps(fc['mismatches'], ensure_ascii=False)}`")
        add("")
    add("## 3. 首次提交 verdict 时的调查状态")
    add("")
    for ds, label in (("14141", "§14.141 原 60 图"), ("14143", "§14.143 33 张诊断")):
        fv = summary["datasets"][ds]["first_verdict"]
        add(f"### {label}")
        add("")
        add(f"- 有首裁样本 {fv['samples_with_first_verdict']}/{summary['datasets'][ds]['n']}；"
            f"global `{fv['global_status_counts']}`；local `{fv['local_status_counts']}`；"
            f"状态对 `{fv['status_pair_counts']}`。")
        add(f"- 首裁时 global 已测量 {fv['global_measured_at_first_verdict']}，"
            f"首裁时 local 已测量 {fv['local_measured_at_first_verdict']}；"
            f"首裁前未做局部测量 {fv['first_local_before_local_measured']}。")
        add(f"- 首裁工具分布：global `{fv['first_global_measured_tools']}`；local `{fv['first_local_measured_tools']}`。")
        od = fv["first_definite_overall_before_global_measured"]
        ld = fv["first_definite_local_before_local_measured"]
        add(f"- **未测量就提交确定标签**：总体确定标签但 global 未 Measured：{od['count']} 张；"
            f"局部确定标签但 local 未 Measured：{ld['count']} 张。")
        if od["samples"]:
            add(f"  - 总体提前确定：`{json.dumps(od['samples'], ensure_ascii=False)}`")
        if ld["samples"]:
            add(f"  - 局部提前确定：`{json.dumps(ld['samples'], ensure_ascii=False)}`")
        add("")
    add("## 4. 最终结案时的调查状态")
    add("")
    for ds, label in (("14141", "§14.141 原 60 图"), ("14143", "§14.143 33 张诊断")):
        fc = summary["datasets"][ds]["final_close"]
        add(f"### {label}")
        add("")
        add(f"- global `{fc['global_status_counts']}`；local `{fc['local_status_counts']}`；"
            f"状态对 `{fc['status_pair_counts']}`。")
        add(f"- global 已测工具 `{fc['global_measured_tools']}`；local 已测工具 `{fc['local_measured_tools']}`。")
        add(f"- global 失败工具 `{fc['global_failed_tools']}`；local 失败工具 `{fc['local_failed_tools']}`。")
        fo = fc.get("final_definite_overall_without_measured") or {}
        fl = fc.get("final_definite_local_without_measured") or {}
        add(f"- **结案时未测量即确定标签**：总体确定标签但 global 未 Measured {fo.get('count', 0)} 张；"
            f"局部确定标签但 local 未 Measured {fl.get('count', 0)} 张。")
        if fo.get("samples"):
            add(f"  - 总体终裁未测确定：`{json.dumps(fo['samples'], ensure_ascii=False)}`")
        if fl.get("samples"):
            add(f"  - 局部终裁未测确定：`{json.dumps(fl['samples'], ensure_ascii=False)}`")
        add("")
    add("## 5. 主动补测与 LAST CHECK 后补测")
    add("")
    for ds, label in (("14141", "§14.141 原 60 图"), ("14143", "§14.143 33 张诊断")):
        rt = summary["datasets"][ds]["retest"]
        add(f"### {label}")
        add("")
        add(f"- 实际执行分类：`{rt['executed_categories']}`；请求分类（含重复跳过/未执行）：`{rt['requested_categories']}`。")
        add(f"- 执行总数 {rt['executed_total']}，请求总数 {rt['requested_total']}；"
            f"LAST CHECK 后补测 {rt['post_last_check_retest_calls']} 次（{rt['samples_with_post_last_check_retest']} 样本）；"
            f"自主补测合计 {rt['autonomous_retest_calls_executed']} 次"
            f"（首裁前自主追调 {rt['autonomous_followup_before_verdict_calls']}，"
            f"首裁后自主补测 {rt['autonomous_retest_after_verdict_calls']}），"
            f"其中含自主补测的样本 {rt['samples_with_autonomous_retest_any']}；重复跳过 {rt['skipped_duplicate_calls']}。")
        add(f"- **比例**：自主补测 / (自主补测 + LAST CHECK 后补测) = "
            f"{rt['autonomous_vs_last_check_retest_ratio_any']}；"
            f"LAST CHECK 后补测占比 = {rt['last_check_retest_share']}；"
            f"首裁后自主补测比例 = {rt['autonomous_after_verdict_vs_last_check_ratio']}。")
        add("")
    add("## 6. 最终弃权原因分布")
    add("")
    for ds, label in (("14141", "§14.141 原 60 图"), ("14143", "§14.143 33 张诊断")):
        ab = summary["datasets"][ds]["abstention"]
        add(f"### {label}")
        add("")
        add(f"- 总体维度：kind `{ab['overall_kind_counts']}`；primary reason `{ab['overall_primary_reason_counts']}`；"
            f"全部原因计数 `{ab['overall_all_reason_counts']}`。")
        add(f"- 局部维度：kind `{ab['local_kind_counts']}`；primary reason `{ab['local_primary_reason_counts']}`；"
            f"全部原因计数 `{ab['local_all_reason_counts']}`。")
        add(f"- 模型主动弃权：总体 {ab['model_active_overall']}、局部 {ab['model_active_local']}；"
            f"系统执行失败：总体 {ab['system_failure_overall']}、局部 {ab['system_failure_local']}。")
        add(f"- 总体按主因样本：`{json.dumps(ab['overall_reason_samples'], ensure_ascii=False)}`")
        add(f"- 局部按主因样本：`{json.dumps(ab['local_reason_samples'], ensure_ascii=False)}`")
        add("")
    add("## 7. 获得局部证据前后的裁决变化")
    add("")
    for ds, label in (("14141", "§14.141 原 60 图"), ("14143", "§14.143 33 张诊断")):
        ba = summary["datasets"][ds]["before_after_local_evidence"]
        add(f"### {label}")
        add("")
        add(f"- 首裁在局部测量前：{ba['samples_first_verdict_before_local_measured']}；"
            f"存在局部测量后首裁：{ba['samples_with_post_local_verdict']}。")
        add(f"- 首裁→局部测量后首裁：局部 `{ba['first_to_post_local_local_transitions']}`；"
            f"总体 `{ba['first_to_post_local_overall_transitions']}`。")
        add(f"- 首裁→终裁：局部 `{ba['first_to_final_local_transitions']}`；"
            f"总体 `{ba['first_to_final_overall_transitions']}`。")
        add(f"- 局部测量后首裁→终裁：局部 `{ba['post_local_to_final_local_transitions']}`；"
            f"总体 `{ba['post_local_to_final_overall_transitions']}`。")
        add(f"- 局部标签在首裁后变化样本（{len(ba['samples_changed_local_after_local_measurement'])}）："
            f"`{json.dumps(ba['samples_changed_local_after_local_measurement'], ensure_ascii=False)}`")
        add(f"- 总体标签在首裁后变化样本（{len(ba['samples_changed_overall_after_local_measurement'])}）："
            f"`{json.dumps(ba['samples_changed_overall_after_local_measurement'], ensure_ascii=False)}`")
        add("")
    add("## 8. 调查状态示例（真实回放）")
    add("")
    add("以下示例展示回放得到的调查状态结构及实际转换（不改变原裁决/提示词）。")
    add("")
    examples = summary.get("examples") or {}
    for name, ex in examples.items():
        add(f"### {name}：`{ex.get('sample_id')}`")
        add("")
        add(f"- 首裁状态：`{json.dumps(ex.get('first_state'), ensure_ascii=False)}`")
        add(f"- 终裁状态：`{json.dumps(ex.get('final_state'), ensure_ascii=False)}`")
        add(f"- 最终标签：总体 `{ex.get('final_verdict')}` / 局部 `{ex.get('final_local')}`；"
            f"弃权原因（总体/局部）：`{json.dumps(ex.get('abstention'), ensure_ascii=False)}`")
        add("")
    add("## 9. 下一阶段 §14.146 接口与建议")
    add("")
    add("- `state_machine/investigation_state.py` 已提供 `InvestigationTracker`（实时维护）、`snapshot()`、`dimension_snapshot()`、`status()`、`can_retest()`、`prompt_state_lines()`、`audit_trail()`、`reconcile()`、`replay()` 与 `extract_investigation_record_fields()`；§14.146 可直接读取 `global_investigation`/`local_investigation` 判断调查进度、生成状态提示与记录轨迹，而无需另建工具事实。")
    add("- 建议 §14.146 的新流程（仅计划，本轮未实施）：观察原图→模型自主选专家→接收到证据后由控制器更新调查状态（复用本模块→模型看到调查状态/未决问题摘要（`prompt_state_lines`/结构化状态）→模型判断是否充分，选择自主补测或提交正式 verdict；正式裁决前仍需依据当前有效证据与结果；verdict 后保持 LAST CHECK、冻结裁决、独立 synthesis 不变。")
    add("- 关键边界：调查状态只回答“是否获得相应测量”，不判断证据是否充分、不支持某标签或是否需补测；不能把 `Measured` 自动当作证据支持、也不能把 `Unmeasured` 自动当作最终 Uncertain；第 1 项（§14.144）提示词语义修改本轮未继承；建议 §14.146 先在代表样本验证状态提示不引入新的裁决偏置，再考虑与 §14.143/§14.144 结论结合做 60 图对照。")
    add("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def _example_from_sample(sample: dict, include_abstention=True) -> dict:
    fv = sample.get("first_verdict") or {}
    snap = sample.get("final_snapshot") or {}
    g = snap.get("global_investigation") or {}
    l = snap.get("local_investigation") or {}
    return {
        "sample_id": sample.get("sample_id"),
        "dataset": sample.get("dataset"),
        "first_state": {
            "global_status": fv.get("global_status"),
            "local_status": fv.get("local_status"),
            "global_measured_tools": fv.get("global_measured_tools"),
            "local_measured_tools": fv.get("local_measured_tools"),
            "global_available_tools": fv.get("global_available_tools"),
            "local_available_tools": fv.get("local_available_tools"),
        },
        "final_state": {
            "global_status": sample.get("final_global_status"),
            "local_status": sample.get("final_local_status"),
            "global_measured_tools": sample.get("final_global_measured_tools"),
            "local_measured_tools": sample.get("final_local_measured_tools"),
            "local_available_tools": sample.get("final_local_available_tools"),
            "local_last_change": l.get("last_change"),
            "global_last_change": g.get("last_change"),
        },
        "final_verdict": sample.get("final_verdict"),
        "final_local": sample.get("final_local"),
        "abstention": {
            "overall_kind": sample.get("overall_abstention_kind"),
            "overall_primary_reason": sample.get("overall_primary_reason"),
            "local_kind": sample.get("local_abstention_kind"),
            "local_primary_reason": sample.get("local_primary_reason"),
        } if include_abstention else None,
    }


def select_examples(samples_14141: List[dict], samples_14143: List[dict]) -> dict:
    out = {}
    if samples_14141:
        # Prefer a sample whose first verdict arrived before local measurement
        # and final local was measured; show real transition.
        cand = next((s for s in samples_14141
                     if s.get("first_local_status") != STATUS_MEASURED
                     and s.get("final_local_status") == STATUS_MEASURED), samples_14141[0])
        out["§14.141 原60图示例"] = _example_from_sample(cand)
    if samples_14143:
        cand = next((s for s in samples_14143
                     if s.get("first_global_status") == STATUS_MEASURED
                     and s.get("first_local_status") != STATUS_MEASURED),
                    samples_14143[0])
        out["§14.143 诊断轨迹示例"] = _example_from_sample(cand)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    registry = load_registry()
    truth = load_json(TRUTH_60)["samples"]
    truth_by = {s["sample_id"]: s for s in truth}
    truth_200_by = {}
    if TRUTH_200.exists():
        truth_200_by = {s["sample_id"]: s
                        for s in load_json(TRUTH_200)["samples"]}
    ref = load_json(REF_14143)
    sel_ids = [item["sample_id"] for item in ref["records_index"]]

    raw_14141 = load_14141_records()
    raw_14143 = load_14143_records(sel_ids)
    if len(raw_14141) != 60:
        raise SystemExit(f"expected 60 §14.141 records, got {len(raw_14141)}")
    if len(raw_14143) != len(sel_ids):
        raise SystemExit(f"expected {len(sel_ids)} §14.143 records, got {len(raw_14143)}")

    samples_14141 = []
    for rec, trace in raw_14141:
        rec_for = dict(rec)
        t = truth_by.get(rec.get("sample_id"))
        if t:
            rec_for.setdefault("label", t.get("label"))
            rec_for.setdefault("truth_local", t.get("local_manipulation"))
            rec_for.setdefault("local_manipulation_truth", t.get("local_manipulation"))
        samples_14141.append(replay_one(rec_for, trace, registry, dataset_label="14141"))
    samples_14143 = []
    for rec, trace in raw_14143:
        rec_for = dict(rec)
        t = truth_by.get(rec.get("sample_id")) or truth_200_by.get(
            rec.get("sample_id"))
        if t:
            rec_for.setdefault("label", t.get("label"))
            rec_for.setdefault("truth_local", t.get("local_manipulation"))
            rec_for.setdefault("local_manipulation_truth", t.get("local_manipulation"))
            rec_for.setdefault("dataset", t.get("dataset"))
        samples_14143.append(replay_one(rec_for, trace, registry, dataset_label="14143"))

    summary = {
        "schema": "investigation_state_14145_replay/1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "scope": {
            "14141": {"path": str(FULL60), "n": len(samples_14141)},
            "14143": {"raw_root": str(RAW_14142), "path": str(RAW_14142 / G_RAW_REL),
                      "reference": str(REF_14143), "n": len(samples_14143)},
            "note": "offline replay only; no model/expert inference; runtime prompts/decisions unchanged",
        },
        "datasets": {
            "14141": {
                "n": len(samples_14141),
                **aggregate(samples_14141),
                "prompt_hashes": _prompt_hashes("14141"),
            },
            "14143": {
                "n": len(samples_14143),
                **aggregate(samples_14143),
                "prompt_hashes": _prompt_hashes("14143"),
            },
        },
    }
    summary["examples"] = select_examples(samples_14141, samples_14143)

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    write_per_sample_csv(out / "per_sample_14141.csv", samples_14141)
    write_per_sample_csv(out / "per_sample_14143.csv", samples_14143)
    (out / "per_sample_14141.json").write_text(
        json.dumps(samples_14141, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_sample_14143.json").write_text(
        json.dumps(samples_14143, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    write_report(out / "report.md", summary, {"14141": samples_14141,
                                              "14143": samples_14143})
    print(json.dumps({
        "out": str(out),
        "14141_n": len(samples_14141),
        "14143_n": len(samples_14143),
        "14141_consistent": summary["datasets"]["14141"]["final_close"]["consistency"],
        "14143_consistent": summary["datasets"]["14143"]["final_close"]["consistency"],
        "14141_first_status_pair": summary["datasets"]["14141"]["first_verdict"]["status_pair_counts"],
        "14143_first_status_pair": summary["datasets"]["14143"]["first_verdict"]["status_pair_counts"],
        "14141_abstention": summary["datasets"]["14141"]["abstention"],
        "14143_abstention": summary["datasets"]["14143"]["abstention"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
