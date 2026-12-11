"""Qwen3-VL-Thinking adaptation: template style and formal-answer separation."""

from __future__ import annotations

from mllm.qwen3_client import (
    MODEL_ID,
    MODEL_ID_THINKING,
    MODEL_REVISION,
    MODEL_REVISION_THINKING,
    Qwen3VLClient,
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
