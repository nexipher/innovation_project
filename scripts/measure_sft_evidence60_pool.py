#!/usr/bin/env python3
"""Measure the §14.126 dev candidate pool with the real PROBE/TruFor/PIM.

This is a selection aid, not a model session and not a training run.  It
produces the actual expert values, candidate regions and review artifacts that
the later teacher trajectories cite.  No Qwen weights are loaded.

The TruFor subprocess is warmed in one directory batch, then each image is
read from its cache; PIM and PROBE run in-process.  Mask/truth are used only
to record offline selection metrics and never enter an expert token.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _norm_bbox(bbox, height, width):
    ymin, xmin, ymax, xmax = [int(v) for v in bbox]
    return [
        int(round(ymin / max(1, height) * 1000)),
        int(round(xmin / max(1, width) * 1000)),
        int(round(ymax / max(1, height) * 1000)),
        int(round(xmax / max(1, width) * 1000)),
    ]


def _bbox_iou(left, right):
    if not left or not right:
        return None
    ay0, ax0, ay1, ax1 = [float(v) for v in left]
    by0, bx0, by1, bx1 = [float(v) for v in right]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return round(inter / union, 6) if union > 0 else 0.0


def _top(candidates):
    if not candidates:
        return None
    return candidates[0]


def _compact_candidates(candidates, limit=3):
    out = []
    for item in (candidates or [])[:limit]:
        per_source = item.get("per_source") or {}
        out.append({
            "candidate_id": item.get("candidate_id"),
            "bbox_normalized_1000": item.get("bbox_normalized_1000"),
            "sources": item.get("sources"),
            "mean_response": item.get("mean_response"),
            "area_fraction": item.get("area_fraction"),
            "rank_score": item.get("rank_score"),
            "reliability": item.get("reliability"),
            "reliability_source": item.get("reliability_source"),
            "per_source": per_source,
        })
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pool", type=Path,
                        default=ROOT / "sft_data/sft_evidence60_20261212/pool_manifest.json")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/sft_evidence60_20261212/evidence")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--skip-trufor-batch", action="store_true")
    args = parser.parse_args()
    if args.device.startswith("cuda") and os.environ.get("FORENSIC_ALLOW_GPU") != "1":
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

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "artifacts").mkdir(exist_ok=True)
    os.environ.setdefault("TRUFOR_RESULTS", str(out / "trufor_raw"))
    os.environ.setdefault("PIM_RESULTS", str(out / "pim_raw"))

    from experts.pim import PIMExpert
    from experts.probe_dino import ProbeDinoExpert
    from experts.trufor import TruForExpert
    from state_machine.candidate_regions import build_candidates
    from utils.image_utils import ImageUtils

    payload = _load(args.pool)
    samples = payload["samples"]
    if args.limit:
        samples = samples[:args.limit]

    probe = ProbeDinoExpert(device=args.device)
    trufor = TruForExpert(device=args.device)
    pim = PIMExpert(device=args.device)
    for name, expert in (("probe", probe), ("trufor", trufor), ("pim", pim)):
        reason = expert.unavailable_reason()
        if reason:
            raise SystemExit(f"{name} unavailable: {reason}")

    images = {}
    started = time.perf_counter()
    for index, sample in enumerate(samples, 1):
        path = ROOT / sample["path"]
        image = ImageUtils.load_image(str(path))
        if image is None:
            raise SystemExit(f"cannot read {path}")
        images[sample["sample_id"]] = image
        if index % 20 == 0:
            print(f"loaded {index}/{len(samples)}", flush=True)

    if not args.skip_trufor_batch:
        print("warming TruFor batch cache ...", flush=True)
        batch_started = time.perf_counter()
        trufor.analyze_many(images, progress=True)
        print(f"TruFor batch done in {time.perf_counter() - batch_started:.1f}s",
              flush=True)

    rows = []
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        image = images[sid]
        h, w = image.shape[:2]
        path = ROOT / sample["path"]

        t0 = time.perf_counter()
        probe_result = probe.analyze(image)
        probe_seconds = time.perf_counter() - t0

        t0 = time.perf_counter()
        trufor_result = trufor.analyze(image)
        trufor_seconds = time.perf_counter() - t0
        trufor_maps = trufor.delivered_maps()

        t0 = time.perf_counter()
        pim_result = pim.analyze(image)
        pim_seconds = time.perf_counter() - t0
        pim_map = pim.delivered_maps().get("map")

        local_maps = {}
        if trufor_maps.get("map") is not None:
            local_maps["trufor_expert"] = trufor_maps
        if pim_map is not None:
            local_maps["pim_expert"] = {"map": pim_map, "conf": None}
        candidates = build_candidates(
            local_maps, h, w,
            source_labels={"trufor_expert": "trufor", "pim_expert": "pim"},
            evidence_ids={},
            max_candidates=3,
        )

        artifact_dir = out / "artifacts" / sid
        artifact_dir.mkdir(parents=True, exist_ok=True)
        trufor_artifacts, trufor_layout = trufor.render_region_artifacts(
            image, None, None, context_margin=0.0)
        pim_artifacts, pim_layout = pim.render_region_artifacts(
            image, None, None, context_margin=0.0)
        rendered = {}
        for key, array in (trufor_artifacts or {}).items():
            path_out = artifact_dir / f"trufor_{key}.png"
            cv2.imwrite(str(path_out), array)
            rendered[f"trufor_{key}"] = str(path_out.relative_to(ROOT))
        for key, array in (pim_artifacts or {}).items():
            path_out = artifact_dir / f"pim_{key}.png"
            cv2.imwrite(str(path_out), array)
            rendered[f"pim_{key}"] = str(path_out.relative_to(ROOT))

        trufor_stats = (trufor_result.metadata or {}).get("stats") or {}
        pim_stats = (pim_result.metadata or {}).get("stats") or {}
        top = _top(candidates)
        gt_bbox = None
        mask_iou = None
        if sample.get("mask_path"):
            mask = cv2.imread(str(ROOT / sample["mask_path"]), cv2.IMREAD_GRAYSCALE)
            if mask is not None:
                ys, xs = np.where(mask > 0)
                if len(ys):
                    gt_bbox = [int(ys.min()), int(xs.min()),
                               int(ys.max()) + 1, int(xs.max()) + 1]
                    if top:
                        mask_iou = _bbox_iou(top.get("bbox_normalized_1000"),
                                             _norm_bbox(gt_bbox, h, w))

        row = {
            **sample,
            "measured_at": datetime.now().isoformat(timespec="seconds"),
            "image_size": [h, w],
            "probe": {
                "score": probe_result.raw_metric,
                "strength": probe_result.strength,
                "seconds": round(probe_seconds, 2),
            },
            "trufor": {
                "score": trufor_result.raw_metric,
                "strength": trufor_result.strength,
                "stats": trufor_stats,
                "seconds": round(trufor_seconds, 2),
            },
            "pim": {
                "score_available": False,
                "strength": pim_result.strength,
                "stats": pim_stats,
                "seconds": round(pim_seconds, 2),
            },
            "candidate_count": len(candidates),
            "candidates": _compact_candidates(candidates),
            "top_candidate": top,
            "top_reliability": top.get("reliability") if top else None,
            "top_mean_response": top.get("mean_response") if top else None,
            "top_area_fraction": top.get("area_fraction") if top else None,
            "top_trufor_response": (
                (top.get("per_source") or {}).get("trufor_expert", {}).get(
                    "mean_response") if top else None),
            "top_trufor_reliability": (
                (top.get("per_source") or {}).get("trufor_expert", {}).get(
                    "reliability") if top else None),
            "top_pim_response": (
                (top.get("per_source") or {}).get("pim_expert", {}).get(
                    "mean_response") if top else None),
            "top_has_both": bool(top and len(top.get("sources") or []) > 1),
            "top_overlap_iou": (
                (top.get("overlap") or {}).get("mask_iou") if top else None),
            "mask_bbox_pixels": gt_bbox,
            "mask_bbox_normalized_1000": (
                _norm_bbox(gt_bbox, h, w) if gt_bbox else None),
            "mask_bbox_iou_top": mask_iou,
            "artifacts": rendered,
            "artifact_layout": {
                "trufor": trufor_layout,
                "pim": pim_layout,
            },
        }
        rows.append(row)
        if index % 5 == 0 or index == len(samples):
            print(f"[{index}/{len(samples)}] {sid} "
                  f"probe={row['probe']['score']:.4f} "
                  f"trufor={row['trufor']['score']:.4f} "
                  f"pim_peak={pim_stats.get('anomaly_peak', 0):.4f} "
                  f"top={row['top_mean_response']} rel={row['top_reliability']} "
                  f"iou={mask_iou} {time.perf_counter() - started:.1f}s",
                  flush=True)

    (out / "measurements.json").write_text(
        json.dumps({
            "schema": "sft_evidence60_measurements/1",
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "pool": str(args.pool.resolve().relative_to(ROOT)),
            "n": len(rows),
            "tools": ["probe", "trufor", "pim"],
            "context_margin": 0.0,
            "qwen_loaded": False,
            "notes": ("Real expert outputs; masks/truth only in offline metrics. "
                      "Candidate regions are a descriptive view of the delivered maps."),
            "samples": rows,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(rows)} rows, {time.perf_counter() - started:.1f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
