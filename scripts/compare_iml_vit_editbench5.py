#!/usr/bin/env python3
"""Compare IML-ViT with existing TruFor results on the 5 EditBench pairs.

IML-ViT has no image-level score; the comparison therefore uses its map
(high-response fraction at p>=0.5) and, on edited images, IoU against the
official edit mask.  TruFor keeps its own score and map metrics.  Masks are
used only offline; the models see the JPEG images only.

Outputs:
  per_image.csv, comparison.json, report.md
  heatmaps/<pair>.jpg            7-panel original/edited/mask/TruFor/IML
  heatmaps/focus_pig.jpg         pig edit-region crop
  heatmaps/focus_triangle.jpg    triangle letter edit-region crop
  heatmaps/sawfish_watermark.jpg sawfish original watermark-region crop
"""

from __future__ import annotations

import csv
import json
import math
from datetime import datetime
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.cm as cm
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/root/autodl-tmp/innovation_project")
TRUFOR_ROOT = ROOT / "sft_data/editbench_verification_20261128"
TRUFOR_JSON = TRUFOR_ROOT / "analysis/trufor/trufor_analysis.json"
IML_ROOT = ROOT / "sft_data/editbench_iml_vit_20261201/iml_vit"
IML_JSON = IML_ROOT / "report.json"
OUT = ROOT / "sft_data/editbench_iml_vit_20261201/comparison"
PAIRS = ["eb_gen_029_pig", "eb_gen_025_dog", "eb_gen_015_sawfish",
         "eb_gen_064_triangle", "eb_gen_114_three"]
TRUFOR_HIGH = 0.5
IML_HIGH = 0.5
LOCALIZED_IOU = 0.1
# Watermark region from the earlier Agent review of the sawfish original:
# normalized [ymin, xmin, ymax, xmax] = [944, 851, 1000, 994].
WATERMARK_NORM = (944, 851, 1000, 994)


def _load_iml_checks() -> dict:
    payload = json.loads(IML_JSON.read_text(encoding="utf-8"))
    if not payload.get("ok"):
        raise SystemExit("IML-ViT report is not ok")
    return {row["variant_id"]: row for row in payload["checks"]}, payload


def _load_trufor() -> dict:
    payload = json.loads(TRUFOR_JSON.read_text(encoding="utf-8"))
    return {pair["pair_id"]: pair for pair in payload["pairs"]}, payload


def _iml_map(variant_id: str) -> np.ndarray:
    path = IML_ROOT / "raw" / f"{variant_id}.npz"
    array = np.load(path)["map_uint8"]
    return array.astype(np.float32) / 255.0


def _trufor_map(pair_id: str, variant: str) -> np.ndarray:
    """RGB heatmap in original-image coordinates, 1024x1024."""
    if variant == "edited":
        path = TRUFOR_ROOT / "analysis/trufor/trufor_maps" / \
            f"{pair_id}__edited__anomaly_clean.png"
        return np.asarray(Image.open(path).convert("RGB"))
    path = TRUFOR_ROOT / "analysis/trufor/trufor_maps" / \
        f"{pair_id}__original__anomaly_map.png"
    image = np.asarray(Image.open(path).convert("RGB"))
    # The original map PNG carries title/colourbar; the content area is the
    # top-left 1024x1024 after a 38-pixel title strip.  It was verified by
    # row/column runs when building this comparison.
    return image[38:38 + 1024, 0:1024]


def _iml_mask_high(pair_id: str) -> float:
    array = _iml_map(f"{pair_id}__edited")
    mask = np.asarray(Image.open(
        TRUFOR_ROOT / "analysis/trufor/inputs" / f"{pair_id}__mask.png"
    ).convert("L")) > 0
    return float((array[mask] >= IML_HIGH).mean()) if mask.any() else 0.0


