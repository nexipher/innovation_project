#!/usr/bin/env python3
"""Classify old-Base -> new-Base changes on the 60-image run.

Uses the per-image JSON produced by ``compare_deep60_runs.py`` and the two
records files for the report/synthesis text.  Separates genuine corrections,
regressions and "explicit conclusion -> abstention" cases so the §14.108
report can discuss them with the actual tool calls and model text.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def is_abstain(value) -> bool:
    return value is None or value == "Uncertain"


def classify(old_correct: bool, new_correct: bool, old_abstain: bool,
             new_abstain: bool) -> str:
    if old_correct and new_correct:
        return "conclusion_changed_still_correct"
    if not old_correct and new_correct:
        return "abstain_to_correct" if old_abstain else "corrected"
    if old_correct and not new_correct:
        return "conclusion_to_abstain" if new_abstain else "worsened"
    return "abstain_to_wrong" if old_abstain else "wrong_changed"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", type=Path, required=True)
    parser.add_argument("--old-records", type=Path, required=True)
    parser.add_argument("--current-records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    rows = load(args.comparison.resolve() / "per_image.json")
    old = {r["sample_id"]: r for r in load(args.old_records.resolve())}
    current = {r["sample_id"]: r for r in load(args.current_records.resolve())}
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    buckets = {}
    for row in rows:
        sid = row["sample_id"]
        old_correct = row["base_verdict"] == row["truth"]
        new_correct = row["cur_verdict"] == row["truth"]
        if row["base_verdict"] == row["cur_verdict"]:
            continue
        kind = classify(old_correct, new_correct,
                        is_abstain(row["base_verdict"]),
                        is_abstain(row["cur_verdict"]))
        buckets.setdefault(kind, []).append(row)

    order = ("corrected", "worsened", "conclusion_to_abstain",
             "abstain_to_correct", "abstain_to_wrong",
             "wrong_changed", "conclusion_changed_still_correct")
    labels = {
        "corrected": "改对（旧错→新对）",
        "worsened": "改错（旧对→新错）",
        "conclusion_to_abstain": "明确结论→弃权",
        "abstain_to_correct": "弃权→改对",
        "abstain_to_wrong": "弃权→改错",
        "wrong_changed": "错误之间变化",
        "conclusion_changed_still_correct": "结论变化但仍正确",
    }

    lines = ["# 新版 Base 60 图改判分类", ""]
    for kind in order:
        lines.append(f"- {labels[kind]}：{len(buckets.get(kind, []))}")
    lines += ["", "## 逐类", ""]
    for kind in order:
        items = buckets.get(kind, [])
        if not items:
            continue
        lines += [f"### {labels[kind]}（{len(items)}）", "",
                  "| sample | dataset | truth | 旧 | 新 | PROBE 旧/新 | 调用 旧/新 |",
                  "|---|---|---|---|---|---|---|"]
        for row in items:
            lines.append(
                f"| `{row['sample_id']}` | {row['dataset']} | "
                f"{row['truth']}/{row['truth_local']} | "
                f"{row['base_verdict']}/{row['base_local']} | "
                f"{row['cur_verdict']}/{row['cur_local']} | "
                f"{row['base_probe_score']}/{row['cur_probe_score']} | "
                f"{row['base_executed_order']} / {row['cur_executed_order']} |")
        lines.append("")

    detail = ["# 改判样本：调用与模型原文", ""]
    for kind in order:
        items = buckets.get(kind, [])
        if not items:
            continue
        detail += [f"# {labels[kind]}（{len(items)}）", ""]
        for row in items:
            sid = row["sample_id"]
            detail += [f"## `{sid}`", "",
                       f"- truth: {row['truth']} / {row['truth_local']}",
                       f"- old: {row['base_verdict']}/{row['base_local']} "
                       f"calls={row['base_executed_order']} "
                       f"pim={row['base_pim_called']} "
                       f"elapsed={row['base_elapsed_s']}",
                       f"- new: {row['cur_verdict']}/{row['cur_local']} "
                       f"calls={row['cur_executed_order']} "
                       f"pim={row['cur_pim_called']} "
                       f"elapsed={row['cur_elapsed_s']}",
                       f"- old trace: `{row['base_trace_path']}`",
                       f"- new trace: `{row['cur_trace_path']}`", ""]
            for name, table in (("old", old), ("new", current)):
                record = table.get(sid) or {}
                detail += [f"**{name} report**: {record.get('report')}", "",
                           f"**{name} synthesis**: {record.get('synthesis')}", ""]
    (out / "changes.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "cases.md").write_text("\n".join(detail) + "\n", encoding="utf-8")
    print(f"wrote {out/'changes.md'} and {out/'cases.md'}")
    for kind in order:
        print(f"{labels[kind]}: {len(buckets.get(kind, []))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
