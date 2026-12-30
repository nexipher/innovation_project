#!/usr/bin/env python3
"""§14.204 offline audit of FakeShield (J) 94 official-route anomalies and
counterfactual metric sensitivity (no model/expert calls, no new masks)."""
from __future__ import annotations
import collections, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import explanation_consistency_14204_common as C
import j_fakeshield_14203_common as J


def fnum(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except Exception:
        return None


def clean_decision(parsed, raw):
    ds = parsed.get("decision_span")
    if ds:
        d = C.norm_basic(ds)
    else:
        d = C.norm_basic(raw)
    d = re.sub(r"(?i)^\s*\d*\.?\s*whether\s+the\s+(?:picture|image)\s+has\s+been\s+tampered\s+with\s*/?\s*"
               r"description\s+of\s+the\s+tampered\s+(?:area|region)\s*:\s*", "", d)
    return d.strip()


def classify_decision(decision_text, raw):
    d = decision_text
    # independent deterministic text classification; manual verification of all 94
    if re.search(r"(?i)\brather\s+than\s+(?:a\s+)?(?:photograph|photo|image)\b|"
                 r"\b(?:digital|graphic)\s+(?:illustration|artwork|rendering|painting|creation)\b|"
                 r"\b(?:illustration|artwork|painting)\s+rather\s+than\b|"
                 r"\brather\s+than\s+a\s+photograph\s+taken\s+directly", d):
        return "negated_camera_direct_illustration", "non_photographic/illustration rather than camera photograph"
    if re.search(r"(?i)(?:\bif\b[^.]{0,80}\b(?:tamper|manipulat|edit|forg|synthetic|fake)\b|"
                 r"\bhypothetical(?:ly)?\b|\bassuming\b)", d):
        return "conditional_or_hypothetical_decision", "conditional/hypothetical cue about tampering in decision span"
    neg = re.search(r"(?i)\b(?:not|no|never|without|genuine|authentic|unaltered|unmodified|unedited|real|original|"
                    r"camera|direct capture|untampered|free from)\b|未|没有|无|并非|不是", d)
    if neg:
        return "negative_expression_missing_fixed_phrase", "negative wording without exact official skip substring"
    return "parser_misclassification_other", "no negative cue detected in decision span"


def metrics_overall(pred_overall, truth, sids):
    tp_real = fp_real = fn_real = tp_fake = fp_fake = fn_fake = 0
    correct = abstain = sf = 0
    for s in sids:
        t = truth[s]["truth_overall"]
        p = pred_overall.get(s, "SYSTEM_FAILURE")
        if p == "Uncertain":
            abstain += 1
        if p == "SYSTEM_FAILURE":
            sf += 1
        if p == t:
            correct += 1
        if t == "Real":
            if p == "Real": tp_real += 1
            elif p == "Fake": fp_real += 1
            elif p == "Uncertain": fn_real += 1
            elif p == "SYSTEM_FAILURE": fn_real += 1
        else:
            if p == "Fake": tp_fake += 1
            elif p == "Real": fp_fake += 1
            elif p == "Uncertain": fn_fake += 1
            elif p == "SYSTEM_FAILURE": fn_fake += 1
    n = len(sids); real_n = sum(1 for s in sids if truth[s]["truth_overall"] == "Real")
    fake_n = n - real_n
    def prf(tp, fp, fn):
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        return round(p, 4), round(r, 4), round(f, 4)
    rp, rr, rf = prf(tp_real, fp_real, fn_real)
    fp_, fr, ff = prf(tp_fake, fp_fake, fn_fake)
    # Real/Fake precision per official convention: Real precision = real_tp/(real_tp+fake_fn_as_real) where fake_fn_as_real is fake truth predicted Real (=fp_fake), recall=tp_real/real_n
    real_prec = tp_real / (tp_real + fp_fake) if tp_real + fp_fake else 0.0
    real_rec = tp_real / real_n if real_n else 0.0
    real_f1 = 2 * real_prec * real_rec / (real_prec + real_rec) if real_prec + real_rec else 0.0
    fake_prec = tp_fake / (tp_fake + fp_real) if tp_fake + fp_real else 0.0
    fake_rec = tp_fake / fake_n if fake_n else 0.0
    fake_f1 = 2 * fake_prec * fake_rec / (fake_prec + fake_rec) if fake_prec + fake_rec else 0.0
    macro_f1 = (real_f1 + fake_f1) / 2
    bal = (real_rec + fake_rec) / 2
    return {"n": n, "accuracy": round(correct / n, 4) if n else None,
            "macro_f1": round(macro_f1, 4), "balanced_accuracy": round(bal, 4),
            "real_precision": round(real_prec, 4), "real_recall": round(real_rec, 4),
            "real_f1": round(real_f1, 4), "fake_precision": round(fake_prec, 4),
            "fake_recall": round(fake_rec, 4), "fake_f1": round(fake_f1, 4),
            "real_tp": tp_real, "real_fp": fp_real, "fake_tp": tp_fake, "fake_fn_as_real": fp_fake,
            "correct": correct, "abstain": abstain, "system_failure": sf}


def metrics_local_text(pred_local_text, truth, sids):
    tp = fp = fn = tn = sf = abstain = 0
    for s in sids:
        t = truth[s]["truth_local"]
        p = pred_local_text.get(s, "SYSTEM_FAILURE")
        if p == "SYSTEM_FAILURE": sf += 1
        elif p == "Uncertain": abstain += 1
        if t == "Tampered":
            if p == "Tampered": tp += 1
            else: fn += 1
        else:
            if p == "Tampered": fp += 1
            elif p == "Not tampered": tn += 1
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    n = len(sids)
    return {"n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn, "abstain": abstain, "system_failure": sf,
            "precision": round(p, 4), "recall": round(r, 4), "f1": round(f, 4),
            "accuracy": round((tp + tn) / n, 4) if n else None,
            "unedited_fp_rate": round(fp / (fp + tn), 4) if (fp + tn) else None}


def metrics_local_mask(pred_mask_label, truth, sids):
    tp = fp = fn = tn = sf = abstain = 0
    for s in sids:
        t = truth[s]["truth_local"]
        p = pred_mask_label.get(s, "SYSTEM_FAILURE")
        if p == "SYSTEM_FAILURE": sf += 1
        elif p == "Uncertain": abstain += 1
        if t == "Tampered":
            if p == "Tampered": tp += 1
            else: fn += 1
        else:
            if p == "Tampered": fp += 1
            elif p == "Not tampered": tn += 1
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    n = len(sids)
    return {"n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn, "abstain": abstain, "system_failure": sf,
            "precision": round(p, 4), "recall": round(r, 4), "f1": round(f, 4),
            "accuracy": round((tp + tn) / n, 4) if n else None,
            "unedited_fp_rate": round(fp / (fp + tn), 4) if (fp + tn) else None,
            "unedited_fp_n": fp, "edited_n": tp + fn, "unedited_n": fp + tn}


def metrics_localization(primary_ids, truth, mask_present, iou_bbox, iou_mask):
    vals_b = []; vals_m = []; hit_b = 0; hit_m = 0; pred_any = 0
    for s in primary_ids:
        present = bool(mask_present.get(s))
        if present:
            pred_any += 1
            b = float(iou_bbox.get(s) or 0.0); m = float(iou_mask.get(s) or 0.0)
        else:
            b = 0.0; m = 0.0
        vals_b.append(b); vals_m.append(m)
        if b >= 0.1: hit_b += 1
        if m >= 0.1: hit_m += 1
    n = len(primary_ids)
    return {"n": n, "predicted_any_n": pred_any, "predicted_any_rate": C.rate(pred_any, n),
            "bbox_iou_mean": round(sum(vals_b) / n, 4) if n else None,
            "mask_iou_mean": round(sum(vals_m) / n, 4) if n else None,
            "hit_bbox_n": hit_b, "hit_bbox_rate": C.rate(hit_b, n),
            "hit_mask_n": hit_m, "hit_mask_rate": C.rate(hit_m, n)}


def evaluate_scenario(name, sids, truth, primary_ids, pred_overall, pred_local_text, pred_mask_label,
                      mask_present, iou_bbox, iou_mask, changed_ids=None):
    ov = metrics_overall(pred_overall, truth, sids)
    lt = metrics_local_text(pred_local_text, truth, sids)
    lm = metrics_local_mask(pred_mask_label, truth, sids)
    loc = metrics_localization(primary_ids, truth, mask_present, iou_bbox, iou_mask)
    return {"scenario": name, "overall": ov, "local_text": lt, "local_mask_strict": lm,
            "localization_primary783": loc, "changed_ids_n": len(changed_ids or [])}


def main():
    C.ensure_dirs()
    truth = C.load_truth()
    inputs = C.load_inputs()
    sids = [r["sample_id"] for r in inputs]
    det, loc = C.load_j_records()
    # existing formal per-image localization values (read-only)
    j_csv = {}
    p = C.J_DIR / "analysis" / "per_image_comparison.csv"
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8")):
            j_csv[r["sample_id"]] = r
    primary_ids = [s for s in sids if truth[s].get("localization_primary_metric_eligible")]
    edited_ids = [s for s in sids if truth[s]["truth_local"] == "Tampered"]
    print(f"[route94] n={len(sids)} primary={len(primary_ids)}", flush=True)

    # Identify 94 anomalies
    anomalies = []
    for s in sids:
        dr = det.get(s) or {}
        parsed = dr.get("parsed") or {}
        route = dr.get("route") or {}
        if parsed.get("unified_overall") == "Real" and route.get("route_mismatch_type") == "entered_but_text_negative":
            anomalies.append(s)
    anom_set = set(anomalies)
    print(f"[route94] anomalies={len(anomalies)}", flush=True)

    # base scenario inputs
    base_overall = {s: (det[s].get("parsed") or {}).get("unified_overall") for s in sids}
    base_text = {s: (det[s].get("parsed") or {}).get("dte_local_text") for s in sids}
    base_mask_label = {}
    base_mask_present = {}
    base_iou_b = {}; base_iou_m = {}
    for s in sids:
        lr = loc.get(s) or {}
        st = lr.get("status")
        if st == "valid_nonempty_mask":
            base_mask_label[s] = "Tampered"; base_mask_present[s] = True
        elif st == "skipped_official_not_tampered":
            base_mask_label[s] = "Not tampered"; base_mask_present[s] = False
        else:
            base_mask_label[s] = "SYSTEM_FAILURE"; base_mask_present[s] = False
        # prefer existing formal J localization values; fall back to zero
        jr = j_csv.get(s) or {}
        base_iou_b[s] = fnum(jr.get("J_iou_bbox")) or 0.0
        base_iou_m[s] = fnum(jr.get("J_iou_mask")) or 0.0

    # detail 94 with mask_eval
    details = []
    class_counts = collections.Counter()
    group_counts = collections.Counter()
    status_counts = collections.Counter()
    dataset_counts = collections.Counter()
    mflm_prefix_n = 0; mflm_input_has_desc_n = 0; mflm_prefix_conflict_n = 0
    for i, s in enumerate(sorted(anomalies, key=lambda x: (int(det[x].get("batch") or 0), int(det[x].get("order") or 0))), 1):
        dr = det.get(s) or {}
        lr = loc.get(s) or {}
        parsed = dr.get("parsed") or {}
        raw = dr.get("raw_output") or ""
        dec = clean_decision(parsed, raw)
        cat, cat_note = classify_decision(dec, raw)
        class_counts[cat] += 1
        t = truth[s]
        group_counts[t["truth_group"]] += 1
        dataset_counts[t["dataset"]] += 1
        st = lr.get("status"); status_counts[st] += 1
        full_input = lr.get("localization_full_input_text") or ""
        desc = lr.get("localization_input_description") or ""
        has_prefix = "This photo has been tampered." in full_input
        has_desc = bool(desc and desc in full_input)
        if has_prefix: mflm_prefix_n += 1
        if has_desc: mflm_input_has_desc_n += 1
        parsed_negative = parsed.get("unified_overall") == "Real"
        prefix_conflict = bool(has_prefix and (parsed_negative or re.search(
            r"(?i)has not been tampered|appears not to have been|not been tampered with|"
            r"no obvious signs of tampering|genuine photograph|real, unaltered|direct capture|without signs of tampering", dec)))
        if prefix_conflict:
            mflm_prefix_conflict_n += 1
        mpath = lr.get("pred_mask_path")
        if mpath and not str(mpath).startswith("/"):
            mpath = str(ROOT / mpath)
        if lr.get("status") == "valid_nonempty_mask":
            if t["truth_local"] == "Tampered" and t.get("mask_rel"):
                me = J.mask_eval(mpath, t)
            else:
                # unedited: mask_eval would early-return no_gt_mask; inspect predicted mask directly
                from PIL import Image
                import numpy as np
                me = {"iou_bbox": 0.0, "iou_mask": 0.0, "hit_bbox": False, "hit_mask": False,
                      "pixel_precision": 0.0, "pixel_recall": 0.0, "pixel_f1": 0.0,
                      "pred_area_ratio": 0.0, "predicted_any": False, "valid_nonempty_mask": False}
                try:
                    with Image.open(mpath) as pm:
                        arr = np.asarray(pm.convert("L")) > 0
                        orig_path = C.DATA / t.get("image", "")
                        with Image.open(orig_path) as om:
                            ow, oh = om.size
                        me["pred_area_ratio"] = float(arr.sum()) / float(ow * oh) if ow * oh else 0.0
                        me["predicted_any"] = bool(arr.any())
                        me["valid_nonempty_mask"] = bool(arr.any())
                except Exception:
                    pass
        else:
            me = {"iou_bbox": 0.0, "iou_mask": 0.0, "hit_bbox": False, "hit_mask": False,
                  "pixel_precision": 0.0, "pixel_recall": 0.0, "pixel_f1": 0.0,
                  "pred_area_ratio": 0.0, "predicted_any": False, "valid_nonempty_mask": False}
        details.append({
            "index": i, "sample_id": s, "batch": dr.get("batch"), "order": dr.get("order"),
            "truth_group": t["truth_group"], "truth_overall": t["truth_overall"],
            "truth_local": t["truth_local"], "dataset": t["dataset"],
            "content_class": t["content_class"], "mask_kind": t.get("mask_kind"),
            "edit_method": t.get("edit_method"),
            "is_true_edit": t["truth_local"] == "Tampered",
            "is_localization_primary": bool(t.get("localization_primary_metric_eligible")),
            "dte_parsed_overall": parsed.get("unified_overall"),
            "dte_parsed_local_text": parsed.get("dte_local_text"),
            "dte_parse_rule": parsed.get("parse_rule"),
            "official_skip_substring_present": bool((dr.get("route") or {}).get("official_skip_substring_present")),
            "route_mismatch_type": (dr.get("route") or {}).get("route_mismatch_type"),
            "decision_span": parsed.get("decision_span"),
            "decision_clean": dec,
            "anomaly_category": cat, "anomaly_category_note": cat_note,
            "raw_output_sha256": C.sha256_text(raw),
            "mflm_status": st,
            "mflm_question": lr.get("question"),
            "mflm_input_prefix_tampered": has_prefix,
            "mflm_input_contains_dte_description": has_desc,
            "mflm_input_prefix_conflict_with_negative_text": bool(has_prefix and (
                parsed_negative or re.search(r"(?i)has not been tampered|appears not to have been|not been tampered with|"
                                             r"no obvious signs of tampering|genuine photograph|real, unaltered|direct capture|without signs of tampering", dec))),
            "mflm_raw_output": lr.get("raw_output"),
            "mflm_seg_count": lr.get("seg_count"),
            "pred_mask_path": lr.get("pred_mask_path"),
            "mask_nonempty": bool(me.get("valid_nonempty_mask")),
            "pred_area_ratio": me.get("pred_area_ratio"),
            "iou_bbox": me.get("iou_bbox"),
            "iou_mask": me.get("iou_mask"),
            "hit_bbox": me.get("hit_bbox"),
            "hit_mask": me.get("hit_mask"),
            "pixel_precision": me.get("pixel_precision"),
            "pixel_recall": me.get("pixel_recall"),
            "pixel_f1": me.get("pixel_f1"),
        })
    # detail aggregates
    detail_edits = [d for d in details if d["is_true_edit"]]
    detail_unedited = [d for d in details if not d["is_true_edit"]]
    def m(vals):
        xs = [float(v) for v in vals if v is not None]
        return round(sum(xs) / len(xs), 6) if xs else None
    def mx(vals):
        xs = [float(v) for v in vals if v is not None]
        return round(max(xs), 6) if xs else None
    sub_summary = {
        "n": len(details),
        "classification_counts": dict(class_counts),
        "truth_group_counts": dict(group_counts),
        "dataset_counts": dict(dataset_counts),
        "status_counts": dict(status_counts),
        "mflm_input_prefix_tampered_n": mflm_prefix_n,
        "mflm_input_contains_dte_description_n": mflm_input_has_desc_n,
        "mflm_input_prefix_conflict_n": mflm_prefix_conflict_n,
        "mask_nonempty_n": sum(1 for d in details if d["mask_nonempty"]),
        "mask_empty_n": sum(1 for d in details if d["mflm_status"] == "empty_mask"),
        "local_mask_false_positive_unedited_n": sum(
            1 for d in detail_unedited if d["mask_nonempty"]),
        "local_mask_false_positive_all_truth_negative_n": sum(1 for d in detail_unedited if d["mask_nonempty"]),
        "true_edit_n": len(detail_edits),
        "true_edit_mask_nonempty_n": sum(1 for d in detail_edits if d["mask_nonempty"]),
        "true_edit_iou_mask_zero_n": sum(1 for d in detail_edits if d["mask_nonempty"] and (d["iou_mask"] or 0.0) <= 0.0),
        "true_edit_iou_mask_mean": m([d["iou_mask"] for d in detail_edits if d["mask_nonempty"]]),
        "true_edit_iou_mask_max": mx([d["iou_mask"] for d in detail_edits if d["mask_nonempty"]]),
        "true_edit_iou_bbox_mean": m([d["iou_bbox"] for d in detail_edits if d["mask_nonempty"]]),
        "true_edit_iou_bbox_max": mx([d["iou_bbox"] for d in detail_edits if d["mask_nonempty"]]),
        "true_edit_hit_mask_n": sum(1 for d in detail_edits if d["hit_mask"]),
        "unedited_mask_nonempty_n": sum(1 for d in detail_unedited if d["mask_nonempty"]),
        "unedited_mask_empty_n": sum(1 for d in detail_unedited if d["mflm_status"] == "empty_mask"),
    }

    # ambiguity six by our independent rule
    amb_ids = [d["sample_id"] for d in details if d["anomaly_category"] == "negated_camera_direct_illustration"]
    amb_set = set(amb_ids)
    other_anom = anom_set - amb_set

    # scenarios
    scenarios = []
    # S0 official
    scenarios.append(evaluate_scenario("S0_official_mechanism", sids, truth, primary_ids,
                                       dict(base_overall), dict(base_text), dict(base_mask_label),
                                       dict(base_mask_present), dict(base_iou_b), dict(base_iou_m), []))
    # S1 parsed-label counterfactual: all 94 parsed negative -> skip localization
    ov1 = dict(base_overall); lt1 = dict(base_text); ml1 = dict(base_mask_label); mp1 = dict(base_mask_present)
    ib1 = dict(base_iou_b); im1 = dict(base_iou_m)
    changed1 = []
    for s in anomalies:
        ml1[s] = "Not tampered"; mp1[s] = False; ib1[s] = 0.0; im1[s] = 0.0
        changed1.append(s)
    scenarios.append(evaluate_scenario("S1_parsed_negative_counterfactual_skip_all_94", sids, truth, primary_ids,
                                       ov1, lt1, ml1, mp1, ib1, im1, changed1))
    # S2 ambiguity-6 treated as tampered + 88 negative skip
    ov2 = dict(base_overall); lt2 = dict(base_text); ml2 = dict(base_mask_label); mp2 = dict(base_mask_present)
    ib2 = dict(base_iou_b); im2 = dict(base_iou_m)
    changed2 = []
    for s in anomalies:
        if s in amb_set:
            ov2[s] = "Fake"; lt2[s] = "Tampered"
            ml2[s] = "Tampered"; mp2[s] = bool(base_mask_present.get(s))
            ib2[s] = base_iou_b[s]; im2[s] = base_iou_m[s]
        else:
            # 88 negative skip
            ml2[s] = "Not tampered"; mp2[s] = False; ib2[s] = 0.0; im2[s] = 0.0
        changed2.append(s)
    scenarios.append(evaluate_scenario("S2_ambiguity6_as_tampered_enter_other88_skip", sids, truth, primary_ids,
                                       ov2, lt2, ml2, mp2, ib2, im2, changed2))
    # S2b label-only correction 6 -> Fake/Tampered, official masks/routes unchanged
    ov3 = dict(base_overall); lt3 = dict(base_text); ml3 = dict(base_mask_label); mp3 = dict(base_mask_present)
    ib3 = dict(base_iou_b); im3 = dict(base_iou_m)
    for s in anomalies:
        if s in amb_set:
            ov3[s] = "Fake"; lt3[s] = "Tampered"
    scenarios.append(evaluate_scenario("S2b_label_only_ambiguity6_tampered_official_masks", sids, truth, primary_ids,
                                       ov3, lt3, ml3, mp3, ib3, im3, amb_ids))
    # deltas vs S0
    s0 = scenarios[0]
    for sc in scenarios:
        for section in ("overall", "local_text", "local_mask_strict", "localization_primary783"):
            for k, v in sc[section].items():
                if isinstance(v, (int, float)) and k in (s0[section] or {}):
                    sc.setdefault("delta_vs_S0", {}).setdefault(section, {})[k] = round(v - s0[section][k], 6) if isinstance(v, float) else v - s0[section][k]

    # write detail + summary
    C.wcsv(C.AUDIT / "route94_detail.csv", details)
    C.jwrite(C.AUDIT / "route94_detail.json", {"schema": "route94_audit_14204/1", "generated_at": C.ts(),
                                               "n": len(details), "samples": details})
    C.jwrite(C.AUDIT / "route94_subset_summary.json", sub_summary)
    C.jwrite(C.ANALYSIS / "route94_counterfactual_metrics.json", {"generated_at": C.ts(), "scenarios": scenarios,
                                                                  "subset94": sub_summary})
    # flat CSV scenario primary rows
    rows_csv = []
    for sc in scenarios:
        ov = sc["overall"]; lt = sc["local_text"]; lm = sc["local_mask_strict"]; loc = sc["localization_primary783"]
        rows_csv.append({"scenario": sc["scenario"], "changed_ids_n": sc["changed_ids_n"],
                         "overall_accuracy": ov["accuracy"], "overall_macro_f1": ov["macro_f1"],
                         "overall_real_precision": ov["real_precision"], "overall_real_recall": ov["real_recall"],
                         "overall_fake_precision": ov["fake_precision"], "overall_fake_recall": ov["fake_recall"],
                         "overall_real_fp": ov["real_fp"], "overall_fake_fn_as_real": ov["fake_fn_as_real"],
                         "local_text_tp": lt["tp"], "local_text_fp": lt["fp"], "local_text_fn": lt["fn"], "local_text_tn": lt["tn"],
                         "local_text_precision": lt["precision"], "local_text_recall": lt["recall"],
                         "local_text_f1": lt["f1"], "local_text_accuracy": lt["accuracy"],
                         "local_mask_tp": lm["tp"], "local_mask_fp": lm["fp"], "local_mask_fn": lm["fn"],
                         "local_mask_tn": lm["tn"], "local_mask_sf": lm["system_failure"],
                         "local_mask_precision": lm["precision"], "local_mask_recall": lm["recall"],
                         "local_mask_f1": lm["f1"], "local_mask_accuracy": lm["accuracy"],
                         "local_mask_unedited_fp_n": lm["unedited_fp_n"],
                         "primary783_predicted_any_n": loc["predicted_any_n"],
                         "primary783_predicted_any_rate": loc["predicted_any_rate"],
                         "primary783_bbox_iou_mean": loc["bbox_iou_mean"],
                         "primary783_mask_iou_mean": loc["mask_iou_mean"],
                         "primary783_hit_bbox_n": loc["hit_bbox_n"], "primary783_hit_bbox_rate": loc["hit_bbox_rate"],
                         "primary783_hit_mask_n": loc["hit_mask_n"], "primary783_hit_mask_rate": loc["hit_mask_rate"]})
    C.wcsv(C.ANALYSIS / "route94_counterfactual_metrics.csv", rows_csv)
    # summary
    summary = {
        "generated_at": C.ts(), "n_anomalies": len(anomalies), "anomaly_sample_ids": sorted(anomalies),
        "subset94": sub_summary,
        "classification_rule_note": "independent deterministic decision-span rules; all 94 spans manually reviewed",
        "scenarios": scenarios,
        "independent_verification_vs_local_preaudit": {
            "n": len(details),
            "classification_counts": dict(class_counts),
            "truth_group_counts": dict(group_counts),
            "mask_nonempty_n": sub_summary["mask_nonempty_n"],
            "mask_empty_n": sub_summary["mask_empty_n"],
            "true_edit_n": sub_summary["true_edit_n"],
            "true_edit_mask_nonempty_n": sub_summary["true_edit_mask_nonempty_n"],
            "true_edit_iou_mask_zero_n": sub_summary["true_edit_iou_mask_zero_n"],
            "true_edit_iou_mask_mean": sub_summary["true_edit_iou_mask_mean"],
            "true_edit_iou_mask_max": sub_summary["true_edit_iou_mask_max"],
            "local_mask_fp_unedited_n": sub_summary["local_mask_false_positive_unedited_n"],
        },
    }
    C.jwrite(C.ANALYSIS / "route94_summary.json", summary)
    C.wcsv(C.ANALYSIS / "route94_summary.csv", [{"metric": k, "value": json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}
                                                for k, v in sub_summary.items()])
    print(json.dumps({"n_anomalies": len(anomalies), "classification": dict(class_counts),
                      "groups": dict(group_counts), "status": dict(status_counts),
                      "subset": sub_summary,
                      "S0": scenarios[0]["localization_primary783"],
                      "scenario_rows": len(rows_csv)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
