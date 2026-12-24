#!/usr/bin/env python3
"""§14.188 offline historical replay of unified investigation state.

Reads existing traces read-only, replays them through the same
InvestigationTracker transition APIs used at runtime, and compares old
controller/audit state with the new unified snapshot.  No MLLM, expert, GPU or
SFT work is performed; historical traces are never modified.

Priority sets:
  1. §14.186 A0/A1 complete60
  2. §14.166 historical 200-image deep (A_200)
  3. §14.171–§14.173 cross-domain 80 Agent results (deep 80 + fast 80)
  4. fast history + historical budget/duplicate special cases
Focus:
  63067 edited (A0/A1, and A2 from its preserved branch) and 9e373e39
  historical "measured yet claims unmeasured" (A2 stale + supplement).
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as _dt
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experts.capabilities import load_registry  # noqa: E402
from state_machine.controller import ForensicStateMachine  # noqa: E402
from state_machine.investigation_audit import audit_from_trace  # noqa: E402
from state_machine.investigation_state import (  # noqa: E402
    STATUS_MEASURED,
    derive_tool_views,
)

DEFAULT_OUT = ROOT / "sft_data/unified_investigation_state_14188_20261223"
REGISTRY = load_registry()

STALE_LOCAL_RE = re.compile(
    r"(?:无任何局部编辑测量|尚未取得局部编辑测量|尚未获得局部编辑测量|"
    r"局部编辑未被测量|尚未测量局部工具|局部编辑未测量|"
    r"未检测到局部编辑.{0,20}(?:局部状态为不确定|无法判断)|"
    r"当前无任何.{0,8}局部.{0,8}测量)", re.I)
STALE_OVERALL_RE = re.compile(
    r"(?:整体真实性(?:目标)?[：:]\s*未测量|当前无任何工具测量整体真实性|"
    r"PROBE\s*未被调用)", re.I)

FOCUS_PATHS = {
    "63067_A0": (
        "sft_data/original_image_context_14185_20261223/A0_remaining44/batch2/"
        "traces/forensic_sft_session_20261223_213847_63067_0.json", None),
    "63067_A1": (
        "sft_data/original_image_context_14185_20261223/A1_remaining44/batch2/"
        "traces/forensic_sft_session_20261223_221126_63067_0.json", None),
    "9e37_A0": (
        "sft_data/original_image_context_14185_20261223/A0_remaining44/batch2/"
        "traces/forensic_sft_session_20261223_213435_9e373e39-cf9e-465b-bdca-fa1040c3e7f4.json",
        None),
    "9e37_A1": (
        "sft_data/original_image_context_14185_20261223/A1_remaining44/batch2/"
        "traces/forensic_sft_session_20261223_220655_9e373e39-cf9e-465b-bdca-fa1040c3e7f4.json",
        None),
    "63067_A2": (
        "sft_data/deep_state_visual_order_14181_20261223/A2_remaining44/traces/"
        "forensic_sft_session_20261223_181933_63067_0.json",
        "origin/codex/deep-state-visual-order"),
    "9e37_A2_stale": (
        "sft_data/deep_state_visual_order_14181_20261223/A2_remaining44/traces/"
        "forensic_sft_session_20261223_181359_9e373e39-cf9e-465b-bdca-fa1040c3e7f4.json",
        "origin/codex/deep-state-visual-order"),
    "9e37_supplement_20261219": (
        "sft_data/investigation_audit_14170_20261222/supplement_14155/traces/"
        "forensic_sft_session_20261219_210330_9e373e39-cf9e-465b-bdca-fa1040c3e7f4.json",
        None),
}

SETS = [
    ("A0_186_full60", "deep", "priority1", [
        "sft_data/original_image_context_14185_20261223/A0_16/traces/*.json",
        "sft_data/original_image_context_14185_20261223/A0_remaining44/batch*/traces/*.json",
    ]),
    ("A1_186_full60", "deep", "priority1", [
        "sft_data/original_image_context_14185_20261223/A1_16/traces/*.json",
        "sft_data/original_image_context_14185_20261223/A1_remaining44/batch*/traces/*.json",
    ]),
    ("A166_200_deep", "deep", "priority2", [
        "sft_data/inference_acceleration_14166_20261221/A/batch*/traces/*.json",
    ]),
    ("cross_domain80_deep", "deep", "priority3", [
        "sft_data/pilot50_cross_domain_14171_20261222/E_deep/batch*/traces/*.json",
        "sft_data/eval30_standardized_14173_20261222/E_deep/batch*/traces/*.json",
    ]),
    ("cross_domain80_fast", "fast", "priority3", [
        "sft_data/pilot50_cross_domain_14171_20261222/D_fast/batch*/traces/*.json",
        "sft_data/eval30_standardized_14173_20261222/D_fast/batch*/traces/*.json",
    ]),
    ("fast_history_14133", "fast", "priority4", [
        "sft_data/fast_anonymous_14133_20261214/batch*/traces/*.json",
    ]),
]

SPECIAL_SCAN_PATTERNS = [
    "sft_data/base200_20261130_autonomous/traces/*.json",
    "sft_data/base200_20261130_fixed_dual/traces/*.json",
    "sft_data/deep_base_14127_20261212/batch*/traces/*.json",
    "sft_data/deep_base_14129_20261213/E60/batch*/traces/*.json",
    "sft_data/deep_base_14130_20261214/F60/batch*/traces/*.json",
    "sft_data/final_validation_budget_14169_20261222/stage3_60/D0/batch*/traces/*.json",
    "sft_data/final_validation_budget_14169_20261222/stage3_60/D1/batch*/traces/*.json",
    "sft_data/investigation_audit_14170_20261222/supplement_14155/traces/*.json",
]


def _load_trace(path: str, git_ref: str | None = None) -> dict:
    if git_ref:
        out = subprocess.check_output(
            ["git", "show", f"{git_ref}:{path}"], cwd=str(ROOT))
        return json.loads(out.decode("utf-8"))
    with open(ROOT / path, encoding="utf-8") as handle:
        return json.load(handle)


def _served_from_metadata(meta: dict) -> tuple[list[str], dict[str, str]]:
    """Return (served source names, source -> call_id)."""
    source_to_call: dict[str, str] = {}
    for call_id, record in (meta.get("tool_bindings") or {}).items():
        if isinstance(record, dict) and record.get("expert"):
            source_to_call[str(record["expert"])] = str(call_id)
    for call_id, record in (meta.get("tool_bindings") or {}).items():
        if not isinstance(record, dict):
            continue
        source = record.get("expert")
        if source:
            source_to_call.setdefault(str(source), str(call_id))
    served = []
    for source in meta.get("available_experts") or []:
        source = str(source)
        if source in source_to_call:
            served.append(source)
    if not served:
        for source in source_to_call:
            served.append(source)
    for source in served:
        if source not in source_to_call:
            binding = REGISTRY.binding_for_source(source)
            source_to_call[source] = binding.call_id if binding else source
    return served, source_to_call


def _call_id_for_source(source: str, source_to_call: dict[str, str]) -> str:
    if source in source_to_call:
        return source_to_call[source]
    binding = REGISTRY.binding_for_source(source)
    return binding.call_id if binding else source


def _normalize_tool_token(text: str, source_to_call: dict[str, str]) -> str:
    value = str(text or "").strip().strip("`").strip()
    binding = REGISTRY.binding(value)
    if binding is not None:
        return binding.call_id
    if value in source_to_call:
        return source_to_call[value]
    return value


def _sequential_tokens(evidence_chain: list[dict]) -> tuple[dict, set]:
    measured: dict[str, str] = {}
    failed: set[str] = set()
    for token in evidence_chain or []:
        if not isinstance(token, dict):
            continue
        source = token.get("source")
        if not source:
            continue
        if token.get("status", "measured") == "failed":
            failed.add(str(source))
        else:
            eid = token.get("evidence_id")
            if eid:
                measured[str(source)] = str(eid)
            failed.discard(str(source))
    return measured, failed


def _analyze_notes(trace: dict, meta: dict, audit: dict) -> dict:
    served, source_to_call = _served_from_metadata(meta)
    local_sources = {
        source for source in served
        if REGISTRY.binding_for_source(source) is not None
        and REGISTRY.binding_for_source(source).capability == "local_manipulation"}
    tokens_by_id = {
        str(t.get("evidence_id")): t
        for t in trace.get("evidence_chain") or []
        if isinstance(t, dict) and t.get("evidence_id")}
    measured: dict[str, str] = {}
    failed: set[str] = set()
    old_notes = 0
    contradiction_notes = 0
    remaining_mismatch = 0
    old_note_texts: list[str] = []
    for msg in trace.get("conversations") or []:
        if not isinstance(msg, dict) or msg.get("from") != "user":
            continue
        text = str(msg.get("value") or "")
        stripped = text.lstrip()
        if stripped.startswith("{") and '"evidence_id"' in stripped:
            try:
                obj = json.loads(stripped)
            except Exception:  # noqa: BLE001
                obj = {}
            eid = str(obj.get("evidence_id") or "")
            token = tokens_by_id.get(eid)
            if token is not None:
                source = str(token.get("source") or "")
                if source:
                    if token.get("status", "measured") == "failed":
                        failed.add(source)
                    else:
                        measured[source] = eid
                        failed.discard(source)
            continue
        if "本会话状态" not in text:
            continue
        old_notes += 1
        old_note_texts.append(text)
        local_measured_now = any(
            source in measured for source in local_sources)
        if "已有一份局部证据" in text and not local_measured_now:
            contradiction_notes += 1
        match = re.search(r"尚可调用（尚未尝试）：([^。\n]*)", text)
        if match:
            raw = match.group(1).strip()
            claimed = set()
            if raw and raw not in ("（无）", "(无)", "无"):
                for part in re.split(r"[、,，\s]+", raw):
                    if part:
                        claimed.add(_normalize_tool_token(part, source_to_call))
            actual = {
                _call_id_for_source(source, source_to_call)
                for source in served
                if source not in measured and source not in failed}
            if claimed != actual:
                remaining_mismatch += 1
    return {
        "old_state_notes": old_notes,
        "old_state_note_contradictions": contradiction_notes,
        "old_state_note_remaining_mismatch": remaining_mismatch,
        "old_state_note_last_excerpt": (
            old_note_texts[-1][:1800] if old_note_texts else ""),
    }


def _analysis_for_trace(trace: dict, set_name: str, path: str,
                        git_ref: str | None = None) -> dict:
    meta = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    request_mode = meta.get("request_mode") or fv.get("request_mode")
    if not request_mode:
        first_user = ""
        for msg in trace.get("conversations") or []:
            if isinstance(msg, dict) and msg.get("from") == "user":
                first_user = str(msg.get("value") or "")
                break
        request_mode = ("fast" if "快速判断" in first_user else
                        "deep" if first_user else None)
    chain = trace.get("evidence_chain") or []
    audit = audit_from_trace(trace)
    state = audit["investigation_state"]
    views = derive_tool_views(state)
    history = state.get("history") or []
    event_counts = collections.Counter(
        str(e.get("event")) for e in history if isinstance(e, dict))
    duplicate_events = event_counts.get("duplicate_call_skipped", 0)
    request_events = event_counts.get("request_not_executed", 0)
    old_tracker_history_count = len(history) - duplicate_events - request_events
    request_reasons = collections.Counter(
        str(e.get("reason")) for e in history
        if isinstance(e, dict) and e.get("event") == "request_not_executed")
    old_measured, old_failed = _sequential_tokens(chain)
    token_measured = {}
    token_failed = set()
    for token in chain:
        if not isinstance(token, dict) or not token.get("source"):
            continue
        src = str(token["source"])
        if token.get("status", "measured") == "failed":
            token_failed.add(src)
        elif token.get("evidence_id"):
            token_measured[src] = str(token["evidence_id"])
            token_failed.discard(src)
    state_measurements = []
    for dim_key in ("global_investigation", "local_investigation"):
        for measurement in (state.get(dim_key) or {}).get("measurements") or []:
            if isinstance(measurement, dict):
                state_measurements.append(measurement)
    state_eids = {str(m.get("evidence_id")) for m in state_measurements}
    token_eids = {
        str(t.get("evidence_id")) for t in chain
        if isinstance(t, dict) and t.get("status", "measured") != "failed"
        and t.get("evidence_id")}
    old_stored_state = meta.get("investigation_state")
    old_stored_views = None
    old_stored_statuses = None
    if isinstance(old_stored_state, dict):
        old_stored_views = derive_tool_views(old_stored_state)
        old_stored_statuses = {
            "global": (old_stored_state.get("global_investigation") or {}).get("status"),
            "local": (old_stored_state.get("local_investigation") or {}).get("status"),
        }
    statuses = {
        "global": (state.get("global_investigation") or {}).get("status"),
        "local": (state.get("local_investigation") or {}).get("status"),
    }
    note_info = _analyze_notes(trace, meta, audit)
    tool_status = fv.get("tool_status") if isinstance(fv.get("tool_status"), dict) else None
    tool_status_present = tool_status is not None
    tool_status_matches_state = None
    tool_status_mismatch_detail = None
    if tool_status_present:
        ts_measured = {
            str(item.get("source")): item.get("evidence_id")
            for item in tool_status.get("measured") or []
            if isinstance(item, dict) and item.get("source")}
        ts_failed = {
            str(item.get("source"))
            for item in tool_status.get("failed") or []
            if isinstance(item, dict) and item.get("source")}
        tool_status_matches_state = (
            ts_measured == views["measured_sources"]
            and ts_failed == set(views["failed_sources"]))
        if not tool_status_matches_state:
            tool_status_mismatch_detail = {
                "tool_status_measured": ts_measured,
                "state_measured": views["measured_sources"],
                "tool_status_failed": sorted(ts_failed),
                "state_failed": sorted(views["failed_sources"]),
            }
    ar = audit.get("abstention_reasons") or {}
    ar_summary = ar.get("summary") or {}
    old_ar = meta.get("abstention_reasons")
    old_ar_summary = old_ar.get("summary") if isinstance(old_ar, dict) else None
    stale_local_claim_text = bool(STALE_LOCAL_RE.search(
        str(fv.get("report") or "") + "\n" + str(
            (fv.get("verdict_validation") or {}).get("final_output") or "")))
    stale_all_text = bool(STALE_OVERALL_RE.search(
        str(fv.get("report") or "") + "\n" + str(
            (fv.get("verdict_validation") or {}).get("final_output") or "")))
    # Extract reasoning from the final conversation gpt turn if present
    final_gpt = ""
    for msg in reversed(trace.get("conversations") or []):
        if isinstance(msg, dict) and msg.get("from") == "gpt":
            final_gpt = str(msg.get("value") or "")
            break
    stale_local_claim_reasoning = bool(STALE_LOCAL_RE.search(final_gpt))
    stale_local_text = bool(
        stale_local_claim_text and statuses["local"] == STATUS_MEASURED)
    stale_local_reasoning = bool(
        stale_local_claim_reasoning and statuses["local"] == STATUS_MEASURED)
    stale_overall_reasoning = bool(
        STALE_OVERALL_RE.search(final_gpt)
        and statuses["global"] == STATUS_MEASURED)
    return {
        "set": set_name,
        "trace_path": path,
        "git_ref": git_ref,
        "sample_id": os.path.basename(str(trace.get("image_path") or "")),
        "request_mode": request_mode,
        "verdict": fv.get("verdict"),
        "local_manipulation": fv.get("local_manipulation"),
        "verdict_status": fv.get("verdict_status"),
        "halting_reason": meta.get("halting_reason") or fv.get("policy_reason"),
        "old_measured_sources": old_measured,
        "old_failed_sources": sorted(old_failed),
        "new_measured_sources": views["measured_sources"],
        "new_failed_sources": sorted(views["failed_sources"]),
        "old_new_measured_equal": old_measured == views["measured_sources"],
        "old_new_failed_equal": old_failed == set(views["failed_sources"]),
        "attribution_equal": old_measured == views["measured_sources"],
        "evidence_chain_measured_equal": token_measured == views["measured_sources"],
        "evidence_preservation_ok": (
            token_eids <= state_eids if token_eids else True),
        "multi_expert": len(views["measured_sources"]) >= 2,
        "multi_expert_preserved": (
            len(views["measured_sources"]) >= 2
            and token_measured == views["measured_sources"]),
        "new_global_status": statuses["global"],
        "new_local_status": statuses["local"],
        "old_stored_statuses": old_stored_statuses,
        "old_stored_measured_equal": (
            old_stored_views.get("measured_sources") == views["measured_sources"]
            if old_stored_views is not None else None),
        "old_stored_failed_equal": (
            set(old_stored_views.get("failed_sources") or [])
            == set(views["failed_sources"])
            if old_stored_views is not None else None),
        "history_events_total": len(history),
        "old_tracker_history_events": old_tracker_history_count,
        "tracker_events_added": duplicate_events + request_events,
        "event_counts": dict(event_counts),
        "tracker_duplicate_events": duplicate_events,
        "tracker_request_not_executed_events": request_events,
        "tracker_request_reasons": dict(request_reasons),
        "raw_skipped_duplicates": int(meta.get("skipped_duplicate_calls") or 0),
        "audit_duplicate_events": int(
            (state.get("timeline_summary") or {}).get(
                "duplicate_calls_skipped") or 0),
        "raw_unavailable_tool_calls": list(meta.get("unavailable_tool_calls") or []),
        "raw_failed_tool_calls": list(meta.get("failed_tool_calls") or []),
        "budget_exhausted": bool((state.get("budget") or {}).get("exhausted")),
        "termination_reason": (state.get("termination") or {}).get("reason"),
        "termination_closure_kind": (
            state.get("termination") or {}).get("closure_kind"),
        "tool_status_present": tool_status_present,
        "tool_status_matches_state": tool_status_matches_state,
        "tool_status_mismatch_detail": tool_status_mismatch_detail,
        "old_state_notes": note_info["old_state_notes"],
        "old_state_note_contradictions": note_info[
            "old_state_note_contradictions"],
        "old_state_note_remaining_mismatch": note_info[
            "old_state_note_remaining_mismatch"],
        "old_state_note_last_excerpt": note_info[
            "old_state_note_last_excerpt"],
        "overall_uncertain": fv.get("verdict") == "Uncertain",
        "local_uncertain": fv.get("local_manipulation") == "Uncertain",
        "overall_primary_reason": ar_summary.get("overall_primary_reason"),
        "local_primary_reason": ar_summary.get("local_primary_reason"),
        "overall_upper_category": ar_summary.get("overall_upper_category"),
        "local_upper_category": ar_summary.get("local_upper_category"),
        "overall_cause_kind": ar_summary.get("overall_cause_kind"),
        "local_cause_kind": ar_summary.get("local_cause_kind"),
        "overall_cause_group": ar_summary.get("overall_cause_group"),
        "local_cause_group": ar_summary.get("local_cause_group"),
        "overall_cause_groups": ar_summary.get("overall_cause_groups"),
        "local_cause_groups": ar_summary.get("local_cause_groups"),
        "old_stored_abstention_present": old_ar_summary is not None,
        "old_new_overall_primary_equal": (
            old_ar_summary.get("overall_primary_reason")
            == ar_summary.get("overall_primary_reason")
            if old_ar_summary is not None else None),
        "old_new_local_primary_equal": (
            old_ar_summary.get("local_primary_reason")
            == ar_summary.get("local_primary_reason")
            if old_ar_summary is not None else None),
        "stale_local_text": stale_local_text,
        "stale_overall_text": stale_all_text,
        "stale_local_reasoning": stale_local_reasoning,
        "stale_overall_reasoning": stale_overall_reasoning,
        "new_state_note_final": "",
        "_trace": trace,
        "_audit": audit,
        "_state": state,
    }


def _new_state_note_final(row: dict) -> str:
    trace = row["_trace"]
    meta = trace.get("metadata") or {}
    state = row["_state"]
    served, source_to_call = _served_from_metadata(meta)
    tool_names = {source: call for source, call in source_to_call.items()}
    measured = derive_tool_views(state)["measured_sources"]
    return ForensicStateMachine._state_note(
        trace.get("evidence_chain") or [],
        served,
        measured,
        tool_names=tool_names,
        registry=REGISTRY,
        request_mode=row.get("request_mode") or "deep",
        tracker_snapshot=state,
    )


def _aggregate(rows: list[dict]) -> dict:
    total = len(rows)
    def count(pred):
        return sum(1 for r in rows if pred(r))

    duplicate_mismatch = [
        r for r in rows
        if r["raw_skipped_duplicates"] != r["tracker_duplicate_events"]]
    tool_present = [r for r in rows if r["tool_status_present"]]
    old_stored = [r for r in rows if r["old_stored_measured_equal"] is not None]
    old_ar_rows = [r for r in rows if r["old_stored_abstention_present"]]
    return {
        "n": total,
        "mode_counts": dict(collections.Counter(
            str(r.get("request_mode")) for r in rows)),
        "verdict_counts": dict(collections.Counter(
            str(r.get("verdict")) for r in rows)),
        "local_counts": dict(collections.Counter(
            str(r.get("local_manipulation")) for r in rows)),
        "new_global_status_counts": dict(collections.Counter(
            str(r.get("new_global_status")) for r in rows)),
        "new_local_status_counts": dict(collections.Counter(
            str(r.get("new_local_status")) for r in rows)),
        "old_new_measured_equal_n": count(lambda r: r["old_new_measured_equal"]),
        "old_new_measured_diff_n": count(lambda r: not r["old_new_measured_equal"]),
        "old_new_failed_equal_n": count(lambda r: r["old_new_failed_equal"]),
        "old_new_failed_diff_n": count(lambda r: not r["old_new_failed_equal"]),
        "attribution_equal_n": count(lambda r: r["attribution_equal"]),
        "attribution_diff_n": count(lambda r: not r["attribution_equal"]),
        "evidence_chain_measured_equal_n": count(
            lambda r: r["evidence_chain_measured_equal"]),
        "evidence_preservation_ok_n": count(
            lambda r: r["evidence_preservation_ok"]),
        "multi_expert_sessions_n": count(lambda r: r["multi_expert"]),
        "multi_expert_preserved_n": count(
            lambda r: r["multi_expert_preserved"]),
        "old_tracker_history_events": sum(
            r["old_tracker_history_events"] for r in rows),
        "new_tracker_history_events": sum(
            r["history_events_total"] for r in rows),
        "tracker_events_added": sum(r["tracker_events_added"] for r in rows),
        "tracker_duplicate_events": sum(
            r["tracker_duplicate_events"] for r in rows),
        "tracker_request_not_executed_events": sum(
            r["tracker_request_not_executed_events"] for r in rows),
        "raw_skipped_duplicates": sum(
            r["raw_skipped_duplicates"] for r in rows),
        "duplicate_count_mismatch_n": len(duplicate_mismatch),
        "duplicate_count_mismatch_examples": [
            {"trace_path": r["trace_path"],
             "raw": r["raw_skipped_duplicates"],
             "tracker": r["tracker_duplicate_events"]}
            for r in duplicate_mismatch[:10]],
        "unavailable_request_sessions_n": count(
            lambda r: bool(r.get("raw_unavailable_tool_calls"))),
        "budget_exhausted_n": count(lambda r: r["budget_exhausted"]),
        "old_state_notes_total": sum(
            r["old_state_notes"] for r in rows),
        "old_state_note_contradiction_notes": sum(
            r["old_state_note_contradictions"] for r in rows),
        "old_state_note_contradiction_sessions_n": count(
            lambda r: r["old_state_note_contradictions"] > 0),
        "old_state_note_remaining_mismatch_notes": sum(
            r["old_state_note_remaining_mismatch"] for r in rows),
        "tool_status_present_n": len(tool_present),
        "tool_status_state_mismatch_n": sum(
            1 for r in tool_present if not r["tool_status_matches_state"]),
        "old_stored_state_present_n": len(old_stored),
        "old_stored_measured_equal_n": sum(
            1 for r in old_stored if r["old_stored_measured_equal"]),
        "old_stored_failed_equal_n": sum(
            1 for r in old_stored if r["old_stored_failed_equal"]),
        "old_stored_abstention_present_n": len(old_ar_rows),
        "old_new_overall_primary_diff_n": sum(
            1 for r in old_ar_rows if not r["old_new_overall_primary_equal"]),
        "old_new_local_primary_diff_n": sum(
            1 for r in old_ar_rows if not r["old_new_local_primary_equal"]),
        "overall_uncertain_n": count(lambda r: r["overall_uncertain"]),
        "local_uncertain_n": count(lambda r: r["local_uncertain"]),
        "stale_local_text_n": count(lambda r: r["stale_local_text"]),
        "stale_local_reasoning_n": count(lambda r: r["stale_local_reasoning"]),
    }


def _uncertain_distribution(rows: list[dict]) -> dict:
    overall_primary = collections.Counter()
    local_primary = collections.Counter()
    overall_cause_kind = collections.Counter()
    local_cause_kind = collections.Counter()
    overall_cause_group = collections.Counter()
    local_cause_group = collections.Counter()
    overall_upper = collections.Counter()
    local_upper = collections.Counter()
    n_overall = 0
    n_local = 0
    for row in rows:
        if row["overall_uncertain"]:
            n_overall += 1
            overall_primary[str(row.get("overall_primary_reason"))] += 1
            overall_cause_kind[str(row.get("overall_cause_kind"))] += 1
            overall_cause_group[str(row.get("overall_cause_group"))] += 1
            overall_upper[str(row.get("overall_upper_category"))] += 1
        if row["local_uncertain"]:
            n_local += 1
            local_primary[str(row.get("local_primary_reason"))] += 1
            local_cause_kind[str(row.get("local_cause_kind"))] += 1
            local_cause_group[str(row.get("local_cause_group"))] += 1
            local_upper[str(row.get("local_upper_category"))] += 1
    return {
        "overall_uncertain_n": n_overall,
        "overall_primary_reason": dict(overall_primary),
        "overall_cause_kind": dict(overall_cause_kind),
        "overall_cause_group": dict(overall_cause_group),
        "overall_upper_category": dict(overall_upper),
        "local_uncertain_n": n_local,
        "local_primary_reason": dict(local_primary),
        "local_cause_kind": dict(local_cause_kind),
        "local_cause_group": dict(local_cause_group),
        "local_upper_category": dict(local_upper),
    }


def _discover_special_paths() -> tuple[list[str], list[str]]:
    budget, duplicate = [], []
    files = sorted(set(sum(
        [glob.glob(str(ROOT / pat)) for pat in SPECIAL_SCAN_PATTERNS], [])))
    for path in files:
        try:
            with open(path, encoding="utf-8") as handle:
                trace = json.load(handle)
        except Exception:  # noqa: BLE001
            continue
        meta = trace.get("metadata") or {}
        if meta.get("halting_reason") == "budget_exhausted":
            budget.append(str(Path(path).relative_to(ROOT)))
        if int(meta.get("skipped_duplicate_calls") or 0) > 0:
            duplicate.append(str(Path(path).relative_to(ROOT)))
    return budget, duplicate


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    set_stats: dict[str, dict] = {}
    set_meta: dict[str, dict] = {}

    def run_set(name: str, mode: str, priority: str, paths: list[str],
                git_ref: str | None = None):
        local_rows = []
        errors = []
        for path in paths:
            try:
                trace = _load_trace(path, git_ref)
                row = _analysis_for_trace(trace, name, path, git_ref)
                row["new_state_note_final"] = _new_state_note_final(row)
                local_rows.append(row)
            except Exception as exc:  # noqa: BLE001
                errors.append({"trace_path": path, "error": f"{type(exc).__name__}: {exc}"})
        rows.extend(local_rows)
        set_meta[name] = {
            "mode": mode, "priority": priority,
            "available_traces": len(local_rows),
            "requested_traces": len(paths),
            "errors": errors,
        }
        set_stats[name] = {
            **set_meta[name],
            **_aggregate(local_rows),
        }
        return local_rows

    for name, mode, priority, patterns in SETS:
        paths = sorted(set(sum(
            [glob.glob(str(ROOT / pat)) for pat in patterns], [])))
        paths = [str(Path(path).relative_to(ROOT)) for path in paths]
        local_rows = run_set(name, mode, priority, paths)
        print(f"{name}: {len(local_rows)} traces", flush=True)

    budget_paths, duplicate_paths = _discover_special_paths()
    run_set("special_budget_history", "mixed", "priority4", budget_paths)
    run_set("special_duplicate_history", "mixed", "priority4", duplicate_paths)
    print(f"special budget: {len(budget_paths)}, duplicate: {len(duplicate_paths)}",
          flush=True)

    focus_rows = {}
    for name, (path, git_ref) in FOCUS_PATHS.items():
        local = run_set(f"focus_{name}", "mixed", "focus", [path], git_ref)
        if local:
            row = local[0]
            row["new_state_note_final"] = _new_state_note_final(row)
            focus_rows[name] = row
    print(f"focus: {len(focus_rows)} traces", flush=True)

    overall_rows = [r for r in rows if not r["set"].startswith("focus_")]
    # Deduplicate sessions that appear in both special_budget_history and
    # special_duplicate_history so overall counts are unique sessions.
    seen_overall = set()
    unique_overall_rows = []
    for row in overall_rows:
        key = (row["trace_path"], row.get("git_ref"))
        if key in seen_overall:
            continue
        seen_overall.add(key)
        unique_overall_rows.append(row)
    overall_rows = unique_overall_rows
    overall = _aggregate(overall_rows)
    overall["unique_sessions_n"] = len(overall_rows)
    overall["special_overlap_sessions_deduplicated"] = (
        sum(1 for r in rows if not r["set"].startswith("focus_"))
        - len(overall_rows))
    overall["mode_counts_all_weighted"] = dict(collections.Counter(
        str(r.get("request_mode")) for r in rows
        if not r["set"].startswith("focus_")))
    uncertain = _uncertain_distribution(overall_rows)
    by_set_uncertain = {
        name: _uncertain_distribution([r for r in rows if r["set"] == name])
        for name in set_stats if not name.startswith("focus_")
    }

    # Write per-session JSONL (compact, no full trace/audit payloads).
    serializable_rows = []
    for row in rows:
        clean = {k: v for k, v in row.items()
                 if not k.startswith("_")}
        serializable_rows.append(clean)
    with open(out_dir / "per_session.jsonl", "w", encoding="utf-8") as handle:
        for clean in serializable_rows:
            handle.write(json.dumps(clean, ensure_ascii=False) + "\n")

    csv_fields = [
        "set", "trace_path", "request_mode", "verdict", "local_manipulation",
        "new_global_status", "new_local_status", "old_new_measured_equal",
        "old_new_failed_equal", "attribution_equal", "evidence_preservation_ok",
        "multi_expert", "multi_expert_preserved", "old_tracker_history_events",
        "history_events_total", "tracker_events_added",
        "tracker_duplicate_events", "raw_skipped_duplicates",
        "tracker_request_not_executed_events", "budget_exhausted",
        "tool_status_present", "tool_status_matches_state",
        "old_state_notes", "old_state_note_contradictions",
        "old_state_note_remaining_mismatch",
        "overall_uncertain", "local_uncertain",
        "overall_primary_reason", "local_primary_reason",
        "overall_cause_kind", "local_cause_kind",
        "overall_cause_group", "local_cause_group",
        "stale_local_reasoning", "stale_local_text",
    ]
    with open(out_dir / "per_session.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_fields, extrasaction="ignore")
        writer.writeheader()
        for clean in serializable_rows:
            writer.writerow(clean)

    set_rows = []
    for name, stats in set_stats.items():
        set_rows.append({
            "set": name,
            "mode": stats.get("mode"),
            "priority": stats.get("priority"),
            "available_traces": stats.get("available_traces"),
            "errors": len(stats.get("errors") or []),
            "old_new_measured_diff_n": stats.get("old_new_measured_diff_n"),
            "old_new_failed_diff_n": stats.get("old_new_failed_diff_n"),
            "attribution_diff_n": stats.get("attribution_diff_n"),
            "evidence_preservation_ok_n": stats.get("evidence_preservation_ok_n"),
            "multi_expert_sessions_n": stats.get("multi_expert_sessions_n"),
            "multi_expert_preserved_n": stats.get("multi_expert_preserved_n"),
            "tracker_events_added": stats.get("tracker_events_added"),
            "tracker_duplicate_events": stats.get("tracker_duplicate_events"),
            "tracker_request_not_executed_events": stats.get(
                "tracker_request_not_executed_events"),
            "duplicate_count_mismatch_n": stats.get("duplicate_count_mismatch_n"),
            "old_state_note_contradiction_notes": stats.get(
                "old_state_note_contradiction_notes"),
            "old_state_note_contradiction_sessions_n": stats.get(
                "old_state_note_contradiction_sessions_n"),
            "tool_status_state_mismatch_n": stats.get(
                "tool_status_state_mismatch_n"),
            "overall_uncertain_n": stats.get("overall_uncertain_n"),
            "local_uncertain_n": stats.get("local_uncertain_n"),
        })
    with open(out_dir / "set_summary.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(set_rows[0].keys()))
        writer.writeheader()
        writer.writerows(set_rows)

    focus_out = {}
    for name, row in focus_rows.items():
        clean = {k: v for k, v in row.items() if not k.startswith("_")}
        audit = row["_audit"]
        clean["abstention_reasons"] = {
            "summary": audit.get("abstention_reasons", {}).get("summary"),
            "overall": {
                k: audit.get("abstention_reasons", {}).get("overall", {}).get(k)
                for k in ("primary_reason", "secondary_reasons", "upper_category",
                          "cause_kind", "cause_group", "cause_groups", "notes")
            },
            "local": {
                k: audit.get("abstention_reasons", {}).get("local", {}).get(k)
                for k in ("primary_reason", "secondary_reasons", "upper_category",
                          "cause_kind", "cause_group", "cause_groups", "notes")
            },
        }
        clean["investigation_state_summary"] = {
            "global": row["_state"].get("global_investigation", {}),
            "local": row["_state"].get("local_investigation", {}),
            "budget": row["_state"].get("budget"),
            "termination": row["_state"].get("termination"),
            "timeline_summary": row["_state"].get("timeline_summary"),
        }
        # Keep focus JSON smaller but retain key evidence/tool statuses.
        clean.pop("old_state_note_last_excerpt", None)
        clean["old_state_note_last_excerpt"] = row["old_state_note_last_excerpt"]
        clean["model_final_gpt_excerpt"] = ""
        for msg in reversed(row["_trace"].get("conversations") or []):
            if isinstance(msg, dict) and msg.get("from") == "gpt":
                clean["model_final_gpt_excerpt"] = str(msg.get("value") or "")[:3000]
                break
        focus_out[name] = clean
    with open(out_dir / "focus_cases.json", "w", encoding="utf-8") as handle:
        json.dump(focus_out, handle, ensure_ascii=False, indent=2)

    summary = {
        "schema": "unified_investigation_replay_14188/1",
        "generated_at": _dt.datetime.now().isoformat(timespec="seconds"),
        "method": (
            "offline read-only audit_from_trace with shared InvestigationTracker "
            "transitions; no MLLM/expert calls; historical traces untouched"),
        "sets": set_stats,
        "overall": overall,
        "uncertain_reasons": uncertain,
        "uncertain_reasons_by_set": by_set_uncertain,
        "focus_case_names": list(focus_rows),
    }
    with open(out_dir / "summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)
    print(json.dumps({
        "out": str(out_dir),
        "overall_n": overall["n"],
        "uncertain_reasons": uncertain,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
