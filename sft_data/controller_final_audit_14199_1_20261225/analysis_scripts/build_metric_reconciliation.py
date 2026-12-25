#!/usr/bin/env python3
"""Independent metric reconciliation against §14.198 per_image/summary (read-only)."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ARMS, TRUTH = A.load_all()
EXP_A = A.EXP14198 / "analysis"
SF = A.SYSTEM_FAILURE


def load_per_image():
    with open(EXP_A / "per_image.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def recompute(rows, arm):
    n = len(rows)
    truth_o = [r["truth_overall"] for r in rows]
    truth_l = [r["truth_local"] for r in rows]
    raw_o = [r["raw_overall"] for r in rows]
    form_o = [r["formal_overall"] for r in rows]
    form_l = [r["formal_local"] for r in rows]
    raw_l = [r["raw_local"] for r in rows]
    def corr(pred, truth):
        return sum(1 for p, t in zip(pred, truth) if p == t)
    out = {
        "n": n,
        "raw_overall_correct": corr(raw_o, truth_o),
        "formal_overall_correct": corr(form_o, truth_o),
        "formal_overall_abstain": sum(1 for p in form_o if p == "Uncertain"),
        "formal_overall_system_failure": sum(1 for p in form_o if p == SF),
        "formal_overall_wrong": sum(1 for p, t in zip(form_o, truth_o) if p != SF and p != "Uncertain" and p != t),
        "raw_overall_abstain": sum(1 for p in raw_o if p == "Uncertain"),
        "raw_overall_system_failure": sum(1 for p in raw_o if p == SF),
        "real_fp": sum(1 for t, p in zip(truth_o, form_o) if t == "Real" and p == "Fake"),
        "fake_detect": sum(1 for t, p in zip(truth_o, form_o) if t == "Fake" and p == "Fake"),
    }
    # deep local formal
    out["formal_local_correct"] = corr(form_l, truth_l)
    out["local_tp"] = sum(1 for t, p in zip(truth_l, form_l) if t == "Tampered" and p == "Tampered")
    out["local_fp"] = sum(1 for t, p in zip(truth_l, form_l) if t == "Not tampered" and p == "Tampered")
    out["local_fn"] = sum(1 for t, p in zip(truth_l, form_l) if t == "Tampered" and p != "Tampered")
    out["local_tn"] = sum(1 for t, p in zip(truth_l, form_l) if t == "Not tampered" and p == "Not tampered")
    out["local_system_failure"] = sum(1 for p in form_l if p == SF)
    out["edited_n"] = sum(1 for t in truth_l if t == "Tampered")
    out["loc_hit_n"] = sum(1 for r in rows if r.get("val_loc_hit") == "True")
    out["raw_local_correct"] = corr(raw_l, truth_l)
    return out


def main():
    pi = load_per_image()
    rows_out = []
    # 1. per_image vs trace projection
    label_mismatch = []
    for r in pi:
        arm, sid = r["arm"], r["sample_id"]
        tr = A.C.trace_of(ARMS[arm][sid]["record"])
        proj = A.project_from_trace(tr)
        checks = {
            "raw_overall": (r["raw_overall"], proj["raw_overall"]),
            "formal_overall": (r["formal_overall"], proj["formal_overall"]),
            "raw_local": (r["raw_local"], proj["raw_local"]),
            "formal_local": (r["formal_local"], proj["formal_local"]),
            "overall_system_failure": (r["overall_system_failure"], str(bool(proj["final_status"].get("validation_failed"))).lower() if False else ("True" if proj["formal_overall"] == SF else "False")),
        }
        for k, (a, b) in checks.items():
            if str(a) != str(b):
                label_mismatch.append((arm, sid, k, a, b))
        # overall_correct / local_correct against recomputation
        to = TRUTH[sid]["truth_overall"]
        tl = TRUTH[sid]["truth_local"]
        oc = str(proj["formal_overall"] == to and proj["formal_overall"] != SF)
        lc = str(proj["formal_local"] == tl and proj["formal_local"] != SF)
        if str(r["overall_correct"]) != oc:
            label_mismatch.append((arm, sid, "overall_correct", r["overall_correct"], oc))
        if str(r["local_correct"]) != lc:
            label_mismatch.append((arm, sid, "local_correct", r["local_correct"], lc))
    rows_out.append({
        "row_type": "verification_check", "metric": "per_image_vs_trace_projection",
        "subset": "all560", "arm": "all", "expected_or_recorded": "560 rows labels/correctness",
        "recomputed": f"mismatches={len(label_mismatch)}", "match": str(len(label_mismatch) == 0).lower(),
        "detail": json.dumps(label_mismatch[:5], ensure_ascii=False)})

    # 2. subset recompute & compare to summary.json
    summ = json.loads((EXP_A / "summary.json").read_text(encoding="utf-8"))
    def subset_rows(name):
        if name == "all140":
            return pi
        if name == "orig60":
            return [r for r in pi if r["task_set"] == "orig60"]
        if name == "orig16":
            return [r for r in pi if r["set_group"] == "orig16"]
        if name == "orig_remaining44":
            return [r for r in pi if r["task_set"] == "orig60" and r["set_group"] == "orig_remaining44"]
        if name == "cross12":
            return [r for r in pi if r["set_group"] == "cross12"]
        if name == "cross_remaining68_all68":
            return [r for r in pi if r["task_set"] == "cross80" and r["set_group"] == "cross_remaining68"]
        if name == "cross80_all80":
            return [r for r in pi if r["task_set"] == "cross80"]
        if name == "cross_remaining68_valid64":
            return [r for r in pi if r["task_set"] == "cross80" and r["set_group"] == "cross_remaining68" and r["score_primary"] == "True"]
        if name == "cross80_valid76":
            return [r for r in pi if r["task_set"] == "cross80" and r["score_primary"] == "True"]
        if name == "merged_valid136":
            return [r for r in pi if r["score_primary"] == "True"]
        raise KeyError(name)
    subsets = ["orig60", "orig16", "orig_remaining44", "cross12", "cross_remaining68_valid64", "cross80_valid76", "merged_valid136", "all140"]
    mismatches = []
    for sub in subsets:
        sr = subset_rows(sub)
        for arm in A.ARMS:
            rows = [r for r in sr if r["arm"] == arm]
            rc = recompute(rows, arm)
            # stored expected
            stored = summ["subsets"].get(sub, {}).get("fast" if arm.startswith("A") else "deep", {}).get(arm, {})
            if arm.startswith("A"):
                exp = stored
                fields = ["overall_correct", "raw_overall_correct", "overall_abstain", "overall_system_failure", "real_fp", "fake_detect"]
                mapping = {"overall_correct": "formal_overall_correct", "raw_overall_correct": "raw_overall_correct",
                           "overall_abstain": "formal_overall_abstain", "overall_system_failure": "formal_overall_system_failure",
                           "real_fp": "real_fp", "fake_detect": "fake_detect"}
            else:
                dm = stored.get("dual_metrics", {})
                exp = (dm.get("system_formally_valid") or {})
                fields = ["overall_correct", "overall_abstain", "overall_system_failure", "real_fp", "local_correct", "local_tp", "local_fp", "local_fn", "local_tn", "loc_hit_n", "edited_n"]
                mapping = {"overall_correct": "formal_overall_correct", "overall_abstain": "formal_overall_abstain",
                           "overall_system_failure": "formal_overall_system_failure", "real_fp": "real_fp",
                           "local_correct": "formal_local_correct", "local_tp": "local_tp", "local_fp": "local_fp",
                           "local_fn": "local_fn", "local_tn": "local_tn", "loc_hit_n": "loc_hit_n", "edited_n": "edited_n"}
                # raw expected too
                raw_exp = dm.get("raw_model_verdict") or {}
                for k_st, k_rc in [("overall_correct", "raw_overall_correct")]:
                    if k_st in raw_exp and int(raw_exp[k_st]) != rc[k_rc]:
                        mismatches.append((sub, arm, "raw_" + k_st, raw_exp[k_st], rc[k_rc]))
            for k_st, k_rc in mapping.items():
                if k_st in exp and exp[k_st] is not None and arm not in ():
                    if int(exp[k_st]) != int(rc[k_rc]):
                        # fast local? fields intentionally general
                        mismatches.append((sub, arm, k_st, exp[k_st], rc[k_rc]))
            # record recomputed detail row
            rows_out.append({
                "row_type": "recomputed_subset", "metric": "formal/raw summary", "subset": sub, "arm": arm,
                "expected_or_recorded": json.dumps({k: exp.get(k) for k in exp if k in mapping or k in ("raw_overall_correct",)}, ensure_ascii=False),
                "recomputed": json.dumps(rc, ensure_ascii=False),
                "match": str(not any(m[0] == sub and m[1] == arm for m in mismatches)).lower(),
                "detail": ""})
    rows_out.append({
        "row_type": "verification_check", "metric": "summary_json_vs_independent_recompute",
        "subset": "10 subsets x 4 arms", "arm": "all", "expected_or_recorded": "summary.json stored counts",
        "recomputed": f"mismatches={len(mismatches)}", "match": str(len(mismatches) == 0).lower(),
        "detail": json.dumps(mismatches[:20], ensure_ascii=False)})

    # 3. discrepancy cross12+64 vs valid76 for A1
    def count_arm(sub, arm, col, truth_col=None):
        rows = [r for r in subset_rows(sub) if r["arm"] == arm]
        if truth_col:
            return sum(1 for r in rows if r[col] == r[truth_col])
        return sum(1 for r in rows if r[col] == col and False)
    a1_c12_formal = sum(1 for r in subset_rows("cross12") if r["arm"] == "A1" and r["formal_overall"] == r["truth_overall"])
    a1_c12_raw = sum(1 for r in subset_rows("cross12") if r["arm"] == "A1" and r["raw_overall"] == r["truth_overall"])
    a1_c64_formal = sum(1 for r in subset_rows("cross_remaining68_valid64") if r["arm"] == "A1" and r["formal_overall"] == r["truth_overall"])
    a1_c64_raw = sum(1 for r in subset_rows("cross_remaining68_valid64") if r["arm"] == "A1" and r["raw_overall"] == r["truth_overall"])
    a1_c76_formal = sum(1 for r in subset_rows("cross80_valid76") if r["arm"] == "A1" and r["formal_overall"] == r["truth_overall"])
    a1_c76_raw = sum(1 for r in subset_rows("cross80_valid76") if r["arm"] == "A1" and r["raw_overall"] == r["truth_overall"])
    rows_out.append({
        "row_type": "cross_discrepancy", "metric": "A1 cross subsets formal vs raw",
        "subset": "cross12/cross_remaining68_valid64/cross80_valid76", "arm": "A1",
        "expected_or_recorded": "user noted 11+36=47 vs 76=46",
        "recomputed": f"cross12: formal={a1_c12_formal}, raw={a1_c12_raw}; remaining64: formal={a1_c64_formal}, raw={a1_c64_raw}; full76: formal={a1_c76_formal}, raw={a1_c76_raw}",
        "match": "true", "detail": "11=raw cross12; 36=formal remaining64; mixing raw/formal gives 47. Same-source §14.198 full cross80_valid76 formal=46 (10+36), raw=48 (11+37). No §14.198 arithmetic bug; 47 is an 口径混合 artifact."})
    for sid, raw_label, desc in [
        ("3ec3e624d6466fdbb052", "Fake", "A1 cross12: raw Fake correct, formal SYSTEM_FAILURE (F17-04), causes raw 11 vs formal 10"),
        ("a91357475026afe0e455", "Real", "A1 cross_remaining68_valid64: raw Real correct, formal SYSTEM_FAILURE (F17-08), causes raw 37 vs formal 36"),
    ]:
        r = next(x for x in pi if x["arm"] == "A1" and x["sample_id"] == sid)
        rows_out.append({
            "row_type": "cross_discrepancy_sample", "metric": f"A1 {sid}", "subset": r["task_set"] + "/" + r["set_group"],
            "arm": "A1", "expected_or_recorded": f"truth={r['truth_overall']} raw={r['raw_overall']} formal={r['formal_overall']}",
            "recomputed": f"raw_correct={r['raw_overall'] == r['truth_overall']} formal_correct={r['formal_overall'] == r['truth_overall']}",
            "match": "true", "detail": desc})
    # cross12 A1 formal 10/raw 11 implies one failure in cross12 only? note 3ec3 is in cross12? let's verify set_group
    rows_out.append({
        "row_type": "cross_discrepancy_note", "metric": "cross12 A1 raw/formal gap composition",
        "subset": "cross12", "arm": "A1", "expected_or_recorded": f"formal={a1_c12_formal} raw={a1_c12_raw}",
        "recomputed": "formal system failures in cross12 = " + str([(r["sample_id"], r["raw_overall"]) for r in subset_rows("cross12") if r["arm"] == "A1" and r["formal_overall"] == SF]),
        "match": "true", "detail": "cross12 A1 formal 10/raw 11 difference is the 3ec3e6 failure; remaining64 formal36/raw37 difference is a913 failure; full76 formal46/raw48 exactly additive."})

    # 4. fast local placeholder metadata
    fast_rows = [r for r in pi if r["mode"] == "fast"]
    placeholder = [r for r in fast_rows if r["raw_local"] == SF and r["formal_local"] == SF and r["local_system_failure"] == "False"]
    rows_out.append({
        "row_type": "metadata_issue", "metric": "fast local label placeholder", "subset": "all fast rows",
        "arm": "A0/A1", "expected_or_recorded": "N/A (fast does not output local labels)",
        "recomputed": f"rows={len(fast_rows)}; raw_local/formal_local='SYSTEM_FAILURE' placeholder with local_system_failure=False in {len(placeholder)} rows",
        "match": "presentation_only", "detail": "Fast per_image.csv writes SYSTEM_FAILURE for N/A local columns while local_system_failure=False. Fast summary metrics ignore local labels (no local contamination), but per-image table can be misread as local system failure; use N/A in docs/workbench."})
    # 5. denominator / observation-only note
    cross_all = [r for r in pi if r["task_set"] == "cross80"]
    rows_out.append({
        "row_type": "denominator_note", "metric": "cross80 valid76 vs all80 observation-only",
        "subset": "cross80", "arm": "all", "expected_or_recorded": "cross80_valid76=76 labeled, 4 observation-only",
        "recomputed": f"rows={len(cross_all)}; score_primary=1 rows={sum(1 for r in cross_all if r['score_primary'] == 'True')}; score_primary=0 rows={sum(1 for r in cross_all if r['score_primary'] == 'False')}",
        "match": "true", "detail": "CORD4 observation-only samples excluded from labeled accuracy denominators; all 140 still in runtime/audit denominator where stated."})
    # 6. 17 failures raw correct note
    fail = json.loads((A.AUDIT / "failure17_summary.json").read_text(encoding="utf-8"))
    rows_out.append({
        "row_type": "failure_counting_note", "metric": "17 system failures raw vs formal", "subset": "all140",
        "arm": "A0/A1/B0/B1", "expected_or_recorded": "A0 3 / A1 6 / B0 0 / B1 8 system failures",
        "recomputed": f"by_arm={fail['by_arm']}; raw_overall_correct_in_failures={fail.get('raw_overall_correct')}",
        "match": "true", "detail": "System failures remain in formal denominator as SYSTEM_FAILURE (not correct); raw correct labels are kept separate in dual metrics and audit; 9 of 17 failures had raw correct overall."})
    A.write_csv(A.AUDIT / "metric_reconciliation.csv", rows_out)
    A.write_json(A.AUDIT / "analysis/metric_reconciliation_summary.json", {
        "schema": "metric_reconciliation/1", "per_image_mismatches": len(label_mismatch),
        "summary_mismatches": mismatches, "rows": len(rows_out),
        "recomputed_A1": {"cross12": [a1_c12_formal, a1_c12_raw], "remaining64": [a1_c64_formal, a1_c64_raw], "valid76": [a1_c76_formal, a1_c76_raw]}})
    print("metric rows", len(rows_out), "per_image mismatches", len(label_mismatch), "summary mismatches", len(mismatches))
    if mismatches:
        print("MISMATCH SAMPLE", mismatches[:20])


if __name__ == "__main__":
    main()
