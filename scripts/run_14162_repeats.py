#!/usr/bin/env python3
"""§14.162: repeat vLLM concurrency-4 + prefix-cache B configuration 3 times.

Each repeat (B1/B2/B3) starts a fresh vLLM server with identical configuration
(seed 0, concurrency 4, prefix cache on, gpu util 0.78, max_model_len 65536,
max_num_batched_tokens 8192, mm processor cache 4GB), runs the fixed diagnostic
manifest in original order, records cold-start/service/total timings and client
request-submission events, and stops the server. On any failure it preserves
progress and stops subsequent repeats.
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


def _server_ns(args, concurrency: int):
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
        enable_prefix_caching=bool(args.enable_prefix_caching),
        enforce_eager=False,
        kv_cache_dtype="auto",
        server_extra_args=[],
        concurrency=concurrency,
        cuda_visible_devices="0",
        startup_timeout_s=600.0,
        seed=int(args.seed),
    )


def _batch_cmd(args, exp: Path, samples_path: Path, out: Path, arm: str,
               server_url: str, concurrency: int):
    cmd = [
        sys.executable, str(ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(samples_path),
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
    cmd.append("--enable-prefix-caching" if args.enable_prefix_caching else "--no-enable-prefix-caching")
    return cmd


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP)
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--rounds", default="B1,B2,B3")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--enable-prefix-caching", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.78)
    parser.add_argument("--max-model-len", type=int, default=65536)
    parser.add_argument("--max-num-batched-tokens", type=int, default=8192)
    parser.add_argument("--mm-processor-cache-gb", type=float, default=4.0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--vllm-bin", default=DEFAULT_VLLM_BIN)
    args = parser.parse_args()
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    exp = args.exp.resolve()
    manifest = (args.manifest or (exp / "diagnostic_manifest.json")).resolve()
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    samples = payload["samples"]
    rounds = [x.strip() for x in args.rounds.split(",") if x.strip()]
    logs = exp / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    progress_path = logs / "run_progress_14162_repeats.json"
    progress = {
        "schema": "inference_accel_162_repeats_progress/1",
        "started_at": _now(), "manifest": str(manifest),
        "samples_n": len(samples), "rounds_requested": rounds,
        "rounds": [], "status": "running",
    }
    _write_json(progress_path, progress)
    master_path = logs / "repeats_master.log"
    try:
        with master_path.open("a", encoding="utf-8") as master:
            for rd in rounds:
                out = exp / rd
                out.mkdir(parents=True, exist_ok=True)
                ns = _server_ns(args, args.concurrency)
                sampler = GpuSampler(0.25)
                sampler.start()
                t_start_perf = time.perf_counter()
                started_at = _now()
                try:
                    base_url, proc, log_path, server_cmd = start_vllm_server(ns, out)
                except Exception as exc:  # noqa: BLE001
                    try:
                        sampler.stop()
                    except Exception:  # noqa: BLE001
                        pass
                    progress["status"] = "stopped_on_failure"
                    progress["stop_reason"] = f"round {rd} server_start_failed: {type(exc).__name__}: {exc}"
                    _write_json(progress_path, progress)
                    msg = f"\n[STOP] {progress['stop_reason']}\n"
                    master.write(msg); master.flush(); print(msg, flush=True)
                    return 2
                cold_s = round(time.perf_counter() - t_start_perf, 3)
                log_info = parse_server_log_info(log_path)
                vllm_ver = _vllm_version(args.vllm_bin)
                metrics_start = scrape_vllm_metrics(base_url, out / "server_metrics_group_start.txt")
                t_service0 = time.perf_counter()
                cmd = _batch_cmd(args, exp, manifest, out, f"14162_{rd}",
                                 base_url, args.concurrency)
                (logs / f"{rd}.cmd.json").write_text(json.dumps({
                    "round": rd, "cmd": cmd, "started_at": _now(),
                    "seed": args.seed, "concurrency": args.concurrency,
                    "enable_prefix_caching": bool(args.enable_prefix_caching),
                }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                t_batch0 = time.perf_counter()
                rc = run_command(cmd, logs / f"{rd}.log", master)
                batch_elapsed = round(time.perf_counter() - t_batch0, 3)
                t_service1 = time.perf_counter()
                service_wall = round(t_service1 - t_service0, 3)
                total_wall = round(t_service1 - t_start_perf, 3)
                try:
                    gpu_summary = sampler.stop()
                except Exception:  # noqa: BLE001
                    gpu_summary = {}
                try:
                    metrics_end = scrape_vllm_metrics(base_url, out / "server_metrics_group_end.txt")
                except Exception as exc:  # noqa: BLE001
                    metrics_end = {"available": False, "error": str(exc)}
                stop_server(proc)
                rec_path = out / "records.json"
                fail_path = out / "failures.json"
                recs = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else []
                fails = json.loads(fail_path.read_text(encoding="utf-8")) if fail_path.exists() else []
                meta = json.loads((out / "run_meta.json").read_text(encoding="utf-8")) if (out / "run_meta.json").exists() else {}
                expected_ids = [s["sample_id"] for s in samples]
                got_ids = [r.get("sample_id") for r in recs]
                ok = (rc == 0 and len(recs) == len(samples) and len(fails) == 0
                      and got_ids == expected_ids)
                entry = {
                    "round": rd, "out": str(out.relative_to(ROOT)),
                    "started_at": started_at, "finished_at": _now(),
                    "cold_start_s": cold_s, "batch_elapsed_s": batch_elapsed,
                    "service_wall_s": service_wall, "total_wall_s": total_wall,
                    "returncode": rc, "n_records": len(recs), "n_failures": len(fails),
                    "failures": fails[:5], "ok": ok,
                    "run_wall_s": meta.get("wall_elapsed_s"),
                }
                round_meta = {
                    "schema": "inference_accel_162_round_meta/1",
                    "round": rd, "status": "completed" if ok else "failed",
                    "manifest": str(manifest), "samples_n": len(samples),
                    "seed": int(args.seed), "concurrency": int(args.concurrency),
                    "enable_prefix_caching": bool(args.enable_prefix_caching),
                    "gpu_memory_utilization": args.gpu_memory_utilization,
                    "max_model_len": args.max_model_len,
                    "max_num_batched_tokens": args.max_num_batched_tokens,
                    "mm_processor_cache_gb": args.mm_processor_cache_gb,
                    "cold_start_s": cold_s, "service_wall_s": service_wall,
                    "total_wall_s": total_wall, "batch_elapsed_s": batch_elapsed,
                    "server_url": base_url, "server_cmd": server_cmd,
                    "vllm_version": vllm_ver, "server_log_info": log_info,
                    "gpu_summary_full_round": gpu_summary,
                    "server_metrics_before": metrics_start,
                    "server_metrics_after": metrics_end,
                    "entry": entry,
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
            progress["status"] = "completed"
            progress["finished_at"] = _now()
            _write_json(progress_path, progress)
            master.write(f"\n[ALL DONE] {progress['finished_at']}\n")
            master.flush()
        print(f"repeats completed: {rounds}")
        return 0
    finally:
        pass


if __name__ == "__main__":
    raise SystemExit(main())
