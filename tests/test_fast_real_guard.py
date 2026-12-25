"""Fast-mode action protocol and the fixed Real review.

Fast mode has exactly one action per turn.  A low PROBE score only supports a
real-photograph tendency; it cannot answer local editing.  When the model
submits Real on that evidence, the controller asks once whether it wants to
call a local expert or reaffirm Real.  The review is fixed for fast mode and
independent of FIRST LOOK / LAST CHECK.  A legal local call is executed; a
reaffirmed Real is adopted; an Uncertain is handled as usual; and when no
legal action arrives, the pre-review Real is adopted.  Real is never converted
to Uncertain automatically.
"""

from __future__ import annotations

import json

import numpy as np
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
CALL_NPR = ("<planning>\nSuspected Region: none\n</planning>\n"
            "<call_npr></call_npr>")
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
FABRICATED_UNCERTAIN = (
    '<reasoning>TruFor 返回 0.98，但证据不足。</reasoning>\n<verdict>'
    '{"verdict": "Uncertain", "report": "TruFor 返回 0.98，但证据不足。"}'
    '</verdict>')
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


class _MapExpert(_Expert):
    """A local expert that also supplies a map for candidate construction."""

    def __init__(self, source_name, score, map_value=0.9, conf_value=0.8):
        super().__init__(source_name, score)
        anomaly = np.zeros((64, 64), dtype=np.float32)
        anomaly[20:40, 20:40] = map_value
        self._map = anomaly
        self._conf = np.full((64, 64), conf_value, dtype=np.float32)

    def delivered_maps(self):
        return {"map": self._map, "conf": self._conf}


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


def _run(tmp_path, responses, guard=False, last_check=False, probe_score=0.2,
         with_local=True, with_global=False, map_expert=False):
    path = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    experts = {"probe_dino_expert": _Expert("probe_dino_expert", probe_score)}
    if with_local:
        trufor = (_MapExpert("trufor_expert", 0.9)
                  if map_expert else _Expert("trufor_expert", 0.9))
        experts.update({
            "trufor_expert": trufor,
            "pim_expert": _Expert("pim_expert", 0.9),
        })
    if with_global:
        experts["npr_expert"] = _Expert("npr_expert", 0.9)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        experts,
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="fast",
        fast_real_guard=guard,
        last_check=last_check,
    )
    return fsm.run(str(path), "Fake")


def _notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user" and "快判 Real 复核" in turn["value"]]


def _metadata(result):
    with open(result["sft_data_path"], encoding="utf-8") as handle:
        return json.load(handle)["metadata"]


def _checks(result):
    return result["final_verdict"].get("fast_real_check") or []


def test_review_then_local_call_executes_and_fake_closes(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, CALL_TRUFOR, FAKE])
    assert len(_notes(result)) == 1
    note = _notes(result)[0]
    assert "PROBE 低分只支持真实拍摄倾向" in note
    assert "不能回答是否存在后续局部编辑" in note
    assert "局部编辑可能肉眼难以察觉" in note
    assert "找不到明显接缝" in note
    assert "一次局部测量是否可能改变总体结论" in note
    assert "由你选择" in note
    assert "<planning>...</planning>" in note
    assert "<reasoning>...</reasoning>" in note
    assert '"verdict": "Real"|"Fake"|"Uncertain"' in note
    assert "只输出一个 <verdict> Real" not in note
    assert result["expert_call_count"] == 2
    assert [token["call_id"] for token in result["evidence_chain"]] == [
        "probe", "trufor"]
    assert result["final_verdict"]["verdict"] == "Fake"
    checks = _checks(result)
    assert checks[-1]["after_check"] == "called"
    assert checks[-1]["called_tool"] == "trufor"


def test_review_then_reaffirmed_real_is_adopted(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, REAL_JUSTIFIED])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert "low_probe_fallback" not in result["final_verdict"]
    checks = _checks(result)
    assert checks[-1]["after_check"] == "model_reaffirmed_real"
    assert checks[-1]["review_action"] == "verdict"


def test_review_then_uncertain_is_handled_by_the_normal_protocol(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, UNCERTAIN])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Uncertain"
    assert "low_probe_fallback" not in result["final_verdict"]
    checks = _checks(result)
    assert checks[-1]["after_check"] == "model_concluded_uncertain"


def test_review_without_a_local_tool_adopts_real(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL], with_local=False)
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert "low_probe_fallback" not in result["final_verdict"]


