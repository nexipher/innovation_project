"""§14.185: persistent original image / initial task context and input audit.

CPU-only tests; no model weights or GPU are used.  Capturing real QwenVLClient
subclasses exercise the actual build_messages path and client call_log.
"""
from __future__ import annotations

import copy
import json
import os
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from mllm.initial_context import (
    DEEP_INITIAL_TASK,
    FAST_INITIAL_TASK,
    INITIAL_USER_TASKS,
    artifact_audit_role,
    build_initial_user_message,
    initial_user_task,
)
from mllm.message_builder import (
    build_context_audit,
    build_forensic_prompt,
    build_messages,
    build_messages_with_audit,
    collect_images,
)
from mllm.qwen_client import QwenVLClient, with_image_marker
from mllm.qwen3_client import Qwen3VLClient
from mllm.vllm_client import VLLMHttpQwen3VLClient
from state_machine import controller as controller_module
from state_machine.controller import ForensicStateMachine
from utils.logger import SessionLogger

DEEP_CALL_PROBE = ("<planning>\nSuspected Region: none\n</planning>\n"
                   "<call_probe></call_probe>")
DEEP_CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
                    "<call_trufor></call_trufor>")
DEEP_CALL_PIM = ("<planning>\nSuspected Region: none\n</planning>\n"
                 "<call_pim></call_pim>")
DEEP_FAKE_UNCERTAIN_LOCAL = (
    '<reasoning>整图与局部证据已检查。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": "Medium", '
    '"primary_evidence": [], "report": "整图证据支持生成，局部仍不确定。"}</verdict>'
)
DEEP_FAKE_TAMPERED = (
    '<reasoning>局部证据支持篡改。</reasoning>\n<verdict>'
    '{"verdict": "Fake", "local_manipulation": "Tampered", '
    '"suspicious_regions": [], "certainty": "Medium", '
    '"primary_evidence": [], "report": "局部专家证据支持篡改。"}</verdict>'
)
DEEP_UNCERTAIN_TAMPERED = (
    '<reasoning>局部证据支持篡改，但总体未定。</reasoning>\n<verdict>'
    '{"verdict": "Uncertain", "local_manipulation": "Tampered", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": [], "report": "局部证据支持篡改，总体仍不确定。"}</verdict>'
)
DEEP_REAL_UNCERTAIN = (
    '<reasoning>暂未见充分证据。</reasoning>\n<verdict>'
    '{"verdict": "Real", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": "Medium", '
    '"primary_evidence": [], "report": "现有证据不足。"}</verdict>'
)
FAST_FINAL = ('<reasoning>快判依据。</reasoning>\n<verdict>'
              '{"verdict": "Fake", "report": "整图证据支持伪造。"}</verdict>')


