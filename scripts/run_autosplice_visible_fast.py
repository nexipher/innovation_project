#!/usr/bin/env python3
"""Run the current fast pipeline on the 10 selected AutoSplice blind-review pairs.

Each image is passed as a single image to the model.  Masks, pairing and the
reviewer's point are kept only in the offline manifest and are never included
in the model conversation.  The controller/rules are unchanged:
fast mode, probe+trufor, greedy/non-thinking, fast_real_guard=False.  The
optional ``--first-look`` flag changes only the fast prompt's first observation
instruction (physical support/perspective/boundary check plus first-turn bbox).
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

from main import build_pipeline  # noqa: E402
from utils.logger import SessionLogger  # noqa: E402

REVIEW = ROOT / "sft_data/autosplice_visible_fast_20261201/review"
CHECK = ROOT / "sft_data/autosplice_visible_fast_20261201/annotation_check"
DEFAULT_OUT = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _build_inputs():
    manifest = _load(REVIEW / "manifest.json")
    selected = _load(CHECK / "selected_for_fast.json")
    cands = {c["source_id"]: c for c in manifest["candidates"]}
    review_to_source = {i["review_id"]: i["source_id"] for i in manifest["part1_order"]}
    inputs = []
    for item in selected:
        rid = item["review_id"]
        c = cands[review_to_source[rid]]
        common = {
            "review_id": rid,
            "source_id": c["source_id"],
            "variant": c["variant"],
            "mask_path": c["mask_path"],
            "mask_bbox_xyxy": c["mask_bbox_xyxy"],
            "mask_fraction": c["mask_fraction"],
            "selection_reason": item["reason"],
        }
        inputs.append({
            **common, "sample_id": f"{c['source_id']}_{c['variant']}__edited",
            "class": "edited", "ground_truth": "Fake", "path": c["edited_path"],
        })
        inputs.append({
            **common, "sample_id": f"{c['source_id']}_{c['variant']}__original",
            "class": "original", "ground_truth": "Real", "path": c["original_path"],
        })
    for sid, variant in (("43680", "1"), ("42724", "0")):
        common = {
            "review_id": None, "source_id": sid, "variant": variant,
            "mask_path": f"dataset/AutoSplice/Mask/{sid}_mask.png",
            "mask_bbox_xyxy": None, "mask_fraction": None,
            "selection_reason": "known reference case",
        }
        inputs.append({
            **common, "sample_id": f"{sid}_{variant}__known_edited",
            "class": "known_edited", "ground_truth": "Fake",
            "path": f"dataset/AutoSplice_q95/Forged_JPEG100/{sid}_{variant}.jpg",
        })
        inputs.append({
            **common, "sample_id": f"{sid}__known_original",
            "class": "known_original", "ground_truth": "Real",
            "path": f"dataset/AutoSplice_q95/Authentic/{sid}.jpg",
        })
    return inputs


def _trace_summary(result: dict) -> dict:
    trace_path = Path(result["sft_data_path"]).resolve()
    trace = _load(trace_path)
    verdict = result["final_verdict"]
    chain = trace.get("evidence_chain") or []
    metadata = trace.get("metadata") or {}
    return {
        "session_id": result["session_id"],
        "verdict": verdict.get("verdict"),
        "report": verdict.get("report"),
        "expert_calls": result.get("expert_call_count"),
        "model_turns": result.get("model_turn_count"),
        "halting_reason": result.get("halting_reason"),
        "trace_path": str(trace_path.relative_to(ROOT)),
        "executed_order": [t.get("call_id") or t.get("source") for t in chain],
        "first_tool": ((chain[0].get("call_id") or chain[0].get("source"))
                       if chain else None),
        "fast_real_guard": bool(metadata.get("fast_real_guard")),
        "fast_real_guard_checks": metadata.get("fast_real_guard_checks") or [],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--first-look", action="store_true",
                        help="enable the fast-only FIRST LOOK prompt variant")
    parser.add_argument("--trufor-results", type=Path, default=None,
                        help="reuse an existing TruFor result cache directory")
    parser.add_argument("--adapter", type=Path, default=None,
                        help="LoRA adapter directory; Base leaves this unset")
    args = parser.parse_args()
    if args.adapter:
        default = ROOT / "sft_data/autosplice_visible_fast_20261201/lora_eval"
    else:
        default = (ROOT / "sft_data/autosplice_visible_fast_20261201/fast_first_look_run"
                   if args.first_look else DEFAULT_OUT)
    out = (args.out or default).resolve()
    if out.exists():
        raise SystemExit(f"output already exists: {out}")
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    (out / "traces").mkdir(parents=True)
    trufor_results = (args.trufor_results.resolve()
                      if args.trufor_results else out / "trufor_raw")
    trufor_results.mkdir(parents=True, exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(trufor_results)

    inputs = _build_inputs()
    if len(inputs) != 24:
        raise SystemExit(f"expected 24 images (10 pairs + 2 known pairs), got {len(inputs)}")
    (out / "inputs.json").write_text(
        json.dumps(inputs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor"),
        request_mode="fast", fast_real_guard=False,
        fast_first_look=args.first_look,
        adapter_path=(str(args.adapter.resolve()) if args.adapter else None))
    run_meta = {
        "schema": "autosplice_visible_fast_run/1",
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "out": str(out.relative_to(ROOT)),
        "model": getattr(fsm._mllm, "name", "qwen"),
        "request_mode": "fast",
        "tools": ["probe", "trufor"],
        "greedy": True,
        "inference_mode": "non-thinking",
        "fast_real_guard": False,
        "fast_first_look": bool(args.first_look),
        "adapter": (str(args.adapter.resolve().relative_to(ROOT))
                    if args.adapter else None),
        "trufor_results": str(trufor_results.relative_to(ROOT)),
        "n_inputs": len(inputs),
        "selection": "10 exact-mask suspicious pairs + 2 known reference pairs",
    }
    (out / "run_meta.json").write_text(
        json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    records = []
    for index, item in enumerate(inputs, 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        started = time.perf_counter()
        print(f"[{index}/{len(inputs)}] {item['sample_id']} ...", flush=True)
        try:
            result = fsm.run(str(ROOT / item["path"]),
                             ground_truth=item["ground_truth"])
            elapsed = time.perf_counter() - started
            view = _trace_summary(result)
            record = {**item, **view, "elapsed_s": round(elapsed, 2),
                      "error": None}
        except Exception as exc:  # keep the rest of the batch diagnosable
            elapsed = time.perf_counter() - started
            record = {**item, "error": f"{type(exc).__name__}: {exc}",
                      "verdict": None, "elapsed_s": round(elapsed, 2)}
            print(f"    ERROR {record['error']}", flush=True)
        records.append(record)
        with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"    verdict={record.get('verdict')} calls={record.get('expert_calls')} "
              f"order={record.get('executed_order')} {record['elapsed_s']:.1f}s",
              flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run_meta["finished_at"] = datetime.now().isoformat(timespec="seconds")
    (out / "run_meta.json").write_text(
        json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out}")


if __name__ == "__main__":
    main()
