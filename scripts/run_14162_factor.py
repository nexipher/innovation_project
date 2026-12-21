#!/usr/bin/env python3
"""§14.162 factor runs for the volatile subset (3 repeats per config).

Configs:
  T   : Transformers original serial baseline (fresh process/load per repeat)
  V1P : vLLM concurrency 1 + Prefix Cache ON (fresh server per repeat)
  V4N : vLLM concurrency 4 + Prefix Cache OFF (fresh server per repeat)
B (vLLM c4 + Prefix Cache ON) is reused from B1/B2/B3.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.perf_profile import GpuSampler  # noqa: E402
from scripts.run_vllm_14160 import (  # noqa: E402
    DEFAULT_MODEL_ID, DEFAULT_REVISION, DEFAULT_VLLM_BIN,
    _vllm_version, parse_server_log_info, scrape_vllm_metrics,
    start_vllm_server, stop_server,
)

EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")
CONFIGS = {
    "T": {"runtime": "transformers_serial", "concurrency": 1, "prefix": False},
    "V1P": {"runtime": "vllm", "concurrency": 1, "prefix": True},
    "V4N": {"runtime": "vllm", "concurrency": 4, "prefix": False},
}


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def run_command(cmd, log_path: Path, master):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    def emit(line):
        lines.append(line)
        master.write(line)
        master.flush()
        print(line, end="", flush=True)
    emit(f"$ {' '.join(str(c) for c in cmd)}\n")
    proc = subprocess.Popen([str(c) for c in cmd], cwd=str(ROOT), env=os.environ.copy(),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        emit(line)
    rc = proc.wait()
    log_path.write_text("".join(lines), encoding="utf-8")
    return rc


def _server_ns(args, concurrency: int, prefix: bool):
    return SimpleNamespace(
        vllm_bin=args.vllm_bin,
        model_id=DEFAULT_MODEL_ID,
        model_revision=DEFAULT_REVISION,
        served_model_name="qwen3-vl-8b",
        port=0,
        max_model_len=args.max_model_len,
        gpu_memory_utilization=args.gpu_memory_utilization,
        max_num_seqs=concurrency,
        max_num_batched_tokens=args.max_num_batched_tokens,
        limit_images=16,
        mm_processor_cache_gb=args.mm_processor_cache_gb,
        enable_prefix_caching=bool(prefix),
        enforce_eager=False,
        kv_cache_dtype="auto",
        server_extra_args=[],
        concurrency=concurrency,
        cuda_visible_devices="0",
        startup_timeout_s=600.0,
        seed=int(args.seed),
    )


def _vllm_cmd(args, exp: Path, manifest: Path, out: Path, arm: str,
              server_url: str, concurrency: int, prefix: bool):
    cmd = [
        sys.executable, str(ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(manifest),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "vllm_http",
        "--concurrency", str(concurrency),
        "--arm", arm,
        "--server-url", server_url,
        "--model-id", DEFAULT_MODEL_ID,
        "--model-revision", DEFAULT_REVISION,
        "--served-model-name", "qwen3-vl-8b",
        "--max-model-len", str(args.max_model_len),
        "--gpu-memory-utilization", str(args.gpu_memory_utilization),
        "--max-num-seqs", str(concurrency),
        "--max-num-batched-tokens", str(args.max_num_batched_tokens),
        "--limit-images", "16",
        "--mm-processor-cache-gb", str(args.mm_processor_cache_gb),
        "--seed", str(int(args.seed)),
        "--log-submit-events",
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(exp / "expert_cache/probe_cache.json"),
    ]
    cmd.append("--enable-prefix-caching" if prefix else "--no-enable-prefix-caching")
    return cmd


def _transformers_cmd(args, exp: Path, manifest: Path, out: Path, arm: str):
    return [
        sys.executable, str(ROOT / "scripts/run_perf_14156.py"),
        "--samples", str(manifest),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "baseline",
        "--release-mode", "per_sample",
        "--concurrency", "1",
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(exp / "expert_cache/probe_cache.json"),
        "--arm", arm,
    ]


def _round_done(out: Path, n_samples: int):
    gm = out / "group_meta.json"
    rec = out / "records.json"
    if not gm.exists() or not rec.exists():
        return False
    try:
        m = json.loads(gm.read_text())
        rs = json.loads(rec.read_text())
        return m.get("status") == "completed" and len(rs) == n_samples
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=Path, default=EXP)
    ap.add_argument("--manifest", type=Path, default=None)
    ap.add_argument("--rounds", default="T1,T2,T3,V1P1,V1P2,V1P3,V4N1,V4N2,V4N3")
    ap.add_argument("--gpu-memory-utilization", type=float, default=0.78)
    ap.add_argument("--max-model-len", type=int, default=65536)
    ap.add_argument("--max-num-batched-tokens", type=int, default=8192)
    ap.add_argument("--mm-processor-cache-gb", type=float, default=4.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--vllm-bin", default=DEFAULT_VLLM_BIN)
    args = ap.parse_args()
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    exp = args.exp.resolve()
    manifest = (args.manifest or (exp / "factor/volatile_manifest.json")).resolve()
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    samples = payload["samples"]
    expected_ids = [s["sample_id"] for s in samples]
    factor = exp / "factor"
    factor.mkdir(parents=True, exist_ok=True)
    logs = factor / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    progress_path = logs / "run_progress_14162_factor.json"
    progress = {
        "schema": "inference_accel_162_factor_progress/1",
        "started_at": _now(), "manifest": str(manifest),
        "samples_n": len(samples), "rounds_requested": args.rounds.split(","),
        "rounds": [], "status": "running",
    }
    _write_json(progress_path, progress)
    master_path = logs / "factor_master.log"
    try:
        with master_path.open("a", encoding="utf-8") as master:
            for rd in [x.strip() for x in args.rounds.split(",") if x.strip()]:
                cfg_key = None
                for k in CONFIGS:
                    if rd.startswith(k):
                        cfg_key = k
                        break
                if cfg_key is None:
                    raise SystemExit(f"unknown round/config: {rd}")
                cfg = CONFIGS[cfg_key]
                out = factor / rd
                if _round_done(out, len(samples)):
                    print(f"[skip] {rd} already complete")
                    progress["rounds"].append({"round": rd, "skipped": True, "ok": True})
                    _write_json(progress_path, progress)
                    continue
                out.mkdir(parents=True, exist_ok=True)
                started_at = _now()
                t_start = time.perf_counter()
                active_server = None
                sampler = None
                try:
                    if cfg["runtime"] == "vllm":
                        sampler = GpuSampler(0.25)
                        sampler.start()
                        ns = _server_ns(args, cfg["concurrency"], cfg["prefix"])
                        base_url, proc, log_path, server_cmd = start_vllm_server(ns, out)
                        active_server = proc
                        cold_s = round(time.perf_counter() - t_start, 3)
                        log_info = parse_server_log_info(log_path)
                        vllm_ver = _vllm_version(args.vllm_bin)
                        metrics_start = scrape_vllm_metrics(
                            base_url, out / "server_metrics_group_start.txt")
                        t_service0 = time.perf_counter()
                        cmd = _vllm_cmd(args, exp, manifest, out, f"14162_{rd}",
                                        base_url, cfg["concurrency"], cfg["prefix"])
                        (logs / f"{rd}.cmd.json").write_text(json.dumps({
                            "round": rd, "config": cfg, "cmd": cmd,
                            "started_at": started_at, "seed": args.seed,
                        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                        t_batch0 = time.perf_counter()
                        rc = run_command(cmd, logs / f"{rd}.log", master)
                        batch_elapsed = round(time.perf_counter() - t_batch0, 3)
                        t_service1 = time.perf_counter()
                        service_wall = round(t_service1 - t_service0, 3)
                        total_wall = round(t_service1 - t_start, 3)
                        try:
                            gpu_summary = sampler.stop()
                        except Exception:  # noqa: BLE001
                            gpu_summary = {}
                        try:
                            metrics_end = scrape_vllm_metrics(
                                base_url, out / "server_metrics_group_end.txt")
                        except Exception as exc:  # noqa: BLE001
                            metrics_end = {"available": False, "error": str(exc)}
                        stop_server(proc)
                        active_server = None
                        timing = {
                            "cold_start_s": cold_s, "service_wall_s": service_wall,
                            "total_wall_s": total_wall, "batch_elapsed_s": batch_elapsed,
                        }
                        extra_meta = {
                            "server_url": base_url, "server_cmd": server_cmd,
                            "vllm_version": vllm_ver, "server_log_info": log_info,
                            "gpu_summary_full_round": gpu_summary,
                            "server_metrics_before": metrics_start,
                            "server_metrics_after": metrics_end,
                        }
                    else:
                        cmd = _transformers_cmd(args, exp, manifest, out, f"14162_{rd}")
                        (logs / f"{rd}.cmd.json").write_text(json.dumps({
                            "round": rd, "config": cfg, "cmd": cmd,
                            "started_at": started_at,
                        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                        t_batch0 = time.perf_counter()
                        rc = run_command(cmd, logs / f"{rd}.log", master)
                        batch_elapsed = round(time.perf_counter() - t_batch0, 3)
                        total_wall = round(time.perf_counter() - t_start, 3)
                        timing = {
                            "cold_start_s": None, "service_wall_s": None,
                            "total_wall_s": total_wall, "batch_elapsed_s": batch_elapsed,
                        }
                        extra_meta = {}
                    rec_path = out / "records.json"
                    fail_path = out / "failures.json"
                    recs = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else []
                    fails = json.loads(fail_path.read_text(encoding="utf-8")) if fail_path.exists() else []
                    run_meta = (json.loads((out / "run_meta.json").read_text(encoding="utf-8"))
                                if (out / "run_meta.json").exists() else {})
                    got_ids = [r.get("sample_id") for r in recs]
                    ok = (rc == 0 and len(recs) == len(samples) and len(fails) == 0
                          and got_ids == expected_ids)
                    entry = {
                        "round": rd, "config": cfg_key, "runtime": cfg["runtime"],
                        "concurrency": cfg["concurrency"], "prefix": cfg["prefix"],
                        "out": str(out.relative_to(ROOT)), "started_at": started_at,
                        "finished_at": _now(), "returncode": rc,
                        "n_records": len(recs), "n_failures": len(fails),
                        "failures": fails[:5], "ok": ok,
                        "run_wall_s": run_meta.get("wall_elapsed_s"), **timing,
                    }
                    round_meta = {
                        "schema": "inference_accel_162_round_meta/1",
                        "round": rd, "status": "completed" if ok else "failed",
                        "manifest": str(manifest), "samples_n": len(samples),
                        "config": cfg_key, "runtime": cfg["runtime"],
                        "seed": int(args.seed) if cfg["runtime"] == "vllm" else None,
                        "concurrency": int(cfg["concurrency"]),
                        "enable_prefix_caching": bool(cfg["prefix"]),
                        "gpu_memory_utilization": args.gpu_memory_utilization,
                        "max_model_len": args.max_model_len,
                        "max_num_batched_tokens": args.max_num_batched_tokens,
                        "mm_processor_cache_gb": args.mm_processor_cache_gb,
                        **timing, **extra_meta, "entry": entry,
                    }
                    _write_json(out / "group_meta.json", round_meta)
                    progress["rounds"].append(entry)
                    progress["updated_at"] = _now()
                    _write_json(progress_path, progress)
                    if not ok:
                        progress["status"] = "stopped_on_failure"
                        progress["stop_reason"] = (
                            f"round {rd} rc={rc} records={len(recs)}/{len(samples)} "
                            f"failures={len(fails)} order_ok={got_ids == expected_ids}")
                        _write_json(progress_path, progress)
                        msg = f"\n[STOP] {progress['stop_reason']}\n"
                        master.write(msg); master.flush(); print(msg, flush=True)
                        return 2
                except Exception as exc:  # noqa: BLE001
                    progress["status"] = "stopped_on_failure"
                    progress["stop_reason"] = f"round {rd} error: {type(exc).__name__}: {exc}"
                    progress["updated_at"] = _now()
                    _write_json(progress_path, progress)
                    msg = f"\n[STOP] {progress['stop_reason']}\n"
                    master.write(msg); master.flush(); print(msg, flush=True)
                    return 2
                finally:
                    if active_server is not None:
                        try:
                            stop_server(active_server)
                        except Exception:  # noqa: BLE001
                            pass
                    if sampler is not None:
                        try:
                            sampler.stop()
                        except Exception:  # noqa: BLE001
                            pass
            progress["status"] = "completed"
            progress["finished_at"] = _now()
            _write_json(progress_path, progress)
            master.write(f"\n[ALL DONE] {progress['finished_at']}\n")
            master.flush()
        print("factor runs completed")
        return 0
    finally:
        pass


if __name__ == "__main__":
    raise SystemExit(main())
