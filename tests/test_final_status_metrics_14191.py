"""§14.191 unified closing status and dual evaluation metrics."""
from __future__ import annotations

import pytest

from state_machine.final_status import derive_final_status, raw_and_valid_labels
from utils.eval_metrics import (
    SYSTEM_FAILURE,
    compute_metrics,
    dual_metrics,
    final_status_from_record,
    project_prediction,
)


def _accepted_fv(verdict="Fake", local="Tampered", synthesis="completed"):
    return {
        "verdict": verdict,
        "local_manipulation": local,
        "verdict_status": "model_concluded",
        "verdict_validation_failed": False,
        "verdict_validation": {"status": "pass", "checks": [
            {"status": "pass", "candidate_verdict": verdict,
             "candidate_local": local, "reason": None}]},
        "evidence_check": {"status": "pass", "adopted": True},
        "validation_pipeline": {
            "objective_facts": {"status": "pass", "failure_reason": None},
            "candidates": {"final_adopted": {"candidate_id": "c0"},
                           "failure_reason": None},
        },
        "independent_synthesis": {"status": synthesis},
        "synthesis_check": {"status": "pass" if synthesis == "completed"
                            else "failed"},
    }


def test_normal_accepted_status():
    st = derive_final_status(_accepted_fv())
    assert st["model_submitted"] is True
    assert st["model_verdict_legal"] is True
    assert st["validation_status"] == "pass"
    assert st["validation_failed"] is False
    assert st["verdict_accepted"] is True
    assert st["failure_reason"] is None
    assert st["failure_category"] == "none"
    assert st["synthesis_status"] == "completed"
    assert st["synthesis_completed"] is True
    assert st["report_generation_failed"] is False


def test_active_uncertain_is_accepted_abstention_not_failure():
    fv = _accepted_fv(verdict="Uncertain", local="Uncertain")
    st = derive_final_status(fv)
    assert st["verdict_accepted"] is True
    assert st["model_active_uncertain"] is True
    assert st["failure_category"] == "none"
    assert st["validation_status"] == "pass"


def test_format_failure_is_never_valid_correct():
    fv = {
        "verdict": "Uncertain", "verdict_status": "no_parseable_conclusion",
        "local_manipulation": "Uncertain",
        "verdict_validation_failed": True,
        "verdict_validation": {"status": "failed", "checks": [
            {"status": "failed", "reason": "no_parseable_conclusion"}]},
        "evidence_check": {"status": "failed"},
        "independent_synthesis": {"status": "skipped_invalid_verdict"},
        "turn_accounting": {"forced_conclusion_turns": 0,
                            "trigger_reason": "format_failure"},
    }
    st = derive_final_status(fv)
    assert st["model_submitted"] is False
    assert st["model_verdict_legal"] is False
    assert st["verdict_accepted"] is False
    assert st["validation_status"] == "not_validated"
    assert st["failure_category"] == "format_or_unparseable"
    raw_o, raw_l, val_o, val_l = raw_and_valid_labels(fv)
    assert raw_o == "Uncertain"  # recorded fallback remains visible for audit
    assert val_o == SYSTEM_FAILURE and val_l == SYSTEM_FAILURE
    row = project_prediction({"verdict": "Uncertain",
                              "local_manipulation": "Uncertain",
                              "verdict_status": "no_parseable_conclusion",
                              "verdict_validation_failed": True})
    assert row["raw_overall"] == SYSTEM_FAILURE
    assert row["valid_overall"] == SYSTEM_FAILURE


def test_budget_exhausted_without_legal_verdict_is_distinct():
    fv = {
        "verdict": "Uncertain", "verdict_status": "no_parseable_conclusion",
        "verdict_validation_failed": True,
        "verdict_validation": {"status": "failed", "checks": [
            {"status": "failed", "reason": "budget_exhausted"}]},
        "evidence_check": {"status": "failed"},
        "turn_accounting": {"forced_conclusion_turns": 1,
                            "trigger_reason": "budget_exhausted"},
        "independent_synthesis": {"status": "skipped_invalid_verdict"},
    }
    st = derive_final_status(fv)
    assert st["verdict_accepted"] is False
    assert st["budget_exhausted"] is True
    assert st["failure_category"] == "budget_exhausted_no_legal_verdict"


def test_objective_validation_failure_without_correction():
    fv = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "verdict_status": "model_concluded",
        "verdict_validation_failed": True,
        "verdict_validation": {
            "status": "failed", "failure_reason": "misattributed_value",
            "checks": [{"status": "failed", "reason": "misattributed_value"}],
        },
        "evidence_check": {"status": "failed"},
        "validation_pipeline": {
            "objective_facts": {"status": "failed",
                                "failure_reason": "misattributed_value"},
            "candidates": {"final_adopted": None,
                           "failure_reason": "misattributed_value"},
        },
        "independent_synthesis": {"status": "skipped_invalid_verdict"},
    }
    st = derive_final_status(fv)
    assert st["model_submitted"] is True
    assert st["validation_status"] == "failed"
    assert st["verdict_accepted"] is False
    assert st["correction_attempted"] is False
    assert st["failure_reason"] == "misattributed_value"
    assert st["failure_category"] == "objective_validation_failed"
    assert st["report_generation_failed"] is False


