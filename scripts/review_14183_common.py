#!/usr/bin/env python3
"""Shared offline helpers for §14.183 coordinate-order and PIM review audits.

No runtime module is modified and no model / expert inference is executed.
All expert heatmaps are read from the existing baseline60 cache and matched to
trace tokens by their recorded summary statistics.
"""
from __future__ import annotations

import glob
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_deep_state_visual_order_14181 import (  # noqa: E402
    _bbox_iou, _collect_records, _load_trace_for_record, _valid_bbox,
    classify_suspected_region, parse_planning_fields,
)
from eval200_14142_common import mask_data  # noqa: E402
from utils.coordinate_transformer import CoordinateTransformer  # noqa: E402

EXP = ROOT / "sft_data/deep_state_visual_order_14181_20261223"
REF_14180 = Path(
    "/root/autodl-tmp/innovation_project_14180/sft_data/"
    "deep_active_investigation_14180_20261223")
CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")
OUT = EXP / "analysis/coordinate_pim_14183"
HTML_DIR = EXP / "review_14183"
ASSETS = HTML_DIR / "assets"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

COLORS = {
    "yx": (40, 120, 255),       # blue
    "xy": (255, 140, 0),        # orange
    "trufor": (30, 185, 80),    # green
    "pim": (190, 60, 220),      # purple
    "gt": (235, 40, 40),        # red
    "request": (0, 190, 210),   # cyan
    "doubt": (245, 205, 40),    # yellow
    "white": (255, 255, 255),
}


def ensure_dirs() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)


def load_samples() -> Dict[str, dict]:
    data = json.loads((EXP / "manifests/samples_60_original.json").read_text())
    return {s["sample_id"]: s for s in data["samples"]}


def load_arm(arm: str) -> Dict[str, dict]:
    if arm in ("A2",):
        return _collect_records(arm, "60", EXP)
    return _collect_records(arm, "60", REF_14180)


def load_per_image() -> Dict[Tuple[str, str], dict]:
    rows = json.loads((EXP / "analysis/per_image_60.json").read_text())
    return {(r["arm"], r["sample_id"]): r for r in rows}


def clean_text(v: Any, n: int = 1200) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s if len(s) <= n else s[:n] + "…"


def first_planning_text(trace: dict, record: dict = None) -> str:
    """Full first-turn planning block from the trace conversation (events may truncate)."""
    for conv in (trace or {}).get("conversations", []) or []:
        if conv.get("from") not in ("gpt", "assistant"):
            continue
        val = str(conv.get("value") or "")
        if "<planning>" in val:
            m = re.search(r"<planning>(.*?)</planning>", val, re.S)
            return (m.group(1) if m else val)
        # The first gpt turn may omit tags or use a different wrapper; only
        # accept it if it clearly has planning fields.
        if re.search(r"(?i)Visual\s+Observation|Suspected\s+Anomalies", val):
            return val
    if record:
        return str(record.get("first_planning_excerpt") or "")
    return ""


def first_planning_fields(trace: dict, record: dict = None) -> dict:
    txt = first_planning_text(trace, record)
    return parse_planning_fields(txt)


def all_tokens(trace: dict) -> List[dict]:
    return list((trace or {}).get("evidence_chain", []) or [])


def collect_candidates(trace: dict) -> List[dict]:
    """Collect candidate boxes across evidence tokens, keeping distinct boxes.

    Candidate ids can be renumbered/merged between tokens (e.g. the same c1 id
    may first denote a TruFor-only box and later a PIM+TruFor merged box), so
    candidates are keyed by (candidate_id, bbox) and sources/per_source are
    unioned for identical boxes.  No candidate box is dropped.
    """
    merged: Dict[Tuple[str, Tuple[int, ...]], dict] = {}
    order: List[Tuple[str, Tuple[int, ...]]] = []
    for tok in all_tokens(trace):
        for c in tok.get("candidate_regions", []) or []:
            cid = str(c.get("candidate_id") or "")
            bbox = c.get("bbox_normalized_1000")
            if not cid or not (isinstance(bbox, list) and len(bbox) == 4):
                continue
            bb = tuple(int(v) for v in bbox)
            key = (cid, bb)
            item = merged.get(key)
            if item is None:
                item = {
                    "candidate_id": cid, "bbox": list(bb),
                    "sources": list(c.get("sources") or []),
                    "per_source": dict(c.get("per_source") or {}),
                    "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "reliability_source": c.get("reliability_source"),
                    "area_fraction": c.get("area_fraction"),
                    "high_response_pixels": c.get("high_response_pixels"),
                    "spatial_relations": c.get("spatial_relations"),
                    "evidence_id": tok.get("evidence_id"),
                    "token_source": tok.get("source"),
                    "tokens": [tok.get("source")],
                }
                merged[key] = item
                order.append(key)
            else:
                for s in (c.get("sources") or []):
                    if s not in item["sources"]:
                        item["sources"].append(s)
                for k, v in (c.get("per_source") or {}).items():
                    item["per_source"].setdefault(k, v)
                if tok.get("source") not in item["tokens"]:
                    item["tokens"].append(tok.get("source"))
    out = []
    for key in order:
        c = merged[key]
        cid, bb = key
        srcs = list(c.get("sources") or [])
        ps = c.get("per_source") or {}
        is_tf = ("trufor" in srcs) or ("trufor" in ps)
        is_pim = ("pim" in srcs) or ("pim" in ps)
        out.append({
            "candidate_id": cid,
            "bbox": list(bb),
            "sources": srcs,
            "is_trufor": is_tf,
            "is_pim": is_pim,
            "mean_response": c.get("mean_response"),
            "reliability": c.get("reliability"),
            "reliability_source": c.get("reliability_source"),
            "area_fraction": c.get("area_fraction"),
            "high_response_pixels": c.get("high_response_pixels"),
            "per_source": ps,
            "spatial_relations": c.get("spatial_relations"),
            "evidence_id": c.get("evidence_id"),
            "token_source": c.get("token_source"),
            "tokens": c.get("tokens"),
        })
    return out


