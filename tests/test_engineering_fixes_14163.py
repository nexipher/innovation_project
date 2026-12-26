"""§14.163 engineering fixes: evidence checker, format taxonomy, repair, retry."""
from __future__ import annotations

import json

import pytest
from mllm.qwen_client import QwenVLClient
from state_machine.controller import (
    ForensicStateMachine,
    _same_region_citation_findings,
)
from tests.test_controller import FAKE_PATH, _build_experts
from utils.evidence_ledger import Ledger
from utils.format_quality import detect_degenerate_repetition
from utils.logger import SessionLogger
from utils.parser import Parser

pytestmark = pytest.mark.core

COMPLETE_JSON = {
    "verdict": "Fake",
    "local_manipulation": "Tampered",
    "suspicious_regions": [{"bbox": [361, 477, 578, 672],
                            "reason": "两位专家响应重叠，纹理不一致",
                            "evidence": ["E-T", "E-P"]}],
    "certainty": "High",
    "primary_evidence": ["E-T", "E-P"],
    "report": "局部区域存在两位专家同区高响应，支持局部 Tampered。",
}
COMPLETE_VERDICT = (
    "<reasoning>两位专家响应重叠，结论为局部篡改。</reasoning>\n"
    "<verdict>" + json.dumps(COMPLETE_JSON, ensure_ascii=False) + "</verdict>"
)


def _trufor_token():
    return {
        "source": "trufor_expert", "evidence_id": "E-T",
        "raw_metric": 0.73, "strength": 0.73, "threshold": 0.5,
        "measurement_scope": "global",
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [0, 0, 100, 100],
            "mean_response": 0.85, "reliability": 0.92,
            "area_fraction": 0.12, "high_response_pixels": 100,
            "per_source": {"trufor": {
                "mean_response": 0.85, "reliability": 0.92,
                "area_fraction": 0.12, "bbox_normalized_1000": [0, 0, 100, 100],
                "evidence_id": "E-T"}},
            "overlap": {"mask_iou": 0.897541, "high_response_pixels": 100},
        }],
    }


def _single_source_candidate():
    return {
        "candidate_id": "c1", "bbox_normalized_1000": [432, 108, 832, 574],
        "area_fraction": 0.05, "sources": ["trufor"], "mean_response": 0.85,
        "reliability": 0.92,
        "per_source": {"trufor": {
            "bbox_normalized_1000": [432, 108, 832, 574],
            "evidence_id": "E-T", "mean_response": 0.85,
            "reliability": 0.92}},
        "overlap": None,
    }


def _dual_source_candidate():
    cand = _single_source_candidate()
    cand["sources"] = ["trufor", "pim"]
    cand["per_source"]["pim"] = {
        "bbox_normalized_1000": [432, 108, 832, 574],
        "evidence_id": "E-P", "mean_response": 0.84}
    cand["overlap"] = {"high_response_pixels": 100, "mask_iou": 0.9}
    return cand


