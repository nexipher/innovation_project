"""Shared helpers for the locked 200-image evaluation scripts."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import is_dataclass, asdict
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from experts.base import ExpertResult

ROOT = Path(__file__).resolve().parent.parent
HIGH = 0.5


def load_samples(path: Path, batch: int | None = None) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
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
    if map_array is None:
        return {"has_high": False, "high_fraction": None,
                "pred_bbox_1000": None, "iou_bbox": None,
                "iou_mask": None, "high_fraction_in_mask": None}
    map_array = np.asarray(map_array, dtype=np.float64)
    if map_array.shape[:2] != (image_h, image_w):
        map_array = cv2.resize(map_array, (image_w, image_h),
                               interpolation=cv2.INTER_LINEAR)
    high = map_array >= HIGH
    out = {"has_high": bool(high.any()), "high_fraction": float(high.mean()),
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


def result_dict(result: ExpertResult) -> dict:
    return asdict(result)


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
            result = ExpertResult(**self._probe_cache[sample_id])
            self._timings.append({
                "sample_id": sample_id,
                "source": getattr(self._real, "source_name", "probe_dino_expert"),
                "elapsed_s": round(time.perf_counter() - started, 6),
                "cached": True,
            })
            return result
        started = time.perf_counter()
        result = self._real.analyze(image)
        elapsed = round(time.perf_counter() - started, 3)
        cached = False
        timings = getattr(self._real, "timings", None)
        if timings:
            cached = bool(timings[-1].get("cached"))
        self._timings.append({
            "sample_id": sample_id,
            "source": getattr(self._real, "source_name", "unknown"),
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
    return json.loads(path.read_text(encoding="utf-8"))
