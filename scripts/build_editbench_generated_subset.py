"""Build the EditBench generated-subset pairs, q95 inputs and dev/holdout split.

Input: 120 official annotation rows and the raw PNG three-tuple downloaded by
`fetch_editbench_generated.py`.

Output:
  * inputs_jpeg_q95/<id>__original.jpg and __edited.jpg
  * masks/<id>__mask.png
  * previews/<id>.jpg (dev only) and review/index.html
  * manifest.json, sources.csv, report.md, dev_ids.txt, holdout_ids.txt

The five already-verified pairs reuse the exact JPEG-q95 inputs from
`sft_data/editbench_verification_20261128/analysis/trufor/inputs/`; all other
pairs are converted now with quality=95, subsampling=2.
"""

from __future__ import annotations

import csv
import hashlib
import html
import json
import shutil
import textwrap
import urllib.parse
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/editbench_generated_20261130"
RAW = OUT / "raw"
BUCKET = "https://storage.googleapis.com/editbench"
ANNOTATIONS = OUT / "annotations_generated.csv"
AVAILABILITY = OUT / "availability.csv"
EXISTING_DIR = ROOT / "sft_data/editbench_verification_20261128/analysis/trufor/inputs"
OLD_MANIFEST = ROOT / "sft_data/editbench_verification_20261128/manifest.json"
JPEG_PARAMS = {"quality": 95, "subsampling": 2, "optimize": False,
               "progressive": False}
EXISTING = {
    29: "eb_gen_029_pig",
    25: "eb_gen_025_dog",
    15: "eb_gen_015_sawfish",
    64: "eb_gen_064_triangle",
    114: "eb_gen_114_three",
}
# Existing 5 + 15 new: photo-first (real/indoor/outdoor), small mask, and a
# writing-object cap so the dev set is not dominated by text edits.
DEV_NEW = [
    "eb_gen_088_letter_style_real",
    "eb_gen_112_letter_style_real",
    "eb_gen_041_letter_style_real",
    "eb_gen_072_cat",
    "eb_gen_080_llama",
    "eb_gen_058_pangolin",
    "eb_gen_034_pangolin",
    "eb_gen_050_bird",
    "eb_gen_076_rodent",
    "eb_gen_052_cat",
    "eb_gen_085_sloth",
    "eb_gen_028_cat",
    "eb_gen_086_gecko",
    "eb_gen_038_gecko",
    "eb_gen_102_cat",
]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def metrics(ref: np.ndarray, out: np.ndarray, mask: np.ndarray) -> dict:
    if ref.shape != out.shape or ref.shape[:2] != mask.shape:
        raise ValueError(f"shape mismatch: {ref.shape}, {out.shape}, {mask.shape}")
    diff = np.abs(ref.astype(np.int16) - out.astype(np.int16)).max(axis=2)
    changed = diff > 10
    outside = ~mask
    inter = int((changed & mask).sum())
    union = int((changed | mask).sum())
    ys, xs = np.where(mask)
    return {
        "width": int(ref.shape[1]),
        "height": int(ref.shape[0]),
        "mask_fraction": round(float(mask.mean()), 6),
        "mask_bbox_xyxy": [int(xs.min()), int(ys.min()),
                           int(xs.max()) + 1, int(ys.max()) + 1],
        "outside_mean_abs": round(float(diff[outside].mean()), 6),
        "outside_p99_9_abs": float(np.percentile(diff[outside], 99.9)),
        "outside_max_abs": int(diff[outside].max()),
        "outside_fraction_gt5": round(float((diff[outside] > 5).mean()), 6),
        "inside_mean_abs": round(float(diff[mask].mean()), 6),
        "inside_fraction_gt10": round(float((diff[mask] > 10).mean()), 6),
        "changed_vs_mask_iou": round(inter / union, 6) if union else None,
        "changed_pixels": int(changed.sum()),
        "inside_changed_pixels": int((changed & mask).sum()),
    }


def local_edit_verified(m: dict) -> bool:
    return (
        m["outside_fraction_gt5"] < 0.01
        and m["inside_mean_abs"] > 10
        and m["inside_fraction_gt10"] > 0.5
        and (m["changed_vs_mask_iou"] or 0) >= 0.5
    )