class MapIndex:
    """Map trace tokens to existing cached expert maps using recorded stats."""

    def __init__(self):
        self.trufor = []
        for mp in sorted((CACHE / "trufor_raw").glob("*/meta.json")):
            try:
                meta = json.loads(mp.read_text())
                score = meta.get("stats", {}).get("score")
                if score is None:
                    continue
                self.trufor.append({
                    "key": mp.parent.name,
                    "score": float(score),
                    "map": mp.parent / "result.npz",
                    "meta": meta,
                })
            except Exception:
                continue
        self.pim = []
        for mp in sorted((CACHE / "pim_raw").glob("*/map.npz")):
            try:
                z = np.load(mp)
                arr = z["map_uint8"]
                self.pim.append({
                    "key": mp.parent.name,
                    "path": mp,
                    "shape": tuple(int(v) for v in arr.shape[:2]),
                    "peak": float(arr.max()) / 255.0,
                    "high_frac": float((arr >= 128).mean()),
                    "area": int(arr.size),
                })
            except Exception:
                continue
        self._match_log = []

    def trufor_for(self, trace: dict):
        tok = next((t for t in all_tokens(trace)
                    if t.get("source") == "trufor_expert"), None)
        if not tok:
            return None
        score = tok.get("raw_metric")
        if score is None:
            return None
        best = None
        for e in self.trufor:
            d = abs(e["score"] - float(score))
            if d < 1e-5 and (best is None or d < best[0]):
                best = (d, e)
        if not best:
            self._match_log.append({"kind": "trufor_miss", "score": score,
                                    "sample": tok.get("evidence_id")})
            return None
        z = np.load(best[1]["map"])
        return {
            "key": best[1]["key"], "score": best[1]["score"],
            "map": np.asarray(z["map"], dtype=np.float64),
            "conf": np.asarray(z["conf"], dtype=np.float64) if "conf" in z.files else None,
            "meta": best[1]["meta"],
        }

    def pim_for(self, trace: dict):
        tok = next((t for t in all_tokens(trace)
                    if t.get("source") == "pim_expert"), None)
        if not tok:
            return None
        ms = tok.get("map_stats") or {}
        peak = ms.get("anomaly_peak")
        hf = ms.get("high_response_fraction")
        shape = tok.get("map_size")
        if peak is None or hf is None or not shape:
            return None
        shape = tuple(int(v) for v in shape[:2])
        best = None
        for e in self.pim:
            if e["shape"] != shape:
                continue
            d = abs(e["peak"] - float(peak)) + abs(e["high_frac"] - float(hf))
            if abs(e["peak"] - float(peak)) < 1e-3 and abs(e["high_frac"] - float(hf)) < 3e-3:
                if best is None or d < best[0]:
                    best = (d, e)
        if not best:
            self._match_log.append({"kind": "pim_miss", "peak": peak,
                                    "high_frac": hf, "shape": shape})
            return None
        arr = np.load(best[1]["path"])["map_uint8"].astype(np.float64) / 255.0
        return {
            "key": best[1]["key"], "map": arr,
            "map_uint8": np.load(best[1]["path"])["map_uint8"],
            "peak": float(peak), "high_frac": float(hf),
            "shape": shape,
        }


def resize_map(arr: np.ndarray, h: int, w: int) -> np.ndarray:
    if arr.shape[:2] == (h, w):
        return np.asarray(arr, dtype=np.float64)
    return cv2.resize(np.asarray(arr, dtype=np.float64), (w, h),
                      interpolation=cv2.INTER_LINEAR)


