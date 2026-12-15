"""Offline analysis builder for §14.137 (no model runs, no runtime changes).

Reads existing §14.130 / §14.136 traces, cached expert maps (read-only), and
truth masks for offline judging only. Writes assets and analysis_data_14137.json
under sft_data/deep_review_analysis_14137_20261215/.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/deep_review_analysis_14137_20261215"
ASSETS = OUT / "assets"
BASELINE60 = Path("/root/autodl-tmp/innovation_project_baseline60")
CACHE = BASELINE60 / "sft_data/five_dataset_baseline60_20261206/cache"
EVID = ROOT / "traces/evidence"

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

C_A = "sft_data/deep_base_14130_20261214"
C_C = "sft_data/deep_review_preserve_coverage_14136_20261215"

FOCUS = {
    "0879": {
        "title": "MNW DIV2K 0879（真实照片，§14.136 新增局部误报 + 总体 Real→Fake）",
        "sample_id": "mnw__Real__DIV2K_valid_HR__0879__q95",
        "truth": {"label": "Real", "local": "Not tampered"},
        "img": "/root/autodl-tmp/innovation_project/dataset/mnw_div2k/inputs/jpeg_q95/Real/DIV2K_valid_HR/0879.jpg",
        "A": "sft_data/deep_base_14130_20261214/F60/batch1/traces/forensic_sft_session_20261214_182222_0879.json",
        "C": "sft_data/deep_review_preserve_coverage_14136_20261215/batch1/traces/forensic_sft_session_20261215_105849_0879.json",
        "mask": None,
        "authentic": None,
        "tf_key": "20cfcc2b35cda8c8c90d8510",
        "pim_key": "6618e2c3dde4f3c5f1d01910",
        "candidates": {
            "c1": {"bbox": [782, 492, 861, 535], "sources": ["trufor"], "mean": 0.764541, "rel": 0.409908, "area": 0.002768, "content": "中央正门黑色雕花门扇（下部格纹门板与门框浮雕）"},
            "c2": {"bbox": [786, 392, 824, 423], "sources": ["trufor"], "mean": 0.690106, "rel": 0.286408, "area": 0.000801, "content": "左侧黑色雕花门扇上部（门板浮雕）"},
            "c3": {"bbox": [871, 418, 901, 451], "sources": ["trufor"], "mean": 0.775421, "rel": 0.230788, "area": 0.000618, "content": "前景左侧纪念品摊位/白色遮阳伞与行人"},
            "c4": {"bbox": [394, 375, 475, 403], "sources": ["pim"], "mean": 0.549484, "rel": None, "area": 0.001246, "content": "左侧小穹顶与主穹顶之间蓝天、细缆线及建筑边缘（c4 矩形内以天空为主，左下角擦到小穹顶）"},
        },
        "pim_requested": None,
        "pim_actual_bbox1000": [362, 122, 996, 417],
        "notes": "A：Fake? 不，A 最终 Real/Uncertain；C：Fake/Tampered。A/C 前 4 次模型输出逐字相同，首次分歧在 call4：A 为 final 仅重写(review-only)，C 为 normal 允许补测并调用 PIM。"
    },
    "firefly": {
        "title": "MNW Adobe Firefly 20aff4（AI 生成整图，§14.136 新增局部误报：Fake/Uncertain → Fake/Tampered）",
        "sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
        "truth": {"label": "Fake", "local": "Not tampered"},
        "img": "/root/autodl-tmp/innovation_project/dataset/mnw_div2k/inputs/jpeg_q95/Fake/Adobe_Firefly_v4/Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6.jpg",
        "A": "sft_data/deep_base_14130_20261214/F60/batch1/traces/forensic_sft_session_20261214_181033_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6.json",
        "C": "sft_data/deep_review_preserve_coverage_14136_20261215/batch1/traces/forensic_sft_session_20261215_104537_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6.json",
        "mask": None,
        "authentic": None,
        "tf_key": "d1289859191088426d1cbda3",
        "pim_key": "1b1f3d8d6238bce1fc0cdbde",
        "candidates": {
            "c1": {"bbox": [235, 455, 388, 611], "sources": ["trufor"], "mean": 0.707706, "rel": 0.3957, "area": 0.010429, "content": "后排两名男性面部（留胡须男子与卷发男子）及皮肤/发丝纹理"},
            "c2": {"bbox": [388, 259, 565, 378], "sources": ["trufor"], "mean": 0.720443, "rel": 0.420428, "area": 0.009877, "content": "左侧卷发女性面部（笑容、牙齿与卷发）"},
            "c3": {"bbox": [432, 362, 593, 441], "sources": ["trufor"], "mean": 0.737914, "rel": 0.44671, "area": 0.008441, "content": "前排金发女性面部（笑容与牙齿）"},
            "c4": {"bbox": [767, 74, 1000, 318], "sources": ["pim"], "mean": 0.924755, "rel": None, "area": 0.036267, "content": "左下角自拍前景手臂/前臂皮肤，后方藤编吊篮栏杆与城市背景（含小片黄色物体）"},
        },
        "pim_requested": [235, 455, 388, 611],
        "pim_actual_bbox1000": [755, 65, 1000, 327],
        "notes": "A：Fake/Uncertain；C：Fake/Tampered。A/C 前 4 次模型输出逐字相同，首次分歧在 call4：A 仅重写并降为 Uncertain；C 补测 PIM（请求 c1），PIM 在请求框内实测近零响应，却在无关区域 c4 给出 0.925 PIM-only 强响应；C 最终仍 Tampered，且 evidence_check 失败仍接受。"
    },
    "44747": {
        "title": "AutoSplice 44747 edited（真值 Fake/Tampered；强候选命中未采纳：TruFor 0.903 / 可靠性 0.814）",
        "sample_id": "autosplice__44747__edited",
        "truth": {"label": "Fake", "local": "Tampered"},
        "img": "/root/autodl-tmp/innovation_project/dataset/AutoSplice_q95/Forged_JPEG100/44747_1.jpg",
        "A": "sft_data/deep_base_14130_20261214/F60/batch1/traces/forensic_sft_session_20261214_184247_44747_1.json",
        "C": "sft_data/deep_review_preserve_coverage_14136_20261215/batch1/traces/forensic_sft_session_20261215_112048_44747_1.json",
        "mask": "/root/autodl-tmp/innovation_project_baseline60/dataset/AutoSplice/Mask/44747_mask.png",
        "authentic": "/root/autodl-tmp/innovation_project/dataset/AutoSplice_q95/Authentic/44747.jpg",
        "tf_key": "153b2758017fda5443636679",
        "pim_key": None,
        "candidates": {
            "c1": {"bbox": [641, 370, 887, 544], "sources": ["trufor"], "mean": 0.903044, "rel": 0.81424, "area": 0.024424, "content": "红熊猫整体（头、躯干、四肢、尾）及少量水面/背景；离线真值对照为整只动物替换：北极熊→红熊猫"},
        },
        "pim_requested": None,
        "pim_actual_bbox1000": None,
        "notes": "A/C 4 次模型原始输出逐字相同，均 Fake/Not tampered；PIM 未调用但收结时可调用。"
    },
    "41587": {
        "title": "AutoSplice 41587 edited（真值 Fake/Tampered；强候选命中未采纳：TruFor 0.877 / 可靠性 0.777）",
        "sample_id": "autosplice__41587__edited",
        "truth": {"label": "Fake", "local": "Tampered"},
        "img": "/root/autodl-tmp/innovation_project/dataset/AutoSplice_q95/Forged_JPEG100/41587_0.jpg",
        "A": "sft_data/deep_base_14130_20261214/F60/batch1/traces/forensic_sft_session_20261214_184521_41587_0.json",
        "C": "sft_data/deep_review_preserve_coverage_14136_20261215/batch1/traces/forensic_sft_session_20261215_112323_41587_0.json",
        "mask": "/root/autodl-tmp/innovation_project_baseline60/dataset/AutoSplice/Mask/41587_mask.png",
        "authentic": "/root/autodl-tmp/innovation_project/dataset/AutoSplice_q95/Authentic/41587.jpg",
        "tf_key": "aae22c298311886152f9322a",
        "pim_key": None,
        "candidates": {
            "c1": {"bbox": [742, 0, 1000, 193], "sources": ["trufor"], "mean": 0.876776, "rel": 0.776509, "area": 0.034856, "content": "左下角黄色出租车车头/前挡风玻璃/引擎盖与车顶灯，贴左/下边缘；离线真值对照为车辆替换：白/银色轿车→黄色出租车"},
        },
        "pim_requested": None,
        "pim_actual_bbox1000": None,
        "notes": "A/C 4 次模型原始输出逐字相同，均 Real/Not tampered；PIM 未调用但收结时可调用。"
    },
}

COLORS = {
    "trufor": (31, 119, 255),
    "pim": (25, 179, 92),
    "pim_requested": (255, 140, 0),
    "pim_actual": (0, 190, 190),
    "truth": (230, 0, 255),
    "trufor_pim": (160, 60, 220),
}


def load_json(p):
    return json.load(open(p, encoding="utf-8"))


def box_px(bbox, H, W):
    # bbox is [ymin, xmin, ymax, xmax] normalized 0..1000
    return [
        int(round(bbox[1] / 1000.0 * W)),
        int(round(bbox[0] / 1000.0 * H)),
        int(round(bbox[3] / 1000.0 * W)),
        int(round(bbox[2] / 1000.0 * H)),
    ]


def box_yx_px(bbox, H, W):
    y0 = int(round(bbox[0] / 1000.0 * H)); x0 = int(round(bbox[1] / 1000.0 * W))
    y1 = max(y0 + 1, int(round(bbox[2] / 1000.0 * H)))
    x1 = max(x0 + 1, int(round(bbox[3] / 1000.0 * W)))
    return y0, x0, y1, x1


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except Exception:
        return ImageFont.load_default()


def save_rgb(im, path, max_width=1400, quality=88):
    path = Path(path)
    if isinstance(im, np.ndarray):
        im = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    if im.mode != "RGB":
        im = im.convert("RGB")
    if max_width and im.width > max_width:
        h = int(round(im.height * max_width / im.width))
        im = im.resize((max_width, h), Image.LANCZOS)
    if path.suffix.lower() in (".jpg", ".jpeg"):
        im.save(path, quality=quality, optimize=True)
    else:
        im.save(path, optimize=True)


def dashed_rect(draw, xy, color, width=4, dash=14, gap=9):
    x0, y0, x1, y1 = xy
    for (p0, p1) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                     ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        ax, ay = p0; bx, by = p1
        length = max(abs(bx - ax), abs(by - ay))
        if not length:
            continue
        dx = (bx - ax) / length; dy = (by - ay) / length
        pos = 0
        while pos < length:
            e = min(length, pos + dash)
            draw.line([ax + dx * pos, ay + dy * pos, ax + dx * e, ay + dy * e],
                      fill=color, width=width)
            pos += dash + gap


def draw_boxes(im, items, H, W, line_width=None, font_size=None):
    base = im if isinstance(im, Image.Image) else Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    img = base.copy().convert("RGB")
    draw = ImageDraw.Draw(img)
    lw = line_width or max(2, int(round(min(H, W) / 300)))
    fs = font_size or max(12, int(round(min(H, W) / 38)))
    f = font(fs)
    for item in items:
        x0, y0, x1, y1 = box_px(item["bbox"], H, W)
        color = item.get("color", (255, 0, 0))
        if item.get("dashed"):
            dashed_rect(draw, (x0, y0, x1, y1), color, width=lw)
        else:
            draw.rectangle([x0, y0, x1, y1], outline=color, width=lw)
        label = item.get("label")
        if label:
            bbox = draw.textbbox((0, 0), label, font=f)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            ty = max(0, y0 - th - 6)
            tx = min(max(0, x0), max(0, W - tw - 8))
            draw.rectangle([tx, ty, tx + tw + 8, ty + th + 6], fill=color)
            txt_color = (0, 0, 0) if sum(color) > 560 else (255, 255, 255)
            draw.text((tx + 4, ty + 3), label, fill=txt_color, font=f)
    return img


def build_annotated(name, cfg, img_bgr):
    H, W = img_bgr.shape[:2]
    base = img_bgr
    if cfg.get("mask"):
        m = cv2.imread(cfg["mask"], cv2.IMREAD_GRAYSCALE)
        if m is not None and m.shape == (H, W):
            rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
            mask = m > 0
            overlay = np.array(COLORS["truth"], dtype=np.float32)
            rgb[mask] = rgb[mask] * 0.45 + overlay * 0.55
            base = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    items = []
    if cfg.get("mask"):
        m = cv2.imread(cfg["mask"], cv2.IMREAD_GRAYSCALE)
        ys, xs = np.where(m > 0)
        if len(ys):
            mb = [ys.min() / H * 1000, xs.min() / W * 1000,
                  (ys.max() + 1) / H * 1000, (xs.max() + 1) / W * 1000]
            items.append({"bbox": mb, "color": COLORS["truth"], "label": "truth",
                          "dashed": True})
    for cid, c in sorted(cfg["candidates"].items()):
        color = COLORS["pim"] if c["sources"] == ["pim"] else COLORS["trufor"]
        items.append({"bbox": c["bbox"], "color": color, "label": cid})
    if cfg.get("pim_requested"):
        items.append({"bbox": cfg["pim_requested"], "color": COLORS["pim_requested"],
                      "label": "PIM req", "dashed": True})
    if cfg.get("pim_actual_bbox1000"):
        items.append({"bbox": cfg["pim_actual_bbox1000"], "color": COLORS["pim_actual"],
                      "label": "PIM actual", "dashed": True})
    if cfg.get("mask"):
        return draw_boxes(base, items, H, W)
    return draw_boxes(img_bgr, items, H, W)


def heatmap_rgb(arr, H, W):
    arr = cv2.resize(np.asarray(arr, dtype=np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    u8 = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    bgr = cv2.applyColorMap(u8, cv2.COLORMAP_JET)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def annotate_heat(heat_rgb, cfg, H, W):
    items = []
    for cid, c in sorted(cfg["candidates"].items()):
        items.append({"bbox": c["bbox"], "color": (255, 255, 255), "label": cid})
    if cfg.get("pim_requested"):
        items.append({"bbox": cfg["pim_requested"], "color": (255, 255, 255),
                      "label": "PIM req", "dashed": True})
    if cfg.get("pim_actual_bbox1000"):
        items.append({"bbox": cfg["pim_actual_bbox1000"], "color": (255, 255, 255),
                      "label": "PIM actual", "dashed": True})
    if cfg.get("mask"):
        m = cv2.imread(cfg["mask"], cv2.IMREAD_GRAYSCALE)
        ys, xs = np.where(m > 0)
        if len(ys):
            mb = [ys.min() / H * 1000, xs.min() / W * 1000,
                  (ys.max() + 1) / H * 1000, (xs.max() + 1) / W * 1000]
            items.append({"bbox": mb, "color": (255, 255, 255), "label": "truth", "dashed": True})
    img = draw_boxes(Image.fromarray(heat_rgb), items, H, W)
    return img


def crop_context(img_bgr, bbox, factor=1.8, min_side=60):
    H, W = img_bgr.shape[:2]
    y0, x0, y1, x1 = box_yx_px(bbox, H, W)
    cy = (y0 + y1) / 2.0; cx = (x0 + x1) / 2.0
    hh = max((y1 - y0) * factor, min_side); ww = max((x1 - x0) * factor, min_side)
    ya = max(0, int(cy - hh / 2)); yb = min(H, int(cy + hh / 2))
    xa = max(0, int(cx - ww / 2)); xb = min(W, int(cx + ww / 2))
    crop = img_bgr[ya:yb, xa:xb].copy()
    # draw bbox in crop coords with PIL
    pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil)
    lw = max(2, int(round(min(crop.shape[:2]) / 100)))
    draw.rectangle([x0 - xa, y0 - ya, x1 - xa, y1 - ya], outline=(31, 119, 255), width=lw)
    # upscale small crops for readability (keep native-ish scale)
    scale = 1
    if max(pil.size) < 420:
        scale = 2
        pil = pil.resize((pil.width * scale, pil.height * scale), Image.LANCZOS)
    return pil


def copy_artifact(src, dst, max_width=1400):
    im = Image.open(src)
    save_rgb(im, dst, max_width=max_width)


def find_session_dir(trace_path_rel):
    t = load_json(ROOT / trace_path_rel)
    for tok in t["evidence_chain"]:
        for a in tok.get("artifact_display_map") or []:
            actual = a.get("actual", "")
            if actual.startswith("traces/evidence/"):
                sess = actual.split("/")[2]
                return EVID / sess, t
    return None, t


def trace_metrics(t, cfg, img_bgr):
    H, W = img_bgr.shape[:2]
    z = np.load(CACHE / "trufor_raw" / cfg["tf_key"] / "result.npz")
    tmap, tconf = z["map"], z["conf"]
    pmap = None
    if cfg.get("pim_key"):
        pmap = np.load(CACHE / "pim_raw" / cfg["pim_key"] / "map.npz")["map_uint8"].astype(np.float32) / 255.0
    out = {"trufor_map_shape": list(tmap.shape), "pim_map_shape": list(pmap.shape) if pmap is not None else None}
    # candidate-level stats
    cand_metrics = {}
    pim_high = pmap >= 0.5 if pmap is not None else None
    tf_high = tmap >= 0.5
    tf_strong = tf_high & (tconf >= 0.6)
    for cid, c in cfg["candidates"].items():
        y0, x0, y1, x1 = box_yx_px(c["bbox"], H, W)
        sub = tmap[y0:y1, x0:x1]; csub = tconf[y0:y1, x0:x1]
        entry = {
            "bbox_px": [y0, x0, y1, x1],
            "trufor_mean_rect": round(float(sub.mean()), 6),
            "trufor_high_frac_rect": round(float((sub >= 0.5).mean()), 4),
            "trufor_reliability_rect": round(float(csub.mean()), 6),
            "trufor_high_px_in_box": int((tf_high[y0:y1, x0:x1]).sum()),
        }
        if pmap is not None:
            psub = pmap[y0:y1, x0:x1]
            entry.update({
                "pim_mean_rect": round(float(psub.mean()), 6),
                "pim_max_rect": round(float(psub.max()), 6),
                "pim_high_frac_rect": round(float((psub >= 0.5).mean()), 4),
                "pim_high_px_in_box": int(pim_high[y0:y1, x0:x1].sum()),
            })
        cand_metrics[cid] = entry
    out["candidates"] = cand_metrics
    # candidate bbox pair IoU (normalized, y-x order doesn't matter)
    def niou(a, b):
        y0 = max(a[0], b[0]); x0 = max(a[1], b[1]); y1 = min(a[2], b[2]); x1 = min(a[3], b[3])
        inter = max(0, y1 - y0) * max(0, x1 - x0)
        aa = max(1, (a[2] - a[0]) * (a[3] - a[1])); bb = max(1, (b[2] - b[0]) * (b[3] - b[1]))
        return round(inter / (aa + bb - inter), 4) if aa + bb - inter > 0 else 0.0
    if "c4" in cfg["candidates"]:
        out["bbox_iou_c4_vs_trufor"] = {
            cid: niou(cfg["candidates"]["c4"]["bbox"], cfg["candidates"][cid]["bbox"])
            for cid in cfg["candidates"] if cfg["candidates"][cid]["sources"] != ["pim"]
        }
    if pmap is not None:
        inter = int((pim_high & tf_high).sum())
        union = int((pim_high | tf_high).sum())
        out["mask_overlap"] = {
            "pim_high_pixels": int(pim_high.sum()),
            "trufor_high_pixels": int(tf_high.sum()),
            "intersection_high_pixels": inter,
            "mask_iou": round(inter / union, 5) if union else 0.0,
            "trufor_high_intersect_pim_high_frac": round(inter / max(1, int(tf_high.sum())), 5),
            "pim_high_intersect_trufor_high_frac": round(inter / max(1, int(pim_high.sum())), 5),
            "pim_peak": round(float(pmap.max()), 4),
            "pim_peak_norm1000_yx": [
                int(round(int(np.unravel_index(np.argmax(pmap), pmap.shape)[0]) / max(1, H - 1) * 1000)),
                int(round(int(np.unravel_index(np.argmax(pmap), pmap.shape)[1]) / max(1, W - 1) * 1000)),
            ],
        }
        if cfg.get("pim_requested"):
            y0, x0, y1, x1 = box_yx_px(cfg["pim_requested"], H, W)
            req = pmap[y0:y1, x0:x1]
            out["pim_in_requested_region"] = {
                "bbox1000": cfg["pim_requested"],
                "bbox_px_yxyx": [y0, x0, y1, x1],
                "pim_mean": round(float(req.mean()), 6),
                "pim_max": round(float(req.max()), 6),
                "pim_high_pixels": int((req >= 0.5).sum()),
                "pim_high_frac": round(float((req >= 0.5).mean()), 6),
            }
    if cfg.get("mask"):
        m = cv2.imread(cfg["mask"], cv2.IMREAD_GRAYSCALE) > 0
        ys, xs = np.where(m)
        mb = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
        mbn = [round(mb[0] / H * 1000), round(mb[1] / W * 1000),
               round(mb[2] / H * 1000), round(mb[3] / W * 1000)]
        c1 = cfg["candidates"]["c1"]["bbox"]
        y0, x0, y1, x1 = box_yx_px(c1, H, W)
        rect = np.zeros((H, W), bool); rect[y0:y1, x0:x1] = True
        def mstats(pred):
            inter = int((pred & m).sum())
            return {
                "pixels": int(pred.sum()),
                "intersection": inter,
                "pixel_iou": round(float(inter / max(1, (pred | m).sum())), 4),
                "recall_truth": round(float(inter / max(1, m.sum())), 4),
                "precision": round(float(inter / max(1, pred.sum())), 4),
            }
        out["truth_mask"] = {
            "mask_shape_wh": [W, H],
            "bbox_px_yxyx": mb,
            "bbox_norm1000": mbn,
            "truth_pixels": int(m.sum()),
            "truth_fraction": round(float(m.mean()), 4),
            "c1_bbox_vs_mask_bbox_iou": niou(c1, mbn),
            "c1_rect_vs_mask_pixels": mstats(rect),
            "trufor_high_vs_mask": mstats(tf_high),
            "trufor_high_reliable_vs_mask": mstats(tf_strong),
            "c1_box_trufor_mean_rect": round(float(tmap[y0:y1, x0:x1].mean()), 6),
            "c1_box_trufor_high_frac_rect": round(float((tmap[y0:y1, x0:x1] >= 0.5).mean()), 4),
            "c1_box_truth_fraction": round(float(m[y0:y1, x0:x1].mean()), 4),
        }
    return out


def simplify_conversations(trace):
    msgs = []
    gpt_index = 0
    calls = trace["metadata"].get("model_calls", [])
    for c in trace.get("conversations", []):
        role = c.get("from") or c.get("role")
        text = c.get("value") if "value" in c else c.get("content")
        if isinstance(text, list):
            text = json.dumps(text, ensure_ascii=False)
        text = "" if text is None else str(text)
        entry = {"role": role, "text": text}
        if role in ("gpt", "assistant"):
            m = calls[gpt_index] if gpt_index < len(calls) else {}
            entry["call_index"] = gpt_index
            entry["turn"] = m.get("turn")
            entry["protocol_mode"] = m.get("protocol_mode")
            entry["prompt_sha"] = m.get("prompt_sha256")
            entry["prompt_chars"] = len(m.get("prompt_text") or "")
            entry["images_attached"] = m.get("images_attached")
            entry["valid"] = m.get("valid")
            gpt_index += 1
        elif role == "user":
            stripped = text.strip()
            if stripped.startswith("[System: LAST CHECK"):
                entry["kind"] = "LAST_CHECK"
            elif stripped.startswith("[System: 深判局部证据提示"):
                entry["kind"] = "DEEP_LOCAL_HINT"
            elif stripped.startswith("[System: 局部证据复核提示"):
                entry["kind"] = "LOCAL_REVIEW_HINT"
            elif stripped.startswith("[System: 同区证据引用核对"):
                entry["kind"] = "SAME_REGION_CORRECTION"
            elif stripped.startswith("[System: 你的结论引用了本会话不存在的证据"):
                entry["kind"] = "EVIDENCE_CORRECTION"
            elif stripped.startswith("[System: 本会话状态"):
                entry["kind"] = "STATE"
            elif stripped.startswith("{"):
                entry["kind"] = "EVIDENCE_JSON"
            elif stripped.startswith("<image>"):
                entry["kind"] = "TASK"
            else:
                entry["kind"] = "SYSTEM_OTHER" if stripped.startswith("[System:") else "USER_OTHER"
        msgs.append(entry)
    return msgs


def analyze_trace(trace_rel):
    t = load_json(ROOT / trace_rel)
    fv = t["final_verdict"]
    out = {
        "trace_rel": trace_rel,
        "verdict": fv.get("verdict"),
        "local_manipulation": fv.get("local_manipulation"),
        "certainty": fv.get("certainty"),
        "report": fv.get("report"),
        "synthesis": fv.get("synthesis"),
        "evidence_check": fv.get("evidence_check"),
        "last_check_checks": fv.get("last_check_checks"),
        "review_audit": fv.get("review_action_permission_audit"),
        "candidate_adoption_audit": fv.get("candidate_adoption_audit"),
        "tool_status": fv.get("tool_status"),
        "messages": simplify_conversations(t),
        "model_calls_meta": [
            {k: m.get(k) for k in ("turn", "attempt", "valid", "protocol_mode",
                                   "prompt_sha256", "images_attached",
                                   "correction_from_previous_attempt")}
            | {"prompt_chars": len(m.get("prompt_text") or "")}
            for m in t["metadata"].get("model_calls", [])
        ],
        "raw_outputs": [m.get("raw_output") for m in t["metadata"].get("model_calls", [])],
        "executed_order": None,
        "first_tool": None,
    }
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    data = {"schema": "deep_review_analysis_14137/1", "focus": {}, "pim17": []}
    for name, cfg in FOCUS.items():
        img_bgr = cv2.imread(cfg["img"])
        H, W = img_bgr.shape[:2]
        # annotated original
        ann = build_annotated(name, cfg, img_bgr)
        save_rgb(ann, ASSETS / f"{name}_original_annotated.jpg", max_width=1500)
        # candidate crops
        for cid, c in cfg["candidates"].items():
            crop = crop_context(img_bgr, c["bbox"])
            save_rgb(crop, ASSETS / f"{name}_crop_{cid}.png", max_width=None)
        # layout data for pim/trufor
        z = np.load(CACHE / "trufor_raw" / cfg["tf_key"] / "result.npz")
        tmap, tconf = z["map"], z["conf"]
        save_rgb(annotate_heat(heatmap_rgb(tmap, H, W), cfg, H, W),
                 ASSETS / f"{name}_trufor_anomaly_full.jpg", max_width=1400)
        save_rgb(annotate_heat(heatmap_rgb(tconf, H, W), cfg, H, W),
                 ASSETS / f"{name}_trufor_reliability_full.jpg", max_width=1400)
        if cfg.get("pim_key"):
            pmap = np.load(CACHE / "pim_raw" / cfg["pim_key"] / "map.npz")["map_uint8"].astype(np.float32) / 255.0
            save_rgb(annotate_heat(heatmap_rgb(pmap, H, W), cfg, H, W),
                     ASSETS / f"{name}_pim_anomaly_full.jpg", max_width=1400)
        # truth mask assets
        if cfg.get("mask"):
            m = cv2.imread(cfg["mask"], cv2.IMREAD_GRAYSCALE)
            Image.fromarray(m).save(ASSETS / f"{name}_truth_mask.png")
            rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
            mask = m > 0
            rgb[mask] = rgb[mask] * 0.45 + np.array(COLORS["truth"], dtype=np.float32) * 0.55
            overlay = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
            save_rgb(overlay, ASSETS / f"{name}_truth_overlay.jpg", max_width=1200)
            if cfg.get("authentic"):
                au = cv2.imread(cfg["authentic"])
                ys, xs = np.where(mask)
                y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
                pad = 25
                ya, yb = max(0, y0 - pad), min(m.shape[0], y1 + pad)
                xa, xb = max(0, x0 - pad), min(m.shape[1], x1 + pad)
                panel = np.hstack([au[ya:yb, xa:xb], img_bgr[ya:yb, xa:xb]])
                panel_rgb = cv2.cvtColor(panel, cv2.COLOR_BGR2RGB)
                pil = Image.fromarray(panel_rgb).resize(
                    (panel_rgb.shape[1] * 4, panel_rgb.shape[0] * 4), Image.LANCZOS)
                save_rgb(pil, ASSETS / f"{name}_truth_authentic_vs_edited.png", max_width=None)
        # model-visible artifacts
        sess_dir, trace = find_session_dir(cfg["C"])
        artifacts = {}
        if sess_dir and sess_dir.exists():
            mapping = {
                "model_visible_trufor_crop": "model_original_crop_E-{}".format(
                    [t for t in trace["evidence_chain"] if t.get("call_id") == "trufor"][0]["evidence_id"].split("-")[1]),
                "model_visible_trufor_anomaly": "model_anomaly_map_E-{}".format(
                    [t for t in trace["evidence_chain"] if t.get("call_id") == "trufor"][0]["evidence_id"].split("-")[1]),
                "model_visible_trufor_reliability": "model_confidence_map_E-{}".format(
                    [t for t in trace["evidence_chain"] if t.get("call_id") == "trufor"][0]["evidence_id"].split("-")[1]),
            }
            if any(t.get("call_id") == "pim" for t in trace["evidence_chain"]):
                peid = [t for t in trace["evidence_chain"] if t.get("call_id") == "pim"][0]["evidence_id"].split("-")[1]
                mapping["model_visible_pim_crop"] = f"model_original_crop_E-{peid}"
                mapping["model_visible_pim_anomaly"] = f"model_anomaly_map_E-{peid}"
            for key, stem in mapping.items():
                src = sess_dir / (stem + ".png")
                if src.exists():
                    im = Image.open(src)
                    dst = ASSETS / f"{name}_{key}.jpg"
                    save_rgb(im, dst, max_width=1400)
                    artifacts[key] = dst.name
                    if im.width <= 350 and key in ("model_visible_trufor_crop", "model_visible_trufor_anomaly", "model_visible_trufor_reliability"):
                        up = im.resize((im.width * 3, im.height * 3), Image.LANCZOS)
                        up_name = f"{name}_{key}_x3.png"
                        save_rgb(up, ASSETS / up_name, max_width=None)
                        artifacts[key + "_x3"] = up_name
            # layout metadata
            trufor_tok = [t for t in trace["evidence_chain"] if t.get("call_id") == "trufor"][0]
            layout = trufor_tok.get("model_image_layout") or {}
            crop_info = layout.get("original_crop") or {}
            artifacts["trufor_crop_layout"] = {
                "canvas_size": crop_info.get("canvas_size"),
                "content_box": crop_info.get("content_box"),
                "region_source": crop_info.get("region_source"),
                "region_pixels": crop_info.get("region_pixels"),
                "region_normalized_1000": crop_info.get("region_normalized_1000"),
                "crop_size": crop_info.get("crop_size"),
                "source_size": crop_info.get("source_size"),
            }
            if any(t.get("call_id") == "pim" for t in trace["evidence_chain"]):
                pim_tok = [t for t in trace["evidence_chain"] if t.get("call_id") == "pim"][0]
                pl = (pim_tok.get("model_image_layout") or {}).get("original_crop") or {}
                artifacts["pim_crop_layout"] = {
                    "canvas_size": pl.get("canvas_size"),
                    "content_box": pl.get("content_box"),
                    "region_source": pl.get("region_source"),
                    "region_pixels": pl.get("region_pixels"),
                    "region_normalized_1000": pl.get("region_normalized_1000"),
                    "crop_size": pl.get("crop_size"),
                    "source_size": pl.get("source_size"),
                }
        metrics = trace_metrics(trace, cfg, img_bgr)
        A = analyze_trace(cfg["A"])
        C = analyze_trace(cfg["C"])
        data["focus"][name] = {
            "config": {k: cfg[k] for k in ("title", "sample_id", "truth", "notes",
                                           "pim_requested", "pim_actual_bbox1000")},
            "image_size_wh": [W, H],
            "candidates": cfg["candidates"],
            "metrics": metrics,
            "artifacts": artifacts,
            "A": A,
            "C": C,
            "conversations_identical_A_C": [m["text"] for m in A["messages"] if m["role"] == "gpt"] ==
                                               [m["text"] for m in C["messages"] if m["role"] == "gpt"],
            "raw_outputs_identical_A_C": A["raw_outputs"] == C["raw_outputs"],
        }
        print("built", name, "assets", len(list(ASSETS.glob(name + "*"))), "convs_eq",
              data["focus"][name]["raw_outputs_identical_A_C"])
    json.dump(data, open(OUT / "analysis_data_14137.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("wrote", OUT / "analysis_data_14137.json")


if __name__ == "__main__":
    main()
