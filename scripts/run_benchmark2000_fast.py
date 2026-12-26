#!/usr/bin/env python3
"""§14.200.6 F autonomous fast A3 batch wrapper with per-batch progress/resume.

Invokes the existing unchanged fast_batch_c6 evaluation path
(scripts/run_fast_batch_c6.py -> scripts/run_perf_14156.py) for one frozen
20-image batch at a time. Uses a pending-only manifest when resuming a partially
completed batch and merges aligned records without rerunning completed samples.
"""
from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
from benchmark2000_progress import update_progress
from utils.eval_batch_records import batch_record_counts, merge_batch_records, write_records_aligned


def read_jsonl_dedupe(path: Path):
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if isinstance(r, dict) and r.get("sample_id"):
                out[r["sample_id"]] = r
    return out


def load_existing(out: Path):
    existing = {}
    rec_json = out / "records.json"
    if rec_json.exists():
        try:
            for r in json.loads(rec_json.read_text(encoding="utf-8")):
                if isinstance(r, dict) and r.get("sample_id"):
                    existing[r["sample_id"]] = r
        except Exception:
            pass
    for sid, r in read_jsonl_dedupe(out / "records.jsonl").items():
        existing.setdefault(sid, r)
    return existing


def run_fast_batch(batch: int, batch_start: int = 1) -> dict:
    payload = C.jload(C.batch_path(batch))
    samples = payload["samples"]
    out = C.group_out_dir("F_fast", batch); out.mkdir(parents=True, exist_ok=True)
    existing = load_existing(out)
    done_ids = [s["sample_id"] for s in samples if s["sample_id"] in existing]
    pending_samples = [s for s in samples if s["sample_id"] not in existing]
    if not pending_samples:
        recs = [existing[s["sample_id"]] for s in samples]
        # Do not rewrite completed records on resume: preserve byte-level evidence.
        done_marker = C.jload(out / "batch_done.json", {}) or {}
        if not done_marker.get("done"):
            C.jwrite(out / "batch_done.json", {
                "group": "F_fast", "batch": batch, "n_records": len(recs),
                "n_requested": len(samples), "done": True,
                "n_new_inferred": 0, "n_reused": len(recs),
                "finished_at": C.ts(), "resumed_complete": True})
        return {"batch": batch, "n_records": len(recs), "n_requested": len(samples),
                "n_new": 0, "n_resumed": len(recs), "skipped": True,
                "wall_elapsed_s": 0.0, "failures": 0}

    run_out = out if not existing else out / "_resume_tmp"
    if run_out.exists():
        shutil.rmtree(run_out)
    run_out.mkdir(parents=True, exist_ok=True)
    manifest_path = C.batch_path(batch)
    if existing:
        pending_dir = C.MANIFESTS / "pending"
        pending_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = pending_dir / f"benchmark_batch{batch:03d}_pending_{len(pending_samples)}.json"
        C.jwrite(manifest_path, {"schema": payload.get("schema"), "batch": payload.get("batch", batch),
                                 "n_samples": len(pending_samples), "samples": pending_samples})
    cmd = [
        sys.executable, str(ROOT / "scripts/run_fast_batch_c6.py"),
        "--samples", str(manifest_path), "--out", str(run_out),
        "--probe-cache", str((C.EXPERT_MEAS / "probe_cache.json").resolve()),
        "--cache-dir", str(C.EXPERT_CACHE.resolve()),
        "--arm", f"F_benchmark2000_b{batch:03d}" + ("_resume" if existing else ""),
    ]
    env = os.environ.copy(); env["FORENSIC_ALLOW_GPU"] = "1"; env["PYTHONUNBUFFERED"] = "1"
    log_path = C.LOGS / f"F_batch{batch:03d}.log"
    t0 = time.perf_counter()
    with log_path.open("a", encoding="utf-8") as lf:
        lf.write(f"\n[{C.ts()}] START batch={batch} pending={len(pending_samples)} existing={len(existing)} cmd={' '.join(cmd)}\n")
        lf.flush()
        rc = subprocess.call(cmd, cwd=str(ROOT), env=env, stdout=lf, stderr=subprocess.STDOUT)
        lf.write(f"[{C.ts()}] END rc={rc}\n")
    wall = round(time.perf_counter() - t0, 3)
    tmp_records = None
    if (run_out / "records.json").exists():
        tmp_records = json.loads((run_out / "records.json").read_text(encoding="utf-8"))
    new_records = [r for r in (tmp_records or []) if r.get("sample_id") not in existing]
    new_ids = {r["sample_id"] for r in new_records}
    if existing:
        # merge context: keep old records, add new, preserve traces/calls
        if (out / "traces").exists() is False:
            (out / "traces").mkdir(parents=True, exist_ok=True)
        if (run_out / "traces").exists():
            for p in (run_out / "traces").iterdir():
                if p.is_file():
                    shutil.copy2(p, out / "traces" / p.name)
        for fname in ("perf_calls.jsonl", "gpu_samples.jsonl"):
            if (run_out / fname).exists():
                with (out / fname).open("a", encoding="utf-8") as fh:
                    fh.write((run_out / fname).read_text(encoding="utf-8"))
        for fname in ("backend_stats.json", "gpu_summary.json", "run_meta.json"):
            if (run_out / fname).exists():
                shutil.copy2(run_out / fname, out / f"resume_last_{fname}")
        all_records, reused_ids = merge_batch_records(samples, existing, new_records)
        write_records_aligned(out, all_records)
        failures = []
        if (run_out / "failures.json").exists():
            try:
                failures = json.loads((run_out / "failures.json").read_text(encoding="utf-8"))
            except Exception:
                failures = []
        C.jwrite(out / "failures.json", failures)
        C.jwrite(out / "resume_meta.json", {
            "resumed_at": C.ts(), "prior_records": len(existing),
            "pending_samples": len(pending_samples), "new_records": len(new_records),
            "wall_elapsed_s": wall, "rc": rc, "run_out": str(run_out)})
        shutil.rmtree(run_out, ignore_errors=True)
    else:
        all_records = new_records
        failures = []
        if (out / "failures.json").exists():
            try:
                failures = json.loads((out / "failures.json").read_text(encoding="utf-8"))
            except Exception:
                failures = []
        if tmp_records is not None:
            write_records_aligned(out, all_records)
        reused_ids = []
        counts = batch_record_counts(all_records, reused_ids)
    failed_ids = {f.get("sample_id") for f in failures if isinstance(f, dict)}
    complete = len(all_records) == len(samples) and not failed_ids
    n_new = len([r for r in all_records if r["sample_id"] in new_ids])
    n_resumed = len(all_records) - n_new
    if complete:
        C.jwrite(out / "batch_done.json", {
            "group": "F_fast", "batch": batch, "n_records": len(all_records),
            "n_requested": len(samples), "done": True,
            "n_new_inferred": n_new, "n_reused": n_resumed,
            "finished_at": C.ts()})
    C.jwrite(out / "benchmark2000_provenance.json", {
        "group": "F_fast", "batch": batch, "stage": "14.200.6",
        "request_mode": "fast", "profile": "fast_batch_c6",
        "system_prompt_sha16": C.A3_PROMPT_SHA16,
        "synthesis_prompt_sha16": C.SYNTH_PROMPT_SHA16,
        "first_look": False, "fast_last_check": False, "candidate_exclusion": False,
        "tools": ["probe", "trufor", "pim"], "autonomous": True,
        "cache_dir": str(C.EXPERT_CACHE.resolve()),
        "probe_cache": str((C.EXPERT_MEAS / "probe_cache.json").resolve()),
        "source_runner": "scripts/run_fast_batch_c6.py", "frozen_batch": batch,
        "recorded_at": C.ts()})
    return {"batch": batch, "n_records": len(all_records), "n_requested": len(samples),
            "n_new": n_new, "n_resumed": n_resumed, "skipped": False,
            "wall_elapsed_s": wall, "failures": len(failed_ids), "complete": complete,
            "rc": rc}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--batches", default="", help="comma list override")
    args = ap.parse_args(argv)
    C.ensure_dirs()
    batches = ([int(x) for x in args.batches.split(",") if x.strip()]
               if args.batches else list(range(args.batch_start, args.batch_end + 1)))
    for batch in batches:
        t0 = time.time()
        meta = run_fast_batch(batch)
        update_progress("F_fast", batch, meta, event="batch_done" if meta.get("complete") else "batch_partial")
        print(json.dumps(meta, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
