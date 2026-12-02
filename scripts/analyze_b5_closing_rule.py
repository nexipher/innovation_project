#!/usr/bin/env python3
"""Compare old B with the B5 deep local-closure prompt experiment."""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_deep_eval24 import (  # noqa: E402
    _bbox_iou,
    _case,
    _fmt,
    _load,
    _mask,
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
BOUNDARY_TERMS = ("边界", "边缘", "纹理", "过渡", "接缝", "轮廓", "拼接", "色差",
                  "断层", "不一致")
WATERMARK_TERMS = ("水印", "Imagen", "logo", "标识")
NATURAL_TERMS = ("自然边缘", "自然纹理", "自然结构", "自然过渡")
COMPRESSION_TERMS = ("压缩", "块效应", "JPEG", "模糊")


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


def _has_number(text: str, value) -> bool:
    return any(v in text for v in _number_variants(value))


def _has_region(text: str, region) -> bool:
    if not isinstance(region, list) or len(region) != 4:
        return False
    want = [int(round(float(v))) for v in region]
    for box in re.findall(r"\[\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\]", text):
        nums = [int(v) for v in re.findall(r"\d+", box)]
        if nums == want:
            return True
    return all(str(v) in text for v in want)


def _terms(text: str, terms) -> list[str]:
    return [term for term in terms if term in text]


def _hotspot_mask(sample: dict, region) -> tuple:
    if not isinstance(region, list) or len(region) != 4:
        return None, None
    try:
        with Image.open(ROOT / sample["path"]) as image:
            width, height = image.size
    except Exception:
        return None, None
    truth = _mask((height, width), sample.get("mask_path"))
    if truth is None:
        return None, None
    ys, xs = np.where(truth)
    if not ys.size:
        return None, None
    truth_bbox = [int(ys.min()), int(xs.min()),
                  int(ys.max()) + 1, int(xs.max()) + 1]
    y0, x0, y1, x1 = [int(round(float(v))) for v in region]
    y0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
    x0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
    y1 = max(y0 + 1, min(height, int(round(y1 / 1000 * height))))
    x1 = max(x0 + 1, min(width, int(round(x1 / 1000 * width))))
    return (_bbox_iou([y0, x0, y1, x1], truth_bbox),
            float(truth[y0:y1, x0:x1].mean()))


def _audit(trace: dict, sample: dict) -> dict:
    text = _assistant_text(trace)
    token = next((t for t in trace.get("evidence_chain") or []
                  if t.get("source") == "trufor_expert"), {})
    layout = token.get("model_image_layout") or {}
    crop = layout.get("original_crop") or {}
    region = crop.get("region_normalized_1000")
    if region is None:
        region = token.get("region_normalized_1000")
    stats = token.get("map_stats") or {}
    conf = stats.get("confidence_mean")
    peak = stats.get("anomaly_peak_normalized_1000")
    sentences = re.split(r"(?<=[。；\n])", text)
    region_markers = ("高响应", "该区域", "这个区域", "热点", "区域", "[")
    reliability_scoped = any(
        any(term in sent for term in ("可靠性", "可靠", "不可靠"))
        and any(marker in sent for marker in region_markers)
        for sent in sentences)
    boundary_scoped = any(
        any(term in sent for term in BOUNDARY_TERMS)
        and any(marker in sent for marker in region_markers)
        for sent in sentences)
    hotspot_iou, hotspot_coverage = _hotspot_mask(sample, region)
    return {
        "model_region": region,
        "model_region_source": crop.get("region_source"),
        "map_confidence_mean": conf,
        "map_peak_normalized": peak,
        "cited_region": _has_region(text, region),
        "cited_confidence": _has_number(text, conf),
        "cited_peak": _has_region(text, peak) if isinstance(peak, list) else False,
        "qualitative_reliability": any(
            term in text for term in ("可靠性", "可靠", "不可靠")),
        "reliability_scoped": reliability_scoped,
        "boundary_terms": _terms(text, BOUNDARY_TERMS),
        "boundary_scoped": boundary_scoped,
        "watermark_terms": _terms(text, WATERMARK_TERMS),
        "natural_terms": _terms(text, NATURAL_TERMS),
        "compression_terms": _terms(text, COMPRESSION_TERMS),
        "mentions_high_response": any(
            term in text for term in ("高响应", "high response", "热点")),
        "hotspot_mask_iou": hotspot_iou,
        "hotspot_mask_coverage": hotspot_coverage,
    }


def _arm_summary(rows: list[dict]) -> dict:
    summary = _summarise(rows)
    summary.update({
        "cited_region": sum(r["cited_region"] for r in rows),
        "cited_confidence": sum(r["cited_confidence"] for r in rows),
        "qualitative_reliability": sum(r["qualitative_reliability"] for r in rows),
        "reliability_scoped": sum(r["reliability_scoped"] for r in rows),
        "with_boundary_terms": sum(bool(r["boundary_terms"]) for r in rows),
        "boundary_scoped": sum(r["boundary_scoped"] for r in rows),
        "with_watermark_terms": sum(bool(r["watermark_terms"]) for r in rows),
        "with_natural_terms": sum(bool(r["natural_terms"]) for r in rows),
        "with_compression_terms": sum(bool(r["compression_terms"]) for r in rows),
        "mentions_high_response": sum(r["mentions_high_response"] for r in rows),
        "hotspot_iou_mean_edited": round(statistics.mean([
            r["hotspot_mask_iou"] for r in rows
            if r["edited"] and r["hotspot_mask_iou"] is not None]), 4)
        if any(r["edited"] and r["hotspot_mask_iou"] is not None for r in rows)
        else None,
        "hotspot_coverage_mean_edited": round(statistics.mean([
            r["hotspot_mask_coverage"] for r in rows
            if r["edited"] and r["hotspot_mask_coverage"] is not None]), 4)
        if any(r["edited"] and r["hotspot_mask_coverage"] is not None for r in rows)
        else None,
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
        "# 旧 B + 深判局部结案规则：10 图对照",
        "",
        "## 配置",
        "",
        "- 起点：commit `489803c9` 的旧 B 运行时；独立 worktree `innovation_project_b5`。",
        "- 唯一变量：深判 `JOINT_RULE_10` 的局部结案标准；工具池、证据包、"
        "阈值、PIM 选择规则、控制器、FIRST LOOK/LAST CHECK 不变。",
        "- 5 对：AS 39406/39457/39549，EB002_bird/003_monkey；旧 B 10 图复用。",
        "- 同 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、"
        "aligned_pim。",
        "",
        "## 汇总",
        "",
        "| 指标 | 旧 B | B5 |",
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
        ("cited_region", "引用高响应区 bbox"),
        ("qualitative_reliability", "定性提可靠性"),
        ("reliability_scoped", "可靠性限定到同区"),
        ("with_boundary_terms", "提到边界/纹理/过渡"),
        ("boundary_scoped", "边界/纹理限定到同区"),
        ("with_watermark_terms", "提到水印"),
        ("with_natural_terms", "提到自然边缘/纹理"),
        ("with_compression_terms", "提到压缩"),
        ("mentions_high_response", "提到高响应/热点"),
        ("hotspot_iou_mean_edited", "高响应区/编辑 mask IoU"),
        ("hotspot_coverage_mean_edited", "高响应区内 mask 覆盖率"),
    ]:
        lines.append(f"| {label} | {_fmt(sums['old'].get(key))} | "
                     f"{_fmt(sums['new'].get(key))} |")
    lines += [
        "",
        "## 旧 B 判对的 4 张编辑图",
        "",
        "| 样本 | 旧 B 局部 | B5 局部 | 保住 | 旧/新调用 |",
        "|---|---|---|---|---|",
    ]
    for row in focus["kept"]:
        lines.append(
            f"| {_short(row['sample_id'])} | {row['old_local']} | "
            f"{row['new_local']} | {'是' if row['kept'] else '否'} | "
            f"{row['old_order']} / {row['new_order']} |")
    lines += [
        "",
        f"- `39406_0`：旧 B {focus['39406']['old_local']} → B5 "
        f"{focus['39406']['new_local']}；"
        f"{'从漏检改对' if focus['39406']['new_correct'] else '未改对'}。",
        f"- 未编辑局部误报：旧 {focus['unedited_fp']['old']}/5，"
        f"新 {focus['unedited_fp']['new']}/5。",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值（整/局） | 旧 B（总/整/局） | B5（总/整/局） | "
        "旧/新调用 | 旧/新耗时(s) | 引用区/可靠性定性 | 边界词 | 水印词 |",
        "|---|---|---|---|---|---:|---|---|---|",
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
            f"{'是' if new['cited_region'] else '否'}/"
            f"{'是' if new['qualitative_reliability'] else '否'} | "
            f"{','.join(new['boundary_terms']) or '—'} | "
            f"{','.join(new['watermark_terms']) or '—'} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=BASE / "B5_samples.json")
    parser.add_argument("--out", type=Path,
                        default=BASE / "comparison_B5")
    args = parser.parse_args()
    payload = _load(args.samples)
    samples = {row["sample_id"]: row for row in payload["samples"]}
    records = {
        "old": _records(BASE / "B/records.json"),
        "new": _records(BASE / "B5/records.json"),
    }
    cases = {}
    for arm, recs in records.items():
        rows = []
        for sid, sample in samples.items():
            if sid not in recs:
                continue
            row = _case(sample, recs[sid])
            row.update(_audit(_trace(recs[sid]), sample))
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
            f"{arm}_model_region", f"{arm}_cited_region",
            f"{arm}_cited_confidence", f"{arm}_boundary_terms",
            f"{arm}_watermark_terms", f"{arm}_natural_terms",
            f"{arm}_compression_terms", f"{arm}_hotspot_iou",
            f"{arm}_hotspot_coverage",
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
                    f"{arm}_model_region": case["model_region"],
                    f"{arm}_cited_region": case["cited_region"],
                    f"{arm}_cited_confidence": case["cited_confidence"],
                    f"{arm}_boundary_terms": "|".join(case["boundary_terms"]),
                    f"{arm}_watermark_terms": "|".join(case["watermark_terms"]),
                    f"{arm}_natural_terms": "|".join(case["natural_terms"]),
                    f"{arm}_compression_terms": "|".join(case["compression_terms"]),
                    f"{arm}_hotspot_iou": case["hotspot_mask_iou"],
                    f"{arm}_hotspot_coverage": case["hotspot_mask_coverage"],
                })
            writer.writerow(row)
    (out / "summary.json").write_text(json.dumps({
        "schema": "b5_closing_rule/1",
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
