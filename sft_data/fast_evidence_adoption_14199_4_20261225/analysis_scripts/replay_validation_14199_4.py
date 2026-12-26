#!/usr/bin/env python3
"""§14.199.4 objective-validation offline replay: 560 historical + 280 new.

Compares the pre-fix Ledger (e7e47024) with the §14.199.4 working tree on the
same stored traces and model outputs.  No model/expert/GPU execution and no
controller rerun.  It reports every pass/issue transition so new false rejects
or false passes can be inspected individually.
"""
from __future__ import annotations

import collections
import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
OUT = ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis"
sys.path.insert(0, str(ROOT))

import scripts.replay_validation_pipeline_14189 as replay  # noqa: E402

# Load the pre-fix Ledger from the §14.199.3 commit.
src = subprocess.check_output(
    ["git", "show", "e7e47024:utils/evidence_ledger.py"], cwd=str(ROOT),
    text=True)
tmp = tempfile.mktemp(suffix="_old_ledger_14199_4.py")
Path(tmp).write_text(src, encoding="utf-8")
spec = importlib.util.spec_from_file_location("old_evidence_ledger_14199_4", tmp)
old_mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = old_mod
spec.loader.exec_module(old_mod)
NEW_LEDGER = replay.Ledger
OLD_LEDGER = old_mod.Ledger

HIST_MANIFEST = (
    ROOT / "sft_data/controller_protocol_cleanup_14199_2c_20261225/"
    "replay560_manifest.csv")
NEW_SETS = [
    ("A2_14199_3", str(ROOT / "sft_data/full_regression_14199_3_20261225/fast/A2/*/traces/*.json")),
    ("B2_14199_3", str(ROOT / "sft_data/full_regression_14199_3_20261225/deep/B2/*/traces/*.json")),
]


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def wcsv(path, rows, fields=None):
    fields = fields or (list(rows[0].keys()) if rows else [])
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k))
                        for k in fields})


def replay_both(trace, set_name, path):
    replay.Ledger = OLD_LEDGER
    old = replay.analyze_trace(trace, set_name=set_name, path=path)
    replay.Ledger = NEW_LEDGER
    new = replay.analyze_trace(trace, set_name=set_name, path=path)
    return old, new


def round_view(rounds):
    out = []
    for r in rounds:
        out.append({
            "assistant_turn": r.get("assistant_turn"),
            "verdict": r.get("verdict"),
            "objective_status": r.get("objective_status"),
            "objective_issue_codes": r.get("objective_issue_codes") or [],
            "legacy_detection_codes": r.get("legacy_detection_codes") or [],
            "new_issue_codes": r.get("new_issue_codes") or [],
            "raw_output": r.get("raw_output") or "",
            "report": r.get("report") or "",
        })
    return out


def main():
    jobs = []
    with open(HIST_MANIFEST, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            jobs.append({
                "group": "historical_560", "arm": row.get("arm") or "",
                "mode": row.get("mode") or "", "sample_id": row.get("sample_id") or "",
                "trace_path": row.get("trace_path") or "",
            })
    import glob
    for set_name, pattern in NEW_SETS:
        for p in sorted(glob.glob(pattern)):
            arm = "A2" if set_name.startswith("A2") else "B2"
            mode = "fast" if arm == "A2" else "deep"
            jobs.append({
                "group": "new_280", "arm": arm, "mode": mode,
                "sample_id": "", "trace_path": p,
            })
    print("traces to replay:", len(jobs), flush=True)
    per_round, cases, session_rows = [], [], []
    summary = collections.Counter()
    group_summary = collections.defaultdict(collections.Counter)
    round_summary = collections.Counter()
    errors = []
    for idx, job in enumerate(jobs):
        path = job["trace_path"]
        try:
            trace = json.loads(Path(path).read_text(encoding="utf-8"))
            sample_id = job["sample_id"] or str(trace.get("id") or Path(path).stem)
            old, new = replay_both(trace, job["arm"], path)
        except Exception as exc:  # noqa: BLE001
            errors.append({**job, "error": f"{type(exc).__name__}: {exc}"})
            continue
        orounds = round_view(old.get("rounds") or [])
        nrounds = round_view(new.get("rounds") or [])
        n = max(len(orounds), len(nrounds))
        any_change = False
        final_old_status = orounds[-1]["objective_status"] if orounds else None
        final_new_status = nrounds[-1]["objective_status"] if nrounds else None
        for i in range(n):
            o = orounds[i] if i < len(orounds) else {}
            nw = nrounds[i] if i < len(nrounds) else {}
            old_status = o.get("objective_status")
            new_status = nw.get("objective_status")
            old_codes = sorted(set(o.get("objective_issue_codes") or []))
            new_codes = sorted(set(nw.get("objective_issue_codes") or []))
            old_legacy = sorted(set(o.get("legacy_detection_codes") or []))
            new_legacy = sorted(set(nw.get("legacy_detection_codes") or []))
            changed = (
                old_status != new_status or old_codes != new_codes
                or old_legacy != new_legacy)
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
                    "assistant_turn": o.get("assistant_turn") or nw.get("assistant_turn"),
                    "category": cat,
                    "old_status": old_status, "new_status": new_status,
                    "old_issue_codes": ";".join(old_codes),
                    "new_issue_codes": ";".join(new_codes),
                    "old_legacy_codes": ";".join(old_legacy),
                    "new_legacy_codes": ";".join(new_legacy),
                    "verdict": o.get("verdict") or nw.get("verdict"),
                    "report": (o.get("report") or nw.get("report") or "")[:500],
                    "raw_output": (o.get("raw_output") or nw.get("raw_output") or "")[:2000],
                    "is_final_round": i == n - 1,
                }
                cases.append(case)
                group_summary[job["group"]][cat] += 1
            if changed:
                per_round.append(case)
        session_change = "unchanged"
        if final_old_status == "pass" and final_new_status == "issues":
            session_change = "pass->issues"
        elif final_old_status == "issues" and final_new_status == "pass":
            session_change = "issues->pass"
        elif final_old_status != final_new_status:
            session_change = "status_changed_other"
        elif any_change:
            session_change = "earlier_round_changed_final_same"
        summary[session_change] += 1
        session_rows.append({
            "group": job["group"], "arm": job["arm"], "mode": job["mode"],
            "sample_id": sample_id, "trace_path": path,
            "old_final_status": final_old_status,
            "new_final_status": final_new_status,
            "session_change": session_change,
            "rounds_n": n,
            "old_round_statuses": "|".join(str(x.get("objective_status")) for x in orounds),
            "new_round_statuses": "|".join(str(x.get("objective_status")) for x in nrounds),
        })
        if (idx + 1) % 50 == 0:
            print("done", idx + 1, flush=True)
    result = {
        "schema": "replay_validation_14199_4/1",
        "baseline_ledger_commit": "e7e47024",
        "new_ledger": "working tree §14.199.4",
        "jobs_total": len(jobs),
        "errors": errors,
        "session_change_counts": dict(summary),
        "round_change_counts": dict(round_summary),
        "by_group_round_changes": {k: dict(v) for k, v in group_summary.items()},
        "changed_cases_n": len(cases),
    }
    wcsv(OUT / "replay_validation_14199_4_per_round.csv", per_round)
    wcsv(OUT / "replay_validation_14199_4_per_session.csv", session_rows)
    jwrite(OUT / "replay_validation_14199_4_cases.json", cases)
    jwrite(OUT / "replay_validation_14199_4_summary.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
