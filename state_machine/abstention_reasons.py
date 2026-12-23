"""Structured abstention-reason audit (§14.145).

Labels stay exactly where they were (``verdict`` / ``local_manipulation``).
This module writes a *separate* classification beside them, for recording and
audit only:

* the final labels are not changed;
* objective execution reasons come from the controller's investigation-state
  and termination records;
* semantic reasons are audited from the model's actual final reasoning/report;
  they are never inferred from hidden intent or from detector values alone;
* when no cue is observable the reason is recorded as ``other`` rather than
  guessing.
"""
from __future__ import annotations

import copy
import hashlib
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

SCHEMA = "abstention_reasons/1"

REASON_DESCRIPTIONS = {
    "unmeasured": "尚未获得必要测量",
    "measurement_failure": "必要工具执行失败",
    "tool_unavailable": "没有适用的可用工具",
    "low_reliability": "已有测量，但证据可靠性不足",
    "conflicting_evidence": "有效证据之间存在实质性冲突",
    "ambiguous_response": "异常区域性质无法明确",
    "insufficient_coverage": "具体疑点未得到有效覆盖",
    "budget_exhausted": "调查或生成预算耗尽",
    "format_failure": "未能生成有效裁决",
    "other": "其他或现有记录无法确定的原因",
}
REASON_CODES = tuple(REASON_DESCRIPTIONS)

# §14.170 upper-level causes (in addition to the ten inherited reason codes).
UPPER_CATEGORY_DESCRIPTIONS = {
    "unfinished_investigation": "未完成调查：必要测量尚未完成，或仍存在可能改变结论的未覆盖疑点",
    "insufficient_evidence": "证据不足：已有相关测量，但证据强度、可靠性或可解释性不足以支持确定判断",
    "conflicting_evidence": "证据冲突：不同证据之间存在具体且尚未解决的矛盾",
    "system_execution_failure": "系统执行失败：工具、格式、预算或最终校验问题导致无法形成有效裁决",
    "unknown": "无法确定：现有记录不足以可靠归因",
}
UPPER_CATEGORY_CODES = tuple(UPPER_CATEGORY_DESCRIPTIONS)

# §14.188: stable cause groups reuse the existing reason codes (no duplicate
# codes) so audit tables can separate the seven causal situations directly.
CAUSE_GROUP_DESCRIPTIONS = {
    "measurement_not_done": "必要测量尚未完成",
    "tool_failure_or_unavailable": "工具执行失败或不可用",
    "budget_exhausted": "调查/生成预算耗尽",
    "insufficient_evidence_after_measurement": "已有有效测量但证据不足",
    "unresolved_multi_expert_conflict": "多专家证据冲突未解决",
    "ambiguous_region_response": "异常区域性质无法明确",
    "format_protocol_validation_failure": "格式/协议/校验失败导致无有效裁决",
    "other_unknown": "其他或现有记录无法确定",
}
CAUSE_GROUP_CODES = tuple(CAUSE_GROUP_DESCRIPTIONS)
REASON_CAUSE_GROUP = {
    "unmeasured": "measurement_not_done",
    "insufficient_coverage": "measurement_not_done",
    "measurement_failure": "tool_failure_or_unavailable",
    "tool_unavailable": "tool_failure_or_unavailable",
    "budget_exhausted": "budget_exhausted",
    "low_reliability": "insufficient_evidence_after_measurement",
    "conflicting_evidence": "unresolved_multi_expert_conflict",
    "ambiguous_response": "ambiguous_region_response",
    "format_failure": "format_protocol_validation_failure",
    "other": "other_unknown",
}

# Additional fine-grained sub-reasons (§14.170).  They are audit labels only
# and never replace or edit the ten inherited reason codes.
SUBREASON_DESCRIPTIONS = {
    "trufor_pim_conflict": "TruFor 与 PIM 之间的证据冲突",
    "probe_visual_conflict": "PROBE 与视觉观察之间的冲突",
    "local_expert_visual_conflict": "局部专家与视觉观察之间的冲突",
    "expert_region_vs_suspected_region_mismatch": "专家响应区域与模型疑点区域不一致",
    "high_response_low_reliability": "专家高响应但可靠性不足",
    "low_response_observed": "专家低响应（与低可靠性区分；不据此单独推断弃权动机）",
    "strong_reliable_evidence_unadopted_visual_only": "专家证据强且可靠，但模型仅因肉眼/视觉未发现异常而弃权",
    "measured_but_ambiguous_nature": "已有充分测量但模型仍无法解释异常性质",
    "unknown": "现有记录无法可靠归因",
}
SUBREASON_CODES = tuple(SUBREASON_DESCRIPTIONS)

# Selection order for the single primary reason.  A full list of all detected
# reasons is always retained; this order only picks the headline.
ACTIVE_PRIMARY_PRIORITY = (
    "unmeasured",
    "measurement_failure",
    "tool_unavailable",
    "low_reliability",
    "conflicting_evidence",
    "ambiguous_response",
    "insufficient_coverage",
    "budget_exhausted",
    "format_failure",
    "other",
)

_SENTENCE_SPLIT = re.compile(r"[。！？!?；;\n]+")