def _make_image(path, color=(40, 80, 120), size=(64, 64)):
    path = str(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGB", size, color).save(path)
    return path


class _CapturingQwenClient(QwenVLClient):
    """Real QwenVLClient generate/_build_messages path, CPU scripted output."""

    def __init__(self, outputs, *, request_mode="deep", max_retries=2,
                 system_prompt="TEST_SYSTEM"):
        super().__init__(max_retries=max_retries, system_prompt=system_prompt,
                         request_mode=request_mode)
        self.outputs = list(outputs)
        self.seen_messages = []
        self.seen_prompts = []

    def _ensure_loaded(self):
        return None

    def _inference(self, messages):
        # Snapshot only metadata-safe content; images are counted via blocks.
        self.seen_messages.append(copy.deepcopy(messages))
        text_parts = []
        for message in messages:
            content = message.get("content")
            if isinstance(content, list):
                texts = [str(b.get("text") or "") for b in content
                         if isinstance(b, dict) and b.get("type") == "text"]
                text_parts.append(f"{message.get('role')}:" + "|".join(texts))
            else:
                text_parts.append(f"{message.get('role')}:{content}")
        self.last_prompt_text = "\n".join(text_parts)
        self.seen_prompts.append(self.last_prompt_text)
        n_images = len(collect_images(messages))
        self.last_prompt_image_count = n_images
        self.last_input_stats = {
            "input_tokens": len(self.last_prompt_text) // 2 + 10,
            "image_tokens": n_images * 3,
            "pil_images_attached": n_images,
        }
        self.last_generation_stats = {
            "generated_tokens": 12,
            "prompt_tokens": self.last_input_stats["input_tokens"],
            "truncated": False,
        }
        if not self.outputs:
            raise AssertionError("scripted client exhausted")
        return self.outputs.pop(0)


class _FakeExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name, score=0.9, panels=None):
        self.source_name = source_name
        self.evidence_name = {
            "probe_dino_expert": "aigi_discriminator_score",
            "trufor_expert": "manipulation_anomaly_score",
            "pim_expert": "pim_local_anomaly",
        }.get(source_name, "mock_score")
        self.score = score
        self.panels = list(panels or [])
        self.last_artifact_layout = {}

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon=f"mock score {self.score:.2f}",
            reasoning="deterministic mock",
            strength=self.score,
            source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Real",
            interpretation_text="mock",
            raw_metric=self.score,
        )

    def render_artifacts(self, img_patch):
        return {}

    def render_region_artifacts(self, img_bgr, region_pixels=None,
                                region_normalized=None):
        if not self.panels:
            return {}, {}
        images = OrderedDict()
        layout = {}
        for name in self.panels:
            images[name] = np.full((8, 8, 3), 180, dtype=np.uint8)
            layout[name] = {
                "title": name,
                "region_source": ("model_bbox" if region_normalized is not None
                                  else "anomaly_region"),
                "region_normalized_1000": region_normalized,
            }
        return dict(images), layout

    def delivered_maps(self):
        return {"map": np.ones((8, 8), dtype=np.float32) * self.score,
                "conf": np.ones((8, 8), dtype=np.float32) * 0.8}


def _run_controller(tmp_path, responses, *, request_mode="deep",
                    last_check=False, candidate_exclusion=False,
                    max_retries=2, monkeypatch=None, max_turns=None,
                    experts_override=None):
    image_path = _make_image(tmp_path / "input.png")
    system_prompt = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode=request_mode)
    client = _CapturingQwenClient(
        responses, request_mode=request_mode, max_retries=max_retries,
        system_prompt=system_prompt)
    experts = experts_override or {
        "probe_dino_expert": _FakeExpert("probe_dino_expert", 0.9),
        "trufor_expert": _FakeExpert(
            "trufor_expert", 0.9,
            panels=["original_crop", "anomaly_map", "confidence_map"]),
        "pim_expert": _FakeExpert(
            "pim_expert", 0.9,
            panels=["original_crop", "pim_anomaly_map"]),
    }
    if monkeypatch is not None and max_turns is not None:
        from state_machine import halting_v3
        monkeypatch.setattr(controller_module, "MAX_MODEL_TURNS", max_turns)
        monkeypatch.setattr(halting_v3, "MAX_MODEL_TURNS", max_turns)
    logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    fsm = ForensicStateMachine(
        client, experts, logger=logger, request_mode=request_mode,
        last_check=last_check, candidate_exclusion=candidate_exclusion)
    result = fsm.run(image_path, "Fake")
    return result, client, system_prompt, image_path


def _audits(client):
    return [entry["context_audit"] for entry in client.call_log()]


def _roles_in_messages(messages):
    return [m.get("role") for m in messages]


def test_unified_initial_user_message_mode_tasks_and_deep_A0_text():
    deep = build_initial_user_message("deep")
    fast = build_initial_user_message("fast")
    assert deep == {"from": "user", "value": "<image>\n" + DEEP_INITIAL_TASK}
    assert fast == {"from": "user", "value": "<image>\n" + FAST_INITIAL_TASK}
    # A0's actual first-turn deep task and the shipped system prompts are
    # byte-for-byte unchanged.
    assert DEEP_INITIAL_TASK == (
        "请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
        "首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。")
    assert len(DEEP_INITIAL_TASK) == 63
    assert len(FAST_INITIAL_TASK) == 196
    assert INITIAL_USER_TASKS["deep"] == DEEP_INITIAL_TASK
    assert INITIAL_USER_TASKS["fast"] == FAST_INITIAL_TASK
    import hashlib
    deep_sys = build_forensic_prompt(("probe", "trufor", "pim"),
                                     request_mode="deep")
    fast_sys = build_forensic_prompt(("probe", "trufor", "pim"),
                                     request_mode="fast")
    assert hashlib.sha256(deep_sys.encode()).hexdigest()[:16] == "21814714f746a70f"
    # §14.199.2b: fast adopts §14.197 A1 prompt hash; deep stays B0 baseline.
    assert hashlib.sha256(fast_sys.encode()).hexdigest()[:16] == "eca8554513fb3487"


