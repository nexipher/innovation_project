#!/usr/bin/env python3
"""§14.171 pilot50 Agent group runner (D fast_batch_c6, E deep_vllm_d).

Runs two batches of 25 in order, skips batches with a valid batch_done marker
(batch-level resume), and delegates to the unchanged formal §14.167 runners.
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

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _batch_done(out: Path, n_expected: int) -> bool:
    marker = out / "batch_done.json"
    if not marker.exists():
        # Some formal runners only produce records.json/run_meta.json; accept
        # them if 25 records and no failures.
        try:
            recs = json.loads((out / "records.json").read_text(encoding="utf-8"))
            fails = json.loads((out / "failures.json").read_text(encoding="utf-8"))
            meta = json.loads((out / "run_meta.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return False
        if len(recs) == n_expected and not fails and meta.get("n_failures") == 0:
            _write_json(marker, {
                "done": True, "n_records": len(recs),
                "n_expected": n_expected,
                "finished_at": meta.get("finished_at"),
                "source": "inferred_from_run_meta",
            })
            return True
        return False
    try:
        payload = json.loads(marker.read_text(encoding="utf-8"))
        if payload.get("done") and int(payload.get("n_records", 0)) == n_expected:
            return True
    except Exception:  # noqa: BLE001
        return False
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=("D", "E"), required=True)
    ap.add_argument("--batches", default="batch1,batch2")
    ap.add_argument("--exp-dir", type=Path, default=EXP)
    args = ap.parse_args()
    exp = args.exp_dir.resolve()
    group_name = "D_fast" if args.group == "D" else "E_deep"
    group_dir = exp / group_name
    group_dir.mkdir(parents=True, exist_ok=True)
    progress_path = group_dir / "progress.jsonl"
    env = dict(os.environ)
    env["FORENSIC_ALLOW_GPU"] = "1"
    overall_t0 = time.perf_counter()
    for batch in [b.strip() for b in args.batches.split(",") if b.strip()]:
        samples = exp / "manifests" / f"samples_{batch}.json"
        n_expected = len(json.loads(samples.read_text(encoding="utf-8"))["samples"])
        out = group_dir / batch
        out.mkdir(parents=True, exist_ok=True)
        if _batch_done(out, n_expected):
            print(f"[{args.group} {batch}] already done; skip", flush=True)
            continue
        log_path = exp / f"{group_name}_{batch}.log"
        if args.group == "D":
            cmd = [
                sys.executable, str(ROOT / "scripts/run_fast_batch_c6.py"),
                "--samples", str(samples), "--out", str(out),
                "--probe-cache", str(exp / "expert_measurements/probe_cache.json"),
                "--cache-dir", str(exp / "cache"),
            ]
        else:
            cmd = [
                sys.executable, str(ROOT / "scripts/run_deep_profile.py"),
                "--profile", "D",
                "--samples", str(samples), "--out", str(out),
                "--probe-cache", str(exp / "expert_measurements/probe_cache.json"),
                "--cache-dir", str(exp / "cache"),
            ]
        started_at = datetime.now().isoformat(timespec="seconds")
        t0 = time.perf_counter()
        print(f"[{args.group} {batch}] start {started_at}: {' '.join(cmd)}",
              flush=True)
        with open(log_path, "w", encoding="utf-8") as log:
            log.write(f"# {started_at} command: {' '.join(cmd)}\n")
            log.flush()
            rc = subprocess.call(cmd, cwd=str(ROOT), env=env,
                                 stdout=log, stderr=subprocess.STDOUT)
        elapsed = round(time.perf_counter() - t0, 3)
        # Save a tracked progress log copy outside .gitignore *.log pattern.
        if log_path.exists():
            (out / "progress.txt").write_text(
                log_path.read_text(encoding="utf-8"), encoding="utf-8")
        records = []
        try:
            records = json.loads((out / "records.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
        failures = []
        try:
            failures = json.loads((out / "failures.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
        rec = {
            "group": args.group, "batch": batch, "rc": rc,
            "started_at": started_at,
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "elapsed_s": elapsed, "n_records": len(records),
            "n_expected": n_expected, "n_failures": len(failures),
            "log": str(log_path.relative_to(ROOT)),
        }
        with progress_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[{args.group} {batch}] rc={rc} records={len(records)}/{n_expected} "
              f"failures={len(failures)} elapsed={elapsed}s", flush=True)
        if rc != 0 or len(records) != n_expected or failures:
            _write_json(out / "batch_error.json", rec)
            print(f"[{args.group} {batch}] ERROR; stopping", flush=True)
            return 1
        _write_json(out / "batch_done.json", {
            "done": True, "group": args.group, "batch": batch,
            "n_records": len(records), "n_expected": n_expected,
            "finished_at": rec["finished_at"], "elapsed_s": elapsed,
        })
    print(f"group {args.group} complete in "
          f"{round(time.perf_counter() - overall_t0, 3)}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