_LOW_RELIABILITY_RE = re.compile(
    r"(?:可靠(?:性)?(?:为|是)?(?:极?低|偏低|较低|低|不足|不够|中等|不高|"
    r"未达(?:到)?(?:强档|强候选|标准)?|较差|差|明显不足)|"
    r"(?:同区)?可靠性.{0,4}(?:低|偏低|较低|中等|不足|不够|未达)|低可靠(?:性)?|"
    r"reliability.{0,12}(?:low|insufficient|medium|poor)|low[ -]reliability)",
    re.I,
)
_CONFLICT_RE = re.compile(
    r"(?:证据(?:之间)?(?:存在)?冲突|相互冲突|彼此矛盾|矛盾|分歧|"
    r"不一致|相互矛盾|conflict|contradict)", re.I)
_CONFLICT_NEGATION_RE = re.compile(
    r"(?:无|没有|不存在|未见|未发现|无明显|无显著|无实质|并不|不)(?:明显|实质|有效|直接)?"
    r"(?:证据)?(?:冲突|矛盾)|不冲突|不矛盾|(?<!不)一致(?:性)?|相符|吻合", re.I)
_AMBIGUOUS_RE = re.compile(
    r"(?:性质(?:不明确|不明|未明|无法明确|难以明确|无法确定|难以确定)|"
    r"(?:异常|可疑|高响应)(?:区域|响应|热区)?.{0,12}(?:性质|来源|含义)"
    r".{0,12}(?:不明确|不明|未明|无法|难以|不确定)|"
    r"无法(?:判断|确定|确认|明确).{0,16}(?:异常|可疑|高响应)?(?:区域)?"
    r"(?:的)?(?:性质|来源|含义)|"
    r"(?:是|属于)?自然(?:结构|纹理|现象)?(?:还是|或)(?:编辑|篡改|生成)"
    r".{0,12}(?:无法|难以|不确定)|"
    r"无具体(?:同区)?(?:结构|物体|边界|文字|水印|非目标结构).{0,16}(?:能|可)?(?:解释|说明)|"
    r"(?:缺乏|缺少|未发现|没有).{0,12}(?:具体|可见)?结构.{0,12}(?:解释|说明)|"
    r"无法(?:被)?(?:原图内容)?(?:合理)?解释(?:该|此)?(?:响应|热区|异常|区域)?|"
    r"无法解释该(?:响应|热区|异常|区域)|"
    r"(?:无法|难以)(?:确认|判断|确定).{0,16}(?:是否存在)?(?:局部)?(?:编辑|篡改|该响应是否|异常)|"
    r"(?:响应|热区|异常).{0,16}(?:是否由|由).{0,8}(?:局部)?(?:编辑|篡改).{0,8}(?:引起|导致).{0,8}(?:无法|难以|不确定)|"
    r"ambiguous)", re.I)
_COVERAGE_RE = re.compile(
    r"(?:覆盖不足|覆盖不完整|覆盖不全|未覆盖|没有被覆盖|未被.{0,8}覆盖|"
    r"缺乏.{0,8}覆盖|未得到有效覆盖|没有得到.{0,8}覆盖|"
    r"(?:具体|该|此|该处|该区域).{0,12}(?:疑点|区域|位置|热区)"
    r".{0,12}(?:未|没有|未被).{0,8}(?:覆盖|测量|检查|确认)|"
    r"未在.{0,24}区域.{0,12}提供佐证|未提供同区(?:佐证|复核|支持)|"
    r"PIM.{0,16}(?:未|没有).{0,12}(?:覆盖|测量|提供)|"
    r"局部工具.{0,12}(?:未测量|未覆盖)|"
    r"coverage.{0,10}(?:insufficient|incomplete|missing|gap))", re.I)
_FAILURE_MENTION_RE = re.compile(
    r"(?:执行失败|工具.{0,12}失败|测量失败|无法测量|未获得有效测量|"
    r"未完成测量|因.{0,8}失败|failed to (?:measure|execute))", re.I)

# §14.170 finer semantic cues (audit only; never inferred from scores alone).
_TRUFOR_PIM_CONFLICT_RE = re.compile(
    r"(?:TruFor|trufor).{0,80}(?:PIM|pim).{0,80}"
    r"(?:冲突|矛盾|不一致|分歧|相反|不同区|不重叠|不同区域)|"
    r"(?:PIM|pim).{0,80}(?:TruFor|trufor).{0,80}"
    r"(?:冲突|矛盾|不一致|分歧|相反|不同区|不重叠|不同区域)", re.I)
_PROBE_VISUAL_CONFLICT_RE = re.compile(
    r"(?:PROBE|probe).{0,80}(?:低分|分数低|不支持|较弱|矛盾|冲突|不足)"
    r".{0,80}(?:视觉|原图|画面|可见|异常|疑点|痕迹)|"
    r"(?:视觉|原图|画面|可见|异常|疑点|痕迹).{0,80}"
    r"(?:PROBE|probe).{0,80}(?:低|弱|不支持|矛盾|冲突|不足)", re.I)
