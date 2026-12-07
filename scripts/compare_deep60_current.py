#!/usr/bin/env python3
"""Compare the current 60-image autonomous deep Base with the §14.84 run.

The current run is scored with the unified overall-truth schema:
overall truth is Fake when the source is AI-generated or a local edit is
present, otherwise Real.  Localization uses the §14.84 bbox-to-mask-bbox
matching as the primary comparable metric and also reports a bbox-to-mask-pixel
variant.  Every edited image with a valid mask stays in the IoU denominator;
a miss or an invalid/absent predicted box scores 0.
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

DEFAULT_RUN = ROOT / "sft_data/deep60_current_20261207"
DEFAULT_OLD = Path("/root/autodl-tmp/innovation_project_baseline60")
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
    inter_h = max(0.0, min(ly2, ry2) - max(ly1, ry1))
    inter_w = max(0.0, min(lx2, rx2) - max(lx1, rx1))
    inter = inter_h * inter_w
    union = ((ly2 - ly1) * (lx2 - lx1)
             + (ry2 - ry1) * (rx2 - rx1) - inter)
    return inter / union if union > 0 else 0.0


def mask_and_truth(sample: dict, root: Path):
    """Load a non-empty truth mask and the image size, resizing to the image."""
    mask_path = sample.get("mask_path")
    image_path = sample.get("path")
    if not mask_path or not image_path:
        return None
    image_path = root / image_path
    mask_path = root / mask_path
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


def iou_for_record(record: dict, trace: dict, sample: dict, root: Path,
                   mask_data) -> dict:
    """Return mask-bbox and mask-pixel IoU for one edited image.

    ``miss`` or an invalid/absent predicted box returns 0.0 for both metrics.
    The record never leaves the denominator when the mask is valid.
    """
    if mask_data is None:
        return {"mask_ok": False, "iou_bbox": None, "iou_mask": None,
                "localized": False, "bbox": None}
    width, height, mask, truth_bbox = mask_data
    localized = (record.get("local_manipulation") == "Tampered")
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
        if localized:
            value_bbox = bbox_iou([py0, px0, py1, px1], truth_bbox)
        else:
            value_bbox = 0.0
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
    """Verdicts emitted after a LAST CHECK versus the immediately prior one."""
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
            before = {
                "verdict": previous.get("verdict"),
                "local": previous.get("local_manipulation"),
            }
            after = {
                "verdict": verdict.get("verdict"),
                "local": verdict.get("local_manipulation"),
            }
            if before != after:
                changes.append({"before": before, "after": after})
        previous = verdict
        waiting = False
    return changes


def records_from_batches(run_dir: Path, batches=(1, 2)) -> list[dict]:
    records = []
    for batch in batches:
        path = run_dir / f"batch{batch}" / "records.json"
        if path.exists():
            records.extend(load(path))
            continue
        jsonl = run_dir / f"batch{batch}" / "records.jsonl"
        if jsonl.exists():
            for line in jsonl.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return records


def old_records(old_root: Path) -> list[dict]:
    base = old_root / "sft_data/five_dataset_baseline60_20261206"
    records = []
    for batch in (1, 2):
        records.extend(load(base / f"batch{batch}/deep/records.json"))
    return records


def trace_for(record: dict, root: Path) -> dict:
    return load(root / record["trace_path"])


def score_row(sample: dict, record: dict, root: Path, mask_data) -> dict:
    trace = trace_for(record, root)
    iou = iou_for_record(record, trace, sample, root, mask_data)
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample["dataset"],
        "class": sample.get("class"),
        "batch": sample.get("batch"),
        "pair_id": sample.get("pair_id"),
        "truth": {
            "overall": truth_overall(sample),
            "source_whole": sample.get("whole_image_generation"),
            "local": sample.get("local_manipulation"),
        },
        "verdict": record.get("verdict"),
        "whole": record.get("whole_image_generation"),
        "local": record.get("local_manipulation"),
        "certainty": record.get("certainty"),
        "report": record.get("report"),
        "synthesis": record.get("synthesis"),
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
        "coverage_check": (trace.get("final_verdict") or {}).get("coverage_check"),
        "last_check_checks": (trace.get("final_verdict") or {}).get(
            "last_check_checks") or [],
        "last_check_unresolved": (trace.get("final_verdict") or {}).get(
            "last_check_unresolved"),
        "last_check_changes": last_check_changes(
            trace.get("conversations") or []),
        "conversations": trace.get("conversations") or [],
    }


def metrics(rows: list[dict], arm: str) -> dict:
    n = len(rows)
    truth = [r["truth"]["overall"] for r in rows]
    pred = [r["verdict"] for r in rows]
    authentic = [r for r in rows if r["class"] == "authentic"]
    edited = [r for r in rows if r["truth"]["local"] == "Tampered"]
    unedited = [r for r in rows if r["truth"]["local"] != "Tampered"]
    iou_bbox = [r[f"iou_{arm}_bbox"] for r in rows
                if r["truth"]["local"] == "Tampered"
                and r.get(f"iou_{arm}_mask_ok")]
    iou_mask = [r[f"iou_{arm}_mask"] for r in rows
                if r["truth"]["local"] == "Tampered"
                and r.get(f"iou_{arm}_mask_ok")]
    localized = [r for r in rows
                 if r["truth"]["local"] == "Tampered"
                 and r.get(f"iou_{arm}_localized")]
    calls = [r[f"{arm}_calls"] for r in rows]
    times = [r[f"{arm}_elapsed_s"] for r in rows]
    return {
        "n": n,
        "correct": sum(1 for r in rows if r["verdict"] == r["truth"]["overall"]),
        "accuracy_with_abstain_denominator": (
            sum(1 for r in rows if r["verdict"] == r["truth"]["overall"]) / n
            if n else None),
        "abstain": sum(1 for r in rows if is_abstain(r["verdict"])),
        "real_n": len(authentic),
        "real_false_positive": sum(1 for r in authentic
                                   if r["verdict"] == "Fake"),
        "edited_n": len(edited),
        "local_tampered": sum(1 for r in edited
                              if r[f"{arm}_local"] == "Tampered"),
        "unedited_n": len(unedited),
        "local_false_positive": sum(1 for r in unedited
                                    if r[f"{arm}_local"] == "Tampered"),
        "iou_bbox_mean": (sum(iou_bbox) / len(iou_bbox)
                          if iou_bbox else None),
        "iou_bbox_n": len(iou_bbox),
        "iou_mask_mean": (sum(iou_mask) / len(iou_mask)
                          if iou_mask else None),
        "iou_mask_n": len(iou_mask),
        "localized_n": len(localized),
        "calls_total": sum(calls),
        "calls_mean": round(statistics.mean(calls), 2) if calls else None,
        "elapsed_s_total": round(sum(times), 1),
        "elapsed_s_mean": round(statistics.mean(times), 2) if times else None,
        "whole_sync": sum(1 for r in rows if r["whole"] == r["verdict"]),
    }


def add_arm_fields(rows: list[dict], arm: str, scored: dict[str, dict]) -> None:
    for row in rows:
        other = scored[row["sample_id"]]
        for key in ("verdict", "whole", "local", "report", "synthesis",
                    "expert_calls", "probe_score", "trufor_score", "pim_called",
                    "model_turns", "halting_reason", "elapsed_s",
                    "executed_order", "trace_path", "iou_bbox", "iou_mask",
                    "mask_ok", "localized", "pred_bbox",
                    "coverage_check", "last_check_checks",
                    "last_check_unresolved", "last_check_changes"):
            row[f"{arm}_{key}"] = other[key]


def pick_cases(rows: list[dict]) -> dict:
    def changed_overall(row):
        return row["old_verdict"] != row["new_verdict"]

    def changed_local(row):
        return row["old_local"] != row["new_local"]

    autosplice_edited = [r for r in rows
                         if r["dataset"] == "AutoSplice"
                         and r["truth"]["local"] == "Tampered"]
    editbench_base = [r for r in rows
                      if r["dataset"] == "EditBench"
                      and r["class"] == "generated_base"]
    return {
        "overall_changes": [r for r in rows if changed_overall(r)],
        "local_changes": [r for r in rows if changed_local(r)],
        "autosplice_edited": autosplice_edited,
        "editbench_base": editbench_base,
        "new_local_false_positive": [r for r in rows
                                     if r["truth"]["local"] != "Tampered"
                                     and r["new_local"] == "Tampered"],
        "new_local_miss": [r for r in rows
                           if r["truth"]["local"] == "Tampered"
                           and r["new_local"] != "Tampered"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--old-root", type=Path, default=DEFAULT_OLD)
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    old_root = args.old_root.resolve()
    config = load(run_dir / "run_config.json")
    samples = []
    for batch in (1, 2):
        samples.extend(load(run_dir / f"manifests/batch{batch}.json")["samples"])
    sample_map = {s["sample_id"]: s for s in samples}

    current_records = records_from_batches(run_dir)
    old = old_records(old_root)
    current_map = {r["sample_id"]: r for r in current_records}
    old_map = {r["sample_id"]: r for r in old}
    missing = [s["sample_id"] for s in samples
               if s["sample_id"] not in current_map or s["sample_id"] not in old_map]
    if missing:
        raise SystemExit(f"missing current/old records: {missing}")

    rows = []
    current_scored = {}
    old_scored = {}
    for sample in samples:
        sid = sample["sample_id"]
        mask_data = mask_and_truth(sample, ROOT)
        current_scored[sid] = score_row(sample, current_map[sid], ROOT,
                                        mask_data)
        old_scored[sid] = score_row(sample, old_map[sid], old_root,
                                    mask_data)
        row = {
            "sample_id": sid,
            "dataset": sample["dataset"],
            "class": sample.get("class"),
            "batch": sample.get("batch"),
            "pair_id": sample.get("pair_id"),
            "truth": current_scored[sid]["truth"],
        }
        add_arm_fields([row], "old", old_scored)
        add_arm_fields([row], "new", current_scored)
        # Metrics use the arm-prefixed fields.
        row["truth"] = current_scored[sid]["truth"]
        rows.append(row)

    # The table rows need the common truth/class fields for metric filtering.
    def arm_metrics(arm: str) -> dict:
        merged = []
        for row in rows:
            merged.append({**row, "verdict": row[f"{arm}_verdict"],
                           "local": row[f"{arm}_local"],
                           "calls": row[f"{arm}_expert_calls"],
                           "elapsed_s": row[f"{arm}_elapsed_s"],
                           "iou_bbox": row[f"{arm}_iou_bbox"],
                           "iou_mask": row[f"{arm}_iou_mask"],
                           "mask_ok": row[f"{arm}_mask_ok"],
                           "localized": row[f"{arm}_localized"],
                           "whole": row[f"{arm}_whole"]})
        return merged

    # Local metric filters need arm-specific labels; compute directly.
    def metrics_for(arm: str) -> dict:
        n = len(rows)
        authentic = [r for r in rows if r["class"] == "authentic"]
        edited = [r for r in rows if r["truth"]["local"] == "Tampered"]
        unedited = [r for r in rows if r["truth"]["local"] != "Tampered"]
        iou_bbox = [r[f"{arm}_iou_bbox"] for r in edited
                    if r[f"{arm}_mask_ok"]]
        iou_mask = [r[f"{arm}_iou_mask"] for r in edited
                    if r[f"{arm}_mask_ok"]]
        calls = [r[f"{arm}_expert_calls"] for r in rows]
        times = [r[f"{arm}_elapsed_s"] for r in rows]
        correct = sum(1 for r in rows
                      if r[f"{arm}_verdict"] == r["truth"]["overall"])
        return {
            "n": n,
            "correct": correct,
            "accuracy_with_abstain_denominator": correct / n if n else None,
            "abstain": sum(1 for r in rows
                           if is_abstain(r[f"{arm}_verdict"])),
            "real_n": len(authentic),
            "real_false_positive": sum(
                1 for r in authentic if r[f"{arm}_verdict"] == "Fake"),
            "edited_n": len(edited),
            "local_tampered": sum(1 for r in edited
                                  if r[f"{arm}_local"] == "Tampered"),
            "unedited_n": len(unedited),
            "local_false_positive": sum(
                1 for r in unedited if r[f"{arm}_local"] == "Tampered"),
            "iou_bbox_mean": (sum(iou_bbox) / len(iou_bbox)
                              if iou_bbox else None),
            "iou_bbox_n": len(iou_bbox),
            "iou_mask_mean": (sum(iou_mask) / len(iou_mask)
                              if iou_mask else None),
            "iou_mask_n": len(iou_mask),
            "localized_n": sum(1 for r in edited
                               if r[f"{arm}_localized"]),
            "calls_total": sum(calls),
            "calls_mean": round(statistics.mean(calls), 2) if calls else None,
            "elapsed_s_total": round(sum(times), 1),
            "elapsed_s_mean": round(statistics.mean(times), 2) if times else None,
            "whole_sync": (sum(1 for r in rows
                               if r[f"{arm}_whole"] == r[f"{arm}_verdict"])
                           if arm == "new" else None),
        }

    current_metrics = metrics_for("new")
    old_metrics = metrics_for("old")
    per_dataset = {}
    for dataset in DATASETS:
        subset = [r for r in rows if r["dataset"] == dataset]
        sub = {}
        for arm in ("old", "new"):
            merged = [dict(r) for r in subset]
            # Reuse metric logic inline for the subset.
            def sub_metrics(a):
                authentic = [r for r in merged if r["class"] == "authentic"]
                edited = [r for r in merged
                          if r["truth"]["local"] == "Tampered"]
                unedited = [r for r in merged
                            if r["truth"]["local"] != "Tampered"]
                ib = [r[f"{a}_iou_bbox"] for r in edited
                      if r[f"{a}_mask_ok"]]
                im = [r[f"{a}_iou_mask"] for r in edited
                      if r[f"{a}_mask_ok"]]
                calls = [r[f"{a}_expert_calls"] for r in merged]
                times = [r[f"{a}_elapsed_s"] for r in merged]
                correct = sum(1 for r in merged
                              if r[f"{a}_verdict"] == r["truth"]["overall"])
                return {
                    "n": len(merged), "correct": correct,
                    "abstain": sum(1 for r in merged
                                   if is_abstain(r[f"{a}_verdict"])),
                    "real_n": len(authentic),
                    "real_false_positive": sum(
                        1 for r in authentic if r[f"{a}_verdict"] == "Fake"),
                    "edited_n": len(edited),
                    "local_tampered": sum(
                        1 for r in edited if r[f"{a}_local"] == "Tampered"),
                    "unedited_n": len(unedited),
                    "local_false_positive": sum(
                        1 for r in unedited if r[f"{a}_local"] == "Tampered"),
                    "iou_bbox_mean": (sum(ib) / len(ib) if ib else None),
                    "iou_bbox_n": len(ib),
                    "iou_mask_mean": (sum(im) / len(im) if im else None),
                    "iou_mask_n": len(im),
                    "calls_total": sum(calls),
                    "calls_mean": (round(statistics.mean(calls), 2)
                                   if calls else None),
                    "elapsed_s_total": round(sum(times), 1),
                    "elapsed_s_mean": (round(statistics.mean(times), 2)
                                       if times else None),
                }
            sub[arm] = sub_metrics(arm)
        per_dataset[dataset] = sub

    # Per-image current report fields and old/new side-by-side.
    per_image = []
    for row in rows:
        per_image.append({
            "sample_id": row["sample_id"], "dataset": row["dataset"],
            "class": row["class"], "batch": row["batch"],
            "pair_id": row["pair_id"], "truth": row["truth"],
            "old": {k: row[f"old_{k}"] for k in (
                "verdict", "local", "report", "synthesis", "expert_calls",
                "probe_score", "trufor_score", "pim_called",
                "model_turns", "halting_reason", "elapsed_s",
                "executed_order", "trace_path", "iou_bbox", "iou_mask",
                "mask_ok", "localized", "pred_bbox",
                "last_check_unresolved")},
            "new": {k: row[f"new_{k}"] for k in (
                "verdict", "local", "report", "synthesis", "expert_calls",
                "probe_score", "trufor_score", "pim_called",
                "model_turns", "halting_reason", "elapsed_s",
                "executed_order", "trace_path", "iou_bbox", "iou_mask",
                "mask_ok", "localized", "pred_bbox",
                "last_check_unresolved")},
            "changed": {
                "overall": row["old_verdict"] != row["new_verdict"],
                "local": row["old_local"] != row["new_local"],
                "iou_bbox": row["old_iou_bbox"] != row["new_iou_bbox"],
            },
            "new_last_check_checks": row["new_last_check_checks"],
            "new_coverage_check": row["new_coverage_check"],
            "new_last_check_changes": row["new_last_check_changes"],
        })

    cases = pick_cases(rows)
    summary = {
        "schema": "deep60_current_comparison/1",
        "run_dir": str(run_dir),
        "old_root": str(old_root),
        "config": config,
        "n": len(rows),
        "current": current_metrics,
        "old": old_metrics,
        "per_dataset": per_dataset,
        "comparison": {
            "overall_changed": len(cases["overall_changes"]),
            "local_changed": len(cases["local_changes"]),
            "new_local_false_positive": len(cases["new_local_false_positive"]),
            "new_local_miss": len(cases["new_local_miss"]),
            "overall_changed_ids": [r["sample_id"] for r in cases["overall_changes"]],
            "local_changed_ids": [r["sample_id"] for r in cases["local_changes"]],
            "new_local_false_positive_ids": [r["sample_id"] for r in cases["new_local_false_positive"]],
            "new_local_miss_ids": [r["sample_id"] for r in cases["new_local_miss"]],
            "last_check_changed_ids": [
                r["sample_id"] for r in rows if r["new_last_check_changes"]],
            "last_check_change_count": sum(
                len(r["new_last_check_changes"]) for r in rows),
        },
    }
    comparison_dir = run_dir / "comparison"
    comparison_dir.mkdir(parents=True, exist_ok=True)
    (comparison_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (comparison_dir / "per_image.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (comparison_dir / "per_image.csv").open("w", newline="",
                                                  encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "sample_id", "dataset", "class", "truth_overall", "truth_local",
            "old_verdict", "new_verdict", "old_local", "new_local",
            "old_iou_bbox", "new_iou_bbox", "old_iou_mask", "new_iou_mask",
            "old_calls", "new_calls", "old_elapsed_s", "new_elapsed_s",
            "changed_overall", "changed_local"])
        for r in rows:
            writer.writerow([
                r["sample_id"], r["dataset"], r["class"],
                r["truth"]["overall"], r["truth"]["local"],
                r["old_verdict"], r["new_verdict"],
                r["old_local"], r["new_local"],
                r["old_iou_bbox"], r["new_iou_bbox"],
                r["old_iou_mask"], r["new_iou_mask"],
                r["old_expert_calls"], r["new_expert_calls"],
                r["old_elapsed_s"], r["new_elapsed_s"],
                int(r["old_verdict"] != r["new_verdict"]),
                int(r["old_local"] != r["new_local"]),
            ])
    def fmt(value, digits=3):
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.{digits}f}"
        return str(value)

    def frac(value, denominator):
        return f"{value}/{denominator}" if denominator else "—"

    lines = [
        "# 60-image autonomous deep Base: §14.84 vs current",
        "",
        f"- current run: `{run_dir}`",
        f"- current pipeline: `{config.get('pipeline_commit')}`; "
        f"old reference: `{old_root}`",
        f"- n={len(rows)}; abstentions stay in the overall denominator",
        "- main localization: §14.84 bbox-to-mask-bbox IoU; every edited "
        "image with a valid mask is in the denominator and a miss/unlocalized "
        "prediction is 0. The mask-pixel variant is shown as a sensitivity check.",
        "",
        "## Overall",
        "",
        "| metric | old §14.84 | current |",
        "|---|---:|---:|",
        f"| overall correct | {frac(old_metrics['correct'], old_metrics['n'])} | "
        f"{frac(current_metrics['correct'], current_metrics['n'])} |",
        f"| abstain | {old_metrics['abstain']} | {current_metrics['abstain']} |",
        f"| authentic false positive | "
        f"{frac(old_metrics['real_false_positive'], old_metrics['real_n'])} | "
        f"{frac(current_metrics['real_false_positive'], current_metrics['real_n'])} |",
        f"| edited local Tampered | "
        f"{frac(old_metrics['local_tampered'], old_metrics['edited_n'])} | "
        f"{frac(current_metrics['local_tampered'], current_metrics['edited_n'])} |",
        f"| unedited local false positive | "
        f"{frac(old_metrics['local_false_positive'], old_metrics['unedited_n'])} | "
        f"{frac(current_metrics['local_false_positive'], current_metrics['unedited_n'])} |",
        f"| IoU mask-bbox | {fmt(old_metrics['iou_bbox_mean'])} "
        f"(n={old_metrics['iou_bbox_n']}) | "
        f"{fmt(current_metrics['iou_bbox_mean'])} "
        f"(n={current_metrics['iou_bbox_n']}) |",
        f"| IoU mask-pixel | {fmt(old_metrics['iou_mask_mean'])} "
        f"(n={old_metrics['iou_mask_n']}) | "
        f"{fmt(current_metrics['iou_mask_mean'])} "
        f"(n={current_metrics['iou_mask_n']}) |",
        f"| expert calls | {old_metrics['calls_total']} "
        f"({fmt(old_metrics['calls_mean'], 2)}) | "
        f"{current_metrics['calls_total']} "
        f"({fmt(current_metrics['calls_mean'], 2)}) |",
        f"| elapsed s | {fmt(old_metrics['elapsed_s_total'], 1)} "
        f"({fmt(old_metrics['elapsed_s_mean'], 2)}) | "
        f"{fmt(current_metrics['elapsed_s_total'], 1)} "
        f"({fmt(current_metrics['elapsed_s_mean'], 2)}) |",
        f"| whole field == verdict | — | "
        f"{current_metrics['whole_sync']}/{current_metrics['n']} |",
        "",
        "## Per dataset",
        "",
        "| dataset | overall old→new | abstain old→new | authentic FP old→new | "
        "local TP old→new | local FP old→new | IoU mask-bbox old→new | "
        "calls old→new | elapsed s old→new |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for dataset in DATASETS:
        old_d = per_dataset[dataset]["old"]
        new_d = per_dataset[dataset]["new"]
        lines.append(
            f"| {dataset} | "
            f"{frac(old_d['correct'], old_d['n'])} → "
            f"{frac(new_d['correct'], new_d['n'])} | "
            f"{old_d['abstain']} → {new_d['abstain']} | "
            f"{frac(old_d['real_false_positive'], old_d['real_n'])} → "
            f"{frac(new_d['real_false_positive'], new_d['real_n'])} | "
            f"{frac(old_d['local_tampered'], old_d['edited_n'])} → "
            f"{frac(new_d['local_tampered'], new_d['edited_n'])} | "
            f"{frac(old_d['local_false_positive'], old_d['unedited_n'])} → "
            f"{frac(new_d['local_false_positive'], new_d['unedited_n'])} | "
            f"{fmt(old_d['iou_bbox_mean'])} → {fmt(new_d['iou_bbox_mean'])} | "
            f"{old_d['calls_total']} → {new_d['calls_total']} | "
            f"{fmt(old_d['elapsed_s_total'], 1)} → "
            f"{fmt(new_d['elapsed_s_total'], 1)} |")
    lines += [
        "",
        "## Files",
        "",
        f"- `{comparison_dir / 'summary.json'}`",
        f"- `{comparison_dir / 'per_image.json'}` (full current/old reports)",
        f"- `{comparison_dir / 'per_image.csv'}`",
        f"- current records/traces: `{run_dir}/batch1`, `{run_dir}/batch2`",
        "",
    ]
    (comparison_dir / "report.md").write_text("\n".join(lines),
                                               encoding="utf-8")
    print(json.dumps({"current": current_metrics, "old": old_metrics,
                      "per_dataset": per_dataset,
                      "comparison": summary["comparison"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
