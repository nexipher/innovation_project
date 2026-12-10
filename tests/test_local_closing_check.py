"""Deep LAST CHECK: stale local tool status and ungrounded local Tampered."""

from __future__ import annotations

import pytest

from state_machine.controller import _local_closing_gap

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
    assert gap is not None
    assert "tampered_without_strong_candidate" in gap["issues"]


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
