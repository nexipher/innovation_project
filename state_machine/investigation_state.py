"""Independent investigation-state tracker (§14.145).

This module separates **how far an investigation has progressed** from the
final truth labels.  It tracks two dimensions derived from the expert
capability registry:

* ``global`` (capability ``whole_image_origin``)
* ``local``  (capability ``local_manipulation``)

Each dimension is in exactly one state:

* ``Unmeasured``  — no valid measurement yet, and at least one applicable
  tool is still callable;
* ``Measured``    — at least one valid measurement from that capability;
* ``Unavailable`` — no valid measurement, and no applicable tool can complete
  the investigation (no served tool, or every served applicable tool failed
  / became unavailable).

The tracker is deliberately independent of prompts and verdict labels.  It
records only what the controller observed from the real expert registry,
evidence tokens and tool execution results.  Evidence quality (low
reliability, low response, conflicting supports) is recorded *beside* the
state and never changes whether a measurement happened.
"""
from __future__ import annotations

import copy
import hashlib
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from experts.capabilities import CapabilityRegistry, ToolBinding

SCHEMA = "investigation_state/1"

STATUS_UNMEASURED = "Unmeasured"
STATUS_MEASURED = "Measured"
STATUS_UNAVAILABLE = "Unavailable"
VALID_STATUSES = (STATUS_UNMEASURED, STATUS_MEASURED, STATUS_UNAVAILABLE)

DIMENSION_CAPABILITIES = {
    "global": "whole_image_origin",
    "local": "local_manipulation",
}
CAPABILITY_DIMENSIONS = {
    capability: dimension
    for dimension, capability in DIMENSION_CAPABILITIES.items()
}

# Used only for a descriptive quality flag; it is the existing local
# strong-candidate reliability reference, never a state transition rule.
QUALITY_RELIABILITY_REFERENCE = 0.60

_POSITIVE_SUPPORTS = {
    "ai-generated", "ai generated", "fake", "tampered", "manipulated",
    "edited", "synthetic",
}
_NEGATIVE_SUPPORTS = {
    "real", "not tampered", "not_tampered", "authentic", "unmodified",
}


class InvestigationStateError(ValueError):
    """Raised when a tool cannot be resolved or an invalid state is requested."""


def _sha256(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _as_mapping(served_tools: Optional[Any]) -> Dict[str, str]:
    """Normalize ``served_tools`` into ``{call_id: source_name}``."""
    if served_tools is None:
        return {}
    if isinstance(served_tools, Mapping):
        out: Dict[str, str] = {}
        for call_id, value in served_tools.items():
            if isinstance(value, Mapping):
                source = value.get("expert") or value.get("source_name")
            else:
                source = value
            if call_id and source:
                out[str(call_id)] = str(source)
        return out
    out = {}
    for name in served_tools:
        if isinstance(name, Mapping):
            call_id = name.get("call_id") or name.get("tool") or name.get("expert")
            source = name.get("expert") or name.get("source_name") or call_id
            if call_id and source:
                out[str(call_id)] = str(source)
        else:
            out[str(name)] = str(name)
    return out


def _supports_for_quality(measurement: dict) -> List[str]:
    vals: List[str] = []
    support = measurement.get("support")
    if isinstance(support, str) and support.strip():
        vals.append(support.strip())
    for key in ("supports", "support_labels"):
        raw = measurement.get(key)
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, str) and item.strip():
                    vals.append(item.strip())
    return vals


def _extract_quality(token: Optional[dict]) -> dict:
    """Extract raw evidence-quality fields without interpreting the state."""
    if not isinstance(token, dict):
        return {}
    out = {
        "support": token.get("support"),
        "strength": token.get("strength"),
        "reliability": token.get("reliability"),
    }
    candidates = token.get("candidate_regions")
    if isinstance(candidates, list) and candidates:
        rels: List[Any] = []
        resps: List[Any] = []
        candidate_snapshot: List[dict] = []
        for cand in candidates:
            if not isinstance(cand, dict):
                continue
            per_source = cand.get("per_source")
            if isinstance(per_source, dict):
                for src in per_source.values():
                    if not isinstance(src, dict):
                        continue
                    if src.get("reliability") is not None:
                        rels.append(src.get("reliability"))
            if cand.get("reliability") is not None:
                rels.append(cand.get("reliability"))
            if cand.get("mean_response") is not None:
                resps.append(cand.get("mean_response"))
            candidate_snapshot.append({
                "candidate_id": cand.get("candidate_id"),
                "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
                "sources": list(cand.get("sources") or []),
                "mean_response": cand.get("mean_response"),
                "reliability": cand.get("reliability"),
                "per_source": copy.deepcopy(per_source) if isinstance(per_source, dict) else {},
                "overlap": copy.deepcopy(cand.get("overlap")) if isinstance(cand.get("overlap"), dict) else None,
                "spatial_relations": copy.deepcopy(
                    cand.get("spatial_relations") or []),
            })
        if rels:
            out["candidate_reliabilities"] = rels
        if resps:
            out["candidate_mean_responses"] = resps
        if candidate_snapshot:
            out["candidate_regions"] = candidate_snapshot
    token_relations = token.get("candidate_spatial_relations")
    if isinstance(token_relations, list) and token_relations:
        out["candidate_spatial_relations"] = copy.deepcopy(token_relations)
    pim_check = token.get("pim_region_check")
    if isinstance(pim_check, dict):
        out["pim_region_check"] = {
            "requested_region": copy.deepcopy(pim_check.get("requested_region")),
            "independent_candidates": list(pim_check.get("independent_candidates") or []),
            "independent_candidate_spatial_relations": [
                {
                    "candidate_id": d.get("candidate_id"),
                    "spatial_relation": d.get("spatial_relation"),
                    "containment": d.get("containment"),
                    "mask_iou": d.get("mask_iou"),
                    "trufor_covered_by_pim": d.get("trufor_covered_by_pim"),
                    "pim_covered_by_trufor": d.get("pim_covered_by_trufor"),
                    "merged_by_existing_rule": d.get(
                        "merged_by_existing_rule"),
                }
                for d in (pim_check.get("independent_candidate_details") or [])
                if isinstance(d, dict)
            ],
            "actual_high_response": copy.deepcopy(pim_check.get("actual_high_response")),
        }
    return out


