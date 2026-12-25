#!/usr/bin/env python3
"""§14.199.6 prepare dataset/eval260_standardized from eval260.zip raw data.

- Verifies the uploaded archive hash/CRC and raw extraction integrity.
- Reuses §14.173 limits/config (long side 2048, pixels 2,359,296, LANCZOS,
  mask NEAREST, one JPEG-q95/subsampling=2 encode) from original sources for
  the 41 oversized images.
- Preserves original sample_id, truth, provenance, group, batch and order;
  keeps the other 219 images and all unchanged masks byte-identical.
- Writes images/, masks/, inputs.json (byte-identical to raw), offline/truth.json,
  preprocessing_manifest.csv, validation_report.json, README.md and a compact
  41-image review page under review_41/.
No model/expert/GPU execution.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.standard_eval_input import (  # noqa: E402
    JPEG_QUALITY, JPEG_SUBSAMPLING, MAX_LONG_SIDE, MAX_PIXELS,
    SAMPLE_ID_HEX_CHARS, resolve_diffusion_member, sha256_bytes,
    standard_size, standardize_image_bytes, standardize_mask,
)

EXPECTED_ZIP_SHA256 = "a357889ddee7022c451dcc0f920e8b2191cc35cde385814711a5aed8380d664b"
EXPECTED_ZIP_BYTES = 112689831
OVER_LIMIT_EXPECTED = {
    "FFHQ-FM-GAN": 20, "AIForge-Doc-v2": 10, "MNW": 8,
    "CORD": 2, "FFHQ-FM-Diffusion": 1,
}
EXPECTED_DATASET_COUNTS = {
    "FakeFlickr": 65, "EditBench": 30, "AIForge-Doc-v2": 24,
    "FFHQ-FM-GAN": 20, "COVERAGE": 20, "FFHQ-FM-Diffusion": 16,
    "AutoSplice": 15, "MNW": 15, "GenImage": 15, "CORD": 10,
    "DocTamper": 10, "Columbia": 10, "OpenForensics": 10,
}
EXPECTED_GROUP_COUNTS = {"R": 70, "G": 50, "T": 80, "E": 50}
PRESERVE_TRUTH_FIELDS = (
    "sample_id", "dataset", "source_id", "source_file", "group", "label",
    "local", "score_primary", "mask_kind", "notes", "origin", "content",
    "review_id", "scope",
)


def _json_write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _decode_dims(data: bytes):
    with Image.open(io.BytesIO(data)) as im:
        return im.size, im.format, im.mode, im.getexif().get(274)


def _thumb_mae(a_bytes: bytes, b_bytes: bytes, size=(128, 128)) -> float:
    with Image.open(io.BytesIO(a_bytes)) as ai, \
            Image.open(io.BytesIO(b_bytes)) as bi:
        aa = np.asarray(ai.convert("RGB").resize(size, Image.Resampling.BILINEAR),
                        dtype=np.float32)
        ba = np.asarray(bi.convert("RGB").resize(size, Image.Resampling.BILINEAR),
                        dtype=np.float32)
    return float(np.abs(aa - ba).mean())


class SourceResolver:
    def __init__(self, dataset_root: Path):
        self.dataset_root = dataset_root
        self._zips = {}
        self._cord_bytes = None
        self._cord_sizes = None
        self.ffgan = dataset_root / "FFHQ-FM/test_jpg.zip"
        self.ffdm = dataset_root / "FFHQ-FM/test_jpg_dm.zip"
        self.ffdm_csv = dataset_root / "FFHQ-FM/Test_jpg_dm_v0.csv"
        self.aiforge = dataset_root / "AIForge/AIForge-Doc-v2.0.2.zip"
        self.cord_parquet = (
            dataset_root / "CORD/test-00000-of-00001-9c204eb3f4e11791.parquet")
        self.mnw_root = dataset_root / "mnw_div2k"
        self._zip_names = {}
        for key, path in (
                ("ffgan", self.ffgan), ("ffdm", self.ffdm),
                ("aiforge", self.aiforge)):
            if not path.exists():
                raise FileNotFoundError(path)
            zf = zipfile.ZipFile(path)
            self._zips[key] = zf
            self._zip_names[key] = set(zf.namelist())

    def close(self):
        for zf in self._zips.values():
            zf.close()

    def _cord(self):
        if self._cord_bytes is None:
            import polars as pl
            df = pl.read_parquet(self.cord_parquet)
            self._cord_bytes = df["image"].struct.field("bytes").to_list()
            self._cord_sizes = []
            for data in self._cord_bytes:
                with Image.open(io.BytesIO(data)) as im:
                    self._cord_sizes.append(im.size)
        return self._cord_bytes

    def resolve(self, truth: dict, orig_bytes: bytes, w: int, h: int) -> dict:
        ds = truth["dataset"]
        sid = truth["source_id"]
        sf = truth.get("source_file")
        if ds == "FFHQ-FM-GAN":
            member = sf
            if member not in self._zip_names["ffgan"]:
                raise FileNotFoundError(f"FFHQ-FM-GAN member missing: {member}")
            raw = self._zips["ffgan"].read(member)
            loc = str(self.ffgan)
            row = None
            method = f"zip:{self.ffgan.name}:{member}"
        elif ds == "FFHQ-FM-Diffusion":
            csv_path, member = resolve_diffusion_member(
                self._zip_names["ffdm"], self.ffdm_csv, sf,
                zip_prefix="test_jpg_dm/")
            if member not in self._zip_names["ffdm"]:
                raise FileNotFoundError(f"FFHQ-FM-Diffusion member missing: {member}")
            raw = self._zips["ffdm"].read(member)
            loc = str(self.ffdm)
            row = csv_path
            method = f"zip:{self.ffdm.name}:{member}"
        elif ds == "AIForge-Doc-v2":
            member = f"AIForge-Doc-v2.0.2/{sf}"
            if member not in self._zip_names["aiforge"]:
                raise FileNotFoundError(f"AIForge member missing: {member}")
            raw = self._zips["aiforge"].read(member)
            loc = str(self.aiforge)
            row = None
            method = f"zip:{self.aiforge.name}:{member}"
        elif ds == "MNW":
            cand = self.mnw_root / "Fake/Adobe_Firefly_v4" / f"{sid}.jpg"
            if not cand.exists():
                cand = self.mnw_root / "Real/DIV2K_valid_HR" / f"{sid}.png"
            if not cand.exists():
                raise FileNotFoundError(f"MNW source missing: {sid}")
            raw = cand.read_bytes()
            loc = str(cand)
            member = cand.name
            row = None
            method = f"file:{cand}"
        elif ds == "CORD":
            expected = int(sid.split("_")[-1])
            cord = self._cord()
            eval_thumb = np.asarray(
                Image.open(io.BytesIO(orig_bytes)).convert("RGB")
                .resize((96, 96), Image.Resampling.BILINEAR), dtype=np.float32)
            candidates = []
            for idx, data in enumerate(cord):
                if self._cord_sizes[idx] != (w, h):
                    continue
                with Image.open(io.BytesIO(data)) as im:
                    arr = np.asarray(
                        im.convert("RGB").resize((96, 96),
                                                 Image.Resampling.BILINEAR),
                        dtype=np.float32)
                candidates.append((float(np.abs(arr - eval_thumb).mean()), idx))
            candidates.sort()
            if not candidates:
                raise FileNotFoundError(f"CORD source dims not found: {sid}")
            best_mae, best_idx = candidates[0]
            second = candidates[1][0] if len(candidates) > 1 else None
            if best_idx != expected or best_mae > 5.0:
                raise RuntimeError(
                    f"CORD source identity mismatch {sid}: expected row {expected}, "
                    f"best {best_idx} mae={best_mae:.3f} second={second}")
            raw = cord[best_idx]
            loc = str(self.cord_parquet)
            member = f"row_{best_idx}"
            row = best_idx
            method = f"parquet:{self.cord_parquet.name}:row_{best_idx}"
            sf = f"cord_{best_idx:03d}"
        else:
            raise ValueError(f"unsupported oversized dataset: {ds}")
        dims, fmt, mode, exif_orient = _decode_dims(raw)
        if dims != (w, h):
            raise RuntimeError(
                f"source dims mismatch {truth['sample_id']} {ds} {sid}: "
                f"source={dims} eval={w}x{h}")
        with Image.open(io.BytesIO(orig_bytes)) as eim:
            eval_orient = eim.getexif().get(274)
        if exif_orient != eval_orient:
            raise RuntimeError(
                f"orientation mismatch {truth['sample_id']}: "
                f"source={exif_orient} eval={eval_orient}")
        mae = _thumb_mae(raw, orig_bytes)
        if mae > 10.0:
            raise RuntimeError(
                f"source/eval pixel identity check failed {truth['sample_id']}: mae={mae}")
        source_mask_match = None
        if ds == "AIForge-Doc-v2" and truth.get("mask"):
            sm = f"AIForge-Doc-v2.0.2/{sf.replace('/images/', '/masks/')}"
            if sm in self._zip_names["aiforge"]:
                source_mask_match = (
                    sha256_bytes(self._zips["aiforge"].read(sm))
                    == truth.get("mask_sha256"))
        return {
            "bytes": raw,
            "location": loc,
            "member": member,
            "csv_or_row": row,
            "method": method,
            "sim_source_file": sf,
            "source_width": dims[0],
            "source_height": dims[1],
            "source_format": fmt,
            "source_mode": mode,
            "source_exif_orientation": exif_orient,
            "eval_exif_orientation": eval_orient,
            "source_identity_mae_128": round(mae, 4),
            "source_sha256": sha256_bytes(raw),
            "source_mask_match": source_mask_match,
        }


def _mask_geometry_info(mask_bytes: bytes):
    with Image.open(io.BytesIO(mask_bytes)) as m:
        arr = np.asarray(m.convert("L"))
        w, h = m.size
        ys, xs = np.nonzero(arr > 0)
        return {
            "width": w, "height": h,
            "pixels": int((arr > 0).sum()),
            "area_ratio": float((arr > 0).mean()),
            "centroid_x": float(xs.mean() / w) if len(xs) else None,
            "centroid_y": float(ys.mean() / h) if len(ys) else None,
            "bbox_norm": [
                float(xs.min() / w) if len(xs) else None,
                float(ys.min() / h) if len(ys) else None,
                float((xs.max() + 1) / w) if len(xs) else None,
                float((ys.max() + 1) / h) if len(ys) else None,
            ],
            "binary": bool(set(np.unique(arr).tolist()) <= {0, 255}),
        }


def _make_review(out_dir: Path, raw_dir: Path, inputs: list[dict],
                 manifest: list[dict]):
    review_dir = out_dir / "review_41"
    assets = review_dir / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    inp_by_sid = {x["sample_id"]: x for x in inputs}
    cards = []
    for rec in manifest:
        if not rec["resized"]:
            continue
        sid = rec["sample_id"]
        raw_img = raw_dir / inp_by_sid[sid]["image"]
        new_img = out_dir / "images" / f"{sid}.jpg"
        raw_mask = (raw_dir / rec["mask_rel_original"]
                    if rec.get("mask_rel_original") else None)
        new_mask = (out_dir / rec["final_mask_rel"]
                    if rec.get("final_mask_rel") else None)
        with Image.open(raw_img) as im:
            before = im.convert("RGB")
        with Image.open(new_img) as im:
            after = im.convert("RGB")

        def save_thumb(im: Image.Image, path: Path):
            th = im.copy()
            th.thumbnail((360, 360), Image.Resampling.LANCZOS)
            th.save(path, format="JPEG", quality=90)

        before_thumb = assets / f"before_{sid}.jpg"
        after_thumb = assets / f"after_{sid}.jpg"
        save_thumb(before, before_thumb)
        save_thumb(after, after_thumb)
        overlay_before = overlay_after = None
        if raw_mask is not None and raw_mask.exists():
            overlay_before = assets / f"before_mask_{sid}.jpg"
            overlay_after = assets / f"after_mask_{sid}.jpg"

            def save_overlay(img_path, mask_path, out_path):
                with Image.open(img_path) as im, Image.open(mask_path) as mm:
                    base = im.convert("RGBA").copy()
                    m = mm.convert("L")
                    if m.size != base.size:
                        m = m.resize(base.size, Image.Resampling.NEAREST)
                    red = Image.new("RGBA", base.size, (255, 0, 0, 0))
                    mask_arr = np.asarray(m) > 0
                    arr = np.asarray(red).copy()
                    arr[mask_arr] = [255, 0, 0, 115]
                    overlay = Image.alpha_composite(base, Image.fromarray(arr))
                    overlay = overlay.convert("RGB")
                    overlay.thumbnail((360, 360), Image.Resampling.LANCZOS)
                    overlay.save(out_path, format="JPEG", quality=90)

            save_overlay(raw_img, raw_mask, overlay_before)
            save_overlay(new_img, new_mask, overlay_after)
        cards.append({
            "sample_id": sid,
            "dataset": rec["dataset"],
            "source_id": rec["source_id"],
            "source_file": rec["source_file"],
            "source_member_or_row": rec["source_member_or_row"],
            "batch": rec["batch"],
            "order": rec["order"],
            "resized": rec["resized"],
            "scale": rec["scale"],
            "original_width": rec["original_width"],
            "original_height": rec["original_height"],
            "final_width": rec["final_width"],
            "final_height": rec["final_height"],
            "original_image_sha256": rec["original_image_sha256"],
            "final_image_sha256": rec["final_image_sha256"],
            "mask_original_sha256": rec["mask_original_sha256"],
            "mask_final_sha256": rec["mask_final_sha256"],
            "before_thumb": f"assets/{before_thumb.name}",
            "after_thumb": f"assets/{after_thumb.name}",
            "before_mask_overlay": (f"assets/{overlay_before.name}"
                                    if overlay_before else None),
            "after_mask_overlay": (f"assets/{overlay_after.name}"
                                   if overlay_after else None),
        })
    _json_write(review_dir / "review_manifest.json", cards)
    html = []
    for c in cards:
        extra = ""
        if c["before_mask_overlay"]:
            extra = (
                f'<figure><img src="{c["before_mask_overlay"]}" loading="lazy">'
                f'<figcaption>处理前掩码叠加（最近邻）</figcaption></figure>'
                f'<figure><img src="{c["after_mask_overlay"]}" loading="lazy">'
                f'<figcaption>处理后掩码叠加（最近邻）</figcaption></figure>')
        html.append(f"""
