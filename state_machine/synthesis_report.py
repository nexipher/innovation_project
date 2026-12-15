"""Independent post-verdict synthesis input builder for deep review.

The investigation stage ends when the final verdict has passed its checks and
is frozen.  This module builds the sparse, final-effective context used by the
separate multimodal synthesis call: frozen verdict/reasoning/report, regional
ownership, real expert measurements/visuals and recorded limitations.  It
never reads ground truth or sample/file names into model-facing text and never
replays the historical conversation, old verdicts or controller corrections.
"""

from __future__ import annotations

import copy
import json
from collections import OrderedDict
from typing import Dict, List, Optional

from state_machine.candidate_policy import candidate_strength_assessment
from state_machine.evidence_tokenizer import (
    EvidenceTokenizer,
    local_response_band,
    position_hint,
    reliability_band,
    trufor_score_band,
)
from utils.parser import Parser

SYNTHESIS_SCHEMA = "independent_synthesis/1"
SYNTHESIS_MAX_NEW_TOKENS = 1024

_TOOL_LABELS = {
    "probe": "PROBE",
    "trufor": "TruFor",
    "pim": "PIM",
}
_SOURCE_LABELS = {
    "probe_dino_expert": "PROBE",
    "trufor_expert": "TruFor",
    "pim_expert": "PIM",
}
_CAPABILITY_LABELS = {
    "whole_image_origin": "整图来源检测",
    "local_manipulation": "局部编辑检测",
}
_UNUSED_CUES = (
    "未调用", "没有调用", "未测", "没有测量", "跳过", "无需", "不需要",
    "省略", "足以", "足够", "不调用", "未使用", "not called", "did not call",
    "skipped", "unused", "without", "unnecessary",
)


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


def _fmt(value, digits: int = 4) -> str:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (int, float)):
        return f"{float(value):.{digits}f}"
    return "不可用" if value is None else str(value)


def _fmt_bool(value) -> str:
    return "是" if bool(value) else "否"


def _fmt_bbox(value) -> str:
    if isinstance(value, (list, tuple)) and len(value) == 4:
        return "[" + ", ".join(str(int(v)) if isinstance(v, (int, float))
                               and float(v).is_integer()
                               else str(v) for v in value) + "]"
    return "不可用"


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


def _collect_candidates(evidence_chain: List[dict]) -> "OrderedDict[str, dict]":
    by_id: "OrderedDict[str, dict]" = OrderedDict()
    for token in evidence_chain or []:
        for cand in token.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            cid = cand.get("candidate_id")
            key = str(cid) if cid else json.dumps(
                cand.get("bbox_normalized_1000"), ensure_ascii=False)
            if key in by_id:
                by_id[key] = cand
            else:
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


def _format_candidate(cand: dict, ref: str,
                      candidate_id_to_ref: Dict[str, str]) -> List[str]:
    sources = [str(item) for item in (cand.get("sources") or [])]
    lines = []
    area = cand.get("area_fraction")
    area_text = f"{float(area) * 100:.2f}%" if isinstance(area, (int, float)) else "未知"
    lines.append(
        f"- {ref}：bbox {_fmt_bbox(cand.get('bbox_normalized_1000'))}，"
        f"面积占比 {area_text}，来源：{'、'.join(_label(s, s) for s in sources) or '未知'}")
    assessment = candidate_strength_assessment(cand)
    per_assess = assessment.get("per_source") or {}
    for source_name in sources:
        label = _source_label(source_name, source_name)
        data = _candidate_source_data(cand, source_name)
        mean = data.get("mean_response")
        bbox = data.get("bbox_normalized_1000")
        resp_band = local_response_band(mean)
        parts = [
            f"  * {label} 自有区域：bbox {_fmt_bbox(bbox)}，"
            f"平均响应 {_fmt(mean)}（{resp_band or '不可用'}）"
        ]
        if source_name == "trufor":
            rel = data.get("reliability")
            rel_band = reliability_band(rel)
            parts.append(
                f"，同区可靠性 {_fmt(rel)}（{rel_band or '不可用'}）")
        elif source_name == "pim":
            parts.append("，无独立可靠性图")
            pos = position_hint(bbox) if isinstance(bbox, list) else None
            if pos:
                parts.append(f"，位置提示 {pos}")
        info = per_assess.get(source_name) or {}
        if info:
            parts.append(
                f"，强候选={_fmt_bool(info.get('strong_candidate'))}，"
                f"强度依据：{info.get('strength_basis') or '未提供'}")
        lines.append("".join(parts))
    overlap = cand.get("overlap")
    if isinstance(overlap, dict):
        lines.append(
            "  * 双专家同区重叠：bbox "
            f"{_fmt_bbox(overlap.get('bbox_normalized_1000'))}，"
            f"mask_iou={_fmt(overlap.get('mask_iou'))}，"
            f"占 TruFor 响应 {_fmt(overlap.get('overlap_fraction_of_trufor'))}、"
            f"占 PIM 响应 {_fmt(overlap.get('overlap_fraction_of_pim'))}，"
            f"重叠区 TruFor 平均可靠性 {_fmt(overlap.get('trufor_reliability_mean'))}"
            "。")
    elif len(sources) > 1:
        lines.append("  * 该候选两来源没有记录实际热区重叠；不得写成同区互证。")
    return lines


