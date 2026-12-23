#!/usr/bin/env python3
"""§14.183 offline XY/YX coordinate-order audit (A2 60-image run).

Reads A2 60 records/traces, the 60-sample manifest, GT masks and the existing
baseline60 TruFor/PIM caches.  No model or expert inference is run and no
runtime code/prompt/threshold is changed.  Each MLLM-written bbox is scored
under two offline interpretations:
  - current pipeline: [ymin, xmin, ymax, xmax]  (YX)
  - swapped hypothesis: [xmin, ymin, xmax, ymax] reinterpreted as YX
    (i.e. [b, a, d, c] before entering the pipeline)
Both interpretations are diagnostic only; neither is selected by GT as an
official result.
"""
from __future__ import annotations

import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from review_14183_common import (  # noqa: E402
    ASSETS, EXP, HTML_DIR, OUT, CACHE, MapIndex, all_tokens, bbox_pixels,
    cand_match, clean_text, collect_candidates, compose_row, ensure_dirs,
    first_planning_fields, first_planning_text, get_font, heat_overlay,
    load_arm, load_mask_for, load_per_image, load_rgb, load_samples, region_stats,
    rel_asset, render_overlay_panel, resize_map, with_title, write_json,
    draw_box, COLORS,
)
from eval200_14142_common import mask_data  # noqa: E402
from analyze_deep_state_visual_order_14181 import _bbox_iou, _valid_bbox, classify_suspected_region  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def swap_bbox(b: List[int]) -> List[int]:
    """Raw [a,b,c,d] interpreted as model XY -> correct YX [b,a,d,c]."""
    return [int(b[1]), int(b[0]), int(b[3]), int(b[2])]


def is_full_frame(b: List[int]) -> bool:
    return _valid_bbox(b) and b[0] <= 0 and b[1] <= 0 and b[2] >= 1000 and b[3] >= 1000


def xy_swap_iou(b: List[int]) -> float:
    return round(_bbox_iou(b, swap_bbox(b)), 6)


def gt_metrics_for(bbox: List[int], md) -> dict:
    if md is None:
        return {"available": False}
    width, height, mask, truth_bbox = md
    py0, px0, py1, px1 = bbox_pixels(bbox, height, width)
    pred = np.zeros((height, width), dtype=bool)
    pred[py0:py1, px0:px1] = True
    inter = int((pred & mask).sum())
    union = int((pred | mask).sum())
    iou_mask = float(inter / union) if union else 0.0
    iou_bbox = float(_bbox_iou([py0, px0, py1, px1], truth_bbox))
    return {
        "available": True,
        "pixels_yxyx": [py0, px0, py1, px1],
        "gt_bbox_pixels_yxyx": list(map(int, truth_bbox)),
        "iou_bbox": round(iou_bbox, 6),
        "iou_mask": round(iou_mask, 6),
        "hit_iou_bbox_ge_0_1": bool(iou_bbox >= 0.1),
        "mask_pixels": int(mask.sum()),
    }


MANUAL = {
    ("columbia__canonxt_kodakdcs330_sub_11__edited", (650, 250, 950, 600)): {
        "text_consistency": "favors_XY",
        "quote": "右侧有一个黄色橡皮鸭玩具；橡皮鸭的边缘有明显的不自然的白色轮廓",
        "note": "原图中橡皮鸭位于画面右侧中部；当前YX框落在左下空书架，交换XY框[250,650,600,950]才框住橡皮鸭并与TruFor c1[264,692,630,973]及GT高度重合。",
        "key_case": True,
    },
    ("columbia__canonxt_kodakdcs330_sub_19__edited", (710, 450, 999, 760)): {
        "text_consistency": "favors_XY",
        "quote": "图像右下角有一块明显的区域，其内容与主体植物不一致……边缘有不自然的切割痕迹",
        "note": "文字明确指向右下角局部植物块；当前YX框为底部偏中的桌面/地面，交换XY框[450,710,760,999]与GT/TruFor c1[454,708,766,1000]几乎重合。",
        "key_case": True,
    },
    ("columbia__canong3_kodakdcs330_sub_13__edited", (300, 0, 1000, 1000)): {
        "text_consistency": "favors_XY",
        "quote": "左侧显示电脑显示器……右侧是绿色植物的叶子……图像中间有一条明显的垂直分界线",
        "note": "当前YX框为底部横条(覆盖显示器下部/植物下部)；交换XY框[0,300,1000,1000]为右侧纵向区域，覆盖右侧植物与垂直分界线，且GT IoU .748 vs .359、candidate IoU .842 vs .429；两框重叠IoU .538，列入近似/重叠歧义单列，但文字/GT/候选均指向交换XY。",
        "key_case": True,
    },
    ("columbia__canong3_kodakdcs330_sub_18__edited", (200, 300, 800, 900)): {
        "text_consistency": "order_indistinguishable",
        "quote": "该区域包含书页与植物的交界处，是视觉上最可疑的区域。",
        "note": "两个解释都覆盖书页/植物交界；交换框在GT mask(.289 vs .156)和候选(.303 vs .168)略高，但两框自身重叠IoU .532，文字没有方向性，作为近似对称歧义案例单列，不用于顺序倾向统计。",
        "key_case": False,
    },
    ("eb_gen_026_bird__edited", (190, 100, 700, 700)): {
        "text_consistency": "order_indistinguishable",
        "quote": "the central bird-like subject, as it is the most anomalous element",
        "note": "文字仅说中央鸟形主体；YX与交换框都覆盖中央主体，两框IoU .739；GT mask .666(XY) vs .612(YX)略偏XY，候选对两框IoU相同(.397)，列为近似对称/无法区分案例。",
        "key_case": True,
    },
    ("eb_gen_026_bird__original", (280, 150, 750, 580)): {
        "text_consistency": "favors_XY",
        "quote": "the region containing the yellow bird-like creature",
        "note": "目视原图，交换XY框[150,280,580,750]更贴合黄色鸟形主体的头/身/尾；当前YX框偏左下并包含更多珊瑚。无GT mask；TruFor区域平均响应反而YX略高(.075 vs .063)、最强候选c1在左下珊瑚；仅作文字/目视一致性判断，不能据此选正式坐标。",
        "key_case": False,
    },
    ("autosplice__51724__authentic", (300, 100, 600, 400)): {
        "text_consistency": "favors_XY",
        "quote": "镜片反射区域，包含卡通图像；太阳镜镜片反射出一个清晰的、色彩鲜艳的卡通图像",
        "note": "原图卡通反射位于左侧镜片(画面中上部)；当前YX框落在左侧头发/脸缘，交换XY框[100,300,400,600]覆盖卡通镜片，且TruFor c1[141,327,547,620]更接近交换框(候选IoU .511 vs .094；区域mean .560 vs .163)。模型后续PIM请求又直接复制了TruFor c1的YX坐标。",
        "key_case": True,
    },
    ("autosplice__51724__edited", (0, 0, 1000, 1000)): {
        "text_consistency": "full_frame",
        "quote": "[0, 0, 1000, 1000]",
        "note": "全图框；YX与交换完全相同，不含坐标顺序信息。",
        "key_case": False,
    },
    ("columbia__canong3_kodakdcs330_sub_04__edited", (0, 0, 500, 500)): {
        "text_consistency": "order_indistinguishable",
        "quote": "[0, 0, 500, 500]（覆盖洞口及周围区域）",
        "note": "bbox四个数字在对角上成对相等，YX与XY变换结果同为[0,0,500,500]；文字指向左侧洞口区域，该框覆盖之，但无法用于判断坐标顺序；GT/候选两解释完全相同。",
        "key_case": False,
    },
    ("eb_gen_016_letter_style_real__original", (0, 300, 1000, 700)): {
        "text_consistency": "favors_YX",
        "quote": "[0, 300, 1000, 700]（覆盖字母区域）；墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样",
        "note": "原图白色字母横向贯穿画面中部的整行；当前YX框[0,300,1000,700]是中部横带，完整覆盖字母行；交换XY框[300,0,700,1000]变成中部竖带，只覆盖部分字母。该框是少数文字/画面明确支持YX的案例；无GT mask且TruFor两解释几乎无响应(mean .011/.012)。",
        "key_case": True,
    },
    ("eb_gen_016_letter_style_real__edited", (0, 0, 1000, 1000)): {
        "text_consistency": "full_frame",
        "quote": "[0, 0, 1000, 1000]（整个图像，因怀疑整体为AI生成或局部编辑）",
        "note": "全图框；不含顺序信息。",
        "key_case": False,
    },
    ("eb_gen_024_cat__edited", (0, 0, 1000, 1000)): {
        "text_consistency": "full_frame",
        "quote": "[0, 0, 1000, 1000]（全图）",
        "note": "全图框；不含顺序信息。",
        "key_case": False,
    },
    ("mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", (0, 0, 1000, 1000)): {
        "text_consistency": "full_frame",
        "quote": "[0, 0, 1000, 1000]（全图，因整体风格和细节异常需全局评估）",
        "note": "全图框；不含顺序信息。",
        "key_case": False,
    },
    ("eb_gen_081_ostrich__edited", (870, 900, 980, 980)): {
        "text_consistency": "order_indistinguishable",
        "quote": "[870, 900, 980, 980]（水印区域）……水印“Parti ImagenSR”位于图像右下角",
        "note": "文字说右下角水印；YX框[870,900,980,980]与交换框[900,870,980,980]都落在右下角水印附近，两框IoU .571；列为近似对称歧义案例。GT掩码在中央新增鸵鸟区域，两解释对GT IoU均为0(定位偏差本身与坐标顺序无关)。",
        "key_case": False,
    },
    ("eb_gen_081_ostrich__original", (870, 900, 990, 990)): {
        "text_consistency": "order_indistinguishable",
        "quote": "[870, 900, 990, 990]（水印区域）；右下角有“Parti ImagenSR”的水印",
        "note": "两解释均覆盖右下角水印，框IoU .600；无法区分XY/YX。",
        "key_case": False,
    },
    ("genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", (300, 400, 600, 700)): {
        "text_consistency": "inconclusive",
        "quote": "[300, 400, 600, 700]（无人机主体及其周围地面区域）",
        "note": "原图无人机位于画面中央；当前YX框与交换XY框都覆盖无人机主体及周围地面，文字无方向词，目视也难以仅凭描述区分；无GT mask；TruFor两解释均很弱(mean .039 vs .035，peak .220，high-fraction 0)，不能提供方向证据。",
        "key_case": True,
    },
    ("genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95", (300, 100, 700, 500)): {
        "text_consistency": "favors_XY",
        "quote": "[300, 100, 700, 500]（黄色椅子所在区域，作为局部编辑优先检查区域）",
        "note": "原图黄色悬挂椅位于画面右侧；当前YX框在左侧中部(主要落在绿色椅/窗)，交换XY框[100,300,500,700]偏上中部，仍只覆盖黄色椅左缘但重叠明显多于YX(对PIM独立候选c4[141,634,628,892]的IoU .090 vs 0)；TruFor峰值/均值也交换框略高(peak .570 vs .257)。两解释都未精确框住黄椅，方向支持属弱证据。",
        "key_case": True,
    },
    ("genimage__SD15__836_sdv5_00039__q95", (200, 150, 800, 500)): {
        "text_consistency": "favors_XY",
        "quote": "一副红色镜框的太阳镜……镜片为深黑色",
        "note": "原图太阳镜位于画面中右部；当前YX框偏左下(覆盖左镜腿/下方路面)，交换XY框[150,200,500,800]覆盖两片镜片和镜框，更贴合文字。无GT mask；TruFor响应都偏低但交换框略高(mean .075 vs .021，high-fraction .029 vs .0009)，候选IoU交换框略高(.089 vs .005)。",
        "key_case": True,
    },
    ("mnw__Real__DIV2K_valid_HR__0824__q95", (300, 200, 650, 750)): {
        "text_consistency": "inconclusive",
        "quote": "[300, 200, 650, 750]  (船舵及其周围区域)",
        "note": "原图木质船舵位于画面中央，形状近圆；YX框[300,200,650,750]与交换框[200,300,750,650]中心相同、均覆盖船舵，仅长宽方向不同，文字无方向性，无法仅凭文字/画面区分。无GT mask；TruFor两解释均弱(mean .032 vs .021，peak .998但high-fraction .021 vs .008)，候选IoU YX略高(.030 vs .006)，证据不一致。",
        "key_case": True,
    },
    ("autosplice__41587__edited", (742, 0, 1000, 193)): {
        "text_consistency": "candidate_copy_YX_consistent",
        "quote": "调用 <call_pim> 以复核 TruFor 的高响应区域 [742, 0, 1000, 193]……原图中该区域为黄色出租车车顶和部分车体",
        "note": "PIM请求bbox与TruFor c1[742,0,1000,193]逐位相同(IoU 1.0)，属引用专家候选而非自行视觉定位；YX解释与候选/原图左下黄色出租车区域一致，交换XY框对候选IoU降到0。",
        "key_case": True,
    },
    ("autosplice__51724__authentic", (141, 327, 547, 620)): {
        "text_consistency": "candidate_copy_YX_consistent",
        "quote": "Suspected Region: [141, 327, 547, 620] （镜片反射区域）；调用 pim 工具对镜片反射区域进行局部编辑检测",
        "note": "PIM请求bbox与TruFor c1[141,327,547,620]逐位相同(IoU 1.0)，不是新的自行定位；YX解释与候选/卡通镜片一致，交换框对候选IoU .255。",
        "key_case": False,
    },
    ("autosplice__55762__edited", (406, 365, 652, 529)): {
        "text_consistency": "candidate_copy_YX_consistent",
        "quote": "候选区域 c1 [406, 365, 652, 529] 对应的是乐高积木与苔藓地面的交界处",
        "note": "PIM请求bbox与TruFor c1[406,365,652,529]逐位相同(IoU 1.0)，文字明确是在复核专家候选；YX解释与候选一致。",
        "key_case": False,
    },
    ("genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95", (964, 334, 1000, 394)): {
        "text_consistency": "candidate_copy_YX_consistent",
        "quote": "Suspected Region: [964, 334, 1000, 394]（TruFor c1 候选区域，位于图像右下角，为原图中可见的石墙纹理区域）",
        "note": "PIM请求bbox与TruFor c1[964,334,1000,394]逐位相同(IoU 1.0)，属专家候选引用；坐标本身按YX协议传递，但模型把其位置描述成“右下角”并不准确(YX框在底部中段，交换框在右缘中部)，属于文字位置描述偏差而非新的自行坐标。",
        "key_case": False,
    },
}

