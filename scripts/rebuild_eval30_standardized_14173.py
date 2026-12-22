#!/usr/bin/env python3
"""§14.173 rebuild oversized eval30 images into standardized inputs.

- 14 oversized images are read from their original archives/ZIPs, LANCZOS
  downscaled to the shared limit, and encoded once to JPEG-q95/subsampling=2.
- The other 16 images are copied byte-identically.
- Masks for oversized images are nearest-resized; unchanged masks copied.
- Writes dataset/eval30_standardized/{images,masks,inputs.json,offline/truth.json,
  standardization_manifest.{csv,json},standardization_map.json,README.md}.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.standard_eval_input import (  # noqa: E402
    JPEG_QUALITY, JPEG_SUBSAMPLING, MAX_LONG_SIDE, MAX_PIXELS,
    resolve_diffusion_member, sample_id_from_bytes, sha256_bytes,
    standard_size, standardize_image_bytes, standardize_mask,
)


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _read_zip_member(zip_path: Path, member: str) -> bytes:
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        if member not in names:
            # tolerate one prefix difference for AIForge archives
            candidates = [n for n in names if n.endswith("/" + member)
                          or n == member or Path(n).name == Path(member).name]
            if not candidates:
                raise FileNotFoundError(f"{member!r} not in {zip_path}")
            member = candidates[0]
        return zf.read(member)


def _resolve_source(truth: dict, args):
    ds = truth["dataset"]
    sf = truth.get("source_file") or ""
    if ds == "AIForge-Doc-v2":
        member = f"AIForge-Doc-v2.0.2/{sf}"
        return str(args.ai_forge_zip), member, "zip"
    if ds == "FFHQ-FM-GAN":
        return str(args.ffhq_gan_zip), sf, "zip"
    if ds == "FFHQ-FM-Diffusion":
        with zipfile.ZipFile(args.ffhq_dm_zip) as zf:
            names = zf.namelist()
        csv_path, member = resolve_diffusion_member(
            names, args.ffhq_dm_csv, sf)
        return str(args.ffhq_dm_zip), member, f"csv:{csv_path}"
    raise ValueError(f"unknown dataset for source retrieval: {ds}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-dir", type=Path, default=ROOT / "dataset/eval30")
    ap.add_argument("--out-dir", type=Path, default=ROOT / "dataset/eval30_standardized")
    ap.add_argument("--ai-forge-zip", type=Path,
                    default=ROOT / "dataset/AIForge/AIForge-Doc-v2.0.2.zip")
    ap.add_argument("--ffhq-gan-zip", type=Path,
                    default=ROOT / "dataset/FFHQ-FM/test_jpg.zip")
    ap.add_argument("--ffhq-dm-zip", type=Path,
                    default=ROOT / "dataset/FFHQ-FM/test_jpg_dm.zip")
    ap.add_argument("--ffhq-gan-csv", type=Path,
                    default=ROOT / "dataset/FFHQ-FM/Test_jpg_v0.csv")
    ap.add_argument("--ffhq-dm-csv", type=Path,
                    default=ROOT / "dataset/FFHQ-FM/Test_jpg_dm_v0.csv")
    args = ap.parse_args()
    eval_dir = args.eval_dir.resolve()
    out_dir = args.out_dir.resolve()
    (out_dir / "images").mkdir(parents=True, exist_ok=True)
    (out_dir / "masks").mkdir(parents=True, exist_ok=True)
    (out_dir / "offline").mkdir(parents=True, exist_ok=True)

    inputs = json.loads((eval_dir / "inputs.json").read_text(encoding="utf-8"))
    truth = json.loads((eval_dir / "offline/truth.json").read_text(encoding="utf-8"))
    truth_by = {t["sample_id"]: t for t in truth}
    assert len(inputs) == 30 and len(truth) == 30
    batch_by_old = {x["sample_id"]: x["batch"] for x in inputs}
    order_by_old = {x["sample_id"]: i + 1 for i, x in enumerate(inputs)}

    records = []
    map_old_to_new = {}
    truth_updates = {}
    input_updates = []
    resized_count = 0
    for old_sid in [x["sample_id"] for x in inputs]:
        inp = next(x for x in inputs if x["sample_id"] == old_sid)
        t = truth_by[old_sid]
        old_img_path = eval_dir / inp["image"]
        old_img_bytes = old_img_path.read_bytes()
        old_sha = sha256_bytes(old_img_bytes)
        assert old_sha == t["sha256"], f"input sha mismatch {old_sid}"
        assert sample_id_from_bytes(old_img_bytes) == old_sid
        with Image.open(io.BytesIO(old_img_bytes)) as im:
            old_w, old_h = im.size
        nw, nh, scale, resized = standard_size(old_w, old_h)
        entry = {
            "original_sample_id": old_sid,
            "dataset": t["dataset"],
            "source_id": t["source_id"],
            "source_file": t.get("source_file"),
            "group": t["group"],
            "batch": int(batch_by_old[old_sid]),
            "order": int(order_by_old[old_sid]),
            "mask_kind": t.get("mask_kind"),
            "scale": float(scale),
            "resized": bool(resized),
            "original_width": int(old_w),
            "original_height": int(old_h),
            "original_sha256": old_sha,
            "original_image_bytes": len(old_img_bytes),
            "source_archive": None,
            "source_member": None,
        }
        if resized:
            resized_count += 1
            archive, member, how = _resolve_source(t, args)
            if archive.endswith(".zip"):
                raw = _read_zip_member(Path(archive), member)
            else:
                raise RuntimeError(f"unsupported source archive: {archive}")
            std = standardize_image_bytes(raw)
            assert std["resized"] is True
            assert std["width"] == nw and std["height"] == nh
            new_sid = std["sample_id"]
            new_bytes = std["bytes"]
            new_sha = std["sha256"]
            entry.update({
                "source_archive": str(Path(archive).relative_to(ROOT))
                if Path(archive).is_relative_to(ROOT) else archive,
                "source_member": member,
                "source_resolution": f"{std['original_width']}x{std['original_height']}",
            })
        else:
            new_sid = old_sid
            new_bytes = old_img_bytes
            new_sha = old_sha
            entry.update({
                "source_archive": "not_needed_reused_original_jpeg",
                "source_member": inp["image"],
            })
        # Keep original id if somehow new id collides with another old id (not expected).
        if new_sid in map_old_to_new.values() and new_sid != old_sid:
            raise RuntimeError(f"sample_id collision {new_sid}")
        map_old_to_new[old_sid] = new_sid
        out_img = out_dir / "images" / f"{new_sid}.jpg"
        out_img.write_bytes(new_bytes)
        # mask
        mask_old_rel = t.get("mask")
        mask_new_rel = None
        mask_meta = {}
        if mask_old_rel:
            old_mask_path = eval_dir / mask_old_rel
            if resized:
                mres = standardize_mask(old_mask_path, nw, nh)
                out_mask = out_dir / "masks" / f"{new_sid}.png"
                out_mask.write_bytes(mres["bytes"])
                mask_new_rel = f"masks/{new_sid}.png"
                mask_meta = {
                    "mask_original_sha256": mres["original_sha256"],
                    "mask_sha256": mres["sha256"],
                    "mask_pixels_before": mres["mask_pixels_before"],
                    "mask_pixels_after": mres["mask_pixels_after"],
                    "mask_area_ratio_before": mres["mask_area_ratio_before"],
                    "mask_area_ratio_after": mres["mask_area_ratio_after"],
                    "mask_original_width": mres["original_width"],
                    "mask_original_height": mres["original_height"],
                }
            else:
                old_mask_bytes = old_mask_path.read_bytes()
                out_mask = out_dir / "masks" / f"{new_sid}.png"
                out_mask.write_bytes(old_mask_bytes)
                mask_new_rel = f"masks/{new_sid}.png"
                with Image.open(io.BytesIO(old_mask_bytes)) as mm:
                    arr = np.asarray(mm.convert("L"))
                    area = int((arr > 0).sum())
                    mm_w, mm_h = mm.size
                mask_meta = {
                    "mask_original_sha256": sha256_bytes(old_mask_bytes),
                    "mask_sha256": sha256_bytes(old_mask_bytes),
                    "mask_pixels_before": area,
                    "mask_pixels_after": area,
                    "mask_area_ratio_before": area / float(mm_w * mm_h),
                    "mask_area_ratio_after": area / float(mm_w * mm_h),
                    "mask_original_width": mm_w,
                    "mask_original_height": mm_h,
                }
            # verify binary dimensions
            with Image.open(out_mask) as mm:
                arr = np.asarray(mm.convert("L"))
                assert mm.size == (nw, nh), (old_sid, mm.size, (nw, nh))
                assert set(np.unique(arr).tolist()) <= {0, 255}
        entry.update({
            "new_sample_id": new_sid,
            "width": int(nw), "height": int(nh),
            "sha256": new_sha,
            "image_bytes": len(new_bytes),
            "new_image_rel": f"images/{new_sid}.jpg",
            "new_mask_rel": mask_new_rel,
            **mask_meta,
        })
        records.append(entry)
        # updated truth object: preserve order/fields, replace standardized fields
        nt = dict(t)
        nt.update({
            "sample_id": new_sid,
            "original_sample_id": old_sid,
            "width": int(nw),
            "height": int(nh),
            "sha256": new_sha,
            "original_width": int(old_w),
            "original_height": int(old_h),
            "original_sha256": old_sha,
            "scale": float(scale),
            "resized": bool(resized),
            "standardized_input": True,
            "source_archive": entry["source_archive"],
            "source_member": entry["source_member"],
        })
        if mask_new_rel:
            nt["mask"] = mask_new_rel
            nt["mask_sha256"] = mask_meta["mask_sha256"]
            nt["mask_ratio"] = mask_meta["mask_area_ratio_after"]
            nt["original_mask_ratio"] = t.get("mask_ratio")
            nt["original_mask_sha256"] = mask_meta["mask_original_sha256"]
            nt["mask_pixels_before"] = mask_meta["mask_pixels_before"]
            nt["mask_pixels_after"] = mask_meta["mask_pixels_after"]
        else:
            nt["mask"] = None
            nt["mask_sha256"] = None
            nt["mask_ratio"] = None
        truth_updates[old_sid] = nt
        input_updates.append({
            "sample_id": new_sid,
            "original_sample_id": old_sid,
            "image": f"images/{new_sid}.jpg",
            "batch": int(inp["batch"]),
        })
    # preserve original truth order
    truth_new = [truth_updates[t["sample_id"]] for t in truth]
    _write_json(out_dir / "inputs.json", input_updates)
    _write_json(out_dir / "offline/truth.json", truth_new)
    _write_json(out_dir / "standardization_manifest.json", records)
    _write_json(out_dir / "standardization_map.json", {
        "old_to_new": map_old_to_new,
        "resized_old_ids": [r["original_sample_id"] for r in records if r["resized"]],
        "unchanged_old_ids": [r["original_sample_id"] for r in records if not r["resized"]],
        "n_original": len(records), "n_resized": resized_count,
        "n_unchanged": len(records) - resized_count,
        "limits": {"max_long_side": MAX_LONG_SIDE, "max_pixels": MAX_PIXELS,
                   "jpeg_quality": JPEG_QUALITY, "jpeg_subsampling": JPEG_SUBSAMPLING,
                   "resize_algorithm": "LANCZOS", "mask_resize": "NEAREST"},
    })
    # CSV
    fields = []
    for r in records:
        for k in r:
            if k not in fields:
                fields.append(k)
    with (out_dir / "standardization_manifest.csv").open(
            "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in records:
            w.writerow(r)
    # README
    readme = [
        "# eval30 标准评测输入（§14.173）",
        "",
        f"- 原数据目录：`dataset/eval30/`（保留不改）；标准目录：`dataset/eval30_standardized/`。",
        f"- 统一限制：最大长边 {MAX_LONG_SIDE}，最大像素 {MAX_PIXELS}（2048×1152）；仅缩小不放大；LANCZOS；JPEG quality={JPEG_QUALITY} subsampling={JPEG_SUBSAMPLING}。",
        f"- 缩放样本：{resized_count} 张（从原始 AIForge/FFHQ ZIP 重新读取、缩放后一次编码 q95）；未缩放样本：{len(records)-resized_count} 张（字节一致复用）。",
        "- 超限图 GT 掩码：最近邻同步缩放，保持二值 0/255 与 mask_kind；其余掩码字节一致。",
        "- sample_id：新 JPEG 字节 SHA-256 前20位；映射见 `standardization_map.json` 与 `standardization_manifest.csv`。",
        "- 推理请使用 `inputs.json` 生成的匿名 manifest（仅 sample_id/image/batch/order；逐图真值仅离线使用）。",
    ]
    (out_dir / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
    # validation summary
    checks = {
        "n": len(records), "n_resized": resized_count,
        "n_unchanged": len(records) - resized_count,
        "all_within_limits": all(
            max(r["width"], r["height"]) <= MAX_LONG_SIDE and
            r["width"] * r["height"] <= MAX_PIXELS for r in records),
        "unchanged_byte_identical": all(
            r["original_sha256"] == r["sha256"] for r in records if not r["resized"]),
        "resized_different_bytes": all(
            r["original_sha256"] != r["sha256"] for r in records if r["resized"]),
        "batches_preserved": [x["batch"] for x in input_updates] ==
                             [x["batch"] for x in inputs],
        "order_preserved": [r["order"] for r in records] == list(range(1, 31)),
        "labels_preserved": all(
            t["label"] == truth_by[t["original_sample_id"]]["label"] and
            t["local"] == truth_by[t["original_sample_id"]]["local"] and
            t["group"] == truth_by[t["original_sample_id"]]["group"]
            for t in truth_new),
        "truth_order_preserved": [t["original_sample_id"] for t in truth_new] ==
                                  [t["sample_id"] for t in truth],
    }
    _write_json(out_dir / "validation.json", checks)
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    print("resized ids:", [r["original_sample_id"] for r in records if r["resized"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
