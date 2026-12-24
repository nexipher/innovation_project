#!/usr/bin/env python3
"""§14.191 offline validation: 024 reproduction, historical replay diff,
1111-round citation corpus check, and A0/A1/A2 unified status/metrics audit.

Reads existing artifacts read-only.  A2 §14.190 artifacts are read from git
commit 8ac2c249 (preserved old branch) when not present in the working tree.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from experts.capabilities import load_registry  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _latest_candidate_regions,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.investigation_state import InvestigationTracker  # noqa: E402
from state_machine.validation_pipeline import evaluate_objective_facts  # noqa: E402
from utils.eval_metrics import (  # noqa: E402
    dual_metrics,
    dual_metrics_from_records,
    final_status_from_record,
    project_prediction,
)
from utils.evidence_ledger import Ledger  # noqa: E402
from utils.parser import Parser  # noqa: E402

REGISTRY = load_registry()
A2_COMMIT = "8ac2c249"
A2_BASE = "sft_data/prompt_unification_14190_20261224"
OLD_REPLAY = ROOT / "sft_data/validation_pipeline_14189_20261223/per_turn.jsonl"
NEW_REPLAY = ROOT / (
    "sft_data/deep_a1_validation_fix_14191_20261224/offline_replay_14189")
ROUND1111_CSV = ROOT / (
    "sft_data/evidence_threshold_citation_14178_20261223/per_round_compare.csv")
TRUTH16 = ROOT / (
    "sft_data/original_image_context_14185_20261223/manifests/"
    "samples_16_original.json")
A0_RECORDS = ROOT / (
    "sft_data/validation_pipeline_14189_20261223/real_compare/A0_16/records.json")
A1_RECORDS = ROOT / (
    "sft_data/validation_pipeline_14189_20261223/real_compare/A1_16/records.json")


def _read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _git_show(rel_path: str, commit: str = A2_COMMIT):
    raw = subprocess.check_output(
        ["git", "show", f"{commit}:{rel_path}"], cwd=str(ROOT))
    return json.loads(raw.decode("utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _served_from_meta(meta: dict):
    source_to_call = {}
    for call_id, rec in (meta.get("tool_bindings") or {}).items():
        if isinstance(rec, dict) and rec.get("expert"):
            source_to_call[str(rec["expert"])] = str(call_id)
    served = [str(x) for x in (meta.get("available_experts") or [])]
    for source in list(served):
        if source not in source_to_call:
            binding = REGISTRY.binding_for_source(source)
            source_to_call[source] = binding.call_id if binding else source
    return served, source_to_call


def _offline_eval_trace(trace: dict, raw: str) -> dict:
    meta = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    served, source_to_call = _served_from_meta(meta)
    tool_names = {source: call for source, call in source_to_call.items()}
    request_mode = meta.get("request_mode") or fv.get("request_mode") or "deep"
    chain = trace.get("evidence_chain") or []
    parsed = Parser.parse_verdict(raw) or dict(fv)
    tracker = InvestigationTracker(
        REGISTRY,
        {call: source for source, call in source_to_call.items()
         if REGISTRY.binding(call) is not None}, turn=0)
    for token in chain:
        if not isinstance(token, dict) or not token.get("source"):
            continue
        binding = (REGISTRY.binding(str(token.get("call_id") or ""))
                   or REGISTRY.binding_for_source(str(token["source"])))
        if binding is None:
            continue
        try:
            if str(token.get("status") or "measured") == "failed":
                tracker.record_failure(
                    binding.call_id,
                    reason=str(token.get("reason") or token.get("error")
                               or "failed"),
                    expert=str(token["source"]))
            else:
                tracker.record_measurement(
                    binding.call_id,
                    evidence_id=str(token.get("evidence_id") or ""),
                    expert=str(token["source"]), token=token)
        except Exception:  # noqa: BLE001
            pass
    snapshot = tracker.snapshot(
        turn=int(meta.get("model_turn_count") or 0),
        evidence_chain=chain, include_history=False)
    ledger = Ledger.from_session(
        chain, served=served, tool_names=tool_names,
        strict_local_aliases=(request_mode == "fast"))
    ledger_findings = ledger.findings(raw)
    region_candidates = _latest_candidate_regions(chain)
    region_findings = _same_region_citation_findings(raw, region_candidates)
    structured = _structured_region_citation_findings(
        raw, parsed, region_candidates, chain)
    objective = evaluate_objective_facts(
        raw, parsed, snapshot, chain, capabilities=REGISTRY,
        tool_names=tool_names, served_sources=served,
        request_mode=request_mode,
        has_local_capability=any(
            REGISTRY.binding_for_source(s) is not None
            and REGISTRY.binding_for_source(s).capability == "local_manipulation"
            for s in served),
        ledger=ledger, ledger_findings=ledger_findings,
        region_findings=region_findings,
        structured_region_findings=structured)
    return {
        "ledger_findings": [
            {k: f.get(k) for k in ("kind", "severity", "value", "source",
                                   "field", "why", "sentence")}
            for f in ledger_findings],
        "ledger_defects": [
            f for f in ledger_findings if f.get("severity") == "defect"],
        "region_findings": region_findings,
        "structured_findings": structured,
        "objective_status": objective.get("status"),
        "objective_defect_codes": [
            d.get("code") for d in objective.get("defects") or []],
        "objective_defects": objective.get("defects") or [],
        "objective_by_category": objective.get("by_category"),
        "snapshot_tokens": chain,
    }


def audit_024(path: Path) -> dict:
    trace = None
    rel = f"{A2_BASE}/real_compare/A2_16/traces/" \
          "forensic_sft_session_20261224_012026_eb_gen_024_cat__original.json"
    try:
        trace = _git_show(rel)
    except Exception:  # noqa: BLE001
        trace = None
    if trace is None:
        raise RuntimeError("A2 024 trace unavailable")
    fv = trace.get("final_verdict") or {}
    report = fv.get("report") or ""
    original = (fv.get("verdict_validation") or {}).get("original_output") or ""
    stored_eval = _offline_eval_trace(trace, report)
    original_eval = _offline_eval_trace(trace, original)
    status = final_status_from_record(trace.get("final_verdict"), trace)
    all_orig = original_eval["ledger_defects"]
    all_orig_summary = [
        (f.get("kind"), f.get("value"), f.get("source"), f.get("field"))
        for f in all_orig]
    return {
        "trace_source": rel,
        "report": report,
        "stored_report_eval": {
            "ledger_defects": stored_eval["ledger_defects"],
            "region_finding_codes": [
                f.get("kind") or f.get("code")
                for f in stored_eval["region_findings"]],
            "structured_codes": [
                f.get("code") for f in stored_eval["structured_findings"]],
            "objective_defect_codes": stored_eval[
                "objective_defect_codes"],
        },
        "original_output_eval": {
            "ledger_defects": original_eval["ledger_defects"],
            "ledger_defect_summary": all_orig_summary,
            "region_finding_count": len(original_eval["region_findings"]),
            "structured_codes": [
                f.get("code") for f in original_eval["structured_findings"]],
            "objective_defect_codes": original_eval[
                "objective_defect_codes"],
            "objective_by_category": original_eval["objective_by_category"],
        },
        "assertions": {
            "probe_07546_no_longer_misattributed": not any(
                f.get("kind") in ("misattributed_value", "misattributed_field")
                and abs(float(f.get("value") or 0) - 0.7546) < 0.01
                for f in all_orig),
            "trufor_c1_response_clean": not any(
                f.get("kind") in ("misattributed_value", "misattributed_field",
                                  "fabricated_value")
                and abs(float(f.get("value") or 0) - 0.830) < 0.01
                for f in all_orig),
            "false_pim_c2_trufor_c1_overlap_still_detected": any(
                "region" in str(code) or code in (
                    "evidence_candidate_mismatch",
                    "same_region_support_missing", "region_citation")
                for code in (original_eval["objective_defect_codes"]
                             + [f.get("kind") for f in
                                original_eval["region_findings"]]
                             + [f.get("code") for f in
                                original_eval["structured_findings"]])),
            "stored_report_numeric_attribution_clean": not stored_eval[
                "ledger_defects"],
        },
        "final_status": status,
    }


def _diff_replay() -> dict:
    old = [json.loads(x) for x in OLD_REPLAY.read_text().splitlines() if x]
    new = [json.loads(x) for x in (
        NEW_REPLAY / "per_turn.jsonl").read_text().splitlines() if x]
    O = {(r["trace_path"], r["turn_index"]): r for r in old}
    N = {(r["trace_path"], r["turn_index"]): r for r in new}
    removed = collections.Counter()
    added = collections.Counter()
    changed = []
    for key in sorted(O):
        if key not in N:
            continue
        oc = set(O[key].get("objective_issue_codes") or [])
        nc = set(N[key].get("objective_issue_codes") or [])
        if oc == nc:
            continue
        for code in sorted(oc - nc):
            removed[code] += 1
        for code in sorted(nc - oc):
            added[code] += 1
        changed.append({
            "trace_path": key[0],
            "turn_index": key[1],
            "set": N[key].get("set"),
            "removed_codes": sorted(oc - nc),
            "added_codes": sorted(nc - oc),
            "old_status": O[key].get("objective_status"),
            "new_status": N[key].get("objective_status"),
        })
    summary = _read_json(NEW_REPLAY / "summary.json", {}) or {}
    return {
        "rounds_old": len(old),
        "rounds_new": len(new),
        "keys_equal": set(O) == set(N),
        "changed_rounds_n": len(changed),
        "changed_sessions_n": len({x["trace_path"] for x in changed}),
        "removed_code_counts": dict(removed),
        "added_code_counts": dict(added),
        "changed_rounds": changed,
        "new_summary_core": {
            k: summary.get("core_556_scope", {}).get(k)
            for k in ("sessions_n", "rounds_n", "valid_rounds_pass_n",
                      "rounds_with_any_objective_issue_n",
                      "rounds_with_new_detection_n")},
        "new_summary_extended": {
            k: summary.get("overall_extended", {}).get(k)
            for k in ("sessions_n", "rounds_n", "valid_rounds_pass_n",
                      "rounds_with_any_objective_issue_n",
                      "rounds_with_new_detection_n")},
        "errors_n": len(summary.get("errors") or []),
    }


def audit_1111() -> dict:
    rows = list(csv.DictReader(ROUND1111_CSV.open(encoding="utf-8")))
    new = [json.loads(x) for x in (
        NEW_REPLAY / "per_turn.jsonl").read_text().splitlines() if x]
    old = [json.loads(x) for x in OLD_REPLAY.read_text().splitlines() if x]
    new_by_path: Dict[str, List[dict]] = collections.defaultdict(list)
    old_by_path: Dict[str, List[dict]] = collections.defaultdict(list)
    for r in new:
        new_by_path[r["trace_path"]].append(r)
    for r in old:
        old_by_path[r["trace_path"]].append(r)
    old_code_counts = collections.Counter()
    new_code_counts = collections.Counter()
    removed = collections.Counter()
    added = collections.Counter()
    status_changes = collections.Counter()
    new_defect_examples = []
    threshold_added = collections.Counter()
    for row in rows:
        path = row["trace_path"]
        idx = int(row["round_index"])
        if path not in new_by_path or idx >= len(new_by_path[path]):
            continue
        nr = new_by_path[path][idx]
        orow = (old_by_path.get(path) or [])
        orr = orow[idx] if idx < len(orow) else {}
        oc = set(orr.get("objective_issue_codes") or [])
        nc = set(nr.get("objective_issue_codes") or [])
        for c in oc:
            old_code_counts[c] += 1
        for c in nc:
            new_code_counts[c] += 1
        for c in oc - nc:
            removed[c] += 1
        for c in nc - oc:
            added[c] += 1
            if "threshold" in c:
                threshold_added[c] += 1
            if len(new_defect_examples) < 60:
                new_defect_examples.append({
                    "trace_path": path,
                    "round_index": idx,
                    "code": c,
                    "new_codes": sorted(nc),
                    "snippet": str(nr.get("raw_output") or "")[:400],
                })
        if bool(oc) != bool(nc):
            status_changes[(bool(oc), bool(nc))] += 1
    return {
        "rounds_n": len(rows),
        "traces_n": len({r["trace_path"] for r in rows}),
        "old_code_counts": dict(old_code_counts),
        "new_code_counts": dict(new_code_counts),
        "removed_code_counts": dict(removed),
        "added_code_counts": dict(added),
        "threshold_added_counts": dict(threshold_added),
        "status_changes": {
            "pass_to_issue": status_changes[(False, True)],
            "issue_to_pass": status_changes[(True, False)],
        },
        "added_defect_examples": new_defect_examples,
        "note": "1111 rounds are an overlapping subset of extended 1340; "
                "never add them as independent sessions",
    }


def _iou_fn(regions, sample):
    if not sample:
        return {}
    mask = mask_data(sample)
    return regions_iou(regions or [], mask) if mask else {}


def audit_arm_16() -> dict:
    manifest = _read_json(TRUTH16, {}) or {}
    samples = manifest.get("samples") or []
    sample_map = {s["sample_id"]: s for s in samples}
    a2_records = _git_show(f"{A2_BASE}/real_compare/A2_16/records.json")
    arms = {
        "A0_main": _read_json(A0_RECORDS, []),
        "A1_original": _read_json(A1_RECORDS, []),
        "A2_190": a2_records,
    }
    out = {}
    for name, records in arms.items():
        dm = dual_metrics_from_records(
            records, sample_map, iou_calculator=_iou_fn)
        changed = []
        rows = []
        for rec in records:
            proj = project_prediction(rec)
            rows.append(proj)
            if proj["final_status"].get("verdict_accepted") is False:
                changed.append({
                    "sample_id": rec.get("sample_id"),
                    "recorded_overall": proj["recorded_overall"],
                    "recorded_local": proj["recorded_local"],
                    "raw_overall": proj["raw_overall"],
                    "raw_local": proj["raw_local"],
                    "valid_overall": proj["valid_overall"],
                    "valid_local": proj["valid_local"],
                    "final_status": proj["final_status"],
                })
        raw = dm["raw_model_verdict"]
        valid = dm["system_formally_valid"]
        raw_vs_valid_diff = {
            k: {"raw": raw.get(k), "valid": valid.get(k)}
            for k in raw
            if raw.get(k) != valid.get(k) and k not in ("source",)
        }
        out[name] = {
            "dual_metrics": dm,
            "raw_vs_valid_changed_keys": raw_vs_valid_diff,
            "rejected_samples": changed,
            "n_rejected": len(changed),
        }
    out["manifest_n"] = len(samples)
    out["note"] = "A0/A1 all accepted -> raw == valid; A2 024 original is "
    "raw Fake/Tampered but correction_failed -> SYSTEM_FAILURE in valid."
    return out


def audit_historical_status() -> dict:
    """Final stored validation status of historical replay corpora."""
    files = {
        "sec14188_per_session_including_focus": ROOT / (
            "sft_data/unified_investigation_state_14188_20261223/"
            "per_session.jsonl"),
        "extended1340": ROOT / (
            "sft_data/validation_pipeline_14189_20261223/per_session.jsonl"),
    }
    out = {}
    for name, path in files.items():
        if not path.exists():
            continue
        rows = [json.loads(x) for x in path.read_text().splitlines() if x]
        by_set = collections.Counter()
        failed = 0
        no_parse = 0
        check_failed = 0
        for r in rows:
            by_set[r.get("set")] += 1
            failed += int(bool(r.get("final_verdict_validation_failed")))
            no_parse += int(bool(r.get("unparsed_verdict_outputs")))
            check_failed += int(
                (r.get("final_evidence_check") or {}).get("status") == "failed")
        out[name] = {
            "sessions_n": len(rows),
            "sets": dict(by_set),
            "final_verdict_validation_failed_n": failed,
            "unparsed_verdict_outputs_sessions_n": no_parse,
            "legacy_evidence_check_failed_n": check_failed,
        }
    replay_new = _read_json(NEW_REPLAY / "summary.json", {}) or {}
    out["core556_from_replay_14189_summary"] = replay_new.get(
        "core_556_scope")
    out["note"] = (
        "sec14188 file has 568 rows including 12 focus rows; do not report it "
        "as core556. core556 replay = six priority sets + selected special "
        "sessions; extended1340 is the unique union. The one stored "
        "final_verdict_validation_failed is special_history Glide_D0.")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / (
        "sft_data/deep_a1_validation_fix_14191_20261224/"
        "offline_validation.json")))
    args = ap.parse_args()
    out = {
        "schema": "offline_validation_14191/1",
        "case_024_original": audit_024(Path(".")),
        "historical_replay_diff": _diff_replay(),
        "citation_corpus_1111": audit_1111(),
        "arms_16_dual_metrics": audit_arm_16(),
        "historical_final_status": audit_historical_status(),
    }
    _write_json(Path(args.out), out)
    print(json.dumps({
        "024_assertions": out["case_024_original"]["assertions"],
        "024_status": {
            k: out["case_024_original"]["final_status"].get(k)
            for k in ("model_submitted", "validation_status",
                      "verdict_accepted", "failure_category",
                      "failure_reason", "synthesis_status")},
        "replay_changed_rounds": out["historical_replay_diff"][
            "changed_rounds_n"],
        "replay_removed": out["historical_replay_diff"]["removed_code_counts"],
        "replay_added": out["historical_replay_diff"]["added_code_counts"],
        "1111_status_changes": out["citation_corpus_1111"]["status_changes"],
        "1111_removed": out["citation_corpus_1111"]["removed_code_counts"],
        "1111_added": out["citation_corpus_1111"]["added_code_counts"],
        "arms": {
            k: {
                "raw_overall_correct": v["dual_metrics"]["raw_model_verdict"][
                    "overall_correct"],
                "valid_overall_correct": v["dual_metrics"][
                    "system_formally_valid"]["overall_correct"],
                "raw_local_correct": v["dual_metrics"]["raw_model_verdict"][
                    "local_correct"],
                "valid_local_correct": v["dual_metrics"][
                    "system_formally_valid"]["local_correct"],
                "n_rejected": v["n_rejected"],
            } for k, v in out["arms_16_dual_metrics"].items()
            if isinstance(v, dict) and "dual_metrics" in v},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
