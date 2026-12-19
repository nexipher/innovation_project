"""Regression tests for §14.150 first-call, stopping, state and action consistency."""
from __future__ import annotations

import hashlib

import pytest

from experts.capabilities import load_registry
from mllm.message_builder import (
    DEEP_CANDIDATE_DECISION_GUIDANCE,
    DEEP_LOCAL_EXPLANATION_GUIDANCE,
    DEEP_PIM_GUIDANCE,
    build_deep_separated_phase_prompts,
    build_forensic_prompt,
)
from state_machine.controller import _phased_review_feedback
from state_machine.investigation_state import InvestigationTracker
from user_requests import (
    DEEP_DUAL_INVESTIGATION_USER_REQUEST,
    FAST_USER_REQUEST,
    LEGACY_FORENSIC_USER_REQUEST,
)

pytestmark = pytest.mark.core

SERVED = {
    "probe_dino_expert": "probe",
    "trufor_expert": "trufor",
    "pim_expert": "pim",
}


def test_14150_user_request_prompt_first_call_stop_and_finish_contract():
    request = DEEP_DUAL_INVESTIGATION_USER_REQUEST
    for phrase in (
            "分别回答以下两个问题",
            "没有固定的调查先后顺序",
            "工具列出的顺序不代表调用优先级",
            "有具体局部疑点",
            "优先局部专家",
            "通用局部异常检测、异常图或可靠性分析可首调 TruFor",
            "具体区域疑似填补、重绘、替换或生成式编辑可首调 PIM",
            "无明确局部疑点，或主要怀疑整图生成/全局纹理/语义异常时，可首调 PROBE",
            "三位专家均保留自主首调权限",
            "是否仍有具体且值得调查的未解决问题",
            "继续调用或结束调查"):
        assert phrase in request, phrase
    assert FAST_USER_REQUEST == LEGACY_FORENSIC_USER_REQUEST
    assert hashlib.sha256(request.encode()).hexdigest()[:16] == (
        hashlib.sha256(DEEP_DUAL_INVESTIGATION_USER_REQUEST.encode()).hexdigest()[:16])

    base = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep", first_look=False)
    assert len(base) == 49876
    assert hashlib.sha256(base.encode()).hexdigest()[:16] == "eb2ffa1a5ff4169e"
    prompts = build_deep_separated_phase_prompts(
        ("probe", "trufor", "pim"), first_look=False)
    inv = prompts["investigation_system_prompt"]
    formal = prompts["formal_verdict_system_prompt"]
    assert hashlib.sha256(formal.encode()).hexdigest()[:16] == "e8a1db02d24f8b73"
    assert len(inv) < 57000
    assert prompts["deep_user_request_after"] == request
    for phrase in (
            "TWO independent investigation targets",
            "The two targets have NO fixed investigation order",
            "registry/list order does not imply priority",
            "no fixed call order, minimum call count or quota",
            "FIRST CALL",
            "TruFor for general local anomaly",
            "PIM for a specific region suspected of",
            "may start with PROBE",
            "five-step decision",
            "Continuing requires a concrete investigative need",
            "wanting extra confirmation",
            "unable to prove absolute authenticity",
            "Typical cases where ending is justified",
            "adopt Tampered",
            "directly even if the edit is invisible to the naked eye",
            "do not call PIM merely",
            "whole-image anomaly score is low",
            "scattered weak responses",
            "watermark, text, natural edge or",
            "PIM called first",
            "single-expert finish is allowed",
            "Typical cases where continuing is worthwhile",
            "reliability is low or the nature of the anomaly",
            "suspicion in the original is not covered",
            "Low reliability alone does not automatically trigger a retest",
            "PIM provides local evidence and localization only",
            "cannot determine whether",
            "whole image is AI-generated",
            "cannot establish a specific edit source",
            "PIM→TruFor review path remains",
            "ACTION CONSISTENCY",
            "If you",
            "do not call it",
            "state the concrete new fact that",
            "evidence is sufficient, output",
            "<finish_investigation>",
            "do not argue item by item that every uncalled expert could add nothing",
            "If a target has no valid measurement and you still stop, state the concrete reason",
            "Visual Observation:",
            "Suspected Anomalies:",
            "Suspected Region:",
            "If Suspected Anomalies describes a specific local anomaly",
            "Tool Target & Hypothesis:",
            "not contradict the planning"):
        assert phrase in inv, phrase
    assert "e.g. probe" not in inv
    assert "would not materially change either target's judgment" not in inv
    assert "which remaining tools you choose not to call" not in inv
    # Formal-verdict evidence policy text remains available unchanged in the
    # formal prompt and is not deleted from the shared builder constants.
    assert len(formal) == 50585
    assert "Structure A —" in base
    assert "<call_EXPERT_NAME>" not in formal
    assert DEEP_PIM_GUIDANCE
    assert DEEP_LOCAL_EXPLANATION_GUIDANCE
    assert DEEP_CANDIDATE_DECISION_GUIDANCE
    # LAST CHECK return is more concise while keeping the action contract.
    lc = prompts["last_check_return_template"]
    assert len(lc) < 520
    assert "<call_x>" in lc and "<finish_investigation>" in lc
    assert "本轮只允许" in lc and "本轮不要输出 <verdict>" in lc
    assert "两个独立调查目标" in lc
    assert "已测量且有充分证据" in lc
    assert "不得将尚未调查局部写成未发现局部编辑" in lc


