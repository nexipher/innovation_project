#!/usr/bin/env python3
"""PIM inference on the 5 EditBench pairs (10 JPEG-q95 images).

The model is the author repository's PIM (ChenqiKONG/PIM) with the uploaded
official checkpoint.  PIM provides a manipulation probability map only; it has
no image-level score, so this script never invents one.  Masks are read only
after inference and are used only for offline metrics.

Run with the isolated PIM venv:
  PYTHONPATH=/root/autodl-tmp/third_party/pim/repo \
  /root/autodl-tmp/third_party/pim/venv/bin/python scripts/pim_editbench5_eval.py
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
from skimage import transform

ROOT = Path("/root/autodl-tmp/innovation_project")
REPO = Path("/root/autodl-tmp/third_party/pim/repo")
CHECKPOINT = Path("/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
DEFAULT_INPUTS = ROOT / "sft_data/editbench_iml_vit_20261201/inputs.json"
DEFAULT_OUT = ROOT / "sft_data/editbench_pim_20261201/pim"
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
        "score": None, "score_available": False,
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


def _load_model(device: str):
    sys.path.insert(0, str(REPO))
    # Compatibility: the official repo pins mmcv<=1.3.0; this isolated venv
    # uses the pure-Python mmcv 1.7.2 and only the Swin/UPer modules needed by
    # PIM.  The mmseg package init was reduced to those modules (no mmcv._ext).
    from PIM import PIM_model

    started = time.perf_counter()
    model = PIM_model(pretrained=False)
    state = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
    state = {key[len("module."):] if key.startswith("module.") else key: value
             for key, value in state.items()}
    model.load_state_dict(state, strict=True)
    model.to(device).eval()
    load_s = round(time.perf_counter() - started, 3)
    return model, load_s, len(state)


def run(inputs_path: Path, out_dir: Path, device: str) -> dict:
    if device.startswith("cuda") and not torch.cuda.is_available():
        raise SystemExit("CUDA 不可用")
    if device.startswith("cuda"):
        torch.cuda.reset_peak_memory_stats()
    payload = json.loads(inputs_path.read_text(encoding="utf-8"))
    rows = payload["inputs"]
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(exist_ok=True)
    model, load_s, tensors = _load_model(device)
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)

    checks, failures = [], []
    started = time.perf_counter()
    for index, row in enumerate(rows, 1):
        t0 = time.perf_counter()
        try:
            image_path = ROOT / row["path"]
            image = cv2.imread(str(image_path), 1)
            if image is None:
                raise RuntimeError(f"cannot read {image_path}")
            ori_h, ori_w = image.shape[:2]
            rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            rgb = transform.resize(rgb, (512, 512))
            tensor = ((rgb - mean) / std).transpose(2, 0, 1)
            tensor = torch.from_numpy(tensor.copy()).float().unsqueeze(0).to(device)
            with torch.no_grad():
                logits, _boundary, _recon = model(tensor)
                prob = torch.nn.functional.softmax(logits, 1)[:, 1].cpu().numpy()[0]
            # Follow the author's test_single_img.py: quantise to uint8, then
            # resize the probability map back to the original image size.
            prob_u8 = cv2.resize((255.0 * prob).astype(np.uint8), (ori_w, ori_h))
            prob = prob_u8.astype(np.float32) / 255.0
            mask = None
            if row["label"] == "Fake":
                mask = np.asarray(Image.open(ROOT / row["mask_path"]).convert("L")) > 0
            metrics = _metrics(prob, mask, row["label"])
            metrics.update({
                "variant_id": row["variant_id"],
                "source_id": row["source_id"],
                "label": row["label"],
                "variant": row.get("variant"),
                "path": row["path"],
                "mask_path": row.get("mask_path"),
            })
            np.savez_compressed(raw_dir / f"{row['variant_id']}.npz",
                                map_uint8=prob_u8)
            checks.append(metrics)
            dt = time.perf_counter() - t0
            print(f"[{index}/{len(rows)}] {row['variant_id']} "
                  f"{row['label']} high={metrics['map_high_fraction']:.4f} "
                  f"iou={metrics['iou']} {dt:.2f}s", flush=True)
        except Exception as exc:                          # noqa: BLE001
            failures.append({"variant_id": row.get("variant_id"),
                             "error": f"{type(exc).__name__}: {exc}"})
            print(f"[{index}/{len(rows)}] ERROR {row.get('variant_id')}: {exc}",
                  flush=True)
    wall = round(time.perf_counter() - started, 2)
    gpu_peak = gpu_reserved = None
    if device.startswith("cuda"):
        gpu_peak = round(torch.cuda.max_memory_allocated() / 1e9, 3)
        gpu_reserved = round(torch.cuda.max_memory_reserved() / 1e9, 3)
    edited = [c for c in checks if c["label"] == "Fake"]
    report = {
        "schema": "pim_editbench_eval/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "ok": not failures and len(checks) == len(rows),
        "device": device,
        "inputs": str(inputs_path.relative_to(ROOT)),
        "checkpoint": {
            "path": str(CHECKPOINT),
            "bytes": CHECKPOINT.stat().st_size,
            "sha256": sha256(CHECKPOINT),
            "tensors": tensors,
            "strict_load": True,
        },
        "code": {
            "repo": str(REPO),
            "note": ("official author repo; mmseg package init reduced to the "
                     "Swin/UPer modules needed by PIM, pure-Python mmcv 1.7.2"),
        },
        "preprocess": {
            "resize": "skimage.transform.resize RGB to 512x512",
            "normalize": "ImageNet mean/std",
            "output": "softmax(logits)[:,1] at 128x128, quantise to uint8, "
                      "cv2.resize to original size",
            "mask": "read after inference; offline metrics only",
        },
        "timing": {"wall_s": wall, "load_s": load_s,
                   "per_input_s": round(wall / max(1, len(checks)), 3)},
        "resources": {"gpu_peak_allocated_gb": gpu_peak,
                      "gpu_reserved_gb": gpu_reserved,
                      "host_maxrss_kb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
        "failures": failures,
        "checks": checks,
        "aggregate": {
            "pairs": len(edited),
            "edited_iou_mean": round(float(np.mean([c["iou"] for c in edited])), 6) if edited else None,
            "edited_localized": sum(1 for c in edited if (c["iou"] or 0) >= 0.1),
            "edited_map_high_mean": round(float(np.mean([c["map_high_fraction"] for c in edited])), 6) if edited else None,
            "original_map_high_mean": round(float(np.mean(
                [c["map_high_fraction"] for c in checks if c["label"] == "Real"])), 6),
            "score_available": False,
            "note": "PIM has no image-level score; only map metrics are reported.",
        },
    }
    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# PIM — EditBench 独立评测",
        "",
        f"checkpoint `{CHECKPOINT}`；sha256 `{report['checkpoint']['sha256'][:16]}…`；"
        f"device `{device}`；输入 `{report['inputs']}`；{len(checks)} 张图。",
        "",
        "> PIM 只输出 manipulation probability map，**没有图级 score**；"
        "本报告只给 map 定位指标，不补造分数。mask 只在推理后用于离线评估。",
        "",
        "| 指标 | 值 |",
        "| --- | --- |",
        f"| 编辑图定位 IoU>=0.1 | {report['aggregate']['edited_localized']}/{len(edited)} |",
        f"| 编辑图 IoU 均值 | {report['aggregate']['edited_iou_mean']:.3f} |",
        f"| 编辑图高响应面积均值 | {report['aggregate']['edited_map_high_mean']:.3f} |",
        f"| 原图高响应面积均值 | {report['aggregate']['original_map_high_mean']:.3f} |",
        "| 图级 score | 无 |",
        "",
        "完整逐图指标见 `report.json`。",
    ]
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"ok": report["ok"], "checked": len(checks),
                      "failures": len(failures),
                      "iou_mean": report["aggregate"]["edited_iou_mean"],
                      "wall_s": wall,
                      "gpu_peak_gb": gpu_peak}, ensure_ascii=False, indent=2))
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
