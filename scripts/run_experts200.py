#!/usr/bin/env python3
"""Run PROBE, TruFor and PIM once on a locked 200-image batch.

The raw TruFor/PIM products are cached under the same cache directory used by
the Agent arms; PROBE results are written to ``probe_cache.json`` so the Agent
arms can serve the same measurement without rerunning the model.  Masks are
used offline only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.eval200_common import (HIGH, image_hash, load_samples,
                                     map_metrics, mask_data, result_dict)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--batch", type=int, default=None)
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
    samples = load_samples(args.samples.resolve(), args.batch)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    records, failures = [], []
    probe_cache = {}
    for index, sample in enumerate(samples, 1):
        image = cv2.imread(str(ROOT / sample["path"]))
        if image is None:
            failures.append({"sample_id": sample["sample_id"],
                             "expert": "input", "error": "image unreadable"})
            continue
        height, width = image.shape[:2]
        mask = mask_data(sample)
        rec = {"sample_id": sample["sample_id"], "dataset": sample["dataset"],
               "class": sample.get("class"), "batch": sample["batch"],
               "path": sample["path"], "label": sample["label"],
               "local_manipulation": sample.get("local_manipulation"),
               "mask_path": sample.get("mask_path"),
               "image_size": [height, width],
               "image_sha256": image_hash(image)}
        try:
            started = time.perf_counter()
            p = probe.analyze(image)
            rec["probe"] = {
                "score": float(p.raw_metric),
                "threshold": p.metadata.get("threshold", HIGH),
                "support": p.support,
                "elapsed_s": round(time.perf_counter() - started, 3),
            }
            probe_cache[sample["sample_id"]] = result_dict(p)
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample["sample_id"],
                             "expert": "probe", "error": repr(exc)})
        try:
            started = time.perf_counter()
            t = trufor.analyze(image)
            tsummary = trufor.region_summary(image_shape=(height, width))
            tmap = trufor._last.get("map") if trufor._last else None
            cached = bool(getattr(trufor, "timings", [{}])[-1].get("cached"))
            rec["trufor"] = {
                "score": float(t.raw_metric),
                "threshold": t.metadata.get("threshold", HIGH),
                "support": t.support,
                "stats": t.metadata.get("stats") or {},
                "region_summary": tsummary,
                "map_metrics": map_metrics(tmap, height, width, mask),
                "elapsed_s": round(time.perf_counter() - started, 3),
                "cached": cached,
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
    (out / "probe_cache.json").write_text(
        json.dumps(probe_cache, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "base200_experts/1",
        "batch": args.batch,
        "n": len(records), "failed": len(failures),
        "probe_threshold": HIGH, "trufor_threshold": HIGH,
        "pim_map_threshold": HIGH,
        "pim_rule": "map >= 0.5; mask hit by candidate-bbox IoU >= 0.1",
        "cache_dir": str(cache),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