def bbox_pixels(bbox: List[int], h: int, w: int) -> List[int]:
    tr = CoordinateTransformer.transform([int(v) for v in bbox], w, h)
    return tr["region_pixels"]


def region_stats(map_arr: Optional[np.ndarray], conf_arr: Optional[np.ndarray],
                 bbox: List[int], h: int, w: int) -> dict:
    if map_arr is None:
        return {"available": False}
    m = resize_map(map_arr, h, w)
    y0, x0, y1, x1 = bbox_pixels(bbox, h, w)
    y0 = max(0, min(h - 1, y0)); x0 = max(0, min(w - 1, x0))
    y1 = max(y0 + 1, min(h, y1)); x1 = max(x0 + 1, min(w, x1))
    reg = m[y0:y1, x0:x1]
    out = {
        "available": True,
        "pixels_yxyx": [y0, x0, y1, x1],
        "area_pixels": int(reg.size),
        "area_fraction_image": round(float(reg.size) / float(h * w), 6),
        "mean_response": round(float(reg.mean()), 6),
        "peak_response": round(float(reg.max()), 6),
        "high_response_fraction": round(float((reg >= 0.5).mean()), 6),
        "high_response_pixels": int((reg >= 0.5).sum()),
    }
    if conf_arr is not None:
        c = resize_map(conf_arr, h, w)[y0:y1, x0:x1]
        out.update({
            "confidence_mean": round(float(c.mean()), 6),
            "low_confidence_fraction": round(float((c < 0.5).mean()), 6),
        })
    return out


def cand_match(bbox: List[int], candidates: List[dict], kinds=("trufor", "pim")) -> dict:
    """Best bbox IoU / coverage against expert-owned candidate bboxes."""
    def area(b):
        if not b or len(b) != 4:
            return 0.0
        return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])

    def inter(a, b):
        y0 = max(a[0], b[0]); x0 = max(a[1], b[1])
        y1 = min(a[2], b[2]); x1 = min(a[3], b[3])
        return max(0.0, y1 - y0) * max(0.0, x1 - x0)

    res = {"available": False, "max_candidate_iou": None}
    for kind in kinds:
        best = None
        for c in candidates:
            flag = c.get("is_trufor") if kind == "trufor" else c.get("is_pim")
            if not flag or not c.get("bbox"):
                continue
            cb = [int(v) for v in c["bbox"]]
            ia = inter(bbox, cb)
            ua = area(bbox) + area(cb) - ia
            iou = ia / ua if ua > 0 else 0.0
            rec = {
                "candidate_id": c["candidate_id"],
                "candidate_bbox": cb,
                "candidate_sources": c.get("sources"),
                "candidate_mean": c.get("mean_response"),
                "candidate_reliability": c.get("reliability"),
                "bbox_iou": round(float(iou), 6),
                "bbox_covered_by_candidate": round(float(ia / area(bbox)), 6) if area(bbox) > 0 else 0.0,
                "candidate_covered_by_bbox": round(float(ia / area(cb)), 6) if area(cb) > 0 else 0.0,
            }
            if best is None or rec["bbox_iou"] > best["bbox_iou"]:
                best = rec
        res[kind] = best
        if best is not None:
            res["available"] = True
            if res["max_candidate_iou"] is None or best["bbox_iou"] > res["max_candidate_iou"]:
                res["max_candidate_iou"] = best["bbox_iou"]
    return res


def f1_or_none(a, b):
    return None if a is None or b is None else round(float(a) - float(b), 6)


# --------------------------- rendering ---------------------------

def get_font(size: int = 14, bold: bool = True):
    try:
        return ImageFont.truetype(FONT_PATH if bold else FONT_REG, size)
    except Exception:
        return ImageFont.load_default()


def box_to_xy(bbox_norm: List[int], w: int, h: int) -> List[int]:
    y0, x0, y1, x1 = [float(v) for v in bbox_norm]
    return [int(round(x0 / 1000.0 * w)), int(round(y0 / 1000.0 * h)),
            int(round(x1 / 1000.0 * w)), int(round(y1 / 1000.0 * h))]


def load_rgb(sample: dict, max_w: int = 440) -> Image.Image:
    im = Image.open(ROOT / sample["path"]).convert("RGB")
    if im.width > max_w:
        nh = int(round(im.height * max_w / im.width))
        im = im.resize((max_w, max(1, nh)), Image.LANCZOS)
    return im


def load_mask_for(sample: dict, size: Tuple[int, int]):
    """Return bool mask resized to (w,h) or None."""
    mp = sample.get("mask_path")
    if not mp:
        return None
    p = ROOT / mp
    if not p.exists():
        return None
    with Image.open(p) as mi:
        m = mi.convert("L").resize(size, Image.NEAREST)
        arr = np.asarray(m) > 0
    return arr if arr.any() else None


