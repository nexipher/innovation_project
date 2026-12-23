"""§14.170 read-only investigation state, abstention reason and spatial audit.

All routines here consume the already-recorded conversation/evidence/final
verdict and produce audit fields only.  They never modify the conversation,
prompts, tool permissions, labels or synthesis input.
"""
from __future__ import annotations

import copy
import json
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from state_machine.abstention_reasons import classify_abstention_reasons
from state_machine.candidate_policy import candidate_strength_assessment
from state_machine.spatial_relations import relation_refs_by_candidate
from state_machine.investigation_state import (
    InvestigationTracker,
    default_served_tools,
    derive_tool_views,
)
from state_machine.spatial_evidence_audit import audit_spatial_evidence
from utils.parser import Parser

SCHEMA = "investigation_audit/1"


def _short_excerpt(value: Any, limit: int = 600) -> str:
    text = str(value or "").strip()
    return text[:limit]


def _valid_bbox(bbox) -> bool:
    return (isinstance(bbox, (list, tuple)) and len(bbox) == 4
            and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                    for v in bbox))


def _minimal_dim(snap: dict, dimension: str) -> dict:
    d = (snap.get(f"{dimension}_investigation") or
         snap.get("global_investigation" if dimension == "global"
                  else "local_investigation") or {})
    return {
        "status": d.get("status"),
        "status_detail": d.get("status_detail"),
        "measured_tools": list(d.get("measured_tools") or []),
        "failed_tools": list(d.get("failed_tools") or []),
        "unused_tools": list(d.get("unused_tools") or []),
        "available_tools": list(d.get("available_tools") or []),
        "evidence_sufficiency": d.get("evidence_sufficiency", "unknown"),
    }


def _minimal_snapshot(tracker: InvestigationTracker, turn: int) -> dict:
    snap = tracker.snapshot(turn=turn, include_history=False)
    return {
        "turn": turn,
        "global_investigation": _minimal_dim(snap, "global"),
        "local_investigation": _minimal_dim(snap, "local"),
        "budget_exhausted": bool((snap.get("budget") or {}).get("exhausted")),
    }


def _call_list_from_output(text: str, known_tools: Set[str]) -> List[Tuple[str, Any]]:
    try:
        action = Parser.protocol_action(text or "", known_tools)
        calls = action.get("calls") or []
        out = []
        for item in calls:
            if isinstance(item, (list, tuple)) and len(item) >= 2:
                out.append((str(item[0]), item[1]))
        if out:
            return out
        if calls:
            for name in calls:
                out.append((str(name), None))
        # A parsed top-level action is authoritative: a violation/unclosed
        # output executes nothing and must not fall through to a regex scan.
        return out
    except Exception:  # noqa: BLE001
        pass
    # Fallback for minimal traces/tests only: strip planning/reasoning/verdict
    # bodies so illustrative tool tags there are not mistaken for real calls.
    cleaned = re.sub(
        r"<(planning|reasoning|verdict|report)\b[^>]*>.*?</\1>",
        "", text or "", flags=re.I | re.S)
    out = []
    for match in re.finditer(r"<call_([a-zA-Z0-9_]+)(?:\s*\[[^\]]*\])?>(.*?)</call_\1>",
                             cleaned, re.I):
        out.append((match.group(1).lower(), match.group(2).strip() or None))
    return out

def _normalize_tools_bindings(metadata: dict) -> Tuple[Dict[str, str], Dict[str, str], Set[str]]:
    bindings = metadata.get("tool_bindings") or {}
    served: Dict[str, str] = {}
    source_to_call: Dict[str, str] = {}
    for call_id, info in bindings.items():
        if isinstance(info, dict):
            source = info.get("expert") or info.get("source_name")
        else:
            source = info
        if call_id and source:
            served[str(call_id)] = str(source)
            source_to_call[str(source)] = str(call_id)
    if not served:
        for call_id, source in {
            "probe": "probe_dino_expert", "trufor": "trufor_expert",
            "pim": "pim_expert"}.items():
            served[call_id] = source
            source_to_call[source] = call_id
    known = set(served) | set(Parser.CALLABLE_TOOLS)
    for t in metadata.get("available_tools") or []:
        known.add(str(t))
    return served, source_to_call, known


