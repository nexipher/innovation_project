"""§14.121: final verdict consistency validation.

The controller checks every adopted final verdict for the hard rule
``local_manipulation=Tampered -> overall verdict=Fake``.  The check is
independent of LAST CHECK and its feedback dedup; when turns remain it asks
for one rewritten verdict (no expert call), and at the budget boundary it
records the original labels as a validation failure.
"""
import json
from pathlib import Path

import numpy as np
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

UNCERTAIN_U_NO_EVIDENCE = (
    '<reasoning>PROBE 分数低，因此把局部改为不确定。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": ["probe_dino_expert"], '
    '"synthesis": "PROBE 低分，局部按不确定处理。", '
    '"report": "PROBE 低分，局部不确定。"}</verdict>')

UNCERTAIN_U_WITH_EVIDENCE = (
    '<reasoning>TruFor 在候选 bbox 的响应低、同区可靠性低，局部证据不足。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": ["trufor_expert"], '
    '"synthesis": "TruFor 候选 bbox 的响应与同区可靠性不足，局部保留 Uncertain。", '
    '"report": "TruFor 候选区域响应和可靠性不足。"}</verdict>')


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
    )
    return fsm.run(str(path), "Fake", )


def test_last_check_off_corrects_conflict_without_extra_expert_call(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T, FAKE_T])
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["verdict_validation"]["status"] == "pass_after_correction"
    assert final["verdict_validation_failed"] is False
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


def test_last_check_on_merges_conflict_into_one_feedback_turn(tmp_path):
    result = _run(tmp_path, [CALL_PROBE, CALL_TRUFOR, UNCERTAIN_T, FAKE_T],
                  last_check=True)
    final = result["final_verdict"]
    notes = [turn["value"] for turn in result["conversation"]
             if turn["from"] == "user"
             and "最终裁决一致性校验" in turn["value"]]
    assert len(notes) == 1
    assert final["verdict"] == "Fake"
    assert final["verdict_validation"]["status"] == "pass_after_correction"


def test_repeated_conflict_is_revalidated(tmp_path):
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
    assert not any(c["status"] == "pass"
                   for c in final["verdict_validation"]["checks"])


def test_ungrounded_local_downgrade_is_rejected(tmp_path, monkeypatch):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T,
                             UNCERTAIN_U_NO_EVIDENCE],
                  max_turns=3, monkeypatch=monkeypatch)
    final = result["final_verdict"]
    assert final["verdict"] == "Uncertain"
    assert final["local_manipulation"] == "Uncertain"
    assert final["verdict_validation"]["status"] == "failed"
    assert final["verdict_validation"]["ungrounded_local_downgrade"] is True
    assert final["verdict_validation_failed"] is True


def test_grounded_local_downgrade_is_accepted(tmp_path):
    result = _run(tmp_path, [CALL_TRUFOR, UNCERTAIN_T,
                             UNCERTAIN_U_WITH_EVIDENCE])
    final = result["final_verdict"]
    assert final["verdict"] == "Uncertain"
    assert final["local_manipulation"] == "Uncertain"
    statuses = [c["status"] for c in final["verdict_validation"]["checks"]]
    assert "downgraded_with_local_evidence" in statuses
    assert final["verdict_validation"]["ungrounded_local_downgrade"] is False
