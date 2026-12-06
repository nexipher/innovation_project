#!/usr/bin/env python3
"""Analyze the 8-image autonomous deep smoke.

Localization uses the historical bbox-vs-mask IoU: the final suspicious bbox is
converted to original-image pixels and intersected with the truth mask.  The
main mean includes every edited image with a mask; a miss or invalid box is 0.
The localized-only mean uses only samples that actually supplied a valid box.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.eval_overall_truth import (  # noqa: E402
    bbox_iou,
    evaluate_overall_truth,
    valid_bbox,
)

SMOKE = ROOT / "sft_data/deep_smoke8_20261206"
SAMPLES = SMOKE / "samples.json"
RUN = SMOKE / "run_base"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def mask_bbox(mask: np.ndarray):
    ys, xs = np.where(mask)
    if not ys.size:
        return None
    h, w = mask.shape
    return [round(ys.min() / h * 1000), round(xs.min() / w * 1000),
            round((ys.max() + 1) / h * 1000), round((xs.max() + 1) / w * 1000)]


def bbox_mask_iou(bbox, mask_path: Path):
    mask = np.asarray(Image.open(mask_path).convert("L")) > 0
    h, w = mask.shape
    if not valid_bbox(bbox):
        return None, mask
    y1, x1, y2, x2 = bbox
    px1, px2 = round(x1 / 1000 * w), round(x2 / 1000 * w)
    py1, py2 = round(y1 / 1000 * h), round(y2 / 1000 * h)
    box = np.zeros((h, w), bool)
    box[py1:py2, px1:px2] = True
    inter = int((box & mask).sum())
    union = int((box | mask).sum())
    return (inter / union if union else 0.0), mask


def main() -> int:
    samples = {row["sample_id"]: row for row in load(SAMPLES)["samples"]}
    records = load(RUN / "records.json")
    rows = []
    for record in records:
        sid = record["sample_id"]
        sample = samples.get(sid, {})
        trace = load(ROOT / record["trace_path"])
        verdict = trace.get("final_verdict") or {}
        whole = verdict.get("whole_image_generation")
        overall = verdict.get("verdict")
        local = verdict.get("local_manipulation")
        local_truth = sample.get("local_manipulation")
        regions = [r for r in (verdict.get("suspicious_regions") or [])
                   if isinstance(r, dict)]
        best_bbox, best_iou, mask = None, None, None
        mask_path = sample.get("mask_path")
        if mask_path:
            for region in regions:
                bbox = region.get("bbox")
                iou, loaded_mask = bbox_mask_iou(bbox, ROOT / mask_path)
                if iou is not None and (best_iou is None or iou > best_iou):
                    best_bbox, best_iou, mask = bbox, iou, loaded_mask
        if mask is None and mask_path:
            mask = np.asarray(Image.open(ROOT / mask_path).convert("L")) > 0
        localized = bool(local == "Tampered" and best_bbox is not None
                         and valid_bbox(best_bbox))
        truth_bbox = mask_bbox(mask) if mask is not None else None
        eval_record = {
            **sample,
            "task_truth": {
                "whole_image_generation": sample.get("whole_image_generation"),
                "local_manipulation": local_truth,
            },
            "final_verdict": verdict,
            "truth_bbox": truth_bbox,
            "iou": best_iou if localized else None,
            "localized": localized,
        }
        checks = verdict.get("last_check_checks") or record.get("last_check_checks") or []
        coverage_checks = [c for c in checks if c.get("kind") == "coverage_review"]
        candidate_checks = [c for c in checks
                            if c.get("kind") == "candidate_exclusion"]
        feedback = [turn.get("value", "") for turn in (trace.get("conversations") or trace.get("conversation") or [])
                    if turn.get("from") == "user"
                    and "[System: LAST CHECK" in turn.get("value", "")]
        meta = trace.get("metadata") or {}
        counters = record.get("counters") or {}
        format_failure_turns = counters.get(
            "format_failure_turns", meta.get("format_failure_turns"))
        protocol_violations = counters.get(
            "protocol_violations", meta.get("protocol_violations"))
        unresolved = verdict.get("last_check_unresolved") or []
        rows.append({
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "source_truth": sample.get("whole_image_generation"),
            "local_truth": local_truth,
            "overall": overall,
            "whole": whole,
            "local": local,
            "overall_truth": eval_record.get("overall_truth")
            or ("Fake" if local_truth == "Tampered"
                or sample.get("whole_image_generation") == "AI-generated"
                else "Real"),
            "whole_sync": whole == overall,
            "calls": record.get("executed_order"),
            "expert_calls": record.get("expert_calls"),
            "local_bbox": best_bbox,
            "mask_iou": (round(best_iou, 6) if best_iou is not None else 0.0)
            if truth_bbox is not None else None,
            "localized": localized,
            "coverage_reviews": len(coverage_checks),
            "coverage_issue_codes": [c.get("issues") for c in coverage_checks],
            "candidate_reviews": len(candidate_checks),
            "candidate_ids": [cid for c in candidate_checks
                              for cid in (c.get("candidate_ids") or [])],
            "last_check_kinds": [c.get("kind") for c in checks],
            "last_check_feedback": len(feedback),
            "last_check_feedback_texts": feedback,
            "duplicate_feedback_text": len(feedback) != len(set(feedback)),
            "last_check_unresolved": unresolved,
            "halting_reason": record.get("halting_reason"),
            "format_failure_turns": format_failure_turns,
            "protocol_violations": protocol_violations,
            "skipped_duplicate_calls": meta.get("skipped_duplicate_calls"),
            "elapsed_s": record.get("elapsed_s"),
            "trace_path": record.get("trace_path"),
        })
    metrics = evaluate_overall_truth([{
        **samples[row["sample_id"]],
        "task_truth": {
            "whole_image_generation": samples[row["sample_id"]].get(
                "whole_image_generation"),
            "local_manipulation": samples[row["sample_id"]].get(
                "local_manipulation"),
        },
        "final_verdict": load(ROOT / row["trace_path"]).get("final_verdict"),
        "truth_bbox": (mask_bbox(np.asarray(Image.open(
            ROOT / samples[row["sample_id"]]["mask_path"]).convert("L")) > 0)
            if samples[row["sample_id"]].get("mask_path") else None),
        "iou": (row["mask_iou"] if row["localized"] else None),
        "localized": row["localized"],
    } for row in rows])
    summary = {
        "schema": "deep_smoke8_analysis/1",
        "n": len(rows),
        "metrics": metrics,
        "whole_field_sync_all": all(row["whole_sync"] for row in rows),
        "format_failures": sum(int(row.get("format_failure_turns") or 0)
                               for row in rows),
        "protocol_violations": sum(int(row.get("protocol_violations") or 0)
                                   for row in rows),
        "skipped_duplicate_calls": sum(
            int(row.get("skipped_duplicate_calls") or 0) for row in rows),
        "budget_exhausted": [row["sample_id"] for row in rows
                             if row["halting_reason"] == "budget_exhausted"
                             or any(u.get("reason") == "budget_exhausted"
                                    for u in (row["last_check_unresolved"] or []))],
        "duplicate_feedback_text": [row["sample_id"] for row in rows
                                    if row["duplicate_feedback_text"]],
        "conflicts": [row["sample_id"] for row in rows
                      if row["local"] == "Tampered"
                      and row["overall"] != "Fake"],
        "coverage_reviewed_conflicts": [
            row["sample_id"] for row in rows
            if row["local"] == "Tampered" and row["overall"] != "Fake"
            and row["coverage_reviews"] > 0],
        "rows": rows,
    }
    (RUN / "analysis.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 8-image autonomous deep smoke", "",
             f"- model: Qwen3-VL-8B-Instruct @ 0c351dd0, base, deep, FIRST LOOK off, LAST CHECK on",
             f"- samples: {len(rows)}", "",
             "| sample | source truth | overall truth | pred overall | whole field | local | calls | mask IoU | localized | coverage reviews | LAST CHECK feedback | dup calls skipped |",
             "|---|---|---|---|---|---|---|---:|---|---:|---:|---:|"]
    for row in rows:
        lines.append(
            f"| `{row['sample_id']}` | {row['source_truth']} | {row['overall_truth']} | {row['overall']} | "
            f"{row['whole']} | {row['local']} | {'→'.join(row['calls'] or [])} | "
            f"{row['mask_iou'] if row['mask_iou'] is not None else '—'} | "
            f"{row['localized']} | {row['coverage_reviews']} | "
            f"{row['last_check_feedback']} | "
            f"{row['skipped_duplicate_calls'] if row['skipped_duplicate_calls'] is not None else '—'} |")
    m = metrics
    lines += ["", "## Metrics", "",
              f"- overall accuracy: {m['overall_correct']}/{m['n']} = {m['overall_accuracy']}",
              f"- local detection: {m['local_detected']}/{m['local_edited_n']}",
              f"- unedited local FP: {m['local_false_positives']}/{m['unedited_n']}",
              f"- main IoU (all edited with localization truth): {m['localization_iou_mean']} (n={m['localization_n']})",
              f"- localized-only IoU: {m['localization_iou_mean_localized']} (n={m['localization_localized_n']})",
              f"- whole field sync all: {summary['whole_field_sync_all']}",
              f"- format failures: {summary['format_failures']}; protocol violations: {summary['protocol_violations']}",
              f"- skipped duplicate calls: {summary['skipped_duplicate_calls']}",
              f"- budget exhausted: {summary['budget_exhausted'] or 'none'}",
              f"- conflicts (local Tampered, overall != Fake): {summary['conflicts'] or 'none'}",
              f"- conflicts routed to coverage_review: {summary['coverage_reviewed_conflicts'] or 'none'}",
              f"- duplicate feedback text: {summary['duplicate_feedback_text'] or 'none'}",
              ""]
    (RUN / "review.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
