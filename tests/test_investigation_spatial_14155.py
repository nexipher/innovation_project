"""§14.155 investigation end semantics and spatial evidence citation checks."""
from __future__ import annotations

import copy
import hashlib
import json

from PIL import Image

from mllm.message_builder import (
    build_deep_separated_phase_prompts,
    build_forensic_prompt,
)
from state_machine.controller import (
    ForensicStateMachine,
    _SPATIAL_REVIEW_GUIDANCE_CN,
    _phased_review_finding,
    _pim_region_check,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer
from state_machine.investigation_state import InvestigationTracker
from experts.capabilities import load_registry
from tests.test_deep_review_evidence_citation_14139 import (
    CALL_PIM,
    CALL_TRUFOR,
    _DynamicMLLM,
    _MapExpert,
    _bad_verdict,
    _good_verdict,
    _history_ids,
    _ps,
    _cand,
    _token,
)
from utils.logger import SessionLogger

SERVED = {"probe_dino_expert": "probe",
          "trufor_expert": "trufor",
          "pim_expert": "pim"}


def test_investigation_prompt_unifies_end_semantics_and_preserves_frozen_prompts():
    base = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep", first_look=False)
    assert hashlib.sha256(base.encode()).hexdigest()[:16] == "eb2ffa1a5ff4169e"
    fast = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="fast", first_look=False)
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "7d4bfa117fab7a84"
    prompts = build_deep_separated_phase_prompts(
        ("probe", "trufor", "pim"), first_look=False)
    inv = prompts["investigation_system_prompt"]
    formal = prompts["formal_verdict_system_prompt"]
    assert hashlib.sha256(formal.encode()).hexdigest()[:16] == "e8a1db02d24f8b73"
    assert hashlib.sha256(inv.encode()).hexdigest()[:16] == "f97df71b6efa5d2d"
    # The conflicting old rule is removed and the unified two-target semantics
    # are present in the generated investigation system prompt.
    assert "no requirement to measure both dimensions" not in inv
    assert "no requirement to measure both dimensions or call PIM" not in inv
    for phrase in (
            "TWO independent investigation targets",
            "A target being resolved does not automatically resolve the other; "
            "the same evidence can support both targets",
            "PROBE high can support overall Fake but cannot answer whether local editing exists",
            "PROBE low only weakens whole-image AI-generation suspicion",
            "cannot exclude local editing on an authentic photograph and cannot "
            "negate established local tampering",
            "Local editing may be invisible to the naked eye",
            "natural appearance or no visible edit trace is not enough to treat "
            "the local target as investigated",
            "A strong TruFor response in a specific content region with high "
            "same-region reliability can support local Tampered and overall Fake",
            "when both targets are resolved you may finish directly without calling "
            "PROBE or PIM merely to complete tool calls",
            "Sufficient independent PIM local evidence can likewise support local "
            "Tampered/overall Fake and allow finishing directly",
            "When TruFor or PIM evidence is ambiguous and the other local expert "
            "could resolve the specific doubt, you decide whether to review with it",
            "When local experts find no clear edit but whole-image generation "
            "suspicion is still unconfirmed, consider whether PROBE can add necessary evidence",
            "A concrete local suspicion in the original still permits calling a "
            "local expert first",
            "measured with sufficient evidence / measured but evidence ambiguous / "
            "unmeasured / tool unavailable or failed",
            "Do not write an uninvestigated local target as \"no local editing found\"",
            "do not use overall Fake already established as the sole reason to ignore "
            "the local target",
    ):
        assert phrase in inv, phrase
    # No controller-enforced double-call or fixed order is introduced.
    assert "no fixed call order, minimum call count or quota" in inv
    assert "You decide whether to review with it" in inv or "you decide whether to review with it" in inv
    finish_struct = prompts["finish_investigation_structure"]
    assert "Overall target" in finish_struct and "Local target" in finish_struct
    assert "measured with sufficient evidence" in finish_struct
    assert "no local editing found" in finish_struct
    guidance = prompts["finish_investigation_guidance"]
    assert "measured but evidence ambiguous" in guidance
    assert "tool unavailable or failed" in guidance
    lc = prompts["last_check_return_template"]
    assert "已测量且有充分证据" in lc
    assert "已测量但证据有歧义" in lc
    assert "工具不可用或测量失败" in lc
    assert "不得将尚未调查局部写成未发现局部编辑" in lc
    assert "总体 Fake 已成立作为忽略局部目标的唯一依据" in lc


