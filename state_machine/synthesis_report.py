"""Independent post-verdict synthesis input builder for deep review.

The investigation stage ends when the final verdict has passed its checks and
is frozen.  This module builds the sparse, final-effective context used by the
separate multimodal synthesis call: the final judgment, investigation
reasoning/report, regional ownership, real expert measurements/visuals and
recorded limitations.  It never reads ground truth or sample/file names into
model-facing text and never replays the historical conversation, old verdicts
or controller corrections.

Model-facing prose is normalized into natural Chinese: internal candidate IDs,
coordinate lists, controller field names and protocol jargon stay only in the
audit mapping / frozen raw fields, not in the prompt text.
"""

from __future__ import annotations

import copy
import json
import re
from collections import OrderedDict
from typing import Dict, List, Optional

from state_machine.candidate_policy import candidate_strength_assessment
from state_machine.evidence_tokenizer import (
    EvidenceTokenizer,
    local_response_band,
    reliability_band,
    trufor_score_band,
)
from utils.parser import Parser

SYNTHESIS_SCHEMA = "independent_synthesis/1"
SYNTHESIS_CONTEXT_VERSION = "natural_report_v2"
SYNTHESIS_MAX_NEW_TOKENS = 1024

_TOOL_LABELS = {"probe": "PROBE", "trufor": "TruFor", "pim": "PIM"}
_SOURCE_LABELS = {
    "probe_dino_expert": "PROBE",
    "trufor_expert": "TruFor",
    "pim_expert": "PIM",
}
_CAPABILITY_LABELS = {
    "whole_image_origin": "整图 AI 生成倾向",
    "local_manipulation": "局部编辑检测",
}
_UNUSED_CUES = (
    "未调用", "未被调用", "没有调用", "没有被调用", "未测", "没有测量",
    "跳过", "无需", "不需要", "不必", "省略", "足以", "足够", "不调用",
    "未使用", "not called", "did not call", "skipped", "unused",
    "without", "unnecessary",
)
_BBOX_RE = re.compile(
    r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*\]")
_RANGE_RE = re.compile(
    r"\[\s*\d+(?:\.\d+)?\s*,\s*\d+(?:\.\d+)?\s*[\]\)]")
_CID_RE = re.compile(r"(?<![A-Za-z0-9])(c\d+)(?![A-Za-z0-9])", re.I)
_EID_RE = re.compile(r"E-[0-9a-fA-F]{6,}")
_NATURAL_TERMS = (
    ("local_manipulation", "局部判断"),
    ("局部_manipulation", "局部判断"),
    ("whole_image_generation", "整图判断"),
    ("verdict_status", "结论状态"),
    ("verdict_schema", "结论格式"),
    ("candidate_adoption_audit", "候选复核"),
    ("review_action_permission_audit", "复核记录"),
    ("suspicious_regions", "疑点区域"),
    ("strength_basis", "强度依据"),
    ("strong_candidate", "证据强度"),
    ("candidate_id", "候选标识"),
    ("evidence_id", "证据标识"),
    ("same_region_support", "同区支持"),
    ("high_response_fraction", "高响应占比"),
    ("high_response_pixels", "高响应像素"),
    ("confidence_mean", "平均可靠性"),
    ("low_confidence_fraction", "低可靠性占比"),
    ("anomaly_peak", "异常峰值"),
    ("per_source", "分专家结果"),
    ("score_available", "分数可用性"),
    ("mask_iou", "重叠程度"),
    ("overlap", "重叠"),
    ("local_capability", "局部检测"),
    ("whole_image_origin", "整图检测"),
    ("mask IoU", "重叠程度"),
    ("bbox", ""),
    ("verdict", "总体判断"),
    ("certainty", "把握程度"),
)
_PROBE_BAND_TEXT = {
    "low": "处于低档，明显减弱整图 AI 生成嫌疑",
    "lower": "处于较低档，减弱整图 AI 生成嫌疑",
    "middle": "接近中间水平，只提供较弱方向信号",
    "higher": "处于较高档，增强整图 AI 生成嫌疑",
    "high": "处于高档，明显增强整图 AI 生成嫌疑",
}
_PROBE_BAND_CN = {
    "低": "low", "较低": "lower", "中间区间": "middle",
    "较高": "higher", "高": "high",
}


def _label(tool_id: Optional[str], source: Optional[str] = None) -> str:
    if source in _SOURCE_LABELS:
        return _SOURCE_LABELS[source]
    if tool_id in _TOOL_LABELS:
        return _TOOL_LABELS[tool_id]
    if source:
        return str(source)
    return str(tool_id or "未知工具").upper()


def _source_label(source: Optional[str], tool_id: Optional[str] = None) -> str:
    return _label(tool_id, source)


def _natural_band(band: Optional[str]) -> str:
    mapping = {
        "低于候选提取阈值": "低于明显异常水平",
        "接近候选提取阈值": "偏弱",
        "区域响应中等": "中等",
        "区域响应明显": "明显",
        "区域响应很强": "很强",
    }
    text = band or "不可用"
    return mapping.get(text, text.replace("区域响应", "响应"))


def _fmt(value, digits: int = 4) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (int, float)):
        return f"{float(value):.{digits}f}"
    return "不可用" if value is None else str(value)


def _fmt_bool(value) -> str:
    return "是" if bool(value) else "否"


def _bbox_tuple(bbox) -> Optional[tuple]:
    if not (isinstance(bbox, (list, tuple)) and len(bbox) == 4):
        return None
    try:
        return tuple(int(round(float(v))) for v in bbox)
    except (TypeError, ValueError):
        return None


