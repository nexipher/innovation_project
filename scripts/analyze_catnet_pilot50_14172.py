#!/usr/bin/env python3
"""§14.172 offline evaluation: CAT-Net vs TruFor/PIM on §14.171 pilot50.

Reads the §14.171 truth manifest, unchanged anonymous inputs/masks, existing
TruFor/PIM raw cache maps (no re-run), and this round's CAT-Net raw response
maps.  All metrics are computed offline; CAT-Net has no official image-level
score so only pixel/region diagnostics are reported (same stance as PIM).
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

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import bbox_iou, mask_data  # noqa: E402

PILOT_EXP = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
EXP = ROOT / "sft_data/catnet_pilot50_14172_20261222"
TRUTH_PATH = PILOT_EXP / "manifests/truth_50.json"
DATASET_ROOT = ROOT / "dataset/pilot50"
BASE_ANALYSIS_DIR = PILOT_EXP / "analysis"
THRESHOLDS = (0.5, 0.75, 0.9)
HIGH = 0.5
METHOD_KEYS = ("TruFor", "PIM", "CAT-Net")


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _write_csv(path: Path, rows: list[dict], fields: list[str] | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (dict, list)) else v)
                        for k, v in row.items()})


def _percentile(vals, q):
    if not vals:
        return None
    s = sorted(float(v) for v in vals)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * float(q)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _mean(vals):
    xs = [float(v) for v in vals if isinstance(v, (int, float))]
    return round(sum(xs) / len(xs), 6) if xs else None


def _rate(n, d):
    return round(n / d, 4) if d else None


def _load_group_records(group: str) -> dict[str, dict]:
    out = {}
    for batch in ("batch1", "batch2"):
        p = PILOT_EXP / group / batch / "records.json"
        if not p.exists():
            continue
        for rec in _read_json(p):
            if rec.get("sample_id"):
                out[rec["sample_id"]] = rec
    return out


def _load_cat_records() -> dict[str, dict]:
    out = {}
    for batch in ("batch1", "batch2"):
        p = EXP / "CAT_net" / batch / "records.json"
        if not p.exists():
            continue
        for rec in _read_json(p):
            if rec.get("sample_id"):
                out[rec["sample_id"]] = rec
    return out


def _load_mask_for(truth: dict, h: int, w: int):
    rel = truth.get("mask")
    if not rel:
        return None
    path = DATASET_ROOT / rel
    if not path.exists():
        return None
    with Image.open(path) as im:
        arr = np.asarray(im.convert("L"))
    if arr.shape[:2] != (h, w):
        arr = cv2.resize(arr, (w, h), interpolation=cv2.INTER_NEAREST)
    return arr > 0


def _map_bbox_metrics(arr, h, w, mask, threshold):
    if arr is None:
        return {"has_high": False, "high_fraction": None, "peak": None,
                "mean": None, "high_pixels": 0, "pred_bbox_pixels": None,
                "pred_bbox_1000": None, "iou_bbox": None, "iou_mask": None,
                "mask_coverage": None, "high_fraction_in_mask": None,
                "hit": False}
    arr = np.asarray(arr, dtype=np.float64)
    if arr.shape[:2] != (h, w):
        arr = cv2.resize(arr, (w, h), interpolation=cv2.INTER_LINEAR)
    high = arr >= threshold
    out = {
        "has_high": bool(high.any()),
        "high_fraction": float(high.mean()),
        "high_pixels": int(high.sum()),
        "peak": float(np.nanmax(arr)) if arr.size else None,
        "mean": float(np.nanmean(arr)) if arr.size else None,
        "pred_bbox_pixels": None, "pred_bbox_1000": None,
        "iou_bbox": None, "iou_mask": None, "mask_coverage": None,
        "high_fraction_in_mask": None, "hit": False,
    }
    if high.any():
        ys, xs = np.where(high)
        pred = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
        out["pred_bbox_pixels"] = pred
        out["pred_bbox_1000"] = [
            int(round(pred[0] / max(1, h) * 1000)),
            int(round(pred[1] / max(1, w) * 1000)),
            int(round(pred[2] / max(1, h) * 1000)),
            int(round(pred[3] / max(1, w) * 1000)),
        ]
        if mask is not None:
            ys_m, xs_m = np.where(mask)
            if ys_m.size:
                truth_bbox = [int(ys_m.min()), int(xs_m.min()),
                              int(ys_m.max()) + 1, int(xs_m.max()) + 1]
                out["iou_bbox"] = float(bbox_iou(pred, truth_bbox))
                out["hit"] = bool(out["iou_bbox"] >= 0.1)
            pred_mask = np.zeros((h, w), bool)
            pred_mask[pred[0]:pred[2], pred[1]:pred[3]] = True
            inter = int((pred_mask & mask).sum())
            union = int((pred_mask | mask).sum())
            out["iou_mask"] = inter / union if union else 0.0
            out["mask_coverage"] = (float((pred_mask & mask).sum()) / float(mask.sum())
                                    if mask.sum() else None)
            out["high_fraction_in_mask"] = (
                float((high & mask).sum()) / max(1, int(high.sum())))
    return out


def _pixel_stats(arr, h, w, mask, threshold):
    """Pixel-level TP/FP/FN and IoU/F1 at original image resolution."""
    arr = np.asarray(arr, dtype=np.float64)
    if arr.shape[:2] != (h, w):
        arr = cv2.resize(arr, (w, h), interpolation=cv2.INTER_LINEAR)
    high = arr >= threshold
    if mask is None:
        # Unedited images: every positive pixel is a false response.
        return {"tp": 0, "fp": int(high.sum()), "fn": 0,
                "iou": None, "f1": None, "pred_pixels": int(high.sum()),
                "truth_pixels": 0, "high_fraction": float(high.mean())}
    tp = int((high & mask).sum())
    fp = int((high & ~mask).sum())
    fn = int((~high & mask).sum())
    denom_iou = tp + fp + fn
    denom_f1 = 2 * tp + fp + fn
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "iou": float(tp / denom_iou) if denom_iou else 0.0,
        "f1": float(2 * tp / denom_f1) if denom_f1 else 0.0,
        "pred_pixels": int(high.sum()), "truth_pixels": int(mask.sum()),
        "high_fraction": float(high.mean()),
    }


def _mask_fraction_in_bbox(bbox_1000, h, w, mask):
    if not bbox_1000 or mask is None:
        return None
    y0, x0, y1, x1 = bbox_1000
    py0 = max(0, min(h - 1, int(round(y0 / 1000 * h))))
    px0 = max(0, min(w - 1, int(round(x0 / 1000 * w))))
    py1 = max(py0 + 1, min(h, int(round(y1 / 1000 * h))))
    px1 = max(px0 + 1, min(w, int(round(x1 / 1000 * w))))
    return float(mask[py0:py1, px0:px1].sum()) / max(1, int(mask.sum()))


def _load_maps(truth_by, b_recs, c_recs, cat_recs):
    rows = []
    maps_by_sid = {}
    for truth in _read_json(TRUTH_PATH):
        sid = truth["sample_id"]
        b_rec = (b_recs.get(sid) or {}).get("trufor") or {}
        c_rec = (c_recs.get(sid) or {}).get("pim") or {}
        cat_rec = (cat_recs.get(sid) or {}).get("catnet") or {}
        image_path = DATASET_ROOT / "images" / f"{sid}.jpg"
        img = cv2.imread(str(image_path))
        if img is None:
            raise RuntimeError(f"image unreadable: {image_path}")
        h, w = img.shape[:2]
        mask = _load_mask_for(truth, h, w)
        b_map = c_map = cat_map = None
        b_path = b_rec.get("map_cache_path")
        if b_path and Path(b_path).exists():
            d = np.load(b_path, allow_pickle=True)
            b_map = d["map"] if "map" in d.files else None
        c_path = c_rec.get("map_cache_path")
        if c_path and Path(c_path).exists():
            d = np.load(c_path, allow_pickle=True)
            key = "map_uint8" if "map_uint8" in d.files else (
                "map" if "map" in d.files else None)
            if key:
                c_map = np.asarray(d[key], dtype=np.float64)
                if key == "map_uint8":
                    c_map = c_map / 255.0
        cat_rel = cat_rec.get("response_aligned_npy")
        cat_path = ROOT / cat_rel if cat_rel else None
        if cat_path and cat_path.exists():
            cat_map = np.load(cat_path).astype(np.float64)
        maps = {"TruFor": b_map, "PIM": c_map, "CAT-Net": cat_map}
        maps_by_sid[sid] = maps
        row = {
            "sample_id": sid,
            "dataset": truth.get("dataset"),
            "source_id": truth.get("source_id"),
            "group": truth.get("group"),
            "label": truth.get("label"),
            "local": truth.get("local"),
            "score_primary": bool(truth.get("score_primary")),
            "mask_kind": truth.get("mask_kind"),
            "mask_ratio": truth.get("mask_ratio"),
            "notes": truth.get("notes"),
            "width": w, "height": h,
            "has_mask": bool(mask is not None and mask.any()),
            "image_path": str(image_path.relative_to(ROOT)),
            "mask_path": truth.get("mask"),
            "TruFor_score": b_rec.get("score"),
            "TruFor_local_decision": b_rec.get("local_decision"),
            "PIM_peak_record": (c_rec.get("stats") or {}).get("anomaly_peak"),
            "PIM_high_fraction_record": (c_rec.get("stats") or {}).get("high_response_fraction"),
            "CAT_peak_record": (cat_rec.get("stats") or {}).get("anomaly_peak"),
            "CAT_inference_s": cat_rec.get("inference_s"),
            "CAT_preprocess_s": cat_rec.get("preprocess_s"),
            "CAT_postprocess_s": cat_rec.get("postprocess_s"),
            "CAT_elapsed_s": cat_rec.get("elapsed_s"),
            "CAT_cuda_peak_allocated_mb": cat_rec.get("cuda_peak_allocated_mb"),
            "CAT_cuda_peak_reserved_mb": cat_rec.get("cuda_peak_reserved_mb"),
            "CAT_candidate_count": cat_rec.get("candidate_count"),
            "CAT_has_high_0.5": cat_rec.get("has_high_response"),
            "CAT_high_response_bbox_1000": cat_rec.get("high_response_bbox_normalized_1000"),
        }
        for method in METHOD_KEYS:
            arr = maps[method]
            for th in THRESHOLDS:
                mb = _map_bbox_metrics(arr, h, w, mask, th)
                ps = _pixel_stats(arr, h, w, mask, th)
                key = f"{method}_th{th}"
                row[f"{method}_has_high_{th}"] = mb["has_high"]
                row[f"{method}_high_fraction_{th}"] = mb["high_fraction"]
                row[f"{method}_peak_{th}"] = mb["peak"]
                row[f"{method}_mean_{th}"] = mb["mean"]
                row[f"{method}_bbox_1000_{th}"] = mb["pred_bbox_1000"]
                row[f"{method}_hit_{th}"] = mb["hit"]
                row[f"{method}_iou_bbox_{th}"] = mb["iou_bbox"]
                row[f"{method}_mask_coverage_{th}"] = mb["mask_coverage"]
                row[f"{method}_high_fraction_in_mask_{th}"] = mb["high_fraction_in_mask"]
                row[f"{method}_pixel_iou_{th}"] = ps["iou"]
                row[f"{method}_pixel_f1_{th}"] = ps["f1"]
                row[f"{method}_pixel_tp_{th}"] = ps["tp"]
                row[f"{method}_pixel_fp_{th}"] = ps["fp"]
                row[f"{method}_pixel_fn_{th}"] = ps["fn"]
                row[f"{method}_pixel_pred_pixels_{th}"] = ps["pred_pixels"]
        # extra candidate top info for CAT
        cands = cat_rec.get("candidates") or []
        if cands:
            top = cands[0]
            row["CAT_top_candidate_bbox_1000"] = top.get("bbox_normalized_1000")
            row["CAT_top_candidate_mean_response"] = top.get("mean_response")
            row["CAT_top_candidate_area_fraction"] = top.get("area_fraction")
        rows.append(row)
    return rows, maps_by_sid


def _summarize(rows, maps_by_sid, method, th):
    edited = [r for r in rows if r.get("score_primary") and r.get("local") == "Tampered"]
    unedited = [r for r in rows if r.get("score_primary") and r.get("local") == "Not tampered"]
    ed = []
    for r in edited:
        iou = r.get(f"{method}_pixel_iou_{th}")
        f1 = r.get(f"{method}_pixel_f1_{th}")
        ed.append({
            "sample_id": r["sample_id"], "source_id": r["source_id"],
            "dataset": r["dataset"], "mask_kind": r["mask_kind"],
            "has_high": bool(r.get(f"{method}_has_high_{th}")),
            "hit": bool(r.get(f"{method}_hit_{th}")),
            "iou_bbox": r.get(f"{method}_iou_bbox_{th}"),
            "iou_mask": r.get(f"{method}_mask_coverage_{th}"),
            "high_fraction_in_mask": r.get(f"{method}_high_fraction_in_mask_{th}"),
            "pixel_iou": iou, "pixel_f1": f1,
            "tp": int(r.get(f"{method}_pixel_tp_{th}") or 0),
            "fp": int(r.get(f"{method}_pixel_fp_{th}") or 0),
            "fn": int(r.get(f"{method}_pixel_fn_{th}") or 0),
            "high_fraction": r.get(f"{method}_high_fraction_{th}"),
            "peak": r.get(f"{method}_peak_{th}"),
        })
    tp = sum(x["tp"] for x in ed)
    fp = sum(x["fp"] for x in ed)
    fn = sum(x["fn"] for x in ed)
    # Pixel micro over all 46 primary: unedited images are empty masks, so
    # all predicted high pixels are FP; include them in union/F1 denominators.
    uned_fp = sum(int(r.get(f"{method}_pixel_fp_{th}") or 0) for r in unedited)
    all_tp, all_fp, all_fn = tp, fp + uned_fp, fn
    un = []
    for r in unedited:
        un.append({
            "sample_id": r["sample_id"], "source_id": r["source_id"],
            "dataset": r["dataset"], "group": r["group"],
            "has_high": bool(r.get(f"{method}_has_high_{th}")),
            "high_fraction": r.get(f"{method}_high_fraction_{th}"),
            "peak": r.get(f"{method}_peak_{th}"),
        })
    return {
        "method": method,
        "threshold": th,
        "edited": {
            "n": len(ed),
            "any_high_n": sum(1 for x in ed if x["has_high"]),
            "any_high_rate": _rate(sum(1 for x in ed if x["has_high"]), len(ed)),
            "hit_n": sum(1 for x in ed if x["hit"]),
            "hit_rate": _rate(sum(1 for x in ed if x["hit"]), len(ed)),
            "miss_hit_n": sum(1 for x in ed if not x["hit"]),
            "miss_no_high_n": sum(1 for x in ed if not x["has_high"]),
            "mask_overlap_any_n": sum(1 for x in ed if x["tp"] > 0),
            "macro_pixel_iou": _mean([x["pixel_iou"] for x in ed]),
            "macro_pixel_f1": _mean([x["pixel_f1"] for x in ed]),
            "micro_pixel_iou": (round(tp / (tp + fp + fn), 6)
                                if (tp + fp + fn) else None),
            "micro_pixel_f1": (round(2 * tp / (2 * tp + fp + fn), 6)
                               if (2 * tp + fp + fn) else None),
            "micro_tp": tp, "micro_fp": fp, "micro_fn": fn,
            "mean_bbox_iou": _mean([x["iou_bbox"] for x in ed]),
            "hit_ids": [x["sample_id"] for x in ed if x["hit"]],
            "miss_hit_ids": [x["sample_id"] for x in ed if not x["hit"]],
            "miss_no_high_ids": [x["sample_id"] for x in ed if not x["has_high"]],
        },
        "unedited": {
            "n": len(un),
            "any_high_n": sum(1 for x in un if x["has_high"]),
            "any_high_rate": _rate(sum(1 for x in un if x["has_high"]), len(un)),
            "any_high_ids": [x["sample_id"] for x in un if x["has_high"]],
            "mean_high_fraction": _mean([x["high_fraction"] for x in un]),
            "mean_peak": _mean([x["peak"] for x in un]),
            "mean_response": _mean([r.get(f"{method}_mean_{th}") for r in unedited]),
        },
        "all46_pixel_micro": {
            "n": len(edited) + len(unedited),
            "tp": all_tp, "fp": all_fp, "fn": all_fn,
            "iou": round(all_tp / (all_tp + all_fp + all_fn), 6)
            if (all_tp + all_fp + all_fn) else None,
            "f1": round(2 * all_tp / (2 * all_tp + all_fp + all_fn), 6)
            if (2 * all_tp + all_fp + all_fn) else None,
        },
        "edited_per_image": ed,
    }


def _summarize_dataset(rows, method, th, dataset):
    sub = [r for r in rows if r.get("score_primary") and r.get("dataset") == dataset]
    edited = [r for r in sub if r.get("local") == "Tampered"]
    unedited = [r for r in sub if r.get("local") == "Not tampered"]
    ed_metrics = []
    for r in edited:
        ed_metrics.append(r)
    def mean_key(key):
        return _mean([r.get(key) for r in edited])
    return {
        "dataset": dataset, "n": len(sub),
        "edited_n": len(edited), "unedited_n": len(unedited),
        "edited_hit_n": sum(1 for r in edited if r.get(f"{method}_hit_{th}")),
        "edited_hit_rate": _rate(sum(1 for r in edited if r.get(f"{method}_hit_{th}")), len(edited)),
        "edited_any_high_n": sum(1 for r in edited if r.get(f"{method}_has_high_{th}")),
        "edited_macro_pixel_iou": mean_key(f"{method}_pixel_iou_{th}"),
        "edited_macro_pixel_f1": mean_key(f"{method}_pixel_f1_{th}"),
        "edited_mean_bbox_iou": mean_key(f"{method}_iou_bbox_{th}"),
        "unedited_any_high_n": sum(1 for r in unedited if r.get(f"{method}_has_high_{th}")),
        "unedited_mean_high_fraction": _mean([r.get(f"{method}_high_fraction_{th}") for r in unedited]),
        "unedited_mean_peak": _mean([r.get(f"{method}_peak_{th}") for r in unedited]),
    }


def _complementarity(rows, maps_by_sid):
    edited = [r for r in rows if r.get("score_primary") and r.get("local") == "Tampered"]
    unedited = [r for r in rows if r.get("score_primary") and r.get("local") == "Not tampered"]

    def info(r):
        return {"sample_id": r["sample_id"], "source_id": r["source_id"],
                "dataset": r["dataset"], "group": r["group"],
                "mask_kind": r["mask_kind"]}

    both_miss_cat_hit = [info(r) for r in edited
                         if not r["TruFor_hit_0.5"] and not r["PIM_hit_0.5"] and r["CAT-Net_hit_0.5"]]
    existing_hit_cat_miss = [info(r) for r in edited
                             if (r["TruFor_hit_0.5"] or r["PIM_hit_0.5"]) and not r["CAT-Net_hit_0.5"]]
    both_existing_hit_cat_miss = [info(r) for r in edited
                                  if r["TruFor_hit_0.5"] and r["PIM_hit_0.5"]
                                  and not r["CAT-Net_hit_0.5"]]
    all_three_hit = [info(r) for r in edited
                     if r["TruFor_hit_0.5"] and r["PIM_hit_0.5"] and r["CAT-Net_hit_0.5"]]
    all_three_miss = [info(r) for r in edited
                      if not r["TruFor_hit_0.5"] and not r["PIM_hit_0.5"] and not r["CAT-Net_hit_0.5"]]
    patterns = collections.defaultdict(list)
    for r in edited:
        key = ("B" if r["TruFor_hit_0.5"] else "-") + ("C" if r["PIM_hit_0.5"] else "-") + ("K" if r["CAT-Net_hit_0.5"] else "-")
        patterns[key].append(r["sample_id"])

    def cover(subset):
        n = len(subset)
        b = sum(1 for r in subset if r["TruFor_hit_0.5"])
        c = sum(1 for r in subset if r["PIM_hit_0.5"])
        k = sum(1 for r in subset if r["CAT-Net_hit_0.5"])
        ex = sum(1 for r in subset if r["TruFor_hit_0.5"] or r["PIM_hit_0.5"])
        allu = sum(1 for r in subset if r["TruFor_hit_0.5"] or r["PIM_hit_0.5"] or r["CAT-Net_hit_0.5"])
        return {
            "n": n, "trufor_hit_n": b, "pim_hit_n": c, "catnet_hit_n": k,
            "existing_union_hit_n": ex,
            "existing_union_hit_rate": _rate(ex, n),
            "all_union_hit_n": allu,
            "all_union_hit_rate": _rate(allu, n),
            "incremental_cat_hits_over_existing_miss_n": sum(
                1 for r in subset if (not (r["TruFor_hit_0.5"] or r["PIM_hit_0.5"]))
                and r["CAT-Net_hit_0.5"]),
        }

    # Unedited false-response / added-response analysis.
    uned = []
    for r in unedited:
        sid = r["sample_id"]
        h, w = int(r["height"]), int(r["width"])
        maps = maps_by_sid[sid]
        entry = {"sample_id": sid, "source_id": r["source_id"],
                 "dataset": r["dataset"], "group": r["group"]}
        for th in THRESHOLDS:
            high = {}
            for m in METHOD_KEYS:
                arr = maps[m]
                if arr is None:
                    high[m] = None
                    continue
                arr = np.asarray(arr, dtype=np.float64)
                if arr.shape[:2] != (h, w):
                    arr = cv2.resize(arr, (w, h), interpolation=cv2.INTER_LINEAR)
                high[m] = arr >= th
            b = high.get("TruFor")
            c = high.get("PIM")
            k = high.get("CAT-Net")
            ex = None
            if b is not None and c is not None:
                ex = b | c
            elif b is not None:
                ex = b
            elif c is not None:
                ex = c
            k_pos = bool(k is not None and k.any())
            ex_pos = bool(ex is not None and ex.any())
            extra_pixels = 0
            extra_frac = None
            cat_over_union = None
            if k is not None and ex is not None:
                extra = k & ~ex
                extra_pixels = int(extra.sum())
                extra_frac = float(extra.mean())
                cat_over_union = (float(extra.sum()) / float(k.sum())
                                  if k.sum() else None)
            entry[f"th{th}"] = {
                "trufor_any_high": bool(b is not None and b.any()),
                "pim_any_high": bool(c is not None and c.any()),
                "catnet_any_high": k_pos,
                "existing_union_any_high": ex_pos,
                "catnet_unique_any_high": bool(k_pos and not ex_pos),
                "catnet_high_fraction": (float(k.mean()) if k is not None else None),
                "existing_union_high_fraction": (float(ex.mean()) if ex is not None else None),
                "catnet_added_false_pixels": extra_pixels,
                "catnet_added_false_fraction": extra_frac,
                "catnet_high_outside_existing_ratio": cat_over_union,
            }
        uned.append(entry)
    by_th_extra = {}
    for th in THRESHOLDS:
        x = [e[f"th{th}"] for e in uned]
        by_th_extra[str(th)] = {
            "n": len(x),
            "trufor_any_high_n": sum(1 for v in x if v["trufor_any_high"]),
            "pim_any_high_n": sum(1 for v in x if v["pim_any_high"]),
            "catnet_any_high_n": sum(1 for v in x if v["catnet_any_high"]),
            "existing_union_any_high_n": sum(1 for v in x if v["existing_union_any_high"]),
            "catnet_unique_any_high_n": sum(1 for v in x if v["catnet_unique_any_high"]),
            "catnet_unique_any_high_ids": [
                e["sample_id"] for e in uned if e[f"th{th}"]["catnet_unique_any_high"]],
            "catnet_added_false_images_n": sum(
                1 for v in x if (v["catnet_added_false_pixels"] or 0) > 0),
            "catnet_added_false_images_ids": [
                e["sample_id"] for e in uned
                if (e[f"th{th}"]["catnet_added_false_pixels"] or 0) > 0],
            "mean_catnet_high_fraction": _mean([v["catnet_high_fraction"] for v in x]),
            "mean_existing_union_high_fraction": _mean([v["existing_union_high_fraction"] for v in x]),
            "mean_catnet_added_false_fraction": _mean([v["catnet_added_false_fraction"] for v in x]),
            "mean_catnet_high_outside_existing_ratio": _mean([v["catnet_high_outside_union_ratio"] for v in x])
            if False else _mean([v.get("catnet_high_outside_existing_ratio") for v in x]),
        }
    datasets = sorted({r["dataset"] for r in edited})
    by_ds = {ds: cover([r for r in edited if r["dataset"] == ds]) for ds in datasets}
    out = {
        "threshold": HIGH,
        "definition": "hit = map>=threshold union bbox IoU>=0.1 vs truth mask bbox (§14.112/§14.171 criterion); CAT-Net has no official image-level score; unedited false response = any pixel>=threshold.",
        "edited_31": {
            "existing_both_miss_cat_hit": both_miss_cat_hit,
            "existing_both_miss_cat_hit_n": len(both_miss_cat_hit),
            "existing_at_least_one_hit_cat_miss": existing_hit_cat_miss,
            "existing_at_least_one_hit_cat_miss_n": len(existing_hit_cat_miss),
            "existing_both_hit_cat_miss": both_existing_hit_cat_miss,
            "existing_both_hit_cat_miss_n": len(both_existing_hit_cat_miss),
            "all_three_hit": all_three_hit,
            "all_three_hit_n": len(all_three_hit),
            "all_three_miss": all_three_miss,
            "all_three_miss_n": len(all_three_miss),
            "hit_patterns": {k: {"n": len(v), "sample_ids": v}
                             for k, v in sorted(patterns.items())},
            "coverage_overall": cover(edited),
            "coverage_by_dataset": by_ds,
        },
        "unedited_15": {
            "thresholds": by_th_extra,
            "per_image": uned,
        },
        "agent_actual_context": {},
    }
    # Read §14.171 Agent actual (E deep) and single-expert context, no re-run.
    try:
        old_summary_path = BASE_ANALYSIS_DIR / "summary.json"
        old = _read_json(old_summary_path)
        out["agent_actual_context"] = {
            "source": str(old_summary_path.relative_to(ROOT)) if old_summary_path.is_relative_to(ROOT) else str(old_summary_path),
            "E_deep_localization_all_edited": old["localization"]["E_deep"]["all_edited"],
            "E_deep_local_metrics": old["local"]["E_deep"],
            "B_trufor_local_metrics": old["local"]["B_trufor"],
            "note": "Agent E deep final suspicious_regions hit/label vs raw expert map capability; D fast has no local output.",
        }
    except Exception as exc:  # noqa: BLE001
        out["agent_actual_context"] = {"error": f"{type(exc).__name__}: {exc}"}
    return out


def _cost(rows):
    metadata = []
    for batch in ("batch1", "batch2"):
        p = EXP / "CAT_net" / batch / "run_meta.json"
        if p.exists():
            metadata.append(_read_json(p))
    cat_records = [r for r in rows if r.get("CAT_elapsed_s") is not None]
    inf = [r["CAT_inference_s"] for r in rows if r.get("CAT_inference_s") is not None]
    pre = [r["CAT_preprocess_s"] for r in rows if r.get("CAT_preprocess_s") is not None]
    elapsed = [r["CAT_elapsed_s"] for r in rows if r.get("CAT_elapsed_s") is not None]
    peaks = [r["CAT_cuda_peak_allocated_mb"] for r in rows
             if r.get("CAT_cuda_peak_allocated_mb") is not None]
    reserved = [r["CAT_cuda_peak_reserved_mb"] for r in rows
                if r.get("CAT_cuda_peak_reserved_mb") is not None]
    total_wall = sum(float(m.get("elapsed_s") or 0) for m in metadata)
    gpu_peaks = [((m.get("gpu_summary") or {}).get("peak_used_mb")) for m in metadata]
    weights = Path("/root/autodl-tmp/third_party/CAT-Net/output/splicing_dataset/CAT_full/CAT_full_v2.pth.tar")
    cat_cost = {
        "n": len(cat_records),
        "total_wall_s": round(total_wall, 3),
        "batch_elapsed_s": [m.get("elapsed_s") for m in metadata],
        "model_load_s": [((m.get("timings") or {}).get("model_load_s")) for m in metadata],
        "per_image_wall_s": round(total_wall / len(cat_records), 3) if cat_records else None,
        "throughput_images_per_hour": round(3600 * len(cat_records) / total_wall, 2) if total_wall else None,
        "inference_s_mean": _mean(inf),
        "inference_s_p50": round(_percentile(inf, 0.5), 4) if inf else None,
        "inference_s_p95": round(_percentile(inf, 0.95), 4) if inf else None,
        "preprocess_s_mean": _mean(pre),
        "preprocess_s_p50": round(_percentile(pre, 0.5), 4) if pre else None,
        "preprocess_s_p95": round(_percentile(pre, 0.95), 4) if pre else None,
        "elapsed_s_mean": _mean(elapsed),
        "elapsed_s_p50": round(_percentile(elapsed, 0.5), 4) if elapsed else None,
        "elapsed_s_p95": round(_percentile(elapsed, 0.95), 4) if elapsed else None,
        "cuda_peak_allocated_mb_max": round(max(peaks), 1) if peaks else None,
        "cuda_peak_reserved_mb_max": round(max(reserved), 1) if reserved else None,
        "nvidia_smi_peak_used_mb": max([p for p in gpu_peaks if p is not None], default=None),
        "weights_path": str(weights),
        "weights_size_bytes": weights.stat().st_size if weights.exists() else None,
        "weights_size_mb": round(weights.stat().st_size / 1e6, 2) if weights.exists() else None,
    }
    # Existing TruFor/PIM costs from §14.171 records/meta (no re-run).
    old_cost = _read_json(BASE_ANALYSIS_DIR / "cost_metrics.json")
    def old_entry(name, weight_path):
        x = old_cost.get(name) or {}
        wp = Path(weight_path)
        n = x.get("n")
        sum_e = x.get("per_image_sum_elapsed_s")
        inf_mean = (round(float(sum_e) / n, 4)
                    if isinstance(sum_e, (int, float)) and n else None)
        return {
            "n": n, "total_wall_s": x.get("total_wall_s"),
            "per_image_wall_s": x.get("per_image_wall_s"),
            "throughput_images_per_hour": x.get("throughput_images_per_hour"),
            "inference_s_mean": inf_mean,
            "elapsed_p50_s": x.get("elapsed_p50_s"),
            "elapsed_p95_s": x.get("elapsed_p95_s"),
            "elapsed_mean_s": x.get("elapsed_mean_s"),
            "peak_vram_mb": x.get("peak_vram_mb"),
            "weights_path": str(wp),
            "weights_size_bytes": wp.stat().st_size if wp.exists() else None,
            "weights_size_mb": round(wp.stat().st_size / 1e6, 2) if wp.exists() else None,
            "source": "§14.171 existing records/run_meta; no re-run",
        }
    return {
        "CAT-Net": cat_cost,
        "TruFor": old_entry("B_trufor", "/root/autodl-tmp/third_party/TruFor/pretrained_models/trufor.pth.tar"),
        "PIM": old_entry("C_pim", "/root/autodl-tmp/third_party/pim/weights/ckpt.pth"),
    }


def _cord_observation(rows, b_recs, c_recs, cat_recs):
    out = []
    for r in rows:
        if r.get("dataset") != "CORD":
            continue
        sid = r["sample_id"]
        b = (b_recs.get(sid) or {}).get("trufor") or {}
        c = (c_recs.get(sid) or {}).get("pim") or {}
        cat = (cat_recs.get(sid) or {}).get("catnet") or {}
        out.append({
            "sample_id": sid, "source_id": r["source_id"], "notes": r.get("notes"),
            "width": r["width"], "height": r["height"],
            "TruFor_score": b.get("score"),
            "TruFor_local_decision": b.get("local_decision"),
            "TruFor_peak": (b.get("stats") or {}).get("anomaly_peak"),
            "PIM_peak": (c.get("stats") or {}).get("anomaly_peak"),
            "PIM_high_fraction_0.5": (c.get("stats") or {}).get("high_response_fraction"),
            "CAT_peak": (cat.get("stats") or {}).get("anomaly_peak"),
            "CAT_mean": (cat.get("stats") or {}).get("anomaly_mean"),
            "CAT_high_fraction_0.5": (cat.get("threshold_diagnostics") or {}).get("0.5", {}).get("high_fraction"),
            "CAT_high_fraction_0.75": (cat.get("threshold_diagnostics") or {}).get("0.75", {}).get("high_fraction"),
            "CAT_high_fraction_0.9": (cat.get("threshold_diagnostics") or {}).get("0.9", {}).get("high_fraction"),
            "CAT_has_high_0.5": (cat.get("threshold_diagnostics") or {}).get("0.5", {}).get("has_high"),
            "CAT_has_high_0.75": (cat.get("threshold_diagnostics") or {}).get("0.75", {}).get("has_high"),
            "CAT_has_high_0.9": (cat.get("threshold_diagnostics") or {}).get("0.9", {}).get("has_high"),
            "CAT_bbox_1000": cat.get("high_response_bbox_normalized_1000"),
            "CAT_candidate_count": cat.get("candidate_count"),
            "CAT_top_candidate": (cat.get("candidates") or [None])[0],
            "CAT_inference_s": cat.get("inference_s"),
            "CAT_elapsed_s": cat.get("elapsed_s"),
        })
    return out



def _load_tif_mask(path: Path, width: int, height: int):
    if not path.exists():
        return None
    try:
        with Image.open(path) as im:
            arr = np.asarray(im.convert("L"))
        if arr.shape[:2] != (height, width):
            arr = cv2.resize(arr, (width, height), interpolation=cv2.INTER_NEAREST)
        return arr > 0
    except Exception:  # noqa: BLE001
        return None


def _method_image_stats(row, method, th=HIGH):
    return {
        "peak": row.get(f"{method}_peak_{th}"),
        "mean": row.get(f"{method}_mean_{th}"),
        "has_high": bool(row.get(f"{method}_has_high_{th}")),
        "high_fraction": row.get(f"{method}_high_fraction_{th}"),
        "highest_fraction_in_mask": row.get(f"{method}_high_fraction_in_mask_{th}"),
        "hit": bool(row.get(f"{method}_hit_{th}")),
        "iou_bbox": row.get(f"{method}_iou_bbox_{th}"),
        "mask_coverage": row.get(f"{method}_mask_coverage_{th}"),
        "pixel_iou": row.get(f"{method}_pixel_iou_{th}"),
        "pixel_f1": row.get(f"{method}_pixel_f1_{th}"),
        "tp": int(row.get(f"{method}_pixel_tp_{th}") or 0),
        "fp": int(row.get(f"{method}_pixel_fp_{th}") or 0),
        "fn": int(row.get(f"{method}_pixel_fn_{th}") or 0),
        "bbox_1000": row.get(f"{method}_bbox_1000_{th}"),
    }


def _special_analysis(rows, maps_by_sid):
    out = {}
    # FakeFlickr by group R/G/T/E: R/G are Not tampered; T/E are Tampered.
    ff = {}
    for g in ("R", "G", "T", "E"):
        sub = [r for r in rows if r.get("score_primary") and r.get("dataset") == "FakeFlickr"
               and r.get("group") == g]
        entry = {"n": len(sub), "methods": {}}
        for method in METHOD_KEYS:
            edited = [r for r in sub if r["local"] == "Tampered"]
            entry["methods"][method] = {
                "peak_mean": _mean([r.get(f"{method}_peak_0.5") for r in sub]),
                "mean_response_mean": _mean([r.get(f"{method}_mean_0.5") for r in sub]),
                "high_fraction_mean": _mean([r.get(f"{method}_high_fraction_0.5") for r in sub]),
                "any_high_n": sum(1 for r in sub if r.get(f"{method}_has_high_0.5")),
                "edited_hit_n": sum(1 for r in edited if r.get(f"{method}_hit_0.5")),
                "edited_n": len(edited),
                "edited_macro_pixel_iou": _mean([r.get(f"{method}_pixel_iou_0.5") for r in edited]),
                "edited_macro_pixel_f1": _mean([r.get(f"{method}_pixel_f1_0.5") for r in edited]),
            }
        ff[g] = entry
    out["FakeFlickr_by_group"] = ff
    out["FakeFlickr_rows"] = [{
        "sample_id": r["sample_id"], "source_id": r["source_id"],
        "group": r["group"], "notes": r.get("notes"),
        "mask_ratio": r.get("mask_ratio"),
        **{f"{m}_{k}": v for m in METHOD_KEYS
           for k, v in _method_image_stats(r, m).items()
           if k in ("peak", "high_fraction", "has_high", "hit", "pixel_iou", "pixel_f1")},
    } for r in rows if r.get("score_primary") and r.get("dataset") == "FakeFlickr"]
    # DocTamper
    dt = []
    for r in rows:
        if r.get("score_primary") and r.get("dataset") == "DocTamper":
            item = {"sample_id": r["sample_id"], "source_id": r["source_id"],
                    "notes": r.get("notes"), "mask_kind": r.get("mask_kind"),
                    "mask_ratio": r.get("mask_ratio"),
                    "methods": {m: _method_image_stats(r, m) for m in METHOD_KEYS},
                    "CAT_candidates": r.get("CAT_candidate_count"),
                    "CAT_top_candidate_bbox_1000": r.get("CAT_top_candidate_bbox_1000"),
                    "CAT_top_candidate_mean_response": r.get("CAT_top_candidate_mean_response"),
                    "CAT_top_candidate_area_fraction": r.get("CAT_top_candidate_area_fraction")}
            dt.append(item)
    out["DocTamper"] = {
        "rows": dt,
        "summary": {m: {
            "hit_n": sum(1 for x in dt if x["methods"][m]["hit"]),
            "any_high_n": sum(1 for x in dt if x["methods"][m]["has_high"]),
            "macro_pixel_iou": _mean([x["methods"][m]["pixel_iou"] for x in dt]),
            "macro_pixel_f1": _mean([x["methods"][m]["pixel_f1"] for x in dt]),
        } for m in METHOD_KEYS},
    }
    # OpenForensics
    of = []
    for r in rows:
        if r.get("score_primary") and r.get("dataset") == "OpenForensics":
            item = {"sample_id": r["sample_id"], "source_id": r["source_id"],
                    "notes": r.get("notes"), "mask_ratio": r.get("mask_ratio"),
                    "methods": {m: _method_image_stats(r, m) for m in METHOD_KEYS},
                    "CAT_candidates": r.get("CAT_candidate_count"),
                    "CAT_top_candidate_bbox_1000": r.get("CAT_top_candidate_bbox_1000"),
                    "CAT_top_candidate_mean_response": r.get("CAT_top_candidate_mean_response")}
            of.append(item)
    out["OpenForensics"] = {
        "rows": of,
        "summary": {m: {
            "hit_n": sum(1 for x in of if x["methods"][m]["hit"]),
            "any_high_n": sum(1 for x in of if x["methods"][m]["has_high"]),
            "macro_pixel_iou": _mean([x["methods"][m]["pixel_iou"] for x in of]),
            "macro_pixel_f1": _mean([x["methods"][m]["pixel_f1"] for x in of]),
        } for m in METHOD_KEYS},
    }
    # COVERAGE: T5 masks copy/paste/forged; R5 unedited.
    cov = []
    for r in rows:
        if not (r.get("score_primary") and r.get("dataset") == "COVERAGE"):
            continue
        item = {"sample_id": r["sample_id"], "source_id": r["source_id"],
                "group": r["group"], "notes": r.get("notes"),
                "mask_ratio": r.get("mask_ratio"),
                "methods": {m: _method_image_stats(r, m) for m in METHOD_KEYS}}
        if r["group"] == "T":
            sid = r["sample_id"]
            src = str(r["source_id"])
            h, w = int(r["height"]), int(r["width"])
            base = ROOT / "dataset/COVERAGE/mask"
            masks = {name: _load_tif_mask(base / f"{src}{name}.tif", w, h)
                     for name in ("copy", "paste", "forged")}
            high_dist = {}
            for m in METHOD_KEYS:
                arr = maps_by_sid[sid].get(m)
                if arr is None:
                    high_dist[m] = None
                    continue
                arr = np.asarray(arr, dtype=np.float64)
                if arr.shape[:2] != (h, w):
                    arr = cv2.resize(arr, (w, h), interpolation=cv2.INTER_LINEAR)
                high = arr >= HIGH
                n_high = int(high.sum())
                dist = {"high_pixels": n_high}
                for name, mask in masks.items():
                    if mask is None:
                        dist[f"high_frac_in_{name}"] = None
                    elif n_high == 0:
                        dist[f"high_frac_in_{name}"] = None
                    else:
                        dist[f"high_frac_in_{name}"] = float((high & mask).sum()) / n_high
                if masks["forged"] is not None and n_high:
                    dist["high_frac_outside_forged"] = float((high & ~masks["forged"]).sum()) / n_high
                else:
                    dist["high_frac_outside_forged"] = None
                high_dist[m] = dist
            item["high_response_distribution"] = high_dist
        cov.append(item)
    out["COVERAGE"] = {
        "rows": cov,
        "summary_T": {m: {
            "hit_n": sum(1 for x in cov if x["group"] == "T" and x["methods"][m]["hit"]),
            "macro_pixel_iou": _mean([x["methods"][m]["pixel_iou"] for x in cov if x["group"] == "T"]),
            "macro_pixel_f1": _mean([x["methods"][m]["pixel_f1"] for x in cov if x["group"] == "T"]),
        } for m in METHOD_KEYS},
        "summary_R": {m: {
            "any_high_n": sum(1 for x in cov if x["group"] == "R" and x["methods"][m]["has_high"]),
            "high_fraction_mean": _mean([x["methods"][m]["high_fraction"] for x in cov if x["group"] == "R"]),
            "peak_mean": _mean([x["methods"][m]["peak"] for x in cov if x["group"] == "R"]),
        } for m in METHOD_KEYS},
    }
    return out


def main() -> int:
    global PILOT_EXP, EXP, TRUTH_PATH, DATASET_ROOT, BASE_ANALYSIS_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--base-exp", type=Path, default=None,
                    help="experiment dir containing B/C records and base analysis summary")
    ap.add_argument("--cat-exp", type=Path, default=None,
                    help="experiment dir containing CAT_net/batch*/records.json")
    ap.add_argument("--truth-path", type=Path, default=None)
    ap.add_argument("--image-root", type=Path, default=None,
                    help="dataset dir containing images/<sid>.jpg and masks/")
    ap.add_argument("--base-analysis-dir", type=Path, default=None,
                    help="directory containing base analyzer summary.json and cost_metrics.json")
    args = ap.parse_args()
    if args.base_exp is not None:
        PILOT_EXP = args.base_exp.resolve()
    if args.cat_exp is not None:
        EXP = args.cat_exp.resolve()
    if args.truth_path is not None:
        TRUTH_PATH = args.truth_path.resolve()
    else:
        TRUTH_PATH = PILOT_EXP / "manifests/truth_50.json"
    if args.image_root is not None:
        DATASET_ROOT = args.image_root.resolve()
    if args.base_analysis_dir is not None:
        BASE_ANALYSIS_DIR = args.base_analysis_dir.resolve()
    else:
        BASE_ANALYSIS_DIR = PILOT_EXP / "analysis"
    out_dir = args.out if args.out is not None else EXP / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    b_recs = _load_group_records("B_trufor")
    c_recs = _load_group_records("C_pim")
    cat_recs = _load_cat_records()
    rows, maps_by_sid = _load_maps(_read_json(TRUTH_PATH), b_recs, c_recs, cat_recs)
    # write unified per-image CSV
    _write_csv(out_dir / "per_image.csv", rows)
    # metrics per method & threshold
    metrics = {
        "schema": "catnet_pilot50_analysis_14172/1",
        "primary_n": sum(1 for r in rows if r["score_primary"]),
        "edited_n": sum(1 for r in rows if r["score_primary"] and r["local"] == "Tampered"),
        "unedited_n": sum(1 for r in rows if r["score_primary"] and r["local"] == "Not tampered"),
        "cord_n": sum(1 for r in rows if r["dataset"] == "CORD"),
        "definitions": {
            "thresholds": list(THRESHOLDS),
            "primary_threshold": HIGH,
            "pixel_metrics": "map>=threshold at original resolution vs GT mask pixels; edited macro=mean per-image IoU/F1 over 31 edited; micro=sum TP/(sumTP+sumFP+sumFN) over edited; all46 micro includes 15 unedited images as empty masks (all high pixels count as FP).",
            "hit": "map>=threshold union bbox (min/max high pixels) vs truth mask bbox IoU>=0.1, same as §14.112/§14.171 B/C map criterion.",
            "unedited_response": "any map pixel>=threshold on 15 Not tampered images; high_fraction is fraction of pixels>=threshold; peak is max map value.",
            "CAT_image_score": "CAT-Net has no official image-level score; pixel max response is NOT treated as an image-level tampering probability (same stance as PIM).",
        },
        "methods": {},
        "complementarity": {},
        "cost": {},
        "cord_observation": [],
    }
    per_method_rows = []
    per_dataset_rows = []
    per_threshold_rows = []
    for method in METHOD_KEYS:
        methods = {}
        for th in THRESHOLDS:
            summary = _summarize(rows, maps_by_sid, method, th)
            methods[str(th)] = summary
            per_threshold_rows.append({
                "method": method, "threshold": th,
                "edited_n": summary["edited"]["n"],
                "edited_hit_n": summary["edited"]["hit_n"],
                "edited_hit_rate": summary["edited"]["hit_rate"],
                "edited_any_high_n": summary["edited"]["any_high_n"],
                "edited_miss_hit_n": summary["edited"]["miss_hit_n"],
                "edited_miss_no_high_n": summary["edited"]["miss_no_high_n"],
                "edited_macro_pixel_iou": summary["edited"]["macro_pixel_iou"],
                "edited_macro_pixel_f1": summary["edited"]["macro_pixel_f1"],
                "edited_micro_pixel_iou": summary["edited"]["micro_pixel_iou"],
                "edited_micro_pixel_f1": summary["edited"]["micro_pixel_f1"],
                "edited_mean_bbox_iou": summary["edited"]["mean_bbox_iou"],
                "unedited_n": summary["unedited"]["n"],
                "unedited_any_high_n": summary["unedited"]["any_high_n"],
                "unedited_any_high_rate": summary["unedited"]["any_high_rate"],
                "unedited_mean_high_fraction": summary["unedited"]["mean_high_fraction"],
                "unedited_mean_peak": summary["unedited"]["mean_peak"],
                "all46_micro_pixel_iou": summary["all46_pixel_micro"]["iou"],
                "all46_micro_pixel_f1": summary["all46_pixel_micro"]["f1"],
            })
        # per dataset at primary threshold
        for ds in sorted({r["dataset"] for r in rows if r["score_primary"]}):
            ds_summary = _summarize_dataset(rows, method, HIGH, ds)
            per_dataset_rows.append({"method": method, **ds_summary})
        # by dataset at all thresholds too
        by_dataset_all_th = {}
        for ds in sorted({r["dataset"] for r in rows if r["score_primary"]}):
            by_dataset_all_th[ds] = {
                str(th): _summarize_dataset(rows, method, th, ds)
                for th in THRESHOLDS
            }
        methods["by_dataset_all_thresholds"] = by_dataset_all_th
        methods["by_mask_kind"] = {}
        for kind in sorted({r["mask_kind"] for r in rows
                            if r["score_primary"] and r["local"] == "Tampered"
                            and r.get("mask_kind")}):
            sub = [r for r in rows if r.get("score_primary")
                   and r.get("local") == "Tampered" and r.get("mask_kind") == kind]
            methods["by_mask_kind"][kind] = {
                "n": len(sub),
                "hit_n": sum(1 for r in sub if r[f"{method}_hit_{HIGH}"]),
                "hit_rate": _rate(sum(1 for r in sub if r[f"{method}_hit_{HIGH}"]), len(sub)),
                "macro_pixel_iou": _mean([r.get(f"{method}_pixel_iou_{HIGH}") for r in sub]),
                "macro_pixel_f1": _mean([r.get(f"{method}_pixel_f1_{HIGH}") for r in sub]),
                "mean_bbox_iou": _mean([r.get(f"{method}_iou_bbox_{HIGH}") for r in sub]),
            }
        metrics["methods"][method] = methods
        # primary-threshold summary row
        x = methods[str(HIGH)]
        per_method_rows.append({
            "method": method,
            "edited_n": x["edited"]["n"],
            "hit_n": x["edited"]["hit_n"],
            "hit_rate": x["edited"]["hit_rate"],
            "edited_any_high_n": x["edited"]["any_high_n"],
            "edited_miss_hit_n": x["edited"]["miss_hit_n"],
            "edited_miss_no_high_n": x["edited"]["miss_no_high_n"],
            "mask_overlap_any_n": x["edited"]["mask_overlap_any_n"],
            "macro_pixel_iou": x["edited"]["macro_pixel_iou"],
            "macro_pixel_f1": x["edited"]["macro_pixel_f1"],
            "micro_pixel_iou": x["edited"]["micro_pixel_iou"],
            "micro_pixel_f1": x["edited"]["micro_pixel_f1"],
            "mean_bbox_iou": x["edited"]["mean_bbox_iou"],
            "unedited_n": x["unedited"]["n"],
            "unedited_any_high_n": x["unedited"]["any_high_n"],
            "unedited_any_high_rate": x["unedited"]["any_high_rate"],
            "unedited_mean_high_fraction": x["unedited"]["mean_high_fraction"],
            "unedited_mean_peak": x["unedited"]["mean_peak"],
            "all46_micro_pixel_iou": x["all46_pixel_micro"]["iou"],
            "all46_micro_pixel_f1": x["all46_pixel_micro"]["f1"],
        })
    metrics["complementarity"] = _complementarity(rows, maps_by_sid)
    metrics["cost"] = _cost(rows)
    metrics["cord_observation"] = _cord_observation(rows, b_recs, c_recs, cat_recs)
    metrics["special"] = _special_analysis(rows, maps_by_sid)
    metrics["dataset_composition"] = {
        "FakeFlickr": {"n": 20, "R": 5, "G": 5, "T": 5, "E": 5},
        "COVERAGE": {"n": 10, "R": 5, "T": 5},
        "OpenForensics": {"n": 8, "T": 8},
        "DocTamper": {"n": 8, "T": 8},
        "CORD": {"n": 4, "observation_only": True},
    }
    _write_json(out_dir / "metrics.json", metrics)
    _write_json(out_dir / "complementarity.json", metrics["complementarity"])
    _write_json(out_dir / "cost_metrics.json", metrics["cost"])
    _write_json(out_dir / "cord_observation.json", metrics["cord_observation"])
    _write_json(out_dir / "special_analysis.json", metrics["special"])
    _write_csv(out_dir / "metrics_by_method.csv", per_method_rows)
    _write_csv(out_dir / "metrics_thresholds.csv", per_threshold_rows)
    _write_csv(out_dir / "metrics_by_dataset.csv", per_dataset_rows)
    _write_csv(out_dir / "cord_observation.csv", metrics["cord_observation"])
    # print concise primary summary
    for row in per_method_rows:
        print(json.dumps(row, ensure_ascii=False))
    print("complementarity", json.dumps({
        "both_miss_cat_hit": metrics["complementarity"]["edited_31"]["existing_both_miss_cat_hit_n"],
        "existing_hit_cat_miss": metrics["complementarity"]["edited_31"]["existing_at_least_one_hit_cat_miss_n"],
        "all_three_hit": metrics["complementarity"]["edited_31"]["all_three_hit_n"],
        "all_three_miss": metrics["complementarity"]["edited_31"]["all_three_miss_n"],
        "cat_unique_fp_0.5": metrics["complementarity"]["unedited_15"]["thresholds"]["0.5"]["catnet_unique_any_high_n"],
        "coverage": metrics["complementarity"]["edited_31"]["coverage_overall"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
