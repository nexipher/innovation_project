"""§14.180 deep active-investigation, first-call and PIM self-review contracts."""
from __future__ import annotations

import hashlib

import pytest
from PIL import Image

from mllm.message_builder import build_forensic_prompt, build_messages
from mllm.qwen3_client import Qwen3VLClient
from mllm.qwen_client import QwenVLClient
from mllm.vllm_client import VLLMHttpQwen3VLClient
from state_machine.controller import ForensicStateMachine
from user_requests import (
    DEEP_DUAL_INVESTIGATION_USER_REQUEST,
    FAST_TRACE_INSTRUCTION,
    FAST_USER_REQUEST,
    LEGACY_FORENSIC_USER_REQUEST,
    user_request_for_mode,
)
from utils.logger import SessionLogger


def test_deep_user_request_states_two_targets_first_call_and_active_investigation():
    req = DEEP_DUAL_INVESTIGATION_USER_REQUEST
    for phrase in (
            "分别独立回答以下两个问题",
            "当前图像总体是否存在 AI 生成、局部篡改等造假行为",
            "当前图像是否存在局部内容编辑",
            "分别评估调查充分性",
            "没有固定的调查先后顺序",
            "即使总体已经可以由整图证据判为 Fake，局部编辑问题仍需独立调查",
            "可靠的局部编辑证据也可以同时支持局部 Tampered 与总体 Fake",
            "工具列出的顺序不代表调用优先级",
            "Suspected Anomalies",
            "Suspected Region",
            "优先考虑局部专家",
            "可以优先调用 TruFor",
            "可以直接调用 PIM；TruFor 与 PIM 均可首调",
            "可以优先调用 PROBE",
            "不应同时填写 Suspected Region: none",
            "不要为了调用局部专家而虚构视觉疑点",
            "原图未发现明显异常不能直接排除局部编辑",
            "当前已经解决了哪些问题",
            "仍有哪些具体疑点可能影响最终判断或定位",
            "当前可用的其他专家能否为这些疑点提供有价值的补充证据",
            "主动继续调查后再提交 verdict",
            "避免先提交证据不足的结论再等待 LAST CHECK 要求补测",
            "不要求调用所有专家，也不要求追求绝对确定性",
            "调用第二位局部专家前",
            "高响应、高同区可靠性且定位明确",
            "无需为了补齐工具列表再次调用 PIM",
            "原图存在具体可疑区域但 TruFor 未覆盖或定位不明确",
            "同区可靠性不足需要独立证据",
            "疑似生成式填补/重绘/替换",
            "与具体视觉观察冲突",
            "响应范围弥散、定位不清",
            "可以自主调用 TruFor",
            "空间关系、候选归属、实际掩码覆盖率与区域响应信息",
            "判断疑点是否得到解决"):
        assert phrase in req, phrase
    assert "finish_investigation" not in req
    assert "必须调用" not in req
    assert "最低调用" not in req
    assert user_request_for_mode("deep") == req
    assert FAST_USER_REQUEST == LEGACY_FORENSIC_USER_REQUEST
    assert user_request_for_mode("fast") == LEGACY_FORENSIC_USER_REQUEST
    with pytest.raises(ValueError):
        user_request_for_mode("other")


def test_deep_prompt_active_investigation_first_call_and_pim_self_review():
    deep = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="deep")
    fast = build_forensic_prompt(("probe", "trufor", "pim"),
                                 request_mode="fast")
    for phrase in (
            "ACTIVE INVESTIGATION",
            "two independent targets",
            "Assess sufficiency for the two targets separately",
            "FIRST CALL: inspect the original image first",
            "prefer a local expert",
            "TruFor for general local anomaly detection",
            "PIM when a specific region is suspected of generative filling",
            "TruFor and PIM may both be called first",
            "If no locatable concrete local suspicion exists",
            "some main doubt is whole-image generation origin",  # guarded below
            "Suspected Region must not be `none`",
            "do not invent a visual suspicion merely to call a local expert",
            "no obvious visual anomaly does not exclude local editing",
            "AFTER EVERY MEASUREMENT",
            "what is already resolved",
            "concrete unresolved doubt",
            "which remaining served expert could add valuable new evidence",
            "continue investigating before submitting a verdict",
            "waiting for LAST CHECK",
            "no minimum call count",
            "no requirement to call every expert",
            "stop autonomously",
            "Before calling a second local expert",
            "actual mask coverage and region responses",
            "PIM / SECOND LOCAL EXPERT DECISION",
            "TruFor already gives a high response",
            "do not call PIM merely to complete the tool list",
            "If PIM returns first",
            "you may call TruFor for review",
            "no requirement to call all experts",
            "Before calling a second local expert, state briefly",
            "spatial relations, candidate ownership, actual mask coverage",
            "Call order is yours",
            "DEEP TASK",
            "PIM EVIDENCE (deep mode)",
            "LOCAL EVIDENCE EXPLANATION (deep mode)",
            "DEEP MODE REPORT BASIS",
            "Do not call every local tool merely to fill a list"):
        if phrase == "some main doubt is whole-image generation origin":
            assert "the main doubt is whole-image generation origin" in deep
            continue
        assert phrase in deep, phrase
    assert "finish_investigation" not in deep
    assert "three-phase" not in deep.lower()
    # Fast prompt must remain byte-identical; deep additions must not leak.
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "7d4bfa117fab7a84"
    assert "ACTIVE INVESTIGATION" not in fast
    assert "PIM / SECOND LOCAL EXPERT DECISION" not in fast


