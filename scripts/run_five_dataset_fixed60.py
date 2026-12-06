#!/usr/bin/env python3
"""Fixed three-expert arms on the same 60-image baseline.

The evaluation wrapper executes PROBE -> TruFor -> PIM once each and then
asks the same Base Qwen to conclude in the fast or deep format.  The model
does not choose tools.  FIRST LOOK is off; fast LAST CHECK is off; deep LAST
CHECK and candidate_exclusion are on.  The autonomous §14.84 records and the
same expert cache are reused.
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from run_five_dataset_baseline60 import (  # noqa: E402
    OUT, _build, _env, _record, _samples, _write_records,
)
from run_deep_eval7 import FixedThenQwen  # noqa: E402

FIXED_CALLS = ("probe", "trufor", "pim")



def run(batch: str, mode: str, resume: bool = True) -> None:
    _env()
    samples = _samples(batch)
    out = OUT / f"batch{batch}" / f"fixed_{mode}"
    out.mkdir(parents=True, exist_ok=True)
    traces = out / "traces"
    traces.mkdir(exist_ok=True)
    scores = json.loads((OUT / "prefetch_scores.json").read_text(
        encoding="utf-8"))
    done = set()
    records = []
    jsonl = out / "records.jsonl"
    if resume and jsonl.exists():
        for line in jsonl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                records.append(record)
                done.add(record["sample_id"])
    remaining = [s for s in samples if s["sample_id"] not in done]
    if not remaining:
        _write_records(out, records, batch, mode, samples)
        print(f"fixed_{mode} batch{batch}: already complete", flush=True)
        return
    fsm = _build(mode)
    fsm._mllm = FixedThenQwen(fsm._mllm, list(FIXED_CALLS),
                              allow_followup=False)
    if (out / "failures.json").exists() and not (out / "failures_initial.json").exists():
        (out / "failures_initial.json").write_bytes(
            (out / "failures.json").read_bytes())
    failures = []
    started_at = datetime.now().isoformat(timespec="seconds")
    for index, sample in enumerate(remaining, 1):
        sid = sample["sample_id"]
        logger = __import__("utils.logger", fromlist=["SessionLogger"]).SessionLogger(
            sft_dir=str(traces))
        fsm._logger = logger
        t0 = time.perf_counter()
        try:
            result = fsm.run(str(ROOT / sample["path"]),
                             ground_truth=sample["label"])
            elapsed = time.perf_counter() - t0
            trace_path = Path(result["sft_data_path"]).resolve()
            record = _record(sample, mode, result, elapsed, trace_path,
                             scores.get(sid, {}))
            record["arm"] = "fixed"
            record["fixed_calls"] = list(FIXED_CALLS)
            records.append(record)
            with jsonl.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()
            print(f"[fixed_{mode} b{batch} "
                  f"{len(done) + index}/{len(samples)}] {sid} "
                  f"{record['verdict']} calls={record['executed_order']} "
                  f"{record['elapsed_s']:.1f}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            elapsed = time.perf_counter() - t0
            import torch
            gc.collect()
            torch.cuda.empty_cache()
            failures.append({
                "sample_id": sid, "mode": mode, "batch": batch, "arm": "fixed",
                "elapsed_s": round(elapsed, 2), "error": repr(exc),
                "traceback": traceback.format_exc(),
            })
            (out / "failures.json").write_text(
                json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            print(f"[fixed_{mode} b{batch}] FAILED {sid}: {exc!r}", flush=True)
            raise SystemExit(1)
        else:
            del result
            import torch
            gc.collect()
            torch.cuda.empty_cache()
    _write_records(out, records, batch, mode, samples)
    (out / "failures.json").write_text("[]\n", encoding="utf-8")
    meta = {
        "schema": "five_dataset_baseline60/1",
        "arm": "fixed",
        "batch": batch, "mode": mode,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(records), "failed": 0,
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "tools": list(FIXED_CALLS),
        "fixed_calls": list(FIXED_CALLS),
        "first_look": False,
        "last_check": mode == "deep",
        "candidate_exclusion": mode == "deep",
        "cache": str(OUT / "cache"),
    }
    (out / "run_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records)", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", default="1", choices=("1", "2"))
    parser.add_argument("--mode", required=True, choices=("fast", "deep"))
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()
    run(args.batch, args.mode, resume=not args.no_resume)
    return 0


if __name__ == "__main__":
    sys.exit(main())