def test_correction_attempted_but_failed_preserves_raw_and_failure():
    fv = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "verdict_status": "model_concluded",
        "verdict_validation_failed": True,
        "verdict_validation_failure_reason":
            "extra_final_correction_objective_validation_failed",
        "verdict_validation": {
            "status": "failed",
            "failure_reason":
                "extra_final_correction_objective_validation_failed",
            "extra_final_only": {
                "used": True, "turn_count": 1,
                "trigger_reason":
                    "normal_turn_budget_exhausted_objective_validation"},
            "checks": [
                {"status": "failed", "extra_final_only": True,
                 "reason": "extra_final_correction_objective_validation_failed"},
            ],
            "original_verdict": "Fake",
            "original_local": "Tampered",
        },
        "evidence_check": {"status": "failed", "adopted": False,
                           "pending_extra_final_only": True,
                           "correction_incomplete":
                               "budget_exhausted_pending_extra_final_only"},
        "validation_pipeline": {
            "objective_facts": {
                "status": "failed",
                "failure_reason":
                    "extra_final_correction_objective_validation_failed"},
            "candidates": {
                "final_adopted": None,
                "failure_reason":
                    "extra_final_correction_objective_validation_failed"},
        },
        "independent_synthesis": {"status": "skipped_invalid_verdict"},
        "turn_accounting": {"forced_conclusion_turns": 0,
                            "trigger_reason": "formal_verdict_objective_validation",
                            "extra_trigger_reason":
                                "normal_turn_budget_exhausted_objective_validation"},
    }
    st = derive_final_status(fv)
    assert st["verdict_accepted"] is False
    assert st["validation_status"] == "failed"
    assert st["correction_attempted"] is True
    assert st["correction_adopted"] is False
    assert st["failure_category"] == "correction_failed"
    assert st["failure_reason"].startswith("extra_final_correction")
    assert st["synthesis_status"] == "skipped_invalid_verdict"
    assert st["report_generation_failed"] is False
    assert fv["verdict"] == "Fake" and fv["local_manipulation"] == "Tampered"
    raw_o, raw_l, val_o, val_l = raw_and_valid_labels(fv)
    assert (raw_o, raw_l) == ("Fake", "Tampered")
    assert (val_o, val_l) == (SYSTEM_FAILURE, SYSTEM_FAILURE)


def test_accepted_verdict_with_synthesis_failure_keeps_detection():
    fv = _accepted_fv(synthesis="failed")
    st = derive_final_status(fv)
    assert st["verdict_accepted"] is True
    assert st["validation_status"] == "pass"
    assert st["failure_category"] == "none"
    assert st["synthesis_status"] == "failed"
    assert st["synthesis_completed"] is False
    assert st["report_generation_failed"] is True
    raw_o, raw_l, val_o, val_l = raw_and_valid_labels(fv)
    assert (val_o, val_l) == ("Fake", "Tampered")


def test_record_projection_uses_trace_or_record_fields():
    rec = {
        "verdict": "Fake", "local_manipulation": "Tampered",
        "verdict_status": "model_concluded",
        "verdict_validation_failed": True,
        "verdict_validation": {
            "status": "failed",
            "extra_final_only": {"used": True,
                                 "trigger_reason": "normal_turn_budget_exhausted"},
            "original_verdict": "Fake", "original_local": "Tampered",
        },
        "evidence_check_status": "failed",
        "synthesis_status": "skipped_invalid_verdict",
        "synthesis_failure_reason": "verdict_validation_failed",
    }
    row = project_prediction(rec)
    assert row["final_status"]["verdict_accepted"] is False
    assert row["final_status"]["failure_category"] == "correction_failed"
    assert (row["raw_overall"], row["raw_local"]) == ("Fake", "Tampered")
    assert row["valid_overall"] == SYSTEM_FAILURE
    # Explicit derived final_status is reused as-is.
    explicit = dict(row["final_status"])
    assert final_status_from_record({"final_status": explicit}) == explicit


