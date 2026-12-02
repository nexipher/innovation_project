#!/usr/bin/env python3
"""Compare D (fixed PROBE->TruFor) with C (fixed PROBE->TruFor->PIM)."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
BASE = ROOT / "sft_data/deep_eval24_20261202"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _records(path: Path):
    return {row["sample_id"]: row for row in _load(path)}


def _trace(record: dict):
    return _load(ROOT / record["trace_path"])


def _fmt(value):
    if value is None:
        return "—"
    return f"{value:.3f}" if isinstance(value, float) else str(value)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=BASE / "samples.json")
    parser.add_argument("--c", type=Path, default=BASE / "C/records.json")
    parser.add_argument("--d", type=Path, default=BASE / "D/records.json")
    parser.add_argument("--out", type=Path, default=BASE / "comparison_D_vs_C")
    args = parser.parse_args()

    fromscripts = __import__("scripts.analyze_deep_eval24", fromlist=[
        "_case", "_summarise", "_fmt"])
    _case = fromscripts._case
    _summarise = fromscripts._summarise
    _fmt = fromscripts._fmt
    samples = {row["sample_id"]: row for row in _load(args.samples)["samples"]}
    c_records = _records(args.c)
    d_records = _records(args.d)
    c_cases = [_case(samples[sid], c_records[sid])
               for sid in samples if sid in c_records]
    d_cases = [_case(samples[sid], d_records[sid])
               for sid in samples if sid in d_records]
    c_by = {case["sample_id"]: case for case in c_cases}
    d_by = {case["sample_id"]: case for case in d_cases}

    rows = []
    for sid, sample in samples.items():
        c = c_by.get(sid)
        d = d_by.get(sid)
        if c is None or d is None:
            continue
        c_text = "\n".join([str(c.get("report") or ""),
                            str(c.get("synthesis") or "")]).lower()
        position_changed = (
            c["has_region"] != d["has_region"]
            or (c["localization_iou"] is not None
                and d["localization_iou"] is not None
                and abs(c["localization_iou"] - d["localization_iou"]) >= 0.05))
        rows.append({
            "sample_id": sid,
            "dataset": sample["dataset"],
            "edited": sample.get("edited"),
            "truth_whole": sample["whole_image_generation"],
            "truth_local": sample["local_manipulation"],
            "truth_overall": sample["label"],
            "D": d,
            "C": c,
            "local_gain": (not d["local_correct"]) and c["local_correct"],
            "local_loss": d["local_correct"] and (not c["local_correct"]),
            "overall_gain": (not d["overall_correct"]) and c["overall_correct"],
            "overall_loss": d["overall_correct"] and (not c["overall_correct"]),
            "whole_gain": (not d["whole_correct"]) and c["whole_correct"],
            "whole_loss": d["whole_correct"] and (not c["whole_correct"]),
            "position_changed": position_changed,
            "pim_cited": "pim" in c_text,
            "pim_specific_location": (
                "pim" in c_text
                and any(term in c_text for term in
                        ("高响应", "区域", "bbox", "位置", "水印", "边缘"))),
        })

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fields = [
        "sample_id", "dataset", "edited", "truth_whole", "truth_local",
        "D_whole", "D_local", "D_overall", "D_regions", "D_iou",
        "C_whole", "C_local", "C_overall", "C_regions", "C_iou",
        "local_gain", "local_loss", "overall_gain", "overall_loss",
        "whole_gain", "whole_loss", "position_changed",
        "pim_cited", "pim_specific_location",
    ]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            d, c = row["D"], row["C"]
            writer.writerow({
                "sample_id": row["sample_id"],
                "dataset": row["dataset"],
                "edited": row["edited"],
                "truth_whole": row["truth_whole"],
                "truth_local": row["truth_local"],
                "D_whole": d["whole"], "D_local": d["local"],
                "D_overall": d["overall"],
                "D_regions": len(d.get("localization_regions") or []),
                "D_iou": d["localization_iou"],
                "C_whole": c["whole"], "C_local": c["local"],
                "C_overall": c["overall"],
                "C_regions": len(c.get("localization_regions") or []),
                "C_iou": c["localization_iou"],
                "local_gain": row["local_gain"],
                "local_loss": row["local_loss"],
                "overall_gain": row["overall_gain"],
                "overall_loss": row["overall_loss"],
                "whole_gain": row["whole_gain"],
                "whole_loss": row["whole_loss"],
                "position_changed": row["position_changed"],
                "pim_cited": row["pim_cited"],
                "pim_specific_location": row["pim_specific_location"],
            })

    summary = {
        "schema": "dual_vs_triple/1",
        "D": fromscripts._summarise(d_cases),
        "C": fromscripts._summarise(c_cases),
        "local_gain": sum(row["local_gain"] for row in rows),
        "local_loss": sum(row["local_loss"] for row in rows),
        "overall_gain": sum(row["overall_gain"] for row in rows),
        "overall_loss": sum(row["overall_loss"] for row in rows),
        "whole_gain": sum(row["whole_gain"] for row in rows),
        "whole_loss": sum(row["whole_loss"] for row in rows),
        "position_changed": sum(row["position_changed"] for row in rows),
        "pim_cited": sum(row["pim_cited"] for row in rows),
        "pim_specific_location": sum(
            row["pim_specific_location"] for row in rows),
        "rows": rows,
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    def table(arm):
        item = summary[arm]
        return (f"| {arm} | {item['whole_correct']} | {item['local_correct']} | "
                f"{item['overall_correct']} | {item['local_abstain']} | "
                f"{item['edited_local_correct']}/{item['edited_n']} | "
                f"{item['unedited_local_false_positive']}/{item['unedited_n']} | "
                f"{item['edited_unlocalized']}/{item['edited_n']} | "
                f"{_fmt(item['edited_iou_mean_all'])}/{_fmt(item['edited_iou_mean_localized'])} | "
                f"{_fmt(item['mean_calls'])} | {_fmt(item['mean_elapsed_s'])} |")

    lines = [
        "# D 固定双专家 vs C 固定三专家", "",
        "D 复用 C 的 Base、deep 提示、FIRST LOOK=false、LAST CHECK、"
        "aligned_pim 和 cache；固定 `probe→trufor`，不调用 PIM。",
        "C 为已有固定 `probe→trufor→pim` 结果。掩码仅离线评分。", "",
        "| 组 | 整图正确 | 局部正确 | 总体正确 | 局部弃权 | 编辑局部 | 未编辑误报 | 未定位 | IoU(全部/已定位) | 调用 | 耗时(s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|",
        table("D"), table("C"), "",
        f"- 加入 PIM 后局部改对：{summary['local_gain']}；局部改错：{summary['local_loss']}；"
        f"总体改对：{summary['overall_gain']}；总体改错：{summary['overall_loss']}；"
        f"整图改对/改错：{summary['whole_gain']}/{summary['whole_loss']}；"
        f"标签不变但位置变化：{summary['position_changed']}。",
        f"- C 报告引用 PIM：{summary['pim_cited']}/{len(rows)}；"
        f"引用具体响应位置：{summary['pim_specific_location']}/{len(rows)}。",
        "",
        "## 局部改对 / 改错 / 位置变化", "",
        "| 图 | D 局部/总体 | C 局部/总体 | 变化 | D IoU | C IoU | PIM 引用 |",
        "|---|---|---|---|---:|---:|---|",
    ]
    for row in rows:
        if not (row["local_gain"] or row["local_loss"]
                or row["overall_gain"] or row["overall_loss"]
                or row["position_changed"]):
            continue
        changes = []
        if row["local_gain"]:
            changes.append("改对")
        if row["local_loss"]:
            changes.append("改错")
        if row["overall_gain"]:
            changes.append("总体改对")
        if row["overall_loss"]:
            changes.append("总体改错")
        if row["position_changed"]:
            changes.append("位置变化")
        lines.append(
            f"| `{row['sample_id']}` | "
            f"{row['D']['local']}/{row['D']['overall']} | "
            f"{row['C']['local']}/{row['C']['overall']} | "
            f"{'、'.join(changes)} | {_fmt(row['D']['localization_iou'])} | "
            f"{_fmt(row['C']['localization_iou'])} | "
            f"{'Y' if row['pim_cited'] else 'N'} |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in summary.items()
                      if key not in ("rows",)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
