"""§14.199.4 fast evidence adoption: structured candidate strength and scope.

CPU-only.  These tests inspect the exact JSON the fast model receives and the
fast prompt/token semantics; deep-mode hashes are covered by the mode-isolation
tests.
"""
from __future__ import annotations

import copy
import hashlib
import json

from mllm.message_builder import build_forensic_prompt
from state_machine.candidate_policy import (
    pim_strength_assessment,
    trufor_strength_assessment,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer


def _trufor_token():
    return {
        "source": "trufor_expert", "call_id": "trufor",
        "evidence_id": "E-trufor", "evidence_name": "trufor_anomaly_score",
        "status": "measured", "raw_metric": 0.74278, "threshold": 0.5,
        "measurement_scope": "region", "capability": "local_manipulation",
        "phenomenon": "局部篡改检测分数 0.7428",
        "model_delivered": "slim",
        "candidate_regions": [
            {
                "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 300, 300],
                "sources": ["trufor"], "mean_response": 0.665,
                "reliability": 0.465, "area_fraction": 0.04,
                "high_response_pixels": 120,
                "per_source": {
                    "trufor": {
                        "bbox_normalized_1000": [100, 100, 300, 300],
                        "mean_response": 0.665, "reliability": 0.465,
                        "area_fraction": 0.04, "high_response_pixels": 120,
                    },
                },
            },
            {
                "candidate_id": "c2", "bbox_normalized_1000": [300, 300, 600, 600],
                "sources": ["trufor"], "mean_response": 0.859,
                "reliability": 0.688, "area_fraction": 0.06,
                "high_response_pixels": 200,
                "per_source": {
                    "trufor": {
                        "bbox_normalized_1000": [300, 300, 600, 600],
                        "mean_response": 0.859, "reliability": 0.688,
                        "area_fraction": 0.06, "high_response_pixels": 200,
                    },
                },
            },
        ],
    }


def _pim_token():
    return {
        "source": "pim_expert", "call_id": "pim", "evidence_id": "E-pim",
        "evidence_name": "pim_anomaly_map", "status": "measured",
        "score_available": False, "measurement_scope": "region",
        "capability": "local_manipulation", "raw_metric": None,
        "threshold": 0.7, "model_delivered": "slim",
        "candidate_regions": [
            {
                "candidate_id": "c1", "bbox_normalized_1000": [100, 100, 300, 300],
                "sources": ["trufor", "pim"], "mean_response": 0.78,
                "reliability": 0.688, "area_fraction": 0.05,
                "high_response_pixels": 150,
                "per_source": {
                    "trufor": {
                        "bbox_normalized_1000": [100, 100, 300, 300],
                        "mean_response": 0.859, "reliability": 0.688,
                        "area_fraction": 0.05, "high_response_pixels": 150,
                    },
                    "pim": {
                        "bbox_normalized_1000": [110, 110, 290, 290],
                        "mean_response": 0.82, "area_fraction": 0.03,
                        "high_response_pixels": 90,
                    },
                },
            },
            {
                "candidate_id": "c3", "bbox_normalized_1000": [600, 600, 800, 800],
                "sources": ["pim"], "mean_response": 0.95,
                "area_fraction": 0.02, "high_response_pixels": 60,
                "per_source": {
                    "pim": {
                        "bbox_normalized_1000": [600, 600, 800, 800],
                        "mean_response": 0.95, "area_fraction": 0.02,
                        "high_response_pixels": 60,
                    },
                },
            },
        ],
    }


def test_fast_trufor_candidates_carry_precomputed_strength_fields():
    pack = EvidenceTokenizer.model_visible(
        _trufor_token(), request_mode="fast")
    candidates = {item["candidate_id"]: item
                  for item in pack["candidate_regions"]}
    c1, c2 = candidates["c1"], candidates["c2"]

    expected1 = trufor_strength_assessment(0.665, 0.465)
    expected2 = trufor_strength_assessment(0.859, 0.688)
    assert c1["strong_candidate"] is expected1["strong_candidate"] is False
    assert c1["strength_basis"] == expected1["strength_basis"]
    assert c1["response_band"] and c1["reliability_band"] == "中等"
    assert c1["per_source"]["trufor"]["source"] == "trufor"
    assert c1["per_source"]["trufor"]["strong_candidate"] is False
    assert c1["per_source"]["trufor"]["strength_basis"] == expected1["strength_basis"]

    assert c2["strong_candidate"] is expected2["strong_candidate"] is True
    assert c2["strength_basis"] == expected2["strength_basis"]
    assert c2["response_band"] == "区域响应明显"
    assert c2["reliability_band"] == "较高"
    assert c2["per_source"]["trufor"]["strong_candidate"] is True
    assert "mean_response_band" not in c2
    assert "mean_response_band" not in c2["per_source"]["trufor"]

    # The model-visible JSON is serializable and keeps the compact contract.
    visible = json.loads(json.dumps(pack, ensure_ascii=False))
    assert {"response_band", "reliability_band", "strong_candidate",
            "strength_basis", "per_source"}.issubset(visible["candidate_regions"][0])


def test_fast_pim_and_merged_candidates_keep_expert_field_scope():
    pack = EvidenceTokenizer.model_visible(_pim_token(), request_mode="fast")
    candidates = {item["candidate_id"]: item
                  for item in pack["candidate_regions"]}
    merged, pim_only = candidates["c1"], candidates["c3"]

    tru = merged["per_source"]["trufor"]
    pim = merged["per_source"]["pim"]
    assert merged["sources"] == ["trufor", "pim"]
    assert tru["source"] == "trufor" and pim["source"] == "pim"
    assert tru["strong_candidate"] is trufor_strength_assessment(
        0.859, 0.688)["strong_candidate"] is True
    assert pim["strong_candidate"] is pim_strength_assessment(0.82)[
        "strong_candidate"] is False
    assert tru["reliability"] == 0.688 and tru["reliability_band"] == "较高"
    assert "reliability" not in pim and "reliability_band" not in pim
    assert merged["strong_candidate"] is True

    assert pim_only["strong_candidate"] is pim_strength_assessment(0.95)[
        "strong_candidate"] is True
    assert pim_only["response_band"] == "区域响应很强"
    assert "reliability" not in pim_only and "reliability_band" not in pim_only
    assert "reliability" not in pim_only["per_source"]["pim"]
    assert "reliability_band" not in pim_only["per_source"]["pim"]
    assert "PIM" in pim_only["strength_basis"]


def test_fast_prompt_and_low_probe_token_no_longer_say_low_points_to_real():
    fast = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="fast")
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "de043e128315ba4f"
    assert "LOW points to Real" not in fast
    assert "do NOT establish overall Real" in fast
    assert "do NOT exclude later local editing" in fast
    assert "NOT counter-evidence against credible local expert evidence" in fast
    assert "strong_candidate" in fast and "strength_basis" in fast
    assert "absence of a score is NOT a reason to dismiss PIM" in fast
    assert "no fixed order, no minimum call count" in fast

    probe = {
        "source": "probe_dino_expert", "call_id": "probe",
        "evidence_id": "E-p", "evidence_name": "aigi_discriminator_score",
        "status": "measured", "raw_metric": 0.011319, "threshold": 0.5,
        "measurement_scope": "global", "capability": "whole_image_origin",
        "phenomenon": "probe anomaly score", "model_delivered": "slim",
        "measured_performance": {"auroc": 0.986},
    }
    low = EvidenceTokenizer.model_visible(copy.deepcopy(probe),
                                          request_mode="fast")
    high = EvidenceTokenizer.model_visible(
        dict(copy.deepcopy(probe), raw_metric=0.975), request_mode="fast")
    assert low["score"]["direction_for_this_value"] == (
        "weakens_whole_image_ai_generation_suspicion")
    assert high["score"]["direction_for_this_value"] == (
        "strengthens_whole_image_ai_generation_suspicion")
    assert "do NOT establish overall Real" in low["reading"]
    assert "not a counter to local expert evidence" in low["reading"]
    assert "historical validation context" in low["reading"]
    assert low["score"]["measured_performance"]["auroc"] == 0.986
