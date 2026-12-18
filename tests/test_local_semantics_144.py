"""§14.144: unified deep local decision semantics, fast prompt unchanged."""
from __future__ import annotations

import hashlib

from mllm.message_builder import build_forensic_prompt
from state_machine.candidate_policy import CANDIDATE_EVIDENCE_POLICY_CN
from state_machine.evidence_tokenizer import EvidenceTokenizer


def _local_token(source="trufor_expert", raw=0.2, evidence_name="manipulation_anomaly_score"):
    return {
        "source": source,
        "call_id": "trufor" if source == "trufor_expert" else "pim",
        "evidence_id": "E-test",
        "evidence_name": evidence_name,
        "status": "measured",
        "raw_metric": raw,
        "threshold": 0.5,
        "scope": "global",
        "measurement_scope": "global",
        "capability": "local_manipulation",
        "phenomenon": "local anomaly score 0.2.",
        "score_available": source != "pim_expert",
    }


def test_fast_prompt_is_unchanged_and_deep_prompt_is_unified():
    fast = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "7d4bfa117fab7a84"
    deep = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    # Required unified semantics.
    for needle in (
        "LOCAL DECISION SEMANTICS",
        "Tampered: valid local-expert evidence is sufficient to support",
        "Not tampered: a valid local measurement has been completed",
        "scattered, weak responses lacking other valid support",
        "does not require proving the image absolutely unmodified",
        "not yet measured",
        "unable to measure",
        "Measured but unresolved",
        "weak response alone does not automatically mean Uncertain",
        "Do not abstain merely because",
        "After a retest returns new evidence",
        "not proof of absence",
        "without requiring TruFor confirmation",
        "does not directly negate TruFor",
    ):
        assert needle in deep, needle
    # Conflicting old phrasings must be gone from the deep prompt.
    for old in (
        "Use local Uncertain when the score is above threshold",
        "if the evidence remains weak or unresolved after that, use",
        "The local label is Not tampered only when every material candidate is explained",
        "if reliability is low, the evidence is insufficient, or the doubt remains",
        "may stay Uncertain",
        "证据不足时可继续调用可用工具或保留 Uncertain",
    ):
        assert old not in deep, old


def test_local_evidence_token_deep_and_fast_wording():
    token = _local_token()
    deep = EvidenceTokenizer.model_visible(token, request_mode="deep")
    fast = EvidenceTokenizer.model_visible(token, request_mode="fast")
    assert "supports local Not tampered" in deep["score"]["direction_for_this_value"]
    assert "Not tampered" in deep["reading"]
    assert "weak response alone does not automatically mean Uncertain" in deep["reading"]
    assert "NOT proof that the image is untampered" in fast["score"]["direction_for_this_value"]
    assert "A strong same-region anomaly with high same-region reliability can independently support local editing" in fast["reading"]


def test_candidate_policy_cn_removes_uncertain_bias_and_keeps_mechanics():
    assert "证据不足时可继续调用可用工具或保留 Uncertain" not in CANDIDATE_EVIDENCE_POLICY_CN
    for needle in (
        "局部裁决统一语义",
        "弱响应本身不自动意味着 Uncertain",
        "无需为每个微弱响应找到确定的自然解释",
        "不能仅因为无法完全排除编辑",
        "strong_candidate",
        "TruFor 强候选",
        "PIM 强候选",
        "补测获得新证据后",
    ):
        assert needle in CANDIDATE_EVIDENCE_POLICY_CN, needle
