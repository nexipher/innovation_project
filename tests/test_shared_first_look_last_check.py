"""Shared FIRST LOOK / LAST CHECK switches, default off."""

from __future__ import annotations

import json

from PIL import Image

from experts.base import BaseExpert, ExpertResult
from mllm.message_builder import build_forensic_prompt
from main import build_pipeline
from tests.test_controller import ScriptedMLLM
from state_machine.controller import ForensicStateMachine
from utils.logger import SessionLogger

CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")
CALL_PIM = ("<planning>\nSuspected Region: none\n</planning>\n"
            "<call_pim></call_pim>")
DEEP_WHOLE_FAKE = (
    '<reasoning>整图分数高，局部尚未测量。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "整图来源分数支持生成，局部问题仍未测量；总体先按整图证据判 Fake。", '
    '"report": "整图来源高分支持 AI 生成。"}</verdict>')
DEEP_FINAL = (
    '<reasoning>整图与局部证据均已查看。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "整图高分支持生成；局部证据仍不足以定论。", '
    '"report": "整图高分支持生成，局部证据不足。"}</verdict>')
DEEP_GLOBAL_UNMEASURED = (
    '<reasoning>整体图像的真伪尚未测量，局部尚未测量。</reasoning>\n<verdict>'
    '{"verdict": "Uncertain", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": null, "primary_evidence": [], '
    '"synthesis": "整体图像的真伪尚未测量，无法判断。", '
    '"report": "整体图像的真伪尚未测量。"}</verdict>')


DEEP_PIM_SUSPECT = (
    '<reasoning>M 字母区域有异常，但 TruFor 可靠性低。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"synthesis": "M 字母区域与场景不协调，TruFor 在该处可靠性低、覆盖不足，局部仍待解释。", '
    '"report": "M 字母区域的局部疑点未解决，TruFor 可靠性低。"}</verdict>')
DEEP_UNCERTAIN_CITE_PROBE = (
    '<reasoning>局部已测，整图未测。</reasoning>\n<verdict>'
    '{"verdict": "Uncertain", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Tampered", "suspicious_regions": [], '
    '"certainty": null, "primary_evidence": [], '
    '"synthesis": "局部工具支持篡改；整图来源未测，总体仍无法确定。", '
    '"report": "未调用 PROBE，无法判断整图生成性。"}</verdict>')
FAST_CALL_PROBE = (
    '<planning>\nSuspected Region: none\n</planning>\n<call_probe></call_probe>')
FAST_UNCERTAIN_CITE_PROBE = (
    '<reasoning>局部已测，但整图未测。</reasoning>\n<verdict>'
    '{"verdict": "Uncertain", "report": "未调用 PROBE，无法判断整图生成性。"}</verdict>')
FAST_FINAL = (
    '<reasoning>两项测量均已查看。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "report": "整图来源高分支持 AI 生成。"}</verdict>')


FAST_PIM_SUSPECT = (
    '<reasoning>M 区域可靠性低，局部疑点未解决。</reasoning>\n<verdict>'
    '{"verdict": "Uncertain", "report": "M 区域可靠性低，局部疑点未解决。"}</verdict>')
FAST_PIM_FINAL = (
    '<reasoning>PIM 热图已查看。</reasoning>\n<verdict>'
    '{"verdict": "Uncertain", "report": "PIM 支持该区域异常候选，但仍不足。"}</verdict>')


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


def _run(tmp_path, responses, last_check):
    path = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.95),
         "trufor_expert": _Expert("trufor_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep",
        last_check=last_check,
    )
    return fsm.run(str(path), "Fake")


def _run_fast(tmp_path, responses, last_check):
    path = tmp_path / "fast.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.95),
         "trufor_expert": _Expert("trufor_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces_fast")),
        request_mode="fast",
        last_check=last_check,
    )
    return fsm.run(str(path), "Fake")


def _notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user" and "LAST CHECK" in turn["value"]]


def test_shared_first_look_prompt_keeps_each_mode_schema():
    fast = build_forensic_prompt(("probe", "trufor"), request_mode="fast",
                                 first_look=True)
    deep = build_forensic_prompt(("probe", "trufor"), request_mode="deep",
                                 first_look=True)
    assert "FIRST LOOK" in fast and "FAST MODE" in fast
    assert '"whole_image_generation"' not in fast
    assert "FIRST LOOK" in deep and "DEEP TASK" in deep
    assert '"synthesis"' in deep


def test_deep_last_check_is_off_by_default(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, DEEP_WHOLE_FAKE], last_check=False)
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"


def test_deep_last_check_asks_once_and_can_call_the_untried_expert(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, DEEP_WHOLE_FAKE, CALL_TRUFOR, DEEP_FINAL],
                  last_check=True)
    assert len(_notes(result)) == 1
    assert "trufor" in _notes(result)[0]
    checks = result["final_verdict"]["last_check_checks"]
    assert checks[-1]["mode"] == "deep"
    assert checks[-1]["kind"] == "coverage_review"
    assert checks[-1]["after_check"] == "called"
    assert checks[-1]["called_tool"] == "trufor"
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Fake"