def test_review_without_budget_adopts_real(tmp_path, monkeypatch):
    import state_machine.controller as controller_module
    from state_machine import halting_v3

    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 2)
    monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 2)
    result = _run(tmp_path, [CALL_PROBE, REAL])
    assert _notes(result) == []
    assert result["final_verdict"]["verdict"] == "Real"
    assert "low_probe_fallback" not in result["final_verdict"]


def test_review_turn_without_an_action_adopts_pre_review_real(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, NO_ACTION])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["final_verdict"]["conclusion"]["source"] == "candidate"
    checks = _checks(result)
    assert checks[-1]["after_check"] == "no_legal_action_pre_review_real"
    assert checks[-1]["fallback"] == "pre_review_real"


def test_review_turn_with_multiple_actions_adopts_pre_review_real(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, MIXED])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    checks = _checks(result)
    assert checks[-1]["after_check"] == "no_legal_action_pre_review_real"
    assert checks[-1]["review_action"] == "multiple_actions"
    assert _metadata(result)["protocol_violations"] == 1


def test_review_turn_with_an_illegal_call_adopts_pre_review_real(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, CALL_PROBE])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    checks = _checks(result)
    assert checks[-1]["after_check"] == "no_legal_action_pre_review_real"
    assert checks[-1]["review_action"] == "no_legal_action"


def test_fast_local_evidence_hint_uses_actual_candidates(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, FAKE], map_expert=True)
    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "快判局部证据提示" in turn["value"]]
    assert len(notes) == 1
    note = notes[0]
    # §14.199.2b: A1 fast note follows §14.197 shared evidence semantics;
    # values/bboxes stay in the token and the note states conditional action.
    assert "主要自有候选 c1" in note
    assert "响应分档" in note and "同区可靠性分档" in note
    assert "strong_candidate" in note and "strength_basis" in note
    assert "见上方 token" in note
    assert "如果决定结案" in note and "继续调用仍可用且尚未测量的适用工具" in note
    # Fast merges the second-local review prompt into this one note rather
    # than sending a separate generic follow-up message.
    assert "局部证据复核提示" in note and "pim" in note
    review_notes = [turn["value"] for turn in result["conversation"]
                    if turn["from"] == "user"
                    and "局部证据复核提示" in turn["value"]]
    assert len(review_notes) == 1
    assert result["final_verdict"]["local_followup_hints"][0][
        "other_tools"] == ["pim"]
    assert result["final_verdict"]["verdict"] == "Fake"
    hints = result["final_verdict"]["fast_local_evidence_hints"]
    assert hints and hints[0]["candidate_id"] == "c1"
    assert hints[0]["reliability"] is not None
    metadata = _metadata(result)
    assert metadata["fast_local_evidence_hints"]


def test_review_round_only_accepts_local_capability(tmp_path):
    # The session offers another unmeasured whole-image expert (`npr`) and
    # the local experts.  The review round may call only local manipulation.
    global_dir = tmp_path / "global"
    global_dir.mkdir()
    rejected = _run(global_dir, [CALL_PROBE, REAL, CALL_NPR],
                    with_global=True)
    assert len(_notes(rejected)) == 1
    assert rejected["expert_call_count"] == 1
    assert [token["call_id"] for token in rejected["evidence_chain"]] == [
        "probe"]
    assert rejected["final_verdict"]["verdict"] == "Real"
    check = _checks(rejected)[-1]
    assert check["review_action"] == "no_legal_action"
    assert check["after_check"] == "no_legal_action_pre_review_real"

    local_dir = tmp_path / "local"
    local_dir.mkdir()
    executed = _run(local_dir, [CALL_PROBE, REAL, CALL_TRUFOR, REAL],
                    with_global=True)
    assert len(_notes(executed)) == 1
    assert executed["expert_call_count"] == 2
    assert [token["call_id"] for token in executed["evidence_chain"]] == [
        "probe", "trufor"]
    assert executed["final_verdict"]["verdict"] == "Real"
    assert _checks(executed)[-1]["after_check"] == "called"
    assert _checks(executed)[-1]["called_tool"] == "trufor"


def test_review_is_sent_only_once_per_session(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, CALL_TRUFOR, REAL])
    assert len(_notes(result)) == 1
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Real"
    assert len(_checks(result)) == 1


def test_review_is_fixed_regardless_of_guard_and_last_check_switches(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, REAL_JUSTIFIED],
                  guard=True, last_check=True)
    assert len(_notes(result)) == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert _metadata(result)["fast_real_review"] == "fixed"


