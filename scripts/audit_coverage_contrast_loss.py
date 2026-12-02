#!/usr/bin/env python3
"""Verify that the coverage reason and the action/closure label are in loss.

The dry-run reports token counts only.  This audit decodes the supervised
assistant spans from the normalized coverage-contrast batch and checks that
each selected span carries the intended reason/action or verdict text.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_forensic_prompt  # noqa: E402
import scripts.train_lora_candidate_smoke as T  # noqa: E402
from scripts.train_lora_g4 import assistant_spans  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=Path,
                        default=ROOT / "sft_data/sft_deep_local_20261202/"
                                 "coverage_contrast/train_batch")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    batch = args.batch.resolve()
    out = args.out or (batch / "loss_coverage_audit.json")
    T.SYSTEM_PROMPT = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep")
    from transformers import Qwen3VLProcessor
    snapshot = T._snapshot()
    processor = Qwen3VLProcessor.from_pretrained(snapshot, local_files_only=True)
    tokenizer = getattr(processor, "tokenizer", processor)
    records = json.loads((batch / "records.json").read_text(encoding="utf-8"))
    rows = []
    failed = []
    for record in records:
        trace = json.loads(
            (ROOT / record["trace_path"]).read_text(encoding="utf-8"))
        sample = {
            "id": record["sample_id"],
            "image_path": record["image_path"],
            "source_image": record.get("source_image"),
            "ground_truth": record["ground_truth"],
            "call_order": record["call_order"],
            "conversations": trace["conversations"],
        }
        messages, images = T.build_messages(sample)
        text = processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=False,
            enable_thinking=False)
        encoded = processor(text=[text], images=images, return_tensors="pt",
                            padding=True)
        ids = encoded["input_ids"][0].tolist()
        spans = assistant_spans(ids, tokenizer)
        selected = [int(v) for v in record["supervise_assistant_turns"]]
        selected_text = [tokenizer.decode(ids[start:stop],
                                          skip_special_tokens=False)
                         for start, stop in (spans[index] for index in selected)]
        joined = "\n".join(selected_text)
        calls = list(record["call_order"])
        has_pim = "pim" in calls
        checks = {
            "coverage_reason": "覆盖" in joined and "可靠" in joined,
            "has_call_pim": ("<call_pim>" in joined) if has_pim else True,
            "has_local_tampered": ('"local_manipulation": "Tampered"' in joined
                                   or '"local_manipulation":"Tampered"' in joined),
            "closure_mentions_no_pim": (
                True if has_pim else
                ("PIM 未调用" in joined or "不调用" in joined
                 or "无需" in joined)),
        }
        passed = all(checks.values())
        if not passed:
            failed.append({"sample_id": record["sample_id"], "checks": checks})
        rows.append({
            "sample_id": record["sample_id"],
            "short_id": record.get("short_id"),
            "call_order": calls,
            "assistant_turns": len(spans),
            "supervised_assistant_turns": selected,
            "supervised_tokens": sum(stop - start for start, stop in
                                     (spans[i] for i in selected)),
            "checks": checks,
            "passed": passed,
            "selected_text_head": joined[:700],
        })
    audit = {
        "schema": "coverage_contrast_loss_audit/1",
        "batch": str(batch.relative_to(ROOT)),
        "samples": len(rows),
        "passed": len(rows) - len(failed),
        "failed": failed,
        "rows": rows,
    }
    out.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({"samples": len(rows), "passed": audit["passed"],
                      "failed": failed}, ensure_ascii=False, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