def _rows_for_metrics():
    accepted_real = _accepted_fv("Real", "Not tampered")
    accepted_fake = _accepted_fv("Fake", "Tampered")
    accepted_fake_loc_miss = _accepted_fv("Fake", "Not tampered")
    accepted_fake_loc_miss["local_manipulation"] = "Not tampered"
    active_unc = _accepted_fv("Uncertain", "Uncertain")
    rejected = {**accepted_fake, "verdict_validation_failed": True,
                "verdict_validation": {"status": "failed",
                                       "extra_final_only": {"used": True},
                                       "checks": [{"status": "failed"}]},
                "validation_pipeline": {
                    "objective_facts": {"status": "failed"},
                    "candidates": {"final_adopted": None}},
                "evidence_check": {"status": "failed"},
                "independent_synthesis": {
                    "status": "skipped_invalid_verdict"}}
    no_parse = {"verdict": "Uncertain", "local_manipulation": "Uncertain",
                "verdict_status": "no_parseable_conclusion",
                "verdict_validation_failed": True,
                "verdict_validation": {"status": "failed", "checks": [
                    {"status": "failed", "reason": "format"}]},
                "evidence_check": {"status": "failed"},
                "independent_synthesis": {"status": "skipped_invalid_verdict"}}
    accepted_synthesis_fail = _accepted_fv("Real", "Not tampered",
                                           synthesis="failed")

    def row(truth_o, truth_l, fv, regions=None):
        rec = {"verdict": fv["verdict"],
               "local_manipulation": fv["local_manipulation"],
               "verdict_validation_failed": fv.get(
                   "verdict_validation_failed", False),
               "verdict_validation": fv.get("verdict_validation"),
               "evidence_check": fv.get("evidence_check"),
               "verdict_status": fv.get("verdict_status"),
               "synthesis_status": (fv.get("independent_synthesis") or {}).get(
                   "status")}
        proj = project_prediction(rec, {"final_verdict": fv})
        return {
            "truth_overall": truth_o, "truth_local": truth_l,
            "sample": {"id": "dummy"},
            "raw_regions": regions if proj["raw_overall"] != SYSTEM_FAILURE else [],
            "valid_regions": regions if proj["valid_overall"] != SYSTEM_FAILURE else [],
            **{k: v for k, v in proj.items() if k not in ("raw_regions", "valid_regions")},
        }

    good_regions = [{"bbox": [100, 100, 300, 300]}]
    return [
        row("Real", "Not tampered", rejected, regions=good_regions),
        row("Fake", "Tampered", active_unc),
        row("Real", "Not tampered", accepted_synthesis_fail),
        row("Fake", "Tampered", accepted_fake, regions=good_regions),
        row("Fake", "Tampered", accepted_fake_loc_miss),
        row("Fake", "Tampered", no_parse),
    ]


def _dummy_iou(regions, sample):
    if regions:
        return {"iou_bbox": 0.8, "iou_mask": 0.8}
    return {"iou_bbox": 0.0, "iou_mask": 0.0}


def test_dual_metrics_raw_vs_formally_valid():
    rows = _rows_for_metrics()
    result = dual_metrics(rows, iou_calculator=_dummy_iou)
    raw = result["raw_model_verdict"]
    valid = result["system_formally_valid"]
    assert raw["n"] == valid["n"] == 6
    # Raw labels include the validation-failed verdict; formal does not.
    assert raw["overall_correct"] == 3 and raw["overall_accuracy"] == 0.5
    assert raw["overall_abstain"] == 1
    assert raw["overall_system_failure"] == 1  # format failure row
    assert raw["local_tp"] == 1 and raw["local_fp"] == 1
    assert raw["edited_n"] == 4 and raw["unedited_n"] == 2
    assert raw["local_precision"] == 0.5
    assert raw["local_recall"] == 0.25
    assert raw["edited_abstain"] == 1
    assert raw["edited_system_failure"] == 1
    assert raw["loc_hit_n"] == 1
    assert raw["loc_iou_denominator_n"] == 4
    assert raw["loc_bbox_iou_mean"] == 0.2  # 0.8 / all 4 edited, missing=0

    assert valid["overall_correct"] == 3 and valid["overall_accuracy"] == 0.5
    assert valid["overall_abstain"] == 1  # active Uncertain stays in denominator
    assert valid["overall_system_failure"] == 2  # rejected + format failure
    assert valid["local_tp"] == 1 and valid["local_fp"] == 0
    assert valid["local_fn"] == 3  # all edited non-TP: wrong + abstain + failure
    assert valid["local_tn"] == 1
    assert valid["local_precision"] == 1.0
    assert valid["local_recall"] == 0.25  # failures/abstain not omitted
    assert valid["local_uncertain"] == 1
    assert valid["local_system_failure"] == 2
    assert valid["edited_system_failure"] == 1
    assert valid["unedited_system_failure"] == 1
    assert valid["unedited_fp_rate"] == 0.0
    assert valid["loc_hit_n"] == 1
    assert valid["loc_bbox_iou_mean"] == 0.2

    counts = result["status_counts"]
    assert counts["accepted"] == 4 and counts["not_accepted"] == 2
    assert counts["model_submitted"] == 5
    assert counts["model_active_uncertain"] == 1
    assert counts["report_generation_failed"] == 1
    assert counts["failure_categories"]["none"] == 4  # accepted incl active Uncertain
    assert counts["failure_categories"]["correction_failed"] == 1
    assert counts["failure_categories"]["format_or_unparseable"] == 1


def test_metrics_are_identical_definition_for_both_sources():
    rows = _rows_for_metrics()
    result = dual_metrics(rows, iou_calculator=_dummy_iou)
    for block in ("raw_model_verdict", "system_formally_valid"):
        m = result[block]
        for key in ("overall_accuracy", "local_precision", "local_recall",
                    "local_f1", "unedited_fp_rate", "edited_detection_rate",
                    "loc_bbox_iou_mean", "loc_mask_iou_mean", "loc_hit_rate"):
            assert key in m, key
        assert m["loc_iou_denominator_n"] == m["edited_n"]
