#!/usr/bin/env python3
"""§14.200.8 unified offline analysis for frozen benchmark2000 seven groups.

Reads only completed local records/traces/maps (no model/expert/GPU execution).
Uses eval_metrics_confusion_14199_8 exact definitions for overall/local metrics;
evaluates localization with explicit denominators (primary 783, direct pixel 482,
request 210, face polygon 91, Columbia weak 14, IMD ambiguity 3); produces paired
comparisons (McNemar exact + paired bootstrap), agent behaviour/adoption, failure
attribution and cost/cache analysis.

Outputs (under EXP and EXP/analysis):
  summary.json, metrics_by_group.csv, metrics_by_dataset.csv,
  metrics_by_domain.csv, metrics_by_truth.csv, metrics_by_breakdown.csv,
  per_image_wide.csv/json, per_image_long.csv/json, paired_comparison.csv,
  localization_analysis.csv, expert_adoption_analysis.csv,
  failure_analysis.csv, cost_analysis.csv, representative_cases.md/json.
"""
from __future__ import annotations
import argparse, collections, csv, json, math, random, re, statistics, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
import eval_metrics_confusion_14199_8 as M
from benchmark2000_analysis_features import (
    build_features, load_truth, load_samples, SYSTEM_FAILURE, GROUPS,
    OVERALL_GROUPS, LOCAL_GROUPS, AGENT_GROUPS, DEEP_GROUPS, CONTENT_ORDER,
)

OUT = C.ANALYSIS
SUBSET_DEFS = [
    ("primary_783", "localization_primary_metric_eligible", None),
    ("direct_pixel_482", "mask_subsets", "direct_pixel_mask"),
    ("request_edit_region_210", "mask_subsets", "request_edit_region"),
    ("face_polygon_region_91", "mask_subsets", "face_polygon_region"),
    ("columbia_weak_boundary_14", "mask_subsets", "columbia_weak_boundary"),
    ("imd2020_ambiguity_3", "mask_subsets", "imd2020_localization_ambiguity_observation"),
]


def r4(v):
    if v is None:
        return None
    try:
        return round(float(v), 4)
    except Exception:
        return None


def rate(a, b):
    if not b:
        return None
    return round(float(a) / float(b), 4)