_LOCAL_VISUAL_CONFLICT_RE = re.compile(
    r"(?:TruFor|trufor|PIM|pim|局部专家|局部工具).{0,80}"
    r"(?:低响应|低分|弱响应|未检出|未复现|低可靠|不支持|不足)"
    r".{0,80}(?:视觉|原图|画面|肉眼|可见|异常|疑点|不自然)|"
    r"(?:视觉|原图|画面|肉眼|可见|异常|疑点|不自然).{0,80}"
    r"(?:TruFor|trufor|PIM|pim|局部专家|局部工具).{0,80}"
    r"(?:低响应|低分|弱|未检出|未复现|不支持|不足)", re.I)
_REGION_SUSPECTED_MISMATCH_RE = re.compile(
    r"(?:请求区域|疑点区域|视觉疑点|原图疑点|可疑区域|疑似区域).{0,60}"
    r"(?:与|和).{0,60}(?:候选|响应|热区|检测).{0,60}"
    r"(?:不一致|不重合|不匹配|偏离|不同区|无重叠|不完全重合)|"
    r"(?:候选|响应|热区|检测).{0,50}(?:不在|偏离|未覆盖|未在).{0,50}"
    r"(?:请求区域|疑点区域|视觉疑点|可疑区域|疑似区域)", re.I)
_HIGH_RESPONSE_LOW_RELIABILITY_RE = re.compile(
    r"(?:高响应|响应高|响应明显|响应很强|高异常).{0,50}"
    r"(?:可靠(?:性)?(?:低|偏低|较低|不足|中等|不高|未达|不够))|"
    r"(?:可靠(?:性)?(?:低|偏低|较低|不足|中等|不高|未达|不够)).{0,50}"
    r"(?:高响应|响应高|响应明显|响应很强|高异常)", re.I)
_VISUAL_ONLY_ABSTAIN_RE = re.compile(
    r"(?:肉眼|视觉(?:上|观察|未见|无明显|未发现|看起来|外观)|原图(?:中)?"
    r"(?:未见|无明显|看起来|显得)?自然|外观自然|看不出|无明显可见异常|"
    r"未发现明显(?:的)?(?:局部)?(?:异常|编辑|篡改)|无可见异常)"
    r".{0,60}(?:异常|编辑|篡改|可疑|痕迹)?|"
    r"(?:未见|未发现|没有发现|看不出).{0,30}(?:任何)?(?:明显)?(?:异常|编辑|篡改|痕迹)", re.I)
_CONCRETE_COUNTER_RE = re.compile(
    r"(水印|logo|Logo|文字|边框|自然结构|生成纹理|压缩|反射|阴影|重复纹理|接缝|边缘结构|非目标结构)", re.I)
_LOW_RESPONSE_RE = re.compile(
    r"(?:低响应|响应低|低分|分数低|弱响应|响应较弱|未检出|无高响应|高响应为0|无异常响应)", re.I)
_MEASURED_AMBIGUOUS_NATURE_RE = re.compile(
    r"(?:性质(?:不明确|不明|未明|无法明确|难以明确)|"
    r"无法(?:解释|判断|确定).{0,30}(?:异常|高响应|区域|性质|来源)|"
    r"难以(?:解释|判断).{0,30}(?:异常|高响应|区域|性质|来源)|"
    r"无具体.{0,16}(?:结构|物体|边界|文字|水印).{0,16}(?:能|可)?(?:解释|说明))", re.I)


def _split_sentences(text: str) -> List[str]:
    return [s.strip() for s in _SENTENCE_SPLIT.split(text or "") if s.strip()]


def _clean_for_conflict(sentence: str) -> str:
    return _CONFLICT_NEGATION_RE.sub("", sentence or "")


def _match_sentences(text: str, pattern: re.Pattern,
                     *, clean=None) -> List[str]:
    out: List[str] = []
    for sent in _split_sentences(text):
        target = clean(sent) if clean else sent
        if pattern.search(target):
            out.append(sent[:500])
    return out


def _safe_text(*parts: Any) -> str:
    values: List[str] = []
    seen = set()
    for part in parts:
        if isinstance(part, list):
            for item in part:
                if isinstance(item, str) and item.strip() and item not in seen:
                    seen.add(item)
                    values.append(item.strip())
        elif isinstance(part, str) and part.strip() and part not in seen:
            seen.add(part)
            values.append(part.strip())
    return "\n".join(values)


