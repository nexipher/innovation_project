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
from state_machine.investigation_state import derive_tool_views
from state_machine.evidence_tokenizer import (
    EvidenceTokenizer,
    local_response_band,
    reliability_band,
    trufor_score_band,
)
from utils.parser import Parser
from state_machine.spatial_relations import (
    format_spatial_evidence_compact, relation_delivery_text,
)

SYNTHESIS_SCHEMA = "independent_synthesis/1"
SYNTHESIS_CONTEXT_VERSION = "natural_report_v3"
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
    ("manipulation_anomaly_score", "图级异常分数"),
    ("local_manipulation", "局部判断"),
    ("局部_manipulation", "局部判断"),
    ("局部 manipulation", "局部判断"),
    ("manipulation", "局部判断"),
    ("anomaly_map", "异常响应图"),
    ("confidence_map", "可靠性图"),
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
        # A wide box anchored on the right edge (e.g. a large right-side
        # subject spanning most of the image height) should not be described
        # as centered merely because its center barely crosses x=660.
        if (x0 >= 250 and x1 >= 900 and cx >= 600):
            horizontal = "右侧"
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
    # Keep the user-facing label meanings: Real/Fake describe the whole
    # verdict (Fake includes local-only edits), never "non-real capture".
    value = value.replace("存在局部编辑证据证据", "存在局部编辑证据")
    value = value.replace("局部存在局部编辑证据", "存在局部编辑证据")
    value = value.replace("局部存在局部编辑", "存在局部编辑证据")
    value = value.replace("局部为存在局部编辑", "局部存在编辑证据")
    for old, new in (
            ("Not tampered", "未发现足以支持局部编辑的证据"),
            ("Tampered", "存在局部编辑证据"),
            ("Uncertain", "尚不确定"),
            ("Real", "真实"),
            ("Fake", "假")):
        value = re.sub(r"(?<![A-Za-z0-9])" + re.escape(old)
                       + r"(?![A-Za-z0-9])", new, value, flags=re.I)
    value = re.sub(
        r"证据强度\s*(?:为|=|:)?\s*false(?![A-Za-z0-9])",
        "未达到较高证据强度", value, flags=re.I)
    value = re.sub(
        r"证据强度\s*(?:为|=|:)?\s*true(?![A-Za-z0-9])",
        "达到较高证据强度", value, flags=re.I)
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
        r"(未确定|尚不确定|假|真实|存在局部编辑证据|未发现足以支持局部编辑的证据)",
        r"\1", value)
    value = value.replace("局部存在局部编辑证据", "存在局部编辑证据")
    value = value.replace("局部为存在局部编辑证据", "局部存在编辑证据")
    value = value.replace("足以支持存在局部编辑证据的证据", "足以支持局部编辑的证据")
    value = value.replace("支持存在局部编辑证据", "支持存在局部编辑")
    # Remove unsupported process speculation / broad generalizations that may
    # appear in frozen investigation prose; the report must rely on current
    # image measurements rather than general priors or guessed operations.
    value = value.replace("无明显内容添加、删除或替换的痕迹", "未见明显局部编辑痕迹")
    value = value.replace("无明显内容添加或替换痕迹", "未见明显内容编辑痕迹")
    value = value.replace("无明显人为添加或替换痕迹", "未见明显人为编辑痕迹")
    value = re.sub(r"[，,]?因为局部编辑在\s*AI\s*生成图像中是常见现象[，,]?",
                   "，", value)
    value = re.sub(r"[，,]?局部编辑在\s*AI\s*生成图像中(?:是|属于)?常见(?:现象|情况)?[，,]?",
                   "，", value)
    value = re.sub(
        r"可能源于AI生成的[“\"]?(?:纹理增强|风格化)[”\"]?"
        r"(?:或[“\"]?(?:纹理增强|风格化)[”\"]?)?(?:过程)?",
        "也可能与本图自身的纹理或算法误报有关", value)
    value = value.replace("而非局部内容篡改", "而非局部编辑证据")
    value = re.sub(r"[，,]{2,}", "，", value)
    value = value.replace("整体总体判断", "整体判断")
    value = value.replace("相应档位区间区间", "相应档位区间")
    value = value.replace("与原图内容不一致，与原图局部内容不一致", "与原图内容不一致")
    value = value.replace("与原始图像内容不一致，与原图局部内容不一致", "与原始图像内容不一致")
    value = value.replace("区域区域", "区域")
    value = value.replace("区域的平均响应", "区域平均响应")
    value = re.sub(
        r"平均响应均在?\s*0?\.\d+\s*以上",
        "各区域平均响应数值见关键测量核对", value)
    value = re.sub(
        r"同区可靠性(?:在|均为|为)?\s*0?\.\d+\s*(?:至|到|[-–~])\s*"
        r"0?\.\d+\s*之间",
        "同区可靠性数值见关键测量核对", value)
    value = value.replace("可见依据", "可见事实")
    for _ in range(2):
        value = re.sub(
            r"([^，。；、（）()]{1,40}?)\s*（\s*\1\s*）", r"\1", value)
        value = re.sub(
            r"([^，。；、（）()]{1,40}?)\s*\(\s*\1\s*\)", r"\1", value)
    value = re.sub(r"（\s*）", "", value)
    value = value.replace("局部区域画面", "画面")
    value = value.replace("局部候选画面", "画面")
    value = value.replace("局部区域局部区域", "局部区域")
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


