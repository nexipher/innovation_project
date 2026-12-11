"""Qwen3-VL-Thinking adaptation: template style and formal-answer separation."""

from __future__ import annotations

from mllm.qwen3_client import (
    MODEL_ID,
    MODEL_ID_THINKING,
    MODEL_REVISION,
    MODEL_REVISION_THINKING,
    GenerationMonitor,
    Qwen3VLClient,
    repetition_diagnostics,
    split_thinking_answer,
    thinking_template_style,
)

INSTRUCT_TEMPLATE = "<|im_start|>assistant\n"


def test_thinking_template_styles_are_distinguished():
    assert thinking_template_style(INSTRUCT_TEMPLATE) == "none"
    assert thinking_template_style(
        "{% if enable_thinking %}<think>{% endif %}") == "switch"
    assert thinking_template_style(
        "<|im_start|>assistant\n<think>\n") == "always"


def test_formal_answer_excludes_thinking_tags_and_examples():
    full = (
        "The model is considering <call_probe> and a draft verdict Fake.\n"
        "It should not execute that call yet.\n</think>\n"
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_probe></call_probe>")
    thinking, final = split_thinking_answer(full, "thinking")
    assert "<call_probe>" in thinking
    assert "draft verdict Fake" in thinking
    assert final.startswith("<planning>")
    assert "<call_probe>" in final
    assert "draft verdict" not in final


def test_missing_closing_think_returns_empty_formal_answer_for_retry():
    thinking, final = split_thinking_answer(
        "still reasoning and never closed the think block", "thinking")
    assert thinking
    assert final == ""


def test_non_thinking_text_is_returned_verbatim():
    text = "<reasoning>brief</reasoning>\n<verdict>{\"verdict\": \"Real\"}</verdict>"
    thinking, final = split_thinking_answer(text, "non-thinking")
    assert thinking == ""
    assert final == text


def test_variant_identity_records_the_official_checkpoint_and_revision():
    instruct = Qwen3VLClient()
    thinking = Qwen3VLClient(model_variant="thinking")
    assert instruct.identity()["checkpoint"] == MODEL_ID
    assert instruct.identity()["revision"] == MODEL_REVISION
    assert instruct.name == "Qwen3-VL-8B-Instruct"
    assert thinking.identity()["checkpoint"] == MODEL_ID_THINKING
    assert thinking.identity()["revision"] == MODEL_REVISION_THINKING
    assert thinking.identity()["model_variant"] == "thinking"
    assert thinking.name == "Qwen3-VL-8B-Thinking"


def test_repetition_diagnostics_flags_repeated_segments():
    text = ("这是一段足够长的重复诊断文本，用来观察模型是否陷入循环。\n" * 4)
    stats = repetition_diagnostics(text)
    assert stats["max_segment_repeat"] >= 3
    assert stats["suspected"] is True
    assert repetition_diagnostics("短句。\n" * 2)["suspected"] is False


def test_generation_monitor_logs_every_1024_tokens_and_can_timeout():
    import time
    import torch

    events = []
    monitor = GenerationMonitor(
        prompt_tokens=10, deadline=time.monotonic() + 60,
        callback=events.append, think_end_id=151668, interval=1024)
    ids = torch.ones((1, 10 + 1024), dtype=torch.long)
    assert monitor(ids, None) is False
    assert events and events[0]["generated_tokens"] == 1024
    assert events[0]["phase"] == "thinking"

    timeout_events = []
    timeout = GenerationMonitor(
        prompt_tokens=0, deadline=time.monotonic() - 1,
        callback=timeout_events.append, think_end_id=151668)
    ids = torch.ones((1, 4), dtype=torch.long)
    assert timeout(ids, None) is True
    assert timeout.timed_out is True
    assert timeout_events[-1]["event"] == "timeout"


def test_sampling_parameters_are_recorded_in_identity():
    client = Qwen3VLClient(
        model_variant="thinking", inference_mode="thinking",
        do_sample=True, temperature=0.6, top_p=0.95, top_k=20,
        repetition_penalty=1.0, presence_penalty=0.0, seed=1234,
        max_new_tokens=16384)
    generation = client.identity()["generation"]
    assert generation["temperature"] == 0.6
    assert generation["do_sample"] is True
    assert generation["top_p"] == 0.95
    assert generation["top_k"] == 20
    assert generation["presence_penalty"] == 0.0
    assert generation["seed"] == 1234
    assert generation["max_new_tokens"] == 16384
