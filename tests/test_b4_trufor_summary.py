"""Old-B runtime with the new TruFor no-bbox high-response summary."""

from __future__ import annotations

import numpy as np
from PIL import Image

from experts.trufor import MockTruForExpert
from main import build_pipeline
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger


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


def test_no_high_response_is_explicitly_marked():
    expert = MockTruForExpert()
    expert._last = {"map": np.zeros((64, 64), dtype=np.float32),
                    "conf": np.full((64, 64), 0.8, dtype=np.float32)}
    summary = expert.region_summary(None, None, "expert_high_response",
                                    (64, 64))
    assert summary["has_significant_high_response"] is False
    assert summary["high_response_pixels"] == 0
    assert summary["region_source"] == "anomaly_peak"
    assert "No high-response pixel" in summary["note"]


def test_no_bbox_trufor_call_receives_a_visible_summary(tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_EVIDENCE_PRESENTATION", "aligned_pim")
    path = tmp_path / "no-bbox.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_trufor></call_trufor>",
        '<reasoning>The local map is reviewed.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Tampered", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "The local response is a candidate.", '
        '"report": "The local response is a candidate."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    by_source = {row["source"]: row for row in result["evidence_chain"]}
    token = by_source["trufor_expert"]
    summary = token["region_summary"]
    assert token["model_delivered"] == "slim"
    assert summary["requested_region_normalized_1000"] is None
    assert summary["region_source"] in ("anomaly_region", "anomaly_peak")
    assert summary["has_significant_high_response"] is True
    assert summary["high_response_confidence_mean"] is not None
    visible = EvidenceTokenizer.model_visible(token)
    assert visible["region_summary"]["high_response_confidence_mean"] == \
        summary["high_response_confidence_mean"]
    assert visible["region_summary"]["high_response_bbox_normalized_1000"] == \
        summary["high_response_bbox_normalized_1000"]
    assert "pim_expert" not in by_source
