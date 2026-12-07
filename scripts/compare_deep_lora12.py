#!/usr/bin/env python3
"""Compare old Base (41cb7b67) -> current Base -> current LoRA on 12 images.

The 12 sample records are the locked manifest from
``scripts/build_deep_lora12_manifest.py``.  Overall truth and IoU follow the
same rules as ``compare_deep60_runs.py``; the old arm is read from the
completed 60-image batch records, so only the current Base and LoRA are new
runs.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.compare_deep60_runs import (  # noqa: E402
    is_abstain,
    load,
    score_record,
)

ARMS = ("old", "base", "lora")
KEYS = ("verdict", "whole", "local", "certainty", "report",
        "expert_calls", "probe_score", "trufor_score", "pim_called",
        "model_turns", "halting_reason", "elapsed_s", "executed_order",
        "trace_path", "iou_bbox", "iou_mask", "mask_ok", "localized",
        "pred_bbox", "last_check_changes", "coverage_check",
        "last_check_checks")


def metrics_for(rows: list[dict], arm: str) -> dict:
    n = len(rows)
    authentic = [r for r in rows if r["class"] == "authentic"]
    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    unedited = [r for r in rows if r["truth_local"] != "Tampered"]
    iou_bbox = [r[f"{arm}_iou_bbox"] for r in edited if r[f"{arm}_mask_ok"]]
    iou_mask = [r[f"{arm}_iou_mask"] for r in edited if r[f"{arm}_mask_ok"]]
    calls = [r[f"{arm}_expert_calls"] for r in rows]
    times = [r[f"{arm}_elapsed_s"] for r in rows]
    correct = sum(1 for r in rows if r[f"{arm}_verdict"] == r["truth"])
    return {
        "n": n,
        "correct": correct,
        "accuracy_with_abstain_denominator": correct / n if n else None,
        "abstain": sum(1 for r in rows if is_abstain(r[f"{arm}_verdict"])),
        "real_n": len(authentic),
        "real_false_positive": sum(1 for r in authentic
                                   if r[f"{arm}_verdict"] == "Fake"),
        "edited_n": len(edited),
        "local_tampered": sum(1 for r in edited
                              if r[f"{arm}_local"] == "Tampered"),
        "unedited_n": len(unedited),
        "local_false_positive": sum(1 for r in unedited
                                    if r[f"{arm}_local"] == "Tampered"),
        "iou_bbox_mean": sum(iou_bbox) / len(iou_bbox) if iou_bbox else None,
        "iou_bbox_n": len(iou_bbox),
        "iou_mask_mean": sum(iou_mask) / len(iou_mask) if iou_mask else None,
        "iou_mask_n": len(iou_mask),
        "localized_n": sum(1 for r in edited if r[f"{arm}_localized"]),
        "calls_total": sum(calls),
        "calls_mean": round(statistics.mean(calls), 2) if calls else None,
        "pim_called": sum(1 for r in rows if r[f"{arm}_pim_called"]),
        "elapsed_s_total": round(sum(times), 1),
        "elapsed_s_mean": round(statistics.mean(times), 2) if times else None,
        "whole_sync": sum(1 for r in rows if r[f"{arm}_whole"]
                          == r[f"{arm}_verdict"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--old", type=Path, required=True)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--lora", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    manifest = load(args.manifest.resolve())
    samples = manifest["samples"]
    old_records = {r["sample_id"]: r for r in load(args.old.resolve())}
    base_records = {r["sample_id"]: r for r in load(
        args.base.resolve() / "records.json")}
    lora_records = {r["sample_id"]: r for r in load(
        args.lora.resolve() / "records.json")}
    records = {"old": old_records, "base": base_records, "lora": lora_records}
    for arm, table in records.items():
        missing = [s["sample_id"] for s in samples
                   if s["sample_id"] not in table]
        if missing:
            raise SystemExit(f"{arm}: missing records: {missing}")

    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        scored = {arm: score_record(records[arm][sid], sample) for arm in ARMS}
        row = {
            "sample_id": sid,
            "dataset": sample["dataset"],
            "group": sample.get("group"),
            "class": sample.get("class"),
            "category": sample.get("eval_category"),
            "truth": scored["old"]["truth"],
            "truth_local": scored["old"]["truth_local"],
            "truth_whole": scored["old"]["truth_whole"],
            "mask_path": sample.get("mask_path"),
        }
        for arm in ARMS:
            for key in KEYS:
                row[f"{arm}_{key}"] = scored[arm][key]
            row[f"{arm}_synthesis"] = records[arm][sid].get("synthesis")
        rows.append(row)

    metrics = {arm: metrics_for(rows, arm) for arm in ARMS}
    changes = {
        "old_to_base_overall": [r["sample_id"] for r in rows
                                if r["old_verdict"] != r["base_verdict"]],
        "old_to_base_local": [r["sample_id"] for r in rows
                              if r["old_local"] != r["base_local"]],
        "base_to_lora_overall": [r["sample_id"] for r in rows
                                 if r["base_verdict"] != r["lora_verdict"]],
        "base_to_lora_local": [r["sample_id"] for r in rows
                               if r["base_local"] != r["lora_local"]],
        "base_abstain_ids": [r["sample_id"] for r in rows
                             if is_abstain(r["base_verdict"])],
        "lora_abstain_ids": [r["sample_id"] for r in rows
                             if is_abstain(r["lora_verdict"])],
        "base_real_fp_ids": [r["sample_id"] for r in rows
                             if r["class"] == "authentic"
                             and r["base_verdict"] == "Fake"],
        "lora_real_fp_ids": [r["sample_id"] for r in rows
                             if r["class"] == "authentic"
                             and r["lora_verdict"] == "Fake"],
        "base_local_fp_ids": [r["sample_id"] for r in rows
                              if r["truth_local"] != "Tampered"
                              and r["base_local"] == "Tampered"],
        "lora_local_fp_ids": [r["sample_id"] for r in rows
                              if r["truth_local"] != "Tampered"
                              and r["lora_local"] == "Tampered"],
        "base_local_miss_ids": [r["sample_id"] for r in rows
                                if r["truth_local"] == "Tampered"
                                and r["base_local"] != "Tampered"],
        "lora_local_miss_ids": [r["sample_id"] for r in rows
                                if r["truth_local"] == "Tampered"
                                and r["lora_local"] != "Tampered"],
    }
    summary = {
        "schema": "deep_lora12_comparison/1",
        "manifest": str(args.manifest.resolve()),
        "old_run": str(args.old.resolve()),
        "base_run": str(args.base.resolve()),
        "lora_run": str(args.lora.resolve()),
        "metrics": metrics,
        "changes": changes,
    }

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "sample_id", "dataset", "category", "truth", "truth_local",
            "old_verdict", "base_verdict", "lora_verdict",
            "old_local", "base_local", "lora_local",
            "old_iou_bbox", "base_iou_bbox", "lora_iou_bbox",
            "old_probe", "base_probe", "lora_probe",
            "old_calls", "base_calls", "lora_calls",
            "old_pim", "base_pim", "lora_pim"])
        for row in rows:
            writer.writerow([
                row["sample_id"], row["dataset"], row["category"],
                row["truth"], row["truth_local"],
                row["old_verdict"], row["base_verdict"], row["lora_verdict"],
                row["old_local"], row["base_local"], row["lora_local"],
                row["old_iou_bbox"], row["base_iou_bbox"],
                row["lora_iou_bbox"],
                row["old_probe_score"], row["base_probe_score"],
                row["lora_probe_score"],
                row["old_expert_calls"], row["base_expert_calls"],
                row["lora_expert_calls"],
                row["old_pim_called"], row["base_pim_called"],
                row["lora_pim_called"]])

    def fmt(value):
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.3f}"
        return str(value)

    lines = ["# 12 图三臂对照：旧 Base → 当前 Base → 当前 LoRA", "",
             "| 指标 | 旧 Base (41cb7b67) | 当前 Base | 当前 LoRA |",
             "|---|---:|---:|---:|"]
    metric_rows = [
        ("总体判对（弃权计分母）", "correct"),
        ("弃权", "abstain"),
        ("真图误报", "real_false_positive"),
        ("编辑局部 Tampered", "local_tampered"),
        ("未编辑局部误报", "local_false_positive"),
        ("定位 IoU（mask-bbox，n=3）", "iou_bbox_mean"),
        ("定位 IoU（mask-pixel，n=3）", "iou_mask_mean"),
        ("专家调用总数", "calls_total"),
        ("场均调用", "calls_mean"),
        ("PIM 调用图数", "pim_called"),
        ("总耗时 s", "elapsed_s_total"),
        ("平均耗时 s", "elapsed_s_mean"),
        ("整图字段 == verdict", "whole_sync"),
    ]
    for label, key in metric_rows:
        lines.append(f"| {label} | {fmt(metrics['old'][key])} | "
                     f"{fmt(metrics['base'][key])} | {fmt(metrics['lora'][key])} |")
    lines += ["", "## 逐图", "",
              "| sample | category | truth | 旧 Base | 当前 Base | 当前 LoRA | PIM old/base/lora |",
              "|---|---|---|---|---|---|---|"]
    for row in rows:
        lines.append(
            f"| `{row['sample_id']}` | {row['category']} | "
            f"{row['truth']}/{row['truth_local']} | "
            f"{row['old_verdict']}/{row['old_local']} | "
            f"{row['base_verdict']}/{row['base_local']} | "
            f"{row['lora_verdict']}/{row['lora_local']} | "
            f"{row['old_pim_called']}/{row['base_pim_called']}/"
            f"{row['lora_pim_called']} |")
    lines += ["", "## 改判", "",
              f"- 旧 Base → 当前 Base 总体改判：{changes['old_to_base_overall']}",
              f"- 旧 Base → 当前 Base 局部改判：{changes['old_to_base_local']}",
              f"- 当前 Base → 当前 LoRA 总体改判：{changes['base_to_lora_overall']}",
              f"- 当前 Base → 当前 LoRA 局部改判：{changes['base_to_lora_local']}",
              f"- 当前 Base 弃权：{changes['base_abstain_ids']}；当前 LoRA 弃权：{changes['lora_abstain_ids']}",
              f"- 当前 Base 真图误报：{changes['base_real_fp_ids']}；当前 LoRA 真图误报：{changes['lora_real_fp_ids']}",
              f"- 当前 Base 局部误报：{changes['base_local_fp_ids']}；当前 LoRA 局部误报：{changes['lora_local_fp_ids']}",
              f"- 当前 Base 局部漏检：{changes['base_local_miss_ids']}；当前 LoRA 局部漏检：{changes['lora_local_miss_ids']}", ""]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    cases = ["# 代表性模型原文", ""]
    changed = sorted(set(changes["old_to_base_overall"]
                         + changes["base_to_lora_overall"]
                         + changes["old_to_base_local"]
                         + changes["base_to_lora_local"]))
    for row in rows:
        if row["sample_id"] not in changed:
            continue
        cases += [f"## `{row['sample_id']}`", "",
                  f"- truth: {row['truth']} / {row['truth_local']}",
                  f"- category: {row['category']}", ""]
        for arm, label in (("old", "旧 Base"), ("base", "当前 Base"),
                           ("lora", "当前 LoRA")):
            cases += [f"### {label}", "",
                      f"- verdict/local/certainty: {row[f'{arm}_verdict']} / "
                      f"{row[f'{arm}_local']} / {row[f'{arm}_certainty']}",
                      f"- calls: {row[f'{arm}_executed_order']}; "
                      f"pim={row[f'{arm}_pim_called']}",
                      f"- report: {row[f'{arm}_report']}",
                      f"- synthesis: {row[f'{arm}_synthesis']}",
                      f"- trace: `{row[f'{arm}_trace_path']}`", ""]
    (out / "cases.md").write_text("\n".join(cases) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
