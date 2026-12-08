#!/usr/bin/env python3
"""Compare §14.84 fast, the pre-restore fast, and the restored fast arms."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def records_from(directory: Path):
    out = {}
    for batch in (1, 2):
        path = directory / f"batch{batch}/records.json"
        if not path.exists():
            path = directory / f"batch{batch}/fast/records.json"
        out.update({r["sample_id"]: r for r in load(path)})
    return out


def metrics(rows, arm):
    n = len(rows)
    real = [r for r in rows if r["truth"] == "Real"]
    whole = [r for r in rows if r["truth_whole"] == "AI-generated"]
    generated_only = [r for r in whole if r["truth_local"] != "Tampered"]
    generated_edited = [r for r in whole if r["truth_local"] == "Tampered"]
    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    edited_real_base = [r for r in edited
                        if r["truth_whole"] != "AI-generated"]
    correct = sum(1 for r in rows if r[f"{arm}_verdict"] == r["truth"])
    return {
        "n": n, "correct": correct,
        "accuracy_with_abstain_denominator": correct / n if n else None,
        "abstain": sum(1 for r in rows
                       if r[f"{arm}_verdict"] in (None, "Uncertain")),
        "real_n": len(real),
        "real_false_positive": sum(1 for r in real
                                   if r[f"{arm}_verdict"] == "Fake"),
        "whole_generated_fake": sum(1 for r in whole
                                    if r[f"{arm}_verdict"] == "Fake"),
        "whole_generated_n": len(whole),
        "generated_only_fake": sum(1 for r in generated_only
                                   if r[f"{arm}_verdict"] == "Fake"),
        "generated_only_n": len(generated_only),
        "generated_edited_fake": sum(1 for r in generated_edited
                                     if r[f"{arm}_verdict"] == "Fake"),
        "generated_edited_n": len(generated_edited),
        "edited_real_base_fake": sum(1 for r in edited_real_base
                                     if r[f"{arm}_verdict"] == "Fake"),
        "edited_real_base_n": len(edited_real_base),
        "calls_total": sum(int(r.get(f"{arm}_calls") or 0) for r in rows),
        "calls_mean": round(statistics.mean(
            [int(r.get(f"{arm}_calls") or 0) for r in rows]), 2),
        "one_call_correct": sum(
            1 for r in rows if r.get(f"{arm}_calls") == 1
            and r[f"{arm}_verdict"] == r["truth"]),
        "elapsed_s_total": round(sum(float(r.get(f"{arm}_elapsed") or 0)
                                     for r in rows), 1),
        "elapsed_s_mean": round(statistics.mean(
            [float(r.get(f"{arm}_elapsed") or 0) for r in rows]), 2),
        "first_tool_counts": dict(Counter(
            r.get(f"{arm}_first_tool") for r in rows)),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--baseline84", type=Path, required=True)
    parser.add_argument("--pre", type=Path, required=True)
    parser.add_argument("--legacy", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = {r["sample_id"]: r for r in load(
        args.samples.resolve())["samples"]}
    tables = {
        "old84": records_from(args.baseline84.resolve()),
        "pre": records_from(args.pre.resolve()),
        "legacy": records_from(args.legacy.resolve()),
    }
    rows = []
    for sid, sample in samples.items():
        row = {
            "sample_id": sid,
            "dataset": sample["dataset"],
            "class": sample.get("class"),
            "truth": sample["label"],
            "truth_whole": sample["whole_image_generation"],
            "truth_local": sample["local_manipulation"],
        }
        for arm, table in tables.items():
            record = table[sid]
            row[f"{arm}_verdict"] = record.get("verdict")
            row[f"{arm}_calls"] = record.get("expert_calls")
            row[f"{arm}_order"] = record.get("executed_order") or []
            row[f"{arm}_first_tool"] = record.get("first_tool")
            row[f"{arm}_elapsed"] = record.get("elapsed_s")
            row[f"{arm}_report"] = record.get("report")
            row[f"{arm}_trace"] = record.get("trace_path")
        rows.append(row)

    arms = ("old84", "pre", "legacy")
    summary = {"schema": "base_compare60_fast_legacy/1",
               "metrics": {arm: metrics(rows, arm) for arm in arms}}
    summary["per_dataset"] = {
        dataset: {arm: metrics([r for r in rows
                                if r["dataset"] == dataset], arm)
                  for arm in arms}
        for dataset in DATASETS}
    eleven = [r for r in rows if r["truth"] == "Real"
              and r["old84_verdict"] == "Real"
              and r["pre_verdict"] in (None, "Uncertain")]
    summary["eleven_real_to_uncertain"] = [
        {"sample_id": r["sample_id"],
         "old84": r["old84_verdict"],
         "pre": r["pre_verdict"],
         "legacy": r["legacy_verdict"],
         "legacy_calls": r["legacy_calls"],
         "legacy_order": r["legacy_order"]}
        for r in eleven]
    summary["focus"] = {
        "recovered_real": sum(1 for r in eleven
                              if r["legacy_verdict"] == "Real"),
        "still_uncertain": sum(1 for r in eleven
                               if r["legacy_verdict"] in (None, "Uncertain")),
        "new_fake": sum(1 for r in eleven
                        if r["legacy_verdict"] == "Fake"),
        "three_cases": {
            r["sample_id"]: {"old84": r["old84_verdict"],
                             "pre": r["pre_verdict"],
                             "legacy": r["legacy_verdict"]}
            for r in rows
            if r["sample_id"] in (
                "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
                "autosplice__41587__authentic",
                "autosplice__41587__edited")
        },
    }

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "sample_id", "dataset", "truth", "old84_verdict", "pre_verdict",
            "legacy_verdict", "old84_calls", "pre_calls", "legacy_calls",
            "legacy_order", "legacy_elapsed"])
        for r in rows:
            writer.writerow([
                r["sample_id"], r["dataset"], r["truth"],
                r["old84_verdict"], r["pre_verdict"], r["legacy_verdict"],
                r["old84_calls"], r["pre_calls"], r["legacy_calls"],
                r["legacy_order"], r["legacy_elapsed"]])

    def f(value, digits=3):
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.{digits}f}"
        return str(value)

    lines = ["# Fast 模式：§14.84 → 恢复前 → 恢复后", "",
             "| 指标 | §14.84 | 恢复前 | 恢复后 |", "|---|---:|---:|---:|"]
    for key, label in (
        ("correct", "总体判对 /60"),
        ("abstain", "弃权"),
        ("real_false_positive", "真图误报 /24"),
        ("whole_generated_fake", "整图生成底图判 Fake /24"),
        ("generated_only_fake", "纯整图生成 /18"),
        ("generated_edited_fake", "生成底图+编辑 /6"),
        ("edited_real_base_fake", "真实底图编辑 /12"),
        ("calls_total", "专家调用"),
        ("calls_mean", "场均调用"),
        ("one_call_correct", "一次调用判对"),
        ("elapsed_s_total", "端到端耗时 s"),
    ):
        lines.append(f"| {label} | {f(summary['metrics']['old84'][key])} | "
                     f"{f(summary['metrics']['pre'][key])} | "
                     f"{f(summary['metrics']['legacy'][key])} |")
    lines += ["", "## 五数据集总体判对/弃权", "",
              "| 数据集 | §14.84 对/弃 | 恢复前 对/弃 | 恢复后 对/弃 | 真图误报 旧/前/后 |",
              "|---|---|---|---|---|"]
    for dataset in DATASETS:
        d = summary["per_dataset"][dataset]
        lines.append(
            f"| {dataset} | {d['old84']['correct']}/12, {d['old84']['abstain']} "
            f"| {d['pre']['correct']}/12, {d['pre']['abstain']} "
            f"| {d['legacy']['correct']}/12, {d['legacy']['abstain']} "
            f"| {d['old84']['real_false_positive']}/"
            f"{d['old84']['real_n']}/"
            f"{d['pre']['real_false_positive']}/"
            f"{d['legacy']['real_false_positive']} |")
    lines += ["", "## 11 张 Real→Uncertain 的恢复", "",
              f"- 恢复后回到 Real：{summary['focus']['recovered_real']}/11",
              f"- 仍 Uncertain：{summary['focus']['still_uncertain']}/11",
              f"- 改判 Fake：{summary['focus']['new_fake']}/11", "",
              "| sample | §14.84 | 恢复前 | 恢复后 | 恢复后调用 |",
              "|---|---|---|---|---|"]
    for item in summary["eleven_real_to_uncertain"]:
        lines.append(f"| `{item['sample_id']}` | {item['old84']} | "
                     f"{item['pre']} | {item['legacy']} | "
                     f"{item['legacy_calls']} / {item['legacy_order']} |")
    lines += ["", "## 三个重点样本", "",
              "| sample | §14.84 | 恢复前 | 恢复后 |", "|---|---|---|---|"]
    for sid, item in summary["focus"]["three_cases"].items():
        lines.append(f"| `{sid}` | {item['old84']} | {item['pre']} | "
                     f"{item['legacy']} |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