def test_first_call_contains_exact_task_and_single_original_image(tmp_path):
    for mode, final in (("deep", DEEP_FAKE_UNCERTAIN_LOCAL), ("fast", FAST_FINAL)):
        case = tmp_path / mode
        result, client, system_prompt, image_path = _run_controller(
            case, [final], request_mode=mode)
        assert len(client.seen_messages) == 1
        messages = client.seen_messages[0]
        assert _roles_in_messages(messages) == ["system", "user"]
        assert messages[0]["content"] == system_prompt
        user_blocks = messages[1]["content"]
        assert [b["type"] for b in user_blocks] == ["image", "text"]
        assert user_blocks[1]["text"] == initial_user_task(mode)
        assert len(collect_images(messages)) == 1
        audit = _audits(client)[0]
        assert audit["request_mode"] == mode
        assert audit["initial_task_present"] is True
        assert audit["initial_task_matches_mode"] is True
        assert audit["original_count"] == 1
        assert audit["original_occurrences"] == 1
        assert audit["original_image"]["loaded"] is True
        assert audit["original_image"]["message_index"] == 1
        assert audit["image_roles"] == {"original": 1}
        assert audit["images_total"] == 1
        assert audit["messages_len"] == 2
        # logger conversation and controller history share the exact same
        # initial turn and save the exact same conversation.
        trace = json.load(open(result["sft_data_path"], encoding="utf-8"))
        assert trace["conversations"] == result["conversation"]
        assert trace["conversations"][0] == build_initial_user_message(mode)
        assert result["conversation"][0] == build_initial_user_message(mode)
        # Deep first prompt equals the old A0 empty-history prompt structure.
        if mode == "deep":
            old_messages = build_messages(
                image_path, [], system_prompt=system_prompt,
                request_mode="deep")
            assert old_messages == messages


def test_probe_follow_up_keeps_task_and_original_image(tmp_path):
    result, client, _, _ = _run_controller(
        tmp_path, [DEEP_CALL_PROBE, DEEP_FAKE_UNCERTAIN_LOCAL])
    assert len(client.seen_messages) >= 2
    assert len(client.call_log()) >= 2
    for messages, audit in zip(client.seen_messages, _audits(client)):
        assert _roles_in_messages(messages)[:2] == ["system", "user"]
        assert audit["initial_task_present"] is True
        assert audit["initial_task_matches_mode"] is True
        assert audit["original_loaded"] is True
        assert audit["original_count"] == 1
        assert len(collect_images(messages)) == audit["images_total"]
    second = client.seen_messages[1]
    assert _roles_in_messages(second)[:3] == ["system", "user", "assistant"]
    second_audit = _audits(client)[1]
    # Original is in the first user message only; the evidence crop is in a
    # later user message and keeps its source.
    assert second_audit["image_roles"].get("original") == 1
    assert second_audit["expert_attachment_count"] >= 1
    assert any(item["source"] == "probe_dino_expert"
               for item in second_audit["expert_attachments"])
    # original image block only in message index 1 (first user)
    image_message_indices = [
        idx for idx, m in enumerate(second)
        if isinstance(m.get("content"), list)
        and any(isinstance(b, dict) and b.get("type") == "image"
                for b in m["content"])
    ]
    assert image_message_indices[0] == 1
    assert 1 not in image_message_indices[1:]
    assert all(item["message_index"] != 1
               for item in second_audit["expert_attachments"])


