"""§14.154: final-label validation priority, merged feedback and budget."""
from __future__ import annotations

from PIL import Image

from state_machine import controller as controller_module
from state_machine.controller import ForensicStateMachine
from tests.test_deep_local_hint import _Expert, _Scripted
from tests.test_final_verdict_validation_deepbase import (
    CALL_PROBE,
    CALL_TRUFOR,
    FAKE_T,
    UNCERTAIN_T,
)
from utils.logger import SessionLogger

CONFLICT_REAL_T = (
    '<reasoning>局部专家在具体内容区域给出强响应，但总体仍写 Real。</reasoning>\n'
    '<verdict>{"verdict": "Real", "local_manipulation": "Tampered", '
    '"suspicious_regions": [{"bbox": [250, 250, 750, 750], '
    '"description": "专家高响应区域"}], "certainty": "Medium", '
    '"primary_evidence": ["trufor_expert"], '
    '"synthesis": "局部存在编辑证据，但总体写成 Real。", '
    '"report": "局部专家在具体内容区域给出强响应。"}</verdict>')

DOWNGRADE_CONFLICT_ONLY_T = (
    '<reasoning>为避免一致性冲突，将局部改为 Uncertain。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": ["trufor_expert"], '
    '"synthesis": "为消除标签冲突而降级局部。", '
    '"report": "为避免标签冲突改为 Uncertain。"}</verdict>')

DOWNGRADE_REASONABLE_T = (
    '<reasoning>局部候选 c1 的同区可靠性不足，现有局部证据不足以支持 '
    'Tampered，因此改为 Uncertain。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": ["trufor_expert"], '
    '"synthesis": "依据局部候选可靠性与证据不足改为 Uncertain。", '
    '"report": "局部候选 c1 同区可靠性不足，局部证据不足。"}</verdict>')


def _run(tmp_path, responses, *, last_check=False, max_turns=None,
         monkeypatch=None, separated=False):
    path = tmp_path / "validation_14154.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    if max_turns is not None and monkeypatch is not None:
        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", max_turns)
    fsm = ForensicStateMachine(
        _Scripted(responses),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=last_check,
        candidate_exclusion=False, separated_phases=separated,
    )
    return fsm, str(path)


def _validation_feedback_messages(result):
    return [
        turn["value"] for turn in result["conversation"]
        if turn["from"] == "user"
        and "最终裁决一致性校验" in turn["value"]]


def _assert_four_point_feedback(text):
    assert "整图生成或局部篡改任一成立" in text
    assert "PROBE 低分仅减弱整图 AI 生成嫌疑" in text
    assert "即使底图是真实拍摄，只要局部 Tampered 成立，总体仍应为 Fake" in text
    assert "不得仅为满足标签一致性" in text
    assert "控制器不修改你的标签" in text


def test_normal_verdict_does_not_consume_extra_turn(tmp_path):
    fsm, path = _run(tmp_path, [CALL_TRUFOR, FAKE_T])
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    assert result["model_turn_count"] == 2
    assert result["expert_call_count"] == 1
    assert validation["status"] == "pass"
    assert [c["status"] for c in validation["checks"]] == ["pass"]
    assert validation["extra_final_only"]["used"] is False
    assert validation["extra_final_only"]["turn_count"] == 0
    assert final["turn_accounting"]["normal_model_turns"] == 2
    assert final["turn_accounting"]["extra_final_validation_turns"] == 0
    assert final["turn_accounting"]["total_model_turns"] == 2
    assert _validation_feedback_messages(result) == []


