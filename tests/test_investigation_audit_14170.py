"""§14.170 read-only investigation state, abstention and spatial audit tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from experts.capabilities import load_registry
from state_machine.abstention_reasons import (
    REASON_CODES,
    UPPER_CATEGORY_CODES,
    classify_abstention_reasons,
    classify_dimension,
)
from state_machine.controller import ForensicStateMachine
from state_machine.investigation_audit import audit_from_trace
from state_machine.investigation_state import (
    STATUS_MEASURED,
    STATUS_UNAVAILABLE,
    STATUS_UNMEASURED,
    InvestigationTracker,
    default_served_tools,
)
from state_machine.spatial_evidence_audit import audit_spatial_evidence
from tests.test_deep_local_hint import _Expert, _Scripted
from tests.test_final_verdict_validation_deepbase import CALL_TRUFOR, FAKE_T
from utils.logger import SessionLogger


def _tracker():
    return InvestigationTracker(load_registry(), {
        "probe": "probe_dino_expert",
        "trufor": "trufor_expert",
        "pim": "pim_expert",
    })


def test_tracker_records_two_targets_four_observable_states_and_unknown_sufficiency():
    t = _tracker()
    snap = t.snapshot()
    g = snap["global_investigation"]
    l = snap["local_investigation"]
    assert g["status"] == STATUS_UNMEASURED
    assert g["status_detail"] == "unmeasured"
    assert l["status"] == STATUS_UNMEASURED
    assert g["measurement_flags"] == {
        "unmeasured": True, "measured": False,
        "measurement_failure": False, "tool_unavailable": False}
    assert g["evidence_sufficiency"] == "unknown"
    assert l["evidence_sufficiency"] == "unknown"
    assert g["available_tools"] == ["probe"]
    assert l["available_tools"] == ["trufor", "pim"]

    # failure with other local tool available
    t.record_failure("trufor", failure_kind="timeout", reason="mock timeout", turn=1)
    l = t.snapshot()["local_investigation"]
    assert l["status"] == STATUS_UNMEASURED
    assert l["status_detail"] == "unmeasured_with_measurement_failure"
    assert l["measurement_flags"]["measurement_failure"] is True
    assert l["available_tools"] == ["pim"]
    assert l["evidence_sufficiency"] == "unknown"

    # remaining tool unavailable -> tool_unavailable; measured remains measured
    t2 = _tracker()
    t2.record_failure("trufor", reason="f1", turn=1)
    t2.record_failure("pim", reason="f2", turn=2)
    l2 = t2.snapshot()["local_investigation"]
    assert l2["status"] == STATUS_UNAVAILABLE
    assert l2["status_detail"] == "measurement_failure"
    assert l2["measurement_flags"]["measurement_failure"] is True

    t3 = _tracker()
    t3.record_measurement(
        "pim", evidence_id="E-pim", token={
            "raw_metric": 0.91,
            "candidate_regions": [{
                "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 300, 300],
                "mean_response": 0.91, "sources": ["pim"],
                "per_source": {"pim": {"evidence_id": "E-pim", "mean_response": 0.91}},
            }],
        })
    l3 = t3.snapshot()["local_investigation"]
    assert l3["status"] == STATUS_MEASURED
    assert l3["status_detail"] == "measured"
    assert l3["candidate_ids"] == ["c1"]
    assert l3["candidate_regions"][0]["per_source"]["pim"]["mean_response"] == 0.91
    # PIM has no independent reliability map; tracker must not fabricate one.
    assert l3["candidate_regions"][0].get("reliability") is None
    assert l3["evidence_quality"]["measurements"][0]["candidate_regions"][0]["per_source"]["pim"].get("reliability") is None


def test_default_served_tools_and_tracker_snapshot_are_read_only():
    registry = load_registry()
    served = default_served_tools(registry, ["probe", "trufor", "pim"])
    assert served == {"probe": "probe_dino_expert", "trufor": "trufor_expert",
                      "pim": "pim_expert"}
    t = InvestigationTracker(registry, served)
    before = json.dumps(t.snapshot(), sort_keys=True, ensure_ascii=False)
    _ = t.snapshot(include_history=True)
    after = json.dumps(t.snapshot(), sort_keys=True, ensure_ascii=False)
    assert before == after
    assert "prompt_state_block" in dir(t)  # interface retained, not called by main


def test_abstention_upper_categories_subreasons_and_unknown():
    t = _tracker()
    snap = t.snapshot()
    # unfinished investigation: local unmeasured
    a = classify_abstention_reasons(
        overall_label="Fake", local_label="Uncertain",
        investigation_state=snap, verdict_status="model_concluded",
        halting_reason="model_concluded", model_reasoning="局部尚无测量。")
    assert a["local"]["primary_reason"] == "unmeasured"
    assert a["local"]["upper_category"] == "unfinished_investigation"
    assert a["overall"]["abstention_kind"] == "none"
    assert a["overall"]["upper_category"] is None
    assert set(REASON_CODES) >= {"unmeasured", "measurement_failure",
                                 "tool_unavailable", "low_reliability",
                                 "conflicting_evidence", "ambiguous_response",
                                 "insufficient_coverage", "budget_exhausted",
                                 "format_failure", "other"}
    assert set(UPPER_CATEGORY_CODES) == {
        "unfinished_investigation", "insufficient_evidence",
        "conflicting_evidence", "system_execution_failure", "unknown"}

    # measured + low reliability / high response low reliability
    t.record_measurement("trufor", evidence_id="E-t")
    measured = t.snapshot()
    ev = {
        "local_measurement_present": True, "trufor_measured": True,
        "strong_local_candidate_present": True,
        "high_response_low_reliability_present": True,
        "low_response_present": False,
        "evidence_ids": ["E-t"],
    }
    b = classify_dimension(
        dimension="local", final_label="Uncertain",
        dimension_state=measured["local_investigation"],
        verdict_status="model_concluded", halting_reason="model_concluded",
        model_reasoning="高响应区域同区可靠性不足，证据存在冲突，异常区域性质不明确。",
        model_report="TruFor 高响应但可靠性中等，与 PIM 结果不一致。",
        evidence_audit=ev)
    assert b["upper_category"] == "insufficient_evidence"
    codes = {r["code"] for r in b["reasons"]}
    assert {"low_reliability", "conflicting_evidence",
            "ambiguous_response"} <= codes
    subs = {r["code"] for r in b["subreasons"]}
    assert {"high_response_low_reliability",
            "measured_but_ambiguous_nature",
            "trufor_pim_conflict"} <= subs
    assert b["evidence_conditions"]["strong_local_candidate_present"] is True
    assert b["evidence_conditions"]["high_response_low_reliability_present"] is True
    assert b["secondary_reasons"]

    # explicit visual-only abstention with strong evidence
    c = classify_dimension(
        dimension="local", final_label="Uncertain",
        dimension_state=measured["local_investigation"],
        verdict_status="model_concluded", halting_reason="model_concluded",
        model_reasoning="虽然专家给出高响应，但肉眼未发现异常，外观自然。",
        evidence_audit={"local_measurement_present": True,
                        "strong_local_candidate_present": True,
                        "trufor_measured": True, "evidence_ids": ["E-t"]})
    subs_c = {r["code"] for r in c["subreasons"]}
    assert "strong_reliable_evidence_unadopted_visual_only" in subs_c

    # PROBE vs visual conflict / local expert vs visual conflict
    d = classify_dimension(
        dimension="overall", final_label="Uncertain",
        dimension_state=measured["global_investigation"],
        verdict_status="model_concluded", halting_reason="model_concluded",
        model_reasoning="PROBE 低分但视觉观察有局部异常；TruFor 低响应但原图可见疑点。")
    subs_d = {r["code"] for r in d["subreasons"]}
    assert "probe_visual_conflict" in subs_d
    # Local-only sub-reasons stay on the local dimension.
    assert "local_expert_visual_conflict" not in subs_d
    d_local = classify_dimension(
        dimension="local", final_label="Uncertain",
        dimension_state=measured["local_investigation"],
        verdict_status="model_concluded", halting_reason="model_concluded",
        model_reasoning="PROBE 低分但视觉观察有局部异常；TruFor 低响应但原图可见疑点。")
    subs_d_local = {r["code"] for r in d_local["subreasons"]}
    assert "local_expert_visual_conflict" in subs_d_local
    assert "probe_visual_conflict" not in subs_d_local

    # unknown fallback when measured but no cue
    e = classify_dimension(
        dimension="local", final_label="Uncertain",
        dimension_state=measured["local_investigation"],
        verdict_status="model_concluded", halting_reason="model_concluded",
        model_reasoning="", model_report="")
    assert e["primary_reason"] == "other"
    assert e["upper_category"] == "unknown"
    assert any(r["code"] == "unknown" for r in e["subreasons"])


def test_system_execution_occurred_vs_caused_and_format_failure():
    t = _tracker()
    t.record_measurement("probe", evidence_id="E-p")
    snap = t.snapshot()
    # A tool failure/format retry occurred, but final Fake/Tampered was formed:
    # not a system-caused abstention.
    a = classify_abstention_reasons(
        overall_label="Fake", local_label="Tampered",
        investigation_state=snap, verdict_status="model_concluded",
        halting_reason="model_concluded", format_failure=False,
        model_reasoning="最终结论成立。", model_report="",
        objective_context={"format_failure_turns": 1, "protocol_violations": 0},
        evidence_audit={"local_measurement_present": False})
    assert a["overall"]["abstention_kind"] == "none"
    assert a["overall"]["system_execution_occurred"] is True
    assert a["overall"]["system_execution_failure"] is False
    assert a["overall"]["system_execution_caused_abstention"] is False
    assert "system_execution_occurred_but_not_causal_for_abstention" in a["overall"]["notes"]

    # No parseable conclusion / validation failure -> system execution failure.
    b = classify_abstention_reasons(
        overall_label="Uncertain", local_label="Uncertain",
        investigation_state=snap, verdict_status="no_parseable_conclusion",
        halting_reason="format_failure", format_failure=True,
        model_reasoning="", model_report="")
    assert b["overall"]["abstention_kind"] == "system_execution_failure"
    assert b["overall"]["upper_category"] == "system_execution_failure"
    assert b["overall"]["system_execution_failure"] is True
    assert b["overall"]["primary_reason"] == "format_failure"
    assert b["local"]["upper_category"] == "system_execution_failure"


def _token(eid, call_id, source, raw_metric, candidates=None, pim_check=None):
    token = {
        "evidence_id": eid, "call_id": call_id, "source": source,
        "capability": "local_manipulation" if call_id in ("trufor", "pim")
        else "whole_image_origin",
        "status": "measured", "raw_metric": raw_metric,
        "support": "Uncertain",
    }
    if candidates is not None:
        token["candidate_regions"] = candidates
    if pim_check is not None:
        token["pim_region_check"] = pim_check
    return token


def test_spatial_audit_roles_relations_expansion_and_adoption_findings():
    trufor_candidate = {
        "candidate_id": "c1", "bbox_normalized_1000": [400, 400, 600, 600],
        "sources": ["trufor"], "mean_response": 0.9, "reliability": 0.8,
        "per_source": {"trufor": {
            "evidence_id": "E-t", "bbox_normalized_1000": [400, 400, 600, 600],
            "mean_response": 0.9, "reliability": 0.8}},
    }
    chain = [_token("E-t", "trufor", "trufor_expert", 0.9,
                    [trufor_candidate])]
    # expanded region with semantic explanation -> explained, not a defect
    verdict_expanded = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [350, 350, 650, 650], "candidate_id": "c1",
            "evidence": ["E-t"],
            "reason": "专家响应覆盖完整物体的边缘与接触面，结合光照和阴影扩展至整个对象"}],
    }
    aud = audit_spatial_evidence(verdict_expanded, "完整对象语义扩展",
                                 chain, [{"from": "gpt",
                                          "value": "Suspected Region: [350, 350, 650, 650]"}])
    codes = aud["summary"]["finding_codes"]
    assert aud["region_roles"]["trufor_candidates"][0]["candidate_id"] == "c1"
    assert aud["region_roles"]["mllm_suspected_regions"][0]["bbox_normalized_1000"] == [350, 350, 650, 650]
    assert aud["region_roles"]["final_suspicious_regions"][0]["bbox_normalized_1000"] == [350, 350, 650, 650]
    # relation between region and candidate exists
    assert any(r["kind"] == "final_region_vs_candidate"
               for r in aud["spatial_relations"])
    # If candidate matches exactly, semantic expansion is not needed; test
    # anchors with a slightly larger region whose IoU < .5 (400x400 vs 300x300
    # is inside; choose thin offset region with coverage).
    cand2 = {
        "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 300, 300],
        "sources": ["trufor"], "mean_response": 0.9, "reliability": 0.8,
        "area_fraction": 0.01,
        "per_source": {"trufor": {
            "evidence_id": "E-t", "bbox_normalized_1000": [100, 100, 300, 300],
            "mean_response": 0.9, "reliability": 0.8}},
    }
    ch2 = [_token("E-t", "trufor", "trufor_expert", 0.9, [cand2])]
    verdict2 = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [0, 0, 350, 350],
            "evidence": ["E-t"],
            "reason": "响应覆盖完整对象，结合边缘接触与光照阴影扩展"}],
    }
    aud2 = audit_spatial_evidence(verdict2, "完整对象", ch2, [])
    assert "semantic_expansion_explained" in aud2["summary"]["finding_codes"]
    verdict3 = json.loads(json.dumps(verdict2))
    verdict3["suspicious_regions"][0]["reason"] = "专家高响应"
    aud3 = audit_spatial_evidence(verdict3, "专家高响应", ch2, [])
    assert "semantic_expansion_unexplained" in aud3["summary"]["finding_codes"]

    # strong candidate not adopted
    verdict_not_adopted = {
        "verdict": "Fake", "local_manipulation": "Uncertain",
        "suspicious_regions": [], "report": "画面自然，未发现异常"}
    aud4 = audit_spatial_evidence(verdict_not_adopted, "画面自然，未发现异常",
                                  ch2, [])
    assert aud4["summary"]["finding_codes"]["strong_candidate_not_adopted"] == 1
    assert aud4["findings"][0]["model_exclusion_excerpt"]


def test_spatial_audit_requested_low_dual_support_and_dual_nonstrong():
    dual_candidate = {
        "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 300, 300],
        "sources": ["trufor", "pim"], "mean_response": 0.7, "reliability": 0.4,
        "area_fraction": 0.04,
        "per_source": {
            "trufor": {"evidence_id": "E-t", "bbox_normalized_1000": [100, 100, 300, 300],
                       "mean_response": 0.7, "reliability": 0.4},
            "pim": {"evidence_id": "E-p", "bbox_normalized_1000": [100, 100, 300, 300],
                    "mean_response": 0.8}},
        "overlap": {"high_response_pixels": 0, "mask_iou": 0.0},
    }
    t = _token("E-t", "trufor", "trufor_expert", 0.7, [dual_candidate])
    p = _token("E-p", "pim", "pim_expert", None, [], pim_check={
        "requested_region": {
            "candidate_id": "c1", "bbox": [100, 100, 300, 300],
            "mean_response": 0.01, "peak_response": 0.05,
            "high_response_fraction": 0.0, "high_response_pixels": 0,
            "same_region_support": False},
        "independent_candidates": ["c4"],
        "actual_high_response": {"bbox_normalized_1000": [700, 700, 900, 900],
                                 "peak_response": 0.95, "high_response_pixels_global": 1000},
    })
    verdict = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [100, 100, 300, 300], "candidate_id": "c1",
            "evidence": ["E-t", "E-p"],
            "reason": "TruFor 与 PIM 在同区共同支持"}],
    }
    aud = audit_spatial_evidence(verdict, "TruFor 与 PIM 在同区共同支持", [t, p], [])
    codes = aud["summary"]["finding_codes"]
    assert codes.get("same_region_support_missing", 0) >= 1 or any(
        f.get("citation_issue_type") == "different_region_cited_as_same_region_support"
        for f in aud["findings"])
    assert codes.get("dual_non_strong_same_region_adopted") == 1
    assert codes.get("requested_region_low_independent_high") == 1
    assert any(f.get("citation_issue_type") ==
               "different_region_cited_as_same_region_support"
               for f in aud["findings"])


def test_runtime_audit_is_read_only_and_trace_replay_matches(tmp_path):
    path = tmp_path / "audit_runtime.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, FAKE_T]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=False,
        candidate_exclusion=False,
    )
    result = fsm.run(str(path), "Fake")
    fv = result["final_verdict"]
    # labels/calls/turns unchanged
    assert fv["verdict"] == "Fake" and fv["local_manipulation"] == "Tampered"
    assert result["expert_call_count"] == 1
    assert result["model_turn_count"] == 2
    # Audit fields remain independent of final_verdict.
    assert "investigation_state" not in fv
    assert "abstention_reasons" not in fv
    assert result.get("investigation_state") is not None
    assert result.get("abstention_reasons") is not None
    assert result.get("spatial_evidence_audit") is not None
    assert result.get("investigation_events")
    assert result["investigation_state"]["local_investigation"]["status"] == "Measured"
    assert result["abstention_reasons"]["local"]["abstention_kind"] == "none"
    # audit fields are not injected into model conversation
    convo_text = json.dumps(result["conversation"], ensure_ascii=False)
    for needle in ("investigation_state", "abstention_reasons",
                   "spatial_evidence_audit", "investigation_events"):
        assert needle not in convo_text
    trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
    assert "investigation_state" in trace["metadata"]
    assert "abstention_reasons" in trace["metadata"]
    # offline replay yields same observable state/labels and events structure
    replayed = audit_from_trace(trace)
    assert replayed["investigation_state"]["local_investigation"]["status"] == "Measured"
    assert replayed["abstention_reasons"]["summary"]["local_abstention_kind"] == "none"
    assert len(replayed["investigation_events"]) == len(result["investigation_events"])
    assert replayed["investigation_state"]["first_verdict_attempt"]["verdict"] == "Fake"


def test_offline_audit_marks_missing_information_without_back_inference():
    trace = {
        "conversations": [],
        "evidence_chain": [{
            "evidence_id": "E-x", "call_id": "trufor", "source": "trufor_expert",
            "capability": "local_manipulation", "status": "measured",
            "raw_metric": 0.9,
        }],
        "metadata": {"model_calls": [], "tool_bindings": {
            "probe": {"expert": "probe_dino_expert", "capability": "whole_image_origin"},
            "trufor": {"expert": "trufor_expert", "capability": "local_manipulation"},
            "pim": {"expert": "pim_expert", "capability": "local_manipulation"}},
            "halting_reason": "model_concluded"},
        "final_verdict": {"verdict": "Uncertain", "local_manipulation": "Uncertain",
                          "verdict_status": "model_concluded", "report": ""},
    }
    aud = audit_from_trace(trace)
    # No conversation evidence delivery -> token is not retroactively treated
    # as measured at the time of the (absent) trajectory.
    assert aud["investigation_state"]["local_investigation"]["status"] == "Unmeasured"
    assert any("unmatched" in str(n) or "evidence_tokens_not_found" in str(n)
               for n in aud["audit_notes"])
    assert aud["investigation_state"]["unmatched_evidence_tokens"] == ["E-x"]
    assert aud["abstention_reasons"]["local"]["primary_reason"] in (
        "unmeasured", "other")


def test_feedback_kind_uses_message_source_and_structured_records():
    from state_machine.investigation_audit import (
        ACTIONABLE_FEEDBACK_KINDS, _feedback_kind,
    )
    normal_state = (
        "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-x）\n"
        "结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决..."
        "局部问题只能由局部能力工具的测量回答。]"
    )
    k = _feedback_kind(normal_state)
    assert k == "investigation_state_note"
    assert k not in ACTIONABLE_FEEDBACK_KINDS
    assert _feedback_kind(
        "[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图...]"
    ) == "evidence_interpretation_hint"
    assert _feedback_kind(
        "[System: 深判局部证据提示：本次 `trufor` ...]"
    ) == "evidence_interpretation_hint"
    merged = (
        "[System: LAST CHECK（同一份结案的复核意见）\n"
        "LAST CHECK（深判结案一致性复核）：...证据覆盖检查..."
    )
    assert _feedback_kind(merged) == "last_check_merged"
    assert _feedback_kind(
        "[System: LAST CHECK（深判证据覆盖复核）：...]"
    ) == "last_check_coverage"
    assert _feedback_kind(
        "[System: LAST CHECK（深判局部结案复核）：...]"
    ) == "last_check_local_closing"
    assert _feedback_kind(
        "[System: LAST CHECK（深判未知复核）：...]",
        metadata={"last_check_checks": [
            {"turn": 3, "kind": "candidate_exclusion"}]}, turn=3
    ) == "last_check_candidate_exclusion"
    assert _feedback_kind(
        "[System: 结案前检查：你的结案以“trufor 尚未调用/未测量”作为主要"
        "原因，但该工具仍在本次会话中可用...]"
    ) == "closing_gap_feedback"
    assert _feedback_kind(
        "[System: 最终裁决一致性校验（优先）：当前正式裁决写 ..."
    ) == "validation_feedback"
    assert _feedback_kind(
        "[System: 输出格式错误 — 未闭合标签"
    ) == "format_correction_feedback"
    assert _feedback_kind(
        "[System: 工具 `trufor` 执行失败（timeout）"
    ) == "tool_failure_feedback"
    assert _feedback_kind(
        "[System: 本次会话不提供 pim。可用工具：probe。]"
    ) == "unavailable_tool_feedback"
    assert _feedback_kind(
        "[System: 工具 `probe` 已在本会话对整图测量过，重复调用被跳过]"
    ) == "duplicate_call_feedback"


def _audit_trace(conversation, evidence_chain, final_verdict=None,
                 extra_metadata=None):
    metadata = {
        "tool_bindings": {
            "probe": {"expert": "probe_dino_expert",
                      "capability": "whole_image_origin"},
            "trufor": {"expert": "trufor_expert",
                       "capability": "local_manipulation"},
            "pim": {"expert": "pim_expert",
                    "capability": "local_manipulation"},
        },
        "available_tools": ["probe", "pim", "trufor"],
        "halting_reason": "model_concluded",
        "model_turn_count": sum(1 for m in conversation if m.get("from") == "gpt"),
        "expert_call_count": sum(
            1 for t in evidence_chain if t.get("status") != "failed"),
        "failed_tool_calls": [],
    }
    if extra_metadata:
        metadata.update(extra_metadata)
    trace = {
        "conversations": conversation,
        "evidence_chain": evidence_chain,
        "metadata": metadata,
        "final_verdict": final_verdict or {
            "verdict": "Fake", "local_manipulation": "Tampered",
            "verdict_status": "model_concluded", "report": ""},
    }
    return audit_from_trace(trace)


def _tok(tool):
    source = {"probe": "probe_dino_expert", "trufor": "trufor_expert",
              "pim": "pim_expert"}[tool]
    cap = ("whole_image_origin" if tool == "probe"
           else "local_manipulation")
    return {"evidence_id": f"E-{tool}", "source": source, "call_id": tool,
            "capability": cap, "status": "measured",
            "raw_metric": 0.9 if tool != "trufor" else 0.95,
            "candidate_regions": []}


def test_call_attribution_is_unified_for_trufor_and_pim():
    conv = [
        {"from": "user", "value": "<image> 请分析"},
        {"from": "gpt", "value": "<planning>先看整体</planning><call_probe></call_probe>"},
        {"from": "user", "value": json.dumps(_tok("probe"))},
        {"from": "user", "value": (
            "[System: 本会话状态 —— 已执行的专家/工具：\n  - probe（E-probe）\n"
            "结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决...]")},
        {"from": "gpt", "value": (
            "<planning>检查局部</planning><reasoning>局部仍缺测量</reasoning>"
            "<call_trufor></call_trufor>")},
        {"from": "user", "value": json.dumps(_tok("trufor"))},
        {"from": "user", "value": (
            "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-trufor）\n"
            "结案前检查：先看哪些问题已有有效测量、哪些仍未解决。]")},
        {"from": "user", "value": (
            "[System: 局部证据复核提示：如果你在同一区域看到具体疑点，"
            "可以调用另一位局部专家复核：`pim`。]")},
        {"from": "user", "value": (
            "[System: 深判局部证据提示：本次 `trufor` 返回主要候选 c1。]")},
        {"from": "gpt", "value": (
            "<planning>需要第二局部意见</planning>"
            "<call_pim></call_pim>")},
        {"from": "user", "value": json.dumps(_tok("pim"))},
        {"from": "user", "value": (
            "[System: 本会话状态 —— 已执行的专家/工具：\n  - pim（E-pim）\n"
            "结案前检查：先看哪些问题已有有效测量、哪些仍未解决。]")},
        {"from": "gpt", "value": (
            "<reasoning>证据充分</reasoning><verdict>"
            + json.dumps({"verdict": "Fake", "local_manipulation": "Tampered",
                          "suspicious_regions": [], "report": "ok"})
            + "</verdict>")},
    ]
    audit = _audit_trace(conv, [_tok("probe"), _tok("trufor"), _tok("pim")])
    reqs = [e for e in audit["investigation_events"]
            if e["kind"] == "expert_request"]
    assert [e["trigger"] for e in reqs] == [
        "first_call", "proactive_investigation", "proactive_investigation"]
    assert reqs[2]["pim_call_role"] == "proactive_review"
    assert all(e["request_status"] == "executed" for e in reqs)
    fb_kinds = [e["feedback_kind"] for e in audit["investigation_events"]
                if e["kind"] == "feedback"]
    assert "closing_gap_feedback" not in fb_kinds
    assert fb_kinds.count("investigation_state_note") == 3
    assert fb_kinds.count("evidence_interpretation_hint") == 2


def test_call_attribution_last_check_post_verdict_and_correction():
    verdict = ("<reasoning>暂定</reasoning><verdict>"
               + json.dumps({"verdict": "Uncertain",
                             "local_manipulation": "Uncertain",
                             "suspicious_regions": [], "report": "uncertain"})
               + "</verdict>")
    # --- LAST CHECK triggered retest + post-verdict autonomous call ---
    conv = [
        {"from": "user", "value": "<image>"},
        {"from": "gpt", "value": "<planning>整体</planning><call_probe></call_probe>"},
        {"from": "user", "value": json.dumps(_tok("probe"))},
        {"from": "gpt", "value": verdict},
        {"from": "user", "value": (
            "[System: LAST CHECK（深判证据覆盖复核）：局部未测量，请先输出"
            "一个局部 <call_x> 再结案。]")},
        {"from": "gpt", "value": "<planning>补测</planning><call_trufor></call_trufor>"},
        {"from": "user", "value": json.dumps(_tok("trufor"))},
        {"from": "user", "value": (
            "[System: 本会话状态 —— 已执行的专家/工具：\n  - trufor（E-trufor）\n"
            "结案前检查：先看哪些问题已有有效测量、哪些仍未解决。]")},
        {"from": "gpt", "value": "<planning>自主复核</planning><call_pim></call_pim>"},
        {"from": "user", "value": json.dumps(_tok("pim"))},
    ]
    audit = _audit_trace(conv, [_tok("probe"), _tok("trufor"), _tok("pim")])
    reqs = [e for e in audit["investigation_events"]
            if e["kind"] == "expert_request"]
    assert [e["trigger"] for e in reqs] == [
        "first_call", "last_check_retest", "post_verdict_autonomous"]
    assert reqs[2]["pim_call_role"] == "post_verdict_review"
    assert reqs[1]["executed"] and reqs[2]["executed"]

    # --- correction retest (output format feedback) ---
    conv_corr = [
        {"from": "user", "value": "<image>"},
        {"from": "gpt", "value": "<planning>整体</planning><call_probe></call_probe>"},
        {"from": "user", "value": json.dumps(_tok("probe"))},
        {"from": "gpt", "value": verdict},
        {"from": "user", "value": "[System: 输出格式错误 — 缺少闭合标签"},
        {"from": "gpt", "value": "<planning>补测</planning><call_trufor></call_trufor>"},
        {"from": "user", "value": json.dumps(_tok("trufor"))},
    ]
    audit_corr = _audit_trace(conv_corr, [_tok("probe"), _tok("trufor")])
    corr_reqs = [e for e in audit_corr["investigation_events"]
                 if e["kind"] == "expert_request"]
    assert corr_reqs[1]["trigger"] == "correction_retest"
    assert corr_reqs[1]["call_attribution"] == "correction_triggered"


def test_request_outcome_distinguishes_executed_duplicate_unavailable_unexecuted():
    conv = [
        {"from": "user", "value": "<image>"},
        # illustrative tags inside planning/reasoning are not requests
        {"from": "gpt", "value": (
            "<planning>示例 <call_pim></call_pim></planning>"
            "<reasoning>示意 <call_probe></call_probe></reasoning>"
            "<call_trufor></call_trufor>")},
        {"from": "user", "value": json.dumps(_tok("trufor"))},
        {"from": "gpt", "value": "<planning>重复</planning><call_trufor></call_trufor>"},
        {"from": "gpt", "value": "<planning>不提供</planning><call_extra_tool></call_extra_tool>"},
        {"from": "gpt", "value": "<planning>未执行</planning><call_pim></call_pim>"},
    ]
    audit = _audit_trace(
        conv, [_tok("trufor")],
        extra_metadata={"available_tools": ["probe", "pim", "trufor", "extra_tool"]})
    events = audit["investigation_events"]
    reqs = [e for e in events if e["kind"] == "expert_request"]
    assert len(reqs) == 2  # only trufor and pim; illustrative/notserved not requests
    assert [e["tool"] for e in reqs] == ["trufor", "pim"]
    assert reqs[0]["request_status"] == "executed"
    assert reqs[1]["request_status"] == "unexecuted"
    assert any(e["kind"] == "duplicate_call_skipped" for e in events)
    assert any(e["kind"] == "unavailable_tool_request" for e in events)
    ts = audit["investigation_state"]["timeline_summary"]
    assert ts["request_status_counts"]["executed"] == 1
    assert ts["request_status_counts"]["unexecuted"] == 1
    assert ts["duplicate_calls_skipped"] == 1
    assert ts["unavailable_tool_requests"] == 1
