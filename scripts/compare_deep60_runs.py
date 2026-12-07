#!/usr/bin/env python3
"""Compare two completed 60-image autonomous deep runs under one metric.

Used for the §14.97 baseline (51/60) vs the §14.99 PROBE-five-band rerun.
Both runs share the locked sample manifest and image files.  Overall truth,
local detection, local false positives and IoU follow the §14.97 rules:
overall truth is Fake when the source is AI-generated or a local edit is
present, otherwise Real; every edited image with a valid mask stays in the
IoU denominator and a miss or an invalid/absent predicted box scores 0.
Bbox-to-mask-bbox is the primary IoU; bbox-to-mask-pixel is also reported.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.parser import Parser  # noqa: E402

DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def valid_bbox(bbox) -> bool:
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        return False
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in bbox):
        return False
    y1, x1, y2, x2 = (float(v) for v in bbox)
    return 0 <= y1 < y2 <= 1000 and 0 <= x1 < x2 <= 1000


def bbox_iou(left, right) -> float:
    ly1, lx1, ly2, lx2 = (float(v) for v in left)
    ry1, rx1, ry2, rx2 = (float(v) for v in right)
    inter = (max(0.0, min(ly2, ry2) - max(ly1, ry1))
             * max(0.0, min(lx2, rx2) - max(lx1, rx1)))
    union = ((ly2 - ly1) * (lx2 - lx1)
             + (ry2 - ry1) * (rx2 - rx1) - inter)
    return inter / union if union > 0 else 0.0


def mask_and_truth(sample: dict):
    """Load a non-empty truth mask and image size, resizing mask to image."""
    mask_path = sample.get("mask_path")
    image_path = sample.get("path")
    if not mask_path or not image_path:
        return None
    image_path = ROOT / image_path
    mask_path = ROOT / mask_path
    if not image_path.exists() or not mask_path.exists():
        return None
    try:
        with Image.open(image_path) as image:
            width, height = image.size
        with Image.open(mask_path) as image:
            mask_image = image.convert("L")
        if mask_image.size != (width, height):
            mask_image = mask_image.resize((width, height), Image.NEAREST)
        mask = np.asarray(mask_image) > 0
    except Exception:  # noqa: BLE001
        return None
    if not mask.any():
        return None
    ys, xs = np.where(mask)
    truth_bbox = [int(ys.min()), int(xs.min()),
                  int(ys.max()) + 1, int(xs.max()) + 1]
    return width, height, mask, truth_bbox


def pred_boxes(verdict: dict) -> list[list[float]]:
    boxes = []
    for item in verdict.get("suspicious_regions") or []:
        if not isinstance(item, dict):
            continue
        bbox = item.get("bbox")
        if valid_bbox(bbox):
            boxes.append([float(v) for v in bbox])
    return boxes


def iou_for_record(record: dict, trace: dict, mask_data) -> dict:
    """Mask-bbox and mask-pixel IoU for one edited image (0 on a miss)."""
    if mask_data is None:
        return {"mask_ok": False, "iou_bbox": None, "iou_mask": None,
                "localized": False, "bbox": None}
    width, height, mask, truth_bbox = mask_data
    localized = record.get("local_manipulation") == "Tampered"
    boxes = pred_boxes(trace.get("final_verdict") or {})
    best_bbox = 0.0
    best_mask = 0.0
    best_box = None
    for bbox in boxes:
        y0, x0, y1, x1 = bbox
        py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
        px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
        value_bbox = bbox_iou([py0, px0, py1, px1], truth_bbox) if localized else 0.0
        box_mask = np.zeros((height, width), bool)
        box_mask[py0:py1, px0:px1] = True
        inter = int((box_mask & mask).sum())
        union = int((box_mask | mask).sum())
        value_mask = inter / union if union else 0.0
        if best_box is None or value_mask > best_mask:
            best_box = [py0, px0, py1, px1]
        best_bbox = max(best_bbox, value_bbox)
        best_mask = max(best_mask, value_mask)
    if not boxes or not localized:
        return {"mask_ok": True, "iou_bbox": 0.0, "iou_mask": 0.0,
                "localized": False, "bbox": None}
    if best_box is None:
        best_box = [0, 0, height, width]
    return {"mask_ok": True, "iou_bbox": float(best_bbox),
            "iou_mask": float(best_mask), "localized": True,
            "bbox": [int(round(v / denom * 1000)) for v, denom in
                     zip(best_box, (height, width, height, width))]}


def truth_overall(sample: dict) -> str:
    if (sample.get("local_manipulation") == "Tampered"
            or sample.get("whole_image_generation") == "AI-generated"):
        return "Fake"
    return "Real"


def is_abstain(value) -> bool:
    return value is None or value == "Uncertain"


def last_check_changes(conversations: list[dict]) -> list[dict]:
    changes = []
    previous = None
    waiting = False
    for turn in conversations or []:
        text = turn.get("value") or ""
        if turn.get("from") == "user" and "[System: LAST CHECK" in text:
            waiting = True
            continue
        if turn.get("from") != "gpt":
            continue
        verdict = Parser.parse_verdict(text)
        if not isinstance(verdict, dict):
            continue
        if waiting and previous is not None:
            before = {"verdict": previous.get("verdict"),
                      "local": previous.get("local_manipulation")}
            after = {"verdict": verdict.get("verdict"),
                     "local": verdict.get("local_manipulation")}
            if before != after:
                changes.append({"before": before, "after": after})
        previous = verdict
        waiting = False
    return changes


def records_from_run(run_dir: Path) -> dict[str, dict]:
    out = {}
    for batch in (1, 2):
        path = run_dir / f"batch{batch}" / "records.json"
        if not path.exists():
            raise SystemExit(f"missing completed records: {path}")
        out.update({item["sample_id"]: item for item in load(path)})
    return out


def score_record(record: dict, sample: dict) -> dict:
    trace = load(ROOT / record["trace_path"])
    iou = iou_for_record(record, trace, mask_and_truth(sample))
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample["dataset"],
        "class": sample.get("class"),
        "truth": truth_overall(sample),
        "truth_local": sample.get("local_manipulation"),
        "truth_whole": sample.get("whole_image_generation"),
        "verdict": record.get("verdict"),
        "whole": record.get("whole_image_generation"),
        "local": record.get("local_manipulation"),
        "certainty": record.get("certainty"),
        "report": record.get("report"),
        "expert_calls": int(record.get("expert_calls") or 0),
        "probe_score": record.get("probe_score"),
        "trufor_score": record.get("trufor_score"),
        "pim_called": record.get("pim_called"),
        "model_turns": record.get("model_turns"),
        "halting_reason": record.get("halting_reason"),
        "elapsed_s": float(record.get("elapsed_s") or 0.0),
        "executed_order": record.get("executed_order") or [],
        "trace_path": record.get("trace_path"),
        "iou_bbox": iou["iou_bbox"],
        "iou_mask": iou["iou_mask"],
        "mask_ok": iou["mask_ok"],
        "localized": iou["localized"],
        "pred_bbox": iou["bbox"],
        "last_check_changes": last_check_changes(trace.get("conversations") or []),
        "coverage_check": (trace.get("final_verdict") or {}).get("coverage_check"),
        "last_check_checks": (trace.get("final_verdict") or {}).get(
            "last_check_checks") or [],
    }


def metrics_for(rows: list[dict], arm: str) -> dict:
    n = len(rows)
    authentic = [r for r in rows if r["class"] == "authentic"]
    edited = [r for r in rows if r["truth_local"] == "Tampered"]
    unedited = [r for r in rows if r["truth_local"] != "Tampered"]
    iou_bbox = [r[f"{arm}_iou_bbox"] for r in edited
                if r[f"{arm}_mask_ok"]]
    iou_mask = [r[f"{arm}_iou_mask"] for r in edited
                if r[f"{arm}_mask_ok"]]
    calls = [r[f"{arm}_expert_calls"] for r in rows]
    times = [r[f"{arm}_elapsed_s"] for r in rows]
    correct = sum(1 for r in rows if r[f"{arm}_verdict"] == r["truth"])
    return {
        "n": n,
        "correct": correct,
        "accuracy_with_abstain_denominator": correct / n if n else None,
        "abstain": sum(1 for r in rows if is_abstain(r[f"{arm}_verdict"])),
        "real_n": len(authentic),
        "real_false_positive": sum(1 for r in authentic
                                   if r[f"{arm}_verdict"] == "Fake"),
        "edited_n": len(edited),
        "local_tampered": sum(1 for r in edited
                              if r[f"{arm}_local"] == "Tampered"),
        "unedited_n": len(unedited),
        "local_false_positive": sum(1 for r in unedited
                                    if r[f"{arm}_local"] == "Tampered"),
        "iou_bbox_mean": sum(iou_bbox) / len(iou_bbox) if iou_bbox else None,
        "iou_bbox_n": len(iou_bbox),
        "iou_mask_mean": sum(iou_mask) / len(iou_mask) if iou_mask else None,
        "iou_mask_n": len(iou_mask),
        "localized_n": sum(1 for r in edited if r[f"{arm}_localized"]),
        "calls_total": sum(calls),
        "calls_mean": round(statistics.mean(calls), 2) if calls else None,
        "elapsed_s_total": round(sum(times), 1),
        "elapsed_s_mean": round(statistics.mean(times), 2) if times else None,
        "whole_sync": sum(1 for r in rows if r[f"{arm}_whole"]
                          == r[f"{arm}_verdict"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--current", type=Path, required=True)
    args = parser.parse_args()
    baseline = args.baseline.resolve()
    current = args.current.resolve()

    samples = []
    for batch in (1, 2):
        samples.extend(load(current / f"manifests/batch{batch}.json")["samples"])
    base_records = records_from_run(baseline)
    cur_records = records_from_run(current)

    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        b = score_record(base_records[sid], sample)
        c = score_record(cur_records[sid], sample)
        row = {"sample_id": sid, "dataset": sample["dataset"],
               "class": sample.get("class"),
               "pair_id": sample.get("pair_id"),
               "truth": c["truth"], "truth_local": c["truth_local"],
               "truth_whole": c["truth_whole"]}
        for key in ("verdict", "whole", "local", "certainty", "report",
                    "expert_calls", "probe_score", "trufor_score", "pim_called",
                    "model_turns", "halting_reason", "elapsed_s",
                    "executed_order", "trace_path", "iou_bbox", "iou_mask",
                    "mask_ok", "localized", "pred_bbox",
                    "last_check_changes", "coverage_check", "last_check_checks"):
            row[f"base_{key}"] = b[key]
            row[f"cur_{key}"] = c[key]
        rows.append(row)

    base_metrics = metrics_for(rows, "base")
    cur_metrics = metrics_for(rows, "cur")
    per_dataset = {}
    for dataset in DATASETS:
        subset = [r for r in rows if r["dataset"] == dataset]
        per_dataset[dataset] = {
            "base": metrics_for(subset, "base"),
            "cur": metrics_for(subset, "cur"),
        }

    changed_overall = [r["sample_id"] for r in rows
                       if r["base_verdict"] != r["cur_verdict"]]
    changed_local = [r["sample_id"] for r in rows
                     if r["base_local"] != r["cur_local"]]
    summary = {
        "schema": "deep60_probe_bands_comparison/1",
        "baseline": str(baseline),
        "current": str(current),
        "baseline_metrics": base_metrics,
        "current_metrics": cur_metrics,
        "per_dataset": per_dataset,
        "comparison": {
            "overall_changed": len(changed_overall),
            "overall_changed_ids": changed_overall,
            "local_changed": len(changed_local),
            "local_changed_ids": changed_local,
            "current_abstain_ids": [r["sample_id"] for r in rows
                                    if is_abstain(r["cur_verdict"])],
            "current_real_fp_ids": [r["sample_id"] for r in rows
                                    if r["class"] == "authentic"
                                    and r["cur_verdict"] == "Fake"],
            "current_local_fp_ids": [r["sample_id"] for r in rows
                                     if r["truth_local"] != "Tampered"
                                     and r["cur_local"] == "Tampered"],
            "current_local_miss_ids": [r["sample_id"] for r in rows
                                       if r["truth_local"] == "Tampered"
                                       and r["cur_local"] != "Tampered"],
            "current_last_check_changed_ids": [
                r["sample_id"] for r in rows if r["cur_last_check_changes"]],
        },
    }

    out = current / "comparison"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow([
            "sample_id", "dataset", "class", "truth", "truth_local",
            "base_verdict", "cur_verdict", "base_local", "cur_local",
            "base_iou_bbox", "cur_iou_bbox", "base_probe", "cur_probe",
            "base_calls", "cur_calls", "changed_overall", "changed_local"])
        for row in rows:
            writer.writerow([
                row["sample_id"], row["dataset"], row["class"], row["truth"],
                row["truth_local"], row["base_verdict"], row["cur_verdict"],
                row["base_local"], row["cur_local"], row["base_iou_bbox"],
                row["cur_iou_bbox"], row["base_probe_score"],
                row["cur_probe_score"],
                row["base_expert_calls"], row["cur_expert_calls"],
                int(row["base_verdict"] != row["cur_verdict"]),
                int(row["base_local"] != row["cur_local"])])
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