def _colormap(array: np.ndarray) -> Image.Image:
    array = np.clip(array, 0.0, 1.0)
    rgba = (matplotlib.colormaps["jet"](array) * 255).astype(np.uint8)
    return Image.fromarray(rgba[:, :, :3], "RGB")


def _mask_overlay(image: Image.Image, mask_path: Path) -> Image.Image:
    base = np.asarray(image.convert("RGB")).copy()
    mask = np.asarray(Image.open(mask_path).convert("L")) > 0
    if mask.shape != base.shape[:2]:
        mask = cv2.resize(mask.astype(np.uint8), (base.shape[1], base.shape[0]),
                          interpolation=cv2.INTER_NEAREST) > 0
    overlay = base.copy()
    overlay[mask] = (0.55 * overlay[mask] + 0.45 * np.array([220, 20, 20])).astype(np.uint8)
    return Image.fromarray(overlay, "RGB")


def _panel(image: Image.Image, title: str, size: int = 420) -> Image.Image:
    image = image.convert("RGB").resize((size, size), Image.LANCZOS)
    canvas = Image.new("RGB", (size, size + 32), "white")
    canvas.paste(image, (0, 32))
    draw = ImageDraw.Draw(canvas)
    draw.text((6, 8), title, fill="black")
    return canvas


def _save_pair_panel(pair_id: str, tf: dict, iml: dict) -> None:
    original = Image.open(TRUFOR_ROOT / tf["original_jpeg"]).convert("RGB")
    edited = Image.open(TRUFOR_ROOT / tf["edited_jpeg"]).convert("RGB")
    mask_path = TRUFOR_ROOT / tf["mask_png"]
    labels = [
        "Original",
        "Edited",
        "Mask (offline only)",
        f"TruFor orig high {tf['original']['high_fraction']:.3f}",
        f"IML orig high {iml['original']['map_high_fraction']:.3f}",
        f"TruFor edit IoU {tf['edited']['iou']:.3f}",
        f"IML edit IoU {iml['edited']['iou']:.3f}",
    ]
    images = [
        original, edited, _mask_overlay(edited, mask_path),
        Image.fromarray(_trufor_map(pair_id, "original"), "RGB"),
        _colormap(_iml_map(f"{pair_id}__original")),
        Image.fromarray(_trufor_map(pair_id, "edited"), "RGB"),
        _colormap(_iml_map(f"{pair_id}__edited")),
    ]
    panels = [_panel(image, label) for image, label in zip(images, labels)]
    width = sum(panel.width for panel in panels)
    height = max(panel.height for panel in panels)
    canvas = Image.new("RGB", (width, height), "white")
    x = 0
    for panel in panels:
        canvas.paste(panel, (x, 0))
        x += panel.width
    canvas.save(OUT / "heatmaps" / f"{pair_id}.jpg", quality=90)


def _crop_bbox(image: Image.Image, bbox, margin: int = 24) -> Image.Image:
    x0, y0, x1, y1 = bbox
    x0 = max(0, int(x0) - margin)
    y0 = max(0, int(y0) - margin)
    x1 = min(image.width, int(x1) + margin)
    y1 = min(image.height, int(y1) + margin)
    return image.crop((x0, y0, x1, y1))