def _evidence_audit(evidence_tokens: Sequence[dict], final_verdict: dict) -> dict:
    local_tokens = []
    global_tokens = []
    for token in evidence_tokens or []:
        if not isinstance(token, dict):
            continue
        cap = str(token.get("capability") or "")
        source = str(token.get("source") or "")
        call_id = str(token.get("call_id") or "").lower()
        if cap == "local_manipulation" or "trufor" in source or call_id in ("trufor", "pim") or source.startswith("pim"):
            local_tokens.append(token)
        elif cap == "whole_image_origin" or "probe" in source or call_id == "probe":
            global_tokens.append(token)
    trufor = [t for t in local_tokens if str(t.get("call_id") or "").lower() == "trufor" or "trufor" in str(t.get("source") or "")]
    pim = [t for t in local_tokens if str(t.get("call_id") or "").lower() == "pim" or "pim" in str(t.get("source") or "")]
    probe = [t for t in global_tokens if str(t.get("call_id") or "").lower() == "probe" or "probe" in str(t.get("source") or "")]
    all_candidates = []
    spatial_relations_map = {}
    relation_order = []
    for token in local_tokens:
        for rel in token.get("candidate_spatial_relations") or []:
            if not isinstance(rel, dict):
                continue
            key = str(rel.get("relation_id") or (
                f"{rel.get('trufor_candidate_id')}-{rel.get('pim_candidate_id')}"))
            if key not in spatial_relations_map:
                relation_order.append(key)
            spatial_relations_map[key] = copy.deepcopy(rel)
        for cand in token.get("candidate_regions") or []:
            if isinstance(cand, dict):
                all_candidates.append((token, cand))
    strong_any = False
    strong_trufor = False
    strong_pim = False
    dual_same = False
    high_low = False
    low_response = False
    mean_values = []
    trufor_means = []
    trufor_rels = []
    per_candidate = []
    for token, cand in all_candidates:
        try:
            strength = candidate_strength_assessment(cand)
        except Exception:  # noqa: BLE001
            strength = {"strong_candidate": False, "per_source": {}, "sources": []}
        per = strength.get("per_source") or {}
        if strength.get("strong_candidate"):
            strong_any = True
        if (per.get("trufor") or {}).get("strong_candidate"):
            strong_trufor = True
        if (per.get("pim") or {}).get("strong_candidate"):
            strong_pim = True
        if "trufor" in per and "pim" in per:
            overlap = cand.get("overlap") or {}
            if isinstance(overlap, dict) and (
                    overlap.get("high_response_pixels") or 0) > 0:
                dual_same = True
        for expert, item in per.items():
            mean = item.get("mean_response")
            rel = item.get("reliability")
            if isinstance(mean, (int, float)):
                mean_values.append(float(mean))
                if expert == "trufor":
                    trufor_means.append(float(mean))
            if expert == "trufor" and isinstance(rel, (int, float)):
                trufor_rels.append(float(rel))
            if (isinstance(mean, (int, float)) and float(mean) >= 0.75
                    and isinstance(rel, (int, float)) and float(rel) < 0.60):
                high_low = True
        per_candidate.append({
            "candidate_id": cand.get("candidate_id"),
            "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
            "sources": list(cand.get("sources") or []),
            "strong_candidate": bool(strength.get("strong_candidate")),
            "strength_basis": strength.get("strength_basis"),
            "per_source": per,
            "spatial_relations": copy.deepcopy(
                cand.get("spatial_relations") or []),
        })
    for token in local_tokens:
        raw = token.get("raw_metric")
        if isinstance(raw, (int, float)):
            if str(token.get("call_id") or "").lower() == "trufor":
                trufor_means.append(float(raw))
    if high_low is False:
        # Token-level fallback: TruFor raw/mean high with low reliability.
        for token in trufor:
            rel = token.get("reliability")
            maps = token.get("map_stats") or {}
            if isinstance(rel, (int, float)) and float(rel) < 0.60:
                if any((isinstance(v, (int, float)) and float(v) >= 0.75)
                       for v in [token.get("raw_metric"), token.get("strength")]):
                    high_low = True
    if local_tokens and not all_candidates:
        metric_vals = [float(t.get("raw_metric")) for t in local_tokens
                       if isinstance(t.get("raw_metric"), (int, float))]
        low_response = bool(metric_vals) and max(metric_vals) < 0.5
    elif local_tokens:
        max_mean = max(mean_values) if mean_values else None
        low_response = max_mean is not None and max_mean < 0.5
    # Opposite support signs only (never infer conflict from magnitude alone).
    def _sign(token: dict) -> int:
        support = str(token.get("support") or "").strip().lower()
        direction = str(token.get("direction") or "").strip().lower()
        text = support + " " + direction
        if any(q in text for q in ("tampered", "edited", "manipulated", "ai-generated", "fake")):
            return 1
        if any(q in text for q in ("not tampered", "not_tampered", "authentic", "real")):
            return -1
        return 0
    signs = {_sign(t) for t in (trufor + pim) if _sign(t) != 0}
    local_conflict = (1 in signs and -1 in signs)
    ids = [t.get("evidence_id") for t in (local_tokens + global_tokens)
           if t.get("evidence_id")]
    actual_relations = [spatial_relations_map[k] for k in relation_order]
    relation_counts = Counter(
        str(rel.get("spatial_relation") or "unknown")
        for rel in actual_relations)
    refs_by_candidate = relation_refs_by_candidate(actual_relations)
    for item in per_candidate:
        cid = item.get("candidate_id")
        if cid and str(cid) in refs_by_candidate:
            item["spatial_relations"] = copy.deepcopy(
                refs_by_candidate[str(cid)])
    return {
        "schema": "investigation_evidence_facts/1",
        "evidence_source": "visible_delivered_evidence_tokens",
        "global_measurement_present": bool(global_tokens),
        "local_measurement_present": bool(local_tokens),
        "probe_measured": bool(probe),
        "trufor_measured": bool(trufor),
        "pim_measured": bool(pim),
        "strong_local_candidate_present": bool(strong_any),
        "strong_trufor_candidate_present": bool(strong_trufor),
        "strong_pim_candidate_present": bool(strong_pim),
        "dual_same_region_present": bool(dual_same),
        "high_response_low_reliability_present": bool(high_low),
        "low_response_present": bool(low_response),
        "local_experts_conflict": bool(local_conflict),
        "local_candidate_max_mean": max(mean_values) if mean_values else None,
        "trufor_candidate_max_mean": max(trufor_means) if trufor_means else None,
        "trufor_candidate_min_reliability": min(trufor_rels) if trufor_rels else None,
        "candidate_count": len(all_candidates),
        "candidates": per_candidate,
        "spatial_relation_counts": dict(relation_counts),
        "spatial_relation_present": bool(actual_relations),
        "cross_expert_spatial_relations": copy.deepcopy(actual_relations),
        "evidence_ids": ids,
        "notes": [
            "PIM has no independent reliability map; reliability is never invented for PIM.",
            "Facts are objective observations only; abstention motive comes from model text/controller state.",
        ],
    }


_LAST_CHECK_STRUCTURED_MAP = {
    "coverage_review": "last_check_coverage",
    "local_closing": "last_check_local_closing",
    "candidate_exclusion": "last_check_candidate_exclusion",
    "closing_consistency": "last_check_closing_consistency",
    "closing_gap": "last_check_closing_gap",
    "spatial_citation": "last_check_spatial_citation",
    "merged": "last_check_merged",
}
INFORMATIONAL_FEEDBACK_KINDS = {
    "investigation_state_note",
    "evidence_interpretation_hint",
    "policy_advisory_note",
    "rewrite_format_note",
    "termination_or_budget_note",
    "other_system_note",
}
REVIEW_FEEDBACK_KINDS = {
    "last_check_coverage", "last_check_local_closing",
    "last_check_candidate_exclusion", "last_check_closing_consistency",
    "last_check_closing_gap", "last_check_spatial_citation",
    "last_check_merged", "last_check_other", "closing_gap_feedback",
    "fast_real_review_feedback",
}
CORRECTION_FEEDBACK_KINDS = {
    "validation_feedback", "evidence_check_feedback",
    "format_correction_feedback", "tool_failure_feedback",
    "unavailable_tool_feedback", "duplicate_call_feedback",
    "duplicate_evidence_feedback", "policy_correction_feedback",
}
ACTIONABLE_FEEDBACK_KINDS = REVIEW_FEEDBACK_KINDS | CORRECTION_FEEDBACK_KINDS


def _structured_last_check_kind(metadata: Optional[dict],
                                turn: Optional[int]) -> Optional[str]:
    if not isinstance(metadata, dict):
        return None
    checks = metadata.get("last_check_checks")
    if not isinstance(checks, list):
        return None
    for item in reversed(checks):
        if not isinstance(item, dict):
            continue
        if turn is not None and item.get("turn") not in (None, turn):
            continue
        mapped = _LAST_CHECK_STRUCTURED_MAP.get(str(item.get("kind") or ""))
        if mapped:
            return mapped
    return None


def _feedback_kind(text: str, metadata: Optional[dict] = None,
                   turn: Optional[int] = None) -> str:
    value = str(text or "")
    stripped = value.lstrip()
    head = stripped[:160]
    if stripped.startswith("[System:"):
        body = stripped[len("[System:"):].strip()
    else:
        body = stripped
    body_head = body[:140]
    # 1) Normal state / evidence-interpretation notes are not review triggers.
    if body.startswith("本会话状态 —— 已执行的专家/工具"):
        return "investigation_state_note"
    if any(k in body_head for k in (
            "局部证据复核提示", "深判局部证据提示", "快判局部证据提示",
            "复核后候选核对提示")):
        return "evidence_interpretation_hint"
    if body.startswith("快判 Real 复核"):
        return "fast_real_review_feedback"
    # 2) Label-consistency validation is distinct from generic format repair.
    if "最终裁决一致性校验" in body_head:
        return "validation_feedback"
    # 3) Formal LAST CHECK review (including merged multi-review notes).
    if "LAST CHECK" in body_head:
        m = re.search(r"LAST CHECK（([^）]+)）", body)
        label = m.group(1) if m else ""
        if "同一份结案" in label or "合并" in label:
            return "last_check_merged"
        if "局部结案" in label:
            return "last_check_local_closing"
        if "证据覆盖" in label:
            return "last_check_coverage"
        if "结案一致性" in label:
            return "last_check_closing_consistency"
        if "结案补测" in label:
            return "last_check_closing_gap"
        if "Not tampered" in label or "候选复核" in label:
            return "last_check_candidate_exclusion"
        if "空间引用" in label:
            return "last_check_spatial_citation"
        structured = _structured_last_check_kind(metadata, turn)
        return structured or "last_check_other"
    # 4) Real closing-gap review when LAST CHECK is disabled: the controller
    # title is "结案前检查：你的结案以…尚未调用/未测量…".  The normal state
    # note also contains "结案前检查：先看…" and was already classified above.
    if ("你的结案以" in body and ("尚未调用/未测量" in body
                                 or "未调用/未测量" in body)):
        return "closing_gap_feedback"
    if body_head.startswith("证据覆盖检查"):
        return "evidence_check_feedback"
    if ("你的结论引用了" in body_head or "结构化候选/证据引用" in body_head
            or "同区证据引用" in body_head
            or "最终裁决证据检查" in body_head):
        return "evidence_check_feedback"
    # 5) Output/protocol/format corrections.
    if any(k in body for k in (
            "输出格式错误", "输出位置错误", "协议要求每轮只有一个动作",
            "<verdict> 中的 verdict 必须是", "本轮复核只允许重写裁决",
            "最终裁决一致性校验轮只接受", "结论字段检查",
            "certainty 与总体标签不一致")):
        return "format_correction_feedback"
    if body.startswith("结案输出格式：本轮只重写裁决"):
        return "rewrite_format_note"
    # 6) Tool execution outcomes.
    if "工具 `" in body and "执行失败" in body:
        return "tool_failure_feedback"
    if "本次会话不提供" in body:
        return "unavailable_tool_feedback"
    if "已在本会话对整图测量过" in body:
        return "duplicate_call_feedback"
    if "本次调用返回的证据与已有的" in body:
        return "duplicate_evidence_feedback"
    # 7) Policy / termination notes.
    if "你的结论与当前校准后验不一致" in body:
        return "policy_correction_feedback"
    if "策略的参考估计" in body:
        return "policy_advisory_note"
    if any(k in body_head for k in (
            "取证资源（Budget）已耗尽", "法证证据出现强冲突",
            "取证预算已耗尽", "会话因", "连续多轮", "你已连续")):
        return "termination_or_budget_note"
    return "other_system_note"


