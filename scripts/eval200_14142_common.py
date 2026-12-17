#!/usr/bin/env python3
"""Shared helpers for the §14.142 locked 200-image seven-group evaluation.

The locked manifest, images, masks and sample order come from §14.112
(``sft_data/five_dataset_200_20261208``).  Masks and truth labels are only used
for offline scoring; they are never passed to the model or the experts.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
HIGH = 0.5
EXPERIMENT_DIR = ROOT / "sft_data/base200_full_comparison_14142_20261216"
MODEL_NAME = "Qwen3-VL-8B-Instruct"
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")
GROUPS = ("A_probe", "B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple",
          "F_fast", "G_auto_deep")


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load_samples(path: Path, batch: int | None = None) -> list[dict]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    samples = payload["samples"]
    if batch is not None:
        samples = [sample for sample in samples if sample["batch"] == batch]
    return samples


def image_hash(image: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(image).tobytes()).hexdigest()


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
    """§14.112 map criteria: map>=0.5, candidate bbox IoU>=0.1 hit."""
    if map_array is None:
        return {"has_high": False, "high_fraction": None,
                "pred_bbox_1000": None, "iou_bbox": None,
                "iou_mask": None, "high_fraction_in_mask": None,
                "peak": None, "hit": False}
    map_array = np.asarray(map_array, dtype=np.float64)
    if map_array.shape[:2] != (image_h, image_w):
        map_array = cv2.resize(map_array, (image_w, image_h),
                               interpolation=cv2.INTER_LINEAR)
    high = map_array >= HIGH
    out = {"has_high": bool(high.any()),
           "high_fraction": float(high.mean()),
           "peak": float(np.nanmax(map_array)) if map_array.size else None,
           "pred_bbox_1000": None, "iou_bbox": None, "iou_mask": None,
           "high_fraction_in_mask": None, "hit": False}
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
        out["hit"] = bool(out["iou_bbox"] >= 0.1)
    return out


def regions_iou(regions, mask):
    """§14.112 suspicious-region bbox method (normalized 0..1000)."""
    if mask is None:
        return {"iou_bbox": None, "iou_mask": None, "hit": False, "bbox": None}
    width, height, mask_pixels, truth_bbox = mask
    best_bbox = 0.0
    best_mask = 0.0
    best_box = None
    for item in regions or []:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        try:
            y0, x0, y1, x1 = (float(v) for v in bbox)
        except (TypeError, ValueError):
            continue
        py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
        px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
        value_bbox = bbox_iou([py0, px0, py1, px1], truth_bbox)
        pred_mask = np.zeros((height, width), bool)
        pred_mask[py0:py1, px0:px1] = True
        inter = int((pred_mask & mask_pixels).sum())
        union = int((pred_mask | mask_pixels).sum())
        value_mask = inter / union if union else 0.0
        if best_box is None or value_mask > best_mask:
            best_box = [py0, px0, py1, px1]
        best_bbox = max(best_bbox, value_bbox)
        best_mask = max(best_mask, value_mask)
    if best_box is None:
        return {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False, "bbox": None}
    return {"iou_bbox": best_bbox, "iou_mask": best_mask,
            "hit": best_bbox >= 0.1,
            "bbox": [int(round(v / denom * 1000)) for v, denom in
                     zip(best_box, (height, width, height, width))]}


def result_dict(result) -> dict:
    if is_dataclass(result):
        return asdict(result)
    if hasattr(result, "__dict__"):
        return dict(vars(result))
    return dict(result)


class TimedExpert:
    """Delegate to a real expert, record per-call time, optionally cache PROBE."""

    def __init__(self, real, timings: list, holder: dict,
                 probe_cache: dict | None = None):
        self._real = real
        self._timings = timings
        self._holder = holder
        self._probe_cache = probe_cache

    def analyze(self, image):
        sample_id = self._holder.get("sample_id")
        if self._probe_cache is not None and sample_id in self._probe_cache:
            started = time.perf_counter()
            from experts.base import ExpertResult
            payload = self._probe_cache[sample_id]
            if is_dataclass(payload):
                result = payload
            else:
                result = ExpertResult(**payload)
            self._timings.append({
                "sample_id": sample_id,
                "source": getattr(self._real, "source_name", "probe_dino_expert"),
                "tool": "probe",
                "elapsed_s": round(time.perf_counter() - started, 6),
                "cached": True,
            })
            return result
        started = time.perf_counter()
        result = self._real.analyze(image)
        elapsed = round(time.perf_counter() - started, 3)
        timings = getattr(self._real, "timings", None)
        cached = bool(timings[-1].get("cached")) if timings else False
        source = getattr(self._real, "source_name", "unknown")
        tool = ("probe" if source == "probe_dino_expert" else
                "trufor" if source == "trufor_expert" else
                "pim" if source == "pim_expert" else source)
        self._timings.append({
            "sample_id": sample_id,
            "source": source,
            "tool": tool,
            "elapsed_s": elapsed,
            "cached": cached,
        })
        return result

    def __getattr__(self, name):
        return getattr(self._real, name)


def install_timing(fsm, holder: dict, probe_cache: dict | None):
    timings = []
    for source_name, expert in list(fsm._experts.items()):
        cache = probe_cache if source_name == "probe_dino_expert" else None
        fsm._experts[source_name] = TimedExpert(expert, timings, holder, cache)
    return timings


def load_probe_cache(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _cmd(args: list[str]) -> str:
    try:
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                              timeout=30).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def env_info() -> dict:
    info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_commit": _cmd(["git", "rev-parse", "HEAD"]),
        "git_branch": _cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "gpu": _cmd(["nvidia-smi",
                     "--query-gpu=name,memory.total,memory.free,memory.used",
                     "--format=csv,noheader"]),
    }
    try:
        import torch
        info.update({
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "cuda_available": bool(torch.cuda.is_available()),
            "cuda_device_count": int(torch.cuda.device_count()),
            "cudnn": int(torch.backends.cudnn.version() or 0),
        })
    except Exception as exc:  # noqa: BLE001
        info["torch_error"] = str(exc)
    for module, key in (("transformers", "transformers"),
                        ("PIL", "pillow"), ("cv2", "opencv")):
        try:
            info[key] = __import__(module).__version__
        except Exception:
            pass
    return info


def setup_runtime_env(cache_dir: Path) -> Path:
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
    cache = Path(cache_dir).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(cache / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache / "pim_raw")
    return cache
