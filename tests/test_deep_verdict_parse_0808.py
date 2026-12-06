"""Regression for the 0808 deep conclusion parse defect.

The fixture is the real 0808 deep trace from commit 7dc5f54c.  Rounds 5,
6 and 7 quote `<verdict>` inside `<planning>` and then emit the actual
outer Real verdict.  The parser must act on the outer verdict only.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from state_machine.controller import ForensicStateMachine
from tests.test_deep_local_hint import _Expert, _Scripted
import state_machine.controller as controller_module
import state_machine.halting_v3 as halting_v3
from utils.logger import SessionLogger
from utils.parser import Parser

FIXTURE = Path(__file__).parent / "fixtures" / "deep_0808_verdict_rounds.json"
ROUNDS = json.loads(FIXTURE.read_text(encoding="utf-8"))["rounds"]
CALLS = [
    "<planning>\nSuspected Region: none\n</planning>\n<call_probe>",
    "<planning>\nSuspected Region: none\n</planning>\n<call_trufor>",
    "<planning>\nSuspected Region: none\n</planning>\n<call_pim>",
]


@pytest.mark.parametrize("round_no", ("5", "6", "7"))
def test_0808_outer_verdict_wins_over_planning_literal(round_no):
    text = ROUNDS[round_no]
    verdict = Parser.parse_verdict(text)
    assert verdict is not None
    assert verdict["verdict"] == "Real"
    assert verdict["whole_image_generation"] == "Real"
    assert verdict["local_manipulation"] == "Not tampered"
    action = Parser.protocol_action(text, {"probe", "trufor", "pim"})
    assert action == {"calls": [], "verdict": True, "violation": None}
    assert Parser.validate_tag_structure(text) == (True, "")


def test_verdict_json_may_quote_reasoning_tag():
    report = "报告原文：<reasoning>是推理块，不是动作</reasoning>；<call_probe> 也只是字符串"
    text = ("<reasoning>外层推理</reasoning>\n<verdict>"
            + json.dumps({"verdict": "Real", "report": report},
                         ensure_ascii=False)
            + "</verdict>")
    verdict = Parser.parse_verdict(text)
    assert verdict is not None
    assert verdict["verdict"] == "Real"
    assert verdict["report"] == report
    action = Parser.protocol_action(text, {"probe", "trufor", "pim"})
    assert action == {"calls": [], "verdict": True, "violation": None}
    assert Parser.validate_tag_structure(text) == (True, "")


def test_verdict_json_may_contain_closing_tag_and_escaped_quotes():
    report = '报告原文：字面量 </verdict>；引号 "quoted" 和反斜杠 \\ 保留'
    text = ("<reasoning>外层推理</reasoning>\n<verdict>"
            + json.dumps({"verdict": "Real", "report": report},
                         ensure_ascii=False)
            + "</verdict>")
    verdict = Parser.parse_verdict(text)
    assert verdict is not None
    assert verdict["verdict"] == "Real"
    assert verdict["report"] == report
    assert Parser.validate_tag_structure(text) == (True, "")


MIXED_CALL_VERDICT = (
    CALLS[0] + "\n"
    '<verdict>{"verdict": "Real", "report": "mixed"}</verdict>')


def test_mixed_call_and_verdict_is_not_an_adoptable_conclusion():
    assert Parser.parse_verdict(MIXED_CALL_VERDICT) is None
    action = Parser.protocol_action(MIXED_CALL_VERDICT,
                                    {"probe", "trufor", "pim"})
    assert action["violation"] == "call_and_verdict"
    valid, _ = Parser.validate_tag_structure(MIXED_CALL_VERDICT)
    assert not valid


def test_two_top_level_verdicts_are_rejected():
    first = ('<verdict>{"verdict": "Real", "report": "first"}</verdict>')
    second = ('<verdict>{"verdict": "Fake", "report": "second"}</verdict>')
    text = "<reasoning>两个结论</reasoning>" + first + second
    assert Parser.parse_verdict(text) is None
    action = Parser.protocol_action(text, {"probe", "trufor", "pim"})
    assert action["violation"] == "multiple_verdicts"
    assert action["verdict"] is True
    valid, message = Parser.validate_tag_structure(text)
    assert not valid
    assert "多个" in message


def test_planning_only_verdict_is_not_an_action():
    text = ('<planning>\nTool Target: <verdict>{"verdict": "Fake"}</verdict>\n'
            '</planning>')
    assert Parser.parse_verdict(text) is None
    assert not Parser.has_verdict(text)
    valid, message = Parser.validate_tag_structure(text)
    assert not valid
    assert "verdict" in message or "call" in message


def test_unclosed_reasoning_block_is_a_format_error():
    text = ('<reasoning>draft <verdict>{"verdict": "Real"}</verdict>')
    assert Parser.parse_verdict(text) is None
    valid, message = Parser.validate_tag_structure(text)
    assert not valid
    assert "reasoning" in message


def test_planning_only_tool_reference_is_not_a_top_level_call():
    text = "<planning>I will use <call_probe> later.</planning>"
    assert not Parser.has_call(text)
    valid, _ = Parser.validate_tag_structure(text)
    assert not valid


def test_two_real_calls_are_still_refused():
    text = ("<planning>two tools</planning>\n"
            "<call_probe></call_probe><call_pim></call_pim>")
    action = Parser.protocol_action(text, {"probe", "trufor", "pim"})
    assert action["violation"] == "multiple_calls"
    assert len(action["calls"]) == 2
    assert action["verdict"] is False


def test_prose_tool_reference_does_not_become_a_second_action():
    text = ("<planning>I used <call_probe> and I will write <verdict> later."
            "</planning>\n<call_pim></call_pim>")
    action = Parser.protocol_action(text, {"probe", "trufor", "pim"})
    assert action["violation"] is None
    assert action["calls"] == [("pim", None)]
    assert action["verdict"] is False


def _run(responses, tmp_path):
    path = tmp_path / "image.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.1),
         "trufor_expert": _Expert("trufor_expert", 0.2, with_map=True),
         "pim_expert": _Expert("pim_expert", 0.2, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep",
        last_check=False,
    )
    return fsm.run(str(path), "Real")


@pytest.mark.parametrize("round_no", ("5", "6", "7"))
def test_normal_deep_conclusion_adopts_outer_real(round_no, tmp_path):
    result = _run(CALLS + [ROUNDS[round_no]], tmp_path)
    verdict = result["final_verdict"]
    assert verdict["verdict"] == "Real"
    assert verdict["whole_image_generation"] == "Real"
    assert verdict["local_manipulation"] == "Not tampered"
    assert result["halting_reason"] == "model_concluded"


def test_controller_does_not_adopt_mixed_call_and_verdict(tmp_path):
    result = _run([MIXED_CALL_VERDICT, MIXED_CALL_VERDICT], tmp_path)
    assert result["final_verdict"]["verdict"] not in ("Real", "Fake")
    assert result["expert_call_count"] == 0


def test_controller_does_not_adopt_first_of_two_top_level_verdicts(tmp_path):
    two = ("<reasoning>two conclusions</reasoning>"
           '<verdict>{"verdict": "Real", "report": "first"}</verdict>'
           '<verdict>{"verdict": "Fake", "report": "second"}</verdict>')
    result = _run([CALLS[0], two, two], tmp_path)
    assert result["final_verdict"]["verdict"] != "Real"
    assert result["final_verdict"]["verdict"] != "Fake"
    assert result["halting_reason"] in ("format_failure", "budget_exhausted")


def test_forced_closing_does_not_adopt_first_of_two_verdicts(
        monkeypatch, tmp_path):
    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
    monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
    two = ("<reasoning>two conclusions</reasoning>"
           '<verdict>{"verdict": "Real", "report": "first"}</verdict>'
           '<verdict>{"verdict": "Fake", "report": "second"}</verdict>')
    result = _run([CALLS[0], two], tmp_path)
    assert result["final_verdict"]["verdict"] not in ("Real", "Fake")
    assert result["halting_reason"] == "budget_exhausted"


def test_forced_closing_does_not_adopt_mixed_call_and_verdict(
        monkeypatch, tmp_path):
    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
    monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
    result = _run([MIXED_CALL_VERDICT, MIXED_CALL_VERDICT], tmp_path)
    assert result["final_verdict"]["verdict"] not in ("Real", "Fake")
    assert result["halting_reason"] == "budget_exhausted"
    assert result["expert_call_count"] == 0


@pytest.mark.parametrize("round_no", ("5", "6", "7"))
def test_forced_closing_adopts_outer_real(round_no, monkeypatch, tmp_path):
    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
    monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
    result = _run([CALLS[0], ROUNDS[round_no]], tmp_path)
    verdict = result["final_verdict"]
    assert verdict["verdict"] == "Real"
    assert verdict["whole_image_generation"] == "Real"
    assert verdict["local_manipulation"] == "Not tampered"
    assert result["halting_reason"] == "budget_exhausted"
