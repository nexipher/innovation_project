#!/usr/bin/env python3
"""Compare the 60-image fast / autonomous-deep / fixed-deep / expert arms."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def bbox_iou(left, right) -> float:
    ly1, lx1, ly2, lx2 = (float(v) for v in left)
    ry1, rx1, ry2, rx2 = (float(v) for v in right)
    inter = (max(0.0, min(ly2, ry2) - max(ly1, ry1))
             * max(0.0, min(lx2, rx2) - max(lx1, rx1)))
    union = ((ly2 - ly1) * (lx2 - lx1)
             + (ry2 - ry1) * (rx2 - rx1) - inter)
    return inter / union if union > 0 else 0.0


def mask_data(sample: dict):
    mask_path = sample.get("mask_path")
    image_path = sample.get("path")
    if not mask_path or not image_path:
        return None
    image_path = ROOT / image_path
    mask_path = ROOT / mask_path
    if not image_path.exists() or not mask_path.exists():
        return None
    with Image.open(image_path) as image:
        width, height = image.size
    with Image.open(mask_path) as image:
        mask_image = image.convert("L")
    if mask_image.size != (width, height):
        mask_image = mask_image.resize((width, height), Image.NEAREST)
    mask = np.asarray(mask_image) > 0
    if not mask.any():
        return None
    ys, xs = np.where(mask)
    truth_bbox = [int(ys.min()), int(xs.min()),
                  int(ys.max()) + 1, int(xs.max()) + 1]
    return width, height, mask, truth_bbox


def regions_iou(regions, sample, mask):
    if mask is None:
        return {"iou_bbox": None, "iou_mask": None, "hit": False, "bbox": None}
    width, height, mask_pixels, truth_bbox = mask
    best_bbox = 0.0
    best_mask = 0.0
    best_box = None
    for item in regions or []:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = (float(v) for v in bbox)
        py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
        px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
        value_bbox = bbox_iou([py0, px0, py1, px1], truth_bbox)
        pred_mask = np.zeros((height, width), bool)
        pred_mask[py0:py1, px0:px1] = True
        inter = int((pred_mask & mask_pixels).sum())
        union = int((pred_mask | mask_pixels).sum())
        value_mask = inter / union if union else 0.0
        if best_box is None or value_mask > best_mask:
            best_box = [py0, px0, py1, px1]
        best_bbox = max(best_bbox, value_bbox)
        best_mask = max(best_mask, value_mask)
    if best_box is None:
        return {"iou_bbox": 0.0 if mask is not None else None,
                "iou_mask": 0.0 if mask is not None else None,
                "hit": False, "bbox": None}
    return {"iou_bbox": best_bbox, "iou_mask": best_mask,
            "hit": best_bbox >= 0.1,
            "bbox": [int(round(v / denom * 1000)) for v, denom in
                     zip(best_box, (height, width, height, width))]}


def arm_metrics(rows, arm):
    n = len(rows)
    real = [r for r in rows if r["truth"] == "Real"]
    whole = [r for r in rows if r["truth_whole"] == "AI-generated"]
    generated_only = [r for r in whole if r["truth_local"] != "Tampered"]
    generated_edited = [r for r in whole if r["truth_local"] == "Tampered"]
    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    edited_real_base = [r for r in edited
                        if r["truth_whole"] != "AI-generated"]
    unedited = [r for r in rows if r["truth_local"] != "Tampered"]
    correct = sum(1 for r in rows if r[f"{arm}_verdict"] == r["truth"])
    iou = [r.get(f"{arm}_iou_bbox") for r in edited
           if isinstance(r.get(f"{arm}_iou_bbox"), (int, float))]
    return {
        "n": n, "correct": correct,
        "accuracy_with_abstain_denominator": correct / n if n else None,
        "abstain": sum(1 for r in rows
                       if r[f"{arm}_verdict"] in (None, "Uncertain")),
        "real_n": len(real),
        "real_false_positive": sum(1 for r in real
                                   if r[f"{arm}_verdict"] == "Fake"),
        "whole_generated_n": len(whole),
        "whole_generated_fake": sum(1 for r in whole
                                    if r[f"{arm}_verdict"] == "Fake"),
        "generated_only_n": len(generated_only),
        "generated_only_fake": sum(1 for r in generated_only
                                   if r[f"{arm}_verdict"] == "Fake"),
        "generated_edited_n": len(generated_edited),
        "generated_edited_fake": sum(1 for r in generated_edited
                                     if r[f"{arm}_verdict"] == "Fake"),
        "edited_n": len(edited),
        "edited_fake": sum(1 for r in edited
                           if r[f"{arm}_verdict"] == "Fake"),
        "edited_real_base_n": len(edited_real_base),
        "edited_real_base_fake": sum(1 for r in edited_real_base
                                     if r[f"{arm}_verdict"] == "Fake"),
        "local_tampered": sum(1 for r in edited
                              if r.get(f"{arm}_local") == "Tampered"),
        "local_iou_bbox_mean": round(statistics.mean(iou), 4) if iou else None,
        "local_iou_bbox_n": len(iou),
        "unedited_n": len(unedited),
        "local_false_positive": sum(1 for r in unedited
                                    if r.get(f"{arm}_local") == "Tampered"),
        "calls_total": sum(int(r.get(f"{arm}_calls") or 0) for r in rows),
        "calls_mean": round(statistics.mean(
            [int(r.get(f"{arm}_calls") or 0) for r in rows]), 2),
        "elapsed_s_total": round(sum(float(r.get(f"{arm}_elapsed") or 0)
                                     for r in rows), 1),
        "elapsed_s_mean": round(statistics.mean(
            [float(r.get(f"{arm}_elapsed") or 0) for r in rows]), 2),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--fast", type=Path, required=True)
    parser.add_argument("--fixed", type=Path, required=True)
    parser.add_argument("--auto-deep", type=Path, required=True)
    parser.add_argument("--experts", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    samples = load(args.samples.resolve())["samples"]
    fast = {}
    for batch in (1, 2):
        fast.update({r["sample_id"]: r for r in load(
            args.fast.resolve() / f"batch{batch}/records.json")})
    fixed = {}
    for batch in (1, 2):
        fixed.update({r["sample_id"]: r for r in load(
            args.fixed.resolve() / f"batch{batch}/records.json")})
    auto = {r["sample_id"]: r for r in load(
        args.auto_deep.resolve() / "records.json")}
    auto_regions = load(args.auto_deep.resolve() / "verdict_regions.json")
    experts = {r["sample_id"]: r for r in load(
        args.experts.resolve() / "expert_records.json")}

    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        f = fast[sid]
        d = fixed[sid]
        a = auto[sid]
        e = experts[sid]
        mask = mask_data(sample)
        auto_iou = regions_iou(
            (auto_regions.get(sid) or {}).get("suspicious_regions"), sample, mask)
        fixed_trace = load(ROOT / d["trace_path"])
        fixed_iou = regions_iou(
            (fixed_trace.get("final_verdict") or {}).get("suspicious_regions"),
            sample, mask)
        row = {
            "sample_id": sid,
            "dataset": sample["dataset"],
            "class": sample.get("class"),
            "truth": sample["label"],
            "truth_whole": sample["whole_image_generation"],
            "truth_local": sample["local_manipulation"],
            "fast_verdict": f.get("verdict"),
            "fast_first_tool": f.get("first_tool"),
            "fast_calls": f.get("expert_calls"),
            "fast_order": f.get("executed_order") or [],
            "fast_elapsed": f.get("elapsed_s"),
            "fast_report": f.get("report"),
            "auto_verdict": a.get("verdict"),
            "auto_local": a.get("local_manipulation"),
            "auto_calls": a.get("expert_calls"),
            "auto_order": a.get("executed_order") or [],
            "auto_elapsed": a.get("elapsed_s"),
            "auto_report": a.get("report"),
            "auto_synthesis": a.get("synthesis"),
            "auto_iou_bbox": auto_iou["iou_bbox"],
            "auto_iou_mask": auto_iou["iou_mask"],
            "auto_localized": auto_iou["hit"],
            "auto_pred_bbox": auto_iou["bbox"],
            "fixed_verdict": d.get("verdict"),
            "fixed_local": d.get("local_manipulation"),
            "fixed_calls": d.get("expert_calls"),
            "fixed_order": d.get("executed_order") or [],
            "fixed_elapsed": d.get("elapsed_s"),
            "fixed_report": d.get("report"),
            "fixed_synthesis": d.get("synthesis"),
            "fixed_iou_bbox": fixed_iou["iou_bbox"],
            "fixed_iou_mask": fixed_iou["iou_mask"],
            "fixed_localized": fixed_iou["hit"],
            "fixed_pred_bbox": fixed_iou["bbox"],
            "probe_score": (e.get("probe") or {}).get("score"),
            "trufor_score": (e.get("trufor") or {}).get("score"),
            "trufor_iou_bbox": ((e.get("trufor") or {}).get("map_metrics")
                                or {}).get("iou_bbox"),
            "trufor_iou_mask": ((e.get("trufor") or {}).get("map_metrics")
                                or {}).get("iou_mask"),
            "trufor_high_fraction": ((e.get("trufor") or {}).get("map_metrics")
                                     or {}).get("high_fraction"),
            "pim_high_fraction": ((e.get("pim") or {}).get("map_metrics")
                                  or {}).get("high_fraction"),
            "pim_iou_bbox": ((e.get("pim") or {}).get("map_metrics")
                             or {}).get("iou_bbox"),
            "pim_iou_mask": ((e.get("pim") or {}).get("map_metrics")
                             or {}).get("iou_mask"),
            "pim_high_in_mask": ((e.get("pim") or {}).get("map_metrics")
                                 or {}).get("high_fraction_in_mask"),
            "mask_ok": mask is not None,
        }
        rows.append(row)

    arms = ("fast", "auto", "fixed")
    metrics = {arm: arm_metrics(rows, arm) for arm in arms}
    # fast one-call correct
    metrics["fast"]["one_call_correct"] = sum(
        1 for r in rows if r["fast_calls"] == 1
        and r["fast_verdict"] == r["truth"])
    metrics["fast"]["first_tool_counts"] = dict(Counter(
        r["fast_first_tool"] for r in rows))

    whole = [r for r in rows if r["truth_whole"] == "AI-generated"]
    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    real = [r for r in rows if r["truth"] == "Real"]
    unedited = [r for r in rows if r["truth_local"] != "Tampered"]
    generated_unedited = [r for r in unedited
                          if r["truth_whole"] == "AI-generated"]

    probe = {}
    for name, group in (("whole_generated", whole), ("edited", edited),
                        ("real", real)):
        scores = [r["probe_score"] for r in group
                  if isinstance(r["probe_score"], (int, float))]
        probe[name] = {
            "n": len(group), "scored": len(scores),
            "mean": round(statistics.mean(scores), 6) if scores else None,
            "min": min(scores) if scores else None,
            "max": max(scores) if scores else None,
            "above_0_5": sum(1 for s in scores if s >= 0.5),
        }

    trufor = {
        "edited_n": len(edited),
        "edited_score_detected": sum(
            1 for r in edited if (r["trufor_score"] or 0) >= 0.5),
        "edited_map_hit": sum(1 for r in edited
                              if (r["trufor_iou_bbox"] or 0) >= 0.1),
        "edited_iou_bbox_mean": round(statistics.mean(
            [r["trufor_iou_bbox"] or 0.0 for r in edited]), 4),
        "edited_iou_mask_mean": round(statistics.mean(
            [r["trufor_iou_mask"] or 0.0 for r in edited]), 4),
        "unedited_n": len(unedited),
        "unedited_score_fp": sum(
            1 for r in unedited if (r["trufor_score"] or 0) >= 0.5),
        "real_fp": sum(1 for r in real
                       if (r["trufor_score"] or 0) >= 0.5),
        "generated_unedited_fp": sum(
            1 for r in generated_unedited
            if (r["trufor_score"] or 0) >= 0.5),
        "fp_ids": [r["sample_id"] for r in unedited
                   if (r["trufor_score"] or 0) >= 0.5],
        "score_miss_ids": [r["sample_id"] for r in edited
                           if (r["trufor_score"] or 0) < 0.5],
        "misses": [r["sample_id"] for r in edited
                   if (r["trufor_iou_bbox"] or 0) < 0.1],
    }
    pim_scores = [r["pim_high_fraction"] for r in unedited
                  if isinstance(r["pim_high_fraction"], (int, float))]
    pim = {
        "edited_n": len(edited),
        "edited_map_hit": sum(1 for r in edited
                              if (r["pim_iou_bbox"] or 0) >= 0.1),
        "edited_iou_bbox_mean": round(statistics.mean(
            [r["pim_iou_bbox"] or 0.0 for r in edited]), 4),
        "edited_mask_iou_mean": round(statistics.mean(
            [r["pim_iou_mask"] or 0.0 for r in edited]), 4),
        "edited_high_in_mask_mean": round(statistics.mean(
            [r["pim_high_in_mask"] or 0.0 for r in edited]), 4),
        "unedited_n": len(unedited),
        "unedited_high_fraction_mean": round(
            statistics.mean(pim_scores), 4) if pim_scores else None,
        "unedited_high_fraction_median": round(
            statistics.median(pim_scores), 4) if pim_scores else None,
        "unedited_gt_1pct": sum(1 for v in pim_scores if v >= 0.01),
        "unedited_gt_10pct": sum(1 for v in pim_scores if v >= 0.10),
        "real_high_fraction_mean": round(statistics.mean(
            [r["pim_high_fraction"] for r in real
             if isinstance(r["pim_high_fraction"], (int, float))]), 4),
        "generated_unedited_high_fraction_mean": round(statistics.mean(
            [r["pim_high_fraction"] for r in generated_unedited
             if isinstance(r["pim_high_fraction"], (int, float))]), 4),
        "misses": [r["sample_id"] for r in edited
                   if (r["pim_iou_bbox"] or 0) < 0.1],
    }

    # Error-type table for edited misses and real false positives.
    error_types = []
    for r in edited:
        for arm, local_key, order_key in (("auto", "auto_local", "auto_order"),
                                          ("fixed", "fixed_local", "fixed_order")):
            if r[local_key] == "Tampered":
                continue
            score_support = (r["trufor_score"] or 0) >= 0.5
            local_support = ((r["trufor_iou_bbox"] or 0) >= 0.1
                             or (r["pim_iou_bbox"] or 0) >= 0.1)
            order = r[order_key]
            called = (("trufor" in order and local_support
                       and (r["trufor_iou_bbox"] or 0) >= 0.1)
                      or ("pim" in order
                          and (r["pim_iou_bbox"] or 0) >= 0.1))
            if not score_support and not local_support:
                kind = "专家没测到"
            elif not local_support:
                kind = "专家定位没覆盖"
            elif not called:
                kind = "Agent 没调用"
            else:
                kind = "模型没采纳"
            error_types.append({"sample_id": r["sample_id"], "arm": arm,
                                "kind": kind,
                                "score_support": score_support,
                                "local_support": local_support,
                                "trufor_score": r["trufor_score"],
                                "trufor_iou": r["trufor_iou_bbox"],
                                "pim_iou": r["pim_iou_bbox"],
                                "order": order,
                                "local": r[local_key]})

    per_dataset = {}
    for dataset in DATASETS:
        subset = [r for r in rows if r["dataset"] == dataset]
        per_dataset[dataset] = {arm: arm_metrics(subset, arm)
                                for arm in arms}
    summary = {
        "schema": "base_compare60/1",
        "metrics": metrics,
        "per_dataset": per_dataset,
        "probe": probe,
        "trufor": trufor,
        "pim": pim,
        "error_types": error_types,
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
            "sample_id", "dataset", "truth", "truth_whole", "truth_local",
            "fast_verdict", "fast_calls", "fast_first_tool",
            "auto_verdict", "auto_local", "auto_iou_bbox",
            "fixed_verdict", "fixed_local", "fixed_iou_bbox",
            "probe_score", "trufor_score", "trufor_iou_bbox",
            "pim_high_fraction", "pim_iou_bbox"])
        for r in rows:
            writer.writerow([
                r["sample_id"], r["dataset"], r["truth"], r["truth_whole"],
                r["truth_local"], r["fast_verdict"], r["fast_calls"],
                r["fast_first_tool"], r["auto_verdict"], r["auto_local"],
                r["auto_iou_bbox"], r["fixed_verdict"], r["fixed_local"],
                r["fixed_iou_bbox"], r["probe_score"], r["trufor_score"],
                r["trufor_iou_bbox"], r["pim_high_fraction"],
                r["pim_iou_bbox"]])

    def f(value, digits=3):
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.{digits}f}"
        return str(value)

    lines = ["# 60 图四臂评测：自主快判 / 自主深判 / 固定三专家 / 单专家", ""]
    lines += ["| 指标 | 自主快判 | 自主深判 | 固定三专家深判 |",
              "|---|---:|---:|---:|"]
    for key, label in (
        ("correct", "总体判对 /60"),
        ("abstain", "弃权"),
        ("real_false_positive", "真图误报 /24"),
        ("whole_generated_fake", "整图生成底图判 Fake /24"),
        ("generated_only_fake", "纯整图生成判 Fake /18"),
        ("generated_edited_fake", "生成底图+编辑判 Fake /6"),
        ("edited_real_base_fake", "真实底图编辑判 Fake /12"),
        ("local_tampered", "编辑局部 Tampered /18"),
        ("local_iou_bbox_mean", "编辑局部 IoU（mask-bbox）"),
        ("local_false_positive", "未编辑局部误报 /42"),
        ("calls_total", "专家调用总数"),
        ("calls_mean", "场均调用"),
        ("elapsed_s_total", "端到端耗时 s"),
    ):
        lines.append(f"| {label} | {f(metrics['fast'][key])} | "
                     f"{f(metrics['auto'][key])} | {f(metrics['fixed'][key])} |")
    lines.append(f"| 一次调用判对 | {metrics['fast']['one_call_correct']} | "
                 f"{'—'} | {'—'} |")
    lines += ["", "> 整图生成底图 24 张 = 纯整图生成 18 张 + EditBench 生成底图后编辑 6 张；"
              "局部编辑 18 张 = 真实底图编辑 12 张 + EditBench 生成底图编辑 6 张。"
              "两个分组在 EditBench edited 上重叠。", ""]
    lines += ["", "## 五数据集总体判对", "",
              "| 数据集 | 自主快判 | 自主深判 | 固定三专家 |",
              "|---|---:|---:|---:|"]
    for dataset in DATASETS:
        lines.append(f"| {dataset} | {per_dataset[dataset]['fast']['correct']}/12 | "
                     f"{per_dataset[dataset]['auto']['correct']}/12 | "
                     f"{per_dataset[dataset]['fixed']['correct']}/12 |")
    lines += ["", "## 单专家", "",
              f"- PROBE 阈值 0.5；整图生成底图 24 张均值 "
              f"{f(probe['whole_generated']['mean'])}、≥0.5 "
              f"{probe['whole_generated']['above_0_5']}/24；编辑 18 张均值 "
              f"{f(probe['edited']['mean'])}、≥0.5 {probe['edited']['above_0_5']}/18；"
              f"真图 24 张均值 {f(probe['real']['mean'])}、≥0.5 "
              f"{probe['real']['above_0_5']}/24。整图生成与编辑两组在 EditBench "
              f"edited 上重叠 6 张；PROBE 只测整图来源，不能检出真实底图上的局部编辑。",
              f"- TruFor：编辑局部 score≥0.5 {trufor['edited_score_detected']}/18，"
              f"map 候选框 IoU≥0.1 {trufor['edited_map_hit']}/18，bbox IoU 均值 "
              f"{f(trufor['edited_iou_bbox_mean'])}、mask IoU 均值 "
              f"{f(trufor['edited_iou_mask_mean'])}；未编辑 score≥0.5 误报 "
              f"{trufor['unedited_score_fp']}/42（真图 {trufor['real_fp']}/24，"
              f"未编辑生成图 {trufor['generated_unedited_fp']}/18）。误报 ID："
              f"{', '.join(trufor['fp_ids']) or '无'}；score 漏检："
              f"{', '.join(trufor['score_miss_ids']) or '无'}。",
              f"- PIM：编辑 map 候选框 IoU≥0.1 {pim['edited_map_hit']}/18，bbox IoU "
              f"均值 {f(pim['edited_iou_bbox_mean'])}、mask IoU 均值 "
              f"{f(pim['edited_mask_iou_mean'])}，mask 内高响应均值 "
              f"{f(pim['edited_high_in_mask_mean'])}；未编辑高响应面积均值 "
              f"{f(pim['unedited_high_fraction_mean'])}（中位 "
              f"{f(pim['unedited_high_fraction_median'])}），≥1% "
              f"{pim['unedited_gt_1pct']}/42，≥10% {pim['unedited_gt_10pct']}/42，"
              f"真图均值 {f(pim['real_high_fraction_mean'])}，未编辑生成图均值 "
              f"{f(pim['generated_unedited_high_fraction_mean'])}。PIM 无图级分数，"
              f"未编辑侧只报高响应面积，不按二分类误报统计；命中不足："
              f"{', '.join(pim['misses']) or '无'}。", ""]
    lines += ["## 局部对照（18 张有掩码编辑图）", "",
              "| 方法 | 检出 | 平均 IoU(mask-bbox) | 说明 |",
              "|---|---:|---:|---|",
              f"| 自主深判 | {metrics['auto']['local_tampered']}/18 | "
              f"{f(metrics['auto']['local_iou_bbox_mean'])} | 模型输出的 suspicious_regions |",
              f"| 固定三专家深判 | {metrics['fixed']['local_tampered']}/18 | "
              f"{f(metrics['fixed']['local_iou_bbox_mean'])} | 模型输出的 suspicious_regions |",
              f"| TruFor | {trufor['edited_map_hit']}/18 | "
              f"{f(trufor['edited_iou_bbox_mean'])} | map≥0.5 高响应 bbox；score≥0.5 "
              f"另有 {trufor['edited_score_detected']}/18 |",
              f"| PIM | {pim['edited_map_hit']}/18 | "
              f"{f(pim['edited_iou_bbox_mean'])} | map≥0.5 高响应 bbox；mask IoU 均值 "
              f"{f(pim['edited_mask_iou_mean'])} |", ""]
    lines += ["## 逐图", "",
              "| sample | dataset | truth | fast | auto | fixed | PROBE | TruFor | PIM high/IoU |",
              "|---|---|---|---|---|---|---:|---:|---|"]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['dataset']} | "
            f"{r['truth']}/{r['truth_local']} | {f(r['fast_verdict'])} | "
            f"{f(r['auto_verdict'])}/{f(r['auto_local'])} | "
            f"{f(r['fixed_verdict'])}/{f(r['fixed_local'])} | "
            f"{f(r['probe_score'], 6)} | {f(r['trufor_score'], 6)} | "
            f"{f(r['pim_high_fraction'])}/{f(r['pim_iou_bbox'])} |")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "error_types.json").write_text(
        json.dumps(error_types, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