def _call_trigger(*, total_executed_calls: int, first_verdict_seen: bool,
                  trigger_feedback: Sequence[str]) -> str:
    if total_executed_calls == 0:
        return "first_call"
    if trigger_feedback:
        kinds = set(str(k) for k in trigger_feedback)
        if any(k.startswith("last_check") or k == "closing_gap_feedback"
               for k in kinds):
            return "last_check_retest"
        if "fast_real_review_feedback" in kinds:
            return "fast_real_review_retest"
        if kinds & CORRECTION_FEEDBACK_KINDS:
            return "correction_retest"
        return "unknown_attribution"
    if not first_verdict_seen:
        return "proactive_investigation"
    return "post_verdict_autonomous"


def _pim_role(tool: str, *, trigger: str,
              first_verdict_seen: bool) -> Optional[str]:
    if str(tool or "").lower() != "pim":
        return None
    if trigger == "first_call":
        return "first_call"
    if trigger == "proactive_investigation":
        return "proactive_review"
    if trigger == "post_verdict_autonomous":
        return "post_verdict_review"
    if trigger in ("last_check_retest", "fast_real_review_retest",
                   "correction_retest"):
        return "passive_review"
    if trigger == "unknown_attribution":
        return "unknown"
    return "post_verdict_review" if first_verdict_seen else "proactive_review"

def _model_call_attempts(model_calls: Sequence[dict]) -> Tuple[List[dict], List[dict]]:
    valid = []
    invalid = []
    for index, item in enumerate(model_calls or []):
        if not isinstance(item, dict):
            continue
        entry = dict(item)
        entry["_model_call_index"] = index
        if entry.get("valid") is False or (
                entry.get("format_error_code") not in (None, "valid", "")):
            invalid.append(entry)
        else:
            valid.append(entry)
    return valid, invalid


def _parse_turn_output(text: str, known_tools: Set[str]) -> dict:
    raw = str(text or "")
    verdict = Parser.parse_verdict(raw) or None
    planning = Parser.parse_planning(raw) or ""
    reasoning = Parser.parse_reasoning(raw) or ""
    calls = _call_list_from_output(raw, known_tools)
    if verdict:
        action = "verdict"
    elif calls:
        action = "call"
    else:
        action = "no_action"
    conflict = False
    if isinstance(verdict, dict):
        conflict = (str(verdict.get("local_manipulation") or "").strip().lower()
                    == "tampered" and verdict.get("verdict") != "Fake")
    return {
        "action": action,
        "parsed_verdict": verdict,
        "verdict": (verdict or {}).get("verdict"),
        "local_manipulation": (verdict or {}).get("local_manipulation"),
        "label_conflict": conflict,
        "calls": [{"tool": name, "bbox": bbox} for name, bbox in calls],
        "planning": planning,
        "reasoning": reasoning,
        "raw_excerpt": _short_excerpt(raw, 700),
    }


def _tool_source(tool: str, served: Dict[str, str], source_to_call: Dict[str, str]) -> str:
    name = str(tool or "")
    if name in served:
        return served[name]
    if name in source_to_call:
        return name
    # tolerate case differences
    for call_id, source in served.items():
        if call_id.lower() == name.lower():
            return source
    return name


def _call_id_for(tool: str, served: Dict[str, str], source_to_call: Dict[str, str]) -> str:
    name = str(tool or "")
    if name in served:
        return name
    if name in source_to_call:
        return source_to_call[name]
    for call_id in served:
        if call_id.lower() == name.lower():
            return call_id
    return name


