"""Deep LAST CHECK: stale local tool status and ungrounded local Tampered."""

from __future__ import annotations

import pytest

from state_machine.controller import (
    _candidate_strength_audit,
    _deep_closure_gap,
    _local_closing_gap,
    _whole_image_closing_gap,
)

pytestmark = pytest.mark.core

MEASURED = {
    "probe_dino_expert": "E-probe",
    "trufor_expert": "E-trufor",
}
TOOL_NAMES = {"probe_dino_expert": "probe", "trufor_expert": "trufor",
              "pim_expert": "pim"}


def test_stale_missing_tool_and_full_image_tampered_are_both_flagged():
    output = (
        "<reasoning>局部编辑可由 AI 生成的整图证据推断。未调用 trufor 和 pim，"
        "因此无需局部测量。</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
        '"suspicious_regions": [{"bbox": [0, 0, 1000, 1000], '
        '"scope": "global_range", "evidence": ["E-probe"]}]}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [0, 0, 1000, 1000],
            "scope": "global_range",
            "evidence": ["E-probe"],
        }],
    }
    gap = _local_closing_gap(output, verdict, ["trufor_expert"],
                             MEASURED, TOOL_NAMES)
    assert gap is not None
    assert gap["issues"] == [
        "measured_tool_reported_missing",
        "tampered_without_local_region",
    ]


def test_grounded_local_tampered_with_truthful_status_is_clean():
    output = (
        "<reasoning>TruFor 已测量，候选 c1 的响应为 0.903，可靠性为 0.814，"
        "因此支持局部 Tampered。PIM 未调用。</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
        '"suspicious_regions": [{"bbox": [641, 370, 887, 544], '
        '"evidence": ["E-trufor"]}]}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [641, 370, 887, 544],
            "evidence": ["E-trufor"],
        }],
    }
    assert _local_closing_gap(output, verdict, ["trufor_expert"],
                              MEASURED, TOOL_NAMES) is None


def test_a_clean_not_tampered_verdict_does_not_trigger():
    output = (
        "<reasoning>TruFor 已测量；主要候选可靠性偏低，PIM 未调用。</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Not tampered", '
        '"suspicious_regions": []}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
    }
    assert _local_closing_gap(output, verdict, ["trufor_expert"],
                              MEASURED, TOOL_NAMES) is None


def test_stale_tool_status_alone_is_flagged_for_not_tampered():
    output = "未调用 TruFor，因此局部 Not tampered。"
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
    }
    gap = _local_closing_gap(output, verdict, ["trufor_expert"],
                             MEASURED, TOOL_NAMES)
    assert gap is not None
    assert gap["issues"] == ["measured_tool_reported_missing"]


def test_weak_local_candidate_is_flagged_for_tampered():
    output = (
        "<reasoning>TruFor 候选 c1 响应 0.715，可靠性 0.475，判 Tampered。</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
        '"suspicious_regions": [{"bbox": [141, 327, 547, 620], '
        '"evidence": ["E-trufor"]}]}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [141, 327, 547, 620],
            "evidence": ["E-trufor"],
        }],
    }
    candidates = [{
        "candidate_id": "c1",
        "bbox_normalized_1000": [141, 327, 547, 620],
        "sources": ["trufor"],
        "mean_response": 0.715,
        "reliability": 0.475,
        "per_source": {"trufor": {
            "mean_response": 0.715,
            "reliability": 0.475,
        }},
    }]
    gap = _local_closing_gap(output, verdict, ["trufor_expert"],
                             MEASURED, TOOL_NAMES, candidates)
    assert gap is None
    audit = _candidate_strength_audit(output, verdict, candidates)
    assert audit["status"] == "candidate_not_strong"


def test_strong_local_candidate_does_not_trigger_strength_check():
    output = (
        "<reasoning>TruFor 候选 c1 响应 0.903，可靠性 0.814，判 Tampered。</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
        '"suspicious_regions": [{"bbox": [641, 370, 887, 544], '
        '"evidence": ["E-trufor"]}]}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Tampered",
        "suspicious_regions": [{
            "bbox": [641, 370, 887, 544],
            "evidence": ["E-trufor"],
        }],
    }
    candidates = [{
        "candidate_id": "c1",
        "bbox_normalized_1000": [641, 370, 887, 544],
        "sources": ["trufor"],
        "mean_response": 0.903,
        "reliability": 0.814,
        "per_source": {"trufor": {
            "mean_response": 0.903,
            "reliability": 0.814,
        }},
    }]
    assert _local_closing_gap(output, verdict, ["trufor_expert"],
                              MEASURED, TOOL_NAMES, candidates) is None