def test_state_block_and_deep_hint_carry_end_and_spatial_semantics():
    tracker = InvestigationTracker(load_registry(), SERVED)
    block = tracker.prompt_state_block(
        phase="investigation",
        allowed_actions=["call_probe", "call_trufor", "call_pim",
                         "finish_investigation"],
        budget_context={"expert_calls_remaining": 3, "expert_calls_limit": 5,
                        "model_turns_remaining": 6, "model_turns_limit": 9})
    assert "已测量且有充分证据 / 已测量但证据仍有歧义 / 尚未测量 / 工具不可用或测量失败" in block
    assert "不得把尚未调查局部写成未发现局部编辑" in block
    assert "总体 Fake 已成立也不是忽略局部目标的唯一依据" in block
    assert "并非必须完成的任务，也不构成强制调用配额" in block


def _local_token():
    cand = {
        "candidate_id": "c2",
        "bbox_normalized_1000": [360, 455, 578, 672],
        "sources": ["pim", "trufor"],
        "mean_response": 0.81,
        "reliability": 0.44,
        "overlap": {"high_response_pixels": 1200, "mask_iou": 0.884,
                    "bbox_normalized_1000": [361, 477, 578, 672]},
        "per_source": {
            "trufor": {"bbox_normalized_1000": [361, 477, 578, 672],
                       "evidence_id": "E-aa11bb22", "mean_response": 0.786,
                       "reliability": 0.432, "area_fraction": 0.03},
            "pim": {"bbox_normalized_1000": [360, 455, 578, 672],
                    "evidence_id": "E-cc33dd44", "mean_response": 0.81,
                    "area_fraction": 0.03},
        },
    }
    return {
        "evidence_id": "E-exp", "evidence_name": "pim_local_anomaly",
        "source": "pim_expert", "call_id": "pim",
        "capability": "local_manipulation", "status": "measured",
        "measurement_scope": "global", "region_normalized_1000": [580, 130, 900, 550],
        "phenomenon": "pim response map", "reading": "map candidate",
        "score_available": False,
        "candidate_regions": [cand],
        "pim_region_check": {
            "requested_region": {
                "candidate_id": None, "bbox": [580, 130, 900, 550],
                "mean_response": 0.0018, "peak_response": 0.094,
                "high_response_fraction": 0.0, "high_response_pixels": 0,
                "same_region_support": False,
            },
            "independent_candidates": ["c2"],
            "actual_high_response": {
                "has_high_response": True,
                "bbox_normalized_1000": [360, 455, 578, 672],
                "peak_response": 0.949,
            },
        },
    }


def test_deep_evidence_pack_distinguishes_region_roles_and_fast_unchanged():
    token = _local_token()
    deep = EvidenceTokenizer.model_visible(copy.deepcopy(token), request_mode="deep")
    roles = deep["region_roles"]
    assert roles["requested_region"]["bbox_normalized_1000"] == [580, 130, 900, 550]
    assert roles["requested_region"]["source"] == "model_call_bbox"
    assert roles["detected_candidates"][0]["candidate_id"] == "c2"
    assert roles["detected_candidates"][0]["bbox_normalized_1000"] == [
        360, 455, 578, 672]
    assert "final_suspicious_region" in roles
    assert "requested_region" in deep["candidate_regions_note"]
    assert "final_suspicious_region" in deep["candidate_regions_note"]
    assert "semantic expansion" in deep["candidate_regions_note"]
    fast = EvidenceTokenizer.model_visible(copy.deepcopy(token), request_mode="fast")
    assert "region_roles" not in fast
    assert "requested_region" not in fast.get("candidate_regions_note", "")


def test_pim_region_check_exposes_three_region_roles():
    class _FakePIM:
        def region_summary(self, pixels, normalized, source, shape):
            return {"pim_mean": 0.02, "pim_peak": 0.09,
                    "pim_high_fraction": 0.0, "high_response_pixels": 0,
                    "has_significant_high_response": False,
                    "requested_region_normalized_1000": [0, 0, 100, 100]}

    check = _pim_region_check(_FakePIM(), [0, 0, 10, 10],
                              [0, 0, 100, 100], [], [], 100, 100)
    roles = check["region_roles"]
    assert set(roles) == {"requested_region", "detected_candidates",
                          "final_suspicious_region"}
    assert "not a detected candidate" in roles["requested_region"]
    assert "low-response requested region" in roles["final_suspicious_region"]
    assert "requested region" in check["note"]