def build_investigation_audit(
    *,
    conversation: Sequence[dict],
    evidence_chain: Sequence[dict],
    model_calls: Sequence[dict],
    final_verdict: Optional[dict],
    final_output: str,
    final_report: Optional[str] = None,
    final_reasoning: Optional[str] = None,
    capabilities=None,
    served_tools: Optional[Dict[str, str]] = None,
    model_turn_count: Optional[int] = None,
    expert_call_count: Optional[int] = None,
    halting_reason: Optional[str] = None,
    request_mode: Optional[str] = None,
    protocol_violations: int = 0,
    format_failure_turns: int = 0,
    invalid_action_turns: int = 0,
    failed_tool_calls: Optional[Sequence[Any]] = None,
    last_check_unresolved: Optional[Sequence[dict]] = None,
    extra_metadata: Optional[dict] = None,
    runtime_investigation_state: Optional[dict] = None,
    runtime_events: Optional[Sequence[dict]] = None,
) -> dict:
    """Replay visible events in order and return read-only audit fields.

    Never uses ground truth, masks or future evidence tokens.
    """
    if capabilities is None:
        from experts.capabilities import load_registry
        capabilities = load_registry()
    metadata = dict(extra_metadata or {})
    served, source_to_call, known_tools = _normalize_tools_bindings(
        {"tool_bindings": metadata.get("tool_bindings"),
         "available_tools": metadata.get("available_tools")})
    if served_tools:
        for call_id, source in served_tools.items():
            served[str(call_id)] = str(source)
            source_to_call[str(source)] = str(call_id)
            known_tools.add(str(call_id))
    tracker = InvestigationTracker(capabilities, served)
    tokens_by_id = {str(t.get("evidence_id")): t for t in evidence_chain or []
                    if isinstance(t, dict) and t.get("evidence_id")}
    observed_tokens: List[dict] = []
    observed_measured_sources: Dict[str, str] = {}
    observed_failed_sources: Set[str] = set()
    events: List[dict] = []
    seq = 0

    def add_event(kind: str, turn: Any, **payload):
        nonlocal seq
        seq += 1
        event = {"seq": seq, "kind": kind, "turn": turn, "model_turn": turn}
        event.update(payload)
        events.append(event)
        return event

    def match_request_outcome(*, source: str, call_id: str, status: str,
                              execution_seq: int, execution_turn: Any):
        for rec in reversed(pending_requests):
            if rec.get("matched"):
                continue
            if rec.get("source") == source or rec.get("tool") == call_id:
                rec["matched"] = True
                ev = rec["event"]
                ev["request_status"] = status
                ev["executed"] = bool(status == "executed")
                ev["execution_outcome"] = status
                ev["execution_event_seq"] = execution_seq
                ev["execution_turn"] = execution_turn
                return rec
        return None

    valid_calls, invalid_calls = _model_call_attempts(model_calls)
    next_valid_idx = 0
    invalid_emitted: Set[int] = set()
    first_verdict_seen = False
    first_verdict_attempt = None
    pending_calls: List[dict] = []
    pending_requests: List[dict] = []
    pending_feedback_for_turn: List[str] = []
    last_feedback_kind: Optional[str] = None
    total_executed_calls = 0
    pim_calls: List[dict] = []
    local_calls_so_far = 0
    pim_calls_so_far = 0
    model_turn_events = []
    gpt_count = 0
    current_turn = 0
    observed_evidence_delivery_ids: Set[str] = set()
    feedback_after_first_verdict: List[dict] = []

    def emit_invalid_until(valid_entry: Optional[dict]):
        for item in invalid_calls:
            idx = item.get("_model_call_index")
            if idx in invalid_emitted:
                continue
            if valid_entry is not None and idx > valid_entry.get(
                    "_model_call_index", 10**9):
                continue
            invalid_emitted.add(idx)
            add_event(
                "format_retry_attempt", item.get("turn"),
                attempt=item.get("attempt"),
                valid=False,
                format_error_code=item.get("format_error_code"),
                truncated=bool(((item.get("generation_stats") or {}).get(
                    "truncated"))),
                raw_excerpt=_short_excerpt(
                    item.get("raw_output") or item.get("effective_output"), 400),
                state_before=_minimal_snapshot(
                    tracker, int(item.get("turn") or current_turn or 0)))

    # Emit any invalid attempts that precede the first valid call/conversation.
    conv = list(conversation or [])
    for index, msg in enumerate(conv):
        if not isinstance(msg, dict):
            continue
        role = msg.get("from")
        value = msg.get("value")
        if role == "gpt":
            gpt_count += 1
            valid_entry = valid_calls[next_valid_idx] if next_valid_idx < len(valid_calls) else None
            if valid_entry is not None:
                # Only advance if the recorded valid call matches this output;
                # otherwise still consume in order for traces lacking raw logs.
                next_valid_idx += 1
            emit_invalid_until(valid_entry)
            if valid_entry is not None and valid_entry.get("turn") is not None:
                current_turn = int(valid_entry.get("turn"))
            else:
                current_turn = gpt_count
            parsed = _parse_turn_output(str(value or ""), known_tools)
            state_before = _minimal_snapshot(tracker, current_turn)
            trigger_feedback = list(pending_feedback_for_turn)
            pending_feedback_for_turn = []
            turn_event = {
                "turn": current_turn,
                "gpt_message_index": gpt_count,
                "action": parsed["action"],
                "verdict": parsed["verdict"],
                "local_manipulation": parsed["local_manipulation"],
                "label_conflict": parsed["label_conflict"],
                "calls": parsed["calls"],
                "planning_excerpt": _short_excerpt(parsed["planning"], 400),
                "reasoning_excerpt": _short_excerpt(parsed["reasoning"], 400),
                "raw_excerpt": parsed["raw_excerpt"],
                "trigger_feedback_kinds": trigger_feedback,
                "evidence_ids_before": [t.get("evidence_id") for t in observed_tokens if t.get("evidence_id")],
                "state_before": state_before,
            }
            model_turn_events.append(turn_event)
            add_event("model_turn", current_turn, **{
                k: copy.deepcopy(v) for k, v in turn_event.items()
                if k not in ("turn", "gpt_message_index")})
            # First real verdict request.
            if isinstance(parsed.get("parsed_verdict"), dict) and not first_verdict_seen:
                first_verdict_seen = True
                first_verdict_attempt = {
                    "turn": current_turn,
                    "verdict": parsed["verdict"],
                    "local_manipulation": parsed["local_manipulation"],
                    "label_conflict": parsed["label_conflict"],
                    "evidence_ids": list(turn_event["evidence_ids_before"]),
                    "evidence_count": len(observed_tokens),
                    "expert_calls_so_far": total_executed_calls,
                    "global_investigation": copy.deepcopy(
                        state_before["global_investigation"]),
                    "local_investigation": copy.deepcopy(
                        state_before["local_investigation"]),
                    "remaining_available_tools": {
                        "global": state_before["global_investigation"][
                            "available_tools"],
                        "local": state_before["local_investigation"][
                            "available_tools"]},
                    "raw_excerpt": parsed["raw_excerpt"],
                    "reasoning_excerpt": _short_excerpt(
                        parsed["reasoning"], 500),
                    "planning_excerpt": _short_excerpt(
                        parsed["planning"], 400),
                }
                _fva_payload = copy.deepcopy(first_verdict_attempt)
                _fva_payload.pop("turn", None)
                add_event("first_verdict_attempt", current_turn,
                          **_fva_payload)
            # Register call requests (state before each expert return).
            for call in parsed["calls"]:
                tool = call.get("tool")
                bbox = call.get("bbox")
                source = _tool_source(tool, served, source_to_call)
                call_id = _call_id_for(tool, served, source_to_call)
                if source not in served.values() and call_id not in served:
                    try:
                        tracker.record_request_not_executed(
                            call_id or tool, expert=source or None,
                            request_status="unavailable",
                            reason="tool_unavailable_not_served",
                            turn=current_turn, requested_bbox=bbox)
                    except Exception as exc:  # noqa: BLE001
                        add_event("audit_note", current_turn,
                                  note=f"tracker_unavailable_error:{exc}")
                    add_event("unavailable_tool_request", current_turn,
                              tool=tool, requested_bbox=bbox,
                              state_before=state_before,
                              state_after=_minimal_snapshot(tracker, current_turn),
                              request_status="unavailable", executed=False,
                              note="requested tool is not served in this session")
                    continue
                if source in observed_measured_sources:
                    try:
                        tracker.record_duplicate_skipped(
                            call_id or source,
                            prior_evidence_id=observed_measured_sources.get(source),
                            expert=source or None, turn=current_turn,
                            reason="duplicate_call_skipped", requested_bbox=bbox)
                    except Exception as exc:  # noqa: BLE001
                        add_event("audit_note", current_turn,
                                  note=f"tracker_duplicate_error:{exc}")
                    add_event("duplicate_call_skipped", current_turn,
                              tool=tool, source=source,
                              requested_bbox=bbox,
                              prior_evidence_id=observed_measured_sources.get(source),
                              state_before=state_before,
                              state_after=_minimal_snapshot(tracker, current_turn),
                              request_status="duplicate_skipped", executed=False)
                    continue
                trigger = _call_trigger(
                    total_executed_calls=total_executed_calls,
                    first_verdict_seen=first_verdict_seen,
                    trigger_feedback=trigger_feedback)
                pim_role = _pim_role(
                    call_id, trigger=trigger,
                    first_verdict_seen=first_verdict_seen)
                request = {
                    "tool": call_id,
                    "source": source,
                    "requested_bbox": bbox,
                    "model_turn": current_turn,
                    "planning_excerpt": _short_excerpt(parsed["planning"], 500),
                    "reason_excerpt": _short_excerpt(
                        parsed["reasoning"], 500),
                    "trigger_feedback_kinds": trigger_feedback,
                    "trigger": trigger,
                    "call_attribution": (
                        "first_call" if trigger == "first_call" else
                        "model_autonomous" if trigger in (
                            "proactive_investigation",
                            "post_verdict_autonomous") else
                        "review_triggered" if trigger == "last_check_retest" else
                        "correction_triggered" if trigger == "correction_retest" else
                        "unknown"),
                    "pim_call_role": pim_role,
                    "request_status": "requested",
                    "executed": False,
                    "state_before": state_before,
                }
                pending_calls.append(request)
                req_event = add_event("expert_request", current_turn,
                                      **copy.deepcopy(request))
                pending_requests.append({
                    "event": req_event, "tool": call_id, "source": source,
                    "trigger": trigger, "pim_call_role": pim_role,
                    "matched": False,
                })
            # reset feedback context after using it
            if trigger_feedback:
                last_feedback_kind = None
            continue

        if role == "user":
            # Evidence return JSON message.
            text = str(value or "")
            evidence_id = None
            if text.lstrip().startswith("{") and "evidence_id" in text:
                try:
                    obj = json.loads(text)
                    if isinstance(obj, dict) and obj.get("evidence_id"):
                        evidence_id = str(obj["evidence_id"])
                except Exception:  # noqa: BLE001
                    evidence_id = None
            if evidence_id:
                token = tokens_by_id.get(evidence_id)
                if token is None:
                    add_event("unmatched_evidence_message", current_turn,
                              evidence_id=evidence_id,
                              note="evidence message not found in evidence_chain")
                    continue
                if evidence_id in observed_evidence_delivery_ids:
                    continue
                observed_evidence_delivery_ids.add(evidence_id)
                observed_tokens.append(token)
                source = str(token.get("source") or "")
                call_id = str(token.get("call_id") or "") or _call_id_for(
                    source, served, source_to_call)
                if token.get("status") == "failed":
                    observed_failed_sources.add(source)
                    before = _minimal_snapshot(tracker, current_turn)
                    try:
                        tracker.record_failure(
                            call_id, failure_kind=token.get("failure_kind"),
                            reason=token.get("reason"), expert=source,
                            turn=current_turn)
                    except Exception as exc:  # noqa: BLE001
                        add_event("audit_note", current_turn,
                                  note=f"tracker_failure_error:{exc}")
                    total_executed_calls += 1
                    after = _minimal_snapshot(tracker, current_turn)
                    fail_event = add_event(
                        "expert_failure", current_turn,
                        tool=call_id, source=source, evidence_id=evidence_id,
                        failure_kind=token.get("failure_kind"),
                        reason=token.get("reason"),
                        state_before=before, state_after=after)
                    match_request_outcome(
                        source=source, call_id=call_id, status="failed",
                        execution_seq=fail_event["seq"],
                        execution_turn=current_turn)
                else:
                    observed_measured_sources[source] = evidence_id
                    before = _minimal_snapshot(tracker, current_turn)
                    try:
                        tracker.record_measurement(
                            call_id, evidence_id=evidence_id, expert=source,
                            token=token, turn=current_turn)
                    except Exception as exc:  # noqa: BLE001
                        add_event("audit_note", current_turn,
                                  note=f"tracker_measurement_error:{exc}")
                    total_executed_calls += 1
                    if call_id == "pim":
                        pim_calls_so_far += 1
                    if call_id in ("trufor", "pim"):
                        local_calls_so_far += 1
                    after = _minimal_snapshot(tracker, current_turn)
                    strength = None
                    cands = token.get("candidate_regions") or []
                    if isinstance(cands, list) and cands:
                        try:
                            strength = [candidate_strength_assessment(c).get(
                                "strong_candidate") for c in cands if isinstance(c, dict)]
                        except Exception:  # noqa: BLE001
                            strength = None
                    event_payload = {
                        "tool": call_id, "source": source,
                        "evidence_id": evidence_id,
                        "raw_metric": token.get("raw_metric"),
                        "support": token.get("support"),
                        "strength": token.get("strength"),
                        "reliability": token.get("reliability") if call_id == "trufor" else None,
                        "reliability_note": (
                            "PIM has no independent reliability map"
                            if call_id == "pim" else None),
                        "candidate_count": len(cands) if isinstance(cands, list) else 0,
                        "candidate_strong_flags": strength,
                        "candidate_ids": [c.get("candidate_id") for c in cands if isinstance(c, dict)],
                        "candidate_bboxes": [c.get("bbox_normalized_1000") for c in cands if isinstance(c, dict)],
                        "requested_region": token.get("region_normalized_1000"),
                        "candidate_spatial_relation_types": [
                            rel.get("spatial_relation")
                            for rel in token.get("candidate_spatial_relations") or []
                            if isinstance(rel, dict)]
                        if isinstance(token.get("candidate_spatial_relations"), list)
                        else None,
                        "pim_region_check_summary": (
                            {
                                "requested_region": (token.get("pim_region_check") or {}).get("requested_region"),
                                "independent_candidates": (token.get("pim_region_check") or {}).get("independent_candidates"),
                                "independent_candidate_spatial_relations": [
                                    {
                                        "candidate_id": d.get("candidate_id"),
                                        "spatial_relation": d.get("spatial_relation"),
                                        "containment": d.get("containment"),
                                        "mask_iou": d.get("mask_iou"),
                                        "trufor_covered_by_pim": d.get("trufor_covered_by_pim"),
                                        "pim_covered_by_trufor": d.get("pim_covered_by_trufor"),
                                        "merged_by_existing_rule": d.get("merged_by_existing_rule"),
                                    }
                                    for d in ((token.get("pim_region_check") or {}).get(
                                        "independent_candidate_details") or [])
                                    if isinstance(d, dict)],
                                "actual_high_response": (token.get("pim_region_check") or {}).get("actual_high_response"),
                            } if isinstance(token.get("pim_region_check"), dict) else None),
                        "state_before": before, "state_after": after,
                    }
                    event = add_event("expert_measurement", current_turn,
                                      **event_payload)
                    matched_request = match_request_outcome(
                        source=source, call_id=call_id, status="executed",
                        execution_seq=event["seq"], execution_turn=current_turn)
                    if call_id == "pim":
                        pim_calls.append({
                            "evidence_id": evidence_id,
                            "model_turn": current_turn,
                            "requested_region": token.get("region_normalized_1000"),
                            "pim_region_check": token.get("pim_region_check"),
                            "candidate_ids": event_payload["candidate_ids"],
                            "candidate_bboxes": event_payload["candidate_bboxes"],
                            "candidate_strong_flags": event_payload["candidate_strong_flags"],
                            "candidate_spatial_relations": copy.deepcopy(
                                token.get("candidate_spatial_relations") or []),
                            "raw_metric": token.get("raw_metric"),
                            "trigger": (matched_request or {}).get("trigger"),
                            "pim_call_role": (matched_request or {}).get("pim_call_role"),
                            "request_event_seq": (
                                (matched_request or {}).get("event", {}).get("seq")),
                        })
                continue
            # System feedback / informational note.
            if text.lstrip().startswith("[System:"):
                kind = _feedback_kind(text, metadata=metadata,
                                      turn=current_turn)
                actionable = kind in ACTIONABLE_FEEDBACK_KINDS
                feedback_role = (
                    "review" if kind in REVIEW_FEEDBACK_KINDS else
                    "correction" if kind in CORRECTION_FEEDBACK_KINDS else
                    "informational")
                add_event("feedback", current_turn, feedback_kind=kind,
                          actionable_feedback=actionable,
                          feedback_role=feedback_role,
                          text_excerpt=_short_excerpt(text, 900),
                          state_after=_minimal_snapshot(tracker, current_turn))
                if kind == "tool_failure_feedback":
                    failed_token = next(
                        (t for t in evidence_chain or []
                         if isinstance(t, dict) and t.get("status") == "failed"
                         and str(t.get("evidence_id") or "") not in observed_evidence_delivery_ids),
                        None)
                    if failed_token is not None:
                        fid = str(failed_token.get("evidence_id") or "")
                        observed_evidence_delivery_ids.add(fid)
                        observed_tokens.append(failed_token)
                        source = str(failed_token.get("source") or "")
                        call_id = str(failed_token.get("call_id") or "") or _call_id_for(
                            source, served, source_to_call)
                        observed_failed_sources.add(source or source_to_call.get(call_id, ""))
                        before = _minimal_snapshot(tracker, current_turn)
                        try:
                            tracker.record_failure(
                                call_id, failure_kind=failed_token.get("failure_kind"),
                                reason=failed_token.get("reason"), expert=source,
                                turn=current_turn)
                        except Exception as exc:  # noqa: BLE001
                            add_event("audit_note", current_turn,
                                      note=f"tracker_failure_error:{exc}")
                        total_executed_calls += 1
                        after = _minimal_snapshot(tracker, current_turn)
                        fail_event = add_event(
                            "expert_failure", current_turn,
                            tool=call_id, source=source,
                            evidence_id=fid,
                            failure_kind=failed_token.get("failure_kind"),
                            reason=failed_token.get("reason"),
                            source_note="failed token reconstructed from failure feedback note",
                            state_before=before, state_after=after)
                        match_request_outcome(
                            source=source, call_id=call_id, status="failed",
                            execution_seq=fail_event["seq"],
                            execution_turn=current_turn)
                if actionable:
                    pending_feedback_for_turn.append(kind)
                    last_feedback_kind = kind
                    if first_verdict_seen:
                        feedback_after_first_verdict.append({
                            "turn": current_turn, "kind": kind,
                            "feedback_role": feedback_role,
                            "excerpt": _short_excerpt(text, 500)})
                continue

    # Any accepted model request that never produced an execution/failure
    # outcome is recorded as unexecuted (never silently promoted).
    for rec in pending_requests:
        if not rec.get("matched"):
            ev = rec["event"]
            ev["request_status"] = "unexecuted"
            ev["executed"] = False
            ev["execution_outcome"] = "unexecuted"
            try:
                tracker.record_request_not_executed(
                    ev.get("tool") or ev.get("source"),
                    expert=ev.get("source") or None,
                    request_status="unexecuted",
                    reason="requested_but_unexecuted",
                    turn=ev.get("turn"),
                    requested_bbox=ev.get("requested_bbox"))
            except Exception as exc:  # noqa: BLE001
                add_event("audit_note", current_turn,
                          note=f"tracker_unexecuted_error:{exc}")

    # Emit any remaining invalid attempts (e.g. no later valid gpt message).
    emit_invalid_until(None)
    # If there were valid model calls not represented by gpt messages
    # (rare), record them without retroactively changing earlier snapshots.
    audit_notes: List[str] = []
    unmatched_tokens = [t for t in evidence_chain or []
                        if isinstance(t, dict) and t.get("evidence_id")
                        and str(t.get("evidence_id")) not in observed_evidence_delivery_ids
                        and t.get("status") != "failed"]
    if unmatched_tokens:
        audit_notes.append(
            "evidence_tokens_not_found_in_conversation:" + ",".join(
                str(t.get("evidence_id")) for t in unmatched_tokens))
    if next_valid_idx < len(valid_calls):
        audit_notes.append(
            f"model_calls_without_gpt_messages:{len(valid_calls) - next_valid_idx}")

    fv = final_verdict if isinstance(final_verdict, dict) else {}
    metadata = dict(extra_metadata or {})
    final_validation = fv.get("verdict_validation") or metadata.get(
        "verdict_validation") or {}
    validation_budget = any(
        isinstance(chk, dict) and chk.get("reason") == "budget_exhausted"
        for chk in (final_validation.get("checks") or []))
    last_check_unresolved = list(
        last_check_unresolved if last_check_unresolved is not None
        else (fv.get("last_check_unresolved") or []))
    last_check_budget = any(
        isinstance(item, dict) and item.get("reason") == "budget_exhausted"
        for item in last_check_unresolved)
    budget_exhausted = bool(
        halting_reason == "budget_exhausted"
        or validation_budget or last_check_budget
        or (fv.get("verdict_validation") or {}).get("extra_final_only", {}).get(
            "trigger_reason") == "normal_turn_budget_exhausted_label_conflict")
    if halting_reason is None:
        halting_reason = metadata.get("halting_reason")
    verdict_status = fv.get("verdict_status")
    verdict_validation_failed = bool(
        fv.get("verdict_validation_failed")
        or metadata.get("verdict_validation_failed"))
    format_failure = bool(
        verdict_status == "no_parseable_conclusion"
        or verdict_validation_failed
        or halting_reason in ("format_failure", "loop_protection"))
    if model_turn_count is None:
        model_turn_count = int(metadata.get("model_turn_count")
                               or (valid_calls[-1].get("turn") if valid_calls else 0) or 0)
    if expert_call_count is None:
        expert_call_count = int(metadata.get("expert_call_count")
                                 or total_executed_calls or 0)
    forced_conclusion_turns = int(
        metadata.get("forced_conclusion_turns")
        or (fv.get("turn_accounting") or {}).get(
            "forced_conclusion_turns") or 0)
    extra_final_used = bool(
        metadata.get("extra_final_only_used")
        or ((final_validation.get("extra_final_only") or {}).get("used")
            if isinstance(final_validation.get("extra_final_only"), dict)
            else False))
    closure_kind = metadata.get("closure_kind")
    if not closure_kind:
        if extra_final_used and forced_conclusion_turns > 0:
            closure_kind = "extra_final_only_after_forced_closure"
        elif extra_final_used:
            closure_kind = "extra_final_only"
        elif forced_conclusion_turns > 0 or (
                fv.get("conclusion") or {}).get("source") == "closing_turn":
            closure_kind = "forced_conclusion"
        else:
            closure_kind = "normal"
    tracker.record_termination(
        halting_reason or None,
        turn=model_turn_count,
        verdict_status=verdict_status,
        format_failure=format_failure,
        budget_exhausted=budget_exhausted,
        closure_kind=closure_kind,
        forced_conclusion_turns=forced_conclusion_turns,
        extra_final_only=extra_final_used,
        details={
            "protocol_violations": protocol_violations,
            "format_failure_turns": format_failure_turns,
            "invalid_action_turns": invalid_action_turns,
            "verdict_validation_failed": verdict_validation_failed,
            "forced_conclusion_turns": forced_conclusion_turns,
            "extra_final_only_used": extra_final_used,
            "closure_kind": closure_kind,
        },
    )
    add_event("termination", model_turn_count,
              halting_reason=halting_reason,
              verdict_status=verdict_status,
              format_failure=format_failure,
              budget_exhausted=budget_exhausted,
              verdict=fv.get("verdict"),
              local_manipulation=fv.get("local_manipulation"),
              state_after=_minimal_snapshot(tracker, model_turn_count))
    offline_snapshot = tracker.snapshot(
        budget_exhausted=budget_exhausted,
        termination_reason=halting_reason or None,
        turn=model_turn_count,
        evidence_chain=observed_tokens,
        measured_sources=observed_measured_sources,
        failed_sources=observed_failed_sources,
    )
    if isinstance(runtime_investigation_state, dict):
        investigation_snapshot = copy.deepcopy(runtime_investigation_state)
        runtime_mismatches: List[dict] = []
        runtime_views = derive_tool_views(investigation_snapshot)
        offline_views = derive_tool_views(offline_snapshot)
        for dim_name in ("global_investigation", "local_investigation"):
            runtime_dim = investigation_snapshot.get(dim_name) or {}
            offline_dim = offline_snapshot.get(dim_name) or {}
            if runtime_dim.get("status") != offline_dim.get("status"):
                runtime_mismatches.append({
                    "field": f"{dim_name}.status",
                    "runtime": runtime_dim.get("status"),
                    "offline": offline_dim.get("status"),
                })
            for field in ("measured_tools", "failed_tools"):
                if sorted(runtime_dim.get(field) or []) != sorted(
                        offline_dim.get(field) or []):
                    runtime_mismatches.append({
                        "field": f"{dim_name}.{field}",
                        "runtime": sorted(runtime_dim.get(field) or []),
                        "offline": sorted(offline_dim.get(field) or []),
                    })
        if (runtime_views.get("measured_sources")
                != offline_views.get("measured_sources")):
            runtime_mismatches.append({
                "field": "measured_sources",
                "runtime": runtime_views.get("measured_sources"),
                "offline": offline_views.get("measured_sources"),
            })
        if (set(runtime_views.get("failed_sources") or [])
                != set(offline_views.get("failed_sources") or [])):
            runtime_mismatches.append({
                "field": "failed_sources",
                "runtime": sorted(runtime_views.get("failed_sources") or []),
                "offline": sorted(offline_views.get("failed_sources") or []),
            })
        investigation_snapshot["runtime_vs_offline_consistency"] = {
            "consistent": not runtime_mismatches,
            "mismatches": runtime_mismatches,
            "runtime_event_seq": investigation_snapshot.get("event_seq"),
            "offline_event_seq": offline_snapshot.get("event_seq"),
        }
        if not investigation_snapshot.get("history") and runtime_events is not None:
            investigation_snapshot["history"] = copy.deepcopy(list(runtime_events))
    else:
        investigation_snapshot = offline_snapshot
    investigation_snapshot["events"] = copy.deepcopy(events)
    investigation_snapshot["model_turns"] = copy.deepcopy(model_turn_events)
    investigation_snapshot["first_verdict_attempt"] = copy.deepcopy(
        first_verdict_attempt)
    investigation_snapshot["pim_calls"] = copy.deepcopy(pim_calls)
    investigation_snapshot["request_mode"] = request_mode or metadata.get(
        "request_mode")
    investigation_snapshot["served_tools_map"] = copy.deepcopy(served)
    investigation_snapshot["unmatched_evidence_tokens"] = [
        t.get("evidence_id") for t in unmatched_tokens]
    investigation_snapshot["notes"] = audit_notes
    investigation_snapshot["investigation_targets"] = {
        "overall_truth": {
            "target": "overall_truth",
            "capability": "whole_image_origin",
            "status": investigation_snapshot["global_investigation"].get("status"),
            "status_detail": investigation_snapshot["global_investigation"].get("status_detail"),
            "evidence_sufficiency": "unknown",
            "measured_tools": investigation_snapshot["global_investigation"].get("measured_tools"),
            "remaining_available_experts": investigation_snapshot["global_investigation"].get("available_experts"),
            "failed_tools": investigation_snapshot["global_investigation"].get("failed_tools"),
            "final_label": fv.get("verdict"),
            "final_label_status": verdict_status,
            "note": "sufficiency unknown from tracker alone; recorded separately from measurement status",
        },
        "local_editing": {
            "target": "local_editing",
            "capability": "local_manipulation",
            "status": investigation_snapshot["local_investigation"].get("status"),
            "status_detail": investigation_snapshot["local_investigation"].get("status_detail"),
            "evidence_sufficiency": "unknown",
            "measured_tools": investigation_snapshot["local_investigation"].get("measured_tools"),
            "remaining_available_experts": investigation_snapshot["local_investigation"].get("available_experts"),
            "failed_tools": investigation_snapshot["local_investigation"].get("failed_tools"),
            "candidate_regions": investigation_snapshot["local_investigation"].get("candidate_regions"),
            "final_label": fv.get("local_manipulation"),
            "final_label_status": verdict_status,
            "note": "sufficiency unknown from tracker alone; recorded separately from measurement status",
        },
    }
    # Compact timeline summary (all facts derived from sequential events).
    event_kinds = {}
    for ev in events:
        event_kinds[ev["kind"]] = event_kinds.get(ev["kind"], 0) + 1
    first_call_event = next((ev for ev in events
                             if ev["kind"] == "expert_request"), None)
    available_after_first = None
    if first_call_event:
        state_b = first_call_event.get("state_before") or {}
        available_after_first = {
            "global": (state_b.get("global_investigation") or {}).get("available_tools"),
            "local": (state_b.get("local_investigation") or {}).get("available_tools"),
        }
    call_events = [ev for ev in events if ev["kind"] in (
        "expert_measurement", "expert_failure")]
    requests_before_first_verdict = [
        ev for ev in events if ev["kind"] == "expert_request"
        and (first_verdict_attempt is None
             or ev.get("turn") <= first_verdict_attempt.get("turn"))]
    request_events = [ev for ev in events if ev["kind"] == "expert_request"]
    request_trigger_counts = Counter(
        str(ev.get("trigger") or "unknown") for ev in request_events)
    request_status_counts = Counter(
        str(ev.get("request_status") or "unknown") for ev in request_events)
    call_attribution_counts = Counter(
        str(ev.get("call_attribution") or "unknown") for ev in request_events)
    feedback_kind_counts = Counter(
        str(ev.get("feedback_kind") or "unknown")
        for ev in events if ev["kind"] == "feedback")
    last_check_triggered = [
        ev for ev in request_events
        if ev.get("trigger") == "last_check_retest"]
    autonomous_extra = [
        ev for ev in events if ev["kind"] in (
            "expert_measurement", "expert_failure")
        and ev.get("seq", 0) > (first_call_event or {}).get("seq", 0)]
    investigation_snapshot["timeline_summary"] = {
        "first_tool": (first_call_event or {}).get("tool"),
        "first_tool_source": (first_call_event or {}).get("source"),
        "first_tool_reason_excerpt": (first_call_event or {}).get("planning_excerpt"),
        "first_tool_trigger": (first_call_event or {}).get("trigger"),
        "available_after_first_tool": available_after_first,
        "first_verdict_attempt_present": bool(first_verdict_attempt),
        "first_verdict_turn": (first_verdict_attempt or {}).get("turn"),
        "first_verdict_verdict": (first_verdict_attempt or {}).get("verdict"),
        "first_verdict_local": (first_verdict_attempt or {}).get("local_manipulation"),
        "expert_call_events": len(call_events),
        "expert_requests": event_kinds.get("expert_request", 0),
        "expert_measurements": event_kinds.get("expert_measurement", 0),
        "expert_failures": event_kinds.get("expert_failure", 0),
        "expert_requests_executed": request_status_counts.get("executed", 0),
        "expert_requests_failed": request_status_counts.get("failed", 0),
        "expert_requests_unexecuted": request_status_counts.get("unexecuted", 0),
        "unavailable_tool_requests": event_kinds.get("unavailable_tool_request", 0),
        "duplicate_calls_skipped": event_kinds.get("duplicate_call_skipped", 0),
        "request_trigger_counts": dict(request_trigger_counts),
        "request_status_counts": dict(request_status_counts),
        "call_attribution_counts": dict(call_attribution_counts),
        "requests_proactive_pre_verdict": request_trigger_counts.get(
            "proactive_investigation", 0),
        "requests_post_verdict_autonomous": request_trigger_counts.get(
            "post_verdict_autonomous", 0),
        "requests_autonomous_total": (
            request_trigger_counts.get("proactive_investigation", 0)
            + request_trigger_counts.get("post_verdict_autonomous", 0)),
        "requests_last_check_retest": request_trigger_counts.get(
            "last_check_retest", 0),
        "requests_correction_retest": request_trigger_counts.get(
            "correction_retest", 0),
        "requests_fast_real_review_retest": request_trigger_counts.get(
            "fast_real_review_retest", 0),
        "requests_unknown_attribution": request_trigger_counts.get(
            "unknown_attribution", 0),
        "last_check_triggered_requests": len(last_check_triggered),
        "requests_before_first_verdict": len(requests_before_first_verdict),
        "post_first_call_executed_events": len(autonomous_extra),
        "feedback_kind_counts": dict(feedback_kind_counts),
        "feedback_event_kinds": event_kinds,
        "pim_call_roles": [p.get("pim_call_role") for p in pim_calls],
        "pim_calls_n": len(pim_calls),
        "format_retry_attempts": event_kinds.get("format_retry_attempt", 0),
        "validation_feedback_events": sum(
            1 for ev in events if ev["kind"] == "feedback"
            and ev.get("feedback_kind") == "validation_feedback"),
        "final_halting_reason": halting_reason,
        "final_budget_exhausted": budget_exhausted,
        "final_verdict": fv.get("verdict"),
        "final_local_manipulation": fv.get("local_manipulation"),
        "final_verdict_status": verdict_status,
        "final_verdict_validation_status": final_validation.get("status"),
        "final_verdict_validation_failed": verdict_validation_failed,
        "feedback_after_first_verdict": copy.deepcopy(
            feedback_after_first_verdict),
        "unmatched_evidence_tokens": [t.get("evidence_id") for t in unmatched_tokens],
    }

    # Evidence facts and spatial audit are built from visible logs only.
    evidence_facts = _evidence_audit(observed_tokens, fv)
    spatial = audit_spatial_evidence(
        fv, final_output, observed_tokens, conv)
    spatial_finding_codes = list(
        (spatial.get("summary") or {}).get("finding_codes", {}).keys())
    state_reasoning = (final_reasoning if final_reasoning is not None
                       else (Parser.parse_reasoning(final_output or "") or ""))
    state_report = (final_report if final_report is not None
                    else (fv.get("report") or ""))
    if not state_report:
        parsed_for_state = Parser.parse_verdict(final_output or "") or {}
        state_report = parsed_for_state.get("report") or ""
    abstention = classify_abstention_reasons(
        overall_label=fv.get("verdict"),
        local_label=fv.get("local_manipulation"),
        investigation_state=investigation_snapshot,
        verdict_status=verdict_status,
        verdict_validation_failed=verdict_validation_failed,
        halting_reason=halting_reason or None,
        budget_exhausted=budget_exhausted,
        format_failure=format_failure,
        model_reasoning=state_reasoning,
        model_report=state_report,
        objective_context={
            "format_failure_turns": format_failure_turns,
            "invalid_action_turns": invalid_action_turns,
            "protocol_violations": protocol_violations,
            "termination_reason": halting_reason or None,
        },
        last_check_unresolved=last_check_unresolved,
        failed_tool_calls=list(failed_tool_calls or metadata.get(
            "failed_tool_calls") or []),
        evidence_audit=evidence_facts,
        spatial_audit={"finding_codes": spatial_finding_codes,
                       "summary": spatial.get("summary") or {}},
    )
    return {
        "schema": SCHEMA,
        "mode": "audit_only",
        "investigation_state": investigation_snapshot,
        "investigation_targets": copy.deepcopy(
            investigation_snapshot.get("investigation_targets")),
        "investigation_events": copy.deepcopy(events),
        "first_verdict_attempt": copy.deepcopy(first_verdict_attempt),
        "abstention_reasons": abstention,
        "spatial_evidence_audit": spatial,
        "evidence_audit": evidence_facts,
        "audit_notes": audit_notes,
    }


