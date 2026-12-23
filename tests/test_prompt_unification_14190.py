"""§14.190 prompt/validation unification targeted checks."""

from __future__ import annotations

import hashlib
import json

from experts.capabilities import load_registry
from mllm.message_builder import (
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
    build_forensic_prompt,
)
from state_machine.candidate_policy import (
    CANDIDATE_EVIDENCE_POLICY_CN,
    CANDIDATE_EVIDENCE_POLICY_EN,
    PIM_STRONG_MEAN_RESPONSE,
    TRUFOR_STRONG_MEAN_RESPONSE,
    TRUFOR_STRONG_RELIABILITY,
)
from state_machine.controller import ForensicStateMachine
from state_machine.evidence_tokenizer import EvidenceTokenizer
from state_machine.validation_pipeline import (
    evaluate_objective_facts,
    validate_measurement_state,
)
from utils.coverage import coverage_issues

SERVED = ["probe_dino_expert", "trufor_expert", "pim_expert"]
TOOLS = {"probe_dino_expert": "probe", "trufor_expert": "trufor",
         "pim_expert": "pim"}
REGISTRY = load_registry()


def _snapshot(measured=("trufor",), failed=(), unused=("pim",),
              include_probe=False):
    local_measurements = []
    if "trufor" in measured:
        local_measurements.append({
            "expert": "trufor_expert", "tool": "trufor",
            "evidence_id": "E-trufor"})
    if "pim" in measured:
        local_measurements.append({
            "expert": "pim_expert", "tool": "pim",
            "evidence_id": "E-pim"})
    global_measurements = []
    if include_probe or "probe" in measured:
        global_measurements.append({
            "expert": "probe_dino_expert", "tool": "probe",
            "evidence_id": "E-probe"})
    return {
        "global_investigation": {
            "status": "Measured" if global_measurements else "Unmeasured",
            "measurements": global_measurements,
            "measured_tools": ["probe"] if global_measurements else [],
            "served_experts": ["probe_dino_expert"],
            "available_experts": [] if global_measurements else ["probe_dino_expert"],
            "unused_experts": [] if global_measurements else ["probe_dino_expert"],
        },
        "local_investigation": {
            "status": "Measured" if local_measurements else "Unmeasured",
            "measurements": local_measurements,
            "measured_tools": [m["tool"] for m in local_measurements],
            "served_experts": ["trufor_expert", "pim_expert"],
            "available_experts": [s for s in ("trufor_expert", "pim_expert")
                                  if TOOLS[s] in unused],
            "unused_experts": [s for s in ("trufor_expert", "pim_expert")
                               if TOOLS[s] in unused],
        },
    }


def _token(source="trufor_expert", call="trufor", raw=0.9,
           capability="local_manipulation", **extra):
    return {"evidence_id": f"E-{call}", "source": source, "call_id": call,
            "capability": capability, "status": "measured",
            "raw_metric": raw, "threshold": 0.5,
            "evidence_name": "mock_score", **extra}


def test_stale_measurement_still_detected_and_reasonable_phrasing_clean():
    snap = _snapshot(measured=("trufor",), unused=("pim",))
    stale = validate_measurement_state(
        "TruFor 未测量，局部编辑尚未测量。", {}, snap,
        capabilities=REGISTRY, served_sources=SERVED, tool_names=TOOLS)
    assert any(f["code"] == "local_measured_claimed_unmeasured"
               for f in stale)
    for sentence in (
            "现有测量不足以确认局部篡改。",
            "未发现明确局部编辑证据。",
            "TruFor 已测量，PIM 尚未调用。"):
        findings = validate_measurement_state(
            sentence, {}, snap, capabilities=REGISTRY,
            served_sources=SERVED, tool_names=TOOLS)
        assert findings == [], (sentence, findings)


def test_coverage_last_check_layer_no_longer_recomputes_objective_label_facts():
    candidate = {"verdict": "Real", "local_manipulation": "Tampered",
                 "suspicious_regions": []}
    issues = coverage_issues(
        candidate, "局部 Tampered。", [_token()], SERVED,
        registry=REGISTRY, overall_schema=True,
        tool_state={"measured_sources": {"trufor_expert": "E-trufor"},
                    "failed_sources": []},
        layer="last_check")
    assert not any(i["code"] == "overall_not_fake_with_local_tampered"
                   for i in issues)
    objective = evaluate_objective_facts(
        "局部 Tampered。", candidate, _snapshot(), [_token()],
        capabilities=REGISTRY, tool_names=TOOLS,
        served_sources=SERVED, request_mode="deep")
    assert any(i["code"] == "local_tampered_overall_not_fake"
               for i in objective["defects"])