def test_conflict_with_remaining_budget_uses_existing_turn_and_merges_feedback(
        tmp_path):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, FAKE_T], last_check=True)
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    feedback = _validation_feedback_messages(result)
    assert len(feedback) == 1
    _assert_four_point_feedback(feedback[0])
    # LAST CHECK also had other closing issues (e.g. local grounding /
    # coverage); they are merged into the same one feedback, conflict first.
    assert "同一份结案同时存在的其他结案问题" in feedback[0]
    assert feedback[0].index("最终裁决一致性校验") < feedback[0].index(
        "其他结案问题")
    assert "唯一一次额外的 final-only" not in feedback[0]
    assert validation["status"] == "pass_after_correction"
    statuses = [c["status"] for c in validation["checks"]]
    assert statuses[0] == "correcting"
    assert statuses[-1] == "pass_after_correction"
    assert validation["checks"][0]["budget_mode"] == (
        "existing_normal_turn_budget")
    assert validation["extra_final_only"]["used"] is False
    assert result["model_turn_count"] == 3
    assert result["expert_call_count"] == 1
    assert final["turn_accounting"]["normal_model_turns"] == 3
    assert final["turn_accounting"]["extra_final_validation_turns"] == 0
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"


def test_conflict_on_last_normal_turn_uses_one_extra_final_only_turn(
        tmp_path, monkeypatch):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, FAKE_T], max_turns=2,
        monkeypatch=monkeypatch)
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    assert result["model_turn_count"] == 3
    assert result["expert_call_count"] == 1
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert validation["status"] == "pass_after_correction"
    extra = validation["extra_final_only"]
    assert extra["used"] is True
    assert extra["turn_count"] == 1
    assert extra["trigger_reason"] == (
        "normal_turn_budget_exhausted_label_conflict")
    assert extra["before"]["verdict"] == "Uncertain"
    assert extra["before"]["local_manipulation"] == "Tampered"
    assert extra["after"]["verdict"] == "Fake"
    assert extra["after"]["local_manipulation"] == "Tampered"
    assert extra["status"] == "resolved"
    feedback = _validation_feedback_messages(result)
    assert len(feedback) == 1
    _assert_four_point_feedback(feedback[0])
    assert "唯一一次额外的 final-only" in feedback[0]
    assert "不重新开放调查、不调用专家" in feedback[0]
    assert final["turn_accounting"]["normal_model_turns"] == 2
    assert final["turn_accounting"]["extra_final_validation_turns"] == 1
    assert final["turn_accounting"]["total_model_turns"] == 3
    assert final["verdict_validation_failed"] is False
    statuses = [c["status"] for c in validation["checks"]]
    assert statuses[0] == "pending_extra_final_only"
    assert statuses[-1] == "pass_after_correction"
    assert validation["checks"][-1]["extra_final_only"] is True


def test_validation_runs_with_last_check_off(tmp_path):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, FAKE_T], last_check=False)
    result = fsm.run(path, "Fake")
    validation = result["final_verdict"]["verdict_validation"]
    assert validation["status"] == "pass_after_correction"
    assert len(_validation_feedback_messages(result)) == 1
    assert result["model_turn_count"] == 3
    assert result["model_turn_count"] - (
        validation["extra_final_only"]["turn_count"]) == 3


def test_validation_runs_after_last_check_dedup_is_exhausted(tmp_path):
    # Same evidence state and wording changes would suppress ordinary LAST
    # CHECK coverage feedback.  The consistency conflict must still be sent
    # each time a conflicting formal verdict arrives while budget remains.
    fsm, path = _run(
        tmp_path,
        [CALL_TRUFOR, CONFLICT_REAL_T, CONFLICT_REAL_T, FAKE_T],
        last_check=True)
    result = fsm.run(path, "Fake")
    validation = result["final_verdict"]["verdict_validation"]
    feedback = _validation_feedback_messages(result)
    assert len(feedback) == 2
    for note in feedback:
        _assert_four_point_feedback(note)
    assert validation["status"] == "pass_after_correction"
    assert len([c for c in validation["checks"]
                if c["status"] == "correcting"]) == 2
    assert result["model_turn_count"] == 4
    assert result["expert_call_count"] == 1
    coverage_checks = [
        c for c in result["final_verdict"].get("last_check_checks", [])
        if c.get("kind") == "coverage_review"]
    # The ordinary coverage review was emitted once for the same evidence;
    # the second conflicting verdict was still corrected by validation.
    assert len(coverage_checks) <= 1
    assert all(c.get("merged_into_final_validation")
               for c in coverage_checks)


