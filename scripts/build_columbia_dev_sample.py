#!/usr/bin/env python3
"""Build the Columbia Uncompressed dev sample and q95 inputs.

Selection is based on visible cues in the official spliced images and the
official edgemasks.  No expert scores are read.  The raw TIFFs stay in
dataset/Columbia/raw; only q95 copies and review assets are written here.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
RAW = ROOT / "dataset/Columbia/raw"
OUT = ROOT / "sft_data/columbia_uncompressed_20261201"
Q95 = OUT / "inputs_q95"
MASKS = OUT / "masks"
REVIEW_ASSETS = OUT / "review_assets"

# 15 spliced images chosen from a visual contact-sheet pass over all 180.
SPLICED = [
    ("canong3_canonxt_sub_02", "墙面上出现独立的打印/空调设备，位置和透视与日历、墙面不连续"),
    ("canong3_canonxt_sub_04", "椅子后方插入植物，叶片与椅背/桌面边界突然出现"),
    ("canong3_canonxt_sub_07", "花瓶和花束浮在显示器/桌面之前，底部支撑不清"),
    ("canong3_canonxt_sub_09", "书本叠在显示器顶部和桌面边缘，位置不合常理"),
    ("canong3_canonxt_sub_12", "键盘插入到书页和桌面之间，键盘边界与纸张不连续"),
    ("canong3_canonxt_sub_16", "走廊里出现独立的墙面/标牌内容块，位置与透视突兀"),
    ("canong3_kodakdcs330_sub_01", "桌面出现黄色玩具鸭和绿色胶带座，光影与桌面材质不一致"),
    ("canong3_kodakdcs330_sub_21", "书本悬在走廊地面上方，缺少自然支撑和阴影"),
    ("canong3_kodakdcs330_sub_23", "书本贴在门/墙面处，书本边缘与门框不连续"),
    ("canong3_nikond70_sub_03", "红色中国结贴在公告板前，边缘和阴影与布面不连续"),
    ("canong3_nikond70_sub_15", "蓝色海报/图像覆盖在显示器与墙面交界处，透视不一致"),
    ("canonxt_kodakdcs330_sub_04", "玩具鸭和绿色物体压在花束上，支撑与遮挡关系异常"),
    ("canonxt_kodakdcs330_sub_14", "书架上出现独立植物块，叶片边界与书架/书本不连续"),
    ("nikond70_canonxt_sub_04", "红色中国结和挂饰悬在公告板前，投影/支撑缺失"),
    ("nikond70_kodakdcs330_sub_06", "出口标志旁出现玩具鸭/绿色物体，位置和尺度突兀"),
]

AUTHENTIC = [
    ("canong3_02_sub_02", "单人拍摄的走廊，透视和光照连续"),
    ("canong3_05_sub_01", "窗边植物与室内桌面，自然边界"),
    ("canong3_08_sub_05", "桌面和显示器场景，无拼接对象"),
    ("canonxt_02_sub_01", "显示器与相框的室内桌面"),
    ("canonxt_02_sub_06", "花瓶/花束自然置于桌面"),
    ("canonxt_05_sub_02", "书架和文件夹，物体层级连续"),
    ("nikond70_05_sub_02", "走廊透视与地面纹理连续"),
    ("nikond70_08_sub_01", "出口标志与走廊，边界自然"),
    ("kodakdcs330_02_sub_01", "办公室植物与桌椅，未编辑"),
    ("nikond70_11_sub_04", "窗边桌面和室内光线，未编辑"),
]


def sha256(path: Path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mask_stats(mask_path: Path, image_size):
    a = np.asarray(Image.open(mask_path).convert("RGB")).astype(int)
    h, w = a.shape[:2]
    if (w, h) != image_size:
        raise SystemExit(f"mask/image size mismatch: {mask_path} {w}x{h} vs {image_size}")
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = (R > 140) & (R > G + 60) & (R > B + 60)
    green = (G > 140) & (G > R + 60) & (G > B + 60)
    mx = a.max(axis=2)
    bright = mx >= 235
    camera1 = red
    camera2 = green
    boundary = (red | green) & bright
    def bbox(m):
        ys, xs = np.nonzero(m)
        return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None
    return {
        "width": w, "height": h,
        "camera1_fraction": round(float(camera1.mean()), 6),
        "camera2_fraction": round(float(camera2.mean()), 6),
        "boundary_fraction": round(float(boundary.mean()), 6),
        "camera2_bbox_xyxy": bbox(camera2),
        "boundary_bbox_xyxy": bbox(boundary),
    }


def write_mask(mask_path: Path, kind: str, stem: str, image_size):
    a = np.asarray(Image.open(mask_path).convert("RGB")).astype(int)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = (R > 140) & (R > G + 60) & (R > B + 60)
    green = (G > 140) & (G > R + 60) & (G > B + 60)
    mx = a.max(axis=2)
    if kind == "camera2":
        mask = green
    elif kind == "boundary":
        mask = (red | green) & (mx >= 235)
    else:
        raise ValueError(kind)
    out = MASKS / f"{stem}__{kind}.png"
    Image.fromarray((mask.astype(np.uint8) * 255), "L").save(out)
    return out


def _q95(src: Path, dst: Path):
    image = Image.open(src).convert("RGB")
    dst.parent.mkdir(parents=True, exist_ok=True)
    image.save(dst, "JPEG", quality=95, subsampling=2,
               optimize=False, progressive=False)
    return image.size


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    Q95.mkdir(parents=True, exist_ok=True)
    MASKS.mkdir(parents=True, exist_ok=True)
    REVIEW_ASSETS.mkdir(parents=True, exist_ok=True)
    samples = []
    for split, entries in (("spliced", SPLICED), ("authentic", AUTHENTIC)):
        for stem, reason in entries:
            raw = RAW / ("4cam_splc" if split == "spliced" else "4cam_auth") / f"{stem}.tif"
            if not raw.exists():
                raise SystemExit(f"missing raw: {raw}")
            q = Q95 / f"{stem}__{split}.jpg"
            size = _q95(raw, q)
            item = {
                "sample_id": f"columbia__{stem}__{split}",
                "kind": split,
                "stem": stem,
                "raw_path": str(raw.relative_to(ROOT)),
                "q95_path": str(q.relative_to(ROOT)),
                "width": size[0], "height": size[1],
                "q95_sha256": sha256(q),
                "q95_bytes": q.stat().st_size,
                "selection_reason": reason,
                "source": "Columbia Uncompressed official",
                "official_mask": None,
                "pairing_status": "no_official_same_source_pair",
            }
            if split == "spliced":
                m1 = RAW / "4cam_splc/edgemask" / f"{stem}_edgemask.jpg"
                m3 = RAW / "4cam_splc/edgemask" / f"{stem}_edgemask_3.jpg"
                if not m1.exists():
                    raise SystemExit(f"missing official edgemask: {m1}")
                item["official_mask"] = str(m1.relative_to(ROOT))
                item["official_mask_3"] = str(m3.relative_to(ROOT)) if m3.exists() else None
                item["mask_stats"] = mask_stats(m1, size)
                item["camera2_mask"] = str(write_mask(m1, "camera2", stem, size).relative_to(ROOT))
                item["boundary_mask"] = str(write_mask(m1, "boundary", stem, size).relative_to(ROOT))
                # Review asset: official mask and overlay.
                official_copy = REVIEW_ASSETS / f"{stem}__edgemask.jpg"
                official_copy.write_bytes(m1.read_bytes())
                image = Image.open(q).convert("RGB")
                overlay = np.asarray(image).copy()
                bm = np.asarray(Image.open(ROOT / item["boundary_mask"]).convert("L")) > 0
                overlay[bm] = (0.55 * overlay[bm] + 0.45 * np.array([220, 30, 30])).astype(np.uint8)
                Image.fromarray(overlay, "RGB").save(
                    REVIEW_ASSETS / f"{stem}__overlay.jpg", "JPEG", quality=92)
                item["review_mask"] = str((official_copy).relative_to(ROOT))
                item["review_overlay"] = str((REVIEW_ASSETS / f"{stem}__overlay.jpg").relative_to(ROOT))
            else:
                # Authentic mask is not used for scoring; retain raw path only.
                am = RAW / "4cam_auth/edgemask" / f"{stem}_edgemask.jpg"
                item["official_mask_auth"] = str(am.relative_to(ROOT)) if am.exists() else None
            samples.append(item)
    manifest = {
        "schema": "columbia_uncompressed_dev/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "source": "https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/",
        "license": "research only; no redistribution; cite DVMM/Columbia and Hsu & Chang ICME 2006",
        "selection": "visible cues from official spliced images; no expert scores read",
        "raw_root": str(RAW.relative_to(ROOT)),
        "counts": {"spliced": len(SPLICED), "authentic": len(AUTHENTIC), "total": len(samples)},
        "matching": "official edgemask is source-origin annotation; no official same-source pair mapping was present, so pairing_status is not claimed",
        "samples": samples,
    }
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["sample_id", "kind", "stem", "raw_path", "q95_path", "official_mask",
              "camera2_mask", "boundary_mask", "width", "height", "q95_sha256",
              "selection_reason", "pairing_status"]
    with (OUT / "samples.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for s in samples:
            writer.writerow({k: s.get(k) for k in fields})
    print(json.dumps({"samples": len(samples), "counts": manifest["counts"],
                      "out": str(OUT)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
