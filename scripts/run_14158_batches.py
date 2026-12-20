#!/usr/bin/env python3
"""§14.158: run A1 -> A2 -> B1 -> B2 sequentially on the 48GB RTX 4090.

After each 30-image batch, invoke the phase analyzer to write and print phase
statistics. On any OOM/failure/abnormal exit, stop immediately and preserve the
completed-batch progress; otherwise continue automatically to the next batch.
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
EXP = ROOT / "sft_data/inference_acceleration_14158_20261220"
BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")

PHASES = [
    ("A1", "A_serial/batch1", "samples_batch1.json", "baseline", 1),
    ("A2", "A_serial/batch2", "samples_batch2.json", "baseline", 1),
    ("B1", "B_c6/batch1", "samples_batch1.json", "shared_batch", 6),
    ("B2", "B_c6/batch2", "samples_batch2.json", "shared_batch", 6),
]


def _now():
    return datetime.now().isoformat(timespec="seconds")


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP)
    parser.add_argument("--phases", default="A1,A2,B1,B2")
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("set FORENSIC_ALLOW_GPU=1")
    exp = args.exp.resolve()
    selected = [p.strip() for p in args.phases.split(",") if p.strip()]
    phase_defs = [p for p in PHASES if p[0] in selected]
    if [p[0] for p in phase_defs] != selected:
        raise SystemExit(f"unknown or out-of-order phases: {selected}")
    probe_cache = exp / "expert_cache/probe_cache.json"
    prep = exp / "expert_cache/expert_cache_prepare.json"
    if not probe_cache.exists() or not prep.exists():
        raise SystemExit("prepare expert cache first: scripts/prepare_experts_14158.py")
    logs = exp / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    progress_path = logs / "run_progress_14158.json"
    progress = {
        "schema": "inference_accel_14158_progress/1",
        "started_at": _now(),
        "phases_requested": selected,
        "phases": [],
        "status": "running",
    }
    progress_path.write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    master_path = logs / "master.log"
    with master_path.open("a", encoding="utf-8") as master:
        for phase, rel_out, samples_name, runtime, concurrency in phase_defs:
            out = exp / rel_out
            out.mkdir(parents=True, exist_ok=True)
            cmd = [
                sys.executable, str(ROOT / "scripts/run_perf_14156.py"),
                "--samples", str(exp / samples_name),
                "--out", str(out),
                "--mode", "fast",
                "--runtime", runtime,
                "--concurrency", str(concurrency),
                "--max-batch", str(concurrency),
                "--batch-window-ms", "500",
                "--memory-profile", "auto",
                "--length-similarity-ratio", "2.0",
                "--memory-safe",
                "--image-cache",
                "--preprocess-cache",
                "--release-mode", "per_sample" if runtime == "baseline" else "none",
                "--cache-dir", str(BASELINE_CACHE),
                "--probe-cache", str(probe_cache),
                "--arm", f"14158_{phase}_{'A_serial' if runtime == 'baseline' else 'B_c6'}",
            ]
            if runtime == "baseline":
                # no-op; explicit flags keep the two configurations auditable
                pass
            (logs / f"{phase}.cmd.json").write_text(
                json.dumps({"phase": phase, "cmd": cmd, "started_at": _now()},
                           ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            started = _now()
            t0 = time.perf_counter()
            rc = run_command(cmd, logs / f"{phase}.log", master)
            elapsed = round(time.perf_counter() - t0, 3)
            finished = _now()
            # phase statistics / progress validation
            stats_cmd = [sys.executable, str(ROOT / "scripts/analyze_accel_14158.py"),
                         "--exp", str(exp), "--phase", phase]
            stats_rc = run_command(stats_cmd, logs / f"{phase}_stats.log", master)
            rec_path = out / "records.json"
            fail_path = out / "failures.json"
            try:
                recs = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else []
            except Exception:  # noqa: BLE001
                recs = []
            try:
                fails = json.loads(fail_path.read_text(encoding="utf-8")) if fail_path.exists() else []
            except Exception:  # noqa: BLE001
                fails = []
            meta_path = out / "run_meta.json"
            meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
            ok = (rc == 0 and len(recs) == 30 and len(fails) == 0 and stats_rc == 0)
            entry = {
                "phase": phase, "out": str(out.relative_to(ROOT)),
                "runtime": runtime, "concurrency": concurrency,
                "started_at": started, "finished_at": finished,
                "subprocess_wall_s": elapsed, "run_wall_s": meta.get("wall_elapsed_s"),
                "returncode": rc, "stats_returncode": stats_rc,
                "n_records": len(recs), "n_failures": len(fails),
                "failures": fails[:5], "ok": ok,
            }
            progress["phases"].append(entry)
            progress["last_phase"] = phase
            progress["updated_at"] = _now()
            if not ok:
                progress["status"] = "stopped_on_failure"
                progress["stopped_at"] = _now()
                progress["stop_reason"] = (
                    f"phase {phase} rc={rc} records={len(recs)}/30 "
                    f"failures={len(fails)} stats_rc={stats_rc}")
                progress_path.write_text(
                    json.dumps(progress, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
                msg = f"\n[STOP] {progress['stop_reason']}\n"
                master.write(msg); master.flush(); print(msg, flush=True)
                return 2
            progress_path.write_text(
                json.dumps(progress, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
        progress["status"] = "completed"
        progress["finished_at"] = _now()
        progress_path.write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
        master.write(f"\n[ALL DONE] {progress['finished_at']}\n")
        master.flush()
    print(f"all phases completed: {[p[0] for p in phase_defs]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
