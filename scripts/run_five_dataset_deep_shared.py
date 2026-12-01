#!/usr/bin/env python3
"""Run Base deep mode on the 40-image screen with FIRST LOOK + LAST CHECK.

Both shared switches are explicit; experts remain PROBE and TruFor.  Each
image is a separate deep session; labels, pairing and masks stay offline.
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
BASE = ROOT / "sft_data/five_dataset_screen40_20261201"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=BASE / "samples.json")
    parser.add_argument("--out", type=Path, default=BASE / "deep_first_last")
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
    os.environ["TRUFOR_RESULTS"] = str(out / "trufor_raw")

    from main import build_pipeline
    from utils.logger import SessionLogger

    payload = _load(args.samples)
    samples = payload["samples"]
    if len(samples) != 40:
        raise SystemExit(f"expected 40 samples, got {len(samples)}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)

    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor"),
        request_mode="deep", first_look=True, last_check=True,
        fast_real_guard=False, fast_first_look=False)
    started_at = datetime.now().isoformat(timespec="seconds")
    records = []
    for index, sample in enumerate(samples, 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        started = time.perf_counter()
        result = fsm.run(str(ROOT / sample["path"]), ground_truth=sample["label"])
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
            "record_schema": "five_dataset_screen40_deep/1",
            "first_tool": order[0] if order else None,
            "direct_local_call": bool(order and order[0] == "trufor"),
            "executed_order": order,
            "probe_score": scores.get("probe"),
            "trufor_score": scores.get("trufor"),
            "verdict": verdict.get("verdict"),
            "whole_image_generation": verdict.get("whole_image_generation"),
            "local_manipulation": verdict.get("local_manipulation"),
            "synthesis": verdict.get("synthesis"),
            "report": verdict.get("report"),
            "expert_calls": result.get("expert_call_count"),
            "model_turns": result.get("model_turn_count"),
            "elapsed_s": elapsed,
            "trace_path": str(trace_path.relative_to(ROOT)),
            "first_assistant": first_gpt,
            "last_check_checks": metadata.get("last_check_checks") or [],
            "coverage_check": metadata.get("coverage_check"),
            "preclose_checks": metadata.get("preclose_checks") or [],
        }
        records.append(record)
        print(f"[{index}/40] {sample['dataset']} {sample['sample_id']} "
              f"{record['verdict']} {order} {elapsed:.1f}s "
              f"lc={len(record['last_check_checks'])}", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "five_dataset_screen40_deep/1",
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "request_mode": "deep",
        "tools": ["probe", "trufor"],
        "first_look": True,
        "last_check": True,
        "fast_first_look": False,
        "fast_real_guard": False,
        "quad_view": False,
        "lora": False,
        "n": len(records),
        "seed": payload.get("seed"),
        "inputs": "q95 single image; labels/masks/pairing offline only",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
