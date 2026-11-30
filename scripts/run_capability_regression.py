#!/usr/bin/env python3
"""Small regression for the capability interface.

Four representative sessions from the existing dual-mode prototype, one per
path the interface change is meant to preserve:

  single_probe   fast, one whole-image tool
  single_trufor  fast, one local tool
  followup       fast, first tool then the other capability
  deep_closing   deep, whole + local + synthesis

The same Base Qwen, PROBE, TruFor, thresholds and judgement policy as
`sft_data/dual_mode_20261130/prototype_20261130_221305`.  This script only
records what changed; it does not retune anything.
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

from experts.capabilities import load_registry  # noqa: E402
from main import build_pipeline  # noqa: E402
from utils.logger import SessionLogger  # noqa: E402

BASELINE = ROOT / "sft_data/dual_mode_20261130/prototype_20261130_221305"
OUT_ROOT = ROOT / "sft_data/capability_regression_20261130"

SAMPLES = [
    ("single_probe", "genimage__ADM__422_adm_85__q95",
     "dataset/GenImage_q95/ADM/422_adm_85.jpg", "Fake", "fast"),
    ("single_trufor", "autosplice__43680__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/43680_1.jpg", "Fake", "fast"),
    ("followup", "autosplice__45359__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/45359_2.jpg", "Fake", "fast"),
    ("deep_closing", "genimage__ADM__422_adm_85__q95",
     "dataset/GenImage_q95/ADM/422_adm_85.jpg", "Fake", "deep"),
]


def _old_record(sample_id: str, mode: str) -> dict:
    records = json.loads((BASELINE / "records.json").read_text(encoding="utf-8"))
    for record in records:
        if record.get("sample_id") == sample_id and record.get("request_mode") == mode:
            return record
    return {}


def _trace_view(trace_path: Path) -> dict:
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    chain = trace.get("evidence_chain") or []
    registry = load_registry()
    def call_id(token):
        return (token.get("call_id")
                or registry.call_id_for_source(token.get("source"))
                or token.get("source"))
    def capability(token):
        return (token.get("capability")
                or (registry.capability_for_source(token.get("source")).key
                    if registry.capability_for_source(token.get("source")) else None))
    return {
        "tools": [call_id(token) for token in chain],
        "sources": [token.get("source") for token in chain],
        "evidence_ids": [token.get("evidence_id") for token in chain],
        "raw_scores": [token.get("raw_metric") for token in chain],
        "capabilities": [capability(token) for token in chain],
        "visible_packs": [
            json.loads(turn.get("value", "{}"))
            for turn in trace.get("conversations", [])
            if turn.get("from") == "user"
            and str(turn.get("value", "")).startswith("{")
        ],
    }


def _run_one(sample, out_dir: Path) -> dict:
    category, sample_id, rel_path, gt, mode = sample
    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor"),
        request_mode=mode)
    logger = SessionLogger(sft_dir=str(out_dir / "traces"))
    fsm._logger = logger
    started = time.perf_counter()
    result = fsm.run(str(ROOT / rel_path), ground_truth=gt)
    elapsed = time.perf_counter() - started
    trace_path = Path(result["sft_data_path"]).resolve()
    trace = _trace_view(trace_path)
    verdict = result["final_verdict"]
    old = _old_record(sample_id, mode)
    record = {
        "category": category,
        "sample_id": sample_id,
        "request_mode": mode,
        "path": rel_path,
        "ground_truth": gt,
        "verdict": verdict.get("verdict"),
        "verdict_status": verdict.get("verdict_status"),
        "whole_image_generation": verdict.get("whole_image_generation"),
        "local_manipulation": verdict.get("local_manipulation"),
        "synthesis": verdict.get("synthesis"),
        "report": verdict.get("report"),
        "expert_calls": result["expert_call_count"],
        "model_turns": result["model_turn_count"],
        "skipped_duplicate_calls": result["skipped_duplicate_calls"],
        "halting_reason": result["halting_reason"],
        "elapsed_s": round(elapsed, 2),
        "trace_path": str(trace_path.relative_to(ROOT)),
        **trace,
        "baseline": {
            "verdict": old.get("verdict"),
            "expert_calls": old.get("expert_calls"),
            "model_turns": old.get("model_turns"),
            "halting_reason": old.get("halting_reason"),
            "trace_path": old.get("trace_path"),
        },
        "changed": {
            "verdict": old.get("verdict") != verdict.get("verdict"),
            "calls": old.get("expert_calls") != result["expert_call_count"],
            "turns": old.get("model_turns") != result["model_turn_count"],
        },
    }
    if old.get("trace_path"):
        old_trace = _trace_view(ROOT / old["trace_path"])
        record["baseline"].update({
            "tools": old_trace["tools"],
            "sources": old_trace["sources"],
            "evidence_ids": old_trace["evidence_ids"],
            "raw_scores": old_trace["raw_scores"],
        })
        record["changed"]["tool_order"] = old_trace["tools"] != trace["tools"]
        record["changed"]["evidence_ids"] = (
            old_trace["evidence_ids"] != trace["evidence_ids"])
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default=None)
    args = parser.parse_args()
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")

    tag = args.tag or f"regression_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    out_dir = OUT_ROOT / tag
    if out_dir.exists():
        raise SystemExit(f"{out_dir} exists; choose another tag")
    out_dir.mkdir(parents=True)

    records = []
    for index, sample in enumerate(SAMPLES, 1):
        category, sample_id, _path, _gt, mode = sample
        print(f"[{index}/{len(SAMPLES)}] {category} {sample_id} ({mode}) ...",
              flush=True)
        try:
            record = _run_one(sample, out_dir)
        except Exception as exc:                          # noqa: BLE001
            record = {
                "category": category, "sample_id": sample_id,
                "request_mode": mode, "error": f"{type(exc).__name__}: {exc}",
            }
            print(f"  ERROR: {record['error']}", flush=True)
        else:
            print(f"  verdict={record['verdict']} calls={record['expert_calls']} "
                  f"turns={record['model_turns']} tools={record['tools']} "
                  f"{record['elapsed_s']}s", flush=True)
        records.append(record)
        (out_dir / "records.json").write_text(
            json.dumps(records, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    comparison = {
        "tag": tag,
        "baseline": str(BASELINE.relative_to(ROOT)),
        "samples": len(records),
        "errors": [record for record in records if record.get("error")],
        "changed_verdicts": [record["sample_id"] for record in records
                             if (record.get("changed") or {}).get("verdict")],
        "changed_calls": [record["sample_id"] for record in records
                          if (record.get("changed") or {}).get("calls")],
        "changed_turns": [record["sample_id"] for record in records
                          if (record.get("changed") or {}).get("turns")],
        "changed_tool_order": [record["sample_id"] for record in records
                               if (record.get("changed") or {}).get("tool_order")],
    }
    (out_dir / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps(comparison, ensure_ascii=False, indent=2))
    return 0 if not comparison["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