def _format_pim_region_check(check: dict,
                             candidate_id_to_ref: Dict[str, str]) -> List[str]:
    if not isinstance(check, dict) or not check:
        return []
    lines = ["- PIM 请求区域检查（来自真实响应图，不新增专家调用）："]
    req = check.get("requested_region")
    if isinstance(req, dict):
        ref = candidate_id_to_ref.get(str(req.get("candidate_id")))
        prefix = f"请求区域（匹配 {ref}）" if ref else "请求区域"
        lines.append(
            f"  * {prefix} bbox {_fmt_bbox(req.get('bbox'))}："
            f"平均响应 {_fmt(req.get('mean_response'))}，"
            f"峰值 {_fmt(req.get('peak_response'))}，"
            f"高响应占比 {_fmt(req.get('high_response_fraction'))}"
            f"（{req.get('high_response_pixels')} px），"
            f"同区支持={_fmt_bool(req.get('same_region_support'))}"
            f"（{req.get('same_region_support_basis') or '无依据说明'}）。")
    else:
        lines.append("  * 本次 PIM 未指定请求区域，不虚构请求区域。")
    priors = check.get("prior_candidate_regions") or []
    if priors:
        for item in priors:
            ref = candidate_id_to_ref.get(str(item.get("candidate_id")))
            lines.append(
                f"  * 此前已投递 TruFor 候选区域"
                f"{('（' + ref + '）') if ref else ''} "
                f"bbox {_fmt_bbox(item.get('bbox'))}："
                f"平均响应 {_fmt(item.get('mean_response'))}，"
                f"峰值 {_fmt(item.get('peak_response'))}，"
                f"高响应占比 {_fmt(item.get('high_response_fraction'))}，"
                f"同区支持={_fmt_bool(item.get('same_region_support'))}"
                f"（{item.get('same_region_support_basis') or '无依据说明'}）。")
    indep = check.get("independent_candidate_details") or []
    if indep:
        for item in indep:
            ref = candidate_id_to_ref.get(str(item.get("candidate_id")))
            lines.append(
                f"  * PIM 在其他区域的独立候选"
                f"{('（' + ref + '）') if ref else ''} "
                f"bbox {_fmt_bbox(item.get('bbox'))}，"
                f"平均响应 {_fmt(item.get('mean_response'))}"
                f"（{item.get('response_band') or local_response_band(item.get('mean_response')) or '不可用'}）；"
                "它与请求区域不同区，不能写成同区相互印证。")
    elif check.get("independent_candidates") is not None:
        lines.append("  * PIM 没有在其他位置形成独立候选。")
    actual = check.get("actual_high_response") or {}
    if isinstance(actual, dict) and actual:
        lines.append(
            "  * PIM 全图实际高响应："
            f"has_high_response={_fmt_bool(actual.get('has_high_response'))}，"
            f"bbox {_fmt_bbox(actual.get('bbox_normalized_1000'))}，"
            f"峰值 {_fmt(actual.get('peak_response'))}，"
            f"高响应像素 {actual.get('high_response_pixels_global')}。")
    return lines