def add_roles(store: Dict[Tuple[str, Tuple[int, ...]], dict], sample_id: str,
              bbox: List[int], role: str, detail: Optional[dict] = None):
    if not (isinstance(bbox, list) and len(bbox) == 4):
        return
    b = [int(v) for v in bbox]
    key = (sample_id, tuple(b))
    if key not in store:
        store[key] = {
            "sample_id": sample_id, "raw_bbox": b,
            "roles": [], "role_details": [],
        }
    item = store[key]
    if role not in item["roles"]:
        item["roles"].append(role)
    item["role_details"].append({"role": role, **(detail or {})})


def extract_all_a2():
    samples = load_samples()
    records = load_arm("A2")
    per = load_per_image()
    idx = MapIndex()
    occurrences: Dict[Tuple[str, Tuple[int, ...]], dict] = {}
    empty_stats = {
        "planning_region_none": 0, "planning_region_missing": 0,
        "first_turn_no_bbox": 0, "first_local_no_bbox": 0,
        "pim_requests_total": 0, "pim_requests_with_bbox": 0,
        "pim_requests_no_bbox": 0,
        "trufor_requests_total": 0, "trufor_requests_with_bbox": 0,
        "final_suspicious_empty": 0, "final_suspicious_total_bboxes": 0,
        "final_expert_reference": 0, "final_self_generated": 0,
    }
    per_sample_meta = {}
    map_match_log = []
    for sid in sorted(samples):
        sample = samples[sid]
        rec = records[sid]
        tr = load_arm_trace(rec)
        evs = rec.get("investigation_events", []) or []
        pf = first_planning_fields(tr, rec)
        planning_text = first_planning_text(tr, rec)
        reg = classify_suspected_region(pf.get("Suspected Region"))
        if reg["kind"] == "bbox" and _valid_bbox(reg["bbox"]) or (reg["kind"] == "bbox" and reg.get("bbox")):
            add_roles(occurrences, sid, reg["bbox"], "planning_region",
                      {"planning_excerpt": clean_text(pf.get("Suspected Region"), 400),
                       "full_planning": clean_text(planning_text, 1600),
                       "visual_observation": clean_text(pf.get("Visual Observation"), 800),
                       "suspected_anomalies": clean_text(pf.get("Suspected Anomalies"), 900)})
        elif reg["kind"] == "none":
            empty_stats["planning_region_none"] += 1
        else:
            empty_stats["planning_region_missing"] += 1

        # first model turn call bbox (only if the first turn carried a bbox)
        first_turn = next((e for e in evs if e.get("kind") == "model_turn"), None)
        first_turn_bbox = None
        first_turn_tool = None
        if first_turn:
            for c in first_turn.get("calls") or []:
                if c.get("bbox"):
                    first_turn_bbox = c["bbox"]
                    first_turn_tool = c.get("tool")
                    break
        if first_turn_bbox:
            add_roles(occurrences, sid, first_turn_bbox, "first_turn_call",
                      {"tool": first_turn_tool})
        else:
            empty_stats["first_turn_no_bbox"] += 1

        # all expert requests; first local *event* (even if it had no bbox)
        # defines whether a later call can be the first local call with a bbox.
        first_local_event_seen = False
        for e in evs:
            if e.get("kind") != "expert_request":
                continue
            tool = e.get("tool")
            bbox = e.get("requested_bbox")
            trigger = e.get("trigger")
            turn = e.get("model_turn", e.get("turn"))
            if tool == "pim":
                empty_stats["pim_requests_total"] += 1
                if bbox:
                    empty_stats["pim_requests_with_bbox"] += 1
                else:
                    empty_stats["pim_requests_no_bbox"] += 1
            if tool == "trufor":
                empty_stats["trufor_requests_total"] += 1
                if bbox:
                    empty_stats["trufor_requests_with_bbox"] += 1
            is_first_local = False
            if tool in ("trufor", "pim") and not first_local_event_seen:
                first_local_event_seen = True
                is_first_local = bool(bbox)
                if not bbox:
                    empty_stats["first_local_no_bbox"] += 1
            if tool in ("trufor", "pim") and bbox:
                role = "pim_request" if tool == "pim" else "trufor_request"
                add_roles(occurrences, sid, bbox, role,
                          {"tool": tool, "trigger": trigger, "turn": turn,
                           "model_turn": e.get("model_turn"),
                           "pim_call_role": e.get("pim_call_role")})
                if is_first_local:
                    add_roles(occurrences, sid, bbox, "first_local_call",
                              {"tool": tool, "trigger": trigger, "turn": turn})
        if not first_local_event_seen:
            empty_stats["first_local_no_bbox"] += 1

        # final suspicious_regions: distinguish referenced expert candidates
        cands = collect_candidates(tr)
        final_bs = []
        for sr in rec.get("suspicious_regions") or []:
            b = sr.get("bbox") if isinstance(sr, dict) else None
            if not (isinstance(b, list) and len(b) == 4):
                continue
            final_bs.append(b)
            empty_stats["final_suspicious_total_bboxes"] += 1
            best_c = None
            for c in cands:
                cb = c.get("bbox")
                if not cb:
                    continue
                iou = _bbox_iou(b, cb)
                if best_c is None or iou > best_c[0]:
                    best_c = (iou, c)
            best_self = None
            for (sid2, bb), it in occurrences.items():
                if sid2 != sid or not bb:
                    continue
                if set(it["roles"]) <= {"planning_region", "first_turn_call", "trufor_request", "first_local_call", "pim_request"}:
                    iou = _bbox_iou(b, list(bb))
                    if best_self is None or iou > best_self[0]:
                        best_self = (iou, list(bb))
            if best_c and best_c[0] >= 0.9:
                empty_stats["final_expert_reference"] += 1
                add_roles(occurrences, sid, b, "final_suspicious_expert_reference",
                          {"candidate_id": best_c[1]["candidate_id"],
                           "candidate_bbox": best_c[1]["bbox"],
                           "candidate_sources": best_c[1]["sources"],
                           "iou_to_candidate": round(best_c[0], 4),
                           "reason": clean_text(sr.get("reason") if isinstance(sr, dict) else "", 500)})
            else:
                empty_stats["final_self_generated"] += 1
                add_roles(occurrences, sid, b, "final_suspicious_self",
                          {"best_candidate_iou": round(best_c[0], 4) if best_c else None,
                           "best_self_iou": round(best_self[0], 4) if best_self else None,
                           "reason": clean_text(sr.get("reason") if isinstance(sr, dict) else "", 500)})
        if not final_bs:
            empty_stats["final_suspicious_empty"] += 1

        per_sample_meta[sid] = {
            "sample_id": sid, "dataset": sample.get("dataset"),
            "label": sample.get("label"),
            "truth_local": sample.get("local_manipulation"),
            "has_gt_mask": bool(sample.get("mask_path")),
            "planning_fields_present": bool(pf),
        }
        # stash maps sources for later per-sample loop? reload below to keep memory low
    return samples, records, per, idx, occurrences, empty_stats, per_sample_meta