def _save_focus(pair_id: str, tf: dict, iml_edit: dict) -> None:
    edited = Image.open(TRUFOR_ROOT / tf["edited_jpeg"]).convert("RGB")
    mask_path = TRUFOR_ROOT / tf["mask_png"]
    bbox = tf["verification"]["mask_bbox_xyxy"]
    crop = _crop_bbox(edited, bbox, margin=32)
    # Crop the map to the same original-image box.
    x0 = max(0, int(bbox[0]) - 32)
    y0 = max(0, int(bbox[1]) - 32)
    x1 = min(1024, int(bbox[2]) + 32)
    y1 = min(1024, int(bbox[3]) + 32)
    trufor = Image.fromarray(_trufor_map(pair_id, "edited"), "RGB").crop((x0, y0, x1, y1))
    iml = _colormap(_iml_map(f"{pair_id}__edited")).crop((x0, y0, x1, y1))
    panels = [
        _panel(crop, f"{pair_id} edit crop"),
        _panel(_crop_bbox(_mask_overlay(edited, mask_path), bbox, margin=32), "Mask"),
        _panel(trufor, f"TruFor IoU {tf['edited']['iou']:.3f}"),
        _panel(iml, f"IML IoU {iml_edit['iou']:.3f}"),
    ]
    width = sum(panel.width for panel in panels)
    height = max(panel.height for panel in panels)
    canvas = Image.new("RGB", (width, height), "white")
    x = 0
    for panel in panels:
        canvas.paste(panel, (x, 0))
        x += panel.width
    canvas.save(OUT / "heatmaps" / f"focus_{pair_id.split('_')[-1]}.jpg", quality=90)


def _save_watermark(tf: dict, iml_original: np.ndarray) -> None:
    original = Image.open(TRUFOR_ROOT / tf["original_jpeg"]).convert("RGB")
    y0n, x0n, y1n, x1n = WATERMARK_NORM
    x0, y0 = int(x0n / 1000 * 1024), int(y0n / 1000 * 1024)
    x1, y1 = int(x1n / 1000 * 1024), int(y1n / 1000 * 1024)
    margin = 110
    x0, y0 = max(0, x0 - margin), max(0, y0 - margin)
    x1, y1 = min(1024, x1 + margin), min(1024, y1 + margin)
    panels = [
        _panel(original.crop((x0, y0, x1, y1)), "Sawfish original crop"),
        _panel(Image.fromarray(_trufor_map(tf["pair_id"], "original"), "RGB")
               .crop((x0, y0, x1, y1)), "TruFor original map"),
        _panel(_colormap(iml_original).crop((x0, y0, x1, y1)), "IML original map"),
    ]
    width = sum(panel.width for panel in panels)
    height = max(panel.height for panel in panels)
    canvas = Image.new("RGB", (width, height), "white")
    x = 0
    for panel in panels:
        canvas.paste(panel, (x, 0))
        x += panel.width
    canvas.save(OUT / "heatmaps" / "sawfish_watermark.jpg", quality=90)


def _watermark_stats(iml_original: np.ndarray) -> dict:
    y0n, x0n, y1n, x1n = WATERMARK_NORM
    x0, y0 = int(x0n / 1000 * 1024), int(y0n / 1000 * 1024)
    x1, y1 = int(x1n / 1000 * 1024), int(y1n / 1000 * 1024)
    high = iml_original >= IML_HIGH
    region = iml_original[y0:y1, x0:x1]
    outside = iml_original.copy()
    outside[y0:y1, x0:x1] = np.nan
    high_outside = high.copy()
    high_outside[y0:y1, x0:x1] = False
    wm = np.zeros_like(high)
    wm[y0:y1, x0:x1] = True
    return {
        "bbox_xyxy": [x0, y0, x1, y1],
        "max": round(float(region.max()), 6),
        "mean": round(float(region.mean()), 6),
        "high_fraction": round(float(high[y0:y1, x0:x1].mean()), 6),
        "outside_mean": round(float(np.nanmean(outside)), 6),
        "total_high_fraction": round(float(high.mean()), 6),
        "outside_high_fraction": round(float(high_outside.mean()), 6),
        "watermark_share_of_high": round(
            float(high[wm].sum() / max(1, high.sum())), 4),
    }


