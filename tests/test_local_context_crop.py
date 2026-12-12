"""§14.124 25% surrounding context crop and spatial prompt invariants."""

from __future__ import annotations

import numpy as np

from experts.pim import MockPIMExpert
from experts.trufor import MockTruForExpert
from mllm.message_builder import build_forensic_prompt


def test_trufor_context_crop_expands_visual_region_only():
    expert = MockTruForExpert(shape=(32, 48))
    expert._last = expert._arrays()
    image = np.zeros((64, 80, 3), dtype=np.uint8)
    _panels, layout = expert.render_region_artifacts(
        image, [10, 20, 50, 60], [125, 250, 625, 750], context_margin=0.25)
    item = layout["anomaly_map"]
    assert item["region_pixels"] == [10, 20, 50, 60]
    assert item["region_normalized_1000"] == [125, 250, 625, 750]
    assert item["crop_pixels"] == [0, 10, 60, 70]
    assert item["crop_size"] == [60, 60]
    assert item["context_margin"] == 0.25
    assert item["context_applied"] is True
    assert item["content_area"] == "expanded same-region context crop"


def test_pim_context_crop_expands_visual_region_only():
    expert = MockPIMExpert()
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    expert.analyze(image)
    _panels, layout = expert.render_region_artifacts(
        image, [20, 40, 60, 100], [200, 200, 600, 500],
        context_margin=0.25)
    item = layout["original_crop"]
    assert item["region_pixels"] == [20, 40, 60, 100]
    assert item["region_normalized_1000"] == [200, 200, 600, 500]
    assert item["crop_pixels"] == [10, 25, 70, 115]
    assert item["crop_size"] == [60, 90]
    assert item["context_applied"] is True


def test_deep_prompt_adds_spatial_and_whole_object_method():
    prompt = build_forensic_prompt(("probe", "trufor", "pim"),
                                   request_mode="deep")
    assert "INTERIOR: object content, texture and structure" in prompt
    assert "BOUNDARY: whether the response follows the object outline" in prompt
    assert "SURROUNDING: lighting, shadow, perspective, scale" in prompt
    assert "whole-object splice, insertion or replacement" in prompt
    assert "actual candidate region" in prompt
    assert "Do not invent visual anomalies" in prompt
    assert "same-region reliability is not high" in prompt
    assert "crop also shows surrounding context" in prompt


def test_controller_passes_25_percent_context_to_trufor_token(tmp_path):
    from PIL import Image
    from experts.probe_dino import MockProbeExpert
    from state_machine.controller import ForensicStateMachine
    from state_machine.evidence_tokenizer import EvidenceTokenizer
    from utils.logger import SessionLogger

    class Scripted:
        def __init__(self, responses):
            self._responses = list(responses)
            self._i = 0
        def generate(self, image_path, history):
            value = self._responses[min(self._i, len(self._responses) - 1)]
            self._i += 1
            return value
        def reset(self):
            self._i = 0
        @property
        def name(self):
            return "scripted"
        @property
        def mode(self):
            return "scripted"

    call = ("<planning>\nSuspected Region: none\n</planning>\n"
            "<call_trufor>[0,0,1000,1000]</call_trufor>")
    verdict = ('<reasoning>strong local evidence</reasoning>\n<verdict>'
               '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
               '"local_manipulation": "Tampered", "suspicious_regions": '
               '[{"bbox": [250, 250, 750, 750], "description": "hotspot"}], '
               '"certainty": "High", "primary_evidence": ["trufor_expert"], '
               '"synthesis": "local evidence", "report": "local evidence"}'
               '</verdict>')
    image = tmp_path / "context.png"
    Image.new("RGB", (64, 64), (30, 50, 70)).save(image)
    fsm = ForensicStateMachine(
        Scripted([call, verdict]),
        {"probe_dino_expert": MockProbeExpert(0.2),
         "trufor_expert": MockTruForExpert(0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=False)
    result = fsm.run(str(image), "Fake")
    token = next(row for row in result["evidence_chain"]
                 if row["source"] == "trufor_expert")
    layout = token["model_image_layout"]["original_crop"]
    assert layout["context_margin"] == 0.25
    assert layout["context_applied"] is True
    assert layout["region_pixels"] != layout["crop_pixels"]
    visible = EvidenceTokenizer.model_visible(token)
    assert visible["artifact_layout"]["original_crop"]["context_applied"] is True
    assert "expands the actual candidate region" in visible["artifact_meaning"]


def test_deep_prompt_adds_reliability_regimes_and_pim_review():
    prompt = build_forensic_prompt(("probe", "trufor", "pim"),
                                   request_mode="deep")
    assert "Strong response + high same-region reliability" in prompt
    assert "Visible response + medium/low reliability" in prompt
    assert "Low response + high reliability" in prompt
    assert "Low response + low reliability" in prompt
    assert "mirror/glass reflection" in prompt
    assert "prefer an actual PIM call" in prompt
    assert "PIM has no independent reliability map" in prompt
    assert "When both local experts have been called" in prompt
