#!/usr/bin/env python3
"""Aggregate the four 50-image batches into the locked 200-image report."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")
ARMS = ("fast", "auto_deep", "fixed_deep")
ARM_LABELS = {"fast": "自主快判", "auto_deep": "自主深判", "fixed_deep": "固定三专家深判"}
HIGH = 0.5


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
    from PIL import Image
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


def regions_iou(regions, mask):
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
        return {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False, "bbox": None}
    return {"iou_bbox": best_bbox, "iou_mask": best_mask,
            "hit": best_bbox >= 0.1,
            "bbox": [int(round(v / denom * 1000)) for v, denom in
                     zip(best_box, (height, width, height, width))]}


def arm_metrics(rows, arm):
    n = len(rows)
    if n == 0:
        return {"n": 0}
    real = [r for r in rows if r["truth"] == "Real"]
    whole = [r for r in rows if r["truth_whole"] == "AI-generated"]
    generated_only = [r for r in whole if r["truth_local"] != "Tampered"]
    generated_edited = [r for r in whole if r["truth_local"] == "Tampered"]
    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    edited_real_base = [r for r in edited if r["truth_whole"] != "AI-generated"]
    unedited = [r for r in rows if r["truth_local"] != "Tampered"]

    def verdict_fake(r):
        return r[f"{arm}_verdict"] == "Fake"

    def verdict_abstain(r):
        return r[f"{arm}_verdict"] in (None, "Uncertain")

    correct = sum(1 for r in rows if r[f"{arm}_verdict"] == r["truth"])
    iou = [r.get(f"{arm}_iou_bbox") for r in edited
           if isinstance(r.get(f"{arm}_iou_bbox"), (int, float))]
    return {
        "n": n,
        "correct": correct,
        "accuracy_with_abstain_denominator": round(correct / n, 4) if n else None,
        "abstain": sum(1 for r in rows if verdict_abstain(r)),
        "real_n": len(real),
        "real_false_positive": sum(1 for r in real if verdict_fake(r)),
        "fake_n": n - len(real),
        "fake_detected": sum(1 for r in rows
                             if r["truth"] == "Fake" and verdict_fake(r)),
        "whole_generated_n": len(whole),
        "whole_generated_fake": sum(1 for r in whole if verdict_fake(r)),
        "generated_only_n": len(generated_only),
        "generated_only_fake": sum(1 for r in generated_only if verdict_fake(r)),
        "generated_edited_n": len(generated_edited),
        "generated_edited_fake": sum(1 for r in generated_edited if verdict_fake(r)),
        "edited_n": len(edited),
        "edited_fake": sum(1 for r in edited if verdict_fake(r)),
        "edited_real_base_n": len(edited_real_base),
        "edited_real_base_fake": sum(1 for r in edited_real_base if verdict_fake(r)),
        "local_tampered": (None if arm == "fast" else
                           sum(1 for r in edited
                               if r.get(f"{arm}_local") == "Tampered")),
        "local_abstain": (None if arm == "fast" else
                          sum(1 for r in edited
                              if r.get(f"{arm}_local") in (None, "Uncertain"))),
        "local_iou_bbox_mean": (None if arm == "fast" else
                                (round(statistics.mean(iou), 4) if iou else None)),
        "local_iou_bbox_n": (None if arm == "fast" else len(iou)),
        "unedited_n": len(unedited),
        "local_false_positive": (None if arm == "fast" else
                                 sum(1 for r in unedited
                                     if r.get(f"{arm}_local") == "Tampered")),
        "calls_total": sum(int(r.get(f"{arm}_calls") or 0) for r in rows),
        "calls_mean": round(statistics.mean(
            [int(r.get(f"{arm}_calls") or 0) for r in rows]), 2),
        "one_call_correct": sum(
            1 for r in rows if r.get(f"{arm}_calls") == 1
            and r[f"{arm}_verdict"] == r["truth"]),
        "model_turns_total": sum(int(r.get(f"{arm}_turns") or 0) for r in rows),
        "model_turns_mean": round(statistics.mean(
            [int(r.get(f"{arm}_turns") or 0) for r in rows]), 2),
        "elapsed_s_total": round(sum(float(r.get(f"{arm}_elapsed") or 0)
                                     for r in rows), 1),
        "elapsed_s_mean": round(statistics.mean(
            [float(r.get(f"{arm}_elapsed") or 0) for r in rows]), 2),
        "expert_inference_s_total": round(sum(
            float(r.get(f"{arm}_expert_inference") or 0) for r in rows), 1),
        "first_tool_counts": dict(Counter(
            r.get(f"{arm}_first_tool") for r in rows)),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = load(args.samples.resolve())["samples"]
    root = args.root.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    arms = {arm: {} for arm in ARMS}
    experts = {}
    for batch in (1, 2, 3, 4):
        for arm in ARMS:
            path = root / f"batch{batch}" / arm / "records.json"
            if path.exists():
                arms[arm].update({r["sample_id"]: r for r in load(path)})
        exp_path = root / "experts" / f"batch{batch}" / "expert_records.json"
        if exp_path.exists():
            experts.update({r["sample_id"]: r for r in load(exp_path)})

    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        mask = mask_data(sample)
        row = {
            "sample_id": sid,
            "dataset": sample["dataset"],
            "class": sample.get("class"),
            "group": sample.get("group"),
            "batch": sample["batch"],
            "truth": sample["label"],
            "truth_whole": sample["whole_image_generation"],
            "truth_local": sample["local_manipulation"],
            "probe_score": (experts.get(sid, {}).get("probe") or {}).get("score"),
            "trufor_score": (experts.get(sid, {}).get("trufor") or {}).get("score"),
            "trufor_iou_bbox": ((experts.get(sid, {}).get("trufor") or {}).get(
                "map_metrics") or {}).get("iou_bbox"),
            "trufor_iou_mask": ((experts.get(sid, {}).get("trufor") or {}).get(
                "map_metrics") or {}).get("iou_mask"),
            "trufor_high_fraction": ((experts.get(sid, {}).get("trufor") or {}).get(
                "map_metrics") or {}).get("high_fraction"),
            "pim_iou_bbox": ((experts.get(sid, {}).get("pim") or {}).get(
                "map_metrics") or {}).get("iou_bbox"),
            "pim_iou_mask": ((experts.get(sid, {}).get("pim") or {}).get(
                "map_metrics") or {}).get("iou_mask"),
            "pim_high_fraction": ((experts.get(sid, {}).get("pim") or {}).get(
                "map_metrics") or {}).get("high_fraction"),
            "pim_high_in_mask": ((experts.get(sid, {}).get("pim") or {}).get(
                "map_metrics") or {}).get("high_fraction_in_mask"),
            "mask_ok": mask is not None,
        }
        for arm in ARMS:
            record = arms[arm].get(sid)
            if record is None:
                row[f"{arm}_missing"] = True
                continue
            row[f"{arm}_verdict"] = record.get("verdict")
            row[f"{arm}_local"] = record.get("local_manipulation")
            row[f"{arm}_calls"] = record.get("expert_calls")
            row[f"{arm}_order"] = record.get("executed_order") or []
            row[f"{arm}_first_tool"] = record.get("first_tool")
            row[f"{arm}_turns"] = record.get("model_turns")
            row[f"{arm}_elapsed"] = record.get("elapsed_s")
            row[f"{arm}_expert_inference"] = record.get("expert_inference_s")
            row[f"{arm}_report"] = record.get("report")
            row[f"{arm}_trace"] = record.get("trace_path")
            if arm != "fast":
                local = regions_iou(record.get("suspicious_regions"), mask)
                row[f"{arm}_iou_bbox"] = local["iou_bbox"]
                row[f"{arm}_iou_mask"] = local["iou_mask"]
                row[f"{arm}_localized"] = local["hit"]
                row[f"{arm}_pred_bbox"] = local["bbox"]
        rows.append(row)

    summary = {"schema": "base200_comparison/1",
               "n": len(rows), "batches": {},
               "metrics": {arm: arm_metrics(rows, arm) for arm in ARMS}}
    for batch in (1, 2, 3, 4):
        batch_rows = [r for r in rows if r["batch"] == batch]
        summary["batches"][str(batch)] = {
            arm: arm_metrics(batch_rows, arm) for arm in ARMS}
    summary["per_dataset"] = {
        dataset: {arm: arm_metrics([r for r in rows if r["dataset"] == dataset],
                                   arm) for arm in ARMS}
        for dataset in DATASETS}

    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    unedited = [r for r in rows if r["truth_local"] != "Tampered"]
    real = [r for r in rows if r["truth"] == "Real"]
    pure_generated = [r for r in rows if r["truth_whole"] == "AI-generated"
                      and r["truth_local"] != "Tampered"]
    generated_edited = [r for r in rows if r["truth_whole"] == "AI-generated"
                        and r["truth_local"] == "Tampered"]
    real_base_edited = [r for r in rows if r["truth_whole"] != "AI-generated"
                        and r["truth_local"] == "Tampered"]

    def expert_group(group, key):
        values = [r.get(key) for r in group if isinstance(r.get(key), (int, float))]
        return {"n": len(values), "mean": round(statistics.mean(values), 4)
                if values else None, "median": round(statistics.median(values), 4)
                if values else None}

    summary["experts"] = {
        "probe_whole_generated_fake": sum(
            1 for r in pure_generated + generated_edited
            if r["probe_score"] is not None and r["probe_score"] >= HIGH),
        "probe_whole_generated_n": len(pure_generated + generated_edited),
        "probe_real_false_positive": sum(
            1 for r in real if r["probe_score"] is not None
            and r["probe_score"] >= HIGH),
        "probe_real_n": len(real),
        "probe_pure_generated_fake": sum(
            1 for r in pure_generated if r["probe_score"] is not None
            and r["probe_score"] >= HIGH),
        "probe_pure_generated_n": len(pure_generated),
        "probe_real_base_edited_fake": sum(
            1 for r in real_base_edited if r["probe_score"] is not None
            and r["probe_score"] >= HIGH),
        "probe_real_base_edited_n": len(real_base_edited),
        "trufor_score_hits": sum(
            1 for r in edited if r["trufor_score"] is not None
            and r["trufor_score"] >= HIGH),
        "trufor_map_hits": sum(
            1 for r in edited if (r.get("trufor_iou_bbox") or 0) >= 0.1),
        "trufor_edited_n": len(edited),
        "trufor_iou_bbox_mean": round(statistics.mean(
            [r["trufor_iou_bbox"] for r in edited
             if isinstance(r.get("trufor_iou_bbox"), (int, float))]), 4),
        "trufor_iou_mask_mean": round(statistics.mean(
            [r["trufor_iou_mask"] for r in edited
             if isinstance(r.get("trufor_iou_mask"), (int, float))]), 4),
        "trufor_unedited_score_fp": sum(
            1 for r in unedited if r["trufor_score"] is not None
            and r["trufor_score"] >= HIGH),
        "trufor_unedited_n": len(unedited),
        "pim_map_hits": sum(
            1 for r in edited if (r.get("pim_iou_bbox") or 0) >= 0.1),
        "pim_edited_n": len(edited),
        "pim_iou_bbox_mean": round(statistics.mean(
            [r["pim_iou_bbox"] for r in edited
             if isinstance(r.get("pim_iou_bbox"), (int, float))]), 4),
        "pim_iou_mask_mean": round(statistics.mean(
            [r["pim_iou_mask"] for r in edited
             if isinstance(r.get("pim_iou_mask"), (int, float))]), 4),
        "pim_unedited_high_fraction": expert_group(
            unedited, "pim_high_fraction"),
        "trufor_unedited_high_fraction": expert_group(
            unedited, "trufor_high_fraction"),
    }

    # AutoSplice error attribution, per deep arm.
    autosplice = [r for r in rows if r["dataset"] == "AutoSplice"
                  and r["truth_local"] == "Tampered"]
    attribution = {}
    for arm in ("auto_deep", "fixed_deep"):
        counts = Counter()
        details = []
        for r in autosplice:
            strong_experts = []
            if (r.get("trufor_score") or 0) >= HIGH:
                strong_experts.append("trufor")
            if (r.get("pim_iou_bbox") or 0) >= 0.1:
                strong_experts.append("pim")
            called = set(r.get(f"{arm}_order") or [])
            hit = (r.get(f"{arm}_verdict") == "Fake"
                   and r.get(f"{arm}_local") == "Tampered")
            if hit:
                kind = "correct"
            elif not strong_experts:
                kind = "expert_missed"
            elif not (called & set(strong_experts)):
                kind = "agent_did_not_call"
            else:
                kind = "model_did_not_adopt"
            counts[kind] += 1
            details.append({"sample_id": r["sample_id"], "kind": kind,
                            "strong_experts": strong_experts,
                            "called": sorted(called),
                            "verdict": r.get(f"{arm}_verdict"),
                            "local": r.get(f"{arm}_local")})
        attribution[arm] = {"counts": dict(counts), "details": details}
    summary["autosplice_attribution"] = attribution

    def local_correct(r, arm):
        return r.get(f"{arm}_local") == "Tampered"

    edited_rows = [r for r in rows if r["truth_local"] == "Tampered"]
    unedited_rows = [r for r in rows if r["truth_local"] != "Tampered"]
    summary["focus"] = {
        "calls_saved_fast_vs_auto_deep": (
            summary["metrics"]["auto_deep"]["calls_total"]
            - summary["metrics"]["fast"]["calls_total"]),
        "calls_saved_fast_vs_fixed_deep": (
            summary["metrics"]["fixed_deep"]["calls_total"]
            - summary["metrics"]["fast"]["calls_total"]),
        "fixed_local_recovery_vs_auto_deep": sum(
            1 for r in edited_rows
            if not local_correct(r, "auto_deep") and local_correct(r, "fixed_deep")),
        "fixed_local_lost_vs_auto_deep": sum(
            1 for r in edited_rows
            if local_correct(r, "auto_deep") and not local_correct(r, "fixed_deep")),
        "fixed_local_added_fp_vs_auto_deep": sum(
            1 for r in unedited_rows
            if not local_correct(r, "auto_deep") and local_correct(r, "fixed_deep")),
        "fixed_local_removed_fp_vs_auto_deep": sum(
            1 for r in unedited_rows
            if local_correct(r, "auto_deep") and not local_correct(r, "fixed_deep")),
    }

    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    fields = ["sample_id", "dataset", "batch", "truth", "truth_whole",
              "truth_local"]
    for arm in ARMS:
        fields += [f"{arm}_verdict", f"{arm}_local", f"{arm}_calls",
                   f"{arm}_turns", f"{arm}_elapsed"]
    fields += ["probe_score", "trufor_score", "trufor_iou_bbox",
               "pim_iou_bbox", "pim_high_fraction"]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in fields})

    m = summary["metrics"]
    lines = ["# 200 图三组 Agent 基线", "",
             "| 指标 | 自主快判 | 自主深判 | 固定三专家深判 |",
             "|---|---:|---:|---:|"]
    n = m["fast"]["n"]
    edited_n = m["fast"]["edited_n"]
    unedited_n = m["fast"]["unedited_n"]
    for key, label in (
        ("correct", f"总体判对 /{n}"),
        ("accuracy_with_abstain_denominator", "准确率（弃权计分母）"),
        ("abstain", "弃权"),
        ("real_false_positive", f"真图误报 /{m['fast']['real_n']}"),
        ("fake_detected", f"Fake 检出 /{m['fast']['fake_n']}"),
        ("generated_only_fake", f"纯生成检出 /{m['fast']['generated_only_n']}"),
        ("edited_real_base_fake", f"真实底图编辑检出 /{m['fast']['edited_real_base_n']}"),
        ("generated_edited_fake", f"生成底图再编辑检出 /{m['fast']['generated_edited_n']}"),
        ("local_tampered", f"局部 Tampered /{edited_n}"),
        ("local_abstain", f"局部弃权 /{edited_n}"),
        ("local_false_positive", f"局部误报 /{unedited_n}"),
        ("local_iou_bbox_mean", "局部 IoU（bbox）"),
        ("calls_total", "专家调用"),
        ("calls_mean", "场均调用"),
        ("one_call_correct", "一次调用判对"),
        ("model_turns_mean", "模型轮次均值"),
        ("expert_inference_s_total", "专家推理耗时 s"),
        ("elapsed_s_total", "端到端耗时 s"),
    ):
        values = []
        for arm in ARMS:
            value = m[arm].get(key)
            values.append("—" if value is None else
                          (f"{value:.3f}" if isinstance(value, float) else str(value)))
        lines.append(f"| {label} | " + " | ".join(values) + " |")
    lines += ["", "## 五数据集", "",
              "| 数据集 | 快判 对/弃 | 自主深判 对/弃 | 固定深判 对/弃 |",
              "|---|---|---|---|"]
    for dataset in DATASETS:
        d = summary["per_dataset"][dataset]
        lines.append(
            f"| {dataset} | {d['fast']['correct']}/{d['fast']['abstain']} | "
            f"{d['auto_deep']['correct']}/{d['auto_deep']['abstain']} | "
            f"{d['fixed_deep']['correct']}/{d['fixed_deep']['abstain']} |")
    lines += ["", "## 关键对照", "",
              f"- 快判相对自主深判少调用 "
              f"{summary['focus']['calls_saved_fast_vs_auto_deep']} 次，"
              f"相对固定深判少调用 "
              f"{summary['focus']['calls_saved_fast_vs_fixed_deep']} 次。",
              f"- 固定深判相对自主深判挽回局部漏检 "
              f"{summary['focus']['fixed_local_recovery_vs_auto_deep']} 张，"
              f"新增局部误报 "
              f"{summary['focus']['fixed_local_added_fp_vs_auto_deep']} 张。",
              "", "## 单专家", "",
              f"- PROBE ≥0.5：纯生成 {summary['experts']['probe_pure_generated_fake']}"
              f"/{summary['experts']['probe_pure_generated_n']}，真实底图编辑 "
              f"{summary['experts']['probe_real_base_edited_fake']}"
              f"/{summary['experts']['probe_real_base_edited_n']}，真图误报 "
              f"{summary['experts']['probe_real_false_positive']}"
              f"/{summary['experts']['probe_real_n']}。",
              f"- TruFor：score≥0.5 {summary['experts']['trufor_score_hits']}"
              f"/{summary['experts']['trufor_edited_n']}，map IoU≥0.1 "
              f"{summary['experts']['trufor_map_hits']}"
              f"/{summary['experts']['trufor_edited_n']}，IoU "
              f"{summary['experts']['trufor_iou_bbox_mean']}，未编辑 score 误报 "
              f"{summary['experts']['trufor_unedited_score_fp']}"
              f"/{summary['experts']['trufor_unedited_n']}。",
              f"- PIM：map IoU≥0.1 {summary['experts']['pim_map_hits']}"
              f"/{summary['experts']['pim_edited_n']}，IoU "
              f"{summary['experts']['pim_iou_bbox_mean']}，未编辑高响应面积均值 "
              f"{summary['experts']['pim_unedited_high_fraction']['mean']}。",
              "", "## AutoSplice 错因归因", ""]
    for arm in ("auto_deep", "fixed_deep"):
        counts = attribution[arm]["counts"]
        lines.append(f"- {ARM_LABELS[arm]}：" + "，".join(
            f"{key} {counts.get(key, 0)}" for key in
            ("correct", "expert_missed", "agent_did_not_call",
             "model_did_not_adopt")))
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "summary": summary["metrics"],
                      "experts": summary["experts"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