class TestEvidenceFieldBindingAndHypotheses:
    def test_requested_role_and_area_examples_are_not_flagged(self):
        ledger = Ledger.from_session(
            [_trufor_token()], served=["trufor_expert", "pim_expert"])
        for sentence in (
                "异常响应0.85，且可靠性0.92。",
                "高响应区域约占画面12%。",
                "局部异常分数0.73，未发现其他高响应区域。",
                "TruFor 返回的局部编辑检测分数 0.73 低于其判定阈值（0.5）。"):
            assert ledger.findings(sentence) == [], sentence

    def test_conditional_unmeasured_claims_are_not_expert_results(self):
        ledger = Ledger.from_session(
            [_trufor_token()], served=["trufor_expert", "pim_expert"])
        for sentence in (
                "若PIM返回同一区域的响应，可以进一步确认。",
                "PIM尚未调用，无法判断是否存在同区响应。",
                "当前没有PIM测量结果。"):
            assert ledger.findings(sentence) == [], sentence

    def test_real_fabrication_and_wrong_value_counterexamples_still_fire(self):
        ledger = Ledger.from_session(
            [{"source": "probe_dino_expert", "evidence_id": "E-P",
              "raw_metric": 0.9838, "strength": 0.9838,
              "measurement_scope": "global"}],
            served=["probe_dino_expert", "noise_expert"])
        fab = ledger.findings("微噪声残留专家也显示了较高的微噪声水平，支持这一结论。")
        assert [f["kind"] for f in fab] == ["fabricated_expert_result"]
        wrong = ledger.findings("探针专家的得分为 0.551，指向真实图像。")
        assert [f["kind"] for f in wrong] == ["fabricated_value"]

    def test_compared_standard_parenthetical_is_measured_value_not_threshold(self):
        ledger = Ledger.from_session(
            [_trufor_token()], served=["trufor_expert"])
        # New §14.163 validation trace pattern: the parenthetical is the
        # candidate response being compared with the strong threshold.
        sent = "局部工具TruFor检测到高响应区域（c1），但响应未达强候选标准（0.85）。"
        assert ledger.findings(sent) == []
        bad = ledger.findings("TruFor 的 c1 响应未达强候选标准（0.999）。")
        assert [(f["kind"], f.get("value")) for f in bad] == [
            ("fabricated_value", 0.999)]
        # An invented strong threshold itself is still reported.
        th = ledger.findings("强候选标准（0.533418）即强候选。")
        assert [f["kind"] for f in th] == ["unsupported_rule_threshold"]

    def test_truncation_rounding_and_percent_tolerance(self):
        ledger = Ledger.from_session([_trufor_token()], served=["trufor_expert"])
        assert ledger.findings("候选 c1 的 mask IoU=0.897。") == []
        assert ledger.findings("候选 c1 的响应 0.85、可靠性 92%。") == []
        # Obviously wrong values still fail.
        bad = ledger.findings("TruFor 返回的局部异常分数为 0.999。")
        assert bad and bad[0]["kind"] == "fabricated_value"
        ledger2 = Ledger.from_session(
            [{"source": "probe_dino_expert", "evidence_id": "E-P",
              "raw_metric": 0.9838, "strength": 0.9838,
              "measurement_scope": "global"}])
        assert [f["kind"] for f in ledger2.findings("探针专家的得分为 0.9。")] == [
            "fabricated_value"]

    def test_list_enumerator_and_candidate_count_are_not_values(self):
        ledger = Ledger.from_session([_trufor_token()], served=["trufor_expert"])
        assert ledger.findings(
            "候选数量：trufor 返回 3 个自有候选；1）PROBE分数位于中间区间。") == []


class TestSameRegionHypothesisVsRealClaim:
    def test_unmeasured_and_conditional_text_is_not_flagged(self):
        candidates = [_single_source_candidate()]
        for sentence in (
                "pim 尚未测量，但其高响应区域可能与 trufor 重叠，若其响应在 "
                "[432, 108, 832, 574] 区域且响应高，可独立支持局部 Tampered，"
                "但当前无 pim 数据。",
                "PIM 尚未调用，无法判断是否存在同区响应；若 PIM 返回同一区域的响应，"
                "可以进一步确认。"):
            assert _same_region_citation_findings(sentence, candidates) == [], sentence

    def test_wrong_dual_expert_claim_for_one_source_candidate_still_fires(self):
        text = ("TruFor 的候选 c1 与 PIM 的热区在左上区域重叠，"
                "二者同区支持局部编辑。")
        findings = _same_region_citation_findings(
            text, [_single_source_candidate()])
        assert len(findings) == 1
        assert findings[0]["kind"] == "same_region_citation"
        assert findings[0]["candidate_id"] == "c1"

    def test_verified_dual_expert_overlap_claim_passes(self):
        text = ("TruFor 的候选 c1 与 PIM 的候选 c1 在同区重叠，"
                "共同支持局部篡改（E-T, E-P）。")
        assert _same_region_citation_findings(
            text, [_dual_source_candidate()]) == []


