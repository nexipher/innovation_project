#!/usr/bin/env python3
"""§14.195 shared read-only offline data/cache/metric helpers.

No runtime code is modified; no expert or MLLM inference is run.
All GT/masks are used only offline for scoring/calibration analysis.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data  # noqa: E402
from state_machine.candidate_policy import (  # noqa: E402
    PIM_STRONG_MEAN_RESPONSE,
    TRUFOR_STRONG_MEAN_RESPONSE,
    TRUFOR_STRONG_RELIABILITY,
    pim_strength_assessment,
    trufor_strength_assessment,
)
from state_machine.spatial_relations import (  # noqa: E402
    SPATIAL_RELATION_THRESHOLDS,
    classify_spatial_relation,
)

OUT = ROOT / "sft_data/expert_evidence_calibration_14195_20261224"
ORIG60_MANIFEST = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/view60/manifests/samples_60_original.json"
HIST200_MANIFEST = ROOT / "sft_data/five_dataset_200_20261208/samples_200.json"
PILOT_TRUTH = ROOT / "sft_data/pilot50_cross_domain_14171_20261222/manifests/truth_50.json"
EVAL30_TRUTH = ROOT / "sft_data/eval30_standardized_14173_20261222/manifests/truth_30.json"
PILOT_RECORDS = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
EVAL30_RECORDS = ROOT / "sft_data/eval30_standardized_14173_20261222"
HIST200_CACHE = ROOT / "sft_data/five_dataset_200_20261208/cache"
BASELINE60_CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache")
EXP14191 = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
ORIG60_RECORDS = ROOT / "sft_data/original_image_context_14185_20261223"

TRUFOR_WEIGHTS_SHA = "ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844"
PIM_WEIGHTS_SHA = "ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882"
TRUFOR_RECIPE = "trufor-v1"
TRUFOR_EXPERIMENT = "trufor_ph3"
PIM_RECIPE = "pim-v1"
HIGH = 0.5

RESPONSE_BANDS = [(0.0, 0.5), (0.5, 0.6), (0.6, 0.75), (0.75, 0.9), (0.9, 1.0000001)]
RELIABILITY_BANDS = [(0.0, 0.3), (0.3, 0.5), (0.5, 0.6), (0.6, 0.8), (0.8, 1.0000001)]
PIM_RESPONSE_BANDS = [(0.0, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 0.95), (0.95, 1.0000001)]
TRUFOR_SCORE_BANDS = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 0.75), (0.75, 0.9), (0.9, 1.0000001)]

CONTENT_CLASS = {
    "GenImage": "natural", "MNW": "natural", "AutoSplice": "natural",
    "Columbia": "natural", "EditBench": "natural",
    "FakeFlickr": "natural", "COVERAGE": "natural", "CORD": "document",
    "OpenForensics": "face", "FFHQ-FM-GAN": "face", "FFHQ-FM-Diffusion": "face",
    "DocTamper": "document", "AIForge-Doc-v2": "document",
}


def jload(path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cache_keys_for_image(img_bgr: np.ndarray) -> Tuple[str, str]:
    b = np.ascontiguousarray(img_bgr).tobytes()
    tk = hashlib.sha256(b + b"|" + TRUFOR_WEIGHTS_SHA.encode("ascii")
                        + f"|{TRUFOR_RECIPE}|{TRUFOR_EXPERIMENT}|{HIGH}".encode("ascii")).hexdigest()[:24]
    pk = hashlib.sha256(b + b"|" + PIM_WEIGHTS_SHA.encode("ascii")
                        + f"|{PIM_RECIPE}|{HIGH}".encode("ascii")).hexdigest()[:24]
    return tk, pk


def _classify_manipulation_type(dataset: str, text: str = "", edited: Optional[bool] = None) -> str:
    t = str(text or "").lower()
    ds = str(dataset or "")
    if not edited and edited is not None:
        return "none"
    if ds == "AutoSplice":
        return "splice_object_insertion"
    if ds == "Columbia":
        return "splice_traditional"
    if ds == "EditBench":
        return "generative_edit"
    if ds == "FakeFlickr":
        return "generative_inpaint_or_fill"
    if ds == "COVERAGE":
        for k in ("旋转", "缩放", "平移", "自由变形", "复合变换"):
            if k in text:
                return "copy_move_geometric_" + k
        return "copy_move_geometric"
    if ds == "OpenForensics":
        return "face_edit_region"
    if ds == "DocTamper":
        return "document_text_tamper"
    if ds == "AIForge-Doc-v2":
        return "document_region_edit"
    if ds in ("FFHQ-FM-GAN", "FFHQ-FM-Diffusion"):
        return "face_attribute_or_region_edit"
    if ds == "CORD":
        return "redaction_observation_only"
    return "local_edit"


def _base_type_for_sample(set_name: str, raw: dict, dataset: str) -> str:
    if set_name in ("orig60", "hist200"):
        wig = str(raw.get("whole_image_generation") or "")
        if wig.lower() in ("real", "real photo", "camera"):
            return "real_photo"
        if wig:
            return "generated_whole_image"
        # fall back to label/class
        if str(raw.get("label")) == "Real":
            return "real_photo"
        return "generated_whole_image"
    # cross80: explicit metadata is limited; only map where source/notes support it
    if dataset == "FakeFlickr":
        g = str(raw.get("group") or "")
        if g == "R":
            return "real_photo"
        if g == "G":
            return "generated_whole_image"
        if g == "T":
            return "real_photo_edited"
        if g == "E":
            return "generated_whole_image_edited"
        return "unknown"
    if dataset == "COVERAGE":
        return "real_photo" if str(raw.get("group")) == "R" else "real_photo_edited"
    if dataset == "OpenForensics":
        return "unknown"  # face image origin not explicit in this manifest
    if dataset in ("FFHQ-FM-GAN", "FFHQ-FM-Diffusion"):
        return "unknown"  # Real label is pristine reference; do not assume capture origin
    if dataset in ("DocTamper", "AIForge-Doc-v2", "CORD"):
        return "unknown"  # document scan origin not asserted
    return "unknown"


def _eval_set_name(set_name: str) -> str:
    if set_name in ("orig60", "hist200"):
        return set_name
    return "cross80"


def build_manifest(verbose: bool = False) -> List[dict]:
    """Build deduplicated unified manifest from frozen 60/200/80 manifests."""
    rows: List[dict] = []
    pilot_ids = {t["sample_id"] for t in jload(PILOT_TRUTH)}

    # orig60
    for raw in jload(ORIG60_MANIFEST)["samples"]:
        rows.append(_manifest_row("orig60", raw, raw.get("path"), raw.get("mask_path"),
                                  dataset=raw.get("dataset"), truth_overall=raw.get("label"),
                                  truth_local=raw.get("local_manipulation"),
                                  source_id=raw.get("source_id"), pair_id=raw.get("pair_id"),
                                  variant=raw.get("variant") or raw.get("class"),
                                  raw_extra={"note": raw.get("note"), "whole_image_generation": raw.get("whole_image_generation")},
                                  subset="orig60", score_primary=True))
    # hist200
    for raw in jload(HIST200_MANIFEST)["samples"]:
        rows.append(_manifest_row("hist200", raw, raw.get("path"), raw.get("mask_path"),
                                  dataset=raw.get("dataset"), truth_overall=raw.get("label"),
                                  truth_local=raw.get("local_manipulation"),
                                  source_id=raw.get("source_id"), pair_id=raw.get("pair_id"),
                                  variant=raw.get("variant") or raw.get("class"),
                                  raw_extra={"note": raw.get("note"), "whole_image_generation": raw.get("whole_image_generation")},
                                  subset="hist200", score_primary=True))
    # cross80 pilot50
    for raw in jload(PILOT_TRUTH):
        sid = raw["sample_id"]
        path = ROOT / "dataset/pilot50/images" / f"{sid}.jpg"
        mask_path = (ROOT / "dataset/pilot50" / raw["mask"]) if raw.get("mask") else None
        rows.append(_manifest_row("cross80", raw, str(path.relative_to(ROOT)) if path.exists() else str(path),
                                  str(mask_path.relative_to(ROOT)) if mask_path and mask_path.exists() else None,
                                  dataset=raw.get("dataset"), truth_overall=raw.get("label"),
                                  truth_local=raw.get("local"),
                                  source_id=raw.get("source_id"), pair_id=None,
                                  variant=raw.get("mask_kind") or raw.get("group"),
                                  raw_extra={"note": raw.get("notes"), "group": raw.get("group"),
                                             "mask_kind": raw.get("mask_kind"), "mask_ratio": raw.get("mask_ratio"),
                                             "resized": False, "standardized_input": False},
                                  subset="pilot50", score_primary=bool(raw.get("score_primary", False))))
    # cross80 eval30 standardized
    std_truth_meta = {}
    for raw in jload(EVAL30_TRUTH):
        sid = raw["sample_id"]
        path = ROOT / "dataset/eval30_standardized/images" / f"{sid}.jpg"
        mask_path = (ROOT / "dataset/eval30_standardized" / raw["mask"]) if raw.get("mask") else None
        rows.append(_manifest_row("cross80", raw, str(path.relative_to(ROOT)) if path.exists() else str(path),
                                  str(mask_path.relative_to(ROOT)) if mask_path and mask_path.exists() else None,
                                  dataset=raw.get("dataset"), truth_overall=raw.get("label"),
                                  truth_local=raw.get("local"),
                                  source_id=raw.get("source_id"), pair_id=None,
                                  variant=raw.get("mask_kind") or raw.get("group"),
                                  raw_extra={"note": raw.get("notes"), "group": raw.get("group"),
                                             "mask_kind": raw.get("mask_kind"), "mask_ratio": raw.get("mask_ratio"),
                                             "resized": bool(raw.get("resized", False)),
                                             "standardized_input": bool(raw.get("standardized_input", True))},
                                  subset="eval30_standardized", score_primary=bool(raw.get("score_primary", True))))
    # add caches + hashes + dimensions; no GPU/model calls
    for r in rows:
        p = ROOT / r["path"]
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None:
            r["image_readable"] = False
            r["width"] = r["height"] = None
            r["input_sha256_file"] = sha256_file(p) if p.exists() else None
            r["input_sha256_bgr"] = None
            r["trufor_cache_key"] = r["pim_cache_key"] = None
            r["trufor_cache_exists"] = r["pim_cache_exists"] = False
            continue
        h, w = img.shape[:2]
        r["image_readable"] = True
        r["width"], r["height"] = int(w), int(h)
        r["input_sha256_file"] = sha256_file(p)
        r["input_sha256_bgr"] = hashlib.sha256(np.ascontiguousarray(img).tobytes()).hexdigest()
        tk, pk = cache_keys_for_image(img)
        r["trufor_cache_key"], r["pim_cache_key"] = tk, pk
        if r["set_name"] == "orig60":
            cache = BASELINE60_CACHE
        elif r["set_name"] == "hist200":
            cache = HIST200_CACHE
        else:
            cache = PILOT_RECORDS / "cache" if r["subset"] == "pilot50" else EVAL30_RECORDS / "cache"
        trp = cache / "trufor_raw" / tk / "result.npz"
        pip = cache / "pim_raw" / pk / "map.npz"
        r["trufor_cache_path"] = str(trp)
        r["pim_cache_path"] = str(pip)
        r["trufor_cache_exists"] = trp.exists()
        r["pim_cache_exists"] = pip.exists()
        r["trufor_meta_exists"] = (cache / "trufor_raw" / tk / "meta.json").exists()
        if r["trufor_meta_exists"]:
            meta = jload(cache / "trufor_raw" / tk / "meta.json")
            r["trufor_meta_image_sha256"] = meta.get("image_sha256")
            r["trufor_meta_image_sha_match"] = (meta.get("image_sha256") == r["input_sha256_bgr"])
            r["trufor_meta_weights_sha"] = (meta.get("weights") or {}).get("sha256")
            r["trufor_recipe_version"] = meta.get("recipe_version")
        # mask validity
        if r["mask_path"]:
            mp = ROOT / r["mask_path"]
            r["mask_exists"] = mp.exists()
            if mp.exists():
                try:
                    with Image.open(ROOT / r["path"]) as im:
                        iw, ih = im.size
                    with Image.open(mp) as im:
                        ms = im.size
                        mimg = im.convert("L")
                        if mimg.size != (iw, ih):
                            mimg = mimg.resize((iw, ih), Image.NEAREST)
                        arr = np.asarray(mimg) > 0
                    r["mask_width"], r["mask_height"] = ms
                    r["mask_valid"] = bool(arr.any())
                    r["mask_fraction_measured"] = round(float(arr.mean()), 6)
                    r["mask_size_matches_image"] = tuple(ms) == (iw, ih)
                except Exception as exc:  # noqa: BLE001
                    r["mask_valid"] = False
                    r["mask_error"] = str(exc)
            else:
                r["mask_valid"] = False
        else:
            r["mask_exists"] = False
            r["mask_valid"] = False
        r["eligible_labeled"] = bool(r["truth_overall"] and r["truth_local"] in ("Tampered", "Not tampered"))
        r["edited"] = r["truth_local"] == "Tampered"
        r["content_class"] = CONTENT_CLASS.get(r["dataset"], "unknown")
        r["base_type"] = _base_type_for_sample(r["set_name"], r["raw"], r["dataset"])
        r["manipulation_type"] = _classify_manipulation_type(
            r["dataset"], r.get("note", "") + " " + str(r.get("variant", "")), edited=r["edited"]
        ) if r["edited"] else "none"
        r["source_group"] = f"{r['dataset']}::{r.get('source_id') or r.get('pair_id') or r['sample_id']}"
        r["in_cross80_primary"] = (r["set_name"] != "cross80") or bool(r.get("score_primary_flag"))
        # source file sizes
        r["input_file_bytes"] = p.stat().st_size if p.exists() else None
        r["input_extension"] = p.suffix.lower()
    if verbose:
        print("manifest rows", len(rows))
    return rows


def _manifest_row(set_name, raw, path, mask_path, *, dataset, truth_overall, truth_local,
                  source_id, pair_id, variant, raw_extra, subset, score_primary):
    return {
        "sample_id": str(raw["sample_id"]), "set_name": set_name, "eval_set": _eval_set_name(set_name),
        "subset": subset, "dataset": dataset, "source_id": source_id, "pair_id": pair_id,
        "source_group": "", "variant": variant, "path": str(path) if path else None,
        "mask_path": str(mask_path) if mask_path else None,
        "truth_overall": truth_overall, "truth_local": truth_local,
        "note": raw_extra.get("note"), "group": raw_extra.get("group"),
        "mask_kind": raw_extra.get("mask_kind"),
        "whole_image_generation": raw_extra.get("whole_image_generation"),
        "resized": raw_extra.get("resized"), "standardized_input": raw_extra.get("standardized_input"),
        "score_primary_flag": bool(score_primary),
        "raw": {**raw_extra, "original_manifest": raw},
    }


def sample_manifest_public(rows: List[dict]) -> List[dict]:
    """Manifest rows without huge nested raw dict (for CSV/JSON output)."""
    out = []
    for r in rows:
        c = {k: v for k, v in r.items() if k != "raw"}
        out.append(c)
    return out


def mask_for_sample(sample: dict):
    """Return mask_data(sample) with root-relative paths; None if missing/empty."""
    s = {"path": sample.get("path"), "mask_path": sample.get("mask_path")}
    if not s["mask_path"]:
        return None
    return mask_data(s)


def load_maps(sample: dict):
    """Load already-computed TruFor/PIM maps aligned to the actual input image size."""
    img = cv2.imread(str(ROOT / sample["path"]), cv2.IMREAD_COLOR)
    if img is None:
        return None
    h, w = img.shape[:2]
    out = {"height": h, "width": w, "img_bgr": img}
    trp = Path(sample["trufor_cache_path"])
    if trp.exists():
        z = np.load(trp, allow_pickle=True)
        m = np.asarray(z["map"], dtype=np.float64)
        c = np.asarray(z["conf"], dtype=np.float64) if "conf" in z.files else None
        if m.shape[:2] != (h, w):
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
        if c is not None and c.shape[:2] != (h, w):
            c = cv2.resize(c, (w, h), interpolation=cv2.INTER_LINEAR)
        score = float(np.asarray(z["score"]).reshape(-1)[0]) if "score" in z.files else None
        out["trufor"] = {"map": m, "conf": c, "score": score, "raw_shape": tuple(np.asarray(z["map"]).shape)}
    else:
        out["trufor"] = None
    pip = Path(sample["pim_cache_path"])
    if pip.exists():
        z = np.load(pip, allow_pickle=True)
        if "map_uint8" in z.files:
            pm = z["map_uint8"].astype(np.float64) / 255.0
        else:
            pm = np.asarray(z["map"], dtype=np.float64)
        if pm.shape[:2] != (h, w):
            pm = cv2.resize(pm, (w, h), interpolation=cv2.INTER_LINEAR)
        out["pim"] = {"map": pm}
    else:
        out["pim"] = None
    return out


def _band_label(value, bands, labels=None):
    if value is None or not isinstance(value, (int, float)) or math.isnan(float(value)):
        return None
    v = float(value)
    for i, (lo, hi) in enumerate(bands):
        if lo <= v < hi:
            return labels[i] if labels else f"[{lo:g},{hi:g})"
    return labels[-1] if labels else f"[{bands[-1][0]:g},{bands[-1][1]:g})"


def band_labels(bands):
    return [f"[{lo:g},{hi:g})" for lo, hi in bands]


def component_metrics(map_arr: np.ndarray, conf_arr: Optional[np.ndarray], sample: dict,
                      expert: str, md=None) -> dict:
    """Extract all 8-connected components >=0.5 and compute candidate-level metrics."""
    h, w = map_arr.shape[:2]
    high = (map_arr >= HIGH).astype(np.uint8)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(high, connectivity=8)
    total_pix = float(h * w)
    total_high = int(high.sum())
    gt_mask = md[2] if md else None
    gt_sum = int(gt_mask.sum()) if gt_mask is not None else 0
    outside_mean = None
    comps = []
    for idx in range(1, num):
        mask = labels == idx
        area = int(stats[idx, cv2.CC_STAT_AREA])
        if not area:
            continue
        x = int(stats[idx, cv2.CC_STAT_LEFT]); y = int(stats[idx, cv2.CC_STAT_TOP])
        bw = int(stats[idx, cv2.CC_STAT_WIDTH]); bh = int(stats[idx, cv2.CC_STAT_HEIGHT])
        vals = map_arr[mask]
        mean = float(vals.mean()); peak = float(vals.max())
        area_frac = area / total_pix
        rank_score = mean * math.sqrt(area_frac)
        comp = {
            "mask": mask, "bbox_pixels": [y, x, y + bh, x + bw],
            "bbox_normalized_1000": norm_bbox([y, x, y + bh, x + bw], h, w),
            "area_pixels": area, "area_fraction": area_frac,
            "bbox_area_fraction": (bw * bh) / total_pix,
            "bbox_width": bw, "bbox_height": bh,
            "aspect_ratio": round(bw / max(1, bh), 4),
            "compactness_area_over_bbox": round(area / max(1, bw * bh), 4),
            "mean_response": mean, "peak_response": peak,
            "rank_score": rank_score,
            "high_response_pixels": area,
            "high_pixel_share_of_image": area / total_pix,
            "share_of_total_high_pixels": area / max(1, total_high),
            "high_bbox_fill": area / max(1, bw * bh),
        }
        # GT relation
        hit = False; mask_iou = bbox_iou = gt_cov = purity = bbox_cov = bbox_prec = None
        inter = None
        if gt_mask is not None:
            inter = int((mask & gt_mask).sum())
            union = int((mask | gt_mask).sum())
            mask_iou = inter / union if union else 0.0
            bbox_iou = _bbox_iou_pixels([y, x, y + bh, x + bw], md[3])
            gt_cov = inter / max(1, gt_sum)
            purity = inter / max(1, area)
            bbox_overlap_area = int((gt_mask[y:y+bh, x:x+bw]).sum())
            bbox_cov = bbox_overlap_area / max(1, gt_sum)
            bbox_prec = bbox_overlap_area / max(1, bw * bh)
            hit = bool(bbox_iou >= 0.1)
        comp.update({
            "gt_inter_pixels": inter,
            "mask_iou_gt": round(float(mask_iou), 6) if mask_iou is not None else None,
            "bbox_iou_gt": round(float(bbox_iou), 6) if bbox_iou is not None else None,
            "gt_coverage_mask": round(float(gt_cov), 6) if gt_cov is not None else None,
            "candidate_purity_on_gt": round(float(purity), 6) if purity is not None else None,
            "gt_coverage_bbox": round(float(bbox_cov), 6) if bbox_cov is not None else None,
            "bbox_purity_on_gt": round(float(bbox_prec), 6) if bbox_prec is not None else None,
            "hit_bbox_ge_0.1": bool(hit),
            "hit_mask_ge_0.5": bool(mask_iou is not None and mask_iou >= 0.5),
            "intersects_gt": bool(inter and inter > 0),
        })
        if conf_arr is not None:
            cv_vals = conf_arr[mask]
            comp.update({
                "reliability_mean": float(cv_vals.mean()),
                "reliability_peak": float(cv_vals.max()),
                "reliability_min": float(cv_vals.min()),
                "reliability_std": float(cv_vals.std()),
                "reliability_q25": float(np.quantile(cv_vals, 0.25)),
                "reliability_q50": float(np.quantile(cv_vals, 0.50)),
                "reliability_q75": float(np.quantile(cv_vals, 0.75)),
                "high_pixel_reliability_ge_0.6_frac": float((cv_vals >= 0.6).mean()),
            })
        else:
            comp.update({k: None for k in [
                "reliability_mean", "reliability_peak", "reliability_min", "reliability_std",
                "reliability_q25", "reliability_q50", "reliability_q75",
                "high_pixel_reliability_ge_0.6_frac"]})
        # inside/outside response difference
        if total_pix > area:
            comp["inside_minus_outside_mean_response"] = mean - float(map_arr[~mask].mean())
        else:
            comp["inside_minus_outside_mean_response"] = 0.0
        # strong assessment via existing runtime policy (per source own value)
        if expert == "trufor":
            st = trufor_strength_assessment(mean, comp.get("reliability_mean"))
        else:
            st = pim_strength_assessment(mean)
        comp["strong_candidate"] = bool(st["strong_candidate"])
        comp["strength_basis"] = st["strength_basis"]
        comps.append(comp)
    comps.sort(key=lambda c: (-c["rank_score"], -c["area_fraction"]))
    for i, c in enumerate(comps, 1):
        c["component_id"] = f"{expert[0]}{i}"
        c["rank_in_expert"] = i
        c["top1_expert"] = i == 1
        c["top3_expert"] = i <= 3
        c["single_expert_candidate_id"] = f"c{i}" if i <= 3 else None
    # per-image derived top1 - top2 gap
    top_gap_mean = None
    top_gap_response = None
    if comps:
        top_gap_mean = comps[0]["mean_response"] - (comps[1]["mean_response"] if len(comps) > 1 else 0.0)
        top_gap_response = comps[0]["mean_response"] - (comps[1]["mean_response"] if len(comps) > 1 else 0.0)
    for c in comps:
        c["n_components"] = len(comps)
        c["top1_minus_top2_mean_response"] = top_gap_mean
        c["top1_minus_top2_peak_response"] = top_gap_response
        c["max_component_area_share_of_high"] = (max(x["area_pixels"] for x in comps) / max(1, total_high)) if comps else None
        c["response_dispersion"] = (1.0 - c["max_component_area_share_of_high"]) if comps else None
    return {"components": comps, "n_components": len(comps), "total_high_pixels": total_high,
            "total_high_fraction": total_high / total_pix}


def norm_bbox(bbox, h, w):
    y0, x0, y1, x1 = bbox
    return [int(round(y0 / max(1, h) * 1000)), int(round(x0 / max(1, w) * 1000)),
            int(round(y1 / max(1, h) * 1000)), int(round(x1 / max(1, w) * 1000))]


def _bbox_iou_pixels(a, b):
    ay0, ax0, ay1, ax1 = a; by0, bx0, by1, bx1 = b
    inter = max(0, min(ay1, by1) - max(ay0, by0)) * max(0, min(ax1, bx1) - max(ax0, bx0))
    union = (ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter
    return inter / union if union > 0 else 0.0


def bbox_iou_norm(a, b):
    if not (isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == 4 and len(b) == 4):
        return 0.0
    ay0, ax0, ay1, ax1 = [float(x) for x in a]; by0, bx0, by1, bx1 = [float(x) for x in b]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(0.0, min(ax1, bx1) - max(ax0, bx0))
    union = (ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter
    return inter / union if union > 0 else 0.0


def map_pixel_metrics(map_arr: np.ndarray, sample: dict, md, conf_arr=None) -> dict:
    h, w = map_arr.shape[:2]
    high = map_arr >= HIGH
    total = h * w
    out = {
        "map_mean": float(map_arr.mean()), "map_peak": float(map_arr.max()),
        "high_response_pixels": int(high.sum()),
        "high_response_fraction": float(high.mean()),
    }
    if md is not None:
        gt = md[2]
        inter = int((high & gt).sum()); pred = int(high.sum()); gts = int(gt.sum())
        out.update({
            "gt_fraction": gts / total,
            "pixel_tp": inter, "pred_high_pixels": pred, "gt_pixels": gts,
            "pixel_precision": inter / pred if pred else 0.0,
            "pixel_recall": inter / gts if gts else 0.0,
            "pixel_iou": inter / (pred + gts - inter) if (pred + gts - inter) else 0.0,
            "pixel_f1": (2 * inter / (pred + gts)) if (pred + gts) else 0.0,
            "gt_coverage": inter / gts if gts else 0.0,
            "prediction_purity": inter / pred if pred else 0.0,
            "gt_mean_response": float(map_arr[gt].mean()) if gts else None,
            "outside_gt_mean_response": float(map_arr[~gt].mean()) if (total - gts) else None,
            "gt_peak_response": float(map_arr[gt].max()) if gts else None,
            "gt_high_response_fraction": float(high[gt].mean()) if gts else None,
            "outside_gt_high_response_fraction": float(high[~gt].mean()) if (total - gts) else None,
            "gt_minus_outside_mean_response": (float(map_arr[gt].mean() - map_arr[~gt].mean()) if gts and total > gts else None),
        })
    if high.any():
        ys, xs = np.where(high)
        pred_bbox = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
        out["high_bbox_pixels"] = pred_bbox
        if md is not None:
            out["high_bbox_iou_gt"] = float(_bbox_iou_pixels(pred_bbox, md[3]))
            out["high_bbox_hit_ge_0.1"] = bool(out["high_bbox_iou_gt"] >= 0.1)
            # mask of high response bounding box vs GT
            pm = np.zeros((h, w), bool)
            pm[pred_bbox[0]:pred_bbox[2], pred_bbox[1]:pred_bbox[3]] = True
            inter = int((pm & md[2]).sum()); union = int((pm | md[2]).sum())
            out["high_bbox_mask_iou_gt"] = inter / union if union else 0.0
        else:
            out["high_bbox_iou_gt"] = None; out["high_bbox_hit_ge_0.1"] = False
    else:
        out["high_bbox_pixels"] = None; out["high_bbox_iou_gt"] = None
        out["high_bbox_hit_ge_0.1"] = False; out["high_bbox_mask_iou_gt"] = 0.0
    if conf_arr is not None:
        out.update({
            "reliability_map_mean": float(conf_arr.mean()),
            "reliability_map_peak": float(conf_arr.max()),
            "low_reliability_fraction_lt_0.5": float((conf_arr < 0.5).mean()),
            "high_response_reliability_mean": float(conf_arr[high].mean()) if high.any() else None,
            "high_response_reliability_peak": float(conf_arr[high].max()) if high.any() else None,
            "high_response_low_reliability_fraction_lt_0.5": float((conf_arr[high] < 0.5).mean()) if high.any() else None,
            "high_response_reliability_ge_0.6_fraction": float((conf_arr[high] >= 0.6).mean()) if high.any() else None,
            "reliability_mean_gt": float(conf_arr[md[2]].mean()) if md is not None and md[2].any() else None,
            "reliability_mean_outside_gt": float(conf_arr[~md[2]].mean()) if md is not None and (~md[2]).any() else None,
            "reliability_mean_high_gt": float(conf_arr[high & md[2]].mean()) if md is not None and (high & md[2]).any() else None,
            "reliability_mean_high_outside_gt": float(conf_arr[high & ~md[2]].mean()) if md is not None and (high & ~md[2]).any() else None,
        })
    return out


def merge_candidates(trufor_comps, pim_comps, conf_arr, h, w):
    """Reproduce runtime merge rule IoU>=0.20 greedy, sort by rank_score, top3 IDs."""
    pairs = []
    for i, a in enumerate(trufor_comps):
        for j, b in enumerate(pim_comps):
            inter = int((a["mask"] & b["mask"]).sum())
            union = int((a["mask"] | b["mask"]).sum())
            iou = inter / union if union else 0.0
            if iou >= 0.20:
                pairs.append((iou, i, j))
    pairs.sort(key=lambda x: (-x[0], -x[1], -x[2]))
    used_t, used_p = set(), set()
    merged = []
    total = h * w
    for iou, i, j in pairs:
        if i in used_t or j in used_p:
            continue
        used_t.add(i); used_p.add(j)
        a = trufor_comps[i]; b = pim_comps[j]
        mask = a["mask"] | b["mask"]
        area = int(mask.sum())
        vals = np.where(mask)
        y0 = int(vals[0].min()); x0 = int(vals[1].min()); y1 = int(vals[0].max()) + 1; x1 = int(vals[1].max()) + 1
        mean = max(a["mean_response"], b["mean_response"])
        rank = max(a["rank_score"], b["rank_score"])
        rel = float(conf_arr[mask].mean()) if conf_arr is not None else None
        merged.append({
            "mask": mask, "bbox_pixels": [y0, x0, y1, x1],
            "bbox_normalized_1000": norm_bbox([y0, x0, y1, x1], h, w),
            "area_fraction": area / total, "mean_response": mean,
            "peak_response": max(a["peak_response"], b["peak_response"]),
            "rank_score": rank, "reliability": rel,
            "sources": ["pim", "trufor"], "merged_from": ["trufor", "pim"],
            "merge_iou": iou,
            "per_source": {"trufor": a, "pim": b},
            "strong_any": bool(a["strong_candidate"] or b["strong_candidate"]),
            "strong_trufor": bool(a["strong_candidate"]),
            "strong_pim": bool(b["strong_candidate"]),
            "raw_ids": [a["component_id"], b["component_id"]],
            "merged_by_rule": True,
        })
    for i, a in enumerate(trufor_comps):
        if i not in used_t:
            merged.append({
                "mask": a["mask"], "bbox_pixels": a["bbox_pixels"],
                "bbox_normalized_1000": a["bbox_normalized_1000"],
                "area_fraction": a["area_fraction"], "mean_response": a["mean_response"],
                "peak_response": a["peak_response"], "rank_score": a["rank_score"],
                "reliability": a["reliability_mean"], "sources": ["trufor"],
                "per_source": {"trufor": a}, "strong_any": a["strong_candidate"],
                "strong_trufor": bool(a["strong_candidate"]), "strong_pim": False,
                "raw_ids": [a["component_id"]], "merged_by_rule": False,
            })
    for j, b in enumerate(pim_comps):
        if j not in used_p:
            merged.append({
                "mask": b["mask"], "bbox_pixels": b["bbox_pixels"],
                "bbox_normalized_1000": b["bbox_normalized_1000"],
                "area_fraction": b["area_fraction"], "mean_response": b["mean_response"],
                "peak_response": b["peak_response"], "rank_score": b["rank_score"],
                "reliability": None, "sources": ["pim"],
                "per_source": {"pim": b}, "strong_any": b["strong_candidate"],
                "strong_trufor": False, "strong_pim": bool(b["strong_candidate"]),
                "raw_ids": [b["component_id"]], "merged_by_rule": False,
            })
    merged.sort(key=lambda c: (-c["rank_score"], -c["area_fraction"]))
    for i, c in enumerate(merged, 1):
        c["candidate_id"] = f"c{i}"
        c["rank_both"] = i
        c["top3_both"] = i <= 3
    return merged


def spatial_pairs(trufor_comps, pim_comps, md=None):
    """All raw TruFor x PIM mask pair relations using runtime classifier."""
    rows = []
    gt = md[2] if md else None
    for a in trufor_comps:
        for b in pim_comps:
            am, bm = a["mask"], b["mask"]
            inter = int((am & bm).sum()); union = int((am | bm).sum())
            iou = inter / union if union else 0.0
            cov_t = inter / max(1, int(am.sum())); cov_p = inter / max(1, int(bm.sum()))
            cls = classify_spatial_relation(iou, cov_t, cov_p, intersection_pixels=inter)
            bbox_iou = bbox_iou_norm(a["bbox_normalized_1000"], b["bbox_normalized_1000"])
            bbox_inter = not (a["bbox_pixels"][2] <= b["bbox_pixels"][0] or b["bbox_pixels"][2] <= a["bbox_pixels"][0] or
                              a["bbox_pixels"][3] <= b["bbox_pixels"][1] or b["bbox_pixels"][3] <= a["bbox_pixels"][1])
            same_region = cls["spatial_relation"] in ("overlap", "containment", "partial_overlap")
            rows.append({
                "trufor_component_id": a["component_id"], "pim_component_id": b["component_id"],
                "trufor_candidate_id": a["single_expert_candidate_id"],
                "pim_candidate_id": b["single_expert_candidate_id"],
                "spatial_relation": cls["spatial_relation"], "relation_type": cls["relation_type"],
                "containment": cls["containment"],
                "mask_iou": round(float(iou), 6), "intersection_pixels": inter,
                "trufor_covered_by_pim": round(float(cov_t), 6),
                "pim_covered_by_trufor": round(float(cov_p), 6),
                "same_region_actual_mask": bool(same_region),
                "bbox_overlap": bool(bbox_inter), "bbox_iou": round(float(bbox_iou), 6),
                "bbox_overlap_but_mask_disjoint": bool(bbox_inter and inter == 0),
                "merged_by_rule": bool(iou >= 0.20),
                "trufor_strong": bool(a["strong_candidate"]), "pim_strong": bool(b["strong_candidate"]),
                "trufor_mean_response": a["mean_response"], "trufor_reliability": a.get("reliability_mean"),
                "pim_mean_response": b["mean_response"],
                "trufor_hit_gt": bool(a["hit_bbox_ge_0.1"]), "pim_hit_gt": bool(b["hit_bbox_ge_0.1"]),
                "both_hit_gt": bool(a["hit_bbox_ge_0.1"] and b["hit_bbox_ge_0.1"]),
                "any_hit_gt": bool(a["hit_bbox_ge_0.1"] or b["hit_bbox_ge_0.1"]),
                "trufor_mask_iou_gt": a.get("mask_iou_gt"), "pim_mask_iou_gt": b.get("mask_iou_gt"),
            })
    return rows


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> dict:
    if n <= 0:
        return {"k": int(k), "n": int(n), "rate": None, "lo": None, "hi": None}
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(max(0.0, p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return {"k": int(k), "n": int(n), "rate": round(p, 6),
            "lo": round(max(0.0, center - half), 6), "hi": round(min(1.0, center + half), 6)}


def binary_metrics(y_true, y_pred, *, labels=(1, 0)) -> dict:
    """y_true/y_pred binary 1=positive(Tampered), 0=negative(Not tampered)."""
    tp = fp = fn = tn = 0
    for t, p in zip(y_true, y_pred):
        if t == 1 and p == 1: tp += 1
        elif t == 0 and p == 1: fp += 1
        elif t == 1 and p == 0: fn += 1
        else: tn += 1
    n = tp + fp + fn + tn
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    acc = (tp + tn) / n if n else 0.0
    ba = 0.5 * (rec + spec)
    return {"n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(prec, 6), "recall": round(rec, 6),
            "f1": round(f1, 6), "fpr": round(1 - spec, 6), "specificity": round(spec, 6),
            "accuracy": round(acc, 6), "balanced_accuracy": round(ba, 6)}


def safe_auc(y_true, scores):
    import numpy as np
    from sklearn.metrics import roc_auc_score, average_precision_score
    pairs = [(int(t), float(s)) for t, s in zip(y_true, scores) if s is not None and not math.isnan(float(s))]
    if not pairs:
        return {"n": 0, "auroc": None, "auprc": None}
    yt = [p[0] for p in pairs]; sc = [p[1] for p in pairs]
    if len(set(yt)) < 2:
        return {"n": len(pairs), "auroc": None, "auprc": None}
    return {"n": len(pairs), "auroc": round(float(roc_auc_score(yt, sc)), 6),
            "auprc": round(float(average_precision_score(yt, sc)), 6)}
