"""Tests for §14.146 deep investigation / formal verdict phase separation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from experts.capabilities import load_registry
from mllm.message_builder import (
    build_deep_separated_phase_prompts,
    build_forensic_prompt,
)
from state_machine.controller import ForensicStateMachine
from state_machine.investigation_state import (
    InvestigationTracker,
    STATUS_MEASURED,
    STATUS_UNAVAILABLE,
    STATUS_UNMEASURED,
)
from utils.logger import SessionLogger
from utils.parser import Parser

pytestmark = pytest.mark.core

SERVED = {"probe": "probe_dino_expert", "trufor": "trufor_expert", "pim": "pim_expert"}


class _GlobalExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source="probe_dino_expert", score=0.9):
        self.source_name = source
        self.evidence_name = "mock_global_score"
        self.score = score

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name, region="full_image",
            phenomenon=f"mock global score {self.score:.2f}.",
            reasoning="deterministic mock.", strength=self.score,
            source=self.source_name, support="AI-generated",
            interpretation_text="mock.", raw_metric=self.score,
        )


class _LocalExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source="trufor_expert", score=0.85):
        self.source_name = source
        self.evidence_name = "mock_local_manipulation_score"
        self.score = score

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name, region="full_image",
            phenomenon=f"mock local score {self.score:.2f}.",
            reasoning="deterministic mock.", strength=self.score,
            source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Uncertain",
            interpretation_text="mock.", raw_metric=self.score,
        )


class _FailingExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source="trufor_expert"):
        self.source_name = source
        self.evidence_name = "mock_failing_local"

    def analyze(self, img_patch):
        raise RuntimeError("mock local failure")


class _Scripted:
    def __init__(self, responses, *, record_prompt=False):
        self._responses = list(responses)
        self._index = 0
        self._record_prompt = record_prompt
        self.prompts: list = []

    def generate(self, image_path, history, protocol_mode="normal"):
        if self._record_prompt:
            self.prompts.append({
                "system_prompt": getattr(self, "system_prompt", None),
                "protocol_mode": protocol_mode,
                "history_len": len(history),
            })
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        return value

    def reset(self):
        self._index = 0

    @property
    def name(self):
        return "scripted-phased"

    @property
    def mode(self):
        return "scripted"


def _call(name: str, bbox=None) -> str:
    tag = f"<call_{name}>"
    body = f"[{', '.join(map(str, bbox))}]" if bbox else ""
    return (f"<planning>\nSuspected Region: none\n</planning>\n"
            f"{tag}{body}</call_{name}>")


def _finish(text="调查已充分，结束调查。") -> str:
    return (f"<reasoning>{text}</reasoning>\n"
            f"<finish_investigation>{text}</finish_investigation>")


def _verdict(overall="Fake", local="Tampered", *,
             certainty="Medium", report="依据已获得的专家测量作出判断。",
             reasoning="综合原图和专家测量。", regions=None,
             primary=None) -> str:
    payload = {
        "verdict": overall,
        "local_manipulation": local,
        "suspicious_regions": regions if regions is not None else [],
        "certainty": certainty,
        "primary_evidence": primary if primary is not None else [],
        "report": report,
    }
    return (f"<reasoning>{reasoning}</reasoning>\n<verdict>"
            + json.dumps(payload, ensure_ascii=False) + "</verdict>")


def _experts(trufor=None, pim=None, probe=None, *, only_probe=False):
    experts = {"probe_dino_expert": probe or _GlobalExpert()}
    if not only_probe:
        experts["trufor_expert"] = trufor or _LocalExpert()
        experts["pim_expert"] = pim or _LocalExpert("pim_expert", 0.9)
    return experts


def _run(tmp_path, responses, *, experts=None, last_check=False,
         candidate_exclusion=False, separated=True, env=None,
         monkeypatch=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    image = tmp_path / "input.png"
    Image.new("RGB", (64, 64), (70, 110, 140)).save(image)
    if env is not None and monkeypatch is not None:
        for key, value in env.items():
            monkeypatch.setenv(key, value)
    recorder = None
    client = _Scripted(responses, record_prompt=(env == "__spy__"))
    fsm = ForensicStateMachine(
        client,
        experts if experts is not None else _experts(),
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=last_check,
        candidate_exclusion=candidate_exclusion,
        separated_phases=separated)
    result = fsm.run(str(image), "Fake")
    trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
    return result, trace, fsm, client


# ---------------------------------------------------------------------------
# Parser / prompts / tracker interfaces
# ---------------------------------------------------------------------------

def test_phase_prompts_derived_without_changing_frozen_base():
    base = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep", first_look=False)
    assert len(base) == 49876
    assert hashlib.sha256(base.encode()).hexdigest()[:16] == "eb2ffa1a5ff4169e"
    prompts = build_deep_separated_phase_prompts(
        ("probe", "trufor", "pim"), first_look=False)
    inv = prompts["investigation_system_prompt"]
    formal = prompts["formal_verdict_system_prompt"]
    assert prompts["base_deep_prompt"] == base
    assert "INVESTIGATION PHASE (current phase)" in inv
    assert "<finish_investigation>" in inv
    assert "Structure B — When you have enough evidence to conclude:" not in inv
    assert '{"verdict": "Real"|"Fake"|"Uncertain", "local_manipulation"' not in inv
    assert "FORMAL VERDICT PHASE (current phase)" in formal
    assert "FORMAL VERDICT STRUCTURE" in formal
    assert '"local_manipulation": "Tampered"' in formal
    assert "<call_EXPERT_NAME>" not in formal
    assert "Structure A — When you need forensic evidence:" not in formal
    assert "STRUCTURE" not in inv.upper() or "finish_investigation" in inv
    assert len(inv) != len(base) and len(formal) != len(base)
    assert prompts["verdict_schema_line"].startswith('{"verdict"')


def test_parser_finish_investigation_and_protocol_modes():
    call = _call("probe")
    finish = _finish("足够")
    verdict = _verdict()
    assert Parser.parse_finish_investigation(finish) == "足够"
    assert Parser.parse_finish_investigation(call + finish) is None
    assert Parser.validate_tag_structure(call, protocol_mode="investigation")[0]
    assert Parser.validate_tag_structure(finish, protocol_mode="investigation")[0]
    bad, msg = Parser.validate_tag_structure(verdict, protocol_mode="investigation")
    assert not bad and "verdict" in msg.lower()
    assert Parser.validate_tag_structure(verdict, protocol_mode="final")[0]
    bad, _ = Parser.validate_tag_structure(call, protocol_mode="final")
    assert not bad
    bad, _ = Parser.validate_tag_structure(finish, protocol_mode="final")
    assert not bad
    bad, _ = Parser.validate_tag_structure(finish, protocol_mode="normal")
    assert not bad  # finish is not a legal action outside the phased protocol
    mixed = Parser.protocol_action(call + finish)
    assert mixed["violation"] == "call_and_finish"
    mixed2 = Parser.protocol_action(verdict + finish)
    assert mixed2["violation"] == "finish_and_verdict"
    # A tag inside prose is not an action.
    prose = ("<planning><finish_investigation>文字</finish_investigation></planning>"
             + _call("probe"))
    act = Parser.protocol_action(prose)
    assert act["calls"] == [("probe", None)]
    assert act.get("finish") is None
    assert Parser.parse_finish_investigation(
        "<reasoning>x</reasoning><finish_investigation>a</finish_investigation>"
        "<finish_investigation>b</finish_investigation>") is None


def test_tracker_execution_context_syncs_phase_permissions_and_budget():
    registry = load_registry()
    t = InvestigationTracker(registry, SERVED)
    # Formal verdict phase: tools are temporarily not callable, but an
    # unmeasured dimension is Unmeasured with its unused tools preserved.
    ctx = t.update_execution_context(
        phase="verdict", tools_allowed=False, allowed_tools=[],
        forced_closure=False, expert_calls_remaining=4,
        model_turns_remaining=6, restriction_reason="formal_verdict_phase_no_tools")
    snap = t.snapshot()
    assert snap["execution_context"]["phase"] == "verdict"
    loc = snap["local_investigation"]
    assert loc["status"] == STATUS_UNMEASURED
    assert loc["unused_tools"] == ["trufor", "pim"]
    assert loc["available_tools"] == []
    assert loc["immediately_callable_tools"] == []
    assert loc["can_retest"] is False
    block = t.prompt_state_block(phase="verdict", allowed_actions=["submit_verdict"])
    assert "local_investigation: Unmeasured; measured: none; available: none; unused: trufor,pim" in block
    assert "remaining:" not in block
    assert "当前阶段：正式裁决" in block
    assert "不代表证据充分" in block
    # Investigate again (e.g. LAST CHECK returned to investigation).
    t.update_execution_context(
        phase="investigation", tools_allowed=True, allowed_tools=["pim"],
        expert_calls_remaining=4, model_turns_remaining=6,
        forced_closure=False, retest_allowed=True)
    snap = t.snapshot()
    loc = snap["local_investigation"]
    assert loc["available_tools"] == ["pim"]
    assert loc["unused_tools"] == ["trufor", "pim"]
    assert loc["can_retest"] is True
    assert loc["status"] == STATUS_UNMEASURED
    # Expert-call budget exhausted: no immediate callable, still not Unavailable.
    t.update_execution_context(
        phase="investigation", tools_allowed=True, allowed_tools=None,
        expert_calls_remaining=0, model_turns_remaining=6)
    loc = t.snapshot()["local_investigation"]
    assert loc["available_tools"] == []
    assert loc["unused_tools"] == ["trufor", "pim"]
    assert loc["can_retest"] is False
    assert loc["status"] == STATUS_UNMEASURED
    # Forced closure also blocks calls without changing stored state.
    t.update_execution_context(
        phase="investigation", tools_allowed=True, allowed_tools=None,
        expert_calls_remaining=4, model_turns_remaining=6,
        forced_closure=True)
    loc = t.snapshot()["local_investigation"]
    assert loc["available_tools"] == []
    assert loc["can_retest"] is False
    assert loc["status"] == STATUS_UNMEASURED
    # Record a measurement and observe Measured preserved in verdict phase.
    t.update_execution_context(
        phase="investigation", tools_allowed=True, allowed_tools=None,
        expert_calls_remaining=4, model_turns_remaining=6,
        forced_closure=False)
    t.record_measurement("pim", evidence_id="E-pim", token={"strength": 0.8})
    t.update_execution_context(
        phase="verdict", tools_allowed=False, allowed_tools=[],
        expert_calls_remaining=4, model_turns_remaining=6)
    loc = t.snapshot()["local_investigation"]
    assert loc["status"] == STATUS_MEASURED
    assert loc["available_tools"] == []
    assert loc["unused_tools"] == ["trufor"]
    assert loc["can_retest"] is False


# ---------------------------------------------------------------------------
# Controller phase flow
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("first_tool", ["probe", "trufor", "pim"])
def test_controller_first_call_can_be_any_expert_and_finishes(tmp_path, first_tool):
    local = "Uncertain" if first_tool == "probe" else (
        "Tampered" if first_tool in ("trufor", "pim") else "Uncertain")
    overall = "Fake"
    result, trace, _fsm, _client = _run(
        tmp_path,
        [_call(first_tool), _finish(f"{first_tool} 测量后结束。"),
         _verdict(overall, local, certainty="Medium",
                  report="依据实际测量作出判断。")],
        last_check=False, candidate_exclusion=False, separated=True)
    assert [t.get("call_id") for t in result["evidence_chain"]] == [first_tool]
    assert result["final_verdict"]["verdict"] == overall
    pp = result["phase_protocol"]
    assert pp["finish_investigation_count"] == 1
    assert pp["finish_investigation_reasons"][0]["reason"].startswith(first_tool)
    assert pp["investigation_stage_calls"] == 1
    assert pp["investigation_stage_first_calls"] == 1
    assert pp["investigation_stage_autonomous_retests"] == 0
    assert pp["formal_verdict_count"] == 1
    assert pp["turn_counts"]["investigation_turns"] == 2
    assert pp["turn_counts"]["formal_verdict_turns"] == 1
    snap = result["investigation_state"]
    if first_tool == "probe":
        assert snap["global_investigation"]["status"] == STATUS_MEASURED
        assert snap["local_investigation"]["status"] == STATUS_UNMEASURED
    else:
        assert snap["global_investigation"]["status"] == STATUS_UNMEASURED
        assert snap["local_investigation"]["status"] == STATUS_MEASURED
    assert trace["metadata"]["phase_protocol"]["schema"] == "deep_separated_phases/1"
    assert trace["metadata"]["investigation_snapshots"] == result["investigation_snapshots"]


def test_controller_consecutive_autonomous_calls_before_first_verdict(tmp_path):
    result, trace, fsm, _client = _run(
        tmp_path,
        [_call("trufor"), _call("probe"), _call("pim"),
         _finish("三位专家均已测量，结束调查。"),
         _verdict("Fake", "Tampered", report="局部与整图证据均已测量。")],
        last_check=False, candidate_exclusion=False, separated=True)
    assert [t.get("call_id") for t in result["evidence_chain"]] == [
        "trufor", "probe", "pim"]
    pp = result["phase_protocol"]
    assert pp["investigation_stage_calls"] == 3
    assert pp["investigation_stage_first_calls"] == 1
    assert pp["investigation_stage_autonomous_retests"] == 2
    assert pp["finish_investigation_count"] == 1
    nodes = [s["node"] for s in result["investigation_snapshots"]]
    assert nodes.count("expert_call_before") == 3
    assert nodes.count("expert_call_after") == 3
    assert "finish_investigation" in nodes
    assert "formal_verdict" in nodes
    assert "final_closure" in nodes
    # Snapshots record the exact state before the first verdict.
    first_verdict_snap = next(
        s for s in result["investigation_snapshots"] if s["node"] == "formal_verdict")
    assert first_verdict_snap["global_investigation"]["measured_tools"] == ["probe"]
    assert first_verdict_snap["local_investigation"]["measured_tools"] == [
        "trufor", "pim"]
    assert first_verdict_snap["global_investigation"]["available_tools"] == []
    assert first_verdict_snap["local_investigation"]["available_tools"] == []
    assert first_verdict_snap["local_investigation"]["unused_tools"] == []
    assert first_verdict_snap["execution_context"]["phase"] == "verdict"
    assert first_verdict_snap["execution_context"]["tools_allowed"] is False
    # State notes after both local returns are present.
    kinds = [m["kind"] for m in pp["prompt_messages"]]
    assert kinds.count("state_note_after_measurement") == 3
    assert "phase_switch_to_formal" in kinds
    # Formal verdict is frozen after synthesis; phase metadata is separate.
    assert "phase_protocol" not in result["final_verdict"]
    assert result["final_verdict"]["verdict"] == "Fake"
    assert trace["metadata"]["phase_protocol"]["finish_investigation_count"] == 1


def test_controller_early_verdict_in_investigation_is_refused(tmp_path):
    early = _verdict("Fake", "Tampered", report="过早结案。")
    final = _verdict("Real", "Not tampered", certainty="Medium",
                     report="整图与局部测量后判断真实。")
    result, trace, _fsm, _client = _run(
        tmp_path,
        [early, _call("probe"), _call("trufor"), _finish("调查完成。"), final],
        last_check=False, candidate_exclusion=False, separated=True)
    assert result["final_verdict"]["verdict"] == "Real"
    assert result["final_verdict"]["local_manipulation"] == "Not tampered"
    pp = result["phase_protocol"]
    assert pp["early_verdict_protocol_violations"] == 1
    assert pp["formal_verdict_count"] == 1
    assert result["model_turn_count"] == 5
    assert [t.get("call_id") for t in result["evidence_chain"]] == ["probe", "trufor"]
    snap = next(s for s in result["investigation_snapshots"]
                if s["node"] == "phase_violation")
    assert snap["action_type"] == "early_verdict_refused"
    assert snap["phase"] == "investigation"
    notes = [t["value"] for t in result["conversation"]
             if t["from"] == "user" and "当前仍是调查阶段" in t["value"]]
    assert len(notes) == 1
    assert result["final_verdict"].get("last_check_checks") in (None, [])
    # The early verdict did not create a formal-verdict LAST CHECK round.
    assert result["final_verdict"].get("review_action_permission_audit", {}).get(
        "summary", {}).get("review_rounds_total", 0) == 0


def test_controller_finish_investigation_switches_prompt_and_phase(tmp_path):
    image = tmp_path / "spy.png"
    Image.new("RGB", (64, 64), (10, 20, 30)).save(image)
    spy = _Scripted(
        [_call("probe"), _call("trufor"), _finish("两维已测，结束调查。"),
         _verdict("Fake", "Uncertain", certainty="Medium",
                  report="整图测量支持伪造，局部证据保留不确定性。")],
        record_prompt=True)
    fsm = ForensicStateMachine(
        spy, _experts(),
        logger=SessionLogger(sft_dir=str(tmp_path / "traces2")),
        request_mode="deep", last_check=True, candidate_exclusion=False,
        separated_phases=True)
    result = fsm.run(str(image), "Fake")
    trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
    assert [p["protocol_mode"] for p in spy.prompts] == [
        "investigation", "investigation", "investigation", "final"]
    for prompt in spy.prompts[:3]:
        assert "INVESTIGATION PHASE (current phase)" in prompt["system_prompt"]
    assert "FORMAL VERDICT PHASE (current phase)" in spy.prompts[3]["system_prompt"]
    pp = result["phase_protocol"]
    assert pp["finish_investigation_count"] == 1
    switch_notes = [t["value"] for t in result["conversation"]
                    if t["from"] == "user" and "调查阶段结束" in t["value"]]
    assert len(switch_notes) == 1
    assert "正式裁决" in switch_notes[0]
    assert "schema:" in switch_notes[0]
    assert result["final_verdict"]["verdict"] == "Fake"
    # finish_investigation itself did not trigger a LAST CHECK review round.
    assert result["final_verdict"].get("last_check_checks") in (None, [])
    assert result["final_verdict"].get("review_action_permission_audit", {}).get(
        "summary", {}).get("review_rounds_total", 0) == 0
    # Prompt artifacts contain full originals and hashes.
    arts = pp["prompt_artifacts"]
    assert arts["investigation_system_prompt"]["text"].startswith("You are an AI forensic")
    assert arts["formal_verdict_system_prompt"]["text"] != arts[
        "investigation_system_prompt"]["text"]
    for key in ("investigation_system_prompt", "formal_verdict_system_prompt"):
        assert arts[key]["chars"] == len(arts[key]["text"])
        assert arts[key]["sha16"] == hashlib.sha256(
            arts[key]["text"].encode("utf-8")).hexdigest()[:16]
    assert trace["metadata"]["phase_protocol"]["prompt_artifacts"][
        "investigation_system_prompt"]["chars"] > 0


def test_controller_formal_verdict_phase_refuses_calls_and_finish(tmp_path):
    result, _trace, _fsm, _client = _run(
        tmp_path,
        [_call("probe"), _finish("调查结束。"),
         _call("trufor"), _finish("重复结束。"),
         _verdict("Fake", "Uncertain", certainty="Medium",
                  report="依据已有整图证据。")],
        last_check=False, candidate_exclusion=False, separated=True)
    pp = result["phase_protocol"]
    assert pp["verdict_phase_call_refusals"] == 1
    assert pp["verdict_phase_finish_refusals"] == 1
    assert [t.get("call_id") for t in result["evidence_chain"]] == ["probe"]
    assert result["expert_call_count"] == 1
    assert result["final_verdict"]["verdict"] == "Fake"
    violation_nodes = [
        (s["action_type"], s["phase"])
        for s in result["investigation_snapshots"]
        if s["node"] == "phase_violation"]
    assert ("verdict_phase_call_refused", "verdict") in violation_nodes
    assert ("verdict_phase_finish_refused", "verdict") in violation_nodes
    notes = [t["value"] for t in result["conversation"] if t["from"] == "user"]
    assert any("本轮专家调用未执行" in n for n in notes)
    assert any("不能重复输出 <finish_investigation>" in n for n in notes)


def test_controller_last_check_returns_to_investigation_and_retests(tmp_path):
    first_verdict = _verdict(
        "Fake", "Uncertain", report="整图伪造，局部仍有疑点。",
        reasoning="整图证据支持伪造，但局部疑点仍需 PIM 复核局部区域。")
    final_verdict = _verdict(
        "Fake", "Uncertain", report="PIM 已测，局部未发现足以支持篡改的高响应。",
        reasoning="PIM 已测且无高响应候选，局部证据不足保留 Uncertain。")
    result, _trace, _fsm, _client = _run(
        tmp_path,
        [_call("probe"), _finish("整图测量完成。"), first_verdict,
         _call("pim"), _finish("补测 PIM 后结束。"), final_verdict],
        last_check=True, candidate_exclusion=False, separated=True)
    pp = result["phase_protocol"]
    assert pp["last_check_returns_to_investigation"] == 1
    assert pp["post_last_check_retests"] == 1
    assert pp["finish_investigation_count"] == 2
    assert pp["formal_verdict_count"] == 2
    assert pp["pure_verdict_rewrites"] == 0
    assert pp["turn_counts"]["review_investigation_turns"] == 1
    assert [t.get("call_id") for t in result["evidence_chain"]] == ["probe", "pim"]
    assert result["final_verdict"]["verdict"] == "Fake"
    snaps = result["investigation_snapshots"]
    ret = next(s for s in snaps
               if s["node"] == "last_check_return_to_investigation")
    assert ret["phase"] == "investigation"
    assert ret["execution_context"]["retest_allowed"] is True
    assert ret["execution_context"]["allowed_tools"]
    assert set(ret["local_investigation"]["available_tools"]) <= set(
        ret["execution_context"]["allowed_tools"])
    assert ret["local_investigation"]["status"] == STATUS_UNMEASURED
    after_pim = [s for s in snaps if s["node"] == "expert_call_after"
                 and s["action_type"] == "expert_call_measured"][-1]
    assert after_pim["local_investigation"]["measured_tools"] == ["pim"]
    # Formal verdict snapshots show the unavailable-tools / unused distinction.
    fvs = [s for s in snaps if s["node"] == "formal_verdict"]
    assert len(fvs) == 2
    assert fvs[0]["execution_context"]["phase"] == "verdict"
    assert fvs[0]["local_investigation"]["available_tools"] == []
    assert fvs[0]["local_investigation"]["unused_tools"] == ["trufor", "pim"]
    assert fvs[0]["local_investigation"]["status"] == STATUS_UNMEASURED
    assert result["phase_protocol"]["review_returns"][0]["allowed_tools"]


def test_controller_last_check_rewrite_only_stays_formal_and_pure_rewrite(tmp_path):
    first_verdict = _verdict(
        "Fake", "Not tampered",
        report="整图支持伪造，但局部未调用 trufor。",
        reasoning="局部工具未测量，未调用 trufor。")
    second_verdict = _verdict(
        "Fake", "Not tampered",
        report="整图支持伪造；已测 trufor 显示无局部编辑证据。",
        reasoning="已测 trufor，局部无高响应候选。")
    result, _trace, _fsm, _client = _run(
        tmp_path,
        [_call("probe"), _call("trufor", None), _finish("调查完成。"),
         first_verdict, second_verdict],
        experts=_experts(trufor=_LocalExpert(score=0.2)),
        last_check=True, candidate_exclusion=True, separated=True)
    pp = result["phase_protocol"]
    assert pp["last_check_rewrite_only"] == 1
    assert pp["last_check_returns_to_investigation"] == 0
    assert pp["post_last_check_retests"] == 0
    assert pp["formal_verdict_count"] == 2
    assert pp["pure_verdict_rewrites"] == 1
    assert pp["turn_counts"]["review_verdict_turns"] == 1
    assert pp["turn_counts"]["review_investigation_turns"] == 0
    assert result["final_verdict"]["local_manipulation"] == "Not tampered"
    assert result["final_verdict"]["verdict"] == "Fake"
    # The second formal verdict snapshot records the pure rewrite reason.
    fvs = [s for s in result["investigation_snapshots"]
           if s["node"] == "formal_verdict"]
    assert fvs[1]["reason"] == "pure_verdict_rewrite"
    assert fvs[1]["phase"] == "verdict"
    assert fvs[1]["execution_context"]["tools_allowed"] is False
    assert fvs[1]["execution_context"]["review_protocol_mode"] == "final"
    feedback = [s for s in result["investigation_snapshots"]
                if s["node"] == "last_check_feedback"]
    assert feedback and feedback[0]["phase"] == "verdict"


def test_controller_tool_failure_and_unavailable_states_sync(tmp_path):
    # TruFor fails, PIM remains callable and succeeds -> local becomes Measured.
    result, trace, _fsm, _client = _run(
        tmp_path,
        [_call("trufor"), _call("pim"), _finish("失败后改用 PIM 完成调查。"),
         _verdict("Fake", "Tampered", report="PIM 证据支持局部编辑。")],
        experts={"probe_dino_expert": _GlobalExpert(),
                 "trufor_expert": _FailingExpert(),
                 "pim_expert": _LocalExpert("pim_expert", 0.9)},
        last_check=False, candidate_exclusion=False, separated=True)
    snaps = result["investigation_snapshots"]
    failed_snap = next(s for s in snaps if s["node"] == "expert_call_after"
                       and s["action_type"] == "expert_call_failed")
    loc = failed_snap["local_investigation"]
    assert loc["status"] == STATUS_UNMEASURED
    assert loc["failed_tools"] == ["trufor"]
    assert loc["available_tools"] == ["pim"]
    assert loc["unused_tools"] == ["pim"]
    assert loc["can_retest"] is True
    assert any(m["kind"] == "state_note_after_failure"
               for m in result["phase_protocol"]["prompt_messages"])
    measured_snap = next(
        s for s in snaps if s["node"] == "expert_call_after"
        and s["action_type"] == "expert_call_measured")
    assert measured_snap["local_investigation"]["status"] == STATUS_MEASURED
    assert measured_snap["local_investigation"]["measured_tools"] == ["pim"]
    assert trace["metadata"]["investigation_state"]["consistency"]["consistent"] is True
    # Both local tools fail -> Unavailable (no applicable tool can complete).
    res2, _t2, _f2, _c2 = _run(
        tmp_path / "allfail",
        [_call("trufor"), _call("pim"), _finish("局部工具均失败。"),
         _verdict("Uncertain", "Uncertain", certainty=None,
                  report="局部测量均失败，无法判断局部编辑。")],
        experts={"probe_dino_expert": _GlobalExpert(),
                 "trufor_expert": _FailingExpert(),
                 "pim_expert": _FailingExpert("pim_expert")},
        last_check=False, candidate_exclusion=False, separated=True)
    loc2 = res2["investigation_state"]["local_investigation"]
    assert loc2["status"] == STATUS_UNAVAILABLE
    assert loc2["failed_tools"] == ["trufor", "pim"]
    assert loc2["unused_tools"] == []
    assert loc2["available_tools"] == []
    assert loc2["can_retest"] is False
    # An unavailable call in a session without that expert is recorded as
    # not executed and does not create a fake measurement.
    res3, _t3, _f3, _c3 = _run(
        tmp_path / "missing",
        [_call("pim"), _finish("没有该工具。"),
         _verdict("Fake", "Uncertain", report="依据整图证据。")],
        experts=_experts(only_probe=True),
        last_check=False, candidate_exclusion=False, separated=True)
    assert res3["expert_call_count"] == 0
    assert any(s["action_type"] == "expert_call_not_executed"
               and s["reason"] == "tool_not_served"
               for s in res3["investigation_snapshots"])
    # The missing tool's local dimension has no served tool -> initial Unavailable.
    assert res3["investigation_snapshots"][0]["local_investigation"]["status"] == (
        STATUS_UNAVAILABLE)


def test_controller_budget_exhaustion_forces_formal_and_preserves_state(tmp_path):
    closing = _verdict("Fake", "Uncertain", certainty="Medium",
                       report="预算耗尽后依据整图测量输出正式裁决。")
    image = tmp_path / "budget.png"
    Image.new("RGB", (64, 64), (15, 25, 35)).save(image)
    client = _Scripted([_call("probe"), closing])
    fsm = ForensicStateMachine(
        client, _experts(),
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=False, candidate_exclusion=False,
        separated_phases=True)
    fsm._phase_turn_budget = 1
    result = fsm.run(str(image), "Fake")
    pp = result["phase_protocol"]
    assert pp["turn_budget"]["adjusted"] == 1
    assert pp["forced_conclusion_count"] == 1
    assert pp["turn_counts"]["forced_conclusion_turns"] == 1
    assert result["model_turn_count"] == 2
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["verdict_status"] == "model_concluded"
    # Final label is the model's own closing output, not silently replaced.
    assert result["halting_reason"] == "budget_exhausted"
    snap = result["investigation_snapshot"] if "investigation_snapshot" in result else (
        result["investigation_state"])
    assert snap["budget"]["exhausted"] is True
    loc = snap["local_investigation"]
    assert loc["status"] == STATUS_UNMEASURED  # not Unavailable
    assert loc["unused_tools"] == ["trufor", "pim"]
    assert loc["available_tools"] == []
    assert loc["can_retest"] is False
    nodes = [(s["node"], s["phase"], s["action_type"])
             for s in result["investigation_snapshots"]]
    assert any(n[0] == "forced_conclusion_phase_switch" and n[1] == "verdict"
               and n[2] == "forced_conclusion" for n in nodes)
    assert any(n[0] == "final_closure" and n[1] == "verdict" for n in nodes)


def test_controller_snapshots_freeze_and_switch_off(tmp_path, monkeypatch):
    result, trace, fsm, _client = _run(
        tmp_path,
        [_call("probe"), _call("trufor"), _finish("两维均已测量，结束。"),
         _verdict("Fake", "Tampered", report="整图与局部证据支持伪造。")],
        last_check=False, candidate_exclusion=False, separated=True)
    # Snapshot requirement fields.
    snaps = result["investigation_snapshots"]
    assert snaps[0]["node"] == "initial"
    assert snaps[0]["phase"] == "investigation"
    assert snaps[0]["model_turn"] == 0
    for snap in snaps:
        assert {"node", "phase", "model_turn", "action_type",
                "global_investigation", "local_investigation",
                "execution_context", "budget"} <= set(snap)
        assert "available_tools" in snap["local_investigation"]
        assert "unused_tools" in snap["local_investigation"]
        assert isinstance(snap.get("valid_evidence_ids", []), list)
    assert any(s["node"] == "finish_investigation" for s in snaps)
    assert any(s["node"] == "final_closure" for s in snaps)
    # Frozen verdict/evidence chain survive independent synthesis.
    syn = result["final_verdict"].get("independent_synthesis") or {}
    assert syn.get("frozen_fields_preserved") is True
    assert syn.get("evidence_chain_preserved") is True
    assert result["final_verdict"]["verdict"] == "Fake"
    # Trace contains the independent snapshots and phase protocol too.
    meta = trace["metadata"]
    assert meta["phase_protocol"]["snapshots"] == snaps
    assert meta["investigation_snapshots"] == snaps
    # Switch off: §14.145 path, no phase protocol, normal verdict accepted.
    monkeypatch.delenv("FORENSIC_DEEP_SEPARATED_PHASES", raising=False)
    res_off, trace_off, fsm_off, _ = _run(
        tmp_path / "off",
        [_call("probe"), _verdict("Fake", "Uncertain", certainty="Medium",
                                  report="关闭开关时走原有深判流程。")],
        last_check=False, candidate_exclusion=False, separated=False)
    assert fsm_off._deep_phased is False
    assert fsm_off._phase_prompts is None
    assert "phase_protocol" not in res_off
    assert "phase_protocol" not in (trace_off.get("metadata") or {})
    assert res_off["final_verdict"]["verdict"] == "Fake"
    assert res_off["final_verdict"].get("last_check_checks") in (None, [])
    assert [t["call_id"] for t in res_off["evidence_chain"]] == ["probe"]


def test_env_switch_enables_only_deep_mode(tmp_path, monkeypatch):
    image = tmp_path / "env.png"
    Image.new("RGB", (64, 64), (5, 6, 7)).save(image)
    monkeypatch.setenv("FORENSIC_DEEP_SEPARATED_PHASES", "1")
    deep = ForensicStateMachine(
        _Scripted([_verdict()]), _experts(),
        logger=SessionLogger(sft_dir=str(tmp_path / "deep_traces")),
        request_mode="deep", last_check=False, candidate_exclusion=False)
    assert deep._deep_phased is True
    assert deep._phase_turn_budget == 9
    assert deep._phase_prompts is not None
    fast = ForensicStateMachine(
        _Scripted([_verdict()]), _experts(),
        logger=SessionLogger(sft_dir=str(tmp_path / "fast_traces")),
        request_mode="fast", last_check=False, candidate_exclusion=False)
    assert fast._deep_phased is False
    assert fast._phase_prompts is None
    assert fast._phase_turn_budget == 6
