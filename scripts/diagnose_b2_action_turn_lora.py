#!/usr/bin/env python3
"""B2 single-sample LoRA diagnosis: supervise the whole PIM-call turn.

The training sequence stops at the end of the assistant turn that decides to
call PIM.  Loss covers that whole turn (planning + `<call_pim>`), not just the
call tag.  Evaluation gives Base and the reloaded adapter the same prefix --
through the TruFor evidence and the generic local-review hint -- and lets each
free-generate the first action and its stated reason.
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_forensic_prompt  # noqa: E402
import scripts.diagnose_single_sample_lora as D  # noqa: E402

SAMPLE_ID = "autosplice__40745__1__q95"
OUT_DIR = ROOT / "sft_data/sft_deep_local_20261202/single_b2_actionturn_40step"

# The target assistant turn is index 8; cut=9 keeps it.  Generation stops at
# the preceding user turn (the generic local-review hint), index 7.
TARGET_CUT = 9
GENERATION_CUT = 8
ACTION_TAG = "<call_pim>"


def _load_resume_model(adapter: str):
    """Load Base Qwen + an existing LoRA adapter and keep it trainable."""
    import torch
    from peft import PeftModel
    from transformers import Qwen3VLForConditionalGeneration, Qwen3VLProcessor
    snapshot = D.T._snapshot()
    processor = Qwen3VLProcessor.from_pretrained(snapshot, local_files_only=True)
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        snapshot, dtype=torch.bfloat16, device_map="auto",
        local_files_only=True)
    model.config.use_cache = False
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    model = PeftModel.from_pretrained(
        model, str(Path(adapter).resolve()), is_trainable=True)
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False})
    D.T._freeze_vision_backward(model)
    model.train()
    return model, processor


def _layout(processor, tokenizer, sample: dict) -> dict:
    encoded, _ = D._encode(processor, sample, TARGET_CUT)
    ids = encoded["input_ids"][0].tolist()
    spans = D.assistant_spans(ids, tokenizer)
    if len(spans) != 3:
        raise SystemExit(f"expected 3 assistant turns in prefix, got {len(spans)}")
    start, stop = spans[-1]
    text = tokenizer.decode(ids[start:stop])
    if "<planning>" not in text or ACTION_TAG not in text:
        raise SystemExit("last assistant turn is not the PIM-call turn")
    if "Tool Target & Hypothesis" not in text:
        raise SystemExit("PIM-call turn lacks the hypothesis line")
    generation, _ = D._encode(
        processor, sample, GENERATION_CUT, add_generation_prompt=True)
    return {
        "schema": "single_b2_action_turn_layout/1",
        "sample_id": SAMPLE_ID,
        "training_cut": TARGET_CUT,
        "generation_cut": GENERATION_CUT,
        "input_tokens": len(ids),
        "generation_prompt_tokens": int(generation["input_ids"].numel()),
        "assistant_spans": spans,
        "target": {
            "span": [start, stop],
            "token_count": stop - start,
            "text": text,
            "has_planning": True,
            "has_call_pim": True,
        },
        "masked_tokens": len(ids) - (stop - start),
        "supervised_tokens": stop - start,
        "generation_prefix": "through the TruFor evidence, session state and "
                             "generic local-review hint; no B2-specific reason "
                             "or call tag is prefilled",
    }


def _labels_for(ids: list[int], span) -> "object":
    import torch
    labels = torch.full((1, len(ids)), -100, dtype=torch.long)
    start, stop = span
    labels[0, start:stop] = torch.tensor(ids[start:stop], dtype=torch.long)
    return labels


def _reason_flags(text: str) -> dict:
    low = text.lower()
    gap_phrases = [term for term in (
        "覆盖不足", "没有覆盖", "未覆盖", "覆盖不到", "只覆盖", "只测到",
        "漏掉", "没测到", "does not cover", "only covers", "missing")
        if term in low]
    regions_missing = [term for term in (
        "空白", "横牌", "菱形", "blank", "diamond") if term in low]
    regions_covered = [term for term in ("箭头", "arrow") if term in low]
    return {
        "mentions_pim": "pim" in low or "call_pim" in low,
        "mentions_coverage": "覆盖" in low or "cover" in low,
        "coverage_gap_phrases": gap_phrases,
        "says_coverage_gap": bool(gap_phrases),
        "mentions_covered_arrow": bool(regions_covered),
        "mentions_missing_blank_or_diamond": bool(regions_missing),
        "missing_region_terms": regions_missing,
        "reason_matches_gold": bool(gap_phrases and regions_missing),
    }


def _generate_and_judge(model, processor, sample: dict) -> dict:
    encoded, _ = D._encode(
        processor, sample, GENERATION_CUT, add_generation_prompt=True)
    text = D._generate(model, processor, encoded, 320)
    calls = re.findall(r"<call_(probe|trufor|pim)>", text)
    flags = _reason_flags(text)
    return {
        "generation_prompt": "through TruFor evidence + state + generic hint",
        "calls": calls,
        "first_call": calls[0] if calls else None,
        "contains_call_pim": ACTION_TAG in text,
        "text": text,
        "reason_flags": flags,
    }


def _turn_loss(model, processor, sample: dict, layout: dict) -> dict:
    import torch
    encoded, _ = D._encode(processor, sample, TARGET_CUT)
    encoded["_tokenizer"] = processor.tokenizer
    encoded = D._to_device(encoded, model.device)
    span = layout["target"]["span"]
    with torch.no_grad():
        _total, per_target = D._masked_targets(
            model, encoded, {"action_turn": {"span": span}})
    item = per_target["action_turn"]
    return {
        "prefix_tokens": layout["input_tokens"],
        "span": span,
        "token_count": layout["target"]["token_count"],
        "mean_loss": item["mean_loss"],
        "mean_prob": item["mean_prob"],
        "min_prob": item["min_prob"],
        "sum_logprob": item["sum_logprob"],
        "seq_prob": item["seq_prob"],
        "tokens": item["tokens"],
    }


def phase_dry_run(args) -> int:
    sample = D._load_sample()
    processor, tokenizer, _snapshot = D._processor()
    layout = _layout(processor, tokenizer, sample)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "target_layout.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "input_tokens": layout["input_tokens"],
        "generation_prompt_tokens": layout["generation_prompt_tokens"],
        "target_span": layout["target"]["span"],
        "target_tokens": layout["target"]["token_count"],
        "supervised_tokens": layout["supervised_tokens"],
        "masked_tokens": layout["masked_tokens"],
        "target_head": layout["target"]["text"][:160],
    }, ensure_ascii=False, indent=2))
    return 0


def phase_train(args) -> int:
    import torch
    sample = D._load_sample()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    processor, tokenizer, snapshot = D._processor()
    layout = _layout(processor, tokenizer, sample)
    encoded, _ = D._encode(processor, sample, TARGET_CUT)
    ids = encoded["input_ids"][0].tolist()
    labels = _labels_for(ids, layout["target"]["span"])
    encoded["labels"] = labels
    encoded["_tokenizer"] = tokenizer
    supervised = int((labels != -100).sum())
    if supervised != layout["supervised_tokens"]:
        raise SystemExit(f"mask count {supervised} != {layout['supervised_tokens']}")
    mask = {
        "supervised_tokens": supervised,
        "masked_tokens": int((labels == -100).sum()),
        "span": layout["target"]["span"],
        "target_head": layout["target"]["text"][:240],
        "only_target_turn_supervised": True,
    }
    (out / "loss_mask.json").write_text(
        json.dumps(mask, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[mask] supervised={supervised}, masked={mask['masked_tokens']}, "
          f"span={layout['target']['span']}", flush=True)

    if args.resume_adapter:
        model, processor = _load_resume_model(args.resume_adapter)
    else:
        model, processor = D._load_model(None, train=True)
    device = model.device
    encoded = D._to_device(encoded, device)
    before = D._weight_snapshot(model)
    model.eval()
    with torch.no_grad():
        custom, initial_targets = D._masked_targets(
            model, encoded, {"action_turn": {"span": layout["target"]["span"]}})
        standard, standard_logits, standard_positions = D._sliced_standard_loss(
            model, encoded, {"action_turn": {"span": layout["target"]["span"]}})
    model.train()
    crosscheck = {
        "custom_masked_loss": round(float(custom), 8),
        "standard_sliced_loss": round(standard, 8),
        "difference": round(float(custom) - standard, 8),
        "standard_logits_kept": standard_logits,
        "positions": standard_positions,
    }

    optimizer = torch.optim.SGD(
        [param for param in model.parameters() if param.requires_grad],
        lr=args.lr)
    steps = []
    first_grad = None
    for step in range(args.steps):
        total, per_target = D._masked_targets(
            model, encoded, {"action_turn": {"span": layout["target"]["span"]}})
        total.backward()
        stats = D._grad_stats(model)
        if step == 0:
            first_grad = stats
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        item = per_target["action_turn"]
        steps.append({
            "step": step + 1,
            "loss": round(float(total), 6),
            "mean_prob": item["mean_prob"],
            "min_prob": item["min_prob"],
            "grad_total_norm": stats["total_grad_norm"],
        })
        global_step = args.start_step + step + 1
        total_steps = args.total_steps or (args.start_step + args.steps)
        if global_step % 5 == 0 or step == 0:
            print(f"[train] step {global_step}/{total_steps} "
                  f"loss={steps[-1]['loss']:.6f} "
                  f"prob={steps[-1]['mean_prob']:.6f} "
                  f"grad={steps[-1]['grad_total_norm']:.4g}", flush=True)
        gc.collect()

    after = D._weight_snapshot(model)
    delta = D._weight_delta(before, after)
    model.eval()
    with torch.no_grad():
        final_total, final_targets = D._masked_targets(
            model, encoded, {"action_turn": {"span": layout["target"]["span"]}})
    adapter = out / "adapter"
    model.save_pretrained(adapter)
    processor.save_pretrained(adapter)

    result = {
        "schema": "single_b2_action_turn_train/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "sample_id": SAMPLE_ID,
        "model": {"id": D.T.MODEL_ID, "revision": D.T.MODEL_REVISION,
                  "snapshot": snapshot},
        "config": {
            "steps": args.steps, "lr": args.lr, "rank": 16, "alpha": 32,
            "dropout": 0.05, "optimizer": "sgd",
            "target_modules": list(D.T.LORA_TARGETS),
            "max_length": args.max_length,
            "supervision": "whole assistant turn after TruFor: planning + call_pim",
            "target_cut": TARGET_CUT,
            "generation_cut": GENERATION_CUT,
            "start_step": args.start_step,
            "additional_steps": args.steps,
            "total_steps": args.total_steps or (args.start_step + args.steps),
            "resume_adapter": (str(Path(args.resume_adapter).resolve())
                               if args.resume_adapter else None),
        },
        "layout": layout,
        "loss_mask": mask,
        "loss_crosscheck": crosscheck,
        "initial_target": initial_targets["action_turn"],
        "first_step_gradients": first_grad,
        "weight_delta": delta,
        "steps": steps,
        "final_target": final_targets["action_turn"],
        "adapter": str(adapter),
    }
    (out / "training_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "training_config.json").write_text(
        json.dumps({"schema": "single_b2_action_turn_config/1",
                    **result["config"], "sample_id": SAMPLE_ID,
                    "adapter": str(adapter)},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "adapter": str(adapter),
        "loss_crosscheck": crosscheck,
        "initial_target": {k: initial_targets["action_turn"][k]
                           for k in ("mean_loss", "mean_prob", "min_prob")},
        "final_target": {k: final_targets["action_turn"][k]
                         for k in ("mean_loss", "mean_prob", "min_prob")},
        "first_step_gradients": {
            "any_grad": first_grad["any_grad"],
            "total_grad_norm": first_grad["total_grad_norm"],
            "nonzero_tensors": sum(1 for row in first_grad["parameters"]
                                   if row.get("grad_nonzero")),
            "total_tensors": len(first_grad["parameters"]),
        },
        "weight_delta": {
            "total_delta_l2": delta["total_delta_l2"],
            "changed_elements": delta["changed_elements"],
        },
    }, ensure_ascii=False, indent=2))
    return 0


def phase_eval(args) -> int:
    sample = D._load_sample()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    processor, tokenizer, _snapshot = D._processor()
    layout = _layout(processor, tokenizer, sample)
    model, processor = D._load_model(args.adapter, train=False)
    arm = args.arm or ("adapter" if args.adapter else "base")
    teacher = _turn_loss(model, processor, sample, layout)
    generation = _generate_and_judge(model, processor, sample)
    gold_text = sample["conversations"][TARGET_CUT - 1]["value"]
    result = {
        "schema": "single_b2_action_turn_eval/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "sample_id": SAMPLE_ID,
        "arm": arm,
        "adapter": str(Path(args.adapter).resolve()) if args.adapter else None,
        "layout": layout,
        "teacher_forced_turn": teacher,
        "generation": generation,
        "gold_turn": {
            "text": gold_text,
            "reason_flags": _reason_flags(gold_text),
        },
    }
    (out / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "arm": arm,
        "teacher_forced_turn_loss": teacher["mean_loss"],
        "teacher_forced_turn_prob": teacher["mean_prob"],
        "teacher_forced_min_prob": teacher["min_prob"],
        "first_call": generation["first_call"],
        "calls": generation["calls"],
        "contains_call_pim": generation["contains_call_pim"],
        "reason_flags": generation["reason_flags"],
        "generated_head": generation["text"][:600],
        "gold_reason_flags": result["gold_turn"]["reason_flags"],
    }, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("dry-run", "train", "eval"),
                        required=True)
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    parser.add_argument("--adapter", default=None)
    parser.add_argument("--arm", default=None)
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--max-length", type=int, default=14000)
    parser.add_argument("--resume-adapter", default=None,
                        help="continue training from an existing B2 action-turn adapter")
    parser.add_argument("--start-step", type=int, default=0,
                        help="global step count already completed before this run")
    parser.add_argument("--total-steps", type=int, default=None,
                        help="global step target for logging")
    args = parser.parse_args()
    D.T.SYSTEM_PROMPT = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep")
    if args.phase in ("train", "eval"):
        if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
            raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    if args.phase == "dry-run":
        return phase_dry_run(args)
    if args.phase == "train":
        return phase_train(args)
    return phase_eval(args)


if __name__ == "__main__":
    raise SystemExit(main())
