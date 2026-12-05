#!/usr/bin/env python3
"""Run one fast-mode arm for the §14.64 local-evidence A/B.

FIRST LOOK and LAST CHECK are off.  The three-expert pool is
PROBE / TruFor / PIM; the model chooses its own calls.  Fast mode returns only
the overall verdict and a one-sentence report, so no local label or bbox is
scored here.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from main import build_pipeline  # noqa: E402
from utils.logger import SessionLogger  # noqa: E402


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _trace_view(trace_path: Path) -> dict:
    trace = _load(trace_path)
    chain = trace.get("evidence_chain") or []
    order = [token.get("call_id") or token.get("source") for token in chain]
    scores = {}
    pim_stats = None
    for token in chain:
        source = token.get("call_id") or token.get("source")
        if source in ("probe_dino_expert", "probe"):
            source = "probe"
        elif source in ("trufor_expert", "trufor"):
            source = "trufor"
        elif source in ("pim_expert", "pim"):
            source = "pim"
        raw = token.get("raw_metric")
        if source and isinstance(raw, (int, float)):
            scores[source] = round(float(raw), 6)
        if source == "pim":
            pim_stats = token.get("map_stats")
    return {
        "executed_order": order,
        "first_tool": order[0] if order else None,
        "scores": scores,
        "pim_map_stats": pim_stats,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    cache = args.cache_dir.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(cache / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache / "pim_raw")
    out = args.out.resolve()
    if (out / "records.json").exists():
        raise SystemExit(f"output already has records: {out}")
    out.mkdir(parents=True, exist_ok=True)
    samples = _load(args.samples.resolve())["samples"]
    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor", "pim"),
        request_mode="fast", fast_real_guard=False,
        first_look=False, last_check=False)
    records = []
    failures = []
    for index, sample in enumerate(samples, 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        started = time.perf_counter()
        try:
            result = fsm.run(str(ROOT / sample["path"]),
                             ground_truth=sample["ground_truth"])
            elapsed = round(time.perf_counter() - started, 2)
            trace_path = Path(result["sft_data_path"]).resolve()
            view = _trace_view(trace_path)
            verdict = result["final_verdict"]
            order = view["executed_order"]
            local_called = any(tool in ("trufor", "pim") for tool in order)
            record = {
                **sample,
                "arm": args.arm,
                "verdict": verdict.get("verdict"),
                "report": verdict.get("report"),
                "correct": verdict.get("verdict") == sample["ground_truth"],
                "abstain": verdict.get("verdict") == "Uncertain",
                "one_call_correct": (
                    verdict.get("verdict") == sample["ground_truth"]
                    and len(order) == 1),
                "local_called": local_called,
                "expert_calls": result.get("expert_call_count"),
                "model_turns": result.get("model_turn_count"),
                "halting_reason": result.get("halting_reason"),
                "elapsed_s": elapsed,
                "trace_path": str(trace_path.relative_to(ROOT)),
                **view,
            }
            records.append(record)
            print(f"[{index}/{len(samples)}] {sample['sample_id']} "
                  f"{record['verdict']} correct={record['correct']} "
                  f"calls={order} {elapsed:.2f}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({
                "sample_id": sample["sample_id"],
                "error": f"{type(exc).__name__}: {exc}",
                "elapsed_s": round(time.perf_counter() - started, 2),
            })
            print(f"[{index}/{len(samples)}] {sample['sample_id']} "
                  f"FAILED: {failures[-1]['error']}", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "fast_evidence_ab/1",
        "arm": args.arm,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "request_mode": "fast",
        "tools": ["probe", "trufor", "pim"],
        "first_look": False,
        "last_check": False,
        "n": len(records),
        "failed": len(failures),
        "cache_dir": str(cache),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
