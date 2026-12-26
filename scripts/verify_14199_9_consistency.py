#!/usr/bin/env python3
"""Consistency checks for §14.199.9 deliverables and documented numbers."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP9 = ROOT / "sft_data/final_validation_fixes_14199_9_20261226"
OUT = EXP9 / "analysis"


def jload(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    checks = []

    def check(name, condition, detail=""):
        checks.append({"check": name, "passed": bool(condition),
                       "detail": str(detail)[:400]})

    required = [
        EXP9 / "REPORT_14199_9.md",
        OUT / "minimal_repro_positive_negative_14199_9.json",
        OUT / "deep8_rounds_before_after_14199_9.json",
        OUT / "deep8_rounds_before_after_14199_9.csv",
        OUT / "deep8_rounds_before_after_summary_14199_9.json",
        OUT / "replay_validation_14199_9_summary.json",
        OUT / "replay_validation_14199_9_integrity.json",
        OUT / "replay_validation_14199_9_cases.json",
        OUT / "replay_validation_14199_9_per_round.csv",
        OUT / "replay_validation_14199_9_per_session.csv",
        OUT / "replay_validation_14199_9_changed_rounds.csv",
        OUT / "replay_validation_14199_9_changed_sessions.csv",
        OUT / "changed_cases_review_14199_9.csv",
        OUT / "changed_cases_review_summary_14199_9.json",
        OUT / "feedback_action_permission_comparison_14199_9.json",
        OUT / "feedback_action_permission_comparison_14199_9.md",
        OUT / "failure17_regression_14199_9.csv",
        OUT / "special_known_cases_regression_14199_9.csv",
        OUT / "test_results_14199_9.json",
        OUT / "targeted_pytest_14199_9.log",
        OUT / "full_pytest_14199_9.log",
        OUT / "py_compile_14199_9.json",
    ]
    for p in required:
        check(f"exists:{p.relative_to(ROOT)}", p.exists() and p.stat().st_size > 0)

    minimal = jload(OUT / "minimal_repro_positive_negative_14199_9.json")
    check("minimal_all_new_passed", minimal.get("all_new_passed") is True)
    mi = {x.get("issue_id") or "+".join(x.get("issue_ids")): x
          for x in minimal["issues"]}
    check("minimal_01_all", mi["KI-14199.8-01"]["all_new_passed"] is True)
    check("minimal_02_03_all",
          mi["KI-14199.8-02+KI-14199.8-03"]["all_new_passed"] is True)
    check("minimal_04_all", mi["KI-14199.8-04"]["all_new_passed"] is True)
    check("minimal_05_all", mi["KI-14199.8-05"]["all_new_passed"] is True)
    check("minimal_06_preserved", mi["KI-14199.8-06"]["preserved"] is True)
    i01 = mi["KI-14199.8-01"]["counts"]
    check("minimal_01_counts",
          i01 == {"allowed_total": 19, "allowed_old_pass": 11,
                  "allowed_new_pass": 19, "rejected_total": 21,
                  "rejected_old_pass": 17, "rejected_new_pass": 21,
                  "historical_total": 4,
                  "historical_old_false_positive": 4,
                  "historical_new_false_positive": 0},
          i01)

    deep8 = jload(OUT / "deep8_rounds_before_after_summary_14199_9.json")
    check("deep8_8_cases", len(deep8["cases"]) == 8)
    check("deep8_all_expected", deep8["all_expected_checks_passed"] is True)
    by_sid = {c["sample_id"]: c for c in deep8["cases"]}
    for sid in ("cd2cc0a2ca486160ad87", "310b6dc725250979af48",
                "e2928dc7d2111dc478cd", "67b90ce369425e70dd01",
                "3f2d77518d747525baf6", "b82d43efc82e42278891",
                "6536ada654766bb961b3", "aa47004b12ee417c71d1"):
        check(f"deep8_present:{sid}", sid in by_sid)
    check("deep8_cd2c_final_pass",
          by_sid["cd2cc0a2ca486160ad87"]["expected_check"][
              "offline_final_candidate_pass"] is True)
    check("deep8_310b_final_pass_and_true_error",
          by_sid["310b6dc725250979af48"]["expected_check"][
              "offline_final_candidate_pass"] is True
          and by_sid["310b6dc725250979af48"]["expected_check"][
              "initial_true_error_retained"] is True)
    check("deep8_6536_aa470_still_detected",
          all(by_sid[s]["expected_check"]["final_candidate_still_issues"]
              and by_sid[s]["expected_check"]["new_all_located"]
              for s in ("6536ada654766bb961b3", "aa47004b12ee417c71d1")))
    check("deep8_rounds_27",
          sum(len(c["rounds"]) for c in deep8["cases"]) == 27)

    replay = jload(OUT / "replay_validation_14199_9_summary.json")
    integ = jload(OUT / "replay_validation_14199_9_integrity.json")
    check("replay_sessions_1760", replay["sessions_replayed"] == 1760)
    check("replay_jobs_1760", replay["jobs_total"] == 1760)
    check("replay_integrity_unique",
          integ["unique_trace_paths"] == 1760
          and integ["unique_trace_ids"] == 1760
          and integ["unique_trace_sha"] == 1760
          and integ["dedup_skipped"] == 0)
    check("replay_errors_0", len(replay.get("errors") or []) == 0)
    check("replay_verdict_mismatch_0", replay["verdict_mismatch"] == 0)
    st = replay["round_status_transition_counts"]
    rc = replay["round_change_counts"]
    check("replay_transition_counts",
          st == {"pass->pass": 3090, "issues->issues": 328,
                 "issues->pass": 32}
          and st.get("pass->issues", 0) == 0,
          st)
    check("replay_change_counts",
          rc == {"pass->pass": 3090,
                 "issues->issues_finding_unchanged": 228,
                 "issues->issues_finding_changed": 100, "issues->pass": 32},
          rc)
    check("replay_changed_132_89",
          replay["changed_rounds_n"] == 132
          and replay["changed_sessions_n"] == 89)
    per_session = list(csv.DictReader(open(
        OUT / "replay_validation_14199_9_per_session.csv", encoding="utf-8")))
    check("replay_session_csv_1760", len(per_session) == 1760)
    changed_sessions = list(csv.DictReader(open(
        OUT / "replay_validation_14199_9_changed_sessions.csv",
        encoding="utf-8")))
    check("replay_changed_session_csv_89", len(changed_sessions) == 89)
    review = jload(OUT / "changed_cases_review_summary_14199_9.json")
    check("review_total_132",
          review["total_changed_rounds"] == 132
          and review["total_changed_sessions"] == 89
          and sum(review["classification_counts"].values()) == 132)
    check("review_no_new_pass_to_issues",
          review["new_pass_to_issues_n"] == 0
          and review["classification_counts"].get(
              "UNCLASSIFIED_NEW_REJECT", 0) == 0)
    changed_review = list(csv.DictReader(open(
        OUT / "changed_cases_review_14199_9.csv", encoding="utf-8")))
    check("review_csv_132", len(changed_review) == 132)
    regression = jload(OUT / "regression_checks_14199_9.json")
    check("failure17_17_17",
          regression["failure17_total"] == 17
          and regression["failure17_matches_expected"] == 17
          and regression["failure17_all_ok"] is True)
    check("special_known_ok",
          regression["special_known_false_reject_all_ok"] is True
          and regression["special_known_false_reject_old_new_identical"] is True)
    check("budget_changed_rounds_0",
          len(regression[
              "changed_rounds_with_budget_exhausted_snapshot"]) == 0)

    tests = jload(OUT / "test_results_14199_9.json")
    check("pytest_counts",
          tests["targeted"]["passed"] == 60
          and tests["full_cpu_only"]["passed"] == 2411
          and tests["full_cpu_only"]["skipped"] == 6)
    pcl = jload(OUT / "py_compile_14199_9.json")
    check("py_compile_all", pcl.get("all_ok") is True)

    fb = jload(OUT / "feedback_action_permission_comparison_14199_9.json")
    check("feedback_normal_after",
          fb["scenarios"]["normal_last_check_with_certainty_merge"][
              "after_current_controller"]["passed"] is True
          and fb["scenarios"]["normal_last_check_with_certainty_merge"][
              "after_current_controller"]["contradictory"] is False)
    check("feedback_rewrite_only_after",
          fb["scenarios"]["rewrite_only_last_check_with_certainty_merge"][
              "after_current_controller"]["passed"] is True)
    check("feedback_old_reproduced",
          fb["scenarios"]["normal_last_check_with_certainty_merge"][
              "before_from_stored_trace"]["contradiction"] is True)

    report = (EXP9 / "REPORT_14199_9.md").read_text(encoding="utf-8")
    for token in ("KI-14199.8-01", "KI-14199.8-05", "KI-14199.8-06",
                  "1760", "2411 passed", "cd2cc0a2ca486160ad87",
                  "310b6dc725250979af48", "6536ada654766bb961b3",
                  "aa47004b12ee417c71d1", "无新增误拒", "真实模型验证建议"):
        check(f"report_contains:{token}", token in report)
    check("report_no_placeholder", "见 minimal JSON…" not in report)
    # Docs mention §14.199.9 and preserve historical issue numbers.
    for doc in ("plan.md", "KNOWN_ISSUES.md", "CONTROLLER_AUDIT.md",
                "claude_operation_log.md"):
        text = (ROOT / doc).read_text(encoding="utf-8")
        check(f"doc_updated:{doc}", "§14.199.9" in text)
    known = (ROOT / "KNOWN_ISSUES.md").read_text(encoding="utf-8")
    check("known_issue_numbers_preserved",
          all(f"KI-14199.8-0{i}" in known for i in range(1, 7)))
    # analysis scripts copy check (exclude test file to avoid pytest dup).
    script_dir = EXP9 / "analysis_scripts"
    for name in ("reproduce_deep8_validator_issues_14199_9.py",
                 "replay_deep8_cases_14199_9.py",
                 "replay_validation_14199_9.py",
                 "review_replay_changes_14199_9.py",
                 "build_feedback_comparison_14199_9.py",
                 "write_report_14199_9.py",
                 "verify_14199_9_consistency.py"):
        check(f"analysis_script:{name}",
              (script_dir / name).exists())
    check("analysis_scripts_no_test_file",
          not (script_dir / "test_validator_fixes_14199_9.py").exists())
    result = {
        "schema": "consistency_verification_14199_9/1",
        "checks_total": len(checks),
        "checks_passed": sum(1 for x in checks if x["passed"]),
        "all_passed": all(x["passed"] for x in checks),
        "checks": checks,
    }
    (OUT / "consistency_verification_14199_9.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    print(json.dumps({
        "checks_total": result["checks_total"],
        "checks_passed": result["checks_passed"],
        "all_passed": result["all_passed"],
        "failed": [x for x in checks if not x["passed"]],
    }, ensure_ascii=False, indent=1))
    if not result["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
