#!/usr/bin/env python3
"""§14.164 Stage 2: 12-image real Agent validation, new vLLM 0.35 C/D rounds.

C group: new vLLM 0.35, c4, Prefix Cache ON, VLLM_BATCH_INVARIANT=0, fresh
server per repeat (C1-C3).
D group: same new vLLM 0.35/server config, VLLM_BATCH_INVARIANT=1, fresh
server per repeat (D1-D3 same manifest order + D4 reversed submission order).
A (Transformers serial) and B (vLLM 0.13 c4) are reused from §14.163/§14.162.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.perf_profile import GpuSampler  # noqa: E402
from vllm_14164_common import (  # noqa: E402
    EXP_ROOT, MODEL_ID, MODEL_REVISION, SERVED_MODEL_NAME, VLLM_PY,
    now_iso, parse_server_log_info, scrape_metrics, start_server,
    stop_server, write_json,
)

EXP = EXP_ROOT
BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")
ROUNDS = [
    {"round": "C1", "group": "C", "bi": False, "manifest": "validation_manifest.json",
     "order_changed": False},
    {"round": "C2", "group": "C", "bi": False, "manifest": "validation_manifest.json",
     "order_changed": False},
    {"round": "C3", "group": "C", "bi": False, "manifest": "validation_manifest.json",
     "order_changed": False},
    {"round": "D1", "group": "D", "bi": True, "manifest": "validation_manifest.json",
     "order_changed": False},
    {"round": "D2", "group": "D", "bi": True, "manifest": "validation_manifest.json",
     "order_changed": False},
    {"round": "D3", "group": "D", "bi": True, "manifest": "validation_manifest.json",
     "order_changed": False},
    {"round": "D4", "group": "D", "bi": True, "manifest": "validation_manifest_reversed.json",
     "order_changed": True},
]


def _run_logged(cmd, log_path: Path):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    with log_path.open("w", encoding="utf-8") as fh:
        fh.write(f"# started_at={now_iso()}\n$ {' '.join(str(c) for c in cmd)}\n")
        fh.flush()
        proc = subprocess.Popen([str(c) for c in cmd], cwd=str(ROOT),
                                env=os.environ.copy(), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert proc.stdout is not None
        for line in proc.stdout:
            fh.write(line)
            fh.flush()
        rc = proc.wait()
        fh.write(f"\n# finished_at={now_iso()} rc={rc} wall_s={round(time.perf_counter()-t0,3)}\n")
    return rc, round(time.perf_counter() - t0, 3)


def _batch_cmd(manifest: Path, out: Path, arm: str, server_url: str, args):
    return [
        sys.executable, str(ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(manifest),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "vllm_http",
        "--concurrency", "4",
        "--arm", arm,
        "--server-url", server_url,
        "--model-id", MODEL_ID,
        "--model-revision", MODEL_REVISION,
        "--served-model-name", SERVED_MODEL_NAME,
        "--max-model-len", str(args.max_model_len),
        "--gpu-memory-utilization", str(args.gpu_memory_utilization),
        "--max-num-seqs", "4",
        "--max-num-batched-tokens", str(args.max_num_batched_tokens),
        "--limit-images", "16",
        "--mm-processor-cache-gb", str(args.mm_processor_cache_gb),
        "--seed", "0",
        "--log-submit-events",
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(EXP / "expert_cache/probe_cache.json"),
        "--enable-prefix-caching",
    ]


def _vllm_version():
    try:
        return subprocess.check_output(
            [VLLM_PY, "-c", "import importlib.metadata as m; print(m.version('vllm'))"],
            text=True, timeout=30, stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        return None


def _sha16_file(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def run_round(conf: dict, args, progress, progress_path: Path):
    rd = conf["round"]
    out = EXP / rd
    manifest = EXP / conf["manifest"]
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    samples = payload["samples"]
    expected_ids = [s["sample_id"] for s in samples]
    out.mkdir(parents=True, exist_ok=True)
    # skip if already complete
    gm_path = out / "group_meta.json"
    rec_path = out / "records.json"
    fail_path = out / "failures.json"
    if gm_path.exists() and rec_path.exists() and fail_path.exists():
        try:
            gm = json.loads(gm_path.read_text(encoding="utf-8"))
            recs = json.loads(rec_path.read_text(encoding="utf-8"))
            fails = json.loads(fail_path.read_text(encoding="utf-8"))
            if (gm.get("status") == "completed" and len(recs) == len(samples)
                    and len(fails) == 0
                    and [r.get("sample_id") for r in recs] == expected_ids):
                print(f"[skip completed] {rd}", flush=True)
                progress["rounds"].setdefault(rd, {})
                progress["rounds"][rd].update({"ok": True, "skipped": True,
                                               "n_records": len(recs)})
                write_json(progress_path, progress)
                return True
        except Exception:  # noqa: BLE001
            pass
    started_at = now_iso()
    t_start = time.perf_counter()
    sampler = GpuSampler(0.25)
    sampler.start()
    proc = None
    log_f = None
    entry = {"round": rd, "group": conf["group"], "bi_enabled": conf["bi"],
             "started_at": started_at, "status": "running",
             "manifest": str(manifest.relative_to(ROOT)),
             "manifest_sha16": _sha16_file(manifest),
             "samples_n": len(samples),
             "order_changed": conf["order_changed"]}
    progress["rounds"][rd] = entry
    write_json(progress_path, progress)
    try:
        base_url, proc, smeta, log_f = start_server(
            out, bi_enabled=conf["bi"], dev_mode=False,
            enable_per_request_metrics=False,
            attention_backend="FLASH_ATTN",
            gpu_memory_utilization=args.gpu_memory_utilization,
            max_model_len=args.max_model_len,
            max_num_batched_tokens=args.max_num_batched_tokens,
            mm_processor_cache_gb=args.mm_processor_cache_gb,
            max_num_seqs=4, limit_images=16, seed=0,
            enable_prefix_caching=True)
        cold_start_s = smeta["cold_start_s"]
        metrics_start = scrape_metrics(base_url, out / "server_metrics_group_start.txt")
        cmd = _batch_cmd(manifest, out, f"14164_{rd}", base_url, args)
        cmd_meta = {
            "round": rd, "group": conf["group"], "bi_enabled": conf["bi"],
            "started_at": started_at, "cmd": cmd,
            "seed": 0, "concurrency": 4, "enable_prefix_caching": True,
            "manifest": str(manifest), "manifest_sha16": _sha16_file(manifest),
            "cold_start_s": cold_start_s,
            "max_new_tokens_investigation": 2048,
            "max_new_tokens_synthesis": 1024,
            "server_meta": smeta,
        }
        write_json(EXP / "logs" / f"{rd}.cmd.json", cmd_meta)
        t_batch0 = time.perf_counter()
        rc, batch_wall = _run_logged(cmd, EXP / "logs" / f"{rd}.log")
        batch_elapsed_s = round(time.perf_counter() - t_batch0, 3)
        total_wall_s = round(time.perf_counter() - t_start, 3)
        try:
            gpu_summary = sampler.stop()
        except Exception:  # noqa: BLE001
            gpu_summary = {}
        try:
            metrics_end = scrape_metrics(base_url, out / "server_metrics_group_end.txt")
        except Exception as exc:  # noqa: BLE001
            metrics_end = {"available": False, "error": str(exc)}
        stop_server(proc, log_f)
        proc = None
        recs = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else []
        fails = json.loads(fail_path.read_text(encoding="utf-8")) if fail_path.exists() else []
        got_ids = [r.get("sample_id") for r in recs]
        ok = (rc == 0 and len(recs) == len(samples) and len(fails) == 0
              and got_ids == expected_ids)
        # verify engine env and log
        engine_envs = []
        for p in smeta.get("process_tree") or []:
            if p.get("cmd") and any("EngineCore" in str(x) for x in p.get("cmd", [])):
                engine_envs.append({"pid": p.get("pid"),
                                    "env_selected": p.get("env_selected") or {}})
        server_log_info = parse_server_log_info(Path(smeta.get("log_path") or ""))
        gm = {
            "schema": "inference_accel_164_group_meta/1",
            "round": rd, "group": conf["group"], "status": "completed" if ok else "failed",
            "bi_enabled": conf["bi"], "arm": f"14164_{rd}",
            "order_changed": conf["order_changed"],
            "manifest": str(manifest.relative_to(ROOT)),
            "manifest_sha16": _sha16_file(manifest),
            "sample_order": expected_ids,
            "samples_n": len(samples),
            "seed": 0, "concurrency": 4, "enable_prefix_caching": True,
            "attention_backend_requested": "FLASH_ATTN",
            "gpu_memory_utilization": args.gpu_memory_utilization,
            "max_model_len": args.max_model_len,
            "max_num_batched_tokens": args.max_num_batched_tokens,
            "mm_processor_cache_gb": args.mm_processor_cache_gb,
            "limit_images": 16,
            "max_new_tokens_investigation": 2048,
            "max_new_tokens_synthesis": 1024,
            "started_at": started_at, "finished_at": now_iso(),
            "cold_start_s": cold_start_s,
            "batch_elapsed_s": batch_elapsed_s,
            "batch_wall_s": batch_wall,
            "service_wall_s": total_wall_s,
            "total_wall_s": total_wall_s,
            "returncode": rc,
            "records_n": len(recs),
            "failures_n": len(fails),
            "server_url": base_url,
            "server_cmd": smeta.get("cmd"),
            "vllm_version": _vllm_version(),
            "vllm_env": str(Path(VLLM_PY).parent.parent),
            "server_log_info": server_log_info,
            "server_meta": smeta,
            "engine_core_env": engine_envs,
            "server_metrics_group_start": metrics_start,
            "server_metrics_group_end": metrics_end,
            "gpu_summary_full_round": gpu_summary,
            "records_order_matches_manifest": got_ids == expected_ids,
        }
        write_json(gm_path, gm)
        entry.update({
            "returncode": rc, "batch_elapsed_s": batch_elapsed_s,
            "total_wall_s": total_wall_s, "cold_start_s": cold_start_s,
            "n_records": len(recs), "n_failures": len(fails),
            "ok": ok, "status": "completed" if ok else "failed",
            "finished_at": now_iso(),
        })
        progress["rounds"][rd] = entry
        write_json(progress_path, progress)
        print(f"[{'DONE' if ok else 'FAIL'}] {rd} recs={len(recs)}/{len(samples)} "
              f"fails={len(fails)} rc={rc} batch={batch_elapsed_s}s "
              f"total={total_wall_s}s cold={cold_start_s}s", flush=True)
        return ok
    except Exception as exc:  # noqa: BLE001
        try:
            sampler.stop()
        except Exception:  # noqa: BLE001
            pass
        if proc is not None:
            stop_server(proc, log_f)
        entry.update({"status": "failed", "error": f"{type(exc).__name__}: {exc}",
                      "finished_at": now_iso(),
                      "total_wall_s": round(time.perf_counter() - t_start, 3)})
        progress["rounds"][rd] = entry
        write_json(progress_path, progress)
        print(f"[ERROR] {rd}: {entry['error']}", flush=True)
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", default="",
                    help="comma-separated subset of C1,C2,C3,D1,D2,D3,D4")
    ap.add_argument("--stage", choices=("C", "D", "all"), default="all")
    ap.add_argument("--gpu-memory-utilization", type=float, default=0.78)
    ap.add_argument("--max-model-len", type=int, default=65536)
    ap.add_argument("--max-num-batched-tokens", type=int, default=8192)
    ap.add_argument("--mm-processor-cache-gb", type=float, default=4.0)
    args = ap.parse_args()
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    progress_path = EXP / "logs" / "run_progress_14164.json"
    progress = (json.loads(progress_path.read_text(encoding="utf-8"))
                if progress_path.exists() else {
                    "schema": "inference_accel_164_progress/1",
                    "started_at": now_iso(), "rounds": {},
                })
    progress.setdefault("rounds", {})
    if args.rounds:
        want = [x.strip() for x in args.rounds.split(",") if x.strip()]
        selected = [c for c in ROUNDS if c["round"] in want]
    elif args.stage == "C":
        selected = [c for c in ROUNDS if c["group"] == "C"]
    elif args.stage == "D":
        selected = [c for c in ROUNDS if c["group"] == "D"]
    else:
        selected = list(ROUNDS)
    if not selected:
        raise SystemExit("no rounds selected")
    all_ok = True
    for conf in selected:
        ok = run_round(conf, args, progress, progress_path)
        all_ok = all_ok and ok
        if not ok:
            break
    progress["updated_at"] = now_iso()
    progress["all_ok"] = all_ok
    write_json(progress_path, progress)
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