def test_trufor_artifact_roles_and_evidence_ownership(tmp_path):
    result, client, _, _ = _run_controller(
        tmp_path, [DEEP_CALL_TRUFOR, DEEP_FAKE_TAMPERED])
    assert len(client.seen_messages) >= 2
    audit = _audits(client)[1]
    messages = client.seen_messages[1]
    evidence_id = result["evidence_chain"][0]["evidence_id"]
    assert audit["original_count"] == 1
    assert audit["original_image"]["message_index"] == 1
    roles = [item["role"] for item in audit["image_order"]]
    assert roles == ["original", "original_crop", "anomaly_map", "reliability_map"]
    assert audit["image_roles"] == {
        "original": 1, "original_crop": 1, "anomaly_map": 1,
        "reliability_map": 1}
    assert audit["images_total"] == 4
    assert len(collect_images(messages)) == 4
    attachments = audit["expert_attachments"]
    assert len(attachments) == 3
    for item in attachments:
        assert item["source"] == "trufor_expert"
        assert item["call_id"] == "trufor"
        assert item["evidence_id"] == evidence_id
        assert item["evidence_turn"] == 1
        assert item["model_turn"] == 1
        assert item["message_index"] > 1
        assert item["visible_path"].startswith(f"evidence/{evidence_id}/")
    assert {item["role"] for item in attachments} == {
        "original_crop", "anomaly_map", "reliability_map"}


def test_trufor_then_pim_keeps_single_original_and_attachment_order(tmp_path):
    result, client, _, _ = _run_controller(
        tmp_path,
        [DEEP_CALL_TRUFOR, DEEP_CALL_PIM, DEEP_FAKE_TAMPERED])
    assert len(client.seen_messages) >= 3
    final_audit = _audits(client)[-1]
    assert final_audit["original_count"] == 1
    assert final_audit["original_occurrences"] == 1
    assert final_audit["images_total"] == len(collect_images(client.seen_messages[-1]))
    roles = [item["role"] for item in final_audit["image_order"]]
    # Original first; TruFor panels in order; then PIM panels in order.
    assert roles == ["original", "original_crop", "anomaly_map",
                     "reliability_map", "original_crop", "anomaly_map"]
    sources = [item["source"] for item in final_audit["expert_attachments"]]
    assert sources == ["trufor_expert"] * 3 + ["pim_expert"] * 2
    evidence_turns = [item["evidence_turn"] for item in final_audit["expert_attachments"]]
    assert evidence_turns == [1, 1, 1, 2, 2]
    # Every call in the session keeps exactly one original and its task.
    for audit in _audits(client):
        assert audit["original_count"] == 1
        assert audit["initial_task_present"] is True
        assert audit["initial_task_matches_mode"] is True
    # Real paths/dataset/sample labels stay out of model-facing text/audit.
    blob = json.dumps({
        "messages": [
            [b.get("text") for b in m["content"] if isinstance(b, dict)]
            if isinstance(m.get("content"), list) else m.get("content")
            for m in client.seen_messages[-1]
        ],
        "audit": final_audit,
    }, ensure_ascii=False)
    assert str(tmp_path) not in blob
    assert "AutoSplice" not in blob
    assert "DEEP_INITIAL_TASK" not in blob


def test_with_image_marker_never_marks_assistant_and_never_duplicates(tmp_path):
    history = [
        {"from": "gpt", "value": "assistant first"},
        {"from": "user", "value": "question"},
        {"from": "user", "value": "second user"},
    ]
    marked = with_image_marker(history)
    assert marked[0] == {"from": "gpt", "value": "assistant first"}
    assert marked[1]["value"].startswith("<image>\n")
    assert marked[2] == {"from": "user", "value": "second user"}
    already = [{"from": "gpt", "value": "a"},
               {"from": "user", "value": "<image>\nquestion"}]
    assert with_image_marker(already) == already
    # Assistant first remains text-only in build_messages.
    image_path = _make_image(tmp_path / "x.png")
    messages = build_messages(image_path, history, system_prompt="s")
    assert messages[1] == {"role": "assistant", "content": "assistant first"}