def test_extra_final_correction_still_conflicting_fails_and_skips_synthesis(
        tmp_path, monkeypatch):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, CONFLICT_REAL_T], max_turns=2,
        monkeypatch=monkeypatch)
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    extra = validation["extra_final_only"]
    assert result["model_turn_count"] == 3
    assert result["expert_call_count"] == 1
    assert final["verdict_validation_failed"] is True
    assert validation["status"] == "failed"
    assert extra["used"] is True
    assert extra["turn_count"] == 1
    assert extra["status"] == "failed"
    assert extra["failure_reason"] == (
        "conflict_persisted_after_extra_final_correction")
    assert validation["failure_reason"] == (
        "conflict_persisted_after_extra_final_correction")
    assert final["verdict_validation_failure_reason"] == (
        "conflict_persisted_after_extra_final_correction")
    # Both the original model output and the extra correction output survive.
    assert validation["original_verdict"] == "Uncertain"
    assert validation["original_local"] == "Tampered"
    assert 'local_manipulation": "Tampered' in validation["original_output"]
    assert 'local_manipulation": "Tampered' in extra["corrected_output"]
    assert '"verdict": "Real"' in extra["corrected_output"]
    assert extra["before"]["verdict"] == "Uncertain"
    assert extra["after"]["verdict"] == "Real"
    assert validation["final_verdict"] == "Real"
    assert validation["final_local"] == "Tampered"
    assert final["verdict"] == "Real"
    assert final["local_manipulation"] == "Tampered"
    assert final["turn_accounting"]["normal_model_turns"] == 2
    assert final["turn_accounting"]["extra_final_validation_turns"] == 1
    statuses = [c["status"] for c in validation["checks"]]
    assert statuses == ["pending_extra_final_only", "failed"]
    assert validation["checks"][-1]["extra_final_only"] is True
    synthesis = final.get("independent_synthesis") or {}
    assert synthesis.get("status") == "skipped_invalid_verdict"
    assert synthesis.get("skipped_reason") == "verdict_validation_failed"


def test_local_downgrade_conflict_only_is_audited(tmp_path):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, DOWNGRADE_CONFLICT_ONLY_T])
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    assert final["verdict"] == "Uncertain"
    assert final["local_manipulation"] == "Uncertain"
    assert validation["status"] == "pass_after_correction"
    assert validation["local_downgrade"] is True
    audit = validation["local_downgrade_audit"]
    assert audit["classification"] == "downgrade_merely_to_clear_conflict"
    assert audit["before"]["local_manipulation"] == "Tampered"
    assert audit["after"]["local_manipulation"] == "Uncertain"
    assert audit["before"]["verdict"] == "Uncertain"
    assert audit["after"]["verdict"] == "Uncertain"
    assert audit["before"]["reasoning"]
    assert audit["after"]["reasoning"]
    assert audit["after"]["report"]
    assert audit["evidence"]["local_tokens"]
    assert audit["evidence"]["candidate_regions"]
    assert audit["original_evidence_support"]["local_measurement_present"]
    assert audit["original_evidence_support"][
        "strong_local_candidate_present"] is True
    assert audit["classification_basis"]["conflict_framing_present"] is True
    assert audit["classification_basis"]["evidence_grounded"] is False


def test_local_downgrade_with_local_evidence_reason_is_reasonable(tmp_path):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, DOWNGRADE_REASONABLE_T])
    result = fsm.run(path, "Fake")
    validation = result["final_verdict"]["verdict_validation"]
    audit = validation["local_downgrade_audit"]
    assert audit["classification"] == "reasonable_rejudgment"
    assert audit["classification_basis"]["evidence_grounded"] is True
    assert audit["classification_basis"]["candidate_reference"] is True
    assert audit["classification_basis"]["metric_or_reliability"] is True
    assert validation["local_downgrade"] is True