def test_disjoint_final_region_with_low_requested_response_is_flagged_with_facts():
    trufor = _token("trufor_expert", "E-aa11bb22", [
        _cand("c4", [964, 334, 1000, 394],
              {"trufor": _ps("trufor", "E-aa11bb22",
                             [964, 334, 1000, 394], 0.615, 0.743)})])
    trufor["region_normalized_1000"] = [580, 130, 900, 550]
    pim = _token("pim_expert", "E-cc33dd44", [
        _cand("c1", [141, 634, 628, 892],
              {"pim": _ps("pim", "E-cc33dd44",
                          [141, 634, 628, 892], 0.817)})])
    pim["region_normalized_1000"] = [580, 130, 900, 550]
    pim["pim_region_check"] = {
        "requested_region": {
            "candidate_id": None, "bbox": [580, 130, 900, 550],
            "mean_response": 0.001873, "peak_response": 0.094118,
            "high_response_fraction": 0.0, "high_response_pixels": 0,
            "same_region_support": False,
        },
        "independent_candidates": ["c1"],
        "actual_high_response": {
            "has_high_response": True,
            "bbox_normalized_1000": [141, 634, 628, 892],
            "peak_response": 0.956863,
        },
    }
    verdict = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [580, 130, 900, 550],
            "reason": "黄色椅子悬浮视觉异常；PIM/TruFor 候选未覆盖请求区域，"
                      "但视觉疑点明确且 PIM 他区高响应可能内容相关。",
            "evidence": ["E-cc33dd44", "E-aa11bb22"],
        }],
    }
    output = ("<reasoning>视觉疑点明确；PIM 在 [141, 634, 628, 892] 高响应，"
              "与请求区域不重合；TruFor 候选 [964, 334, 1000, 394] 也不重合；"
              "但认为可能指向同一编辑操作。</reasoning>")
    findings = _structured_region_citation_findings(
        output, verdict, None, [trufor, pim])
    assert len(findings) == 1
    finding = findings[0]
    assert finding["code"] == "bbox_candidate_mismatch"
    assert finding["spatial_relation"] == "disjoint_from_cited_candidates"
    assert finding["low_response_in_claimed_region"] is True
    assert finding["requested_region_measurements"]
    pim_fact = next(item for item in finding["requested_region_measurements"]
                    if item["tool"] == "pim")
    assert pim_fact["mean_response"] == 0.001873
    assert pim_fact["high_response_pixels"] == 0
    assert finding["cited_candidate_locations"]
    assert {item["candidate_id"] for item in finding["cited_candidate_locations"]} == {
        "c1", "c4"}
    assert "请求区域实测为低响应" in finding["why"]
    assert "视觉观察不等于专家确认" in finding["why"]
    assert "不要求固定 IoU" in finding["why"]


def test_reasonable_semantic_region_expansion_is_allowed_with_explanation():
    pim = _token("pim_expert", "E-dd44ee55", [
        _cand("c1", [400, 400, 500, 500],
              {"pim": _ps("pim", "E-dd44ee55",
                          [400, 400, 500, 500], 0.95)})])
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [300, 300, 700, 700],
            "reason": "专家响应只覆盖小黄鸭边缘/接触面，结合完整对象、边界、"
                      "遮挡、光照与阴影关系，将定位扩展至整只小黄鸭。",
            "evidence": ["E-dd44ee55"],
        }],
    }
    output = "<reasoning>专家热区在小黄鸭边缘接触面；为完整对象做语义扩展。</reasoning>"
    assert _structured_region_citation_findings(
        output, verdict, None, [pim]) == []


def test_semantic_expansion_without_explanation_is_flagged():
    pim = _token("pim_expert", "E-dd44ee55", [
        _cand("c1", [400, 400, 500, 500],
              {"pim": _ps("pim", "E-dd44ee55",
                          [400, 400, 500, 500], 0.95)})])
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [300, 300, 700, 700],
            "reason": "候选支持局部编辑。",
            "evidence": ["E-dd44ee55"],
        }],
    }
    findings = _structured_region_citation_findings(
        "<reasoning>局部编辑。</reasoning>", verdict, None, [pim])
    assert [(f["code"], f.get("spatial_relation")) for f in findings] == [
        ("bbox_candidate_mismatch", "semantic_expansion_unexplained")]


def test_different_region_experts_cannot_be_stacked_as_same_region_support():
    trufor = _token("trufor_expert", "E-aa11bb22", [
        _cand("c1", [100, 100, 300, 300],
              {"trufor": _ps("trufor", "E-aa11bb22",
                             [100, 100, 300, 300], 0.90, 0.80)})])
    pim = _token("pim_expert", "E-cc33dd44", [
        _cand("c2", [600, 600, 800, 800],
              {"pim": _ps("pim", "E-cc33dd44",
                          [600, 600, 800, 800], 0.93)})])
    verdict = {
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [50, 50, 950, 950],
            "reason": "将 TruFor 与 PIM 两个区域作为同一完整对象的证据共同支持编辑。",
            "evidence": ["E-aa11bb22", "E-cc33dd44"],
        }],
    }
    output = ("<reasoning>完整对象扩展；TruFor 和 PIM 的不同区域均支持同一对象局部编辑。</reasoning>")
    findings = _structured_region_citation_findings(
        output, verdict, None, [trufor, pim])
    assert any(f["code"] == "different_region_cited_as_same_region_support"
               for f in findings)
    finding = next(f for f in findings
                   if f["code"] == "different_region_cited_as_same_region_support")
    assert finding["trufor_bbox"] == [100, 100, 300, 300]
    assert finding["pim_bbox"] == [600, 600, 800, 800]
    assert "不同区域高响应不能" in finding["why"]