def draw_box(draw: ImageDraw.ImageDraw, bbox_norm: List[int], w: int, h: int,
             color: Tuple[int, int, int], label: str, width: int = 4,
             label_bg: bool = True):
    x0, y0, x1, y1 = box_to_xy(bbox_norm, w, h)
    draw.rectangle([x0, y0, x1, y1], outline=color, width=width)
    if label:
        font = get_font(13)
        tb = draw.textbbox((0, 0), label, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        lx = max(0, min(w - tw - 6, x0))
        ly = max(0, y0 - th - 5) if y0 > th + 6 else min(h - th - 4, y0 + 2)
        if label_bg:
            draw.rectangle([lx, ly, lx + tw + 6, ly + th + 5], fill=(0, 0, 0))
        draw.text((lx + 3, ly + 2), label, fill=color, font=font)


def with_title(im: Image.Image, title: str, subtitle: str = "",
               width: int = None) -> Image.Image:
    width = width or max(im.width, 300)
    bar_h = 42 if subtitle else 28
    canvas = Image.new("RGB", (width, im.height + bar_h), (24, 26, 30))
    canvas.paste(im, ((width - im.width) // 2, bar_h))
    d = ImageDraw.Draw(canvas)
    d.text((8, 4), title, fill=(245, 245, 245), font=get_font(14))
    if subtitle:
        d.text((8, 23), subtitle, fill=(190, 196, 205), font=get_font(10, bold=False))
    return canvas


def heat_overlay(rgb: Image.Image, arr: Optional[np.ndarray], title: str,
                 subtitle: str = "", alpha: float = 0.48) -> Image.Image:
    if arr is None:
        blank = Image.new("RGB", rgb.size, (40, 42, 46))
        d = ImageDraw.Draw(blank)
        d.text((12, 12), "Map unavailable", fill=(220, 220, 220), font=get_font(14))
        return with_title(blank, title, subtitle, rgb.width)
    h, w = rgb.height, rgb.width
    m = resize_map(np.clip(arr, 0.0, 1.0), h, w)
    # Keep low-response dark-ish so high response stands out.
    u8 = np.clip(m * 255.0, 0, 255).astype(np.uint8)
    bgr = cv2.applyColorMap(u8, cv2.COLORMAP_JET)
    rgb_map = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    base = np.asarray(rgb, dtype=np.float32)
    over = rgb_map.astype(np.float32)
    # Weight visibility by response: low pixels mostly original.
    a = (alpha * np.clip(m * 1.5, 0.0, 1.0))[..., None]
    out = np.clip(base * (1.0 - a) + over * a, 0, 255).astype(np.uint8)
    return with_title(Image.fromarray(out), title, subtitle, rgb.width)


def render_overlay_panel(rgb: Image.Image, boxes: List[dict], title: str,
                         subtitle: str = "", mask_arr: Optional[np.ndarray] = None,
                         mask_alpha: float = 0.36, target_w: int = 400) -> Image.Image:
    # Scale base to target wide-ish; keep aspect
    base = rgb.copy()
    if base.width > target_w:
        nh = int(round(base.height * target_w / base.width))
        base = base.resize((target_w, max(1, nh)), Image.LANCZOS)
    w, h = base.size
    if mask_arr is not None:
        mask_img = Image.fromarray((mask_arr.astype(np.uint8) * 255)).resize((w, h), Image.NEAREST)
        ma = np.asarray(mask_img, dtype=np.float32) / 255.0
        b = np.asarray(base, dtype=np.float32)
        red = np.array([240, 30, 30], dtype=np.float32)
        a = (ma * mask_alpha)[..., None]
        base = Image.fromarray(np.clip(b * (1 - a) + red * a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    for item in boxes:
        if not item.get("bbox"):
            continue
        draw_box(d, item["bbox"], w, h, item.get("color", (255, 255, 255)),
                 item.get("label", ""), width=item.get("width", 4))
    return with_title(base, title, subtitle, w)


def compose_row(panels: List[Image.Image], out_path: Path, gap: int = 8,
                bg=(18, 20, 24), quality: int = 88) -> None:
    if not panels:
        return
    cols = len(panels)
    max_h = max(p.height for p in panels)
    w = sum(p.width for p in panels) + gap * (cols + 1)
    h = max_h + gap * 2
    canvas = Image.new("RGB", (w, h), bg)
    x = gap
    for p in panels:
        canvas.paste(p, (x, gap + (max_h - p.height) // 2))
        x += p.width + gap
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() in (".jpg", ".jpeg"):
        canvas.save(out_path, quality=quality, optimize=True)
    else:
        canvas.save(out_path)


def rel_asset(p: Path) -> str:
    """Path relative to review_14183/HTML_DIR."""
    try:
        return os.path.relpath(p, HTML_DIR)
    except Exception:
        return str(p)


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
