#!/usr/bin/env python3
"""Single-sample B2 LoRA diagnosis.

One approved trace (autosplice__40745__1__q95) is used to test whether LoRA
can learn two specific decisions:

  1. after the TruFor evidence, emit ``<call_pim></call_pim>``;
  2. after the PIM evidence, produce ``"local_manipulation": "Tampered"``.

Only those target tokens are supervised; the full conversation and all tool
images stay in context.  The script can dry-run the mask, train the adapter,
and evaluate Base / reloaded adapter with the same two prefixes.
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_forensic_prompt  # noqa: E402
import scripts.train_lora_candidate_smoke as T  # noqa: E402
from scripts.train_lora_g4 import assistant_spans  # noqa: E402

SAMPLE_ID = "autosplice__40745__1__q95"
DATA_DIR = ROOT / "sft_data/sft_deep_local_20261202/train_localonly_7x2"
OUT_DIR = ROOT / "sft_data/sft_deep_local_20261202/single_b2_40step"
ACTION_TEXT = "<call_pim></call_pim>"
LABEL_TEXT = "Tampered"

# Conversation cuts (half-open).  Prefix 1 stops after the local-evidence
# review hint that follows TruFor; prefix 2 stops after the post-PIM state.
PREFIX1_TARGET_CUT = 9    # turns 0..8, last is the PIM-call assistant turn
PREFIX1_GEN_CUT = 8       # turns 0..7, ends with the review hint (user)
PREFIX2_TARGET_CUT = 12   # turns 0..11, last is the verdict assistant turn
PREFIX2_GEN_CUT = 11      # turns 0..10, ends with the post-PIM state (user)


def _load_sample() -> dict:
    records = json.loads((DATA_DIR / "records.json").read_text(encoding="utf-8"))
    record = next(row for row in records if row["sample_id"] == SAMPLE_ID)
    trace = json.loads((ROOT / record["trace_path"]).read_text(encoding="utf-8"))
    return {
        "id": record["sample_id"],
        "image_path": record["image_path"],
        "source_image": record["source_image"],
        "ground_truth": record["ground_truth"],
        "call_order": record["call_order"],
        "conversations": trace["conversations"],
    }


def _processor():
    from transformers import Qwen3VLProcessor
    snapshot = T._snapshot()
    processor = Qwen3VLProcessor.from_pretrained(snapshot, local_files_only=True)
    return processor, getattr(processor, "tokenizer", processor), snapshot


def _encode(processor, sample: dict, cut: int | None,
            add_generation_prompt: bool = False):
    conversation = sample["conversations"] if cut is None else sample["conversations"][:cut]
    truncated = {**sample, "conversations": conversation}
    messages, images = T.build_messages(truncated)
    text = processor.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=add_generation_prompt,
        enable_thinking=False)
    encoded = processor(text=[text], images=images, return_tensors="pt",
                        padding=True)
    return encoded, text


def _find_unique(ids, tokenizer, text: str, lo: int, hi: int):
    sub_ids = tokenizer.encode(text, add_special_tokens=False)
    hits = [i for i in range(lo, hi - len(sub_ids) + 1)
            if ids[i:i + len(sub_ids)] == sub_ids]
    if len(hits) != 1:
        raise SystemExit(
            f"target {text!r} has {len(hits)} hits in span [{lo},{hi}); "
            "refusing ambiguous supervision")
    start = hits[0]
    return start, start + len(sub_ids), sub_ids


def _target_layout(processor, tokenizer, sample: dict) -> dict:
    full, full_text = _encode(processor, sample, None)
    ids = full["input_ids"][0].tolist()
    spans = assistant_spans(ids, tokenizer)
    if len(spans) != 4:
        raise SystemExit(f"expected 4 assistant turns, got {len(spans)}")
    action_start, action_stop, action_ids = _find_unique(
        ids, tokenizer, ACTION_TEXT, *spans[2])
    label_start, label_stop, label_ids = _find_unique(
        ids, tokenizer, LABEL_TEXT, *spans[3])
    if '"local_manipulation": "Tampered"' not in tokenizer.decode(
            ids[max(0, label_start - 12):label_stop + 12]):
        raise SystemExit("label span does not sit in the local_manipulation value")
    if "<call_pim>" not in tokenizer.decode(
            ids[max(0, action_start - 8):action_stop + 8]):
        raise SystemExit("action span does not contain the PIM call")

    # Prefix-local spans must carry the same target token ids.
    prefix1, _ = _encode(processor, sample, PREFIX1_TARGET_CUT)
    p1_ids = prefix1["input_ids"][0].tolist()
    p1_spans = assistant_spans(p1_ids, tokenizer)
    p1_start, p1_stop, _ = _find_unique(p1_ids, tokenizer, ACTION_TEXT, *p1_spans[-1])
    if p1_ids[p1_start:p1_stop] != action_ids:
        raise SystemExit("prefix1 action tokens differ from full conversation")
    prefix2, _ = _encode(processor, sample, PREFIX2_TARGET_CUT)
    p2_ids = prefix2["input_ids"][0].tolist()
    p2_spans = assistant_spans(p2_ids, tokenizer)
    p2_start, p2_stop, _ = _find_unique(p2_ids, tokenizer, LABEL_TEXT, *p2_spans[-1])
    if p2_ids[p2_start:p2_stop] != label_ids:
        raise SystemExit("prefix2 label tokens differ from full conversation")

    return {
        "schema": "single_b2_target_layout/1",
        "sample_id": SAMPLE_ID,
        "full_input_tokens": len(ids),
        "assistant_spans": spans,
        "prefix1_input_tokens": len(p1_ids),
        "prefix1_generation_prompt_tokens": len(_encode(
            processor, sample, PREFIX1_GEN_CUT, True)[0]["input_ids"][0]),
        "prefix2_input_tokens": len(p2_ids),
        "prefix2_generation_prompt_tokens": len(_encode(
            processor, sample, PREFIX2_GEN_CUT, True)[0]["input_ids"][0]),
        "targets": {
            "action": {
                "span": [action_start, action_stop],
                "token_ids": action_ids,
                "text": tokenizer.decode(action_ids),
                "prefix1_span": [p1_start, p1_stop],
            },
            "label": {
                "span": [label_start, label_stop],
                "token_ids": label_ids,
                "text": tokenizer.decode(label_ids),
                "prefix2_span": [p2_start, p2_stop],
            },
        },
        "supervised_tokens": (action_stop - action_start) + (label_stop - label_start),
    }


def _labels_for(ids: list[int], targets: dict):
    import torch
    labels = torch.full((1, len(ids)), -100, dtype=torch.long)
    for span in targets.values():
        start, stop = span["span"]
        labels[0, start:stop] = torch.tensor(ids[start:stop], dtype=torch.long)
    return labels


def _to_device(encoded: dict, device):
    import torch
    return {key: value.to(device) if torch.is_tensor(value) else value
            for key, value in encoded.items()}


def _forward_logits(model, encoded: dict, positions):
    # PeftModel exposes .base_model.model as the wrapped Qwen model; a raw
    # Qwen3VLForConditionalGeneration also has .base_model (the Qwen3VLModel),
    # so only unwrap when the inner object has a ``model`` attribute itself.
    base = model
    if hasattr(model, "base_model") and hasattr(model.base_model, "model"):
        base = model.base_model.model
    outputs = base.model(
        input_ids=encoded["input_ids"],
        attention_mask=encoded.get("attention_mask"),
        mm_token_type_ids=encoded.get("mm_token_type_ids"),
        pixel_values=encoded.get("pixel_values"),
        image_grid_thw=encoded.get("image_grid_thw"),
        use_cache=False,
    )
    hidden = outputs[0] if isinstance(outputs, tuple) else outputs.last_hidden_state
    lm_head = getattr(base, "lm_head", None)
    if lm_head is None:
        lm_head = model.get_output_embeddings()
    import torch
    positions = torch.tensor(positions, dtype=torch.long, device=hidden.device)
    return lm_head(hidden[:, positions, :])


def _masked_targets(model, encoded: dict, targets: dict) -> tuple:
    """Return mean loss over both targets and per-target token metrics."""
    import torch
    import torch.nn.functional as F

    ids = encoded["input_ids"][0]
    all_losses, per_target = [], {}
    for name, target in targets.items():
        start, stop = target["span"]
        positions = list(range(start - 1, stop - 1))
        logits = _forward_logits(model, encoded, positions).float()[0]
        gold = ids[start:stop]
        token_losses = F.cross_entropy(logits, gold, reduction="none")
        probs = logits.softmax(dim=-1).gather(1, gold[:, None]).squeeze(1)
        tokens = []
        for offset, (token_id, loss, prob) in enumerate(
                zip(gold.tolist(), token_losses.tolist(), probs.tolist())):
            tokens.append({
                "position": start + offset,
                "token_id": int(token_id),
                "text": _token_text(encoded, token_id),
                "loss": round(float(loss), 6),
                "prob": round(float(prob), 8),
            })
        sum_logprob = float(sum(math.log(max(prob, 1e-12)) for prob in probs.tolist()))
        per_target[name] = {
            "span": [start, stop],
            "tokens": tokens,
            "mean_loss": round(float(token_losses.mean()), 6),
            "mean_prob": round(float(probs.mean()), 8),
            "min_prob": round(float(probs.min()), 8),
            "sum_logprob": round(sum_logprob, 6),
            "seq_prob": round(math.exp(sum_logprob), 12) if sum_logprob > -700 else 0.0,
        }
        all_losses.append(token_losses)
    total = torch.cat(all_losses).mean()
    return total, per_target


def _token_text(encoded, token_id):
    tokenizer = encoded.get("_tokenizer")
    if tokenizer is None:
        return None
    return tokenizer.decode([token_id], skip_special_tokens=False)


def _grad_stats(model):
    total_sq = 0.0
    rows = []
    any_grad = False
    for name, param in model.named_parameters():
        if "lora_" not in name or not param.requires_grad:
            continue
        grad = param.grad
        if grad is None:
            rows.append({"name": name, "grad": None})
            continue
        norm = float(grad.detach().float().norm())
        total_sq += norm * norm
        nonzero = int((grad != 0).sum())
        any_grad = any_grad or nonzero > 0
        rows.append({"name": name, "grad_norm": round(norm, 8),
                     "grad_max": round(float(grad.detach().abs().max()), 8),
                     "grad_nonzero": nonzero})
    return {"any_grad": any_grad,
            "total_grad_norm": round(math.sqrt(total_sq), 8),
            "parameters": rows}


def _weight_snapshot(model):
    return {name: param.detach().to("cpu", copy=True)
            for name, param in model.named_parameters() if "lora_" in name}


def _weight_delta(before: dict, after: dict):
    import torch
    rows, total_sq, changed = [], 0.0, 0
    for name, old in before.items():
        new = after[name]
        diff = (new.detach().float().cpu() - old.float())
        l2 = float(diff.norm())
        total_sq += l2 * l2
        nonzero = int((diff != 0).sum())
        changed += nonzero
        rows.append({"name": name, "delta_l2": round(l2, 8),
                     "delta_max": round(float(diff.abs().max()), 8),
                     "changed_elements": nonzero})
    return {"total_delta_l2": round(math.sqrt(total_sq), 6),
            "changed_elements": changed, "parameters": rows}


def _load_model(adapter: str | None, train: bool):
    import torch
    from transformers import Qwen3VLForConditionalGeneration
    snapshot = T._snapshot()
    processor = __import__("transformers").Qwen3VLProcessor.from_pretrained(
        snapshot, local_files_only=True)
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        snapshot, dtype=torch.bfloat16, device_map="auto",
        local_files_only=True)
    if train:
        from peft import LoraConfig, get_peft_model
        model.config.use_cache = False
        model.gradient_checkpointing_enable(
            gradient_checkpointing_kwargs={"use_reentrant": False})
        model.enable_input_require_grads()
        config = LoraConfig(
            r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
            task_type="CAUSAL_LM", target_modules=list(T.LORA_TARGETS))
        model = get_peft_model(model, config)
        model.enable_input_require_grads()
        model.gradient_checkpointing_enable(
            gradient_checkpointing_kwargs={"use_reentrant": False})
        T._freeze_vision_backward(model)
        model.train()
    else:
        if adapter:
            from peft import PeftModel
            model = PeftModel.from_pretrained(model, adapter)
        model.eval()
    return model, processor


def _generation_encoding(processor, sample: dict, cut: int):
    encoded, _ = _encode(processor, sample, cut, add_generation_prompt=True)
    return encoded


def _generate(model, processor, encoded: dict, max_new_tokens: int) -> str:
    import torch
    device = model.device
    inputs = _to_device(encoded, device)
    with torch.no_grad():
        output = model.generate(
            **inputs, max_new_tokens=max_new_tokens, do_sample=False,
            use_cache=True)
    new_tokens = output[0, inputs["input_ids"].shape[1]:]
    return processor.tokenizer.decode(new_tokens, skip_special_tokens=True)


def _parse_verdict(text: str) -> dict:
    match = re.search(r"<verdict>\s*", text)
    if not match:
        return {}
    rest = text[match.end():]
    brace = rest.find("{")
    if brace < 0:
        return {}
    try:
        obj, _end = json.JSONDecoder().raw_decode(rest[brace:])
    except ValueError:
        return {}
    return obj if isinstance(obj, dict) else {}


def _sliced_standard_loss(model, encoded: dict, targets: dict):
    """Stock Qwen forward + loss, but with lm_head limited to target positions.

    ``logits_to_keep`` takes the hidden-state indices that predict each target
    token; ``labels`` has one dummy ignored position followed by the gold
    target ids, so the model's own shift-and-cross-entropy sees exactly the
    same K tokens as the custom masked loss.  This avoids materialising the
    12.5k x 151k full logits tensor that OOMs the 32 GB card.
    """
    import torch
    ids = encoded["input_ids"][0]
    positions, gold = [], []
    for target in targets.values():
        start, stop = target["span"]
        positions.extend(range(start - 1, stop - 1))
        gold.extend(ids[start:stop].tolist())
    labels = torch.full((1, len(positions) + 1), -100, dtype=torch.long,
                        device=ids.device)
    labels[0, 1:] = torch.tensor(gold, dtype=torch.long, device=ids.device)
    # HF's loss pads labels on the right and drops labels[..., 0], so a
    # K-token target needs K+1 logits; the extra logit is ignored.
    keep_positions = positions + [positions[-1] + 1]
    if keep_positions[-1] >= ids.shape[0]:
        keep_positions[-1] = positions[-1]
    keep = torch.tensor(keep_positions, dtype=torch.long, device=ids.device)
    output = model(
        input_ids=encoded["input_ids"],
        attention_mask=encoded.get("attention_mask"),
        mm_token_type_ids=encoded.get("mm_token_type_ids"),
        pixel_values=encoded.get("pixel_values"),
        image_grid_thw=encoded.get("image_grid_thw"),
        labels=labels, logits_to_keep=keep, use_cache=False)
    return float(output.loss), len(keep_positions), keep_positions


def _span_metrics(model, encoded: dict, span, name: str) -> dict:
    import torch
    encoded = dict(encoded)
    encoded["_tokenizer"] = encoded.get("_tokenizer")
    start, stop = span
    with torch.no_grad():
        _total, per_target = _masked_targets(
            model, encoded, {name: {"span": [start, stop]}})
    item = per_target[name]
    return {
        "span": [start, stop],
        "token_count": stop - start,
        "mean_loss": item["mean_loss"],
        "mean_prob": item["mean_prob"],
        "min_prob": item["min_prob"],
        "sum_logprob": item["sum_logprob"],
        "seq_prob": item["seq_prob"],
        "tokens": item["tokens"],
    }


def phase_turn_metrics(args) -> int:
    import torch
    sample = _load_sample()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    processor, tokenizer, _snapshot = _processor()
    model, _processor2 = _load_model(args.adapter, train=False)
    arm = args.arm or ("adapter" if args.adapter else "base")
    result = {"schema": "single_b2_turn_metrics/1", "arm": arm,
              "adapter": str(Path(args.adapter).resolve()) if args.adapter else None,
              "sample_id": SAMPLE_ID}
    p1, _ = _encode(processor, sample, PREFIX1_TARGET_CUT)
    p1_ids = p1["input_ids"][0].tolist()
    p1_spans = assistant_spans(p1_ids, tokenizer)
    action_start, action_stop, _ = _find_unique(
        p1_ids, tokenizer, ACTION_TEXT, *p1_spans[-1])
    p1["_tokenizer"] = tokenizer
    p1 = _to_device(p1, model.device)
    result["action_turn"] = _span_metrics(
        model, p1, p1_spans[-1], "action_turn")
    result["action_planning"] = _span_metrics(
        model, p1, (p1_spans[-1][0], action_start), "action_planning")
    result["action_call"] = _span_metrics(
        model, p1, (action_start, action_stop), "action_call")

    p2, _ = _encode(processor, sample, PREFIX2_TARGET_CUT)
    p2_ids = p2["input_ids"][0].tolist()
    p2_spans = assistant_spans(p2_ids, tokenizer)
    final_start, final_stop = p2_spans[-1]
    json_hits = [i for i in range(final_start, final_stop) if p2_ids[i] == 4913]
    if len(json_hits) != 1:
        raise SystemExit(f"JSON start token 4913 has {len(json_hits)} hits")
    p2["_tokenizer"] = tokenizer
    p2 = _to_device(p2, model.device)
    result["verdict_turn"] = _span_metrics(
        model, p2, (final_start, final_stop), "verdict_turn")
    result["verdict_json"] = _span_metrics(
        model, p2, (json_hits[0], final_stop), "verdict_json")
    (out / "turn_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: {k: value[k] for k in (
        "span", "token_count", "mean_loss", "mean_prob", "min_prob")}
        for key, value in result.items()
        if key in ("action_turn", "action_planning", "action_call",
                   "verdict_turn", "verdict_json")},
        ensure_ascii=False, indent=2))
    return 0


def phase_loss_check(args) -> int:
    import torch
    sample = _load_sample()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    processor, tokenizer, _snapshot = _processor()
    layout = _target_layout(processor, tokenizer, sample)
    full, _text = _encode(processor, sample, None)
    full["_tokenizer"] = tokenizer
    model, _processor2 = _load_model(args.adapter, train=False)
    full = _to_device(full, model.device)
    arm = args.arm or ("adapter" if args.adapter else "base")
    with torch.no_grad():
        custom, per_target = _masked_targets(model, full, layout["targets"])
        standard, count, positions = _sliced_standard_loss(
            model, full, layout["targets"])
    result = {
        "schema": "single_b2_loss_check/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "arm": arm,
        "adapter": str(Path(args.adapter).resolve()) if args.adapter else None,
        "sample_id": SAMPLE_ID,
        "supervised_tokens": layout["supervised_tokens"],
        "custom_masked_loss": round(float(custom), 8),
        "standard_sliced_loss": round(standard, 8),
        "difference": round(float(custom) - standard, 8),
        "standard_logits_kept": count,
        "positions": positions,
        "targets": per_target,
        "note": "standard forward uses logits_to_keep at the target positions; "
                "full-logits forward OOMs on this 12.5k-token sample.",
    }
    (out / "loss_check.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in (
        "arm", "supervised_tokens", "custom_masked_loss",
        "standard_sliced_loss", "difference", "standard_logits_kept")},
        ensure_ascii=False, indent=2))
    return 0


def _target_metrics(model, processor, sample: dict, cut: int,
                    text: str, span_key: str, name: str) -> dict:
    import torch
    encoded, _ = _encode(processor, sample, cut)
    ids = encoded["input_ids"][0].tolist()
    spans = assistant_spans(ids, processor.tokenizer)
    start, stop, token_ids = _find_unique(ids, processor.tokenizer, text, *spans[-1])
    target = {"span": [start, stop]}
    encoded["_tokenizer"] = processor.tokenizer
    with torch.no_grad():
        device = model.device
        encoded = _to_device(encoded, device)
        total, per_target = _masked_targets(model, encoded, {name: target})
    return {
        "prefix_tokens": len(ids),
        "target_span": [start, stop],
        "target_token_ids": token_ids,
        "target_text": processor.tokenizer.decode(token_ids),
        "mean_loss": per_target[name]["mean_loss"],
        "mean_prob": per_target[name]["mean_prob"],
        "min_prob": per_target[name]["min_prob"],
        "sum_logprob": per_target[name]["sum_logprob"],
        "seq_prob": per_target[name]["seq_prob"],
        "tokens": per_target[name]["tokens"],
    }


def phase_dry_run(args) -> int:
    sample = _load_sample()
    processor, tokenizer, _snap = _processor()
    layout = _target_layout(processor, tokenizer, sample)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "target_layout.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(layout, ensure_ascii=False, indent=2))
    return 0


def phase_train(args) -> int:
    import torch
    from transformers import Qwen3VLProcessor
    sample = _load_sample()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    processor, tokenizer, snapshot = _processor()
    layout = _target_layout(processor, tokenizer, sample)
    full, full_text = _encode(processor, sample, None)
    ids = full["input_ids"][0].tolist()
    labels = _labels_for(ids, layout["targets"])
    full["labels"] = labels
    full["_tokenizer"] = tokenizer
    supervised = int((labels != -100).sum())
    if supervised != layout["supervised_tokens"]:
        raise SystemExit(f"mask count {supervised} != {layout['supervised_tokens']}")
    masked = labels[0] == -100
    mask_audit = {
        "supervised_tokens": supervised,
        "masked_tokens": int(masked.sum()),
        "target_tokens": {
            name: {"span": target["span"],
                   "token_ids": target["token_ids"],
                   "text": tokenizer.decode(target["token_ids"])}
            for name, target in layout["targets"].items()},
        "only_assistant_targets_supervised": True,
    }
    (out / "loss_mask.json").write_text(
        json.dumps(mask_audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[mask] supervised={supervised}, masked={int(masked.sum())}, "
          f"targets={[t['span'] for t in layout['targets'].values()]}", flush=True)

    model, processor = _load_model(None, train=True)
    device = model.device
    full = _to_device(full, device)
    before = _weight_snapshot(model)
    lora_params = [param for _name, param in model.named_parameters()
                   if "lora_" in _name]
    print(f"[lora] trainable tensors={len(lora_params)}, "
          f"params={sum(p.numel() for p in lora_params)}", flush=True)

    # Cross-check the custom masked loss against the stock Qwen forward on the
    # same sample (full logits) under no_grad.
    model.eval()
    custom_loss = standard_loss = None
    standard_error = None
    standard_scope = "full"
    with torch.no_grad():
        custom, full_initial_targets = _masked_targets(
            model, full, layout["targets"])
        crosscheck_targets = full_initial_targets
        custom_loss = round(float(custom), 6)
        try:
            torch.cuda.empty_cache()
            stock = model(
                input_ids=full["input_ids"],
                attention_mask=full.get("attention_mask"),
                mm_token_type_ids=full.get("mm_token_type_ids"),
                pixel_values=full.get("pixel_values"),
                image_grid_thw=full.get("image_grid_thw"),
                labels=full["labels"], use_cache=False)
            standard_loss = round(float(stock.loss), 6)
        except RuntimeError as exc:  # noqa: BLE001
            standard_error = f"{type(exc).__name__}: {exc}"
            print(f"[standard-loss] full failed: {standard_error}", flush=True)
            torch.cuda.empty_cache()
            # Fall back to the shorter TruFor-decision prefix; it is the same
            # sample and carries the first target.  Compare like for like.
            prefix1, _ = _encode(processor, sample, PREFIX1_TARGET_CUT)
            p1_ids = prefix1["input_ids"][0].tolist()
            p1_target = layout["targets"]["action"]
            p1_labels = torch.full((1, len(p1_ids)), -100, dtype=torch.long)
            start, stop = p1_target["prefix1_span"]
            p1_labels[0, start:stop] = torch.tensor(
                p1_ids[start:stop], dtype=torch.long)
            prefix1["labels"] = p1_labels
            prefix1["_tokenizer"] = tokenizer
            prefix1 = _to_device(prefix1, device)
            p1_total, p1_targets = _masked_targets(
                model, prefix1, {"action": {"span": [start, stop]}})
            custom_loss = round(float(p1_total), 6)
            crosscheck_targets = p1_targets
            standard_scope = "prefix1"
            try:
                stock = model(
                    input_ids=prefix1["input_ids"],
                    attention_mask=prefix1.get("attention_mask"),
                    mm_token_type_ids=prefix1.get("mm_token_type_ids"),
                    pixel_values=prefix1.get("pixel_values"),
                    image_grid_thw=prefix1.get("image_grid_thw"),
                    labels=prefix1["labels"], use_cache=False)
                standard_loss = round(float(stock.loss), 6)
            except RuntimeError as exc2:  # noqa: BLE001
                standard_error = f"{standard_error}; prefix1 fallback: {exc2}"
                print(f"[standard-loss] prefix1 failed: {exc2}", flush=True)
                torch.cuda.empty_cache()
    model.train()

    optimizer = torch.optim.SGD(
        [param for param in model.parameters() if param.requires_grad],
        lr=args.lr)
    steps = []
    first_grad = None
    for step in range(args.steps):
        total, per_target = _masked_targets(model, full, layout["targets"])
        total.backward()
        stats = _grad_stats(model)
        if step == 0:
            first_grad = stats
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        steps.append({
            "step": step + 1,
            "total_loss": round(float(total), 6),
            "action_loss": per_target["action"]["mean_loss"],
            "action_mean_prob": per_target["action"]["mean_prob"],
            "label_loss": per_target["label"]["mean_loss"],
            "label_mean_prob": per_target["label"]["mean_prob"],
            "grad_total_norm": stats["total_grad_norm"],
        })
        if (step + 1) % 5 == 0 or step == 0:
            print(f"[train] step {step + 1}/{args.steps} "
                  f"total={steps[-1]['total_loss']:.6f} "
                  f"action={steps[-1]['action_loss']:.6f} "
                  f"label={steps[-1]['label_loss']:.6f} "
                  f"grad={steps[-1]['grad_total_norm']:.4g}", flush=True)
        gc.collect()

    after = _weight_snapshot(model)
    delta = _weight_delta(before, after)
    model.eval()
    with torch.no_grad():
        final_total, final_targets = _masked_targets(
            model, full, layout["targets"])
    adapter = out / "adapter"
    model.save_pretrained(adapter)
    processor.save_pretrained(adapter)

    result = {
        "schema": "single_b2_train/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "sample_id": SAMPLE_ID,
        "model": {"id": T.MODEL_ID, "revision": T.MODEL_REVISION,
                  "snapshot": snapshot},
        "config": {
            "steps": args.steps, "lr": args.lr, "rank": 16, "alpha": 32,
            "dropout": 0.05, "optimizer": "sgd",
            "target_modules": list(T.LORA_TARGETS),
            "max_length": args.max_length,
            "supervision": "only <call_pim> action tokens and the "
                           "local_manipulation Tampered value",
            "targets": layout["targets"],
        },
        "loss_mask": mask_audit,
        "loss_crosscheck": {
            "custom_masked_loss": custom_loss,
            "standard_forward_loss": standard_loss,
            "standard_scope": standard_scope,
            "difference": (round(custom_loss - standard_loss, 6)
                           if standard_loss is not None else None),
            "standard_error": standard_error,
            "initial_targets": crosscheck_targets,
        },
        "initial_targets": full_initial_targets,
        "first_step_gradients": first_grad,
        "weight_delta": delta,
        "steps": steps,
        "final_targets": final_targets,
        "adapter": str(adapter),
    }
    (out / "training_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "training_config.json").write_text(
        json.dumps({"schema": "single_b2_config/1", **result["config"],
                    "sample_id": SAMPLE_ID, "adapter": str(adapter)},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "adapter": str(adapter),
        "loss_crosscheck": result["loss_crosscheck"],
        "first_step_gradients": {
            "any_grad": first_grad["any_grad"],
            "total_grad_norm": first_grad["total_grad_norm"],
            "nonzero_params": sum(1 for row in first_grad["parameters"]
                                  if row.get("grad_nonzero")),
            "total_params": len(first_grad["parameters"]),
        },
        "weight_delta": {
            "total_delta_l2": delta["total_delta_l2"],
            "changed_elements": delta["changed_elements"],
        },
        "final_targets": final_targets,
    }, ensure_ascii=False, indent=2))
    return 0


def phase_eval(args) -> int:
    import torch
    sample = _load_sample()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    model, processor = _load_model(args.adapter, train=False)
    arm = args.arm or ("adapter" if args.adapter else "base")
    prefix1 = _target_metrics(
        model, processor, sample, PREFIX1_TARGET_CUT, ACTION_TEXT,
        "action", "action")
    prefix2 = _target_metrics(
        model, processor, sample, PREFIX2_TARGET_CUT, LABEL_TEXT,
        "label", "label")
    generated_action = _generate(
        model, processor, _generation_encoding(
            processor, sample, PREFIX1_GEN_CUT),
        args.max_new_tokens_action)
    generated_verdict = _generate(
        model, processor, _generation_encoding(
            processor, sample, PREFIX2_GEN_CUT),
        args.max_new_tokens_verdict)
    calls = re.findall(r"<call_(probe|trufor|pim)>", generated_action)
    verdict = _parse_verdict(generated_verdict)
    result = {
        "schema": "single_b2_eval/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "sample_id": SAMPLE_ID,
        "arm": arm,
        "adapter": str(Path(args.adapter).resolve()) if args.adapter else None,
        "prefix1": {
            "state": "TruFor evidence delivered; PIM callable",
            **prefix1,
        },
        "prefix2": {
            "state": "PIM evidence delivered; verdict expected",
            **prefix2,
        },
        "generation_prefix1": {
            "max_new_tokens": args.max_new_tokens_action,
            "calls": calls,
            "first_call": calls[0] if calls else None,
            "contains_call_pim": "call_pim" in generated_action,
            "text": generated_action,
        },
        "generation_prefix2": {
            "max_new_tokens": args.max_new_tokens_verdict,
            "parsed": bool(verdict),
            "verdict": verdict,
            "local_manipulation": verdict.get("local_manipulation"),
            "certainty": verdict.get("certainty"),
            "text": generated_verdict,
        },
    }
    (out / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "arm": arm,
        "prefix1_action_loss": prefix1["mean_loss"],
        "prefix1_action_mean_prob": prefix1["mean_prob"],
        "prefix1_target_tokens": prefix1["tokens"],
        "generated_first_call": result["generation_prefix1"]["first_call"],
        "generated_calls": calls,
        "prefix2_label_loss": prefix2["mean_loss"],
        "prefix2_label_mean_prob": prefix2["mean_prob"],
        "prefix2_target_tokens": prefix2["tokens"],
        "generated_local_manipulation": result["generation_prefix2"]["local_manipulation"],
        "generated_verdict": verdict,
    }, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase",
                        choices=("dry-run", "train", "eval", "loss-check",
                                 "turn-metrics"),
                        required=True)
    parser.add_argument("--out", type=Path, default=OUT_DIR)
    parser.add_argument("--adapter", default=None)
    parser.add_argument("--arm", default=None)
    parser.add_argument("--steps", type=int, default=40)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--max-length", type=int, default=14000)
    parser.add_argument("--max-new-tokens-action", type=int, default=256)
    parser.add_argument("--max-new-tokens-verdict", type=int, default=768)
    args = parser.parse_args()
    T.SYSTEM_PROMPT = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep")
    if args.phase in ("train", "eval", "loss-check", "turn-metrics"):
        if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
            raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    if args.phase == "dry-run":
        return phase_dry_run(args)
    if args.phase == "train":
        return phase_train(args)
    if args.phase == "loss-check":
        return phase_loss_check(args)
    if args.phase == "turn-metrics":
        return phase_turn_metrics(args)
    return phase_eval(args)


if __name__ == "__main__":
    raise SystemExit(main())
