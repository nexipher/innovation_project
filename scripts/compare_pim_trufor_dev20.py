#!/usr/bin/env python3
"""PIM vs TruFor on all 20 EditBench dev pairs.

The five existing pairs reuse their old PIM/TruFor results; the other 15 were
newly run.  Masks are used only offline.  The report separates:
  * edit-region IoU and which expert localises a pair the other misses;
  * mask-region high response before/after the edit (delta);
  * unedited-image high response, split into mask, watermark and other areas.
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
DEV_ROOT = ROOT / "sft_data/editbench_dev20_20261201"
MANIFEST = DEV_ROOT / "manifest.json"
OLD_TRUFOR = ROOT / "sft_data/editbench_verification_20261128/analysis/trufor/trufor_analysis.json"
OLD_TRUFOR_ROOT = ROOT / "sft_data/editbench_verification_20261128"
NEW_TRUFOR = DEV_ROOT / "trufor_new15/report.json"
OLD_PIM = ROOT / "sft_data/editbench_pim_20261201/pim/report.json"
OLD_PIM_RAW = ROOT / "sft_data/editbench_pim_20261201/pim/raw"
NEW_PIM = DEV_ROOT / "pim_new15/report.json"
NEW_PIM_RAW = DEV_ROOT / "pim_new15/raw"
OUT = DEV_ROOT / "comparison"
HIGH = 0.5
LOCALIZED = 0.1
WATERMARK_NORM = (944, 851, 1000, 994)


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _wm_bbox():
    y0, x0, y1, x1 = WATERMARK_NORM
    return (int(x0 / 1000 * 1024), int(y0 / 1000 * 1024),
            int(x1 / 1000 * 1024), int(y1 / 1000 * 1024))


def _mask(pair: dict) -> np.ndarray:
    path = ROOT / pair["mask_path"]
    return np.asarray(Image.open(path).convert("L")) > 0


def _pim_map(sid: str, variant: str) -> np.ndarray:
    for root in (OLD_PIM_RAW, NEW_PIM_RAW):
        path = root / f"{sid}__{variant}.npz"
        if path.exists():
            return np.load(path)["map_uint8"].astype(np.float32) / 255.0
    raise FileNotFoundError(f"PIM map missing: {sid} {variant}")


def _tf_map(sid: str, variant: str) -> np.ndarray:
    path = DEV_ROOT / "trufor_new15/raw" / f"{sid}__{variant}.npz"
    if path.exists():
        return np.load(path)["map_uint8"].astype(np.float32) / 255.0
    if variant == "edited":
        p = OLD_TRUFOR_ROOT / "analysis/trufor/trufor_maps" / f"{sid}__edited__anomaly_clean.png"
        return np.asarray(Image.open(p).convert("RGB"))
    p = OLD_TRUFOR_ROOT / "analysis/trufor/trufor_maps" / f"{sid}__original__anomaly_map.png"
    image = np.asarray(Image.open(p).convert("RGB"))
    return image[38:38 + 1024, 0:1024]


def _frac(array: np.ndarray, mask: np.ndarray | None = None) -> float:
    high = np.asarray(array) >= HIGH
    if mask is not None:
        high = high[mask]
    return float(high.mean()) if high.size else 0.0


def _region_splits(array: np.ndarray, mask: np.ndarray) -> dict:
    high = np.asarray(array) >= HIGH
    x0, y0, x1, y1 = _wm_bbox()
    wm = np.zeros_like(high)
    wm[y0:y1, x0:x1] = True
    return {
        "total": float(high.mean()),
        "mask": float(high[mask].mean()) if mask.any() else 0.0,
        "watermark": float(high[y0:y1, x0:x1].mean()),
        "outside_mask_watermark": float(high[~mask & ~wm].mean()),
    }


def _iou(prob: np.ndarray, mask: np.ndarray) -> float:
    pred = np.asarray(prob) >= HIGH
    tp = int((pred & mask).sum())
    fp = int((pred & ~mask).sum())
    fn = int((~pred & mask).sum())
    union = tp + fp + fn
    return float(tp / union) if union else 0.0


def _tf_pair_metrics(sid: str, variant: str, old: dict, new: dict,
                     mask: np.ndarray) -> dict:
    if sid in old:
        row = old[sid][variant]
        map_ = _tf_map(sid, variant)
        return {
            "score": row.get("score"),
            "iou": row.get("iou") if variant == "edited" else None,
            "high": row.get("high_fraction"),
            "mask_high": row.get("mask_high_fraction"),
            "map": map_,
        }
    row = new[f"{sid}__{variant}"]
    map_ = _tf_map(sid, variant)
    return {
        "score": row.get("score"),
        "iou": row.get("iou") if variant == "edited" else None,
        "high": row.get("map_high_fraction"),
        "mask_high": _frac(map_, mask),
        "map": map_,
    }


def _pim_pair_metrics(sid: str, variant: str, mask: np.ndarray) -> dict:
    map_ = _pim_map(sid, variant)
    return {
        "score": None,
        "iou": _iou(map_, mask) if variant == "edited" else None,
        "high": _frac(map_),
        "mask_high": _frac(map_, mask),
        "map": map_,
    }


def _panel(image, title, size=360):
    image = image.convert("RGB").resize((size, size), Image.LANCZOS)
    canvas = Image.new("RGB", (size, size + 30), "white")
    canvas.paste(image, (0, 30))
    ImageDraw.Draw(canvas).text((6, 8), title, fill="black")
    return canvas


def _color(array: np.ndarray) -> Image.Image:
    rgba = (matplotlib.colormaps["jet"](np.clip(array, 0, 1)) * 255).astype(np.uint8)
    return Image.fromarray(rgba[:, :, :3], "RGB")


def _save_pair_panel(pair, tf, pim):
    sid = pair["sample_id"]
    original = Image.open(ROOT / pair["jpeg_original"]).convert("RGB")
    edited = Image.open(ROOT / pair["jpeg_edited"]).convert("RGB")
    mask = _mask(pair)
    overlay = np.asarray(edited).copy()
    overlay[mask] = (0.55 * overlay[mask] + 0.45 * np.array([220, 20, 20])).astype(np.uint8)
    labels = [
        "Original", "Edited", "Mask (offline)",
        f"TruFor orig high {tf['original']['high']:.3f}",
        f"PIM orig high {pim['original']['high']:.3f} mask {pim['original']['mask_high']:.3f}",
        f"TruFor edit IoU {tf['edited']['iou']:.3f}",
        f"PIM edit IoU {pim['edited']['iou']:.3f}",
    ]
    images = [
        original, edited, Image.fromarray(overlay, "RGB"),
        Image.fromarray(np.asarray(_tf_map(sid, "original")).squeeze(), "RGB")
        if _tf_map(sid, "original").ndim == 3 else _color(_tf_map(sid, "original")),
        _color(_pim_map(sid, "original")),
        Image.fromarray(np.asarray(_tf_map(sid, "edited")).squeeze(), "RGB")
        if _tf_map(sid, "edited").ndim == 3 else _color(_tf_map(sid, "edited")),
        _color(_pim_map(sid, "edited")),
    ]
    panels = [_panel(image, label) for image, label in zip(images, labels)]
    canvas = Image.new("RGB", (sum(p.width for p in panels), max(p.height for p in panels)), "white")
    x = 0
    for panel in panels:
        canvas.paste(panel, (x, 0))
        x += panel.width
    canvas.save(OUT / "heatmaps" / f"{sid}.jpg", quality=88)


def main() -> int:
    manifest = _load_json(MANIFEST)
    pairs = manifest["samples"]
    orig_inputs = {i["source_id"]: i for i in manifest["inputs"]
                   if i["variant"] == "original"}
    edit_inputs = {i["source_id"]: i for i in manifest["inputs"]
                   if i["variant"] == "edited"}
    for pair in pairs:
        pair["jpeg_original"] = orig_inputs[pair["sample_id"]]["path"]
        pair["jpeg_edited"] = edit_inputs[pair["sample_id"]]["path"]
        pair["mask_path"] = edit_inputs[pair["sample_id"]]["mask_path"]
    old_tf_payload = _load_json(OLD_TRUFOR)
    old_tf = {p["pair_id"]: p for p in old_tf_payload["pairs"]}
    new_tf = {r["variant_id"]: r for r in _load_json(NEW_TRUFOR)["checks"]}
    new_tf_report = _load_json(NEW_TRUFOR)
    pim_payload = _load_json(NEW_PIM)
    pim_checks = {r["variant_id"]: r for r in pim_payload["checks"]}
    # Old PIM checks are not strictly needed for counts because maps are read
    # directly; keep the report for provenance.
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "heatmaps").mkdir(exist_ok=True)
    (OUT / "cases").mkdir(exist_ok=True)

    rows = []
    for pair in pairs:
        sid = pair["sample_id"]
        mask = _mask(pair)
        tf = {
            "original": _tf_pair_metrics(sid, "original", old_tf, new_tf, mask),
            "edited": _tf_pair_metrics(sid, "edited", old_tf, new_tf, mask),
        }
        pim = {
            "original": _pim_pair_metrics(sid, "original", mask),
            "edited": _pim_pair_metrics(sid, "edited", mask),
        }
        pim_orig_regions = _region_splits(pim["original"]["map"], mask)
        tf_delta = tf["edited"]["mask_high"] - tf["original"]["mask_high"]
        pim_delta = pim["edited"]["mask_high"] - pim["original"]["mask_high"]
        rows.append({
            "sample_id": sid,
            "dev_group": pair.get("dev_group"),
            "strict_edge": bool(pair.get("strict_edge")),
            "mask_fraction": pair.get("mask_fraction"),
            "tf_iou": tf["edited"]["iou"],
            "pim_iou": pim["edited"]["iou"],
            "tf_localized": bool((tf["edited"]["iou"] or 0) >= LOCALIZED),
            "pim_localized": bool((pim["edited"]["iou"] or 0) >= LOCALIZED),
            "tf_mask_high_original": tf["original"]["mask_high"],
            "tf_mask_high_edited": tf["edited"]["mask_high"],
            "tf_mask_delta": tf_delta,
            "pim_mask_high_original": pim["original"]["mask_high"],
            "pim_mask_high_edited": pim["edited"]["mask_high"],
            "pim_mask_delta": pim_delta,
            "tf_original_high": tf["original"]["high"],
            "pim_original_high": pim_orig_regions["total"],
            "pim_original_mask_high": pim_orig_regions["mask"],
            "pim_original_watermark_high": pim_orig_regions["watermark"],
            "pim_original_other_high": pim_orig_regions["outside_mask_watermark"],
            "tf_score_orig": tf["original"]["score"],
            "tf_score_edit": tf["edited"]["score"],
            "pim_score": None,
            "tf_miss": (tf["edited"]["iou"] or 0) < LOCALIZED,
            "pim_miss": (pim["edited"]["iou"] or 0) < LOCALIZED,
        })
        rows[-1]["pim_recovers_tf"] = rows[-1]["tf_miss"] and rows[-1]["pim_localized"]
        rows[-1]["tf_recovers_pim"] = rows[-1]["pim_miss"] and rows[-1]["tf_localized"]
        _save_pair_panel(pair, tf, pim)

    # Case sheets: PIM recovers TruFor, and higher IoU but original-mask response.
    recovered = [r for r in rows if r["pim_recovers_tf"]]
    preexisting = [r for r in rows
                   if (r["pim_iou"] or 0) > (r["tf_iou"] or 0)
                   and r["pim_mask_high_original"] >= 0.1]
    for sid in [r["sample_id"] for r in recovered[:2]]:
        shutil.copyfile(OUT / "heatmaps" / f"{sid}.jpg",
                        OUT / "cases" / f"pim_recovers_{sid}.jpg")
    for sid in [r["sample_id"] for r in preexisting[:2]]:
        shutil.copyfile(OUT / "heatmaps" / f"{sid}.jpg",
                        OUT / "cases" / f"preexisting_{sid}.jpg")
    edge = [r for r in rows if r["strict_edge"]]
    for r in edge:
        shutil.copyfile(OUT / "heatmaps" / f"{r['sample_id']}.jpg",
                        OUT / "cases" / f"strict_edge_{r['sample_id']}.jpg")

    tf_loc = [r for r in rows if r["tf_localized"]]
    pim_loc = [r for r in rows if r["pim_localized"]]
    letter = [r for r in rows if "letter_style" in r["sample_id"]]
    tf_miss = [r for r in rows if r["tf_miss"]]
    pim_miss = [r for r in rows if r["pim_miss"]]
    tf_only = [r for r in rows if r["tf_localized"] and not r["pim_localized"]]
    pim_only = [r for r in rows if r["pim_localized"] and not r["tf_localized"]]
    both = [r for r in rows if r["tf_localized"] and r["pim_localized"]]
    neither = [r for r in rows if not r["tf_localized"] and not r["pim_localized"]]
    pim_orig_ge1 = [r for r in rows if r["pim_original_high"] >= 0.01]
    watermark_share = [r for r in rows
                       if r["pim_original_watermark_high"] > 0.1]
    new_specific = [r for r in rows
                    if r["pim_mask_delta"] >= 0.2
                    and r["pim_mask_high_original"] < 0.1]
    comparison = {
        "schema": "pim_trufor_dev20_compare/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "manifest": str(MANIFEST.relative_to(ROOT)),
        "pim_checkpoint": {
            "sha256": "ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882",
            "bytes": 667463871,
        },
        "thresholds": {"high": HIGH, "localized_iou": LOCALIZED},
        "aggregate": {
            "pairs": len(rows),
            "tf_localized": len(tf_loc),
            "pim_localized": len(pim_loc),
            "tf_iou_mean": round(float(np.mean([r["tf_iou"] for r in rows])), 6),
            "pim_iou_mean": round(float(np.mean([r["pim_iou"] for r in rows])), 6),
            "letter_style": {
                "pairs": len(letter),
                "tf_localized": sum(1 for r in letter if r["tf_localized"]),
                "pim_localized": sum(1 for r in letter if r["pim_localized"]),
                "tf_iou_mean": round(float(np.mean([r["tf_iou"] for r in letter])), 6),
                "pim_iou_mean": round(float(np.mean([r["pim_iou"] for r in letter])), 6),
                "ids": [r["sample_id"] for r in letter],
            },
            "tf_original_high_mean": round(float(np.mean([r["tf_original_high"] for r in rows])), 6),
            "pim_original_high_mean": round(float(np.mean([r["pim_original_high"] for r in rows])), 6),
            "tf_only": [r["sample_id"] for r in tf_only],
            "pim_only": [r["sample_id"] for r in pim_only],
            "both": [r["sample_id"] for r in both],
            "neither": [r["sample_id"] for r in neither],
            "pim_original_high_ge_1pct": [r["sample_id"] for r in pim_orig_ge1],
            "pim_new_specific_response": [r["sample_id"] for r in new_specific],
            "pim_original_mask_high_ge_10pct": [
                r["sample_id"] for r in rows if r["pim_mask_high_original"] >= 0.1],
            "pim_higher_iou_with_original_mask_high": [
                r["sample_id"] for r in rows
                if (r["pim_iou"] or 0) > (r["tf_iou"] or 0)
                and r["pim_mask_high_original"] >= 0.1],
            "pim_watermark_high_gt_10pct": [r["sample_id"] for r in watermark_share],
            "strict_edge": [r["sample_id"] for r in edge],
        },
        "rows": rows,
    }
    (OUT / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "per_pair.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# PIM vs TruFor — EditBench 开发集 20 对",
        "",
        "- 5 对复用上一轮结果；其余 15 对补跑。同一 JPEG-q95；mask 只做离线评估。",
        "- TruFor：score>=0.5 记检出、IoU>=0.1 记定位；PIM 无图级 score，"
        "只用 p>=0.5 高响应和 map IoU。",
        f"- 定位：TruFor {len(tf_loc)}/20，PIM {len(pim_loc)}/20；"
        f"IoU 均值 {np.mean([r['tf_iou'] for r in rows]):.3f} vs "
        f"{np.mean([r['pim_iou'] for r in rows]):.3f}。",
        f"- 原图高响应均值：TruFor {np.mean([r['tf_original_high'] for r in rows]):.3f}，"
        f"PIM {np.mean([r['pim_original_high'] for r in rows]):.3f}；"
        f"PIM 原图 mask 内 >=10%：{len([r for r in rows if r['pim_mask_high_original'] >= 0.1])}/20；"
        f"PIM 原图水印区 >10%：{len([r for r in rows if r['pim_original_watermark_high'] > 0.1])}/20。",
        "",
        "## 逐对",
        "",
        "| pair | 组 | 边缘 | TF IoU | PIM IoU | TF mask high 原→编 (Δ) | PIM mask high 原→编 (Δ) | TF 原 high | PIM 原 high | 备注 |",
        "|---|---|---|---:|---:|---|---|---:|---:|---|",
    ]
    for r in rows:
        note = []
        if r["pim_recovers_tf"]:
            note.append("PIM补TF漏检")
        if r["tf_recovers_pim"]:
            note.append("TF补PIM漏检")
        if r["pim_mask_high_original"] >= 0.1 and (r["pim_iou"] or 0) > (r["tf_iou"] or 0):
            note.append("PIM原图同区已高")
        if r["strict_edge"]:
            note.append("核验边缘")
        lines.append(
            f"| `{r['sample_id']}` | {r['dev_group']} | {'Y' if r['strict_edge'] else ''} | "
            f"{r['tf_iou']:.3f} | {r['pim_iou']:.3f} | "
            f"{r['tf_mask_high_original']:.3f}→{r['tf_mask_high_edited']:.3f} "
            f"({r['tf_mask_delta']:+.3f}) | "
            f"{r['pim_mask_high_original']:.3f}→{r['pim_mask_high_edited']:.3f} "
            f"({r['pim_mask_delta']:+.3f}) | "
            f"{r['tf_original_high']:.3f} | {r['pim_original_high']:.3f} | "
            f"{'；'.join(note) or ''} |")
    lines += [
        "",
        "## 补漏与覆盖",
        "",
        f"- TruFor 独有定位（PIM 漏）：{', '.join(r['sample_id'] for r in tf_only) or '无'}。",
        f"- PIM 独有定位（补 TruFor 漏）：{', '.join(r['sample_id'] for r in pim_only) or '无'}。",
        f"- 两者都定位：{', '.join(r['sample_id'] for r in both) or '无'}。",
        f"- 两者都漏：{', '.join(r['sample_id'] for r in neither) or '无'}。",
        f"- 核验边缘样本：{', '.join(r['sample_id'] for r in edge) or '无'}。",
        f"- PIM 独有 3 项中，严格核验通过 2 项（041、088），112 为核验边缘。",
        f"- PIM IoU 更高、但原图同 mask 内已 >=10%："
        f"{', '.join(r['sample_id'] for r in rows if (r['pim_iou'] or 0) > (r['tf_iou'] or 0) and r['pim_mask_high_original'] >= 0.1) or '无'}。",
        "",
        "## 原图响应与特异性",
        "",
        f"- PIM 原图高响应 >=1%：{', '.join(r['sample_id'] for r in pim_orig_ge1) or '无'}。",
        f"- PIM 原图 mask 内 >=10%：{', '.join(r['sample_id'] for r in rows if r['pim_mask_high_original'] >= 0.1) or '无'}。",
        f"- PIM 原图水印区 >10%：{', '.join(r['sample_id'] for r in watermark_share) or '无'}。",
        f"- PIM 原图 mask <10% 且编辑后 Δ>=0.2（编辑特异）：{', '.join(r['sample_id'] for r in new_specific) or '无'}。",
        "- 典型误响应：PIM 原图水印区（19/20 有 >10% 高响应）；pig/072/102 的原图 mask 内已有高响应；"
        "088 的原图 bike 字样也已有响应；这些不能直接当作编辑后新证据。",
        "",
        "## 字母/文字子集",
        "",
        f"- dev 中 letter_style 共 {len(letter)} 对："
        f"{', '.join(r['sample_id'] for r in letter)}。",
        f"- 定位：TruFor {sum(1 for r in letter if r['tf_localized'])}/{len(letter)}，"
        f"PIM {sum(1 for r in letter if r['pim_localized'])}/{len(letter)}；"
        f"IoU 均值 {np.mean([r['tf_iou'] for r in letter]):.3f} vs "
        f"{np.mean([r['pim_iou'] for r in letter]):.3f}。",
        "- PIM 在这 3 对全部定位；其中 112 是核验边缘。",
        "",
        "## 是否值得做深判复核",
        "",
        "**有条件值得，但不建议作为通用第三专家或替换 TruFor。** PIM 的独有增益集中在",
        "字母/文字编辑：3/3 letter_style 定位，而 TruFor 0/3；严格核验通过的 2 对",
        "（041、088）是实际补漏。反面是：总分 PIM 9/20 vs TruFor 13/20，7 对我它漏",
        "而 TruFor 定位；6/20 原图 mask 内已有 >=10% 响应，19/20 原图水印区 >10%。",
        "若要做深判复核，建议先限定：TruFor local 低/Uncertain 的字母/文字类；PIM",
        "原图同区响应 <10%；排除 Imagen 水印区域；只在 PIM 编辑图 Δ>=0.2 时作为补证。",
        "按这个门槛，041 干净；088 需把原图 bike 响应列为限制；112 是核验边缘，",
        "需单独看。仍需在留出集/更多文字样本验证后再接入。",
        "",
        "## 代表性图",
        "",
        "`heatmaps/<pair>.jpg` 为 20 对全量 7 栏图；`cases/` 含 "
        "`pim_recovers_*`、`preexisting_*`、`strict_edge_*`。",
        "",
        "## 边界",
        "",
        "只做 20 对开发集独立评测；未使用留出集，未接入 Agent/深判，未训练。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(comparison["aggregate"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