def _semantic_audit(model_reasoning: str, model_report: str) -> dict:
    text = _safe_text(model_reasoning, model_report)
    matched: Dict[str, List[str]] = {}
    low = _match_sentences(text, _LOW_RELIABILITY_RE)
    conflict = _match_sentences(text, _CONFLICT_RE, clean=_clean_for_conflict)
    ambiguous = _match_sentences(text, _AMBIGUOUS_RE)
    coverage = _match_sentences(text, _COVERAGE_RE)
    failure_mention = _match_sentences(text, _FAILURE_MENTION_RE)
    trufor_pim_conflict = _match_sentences(text, _TRUFOR_PIM_CONFLICT_RE)
    probe_visual_conflict = _match_sentences(text, _PROBE_VISUAL_CONFLICT_RE)
    local_visual_conflict = _match_sentences(text, _LOCAL_VISUAL_CONFLICT_RE)
    region_mismatch = _match_sentences(text, _REGION_SUSPECTED_MISMATCH_RE)
    high_resp_low_rel = _match_sentences(text, _HIGH_RESPONSE_LOW_RELIABILITY_RE)
    visual_only = _match_sentences(text, _VISUAL_ONLY_ABSTAIN_RE)
    concrete_counter = _match_sentences(text, _CONCRETE_COUNTER_RE)
    low_response = _match_sentences(text, _LOW_RESPONSE_RE)
    measured_ambiguous = _match_sentences(text, _MEASURED_AMBIGUOUS_NATURE_RE)
    for code, hits in (
        ("low_reliability", low),
        ("conflicting_evidence", conflict),
        ("ambiguous_response", ambiguous),
        ("insufficient_coverage", coverage),
        ("trufor_pim_conflict", trufor_pim_conflict),
        ("probe_visual_conflict", probe_visual_conflict),
        ("local_expert_visual_conflict", local_visual_conflict),
        ("region_vs_suspected_mismatch", region_mismatch),
        ("high_response_low_reliability", high_resp_low_rel),
        ("visual_only_abstain", visual_only),
        ("concrete_counterevidence", concrete_counter),
        ("low_response", low_response),
        ("measured_but_ambiguous_nature", measured_ambiguous),
    ):
        if hits:
            matched[code] = hits[:12]
    sources = []
    if isinstance(model_reasoning, str) and model_reasoning.strip():
        sources.append("final_reasoning")
    if isinstance(model_report, str) and model_report.strip():
        sources.append("final_report")
    return {
        "text_sources": sources,
        "text_chars": len(text),
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()
        if text else None,
        "matched": matched,
        "failure_mention_snippets": failure_mention[:8],
        "excerpt": text[:800],
    }


def _objective_context(
    *,
    dimension_state: Optional[dict],
    verdict_status: Optional[str],
    verdict_validation_failed: bool,
    halting_reason: Optional[str],
    budget_exhausted: bool,
    format_failure: bool,
    objective_context: Optional[dict],
    last_check_unresolved: Optional[Sequence[dict]],
    failed_tool_calls: Optional[Sequence[Any]],
) -> dict:
    state = dimension_state if isinstance(dimension_state, dict) else {}
    extra = dict(objective_context or {})
    unresolved = [item for item in (last_check_unresolved or [])
                  if isinstance(item, dict)]
    budget_from_unresolved = any(
        item.get("reason") == "budget_exhausted" for item in unresolved)
    effective_budget = bool(
        budget_exhausted or extra.get("budget_exhausted")
        or halting_reason == "budget_exhausted"
        or budget_from_unresolved
        or state.get("budget_exhausted"))
    format_failure_effective = bool(
        format_failure
        or extra.get("format_failure")
        or verdict_status == "no_parseable_conclusion"
        or verdict_validation_failed
        or halting_reason in ("format_failure", "loop_protection")
        or extra.get("conclusion_verdict_parse") == "failed")
    failed_tool_calls_list = list(failed_tool_calls or [])
    system_execution_occurred = bool(
        state.get("failed_tools")
        or extra.get("format_failure_turns")
        or extra.get("invalid_action_turns")
        or extra.get("protocol_violations")
        or verdict_validation_failed
        or effective_budget
        or failed_tool_calls_list
        or format_failure_effective)
    return {
        "investigation_status": state.get("status"),
        "status_detail": state.get("status_detail"),
        "measurement_flags": state.get("measurement_flags") or {},
        "measurement_availability": copy.deepcopy(
            state.get("measurement_availability") or {}),
        "unavailable_reason": state.get("unavailable_reason"),
        "blocking_reason": state.get("blocking_reason"),
        "evidence_sufficiency": state.get("evidence_sufficiency", "unknown"),
        "measured_tools": list(state.get("measured_tools") or []),
        "measured_experts": list(state.get("measured_experts") or []),
        "failed_tools": list(state.get("failed_tools") or []),
        "failed_experts": list(state.get("failed_experts") or []),
        "available_tools": list(state.get("available_tools") or []),
        "available_experts": list(state.get("available_experts") or []),
        "served_tools": list(state.get("served_tools") or []),
        "served_experts": list(state.get("served_experts") or []),
        "budget_exhausted": bool(effective_budget),
        "budget_limited": bool(
            state.get("blocking_reason") == "budget_exhausted"
            or (state.get("measurement_availability") or {}).get(
                "budget_limited")),
        "halting_reason": halting_reason,
        "verdict_status": verdict_status,
        "verdict_validation_failed": bool(verdict_validation_failed),
        "format_failure": bool(format_failure_effective),
        "format_failure_turns": int(extra.get("format_failure_turns") or 0),
        "invalid_action_turns": int(extra.get("invalid_action_turns") or 0),
        "protocol_violations": int(extra.get("protocol_violations") or 0),
        "last_check_unresolved_budget": bool(budget_from_unresolved),
        "failed_tool_calls": failed_tool_calls_list,
        "termination_reason": extra.get("termination_reason")
        or halting_reason,
        "system_execution_occurred": system_execution_occurred,
        "failure_details": {
            "failed_tools": list(state.get("failed_tools") or []),
            "failed_tool_calls": failed_tool_calls_list,
            "format_failure_turns": int(extra.get("format_failure_turns") or 0),
            "invalid_action_turns": int(extra.get("invalid_action_turns") or 0),
            "protocol_violations": int(extra.get("protocol_violations") or 0),
            "verdict_validation_failed": bool(verdict_validation_failed),
            "budget_exhausted": bool(effective_budget),
            "unavailable_reason": state.get("unavailable_reason"),
            "blocking_reason": state.get("blocking_reason"),
        },
    }