def test_format_retry_and_controller_correction_keep_initial_user(tmp_path):
    # 1) Client-internal format retry: actual prompt per attempt includes the
    # temporary correction, and context audit stays anchored to initial user.
    image_path = _make_image(tmp_path / "retry.png")
    client = _CapturingQwenClient(
        ["not a protocol output", FAST_FINAL],
        request_mode="fast", max_retries=2, system_prompt="SYS")
    client.generate(image_path, [build_initial_user_message("fast")])
    calls = client.call_log()
    assert len(calls) == 2
    audit0, audit1 = calls[0]["context_audit"], calls[1]["context_audit"]
    assert audit0["initial_task_matches_mode"] is True
    assert audit0["original_count"] == 1
    assert audit0["temporary_feedback"] == []
    assert audit1["initial_task_matches_mode"] is True
    assert audit1["original_count"] == 1
    assert len(audit1["temporary_feedback"]) == 1
    assert "输出格式错误" in audit1["temporary_feedback"][0]
    assert audit1["message_roles"][-1] == "user"
    assert audit1["messages_len"] == 3  # system,user,correction
    assert "输出格式错误" in client.seen_prompts[1]

    # 2) Controller format correction (client max_retries=0): controller
    # appends a correction turn to its persistent conversation; next real
    # model call still starts with initial user + original image.
    result, client2, _, _ = _run_controller(
        tmp_path / "ctrl", ["bad output", FAST_FINAL],
        request_mode="fast", max_retries=0)
    assert len(client2.call_log()) == 2
    for audit in _audits(client2):
        assert audit["initial_task_matches_mode"] is True
        assert audit["original_count"] == 1
    assert client2.call_log()[1]["context_audit"]["initial_task_present"] is True
    trace = json.load(open(result["sft_data_path"], encoding="utf-8"))
    assert trace["conversations"] == result["conversation"]
    assert any("输出格式错误" in str(t.get("value")) for t in trace["conversations"])


def test_last_check_feedback_keeps_initial_user_and_original(tmp_path):
    result, client, _, _ = _run_controller(
        tmp_path,
        [DEEP_FAKE_UNCERTAIN_LOCAL, DEEP_FAKE_UNCERTAIN_LOCAL],
        request_mode="deep", last_check=True)
    # The first Real/.. or Fake/Uncertain with unmeasured local triggers LAST
    # CHECK coverage feedback; the feedback turn must retain the initial user.
    feedback = [t["value"] for t in result["conversation"]
                if t["from"] == "user" and "LAST CHECK" in str(t.get("value"))]
    assert feedback, "expected LAST CHECK feedback in conversation"
    assert len(client.seen_messages) >= 2
    for messages, audit in zip(client.seen_messages, _audits(client)):
        assert messages[1]["role"] == "user"
        assert audit["initial_task_matches_mode"] is True
        assert audit["initial_task_present"] is True
        assert audit["original_count"] == 1
        assert audit["original_image"]["loaded"] is True


def test_forced_conclusion_and_extra_final_only_keep_initial_user(tmp_path, monkeypatch):
    # Forced conclusion: max normal turns=1; first call is a tool call, then
    # budget halting requests a final-only conclusion.
    result_f, client_f, _, _ = _run_controller(
        tmp_path / "forced", [DEEP_CALL_PROBE, DEEP_FAKE_UNCERTAIN_LOCAL],
        request_mode="deep", monkeypatch=monkeypatch, max_turns=1)
    assert result_f["model_turn_count"] >= 2
    assert len(client_f.call_log()) >= 2
    for audit in _audits(client_f):
        assert audit["initial_task_matches_mode"] is True
        assert audit["original_count"] == 1
        assert audit["original_image"]["loaded"] is True

    # Extra final-only: conflict on last normal turn (max_turns=2) -> one
    # extra protocol_mode=final call; all calls still contain initial user.
    result_x, client_x, _, _ = _run_controller(
        tmp_path / "extra",
        [DEEP_CALL_TRUFOR, DEEP_UNCERTAIN_TAMPERED, DEEP_FAKE_TAMPERED],
        request_mode="deep", monkeypatch=monkeypatch, max_turns=2)
    validation = result_x["final_verdict"]["verdict_validation"]
    assert validation["extra_final_only"]["used"] is True
    assert len(client_x.call_log()) >= 3
    assert client_x.call_log()[-1]["protocol_mode"] == "final"
    for audit in _audits(client_x):
        assert audit["initial_task_matches_mode"] is True
        assert audit["original_count"] == 1