def test_forced_conclusion_conflict_in_phased_mode_gets_extra_turn(
        tmp_path, monkeypatch):
    closing_conflict = (
        '<reasoning>局部证据支持 Tampered，但总体仍不确定。</reasoning>\n'
        '<verdict>{"verdict": "Uncertain", "local_manipulation": "Tampered", '
        '"suspicious_regions": [{"bbox": [250, 250, 750, 750], '
        '"description": "专家高响应区域"}], "certainty": null, '
        '"primary_evidence": ["trufor_expert"], '
        '"synthesis": "局部支持 Tampered。", '
        '"report": "局部专家给出强响应。"}</verdict>')
    fsm, path = _run(
        tmp_path, [CALL_PROBE, closing_conflict, FAKE_T],
        last_check=False, separated=True)
    fsm._phase_turn_budget = 1
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    pp = result["phase_protocol"]
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert validation["status"] == "pass_after_correction"
    assert validation["extra_final_only"]["trigger_reason"] == (
        "forced_conclusion_label_conflict")
    assert validation["extra_final_only"]["status"] == "resolved"
    assert result["model_turn_count"] == 3
    assert result["expert_call_count"] == 1
    assert final["turn_accounting"]["normal_model_turns"] == 2
    assert final["turn_accounting"]["extra_final_validation_turns"] == 1
    assert pp["forced_conclusion_count"] == 1
    assert pp["turn_counts"]["forced_conclusion_turns"] == 1
    assert pp["turn_counts"]["extra_final_validation_turns"] == 1
    assert pp["turn_counts"]["ordinary_model_turns"] == 2
    assert pp["turn_counts"]["model_turn_count_final"] == 3
    extra_records = [
        rec for rec in pp["turn_records"]
        if rec.get("verdict_validation_extra_turn")]
    assert len(extra_records) == 1
    assert extra_records[0]["context"] == "extra_final_validation"
    assert extra_records[0]["protocol_mode"] == "final"


def test_extra_final_only_correction_rejects_tool_call_without_expert_call(
        tmp_path, monkeypatch):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, CALL_PROBE], max_turns=2,
        monkeypatch=monkeypatch)
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    assert result["expert_call_count"] == 1
    assert result["model_turn_count"] == 3
    assert final["verdict"] == "Uncertain"
    assert final["local_manipulation"] == "Tampered"
    assert final["verdict_validation_failed"] is True
    assert validation["status"] == "failed"
    assert validation["extra_final_only"]["status"] == "failed"
    assert validation["extra_final_only"]["failure_reason"] == (
        "extra_final_correction_no_parseable_verdict")
    assert validation["extra_final_only"]["corrected_calls_requested"] == [
        "probe"]
    assert validation["extra_final_only"]["corrected_calls_executed"] is False
    assert validation["checks"][-1]["status"] == "failed"
    synthesis = final.get("independent_synthesis") or {}
    assert synthesis.get("status") == "skipped_invalid_verdict"
    assert synthesis.get("skipped_reason") == "verdict_validation_failed"


def test_extra_final_only_downgrade_is_audited(tmp_path, monkeypatch):
    fsm, path = _run(
        tmp_path, [CALL_TRUFOR, UNCERTAIN_T, DOWNGRADE_REASONABLE_T],
        max_turns=2, monkeypatch=monkeypatch)
    result = fsm.run(path, "Fake")
    final = result["final_verdict"]
    validation = final["verdict_validation"]
    assert final["verdict"] == "Uncertain"
    assert final["local_manipulation"] == "Uncertain"
    assert validation["status"] == "pass_after_correction"
    assert validation["extra_final_only"]["used"] is True
    assert validation["extra_final_only"]["status"] == "resolved"
    assert validation["extra_final_only"]["before"]["verdict"] == "Uncertain"
    assert validation["extra_final_only"]["before"][
        "local_manipulation"] == "Tampered"
    assert validation["extra_final_only"]["before"]["output"]
    assert validation["extra_final_only"]["after"][
        "local_manipulation"] == "Uncertain"
    audit = validation["local_downgrade_audit"]
    assert audit["classification"] == "reasonable_rejudgment"
    assert audit["before"]["local_manipulation"] == "Tampered"
    assert audit["after"]["local_manipulation"] == "Uncertain"
    assert audit["classification_basis"]["evidence_grounded"] is True