def test_phased_spatial_review_feedback_modes_and_dedup_key_shape():
    entry = {
        "kind": "spatial_citation",
        "finding_lines": ["region[0] bbox [580,130,900,550]：PIM 请求区域低响应"],
        "note": "[System: note]",
        "final_note": "[System: final]",
        "substantive": True,
        "allows_retest": False,
        "applicable_tools": [],
    }
    feedback = _phased_review_finding(
        entry, "verdict", allowed_tools=[])
    assert "空间引用一致性复核" in feedback
    assert "正式裁决纯重写轮" in feedback
    assert "不能补测" in feedback
    assert "请求区域实测为低响应" in feedback or "低响应" in feedback
    assert "合理语义扩展" in feedback
    assert "控制器不修改你的标签或定位框" in feedback
    entry["allows_retest"] = True
    entry["applicable_tools"] = ["pim"]
    feedback_normal = _phased_review_finding(
        entry, "investigation", allowed_tools=["pim"])
    assert "若某个具体空间疑点仍需补测" in feedback_normal
    assert "<call_x>" in feedback_normal
    assert "<finish_investigation>" in feedback_normal
    assert "控制器不修改你的标签或定位框" in _SPATIAL_REVIEW_GUIDANCE_CN


def _ids_from_history(history):
    ids = {}
    for turn in history:
        if turn.get("from") != "user":
            continue
        text = str(turn.get("value") or "")
        if text.lstrip().startswith("{"):
            try:
                obj = json.loads(text)
            except Exception:  # noqa: BLE001
                obj = {}
            expert = obj.get("expert")
            eid = obj.get("evidence_id")
            if expert in ("trufor", "pim") and eid:
                ids[expert] = eid
        for expert, eid in _history_ids([turn]).items():
            ids.setdefault(expert, eid)
    return ids


def _phased_bad_verdict(ids):
    body = _bad_verdict(ids)
    return ("<finish_investigation>两目标已调查：局部 Tampered，整体 Fake。</finish_investigation>\n"
            + body)


def _phased_good_verdict(ids):
    body = _good_verdict(ids)
    return ("<finish_investigation>两目标已调查：局部 Tampered，整体 Fake。</finish_investigation>\n"
            + body)


def test_last_check_spatial_review_triggers_and_model_correction_is_adopted(tmp_path):
    path = tmp_path / "spatial.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    responses = []

    def builder(index, history, protocol_mode):
        ids = _ids_from_history(history)
        if index == 0:
            return CALL_TRUFOR
        if index == 1:
            return CALL_PIM
        if index == 2:
            return "<finish_investigation>两目标已调查。</finish_investigation>"
        if index == 3:
            return _bad_verdict(ids)
        if index == 4:
            return _good_verdict(ids)
        return _good_verdict(ids)

    mllm = _DynamicMLLM(builder)
    experts = {
        "trufor_expert": _MapExpert("trufor_expert", 0.90, (16, 16, 24, 24)),
        "pim_expert": _MapExpert("pim_expert", 0.80, (40, 40, 48, 48)),
    }
    fsm = ForensicStateMachine(
        mllm, experts,
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=True, candidate_exclusion=False,
        separated_phases=True)
    result = fsm.run(str(path), "Fake")
    final = result["final_verdict"]
    spatial_checks = [
        check for check in final.get("last_check_checks", [])
        if check.get("kind") == "spatial_citation"]
    assert spatial_checks
    assert "evidence_candidate_mismatch" in spatial_checks[0]["codes"]
    feedback = [turn["value"] for turn in result["conversation"]
                if turn["from"] == "user"
                and "空间引用一致性复核" in turn["value"]]
    assert len(feedback) == 1
    assert "evidence" in feedback[0] or "per_source" in feedback[0]
    assert "控制器不修改你的标签或定位框" in feedback[0]
    # The model's corrected verdict is adopted; controller did not rewrite it.
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["suspicious_regions"][0]["bbox"] == [250, 250, 375, 375]
    assert len(final["suspicious_regions"][0]["evidence"]) == 1
    assert final["evidence_check"]["structured_region_check"]["status"] == "pass"
    assert len(mllm.calls) == 5
    assert mllm.protocol_modes[-1] == "final"
