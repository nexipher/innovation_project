#!/usr/bin/env python3
"""Go/no-go check for the §14.155 representative-32 run before remaining 28.

Read-only: verifies runner validation, prompt artifacts, protocol/stability
fields and compares representative-32 metrics against A/B/C.  It does not
modify runtime code, labels or regions.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data" / "deep_dual_investigation_14155_20261219"
REP = EXP / "runs" / "representative"


def _load():
    spec = importlib.util.spec_from_file_location(
        "a155_gate", ROOT / "scripts" / "analyze_deep_dual_155.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def main() -> int:
    a = _load()
    a.D_RUN_DIRS = [REP]
    data = a.load_data()
    rep_ids = [r["sample_id"] for r in data["d_records"]]
    rows = a.build_rows(data)
    maps = {arm: {r["sample_id"]: r for r in rows[arm]} for arm in "ABCD"}
    det = {arm: a.a52.detection_metrics(
        [maps[arm][sid] for sid in rep_ids if sid in maps[arm]])
        for arm in "ABCD"}
    artifacts = []
    for rec in data["d_records"]:
        arts = ((rec.get("phase_protocol") or {}).get("prompt_artifacts") or {})
        for key, exp in a.EXPECTED_D_ARTIFACTS.items():
            got = (arts.get(key) or {}).get("sha16")
            if got != exp:
                artifacts.append({"sample_id": rec.get("sample_id"),
                                  "key": key, "expected": exp, "got": got})
    failure_path = REP / "failures.json"
    failures = (a.load_json(failure_path) if failure_path.exists() else [])
    d_metrics = {arm: det[arm] for arm in "ABCD"}
    changes = []
    for sid in rep_ids:
        c, d = maps["C"].get(sid), maps["D"].get(sid)
        if not c or not d:
            continue
        if (c.get("verdict"), c.get("local_manipulation")) != (
                d.get("verdict"), d.get("local_manipulation")):
            changes.append({
                "sample_id": sid,
                "label": d.get("label"),
                "local_truth": d.get("local_truth"),
                "C": f"{c.get('verdict')}/{c.get('local_manipulation')}",
                "D": f"{d.get('verdict')}/{d.get('local_manipulation')}",
                "C_correct": f"{c.get('overall_correct')}/{c.get('local_correct')}",
                "D_correct": f"{d.get('overall_correct')}/{d.get('local_correct')}",
                "D_first_tool": d.get("first_tool"),
                "D_order": d.get("executed_order"),
                "D_turns": d.get("model_turns"),
                "D_experts": d.get("expert_calls"),
                "D_validation": d.get("d_validation_status"),
                "D_spatial": d.get("spatial_review_last_check_codes"),
                "D_lc_returns": d.get("last_check_returns_count"),
                "D_post_lc": d.get("post_lc_retest_calls"),
            })
    d_rows = [maps["D"][sid] for sid in rep_ids if sid in maps["D"]]
    proto = {
        "validation_status_counts": dict(Counter(
            str(r.get("d_validation_status")) for r in d_rows)),
        "synthesis_status_counts": dict(Counter(
            str(r.get("d_synthesis_status")) for r in d_rows)),
        "validation_failed_n": sum(
            bool(r.get("d_validation_failed")) for r in d_rows),
        "synthesis_completed_n": sum(
            r.get("d_synthesis_status") == "completed" for r in d_rows),
        "protocol_violations_total": sum(
            int(r.get("protocol_violations") or 0) for r in d_rows),
        "format_retries_total": sum(
            int(r.get("format_retries") or 0) for r in d_rows),
        "truncated_calls_total": sum(
            int(r.get("truncated_calls") or 0) for r in d_rows),
        "duplicate_skipped_calls_total": sum(
            int(r.get("duplicate_skipped_calls") or 0) for r in d_rows),
        "session_budget_exhausted_samples": [
            r["sample_id"] for r in d_rows
            if r.get("session_budget_exhausted_14152")],
        "forced_conclusion_samples": [
            r["sample_id"] for r in d_rows if r.get("forced_conclusion")],
        "extra_final_only_used_n": sum(
            bool(r.get("d_extra_final_only_used")) for r in d_rows),
        "local_downgrade_n": sum(
            bool(r.get("d_local_downgrade")) for r in d_rows),
        "local_downgrade_classification": dict(Counter(
            str(r.get("d_local_downgrade_classification")) for r in d_rows
            if r.get("d_local_downgrade"))),
    }
    gate = {
        "schema": "deep_dual_155_representative_gate/1",
        "representative_n": len(rep_ids),
        "failures_n": len(failures),
        "artifact_mismatch_n": len(artifacts),
        "artifact_mismatches": artifacts[:20],
        "detection": d_metrics,
        "stop_semantics": a._aggregate_stop(d_rows),
        "spatial": a._aggregate_spatial(d_rows),
        "protocol": proto,
        "changes_C_to_D": changes,
        "note": ("Pre-filled gate report; final go/no-go judgment is recorded by "
                 "the investigation notes after inspecting these metrics."),
    }
    out = EXP / "analysis" / "representative_gate.json"
    a.write_json(out, gate)
    print(json.dumps({
        "n": gate["representative_n"], "failures": gate["failures_n"],
        "artifact_mismatch": gate["artifact_mismatch_n"],
        "detection": {arm: {k: det[arm].get(k) for k in (
            "overall_correct", "overall_abstain", "local_correct",
            "edited_tampered_detected", "unedited_local_fp", "local_abstain",
            "both_correct", "iou_bbox_mean_edited", "iou_pixel_mean_edited",
            "verdict_validation_failed_n", "synthesis_completed_n")}
            for arm in "ABCD"},
        "protocol": proto,
        "stop_semantics": {k: v for k, v in gate["stop_semantics"].items()
                           if k in (
                               "first_finish_pre_call_distribution",
                               "first_finish_only_global_n",
                               "first_finish_only_local_n",
                               "first_finish_both_n",
                               "first_finish_neither_n",
                               "probe_first_proactive_local_rate",
                               "local_first_direct_finish_n",
                               "active_before_first_formal_samples_n",
                               "active_before_first_formal_calls_total",
                               "last_check_returns_samples_n",
                               "last_check_returns_total",
                               "post_lc_retest_samples_n",
                               "post_lc_retest_calls_total",
                               "first_formal_definite_overall_without_global_n",
                               "first_formal_definite_local_without_local_n")},
        "spatial": gate["spatial"],
        "changes": changes,
        "written": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