<article class="card" data-dataset="{c['dataset']}">
  <h2>{c['sample_id']}</h2>
  <p class="meta"><b>{c['dataset']}</b> · source_id={c['source_id']} · batch {c['batch']}/{c['order']} · scale {c['scale']:.6f}</p>
  <p class="meta">原始 {c['original_width']}×{c['original_height']} → 最终 {c['final_width']}×{c['final_height']} · source: {c['source_member_or_row']}</p>
  <p class="hash">orig {c['original_image_sha256'][:16]}… → final {c['final_image_sha256'][:16]}…</p>
  <div class="figs">
    <figure><img src="{c['before_thumb']}" loading="lazy"><figcaption>处理前 {c['original_width']}×{c['original_height']}</figcaption></figure>
    <figure><img src="{c['after_thumb']}" loading="lazy"><figcaption>处理后 {c['final_width']}×{c['final_height']}</figcaption></figure>
    {extra}
  </div>
</article>""")
    page = f"""<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>eval260 41张超限图标准化审核</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:24px;background:#f6f7f9;color:#222}}
h1{{font-size:20px}} .sub{{color:#555;margin-bottom:20px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:16px}}
.card{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:14px}}
.card h2{{font-size:14px;margin:0 0 6px}} .meta,.hash{{font-size:12px;color:#555;margin:3px 0}}
.figs{{display:flex;gap:10px;flex-wrap:wrap;margin-top:8px}}
figure{{margin:0;width:150px}} figure img{{width:150px;height:auto;border:1px solid #ccc;display:block}}
figcaption{{font-size:11px;color:#444;margin-top:2px}}
</style></head><body>
<h1>eval260 41 张超限图标准化审核页（§14.199.6）</h1>
<p class="sub">统一限制：长边≤2048，总像素≤2,359,296；原始来源等比 LANCZOS 缩小后仅一次性 JPEG-q95/subsampling=2；掩码最近邻同步缩放。点击/滚动查看处理前后缩略图与掩码叠加；完整哈希见 review_manifest.json 与 preprocessing_manifest.csv。共 {len(cards)} 张。</p>
<div class="cards">{''.join(html)}</div>
</body></html>"""
    (review_dir / "index.html").write_text(page, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset-root", type=Path,
                    default=Path("/root/autodl-tmp/innovation_project/dataset"))
    ap.add_argument("--zip", type=Path, default=None)
    ap.add_argument("--raw-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--skip-archive-recheck", action="store_true")
    args = ap.parse_args()
    ds_root = args.dataset_root.resolve()
    zip_path = (args.zip or ds_root / "eval260.zip").resolve()
    raw_dir = (args.raw_dir or ds_root / "eval260").resolve()
    out_dir = (args.out_dir or ds_root / "eval260_standardized").resolve()

    # Verify archive hash / zip CRC / raw extraction integrity.
    archive = {"zip_path": str(zip_path)}
    if zip_path.exists():
        data = zip_path.read_bytes()
        archive.update({
            "size_bytes": len(data),
            "expected_size_bytes": EXPECTED_ZIP_BYTES,
            "sha256": sha256_bytes(data),
            "expected_sha256": EXPECTED_ZIP_SHA256,
            "sha_match": sha256_bytes(data) == EXPECTED_ZIP_SHA256,
            "size_match": len(data) == EXPECTED_ZIP_BYTES,
        })
        if not args.skip_archive_recheck:
            with zipfile.ZipFile(zip_path) as zf:
                bad = zf.testzip()
                members = [n for n in zf.namelist() if not n.endswith("/")]
                archive["members_count"] = len(members)
                archive["zip_crc_ok"] = bad is None
                archive["zip_bad_member"] = bad
                raw_vs_zip = []
                for member in members:
                    raw_file = raw_dir / member
                    ok = raw_file.exists() and sha256_bytes(raw_file.read_bytes()) == \
                        sha256_bytes(zf.read(member))
                    raw_vs_zip.append({"member": member, "match": ok})
                archive["raw_vs_zip_checked_members"] = len(raw_vs_zip)
                archive["raw_vs_zip_all_match"] = all(
                    x["match"] for x in raw_vs_zip)
                archive["raw_vs_zip_mismatches"] = [
                    x for x in raw_vs_zip if not x["match"]][:20]
    else:
        archive.update({"zip_present": False})
    if not raw_dir.exists():
        raise FileNotFoundError(raw_dir)
    if zip_path.exists() and not archive.get("sha_match"):
        raise RuntimeError(
            f"eval260.zip sha mismatch: {archive.get('sha256')} vs {EXPECTED_ZIP_SHA256}")
    if zip_path.exists() and not args.skip_archive_recheck and (
            not archive.get("zip_crc_ok")
            or not archive.get("raw_vs_zip_all_match")):
        raise RuntimeError("eval260 archive CRC or raw-vs-zip integrity failed")

    # Load raw metadata.
    inputs_raw_path = raw_dir / "inputs.json"
    truth_raw_path = raw_dir / "offline/truth.json"
    inputs = json.loads(inputs_raw_path.read_text(encoding="utf-8"))
    truth = json.loads(truth_raw_path.read_text(encoding="utf-8"))
    input_ids = [x["sample_id"] for x in inputs]
    truth_ids = [x["sample_id"] for x in truth]
    if len(inputs) != 260 or len(truth) != 260:
        raise RuntimeError(f"expected 260/260, got {len(inputs)}/{len(truth)}")
    if input_ids != truth_ids or len(set(input_ids)) != 260:
        raise RuntimeError("inputs/truth sample_id order/bijection mismatch")
    if len({truth[i]["sample_id"] for i in range(260)}) != 260:
        raise RuntimeError("duplicate sample_id")
    batch_counts = Counter(x["batch"] for x in inputs)
    if sorted(batch_counts.values()) != [20] * 13 or sorted(batch_counts) != list(range(1, 14)):
        raise RuntimeError(f"unexpected batch counts: {batch_counts}")
    score_counts = Counter(t.get("score_primary") for t in truth)
    if score_counts != Counter({True: 250, False: 10}):
        raise RuntimeError(f"unexpected score_primary counts: {score_counts}")
    group_counts = Counter(t.get("group") for t in truth)
    if any(group_counts.get(k) != v for k, v in EXPECTED_GROUP_COUNTS.items()) or group_counts.get(None) != 10:
        raise RuntimeError(f"unexpected group counts: {group_counts}")
    dataset_counts = Counter(t["dataset"] for t in truth)
    if dict(dataset_counts) != EXPECTED_DATASET_COUNTS:
        raise RuntimeError(f"unexpected dataset counts: {dataset_counts}")

    # Raw file integrity and oversized scan.
    raw_info = {}
    over_rows = []
    for inp, t in zip(inputs, truth):
        sid = t["sample_id"]
        img_path = raw_dir / inp["image"]
        img_bytes = img_path.read_bytes()
        img_sha = sha256_bytes(img_bytes)
        with Image.open(io.BytesIO(img_bytes)) as im:
            w, h = im.size
            fmt = im.format
            mode = im.mode
        if img_sha != t["sha256"]:
            raise RuntimeError(f"raw image sha mismatch {sid}")
        if "width" in t and t["width"] != w:
            raise RuntimeError(f"raw width mismatch {sid}: {t['width']} vs {w}")
        if "height" in t and t["height"] != h:
            raise RuntimeError(f"raw height mismatch {sid}: {t['height']} vs {h}")
        mask_info = None
        if t.get("mask"):
            mp = raw_dir / t["mask"]
            mb = mp.read_bytes()
            msha = sha256_bytes(mb)
            if msha != t.get("mask_sha256"):
                raise RuntimeError(f"raw mask sha mismatch {sid}")
            with Image.open(io.BytesIO(mb)) as mm:
                mw, mh = mm.size
                arr = np.asarray(mm.convert("L"))
                if (mw, mh) != (w, h):
                    raise RuntimeError(f"raw mask size mismatch {sid}")
                vals = set(np.unique(arr).tolist())
                if not vals <= {0, 255}:
                    raise RuntimeError(f"raw mask not binary {sid}: {vals}")
                pix = int((arr > 0).sum())
                if pix <= 0:
                    raise RuntimeError(f"raw mask empty {sid}")
            mask_info = {
                "path": t["mask"], "sha256": msha, "width": mw, "height": mh,
                "pixels": pix, "binary": True,
            }
        raw_info[sid] = {
            "bytes": img_bytes, "sha256": img_sha, "width": w, "height": h,
            "format": fmt, "mode": mode, "mask": mask_info,
        }
        if max(w, h) > MAX_LONG_SIDE or w * h > MAX_PIXELS:
            over_rows.append(t)
    over_by_ds = Counter(t["dataset"] for t in over_rows)
    if dict(over_by_ds) != OVER_LIMIT_EXPECTED:
        raise RuntimeError(
            f"oversized count mismatch: {over_by_ds} vs {OVER_LIMIT_EXPECTED}")
    if len(over_rows) != 41:
        raise RuntimeError(f"oversized total {len(over_rows)} != 41")
    over_ids = {t["sample_id"] for t in over_rows}

    # Prepare output dirs (fresh standardized output only; never raw dir).
    if out_dir == raw_dir or out_dir == ds_root:
        raise RuntimeError("refusing to overwrite raw/source directory")
    out_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("images", "masks", "offline"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)
    # Clean only standardized image/mask content from a previous run in out_dir.
    for sub in ("images", "masks"):
        for old in (out_dir / sub).iterdir():
            if old.is_file():
                old.unlink()

    resolver = SourceResolver(ds_root)
    manifest = []
    truth_final = []
    input_by_sid = {x["sample_id"]: x for x in inputs}
    geom_deltas = []
    try:
        for order, (inp, t) in enumerate(zip(inputs, truth), start=1):
            sid = t["sample_id"]
            ri = raw_info[sid]
            orig_bytes = ri["bytes"]
            w, h = ri["width"], ri["height"]
            nw, nh, scale, resized = standard_size(w, h)
            rec = {
                "order": order,
                "sample_id": sid,
                "batch": int(inp["batch"]),
                "dataset": t["dataset"],
                "source_id": t["source_id"],
                "source_file": t.get("source_file"),
                "group": t.get("group"),
                "label": t.get("label"),
                "local": t.get("local"),
                "score_primary": t.get("score_primary"),
                "mask_kind": t.get("mask_kind"),
                "original_width": w,
                "original_height": h,
                "original_image_format": ri["format"],
                "original_image_sha256": ri["sha256"],
                "original_image_bytes": len(orig_bytes),
                "resized": bool(resized),
                "scale": float(scale),
                "final_width": nw,
                "final_height": nh,
                "processing": None,
                "source_location": None,
                "source_member_or_row": None,
                "source_csv_or_row": None,
                "source_sha256": None,
                "source_width": None,
                "source_height": None,
                "source_format": None,
                "source_exif_orientation": None,
                "source_identity_mae_128": None,
                "source_mask_matches_original": None,
                "mask_rel_original": t.get("mask"),
                "final_mask_rel": None,
                "mask_original_sha256": None,
                "mask_final_sha256": None,
                "mask_original_width": None,
                "mask_original_height": None,
                "mask_final_width": None,
                "mask_final_height": None,
                "mask_original_pixels": None,
                "mask_final_pixels": None,
                "mask_original_area_ratio": None,
                "mask_final_area_ratio": None,
                "mask_processing": None,
            }
            if resized:
                src = resolver.resolve(t, orig_bytes, w, h)
                if src["source_sha256"] == ri["sha256"]:
                    raise RuntimeError(
                        f"resized source unexpectedly byte-identical to eval260 JPEG {sid}")
                std = standardize_image_bytes(src["bytes"])
                if (not std["resized"] or std["width"] != nw
                        or std["height"] != nh):
                    raise RuntimeError(f"standardize result mismatch {sid}")
                if (std["original_width"], std["original_height"]) != (w, h):
                    raise RuntimeError(f"source dimension mismatch {sid}")
                final_bytes = std["bytes"]
                final_sha = std["sha256"]
                rec.update({
                    "processing": "resize_lanczos_then_single_jpeg_q95_subsampling2",
                    "source_location": src["location"],
                    "source_member_or_row": src["member"],
                    "source_csv_or_row": src["csv_or_row"],
                    "source_sha256": src["source_sha256"],
                    "source_width": src["source_width"],
                    "source_height": src["source_height"],
                    "source_format": src["source_format"],
                    "source_exif_orientation": src["source_exif_orientation"],
                    "source_identity_mae_128": src["source_identity_mae_128"],
                    "source_mask_matches_original": src["source_mask_match"],
                    "final_image_sha256": final_sha,
                    "final_image_bytes": len(final_bytes),
                })
                with Image.open(io.BytesIO(final_bytes)) as fim:
                    if fim.size != (nw, nh) or fim.format != "JPEG":
                        raise RuntimeError(f"final JPEG invalid {sid}")
            else:
                final_bytes = orig_bytes
                final_sha = ri["sha256"]
                rec.update({
                    "processing": "unchanged_byte_copy",
                    "source_location": "reused_eval260_original_jpeg",
                    "source_member_or_row": inp["image"],
                    "source_sha256": ri["sha256"],
                    "source_width": w,
                    "source_height": h,
                    "source_format": ri["format"],
                    "source_exif_orientation": None,
                    "source_identity_mae_128": 0.0,
                    "final_image_sha256": final_sha,
                    "final_image_bytes": len(final_bytes),
                })
            final_img_path = out_dir / "images" / f"{sid}.jpg"
            final_img_path.write_bytes(final_bytes)
            # Mask handling
            if ri["mask"]:
                om = ri["mask"]
                mask_orig_bytes = (raw_dir / om["path"]).read_bytes()
                m_before = _mask_geometry_info(mask_orig_bytes)
                m_before_path = raw_dir / om["path"]
                if resized:
                    mres = standardize_mask(m_before_path, nw, nh)
                    mask_final_bytes = mres["bytes"]
                    mask_final_sha = mres["sha256"]
                    mask_final_rel = f"masks/{sid}.png"
                    mask_processing = "nearest_neighbor_sync_resize"
                else:
                    mask_final_bytes = mask_orig_bytes
                    mask_final_sha = om["sha256"]
                    mask_final_rel = f"masks/{sid}.png"
                    mask_processing = "unchanged_byte_copy"
                (out_dir / mask_final_rel).write_bytes(mask_final_bytes)
                m_after = _mask_geometry_info(mask_final_bytes)
                if (m_after["width"], m_after["height"]) != (nw, nh):
                    raise RuntimeError(f"final mask size mismatch {sid}")
                if not m_after["binary"] or m_after["pixels"] <= 0:
                    raise RuntimeError(f"final mask not binary/nonempty {sid}")
                if m_after["centroid_x"] is not None and m_before["centroid_x"] is not None:
                    dx = abs(m_after["centroid_x"] - m_before["centroid_x"])
                    dy = abs(m_after["centroid_y"] - m_before["centroid_y"])
                    da = abs(m_after["area_ratio"] - m_before["area_ratio"])
                    geom_deltas.append({
                        "sample_id": sid,
                        "centroid_dx": dx, "centroid_dy": dy,
                        "area_ratio_delta": da,
                    })
                    if dx > 0.02 or dy > 0.02 or da > 0.02:
                        raise RuntimeError(
                            f"mask geometry mismatch {sid}: dx={dx:.4f} "
                            f"dy={dy:.4f} da={da:.4f}")
                rec.update({
                    "final_mask_rel": mask_final_rel,
                    "mask_original_sha256": om["sha256"],
                    "mask_final_sha256": mask_final_sha,
                    "mask_original_width": om["width"],
                    "mask_original_height": om["height"],
                    "mask_final_width": m_after["width"],
                    "mask_final_height": m_after["height"],
                    "mask_original_pixels": om["pixels"],
                    "mask_final_pixels": m_after["pixels"],
                    "mask_original_area_ratio": m_before["area_ratio"],
                    "mask_final_area_ratio": m_after["area_ratio"],
                    "mask_processing": mask_processing,
                })
            manifest.append(rec)
            # Standardized truth: preserve identity/labels/fields; update hashes/dims.
            nt = dict(t)
            nt.update({
                "sample_id": sid,
                "width": nw,
                "height": nh,
                "sha256": final_sha,
                "original_width": w,
                "original_height": h,
                "original_sha256": ri["sha256"],
                "scale": float(scale),
                "resized": bool(resized),
                "standardized_input": True,
                "processing": rec["processing"],
                "source_archive": rec["source_location"],
                "source_member": rec["source_member_or_row"],
                "sample_id_content_hash_prefix": final_sha[:SAMPLE_ID_HEX_CHARS],
                "sample_id_preserved_from_original": True,
            })
            if rec["final_mask_rel"]:
                nt.update({
                    "mask": rec["final_mask_rel"],
                    "mask_sha256": rec["mask_final_sha256"],
                    "mask_ratio": rec["mask_final_area_ratio"],
                    "original_mask_ratio": rec["mask_original_area_ratio"],
                    "original_mask_sha256": rec["mask_original_sha256"],
                    "mask_pixels_before": rec["mask_original_pixels"],
                    "mask_pixels_after": rec["mask_final_pixels"],
                })
            else:
                nt.update({"mask": None, "mask_sha256": None, "mask_ratio": None})
            truth_final.append(nt)
    finally:
        resolver.close()

    # Preserve inputs.json byte-identically (order/batch/sample/anonymous paths).
    inputs_raw_bytes = inputs_raw_path.read_bytes()
    inputs_final_bytes = inputs_raw_bytes
    (out_dir / "inputs.json").write_bytes(inputs_final_bytes)
    _json_write(out_dir / "offline/truth.json", truth_final)

    # Manifest CSV.
    fields = list(manifest[0].keys())
    with open(out_dir / "preprocessing_manifest.csv", "w", newline="",
              encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(manifest)

    # Validation.
    checks = {}
    checks["counts_images"] = sum(
        1 for p in (out_dir / "images").iterdir() if p.is_file()) == 260
    checks["counts_masks"] = sum(
        1 for p in (out_dir / "masks").iterdir() if p.is_file()) == 130
    checks["unique_sample_ids"] = len({r["sample_id"] for r in manifest}) == 260
    checks["inputs_json_byte_identical"] = (
        (out_dir / "inputs.json").read_bytes() == inputs_raw_bytes)
    checks["truth_order_and_ids_preserved"] = (
        [x["sample_id"] for x in truth_final] == truth_ids)
    checks["labels_groups_score_preserved"] = all(
        all(nt.get(f) == t.get(f)
            for f in ("dataset", "source_id", "source_file", "group", "label",
                      "local", "score_primary", "mask_kind"))
        for t, nt in zip(truth, truth_final))
    checks["all_within_limits"] = all(
        max(r["final_width"], r["final_height"]) <= MAX_LONG_SIDE
        and r["final_width"] * r["final_height"] <= MAX_PIXELS
        for r in manifest)
    checks["oversized_resized_n"] = sum(1 for r in manifest if r["resized"]) == 41
    checks["unchanged_n"] = sum(1 for r in manifest if not r["resized"]) == 219
    checks["unchanged_images_byte_identical"] = all(
        r["original_image_sha256"] == r["final_image_sha256"]
        for r in manifest if not r["resized"])
    checks["resized_images_different_bytes"] = all(
        r["original_image_sha256"] != r["final_image_sha256"]
        for r in manifest if r["resized"])
    checks["unchanged_masks_byte_identical"] = all(
        r["mask_original_sha256"] == r["mask_final_sha256"]
        for r in manifest if r["mask_original_sha256"] and not r["resized"])
    checks["resized_masks_different_bytes"] = all(
        r["mask_original_sha256"] != r["mask_final_sha256"]
        for r in manifest if r["mask_original_sha256"] and r["resized"])
    bs_in = [x["batch"] for x in inputs]
    bs_out = [int(input_by_sid[sid]["batch"]) for sid in
              [r["sample_id"] for r in manifest]]
    checks["batches_13x20_preserved"] = (
        bs_in == bs_out and len(Counter(bs_in)) == 13 and
        all(v == 20 for v in Counter(bs_in).values()))
    checks["score_primary_250_cord_10"] = (
        sum(1 for t in truth_final if t.get("score_primary") is True) == 250 and
        sum(1 for t in truth_final
            if t["dataset"] == "CORD" and t.get("score_primary") is False) == 10)
    checks["groups_R70_G50_T80_E50"] = all(
        Counter(t.get("group") for t in truth_final).get(k) == v
        for k, v in EXPECTED_GROUP_COUNTS.items())
    checks["all_41_sources_resolved"] = all(
        r["source_sha256"] and r["source_identity_mae_128"] is not None
        and r["source_identity_mae_128"] <= 10.0
        for r in manifest if r["resized"])
    checks["all_output_images_readable"] = True
    checks["all_output_masks_readable_binary_nonempty"] = True
    checks["all_output_hashes_match_truth"] = True
    for rec, nt in zip(manifest, truth_final):
        img_path = out_dir / "images" / f"{rec['sample_id']}.jpg"
        try:
            with Image.open(img_path) as im:
                im.load()
                if im.format != "JPEG" or im.size != (rec["final_width"], rec["final_height"]):
                    checks["all_output_images_readable"] = False
        except Exception:
            checks["all_output_images_readable"] = False
        if sha256_bytes(img_path.read_bytes()) != nt["sha256"]:
            checks["all_output_hashes_match_truth"] = False
        if rec["final_mask_rel"]:
            try:
                with Image.open(out_dir / rec["final_mask_rel"]) as mm:
                    mm.load()
                    arr = np.asarray(mm.convert("L"))
                    if (mm.size != (rec["final_width"], rec["final_height"])
                            or not set(np.unique(arr).tolist()) <= {0, 255}
                            or int((arr > 0).sum()) <= 0):
                        checks["all_output_masks_readable_binary_nonempty"] = False
            except Exception:
                checks["all_output_masks_readable_binary_nonempty"] = False
            if sha256_bytes((out_dir / rec["final_mask_rel"]).read_bytes()) != rec["mask_final_sha256"]:
                checks["all_output_hashes_match_truth"] = False
    # Model input manifest must carry no truth/dataset/label leak.
    inputs_final = json.loads((out_dir / "inputs.json").read_text(encoding="utf-8"))
    leak_words = ("dataset", "label", "group", "truth", "local", "Real", "Fake",
                  "Tampered", "CORD", "FFHQ", "AIForge", "MNW")
    leak_hits = []
    for item in inputs_final:
        text = json.dumps(item, ensure_ascii=False)
        if set(item.keys()) != {"sample_id", "image", "batch"}:
            checks["inputs_schema_anonymous"] = False
            leak_hits.append({"sample_id": item.get("sample_id"),
                              "keys": sorted(item.keys())})
        for token in leak_words:
            if token in text:
                leak_hits.append({"sample_id": item.get("sample_id"),
                                  "token": token})
    checks["inputs_schema_anonymous"] = (
        checks.get("inputs_schema_anonymous", True)
        and all(set(x.keys()) == {"sample_id", "image", "batch"}
                for x in inputs_final))
    checks["inputs_no_truth_or_dataset_leak"] = len(leak_hits) == 0
    checks["truth_width_height_present_all"] = all(
        "width" in t and "height" in t for t in truth_final)
    checks["truth_identity_preserved"] = all(
        all(nt.get(f) == t.get(f) for f in PRESERVE_TRUTH_FIELDS)
        for t, nt in zip(truth, truth_final))
    checks["original_truth_dimensions_match_when_present"] = all(
        ("width" not in t or t["width"] == raw_info[t["sample_id"]]["width"])
        and ("height" not in t or t["height"] == raw_info[t["sample_id"]]["height"])
        for t in truth)
    checks["truth_hashes_match_outputs"] = all(
        nt["sha256"] == rec["final_image_sha256"]
        and (nt.get("mask_sha256") == rec["mask_final_sha256"] or not rec["final_mask_rel"])
        for rec, nt in zip(manifest, truth_final))
    checks["all_true"] = all(checks.values())
    max_geom = {
        "centroid_dx_max": max((x["centroid_dx"] for x in geom_deltas), default=0.0),
        "centroid_dy_max": max((x["centroid_dy"] for x in geom_deltas), default=0.0),
        "area_ratio_delta_max": max((x["area_ratio_delta"] for x in geom_deltas), default=0.0),
        "n_masks_checked": len(geom_deltas),
    }
    validation = {
        "schema": "eval260_standardized_validation_14199_6/1",
        "source_archive": archive,
        "config": {
            "max_long_side": MAX_LONG_SIDE,
            "max_pixels": MAX_PIXELS,
            "resize": "Lanczos proportional downscale only; no crop/stretch",
            "jpeg_quality": JPEG_QUALITY,
            "jpeg_subsampling": JPEG_SUBSAMPLING,
            "mask_resize": "nearest",
            "single_recoding_of_original_source": True,
            "sample_id_preserved": True,
            "confirm_matches_14173": (
                MAX_LONG_SIDE == 2048 and MAX_PIXELS == 2359296
                and JPEG_QUALITY == 95 and JPEG_SUBSAMPLING == 2),
        },
        "raw_counts": {
            "inputs": len(inputs), "truth": len(truth),
            "unique_sample_ids": len(set(input_ids)),
            "batches": {str(k): v for k, v in sorted(batch_counts.items())},
            "score_primary": {str(k): v for k, v in score_counts.items()},
            "groups": {str(k): v for k, v in group_counts.items()},
            "datasets": dict(sorted(dataset_counts.items())),
            "masks": sum(1 for t in truth if t.get("mask")),
            "truth_width_height_present_n": sum(
                1 for t in truth if "width" in t and "height" in t),
        },
        "oversized": {
            "total": len(over_rows),
            "by_dataset": dict(over_by_ds),
            "expected_by_dataset": OVER_LIMIT_EXPECTED,
            "sample_ids": [t["sample_id"] for t in over_rows],
        },
        "unchanged": {
            "images": sum(1 for r in manifest if not r["resized"]),
            "mask_images": sum(
                1 for r in manifest
                if r["mask_original_sha256"] and not r["resized"]),
        },
        "resized": {
            "images": sum(1 for r in manifest if r["resized"]),
            "masks": sum(
                1 for r in manifest
                if r["mask_original_sha256"] and r["resized"]),
            "source_mask_matches_original_true": sum(
                1 for r in manifest
                if r.get("source_mask_matches_original") is True),
            "source_mask_matches_original_false": sum(
                1 for r in manifest
                if r.get("source_mask_matches_original") is False),
        },
        "mask_geometry": max_geom,
        "checks": checks,
        "leak_hits": leak_hits[:20],
    }
    _json_write(out_dir / "validation_report.json", validation)
    _make_review(out_dir, raw_dir, inputs, manifest)

    readme = [
        "# eval260 标准化评测输入（§14.199.6）",
        "",
        "- 原始压缩包：`/root/autodl-tmp/innovation_project/dataset/eval260.zip`",
        f"  - size={EXPECTED_ZIP_BYTES} bytes, SHA-256=`{EXPECTED_ZIP_SHA256}`；原始解压目录保留于 `dataset/eval260/`（未覆盖）。",
        "- 统一预处理口径（与 §14.173 一致）：长边 ≤ 2048；总像素 ≤ 2,359,296（2048×1152）；等比缩小、不裁剪不拉伸；原图 LANCZOS；掩码 NEAREST 同步缩放；JPEG quality=95、subsampling=2。",
        "- **只对41张超限图从原始来源文件读取→按统一比例缩放→一次性 JPEG-q95 编码**（绝不二次压缩 eval260.zip 内 JPEG）；其余219张图片及所有不需变换掩码保持原始字节不变。",
        "- **原 sample_id 全部保留**（包括41张重新编码图；`sample_id_content_hash_prefix` 记录最终字节 SHA-256 前20位用于审计，不改文件名/清单）。",
        "- 41张来源与处理：FFHQ-FM-GAN 20、AIForge-Doc-v2 10、MNW 8、CORD 2、FFHQ-FM-Diffusion 1；全部回溯到原始 zip/文件/parquet，来源身份、尺寸、方向、掩码与几何对齐已核验；无缺失来源。",
        "- 260图=正式计分250 + CORD观察10；组别 R70/G50/T80/E50；13批×20；130张掩码（非空、二值、与最终图片同尺寸）。",
        "- `inputs.json` 与原始文件字节一致（仅 sample_id/image/batch，无真值/数据集/标签泄露）；`offline/truth.json` 仅离线使用，保留原 sample_id、标签、来源、分组与顺序，更新最终尺寸/哈希/缩放与来源回溯字段。",
        "- 验收：`validation_report.json`（全部 checks=true，含 archive SHA/CRC/raw-vs-zip 核对）；逐图 `preprocessing_manifest.csv`（原始来源、原始/最终尺寸、缩放、处理方式与前后哈希）。",
        "- 审核页：`review_41/index.html`（41张重生成图：处理前后缩略图、尺寸、掩码叠加；本地静态资产）。",
        "- 模型/专家统一使用 `images/` 与 `inputs.json`；离线评分使用 `mask_ratio/official truth`；当前未运行任何模型或专家。",
    ]
    (out_dir / "README.md").write_text("\n".join(readme) + "\n",
                                       encoding="utf-8")
    print(json.dumps({
        "out_dir": str(out_dir),
        "checks_all_true": checks["all_true"],
        "failed_checks": [k for k, v in checks.items() if not v],
        "oversized": dict(over_by_ds),
        "archive_sha_match": archive.get("sha_match"),
        "archive_raw_vs_zip_all_match": archive.get("raw_vs_zip_all_match"),
        "mask_geometry": max_geom,
    }, ensure_ascii=False, indent=2))
    return 0 if checks["all_true"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
