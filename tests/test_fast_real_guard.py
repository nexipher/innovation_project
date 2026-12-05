"""Fast-mode action protocol and the low-PROBE Real rule.

Fast mode has exactly one action per turn.  The action itself states whether
the model can close: a call means the evidence is insufficient, a Real/Fake
verdict means it can close, and an Uncertain verdict means it cannot close
and has no useful follow-up.  Multiple actions or no legal action are format
errors.  The optional Real guard and the low-PROBE adoption rule are
independent of the closing format: a low whole-image score without a local
measurement can never be adopted as Real.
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
CALL_PIM = ("<planning>\nSuspected Region: none\n</planning>\n"
            "<call_pim></call_pim>")
REAL = ('<reasoning>整图低分，局部未见异常。</reasoning>\n<verdict>'
        '{"verdict": "Real", "report": "整图来源低分。"}</verdict>')
REAL_JUSTIFIED = (
    '<reasoning>局部编辑不是影响结论的疑点。</reasoning>\n<verdict>'
    '{"verdict": "Real", "report": "整图低分且无局部疑点。"}</verdict>')
REAL_ONLY = ('<verdict>{"verdict": "Real", "report": "整图来源低分。"}'
             '</verdict>')
FABRICATED_REAL = (
    '<reasoning>TruFor 返回 0.98，局部异常。</reasoning>\n<verdict>'
    '{"verdict": "Real", "report": "TruFor 返回 0.98。"}</verdict>')
FAKE = ('<reasoning>局部分数高，支持篡改。</reasoning>\n<verdict>'
        '{"verdict": "Fake", "report": "局部工具支持篡改。"}</verdict>')
UNCERTAIN = ('<reasoning>只有低分 PROBE，无法继续。</reasoning>\n<verdict>'
             '{"verdict": "Uncertain", "report": "现有证据不足，无法继续。"}'
             '</verdict>')
MIXED = ('<verdict>{"verdict": "Real", "report": "整图来源低分。"}'
         '</verdict>\n<planning>\nSuspected Region: none\n</planning>\n'
         '<call_trufor></call_trufor>')
TWO_CALLS = (CALL_TRUFOR + "\n" + CALL_PIM)
NO_ACTION = "<planning>\nSuspected Region: none\n先观察。</planning>"
BURIED_CALL = ("<planning>\nSuspected Region: none\n"
               "Expert Target & Hypothesis: <call_trufor>\n</planning>")
BAD_VERDICT = "<verdict>{not json}</verdict>"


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
         "trufor_expert": _Expert("trufor_expert", 0.9),
         "pim_expert": _Expert("pim_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="fast",
        fast_real_guard=guard,
        last_check=last_check,
    )
    return fsm.run(str(path), "Fake")


def _notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user" and "快判 Real 结案检查" in turn["value"]]


def _metadata(result):
    with open(result["sft_data_path"], encoding="utf-8") as handle:
        return json.load(handle)["metadata"]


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


def test_fast_single_verdict_action_needs_no_reasoning_block(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL_ONLY], guard=False,
                  probe_score=0.95)
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["expert_call_count"] == 1
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "输出格式错误" in turn["value"]]
    assert corrections == []


def test_fast_single_call_action_executes_without_a_closing_block(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, FAKE], guard=False)
    assert result["expert_call_count"] == 2
    assert [token["call_id"] for token in result["evidence_chain"]] == [
        "probe", "trufor"]
    assert result["final_verdict"]["verdict"] == "Fake"


def test_second_legal_local_call_after_pim_executes(tmp_path):
    result = _run(tmp_path, [CALL_PIM, CALL_TRUFOR, FAKE], guard=False)
    assert result["expert_call_count"] == 2
    assert [token["call_id"] for token in result["evidence_chain"]] == [
        "pim", "trufor"]
    assert result["final_verdict"]["verdict"] == "Fake"


def test_fast_call_and_verdict_in_one_turn_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, MIXED, REAL], guard=False,
                  probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "协议要求" in turn["value"]]
    assert len(corrections) == 1
    # The mixed turn is refused; only probe ran before the legal Real turn.
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert _metadata(result)["protocol_violations"] == 1


def test_fast_two_calls_in_one_turn_is_a_format_error(tmp_path):
    result = _run(tmp_path, [TWO_CALLS, FAKE], guard=False)
    assert result["expert_call_count"] == 0
    assert result["unique_evidence_count"] == 0
    assert _metadata(result)["protocol_violations"] == 1


def test_fast_turn_without_an_action_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, NO_ACTION, REAL], guard=False,
                  probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "输出格式错误" in turn["value"]]
    assert len(corrections) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"


def test_fast_call_buried_in_prose_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, BURIED_CALL, REAL], guard=False,
                  probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "不会被执行" in turn["value"]]
    assert len(corrections) == 1
    assert "<call_trufor></call_trufor>" in corrections[0]
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"


def test_fast_unparseable_verdict_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, BAD_VERDICT, REAL], guard=False,
                  probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "输出格式错误" in turn["value"]]
    assert len(corrections) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"


def test_uncertain_is_the_model_conclusion_when_no_followup_is_useful(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, UNCERTAIN], guard=False)
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Uncertain"
    assert "low_probe_fallback" not in result["final_verdict"]
    assert result["final_verdict"]["conclusion"]["source"] == "candidate"


def test_correction_returning_real_is_still_blocked(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, FABRICATED_REAL, REAL], guard=False)
    assert result["final_verdict"]["conclusion"]["source"] == "correction"
    assert result["final_verdict"]["evidence_check"]["status"] == (
        "pass_after_correction")
    assert result["final_verdict"]["verdict"] == "Uncertain"
    assert result["final_verdict"]["low_probe_fallback"]["reason"] == (
        "low_probe_without_local")


def test_budget_forced_real_is_blocked_without_local(tmp_path, monkeypatch):
    import state_machine.controller as controller_module
    from state_machine import halting_v3

    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
    monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
    result = _run(tmp_path, [CALL_PROBE, REAL], guard=False)
    assert result["halting_reason"] == "budget_exhausted"
    assert result["final_verdict"]["conclusion"]["source"] == "closing_turn"
    assert result["final_verdict"]["verdict"] == "Uncertain"
    assert result["final_verdict"]["low_probe_fallback"]["reason"] == (
        "low_probe_without_local")


def test_low_probe_fallback_cannot_adopt_real(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL], guard=False)
    assert result["final_verdict"]["verdict"] == "Uncertain"
    fallback = result["final_verdict"]["low_probe_fallback"]
    assert fallback["reason"] == "low_probe_without_local"
    assert fallback["original_verdict"] == "Real"


def test_strong_probe_fake_closes_in_one_action(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, FAKE], guard=False, probe_score=0.95)
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"
    assert "low_probe_fallback" not in result["final_verdict"]


def test_valid_local_measurement_prevents_the_low_probe_rule(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, REAL], guard=False)
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Real"
    assert "low_probe_fallback" not in result["final_verdict"]


def test_guard_is_off_in_the_baseline(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL], guard=False,
                  probe_score=0.95)
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    metadata = _metadata(result)
    assert metadata["fast_real_guard"] is False
    assert metadata["fast_real_guard_checks"] == []


def test_a_local_first_fake_conclusion_is_not_delayed(tmp_path):
    # The model may still choose the local tool first and close on it.
    path = tmp_path / "z.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9),
         "pim_expert": _Expert("pim_expert", 0.9)},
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
         "trufor_expert": _Expert("trufor_expert", 0.9),
         "pim_expert": _Expert("pim_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces2")),
        request_mode="fast",
        fast_real_guard=True,
    )
    result = fsm.run(str(path), "Fake")
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"
