#!/usr/bin/env python3
"""§14.156: measure real PROBE/TruFor/PIM inference on the 12 representative images.

Outputs per-expert cold/warm timings, cache-hit lookup timings against the
existing baseline60 TruFor/PIM cache, and a probe_cache.json containing the real
PROBE ExpertResults for the cached-expert Agent benchmarks.  Does not modify
any expert code, weights, thresholds, or existing cache directories.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import sys
import time
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path

import cv2
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.perf_profile import GpuSampler, perf_env_info  # noqa: E402

BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")


def _setup_env():
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")


def _result_dict(result):
    return asdict(result) if is_dataclass(result) else dict(vars(result))


def _release():
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14156_20261220/samples_12.json")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14156_20261220/expert_measurements")
    parser.add_argument("--fresh", action="store_true",
                        help="remove fresh_cache dirs before measuring")
    parser.add_argument("--skip-cache-lookup", action="store_true")
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("set FORENSIC_ALLOW_GPU=1")
    _setup_env()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fresh_root = out / "fresh_cache"
    if args.fresh and fresh_root.exists():
        shutil.rmtree(fresh_root)
    trufor_fresh = fresh_root / "trufor_raw"
    pim_fresh = fresh_root / "pim_raw"
    trufor_fresh.mkdir(parents=True, exist_ok=True)
    pim_fresh.mkdir(parents=True, exist_ok=True)

    samples = json.loads(args.samples.read_text(encoding="utf-8"))["samples"]
    started_at = datetime.now().isoformat(timespec="seconds")
    meta = {
        "schema": "inference_accel_experts_14156/1",
        "started_at": started_at,
        "n": len(samples),
        "baseline_cache": str(BASELINE_CACHE),
        "fresh_cache": str(fresh_root),
        "env": perf_env_info(),
        "note": ("Fresh real inference timings use fresh_cache/trufor_raw and "
                 "fresh_cache/pim_raw; cache-hit lookups read the existing "
                 "baseline60 TruFor/PIM cache read-only; PROBE cache is recorded "
                 "from the real PROBE runs in this script."),
    }
    (out / "run_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    timings = {"schema": "inference_accel_expert_timings_14156/1",
               "samples": [], "probe": {}, "trufor_real": {}, "pim_real": {},
               "trufor_cache_lookup": {}, "pim_cache_lookup": {},
               "model_load_s": {}}
    images = {}
    for s in samples:
        sid = s["sample_id"]
        img = cv2.imread(str(ROOT / s["path"]))
        if img is None:
            raise SystemExit(f"cannot read {s['path']}")
        images[sid] = img

    # 1) PROBE real (also creates probe_cache for cached-Agent benchmarks)
    from experts.probe_dino import ProbeDinoExpert
    probe_cache = {}
    sampler = GpuSampler(0.25); sampler.start()
    torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter()
    probe = ProbeDinoExpert()
    for i, s in enumerate(samples, 1):
        sid = s["sample_id"]
        ts = time.perf_counter()
        res = probe.analyze(images[sid])
        elapsed = round(time.perf_counter() - ts, 4)
        probe_cache[sid] = _result_dict(res)
        timings["probe"][sid] = {
            "elapsed_s": elapsed,
            "score": float(res.raw_metric),
            "support": res.support,
            "first_sample_loaded_model": i == 1,
        }
        print(f"[PROBE {i}/{len(samples)}] {sid} score={res.raw_metric} {elapsed:.3f}s", flush=True)
    timings["model_load_s"]["probe_first_call_s"] = round(
        time.perf_counter() - t0, 3)
    timings["probe_peak_vram_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 3)
    timings["probe_gpu_samples"] = sampler.stop()
    (out / "probe_cache.json").write_text(
        json.dumps(probe_cache, ensure_ascii=False) + "\n", encoding="utf-8")
    del probe
    _release()

    # 2) TruFor fresh real inference (one subprocess per image, real online path)
    from experts.trufor import TruForExpert
    sampler = GpuSampler(0.25); sampler.start()
    torch.cuda.reset_peak_memory_stats()
    trufor = TruForExpert(device="cuda", results_dir=str(trufor_fresh), cache=True)
    for i, s in enumerate(samples, 1):
        sid = s["sample_id"]
        ts = time.perf_counter()
        res = trufor.analyze(images[sid])
        elapsed = round(time.perf_counter() - ts, 4)
        raw_timing = dict(trufor.timings[-1]) if trufor.timings else {}
        timings["trufor_real"][sid] = {
            "elapsed_s": elapsed,
            "raw_timing": raw_timing,
            "score": float(res.raw_metric),
            "support": res.support,
        }
        print(f"[TruFor-real {i}/{len(samples)}] {sid} score={res.raw_metric} {elapsed:.2f}s", flush=True)
    timings["trufor_real_peak_vram_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 3)
    timings["trufor_real_gpu_samples"] = sampler.stop()
    del trufor
    _release()

    # 3) PIM fresh real inference (model loaded once, all 12 images)
    from experts.pim import PIMExpert
    sampler = GpuSampler(0.25); sampler.start()
    torch.cuda.reset_peak_memory_stats()
    t_load0 = time.perf_counter()
    pim = PIMExpert(device="cuda", results_dir=str(pim_fresh), cache=True)
    for i, s in enumerate(samples, 1):
        sid = s["sample_id"]
        ts = time.perf_counter()
        res = pim.analyze(images[sid])
        elapsed = round(time.perf_counter() - ts, 4)
        raw_timing = dict(pim._timings[-1]) if pim._timings else {}
        timings["pim_real"][sid] = {
            "elapsed_s": elapsed,
            "raw_timing": raw_timing,
            "result_stats": res.metadata.get("stats") if isinstance(res.metadata, dict) else None,
            "load_s": getattr(pim, "_load_s", None),
        }
        print(f"[PIM-real {i}/{len(samples)}] {sid} {elapsed:.3f}s", flush=True)
    timings["model_load_s"]["pim_load_s"] = getattr(pim, "_load_s", None)
    timings["pim_real_peak_vram_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 3)
    timings["pim_real_gpu_samples"] = sampler.stop()
    del pim
    _release()

    # 4) Cache-hit lookup timings using the existing baseline60 cache (read-only)
    if not args.skip_cache_lookup:
        # Confirm every image hits the historical cache; no writes expected.
        tf_lookup = TruForExpert(
            device="cuda", results_dir=str(BASELINE_CACHE / "trufor_raw"),
            cache=True)
        for i, s in enumerate(samples, 1):
            sid = s["sample_id"]
            ts = time.perf_counter()
            res = tf_lookup.analyze(images[sid])
            elapsed = round(time.perf_counter() - ts, 5)
            rt = dict(tf_lookup.timings[-1]) if tf_lookup.timings else {}
            timings["trufor_cache_lookup"][sid] = {
                "elapsed_s": elapsed, "cached": bool(rt.get("cached")),
                "score": float(res.raw_metric)}
            print(f"[TruFor-cache {i}/{len(samples)}] {sid} cached={rt.get('cached')} {elapsed*1000:.2f}ms", flush=True)
        del tf_lookup
        pim_lookup = PIMExpert(
            device="cuda", results_dir=str(BASELINE_CACHE / "pim_raw"),
            cache=True)
        for i, s in enumerate(samples, 1):
            sid = s["sample_id"]
            key = pim_lookup._cache_key(images[sid])
            existed = os.path.exists(pim_lookup._cache_path(key))
            ts = time.perf_counter()
            res = pim_lookup.analyze(images[sid])
            elapsed = round(time.perf_counter() - ts, 5)
            timings["pim_cache_lookup"][sid] = {
                "elapsed_s": elapsed, "cached": existed,
                "result_stats": res.metadata.get("stats") if isinstance(res.metadata, dict) else None}
            print(f"[PIM-cache {i}/{len(samples)}] {sid} cached={existed} {elapsed*1000:.2f}ms", flush=True)
        del pim_lookup
        _release()

    timings["finished_at"] = datetime.now().isoformat(timespec="seconds")
    (out / "expert_timings.json").write_text(
        json.dumps(timings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", out / "expert_timings.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