def _add_reason(reasons: List[dict], code: str, source: str, **detail) -> None:
    if code not in REASON_DESCRIPTIONS:
        code = "other"
    if any(item.get("code") == code and item.get("source") == source
           for item in reasons):
        return
    item = {
        "code": code,
        "description": REASON_DESCRIPTIONS[code],
        "source": source,
    }
    if detail:
        item.update(detail)
    reasons.append(item)


def _pick_primary(reasons: Sequence[dict], *, system_failure: bool) -> Optional[str]:
    if not reasons:
        return None
    if system_failure:
        for code in ("format_failure", "budget_exhausted", "other"):
            if any(r.get("code") == code for r in reasons):
                return code
    present = {r.get("code") for r in reasons}
    for code in ACTIVE_PRIMARY_PRIORITY:
        if code in present:
            return code
    return "other"


def _add_subreason(items: List[dict], code: str, source: str, **detail) -> None:
    if code not in SUBREASON_DESCRIPTIONS:
        code = "unknown"
    if any(item.get("code") == code and item.get("source") == source
           for item in items):
        return
    item = {"code": code, "description": SUBREASON_DESCRIPTIONS[code],
            "source": source}
    if detail:
        item.update(detail)
    items.append(item)


def _evidence_conditions(evidence_audit: Optional[dict],
                         dimension: str = "local") -> dict:
    ea = evidence_audit if isinstance(evidence_audit, dict) else {}
    dimension_measurement = (ea.get("global_measurement_present")
                             if dimension == "overall"
                             else ea.get("local_measurement_present"))
    return {
        "dimension": dimension,
        "evidence_source": "visible_tokens_and_final_verdict_only",
        "dimension_measurement_present": bool(dimension_measurement),
        "dimension_strong_candidate_present": (
            bool(ea.get("strong_local_candidate_present"))
            if dimension == "local" else None),
        "global_measurement_present": bool(ea.get("global_measurement_present")),
        "local_measurement_present": bool(ea.get("local_measurement_present")),
        "trufor_measured": bool(ea.get("trufor_measured")),
        "pim_measured": bool(ea.get("pim_measured")),
        "probe_measured": bool(ea.get("probe_measured")),
        "strong_local_candidate_present": bool(
            ea.get("strong_local_candidate_present")),
        "strong_trufor_candidate_present": bool(
            ea.get("strong_trufor_candidate_present")),
        "strong_pim_candidate_present": bool(
            ea.get("strong_pim_candidate_present")),
        "dual_same_region_present": bool(ea.get("dual_same_region_present")),
        "high_response_low_reliability_present": bool(
            ea.get("high_response_low_reliability_present")),
        "low_response_present": bool(ea.get("low_response_present")),
        "local_experts_conflict": bool(ea.get("local_experts_conflict")),
        "evidence_ids": list(ea.get("evidence_ids") or []),
        "note": ("客观证据事实仅作旁证；弃权动机必须来自模型明确表述或"
                 "控制器执行状态，不能仅由分数推断。"),
    }


def _upper_category(primary: Optional[str], kind: str, system_failure: bool,
                    objective: dict, evidence_conditions: dict,
                    subreasons: Sequence[dict]) -> Optional[str]:
    if kind == "none":
        return None
    if system_failure:
        return "system_execution_failure"
    if kind == "model_active_abstention":
        # Primary reason maps to the upper category; secondary reasons and
        # sub-reasons remain visible separately.
        if primary in ("unmeasured", "measurement_failure", "tool_unavailable",
                       "insufficient_coverage"):
            return "unfinished_investigation"
        if primary == "conflicting_evidence":
            return "conflicting_evidence"
        if primary in ("low_reliability", "ambiguous_response"):
            return "insufficient_evidence"
        if primary == "budget_exhausted":
            if (objective.get("investigation_status") != "Measured"
                    or objective.get("available_tools")):
                return "unfinished_investigation"
            return "insufficient_evidence"
        if primary == "format_failure":
            return "system_execution_failure"
        return "unknown"
    return None