def test_fast_state_note_uses_the_unified_protocol(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL, REAL_JUSTIFIED])
    state_notes = [
        turn["value"] for turn in result["conversation"]
        if turn["from"] == "user" and "本会话状态" in turn["value"]]
    assert state_notes
    latest = state_notes[-1]
    assert "统一输出协议" in latest
    assert "<planning>...</planning>" in latest and "<reasoning>...</reasoning>" in latest
    assert "JSON 仅含 verdict 和 report" in latest
    assert "只输出一个 <verdict>" not in latest
    assert "下一轮格式：每轮恰好一个动作。" not in latest


def test_high_probe_real_is_not_reviewed(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, REAL], probe_score=0.95)
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert _checks(result) == []


def test_local_measurement_before_real_needs_no_review(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, REAL])
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"


def test_correction_returning_real_is_adopted(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, FABRICATED_UNCERTAIN, REAL])
    assert result["final_verdict"]["conclusion"]["source"] == "correction"
    assert result["final_verdict"]["evidence_check"]["status"] == (
        "pass_after_correction")
    assert result["final_verdict"]["verdict"] == "Real"
    assert "low_probe_fallback" not in result["final_verdict"]


def test_budget_forced_real_is_adopted(tmp_path, monkeypatch):
    import state_machine.controller as controller_module
    from state_machine import halting_v3

    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
    monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
    result = _run(tmp_path, [CALL_PROBE, REAL])
    assert result["halting_reason"] == "budget_exhausted"
    assert result["final_verdict"]["conclusion"]["source"] == "closing_turn"
    assert result["final_verdict"]["verdict"] == "Real"
    assert "low_probe_fallback" not in result["final_verdict"]


def test_fast_verdict_requires_reasoning_block_but_bare_verdict_is_retried(tmp_path):
    # §14.199.2c: fast mode keeps the user-visible conclusion short, but the
    # normal/verdict wrapper is required.  A bare verdict is a format error and
    # the controller retries instead of silently adopting it.
    result = _run(tmp_path, [CALL_PROBE, REAL_ONLY, REAL], probe_score=0.95)
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["expert_call_count"] == 1
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "输出格式错误" in turn["value"]]
    assert len(corrections) == 1
    assert "reasoning" in corrections[0]


def test_fast_single_call_action_executes_without_a_closing_block(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, FAKE])
    assert result["expert_call_count"] == 2
    assert [token["call_id"] for token in result["evidence_chain"]] == [
        "probe", "trufor"]
    assert result["final_verdict"]["verdict"] == "Fake"


def test_second_legal_local_call_after_pim_executes(tmp_path):
    result = _run(tmp_path, [CALL_PIM, CALL_TRUFOR, FAKE])
    assert result["expert_call_count"] == 2
    assert [token["call_id"] for token in result["evidence_chain"]] == [
        "pim", "trufor"]
    assert result["final_verdict"]["verdict"] == "Fake"


def test_fast_call_and_verdict_in_one_turn_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, MIXED, REAL], probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "协议要求" in turn["value"]]
    assert len(corrections) == 1
    # The mixed turn is refused; only probe ran before the legal Real turn.
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert _metadata(result)["protocol_violations"] == 1


def test_fast_two_calls_in_one_turn_is_a_format_error(tmp_path):
    result = _run(tmp_path, [TWO_CALLS, FAKE])
    assert result["expert_call_count"] == 0
    assert result["unique_evidence_count"] == 0
    assert _metadata(result)["protocol_violations"] == 1


def test_fast_turn_without_an_action_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, NO_ACTION, REAL], probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "输出格式错误" in turn["value"]]
    assert len(corrections) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"


def test_fast_call_buried_in_prose_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, BURIED_CALL, REAL], probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "不会被执行" in turn["value"]]
    assert len(corrections) == 1
    assert "<call_trufor></call_trufor>" in corrections[0]
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"


def test_fast_unparseable_verdict_is_a_format_error(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, BAD_VERDICT, REAL], probe_score=0.95)
    corrections = [turn["value"] for turn in result["conversation"]
                   if turn["from"] == "user" and "输出格式错误" in turn["value"]]
    assert len(corrections) == 1
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"


def test_strong_probe_fake_closes_in_one_action(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, FAKE], probe_score=0.95)
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"


def test_a_local_first_fake_conclusion_is_not_delayed(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, FAKE])
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["evidence_chain"][0]["call_id"] == "trufor"
    assert result["final_verdict"]["verdict"] == "Fake"


def test_a_single_expert_fake_conclusion_is_not_delayed(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, FAKE], probe_score=0.95)
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"
