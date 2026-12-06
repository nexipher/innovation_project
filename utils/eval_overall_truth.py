"""Evaluation helpers for the new deep overall-truth schema.

Old records keep their historical ``whole_image_generation`` values
(Real / AI-generated / Uncertain).  New records carry
``output_schema=deep_overall_truth_v1`` and a controller-filled
``whole_image_generation`` equal to the overall verdict.

New metrics are deliberately reported once: overall Real/Fake accuracy, then
local detection, unchanged-image local false positives, and localization IoU.
"""

from __future__ import annotations

from typing import Iterable, Optional

OVERALL_VALUES = ("Real", "Fake", "Uncertain")


def truth_overall(record: dict) -> str:
    """Overall truth from the new field or the old task truth.

    The old whole-image-generation truth and the new overall truth are not the
    same: an authentic photograph with a later local edit is source-Real but
    overall-Fake.
    """
    if record.get("overall_truth") in OVERALL_VALUES:
        return record["overall_truth"]
    task = record.get("task_truth") or {}
    local = task.get("local_manipulation", record.get("local_truth"))
    whole = task.get("whole_image_generation", record.get("source_whole_truth",
                                                         record.get("whole_truth")))
    if local == "Tampered" or whole == "AI-generated":
        return "Fake"
    if whole == "Real" and local in ("Not tampered", "Not applicable", None):
        return "Real"
    return "Uncertain"


def prediction_overall(record: dict) -> Optional[str]:
    verdict = record.get("final_verdict", record.get("verdict"))
    if isinstance(verdict, str):
        return verdict
    if isinstance(verdict, dict):
        return verdict.get("verdict")
    return None


def prediction_local(record: dict) -> Optional[str]:
    verdict = record.get("final_verdict", record.get("verdict"))
    if isinstance(verdict, dict):
        return verdict.get("local_manipulation")
    return record.get("local_manipulation")


def prediction_region(record: dict) -> Optional[list]:
    verdict = record.get("final_verdict", record.get("verdict"))
    if not isinstance(verdict, dict):
        return None
    regions = verdict.get("suspicious_regions") or []
    if regions and isinstance(regions[0], dict):
        return regions[0].get("bbox")
    return None


def bbox_iou(left: Optional[list], right: Optional[list]) -> Optional[float]:
    if not left or not right or len(left) != 4 or len(right) != 4:
        return None
    ly1, lx1, ly2, lx2 = (float(v) for v in left)
    ry1, rx1, ry2, rx2 = (float(v) for v in right)
    inter_h = max(0.0, min(ly2, ry2) - max(ly1, ry1))
    inter_w = max(0.0, min(lx2, rx2) - max(lx1, rx1))
    inter = inter_h * inter_w
    left_area = max(0.0, ly2 - ly1) * max(0.0, lx2 - lx1)
    right_area = max(0.0, ry2 - ry1) * max(0.0, rx2 - rx1)
    union = left_area + right_area - inter
    return None if union <= 0 else inter / union


def evaluate_overall_truth(records: Iterable[dict]) -> dict:
    """Compute the new report's metrics once.

    Each record needs truth fields (`task_truth` or `overall_truth`) and a
    prediction (`final_verdict`/`verdict`).  Local truth comes from
    `task_truth.local_manipulation` or `local_truth`; source truth is kept only
    for the archived old interpretation.
    """
    rows = list(records or [])
    total = len(rows)
    correct = abstain = 0
    local_tp = local_fn = local_fp = local_tn = 0
    # Main localization denominator: every edited image with truth.  A miss or
    # an invalid/absent predicted box contributes 0, not an exclusion.
    all_ious = []
    localized_ious = []
    for record in rows:
        truth = truth_overall(record)
        predicted = prediction_overall(record)
        if predicted == "Uncertain" or predicted is None:
            abstain += 1
        if predicted == truth:
            correct += 1
        task = record.get("task_truth") or {}
        local_truth = task.get("local_manipulation", record.get("local_truth"))
        local_pred = prediction_local(record)
        if local_truth == "Tampered":
            if local_pred == "Tampered":
                local_tp += 1
            else:
                local_fn += 1
            iou = record.get("iou")
            if iou is None:
                iou = bbox_iou(prediction_region(record),
                               record.get("truth_bbox"))
            if iou is None:
                all_ious.append(0.0)
            else:
                value = float(iou)
                all_ious.append(value)
                localized_ious.append(value)
        elif local_truth in ("Not tampered", "Not applicable"):
            if local_pred == "Tampered":
                local_fp += 1
            else:
                local_tn += 1
    edited_n = local_tp + local_fn
    return {
        "schema": "overall_truth_eval/2",
        "n": total,
        "overall_correct": correct,
        "overall_abstain": abstain,
        "overall_accuracy": (correct / total) if total else None,
        "local_edited_n": edited_n,
        "local_detected": local_tp,
        "local_detection_rate": (local_tp / edited_n) if edited_n else None,
        "unedited_n": local_tn + local_fp,
        "local_false_positives": local_fp,
        "local_false_positive_rate": (local_fp / (local_tn + local_fp)
                                      if (local_tn + local_fp) else None),
        # Main metric: all edited images are in the denominator; miss/invalid
        # box = 0.  The second mean deliberately excludes those images and
        # reports its own denominator.
        "localization_iou_mean": ((sum(all_ious) / len(all_ious))
                                  if all_ious else None),
        "localization_n": len(all_ious),
        "localization_iou_mean_localized": (
            sum(localized_ious) / len(localized_ious)
            if localized_ious else None),
        "localization_localized_n": len(localized_ious),
    }