def main() -> int:
    iml_checks, iml_payload = _load_iml_checks()
    trufor, trufor_payload = _load_trufor()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "heatmaps").mkdir(exist_ok=True)

    rows = []
    for pair_id in PAIRS:
        tf = trufor[pair_id]
        orig = iml_checks[f"{pair_id}__original"]
        edit = iml_checks[f"{pair_id}__edited"]
        rows.append({
            "pair_id": pair_id,
            "variant": "original",
            "truth": "Real",
            "trufor_score": tf["original"]["score"],
            "trufor_high_fraction": tf["original"]["high_fraction"],
            "trufor_mask_high_fraction": tf["original"]["mask_high_fraction"],
            "trufor_iou_vs_mask": tf["original"]["iou"],
            "iml_score": None,
            "iml_high_fraction": orig["map_high_fraction"],
            "iml_mask_high_fraction": None,
            "iml_iou_vs_mask": None,
            "iml_inside_mean": None,
            "iml_outside_mean": orig["map_outside_mean"],
            "iml_watermark_high_fraction": _watermark_stats(
                _iml_map(f"{pair_id}__original"))["high_fraction"],
            "iml_watermark_outside_high_fraction": _watermark_stats(
                _iml_map(f"{pair_id}__original"))["outside_high_fraction"],
        })
        rows.append({
            "pair_id": pair_id,
            "variant": "edited",
            "truth": "Fake",
            "trufor_score": tf["edited"]["score"],
            "trufor_high_fraction": tf["edited"]["high_fraction"],
            "trufor_mask_high_fraction": tf["edited"]["mask_high_fraction"],
            "trufor_iou_vs_mask": tf["edited"]["iou"],
            "iml_score": None,
            "iml_high_fraction": edit["map_high_fraction"],
            "iml_mask_high_fraction": _iml_mask_high(pair_id),
            "iml_iou_vs_mask": edit["iou"],
            "iml_inside_mean": edit["map_inside_mean"],
            "iml_outside_mean": edit["map_outside_mean"],
            "iml_watermark_high_fraction": None,
            "iml_watermark_outside_high_fraction": None,
        })

    checks = []
    for pair_id in PAIRS:
        tf = trufor[pair_id]
        orig = iml_checks[f"{pair_id}__original"]
        edit = iml_checks[f"{pair_id}__edited"]
        orig_wm = _watermark_stats(_iml_map(f"{pair_id}__original"))
        checks.append({
            "pair_id": pair_id,
            "original": {
                "trufor_score": tf["original"]["score"],
                "trufor_high_fraction": tf["original"]["high_fraction"],
                "trufor_mask_high_fraction": tf["original"]["mask_high_fraction"],
                "trufor_mask_iou": tf["original"]["iou"],
                "iml_high_fraction": orig["map_high_fraction"],
                "iml_map_mean": orig["map_mean"],
                "iml_map_max": orig["map_max"],
                "iml_watermark": orig_wm,
            },
            "edited": {
                "trufor_score": tf["edited"]["score"],
                "trufor_high_fraction": tf["edited"]["high_fraction"],
                "trufor_mask_high_fraction": tf["edited"]["mask_high_fraction"],
                "trufor_iou": tf["edited"]["iou"],
                "trufor_precision": tf["edited"]["precision"],
                "trufor_recall": tf["edited"]["recall"],
                "iml_high_fraction": edit["map_high_fraction"],
                "iml_mask_high_fraction": _iml_mask_high(pair_id),
                "iml_map_mean": edit["map_mean"],
                "iml_iou": edit["iou"],
                "iml_precision": edit["precision"],
                "iml_recall": edit["recall"],
                "iml_inside_mean": edit["map_inside_mean"],
                "iml_outside_mean": edit["map_outside_mean"],
            },
        })

    edited = [c for c in checks]
    tf_miss = [c for c in edited if c["edited"]["trufor_iou"] < LOCALIZED_IOU]
    recovered = [c for c in tf_miss if c["edited"]["iml_iou"] >= LOCALIZED_IOU]
    iml_loc = [c for c in edited if c["edited"]["iml_iou"] >= LOCALIZED_IOU]
    tf_loc = [c for c in edited if c["edited"]["trufor_iou"] >= LOCALIZED_IOU]
    new_false = [
        c for c in checks
        if c["original"]["iml_high_fraction"] > c["original"]["trufor_high_fraction"]
        and c["original"]["iml_high_fraction"] >= 0.01
    ]
    iml_orig_high = [c["original"]["iml_high_fraction"] for c in checks]
    tf_orig_high = [c["original"]["trufor_high_fraction"] for c in checks]
    iml_edit_iou = [c["edited"]["iml_iou"] for c in checks]
    tf_edit_iou = [c["edited"]["trufor_iou"] for c in checks]
    watermark = _watermark_stats(_iml_map("eb_gen_015_sawfish__original"))

    comparison = {
        "schema": "iml_vit_editbench5_compare/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "inputs": str((ROOT / "sft_data/editbench_iml_vit_20261201/inputs.json").relative_to(ROOT)),
        "trufor": str(TRUFOR_JSON.relative_to(ROOT)),
        "iml": str(IML_JSON.relative_to(ROOT)),
        "thresholds": {"trufor_score": TRUFOR_HIGH, "iml_map": IML_HIGH,
                       "localized_iou": LOCALIZED_IOU},
        "pim": {
            "status": "blocked",
            "reason": ("official checkpoint links are Google Drive and Baidu; "
                       "drive.google.com TCP timed out from this instance and "
                       "Baidu share requires an account/client"),
            "weights_obtained": False,
        },
        "aggregate": {
            "pairs": len(checks),
            "trufor_edited_localized": len(tf_loc),
            "iml_edited_localized": len(iml_loc),
            "trufor_edit_iou_mean": round(float(np.mean(tf_edit_iou)), 6),
            "iml_edit_iou_mean": round(float(np.mean(iml_edit_iou)), 6),
            "trufor_missed_pairs": [c["pair_id"] for c in tf_miss],
            "iml_recovered_from_trufor_misses": [c["pair_id"] for c in recovered],
            "iml_only_localized": [c["pair_id"] for c in iml_loc
                                   if c["pair_id"] not in
                                   {x["pair_id"] for x in tf_loc}],
            "new_original_high_response_ge_1pct": [
                {"pair_id": c["pair_id"],
                 "iml": c["original"]["iml_high_fraction"],
                 "trufor": c["original"]["trufor_high_fraction"]}
                for c in new_false],
            "iml_original_high_mean": round(float(np.mean(iml_orig_high)), 6),
            "trufor_original_high_mean": round(float(np.mean(tf_orig_high)), 6),
            "sawfish_watermark": watermark,
            "watermark_by_pair": {
                c["pair_id"]: c["original"]["iml_watermark"] for c in checks},
            "iml_image_level_score": None,
        },
        "per_pair": checks,
        "per_image": rows,
    }
    (OUT / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    for pair_id in PAIRS:
        _save_pair_panel(pair_id, trufor[pair_id], {
            "original": iml_checks[f"{pair_id}__original"],
            "edited": iml_checks[f"{pair_id}__edited"],
        })
    for pair_id in ("eb_gen_029_pig", "eb_gen_064_triangle"):
        _save_focus(pair_id, trufor[pair_id],
                    iml_checks[f"{pair_id}__edited"])
    _save_watermark(trufor["eb_gen_015_sawfish"],
                    _iml_map("eb_gen_015_sawfish__original"))

    lines = [
        "# IML-ViT vs TruFor — EditBench 5 对独立对照",
        "",
        "- 样本：5 对 EditBench generated（10 张 JPEG-q95）；mask 只用于离线评估。",
        "- PIM：官方 checkpoint 仅 Google Drive/Baidu；Drive 从本实例连接超时，"
        "Baidu 需账号/客户端，未取得权重，本轮未跑 PIM。",
        "- TruFor：既有 `analysis/trufor/` 结果，score>=0.5 记检出，IoU>=0.1 记定位。",
        "- IML-ViT：官方 checkpoint `9fa9ae88…`，strict load；**无图级 score**，"
        "只用 p>=0.5 的高响应面积和编辑图 IoU，不补造分数。",
        "- IML 预处理：官方 pad 到 1024x1024、ImageNet norm、左上角裁回原图；"
        "dummy zero mask/edge mask，仅取 mask_pred。",
        "",
        "## 聚合",
        "",
        "| 指标 | TruFor | IML-ViT |",
        "|---|---:|---:|",
        f"| 编辑图定位 IoU>=0.1 | {len(tf_loc)}/5 | {len(iml_loc)}/5 |",
        f"| 编辑图 IoU 均值 | {np.mean(tf_edit_iou):.3f} | {np.mean(iml_edit_iou):.3f} |",
        f"| 未编辑原图高响应面积均值 | {np.mean(tf_orig_high):.3f} | {np.mean(iml_orig_high):.3f} |",
        f"| 未编辑原图高响应>=1% | {sum(1 for x in tf_orig_high if x >= 0.01)}/5 | "
        f"{sum(1 for x in iml_orig_high if x >= 0.01)}/5 |",
        "| 图级 score | 有（score>=0.5） | 无 |",
        "",
        "## 逐图",
        "",
        "| pair | 变体 | TruFor score | TruFor high | TruFor IoU | IML high | IML mask high | IML IoU |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        iml_iou = ("—" if row["iml_iou_vs_mask"] is None
                   else f"{row['iml_iou_vs_mask']:.3f}")
        iml_mask_high = ("—" if row["iml_mask_high_fraction"] is None
                         else f"{row['iml_mask_high_fraction']:.3f}")
        lines.append(
            f"| `{row['pair_id']}` | {row['variant']} | "
            f"{row['trufor_score']:.3f} | {row['trufor_high_fraction']:.3f} | "
            f"{row['trufor_iou_vs_mask']:.3f} | {row['iml_high_fraction']:.3f} | "
            f"{iml_mask_high} | {iml_iou} |")
    lines += [
        "",
        "## 重点",
        "",
        f"- TruFor 未定位（IoU<0.1）的编辑图：{', '.join(c['pair_id'] for c in tf_miss)}。",
        f"- IML 新定位到（IoU>=0.1）的 TruFor 漏检："
        f"{', '.join(c['pair_id'] for c in recovered) or '无'}。",
        f"- IML 独有定位：{', '.join(comparison['aggregate']['iml_only_localized']) or '无'}。",
        f"- IML 未编辑原图新出现 >=1% 高响应："
        f"{', '.join(x['pair_id'] for x in new_false) or '无'}。",
        f"- 锯鳐原图水印区域（归一化 {WATERMARK_NORM}）IML 高响应面积 "
        f"{watermark['high_fraction']:.3f}、最大 {watermark['max']:.3f}、均值 "
        f"{watermark['mean']:.3f}；水印区外高响应为 "
        f"{watermark['outside_high_fraction']:.3f}。",
        "",
        "## 未编辑原图的 IML 高响应",
        "",
        "| pair | 总高响应 | 水印区内 | 水印区外 |",
        "|---|---:|---:|---:|",
    ]
    for c in checks:
        wm = c["original"]["iml_watermark"]
        lines.append(
            f"| `{c['pair_id']}` | {wm['total_high_fraction']:.3f} | "
            f"{wm['high_fraction']:.3f} | {wm['outside_high_fraction']:.3f} |")
    lines += [
        "",
        "## 产物",
        "",
        "`heatmaps/<pair>.jpg` 为 7 栏并排图（原图/编辑图/mask/TruFor 原图/IML 原图/"
        "TruFor 编辑图/IML 编辑图）；`focus_pig.jpg`、`focus_triangle.jpg` 为编辑区"
        "裁剪；`sawfish_watermark.jpg` 为锯鳐原图水印区裁剪。",
        "",
        "## 边界",
        "",
        "本轮只做 5 对独立定位对照；IML 无图级 score，不与 TruFor score 相加或"
        "平均；未改 Agent、阈值、深判或训练。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(comparison["aggregate"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
