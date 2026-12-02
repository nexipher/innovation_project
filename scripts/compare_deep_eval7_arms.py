#!/usr/bin/env python3
"""Compare two or more deep-eval7 arms on the same seven images.

Each ``--arm label=path`` points at an arm's ``records.json``.  The script
reports overall/local correctness, detection on the five true local edits,
false positives on the two real controls, abstention and PIM usage, plus a
per-image table that marks where the local judgement changed between arms.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
DEFAULT_SAMPLES = ROOT / "sft_data/sft_deep_local_20261202/eval7/samples.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_arms(values):
    arms = []
    for value in values:
        label, sep, path = value.partition("=")
        if not sep:
            raise SystemExit(f"--arm expects label=path, got {value!r}")
        arms.append((label, Path(path)))
    if len(arms) < 2:
        raise SystemExit("need at least two --arm entries")
    return arms


def _abstain(record):
    return (record.get("verdict") == "Uncertain"
            or record.get("local_manipulation") == "Uncertain")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=DEFAULT_SAMPLES)
    parser.add_argument("--arm", action="append", required=True,
                        help="label=records.json (repeat for each arm)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--title", default="深判局部证据 — 多臂对比")
    args = parser.parse_args()

    samples = _load(args.samples)["samples"]
    arms = _parse_arms(args.arm)
    data = {}
    for label, path in arms:
        data[label] = {r["sample_id"]: r for r in _load(path.resolve())}
    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    labels = [label for label, _ in arms]
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        row = dict(sample)
        for label in labels:
            record = data[label][sid]
            row[f"{label}__verdict"] = record.get("verdict")
            row[f"{label}__whole"] = record.get("whole_image_generation")
            row[f"{label}__local"] = record.get("local_manipulation")
            row[f"{label}__order"] = "→".join(record.get("executed_order") or [])
            row[f"{label}__pim"] = bool(record.get("pim_called"))
            row[f"{label}__calls"] = record.get("expert_calls")
            row[f"{label}__report"] = record.get("report")
            row[f"{label}__correct"] = record.get("verdict") == sample["label"]
            row[f"{label}__local_correct"] = (
                record.get("local_manipulation") == sample["local_label"])
            row[f"{label}__abstain"] = _abstain(record)
        locals_ = [row[f"{label}__local"] for label in labels]
        row["local_changed"] = len(set(locals_)) > 1
        rows.append(row)

    with (out_dir / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    edits = [r for r in rows if r["local_label"] == "Tampered"]
    reals = [r for r in rows if r["local_label"] == "Not tampered"]
    summary = {
        "schema": "deep_eval7_multi_arm/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "images": len(rows),
        "arms": {},
        "local_changed_samples": [r["sample_id"] for r in rows if r["local_changed"]],
    }
    for label in labels:
        summary["arms"][label] = {
            "overall_correct": sum(r[f"{label}__correct"] for r in rows),
            "local_correct": sum(r[f"{label}__local_correct"] for r in rows),
            "local_tampered_on_edits": sum(
                r[f"{label}__local"] == "Tampered" for r in edits),
            "real_local_fp": sum(r[f"{label}__local"] == "Tampered" for r in reals),
            "real_local_not_tampered": sum(
                r[f"{label}__local"] == "Not tampered" for r in reals),
            "abstain": sum(r[f"{label}__abstain"] for r in rows),
            "pim_calls": sum(r[f"{label}__pim"] for r in rows),
            "calls": sum(int(r[f"{label}__calls"] or 0) for r in rows),
        }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    header = " | ".join(["sample", "truth local"] + [f"{l} local" for l in labels])
    sep = "|---" * (2 + len(labels)) + "|"
    lines = [
        f"# {args.title}",
        "",
        f"同一组 {len(rows)} 张验证图；每臂读取自己的 records.json。",
        "",
        "## 汇总",
        "",
        "| 指标 | " + " | ".join(labels) + " |",
        "|---|" + "---:|" * len(labels),
    ]
    metric_rows = [
        ("总体判对", "overall_correct", len(rows)),
        ("局部分项判对", "local_correct", len(rows)),
        ("真实编辑局部 Tampered", "local_tampered_on_edits", len(edits)),
        ("真实图局部 Not tampered", "real_local_not_tampered", len(reals)),
        ("真图局部 Tampered 误报", "real_local_fp", len(reals)),
        ("弃权（总体或局部 Uncertain）", "abstain", len(rows)),
        ("PIM 调用", "pim_calls", len(rows)),
        ("专家调用合计", "calls", None),
    ]
    for name, key, denom in metric_rows:
        cells = []
        for label in labels:
            value = summary["arms"][label][key]
            cells.append(f"{value}/{denom}" if denom else str(value))
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "## 逐图",
        "",
        "| " + header + " |",
        sep,
    ]
    for r in rows:
        cells = [f"`{r['sample_id']}`", r["local_label"]]
        for label in labels:
            mark = "" if r[f"{label}__local"] == r["local_label"] else " ✗"
            cells.append(str(r[f"{label}__local"]) + mark)
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        "## 逐图调用与结论",
        "",
    ]
    for r in rows:
        lines.append(f"### `{r['sample_id']}`（{r['category']}）")
        lines.append("")
        lines.append(f"- 真值：{r['label']} / {r['local_label']}。")
        for label in labels:
            lines.append(
                f"- {label}：{r[f'{label}__verdict']}/{r[f'{label}__whole']}/"
                f"{r[f'{label}__local']}；调用 {r[f'{label}__order'] or '无'}；"
                f"PIM={'Y' if r[f'{label}__pim'] else 'N'}；"
                f"报告：{r[f'{label}__report']}")
        lines.append("")
    lines += [
        "## 边界",
        "",
        "7 张验证图，样本量小，只用于判断训练目标是否有方向性变化；"
        "固定证据臂各臂证据集合相同，差异只来自模型判读；"
        "追答回放臂的调用序列可能不同，需按 order 对照证据集合。",
    ]
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
