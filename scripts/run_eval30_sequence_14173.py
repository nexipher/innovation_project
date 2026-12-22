#!/usr/bin/env python3
"""§14.173 eval30 six-group sequential runner (A→B→C→F→D→E; 2×15).

Delegates to the unchanged §14.171/§14.172 expert runners and formal D/E
Agent runners after parameterizing manifest/output/cache paths.  Supports
batch-level resume via batch_done.json and writes live progress logs."""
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
EXP_DEFAULT = ROOT / "sft_data/eval30_standardized_14173_20261222"
GROUP_DIR = {"A": "A_probe", "B": "B_trufor", "C": "C_pim",
             "F": "CAT_net", "D": "D_fast", "E": "E_deep"}


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _load_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _batch_done(out: Path, n_expected: int) -> bool:
    m = _load_json(out / "batch_done.json")
    if not isinstance(m, dict):
        return False
    if m.get("done") and int(m.get("n_records", 0)) == n_expected:
        return True
    if m.get("n_records") == n_expected and m.get("done", True):
        return True
    return False


def _count_records(out: Path):
    recs = _load_json(out / "records.json", [])
    fails = _load_json(out / "failures.json", [])
    return len(recs) if isinstance(recs, list) else 0, len(fails) if isinstance(fails, list) else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", type=Path, default=EXP_DEFAULT)
    ap.add_argument("--groups", default="A,B,C,F,D,E")
    ap.add_argument("--batches", default="batch1,batch2")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    exp = args.exp_dir.resolve()
    exp.mkdir(parents=True, exist_ok=True)
    (exp / "expert_measurements").mkdir(parents=True, exist_ok=True)
    (exp / "cache").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["FORENSIC_ALLOW_GPU"] = "1"
    progress_path = exp / "progress.jsonl"
    status_path = exp / "sequence_status.json"
    overall_started = datetime.now().isoformat(timespec="seconds")
    overall_t0 = time.perf_counter()
    groups = [g.strip() for g in args.groups.split(",") if g.strip()]
    batches = [b.strip() for b in args.batches.split(",") if b.strip()]
    sequence = []

    def mark(status, **kw):
        payload = {
            "started_at": overall_started,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
            "elapsed_s": round(time.perf_counter() - overall_t0, 3),
            "status": status,
            "groups_requested": groups,
            "batches_requested": batches,
            "sequence": sequence,
            **kw,
        }
        _write_json(status_path, payload)

    mark("running")
    for group in groups:
        if group not in GROUP_DIR:
            print(f"unknown group {group}", flush=True)
            return 2
        for batch in batches:
            samples = exp / "manifests" / f"samples_{batch}.json"
            payload = _load_json(samples)
            if not payload:
                print(f"missing manifest {samples}", flush=True)
                return 2
            n_expected = len(payload["samples"])
            if group in ("D", "E"):
                out = exp / GROUP_DIR[group] / batch
            else:
                out = exp / GROUP_DIR[group] / batch
            out.mkdir(parents=True, exist_ok=True)
            if not args.force and _batch_done(out, n_expected):
                nrec, nfail = _count_records(out)
                print(f"[seq {group} {batch}] already done ({nrec}/{n_expected}); skip",
                      flush=True)
                sequence.append({"group": group, "batch": batch,
                                 "status": "skipped_done",
                                 "n_records": nrec, "n_expected": n_expected,
                                 "out": str(out.relative_to(ROOT))})
                mark("running")
                continue
            # If force requested, clear existing batch marker/records for
            # §14.171-style single-expert groups; for D/E delegate --force
            # is not supported, so remove only batch_done marker and leave
            # formal runner resume semantics intact.
            if args.force and out.joinpath("batch_done.json").exists():
                out.joinpath("batch_done.json").unlink()
            started = datetime.now().isoformat(timespec="seconds")
            t0 = time.perf_counter()
            if group in ("A", "B", "C"):
                cmd = [
                    sys.executable, str(ROOT / "scripts/run_pilot50_experts_14171.py"),
                    "--group", group, "--samples", str(samples), "--out", str(out),
                    "--cache-dir", str(exp / "cache"),
                    "--schema", "eval30_expert_run_14173/1",
                ]
                if group == "A":
                    cmd += ["--probe-cache",
                            str(exp / "expert_measurements/probe_cache.json")]
                if args.force:
                    cmd += ["--force"]
                log_path = exp / f"{GROUP_DIR[group]}_{batch}.log"
                log_path.parent.mkdir(parents=True, exist_ok=True)
                with log_path.open("w", encoding="utf-8") as log:
                    log.write(f"# {started} command: {' '.join(cmd)}\n")
                    log.flush()
                    rc = subprocess.call(cmd, cwd=str(ROOT), env=env,
                                         stdout=log, stderr=subprocess.STDOUT)
                if log_path.exists():
                    (out / "progress.txt").write_text(
                        log_path.read_text(encoding="utf-8"), encoding="utf-8")
            elif group == "F":
                cmd = [
                    sys.executable, str(ROOT / "scripts/run_pilot50_catnet_14172.py"),
                    "--samples", str(samples), "--out", str(out),
                    "--image-root", str(ROOT / "dataset/eval30/images"),
                    "--schema", "eval30_catnet_run_14173/1",
                ]
                if args.force:
                    cmd += ["--force"]
                log_path = exp / f"{GROUP_DIR[group]}_{batch}.log"
                with log_path.open("w", encoding="utf-8") as log:
                    log.write(f"# {started} command: {' '.join(cmd)}\n")
                    log.flush()
                    rc = subprocess.call(cmd, cwd=str(ROOT), env=env,
                                         stdout=log, stderr=subprocess.STDOUT)
                if log_path.exists():
                    (out / "progress.txt").write_text(
                        log_path.read_text(encoding="utf-8"), encoding="utf-8")
            else:
                cmd = [
                    sys.executable, str(ROOT / "scripts/run_pilot50_agent_group_14171.py"),
                    "--group", group, "--exp-dir", str(exp), "--batches", batch,
                ]
                outer_log = exp / f"sequence_{group}_{batch}.log"
                with outer_log.open("w", encoding="utf-8") as log:
                    log.write(f"# {started} command: {' '.join(cmd)}\n")
                    log.flush()
                    rc = subprocess.call(cmd, cwd=str(ROOT), env=env,
                                         stdout=log, stderr=subprocess.STDOUT)
                inner_log = exp / f"{GROUP_DIR[group]}_{batch}.log"
                if inner_log.exists():
                    (out / "progress.txt").write_text(
                        inner_log.read_text(encoding="utf-8"), encoding="utf-8")
            elapsed = round(time.perf_counter() - t0, 3)
            nrec, nfail = _count_records(out)
            ok = (rc == 0 and nrec == n_expected and nfail == 0)
            if ok and not (out / "batch_done.json").exists():
                _write_json(out / "batch_done.json", {
                    "group": group, "batch": batch, "n_records": nrec,
                    "n_expected": n_expected, "done": True,
                    "finished_at": datetime.now().isoformat(timespec="seconds"),
                    "elapsed_s": elapsed, "source": "eval30_sequence",
                })
            entry = {
                "group": group, "batch": batch,
                "started_at": started,
                "finished_at": datetime.now().isoformat(timespec="seconds"),
                "elapsed_s": elapsed, "rc": rc,
                "n_records": nrec, "n_expected": n_expected,
                "n_failures": nfail, "status": "done" if ok else "error",
                "out": str(out.relative_to(ROOT)),
                "log": str((exp / f"{GROUP_DIR[group]}_{batch}.log").relative_to(ROOT)),
            }
            with progress_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
            with (exp / "progress.txt").open("a", encoding="utf-8") as fh:
                fh.write(f"{entry['finished_at']} {group} {batch} "
                         f"{entry['status']} rc={rc} records={nrec}/{n_expected} "
                         f"failures={nfail} elapsed={elapsed}s\n")
            sequence.append(entry)
            mark("running" if ok else "error")
            print(f"[seq {group} {batch}] {entry['status']} rc={rc} "
                  f"records={nrec}/{n_expected} failures={nfail} elapsed={elapsed}s",
                  flush=True)
            if not ok:
                _write_json(out / "batch_error.json", entry)
                print(f"[seq {group} {batch}] ERROR; stopping sequence", flush=True)
                return 1
    mark("complete")
    print("eval30 sequence complete", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
