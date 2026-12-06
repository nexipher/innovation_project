"""New deep schema: one overall verdict, controller-synced whole field."""

from utils.eval_overall_truth import evaluate_overall_truth, truth_overall
from utils.joint_verdict import (
    OVERALL_OUTPUT_SCHEMA,
    OVERALL_WHOLE_SEMANTICS,
    extract_overall,
    finalise_overall_truth,
)


def test_controller_copies_verdict_into_compatibility_field():
    verdict = {"verdict": "Fake", "local_manipulation": "Tampered",
               "suspicious_regions": []}
    finalise_overall_truth(verdict)
    assert verdict["whole_image_generation"] == "Fake"
    assert verdict["output_schema"] == OVERALL_OUTPUT_SCHEMA
    assert verdict["whole_image_generation_semantics"] == OVERALL_WHOLE_SEMANTICS


def test_tampered_requires_overall_fake():
    fields, issues = extract_overall({
        "verdict": "Uncertain",
        "local_manipulation": "Tampered",
        "suspicious_regions": [{"bbox": [1, 2, 3, 4], "reason": "x",
                                "evidence": ["E-1"]}],
    })
    assert fields["local_manipulation"] == "Tampered"
    assert any("requires overall verdict = Fake" in issue for issue in issues)


def test_model_must_not_write_whole_image_generation():
    _fields, issues = extract_overall({
        "verdict": "Fake",
        "whole_image_generation": "AI-generated",
        "local_manipulation": "Tampered",
    })
    assert any("controller-generated" in issue for issue in issues)


def test_regression_shapes_cover_all_four_truth_classes():
    records = [
        # authentic capture with a later local edit: source Real, overall Fake
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Tampered"},
         "final_verdict": {"verdict": "Fake", "local_manipulation": "Tampered",
                           "suspicious_regions": [{"bbox": [100, 100, 200, 200]}]},
         "truth_bbox": [100, 100, 200, 200]},
        # unedited authentic capture
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Not tampered"},
         "final_verdict": {"verdict": "Real", "local_manipulation": "Not tampered"}},
        # generated image without local edit
        {"task_truth": {"whole_image_generation": "AI-generated",
                        "local_manipulation": "Not tampered"},
         "final_verdict": {"verdict": "Fake", "local_manipulation": "Not tampered"}},
        # overall uncertain
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Not tampered"},
         "final_verdict": {"verdict": "Uncertain", "local_manipulation": "Not tampered"}},
    ]
    assert [truth_overall(r) for r in records] == ["Fake", "Real", "Fake", "Real"]
    report = evaluate_overall_truth(records)
    assert report["n"] == 4
    assert report["overall_correct"] == 3
    assert report["overall_abstain"] == 1
    assert report["local_edited_n"] == 1
    assert report["local_detected"] == 1
    assert report["local_false_positives"] == 0
    assert report["localization_iou_mean"] == 1.0
    assert report["localization_n"] == 1
    assert report["localization_iou_mean_localized"] == 1.0
    assert report["localization_localized_n"] == 1


def test_iou_denominators_include_misses_in_main_mean():
    records = [
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Tampered"},
         "final_verdict": {"verdict": "Fake", "local_manipulation": "Tampered",
                           "suspicious_regions": [{"bbox": [100, 100, 200, 200]}]},
         "truth_bbox": [100, 100, 200, 200]},
        # miss: local truth is edited, but the prediction is not Tampered and
        # has no valid box; it is still in the main denominator with IoU 0.
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Tampered"},
         "truth_bbox": [100, 100, 200, 200],
         "final_verdict": {"verdict": "Real", "local_manipulation": "Not tampered"}},
    ]
    report = evaluate_overall_truth(records)
    assert report["localization_n"] == 2
    assert report["localization_iou_mean"] == 0.5
    assert report["localization_localized_n"] == 1
    assert report["localization_iou_mean_localized"] == 1.0


def test_missing_truth_bbox_is_detection_only_and_iou_zero_needs_a_box():
    records = [
        # edited, but no localization truth: count detection, not IoU
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Tampered"},
         "final_verdict": {"verdict": "Fake", "local_manipulation": "Tampered",
                           "suspicious_regions": [{"bbox": [10, 10, 20, 20]}]}},
        # localization truth exists, prediction says Tampered, but no valid
        # predicted box; stored iou=0 must not make it "localized".
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Tampered"},
         "truth_bbox": [100, 100, 200, 200],
         "iou": 0.0,
         "final_verdict": {"verdict": "Fake", "local_manipulation": "Tampered",
                           "suspicious_regions": []}},
        # valid box, no overlap: IoU 0 still belongs to the localized mean.
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Tampered"},
         "truth_bbox": [100, 100, 200, 200],
         "final_verdict": {"verdict": "Fake", "local_manipulation": "Tampered",
                           "suspicious_regions": [{"bbox": [500, 500, 600, 600]}]}},
        # perfect localization
        {"task_truth": {"whole_image_generation": "Real",
                        "local_manipulation": "Tampered"},
         "truth_bbox": [100, 100, 200, 200],
         "final_verdict": {"verdict": "Fake", "local_manipulation": "Tampered",
                           "suspicious_regions": [{"bbox": [100, 100, 200, 200]}]}},
    ]
    report = evaluate_overall_truth(records)
    assert report["local_edited_n"] == 4
    assert report["local_detected"] == 4
    # Only three records have localization truth.
    assert report["localization_n"] == 3
    assert report["localization_iou_mean"] == 1.0 / 3.0
    # The no-box record is not localized; the non-overlap box is.
    assert report["localization_localized_n"] == 2
    assert report["localization_iou_mean_localized"] == 0.5