def test_same_task_local_mutual_wording_accepted_cross_task_rejected():
    evidence = [_token("probe_dino_expert", "probe", 0.9,
                       "whole_image_origin"),
                _token("trufor_expert", "trufor", 0.9),
                _token("pim_expert", "pim", None)
                | {"score_available": False}]
    candidate = {"verdict": "Fake", "local_manipulation": "Tampered",
                 "suspicious_regions": []}
    same_task = coverage_issues(
        candidate,
        "TruFor 和 PIM 在同一候选区域发现异常，两份局部证据相互支持。",
        evidence, SERVED, registry=REGISTRY, overall_schema=True,
        layer="last_check")
    assert not any(i["code"] == "cross_task_mutual_validation"
                   for i in same_task)
    cross_task = coverage_issues(
        candidate,
        "PROBE 高分和 TruFor 热图相互印证，证明该区域被编辑。",
        evidence, SERVED, registry=REGISTRY, overall_schema=True,
        layer="last_check")
    assert any(i["code"] == "cross_task_mutual_validation"
               for i in cross_task)


def test_deep_prompt_semantics_compacted_and_fast_prompt_unchanged():
    deep = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep")
    fast = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="fast")
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "7d4bfa117fab7a84"
    assert hashlib.sha256(deep.encode()).hexdigest()[:16] == "d40d338afbfcbdaa"
    assert "FAST MODE" not in deep and "FAST ACTION PROTOCOL" not in deep
    assert '"whole_image_generation"' not in deep
    assert deep.count("DEEP TASK:") == 1
    assert deep.count(CANDIDATE_EVIDENCE_POLICY_EN.strip()) == 1
    assert "cannot prove that the entire image was AI-generated" in deep
    assert "distinguish an AI-generated base from later local editing" in deep
    assert "Valid own-region TruFor and PIM responses in the same" in deep
    assert "for PROBE together with a local tool" in deep
    assert "PROBE 只反映整图 AI 生成倾向" in INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    assert "TruFor 与 PIM 属于同类局部任务" in INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    assert "PROBE 高分也不能证明整张图都由 AI 生成" in \
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT


def test_thresholds_in_candidate_policy_are_single_source_and_compact():
    assert TRUFOR_STRONG_MEAN_RESPONSE == 0.75
    assert TRUFOR_STRONG_RELIABILITY == 0.60
    assert PIM_STRONG_MEAN_RESPONSE == 0.90
    assert "0.75" in CANDIDATE_EVIDENCE_POLICY_EN
    assert "0.60" in CANDIDATE_EVIDENCE_POLICY_EN
    assert "0.90" in CANDIDATE_EVIDENCE_POLICY_EN
    assert len(CANDIDATE_EVIDENCE_POLICY_EN) < 3200
    assert len(CANDIDATE_EVIDENCE_POLICY_CN) < 1000


def test_model_visible_local_token_keeps_facts_without_long_fixed_rules():
    token = _token(
        raw=0.72, phenomenon="局部篡改检测分数 0.7200",
        visual_artifacts=["evidence/E-trufor/anomaly_map.png"],
        artifact_layout={"anomaly_map": {
            "title": "Anomaly", "content_area": "requested inspection crop",
            "region_source": "requested", "region_normalized_1000": [100, 100, 500, 500]}},
        candidate_regions=[{
            "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 500, 500],
            "sources": ["trufor"], "mean_response": 0.72,
            "reliability": 0.55, "area_fraction": 0.04,
            "per_source": {"trufor": {
                "bbox_normalized_1000": [100, 100, 500, 500],
                "mean_response": 0.72, "reliability": 0.55,
                "evidence_id": "E-trufor"}},
            "overlap": {"mask_iou": 0.0}}])
    visible = EvidenceTokenizer.model_visible(token, request_mode="deep")
    assert visible["score"]["value"] == 0.72
    assert visible["candidate_regions"][0]["candidate_id"] == "c1"
    assert "strong_candidate" in visible["candidate_regions"][0]
    assert len(visible["candidate_regions_note"]) < 900
    assert len(visible["artifact_meaning"]) < 500
    assert "阈值" in visible["candidate_regions_note"] or "thresholds" in \
        visible["candidate_regions_note"]


def test_state_note_no_long_policy_repetition_and_fast_deep_isolated():
    note = ForensicStateMachine._state_note(
        [], ["probe_dino_expert", "trufor_expert"],
        {"probe_dino_expert": "E-probe"}, request_mode="deep")
    assert "局部输出只能是 Tampered、Not tampered 或 Uncertain" in note
    assert "强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑" not in note
    assert len(note) < 1300
