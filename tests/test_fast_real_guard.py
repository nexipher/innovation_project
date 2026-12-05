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
CLOSING_YES = ("<closing>是</closing>\n"
               "<closing_reason>现有证据已足够。</closing_reason>\n")
CLOSING_NO = ("<closing>否</closing>\n"
              "<closing_reason>还需局部专家解决疑点。</closing_reason>\n")
CALL_TRUFOR = (CLOSING_NO + "<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
REAL = (CLOSING_YES + '<reasoning>整图低分，局部未见异常。</reasoning>\n<verdict>'
        '{"verdict": "Real", "report": "整图来源低分。"}</verdict>')
REAL_JUSTIFIED = (CLOSING_YES + '<reasoning>局部编辑不是影响结论的疑点。</reasoning>\n<verdict>'
                  '{"verdict": "Real", "report": "整图低分且无局部疑点。"}</verdict>')
BARE_TRUFOR_CALL = ("<planning>\nSuspected Region: none\n</planning>\n"
                    "<call_trufor></call_trufor>")
REAL_CLOSING_ONLY = (CLOSING_YES +
                     '<verdict>{"verdict": "Real", "report": "整图来源低分。"}'
                     '</verdict>')
REAL_NO_CLOSING = ('<reasoning>整图低分，局部未见异常。</reasoning>\n<verdict>'
                   '{"verdict": "Real", "report": "整图来源低分。"}</verdict>')
YES_WITH_CALL = (CLOSING_YES + "<planning>\nSuspected Region: none\n</planning>\n"
                 "<call_trufor></call_trufor>")
FAKE = (CLOSING_YES + '<reasoning>局部分数高，支持篡改。</reasoning>\n<verdict>'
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


def _run(tmp_path, responses, guard=True, last_check=False, probe_score=0.2):
    path = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", probe_score),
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


def test_low_probe_real_is_blocked_even_when_the_model_justifies_it(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, REAL_JUSTIFIED])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Uncertain"
    assert result["final_verdict"]["low_probe_fallback"]["reason"] == (
        "low_probe_without_local")
    checks = result["final_verdict"]["fast_real_check"]
    assert checks[-1]["after_check"] == "concluded_without_new_measurement"


def test_fast_closing_gate_requires_a_decision_before_the_verdict(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL_NO_CLOSING, REAL], guard=False,
                  probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user"
                   and "专家证据返回后" in turn["value"]]
    assert len(corrections) == 1
    assert result["final_verdict"]["verdict"] == "Real"
    metadata = json.load(open(result["sft_data_path"], encoding="utf-8"))["metadata"]
    checks = metadata["fast_closing_checks"]
    assert [check["status"] for check in checks] == ["violation", "pass"]
    assert checks[0]["closing"] is None


def test_fast_closing_verdict_does_not_require_a_reasoning_block(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL_CLOSING_ONLY], guard=False,
                  probe_score=0.95)
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["expert_call_count"] == 1
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "输出格式错误" in turn["value"]]
    assert corrections == []


def test_fast_closing_gate_rejects_yes_with_a_call(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, YES_WITH_CALL, REAL], guard=False,
                  probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user"
                   and "却发起了工具调用" in turn["value"]]
    assert len(corrections) == 1
    # The call in the “是” turn was refused; only the first probe ran.
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    metadata = json.load(open(result["sft_data_path"], encoding="utf-8"))["metadata"]
    assert metadata["fast_closing_checks"][0]["status"] == "violation"
    assert metadata["fast_closing_checks"][0]["calls"] == ["trufor"]


def test_low_probe_real_triggers_evidence_check_then_allows_local_followup(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, CALL_TRUFOR, FAKE], guard=False)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user"
                   and "PROBE 低分只减弱整图生成嫌疑" in turn["value"]]
    assert len(corrections) == 1
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Fake"
    metadata = json.load(open(result["sft_data_path"], encoding="utf-8"))["metadata"]
    statuses = [check["status"] for check in metadata["fast_closing_checks"]]
    assert statuses == ["evidence_check", "pass", "pass"]


def test_low_probe_correction_executes_a_bare_local_call(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, BARE_TRUFOR_CALL, FAKE],
                  guard=False)
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Fake"
    metadata = json.load(open(result["sft_data_path"], encoding="utf-8"))["metadata"]
    checks = metadata["fast_closing_checks"]
    assert [check["status"] for check in checks] == [
        "evidence_check", "call_confirmed_no", "pass"]
    assert checks[1]["closing"] == "否（由调用动作确认）"
    assert checks[1]["calls"] == ["trufor"]


def test_low_probe_fallback_cannot_adopt_real(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL], guard=False)
    assert result["final_verdict"]["verdict"] == "Uncertain"
    fallback = result["final_verdict"]["low_probe_fallback"]
    assert fallback["reason"] == "low_probe_without_local"
    assert fallback["original_verdict"] == "Real"


def test_strong_probe_fake_passes_without_the_low_probe_check(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, FAKE], guard=False, probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user"
                   and "PROBE 低分只减弱整图生成嫌疑" in turn["value"]]
    assert corrections == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"


def test_valid_local_measurement_prevents_the_low_probe_real_check(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, REAL], guard=False)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user"
                   and "PROBE 低分只减弱整图生成嫌疑" in turn["value"]]
    assert corrections == []
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Real"


def test_guard_is_off_in_the_baseline(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL], guard=False,
                  probe_score=0.95)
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
