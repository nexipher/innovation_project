#!/usr/bin/env python3
"""§14.192 A1-Fix full60 runner (3 batches with resume + progress)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
OUT_ROOT = EXP / "A1Fix_60"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REV = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
CACHE_DIR = ("/root/autodl-tmp/innovation_project_baseline60/sft_data/"
             "five_dataset_baseline60_20261206/cache")
PROBE_CACHE = (ROOT / "sft_data/inference_acceleration_14165_20261221/"
               "expert_cache/probe_cache.json")
MANIFEST_DIR = ROOT / "sft_data/original_image_context_14185_20261223/manifests"
PROGRESS_JSONL = EXP / "progress.jsonl"
PROGRESS_TXT = EXP / "progress.txt"

BATCHES = [
    ("16", MANIFEST_DIR / "samples_16_original.json",
     OUT_ROOT / "16", 16, "A1Fix_deep_vllm_d_14192_16"),
    ("remaining44_batch1",
     MANIFEST_DIR / "samples_remaining44_batch1.json",
     OUT_ROOT / "remaining44" / "batch1", 22,
     "A1Fix_deep_vllm_d_14192_remaining44_batch1"),
    ("remaining44_batch2",
     MANIFEST_DIR / "samples_remaining44_batch2.json",
     OUT_ROOT / "remaining44" / "batch2", 22,
     "A1Fix_deep_vllm_d_14192_remaining44_batch2"),
]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _records(out: Path):
    p = out / "records.jsonl"
    if not p.exists():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except Exception:  # noqa: BLE001
                pass
    return rows


def _failures(out: Path):
    p = out / "failures.jsonl"
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
            if x.strip()]


def preflight() -> dict:
    info = {"time": now_utc(), "gpu": None, "memory_max": None,
            "memory_current": None, "memory_events": None}
    for key, path in (
            ("memory_max", "/sys/fs/cgroup/memory.max"),
            ("memory_current", "/sys/fs/cgroup/memory.current"),
            ("memory_events", "/sys/fs/cgroup/memory.events")):
        try:
            info[key] = Path(path).read_text(encoding="utf-8").strip()
        except Exception:  # noqa: BLE001
            pass
    try:
        info["gpu"] = subprocess.check_output(
            ["nvidia-smi", "-L"], text=True, timeout=15).strip()
    except Exception as exc:  # noqa: BLE001
        info["gpu"] = f"ERROR: {exc}"
    return info


def progress(records_n: int, failures_n: int, elapsed_total: float,
             current_batch: str, est_remaining: float | None,
             note: str = ""):
    line = {
        "time": now_utc(),
        "version": "A1-Fix",
        "task": "§14.192",
        "batch": current_batch,
        "completed": records_n,
        "total_expected": 60,
        "failures": failures_n,
        "cumulative_elapsed_s": round(elapsed_total, 3),
        "estimated_remaining_s": (round(est_remaining, 1)
                                  if est_remaining is not None else None),
        "note": note,
    }
    PROGRESS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with PROGRESS_JSONL.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")
    (EXP / "progress.txt").write_text(
        f"task=§14.192 A1-Fix 60\nversion=A1-Fix\n"
        f"updated_at={line['time']}\n"
        f"batch={current_batch}\n"
        f"completed={records_n}/60\n"
        f"failures={failures_n}\n"
        f"cumulative_elapsed_s={line['cumulative_elapsed_s']}\n"
        f"estimated_remaining_s={line['estimated_remaining_s']}\n"
        f"resume={OUT_ROOT}/16,{OUT_ROOT}/remaining44/batch1,"
        f"{OUT_ROOT}/remaining44/batch2\n"
        f"note={note}\n", encoding="utf-8")


def run_batch(name: str, manifest: Path, out: Path, expected: int,
              arm: str, elapsed_prior: float, total_done: int,
              total_failures: int) -> tuple[int, int, float, bool]:
    out.mkdir(parents=True, exist_ok=True)
    status_path = out / "batch_status.json"
    if status_path.exists() and _read_json(status_path, {}).get(
            "status") == "done" and len(_records(out)) == expected:
        print(f"SKIP {name}: already done ({expected})", flush=True)
        progress(total_done + expected, total_failures, elapsed_prior,
                 name, None, "resumed_done")
        return (total_done + expected, total_failures, elapsed_prior, True)
    cmd = [
        sys.executable, str(ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(manifest), "--out", str(out),
        "--mode", "deep", "--runtime", "vllm_http", "--concurrency", "4",
        "--arm", arm,
        "--vllm-bin", VLLM_BIN,
        "--model-id", MODEL_ID, "--model-revision", MODEL_REV,
        "--max-model-len", "65536", "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", "4", "--max-num-batched-tokens", "8192",
        "--limit-images", "16", "--mm-processor-cache-gb", "4.0",
        "--enable-prefix-caching", "--batch-invariant",
        "--attention-backend", "FLASH_ATTN", "--seed", "0",
        "--cache-dir", CACHE_DIR, "--probe-cache", str(PROBE_CACHE),
        "--log-submit-events",
    ]
    log = out / "run.log"
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"START {now_utc()}\nCMD " + " ".join(cmd) + "\n")
        fh.flush()
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=str(ROOT), stdout=fh,
                              stderr=subprocess.STDOUT)
        batch_elapsed = round(time.time() - t0, 3)
        fh.write(f"END {now_utc()} rc={proc.returncode} "
                 f"wall={batch_elapsed}\n")
        fh.flush()
    records = _records(out)
    failures = _failures(out)
    ok = (proc.returncode == 0 and len(records) == expected
          and not failures)
    _write = {
        "batch": name, "arm": arm, "manifest": str(manifest),
        "expected": expected, "records": len(records),
        "failures": len(failures), "returncode": proc.returncode,
        "batch_elapsed_s": batch_elapsed,
        "status": "done" if ok else "failed",
        "finished_at": now_utc(),
    }
    status_path.write_text(
        json.dumps(_write, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    done_now = total_done + len(records)
    fail_now = total_failures + len(failures)
    elapsed_now = elapsed_prior + batch_elapsed
    remaining_n = 60 - done_now
    per = batch_elapsed / max(1, len(records))
    eta = per * remaining_n if ok else None
    progress(done_now, fail_now, elapsed_now, name, eta,
             "batch_done" if ok else "batch_failed")
    print(f"BATCH {name}: records={len(records)}/{expected} "
          f"failures={len(failures)} rc={proc.returncode} wall={batch_elapsed}s",
          flush=True)
    return done_now, fail_now, elapsed_now, ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="optional batch name")
    args = ap.parse_args()
    EXP.mkdir(parents=True, exist_ok=True)
    pf = preflight()
    print("PREFLIGHT", json.dumps(pf, ensure_ascii=False), flush=True)
    if "ERROR" in str(pf.get("gpu")):
        print("GPU preflight failed", flush=True)
        return 2
    done = 0
    failures = 0
    elapsed = 0.0
    for name, manifest, out, expected, arm in BATCHES:
        if args.only and args.only != name:
            continue
        done, failures, elapsed, ok = run_batch(
            name, manifest, out, expected, arm, elapsed, done, failures)
        if not ok:
            print(f"stopping after failed batch {name}", flush=True)
            return 1
    progress(done, failures, elapsed, "complete", 0.0, "all_batches_done")
    return 0 if done == 60 and failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
