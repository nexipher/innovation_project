#!/usr/bin/env python3
"""Write the §14.108 old-vs-new Base summary with per-expert call counts.

Reads the comparison written by ``compare_deep60_runs.py`` and the two
combined records files, then emits ``comparison/analysis.md``.  Overall and
per-dataset metrics come from the comparison summary; tool counts and change
buckets are computed here from the records.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def is_abstain(value) -> bool:
    return value is None or value == "Uncertain"


def tool_name(value: str) -> str:
    if value in ("probe_dino_expert", "probe"):
        return "probe"
    if value in ("trufor_expert", "trufor"):
        return "trufor"
    if value in ("pim_expert", "pim"):
        return "pim"
    return str(value)


def expert_counts(records: list[dict]) -> dict:
    counts = Counter()
    for record in records:
        for value in record.get("executed_order") or []:
            counts[tool_name(value)] += 1
    return {
        "probe": counts.get("probe", 0),
        "trufor": counts.get("trufor", 0),
        "pim": counts.get("pim", 0),
        "total": sum(counts.values()),
    }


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
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--old-records", type=Path, required=True)
    parser.add_argument("--new-records", type=Path, required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    summary = load(run / "comparison/summary.json")
    rows = load(run / "comparison/per_image.json")
    old_records = load(args.old_records.resolve())
    new_records = load(args.new_records.resolve())
    old_by = {r["sample_id"]: r for r in old_records}
    new_by = {r["sample_id"]: r for r in new_records}
    dataset_by = {r["sample_id"]: r["dataset"] for r in rows}

    buckets = Counter()
    bucket_ids = {}
    for row in rows:
        if row["base_verdict"] == row["cur_verdict"]:
            continue
        kind = classify(row["base_verdict"] == row["truth"],
                        row["cur_verdict"] == row["truth"],
                        is_abstain(row["base_verdict"]),
                        is_abstain(row["cur_verdict"]))
        buckets[kind] += 1
        bucket_ids.setdefault(kind, []).append(row["sample_id"])

    def f(value, digits=3):
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.{digits}f}"
        return str(value)

    lines = ["# 新版 Base 60 图总览（旧 Base → 新版 Base）", ""]
    lines += ["| 指标 | 旧 Base (41cb7b67) | 新版 Base |",
              "|---|---:|---:|"]
    base = summary["baseline_metrics"]
    cur = summary["current_metrics"]
    for key, label in (
        ("correct", "总体判对 /60"),
        ("accuracy_with_abstain_denominator", "准确率（弃权计分母）"),
        ("abstain", "弃权"),
        ("real_false_positive", "真图误报 /24"),
        ("local_tampered", "编辑局部 Tampered /18"),
        ("local_false_positive", "未编辑局部误报 /42"),
        ("iou_bbox_mean", "IoU mask-bbox (n=18)"),
        ("iou_mask_mean", "IoU mask-pixel (n=18)"),
        ("calls_total", "专家调用总数"),
        ("calls_mean", "场均调用"),
        ("elapsed_s_total", "端到端耗时 s"),
        ("elapsed_s_mean", "平均每图 s"),
        ("whole_sync", "整图字段==verdict"),
    ):
        digits = 4 if key.startswith("iou") else 3
        lines.append(f"| {label} | {f(base[key], digits)} | {f(cur[key], digits)} |")
    lines.append("")

    old_counts = expert_counts(old_records)
    new_counts = expert_counts(new_records)
    lines += ["## 各专家调用次数", "",
              "| 专家 | 旧 Base | 新版 Base |", "|---|---:|---:|"]
    for tool in ("probe", "trufor", "pim"):
        lines.append(f"| {tool} | {old_counts[tool]} | {new_counts[tool]} |")
    lines.append(f"| 合计 | {old_counts['total']} | {new_counts['total']} |")
    lines.append("")

    lines += ["## 五数据集", "",
              "| 数据集 | 总体旧→新 | 弃权 | 真图误报 | 局部 Tampered | 局部误报 | IoU | probe/trufor/pim（旧→新） | 耗时 s |",
              "|---|---|---:|---:|---:|---:|---:|---|---:|"]
    for dataset in DATASETS:
        b = summary["per_dataset"][dataset]["base"]
        c = summary["per_dataset"][dataset]["cur"]
        ids = {row["sample_id"] for row in rows if row["dataset"] == dataset}
        oc = expert_counts([r for r in old_records if r["sample_id"] in ids])
        nc = expert_counts([r for r in new_records if r["sample_id"] in ids])
        lines.append(
            f"| {dataset} | {b['correct']}/{b['n']}→{c['correct']}/{c['n']} "
            f"| {b['abstain']}→{c['abstain']} "
            f"| {b['real_false_positive']}/{b['real_n']}→"
            f"{c['real_false_positive']}/{c['real_n']} "
            f"| {b['local_tampered']}/{b['edited_n']}→"
            f"{c['local_tampered']}/{c['edited_n']} "
            f"| {b['local_false_positive']}/{b['unedited_n']}→"
            f"{c['local_false_positive']}/{c['unedited_n']} "
            f"| {f(b['iou_bbox_mean'], 4)}→{f(c['iou_bbox_mean'], 4)} "
            f"| {oc['probe']}/{oc['trufor']}/{oc['pim']}→"
            f"{nc['probe']}/{nc['trufor']}/{nc['pim']} "
            f"| {b['elapsed_s_total']}→{c['elapsed_s_total']} |")
    lines.append("")

    labels = {
        "corrected": "改对",
        "worsened": "改错",
        "conclusion_to_abstain": "明确结论→弃权",
        "abstain_to_correct": "弃权→改对",
        "abstain_to_wrong": "弃权→改错",
        "wrong_changed": "错误之间变化",
        "conclusion_changed_still_correct": "结论变化但仍正确",
    }
    lines += ["## 改判分类", ""]
    for key in ("corrected", "worsened", "conclusion_to_abstain",
                "abstain_to_correct", "abstain_to_wrong",
                "wrong_changed", "conclusion_changed_still_correct"):
        lines.append(f"- {labels[key]}: {buckets.get(key, 0)}"
                     + (f"（{', '.join(bucket_ids[key])}）"
                        if bucket_ids.get(key) else ""))
    lines += ["", "逐条原文与调用见 `changes.md` / `cases.md`；逐图指标见 "
              "`per_image.json`、`per_image.csv` 与 `report.md`。", ""]
    (run / "comparison/analysis.md").write_text(
        "\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
