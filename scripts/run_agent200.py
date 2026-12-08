#!/usr/bin/env python3
"""Run one Agent arm (fast, autonomous deep, or fixed deep) on one batch."""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.eval200_common import (install_timing, load_probe_cache,
                                     load_samples)


def _release():
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--probe-cache", type=Path, required=True)
    parser.add_argument("--batch", type=int, required=True)
    parser.add_argument("--mode", choices=("fast", "deep"), required=True)
    parser.add_argument("--arm", required=True)
    parser.add_argument("--fixed-calls", default="",
                        help="comma-separated fixed sequence; empty keeps autonomy")
    parser.add_argument("--last-check", action="store_true")
    parser.add_argument("--candidate-exclusion", choices=("on", "off"),
                        default="off")
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME",
                          "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    cache = args.cache_dir.resolve()
    os.environ["TRUFOR_RESULTS"] = str(cache / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache / "pim_raw")

    from main import build_pipeline
    from utils.logger import SessionLogger
    from run_deep_eval7 import FixedThenQwen

    samples = load_samples(args.samples.resolve(), args.batch)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    if args.mode == "fast":
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=("probe", "trufor", "pim"),
            request_mode="fast", first_look=False, fast_first_look=False,
            fast_real_guard=False, last_check=False,
            candidate_exclusion=False)
    else:
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=("probe", "trufor", "pim"),
            request_mode="deep", first_look=False,
            last_check=args.last_check,
            candidate_exclusion=(args.candidate_exclusion == "on"),
            fast_first_look=False, fast_real_guard=False)
    fixed_calls = [item.strip() for item in args.fixed_calls.split(",")
                   if item.strip()]
    if fixed_calls:
        fsm._mllm = FixedThenQwen(fsm._mllm, fixed_calls, allow_followup=False)
    probe_cache = load_probe_cache(args.probe_cache.resolve())
    missing = [sample["sample_id"] for sample in samples
               if sample["sample_id"] not in probe_cache]
    if missing:
        raise SystemExit(f"probe cache missing {len(missing)} samples: {missing[:3]}")
    holder = {"sample_id": None}
    timings = install_timing(fsm, holder, probe_cache)
    started_at = datetime.now().isoformat(timespec="seconds")
    records, failures = [], []
    for index, sample in enumerate(samples, 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        holder["sample_id"] = sample["sample_id"]
        started = time.perf_counter()
        try:
            result = fsm.run(str(ROOT / sample["path"]),
                             ground_truth=sample["label"])
            elapsed = round(time.perf_counter() - started, 2)
            trace_path = Path(result["sft_data_path"]).resolve()
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
            verdict = trace.get("final_verdict") or result.get("final_verdict") or {}
            chain = result.get("evidence_chain") or []
            order = [token.get("call_id") or token.get("source")
                     for token in chain]
            scores = {}
            for token in chain:
                cid = token.get("call_id") or token.get("source")
                if cid in ("probe_dino_expert", "probe"):
                    cid = "probe"
                elif cid in ("trufor_expert", "trufor"):
                    cid = "trufor"
                elif cid in ("pim_expert", "pim"):
                    cid = "pim"
                if cid and isinstance(token.get("raw_metric"), (int, float)):
                    scores[cid] = token["raw_metric"]
            sample_timings = [item for item in timings
                              if item["sample_id"] == sample["sample_id"]]
            record = {
                **sample,
                "record_schema": "base200_agent/1",
                "arm": args.arm,
                "mode": args.mode,
                "verdict": verdict.get("verdict"),
                "whole_image_generation": verdict.get(
                    "whole_image_generation"),
                "local_manipulation": verdict.get("local_manipulation"),
                "certainty": verdict.get("certainty"),
                "report": verdict.get("report"),
                "synthesis": verdict.get("synthesis"),
                "suspicious_regions": verdict.get("suspicious_regions") or [],
                "first_tool": order[0] if order else None,
                "executed_order": order,
                "probe_score": scores.get("probe"),
                "trufor_score": scores.get("trufor"),
                "pim_called": "pim" in order,
                "expert_calls": result.get("expert_call_count"),
                "model_turns": result.get("model_turn_count"),
                "halting_reason": result.get("halting_reason"),
                "elapsed_s": elapsed,
                "expert_timings": sample_timings,
                "expert_inference_s": round(
                    sum(item["elapsed_s"] for item in sample_timings), 3),
                "trace_path": (str(trace_path.relative_to(ROOT))
                               if ROOT in trace_path.parents
                               else str(trace_path)),
            }
            records.append(record)
            with (out / "records.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} "
                  f"{record['verdict']} calls={order} {elapsed:.1f}s",
                  flush=True)
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample["sample_id"],
                             "error": f"{type(exc).__name__}: {exc}",
                             "elapsed_s": round(time.perf_counter() - started, 2)})
            with (out / "failures.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            print(f"[{index}/{len(samples)}] {sample['sample_id']} FAILED: "
                  f"{failures[-1]['error']}", flush=True)
        finally:
            _release()
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "failures.json").write_text(
        json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "base200_agent/1",
        "arm": args.arm,
        "mode": args.mode,
        "batch": args.batch,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "request_mode": args.mode,
        "first_look": False,
        "fast_first_look": False,
        "fast_real_guard": False,
        "last_check": args.last_check,
        "candidate_exclusion": args.candidate_exclusion == "on",
        "fixed_calls": fixed_calls,
        "tools": ["probe", "trufor", "pim"],
        "n": len(records), "failed": len(failures),
        "cache_dir": str(cache),
        "probe_cache": str(args.probe_cache.resolve()),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
