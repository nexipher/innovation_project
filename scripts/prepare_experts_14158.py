#!/usr/bin/env python3
"""§14.158: prepare and verify the shared expert evidence cache for the
60-image fast serial-vs-c6 comparison.

- TruFor/PIM: verify all 60 images hit the existing baseline60 cache; if any
  key is missing, run the real expert for only those images so the shared cache
  is complete before A/B start (existing cached files remain untouched on hit).
- PROBE: the main runtime has no on-disk PROBE cache; run real PROBE once on
  all 60 images on the current GPU and write a complete probe_cache.json for
  both A and B to consume via --probe-cache.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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
OLD_PROBE_CACHE = ROOT / "sft_data/inference_acceleration_14157_20261220/expert_measurements/probe_cache.json"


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


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14158_20261220/samples_60.json")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14158_20261220/expert_cache")
    parser.add_argument("--cache-dir", type=Path, default=BASELINE_CACHE)
    parser.add_argument("--skip-probe", action="store_true",
                        help="only verify TruFor/PIM cache coverage")
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("set FORENSIC_ALLOW_GPU=1")
    _setup_env()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    samples = json.loads(args.samples.read_text(encoding="utf-8"))["samples"]
    started_at = datetime.now().isoformat(timespec="seconds")
    cache_dir = args.cache_dir.resolve()
    report = {
        "schema": "inference_accel_expert_cache_prepare_14158/1",
        "started_at": started_at,
        "samples": str(args.samples.resolve()),
        "samples_n": len(samples),
        "samples_sha256": _sha256(args.samples.resolve()),
        "baseline_cache": str(cache_dir),
        "env": perf_env_info(),
    }

    images = {}
    for s in samples:
        sid = s["sample_id"]
        path = Path(s["path"])
        if not path.is_absolute():
            path = ROOT / path
        img = cv2.imread(str(path))
        if img is None:
            raise SystemExit(f"cannot read image for {sid}: {path}")
        images[sid] = img

    # ---- TruFor / PIM cache coverage (and fill only missing keys) ----
    from experts.trufor import TruForExpert
    from experts.pim import PIMExpert
    tf = TruForExpert(device="cuda", results_dir=str(cache_dir / "trufor_raw"), cache=True)
    pim = PIMExpert(device="cuda", results_dir=str(cache_dir / "pim_raw"), cache=True)
    miss_tf, miss_pim = [], []
    key_map = {}
    for s in samples:
        sid = s["sample_id"]
        kt = tf.cache_key(images[sid])
        kp = pim._cache_key(images[sid])
        key_map[sid] = {"trufor": kt, "pim": kp}
        if not os.path.exists(tf.result_path(kt)):
            miss_tf.append((sid, kt))
        if not os.path.exists(pim._cache_path(kp)):
            miss_pim.append((sid, kp))
    report["trufor_cache_checked_n"] = len(samples)
    report["pim_cache_checked_n"] = len(samples)
    report["trufor_missing"] = [{"sample_id": s, "key": k} for s, k in miss_tf]
    report["pim_missing"] = [{"sample_id": s, "key": k} for s, k in miss_pim]
    filled_tf, filled_pim = [], []
    for sid, _key in miss_tf:
        t0 = time.perf_counter()
        res = tf.analyze(images[sid])
        filled_tf.append({"sample_id": sid, "elapsed_s": round(time.perf_counter() - t0, 3),
                          "score": float(res.raw_metric), "support": res.support})
    for sid, _key in miss_pim:
        t0 = time.perf_counter()
        res = pim.analyze(images[sid])
        filled_pim.append({"sample_id": sid, "elapsed_s": round(time.perf_counter() - t0, 3),
                           "stats": res.metadata.get("stats") if isinstance(res.metadata, dict) else None})
    report["trufor_filled"] = filled_tf
    report["pim_filled"] = filled_pim
    report["trufor_cache_hits_n"] = len(samples) - len(miss_tf) + len(filled_tf)
    report["pim_cache_hits_n"] = len(samples) - len(miss_pim) + len(filled_pim)
    report["cache_keys"] = key_map
    del tf, pim
    torch.cuda.empty_cache()

    # ---- PROBE complete real measurement cache ----
    if not args.skip_probe:
        from experts.probe_dino import ProbeDinoExpert
        probe_cache = {}
        probe_timings = {}
        sampler = GpuSampler(0.25)
        sampler.start()
        torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        probe = ProbeDinoExpert()
        for i, s in enumerate(samples, 1):
            sid = s["sample_id"]
            ts = time.perf_counter()
            res = probe.analyze(images[sid])
            elapsed = round(time.perf_counter() - ts, 4)
            probe_cache[sid] = _result_dict(res)
            probe_timings[sid] = {
                "elapsed_s": elapsed,
                "score": float(res.raw_metric),
                "support": res.support,
                "first_sample_loaded_model": i == 1,
            }
            print(f"[PROBE {i}/{len(samples)}] {sid} score={res.raw_metric} {elapsed:.3f}s",
                  flush=True)
        report["probe_timing_summary"] = {
            "first_call_with_load_s": round(time.perf_counter() - t0, 3),
            "total_s": round(sum(v["elapsed_s"] for v in probe_timings.values()), 4),
            "warm_mean_excl_first_s": round(
                sum(v["elapsed_s"] for k, v in probe_timings.items()
                    if k != samples[0]["sample_id"]) / max(1, len(samples) - 1), 4),
            "peak_vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 3),
        }
        report["probe_gpu_samples"] = sampler.stop()
        report["probe_timings"] = probe_timings
        probe_path = out / "probe_cache.json"
        probe_path.write_text(json.dumps(probe_cache, ensure_ascii=False) + "\n",
                              encoding="utf-8")
        report["probe_cache"] = str(probe_path)
        report["probe_cache_n"] = len(probe_cache)
        report["probe_cache_sha256"] = _sha256(probe_path)
        # Optional comparison against the §14.157 48GB fresh 12-image cache.
        if OLD_PROBE_CACHE.exists():
            old = json.loads(OLD_PROBE_CACHE.read_text(encoding="utf-8"))
            shared = [sid for sid in probe_cache if sid in old]
            diffs = []
            for sid in shared:
                a = probe_cache[sid]
                b = old[sid]
                try:
                    diffs.append(abs(float(a.get("raw_metric")) - float(b.get("raw_metric"))))
                except Exception:  # noqa: BLE001
                    pass
            report["probe_overlap_with_14157"] = {
                "n_overlap": len(shared),
                "max_abs_score_diff": round(max(diffs), 8) if diffs else None,
                "mean_abs_score_diff": round(sum(diffs) / len(diffs), 8) if diffs else None,
            }
        del probe
        torch.cuda.empty_cache()

    report["finished_at"] = datetime.now().isoformat(timespec="seconds")
    report_path = out / "expert_cache_prepare.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8")
    print(f"trufor_cache={report['trufor_cache_hits_n']}/{len(samples)} "
          f"pim_cache={report['pim_cache_hits_n']}/{len(samples)} "
          f"probe_cache={report.get('probe_cache_n', 'skipped')}")
    print("wrote", report_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