def _bbox_iou(left, right) -> float:
    if not (isinstance(left, (list, tuple)) and isinstance(right, (list, tuple))
            and len(left) == 4 and len(right) == 4):
        return 0.0
    try:
        ay0, ax0, ay1, ax1 = [float(v) for v in left]
        by0, bx0, by1, bx1 = [float(v) for v in right]
    except (TypeError, ValueError):
        return 0.0
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _natural_location(bbox) -> str:
    """Natural-language location description without normalized coordinates."""
    values = _bbox_tuple(bbox)
    if values is None:
        return "画面中的局部区域"
    y0, x0, y1, x1 = values
    cy = (y0 + y1) / 2.0
    cx = (x0 + x1) / 2.0
    if y0 >= 680 and x0 >= 680:
        base = "画面右下角"
    elif y0 >= 680 and x1 <= 320:
        base = "画面左下角"
    elif y1 <= 320 and x0 >= 680:
        base = "画面右上角"
    elif y1 <= 320 and x1 <= 320:
        base = "画面左上角"
    else:
        vertical = "上部" if cy < 340 else "下部" if cy > 660 else "中部"
        horizontal = "左侧" if cx < 340 else "右侧" if cx > 660 else "中央"
        if vertical == "中部" and horizontal == "中央":
            base = "画面中央"
        elif vertical == "中部":
            base = f"画面中部偏{'左' if horizontal == '左侧' else '右'}"
        elif horizontal == "中央":
            base = f"画面{vertical}中央"
        else:
            base = f"画面{vertical}偏{'左' if horizontal == '左侧' else '右'}"
    area = max(0.0, (y1 - y0) * (x1 - x0)) / 1_000_000.0
    if area and area < 0.003:
        return f"{base}的一小块区域"
    if area and area < 0.03:
        return f"{base}的小区域"
    if area and area > 0.25:
        return f"{base}的较大区域"
    return f"{base}区域"


def _location_area(bbox, area_fraction=None) -> str:
    loc = _natural_location(bbox)
    pct = None
    if isinstance(area_fraction, (int, float)):
        pct = float(area_fraction) * 100.0
    elif _bbox_tuple(bbox) is not None:
        values = _bbox_tuple(bbox)
        pct = max(0.0, (values[2] - values[0]) * (values[3] - values[1])) / 1_000_000.0 * 100.0
    if pct is None:
        return loc
    if pct < 0.1:
        return f"{loc}（面积不足画面的 0.1%）"
    return f"{loc}（约占画面 {pct:.1f}%）"


def _sentences(text: str) -> List[str]:
    parts = []
    for line in (text or "").splitlines():
        buf = ""
        for ch in line:
            buf += ch
            if ch in "。！？!?；;":
                if buf.strip():
                    parts.append(buf.strip())
                buf = ""
        if buf.strip():
            parts.append(buf.strip())
    return parts


def _unused_reason(label: str, tool_id: str, source: str,
                   reasoning: str, report: str) -> str:
    aliases = {label.lower(), str(tool_id).lower(), str(source).lower()}
    text = "\n".join([reasoning or "", report or ""])
    matched = []
    for sentence in _sentences(text):
        low = sentence.lower()
        if any(alias in low for alias in aliases) and any(
                cue in low for cue in _UNUSED_CUES):
            matched.append(sentence.strip())
    return "；".join(matched[:2])