def test_missing_pim_is_not_read_as_missing_trufor():
    output = (
        "未调用 PIM，因为 TruFor 已提供足够的局部证据。"
        "<verdict>{\"verdict\": \"Fake\", \"local_manipulation\": "
        "\"Not tampered\", \"suspicious_regions\": []}</verdict>")
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Not tampered",
        "suspicious_regions": [],
    }
    assert _local_closing_gap(output, verdict, ["trufor_expert"],
                              MEASURED, TOOL_NAMES) is None


def test_generic_local_unmeasured_phrase_is_flagged_after_measurement():
    output = (
        "图像整体自然，PROBE 工具支持真实拍摄，但局部编辑未被测量，"
        "且 TruFor 返回的候选 c1 无具体同区反证，故整体结论为 Uncertain。")
    verdict = {
        "verdict": "Uncertain",
        "local_manipulation": "Uncertain",
        "suspicious_regions": [],
    }
    gap = _local_closing_gap(output, verdict, ["trufor_expert"],
                              MEASURED, TOOL_NAMES)
    assert gap is not None
    assert gap["issues"] == ["measured_tool_reported_missing"]


def test_whole_image_unmeasured_reason_is_flagged_for_uncertain():
    output = "整体图像的真伪尚未测量，因此整体真伪和局部编辑状态均无法确定。"
    gap = _whole_image_closing_gap(
        output, {"verdict": "Uncertain"})
    assert gap is not None
    assert "整体图像的真伪尚未测量" in gap["phrase"]


def test_whole_image_closing_does_not_trigger_without_global_gap():
    assert _whole_image_closing_gap(
        "图像整体自然，PROBE 工具支持真实拍摄，但局部编辑未被测量。",
        {"verdict": "Uncertain"}) is None
    assert _whole_image_closing_gap(
        "整体图像的真伪尚未测量。",
        {"verdict": "Fake"}) is None


def test_unmeasured_local_is_flagged_from_state_without_keyword():
    output = (
        "<reasoning>PROBE 已返回强 AI 生成证据，总体判 Fake；局部没有可用结论。"
        "</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Uncertain", '
        '"suspicious_regions": []}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Uncertain",
        "suspicious_regions": [],
    }
    gap = _deep_closure_gap(
        output, verdict, ["probe_dino_expert", "trufor_expert"],
        {"probe_dino_expert": "E-probe"}, set(),
        {"probe_dino_expert": "whole_image_origin",
         "trufor_expert": "local_manipulation"}, TOOL_NAMES)
    assert gap is not None
    item = next(row for row in gap["issues"]
                if row["code"] == "missing_evidence")
    assert item["local_investigation"] is True
    assert item["tools"] == ["trufor"]


def test_local_missing_is_not_flagged_after_a_valid_local_measurement():
    output = (
        "<reasoning>PROBE 与 TruFor 均已返回，局部仍不确定。</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Uncertain", '
        '"suspicious_regions": []}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Uncertain",
        "suspicious_regions": [],
    }
    gap = _deep_closure_gap(
        output, verdict, ["probe_dino_expert", "trufor_expert"],
        {"probe_dino_expert": "E-probe", "trufor_expert": "E-trufor"},
        set(), {"probe_dino_expert": "whole_image_origin",
                "trufor_expert": "local_manipulation"}, TOOL_NAMES)
    assert gap is None


def test_failed_local_tool_is_not_treated_as_still_callable():
    output = (
        "<reasoning>PROBE 已返回；TruFor 执行失败，局部无法测量。</reasoning>\n"
        '<verdict>{"verdict": "Fake", "local_manipulation": "Uncertain", '
        '"suspicious_regions": []}</verdict>')
    verdict = {
        "verdict": "Fake",
        "local_manipulation": "Uncertain",
        "suspicious_regions": [],
    }
    gap = _deep_closure_gap(
        output, verdict, ["probe_dino_expert", "trufor_expert"],
        {"probe_dino_expert": "E-probe"}, {"trufor_expert"},
        {"probe_dino_expert": "whole_image_origin",
         "trufor_expert": "local_manipulation"}, TOOL_NAMES)
    assert gap is None
