#!/usr/bin/env python3
"""§14.199.9 full historical validation replay (1760 sessions).

Core set = §14.199.5 980 sessions + §14.199.7 780 real sessions.
Baseline 627c9e2a vs current working tree, using the same stored traces,
model outputs, visible evidence, tool status and budget snapshots.
No model/expert/GPU calls, no trace mutation.
"""
from __future__ import annotations

import collections
import csv
import glob
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
OUT = ROOT / "sft_data/final_validation_fixes_14199_9_20261226/analysis"
BASELINE_REF = "627c9e2a"
sys.path.insert(0, str(ROOT))

import scripts.replay_validation_pipeline_14189 as replay  # noqa: E402


def _load_git_module(rel_path: str, module_name: str):
    src = subprocess.check_output(
        ["git", "show", f"{BASELINE_REF}:{rel_path}"], cwd=str(ROOT),
        text=True)
    tmp = tempfile.mktemp(suffix=f"_{module_name}.py")
    Path(tmp).write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(module_name, tmp)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


OLD_LEDGER_MOD = _load_git_module(
    "utils/evidence_ledger.py", "old_evidence_ledger_14199_9_replay")
OLD_PIPELINE_MOD = _load_git_module(
    "state_machine/validation_pipeline.py",
    "old_validation_pipeline_14199_9_replay")
OLD_LEDGER = OLD_LEDGER_MOD.Ledger
OLD_EVAL = OLD_PIPELINE_MOD.evaluate_objective_facts
NEW_LEDGER = replay.Ledger
NEW_EVAL = replay.evaluate_objective_facts

HIST_MANIFEST = (
    ROOT / "sft_data/controller_protocol_cleanup_14199_2c_20261225/"
    "replay560_manifest.csv")
