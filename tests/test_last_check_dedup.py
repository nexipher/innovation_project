"""LAST CHECK: per-verdict review, substantive dedup, budget residual."""

from __future__ import annotations

import json

from PIL import Image

from experts.base import BaseExpert, ExpertResult
from state_machine.controller import ForensicStateMachine
from utils.logger import SessionLogger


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


CALL_TRUFOR = (
    "<planning>\nSuspected Region: none\n</planning>\n"
    "<call_trufor></call_trufor>"
)
CALL_PROBE = (
    "<planning>\nSuspected Region: none\n</planning>\n"
    "<call_probe></call_probe>"
)


def _conflict_verdict(overall="Real"):
    verdict = {
        "verdict": overall,
        "local_manipulation": "Tampered",
        "suspicious_regions": [],
        "certainty": "Medium" if overall != "Uncertain" else None,
        "primary_evidence": ["trufor_expert"],
        "synthesis": "局部证据支持 Tampered；总体仍按全部证据判断。",
        "report": "局部存在编辑证据，但总体没有写成 Fake。",
    }
    return ("<reasoning>局部证据支持 Tampered；总体判断仍由全部证据决定。</reasoning>\n"
            "<verdict>" + json.dumps(verdict, ensure_ascii=False) + "</verdict>")


def _state(tmp_path, responses):
    path = tmp_path / "last-check.png"
    Image.new("RGB", (64, 64), (20, 40, 60)).save(path)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.9),
         "trufor_expert": _Expert("trufor_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep",
        last_check=True,
    )
    return fsm, str(path)


def _validation_notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user"
            and "最终裁决一致性校验" in turn["value"]]


def test_same_conflict_is_revalidated_when_last_check_dedup_is_exhausted(
        tmp_path):
    fixed = (
        '<reasoning>保留已有局部 Tampered，总体改为 Fake。</reasoning>\n'
        '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
        '"suspicious_regions": [], "certainty": "Medium", '
        '"primary_evidence": ["trufor_expert"], '
        '"synthesis": "局部 Tampered 决定总体 Fake。", '
        '"report": "按一致性规则修正总体为 Fake。"}</verdict>')
    fsm, path = _state(tmp_path, [
        CALL_TRUFOR,
        _conflict_verdict("Real"),
        _conflict_verdict("Real"),
        fixed,
    ])
    result = fsm.run(path, "Fake")
    notes = _validation_notes(result)
    # Two conflicting verdicts while budget remains -> two consistency
    # feedbacks; ordinary LAST CHECK dedup cannot suppress the second one.
    assert len(notes) == 2
    for note in notes:
        assert "PROBE 低分仅减弱整图 AI 生成嫌疑" in note
        assert "控制器不修改你的标签" in note
    coverage_checks = [check for check in result["final_verdict"].get(
        "last_check_checks", []) if check.get("kind") == "coverage_review"]
    assert len(coverage_checks) == 1
    assert coverage_checks[0]["merged_into_final_validation"] is True
    validation = result["final_verdict"]["verdict_validation"]
    assert validation["status"] == "pass_after_correction"
    assert validation["extra_final_only"]["used"] is False
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"
    assert result["final_verdict"]["verdict_validation_failed"] is False


def test_budget_exhausted_schedules_one_extra_final_only_correction(
        tmp_path, monkeypatch):
    import state_machine.controller as controller_module
    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 2)
    fixed = (
        '<reasoning>保留已有局部 Tampered，依据规则总体应为 Fake。</reasoning>\n'
        '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
        '"suspicious_regions": [], "certainty": "Medium", '
        '"primary_evidence": ["trufor_expert"], '
        '"synthesis": "局部 Tampered 成立，总体为 Fake。", '
        '"report": "保留已测局部 Tampered。"}</verdict>')
    fsm, path = _state(tmp_path, [
        CALL_TRUFOR,
        _conflict_verdict("Uncertain"),
        fixed,
    ])
    result = fsm.run(path, "Fake")
    notes = _validation_notes(result)
    assert len(notes) == 1
    assert "唯一一次额外的 final-only" in notes[0]
    validation = result["final_verdict"]["verdict_validation"]
    assert validation["status"] == "pass_after_correction"
    assert validation["extra_final_only"]["used"] is True
    assert validation["extra_final_only"]["trigger_reason"] == (
        "normal_turn_budget_exhausted_label_conflict")
    assert result["model_turn_count"] == 3
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"
    assert result["final_verdict"]["turn_accounting"] == {
        "normal_model_turns": 2,
        "extra_final_validation_turns": 1,
        "total_model_turns": 3,
        "normal_turn_budget": 2,
        "expert_call_count": 1,
        "trigger_reason": "formal_verdict_label_conflict",
        "extra_trigger_reason": (
            "normal_turn_budget_exhausted_label_conflict"),
        "verdict_validation_status": "pass_after_correction",
    }


def test_wording_change_does_not_reset_ordinary_last_check_dedup(tmp_path):
    fsm, path = _state(tmp_path, [
        CALL_TRUFOR,
        _conflict_verdict("Real"),
        _conflict_verdict("Real").replace(
            "局部存在编辑证据，但总体没有写成 Fake。",
            "同一处编辑证据仍然成立，只是这次换了说法。"),
        '<reasoning>保留局部 Tampered，总体改为 Fake。</reasoning>\n'
        '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
        '"suspicious_regions": [], "certainty": "Medium", '
        '"primary_evidence": ["trufor_expert"], '
        '"synthesis": "局部 Tampered 决定总体 Fake。", '
        '"report": "按一致性规则修正总体为 Fake。"}</verdict>',
    ])
    result = fsm.run(path, "Fake")
    notes = _validation_notes(result)
    # Both formal conflicts receive the merged consistency feedback, but the
    # other closing issues (LAST CHECK dedup by same evidence) are only
    # attached to the first one.
    assert len(notes) == 2
    assert "同一份结案同时存在的其他结案问题" in notes[0]
    assert "同一份结案同时存在的其他结案问题" not in notes[1]
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"
    assert result["final_verdict"]["verdict_validation"]["status"] == (
        "pass_after_correction")
