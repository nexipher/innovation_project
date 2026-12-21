"""Lightweight CPU tests for §14.162 diagnostic/replay helpers."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_stability_14162 import _scheduler_summary  # noqa: E402
from audit_evidence_14162 import _classify_finding  # noqa: E402
from audit_truncation_14162 import _repeat_metrics  # noqa: E402
from replay_14162_common import (  # noqa: E402
    parse_vllm_logprob_response, reconstruct_messages, token_id_from_vllm,
)


def test_repeat_metrics_detects_degenerate_loop():
    raw = "<reasoning>\n" + ("因为局部编辑工具的测量结果是必要的。" * 20)
    r = _repeat_metrics(raw)
    assert r["degenerate_loop_evidence"] is True
    assert r["max_periodic_repeats"] >= 3

    normal = "<reasoning>\n先检查 PROBE，再检查 TruFor。\n</reasoning>\n<verdict>{}"
    r2 = _repeat_metrics(normal)
    assert r2["degenerate_loop_evidence"] is False


def test_evidence_checker_fp_classification_patterns():
    cases = [
        {"kind": "misattributed_field", "sentence": "TruFor 返回低分（0.1414）且无高响应候选",
         "why": "0.1414 是 trufor_expert 的 raw_metric，不是句子所称的 response"},
        {"kind": "misattributed_field", "sentence": "响应 0.773 且可靠性 0.858",
         "why": "0.773 是 mean_response，不是句子所称的 reliability"},
        {"kind": "fabricated_expert_result", "sentence": "若 pim 返回的证据与 trufor 一致",
         "why": "pim_expert 在本会话没有产生任何 token"},
        {"kind": "unsupported_rule_threshold", "sentence": "c3 响应均低于 0.53",
         "why": "0.53 被写成强档/阈值规则"},
        {"kind": "same_region_citation", "sentence": "PIM 尚未测量，但其高响应区域若与 trufor 重叠",
         "why": "只有 TruFor 来源"},
        {"kind": "misattributed_value", "sentence": "并明确指出：1）PROBE分数位于中间区间",
         "why": "1 是 trufor_expert 的 condition_metadata.region_area_ratio"},
        {"kind": "fabricated_value", "sentence": "与 TruFor 的响应区域高度重叠（mask IoU=0.897）",
         "value": 0.897, "why": "句子给出的数值在本会话的任何 token 中都不存在"},
    ]
    for finding in cases:
        cat, assess, ref = _classify_finding(finding)
        assert assess.startswith("checker_false_positive"), (finding, cat, assess)
        assert ref


def test_reconstruct_messages_excludes_initial_virtual_user(tmp_path):
    img = tmp_path / "sample.png"
    Image.new("RGB", (32, 32), (120, 80, 40)).save(img)
    trace = {
        "image_path": str(img),
        "metadata": {"system_prompt": {"text": "SYS"}, "model_calls": []},
        "conversations": [
            {"from": "user", "value": "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"},
            {"from": "gpt", "value": "<planning>x</planning>\n<call_probe></call_probe>"},
            {"from": "user", "value": "EVIDENCE"},
            {"from": "gpt", "value": "<reasoning>y</reasoning>\n<verdict>{}</verdict>"},
        ],
    }
    m1 = reconstruct_messages(trace, 1, 0)
    assert [x["role"] for x in m1] == ["system", "user"]
    assert m1[0]["content"] == "SYS"
    assert any(b.get("type") == "image" for b in m1[1]["content"])
    m2 = reconstruct_messages(trace, 2, 0)
    assert [x["role"] for x in m2] == ["system", "assistant", "user"]
    assert m2[1]["content"].startswith("<planning>")
    assert m2[2]["content"][-1]["text"] == "EVIDENCE"


def test_vllm_logprob_parser_and_token_id():
    resp = {
        "choices": [{
            "message": {"content": "未"},
            "finish_reason": "stop",
            "logprobs": {"content": [{
                "token": "token_id:38342", "logprob": -0.25,
                "top_logprobs": [
                    {"token": "token_id:38342", "logprob": -0.25},
                    {"token": "token_id:42192", "logprob": -1.25},
                ],
            }]},
        }],
        "usage": {"prompt_tokens": 123, "completion_tokens": 1, "total_tokens": 124},
    }
    out = parse_vllm_logprob_response(resp)
    assert out["prompt_tokens"] == 123
    assert out["chosen"]["token_id"] == 38342
    assert out["top"][1]["token_id"] == 42192
    assert out["top"][0]["logprob"] == -0.25
    assert token_id_from_vllm("token_id:57") == 57
    assert token_id_from_vllm(12) == 12


def test_scheduler_summary_overlap(tmp_path):
    events = [
        {"schema": "perf_session_14156/1", "event": "session_start", "session_id": "s1", "t": 100.0},
        {"schema": "perf_session_14156/1", "event": "session_start", "session_id": "s2", "t": 100.1},
        {"schema": "perf_vllm_submit_14162/1", "event": "request_submit", "session_id": "s1",
         "kind": "investigation", "call_index": 1, "attempt": 0, "protocol_mode": "normal",
         "t_submit": 100.2, "input_tokens": 10, "image_tokens": 1, "images_attached": 1,
         "max_tokens": 2048, "thread": 1},
        {"schema": "perf_vllm_submit_14162/1", "event": "request_submit", "session_id": "s2",
         "kind": "investigation", "call_index": 1, "attempt": 0, "protocol_mode": "normal",
         "t_submit": 100.3, "input_tokens": 10, "image_tokens": 1, "images_attached": 1,
         "max_tokens": 2048, "thread": 2},
        {"schema": "perf_call_14156/1", "session_id": "s1", "kind": "investigation",
         "call_index": 1, "attempt": 0, "start_t": 100.19, "t_submit": 100.2, "end_t": 102.0,
         "input_tokens": 10, "vllm_cached_prompt_tokens": 5, "ttft_s": 0.2,
         "elapsed_total_s": 1.8, "generated_tokens": 4, "vllm_finish_reason": "stop"},
        {"schema": "perf_call_14156/1", "session_id": "s2", "kind": "investigation",
         "call_index": 1, "attempt": 0, "start_t": 100.29, "t_submit": 100.3, "end_t": 102.5,
         "input_tokens": 10, "vllm_cached_prompt_tokens": 0, "ttft_s": 0.2,
         "elapsed_total_s": 2.2, "generated_tokens": 4, "vllm_finish_reason": "stop"},
    ]
    (tmp_path / "perf_calls.jsonl").write_text(
        "\n".join(json.dumps(x) for x in events) + "\n", encoding="utf-8")
    s = _scheduler_summary(tmp_path, {})
    assert s["submissions_n"] == 2
    assert s["submit_events_unmatched_to_calls_n"] == 0
    assert s["max_concurrent_requests"] == 2
    assert s["requests_with_overlap_n"] == 1
    seq = s["submission_sequence"]
    assert seq[0]["active_n_at_submit"] == 0
    assert seq[1]["active_n_at_submit"] == 1
