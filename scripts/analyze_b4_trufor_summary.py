#!/usr/bin/env python3
"""Compare old B with the old-B + TruFor no-bbox summary experiment."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_deep_eval24 import (  # noqa: E402
    _case,
    _fmt,
    _load,
    _records,
    _summarise,
    _trace,
)

BASE = ROOT / "sft_data/deep_eval24_20261202"
REGRESSED_EDITED = (
    "autosplice__39457__0__q95",
    "autosplice__39549__0__q95",
    "editbench__eb_gen_002_bird__edited",
    "editbench__eb_gen_003_monkey__edited",
)


def _assistant_text(trace: dict) -> str:
    return "\n".join(turn.get("value") or ""
                     for turn in trace.get("conversations") or []
                     if turn.get("from") == "gpt")


def _number_variants(value) -> list[str]:
    if not isinstance(value, (int, float)):
        return []
    out = []
    for fmt in ("{:.2f}", "{:.3f}", "{:.4f}", "{:.6f}"):
        text = fmt.format(float(value)).rstrip("0").rstrip(".")
        if text and text not in out:
            out.append(text)
    raw = str(value)
    if raw not in out:
        out.append(raw)
    return out


def _audit(trace: dict) -> dict:
    text = _assistant_text(trace)
    no_bbox = with_summary = 0
    summary_regions = []
    summary_reliability = []
    for token in trace.get("evidence_chain") or []:
        if token.get("source") != "trufor_expert":
            continue
        if token.get("region_normalized_1000") is not None:
            continue
        no_bbox += 1
        summary = token.get("region_summary") or {}
        if summary and token.get("model_delivered") != "none":
            with_summary += 1
            region = summary.get("region_normalized_1000")
            high_region = summary.get("high_response_bbox_normalized_1000")
            if region:
                summary_regions.append(region)
            if high_region:
                summary_regions.append(high_region)
            if summary.get("high_response_confidence_mean") is not None:
                summary_reliability.append(summary["high_response_confidence_mean"])
            if summary.get("confidence_mean") is not None:
                summary_reliability.append(summary["confidence_mean"])
    location = False
    for region in summary_regions:
        values = [str(int(round(float(v)))) for v in region]
        if all(value in text for value in values):
            location = True
            break
    # Also accept an exact bracketed 4-number box from either summary region.
    if not location:
        boxes = re.findall(r"\[\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\]", text)
        for region in summary_regions:
            want = [int(round(float(v))) for v in region]
            for box in boxes:
                nums = [int(v) for v in re.findall(r"\d+", box)]
                if len(nums) == 4 and nums == want:
                    location = True
                    break
            if location:
                break
    reliability = any(any(v in text for v in _number_variants(value))
                      for value in summary_reliability)
    return {
        "no_bbox_trufor_calls": no_bbox,
        "trufor_summaries_delivered": with_summary,
        "cited_region": location,
        "cited_reliability": reliability,
        "summary_regions": summary_regions,
        "summary_reliabilities": summary_reliability,
    }


def _arm_summary(rows: list[dict]) -> dict:
    summary = _summarise(rows)
    summary.update({
        "no_bbox_trufor_calls": sum(r["no_bbox_trufor_calls"] for r in rows),
        "trufor_summaries_delivered": sum(
            r["trufor_summaries_delivered"] for r in rows),
        "cited_region": sum(r["cited_region"] for r in rows),
        "cited_reliability": sum(r["cited_reliability"] for r in rows),
        "order_counts": {
            key: sum(1 for r in rows if "→".join(r["order"]) == key)
            for key in sorted({"→".join(r["order"]) for r in rows})
        },
    })
    return summary


def _short(sid: str) -> str:
    if sid.startswith("autosplice__"):
        rest = sid[len("autosplice__"):].split("__")
        return f"AS {rest[0]}" + (" auth" if rest[1] == "authentic" else "_0")
    if sid.startswith("editbench__"):
        rest = sid[len("editbench__"):].split("__")
        return "EB " + rest[0].replace("eb_gen_", "") + (
            " orig" if rest[1] == "original" else " edit")
    return sid


def _write_report(path, cases, sums, samples, focus):
    lines = [
        "# 旧 B + 仅 TruFor 无框热区摘要：10 图对照",
        "",
        "## 配置",
        "",
        "- 起点：commit `489803c9` 的旧 B 运行时；只改 TruFor 模型可见证据包。",
        "- 5 对：AS 39406/39457/39549，EB002_bird/003_monkey；旧 B 10 图复用。",
        "- 同 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、"
        "aligned_pim；旧 B 提示词/控制器结案/PIM 投递/工具策略不变。",
        "",
        "## 汇总",
        "",
        "| 指标 | 旧 B | 旧 B + TruFor 摘要 |",
        "|---|---:|---:|",
    ]
    for key, label in [
        ("whole_correct", "整图正确"), ("local_correct", "局部正确"),
        ("overall_correct", "总体正确"), ("local_abstain", "局部弃权"),
        ("edited_local_correct", "编辑局部正确"),
        ("unedited_local_false_positive", "未编辑局部误报"),
        ("edited_unlocalized", "编辑未定位"),
        ("edited_iou_mean_all", "编辑 IoU（全部）"),
        ("edited_iou_mean_localized", "编辑 IoU（有框）"),
        ("mean_calls", "平均调用"), ("mean_elapsed_s", "平均耗时(s)"),
        ("pim_calls", "PIM 调用"),
        ("no_bbox_trufor_calls", "无框 TruFor 调用"),
        ("trufor_summaries_delivered", "收到 TruFor 摘要"),
        ("cited_region", "引用热区位置"),
        ("cited_reliability", "引用热区可靠性"),
    ]:
        lines.append(f"| {label} | {_fmt(sums['old'].get(key))} | "
                     f"{_fmt(sums['new'].get(key))} |")
    lines += [
        "",
        "## 旧 B 判对的 4 张编辑图",
        "",
        "| 样本 | 旧 B 局部 | 新局部 | 保住 | 旧/新调用 |",
        "|---|---|---|---|---|",
    ]
    for row in focus["kept"]:
        lines.append(
            f"| {_short(row['sample_id'])} | {row['old_local']} | "
            f"{row['new_local']} | {'是' if row['kept'] else '否'} | "
            f"{row['old_order']} / {row['new_order']} |")
    lines += [
        "",
        f"- `39406_0`：旧 B {focus['39406']['old_local']} → 新 "
        f"{focus['39406']['new_local']}；"
        f"{'从漏检改对' if focus['39406']['new_correct'] else '未改对'}。",
        f"- 未编辑局部误报：旧 {focus['unedited_fp']['old']}/5，"
        f"新 {focus['unedited_fp']['new']}/5。",
        f"- 编辑未定位：旧 {sums['old']['edited_unlocalized']}/5，"
        f"新 {sums['new']['edited_unlocalized']}/5；"
        f"IoU 全部/有框：旧 {_fmt(sums['old']['edited_iou_mean_all'])}/"
        f"{_fmt(sums['old']['edited_iou_mean_localized'])}，新 "
        f"{_fmt(sums['new']['edited_iou_mean_all'])}/"
        f"{_fmt(sums['new']['edited_iou_mean_localized'])}。",
        "",
        "## 摘要投递与引用",
        "",
        "| 样本 | 无框 TruFor/摘要 | 引用区域 | 引用可靠性 |",
        "|---|---:|---|---|",
    ]
    for sid in samples:
        row = next(r for r in cases["new"] if r["sample_id"] == sid)
        lines.append(
            f"| {_short(sid)} | {row['trufor_summaries_delivered']}/"
            f"{row['no_bbox_trufor_calls']} | "
            f"{'是' if row['cited_region'] else '否'} | "
            f"{'是' if row['cited_reliability'] else '否'} |")
    lines += [
        "",
        "## 逐图",
        "",
        "| 样本 | 真值（整/局） | 旧 B（总/整/局） | 新（总/整/局） | "
        "旧/新调用 | 旧/新耗时(s) | 摘要 | 引用区/可靠性 |",
        "|---|---|---|---|---|---:|---|---|",
    ]
    for sid in samples:
        old = next(r for r in cases["old"] if r["sample_id"] == sid)
        new = next(r for r in cases["new"] if r["sample_id"] == sid)
        lines.append(
            f"| {_short(sid)} | {new['truth_whole']}/{new['truth_local']} | "
            f"{old['overall']}/{old['whole']}/{old['local']} | "
            f"{new['overall']}/{new['whole']}/{new['local']} | "
            f"{'→'.join(old['order'])} / {'→'.join(new['order'])} | "
            f"{old['elapsed_s']}/{new['elapsed_s']} | "
            f"{new['trufor_summaries_delivered']}/{new['no_bbox_trufor_calls']} | "
            f"{'是' if new['cited_region'] else '否'}/"
            f"{'是' if new['cited_reliability'] else '否'} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=BASE / "B_trufor_summary_samples.json")
    parser.add_argument("--out", type=Path,
                        default=BASE / "comparison_B_trufor_summary")
    args = parser.parse_args()
    payload = _load(args.samples)
    samples = {row["sample_id"]: row for row in payload["samples"]}
    records = {
        "old": _records(BASE / "B/records.json"),
        "new": _records(BASE / "B_trufor_summary/records.json"),
    }
    cases = {}
    for arm, recs in records.items():
        rows = []
        for sid, sample in samples.items():
            if sid not in recs:
                continue
            row = _case(sample, recs[sid])
            trace = _trace(recs[sid])
            row.update(_audit(trace))
            rows.append(row)
        cases[arm] = rows
    sums = {arm: _arm_summary(rows) for arm, rows in cases.items()}
    old = {r["sample_id"]: r for r in cases["old"]}
    new = {r["sample_id"]: r for r in cases["new"]}
    kept = []
    for sid in REGRESSED_EDITED:
        kept.append({
            "sample_id": sid,
            "old_local": old[sid]["local"],
            "new_local": new[sid]["local"],
            "kept": bool(old[sid]["local_correct"] and new[sid]["local_correct"]),
            "old_order": "→".join(old[sid]["order"]),
            "new_order": "→".join(new[sid]["order"]),
        })
    focus_sid = next(sid for sid in samples if sid.startswith("autosplice__39406__0"))
    unedited = [sid for sid, s in samples.items() if not s.get("edited")]
    focus = {
        "kept": kept,
        "39406": {
            "old_local": old[focus_sid]["local"],
            "new_local": new[focus_sid]["local"],
            "new_correct": new[focus_sid]["local_correct"],
        },
        "unedited_fp": {
            "old": sum(old[sid]["local"] == "Tampered" for sid in unedited),
            "new": sum(new[sid]["local"] == "Tampered" for sid in unedited),
        },
    }
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fields = ["sample_id", "dataset", "pair_id", "edited", "truth_whole",
              "truth_local", "truth_overall"]
    for arm in ("old", "new"):
        fields += [
            f"{arm}_whole", f"{arm}_local", f"{arm}_overall",
            f"{arm}_local_correct", f"{arm}_overall_correct",
            f"{arm}_order", f"{arm}_calls", f"{arm}_elapsed_s",
            f"{arm}_pim", f"{arm}_region", f"{arm}_iou",
            f"{arm}_trufor_summary", f"{arm}_cited_region",
            f"{arm}_cited_reliability",
        ]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sid, sample in samples.items():
            row = {
                "sample_id": sid, "dataset": sample["dataset"],
                "pair_id": sample.get("pair_id"), "edited": sample.get("edited"),
                "truth_whole": sample["whole_image_generation"],
                "truth_local": sample["local_manipulation"],
                "truth_overall": sample["label"],
            }
            for arm in ("old", "new"):
                case = next(r for r in cases[arm] if r["sample_id"] == sid)
                row.update({
                    f"{arm}_whole": case["whole"],
                    f"{arm}_local": case["local"],
                    f"{arm}_overall": case["overall"],
                    f"{arm}_local_correct": case["local_correct"],
                    f"{arm}_overall_correct": case["overall_correct"],
                    f"{arm}_order": "→".join(case["order"]),
                    f"{arm}_calls": case["calls"],
                    f"{arm}_elapsed_s": case["elapsed_s"],
                    f"{arm}_pim": case["pim_called"],
                    f"{arm}_region": case["has_region"],
                    f"{arm}_iou": case["localization_iou"],
                    f"{arm}_trufor_summary": case["trufor_summaries_delivered"],
                    f"{arm}_cited_region": case["cited_region"],
                    f"{arm}_cited_reliability": case["cited_reliability"],
                })
            writer.writerow(row)
    (out / "summary.json").write_text(json.dumps({
        "schema": "b4_trufor_summary/1",
        "samples": payload,
        "old": sums["old"],
        "new": sums["new"],
        "focus": focus,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_report(out / "report.md", cases, sums, samples, focus)
    print(json.dumps({"old": sums["old"], "new": sums["new"],
                      "focus": focus}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
