#!/usr/bin/env python3
"""§14.200.2 Stage 3: extract selected formal 2000 + reserve 200 from raw
sources (zip/tar/lmdb/nested/file), standardize images/masks, run quality checks.

Image: EXIF orientation applied -> proportional downscale only if needed
(long side <=2048, pixels <=2,359,296) -> single JPEG-q95 (subsampling=2).
Masks: same transform orientation + nearest-neighbour resize; exact binary /
3-level / request-region / polygon-rasterized / weak boundary kept distinct.
No raw data is modified; no model/expert inference.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import io
import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_14200_2 import (ROOT, DS, EXP, OUT, WORK, jload, jwrite, sha256_bytes,
                            status_now)
from source_io_14200_2 import read_desc

SAMPLE_ID_HEX = 20


def _orient_transform(im: Image.Image, orient):
    if orient in (None, 1):
        return im
    op = {
        2: Image.Transpose.FLIP_LEFT_RIGHT,
        3: Image.Transpose.ROTATE_180,
        4: Image.Transpose.FLIP_TOP_BOTTOM,
        5: Image.Transpose.TRANSPOSE,
        6: Image.Transpose.ROTATE_270,
        7: Image.Transpose.TRANSVERSE,
        8: Image.Transpose.ROTATE_90,
    }.get(int(orient))
    if op is None:
        return im
    return im.transpose(op)


def _standard_dim(w, h):
    scale = min(1.0, 2048.0 / max(w, h), math.sqrt(2359296.0 / float(w * h)))
    if scale >= 1.0:
        return int(w), int(h), 1.0, False
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    nw = min(nw, 2048); nh = min(nh, 2048)
    while nw * nh > 2359296:
        if nw >= nh:
            nw -= 1
        else:
            nh -= 1
    return nw, nh, float(scale), True


def _load_polygon_index():
    p = DS / "OpenForensics/Val_poly.json"
    data = json.load(open(p, encoding="utf-8"))
    cats = {c["id"]: c["name"] for c in data["categories"]}
    imgs = {im["id"]: im for im in data["images"]}
    fake_polys = collections.defaultdict(list)
    for a in data["annotations"]:
        if cats.get(a.get("category_id")) != "Fake":
            continue
        segs = []
        seg = a.get("segmentation")
        if isinstance(seg, list):
            for poly in seg:
                if isinstance(poly, list) and len(poly) >= 6:
                    segs.append(poly)
        if not segs and a.get("bbox"):
            x, y, w, h = a["bbox"]
            segs.append([x, y, x + w, y, x + w, y + h, x, y + h])
        fake_polys[a["image_id"]].extend(segs)
    return imgs, fake_polys


def _polygon_mask_bytes(desc, stored_w, stored_h, orient, final_w, final_h, poly_idx):
    imgs, fake_polys = poly_idx
    iid = desc["image_id"]
    im = imgs.get(iid)
    if im is None:
        raise RuntimeError(f"polygon image_id missing {iid}")
    if (im["width"], im["height"]) != (stored_w, stored_h):
        # allow if matches displayed dims
        if (im["width"], im["height"]) != (final_w, final_h):
            raise RuntimeError(f"polygon dims {im['width']}x{im['height']} != image {stored_w}x{stored_h}")
    mask = Image.new("L", (int(im["width"]), int(im["height"])), 0)
    d = ImageDraw.Draw(mask)
    for poly in fake_polys.get(iid, []):
        pts = [(float(poly[i]), float(poly[i + 1])) for i in range(0, len(poly) - 1, 2)]
        if len(pts) >= 3:
            d.polygon(pts, fill=255)
    # If polygon dims equal stored dims and image needed orientation transpose,
    # transpose mask consistently.
    if (mask.size == (stored_w, stored_h)) and orient not in (None, 1):
        mask = _orient_transform(mask, orient)
    if mask.size != (stored_w, stored_h) and mask.size != (final_w, final_h):
        pass
    if mask.size != (final_w, final_h):
        mask = mask.resize((final_w, final_h), Image.Resampling.NEAREST)
    arr = (np.asarray(mask) > 127).astype(np.uint8) * 255
    buf = io.BytesIO()
    Image.fromarray(arr, mode="L").save(buf, format="PNG")
    return buf.getvalue(), arr, "polygon_rasterized"


def _mask_from_bytes(mask_bytes, mask_kind, dataset, meta, stored_w, stored_h,
                     orient, final_w, final_h):
    with Image.open(io.BytesIO(mask_bytes)) as mim:
        mim.load()
        mode = mim.mode
        orig_w, orig_h = mim.size
        orig_exif = mim.getexif().get(274)
        if (orig_w, orig_h) == (stored_w, stored_h):
            dst_w, dst_h = stored_w, stored_h
            mask = mim
        elif (orig_w, orig_h) == (final_w, final_h) and False:
            mask = mim
        else:
            # Many masks have stored dims; if orientation swaps compare against
            # displayed dims too.
            disp = _orient_transform(mim, orient)
            if disp.size == (final_w, final_h) or disp.size == _standard_dim(orig_w, orig_h)[0:2]:
                mask = disp
                dst_w, dst_h = mask.size
            elif (orig_w, orig_h) == (stored_w, stored_h):
                mask = mim
                dst_w, dst_h = stored_w, stored_h
            else:
                raise RuntimeError(
                    f"mask dims {orig_w}x{orig_h} != stored {stored_w}x{stored_h} "
                    f"({dataset} {mask_kind})")
        need_orient = (mask is mim) and (orig_w, orig_h) == (stored_w, stored_h) and orient not in (None, 1)
        if mask_kind == "weak_boundary_edgemask_rgb":
            rgb = mask.convert("RGB")
            if need_orient:
                rgb = _orient_transform(rgb, orient)
            if orient not in (None, 1) and (orig_w, orig_h) != (stored_w, stored_h):
                # if raw displayed dims match, already display-oriented
                pass
            if rgb.size != (final_w, final_h):
                rgb = rgb.resize((final_w, final_h), Image.Resampling.NEAREST)
            buf = io.BytesIO()
            rgb.save(buf, format="PNG")
            arr = np.asarray(rgb)
            nonwhite = (arr < 245).any(axis=2)
            return {
                "png_bytes": buf.getvalue(), "mode": "RGB", "levels": None,
                "fg_pixels": None,
                "weak_nonwhite_pixels": int(nonwhite.sum()),
                "weak_nonwhite_ratio": float(nonwhite.mean()),
                "area_ratio": None,
                "bbox_norm": None,
                "binary": False, "weak": True,
                "mask_kind": "weak_boundary_edgemask_rgb",
                "mask_quality": "weak_boundary",
                "orig_w": orig_w, "orig_h": orig_h, "mask_exif": orig_exif,
            }
        # ---- scalar mask path ----
        if mask is mim and need_orient:
            # operate on raw array then transpose via PIL
            raw_img = mim
            if need_orient:
                raw_img = _orient_transform(raw_img, orient)
            mask = raw_img
        # derive single-channel values
        if mask_kind == "exact_pixel_3level":
            arr0 = np.asarray(mask.convert("L"))
            levels = sorted(int(v) for v in np.unique(arr0))
            if not set(levels) <= {0, 128, 255}:
                # normalize any non-standard intermediate to nearest level? keep & flag via meta
                pass
            g = Image.fromarray(arr0, mode="L")
            if g.size != (final_w, final_h):
                g = g.resize((final_w, final_h), Image.Resampling.NEAREST)
            arr = np.asarray(g)
            buf = io.BytesIO()
            Image.fromarray(arr, mode="L").save(buf, format="PNG")
            fg = arr > 0
            return {
                "png_bytes": buf.getvalue(), "mode": "L", "levels": levels,
                "fg_pixels": int(fg.sum()), "area_ratio": float(fg.mean()),
                "bbox_norm": _bbox_norm(fg), "binary": False, "weak": False,
                "mask_kind": "exact_pixel_3level", "mask_quality": "exact_pixel_3level",
                "orig_w": orig_w, "orig_h": orig_h, "mask_exif": orig_exif,
                "fg_gt127_pixels": int((arr > 127).sum()),
            }
        # binary/request masks
        if mask.mode in ("RGBA", "LA"):
            alpha = np.asarray(mask.getchannel("A"))
            gray = np.asarray(mask.convert("L"))
            raw_arr = alpha if alpha.min() != alpha.max() else gray
            mode_used = "A" if alpha.min() != alpha.max() else "L"
        elif mask.mode == "RGB":
            rgb = np.asarray(mask)
            if mask_kind == "exact_pixel_binary" and dataset == "FFHQ-FM-GAN":
                raw_arr = rgb[:, :, 0]
            else:
                raw_arr = np.asarray(mask.convert("L"))
            mode_used = mask.mode
        else:
            raw_arr = np.asarray(mask.convert("L"))
            mode_used = mask.mode
        vals = sorted(int(v) for v in np.unique(raw_arr))
        if dataset == "CASIA":
            fg_arr = raw_arr > 127
        else:
            fg_arr = raw_arr > 0
        if not fg_arr.any():
            raise RuntimeError(f"empty mask after decode ({dataset} {mask_kind})")
        bin_l = Image.fromarray((fg_arr.astype(np.uint8) * 255), mode="L")
        if bin_l.size != (final_w, final_h):
            bin_l = bin_l.resize((final_w, final_h), Image.Resampling.NEAREST)
        arr = np.asarray(bin_l)
        fg = arr > 127
        if not fg.any():
            raise RuntimeError("empty mask after resize")
        buf = io.BytesIO()
        Image.fromarray(arr, mode="L").save(buf, format="PNG")
        return {
            "png_bytes": buf.getvalue(), "mode": "L", "levels": vals,
            "fg_pixels": int(fg.sum()), "area_ratio": float(fg.mean()),
            "bbox_norm": _bbox_norm(fg), "binary": True, "weak": False,
            "mask_kind": mask_kind, "mask_quality": "exact_pixel" if mask_kind == "exact_pixel_binary" else "request_region",
            "orig_w": orig_w, "orig_h": orig_h, "mask_exif": orig_exif,
            "mask_mode_used": mode_used,
            "threshold_rule": "gt127" if dataset == "CASIA" else "gt0",
        }


def _bbox_norm(bmask: np.ndarray):
    ys, xs = np.nonzero(bmask)
    if len(xs) == 0:
        return None
    h, w = bmask.shape
    return [float(xs.min() / w), float(ys.min() / h),
            float((xs.max() + 1) / w), float((ys.max() + 1) / h)]


def _mask_components(fg: np.ndarray):
    if fg is None or not fg.any():
        return 0, 0
    n, labels, stats, _ = cv2.connectedComponentsWithStats(
        fg.astype(np.uint8), connectivity=8)
    areas = [int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, n)]
    if not areas:
        return 0, 0
    thr = max(4, int(0.0005 * fg.size))
    significant = [a for a in areas if a >= thr]
    return len(areas), len(significant)


def process_item(it, role, poly_idx, out_root, ref_root):
    raw_bytes = read_desc(it["raw"])
    raw_sha = sha256_bytes(raw_bytes)
    with Image.open(io.BytesIO(raw_bytes)) as im:
        im.load()
        exif_orient = im.getexif().get(274)
        stored_w, stored_h = im.size
        orig_format = im.format
        orig_mode = im.mode
        disp = ImageOps.exif_transpose(im).convert("RGB")
        disp_w, disp_h = disp.size
    nw, nh, scale, resized = _standard_dim(disp_w, disp_h)
    if resized:
        rgb = disp.resize((nw, nh), Image.Resampling.LANCZOS)
    else:
        rgb = disp
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=95, subsampling=2,
             optimize=False, progressive=False)
    final_bytes = buf.getvalue()
    final_sha = sha256_bytes(final_bytes)
    sample_id = final_sha[:SAMPLE_ID_HEX]
    # quality stats from standardized image
    arr = np.asarray(Image.open(io.BytesIO(final_bytes)).convert("RGB"))
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY).astype(np.float32)
    gray_std = float(gray.std())
    gray_mean = float(gray.mean())
    img_flags = []
    if gray_std < 2.0:
        img_flags.append("blank_or_near_solid")
    if gray_mean < 12.0:
        img_flags.append("very_dark")
    if gray_mean > 245.0:
        img_flags.append("very_bright")
    if min(disp_w, disp_h) < 96:
        img_flags.append("very_small_dimensions")
    if max(disp_w, disp_h) / max(1, min(disp_w, disp_h)) > 4.0:
        img_flags.append("extreme_aspect_ratio")
    if exif_orient not in (None, 1):
        img_flags.append("exif_orientation_applied")
    mask_rec = None
    mask_bytes = None
    mask_flags = []
    if it.get("mask"):
        mk = it["mask_kind"]
        if mk == "polygon_rasterized":
            mb, arr_m, _ = _polygon_mask_bytes(it["mask"], stored_w, stored_h, exif_orient,
                                                nw, nh, poly_idx)
            fg = arr_m > 127
            if not fg.any():
                raise RuntimeError("empty polygon mask")
            mask_bytes = mb
            levels = [0, 255]
            area = float(fg.mean())
            bbox = _bbox_norm(fg)
            kind_out = "polygon_rasterized"; qual_out = "polygon_rasterized"
            weak = False
        else:
            res = _mask_from_bytes(read_desc(it["mask"]), mk, it["dataset"],
                                   it.get("meta", {}), stored_w, stored_h,
                                   exif_orient, nw, nh)
            mask_bytes = res["png_bytes"]
            fg = None if res["weak"] else (np.asarray(Image.open(io.BytesIO(mask_bytes))) > 0)
            levels = res["levels"]
            area = res["area_ratio"]
            bbox = res["bbox_norm"]
            kind_out = res["mask_kind"]; qual_out = res["mask_quality"]
            weak = res["weak"]
        ncomp = n_sig = 0
        if fg is not None:
            ncomp, n_sig = _mask_components(fg)
            if fg.mean() > 0.95:
                mask_flags.append("mask_near_full")
            if fg.mean() < 0.002:
                mask_flags.append("mask_very_small")
            if fg.mean() > 0.80:
                mask_flags.append("mask_large_gt80pct")
            if n_sig > 1:
                mask_flags.append("mask_multi_region")
            if it["dataset"] == "CASIA" and set(levels or []) != {0, 255}:
                mask_flags.append("mask_nonbinary_minor_normalized_gt127")
            elif it["dataset"] not in ("Korus",) and set(levels or []) not in ({0, 1}, {0, 255}, {0, 1, 255}):
                mask_flags.append("mask_nonbinary_values_normalized")
        # check polygon area vs metadata approximation (only rough)
        if mk == "polygon_rasterized" and it.get("meta", {}).get("fake_area_ratio_approx"):
            apx = float(it["meta"]["fake_area_ratio_approx"])
            if apx > 0 and abs(area - min(1.0, apx * 1.5)) > 0.5:
                mask_flags.append("polygon_area_vs_metadata_large_diff")
        mask_rec = {
            "mask_kind": kind_out, "mask_quality": qual_out, "weak": weak,
            "mask_final_sha256": sha256_bytes(mask_bytes),
            "mask_stream_sha256": sha256_bytes(mask_bytes),
            "mask_original_sha256": sha256_bytes(read_desc(it["mask"])) if it["mask"].get("kind") != "polygon_json" else None,
            "mask_original_width": stored_w if not weak else None,
            "mask_original_height": stored_h if not weak else None,
            "mask_final_width": nw, "mask_final_height": nh,
            "mask_levels": levels, "mask_fg_pixels": int(fg.sum()) if fg is not None else None,
            "mask_area_ratio": round(float(area), 6) if area is not None else None,
            "mask_bbox_norm": bbox,
            "weak_nonwhite_ratio": (round(float(res.get("weak_nonwhite_ratio")), 6)
                                    if it.get("mask_kind") == "weak_boundary_edgemask_rgb" else None),
            "mask_components_total": ncomp, "mask_components_significant": n_sig,
            "multi_region": bool(n_sig > 1),
            "bbox_iou_applicable": not weak,
            "mask_iou_applicable": not weak,
            "localization_quality": qual_out,
        }
    # reference standardization (display only; not model input)
    ref_rec = None
    if it.get("reference"):
        try:
            rb = read_desc(it["reference"])
            with Image.open(io.BytesIO(rb)) as rim:
                rim.load()
                rori = rim.getexif().get(274)
                rw0, rh0 = rim.size
                rr = ImageOps.exif_transpose(rim).convert("RGB")
            rw, rh, _, _ = _standard_dim(rr.size[0], rr.size[1])
            if (rw, rh) != rr.size:
                rr = rr.resize((rw, rh), Image.Resampling.LANCZOS)
            # cap display reference at 1280 long side to keep workbench lean
            mside = max(rw, rh)
            if mside > 1280:
                sc = 1280.0 / mside
                rr = rr.resize((max(1, int(round(rw * sc))), max(1, int(round(rh * sc)))),
                               Image.Resampling.LANCZOS)
            rbuf = io.BytesIO()
            rr.save(rbuf, format="JPEG", quality=88, subsampling=2)
            ref_path = ref_root / role / f"{sample_id}.jpg"
            ref_path.parent.mkdir(parents=True, exist_ok=True)
            ref_path.write_bytes(rbuf.getvalue())
            ref_rec = {
                "ref_available": True, "ref_path": str(ref_path),
                "ref_original_sha256": sha256_bytes(rb),
                "ref_original_width": rw0, "ref_original_height": rh0,
                "ref_display_width": rr.size[0], "ref_display_height": rr.size[1],
                "ref_sha256": sha256_bytes(rbuf.getvalue()),
                "ref_exif_orientation": rori,
            }
        except Exception as exc:  # noqa: BLE001
            ref_rec = {"ref_available": False,
                       "ref_error": f"{type(exc).__name__}: {exc}"}
            img_flags.append("reference_decode_failed")
    else:
        ref_rec = {"ref_available": False}
    # write image/mask
    role_dir = "reserve" if role == "reserve" else ""
    img_out = out_root / role_dir / "images" / f"{sample_id}.jpg" if role_dir else out_root / "images" / f"{sample_id}.jpg"
    img_out.parent.mkdir(parents=True, exist_ok=True)
    img_out.write_bytes(final_bytes)
    mask_out = None
    if mask_bytes is not None:
        mp = (out_root / role_dir / "masks" / f"{sample_id}.png") if role_dir else (out_root / "masks" / f"{sample_id}.png")
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_bytes(mask_bytes)
        mask_out = f"masks/{sample_id}.png" if role == "formal" else f"reserve/masks/{sample_id}.png"
    rec = dict(it)
    rec.update({
        "sample_id": sample_id, "role": role,
        "image": f"images/{sample_id}.jpg" if role == "formal" else f"reserve/images/{sample_id}.jpg",
        "mask_rel": mask_out,
        "original_image_sha256": raw_sha,
        "original_image_bytes": len(raw_bytes),
        "original_width": stored_w, "original_height": stored_h,
        "original_format": orig_format, "original_mode": orig_mode,
        "original_exif_orientation": exif_orient,
        "display_original_width": disp_w, "display_original_height": disp_h,
        "resized": bool(resized), "scale": round(scale, 8),
        "final_width": nw, "final_height": nh,
        "final_image_sha256": final_sha, "final_image_bytes": len(final_bytes),
        "processing": ("resize_lanczos_then_single_jpeg_q95_subsampling2"
                       if resized else "single_jpeg_q95_subsampling2"),
        "image_mean_luma": round(gray_mean, 3), "image_std_luma": round(gray_std, 3),
        "quality_flags": img_flags,
        "mask_qa": mask_rec, "mask_flags": mask_flags,
        "reference_qa": ref_rec,
        "auto_check_status": ("pass" if not (img_flags or mask_flags) else "flagged"),
        "auto_check_flags": sorted(set(img_flags + mask_flags)),
    })
    return rec, final_sha


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selection", type=Path, default=WORK / "selection_raw.json")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--clean", action="store_true")
    args = ap.parse_args()
    sel = jload(args.selection)
    # clean generated output dirs only
    for sub in ("images", "masks", "reserve/images", "reserve/masks"):
        d = OUT / sub
        if d.exists():
            for f in d.iterdir():
                if f.is_file():
                    f.unlink()
        else:
            d.mkdir(parents=True, exist_ok=True)
    ref_root = WORK / "ref_std"
    if ref_root.exists():
        import shutil
        shutil.rmtree(ref_root)
    ref_root.mkdir(parents=True, exist_ok=True)
    # remove stale top-level files in OUT? only manifests/analysis later; keep
    poly_idx = _load_polygon_index()
    errors = []
    out = {"formal": [], "reserve": []}
    all_sids = {}
    for role in ("formal", "reserve"):
        arr = sel[role]
        if args.limit:
            arr = arr[:args.limit]
        print(f"[stage3] {role}: {len(arr)} items", flush=True)
        for i, it in enumerate(arr, start=1):
            try:
                rec, sid = process_item(it, role, poly_idx, OUT, ref_root)
                if sid in all_sids:
                    raise RuntimeError(f"sample_id collision {sid} with {all_sids[sid]} / {rec['candidate_id']}")
                all_sids[sid] = rec["candidate_id"]
                out[role].append(rec)
            except Exception as exc:  # noqa: BLE001
                errors.append({
                    "role": role, "candidate_id": it.get("candidate_id"),
                    "dataset": it.get("dataset"), "source_id": it.get("source_id"),
                    "selection_slot": it.get("selection_slot"),
                    "error": f"{type(exc).__name__}: {exc}",
                })
                print(f"[ERROR] {role} {it.get('candidate_id')}: {type(exc).__name__}: {exc}", flush=True)
            if i % 50 == 0 or i == len(arr):
                print(f"[stage3] {role} {i}/{len(arr)} errors={len(errors)}", flush=True)
    if args.limit:
        jwrite(EXP / "analysis/stage3_limit_debug.json", {
            "limit": args.limit, "formal_n": len(out["formal"]),
            "reserve_n": len(out["reserve"]), "errors": errors})
        print("limit debug written")
        return 1 if errors else 0
    jwrite(WORK / "extracted_records.json", out)
    jwrite(EXP / "analysis/stage3_extraction_errors.json", {
        "schema": "stage3_extraction_errors/1", "created_at": status_now(),
        "errors_n": len(errors), "errors": errors})
    print(json.dumps({"formal": len(out["formal"]), "reserve": len(out["reserve"]),
                      "errors": len(errors), "errors_sample": errors[:10]},
                     ensure_ascii=False, indent=1))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