def _panel_role_and_caption(visible_path: Optional[str],
                            source: Optional[str],
                            ref: str,
                            label: str) -> tuple:
    name = str(visible_path or "").replace("\\", "/").rsplit("/", 1)[-1].lower()
    if "original_crop" in name:
        panels = ("响应图" if source == "pim_expert"
                  else "异常图/可靠性图")
        return ("original_crop",
                f"{ref} · {label} 局部原始图（与同证据{panels}显示同一内容区域）")
    if "anomaly_map" in name:
        colour = ("蓝=低响应，红=高响应" if source != "trufor"
                  else "蓝=低异常响应，红=高异常响应")
        return ("anomaly_map", f"{ref} · {label} 异常/响应图（{colour}）")
    if "reliability_map" in name or "confidence_map" in name:
        return ("reliability_map",
                f"{ref} · {label} 可靠性图（蓝=低可靠性，红=高可靠性）")
    if name.startswith("region") or "region." in name:
        return ("diagnostic_region", f"{ref} · {label} 输入区域/整图诊断图")
    return ("expert_artifact", f"{ref} · {label} 专家图像（{name or 'artifact'}）")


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

    reasoning = Parser.parse_reasoning(final_output) or ""
    report = str(final_verdict.get("report") or "")
    suspicious_raw = final_verdict.get("suspicious_regions")
    suspicious = copy.deepcopy(suspicious_raw if isinstance(suspicious_raw, list) else [])
    frozen_fields = {
        "verdict": final_verdict.get("verdict"),
        "local_manipulation": final_verdict.get("local_manipulation"),
        "certainty": final_verdict.get("certainty"),
        "report": report,
        "reasoning": reasoning,
        "suspicious_regions": suspicious,
        "verdict_status": final_verdict.get("verdict_status"),
        "whole_image_generation": final_verdict.get("whole_image_generation"),
    }

    # Tool/source identity for this session.
    served_by_source: Dict[str, dict] = {}
    for item in served_tools or []:
        if not isinstance(item, dict):
            continue
        source = item.get("source")
        if not source:
            continue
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

    # Stable, model-facing evidence references (internal evidence_id stays in
    # the audit mapping, never in model text).
    ref_map: Dict[str, dict] = {}
    refs_in_order: List[dict] = []
    for token in measured_tokens:
        eid = token.get("evidence_id")
        if not eid or eid in ref_map:
            continue
        ref = f"证据{len(refs_in_order) + 1}"
        source = token.get("source")
        tool_id = token.get("call_id") or served_by_source.get(source, {}).get("tool") or source
        label = _label(tool_id, source)
        entry = {
            "ref": ref,
            "evidence_id": eid,
            "source": source,
            "tool": tool_id,
            "label": label,
            "visible_paths": [],
        }
        # Populate anonymous visible paths from the delivery mapping.
        for item in token.get("artifact_display_map") or []:
            if isinstance(item, dict) and item.get("visible"):
                entry["visible_paths"].append(item.get("visible"))
        ref_map[eid] = entry
        refs_in_order.append(entry)

    candidates = _collect_candidates(evidence_chain)
    candidate_id_to_ref: Dict[str, str] = {}
    for index, (key, cand) in enumerate(candidates.items(), 1):
        ref = f"局部候选{index}"
        cid = cand.get("candidate_id") or key
        candidate_id_to_ref[str(cid)] = ref
        candidate_id_to_ref[str(key)] = ref

    # Images: original first, then each valid measured expert's delivered images.
    image_specs: List[dict] = [{
        "actual_path": image_path,
        "visible_path": "original_image",
        "role": "original",
        "caption": "原始待检图像",
        "evidence_id": None,
        "source": None,
    }]
    for token in measured_tokens:
        eid = token.get("evidence_id")
        info = ref_map.get(eid)
        if info is None:
            continue
        source = token.get("source")
        label = info["label"]
        ref = info["ref"]
        for item in token.get("artifact_display_map") or []:
            if not isinstance(item, dict) or not item.get("actual"):
                continue
            visible = item.get("visible")
            role, caption = _panel_role_and_caption(visible, source, ref, label)
            image_specs.append({
                "actual_path": item.get("actual"),
                "visible_path": visible,
                "role": role,
                "caption": caption,
                "evidence_id": eid,
                "source": source,
            })

    lines: List[str] = []
    lines.append("## 冻结的最终裁决（只解释，不重新裁决）")
    lines.append(f"- verdict：{frozen_fields['verdict']}")
    lines.append(f"- local_manipulation：{frozen_fields['local_manipulation']}")
    lines.append(
        f"- certainty：{'null' if frozen_fields['certainty'] is None else frozen_fields['certainty']}")
    lines.append(f"- 最终 report：{report or '（空）'}")
    lines.append(f"- 最终 reasoning：{reasoning or '（未提供）'}")

    lines.append("\n## suspicious_regions（原因、bbox 与证据归属）")
    if suspicious:
        for idx, region in enumerate(suspicious, 1):
            if not isinstance(region, dict):
                lines.append(f"- 区域{idx}：{region}")
                continue
            bbox = _fmt_bbox(region.get("bbox"))
            reason = region.get("reason") or region.get("description") or "（未提供）"
            evidence_ids = region.get("evidence") or []
            owners = []
            for eid in evidence_ids:
                info = ref_map.get(str(eid))
                if not info:
                    owners.append("未在已测证据中找到归属")
                    continue
                owner = f"{info['ref']}（{info['label']}）"
                cand_refs = []
                matched_refs = []
                for cand_key, cand in candidates.items():
                    cid = str(cand.get("candidate_id") or cand_key)
                    c_ref = candidate_id_to_ref.get(cid)
                    if not c_ref or c_ref in cand_refs:
                        continue
                    per = cand.get("per_source") if isinstance(cand.get("per_source"), dict) else {}
                    owned = any(isinstance(v, dict) and v.get("evidence_id") == eid
                                for v in per.values())
                    if not owned:
                        owned = any(isinstance(v, dict) and v.get("evidence_id") == eid
                                    for v in (cand.get("aligned_evidence") or []))
                    if not owned:
                        continue
                    cand_refs.append(c_ref)
                    owned_boxes = [
                        v.get("bbox_normalized_1000") for v in per.values()
                        if isinstance(v, dict) and v.get("evidence_id") == eid]
                    if any(_bbox_iou(region.get("bbox"), box) >= 0.20
                           for box in owned_boxes):
                        matched_refs.append(c_ref)
                shown_refs = matched_refs or cand_refs
                if shown_refs:
                    owner += f"，对应{'、'.join(shown_refs)}"
                owners.append(owner)
            scope = region.get("scope")
            lines.append(
                f"- 区域{idx}：bbox {bbox}；reason：{reason}；"
                f"证据归属：{'；'.join(owners) if owners else '未列出'}；"
                f"scope：{scope if scope else '未标明'}")
    else:
        lines.append("- 无 suspicious_regions（模型未登记局部疑点）。")

    # Tool status.
    lines.append("\n## 工具调用与专家状态")
    measured_labels = []
    measured_evidence_refs = {}
    for token in measured_tokens:
        eid = token.get("evidence_id")
        info = ref_map.get(eid)
        source = token.get("source")
        label = info["label"] if info else _label(
            token.get("call_id"), source)
        measured_evidence_refs.setdefault(source, info["ref"] if info else "已测量")
        measured_labels.append(f"{label}（{measured_evidence_refs[source]}）")
    failed_parts = []
    for token in failed_tokens:
        source = token.get("source")
        label = _label(token.get("call_id"), source)
        reason = token.get("reason") or token.get("error") or "执行失败，无有效数值"
        failed_parts.append(f"{label}（{reason}）")
    for source in sorted(failed_sources):
        if not any(tok.get("source") == source for tok in failed_tokens):
            label = _label(served_by_source.get(source, {}).get("tool"), source)
            failed_parts.append(f"{label}（执行失败，无有效数值）")
    not_called = []
    for source, meta in served_by_source.items():
        if source in measured_sources or any(
                tok.get("source") == source for tok in measured_tokens):
            continue
        if source in failed_sources or any(
                tok.get("source") == source for tok in failed_tokens):
            continue
        reason = _unused_reason(meta["label"], meta["tool"], source,
                                reasoning, report)
        not_called.append((meta, reason))
    lines.append(f"- 已测量/实际调用：{'、'.join(measured_labels) or '无'}")
    lines.append(f"- 执行失败：{'；'.join(failed_parts) or '无'}")
    if not_called:
        lines.append("- 未调用：" + "、".join(meta["label"] for meta, _ in not_called))
        for meta, reason in not_called:
            lines.append(
                f"  * {meta['label']} 未调用原因（仅依据调查阶段最终 reasoning/report）："
                f"{reason if reason else '最终 reasoning/report 未单独说明（不得编造原因）'}")
    else:
        lines.append("- 未调用：无")

    # Per-evidence real measurements.
    lines.append("\n## 真实专家测量与图像证据说明")
    for token in measured_tokens:
        eid = token.get("evidence_id")
        info = ref_map.get(eid)
        if not info:
            continue
        source = token.get("source")
        label = info["label"]
        ref = info["ref"]
        capability = token.get("capability") or served_by_source.get(
            source, {}).get("capability")
        cap_cn = _CAPABILITY_LABELS.get(capability, capability or "专家证据")
        lines.append(f"### {ref}：{label}（{cap_cn}）")
        try:
            visible = EvidenceTokenizer.model_visible(token, request_mode="deep")
        except Exception:
            visible = {}
        score = visible.get("score") or {}
        raw = score.get("value", token.get("raw_metric"))
        threshold = score.get("threshold", token.get("threshold"))
        calibrated = score.get("is_calibrated_probability")
        band = score.get("raw_band")
        if capability == "whole_image_origin" or label == "PROBE":
            lines.append(f"- 测量名称：{token.get('evidence_name') or score.get('name')}")
            lines.append(
                f"- 原始分数：{_fmt(raw)}（范围 [0, 1]）；阈值 {_fmt(threshold)}；"
                f"是否校准概率：{_fmt_bool(calibrated) if calibrated is not None else '否'}"
                "（原始判别器输出不是概率，不得写成本地校准概率）。")
            if isinstance(band, dict):
                lines.append(
                    f"- 原始分档：{band.get('label')} {band.get('range')}；"
                    f"{band.get('note') or ''}")
            if score.get("direction_for_this_value"):
                lines.append(
                    f"- 分数方向读数：{score.get('direction_for_this_value')}")
            if token.get("phenomenon"):
                lines.append(f"- 测量与预处理含义：{token.get('phenomenon')}")
            if token.get("reasoning"):
                lines.append(f"- 方法说明：{token.get('reasoning')}")
            if token.get("counter_explanation"):
                lines.append(f"- 局限/反解释：{token.get('counter_explanation')}")
            lines.append(
                "- 语义提示：PROBE 只回答整图来源/生成嫌疑，不判断局部编辑；"
                "低分不单独确立总体 Real，也不排除局部编辑，高档可支持总体 Fake。")
        elif source in ("trufor_expert", "trufor") or label == "TruFor":
            image_band = trufor_score_band(raw)
            lines.append(
                f"- 图级异常原始分数：{_fmt(raw)}"
                f"（{image_band or '不可用'}）；阈值 {_fmt(threshold)}；"
                f"是否校准概率：{_fmt_bool(calibrated) if calibrated is not None else '否'}"
                "。图级分数低不否定强局部候选。")
            if isinstance(band, dict):
                lines.append(
                    f"- 图级原始分档：{band.get('label')} {band.get('range')}；"
                    f"{band.get('note') or ''}")
            if token.get("phenomenon"):
                lines.append(f"- 测量含义：{token.get('phenomenon')}")
            stats = token.get("map_stats") or {}
            if isinstance(stats, dict) and stats:
                lines.append(
                    "- 异常/可靠性图统计："
                    f"anomaly_peak={_fmt(stats.get('anomaly_peak'))}，"
                    f"peak位置={stats.get('anomaly_peak_normalized_1000')}，"
                    f"high_response_fraction={_fmt(stats.get('high_response_fraction'))}，"
                    f"confidence_mean={_fmt(stats.get('confidence_mean'))}，"
                    f"low_confidence_fraction={_fmt(stats.get('low_confidence_fraction'))}。")
            layout = token.get("model_image_layout") or {}
            if layout:
                parts = []
                for key in ("original_crop", "anomaly_map", "confidence_map"):
                    if key in layout and isinstance(layout[key], dict):
                        item = layout[key]
                        region = item.get("region_normalized_1000")
                        parts.append(
                            f"{item.get('title') or key}"
                            f"（同一内容区域 {_fmt_bbox(region)}）")
                if parts:
                    lines.append("- 随附图像面板：" + "；".join(parts) + "。")
            if token.get("counter_explanation"):
                lines.append(f"- 局限/反解释：{token.get('counter_explanation')}")
        else:
            # PIM (or another map-only local tool).
            if token.get("score_available") is False or label == "PIM":
                lines.append(
                    "- 无图级分数、无独立可靠性图；仅返回局部异常响应图与高响应区域。")
            else:
                lines.append(
                    f"- 原始测量值：{_fmt(raw)}；阈值 {_fmt(threshold)}；"
                    f"是否校准概率：{_fmt_bool(calibrated) if calibrated is not None else '否'}。")
            if token.get("phenomenon"):
                lines.append(f"- 测量含义：{token.get('phenomenon')}")
            stats = token.get("map_stats") or {}
            if isinstance(stats, dict) and stats:
                lines.append(
                    "- 响应图统计："
                    f"anomaly_peak={_fmt(stats.get('anomaly_peak'))}，"
                    f"peak位置={stats.get('anomaly_peak_normalized_1000')}，"
                    f"high_response_fraction={_fmt(stats.get('high_response_fraction'))}。")
            if token.get("high_response_bbox_1000"):
                lines.append(
                    "- 实际高响应 bbox："
                    f"{_fmt_bbox(token.get('high_response_bbox_1000'))}。")
            if token.get("counter_explanation"):
                lines.append(f"- 局限/反解释：{token.get('counter_explanation')}")
            lines.append(
                "- 语义提示：PIM 高响应不等同于高可靠性；需结合响应位置、"
                "空间分布、原图内容和同区证据评价；响应图蓝低红高。")

    # Consolidated local candidate summary.
    lines.append("\n## 局部候选区域汇总（最终归并）")
    if candidates:
        for key, cand in candidates.items():
            cid = str(cand.get("candidate_id") or key)
            ref = candidate_id_to_ref.get(cid, cid)
            lines.extend(_format_candidate(cand, ref, candidate_id_to_ref))
        lines.append(
            "- 使用说明：按专家自有区域分别读取响应/可靠性与强度分档；"
            "不同候选区域分别评价，只有实际热区重叠且同区响应才可写为同区相互印证；"
            "候选区域编号不要出现在面向用户的正文中。")
    else:
        lines.append("- 无已投递局部候选区域。")

    # PIM requested-region check, kept apart from generic candidate list.
    pim_lines: List[str] = []
    for token in reversed(measured_tokens):
        if token.get("call_id") == "pim" or token.get("source") == "pim_expert":
            check = token.get("pim_region_check")
            if isinstance(check, dict) and check:
                pim_lines = _format_pim_region_check(check, candidate_id_to_ref)
                break
    if pim_lines:
        lines.append("\n## PIM 请求区域与同区支持")
        lines.extend(pim_lines)

    # Key disagreements / unresolved doubts / investigation limits.
    lines.append("\n## 关键分歧、未决疑点与调查限制")
    if halting_reason:
        lines.append(f"- 调查终止原因：{halting_reason}")
    if not_called:
        lines.append(
            "- 未调用专家：" + "、".join(meta["label"] for meta, _ in not_called)
            + "（原因仅依据最终 reasoning/report，不补充未记录理由）。")
    if failed_parts:
        lines.append("- 执行失败/缺失测量：" + "；".join(failed_parts))
    unresolved = []
    for issue in final_verdict.get("joint_verdict_issues") or []:
        unresolved.append(str(issue))
    for item in final_verdict.get("last_check_unresolved") or []:
        if isinstance(item, dict):
            unresolved.append(
                f"{item.get('code') or 'last_check'}: {item.get('message') or item.get('reason')}")
        else:
            unresolved.append(str(item))
    if final_verdict.get("verdict_validation_failed"):
        unresolved.append("最终标签一致性校验失败（verdict_validation_failed）")
    ev_check = final_verdict.get("evidence_check") or {}
    if isinstance(ev_check, dict) and ev_check.get("status") == "failed":
        unresolved.append(
            "最终证据引用校验失败"
            + (f"（{ev_check.get('correction_incomplete')}）"
               if ev_check.get("correction_incomplete") else ""))
    cov = final_verdict.get("coverage_check") or {}
    if isinstance(cov, dict):
        for issue in cov.get("remaining_issues") or []:
            if isinstance(issue, dict):
                unresolved.append(
                    f"coverage: {issue.get('code') or 'issue'}: "
                    f"{issue.get('message') or ''}".strip())
    if unresolved:
        for item in unresolved:
            lines.append(f"- 未决/限制记录：{item}")
    else:
        lines.append("- 最终记录未附加未解决的校验问题。")
    if frozen_fields["certainty"] in ("Medium", "Low", None):
        lines.append(
            f"- 冻结 certainty={frozen_fields['certainty']}，结论确定性有限，"
            "需在综合说明中如实写明剩余不确定性。")

    # Factual local-expert relation notes (no new measurement or conclusion).
    if pim_lines:
        req_line = next((line for line in pim_lines
                         if line.strip().startswith("* 请求区域")), "")
        if req_line:
            if "同区支持=是" in req_line:
                lines.append(
                    "- 局部专家关系事实：PIM 在请求区域有记录的同区支持；"
                    "仍应与 TruFor 同区可靠性、原图内容分别核对。")
            elif "同区支持=否" in req_line:
                lines.append(
                    "- 局部专家关系事实：PIM 未在原请求区域形成同区支持；"
                    "这仅表示缺少第二位局部专家的同区支持，不直接否定 TruFor 的独立证据。")
        if any("PIM 在其他区域的独立候选" in line for line in pim_lines):
            lines.append(
                "- 局部专家关系事实：PIM 在其他位置存在独立响应候选；"
                "必须与请求区域分别评价，不能写成同区共同支持。")
    if any(ref["label"] == "TruFor" for ref in refs_in_order) and not any(
            ref["label"] == "PIM" for ref in refs_in_order):
        lines.append(
            "- 局部专家关系事实：仅 TruFor 提供了有效局部测量，PIM 未调用或其结果不可用；"
            "不得虚构第二位专家的同区确认。")

    context_text = "\n".join(lines).strip() + "\n"
    # Lazy import avoids the message_builder -> state_machine package ->
    # controller -> synthesis_report import cycle at module load time.
    from mllm.message_builder import (
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        build_independent_synthesis_messages,
    )
    messages, attached_images = build_independent_synthesis_messages(
        context_text, image_specs, system_prompt=INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT)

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
                "ref": candidate_id_to_ref[str(cand.get("candidate_id") or key)],
                "candidate_id": cand.get("candidate_id"),
                "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
                "sources": list(cand.get("sources") or []),
            }
            for key, cand in candidates.items()
        ],
    }
    return {
        "system_prompt": INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        "context_text": context_text,
        "messages": messages,
        "attached_images": attached_images,
        "mapping": mapping,
        "frozen_fields": frozen_fields,
        "candidate_count": len(candidates),
        "served_count": len(served_by_source),
    }
