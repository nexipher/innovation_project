#!/usr/bin/env python3
"""Measure PIM maps for a small train-side candidate list.

The map-only expert has no image-level score and no confidence map.  This
script records its real map statistics and anomaly panel; it does not invent a
score or a reliability reading.  It is meant for SFT-candidate preparation,
not for an evaluation split.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    if args.device.startswith("cuda") and os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")

    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME",
                          "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "maps").mkdir(exist_ok=True)
    os.environ.setdefault("PIM_RESULTS", str(out / "raw"))

    from experts.pim import PIMExpert
    from utils.image_utils import ImageUtils

    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    samples = payload["samples"] if isinstance(payload, dict) else payload
    expert = PIMExpert(device=args.device, results_dir=str(out / "raw"))
    reason = expert.unavailable_reason()
    if reason:
        raise SystemExit(f"PIM unavailable: {reason}")

    records = []
    for index, sample in enumerate(samples, 1):
        path = ROOT / sample["path"]
        image = ImageUtils.load_image(str(path))
        result = expert.analyze(image)
        anomaly = np.asarray(expert._last_map, dtype=np.float32)
        panel = expert.render_artifacts(image)["anomaly_map"]
        panel_path = out / "maps" / f"{sample['sample_id']}__anomaly_map.png"
        cv2.imwrite(str(panel_path), panel)
        metadata = result.metadata or {}
        stats = metadata.get("stats") or {}
        mask_metrics = {}
        if sample.get("mask_path"):
            mask = cv2.imread(str(ROOT / sample["mask_path"]),
                              cv2.IMREAD_GRAYSCALE)
            if mask is not None:
                if mask.shape != anomaly.shape:
                    mask = cv2.resize(mask, (anomaly.shape[1], anomaly.shape[0]),
                                      interpolation=cv2.INTER_NEAREST)
                truth = mask > 0
                pred = anomaly >= 0.5
                inter = int((truth & pred).sum())
                union = int((truth | pred).sum())
                mask_metrics = {
                    "mask_iou": round(inter / union, 6) if union else 0.0,
                    "mask_precision": (round(inter / int(pred.sum()), 6)
                                       if pred.sum() else None),
                    "mask_recall": (round(inter / int(truth.sum()), 6)
                                    if truth.sum() else None),
                }
        records.append({
            "sample_id": sample["sample_id"],
            "category": sample.get("category"),
            "path": sample["path"],
            "mask_path": sample.get("mask_path"),
            "pim_score_available": False,
            "pim_raw_metric": None,
            "pim_strength_high_fraction": result.strength,
            "pim_map_stats": stats,
            "pim_region_pixels": metadata.get("high_response_bbox_xyxy"),
            "pim_region_normalized_1000": metadata.get("high_response_bbox_1000"),
            "pim_region_source": metadata.get("high_response_source"),
            **mask_metrics,
            "artifact": str(panel_path.relative_to(ROOT)),
        })
        print(f"[{index}/{len(samples)}] {sample['sample_id']} "
              f"peak={stats.get('anomaly_peak', 0):.4f} "
              f"high={stats.get('high_response_fraction', 0):.4f}", flush=True)

    (out / "pim_measurements.json").write_text(
        json.dumps({
            "schema": "pim_train_candidates/1",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "model": "PIM (ChenqiKONG/PIM)",
            "score_available": False,
            "confidence_map_available": False,
            "samples": records,
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"done: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
