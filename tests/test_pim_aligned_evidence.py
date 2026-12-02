"""PIM map-only evidence: requested region vs actual response, aligned panels."""

from __future__ import annotations

import numpy as np
from PIL import Image

from experts.pim import MockPIMExpert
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


def test_aligned_pim_turn_delivers_four_same_crop_panels(tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_EVIDENCE_PRESENTATION", "aligned_pim")
    path = tmp_path / "pim-aligned.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: [100, 100, 900, 900]\n</planning>\n"
        "<call_trufor>[100, 100, 900, 900]</call_trufor>",
        "<planning>\nSuspected Region: [100, 100, 900, 900]\n</planning>\n"
        "<call_pim>[100, 100, 900, 900]</call_pim>",
        '<reasoning>PIM map reviewed.</reasoning>\n<verdict>'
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
