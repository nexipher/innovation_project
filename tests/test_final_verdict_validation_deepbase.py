"""§14.127: final-label consistency gate on the §14.113.2 deep Base."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from state_machine import controller as controller_module
from state_machine.controller import ForensicStateMachine
from tests.test_deep_local_hint import _Expert, _Scripted, CALL_TRUFOR
from utils.logger import SessionLogger

CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")

FAKE_T = (
    '<reasoning>局部专家在具体内容区域给出强响应，局部编辑成立。</reasoning>\n'
    '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
    '"suspicious_regions": [{"bbox": [250, 250, 750, 750], '
    '"description": "专家高响应区域"}], "certainty": "Medium", '
    '"primary_evidence": ["trufor_expert"], '
    '"synthesis": "局部证据支持 Tampered，因此总体为 Fake。", '
    '"report": "局部专家在具体内容区域给出强响应。"}</verdict>')

UNCERTAIN_T = (
    '<reasoning>局部专家在具体内容区域给出强响应，但总体仍不确定。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Tampered", '
    '"suspicious_regions": [{"bbox": [250, 250, 750, 750], '
    '"description": "专家高响应区域"}], "certainty": null, '
    '"primary_evidence": ["trufor_expert"], '
    '"synthesis": "局部证据支持 Tampered，但总体没有统一。", '
    '"report": "局部专家在具体内容区域给出强响应。"}</verdict>')


def _run(tmp_path, responses, *, last_check=False, max_turns=None,
         monkeypatch=None):
    path = tmp_path / "validation.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    if max_turns is not None and monkeypatch is not None:
        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", max_turns)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=last_check,
        candidate_exclusion=False,
    )
    return fsm.run(str(path), "Fake")


def test_last_check_off_corrects_conflict_without_extra_expert_call(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T, FAKE_T])
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["verdict_validation"]["status"] == "pass_after_correction"
    assert result["expert_call_count"] == 1


def test_validation_correction_refuses_extra_tool_calls(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T, CALL_PROBE, FAKE_T])
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert result["expert_call_count"] == 1
    statuses = [check["status"]
                for check in final["verdict_validation"]["checks"]]
    assert "tool_call_refused" in statuses
    assert final["verdict_validation"]["status"] == "pass_after_correction"


def test_last_check_on_also_corrects_or_keeps_failure_visible(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T, FAKE_T, FAKE_T],
                  last_check=True)
    final = result["final_verdict"]
    assert final["local_manipulation"] == "Tampered"
    assert final["verdict"] in ("Fake", "Uncertain")
    assert "verdict_validation" in final
    assert final["verdict_validation_failed"] is False


def test_repeated_conflict_is_revalidated_until_budget(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T, UNCERTAIN_T, FAKE_T])
    final = result["final_verdict"]
    checks = final["verdict_validation"]["checks"]
    assert len([c for c in checks if c["status"] == "correcting"]) >= 2
    assert final["verdict_validation"]["status"] == "pass_after_correction"


def test_budget_boundary_records_failure_and_keeps_original_labels(
        tmp_path, monkeypatch):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T],
                  max_turns=2, monkeypatch=monkeypatch)
    final = result["final_verdict"]
    assert final["verdict"] == "Uncertain"
    assert final["local_manipulation"] == "Tampered"
    assert final["verdict_validation"]["status"] == "failed"
    assert final["verdict_validation_failed"] is True
    assert final["verdict_validation"]["original_output"]
    assert final["verdict_validation"]["original_verdict"] == "Uncertain"
    assert final["verdict_validation"]["original_local"] == "Tampered"
    assert not any(c["status"] == "pass"
                   for c in final["verdict_validation"]["checks"])