def test_serial_vllm_and_shared_client_message_structure_match(tmp_path):
    image_path = _make_image(tmp_path / "same.png")
    region1 = _make_image(tmp_path / "model_original_crop_E-x.png", (10, 10, 10))
    region2 = _make_image(tmp_path / "model_anomaly_map_E-x.png", (20, 20, 20))
    region3 = _make_image(tmp_path / "model_confidence_map_E-x.png", (30, 30, 30))
    history = [
        build_initial_user_message("deep"),
        {"from": "gpt", "value": "<planning></planning><call_trufor></call_trufor>"},
        {"from": "user", "value": '{"evidence_id": "E-x"}',
         "image_paths": [region1, region2, region3],
         "image_meta": [
             {"role": "original_crop", "source": "trufor_expert",
              "call_id": "trufor", "evidence_id": "E-x",
              "visible_path": "evidence/E-x/original_crop.png",
              "evidence_turn": 1, "model_turn": 1},
             {"role": "anomaly_map", "source": "trufor_expert",
              "call_id": "trufor", "evidence_id": "E-x",
              "visible_path": "evidence/E-x/anomaly_map.png",
              "evidence_turn": 1, "model_turn": 1},
             {"role": "reliability_map", "source": "trufor_expert",
              "call_id": "trufor", "evidence_id": "E-x",
              "visible_path": "evidence/E-x/reliability_map.png",
              "evidence_turn": 1, "model_turn": 1},
         ]},
        {"from": "gpt", "value": "<reasoning>done</reasoning>"},
    ]
    serial = QwenVLClient(system_prompt="SYS", request_mode="deep")
    vllm = VLLMHttpQwen3VLClient(
        server_url="http://localhost:1", processor=SimpleNamespace(
            chat_template="", tokenizer=SimpleNamespace(
                convert_tokens_to_ids=lambda token: 151655)),
        system_prompt="SYS", request_mode="deep")
    qwen3 = Qwen3VLClient(system_prompt="SYS", request_mode="deep",
                          local_files_only=True, model_id="x", revision="y")
    m1 = serial._build_messages(image_path, history)
    a1 = serial._last_build_audit
    m2 = vllm._build_messages(image_path, history)
    a2 = vllm._last_build_audit
    m3 = qwen3._build_messages(image_path, history)
    a3 = qwen3._last_build_audit
    assert _roles_in_messages(m1) == _roles_in_messages(m2) == _roles_in_messages(m3)
    assert len(collect_images(m1)) == len(collect_images(m2)) == len(collect_images(m3)) == 4
    assert a1["image_roles"] == a2["image_roles"] == a3["image_roles"]
    assert a1["image_order"] == a2["image_order"] == a3["image_order"]
    assert [x["role"] for x in a1["image_order"]] == [
        "original", "original_crop", "anomaly_map", "reliability_map"]
    assert serial._request_mode == vllm._request_mode == qwen3._request_mode == "deep"
    # Shared-backend session client uses the same builder and audit.
    from mllm.inference_runtime import SessionQwen3VLClient
    backend = SimpleNamespace(
        model_id="x", revision="y", inference_mode="non-thinking",
        dtype_name="bfloat16", processor=SimpleNamespace(),
        supports_thinking=False, loaded_identity={}, model_load_s=0.0)
    shared = SessionQwen3VLClient(
        backend, system_prompt="SYS", max_new_tokens=128,
        session_id="s1", request_mode="deep")
    m4 = shared._build_messages(image_path, history)
    a4 = shared._last_build_audit
    assert _roles_in_messages(m4) == _roles_in_messages(m1)
    assert len(collect_images(m4)) == 4
    assert a4["image_roles"] == a1["image_roles"]
    assert a4["image_order"] == a1["image_order"]


def test_independent_synthesis_keeps_original_first(monkeypatch):
    from state_machine.synthesis_report import prepare_independent_synthesis
    tmp_path = __import__("tempfile").TemporaryDirectory()
    try:
        root = tmp_path.name
        orig = _make_image(os.path.join(root, "original.png"))
        panel = _make_image(os.path.join(root, "artifact.png"))
        final_verdict = {
            "verdict": "Uncertain", "local_manipulation": "Uncertain",
            "certainty": None, "report": "report", "suspicious_regions": [],
            "verdict_status": "model_concluded",
            "whole_image_generation": "Uncertain",
        }
        evidence_chain = [{
            "evidence_id": "E-1", "source": "trufor_expert",
            "call_id": "trufor", "capability": "local_manipulation",
            "status": "measured",
            "artifact_display_map": [{
                "actual": panel, "visible": "evidence/E-1/anomaly_map.png"}],
        }]
        prepared = prepare_independent_synthesis(
            final_verdict=final_verdict,
            final_output='<reasoning>r</reasoning><verdict>{"verdict":"Uncertain"}</verdict>',
            evidence_chain=evidence_chain,
            image_path=orig,
            served_tools=[{"source": "trufor_expert", "tool": "trufor",
                           "capability": "local_manipulation"}],
        )
        images = collect_images(prepared["messages"])
        assert len(images) == 2
        assert prepared["attached_images"][0]["role"] == "original"
        assert prepared["attached_images"][1]["visible_path"] == (
            "evidence/E-1/anomaly_map.png")
        assert prepared["frozen_fields"]["verdict"] == "Uncertain"
    finally:
        tmp_path.cleanup()


