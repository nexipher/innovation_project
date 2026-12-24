"""§14.188 unified runtime investigation-state wiring tests.

The tests cover the tracker transition contract, controller event wiring,
state-note/LAST CHECK/final-state consistency, fast/deep and concurrent session
isolation.  They never call a real MLLM or expert model.
"""
from __future__ import annotations

import copy
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from PIL import Image

from experts.capabilities import load_registry
from state_machine.abstention_reasons import (
    CAUSE_GROUP_CODES,
    REASON_CAUSE_GROUP,
    classify_abstention_reasons,
)
from state_machine.controller import ForensicStateMachine
from state_machine.investigation_state import (
    STATUS_MEASURED,
    STATUS_UNAVAILABLE,
    STATUS_UNMEASURED,
    InvestigationTracker,
    derive_tool_views,
)
from state_machine.synthesis_report import prepare_independent_synthesis
from tests.test_deep_local_hint import (
    CALL_PIM,
    CALL_TRUFOR,
    DEEP_FAKE,
    _Expert,
    _Scripted,
)
from utils.logger import SessionLogger

SERVED = {
    "probe": "probe_dino_expert",
    "trufor": "trufor_expert",
    "pim": "pim_expert",
}
CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
              "<call_probe></call_probe>")
DEEP_UNCERTAIN = (
    '<reasoning>现有证据不足以判定。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "whole_image_generation": "Uncertain", '
    '"local_manipulation": "Uncertain", "suspicious_regions": [], '
    '"certainty": null, "primary_evidence": [], '
    '"report": "现有测量不足以支持确定结论。"}</verdict>')
DEEP_REAL_NOT_TAMPERED = (
    '<reasoning>PROBE 低档，TruFor 未发现强候选。</reasoning>\n'
    '<verdict>{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Not tampered", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"report": "整图倾向真实，局部未见编辑证据。"}</verdict>')
DEEP_CONFLICT_REAL_TAMPERED = (
    '<reasoning>局部报告 Tampered。</reasoning>\n'
    '<verdict>{"verdict": "Real", "whole_image_generation": "Real", '
    '"local_manipulation": "Tampered", "suspicious_regions": [], '
    '"certainty": "Medium", "primary_evidence": [], '
    '"report": "局部结论为 Tampered。"}</verdict>')


def _tracker():
    return InvestigationTracker(load_registry(), SERVED)


def _write_image(tmp_path: Path, name: str = "x.png") -> Path:
    path = tmp_path / name
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    return path


def _fsm(tmp_path: Path, responses, *, request_mode="deep",
         experts=None, last_check=False, candidate_exclusion=False,
         sft_name="traces"):
    if experts is None:
        experts = {
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _Expert("pim_expert", 0.9, with_map=True),
        }
    return ForensicStateMachine(
        _Scripted(responses), experts,
        logger=SessionLogger(sft_dir=str(tmp_path / sft_name)),
        request_mode=request_mode,
        last_check=last_check,
        candidate_exclusion=candidate_exclusion,
    )


class _FailingExpert(_Expert):
    def __init__(self, source_name: str, message: str = "mock failure"):
        super().__init__(source_name, 0.5)
        self.message = message
        self.calls = 0

    def analyze(self, img_patch):
        self.calls += 1
        raise RuntimeError(self.message)


class _FailOnceExpert(_Expert):
    def __init__(self, source_name: str, score: float = 0.9):
        super().__init__(source_name, score, with_map=True)
        self.calls = 0

    def analyze(self, img_patch):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("first call failed")
        return super().analyze(img_patch)


class _SilentClient(_Scripted):
    """Scripted client with a recorded two-arg generate contract."""

    def __init__(self, responses):
        super().__init__(responses)
        self.calls = 0

    def generate(self, image_path, history):
        self.calls += 1
        return super().generate(image_path, history)


