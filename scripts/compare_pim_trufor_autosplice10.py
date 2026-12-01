#!/usr/bin/env python3
"""PIM vs TruFor on the 10 blind-reviewed AutoSplice pairs.

Both experts see one JPEG-q95 image at a time; the shared AutoSplice mask is
used only after inference.  Metrics follow the EditBench protocol: p>=0.5 is a
high response, IoU>=0.1 is a pair-level localisation hit.  For the unedited
same-source image the same mask region is scored, so an edited-image "hit" can
be separated from a response that was already present before the edit.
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
BASE = ROOT / "sft_data/autosplice_pim_trufor_20261201"
INPUTS = BASE / "inputs.json"
TF_REPORT = BASE / "trufor/report.json"
PIM_REPORT = BASE / "pim/report.json"
OUT = BASE / "comparison"
HIGH = 0.5
LOCALIZED = 0.1
ORIG_HIGH = 0.01
ORIG_MASK_HIGH = 0.1
DELTA = 0.2


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _map_npz(kind: str, variant_id: str) -> np.ndarray:
    payload = np.load(BASE / kind / "raw" / f"{variant_id}.npz")
    return payload["map_uint8"].astype(np.float32) / 255.0


def _mask(row: dict) -> np.ndarray:
    return np.asarray(Image.open(ROOT / row["mask_path"]).convert("L")) > 0


def _align(mask: np.ndarray, shape: tuple[int, int]) -> np.ndarray:
    if mask.shape == shape:
        return mask
    return cv2.resize(mask.astype(np.uint8), (shape[1], shape[0]),
                      interpolation=cv2.INTER_NEAREST) > 0


def _iou(prob: np.ndarray, mask: np.ndarray) -> float:
    pred = prob >= HIGH
    tp = int((pred & mask).sum())
    fp = int((pred & ~mask).sum())
    fn = int((~pred & mask).sum())
    union = tp + fp + fn
    return float(tp / union) if union else 0.0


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


def _outlined(image: Image.Image, mask: np.ndarray, color) -> Image.Image:
    array = np.asarray(image.convert("RGB")).copy()
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(array, contours, -1, color, 2)
    return Image.fromarray(array, "RGB")


def _save_pair(pair: dict, tf: dict, pim: dict, mask: np.ndarray) -> None:
    pair_id = pair["pair_id"]
    original = Image.open(ROOT / pair["original"]["path"]).convert("RGB")
    edited = Image.open(ROOT / pair["edited"]["path"]).convert("RGB")
    overlay = np.asarray(edited).copy()
    overlay[mask] = (0.55 * overlay[mask] + 0.45 * np.array([220, 20, 20])).astype(np.uint8)
    labels = [
        "Original (mask contour)",
        "Edited (mask contour)",
        "Mask (offline)",
        f"TruFor orig high {tf['original']['high']:.3f} / mask {tf['original']['mask_high']:.3f}",
        f"PIM orig high {pim['original']['high']:.3f} / mask {pim['original']['mask_high']:.3f}",
        f"TruFor edit IoU {tf['edited']['iou']:.3f} / recall {tf['edited']['recall']:.3f}",
        f"PIM edit IoU {pim['edited']['iou']:.3f} / recall {pim['edited']['recall']:.3f}",
    ]
    images = [
        _outlined(original, mask, (255, 220, 0)),
        _outlined(edited, mask, (255, 220, 0)),
        Image.fromarray(overlay, "RGB"),
        _outlined(_color(_map_npz("trufor", pair["original"]["variant_id"])),
                  mask, (255, 255, 255)),
        _outlined(_color(_map_npz("pim", pair["original"]["variant_id"])),
                  mask, (255, 255, 255)),
        _outlined(_color(_map_npz("trufor", pair["edited"]["variant_id"])),
                  mask, (255, 255, 255)),
        _outlined(_color(_map_npz("pim", pair["edited"]["variant_id"])),
                  mask, (255, 255, 255)),
    ]
    panels = [_panel(image, label) for image, label in zip(images, labels)]
    canvas = Image.new("RGB", (sum(p.width for p in panels),
                               max(p.height for p in panels)), "white")
    x = 0
    for panel in panels:
        canvas.paste(panel, (x, 0))
        x += panel.width
    canvas.save(OUT / "heatmaps" / f"{pair_id}.jpg", quality=88)


def _note(row: dict) -> str:
    notes = []
    if row["pim_recovers_tf"]:
        notes.append("PIM补TF漏检")
    if row["tf_recovers_pim"]:
        notes.append("TF补PIM漏检")
    if row["pim_clean_complement"]:
        notes.append(f"PIM额外覆盖{row['pim_only_mask_frac']:.1%}")
    if row["pim_mask_high_original"] >= ORIG_MASK_HIGH:
        notes.append("PIM原图同区已高")
    if row["pim_new_original_high"]:
        notes.append("PIM新增原图总响应")
    if row["pim_new_original_mask"]:
        notes.append("PIM新增原图同区响应")
    if row["tf_new_original_high"]:
        notes.append("TF新增原图总响应")
    if row["pim_edit_specific"]:
        notes.append("PIM编辑特异")
    if row["tf_edit_specific"]:
        notes.append("TF编辑特异")
    return "；".join(notes)


def main() -> int:
    payload = _load_json(INPUTS)
    rows = payload["inputs"]
    tf_checks = {r["variant_id"]: r for r in _load_json(TF_REPORT)["checks"]}
    pim_checks = {r["variant_id"]: r for r in _load_json(PIM_REPORT)["checks"]}
    by_source = {}
    for row in rows:
        by_source.setdefault(row["source_id"], {})[row["variant"]] = row
    pair_rows = []
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "heatmaps").mkdir(exist_ok=True)
    (OUT / "cases").mkdir(exist_ok=True)

    for source_id, pair in by_source.items():
        edited = pair["edited"]
        original = pair["original"]
        pair_id = f"{source_id}_{edited['variant']}"
        mask = _align(_mask(edited), _map_npz("trufor", edited["variant_id"]).shape)
        tf_edit = _map_npz("trufor", edited["variant_id"])
        pim_edit = _map_npz("pim", edited["variant_id"])
        tf_orig = _map_npz("trufor", original["variant_id"])
        pim_orig = _map_npz("pim", original["variant_id"])
        tfh, pimh = tf_edit >= HIGH, pim_edit >= HIGH
        tf_oh, pim_oh = tf_orig >= HIGH, pim_orig >= HIGH
        area = int(mask.sum())
        both = float((tfh & pimh & mask).sum() / area)
        tf_only = float((tfh & ~pimh & mask).sum() / area)
        pim_only = float((~tfh & pimh & mask).sum() / area)
        neither = float((~tfh & ~pimh & mask).sum() / area)
        tf_iou, pim_iou = _iou(tf_edit, mask), _iou(pim_edit, mask)
        tf_recall = float(tfh[mask].mean())
        pim_recall = float(pimh[mask].mean())
        tf_orig_mask = float(tf_oh[mask].mean())
        pim_orig_mask = float(pim_oh[mask].mean())
        tf_orig_high = float(tf_oh.mean())
        pim_orig_high = float(pim_oh.mean())
        row = {
            "pair_id": pair_id,
            "source_id": source_id,
            "review_id": edited["review_id"],
            "mask_fraction": float(mask.mean()),
            "tf_iou": round(tf_iou, 6),
            "pim_iou": round(pim_iou, 6),
            "tf_localized": bool(tf_iou >= LOCALIZED),
            "pim_localized": bool(pim_iou >= LOCALIZED),
            "tf_recall": round(tf_recall, 6),
            "pim_recall": round(pim_recall, 6),
            "both_mask_frac": round(both, 6),
            "tf_only_mask_frac": round(tf_only, 6),
            "pim_only_mask_frac": round(pim_only, 6),
            "neither_mask_frac": round(neither, 6),
            "tf_mask_high_edited": round(tf_recall, 6),
            "pim_mask_high_edited": round(pim_recall, 6),
            "tf_mask_high_original": round(tf_orig_mask, 6),
            "pim_mask_high_original": round(pim_orig_mask, 6),
            "tf_mask_delta": round(tf_recall - tf_orig_mask, 6),
            "pim_mask_delta": round(pim_recall - pim_orig_mask, 6),
            "tf_original_high": round(tf_orig_high, 6),
            "pim_original_high": round(pim_orig_high, 6),
            "tf_score_edit": tf_checks[edited["variant_id"]]["score"],
            "tf_score_original": tf_checks[original["variant_id"]]["score"],
            "pim_score": None,
        }
        row.update({
            "tf_miss": not row["tf_localized"],
            "pim_miss": not row["pim_localized"],
            "pim_recovers_tf": (not row["tf_localized"]) and row["pim_localized"],
            "tf_recovers_pim": (not row["pim_localized"]) and row["tf_localized"],
            "pim_iou_higher": row["pim_iou"] > row["tf_iou"],
            "pim_edit_specific": pim_orig_mask < ORIG_MASK_HIGH
                                 and row["pim_mask_delta"] >= DELTA,
            "tf_edit_specific": tf_orig_mask < ORIG_MASK_HIGH
                                and row["tf_mask_delta"] >= DELTA,
            "pim_clean_complement": pim_only >= 0.1 and pim_orig_mask < ORIG_MASK_HIGH,
            "pim_new_original_high": pim_orig_high >= ORIG_HIGH
                                     and tf_orig_high < ORIG_HIGH,
            "tf_new_original_high": tf_orig_high >= ORIG_HIGH
                                    and pim_orig_high < ORIG_HIGH,
            "pim_new_original_mask": pim_orig_mask >= ORIG_MASK_HIGH
                                     and tf_orig_mask < ORIG_MASK_HIGH,
            "tf_new_original_mask": tf_orig_mask >= ORIG_MASK_HIGH
                                    and pim_orig_mask < ORIG_MASK_HIGH,
        })
        pair_rows.append(row)
        _save_pair({"pair_id": pair_id, "edited": edited, "original": original},
                   {
                       "edited": {"iou": tf_iou, "recall": tf_recall},
                       "original": {"high": tf_orig_high, "mask_high": tf_orig_mask},
                   },
                   {
                       "edited": {"iou": pim_iou, "recall": pim_recall},
                       "original": {"high": pim_orig_high, "mask_high": pim_orig_mask},
                   },
                   mask)

    pair_rows.sort(key=lambda r: r["pair_id"])
    tf_loc = [r for r in pair_rows if r["tf_localized"]]
    pim_loc = [r for r in pair_rows if r["pim_localized"]]
    tf_only = [r for r in pair_rows if r["tf_localized"] and not r["pim_localized"]]
    pim_only = [r for r in pair_rows if r["pim_localized"] and not r["tf_localized"]]
    both = [r for r in pair_rows if r["tf_localized"] and r["pim_localized"]]
    neither = [r for r in pair_rows if not r["tf_localized"] and not r["pim_localized"]]
    higher = [r for r in pair_rows if r["pim_iou_higher"]]
    clean = [r for r in pair_rows if r["pim_clean_complement"]]
    pim_orig_ge1 = [r for r in pair_rows if r["pim_original_high"] >= ORIG_HIGH]
    tf_orig_ge1 = [r for r in pair_rows if r["tf_original_high"] >= ORIG_HIGH]
    pim_mask_ge10 = [r for r in pair_rows if r["pim_mask_high_original"] >= ORIG_MASK_HIGH]
    tf_mask_ge10 = [r for r in pair_rows if r["tf_mask_high_original"] >= ORIG_MASK_HIGH]
    pim_new_high = [r for r in pair_rows if r["pim_new_original_high"]]
    tf_new_high = [r for r in pair_rows if r["tf_new_original_high"]]
    pim_new_mask = [r for r in pair_rows if r["pim_new_original_mask"]]
    tf_new_mask = [r for r in pair_rows if r["tf_new_original_mask"]]
    pim_specific = [r for r in pair_rows if r["pim_edit_specific"]]
    tf_specific = [r for r in pair_rows if r["tf_edit_specific"]]

    aggregate = {
        "pairs": len(pair_rows),
        "tf_localized": len(tf_loc),
        "pim_localized": len(pim_loc),
        "tf_iou_mean": round(float(np.mean([r["tf_iou"] for r in pair_rows])), 6),
        "pim_iou_mean": round(float(np.mean([r["pim_iou"] for r in pair_rows])), 6),
        "tf_recall_mean": round(float(np.mean([r["tf_recall"] for r in pair_rows])), 6),
        "pim_recall_mean": round(float(np.mean([r["pim_recall"] for r in pair_rows])), 6),
        "pim_iou_higher": [r["pair_id"] for r in higher],
        "tf_only_localized": [r["pair_id"] for r in tf_only],
        "pim_only_localized": [r["pair_id"] for r in pim_only],
        "both_localized": [r["pair_id"] for r in both],
        "neither_localized": [r["pair_id"] for r in neither],
        "pim_recovers_tf": [r["pair_id"] for r in pair_rows if r["pim_recovers_tf"]],
        "tf_recovers_pim": [r["pair_id"] for r in pair_rows if r["tf_recovers_pim"]],
        "pim_clean_complement": [r["pair_id"] for r in clean],
        "tf_edit_specific": [r["pair_id"] for r in tf_specific],
        "pim_edit_specific": [r["pair_id"] for r in pim_specific],
        "tf_original_high_mean": round(float(np.mean(
            [r["tf_original_high"] for r in pair_rows])), 6),
        "pim_original_high_mean": round(float(np.mean(
            [r["pim_original_high"] for r in pair_rows])), 6),
        "tf_original_high_ge_1pct": [r["pair_id"] for r in tf_orig_ge1],
        "pim_original_high_ge_1pct": [r["pair_id"] for r in pim_orig_ge1],
        "tf_original_mask_high_ge_10pct": [r["pair_id"] for r in tf_mask_ge10],
        "pim_original_mask_high_ge_10pct": [r["pair_id"] for r in pim_mask_ge10],
        "tf_new_original_high": [r["pair_id"] for r in tf_new_high],
        "pim_new_original_high": [r["pair_id"] for r in pim_new_high],
        "tf_new_original_mask": [r["pair_id"] for r in tf_new_mask],
        "pim_new_original_mask": [r["pair_id"] for r in pim_new_mask],
    }
    comparison = {
        "schema": "pim_trufor_autosplice10/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "inputs": str(INPUTS.relative_to(ROOT)),
        "trufor_report": str(TF_REPORT.relative_to(ROOT)),
        "pim_report": str(PIM_REPORT.relative_to(ROOT)),
        "pim_checkpoint": {
            "path": "/root/autodl-tmp/third_party/pim/weights/ckpt.pth",
            "bytes": 667463871,
            "sha256": "ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882",
        },
        "trufor_weights_sha256":
            "ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844",
        "thresholds": {"high": HIGH, "localized_iou": LOCALIZED,
                       "original_high": ORIG_HIGH,
                       "original_mask_high": ORIG_MASK_HIGH,
                       "edit_specific_delta": DELTA},
        "aggregate": aggregate,
        "rows": pair_rows,
    }
    (OUT / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "per_pair.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(pair_rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(pair_rows)

    # Case sheets: the only clean complement, the strongest PIM gains, the
    # pre-existing-response cases, and the pair where TruFor is clearly better.
    for row in clean:
        shutil.copyfile(OUT / "heatmaps" / f"{row['pair_id']}.jpg",
                        OUT / "cases" / f"pim_clean_complement_{row['pair_id']}.jpg")
    for row in sorted(higher, key=lambda r: r["pim_iou"] - r["tf_iou"], reverse=True)[:2]:
        shutil.copyfile(OUT / "heatmaps" / f"{row['pair_id']}.jpg",
                        OUT / "cases" / f"pim_higher_iou_{row['pair_id']}.jpg")
    for row in sorted(pim_mask_ge10, key=lambda r: r["pim_mask_high_original"],
                      reverse=True)[:2]:
        shutil.copyfile(OUT / "heatmaps" / f"{row['pair_id']}.jpg",
                        OUT / "cases" / f"pim_preexisting_{row['pair_id']}.jpg")
    worst = min(pair_rows, key=lambda r: r["pim_iou"] - r["tf_iou"])
    shutil.copyfile(OUT / "heatmaps" / f"{worst['pair_id']}.jpg",
                    OUT / "cases" / f"tf_stronger_{worst['pair_id']}.jpg")

    def ids(items):
        return ", ".join(r["pair_id"] for r in items) or "无"

    lines = [
        "# PIM vs TruFor — AutoSplice 盲审 10 对独立评测",
        "",
        "- 输入：§14.14 盲审确认的 10 对 AutoSplice，编辑图与同源未编辑图各 1 张，"
        "共 20 张 JPEG-q95；每张单独推理，mask 只用于离线评分。",
        "- TruFor：官方权重，score>=0.5、map p>=0.5、IoU>=0.1；"
        "PIM：官方权重，无图级 score，只评 map，p>=0.5、IoU>=0.1。",
        f"- 编辑图定位：TruFor **{len(tf_loc)}/10**，PIM **{len(pim_loc)}/10**；"
        f"IoU 均值 **{aggregate['tf_iou_mean']:.3f} vs {aggregate['pim_iou_mean']:.3f}**；"
        f"mask 覆盖率均值 **{aggregate['tf_recall_mean']:.3f} vs "
        f"{aggregate['pim_recall_mean']:.3f}**。",
        "",
        "## 结论",
        "",
        "**在成对定位口径下，PIM 没有补回任何 TruFor 漏检：TruFor 10/10 全部 "
        "IoU>=0.1，PIM 也是 10/10，双方共同漏检 0。**",
        "",
        f"- PIM 在 {len(higher)}/10 对 IoU 更高：{ids(higher)}。"
        "其中 69776 的原图同 mask 区已有 **76.7%** 高响应，增益不能当作编辑"
        "特异证据；53969、62070、68471 的原图同区高响应分别为 0%、0.09%、0%，"
        "增益不是同区预存响应，但仍不构成对级补漏。",
        f"- 较干净的像素级补充是 **{ids(clean)}**：PIM 分别额外覆盖 23.9% 和 "
        "37.6% 的 mask，原图同区高响应仅 0.09% 和 0%；但 TruFor 已经定位这两对"
        "（IoU 0.528 / 0.576），所以也不是“补漏”。",
        f"- TruFor 在 **{worst['pair_id']}** 明显更强（IoU {worst['tf_iou']:.3f} vs "
        f"{worst['pim_iou']:.3f}）；在 39579、54297、51264、45269、53969 的 mask "
        "覆盖率也高于 PIM。",
        "",
        "## 逐对结果",
        "",
        "| pair | mask | TF IoU | PIM IoU | TF 覆盖 | PIM 覆盖 | PIM 额外覆盖 | TF 原图同区 | PIM 原图同区 | TF 原图总 high | PIM 原图总 high | 备注 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in pair_rows:
        lines.append(
            f"| `{r['pair_id']}` | {r['mask_fraction']:.3f} | {r['tf_iou']:.3f} | "
            f"{r['pim_iou']:.3f} | {r['tf_recall']:.3f} | {r['pim_recall']:.3f} | "
            f"{r['pim_only_mask_frac']:.3f} | {r['tf_mask_high_original']:.3f} | "
            f"{r['pim_mask_high_original']:.3f} | {r['tf_original_high']:.3f} | "
            f"{r['pim_original_high']:.3f} | {_note(r)} |")
    lines += [
        "",
        "## 覆盖与补漏",
        "",
        f"- TruFor 独有定位（PIM 漏）：{ids(tf_only)}。",
        f"- PIM 独有定位（补 TruFor 漏）：{ids(pim_only)}。",
        f"- 两者都定位：{ids(both)}。",
        f"- 两者都漏：{ids(neither)}。",
        f"- PIM 编辑特异（原图同区 <10% 且 Δ>=0.2）：{ids(pim_specific)}"
        f"（{len(pim_specific)}/10）。",
        f"- TruFor 编辑特异：{ids(tf_specific)}（{len(tf_specific)}/10）。",
        "",
        "## 原图误响应",
        "",
        f"- PIM 原图总 high>=1%：{ids(pim_orig_ge1)}（均值 "
        f"{aggregate['pim_original_high_mean']:.3f}）；TruFor：{ids(tf_orig_ge1)}"
        f"（均值 {aggregate['tf_original_high_mean']:.3f}）。",
        f"- PIM 原图同 mask 区 high>=10%：{ids(pim_mask_ge10)}；"
        f"TruFor：{ids(tf_mask_ge10)}。",
        f"- PIM 新增原图总响应（PIM>=1% 且 TruFor<1%）：{ids(pim_new_high)}；"
        f"反向 TruFor 新增：{ids(tf_new_high)}。",
        f"- PIM 新增原图同区响应（PIM>=10% 且 TruFor<10%）：{ids(pim_new_mask)}；"
        f"反向 TruFor 新增：{ids(tf_new_mask)}。",
        "",
        "两者都有原图误响应，且方向不完全重合：PIM 在 51264/62070/69776 的"
        "总高响应达到 >=1% 而 TruFor 未达到，TruFor 在 45269/53969/68471/70091 "
        "相反；同 mask 区，PIM 在 69776 新增 76.7% 高响应（TruFor 8.96%），"
        "TruFor 在 68471 新增 24.9%（PIM 0%）。因此 PIM 的少数 IoU 增益不能"
        "直接作为新的编辑证据。",
        "",
        "## 代表案例",
        "",
        "`heatmaps/<pair>.jpg` 为 10 对全量 7 栏图（原图/编辑图/mask/TF 原图/PIM "
        "原图/TF 编辑图/PIM 编辑图，均带 mask 轮廓）；`cases/` 包含：",
        f"- `pim_clean_complement_*`：{ids(clean)}；",
        f"- `pim_higher_iou_*`：PIM IoU 增益最大的两对；",
        f"- `pim_preexisting_*`：原图同区已高响应的 {len(pim_mask_ge10)} 对；",
        f"- `tf_stronger_{worst['pair_id']}.jpg`：TruFor 明显更强的 41234。",
        "",
        "## 是否让 PIM 进入深判按需复核小试",
        "",
        "**不建议。** 本轮 TruFor 在 10/10 对上都已定位，PIM 没有对级补漏；"
        "PIM 的像素级增益在 62070 和 68471 两对较干净，但这两对都已被 TruFor "
        "定位，不能改变判决。PIM 在 69776 的原图同区已有 76.7% 高响应，在 41234 "
        "的 IoU 仅 0.101，接近命中线；其编辑特异 8/10 也低于 TruFor 的 9/10。"
        "深判按需复核的门槛应建立在“TruFor 定位不足/漏检”上，本批 AutoSplice "
        "没有提供这种缺口。",
        "",
        "若未来仍要试，只能限定为：TruFor 已定位但 mask 覆盖不足、PIM 原图同区 "
        "<10%、且 PIM 编辑后 Δ>=0.2；并先在更多样的编辑类型上验证。当前 10 对"
        "不支持把 PIM 接入 Agent。",
        "",
        "## 边界",
        "",
        "只跑 10 对盲审样本、20 张图；未改 Agent/规则/阈值，未训练，FIRST LOOK "
        "保持关闭。样本量小，不能外推总体性能。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(aggregate, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