class TestFormatTaxonomyAndStructuralRepair:
    def test_unclosed_output_is_not_reported_as_multiple_actions(self):
        diag = Parser.diagnose_format(
            "<reasoning>只有说明，没有动作。", protocol_mode="normal")
        assert diag["code"] == "unclosed_output"
        assert "标签未闭合" in diag["message"]
        assert "同时出现多个动作" not in diag["message"]

    def test_taxonomy_distinguishes_all_format_failures(self):
        cases = {
            "multiple_actions": (
                "<planning>调用。</planning><call_probe></call_probe>"
                "<verdict>{\"verdict\":\"Real\"}</verdict>"),
            "missing_required_block": (
                "<verdict>{\"verdict\":\"Real\",\"report\":\"x\"}</verdict>"),
            "invalid_json": (
                "<reasoning>x</reasoning><verdict>{not json}</verdict>"),
        }
        for expected, text in cases.items():
            diag = Parser.diagnose_format(text, protocol_mode="normal")
            assert diag["code"] == expected, (expected, diag)
        long_varied = "".join(
            f"第{i}步分析不同区域和纹理特征。" for i in range(90))
        truncated = Parser.diagnose_format(
            "<reasoning>" + long_varied,
            protocol_mode="normal",
            generation_stats={"truncated": True})
        assert truncated["code"] == "truncated_generation"
        repetitive = Parser.diagnose_format(
            "<reasoning>\n" + "\n\n".join(["这段分析被不断重复。" * 6] * 3),
            protocol_mode="normal")
        assert repetitive["code"] == "repetition_degenerate"
        assert "停止重复" in repetitive["message"]
        assert "不要重复调用已执行专家" in repetitive["message"]

    def test_missing_closing_reasoning_is_repaired_without_content_change(self):
        raw = ("<reasoning>两位专家响应重叠，结论为局部篡改。\n<verdict>"
               + json.dumps(COMPLETE_JSON, ensure_ascii=False) + "</verdict>")
        repair = Parser.repair_structural_output(raw, protocol_mode="normal")
        assert repair is not None
        assert repair["repair_type"] == "insert_closing_reasoning_before_verdict"
        assert repair["inserted_tags"] == ["</reasoning>"]
        assert repair["content_preserved"] is True
        assert repair["parsed_action"]["verdict"] == "Fake"
        assert repair["parsed_action"]["local_manipulation"] == "Tampered"
        assert Parser.validate_tag_structure(
            repair["repaired_text"], protocol_mode="normal")[0]
        parsed = Parser.parse_verdict(repair["repaired_text"])
        for key in ("verdict", "local_manipulation", "suspicious_regions",
                    "certainty", "primary_evidence", "report"):
            assert parsed[key] == COMPLETE_JSON[key]
        # original object was not mutated
        assert raw.startswith("<reasoning>") and "</reasoning>" not in raw

    def test_missing_closing_verdict_is_repaired_without_content_change(self):
        raw = ("<reasoning>结论。</reasoning>\n<verdict>"
               + json.dumps(COMPLETE_JSON, ensure_ascii=False))
        repair = Parser.repair_structural_output(raw, protocol_mode="normal")
        assert repair is not None
        assert repair["repair_type"] == "append_closing_verdict"
        assert repair["inserted_tags"] == ["</verdict>"]
        assert repair["content_preserved"] is True
        assert repair["parsed_action"]["verdict"] == "Fake"
        assert Parser.parse_verdict(repair["repaired_text"])["report"] == (
            COMPLETE_JSON["report"])

    def test_repair_refuses_incomplete_ambiguous_and_conflicting_outputs(self):
        assert Parser.repair_structural_output(
            '<reasoning>说明。<verdict>{"verdict":"Fake"}</verdict>',
            protocol_mode="normal") is None
        assert Parser.repair_structural_output(
            "<planning>调用。</planning><call_probe><call_pim>",
            protocol_mode="normal") is None
        assert Parser.repair_structural_output(
            "<reasoning>说明。<call_probe></call_probe>"
            '<verdict>{"verdict":"Fake"}</verdict>',
            protocol_mode="normal") is None
        assert Parser.repair_structural_output(
            "<reasoning>说明。<verdict>{bad json}</verdict>",
            protocol_mode="normal") is None

    def test_repetition_detector_spots_loops_but_not_normal_output(self):
        loop = "\n\n".join(["这是不断重复的分析段落，包含相同的候选描述。" * 3] * 4)
        assert detect_degenerate_repetition(loop)["degenerate"] is True
        assert detect_degenerate_repetition(COMPLETE_VERDICT)["degenerate"] is False


class _Client(QwenVLClient):
    def __init__(self, outputs, stats=None, max_retries=2):
        super().__init__(max_retries=max_retries)
        self.outputs = list(outputs)
        self.stats = list(stats or [])

    def _ensure_loaded(self):
        return None

    def _build_messages(self, image_path, history):
        return []

    def _inference(self, messages):
        self.last_prompt_text = "prompt"
        self.last_prompt_image_count = 0
        self.last_input_stats = {}
        self.last_generation_stats = (
            self.stats.pop(0) if self.stats else {"truncated": False})
        return self.outputs.pop(0)