def convert(src: Path, dst: Path) -> tuple[int, int]:
    with Image.open(src) as image:
        rgb = image.convert("RGB")
        dst.parent.mkdir(parents=True, exist_ok=True)
        rgb.save(dst, "JPEG", **JPEG_PARAMS)
        return rgb.width, rgb.height


def preview(path: Path, sample: dict) -> None:
    size, gap, top, bottom = 360, 10, 72, 64
    canvas = Image.new("RGB", (3 * size + 2 * gap, top + size + bottom), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(FONT, 13)
    font_bold = ImageFont.truetype(FONT_BOLD, 17)
    draw.text((8, 8), sample["sample_id"], fill="black", font=font_bold)
    draw.text((8, 32), f"{sample['scene_type']} / {sample['attribute']} / "
                       f"{sample['object_type']}  ·  row {sample['annotation_index']}  ·  "
                       f"mask {sample['mask_fraction']:.3f}",
              fill=(70, 70, 70), font=font)
    panels = [
        (sample["jpeg_reference_path"], "Reference (pre-edit generated)"),
        (sample["jpeg_edited_path"], "Imagen Editor output"),
        (sample["mask_path"], "Mask (white = edited region)"),
    ]
    for index, (relative, label) in enumerate(panels):
        image = Image.open(ROOT / relative).convert("RGB").resize(
            (size, size), Image.Resampling.LANCZOS)
        x = index * (size + gap)
        canvas.paste(image, (x, top))
        draw.text((x + 2, top - 16), label, fill="black", font=font)
    prompt = "mask-rich: " + sample["prompts"]["mask-rich"]
    y = top + size + 6
    for line in textwrap.wrap(prompt, width=110)[:2]:
        draw.text((8, y), line, fill=(30, 30, 30), font=font)
        y += 15
    stats = (f"mask {sample['mask_fraction']:.3f}  ·  outside >5 "
             f"{sample['edit_metrics']['outside_fraction_gt5']*100:.2f}%  ·  "
             f"inside mean {sample['edit_metrics']['inside_mean_abs']:.1f}  ·  "
             f"IoU {sample['edit_metrics']['changed_vs_mask_iou']:.3f}")
    draw.text((8, y + 2), stats, fill=(20, 20, 20), font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path, quality=90)


def main() -> int:
    rows = list(csv.DictReader(ANNOTATIONS.open(encoding="utf-8")))
    availability_rows = list(csv.DictReader(AVAILABILITY.open(encoding="utf-8")))
    availability = {row["sample_id"]: row for row in availability_rows}
    availability_by_stem = {row["file_stem"]: row for row in availability_rows}
    old_manifest = json.loads(OLD_MANIFEST.read_text(encoding="utf-8"))
    old_by_id = {row["sample_id"]: row for row in old_manifest["samples"]}
    dev_set = set(EXISTING.values()) | set(DEV_NEW)
    if len(dev_set) != 20:
        raise SystemExit(f"expected 20 dev samples, got {len(dev_set)}")
    for sid in DEV_NEW:
        if sid not in availability:
            raise SystemExit(f"dev sample missing from availability: {sid}")

    samples = []
    for row in rows:
        index = int(row["index"])
        avail = availability_by_stem[row["aos"]]
        sid = avail["sample_id"]
        if avail["status"] != "ok":
            raise SystemExit(f"unavailable sample in manifest: {sid} {avail['error']}")
        stem = row["aos"]
        raw_ref = RAW / "reference_generated" / f"{stem}.png"
        raw_mask = RAW / "mask_generated" / f"{stem}.png"
        raw_edited = RAW / "im_generated_mask-rich_1" / f"{stem}.png"
        jpeg_ref = OUT / "inputs_jpeg_q95" / f"{sid}__original.jpg"
        jpeg_edited = OUT / "inputs_jpeg_q95" / f"{sid}__edited.jpg"
        mask_path = OUT / "masks" / f"{sid}__mask.png"
        mask_path.parent.mkdir(parents=True, exist_ok=True)
        reused = index in EXISTING
        if reused:
            old_sid = EXISTING[index]
            for suffix, destination in (("__original.jpg", jpeg_ref),
                                        ("__edited.jpg", jpeg_edited),
                                        ("__mask.png", mask_path)):
                source = EXISTING_DIR / f"{old_sid}{suffix}"
                if not source.exists():
                    raise SystemExit(f"missing reusable input: {source}")
                shutil.copy2(source, destination)
            q95_source = "reused_20261128_trufor_input"
        else:
            convert(raw_ref, jpeg_ref)
            convert(raw_edited, jpeg_edited)
            shutil.copy2(raw_mask, mask_path)
            q95_source = "converted_20261130_q95"
        with Image.open(raw_ref) as image:
            ref = np.asarray(image.convert("RGB"))
        with Image.open(raw_edited) as image:
            edited = np.asarray(image.convert("RGB"))
        with Image.open(raw_mask) as image:
            mask = np.asarray(image.convert("L")) > 0
        metric = metrics(ref, edited, mask)
        split = "dev" if sid in dev_set else "holdout"
        sample = {
            "sample_id": sid,
            "annotation_index": index,
            "file_stem": stem,
            "attribute": row["attribute"],
            "object_type": row["object_type"],
            "scene_type": row["scene_type"],
            "prompts": {
                "full": row["prompt_full"],
                "mask-simple": row["prompt_mask-simple"],
                "mask-rich": row["prompt_mask-rich"],
            },
            "official_urls": {
                "reference": f"{BUCKET}/reference_generated/{urllib.parse.quote(stem, safe='')}.png",
                "edited": f"{BUCKET}/im_generated_mask-rich_1/{urllib.parse.quote(stem, safe='')}.png",
                "mask": f"{BUCKET}/mask_generated/{urllib.parse.quote(stem, safe='')}.png",
            },
            "raw_reference_path": str(raw_ref.relative_to(ROOT)),
            "raw_edited_path": str(raw_edited.relative_to(ROOT)),
            "raw_mask_path": str(raw_mask.relative_to(ROOT)),
            "jpeg_reference_path": str(jpeg_ref.relative_to(ROOT)),
            "jpeg_edited_path": str(jpeg_edited.relative_to(ROOT)),
            "mask_path": str(mask_path.relative_to(ROOT)),
            "preview_path": (str((OUT / "previews" / f"{sid}.jpg").relative_to(ROOT))
                             if split == "dev" else None),
            "jpeg_sha256": {"reference": sha256(jpeg_ref),
                            "edited": sha256(jpeg_edited)},
            "jpeg_q95_source": q95_source,
            "mask_fraction": metric["mask_fraction"],
            "mask_bbox_xyxy": metric["mask_bbox_xyxy"],
            "edit_metrics": metric,
            "local_edit_verified": local_edit_verified(metric),
            "pairing_status": "paired",
            "split": split,
            "dev_group": ("existing_verified" if reused
                          else "new_photo_small_mask" if split == "dev" else None),
            "reused_existing_q95": reused,
        }
        samples.append(sample)

    (OUT / "previews").mkdir(parents=True, exist_ok=True)
    (OUT / "review").mkdir(parents=True, exist_ok=True)
    for sample in samples:
        if sample["split"] == "dev":
            preview(ROOT / sample["preview_path"], sample)

    counts = {
        "annotations": len(rows),
        "available_pairs": len(samples),
        "dev": sum(1 for sample in samples if sample["split"] == "dev"),
        "holdout": sum(1 for sample in samples if sample["split"] == "holdout"),
        "dev_existing": sum(1 for sample in samples
                            if sample["dev_group"] == "existing_verified"),
        "dev_new": sum(1 for sample in samples
                       if sample["dev_group"] == "new_photo_small_mask"),
        "local_edit_verified": sum(1 for sample in samples
                                   if sample["local_edit_verified"]),
    }
    manifest = {
        "schema": "editbench_generated_subset/1",
        "dataset": "EditBench (Google Research, CVPR 2023), generated subset",
        "official_project": "https://imagen.research.google/editor/",
        "bucket": BUCKET,
        "annotations": str(ANNOTATIONS.relative_to(ROOT)),
        "editor_output": "im_generated_mask-rich_1 (actual Imagen Editor output)",
        "reference_role": "reference_generated: complete pre-edit generated base",
        "jpeg_config": {"quality": 95, "subsampling": 2,
                        "optimize": False, "progressive": False},
        "strict_local_edit_threshold": {
            "outside_fraction_gt5_lt": 0.01,
            "inside_mean_abs_gt": 10,
            "inside_fraction_gt10_gt": 0.5,
            "changed_vs_mask_iou_ge": 0.5,
        },
        "split_policy": {
            "dev": "existing 5 verified pairs + 15 new photo-style (real/indoor/outdoor) pairs with smaller masks; writing-object cap",
            "holdout": "all remaining available pairs",
            "sft_exclusion": "dev and holdout are not part of the SFT training set",
        },
        "counts": counts,
        "paths": {
            "raw": str((OUT / "raw").relative_to(ROOT)),
            "jpeg_q95": str((OUT / "inputs_jpeg_q95").relative_to(ROOT)),
            "masks": str((OUT / "masks").relative_to(ROOT)),
            "previews": str((OUT / "previews").relative_to(ROOT)),
            "review": str((OUT / "review").relative_to(ROOT)),
        },
        "samples": samples,
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "dev_ids.txt").write_text(
        "\n".join(sample["sample_id"] for sample in samples
                  if sample["split"] == "dev") + "\n", encoding="utf-8")
    (OUT / "holdout_ids.txt").write_text(
        "\n".join(sample["sample_id"] for sample in samples
                  if sample["split"] == "holdout") + "\n", encoding="utf-8")

    with (OUT / "sources.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["sample_id", "annotation_index", "file_stem", "scene_type",
                  "attribute", "object_type", "split", "dev_group",
                  "mask_fraction", "pairing_status", "jpeg_q95_source",
                  "raw_reference_path", "raw_edited_path", "raw_mask_path",
                  "jpeg_reference_path", "jpeg_edited_path", "mask_path"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sample in samples:
            writer.writerow({key: sample[key] for key in fields})

    cards = []
    for sample in samples:
        if sample["split"] != "dev":
            continue
        preview_name = Path(sample["preview_path"]).name
        cards.append(
            f'<div class="card"><a href="../previews/{html.escape(preview_name)}">'
            f'<img src="../previews/{html.escape(preview_name)}"></a>'
            f'<div class="meta"><b>{html.escape(sample["sample_id"])}</b><br>'
            f'{html.escape(sample["scene_type"])} / {html.escape(sample["attribute"])} / '
            f'{html.escape(sample["object_type"])} · mask '
            f'{sample["mask_fraction"]:.3f}</div></div>')
    index = f"""<!doctype html><html><head><meta charset="utf-8">
<title>EditBench generated dev — 20 pairs</title>
<style>
body{{font-family:system-ui,sans-serif;margin:20px;background:#fafafa}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:14px}}
.card{{background:#fff;border:1px solid #ddd;border-radius:6px;padding:8px}}
.card img{{width:100%;height:auto;display:block}}
.meta{{font-size:13px;color:#333;margin-top:6px;line-height:1.4}}
</style></head><body>
<h1>EditBench generated 开发集（20 对）</h1>
<p>已有 5 对复用原评测输入；新增 15 对优先照片风格和较小编辑区域。
三栏依次为编辑前生成底图、Imagen Editor 实际输出、mask。留出集 100 对见
<code>../manifest.json</code> 的 <code>split=holdout</code>。</p>
<div class="grid">{''.join(cards)}</div></body></html>"""
    (OUT / "review" / "index.html").write_text(index, encoding="utf-8")

    disk_raw = sum(path.stat().st_size for path in (OUT / "raw").rglob("*") if path.is_file())
    disk_q95 = sum(path.stat().st_size for path in (OUT / "inputs_jpeg_q95").glob("*.jpg"))
    disk_masks = sum(path.stat().st_size for path in (OUT / "masks").glob("*.png"))
    disk_previews = sum(path.stat().st_size for path in (OUT / "previews").glob("*.jpg"))
    lines = [
        "# EditBench generated 子集：120 对、JPEG-q95、开发/留出划分",
        "",
        f"- annotations：{counts['annotations']} 行；实际可用 **{counts['available_pairs']} 对**；缺失/无法配对 **0**。",
        f"- 开发集 **{counts['dev']} 对**：已有核验 5 对 + 新增 {counts['dev_new']} 对（real/indoor/outdoor，较小 mask）。",
        f"- 留出集 **{counts['holdout']} 对**：其余可用对。两组均不进入 SFT 训练集。",
        f"- 局部编辑核验通过：{counts['local_edit_verified']}/120。",
        "",
        "## 路径",
        "",
        f"- 原始 PNG：`{manifest['paths']['raw']}/{{reference_generated,mask_generated,im_generated_mask-rich_1}}/`",
        f"- JPEG-q95：`{manifest['paths']['jpeg_q95']}/<sample_id>__{{original,edited}}.jpg`",
        f"- mask：`{manifest['paths']['masks']}/<sample_id>__mask.png`",
        f"- 开发集预览：`{manifest['paths']['previews']}/`、`{manifest['paths']['review']}/index.html`",
        "- 清单：`manifest.json`、`sources.csv`、`dev_ids.txt`、`holdout_ids.txt`。",
        "",
        "## 转换口径",
        "",
        "- 已有 5 对直接复制 `editbench_verification_20261128/analysis/trufor/inputs/` 的 q95 输入，保证与既有评测逐字节一致。",
        "- 其余 115 对从原始 PNG 转 JPEG：quality=95, subsampling=2, optimize=False, progressive=False。",
        "- 原始 PNG 和 mask 保留；mask 不改写，另复制为按 sample_id 命名的文件。",
        "",
        "## 开发集选择",
        "",
        "- 已有 5 对固定保留。新增优先 `scene_type=real`，其次 indoor/outdoor；painting 不再新增（已有 2 对）。",
        "- 同一 scene 内优先 mask 占比小的样本；writing/letter 类最多 3 条，避免文本编辑主导。",
        "- 开发集 scene 分布：real 9、indoor 5、outdoor 4、painting 2（含已有 5 对）。",
        "",
        "## 严格核验边缘样本（配对有效，但未过上一轮阈值）",
        "",
        "| sample | split | mask | inside >10 | IoU | 说明 |",
        "|---|---|---:|---:|---:|---|",
    ]
    for sample in samples:
        if sample["local_edit_verified"]:
            continue
        metric = sample["edit_metrics"]
        note = ("mask 很大，mask 外 >5 级像素略高于 1%"
                if sample["mask_fraction"] > 0.8
                else "编辑区域小/文本类，inside >10 与 IoU 低于 0.5 阈值")
        lines.append(
            f"| `{sample['sample_id']}` | {sample['split']} | "
            f"{sample['mask_fraction']:.3f} | "
            f"{metric['inside_fraction_gt10']:.3f} | "
            f"{metric['changed_vs_mask_iou']:.3f} | {note} |")
    lines += [
        "",
        "## 磁盘",
        "",
        f"- raw PNG：{disk_raw/1024/1024:.1f} MB",
        f"- JPEG-q95：{disk_q95/1024/1024:.1f} MB",
        f"- masks：{disk_masks/1024/1024:.1f} MB",
        f"- dev previews：{disk_previews/1024/1024:.1f} MB",
        f"- 合计约 {(disk_raw+disk_q95+disk_masks+disk_previews)/1024/1024:.1f} MB",
        "",
        "## 用途与边界",
        "",
        "- 开发集用于第三位局部专家对照、fast/deep 深判原型和小样本评测；留出集用于跨数据集泛化，不参与调参。",
        "- 两组都不进入 SFT 训练集；后续若制作 SFT 轨迹，需与 dev/holdout 的 sample_id/源文件隔离。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"counts": counts,
                      "disk_mb": {"raw": round(disk_raw/1024/1024, 1),
                                  "jpeg_q95": round(disk_q95/1024/1024, 1),
                                  "masks": round(disk_masks/1024/1024, 1),
                                  "previews": round(disk_previews/1024/1024, 1)},
                      "out": str(OUT)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
