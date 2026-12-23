"""Reusable standardized evaluation-input preparation (plan §14.173).

Pipeline (shared by experts and MLLMs, and reusable for later 260/2000-image
evaluation):

    original image -> proportional downscale if over limit -> JPEG-q95
    (subsampling=2) -> standardized evaluation input

Limits: max long side 2048; max total pixels 2,359,296 (=2048*1152).
No upscaling.  Scale formula:
    scale = min(1, 2048/max(W, H), sqrt(2359296/(W*H)))
Resize algorithm: LANCZOS.  Masks: nearest-neighbour, binary preserved.
`sample_id` rule (existing §14.173): first 20 hex chars of SHA-256 of the
standardized JPEG bytes.
"""
from __future__ import annotations

import hashlib
import io
import math
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

from PIL import Image
import numpy as np

MAX_LONG_SIDE = 2048
MAX_PIXELS = 2_359_296  # 2048 * 1152
JPEG_QUALITY = 95
JPEG_SUBSAMPLING = 2
SAMPLE_ID_HEX_CHARS = 20


def scale_factor(width: int, height: int) -> float:
    """Return scale factor in (0, 1]; 1.0 means no resize."""
    if width <= 0 or height <= 0:
        raise ValueError(f"invalid image dimensions: {width}x{height}")
    return min(
        1.0,
        MAX_LONG_SIDE / float(max(width, height)),
        math.sqrt(MAX_PIXELS / float(width * height)),
    )


def standard_size(width: int, height: int) -> tuple[int, int, float, bool]:
    """Return (new_width, new_height, scale, resized)."""
    scale = scale_factor(width, height)
    if scale >= 1.0:
        return int(width), int(height), 1.0, False
    nw = max(1, int(round(width * scale)))
    nh = max(1, int(round(height * scale)))
    # Guard against rounding pushing just over either hard limit.
    nw = min(nw, MAX_LONG_SIDE)
    nh = min(nh, MAX_LONG_SIDE)
    while nw * nh > MAX_PIXELS:
        if nw >= nh:
            nw -= 1
        else:
            nh -= 1
        if nw < 1 or nh < 1:
            raise ValueError(f"cannot fit {width}x{height} into limits")
    return nw, nh, float(scale), True


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sample_id_from_bytes(data: bytes) -> str:
    """Existing anonymous sample-id rule: sha256(jpeg)[:20]."""
    return sha256_bytes(data)[:SAMPLE_ID_HEX_CHARS]


def standardize_image_bytes(raw_bytes: bytes) -> dict:
    """Decode one source image, downscale if needed, encode JPEG-q95.

    Returns dict with standardized JPEG bytes, dimensions/scale/hashes and
    source dimensions.  Non-oversized images still go through JPEG encoding
    only when this function is called; callers that need byte-identical reuse
    should call `standard_size` first and copy the existing file.
    """
    with Image.open(io.BytesIO(raw_bytes)) as im:
        orig_format = im.format
        orig_mode = im.mode
        src_w, src_h = im.size
        nw, nh, scale, resized = standard_size(src_w, src_h)
        rgb = im.convert("RGB")
        if resized:
            rgb = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=JPEG_QUALITY,
                 subsampling=JPEG_SUBSAMPLING)
        out_bytes = buf.getvalue()
    return {
        "bytes": out_bytes,
        "original_width": int(src_w),
        "original_height": int(src_h),
        "width": int(nw),
        "height": int(nh),
        "scale": float(scale),
        "resized": bool(resized),
        "original_format": orig_format,
        "original_mode": orig_mode,
        "original_sha256": sha256_bytes(raw_bytes),
        "sha256": sha256_bytes(out_bytes),
        "sample_id": sample_id_from_bytes(out_bytes),
        "bytes_size": len(out_bytes),
    }


def standardize_image_file(path: Path | str) -> dict:
    return standardize_image_bytes(Path(path).read_bytes())