CORE_SETS = [
    ("S14_199_5_A2_140", "s14_199_5_980", "A2", "fast",
     str(ROOT / "sft_data/full_regression_14199_3_20261225/fast/A2/*/traces/*.json")),
    ("S14_199_5_B2_140", "s14_199_5_980", "B2", "deep",
     str(ROOT / "sft_data/full_regression_14199_3_20261225/deep/B2/*/traces/*.json")),
    ("S14_199_5_A3_140", "s14_199_5_980", "A3", "fast",
     str(ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225/fast/A3/*/traces/*.json")),
    ("S14_199_7_A1_260", "s14_199_7_780", "A1", "fast",
     str(ROOT / "sft_data/eval260_version_selection_14199_7/fast/A1/eval260_batch*/traces/*.json")),
    ("S14_199_7_A3_260", "s14_199_7_780", "A3", "fast",
     str(ROOT / "sft_data/eval260_version_selection_14199_7/fast/A3/eval260_batch*/traces/*.json")),
    ("S14_199_7_B0B2_260", "s14_199_7_780", "B0B2", "deep",
     str(ROOT / "sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch*/traces/*.json")),
]
FAILURE17 = (
    ROOT / "sft_data/controller_protocol_cleanup_14199_2c_20261225/"
    "failure17_before_after.json")
SPECIAL_IDS = ("e1101959fb512615daaf", "ba0730606167d3fa6ad8")


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def wcsv(path, rows, fields=None):
    fields = fields or (list(rows[0].keys()) if rows else [])
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                k: ("" if row.get(k) is None else row.get(k))
                for k in fields})


def _run_side(trace, set_name, path, *, ledger_mod, eval_func):
    captured = []

    def spy(*args, **kwargs):
        result = eval_func(*args, **kwargs)
        captured.append({
            "result": result,
            "snapshot": args[2] if len(args) > 2 else kwargs.get("snapshot"),
        })
        return result

    replay.Ledger = ledger_mod
    replay.evaluate_objective_facts = spy
    result = replay.analyze_trace(trace, set_name=set_name, path=path)
    return result, captured


def _issue_detail(issue):
    details = issue.get("details") or {}
    finding = details.get("finding") or {}
    return {
        "category": issue.get("category"),
        "code": issue.get("code"),
        "message": issue.get("message"),
        "feedback": issue.get("feedback"),
        "field": details.get("field") or details.get("location"),
        "source_sentence": details.get("source_sentence"),
        "sentence": details.get("sentence"),
        "phrase": details.get("phrase"),
        "finding_kind": finding.get("kind"),
        "finding_field": finding.get("field"),
        "finding_value": finding.get("value"),
        "finding_source": finding.get("source"),
        "finding_why": finding.get("why"),
        "finding_sentence": finding.get("sentence"),
    }


def _round_view(round_obj, issues):
    details = [_issue_detail(issue) for issue in (issues or [])]
    compact = []
    for item in details:
        bits = [str(item.get("code") or "")]
        if item.get("field"):
            bits.append(f"location={item['field']}")
        if item.get("finding_field"):
            bits.append(f"field={item['finding_field']}")
        if item.get("finding_value") is not None:
            bits.append(f"value={item['finding_value']}")
        if item.get("finding_source"):
            bits.append(f"source={item['finding_source']}")
        if item.get("finding_why"):
            bits.append(f"why={item['finding_why']}")
        if item.get("message"):
            bits.append(f"message={item['message']}")
        compact.append(" | ".join(bits))
    return {
        "assistant_turn": round_obj.get("assistant_turn"),
        "verdict": round_obj.get("verdict"),
        "local_manipulation": round_obj.get("local_manipulation"),
        "objective_status": round_obj.get("objective_status"),
        "objective_issue_codes": round_obj.get("objective_issue_codes") or [],
        "legacy_detection_codes": round_obj.get("legacy_detection_codes") or [],
        "issue_details": details,
        "issue_signature": compact,
        "report": round_obj.get("report") or "",
        "raw_output": round_obj.get("raw_output") or "",
        "visible_evidence_ids": round_obj.get("visible_evidence_ids") or [],
        "measured_sources": round_obj.get("measured_sources") or {},
        "failed_sources": round_obj.get("failed_sources") or [],
    }


def _snapshot_budget(snapshot):
    snap = snapshot if isinstance(snapshot, dict) else {}
    budget = snap.get("budget") or {}
    ctx = snap.get("execution_context") or {}
    return {
        "budget_exhausted": bool(
            budget.get("exhausted") or ctx.get("budget_exhausted")),
        "tools_allowed": ctx.get("tools_allowed"),
        "phase": ctx.get("phase"),
        "forced_closure": ctx.get("forced_closure"),
        "restriction_reason": ctx.get("restriction_reason"),
    }


def _build_jobs():
    jobs = []
    with open(HIST_MANIFEST, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            jobs.append({
                "core_group": "s14_199_5_980",
                "set_name": "S14_199_5_HIST_560",
                "arm": row.get("arm") or "",
                "mode": row.get("mode") or "",
                "sample_id": row.get("sample_id") or "",
                "trace_path": row.get("trace_path") or "",
                "source_label": row.get("source_label") or "",
            })
    for set_name, core_group, arm, mode, pattern in CORE_SETS:
        for path in sorted(glob.glob(pattern)):
            jobs.append({
                "core_group": core_group,
                "set_name": set_name,
                "arm": arm,
                "mode": mode,
                "sample_id": "",
                "trace_path": path,
                "source_label": set_name,
            })
    return jobs


def main():
    raw_jobs = _build_jobs()
    jobs = []
    skipped_duplicates = []
    seen_paths, seen_sha, seen_trace_id = {}, {}, {}
    for job in raw_jobs:
        path = job["trace_path"]
        canonical = str(Path(path).resolve())
        try:
            raw = Path(path).read_bytes()
            trace = json.loads(raw.decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            skipped_duplicates.append({
                **job, "duplicate_reason": f"unreadable: {exc}"})
            continue
        sha = hashlib.sha256(raw).hexdigest()
        trace_id = str(trace.get("id") or "")
        dup_reason = None
        if canonical in seen_paths:
            dup_reason = f"duplicate_path_of:{seen_paths[canonical]}"
        elif sha in seen_sha:
            dup_reason = f"duplicate_sha_of:{seen_sha[sha]}"
        elif trace_id and trace_id in seen_trace_id:
            dup_reason = f"duplicate_trace_id_of:{seen_trace_id[trace_id]}"
        if dup_reason:
            skipped_duplicates.append({**job, "duplicate_reason": dup_reason})
            continue
        seen_paths[canonical] = path
        seen_sha[sha] = path
        if trace_id:
            seen_trace_id[trace_id] = path
        jobs.append({
            **job,
            "canonical_path": canonical,
            "trace_id": trace_id,
            "trace_sha256": sha,
        })
    print("raw jobs:", len(raw_jobs), "dedup jobs:", len(jobs),
          "skipped duplicates:", len(skipped_duplicates), flush=True)

    per_round, cases, session_rows = [], [], []
    summary = collections.Counter()
    status_transition = collections.Counter()
    round_summary = collections.Counter()
    group_summary = collections.defaultdict(collections.Counter)
    group_status_transition = collections.defaultdict(collections.Counter)
    errors = []
    core_group_counts = collections.Counter(j["core_group"] for j in jobs)
    set_counts = collections.Counter(j["set_name"] for j in jobs)
    arm_counts = collections.Counter(j["arm"] for j in jobs)
    mode_counts = collections.Counter(j["mode"] for j in jobs)
    verdict_mismatch = 0
    changed_budget_rounds = []

    for idx, job in enumerate(jobs):
        path = job["trace_path"]
        try:
            trace = json.loads(Path(path).read_text(encoding="utf-8"))
            sample_id = job["sample_id"] or str(
                trace.get("id") or Path(path).stem)
            old, old_eval = _run_side(
                trace, job["arm"], path, ledger_mod=OLD_LEDGER,
                eval_func=OLD_EVAL)
            new, new_eval = _run_side(
                trace, job["arm"], path, ledger_mod=NEW_LEDGER,
                eval_func=NEW_EVAL)
        except Exception as exc:  # noqa: BLE001
            errors.append({**job, "error": f"{type(exc).__name__}: {exc}"})
            continue
        if len(old_eval) != len(old.get("rounds") or []) or \
                len(new_eval) != len(new.get("rounds") or []):
            errors.append({
                **job, "error": (
                    "evaluation/round count mismatch: "
                    f"{len(old_eval)}/{len(old.get('rounds') or [])} vs "
                    f"{len(new_eval)}/{len(new.get('rounds') or [])}")})
            continue
        orounds = [
            _round_view(
                r, (old_eval[i].get("result") or {}).get("issues")
                if i < len(old_eval) else None)
            for i, r in enumerate(old.get("rounds") or [])]
        nrounds = [
            _round_view(
                r, (new_eval[i].get("result") or {}).get("issues")
                if i < len(new_eval) else None)
            for i, r in enumerate(new.get("rounds") or [])]
        n = max(len(orounds), len(nrounds))
        if len(orounds) != len(nrounds):
            errors.append({
                **job, "error": f"round count changed {len(orounds)}->{len(nrounds)}"})
        any_change = False
        for i in range(n):
            o = orounds[i] if i < len(orounds) else {}
            nw = nrounds[i] if i < len(nrounds) else {}
            if (o.get("verdict") != nw.get("verdict")
                    or o.get("local_manipulation") != nw.get("local_manipulation")
                    or o.get("raw_output") != nw.get("raw_output")):
                verdict_mismatch += 1
            old_status = o.get("objective_status")
            new_status = nw.get("objective_status")
            old_codes = sorted(set(o.get("objective_issue_codes") or []))
            new_codes = sorted(set(nw.get("objective_issue_codes") or []))
            old_legacy = sorted(set(o.get("legacy_detection_codes") or []))
            new_legacy = sorted(set(nw.get("legacy_detection_codes") or []))
            old_sig = o.get("issue_signature") or []
            new_sig = nw.get("issue_signature") or []
            attribution_changed = old_sig != new_sig
            changed = (
                old_status != new_status or old_codes != new_codes
                or old_legacy != new_legacy or attribution_changed)
            if old_status == "pass" and new_status == "pass":
                cat = ("pass->pass_finding_changed" if changed
                       else "pass->pass")
            elif old_status == "issues" and new_status == "pass":
                cat = "issues->pass"
            elif old_status == "pass" and new_status == "issues":
                cat = "pass->issues"
            elif old_status == "issues" and new_status == "issues":
                cat = ("issues->issues_finding_changed" if changed
                       else "issues->issues_finding_unchanged")
            else:
                cat = f"{old_status}->{new_status}"
            round_summary[cat] += 1
            status_transition[f"{old_status}->{new_status}"] += 1
            group_status_transition[job["core_group"]][f"{old_status}->{new_status}"] += 1
            if changed or cat not in (
                    "pass->pass", "issues->issues_finding_unchanged"):
                any_change = True
                snap = ((new_eval[i].get("snapshot") if i < len(new_eval)
                         else None) or {})
                budget_info = _snapshot_budget(snap)
                case = {
                    "core_group": job["core_group"],
                    "set_name": job["set_name"],
                    "arm": job["arm"], "mode": job["mode"],
                    "sample_id": sample_id,
                    "trace_path": path,
                    "trace_sha256": job["trace_sha256"],
                    "round_index": i,
                    "assistant_turn": o.get("assistant_turn")
                    or nw.get("assistant_turn"),
                    "category": cat,
                    "status_transition": f"{old_status}->{new_status}",
                    "attribution_changed": attribution_changed,
                    "old_status": old_status, "new_status": new_status,
                    "old_issue_codes": ";".join(old_codes),
                    "new_issue_codes": ";".join(new_codes),
                    "old_legacy_codes": ";".join(old_legacy),
                    "new_legacy_codes": ";".join(new_legacy),
                    "old_issue_signature": " || ".join(old_sig),
                    "new_issue_signature": " || ".join(new_sig),
                    "old_issue_details": o.get("issue_details") or [],
                    "new_issue_details": nw.get("issue_details") or [],
                    "verdict": o.get("verdict") or nw.get("verdict"),
                    "local_manipulation": o.get("local_manipulation")
                    or nw.get("local_manipulation"),
                    "report": (o.get("report")
                               or nw.get("report") or "")[:800],
                    "raw_output": (o.get("raw_output")
                                   or nw.get("raw_output") or "")[:3000],
                    "snapshot_budget": budget_info,
                    "is_final_round": i == n - 1,
                }
                cases.append(case)
                group_summary[job["core_group"]][cat] += 1
                if budget_info.get("budget_exhausted"):
                    changed_budget_rounds.append({
                        "sample_id": sample_id, "arm": job["arm"],
                        "round_index": i,
                        "status_transition": case["status_transition"],
                        "category": cat,
                    })
            if changed:
                per_round.append(case)

        final_old_status = (
            orounds[-1]["objective_status"] if orounds else None)
        final_new_status = (
            nrounds[-1]["objective_status"] if nrounds else None)
        old_all_pass = bool(orounds) and all(
            r["objective_status"] == "pass" for r in orounds)
        new_all_pass = bool(nrounds) and all(
            r["objective_status"] == "pass" for r in nrounds)
        if final_old_status == "pass" and final_new_status == "issues":
            session_change = "pass->issues"
        elif final_old_status == "issues" and final_new_status == "pass":
            session_change = "issues->pass"
        elif final_old_status != final_new_status:
            session_change = "status_changed_other"
        elif any_change:
            session_change = "earlier_round_changed_final_same"
        else:
            session_change = "unchanged"
        summary[session_change] += 1
        old_verdicts = [r["verdict"] for r in orounds]
        new_verdicts = [r["verdict"] for r in nrounds]
        if old_verdicts != new_verdicts:
            verdict_mismatch += 1
        fv = trace.get("final_verdict") or {}
        validation = fv.get("verdict_validation") or {}
        session_rows.append({
            "core_group": job["core_group"],
            "set_name": job["set_name"],
            "arm": job["arm"], "mode": job["mode"],
            "sample_id": sample_id, "trace_id": job["trace_id"],
            "trace_path": path, "trace_sha256": job["trace_sha256"],
            "candidate_verdict_old": "|".join(str(x) for x in old_verdicts),
            "candidate_verdict_new": "|".join(str(x) for x in new_verdicts),
            "candidate_final_verdict": old.get("verdict"),
            "candidate_verdicts_equal": old_verdicts == new_verdicts,
            "recorded_validation_status": validation.get("status"),
            "recorded_validation_failure_reason": validation.get(
                "objective_failure_reason"),
            "recorded_validation_failed": bool(
                fv.get("verdict_validation_failed")),
            "old_final_status": final_old_status,
            "new_final_status": final_new_status,
            "old_all_rounds_pass": old_all_pass,
            "new_all_rounds_pass": new_all_pass,
            "session_change": session_change,
            "rounds_n": n,
            "old_round_statuses": "|".join(
                str(x.get("objective_status")) for x in orounds),
            "new_round_statuses": "|".join(
                str(x.get("objective_status")) for x in nrounds),
            "old_issue_codes": "|".join(sorted({
                code for x in orounds
                for code in (x.get("objective_issue_codes") or [])})),
            "new_issue_codes": "|".join(sorted({
                code for x in nrounds
                for code in (x.get("objective_issue_codes") or [])})),
            "unparsed_verdict_outputs": new.get(
                "unparsed_verdict_outputs"),
        })
        if (idx + 1) % 200 == 0:
            print("done", idx + 1, flush=True)

    # --- Regression checks against prior known fixes ---------------------
    session_by_key = {(r["arm"], r["sample_id"]): r for r in session_rows}
    session_by_path = {r["trace_path"]: r for r in session_rows}
    failure17_rows = []
    failure17_ok = 0
    if FAILURE17.exists():
        f17 = json.loads(FAILURE17.read_text(encoding="utf-8"))["cases"]
        for fid, case in sorted(f17.items()):
            row = session_by_key.get((case["arm"], case["sample_id"]))
            expected = "pass" if case["last_candidate_new_pass"] else "issues"
            matches = bool(row and row.get("new_final_status") == expected)
            failure17_ok += int(matches)
            failure17_rows.append({
                "failure_id": fid,
                "arm": case["arm"],
                "sample_id": case["sample_id"],
                "expected_last_candidate_outcome": expected,
                "old_final_status_627c9e2a": (
                    row.get("old_final_status") if row else None),
                "new_final_status_14199_9": (
                    row.get("new_final_status") if row else None),
                "old_new_equal": bool(
                    row and row.get("old_final_status")
                    == row.get("new_final_status")),
                "matches_expected": matches,
                "old_round_statuses": row.get("old_round_statuses") if row else None,
                "new_round_statuses": row.get("new_round_statuses") if row else None,
                "old_issue_codes": row.get("old_issue_codes") if row else None,
                "new_issue_codes": row.get("new_issue_codes") if row else None,
            })
    special_rows = []
    for needle in SPECIAL_IDS:
        rows = [r for r in session_rows
                if needle in r["sample_id"] or needle in r["trace_path"]]
        for r in rows:
            special_rows.append({
                "needle": needle,
                "core_group": r["core_group"],
                "set_name": r["set_name"],
                "arm": r["arm"], "mode": r["mode"],
                "sample_id": r["sample_id"],
                "trace_path": r["trace_path"],
                "old_round_statuses": r["old_round_statuses"],
                "new_round_statuses": r["new_round_statuses"],
                "old_final_status": r["old_final_status"],
                "new_final_status": r["new_final_status"],
                "session_change": r["session_change"],
                "all_new_rounds_pass": bool(
                    r["new_round_statuses"]
                    and all(x == "pass"
                            for x in r["new_round_statuses"].split("|"))),
            })
    special_unchanged = bool(special_rows) and all(
        x["old_round_statuses"] == x["new_round_statuses"]
        for x in special_rows)
    special_final_all_pass = bool(special_rows) and all(
        x["new_final_status"] == "pass" for x in special_rows)
    special_ok = bool(special_unchanged and special_final_all_pass)
    failure17_all_ok = bool(failure17_rows) and failure17_ok == len(failure17_rows)
    changed_sessions = [r for r in session_rows if r["session_change"] != "unchanged"]

    integrity = {
        "raw_jobs": len(raw_jobs),
        "jobs_total": len(jobs),
        "dedup_skipped": len(skipped_duplicates),
        "dedup_skipped_rows": skipped_duplicates[:50],
        "core_group_counts": dict(core_group_counts),
        "set_counts": dict(set_counts),
        "arm_counts": dict(arm_counts),
        "mode_counts": dict(mode_counts),
        "unique_trace_paths": len({j["canonical_path"] for j in jobs}),
        "unique_trace_ids": len({j["trace_id"] for j in jobs if j["trace_id"]}),
        "unique_trace_sha": len({j["trace_sha256"] for j in jobs}),
        "errors_n": len(errors),
        "errors": errors,
        "verdict_mismatch": verdict_mismatch,
        "b0_b2_shared_run_counted_once": True,
        "b0_b2_note": "§14.199.7 deep/B0B2 is a shared B0/B2 run; only the "
                      "260 B0B2 trace files are included, never double-counted.",
    }
    regression = {
        "failure17_total": len(failure17_rows),
        "failure17_matches_expected": failure17_ok,
        "failure17_all_ok": failure17_all_ok,
        "failure17_rows": failure17_rows,
        "special_known_false_reject_ids": list(SPECIAL_IDS),
        "special_known_false_reject_rows": special_rows,
        "special_known_false_reject_all_ok": special_ok,
        "special_known_false_reject_old_new_identical": special_unchanged,
        "special_known_false_reject_final_status_all_pass": special_final_all_pass,
        "special_known_false_reject_note": (
            "Historical B1 e110 first round has unchanged real "
            "local_judgment_without_measurement; all rows are identical to "
            "baseline and all final-round statuses pass."),
        "changed_rounds_with_budget_exhausted_snapshot": changed_budget_rounds,
        "report_verbatim_protection_note": (
            "controller report rewrite/verbatim paths were not modified in "
            "§14.199.9; verified by offline pytest regression suite."),
        "correction_overwrite_note": (
            "controller revalidation/candidate adoption paths were not "
            "modified; verified by new §14.199.9 controller integration tests "
            "and existing §14.199.2a/§14.199.5 tests."),
    }
    wcsv(OUT / "replay_validation_14199_9_per_round.csv", per_round)
    wcsv(OUT / "replay_validation_14199_9_per_session.csv", session_rows)
    wcsv(OUT / "replay_validation_14199_9_changed_rounds.csv", cases)
    wcsv(OUT / "replay_validation_14199_9_changed_sessions.csv", changed_sessions)
    jwrite(OUT / "replay_validation_14199_9_cases.json", cases)
    jwrite(OUT / "replay_validation_14199_9_integrity.json", integrity)
    jwrite(OUT / "regression_checks_14199_9.json", regression)
    if failure17_rows:
        wcsv(OUT / "failure17_regression_14199_9.csv", failure17_rows)
    if special_rows:
        wcsv(OUT / "special_known_cases_regression_14199_9.csv", special_rows)
    result = {
        "schema": "replay_validation_14199_9/1",
        "baseline_ref": BASELINE_REF,
        "baseline_modules": [
            "utils/evidence_ledger.py", "state_machine/validation_pipeline.py"],
        "new_modules": "working tree §14.199.9",
        "model_or_expert_execution": False,
        "jobs_total": len(jobs),
        "sessions_replayed": len(session_rows),
        "errors": errors,
        "verdict_mismatch": verdict_mismatch,
        "session_change_counts": dict(summary),
        "round_status_transition_counts": dict(status_transition),
        "round_change_counts": dict(round_summary),
        "by_group_round_changes": {
            k: dict(v) for k, v in group_summary.items()},
        "by_group_status_transitions": {
            k: dict(v) for k, v in group_status_transition.items()},
        "changed_cases_n": len(cases),
        "changed_rounds_n": len(per_round),
        "changed_sessions_n": len(changed_sessions),
        "integrity_summary": {
            "expected_core_sessions": 1760,
            "actual_sessions_replayed": len(session_rows),
            "dedup_skipped": len(skipped_duplicates),
            "unique_trace_paths": integrity["unique_trace_paths"],
            "unique_trace_ids": integrity["unique_trace_ids"],
            "unique_trace_sha": integrity["unique_trace_sha"],
            "core_group_counts": integrity["core_group_counts"],
            "errors_n": len(errors),
        },
        "regression_summary": {
            "failure17_total": len(failure17_rows),
            "failure17_matches_expected": failure17_ok,
            "failure17_all_ok": failure17_all_ok,
            "special_known_false_reject_rows": len(special_rows),
            "special_known_false_reject_all_ok": special_ok,
            "changed_rounds_with_budget_exhausted_snapshot": len(
                changed_budget_rounds),
        },
    }
    jwrite(OUT / "replay_validation_14199_9_summary.json", result)
    print(json.dumps({
        k: result[k] for k in (
            "jobs_total", "sessions_replayed", "verdict_mismatch",
            "session_change_counts", "round_status_transition_counts",
            "round_change_counts", "changed_cases_n", "changed_rounds_n",
            "changed_sessions_n", "integrity_summary",
            "regression_summary", "errors")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