class TestClientContractAndRetry:
    def test_client_repairs_missing_closing_tag_and_keeps_raw_log(self):
        raw = ("<reasoning>两位专家响应重叠，结论为局部篡改。\n<verdict>"
               + json.dumps(COMPLETE_JSON, ensure_ascii=False) + "</verdict>")
        client = _Client([raw], max_retries=2)
        output = client.generate("x", [], protocol_mode="normal")
        assert "</reasoning>" in output
        log = client.call_log()
        assert len(log) == 1
        entry = log[0]
        assert entry["raw_output"] == raw
        assert entry["repaired_output"] == output
        assert entry["repair_type"] == "insert_closing_reasoning_before_verdict"
        assert entry["valid"] is True
        assert entry["parsed_verdict"]["verdict"] == "Fake"
        assert entry["parsed_verdict"]["local_manipulation"] == "Tampered"

    def test_client_and_controller_share_normal_vs_final_bare_verdict_contract(self):
        # §14.199.2c unified protocol: normal and final both reject a bare
        # verdict and require the prose wrapper + complete verdict JSON.
        bare = '<verdict>' + json.dumps(COMPLETE_JSON, ensure_ascii=False) + '</verdict>'
        assert Parser.validate_tag_structure(bare, protocol_mode="normal")[0] is False
        assert Parser.validate_tag_structure(bare, protocol_mode="final")[0] is False
        wrapped = ("<reasoning>基于已有证据。</reasoning>\n" + bare)
        assert Parser.validate_tag_structure(wrapped, protocol_mode="normal")[0] is True
        assert Parser.validate_tag_structure(wrapped, protocol_mode="final")[0] is True
        # Client retries a bare verdict under the same parser contract in both modes.
        client = _Client([bare, COMPLETE_VERDICT], max_retries=1)
        out = client.generate("x", [], protocol_mode="normal")
        assert out == COMPLETE_VERDICT
        assert [e["valid"] for e in client.call_log()] == [False, True]
        client_final = _Client([bare, wrapped], max_retries=1)
        assert client_final.generate("x", [], protocol_mode="final") == wrapped
        assert [e["valid"] for e in client_final.call_log()] == [False, True]

    def test_degenerate_truncated_retry_gets_targeted_correction(self):
        loop = ("<reasoning>\n"
                + "\n\n".join(["重复说明同一判断，没有给出动作。" * 4] * 4))
        client = _Client(
            [loop, COMPLETE_VERDICT],
            stats=[{"truncated": True, "generated_tokens": 2048,
                    "max_new_tokens": 2048}, {"truncated": False}],
            max_retries=1)
        out = client.generate("x", [], protocol_mode="normal")
        assert out == COMPLETE_VERDICT
        log = client.call_log()
        assert log[0]["format_error_code"] == "repetition_degenerate"
        assert log[0]["repetition_detected"] is True
        correction = log[1]["correction_from_previous_attempt"]
        assert "停止重复" in correction
        assert "不要重复调用已执行专家" in correction
        assert "已保留" in correction
        assert log[0]["generation_stats"]["max_new_tokens"] == 2048

    def test_controller_unclosed_error_is_not_multi_action_protocol_violation(self, tmp_path):
        good = (
            "<reasoning>现有证据不足，如实说明。</reasoning>\n"
            '<verdict>{"verdict":"Uncertain","local_manipulation":"Uncertain",'
            '"suspicious_regions":[],"certainty":null,"primary_evidence":[],'
            '"report":"现有证据不足以判断。"}</verdict>')

        class ControllerClient(QwenVLClient):
            def __init__(self):
                super().__init__(max_retries=0)
                self.outputs = [
                    "<reasoning>只有一段未闭合的说明，没有动作", good]

            def _ensure_loaded(self):
                return None

            def _build_messages(self, image_path, history):
                return []

            def _inference(self, messages):
                self.last_prompt_text = "prompt"
                self.last_prompt_image_count = 0
                self.last_input_stats = {}
                self.last_generation_stats = {"truncated": False}
                return self.outputs.pop(0) if self.outputs else good

        result = ForensicStateMachine(
            ControllerClient(), _build_experts(),
            logger=SessionLogger(sft_dir=str(tmp_path))).run(FAKE_PATH, "Fake")
        corrections = [t["value"] for t in result["conversation"]
                       if t["from"] == "user" and "输出格式错误" in t["value"]]
        assert corrections
        assert any("标签未闭合" in c for c in corrections)
        assert not any("同时出现了多个动作" in c for c in corrections)
        with open(result["sft_data_path"], encoding="utf-8") as fh:
            metadata = json.load(fh)["metadata"]
        assert metadata["protocol_violations"] == 0
        assert result["final_verdict"]["verdict"] == "Uncertain"