def classify_dimension(
    *,
    dimension: str,
    final_label: Optional[str],
    dimension_state: Optional[dict],
    verdict_status: Optional[str] = None,
    verdict_validation_failed: bool = False,
    halting_reason: Optional[str] = None,
    budget_exhausted: bool = False,
    format_failure: bool = False,
    model_reasoning: str = "",
    model_report: str = "",
    objective_context: Optional[dict] = None,
    last_check_unresolved: Optional[Sequence[dict]] = None,
    failed_tool_calls: Optional[Sequence[Any]] = None,
    semantic_audit: Optional[dict] = None,
    evidence_audit: Optional[dict] = None,
    spatial_audit: Optional[dict] = None,
) -> dict:
    """Classify one dimension (``overall``/``global`` or ``local``)."""
    if dimension not in ("overall", "local"):
        raise ValueError(f"unknown abstention dimension: {dimension!r}")
    inv_dimension = "global" if dimension == "overall" else "local"
    obj = _objective_context(
        dimension_state=dimension_state,
        verdict_status=verdict_status,
        verdict_validation_failed=verdict_validation_failed,
        halting_reason=halting_reason,
        budget_exhausted=budget_exhausted,
        format_failure=format_failure,
        objective_context=objective_context,
        last_check_unresolved=last_check_unresolved,
        failed_tool_calls=failed_tool_calls,
    )
    system_failure = bool(obj["format_failure"])
    label_uncertain = (final_label == "Uncertain")
    active = bool(label_uncertain and not system_failure)

    reasons: List[dict] = []
    notes: List[str] = []

    if system_failure:
        _add_reason(
            reasons, "format_failure", "controller_execution_record",
            verdict_status=verdict_status,
            verdict_validation_failed=bool(verdict_validation_failed),
            halting_reason=halting_reason,
            format_failure_turns=obj.get("format_failure_turns"),
            invalid_action_turns=obj.get("invalid_action_turns"),
            protocol_violations=obj.get("protocol_violations"),
            verdict_validation_status=(
                (objective_context or {}).get("verdict_validation_status")
                if isinstance(objective_context, dict) else None),
        )
        if obj["budget_exhausted"]:
            _add_reason(
                reasons, "budget_exhausted", "controller_execution_record",
                halting_reason=halting_reason,
                last_check_unresolved_budget=obj.get(
                    "last_check_unresolved_budget"))

    elif active:
        status = obj.get("investigation_status")
        if status is None:
            notes.append("investigation_state_missing_for_dimension")
        elif status == "Unmeasured":
            _add_reason(
                reasons, "unmeasured", "controller_investigation_state",
                status=status,
                available_tools=list(obj.get("available_tools") or []),
                served_tools=list(obj.get("served_tools") or []),
            )
            if obj.get("failed_tools"):
                _add_reason(
                    reasons, "measurement_failure",
                    "controller_investigation_state",
                    status=status,
                    failed_tools=list(obj.get("failed_tools") or []),
                    still_available_tools=list(
                        obj.get("available_tools") or []),
                )
        elif status == "Unavailable":
            if obj.get("failed_tools"):
                _add_reason(
                    reasons, "measurement_failure",
                    "controller_investigation_state",
                    status=status,
                    failed_tools=list(obj.get("failed_tools") or []),
                    available_tools=[],
                )
            else:
                _add_reason(
                    reasons, "tool_unavailable",
                    "controller_investigation_state",
                    status=status,
                    served_tools=list(obj.get("served_tools") or []),
                    available_tools=[],
                )
        elif status == "Measured":
            # A failed other expert does not itself make a measured
            # dimension abstain; only record it if the model actually cites
            # the failure in its own reason text.
            if (obj.get("failed_tools")
                    and semantic_audit
                    and semantic_audit.get("failure_mention_snippets")):
                _add_reason(
                    reasons, "measurement_failure",
                    "model_text_audit+controller_failure_record",
                    failed_tools=list(obj.get("failed_tools") or []),
                    snippets=semantic_audit["failure_mention_snippets"][:3],
                )
        if obj["budget_exhausted"]:
            _add_reason(
                reasons, "budget_exhausted", "controller_execution_record",
                halting_reason=halting_reason,
                last_check_unresolved_budget=obj.get(
                    "last_check_unresolved_budget"))

        audit = semantic_audit or _semantic_audit(
            model_reasoning, model_report)
        for code in ("low_reliability", "conflicting_evidence",
                     "ambiguous_response", "insufficient_coverage"):
            snippets = (audit.get("matched") or {}).get(code) or []
            if snippets:
                _add_reason(
                    reasons, code, "model_text_audit",
                    snippets=list(snippets[:4]),
                    text_sources=list(audit.get("text_sources") or []),
                )
        if not reasons:
            _add_reason(
                reasons, "other", "fallback",
                note="未发现可审计的客观状态原因或模型文本语义线索，如实记为 other")
            notes.append("no_auditable_reason_cue")

    if system_failure:
        kind = "system_execution_failure"
    elif active:
        kind = "model_active_abstention"
    else:
        kind = "none"
    primary = _pick_primary(reasons, system_failure=system_failure)
    primary_cause_group = (REASON_CAUSE_GROUP.get(primary)
                           if primary is not None else None)
    cause_groups = []
    for reason in reasons:
        group = REASON_CAUSE_GROUP.get(reason.get("code"))
        if group and group not in cause_groups:
            cause_groups.append(group)
    if kind == "none":
        cause_kind = None
    elif system_failure:
        cause_kind = "system_execution_failure"
    elif primary in ("unmeasured", "measurement_failure", "tool_unavailable",
                     "insufficient_coverage"):
        cause_kind = "incomplete_investigation"
    elif primary == "budget_exhausted":
        cause_kind = (
            "incomplete_investigation"
            if (objective_context.get("investigation_status") != "Measured"
                or objective_context.get("available_tools"))
            else "model_active_abstention")
    else:
        cause_kind = "model_active_abstention"
    if kind == "none":
        reasons = []
        primary = None
    audit_now = semantic_audit or _semantic_audit(model_reasoning, model_report)
    matched = audit_now.get("matched") or {}
    conditions = _evidence_conditions(evidence_audit, dimension)
    evidence_audit = evidence_audit if isinstance(evidence_audit, dict) else {}
    spatial_audit = spatial_audit if isinstance(spatial_audit, dict) else {}
    subreasons: List[dict] = []
    if active:
        # §14.170 fine-grained sub-reasons: only where explicit model text or
        # concrete spatial/evidence facts support them; never from scores alone.
        if (dimension == "local"
                and (matched.get("trufor_pim_conflict")
                     or (conditions.get("local_experts_conflict")
                         and matched.get("conflicting_evidence")))):
            _add_subreason(
                subreasons, "trufor_pim_conflict", "model_text_audit"
                if matched.get("trufor_pim_conflict")
                else "evidence_facts+model_text_audit",
                snippets=list(matched.get("trufor_pim_conflict")
                              or matched.get("conflicting_evidence") or [])[:4])
        if dimension == "overall" and matched.get("probe_visual_conflict"):
            _add_subreason(subreasons, "probe_visual_conflict",
                           "model_text_audit",
                           snippets=list(matched.get("probe_visual_conflict"))[:4])
        if dimension == "local" and matched.get("local_expert_visual_conflict"):
            _add_subreason(subreasons, "local_expert_visual_conflict",
                           "model_text_audit",
                           snippets=list(matched.get("local_expert_visual_conflict"))[:4])
        spatial_codes = set(spatial_audit.get("finding_codes") or [])
        if (dimension == "local"
                and (matched.get("region_vs_suspected_mismatch")
                     or {"suspected_region_mismatch",
                         "requested_region_low_independent_high",
                         "bbox_candidate_mismatch"} & spatial_codes)):
            _add_subreason(
                subreasons, "expert_region_vs_suspected_region_mismatch",
                "spatial_audit" if spatial_codes else "model_text_audit",
                snippets=list(matched.get("region_vs_suspected_mismatch") or [])[:4],
                spatial_finding_codes=sorted(spatial_codes))
        if (dimension == "local"
                and (matched.get("high_response_low_reliability")
                     or (conditions.get("high_response_low_reliability_present")
                         and "low_reliability" in {r.get("code") for r in reasons}))):
            _add_subreason(
                subreasons, "high_response_low_reliability",
                "evidence_facts+model_text_audit",
                snippets=list(matched.get("high_response_low_reliability") or [])[:4])
        if (dimension == "local" and final_label == "Uncertain"
                and obj.get("investigation_status") == "Measured"
                and conditions.get("strong_local_candidate_present")
                and matched.get("visual_only_abstain")
                and not matched.get("concrete_counterevidence")):
            _add_subreason(
                subreasons, "strong_reliable_evidence_unadopted_visual_only",
                "evidence_facts+model_text_audit",
                snippets=list(matched.get("visual_only_abstain"))[:4],
                confidence="probable_model_visual_only_rationale")
        if (obj.get("investigation_status") == "Measured"
                and ("ambiguous_response" in {r.get("code") for r in reasons}
                     or matched.get("measured_but_ambiguous_nature"))):
            _add_subreason(
                subreasons, "measured_but_ambiguous_nature",
                "model_text_audit",
                snippets=list(matched.get("measured_but_ambiguous_nature")
                              or matched.get("ambiguous_response") or [])[:4])
        if dimension == "local" and matched.get("low_response"):
            _add_subreason(subreasons, "low_response_observed",
                           "model_text_audit",
                           snippets=list(matched.get("low_response"))[:4])
        if primary == "other" and not subreasons:
            _add_subreason(subreasons, "unknown", "fallback",
                           note="模型文本与执行状态未提供可可靠归因的细分线索")
    upper_category = _upper_category(
        primary, kind, system_failure, obj, conditions, subreasons)
    secondary_reasons = [r.get("code") for r in reasons
                         if r.get("code") != primary]
    system_occurred = bool(obj.get("system_execution_occurred"))
    system_caused = bool(system_failure)
    if system_occurred and not system_caused:
        notes.append(
            "system_execution_occurred_but_not_causal_for_abstention")
    text_now = _safe_text(model_reasoning, model_report)
    return {
        "dimension": dimension,
        "investigation_dimension": inv_dimension,
        "final_label": final_label,
        "label_uncertain": bool(label_uncertain),
        "abstention_kind": kind,
        "cause_kind": cause_kind,
        "cause_group": primary_cause_group,
        "cause_groups": cause_groups,
        "upper_category": upper_category,
        "upper_category_description": (UPPER_CATEGORY_DESCRIPTIONS.get(
            upper_category) if upper_category else None),
        "model_active_abstention": bool(active),
        "system_execution_failure": bool(system_failure),
        "system_execution_occurred": system_occurred,
        "system_execution_caused_abstention": system_caused,
        "system_execution_note": (
            "system execution issue occurred but final label was formed; "
            "not counted as system-caused abstention"
            if system_occurred and not system_caused and kind == "none"
            else None),
        "forced_by_budget": bool(active and obj["budget_exhausted"]),
        "primary_reason": primary,
        "secondary_reasons": secondary_reasons,
        "reasons": reasons,
        "subreasons": subreasons,
        "evidence_conditions": conditions,
        "evidence_ids": list(evidence_audit.get("evidence_ids") or []),
        "raw_text_excerpt": text_now[:1200],
        "objective": obj,
        "semantic_audit": audit_now if active else (semantic_audit or {}),
        "notes": notes,
    }


