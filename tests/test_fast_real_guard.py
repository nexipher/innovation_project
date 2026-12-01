"""Fast-only Real closing guard.

A low whole-image score weakens whole-image generation suspicion; it says
nothing about local editing.  When the model is about to close Real with a
local tool still callable and unmeasured, the controller asks once whether
local editing remains a material issue.  The model may call the local tool,
justify Real, or return Uncertain.  Fake conclusions and the first-turn
tool-choice rules are untouched.
"""

from __future__ import annotations

import json

import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from state_machine.controller import ForensicStateMachine
from utils.logger import SessionLogger

pytestmark = pytest.mark.core

CALL_PROBE = ("<planning>\nSuspected Region: none\n"
              "Suspected Anomalies: none obvious\n</planning>\n"
              "<call_probe></call_probe>")
CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
REAL = ('<reasoning>整图低分，局部未见异常。</reasoning>\n<verdict>'
        '{"verdict": "Real", "report": "整图来源低分。"}</verdict>')
REAL_JUSTIFIED = ('<reasoning>局部编辑不是影响结论的疑点。</reasoning>\n<verdict>'
                  '{"verdict": "Real", "report": "整图低分且无局部疑点。"}</verdict>')
FAKE = ('<reasoning>局部分数高，支持篡改。</reasoning>\n<verdict>'
        '{"verdict": "Fake", "report": "局部工具支持篡改。"}</verdict>')


class _Expert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name: str, score: float):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon=f"mock score {self.score:.2f}.",
            reasoning="deterministic mock.",
            strength=self.score,
            source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Real",
            interpretation_text="mock.",
            raw_metric=self.score,
        )


class _Scripted:
    def __init__(self, responses):
        self._responses = list(responses)
        self._index = 0

    def generate(self, image_path, history):
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        return value

    def reset(self):
        self._index = 0

    @property
    def name(self):
        return "scripted"

    @property
    def mode(self):
        return "scripted"


def _run(tmp_path, responses, guard=True, last_check=False):
    path = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="fast",
        fast_real_guard=guard,
        last_check=last_check,
    )
    return fsm.run(str(path), "Fake")


def _notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user" and "快判 Real 结案检查" in turn["value"]]


def test_guard_asks_once_then_the_model_can_call_the_local_tool(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, CALL_TRUFOR, FAKE])
    assert len(_notes(result)) == 1
    note = _notes(result)[0]
    assert "异常图、可靠性图和原图" in note
    assert "局部分数高本身不直接决定 Fake" in note
    assert result["expert_call_count"] == 2
    assert [token["call_id"] for token in result["evidence_chain"]] == [
        "probe", "trufor"]
    assert result["final_verdict"]["verdict"] == "Fake"
    checks = result["final_verdict"]["fast_real_check"]
    assert checks[-1]["after_check"] == "called"
    assert checks[-1]["called_tool"] == "trufor"


def test_shared_last_check_enables_the_fast_real_guard(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, CALL_TRUFOR, FAKE],
                  guard=False, last_check=True)
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Fake"


def test_guard_allows_real_when_the_model_justifies_it(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, REAL_JUSTIFIED])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    checks = result["final_verdict"]["fast_real_check"]
    assert checks[-1]["after_check"] == "concluded_without_new_measurement"


def test_guard_is_off_in_the_baseline(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL], guard=False)
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    metadata = json.load(open(result["sft_data_path"], encoding="utf-8"))["metadata"]
    assert metadata["fast_real_guard"] is False
    assert metadata["fast_real_guard_checks"] == []


def test_a_local_first_fake_conclusion_is_not_delayed(tmp_path):
    # The model may still choose the local tool first and close on it.
    path = tmp_path / "z.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces3")),
        request_mode="fast",
        fast_real_guard=True,
    )
    result = fsm.run(str(path), "Fake")
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["evidence_chain"][0]["call_id"] == "trufor"
    assert result["final_verdict"]["verdict"] == "Fake"


def test_a_single_expert_fake_conclusion_is_not_delayed(tmp_path):
    # High whole-image score: the guard condition is not met.
    path = tmp_path / "y.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_PROBE, FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.95),
         "trufor_expert": _Expert("trufor_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces2")),
        request_mode="fast",
        fast_real_guard=True,
    )
    result = fsm.run(str(path), "Fake")
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"