def _number(value: Any) -> Optional[float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


class InvestigationTracker:
    """Controller-maintained, capability-registry-driven investigation state."""

    def __init__(
        self,
        registry: CapabilityRegistry,
        served_tools: Optional[Any],
        *,
        turn: int = 0,
    ):
        if registry is None:
            raise InvestigationStateError("capability registry is required")
        self.registry = registry
        self._turn = int(turn or 0)
        self._served: Dict[str, ToolBinding] = {}
        # Resolve served tools through the capability registry.  A tool whose
        # capability is not one of the two investigation dimensions is left
        # out (future capabilities can add a dimension without touching this
        # class's status rules).
        raw = _as_mapping(served_tools)
        for call_id, source_name in raw.items():
            binding = (registry.binding_for_source(source_name)
                       or registry.binding(call_id)
                       or registry.binding(source_name))
            if binding is None:
                continue
            if binding.capability not in CAPABILITY_DIMENSIONS:
                continue
            self._served[binding.call_id] = binding
        self._dimensions: Dict[str, dict] = {}
        for dimension, capability in DIMENSION_CAPABILITIES.items():
            bindings = sorted(
                (b for b in self._served.values()
                 if b.capability == capability),
                key=lambda b: (b.order, b.call_id))
            served_ids = [b.call_id for b in bindings]
            initial_status = (STATUS_UNMEASURED if served_ids
                              else STATUS_UNAVAILABLE)
            reason = ("initial_available_tools" if served_ids
                      else "initial_no_applicable_tools")
            event = {
                "event": "init",
                "turn": self._turn,
                "dimension": dimension,
                "tool": None,
                "expert": None,
                "evidence_id": None,
                "from": None,
                "to": initial_status,
                "reason": reason,
                "state_changed": True,
                "availability_changed": True,
                "served_tools": list(served_ids),
            }
            self._dimensions[dimension] = {
                "dimension": dimension,
                "capability": capability,
                "served_tools": served_ids,
                "measured_tools": [],
                "measurements": [],
                "failed_tools": [],
                "failures": [],
                "status": initial_status,
                "last_change": copy.deepcopy(event),
                "last_status_change": copy.deepcopy(event),
                "history": [event],
                "quality_measurements": [],
            }
        self._events: List[dict] = [
            copy.deepcopy(d["history"][0])
            for d in self._dimensions.values()
        ]
        self._budget: dict = {
            "exhausted": False,
            "reason": None,
            "turn": None,
            "details": {},
        }
        self._termination: dict = {
            "reason": None,
            "turn": None,
            "verdict_status": None,
            "format_failure": False,
            "details": {},
        }
        # §14.146 execution context.  None preserves §14.145 semantics exactly
        # (available_tools = tools never measured/failed; can_retest = available
        # and not budget-exhausted).  When a controller starts a phased deep
        # session it calls update_execution_context() so available_tools and
        # can_retest mirror the controller's actual immediate permissions.
        self._execution: Optional[dict] = None

    # ------------------------------------------------------------------
    # Resolution / bookkeeping helpers
    # ------------------------------------------------------------------

    def _resolve(self, tool: str) -> Optional[ToolBinding]:
        name = str(tool)
        binding = self.registry.binding(name)
        if binding is None:
            binding = self.registry.binding_for_source(name)
        if binding is None:
            return None
        return self._served.get(binding.call_id)

    def _require_binding(self, tool: str) -> ToolBinding:
        binding = self._resolve(tool)
        if binding is None:
            raise InvestigationStateError(
                f"工具 {tool!r} 不在本次会话登记的适用工具中")
        dimension = CAPABILITY_DIMENSIONS.get(binding.capability)
        if dimension not in self._dimensions:
            raise InvestigationStateError(
                f"能力 {binding.capability!r} 没有对应调查维度")
        return binding

    def _available_tools(self, dim: dict) -> List[str]:
        """Tools never measured/failed (potential availability, no phase)."""
        used = set(dim["measured_tools"]) | set(dim["failed_tools"])
        return [tool for tool in dim["served_tools"] if tool not in used]

    def _phase_callable_tools(self, dim: dict, *, budget: bool) -> List[str]:
        """Tools immediately callable under the current execution context."""
        unused = self._available_tools(dim)
        if self._execution is None:
            # §14.145 compatibility: no phase context was supplied.
            return unused
        ctx = self._execution
        if budget or ctx.get("budget_exhausted"):
            return []
        if not bool(ctx.get("tools_allowed", True)):
            return []
        if bool(ctx.get("forced_closure")):
            return []
        allowed = ctx.get("allowed_tools")
        if allowed is not None:
            allowed_set = {str(tool) for tool in allowed}
            unused = [tool for tool in unused if tool in allowed_set]
        exp_remaining = ctx.get("expert_calls_remaining")
        if exp_remaining is not None and int(exp_remaining) <= 0:
            return []
        turn_remaining = ctx.get("model_turns_remaining")
        if turn_remaining is not None and int(turn_remaining) <= 0:
            return []
        return list(unused)

    def update_execution_context(self, **context: Any) -> dict:
        """Sync controller phase / permission / budget facts (§14.146).

        Fields accepted (all optional; merged with the existing context):
          phase, tools_allowed, allowed_tools, forced_closure,
          expert_calls_used, expert_calls_limit, expert_calls_remaining,
          model_turns_used, model_turns_limit, model_turns_remaining,
          budget_exhausted, retest_allowed, review_protocol_mode,
          restriction_reason, forcing_reason.
        """
        if self._execution is None:
            self._execution = {
                "phase": "investigation",
                "tools_allowed": True,
                "allowed_tools": None,
                "forced_closure": False,
                "expert_calls_used": None,
                "expert_calls_limit": None,
                "expert_calls_remaining": None,
                "model_turns_used": None,
                "model_turns_limit": None,
                "model_turns_remaining": None,
                "budget_exhausted": False,
                "retest_allowed": False,
                "review_protocol_mode": None,
                "restriction_reason": None,
                "forcing_reason": None,
            }
        for key, value in context.items():
            self._execution[key] = copy.deepcopy(value)
        return copy.deepcopy(self._execution)

    def _append_event(self, dim: dict, event: dict, *, previous_status: str) -> None:
        event = copy.deepcopy(event)
        event["state_changed"] = bool(event.get("to") != previous_status)
        event.setdefault("availability_changed", False)
        dim["history"].append(event)
        dim["last_change"] = copy.deepcopy(event)
        if event["state_changed"]:
            dim["last_status_change"] = copy.deepcopy(event)
        self._events.append(copy.deepcopy(event))

    def _events_snapshot(self) -> List[dict]:
        # Dimension history already contains init/measurement/failure events;
        # top-level non-dimension events (budget/termination) are appended as
        # they are recorded.
        return copy.deepcopy(self._events)

    # ------------------------------------------------------------------
    # State updates
    # ------------------------------------------------------------------

    def record_measurement(
        self,
        tool: str,
        *,
        evidence_id: str,
        expert: Optional[str] = None,
        token: Optional[dict] = None,
        turn: Optional[int] = None,
    ) -> dict:
        """Record one valid measurement for the tool's capability dimension."""
        binding = self._require_binding(tool)
        dimension = CAPABILITY_DIMENSIONS[binding.capability]
        dim = self._dimensions[dimension]
        previous_status = dim["status"]
        previous_available = self._available_tools(dim)
        evidence_id = str(evidence_id)
        expert_name = expert or binding.source_name

        is_new = binding.call_id not in dim["measured_tools"]
        if is_new:
            dim["measured_tools"].append(binding.call_id)
            measurement = {
                "tool": binding.call_id,
                "expert": expert_name,
                "evidence_id": evidence_id,
                "capability": binding.capability,
                "turn": int(turn) if turn is not None else None,
                "status": "measured",
            }
            quality = _extract_quality(token)
            quality.update({
                "tool": binding.call_id,
                "expert": expert_name,
                "evidence_id": evidence_id,
                "turn": int(turn) if turn is not None else None,
            })
            measurement["quality"] = copy.deepcopy(quality)
            dim["measurements"].append(measurement)
            dim["quality_measurements"].append(quality)
        # A retried failed tool that now returns valid evidence is no longer
        # an unresolved failure; its earlier failure remains in history.
        if binding.call_id in dim["failed_tools"]:
            dim["failed_tools"].remove(binding.call_id)
            for f in dim["failures"]:
                if f.get("tool") == binding.call_id and not f.get("resolved"):
                    f["resolved"] = True
                    f["resolved_by_evidence_id"] = evidence_id
                    f["resolved_at_turn"] = (
                        int(turn) if turn is not None else None)

        new_status = STATUS_MEASURED
        if previous_status != STATUS_MEASURED:
            reason = "valid_measurement"
        else:
            reason = ("additional_measurement" if is_new
                      else "duplicate_measurement_ignored")
        new_available = self._available_tools(dim)
        event = {
            "event": "measurement",
            "turn": int(turn) if turn is not None else None,
            "dimension": dimension,
            "tool": binding.call_id,
            "expert": expert_name,
            "evidence_id": evidence_id,
            "from": previous_status,
            "to": new_status,
            "reason": reason,
            "availability_before": previous_available,
            "availability_after": new_available,
            "availability_changed": previous_available != new_available,
        }
        dim["status"] = new_status
        self._append_event(dim, event, previous_status=previous_status)
        return copy.deepcopy(event)

    def record_failure(
        self,
        tool: str,
        *,
        failure_kind: Optional[str] = None,
        reason: Optional[str] = None,
        expert: Optional[str] = None,
        turn: Optional[int] = None,
    ) -> dict:
        """Record a tool execution failure / loss of availability."""
        binding = self._require_binding(tool)
        dimension = CAPABILITY_DIMENSIONS[binding.capability]
        dim = self._dimensions[dimension]
        previous_status = dim["status"]
        previous_available = self._available_tools(dim)
        expert_name = expert or binding.source_name
        failure = {
            "tool": binding.call_id,
            "expert": expert_name,
            "failure_kind": failure_kind or "execution_error",
            "reason": reason or "",
            "turn": int(turn) if turn is not None else None,
            "resolved": False,
        }
        dim["failures"].append(failure)
        if binding.call_id not in dim["failed_tools"]:
            dim["failed_tools"].append(binding.call_id)
        new_available = self._available_tools(dim)
        if previous_status == STATUS_MEASURED:
            new_status = STATUS_MEASURED
            transition_reason = "measurement_preserved_after_other_tool_failed"
        elif not new_available:
            new_status = STATUS_UNAVAILABLE
            transition_reason = "all_applicable_tools_failed"
        else:
            new_status = STATUS_UNMEASURED
            transition_reason = "tool_failed_other_tools_available"
        event = {
            "event": "failure",
            "turn": int(turn) if turn is not None else None,
            "dimension": dimension,
            "tool": binding.call_id,
            "expert": expert_name,
            "evidence_id": None,
            "from": previous_status,
            "to": new_status,
            "reason": transition_reason,
            "failure_kind": failure_kind or "execution_error",
            "failure_detail": reason or "",
            "availability_before": previous_available,
            "availability_after": new_available,
            "availability_changed": previous_available != new_available,
        }
        dim["status"] = new_status
        self._append_event(dim, event, previous_status=previous_status)
        return copy.deepcopy(event)

    def mark_tool_unavailable(
        self,
        tool: str,
        *,
        reason: str = "tool_unavailable",
        turn: Optional[int] = None,
    ) -> dict:
        """Record an availability change that removes a served tool."""
        binding = self._require_binding(tool)
        dimension = CAPABILITY_DIMENSIONS[binding.capability]
        dim = self._dimensions[dimension]
        previous_status = dim["status"]
        previous_available = self._available_tools(dim)
        if binding.call_id in dim["served_tools"]:
            dim["served_tools"].remove(binding.call_id)
        new_available = self._available_tools(dim)
        if previous_status == STATUS_MEASURED:
            new_status = STATUS_MEASURED
            transition_reason = "measurement_preserved_after_tool_unavailable"
        elif new_available:
            new_status = STATUS_UNMEASURED
            transition_reason = "tool_unavailable_other_tools_available"
        else:
            new_status = STATUS_UNAVAILABLE
            transition_reason = reason or "no_applicable_tools_available"
        event = {
            "event": "availability",
            "turn": int(turn) if turn is not None else None,
            "dimension": dimension,
            "tool": binding.call_id,
            "expert": binding.source_name,
            "evidence_id": None,
            "from": previous_status,
            "to": new_status,
            "reason": transition_reason,
            "availability_before": previous_available,
            "availability_after": new_available,
            "availability_changed": previous_available != new_available,
        }
        dim["status"] = new_status
        self._append_event(dim, event, previous_status=previous_status)
        return copy.deepcopy(event)

    def record_budget_exhausted(
        self,
        *,
        reason: str = "budget_exhausted",
        turn: Optional[int] = None,
        details: Optional[dict] = None,
    ) -> dict:
        """Record budget exhaustion without changing either dimension state."""
        self._budget = {
            "exhausted": True,
            "reason": reason,
            "turn": int(turn) if turn is not None else self._budget.get("turn"),
            "details": copy.deepcopy(details or {}),
        }
        event = {
            "event": "budget_exhausted",
            "turn": self._budget.get("turn"),
            "dimension": None,
            "tool": None,
            "expert": None,
            "evidence_id": None,
            "from": None,
            "to": None,
            "reason": reason,
            "details": copy.deepcopy(details or {}),
            "state_changed": False,
            "availability_changed": False,
        }
        self._events.append(copy.deepcopy(event))
        return copy.deepcopy(event)

    def record_termination(
        self,
        reason: Optional[str],
        *,
        turn: Optional[int] = None,
        verdict_status: Optional[str] = None,
        format_failure: bool = False,
        budget_exhausted: Optional[bool] = None,
        details: Optional[dict] = None,
    ) -> dict:
        """Record the actual session termination reason separately from state."""
        if budget_exhausted:
            if not self._budget.get("exhausted"):
                self.record_budget_exhausted(
                    reason="budget_exhausted", turn=turn, details=details)
        self._termination = {
            "reason": reason,
            "turn": int(turn) if turn is not None else None,
            "verdict_status": verdict_status,
            "format_failure": bool(format_failure),
            "details": copy.deepcopy(details or {}),
        }
        event = {
            "event": "termination",
            "turn": int(turn) if turn is not None else None,
            "dimension": None,
            "tool": None,
            "expert": None,
            "evidence_id": None,
            "from": None,
            "to": None,
            "reason": reason,
            "verdict_status": verdict_status,
            "format_failure": bool(format_failure),
            "state_changed": False,
            "availability_changed": False,
        }
        self._events.append(copy.deepcopy(event))
        return copy.deepcopy(event)

    # ------------------------------------------------------------------
    # Queries / audit interfaces
    # ------------------------------------------------------------------

    def status(self, dimension: str) -> str:
        if dimension not in self._dimensions:
            raise InvestigationStateError(f"unknown dimension: {dimension!r}")
        return self._dimensions[dimension]["status"]

    def is_measured(self, dimension: str) -> bool:
        return self.status(dimension) == STATUS_MEASURED

    def has_remaining_tools(self, dimension: str) -> bool:
        if dimension not in self._dimensions:
            raise InvestigationStateError(f"unknown dimension: {dimension!r}")
        return bool(self._available_tools(self._dimensions[dimension]))

    def can_retest(self, dimension: str, *, budget_exhausted: Optional[bool] = None) -> bool:
        """Whether another applicable measurement could still be taken.

        This is a capability/budget fact only; whether another measurement is
        *needed* remains the MLLM's decision.
        """
        budget = self._budget.get("exhausted", False) if budget_exhausted is None else budget_exhausted
        return bool(self.has_remaining_tools(dimension) and not budget)

    def dimension_snapshot(self, dimension: str, *,
                           budget_exhausted: Optional[bool] = None,
                           termination_reason: Optional[str] = None,
                           include_history: bool = True) -> dict:
        if dimension not in self._dimensions:
            raise InvestigationStateError(f"unknown dimension: {dimension!r}")
        dim = self._dimensions[dimension]
        budget = (self._budget.get("exhausted", False)
                  if budget_exhausted is None else bool(budget_exhausted))
        unused = self._available_tools(dim)
        available = self._phase_callable_tools(dim, budget=budget)
        term = (termination_reason if termination_reason is not None
                else self._termination.get("reason"))

        supports: List[str] = []
        reliabilities: List[float] = []
        strengths: List[float] = []
        for q in dim["quality_measurements"]:
            supports.extend(_supports_for_quality(q))
            rel = _number(q.get("reliability"))
            if rel is not None:
                reliabilities.append(rel)
            for key in ("candidate_reliabilities",):
                for v in q.get(key) or []:
                    num = _number(v)
                    if num is not None:
                        reliabilities.append(num)
            strength = _number(q.get("strength"))
            if strength is not None:
                strengths.append(strength)
        norm_supports = {s.strip().lower() for s in supports}
        conflict = bool(norm_supports & _POSITIVE_SUPPORTS) and bool(
            norm_supports & _NEGATIVE_SUPPORTS)
        quality = {
            "separate_from_status": True,
            "note": "证据质量仅并行记录；低可靠性/低响应/专家冲突不改变 Measured 状态",
            "measurements": copy.deepcopy(dim["quality_measurements"]),
            "supports": sorted(set(supports)),
            "reliabilities": [round(v, 4) for v in reliabilities],
            "strengths": [round(v, 4) for v in strengths],
            "conflict_observed": conflict,
            "low_reliability_observed": any(
                v < QUALITY_RELIABILITY_REFERENCE for v in reliabilities),
        }
        # §14.170: expose the four requested observable states explicitly
        # while preserving the historical three-value status field.
        unmeasured_flag = bool(dim["status"] == STATUS_UNMEASURED)
        measured_flag = bool(dim["status"] == STATUS_MEASURED)
        failure_flag = bool(dim["failed_tools"])
        unavailable_flag = bool(dim["status"] == STATUS_UNAVAILABLE and not failure_flag)
        if measured_flag:
            status_detail = ("measured_with_partial_failure" if failure_flag
                             else "measured")
        elif failure_flag and not available:
            status_detail = "measurement_failure"
        elif failure_flag:
            status_detail = "unmeasured_with_measurement_failure"
        elif unavailable_flag:
            status_detail = "tool_unavailable"
        else:
            status_detail = "unmeasured"
        latest_candidates: List[dict] = []
        latest_spatial_relations: List[dict] = []
        for q in reversed(dim["quality_measurements"]):
            if not latest_spatial_relations and q.get("candidate_spatial_relations"):
                latest_spatial_relations = copy.deepcopy(
                    q["candidate_spatial_relations"])
            if q.get("candidate_regions") and not latest_candidates:
                latest_candidates = copy.deepcopy(q["candidate_regions"])
            if latest_candidates and latest_spatial_relations:
                break
        out = {
            "dimension": dimension,
            "capability": dim["capability"],
            "status": dim["status"],
            "status_detail": status_detail,
            "measurement_flags": {
                "unmeasured": unmeasured_flag,
                "measured": measured_flag,
                "measurement_failure": failure_flag,
                "tool_unavailable": unavailable_flag,
            },
            # §14.170: whether measured evidence is sufficient for a definite
            # conclusion cannot be decided from the tracker alone.  Keep this
            # explicit and unknown rather than guessing from scores.
            "evidence_sufficiency": "unknown",
            "evidence_sufficiency_note": (
                "Tracker records measurement state only; sufficiency for a "
                "determinate verdict is not inferred from tracker state."),
            "measured_tools": list(dim["measured_tools"]),
            "measured_experts": [m.get("expert") for m in dim["measurements"]],
            "measurements": copy.deepcopy(dim["measurements"]),
            "candidate_regions": latest_candidates,
            "candidate_ids": [item.get("candidate_id") for item in latest_candidates
                              if isinstance(item, dict) and item.get("candidate_id")],
            "candidate_sources": {
                str(item.get("candidate_id")): list(item.get("sources") or [])
                for item in latest_candidates
                if isinstance(item, dict) and item.get("candidate_id")},
            "spatial_relations": latest_spatial_relations,
            "failed_tools": list(dim["failed_tools"]),
            "failed_experts": [self._served[t].source_name
                               for t in dim["failed_tools"]
                               if t in self._served],
            "failures": copy.deepcopy(dim["failures"]),
            # §14.146: unused_tools = not yet measured/failed regardless of
            # phase; available_tools = immediately callable under the current
            # phase/permission/budget context (identical when no context).
            "unused_tools": list(unused),
            "unused_experts": [self._served[t].source_name
                               for t in unused if t in self._served],
            "has_unused_tools": bool(unused),
            "available_tools": available,
            "available_experts": [self._served[t].source_name
                                  for t in available if t in self._served],
            "immediately_callable_tools": list(available),
            "served_tools": list(dim["served_tools"]),
            "served_experts": [self._served[t].source_name
                               for t in dim["served_tools"]
                               if t in self._served],
            "last_change": copy.deepcopy(dim["last_change"]),
            "last_status_change": copy.deepcopy(dim["last_status_change"]),
            "can_retest": bool(available and not budget),
            "budget_exhausted": bool(budget),
            "termination_reason": term,
            "evidence_quality": quality,
        }
        if include_history:
            out["history"] = copy.deepcopy(dim["history"])
        return out

    def reconcile(
        self,
        *,
        evidence_chain: Optional[Sequence[dict]] = None,
        measured_sources: Optional[Mapping[str, str]] = None,
        failed_sources: Optional[Iterable[str]] = None,
    ) -> dict:
        """Compare tracked tools with controller facts/evidence tokens."""
        mismatches: List[dict] = []
        failed_list = list(failed_sources) if failed_sources is not None else None
        expected_measured: Dict[str, List[str]] = {"global": [], "local": []}
        expected_failed: Dict[str, List[str]] = {"global": [], "local": []}
        for token in evidence_chain or []:
            if not isinstance(token, dict):
                continue
            name = token.get("call_id") or token.get("source")
            if not name:
                continue
            binding = (self.registry.binding(str(name))
                       or self.registry.binding_for_source(str(name)))
            if binding is None or binding.capability not in CAPABILITY_DIMENSIONS:
                continue
            dim = CAPABILITY_DIMENSIONS[binding.capability]
            if token.get("status", "measured") == "failed":
                if binding.call_id not in expected_failed[dim]:
                    expected_failed[dim].append(binding.call_id)
            else:
                if binding.call_id not in expected_measured[dim]:
                    expected_measured[dim].append(binding.call_id)
        if measured_sources is not None:
            for source, evidence_id in measured_sources.items():
                binding = self.registry.binding_for_source(str(source))
                if binding is None or binding.capability not in CAPABILITY_DIMENSIONS:
                    continue
                dim = CAPABILITY_DIMENSIONS[binding.capability]
                if binding.call_id not in expected_measured[dim]:
                    expected_measured[dim].append(binding.call_id)
        if failed_list is not None:
            for source in failed_list:
                binding = self.registry.binding_for_source(str(source))
                if binding is None or binding.capability not in CAPABILITY_DIMENSIONS:
                    continue
                dim = CAPABILITY_DIMENSIONS[binding.capability]
                if binding.call_id not in expected_failed[dim]:
                    expected_failed[dim].append(binding.call_id)
        for dimension in DIMENSION_CAPABILITIES:
            dim = self._dimensions[dimension]
            exp_m = sorted(set(expected_measured[dimension]))
            exp_f = sorted(set(expected_failed[dimension]))
            act_m = sorted(set(dim["measured_tools"]))
            act_f = sorted(set(dim["failed_tools"]))
            if exp_m != act_m:
                mismatches.append({
                    "dimension": dimension,
                    "kind": "measured_tools",
                    "expected": exp_m,
                    "actual": act_m,
                })
            if exp_f != act_f:
                mismatches.append({
                    "dimension": dimension,
                    "kind": "failed_tools",
                    "expected": exp_f,
                    "actual": act_f,
                })
        return {
            "consistent": not mismatches,
            "mismatches": mismatches,
            "checked_evidence_tokens": len(evidence_chain or []),
            "checked_measured_sources": (
                len(measured_sources) if measured_sources is not None else None),
            "checked_failed_sources": (
                len(failed_list) if failed_list is not None else None),
        }

    def snapshot(
        self,
        *,
        budget_exhausted: Optional[bool] = None,
        termination_reason: Optional[str] = None,
        turn: Optional[int] = None,
        evidence_chain: Optional[Sequence[dict]] = None,
        measured_sources: Optional[Mapping[str, str]] = None,
        failed_sources: Optional[Iterable[str]] = None,
        include_history: bool = True,
    ) -> dict:
        """Return the JSON-serializable independent investigation record."""
        budget = (self._budget.get("exhausted", False)
                  if budget_exhausted is None else bool(budget_exhausted))
        term = (termination_reason if termination_reason is not None
                else self._termination.get("reason"))
        snap = {
            "schema": SCHEMA,
            "turn": int(turn) if turn is not None else self._turn,
            "global_investigation": self.dimension_snapshot(
                "global", budget_exhausted=budget,
                termination_reason=term, include_history=include_history),
            "local_investigation": self.dimension_snapshot(
                "local", budget_exhausted=budget,
                termination_reason=term, include_history=include_history),
            "budget": {
                "exhausted": bool(budget),
                "reason": self._budget.get("reason"),
                "turn": self._budget.get("turn"),
                "details": copy.deepcopy(self._budget.get("details") or {}),
            },
            "termination": copy.deepcopy(self._termination),
            "served_tools": {
                "global": list(self._dimensions["global"]["served_tools"]),
                "local": list(self._dimensions["local"]["served_tools"]),
            },
        }
        if termination_reason is not None:
            snap["termination"]["reason"] = termination_reason
        if self._execution is not None:
            snap["execution_context"] = copy.deepcopy(self._execution)
        if include_history:
            snap["history"] = self._events_snapshot()
        if evidence_chain is not None or measured_sources is not None or failed_sources is not None:
            snap["consistency"] = self.reconcile(
                evidence_chain=evidence_chain,
                measured_sources=measured_sources,
                failed_sources=failed_sources)
        return snap

    # ------------------------------------------------------------------
    # Interfaces intended for §14.146 (not called by prompts in §14.145)
    # ------------------------------------------------------------------

    def prompt_state_lines(self, *, budget_exhausted: Optional[bool] = None) -> Dict[str, str]:
        """Return compact status lines for a future prompt builder to consume.

        §14.145 deliberately does not feed these lines into the current
        prompt; they are provided as a stable interface for the next stage.
        """
        snap = self.snapshot(budget_exhausted=budget_exhausted,
                             include_history=False)
        out: Dict[str, str] = {}
        for dimension in ("global", "local"):
            d = snap[f"{dimension}_investigation"]
            parts = [f"{dimension}_investigation: {d['status']}"]
            parts.append("measured=" + (",".join(d["measured_tools"]) or "none"))
            callable_tools = list(d.get("available_tools") or [])
            if d["status"] == STATUS_MEASURED:
                if callable_tools:
                    parts.append("available_for_review=" + ",".join(callable_tools))
            else:
                parts.append("available=" + (",".join(callable_tools) or "none"))
            if set(d.get("unused_tools") or []) != set(callable_tools):
                parts.append("unused=" + (",".join(d["unused_tools"]) or "none"))
            if d["failed_tools"]:
                parts.append("failed=" + ",".join(d["failed_tools"]))
            parts.append(f"can_retest={str(d['can_retest']).lower()}")
            out[dimension] = "; ".join(parts)
        return out

    def prompt_state_block(self, *, phase: str = "investigation",
                           allowed_actions: Optional[Sequence[str]] = None,
                           budget_context: Optional[Mapping[str, Any]] = None
                           ) -> str:
        """Multi-line objective state block for the §14.146 phase prompts.

        Deliberately reports only measurement facts; it never states that
        evidence is sufficient, supports a label, or recommends a verdict.
        """
        snap = self.snapshot(include_history=False)
        phase_labels = {
            "investigation": "调查",
            "verdict": "正式裁决",
            "formal_verdict": "正式裁决",
            "review": "复核",
        }
        lines: List[str] = []
        for dimension in ("global", "local"):
            d = snap[f"{dimension}_investigation"]
            callable_tools = list(d.get("available_tools") or [])
            segments = [
                f"{dimension}_investigation: {d['status']}",
                "measured: " + (",".join(d["measured_tools"]) or "none"),
            ]
            if d["status"] == STATUS_MEASURED:
                # Once a capability has a valid measurement, remaining experts
                # of the same capability are optional review resources, not
                # unfinished tasks.
                if callable_tools:
                    segments.append(
                        "available_for_review: " + ",".join(callable_tools))
            else:
                segments.append(
                    "available: " + (",".join(callable_tools) or "none"))
            if set(d.get("unused_tools") or []) != set(callable_tools):
                # Keep the authoritative never-tried record visible when some
                # tools are not callable in the current phase/permission.
                segments.append(
                    "unused: " + (",".join(d["unused_tools"]) or "none"))
            if d["failed_tools"]:
                segments.append("failed: " + ",".join(d["failed_tools"]))
            lines.append("; ".join(segments))
        if phase:
            lines.append("当前阶段：" + phase_labels.get(phase, phase))
        if allowed_actions:
            lines.append("当前允许动作：" + " / ".join(allowed_actions))
        if budget_context:
            exp_rem = budget_context.get("expert_calls_remaining")
            exp_lim = budget_context.get("expert_calls_limit")
            turn_rem = budget_context.get("model_turns_remaining")
            turn_lim = budget_context.get("model_turns_limit")
            if exp_rem is not None or exp_lim is not None:
                lines.append(
                    f"预算：专家调用剩余 {exp_rem if exp_rem is not None else '?'}"
                    f"/{exp_lim if exp_lim is not None else '?'}")
            if turn_rem is not None or turn_lim is not None:
                lines.append(
                    f"预算：模型轮次剩余 {turn_rem if turn_rem is not None else '?'}"
                    f"/{turn_lim if turn_lim is not None else '?'}")
        lines.append("说明：调查状态只客观记录是否获得有效测量；"
                     "Measured 不代表证据充分或支持任何标签。请分别考虑两个调查目标"
                     "（总体真实性；局部内容编辑及定位），并对每个目标区分：已测量"
                     "且有充分证据 / 已测量但证据仍有歧义 / 尚未测量 / 工具不可用或"
                     "测量失败。available_for_review 表示同类中尚未测量且当前可调用"
                     "的专家，仅供确有具体疑点时自主复核，并非必须完成的任务，也不"
                     "构成强制调用配额。结束调查时请在 finish_investigation 中分别"
                     "说明两目标证据及仍未测/未决目标为何剩余工具无法提供足以改变"
                     "判断或定位的新信息；不得把尚未调查局部写成未发现局部编辑，"
                     "总体 Fake 已成立也不是忽略局部目标的唯一依据。")
        return "\n".join(lines)

    def audit_trail(self) -> List[dict]:
        return self._events_snapshot()

    @classmethod
    def replay(
        cls,
        registry: CapabilityRegistry,
        served_tools: Optional[Any],
        events: Iterable[dict],
        *,
        budget_exhausted: bool = False,
        termination_reason: Optional[str] = None,
    ) -> "InvestigationTracker":
        """Rebuild a tracker from a recorded event sequence (offline replay)."""
        tracker = cls(registry, served_tools)
        for event in events or []:
            if not isinstance(event, dict):
                continue
            kind = event.get("event")
            if kind == "measurement":
                tracker.record_measurement(
                    event.get("tool"), evidence_id=event.get("evidence_id") or "",
                    expert=event.get("expert"), token=event.get("token"),
                    turn=event.get("turn"))
            elif kind == "failure":
                tracker.record_failure(
                    event.get("tool"),
                    failure_kind=event.get("failure_kind"),
                    reason=event.get("reason") or event.get("failure_detail"),
                    expert=event.get("expert"), turn=event.get("turn"))
            elif kind == "availability":
                tracker.mark_tool_unavailable(
                    event.get("tool"), reason=event.get("reason") or "tool_unavailable",
                    turn=event.get("turn"))
            elif kind == "budget_exhausted":
                tracker.record_budget_exhausted(
                    reason=event.get("reason") or "budget_exhausted",
                    turn=event.get("turn"), details=event.get("details"))
        if budget_exhausted:
            tracker.record_budget_exhausted(
                reason=termination_reason or "budget_exhausted")
        if termination_reason is not None:
            tracker.record_termination(
                termination_reason, budget_exhausted=budget_exhausted)
        return tracker


def default_served_tools(registry: CapabilityRegistry,
                         tool_ids: Optional[Iterable[str]] = None) -> Dict[str, str]:
    """Convenience helper mapping registry call IDs to source names."""
    wanted = list(tool_ids) if tool_ids is not None else [
        binding.call_id for binding in registry.tools if not binding.legacy]
    out: Dict[str, str] = {}
    for name in wanted:
        binding = registry.binding(name)
        if binding is not None and not binding.legacy:
            out[binding.call_id] = binding.source_name
    return out


def extract_investigation_record_fields(
    meta_or_result: Optional[dict],
) -> Dict[str, Any]:
    """Extract stable top-level fields for evaluation records/runners."""
    data = meta_or_result or {}
    state = data.get("investigation_state")
    if not isinstance(state, dict):
        state = {}
    abstention = data.get("abstention_reasons")
    if not isinstance(abstention, dict):
        abstention = {}
    overall = abstention.get("overall") or {}
    local = abstention.get("local") or {}
    return {
        "global_investigation": state.get("global_investigation"),
        "local_investigation": state.get("local_investigation"),
        "investigation_state": state or None,
        "abstention_reasons": abstention or None,
        "abstention_reason_overall": overall.get("primary_reason"),
        "abstention_reason_local": local.get("primary_reason"),
        "abstention_kind_overall": overall.get("abstention_kind"),
        "abstention_kind_local": local.get("abstention_kind"),
        "abstention_category_overall": overall.get("upper_category"),
        "abstention_category_local": local.get("upper_category"),
        "investigation_events": state.get("events") or data.get(
            "investigation_events"),
        "investigation_targets": state.get("investigation_targets"),
        "first_verdict_attempt": state.get("first_verdict_attempt")
        or data.get("first_verdict_attempt"),
        "spatial_evidence_audit": data.get("spatial_evidence_audit"),
    }
