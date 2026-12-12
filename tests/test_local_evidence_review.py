"""Deep local-evidence explanation: natural audit, not a fixed-format gate."""

from __future__ import annotations

import json

from PIL import Image

from main import build_pipeline
from mllm.message_builder import build_forensic_prompt
from state_machine.controller import (
    local_explanation_components,
    local_explanation_observed,
)
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

NATURAL_TRUFOR = (
    "TruFor 的高响应落在画面右下的水印区域 [700, 350, 1000, 990]；"
    "原图该处可见 Imagen 水印和墙面纹理，可靠性 0.81；"
    "这个响应主要影响该水印热区的局部判断，不能解释其他独立的内容热区。"
)

NATURAL_BOTH = (
    "PIM 的响应也落在右下 [700, 350, 1000, 990]，原图是水印与墙面，"
    "TruFor 在该处的可靠性约 0.81；两处响应指向同一水印热区，"
    "局部仍只能作为候选，不能外推到整张图。"
)


def test_natural_explanation_is_audited_without_fixed_fields():
    text = "<reasoning>" + NATURAL_TRUFOR + "</reasoning>"
    components = local_explanation_components(text, need_trufor=True)
    assert components["location"] is True
    assert components["visible"] is True
    assert components["effect"] is True
    assert components["reliability"] is True
    assert local_explanation_observed(text, need_trufor=True)

    missing = "<reasoning>PIM 看起来还可以。</reasoning>"
    assert not local_explanation_observed(missing)


def test_deep_prompt_uses_natural_scoped_explanation():
    deep = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep")
    fast = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="fast")
    assert "LOCAL EVIDENCE EXPLANATION (deep mode)" in deep
    assert "first name the original content" in deep
    assert "region response and same-region reliability separately" in deep
    assert "hotspot's position, extent and covered content" in deep
    assert "Local edits may be invisible" in deep
    assert "must match the actual hotspot and visible structure" in deep
    assert "FIELD SEMANTICS (deep mode; read once, do not restate)" in deep
    assert "`local_manipulation` answers whether local content editing exists" in deep
    assert "When it is `Tampered`, `verdict` MUST be `Fake`" in deep
    assert "PROBE's own detection tendency, not the overall verdict" in deep
    assert "Low PROBE and local `Tampered` can coexist" in deep
    assert "Local Evidence Review" not in deep
    assert "Response location:" not in deep
    assert "LOCAL EVIDENCE EXPLANATION (deep mode)" not in fast


def test_missing_fixed_heading_does_not_trigger_a_correction(tmp_path):
    path = tmp_path / "natural-review.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    final = (
        "<reasoning>" + NATURAL_BOTH + "</reasoning>\n"
        '<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Uncertain", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "局部水印热区只解释该处，其他内容仍需单独判断。", '
        '"report": "局部水印热区不足以确认内容编辑。"}</verdict>')
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_trufor></call_trufor>",
        # Natural prose, no "Local Evidence Review" heading or fixed fields.
        "<planning>" + NATURAL_TRUFOR
        + "Suspected Region: none\n</planning>\n"
          "<call_pim></call_pim>",
        final,
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")

    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user"]
    assert not any("局部证据解释检查" in note or
                   "Local Evidence Review" in note for note in notes)
    assert result["expert_call_count"] == 2
    assert result["skipped_duplicate_calls"] == 0
    metadata = json.loads(
        open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    checks = metadata["local_explanation_checks"]
    assert len(checks) == 2
    assert all(c["correction_sent"] is False for c in checks)
    assert all(c["status"] == "observed" for c in checks)
    assert metadata["local_explanation_corrections"] == 0
    assert metadata["local_explanations_observed"] == 2


def test_unexplained_action_is_still_not_blocked(tmp_path):
    path = tmp_path / "no-explanation.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_trufor></call_trufor>",
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_pim></call_pim>",
        '<reasoning>PIM reviewed.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Uncertain", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "Local evidence remains insufficient.", '
        '"report": "Local evidence remains insufficient."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")

    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user"]
    assert not any("局部证据解释检查" in note for note in notes)
    assert result["expert_call_count"] == 2
    assert result["skipped_duplicate_calls"] == 0
    metadata = json.loads(
        open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    checks = metadata["local_explanation_checks"]
    assert len(checks) == 2
    assert all(c["correction_sent"] is False for c in checks)
    assert all(c["status"] == "not_detected" for c in checks)
    assert metadata["local_explanation_corrections"] == 0
    assert metadata["local_explanations_not_detected"] == 2