def standardize_mask(mask_path: Path | str,
                     new_width: int, new_height: int) -> dict:
    """Resize an existing binary mask with nearest interpolation.

    Returns new PNG bytes, resized mask and area stats.  Mask stays strictly
    binary (0/255); original mask_kind is preserved by the caller.
    """
    with Image.open(mask_path) as m:
        src_w, src_h = m.size
        arr = np.asarray(m.convert("L"))
        before = int((arr > 0).sum())
        gray = m.convert("L")
        if gray.size != (new_width, new_height):
            gray = gray.resize((new_width, new_height),
                               Image.Resampling.NEAREST)
        out_arr = (np.asarray(gray) > 0).astype(np.uint8) * 255
    after = int((out_arr > 0).sum())
    buf = io.BytesIO()
    Image.fromarray(out_arr, mode="L").save(buf, format="PNG")
    out_bytes = buf.getvalue()
    return {
        "bytes": out_bytes,
        "original_width": int(src_w),
        "original_height": int(src_h),
        "width": int(new_width),
        "height": int(new_height),
        "mask_pixels_before": before,
        "mask_pixels_after": after,
        "mask_area_ratio_before": (before / float(src_w * src_h)
                                   if src_w and src_h else None),
        "mask_area_ratio_after": (after / float(new_width * new_height)
                                  if new_width and new_height else None),
        "sha256": sha256_bytes(out_bytes),
        "original_sha256": sha256_bytes(Path(mask_path).read_bytes()),
    }


@dataclass
class StandardizeRecord:
    original_sample_id: str
    new_sample_id: str
    dataset: str
    source_id: str
    source_file: Optional[str]
    group: str
    batch: int
    order: int
    resized: bool
    scale: float
    original_width: int
    original_height: int
    width: int
    height: int
    original_sha256: str
    sha256: str
    mask_kind: Optional[str]
    mask_pixels_before: Optional[int]
    mask_pixels_after: Optional[int]
    mask_area_ratio_before: Optional[float]
    mask_area_ratio_after: Optional[float]
    source_archive: Optional[str]
    source_member: Optional[str]


def resolve_diffusion_member(zip_names, csv_path: Path | str,
                             source_file: str,
                             zip_prefix: str = "test_jpg_dm/") -> tuple[str, str]:
    """Resolve FFHQ-FM Diffusion source member by CSV FILENAME matching.

    The CSV `PATH` column does not match the ZIP directory (`test_2_jpg/...`
    vs `test_jpg_dm/...`), so match on FILENAME (or source_file basename)
    and return (csv_path_value, zip_member_name).
    """
    import csv
    target = Path(source_file).name
    csv_path_value = None
    with open(csv_path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            fn = (row.get("FILENAME") or "").strip()
            if fn == target:
                csv_path_value = row.get("PATH")
                break
    if csv_path_value is None:
        # Fallback: exact source_file or basename matching in zip names.
        for name in zip_names:
            if name == source_file or Path(name).name == target:
                return ("", name)
        raise FileNotFoundError(f"Diffusion source {source_file!r} not found in CSV/ZIP")
    candidates = [n for n in zip_names if Path(n).name == target]
    if not candidates:
        raise FileNotFoundError(f"Diffusion {target!r} not in ZIP members")
    # Prefer the known standard prefix when multiple basenames exist.
    preferred = [n for n in candidates if n == f"{zip_prefix}{target}"]
    return str(csv_path_value), (preferred[0] if preferred else candidates[0])


def validate_standard_jpeg(path: Path | str, width: int, height: int) -> dict:
    """Verify a standardized JPEG exists, decodes, and obeys the limits."""
    p = Path(path)
    data = p.read_bytes()
    with Image.open(io.BytesIO(data)) as im:
        w, h = im.size
        fmt = im.format
        sampling = im.layer if hasattr(im, "layer") else None
    ok = (fmt == "JPEG" and w == width and h == height
          and max(w, h) <= MAX_LONG_SIDE and w * h <= MAX_PIXELS)
    return {"ok": bool(ok), "format": fmt, "width": w, "height": h,
            "size_bytes": len(data), "sha256": sha256_bytes(data)}


def record_to_dict(rec: StandardizeRecord) -> dict:
    return asdict(rec)
