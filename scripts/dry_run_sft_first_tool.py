#!/usr/bin/env python3
"""Dry-run tokenization and loss-mask check for the first-tool SFT candidates.

No model is loaded and no training is performed.  The check verifies that the
first assistant turn (planning + first call) is inside an assistant span and
therefore receives non--100 labels under the same masking rule as the LoRA
trainer.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_forensic_prompt  # noqa: E402
from mllm.qwen3_client import MODEL_ID, MODEL_REVISION  # noqa: E402
from scripts.train_lora_g4 import assistant_spans  # noqa: E402

DEFAULT_DIR = ROOT / "sft_data/sft_first_tool_20261201"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_messages(trace: dict, system_prompt: str):
    from PIL import Image

    messages = [{"role": "system", "content": system_prompt}]
    images = []
    for index, turn in enumerate(trace.get("conversations", [])):
        value = turn.get("value") or ""
        if turn.get("from") != "user":
            messages.append({"role": "assistant", "content": value})
            continue
        content = []
        if index == 0 and "<image>" in value:
            image_path = trace.get("image_path")
            if not image_path:
                raise SystemExit("trace has no image_path for the first image")
            image = Image.open(ROOT / image_path).convert("RGB")
            images.append(image)
            content.append({"type": "image", "image": image})
            value = value.replace("<image>\n", "").replace("<image>", "")
        for path in turn.get("image_paths") or []:
            image = Image.open(ROOT / path).convert("RGB")
            images.append(image)
            content.append({"type": "image", "image": image})
        content.append({"type": "text", "text": value})
        messages.append({"role": "user", "content": content})
    return messages, images


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--max-length", type=int, default=10000)
    args = parser.parse_args()
    out = args.dir.resolve()
    records = _load(out / "records.json")
    scripts = {row["sample_id"]: row for row in
               _load(out / "candidate_scripts.json")["samples"]}
    system_prompt = build_forensic_prompt(
        ("probe", "trufor"), request_mode="fast", fast_first_look=False)

    from transformers import Qwen3VLProcessor
    from huggingface_hub import snapshot_download
    snapshot = snapshot_download(MODEL_ID, revision=MODEL_REVISION,
                                 local_files_only=True)
    processor = Qwen3VLProcessor.from_pretrained(snapshot, local_files_only=True)
    tokenizer = getattr(processor, "tokenizer", processor)
    rows = []
    for rec in records:
        trace = _load(ROOT / rec["trace_path"])
        messages, images = build_messages(trace, system_prompt)
        text = processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=False,
            enable_thinking=False)
        encoded = processor(text=[text], images=images, return_tensors="pt",
                            padding=True)
        ids = encoded["input_ids"][0]
        spans = assistant_spans(ids.tolist(), tokenizer)
        gpt_turns = [t for t in trace.get("conversations", []) if t.get("from") == "gpt"]
        if len(spans) != len(gpt_turns):
            raise SystemExit(f"{rec['sample_id']}: {len(spans)} spans != {len(gpt_turns)} gpt turns")
        labels = [-100] * len(ids)
        for start, stop in spans:
            labels[start:stop] = ids.tolist()[start:stop]
        first_start, first_stop = spans[0]
        first_text = tokenizer.decode(ids[first_start:first_stop],
                                      skip_special_tokens=True)
        first_call = scripts[rec["sample_id"]]["call_order"][0]
        first_supervised = sum(1 for value in labels[first_start:first_stop]
                               if value != -100)
        rows.append({
            "sample_id": rec["sample_id"],
            "training_class": rec["training_class"],
            "first_tool": rec["first_tool"],
            "input_tokens": int(ids.numel()),
            "supervised_turns": len(spans),
            "supervised_tokens": sum(1 for value in labels if value != -100),
            "masked_tokens": sum(1 for value in labels if value == -100),
            "first_assistant_tokens": first_stop - first_start,
            "first_assistant_supervised_tokens": first_supervised,
            "first_assistant_span": [first_start, first_stop],
            "first_assistant_contains_call": f"<call_{first_call}>" in first_text,
            "first_assistant_contains_region": "Suspected Region:" in first_text,
            "first_assistant_contains_tool_label": "Tool Target & Hypothesis:" in first_text,
            "first_call_label_supervised": first_supervised > 0,
            "over_max_length": int(ids.numel()) > args.max_length,
            "images": len(images),
        })
    payload = {
        "schema": "sft_first_tool_dry_run/1",
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION},
        "request_mode": "fast",
        "fast_first_look": False,
        "max_length": args.max_length,
        "samples": rows,
        "summary": {
            "n": len(rows),
            "first_call_label_supervised": sum(r["first_call_label_supervised"] for r in rows),
            "first_contains_call": sum(r["first_assistant_contains_call"] for r in rows),
            "first_contains_region": sum(r["first_assistant_contains_region"] for r in rows),
            "over_max_length": sum(r["over_max_length"] for r in rows),
            "longest": max(rows, key=lambda r: r["input_tokens"]),
            "most_images": max(rows, key=lambda r: r["images"]),
        },
    }
    (out / "dry_run.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