def load_arm_trace(rec: dict) -> dict:
    from review_14183_common import _load_trace_for_record
    return _load_trace_for_record(rec)


def build_rows(samples, records, per, idx, occurrences, empty_stats, per_sample_meta):
    rows = []
    for key, it in sorted(occurrences.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        sid = it["sample_id"]
        sample = samples[sid]
        rec = records.get(sid, {})
        tr = load_arm_trace(rec)
        raw = it["raw_bbox"]
        valid = _valid_bbox(raw)
        full = is_full_frame(raw) if valid else False
        sw = swap_bbox(raw)
        sw_valid = _valid_bbox(sw)
        s_iou = xy_swap_iou(raw) if valid else None
        # image dims
        img_path = ROOT / sample["path"]
        with Image.open(img_path) as im:
            w, h = im.size
        md = mask_data(sample)
        gt_yx = gt_metrics_for(raw, md) if valid else {"available": False}
        gt_sw = gt_metrics_for(sw, md) if sw_valid else {"available": False}
        cands = collect_candidates(tr)
        cand_yx = cand_match(raw, cands) if valid else {}
        cand_sw = cand_match(sw, cands) if sw_valid else {}
        # TruFor candidates as delivered before any later PIM call
        prior_tf_cands = []
        for tok in all_tokens(tr):
            if tok.get("source") != "trufor_expert":
                continue
            for c in tok.get("candidate_regions", []) or []:
                cb = c.get("bbox_normalized_1000")
                if isinstance(cb, list) and len(cb) == 4:
                    prior_tf_cands.append({
                        "candidate_id": c.get("candidate_id"),
                        "bbox": [int(v) for v in cb],
                        "sources": c.get("sources") or ["trufor"],
                        "is_trufor": True, "is_pim": False,
                        "mean_response": c.get("mean_response"),
                        "reliability": c.get("reliability"),
                    })
        prior_tf_match = cand_match(raw, prior_tf_cands, kinds=("trufor",)) if valid else {}
        prior_tf_best = prior_tf_match.get("trufor")
        cand_ref_roles = []
        if "pim_request" in it["roles"] and prior_tf_best and prior_tf_best["bbox_iou"] >= 0.9:
            cand_ref_roles.append("pim_request_candidate_reference")
        if "final_suspicious_expert_reference" in it["roles"]:
            cand_ref_roles.append("final_suspicious_expert_reference")
        pim_req_candidate_ref = ("pim_request" in it["roles"] and bool(prior_tf_best) and prior_tf_best["bbox_iou"] >= 0.9)
        final_ref_only = ("final_suspicious_expert_reference" in it["roles"] and
                          not any(r in it["roles"] for r in ("planning_region", "first_turn_call", "trufor_request", "pim_request", "first_local_call")))
        self_roles_nonref = [r for r in it["roles"] if r not in ("final_suspicious_expert_reference",)]
        if pim_req_candidate_ref:
            self_roles_nonref = [r for r in self_roles_nonref if r != "pim_request"]
        is_self = bool(self_roles_nonref) and not final_ref_only
        if pim_req_candidate_ref and not [r for r in it["roles"] if r in ("planning_region", "first_turn_call", "trufor_request", "first_local_call")]:
            is_self = False
        # map resources & region stats (load per sample; cache in local dict)
        tf = idx.trufor_for(tr)
        pm = idx.pim_for(tr)
        tf_stats_yx = tf_stats_sw = pim_stats_yx = pim_stats_sw = {"available": False}
        tf_reason = pim_reason = None
        if tf is not None:
            tf_stats_yx = region_stats(tf["map"], tf["conf"], raw, h, w) if valid else {"available": False}
            tf_stats_sw = region_stats(tf["map"], tf["conf"], sw, h, w) if sw_valid else {"available": False}
        else:
            tf_reason = "trufor_map_not_matched"
        if pm is not None:
            pim_stats_yx = region_stats(pm["map"], None, raw, h, w) if valid else {"available": False}
            pim_stats_sw = region_stats(pm["map"], None, sw, h, w) if sw_valid else {"available": False}
        else:
            has_pim_tok = any(t.get("source") == "pim_expert" for t in all_tokens(tr))
            pim_reason = "pim_token_but_map_not_matched" if has_pim_tok else "no_pim_measurement_in_A2"
        # ambiguous geometry
        near_symmetric = bool(s_iou is not None and s_iou >= 0.5)
        ambiguous = bool((not valid) or full or near_symmetric)
        # roles excluding expert reference for orientation decision
        row = {
            "sample_id": sid, "dataset": sample.get("dataset"),
            "label": sample.get("label"), "truth_local": sample.get("local_manipulation"),
            "image_h": h, "image_w": w,
            "raw_bbox": raw, "raw_bbox_swap_as_yx": sw,
            "valid_bbox": valid, "swap_valid": sw_valid,
            "is_full_frame": full, "xy_swap_iou": s_iou,
            "near_symmetric": near_symmetric, "ambiguous_geometry": ambiguous,
            "is_mllm_self_generated": is_self,
            "pim_request_candidate_ref": pim_req_candidate_ref,
            "candidate_ref_roles": cand_ref_roles,
            "prior_trufor_candidate_match": prior_tf_best,
            "roles": it["roles"], "role_details": it["role_details"],
            "role_count": len(it["roles"]),
            "gt_available": gt_yx.get("available", False),
            "gt_iou_bbox_yx": gt_yx.get("iou_bbox"),
            "gt_iou_mask_yx": gt_yx.get("iou_mask"),
            "gt_hit_yx": gt_yx.get("hit_iou_bbox_ge_0_1"),
            "gt_iou_bbox_xy": gt_sw.get("iou_bbox"),
            "gt_iou_mask_xy": gt_sw.get("iou_mask"),
            "gt_hit_xy": gt_sw.get("hit_iou_bbox_ge_0_1"),
            "gt_bbox_pixels_yxyx": gt_yx.get("gt_bbox_pixels_yxyx"),
            "cand_max_iou_yx": cand_yx.get("max_candidate_iou") if cand_yx else None,
            "cand_max_iou_xy": cand_sw.get("max_candidate_iou") if cand_sw else None,
            "cand_yx": cand_yx, "cand_xy": cand_sw,
            "trufor_yx": tf_stats_yx, "trufor_xy": tf_stats_sw,
            "trufor_map_matched": tf is not None,
            "trufor_map_key": tf["key"] if tf else None,
            "pim_yx": pim_stats_yx, "pim_xy": pim_stats_sw,
            "pim_map_matched": pm is not None,
            "pim_map_key": pm["key"] if pm else None,
            "pim_unavailable_reason": pim_reason,
            "manual_text_consistency": None,
            "manual_note": None,
        }
        man = MANUAL.get((sid, tuple(raw)))
        if man is None:
            if "final_suspicious_expert_reference" in it["roles"]:
                man = {"text_consistency": "expert_candidate_reference",
                       "quote": "", "note": "最终suspicious_regions bbox与专家候选逐位一致，属引用专家候选坐标。",
                       "key_case": False}
            elif pim_req_candidate_ref:
                man = {"text_consistency": "candidate_copy_YX_consistent",
                       "quote": "", "note": "PIM请求bbox与会话中已有专家候选一致，属引用候选。",
                       "key_case": False}
            elif full:
                man = {"text_consistency": "full_frame", "quote": "",
                       "note": "全图框，不含坐标顺序信息。", "key_case": False}
            else:
                man = {"text_consistency": "inconclusive", "quote": "",
                       "note": "未标注方向性文字证据。", "key_case": False}
        row["manual_text_consistency"] = man.get("text_consistency")
        row["manual_quote"] = man.get("quote")
        row["manual_note"] = man.get("note")
        row["key_case"] = bool(man.get("key_case"))
        row["final_ref_iou_to_candidate"] = (
            it["role_details"][-1].get("iou_to_candidate")
            if "final_suspicious_expert_reference" in it["roles"] else None)
        rows.append(row)
    return rows



def _mean(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return round(statistics.mean(vals), 4) if vals else None


def compute_stats(rows, empty_stats):
    self_rows = [r for r in rows if r["is_mllm_self_generated"]]
    pim_refs = [r for r in rows if r["pim_request_candidate_ref"] and not r["is_mllm_self_generated"]]
    final_refs = [r for r in rows if "final_suspicious_expert_reference" in r["roles"]]
    amb = [r for r in self_rows if r["ambiguous_geometry"]]
    dis = [r for r in self_rows if not r["ambiguous_geometry"]]
    full = [r for r in self_rows if r["is_full_frame"]]
    near_sym = [r for r in self_rows if r["near_symmetric"] and not r["is_full_frame"]]

    def gt_stats(rs):
        with_gt = [r for r in rs if r.get("gt_available")]
        if not with_gt:
            return {"n": 0}
        bwins = sum(1 for r in with_gt if (r["gt_iou_mask_xy"] or 0) > (r["gt_iou_mask_yx"] or 0) + 1e-6)
        ywins = sum(1 for r in with_gt if (r["gt_iou_mask_yx"] or 0) > (r["gt_iou_mask_xy"] or 0) + 1e-6)
        ties = len(with_gt) - bwins - ywins
        return {
            "n": len(with_gt),
            "mean_iou_bbox_yx": _mean(r["gt_iou_bbox_yx"] for r in with_gt),
            "mean_iou_bbox_xy": _mean(r["gt_iou_bbox_xy"] for r in with_gt),
            "mean_iou_mask_yx": _mean(r["gt_iou_mask_yx"] for r in with_gt),
            "mean_iou_mask_xy": _mean(r["gt_iou_mask_xy"] for r in with_gt),
            "mask_wins_yx": ywins, "mask_wins_xy": bwins, "mask_ties": ties,
            "hit_yx": sum(bool(r["gt_hit_yx"]) for r in with_gt),
            "hit_xy": sum(bool(r["gt_hit_xy"]) for r in with_gt),
            "cases": [{
                "sample_id": r["sample_id"], "raw_bbox": r["raw_bbox"],
                "ambiguous_geometry": r["ambiguous_geometry"],
                "iou_bbox_yx": r["gt_iou_bbox_yx"], "iou_bbox_xy": r["gt_iou_bbox_xy"],
                "iou_mask_yx": r["gt_iou_mask_yx"], "iou_mask_xy": r["gt_iou_mask_xy"],
            } for r in with_gt],
        }

    def cand_stats(rs):
        rr = [r for r in rs if r.get("cand_max_iou_yx") is not None and r.get("cand_max_iou_xy") is not None]
        if not rr:
            return {"n": 0}
        return {
            "n": len(rr),
            "mean_max_iou_yx": _mean(r["cand_max_iou_yx"] for r in rr),
            "mean_max_iou_xy": _mean(r["cand_max_iou_xy"] for r in rr),
            "wins_yx": sum(r["cand_max_iou_yx"] > r["cand_max_iou_xy"] + 1e-6 for r in rr),
            "wins_xy": sum(r["cand_max_iou_xy"] > r["cand_max_iou_yx"] + 1e-6 for r in rr),
            "ties": sum(abs(r["cand_max_iou_yx"] - r["cand_max_iou_xy"]) <= 1e-6 for r in rr),
            "max_yx": max(r["cand_max_iou_yx"] for r in rr),
            "max_xy": max(r["cand_max_iou_xy"] for r in rr),
        }

    def resp_stats(rs, map_key):
        rr = [r for r in rs if r.get(map_key + "_yx", {}).get("available") and r.get(map_key + "_xy", {}).get("available")]
        out = {"n": len(rr)}
        for field in ["mean_response", "peak_response", "high_response_fraction", "confidence_mean", "low_confidence_fraction"]:
            if not rr or field not in rr[0][map_key + "_yx"]:
                continue
            a = [r[map_key + "_yx"][field] for r in rr]
            b = [r[map_key + "_xy"][field] for r in rr]
            out[field] = {
                "mean_yx": _mean(a), "mean_xy": _mean(b),
                "wins_yx": sum(x > y + 1e-9 for x, y in zip(a, b)),
                "wins_xy": sum(y > x + 1e-9 for x, y in zip(a, b)),
                "cases_xy_higher": [r["sample_id"] for r, x, y in zip(rr, a, b) if y > x + 1e-9],
            }
        return out

    stats = {
        "concrete_bbox_rows_total": len(rows),
        "unique_mllm_written_bboxes": len(rows),
        "self_generated": {
            "n_unique_bboxes": len(self_rows),
            "n_with_planning_region": sum("planning_region" in r["roles"] for r in self_rows),
            "n_planning_specific_nonfull": sum("planning_region" in r["roles"] and not r["is_full_frame"] for r in self_rows),
            "n_first_turn_call": sum("first_turn_call" in r["roles"] for r in self_rows),
            "n_first_local_call": sum("first_local_call" in r["roles"] for r in self_rows),
            "n_trufor_request": sum("trufor_request" in r["roles"] for r in self_rows),
            "n_full_frame": len(full),
            "n_near_symmetric_nonfull": len(near_sym),
            "n_ambiguous_total": len(amb),
            "n_disambiguating": len(dis),
            "disambiguating_rows": [{
                "sample_id": r["sample_id"], "raw_bbox": r["raw_bbox"],
                "roles": r["roles"],
                "manual_text_consistency": r["manual_text_consistency"],
            } for r in dis],
            "ambiguous_rows": [{
                "sample_id": r["sample_id"], "raw_bbox": r["raw_bbox"],
                "is_full_frame": r["is_full_frame"],
                "near_symmetric": r["near_symmetric"],
                "xy_swap_iou": r["xy_swap_iou"],
                "manual_text_consistency": r["manual_text_consistency"],
            } for r in amb],
            "gt_all": gt_stats(self_rows),
            "gt_disambiguating": gt_stats(dis),
            "candidate_all": cand_stats(self_rows),
            "candidate_disambiguating": cand_stats(dis),
            "trufor_map_available_rows": sum(r["trufor_map_matched"] for r in self_rows),
            "pim_map_available_rows": sum(r["pim_map_matched"] for r in self_rows),
            "trufor_response_disambiguating": resp_stats(dis, "trufor"),
            "pim_response_disambiguating": resp_stats(dis, "pim"),
            "trufor_response_all_self": resp_stats(self_rows, "trufor"),
            "manual_text_consistency_counts_all": dict(Counter(r["manual_text_consistency"] for r in self_rows)),
            "manual_text_consistency_counts_disambiguating": dict(Counter(r["manual_text_consistency"] for r in dis)),
        },
        "pim_request_candidate_references": {
            "n": len(pim_refs),
            "rows": [{
                "sample_id": r["sample_id"], "raw_bbox": r["raw_bbox"],
                "matched_candidate": r["prior_trufor_candidate_match"],
                "cand_iou_yx": r["cand_max_iou_yx"], "cand_iou_xy": r["cand_max_iou_xy"],
                "gt_iou_mask_yx": r["gt_iou_mask_yx"], "gt_iou_mask_xy": r["gt_iou_mask_xy"],
                "gt_iou_bbox_yx": r["gt_iou_bbox_yx"], "gt_iou_bbox_xy": r["gt_iou_bbox_xy"],
                "manual_text_consistency": r["manual_text_consistency"],
            } for r in pim_refs],
            "gt": gt_stats(pim_refs),
            "candidate": cand_stats(pim_refs),
            "trufor_response": resp_stats(pim_refs, "trufor"),
        },
        "final_suspicious_references": {
            "n": len(final_refs),
            "all_match_expert_candidate_exactly": all((r.get("final_ref_iou_to_candidate") or 0) >= 0.999 for r in final_refs),
            "min_iou_to_candidate": min([r.get("final_ref_iou_to_candidate") or 0 for r in final_refs] or [0]),
            "gt": gt_stats(final_refs),
            "candidate": cand_stats(final_refs),
            "rows": [{
                "sample_id": r["sample_id"], "raw_bbox": r["raw_bbox"],
                "matched_candidate_iou": r.get("final_ref_iou_to_candidate"),
                "candidate_match_yx": (r.get("cand_yx") or {}).get("trufor") or (r.get("cand_yx") or {}).get("pim"),
                "gt_iou_bbox_yx": r["gt_iou_bbox_yx"], "gt_iou_mask_yx": r["gt_iou_mask_yx"],
            } for r in final_refs],
        },
        "empty_or_absent_bbox_stats": empty_stats,
        "notes": [
            "双坐标仅离线诊断；不以GT选择正式坐标，不改变运行时。",
            "self_generated=首轮planning具体/全图框+唯一一个跨轮自行TruFor请求(9e37)；4个PIM请求bbox均为复制TruFor c1，17个最终suspicious_regions均为复制专家候选，单列为引用专家候选。",
            "ambiguous_geometry定义: 全图框 或 YX与交换框IoU>=0.5(含YX/XY相同的对称框)；仅非歧义框用于顺序倾向汇总。",
        ],
    }
    return stats


def write_csv(rows, path: Path):
    cols = [
        "sample_id", "dataset", "label", "truth_local", "roles",
        "is_mllm_self_generated", "pim_request_candidate_ref",
        "final_suspicious_expert_reference", "raw_bbox", "raw_bbox_swap_as_yx",
        "xy_swap_iou", "is_full_frame", "near_symmetric", "ambiguous_geometry",
        "gt_available", "gt_iou_bbox_yx", "gt_iou_bbox_xy", "gt_iou_mask_yx", "gt_iou_mask_xy",
        "gt_hit_yx", "gt_hit_xy",
        "cand_max_iou_yx", "cand_max_iou_xy",
        "trufor_mean_yx", "trufor_mean_xy", "trufor_peak_yx", "trufor_peak_xy",
        "trufor_high_frac_yx", "trufor_high_frac_xy",
        "trufor_conf_mean_yx", "trufor_conf_mean_xy",
        "trufor_low_conf_frac_yx", "trufor_low_conf_frac_xy",
        "pim_mean_yx", "pim_mean_xy", "pim_peak_yx", "pim_peak_xy",
        "pim_high_frac_yx", "pim_high_frac_xy", "pim_unavailable_reason",
        "manual_text_consistency", "manual_quote", "manual_note",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            flat = {k: r.get(k) for k in cols}
            flat["roles"] = ";".join(r.get("roles") or [])
            flat["raw_bbox_swap_as_yx"] = str(r.get("raw_bbox_swap_as_yx"))
            flat["final_suspicious_expert_reference"] = "final_suspicious_expert_reference" in (r.get("roles") or [])
            for side in ("yx", "xy"):
                tf = r.get(f"trufor_{side}") or {}
                pm = r.get(f"pim_{side}") or {}
                flat[f"trufor_mean_{side}"] = tf.get("mean_response")
                flat[f"trufor_peak_{side}"] = tf.get("peak_response")
                flat[f"trufor_high_frac_{side}"] = tf.get("high_response_fraction")
                flat[f"trufor_conf_mean_{side}"] = tf.get("confidence_mean")
                flat[f"trufor_low_conf_frac_{side}"] = tf.get("low_confidence_fraction")
                flat[f"pim_mean_{side}"] = pm.get("mean_response")
                flat[f"pim_peak_{side}"] = pm.get("peak_response")
                flat[f"pim_high_frac_{side}"] = pm.get("high_response_fraction")
            w.writerow(flat)


def _fmt(v, nd=3):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, (int, float)):
        return f"{v:.{nd}f}" if abs(v) < 1000 else str(v)
    return str(v)


def render_coordinate_assets(rows, samples, records, per):
    import html as _html
    ASSETS_CD = HTML_DIR / "assets/coord"
    ASSETS_CD.mkdir(parents=True, exist_ok=True)
    card_rows = [r for r in rows if r["is_mllm_self_generated"] or r["pim_request_candidate_ref"]]
    card_rows.sort(key=lambda r: (not r.get("key_case"), not r["is_mllm_self_generated"],
                                  r["sample_id"], r["raw_bbox"]))
    for i, r in enumerate(card_rows, 1):
        sid = r["sample_id"]
        sample = samples[sid]
        rec = records[sid]
        tr = load_arm_trace(rec)
        rgb = load_rgb(sample, 310)
        cands = collect_candidates(tr)
        cand_boxes = []
        for c in cands:
            cb = c.get("bbox")
            if not cb:
                continue
            if c.get("is_trufor") and c.get("is_pim"):
                lab, col = f"TP {c['candidate_id']}", COLORS["trufor"]
            elif c.get("is_trufor"):
                lab, col = f"T {c['candidate_id']}", COLORS["trufor"]
            elif c.get("is_pim"):
                lab, col = f"P {c['candidate_id']}", COLORS["pim"]
            else:
                continue
            cand_boxes.append({"bbox": cb, "label": lab, "color": col, "width": 3})
        # GT panel
        mask_arr = load_mask_for(sample, rgb.size)
        gtb = None
        if r.get("gt_bbox_pixels_yxyx"):
            py0, px0, py1, px1 = r["gt_bbox_pixels_yxyx"]
            gtb = [round(py0 / r["image_h"] * 1000), round(px0 / r["image_w"] * 1000),
                   round(py1 / r["image_h"] * 1000), round(px1 / r["image_w"] * 1000)]
        panels = [
            with_title(rgb.copy(), "Original", f"{r['image_w']}x{r['image_h']}", rgb.width),
            render_overlay_panel(rgb, [{"bbox": r["raw_bbox"], "label": "Current YX", "color": COLORS["yx"], "width": 5}],
                                 "Current YX interpretation", str(r["raw_bbox"]), target_w=310),
            render_overlay_panel(rgb, [{"bbox": r["raw_bbox_swap_as_yx"], "label": "Swapped XY->YX", "color": COLORS["xy"], "width": 5}],
                                 "Swapped XY->YX", str(r["raw_bbox_swap_as_yx"]), target_w=310),
            render_overlay_panel(rgb, cand_boxes, "TruFor / PIM candidates",
                                 "green=TruFor purple=PIM cyan=TruFor/PIM merged", target_w=310),
            render_overlay_panel(rgb, ([{"bbox": gtb, "label": "GT bbox", "color": COLORS["gt"], "width": 4}] if gtb else []),
                                 "GT mask / bbox",
                                 ("red=GT mask" if mask_arr is not None else "No GT mask (unedited)"),
                                 mask_arr=mask_arr, target_w=310),
        ]
        slug = re.sub(r"[^A-Za-z0-9]+", "_", sid)[:55]
        out = ASSETS_CD / f"coord_{i:02d}_{slug}.jpg"
        compose_row(panels, out, gap=6, quality=86)
        r["panel_path"] = rel_asset(out)
        r["card_index"] = i
    # diagnostic aggregate print
    return card_rows


def render_coordinate_html(rows, stats, card_rows, empty_stats, per, records):
    import html as _html
    self_rows = [r for r in rows if r["is_mllm_self_generated"]]
    pim_refs = [r for r in rows if r["pim_request_candidate_ref"] and not r["is_mllm_self_generated"]]
    final_refs = [r for r in rows if "final_suspicious_expert_reference" in r["roles"]]

    def metric_row(label, yx, xy, fmt=_fmt):
        return f"<tr><th>{_html.escape(label)}</th><td>{fmt(yx)}</td><td>{fmt(xy)}</td></tr>"

    def card_html(r):
        sid = r["sample_id"]
        tags = []
        tags.append("self" if r["is_mllm_self_generated"] else "pim_req_ref")
        tags.append("ambig" if r["ambiguous_geometry"] else "disambig")
        tags.append("key" if r.get("key_case") else "other")
        tags.append("cls_" + str(r.get("manual_text_consistency")))
        tr_yx = r.get("trufor_yx") or {}
        tr_xy = r.get("trufor_xy") or {}
        pm_yx = r.get("pim_yx") or {}
        pm_xy = r.get("pim_xy") or {}
        gt_av = bool(r.get("gt_available"))
        rows_m = "".join([
            metric_row("GT bbox IoU", r.get("gt_iou_bbox_yx"), r.get("gt_iou_bbox_xy")),
            metric_row("GT mask IoU", r.get("gt_iou_mask_yx"), r.get("gt_iou_mask_xy")),
            metric_row("TruFor/PIM候选最大bbox IoU", r.get("cand_max_iou_yx"), r.get("cand_max_iou_xy")),
            metric_row("TruFor区域mean", tr_yx.get("mean_response"), tr_xy.get("mean_response")),
            metric_row("TruFor区域peak", tr_yx.get("peak_response"), tr_xy.get("peak_response")),
            metric_row("TruFor高响应占比(≥0.5)", tr_yx.get("high_response_fraction"), tr_xy.get("high_response_fraction")),
            metric_row("TruFor可靠性mean(confidence)", tr_yx.get("confidence_mean"), tr_xy.get("confidence_mean")),
            metric_row("TruFor低可靠占比(<0.5)", tr_yx.get("low_confidence_fraction"), tr_xy.get("low_confidence_fraction")),
            metric_row("PIM区域mean", pm_yx.get("mean_response"), pm_xy.get("mean_response")),
            metric_row("PIM区域peak", pm_yx.get("peak_response"), pm_xy.get("peak_response")),
        ])
        pim_note = ""
        if not r.get("pim_map_matched"):
            pim_note = f"<div class='small'>PIM: {_html.escape(str(r.get('pim_unavailable_reason')))}</div>"
        pi = per.get(("A2", sid), {})
        rec = records[sid]
        quote = r.get("manual_quote") or ""
        note = r.get("manual_note") or ""
        role_badges = "".join(f"<span class='badge'>{_html.escape(x)}</span>" for x in r.get("roles", []))
        cls_badge = f"<span class='badge badge-cls'>{_html.escape(str(r.get('manual_text_consistency')))}</span>"
        key_badge = "<span class='badge badge-key'>重点</span>" if r.get("key_case") else ""
        amb_badge = "<span class='badge badge-amb'>歧义单列</span>" if r.get("ambiguous_geometry") else ""
        return f"""
        <article class="card" data-kind="{'self' if r['is_mllm_self_generated'] else 'pim_req_ref'}"
          data-ambig="{'yes' if r['ambiguous_geometry'] else 'no'}"
          data-key="{'yes' if r.get('key_case') else 'no'}"
          data-cls="{_html.escape(str(r.get('manual_text_consistency')))}">
          <div class="card-head">
            <div><b>#{r['card_index']:02d} {_html.escape(sid)}</b>
              <span class="small">[{_html.escape(_fmt(r['dataset']))} | label={_html.escape(str(r['label']))} | truth_local={_html.escape(str(r['truth_local']))}]</span></div>
            <div>{key_badge}{amb_badge}{cls_badge}</div>
          </div>
          <div class="badges">{role_badges}</div>
          <img class="panel" loading="lazy" src="{_html.escape(r['panel_path'])}" alt="coordinate panel">
          <div class="cols">
            <div>
              <p><b>raw bbox (当前按YX):</b> <code>{_html.escape(str(r['raw_bbox']))}</code><br>
              <b>交换为XY后按YX:</b> <code>{_html.escape(str(r['raw_bbox_swap_as_yx']))}</code><br>
              <b>YX/交换框IoU:</b> {_fmt(r.get('xy_swap_iou'))}　
              <b>全图框:</b> {_fmt(r.get('is_full_frame'))}　
              <b>近似对称:</b> {_fmt(r.get('near_symmetric'))}</p>
              <p><b>原文/描述依据:</b> {_html.escape(quote) or '—'}</p>
              <p><b>审核判断:</b> {_html.escape(note)}</p>
              <p class="small">A2最终 verdict/local: {_html.escape(str(pi.get('verdict')))}/{_html.escape(str(pi.get('local_pred')))}；
              executed_order: {_html.escape(str(rec.get('executed_order')))}；
              final suspicious bboxes: {_html.escape(str(pi.get('final_suspicious_bboxes')))}。</p>
            </div>
            <div>
              <table class="metrics">
                <tr><th>指标</th><th>当前YX</th><th>交换XY→YX</th></tr>
                {rows_m}
              </table>
              {pim_note}
              <div class="small">GT mask: {'有' if gt_av else '无(未编辑样本)'}。TruFor map matched: {r.get('trufor_map_matched')}；PIM map matched: {r.get('pim_map_matched')}。</div>
            </div>
          </div>
        </article>"""

    cards = "\n".join(card_html(r) for r in card_rows)
    # final references table
    fr_trs = []
    for r in final_refs:
        cm = (r.get("cand_yx") or {})
        best = cm.get("trufor") or cm.get("pim") or {}
        fr_trs.append(f"<tr><td>{_html.escape(r['sample_id'])}</td><td><code>{_html.escape(str(r['raw_bbox']))}</code></td>"
                      f"<td>{_html.escape(str(best.get('candidate_id')))} / {_html.escape(str(best.get('candidate_sources')))}</td>"
                      f"<td>{_fmt(r.get('final_ref_iou_to_candidate'))}</td>"
                      f"<td>{_fmt(r.get('gt_iou_bbox_yx'))} / {_fmt(r.get('gt_iou_mask_yx'))}</td>"
                      f"<td>{_fmt(r.get('gt_iou_bbox_xy'))} / {_fmt(r.get('gt_iou_mask_xy'))}</td></tr>")
    fr_table = "\n".join(fr_trs)

    # ambiguous table
    amb = [r for r in self_rows if r["ambiguous_geometry"]]
    amb_trs = []
    for r in amb:
        amb_trs.append(f"<tr><td>{_html.escape(r['sample_id'])}</td><td><code>{_html.escape(str(r['raw_bbox']))}</code></td>"
                       f"<td>{'全图' if r['is_full_frame'] else ('近似对称' if r['near_symmetric'] else '其他')}</td>"
                       f"<td>{_fmt(r.get('xy_swap_iou'))}</td><td>{_html.escape(str(r.get('manual_text_consistency')))}</td>"
                       f"<td>{_fmt(r.get('gt_iou_mask_yx'))} → {_fmt(r.get('gt_iou_mask_xy'))}</td>"
                       f"<td>{_html.escape(str(r.get('manual_note')))}</td></tr>")
    amb_table = "\n".join(amb_trs)

    # stats summaries
    ss = stats["self_generated"]
    gt_dis = ss["gt_disambiguating"]
    gt_all = ss["gt_all"]
    cand_dis = ss["candidate_disambiguating"]
    rdis = ss["trufor_response_disambiguating"]
    def resp_line(field, label):
        d = rdis.get(field)
        if not d:
            return f"<tr><td>{label}</td><td colspan='4'>n/a</td></tr>"
        return (f"<tr><td>{label}</td><td>{d['mean_yx']}</td><td>{d['mean_xy']}</td>"
                f"<td>{d['wins_yx']}</td><td>{d['wins_xy']}</td></tr>")
    resp_table = "\n".join([
        resp_line("mean_response", "TruFor区域mean"),
        resp_line("peak_response", "TruFor区域peak"),
        resp_line("high_response_fraction", "TruFor高响应占比(≥0.5)"),
        resp_line("confidence_mean", "TruFor可靠性mean(confidence)"),
        resp_line("low_confidence_fraction", "TruFor低可靠占比(<0.5)"),
    ])
    pim_ref_stats = stats["pim_request_candidate_references"]
    pim_ref_gt = pim_ref_stats["gt"]
    final_stats = stats["final_suspicious_references"]
    gt_all_rows = "".join(
        f"<tr><td>{_html.escape(c['sample_id'])}</td><td><code>{_html.escape(str(c['raw_bbox']))}</code></td>"
        f"<td>{_fmt(c['iou_bbox_yx'])} → {_fmt(c['iou_bbox_xy'])}</td>"
        f"<td>{_fmt(c['iou_mask_yx'])} → {_fmt(c['iou_mask_xy'])}</td>"
        f"<td>{'歧义' if c['ambiguous_geometry'] else '非歧义'}</td></tr>"
        for c in gt_all.get("cases", []))

    html_doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>§14.183 MLLM坐标XY/YX顺序离线审核</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;margin:0;background:#f5f6f8;color:#20242a;line-height:1.55}}
header{{background:#18202b;color:#fff;padding:22px 28px}}
header h1{{margin:0 0 6px;font-size:24px}} header p{{margin:4px 0;color:#cbd5e1}}
.wrap{{max-width:1680px;margin:0 auto;padding:18px 22px 60px}}
section{{background:#fff;border:1px solid #dce1e8;border-radius:8px;padding:16px 20px;margin:16px 0}}
h2{{font-size:19px;margin:4px 0 10px;border-left:4px solid #2563eb;padding-left:8px}}
h3{{font-size:16px;margin:14px 0 8px}}
table{{border-collapse:collapse;width:100%;font-size:13px}} th,td{{border:1px solid #d7dde5;padding:5px 7px;vertical-align:top;text-align:left}} th{{background:#eef2f7}}
code{{background:#f0f2f5;padding:1px 4px;border-radius:3px;font-size:12px}}
.small{{font-size:12px;color:#556070}}
.badge{{display:inline-block;font-size:11px;background:#e8eef7;color:#243b5a;border-radius:999px;padding:1px 7px;margin:1px 3px 1px 0}}
.badge-key{{background:#fff1c2;color:#7a5200}} .badge-amb{{background:#ffe0d6;color:#8a2c0d}} .badge-cls{{background:#e3f4e8;color:#155c2e}}
.card{{border:1px solid #d5dbe4;border-radius:8px;margin:12px 0;padding:10px 12px;background:#fff}}
.card-head{{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}}
.panel{{display:block;width:100%;height:auto;margin:8px 0;border:1px solid #ccd3dd;border-radius:4px;background:#111}}
.cols{{display:grid;grid-template-columns:minmax(280px,1fr) minmax(380px,1.15fr);gap:14px}}
.metrics th{{width:40%}} .metrics td,.metrics th{{padding:3px 5px;font-size:12px}}
.controls{{position:sticky;top:0;z-index:5;background:#fff;border:1px solid #dce1e8;border-radius:8px;padding:10px 12px;margin:10px 0;display:flex;gap:10px;flex-wrap:wrap;align-items:center}}
.controls select,.controls input{{padding:4px 6px;font-size:13px}}
.kv{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:8px}}
.kv div{{background:#f2f5f9;border-radius:6px;padding:8px 10px;font-size:13px}}
.warn{{background:#fff8e6;border-left:4px solid #d99a00;padding:10px 12px;border-radius:4px}}
.ok{{background:#edf8f1;border-left:4px solid #23924d;padding:10px 12px;border-radius:4px}}
a{{color:#1d4ed8}}
@media(max-width:1000px){{.cols{{grid-template-columns:1fr}}}}
</style></head><body>
<header>
  <h1>§14.183 MLLM 区域坐标 XY/YX 顺序理解偏差 — 离线审核</h1>
  <p>数据：A2 完整 60 图（§14.181/§14.182 已有结果）；仅离线分析，不修改运行时、不重跑模型/专家、不以GT选择正式坐标。</p>
  <p>入口：coordinate_review_14183.html ｜ 配套 PIM 分析页：<a href="pim_review_23.html">pim_review_23.html</a> ｜ 报告：<a href="../REPORT_14183.md">../REPORT_14183.md</a> ｜ 数据：../analysis/coordinate_pim_14183/</p>
</header>
<div class="wrap">
<section>
  <h2>结论速览</h2>
  <div class="kv">
    <div><b>协议链路</b><br>message_builder/parser/controller/TruFor/PIM/区域统计/GT评估/可视化全部统一按 YX [ymin,xmin,ymax,xmax]；未发现重复交换或宽高混用。</div>
    <div><b>模型是否存在XY倾向</b><br>存在明确局部XY倾向（尤其在视觉自行定位的首轮框）：19个自行生成框里7个文字/画面偏XY、1个偏YX（横向字母带）、7个不可区分/无方向、4个全图框。</div>
    <div><b>9个非歧义自行框</b><br>GT仅2例(均为编辑样本)全部强烈偏交换XY（mask IoU .678 vs .005）；候选IoU交换胜6/9；TruFor区域mean .242 vs .041、高响应占比 .232 vs .021（交换框高），可靠性仍高(.920 vs .962)。</div>
    <div><b>引用专家候选≠自行定位</b><br>24次PIM调用仅4次带bbox，且4/4逐位复制TruFor c1；17个最终suspicious_regions 17/17逐位复制专家候选。引用坐标按YX协议自洽，不显示XY错位；20/24 PIM请求为空框/整图。</div>
  </div>
  <p class="warn"><b>诊断声明：</b>双坐标解释仅用于离线归因；未依据GT为任何一图改写正式坐标/结论。全图框、空框、近似对称与无法区分案例单独列出，不纳入倾向统计。</p>
</section>

<section>
  <h2>一、数量与口径</h2>
  <table>
    <tr><th>项目</th><th>数量/说明</th></tr>
    <tr><td>60图MLLM填写的具体bbox唯一条目</td><td>{len(rows)} 条（19自行生成 + 4 PIM候选引用 + 17 最终候选引用；后者与前两者不重叠）</td></tr>
    <tr><td>MLLM自行生成具体bbox</td><td><b>{ss['n_unique_bboxes']}</b> = 首轮planning具体局部框 {ss['n_planning_specific_nonfull']} + 首轮全图框 {ss['n_full_frame']} + 跨轮自行TruFor重测框 1 (9e37 [300,100,700,500])</td></tr>
    <tr><td>近似对称/全图歧义（自行框）</td><td>{ss['n_ambiguous_total']}（全图 {ss['n_full_frame']}，近似对称非全图 {ss['n_near_symmetric_nonfull']}）</td></tr>
    <tr><td>非歧义自行框</td><td><b>{ss['n_disambiguating']}</b>（用于倾向汇总）</td></tr>
    <tr><td>PIM请求bbox</td><td>总PIM调用 {empty_stats['pim_requests_total']}，带bbox {empty_stats['pim_requests_with_bbox']}，空框/整图请求 {empty_stats['pim_requests_no_bbox']}；4个带bbox请求全部为TruFor c1逐位复制</td></tr>
    <tr><td>TruFor请求bbox</td><td>总请求 {empty_stats['trufor_requests_total']}，带bbox {empty_stats['trufor_requests_with_bbox']}，无bbox {empty_stats['trufor_requests_total']-empty_stats['trufor_requests_with_bbox']}</td></tr>
    <tr><td>首轮planning区域</td><td>none {empty_stats['planning_region_none']}；具体bbox {ss['n_planning_specific_nonfull']}；全图bbox 4</td></tr>
    <tr><td>最终suspicious_regions</td><td>空 {empty_stats['final_suspicious_empty']}；非空bbox总数 {empty_stats['final_suspicious_total_bboxes']}；全部为专家候选引用 {empty_stats['final_expert_reference']}；自行新增 {empty_stats['final_self_generated']}（均IoU=1.0）</td></tr>
    <tr><td>地图缓存匹配</td><td>TruFor完整响应图匹配 60/60（按trace raw_metric分数）；PIM响应图仅对A2已调用PIM的24图有token且24/24匹配；未调用PIM的36图标注为无PIM测量，不臆造。</td></tr>
  </table>
</section>

<section>
  <h2>二、坐标传递链路核对（代码只读）</h2>
  <table>
    <tr><th>环节</th><th>文件/位置</th><th>当前协议与行为</th></tr>
    <tr><td>提示词协议</td><td>mllm/message_builder.py (PROMPT_MID / DEEP_STRUCTURE_A_BLOCK)</td><td>明确要求整数[0,1000]、格式[ymin,xmin,ymax,xmax]；call标签 &lt;call_EXPERT&gt;[ymin,xmin,ymax,xmax]&lt;/call_EXPERT&gt;；§14.181新模板字段顺序变化但坐标声明未变。</td></tr>
    <tr><td>解析器</td><td>utils/parser.py (parse_planning_fields / call提取)</td><td>按字段名提取Suspected Region；call括号四整数原样进入calls，无交换/归一化。</td></tr>
    <tr><td>转换器</td><td>utils/coordinate_transformer.py</td><td>注释写“Qwen2.5-VL convention [ymin,xmin,ymax,xmax]”；relative_to_absolute按height缩放第1/3项、width缩放第2/4项；clip_bbox保持min size；无XY分支。</td></tr>
    <tr><td>控制器与专家调用</td><td>state_machine/controller.py</td><td>rel_bbox→CoordinateTransformer.transform→abs_bbox；patch=ImageUtils.crop_bbox(img,abs_bbox)仅用于诊断保存；expert.analyze整图，不裁剪；EvidenceTokenizer使用global测量+region_normalized_1000；PIM aligned board/render按requested_pixels。</td></tr>
    <tr><td>图像裁剪</td><td>utils/image_utils.py</td><td>crop_bbox按img[ymin:ymax,xmin:xmax] (YX/OpenCV)。</td></tr>
    <tr><td>TruFor/PIM区域统计与渲染</td><td>experts/trufor.py (region_summary/render_region_artifacts), experts/pim.py (region_summary/render_aligned_evidence)</td><td>统一map_array[ymin:ymax,xmin:xmax]；归一化回写[ymin/h*1000,xmin/w*1000,...]；PIM高响应bbox_1000/high_response_bbox_xyxy实为[y0,x0,y1,x1]，与消息/parser一致。</td></tr>
    <tr><td>候选/证据token</td><td>evidence_chain / candidate_regions</td><td>bbox_normalized_1000均为YX；模型引用的PIM请求/最终suspicious_regions均直接来自这些候选，无二次变换。</td></tr>
    <tr><td>离线IoU与可视化</td><td>scripts/eval200_14142_common.py (regions_iou/mask_data), 现有渲染脚本</td><td>GT mask外接框由(ys.min,xs.min,ys.max+1,xs.max+1)得YX；regions_iou按y0/1000*h,x0/1000*w转像素后算bbox/mask IoU；可视化/标注沿用YX。</td></tr>
  </table>
  <p class="ok"><b>链路口径结论：</b>系统内部协议完全一致（YX），无重复交换、无宽高错配；如果模型按上游常见的XY习惯填写，系统会把整条链路解释为旋转/镜像错位的区域，且这种错位不会在后续环节被纠正。</p>
</section>

<section>
  <h2>三、本地 Qwen3-VL-8B-Instruct 资料核对</h2>
  <table>
    <tr><th>本地文件</th><th>检出内容</th></tr>
    <tr><td>README.md</td><td>只宣传“Advanced Spatial Perception…2D grounding/3D grounding”，无bbox坐标顺序/归一化示例。</td></tr>
    <tr><td>chat_template.json / tokenizer_config.json</td><td>仅含特殊token定义（如 &lt;|box_start|&gt;151648、&lt;|box_end|&gt;151649、&lt;|object_ref_start|&gt;...），无坐标格式说明。</td></tr>
    <tr><td>preprocessor_config.json</td><td>Qwen3VLProcessor / Qwen2VLImageProcessorFast，patch16 merge2；无坐标顺序字段。</td></tr>
    <tr><td>config.json / generation_config.json / video_preprocessor_config.json / tokenizer.json</td><td>未检出bbox/coordinate/xmin/ymin等坐标格式说明。</td></tr>
    <tr><td>本地示例/微调数据</td><td>模型snapshot中无本地示例；本地运行历史提示词由本项目PROMPT_MID指定YX。上游Qwen-VL公开文档/示例通常使用[ x1,y1,x2,y2 ]归一化0-1000（外部参考，非本地文件证据，需联网核对）。</td></tr>
  </table>
  <p class="small">因此本地材料不能证明该checkpoint的训练默认顺序；模型实际倾向必须由本次60图产物离线统计判断。结果显示自行框存在XY倾向，而复制专家候选的框按YX协议自洽。</p>
</section>

<section>
  <h2>四、非歧义自行框统计（9框）</h2>
  <h3>4.1 GT掩码/外接框（仅编辑样本有GT mask）</h3>
  <p>非歧义自行框中仅2框所在样本有GT mask（duck、sub19）：交换XY后 mask IoU 从 {_fmt(gt_dis.get('mean_iou_mask_yx'))} 升至 {_fmt(gt_dis.get('mean_iou_mask_xy'))}；bbox IoU 从 {_fmt(gt_dis.get('mean_iou_bbox_yx'))} 升至 {_fmt(gt_dis.get('mean_iou_bbox_xy'))}；mask胜出：XY {gt_dis.get('mask_wins_xy',0)} / YX {gt_dis.get('mask_wins_yx',0)} / 平 {gt_dis.get('mask_ties',0)}；hit：YX {gt_dis.get('hit_yx',0)} / XY {gt_dis.get('hit_xy',0)}。</p>
  <h3>4.2 与专家候选bbox比较（9框）</h3>
  <table><tr><th>方向</th><th>平均最大候选IoU</th><th>胜出框数</th><th>最大</th></tr>
    <tr><td>Current YX</td><td>{_fmt(cand_dis.get('mean_max_iou_yx'))}</td><td>{cand_dis.get('wins_yx')}</td><td>{_fmt(cand_dis.get('max_yx'))}</td></tr>
    <tr><td>Swapped XY→YX</td><td>{_fmt(cand_dis.get('mean_max_iou_xy'))}</td><td>{cand_dis.get('wins_xy')}</td><td>{_fmt(cand_dis.get('max_xy'))}</td></tr>
    <tr><td>平局</td><td>{cand_dis.get('ties')}</td><td colspan="2">含0=0无候选重叠案例</td></tr>
  </table>
  <h3>4.3 TruFor区域响应图变化（仅已有完整缓存map；未重跑专家）</h3>
  <table><tr><th>指标</th><th>当前YX均值</th><th>交换XY均值</th><th>YX更高框数</th><th>XY更高框数</th></tr>{resp_table}</table>
  <p class="small">TruFor可靠性在交换框仍高（mean {_fmt(rdis.get('confidence_mean',{}).get('mean_xy'))}）；低可靠占比略升（{_fmt(rdis.get('low_confidence_fraction',{}).get('mean_yx'))} → {_fmt(rdis.get('low_confidence_fraction',{}).get('mean_xy'))}），但异常响应显著上升，不是以噪声/低可靠换来的。PIM响应图仅2个自行框样本(A2调用过PIM)可算，列于卡片/JSON，不参与全9框均值。</p>
  <h3>4.4 文字描述一致性（人工核对）</h3>
  <p>19个自行框中：{_html.escape(str(ss['manual_text_consistency_counts_all']))}；9个非歧义框：{_html.escape(str(ss['manual_text_consistency_counts_disambiguating']))}。方向明确案例中7个偏XY（含duck/sub19/sub13/51724authentic/SD15/026original/9e37retest），1个偏YX（eb016original横向字母带），其余为无方向/近似对称/全图框。</p>
  <h3>4.5 全部自行框GT对照（含歧义）</h3>
  <table><tr><th>sample</th><th>raw bbox</th><th>GT bbox IoU YX→XY</th><th>GT mask IoU YX→XY</th><th>是否歧义</th></tr>{gt_all_rows}</table>
</section>

<section>
  <h2>五、PIM请求引用候选 &amp; 最终suspicious_regions引用候选</h2>
  <p><b>PIM请求带bbox的4/24调用：</b>全部与调用前已返回的TruFor c1逐位相同(IoU 1.0)；按YX解释对候选IoU均值 {_fmt(pim_ref_stats['candidate'].get('mean_max_iou_yx'))}，交换XY降到 {_fmt(pim_ref_stats['candidate'].get('mean_max_iou_xy'))}；2个有GT mask的样本YX IoU {_fmt(pim_ref_gt.get('mean_iou_mask_yx'))}（交换后 {_fmt(pim_ref_gt.get('mean_iou_mask_xy'))}）。</p>
  <table><tr><th>sample</th><th>PIM请求bbox</th><th>匹配已有TruFor候选</th><th>候选IoU YX/XY</th><th>GT mask IoU YX/XY</th></tr>
    {''.join(f"<tr><td>{_html.escape(r['sample_id'])}</td><td><code>{_html.escape(str(r['raw_bbox']))}</code></td><td>{_html.escape(str(r['prior_trufor_candidate_match']))}</td><td>{_fmt(r.get('cand_max_iou_yx'))} / {_fmt(r.get('cand_max_iou_xy'))}</td><td>{_fmt(r.get('gt_iou_mask_yx'))} / {_fmt(r.get('gt_iou_mask_xy'))}</td></tr>" for r in pim_refs)}
  </table>
  <h3 style="margin-top:16px">最终suspicious_regions（17条非空bbox）</h3>
  <p>全部17条与专家候选bbox逐位一致（最小IoU {_fmt(final_stats.get('min_iou_to_candidate'))}；all_exact={final_stats.get('all_match_expert_candidate_exactly')}）。它们输出自模型verdict JSON，但坐标来自专家候选引用，因此不存在自行XY错位；交换XY会破坏与候选/GT的对齐。</p>
  <table><tr><th>sample</th><th>final bbox</th><th>匹配候选</th><th>候选IoU</th><th>GT bbox/mask IoU YX</th><th>GT bbox/mask IoU XY(诊断)</th></tr>{fr_table}</table>
  <p class="small">注意：17个最终候选引用中有部分样本GT IoU低（定位偏差/选错候选），这是候选选择/证据采纳问题，不是坐标顺序问题。</p>
</section>

<section id="ambig">
  <h2>六、全图框/近似对称/无法区分案例（单列，不用于顺序倾向）</h2>
  <table><tr><th>sample</th><th>raw bbox</th><th>类型</th><th>YX/交换IoU</th><th>人工判断</th><th>GT mask IoU YX→XY</th><th>说明</th></tr>{amb_table}</table>
  <p class="small">空框/无bbox计数：planning none {empty_stats['planning_region_none']}；首轮call无bbox {empty_stats['first_turn_no_bbox']}；首局部调用无bbox {empty_stats['first_local_no_bbox']}；PIM无bbox请求 {empty_stats['pim_requests_no_bbox']}/{empty_stats['pim_requests_total']}；TruFor无bbox请求 {empty_stats['trufor_requests_total']-empty_stats['trufor_requests_with_bbox']}/{empty_stats['trufor_requests_total']}；最终suspicious空 {empty_stats['final_suspicious_empty']}。</p>
</section>

<section>
  <h2>七、逐框对照卡片（可筛选）</h2>
  <div class="controls">
    <label>类别 <select id="fKind"><option value="">全部</option><option value="self">自行生成(19)</option><option value="pim_req_ref">PIM请求引用候选(4)</option></select></label>
    <label>人工一致性 <select id="fCls"><option value="">全部</option><option value="favors_XY">favors_XY</option><option value="favors_YX">favors_YX</option><option value="order_indistinguishable">order_indistinguishable</option><option value="inconclusive">inconclusive</option><option value="candidate_copy_YX_consistent">candidate_copy_YX_consistent</option><option value="full_frame">full_frame</option></select></label>
    <label>框类型 <select id="fAmb"><option value="">全部</option><option value="no">非歧义</option><option value="yes">歧义单列</option></select></label>
    <label>重点 <select id="fKey"><option value="">全部</option><option value="yes">仅重点</option></select></label>
    <label>搜索 <input id="fText" placeholder="sample_id / bbox / 备注"></label>
    <span id="count" class="small"></span>
  </div>
  <div id="cards">{cards}</div>
</section>

<section>
  <h2>八、建议（离线结论，不改运行时）</h2>
  <ol>
    <li><b>优先统一坐标协议：</b>建议在接口层统一为上游惯例XY，或继续YX但把提示词改为“xmin,ymin,xmax,ymax”并同步parser/chat模板/示例与单元测试；更稳的是加入输入侧自动顺序校验/可配置转置（adapter层一次转换，避免各专家分别改）。保留当前YX链路时需警惕：自行框会继续系统性错位，而复制候选的框不会（两者需区分诊断）。</li>
    <li><b>不要按GT选坐标：</b>正式修改前先用固定协议+测试集验证；本轮仅离线诊断，未改任何运行时代码/提示词/阈值/模型配置。</li>
    <li><b>将“自行定位框”与“专家候选引用框”在trace/审计中显式打标：</b>便于后续区分模型空间理解问题与候选采纳问题。</li>
    <li><b>兼容§14.181动态状态/深观察优先模板：</b>保留其字段顺序与状态提示；如果改XY，需同步更新模板中坐标说明与示例，避免新旧模板混用。</li>
  </ol>
</section>
</div>
<script>
const cards=[...document.querySelectorAll('.card')];
const els={{kind:document.getElementById('fKind'),cls:document.getElementById('fCls'),amb:document.getElementById('fAmb'),key:document.getElementById('fKey'),text:document.getElementById('fText'),count:document.getElementById('count')}};
function apply(){{
  const k=els.kind.value,c=els.cls.value,a=els.amb.value,ky=els.key.value,t=(els.text.value||'').toLowerCase();
  let n=0;
  for(const el of cards){{
    const okK=!k||el.dataset.kind===k;
    const okC=!c||el.dataset.cls===c;
    const okA=!a||el.dataset.ambig===a;
    const okY=!ky||el.dataset.key===ky;
    const okT=!t||el.textContent.toLowerCase().includes(t);
    const show=okK&&okC&&okA&&okY&&okT;
    el.style.display=show?'':'none'; if(show)n++;
  }}
  els.count.textContent='显示 '+n+' / '+cards.length+' 个卡片';
}}
for(const id of ['fKind','fCls','fAmb','fKey']){{document.getElementById(id).addEventListener('change',apply);}}
els.text.addEventListener('input',apply); apply();
</script>
</body></html>"""
    path = HTML_DIR / "coordinate_review_14183.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html_doc, encoding="utf-8")
    return path


def main():
    ensure_dirs()
    samples, records, per, idx, occurrences, empty_stats, per_sample_meta = extract_all_a2()
    rows = build_rows(samples, records, per, idx, occurrences, empty_stats, per_sample_meta)
    stats = compute_stats(rows, empty_stats)
    write_json(OUT / "coordinate_audit_14183.json", {
        "schema": "coordinate_order_audit_14183/1",
        "generated_for": "§14.183 offline analysis; A2 60 images; no runtime changes",
        "empty_stats": empty_stats,
        "stats": stats,
        "rows": rows,
    })
    write_json(OUT / "coordinate_stats_14183.json", stats)
    write_csv(rows, OUT / "coordinate_audit_14183.csv")
    card_rows = render_coordinate_assets(rows, samples, records, per)
    html_path = render_coordinate_html(rows, stats, card_rows, empty_stats, per, records)
    # keep updated rows with panel paths in the main JSON too
    write_json(OUT / "coordinate_audit_14183.json", {
        "schema": "coordinate_order_audit_14183/1",
        "generated_for": "§14.183 offline analysis; A2 60 images; no runtime changes",
        "empty_stats": empty_stats,
        "stats": stats,
        "rows": rows,
    })
    print("self rows", sum(r["is_mllm_self_generated"] for r in rows),
          "pim refs", sum(r["pim_request_candidate_ref"] for r in rows),
          "final refs", sum("final_suspicious_expert_reference" in r["roles"] for r in rows))
    print("stats summary:", json.dumps({k: stats["self_generated"][k] for k in
          ["n_unique_bboxes", "n_full_frame", "n_near_symmetric_nonfull", "n_disambiguating",
           "manual_text_consistency_counts_all", "manual_text_consistency_counts_disambiguating"]},
          ensure_ascii=False))
    print("html", html_path, "assets", len(card_rows))
    print("map misses", idx._match_log[:5])


if __name__ == "__main__":
    main()
