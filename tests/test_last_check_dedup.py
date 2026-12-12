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


def _coverage_notes(result):
    return [turn["value"] for turn in result["conversation"]
            if turn["from"] == "user"
            and "LAST CHECK（深判结案复核）" in turn["value"]]


def test_repeated_conflict_is_revalidated_even_after_feedback(tmp_path):
    fsm, path = _state(tmp_path, [
        CALL_TRUFOR,
        _conflict_verdict("Real"),
        CALL_PROBE,
        _conflict_verdict("Real"),
        _conflict_verdict("Real"),
    ])
    result = fsm.run(path, "Fake")
    validation = result["final_verdict"]["verdict_validation"]
    checks = validation["checks"]
    # The first conflict is corrected, the tool call in the correction turn
    # is refused (no extra expert call), and the repeated conflicts are
    # revalidated instead of being deduped by LAST CHECK.
    assert validation["status"] == "failed"
    assert any(check.get("status") == "tool_call_refused" for check in checks)
    assert len([check for check in checks
                if check.get("status") == "correcting"]) >= 2
    assert not any(check.get("status") == "pass" for check in checks)
    # The original model labels are preserved; the controller never relabels.
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"
    assert result["final_verdict"]["verdict_validation_failed"] is True
    unresolved = result["final_verdict"]["last_check_unresolved"]
    assert unresolved and unresolved[0]["code"] == "overall_not_fake_with_local_tampered"
    assert unresolved[0]["reason"] == "budget_exhausted"


def test_budget_exhausted_records_the_conflict_without_feedback(tmp_path, monkeypatch):
    import state_machine.controller as controller_module
    monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 2)
    fsm, path = _state(tmp_path, [CALL_TRUFOR, _conflict_verdict("Uncertain")])
    result = fsm.run(path, "Fake")
    assert _coverage_notes(result) == []
    unresolved = result["final_verdict"]["last_check_unresolved"]
    assert unresolved and unresolved[0]["code"] == "overall_not_fake_with_local_tampered"
    assert unresolved[0]["reason"] == "budget_exhausted"
    assert result["final_verdict"]["verdict"] == "Uncertain"


def test_wording_change_does_not_reset_the_same_issue(tmp_path):
    fsm, path = _state(tmp_path, [
        CALL_TRUFOR,
        _conflict_verdict("Real"),
        _conflict_verdict("Real").replace(
            "局部存在编辑证据，但总体没有写成 Fake。",
            "同一处编辑证据仍然成立，只是这次换了说法。"),
        _conflict_verdict("Uncertain"),
    ])
    result = fsm.run(path, "Fake")
    # One issue under the same evidence; the wording and Real→Uncertain
    # change do not create a second substantive feedback.
    assert len(_coverage_notes(result)) == 1
