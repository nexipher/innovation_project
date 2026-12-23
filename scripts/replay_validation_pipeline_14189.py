#!/usr/bin/env python3
"""§14.189 offline historical replay of the unified objective validation.

Reads existing traces read-only and replays every assistant formal-verdict
output using ONLY the evidence/state visible up to that turn (never future
tokens).  Compares the legacy closing validation baseline with the new
always-on objective-fact layer.  No MLLM, expert, GPU or SFT work is run.
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experts.capabilities import load_registry  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _last_check_evidence_key,
    _latest_candidate_regions,
    _local_closing_gap,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.investigation_state import InvestigationTracker  # noqa: E402
from state_machine.validation_pipeline import (  # noqa: E402
    evaluate_objective_facts,
)
from utils.coverage import coverage_issues  # noqa: E402
from utils.evidence_ledger import Ledger  # noqa: E402
from utils.parser import Parser  # noqa: E402

DEFAULT_OUT = ROOT / "sft_data/validation_pipeline_14189_20261223"
REGISTRY = load_registry()

SETS = [
    ("A0_186_full60", [
        "sft_data/original_image_context_14185_20261223/A0_16/traces/*.json",
        "sft_data/original_image_context_14185_20261223/A0_remaining44/batch*/traces/*.json",
    ]),
    ("A1_186_full60", [
        "sft_data/original_image_context_14185_20261223/A1_16/traces/*.json",
        "sft_data/original_image_context_14185_20261223/A1_remaining44/batch*/traces/*.json",
    ]),
    ("A166_200_deep", [
        "sft_data/inference_acceleration_14166_20261221/A/batch*/traces/*.json",
    ]),
    ("cross_domain80_deep", [
        "sft_data/pilot50_cross_domain_14171_20261222/E_deep/batch*/traces/*.json",
        "sft_data/eval30_standardized_14173_20261222/E_deep/batch*/traces/*.json",
    ]),
    ("cross_domain80_fast", [
        "sft_data/pilot50_cross_domain_14171_20261222/D_fast/batch*/traces/*.json",
        "sft_data/eval30_standardized_14173_20261222/D_fast/batch*/traces/*.json",
    ]),
    ("fast_history_14133", [
        "sft_data/fast_anonymous_14133_20261214/batch*/traces/*.json",
    ]),
    ("spatial_14175_A0_A3", [
        "sft_data/spatial_evidence_coverage_14175_20261223/real_compare/A0_deep_vllm_d/traces/*.json",
        "sft_data/spatial_evidence_coverage_14175_20261223/real_compare/A1_deep_vllm_d/traces/*.json",
        "sft_data/spatial_evidence_coverage_14175_20261223/real_compare/A2_deep_vllm_d/traces/*.json",
        "sft_data/spatial_evidence_coverage_14175_20261223/real_compare/A3_scope_14177/traces/*.json",
    ]),
]

SPECIAL_PATTERNS = [
    "sft_data/base200_20261130_autonomous/traces/*.json",
    "sft_data/base200_20261130_fixed_dual/traces/*.json",
    "sft_data/deep_base_14127_20261212/batch*/traces/*.json",
    "sft_data/deep_base_14129_20261213/E60/batch*/traces/*.json",
    "sft_data/deep_base_14130_20261214/F60/batch*/traces/*.json",
    "sft_data/final_validation_budget_14169_20261222/stage1_three_samples/A*/traces/*.json",
    "sft_data/final_validation_budget_14169_20261222/stage2_16/A*/traces/*.json",
    "sft_data/final_validation_budget_14169_20261222/stage3_60/D*/batch*/traces/*.json",
    "sft_data/investigation_audit_14170_20261222/supplement_14155/traces/*.json",
]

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
    "161_adm_85_A0": (
        "sft_data/original_image_context_14185_20261223/A0_remaining44/batch1/"
        "traces/forensic_sft_session_20261223_212854_161_adm_85.json", None),
    "eb_gen_073_dog_edited_A166": (
        "sft_data/inference_acceleration_14166_20261221/A/batch4/traces/"
        "forensic_sft_session_20261222_020700_eb_gen_073_dog__edited.json", None),
    "Glide_D0": (
        "sft_data/final_validation_budget_14169_20261222/stage3_60/D0/batch2/"
        "traces/forensic_sft_session_20261222_111602_GLIDE_1000_200_06_600_glide_00035.json",
        None),
    "Glide_D1": (
        "sft_data/final_validation_budget_14169_20261222/stage3_60/D1/batch2/"
        "traces/forensic_sft_session_20261222_115837_GLIDE_1000_200_06_600_glide_00035.json",
        None),
    "1002_A3": (
        "sft_data/spatial_evidence_coverage_14175_20261223/real_compare/"
        "A3_scope_14177/traces/forensic_sft_session_20261223_131549_1002b0012ba52394e29a.json",
        None),
}

STALE_LOCAL_PHRASES = (
    "局部编辑未被测量", "无任何局部编辑测量", "尚未取得局部编辑测量",
    "尚未获得局部编辑测量", "局部编辑未测量", "尚未测量局部工具",
    "当前无任何局部编辑测量", "局部未测量", "局部尚未测量",
)
EVIDENCE_JUDGMENT_PHRASES = (
    "未发现明确局部编辑证据", "未发现局部编辑证据", "证据不足",
    "不足以确认", "无法确认", "未见明显", "没有明显编辑痕迹",
)


def _load_trace(path: str, git_ref: str | None = None) -> dict:
    if git_ref:
        out = subprocess.check_output(
            ["git", "show", f"{git_ref}:{path}"], cwd=str(ROOT))
        return json.loads(out.decode("utf-8"))
    with open(ROOT / path, encoding="utf-8") as handle:
        return json.load(handle)


def _served_from_metadata(meta: dict):
    source_to_call = {}
    for call_id, record in (meta.get("tool_bindings") or {}).items():
        if isinstance(record, dict) and record.get("expert"):
            source_to_call[str(record["expert"])] = str(call_id)
    served = []
    for source in meta.get("available_experts") or []:
        source = str(source)
        if source not in served:
            served.append(source)
    if not served:
        served = list(source_to_call)
    for source in served:
        if source not in source_to_call:
            binding = REGISTRY.binding_for_source(source)
            source_to_call[source] = binding.call_id if binding else source
    return served, source_to_call


def _binding_for_token(token: dict, source_to_call: dict):
    candidates = [
        token.get("call_id"), token.get("source"), token.get("expert")]
    for value in candidates:
        if not value:
            continue
        value = str(value)
        binding = REGISTRY.binding(value)
        if binding is not None:
            return binding
        binding = REGISTRY.binding_for_source(value)
        if binding is not None:
            return binding
        if value in source_to_call:
            binding = REGISTRY.binding(source_to_call[value])
            if binding is not None:
                return binding
    return None


def _token_from_pack(pack: dict, tokens_by_id: dict) -> dict:
    eid = str(pack.get("evidence_id") or "")
    full = tokens_by_id.get(eid)
    if full is not None:
        return full
    # Older traces may carry the slim model-visible pack only; reconstruct
    # enough fields from the pack (never future evidence).
    return {
        "evidence_id": eid,
        "source": pack.get("expert") or pack.get("source"),
        "call_id": pack.get("tool") or pack.get("expert"),
        "capability": pack.get("capability"),
        "status": pack.get("status") or "measured",
        "raw_metric": (pack.get("score") or {}).get("value")
        if isinstance(pack.get("score"), dict) else pack.get("raw_metric"),
        "support": pack.get("support") or pack.get("direction"),
        "candidate_regions": pack.get("candidate_regions") or [],
        **({"reason": pack.get("reason"), "error": pack.get("error")}
           if pack.get("status") == "failed" else {}),
    }


def _classify_new_issue(issue: dict, raw: str) -> str:
    code = str(issue.get("code") or "")
    category = str(issue.get("category") or "")
    details = issue.get("details") or {}
    sentence = str(details.get("sentence") or details.get("phrase") or "")
    text = sentence or raw
    if code in (
            "local_tampered_overall_not_fake",
            "illegal_overall_label", "illegal_local_label",
            "local_not_applicable_removed",
            "local_judgment_without_measurement"):
        return "true_factual_contradiction"
    if category == "measurement_state" or code in (
            "local_measured_claimed_unmeasured",
            "measured_tool_claimed_unmeasured",
            "measured_tool_claimed_not_called",
            "unmeasured_tool_claimed_measured",
            "failed_tool_claimed_measured",
            "failed_tool_claimed_not_called",
            "global_measured_claimed_unmeasured",
            "available_tools_claimed_exhausted"):
        if any(phrase in text for phrase in STALE_LOCAL_PHRASES) or any(
                keyword in code for keyword in (
                    "measured_tool", "local_measured", "global_measured",
                    "failed_tool", "unmeasured_tool", "available_tools")):
            return "true_factual_contradiction"
        if any(phrase in text for phrase in EVIDENCE_JUDGMENT_PHRASES):
            return "reasonable_wording_false_positive"
        return "uncertain"
    if code.startswith("primary_evidence"):
        if "unknown" in code:
            cited = str(details.get("cited") or "")
            if cited and ("c" == cited[0].lower() and cited[1:].isdigit()):
                return "uncertain"  # candidate id used where evidence id expected
            return "true_factual_contradiction"
        return "true_factual_contradiction"
    if code.startswith("evidence_citation") or code.startswith("region"):
        return "true_factual_contradiction"
    return "uncertain"


def analyze_trace(trace: dict, *, set_name: str, path: str,
                  git_ref: str | None = None) -> dict:
    meta = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    request_mode = meta.get("request_mode") or fv.get("request_mode") or "deep"
    served, source_to_call = _served_from_metadata(meta)
    tool_names = {source: call for source, call in source_to_call.items()}
    tokens_by_id = {}
    for token in trace.get("evidence_chain") or []:
        if isinstance(token, dict) and token.get("evidence_id"):
            tokens_by_id[str(token["evidence_id"])] = token
    served_map = {
        call: source for source, call in source_to_call.items()
        if REGISTRY.binding(call) is not None}
    tracker = InvestigationTracker(REGISTRY, served_map, turn=0)
    visible_tokens = []
    seen_ids = set()
    system_texts = []
    rounds = []
    unparsed_outputs = 0
    assistant_turn = 0
    for turn_index, msg in enumerate(trace.get("conversations") or []):
        if not isinstance(msg, dict):
            continue
        role = msg.get("from")
        value = str(msg.get("value") or "")
        if role == "user":
            stripped = value.lstrip()
            if stripped.startswith("{"):
                try:
                    pack = json.loads(stripped)
                except Exception:  # noqa: BLE001
                    pack = None
                if isinstance(pack, dict) and pack.get("evidence_id"):
                    eid = str(pack.get("evidence_id"))
                    if eid not in seen_ids:
                        token = _token_from_pack(pack, tokens_by_id)
                        visible_tokens.append(token)
                        seen_ids.add(eid)
                        binding = _binding_for_token(token, source_to_call)
                        if binding is not None:
                            try:
                                if str(token.get("status") or "measured") == "failed":
                                    tracker.record_failure(
                                        binding.call_id,
                                        reason=str(token.get("reason")
                                                   or token.get("error")
                                                   or "failed"),
                                        expert=str(token.get("source")
                                                   or binding.source_name),
                                        turn=assistant_turn)
                                else:
                                    tracker.record_measurement(
                                        binding.call_id,
                                        evidence_id=eid,
                                        expert=str(token.get("source")
                                                   or binding.source_name),
                                        token=token,
                                        turn=assistant_turn)
                            except Exception:  # noqa: BLE001
                                pass
                    continue
            if value.startswith("[System:"):
                system_texts.append(value)
            continue
        if role not in ("gpt", "assistant"):
            continue
        assistant_turn += 1
        if not ("<verdict" in value or '"verdict"' in value):
            continue
        parsed = Parser.parse_verdict(value)
        if not isinstance(parsed, dict) or not parsed.get("verdict"):
            # Record malformed/format outputs separately; they are protocol
            # issues, not objective-fact verdict rounds.
            if "<verdict" in value:
                unparsed_outputs += 1
            continue
        snapshot = tracker.snapshot(
            turn=assistant_turn, evidence_chain=visible_tokens,
            include_history=False)
        ledger = Ledger.from_session(
            visible_tokens, served=served, system_texts=system_texts,
            tool_names=tool_names,
            strict_local_aliases=(request_mode == "fast"))
        ledger_findings = ledger.findings(value)
        region_candidates = _latest_candidate_regions(visible_tokens)
        region_findings = _same_region_citation_findings(
            value, region_candidates)
        structured_findings = _structured_region_citation_findings(
            value, parsed, region_candidates, visible_tokens)
        objective = evaluate_objective_facts(
            value, parsed, snapshot, visible_tokens,
            capabilities=REGISTRY, tool_names=tool_names,
            served_sources=served, request_mode=request_mode,
            has_local_capability=any(
                (REGISTRY.binding_for_source(source).capability
                 == "local_manipulation")
                for source in served
                if REGISTRY.binding_for_source(source) is not None),
            ledger=ledger, ledger_findings=ledger_findings,
            region_findings=region_findings,
            structured_region_findings=structured_findings)
        # Legacy baseline detections (existing main fbe1c65b checks).
        old_codes = set()
        if any(f.get("severity", "defect") == "defect"
               for f in ledger_findings):
            old_codes.add("legacy_evidence_ledger")
        if region_findings:
            old_codes.add("legacy_same_region")
        if structured_findings:
            old_codes.add("legacy_structured_region")
        local_label = parsed.get("local_manipulation")
        if (request_mode == "deep" and local_label == "Tampered"
                and parsed.get("verdict") != "Fake"):
            old_codes.add("local_tampered_overall_not_fake")
        measured_now = {}
        failed_now = set()
        for token in visible_tokens:
            source = token.get("source")
            if not source:
                continue
            if str(token.get("status") or "measured") == "failed":
                failed_now.add(str(source))
            elif token.get("evidence_id"):
                measured_now[str(source)] = str(token["evidence_id"])
        # Coverage defects existed in the baseline closing reports.
        try:
            cov = coverage_issues(
                parsed, value, visible_tokens, served,
                registry=REGISTRY, overall_schema=(request_mode == "deep"))
            for issue in cov:
                if issue.get("severity") == "defect":
                    old_codes.add(f"coverage:{issue.get('code')}")
        except Exception:  # noqa: BLE001
            pass
        # Legacy local_closing stale status/region checks (only when enabled).
        if (request_mode == "deep" and meta.get("last_check") and any(
                REGISTRY.binding_for_source(s) is not None
                and REGISTRY.binding_for_source(s).capability
                == "local_manipulation"
                for s in measured_now)):
            try:
                legacy_gap = _local_closing_gap(
                    value, parsed, list(measured_now), measured_now,
                    tool_names, region_candidates)
                if legacy_gap:
                    for issue in legacy_gap.get("issues") or []:
                        old_codes.add(f"local_closing:{issue}")
            except Exception:  # noqa: BLE001
                pass
        # Compare new objective codes with legacy equivalents.
        new_issues = []
        for issue in objective.get("defects") or []:
            code = issue.get("code")
            if issue.get("details", {}).get("finding") is not None:
                continue  # legacy ledger/region finding already in baseline
            if code in old_codes:
                continue
            if code == "local_tampered_overall_not_fake" and (
                    code in old_codes
                    or "coverage:overall_not_fake_with_local_tampered"
                    in old_codes):
                continue
            if code == "local_judgment_without_measurement" and (
                    "coverage:local_manipulation_without_trufor" in old_codes):
                continue
            if code == "local_measured_claimed_unmeasured" and (
                    "local_closing:measured_tool_reported_missing" in old_codes):
                # The legacy local_closing entry covered the same stale
                # status; not a new detection, though the new validation still
                # evaluates it.
                continue
            details = issue.get("details") or {}
            if (code.startswith("measured_tool_claimed")
                    and "local_closing:measured_tool_reported_missing"
                    in old_codes):
                continue
            new_issues.append({
                "code": code,
                "category": issue.get("category"),
                "message": issue.get("message"),
                "details": details,
                "classification": _classify_new_issue(issue, value),
            })
        # Repeated-check bookkeeping using visible evidence state.
        evidence_key = list(_last_check_evidence_key(visible_tokens))
        rounds.append({
            "set": set_name,
            "trace_path": path,
            "git_ref": git_ref,
            "sample_id": str(trace.get("id") or Path(path).stem),
            "request_mode": request_mode,
            "turn_index": turn_index,
            "assistant_turn": assistant_turn,
            "verdict": parsed.get("verdict"),
            "local_manipulation": parsed.get("local_manipulation"),
            "primary_evidence": parsed.get("primary_evidence") or [],
            "visible_evidence_ids": list(seen_ids),
            "visible_evidence_count": len(visible_tokens),
            "evidence_key_sha": hashlib.sha256(
                json.dumps(evidence_key, ensure_ascii=False).encode()
            ).hexdigest()[:16],
            "served": served,
            "measured_sources": measured_now,
            "failed_sources": sorted(failed_now),
            "objective_status": objective.get("status"),
            "objective_by_category": objective.get("by_category"),
            "objective_issue_codes": [
                issue.get("code") for issue in objective.get("defects") or []],
            "legacy_detection_codes": sorted(old_codes),
            "new_issue_count": len(new_issues),
            "new_issue_codes": [item["code"] for item in new_issues],
            "new_issues": new_issues,
            "report": parsed.get("report") or "",
            "raw_output": value,
        })
    return {
        "set": set_name,
        "trace_path": path,
        "git_ref": git_ref,
        "sample_id": str(trace.get("id") or Path(path).stem),
        "request_mode": request_mode,
        "verdict": fv.get("verdict"),
        "local_manipulation": fv.get("local_manipulation"),
        "report": fv.get("report") or "",
        "rounds": rounds,
        "unparsed_verdict_outputs": unparsed_outputs,
        "meta_last_check": meta.get("last_check"),
        "meta_halting_reason": meta.get("halting_reason"),
        "final_evidence_check": fv.get("evidence_check"),
        "final_verdict_validation": fv.get("verdict_validation"),
        "final_verdict_validation_failed": fv.get("verdict_validation_failed"),
        "model_turn_count": meta.get("model_turn_count"),
        "expert_call_count": meta.get("expert_call_count"),
    }


def _aggregate(rows: list[dict], all_sessions: list[dict]) -> dict:
    all_rounds = [r for s in rows for r in s["rounds"]]
    session_with_any_objective = sum(
        1 for s in rows if any(r["objective_status"] == "issues"
                               for r in s["rounds"]))
    session_with_new = sum(
        1 for s in rows if any(r["new_issue_count"] > 0 for r in s["rounds"]))
    session_valid_pass = sum(
        1 for s in rows if s["rounds"] and all(
            r["objective_status"] == "pass" for r in s["rounds"]))
    round_valid_pass = sum(
        1 for r in all_rounds if r["objective_status"] == "pass")
    classification = collections.Counter()
    new_code_counts = collections.Counter()
    old_code_counts = collections.Counter()
    issue_cat = collections.Counter()
    for r in all_rounds:
        for issue in r["new_issues"]:
            classification[issue["classification"]] += 1
            new_code_counts[issue["code"]] += 1
            issue_cat[issue.get("category")] += 1
        for code in r["legacy_detection_codes"]:
            old_code_counts[code] += 1
    # Repeated same issue under same evidence state, and across new evidence.
    repeat_same_evidence = 0
    repeat_any_evidence = 0
    sessions_repeat = 0
    for session in rows:
        seen = collections.defaultdict(int)
        any_repeat = False
        for r in session["rounds"]:
            key = (r["evidence_key_sha"], tuple(sorted(set(r["objective_issue_codes"]))))
            if r["objective_issue_codes"]:
                seen[key] += 1
                if seen[key] == 2:
                    repeat_same_evidence += 1
                    any_repeat = True
        code_keys = collections.Counter(
            code for r in session["rounds"] for code in set(r["objective_issue_codes"]))
        repeat_any_evidence += sum(max(0, n - 1) for n in code_keys.values())
        if any_repeat:
            sessions_repeat += 1
    sessions_new_needs_regen = sorted({
        s["trace_path"] for s in rows
        if any(r["new_issue_count"] > 0 for r in s["rounds"])})
    return {
        "sessions_n": len(rows),
        "rounds_n": len(all_rounds),
        "sessions_with_any_objective_issue_n": session_with_any_objective,
        "sessions_with_new_detection_n": session_with_new,
        "rounds_with_any_objective_issue_n": sum(
            1 for r in all_rounds if r["objective_status"] == "issues"),
        "rounds_with_new_detection_n": sum(
            1 for r in all_rounds if r["new_issue_count"] > 0),
        "valid_rounds_pass_n": round_valid_pass,
        "valid_sessions_all_rounds_pass_n": session_valid_pass,
        "new_detection_classification": dict(classification),
        "new_issue_code_counts": dict(new_code_counts),
        "old_detection_code_counts": dict(old_code_counts),
        "new_issue_category_counts": dict(issue_cat),
        "repeated_objective_issue_same_evidence_events": repeat_same_evidence,
        "repeated_objective_issue_any_evidence_events": repeat_any_evidence,
        "sessions_with_repeated_same_evidence_objective_issue": sessions_repeat,
        "sessions_new_detection_needs_model_regeneration":
            len(sessions_new_needs_regen),
        "sessions_new_detection_paths": sessions_new_needs_regen,
        "unparsed_verdict_outputs": sum(
            s["unparsed_verdict_outputs"] for s in rows),
        "mode_counts": dict(collections.Counter(
            r["request_mode"] for r in all_rounds)),
        "verdict_counts_sessions": dict(collections.Counter(
            str(s.get("verdict")) for s in rows)),
    }


def _correction_cases(sessions: list[dict]) -> list[dict]:
    out = []
    for s in sessions:
        check = s.get("final_evidence_check")
        if not isinstance(check, dict):
            continue
        if (check.get("original_output") or check.get("original_closing")
                or check.get("correction_note")
                or check.get("status") in ("failed", "pass_after_correction")):
            out.append({
                "trace_path": s["trace_path"],
                "set": s["set"],
                "sample_id": s["sample_id"],
                "status": check.get("status"),
                "correction_incomplete": check.get("correction_incomplete"),
                "adopted_old_wording": (
                    "correction" if s.get("final_verdict_validation")
                    else None),
                "original_verdict": check.get("original_verdict"),
                "final_verdict": s.get("verdict"),
                "final_local": s.get("local_manipulation"),
                "round_new_codes": sorted({
                    code for r in s["rounds"] for code in r["new_issue_codes"]}),
                "objective_round_statuses": [
                    r["objective_status"] for r in s["rounds"]],
            })
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    sessions = []
    errors = []
    seen_paths = set()
    set_stats = {}
    by_set: dict[str, list[dict]] = collections.defaultdict(list)
    for set_name, patterns in SETS:
        paths = sorted(set(sum(
            [glob.glob(str(ROOT / pat)) for pat in patterns], [])))
        for abs_path in paths:
            rel = str(Path(abs_path).relative_to(ROOT))
            if rel in seen_paths:
                continue
            seen_paths.add(rel)
            try:
                trace = _load_trace(rel)
                session = analyze_trace(trace, set_name=set_name, path=rel)
                sessions.append(session)
                by_set[set_name].append(session)
            except Exception as exc:  # noqa: BLE001
                errors.append({"set": set_name, "trace_path": rel,
                               "error": f"{type(exc).__name__}: {exc}"})
        print(f"{set_name}: {len(by_set[set_name])}", flush=True)
    # Special/historical closing cases.
    special_paths = sorted(set(sum(
        [glob.glob(str(ROOT / pat)) for pat in SPECIAL_PATTERNS], [])))
    special_new = 0
    for abs_path in special_paths:
        rel = str(Path(abs_path).relative_to(ROOT))
        if rel in seen_paths:
            continue
        seen_paths.add(rel)
        try:
            trace = _load_trace(rel)
            session = analyze_trace(
                trace, set_name="special_history", path=rel)
            sessions.append(session)
            by_set["special_history"].append(session)
            special_new += 1
        except Exception as exc:  # noqa: BLE001
            errors.append({"set": "special_history", "trace_path": rel,
                           "error": f"{type(exc).__name__}: {exc}"})
    print(f"special_history: {special_new} (total {len(sessions)})", flush=True)
    focus = {}
    for name, (path, git_ref) in FOCUS_PATHS.items():
        try:
            trace = _load_trace(path, git_ref)
            focus[name] = analyze_trace(
                trace, set_name=f"focus_{name}", path=path, git_ref=git_ref)
        except Exception as exc:  # noqa: BLE001
            errors.append({"set": "focus", "trace_path": path,
                           "error": f"{type(exc).__name__}: {exc}"})
    print(f"focus: {len(focus)}", flush=True)

    overall = _aggregate(sessions, sessions)
    per_set = {
        name: _aggregate(items, items)
        for name, items in by_set.items()
    }
    # §14.188's 556-session scope: six priority sets plus the 16 unique
    # special closing sessions selected in that replay.  Fall back to the six
    # priority sets if the prior artifact is unavailable.
    core_names = {
        "A0_186_full60", "A1_186_full60", "A166_200_deep",
        "cross_domain80_deep", "cross_domain80_fast", "fast_history_14133"}
    priority_sessions = [s for s in sessions if s["set"] in core_names]
    prior_paths = set()
    prior_per_session = (
        ROOT / "sft_data/unified_investigation_state_14188_20261223/"
        "per_session.jsonl")
    if prior_per_session.exists():
        for line in prior_per_session.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if str(item.get("set") or "").startswith("focus_"):
                continue
            if item.get("trace_path"):
                prior_paths.add(str(item["trace_path"]))
    scope_sessions = [
        s for s in sessions
        if s["set"] in core_names or s["trace_path"] in prior_paths]
    core = _aggregate(scope_sessions, scope_sessions)
    priority = _aggregate(priority_sessions, priority_sessions)
    correction_cases = _correction_cases(sessions)
    failed_correction_cases = [
        c for c in correction_cases if c.get("status") == "failed"]
    correction_label_changed = []
    original_present = 0
    for c in failed_correction_cases:
        orig = c.get("original_verdict")
        if not isinstance(orig, dict) or not orig:
            continue
        original_present += 1
        orig_v = orig.get("verdict")
        orig_l = orig.get("local_manipulation")
        if orig_v != c.get("final_verdict") or (
                orig_l not in (None, c.get("final_local"))):
            correction_label_changed.append(c)
    correction_summary = {
        "cases_total_n": len(correction_cases),
        "failed_cases_n": len(failed_correction_cases),
        "pass_after_correction_n": sum(
            1 for c in correction_cases
            if c.get("status") == "pass_after_correction"),
        "failed_with_original_verdict_present_n": original_present,
        "failed_with_original_verdict_absent_n": (
            len(failed_correction_cases) - original_present),
        "failed_with_label_or_local_difference_n": len(
            correction_label_changed),
        "failed_with_label_or_local_difference_examples": (
            correction_label_changed[:20]),
        "note": (
            "Historical failed corrections often still adopted their raw "
            "correction output; stored final_verdict labels usually matched "
            "the original labels, so the overwrite was in raw output/text "
            "rather than label fields. §14.189 rejects invalid corrections "
            "and records both raw outputs + adoption/rejection reasons."),
    }
    summary = {
        "schema": "validation_pipeline_replay_14189/1",
        "generated_date": "2026-12-23",
        "errors": errors,
        "overall_extended": overall,
        "core_556_scope": core,
        "priority_sets_540_scope": priority,
        "historical_correction_summary": correction_summary,
        "by_set": per_set,
        "focus_names": list(focus),
        "correction_cases_n": len(correction_cases),
        "notes": [
            "Offline replay evaluates validation logic only; it does not "
            "simulate the model's response to new feedback or predict final "
            "labels/accuracy.",
            "Each verdict turn uses only evidence/system state visible in the "
            "conversation before that assistant turn (tracker replayed from "
            "visible evidence packs).",
            "Core scope matches §14.188's six priority sets; extended scope "
            "adds §14.175-179 spatial traces and historical special closing "
            "cases.",
        ],
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "focus_cases.json").write_text(
        json.dumps(focus, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "correction_cases.json").write_text(
        json.dumps(correction_cases, ensure_ascii=False, indent=2),
        encoding="utf-8")
    with open(out_dir / "per_turn.jsonl", "w", encoding="utf-8") as handle:
        for session in sessions:
            for round_row in session["rounds"]:
                handle.write(json.dumps(round_row, ensure_ascii=False)
                             + "\n")
    with open(out_dir / "per_session.jsonl", "w", encoding="utf-8") as handle:
        for session in sessions:
            clean = {k: v for k, v in session.items() if k != "rounds"}
            clean["rounds_n"] = len(session["rounds"])
            clean["new_issue_codes"] = sorted({
                code for r in session["rounds"]
                for code in r["new_issue_codes"]})
            clean["objective_issue_rounds"] = sum(
                1 for r in session["rounds"]
                if r["objective_status"] == "issues")
            handle.write(json.dumps(clean, ensure_ascii=False) + "\n")
    # New detection CSV for manual review.
    fields = [
        "set", "trace_path", "sample_id", "turn_index", "verdict",
        "local_manipulation", "code", "category", "classification",
        "message", "sentence", "report_excerpt",
    ]
    with open(out_dir / "new_detections.csv", "w", encoding="utf-8",
              newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for session in sessions:
            for r in session["rounds"]:
                for issue in r["new_issues"]:
                    details = issue.get("details") or {}
                    writer.writerow({
                        "set": r["set"],
                        "trace_path": r["trace_path"],
                        "sample_id": r["sample_id"],
                        "turn_index": r["turn_index"],
                        "verdict": r["verdict"],
                        "local_manipulation": r["local_manipulation"],
                        "code": issue["code"],
                        "category": issue.get("category"),
                        "classification": issue["classification"],
                        "message": issue.get("message"),
                        "sentence": str(details.get("sentence")
                                        or details.get("phrase") or "")[:500],
                        "report_excerpt": str(r.get("report") or "")[:500],
                    })
    print(json.dumps({
        "core_556": {k: core[k] for k in (
            "sessions_n", "rounds_n", "sessions_with_new_detection_n",
            "rounds_with_new_detection_n", "valid_rounds_pass_n",
            "new_detection_classification")},
        "priority_540": {k: priority[k] for k in (
            "sessions_n", "rounds_n", "sessions_with_new_detection_n",
            "rounds_with_new_detection_n", "valid_rounds_pass_n")},
        "correction_summary": correction_summary,
        "extended": {k: overall[k] for k in (
            "sessions_n", "rounds_n", "sessions_with_new_detection_n",
            "rounds_with_new_detection_n", "valid_rounds_pass_n",
            "new_detection_classification")},
        "focus": list(focus),
        "correction_cases_n": len(correction_cases),
        "errors_n": len(errors),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