def classify_abstention_reasons(
    *,
    overall_label: Optional[str],
    local_label: Optional[str],
    investigation_state: Optional[dict],
    verdict_status: Optional[str] = None,
    verdict_validation_failed: bool = False,
    halting_reason: Optional[str] = None,
    budget_exhausted: bool = False,
    format_failure: bool = False,
    model_reasoning: str = "",
    model_report: str = "",
    objective_context: Optional[dict] = None,
    last_check_unresolved: Optional[Sequence[dict]] = None,
    failed_tool_calls: Optional[Sequence[Any]] = None,
    evidence_audit: Optional[dict] = None,
    spatial_audit: Optional[dict] = None,
) -> dict:
    """Build the separate abstraction/abstention audit for overall + local."""
    state = investigation_state if isinstance(investigation_state, dict) else {}
    global_state = state.get("global_investigation")
    local_state = state.get("local_investigation")
    audit = _semantic_audit(model_reasoning, model_report)
    overall = classify_dimension(
        dimension="overall",
        final_label=overall_label,
        dimension_state=global_state,
        verdict_status=verdict_status,
        verdict_validation_failed=verdict_validation_failed,
        halting_reason=halting_reason,
        budget_exhausted=budget_exhausted,
        format_failure=format_failure,
        model_reasoning=model_reasoning,
        model_report=model_report,
        objective_context=objective_context,
        last_check_unresolved=last_check_unresolved,
        failed_tool_calls=failed_tool_calls,
        semantic_audit=audit,
        evidence_audit=evidence_audit,
        spatial_audit=spatial_audit,
    )
    local = classify_dimension(
        dimension="local",
        final_label=local_label,
        dimension_state=local_state,
        verdict_status=verdict_status,
        verdict_validation_failed=verdict_validation_failed,
        halting_reason=halting_reason,
        budget_exhausted=budget_exhausted,
        format_failure=format_failure,
        model_reasoning=model_reasoning,
        model_report=model_report,
        objective_context=objective_context,
        last_check_unresolved=last_check_unresolved,
        failed_tool_calls=failed_tool_calls,
        semantic_audit=audit,
        evidence_audit=evidence_audit,
        spatial_audit=spatial_audit,
    )
    summary = {
        "overall_abstention_kind": overall["abstention_kind"],
        "local_abstention_kind": local["abstention_kind"],
        "overall_primary_reason": overall["primary_reason"],
        "local_primary_reason": local["primary_reason"],
        "overall_secondary_reasons": overall["secondary_reasons"],
        "local_secondary_reasons": local["secondary_reasons"],
        "overall_reasons": [r["code"] for r in overall["reasons"]],
        "local_reasons": [r["code"] for r in local["reasons"]],
        "overall_upper_category": overall["upper_category"],
        "local_upper_category": local["upper_category"],
        "overall_cause_kind": overall["cause_kind"],
        "local_cause_kind": local["cause_kind"],
        "overall_cause_group": overall["cause_group"],
        "local_cause_group": local["cause_group"],
        "overall_cause_groups": overall["cause_groups"],
        "local_cause_groups": local["cause_groups"],
        "overall_subreasons": [r["code"] for r in overall["subreasons"]],
        "local_subreasons": [r["code"] for r in local["subreasons"]],
        "model_active_overall": overall["model_active_abstention"],
        "model_active_local": local["model_active_abstention"],
        "system_failure_overall": overall["system_execution_failure"],
        "system_failure_local": local["system_execution_failure"],
        "system_occurred_overall": overall["system_execution_occurred"],
        "system_occurred_local": local["system_execution_occurred"],
        "budget_exhausted": bool(
            (isinstance(global_state, dict)
             and global_state.get("budget_exhausted"))
            or (isinstance(local_state, dict)
                and local_state.get("budget_exhausted"))
            or budget_exhausted),
    }
    return {
        "schema": SCHEMA,
        "overall": overall,
        "local": local,
        "summary": summary,
        "reason_catalog": dict(REASON_DESCRIPTIONS),
        "upper_category_catalog": dict(UPPER_CATEGORY_DESCRIPTIONS),
        "cause_group_catalog": dict(CAUSE_GROUP_DESCRIPTIONS),
        "subreason_catalog": dict(SUBREASON_DESCRIPTIONS),
    }