def _collect_spatial_relations(evidence_chain: List[dict]) -> List[dict]:
    """Latest actual-mask cross-expert relations from the evidence chain."""
    by_id: "OrderedDict[str, dict]" = OrderedDict()
    for token in evidence_chain or []:
        if not isinstance(token, dict):
            continue
        for rel in token.get("candidate_spatial_relations") or []:
            if not isinstance(rel, dict):
                continue
            key = str(rel.get("relation_id") or (
                f"{rel.get('trufor_candidate_id')}-{rel.get('pim_candidate_id')}"))
            by_id[key] = copy.deepcopy(rel)
    return list(by_id.values())


def _relation_natural_sentence(rel: dict,
                               candidate_locations: Dict[str, str]) -> str:
    """Natural-language restatement of one actual-mask relation."""
    if not isinstance(rel, dict):
        return ""
    tcid = str(rel.get("trufor_candidate_id") or "")
    pcid = str(rel.get("pim_candidate_id") or "")
    tloc = candidate_locations.get(tcid.lower()) or _natural_location(
        rel.get("trufor_bbox_normalized_1000"))
    ploc = candidate_locations.get(pcid.lower()) or _natural_location(
        rel.get("pim_bbox_normalized_1000"))
    rtype = str(rel.get("spatial_relation") or "")
    label = {
        "overlap": "同区重合", "containment": "空间包含",
        "partial_overlap": "部分重合", "weak_overlap": "轻微交集",
        "disjoint": "空间分离",
    }.get(rtype, rtype)
    iou = _fmt(rel.get("mask_iou"), 3)
    cov_t = (f"{float(rel.get('trufor_covered_by_pim')) * 100:.1f}%"
             if isinstance(rel.get("trufor_covered_by_pim"), (int, float))
             else "不可用")
    cov_p = (f"{float(rel.get('pim_covered_by_trufor')) * 100:.1f}%"
             if isinstance(rel.get("pim_covered_by_trufor"), (int, float))
             else "不可用")
    merge_txt = ("已按现有规则合并为同一局部区域"
                 if rel.get("merged_by_existing_rule") else "未合并为同一局部区域")
    p = rel.get("pim_in_trufor_mask") or {}
    t = rel.get("trufor_in_pim_mask") or {}
    response = (
        f"PIM 在 TruFor 实际响应区域内的平均响应 {_fmt(p.get('mean_response'), 3)}"
        f"、峰值 {_fmt(p.get('peak_response'), 3)}、高响应占比 "
        f"{float(p.get('high_response_fraction') or 0) * 100:.1f}%")
    if isinstance(p.get("trufor_reliability_mean"), (int, float)):
        response += f"（TruFor 同区可靠性均值 {_fmt(p.get('trufor_reliability_mean'), 3)}）"
    response += (
        f"；TruFor 在 PIM 实际响应区域内的平均响应 {_fmt(t.get('mean_response'), 3)}"
        f"、峰值 {_fmt(t.get('peak_response'), 3)}、高响应占比 "
        f"{float(t.get('high_response_fraction') or 0) * 100:.1f}%")
    if isinstance(t.get("reliability_mean"), (int, float)):
        response += f"、可靠性均值 {_fmt(t.get('reliability_mean'), 3)}"
    if rtype == "containment":
        direction = ("PIM 的响应范围更大并覆盖 TruFor 的较小异常区域"
                     if rel.get("containment") == "pim_contains_trufor"
                     else "TruFor 的响应范围更大并覆盖 PIM 的较小异常区域")
        text = (
            f"TruFor 的{tloc}局部区域与 PIM 的{ploc}局部区域的实际响应掩码为{label}"
            f"（{direction}；重叠程度 {iou}，PIM 覆盖 TruFor 实际响应区域的 {cov_t}，"
            f"TruFor 覆盖 PIM 实际响应区域的 {cov_p}，{merge_txt}）。{response}。"
            "空间包含可作为补充证据，但响应范围并不完全一致，不能写成两个专家已合并为"
            "同一局部区域或对相同编辑事实的完全确认；大范围响应也可能来自背景、弥散或"
            "低特异性异常，需结合范围、原图内容和可靠性判断。")
    elif rtype == "overlap":
        text = (
            f"TruFor 的{tloc}局部区域与 PIM 的{ploc}局部区域的实际响应掩码为{label}"
            f"（重叠程度 {iou}，PIM 覆盖 TruFor 实际响应区域的 {cov_t}，TruFor 覆盖"
            f"PIM 实际响应区域的 {cov_p}，{merge_txt}）。{response}。空间重合描述不自动"
            "决定最终判断，仍需结合原图内容和是否存在具体反证。")
    elif rtype == "partial_overlap":
        text = (
            f"TruFor 的{tloc}局部区域与 PIM 的{ploc}局部区域的实际响应掩码为{label}"
            f"（重叠程度 {iou}，PIM 覆盖 TruFor 实际响应区域的 {cov_t}，TruFor 覆盖"
            f"PIM 实际响应区域的 {cov_p}，{merge_txt}）。{response}。部分重合只能"
            "作为部分空间支持线索，不能写成完全同区证实。")
    elif rtype == "weak_overlap":
        text = (
            f"TruFor 的{tloc}局部区域与 PIM 的{ploc}局部区域的实际响应掩码仅有{label}"
            f"（重叠程度 {iou}，双向覆盖率分别为 {cov_t} 与 {cov_p}，均低于20%）。"
            f"{response}。不能据此认为存在充分的空间印证。")
    else:
        text = (
            f"TruFor 的{tloc}局部区域与 PIM 的{ploc}局部区域的实际响应掩码{label}"
            "（无交集），不能写成同区印证，应分别评价各自独立证据。")
    return text


