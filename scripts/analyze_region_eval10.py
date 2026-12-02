#!/usr/bin/env python3
"""Compare old-evidence Base, new-evidence Base and new-evidence LoRA."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202"
SAMPLES = BASE / "eval10_samples.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _final_verdict(text: str) -> dict:
    marker = "<verdict>"
    if marker not in text:
        return {}
    rest = text.split(marker, 1)[1]
    if "</verdict>" in rest:
        rest = rest.split("</verdict>", 1)[0]
    start = rest.find("{")
    if start < 0:
        return {}
    try:
        obj, _ = json.JSONDecoder().raw_decode(rest[start:])
    except ValueError:
        return {}
    return obj if isinstance(obj, dict) else {}


def _assistant(trace: dict) -> list[str]:
    return [m["value"] for m in trace["conversations"]
            if m.get("from") == "gpt"]


def _pim_stats(trace: dict) -> dict:
    for m in trace["conversations"]:
        if m.get("from") != "user" or not m["value"].lstrip().startswith("{"):
            continue
        try:
            payload = json.loads(m["value"])
        except ValueError:
            continue
        if payload.get("expert") == "pim":
            return payload.get("map_stats") or {}
    return {}


def _case(record: dict, expected: dict) -> dict:
    trace = _load(ROOT / record["trace_path"])
    turns = _assistant(trace)
    final_text = turns[-1] if turns else ""
    verdict = _final_verdict(final_text)
    order = record.get("executed_order") or []
    followups = order[2:] if len(order) >= 2 else list(order)
    action = "pim" if any(x == "pim" for x in followups) else "close"
    pim = _pim_stats(trace)
    return {
        "sample_id": record["sample_id"],
        "expected_action": expected["expected_action"],
        "expected_local": expected["local_label"],
        "followup_calls": followups,
        "action": action,
        "action_correct": action == expected["expected_action"],
        "local_manipulation": verdict.get("local_manipulation"),
        "local_correct": verdict.get("local_manipulation") == expected["local_label"],
        "verdict": verdict.get("verdict"),
        "whole_image_generation": verdict.get("whole_image_generation"),
        "pim_high_fraction": pim.get("high_response_fraction"),
        "pim_peak": pim.get("anomaly_peak"),
        "final_text": final_text,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--old-base", type=Path,
                        default=BASE / "eval10/old_base/records.json")
    parser.add_argument("--new-base", type=Path,
                        default=BASE / "eval10/new_base/records.json")
    parser.add_argument("--new-lora", type=Path,
                        default=BASE / "eval10/new_lora/records.json")
    parser.add_argument("--out", type=Path, default=BASE / "eval10/comparison")
    args = parser.parse_args()
    samples = {s["sample_id"]: s for s in _load(SAMPLES)["samples"]}
    arms = {
        "old_base": {r["sample_id"]: r for r in _load(args.old_base)},
        "new_base": {r["sample_id"]: r for r in _load(args.new_base)},
        "new_lora": {r["sample_id"]: r for r in _load(args.new_lora)},
    }
    rows = []
    for sid, expected in samples.items():
        rows.append({"sample_id": sid, "expected": expected,
                     **{arm: _case(data[sid], expected) for arm, data in arms.items()}})
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["sample_id", "set", "expected_action", "expected_local"]
        for arm in arms:
            fields += [f"{arm}_action", f"{arm}_local", f"{arm}_action_correct",
                       f"{arm}_local_correct", f"{arm}_pim_high"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            item = {"sample_id": row["sample_id"],
                    "set": row["expected"].get("set"),
                    "expected_action": row["expected"]["expected_action"],
                    "expected_local": row["expected"]["local_label"]}
            for arm in arms:
                a = row[arm]
                item[f"{arm}_action"] = a["action"]
                item[f"{arm}_local"] = a["local_manipulation"]
                item[f"{arm}_action_correct"] = a["action_correct"]
                item[f"{arm}_local_correct"] = a["local_correct"]
                item[f"{arm}_pim_high"] = a["pim_high_fraction"]
            writer.writerow(item)
    summary = {"schema": "region_eval10/1", "images": len(rows), "arms": {}}
    for arm in arms:
        summary["arms"][arm] = {
            "action_correct": sum(row[arm]["action_correct"] for row in rows),
            "local_correct": sum(row[arm]["local_correct"] for row in rows),
            "pim_calls": sum(row[arm]["action"] == "pim" for row in rows),
        }
    (out / "summary.json").write_text(
        json.dumps({**summary, "rows": rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = ["# 区域证据三臂对比（10 图）", "",
             "| sample | set | 期望动作 | old Base | new Base | new LoRA |",
             "|---|---|---|---|---|---|"]
    for row in rows:
        cells = []
        for arm in arms:
            a = row[arm]
            cells.append(f"{a['action']}/{a['local_manipulation']}")
        lines.append(f"| `{row['sample_id']}` | {row['expected'].get('set')} | "
                     f"{row['expected']['expected_action']} | " + " | ".join(cells) + " |")
    lines += ["", "## 汇总", ""]
    for arm, item in summary["arms"].items():
        lines.append(f"- {arm}: 动作 {item['action_correct']}/10，局部 "
                     f"{item['local_correct']}/10，PIM {item['pim_calls']}/10。")
    lines += ["", "## 逐图完整理由", ""]
    for row in rows:
        lines.append(f"### `{row['sample_id']}`（{row['expected'].get('set')}）")
        for arm in arms:
            lines.append(f"- {arm}: {row[arm]['final_text'][:1800]}")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
