#!/usr/bin/env python3
"""§14.161: run A1 -> A2 -> B1 -> B2 -> C1 -> C2 on the 48GB RTX 4090.

A = Transformers baseline serial (fresh 60-image run, two 30-image batches).
B = vLLM concurrency 4 + prefix cache; one continuous vLLM service across B1/B2.
C = vLLM concurrency 6 + prefix cache; one continuous vLLM service across C1/C2.
After every batch, write phase statistics via analyze_accel_14161.py and
continue automatically only when the batch has 30/30 records and 0 failures.
On failure/OOM/service error, preserve completed progress, stop the active vLLM
server and stop subsequent batches.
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

EXP = ROOT / "sft_data/inference_acceleration_14161_20261220"
BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")

PHASES = [
    ("A1", "A", "A_serial/batch1", "samples_batch1.json"),
    ("A2", "A", "A_serial/batch2", "samples_batch2.json"),
    ("B1", "B", "B_vllm_c4/batch1", "samples_batch1.json"),
    ("B2", "B", "B_vllm_c4/batch2", "samples_batch2.json"),
    ("C1", "C", "C_vllm_c6/batch1", "samples_batch1.json"),
    ("C2", "C", "C_vllm_c6/batch2", "samples_batch2.json"),
]
GROUP_DIRS = {"A": "A_serial", "B": "B_vllm_c4", "C": "C_vllm_c6"}
GROUP_CONCURRENCY = {"B": 4, "C": 6}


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
    proc = subprocess.Popen(
        [str(c) for c in cmd], cwd=str(ROOT), env=os.environ.copy(),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        emit(line)
    rc = proc.wait()
    log_path.write_text("".join(lines), encoding="utf-8")
    return rc


def _load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _server_namespace(concurrency: int):
    return SimpleNamespace(
        vllm_bin=DEFAULT_VLLM_BIN,
        model_id=DEFAULT_MODEL_ID,
        model_revision=DEFAULT_REVISION,
        served_model_name="qwen3-vl-8b",
        port=0,
        max_model_len=65536,
        gpu_memory_utilization=0.78,
        max_num_seqs=concurrency,
        max_num_batched_tokens=8192,
        limit_images=16,
        mm_processor_cache_gb=4.0,
        enable_prefix_caching=True,
        enforce_eager=False,
        kv_cache_dtype="auto",
        server_extra_args=[],
        concurrency=concurrency,
        cuda_visible_devices="0",
        startup_timeout_s=600.0,
    )


def _vllm_batch_cmd(exp: Path, samples_file: str, out: Path, group: str,
                    phase: str, server_url: str):
    c = GROUP_CONCURRENCY[group]
    group_label = GROUP_DIRS[group]
    return [
        sys.executable, str(ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(exp / samples_file),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "vllm_http",
        "--concurrency", str(c),
        "--arm", f"14161_{phase}_{group_label}",
        "--server-url", server_url,
        "--model-id", DEFAULT_MODEL_ID,
        "--model-revision", DEFAULT_REVISION,
        "--served-model-name", "qwen3-vl-8b",
        "--max-model-len", "65536",
        "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", str(c),
        "--max-num-batched-tokens", "8192",
        "--limit-images", "16",
        "--mm-processor-cache-gb", "4.0",
        "--enable-prefix-caching",
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(exp / "expert_cache/probe_cache.json"),
    ]


def _baseline_batch_cmd(exp: Path, samples_file: str, out: Path, phase: str):
    return [
        sys.executable, str(ROOT / "scripts/run_perf_14156.py"),
        "--samples", str(exp / samples_file),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "baseline",
        "--release-mode", "per_sample",
        "--concurrency", "1",
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(exp / "expert_cache/probe_cache.json"),
        "--arm", f"14161_{phase}_A_serial",
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP)
    parser.add_argument("--phases", default="A1,A2,B1,B2,C1,C2")
    args = parser.parse_args()
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    exp = args.exp.resolve()
    selected = [p.strip() for p in args.phases.split(",") if p.strip()]
    phase_defs = [p for p in PHASES if p[0] in selected]
    if [p[0] for p in phase_defs] != selected:
        raise SystemExit(f"unknown or out-of-order phases: {selected}")
    probe_cache = exp / "expert_cache/probe_cache.json"
    if not probe_cache.exists():
        raise SystemExit(f"missing probe cache: {probe_cache}")
    logs = exp / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    progress_path = logs / "run_progress_14161.json"
    progress = {
        "schema": "inference_accel_161_progress/1",
        "started_at": _now(),
        "phases_requested": selected,
        "phases": [],
        "groups": {},
        "status": "running",
    }
    _write_json(progress_path, progress)
    master_path = logs / "master.log"
    active = {}
    try:
        with master_path.open("a", encoding="utf-8") as master:
            for phase, group, rel_out, samples_file in phase_defs:
                out = exp / rel_out
                out.mkdir(parents=True, exist_ok=True)
                server_url = None
                if group == "A":
                    cmd = _baseline_batch_cmd(exp, samples_file, out, phase)
                else:
                    if group not in active:
                        gdir = exp / GROUP_DIRS[group]
                        gdir.mkdir(parents=True, exist_ok=True)
                        ns = _server_namespace(GROUP_CONCURRENCY[group])
                        sampler = GpuSampler(0.25)
                        sampler.start()
                        server_start_perf = time.perf_counter()
                        server_started_at = _now()
                        try:
                            base_url, proc, log_path, server_cmd = start_vllm_server(ns, gdir)
                        except Exception as exc:  # noqa: BLE001
                            gpu_summary = sampler.stop()
                            failure = {"phase": phase, "group": group,
                                       "error": f"server_start_failed: {type(exc).__name__}: {exc}",
                                       "timestamp": _now()}
                            progress["status"] = "stopped_on_failure"
                            progress["stop_reason"] = failure["error"]
                            progress["phases"].append(failure)
                            _write_json(progress_path, progress)
                            msg = f"\n[STOP] {failure['error']}\n"
                            master.write(msg); master.flush(); print(msg, flush=True)
                            return 2
                        cold_s = round(time.perf_counter() - server_start_perf, 3)
                        log_info = parse_server_log_info(log_path)
                        vllm_ver = _vllm_version(ns.vllm_bin)
                        metrics_start = scrape_vllm_metrics(base_url, gdir / "server_metrics_group_start.txt")
                        active[group] = {
                            "group": group, "dir": str(gdir), "concurrency": GROUP_CONCURRENCY[group],
                            "base_url": base_url, "proc": proc, "log_path": log_path,
                            "server_cmd": server_cmd, "vllm_version": vllm_ver,
                            "server_log_info": log_info, "cold_start_s": cold_s,
                            "server_started_at": server_started_at,
                            "server_start_perf": server_start_perf,
                            "sampler": sampler, "metrics_start": metrics_start,
                            "batches": [], "service_start_perf": None,
                            "service_wall_s": None, "total_wall_s": None,
                            "inter_batch_gap_s": None, "last_batch_end_perf": None,
                        }
                        _write_json(gdir / "group_meta.json", {
                            "schema": "inference_accel_161_group_meta/1",
                            "group": group, "dir": GROUP_DIRS[group],
                            "concurrency": GROUP_CONCURRENCY[group],
                            "status": "server_ready",
                            "started_at": server_started_at, "cold_start_s": cold_s,
                            "server_url": base_url, "server_cmd": server_cmd,
                            "vllm_version": vllm_ver, "server_log_info": log_info,
                            "enable_prefix_caching": True,
                            "gpu_memory_utilization": 0.78, "max_model_len": 65536,
                            "max_num_seqs": GROUP_CONCURRENCY[group],
                            "max_num_batched_tokens": 8192,
                            "limit_images": 16, "mm_processor_cache_gb": 4.0,
                            "batches": [],
                        })
                    server_url = active[group]["base_url"]
                    cmd = _vllm_batch_cmd(exp, samples_file, out, group, phase, server_url)
                (logs / f"{phase}.cmd.json").write_text(
                    json.dumps({"phase": phase, "group": group,
                                "cmd": cmd, "started_at": _now()},
                               ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                started = _now()
                if group != "A" and active[group]["service_start_perf"] is None:
                    st = active[group]
                    st["last_batch_end_perf"] = None
                    st["service_start_perf"] = time.perf_counter()
                    st["first_batch_started_at"] = started
                t0 = time.perf_counter()
                rc = run_command(cmd, logs / f"{phase}.log", master)
                elapsed = round(time.perf_counter() - t0, 3)
                t_end = time.perf_counter()
                finished = _now()
                stats_cmd = [sys.executable, str(ROOT / "scripts/analyze_accel_14161.py"),
                             "--exp", str(exp), "--phase", phase]
                stats_rc = run_command(stats_cmd, logs / f"{phase}_stats.log", master)
                recs = _load_json(out / "records.json", []) or []
                fails = _load_json(out / "failures.json", []) or []
                meta = _load_json(out / "run_meta.json", {}) or {}
                manifest = _load_json(exp / samples_file, {}).get("samples", [])
                expected_ids = [s["sample_id"] for s in manifest]
                got_ids = [r.get("sample_id") for r in recs]
                ok = (rc == 0 and len(recs) == 30 and len(fails) == 0
                      and stats_rc == 0 and got_ids == expected_ids)
                entry = {
                    "phase": phase, "group": group,
                    "out": str(out.relative_to(ROOT)),
                    "runtime": "baseline" if group == "A" else "vllm_http",
                    "concurrency": 1 if group == "A" else GROUP_CONCURRENCY[group],
                    "started_at": started, "finished_at": finished,
                    "subprocess_wall_s": elapsed,
                    "run_wall_s": meta.get("wall_elapsed_s"),
                    "returncode": rc, "stats_returncode": stats_rc,
                    "n_records": len(recs), "n_failures": len(fails),
                    "failures": fails[:5], "ok": ok,
                }
                if group != "A":
                    st = active[group]
                    if st["last_batch_end_perf"] is not None:
                        st["inter_batch_gap_s"] = round(t0 - st["last_batch_end_perf"], 3)
                    st["last_batch_end_perf"] = t_end
                    st["batches"].append(entry)
                    st["service_wall_s"] = round(
                        st["last_batch_end_perf"] - st["service_start_perf"], 3)
                    st["total_wall_s"] = round(
                        st["last_batch_end_perf"] - st["server_start_perf"], 3)
                progress["phases"].append(entry)
                progress["last_phase"] = phase
                progress["updated_at"] = _now()
                if group != "A":
                    progress["groups"][group] = {
                        "cold_start_s": active[group]["cold_start_s"],
                        "service_wall_s": active[group]["service_wall_s"],
                        "total_wall_s": active[group]["total_wall_s"],
                        "inter_batch_gap_s": active[group]["inter_batch_gap_s"],
                    }
                _write_json(progress_path, progress)
                if not ok:
                    if group != "A":
                        _finalize_group(active[group], exp, progress, status="stopped_on_failure")
                        stop_server(active[group]["proc"])
                    progress["status"] = "stopped_on_failure"
                    progress["stopped_at"] = _now()
                    progress["stop_reason"] = (
                        f"phase {phase} rc={rc} records={len(recs)}/30 "
                        f"failures={len(fails)} stats_rc={stats_rc} order_ok={got_ids == expected_ids}")
                    _write_json(progress_path, progress)
                    msg = f"\n[STOP] {progress['stop_reason']}\n"
                    master.write(msg); master.flush(); print(msg, flush=True)
                    return 2
                # Finalize group after its last scheduled batch
                next_phases = [p for p in phase_defs if p[0] > phase]
                group_has_more = any(p[1] == group for p in next_phases)
                if group != "A" and not group_has_more:
                    _finalize_group(active[group], exp, progress, status="completed")
                    stop_server(active[group]["proc"])
                    del active[group]
            progress["status"] = "completed"
            progress["finished_at"] = _now()
            _write_json(progress_path, progress)
            master.write(f"\n[ALL DONE] {progress['finished_at']}\n")
            master.flush()
        print(f"all phases completed: {[p[0] for p in phase_defs]}")
        return 0
    finally:
        for group, st in list(active.items()):
            try:
                st["sampler"].stop()
            except Exception:  # noqa: BLE001
                pass
            stop_server(st["proc"])


def _finalize_group(st, exp: Path, progress: dict, status: str):
    gdir = Path(st["dir"])
    sampler = st["sampler"]
    try:
        gpu_summary = sampler.stop()
    except Exception:  # noqa: BLE001
        gpu_summary = {}
    try:
        metrics_end = scrape_vllm_metrics(st["base_url"], gdir / "server_metrics_group_end.txt")
    except Exception as exc:  # noqa: BLE001
        metrics_end = {"available": False, "error": str(exc)}
    meta = {
        "schema": "inference_accel_161_group_meta/1",
        "group": st["group"], "dir": GROUP_DIRS[st["group"]],
        "concurrency": st["concurrency"], "status": status,
        "started_at": st["server_started_at"], "finished_at": _now(),
        "cold_start_s": st["cold_start_s"],
        "service_wall_s": st["service_wall_s"],
        "total_wall_s": st["total_wall_s"],
        "inter_batch_gap_s": st["inter_batch_gap_s"],
        "server_url": st["base_url"], "server_cmd": st["server_cmd"],
        "vllm_version": st["vllm_version"], "server_log_info": st["server_log_info"],
        "enable_prefix_caching": True, "gpu_memory_utilization": 0.78,
        "max_model_len": 65536, "max_num_seqs": st["concurrency"],
        "max_num_batched_tokens": 8192, "limit_images": 16,
        "mm_processor_cache_gb": 4.0,
        "batches": st["batches"],
        "gpu_summary_full_group": gpu_summary,
        "server_metrics_before_group": st["metrics_start"],
        "server_metrics_after_group": metrics_end,
    }
    _write_json(gdir / "group_meta.json", meta)
    if status != "completed":
        progress["stop_reason"] = progress.get("stop_reason", "") + f"; group {st['group']} stopped"


if __name__ == "__main__":
    raise SystemExit(main())
