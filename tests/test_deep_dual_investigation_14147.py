"""Tests for §14.147 deep dual investigation targets and LAST CHECK actions."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from mllm.message_builder import (
    build_deep_separated_phase_prompts,
    build_forensic_prompt,
    build_messages,
)
from state_machine.controller import (
    ForensicStateMachine,
    _phased_review_feedback,
)
from utils.logger import SessionLogger
from user_requests import (
    DEEP_DUAL_INVESTIGATION_USER_REQUEST,
    FAST_TRACE_INSTRUCTION,
    LEGACY_FORENSIC_USER_REQUEST,
)

pytestmark = pytest.mark.core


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


class _Scripted:
    def __init__(self, responses, *, record_prompt=False):
        self._responses = list(responses)
        self._index = 0
        self._record_prompt = record_prompt
        self.prompts = []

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
        return "scripted-dual"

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


def _experts(trufor=None, pim=None, probe=None):
    return {
        "probe_dino_expert": probe or _GlobalExpert(),
        "trufor_expert": trufor or _LocalExpert(),
        "pim_expert": pim or _LocalExpert("pim_expert", 0.9),
    }


def _run(tmp_path, responses, *, experts=None, last_check=False,
         candidate_exclusion=False, separated=True):
    tmp_path.mkdir(parents=True, exist_ok=True)
    image = tmp_path / "input.png"
    Image.new("RGB", (64, 64), (70, 110, 140)).save(image)
    client = _Scripted(responses, record_prompt=True)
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
# User request wiring
# ---------------------------------------------------------------------------

def test_fast_and_deep_user_requests_are_independent_and_logged(tmp_path):
    image = tmp_path / "request.png"
    Image.new("RGB", (32, 32), (12, 34, 56)).save(image)

    def _first_user_text(messages):
        user = next(m for m in messages if m["role"] == "user")
        return "".join(
            block.get("text", "") for block in user["content"]
            if block.get("type") == "text")

    fast_msgs = build_messages(str(image), [], request_mode="fast")
    deep_msgs = build_messages(str(image), [], request_mode="deep")
    fast_text = _first_user_text(fast_msgs)
    deep_text = _first_user_text(deep_msgs)
    assert fast_text == LEGACY_FORENSIC_USER_REQUEST
    assert deep_text == DEEP_DUAL_INVESTIGATION_USER_REQUEST
    assert fast_text != deep_text
    assert "分别回答以下两个问题" in deep_text
    assert "两个问题均需独立调查" in deep_text
    assert "即使已经确认图像总体为 Fake，仍需判断是否存在局部编辑" in deep_text
    assert "局部内容编辑" in deep_text
    assert "首先输出 <planning> 标签" not in deep_text
    # Default callers preserve the historical fast/legacy request.
    assert _first_user_text(
        build_messages(str(image), [])) == LEGACY_FORENSIC_USER_REQUEST

    deep_logger = SessionLogger(sft_dir=str(tmp_path / "deep_trace"))
    deep_logger.init_sft_session(
        str(image), ground_truth="Fake", image_size=(32, 32),
        request_mode="deep")
    assert deep_logger.conversation[0]["value"] == (
        "<image>\n" + DEEP_DUAL_INVESTIGATION_USER_REQUEST)
    fast_logger = SessionLogger(sft_dir=str(tmp_path / "fast_trace"))
    fast_logger.init_sft_session(
        str(image), ground_truth="Fake", image_size=(32, 32),
        request_mode="fast")
    assert fast_logger.conversation[0]["value"] == (
        "<image>\n" + FAST_TRACE_INSTRUCTION)


def test_deep_request_enters_qwen_client_input_and_controller_trace(
        tmp_path, monkeypatch):
    from mllm.qwen_client import QwenVLClient

    image = tmp_path / "qwen_input.png"
    Image.new("RGB", (40, 40), (8, 9, 10)).save(image)
    client = QwenVLClient(system_prompt="SYS-DEEP", request_mode="deep")
    messages = client._build_messages(str(image), [])
    assert messages[0] == {"role": "system", "content": "SYS-DEEP"}
    user = messages[1]
    assert user["role"] == "user"
    assert any(block.get("type") == "image" for block in user["content"])
    text = "".join(block.get("text", "") for block in user["content"]
                   if block.get("type") == "text")
    assert text == DEEP_DUAL_INVESTIGATION_USER_REQUEST
    fast_client = QwenVLClient(
        system_prompt="SYS-FAST", request_mode="fast")
    fast_messages = fast_client._build_messages(str(image), [])
    fast_text = "".join(
        block.get("text", "") for block in fast_messages[1]["content"]
        if block.get("type") == "text")
    assert fast_text == LEGACY_FORENSIC_USER_REQUEST

    result, trace, _fsm, _scripted = _run(
        tmp_path / "run",
        [_call("probe"), _finish("仅需整图证据。"),
         _verdict("Fake", "Uncertain", certainty="Medium",
                  report="整图测量支持伪造，局部未测保留 Uncertain。")],
        last_check=False, candidate_exclusion=False, separated=True)
    assert trace["conversations"][0]["value"] == (
        "<image>\n" + DEEP_DUAL_INVESTIGATION_USER_REQUEST)
    arts = result["phase_protocol"]["prompt_artifacts"]
    assert arts["deep_user_request_before"]["text"] == LEGACY_FORENSIC_USER_REQUEST
    assert arts["deep_user_request_after"]["text"] == DEEP_DUAL_INVESTIGATION_USER_REQUEST
    assert arts["fast_user_request"]["text"] == LEGACY_FORENSIC_USER_REQUEST
    assert arts["deep_user_request_after"]["chars"] == len(
        DEEP_DUAL_INVESTIGATION_USER_REQUEST)
    assert arts["deep_user_request_after"]["sha16"] == hashlib.sha256(
        DEEP_DUAL_INVESTIGATION_USER_REQUEST.encode("utf-8")).hexdigest()[:16]
    assert "finish_investigation_structure" in arts
    assert "overall truth" in arts[
        "finish_investigation_structure"]["text"]
    assert "local content editing question" in arts[
        "finish_investigation_structure"]["text"]
    assert "measured but ambiguous" in arts[
        "finish_investigation_structure"]["text"]
    assert trace["metadata"]["phase_protocol"]["prompt_artifacts"][
        "deep_user_request_after"]["text"] == DEEP_DUAL_INVESTIGATION_USER_REQUEST


def test_build_pipeline_passes_request_mode_to_qwen_client(monkeypatch):
    import main as main_mod
    import mllm.qwen3_client as qwen3_mod

    captured = {}

    class _FakeQwen:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            self.system_prompt = kwargs.get("system_prompt")
            self.mode = "fake"
            self.name = "fake-qwen"
            self.request_mode = kwargs.get("request_mode")
            self._max_new_tokens = kwargs.get("max_new_tokens")

        def reset(self):
            pass

    class _FakeProbe:
        source_name = "probe_dino_expert"

    monkeypatch.setattr(main_mod, "require_cuda_for_real_sessions",
                        lambda *a, **k: None)
    monkeypatch.setattr(main_mod, "build_probe_expert",
                        lambda *a, **k: _FakeProbe())
    monkeypatch.setattr(qwen3_mod, "Qwen3VLClient", _FakeQwen)
    fsm = main_mod.build_pipeline(
        "qwen", tools=("probe",), request_mode="deep",
        greedy=True, last_check=True, separated_phases=True)
    assert captured["request_mode"] == "deep"
    assert captured["max_new_tokens"] == 2048
    assert fsm._mllm.request_mode == "deep"
    assert fsm._deep_phased is True


# ---------------------------------------------------------------------------
# Investigation prompt and finish contract
# ---------------------------------------------------------------------------

def test_investigation_prompt_has_two_independent_targets_and_finish_criteria():
    base = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep", first_look=False)
    assert len(base) == 49876
    assert hashlib.sha256(base.encode()).hexdigest()[:16] == "eb2ffa1a5ff4169e"
    prompts = build_deep_separated_phase_prompts(
        ("probe", "trufor", "pim"), first_look=False)
    inv = prompts["investigation_system_prompt"]
    formal = prompts["formal_verdict_system_prompt"]
    assert hashlib.sha256(formal.encode()).hexdigest()[:16] == "e8a1db02d24f8b73"
    assert len(inv) < 57000
    for phrase in (
            "TWO independent investigation targets",
            "Overall truth",
            "Local content editing",
            "adding, deleting, replacing or repainting",
            "Even when overall Fake is already confirmed",
            "an AI-generated whole image may also contain later local editing",
            "high PROBE score can support overall Fake but cannot replace local investigation",
            "Reliable local tampering evidence can support both local Tampered and overall Fake",
            "The two targets have NO fixed investigation order",
            "registry/list order does not imply priority",
            "no fixed call order, minimum call count or quota",
            "EVIDENCE PRINCIPLES",
            "same evidence can support both targets",
            "measured with sufficient evidence",
            "measured but evidence ambiguous",
            "tool unavailable or failed",
            "no local editing found",
            "FIRST CALL",
            "TruFor for general local anomaly/anomaly-map/reliability analysis",
            "PIM for a specific region suspected of",
            "may start with PROBE",
            "five-step decision",
            "After EVERY returned expert measurement, assess BOTH targets",
            "A natural-looking original image or no visible anomaly is NOT by itself sufficient",
            "local editing may be invisible to the naked eye",
            "Typical cases where ending is justified",
            "Typical cases where continuing is worthwhile",
            "Low reliability alone does not automatically trigger a retest",
            "PIM provides local evidence and localization only",
            "PIM→TruFor review path remains",
            "do not argue item by item that every uncalled expert could add nothing",
            "must cover the overall truth target and local content editing target separately"):
        assert phrase in inv, phrase
    assert "why a second measurement would not materially change the judgment" not in inv
    assert "would not materially change the judgment" not in inv
    assert "<finish_investigation>" in inv
    assert "Structure B — When you have enough evidence to conclude:" not in inv
    assert "<call_EXPERT_NAME>" not in formal
    assert "FORMAL VERDICT PHASE (current phase)" in formal


# ---------------------------------------------------------------------------
# Controller flow and unified LAST CHECK feedback
# ---------------------------------------------------------------------------

def test_controller_autonomous_consecutive_calls_before_finish(tmp_path):
    result, trace, _fsm, _client = _run(
        tmp_path,
        [_call("trufor"), _call("probe"), _call("pim"),
         _finish("三个专家均已测量，结束调查。"),
         _verdict("Fake", "Tampered", report="整图与局部证据共同支持伪造。")],
        last_check=False, candidate_exclusion=False, separated=True)
    assert [t.get("call_id") for t in result["evidence_chain"]] == [
        "trufor", "probe", "pim"]
    pp = result["phase_protocol"]
    assert pp["investigation_stage_calls"] == 3
    assert pp["investigation_stage_first_calls"] == 1
    assert pp["investigation_stage_autonomous_retests"] == 2
    assert pp["finish_investigation_count"] == 1
    assert pp["formal_verdict_count"] == 1
    assert pp["early_verdict_protocol_violations"] == 0
    assert result["final_verdict"]["verdict"] == "Fake"
    # State notes feed both targets after each measurement.
    notes = [m["text"] for m in pp["prompt_messages"]
             if m["kind"] == "state_note_after_measurement"]
    assert len(notes) == 3
    assert all("global_investigation:" in n and "local_investigation:" in n
               for n in notes)
    assert trace["metadata"]["phase_protocol"]["investigation_stage_calls"] == 3


def test_controller_single_expert_sufficient_can_finish_legally(tmp_path):
    result, _trace, _fsm, _client = _run(
        tmp_path,
        [_call("trufor"),
         _finish("TruFor 已给出充分可靠的局部证据，足以支持总体 Fake、局部 Tampered 与定位。"),
         _verdict("Fake", "Tampered", report="TruFor 强响应与同区可靠性支持局部编辑。")],
        last_check=False, candidate_exclusion=False, separated=True)
    pp = result["phase_protocol"]
    assert [t.get("call_id") for t in result["evidence_chain"]] == ["trufor"]
    assert pp["finish_investigation_count"] == 1
    assert pp["formal_verdict_count"] == 1
    assert pp["investigation_stage_calls"] == 1
    assert pp["last_check_returns_to_investigation"] == 0
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Tampered"


def test_last_check_return_to_investigation_feedback_has_consistent_action(
        tmp_path):
    result, trace, _fsm, _client = _run(
        tmp_path,
        [_call("probe"), _finish("整图测量完成。"),
         _verdict(
             "Fake", "Uncertain", report="整图伪造，局部仍有疑点。",
             reasoning="整图证据支持伪造，但局部疑点仍需 PIM 复核局部区域。"),
         _call("pim"), _finish("补测 PIM 后结束。"),
         _verdict(
             "Fake", "Uncertain",
             report="PIM 已测，局部未发现足以支持篡改的高响应。",
             reasoning="PIM 已测且无高响应候选，局部证据不足保留 Uncertain。")],
        last_check=True, candidate_exclusion=False, separated=True)
    pp = result["phase_protocol"]
    assert pp["last_check_returns_to_investigation"] == 1
    assert pp["post_last_check_retests"] == 1
    feedback = [m["text"] for m in pp["prompt_messages"]
                if m["kind"] == "last_check_feedback"]
    returns = [m["text"] for m in pp["prompt_messages"]
               if m["kind"] == "last_check_return_to_investigation"]
    assert len(feedback) == 1 and len(returns) == 1
    note = feedback[0]
    return_note = returns[0]
    # Multiple review entries are merged under one consistent action header.
    assert "返回调查阶段" in note
    assert "结案一致性复核" in note
    assert "证据覆盖复核" in note
    assert note.count("LAST CHECK（返回调查阶段）") == 1
    assert "<finish_investigation>" in note
    assert "<call_x>" in note
    assert "总体真实性" in note and "局部编辑" in note
    assert "重新输出 <verdict>" not in note
    assert "重新提交合法 <verdict>" not in note
    assert "重新提交一个合法 <verdict>" not in note
    assert "提交合法 <verdict>" not in note
    assert "本轮只允许" in return_note
    assert "<finish_investigation>" in return_note
    assert "本轮不要输出 <verdict>" in return_note
    assert "重新输出 <verdict>" not in return_note
    # The review turn itself used the investigation protocol and prompt.
    review_turns = [t for t in pp["turn_records"]
                    if t.get("context") == "review_investigation"]
    assert review_turns
    assert all(t["protocol_mode"] == "investigation"
               and t["phase"] == "investigation" for t in review_turns)
    reward = [s for s in pp["snapshots"]
              if s["node"] == "last_check_return_to_investigation"]
    assert reward and reward[0]["phase"] == "investigation"
    assert result["final_verdict"]["verdict"] == "Fake"


def test_last_check_rewrite_only_feedback_has_no_tool_call_instruction(
        tmp_path):
    result, trace, _fsm, _client = _run(
        tmp_path,
        [_call("probe"), _call("trufor", None), _finish("调查完成。"),
         _verdict("Fake", "Not tampered",
                  report="整图支持伪造，但局部未调用 trufor。",
                  reasoning="局部工具未测量，未调用 trufor。"),
         _verdict("Fake", "Not tampered",
                  report="整图支持伪造；已测 trufor 显示无局部编辑证据。",
                  reasoning="已测 trufor，局部无高响应候选。")],
        experts=_experts(trufor=_LocalExpert(score=0.2)),
        last_check=True, candidate_exclusion=True, separated=True)
    pp = result["phase_protocol"]
    assert pp["last_check_rewrite_only"] == 1
    assert pp["last_check_returns_to_investigation"] == 0
    rewrites = [m["text"] for m in pp["prompt_messages"]
                if m["kind"] == "last_check_feedback_rewrite_only"]
    assert len(rewrites) == 1
    note = rewrites[0]
    assert "正式裁决纯重写" in note
    assert "重新提交" in note and "<verdict>" in note
    assert "<call_" not in note
    assert "只输出一个" not in note
    assert "请调用" not in note
    assert "可调用" not in note
    review_turns = [t for t in pp["turn_records"]
                    if t.get("context") == "review_verdict"]
    assert review_turns
    assert all(t["protocol_mode"] == "final" and t["phase"] == "verdict"
               for t in review_turns)
    assert result["final_verdict"]["verdict"] == "Fake"
    assert result["final_verdict"]["local_manipulation"] == "Not tampered"


def test_phased_review_feedback_merged_modes_are_action_consistent():
    entries = [
        {
            "kind": "coverage_review",
            "issue_details": [{
                "code": "local_manipulation_without_trufor",
                "value": "Not tampered", "tools": ["trufor", "pim"],
            }],
            "substantive": True,
            "applicable_tools": ["trufor", "pim"],
        },
        {
            "kind": "closing_consistency",
            "check": {"cited_tools": ["pim"]},
            "cited_tools": ["pim"],
            "substantive": True,
            "applicable_tools": ["pim"],
        },
    ]
    for entry in entries:
        entry["allows_retest"] = True
    normal = _phased_review_feedback(
        entries, {
            "protocol_mode": "normal",
            "allowed_tools": ["trufor", "pim"],
        })
    assert normal.count("LAST CHECK（返回调查阶段）") == 1
    assert "证据覆盖复核" in normal
    assert "结案一致性复核" in normal
    assert "<finish_investigation>" in normal
    assert "<call_x>" in normal
    assert "重新输出 <verdict>" not in normal
    assert "重新提交合法 <verdict>" not in normal
    final = _phased_review_feedback(
        entries, {
            "protocol_mode": "final",
            "allowed_tools": [],
        })
    assert final.count("LAST CHECK（正式裁决纯重写）") == 1
    assert "证据覆盖复核" in final
    assert "结案一致性复核" in final
    assert "<verdict>" in final
    assert "<call_" not in final
    assert "只输出一个" not in final
    assert "请调用" not in final
    assert "可调用" not in final
    assert "重新提交合法 <verdict>" in final


def test_phase_artifacts_include_finish_and_feedback_originals(tmp_path):
    result, trace, _fsm, _client = _run(
        tmp_path,
        [_call("probe"), _finish("结束调查。"),
         _verdict("Fake", "Uncertain", certainty="Medium",
                  report="整图证据支持伪造，局部未测。")],
        last_check=False, candidate_exclusion=False, separated=True)
    arts = result["phase_protocol"]["prompt_artifacts"]
    for key in (
            "before_deep_prompt", "investigation_system_prompt",
            "formal_verdict_system_prompt", "phase_switch_formal_template",
            "last_check_return_template", "verdict_schema_line",
            "deep_user_request_before", "deep_user_request_after",
            "fast_user_request", "finish_investigation_structure",
            "finish_investigation_guidance"):
        assert key in arts
        assert arts[key]["chars"] == len(arts[key]["text"])
        assert arts[key]["sha16"] == hashlib.sha256(
            arts[key]["text"].encode("utf-8")).hexdigest()[:16]
    assert "TWO independent investigation targets" in arts[
        "investigation_system_prompt"]["text"]
    assert trace["metadata"]["phase_protocol"]["prompt_artifacts"] == arts