def _compact_mask_relation_item_sentence(item: dict,
                                         location: str) -> str:
    if not isinstance(item, dict) or not item.get("mask_relation_available"):
        return ""
    stats = item.get("actual_mask_response") or {}
    rtype = item.get("spatial_relation")
    containment = item.get("containment")
    label = {
        "overlap": "同区重合", "containment": "空间包含",
        "partial_overlap": "部分重合", "weak_overlap": "轻微交集",
        "disjoint": "空间分离",
    }.get(str(rtype), str(rtype))
    if containment == "pim_contains_trufor":
        label += "（PIM 覆盖 TruFor 较小区域）"
    elif containment == "trufor_contains_pim":
        label += "（TruFor 覆盖 PIM 较小区域）"
    cov_t = (f"{float(item.get('trufor_covered_by_pim')) * 100:.1f}%"
             if isinstance(item.get("trufor_covered_by_pim"), (int, float))
             else "不可用")
    cov_p = (f"{float(item.get('pim_covered_by_trufor')) * 100:.1f}%"
             if isinstance(item.get("pim_covered_by_trufor"), (int, float))
             else "不可用")
    if item.get("actual_mask_response_key") == "trufor_in_pim_mask":
        resp = (
            f"实际掩码内 TruFor 平均响应 {_fmt(stats.get('mean_response'), 3)}、"
            f"峰值 {_fmt(stats.get('peak_response'), 3)}、高响应占比 "
            f"{float(stats.get('high_response_fraction') or 0) * 100:.1f}%、"
            f"可靠性均值 {_fmt(stats.get('reliability_mean'), 3)}")
    else:
        resp = (
            f"实际掩码内 PIM 平均响应 {_fmt(stats.get('mean_response'), 3)}、"
            f"峰值 {_fmt(stats.get('peak_response'), 3)}、高响应占比 "
            f"{float(stats.get('high_response_fraction') or 0) * 100:.1f}%、"
            f"TruFor 同区可靠性均值 {_fmt(stats.get('trufor_reliability_mean'), 3)}")
    return (
        f"{location} 的实际响应掩码关系为{label}（重叠程度 "
        f"{_fmt(item.get('mask_iou'), 3)}，PIM 覆盖 TruFor 实际区域 {cov_t}，"
        f"TruFor 覆盖 PIM 实际区域 {cov_p}，"
        f"{'已合并为同一局部区域' if item.get('merged_by_existing_rule') else '保持各自独立局部区域'}）；"
        f"{resp}。上述实际掩码统计与 bbox 内统计口径不同；legacy 同区支持=false "
        "仅表示未按现有合并规则合并为同一候选，不表示另一位专家没有在该区域响应。")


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
                              candidate_locations: Dict[str, str],
                              include_overlap_relation: bool = True) -> List[str]:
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
                f"  - {expert} 在自有区域的测量：区域平均响应 {_fmt(mean, 3)}"
                f"（{band or '不可用'}），同区可靠性 {_fmt(rel, 3)}"
                f"（{rel_band or '不可用'}，来自 {expert} 可靠性图）；{phrase}。")
        elif source_name == "pim":
            phrase = _candidate_strength_phrase(
                source_name, data, per_assess.get(source_name) or {})
            lines.append(
                f"  - {expert} 在自有区域的响应：区域平均响应 {_fmt(mean, 3)}"
                f"（{band or '不可用'}），PIM 无图级分数、无独立可靠性分数/图；"
                f"{phrase}。")
        else:
            lines.append(
                f"  - {expert} 测量：平均响应 {_fmt(mean, 3)}"
                f"（{band or '不可用'}）。")
    if include_overlap_relation:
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
                              bbox_locations: Dict[tuple, str],
                              spatial_relations_present: bool = False) -> List[str]:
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
    if not spatial_relations_present:
        # §14.176: without actual cross-expert spatial relation records,
        # keep the A0/main text exactly.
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

    # Dual-local path with actual cross-expert spatial relations: keep only
    # compact bbox statistics and legacy merge flags; actual-mask facts are
    # printed once in the compact spatial relations block.
    if isinstance(req, dict):
        loc = _loc_for(req)
        line = (
            f"- PIM 复核区域的 bbox 响应统计（{loc}）：平均响应 "
            f"{_fmt(req.get('mean_response'), 3)}，峰值 "
            f"{_fmt(req.get('peak_response'), 3)}，高响应占比约 "
            f"{float(req.get('high_response_fraction') or 0) * 100:.1f}%；"
            f"legacy same_region_support="
            f"{str(bool(req.get('same_region_support'))).lower()}"
            "（仅合并状态；实际掩码关系见后文空间关系汇总）。")
        lines.append(line)
    else:
        lines.append("- PIM 本次没有指定复核区域。")
    for prior in check.get("prior_candidate_regions") or []:
        if not isinstance(prior, dict):
            continue
        loc = _loc_for(prior)
        lines.append(
            f"- PIM 在先前 TruFor 局部区域（{loc}）的 bbox 响应统计："
            f"平均响应 {_fmt(prior.get('mean_response'), 3)}，峰值 "
            f"{_fmt(prior.get('peak_response'), 3)}；legacy same_region_support="
            f"{str(bool(prior.get('same_region_support'))).lower()}"
            "（实际掩码关系见后文空间关系汇总）。")
    indep = check.get("independent_candidate_details") or []
    if indep:
        for item in indep:
            if not isinstance(item, dict):
                continue
            loc = _loc_for(item)
            band = _natural_band(item.get("response_band") or local_response_band(
                item.get("mean_response")))
            lines.append(
                f"- PIM 自有候选（{loc}，legacy independent 列表口径）：平均响应 "
                f"{_fmt(item.get('mean_response'), 3)}（{band or '不可用'}）；"
                "实际掩码关系见后文空间关系汇总。")
    elif check.get("independent_candidates") is not None:
        lines.append("- PIM 没有在其他位置发现独立热点（legacy 列表口径）。")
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
                                  halting_reason: Optional[str] = None,
                                  investigation_state: Optional[dict] = None) -> dict:
    """Build final-effective context, multimodal messages and audit mappings."""
    final_verdict = final_verdict if isinstance(final_verdict, dict) else {}
    evidence_chain = list(evidence_chain or [])
    measured_sources = dict(measured_sources or {})
    failed_sources = set(failed_sources or set())
    if isinstance(investigation_state, dict):
        # §14.188: the frozen runtime investigation snapshot is the authority
        # for which tools measured/failed; the raw evidence chain remains the
        # source of actual values and artifacts.
        views = derive_tool_views(investigation_state)
        measured_sources = dict(views.get("measured_sources") or {})
        failed_sources = set(views.get("failed_sources") or [])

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
    spatial_relations = _collect_spatial_relations(evidence_chain)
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
        "Real": "总体判断为真实，未发现足够的整图生成或局部编辑证据",
        "Fake": "总体判断为假，存在整图 AI 生成或局部编辑证据",
        "Uncertain": "当前证据不足以确定总体真实性",
    }.get(verdict, str(verdict))
    local_text = {
        "Tampered": "存在局部编辑证据",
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
    lines.append(
        "专家数值、响应位置、同区可靠性、专家归属和实际调用状态，以"
        "【专家检测事实】【局部区域测量汇总】【检测使用情况】中的实际测量为准；"
        "调查结论报告、调查推理依据和疑点区域原因用于理解裁决理由，若文字描述与"
        "实际测量不一致，不要照搬与测量不符的数值、位置或调用状态。")
    lines.append("")
    lines.append("【最终判断】")
    lines.append(f"- {verdict_text}")
    lines.append(f"- 局部判断：{local_text}")
    lines.append(f"- 把握程度：{certainty_text}")
    lines.append(
        "- 判断口径：总体判断为真实表示未发现足够的整图生成或局部编辑证据；"
        "总体判断为假表示存在整图 AI 生成或局部编辑证据（真实拍摄的图片经局部"
        "编辑也应总体判断为假，需根据实际证据区分整图 AI 生成、局部编辑或两者"
        "同时存在）；当前证据不足以确定总体真实性时，不应写成确定的真实或假。"
        "存在局部编辑证据表示局部专家证据支持编辑；未发现足以支持局部编辑的"
        "证据表示现有证据不足以支持编辑，不等于证明未被编辑。")
    if verdict == "Uncertain":
        lines.append(
            "- 总体结论说明：当前证据不足以确定总体真实性，正文要明确保持尚不确定，"
            "不要写成确定的真实或假。")
    if local == "Uncertain":
        lines.append(
            "- 局部结论说明：局部是否存在编辑尚不确定；正文要说明目前无法确认是否存在"
            "局部编辑及原因，不能写成已确认存在局部编辑证据，也不能把被水印或自然"
            "结构解释的热点当作确定支持编辑的证据。")
    elif local == "Tampered":
        lines.append(
            "- 局部结论说明：存在局部编辑证据；正文须明确专家证据支持该区域存在局部"
            "编辑，不能写成只是嫌疑或无法确认。")
    elif local == "Not tampered":
        lines.append(
            "- 局部结论说明：未发现足以支持局部编辑的证据；正文说明现有证据不足以"
            "支持局部编辑，不要另写可能发生局部修改。")
    if verdict == "Uncertain" and not any(
            _label(tok.get("call_id"), tok.get("source")) == "PROBE"
            for tok in measured_tokens):
        lines.append(
            "- 未调用提示：PROBE 未调用，整图 AI 生成倾向没有测量结果；正文说明"
            "总体不确定性时须明确写出未调用 PROBE。")
    probe_measured = [
        tok for tok in measured_tokens
        if _label(tok.get("call_id"), tok.get("source")) == "PROBE"]
    probe_band_key = None
    if probe_measured:
        try:
            vis = EvidenceTokenizer.model_visible(
                probe_measured[0], request_mode="deep")
            band_label = (((vis or {}).get("score") or {}).get("raw_band")
                          or {}).get("label")
            probe_band_key = _PROBE_BAND_CN.get(band_label)
        except Exception:
            probe_band_key = None
    if local == "Tampered" and probe_band_key in ("low", "lower"):
        lines.append(
            "- 判断提示：PROBE 原始分数处于较低水平，提示整图更接近真实拍摄；"
            "但局部存在编辑证据，因此总体判断为假。正文要保留底层画面可能来自"
            "真实拍摄、但局部有编辑证据的可能性，不要写成整张图并非真实拍摄或"
            "并非原始拍摄。")
    trufor_measured = [
        tok for tok in measured_tokens
        if _label(tok.get("call_id"), tok.get("source")) == "TruFor"]
    if trufor_measured:
        raw_score = trufor_measured[0].get("raw_metric")
        img_band = (trufor_score_band(raw_score) or "").replace(
            "接近图级判别阈值", "接近中间水平")
        if isinstance(raw_score, (int, float)) and (
                "明显" in img_band or "很强" in img_band):
            lines.append(
                f"- 图级分数提示：TruFor 图级异常原始分数为 {_fmt(raw_score, 4)}"
                f"（{img_band}）。正文说明 TruFor 局部证据时，须将该数值明确称为图级"
                "异常分数，与候选区域平均响应、同区可靠性分开说明，不能当作区域响应，"
                "也不要省略该图级数值。")
    # Rationale prose is kept separate and appended AFTER the authoritative
    # structured measurements so that conflicting wording in the investigation
    # report/reasoning cannot outweigh actual measured values or locations.
    rationale_lines: List[str] = []
    rationale_lines.append("")
    rationale_lines.append("【调查阶段文字说明（仅用于理解裁决理由）】")
    rationale_lines.append(
        "- 以下文字来自调查阶段，仅用于理解裁决理由；其数值、位置、专家归属和"
        "调用状态若与上述实际测量不一致，以【专家检测事实】【局部区域测量汇总】"
        "【检测使用情况】为准，不要照搬与测量不符的描述。")
    rationale_lines.append(
        f"- 调查结论报告：{report_natural or '（无补充报告）'}")
    rationale_lines.append(
        f"- 调查推理依据：{reasoning_natural or '（无补充推理）'}")
    rationale_lines.append("- 局部疑点区域原因：")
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
            rationale_lines.append(
                f"  - {loc}：{reason or '局部异常'}（{owner_text.lstrip('；')}）"
                if owner_text else f"  - {loc}：{reason or '局部异常'}")
    else:
        rationale_lines.append("  - 调查结论没有单独列出具体的局部疑点区域。")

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
    lines.append(
        "- 状态区分：未调用表示没有该专家的测量；执行失败表示没有有效测量结果；"
        "已测量但证据不足或被原图结构合理解释表示有实际测量但不足以支持编辑，"
        "三者含义不同，不要混用。")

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
                f"- PROBE（整图 AI 生成倾向检测）：本次整图 AI 生成倾向原始分数为 "
                f"{_fmt(raw, 4)}（0–1，只是判别器的原始输出，不是校准概率）；"
                f"{band_phrase or '分数处于相应档位'}。")
            if token.get("phenomenon"):
                phenom = _naturalize_text(
                    token.get("phenomenon"), bbox_locations,
                    candidate_locations)
                lines.append(f"  测量含义：{phenom}")
            lines.append(
                "  适用范围：PROBE 只反映整图 AI 生成倾向，不判断局部编辑；"
                "分数偏低不单独证明整图为真实拍摄，也不排除局部编辑；"
                "即使整图被判为 AI 生成，也不能据此推断存在后续局部编辑；"
                "反过来，发现局部编辑也不能证明整图由 AI 生成。")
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
                "这个图级异常分数只作背景参考，不等于任何候选区域的平均响应、"
                "区域峰值或同区可靠性，需要结合各候选区域的实际测量阅读。")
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
                    parts.append(f"异常图全图峰值约 {_fmt(stats.get('anomaly_peak'), 3)}"
                                 f"（位于{peak_loc}；这是全图统计，不是某个候选区域"
                                 "平均响应或该区域峰值）")
                if isinstance(high_frac, (int, float)):
                    parts.append(f"全图高响应面积约占 {high_frac * 100:.1f}%")
                if isinstance(conf_mean, (int, float)):
                    parts.append(f"全图可靠性图平均约 {_fmt(conf_mean, 3)}"
                                 "（全图统计，不是某区域同区可靠性）")
                if isinstance(low_frac, (int, float)):
                    parts.append(f"低可靠性区域约占全图 {low_frac * 100:.1f}%")
                if parts:
                    lines.append(
                        "  图像统计：" + "，".join(parts)
                        + "；异常图和可靠性图均为红色表示高、蓝色表示低。")
                lines.append(
                    "  口径提醒：结构化记录只给出全图异常峰值和各候选区域的"
                    "平均响应、同区可靠性；未提供逐候选区域峰值，不能编造区域峰值，"
                    "也不能把全图峰值或图级异常分数当作区域平均响应。")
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
                    "- PIM（局部异常响应检测，无图级分数、无独立可靠性分数/图，"
                    "仅提供局部区域响应和空间证据）：")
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
                line = (f"  响应图全图峰值约 {_fmt(stats.get('anomaly_peak'), 3)}"
                        f"（位于{peak_loc}；这是全图统计，不是某候选区域平均响应）")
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
                    check, candidate_locations, bbox_locations,
                    spatial_relations_present=bool(spatial_relations)))

    lines.append("")
    lines.append("【局部区域测量汇总】")
    if candidates:
        for idx, (key, cand) in enumerate(candidates.items(), 1):
            lines.extend(_format_candidate_natural(
                cand, idx, candidate_locations,
                include_overlap_relation=not bool(spatial_relations)))
        if spatial_relations:
            lines.append("- 以上各局部区域应分别评价；只有实际响应掩码同区重合或明确空间"
                         "包含/部分重合关系时才能说明空间关联，且包含关系不等于已合并为同一"
                         "局部区域；不同位置的平均响应、峰值或可靠性不能互相替代或拼成同区支持。")
        else:
            lines.append("- 以上各局部区域应分别评价；只有实际热区重叠才算同区响应，"
                         "不同位置的平均响应、峰值或可靠性不能互相替代或拼成同区支持。")
    else:
        lines.append("- 没有返回可列出的局部异常区域。")
    if spatial_relations:
        compact_spatial = format_spatial_evidence_compact(spatial_relations)
        lines.append("- 跨专家实际响应掩码空间关系（独立于候选合并；bbox 统计见 "
                     "pim_region_check 且 region_basis=bbox，与实际掩码统计分开）：")
        lines.append("  - 口径：" + compact_spatial.get("legend", ""))
        for item in compact_spatial.get("relations") or []:
            lines.append("  - " + item)
        if compact_spatial.get("disjoint"):
            lines.append("  - " + compact_spatial["disjoint"])

    # Append rationale only after structured facts/candidate measurements.
    lines.extend(rationale_lines)

    # PIM requested-region interpretation is already attached above; keep
    # relation notes concise and natural.
    lines.append("")
    lines.append("【证据之间的关系与限制】")
    lines.append(
        "- 判断口径：总体判断为假可能是因为存在整图 AI 生成证据或局部编辑证据，"
        "也可能两者同时存在；真实拍摄的图片经局部编辑也应总体判断为假。"
        "总体为假时不要直接写成整张图由 AI 生成，要根据实际证据说明判假原因。")
    lines.append(
        "- 证据范围：PROBE 说明整图 AI 生成倾向；TruFor 和 PIM 说明局部编辑。"
        "整图证据与局部证据可分别支持总体判断，但不能互相证明，不要写成整图与局部"
        "相互印证；TruFor 与 PIM 只在结构化空间事实支持同一区域时可写局部同区相互"
        "支持，不同区域必须分开说明。也不要用一般化经验或缺少当前图像证据支持的"
        "概括来替代具体测量。局部未发现异常不能进一步证明整图由 AI 生成，整图 AI "
        "生成也不能证明存在后续局部编辑，PROBE 高分也不能证明整张图都由 AI 生成。")
    lines.append(
        "- 指标口径：TruFor 图级异常分数、异常图全图峰值、候选区域平均响应、"
        "同区可靠性和 PIM 区域响应是不同指标；要把数值与对应专家、区域和指标"
        "关联，不要把图级分数或全图峰值说成区域响应，不要把不同区域的测量拼成"
        "同区支持，也不要虚构未提供的测量数值。")
    lines.append(
        "- 局部编辑可能肉眼不可见；当可靠的局部专家证据支持存在编辑时，"
        "即使原图没有明显视觉异常，也应说明专家证据如何支持该判断；"
        "无法确定具体编辑方式时，不推断具体修改操作或修改了哪些内容，"
        "也不猜测水印或自然元素的加入方式。")
    lines.append(
        "- 状态区分：未调用表示该专家没有测量；调用失败表示没有有效结果；"
        "已测量但证据不足或被原图结构解释表示有实际测量但不足以支持编辑。")
    if spatial_relations:
        lines.append(
            "- 空间关系为描述性事实，不直接决定标签；legacy 同区支持=false "
            "不等于另一位专家没有响应。")
    pim_check = None
    for token in reversed(measured_tokens):
        if token.get("call_id") == "pim" or token.get("source") == "pim_expert":
            check = token.get("pim_region_check")
            if isinstance(check, dict) and check:
                pim_check = check
                break
    if isinstance(pim_check, dict) and not spatial_relations:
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

    # Compact authoritative measurement snapshot near the end of the context:
    # makes key numbers and called/un-called states easy to cite faithfully
    # without forcing every metric for every sample.
    lines.append("")
    lines.append("【关键测量核对】")
    lines.append("- 以下为结构化测量的精简核对，正文引用数值、指标、专家归属和调用状态时须与此一致：")
    probe_tokens = [
        tok for tok in measured_tokens
        if _label(tok.get("call_id"), tok.get("source")) == "PROBE"]
    trufor_tokens = [
        tok for tok in measured_tokens
        if _label(tok.get("call_id"), tok.get("source")) == "TruFor"]
    pim_tokens = [
        tok for tok in measured_tokens
        if _label(tok.get("call_id"), tok.get("source")) == "PIM"]
    if probe_tokens:
        tok = probe_tokens[0]
        lines.append(
            f"- PROBE：已调用；整图 AI 生成倾向原始分数 {_fmt(tok.get('raw_metric'), 4)}。")
    elif any(tok.get("source") == "probe_dino_expert"
             for tok in failed_tokens):
        lines.append("- PROBE：调用失败，没有有效整图测量结果。")
    elif any(meta["label"] == "PROBE" for meta, _ in not_called):
        lines.append("- PROBE：未调用，没有整图 AI 生成倾向测量结果。")
    else:
        lines.append("- PROBE：未调用，没有整图 AI 生成倾向测量结果。")
    if trufor_tokens:
        tok = trufor_tokens[0]
        raw = tok.get("raw_metric")
        image_band = (trufor_score_band(raw) or "").replace(
            "接近图级判别阈值", "接近中间水平")
        lines.append(
            f"- TruFor：已调用；图级异常原始分数 {_fmt(raw, 4)}"
            f"（{image_band or '图级信号未分档'}，这是图级分数，不是区域响应）。")
        trufor_rows = []
        for key, cand in candidates.items():
            data = _candidate_source_data(cand, "trufor")
            pim_data = _candidate_source_data(cand, "pim")
            if not data and not pim_data:
                continue
            cid = str(cand.get("candidate_id") or key).lower()
            loc = candidate_locations.get(cid) or _natural_location(
                cand.get("bbox_normalized_1000"))
            parts = []
            if data:
                mean = data.get("mean_response")
                rel = data.get("reliability")
                parts.append(
                    f"TruFor 区域平均响应 {_fmt(mean, 3)}"
                    f"（{_natural_band(local_response_band(mean))}），"
                    f"同区可靠性 {_fmt(rel, 3)}（{reliability_band(rel)}）")
            if pim_data:
                pmean = pim_data.get("mean_response")
                parts.append(
                    f"PIM 区域平均响应 {_fmt(pmean, 3)}"
                    f"（{_natural_band(local_response_band(pmean))}；"
                    "无独立可靠性分数）")
            overlap = cand.get("overlap") or {}
            if data and pim_data and isinstance(overlap, dict) and overlap:
                iou = overlap.get("mask_iou")
                iou_txt = f"（重叠度 {_fmt(iou, 3)}）" if isinstance(
                    iou, (int, float)) else ""
                parts.append(f"TruFor 与 PIM 同区实际重叠{iou_txt}")
            elif data and pim_data:
                parts.append("TruFor 与 PIM 未记录实际同区重叠")
            trufor_rows.append(f"{loc}：{'；'.join(parts)}")
        if trufor_rows:
            for row in trufor_rows:
                lines.append(f"- 关键局部区域 {row}。")
        else:
            lines.append("- 关键局部区域：没有返回可列出的局部候选区域。")
    elif any(tok.get("source") == "trufor_expert" for tok in failed_tokens):
        lines.append("- TruFor：调用失败，没有有效局部测量结果。")
    else:
        lines.append("- TruFor：未调用，没有局部编辑测量结果。")
    if pim_tokens:
        tok = pim_tokens[0]
        pim_cand_rows = []
        for key, cand in candidates.items():
            data = _candidate_source_data(cand, "pim")
            if not data:
                continue
            cid = str(cand.get("candidate_id") or key).lower()
            loc = candidate_locations.get(cid) or _natural_location(
                cand.get("bbox_normalized_1000"))
            pim_cand_rows.append(
                f"{loc}：区域平均响应 {_fmt(data.get('mean_response'), 3)}"
                f"（{_natural_band(local_response_band(data.get('mean_response')))}；"
                "无独立可靠性分数）")
        extra = ""
        check = tok.get("pim_region_check") or {}
        req = (check.get("requested_region")
               if isinstance(check, dict) else None)
        if isinstance(req, dict):
            req_loc = candidate_locations.get(
                str(req.get("candidate_id") or "").lower()) or _natural_location(
                req.get("bbox"))
            support = "是" if req.get("same_region_support") else "否"
            extra = (
                f"；复核区域 {req_loc}：平均响应 "
                f"{_fmt(req.get('mean_response'), 3)}，峰值 "
                f"{_fmt(req.get('peak_response'), 3)}，同区支持：{support}")
        pim_text = "- PIM：已调用；无图级分数、无独立可靠性分数"
        if pim_cand_rows:
            pim_text += "；局部响应：" + "；".join(pim_cand_rows)
        pim_text += extra or "。"
        lines.append(pim_text.rstrip("。") + "。")
    elif any(tok.get("source") == "pim_expert" for tok in failed_tokens):
        lines.append("- PIM：调用失败，没有有效局部测量结果。")
    else:
        lines.append("- PIM：未调用，没有局部编辑测量结果。")

    # Label- and measurement-derived writing directives (general logic, no
    # sample-specific hardcoding) placed right before the final checklist.
    lines.append("")
    lines.append("【写作要点】")
    if verdict == "Fake":
        if local == "Tampered":
            if probe_band_key in ("low", "lower"):
                lines.append(
                    "- 总体判断为假，依据是存在局部编辑证据；整图 AI 生成倾向低，"
                    "更接近真实拍摄，底层画面可能来自真实拍摄但局部存在编辑证据；"
                    "不要写成整张图并非真实拍摄或由 AI 生成。")
            elif probe_band_key in ("higher", "high"):
                lines.append(
                    "- 总体判断为假，整图 AI 生成倾向高与局部编辑证据分别支持总体"
                    "判断，整图与局部依据不能互相证明；正文要分别说明这两方面依据，不要"
                    "只写其中一项或写成并非整图由 AI 生成。")
            else:
                lines.append(
                    "- 总体判断为假：根据实际证据分别说明整图 AI 生成倾向和局部编辑"
                    "证据的支持或限制，整图与局部依据不能互相证明。")
        elif local == "Not tampered":
            if probe_band_key in ("higher", "high"):
                lines.append(
                    "- 总体判断为假，主要依据整图 AI 生成倾向高；未发现足以支持局部"
                    "编辑的证据，不要另写存在或可能发生局部修改。")
            else:
                lines.append(
                    "- 总体判断为假，按实际证据说明依据；未发现足以支持局部编辑的"
                    "证据，不要另写存在或可能发生局部修改。")
        elif local == "Uncertain":
            lines.append(
                "- 总体判断为假，主要依据整图 AI 生成倾向高；局部是否存在编辑尚不"
                "确定，不得写成已确认存在局部编辑证据或已排除局部编辑。")
    elif verdict == "Real":
        lines.append(
            "- 总体判断为真实，未发现足够的整图生成或局部编辑证据；保持这一结论，"
            "不要写成整图由 AI 生成或存在局部编辑。")
    elif verdict == "Uncertain":
        probe_note = ("PROBE 未调用，正文如说明总体判断应明确指出未调用 PROBE；"
                      if probe_band_key is None and not probe_measured else "")
        lines.append(
            f"- 总体判断尚不确定，现有证据不足以确定总体真实性；{probe_note}"
            "不要写成确定的真实或假。")
    if local == "Uncertain":
        lines.append(
            "- 局部是否存在编辑尚不确定；说明无法确认的原因（如热点与水印/自然"
            "结构重合、证据不足或缺少同区支持），不得把被解释的热点当作确定支持"
            "编辑的证据。")
    elif local == "Not tampered":
        lines.append(
            "- 局部判断为未发现足以支持局部编辑的证据；不要写成已确认或可能存在"
            "局部编辑；若高响应热点被水印或自然结构解释，应先写其区域平均响应和"
            "同区可靠性（如有）及排除依据。")
    elif local == "Tampered":
        lines.append(
            "- 局部判断为存在局部编辑证据；正文须明确专家证据支持该区域存在局部"
            "编辑，不得写成只是嫌疑或无法确认。")
    if trufor_measured and isinstance(
            trufor_measured[0].get("raw_metric"), (int, float)):
        raw_tf = trufor_measured[0]["raw_metric"]
        img_band_tf = (trufor_score_band(raw_tf) or "").replace(
            "接近图级判别阈值", "接近中间水平")
        if "明显" in img_band_tf or "很强" in img_band_tf:
            lines.append(
                f"- TruFor 图级异常分数为 {_fmt(raw_tf, 4)}（{img_band_tf}）；"
                "正文须写出该图级异常分数并明确标为图级分数，与候选区域平均响应、"
                "同区可靠性分开说明，不能当作区域响应，也不要省略该图级数值。")
    # Exact local candidate measurement reminders (one line, ordered by response).
    cand_reminders = []
    for key, cand in candidates.items():
        data = _candidate_source_data(cand, "trufor")
        pim_data = _candidate_source_data(cand, "pim")
        if not data and not pim_data:
            continue
        cid = str(cand.get("candidate_id") or key).lower()
        loc = candidate_locations.get(cid) or _natural_location(
            cand.get("bbox_normalized_1000"))
        pieces = []
        if data:
            mean = data.get("mean_response")
            rel = data.get("reliability")
            pieces.append(
                f"TruFor 区域平均响应 {_fmt(mean, 3)}、同区可靠性 "
                f"{_fmt(rel, 3)}")
        if pim_data:
            pmean = pim_data.get("mean_response")
            pieces.append(f"PIM 区域平均响应 {_fmt(pmean, 3)}（无独立可靠性分数）")
        overlap = cand.get("overlap") or {}
        if data and pim_data and isinstance(overlap, dict) and overlap:
            iou = overlap.get("mask_iou")
            if isinstance(iou, (int, float)):
                pieces.append(f"两专家同区实际重叠（重叠度 {_fmt(iou, 3)}）")
            else:
                pieces.append("两专家同区实际重叠")
        sort_val = float(data.get("mean_response") or 0) if data else 0.0
        cand_reminders.append((sort_val, loc, "；".join(pieces)))
    if cand_reminders:
        cand_reminders.sort(key=lambda x: x[0], reverse=True)
        reminder_txt = "；".join(
            f"{loc}（{pieces}）" for _, loc, pieces in cand_reminders[:3])
        lines.append(
            "- 关键局部候选测量（引用时必须使用这些具体数字，不要改成范围或"
            f"笼统描述，可择要但不得改变数值或指标）：{reminder_txt}。")

    # Final writing checklist placed at the end of the user context so the
    # generator keeps the label semantics, measurement precedence and
    # evidence boundaries in the foreground.
    lines.append("")
    lines.append("【写作检查】")
    lines.append(
        "- 用自然中文一至两段；总体结论直接写‘真实/假/尚不确定’并说明依据，"
        "不要改写成对整张图是否来自真实拍摄的判断。")
    lines.append(
        "- 正文结论必须与最终判断一致：最终为存在局部编辑证据时，明确说明专家证据"
        "支持该区域存在局部编辑；最终为未发现足以支持局部编辑的证据时，不要另写"
        "可能发生局部修改，只说明现有证据不足；最终为尚不确定时，明确说明目前无法"
        "确认局部编辑及原因，不得写成已确认存在局部编辑证据或把被排除热点当作确定"
        "支持编辑的证据。")
    spatial_check_clause = (
        "提到两专家同区/包含/部分重合关系时按实际响应掩码的空间关系复述覆盖"
        "比例与区域响应，区分空间包含和已合并为同一局部区域；"
        if spatial_relations else
        "提到两专家同区响应时写明 TruFor 与 PIM 是否在该区域实际重叠；")
    lines.append(
        "- 凡提到局部高响应或热点（包括被水印或自然结构排除的热点），写出位置、"
        "区域平均响应和同区可靠性数字（记录提供时）及支持或排除依据，优先使用"
        "【关键测量核对】中的具体数字，不要只用范围（如0.75以上）或‘中等’等"
        "笼统说法代替关键候选的具体测量；" + spatial_check_clause +
        "TruFor 图级异常分数与区域平均响应、同区可靠性分开"
        "说明，图级分数有解释价值时写出其数字并标明是图级异常分数；PIM 没有独立"
        "可靠性分数。")
    lines.append(
        "- 不写未经证实的具体操作或生成过程（不要写添加、替换、微调、重绘、拼接、"
        "合成、后期处理，也不要写添加水印），描述视觉不协调时写‘与原图内容、"
        "纹理或光影不一致’；不猜测水印或自然元素的加入方式。")
    lines.append(
        "- 未调用专家时按调查记录说明理由（无记录不编造），并区分未调用、调用失败、"
        "已测量但证据不足；不输出内部编号、坐标、字段名或协议标签。")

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
        **({"spatial_relation_count": len(spatial_relations)}
           if spatial_relations else {}),
        "served_count": len(served_by_source),
    }
