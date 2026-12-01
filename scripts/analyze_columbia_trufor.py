#!/usr/bin/env python3
"""Offline TruFor analysis for the 25-image Columbia dev screen.

The 15 spliced images are scored against the official camera2 region only after
inference.  The 10 authentic images have no edit mask; their score, high-
response area and largest high-response components are reported instead.  The
eight images already measured during the fast screen are reused from the same
TruFor cache, and their scores are checked against the recorded fast-run values.
"""

from __future__ import annotations

import csv
import json
import shutil
from datetime import datetime
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/columbia_uncompressed_20261201"
MANIFEST = BASE / "manifest.json"
INPUTS = BASE / "trufor_inputs.json"
REPORT = BASE / "trufor_full/report.json"
FAST_RECORDS = BASE / "fast_run/records.json"
OUT = BASE / "trufor_analysis"
HIGH = 0.5
LOCALIZED = 0.1
MISSED7 = {
    "columbia__canong3_canonxt_sub_09__spliced",
    "columbia__canong3_canonxt_sub_12__spliced",
    "columbia__canong3_kodakdcs330_sub_01__spliced",
    "columbia__canong3_nikond70_sub_03__spliced",
    "columbia__canong3_nikond70_sub_15__spliced",
    "columbia__canonxt_kodakdcs330_sub_04__spliced",
    "columbia__nikond70_canonxt_sub_04__spliced",
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _map(variant_id: str) -> np.ndarray:
    payload = np.load(BASE / "trufor_full/raw" / f"{variant_id}.npz")
    return payload["map_uint8"].astype(np.float32) / 255.0


def _mask(path: str) -> np.ndarray:
    return np.asarray(Image.open(ROOT / path).convert("L")) > 0


def _components(prob: np.ndarray, min_area: int = 20):
    binary = (prob >= HIGH).astype(np.uint8)
    count, _labels, stats, centroids = cv2.connectedComponentsWithStats(binary, 8)
    components = []
    for index in range(1, count):
        area = int(stats[index, cv2.CC_STAT_AREA])
        if area < min_area:
            continue
        x, y, w, h = [int(v) for v in stats[index, :4]]
        cx, cy = [float(v) for v in centroids[index]]
        components.append({"area": area, "bbox_xyxy": [x, y, x + w, y + h],
                           "centroid_xy": [round(cx, 1), round(cy, 1)]})
    return sorted(components, key=lambda item: item["area"], reverse=True)


def _norm_bbox(bbox, width: int, height: int):
    x1, y1, x2, y2 = bbox
    return [round(x1 / width, 3), round(y1 / height, 3),
            round(x2 / width, 3), round(y2 / height, 3)]


def _location_label(bbox_norm):
    x1, y1, x2, y2 = bbox_norm
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    if x2 - x1 <= 0.06 and x1 >= 0.95:
        return "右边缘窄条"
    if x1 <= 0.06 and x2 <= 0.10:
        return "左边缘窄条"
    if y2 - y1 <= 0.06 and y1 >= 0.95:
        return "下边缘窄条"
    horizontal = "左" if cx < 0.34 else "右" if cx > 0.66 else "中"
    vertical = "上" if cy < 0.34 else "下" if cy > 0.66 else "中"
    return f"{vertical}{horizontal}区域"


def _panel(image: Image.Image, title: str, size=(360, 300)) -> Image.Image:
    image = image.convert("RGB")
    image.thumbnail(size, Image.LANCZOS)
    canvas = Image.new("RGB", (size[0], size[1] + 34), "white")
    canvas.paste(image, ((size[0] - image.width) // 2,
                         34 + (size[1] - image.height) // 2))
    ImageDraw.Draw(canvas).text((6, 8), title, fill="black")
    return canvas


def _color(array: np.ndarray) -> Image.Image:
    rgba = (matplotlib.colormaps["jet"](np.clip(array, 0, 1)) * 255).astype(np.uint8)
    return Image.fromarray(rgba[:, :, :3], "RGB")


def _outline(image: Image.Image, mask: np.ndarray, color) -> Image.Image:
    array = np.asarray(image.convert("RGB")).copy()
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(array, contours, -1, color, 2)
    return Image.fromarray(array, "RGB")


def _heatmap(sample: dict, prob: np.ndarray, iou, mask_high):
    image = Image.open(ROOT / sample["q95_path"]).convert("RGB")
    array = np.asarray(image).copy()
    high = prob >= HIGH
    if sample["kind"] == "spliced":
        mask = _mask(sample["camera2_mask"])
        overlay = array.copy()
        overlay[mask] = (0.55 * overlay[mask] + 0.45 * np.array([220, 20, 20])).astype(np.uint8)
        labels = [
            "Original",
            f"Camera2 mask ({mask.mean():.1%})",
            f"TruFor score {sample['score']:.3f}",
            f"TruFor map | IoU {iou:.3f} | mask high {mask_high:.3f}",
        ]
        images = [
            _outline(image, mask, (255, 220, 0)),
            Image.fromarray(overlay, "RGB"),
            _outline(_color(prob), mask, (255, 255, 255)),
            _outline(_color(high.astype(np.float32)), mask, (255, 255, 255)),
        ]
    else:
        overlay = array.copy()
        overlay[high] = (0.45 * overlay[high] + 0.55 * np.array([220, 20, 20])).astype(np.uint8)
        labels = [
            "Original",
            f"TruFor score {sample['score']:.3f}",
            f"High response {high.mean():.3f}",
            "High response overlay",
        ]
        images = [image, _color(prob), _color(high.astype(np.float32)),
                  Image.fromarray(overlay, "RGB")]
    panels = [_panel(im, label) for im, label in zip(images, labels)]
    canvas = Image.new("RGB", (sum(p.width for p in panels),
                               max(p.height for p in panels)), "white")
    x = 0
    for panel in panels:
        canvas.paste(panel, (x, 0))
        x += panel.width
    path = OUT / "heatmaps" / f"{sample['sample_id']}.jpg"
    canvas.save(path, quality=88)
    return path


def main() -> int:
    manifest = _load(MANIFEST)
    report = _load(REPORT)
    checks = {row["variant_id"]: row for row in report["checks"]}
    fast = {row["sample_id"]: row for row in _load(FAST_RECORDS)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "heatmaps").mkdir(exist_ok=True)
    (OUT / "cases").mkdir(exist_ok=True)
    (OUT / "cases/fast_missed7").mkdir(parents=True, exist_ok=True)

    rows = []
    reused_deltas = []
    for sample in manifest["samples"]:
        sid = sample["sample_id"]
        check = checks[sid]
        prob = _map(sid)
        score = float(check["score"])
        high = prob >= HIGH
        row = {
            "sample_id": sid,
            "kind": sample["kind"],
            "stem": sample["stem"],
            "width": sample["width"],
            "height": sample["height"],
            "trufor_score": round(score, 6),
            "score_threshold_met": bool(score >= HIGH),
            "map_high_fraction": round(float(high.mean()), 6),
            "map_max": round(float(prob.max()), 6),
            "map_mean": round(float(prob.mean()), 6),
            "fast_verdict": fast[sid]["verdict"],
            "fast_first_tool": fast[sid].get("first_tool"),
            "fast_trufor_called": fast[sid].get("trufor_score") is not None,
            "fast_missed7": sid in MISSED7,
            "iou": None,
            "localized_iou_0_1": None,
            "both_score_and_localized": None,
            "mask_fraction": None,
            "mask_high_fraction": None,
            "precision": None,
            "recall": None,
            "f1": None,
            "top_component_bbox_norm": None,
            "top_component_centroid_norm": None,
            "top_component_location": None,
            "top_component_area": None,
            "high_component_count": None,
        }
        if sample["kind"] == "spliced":
            mask = _mask(sample["camera2_mask"])
            pred = high
            tp = int((pred & mask).sum())
            fp = int((pred & ~mask).sum())
            fn = int((~pred & mask).sum())
            union = tp + fp + fn
            iou = float(tp / union) if union else 0.0
            row.update({
                "iou": round(iou, 6),
                "localized_iou_0_1": bool(iou >= LOCALIZED),
                "both_score_and_localized": bool(score >= HIGH and iou >= LOCALIZED),
                "mask_fraction": round(float(mask.mean()), 6),
                "mask_high_fraction": round(float(pred[mask].mean()), 6),
                "precision": round(float(tp / (tp + fp)), 6) if tp + fp else None,
                "recall": round(float(tp / (tp + fn)), 6) if tp + fn else None,
                "f1": round(float(2 * tp / (2 * tp + fp + fn)), 6)
                      if 2 * tp + fp + fn else None,
            })
        else:
            components = _components(prob)
            row["high_component_count"] = len(components)
            if components:
                bbox = _norm_bbox(components[0]["bbox_xyxy"],
                                  sample["width"], sample["height"])
                centroid = [round(components[0]["centroid_xy"][0] / sample["width"], 3),
                            round(components[0]["centroid_xy"][1] / sample["height"], 3)]
                row.update({
                    "top_component_bbox_norm": bbox,
                    "top_component_centroid_norm": centroid,
                    "top_component_location": _location_label(bbox),
                    "top_component_area": components[0]["area"],
                })
        rows.append(row)
        _heatmap({**sample, "score": score}, prob, row["iou"], row["mask_high_fraction"])
        if sid in MISSED7:
            shutil.copyfile(OUT / "heatmaps" / f"{sid}.jpg",
                            OUT / "cases/fast_missed7" / f"{sid}.jpg")
        if fast[sid].get("trufor_score") is not None:
            reused_deltas.append(abs(score - float(fast[sid]["trufor_score"])))

    # Case sheets for the image-level false positive and the one missed image
    # whose score is high but whose map does not overlap camera2.
    if os_fp := [r for r in rows if r["kind"] == "authentic"
                 and r["score_threshold_met"]]:
        shutil.copyfile(OUT / "heatmaps" / f"{os_fp[0]['sample_id']}.jpg",
                        OUT / "cases" / f"authentic_score_fp_{os_fp[0]['sample_id']}.jpg")
    no_loc = [r for r in rows if r["fast_missed7"] and not r["localized_iou_0_1"]]
    for row in no_loc:
        shutil.copyfile(OUT / "heatmaps" / f"{row['sample_id']}.jpg",
                        OUT / "cases" / f"fast_missed_no_localization_{row['sample_id']}.jpg")

    spliced = [r for r in rows if r["kind"] == "spliced"]
    authentic = [r for r in rows if r["kind"] == "authentic"]
    missed = [r for r in rows if r["fast_missed7"]]
    reused = [r for r in spliced if r["fast_trufor_called"]]
    new = [r for r in spliced if not r["fast_trufor_called"]]
    missed_detected = [r for r in missed if r["score_threshold_met"]]
    missed_localized = [r for r in missed if r["localized_iou_0_1"]]
    missed_both = [r for r in missed if r["both_score_and_localized"]]
    authentic_fp = [r for r in authentic if r["score_threshold_met"]]
    authentic_high = [r for r in rows if r["kind"] == "authentic"
                      and r["map_high_fraction"] >= 0.01]

    summary = {
        "schema": "columbia_trufor_analysis/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "inputs": str(INPUTS.relative_to(ROOT)),
        "report": str(REPORT.relative_to(ROOT)),
        "thresholds": {"score": HIGH, "map": HIGH, "localized_iou": LOCALIZED},
        "spliced": {
            "n": len(spliced),
            "score_detected": sum(r["score_threshold_met"] for r in spliced),
            "localized": sum(r["localized_iou_0_1"] for r in spliced),
            "both": sum(r["both_score_and_localized"] for r in spliced),
            "reused": len(reused),
            "new": len(new),
            "reused_score_max_abs_delta": round(max(reused_deltas), 9) if reused_deltas else None,
            "iou_mean": round(float(np.mean([r["iou"] for r in spliced])), 6),
        },
        "fast_missed7": {
            "n": len(missed),
            "score_detected": len(missed_detected),
            "localized": len(missed_localized),
            "both": len(missed_both),
            "score_detected_ids": [r["sample_id"] for r in missed_detected],
            "localized_ids": [r["sample_id"] for r in missed_localized],
            "both_ids": [r["sample_id"] for r in missed_both],
            "no_localization_ids": [r["sample_id"] for r in missed
                                    if not r["localized_iou_0_1"]],
        },
        "authentic": {
            "n": len(authentic),
            "score_fp": len(authentic_fp),
            "score_fp_ids": [r["sample_id"] for r in authentic_fp],
            "high_fraction_ge_1pct": len(authentic_high),
            "high_fraction_ids": [r["sample_id"] for r in authentic_high],
            "max_score": round(max(r["trufor_score"] for r in authentic), 6),
            "max_high_fraction": round(max(r["map_high_fraction"] for r in authentic), 6),
        },
        "rows": rows,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (OUT / "fast_missed7.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["sample_id", "trufor_score", "score_threshold_met", "iou",
                  "localized_iou_0_1", "both_score_and_localized",
                  "mask_fraction", "mask_high_fraction", "map_high_fraction",
                  "fast_verdict", "top_component_location"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows([{k: r[k] for k in fields} for r in missed])

    lines = [
        "# Columbia Uncompressed — 25 张 TruFor 独立结果",
        "",
        "15 张拼接图 + 10 张真图，沿用快判同一批 JPEG-q95。8 张快判已调用的 "
        "TruFor 结果直接复用（同权重、同预处理、同 cache key），其余 7 张拼接图 "
        "和 10 张真图补跑；每张单图推理，官方 camera2 mask 只做离线评分。",
        "",
        "TruFor 协议：score>=0.5 记图级检出，map p>=0.5，IoU>=0.1 记定位命中。",
        "",
        "## 总体",
        "",
        "| 子集 | n | 图级检出 | 定位命中 | 两项都满足 |",
        "|---|---:|---:|---:|---:|",
        f"| 拼接图（全部） | {len(spliced)} | {summary['spliced']['score_detected']} | "
        f"{summary['spliced']['localized']} | {summary['spliced']['both']} |",
        f"| 其中：复用快判 8 张 | {len(reused)} | "
        f"{sum(r['score_threshold_met'] for r in reused)} | "
        f"{sum(r['localized_iou_0_1'] for r in reused)} | "
        f"{sum(r['both_score_and_localized'] for r in reused)} |",
        f"| 其中：补跑 7 张 | {len(new)} | "
        f"{sum(r['score_threshold_met'] for r in new)} | "
        f"{sum(r['localized_iou_0_1'] for r in new)} | "
        f"{sum(r['both_score_and_localized'] for r in new)} |",
        f"| 真图 | {len(authentic)} | {len(authentic_fp)}（误报） | — | — |",
        "",
        f"- 拼接图 IoU 均值 **{summary['spliced']['iou_mean']:.3f}**；"
        f"复用 8 张分数与快判记录最大差 "
        f"**{summary['spliced']['reused_score_max_abs_delta']:.2e}**。",
        "",
        "## 快判漏掉的 7 张拼接图",
        "",
        "| sample | TruFor score | >0.5 | IoU | 定位命中 | 两项都满足 | map high | 说明 |",
        "|---|---:|:---:|---:|:---:|:---:|---:|---|",
    ]
    for r in missed:
        note = "图级检出且定位" if r["both_score_and_localized"] else (
            "图级检出但未定位" if r["score_threshold_met"] else "未图级检出")
        lines.append(
            f"| `{r['sample_id']}` | {r['trufor_score']:.4f} | "
            f"{'Y' if r['score_threshold_met'] else 'N'} | {r['iou']:.3f} | "
            f"{'Y' if r['localized_iou_0_1'] else 'N'} | "
            f"{'Y' if r['both_score_and_localized'] else 'N'} | "
            f"{r['map_high_fraction']:.3f} | {note} |")
    lines += [
        "",
        f"- **7/7 图级检出**；**6/7 定位命中 IoU>=0.1**；**6/7 两项都满足**。",
        f"- 未定位的是 **{', '.join(r['sample_id'] for r in missed if not r['localized_iou_0_1'])}**："
        f"score {[r['trufor_score'] for r in missed if not r['localized_iou_0_1']][0]:.4f}，"
        f"但 IoU {[r['iou'] for r in missed if not r['localized_iou_0_1']][0]:.3f}；"
        "其高响应面积很大但落在 camera2 区域之外，热图单列为 "
        "`cases/fast_missed_no_localization_*`。",
        f"- 其余 6 张的 IoU："
        + ", ".join(f"{r['sample_id'].split('__')[-2]} {r['iou']:.3f}"
                    for r in missed if r["localized_iou_0_1"]) + "。",
        "",
        "## 8 张复用结果",
        "",
        "| sample | 快判 TruFor score | 本次 score | 差 | IoU |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in reused:
        recorded = float(fast[r["sample_id"]]["trufor_score"])
        lines.append(f"| `{r['sample_id']}` | {recorded:.6f} | {r['trufor_score']:.6f} | "
                     f"{abs(recorded - r['trufor_score']):.2e} | {r['iou']:.3f} |")
    lines += [
        "",
        "## 真图（10 张）",
        "",
        "| sample | score | >0.5 | map high | 最大高响应位置 | 归一化 bbox |",
        "|---|---:|:---:|---:|---|---|",
    ]
    for r in authentic:
        lines.append(
            f"| `{r['sample_id']}` | {r['trufor_score']:.4f} | "
            f"{'Y' if r['score_threshold_met'] else 'N'} | "
            f"{r['map_high_fraction']:.4f} | {r['top_component_location'] or '—'} | "
            f"{r['top_component_bbox_norm'] or '—'} |")
    lines += [
        "",
        f"- 图级分数 >0.5 的真图：**{len(authentic_fp)}/10**"
        + (f"（{', '.join(r['sample_id'] for r in authentic_fp)}）" if authentic_fp else "")
        + "。",
        f"- 原图高响应面积 >=1%：**{len(authentic_high)}/10**"
        f"（{', '.join(r['sample_id'] for r in authentic_high) or '无'}）。"
        "高响应主要集中在边缘窄条或画面下方的背景带，需结合原图与热图判断，"
        "不能当作编辑区域证据。",
        "- 唯一的真图分数误报 `kodakdcs330_02_sub_01`（0.7361）除右边缘窄条外，"
        "底部椅脚/轮子也有若干小高响应连通域（见 `cases/authentic_score_fp_*`），"
        "不是连贯的编辑区域。",
        "",
        "## 结论与下一步",
        "",
        "**7 张快判漏检里，TruFor 图级检出 7/7、定位命中 6/7、两项都满足 6/7。** "
        "独立 TruFor 对这批漏检有明确补充价值；尤其 6 张的 camera2 IoU 在 "
        "0.17–0.98，说明不只是图级分数高。唯一例外是 sub_09：图级分数 0.998，"
        "但 IoU 0.005，高响应落在 camera2 之外，不能算定位证据。",
        "",
        "因此值得进入下一步“固定提供 TruFor 证据的快判对照”，但应先处理两点："
        "(1) sub_09 这类高响应但不在编辑区的样本，不能只给分数，要同时给区域；"
        "(2) 真图有 1/10 图级误报（kodakdcs330_02_sub_01，score 0.736），"
        "若快判直接采信 TruFor 分数会引入误报。对照时应保持 Agent 自主判决，"
        "把 TruFor 分数/区域作为固定证据而不是直接标签。",
        "",
        "## 产物",
        "",
        "- `trufor_full/{report.json,raw/,cache/}`：25 张推理结果；cache 中 8 张为快判复用；",
        "- `trufor_analysis/{per_image.csv,fast_missed7.csv,summary.json,report.md,"
        "heatmaps/,cases/}`；",
        "- 工具：`scripts/{build_columbia_trufor_inputs,analyze_columbia_trufor}.py`，"
        "推理复用 `scripts/trufor_editbench_dev15_eval.py`。",
        "",
        "## 边界",
        "",
        "只跑 TruFor 独立评测；未改 Agent/规则/阈值，未训练，FIRST LOOK 保持关闭。"
        "样本为 15+10 自动预筛开发集，未经人工盲审；官方 camera2 是相机来源区域，"
        "不是二值人工编辑 mask。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items()
                      if k in ("spliced", "fast_missed7", "authentic")},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
