"""Deep local-evidence review: explain TruFor/PIM before the next action."""

from __future__ import annotations

import json

from PIL import Image

from main import build_pipeline
from mllm.message_builder import build_forensic_prompt
from state_machine.controller import (
    local_evidence_review_issues,
    local_evidence_review_note,
)
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger

REVIEW_TRUFOR = (
    "Local Evidence Review:\n"
    "- Response location: the lower content band, normalized [500, 0, 1000, 1000].\n"
    "- Visible cue / natural explanation: the lower object boundary is visible; no watermark is present.\n"
    "- TruFor reliability at this response: the high-response reliability is moderate.\n"
    "- Effect on local judgment: the response is a local candidate, so PIM should check it.\n"
)

REVIEW_BOTH = (
    "Local Evidence Review:\n"
    "- Response location: PIM responds in the same lower content band, normalized [500, 0, 1000, 1000].\n"
    "- Visible cue / natural explanation: the lower object boundary is visible at that original-image location.\n"
    "- TruFor reliability at this response: the high-response reliability is moderate.\n"
    "- Effect on local judgment: both maps support a local candidate at the same place.\n"
    "- Local evidence relation: the two local measurements support each other at this location.\n"
)


def test_review_requires_all_parts_and_accepts_a_complete_one():
    complete = ("<planning>\n" + REVIEW_BOTH
                + "Suspected Region: none\n</planning>\n"
                  "<call_pim></call_pim>")
    assert local_evidence_review_issues(
        complete, need_trufor=True, need_both=True) == []

    missing = ("<planning>\n" + REVIEW_TRUFOR
               + "Suspected Region: none\n</planning>\n"
                 "<call_pim></call_pim>")
    issues = local_evidence_review_issues(
        missing, need_trufor=True, need_both=True)
    assert "local_evidence_relation" in issues

    no_block = ("<planning>\nSuspected Region: none\n</planning>\n"
                "<call_pim></call_pim>")
    assert "review_block" in local_evidence_review_issues(no_block)
    note = local_evidence_review_note(
        ["review_block", "trufor_reliability"],
        need_trufor=True, need_both=False, latest_tool="trufor")
    assert "深判局部证据解释检查" in note
    assert "TruFor reliability at this response" in note


def test_deep_prompt_requires_review_and_fast_prompt_does_not():
    deep = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep")
    fast = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="fast")
    assert "LOCAL EVIDENCE REVIEW (deep mode)" in deep
    assert "Local Evidence Review:" in deep
    assert "OMIT this line entirely" in deep
    assert "LOCAL EVIDENCE REVIEW (deep mode)" not in fast


def test_missing_review_is_corrected_once_then_the_call_executes(tmp_path):
    path = tmp_path / "review.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    bad_call = ("<planning>\nSuspected Region: none\n</planning>\n"
                "<call_pim></call_pim>")
    good_call = ("<planning>\n" + REVIEW_TRUFOR
                 + "Suspected Region: none\n</planning>\n"
                   "<call_pim></call_pim>")
    final = (
        "<reasoning>\n" + REVIEW_BOTH
        + 'Both local maps reviewed; local remains a candidate.</reasoning>\n'
          '<verdict>'
          '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
          '"local_manipulation": "Uncertain", "suspicious_regions": [], '
          '"certainty": "Medium", "primary_evidence": [], '
          '"synthesis": "两类局部证据在同一区域给出候选，但不足以确认具体编辑；'
          '整图来源高分支持生成。", '
          '"report": "局部候选不足以确认编辑；整图来源支持生成。"}</verdict>')
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_trufor></call_trufor>",
        bad_call,
        good_call,
        final,
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")

    corrections = [
        turn["value"] for turn in result["conversation"]
        if turn["from"] == "user"
        and "深判局部证据解释检查" in turn["value"]]
    assert len(corrections) == 1
    assert "Response location" in corrections[0]
    assert result["expert_call_count"] == 2
    assert result["skipped_duplicate_calls"] == 0
    pim_tokens = [row for row in result["evidence_chain"]
                  if row["source"] == "pim_expert"]
    assert len(pim_tokens) == 1
    assert result["final_verdict"]["verdict"] == "Fake"

    metadata = json.loads(
        open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    checks = metadata["local_explanation_checks"]
    assert len(checks) == 2
    assert checks[0]["source"] == "trufor_expert"
    assert checks[0]["correction_sent"] is True
    assert checks[0]["original_issues"] == ["review_block"]
    assert checks[0]["status"] == "pass_after_correction"
    assert checks[1]["source"] == "pim_expert"
    assert checks[1]["correction_sent"] is False
    assert checks[1]["status"] == "pass"
    assert metadata["local_explanation_corrections"] == 1
