"""CPU unit tests for §14.158 60-image fast comparison analyzer helpers."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_accel_14158 as a  # noqa: E402


def _sample(sid, label="Fake", dataset="GenImage", whole="AI-generated",
            local="Not tampered"):
    return {"sample_id": sid, "label": label, "dataset": dataset,
            "whole_image_generation": whole, "local_manipulation": local}


def test_overall_metrics_abstain_denominator_and_ba():
    samples = [
        _sample("tp1", "Fake"), _sample("tp2", "Fake"),
        _sample("fn1", "Fake"), _sample("ab1", "Fake"),
        _sample("tn1", "Real", whole="Real"),
        _sample("fp1", "Real", whole="Real"),
        _sample("ab2", "Real", whole="Real"),
    ]
    recs = [
        {"sample_id": "tp1", "verdict": "Fake"},
        {"sample_id": "tp2", "verdict": "Fake"},
        {"sample_id": "fn1", "verdict": "Real"},
        {"sample_id": "ab1", "verdict": "Uncertain"},
        {"sample_id": "tn1", "verdict": "Real"},
        {"sample_id": "fp1", "verdict": "Fake"},
        {"sample_id": "ab2", "verdict": "Uncertain"},
    ]
    m = a.overall_metrics(recs, samples)
    assert m["n"] == 7
    assert m["correct"] == 3
    assert m["abstain"] == 2
    assert m["error"] == 2
    assert m["real_false_positive"] == 1
    assert m["fake_missed_to_real"] == 1
    assert m["fake_abstain"] == 1
    # TP=2, FP=1, FN=2 (of 4 Fake truth), TN=1 (of 3 Real truth)
    assert m["precision"] == round(2 / 3, 4)
    assert m["recall"] == round(2 / 4, 4)
    assert m["balanced_accuracy"] == round((2 / 4 + 1 / 3) / 2, 4)
    assert m["accuracy_with_abstain_denominator"] == round(3 / 7, 4)


def test_category_of_four_groups():
    assert a.category_of(_sample("x", "Real", whole="Real", local="Not tampered")) == "real_unedited"
    assert a.category_of(_sample("x", "Fake", whole="AI-generated", local="Not tampered")) == "whole_image_generated"
    assert a.category_of(_sample("x", "Fake", whole="Real", local="Tampered")) == "real_base_edited"
    assert a.category_of(_sample("x", "Fake", whole="AI-generated", local="Tampered")) == "generated_base_edited"


def test_classify_change_and_requested_groups():
    assert a.classify_change("Fake", "Real", "Fake") == "correct_to_error"
    assert a.classify_change("Real", "Fake", "Fake") == "error_to_correct"
    assert a.classify_change("Fake", "Uncertain", "Fake") == "correct_to_abstain"
    assert a.classify_change("Uncertain", "Fake", "Fake") == "abstain_to_correct"
    assert a.classify_change("Uncertain", "Real", "Fake") == "abstain_to_error"
    assert a.classify_change("Real", "Fake", "Real") == "correct_to_error"
    assert a.requested_group("error_to_correct") == "corrected"
    assert a.requested_group("correct_to_error") == "made_wrong"
    assert a.requested_group("correct_to_abstain") == "to_abstain"
    assert a.requested_group("abstain_to_correct") == "from_abstain"


def test_call_path_metrics_single_expert_and_budget():
    samples = [_sample(f"s{i}") for i in range(4)]
    recs = [
        {"sample_id": "s0", "executed_order": ["probe"], "first_tool": "probe",
         "model_turns": 2, "model_call_attempts": 2, "format_retries": 0,
         "truncated_calls": 0, "protocol_violations": 0,
         "halting_reason": "model_concluded",
         "expert_timings": [{"tool": "probe", "cached": True, "elapsed_s": 0.001}]},
        {"sample_id": "s1", "executed_order": ["probe", "trufor"],
         "first_tool": "probe", "model_turns": 4, "model_call_attempts": 5,
         "format_retries": 1, "truncated_calls": 1, "protocol_violations": 0,
         "halting_reason": "model_concluded",
         "expert_timings": [{"tool": "probe", "cached": True, "elapsed_s": 0.001},
                            {"tool": "trufor", "cached": True, "elapsed_s": 0.002}]},
        {"sample_id": "s2", "executed_order": ["pim"], "first_tool": "pim",
         "model_turns": 6, "model_call_attempts": 6, "format_retries": 0,
         "truncated_calls": 0, "protocol_violations": 0,
         "halting_reason": "budget_exhausted",
         "expert_timings": [{"tool": "pim", "cached": False, "elapsed_s": 0.5}]},
        {"sample_id": "s3", "executed_order": ["probe", "trufor", "pim"],
         "first_tool": "probe", "model_turns": 4, "model_call_attempts": 4,
         "format_retries": 0, "truncated_calls": 0, "protocol_violations": 0,
         "halting_reason": "model_concluded",
         "expert_timings": []},
    ]
    cm = a.call_path_metrics(recs, samples, [])
    assert cm["tool_calls"] == {"probe": 3, "trufor": 2, "pim": 2}
    assert cm["first_tool_counts"] == {"probe": 3, "trufor": 0, "pim": 1}
    assert cm["single_expert_call_n"] == 2
    assert cm["single_expert_call_rate"] == 0.5
    assert cm["model_turns_total"] == 16
    assert cm["format_retries_total"] == 1
    assert cm["truncated_calls_total"] == 1
    assert cm["budget_exhausted_n"] == 1
    assert cm["expert_timing_cached_n"] == 3
    assert cm["expert_timing_fresh_n"] == 1


def test_call_diff_summary_first_raw_diff():
    ta = {"metadata": {"model_calls": [
        {"turn": 1, "attempt": 0, "raw_output": "abc plan", "prompt_sha256": "p0",
         "generation_stats": {"generated_tokens": 3}, "input_stats": {"input_tokens": 10}},
        {"turn": 2, "attempt": 0, "raw_output": "call_probe", "prompt_sha256": "p1",
         "generation_stats": {"generated_tokens": 2}, "input_stats": {"input_tokens": 20}},
    ]}}
    tb = {"metadata": {"model_calls": [
        {"turn": 1, "attempt": 0, "raw_output": "abX plan", "prompt_sha256": "p0",
         "generation_stats": {"generated_tokens": 3}, "input_stats": {"input_tokens": 10}},
        {"turn": 2, "attempt": 0, "raw_output": "call_trufor", "prompt_sha256": "p1",
         "generation_stats": {"generated_tokens": 2}, "input_stats": {"input_tokens": 20}},
    ]}}
    cd = a.call_diff_summary(ta, tb)
    assert cd["n_model_calls_a"] == 2
    assert cd["first_any_diff_call_index"] == 0
    assert cd["first_raw_diff"]["first_char_offset"] == 2
    assert cd["first_raw_diff"]["prompt_sha_equal"] is True
    assert cd["preceding_prompt_shas_equal_through_diff"] is True


def test_trace_evidence_consistency_ignores_extra_tools_and_detects_score_diff():
    base = {"evidence_chain": [
        {"call_id": "probe", "source": "probe_dino_expert", "raw_metric": 0.12, "support": "Real"},
    ]}
    extra = {"evidence_chain": [
        {"call_id": "probe", "source": "probe_dino_expert", "raw_metric": 0.12, "support": "Real"},
        {"call_id": "trufor", "source": "trufor_expert", "raw_metric": 0.4, "support": "Uncertain"},
    ]}
    same = a.trace_evidence_consistency(base, extra)
    assert same["consistent"] is True
    assert same["only_b"] == ["trufor"]
    diff = a.trace_evidence_consistency(
        base, {"evidence_chain": [
            {"call_id": "probe", "source": "probe_dino_expert", "raw_metric": 0.13, "support": "Real"}]})
    assert diff["consistent"] is False
    assert diff["mismatches"]
