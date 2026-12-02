#!/usr/bin/env python3
"""Compare the B_v3 10-image natural-explanation run with B/B_v2."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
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
WATERMARK = re.compile(r"水印|watermark|imagen", re.I)
NATURAL_EDGE = re.compile(
    r"自然边缘|自然边界|natural\s+edge|natural\s+boundary|压缩边界|"
    r"compression\s+boundary|背景边缘|background\s+edge", re.I)
SCOPE = re.compile(
    r"只|仅|该区域|该热区|这个区域|对应|限定|不适用于|不能解释|"
    r"other|only|scoped|does\s+not|different\s+(?:content\s+)?hotspot", re.I)
HEADING = re.compile(r"Local\s+Evidence\s+Review", re.I)


def _assistant_text(trace: dict) -> str:
    return "\n".join(turn.get("value") or ""
                     for turn in trace.get("conversations") or []
                     if turn.get("from") == "gpt")


def _scope_audit(trace: dict) -> dict:
    text = _assistant_text(trace)
    sentences = [s.strip() for s in re.split(r"[。；;\n]", text) if s.strip()]
    watermark = [s for s in sentences if WATERMARK.search(s)]
    edge = [s for s in sentences if NATURAL_EDGE.search(s)]
    return {
        "fixed_heading": bool(HEADING.search(text)),
        "watermark_sentences": len(watermark),
        "watermark_scoped_sentences": sum(
            1 for s in watermark if SCOPE.search(s)),
        "natural_edge_sentences": len(edge),
        "natural_edge_scoped_sentences": sum(
            1 for s in edge if SCOPE.search(s)),
        "watermark_examples": watermark[:3],
        "natural_edge_examples": edge[:3],
    }


def _delivery(trace: dict) -> dict:
    no_bbox = with_summary = pim_no_bbox = pim_cross = 0
    for token in trace.get("evidence_chain") or []:
        tool = token.get("call_id") or {
            "trufor_expert": "trufor", "pim_expert": "pim"}.get(
                token.get("source"))
        if tool not in ("trufor", "pim"):
            continue
        if token.get("region_normalized_1000") is None:
            no_bbox += 1
            if token.get("region_summary") and token.get("model_delivered") != "none":
                with_summary += 1
            if tool == "pim":
                pim_no_bbox += 1
                if token.get("cross_expert_trufor"):
                    pim_cross += 1
    meta = trace.get("metadata") or {}
    checks = meta.get("local_explanation_checks") or []
    return {
        "no_bbox_local_calls": no_bbox,
        "no_bbox_local_calls_with_summary": with_summary,
        "pim_no_bbox_calls": pim_no_bbox,
        "pim_no_bbox_with_cross": pim_cross,
        "explanation_checks": len(checks),
        "explanations_observed": sum(
            c.get("status") == "observed" for c in checks),
        "explanations_not_detected": sum(
            c.get("status") == "not_detected" for c in checks),
        "explanation_corrections": sum(
            bool(c.get("correction_sent")) for c in checks),
    }


def _arm_summary(rows: list[dict]) -> dict:
    summary = _summarise(rows)
    summary.update({
        "no_bbox_local_calls": sum(r["no_bbox_local_calls"] for r in rows),
        "no_bbox_local_calls_with_summary": sum(
            r["no_bbox_local_calls_with_summary"] for r in rows),
        "pim_no_bbox_calls": sum(r["pim_no_bbox_calls"] for r in rows),
        "pim_no_bbox_with_cross": sum(r["pim_no_bbox_with_cross"] for r in rows),
        "explanation_checks": sum(r["explanation_checks"] for r in rows),
        "explanations_observed": sum(r["explanations_observed"] for r in rows),
        "explanations_not_detected": sum(
            r["explanations_not_detected"] for r in rows),
        "explanation_corrections": sum(
            r["explanation_corrections"] for r in rows),
        "fixed_heading_outputs": sum(r["fixed_heading"] for r in rows),
        "watermark_sentences": sum(r["watermark_sentences"] for r in rows),
        "watermark_scoped_sentences": sum(
            r["watermark_scoped_sentences"] for r in rows),
        "natural_edge_sentences": sum(r["natural_edge_sentences"] for r in rows),
        "natural_edge_scoped_sentences": sum(
            r["natural_edge_scoped_sentences"] for r in rows),
        "order_counts": {
            key: sum(1 for r in rows if "→".join(r["order"]) == key)
            for key in sorted({"→".join(r["order"]) for r in rows})
        },
    })
    return summary


def _short(sample_id: str) -> str:
    if sample_id.startswith("autosplice__"):
        rest = sample_id[len("autosplice__"):].split("__")
        return f"AS {rest[0]}" + (" auth" if rest[1] == "authentic" else "_0")
    if sample_id.startswith("editbench__"):
        rest = sample_id[len("editbench__"):].split("__")
        return "EB " + rest[0].replace("eb_gen_", "") + (
            " orig" if rest[1] == "original" else " edit")
    return sample_id


def _write_report(path: Path, cases, sums, samples, focus):
    lines = [
        "# B_v3 自然解释 10 图对照",
        "",
        "## 配置",
        "",
        "- 5 对：AutoSplice 39406/39457/39549，EditBench 002_bird/003_monkey；"
        "每对 edited + unedited。",
        "- 同一 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、"
        "aligned_pim；旧 B/B_v2 直接复用。",
        "- B_v3：解释要求改为 1–2 句自然语言，无固定标题/字段；控制器只做"
        "自然覆盖审计，不因结构缺失补写。提示中加入“自然解释只作用于对应热区”"
        "的限定。",
        "",
        "## 汇总（10 图）",
        "",
        "| 指标 | 旧 B | B_v2 | B_v3 |",
        "|---|---:|---:|---:|",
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
        ("no_bbox_local_calls_with_summary", "无框摘要"),
        ("explanation_corrections", "解释补写"),
        ("explanations_observed", "自然解释审计通过"),
    ]:
        lines.append(f"| {label} | {_fmt(sums['B'].get(key))} | "
                     f"{_fmt(sums['B_v2'].get(key))} | "
                     f"{_fmt(sums['B_v3'].get(key))} |")
    lines += [
        "",
        "## 四个退步编辑图",
        "",
        "| 样本 | 旧 B 局部 | B_v2 局部 | B_v3 局部 | B_v3 挽回 | 旧/B_v2/B_v3 调用 |",
        "|---|---|---|---|---|---|",
    ]
    for row in focus["regressed"]:
        lines.append(
            f"| {_short(row['sample_id'])} | {row['B_local']} | "
            f"{row['B_v2_local']} | {row['B_v3_local']} | "
            f"{'是' if row['recovered'] else '否'} | "
            f"{row['B_order']} / {row['B_v2_order']} / {row['B_v3_order']} |")
    lines += [
        "",
        f"- `39406_0`：B_v2 {focus['39406']['B_v2_local']}，B_v3 "
        f"{focus['39406']['B_v3_local']}；"
        f"{'仍判对' if focus['39406']['B_v3_correct'] else '未保持'}。",
        f"- 未编辑图局部误报：B {focus['unedited_fp']['B']}/5，"
        f"B_v2 {focus['unedited_fp']['B_v2']}/5，"
        f"B_v3 {focus['unedited_fp']['B_v3']}/5。",
        f"- 编辑图未定位：B {sums['B']['edited_unlocalized']}/5，"
        f"B_v2 {sums['B_v2']['edited_unlocalized']}/5，"
        f"B_v3 {sums['B_v3']['edited_unlocalized']}/5。",
        f"- 平均调用：B {_fmt(sums['B']['mean_calls'])}，"
        f"B_v2 {_fmt(sums['B_v2']['mean_calls'])}，"
        f"B_v3 {_fmt(sums['B_v3']['mean_calls'])}。",
        "",
        "## 自然解释区域限定审计",
        "",
        "| 样本 | 水印句/限定 | 自然边缘句/限定 | 固定标题 | 最终局部 |",
        "|---|---:|---:|---|---|",
    ]
    for sid in samples:
        row = next(r for r in cases["B_v3"] if r["sample_id"] == sid)
        lines.append(
            f"| {_short(sid)} | {row['watermark_scoped_sentences']}/"
            f"{row['watermark_sentences']} | "
            f"{row['natural_edge_scoped_sentences']}/"
            f"{row['natural_edge_sentences']} | "
            f"{'是' if row['fixed_heading'] else '否'} | {row['local']} |")
    lines += [
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 | 旧 B（总/整/局） | B_v2（总/整/局） | B_v3（总/整/局） | "
        "B/B_v2/B_v3 调用 | B_v3 补写 | B_v3 无框摘要 |",
        "|---|---|---|---|---|---|---:|---|",
    ]
    for sid in samples:
        old = next(r for r in cases["B"] if r["sample_id"] == sid)
        v2 = next(r for r in cases["B_v2"] if r["sample_id"] == sid)
        v3 = next(r for r in cases["B_v3"] if r["sample_id"] == sid)
        lines.append(
            f"| {_short(sid)} | {v3['truth_whole']}/{v3['truth_local']} | "
            f"{old['overall']}/{old['whole']}/{old['local']} | "
            f"{v2['overall']}/{v2['whole']}/{v2['local']} | "
            f"{v3['overall']}/{v3['whole']}/{v3['local']} | "
            f"{'→'.join(old['order'])} / {'→'.join(v2['order'])} / "
            f"{'→'.join(v3['order'])} | {v3['explanation_corrections']} | "
            f"{v3['no_bbox_local_calls_with_summary']}/"
            f"{v3['no_bbox_local_calls']} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=BASE / "B_v3_samples.json")
    parser.add_argument("--out", type=Path, default=BASE / "comparison_B_v3_vs_B")
    args = parser.parse_args()

    payload = _load(args.samples)
    samples = {row["sample_id"]: row for row in payload["samples"]}
    records = {
        "B": _records(BASE / "B/records.json"),
        "B_v2": _records(BASE / "B_v2/records.json"),
        "B_v3": _records(BASE / "B_v3/records.json"),
    }
    cases = {}
    for arm, recs in records.items():
        rows = []
        for sid, sample in samples.items():
            if sid not in recs:
                continue
            row = _case(sample, recs[sid])
            trace = _trace(recs[sid])
            row.update(_delivery(trace))
            row.update(_scope_audit(trace))
            rows.append(row)
        cases[arm] = rows
    sums = {arm: _arm_summary(rows) for arm, rows in cases.items()}

    v3 = {r["sample_id"]: r for r in cases["B_v3"]}
    v2 = {r["sample_id"]: r for r in cases["B_v2"]}
    b = {r["sample_id"]: r for r in cases["B"]}
    regressed = []
    for sid in REGRESSED_EDITED:
        regressed.append({
            "sample_id": sid,
            "B_local": b[sid]["local"],
            "B_v2_local": v2[sid]["local"],
            "B_v3_local": v3[sid]["local"],
            "recovered": (
                b[sid]["local_correct"] and not v2[sid]["local_correct"]
                and v3[sid]["local_correct"]),
            "B_order": "→".join(b[sid]["order"]),
            "B_v2_order": "→".join(v2[sid]["order"]),
            "B_v3_order": "→".join(v3[sid]["order"]),
        })
    focus_39406 = next(sid for sid in samples if sid.startswith("autosplice__39406__0"))
    unedited = [sid for sid, s in samples.items() if not s.get("edited")]
    focus = {
        "regressed": regressed,
        "39406": {
            "B_v2_local": v2[focus_39406]["local"],
            "B_v3_local": v3[focus_39406]["local"],
            "B_v3_correct": v3[focus_39406]["local_correct"],
        },
        "unedited_fp": {
            arm: sum(cases[arm][i]["local"] == "Tampered"
                     for i in range(len(cases[arm]))
                     if cases[arm][i]["sample_id"] in unedited)
            for arm in cases
        },
    }

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fields = [
        "sample_id", "dataset", "pair_id", "edited", "truth_whole",
        "truth_local", "truth_overall",
    ]
    for arm in ("B", "B_v2", "B_v3"):
        fields += [
            f"{arm}_whole", f"{arm}_local", f"{arm}_overall",
            f"{arm}_local_correct", f"{arm}_overall_correct",
            f"{arm}_order", f"{arm}_calls", f"{arm}_elapsed_s",
            f"{arm}_pim", f"{arm}_region", f"{arm}_iou",
            f"{arm}_explanation_corrections",
            f"{arm}_explanation_observed",
            f"{arm}_no_bbox_summary",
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
            for arm in ("B", "B_v2", "B_v3"):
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
                    f"{arm}_explanation_corrections": case["explanation_corrections"],
                    f"{arm}_explanation_observed": case["explanations_observed"],
                    f"{arm}_no_bbox_summary": (
                        f"{case['no_bbox_local_calls_with_summary']}/"
                        f"{case['no_bbox_local_calls']}"),
                })
            writer.writerow(row)
    (out / "summary.json").write_text(json.dumps({
        "schema": "b_v3_vs_b/1",
        "samples": payload,
        "B": sums["B"],
        "B_v2": sums["B_v2"],
        "B_v3": sums["B_v3"],
        "focus": focus,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_report(out / "report.md", cases, sums, samples, focus)
    print(json.dumps({"B": sums["B"], "B_v2": sums["B_v2"],
                      "B_v3": sums["B_v3"], "focus": focus},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
