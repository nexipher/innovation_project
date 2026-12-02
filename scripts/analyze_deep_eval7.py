#!/usr/bin/env python3
"""Compare Base and LoRA on the seven-image deep local-evidence set."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/sft_deep_local_20261202/eval7/base/records.json"
LORA = ROOT / "sft_data/sft_deep_local_20261202/eval7/lora/records.json"
SAMPLES = ROOT / "sft_data/sft_deep_local_20261202/eval7/samples.json"
OUT = ROOT / "sft_data/sft_deep_local_20261202/eval7/comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--lora", type=Path, default=LORA)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    samples = _load(SAMPLES)["samples"]
    base = {r["sample_id"]: r for r in _load(args.base)}
    lora = {r["sample_id"]: r for r in _load(args.lora)}
    out_dir = args.out
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        b, l = base[sid], lora[sid]
        rows.append({
            **sample,
            "base_verdict": b.get("verdict"),
            "base_whole": b.get("whole_image_generation"),
            "base_local": b.get("local_manipulation"),
            "base_order": "→".join(b.get("executed_order") or []),
            "base_pim": b.get("pim_called"),
            "base_calls": b.get("expert_calls"),
            "base_report": b.get("report"),
            "lora_verdict": l.get("verdict"),
            "lora_whole": l.get("whole_image_generation"),
            "lora_local": l.get("local_manipulation"),
            "lora_order": "→".join(l.get("executed_order") or []),
            "lora_pim": l.get("pim_called"),
            "lora_calls": l.get("expert_calls"),
            "lora_report": l.get("report"),
            "base_correct": b.get("verdict") == sample["label"],
            "lora_correct": l.get("verdict") == sample["label"],
            "base_local_correct": b.get("local_manipulation") == sample["local_label"],
            "lora_local_correct": l.get("local_manipulation") == sample["local_label"],
            "base_abstain": b.get("verdict") == "Uncertain" or b.get("local_manipulation") == "Uncertain",
            "lora_abstain": l.get("verdict") == "Uncertain" or l.get("local_manipulation") == "Uncertain",
        })
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    edits = [r for r in rows if r["local_label"] == "Tampered"]
    reals = [r for r in rows if r["local_label"] == "Not tampered"]
    summary = {
        "schema": "deep_eval7_analysis/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "images": len(rows),
        "base_overall_correct": sum(r["base_correct"] for r in rows),
        "lora_overall_correct": sum(r["lora_correct"] for r in rows),
        "base_local_correct": sum(r["base_local_correct"] for r in rows),
        "lora_local_correct": sum(r["lora_local_correct"] for r in rows),
        "base_local_tampered_on_edits": sum(r["base_local"] == "Tampered" for r in edits),
        "lora_local_tampered_on_edits": sum(r["lora_local"] == "Tampered" for r in edits),
        "base_real_local_fp": sum(r["base_local"] == "Tampered" for r in reals),
        "lora_real_local_fp": sum(r["lora_local"] == "Tampered" for r in reals),
        "base_abstain": sum(r["base_abstain"] for r in rows),
        "lora_abstain": sum(r["lora_abstain"] for r in rows),
        "base_calls": sum(int(r["base_calls"] or 0) for r in rows),
        "lora_calls": sum(int(r["lora_calls"] or 0) for r in rows),
        "base_pim_calls": sum(bool(r["base_pim"]) for r in rows),
        "lora_pim_calls": sum(bool(r["lora_pim"]) for r in rows),
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 深判局部证据 SFT 小试 — Base vs LoRA（7 图）",
        "",
        "同一 7 张验证图；Base 与 LoRA 均使用真实 PROBE/TruFor/PIM、深判、"
        "FIRST LOOK/LAST CHECK 关闭；PIM 由模型自行选择。",
        "",
        "## 汇总",
        "",
        "| 指标 | Base | LoRA |",
        "|---|---:|---:|",
        f"| 总体判对 | {summary['base_overall_correct']}/7 | {summary['lora_overall_correct']}/7 |",
        f"| 局部分项判对 | {summary['base_local_correct']}/7 | {summary['lora_local_correct']}/7 |",
        f"| 真实编辑局部 Tampered | {summary['base_local_tampered_on_edits']}/5 | {summary['lora_local_tampered_on_edits']}/5 |",
        f"| 真图局部 Tampered 误报 | {summary['base_real_local_fp']}/2 | {summary['lora_real_local_fp']}/2 |",
        f"| 弃权（总体或局部 Uncertain） | {summary['base_abstain']}/7 | {summary['lora_abstain']}/7 |",
        f"| 专家调用 | {summary['base_calls']} | {summary['lora_calls']} |",
        f"| PIM 调用 | {summary['base_pim_calls']}/7 | {summary['lora_pim_calls']}/7 |",
        "",
        "## 逐图",
        "",
        "| sample | category | truth local | Base local | LoRA local | Base order | LoRA order | PIM B/L |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['category']} | {r['local_label']} | "
            f"{r['base_local']} | {r['lora_local']} | {r['base_order']} | "
            f"{r['lora_order']} | {'Y' if r['base_pim'] else 'N'}/"
            f"{'Y' if r['lora_pim'] else 'N'} |")
    lines += [
        "",
        "## 逐图判读",
        "",
    ]
    for r in rows:
        lines += [
            f"### `{r['sample_id']}`（{r['category']}）",
            "",
            f"- 真值：{r['label']} / {r['local_label']}。",
            f"- Base：{r['base_verdict']}/{r['base_whole']}/{r['base_local']}；"
            f"调用 {r['base_order'] or '无'}；报告：{r['base_report']}",
            f"- LoRA：{r['lora_verdict']}/{r['lora_whole']}/{r['lora_local']}；"
            f"调用 {r['lora_order'] or '无'}；报告：{r['lora_report']}",
            "",
        ]
    lines += [
        "## 边界",
        "",
        "7 张验证图，样本量小；PIM 是可选工具，两臂调用顺序可能不同，"
        "因此每张的实际证据集合需按 order 对照。未使用训练图；未改阈值/专家/"
        "控制器规则；未训练新数据。",
    ]
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