def build_session_investigation_audit(
    *,
    conversation: Sequence[dict],
    evidence_chain: Sequence[dict],
    model_calls: Sequence[dict],
    final_verdict: Optional[dict],
    final_output: str,
    capabilities=None,
    served_tools: Optional[Dict[str, str]] = None,
    model_turn_count: Optional[int] = None,
    expert_call_count: Optional[int] = None,
    halting_reason: Optional[str] = None,
    request_mode: Optional[str] = None,
    protocol_violations: int = 0,
    format_failure_turns: int = 0,
    invalid_action_turns: int = 0,
    failed_tool_calls: Optional[Sequence[Any]] = None,
    metadata: Optional[dict] = None,
    runtime_investigation_state: Optional[dict] = None,
    runtime_events: Optional[Sequence[dict]] = None,
) -> dict:
    return build_investigation_audit(
        conversation=conversation, evidence_chain=evidence_chain,
        model_calls=model_calls, final_verdict=final_verdict,
        final_output=final_output,
        capabilities=capabilities, served_tools=served_tools,
        model_turn_count=model_turn_count,
        expert_call_count=expert_call_count,
        halting_reason=halting_reason, request_mode=request_mode,
        protocol_violations=protocol_violations,
        format_failure_turns=format_failure_turns,
        invalid_action_turns=invalid_action_turns,
        failed_tool_calls=failed_tool_calls, extra_metadata=metadata,
        runtime_investigation_state=runtime_investigation_state,
        runtime_events=runtime_events)