def test_14150_state_block_marks_remaining_local_tool_for_review():
    t = InvestigationTracker(load_registry(), SERVED)
    block = t.prompt_state_block(phase="investigation", allowed_actions=[
        "call_probe", "call_trufor", "call_pim", "finish_investigation"])
    assert "global_investigation: Unmeasured; measured: none; available: probe" in block
    assert "local_investigation: Unmeasured; measured: none; available: trufor,pim" in block
    assert "available_for_review" not in block.split("\n说明：")[0]

    t.record_measurement("trufor", evidence_id="E-trufor",
                         token={"strength": 0.9}, turn=1)
    block = t.prompt_state_block(phase="investigation", allowed_actions=[
        "call_probe", "call_pim", "finish_investigation"])
    assert ("local_investigation: Measured; measured: trufor; "
            "available_for_review: pim") in block
    assert "并非必须完成的任务" in block
    assert "不代表证据充分" in block
    lines = t.prompt_state_lines()
    assert lines["local"].startswith("local_investigation: Measured")
    assert "available_for_review=pim" in lines["local"]

    # Real permissions/budget: in formal verdict no tool is callable, while
    # the unused-tool record and measured facts remain visible.
    t.update_execution_context(
        phase="verdict", tools_allowed=False, allowed_tools=[],
        expert_calls_remaining=4, model_turns_remaining=6)
    block = t.prompt_state_block(
        phase="verdict", allowed_actions=["submit_verdict"],
        budget_context={"expert_calls_remaining": 4, "expert_calls_limit": 5,
                        "model_turns_remaining": 6, "model_turns_limit": 9})
    assert "local_investigation: Measured; measured: trufor; unused: pim" in block
    assert "available_for_review: pim" not in block
    assert "当前允许动作：submit_verdict" in block
    assert "预算：专家调用剩余 4/5" in block
    assert "预算：模型轮次剩余 6/9" in block


def test_14150_last_check_feedback_is_concise_and_action_consistent():
    entries = [
        {
            "kind": "coverage_review",
            "issue_details": [{
                "code": "local_manipulation_without_trufor",
                "value": "Not tampered", "tools": ["trufor", "pim"],
            }],
            "substantive": True,
            "applicable_tools": ["trufor", "pim"],
        },
        {
            "kind": "closing_consistency",
            "check": {"cited_tools": ["pim"]},
            "cited_tools": ["pim"],
            "substantive": True,
            "applicable_tools": ["pim"],
        },
    ]
    for entry in entries:
        entry["allows_retest"] = True
    normal = _phased_review_feedback(
        entries, {"protocol_mode": "normal", "allowed_tools": ["trufor", "pim"]})
    assert normal.count("LAST CHECK（返回调查阶段）") == 1
    assert "简要说明" in normal
    assert "是否需要补测" not in normal
    assert "为什么它无法实质解决剩余疑点" not in normal
    assert "该测量为何不会改变相关判断" not in normal
    assert "证据覆盖复核" in normal and "结案一致性复核" in normal
    assert "<call_x>" in normal and "<finish_investigation>" in normal
    assert "本轮不要输出 <verdict>" in normal
    final = _phased_review_feedback(
        entries, {"protocol_mode": "final", "allowed_tools": []})
    assert final.count("LAST CHECK（正式裁决纯重写）") == 1
    assert "<verdict>" in final and "<call_" not in final