def test_deep_last_check_groups_findings_and_only_asks_once(tmp_path):
    candidate = DEEP_WHOLE_FAKE.replace(
        "整图分数高，局部尚未测量。",
        "整图分数高；局部尚未测量。TruFor 仍可用，会帮助确认局部疑点，因此当前局部不能定论。",
    )
    result = _run(tmp_path, [CALL_PROBE, candidate, candidate], last_check=True)
    notes = _notes(result)
    assert len(notes) == 1
    assert "深判结案一致性复核" in notes[0]
    assert "深判证据覆盖复核" in notes[0]
    checks = result["final_verdict"]["last_check_checks"]
    assert [check["kind"] for check in checks] == [
        "closing_consistency", "coverage_review",
    ]
    assert all(check["after_check"] == "concluded_without_new_measurement"
               for check in checks)
    assert result["expert_call_count"] == 1


def test_fast_closing_gap_is_available_without_last_check(tmp_path):
    result = _run_fast(
        tmp_path,
        [CALL_TRUFOR, FAST_UNCERTAIN_CITE_PROBE, FAST_CALL_PROBE, FAST_FINAL],
        last_check=False,
    )
    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user"]
    assert any("结案前检查" in note for note in notes)
    assert not any("LAST CHECK" in note for note in notes)
    assert result["expert_call_count"] == 2
    assert result["final_verdict"]["verdict"] == "Fake"
    metadata = json.loads(
        open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    assert metadata["preclose_checks"][0]["mode"] == "fast"
    assert metadata["preclose_checks"][0]["after_check"] == "called"
    assert metadata["last_check_checks"] == []


def test_fast_last_check_still_does_not_enable_the_real_guard_when_off(tmp_path):
    result = _run_fast(
        tmp_path,
        [CALL_PROBE, '<reasoning>低分，无局部异常。</reasoning>\n<verdict>'
         '{"verdict": "Real", "report": "整图低分。"}</verdict>'],
        last_check=False,
    )
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["final_verdict"].get("last_check_checks") is None


def test_deep_last_check_off_skips_closing_gap(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, DEEP_UNCERTAIN_CITE_PROBE],
                  last_check=False)
    assert _notes(result) == []
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Uncertain"
    metadata = json.loads(
        open(result["sft_data_path"], encoding="utf-8").read())["metadata"]
    assert metadata["preclose_checks"] == []
    assert metadata["last_check_checks"] == []


def test_deep_receives_local_followup_hint_without_last_check(tmp_path):
    path = tmp_path / "pim-hint-deep.png"
    Image.new("RGB", (128, 128), (20, 30, 40)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([CALL_TRUFOR, DEEP_PIM_SUSPECT])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces-hint-deep"))
    result = fsm.run(str(path), "Fake")
    hints = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "局部证据复核提示" in turn["value"]]
    assert len(hints) == 1
    assert "pim" in hints[0]
    assert result["final_verdict"]["local_followup_hints"][0]["other_tools"] == ["pim"]
    assert result["expert_call_count"] == 1


def test_fast_receives_local_followup_hint_without_last_check(tmp_path):
    path = tmp_path / "pim-hint-fast.png"
    Image.new("RGB", (128, 128), (20, 30, 40)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="fast", last_check=False)
    fsm._mllm = ScriptedMLLM([CALL_TRUFOR, FAST_FINAL])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces-hint-fast"))
    result = fsm.run(str(path), "Fake")
    hints = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "局部证据复核提示" in turn["value"]]
    assert len(hints) == 1
    assert "pim" in hints[0]
    assert result["final_verdict"]["local_followup_hints"][0]["other_tools"] == ["pim"]


def test_local_capability_lets_either_tool_go_first_in_both_modes():
    fast = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    deep = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    for prompt in (fast, deep):
        lowered = prompt.lower()
        assert "<call_trufor>" in prompt and "<call_pim>" in prompt
        assert "either local tool may be called first" in lowered
        assert "pim can be called first" in lowered
        assert "it can be called first for a general local check" in lowered
        assert "text/letter region remains suspicious" not in lowered
        assert "second local view" not in lowered


def test_pim_can_be_first_in_fast_mode_and_hint_names_trufor(tmp_path):
    path = tmp_path / "pim-first-fast.png"
    Image.new("RGB", (128, 128), (20, 30, 40)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="fast", last_check=False)
    fsm._mllm = ScriptedMLLM([CALL_PIM, FAST_FINAL])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces-pim-first-fast"))
    result = fsm.run(str(path), "Fake")
    hints = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "局部证据复核提示" in turn["value"]]
    assert len(hints) == 1
    assert "trufor" in hints[0] and "pim" not in hints[0].split("：")[0]
    assert result["final_verdict"]["local_followup_hints"][0]["other_tools"] == ["trufor"]


def test_pim_can_be_first_in_deep_mode_and_hint_names_trufor(tmp_path):
    path = tmp_path / "pim-first-deep.png"
    Image.new("RGB", (128, 128), (20, 30, 40)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([CALL_PIM, DEEP_FINAL])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces-pim-first-deep"))
    result = fsm.run(str(path), "Fake")
    hints = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user" and "局部证据复核提示" in turn["value"]]
    assert len(hints) == 1
    assert "trufor" in hints[0]
    assert result["final_verdict"]["local_followup_hints"][0]["other_tools"] == ["trufor"]

def test_whole_image_unmeasured_reason_asks_once_and_can_call_probe(tmp_path):
    result = _run(
        tmp_path,
        [DEEP_GLOBAL_UNMEASURED, CALL_PROBE, DEEP_FINAL],
        last_check=True,
    )
    notes = _notes(result)
    assert any("全局结案复核" in note for note in notes)
    assert any("call_probe" in note for note in notes)
    checks = result["final_verdict"]["last_check_checks"]
    check = next(row for row in checks if row["kind"] == "whole_image_closing")
    assert check["after_check"] == "called"
    assert check["called_tool"] == "probe"
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"
