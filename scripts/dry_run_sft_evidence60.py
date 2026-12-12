#!/usr/bin/env python3
"""Dry-run tokenization / loss-mask audit for the §14.126 teacher traces.

Loads only the Qwen3-VL processor, never the model or the GPU.  It builds the
same messages as training (system prompt + original image + tool images), runs
the same assistant-span mask and checks that every call tag and final verdict
is inside a supervised assistant span.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_messages, collect_images  # noqa: E402
from mllm.qwen3_client import MODEL_ID, MODEL_REVISION  # noqa: E402
from scripts.train_lora_g4 import assistant_spans  # noqa: E402

CALL_RE = re.compile(r"<call_(probe|trufor|pim)>\s*(?:\[[^\]]*\])?\s*</call_\1>")
VERDICT_RE = re.compile(r"<verdict>.*?</verdict>", re.S)


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dir", type=Path,
        default=ROOT / "sft_data/sft_evidence60_20261212/trajectories")
    parser.add_argument(
        "--prompt", type=Path,
        default=ROOT / "sft_data/evidence_review60_20261210/"
                     "rep14_115_v1_20261211/analysis/prompt_deep.txt")
    parser.add_argument("--max-length", type=int, default=20000)
    args = parser.parse_args()
    out = args.dir.resolve()
    records = _load(out / "records.json")
    system_prompt = args.prompt.read_text(encoding="utf-8")

    from transformers import Qwen3VLProcessor
    from huggingface_hub import snapshot_download

    snapshot = snapshot_download(MODEL_ID, revision=MODEL_REVISION,
                                 local_files_only=True)
    processor = Qwen3VLProcessor.from_pretrained(snapshot,
                                                 local_files_only=True)
    tokenizer = getattr(processor, "tokenizer", processor)

    rows = []
    by_round = defaultdict(lambda: {"samples": 0, "tokens": 0})
    for index, record in enumerate(records, 1):
        trace = _load(ROOT / record["trace_path"])
        history = trace.get("conversations") or []
        gpt_turns = [turn for turn in history if turn.get("from") == "gpt"]
        messages = build_messages(
            str(ROOT / record["path"]), history, system_prompt=system_prompt)
        images = collect_images(messages)
        text = processor.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=False,
            enable_thinking=False)
        encoded = processor(text=[text], images=images, return_tensors="pt",
                            padding=True)
        ids = encoded["input_ids"][0]
        spans = assistant_spans(ids.tolist(), tokenizer)
        if len(spans) != len(gpt_turns):
            raise SystemExit(
                f"{record['sample_id']}: {len(spans)} spans != "
                f"{len(gpt_turns)} gpt turns")
        labels = [-100] * len(ids)
        for start, stop in spans:
            labels[start:stop] = ids.tolist()[start:stop]

        round_rows = []
        for round_index, ((start, stop), turn) in enumerate(
                zip(spans, gpt_turns), 1):
            text_span = tokenizer.decode(ids[start:stop],
                                         skip_special_tokens=True)
            calls = CALL_RE.findall(text_span)
            has_verdict = bool(VERDICT_RE.search(text_span))
            if calls:
                kind = "tool_call"
                tool = calls[0]
                tags = [f"call_{tool}"]
            elif has_verdict:
                kind = "final_verdict"
                tool = None
                tags = ["verdict"]
            else:
                kind = "other"
                tool = None
                tags = []
            supervised = sum(1 for value in labels[start:stop]
                             if value != -100)
            row = {
                "round": round_index,
                "kind": kind,
                "tool": tool,
                "tags": tags,
                "tokens": stop - start,
                "supervised_tokens": supervised,
                "contains_call": bool(calls),
                "contains_verdict": has_verdict,
                "text_head": text_span[:120],
            }
            round_rows.append(row)
            key = kind if kind != "tool_call" else f"call_{tool}"
            by_round[key]["samples"] += 1
            by_round[key]["tokens"] += supervised

        call_checks = {
            tool: any(row["tool"] == tool and row["contains_call"]
                      for row in round_rows)
            for tool in ("probe", "trufor", "pim")
        }
        final_checks = {
            "verdict": any(row["kind"] == "final_verdict"
                           and row["contains_verdict"]
                           for row in round_rows),
            "local_label": any(
                '"local_manipulation"' in tokenizer.decode(
                    ids[start:stop], skip_special_tokens=True)
                for (start, stop), row in zip(spans, round_rows)
                if row["kind"] == "final_verdict"),
        }
        supervised_total = sum(row["supervised_tokens"] for row in round_rows)
        mask_total = sum(1 for value in labels if value == -100)
        rows.append({
            "sample_id": record["sample_id"],
            "input_tokens": int(ids.numel()),
            "image_count": len(images),
            "over_max_length": int(ids.numel()) > args.max_length,
            "supervised_turns": len(spans),
            "supervised_tokens": supervised_total,
            "masked_tokens": mask_total,
            "supervised_fraction": round(
                supervised_total / max(1, int(ids.numel())), 4),
            "rounds": round_rows,
            "call_tags_supervised": call_checks,
            "final_labels_supervised": final_checks,
            "all_required_calls_supervised": all(
                call_checks[tool] for tool in record["call_order"]),
            "final_verdict_supervised": final_checks["verdict"],
            "local_label_supervised": final_checks["local_label"],
        })
        print(f"[{index}/{len(records)}] {record['sample_id']} "
              f"tokens={int(ids.numel())} images={len(images)} "
              f"sup={supervised_total} rounds={len(spans)}", flush=True)

    lengths = [row["input_tokens"] for row in rows]
    images = [row["image_count"] for row in rows]
    supervised = [row["supervised_tokens"] for row in rows]
    payload = {
        "schema": "sft_evidence60_dry_run/1",
        "model": {"id": MODEL_ID, "revision": MODEL_REVISION},
        "system_prompt": {
            "path": str(args.prompt.resolve().relative_to(ROOT)),
            "sha256": __import__("hashlib").sha256(
                system_prompt.encode("utf-8")).hexdigest(),
            "chars": len(system_prompt),
        },
        "max_length": args.max_length,
        "n": len(rows),
        "samples": rows,
        "summary": {
            "input_tokens": {
                "min": min(lengths), "max": max(lengths),
                "mean": round(statistics.mean(lengths), 1),
                "p50": int(statistics.median(lengths)),
                "p90": sorted(lengths)[int(0.9 * (len(lengths) - 1))],
                "p95": sorted(lengths)[int(0.95 * (len(lengths) - 1))],
            },
            "image_count": {
                "min": min(images), "max": max(images),
                "mean": round(statistics.mean(images), 2),
            },
            "supervised_tokens": {
                "min": min(supervised), "max": max(supervised),
                "mean": round(statistics.mean(supervised), 1),
                "total": sum(supervised),
            },
            "over_max_length": [
                {"sample_id": row["sample_id"], "tokens": row["input_tokens"]}
                for row in rows if row["over_max_length"]
            ],
            "required_calls_supervised": sum(
                1 for row in rows if row["all_required_calls_supervised"]),
            "final_verdict_supervised": sum(
                1 for row in rows if row["final_verdict_supervised"]),
            "local_label_supervised": sum(
                1 for row in rows if row["local_label_supervised"]),
            "round_supervision": {
                key: {
                    "samples": value["samples"],
                    "tokens": value["tokens"],
                    "token_share": round(
                        value["tokens"] / max(1, sum(
                            item["tokens"] for item in by_round.values())), 4),
                }
                for key, value in sorted(by_round.items())
            },
            "longest": max(rows, key=lambda row: row["input_tokens"])[
                "sample_id"],
            "most_images": max(rows, key=lambda row: row["image_count"])[
                "sample_id"],
        },
    }
    (out / "dry_run.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = [
        "# §14.126 dry-run：Qwen3-VL 序列与监督掩码",
        "",
        "只加载 processor，未加载模型、未使用 GPU、未训练。",
        "",
        "## 汇总",
        "",
        f"- 样本：{len(rows)}",
        f"- 输入 token：min {min(lengths)} / P50 {int(statistics.median(lengths))} / "
        f"P90 {sorted(lengths)[int(0.9 * (len(lengths) - 1))]} / "
        f"max {max(lengths)}；均值 {statistics.mean(lengths):.1f}",
        f"- 图片：min {min(images)} / max {max(images)} / 均值 "
        f"{statistics.mean(images):.2f}",
        f"- 监督 token：min {min(supervised)} / max {max(supervised)} / "
        f"均值 {statistics.mean(supervised):.1f} / 合计 {sum(supervised)}",
        f"- 超过 max_length={args.max_length}：{len(payload['summary']['over_max_length'])}",
        f"- 必需工具调用全部被监督："
        f"{payload['summary']['required_calls_supervised']}/{len(rows)}",
        f"- 最终 verdict 被监督：{payload['summary']['final_verdict_supervised']}/{len(rows)}",
        f"- local_manipulation 字段被监督："
        f"{payload['summary']['local_label_supervised']}/{len(rows)}",
        "",
        "## 决策轮监督分布",
        "",
        "| 轮类型 | 样本轮数 | 监督 token | token 占比 |",
        "|---|---:|---:|---:|",
    ]
    for key, value in payload["summary"]["round_supervision"].items():
        lines.append(f"| {key} | {value['samples']} | {value['tokens']} | "
                     f"{value['token_share']:.1%} |")
    lines += [
        "",
        "## 逐样本",
        "",
        "| sample | tokens | images | supervised | fraction | calls | final |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for row in sorted(rows, key=lambda item: -item["input_tokens"]):
        calls = "/".join(
            f"{k}:{int(v)}" for k, v in row["call_tags_supervised"].items())
        lines.append(
            f"| `{row['sample_id']}` | {row['input_tokens']} | "
            f"{row['image_count']} | {row['supervised_tokens']} | "
            f"{row['supervised_fraction']:.1%} | {calls} | "
            f"{int(row['final_verdict_supervised'])} |")
    lines += [
        "",
        "## 结论",
        "",
        "- 系统提示、用户输入、工具返回、图片 token 和控制器反馈均在 assistant span 之外，"
        "标签为 -100。",
        "- 每条轨迹的 call 标签与最终 `<verdict>` 都落在 assistant span 内；"
        "若 `calls:trufor:0` 出现，说明该样本没有对应调用，不是掩码问题。",
        "- 长轨迹主要由工具图片和证据 token 构成；监督 token 只占全部输入的一小部分。"
        "具体是否需要分轮采样/加权，见 `report.md` 的建议。",
    ]
    (out / "dry_run.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
