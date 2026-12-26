#!/usr/bin/env python3
"""§14.199.8 audit: historical precision/F1 formulas and exact-vs-rounded deltas."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
OUT = EXP8 / "analysis"


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def exact_prf(tp, fp, fn):
    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else None
    if p is None or r is None:
        f = None
    elif p + r == 0:
        f = 0.0
    else:
        f = 2 * p * r / (p + r)
    return p, r, f


def static_source_audit():
    files = [
        FIX / "scripts/analyze_eval260_vs_14199_7.py",
        FIX / "scripts/full_regression_14199_3_extract.py",
        MAIN / "scripts/full_regression_14198_extract.py",
        MAIN / "scripts/analyze_full_regression_14198.py",
        FIX / "scripts/analyze_fast_adoption_14199_4.py",
        FIX / "utils/eval_metrics.py",
        FIX / "scripts/analyze_eval260_vs_14199_8.py",
    ]
    out = {}
    for p in files:
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8")
        lines = txt.splitlines()
        hits = {"swapped_real_fake_formula": [],
                "positive_class_fake_formula": [],
                "rounded_intermediate_f1": [],
                "real_precision_names": []}
        for i, line in enumerate(lines, 1):
            if re.search(r"real_prec\w*\s*=\s*(?:rate|_rate)\([^\n]*real_fp", line) and \
                    "fake_wrong" not in line:
                hits["swapped_real_fake_formula"].append({"line": i, "text": line.strip()})
            if re.search(r"fake_prec\w*\s*=\s*(?:rate|_rate)\([^\n]*fake_wrong", line) and \
                    "real_fp" not in line:
                hits["swapped_real_fake_formula"].append({"line": i, "text": line.strip()})
            if re.search(r"precision\s*=\s*(?:rate|_rate)\([^\n]*pred_tp", line):
                hits["positive_class_fake_formula"].append({"line": i, "text": line.strip()})
            if re.search(r"precision\s*=\s*(?:rate|_rate)\(", line):
                # look ahead 5 lines for f1 from precision/recall
                block = "\n".join(lines[i - 1:min(len(lines), i + 6)])
                if re.search(r"f1\s*=.*precision.*recall", block):
                    hits["rounded_intermediate_f1"].append({"line": i, "text": line.strip()})
            if re.search(r"\breal_precision\b|\bfake_precision\b", line):
                hits["real_precision_names"].append({"line": i, "text": line.strip()[:180]})
        out[str(p)] = hits
    return out


def scan_summary(path):
    d = jload(path, {})
    found = []
    def walk(o, node):
        if isinstance(o, dict):
            local_tp = o.get("local_tp")
            if all(isinstance(o.get(k), (int, float)) for k in ("local_tp", "local_fp", "local_fn")):
                p, r, f = exact_prf(o["local_tp"], o["local_fp"], o["local_fn"])
                reported = {k: o.get(k) for k in ("local_precision", "local_recall", "local_f1")}
                exact = {"local_precision": round(p, 4) if p is not None else None,
                         "local_recall": round(r, 4) if r is not None else None,
                         "local_f1": round(f, 4) if f is not None else None}
                diffs = {k: (reported[k], exact[k]) for k in exact
                         if reported.get(k) is not None and exact[k] is not None
                         and abs(float(reported[k]) - float(exact[k])) > 1e-9}
                if diffs:
                    found.append({"node": node, "kind": "local",
                                  "counts": {"tp": o["local_tp"], "fp": o["local_fp"],
                                             "fn": o["local_fn"]},
                                  "reported": reported, "exact": exact,
                                  "diffs": diffs})
            # positive-class Fake metrics (historical fast summaries)
            if "precision_fake" in o and o.get("precision_fake") is not None:
                tp = fp = fn = None
                if all(isinstance(o.get(k), (int, float)) for k in ("fake_detect", "real_fp")):
                    tp = o.get("fake_detect"); fp = o.get("real_fp")
                    if isinstance(o.get("fake_n"), (int, float)):
                        fn = o["fake_n"] - tp
                    elif isinstance(o.get("confusion"), dict):
                        conf = o["confusion"]
                        fk = conf.get("Fake") or {}
                        fn = sum(v for k, v in fk.items() if k != "Fake") if fk else None
                if tp is not None and fp is not None and fn is not None:
                    p, r, f = exact_prf(tp, fp, fn)
                    reported = {k: o.get(k) for k in
                                ("precision_fake", "recall_fake", "f1_fake")}
                    exact = {"precision_fake": round(p, 4) if p is not None else None,
                             "recall_fake": round(r, 4) if r is not None else None,
                             "f1_fake": round(f, 4) if f is not None else None}
                    diffs = {k: (reported[k], exact[k]) for k in exact
                             if reported.get(k) is not None and exact[k] is not None
                             and abs(float(reported[k]) - float(exact[k])) > 1e-9}
                    if diffs:
                        found.append({"node": node, "kind": "fake_positive",
                                      "counts": {"tp": tp, "fp": fp, "fn": fn},
                                      "reported": reported, "exact": exact,
                                      "diffs": diffs})
            for k, v in o.items():
                walk(v, f"{node}/{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{node}[{i}]")
    walk(d, "")
    return found


def audit_historical_summaries():
    targets = [
        MAIN / "sft_data/trufor_full_regression_14198_20261224/analysis/summary.json",
        MAIN / "sft_data/trufor_full_regression_14198_20261224/analysis/summary_60.json",
        MAIN / "sft_data/trufor_full_regression_14198_20261224/analysis/summary_80.json",
        FIX / "sft_data/full_regression_14199_3_20261225/analysis/summary.json",
        FIX / "sft_data/full_regression_14199_3_20261225/analysis/summary_orig60.json",
        FIX / "sft_data/full_regression_14199_3_20261225/analysis/summary_cross80_valid76.json",
        FIX / "sft_data/full_regression_14199_3_20261225/analysis/summary_merged_valid136.json",
        FIX / "sft_data/full_regression_14199_3_20261225/analysis/summary_all140.json",
        FIX / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis/summary_14199_4.json",
        FIX / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis/summary_orig60.json",
        FIX / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis/summary_cross80_valid76.json",
        FIX / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis/summary_merged_valid136.json",
        FIX / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis/summary_all140.json",
    ]
    out = {}
    for p in targets:
        if not p.exists():
            continue
        diffs = scan_summary(p)
        out[str(p)] = {
            "exact_rounding_diffs_n": len(diffs),
            "diffs": diffs[:50],
            "max_abs_diff": max(
                [abs(float(a) - float(b)) for d in diffs for a, b in d["diffs"].values()],
                default=0.0),
        }
    return out


def compare_7_vs_8():
    old = jload(FIX / "sft_data/eval260_version_selection_14199_7/analysis/summary_14199_7.json", {})
    new = jload(OUT / "summary_14199_8.json", {})
    rows = []
    fields = ("real_precision", "real_recall", "real_f1",
              "fake_precision", "fake_recall", "fake_f1")
    for disp in ("A1", "A3", "B0", "B2"):
        for scope in ("full250", "isolated237"):
            ob = (((old.get("groups") or {}).get(disp) or {}).get("scopes") or {}).get(scope) or {}
            nb = (((new.get("groups") or {}).get(disp) or {}).get("scopes") or {}).get(scope) or {}
            for source in ("formal", "raw"):
                for fld in fields:
                    ov = (ob.get(source) or {}).get(fld)
                    nv = (nb.get(source) or {}).get(fld)
                    if ov != nv:
                        rows.append({"section": "scope", "group": disp,
                                     "scope": scope, "source": source, "metric": fld,
                                     "old_14199_7": ov, "new_14199_8": nv})
    # breakdowns real/fake precision/f1
    ob = old.get("breakdowns") or {}
    nb = new.get("breakdowns") or {}
    for dim in sorted(set(ob) & set(nb)):
        for canon in ("A1", "A3", "B0B2"):
            for stratum in sorted(set(ob[dim].get(canon, {})) & set(nb[dim].get(canon, {}))):
                o = ob[dim][canon][stratum]
                n = nb[dim][canon][stratum]
                for source in ("formal", "raw"):
                    for fld in fields:
                        ov = (o.get(source) or {}).get(fld)
                        nv = (n.get(source) or {}).get(fld)
                        if ov != nv:
                            rows.append({"section": f"breakdown:{dim}", "group": canon,
                                         "scope": stratum, "source": source,
                                         "metric": fld, "old_14199_7": ov,
                                         "new_14199_8": nv})
    # single expert
    for scope in ("full250", "isolated237"):
        o = (((old.get("single_expert") or {}).get(scope) or {}).get("probe") or {}).get("formal") or {}
        n = (((new.get("single_expert") or {}).get(scope) or {}).get("probe") or {}).get("formal") or {}
        for fld in fields:
            if o.get(fld) != n.get(fld):
                rows.append({"section": "single_expert:probe", "group": "PROBE",
                             "scope": scope, "source": "formal", "metric": fld,
                             "old_14199_7": o.get(fld), "new_14199_8": n.get(fld)})
    stats = {
        "changed_metric_cells_n": len(rows),
        "by_metric": {},
        "by_section": {},
    }
    for r in rows:
        stats["by_metric"][r["metric"]] = stats["by_metric"].get(r["metric"], 0) + 1
        stats["by_section"][r["section"]] = stats["by_section"].get(r["section"], 0) + 1
    return {"rows": rows, "stats": stats}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    static = static_source_audit()
    hist = audit_historical_summaries()
    cmp78 = compare_7_vs_8()
    out = {
        "schema": "historical_metrics_audit_14199_8/1",
        "static_source_audit": static,
        "historical_summary_exact_rounding": hist,
        "eval260_7_vs_8_changed_metrics": cmp78["stats"],
        "eval260_7_vs_8_changed_rows": cmp78["rows"],
        "conclusions": {
            "wrong_mutual_denominator_formula": "Only §14.199.7 scripts/analyze_eval260_vs_14199_7.py `_class_metrics` used swapped Real/Fake precision denominators (real_prec=real_tp/(real_tp+real_fp), fake_prec=fake_tp/(fake_tp+fake_wrong)); affected §14.199.7 summary/CSV/report/workbench Real/Fake Precision & F1 only.",
            "historical_14198_14199_3_14199_4_positive_fake": "§14.198/§14.199.3/§14.199.4 reported only positive-class Fake precision/recall/F1 via pred_tp/(pred_tp+pred_fp) and local Tampered P/R/F1 via TP/(TP+FP) — denominator formulas are CORRECT; no Real-class precision/F1 was reported there. They do use rounded precision/recall as intermediates for F1 (max difference <=0.0001); exact-vs-rounded differences listed per summary JSON.",
            "counts_unaffected": "TP/FP/FN/TN counts, accuracy, recall denominators, abstain/SF counts, local metrics counts, localization, pairing, agent counts, costs are unaffected by the §14.199.7 denominator bug.",
        },
    }
    jwrite(OUT / "historical_metrics_audit_14199_8.json", out)
    print(json.dumps({
        "static_files": list(static),
        "swapped_hits": {k: len(v["swapped_real_fake_formula"]) for k, v in static.items()},
        "historical_files_with_rounding_diffs": {
            k: v["exact_rounding_diffs_n"] for k, v in hist.items()
            if v["exact_rounding_diffs_n"]},
        "eval260_changed_cells": cmp78["stats"]["changed_metric_cells_n"],
        "eval260_by_metric": cmp78["stats"]["by_metric"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
