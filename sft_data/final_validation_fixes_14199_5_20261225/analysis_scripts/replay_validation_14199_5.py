#!/usr/bin/env python3
"""§14.199.5 offline validation replay: 560 historical + 280 §14.199.3 + 140 A3.

Compares the §14.199.4 baseline (7d2ee34a: evidence_ledger +
validation_pipeline) with the §14.199.5 working tree on exactly the same
stored traces, model outputs and verdict-time visible evidence.  No model,
expert, GPU or controller execution; no trace mutation.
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
OUT = ROOT / "sft_data/final_validation_fixes_14199_5_20261225/analysis"
sys.path.insert(0, str(ROOT))

import scripts.replay_validation_pipeline_14189 as replay  # noqa: E402

BASELINE_REF = "7d2ee34a"
NEW_LEDGER = replay.Ledger
NEW_EVAL = replay.evaluate_objective_facts


def _load_git_module(rel_path: str, module_name: str):
    src = subprocess.check_output(
        ["git", "show", f"{BASELINE_REF}:{rel_path}"], cwd=str(ROOT),
        text=True)
    tmp = tempfile.mktemp(suffix="_old_14199_5.py")
    Path(tmp).write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(module_name, tmp)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


OLD_LEDGER_MOD = _load_git_module(
    "utils/evidence_ledger.py", "old_evidence_ledger_14199_5")
OLD_PIPELINE_MOD = _load_git_module(
    "state_machine/validation_pipeline.py", "old_validation_pipeline_14199_5")
OLD_LEDGER = OLD_LEDGER_MOD.Ledger
OLD_EVAL = OLD_PIPELINE_MOD.evaluate_objective_facts

HIST_MANIFEST = (
    ROOT / "sft_data/controller_protocol_cleanup_14199_2c_20261225/"
    "replay560_manifest.csv")
NEW_SAFE_SETS = [
    ("A2_14199_3", "A2", "fast",
     str(ROOT / "sft_data/full_regression_14199_3_20261225/fast/A2/*/traces/*.json")),
    ("B2_14199_3", "B2", "deep",
     str(ROOT / "sft_data/full_regression_14199_3_20261225/deep/B2/*/traces/*.json")),
    ("A3_14199_4", "A3", "fast",
     str(ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225/fast/A3/*/traces/*.json")),
]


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
        captured.append(result)
        return result

    replay.Ledger = ledger_mod
    replay.evaluate_objective_facts = spy
    result = replay.analyze_trace(trace, set_name=set_name, path=path)
    return result, captured


def _issue_detail(issue):
    finding = (issue.get("details") or {}).get("finding") or {}
    return {
        "category": issue.get("category"),
        "code": issue.get("code"),
        "message": issue.get("message"),
        "feedback": issue.get("feedback"),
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
        if item.get("finding_field"):
            bits.append(f"field={item['finding_field']}")
        if item.get("finding_value") is not None:
            bits.append(f"value={item['finding_value']}")
        if item.get("finding_source"):
            bits.append(f"source={item['finding_source']}")
        if item.get("finding_why"):
            bits.append(f"why={item['finding_why']}")
        compact.append(" | ".join(bits))
    return {
        "assistant_turn": round_obj.get("assistant_turn"),
        "verdict": round_obj.get("verdict"),
        "local_manipulation": round_obj.get("local_manipulation"),
        "objective_status": round_obj.get("objective_status"),
        "objective_issue_codes": round_obj.get("objective_issue_codes") or [],
        "legacy_detection_codes": round_obj.get("legacy_detection_codes") or [],
        "new_issue_codes": round_obj.get("new_issue_codes") or [],
        "issue_details": details,
        "issue_signature": compact,
        "report": round_obj.get("report") or "",
        "raw_output": round_obj.get("raw_output") or "",
    }


def main():
    jobs = []
    with open(HIST_MANIFEST, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            jobs.append({
                "group": "historical_560", "arm": row.get("arm") or "",
                "mode": row.get("mode") or "",
                "sample_id": row.get("sample_id") or "",
                "trace_path": row.get("trace_path") or "",
                "source_label": row.get("source_label") or "",
            })
    for set_name, arm, mode, pattern in NEW_SAFE_SETS:
        group = ("new_280" if arm in ("A2", "B2") else "A3_140")
        for path in sorted(glob.glob(pattern)):
            jobs.append({
                "group": group, "arm": arm, "mode": mode,
                "sample_id": "", "trace_path": path, "source_label": set_name,
            })

    print("traces to replay:", len(jobs), flush=True)
    per_round, cases, session_rows = [], [], []
    summary = collections.Counter()
    group_summary = collections.defaultdict(collections.Counter)
    round_summary = collections.Counter()
    errors = []
    integrity = {
        "jobs_total": len(jobs),
        "group_counts": dict(collections.Counter(j["group"] for j in jobs)),
        "arm_counts": dict(collections.Counter(j["arm"] for j in jobs)),
        "mode_counts": dict(collections.Counter(j["mode"] for j in jobs)),
    }
    path_counts = collections.Counter(j["trace_path"] for j in jobs)
    integrity["duplicate_trace_paths"] = {
        path: n for path, n in path_counts.items() if n > 1}
    seen_trace_ids = collections.Counter()
    seen_sample_ids = collections.defaultdict(collections.Counter)
    seen_image_paths = collections.defaultdict(collections.Counter)
    seen_sha = collections.Counter()
    verdict_mismatch = 0
    failed_candidate_parse = 0

    for idx, job in enumerate(jobs):
        path = job["trace_path"]
        try:
            trace = json.loads(Path(path).read_text(encoding="utf-8"))
            sample_id = job["sample_id"] or str(
                trace.get("id") or Path(path).stem)
            trace_id = str(trace.get("id") or "")
            image_path = str(trace.get("image_path") or "")
            sha = hashlib.sha256(
                Path(path).read_bytes()).hexdigest()
            seen_trace_ids[trace_id] += 1
            seen_sample_ids[(job["group"], job["arm"])][sample_id] += 1
            if image_path:
                seen_image_paths[(job["group"], job["arm"])][image_path] += 1
            seen_sha[sha] += 1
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
                r, (old_eval[i].get("issues") if i < len(old_eval) else None))
            for i, r in enumerate(old.get("rounds") or [])]
        nrounds = [
            _round_view(
                r, (new_eval[i].get("issues") if i < len(new_eval) else None))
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
            if old_status == "pass" and new_status == "issues":
                cat = "pass->issues"
            elif old_status == "issues" and new_status == "pass":
                cat = "issues->pass"
            elif old_status == new_status and not changed:
                cat = "unchanged"
            else:
                cat = "changed_same_status"
            round_summary[cat] += 1
            if changed or cat != "unchanged":
                any_change = True
                case = {
                    "group": job["group"], "arm": job["arm"],
                    "mode": job["mode"], "sample_id": sample_id,
                    "trace_path": path, "round_index": i,
                    "assistant_turn": o.get("assistant_turn")
                    or nw.get("assistant_turn"),
                    "category": cat,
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
                    "is_final_round": i == n - 1,
                }
                cases.append(case)
                group_summary[job["group"]][cat] += 1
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
            "group": job["group"], "arm": job["arm"], "mode": job["mode"],
            "sample_id": sample_id, "trace_id": trace_id,
            "trace_path": path,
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
        if (idx + 1) % 100 == 0:
            print("done", idx + 1, flush=True)

    integrity.update({
        "errors_n": len(errors),
        "errors": errors,
        "unique_trace_paths": len(path_counts),
        "unique_trace_ids": len(seen_trace_ids),
        "trace_id_duplicate_counts": {
            k: v for k, v in seen_trace_ids.items() if k and v > 1},
        "unique_trace_file_sha": len(seen_sha),
        "duplicate_trace_file_sha": {
            k: v for k, v in seen_sha.items() if v > 1},
        "sample_id_uniqueness_by_group_arm": {
            f"{g}/{a}": {
                "total_rows": sum(c.values()),
                "unique_sample_ids": len(c),
                "duplicates": {k: v for k, v in c.items() if v > 1},
            }
            for (g, a), c in sorted(seen_sample_ids.items())},
        "image_path_uniqueness_by_group_arm": {
            f"{g}/{a}": {
                "total_rows": sum(c.values()),
                "unique_image_paths": len(c),
                "duplicates": {k: v for k, v in c.items() if v > 1},
            }
            for (g, a), c in sorted(seen_image_paths.items())},
    })
    result = {
        "schema": "replay_validation_14199_5/1",
        "baseline_ref": BASELINE_REF,
        "baseline_modules": [
            "utils/evidence_ledger.py", "state_machine/validation_pipeline.py"],
        "new_modules": "working tree §14.199.5",
        "model_or_expert_execution": False,
        "jobs_total": len(jobs),
        "sessions_replayed": len(session_rows),
        "errors": errors,
        "verdict_mismatch": verdict_mismatch,
        "session_change_counts": dict(summary),
        "round_change_counts": dict(round_summary),
        "by_group_round_changes": {
            k: dict(v) for k, v in group_summary.items()},
        "changed_cases_n": len(cases),
        "changed_rounds_n": len(per_round),
        "integrity": integrity,
    }
    wcsv(OUT / "replay_validation_14199_5_per_round.csv", per_round)
    wcsv(OUT / "replay_validation_14199_5_per_session.csv", session_rows)
    jwrite(OUT / "replay_validation_14199_5_cases.json", cases)
    jwrite(OUT / "replay_validation_14199_5_summary.json", result)
    jwrite(OUT / "replay_validation_14199_5_integrity.json", integrity)
    print(json.dumps({
        k: result[k] for k in (
            "jobs_total", "sessions_replayed", "verdict_mismatch",
            "session_change_counts", "round_change_counts",
            "changed_cases_n", "errors")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