class TestTrackerMeasurementStateContract:
    def test_initial_probe_then_local_and_review_availability(self):
        t = _tracker()
        snap = t.snapshot()
        assert snap["global_investigation"]["status"] == STATUS_UNMEASURED
        assert snap["global_investigation"]["available_tools"] == ["probe"]
        assert snap["local_investigation"]["status"] == STATUS_UNMEASURED
        assert snap["local_investigation"]["available_tools"] == ["trufor", "pim"]

        t.record_measurement("probe", evidence_id="E-probe", token={"strength": 0.2})
        snap = t.snapshot()
        assert snap["global_investigation"]["status"] == STATUS_MEASURED
        assert snap["local_investigation"]["status"] == STATUS_UNMEASURED
        assert snap["local_investigation"]["available_tools"] == ["trufor", "pim"]

        t.record_measurement(
            "trufor", evidence_id="E-trufor",
            token={"strength": 0.85, "candidate_regions": [{
                "candidate_id": "c1", "bbox_normalized_1000": [10, 10, 30, 30],
                "mean_response": 0.85, "reliability": 0.7,
                "sources": ["trufor"], "per_source": {
                    "trufor": {"evidence_id": "E-trufor"}}}]})
        local = t.snapshot()["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        assert local["available_tools"] == ["pim"]
        assert local["unused_tools"] == ["pim"]
        assert local["can_retest"] is True
        assert local["measurements"][0]["evidence_id"] == "E-trufor"

    def test_failure_then_measurement_preserves_trufor_when_pim_fails(self):
        t = _tracker()
        t.record_failure("trufor", reason="timeout", turn=1)
        local = t.snapshot()["local_investigation"]
        assert local["status"] == STATUS_UNMEASURED
        assert local["failed_tools"] == ["trufor"]
        assert local["available_tools"] == ["pim"]
        assert local["status_detail"] == "unmeasured_with_measurement_failure"

        t.record_measurement("trufor", evidence_id="E-trufor", turn=2)
        t.record_failure("pim", failure_kind="execution_error",
                         reason="pim crash", turn=3)
        local = t.snapshot()["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        assert local["measurements"][0]["evidence_id"] == "E-trufor"
        assert local["failed_tools"] == ["pim"]
        assert local["status_detail"] == "measured_with_partial_failure"
        assert local["available_tools"] == []
        assert local["unavailable_reason"] is None

    def test_both_local_failures_are_unavailable_with_reason(self):
        t = _tracker()
        t.record_failure("trufor", reason="f1", turn=1)
        t.record_failure("pim", reason="f2", turn=2)
        local = t.snapshot()["local_investigation"]
        assert local["status"] == STATUS_UNAVAILABLE
        assert local["unavailable_reason"] == "all_applicable_tools_failed"
        assert local["available_tools"] == []
        assert local["can_retest"] is False

    @pytest.mark.parametrize("order", [
        ("trufor", "pim"), ("pim", "trufor"),
    ])
    def test_local_expert_order_is_independent_and_keeps_evidence(self, order):
        t = _tracker()
        for index, tool in enumerate(order):
            t.record_measurement(
                tool, evidence_id=f"E-{tool}",
                token={"strength": 0.8, "reliability": 0.7},
                turn=index + 1)
        snap = t.snapshot()
        local = snap["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert set(local["measured_tools"]) == {"trufor", "pim"}
        assert {m["tool"]: m["evidence_id"] for m in local["measurements"]} == {
            "trufor": "E-trufor", "pim": "E-pim"}
        views = derive_tool_views(snap)
        assert views["measured_sources"] == {
            "trufor_expert": "E-trufor", "pim_expert": "E-pim"}
        assert views["failed_sources"] == set()

    def test_duplicate_and_unexecuted_requests_never_count_as_measurements(self):
        t = _tracker()
        t.record_measurement("trufor", evidence_id="E-trufor", turn=1)
        dup = t.record_duplicate_skipped(
            "trufor", prior_evidence_id="E-trufor", turn=2)
        assert dup["event"] == "duplicate_call_skipped"
        assert dup["measurement_counted"] is False
        req = t.record_request_not_executed(
            "pim", request_status="refused", reason="final_permission_refused",
            turn=3)
        assert req["event"] == "request_not_executed"
        assert req["executed"] is False
        snap = t.snapshot()
        local = snap["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        assert local["available_tools"] == ["pim"]  # refused call does not fail it
        events = [e["event"] for e in snap["history"]]
        assert "duplicate_call_skipped" in events
        assert "request_not_executed" in events

    def test_budget_limited_unmeasured_differs_from_tool_unavailable(self):
        t = _tracker()
        t.record_failure("trufor", reason="timeout", turn=1)
        t.update_execution_context(
            tools_allowed=False, allowed_tools=[], forced_closure=True,
            budget_exhausted=True, expert_calls_remaining=0,
            model_turns_remaining=0)
        t.record_termination(
            "budget_exhausted", turn=2, verdict_status="model_concluded",
            budget_exhausted=True, closure_kind="forced_conclusion",
            forced_conclusion_turns=1)
        snap = t.snapshot()
        local = snap["local_investigation"]
        assert local["status"] == STATUS_UNMEASURED
        assert local["available_tools"] == []
        assert local["can_retest"] is False
        assert local["blocking_reason"] == "budget_exhausted"
        assert local["measurement_availability"]["budget_limited"] is True
        assert local["unavailable_reason"] is None  # not a tool-unavailable state
        assert snap["termination"]["closure_kind"] == "forced_conclusion"

    def test_replay_supports_duplicate_request_and_closure_events(self):
        events = [
            {"event": "measurement", "tool": "trufor",
             "evidence_id": "E-trufor", "turn": 1},
            {"event": "duplicate_call_skipped", "tool": "trufor",
             "prior_evidence_id": "E-trufor", "turn": 2},
            {"event": "request_not_executed", "tool": "pim",
             "reason": "final_mode_refused", "turn": 3},
            {"event": "termination", "reason": "model_concluded",
             "turn": 4, "verdict_status": "model_concluded",
             "closure_kind": "extra_final_only",
             "extra_final_only_used": True},
        ]
        replayed = InvestigationTracker.replay(load_registry(), SERVED, events)
        snap = replayed.snapshot()
        local = snap["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        assert local["failed_tools"] == []
        assert snap["termination"]["closure_kind"] == "extra_final_only"
        assert [e["event"] for e in snap["history"] if e["event"] ==
                "duplicate_call_skipped"]


class TestRuntimeControllerWiring:
    def test_probe_first_state_note_and_final_snapshot(self, tmp_path):
        path = _write_image(tmp_path)
        fsm = _fsm(tmp_path, [CALL_PROBE, DEEP_UNCERTAIN])
        result = fsm.run(str(path), "Fake")
        snap = result["investigation_state"]
        assert snap["global_investigation"]["status"] == STATUS_MEASURED
        assert snap["global_investigation"]["measured_tools"] == ["probe"]
        assert snap["local_investigation"]["status"] == STATUS_UNMEASURED
        assert snap["local_investigation"]["unused_tools"] == ["trufor", "pim"]
        assert snap["local_investigation"]["measurement_availability"][
            "blocking_reason"] == "forced_closure"
        assert snap["capture_source"] == "runtime_controller_investigation_tracker"
        assert snap["frozen"] is True
        assert snap["runtime_vs_offline_consistency"]["consistent"] is True
        notes = [m["value"] for m in result["conversation"]
                 if m.get("from") == "user" and "本会话状态" in m.get("value", "")]
        assert notes
        assert "状态：Measured" in notes[-1]
        assert "probe(E-" in notes[-1]
        assert "- 局部编辑与定位（local_manipulation）" in notes[-1]
        assert "状态：Unmeasured" in notes[-1]
        assert "可调用：trufor、pim" in notes[-1]
        # The unmeasured local branch must not claim an existing local measurement.
        assert "已有有效局部测量" not in notes[-1]
        trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
        meta = trace["metadata"]
        assert meta["investigation_state_snapshots"]
        labels = [s["label"] for s in meta["investigation_state_snapshots"]]
        assert "session_start" in labels and "final_frozen" in labels
        after_probe = next(s for s in meta["investigation_state_snapshots"]
                           if s["label"] == "after_measurement")
        assert after_probe["snapshot"]["global_investigation"]["status"] == (
            STATUS_MEASURED)
        assert after_probe["snapshot"]["local_investigation"][
            "available_tools"] == ["trufor", "pim"]
        assert meta["investigation_state_runtime"]["frozen"] is True
        assert meta["investigation_state_runtime"]["source"] == (
            "runtime_controller_investigation_tracker")

    @pytest.mark.parametrize("first_call,second_call,first_tool,second_tool", [
        (CALL_TRUFOR, CALL_PIM, "trufor", "pim"),
        (CALL_PIM, CALL_TRUFOR, "pim", "trufor"),
    ])
    def test_both_local_orders_preserve_evidence_and_measured_state(
            self, tmp_path, first_call, second_call, first_tool, second_tool):
        path = _write_image(tmp_path)
        fsm = _fsm(tmp_path, [first_call, second_call, DEEP_FAKE])
        result = fsm.run(str(path), "Fake")
        local = result["investigation_state"]["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == [first_tool, second_tool]
        measurements_by_tool = {
            m["tool"]: m["evidence_id"] for m in local["measurements"]}
        assert set(measurements_by_tool) == {first_tool, second_tool}
        assert all(eid for eid in measurements_by_tool.values())
        # Both evidence tokens survive; each is attributed to its own source.
        assert len(result["evidence_chain"]) == 2
        assert [t["source"] for t in result["evidence_chain"]] == [
            "pim_expert" if first_tool == "pim" else "trufor_expert",
            "pim_expert" if second_tool == "pim" else "trufor_expert",
        ]
        assert result["investigation_state"]["runtime_vs_offline_consistency"][
            "consistent"] is True
        # State note after the second return says local measured, no stale
        # "局部尚未测量"/"已有局部证据" contradiction.
        notes = [m["value"] for m in result["conversation"]
                 if m.get("from") == "user" and "本会话状态" in m.get("value", "")]
        assert "已有有效局部测量" in notes[-1]
        assert "局部尚未测量" not in notes[-1]
        assert f"{second_tool}(E-" in notes[-1]

    def test_failure_records_tracker_failure_and_state_note(self, tmp_path):
        path = _write_image(tmp_path)
        experts = {
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _FailingExpert("trufor_expert"),
            "pim_expert": _Expert("pim_expert", 0.9, with_map=True),
        }
        fsm = _fsm(tmp_path, [CALL_TRUFOR, DEEP_UNCERTAIN], experts=experts)
        result = fsm.run(str(path), "Fake")
        local = result["investigation_state"]["local_investigation"]
        assert local["status"] == STATUS_UNMEASURED
        assert local["failed_tools"] == ["trufor"]
        assert local["unused_tools"] == ["pim"]
        assert local["status_detail"] == "unmeasured_with_measurement_failure"
        assert "failed" not in {m["status"] for m in local["measurements"]}
        failure_notes = [m["value"] for m in result["conversation"]
                         if m.get("from") == "user"
                         and "执行失败" in m.get("value", "")
                         and "本会话状态" in m.get("value", "")]
        assert failure_notes
        assert "- trufor：执行失败" in failure_notes[-1]
        assert "状态：Unmeasured" in failure_notes[-1]
        assert "可调用：pim" in failure_notes[-1]
        trace_meta = json.loads(Path(result["sft_data_path"]).read_text(
            encoding="utf-8"))["metadata"]
        snapshot_labels = [s["label"] for s in
                           trace_meta["investigation_state_snapshots"]]
        assert "after_failure" in snapshot_labels
        after_failure = next(s for s in trace_meta[
            "investigation_state_snapshots"] if s["label"] == "after_failure")
        assert after_failure["snapshot"]["local_investigation"][
            "available_tools"] == ["pim"]

    def test_duplicate_skip_is_recorded_but_does_not_change_measurement(
            self, tmp_path):
        path = _write_image(tmp_path)
        fsm = _fsm(tmp_path, [CALL_PROBE, CALL_PROBE, DEEP_UNCERTAIN])
        result = fsm.run(str(path), "Fake")
        snap = result["investigation_state"]
        assert result["skipped_duplicate_calls"] == 1
        assert snap["global_investigation"]["status"] == STATUS_MEASURED
        assert len(snap["global_investigation"]["measurements"]) == 1
        assert snap["global_investigation"]["measured_tools"] == ["probe"]
        dup_events = [e for e in snap["history"]
                      if e.get("event") == "duplicate_call_skipped"]
        assert len(dup_events) == 1
        assert dup_events[0]["tool"] == "probe"
        assert dup_events[0]["prior_evidence_id"]
        assert dup_events[0]["measurement_counted"] is False

    def test_failed_then_retry_resolves_failure_and_counts_one_measurement(
            self, tmp_path):
        path = _write_image(tmp_path)
        experts = {
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _FailOnceExpert("trufor_expert"),
            "pim_expert": _Expert("pim_expert", 0.9, with_map=True),
        }
        fsm = _fsm(tmp_path, [CALL_TRUFOR, CALL_TRUFOR, DEEP_FAKE],
                   experts=experts)
        result = fsm.run(str(path), "Fake")
        local = result["investigation_state"]["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        assert local["failed_tools"] == []
        assert len(local["measurements"]) == 1
        resolutions = [f for f in local["failures"] if f.get("resolved")]
        assert resolutions
        assert resolutions[0]["resolved_by_evidence_id"] == (
            local["measurements"][0]["evidence_id"])
        assert result["expert_call_count"] == 2

    def test_success_then_other_local_fails_preserves_valid_measurement(
            self, tmp_path):
        path = _write_image(tmp_path)
        experts = {
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _FailingExpert("pim_expert"),
        }
        fsm = _fsm(tmp_path, [CALL_TRUFOR, CALL_PIM, DEEP_FAKE],
                   experts=experts)
        result = fsm.run(str(path), "Fake")
        local = result["investigation_state"]["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        assert local["failed_tools"] == ["pim"]
        assert local["measurements"][0]["evidence_id"]
        assert result["final_verdict"]["tool_status"]["measured"][0]["tool"] == (
            "trufor")
        assert result["final_verdict"]["tool_status"]["failed"][0]["tool"] == (
            "pim")

    def test_unavailable_tool_request_is_traced_not_measured(self, tmp_path):
        path = _write_image(tmp_path)
        experts = {
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
        }
        fsm = _fsm(tmp_path, [CALL_PIM, DEEP_UNCERTAIN], experts=experts)
        result = fsm.run(str(path), "Fake")
        local = result["investigation_state"]["local_investigation"]
        assert local["status"] == STATUS_UNMEASURED
        assert local["measured_tools"] == []
        assert local["unused_tools"] == ["trufor"]
        unavailable_events = [e for e in result["investigation_state"]["history"]
                              if e.get("event") == "request_not_executed"]
        assert unavailable_events
        assert unavailable_events[0]["reason"] == "tool_unavailable_not_served"
        assert unavailable_events[0]["request_status"] == "unavailable"
        trace_meta = json.loads(Path(result["sft_data_path"]).read_text(
            encoding="utf-8"))["metadata"]
        assert trace_meta["unavailable_tool_calls"] == ["pim"]
        after_unavailable = next(
            s for s in trace_meta["investigation_state_snapshots"]
            if s["label"] == "after_unavailable_request")
        assert after_unavailable["snapshot"]["local_investigation"][
            "available_tools"] == ["trufor"]

    def test_budget_exhaustion_records_termination_and_budget_limited_state(
            self, tmp_path, monkeypatch):
        from state_machine import controller as controller_module
        from state_machine import halting_v3

        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
        monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
        path = _write_image(tmp_path)
        fsm = _fsm(tmp_path, [CALL_TRUFOR, DEEP_UNCERTAIN])
        result = fsm.run(str(path), "Fake")
        assert result["halting_reason"] == "budget_exhausted"
        snap = result["investigation_state"]
        assert snap["budget"]["exhausted"] is True
        assert snap["termination"]["reason"] == "budget_exhausted"
        assert snap["termination"]["closure_kind"] == "forced_conclusion"
        local = snap["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["can_retest"] is False
        global_dim = snap["global_investigation"]
        assert global_dim["status"] == STATUS_UNMEASURED
        assert global_dim["available_tools"] == []
        assert global_dim["blocking_reason"] == "budget_exhausted"
        assert global_dim["measurement_availability"]["budget_limited"] is True
        assert global_dim["unavailable_reason"] is None

    def test_extra_final_only_closure_updates_state_without_new_measurement(
            self, tmp_path, monkeypatch):
        from state_machine import controller as controller_module
        from state_machine import halting_v3

        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
        monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
        path = _write_image(tmp_path)
        fsm = _fsm(tmp_path, [CALL_TRUFOR, DEEP_CONFLICT_REAL_TAMPERED,
                              DEEP_FAKE])
        result = fsm.run(str(path), "Fake")
        validation = result["final_verdict"]["verdict_validation"]
        assert validation["extra_final_only"]["used"] is True
        assert result["final_verdict"]["verdict"] == "Fake"
        assert result["final_verdict"]["local_manipulation"] == "Tampered"
        snap = result["investigation_state"]
        assert snap["termination"]["extra_final_only_used"] is True
        assert "extra_final_only" in snap["closure_kind"]
        assert snap["local_investigation"]["measured_tools"] == ["trufor"]
        assert len(snap["local_investigation"]["measurements"]) == 1
        labels = [s["label"] for s in json.loads(
            Path(result["sft_data_path"]).read_text(encoding="utf-8")
        )["metadata"]["investigation_state_snapshots"]]
        assert "after_extra_final_only" in labels
        assert labels[-1] == "final_frozen"

    def test_forced_closing_turn_call_is_not_executed_or_measured(
            self, tmp_path, monkeypatch):
        from state_machine import controller as controller_module
        from state_machine import halting_v3

        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", 1)
        monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", 1)
        path = _write_image(tmp_path)
        fsm = _fsm(tmp_path, [CALL_TRUFOR, CALL_PIM])
        result = fsm.run(str(path), "Fake")
        local = result["investigation_state"]["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        assert local["unused_tools"] == ["pim"]
        closing_events = [e for e in result["investigation_state"]["history"]
                          if e.get("event") == "request_not_executed"
                          and e.get("reason") == "closing_turn_call_not_executed"]
        assert closing_events
        assert closing_events[0]["tool"] == "pim"
        assert closing_events[0]["executed"] is False
        trace_meta = json.loads(Path(result["sft_data_path"]).read_text(
            encoding="utf-8"))["metadata"]
        assert "after_forced_closing_turn" in {
            s["label"] for s in trace_meta["investigation_state_snapshots"]}

    def test_last_check_retest_reads_snapshot_and_updates_state(self, tmp_path):
        path = _write_image(tmp_path)
        experts = {
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _Expert("pim_expert", 0.9, with_map=True),
        }
        fsm = _fsm(tmp_path, [CALL_PROBE, DEEP_UNCERTAIN, CALL_TRUFOR,
                              DEEP_FAKE], experts=experts, last_check=True)
        result = fsm.run(str(path), "Fake")
        checks = result["final_verdict"].get("last_check_checks") or []
        coverage = [c for c in checks if c.get("kind") == "coverage_review"]
        assert coverage
        assert coverage[0]["after_check"] == "called"
        assert coverage[0].get("called_tool") == "trufor"
        local = result["investigation_state"]["local_investigation"]
        assert local["status"] == STATUS_MEASURED
        assert local["measured_tools"] == ["trufor"]
        snapshots = json.loads(Path(result["sft_data_path"]).read_text(
            encoding="utf-8"))["metadata"]["investigation_state_snapshots"]
        assert any(s["label"] == "after_measurement" and
                   s.get("tool") == "trufor_expert" for s in snapshots)
        # Every measurement note comes from the same tracker snapshot; after
        # TruFor returns no note can say local is still unmeasured.
        notes = [m["value"] for m in result["conversation"]
                 if m.get("from") == "user" and "本会话状态" in m.get("value", "")]
        assert notes
        assert "已有有效局部测量" in notes[-1]
        assert "状态：Unmeasured" not in notes[-1].split("局部编辑与定位")[1]

    def test_fast_and_deep_and_concurrent_sessions_are_isolated(self, tmp_path):
        path = _write_image(tmp_path)
        fast_result = _fsm(
            tmp_path, [CALL_PROBE,
                       '<reasoning>Real。</reasoning><verdict>'
                       '{"verdict": "Real", "primary_evidence": [], '
                       '"report": "整图 PROBE 低分，支持 Real。"}</verdict>'],
            request_mode="fast", sft_name="fast_traces").run(str(path), "Real")
        deep_result = _fsm(
            tmp_path, [CALL_TRUFOR, DEEP_FAKE],
            request_mode="deep", sft_name="deep_traces").run(str(path), "Fake")
        assert fast_result["request_mode"] == "fast"
        assert fast_result["investigation_state"]["global_investigation"][
            "status"] == STATUS_MEASURED
        assert fast_result["investigation_state"]["local_investigation"][
            "status"] == STATUS_UNMEASURED
        assert deep_result["investigation_state"]["global_investigation"][
            "status"] == STATUS_UNMEASURED
        assert deep_result["investigation_state"]["local_investigation"][
            "status"] == STATUS_MEASURED
        # Concurrent separate sessions keep independent trackers/logs.
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(_fsm(
                    tmp_path, [CALL_PROBE, DEEP_UNCERTAIN],
                    sft_name=f"concurrent_{index}").run, str(path), "Fake")
                for index in range(2)
            ]
            results = [f.result() for f in futures]
        for result in results:
            state = result["investigation_state"]
            assert state["global_investigation"]["measured_tools"] == ["probe"]
            assert state["local_investigation"]["status"] == STATUS_UNMEASURED
            assert len(state["global_investigation"]["measurements"]) == 1
            trace = json.loads(Path(result["sft_data_path"]).read_text(
                encoding="utf-8"))
            assert trace["metadata"]["investigation_state_runtime"][
                "frozen"] is True
        assert results[0]["session_id"] != results[1]["session_id"] or (
            results[0]["sft_data_path"] != results[1]["sft_data_path"])

    def test_final_tool_status_state_note_and_synthesis_share_frozen_state(
            self, tmp_path):
        path = _write_image(tmp_path)
        experts = {
            "probe_dino_expert": _Expert("probe_dino_expert", 0.2),
            "trufor_expert": _Expert("trufor_expert", 0.9, with_map=True),
            "pim_expert": _FailingExpert("pim_expert"),
        }
        fsm = _fsm(tmp_path, [CALL_PROBE, CALL_TRUFOR, CALL_PIM, DEEP_FAKE],
                   experts=experts)
        result = fsm.run(str(path), "Fake")
        frozen = result["investigation_state"]
        status = result["final_verdict"]["tool_status"]
        assert [item["tool"] for item in status["measured"]] == ["probe", "trufor"]
        assert [item["tool"] for item in status["failed"]] == ["pim"]
        assert status["not_called"] == []
        views = derive_tool_views(frozen)
        assert set(views["measured_tools"]) == {"probe", "trufor"}
        assert views["failed_tools"] == ["pim"]
        assert result["final_verdict"]["verdict"] == "Fake"
        assert result["final_verdict"]["local_manipulation"] == "Tampered"
        # The synthesis input builder consumes the frozen state as authority.
        served = [{"tool": "probe", "source": "probe_dino_expert",
                   "capability": "whole_image_origin"},
                  {"tool": "trufor", "source": "trufor_expert",
                   "capability": "local_manipulation"},
                  {"tool": "pim", "source": "pim_expert",
                   "capability": "local_manipulation"}]
        prepared = prepare_independent_synthesis(
            final_verdict=result["final_verdict"],
            final_output=DEEP_FAKE,
            evidence_chain=result["evidence_chain"],
            image_path=str(path),
            served_tools=served,
            measured_sources=result["investigation_state"][
                "local_investigation"].get("measured_sources") or {},
            failed_sources=set(),
            halting_reason=result["halting_reason"],
            investigation_state=frozen,
        )
        context_text = prepared["context_text"]
        assert "PROBE" in context_text and "TruFor" in context_text
        assert "PIM" in context_text
        assert "执行失败" in context_text
        # Trace and result state agree; log state notes are all tracker-rendered.
        trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
        meta = trace["metadata"]
        assert meta["investigation_state"]["local_investigation"]["status"] == (
            STATUS_MEASURED)
        assert meta["investigation_state"]["global_investigation"]["status"] == (
            STATUS_MEASURED)
        assert meta["investigation_state_runtime"]["consistency"]["consistent"] is True
        notes = [m["value"] for m in result["conversation"]
                 if m.get("from") == "user" and "本会话状态" in m.get("value", "")]
        assert any("失效" in n or "执行失败" in n for n in notes)
        assert any("状态：Measured" in n for n in notes)


def test_abstention_cause_groups_reuse_existing_codes():
    assert set(CAUSE_GROUP_CODES) == {
        "measurement_not_done", "tool_failure_or_unavailable",
        "budget_exhausted", "insufficient_evidence_after_measurement",
        "unresolved_multi_expert_conflict", "ambiguous_region_response",
        "format_protocol_validation_failure", "other_unknown"}
    assert set(REASON_CAUSE_GROUP) >= {
        "unmeasured", "measurement_failure", "tool_unavailable",
        "budget_exhausted", "low_reliability", "conflicting_evidence",
        "ambiguous_response", "format_failure", "other"}

    t = _tracker()
    unmeasured = t.snapshot()
    a = classify_abstention_reasons(
        overall_label="Fake", local_label="Uncertain",
        investigation_state=unmeasured, verdict_status="model_concluded",
        halting_reason="model_concluded", model_reasoning="局部尚未测量。")
    assert a["local"]["cause_kind"] == "incomplete_investigation"
    assert a["local"]["cause_group"] == "measurement_not_done"
    assert a["local"]["primary_reason"] == "unmeasured"

    t.record_failure("trufor", reason="boom")
    t.record_failure("pim", reason="boom2")
    failed = t.snapshot()
    b = classify_abstention_reasons(
        overall_label="Uncertain", local_label="Uncertain",
        investigation_state=failed, verdict_status="model_concluded",
        halting_reason="model_concluded", model_reasoning="")
    assert b["local"]["primary_reason"] == "measurement_failure"
    assert b["local"]["cause_group"] == "tool_failure_or_unavailable"
    assert b["local"]["cause_kind"] == "incomplete_investigation"
    assert b["local"]["upper_category"] == "unfinished_investigation"

    t2 = _tracker()
    t2.record_measurement("trufor", evidence_id="E-t")
    measured = t2.snapshot()
    c = classify_abstention_reasons(
        overall_label="Uncertain", local_label="Uncertain",
        investigation_state=measured, verdict_status="model_concluded",
        halting_reason="model_concluded",
        model_reasoning="可靠性不足且证据冲突，异常区域性质不明确。")
    assert c["local"]["cause_kind"] == "model_active_abstention"
    assert c["local"]["cause_group"] == "insufficient_evidence_after_measurement"
    assert {"insufficient_evidence_after_measurement",
            "unresolved_multi_expert_conflict",
            "ambiguous_region_response"} <= set(c["local"]["cause_groups"])

    system = classify_abstention_reasons(
        overall_label="Uncertain", local_label="Uncertain",
        investigation_state=measured, verdict_status="no_parseable_conclusion",
        halting_reason="format_failure", format_failure=True,
        model_reasoning="", model_report="",
        objective_context={"format_failure_turns": 3})
    assert system["overall"]["cause_kind"] == "system_execution_failure"
    assert system["overall"]["cause_group"] == (
        "format_protocol_validation_failure")
    assert system["overall"]["abstention_kind"] == "system_execution_failure"
