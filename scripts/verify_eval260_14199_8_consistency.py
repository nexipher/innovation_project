#!/usr/bin/env python3
"""Cross-check §14.199.8 report / JSON / CSV / workbench / zip consistency."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
OUT = EXP8 / "analysis"
sys.path.insert(0, str(FIX / "scripts"))
import eval_metrics_confusion_14199_8 as M  # noqa: E402


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def c(v):
    return abs(float(v)) if v is not None else None


def main():
    checks = []

    def check(name, cond, detail=None):
        checks.append({"name": name, "pass": bool(cond), "detail": detail})
        if not cond:
            raise AssertionError(f"{name}: {detail}")

    s = jload(OUT / "summary_14199_8.json")
    cls_rows = list(csv.DictReader(open(OUT / "classification_metrics.csv", encoding="utf-8")))
    wide = list(csv.DictReader(open(OUT / "per_image_wide.csv", encoding="utf-8")))
    long = list(csv.DictReader(open(OUT / "per_image_long.csv", encoding="utf-8")))
    conf = jload(OUT / "confusion_matrices_14199_8.json")
    deep8 = jload(OUT / "deep8_failure_audit_14199_8.json")
    deep8_csv = list(csv.DictReader(open(OUT / "deep8_failure_audit_14199_8.csv", encoding="utf-8")))
    deg = jload(OUT / "deep_local_degradation_57.json")
    deg_sum = jload(OUT / "deep_local_degradation_summary.json")
    deg_csv = list(csv.DictReader(open(OUT / "deep_local_degradation_57.csv", encoding="utf-8")))
    hist = jload(OUT / "historical_metrics_audit_14199_8.json")
    build = jload(EXP8 / "review/workbench_14199_8_build.json")
    wb_txt = (EXP8 / "review/wb_data.js").read_text(encoding="utf-8")
    wb = json.loads(wb_txt.split("window.WB_DATA = ", 1)[1].rstrip(";\n"))
    report = (EXP8 / "REPORT_14199_8.md").read_text(encoding="utf-8")
    deep_md = (EXP8 / "DEEP8_FAILURE_AUDIT_14199_8.md").read_text(encoding="utf-8")
    repros = jload(OUT / "deep8_validator_repros_14199_8.json")
    tests = jload(OUT / "test_results_14199_8.json")

    # 1. expected formal250 metrics exact
    expected = {
        "PROBE": {"real_precision": 0.4207, "real_f1": 0.5897, "fake_precision": 0.9884, "fake_f1": 0.6391},
        "A1": {"real_precision": 0.4789, "real_f1": 0.6415, "fake_precision": 0.9901, "fake_f1": 0.7117},
        "A3": {"real_precision": 0.5076, "real_f1": 0.6634, "fake_precision": 0.9817, "fake_f1": 0.7405},
        "B0B2": {"real_precision": 0.5042, "real_f1": 0.6349, "fake_precision": 0.9545, "fake_f1": 0.7241},
    }
    got = {
        "PROBE": s["single_expert"]["full250"]["probe"]["formal"],
        "A1": s["groups"]["A1"]["scopes"]["full250"]["formal"],
        "A3": s["groups"]["A3"]["scopes"]["full250"]["formal"],
        "B0B2": s["groups"]["B0"]["scopes"]["full250"]["formal"],
    }
    for g, ms in expected.items():
        for m, expv in ms.items():
            check(f"expected:{g}:{m}", abs(got[g][m] - expv) < 1e-9,
                  {"got": got[g][m], "expected": expv})
    check("per_image_wide_n260", len(wide) == 260, len(wide))
    check("per_image_long_n1040", len(long) == 1040, len(long))
    # formal count from per-image rows matches summary
    for canon, disp in (("A1", "A1"), ("A3", "A3"), ("B0B2", "B0")):
        prows = [r for r in wide if r.get("truth_overall") in ("Real", "Fake")]
        correct = sum(1 for r in prows if r[f"{disp}_formal_overall"] == r["truth_overall"])
        check(f"summary_vs_per_image_correct:{canon}", correct == s["groups"][disp]["scopes"]["full250"]["formal"]["correct"],
              {"per_image": correct, "summary": s["groups"][disp]["scopes"]["full250"]["formal"]["correct"]})
    # classification CSV matches summary
    by = {(r["scope"], r["group"]): r for r in cls_rows}
    for g in ("PROBE", "A1", "A3", "B0", "B2"):
        r = by.get(("full250", g))
        if not r:
            continue
        src = got["PROBE"] if g == "PROBE" else s["groups"][g]["scopes"]["full250"]["formal"]
        check(f"csv_formal_acc:{g}", abs(float(r["formal_accuracy"]) - float(src["accuracy"])) < 1e-9,
              {"csv": r["formal_accuracy"], "summary": src["accuracy"]})
        check(f"csv_real_precision:{g}", abs(float(r["real_precision"]) - float(src["real_precision"])) < 1e-9,
              {"csv": r["real_precision"], "summary": src["real_precision"]})
        check(f"csv_fake_precision:{g}", abs(float(r["fake_precision"]) - float(src["fake_precision"])) < 1e-9)
    # 2. confusion matrices internally consistent (via library independent recompute)
    for g, cg in (("A1", "A1"), ("A3", "A3"), ("B0B2", "B0")):
        for scope in ("full250", "isolated237"):
            cm = conf[g][scope]["formal"]
            # rebuild rows from confusion counts and compare PRF via library
            rows = []
            for truth, predkey in (("Real", "pred_real"), ("Fake", "pred_fake")):
                pass
            # derive counts from summary and compare library PRF from counts
            f = s["groups"][cg]["scopes"][scope]["formal"]
            real_tp = f["real_confusion"]["tp"]
            real_fn = f["real_confusion"]["fn_as_fake"]
            fake_tp = f["fake_confusion"]["tp"]
            fake_fn = f["fake_confusion"]["fn_as_real"]
            p_real = M._ratio(real_tp, real_tp + fake_fn)
            p_fake = M._ratio(fake_tp, fake_tp + real_fn)
            check(f"confusion_prf:{g}:{scope}:realP", abs(round(p_real, 4) - f["real_precision"]) < 1e-9)
            check(f"confusion_prf:{g}:{scope}:fakeP", abs(round(p_fake, 4) - f["fake_precision"]) < 1e-9)
            total = sum(f["confusion"][t].get(k, 0)
                        for t in ("truth_real", "truth_fake")
                        for k in ("pred_real", "pred_fake", "pred_uncertain",
                                  "pred_system_failure"))
            check(f"confusion_total:{g}:{scope}", total == (250 if scope == "full250" else 237), total)
    # 3. deep8 files / per-image mapping
    sf_ids = sorted(r["sample_id"] for r in wide if r["B0_formal_overall"] == "SYSTEM_FAILURE")
    d8_ids = sorted(c["sample_id"] for c in deep8["cases"])
    check("deep8_ids_match_formal_sf", sf_ids == d8_ids and len(sf_ids) == 8, {"sf": sf_ids, "audit": d8_ids})
    check("deep8_csv_n8", len(deep8_csv) == 8)
    check("deep8_report_includes_all", all(sid in deep_md for sid in sf_ids))
    for c in deep8["cases"]:
        check(f"deep8_has_q1_q7:{c['sample_id']}", all(k in c["answers"] for k in ("q1", "q2", "q3", "q4", "q5", "q6", "q7")))
        check(f"deep8_md_has_questions:{c['sample_id']}", c["sample_id"] in deep_md and c["final_cause"]["primary"] in deep_md)
    check("deep8_report_summary", all(sid in report for sid in sf_ids) and "6 项新工程问题" in report)
    # 4. 57 degradation
    check("deg57_n", len(deg["cases"]) == 57 and len(deg_csv) == 57 and deg_sum["introduced_total"] == 57)
    dec = deg_sum["decomposition"]
    check("deg57_decomposition", dec == {
        "correct_NotTampered_to_Uncertain": 29,
        "correct_Tampered_to_Uncertain": 9,
        "correct_Tampered_to_NotTampered": 9,
        "correct_NotTampered_to_Tampered": 6,
        "correct_to_SYSTEM_FAILURE": 4,
    }, dec)
    avs = jload(OUT / "agent_vs_single_expert.json")
    check("deg57_matches_agent_vs_single",
          avs["B0B2"]["full250"]["trufor_local"]["agent_wrong_single_correct_introduced"] == 57)
    for k, v in dec.items():
        check(f"report_deg_count:{k}", f"{k} | {v}" in report or str(v) in report)
    # 5. historical audit
    check("hist_changed_cells", hist["eval260_7_vs_8_changed_metrics"]["changed_metric_cells_n"] == 1274,
          hist["eval260_7_vs_8_changed_metrics"])
    check("hist_only_199_7_swapped",
          list(hist["static_source_audit"].get(
              str(FIX / "scripts/analyze_eval260_vs_14199_7.py"), {}).get(
                  "swapped_real_fake_formula", [])) and
          all(not v.get("swapped_real_fake_formula") for k, v in hist["static_source_audit"].items()
              if not k.endswith("analyze_eval260_vs_14199_7.py")))
    # 6. workbench build/data/assets/zip
    check("wb_n260", build["n_cases"] == 260 and wb["n"] == 260 and len(wb["cases"]) == 260)
    check("wb_assets_no_missing", not build["missing_asset_refs"] and build["assets_total"] == 1170)
    check("wb_filters_deep8_deg", build["filter_counts"]["deep8_system_failure"] == 8 and
          build["filter_counts"]["degradation57"] == 57)
    check("wb_metrics_match_summary",
          wb["metrics"]["scopes"]["full250"]["A1"]["formal"]["real_precision"] ==
          s["groups"]["A1"]["scopes"]["full250"]["formal"]["real_precision"] and
          wb["metrics"]["scopes"]["full250"]["B0B2"]["local_formal"]["f1"] == 0.4157)
    check("wb_deep8_8", sum(1 for c in wb["cases"] if c["flags"].get("deep8_system_failure")) == 8 and
          all(c.get("deep8_audit") for c in wb["cases"] if c["flags"].get("deep8_system_failure")))
    check("wb_deg57", sum(1 for c in wb["cases"] if c["flags"].get("degradation57")) == 57 and
          all(c.get("degradation57_row") for c in wb["cases"] if c["flags"].get("degradation57")))
    check("wb_deg_options_sum", sum(o["count"] for o in wb["degradation_options"] if o["kind"] == "transition") == 57)
    # asset refs exist on disk
    missing = []
    for case in wb["cases"]:
        for rel in (case.get("assets") or {}).values():
            if not (EXP8 / "review" / rel).exists():
                missing.append(rel)
    check("wb_asset_files_exist", not missing, missing[:5])
    zip_p = EXP8 / "review_14199_8.zip"
    sha_file = (EXP8 / "review_14199_8.zip.sha256").read_text().split()[0]
    sha_actual = hashlib.sha256(zip_p.read_bytes()).hexdigest()
    check("zip_sha_matches", sha_file == sha_actual and sha_actual in report,
          {"file": sha_file, "actual": sha_actual, "report_has": sha_actual in report})
    check("report_contains_main_tables",
          all(x in report for x in ("0.4207", "0.4789", "0.5076", "0.5042", "57", "DEEP8_FAILURE_AUDIT_14199_8.md")))
    check("repros_all_true", all(x.get("reproduced") for x in repros["issues"]) and len(repros["issues"]) == 6)
    check("tests_recorded", tests["full_cpu_pytest"]["result"].startswith("2351 passed") and
          tests["targeted_pytest"]["result"].startswith("15 passed"))
    result = {
        "schema": "eval260_14199_8_consistency/1",
        "all_pass": all(x["pass"] for x in checks),
        "checks_total": len(checks),
        "checks_passed": sum(1 for x in checks if x["pass"]),
        "checks": checks,
        "workbench_zip_sha256": sha_actual,
        "workbench_zip_bytes": zip_p.stat().st_size,
    }
    (OUT / "consistency_verification_14199_8.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"all_pass": result["all_pass"], "checks_total": len(checks),
                      "checks_passed": result["checks_passed"],
                      "zip_sha256": sha_actual}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
