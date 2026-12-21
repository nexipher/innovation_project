#!/usr/bin/env python3
"""§14.163 representative real-inference validation (A serial, B vLLM c4)."""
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

EXP = ROOT / "sft_data/inference_acceleration_14163_20261221"
BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _run(cmd, log_path: Path):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    with log_path.open("w", encoding="utf-8") as fh:
        fh.write(f"# started_at={_now()}\n$ {' '.join(str(c) for c in cmd)}\n")
        fh.flush()
        proc = subprocess.Popen([str(c) for c in cmd], cwd=str(ROOT),
                                env=os.environ.copy(),
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
        assert proc.stdout is not None
        for line in proc.stdout:
            fh.write(line)
            fh.flush()
            print(line, end="", flush=True)
        rc = proc.wait()
        fh.write(f"\n# finished_at={_now()} rc={rc} wall_s={round(time.perf_counter()-t0,3)}\n")
    return rc, round(time.perf_counter() - t0, 3)


def _batch_cmd(args, samples_path: Path, out: Path, arm: str,
               server_url: str):
    cmd = [
        sys.executable, str(ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(samples_path),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "vllm_http",
        "--concurrency", str(args.concurrency),
        "--arm", arm,
        "--server-url", server_url,
        "--model-id", DEFAULT_MODEL_ID,
        "--model-revision", DEFAULT_REVISION,
        "--served-model-name", "qwen3-vl-8b",
        "--max-model-len", str(args.max_model_len),
        "--gpu-memory-utilization", str(args.gpu_memory_utilization),
        "--max-num-seqs", str(args.concurrency),
        "--max-num-batched-tokens", str(args.max_num_batched_tokens),
        "--limit-images", "16",
        "--mm-processor-cache-gb", str(args.mm_processor_cache_gb),
        "--seed", str(int(args.seed)),
        "--log-submit-events",
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(EXP / "expert_cache/probe_cache.json"),
        "--enable-prefix-caching",
    ]
    return cmd


def _server_ns(args):
    return SimpleNamespace(
        vllm_bin=args.vllm_bin,
        model_id=DEFAULT_MODEL_ID,
        model_revision=DEFAULT_REVISION,
        served_model_name="qwen3-vl-8b",
        port=0,
        max_model_len=args.max_model_len,
        gpu_memory_utilization=args.gpu_memory_utilization,
        max_num_seqs=args.concurrency,
        max_num_batched_tokens=args.max_num_batched_tokens,
        limit_images=16,
        mm_processor_cache_gb=args.mm_processor_cache_gb,
        enable_prefix_caching=True,
        enforce_eager=False,
        kv_cache_dtype="auto",
        server_extra_args=[],
        concurrency=args.concurrency,
        cuda_visible_devices="0",
        startup_timeout_s=600.0,
        seed=int(args.seed),
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["A", "B", "all"], required=True)
    ap.add_argument("--manifest", type=Path,
                    default=EXP / "validation_manifest.json")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--gpu-memory-utilization", type=float, default=0.78)
    ap.add_argument("--max-model-len", type=int, default=65536)
    ap.add_argument("--max-num-batched-tokens", type=int, default=8192)
    ap.add_argument("--mm-processor-cache-gb", type=float, default=4.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--vllm-bin", default=DEFAULT_VLLM_BIN)
    args = ap.parse_args()
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    manifest = args.manifest.resolve()
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    samples = payload["samples"]
    logs = EXP / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    progress_path = logs / "run_progress_14163.json"
    progress = (_write_json(progress_path, {
        "schema": "inference_accel_163_progress/1",
        "started_at": _now(), "manifest": str(manifest),
        "samples_n": len(samples), "stages": {},
    }) or json.loads(progress_path.read_text(encoding="utf-8")))
    stages = ["A_serial", "B_vllm_c4_pc_on"] if args.stage == "all" else (
        ["A_serial"] if args.stage == "A" else ["B_vllm_c4_pc_on"])
    for stage in stages:
        out = EXP / stage
        out.mkdir(parents=True, exist_ok=True)
        if progress["stages"].get(stage, {}).get("ok") and (out / "records.json").exists():
            print(f"[skip completed] {stage}")
            continue
        started = _now()
        t0 = time.perf_counter()
        entry = {"stage": stage, "started_at": started, "status": "running",
                 "manifest": str(manifest), "samples_n": len(samples)}
        progress["stages"][stage] = entry
        _write_json(progress_path, progress)
        if stage == "A_serial":
            arm = "14163_A_serial"
            cmd = [
                sys.executable, str(ROOT / "scripts/run_perf_14156.py"),
                "--samples", str(manifest),
                "--out", str(out),
                "--mode", "deep",
                "--runtime", "baseline",
                "--release-mode", "per_sample",
                "--concurrency", "1",
                "--cache-dir", str(BASELINE_CACHE),
                "--probe-cache", str(EXP / "expert_cache/probe_cache.json"),
                "--arm", arm,
            ]
            (logs / "A.cmd.json").write_text(json.dumps({
                "stage": stage, "started_at": started, "cmd": cmd,
                "max_new_tokens_investigation": 2048,
                "max_new_tokens_synthesis": 1024,
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            rc, wall = _run(cmd, logs / "A.log")
            entry.update({"returncode": rc, "wall_s": wall,
                          "finished_at": _now()})
        else:
            arm = "14163_B_vllm_c4_pc_on"
            ns = _server_ns(args)
            sampler = GpuSampler(0.25)
            sampler.start()
            base_url = None
            proc = None
            try:
                t_start_perf = time.perf_counter()
                base_url, proc, log_path, server_cmd = start_vllm_server(ns, out)
                cold_s = round(time.perf_counter() - t_start_perf, 3)
                log_info = parse_server_log_info(log_path)
                vllm_ver = _vllm_version(args.vllm_bin)
                metrics_start = scrape_vllm_metrics(
                    base_url, out / "server_metrics_group_start.txt")
                cmd = _batch_cmd(args, manifest, out, arm, base_url)
                (logs / "B.cmd.json").write_text(json.dumps({
                    "stage": stage, "started_at": _now(), "cmd": cmd,
                    "seed": args.seed, "concurrency": args.concurrency,
                    "enable_prefix_caching": True,
                    "cold_start_s": cold_s,
                    "max_new_tokens_investigation": 2048,
                    "max_new_tokens_synthesis": 1024,
                    "server_cmd": server_cmd,
                }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                t_batch = time.perf_counter()
                rc, wall = _run(cmd, logs / "B.log")
                service_wall = round(time.perf_counter() - t_batch + cold_s, 3)
                total_wall = round(time.perf_counter() - t_start_perf, 3)
                gpu_summary = sampler.stop()
                metrics_end = scrape_vllm_metrics(
                    base_url, out / "server_metrics_group_end.txt")
                stop_server(proc)
                proc = None
                _write_json(out / "group_meta.json", {
                    "schema": "inference_accel_163_b_group_meta/1",
                    "stage": stage, "started_at": started,
                    "finished_at": _now(), "arm": arm,
                    "manifest": str(manifest), "samples_n": len(samples),
                    "seed": args.seed, "concurrency": args.concurrency,
                    "enable_prefix_caching": True,
                    "gpu_memory_utilization": args.gpu_memory_utilization,
                    "max_model_len": args.max_model_len,
                    "max_num_batched_tokens": args.max_num_batched_tokens,
                    "mm_processor_cache_gb": args.mm_processor_cache_gb,
                    "max_new_tokens_investigation": 2048,
                    "max_new_tokens_synthesis": 1024,
                    "cold_start_s": cold_s, "service_wall_s": service_wall,
                    "total_wall_s": total_wall,
                    "server_url": base_url, "server_cmd": server_cmd,
                    "vllm_version": vllm_ver, "server_log_info": log_info,
                    "gpu_summary_full_round": gpu_summary,
                    "server_metrics_group_start": metrics_start,
                    "server_metrics_group_end": metrics_end,
                })
                entry.update({"returncode": rc, "wall_s": wall,
                              "batch_elapsed_s": wall,
                              "cold_start_s": cold_s,
                              "service_wall_s": service_wall,
                              "total_wall_s": total_wall,
                              "finished_at": _now()})
            except Exception as exc:  # noqa: BLE001
                try:
                    sampler.stop()
                except Exception:  # noqa: BLE001
                    pass
                if proc is not None:
                    stop_server(proc)
                entry.update({"status": "failed", "error": f"{type(exc).__name__}: {exc}",
                              "finished_at": _now(), "wall_s": round(time.perf_counter()-t0, 3)})
                progress["stages"][stage] = entry
                _write_json(progress_path, progress)
                print(f"[FAIL] {stage}: {entry['error']}")
                return 2
        recs_path = out / "records.json"
        recs = json.loads(recs_path.read_text(encoding="utf-8")) if recs_path.exists() else []
        fails_path = out / "failures.json"
        fails = json.loads(fails_path.read_text(encoding="utf-8")) if fails_path.exists() else []
        expected_ids = [s["sample_id"] for s in samples]
        got_ids = [r.get("sample_id") for r in recs]
        ok = (entry.get("returncode") == 0 and len(recs) == len(samples)
              and len(fails) == 0 and got_ids == expected_ids)
        entry.update({"n_records": len(recs), "n_failures": len(fails),
                      "ok": ok, "status": "completed" if ok else "failed"})
        progress["stages"][stage] = entry
        progress["updated_at"] = _now()
        _write_json(progress_path, progress)
        if not ok:
            print(f"[FAIL] {stage}: rc={entry.get('returncode')} recs={len(recs)}/{len(samples)} fails={len(fails)}")
            return 2
        print(f"[DONE] {stage}: {len(recs)}/{len(samples)} ok wall={entry.get('wall_s')}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
