#!/usr/bin/env python3
"""Train the v2c LoRA for 2 epochs (40 optimizer steps) on the 48 GB vGPU.

The data, message assembly, target-only labels, model loading and per-step
optimizer path are the ones validated by the §14.105/§14.106 precheck:
original Qwen3-VL-8B-Instruct, language-side q/k/v/o + gate/up/down only,
rank 32 / alpha 64, dropout 0.05, AdamW lr 1e-4, BF16, gradient checkpointing,
micro-batch 1, gradient accumulation 1, max_length 28,000, full expert images.

The final adapter, run config, per-step JSONL log and summary are written to
the output directory.  On failure the script records the stage, completed
steps and memory counters, then exits 2.

Usage (GPU authorized by the user for this run):
  FORENSIC_ALLOW_GPU=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    python scripts/train_deep_sft_v2c_lora.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import traceback
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mllm.qwen3_client import MODEL_ID, MODEL_REVISION  # noqa: E402
from scripts.precheck_deep_sft_v2c_28k_lora import (  # noqa: E402
    DATA,
    LORA_TARGETS,
    encode_sample,
    load_model,
    run_step,
)
from scripts.train_lora_candidate_smoke import _snapshot  # noqa: E402

DEFAULT_OUT = ROOT / "sft_data/deep_sft_v2c_lora_20261207"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def data_summary(slices: list[dict]) -> dict:
    overall = Counter()
    local = Counter()
    actions = Counter()
    classes = Counter()
    for sample in slices:
        actions[sample["target_action"]] += 1
        classes[sample["class"]] += 1
        verdict = sample.get("target_verdict") or {}
        overall[verdict.get("verdict") or "call_only"] += 1
        local[verdict.get("local_manipulation") or "call_only"] += 1
    return {
        "slices": len(slices),
        "target_actions": dict(actions),
        "classes": dict(classes),
        "overall_targets": dict(overall),
        "local_targets": dict(local),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=str(DATA))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--rank", type=int, default=32)
    parser.add_argument("--alpha", type=int, default=64)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--max-length", type=int, default=28000)
    args = parser.parse_args()

    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    import torch

    if not torch.cuda.is_available():
        raise SystemExit("CUDA unavailable")

    data_path = Path(args.data).resolve()
    slices = load(data_path)["slices"]
    if len(slices) != 20:
        raise SystemExit(f"expected 20 v2c slices, got {len(slices)}")
    steps_planned = len(slices) * args.epochs
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    payload = {
        "schema": "deep_sft_v2c_lora_train/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "status": "running",
        "data": {
            "path": str(data_path.relative_to(ROOT)),
            "sha256": sha256(data_path),
            "summary": data_summary(slices),
        },
        "requested_config": {
            "epochs": args.epochs,
            "steps": steps_planned,
            "rank": args.rank,
            "alpha": args.alpha,
            "dropout": args.dropout,
            "lr": args.lr,
            "target_modules": list(LORA_TARGETS),
            "max_length": args.max_length,
            "micro_batch": 1,
            "grad_accum": 1,
            "dtype": "bfloat16",
            "gradient_checkpointing": True,
            "gradient_checkpointing_use_reentrant": False,
        },
        "environment": {
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "cuda_alloc_conf": os.environ.get("PYTORCH_CUDA_ALLOC_CONF", ""),
        },
        "gpu": {
            "name": torch.cuda.get_device_name(0),
            "total_gb": round(
                torch.cuda.get_device_properties(0).total_memory / 1e9, 3),
            "free_before_load_gb": round(
                torch.cuda.mem_get_info()[0] / 1e9, 3),
        },
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION},
        "steps": [],
        "failures": [],
    }
    stage = "init"

    def write_summary():
        (out / "train_summary.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    try:
        from transformers import Qwen3VLProcessor

        stage = "processor"
        processor = Qwen3VLProcessor.from_pretrained(
            _snapshot(), local_files_only=True)
        stage = "data"
        items = []
        log_path = out / "train_log.jsonl"
        log_path.write_text("", encoding="utf-8")
        for index, sample in enumerate(slices, 1):
            item = encode_sample(processor, sample, args.max_length)
            items.append(item)
            print(f"[data {index}/{len(slices)}] {sample['sample_id']} "
                  f"tokens={item['info']['input_tokens']} "
                  f"images={item['info']['images']} "
                  f"target={item['info']['supervised_tokens']}", flush=True)
        payload["data"]["encoded"] = [item["info"] for item in items]
        write_summary()

        stage = "model_load"
        model, model_info = load_model(args.rank, args.alpha, args.dropout)
        payload["model_info"] = model_info
        print(f"[model] {json.dumps(model_info, ensure_ascii=False)}",
              flush=True)
        stage = "optimizer"
        optimizer = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad], lr=args.lr)
        payload["effective_config"] = {
            "epochs": args.epochs,
            "steps": steps_planned,
            "rank": args.rank,
            "alpha": args.alpha,
            "dropout": args.dropout,
            "target_modules": list(LORA_TARGETS),
            "optimizer": "AdamW",
            "lr": args.lr,
            "betas": list(optimizer.defaults.get("betas", ())),
            "eps": optimizer.defaults.get("eps"),
            "weight_decay": optimizer.defaults.get("weight_decay"),
            "dtype": "bfloat16",
            "device_map": "auto",
            "gradient_checkpointing": True,
            "gradient_checkpointing_use_reentrant": False,
            "micro_batch": 1,
            "grad_accum": 1,
            "max_length": args.max_length,
        }
        write_summary()

        stage = "train"
        started = time.perf_counter()
        step_index = 0
        with log_path.open("a", encoding="utf-8") as log:
            for epoch in range(1, args.epochs + 1):
                for item in items:
                    step_index += 1
                    stage = f"step_{step_index}_forward_backward"
                    record = run_step(model, optimizer, item, step_index, torch)
                    record["epoch"] = epoch
                    record["steps_planned"] = steps_planned
                    payload["steps"].append(record)
                    log.write(json.dumps(record, ensure_ascii=False) + "\n")
                    log.flush()
                    print(f"[epoch {epoch}/{args.epochs} "
                          f"step {step_index}/{steps_planned}] "
                          f"{record['sample_id']} loss={record['loss']} "
                          f"{record['seconds']}s "
                          f"peak={record['peak_allocated_gb']}GB", flush=True)
                    write_summary()
        total_seconds = round(time.perf_counter() - started, 3)

        stage = "save_adapter"
        adapter_dir = out / "adapter"
        model.save_pretrained(adapter_dir)
        processor.save_pretrained(adapter_dir)
        payload["adapter"] = str(adapter_dir.relative_to(ROOT))
        payload["status"] = "passed"
        payload["summary"] = {
            "completed_steps": len(payload["steps"]),
            "steps_planned": steps_planned,
            "epochs": args.epochs,
            "losses": [row["loss"] for row in payload["steps"]],
            "loss_first": payload["steps"][0]["loss"],
            "loss_last": payload["steps"][-1]["loss"],
            "total_seconds": total_seconds,
            "mean_step_seconds": round(
                sum(row["seconds"] for row in payload["steps"])
                / len(payload["steps"]), 3),
            "max_step_seconds": max(row["seconds"] for row in payload["steps"]),
            "peak_allocated_gb": max(
                row["peak_allocated_gb"] for row in payload["steps"]),
            "peak_reserved_gb": max(
                row["peak_reserved_gb"] for row in payload["steps"]),
            "lora_B_nonzero_last": payload["steps"][-1]["lora_B_nonzero"],
            "lora_B_tensors": payload["steps"][-1]["lora_B_tensors"],
            "lora_param_norm_first": payload["steps"][0]["lora_param_norm"],
            "lora_param_norm_last": payload["steps"][-1]["lora_param_norm"],
        }
        write_summary()
        print(f"[done] {json.dumps(payload['summary'], ensure_ascii=False)}",
              flush=True)
    except Exception as exc:  # noqa: BLE001
        payload["status"] = "failed"
        failure = {
            "error": repr(exc),
            "traceback": traceback.format_exc(),
            "stage": stage,
            "completed_steps": len(payload["steps"]),
            "steps_planned": steps_planned,
        }
        if torch.cuda.is_available():
            failure["allocated_gb"] = round(
                torch.cuda.memory_allocated() / 1e9, 3)
            failure["reserved_gb"] = round(
                torch.cuda.memory_reserved() / 1e9, 3)
            failure["peak_allocated_gb"] = round(
                torch.cuda.max_memory_allocated() / 1e9, 3)
            failure["peak_reserved_gb"] = round(
                torch.cuda.max_memory_reserved() / 1e9, 3)
        payload["failures"].append(failure)
        write_summary()
        print(f"[failed] {json.dumps(failure, ensure_ascii=False)}",
              flush=True)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
