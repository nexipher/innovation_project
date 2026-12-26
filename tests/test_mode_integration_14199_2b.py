"""§14.199.2b A1 fast / B0 deep mode isolation regression tests.

CPU-only: builds prompts/tokens/state lines without loading any model weights.
"""
from __future__ import annotations

import copy
import hashlib

from mllm.message_builder import INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt
from state_machine.candidate_policy import (
    CANDIDATE_EVIDENCE_POLICY_CN,
    CANDIDATE_EVIDENCE_POLICY_CN_FAST,
)
from state_machine.controller import _state_line
from state_machine.evidence_tokenizer import EvidenceTokenizer


def _probe(raw=0.01):
    return {
        "source": "probe_dino_expert", "call_id": "probe",
        "evidence_id": "E-probe", "evidence_name": "aigi_discriminator_score",
        "status": "measured", "raw_metric": raw, "threshold": 0.5,
        "measurement_scope": "global", "capability": "whole_image_origin",
        "phenomenon": "probe anomaly score", "model_delivered": "slim",
    }


def _trufor():
    return {
        "source": "trufor_expert", "call_id": "trufor",
        "evidence_id": "E-trufor", "evidence_name": "trufor_anomaly_score",
        "status": "measured", "raw_metric": 0.9, "threshold": 0.5,
        "measurement_scope": "region", "capability": "local_manipulation",
        "phenomenon": "局部篡改检测分数 0.9000",
        "candidate_regions": [{
            "candidate_id": "c1", "bbox_normalized_1000": [10, 20, 300, 400],
            "sources": ["trufor"], "mean_response": 0.9,
            "reliability": 0.8, "area_fraction": 0.02,
            "per_source": {"trufor": {"mean_response": 0.9,
                                       "reliability": 0.8,
                                       "area_fraction": 0.02}},
        }],
        "model_delivered": "slim",
    }


def _pim():
    return {
        "source": "pim_expert", "call_id": "pim",
        "evidence_id": "E-pim", "evidence_name": "pim_anomaly_map",
        "status": "measured", "score_available": False,
        "measurement_scope": "region", "capability": "local_manipulation",
        "raw_metric": None, "threshold": 0.7,
        "candidate_regions": [{
            "candidate_id": "c1", "bbox_normalized_1000": [10, 20, 300, 400],
            "sources": ["pim"], "mean_response": 0.91,
            "reliability": None, "area_fraction": 0.02,
            "per_source": {"pim": {"mean_response": 0.91,
                                    "area_fraction": 0.02}},
        }],
        "model_delivered": "slim",
    }


def test_prompt_hashes_keep_a1_fast_and_b0_deep_and_b0_synthesis():
    fast = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    deep = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "de043e128315ba4f"
    assert hashlib.sha256(deep.encode()).hexdigest()[:16] == "21814714f746a70f"
    assert hashlib.sha256(
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT.encode()).hexdigest()[:16] == "aad42ae1eeb5f3dd"
    assert "TRUFOR METRIC ROLES" in fast and "LOCAL EVIDENCE ADOPTION" in fast
    assert "TRUFOR METRIC ROLES" not in deep and "LOCAL EVIDENCE ADOPTION" not in deep


