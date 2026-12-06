#!/usr/bin/env python3
"""Compare autonomous and fixed three-expert arms on the 60-image baseline.

Autonomous records are the §14.84 runs.  Fixed records were produced by
run_five_dataset_fixed60.py (PROBE -> TruFor -> PIM once each, then the same
Base Qwen in fast or deep format).  All localization and mask checks are
offline.
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from analyze_five_dataset_baseline60 import localization  # noqa: E402

OUT = ROOT / "sft_data/five_dataset_baseline60_20261206"
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_arm(prefix: str):
    rows = {}
    for batch in ("1", "2"):
        for record in load(OUT / f"batch{batch}" / prefix / "records.json"):
            rows[record["sample_id"]] = record
    return rows


def metrics(rows, side: str, deep: bool):
    n = len(rows)
    correct = sum(r[side]["verdict"] == r["label"] for r in rows)
    abstain = sum(r[side]["verdict"] == "Uncertain" for r in rows)
    real = [r for r in rows if r["class"] == "authentic"]
    real_fp = sum(r[side]["verdict"] == "Fake" for r in real)
    calls = [int(r[side]["expert_calls"] or 0) for r in rows]
    times = [float(r[side]["elapsed_s"]) for r in rows]
    one_call = sum(
        int(r[side]["expert_calls"] or 0) == 1
        and r[side]["verdict"] == r["label"] for r in rows)
    out = {
        "n": n, "correct": correct, "abstain": abstain,
        "real_n": len(real), "real_fp": real_fp,
        "calls_total": sum(calls), "calls_mean": round(statistics.mean(calls), 2),
        "elapsed_s_total": round(sum(times), 1),
        "elapsed_s_mean": round(statistics.mean(times), 2),
        "one_call_correct": one_call,
    }
    if deep:
        whole = sum(r[side]["whole"] == r["whole_truth"]
                    for r in rows)
        edited = [r for r in rows if r["class"] == "edited"]
        local_t = sum(r[side]["local"] == "Tampered"
                      for r in edited)
        not_edited = [r for r in rows if r["local_truth"] == "Not tampered"]
        local_fp = sum(r[side]["local"] == "Tampered"
                       for r in not_edited)
        ious = [r[side]["iou"] for r in edited if r[side]["iou"] is not None]
        out.update({
            "whole_correct": whole,
            "edited_n": len(edited), "local_tampered": local_t,
            "not_edited_n": len(not_edited), "local_fp": local_fp,
            "iou_mean": round(statistics.mean(ious), 3) if ious else None,
            "iou_n": len(ious),
        })
    return out


def _bbox_iou(a, b):
    ay0, ax0, ay1, ax1 = a
    by0, bx0, by1, bx1 = b
    inter = max(0, min(ay1, by1) - max(ay0, by0)) * max(
        0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _mask_bbox(mask_path):
    import cv2
    mask = cv2.imread(str(ROOT / mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return None
    truth = mask > 0
    ys, xs = np.where(truth)
    if not ys.size:
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], int(truth.sum())


def _candidate_hit(trace_path: Path, source: str, image_path: str, mask_path):
    trace = load(trace_path)
    token = next((t for t in trace.get("evidence_chain") or []
                  if str(t.get("source") or t.get("call_id") or "").startswith(source)), None)
    if token is None:
        return {"iou": 0.0, "coverage": 0.0, "candidates": 0}
    with Image.open(ROOT / image_path) as image:
        width, height = image.size
    mb = _mask_bbox(mask_path)
    if mb is None:
        return {"iou": 0.0, "coverage": 0.0, "candidates": 0}
    mask_bbox, mask_area = mb
    best_iou = 0.0
    best_cov = 0.0
    regions = token.get("candidate_regions") or []
    for item in regions:
        bbox = item.get("bbox_normalized_1000") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [int(round(float(v))) for v in bbox]
        y0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        x0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        y1 = max(y0 + 1, min(height, int(round(y1 / 1000 * height))))
        x1 = max(x0 + 1, min(width, int(round(x1 / 1000 * width))))
        inter = max(0, min(y1, mask_bbox[3]) - max(y0, mask_bbox[1])) * max(
            0, min(x1, mask_bbox[2]) - max(x0, mask_bbox[0]))
        best_iou = max(best_iou, _bbox_iou(
            [y0, x0, y1, x1],
            [mask_bbox[1], mask_bbox[0], mask_bbox[3], mask_bbox[2]]))
        best_cov = max(best_cov, inter / mask_area if mask_area else 0.0)
    return {"iou": round(best_iou, 4), "coverage": round(best_cov, 4),
            "candidates": len(regions)}


def _hit(info):
    return info["iou"] >= 0.10 or info["coverage"] >= 0.25


def main() -> int:
    samples = load(OUT / "samples_60.json")["samples"]
    auto_fast = load_arm("fast")
    fixed_fast = load_arm("fixed_fast")
    auto_deep = load_arm("deep")
    fixed_deep = load_arm("fixed_deep")
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        if sid not in auto_fast or sid not in fixed_fast or sid not in auto_deep or sid not in fixed_deep:
            raise SystemExit(f"missing arm record: {sid}")
        row = {**sample}
        row["whole_truth"] = sample["whole_image_generation"]
        row["local_truth"] = sample["local_manipulation"]
        for key, rec in (("auto_fast", auto_fast[sid]),
                         ("fixed_fast", fixed_fast[sid]),
                         ("auto_deep", auto_deep[sid]),
                         ("fixed_deep", fixed_deep[sid])):
            trace_path = ROOT / rec["trace_path"]
            row[key] = {
                "verdict": rec["verdict"],
                "whole": rec.get("whole_image_generation"),
                "local": rec.get("local_manipulation"),
                "calls": rec.get("executed_order") or [],
                "expert_calls": rec.get("expert_calls"),
                "elapsed_s": rec.get("elapsed_s"),
                "trace_path": rec["trace_path"],
                "synthesis": rec.get("synthesis"),
                "iou": localization(trace_path, rec["path"], rec.get("mask_path")),
            }
        rows.append(row)
    comp = OUT / "comparison_fixed"
    comp.mkdir(exist_ok=True)
    summary = {}
    for side in ("auto_fast", "fixed_fast", "auto_deep", "fixed_deep"):
        deep = side.endswith("deep")
        summary[side] = {
            "all": metrics(rows, side, deep),
            "per_dataset": {
                dataset: metrics([r for r in rows if r["dataset"] == dataset],
                                 side, deep)
                for dataset in DATASETS
            },
        }
    (comp / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    changes = {}
    for fam, auto, fixed in (("fast", "auto_fast", "fixed_fast"),
                             ("deep", "auto_deep", "fixed_deep")):
        changes[f"{fam}_fixed_recovered"] = [
            r["sample_id"] for r in rows
            if r[auto]["verdict"] != r["label"] and r[fixed]["verdict"] == r["label"]]
        changes[f"{fam}_fixed_new_error"] = [
            r["sample_id"] for r in rows
            if r[auto]["verdict"] == r["label"] and r[fixed]["verdict"] != r["label"]]
        changes[f"{fam}_auto_fewer_calls_correct"] = [
            r["sample_id"] for r in rows
            if r[auto]["verdict"] == r["label"] and r[fixed]["verdict"] == r["label"]
            and int(r[auto]["expert_calls"] or 0) < int(r[fixed]["expert_calls"] or 0)]
    changes["deep_local_recovered"] = [
        r["sample_id"] for r in rows if r["class"] == "edited"
        and r["auto_deep"]["local"] != "Tampered"
        and r["fixed_deep"]["local"] == "Tampered"]
    changes["deep_local_lost"] = [
        r["sample_id"] for r in rows if r["class"] == "edited"
        and r["auto_deep"]["local"] == "Tampered"
        and r["fixed_deep"]["local"] != "Tampered"]
    changes["deep_local_fp_added"] = [
        r["sample_id"] for r in rows if r["local_truth"] == "Not tampered"
        and r["auto_deep"]["local"] != "Tampered"
        and r["fixed_deep"]["local"] == "Tampered"]
    changes["deep_local_fp_removed"] = [
        r["sample_id"] for r in rows if r["local_truth"] == "Not tampered"
        and r["auto_deep"]["local"] == "Tampered"
        and r["fixed_deep"]["local"] != "Tampered"]
    (comp / "changes.json").write_text(
        json.dumps(changes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    autosplice = []
    for r in rows:
        if r["dataset"] != "AutoSplice" or r["class"] != "edited":
            continue
        trace = ROOT / r["fixed_deep"]["trace_path"]
        trufor = _candidate_hit(trace, "trufor", r["path"], r["mask_path"])
        pim = _candidate_hit(trace, "pim", r["path"], r["mask_path"])
        hit = _hit(trufor) or _hit(pim)
        local = r["fixed_deep"]["local"]
        if local == "Tampered" and _hit(pim) and not _hit(trufor):
            category = "PIM 补上有用证据"
        elif local == "Tampered" and hit:
            category = "强证据被采纳"
        elif local == "Tampered":
            category = "热区未覆盖编辑区但模型仍判 Tampered（定位错误）"
        elif hit:
            category = "模型拿到有力证据仍排除"
        else:
            category = "专家热区未覆盖编辑区"
        autosplice.append({
            "sample_id": r["sample_id"],
            "auto_local": r["auto_deep"]["local"],
            "fixed_local": local,
            "auto_verdict": r["auto_deep"]["verdict"],
            "fixed_verdict": r["fixed_deep"]["verdict"],
            "fixed_iou": r["fixed_deep"]["iou"],
            "trufor": trufor, "pim": pim, "category": category,
        })
    (comp / "autosplice_edited.json").write_text(
        json.dumps(autosplice, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# §14.85 五数据集 60 图：自主 vs 固定三专家",
        "",
        "固定组由评测脚本执行 PROBE→TruFor→PIM 各一次；同一 Base Qwen 在"
        "快判或深判格式下结案。两种模式 FIRST LOOK=false；快判 LAST CHECK=false，"
        "深判 LAST CHECK=true、candidate_exclusion=on。数据、缓存、模型和"
        "解码与 §14.84 相同。",
        "",
        "## 总览",
        "",
        "| 指标 | 自主快判 | 固定快判 | 自主深判 | 固定深判 |",
        "|---|---:|---:|---:|---:|",
    ]
    keys = [("correct", "总体判对"), ("abstain", "弃权"),
            ("real_fp", "真图误报"), ("calls_total", "调用总数"),
            ("calls_mean", "调用均值"), ("elapsed_s_total", "总耗时"),
            ("elapsed_s_mean", "平均耗时"), ("one_call_correct", "一次调用判对")]
    for key, label in keys:
        vals = [summary[s]["all"][key] for s in
                ("auto_fast", "fixed_fast", "auto_deep", "fixed_deep")]
        lines.append(f"| {label} | {vals[0]} | {vals[1]} | {vals[2]} | {vals[3]} |")
    lines += ["", "## 分数据集", "",
              "| 数据集 | 指标 | 自主快判 | 固定快判 | 自主深判 | 固定深判 |",
              "|---|---|---:|---:|---:|---:|"]
    for dataset in DATASETS:
        for key, label in (("correct", "总体判对"), ("abstain", "弃权"),
                           ("real_fp", "真图误报"),
                           ("calls_total", "调用总数"),
                           ("elapsed_s_total", "总耗时")):
            vals = [summary[s]["per_dataset"][dataset][key] for s in
                    ("auto_fast", "fixed_fast", "auto_deep", "fixed_deep")]
            lines.append(f"| {dataset} | {label} | {vals[0]} | {vals[1]} | "
                         f"{vals[2]} | {vals[3]} |")
    lines += ["", "## 深判整图与局部", "",
              "| 数据集 | 指标 | 自主深判 | 固定深判 |",
              "|---|---|---:|---:|"]
    for dataset in DATASETS:
        for key, label in (("whole_correct", "整图来源判对"),
                           ("local_tampered", "编辑局部 Tampered"),
                           ("local_fp", "未编辑局部误报"),
                           ("iou_mean", "定位 IoU")):
            vals = [summary[s]["per_dataset"][dataset][key] for s in
                    ("auto_deep", "fixed_deep")]
            lines.append(f"| {dataset} | {label} | {vals[0]} | {vals[1]} |")
    lines += ["", "## 固定调用挽回 / 新增错误 / 自主少调仍判对", ""]
    for fam in ("fast", "deep"):
        lines.append(f"### {fam}")
        for key, label in ((f"{fam}_fixed_recovered", "固定挽回"),
                           (f"{fam}_fixed_new_error", "固定新增错误"),
                           (f"{fam}_auto_fewer_calls_correct", "自主少调仍判对")):
            lines.append(f"- {label}（{len(changes[key])}）：" +
                         (", ".join(f"`{x}`" for x in changes[key]) or "无"))
        lines.append("")
    lines += ["## AutoSplice 6 张编辑图", "",
              "| 样本 | 自主局部 | 固定局部 | TruFor IoU/覆盖 | PIM IoU/覆盖 | 分类 |",
              "|---|---|---|---|---|---|"]
    for item in autosplice:
        lines.append(
            f"| `{item['sample_id']}` | {item['auto_local']} | "
            f"{item['fixed_local']} | {item['trufor']['iou']:.3f}/"
            f"{item['trufor']['coverage']:.3f} | {item['pim']['iou']:.3f}/"
            f"{item['pim']['coverage']:.3f} | {item['category']} |")
    lines += ["", "## 轨迹", "",
              "- 自主：`batch{1,2}/{fast,deep}/traces/`",
              "- 固定：`batch{1,2}/fixed_{fast,deep}/traces/`",
              "- 逐图对照：`comparison_fixed/per_image.csv`、`per_image.json`",
              ""]
    (comp / "report.md").write_text("\n".join(lines), encoding="utf-8")

    per_image = []
    for r in rows:
        per_image.append({
            "sample_id": r["sample_id"], "dataset": r["dataset"],
            "class": r["class"], "label": r["label"],
            "whole_truth": r["whole_truth"], "local_truth": r["local_truth"],
            "auto_fast": r["auto_fast"], "fixed_fast": r["fixed_fast"],
            "auto_deep": r["auto_deep"], "fixed_deep": r["fixed_deep"],
        })
    (comp / "per_image.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    import csv
    fields = ["sample_id", "dataset", "class", "label", "whole_truth", "local_truth",
              "auto_fast_verdict", "fixed_fast_verdict", "auto_fast_calls",
              "fixed_fast_calls", "auto_fast_time", "fixed_fast_time",
              "auto_deep_verdict", "fixed_deep_verdict",
              "auto_deep_whole", "fixed_deep_whole",
              "auto_deep_local", "fixed_deep_local",
              "auto_deep_iou", "fixed_deep_iou",
              "auto_deep_calls", "fixed_deep_calls",
              "auto_deep_time", "fixed_deep_time"]
    with (comp / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({
                "sample_id": r["sample_id"], "dataset": r["dataset"],
                "class": r["class"], "label": r["label"],
                "whole_truth": r["whole_truth"], "local_truth": r["local_truth"],
                "auto_fast_verdict": r["auto_fast"]["verdict"],
                "fixed_fast_verdict": r["fixed_fast"]["verdict"],
                "auto_fast_calls": r["auto_fast"]["expert_calls"],
                "fixed_fast_calls": r["fixed_fast"]["expert_calls"],
                "auto_fast_time": r["auto_fast"]["elapsed_s"],
                "fixed_fast_time": r["fixed_fast"]["elapsed_s"],
                "auto_deep_verdict": r["auto_deep"]["verdict"],
                "fixed_deep_verdict": r["fixed_deep"]["verdict"],
                "auto_deep_whole": r["auto_deep"]["whole"],
                "fixed_deep_whole": r["fixed_deep"]["whole"],
                "auto_deep_local": r["auto_deep"]["local"],
                "fixed_deep_local": r["fixed_deep"]["local"],
                "auto_deep_iou": r["auto_deep"]["iou"],
                "fixed_deep_iou": r["fixed_deep"]["iou"],
                "auto_deep_calls": r["auto_deep"]["expert_calls"],
                "fixed_deep_calls": r["fixed_deep"]["expert_calls"],
                "auto_deep_time": r["auto_deep"]["elapsed_s"],
                "fixed_deep_time": r["fixed_deep"]["elapsed_s"],
            })
    print(json.dumps({"summary": {s: summary[s]["all"] for s in summary},
                      "changes": changes, "autosplice": autosplice},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
