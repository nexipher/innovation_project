"""§14.141 independent post-verdict synthesis regression tests."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from mllm.message_builder import (
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
    build_forensic_prompt,
)
from mllm.qwen3_client import Qwen3VLClient
from state_machine.controller import ForensicStateMachine
from state_machine.synthesis_report import prepare_independent_synthesis
from utils.logger import SessionLogger


class _Expert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name: str, score: float, with_map=False):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score
        self._map = None
        self._conf = None
        if with_map:
            anomaly = np.zeros((64, 64), dtype=np.float32)
            anomaly[20:40, 20:40] = score
            self._map = anomaly
            self._conf = np.full((64, 64), 0.8, dtype=np.float32)

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon=f"mock score {self.score:.2f}.",
            reasoning="deterministic mock.",
            strength=self.score,
            source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Real",
            interpretation_text="mock.",
            raw_metric=self.score,
        )

    def delivered_maps(self):
        return {"map": self._map, "conf": self._conf}


class _SynthClient:
    """Scripted investigation model plus independent report interface."""

    def __init__(self, responses, report_mode="ok", report_text="独立综合说明正文。"):
        self._responses = list(responses)
        self._index = 0
        self.report_mode = report_mode
        self.report_text = report_text
        self.generate_calls = []
        self.report_calls = []
        self.report_log_entries = []
        self._call_log_entries = []

    def generate(self, image_path, history, protocol_mode="normal"):
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        self.generate_calls.append(list(history))
        entry = {
            "turn": len(self._call_log_entries) + 1,
            "attempt": 0,
            "valid": True,
            "raw_output": value,
            "input_stats": {"input_tokens": 11},
            "generation_stats": {
                "generated_tokens": 7, "prompt_tokens": 11,
                "truncated": False, "max_new_tokens": 2048},
        }
        self._call_log_entries.append(entry)
        return value

    def reset(self):
        self._index = 0
        self.generate_calls = []
        self.report_calls = []
        self.report_log_entries = []
        self._call_log_entries = []

    def call_log(self):
        return [dict(item) for item in self._call_log_entries]

    def report_log(self):
        return [dict(item) for item in self.report_log_entries]

    def generate_independent_report(self, messages, max_new_tokens=1024):
        self.report_calls.append({
            "messages": messages,
            "max_new_tokens": max_new_tokens,
            "generate_calls_so_far": len(self.generate_calls),
        })
        if self.report_mode == "raise":
            raise RuntimeError("synthesis inference failed")
        if self.report_mode == "failed":
            return {
                "status": "failed", "failure_reason": "inference_error",
                "error": "forced failure", "raw_output": "",
                "output_text": "", "call_attempts": 1,
                "retry_count": 0, "input_stats": {},
                "generation_stats": {},
            }
        if self.report_mode == "empty":
            return {
                "status": "completed", "raw_output": "",
                "output_text": "", "call_attempts": 1,
                "retry_count": 0, "input_stats": {},
                "generation_stats": {},
            }
        text = self.report_text
        record = {
            "status": "completed",
            "raw_output": text,
            "output_text": text,
            "max_new_tokens": max_new_tokens,
            "parser_protocol_used": False,
            "retry_count": 0,
            "call_attempts": 1,
            "prompt_text": "SYNTH_PROMPT_TEXT",
            "prompt_sha256": "abc123",
            "images_attached": 2,
            "input_stats": {"input_tokens": 321, "image_tokens": 44,
                            "pil_images_attached": 2},
            "generation_stats": {"generated_tokens": 88,
                                 "prompt_tokens": 321,
                                 "max_new_tokens": max_new_tokens,
                                 "truncated": False},
            "elapsed_s": 0.012,
        }
        self.report_log_entries.append(dict(record))
        return record

    @property
    def name(self):
        return "synth-scripted"

    @property
    def mode(self):
        return "scripted"


CALL_TRUFOR = ("<planning>\nSuspected Region: none\n</planning>\n"
               "<call_trufor></call_trufor>")

VERDICT_FAKE_NO_SYNTH = (
    '<reasoning>TruFor 已测量，局部证据支持编辑；PIM 未调用，因为现有局部'
    '证据已足以支持结论。</reasoning>\n'
    '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
    '"suspicious_regions": [], "certainty": "High", '
    '"primary_evidence": ["trufor"], "report": "局部证据支持篡改。"}</verdict>')

VERDICT_FAKE_OLD_SYNTH = VERDICT_FAKE_NO_SYNTH.replace(
    '"report": "局部证据支持篡改。"',
    '"synthesis": "旧的一轮综合说明。", "report": "局部证据支持篡改。"')

VERDICT_UNCERTAIN = (
    '<reasoning>局部证据有限，总体证据不足。</reasoning>\n'
    '<verdict>{"verdict": "Uncertain", "local_manipulation": "Uncertain", '
    '"suspicious_regions": [], "certainty": null, '
    '"primary_evidence": [], "report": "证据不足。"}</verdict>')

FAST_FAKE = ('<reasoning>证据支持伪造。</reasoning>\n<verdict>'
             '{"verdict": "Fake", "report": "证据支持伪造。"}</verdict>')


def _experts(with_probe=True):
    experts = {"trufor_expert": _Expert("trufor_expert", 0.9, with_map=True)}
    if with_probe:
        experts["probe_dino_expert"] = _Expert("probe_dino_expert", 0.8)
    return experts


def _run(tmp_path, client, responses=None, *, mode="deep", experts=None):
    path = tmp_path / "sample_secret_name.jpg"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    tag = f"traces_{mode}_{client.report_mode}"
    fsm = ForensicStateMachine(
        client,
        experts or _experts(with_probe=False),
        logger=SessionLogger(sft_dir=str(tmp_path / tag)),
        request_mode=mode,
        last_check=False,
        candidate_exclusion=False,
    )
    return fsm.run(str(path), "Fake")


# ---------------------------------------------------------------------------
# Prompt / investigation verdict contract
# ---------------------------------------------------------------------------

def test_investigation_deep_prompt_has_no_synthesis_requirement_but_keeps_unused_expert_basis():
    prompt = build_forensic_prompt(("probe", "trufor", "pim"),
                                   request_mode="deep")
    assert '"synthesis"' not in prompt
    assert "DEEP MODE SYNTHESIS" not in prompt
    assert "DEEP MODE REPORT BASIS" in prompt
    assert "served tool that was not called" in prompt
    # Existing verdict schema fields remain.
    for field in ('"verdict"', '"local_manipulation"', '"certainty"',
                  '"primary_evidence"', '"report"', '"suspicious_regions"'):
        assert field in prompt


def test_verdict_without_synthesis_closes_normally_and_triggers_no_rewrite(tmp_path):
    client = _SynthClient([CALL_TRUFOR, VERDICT_FAKE_NO_SYNTH],
                          report_text="独立生成的综合鉴伪说明。")
    result = _run(tmp_path, client)
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["synthesis"] == "独立生成的综合鉴伪说明。"
    assert final["independent_synthesis"]["status"] == "completed"
    assert result["model_turn_count"] == 2
    assert len(client.generate_calls) == 2
    assert not any("深判综合说明检查" in turn.get("value", "")
                   for turn in result["conversation"])
    assert not any("synthesis missing" in str(issue)
                   for issue in final.get("joint_verdict_issues") or [])


def test_existing_old_verdict_with_synthesis_still_parses_and_independent_output_wins(tmp_path):
    client = _SynthClient([CALL_TRUFOR, VERDICT_FAKE_OLD_SYNTH],
                          report_text="新独立综合说明。")
    result = _run(tmp_path, client)
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert final["synthesis"] == "新独立综合说明。"
    assert final["synthesis"] != "旧的一轮综合说明。"
    assert isinstance(final["synthesis"], str)


# ---------------------------------------------------------------------------
# Flow, freeze and cost separation
# ---------------------------------------------------------------------------

def test_independent_synthesis_runs_after_verdict_and_preserves_frozen_fields(tmp_path):
    client = _SynthClient([CALL_TRUFOR, VERDICT_FAKE_NO_SYNTH],
                          report_text="冻结之后生成的独立说明。")
    experts = _experts(with_probe=False)
    experts["pim_expert"] = _Expert("pim_expert", 0.4, with_map=True)
    result = _run(tmp_path, client, experts=experts)
    final = result["final_verdict"]
    record = final["independent_synthesis"]
    assert len(client.report_calls) == 1
    call = client.report_calls[0]
    # Called only after the investigation turns completed.
    assert call["generate_calls_so_far"] == 2
    assert call["max_new_tokens"] == 1024
    messages = call["messages"]
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    # Multimodal input carries original image + delivered valid expert images.
    blocks = messages[1]["content"]
    image_blocks = [b for b in blocks if b.get("type") == "image"]
    assert len(image_blocks) >= 2
    text = "\n".join(b.get("text", "") for b in blocks
                     if b.get("type") == "text")
    assert "【最终判断】" in text
    assert "TruFor" in text and "PIM" in text
    assert "调查推理依据" in text
    assert "局部编辑" in text
    assert "C1" not in text and "c1" not in text
    assert "local_manipulation" not in text
    assert "bbox" not in text.lower()
    assert "冻结" not in text
    # Frozen effective fields remain identical to the record snapshot.
    frozen = record["frozen_fields"]
    assert frozen["verdict"] == final["verdict"] == "Fake"
    assert frozen["local_manipulation"] == final["local_manipulation"] == "Tampered"
    assert frozen["certainty"] == final["certainty"] == "High"
    assert frozen["report"] == final["report"]
    assert frozen["suspicious_regions"] == final["suspicious_regions"]
    assert frozen["reasoning"] == "TruFor 已测量，局部证据支持编辑；PIM 未调用，因为现有局部证据已足以支持结论。"
    assert record["frozen_fields_preserved"] is True
    assert record["evidence_chain_preserved"] is True
    assert final["synthesis_check"]["status"] == "pass"
    # Separate logs and stage statistics.
    assert len(final["independent_synthesis"]["actual_input"]["images"]) >= 2
    assert final["independent_synthesis"]["input_tokens"] == 321
    assert final["independent_synthesis"]["generated_tokens"] == 88
    assert final["stage_timing"]["investigation_elapsed_s"] >= 0
    assert final["stage_timing"]["synthesis_elapsed_s"] >= 0
    assert final["stage_timing"]["total_elapsed_s"] >= final["stage_timing"]["investigation_elapsed_s"]
    trace = json.loads(Path(result["sft_data_path"]).read_text(encoding="utf-8"))
    meta = trace["metadata"]
    assert len(meta["model_calls"]) == 2
    assert len(meta["independent_synthesis_calls"]) == 1
    assert meta["investigation_stage"]["model_call_attempts"] == 2
    assert meta["synthesis_stage"]["call_attempts"] == 1
    assert meta["synthesis_stage"]["max_new_tokens"] == 1024
    assert result["model_turn_count"] == 2
    assert result["expert_call_count"] == 1


def test_synthesis_text_never_mutates_verdict_or_evidence(tmp_path):
    first = _SynthClient([CALL_TRUFOR, VERDICT_FAKE_NO_SYNTH],
                         report_text="第一种独立说明。")
    second = _SynthClient([CALL_TRUFOR, VERDICT_FAKE_NO_SYNTH],
                          report_text="完全不同的第二种说明。")
    r1 = _run(tmp_path, first)
    r2 = _run(tmp_path, second)
    protected = ("verdict", "local_manipulation", "certainty", "report",
                 "suspicious_regions", "whole_image_generation", "conclusion",
                 "evidence_check", "tool_status")
    for key in protected:
        assert r1["final_verdict"].get(key) == r2["final_verdict"].get(key)
    frozen = r1["final_verdict"]["independent_synthesis"]["frozen_fields"]
    for key in ("verdict", "local_manipulation", "certainty", "report",
                "suspicious_regions"):
        assert r1["final_verdict"].get(key) == frozen.get(key)
    assert r1["final_verdict"]["independent_synthesis"][
        "frozen_fields_preserved"] is True
    assert [t.get("evidence_id") for t in r1["evidence_chain"]] == [
        t.get("evidence_id") for t in r2["evidence_chain"]]
    assert r1["final_verdict"]["synthesis"] != r2["final_verdict"]["synthesis"]


def test_uncertain_verdict_still_gets_independent_synthesis(tmp_path):
    client = _SynthClient([CALL_TRUFOR, VERDICT_UNCERTAIN],
                          report_text="证据有限，冻结裁决保持不确定。")
    result = _run(tmp_path, client)
    final = result["final_verdict"]
    assert final["verdict"] == "Uncertain"
    assert len(client.report_calls) == 1
    assert final["synthesis"] == "证据有限，冻结裁决保持不确定。"
    assert final["independent_synthesis"]["status"] == "completed"
    assert result["model_turn_count"] == 2


# ---------------------------------------------------------------------------
# Failure / invalid verdict / fast mode
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode,reason", [
    ("raise", "inference_error"),
    ("failed", "inference_error"),
    ("empty", "empty_output"),
])
def test_synthesis_failure_preserves_original_verdict(tmp_path, mode, reason):
    client = _SynthClient([CALL_TRUFOR, VERDICT_FAKE_NO_SYNTH], report_mode=mode)
    result = _run(tmp_path, client)
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert final["local_manipulation"] == "Tampered"
    assert final["certainty"] == "High"
    assert final["report"].endswith("局部证据支持篡改。")
    assert final["synthesis"] == ""
    record = final["independent_synthesis"]
    assert record["status"] == "failed"
    assert record["failure_reason"] == reason
    assert record["frozen_fields_preserved"] is True
    assert final["synthesis_check"]["status"] == "failed"
    assert result["model_turn_count"] == 2
    assert len(client.report_calls) == 1


def test_invalid_verdict_skips_synthesis_and_records_state(tmp_path):
    client = _SynthClient([CALL_TRUFOR, VERDICT_FAKE_NO_SYNTH])
    fsm = ForensicStateMachine(
        client, _experts(with_probe=False),
        logger=SessionLogger(sft_dir=str(tmp_path / "traces_skip")),
        request_mode="deep", last_check=False, candidate_exclusion=False)
    final = {
        "verdict": "Uncertain", "verdict_status": "no_parseable_conclusion",
        "local_manipulation": "Uncertain", "certainty": None,
        "report": "分析过程异常终止，无法做出确定结论。",
        "suspicious_regions": [],
    }
    record, text = fsm._run_independent_synthesis(
        str(tmp_path / "x.jpg"), "", final, [], {}, set(), None)
    assert text == ""
    assert record["status"] == "skipped_invalid_verdict"
    assert record["skipped_reason"] == "no_parseable_conclusion"
    assert record["call_attempts"] == 0
    assert client.report_calls == []

    failed_final = {
        "verdict": "Fake", "verdict_status": "model_concluded",
        "local_manipulation": "Tampered", "certainty": "High",
        "report": "局部证据支持篡改。",
        "verdict_validation_failed": True, "suspicious_regions": [],
    }
    record2, text2 = fsm._run_independent_synthesis(
        str(tmp_path / "x.jpg"), VERDICT_FAKE_NO_SYNTH, failed_final,
        [], {}, set(), None)
    assert text2 == ""
    assert record2["status"] == "skipped_invalid_verdict"
    assert record2["skipped_reason"] == "verdict_validation_failed"
    assert client.report_calls == []


def test_fast_mode_never_triggers_independent_synthesis(tmp_path):
    client = _SynthClient([FAST_FAKE])
    result = _run(tmp_path, client, mode="fast",
                  experts={"probe_dino_expert": _Expert("probe_dino_expert", 0.8)})
    final = result["final_verdict"]
    assert final["verdict"] == "Fake"
    assert client.report_calls == []
    assert "independent_synthesis" not in final
    assert "stage_timing" not in final
    assert len(client.generate_calls) == 1


# ---------------------------------------------------------------------------
# Client interface and input builder
# ---------------------------------------------------------------------------

def test_qwen3_independent_report_uses_1024_and_separate_log_without_mutating_state():
    client = Qwen3VLClient(
        system_prompt="INVESTIGATION_PROMPT", inference_mode="non-thinking",
        dtype="bfloat16", do_sample=False, temperature=0.0,
        max_new_tokens=2048)
    client._ensure_loaded = lambda: None
    seen = {}

    def fake_inference(messages, max_new_tokens=None):
        seen["messages"] = messages
        seen["max_new_tokens"] = max_new_tokens
        client.last_prompt_text = "REPORT_PROMPT"
        client.last_prompt_image_count = 2
        client.last_input_stats = {"input_tokens": 120, "image_tokens": 8,
                                   "pil_images_attached": 2}
        client.last_generation_stats = {
            "generated_tokens": 33, "prompt_tokens": 120,
            "max_new_tokens": max_new_tokens, "truncated": False}
        return "  独立中文报告正文。  "

    client._inference = fake_inference
    sentinel = ("INV_PROMPT", 1, {"input_tokens": 9}, {"generated_tokens": 2})
    (client.last_prompt_text, client.last_prompt_image_count,
     client.last_input_stats, client.last_generation_stats) = sentinel
    record = client.generate_independent_report(
        [{"role": "user", "content": "ctx"}], max_new_tokens=1024)
    assert seen["max_new_tokens"] == 1024
    assert record["status"] == "completed"
    assert record["raw_output"] == "独立中文报告正文。"
    assert record["output_text"] == "独立中文报告正文。"
    assert record["max_new_tokens"] == 1024
    assert record["generation_stats"]["max_new_tokens"] == 1024
    assert record["parser_protocol_used"] is False
    assert client.call_log() == []
    assert len(client.report_log()) == 1
    assert client._max_new_tokens == 2048
    assert client.system_prompt == "INVESTIGATION_PROMPT"
    # Investigation-stage last_* values are restored.
    assert (client.last_prompt_text, client.last_prompt_image_count,
            client.last_input_stats, client.last_generation_stats) == sentinel
    # Failure is returned as a status record, not an exception.
    def fail_inference(messages, max_new_tokens=None):
        raise RuntimeError("boom")
    client._inference = fail_inference
    failed = client.generate_independent_report([], max_new_tokens=1024)
    assert failed["status"] == "failed"
    assert failed["failure_reason"] == "inference_error"
    assert "boom" in failed["error"]
    assert len(client.report_log()) == 2
    client.reset()
    assert client.report_log() == []


def test_independent_synthesis_prompt_is_natural_and_scope_aware():
    prompt = INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    for name in ("PROBE", "TruFor", "PIM"):
        assert name in prompt
    assert "总体判断为真实表示未发现足够的整图生成或局部编辑证据" in prompt
    assert "总体判断为假" in prompt
    assert "存在整图 AI 生成或局部编辑证据" in prompt
    assert "真实拍摄的图片经局部编辑也应总体判断为假" in prompt
    assert "当前证据不足以确定总体真实性" in prompt
    assert "存在局部编辑证据表示局部专家证据支持编辑" in prompt
    assert "未发现足以支持局部编辑的证据表示证据不足" in prompt
    assert "不必凑字数" in prompt
    assert "只反映整图 AI 生成倾向" in prompt
    assert "局部未发现异常不能进一步证明整图由 AI 生成" in prompt
    assert "不能互相证明" in prompt
    assert "一般化经验" in prompt
    assert "区分 TruFor 图级异常分数、异常图全图峰值、区域平均响应、区域峰值和同区可靠性" in prompt
    assert "不得把图级分数或全图峰值当作区域响应" in prompt
    assert "没有独立可靠性分数" in prompt
    assert "肉眼不可见" in prompt and "原图无明显视觉异常" in prompt
    assert "未经证实的操作词" in prompt
    assert "不猜测修改方式" in prompt
    assert "不要写‘添加水印’或猜测水印、自然元素的加入方式" in prompt
    assert "区分未调用、调用失败、已测量但证据不足" in prompt
    assert "未调用某专家" in prompt
    assert "若最终局部判断为存在局部编辑证据" in prompt
    assert "若最终局部判断为尚不确定" in prompt
    assert "不得写成并非整图由 AI 生成" in prompt
    assert "不要输出任何内部编号" in prompt
    for forbidden in ("c1", "bbox", "local_manipulation", "强候选标准",
                      "裁决冻结", "冻结"):
        assert forbidden not in prompt

def test_prepare_synthesis_input_is_anonymous_final_only_and_maps_visual_evidence(tmp_path):
    original = tmp_path / "secret_sample_dataset_name.jpg"
    Image.new("RGB", (64, 64), (10, 20, 30)).save(original)
    artifact = tmp_path / "artifact.png"
    Image.new("RGB", (32, 32), (40, 50, 60)).save(artifact)
    token = {
        "evidence_id": "E-local1",
        "source": "trufor_expert",
        "call_id": "trufor",
        "capability": "local_manipulation",
        "evidence_name": "mock_local",
        "status": "measured",
        "raw_metric": 0.42,
        "threshold": 0.5,
        "phenomenon": "mock local score",
        "reasoning": "mock",
        "counter_explanation": "mock limitation",
        "map_stats": {"anomaly_peak": 0.91,
                      "anomaly_peak_normalized_1000": [100, 200],
                      "high_response_fraction": 0.01,
                      "confidence_mean": 0.75,
                      "low_confidence_fraction": 0.01},
        "model_image_layout": {
            "original_crop": {
                "title": "Original image — high-response crop",
                "region_normalized_1000": [100, 200, 300, 400]},
        },
        "artifact_display_map": [{
            "actual": str(artifact),
            "visible": "evidence/E-local1/original_crop.png",
        }],
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [100, 200, 300, 400],
            "sources": ["trufor"],
            "mean_response": 0.86,
            "area_fraction": 0.02,
            "reliability": 0.7,
            "per_source": {"trufor": {
                "bbox_normalized_1000": [100, 200, 300, 400],
                "evidence_id": "E-local1",
                "mean_response": 0.86,
                "area_fraction": 0.02,
                "reliability": 0.7,
            }},
        }],
    }
    final_verdict = {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "certainty": "Medium",
        "report": "工具状态：已测量 trufor(E-local1)；未调用 pim。 最终有效报告文本。",
        "suspicious_regions": [{
            "bbox": [100, 200, 300, 400],
            "reason": "TruFor 在 c1（bbox [100, 200, 300, 400]）发现响应与结构不一致，局部判断需结合原图。",
            "evidence": ["E-local1"],
            "scope": "local_candidate",
        }],
        "last_check_unresolved": [{
            "code": "unresolved_case", "message": "仍有疑点未解决"}],
    }
    final_output = (
        "<reasoning>TruFor 已测量；PIM 未调用，因为 TruFor 证据已经足够。</reasoning>\n"
        "<verdict>{\"verdict\": \"Fake\"}</verdict>")
    served = [
        {"tool": "probe", "source": "probe_dino_expert",
         "capability": "whole_image_origin"},
        {"tool": "trufor", "source": "trufor_expert",
         "capability": "local_manipulation"},
        {"tool": "pim", "source": "pim_expert",
         "capability": "local_manipulation"},
    ]
    prepared = prepare_independent_synthesis(
        final_verdict, final_output, [token], str(original), served,
        measured_sources={"trufor_expert": "E-local1"},
        failed_sources=set(), halting_reason="model_concluded")
    context = prepared["context_text"]
    assert "最终有效报告文本。" in context
    assert "TruFor 已测量" in context
    assert "未调用 PIM" in context
    assert "PIM 未调用，因为 TruFor 证据已经足够" in context
    assert "依据：TruFor 的局部检测" in context
    assert "仍有疑点未解决" in context
    assert "E-local1" not in context  # internal evidence id not in model text
    assert "c1" not in context
    assert "工具状态" not in context
    assert "bbox" not in context.lower()
    assert "local_manipulation" not in context
    assert "冻结" not in context
    assert "强候选" not in context
    assert "[100, 200, 300, 400]" not in context
    # V3 label semantics and measurement authority.
    assert "总体判断为假，存在整图 AI 生成或局部编辑证据" in context
    assert "局部判断：存在局部编辑证据" in context
    assert "非真实拍摄" not in context
    assert "判断口径：" in context
    assert "真实拍摄的图片经局部编辑也应总体判断为假" in context
    assert "专家数值、响应位置、同区可靠性、专家归属和实际调用状态" in context
    assert "仅用于理解裁决理由" in context
    assert "以【专家检测事实】【局部区域测量汇总】" in context
    assert "调查阶段文字说明" in context
    assert "【写作检查】" in context
    assert "不要写添加、替换、微调、重绘、拼接、合成、后期处理" in context
    assert "【关键测量核对】" in context
    assert "图级异常原始分数" in context
    assert "区域平均响应" in context
    assert "同区可靠性 0.700" in context
    assert "异常图全图峰值" in context
    assert "未提供逐候选区域峰值" in context
    assert "状态区分：未调用表示没有该专家的测量" in context
    assert "cannot" not in context.lower()
    assert "secret_sample_dataset_name" not in context
    # Anonymous visible path mapping is preserved in metadata and images.
    refs = prepared["mapping"]["evidence_refs"]
    assert refs[0]["ref"] == "证据1"
    assert refs[0]["evidence_id"] == "E-local1"
    assert refs[0]["visible_paths"] == ["evidence/E-local1/original_crop.png"]
    roles = [item["role"] for item in prepared["attached_images"]]
    assert roles == ["original", "original_crop"]
    assert prepared["attached_images"][0]["visible_path"] == "original_image"
    assert prepared["attached_images"][1]["visible_path"] == (
        "evidence/E-local1/original_crop.png")
    assert "TruFor" in prepared["attached_images"][1]["caption"]
    assert "局部原始画面" in prepared["attached_images"][1]["caption"]
    assert prepared["frozen_fields"]["report"].startswith("工具状态：")


def test_synthesis_label_normalization_uses_overall_fake_semantics():
    from state_machine.synthesis_report import (
        SYNTHESIS_CONTEXT_VERSION,
        _naturalize_text,
    )
    assert SYNTHESIS_CONTEXT_VERSION == "natural_report_v3"
    out = _naturalize_text(
        "整体判断为 Fake，局部判断为 Not tampered；局部 manipulation 为 "
        "Tampered。manipulation_anomaly_score=0.7992；证据强度为 false；"
        "局部存在局部编辑证据。",
        {}, {})
    assert "非真实拍摄" not in out
    assert "整体判断为假" in out
    assert "未发现足以支持局部编辑的证据" in out
    assert "局部判断" in out
    assert "存在局部编辑证据" in out
    assert "图级异常分数" in out
    assert "manipulation" not in out.lower()
    assert "manipulation_anomaly_score" not in out
    assert "false" not in out.lower()
