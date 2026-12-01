#!/usr/bin/env python3
"""TruFor inference on the 15 new EditBench dev pairs (30 images).

The five existing pairs are not re-run; their old TruFor results are reused in
the combined comparison.  This script only fills the remaining 15 pairs, with
the same JPEG-q95 inputs and mask-offline protocol as the rest of the project.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from experts.trufor import TruForExpert, HIGH_RESPONSE_THRESHOLD  # noqa: E402
from utils.image_utils import ImageUtils  # noqa: E402

DEFAULT_INPUTS = ROOT / "sft_data/editbench_dev20_20261201/inputs_new15.json"
DEFAULT_OUT = ROOT / "sft_data/editbench_dev20_20261201/trufor_new15"
HIGH = 0.5


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _metrics(prob: np.ndarray, mask: np.ndarray | None, label: str) -> dict:
    pred = prob >= HIGH
    out = {
        "map_shape": list(prob.shape),
        "map_min": float(prob.min()), "map_max": float(prob.max()),
        "map_mean": float(prob.mean()), "map_high_fraction": float(pred.mean()),
        "map_finite": bool(np.isfinite(prob).all()),
        "mask_area_fraction": None, "mask_high_fraction": None,
        "map_inside_mean": None, "map_outside_mean": float(prob.mean()),
        "iou": None, "f1": None, "precision": None, "recall": None,
    }
    if label == "Fake":
        if mask is None:
            raise ValueError("edited row without mask")
        mask = np.asarray(mask, dtype=bool)
        if mask.shape != prob.shape:
            mask = cv2.resize(mask.astype(np.uint8),
                              (prob.shape[1], prob.shape[0]),
                              interpolation=cv2.INTER_NEAREST) > 0
        tp = int((pred & mask).sum())
        fp = int((pred & ~mask).sum())
        fn = int((~pred & mask).sum())
        union = tp + fp + fn
        out.update({
            "mask_area_fraction": float(mask.mean()),
            "mask_high_fraction": float(pred[mask].mean()) if mask.any() else 0.0,
            "map_inside_mean": float(prob[mask].mean()) if mask.any() else None,
            "map_outside_mean": float(prob[~mask].mean()) if (~mask).any() else None,
            "iou": float(tp / union) if union else None,
            "f1": float(2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else None,
            "precision": float(tp / (tp + fp)) if (tp + fp) else None,
            "recall": float(tp / (tp + fn)) if (tp + fn) else None,
        })
    return out


def run(inputs_path: Path, out_dir: Path, device: str) -> dict:
    if not inputs_path.is_absolute():
        inputs_path = ROOT / inputs_path
    if device.startswith("cuda") and not torch.cuda.is_available():
        raise SystemExit("CUDA 不可用")
    payload = json.loads(inputs_path.read_text(encoding="utf-8"))
    rows = payload["inputs"]
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(exist_ok=True)
    cache_dir = out_dir / "cache"
    cache_dir.mkdir(exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(cache_dir)
    expert = TruForExpert(device=device, cache=True, results_dir=str(cache_dir))
    reason = expert.unavailable_reason()
    if reason:
        raise SystemExit(f"TruFor unavailable: {reason}")

    images = {}
    for row in rows:
        image = ImageUtils.load_image(str(ROOT / row["path"]))
        if image is None:
            raise SystemExit(f"cannot read {row['path']}")
        images[row["variant_id"]] = image
    started = time.perf_counter()
    expert.analyze_many(images, progress=True)
    wall = round(time.perf_counter() - started, 2)

    checks, failures = [], []
    for index, row in enumerate(rows, 1):
        try:
            image = images[row["variant_id"]]
            key = expert.cache_key(image)
            arrays = expert.cached_result(key)
            if arrays is None:
                raise RuntimeError("TruFor cache result missing after analyze_many")
            prob = np.asarray(arrays["map"], dtype=np.float32)
            if prob.ndim != 2:
                raise RuntimeError(f"TruFor map is not 2-D: {prob.shape}")
            # TruFor's map is already in original-image coordinates.
            mask = None
            if row["label"] == "Fake":
                mask = np.asarray(Image.open(ROOT / row["mask_path"]).convert("L")) > 0
            metrics = _metrics(prob, mask, row["label"])
            score = float(np.asarray(arrays.get("score", 0.0)).reshape(-1)[0])
            metrics.update({
                "variant_id": row["variant_id"], "source_id": row["source_id"],
                "label": row["label"], "variant": row.get("variant"),
                "path": row["path"], "mask_path": row.get("mask_path"),
                "score": score, "score_available": True,
            })
            np.savez_compressed(raw_dir / f"{row['variant_id']}.npz",
                                map_uint8=np.round(prob * 255).astype(np.uint8),
                                score=np.float32(score))
            checks.append(metrics)
            print(f"[{index}/{len(rows)}] {row['variant_id']} score={score:.4f} "
                  f"high={metrics['map_high_fraction']:.4f} iou={metrics['iou']}",
                  flush=True)
        except Exception as exc:                          # noqa: BLE001
            failures.append({"variant_id": row.get("variant_id"),
                             "error": f"{type(exc).__name__}: {exc}"})
            print(f"[{index}/{len(rows)}] ERROR {row.get('variant_id')}: {exc}",
                  flush=True)
    gpu_peak = gpu_reserved = None
    if device.startswith("cuda"):
        gpu_peak = round(torch.cuda.max_memory_allocated() / 1e9, 3)
        gpu_reserved = round(torch.cuda.max_memory_reserved() / 1e9, 3)
    edited = [c for c in checks if c["label"] == "Fake"]
    report = {
        "schema": "trufor_editbench_dev15_eval/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "ok": not failures and len(checks) == len(rows),
        "device": device,
        "inputs": str(inputs_path.relative_to(ROOT)),
        "weights": getattr(expert, "weights_path", None),
        "threshold": HIGH,
        "timing": {"wall_s": wall},
        "resources": {"gpu_peak_allocated_gb": gpu_peak,
                      "gpu_reserved_gb": gpu_reserved,
                      "host_maxrss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        "failures": failures,
        "checks": checks,
        "aggregate": {
            "images": len(checks),
            "pairs": len(edited),
            "edited_iou_mean": round(float(np.mean([c["iou"] for c in edited])), 6) if edited else None,
            "edited_localized": sum(1 for c in edited if (c["iou"] or 0) >= 0.1),
            "edited_score_mean": round(float(np.mean([c["score"] for c in edited])), 6) if edited else None,
            "original_high_mean": round(float(np.mean(
                [c["map_high_fraction"] for c in checks if c["label"] == "Real"])), 6),
        },
    }
    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "checked": len(checks),
                      "failures": len(failures),
                      "iou_mean": report["aggregate"]["edited_iou_mean"],
                      "wall_s": wall}, ensure_ascii=False, indent=2))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", default=str(DEFAULT_INPUTS))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--device", default="cuda")
    args = parser.parse_args()
    run(Path(args.inputs), Path(args.out), args.device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
