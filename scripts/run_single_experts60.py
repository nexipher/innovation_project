#!/usr/bin/env python3
"""Run PROBE, TruFor and PIM independently on the locked 60 images.

The experts only produce measurements; no Qwen and no Agent.  TruFor/PIM
reuse the same raw cache as the §14.100 deep run, so cached images are
evaluated from the original arrays.  Masks are used offline only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

HIGH = 0.5


def bbox_iou(left, right) -> float:
    ly1, lx1, ly2, lx2 = (float(v) for v in left)
    ry1, rx1, ry2, rx2 = (float(v) for v in right)
    inter = (max(0.0, min(ly2, ry2) - max(ly1, ry1))
             * max(0.0, min(lx2, rx2) - max(lx1, rx1)))
    union = ((ly2 - ly1) * (lx2 - lx1)
             + (ry2 - ry1) * (rx2 - rx1) - inter)
    return inter / union if union > 0 else 0.0


def mask_data(sample: dict):
    mask_path = sample.get("mask_path")
    image_path = sample.get("path")
    if not mask_path or not image_path:
        return None
    image_path = ROOT / image_path
    mask_path = ROOT / mask_path
    if not image_path.exists() or not mask_path.exists():
        return None
    with Image.open(image_path) as image:
        width, height = image.size
    with Image.open(mask_path) as image:
        mask_image = image.convert("L")
    if mask_image.size != (width, height):
        mask_image = mask_image.resize((width, height), Image.NEAREST)
    mask = np.asarray(mask_image) > 0
    if not mask.any():
        return None
    ys, xs = np.where(mask)
    truth_bbox = [int(ys.min()), int(xs.min()),
                  int(ys.max()) + 1, int(xs.max()) + 1]
    return width, height, mask, truth_bbox


def map_metrics(map_array, image_h: int, image_w: int, mask):
    """High-response bbox and mask overlap for one heatmap."""
    if map_array is None:
        return {"has_high": False, "high_fraction": None,
                "pred_bbox_1000": None, "iou_bbox": None,
                "iou_mask": None, "high_fraction_in_mask": None}
    map_array = np.asarray(map_array, dtype=np.float64)
    if map_array.shape[:2] != (image_h, image_w):
        map_array = cv2.resize(map_array, (image_w, image_h),
                               interpolation=cv2.INTER_LINEAR)
    high = map_array >= HIGH
    high_fraction = float(high.mean())
    out = {"has_high": bool(high.any()), "high_fraction": high_fraction,
           "pred_bbox_1000": None, "iou_bbox": None, "iou_mask": None,
           "high_fraction_in_mask": None}
    if not high.any():
        return out
    ys, xs = np.where(high)
    pred = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
    out["pred_bbox_1000"] = [
        int(round(pred[0] / max(1, image_h) * 1000)),
        int(round(pred[1] / max(1, image_w) * 1000)),
        int(round(pred[2] / max(1, image_h) * 1000)),
        int(round(pred[3] / max(1, image_w) * 1000)),
    ]
    if mask is not None:
        width, height, mask_pixels, truth_bbox = mask
        out["iou_bbox"] = bbox_iou(pred, truth_bbox)
        pred_mask = np.zeros((height, width), bool)
        pred_mask[pred[0]:pred[2], pred[1]:pred[3]] = True
        inter = int((pred_mask & mask_pixels).sum())
        union = int((pred_mask | mask_pixels).sum())
        out["iou_mask"] = inter / union if union else 0.0
        out["high_fraction_in_mask"] = (
            float((high & mask_pixels).sum() / max(1, high.sum())))
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME",
                          "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    cache = args.cache_dir.resolve()
    os.environ["TRUFOR_RESULTS"] = str(cache / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache / "pim_raw")

    from main import build_probe_expert
    from experts.trufor import TruForExpert
    from experts.pim import PIMExpert

    probe = build_probe_expert("qwen")
    if probe is None:
        raise SystemExit("PROBE unavailable")
    trufor = TruForExpert()
    pim = PIMExpert()
    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    samples = payload["samples"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    records = []
    failures = []
    for index, sample in enumerate(samples, 1):
        image = cv2.imread(str(ROOT / sample["path"]))
        if image is None:
            failures.append({"sample_id": sample["sample_id"],
                             "expert": "input", "error": "image unreadable"})
            continue
        height, width = image.shape[:2]
        mask = mask_data(sample)
        rec = {"sample_id": sample["sample_id"], "dataset": sample["dataset"],
               "path": sample["path"], "label": sample["label"],
               "class": sample.get("class"),
               "local_manipulation": sample.get("local_manipulation"),
               "mask_path": sample.get("mask_path"),
               "image_size": [height, width]}
        try:
            started = time.perf_counter()
            p = probe.analyze(image)
            rec["probe"] = {
                "score": float(p.raw_metric),
                "threshold": p.metadata.get("threshold", HIGH),
                "support": p.support,
                "elapsed_s": round(time.perf_counter() - started, 3),
            }
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample["sample_id"],
                             "expert": "probe", "error": repr(exc)})
        try:
            started = time.perf_counter()
            t = trufor.analyze(image)
            tsummary = trufor.region_summary(image_shape=(height, width))
            tmap = trufor._last.get("map") if trufor._last else None
            rec["trufor"] = {
                "score": float(t.raw_metric),
                "threshold": t.metadata.get("threshold", HIGH),
                "support": t.support,
                "stats": t.metadata.get("stats") or {},
                "region_summary": tsummary,
                "map_metrics": map_metrics(tmap, height, width, mask),
                "elapsed_s": round(time.perf_counter() - started, 3),
            }
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample["sample_id"],
                             "expert": "trufor", "error": repr(exc)})
        try:
            started = time.perf_counter()
            m = pim.analyze(image)
            msummary = pim.region_summary(image_shape=(height, width))
            mmap = pim._last_map
            rec["pim"] = {
                "threshold": m.metadata.get("threshold", HIGH),
                "stats": m.metadata.get("stats") or {},
                "region_summary": msummary,
                "map_metrics": map_metrics(mmap, height, width, mask),
                "elapsed_s": round(time.perf_counter() - started, 3),
            }
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample["sample_id"],
                             "expert": "pim", "error": repr(exc)})
        records.append(rec)
        print(f"[{index}/{len(samples)}] {sample['sample_id']} "
              f"probe={rec.get('probe', {}).get('score')} "
              f"trufor={rec.get('trufor', {}).get('score')} "
              f"pim_high={rec.get('pim', {}).get('map_metrics', {}).get('high_fraction')}",
              flush=True)
    (out / "expert_records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "base_compare60_experts/1",
        "n": len(records), "failed": len(failures),
        "probe_threshold": HIGH, "trufor_threshold": HIGH,
        "pim_map_threshold": HIGH,
        "pim_rule": "map p>=0.5; mask hit by candidate-bbox IoU>=0.1",
        "cache_dir": str(cache),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
