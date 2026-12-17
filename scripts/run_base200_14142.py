#!/usr/bin/env python3
"""§14.142 full four-batch, seven-group locked 200-image orchestrator.

Batch order: experts (A/B/C + fresh cache) -> F fast -> G autonomous deep
-> D fixed dual -> E fixed triple -> analysis/PROGRESS.  After each group the
cumulative report/progress is regenerated; after each batch results are
committed and pushed.  Resumable: completed records are skipped by runners.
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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.eval200_14142_common import EXPERIMENT_DIR, now_iso  # noqa: E402


def _log(log_file: Path, message: str) -> None:
    line = f"{now_iso()} [orchestrator] {message}"
    print(line, flush=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _run(cmd: list[str], log_file: Path, label: str) -> int:
    _log(log_file, f"START {label}: {' '.join(cmd)}")
    started = time.time()
    proc = subprocess.run(cmd, cwd=str(ROOT), env=os.environ.copy())
    elapsed = time.time() - started
    _log(log_file, f"END {label}: rc={proc.returncode} elapsed={elapsed:.1f}s")
    return proc.returncode


def _git_sync(exp_dir: Path, log_file: Path, batch: int,
              branch: str) -> None:
    rel = str(exp_dir.relative_to(ROOT))
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", rel],
        cwd=str(ROOT), capture_output=True, text=True)
    if not status.stdout.strip():
        _log(log_file, f"batch{batch} git sync: no changes")
        return
    subprocess.run(["git", "add", "-A", "--", rel], cwd=str(ROOT))
    commit = subprocess.run(
        ["git", "commit", "-m",
         f"feat(plan-14.142): complete batch{batch} seven-group evaluation\n\n"
         "Co-Authored-By: Claude Code <noreply@anthropic.com>"],
        cwd=str(ROOT), capture_output=True, text=True)
    _log(log_file, f"batch{batch} git commit rc={commit.returncode}: "
                   f"{(commit.stdout or commit.stderr).strip()[:500]}")
    if commit.returncode != 0:
        return
    for attempt in range(1, 4):
        try:
            push = subprocess.run(
                ["git", "push", "origin", branch], cwd=str(ROOT),
                capture_output=True, text=True, timeout=180)
            _log(log_file, f"batch{batch} git push attempt{attempt} "
                           f"rc={push.returncode}: "
                           f"{(push.stdout or push.stderr).strip()[:500]}")
            if push.returncode == 0:
                return
        except subprocess.TimeoutExpired:
            _log(log_file, f"batch{batch} git push attempt{attempt} TIMEOUT")
        except Exception as exc:  # noqa: BLE001
            _log(log_file, f"batch{batch} git push attempt{attempt} ERROR {exc}")
        time.sleep(5 * attempt)


def _estimate_after(batch: int, stage_index: int, batches: list[int],
                    per_stage_est: dict[str, float]) -> float:
    stages = ["experts", "F_fast", "G_auto_deep", "D_fixed_dual",
              "E_fixed_triple"]
    total = 0.0
    for b in batches:
        for si, stage in enumerate(stages):
            if b < batch:
                continue
            if b == batch and si <= stage_index:
                continue
            total += per_stage_est.get(stage, 0.0)
    return total


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp-dir", type=Path, default=EXPERIMENT_DIR)
    parser.add_argument("--batches", default="1,2,3,4")
    parser.add_argument("--branch", default="codex/base200-full-comparison")
    parser.add_argument("--skip-git", action="store_true")
    parser.add_argument("--force", action="store_true",
                        help="do not stop on existing failures")
    args = parser.parse_args()
    exp_dir = args.exp_dir.resolve()
    batches = [int(x) for x in args.batches.split(",") if x.strip()]
    samples = exp_dir / "samples_200.json"
    cache = exp_dir / "cache"
    log_file = exp_dir / "run.log"
    progress_state = exp_dir / "progress_state.json"
    if not samples.exists():
        raise SystemExit(f"missing manifest {samples}")
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    # Conservative per-stage seconds used only for progress ETA before
    # observed averages replace them (refined after pilot).
    per_stage_est = {
        "experts": 50 * 13.0,
        "F_fast": 50 * 24.0,
        "G_auto_deep": 50 * 120.0,
        "D_fixed_dual": 50 * 75.0,
        "E_fixed_triple": 50 * 85.0,
    }
    if not progress_state.exists():
        progress_state.write_text(json.dumps({
            "experiment_started_epoch": time.time(),
            "status": "running",
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _log(log_file, f"FULL RUN START batches={batches} exp_dir={exp_dir} "
                   f"cache={cache} branch={args.branch}")
    stages = [
        ("experts", None),
        ("F_fast", "fast"),
        ("G_auto_deep", "deep"),
        ("D_fixed_dual", "fixed_dual"),
        ("E_fixed_triple", "fixed_triple"),
    ]
    for batch in batches:
        out_base = exp_dir / f"batch{batch}"
        for stage_index, (stage, kind) in enumerate(stages):
            stage_label = f"batch{batch}/{stage}"
            extra = _estimate_after(batch, stage_index, batches, per_stage_est)
            if stage == "experts":
                cmd = [
                    sys.executable, "scripts/run_experts200_14142.py",
                    "--samples", str(samples),
                    "--out", str(out_base / "experts"),
                    "--cache-dir", str(cache),
                    "--batch", str(batch),
                ]
                if batch == batches[0]:
                    cmd.append("--fresh-cache")
                rc = _run(cmd, log_file, stage_label)
                if rc != 0:
                    _log(log_file, f"STOP on failure at {stage_label} rc={rc}")
                    return rc
                # Verify every expert raw inference in this batch was cold
                # (fresh cache, no reuse of historical caches).
                rec_path = out_base / "experts" / "expert_records.json"
                if rec_path.exists():
                    recs = json.loads(rec_path.read_text(encoding="utf-8"))
                    bad = []
                    for rec in recs:
                        if rec.get("batch") != batch:
                            continue
                        if (rec.get("trufor") or {}).get("cached") or (
                                rec.get("pim") or {}).get("cached"):
                            bad.append(rec.get("sample_id"))
                    if bad:
                        _log(log_file,
                             f"STOP: cached expert outputs observed in fresh cache: {bad[:5]}")
                        return 2
            else:
                out_dir = out_base / stage
                cmd = [
                    sys.executable, "scripts/run_agent200_14142.py",
                    "--samples", str(samples),
                    "--out", str(out_dir),
                    "--cache-dir", str(cache),
                    "--probe-cache", str(out_base / "experts" / "probe_cache.json"),
                    "--batch", str(batch),
                    "--mode", "fast" if kind == "fast" else "deep",
                    "--arm", stage,
                    "--group", stage,
                    "--log-file", str(log_file),
                    "--progress-state", str(progress_state),
                    "--eta-after-s", str(round(extra, 1)),
                ]
                if kind == "fast":
                    cmd += ["--tools", "probe,trufor,pim"]
                elif kind == "deep":
                    cmd += ["--tools", "probe,trufor,pim",
                            "--last-check", "--candidate-exclusion"]
                elif kind == "fixed_dual":
                    cmd += ["--tools", "probe,trufor",
                            "--fixed-calls", "probe,trufor",
                            "--last-check", "--candidate-exclusion"]
                elif kind == "fixed_triple":
                    cmd += ["--tools", "probe,trufor,pim",
                            "--fixed-calls", "probe,trufor,pim",
                            "--last-check", "--candidate-exclusion"]
                rc = _run(cmd, log_file, stage_label)
                if rc != 0:
                    _log(log_file, f"STOP on failure at {stage_label} rc={rc}")
                    return rc
            # Update PROGRESS + cumulative comparison after each group.
            rc = _run([
                sys.executable, "scripts/analyze_base200_14142.py",
                "--exp-dir", str(exp_dir),
                "--through-batch", str(batch),
                "--stage-group", stage_label,
                "--snapshot-name", f"batch{batch}_{stage}",
            ], log_file, f"{stage_label}/analysis")
            if rc != 0:
                _log(log_file, f"STOP on analyzer failure at {stage_label}")
                return rc
        # End of batch: final snapshot + commit/push.
        rc = _run([
            sys.executable, "scripts/analyze_base200_14142.py",
            "--exp-dir", str(exp_dir),
            "--through-batch", str(batch),
            "--stage-group", f"batch{batch}/complete",
            "--snapshot-name", f"through_batch{batch}",
        ], log_file, f"batch{batch}/final_analysis")
        if rc != 0:
            _log(log_file, f"STOP on final analyzer failure batch{batch}")
            return rc
        if not args.skip_git:
            _git_sync(exp_dir, log_file, batch, args.branch)
        _log(log_file, f"BATCH {batch} COMPLETE (cumulative batches={batches and [b for b in batches if b <= batch]})")
    # Final overall analysis snapshot.
    last_batch = max(batches)
    rc = _run([
        sys.executable, "scripts/analyze_base200_14142.py",
        "--exp-dir", str(exp_dir),
        "--through-batch", str(last_batch),
        "--stage-group", "ALL_COMPLETE",
        "--snapshot-name", "final",
    ], log_file, "final_analysis")
    state = {}
    if progress_state.exists():
        try:
            state = json.loads(progress_state.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            state = {}
    state.update({
        "status": "completed" if rc == 0 else "analysis_failed",
        "completed_at": now_iso(),
        "through_batch": last_batch,
    })
    progress_state.write_text(json.dumps(state, ensure_ascii=False, indent=2)
                              + "\n", encoding="utf-8")
    _log(log_file, f"FULL RUN COMPLETE rc={rc}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
