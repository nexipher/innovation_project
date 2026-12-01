#!/usr/bin/env python3
"""Run one deep arm on the six-image PIM acceptance set.

Arm 1: PROBE + TruFor.  Arm 2: PROBE + TruFor + optional PIM.  Both use
FIRST LOOK + LAST CHECK, base Qwen deep, one image at a time.  Masks are
used only after the session for offline PIM scoring.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
BASE = ROOT / "sft_data/pim_acceptance_20261201"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _pim_iou(expert, mask_path: str):
    if expert is None or getattr(expert, "_last_map", None) is None:
        return None
    prob = np.asarray(expert._last_map, dtype=np.float32)
    mask = np.asarray(Image.open(ROOT / mask_path).convert("L")) > 0
    if prob.shape != mask.shape:
        mask = cv2.resize(mask.astype(np.uint8), (prob.shape[1], prob.shape[0]),
                          interpolation=cv2.INTER_NEAREST) > 0
    pred = prob >= 0.5
    tp = int((pred & mask).sum())
    fp = int((pred & ~mask).sum())
    fn = int((~pred & mask).sum())
    union = tp + fp + fn
    return round(float(tp / union), 6) if union else 0.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tools", default="probe,trufor")
    parser.add_argument("--samples", type=Path, default=BASE / "samples.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    tools = tuple(t.strip() for t in args.tools.split(",") if t.strip())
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
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME",
                          "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    os.environ.setdefault("PIM_RESULTS", str(out.parent / "pim_raw"))
    os.environ["TRUFOR_RESULTS"] = str(out.parent / "trufor_raw")

    from main import build_pipeline
    from utils.logger import SessionLogger

    payload = _load(args.samples)
    samples = payload["samples"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=tools,
        request_mode="deep", first_look=True, last_check=True,
        fast_first_look=False, fast_real_guard=False)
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
        pim_token = None
        for token in chain:
            cid = token.get("call_id") or token.get("source")
            if cid and isinstance(token.get("raw_metric"), (int, float)):
                scores[cid] = token["raw_metric"]
            if cid == "pim":
                pim_token = token
        pim_expert = fsm._experts.get("pim_expert")
        pim_iou = _pim_iou(pim_expert, sample["mask_path"]) if sample["mask_path"] else None
        pim_stats = (pim_token or {}).get("map_stats") or {}
        record = {
            **sample,
            "record_schema": "pim_acceptance6/1",
            "arm": "pim" if "pim" in tools else "trufor",
            "tools": list(tools),
            "first_tool": order[0] if order else None,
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
            "last_check_checks": metadata.get("last_check_checks") or [],
            "preclose_checks": metadata.get("preclose_checks") or [],
            "pim_called": pim_token is not None,
            "pim_raw_metric": (pim_token or {}).get("raw_metric"),
            "pim_score_available": (pim_token or {}).get("score_available"),
            "pim_map_stats": pim_stats,
            "pim_iou": pim_iou,
            "pim_artifacts": (pim_token or {}).get("visual_artifacts") or [],
            "pim_layout": (pim_token or {}).get("model_image_layout") or {},
        }
        records.append(record)
        print(f"[{index}/{len(samples)}] {sample['variant']} {sample['pair_id']} "
              f"{record['verdict']} order={order} pim={record['pim_called']} "
              f"iou={pim_iou} {elapsed:.1f}s", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "run_meta.json").write_text(json.dumps({
        "schema": "pim_acceptance6/1",
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "request_mode": "deep",
        "tools": list(tools),
        "first_look": True,
        "last_check": True,
        "n": len(records),
        "samples": str(args.samples.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
