"""PROBE's five-band raw-score reading is delivered with the score."""

import json
from pathlib import Path

import pytest

from state_machine.evidence_tokenizer import EvidenceTokenizer

pytestmark = pytest.mark.core
ROOT = Path(__file__).resolve().parents[1]


def _token_from_trace(path: str, source: str = "probe_dino_expert") -> dict:
    trace = json.loads((ROOT / path).read_text(encoding="utf-8"))
    for token in trace.get("evidence_chain") or []:
        if token.get("source") == source:
            return dict(token)
    raise AssertionError(f"{source} missing from {path}")


def _probe_band(path: str) -> dict:
    pack = EvidenceTokenizer.model_visible(_token_from_trace(path))
    return pack["score"]["raw_band"]


def test_wukong_high_band_reads_as_greatly_strengthened():
    pack = EvidenceTokenizer.model_visible(_token_from_trace(
        "sft_data/deep60_current_20261207/batch1/traces/"
        "forensic_sft_session_20261207_101528_425_wukong_image188.json"))
    band = pack["score"]["raw_band"]
    assert band["label"] == "高"
    assert "大幅增强整图 AI 生成嫌疑" in band["note"]
    direction = pack["score"]["direction_for_this_value"]
    assert "greatly strengthens" in direction
    assert "not automatic" in direction


def test_64223_borderline_reads_as_weak_directional_signal():
    pack = EvidenceTokenizer.model_visible(_token_from_trace(
        "sft_data/sft_candidates_20261127/traces/"
        "forensic_sft_session_20261128_112156_64223_2.json"))
    band = pack["score"]["raw_band"]
    assert band["label"] == "中间区间"
    assert "接近判别阈值，只提供较弱的方向信号" in band["note"]
    direction = pack["score"]["direction_for_this_value"]
    assert "near the discriminant threshold" in direction
    assert "not enough for overall Fake" in direction


def test_48152_low_plus_strong_local_is_not_converted_to_real():
    token = _token_from_trace(
        "sft_data/sft_deep_local_20261202/traces/"
        "forensic_sft_session_20261202_092911_48152_0.json")
    probe = EvidenceTokenizer.model_visible(token)
    assert probe["score"]["raw_band"]["label"] == "低"
    assert "大幅减弱整图 AI 生成嫌疑" in probe["score"]["raw_band"]["note"]
    direction = probe["score"]["direction_for_this_value"]
    assert direction == "weakens whole-image AI-generation suspicion; not Real"
    assert "do not by themselves establish overall Real" in probe["reading"]
    assert "do not exclude local editing" in probe["reading"]

    from state_machine.controller import _state_line

    line = _state_line({**token, "model_delivered": "slim"})
    assert "not Real" in line
    assert "方向：Real" not in line

    local = EvidenceTokenizer.model_visible(_token_from_trace(
        "sft_data/sft_deep_local_20261202/traces/"
        "forensic_sft_session_20261202_092911_48152_0.json",
        "trufor_expert"))
    assert local["score"]["direction"] == "higher_is_local_manipulation"
    assert "above" in local["score"]["direction_for_this_value"]
    assert "NOT a whole-image AI-generation judgment" in \
        local["score"]["direction_for_this_value"]


def test_41587_low_probe_delivers_no_real_direction():
    token = _token_from_trace(
        "sft_data/deep60_probe_bands_20261207/batch2/traces/"
        "forensic_sft_session_20261207_172454_41587_0.json")
    pack = EvidenceTokenizer.model_visible(token)
    assert pack["score"]["value"] == 0.002675
    assert pack["score"]["direction_for_this_value"] == \
        "weakens whole-image AI-generation suspicion; not Real"
    assert "Never report a low PROBE score as Real evidence" in pack["reading"]


def test_67476_high_probe_is_not_automatic_fake():
    token = _token_from_trace(
        "sft_data/deep60_probe_bands_20261207/batch1/traces/"
        "forensic_sft_session_20261207_160437_67476.json")
    pack = EvidenceTokenizer.model_visible(token)
    assert pack["score"]["value"] == 0.843676
    direction = pack["score"]["direction_for_this_value"]
    assert "greatly strengthens" in direction
    assert "not automatic" in direction
    assert "not automatic High certainty" in pack["reading"]


def test_all_five_band_notes_are_exact():
    expected = {
        0.1: "大幅减弱整图 AI 生成嫌疑",
        0.3: "减弱整图 AI 生成嫌疑",
        0.5: "接近判别阈值，只提供较弱的方向信号",
        0.7: "增强整图 AI 生成嫌疑",
        0.9: "大幅增强整图 AI 生成嫌疑",
    }
    for raw, phrase in expected.items():
        band = _probe_band_from_value(raw)
        assert phrase in band["note"], (raw, band)


def _probe_band_from_value(raw: float) -> dict:
    token = {
        "evidence_id": "E-test",
        "source": "probe_dino_expert",
        "call_id": "probe",
        "capability": "whole_image_origin",
        "evidence_name": "aigi_discriminator_score",
        "status": "measured",
        "measurement_scope": "global",
        "raw_metric": raw,
    }
    return EvidenceTokenizer.model_visible(token)["score"]["raw_band"]
