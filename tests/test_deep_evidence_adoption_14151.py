"""§14.151 deep local-evidence adoption/fusion prompt and evidence-pack contract."""
from __future__ import annotations

import copy
import hashlib

from mllm.message_builder import (
    FORENSIC_SYSTEM_PROMPT,
    build_deep_separated_phase_prompts,
    build_forensic_prompt,
)
from state_machine.candidate_policy import (
    CANDIDATE_EVIDENCE_POLICY_CN_DEEP,
    CANDIDATE_EVIDENCE_POLICY_EN,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer

pytestmark = []


def _local_token():
    return {
        "evidence_id": "E-test",
        "evidence_name": "manipulation_anomaly_score",
        "source": "trufor_expert",
        "call_id": "trufor",
        "capability": "local_manipulation",
        "status": "measured",
        "measurement_scope": "global",
        "raw_metric": 0.91,
        "threshold": 0.5,
        "phenomenon": "local score",
        "reading": "heat map is a candidate",
        "visual_artifacts": [
            "traces/evidence/session_20261219/model_anomaly_map_E-test.png",
            "traces/evidence/session_20261219/model_confidence_map_E-test.png",
        ],
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [100, 200, 400, 500],
            "sources": ["trufor"],
            "mean_response": 0.91,
            "area_fraction": 0.09,
            "reliability": 0.82,
            "per_source": {
                "trufor": {"bbox_normalized_1000": [100, 200, 400, 500],
                           "mean_response": 0.91, "area_fraction": 0.09,
                           "reliability": 0.82, "evidence_id": "E-trufor"},
            },
        }],
    }


def test_14151_prompt_hashes_and_fast_prompt_unchanged():
    fast = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "7d4bfa117fab7a84"
    base = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep", first_look=False)
    assert len(base) == 49876
    assert hashlib.sha256(base.encode()).hexdigest()[:16] == "eb2ffa1a5ff4169e"
    prompts = build_deep_separated_phase_prompts(
        ("probe", "trufor", "pim"), first_look=False)
    inv = prompts["investigation_system_prompt"]
    formal = prompts["formal_verdict_system_prompt"]
    assert len(inv) == 50050 and len(inv) < 51127
    assert hashlib.sha256(inv.encode()).hexdigest()[:16] == "59b81f8413427d85"
    assert len(formal) == 50585
    assert hashlib.sha256(formal.encode()).hexdigest()[:16] == "e8a1db02d24f8b73"
    assert len(FORENSIC_SYSTEM_PROMPT) == 24491


def test_14151_investigation_and_formal_prompts_carry_unified_evidence_policy():
    prompts = build_deep_separated_phase_prompts(
        ("probe", "trufor", "pim"), first_look=False)
    inv = prompts["investigation_system_prompt"]
    formal = prompts["formal_verdict_system_prompt"]
    for phrase in (
            "strong_candidate",
            "strength_basis",
            "different regions",
            "does not directly negate TruFor",
            "without requiring TruFor confirmation",
            "re-encoded",
            "natural appearance",
            "visible edit trace",
            "PIM non-confirmation",
            "independent candidate",
            "PROBE",
    ):
        assert phrase in inv, phrase
    # Every adoption/fusion phrase shared in the base prompt survives in the
    # formal prompt (replacing only the phase boilerplate).
    for phrase in (
            "does not directly negate TruFor",
            "without requiring TruFor confirmation",
            "different regions",
            "natural appearance",
            "re-encoded",
            "preliminary judgments formed during the investigation may be revised",
            "reliable local edit evidence should support",
            "local expert evidence strength is not determined by PROBE",
            "do not invent visual editing traces",
            "do not describe a measured tool as uncalled",
            "do not output whole_image_generation",
    ):
        assert phrase in formal, phrase
    for stale in (
            "same-region content support",
            "concrete content change",
            "watermark, natural edge, compression, background",
            "natural edge, watermark, background or compression",
    ):
        assert stale not in inv and stale not in formal


def test_14151_deep_only_evidence_pack_notes_keep_fast_wording():
    token = _local_token()
    fast = EvidenceTokenizer.model_visible(copy.deepcopy(token), request_mode="fast")
    deep = EvidenceTokenizer.model_visible(copy.deepcopy(token), request_mode="deep")
    assert "Deep reading:" not in fast["reading"]
    assert "Deep reading:" in deep["reading"]
    assert "independently support local editing/Tampered" in deep["reading"]
    assert "only an actually visible structure" in deep["reading"]
    assert "PIM non-confirmation" in deep["reading"]
    # Fast candidate-contract wording is untouched; deep adopts without
    # requiring a visible edit trace and allows PIM relocation updates.
    assert "only when the original content supports it" in fast["candidate_regions_note"]
    assert "only when the original content supports it" not in deep["candidate_regions_note"]
    assert "no visible edit trace is required" in deep["candidate_regions_note"]
    assert "more complete localization" in deep["candidate_regions_note"]
    assert "`strong_candidate` is a fixed" in deep["candidate_regions_note"]


def test_14151_shared_policy_constants_state_key_boundaries():
    en = CANDIDATE_EVIDENCE_POLICY_EN
    cn = CANDIDATE_EVIDENCE_POLICY_CN_DEEP
    for phrase in (
            "strong_candidate", "strength_basis", "different regions",
            "does not directly negate TruFor",
            "without requiring TruFor confirmation",
            "0.75", "0.60", "0.90",
            "no second-expert same-region support", "PROBE"):
        assert phrase in en, phrase
    for phrase in (
            "画面自然/没有明显接缝/物体看起来合理/无法描述修改过程",
            "位置、形状、覆盖范围能解释热区的结构",
            "PIM 未在原请求区域复现异常只表示缺少额外同区支持",
            "不同区域分别评价",
            "禁止把区域外峰值当作请求区域证据",
            "PROBE 低分只减弱整图 AI 生成嫌疑",
            "不得虚构视觉痕迹或把已测工具写成未调用"):
        assert phrase in cn, phrase