def mean_or_zero(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    return sum(vals) / len(vals) if vals else 0.0


def safe_mean(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    return round(sum(vals) / len(vals), 4) if vals else None


def pct(n, d, k=4):
    return round(100.0 * n / d, k) if d else None


def wcsv(path, rows, fields=None):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        if rows:
            seen = []
            for r in rows:
                for k in r.keys():
                    if k not in seen:
                        seen.append(k)
            fields = seen
        else:
            fields = []
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def flatten(d, prefix=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            key = f"{prefix}{k}"
            if isinstance(v, dict) and k not in ("confusion", "raw_confusion", "formal_confusion"):
                out.update(flatten(v, key + "_"))
            elif isinstance(v, (list, dict)):
                out[key] = json.dumps(v, ensure_ascii=False, sort_keys=True)
            else:
                out[key] = v
    return out


def trajectory_row(feat, group, truth):
    sid = feat["sample_id"]
    row = {
        "group": group, "sample_id": sid,
        "truth_overall": truth.get("truth_overall"), "truth_local": truth.get("truth_local"),
        "formal_overall": feat.get("formal_overall"), "raw_overall": feat.get("raw_overall"),
        "formal_local": feat.get("formal_local"), "raw_local": feat.get("raw_local"),
        "local_applicable": bool(feat.get("local_applicable")),
        "system_failure": bool(feat.get("system_failure")),
    }
    to = feat.get("truth_overall")
    fo = feat.get("formal_overall")
    if group in OVERALL_GROUPS and to in ("Real", "Fake"):
        if fo == SYSTEM_FAILURE:
            row["overall_state"] = "system_failure"
        elif fo == "Uncertain":
            row["overall_state"] = "abstain"
        elif fo == to:
            row["overall_state"] = "correct"
        else:
            row["overall_state"] = "wrong"
    else:
        row["overall_state"] = "not_applicable"
    tl = feat.get("truth_local")
    fl = feat.get("formal_local")
    if group in LOCAL_GROUPS and tl in ("Tampered", "Not tampered"):
        if fl == SYSTEM_FAILURE:
            row["local_state"] = "system_failure"
        elif fl == "Uncertain":
            row["local_state"] = "abstain"
        elif fl == tl:
            row["local_state"] = "correct"
        else:
            row["local_state"] = "wrong"
    else:
        row["local_state"] = "not_applicable"
    return row


def overall_block(features, group, truth, sids):
    rows = []
    for sid in sids:
        f = features[group][sid]
        t = truth[sid]
        if t.get("truth_overall") not in ("Real", "Fake"):
            continue
        rows.append({"sample_id": sid, "truth_overall": t["truth_overall"],
                     "formal_overall": f.get("formal_overall"),
                     "raw_overall": f.get("raw_overall")})
    if group not in OVERALL_GROUPS:
        return {"applicable": False, "reason": "group_has_no_formal_overall_verdict",
                "n": len(rows),
                "formal_verdict_counts": dict(collections.Counter(str(r["formal_overall"]) for r in rows))}
    formal = M.overall_class_metrics(rows, "formal_overall", "truth_overall")
    raw = M.overall_class_metrics(rows, "raw_overall", "truth_overall")
    for block in (formal, raw):
        block["macro_f1"] = r4(mean_or_zero([block.get("real_f1"), block.get("fake_f1")])) if block.get("n") else None
        block["balanced_accuracy"] = r4(mean_or_zero([block.get("real_recall"), block.get("fake_recall")])) if block.get("n") else None
        block["coverage"] = r4((block["n"] - block["abstain"] - block["system_failure"]) / block["n"]) if block.get("n") else None
    return {"applicable": True, "n": len(rows), "formal": formal, "raw": raw,
            "formal_verdict_counts": dict(collections.Counter(str(r["formal_overall"]) for r in rows)),
            "raw_verdict_counts": dict(collections.Counter(str(r["raw_overall"]) for r in rows))}


def joint_block(features, group, truth, sids):
    if group not in LOCAL_GROUPS and group not in OVERALL_GROUPS:
        return None
    if group not in LOCAL_GROUPS:
        return None
    counts = collections.Counter()
    for sid in sids:
        f = features[group][sid]
        t = truth[sid]
        if t.get("truth_overall") not in ("Real", "Fake") or t.get("truth_local") not in ("Tampered", "Not tampered"):
            continue
        o_st = trajectory_row(f, group, t)["overall_state"]
        l_st = trajectory_row(f, group, t)["local_state"]
        counts[f"{o_st}|{l_st}"] += 1
        if group in OVERALL_GROUPS:
            if o_st == "correct" and l_st == "correct":
                counts["both_correct"] += 1
            elif o_st == "correct" and l_st != "correct":
                counts["overall_correct_local_wrong_or_abstain"] += 1
            elif o_st != "correct" and l_st == "correct":
                counts["overall_wrong_or_abstain_local_correct"] += 1
            if o_st == "correct" and l_st == "wrong":
                counts["overall_correct_local_wrong"] += 1
            if o_st == "wrong" and l_st == "correct":
                counts["overall_wrong_local_correct"] += 1
            if o_st == "abstain":
                counts["overall_abstain"] += 1
            if l_st == "abstain":
                counts["local_abstain"] += 1
            if o_st == "correct" and l_st == "system_failure":
                counts["overall_correct_local_sf"] += 1
            if o_st == "system_failure" and l_st == "correct":
                counts["overall_sf_local_correct"] += 1
    n = sum(v for k, v in counts.items() if "|" in k)
    return {
        "n_joint": n,
        "both_correct": counts.get("both_correct", 0),
        "both_correct_rate": rate(counts.get("both_correct", 0), n),
        "overall_correct_local_wrong": counts.get("overall_correct_local_wrong", 0),
        "overall_correct_local_wrong_rate": rate(counts.get("overall_correct_local_wrong", 0), n),
        "overall_wrong_local_correct": counts.get("overall_wrong_local_correct", 0),
        "overall_wrong_local_correct_rate": rate(counts.get("overall_wrong_local_correct", 0), n),
        "overall_correct_local_abstain": counts.get("correct|abstain", 0),
        "overall_correct_local_sf": counts.get("correct|system_failure", 0),
        "overall_wrong_local_correct": counts.get("wrong|correct", 0),
        "overall_abstain_local_correct": counts.get("abstain|correct", 0),
        "overall_sf_local_correct": counts.get("system_failure|correct", 0),
        "overall_correct_local_wrong_or_abstain": counts.get("overall_correct_local_wrong_or_abstain", 0),
        "overall_wrong_or_abstain_local_correct": counts.get("overall_wrong_or_abstain_local_correct", 0),
        "transition_counts": {k.replace("|", "__"): v for k, v in sorted(counts.items()) if "|" in k},
    }


def local_block(features, group, truth, sids):
    rows = []
    for sid in sids:
        f = features[group][sid]
        t = truth[sid]
        if t.get("truth_local") not in ("Tampered", "Not tampered"):
            continue
        rows.append({"sample_id": sid, "truth_local": t["truth_local"],
                     "truth_overall": t.get("truth_overall"),
                     "formal_local": f.get("formal_local"),
                     "raw_local": f.get("raw_local"),
                     "formal_overall": f.get("formal_overall")})
    if group not in LOCAL_GROUPS:
        return {"applicable": False, "reason": "group_has_no_formal_local_verdict", "n": len(rows)}
    formal = M.local_detection_metrics(rows, "formal_local", "truth_local")
    raw = M.local_detection_metrics(rows, "raw_local", "truth_local")
    # local metrics correct both_correct only for groups that also have overall; keep separate joint block
    if group not in OVERALL_GROUPS:
        formal["both_correct_note"] = "overall verdict not applicable for this single local expert; use joint_block of agent groups"
    return {"applicable": True, "n": len(rows), "formal": formal, "raw": raw,
            "formal_verdict_counts": dict(collections.Counter(str(r["formal_local"]) for r in rows)),
            "raw_verdict_counts": dict(collections.Counter(str(r["raw_local"]) for r in rows))}


def subset_match(feat, subset):
    name, key, val = subset
    if name == "primary_783":
        return bool(feat.get("localization", {}).get("primary_eligible"))
    return val in (feat.get("mask_subsets") or [])


def loc_method_def():
    return {
        "B_trufor": [("raw_expert_map", "TruFor map>=0.5 pixel mask / high-pixel bbox"),
                     ("candidate_top1", "TruFor top response candidate region"),
                     ("candidate_any", "any TruFor candidate region")],
        "C_pim": [("raw_expert_map", "PIM response>=0.5 pixel mask / high-pixel bbox"),
                  ("candidate_top1", "PIM top response candidate region"),
                  ("candidate_any", "any PIM candidate region")],
        "G_auto_deep": [("final_prediction", "G final valid suspicious_regions (best region)"),
                        ("final_prediction_raw", "G raw submitted suspicious_regions"),
                        ("candidate_top1", "evidence candidate top1"),
                        ("candidate_any", "any evidence candidate")],
        "D_fixed_dual": [("final_prediction", "D final valid suspicious_regions (best region)"),
                         ("final_prediction_raw", "D raw submitted suspicious_regions"),
                         ("candidate_top1", "evidence candidate top1"),
                         ("candidate_any", "any evidence candidate")],
        "E_fixed_triple": [("final_prediction", "E final valid suspicious_regions (best region)"),
                           ("final_prediction_raw", "E raw submitted suspicious_regions"),
                           ("candidate_top1", "evidence candidate top1"),
                           ("candidate_any", "any evidence candidate")],
        "F_fast": [("final_prediction", "F final suspicious_regions (fast has no formal local verdict)"),
                   ("candidate_top1", "evidence candidate top1"),
                   ("candidate_any", "any evidence candidate")],
    }


def loc_values_for(feat, group, method):
    loc = feat.get("localization") or {}
    if not loc.get("has_mask"):
        return None
    if method == "raw_expert_map":
        rm = loc.get("raw_map")
        if not rm:
            return None
        return {"iou_bbox": rm.get("iou_bbox") if rm.get("has_high") else 0.0,
                "iou_mask": rm.get("map_pixel_iou"),
                "map_pixel_iou": rm.get("map_pixel_iou"),
                "hit_bbox": bool(rm.get("hit")),
                "hit_mask": (rm.get("map_pixel_iou") or 0.0) >= 0.1,
                "predicted_any": bool(rm.get("has_high")),
                "high_fraction": rm.get("high_fraction"),
                "peak": rm.get("peak"),
                "reliability_mean": rm.get("reliability_mean"),
                "reliability_p10": rm.get("reliability_p10")}
    if method in ("candidate_top1", "candidate_any"):
        if method == "candidate_top1":
            c = loc.get("candidate_top1")
            if not c:
                return {"iou_bbox": 0.0, "iou_mask": 0.0, "map_pixel_iou": None,
                        "hit_bbox": False, "hit_mask": False, "predicted_any": False,
                        "high_fraction": None, "peak": None}
            return {"iou_bbox": c.get("iou_bbox") or 0.0, "iou_mask": c.get("iou_mask") or 0.0,
                    "map_pixel_iou": None, "hit_bbox": bool(c.get("gt_hit")),
                    "hit_mask": (c.get("iou_mask") or 0.0) >= 0.1,
                    "predicted_any": True, "high_fraction": None, "peak": None}
        ca = loc.get("candidate_any") or {}
        cs = loc.get("candidates") or []
        return {"iou_bbox": ca.get("iou_bbox") or 0.0, "iou_mask": ca.get("iou_mask") or 0.0,
                "map_pixel_iou": None, "hit_bbox": bool(ca.get("hit")),
                "hit_mask": (ca.get("iou_mask") or 0.0) >= 0.1,
                "predicted_any": any(c.get("bbox_normalized_1000") for c in cs),
                "high_fraction": None, "peak": None}
    if method in ("final_prediction", "final_prediction_raw"):
        key = "final_valid" if method == "final_prediction" else "final_raw"
        fv = loc.get(key) or {}
        return {"iou_bbox": fv.get("any_iou_bbox") or 0.0,
                "iou_mask": fv.get("any_iou_mask") or 0.0,
                "map_pixel_iou": None,
                "hit_bbox": bool(fv.get("any_hit")),
                "hit_mask": (fv.get("any_iou_mask") or 0.0) >= 0.1,
                "predicted_any": int(fv.get("regions_n") or 0) > 0,
                "high_fraction": None, "peak": None,
                "regions_n": int(fv.get("regions_n") or 0),
                "top1_iou_bbox": fv.get("top1_iou_bbox"),
                "top1_iou_mask": fv.get("top1_iou_mask")}
    return None


def aggregate_loc(vals):
    n = len(vals)
    if not n:
        return {"denominator_n": 0}
    def nums(k):
        return [float(v.get(k) if v.get(k) is not None else 0.0) for v in vals]
    ib = nums("iou_bbox"); im = nums("iou_mask")
    mpi = [float(v.get("map_pixel_iou") or 0.0) for v in vals if v.get("map_pixel_iou") is not None]
    out = {
        "denominator_n": n,
        "predicted_any_n": sum(1 for v in vals if v.get("predicted_any")),
        "predicted_any_rate": rate(sum(1 for v in vals if v.get("predicted_any")), n),
        "iou_bbox_mean": r4(sum(ib) / n),
        "iou_mask_mean": r4(sum(im) / n),
        "map_pixel_iou_mean": r4(sum(mpi) / len(mpi)) if mpi else None,
        "hit_bbox_n": sum(1 for v in vals if v.get("hit_bbox")),
        "hit_bbox_rate": rate(sum(1 for v in vals if v.get("hit_bbox")), n),
        "hit_mask_n": sum(1 for v in vals if v.get("hit_mask")),
        "hit_mask_rate": rate(sum(1 for v in vals if v.get("hit_mask")), n),
    }
    for th in (0.1, 0.25, 0.5, 0.75):
        out[f"bbox_iou_ge_{th}_n"] = sum(1 for x in ib if x >= th)
        out[f"bbox_iou_ge_{th}_rate"] = rate(sum(1 for x in ib if x >= th), n)
    for th in (0.1, 0.25, 0.5):
        out[f"mask_iou_ge_{th}_n"] = sum(1 for x in im if x >= th)
        out[f"mask_iou_ge_{th}_rate"] = rate(sum(1 for x in im if x >= th), n)
    peaks = [v.get("peak") for v in vals if isinstance(v.get("peak"), (int, float))]
    if peaks:
        out["peak_mean"] = r4(sum(peaks) / len(peaks))
        out["high_fraction_mean"] = r4(mean_or_zero([v.get("high_fraction") for v in vals]))
    rel = [v.get("reliability_mean") for v in vals if isinstance(v.get("reliability_mean"), (int, float))]
    if rel:
        out["reliability_mean"] = r4(sum(rel) / len(rel))
        out["reliability_p10_mean"] = r4(mean_or_zero([v.get("reliability_p10") for v in vals]))
    return out


def localization_rows(features, truth, sids):
    rows = []
    method_def = loc_method_def()
    edited_mask = [sid for sid in sids if truth[sid].get("truth_local") == "Tampered"
                   and truth[sid].get("mask_rel")]
    for group in GROUPS:
        for method, desc in method_def.get(group, []):
            # explicit subsets
            for subset in SUBSET_DEFS:
                vals = []
                for sid in edited_mask:
                    f = features[group][sid]
                    if not subset_match(f, subset):
                        continue
                    v = loc_values_for(f, group, method)
                    if v is not None:
                        vals.append(v)
                agg = aggregate_loc(vals)
                rows.append({"group": group, "source": method, "definition": desc,
                             "subset": subset[0], "dataset": "",
                             "subset_basis": "truth_frozen_field:" + subset[1],
                             **agg})
            # dataset breakdown on primary_783
            for ds in sorted({truth[sid]["dataset"] for sid in edited_mask}):
                vals = []
                for sid in edited_mask:
                    f = features[group][sid]
                    if truth[sid].get("dataset") != ds:
                        continue
                    if not subset_match(f, SUBSET_DEFS[0]):
                        continue
                    v = loc_values_for(f, group, method)
                    if v is not None:
                        vals.append(v)
                if vals:
                    rows.append({"group": group, "source": method, "definition": desc,
                                 "subset": "primary_783", "dataset": ds,
                                 "subset_basis": "truth_frozen_field:localization_primary_metric_eligible",
                                 **aggregate_loc(vals)})
            # primary_783 by mask_kind
            for mk in sorted({truth[sid]["mask_kind"] for sid in edited_mask}):
                vals = []
                for sid in edited_mask:
                    f = features[group][sid]
                    if truth[sid].get("mask_kind") != mk:
                        continue
                    if not subset_match(f, SUBSET_DEFS[0]):
                        continue
                    v = loc_values_for(f, group, method)
                    if v is not None:
                        vals.append(v)
                if vals:
                    rows.append({"group": group, "source": method, "definition": desc,
                                 "subset": "primary_783", "dataset": f"mask_kind:{mk}",
                                 "subset_basis": "truth_frozen_field:mask_kind",
                                 **aggregate_loc(vals)})
    return rows


def evidence_strength_bin(feat, group):
    loc = feat.get("localization") or {}
    if group in ("B_trufor", "C_pim"):
        key = "trufor" if group == "B_trufor" else "pim"
        strong = bool(feat.get(f"{key}_strong_candidate"))
        cands = feat.get(f"{key}_candidates") or []
        raw_high = (loc.get("raw_map") or {}).get("has_high") if loc else None
        if strong:
            return "strong_candidate"
        if raw_high:
            return "high_response_no_strong_candidate"
        return "low_response"
    ev = feat.get("evidence_profile") or {}
    if ev.get("strong_candidate_count", 0) > 0:
        return "strong_candidate"
    if ev.get("dual_same_region_present"):
        return "dual_same_region"
    if ev.get("local_experts_conflict"):
        return "local_experts_conflict"
    # use evidence audited flags
    ea = feat.get("evidence_audit") or {}
    if ea.get("strong_local_candidate_present") or ea.get("strong_trufor_candidate_present") or ea.get("strong_pim_candidate_present"):
        return "strong_candidate"
    if ea.get("high_response_low_reliability_present"):
        return "high_response_low_reliability"
    if ea.get("low_response_present") or ev.get("low_response_present"):
        return "low_response"
    if ev.get("trufor_called") or ev.get("pim_called"):
        return "local_measured_no_strong"
    return "not_measured_or_other"


def spatial_relation_bin(feat):
    ev = feat.get("evidence_profile") or {}
    if ev.get("dual_same_region_present"):
        return "dual_same_region"
    if ev.get("spatial_relation_present"):
        rels = ev.get("spatial_relation_counts") or {}
        return "spatial_relation:" + (";".join(sorted(rels.keys())) if rels else "present")
    if ev.get("local_experts_conflict"):
        return "local_experts_conflict"
    return "none"


def area_bin(v):
    if v is None:
        return "weak_or_none"
    if v < 0.02:
        return "small_lt_2pct"
    if v <= 0.15:
        return "medium_2_15pct"
    return "large_gt_15pct"


def metric_summary_for_rows(features, group, truth, sids):
    over = overall_block(features, group, truth, sids)
    loc = local_block(features, group, truth, sids)
    # localization summary for main source/subset primary
    method_def = loc_method_def().get(group, [])
    loc_summary = {}
    if method_def:
        primary_method = method_def[0][0]
        if group in ("B_trufor", "C_pim"):
            primary_method = "raw_expert_map"
        elif group in ("G_auto_deep", "D_fixed_dual", "E_fixed_triple", "F_fast"):
            primary_method = "final_prediction"
        vals = []
        for sid in sids:
            f = features[group][sid]
            if truth[sid].get("truth_local") != "Tampered" or not f.get("localization", {}).get("has_mask"):
                continue
            if not subset_match(f, SUBSET_DEFS[0]):
                continue
            v = loc_values_for(f, group, primary_method)
            if v is not None:
                vals.append(v)
        loc_summary = {"primary_source": primary_method, "subset": "primary_783",
                       **aggregate_loc(vals)}
    return {"overall": over, "local": loc, "joint": joint_block(features, group, truth, sids),
            "localization_primary": loc_summary}


def flatten_metrics_row(group, dimension, stratum, n, block):
    row = {"group": group, "dimension": dimension, "stratum": stratum, "n": n}
    over = block.get("overall") or {}
    if over.get("applicable"):
        for mode in ("formal", "raw"):
            b = over.get(mode) or {}
            for k in ("accuracy", "macro_f1", "balanced_accuracy", "coverage",
                      "real_precision", "real_recall", "real_f1",
                      "fake_precision", "fake_recall", "fake_f1",
                      "real_tp", "real_fp", "real_abstain", "real_system_failure",
                      "fake_tp", "fake_fn_as_real", "fake_abstain", "fake_system_failure",
                      "abstain", "system_failure", "correct", "wrong", "n"):
                row[f"overall_{mode}_{k}"] = b.get(k)
    loc = block.get("local") or {}
    if loc.get("applicable"):
        for mode in ("formal", "raw"):
            b = loc.get(mode) or {}
            for k in ("precision", "recall", "f1", "accuracy", "tp", "fp", "tn", "fn",
                      "fn_explicit_not_tampered", "fn_uncertain", "fn_system_failure",
                      "abstain", "system_failure", "tampered_detection_rate",
                      "unedited_fp_rate", "n", "edited_n", "unedited_n"):
                row[f"local_{mode}_{k}"] = b.get(k)
    joint = block.get("joint")
    if joint:
        for k in ("both_correct", "both_correct_rate", "overall_correct_local_wrong",
                  "overall_wrong_local_correct", "overall_correct_local_abstain",
                  "overall_abstain_local_correct", "overall_correct_local_sf",
                  "overall_sf_local_correct"):
            row[f"joint_{k}"] = joint.get(k)
    lp = block.get("localization_primary") or {}
    for k in ("denominator_n", "iou_bbox_mean", "iou_mask_mean", "map_pixel_iou_mean",
              "hit_bbox_rate", "hit_mask_rate", "bbox_iou_ge_0.1_rate",
              "mask_iou_ge_0.1_rate", "predicted_any_rate", "peak_mean"):
        row[f"loc_{k}"] = lp.get(k)
    return row


def breakdown_tables(features, truth, sids):
    dimensions = {
        "dataset": lambda sid, f: truth[sid].get("dataset"),
        "domain": lambda sid, f: truth[sid].get("content_class"),
        "module": lambda sid, f: truth[sid].get("module"),
        "truth_group": lambda sid, f: truth[sid].get("truth_group"),
        "truth_overall": lambda sid, f: truth[sid].get("truth_overall"),
        "truth_local": lambda sid, f: truth[sid].get("truth_local"),
        "edit_method": lambda sid, f: truth[sid].get("edit_method"),
        "generator": lambda sid, f: truth[sid].get("generator"),
        "era_bin": lambda sid, f: truth[sid].get("era_bin"),
        "mask_kind": lambda sid, f: truth[sid].get("mask_kind"),
        "mask_area_bin": lambda sid, f: area_bin(truth[sid].get("mask_area_ratio")),
        "history_seen_unseen": lambda sid, f: "unseen" if truth[sid].get("history_unseen_dataset") else "seen",
        "evidence_strength_bin": lambda sid, f: evidence_strength_bin(f, f["group"]),
        "dual_expert_spatial_relation": lambda sid, f: spatial_relation_bin(f),
    }
    out = {}
    all_rows = []
    for dim, fn in dimensions.items():
        rows = []
        for group in GROUPS:
            strata = collections.defaultdict(list)
            for sid in sids:
                val = fn(sid, features[group][sid])
                if val is None:
                    val = "unknown"
                strata[str(val)].append(sid)
            for stratum, ss in sorted(strata.items()):
                block = metric_summary_for_rows(features, group, truth, ss)
                rows.append(flatten_metrics_row(group, dim, stratum, len(ss), block))
        out[dim] = rows
        all_rows.extend(rows)
    return out, all_rows


# ---------------- Agent behavior / evidence adoption ----------------
def citation_count(text):
    if not text:
        return 0
    return len(set(re.findall(r"E-[0-9a-f]{10}", str(text))))


def adoption_row(feat, truth, group):
    sid = feat["sample_id"]
    t = truth[sid]
    ev = feat.get("evidence_profile") or {}
    cands = feat.get("evidence_candidates_gt") or []
    strong = [c for c in cands if c.get("strong_candidate")]
    strong_gt_hit = [c for c in strong if c.get("gt_hit")]
    strong_fp = [c for c in strong if not c.get("gt_hit")]
    ev_text = " ".join(str(x or "") for x in (
        feat.get("report_text"), feat.get("reasoning_text"), feat.get("synthesis_text")))
    cited = citation_count(ev_text)
    cited_ids = sorted(set(re.findall(r"E-[0-9a-f]{10}", ev_text)))
    ab = feat.get("abstention") or {}
    ab_over = ab.get("overall") or {}
    ab_local = ab.get("local") or {}
    sem_codes = sorted(set((ab_over.get("semantic_matched_codes") or []) + (ab_local.get("semantic_matched_codes") or [])))
    conflict_codes = [c for c in sem_codes if any(k in c for k in (
        "conflict", "visual_only", "visual_conflict", "low_response", "unadopted"))]
    visual_conflict = bool(conflict_codes)
    fin_over = feat.get("formal_overall")
    fin_local = feat.get("formal_local")
    sys_fail = bool(feat.get("system_failure"))
    accepted = bool(feat.get("verdict_accepted", False))
    local_tampered = fin_local == "Tampered"
    overall_fake = fin_over == "Fake" or "Fake" in str(feat.get("verdict"))
    low_response = bool(ev.get("low_response_present")) or evidence_strength_bin(feat, group) in ("low_response", "not_measured_or_other")
    strong_hit_adopted = bool(strong_gt_hit and (local_tampered or overall_fake or fin_over == "Fake"))
    strong_hit_not_adopted = bool(strong_gt_hit and not strong_hit_adopted)
    strong_fp_correct_excluded = bool(strong_fp and not local_tampered and fin_over != "Fake" and not sys_fail)
    strong_fp_wrong_adopted = bool(strong_fp and (local_tampered or fin_over == "Fake"))
    weak_over_adoption = bool((not strong) and (local_tampered or (fin_over == "Fake" and t.get("truth_overall") == "Real")))
    low_response_abstain = bool(low_response and not strong and fin_over == "Uncertain")
    early_stop = bool((feat.get("behavior") or {}).get("halting_reason") == "model_concluded")
    reasonable_abstain = bool(fin_over == "Uncertain" and early_stop and not sys_fail and ab_over.get("model_active_abstention", False))
    # PIM incremental evidence
    pim_called = bool(ev.get("pim_called"))
    pim_new_cands = sum(1 for c in cands if isinstance(c, dict) and "pim" in (c.get("sources") or []) and "trufor" not in (c.get("sources") or []))
    pim_increment = bool(pim_called and (pim_new_cands > 0 or ev.get("dual_same_region_present") or ev.get("spatial_relation_present")))
    return {
        "group": group, "sample_id": sid,
        "dataset": t.get("dataset"), "truth_overall": t.get("truth_overall"),
        "truth_local": t.get("truth_local"),
        "formal_overall": fin_over, "formal_local": fin_local,
        "system_failure": sys_fail, "verdict_accepted": accepted,
        "strong_candidate_n": len(strong),
        "strong_gt_hit_n": len(strong_gt_hit), "strong_false_positive_n": len(strong_fp),
        "strong_hit_adopted": strong_hit_adopted,
        "strong_hit_not_adopted": strong_hit_not_adopted,
        "strong_fp_correctly_excluded": strong_fp_correct_excluded,
        "strong_fp_wrongly_adopted": strong_fp_wrong_adopted,
        "weak_evidence_over_adoption": weak_over_adoption,
        "low_response_no_strong_abstain": low_response_abstain,
        "visual_expert_conflict": visual_conflict,
        "conflict_codes": ";".join(conflict_codes),
        "early_stop_model_concluded": early_stop,
        "reasonable_abstention": reasonable_abstain,
        "evidence_ids_available_n": len(ev.get("evidence_ids") or []),
        "evidence_ids_cited_n": cited,
        "cited_ids": ";".join(cited_ids),
        "evidence_check_status": (feat.get("behavior") or {}).get("evidence_check_status") or feat.get("evidence_check_status"),
        "evidence_citation_pass": (feat.get("behavior") or {}).get("evidence_check_status") == "pass",
        "pim_called": pim_called, "pim_new_candidate_n": pim_new_cands,
        "pim_increment": pim_increment,
        "pim_has_high_response": (feat.get("_pim_record") or {}).get("has_high_response") if isinstance(feat.get("_pim_record"), dict) else None,
        "dual_same_region_present": ev.get("dual_same_region_present", False),
        "local_experts_conflict": ev.get("local_experts_conflict", False),
        "first_tool": ev.get("first_tool"),
        "executed_order": ">".join(map(str, ev.get("order") or feat.get("executed_order") or [])),
        "error_corrected": bool((feat.get("behavior") or {}).get("error_corrected") or (feat.get("behavior") or {}).get("local_error_corrected")),
        "format_retry": bool((feat.get("behavior") or {}).get("format_retry_present")),
        "corrected_calls_executed": bool((feat.get("behavior") or {}).get("corrected_calls_executed")),
        "abstention_kind_overall": ab_over.get("abstention_kind"),
        "abstention_cause_group_overall": ab_over.get("cause_group"),
        "abstention_semantic_codes": ";".join(sem_codes),
        "attribution_method": "automatic_rule_and_runtime_semantic_audit_no_manual_review",
    }


def agent_behavior_summary(adoption_rows, features, truth, sids):
    out = {}
    for group in AGENT_GROUPS:
        rows = [r for r in adoption_rows if r["group"] == group]
        n = len(rows)
        if not n:
            continue
        first = collections.Counter(r["first_tool"] for r in rows if r["first_tool"])
        calls = collections.Counter()
        tool_call_n = collections.Counter()
        trigger_totals = collections.Counter()
        last_check_retests = 0
        pim_review_calls = 0
        retest_n = 0
        for sid in sids:
            f = features[group][sid]
            ev = f.get("evidence_profile") or {}
            order = ev.get("order") or []
            calls[len(order)] += 1
            for tool in ("probe", "trufor", "pim"):
                if tool in order:
                    tool_call_n[tool] += 1
            b = f.get("behavior") or {}
            for k, v in (b.get("investigation_triggers") or {}).items():
                trigger_totals[k] += int(v)
            last_check_retests += int(b.get("last_check_retests") or 0)
            pim_review_calls += int(b.get("pim_review_calls") or 0)
            retest_n += len(b.get("retest_events") or [])
        total_calls = sum(k * v for k, v in calls.items())
        out[group] = {
            "n": n,
            "first_call_counts": dict(first),
            "first_call_rates": {k: rate(v, n) for k, v in sorted(first.items())},
            "tool_call_n": dict(tool_call_n),
            "tool_call_rates": {k: rate(tool_call_n.get(k, 0), n) for k in ("probe", "trufor", "pim")},
            "avg_expert_calls": round(total_calls / n, 3) if n else None,
            "expert_calls_distribution": dict(sorted(calls.items())),
            "active_retest_events_n": retest_n,
            "active_retest_rate_per_image": round(retest_n / n, 3) if n else None,
            "last_check_triggered_retests_n": last_check_retests,
            "pim_review_calls_n": pim_review_calls,
            "investigation_trigger_totals": dict(trigger_totals),
            "strong_hit_n": sum(1 for r in rows if r["strong_gt_hit_n"] > 0),
            "strong_hit_adopted_n": sum(1 for r in rows if r["strong_hit_adopted"]),
            "strong_hit_not_adopted_n": sum(1 for r in rows if r["strong_hit_not_adopted"]),
            "strong_hit_adoption_rate": rate(sum(1 for r in rows if r["strong_hit_adopted"]),
                                             sum(1 for r in rows if r["strong_gt_hit_n"] > 0)),
            "strong_fp_n": sum(1 for r in rows if r["strong_false_positive_n"] > 0),
            "strong_fp_correctly_excluded_n": sum(1 for r in rows if r["strong_fp_correctly_excluded"]),
            "strong_fp_wrongly_adopted_n": sum(1 for r in rows if r["strong_fp_wrongly_adopted"]),
            "weak_over_adoption_n": sum(1 for r in rows if r["weak_evidence_over_adoption"]),
            "low_response_no_strong_abstain_n": sum(1 for r in rows if r["low_response_no_strong_abstain"]),
            "visual_expert_conflict_n": sum(1 for r in rows if r["visual_expert_conflict"]),
            "early_stop_model_concluded_n": sum(1 for r in rows if r["early_stop_model_concluded"]),
            "reasonable_abstention_n": sum(1 for r in rows if r["reasonable_abstention"]),
            "evidence_citation_pass_n": sum(1 for r in rows if r["evidence_citation_pass"]),
            "evidence_citation_pass_rate": rate(sum(1 for r in rows if r["evidence_citation_pass"]), n),
            "evidence_cited_any_n": sum(1 for r in rows if r["evidence_ids_cited_n"] > 0),
            "error_corrected_n": sum(1 for r in rows if r["error_corrected"]),
            "format_retry_n": sum(1 for r in rows if r["format_retry"]),
            "pim_called_n": sum(1 for r in rows if r["pim_called"]),
            "pim_increment_n": sum(1 for r in rows if r["pim_increment"]),
            "pim_increment_rate_when_called": rate(sum(1 for r in rows if r["pim_increment"]),
                                                   sum(1 for r in rows if r["pim_called"])),
            "pim_new_candidates_total": sum(r["pim_new_candidate_n"] for r in rows),
            "system_failure_n": sum(1 for r in rows if r["system_failure"]),
            "attribution_note": "counts are automatic objective/rule-based; conflict/semantic labels come from runtime semantic_audit, not human review",
        }
    return out


# ---------------- Paired comparisons ----------------
def _overall_counts_for_boot(rows):
    # rows list of (truth, correct bool) for Real/Fake
    n_real = sum(1 for t, _ in rows if t == "Real")
    n_fake = sum(1 for t, _ in rows if t == "Fake")
    tp_real = sum(1 for t, c in rows if t == "Real" and c)
    tp_fake = sum(1 for t, c in rows if t == "Fake" and c)
    pred_real_pos = sum(1 for t, c, p in [] )


def macro_f1_from_counts(rows):
    """rows list of dict with truth_overall (Real/Fake) and pred in Real/Fake/other."""
    n_r = n_f = 0
    tp_r = tp_f = 0
    pred_r = pred_f = 0
    for r in rows:
        t = r.get("truth_overall"); p = r.get("pred")
        if t == "Real":
            n_r += 1
        elif t == "Fake":
            n_f += 1
        if p == "Real":
            pred_r += 1
            if t == "Real":
                tp_r += 1
        elif p == "Fake":
            pred_f += 1
            if t == "Fake":
                tp_f += 1
    def prf(tp, pred_pos, truth_pos):
        p = tp / pred_pos if pred_pos else 0.0
        r = tp / truth_pos if truth_pos else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        return p, r, f
    pr = prf(tp_r, pred_r, n_r)
    pf = prf(tp_f, pred_f, n_f)
    return (pr[2] + pf[2]) / 2.0, pr, pf


def bootstrap_macro_f1_ci(rows_a, rows_b, seed=0, n_boot=1000):
    """Paired bootstrap CI for macro-F1(B)-macro-F1(A) in pp."""
    n = len(rows_a)
    if n == 0:
        return None
    rng = random.Random(seed)
    diffs = []
    base_a = list(rows_a)
    base_b = list(rows_b)
    for _ in range(n_boot):
        sample_idx = [rng.randrange(n) for _ in range(n)]
        sa = [base_a[i] for i in sample_idx]
        sb = [base_b[i] for i in sample_idx]
        fa = macro_f1_from_counts(sa)[0]
        fb = macro_f1_from_counts(sb)[0]
        diffs.append((fb - fa) * 100.0)
    diffs.sort()
    lo = diffs[int(0.025 * (len(diffs) - 1))]
    hi = diffs[int(0.975 * (len(diffs) - 1))]
    return round(lo, 2), round(hi, 2)


def overall_pair(features, truth, sids, ga, gb):
    ids = [sid for sid in sids if truth[sid].get("truth_overall") in ("Real", "Fake")]
    ra, rb = [], []
    transitions = collections.Counter()
    rescued_errors = collections.Counter()
    introduced_errors = collections.Counter()
    ca = {}; cb = {}
    for sid in ids:
        ta = trajectory_row(features[ga][sid], ga, truth[sid])
        tb = trajectory_row(features[gb][sid], gb, truth[sid])
        sa, sb = ta["overall_state"], tb["overall_state"]
        transitions[f"{sa}->{sb}"] += 1
        ca[sid] = sa == "correct"; cb[sid] = sb == "correct"
        if not ca[sid] and cb[sid]:
            rescued_errors[sa] += 1
        if ca[sid] and not cb[sid]:
            introduced_errors[sb] += 1
        ra.append({"sample_id": sid, "truth_overall": truth[sid]["truth_overall"],
                   "pred": ta["raw_overall"] if False else ta["formal_overall"],
                   "correct_a": ca[sid], "correct_b": cb[sid]})
        rb.append({"sample_id": sid, "truth_overall": truth[sid]["truth_overall"],
                   "pred": tb["formal_overall"], "correct_a": ca[sid], "correct_b": cb[sid]})
    n = len(ids)
    def correct_cnt(d): return sum(1 for v in d.values() if v)
    a_corr = correct_cnt(ca); b_corr = correct_cnt(cb)
    b_disc = sum(1 for sid in ids if not ca[sid] and cb[sid])  # B correct, A not
    c_disc = sum(1 for sid in ids if ca[sid] and not cb[sid])  # A correct, B not
    p = M.mcnemar_exact_two_sided(b_disc, c_disc)
    rng = random.Random(0); diffs = []
    for _ in range(2000):
        sample = [rng.choice(ids) for _ in ids]
        diffs.append((sum(1 for sid in sample if cb[sid]) - sum(1 for sid in sample if ca[sid])) / n * 100.0)
    diffs.sort()
    ci = (round(diffs[int(0.025 * (len(diffs) - 1))], 2), round(diffs[int(0.975 * (len(diffs) - 1))], 2))
    fa = macro_f1_from_counts(ra)
    fb = macro_f1_from_counts(rb)
    f1_ci = bootstrap_macro_f1_ci(ra, rb)
    return {
        "pair": f"{ga}_vs_{gb}", "group_a": ga, "group_b": gb, "dimension": "overall",
        "n": n, "a_correct": a_corr, "b_correct": b_corr,
        "accuracy_a": rate(a_corr, n), "accuracy_b": rate(b_corr, n),
        "delta_pp": round((b_corr - a_corr) / n * 100.0, 2) if n else None,
        "rescued_n": b_disc, "introduced_errors_n": c_disc,
        "rescued_from": dict(rescued_errors), "introduced_as": dict(introduced_errors),
        "mcnemar_exact_p": round(p, 6),
        "paired_bootstrap_ci95_delta_pp": list(ci),
        "macro_f1_a": round(fa[0], 4), "macro_f1_b": round(fb[0], 4),
        "macro_f1_delta": round(fb[0] - fa[0], 4),
        "paired_bootstrap_ci95_macro_f1_delta_pp": list(f1_ci) if f1_ci else None,
        "transitions": dict(transitions),
    }


def local_pair(features, truth, sids, ga, gb):
    ids = [sid for sid in sids if truth[sid].get("truth_local") in ("Tampered", "Not tampered")]
    transitions = collections.Counter(); rescued = collections.Counter(); introduced = collections.Counter()
    ca = {}; cb = {}; ra = []; rb = []
    for sid in ids:
        ta = trajectory_row(features[ga][sid], ga, truth[sid])
        tb = trajectory_row(features[gb][sid], gb, truth[sid])
        sa, sb = ta["local_state"], tb["local_state"]
        transitions[f"{sa}->{sb}"] += 1
        ca[sid] = sa == "correct"; cb[sid] = sb == "correct"
        if not ca[sid] and cb[sid]: rescued[sa] += 1
        if ca[sid] and not cb[sid]: introduced[sb] += 1
        ra.append({"sample_id": sid, "truth_local": truth[sid]["truth_local"],
                   "pred_b": tb["formal_local"], "pred_a": ta["formal_local"]})
        rb.append({"sample_id": sid, "truth_local": truth[sid]["truth_local"],
                   "pred_b": tb["formal_local"], "pred_a": ta["formal_local"]})
    n = len(ids)
    a_corr = sum(1 for v in ca.values() if v); b_corr = sum(1 for v in cb.values() if v)
    b_disc = sum(1 for sid in ids if not ca[sid] and cb[sid])
    c_disc = sum(1 for sid in ids if ca[sid] and not cb[sid])
    p = M.mcnemar_exact_two_sided(b_disc, c_disc)
    rng = random.Random(0); diffs = []
    for _ in range(2000):
        sample = [rng.choice(ids) for _ in ids]
        diffs.append((sum(1 for sid in sample if cb[sid]) - sum(1 for sid in sample if ca[sid])) / n * 100.0)
    diffs.sort()
    ci = (round(diffs[int(0.025 * (len(diffs) - 1))], 2), round(diffs[int(0.975 * (len(diffs) - 1))], 2))

    def local_f1(rows, key):
        # Tampered positive: tp = truth Tampered & pred Tampered; fp = truth Not tampered & pred Tampered; fn = truth Tampered & pred!=Tampered
        tp = sum(1 for r in rows if r["truth_local"] == "Tampered" and r.get(key) == "Tampered")
        fp = sum(1 for r in rows if r["truth_local"] == "Not tampered" and r.get(key) == "Tampered")
        fn = sum(1 for r in rows if r["truth_local"] == "Tampered" and r.get(key) != "Tampered")
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        return 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    fa = local_f1(ra, "pred_a"); fb = local_f1(rb, "pred_b")
    rng = random.Random(0); fd = []
    row_a_by = {r["sample_id"]: r for r in ra}
    row_b_by = {r["sample_id"]: r for r in rb}
    for _ in range(1000):
        sample = [rng.choice(ids) for _ in ids]
        sa = [row_a_by[sid] for sid in sample]
        sb = [row_b_by[sid] for sid in sample]
        fd.append((local_f1(sb, "pred_b") - local_f1(sa, "pred_a")) * 100.0)
    fd.sort()
    f1ci = (round(fd[int(0.025 * (len(fd) - 1))], 2), round(fd[int(0.975 * (len(fd) - 1))], 2))
    return {
        "pair": f"{ga}_vs_{gb}", "group_a": ga, "group_b": gb, "dimension": "local",
        "n": n, "a_correct": a_corr, "b_correct": b_corr,
        "accuracy_a": rate(a_corr, n), "accuracy_b": rate(b_corr, n),
        "delta_pp": round((b_corr - a_corr) / n * 100.0, 2) if n else None,
        "rescued_n": b_disc, "introduced_errors_n": c_disc,
        "rescued_from": dict(rescued), "introduced_as": dict(introduced),
        "mcnemar_exact_p": round(p, 6),
        "paired_bootstrap_ci95_delta_pp": list(ci),
        "f1_a": round(fa, 4), "f1_b": round(fb, 4),
        "f1_delta": round(fb - fa, 4),
        "paired_bootstrap_ci95_f1_delta_pp": list(f1ci),
        "transitions": dict(transitions),
    }


def localization_pair(features, truth, sids, ga, gb, metric="iou_bbox", method_a=None, method_b=None):
    ids = []
    for sid in sids:
        if truth[sid].get("truth_local") != "Tampered" or not truth[sid].get("mask_rel"):
            continue
        if not truth[sid].get("localization_primary_metric_eligible"):
            continue
        fa = features[ga][sid].get("localization") or {}
        fb = features[gb][sid].get("localization") or {}
        if not (fa.get("has_mask") and fb.get("has_mask")):
            continue
        ids.append(sid)
    def method_for(group, default):
        md = loc_method_def().get(group, [])
        return default if default else (md[0][0] if md else None)
    ma = method_a or ("raw_expert_map" if ga in ("B_trufor", "C_pim") else "final_prediction")
    mb = method_b or ("raw_expert_map" if gb in ("B_trufor", "C_pim") else "final_prediction")
    va = []; vb = []
    for sid in ids:
        a = loc_values_for(features[ga][sid], ga, ma) or {}
        b = loc_values_for(features[gb][sid], gb, mb) or {}
        va.append(float(a.get(metric) if a.get(metric) is not None else 0.0))
        vb.append(float(b.get(metric) if b.get(metric) is not None else 0.0))
    n = len(ids)
    if not n:
        return {"pair": f"{ga}_vs_{gb}", "group_a": ga, "group_b": gb,
                "dimension": f"localization_{metric}", "n": 0}
    im_a = sum(1 for x in va if x >= 0.1); im_b = sum(1 for x in vb if x >= 0.1)
    diffs = [b - a for a, b in zip(va, vb)]
    rng = random.Random(0); boot = []
    for _ in range(2000):
        s = [diffs[rng.randrange(n)] for _ in range(n)]
        boot.append(sum(s) / n)
    boot.sort()
    ci = (round(boot[int(0.025 * (len(boot) - 1))], 4), round(boot[int(0.975 * (len(boot) - 1))], 4))
    transitions = collections.Counter()
    for a, b in zip(va, vb):
        ka = "hit_ge_0.1" if a >= 0.1 else ("some_iou" if a > 0 else "zero")
        kb = "hit_ge_0.1" if b >= 0.1 else ("some_iou" if b > 0 else "zero")
        transitions[f"{ka}->{kb}"] += 1
    return {
        "pair": f"{ga}_vs_{gb}", "group_a": ga, "group_b": gb,
        "dimension": f"localization_{metric}",
        "method_a": ma, "method_b": mb, "n": n,
        "iou_a_mean": round(sum(va) / n, 4), "iou_b_mean": round(sum(vb) / n, 4),
        "delta_iou": round((sum(vb) - sum(va)) / n, 4),
        "paired_bootstrap_ci95_delta_iou": list(ci),
        "hit_a_n": im_a, "hit_b_n": im_b,
        "hit_a_rate": rate(im_a, n), "hit_b_rate": rate(im_b, n),
        "hit_delta_pp": round((im_b - im_a) / n * 100.0, 2),
        "improved_n": sum(1 for a, b in zip(va, vb) if b > a),
        "worsened_n": sum(1 for a, b in zip(va, vb) if b < a),
        "transitions": dict(transitions),
    }


def paired_comparisons(features, truth, sids):
    rows = []
    overall_pairs = [("F_fast", "A_probe"), ("G_auto_deep", "B_trufor"), ("G_auto_deep", "C_pim"),
                     ("D_fixed_dual", "E_fixed_triple"), ("G_auto_deep", "D_fixed_dual"),
                     ("G_auto_deep", "E_fixed_triple"), ("F_fast", "G_auto_deep")]
    for g in ("G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        overall_pairs += [(g, "A_probe"), (g, "B_trufor")]
    seen = set()
    for ga, gb in overall_pairs:
        if ga in OVERALL_GROUPS and gb in OVERALL_GROUPS:
            key = ("overall", ga, gb)
            if key not in seen:
                seen.add(key)
                rows.append(overall_pair(features, truth, sids, ga, gb))
    local_pairs = [("G_auto_deep", "B_trufor"), ("D_fixed_dual", "E_fixed_triple"),
                   ("G_auto_deep", "D_fixed_dual"), ("G_auto_deep", "E_fixed_triple"),
                   ("G_auto_deep", "B_trufor"), ("D_fixed_dual", "B_trufor"),
                   ("E_fixed_triple", "B_trufor")]
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        local_pairs += [(g, "B_trufor")]
    seen = set()
    for ga, gb in local_pairs:
        if ga in LOCAL_GROUPS and gb in LOCAL_GROUPS:
            key = ("local", ga, gb)
            if key not in seen:
                seen.add(key)
                rows.append(local_pair(features, truth, sids, ga, gb))
    loc_pairs = [("D_fixed_dual", "E_fixed_triple"), ("G_auto_deep", "D_fixed_dual"),
                 ("G_auto_deep", "E_fixed_triple"), ("G_auto_deep", "B_trufor"),
                 ("G_auto_deep", "C_pim"), ("D_fixed_dual", "B_trufor"),
                 ("D_fixed_dual", "C_pim"), ("E_fixed_triple", "B_trufor"),
                 ("E_fixed_triple", "C_pim"), ("F_fast", "G_auto_deep")]
    seen = set()
    for ga, gb in loc_pairs:
        for metric in ("iou_bbox", "iou_mask"):
            key = (f"localization_{metric}", ga, gb)
            if key in seen:
                continue
            seen.add(key)
            rows.append(localization_pair(features, truth, sids, ga, gb, metric=metric))
    return rows


# ---------------- cost ----------------
def batch_meta_summary(group):
    base = C.group_out_dir(group)
    out = {"batches_present": 0, "batches_done": 0, "wall_s_sum": 0.0,
           "wall_s_list": [], "gpu_peak_mb": [], "n_records_meta": 0}
    for b in range(1, 101):
        d = base / f"batch{b:03d}"
        if not d.exists():
            continue
        out["batches_present"] += 1
        meta = C.jload(d / "run_meta.json", {}) or {}
        done = C.jload(d / "batch_done.json", {}) or {}
        if done.get("done"):
            out["batches_done"] += 1
        w = meta.get("wall_elapsed_s") or meta.get("elapsed_s")
        if isinstance(w, (int, float)):
            out["wall_s_sum"] += float(w)
            out["wall_s_list"].append(float(w))
        gs = meta.get("gpu_summary") or {}
        if isinstance(gs, dict):
            for k in ("peak_used_mb", "mem_used_mb_max", "max_used_mb"):
                if isinstance(gs.get(k), (int, float)):
                    out["gpu_peak_mb"].append(float(gs[k]))
        out["n_records_meta"] += int(meta.get("n_records") or 0)
    return out


def percentile(vals, q):
    if not vals:
        return None
    vals = sorted(vals)
    k = (len(vals) - 1) * q
    f = int(math.floor(k)); c = min(len(vals) - 1, f + 1)
    return vals[f] + (vals[c] - vals[f]) * (k - f)


def cost_analysis(features, truth, sids):
    # measured cold expert per-image timing from A/B/C
    def cold_mean(group, field_path):
        vals = []
        for sid in sids:
            f = features[group][sid]
            v = None
            if group == "A_probe":
                v = f.get("expert_elapsed_s")
            elif group == "B_trufor":
                v = f.get("expert_elapsed_s")
            elif group == "C_pim":
                v = f.get("expert_elapsed_s")
            if isinstance(v, (int, float)):
                vals.append(float(v))
        return sum(vals) / len(vals) if vals else None
    cold = {"probe_s": cold_mean("A_probe", ""), "trufor_s": cold_mean("B_trufor", ""),
            "pim_s": cold_mean("C_pim", "")}
    rows = []
    for group in GROUPS:
        n = len(sids)
        recs = [features[group][sid] for sid in sids]
        elapsed = []; e2e = []; inv = []; syn = []
        in_tok = []; out_tok = []; syn_in = []; syn_out = []
        peak = []; calls = []; injected = []; real_turns = []
        fmt = []; cached = 0; uncached = 0; total_expert_calls = 0
        for f in recs:
            b = f.get("behavior") or {}
            v = f.get("elapsed_s") or b.get("elapsed_s")
            if not isinstance(v, (int, float)):
                v = f.get("end_to_end_elapsed_s") or b.get("end_to_end_elapsed_s") or f.get("total_elapsed_s") or b.get("total_elapsed_s")
            if isinstance(v, (int, float)):
                elapsed.append(float(v))
            ve = f.get("end_to_end_elapsed_s") or b.get("end_to_end_elapsed_s") or f.get("total_elapsed_s") or b.get("total_elapsed_s") or f.get("elapsed_s") or b.get("elapsed_s")
            if isinstance(ve, (int, float)):
                e2e.append(float(ve))
            if isinstance(b.get("investigation_elapsed_s"), (int, float)):
                inv.append(float(b["investigation_elapsed_s"]))
            if isinstance(b.get("synthesis_elapsed_s"), (int, float)):
                syn.append(float(b["synthesis_elapsed_s"]))
            if isinstance(b.get("synthesis_input_tokens"), (int, float)):
                syn_in.append(float(b["synthesis_input_tokens"]))
            if isinstance(b.get("synthesis_generated_tokens"), (int, float)):
                syn_out.append(float(b["synthesis_generated_tokens"]))
            if group in AGENT_GROUPS:
                in_tok.append(float(f.get("input_tokens") or 0))
                out_tok.append(float(f.get("generated_tokens") or 0))
            if isinstance(f.get("peak_vram_gb"), (int, float)):
                peak.append(float(f["peak_vram_gb"]))
            calls.append(float(f.get("expert_calls") or 0))
            injected.append(float(b.get("forced_calls_n") or 0))
            real_turns.append(float(max(0, int(f.get("model_turns") or 0) - int(b.get("forced_calls_n") or 0))))
            fmt.append(float(f.get("format_retries") or 0))
            # cache hit verification
            order = (f.get("evidence_profile") or {}).get("order") or f.get("executed_order") or []
            if group in ("F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
                timings = f.get("expert_timings") or []
                by_tool = collections.defaultdict(list)
                for t in timings:
                    by_tool[str(t.get("tool") or t.get("source"))].append(t)
                for tool in order:
                    key = {"probe": "probe", "trufor": "trufor", "pim": "pim"}.get(str(tool), str(tool))
                    lst = by_tool.get(key) or by_tool.get(key + "_expert") or []
                    total_expert_calls += 1
                    if lst:
                        t0 = lst[0]
                        if t0.get("cached") is True:
                            cached += 1
                        elif key == "pim":
                            # KI-14199-7-01: verify actual shared cache file exists and call timing is cache-hit small
                            pm0 = f.get("_pim_record") if isinstance(f.get("_pim_record"), dict) else {}
                            cache_path = Path(str(pm0.get("map_cache_path") or ""))
                            t_elapsed = float(t0.get("elapsed_s") or 0.0)
                            if cache_path.exists() and t_elapsed < 0.05:
                                cached += 1
                            else:
                                uncached += 1
                        else:
                            uncached += 1
                    else:
                        uncached += 1
            elif group in ("A_probe", "B_trufor", "C_pim"):
                total_expert_calls += 1 if f.get("score_probe") is not None or f.get("score_trufor") is not None or group == "C_pim" else 0
        bm = batch_meta_summary(group)
        # online cost estimate using cold expert timings
        online_est = 0.0; actual_expert_sum = 0.0; cold_est_sum = 0.0; n_est = 0
        for f in recs:
            if group in AGENT_GROUPS:
                b = f.get("behavior") or {}
                order = (f.get("evidence_profile") or {}).get("order") or []
                ce = 0.0
                for tool in order:
                    if tool == "probe" and cold["probe_s"]: ce += cold["probe_s"]
                    elif tool == "trufor" and cold["trufor_s"]: ce += cold["trufor_s"]
                    elif tool == "pim" and cold["pim_s"]: ce += cold["pim_s"]
                ae = sum(float(t.get("elapsed_s") or 0) for t in (f.get("expert_timings") or []))
                base = f.get("elapsed_s") or b.get("elapsed_s") or f.get("end_to_end_elapsed_s") or b.get("end_to_end_elapsed_s")
                if isinstance(base, (int, float)):
                    online_est += max(0.0, float(base) - ae) + ce
                    actual_expert_sum += ae; cold_est_sum += ce; n_est += 1
        # peak VRAM fallback from batch run_meta GPU samples when per-record peak is unavailable/0
        peak_vram_gb_max = max(peak) if peak else None
        peak_vram_gb_mean = safe_mean(peak)
        if (peak_vram_gb_max in (None, 0.0)) and bm["gpu_peak_mb"]:
            peak_vram_gb_max = round(max(bm["gpu_peak_mb"]) / 1024.0, 3)
        if (peak_vram_gb_mean in (None, 0.0)) and bm["gpu_peak_mb"]:
            peak_vram_gb_mean = round(sum(bm["gpu_peak_mb"]) / len(bm["gpu_peak_mb"]) / 1024.0, 3)
        total_wall = sum(elapsed)
        syn_total = sum(syn) if syn else None
        row = {
            "group": group, "n_images": n,
            "backend_concurrency": 6 if group == "F_fast" else (4 if group in DEEP_GROUPS else 1),
            "model_policy_mode": "fast_autonomous_A3" if group == "F_fast" else ("deep_autonomous_B2" if group == "G_auto_deep" else ("fixed_dual_deep_B2" if group == "D_fixed_dual" else ("fixed_triple_deep_B2" if group == "E_fixed_triple" else "single_expert_" + group.split("_")[0]))),
            "batch_wall_s_sum": round(bm["wall_s_sum"], 3),
            "batch_wall_s_mean": round(bm["wall_s_sum"] / bm["batches_present"], 3) if bm["batches_present"] else None,
            "batches_present": bm["batches_present"], "batches_done": bm["batches_done"],
            "throughput_img_per_h_from_batch_wall": round(n * 3600.0 / bm["wall_s_sum"], 3) if bm["wall_s_sum"] else None,
            "per_image_elapsed_mean_s": safe_mean(elapsed),
            "per_image_elapsed_median_s": round(statistics.median(elapsed), 4) if elapsed else None,
            "per_image_elapsed_p90_s": round(percentile(elapsed, 0.9), 4) if elapsed else None,
            "per_image_elapsed_p95_s": round(percentile(elapsed, 0.95), 4) if elapsed else None,
            "per_image_e2e_mean_s": safe_mean(e2e),
            "per_image_e2e_median_s": round(statistics.median(e2e), 4) if e2e else None,
            "per_image_e2e_p90_s": round(percentile(e2e, 0.9), 4) if e2e else None,
            "per_image_e2e_p95_s": round(percentile(e2e, 0.95), 4) if e2e else None,
            "input_tokens_total": int(sum(in_tok)) if group in AGENT_GROUPS else None,
            "input_tokens_mean": safe_mean(in_tok) if group in AGENT_GROUPS else None,
            "generated_tokens_total": int(sum(out_tok)) if group in AGENT_GROUPS else None,
            "generated_tokens_mean": safe_mean(out_tok) if group in AGENT_GROUPS else None,
            "peak_vram_gb_max": peak_vram_gb_max,
            "peak_vram_gb_mean": peak_vram_gb_mean,
            "expert_calls_total": int(sum(calls)),
            "expert_calls_mean": safe_mean(calls),
            "program_injected_fixed_actions_total": int(sum(injected)),
            "program_injected_fixed_actions_mean": safe_mean(injected),
            "real_mllm_turns_total_after_fixed": int(sum(real_turns)),
            "real_mllm_turns_mean_after_fixed": safe_mean(real_turns),
            "format_retries_total": int(sum(fmt)), "format_retries_mean": safe_mean(fmt),
            "synthesis_elapsed_total_s": round(syn_total, 3) if syn_total is not None else None,
            "synthesis_elapsed_mean_s": safe_mean(syn),
            "synthesis_input_tokens_total": int(sum(syn_in)) if syn_in else None,
            "synthesis_generated_tokens_total": int(sum(syn_out)) if syn_out else None,
            "objective_validation_and_last_check_cost_note": "included within investigation elapsed; no separate recorded timer in frozen runtime" ,
            "expert_calls_cached_verified": cached if group in AGENT_GROUPS else None,
            "expert_calls_uncached_telemetry": uncached if group in AGENT_GROUPS else None,
            "cache_hit_rate_verified": rate(cached, cached + uncached) if group in AGENT_GROUPS and (cached + uncached) else None,
            "measured_cold_expert_mean_s": {k: r4(v) for k, v in cold.items()} if group in AGENT_GROUPS else None,
            "online_estimated_mean_s_from_cold_expert_timing": round(online_est / n_est, 4) if n_est else None,
            "shared_cache_actual_expert_elapsed_mean_s": round(actual_expert_sum / n_est, 6) if n_est else None,
            "cold_expert_estimated_mean_s": round(cold_est_sum / n_est, 4) if n_est else None,
            "shared_cache_saving_mean_s": round((cold_est_sum - actual_expert_sum) / n_est, 4) if n_est else None,
            "cost_definition_note": "wall/elapsed measured in frozen evaluation with shared pre-warmed expert caches; online estimate substitutes measured cold expert mean time (A/B/C batch measurements) for cached expert calls; concurrency profile is backend setting, not model decision policy; fixed program-injected actions are counted separately from real MLLM generation turns.",
        }
        rows.append(row)
    return rows, cold


# ---------------- failure analysis ----------------
def failure_rows(features, truth, sids, adoption_by_group):
    rows = []
    summary = collections.defaultdict(lambda: collections.Counter())
    for group in GROUPS:
        for sid in sids:
            f = features[group][sid]; t = truth[sid]
            tr = trajectory_row(f, group, t)
            b = f.get("behavior") or {}
            reasons = []
            if f.get("system_failure"):
                reasons.append("system_failure")
            if tr["overall_state"] == "abstain" or tr["local_state"] == "abstain":
                reasons.append("abstain")
            if tr["overall_state"] == "wrong":
                reasons.append("overall_wrong")
            if tr["local_state"] == "wrong":
                reasons.append("local_wrong")
            if f.get("verdict_validation_failed") or f.get("objective_validation_failed"):
                reasons.append("validation_failed")
            evc = f.get("evidence_check_status") or b.get("evidence_check_status")
            if evc and evc != "pass":
                reasons.append("evidence_check_issue")
            if b.get("protocol_violations"):
                reasons.append("protocol_violation")
            if b.get("format_retries") or b.get("invalid_model_calls_n"):
                reasons.append("format_retry_or_invalid_model_turn")
            if b.get("truncated_calls"):
                reasons.append("truncated_call")
            if f.get("record_missing"):
                reasons.append("record_missing_or_failure_entry")
            if not reasons:
                continue
            ab = f.get("abstention") or {}
            row = {
                "group": group, "sample_id": sid,
                "dataset": t.get("dataset"), "truth_overall": t.get("truth_overall"),
                "truth_local": t.get("truth_local"),
                "formal_overall": f.get("formal_overall"), "formal_local": f.get("formal_local"),
                "overall_state": tr["overall_state"], "local_state": tr["local_state"],
                "reasons": ";".join(reasons),
                "system_failure": bool(f.get("system_failure")),
                "failure_category": f.get("failure_category") or b.get("failure_category"),
                "failure_reason": f.get("failure_reason") or b.get("failure_reason"),
                "verdict_status": f.get("verdict_status") or b.get("verdict_status"),
                "verdict_validation_failed": bool(f.get("verdict_validation_failed")),
                "evidence_check_status": evc,
                "protocol_violations": b.get("protocol_violations"),
                "format_retries": b.get("format_retries"),
                "abstention_kind_overall": (ab.get("overall") or {}).get("abstention_kind"),
                "abstention_cause_group": (ab.get("overall") or {}).get("cause_group"),
                "abstention_semantic_codes": ";".join((ab.get("overall") or {}).get("semantic_matched_codes") or []),
                "attribution_method": "automatic_runtime_status_and_rule_projection",
            }
            rows.append(row)
            for r in reasons:
                summary[group][r] += 1
    return rows, {g: dict(c) for g, c in summary.items()}


# ---------------- per-image tables ----------------
def build_per_image_tables(features, truth, sids):
    long_rows = []; wide_rows = []
    for sid in sids:
        t = truth[sid]
        wide = {
            "sample_id": sid, "batch": t.get("batch"), "order": t.get("order"),
            "dataset": t.get("dataset"), "module": t.get("module"),
            "truth_group": t.get("truth_group"), "truth_overall": t.get("truth_overall"),
            "truth_local": t.get("truth_local"), "content_class": t.get("content_class"),
            "content_label": t.get("content_label"), "edit_method": t.get("edit_method"),
            "generator": t.get("generator"), "era_bin": t.get("era_bin"),
            "mask_kind": t.get("mask_kind"), "mask_area_ratio": t.get("mask_area_ratio"),
            "mask_subsets": ";".join(t.get("mask_subsets") or []),
            "localization_scope": t.get("localization_scope"),
            "primary_metric_eligible": t.get("localization_primary_metric_eligible"),
            "imd2020_localization_ambiguous": t.get("imd2020_localization_ambiguous"),
            "history_unseen_dataset": t.get("history_unseen_dataset"),
        }
        for group in GROUPS:
            f = features[group][sid]
            tr = trajectory_row(f, group, t)
            loc = f.get("localization") or {}
            b = f.get("behavior") or {}
            ev = f.get("evidence_profile") or {}
            lv = loc_values_for(f, group, "raw_expert_map" if group in ("B_trufor", "C_pim") else "final_prediction")
            row = {
                "group": group, "sample_id": sid,
                "batch": f.get("batch"), "order": f.get("order"),
                "dataset": t.get("dataset"), "module": t.get("module"),
                "truth_group": t.get("truth_group"), "truth_overall": t.get("truth_overall"),
                "truth_local": t.get("truth_local"), "content_class": t.get("content_class"),
                "edit_method": t.get("edit_method"), "generator": t.get("generator"),
                "era_bin": t.get("era_bin"), "mask_kind": t.get("mask_kind"),
                "mask_area_ratio": t.get("mask_area_ratio"),
                "localization_scope": t.get("localization_scope"),
                "primary_metric_eligible": t.get("localization_primary_metric_eligible"),
                "history_unseen_dataset": t.get("history_unseen_dataset"),
                "formal_overall": f.get("formal_overall"), "raw_overall": f.get("raw_overall"),
                "formal_local": f.get("formal_local"), "raw_local": f.get("raw_local"),
                "local_applicable": bool(f.get("local_applicable")),
                "verdict_accepted": f.get("verdict_accepted"),
                "system_failure": bool(f.get("system_failure")),
                "model_active_uncertain": f.get("model_active_uncertain"),
                "failure_category": f.get("failure_category"),
                "failure_reason": f.get("failure_reason"),
                "overall_state": tr["overall_state"], "local_state": tr["local_state"],
                "score_probe": f.get("score_probe"), "score_trufor": f.get("score_trufor"),
                "probe_called": ev.get("probe_called"), "trufor_called": ev.get("trufor_called"),
                "pim_called": ev.get("pim_called"),
                "executed_order": ">".join(map(str, ev.get("order") or [])),
                "expert_calls": f.get("expert_calls"),
                "first_tool": ev.get("first_tool"),
                "strong_candidate_n": ev.get("strong_candidate_count", 0),
                "evidence_ids_n": ev.get("n_evidence", 0),
                "evidence_check_status": f.get("evidence_check_status") or b.get("evidence_check_status"),
                "synthesis_status": f.get("synthesis_status") or b.get("synthesis_status"),
                "synthesis_elapsed_s": f.get("synthesis_elapsed_s") or b.get("synthesis_elapsed_s"),
                "synthesis_input_tokens": b.get("synthesis_input_tokens"),
                "synthesis_generated_tokens": b.get("synthesis_generated_tokens"),
                "halting_reason": b.get("halting_reason") or f.get("halting_reason"),
                "format_retries": f.get("format_retries", b.get("format_retries")),
                "protocol_violations": b.get("protocol_violations"),
                "model_turns": f.get("model_turns", b.get("model_turns")),
                "model_call_attempts": b.get("model_call_attempts"),
                "input_tokens": f.get("input_tokens"),
                "generated_tokens": f.get("generated_tokens"),
                "investigation_elapsed_s": b.get("investigation_elapsed_s"),
                "elapsed_s": f.get("elapsed_s") or b.get("elapsed_s"),
                "total_elapsed_s": f.get("total_elapsed_s") or b.get("total_elapsed_s"),
                "end_to_end_elapsed_s": f.get("end_to_end_elapsed_s") or b.get("end_to_end_elapsed_s"),
                "peak_vram_gb": f.get("peak_vram_gb"),
                "fixed_calls_n": b.get("forced_calls_n"),
                "fixed_calls_verified": f.get("fixed_calls_verified"),
                "last_check_checks_n": b.get("last_check_checks_n"),
                "last_check_retests": b.get("last_check_retests"),
                "pim_review_calls": b.get("pim_review_calls"),
                "evidence_strength_bin": evidence_strength_bin(f, group),
                "dual_expert_spatial_relation": spatial_relation_bin(f),
                # localization flattened primary method values
                "loc_iou_bbox": lv.get("iou_bbox") if lv else None,
                "loc_iou_mask": lv.get("iou_mask") if lv else None,
                "loc_map_pixel_iou": lv.get("map_pixel_iou") if lv else None,
                "loc_hit_bbox": lv.get("hit_bbox") if lv else None,
                "loc_predicted_any": lv.get("predicted_any") if lv else None,
                "loc_final_regions_n": (loc.get("final_valid") or {}).get("regions_n") if loc else None,
                "loc_candidate_top1_bbox": (loc.get("candidate_top1") or {}).get("bbox_normalized_1000") if loc else None,
                "loc_candidate_top1_iou_bbox": (loc.get("candidate_top1") or {}).get("iou_bbox") if loc else None,
                "loc_candidate_any_iou_bbox": (loc.get("candidate_any") or {}).get("iou_bbox") if loc else None,
                "report_text": f.get("report_text"),
                "reasoning_text": f.get("reasoning_text"),
                "synthesis_text": f.get("synthesis_text"),
                "trace_path": f.get("trace_path"),
                "raw_map_cache_path": (loc.get("raw_map") or {}).get("cache_path") if isinstance(loc.get("raw_map"), dict) else None,
            }
            long_rows.append(row)
            pfx = f"{group}__"
            for k in ("formal_overall", "raw_overall", "formal_local", "raw_local",
                      "overall_state", "local_state", "system_failure", "failure_category",
                      "score_probe", "score_trufor", "expert_calls", "first_tool",
                      "executed_order", "strong_candidate_n", "evidence_check_status",
                      "synthesis_status", "model_turns", "input_tokens", "generated_tokens",
                      "format_retries", "protocol_violations", "elapsed_s",
                      "end_to_end_elapsed_s", "peak_vram_gb", "loc_iou_bbox",
                      "loc_iou_mask", "loc_hit_bbox", "fixed_calls_n", "fixed_calls_verified",
                      "last_check_retests", "pim_review_calls"):
                wide[pfx + k] = row.get(k)
        wide_rows.append(wide)
    return long_rows, wide_rows


# ---------------- main analysis ----------------
def run_analysis(sids=None, write_outputs=True, verbose=True):
    truth = load_truth()
    all_samples = load_samples()
    if sids is None:
        sids = [s["sample_id"] for s in all_samples]
    else:
        sids = list(sids)
    truth, mask_cache, records_by_group, features = build_features(truth=truth, sids=sids, include_traces=True)
    metrics_by_group = {}
    for group in GROUPS:
        metrics_by_group[group] = metric_summary_for_rows(features, group, truth, sids)
    breakdowns, breakdown_rows = breakdown_tables(features, truth, sids)
    # adoption
    adoption_rows = []
    for group in AGENT_GROUPS:
        for sid in sids:
            adoption_rows.append(adoption_row(features[group][sid], truth, group))
    agent_summary = agent_behavior_summary([r for r in adoption_rows if r["group"] in AGENT_GROUPS], features, truth, sids)
    loc_rows = localization_rows(features, truth, sids)
    paired_rows = paired_comparisons(features, truth, sids)
    cost_rows, cold_timing = cost_analysis(features, truth, sids)
    fail_rows, fail_summary = failure_rows(features, truth, sids, None)
    long_rows, wide_rows = build_per_image_tables(features, truth, sids)
    summary = {
        "schema": "benchmark2000_final_analysis_14200/1",
        "generated_at": C.ts(),
        "dataset": {"n": len(sids), "batches": sorted({truth[s]["batch"] for s in sids}),
                    "truth_overall": dict(collections.Counter(truth[s]["truth_overall"] for s in sids)),
                    "truth_local": dict(collections.Counter(truth[s]["truth_local"] for s in sids)),
                    "truth_group": dict(collections.Counter(truth[s]["truth_group"] for s in sids)),
                    "module": dict(collections.Counter(truth[s]["module"] for s in sids)),
                    "dataset": dict(collections.Counter(truth[s]["dataset"] for s in sids)),
                    "localization_primary_eligible": sum(1 for s in sids if truth[s].get("localization_primary_metric_eligible")),
                    "mask_subsets": {name: sum(1 for s in sids if (val is None and truth[s].get(key)) or (val is not None and val in (truth[s].get(key) or []))) for name, key, val in SUBSET_DEFS}},
        "config": {
            "frozen_hashes": C.FROZEN_HASHES,
            "model_id": C.MODEL_ID, "model_revision": C.MODEL_REVISION,
            "base_runtime_commit": C.BASE_RUNTIME_COMMIT,
            "prompt_hashes": {"A3": C.A3_PROMPT_SHA16, "B2": C.B2_PROMPT_SHA16,
                              "synthesis": C.SYNTH_PROMPT_SHA16, "D_fixed_dual": "d27816b5b249486c"},
            "group_order": GROUPS,
            "overall_groups": OVERALL_GROUPS, "local_groups": LOCAL_GROUPS,
            "localization_denominators": {
                "primary_bbox_mask_iou": 783,
                "direct_pixel_mask_subset": 482,
                "request_edit_region_subset": 210,
                "face_polygon_subset": 91,
                "columbia_weak_boundary_subset": 14,
                "imd2020_localization_ambiguity_observation": 3},
            "definitions": {
                "overall": "formal vs raw side by side; exact confusion metrics from eval_metrics_confusion_14199_8; denominator n includes Uncertain and SYSTEM_FAILURE; valid-answer accuracy reported separately and not mixed",
                "local": "Tampered vs Not tampered formal vs raw; FN split into explicit wrong Not tampered, Uncertain, SYSTEM_FAILURE; denominators reproducible 800/1200; both_correct and cross-cases reported separately for groups with both overall+local (D/E/G)",
                "localization": "bbox IoU / mask IoU metric definitions: raw expert map uses map>=0.5 pixel mask (mask IoU) and bounding box of high pixels (bbox IoU); candidate/final regions use normalized 0..1000 boxes converted to pixels; final model prediction uses valid suspicious_regions best region; fast mode has no formal local verdict but any suspicious regions are reported separately",
                "A_probe": "raw image-level PROBE score threshold >=0.5 -> Fake else Real; no local verdict",
                "B_trufor": "TruFor anomaly image score threshold>=0.5 -> Tampered else Not tampered (local criterion only; no formal overall Real/Fake); anomaly/reliability/candidates evaluated",
                "C_pim": "PIM raw response map; map>=0.5 high-response localization criterion; no native image-level Real/Fake score and no formal overall/local conversion",
                "F_fast": "autonomous fast A3 (fast_batch_c6), first_look off, fast last_check off, candidate_exclusion off; formal overall verdict, no local verdict",
                "G_auto_deep": "autonomous deep B2 (vLLM 0.35.0 c4, prefix cache on, batch-invariant on), deep LAST CHECK on, candidate_exclusion on; formal overall + local verdict + localization + independent synthesis",
                "D_fixed_dual": "FixedDualMLLM forces PROBE->TruFor once each, then real B2 deep MLLM integrates evidence and gives verdict + independent synthesis; tools=(probe,trufor); no PIM/extra/duplicate expert calls; necessary prompt difference for restricted tool pool recorded (system sha16 d27816b5b249486c)",
                "E_fixed_triple": "FixedDualMLLM forces PROBE->TruFor->PIM once each, then real B2 deep MLLM integrates evidence and gives verdict + independent synthesis; tools all3; no extra/duplicate calls; same evidence/candidate/validation/budget/report mechanics as G",
                "fixed_actions_cost": "program-injected fixed actions (FixedDualMLLM) counted separately from real MLLM generation turns/tokens",
                "PIM_cache_telemetry": "KI-14199-7-01: PIM expert_timings cached flag may report false despite real shared cache hit; verified through actual cache files and timing in evaluation layer without changing runtime",
            },
        },
        "overall_by_group": {g: metrics_by_group[g]["overall"] for g in GROUPS},
        "local_by_group": {g: metrics_by_group[g]["local"] for g in GROUPS},
        "joint_by_group": {g: metrics_by_group[g]["joint"] for g in GROUPS},
        "localization_primary_by_group": {g: metrics_by_group[g]["localization_primary"] for g in GROUPS},
        "metrics_by_group": metrics_by_group,
        "breakdown_dimensions": list(breakdowns.keys()),
        "breakdown_rows_n": len(breakdown_rows),
        "agent_behavior": agent_summary,
        "paired_comparison_n": len(paired_rows),
        "cost": {"cold_expert_measured_mean_s": cold_timing, "rows": cost_rows},
        "failures_summary": fail_summary,
        "localization_denominator_definitions": {
            "primary_783": "frozen truth localization_primary_metric_eligible=True (800 masks - 14 Columbia weak - 3 IMD ambiguous)",
            "direct_pixel_482": "truth mask_subsets contains direct_pixel_mask (includes 3 IMD ambiguous observation subset)",
            "request_edit_region_210": "truth mask_subsets contains request_edit_region",
            "face_polygon_region_91": "truth mask_subsets contains face_polygon_region",
            "columbia_weak_boundary_14": "truth mask_subsets contains columbia_weak_boundary; weak boundary observed separately",
            "imd2020_ambiguity_3": "truth mask_subsets contains imd2020_localization_ambiguity_observation; separate observation only"},
        "attribution_note": "All agent-behaviour / failure / adoption statistics are objective counts or rule/runtime semantic-audit automatic attribution; no case was manually reviewed or manually labelled in this run.",
        "analysis_notes": [
            "B and C single experts do not produce formal Real/Fake overall verdicts; B's score is a local Tampered criterion; C produces map only and is never converted into formal overall classification.",
            "A is a raw single-expert score thresholded at 0.5 with no local verdict/abstention.",
            "F has no formal local verdict; fast suspicious regions are reported only in localization analysis with explicit note.",
            "D/E/G share frozen B2 deep runtime; D's system prompt necessarily differs because its tool pool is restricted to probe+trufor (sha16 d27816b5b249486c) versus B2 all3 sha16 21814714f746a70f.",
            "GenImage 47 historical retained-test source and AIForge template risk remain disclosed in dataset/freeze reports; no benchmark sample swaps were made based on model results.",
        ],
    }
    if write_outputs:
        OUT.mkdir(parents=True, exist_ok=True)
        # CSVs
        wcsv(OUT / "metrics_by_group.csv", [flatten_metrics_row(g, "group", g, len(sids),
             metrics_by_group[g]) for g in GROUPS])
        wcsv(OUT / "metrics_by_dataset.csv", breakdowns["dataset"])
        wcsv(OUT / "metrics_by_domain.csv", breakdowns["domain"])
        wcsv(OUT / "metrics_by_truth.csv", breakdowns["truth_group"] + breakdowns["truth_overall"] + breakdowns["truth_local"])
        wcsv(OUT / "metrics_by_breakdown.csv", breakdown_rows)
        wcsv(OUT / "paired_comparison.csv", paired_rows)
        wcsv(OUT / "localization_analysis.csv", loc_rows)
        wcsv(OUT / "expert_adoption_analysis.csv", adoption_rows)
        wcsv(OUT / "agent_behavior_summary.csv",
             [{**{"group": g}, **{k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in d.items()}}
              for g, d in agent_summary.items()])
        wcsv(OUT / "failure_analysis.csv", fail_rows)
        wcsv(OUT / "cost_analysis.csv", cost_rows)
        wcsv(OUT / "per_image_wide.csv", wide_rows)
        (OUT / "per_image_wide.json").write_text(json.dumps(wide_rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        long_fields = sorted({k for r in long_rows for k in r.keys()})
        wcsv(OUT / "per_image_long.csv", long_rows, fields=long_fields)
        (OUT / "per_image_long.json").write_text(json.dumps(long_rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        C.jwrite(OUT / "summary.json", summary)
        C.jwrite(C.EXP / "summary.json", summary)
        if verbose:
            print(json.dumps({"n_sids": len(sids), "n_long": len(long_rows),
                              "n_breakdown": len(breakdown_rows), "n_paired": len(paired_rows),
                              "n_loc": len(loc_rows), "n_adoption": len(adoption_rows),
                              "n_failures": len(fail_rows)}, ensure_ascii=False))
    return {"summary": summary, "features": features, "truth": truth,
            "metrics_by_group": metrics_by_group, "breakdowns": breakdowns,
            "paired": paired_rows, "localization": loc_rows, "adoption": adoption_rows,
            "agent_summary": agent_summary, "cost": cost_rows, "failures": fail_rows,
            "failure_summary": fail_summary, "long_rows": long_rows, "wide_rows": wide_rows,
            "cold_timing": cold_timing, "sids": sids}


def stage_report(stage, group, result=None):
    """Write stage-level markdown report and light stage JSON after a group."""
    if result is None:
        truth_all = load_truth()
        samples = load_samples()
        # stage-specific batch sets: use all available records for group
        base = C.group_out_dir(group)
        available = []
        for b in range(1, 101):
            d = base / f"batch{b:03d}"
            if (d / "batch_done.json").exists() or (d / "records.json").exists() or (d / "records.jsonl").exists():
                available.append(b)
        sids = [s["sample_id"] for s in samples if s["batch"] in available]
        if not sids:
            sids = [s["sample_id"] for s in samples]
        result = run_analysis(sids=sids, write_outputs=False, verbose=False)
    m = result["metrics_by_group"].get(group) or {}
    lines = [f"# §{C.ts()} 阶段报告 {group}\n",
             f"- 生成时间：{C.ts()}；样本数：{len(result['sids'])}（可用批次 {sorted({result['truth'][s]['batch'] for s in result['sids']})}）",
             f"- 运行阶段：{stage}"]
    over = m.get("overall") or {}
    if over.get("applicable"):
        f = over["formal"]; rraw = over["raw"]
        lines.append(f"- 总体 formal：n={f['n']} Acc={f['accuracy']} Macro-F1={f['macro_f1']} BalancedAcc={f['balanced_accuracy']} Real P/R/F1={f['real_precision']}/{f['real_recall']}/{f['real_f1']} Fake P/R/F1={f['fake_precision']}/{f['fake_recall']}/{f['fake_f1']} abstain={f['abstain']} SF={f['system_failure']} coverage={f['coverage']}")
        lines.append(f"- 总体 raw：Acc={rraw['accuracy']} Macro-F1={rraw['macro_f1']} abstain={rraw['abstain']} SF={rraw['system_failure']}")
    loc = m.get("local") or {}
    if loc.get("applicable"):
        f = loc["formal"]; rraw = loc["raw"]
        lines.append(f"- 局部 formal：n={f['n']} TP/FP/FN/TN={f['tp']}/{f['fp']}/{f['fn']}/{f['tn']} P/R/F1={f['precision']}/{f['recall']}/{f['f1']} abstain={f['abstain']} SF={f['system_failure']} (explicit FN={f['fn_explicit_not_tampered']}, abstain FN={f['fn_uncertain']}, SF FN={f['fn_system_failure']})")
        lines.append(f"- 局部 raw：P/R/F1={rraw['precision']}/{rraw['recall']}/{rraw['f1']}")
    j = m.get("joint") or {}
    if j:
        lines.append(f"- 总体+局部联合：both_correct={j.get('both_correct')}/{j.get('n_joint')} ({j.get('both_correct_rate')}), overall_correct_local_wrong={j.get('overall_correct_local_wrong')}, overall_wrong_local_correct={j.get('overall_wrong_local_correct')}")
    lp = m.get("localization_primary") or {}
    if lp:
        lines.append(f"- 定位主指标（primary_783，source={lp.get('primary_source')}）：n={lp.get('denominator_n')} bbox IoU mean={lp.get('iou_bbox_mean')} mask IoU mean={lp.get('iou_mask_mean')} hit(bbox>=0.1)={lp.get('hit_bbox_rate')} hit(mask>=0.1)={lp.get('hit_mask_rate')} predicted_any={lp.get('predicted_any_rate')}")
    ag = result["agent_summary"].get(group)
    if ag:
        lines.append(f"- Agent 行为：avg_calls={ag.get('avg_expert_calls')} first_call={ag.get('first_call_rates')} tool_call_rate={ag.get('tool_call_rates')} retests={ag.get('active_retest_events_n')} last_check_retests={ag.get('last_check_triggered_retests_n')} pim_called={ag.get('pim_called_n')} pim_increment={ag.get('pim_increment_n')}/{ag.get('pim_called_n')} strong_hit_adopted={ag.get('strong_hit_adopted_n')}/{ag.get('strong_hit_n')} strong_fp_excluded={ag.get('strong_fp_correctly_excluded_n')}/{ag.get('strong_fp_n')} weak_overadopt={ag.get('weak_over_adoption_n')} conflict={ag.get('visual_expert_conflict_n')} citation_pass={ag.get('evidence_citation_pass_n')} SF={ag.get('system_failure_n')}")
    cost = next((c for c in result["cost"] if c["group"] == group), None)
    if cost:
        lines.append(f"- 成本：batch_wall_mean_s={cost.get('batch_wall_s_mean')} throughput={cost.get('throughput_img_per_h_from_batch_wall')} img/h per_image_elapsed_mean={cost.get('per_image_elapsed_mean_s')} p90={cost.get('per_image_elapsed_p90_s')} p95={cost.get('per_image_elapsed_p95_s')} input_tokens_mean={cost.get('input_tokens_mean')} generated_tokens_mean={cost.get('generated_tokens_mean')} peak_vram_max={cost.get('peak_vram_gb_max')} cache_hit_rate={cost.get('cache_hit_rate_verified')} online_est_mean_s={cost.get('online_estimated_mean_s_from_cold_expert_timing')}")
    fs = result["failure_summary"].get(group) or {}
    lines.append(f"- 失败/异常归因（自动）：{fs}")
    lines.append(f"- 归因说明：全部为客观统计或运行时自动规则/semantic_audit，非人工审核。")
    rep = C.EXP / "stage_reports"; rep.mkdir(parents=True, exist_ok=True)
    tag = {"ABC": "ABC", "FG": "FG", "DE": "DE"}.get(stage, stage)
    (rep / f"stage_{tag}_{group}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # stage JSON light
    light = {"stage": stage, "group": group, "sids_n": len(result["sids"]),
             "batches": sorted({result["truth"][s]["batch"] for s in result["sids"]}),
             "metrics_by_group": result["metrics_by_group"].get(group),
             "agent_behavior": result["agent_summary"].get(group),
             "cost": cost, "failure_summary": fs, "generated_at": C.ts()}
    C.jwrite(OUT / f"stage_{tag}_{group}.json", light)
    return light


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default=None, choices=(None, "ABC", "FG", "DE"))
    ap.add_argument("--group", default=None)
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    args = ap.parse_args(argv)
    C.ensure_dirs()
    if args.stage:
        group = args.group or {"ABC": "A_probe", "FG": "F_fast", "DE": "D_fixed_dual"}[args.stage]
        light = stage_report(args.stage, group)
        print(json.dumps({"stage": args.stage, "group": group,
                          "sids_n": light["sids_n"]}, ensure_ascii=False))
        return 0
    # full/final analysis over all available completed samples; by default full 2000 if present
    samples = load_samples()
    sids = [s["sample_id"] for s in samples
            if args.batch_start <= s.get("batch", 1) <= args.batch_end]
    res = run_analysis(sids=sids, write_outputs=True, verbose=True)
    print(json.dumps({"summary_rows": len(res["long_rows"]),
                      "groups": {g: (res["metrics_by_group"][g]["overall"].get("formal", {}).get("accuracy")
                                     if res["metrics_by_group"][g]["overall"].get("applicable") else None)
                                 for g in GROUPS}}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