def audit_from_trace(trace: dict, record: Optional[dict] = None) -> dict:
    """Offline entry: reconstruct read-only audit from an existing trace."""
    trace = trace if isinstance(trace, dict) else {}
    metadata = trace.get("metadata") or {}
    final_verdict = trace.get("final_verdict") or {}
    if not isinstance(final_verdict, dict):
        final_verdict = {}
    record = record if isinstance(record, dict) else {}
    conversation = trace.get("conversations") or record.get("conversations") or []
    evidence_chain = trace.get("evidence_chain") or record.get("evidence_chain") or []
    model_calls = metadata.get("model_calls") or []
    final_output = ""
    # Recover the adopted final raw output from the last matching assistant turn
    # or synthesize from final_verdict fields only when absent.
    for msg in reversed(conversation or []):
        if isinstance(msg, dict) and msg.get("from") == "gpt":
            final_output = str(msg.get("value") or "")
            break
    if not final_output:
        final_output = (str(final_verdict.get("reasoning") or "") + "\n<verdict>"
                        + json.dumps({k: final_verdict.get(k) for k in (
                            "verdict", "local_manipulation",
                            "suspicious_regions", "report")}, ensure_ascii=False)
                        + "</verdict>")
    return build_investigation_audit(
        conversation=conversation, evidence_chain=evidence_chain,
        model_calls=model_calls, final_verdict=final_verdict,
        final_output=final_output,
        final_report=final_verdict.get("report") or record.get("report"),
        final_reasoning=(record.get("reasoning") or
                         (Parser.parse_reasoning(final_output) or "")),
        capabilities=None,
        served_tools=None,
        model_turn_count=metadata.get("model_turn_count"),
        expert_call_count=metadata.get("expert_call_count"),
        halting_reason=metadata.get("halting_reason") or record.get("halting_reason"),
        request_mode=metadata.get("request_mode") or record.get("mode"),
        protocol_violations=int(metadata.get("protocol_violations") or 0),
        format_failure_turns=int(metadata.get("format_failure_turns") or 0),
        invalid_action_turns=int(metadata.get("invalid_action_turns") or 0),
        failed_tool_calls=metadata.get("failed_tool_calls") or [],
        extra_metadata=metadata,
    )
