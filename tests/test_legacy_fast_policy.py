"""Fast mode uses the §14.199.4 prompt/evidence wording; deep stays isolated."""

import hashlib

from mllm.message_builder import build_forensic_prompt
from state_machine.evidence_tokenizer import EvidenceTokenizer


def _probe_token(raw=0.01):
    return {
        "source": "probe_dino_expert",
        "call_id": "probe",
        "evidence_id": "E-test",
        "evidence_name": "aigi_discriminator_score",
        "status": "measured",
        "raw_metric": raw,
        "threshold": 0.5,
        "measurement_scope": "global",
        "capability": "whole_image_origin",
        "phenomenon": "probe anomaly score",
    }


def test_fast_prompt_matches_the_14_84_text_and_deep_hash_is_updated_for_14141():
    fast = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="fast")
    # §14.199.4: fast uses the unified evidence-adoption prompt; deep
    # intentionally keeps the §14.196 B0 baseline prompt hash.
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "de043e128315ba4f"
    assert "FAST MODE — OVERALL VERDICT ONLY" in fast
    assert "Lower bands weaken whole-image AI-generation suspicion" in fast
    assert "do NOT establish overall Real" in fast
    assert "HIGH points to Fake, LOW points to Real" not in fast
    assert "整图真伪" in fast
    assert "TRUFOR METRIC ROLES" in fast and "LOCAL EVIDENCE ADOPTION" in fast
    assert "PIM AUTONOMOUS REVIEW" in fast
    assert "Raw scores below the 0.5 threshold weaken" not in fast

    deep = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep")
    assert hashlib.sha256(deep.encode()).hexdigest()[:16] == "21814714f746a70f"
    assert '"synthesis"' not in deep
    assert "DEEP MODE REPORT BASIS" in deep
    assert "A sufficiently strong upper-band PROBE score strengthens" in deep
    assert "TRUFOR METRIC ROLES" not in deep


def test_fast_and_deep_probe_evidence_packs_use_their_own_wording():
    token = _probe_token(0.01)
    fast = EvidenceTokenizer.model_visible(token, request_mode="fast")
    deep = EvidenceTokenizer.model_visible(token, request_mode="deep")

    assert fast["score"]["direction_for_this_value"] == (
        "weakens_whole_image_ai_generation_suspicion")
    assert "大幅减弱整图 AI 生成嫌疑" in fast["score"]["raw_band"]["note"]
    assert "A low score points to Real" not in fast["reading"]
    assert "do NOT establish overall Real" in fast["reading"]
    assert "do NOT exclude later local editing" in fast["reading"]
    assert "not a counter to local expert evidence" in fast["reading"]
    assert "historical validation context" in fast["reading"]

    assert deep["score"]["direction_for_this_value"] == "Real"
    assert "大幅减弱整图 AI 生成嫌疑" in deep["score"]["raw_band"]["note"]
    assert "lower bins weaken" in deep["reading"]

    high = EvidenceTokenizer.model_visible(
        _probe_token(0.9), request_mode="fast")
    assert high["score"]["direction_for_this_value"] == (
        "strengthens_whole_image_ai_generation_suspicion")
    assert "upper-band score can support overall Fake" in high["reading"]


def test_normal_fast_entry_defaults_to_the_validated_14_84_switches(monkeypatch):
    import main as entry

    seen = {}
    real_builder = entry.build_forensic_prompt

    def spy(*args, **kwargs):
        seen.update(kwargs)
        return real_builder(*args, **kwargs)

    monkeypatch.setattr(entry, "build_forensic_prompt", spy)

    fast = entry.build_pipeline("mock", request_mode="fast", tools=("probe",))
    assert seen["first_look"] is False
    assert seen["fast_first_look"] is False
    assert fast._last_check is False
    assert fast._candidate_exclusion is False

    deep = entry.build_pipeline("mock", request_mode="deep", tools=("probe",))
    assert deep._candidate_exclusion is True

    explicit = entry.build_pipeline(
        "mock", request_mode="fast", tools=("probe",),
        candidate_exclusion=True)
    assert explicit._candidate_exclusion is True
