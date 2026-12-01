#!/usr/bin/env python3
"""Run the current Base fast pipeline on the Columbia dev sample.

Each image is a single-image session.  Official masks, selection reasons and
ground truth stay in the offline manifest and never enter the model input.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
OUT = ROOT / "sft_data/columbia_uncompressed_20261201/fast_run"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--fast-real-guard", action="store_true",
                        help="enable the one-shot fast Real closing check")
    parser.add_argument("--trufor-results", type=Path, default=None,
                        help="TruFor result cache; defaults to <out>/trufor_raw")
    args = parser.parse_args()
    out = args.out.resolve()
    if (out / "records.json").exists():
        raise SystemExit(f"records already exist: {out}")
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    trufor_results = (args.trufor_results.resolve()
                      if args.trufor_results else out / "trufor_raw")
    os.environ["TRUFOR_RESULTS"] = str(trufor_results)
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)

    from main import build_pipeline
    from utils.logger import SessionLogger

    manifest = _load(ROOT / "sft_data/columbia_uncompressed_20261201/manifest.json")
    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor"),
        request_mode="fast", fast_real_guard=args.fast_real_guard,
        fast_first_look=False)
    started_at = datetime.now().isoformat(timespec="seconds")
    records = []
    for index, sample in enumerate(manifest["samples"], 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        started = time.perf_counter()
        result = fsm.run(str(ROOT / sample["q95_path"]),
                         ground_truth="Fake" if sample["kind"] == "spliced" else "Real")
        elapsed = round(time.perf_counter() - started, 2)
        trace_path = Path(result["sft_data_path"]).resolve()
        trace = _load(trace_path)
        metadata = trace.get("metadata") or {}
        verdict = result.get("final_verdict") or {}
        chain = result.get("evidence_chain") or []
        order = [t.get("call_id") or t.get("source") for t in chain]
        scores = {}
        for token in chain:
            cid = token.get("call_id") or token.get("source")
            if cid and isinstance(token.get("raw_metric"), (int, float)):
                scores[cid] = token["raw_metric"]
        first_gpt = next((t.get("value") or "" for t in trace.get("conversations", [])
                          if t.get("from") == "gpt"), "")
        record = {
            **sample,
            "record_schema": "columbia_dev_fast/1",
            "class": "edited" if sample["kind"] == "spliced" else "original",
            "mask_path": sample.get("camera2_mask") if sample["kind"] == "spliced" else None,
            "first_tool": order[0] if order else None,
            "direct_local_call": bool(order and order[0] == "trufor"),
            "executed_order": order,
            "probe_score": scores.get("probe"),
            "trufor_score": scores.get("trufor"),
            "verdict": verdict.get("verdict"),
            "report": verdict.get("report"),
            "expert_calls": result.get("expert_call_count"),
            "model_turns": result.get("model_turn_count"),
            "elapsed_s": elapsed,
            "trace_path": str(trace_path.relative_to(ROOT)),
            "first_assistant": first_gpt,
            "fast_real_guard": args.fast_real_guard,
            "fast_real_guard_checks": metadata.get("fast_real_guard_checks") or [],
        }
        records.append(record)
        print(f"[{index}/{len(manifest['samples'])}] {sample['sample_id']} "
              f"{record['verdict']} {order} {elapsed:.1f}s", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "columbia_dev_fast/1",
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "request_mode": "fast",
        "fast_real_guard": args.fast_real_guard,
        "fast_first_look": False,
        "tools": ["probe", "trufor"],
        "trufor_results": str(trufor_results),
        "n": len(records),
        "inputs": "q95 single image; official mask only offline",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out}")


if __name__ == "__main__":
    main()