def test_vllm_generate_call_log_has_context_audit(tmp_path, monkeypatch):
    image_path = _make_image(tmp_path / "vllm.png")

    class _Proc:
        chat_template = ""

        class tokenizer:
            @staticmethod
            def convert_tokens_to_ids(token):
                return 151655

        def apply_chat_template(self, messages, tokenize=False,
                                add_generation_prompt=True, **kwargs):
            return "<|system|>prompt"

        def __call__(self, text, images=None, return_tensors="pt"):
            import torch
            n = len(images or [])
            ids = [1] + [151655] * n + [3]
            return {
                "input_ids": torch.tensor([ids], dtype=torch.long),
                "attention_mask": torch.ones((1, len(ids)), dtype=torch.long),
                "mm_token_type_ids": torch.tensor([[0] + [1] * n + [0]], dtype=torch.long),
                "pixel_values": torch.zeros((max(1, n), 2), dtype=torch.float32),
                "image_grid_thw": torch.tensor([[1, 2, 4]] * max(1, n), dtype=torch.long),
            }

    class _Resp:
        status_code = 200
        text = ""

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def iter_lines(self, decode_unicode=False):
            for line in [
                'data: ' + json.dumps({"choices": [{"delta": {"content": FAST_FINAL},
                                                   "finish_reason": "stop"}]}),
                'data: ' + json.dumps({"choices": [], "usage": {
                    "prompt_tokens": 3, "completion_tokens": 2}}),
                "data: [DONE]",
            ]:
                yield line.encode()

    client = VLLMHttpQwen3VLClient(
        server_url="http://localhost:1", processor=_Proc(),
        system_prompt="SYS", request_mode="fast")
    client._http.post = lambda *a, **kw: _Resp()
    client.generate(image_path, [build_initial_user_message("fast")],
                    protocol_mode="normal")
    entry = client.call_log()[0]
    audit = entry["context_audit"]
    assert entry["request_mode"] == "fast"
    assert audit["initial_task_present"] is True
    assert audit["initial_task_matches_mode"] is True
    assert audit["original_count"] == 1
    assert audit["images_total"] == 1
    assert audit["input_tokens"] == 3
    assert audit["image_tokens"] == 1


def test_logger_initial_matches_controller_and_model_call_audit(tmp_path):
    result, client, _, _ = _run_controller(
        tmp_path, [DEEP_CALL_PROBE, DEEP_FAKE_UNCERTAIN_LOCAL])
    trace = json.load(open(result["sft_data_path"], encoding="utf-8"))
    assert trace["conversations"][0] == build_initial_user_message("deep")
    assert trace["conversations"] == result["conversation"]
    summary = trace["metadata"].get("context_audit_summary")
    assert summary is not None
    assert summary["all_calls_initial_task_present"] is True
    assert summary["all_calls_original_loaded"] is True
    assert summary["all_calls_original_count_one"] is True
    # every call_log entry contains the structured audit fields
    for entry in client.call_log():
        audit = entry["context_audit"]
        for key in ("model_turn", "attempt", "protocol_mode", "request_mode",
                    "initial_task_present", "original_image", "original_count",
                    "expert_attachments", "expert_attachment_count",
                    "images_total", "image_roles", "prompt_sha256",
                    "input_tokens", "image_tokens"):
            assert key in audit


