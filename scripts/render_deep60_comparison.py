#!/usr/bin/env python3
"""Render the §14.97-vs-§14.99 comparison JSON as a Markdown report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def pct(value, digits=3):
    return "—" if value is None else f"{value:.{digits}f}"


def verdict(value):
    return "—" if value is None else value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--title",
                        default="60 图自主深判：§14.97 基线 vs §14.99 PROBE 五档重跑")
    args = parser.parse_args()
    run = args.run.resolve()
    summary = load(run / "comparison/summary.json")
    rows = load(run / "comparison/per_image.json")
    base = summary["baseline_metrics"]
    cur = summary["current_metrics"]

    lines = [f"# {args.title}", ""]
    lines.append(f"- baseline: `{summary['baseline']}`")
    lines.append(f"- current: `{summary['current']}`")
    lines.append("")
    lines.append("## 总览（弃权计 60 分母）")
    lines.append("")
    lines.append("| 指标 | baseline | current |")
    lines.append("|---|---:|---:|")
    for key, label in (
        ("correct", "总体判对"),
        ("abstain", "弃权"),
        ("real_false_positive", "真图误报 /24"),
        ("local_tampered", "编辑局部 Tampered /18"),
        ("local_false_positive", "未编辑局部误报 /42"),
        ("iou_bbox_mean", "IoU mask-bbox (n=18)"),
        ("iou_mask_mean", "IoU mask-pixel (n=18)"),
        ("calls_total", "专家调用"),
        ("elapsed_s_total", "耗时 s"),
    ):
        left = base[key]
        right = cur[key]
        if key.startswith("iou"):
            left = pct(left, 4)
            right = pct(right, 4)
        lines.append(f"| {label} | {left} | {right} |")
    lines.append("")
    lines.append("## 五数据集")
    lines.append("")
    lines.append("| 数据集 | 总体 baseline→current | 弃权 | 真图误报 | 局部 Tampered | 局部误报 | IoU | 调用 | 耗时 s |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for dataset in DATASETS:
        b = summary["per_dataset"][dataset]["base"]
        c = summary["per_dataset"][dataset]["cur"]
        lines.append(
            f"| {dataset} | {b['correct']}/{b['n']}→{c['correct']}/{c['n']} "
            f"| {b['abstain']}→{c['abstain']} "
            f"| {b['real_false_positive']}/{b['real_n']}→"
            f"{c['real_false_positive']}/{c['real_n']} "
            f"| {b['local_tampered']}/{b['edited_n']}→"
            f"{c['local_tampered']}/{c['edited_n']} "
            f"| {b['local_false_positive']}/{b['unedited_n']}→"
            f"{c['local_false_positive']}/{c['unedited_n']} "
            f"| {pct(b['iou_bbox_mean'])}→{pct(c['iou_bbox_mean'])} "
            f"| {b['calls_total']}→{c['calls_total']} "
            f"| {b['elapsed_s_total']}→{c['elapsed_s_total']} |")
    lines.append("")
    lines.append("## 逐图")
    lines.append("")
    lines.append("| sample | dataset | truth | base 总体/局部 | cur 总体/局部 | base IoU | cur IoU | PROBE | TruFor | 调用 |")
    lines.append("|---|---|---|---|---|---:|---:|---:|---:|---:|")
    for row in rows:
        truth = ("Fake" if row["truth"] == "Fake" else "Real")
        truth += "/" + (row["truth_local"] or "—")
        lines.append(
            f"| `{row['sample_id']}` | {row['dataset']} | {truth} "
            f"| {verdict(row['base_verdict'])}/{verdict(row['base_local'])} "
            f"| {verdict(row['cur_verdict'])}/{verdict(row['cur_local'])} "
            f"| {pct(row['base_iou_bbox'])} | {pct(row['cur_iou_bbox'])} "
            f"| {pct(row['cur_probe_score'], 6)} "
            f"| {pct(row['cur_trufor_score'], 6)} | {row['cur_expert_calls']} |")
    lines.append("")
    lines.append("## 改判与错例")
    lines.append("")
    comparison = summary["comparison"]
    for key, label in (
        ("overall_changed_ids", "总体改判"),
        ("local_changed_ids", "局部改判"),
        ("current_abstain_ids", "当前弃权"),
        ("current_real_fp_ids", "当前真图误报"),
        ("current_local_fp_ids", "当前未编辑局部误报"),
        ("current_local_miss_ids", "当前编辑局部漏检"),
        ("current_last_check_changed_ids", "LAST CHECK 改判"),
    ):
        lines.append(f"### {label}（{len(comparison[key])}）")
        lines.append("")
        for sid in comparison[key]:
            lines.append(f"- `{sid}`")
        lines.append("")
    (run / "comparison/report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {run / 'comparison/report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
