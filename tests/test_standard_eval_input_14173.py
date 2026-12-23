"""§14.173 reusable standardized evaluation input tests (CPU only)."""
from __future__ import annotations

import io
import math
from pathlib import Path

import numpy as np
from PIL import Image

from utils.standard_eval_input import (
    MAX_LONG_SIDE, MAX_PIXELS, standard_size, scale_factor,
    standardize_image_bytes, standardize_mask, sample_id_from_bytes,
)


def test_scale_limits_and_no_upscale():
    assert scale_factor(1024, 1024) == 1.0
    assert standard_size(1024, 1024) == (1024, 1024, 1.0, False)
    # long side bound
    w, h, s, resized = standard_size(6000, 4000)
    assert resized and max(w, h) <= MAX_LONG_SIDE and w * h <= MAX_PIXELS
    # pixel bound on a square: 2.359MP => ~1536x1536
    w, h, s, resized = standard_size(4096, 4096)
    assert resized and max(w, h) <= MAX_LONG_SIDE and w * h <= MAX_PIXELS
    assert abs(s - math.sqrt(MAX_PIXELS / (4096 * 4096))) < 1e-12
    # slightly over pixel limit: 1458x1657 -> scale < 1
    w, h, s, resized = standard_size(1458, 1657)
    assert resized and s < 1 and w <= 1458 and h <= 1657
    # aspect ratio preserved approximately
    w0, h0 = 6000, 4000
    w, h, _, _ = standard_size(w0, h0)
    assert abs(w / h - w0 / h0) < 0.002


def test_standardize_image_encodes_jpeg_q95_and_sample_id():
    arr = np.zeros((2200, 1600, 3), dtype=np.uint8)
    arr[..., 0] = 200
    im = Image.fromarray(arr, "RGB")
    buf = io.BytesIO(); im.save(buf, format="PNG")
    out = standardize_image_bytes(buf.getvalue())
    assert out["resized"] is True
    assert max(out["width"], out["height"]) <= MAX_LONG_SIDE
    assert out["width"] * out["height"] <= MAX_PIXELS
    assert out["sha256"] == __import__("hashlib").sha256(out["bytes"]).hexdigest()
    assert out["sample_id"] == out["sha256"][:20]
    with Image.open(io.BytesIO(out["bytes"])) as saved:
        assert saved.format == "JPEG"
        assert saved.size == (out["width"], out["height"])
    # small image is not upscaled by standard_size (direct byte reuse is caller's job)
    w, h, s, resized = standard_size(300, 200)
    assert (w, h, s, resized) == (300, 200, 1.0, False)


def test_mask_standardization_is_binary_nearest(tmp_path: Path):
    p = tmp_path / "m.png"
    arr = np.zeros((100, 60), dtype=np.uint8)
    arr[10:20, 15:25] = 255
    Image.fromarray(arr, mode="L").save(p)
    out = standardize_mask(p, 30, 50)
    assert out["mask_pixels_before"] == 100
    assert out["mask_pixels_after"] > 0
    saved = np.asarray(Image.open(io.BytesIO(out["bytes"])).convert("L"))
    assert set(np.unique(saved).tolist()) <= {0, 255}
    assert saved.shape == (50, 30)
    assert out["mask_area_ratio_after"] == out["mask_pixels_after"] / 1500.0


def test_resolve_diffusion_member_matches_filename_not_csv_path(tmp_path: Path):
    from utils.standard_eval_input import resolve_diffusion_member
    csvp = tmp_path / "dm.csv"
    csvp.write_text("PATH,FILENAME,IS_MANIPULATED\ntest_2_jpg/0000.jpg,im0325.jpg,1\n",
                    encoding="utf-8")
    names = ["test_jpg_dm/", "test_jpg_dm/im0325.jpg"]
    csv_path, member = resolve_diffusion_member(
        names, csvp, "test_jpg_dm/im0325.jpg")
    assert csv_path == "test_2_jpg/0000.jpg"
    assert member == "test_jpg_dm/im0325.jpg"
