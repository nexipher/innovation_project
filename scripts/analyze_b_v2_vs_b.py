#!/usr/bin/env python3
"""Compare the reran evidence-review B arm with the preserved old B arm."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_deep_eval24 import (  # noqa: E402
    BASE,
    _case,
    _fmt,
    _load,
    _records,
    _summarise,
    _trace,
)


def _delivery(trace: dict) -> dict:
    """No-bbox local calls, their summaries, and the cross-expert view."""
    no_bbox = 0
    no_bbox_with_summary = 0
    pim_no_bbox = 0
    pim_no_bbox_with_cross = 0
    for token in trace.get("evidence_chain") or []:
        tool = token.get("call_id") or {
            "trufor_expert": "trufor", "pim_expert": "pim"}.get(
                token.get("source"))
        if tool not in ("trufor", "pim"):
            continue
        if token.get("region_normalized_1000") is not None:
            continue
        no_bbox += 1
        summary = token.get("region_summary") or {}
        if summary and token.get("model_delivered") != "none":
            no_bbox_with_summary += 1
        if tool == "pim":
            pim_no_bbox += 1
            if token.get("cross_expert_trufor"):
                pim_no_bbox_with_cross += 1
    meta = trace.get("metadata") or {}
    checks = meta.get("local_explanation_checks") or []
    return {
        "no_bbox_local_calls": no_bbox,
        "no_bbox_local_calls_with_summary": no_bbox_with_summary,
        "pim_no_bbox_calls": pim_no_bbox,
        "pim_no_bbox_with_cross": pim_no_bbox_with_cross,
        "explanation_checks": len(checks),
        "explanation_corrections": sum(
            1 for check in checks if check.get("correction_sent")),
        "explanation_failed": sum(
            1 for check in checks if check.get("status") == "failed"),
    }


def _attach(rows: list[dict], records: dict[str, dict]) -> list[dict]:
    for row in rows:
        trace = _trace(records[row["sample_id"]])
        row.update(_delivery(trace))
    return rows


def _arm_summary(rows: list[dict]) -> dict:
    summary = _summarise(rows)
    summary.update({
        "no_bbox_local_calls": sum(r["no_bbox_local_calls"] for r in rows),
        "no_bbox_local_calls_with_summary": sum(
            r["no_bbox_local_calls_with_summary"] for r in rows),
        "pim_no_bbox_calls": sum(r["pim_no_bbox_calls"] for r in rows),
        "pim_no_bbox_with_cross": sum(r["pim_no_bbox_with_cross"] for r in rows),
        "explanation_checks": sum(r["explanation_checks"] for r in rows),
        "explanation_corrections": sum(
            r["explanation_corrections"] for r in rows),
        "sessions_with_explanation_correction": sum(
            1 for r in rows if r["explanation_corrections"]),
        "explanation_failed": sum(r["explanation_failed"] for r in rows),
        "order_counts": _order_counts(rows),
        "by_dataset": {
            dataset: _summarise(
                [r for r in rows if r["dataset"] == dataset])
            for dataset in ("AutoSplice", "Columbia", "EditBench")},
    })
    return summary


def _order_counts(rows: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for row in rows:
        key = "→".join(row["order"]) or "（无调用）"
        counts[key] = counts.get(key, 0) + 1
    return counts


def _row(case: dict, arm: str) -> dict:
    prefix = arm
    return {
        f"{prefix}_whole": case["whole"],
        f"{prefix}_local": case["local"],
        f"{prefix}_overall": case["overall"],
        f"{prefix}_local_correct": case["local_correct"],
        f"{prefix}_order": "→".join(case["order"]),
        f"{prefix}_calls": case["calls"],
        f"{prefix}_elapsed_s": case["elapsed_s"],
        f"{prefix}_pim": case["pim_called"],
        f"{prefix}_closing": case["closing_consistency"],
        f"{prefix}_region": case["has_region"],
        f"{prefix}_iou": case["localization_iou"],
        f"{prefix}_corrections": case.get("explanation_corrections"),
        f"{prefix}_no_bbox_summary": (
            f"{case.get('no_bbox_local_calls_with_summary', 0)}/"
            f"{case.get('no_bbox_local_calls', 0)}"),
    }


def _transitions(old_rows: list[dict], new_rows: list[dict]) -> dict:
    old = {row["sample_id"]: row for row in old_rows}
    new = {row["sample_id"]: row for row in new_rows}
    out = {}
    for dimension in ("whole_correct", "local_correct", "overall_correct"):
        gain = [sid for sid in old
                if not old[sid][dimension] and new[sid][dimension]]
        loss = [sid for sid in old
                if old[sid][dimension] and not new[sid][dimension]]
        out[dimension] = {"gain": gain, "loss": loss}
    return out


def _missing_edited(old_rows: list[dict], new_rows: list[dict]) -> list[dict]:
    old = {row["sample_id"]: row for row in old_rows}
    new = {row["sample_id"]: row for row in new_rows}
    out = []
    for sid, row in old.items():
        if not row["edited"] or row["local_correct"]:
            continue
        fresh = new[sid]
        out.append({
            "sample_id": sid,
            "dataset": row["dataset"],
            "truth_local": row["truth_local"],
            "old_local": row["local"],
            "new_local": fresh["local"],
            "recovered": fresh["local_correct"],
            "old_order": "→".join(row["order"]),
            "new_order": "→".join(fresh["order"]),
            "old_calls": row["calls"],
            "new_calls": fresh["calls"],
        })
    return out


def _write_report(path: Path, old_sum, new_sum, missed, transitions, cases,
                  samples):
    lines = [
        "# 新版 B（证据摘要 + 深判解释）与旧 B 逐图对照",
        "",
        "## 配置",
        "",
        "- 同一 24 张锁定样本、同一 Base Qwen、同一三专家工具池、同一 cache。",
        "- 旧 B：`aligned_pim` 证据、LAST CHECK=true；无本地无框摘要、无强制解释。",
        "- 新 B：`aligned_pim`、LAST CHECK=true；补 TruFor/PIM 证据摘要、"
        "PIM 同区域 TruFor 对照、深判先解释再动作。",
        "",
        "## 汇总",
        "",
        "| 指标 | 旧 B | 新 B |",
        "|---|---:|---:|",
    ]
    keys = [
        ("whole_correct", "整图正确"), ("local_correct", "局部正确"),
        ("overall_correct", "总体正确"), ("local_abstain", "局部弃权"),
        ("edited_local_correct", "编辑图局部正确"),
        ("unedited_local_false_positive", "未编辑图局部误报"),
        ("edited_unlocalized", "编辑图无定位框"),
        ("edited_iou_mean_all", "编辑图 IoU 均值（全编辑）"),
        ("edited_iou_mean_localized", "编辑图 IoU 均值（有框）"),
        ("mean_calls", "平均调用"), ("mean_elapsed_s", "平均耗时(s)"),
        ("pim_calls", "PIM 调用"), ("closing_consistency", "结案一致性检查"),
        ("no_bbox_local_calls", "无框局部调用"),
        ("no_bbox_local_calls_with_summary", "无框调用收到摘要"),
        ("explanation_corrections", "解释补写次数"),
        ("sessions_with_explanation_correction", "触发补写的会话"),
        ("explanation_failed", "补写后仍不齐"),
    ]
    for key, label in keys:
        lines.append(f"| {label} | {_fmt(old_sum.get(key))} | "
                     f"{_fmt(new_sum.get(key))} |")
    lines += [
        "",
        f"旧 B 中局部判错的编辑图共 {len(missed)} 张；新 B 挽回 "
        f"{sum(row['recovered'] for row in missed)} 张。",
        "",
        "正确性翻转：",
        "",
    ]
    labels = {"whole_correct": "整图", "local_correct": "局部",
              "overall_correct": "总体"}
    for dimension, names in transitions.items():
        lines.append(
            f"- {labels[dimension]}：由错转对 {len(names['gain'])} 张"
            + (f"（{', '.join(names['gain'])}）" if names["gain"] else "")
            + f"；由对转错 {len(names['loss'])} 张"
            + (f"（{', '.join(names['loss'])}）" if names["loss"] else "")
            + "。")
    lines += [
        "",
        "## 按数据集（局部/总体/整图正确）",
        "",
        "| 数据集 | 旧 B | 新 B |",
        "|---|---|---|",
    ]
    for dataset in ("AutoSplice", "Columbia", "EditBench"):
        old = old_sum["by_dataset"][dataset]
        new = new_sum["by_dataset"][dataset]
        lines.append(
            f"| {dataset} | {old['local_correct']}/"
            f"{old['overall_correct']}/{old['whole_correct']} | "
            f"{new['local_correct']}/{new['overall_correct']}/"
            f"{new['whole_correct']} |")
    lines += [
        "",
        "## 实际调用顺序",
        "",
        "| 顺序 | 旧 B | 新 B |",
        "|---|---:|---:|",
    ]
    for key in sorted(set(old_sum["order_counts"]) |
                      set(new_sum["order_counts"])):
        lines.append(f"| {key} | {old_sum['order_counts'].get(key, 0)} | "
                     f"{new_sum['order_counts'].get(key, 0)} |")
    lines += [
        "",
        "## 原漏检编辑图逐图",
        "",
        "| 样本 | 数据集 | 真值 | 旧 B 局部 | 新 B 局部 | 挽回 | 旧调用 | 新调用 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in missed:
        lines.append(
            f"| {row['sample_id']} | {row['dataset']} | {row['truth_local']} | "
            f"{row['old_local']} | {row['new_local']} | "
            f"{'是' if row['recovered'] else '否'} | {row['old_order']} | "
            f"{row['new_order']} |")
    lines += [
        "",
        "## 逐图状态",
        "",
        "| 样本 | 编辑 | 旧 B（总/整/局） | 新 B（总/整/局） | 旧调用 | 新调用 | "
        "解释补写 | 无框摘要 |",
        "|---|---|---|---|---|---|---:|---|",
    ]
    for sid, sample in samples.items():
        old = next(row for row in cases["old"] if row["sample_id"] == sid)
        new = next(row for row in cases["new"] if row["sample_id"] == sid)
        lines.append(
            f"| {sid} | {'是' if sample.get('edited') else '否'} | "
            f"{old['overall']}/{old['whole']}/{old['local']} | "
            f"{new['overall']}/{new['whole']}/{new['local']} | "
            f"{'→'.join(old['order'])} | {'→'.join(new['order'])} | "
            f"{new.get('explanation_corrections')} | "
            f"{new.get('no_bbox_local_calls_with_summary', 0)}/"
            f"{new.get('no_bbox_local_calls', 0)} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=BASE / "samples.json")
    parser.add_argument("--old", type=Path, default=BASE / "B/records.json")
    parser.add_argument("--new", type=Path, default=BASE / "B_v2/records.json")
    parser.add_argument("--out", type=Path, default=BASE / "comparison_B_v2_vs_B")
    args = parser.parse_args()

    samples = {row["sample_id"]: row for row in _load(args.samples)["samples"]}
    old_records = _records(args.old)
    new_records = _records(args.new)
    cases = {
        "old": _attach([_case(samples[sid], old_records[sid])
                        for sid in samples if sid in old_records], old_records),
        "new": _attach([_case(samples[sid], new_records[sid])
                        for sid in samples if sid in new_records], new_records),
    }
    old_sum = _arm_summary(cases["old"])
    new_sum = _arm_summary(cases["new"])
    missed = _missing_edited(cases["old"], cases["new"])
    transitions = _transitions(cases["old"], cases["new"])

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fields = [
        "sample_id", "dataset", "pair_id", "edited", "truth_whole",
        "truth_local", "truth_overall",
    ]
    for arm in ("B", "B2"):
        fields += [
            f"{arm}_whole", f"{arm}_local", f"{arm}_overall",
            f"{arm}_local_correct", f"{arm}_order", f"{arm}_calls",
            f"{arm}_elapsed_s", f"{arm}_pim", f"{arm}_closing",
            f"{arm}_region", f"{arm}_iou", f"{arm}_corrections",
            f"{arm}_no_bbox_summary",
        ]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sid, sample in samples.items():
            old = next(row for row in cases["old"] if row["sample_id"] == sid)
            new = next(row for row in cases["new"] if row["sample_id"] == sid)
            row = {
                "sample_id": sid, "dataset": sample["dataset"],
                "pair_id": sample.get("pair_id"), "edited": sample.get("edited"),
                "truth_whole": sample["whole_image_generation"],
                "truth_local": sample["local_manipulation"],
                "truth_overall": sample["label"],
            }
            row.update(_row(old, "B"))
            row.update(_row(new, "B2"))
            writer.writerow(row)
    (out / "summary.json").write_text(json.dumps({
        "schema": "b_v2_vs_b/1",
        "old_arm": "B",
        "new_arm": "B_v2",
        "old": old_sum,
        "new": new_sum,
        "missed_edited": missed,
        "recovered": sum(row["recovered"] for row in missed),
        "transitions": transitions,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_report(out / "report.md", old_sum, new_sum, missed, transitions,
                  cases, samples)
    print(json.dumps({"old": old_sum, "new": new_sum,
                      "missed": len(missed),
                      "recovered": sum(r["recovered"] for r in missed)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
