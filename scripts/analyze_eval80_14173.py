#!/usr/bin/env python3
"""§14.173 merge original pilot50 + standardized eval30 into full 80-image analysis.

Inputs (no model re-run):
- original50 (§14.171 base analysis + §14.172 CAT-Net analysis)
- standardized extension30 (§14.173 base analysis_base + analysis_catnet)
Outputs under exp/analysis80/: unified per-image CSV, cohort/50/30/80
classification/local/localization/cost tables, dataset/task/RGTE breakdowns,
AIForge/DocTamper/face/scaling/CAT-Net/Agent-behavior special analyses.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
PILOT_CAT = ROOT / "sft_data/catnet_pilot50_14172_20261222"
STD_EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"
OLD_EXP = ROOT / "sft_data/eval30_cross_domain_14173_20261222"
STD_DATA = ROOT / "dataset/eval30_standardized"
PILOT_DATA = ROOT / "dataset/pilot50"

TASK_BY_DATASET = {
    "AIForge-Doc-v2": "document",
    "DocTamper": "document",
    "OpenForensics": "face",
    "FFHQ-FM-GAN": "face",
    "FFHQ-FM-Diffusion": "face",
    "FakeFlickr": "natural_image_edit",
    "COVERAGE": "natural_image_edit",
    "CORD": "privacy_observation",
}
THRESHOLDS = ("0.5", "0.75", "0.9")


def _read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _write_json(p, payload):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")


def _read_csv(p):
    with open(p, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def _write_csv(p, rows, fields=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
    with p.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (dict, list)) else v)
                        for k, v in r.items()})


def _bool(v):
    return str(v).strip().lower() == "true"


def _float(v):
    if v in (None, "", "None", "nan", "NaN"):
        return None
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except Exception:  # noqa: BLE001
        return None


def _mean(xs):
    vals = [float(x) for x in xs if isinstance(x, (int, float))]
    return round(sum(vals) / len(vals), 6) if vals else None


def _rate(n, d, digits=4):
    return round(n / d, digits) if d else None


def _percentile(vals, q):
    if not vals:
        return None
    s = sorted(float(v) for v in vals)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos)); hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _merge_per_image():
    # old 50: base + cat columns
    old_base = _read_csv(PILOT / "analysis/per_image.csv")
    old_cat = {r["sample_id"]: r for r in _read_csv(PILOT_CAT / "analysis/per_image.csv")}
    new_base = _read_csv(STD_EXP / "analysis_base/per_image.csv")
    new_cat = {r["sample_id"]: r for r in _read_csv(STD_EXP / "analysis_catnet/per_image.csv")}
    std_truth = {t["sample_id"]: t for t in _read_json(STD_EXP / "manifests/truth_30.json")}
    old_truth = {t["sample_id"]: t for t in _read_json(PILOT / "manifests/truth_50.json")}
    out = []
    for cohort, base_rows, cat_map, truth_map in (
            ("original50", old_base, old_cat, old_truth),
            ("extension30", new_base, new_cat, std_truth)):
        for br in base_rows:
            sid = br["sample_id"]
            cr = cat_map.get(sid, {})
            row = dict(br)
            for k, v in cr.items():
                if k not in row:
                    row[k] = v
            t = truth_map.get(sid, {})
            row["cohort"] = cohort
            row["task_type"] = TASK_BY_DATASET.get(row.get("dataset"), "other")
            row["truth_group"] = row.get("group")
            row["standard_input"] = True
            if cohort == "extension30":
                row["original_sample_id"] = t.get("original_sample_id", sid)
                row["resized"] = bool(t.get("resized", False))
                row["scale"] = t.get("scale", 1.0)
                row["original_width"] = t.get("original_width", row.get("width"))
                row["original_height"] = t.get("original_height", row.get("height"))
                row["source_archive"] = t.get("source_archive")
                row["source_member"] = t.get("source_member")
                row["mask_pixels_before"] = t.get("mask_pixels_before")
                row["mask_pixels_after"] = t.get("mask_pixels_after")
            else:
                row["original_sample_id"] = sid
                row["resized"] = False
                row["scale"] = 1.0
                row["original_width"] = row.get("width")
                row["original_height"] = row.get("height")
                row["source_archive"] = None
                row["source_member"] = None
                row["mask_pixels_before"] = None
                row["mask_pixels_after"] = None
            out.append(row)
    return out


def _pred(row, group):
    if group == "A":
        return row.get("A_probe_decision") or None
    if group == "D":
        return row.get("D_fast_verdict") or None
    if group == "E":
        return row.get("E_deep_verdict") or None
    return None


def _overall_outcome(row, group):
    key = {"A": "A_probe_overall_outcome", "D": "D_fast_overall_outcome",
           "E": "E_deep_overall_outcome"}[group]
    v = row.get(key)
    if v:
        return v
    truth = row.get("label")
    pred = _pred(row, group)
    if pred is None:
        return "protocol_failure"
    if pred == truth:
        return "correct"
    if pred == "Uncertain":
        return "active_abstain"
    if pred in ("Real", "Fake"):
        return "error"
    return "protocol_failure"


def _overall_metrics(rows, group):
    rows = [r for r in rows if _bool(r.get("score_primary"))]
    n = len(rows)
    if not n:
        return {"n": 0}
    counts = collections.Counter(_overall_outcome(r, group) for r in rows)
    correct = counts["correct"]; error = counts["error"]
    active = counts["active_abstain"]; system = counts["system_failure"] + counts.get("protocol_failure", 0)
    tp = fp = tn = fn = 0
    fake_n = real_n = 0
    fake_abst = real_abst = 0
    for r in rows:
        truth = r.get("label"); pred = _pred(r, group)
        if truth == "Fake":
            fake_n += 1
            if pred == "Fake":
                tp += 1
            elif pred == "Real":
                fn += 1
            elif pred == "Uncertain":
                fake_abst += 1
        elif truth == "Real":
            real_n += 1
            if pred == "Real":
                tn += 1
            elif pred == "Fake":
                fp += 1
            elif pred == "Uncertain":
                real_abst += 1
    recall = tp / fake_n if fake_n else None
    tnr = tn / real_n if real_n else None
    precision = tp / (tp + fp) if (tp + fp) else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and (precision + recall) else None)
    return {
        "group": group, "n": n, "real_n": real_n, "fake_n": fake_n,
        "correct": correct, "error": error, "active_abstain": active,
        "system_failure": system,
        "accuracy": _rate(correct, n),
        "non_abstain_accuracy": _rate(correct, correct + error),
        "coverage": _rate(correct + error, n),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "fake_recall": _rate(tp, fake_n),
        "fake_detected": tp,
        "fake_missed_n": fake_n - tp,
        "fake_error_fn": fn, "fake_abstain": fake_abst,
        "real_correct_rate": _rate(tn, real_n),
        "real_correct_n": tn,
        "real_fp": fp, "real_abstain": real_abst,
        "precision": None if precision is None else round(precision, 4),
        "recall": None if recall is None else round(recall, 4),
        "f1": None if f1 is None else round(f1, 4),
        "tnr": None if tnr is None else round(tnr, 4),
        "balanced_accuracy": None if recall is None or tnr is None else round((recall + tnr) / 2, 4),
    }


def _always_fake(rows):
    rows = [r for r in rows if _bool(r.get("score_primary"))]
    n = len(rows)
    fake_n = sum(1 for r in rows if r.get("label") == "Fake")
    real_n = n - fake_n
    p = fake_n / n if n else None
    r = 1.0 if fake_n else None
    f1 = (2 * p * r / (p + r)) if p is not None and r and (p + r) else None
    return {
        "group": "always_fake", "n": n, "real_n": real_n, "fake_n": fake_n,
        "correct": fake_n, "accuracy": _rate(fake_n, n),
        "precision": None if p is None else round(p, 4),
        "recall": 1.0 if fake_n else None,
        "f1": None if f1 is None else round(f1, 4),
        "balanced_accuracy": 0.5 if fake_n and real_n else None,
        "real_fp": real_n, "fake_detected": fake_n,
    }


def _local_pred(row, group):
    if group == "B":
        return row.get("B_trufor_local_decision") or None
    if group == "E":
        return row.get("E_deep_local") or None
    return None


def _local_metrics(rows, group):
    rows = [r for r in rows if _bool(r.get("score_primary"))]
    n = len(rows)
    n_edited = sum(1 for r in rows if r.get("local") == "Tampered")
    n_unedited = sum(1 for r in rows if r.get("local") == "Not tampered")
    tp = fp = tn = fn = 0
    ed_abst = un_abst = 0
    both_correct = 0
    for r in rows:
        truth = r.get("local")
        pred = _local_pred(r, group)
        if truth == "Tampered":
            if pred == "Tampered":
                tp += 1
            elif pred == "Not tampered":
                fn += 1
            elif pred == "Uncertain":
                ed_abst += 1
        elif truth == "Not tampered":
            if pred == "Not tampered":
                tn += 1
            elif pred == "Tampered":
                fp += 1
            elif pred == "Uncertain":
                un_abst += 1
        if group == "E":
            if _overall_outcome(r, "E") == "correct" and r.get("E_deep_local_outcome") == "correct":
                both_correct += 1
        elif group == "B":
            pass
    correct = tp + tn
    error = fp + fn
    active = ed_abst + un_abst
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / n_edited if n_edited else None
    f1 = 2 * precision * recall / (precision + recall) if precision and recall and (precision + recall) else None
    return {
        "group": group, "n": n, "edited_n": n_edited, "unedited_n": n_unedited,
        "correct": correct, "error": error, "active_abstain": active,
        "system_failure": 0,
        "accuracy": _rate(correct, n),
        "precision": None if precision is None else round(precision, 4),
        "recall": None if recall is None else round(recall, 4),
        "f1": None if f1 is None else round(f1, 4),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "edited_detected": tp,
        "unedited_fp": fp,
        "edited_abstain": ed_abst,
        "unedited_abstain": un_abst,
        "both_overall_and_local_correct": both_correct if group == "E" else None,
    }


def _map_metrics(rows, method, th):
    primary = [r for r in rows if _bool(r.get("score_primary"))]
    edited = [r for r in primary if r.get("local") == "Tampered"]
    unedited = [r for r in primary if r.get("local") == "Not tampered"]
    hit_col = f"{method}_hit_{th}"
    has_col = f"{method}_has_high_{th}"
    iou_mask_col = f"{method}_mask_coverage_{th}"
    iou_bbox_col = f"{method}_iou_bbox_{th}"
    pix_iou_col = f"{method}_pixel_iou_{th}"
    pix_f1_col = f"{method}_pixel_f1_{th}"
    tp_col = f"{method}_pixel_tp_{th}"
    fp_col = f"{method}_pixel_fp_{th}"
    fn_col = f"{method}_pixel_fn_{th}"
    hf_col = f"{method}_high_fraction_{th}"
    peak_col = f"{method}_peak_{th}"

    def mean(col, rs):
        return _mean([_float(r.get(col)) for r in rs])

    ious = [_float(r.get(pix_iou_col)) for r in edited]
    f1s = [_float(r.get(pix_f1_col)) for r in edited]
    tps = sum(int(float(r.get(tp_col) or 0)) for r in edited)
    fps = sum(int(float(r.get(fp_col) or 0)) for r in edited)
    fns = sum(int(float(r.get(fn_col) or 0)) for r in edited)
    uned_fp = sum(int(float(r.get(fp_col) or 0)) for r in unedited)
    return {
        "method": method, "threshold": th,
        "edited_n": len(edited), "unedited_n": len(unedited),
        "any_high_n": sum(1 for r in edited if _bool(r.get(has_col))),
        "any_high_rate": _rate(sum(1 for r in edited if _bool(r.get(has_col))), len(edited)),
        "hit_n": sum(1 for r in edited if _bool(r.get(hit_col))),
        "hit_rate": _rate(sum(1 for r in edited if _bool(r.get(hit_col))), len(edited)),
        "miss_hit_n": sum(1 for r in edited if not _bool(r.get(hit_col))),
        "miss_no_high_n": sum(1 for r in edited if not _bool(r.get(has_col))),
        "mask_overlap_any_n": sum(1 for r in edited if int(float(r.get(tp_col) or 0)) > 0),
        "macro_pixel_iou": _mean([x for x in ious if x is not None]),
        "macro_pixel_f1": _mean([x for x in f1s if x is not None]),
        "micro_pixel_iou": round(tps / (tps + fps + fns), 6) if (tps + fps + fns) else None,
        "micro_pixel_f1": round(2 * tps / (2 * tps + fps + fns), 6) if (2 * tps + fps + fns) else None,
        "mean_bbox_iou": mean(iou_bbox_col, edited),
        "mean_mask_iou_bbox": mean(iou_mask_col, edited),
        "unedited_any_high_n": sum(1 for r in unedited if _bool(r.get(has_col))),
        "unedited_any_high_rate": _rate(sum(1 for r in unedited if _bool(r.get(has_col))), len(unedited)),
        "unedited_mean_high_fraction": mean(hf_col, unedited),
        "unedited_mean_peak": mean(peak_col, unedited),
        "all46_like_micro_iou": round(tps / (tps + fps + fns + uned_fp), 6)
        if (tps + fps + fns + uned_fp) else None,
        "all46_like_micro_f1": round(2 * tps / (2 * tps + fps + fns + uned_fp), 6)
        if (2 * tps + fps + fns + uned_fp) else None,
    }


def _subset_metrics(rows, group, subset_type, subset_value, fn):
    m = fn(rows, group)
    return {"subset_type": subset_type, "subset_value": subset_value, **m}


def _build_cohort_tables(rows):
    cohorts = {"original50": [r for r in rows if r["cohort"] == "original50"],
               "extension30": [r for r in rows if r["cohort"] == "extension30"],
               "full80": rows}
    overall_rows = []
    local_rows = []
    map_rows = []
    overall_breakdown = []
    local_breakdown = []
    map_breakdown = []
    for cohort, subset in cohorts.items():
        for group in ("A", "D", "E"):
            overall_rows.append({"cohort": cohort, **_overall_metrics(subset, group)})
            overall_breakdown.append({"cohort": cohort, "subset_type": "all",
                                      "subset_value": "all",
                                      **_overall_metrics(subset, group)})
            for stype, key in (("dataset", "dataset"), ("task_type", "task_type"),
                               ("truth_group", "truth_group"), ("mask_kind", "mask_kind")):
                vals = sorted({r.get(key) for r in subset if r.get(key)})
                for v in vals:
                    sub = [r for r in subset if r.get(key) == v]
                    overall_breakdown.append({
                        "cohort": cohort, "subset_type": stype, "subset_value": v,
                        **_overall_metrics(sub, group)})
            overall_rows.append({"cohort": cohort, **_always_fake(subset)})
        for group in ("B", "E"):
            local_rows.append({"cohort": cohort, **_local_metrics(subset, group)})
            local_breakdown.append({"cohort": cohort, "subset_type": "all",
                                    "subset_value": "all",
                                    **_local_metrics(subset, group)})
            for stype, key in (("dataset", "dataset"), ("task_type", "task_type"),
                               ("truth_group", "truth_group"), ("mask_kind", "mask_kind")):
                vals = sorted({r.get(key) for r in subset if r.get(key)})
                for v in vals:
                    sub = [r for r in subset if r.get(key) == v]
                    local_breakdown.append({
                        "cohort": cohort, "subset_type": stype, "subset_value": v,
                        **_local_metrics(sub, group)})
        for method in ("TruFor", "PIM", "CAT-Net"):
            for th in THRESHOLDS:
                mm = _map_metrics(subset, method, th)
                map_rows.append({"cohort": cohort, **mm})
                map_breakdown.append({"cohort": cohort, "subset_type": "all",
                                      "subset_value": "all", **mm})
                if th == "0.5":
                    for stype, key in (("dataset", "dataset"), ("task_type", "task_type"),
                                       ("truth_group", "truth_group"), ("mask_kind", "mask_kind")):
                        vals = sorted({r.get(key) for r in subset if r.get(key)})
                        for v in vals:
                            sub = [r for r in subset if r.get(key) == v]
                            map_breakdown.append({
                                "cohort": cohort, "subset_type": stype,
                                "subset_value": v, **_map_metrics(sub, method, th)})
    _write_csv(STD_OUT / "overall_metrics_by_cohort.csv", overall_rows)
    _write_csv(STD_OUT / "overall_metrics_by_subset.csv", overall_breakdown)
    _write_csv(STD_OUT / "local_metrics_by_cohort.csv", local_rows)
    _write_csv(STD_OUT / "local_metrics_by_subset.csv", local_breakdown)
    _write_csv(STD_OUT / "map_metrics_by_cohort_threshold.csv", map_rows)
    _write_csv(STD_OUT / "map_metrics_by_subset.csv", map_breakdown)
    return {"cohorts": cohorts, "overall": overall_rows, "local": local_rows,
            "map": map_rows, "overall_breakdown": overall_breakdown,
            "local_breakdown": local_breakdown, "map_breakdown": map_breakdown}


def _loc_combine_summaries():
    old = _read_json(PILOT / "analysis/summary.json")
    new = _read_json(STD_EXP / "analysis_base/summary.json")
    out = {}
    for method in ("B_trufor", "C_pim", "E_deep"):
        a = old["localization"][method]["all_edited"]
        b = new["localization"][method]["all_edited"]
        n = a["n"] + b["n"]
        def wmean(k):
            vals = []
            for x in (a, b):
                if x.get(k) is not None:
                    vals.append((x[k], x["n"]))
            if not vals:
                return None
            return round(sum(v * c for v, c in vals) / sum(c for _, c in vals), 4)
        out[method] = {
            "cohort": "full80", "n": n,
            "nonempty_n": a["nonempty_n"] + b["nonempty_n"],
            "nonempty_rate": _rate(a["nonempty_n"] + b["nonempty_n"], n),
            "hit_n": a["hit_n"] + b["hit_n"],
            "hit_rate": _rate(a["hit_n"] + b["hit_n"], n),
            "iou_bbox_mean_all": wmean("iou_bbox_mean_all"),
            "iou_mask_mean_all": wmean("iou_mask_mean_all"),
            "iou_bbox_mean_nonempty": wmean("iou_bbox_mean_nonempty"),
            "iou_mask_mean_nonempty": wmean("iou_mask_mean_nonempty"),
            "mask_coverage_mean_nonempty": wmean("mask_coverage_mean_nonempty"),
        }
    return out


def _cost_rows():
    old = _read_json(PILOT / "analysis/cost_metrics.json")
    old_cat = _read_json(PILOT_CAT / "analysis/cost_metrics.json")
    new = _read_json(STD_EXP / "analysis_base/cost_metrics.json")
    new_cat = _read_json(STD_EXP / "analysis_catnet/cost_metrics.json")

    def row_for(cohort, group, x):
        if not x:
            return None
        return {
            "cohort": cohort, "group": group, "n": x.get("n"),
            "total_wall_s": x.get("total_wall_s", x.get("elapsed_s")),
            "service_wall_s": x.get("service_wall_s"),
            "server_startup_s": x.get("server_startup_s"),
            "per_image_wall_s": x.get("per_image_wall_s"),
            "throughput_images_per_hour": x.get("throughput_images_per_hour"),
            "inference_s_mean": x.get("inference_s_mean", x.get("elapsed_mean_s")),
            "elapsed_p50_s": x.get("elapsed_p50_s"),
            "elapsed_p95_s": x.get("elapsed_p95_s"),
            "peak_vram_mb": x.get("peak_vram_mb", x.get("nvidia_smi_peak_used_mb")),
            "weights_size_mb": x.get("weights_size_mb"),
            "expert_calls_total": x.get("expert_calls_total"),
            "expert_calls_per_image": x.get("expert_calls_per_image"),
            "pim_called_n": x.get("pim_called_n"),
            "format_retries_total": x.get("format_retries_total"),
            "verdict_validation_failed_n": x.get("verdict_validation_failed_n"),
            "synthesis_completed_n": x.get("synthesis_completed_n"),
            "model_turns_mean": x.get("model_turns_mean"),
            "model_turns_p50": x.get("model_turns_p50"),
            "model_turns_p95": x.get("model_turns_p95"),
            "first_tool": x.get("first_tool"),
            "expert_call_count_distribution": x.get("expert_call_count_distribution"),
            "expert_tool_executions": x.get("expert_tool_executions"),
            "request_trigger_counts": x.get("request_trigger_counts"),
            "request_status_counts": x.get("request_status_counts"),
            "autonomous_addition_n": x.get("autonomous_addition_n"),
            "last_check_retest_n": x.get("last_check_retest_n"),
            "weights_path": x.get("weights_path"),
            "source": x.get("source"),
        }
    rows = []
    groups_old = {"A": old.get("A_probe"), "B": old.get("B_trufor"),
                  "C": old.get("C_pim"), "F": old_cat.get("CAT-Net"),
                  "D": old.get("D_fast"), "E": old.get("E_deep")}
    groups_new = {"A": new.get("A_probe"), "B": new.get("B_trufor"),
                  "C": new.get("C_pim"), "F": new_cat.get("CAT-Net"),
                  "D": new.get("D_fast"), "E": new.get("E_deep")}
    for group in ("A", "B", "C", "F", "D", "E"):
        r = row_for("original50", group, groups_old[group])
        if r: rows.append(r)
        r = row_for("extension30", group, groups_new[group])
        if r:
            # B/F preflight 4-image runs are real inference work and are
            # reused in the formal batch; include their wall time in this
            # cohort cost while keeping peaks max-combined.
            pre_dir = STD_EXP / "preflight" / ("trufor_4" if group == "B" else "catnet_4")
            if group in ("B", "F") and (pre_dir / "run_meta.json").exists():
                pm = _read_json(pre_dir / "run_meta.json")
                pe = pm.get("elapsed_s")
                if isinstance(pe, (int, float)):
                    r["preflight_wall_s"] = round(pe, 3)
                    r["total_wall_s"] = round((r.get("total_wall_s") or 0) + pe, 3)
                    if r.get("n"):
                        r["per_image_wall_s"] = round(r["total_wall_s"] / r["n"], 3)
                        r["throughput_images_per_hour"] = round(3600 * r["n"] / r["total_wall_s"], 2)
                    pp = ((pm.get("gpu_summary") or {}).get("peak_used_mb"))
                    if isinstance(pp, (int, float)):
                        r["peak_vram_mb"] = max([v for v in (r.get("peak_vram_mb"), pp)
                                                 if isinstance(v, (int, float))], default=None)
            rows.append(r)
    # Full80 summed wall / n using the cohort rows (includes B/F preflight)
    for group in ("A", "B", "C", "F", "D", "E"):
        parts = [r for r in rows if r.get("group") == group and r.get("cohort") in ("original50", "extension30")]
        if not parts:
            continue
        n = sum(int(r.get("n") or 0) for r in parts)
        wall = sum(float(r.get("total_wall_s") or 0) for r in parts)
        peaks = [r.get("peak_vram_mb") for r in parts if isinstance(r.get("peak_vram_mb"), (int, float))]
        rows.append({
            "cohort": "full80", "group": group, "n": n,
            "total_wall_s": round(wall, 3),
            "preflight_wall_s": round(sum(float(r.get("preflight_wall_s") or 0) for r in parts), 3),
            "per_image_wall_s": round(wall / n, 3) if n else None,
            "throughput_images_per_hour": round(3600 * n / wall, 2) if wall else None,
            "inference_s_mean": next((r.get("inference_s_mean") for r in parts
                                      if r.get("inference_s_mean") is not None), None),
            "peak_vram_mb": max(peaks) if peaks else None,
            "weights_size_mb": next((r.get("weights_size_mb") for r in parts
                                     if r.get("weights_size_mb") is not None), None),
            "expert_calls_total": sum(int(r.get("expert_calls_total") or 0) for r in parts),
            "pim_called_n": sum(int(r.get("pim_called_n") or 0) for r in parts),
            "format_retries_total": sum(int(r.get("format_retries_total") or 0) for r in parts),
            "synthesis_completed_n": sum(int(r.get("synthesis_completed_n") or 0) for r in parts),
            "source": "sum of original50 + extension30 actual runs incl B/F preflight (see cohort rows); model/weight/threshold/config unchanged per §14.171/§14.172/§14.173",
        })
    _write_csv(STD_OUT / "cost_metrics_by_cohort.csv", rows)
    return rows


def _special_aiforge_pairs(rows):
    sub = {r["sample_id"]: r for r in rows if r["dataset"] == "AIForge-Doc-v2"}
    reals = [r for r in sub.values() if r.get("label") == "Real"]
    edits = [r for r in sub.values() if r.get("local") == "Tampered"]
    pairs = []
    for ed in edits:
        re = next((r for r in reals if r.get("source_id") == ed.get("source_id")), None)
        if re is None:
            continue
        def g(r, key):
            return _float(r.get(key))
        pairs.append({
            "source_id": ed.get("source_id"), "notes": ed.get("notes"),
            "real_sample_id": re["sample_id"], "edit_sample_id": ed["sample_id"],
            "real_original_sample_id": re.get("original_sample_id"),
            "edit_original_sample_id": ed.get("original_sample_id"),
            "real_resized": re.get("resized"), "edit_resized": ed.get("resized"),
            "real_scale": re.get("scale"), "edit_scale": ed.get("scale"),
            "real_dims": f"{re.get('width')}x{re.get('height')}",
            "edit_dims": f"{ed.get('width')}x{ed.get('height')}",
            "PROBE_real_score": g(re, "A_probe_score"),
            "PROBE_edit_score": g(ed, "A_probe_score"),
            "PROBE_real_decision": re.get("A_probe_decision"),
            "PROBE_edit_decision": ed.get("A_probe_decision"),
            "TruFor_real_score": g(re, "B_trufor_score"),
            "TruFor_edit_score": g(ed, "B_trufor_score"),
            "TruFor_real_decision": re.get("B_trufor_local_decision"),
            "TruFor_edit_decision": ed.get("B_trufor_local_decision"),
            "TruFor_edit_hit": _bool(ed.get("TruFor_hit_0.5")),
            "TruFor_edit_pixel_iou": g(ed, "TruFor_pixel_iou_0.5"),
            "TruFor_edit_pixel_f1": g(ed, "TruFor_pixel_f1_0.5"),
            "PIM_real_peak": g(re, "PIM_peak_0.5"),
            "PIM_edit_peak": g(ed, "PIM_peak_0.5"),
            "PIM_real_high_fraction": g(re, "PIM_high_fraction_0.5"),
            "PIM_edit_high_fraction": g(ed, "PIM_high_fraction_0.5"),
            "PIM_edit_hit": _bool(ed.get("PIM_hit_0.5")),
            "PIM_edit_pixel_iou": g(ed, "PIM_pixel_iou_0.5"),
            "PIM_edit_pixel_f1": g(ed, "PIM_pixel_f1_0.5"),
            "CAT_real_peak": g(re, "CAT-Net_peak_0.5"),
            "CAT_edit_peak": g(ed, "CAT-Net_peak_0.5"),
            "CAT_real_high_fraction": g(re, "CAT-Net_high_fraction_0.5"),
            "CAT_edit_high_fraction": g(ed, "CAT-Net_high_fraction_0.5"),
            "CAT_edit_hit": _bool(ed.get("CAT-Net_hit_0.5")),
            "CAT_edit_pixel_iou": g(ed, "CAT-Net_pixel_iou_0.5"),
            "CAT_edit_pixel_f1": g(ed, "CAT-Net_pixel_f1_0.5"),
            "D_real_verdict": re.get("D_fast_verdict"),
            "D_edit_verdict": ed.get("D_fast_verdict"),
            "E_real_verdict": re.get("E_deep_verdict"),
            "E_real_local": re.get("E_deep_local"),
            "E_edit_verdict": ed.get("E_deep_verdict"),
            "E_edit_local": ed.get("E_deep_local"),
            "E_edit_local_outcome": ed.get("E_deep_local_outcome"),
            "PROBE_delta": (g(ed, "A_probe_score") - g(re, "A_probe_score"))
            if g(ed, "A_probe_score") is not None and g(re, "A_probe_score") is not None else None,
            "TruFor_delta": (g(ed, "B_trufor_score") - g(re, "B_trufor_score"))
            if g(ed, "B_trufor_score") is not None and g(re, "B_trufor_score") is not None else None,
            "PIM_peak_delta": (g(ed, "PIM_peak_0.5") - g(re, "PIM_peak_0.5"))
            if g(ed, "PIM_peak_0.5") is not None and g(re, "PIM_peak_0.5") is not None else None,
            "CAT_peak_delta": (g(ed, "CAT-Net_peak_0.5") - g(re, "CAT-Net_peak_0.5"))
            if g(ed, "CAT-Net_peak_0.5") is not None and g(re, "CAT-Net_peak_0.5") is not None else None,
        })
    _write_csv(STD_OUT / "aiforge_pairs.csv", pairs)
    _write_json(STD_OUT / "aiforge_pairs.json", pairs)
    return pairs


def _special_scaling(rows):
    mapping = _read_json(STD_EXP / "manifests/standardization_map.json")["old_to_new"]
    old_a = {}
    for b in ("batch1", "batch2"):
        for rec in _read_json(OLD_EXP / f"A_probe/{b}/records.json"):
            old_a[rec["sample_id"]] = rec.get("probe") or {}
    new_a = {r["sample_id"]: r for r in rows if r["cohort"] == "extension30"}
    comp = []
    for old_sid, new_sid in mapping.items():
        old_p = old_a.get(old_sid, {})
        nr = new_a.get(new_sid)
        if nr is None:
            continue
        old_score = old_p.get("raw_score")
        new_score = _float(nr.get("A_probe_score"))
        comp.append({
            "original_sample_id": old_sid, "sample_id": new_sid,
            "dataset": nr.get("dataset"), "source_id": nr.get("source_id"),
            "truth_group": nr.get("truth_group"), "label": nr.get("label"),
            "local": nr.get("local"), "resized": _bool(nr.get("resized")),
            "scale": _float(nr.get("scale")),
            "original_width": int(float(nr.get("original_width") or 0)),
            "original_height": int(float(nr.get("original_height") or 0)),
            "width": int(float(nr.get("width") or 0)),
            "height": int(float(nr.get("height") or 0)),
            "old_probe_score": old_score, "new_probe_score": new_score,
            "score_delta": (new_score - old_score) if old_score is not None and new_score is not None else None,
            "abs_score_delta": abs(new_score - old_score) if old_score is not None and new_score is not None else None,
            "old_band": old_p.get("band"), "new_band": nr.get("A_probe_band"),
            "old_decision": old_p.get("decision"), "new_decision": nr.get("A_probe_decision"),
            "band_changed": old_p.get("band") != nr.get("A_probe_band"),
            "decision_changed": old_p.get("decision") != nr.get("A_probe_decision"),
        })
    _write_csv(STD_OUT / "probe_scaling_comparison.csv", comp)
    resized = [x for x in comp if x["resized"]]
    summary = {
        "n_total": len(comp), "n_resized": len(resized),
        "n_unchanged": len(comp) - len(resized),
        "resized_ids": [x["original_sample_id"] for x in resized],
        "unchanged_score_identical": all(
            x["score_delta"] == 0 for x in comp if not x["resized"]),
        "resized_mean_abs_delta": _mean([x["abs_score_delta"] for x in resized]),
        "resized_median_abs_delta": (round(statistics.median(
            [x["abs_score_delta"] for x in resized if x["abs_score_delta"] is not None]), 6)
            if resized else None),
        "resized_max_abs_delta": max(
            [x["abs_score_delta"] for x in resized if x["abs_score_delta"] is not None], default=None),
        "resized_mean_signed_delta": _mean([x["score_delta"] for x in resized]),
        "n_score_increased": sum(1 for x in resized if (x["score_delta"] or 0) > 0),
        "n_score_decreased": sum(1 for x in resized if (x["score_delta"] or 0) < 0),
        "n_band_changed": sum(1 for x in resized if x["band_changed"]),
        "n_decision_changed": sum(1 for x in resized if x["decision_changed"]),
        "decision_changed_ids": [x["original_sample_id"] for x in resized if x["decision_changed"]],
        "band_changed_ids": [x["original_sample_id"] for x in resized if x["band_changed"]],
        "old_decision_correct_n": sum(
            1 for x in comp if x["old_decision"] == x["label"]),
        "new_decision_correct_n": sum(
            1 for x in comp if x["new_decision"] == x["label"]),
    }
    _write_json(STD_OUT / "probe_scaling_summary.json", summary)
    # standard input performance stratified by resized vs unchanged in extension30
    ext = [r for r in rows if r["cohort"] == "extension30"]
    strat = []
    for flag in (True, False):
        sub = [r for r in ext if _bool(r.get("resized")) == flag]
        for group in ("A", "D", "E"):
            strat.append({"strata": "resized" if flag else "unchanged",
                          "table": "overall", **_overall_metrics(sub, group)})
        for group in ("B", "E"):
            strat.append({"strata": "resized" if flag else "unchanged",
                          "table": "local", **_local_metrics(sub, group)})
        for method in ("TruFor", "PIM", "CAT-Net"):
            m = _map_metrics(sub, method, "0.5")
            strat.append({"strata": "resized" if flag else "unchanged",
                          "table": "map", **m})
    _write_csv(STD_OUT / "scaling_stratified_metrics.csv", strat)
    return {"summary": summary, "comparison": comp, "stratified": strat}


def _merge_error_counts(old_ea, new_ea):
    out = collections.Counter()
    for ea in (old_ea, new_ea):
        for k, v in (ea.get("counts") or {}).items():
            out[k] += int(v)
    delivered = collections.Counter()
    pim = {}
    for ea in (old_ea, new_ea):
        for k, v in (ea.get("delivered_strong") or {}).items():
            delivered[k] += int(v)
        for k, v in (ea.get("delivered_candidates") or {}).items():
            delivered[k] += int(v)
        for grp, vals in (ea.get("pim_summary") or {}).items():
            if grp not in pim:
                pim[grp] = {"n": 0, "called_n": 0, "delivered_n": 0,
                            "delivered_hit_mask_n": 0, "called_edited_n": 0,
                            "called_edited_hit_mask_n": 0, "uncalled_edited_n": 0,
                            "uncalled_edited_potential_hit_n": 0,
                            "trigger_counts": collections.Counter(),
                            "role_counts": collections.Counter()}
            for k in ("n", "called_n", "delivered_n", "delivered_hit_mask_n",
                      "called_edited_n", "called_edited_hit_mask_n",
                      "uncalled_edited_n", "uncalled_edited_potential_hit_n"):
                pim[grp][k] += int(vals.get(k) or 0)
            for kk in ("trigger_counts", "role_counts"):
                pim[grp][kk].update(vals.get(kk) or {})
    pim_out = {}
    for grp, v in pim.items():
        v["trigger_counts"] = dict(v["trigger_counts"])
        v["role_counts"] = dict(v["role_counts"])
        v["uncalled_edited_potential_hit_rate"] = _rate(
            v["uncalled_edited_potential_hit_n"], v["uncalled_edited_n"])
        pim_out[grp] = v
    return {"counts": dict(out), "delivered": dict(delivered), "pim_summary": pim_out}


def _agent_behavior(rows):
    old_ea = _read_json(PILOT / "analysis/error_attribution.json")
    new_ea = _read_json(STD_EXP / "analysis_base/error_attribution.json")
    merged_err = _merge_error_counts(old_ea, new_ea)
    old_ab = _read_json(PILOT / "analysis/abstention_summary.json")
    new_ab = _read_json(STD_EXP / "analysis_base/abstention_summary.json")
    # combine abstention counters
    abst = {}
    for dim in ("overall", "local"):
        tot = active = system = 0
        prim = collections.Counter(); sub = collections.Counter()
        upper = collections.Counter(); assess = collections.Counter()
        cases = []
        for cohort, ab in (("original50", old_ab), ("extension30", new_ab)):
            x = ab.get(dim) or {}
            tot += int(x.get("total_abstain") or 0)
            active += int(x.get("active_abstain") or 0)
            system += int(x.get("system_failure") or 0)
            prim.update(x.get("primary_reason_counts") or {})
            sub.update(x.get("subreason_counts") or {})
            upper.update(x.get("upper_category_counts") or {})
            assess.update(x.get("assessment_counts") or {})
            for c in x.get("cases") or []:
                cases.append({"cohort": cohort, **c})
        abst[dim] = {
            "total_abstain": tot, "active_abstain": active,
            "system_failure": system,
            "primary_reason_counts": dict(prim),
            "subreason_counts": dict(sub),
            "upper_category_counts": dict(upper),
            "assessment_counts": dict(assess),
            "cases": cases,
        }
    # agent tool/trigger aggregation from base cost metrics
    old_cost = _read_json(PILOT / "analysis/cost_metrics.json")
    new_cost = _read_json(STD_EXP / "analysis_base/cost_metrics.json")
    tool_summary = {}
    for cohort, cm in (("original50", old_cost), ("extension30", new_cost), ("full80", None)):
        if cm is None:
            continue
        x = {}
        for group in ("D_fast", "E_deep"):
            g = cm.get(group) or {}
            x[group] = {
                "first_tool": g.get("first_tool"),
                "expert_call_count_distribution": g.get("expert_call_count_distribution"),
                "expert_tool_executions": g.get("expert_tool_executions"),
                "expert_calls_total": g.get("expert_calls_total"),
                "expert_calls_per_image": g.get("expert_calls_per_image"),
                "pim_called_n": g.get("pim_called_n"),
                "format_retries_total": g.get("format_retries_total"),
                "verdict_validation_failed_n": g.get("verdict_validation_failed_n"),
                "synthesis_completed_n": g.get("synthesis_completed_n"),
                "request_trigger_counts": g.get("request_trigger_counts"),
                "request_status_counts": g.get("request_status_counts"),
                "autonomous_addition_n": g.get("autonomous_addition_n"),
                "last_check_retest_n": g.get("last_check_retest_n"),
                "model_turns_mean": g.get("model_turns_mean"),
                "model_turns_p50": g.get("model_turns_p50"),
                "model_turns_p95": g.get("model_turns_p95"),
            }
        tool_summary[cohort] = x
    # pooled tool summary for full80
    full = {}
    for group in ("D_fast", "E_deep"):
        def merge_counter(key):
            c = collections.Counter()
            for cm in (old_cost, new_cost):
                v = (cm.get(group) or {}).get(key)
                if isinstance(v, dict):
                    c.update({str(k): int(x) for k, x in v.items()})
            return dict(c)
        full[group] = {
            "first_tool": merge_counter("first_tool"),
            "expert_call_count_distribution": merge_counter("expert_call_count_distribution"),
            "expert_tool_executions": merge_counter("expert_tool_executions"),
            "expert_calls_total": sum(int((cm.get(group) or {}).get("expert_calls_total") or 0)
                                      for cm in (old_cost, new_cost)),
            "pim_called_n": sum(int((cm.get(group) or {}).get("pim_called_n") or 0)
                                for cm in (old_cost, new_cost)),
            "format_retries_total": sum(int((cm.get(group) or {}).get("format_retries_total") or 0)
                                        for cm in (old_cost, new_cost)),
            "verdict_validation_failed_n": sum(int((cm.get(group) or {}).get("verdict_validation_failed_n") or 0)
                                               for cm in (old_cost, new_cost)),
            "synthesis_completed_n": sum(int((cm.get(group) or {}).get("synthesis_completed_n") or 0)
                                         for cm in (old_cost, new_cost)),
            "request_trigger_counts": merge_counter("request_trigger_counts"),
            "request_status_counts": merge_counter("request_status_counts"),
            "autonomous_addition_n": sum(int((cm.get(group) or {}).get("autonomous_addition_n") or 0)
                                         for cm in (old_cost, new_cost)),
            "last_check_retest_n": sum(int((cm.get(group) or {}).get("last_check_retest_n") or 0)
                                       for cm in (old_cost, new_cost)),
        }
    tool_summary["full80"] = full
    # per-image evidence adoption/uncalled summary from merged rows
    primary = [r for r in rows if _bool(r.get("score_primary"))]
    edited = [r for r in primary if r.get("local") == "Tampered"]
    def hit(r, m):
        return _bool(r.get(f"{m}_hit_0.5"))
    evidence = {
        "edited_n": len(edited),
        "existing_trufor_or_pim_hit_n": sum(1 for r in edited if hit(r, "TruFor") or hit(r, "PIM")),
        "existing_both_miss_n": sum(1 for r in edited if not hit(r, "TruFor") and not hit(r, "PIM")),
        "catnet_hit_n": sum(1 for r in edited if hit(r, "CAT-Net")),
        "existing_both_miss_cat_hit_n": sum(1 for r in edited if not hit(r, "TruFor") and not hit(r, "PIM") and hit(r, "CAT-Net")),
        "existing_hit_cat_miss_n": sum(1 for r in edited if (hit(r, "TruFor") or hit(r, "PIM")) and not hit(r, "CAT-Net")),
        "all_three_hit_n": sum(1 for r in edited if hit(r, "TruFor") and hit(r, "PIM") and hit(r, "CAT-Net")),
        "all_three_miss_n": sum(1 for r in edited if not hit(r, "TruFor") and not hit(r, "PIM") and not hit(r, "CAT-Net")),
        "existing_hit_but_e_local_not_correct_n": sum(
            1 for r in edited if (hit(r, "TruFor") or hit(r, "PIM"))
            and r.get("E_deep_local_outcome") != "correct"),
        "existing_hit_but_e_local_not_correct_ids": [
            r["sample_id"] for r in edited if (hit(r, "TruFor") or hit(r, "PIM"))
            and r.get("E_deep_local_outcome") != "correct"],
        "existing_both_miss_cat_hit_ids": [
            r["sample_id"] for r in edited if not hit(r, "TruFor") and not hit(r, "PIM") and hit(r, "CAT-Net")],
        "existing_both_miss_ids": [
            r["sample_id"] for r in edited if not hit(r, "TruFor") and not hit(r, "PIM")],
        "all_three_miss_ids": [
            r["sample_id"] for r in edited if not hit(r, "TruFor") and not hit(r, "PIM") and not hit(r, "CAT-Net")],
        "e_local_correct_n": sum(1 for r in primary if r.get("E_deep_local_outcome") == "correct"),
        "e_local_active_abstain_n": sum(1 for r in primary if r.get("E_deep_local_outcome") == "active_abstain"),
    }
    out = {
        "error_attribution_counts": merged_err["counts"],
        "delivered_candidates": merged_err["delivered"],
        "pim_summary": merged_err["pim_summary"],
        "abstention": abst,
        "tool_summary": tool_summary,
        "evidence": evidence,
    }
    _write_json(STD_OUT / "agent_behavior.json", out)
    return out


def main() -> int:
    global STD_OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=STD_EXP / "analysis80")
    args = ap.parse_args()
    STD_OUT = args.out.resolve()
    STD_OUT.mkdir(parents=True, exist_ok=True)
    rows = _merge_per_image()
    # write unified CSV
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    _write_csv(STD_OUT / "per_image_80.csv", rows, fields)
    _write_csv(STD_OUT / "per_image_76.csv",
               [r for r in rows if _bool(r.get("score_primary"))])
    _write_csv(STD_OUT / "per_image_cord4.csv",
               [r for r in rows if r.get("dataset") == "CORD"])
    cohort_tables = _build_cohort_tables(rows)
    loc_80 = _loc_combine_summaries()
    _write_json(STD_OUT / "localization_deep_80.json", loc_80)
    cost_rows = _cost_rows()
    pairs = _special_aiforge_pairs(rows)
    scaling = _special_scaling(rows)
    agent = _agent_behavior(rows)
    # CAT-Net complementarity merge from old/new catnet complementarity.json
    old_comp = _read_json(PILOT_CAT / "analysis/complementarity.json")
    new_comp = _read_json(STD_EXP / "analysis_catnet/complementarity.json")
    comp_summary = {
        "original50": {"edited_31": old_comp["edited_31"], "unedited_15": old_comp["unedited_15"]["thresholds"]},
        "extension30": {"edited_15": new_comp["edited_31"], "unedited_15": new_comp["unedited_15"]["thresholds"]},
    }
    _write_json(STD_OUT / "catnet_complementarity_summary.json", comp_summary)
    # Special document/face paired/per-dataset summaries
    doc_rows = [r for r in rows if r.get("dataset") in ("AIForge-Doc-v2", "DocTamper")]
    face_rows = [r for r in rows if r.get("dataset") in ("OpenForensics", "FFHQ-FM-GAN", "FFHQ-FM-Diffusion")]
    _write_csv(STD_OUT / "document_per_image.csv", doc_rows)
    _write_csv(STD_OUT / "face_per_image.csv", face_rows)
    # summary json
    summary = {
        "schema": "eval80_analysis_14173/1",
        "primary_n": sum(1 for r in rows if _bool(r.get("score_primary"))),
        "cord_observation_n": sum(1 for r in rows if r.get("dataset") == "CORD"),
        "truth_counts_full80": dict(collections.Counter(
            r.get("truth_group") for r in rows if _bool(r.get("score_primary")))),
        "label_counts_full80": dict(collections.Counter(
            r.get("label") for r in rows if _bool(r.get("score_primary")))),
        "local_counts_full80": dict(collections.Counter(
            r.get("local") for r in rows if _bool(r.get("score_primary")))),
        "localization_deep_80": loc_80,
        "probe_scaling_summary": scaling["summary"],
        "aiforge_pairs_n": len(pairs),
        "agent_evidence": agent["evidence"],
        "cohorts": {"original50": "§14.171 pilot50 results (unchanged inputs)",
                    "extension30": "§14.173 standardized eval30 six groups",
                    "full80": "original50 + extension30; CORD4 excluded from scored metrics"},
    }
    _write_json(STD_OUT / "summary.json", summary)
    print(json.dumps({
        "primary_n": summary["primary_n"], "truth_counts": summary["truth_counts_full80"],
        "label_counts": summary["label_counts_full80"],
        "local_counts": summary["local_counts_full80"],
        "aiforge_pairs": len(pairs),
        "scaling": {k: scaling["summary"][k] for k in (
            "n_resized", "n_unchanged", "resized_mean_abs_delta", "resized_max_abs_delta",
            "n_decision_changed", "decision_changed_ids")},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