def test_trufor_token_fast_a1_semantics_and_deep_b0_legacy_isolated():
    token = _trufor()
    fast = EvidenceTokenizer.model_visible(token, request_mode="fast")
    deep = EvidenceTokenizer.model_visible(token, request_mode="deep")
    assert "TruFor 图级异常分数" in fast["reading"]
    assert "该图级分数的五档方向" in fast["reading"]
    assert "three separate roles" in fast["reading"]
    assert "prediction quality, not tampering probability" in (
        fast["candidate_regions_note"])
    cand = fast["candidate_regions"][0]
    assert cand["strong_candidate"] is True
    assert cand["response_band"] and cand["reliability_band"]
    assert cand["strength_basis"]
    assert "mean_response_band" not in cand
    assert cand["per_source"]["trufor"]["strong_candidate"] is True
    assert cand["per_source"]["trufor"]["reliability_band"]
    assert "五档方向" not in deep["reading"]
    assert "LOCAL manipulation score" in deep["reading"]
    assert "TruFor confidence" in deep["candidate_regions_note"]
    assert fast["score"].get("band_note")
    assert "band_note" in deep["score"]  # baseline deep already had TruFor band note
    # Explicit fast ordering; deep keeps baseline insertion order.
    assert list(fast.keys())[:11] == [
        "evidence_id", "expert", "capability", "measurement", "status",
        "scope", "score", "reading", "candidate_regions",
        "candidate_regions_note", "map_coordinates"]
    assert fast["evidence_id"] == deep["evidence_id"] == "E-trufor"


def test_pim_token_fast_no_reliability_and_deep_b0_legacy():
    token = _pim()
    fast = EvidenceTokenizer.model_visible(token, request_mode="fast")
    deep = EvidenceTokenizer.model_visible(token, request_mode="deep")
    assert "NO reliability score" in fast["reading"]
    assert "NO image-level score" in fast["reading"]
    assert "NO reliability score" not in deep["reading"]
    assert "NO confidence map" in deep["reading"]
    assert fast["score"].get("score_available") is False
    assert "candidate_regions_note" in fast and "candidate_regions_note" in deep
    pim_cand = fast["candidate_regions"][0]
    assert pim_cand["strong_candidate"] is True  # PIM strong threshold 0.90
    assert pim_cand["response_band"]
    assert "reliability" not in pim_cand
    assert "reliability_band" not in pim_cand
    assert "reliability" not in pim_cand["per_source"]["pim"]
    assert "reliability_band" not in pim_cand["per_source"]["pim"]


def test_state_line_fast_short_summary_and_deep_b0_numeric_line():
    token = _probe(0.75)
    fast = _state_line(token, request_mode="fast")
    deep = _state_line(token, request_mode="deep")
    assert "已测量（数值、方向与分档见上方证据 token）" in fast
    assert "aigi_discriminator_score=" in deep and "0.75" in deep
    # Non-slim legacy delivery also keeps distinct fast/deep wording.
    legacy = dict(token, model_delivered="legacy")
    assert "数值、方向与适用条件见上方证据 token" in _state_line(
        legacy, request_mode="fast")
    assert "P(Fake)=" in _state_line(legacy, request_mode="deep")


def test_fast_deep_candidate_policy_constants_distinct():
    assert CANDIDATE_EVIDENCE_POLICY_CN != CANDIDATE_EVIDENCE_POLICY_CN_FAST
    assert "证据充分性：" in CANDIDATE_EVIDENCE_POLICY_CN
    assert "只服务总体 verdict" in CANDIDATE_EVIDENCE_POLICY_CN_FAST


def test_alternating_fast_deep_prompt_and_token_generation_is_pure():
    fast_prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    deep_prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    tokens = [_probe(0.7), _trufor(), _pim()]
    originals = copy.deepcopy(tokens)
    for _ in range(3):
        for token in tokens:
            f = EvidenceTokenizer.model_visible(token, request_mode="fast")
            d = EvidenceTokenizer.model_visible(token, request_mode="deep")
            f2 = EvidenceTokenizer.model_visible(token, request_mode="fast")
            assert f2 == f and list(f2.keys()) == list(f.keys())
            assert d != f or token.get("call_id") == "probe"
            assert _state_line(token, request_mode="fast").endswith(
                "已测量（数值、方向与分档见上方证据 token）")
        assert build_forensic_prompt(
            ("probe", "trufor", "pim"), request_mode="fast") == fast_prompt
        assert build_forensic_prompt(
            ("probe", "trufor", "pim"), request_mode="deep") == deep_prompt
    assert tokens == originals
