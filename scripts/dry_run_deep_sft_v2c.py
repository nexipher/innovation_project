#!/usr/bin/env python3
"""CPU dry-run for the 36 deep-evidence SFT candidates.

Checks the target turn is a single legal action, its assistant span is
selected for loss, the delivered evidence turns are present, and the whole
session fits the training context without truncation.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_forensic_prompt  # noqa: E402
from scripts.train_lora_candidate_smoke import _snapshot  # noqa: E402
from scripts.train_lora_g4 import assistant_spans  # noqa: E402
from utils.parser import Parser  # noqa: E402

OUT = ROOT / "sft_data/deep_sft_v2c_20261207"
SYSTEM = build_forensic_prompt(("probe", "trufor", "pim"),
                               request_mode="deep")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_messages(sample: dict):
    from PIL import Image

    messages = [{"role": "system", "content": SYSTEM}]
    images = []
    for index, turn in enumerate(sample["conversations"]):
        value = turn.get("value", "")
        if turn.get("from") != "user":
            messages.append({"role": "assistant", "content": value})
            continue
        content = []
        if index == 0 and "<image>" in value:
            image = Image.open(ROOT / sample["image_path"]).convert("RGB")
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


def target_action_ok(sample: dict) -> tuple[bool, str]:
    text = sample["target_text"]
    action = Parser.protocol_action(text, {"probe", "trufor", "pim"})
    if action["violation"]:
        return False, f"protocol violation: {action['violation']}"
    if sample["target_action"] == "call_pim":
        if action["calls"] != [("pim", None)]:
            return False, f"target call mismatch: {action['calls']}"
        if action["verdict"]:
            return False, "target call also has verdict"
        return True, "one PIM call"
    verdict = Parser.parse_verdict(text)
    if not verdict:
        return False, "target verdict unparseable"
    if "whole_image_generation" in verdict or "whole_image_generation" in text:
        return False, "model target must not write whole_image_generation"
    expected = sample.get("target_verdict") or {}
    for key in ("verdict", "local_manipulation"):
        if verdict.get(key) != expected.get(key):
            return False, f"target {key} mismatch: {verdict.get(key)} != {expected.get(key)}"
    controller = sample.get("controller_whole_image_generation")
    if controller != verdict.get("verdict"):
        return False, ("controller whole field mismatch: "
                       f"{controller} != {verdict.get('verdict')}")
    if verdict.get("local_manipulation") == "Tampered" and verdict.get("verdict") != "Fake":
        return False, "local Tampered target is not overall Fake"
    if verdict.get("local_manipulation") == "Tampered" and not verdict.get("suspicious_regions"):
        return False, "local Tampered target has no suspicious region"
    return True, "one verdict; whole field controller-synced"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-length", type=int, default=20000)
    args = parser.parse_args()
    records = load(OUT / "candidates_v2c_full.json")["slices"]
    if len(records) != 20:
        raise SystemExit(f"expected 20 candidates, got {len(records)}")

    from transformers import Qwen3VLProcessor

    snapshot = _snapshot()
    processor = Qwen3VLProcessor.from_pretrained(snapshot, local_files_only=True)
    tokenizer = getattr(processor, "tokenizer", processor)
    results = []
    failures = []
    for sample in records:
        try:
            ok, action_note = target_action_ok(sample)
            if not ok:
                raise ValueError(action_note)
            if sample["target_action"] == "call_pim":
                assistant_positions = [
                    i for i, turn in enumerate(sample["conversations"])
                    if turn.get("from") == "gpt"]
                target_position = assistant_positions[
                    int(sample["target_assistant_index"])]
                pre_target = sample["conversations"][:target_position]
                experts = []
                for turn in pre_target:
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
                        experts.append(str(payload.get("expert") or ""))
                if any(item.startswith("pim") for item in experts):
                    raise ValueError("call target input already contains PIM evidence")
                if not any(item.startswith("trufor") for item in experts):
                    raise ValueError("call target input lacks the TruFor return")
            messages, images = build_messages(sample)
            text = processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=False,
                enable_thinking=False)
            encoded = processor(text=[text], images=images,
                                return_tensors="pt", padding=True)
            input_ids = encoded["input_ids"][0]
            spans = assistant_spans(input_ids.tolist(), tokenizer)
            target_index = int(sample["target_assistant_index"])
            if target_index < 0 or target_index >= len(spans):
                raise ValueError(f"target assistant index {target_index} outside {len(spans)}")
            if target_index != len(spans) - 1:
                raise ValueError("target is not the last assistant turn")
            start, stop = spans[target_index]
            supervised = stop - start
            if supervised <= 0:
                raise ValueError("target span is empty")
            evidence_turns = [t for t in sample["conversations"]
                              if t.get("from") == "user"
                              and (t.get("value") or "").lstrip().startswith("{")]
            evidence_image_turns = [t for t in evidence_turns
                                    if t.get("image_paths")]
            evidence_images = sum(len(t.get("image_paths") or [])
                                  for t in evidence_turns)
            evidence_present = all(turn.get("value", "") in text
                                   for turn in evidence_turns)
            if not evidence_present:
                raise ValueError("an evidence turn is missing from the prompt")
            over = int(input_ids.numel()) > args.max_length
            if over:
                raise ValueError(f"{input_ids.numel()} tokens > max_length {args.max_length}")
            results.append({
                "sample_id": sample["sample_id"],
                "class": sample["class"],
                "target_action": sample["target_action"],
                "target_note": action_note,
                "input_tokens": int(input_ids.numel()),
                "max_length": args.max_length,
                "truncated": False,
                "assistant_turns": len(spans),
                "target_assistant_index": target_index,
                "supervised_tokens": supervised,
                "target_in_loss": supervised > 0,
                "evidence_turns": len(evidence_turns),
                "evidence_image_turns": len(evidence_image_turns),
                "evidence_images": evidence_images,
                "evidence_text_present": evidence_present,
                "images": len(images),
            })
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sample.get("sample_id"),
                             "error": repr(exc)})
    payload = {
        "schema": "deep_sft_v2c_dry_run/1",
        "n": len(records),
        "passed": len(results),
        "failed": len(failures),
        "max_length": args.max_length,
        "results": results,
        "failures": failures,
        "longest": max(results, key=lambda r: r["input_tokens"]) if results else None,
        "most_images": max(results, key=lambda r: r["images"]) if results else None,
    }
    (OUT / "dry_run.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = ["# Deep evidence SFT dry-run", "",
             f"- candidates: {payload['n']}",
             f"- passed: {payload['passed']}",
             f"- failed: {payload['failed']}",
             f"- max_length: {args.max_length}",
             f"- longest: {payload['longest']['sample_id']} "
             f"({payload['longest']['input_tokens']} tokens)" if payload['longest'] else "",
             "", "| sample | class | target | tokens | target tokens | evidence turns | evidence images | loaded images |",
             "|---|---|---|---:|---:|---:|---:|---:|"]
    for row in results:
        lines.append(f"| `{row['sample_id']}` | {row['class']} | "
                     f"{row['target_action']} | {row['input_tokens']} | "
                     f"{row['supervised_tokens']} | {row['evidence_turns']} | "
                     f"{row['evidence_images']} | {row['images']} |")
    if failures:
        lines += ["", "## Failures", ""]
        lines += [f"- `{f['sample_id']}`: {f['error']}" for f in failures]
    lines += ["", "目标轮是最后一个 assistant turn；其 span 被计入 supervised "
              "tokens，证据 user turn 全部存在于输入，未发生截断。"]
    (OUT / "dry_run.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"passed": len(results), "failed": len(failures),
                      "longest": payload["longest"],
                      "failures": failures}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
