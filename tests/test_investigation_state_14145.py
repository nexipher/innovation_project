"""Tests for §14.145 independent investigation state and abstention audit."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from experts.capabilities import load_registry
from mllm.message_builder import (
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
    build_forensic_prompt,
)
from state_machine.abstention_reasons import (
    REASON_CODES,
    classify_abstention_reasons,
    classify_dimension,
)
from state_machine.controller import ForensicStateMachine
from state_machine.investigation_state import (
    InvestigationStateError,
    InvestigationTracker,
    STATUS_MEASURED,
    STATUS_UNAVAILABLE,
    STATUS_UNMEASURED,
    extract_investigation_record_fields,
)
from utils.logger import SessionLogger

pytestmark = pytest.mark.core

SERVED = {
    "probe": "probe_dino_expert",
    "trufor": "trufor_expert",
    "pim": "pim_expert",
}


def _tracker(served=None):
    return InvestigationTracker(load_registry(), SERVED if served is None else served)


def test_initial_global_and_local_are_unmeasured():
    t = _tracker()
    snap = t.snapshot()
    g = snap["global_investigation"]
    l = snap["local_investigation"]
    assert g["status"] == STATUS_UNMEASURED
    assert l["status"] == STATUS_UNMEASURED
    assert g["measured_tools"] == []
    assert l["measured_tools"] == []
    assert g["available_tools"] == ["probe"]
    assert l["available_tools"] == ["trufor", "pim"]
    assert g["can_retest"] is True and l["can_retest"] is True
    assert g["last_change"]["reason"] == "initial_available_tools"
    assert l["last_change"]["reason"] == "initial_available_tools"


def test_single_probe_success_marks_only_global_measured():
    t = _tracker()
    ev = t.record_measurement(
        "probe", evidence_id="E-probe", token={"support": "AI-generated", "strength": 0.9})
    assert ev["to"] == STATUS_MEASURED
    snap = t.snapshot()
    g = snap["global_investigation"]
    l = snap["local_investigation"]
    assert g["status"] == STATUS_MEASURED
    assert g["measured_tools"] == ["probe"]
    assert g["measured_experts"] == ["probe_dino_expert"]
    assert g["measurements"][0]["evidence_id"] == "E-probe"
    assert g["available_tools"] == []
    assert g["can_retest"] is False
    assert l["status"] == STATUS_UNMEASURED
    assert l["available_tools"] == ["trufor", "pim"]


@pytest.mark.parametrize("tool,other", [("trufor", "pim"), ("pim", "trufor")])
def test_single_trufor_or_pim_success_marks_local_measured(tool, other):
    t = _tracker()
    t.record_measurement(tool, evidence_id=f"E-{tool}", token={"strength": 0.5})
    snap = t.snapshot()
    assert snap["global_investigation"]["status"] == STATUS_UNMEASURED
    l = snap["local_investigation"]
    assert l["status"] == STATUS_MEASURED
    assert l["measured_tools"] == [tool]
    assert l["available_tools"] == [other]
    assert l["can_retest"] is True  # other local tool still remains and no budget cap


def test_one_local_fails_other_remains_available():
    t = _tracker()
    t.record_failure("trufor", failure_kind="timeout", reason="mock timeout", turn=1)
    snap = t.snapshot()
    l = snap["local_investigation"]
    assert l["status"] == STATUS_UNMEASURED
    assert l["failed_tools"] == ["trufor"]
    assert l["failed_experts"] == ["trufor_expert"]
    assert l["available_tools"] == ["pim"]
    assert l["can_retest"] is True
    assert l["last_change"]["reason"] == "tool_failed_other_tools_available"


def test_both_local_experts_fail_marks_unavailable():
    t = _tracker()
    t.record_failure("trufor", reason="fail1", turn=1)
    t.record_failure("pim", reason="fail2", turn=2)
    snap = t.snapshot()
    l = snap["local_investigation"]
    assert l["status"] == STATUS_UNAVAILABLE
    assert l["measured_tools"] == []
    assert l["failed_tools"] == ["trufor", "pim"]
    assert l["available_tools"] == []
    assert l["can_retest"] is False
    assert l["last_change"]["reason"] == "all_applicable_tools_failed"


def test_measured_survives_other_local_failure():
    t = _tracker()
    t.record_measurement("trufor", evidence_id="E-trufor", token={"strength": 0.8})
    event = t.record_failure("pim", failure_kind="execution_error", reason="mock fail")
    snap = t.snapshot()
    l = snap["local_investigation"]
    assert l["status"] == STATUS_MEASURED
    assert l["measured_tools"] == ["trufor"]
    assert l["failed_tools"] == ["pim"]
    assert l["available_tools"] == []
    assert event["from"] == STATUS_MEASURED and event["to"] == STATUS_MEASURED
    assert event["reason"] == "measurement_preserved_after_other_tool_failed"


def test_low_reliability_and_conflicting_supports_stay_measured_and_quality_separate():
    t = _tracker()
    t.record_measurement(
        "trufor", evidence_id="E-tf",
        token={"support": "AI-generated", "strength": 0.82, "reliability": 0.15,
               "candidate_regions": [{"mean_response": 0.80, "reliability": 0.20}]})
    t.record_measurement(
        "pim", evidence_id="E-pim",
        token={"support": "Real", "strength": 0.10, "reliability": 0.30})
    snap = t.snapshot()
    l = snap["local_investigation"]
    assert l["status"] == STATUS_MEASURED
    assert l["measured_tools"] == ["trufor", "pim"]
    quality = l["evidence_quality"]
    assert quality["separate_from_status"] is True
    assert quality["conflict_observed"] is True
    assert quality["low_reliability_observed"] is True
    assert 0.15 in quality["reliabilities"]
    assert {m["evidence_id"] for m in l["measurements"]} == {"E-tf", "E-pim"}


def test_budget_exhausted_and_format_failure_preserve_state_and_record_reason():
    t = _tracker()
    t.record_failure("trufor", reason="fail", turn=1)
    t.record_termination(
        "budget_exhausted", turn=3, verdict_status="model_concluded",
        budget_exhausted=True, details={"reason": "test"})
    snap = t.snapshot()
    l = snap["local_investigation"]
    assert l["status"] == STATUS_UNMEASURED  # state preserved; PIM still available
    assert l["available_tools"] == ["pim"]
    assert snap["budget"]["exhausted"] is True
    assert l["budget_exhausted"] is True
    assert l["can_retest"] is False  # budget blocks a further measurement
    assert snap["termination"]["reason"] == "budget_exhausted"

    abstention = classify_abstention_reasons(
        overall_label="Uncertain", local_label="Uncertain",
        investigation_state=snap, verdict_status="model_concluded",
        halting_reason="budget_exhausted", budget_exhausted=True,
        model_reasoning="", model_report="")
    assert abstention["overall"]["abstention_kind"] == "model_active_abstention"
    assert abstention["local"]["abstention_kind"] == "model_active_abstention"
    codes = {r["code"] for r in abstention["local"]["reasons"]}
    assert "budget_exhausted" in codes
    assert "unmeasured" in codes or "measurement_failure" in codes
    assert abstention["local"]["forced_by_budget"] is True

    # Format failure is a system execution failure, separate from active
    # abstention, and the investigation snapshot is left intact.
    fmt = classify_abstention_reasons(
        overall_label="Uncertain", local_label=None,
        investigation_state=snap, verdict_status="no_parseable_conclusion",
        halting_reason="format_failure", format_failure=True,
        model_reasoning="", model_report="")
    assert fmt["overall"]["abstention_kind"] == "system_execution_failure"
    assert fmt["overall"]["system_execution_failure"] is True
    assert fmt["overall"]["model_active_abstention"] is False
    assert fmt["overall"]["primary_reason"] == "format_failure"
    assert "format_failure" in {r["code"] for r in fmt["overall"]["reasons"]}
    assert fmt["local"]["abstention_kind"] == "system_execution_failure"
    assert fmt["local"]["primary_reason"] == "format_failure"
    assert snap["local_investigation"]["status"] == STATUS_UNMEASURED


def test_abstention_reason_semantic_and_objective_matrix():
    t = _tracker()
    # Unmeasured local -> objective unmeasured reason.
    snap_unmeasured = t.snapshot()
    a = classify_abstention_reasons(
        overall_label="Fake", local_label="Uncertain",
        investigation_state=snap_unmeasured, verdict_status="model_concluded",
        halting_reason="model_concluded",
        model_reasoning="局部尚无测量。", model_report="")
    assert a["overall"]["abstention_kind"] == "none"
    assert a["local"]["primary_reason"] == "unmeasured"
    assert {r["code"] for r in a["local"]["reasons"]} == {"unmeasured"}

    # Measured + all semantic cues in model text.
    t.record_measurement("trufor", evidence_id="E-t")
    snap_measured = t.snapshot()
    text = ("局部可靠性不足，证据存在冲突，异常区域性质不明确，"
            "具体疑点未得到有效覆盖。")
    b = classify_abstention_reasons(
        overall_label="Uncertain", local_label="Uncertain",
        investigation_state=snap_measured, verdict_status="model_concluded",
        halting_reason="model_concluded",
        model_reasoning=text, model_report="")
    assert b["overall"]["model_active_abstention"] is True
    codes = {r["code"] for r in b["local"]["reasons"]}
    assert {"low_reliability", "conflicting_evidence", "ambiguous_response",
            "insufficient_coverage"} <= codes
    assert b["local"]["primary_reason"] == "low_reliability"
    assert b["local"]["semantic_audit"]["matched"]["conflicting_evidence"]
    assert b["overall"]["final_label"] == "Uncertain"  # labels untouched

    # Measured but no auditable cue -> other (never pretend to know).
    c = classify_dimension(
        dimension="local", final_label="Uncertain",
        dimension_state=snap_measured["local_investigation"],
        verdict_status="model_concluded", halting_reason="model_concluded",
        model_reasoning="", model_report="")
    assert c["abstention_kind"] == "model_active_abstention"
    assert c["primary_reason"] == "other"
    assert "no_auditable_reason_cue" in c["notes"]
    assert set(REASON_CODES) >= {"unmeasured", "measurement_failure",
                                 "tool_unavailable", "low_reliability",
                                 "conflicting_evidence", "ambiguous_response",
                                 "insufficient_coverage", "budget_exhausted",
                                 "format_failure", "other"}


def test_no_applicable_tools_is_unavailable_and_retest_interface():
    t = _tracker(served={"trufor": "trufor_expert"})
    snap = t.snapshot()
    assert snap["global_investigation"]["status"] == STATUS_UNAVAILABLE
    assert snap["global_investigation"]["served_tools"] == []
    assert snap["global_investigation"]["available_tools"] == []
    assert snap["local_investigation"]["status"] == STATUS_UNMEASURED
    assert t.can_retest("local") is True
    lines = t.prompt_state_lines()
    assert "local_investigation: Unmeasured" in lines["local"]
    assert "can_retest=true" in lines["local"]
    with pytest.raises(InvestigationStateError):
        t.record_measurement("probe", evidence_id="E-x")


def test_reconcile_and_replay_interfaces():
    t = _tracker()
    t.record_failure("trufor", failure_kind="execution_error", reason="boom", turn=1)
    t.record_measurement("pim", evidence_id="E-pim", token={"strength": 0.8}, turn=2)
    t.record_measurement("probe", evidence_id="E-probe", token={"strength": 0.9}, turn=3)
    snap = t.snapshot(
        evidence_chain=[
            {"source": "trufor_expert", "call_id": "trufor", "status": "failed"},
            {"source": "pim_expert", "call_id": "pim", "status": "measured"},
            {"source": "probe_dino_expert", "call_id": "probe", "status": "measured"},
        ],
        measured_sources={"pim_expert": "E-pim", "probe_dino_expert": "E-probe"},
        failed_sources={"trufor_expert"},
    )
    assert snap["consistency"]["consistent"] is True
    assert snap["consistency"]["mismatches"] == []
    assert snap["local_investigation"]["status"] == STATUS_MEASURED
    assert snap["global_investigation"]["status"] == STATUS_MEASURED
    trail = t.audit_trail()
    assert trail[0]["event"] == "init"
    assert any(e["event"] == "measurement" and e["tool"] == "pim" for e in trail)

    events = [
        {"event": "failure", "tool": "trufor", "turn": 1},
        {"event": "measurement", "tool": "pim", "evidence_id": "E-pim", "turn": 2},
        {"event": "measurement", "tool": "probe", "evidence_id": "E-probe", "turn": 3},
    ]
    replayed = InvestigationTracker.replay(
        load_registry(), SERVED, events, budget_exhausted=True,
        termination_reason="budget_exhausted")
    rs = replayed.snapshot()
    assert rs["global_investigation"]["status"] == STATUS_MEASURED
    assert rs["local_investigation"]["status"] == STATUS_MEASURED
    assert rs["local_investigation"]["failed_tools"] == ["trufor"]
    assert rs["budget"]["exhausted"] is True
    assert rs["local_investigation"]["can_retest"] is False

    # Runner record extraction returns the independent fields.
    fields = extract_investigation_record_fields({
        "investigation_state": rs,
    })
    assert fields["global_investigation"]["status"] == STATUS_MEASURED
    assert fields["local_investigation"]["status"] == STATUS_MEASURED
    assert fields["investigation_state"]["schema"] == "investigation_state/1"


class _GlobalExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source="probe_dino_expert"):
        self.source_name = source
        self.evidence_name = "mock_global_score"

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon="mock global score 0.90.",
            reasoning="deterministic mock.",
            strength=0.90,
            source=self.source_name,
            support="AI-generated",
            interpretation_text="mock.",
            raw_metric=0.90,
        )


class _LocalExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source="trufor_expert", score=0.85):
        self.source_name = source
        self.evidence_name = "mock_local_manipulation_score"
        self.score = score

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon=f"mock local score {self.score:.2f}.",
            reasoning="deterministic mock.",
            strength=self.score,
            source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Uncertain",
            interpretation_text="mock.",
            raw_metric=self.score,
        )


class _FailingExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source="trufor_expert"):
        self.source_name = source
        self.evidence_name = "mock_failing_local"

    def analyze(self, img_patch):
        raise RuntimeError("mock local failure")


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


def test_controller_records_state_separately_and_prompts_unchanged(tmp_path):
    deep_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep", first_look=False)
    fast_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="fast", first_look=False)
    assert len(deep_prompt) == 44569
    assert hashlib.sha256(deep_prompt.encode()).hexdigest()[:16] == "8270f418371e3fea"
    assert len(fast_prompt) == 27754
    assert hashlib.sha256(fast_prompt.encode()).hexdigest()[:16] == "7d4bfa117fab7a84"
    assert len(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT) == 1865
    assert hashlib.sha256(
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT.encode()).hexdigest()[:16] == "aad42ae1eeb5f3dd"

    image = tmp_path / "input.png"
    Image.new("RGB", (64, 64), (90, 120, 60)).save(image)
    call_probe = "<planning>\nSuspected Region: none\n</planning>\n<call_probe></call_probe>"
    call_trufor = "<planning>\nSuspected Region: none\n</planning>\n<call_trufor></call_trufor>"
    verdict = (
        '<reasoning>整图支持伪造，局部测量支持篡改。</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Tampered", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"report": "整图与局部证据支持伪造。"}</verdict>')
    mllm = _Scripted([call_probe, call_trufor, verdict])
    fsm = ForensicStateMachine(
        mllm,
        {"probe_dino_expert": _GlobalExpert(),
         "trufor_expert": _LocalExpert()},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=False, candidate_exclusion=False,
    )
    result = fsm.run(str(image), "Fake")
    trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
    meta = trace["metadata"]
    state = meta["investigation_state"]
    assert state["global_investigation"]["status"] == STATUS_MEASURED
    assert state["local_investigation"]["status"] == STATUS_MEASURED
    assert state["global_investigation"]["measured_tools"] == ["probe"]
    assert state["local_investigation"]["measured_tools"] == ["trufor"]
    tokens = {t["call_id"]: t["evidence_id"] for t in result["evidence_chain"]}
    assert state["global_investigation"]["measurements"][0]["evidence_id"] == tokens["probe"]
    assert state["local_investigation"]["measurements"][0]["evidence_id"] == tokens["trufor"]
    assert state["consistency"]["consistent"] is True
    assert meta["abstention_reasons"]["schema"] == "abstention_reasons/1"
    assert meta["abstention_reasons"]["overall"]["abstention_kind"] == "none"
    assert "investigation_state" not in result["final_verdict"]
    assert "abstention_reasons" not in result["final_verdict"]
    assert result["investigation_state"]["schema"] == "investigation_state/1"
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"


def test_controller_failure_then_other_local_success_updates_trace(tmp_path):
    image = tmp_path / "input.png"
    Image.new("RGB", (64, 64), (90, 120, 60)).save(image)
    call_trufor = "<planning>\nSuspected Region: none\n</planning>\n<call_trufor></call_trufor>"
    call_pim = "<planning>\nSuspected Region: none\n</planning>\n<call_pim></call_pim>"
    verdict = (
        '<reasoning>整图来源未测，局部测量支持篡改。</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "Uncertain", '
        '"local_manipulation": "Tampered", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"report": "局部证据支持篡改。"}</verdict>')
    mllm = _Scripted([call_trufor, call_pim, verdict])
    fsm = ForensicStateMachine(
        mllm,
        {"trufor_expert": _FailingExpert(),
         "pim_expert": _LocalExpert("pim_expert", 0.9)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=False, candidate_exclusion=False,
    )
    result = fsm.run(str(image), "Fake")
    trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
    state = trace["metadata"]["investigation_state"]
    loc = state["local_investigation"]
    assert loc["status"] == STATUS_MEASURED
    assert loc["measured_tools"] == ["pim"]
    assert loc["failed_tools"] == ["trufor"]
    assert loc["available_tools"] == []
    assert any(e["event"] == "failure" for e in loc["history"])
    assert state["consistency"]["consistent"] is True
    assert trace["metadata"]["abstention_reasons"]["local"]["abstention_kind"] == "none"
