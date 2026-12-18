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
    for code, hits in (
        ("low_reliability", low),
        ("conflicting_evidence", conflict),
        ("ambiguous_response", ambiguous),
        ("insufficient_coverage", coverage),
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
    return {
        "investigation_status": state.get("status"),
        "measured_tools": list(state.get("measured_tools") or []),
        "measured_experts": list(state.get("measured_experts") or []),
        "failed_tools": list(state.get("failed_tools") or []),
        "failed_experts": list(state.get("failed_experts") or []),
        "available_tools": list(state.get("available_tools") or []),
        "available_experts": list(state.get("available_experts") or []),
        "served_tools": list(state.get("served_tools") or []),
        "served_experts": list(state.get("served_experts") or []),
        "budget_exhausted": bool(effective_budget),
        "halting_reason": halting_reason,
        "verdict_status": verdict_status,
        "verdict_validation_failed": bool(verdict_validation_failed),
        "format_failure": bool(format_failure_effective),
        "format_failure_turns": int(extra.get("format_failure_turns") or 0),
        "invalid_action_turns": int(extra.get("invalid_action_turns") or 0),
        "protocol_violations": int(extra.get("protocol_violations") or 0),
        "last_check_unresolved_budget": bool(budget_from_unresolved),
        "failed_tool_calls": list(failed_tool_calls or []),
        "termination_reason": extra.get("termination_reason")
        or halting_reason,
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
    if kind == "none":
        reasons = []
        primary = None
    return {
        "dimension": dimension,
        "investigation_dimension": inv_dimension,
        "final_label": final_label,
        "label_uncertain": bool(label_uncertain),
        "abstention_kind": kind,
        "model_active_abstention": bool(active),
        "system_execution_failure": bool(system_failure),
        "forced_by_budget": bool(active and obj["budget_exhausted"]),
        "primary_reason": primary,
        "reasons": reasons,
        "objective": obj,
        "semantic_audit": semantic_audit or _semantic_audit(
            model_reasoning, model_report) if active else (semantic_audit or {}),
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
    )
    summary = {
        "overall_abstention_kind": overall["abstention_kind"],
        "local_abstention_kind": local["abstention_kind"],
        "overall_primary_reason": overall["primary_reason"],
        "local_primary_reason": local["primary_reason"],
        "overall_reasons": [r["code"] for r in overall["reasons"]],
        "local_reasons": [r["code"] for r in local["reasons"]],
        "model_active_overall": overall["model_active_abstention"],
        "model_active_local": local["model_active_abstention"],
        "system_failure_overall": overall["system_execution_failure"],
        "system_failure_local": local["system_execution_failure"],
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
    }