def _naturalize_text(text: str, bbox_locations: Dict[tuple, str],
                     candidate_locations: Dict[str, str]) -> str:
    """Rewrite internal tokens in investigation prose into natural Chinese."""
    value = str(text or "")
    if not value.strip():
        return ""
    # Strip the controller tool-status prefix from model-facing report/reasoning.
    value = re.sub(r"^\s*工具状态：.*?(?:。|$)\s*", "", value,
                   count=1, flags=re.S)
    if value.startswith("工具状态："):
        value = re.sub(r"^\s*工具状态：.*?(?:。|$)\s*", "", value,
                       count=1, flags=re.S)

    def _replace_bbox(match):
        vals = tuple(int(v) for v in match.groups())
        return bbox_locations.get(vals) or _natural_location(vals)

    value = re.sub(
        r"(?:位于|处在)\s*\[\s*\d+(?:\.\d+)?\s*,\s*\d+(?:\.\d+)?\s*[\]\)]"
        r"\s*(?:区间|高档|较高档|低档|较低档|中间区间|档)?",
        "处于相应档位", value)
    value = _BBOX_RE.sub(_replace_bbox, value)
    value = _RANGE_RE.sub("相应档位区间", value)
    value = _EID_RE.sub("相关证据", value)

    def _replace_cid(match):
        cid = match.group(1).lower()
        return candidate_locations.get(cid, "该局部区域")

    value = _CID_RE.sub(_replace_cid, value)
    # Remove parenthetical duplicates left by cN（bbox [...]） normalization.
    value = value.replace("AI 生成类预测概率", "AI 生成倾向的原始分数")
    value = value.replace("预测概率", "原始分数")

    for term, replacement in _NATURAL_TERMS:
        value = re.sub(re.escape(term), replacement, value, flags=re.I)
    value = re.sub(r"[（(][^（）()]*(?:≥|>=)[^（）()]*[）)]", "", value)
    value = value.replace("未达到强支持区间", "不足以单独确定")
    value = value.replace("未达强支持区间", "不足以单独确定")
    value = value.replace("强支持区间", "足够支持的范围")
    value = value.replace("未达到强档", "未达到较高水平")
    value = value.replace("未达强档", "未达到较高水平")
    value = value.replace("强档", "较高水平")
    value = value.replace("满足 TruFor 强候选标准", "该处响应与可靠性均较高")
    value = value.replace("未达到强候选标准", "证据有限")
    value = value.replace("不构成“强候选”", "证据不足")
    value = value.replace("强候选标准", "证据要求")
    value = value.replace("强候选", "高响应异常")
    value = re.sub(r"高响应异常需响应[^。；，]*可靠性≥0\.60",
                   "证据是否充分需结合响应和同区可靠性", value)
    value = value.replace("强编辑信号", "明显的编辑信号")
    value = value.replace("强证据", "明显证据")
    value = value.replace("非内容编辑", "非内容结构")
    value = value.replace("水印为原图内容，非后期添加", "水印属于原图自带内容")
    value = value.replace("非后期添加", "原图自带")
    value = value.replace("非后期拼接", "原图自带")
    value = value.replace("非后期合成", "原图自带")
    value = re.sub(r"(?<!非)后期添加", "局部异常", value)
    value = value.replace("疑似后期拼接或合成", "与原图局部内容不一致")
    value = value.replace("后期拼接或合成", "局部异常")
    value = value.replace("后期合成", "局部异常")
    value = re.sub(r"(?<!无)(?<!未见)(?<!没有)(?<!非)拼接", "局部异常", value)
    value = re.sub(r"根据(?:项目)?规则[，,]?", "", value)
    value = value.replace("规则要求", "综合来看")
    value = value.replace("规则", "现有依据")
    value = (value.replace("主要候选", "主要响应区域")
             .replace("独立候选", "独立响应区域")
             .replace("候选区域", "局部区域")
             .replace("候选", "局部区域"))
    value = value.replace("未达到证据强度要求", "证据强度有限")
    value = value.replace("证据强度要求", "证据是否充分")
    value = value.replace("接近候选提取阈值", "偏弱")
    value = value.replace("低于候选提取阈值", "低于明显异常水平")
    value = value.replace("候选提取阈值", "明显异常水平")
    value = value.replace("诊断阈值", "判断参考值")
    value = value.replace("判别阈值", "中间参考值")
    value = value.replace("阈值", "参考值")
    value = re.sub(
        r"低于其?判断参考值\s*0?\.\d+", "处于较低水平", value)
    value = value.replace("裁决冻结", "最终判断已经确定")
    value = value.replace("冻结", "已确定")
    value = re.sub(r"(?<![A-Za-z0-9])null(?![A-Za-z0-9])", "未确定",
                   value, flags=re.I)
    value = value.replace("`", "")
    # Naturalize enum-like labels if the investigation prose quoted them.
    for old, new in (
            ("Not tampered", "未发现足以支持局部编辑的证据"),
            ("Tampered", "存在局部编辑"),
            ("Uncertain", "尚不确定"),
            ("Real", "真实拍摄"),
            ("Fake", "非真实拍摄")):
        value = re.sub(r"(?<![A-Za-z0-9])" + re.escape(old)
                       + r"(?![A-Za-z0-9])", new, value, flags=re.I)
    for old, new in (("trufor", "TruFor"), ("pim", "PIM"), ("probe", "PROBE")):
        value = re.sub(r"(?<![A-Za-z0-9])" + old + r"(?![A-Za-z0-9])",
                       new, value, flags=re.I)
    value = re.sub(r"（\s*位置\s*", "（", value)
    value = re.sub(r"（\s+", "（", value)
    value = re.sub(r"\s+）", "）", value)
    value = re.sub(
        r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", value)
    value = value.replace("总体总体判断", "总体判断")
    value = re.sub(
        r"(?:把握程度|总体判断|局部判断)\s*(?:必须|应|需)\s*(?:标注为|为|是)?\s*"
        r"(未确定|非真实拍摄|真实拍摄|存在局部编辑|未发现足以支持局部编辑的证据)",
        r"\1", value)
    value = value.replace("可见依据", "可见事实")
    for _ in range(2):
        value = re.sub(
            r"([^，。；、（）()]{1,40}?)\s*（\s*\1\s*）", r"\1", value)
        value = re.sub(
            r"([^，。；、（）()]{1,40}?)\s*\(\s*\1\s*\)", r"\1", value)
    value = re.sub(r"（\s*）", "", value)
    value = re.sub(r"[ \t]+", " ", value).strip()
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n\s*\n+", "\n", value)
    return value.strip()


def _collect_candidates(evidence_chain: List[dict]) -> "OrderedDict[str, dict]":
    by_id: "OrderedDict[str, dict]" = OrderedDict()
    for token in evidence_chain or []:
        for cand in token.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            cid = cand.get("candidate_id")
            key = str(cid) if cid else json.dumps(
                cand.get("bbox_normalized_1000"), ensure_ascii=False)
            by_id[key] = cand
    return by_id


def _candidate_source_data(cand: dict, source_name: str) -> dict:
    per = cand.get("per_source")
    if isinstance(per, dict) and isinstance(per.get(source_name), dict):
        return per[source_name]
    sources = [str(x) for x in (cand.get("sources") or [])]
    if sources == [source_name]:
        return cand
    return {}


def _candidate_strength_phrase(source_name: str, data: dict,
                               assessment: dict) -> str:
    mean = data.get("mean_response")
    resp_band = local_response_band(mean)
    rel = data.get("reliability")
    rel_band = reliability_band(rel)
    strong = bool((assessment or {}).get("strong_candidate"))
    if source_name == "trufor":
        if strong:
            return "该处响应明显且同区可靠性较高，两者相互支持，构成有分量的局部异常证据"
        if resp_band in ("区域响应明显", "区域响应很强") and rel_band in (
                "中等", "偏低", "很低", None):
            return "该处响应较明显，但同区可靠性有限，单凭该处响应不足以确认局部编辑"
        if rel_band in ("较高", "高") and resp_band in (
                "接近候选提取阈值", "区域响应中等", "低于候选提取阈值", None):
            return "该处可靠性较高，但响应强度有限，不足以确认局部编辑"
        return "响应与可靠性都有限，局部编辑证据不足"
    # PIM has no reliability map.
    if strong:
        return "该处响应显著，是需要注意的局部异常线索（但高响应不等同于高可靠性）"
    if resp_band in ("区域响应明显", "区域响应很强"):
        return "该处响应明显，可作为局部异常线索（但高响应不等同于高可靠性）"
    return "该处响应中等或偏弱，局部异常证据有限"


def _format_candidate_natural(cand: dict, idx: int,
                              candidate_locations: Dict[str, str]) -> List[str]:
    sources = [str(item) for item in (cand.get("sources") or [])]
    bbox = cand.get("bbox_normalized_1000")
    loc = _location_area(bbox, cand.get("area_fraction"))
    label = "、".join(_source_label(s, s) for s in sources) or "未知专家"
    lines = [f"- {loc}（来源：{label}）"]
    assessment = candidate_strength_assessment(cand)
    per_assess = assessment.get("per_source") or {}
    for source_name in sources:
        expert = _source_label(source_name, source_name)
        data = _candidate_source_data(cand, source_name)
        mean = data.get("mean_response")
        band = _natural_band(local_response_band(mean))
        if source_name == "trufor":
            rel = data.get("reliability")
            rel_band = reliability_band(rel)
            phrase = _candidate_strength_phrase(
                source_name, data, per_assess.get(source_name) or {})
            lines.append(
                f"  - {expert} 在自有区域的测量：平均响应 {_fmt(mean, 3)}"
                f"（{band or '不可用'}），同区可靠性 {_fmt(rel, 3)}"
                f"（{rel_band or '不可用'}）；{phrase}。")
        elif source_name == "pim":
            phrase = _candidate_strength_phrase(
                source_name, data, per_assess.get(source_name) or {})
            lines.append(
                f"  - {expert} 在自有区域的响应：平均响应 {_fmt(mean, 3)}"
                f"（{band or '不可用'}），PIM 无独立可靠性图；{phrase}。")
        else:
            lines.append(
                f"  - {expert} 测量：平均响应 {_fmt(mean, 3)}"
                f"（{band or '不可用'}）。")
    overlap = cand.get("overlap")
    if isinstance(overlap, dict) and overlap:
        pixels = overlap.get("high_response_pixels")
        overlap_box = overlap.get("bbox_normalized_1000")
        ov_loc = _natural_location(overlap_box) if overlap_box else loc
        if isinstance(pixels, (int, float)) and pixels > 0:
            fraction = overlap.get("overlap_fraction_of_trufor")
            extra = (f"，重叠部分约相当于 TruFor 响应区域的 {float(fraction) * 100:.1f}%"
                     if isinstance(fraction, (int, float)) else "")
            iou = overlap.get("mask_iou")
            iou_txt = (f"，重叠程度约 {_fmt(iou, 3)}"
                       if isinstance(iou, (int, float)) else "")
            lines.append(
                f"  - 两专家热区在{ov_loc}实际重叠{extra}{iou_txt}，属于同区响应。")
    elif len(sources) > 1:
        lines.append("  - 该处两专家热区没有记录到实际重叠，不能写成同区相互支持。")
    return lines


def _format_pim_check_natural(check: dict,
                              candidate_locations: Dict[str, str],
                              bbox_locations: Dict[tuple, str]) -> List[str]:
    if not isinstance(check, dict) or not check:
        return []
    lines: List[str] = []

    def _loc_for(item: dict, key: str = "bbox") -> str:
        cid = item.get("candidate_id")
        if cid and str(cid) in candidate_locations:
            return candidate_locations[str(cid)]
        bbox = item.get(key) or item.get("bbox_normalized_1000")
        return _natural_location(bbox)

    req = check.get("requested_region")
    if isinstance(req, dict):
        loc = _loc_for(req)
        line = (
            f"- PIM 复核区域的响应统计（{loc}）：平均响应 "
            f"{_fmt(req.get('mean_response'), 3)}，峰值 {_fmt(req.get('peak_response'), 3)}，"
            f"高响应占比约 {float(req.get('high_response_fraction') or 0) * 100:.1f}%")
        if req.get("same_region_support"):
            line += "；该区域与 TruFor 的对应局部区域存在实际同区响应。"
        else:
            line += ("；该区域没有形成可确认的同区支持"
                     "（仅表示缺少第二位专家的同区响应，不直接否定 TruFor 的独立证据）。")
        lines.append(line)
    else:
        lines.append("- PIM 本次没有指定复核区域。")
    for prior in check.get("prior_candidate_regions") or []:
        if not isinstance(prior, dict):
            continue
        loc = _loc_for(prior)
        if prior.get("same_region_support"):
            support = "与已投递的 TruFor 局部区域存在同区响应"
        else:
            support = "没有形成可确认的同区响应"
        lines.append(
            f"- PIM 在先前 TruFor 局部区域（{loc}）的响应：平均响应 "
            f"{_fmt(prior.get('mean_response'), 3)}，峰值 "
            f"{_fmt(prior.get('peak_response'), 3)}，{support}。")
    indep = check.get("independent_candidate_details") or []
    if indep:
        for item in indep:
            if not isinstance(item, dict):
                continue
            loc = _loc_for(item)
            band = _natural_band(item.get("response_band") or local_response_band(
                item.get("mean_response")))
            lines.append(
                f"- PIM 在其他位置发现独立热点（{loc}）：平均响应 "
                f"{_fmt(item.get('mean_response'), 3)}（{band or '不可用'}）；"
                "它不在复核区域内，应作为另一处独立响应评价，不能当作同区相互支持。")
    elif check.get("independent_candidates") is not None:
        lines.append("- PIM 没有在其他位置发现独立热点。")
    actual = check.get("actual_high_response") or {}
    if isinstance(actual, dict) and actual.get("has_high_response"):
        bbox = actual.get("bbox_normalized_1000")
        loc = bbox_locations.get(_bbox_tuple(bbox),
                                 _natural_location(bbox))
        lines.append(
            f"- PIM 全图高响应主要分布在{loc}一带，峰值约 "
            f"{_fmt(actual.get('peak_response'), 3)}。")
    return lines


def _panel_role_and_caption(visible_path: Optional[str],
                            source: Optional[str],
                            location: str) -> tuple:
    name = str(visible_path or "").replace("\\", "/").rsplit("/", 1)[-1].lower()
    if "original_crop" in name:
        return ("original_crop",
                f"{'PIM' if source == 'pim_expert' else 'TruFor'} 局部原始画面（{location}）")
    if "anomaly_map" in name:
        if source == "pim_expert":
            return ("anomaly_map",
                    f"PIM 异常响应图（{location}；红色表示响应高，蓝色表示低）")
        return ("anomaly_map",
                f"TruFor 异常响应图（{location}；红色表示异常响应高，蓝色表示低）")
    if "reliability_map" in name or "confidence_map" in name:
        return ("reliability_map",
                f"TruFor 可靠性图（{location}；红色表示可靠性高，蓝色表示低）")
    if name.startswith("region") or "region." in name:
        return ("diagnostic_region", "PROBE 整图检测输入画面")
    return ("expert_artifact", f"{location} 的专家证据图")


def prepare_independent_synthesis(final_verdict: dict,
                                  final_output: str,
                                  evidence_chain: List[dict],
                                  image_path: str,
                                  served_tools: List[dict],
                                  measured_sources: Optional[Dict[str, str]] = None,
                                  failed_sources: Optional[set] = None,
                                  halting_reason: Optional[str] = None) -> dict:
    """Build final-effective context, multimodal messages and audit mappings."""
    final_verdict = final_verdict if isinstance(final_verdict, dict) else {}
    evidence_chain = list(evidence_chain or [])
    measured_sources = dict(measured_sources or {})
    failed_sources = set(failed_sources or set())

    reasoning_raw = Parser.parse_reasoning(final_output) or ""
    report_raw = str(final_verdict.get("report") or "")
    suspicious_raw = final_verdict.get("suspicious_regions")
    suspicious = copy.deepcopy(
        suspicious_raw if isinstance(suspicious_raw, list) else [])
    frozen_fields = {
        "verdict": final_verdict.get("verdict"),
        "local_manipulation": final_verdict.get("local_manipulation"),
        "certainty": final_verdict.get("certainty"),
        "report": report_raw,
        "reasoning": reasoning_raw,
        "suspicious_regions": suspicious,
        "verdict_status": final_verdict.get("verdict_status"),
        "whole_image_generation": final_verdict.get("whole_image_generation"),
    }

    served_by_source: Dict[str, dict] = {}
    for item in served_tools or []:
        if not isinstance(item, dict) or not item.get("source"):
            continue
        source = item["source"]
        served_by_source[source] = {
            "source": source,
            "tool": item.get("tool") or source,
            "capability": item.get("capability"),
            "label": _label(item.get("tool"), source),
        }

    measured_tokens = [
        token for token in evidence_chain
        if token.get("status", "measured") != "failed"]
    failed_tokens = [
        token for token in evidence_chain if token.get("status") == "failed"]

    # Audit evidence references (kept out of model-facing prose).
    ref_map: Dict[str, dict] = {}
    refs_in_order: List[dict] = []
    for token in measured_tokens:
        eid = token.get("evidence_id")
        if not eid or eid in ref_map:
            continue
        ref = f"证据{len(refs_in_order) + 1}"
        source = token.get("source")
        tool_id = (token.get("call_id")
                   or served_by_source.get(source, {}).get("tool") or source)
        label = _label(tool_id, source)
        entry = {
            "ref": ref,
            "evidence_id": eid,
            "source": source,
            "tool": tool_id,
            "label": label,
            "visible_paths": [],
        }
        for item in token.get("artifact_display_map") or []:
            if isinstance(item, dict) and item.get("visible"):
                entry["visible_paths"].append(item.get("visible"))
        ref_map[eid] = entry
        refs_in_order.append(entry)

    candidates = _collect_candidates(evidence_chain)
    bbox_locations: Dict[tuple, str] = {}
    candidate_locations: Dict[str, str] = {}
    for key, cand in candidates.items():
        cid = cand.get("candidate_id") or key
        bbox = cand.get("bbox_normalized_1000")
        loc = _natural_location(bbox)
        candidate_locations[str(cid).lower()] = loc
        if _bbox_tuple(bbox) is not None:
            bbox_locations[_bbox_tuple(bbox)] = loc
        for data in (cand.get("per_source") or {}).values():
            if isinstance(data, dict) and _bbox_tuple(
                    data.get("bbox_normalized_1000")) is not None:
                bbox_locations[_bbox_tuple(
                    data.get("bbox_normalized_1000"))] = loc
        overlap = cand.get("overlap") or {}
        if isinstance(overlap, dict) and _bbox_tuple(
                overlap.get("bbox_normalized_1000")) is not None:
            bbox_locations[_bbox_tuple(
                overlap.get("bbox_normalized_1000"))] = _natural_location(
                    overlap.get("bbox_normalized_1000"))
    for region in suspicious:
        if isinstance(region, dict):
            bbox = region.get("bbox")
            if _bbox_tuple(bbox) is not None:
                bbox_locations[_bbox_tuple(bbox)] = _natural_location(bbox)
    for token in evidence_chain:
        bbox = token.get("high_response_bbox_1000")
        if _bbox_tuple(bbox) is not None:
            bbox_locations[_bbox_tuple(bbox)] = _natural_location(bbox)
        check = token.get("pim_region_check") or {}
        if isinstance(check, dict):
            pim_items = list(check.get("prior_candidate_regions") or []) + list(
                check.get("independent_candidate_details") or [])
            for item in pim_items:
                if isinstance(item, dict) and _bbox_tuple(item.get("bbox")):
                    bbox_locations[_bbox_tuple(item.get("bbox"))] = (
                        _natural_location(item.get("bbox")))
            actual = check.get("actual_high_response") or {}
            if isinstance(actual, dict) and _bbox_tuple(actual.get(
                    "bbox_normalized_1000")):
                bbox_locations[_bbox_tuple(actual.get(
                    "bbox_normalized_1000"))] = _natural_location(
                        actual.get("bbox_normalized_1000"))

    # Images: original + each valid measured expert's delivered images.
    image_specs: List[dict] = [{
        "actual_path": image_path,
        "visible_path": "original_image",
        "role": "original",
        "caption": "原始待检图像",
        "evidence_id": None,
        "source": None,
    }]
    token_locations: Dict[str, str] = {}
    for token in measured_tokens:
        eid = token.get("evidence_id")
        source = token.get("source")
        loc = "局部区域"
        own_candidates = [
            cand for cand in token.get("candidate_regions") or []
            if isinstance(cand, dict)]
        if own_candidates:
            top = own_candidates[0]
            loc = _natural_location(top.get("bbox_normalized_1000"))
        layout = token.get("model_image_layout") or {}
        if (isinstance(layout, dict) and layout.get("original_crop")
                and isinstance(layout.get("original_crop"), dict)):
            loc = _natural_location(
                layout["original_crop"].get("region_normalized_1000")) or loc
        token_locations[eid] = loc
        for item in token.get("artifact_display_map") or []:
            if not isinstance(item, dict) or not item.get("actual"):
                continue
            visible = item.get("visible")
            role, caption = _panel_role_and_caption(
                visible, source, "画面整体" if _label(
                    token.get("call_id"), source) == "PROBE" else loc)
            image_specs.append({
                "actual_path": item.get("actual"),
                "visible_path": visible,
                "role": role,
                "caption": caption,
                "evidence_id": eid,
                "source": source,
            })

    # Natural labels for the completed final judgment.
    verdict = frozen_fields["verdict"]
    local = frozen_fields["local_manipulation"]
    certainty = frozen_fields["certainty"]
    verdict_text = {
        "Real": "这张图像总体上更可能来自真实拍摄",
        "Fake": "这张图像总体上不属于真实拍摄（判定为假）",
        "Uncertain": "整图真伪的证据不足，无法确定",
    }.get(verdict, str(verdict))
    local_text = {
        "Tampered": "存在局部编辑",
        "Not tampered": "未发现足以支持局部编辑的证据",
        "Uncertain": "局部是否存在编辑尚不确定",
    }.get(local, str(local))
    certainty_text = {
        "High": "高", "Medium": "中等", "Low": "低", None: "未确定",
    }.get(certainty, str(certainty))

    report_natural = _naturalize_text(
        report_raw, bbox_locations, candidate_locations)
    reasoning_natural = _naturalize_text(
        reasoning_raw, bbox_locations, candidate_locations)

    lines: List[str] = []
    lines.append("以下信息已经核实；请据此写成面向普通读者的自然中文说明，"
                 "只做解释，不要重新判断或改变最终判断。")
    lines.append("")
    lines.append("【最终判断】")
    lines.append(f"- 总体判断：{verdict_text}")
    lines.append(f"- 局部判断：{local_text}")
    lines.append(f"- 把握程度：{certainty_text}")
    lines.append(f"- 调查结论报告：{report_natural or '（无补充报告）'}")
    lines.append(f"- 调查推理依据：{reasoning_natural or '（无补充推理）'}")

    lines.append("")
    lines.append("【局部疑点区域】")
    if suspicious:
        for region in suspicious:
            if not isinstance(region, dict):
                continue
            bbox = region.get("bbox")
            loc = _natural_location(bbox)
            reason = _naturalize_text(
                region.get("reason") or region.get("description") or "",
                bbox_locations, candidate_locations)
            owners = []
            for eid in region.get("evidence") or []:
                info = ref_map.get(str(eid))
                if info and info["label"] not in owners:
                    owners.append(info["label"])
            owner_text = f"；依据：{'、'.join(owners)} 的局部检测" if owners else ""
            lines.append(f"- {loc}：{reason or '局部异常'}（{owner_text.lstrip('；')}）"
                         if owner_text else f"- {loc}：{reason or '局部异常'}")
    else:
        lines.append("- 调查结论没有单独列出具体的局部疑点区域。")

    # Tool usage (natural, no status field names / field names).
    measured_groups = {}
    for token in measured_tokens:
        info = ref_map.get(token.get("evidence_id"))
        label = info["label"] if info else _label(
            token.get("call_id"), token.get("source"))
        measured_groups.setdefault(label, []).append(token)
    failed_parts = []
    for token in failed_tokens:
        label = _label(token.get("call_id"), token.get("source"))
        reason = _naturalize_text(
            token.get("reason") or token.get("error") or "执行失败，没有有效数值",
            bbox_locations, candidate_locations)
        failed_parts.append(f"{label}（{reason}）")
    for source in sorted(failed_sources):
        if not any(tok.get("source") == source for tok in failed_tokens):
            label = _label(served_by_source.get(source, {}).get("tool"), source)
            failed_parts.append(f"{label}（执行失败，没有有效数值）")
    not_called = []
    for source, meta in served_by_source.items():
        if source in measured_sources or any(
                tok.get("source") == source for tok in measured_tokens):
            continue
        if source in failed_sources or any(
                tok.get("source") == source for tok in failed_tokens):
            continue
        clean_report_for_reason = re.sub(
            r"^\s*工具状态：.*?(?:。|$)\s*", "", report_raw,
            count=1, flags=re.S)
        reason = _unused_reason(meta["label"], meta["tool"], source,
                                reasoning_raw, clean_report_for_reason)
        reason = _naturalize_text(reason, bbox_locations, candidate_locations)
        reason = reason.rstrip("。；;，, ")
        if not reason or re.fullmatch(
                r"(?:未调用|没有调用)\s*" + re.escape(meta["label"]) + r"?",
                reason, flags=re.I):
            reason = ""
        not_called.append((meta, reason))
    lines.append("")
    lines.append("【检测使用情况】")
    measured_text = "、".join(
        f"{label}（{_CAPABILITY_LABELS.get(next((t.get('capability') for t in toks if t.get('capability')), ''), '检测')}）"
        for label, toks in measured_groups.items())
    lines.append(f"- 实际使用的检测：{measured_text or '无'}")
    if failed_parts:
        lines.append(f"- 执行失败：{'；'.join(failed_parts)}")
    if not_called:
        for meta, reason in not_called:
            if reason:
                lines.append(
                    f"- 未调用 {meta['label']}：调查记录中的理由是：{reason}。")
            else:
                lines.append(
                    f"- 未调用 {meta['label']}：调查记录没有单独说明原因，"
                    "不需要为此补充未记录的理由。")
    else:
        lines.append("- 未调用：无")

    lines.append("")
    lines.append("【专家检测事实】")
    for token in measured_tokens:
        eid = token.get("evidence_id")
        info = ref_map.get(eid)
        if not info:
            continue
        source = token.get("source")
        label = info["label"]
        capability = token.get("capability") or served_by_source.get(
            source, {}).get("capability")
        try:
            visible = EvidenceTokenizer.model_visible(token, request_mode="deep")
        except Exception:
            visible = {}
        score = visible.get("score") or {}
        raw = score.get("value", token.get("raw_metric"))
        band = score.get("raw_band") or {}
        if capability == "whole_image_origin" or label == "PROBE":
            band_label = band.get("label")
            band_key = _PROBE_BAND_CN.get(band_label, band.get("english"))
            band_phrase = _PROBE_BAND_TEXT.get(band_key, "")
            lines.append(
                f"- PROBE（整图 AI 生成倾向检测）：本次整图原始分数为 "
                f"{_fmt(raw, 4)}（0–1，只是判别器的原始输出，不是校准概率）；"
                f"{band_phrase or '分数处于相应档位'}。")
            if token.get("phenomenon"):
                phenom = _naturalize_text(
                    token.get("phenomenon"), bbox_locations,
                    candidate_locations)
                lines.append(f"  测量含义：{phenom}")
            lines.append(
                "  适用范围：PROBE 只反映整图 AI 生成倾向，不判断局部编辑；"
                "分数偏低不单独证明整图为真，也不排除局部编辑；"
                "即使整图被判为 AI 生成，也不能据此推断存在后续局部编辑。")
            if token.get("counter_explanation"):
                lines.append(
                    "  局限：" + _naturalize_text(
                        token.get("counter_explanation"), bbox_locations,
                        candidate_locations))
        elif source in ("trufor_expert", "trufor") or label == "TruFor":
            image_band = (trufor_score_band(raw) or "").replace(
                "接近图级判别阈值", "接近中间水平")
            lines.append(
                f"- TruFor（局部编辑检测）：图级异常原始分数为 {_fmt(raw, 4)}"
                f"（0–1，不是校准概率；{image_band or '图级信号未分档'}）。"
                "图级分数只作背景参考，需要结合局部区域响应与同区可靠性阅读。")
            stats = token.get("map_stats") or {}
            if isinstance(stats, dict) and stats:
                peak_loc = "画面中的响应位置"
                peak_bbox = stats.get("anomaly_peak_normalized_1000")
                if isinstance(peak_bbox, list) and len(peak_bbox) == 2:
                    # Convert a peak coordinate to a coarse sector description.
                    py, px = peak_bbox
                    peak_loc = _natural_location(
                        [max(0, py - 20), max(0, px - 20),
                         min(1000, py + 20), min(1000, px + 20)])
                high_frac = stats.get("high_response_fraction")
                conf_mean = stats.get("confidence_mean")
                low_frac = stats.get("low_confidence_fraction")
                parts = []
                if stats.get("anomaly_peak") is not None:
                    parts.append(f"异常图峰值约 {_fmt(stats.get('anomaly_peak'), 3)}"
                                 f"（位于{peak_loc}）")
                if isinstance(high_frac, (int, float)):
                    parts.append(f"高响应面积约占全图 {high_frac * 100:.1f}%")
                if isinstance(conf_mean, (int, float)):
                    parts.append(f"可靠性图平均约 {_fmt(conf_mean, 3)}")
                if isinstance(low_frac, (int, float)):
                    parts.append(f"低可靠性区域约 {low_frac * 100:.1f}%")
                if parts:
                    lines.append(
                        "  图像统计：" + "，".join(parts)
                        + "；异常图和可靠性图均为红色表示高、蓝色表示低。")
            if token.get("phenomenon"):
                lines.append(
                    "  测量含义：" + _naturalize_text(
                        token.get("phenomenon"), bbox_locations,
                        candidate_locations))
            if token.get("counter_explanation"):
                lines.append(
                    "  局限：" + _naturalize_text(
                        token.get("counter_explanation"), bbox_locations,
                        candidate_locations))
        else:
            if token.get("score_available") is False or label == "PIM":
                lines.append(
                    "- PIM（局部异常响应检测，无图级分数、无独立可靠性图）：")
            else:
                lines.append(
                    f"- {label}（局部检测）：原始分数 {_fmt(raw, 4)}"
                    f"（0–1，不是校准概率）。")
            stats = token.get("map_stats") or {}
            if isinstance(stats, dict) and stats:
                peak_bbox = stats.get("anomaly_peak_normalized_1000")
                peak_loc = "响应位置"
                if isinstance(peak_bbox, list) and len(peak_bbox) == 2:
                    py, px = peak_bbox
                    peak_loc = _natural_location(
                        [max(0, py - 20), max(0, px - 20),
                         min(1000, py + 20), min(1000, px + 20)])
                frac = stats.get("high_response_fraction")
                line = (f"  响应图峰值约 {_fmt(stats.get('anomaly_peak'), 3)}"
                        f"（位于{peak_loc}）")
                if isinstance(frac, (int, float)):
                    line += f"，高响应面积约占全图 {frac * 100:.1f}%"
                lines.append(line + "；响应图红色表示响应高、蓝色表示低。")
            if token.get("high_response_bbox_1000"):
                lines.append(
                    f"  全图高响应主要集中在"
                    f"{_natural_location(token.get('high_response_bbox_1000'))}。")
            if token.get("phenomenon"):
                lines.append(
                    "  测量含义：" + _naturalize_text(
                        token.get("phenomenon"), bbox_locations,
                        candidate_locations))
            if token.get("counter_explanation"):
                lines.append(
                    "  局限：" + _naturalize_text(
                        token.get("counter_explanation"), bbox_locations,
                        candidate_locations))
            check = token.get("pim_region_check")
            if isinstance(check, dict) and check:
                lines.extend(_format_pim_check_natural(
                    check, candidate_locations, bbox_locations))

    lines.append("")
    lines.append("【局部区域测量汇总】")
    if candidates:
        for idx, (key, cand) in enumerate(candidates.items(), 1):
            lines.extend(_format_candidate_natural(
                cand, idx, candidate_locations))
        lines.append("- 以上各局部区域应分别评价；只有实际热区重叠才算同区响应，"
                     "不同位置的异常不能互相替代或拼成同区支持。")
    else:
        lines.append("- 没有返回可列出的局部异常区域。")

    # PIM requested-region interpretation is already attached above; keep
    # relation notes concise and natural.
    lines.append("")
    lines.append("【证据之间的关系与限制】")
    lines.append(
        "- 证据范围：PROBE 只说明整图 AI 生成倾向；TruFor 和 PIM 只说明局部编辑。"
        "局部未发现异常不能进一步证明整图由 AI 生成，整图 AI 生成也不能证明存在"
        "后续局部编辑。")
    pim_check = None
    for token in reversed(measured_tokens):
        if token.get("call_id") == "pim" or token.get("source") == "pim_expert":
            check = token.get("pim_region_check")
            if isinstance(check, dict) and check:
                pim_check = check
                break
    if isinstance(pim_check, dict):
        req = pim_check.get("requested_region")
        if isinstance(req, dict):
            if req.get("same_region_support"):
                lines.append(
                    "- PIM 在复核区域与 TruFor 的对应局部区域有同区响应；"
                    "仍需结合该处原图内容和可靠性判断其意义。")
            else:
                lines.append(
                    "- PIM 没有在复核区域复现同区异常；这只表示缺少第二位专家的"
                    "同区支持，不能直接否定 TruFor 的独立证据。")
        if pim_check.get("independent_candidate_details"):
            lines.append(
                "- PIM 还在其他位置发现独立热点；这些位置与复核区域不同，应分别评价，"
                "不能写成同区共同支持。")
    if any(info["label"] == "TruFor" for info in refs_in_order) and not any(
            info["label"] == "PIM" for info in refs_in_order):
        lines.append(
            "- 本次没有可用的 PIM 局部测量；只能依据 TruFor 的结果和原图内容，"
            "不要虚构第二位专家的同区确认。")
    if failed_parts:
        lines.append(f"- 有检测执行失败：{'；'.join(failed_parts)}；"
                     "其结论应保留相应限制，不能把缺失测量当作正常证据。")
    unresolved = []
    for issue in final_verdict.get("joint_verdict_issues") or []:
        unresolved.append(_naturalize_text(
            issue, bbox_locations, candidate_locations))
    for item in final_verdict.get("last_check_unresolved") or []:
        if isinstance(item, dict):
            unresolved.append(_naturalize_text(
                item.get("message") or item.get("reason") or "",
                bbox_locations, candidate_locations))
        else:
            unresolved.append(_naturalize_text(
                item, bbox_locations, candidate_locations))
    if unresolved:
        lines.append("- 调查记录中的未决问题："
                     + "；".join(x for x in unresolved if x) + "。")
    if certainty in (None, "Medium", "Low"):
        lines.append(
            f"- 最终把握程度为{certainty_text}，依然存在不确定性；"
            "说明中应如实写出限制或未决原因。")

    context_text = "\n".join(lines).strip() + "\n"
    from mllm.message_builder import (
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        build_independent_synthesis_messages,
    )
    messages, attached_images = build_independent_synthesis_messages(
        context_text, image_specs,
        system_prompt=INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT)

    mapping = {
        "evidence_refs": [
            {
                "ref": item["ref"],
                "evidence_id": item["evidence_id"],
                "source": item["source"],
                "tool": item["tool"],
                "label": item["label"],
                "visible_paths": list(item["visible_paths"]),
            }
            for item in refs_in_order
        ],
        "candidate_refs": [
            {
                "ref": f"局部候选{idx}",
                "candidate_id": cand.get("candidate_id"),
                "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
                "sources": list(cand.get("sources") or []),
            }
            for idx, (key, cand) in enumerate(candidates.items(), 1)
        ],
    }
    return {
        "system_prompt": INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        "context_version": SYNTHESIS_CONTEXT_VERSION,
        "context_text": context_text,
        "messages": messages,
        "attached_images": attached_images,
        "mapping": mapping,
        "frozen_fields": frozen_fields,
        "candidate_count": len(candidates),
        "served_count": len(served_by_source),
    }
