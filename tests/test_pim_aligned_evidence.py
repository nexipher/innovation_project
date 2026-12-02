"""PIM map-only evidence: requested region vs actual response, aligned panels."""

from __future__ import annotations

import numpy as np
from PIL import Image

from experts.pim import MockPIMExpert
from experts.trufor import MockTruForExpert
from main import build_pipeline
from mllm.message_builder import build_forensic_prompt
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger


def test_region_summary_keeps_requested_region_and_actual_response_separate():
    expert = MockPIMExpert()
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    expert.analyze(image)
    # Mock PIM increases from top to bottom, so the bottom band is high response.
    top = expert.region_summary(
        [0, 0, 20, 200], [0, 0, 100, 1000], "model_bbox", (100, 200))
    bottom = expert.region_summary(
        [80, 0, 100, 200], [800, 0, 1000, 1000], "model_bbox", (100, 200))
    assert top["summary_kind"] == "pim_region"
    assert top["pim_high_fraction"] == 0.0
    assert top["pim_high_response_bbox_normalized_1000"] == [500, 0, 1000, 1000]
    assert top["pim_high_response_overlaps_requested"] is False
    assert top["pim_high_inside_requested_fraction"] == 0.0
    assert bottom["pim_high_fraction"] > 0.9
    assert bottom["pim_high_response_overlaps_requested"] is True
    assert bottom["pim_high_inside_requested_fraction"] == 0.4
    assert bottom["pim_high_response_bbox_normalized_1000"] == [500, 0, 1000, 1000]
    assert "where the PIM map actually responds" in top["note"]


def test_trufor_summary_without_bbox_matches_its_high_response_crop():
    expert = MockTruForExpert()
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    expert.analyze(image)
    summary = expert.region_summary(None, None, "expert_high_response",
                                    (100, 200))
    artifacts, layout = expert.render_region_artifacts(image, None, None)
    assert summary["summary_kind"] == "trufor_region"
    assert summary["requested_region_normalized_1000"] is None
    assert summary["region_source"] == "anomaly_region"
    assert summary["has_significant_high_response"] is True
    assert summary["region_pixels"] == layout["original_crop"]["region_pixels"]
    assert summary["high_response_bbox_pixels"]
    assert "high_response_confidence_mean" in summary
    assert "high_response_low_confidence_fraction" in summary
    assert artifacts and layout["original_crop"]["content_area"] == \
        "high-response inspection crop"


def test_pim_summary_without_bbox_uses_its_own_response_not_a_request():
    expert = MockPIMExpert()
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    expert.analyze(image)
    summary = expert.region_summary(None, None, "expert_high_response",
                                    (100, 200))
    artifacts, layout = expert.render_aligned_evidence(image, None, None)
    assert summary["summary_kind"] == "pim_region"
    assert summary["requested_region_normalized_1000"] is None
    assert summary["region_source"] == "expert_high_response"
    assert summary["high_response_pixels"] > 0
    assert summary["pim_high_response_bbox_pixels"] == \
        layout["original_crop"]["pim_high_response_bbox_pixels"]
    assert layout["original_crop"]["model_requested_region"] is False
    assert layout["original_crop"]["requested_region_pixels"] is None
    assert artifacts


def test_no_high_response_is_explicitly_marked_for_both_experts():
    trufor = MockTruForExpert()
    trufor._last = {"map": np.zeros((64, 64), dtype=np.float32),
                    "conf": np.full((64, 64), 0.8, dtype=np.float32)}
    tsum = trufor.region_summary(None, None, "expert_high_response", (64, 64))
    assert tsum["has_significant_high_response"] is False
    assert tsum["high_response_pixels"] == 0
    assert tsum["region_source"] == "anomaly_peak"
    assert "No high-response pixel" in tsum["note"]

    pim = MockPIMExpert()
    pim._last_map = np.zeros((64, 64), dtype=np.float32)
    psum = pim.region_summary(None, None, "expert_high_response", (64, 64))
    assert psum["has_significant_high_response"] is False
    assert psum["high_response_pixels"] == 0
    assert psum["region_source"] == "anomaly_peak_fallback"
    assert psum["pim_high_response_source"] == "no_high_response"
    assert psum["pim_high_response_bbox_normalized_1000"] is None