def test_deep_request_and_trace_logger_use_same_initial_request(tmp_path):
    image = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (100, 120, 140)).save(image)
    deep_msgs = build_messages(str(image), [], request_mode="deep")
    fast_msgs = build_messages(str(image), [], request_mode="fast")
    default_msgs = build_messages(str(image), [])
    assert deep_msgs[-1]["content"][-1]["text"] == DEEP_DUAL_INVESTIGATION_USER_REQUEST
    assert fast_msgs[-1]["content"][-1]["text"] == LEGACY_FORENSIC_USER_REQUEST
    assert default_msgs[-1]["content"][-1]["text"] == LEGACY_FORENSIC_USER_REQUEST
    assert deep_msgs[-1]["content"][-1]["text"] != fast_msgs[-1]["content"][-1]["text"]

    deep_logger = SessionLogger(sft_dir=str(tmp_path / "deep_traces"))
    deep_logger.init_sft_session(
        str(image), "Fake", (64, 64), mock_mode="mock", request_mode="deep")
    assert deep_logger._conversations[0]["value"] == (
        "<image>\n" + DEEP_DUAL_INVESTIGATION_USER_REQUEST)
    fast_logger = SessionLogger(sft_dir=str(tmp_path / "fast_traces"))
    fast_logger.init_sft_session(
        str(image), "Fake", (64, 64), mock_mode="mock", request_mode="fast")
    assert fast_logger._conversations[0]["value"] == (
        "<image>\n" + FAST_TRACE_INSTRUCTION)


def test_request_mode_propagates_to_clients_and_client_message_building(tmp_path):
    image = tmp_path / "x.png"
    Image.new("RGB", (64, 64), (100, 120, 140)).save(image)
    deep_client = QwenVLClient(system_prompt="SYS", request_mode="deep")
    assert deep_client.request_mode == "deep"
    msgs = deep_client._build_messages(str(image), [])
    assert msgs[-1]["content"][-1]["text"] == DEEP_DUAL_INVESTIGATION_USER_REQUEST
    fast_client = QwenVLClient(system_prompt="SYS", request_mode="fast")
    msgs = fast_client._build_messages(str(image), [])
    assert msgs[-1]["content"][-1]["text"] == LEGACY_FORENSIC_USER_REQUEST
    with pytest.raises(ValueError):
        QwenVLClient(request_mode="other")

    q3 = Qwen3VLClient(system_prompt="SYS", request_mode="deep")
    assert q3.request_mode == "deep"
    vllm = VLLMHttpQwen3VLClient(
        server_url="http://localhost:1", system_prompt="SYS",
        request_mode="deep")
    assert vllm.request_mode == "deep"
    msgs = vllm._build_messages(str(image), [])
    assert msgs[-1]["content"][-1]["text"] == DEEP_DUAL_INVESTIGATION_USER_REQUEST
    vllm_fast = VLLMHttpQwen3VLClient(
        server_url="http://localhost:1", system_prompt="SYS")
    assert vllm_fast.request_mode == "fast"
    msgs = vllm_fast._build_messages(str(image), [])
    assert msgs[-1]["content"][-1]["text"] == LEGACY_FORENSIC_USER_REQUEST


def test_deep_state_note_requests_active_triage_and_preserves_autonomy():
    deep = ForensicStateMachine._state_note(
        [], ["probe_dino_expert", "trufor_expert", "pim_expert"], {},
        request_mode="deep")
    for phrase in (
            "结案前检查",
            "每次专家返回后分别评估两个目标",
            "已经解决了哪些问题",
            "仍有哪些具体疑点可能影响判断或定位",
            "当前可用的其他专家能否为这些疑点提供有价值的补充证据",
            "先主动补测",
            "避免把本可主动完成的测量留到结案后的被动审阅",
            "可自主停止，不要求调用所有专家或追求绝对确定性",
            "调用第二位局部专家前",
            "返回后结合空间关系、候选归属、实际掩码覆盖率和区域响应判断疑点是否解决",
            "若局部工具尚未尝试且预算允许，先补测",
            "只有该测量能解决具体疑点时才需要补测"):
        assert phrase in deep, phrase
    assert "LAST CHECK" not in deep
    fast = ForensicStateMachine._state_note(
        [], ["probe_dino_expert", "trufor_expert", "pim_expert"], {},
        request_mode="fast")
    assert "ACTIVE INVESTIGATION" not in fast
    assert "每次专家返回后分别评估两个目标" not in fast
    assert "若局部工具尚未尝试且预算允许，先补测" not in fast
