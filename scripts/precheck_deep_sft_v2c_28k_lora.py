#!/usr/bin/env python3
"""Real 28k LoRA training precheck on the v2c slices (4 optimization steps).

This is a precheck, not a training run: it loads the original
Qwen3-VL-8B-Instruct snapshot, creates a fresh LoRA adapter with the requested
rank/alpha, and runs the planned optimization steps on the longest v2c slice
(ByteDance, 26,163 tokens) plus the 60430 ``call_pim`` slice.  The message
assembly, processor call, target-only labels and loss follow the v2c dry-run
and the Qwen3-VL smoke (`scripts/train_lora_candidate_smoke.py`), which is the
actual training loading flow used on this box.

``--only call`` skips the long slice entirely, so a short-input step can be
tested in a separate process after a long-input OOM.

The script refuses to truncate: every slice must fit ``--max-length`` before
the model is loaded.  On OOM or any other error it writes a partial result
with the failure stage, memory counters and completed steps, then exits 2 so
the caller can decide how to adjust.

Usage (GPU authorized by the user for this precheck):
  FORENSIC_ALLOW_GPU=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
    python scripts/precheck_deep_sft_v2c_28k_lora.py
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_forensic_prompt  # noqa: E402
from mllm.qwen3_client import MODEL_ID, MODEL_REVISION  # noqa: E402
from scripts.train_lora_g4 import assistant_spans  # noqa: E402
from scripts.train_lora_candidate_smoke import (  # noqa: E402
    _compute_loss,
    _snapshot,
)

OUT = ROOT / "sft_data/deep_sft_v2c_20261207"
DATA = OUT / "candidates_v2c_full.json"
SYSTEM = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
LORA_TARGETS = ("q_proj", "k_proj", "v_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_messages(sample: dict):
    """Same assembly as dry_run_deep_sft_v2c.py; images keep their order."""
    from PIL import Image

    messages = [{"role": "system", "content": SYSTEM}]
    images = []
    image_paths = []
    for index, turn in enumerate(sample["conversations"]):
        value = turn.get("value", "")
        if turn.get("from") != "user":
            messages.append({"role": "assistant", "content": value})
            continue
        content = []
        if index == 0 and "<image>" in value:
            absolute = ROOT / sample["image_path"]
            image = Image.open(absolute).convert("RGB")
            images.append(image)
            image_paths.append(str(absolute))
            content.append({"type": "image", "image": image})
            value = value.replace("<image>\n", "").replace("<image>", "")
        for path in turn.get("image_paths") or []:
            absolute = ROOT / path
            image = Image.open(absolute).convert("RGB")
            images.append(image)
            image_paths.append(str(absolute))
            content.append({"type": "image", "image": image})
        content.append({"type": "text", "text": value})
        messages.append({"role": "user", "content": content})
    return messages, images, image_paths


def _evidence_turns(sample: dict) -> list[dict]:
    turns = []
    for turn in sample["conversations"]:
        if turn.get("from") != "user":
            continue
        value = (turn.get("value") or "").lstrip()
        if not value.startswith("{"):
            continue
        try:
            payload = json.loads(value)
        except ValueError:
            continue
        if isinstance(payload, dict):
            turns.append(payload)
    return turns


def encode_sample(processor, sample: dict, max_length: int) -> dict:
    """Tokenize one slice and build target-only labels; assert the contract."""
    import torch

    tokenizer = getattr(processor, "tokenizer", processor)
    messages, images, image_paths = build_messages(sample)
    text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=False,
        enable_thinking=False)
    encoded = processor(text=[text], images=images, return_tensors="pt",
                        padding=True)
    input_ids = encoded["input_ids"][0]
    token_count = int(input_ids.numel())
    if token_count > max_length:
        raise SystemExit(
            f"{sample['sample_id']}: {token_count} tokens > max_length "
            f"{max_length}; refusing truncation")

    spans = assistant_spans(input_ids.tolist(), tokenizer)
    target_index = int(sample["target_assistant_index"])
    if target_index != len(spans) - 1:
        raise SystemExit(
            f"{sample['sample_id']}: target assistant index {target_index} "
            f"is not the last assistant turn ({len(spans)} spans)")
    start, stop = spans[target_index]
    labels = torch.full_like(encoded["input_ids"], -100)
    labels[0, start:stop] = input_ids[start:stop]
    supervised = int((labels != -100).sum())
    decoded = tokenizer.decode(input_ids[start:stop],
                               skip_special_tokens=False)

    target_text = sample["target_text"].strip()
    if target_text not in decoded.strip():
        raise SystemExit(
            f"{sample['sample_id']}: target text not found in supervised span")

    evidence = _evidence_turns(sample)
    experts = [str(item.get("expert") or "") for item in evidence]
    info = {
        "sample_id": sample["sample_id"],
        "target_action": sample["target_action"],
        "target_assistant_index": target_index,
        "input_tokens": token_count,
        "max_length": max_length,
        "truncated": False,
        "images": len(images),
        "image_paths": image_paths,
        "assistant_turns": len(spans),
        "target_span": [start, stop],
        "supervised_tokens": supervised,
        "target_in_loss": supervised > 0,
        "decoded_target_head": decoded[:120],
        "decoded_target_tail": decoded[-160:],
        "evidence_turns": len(evidence),
        "evidence_experts": experts,
        "evidence_ids": [str(item.get("evidence_id") or "")
                         for item in evidence],
        "target_text_present_in_labels": True,
    }

    if sample["target_action"] == "call_pim":
        # `<call_pim></call_pim>` merges `><` into one token, so match the
        # stable `<call_pim` prefix rather than the standalone encoding.
        call_ids = tokenizer.encode("<call_pim", add_special_tokens=False)
        ids = input_ids.tolist()
        occurrences = sum(
            1 for offset in range(start, stop - len(call_ids) + 1)
            if ids[offset:offset + len(call_ids)] == call_ids)
        if "<call_pim>" not in decoded or occurrences < 1:
            raise SystemExit(
                f"{sample['sample_id']}: <call_pim> not in supervised labels")
        if experts != ["trufor"]:
            raise SystemExit(
                f"{sample['sample_id']}: pre-call evidence is not TruFor-only: "
                f"{experts}")
        pim_images = [path for path in image_paths if "pim" in path.lower()]
        if pim_images:
            raise SystemExit(
                f"{sample['sample_id']}: PIM image in pre-call input: {pim_images}")
        if any("E-e2e3e80453" in path for path in image_paths):
            raise SystemExit(
                f"{sample['sample_id']}: PIM evidence image in pre-call input")
        if len(image_paths) != 4:
            raise SystemExit(
                f"{sample['sample_id']}: expected original + 3 TruFor images, "
                f"got {len(image_paths)}")
        info.update({
            "call_pim_label_tokens": len(call_ids),
            "call_pim_label_occurrences": occurrences,
            "pre_call_only_trufor": True,
            "pim_evidence_in_input": False,
        })
    return {
        "sample": sample,
        "batch": encoded,
        "labels": labels,
        "info": info,
    }


def _vision_module(model):
    for name, module in model.named_modules():
        if "vision" in type(module).__name__.lower() and hasattr(module, "forward"):
            return name, module
    return None, None


def freeze_vision_backward(model) -> dict:
    """Keep the frozen vision tower out of the backward graph (as in smoke)."""
    import torch

    name, visual = _vision_module(model)
    if visual is None:
        raise SystemExit("no vision tower found to detach")
    original = visual.forward

    def forward_without_grad(*args, **kwargs):
        with torch.no_grad():
            return original(*args, **kwargs)

    visual.forward = forward_without_grad
    params = list(visual.parameters())
    return {
        "module": name,
        "parameters": sum(p.numel() for p in params),
        "requires_grad_true": sum(1 for p in params if p.requires_grad),
    }


def lora_stats(model) -> dict:
    import torch

    total_sq = 0.0
    tensors = 0
    b_tensors = 0
    b_nonzero = 0
    with torch.no_grad():
        for name, parameter in model.named_parameters():
            if "lora_" not in name:
                continue
            tensors += 1
            detached = parameter.detach().float()
            total_sq += float(detached.pow(2).sum())
            if "lora_B" in name:
                b_tensors += 1
                if float(detached.abs().sum()) > 0:
                    b_nonzero += 1
    return {
        "lora_tensors": tensors,
        "lora_param_norm": round(total_sq ** 0.5, 6),
        "lora_B_tensors": b_tensors,
        "lora_B_nonzero": b_nonzero,
    }


def grad_stats(model) -> dict:
    import torch

    tensors = 0
    nonzero = 0
    total_sq = 0.0
    with torch.no_grad():
        for name, parameter in model.named_parameters():
            if "lora_" not in name or parameter.grad is None:
                continue
            tensors += 1
            grad = parameter.grad.detach().float()
            norm = float(grad.norm())
            if norm > 0:
                nonzero += 1
            total_sq += norm * norm
    return {
        "lora_grad_tensors": tensors,
        "lora_grad_nonzero": nonzero,
        "lora_grad_norm": round(total_sq ** 0.5, 6),
    }


def run_step(model, optimizer, item: dict, step_index: int, torch) -> dict:
    batch = {key: (value.to(model.device) if hasattr(value, "to") else value)
             for key, value in item["batch"].items()}
    batch["labels"] = item["labels"].to(model.device)

    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    allocated_before = torch.cuda.memory_allocated()
    reserved_before = torch.cuda.memory_reserved()
    started = time.perf_counter()
    loss = _compute_loss(model, batch)
    loss.backward()
    grads = grad_stats(model)
    optimizer.step()
    optimizer.zero_grad(set_to_none=True)
    torch.cuda.synchronize()
    seconds = round(time.perf_counter() - started, 3)
    peak_alloc = torch.cuda.max_memory_allocated()
    peak_reserved = torch.cuda.max_memory_reserved()

    record = {
        "step": step_index,
        "sample_id": item["sample"]["sample_id"],
        "target_action": item["sample"]["target_action"],
        "loss": round(float(loss.detach()), 6),
        "loss_finite": bool(torch.isfinite(loss).item()),
        "seconds": seconds,
        "allocated_before_gb": round(allocated_before / 1e9, 3),
        "reserved_before_gb": round(reserved_before / 1e9, 3),
        "peak_allocated_gb": round(peak_alloc / 1e9, 3),
        "peak_reserved_gb": round(peak_reserved / 1e9, 3),
        "input_tokens": item["info"]["input_tokens"],
        "images": item["info"]["images"],
        "supervised_tokens": item["info"]["supervised_tokens"],
        **grads,
        **lora_stats(model),
    }
    del batch
    gc.collect()
    return record


def load_model(rank: int, alpha: int, dropout: float):
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import Qwen3VLForConditionalGeneration

    snapshot = _snapshot()
    started = time.perf_counter()
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        snapshot, dtype=torch.bfloat16, device_map="auto",
        local_files_only=True)
    load_seconds = round(time.perf_counter() - started, 2)
    model.config.use_cache = False
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    config = LoraConfig(
        r=rank, lora_alpha=alpha, lora_dropout=dropout, bias="none",
        task_type="CAUSAL_LM", target_modules=list(LORA_TARGETS))
    model = get_peft_model(model, config)
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False})
    vision = freeze_vision_backward(model)
    model.train()

    lora_names = [name for name, parameter in model.named_parameters()
                  if "lora_" in name]
    if any("visual" in name for name in lora_names):
        raise SystemExit(
            "LoRA matched the vision tower: "
            f"{[n for n in lora_names if 'visual' in n][:3]}")
    if not all("language_model" in name for name in lora_names):
        raise SystemExit("LoRA matched modules outside the language model")
    modules = {}
    for name, _module in model.named_modules():
        if "lora_A" in name:
            modules[name] = True
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    info = {
        "snapshot": snapshot,
        "load_seconds": load_seconds,
        "dtype": str(next(model.parameters()).dtype),
        "device": str(model.device),
        "hf_device_map": getattr(model, "hf_device_map", None),
        "gradient_checkpointing": bool(model.is_gradient_checkpointing),
        "vision": vision,
        "lora_modules": len(modules),
        "lora_param_tensors": len(lora_names),
        "trainable_parameters": int(trainable),
        "all_lora_in_language_model": True,
        "lora_in_vision": False,
        "allocated_after_load_gb": round(
            torch.cuda.memory_allocated() / 1e9, 3),
        "reserved_after_load_gb": round(
            torch.cuda.memory_reserved() / 1e9, 3),
    }
    model.print_trainable_parameters()
    return model, info


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-length", type=int, default=28000)
    parser.add_argument("--rank", type=int, default=32)
    parser.add_argument("--alpha", type=int, default=64)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--byte-steps", type=int, default=3)
    parser.add_argument("--call-steps", type=int, default=1)
    parser.add_argument("--only", choices=("both", "byte", "call"),
                        default="both",
                        help="which slice(s) to encode and train on")
    parser.add_argument("--output-dir", default=str(OUT))
    args = parser.parse_args()

    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    import torch

    if not torch.cuda.is_available():
        raise SystemExit("CUDA unavailable")

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    byte_steps = args.byte_steps if args.only in ("both", "byte") else 0
    call_steps = args.call_steps if args.only in ("both", "call") else 0
    payload = {
        "schema": "deep_sft_v2c_precheck_28k/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "status": "running",
        "source": str(DATA.relative_to(ROOT)),
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION},
        "requested_config": {
            "rank": args.rank, "alpha": args.alpha,
            "dropout": args.dropout, "lr": args.lr,
            "target_modules": list(LORA_TARGETS),
            "max_length": args.max_length,
            "micro_batch": 1, "grad_accum": 1,
            "only": args.only,
            "byte_steps": byte_steps, "call_steps": call_steps,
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
        "data": {},
        "model_info": {},
        "steps": [],
        "failures": [],
    }

    stage = "init"

    def write():
        (out / "precheck_28k_lora.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    try:
        from transformers import Qwen3VLProcessor

        stage = "processor"
        print(f"[precheck] processor {MODEL_ID}@{MODEL_REVISION[:8]}",
              flush=True)
        processor = Qwen3VLProcessor.from_pretrained(
            _snapshot(), local_files_only=True)
        stage = "data"
        slices = {row["sample_id"]: row for row in load(DATA)["slices"]}
        byte_sample = (slices["mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95"]
                       if byte_steps else None)
        call_sample = (slices["autosplice__60430__1__q95__call_pim"]
                       if call_steps else None)

        items = {}
        for sample in (byte_sample, call_sample):
            if sample is None:
                continue
            item = encode_sample(processor, sample, args.max_length)
            items[sample["sample_id"]] = item
            payload["data"][sample["sample_id"]] = item["info"]
            print(f"[data] {json.dumps(item['info'], ensure_ascii=False)}",
                  flush=True)
        write()

        stage = "model_load"
        model, model_info = load_model(args.rank, args.alpha, args.dropout)
        payload["model_info"] = model_info
        print(f"[model] {json.dumps(model_info, ensure_ascii=False)}",
              flush=True)
        stage = "optimizer"
        optimizer = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad], lr=args.lr)
        payload["effective_config"] = {
            "rank": args.rank, "alpha": args.alpha,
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
            "only": args.only,
            "steps": byte_steps + call_steps,
        }
        write()

        step_index = 0
        for _ in range(byte_steps):
            step_index += 1
            stage = f"step_{step_index}_forward_backward"
            record = run_step(model, optimizer,
                              items[byte_sample["sample_id"]], step_index, torch)
            payload["steps"].append(record)
            print(f"[step {step_index}] {json.dumps(record, ensure_ascii=False)}",
                  flush=True)
            write()
        for _ in range(call_steps):
            step_index += 1
            stage = f"step_{step_index}_forward_backward"
            record = run_step(model, optimizer,
                              items[call_sample["sample_id"]], step_index, torch)
            payload["steps"].append(record)
            print(f"[step {step_index}] {json.dumps(record, ensure_ascii=False)}",
                  flush=True)
            write()

        payload["status"] = "passed"
        payload["summary"] = {
            "steps": len(payload["steps"]),
            "losses": [row["loss"] for row in payload["steps"]],
            "mean_seconds": round(
                sum(row["seconds"] for row in payload["steps"])
                / len(payload["steps"]), 3),
            "peak_allocated_gb": max(
                row["peak_allocated_gb"] for row in payload["steps"]),
            "peak_reserved_gb": max(
                row["peak_reserved_gb"] for row in payload["steps"]),
            "lora_B_nonzero_last": payload["steps"][-1]["lora_B_nonzero"],
            "lora_B_tensors": payload["steps"][-1]["lora_B_tensors"],
            "lora_param_norm_last": payload["steps"][-1]["lora_param_norm"],
        }
        write()
        print(f"[done] {json.dumps(payload['summary'], ensure_ascii=False)}",
              flush=True)
    except Exception as exc:  # noqa: BLE001
        payload["status"] = "failed"
        payload["failure"] = {
            "error": repr(exc),
            "traceback": traceback.format_exc(),
            "completed_steps": len(payload["steps"]),
            "stage": stage,
        }
        if torch.cuda.is_available():
            payload["failure"]["allocated_gb"] = round(
                torch.cuda.memory_allocated() / 1e9, 3)
            payload["failure"]["reserved_gb"] = round(
                torch.cuda.memory_reserved() / 1e9, 3)
            payload["failure"]["peak_allocated_gb"] = round(
                torch.cuda.max_memory_allocated() / 1e9, 3)
            payload["failure"]["peak_reserved_gb"] = round(
                torch.cuda.max_memory_reserved() / 1e9, 3)
        write()
        print(f"[failed] {json.dumps(payload['failure'], ensure_ascii=False)}",
              flush=True)
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