def test_no_bbox_local_calls_receive_summaries_and_cross_comparison(
        tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_EVIDENCE_PRESENTATION", "aligned_pim")
    monkeypatch.setenv("FORENSIC_DEEP_LOCAL_REVIEW", "0")
    path = tmp_path / "no-bbox.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_trufor></call_trufor>",
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_pim></call_pim>",
        '<reasoning>Both local maps reviewed.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Uncertain", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "Local maps remain candidates.", '
        '"report": "Local maps remain candidates."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    by_source = {row["source"]: row for row in result["evidence_chain"]}
    trufor = by_source["trufor_expert"]["region_summary"]
    pim = by_source["pim_expert"]
    assert trufor["requested_region_normalized_1000"] is None
    assert trufor["region_source"] in ("anomaly_region", "anomaly_peak")
    assert trufor["has_significant_high_response"] is True
    assert pim["region_summary"]["requested_region_normalized_1000"] is None
    assert pim["region_summary"]["region_source"] == "expert_high_response"
    assert pim["region_summary"]["pim_high_response_bbox_normalized_1000"]
    cross = pim["cross_expert_trufor"]
    assert cross["region_source"] == "pim_high_response"
    assert cross["region_pixels"] == \
        pim["region_summary"]["pim_high_response_bbox_pixels"]
    visible = EvidenceTokenizer.model_visible(pim)
    assert "requested_region_normalized_1000" not in visible["region_summary"]
    assert visible["region_summary"]["region_source"] == "expert_high_response"
    assert "cross_expert_trufor" in visible


def test_pim_without_bbox_does_not_treat_a_prior_trufor_bbox_as_its_request(
        tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_EVIDENCE_PRESENTATION", "aligned_pim")
    monkeypatch.setenv("FORENSIC_DEEP_LOCAL_REVIEW", "0")
    path = tmp_path / "pim-after-trufor-bbox.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: [100, 100, 900, 900]\n</planning>\n"
        "<call_trufor>[100, 100, 900, 900]</call_trufor>",
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_pim></call_pim>",
        '<reasoning>PIM response and prior TruFor map reviewed.</reasoning>\n'
        '<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Uncertain", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "PIM response remains a local candidate.", '
        '"report": "PIM response remains a local candidate."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    pim = next(row for row in result["evidence_chain"]
               if row["source"] == "pim_expert")
    assert pim["region_summary"]["requested_region_normalized_1000"] is None
    assert pim["region_summary"]["region_source"] == "expert_high_response"
    layout = pim["model_image_layout"]["original_crop"]
    assert layout["model_requested_region"] is False
    assert layout["requested_region_pixels"] is None
    assert layout["requested_region_normalized_1000"] is None


def test_pim_first_does_not_use_a_trufor_map_from_the_previous_image(
        tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_EVIDENCE_PRESENTATION", "aligned_pim")
    monkeypatch.setenv("FORENSIC_DEEP_LOCAL_REVIEW", "0")
    path = tmp_path / "pim-first.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    # Simulate the batch reuse: the expert object already holds an earlier
    # image's maps when the next sample starts.
    fsm._experts["trufor_expert"].analyze(
        np.full((64, 64, 3), 127, dtype=np.uint8))
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_pim></call_pim>",
        '<reasoning>PIM only.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Uncertain", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "PIM candidate only.", '
        '"report": "PIM candidate only."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    pim = next(row for row in result["evidence_chain"]
               if row["source"] == "pim_expert")
    assert "aligned_evidence" not in pim
    assert "cross_expert_trufor" not in pim
    assert set(pim["model_image_layout"]) == {"original_crop", "anomaly_map"}


def test_aligned_pim_turn_delivers_four_same_crop_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_EVIDENCE_PRESENTATION", "aligned_pim")
    path = tmp_path / "pim-aligned.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: [100, 100, 900, 900]\n</planning>\n"
        "<call_trufor>[100, 100, 900, 900]</call_trufor>",
        "<planning>\n"
        "Local Evidence Review:\n"
        "- Response location: the central region, normalized [100, 100, 900, 900].\n"
        "- Visible cue / natural explanation: the central object boundary is visible; no watermark is present.\n"
        "- TruFor reliability at this response: the reported high-response reliability is moderate.\n"
        "- Effect on local judgment: the response is a local candidate that PIM should check.\n"
        "Suspected Region: [100, 100, 900, 900]\n</planning>\n"
        "<call_pim>[100, 100, 900, 900]</call_pim>",
        '<reasoning>\n'
        'Local Evidence Review:\n'
        '- Response location: PIM responds in the same central region, normalized [100, 100, 900, 900].\n'
        '- Visible cue / natural explanation: the central object boundary is visible at that original-image location.\n'
        '- TruFor reliability at this response: the high-response reliability is moderate.\n'
        '- Effect on local judgment: PIM supports a local candidate but not a definite Tampered call.\n'
        '- Local evidence relation: PIM and TruFor support the same central region.\n'
        'PIM map reviewed.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Uncertain", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "PIM map is a candidate; local remains uncertain.", '
        '"report": "PIM map is a candidate."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    token = next(row for row in result["evidence_chain"]
                 if row["source"] == "pim_expert")
    assert token["aligned_evidence"] is True
    assert set(token["model_image_layout"]) == {
        "original_crop", "pim_anomaly_map",
        "trufor_anomaly_map", "trufor_confidence_map"}
    crops = {tuple(item["crop_size"])
             for item in token["model_image_layout"].values()}
    boxes = {tuple(item["content_box"])
             for item in token["model_image_layout"].values()}
    assert len(crops) == 1 and len(boxes) == 1
    assert token["region_summary"]["summary_kind"] == "pim_region"
    assert "pim_high_fraction" in token["region_summary"]
    visible = EvidenceTokenizer.model_visible(token)
    assert "PIM anomaly map" in visible["artifact_meaning"]
    assert "Green rectangle" in visible["artifact_meaning"]
    assert visible["region_summary"]["pim_high_response_bbox_normalized_1000"]
    assert visible["artifact_layout"]["pim_anomaly_map"][
        "requested_region_normalized_1000"] == [100, 100, 900, 900]


def test_deep_prompt_adds_pim_interpretation_and_can_be_disabled(monkeypatch):
    prompt = build_forensic_prompt(("probe", "trufor", "pim"),
                                   request_mode="deep")
    assert "PIM EVIDENCE (deep mode)" in prompt
    assert "high-response location" in prompt
    assert "NO image-level score" in prompt
    monkeypatch.setenv("FORENSIC_DEEP_PIM_GUIDANCE", "0")
    without = build_forensic_prompt(("probe", "trufor", "pim"),
                                    request_mode="deep")
    assert "PIM EVIDENCE (deep mode)" not in without
