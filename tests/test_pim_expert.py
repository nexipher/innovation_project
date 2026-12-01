"""PIM is an optional map-only local expert."""

from __future__ import annotations

from PIL import Image

from experts.capabilities import load_registry
from main import build_pipeline
from mllm.message_builder import build_forensic_prompt
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger


def test_pim_is_registered_as_a_map_only_local_tool():
    registry = load_registry()
    binding = registry.require("pim")
    assert binding.source_name == "pim_expert"
    assert binding.capability == "local_manipulation"
    prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    assert "<call_pim>" in prompt
    assert "NO image-level score" in prompt
    assert "local_manipulation" in prompt


def test_mock_pim_call_routes_to_the_expert_and_keeps_map_only_evidence(tmp_path):
    path = tmp_path / "x.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="fast")
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_pim></call_pim>",
        '<reasoning>PIM heatmap reviewed.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "report": "PIM map is a candidate."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    assert [token.get("call_id") for token in result["evidence_chain"]] == ["pim"]
    token = result["evidence_chain"][0]
    assert token["source"] == "pim_expert"
    assert token["raw_metric"] is None
    assert token["score_available"] is False
    assert set(token["model_image_layout"]) == {"original_crop", "anomaly_map"}
    visible = EvidenceTokenizer.model_visible(token)
    assert visible["score"]["value"] is None
    assert "no image-level score" in visible["score"]["direction_for_this_value"]
    assert "NO confidence map" in visible["artifact_meaning"]
    assert result["final_verdict"]["verdict"] == "Fake"
