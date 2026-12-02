#!/usr/bin/env python3
"""Compare Base and coverage-contrast LoRA on the five holdout images."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/sft_deep_local_20261202/coverage_contrast"
HOLDOUT = BASE / "holdout.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _final_verdict(text: str) -> dict:
    match = re.search(r"<verdict>\s*", text)
    if not match:
        return {}
    rest = text[match.end():]
    start = rest.find("{")
    if start < 0:
        return {}
    try:
        obj, _ = json.JSONDecoder().raw_decode(rest[start:])
    except ValueError:
        return {}
    return obj if isinstance(obj, dict) else {}


def _assistant_turns(trace: dict) -> list[dict]:
    return [turn for turn in trace["conversations"]
            if turn.get("from") == "gpt"]


def _flags(text: str) -> dict:
    low = text.lower()
    return {
        "mentions_coverage": "覆盖" in text,
        "mentions_reliability": "可靠" in text,
        "insufficient": any(term in text for term in (
            "覆盖不足", "未覆盖", "没有覆盖", "可靠性低", "低可靠", "不可靠",
            "置信度低")),
        "sufficient": any(term in text for term in (
            "覆盖充分", "覆盖主体", "覆盖整个", "可靠性高", "高可靠",
            "证据足够", "足以支持", "无需调用", "不调用")),
        "edge_natural": any(term in text for term in (
            "边缘", "水印", "自然", "非篡改", "Not tampered")),
        "mentions_pim": "pim" in low,
    }


def _case(record: dict, expected: dict) -> dict:
    trace = _load(ROOT / record["trace_path"])
    assistants = _assistant_turns(trace)
    decision = ""
    for turn in assistants:
        if "<call_pim>" in turn.get("value", ""):
            decision = turn["value"]
            break
    final_text = assistants[-1]["value"] if assistants else ""
    if not decision:
        decision = final_text
    verdict = _final_verdict(final_text)
    order = record.get("executed_order") or []
    followups = order[2:] if len(order) >= 2 else list(order)
    action = "pim" if any(call == "pim" for call in followups) else "close"
    return {
        "sample_id": record["sample_id"],
        "category": record.get("category"),
        "expected_action": expected["expected_action"],
        "expected_local": expected["local_label"],
        "executed_order": order,
        "followup_calls": followups,
        "action": action,
        "action_correct": action == expected["expected_action"],
        "local_manipulation": verdict.get("local_manipulation"),
        "whole_image_generation": verdict.get("whole_image_generation"),
        "verdict": verdict.get("verdict"),
        "local_correct": verdict.get("local_manipulation") == expected["local_label"],
        "decision_text": decision,
        "final_text": final_text,
        "decision_flags": _flags(decision),
        "final_flags": _flags(final_text),
        "trace_path": record["trace_path"],
    }


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path,
                        default=BASE / "holdout_eval/base/records.json")
    parser.add_argument("--lora", type=Path,
                        default=BASE / "holdout_eval/lora/records.json")
    parser.add_argument("--out", type=Path,
                        default=BASE / "holdout_eval/comparison")
    args = parser.parse_args()
    holdout = {row["sample_id"]: row for row in _load(HOLDOUT)["samples"]}
    base = {row["sample_id"]: row for row in _load(args.base)}
    lora = {row["sample_id"]: row for row in _load(args.lora)}
    rows = []
    for sid, expected in holdout.items():
        b = _case(base[sid], expected)
        l = _case(lora[sid], expected)
        rows.append({"sample_id": sid, "expected": expected,
                     "base": b, "lora": l})
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["sample_id", "expected_action", "expected_local",
                  "base_action", "base_local", "base_action_correct",
                  "base_local_correct", "base_followup_calls",
                  "lora_action", "lora_local", "lora_action_correct",
                  "lora_local_correct", "lora_followup_calls"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            b, l = row["base"], row["lora"]
            writer.writerow({
                "sample_id": row["sample_id"],
                "expected_action": row["expected"]["expected_action"],
                "expected_local": row["expected"]["local_label"],
                "base_action": b["action"], "base_local": b["local_manipulation"],
                "base_action_correct": b["action_correct"],
                "base_local_correct": b["local_correct"],
                "base_followup_calls": "→".join(b["followup_calls"]) or "close",
                "lora_action": l["action"], "lora_local": l["local_manipulation"],
                "lora_action_correct": l["action_correct"],
                "lora_local_correct": l["local_correct"],
                "lora_followup_calls": "→".join(l["followup_calls"]) or "close",
            })
    summary = {
        "schema": "coverage_contrast_holdout_analysis/1",
        "images": len(rows),
        "base_action_correct": sum(r["base"]["action_correct"] for r in rows),
        "lora_action_correct": sum(r["lora"]["action_correct"] for r in rows),
        "base_local_correct": sum(r["base"]["local_correct"] for r in rows),
        "lora_local_correct": sum(r["lora"]["local_correct"] for r in rows),
        "base_pim_calls": sum(r["base"]["action"] == "pim" for r in rows),
        "lora_pim_calls": sum(r["lora"]["action"] == "pim" for r in rows),
    }
    (out / "summary.json").write_text(
        json.dumps({**summary, "rows": rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = ["# 覆盖对照 LoRA — holdout 对比", "",
             f"5 张隔离留出图；固定前缀 `probe→trufor`，PIM 可用。", "",
             "| sample | 期望动作 | Base 动作 | Base 局部 | LoRA 动作 | LoRA 局部 |",
             "|---|---|---|---|---|---|"]
    for row in rows:
        b, l = row["base"], row["lora"]
        lines.append(f"| `{row['sample_id']}` | {row['expected']['expected_action']} | "
                     f"{b['action']} | {b['local_manipulation']} | "
                     f"{l['action']} | {l['local_manipulation']} |")
    lines += ["", "## 汇总", "",
              f"- Base 动作正确 {summary['base_action_correct']}/5，局部正确 "
              f"{summary['base_local_correct']}/5，PIM {summary['base_pim_calls']}/5。",
              f"- LoRA 动作正确 {summary['lora_action_correct']}/5，局部正确 "
              f"{summary['lora_local_correct']}/5，PIM {summary['lora_pim_calls']}/5。",
              "", "## 逐图理由", ""]
    for row in rows:
        lines.append(f"### `{row['sample_id']}`（期望 {row['expected']['expected_action']}）")
        lines.append("")
        for arm in ("base", "lora"):
            item = row[arm]
            lines.append(f"- {arm}: action={item['action']} "
                         f"local={item['local_manipulation']} "
                         f"flags={item['decision_flags']}")
            lines.append(f"  - decision: {item['decision_text'][:1200]}")
            lines.append(f"  - final: {item['final_text'][:1200]}")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