def test_concurrent_sessions_do_not_mix_original_or_evidence(tmp_path):
    results = {}

    def run_one(name, color, tool):
        sub = tmp_path / name
        img = _make_image(sub / "orig.png", color=color)
        client = _CapturingQwenClient(
            [tool, FAST_FINAL], request_mode="fast", system_prompt="SYS")
        experts = {"probe_dino_expert": _FakeExpert("probe_dino_expert", 0.9),
                   "trufor_expert": _FakeExpert("trufor_expert", 0.9)}
        fsm = ForensicStateMachine(
            client, experts, logger=SessionLogger(sft_dir=str(sub / "traces")),
            request_mode="fast", last_check=False, candidate_exclusion=False)
        res = fsm.run(img, "Fake")
        results[name] = (res, client, color)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(run_one, "s1", (255, 0, 0), DEEP_CALL_PROBE),
            pool.submit(run_one, "s2", (0, 255, 0), DEEP_CALL_TRUFOR),
        ]
        for fut in futures:
            fut.result()
    for name, (res, client, color) in results.items():
        assert res["conversation"][0] == build_initial_user_message("fast")
        for audit in _audits(client):
            assert audit["original_count"] == 1
            assert audit["initial_task_matches_mode"] is True
        # first user image pixel color is this session's image
        first = client.seen_messages[0][1]["content"][0]["image"]
        assert first.getpixel((0, 0)) == color
        # session-specific expert source appears only in its own attachments
        final_audit = _audits(client)[-1]
        sources = {a["source"] for a in final_audit["expert_attachments"]}
        if name == "s1":
            assert sources <= {"probe_dino_expert"}
        else:
            assert "trufor_expert" in sources


def test_original_load_failure_is_explicit_not_recorded_as_delivered(tmp_path):
    missing = str(tmp_path / "does_not_exist.png")
    region = _make_image(tmp_path / "model_anomaly_map_E-1.png")
    messages, audit = build_messages_with_audit(
        missing,
        [build_initial_user_message("deep"),
         {"from": "gpt", "value": "<call_trufor></call_trufor>"},
         {"from": "user", "value": "{}", "image_paths": [region]}],
        system_prompt="SYS", request_mode="deep")
    assert audit["original_loaded"] is False
    assert audit["original_count"] == 0
    assert audit["original_occurrences"] == 0
    assert audit["original_image"]["loaded"] is False
    assert audit["original_image"]["error"] == "image_load_failed"
    assert audit["load_failures"][0]["role"] == "original"
    assert audit["load_failures"][0]["stage"] == "original"
    assert len(collect_images(messages)) == 1  # only the valid evidence image
    assert audit["image_roles"] == {"original": 0, "anomaly_map": 1}


def test_historical_assistant_first_history_before_after_message_structure(tmp_path):
    """Reconstruct old A2-style history (assistant first, no initial user)."""
    image_path = _make_image(tmp_path / "orig.png")
    a = _make_image(tmp_path / "model_anomaly_map_E-1.png", (1, 1, 1))
    r = _make_image(tmp_path / "model_confidence_map_E-1.png", (2, 2, 2))
    c = _make_image(tmp_path / "region_E-1.png", (3, 3, 3))
    old_tail = [
        {"from": "user", "value": '{"evidence_id": "E-1"}',
         "image_paths": [a, r, c]},
        {"from": "gpt", "value": "<reasoning>x</reasoning>"},
    ]
    old_history = [{"from": "gpt", "value": "<call_trufor></call_trufor>"}] + old_tail
    before_messages, before_audit = build_messages_with_audit(
        image_path, old_history, system_prompt="SYS", request_mode="deep")
    assert before_audit["initial_task_present"] is False
    assert before_audit["first_history_role"] == "gpt"
    assert before_audit["original_loaded"] is False
    assert before_audit["expert_attachment_count"] == 3
    assert [x["role"] for x in before_audit["expert_attachments"]] == [
        "anomaly_map", "reliability_map", "candidate_crop"]
    assert len(collect_images(before_messages)) == 3
    # Repaired controller history: initial user first, same tail.
    after_messages, after_audit = build_messages_with_audit(
        image_path, [build_initial_user_message("deep")] + old_history,
        system_prompt="SYS", request_mode="deep")
    assert after_audit["initial_task_present"] is True
    assert after_audit["first_history_role"] == "user"
    assert after_audit["original_loaded"] is True
    assert after_audit["original_count"] == 1
    assert after_audit["expert_attachment_count"] == 3
    assert [x["role"] for x in after_audit["expert_attachments"]] == [
        "anomaly_map", "reliability_map", "candidate_crop"]
    assert len(collect_images(after_messages)) == 4
    assert _roles_in_messages(after_messages) == [
        "system", "user", "assistant", "user", "assistant"]
