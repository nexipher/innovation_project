#!/usr/bin/env python3
"""Aggregate the 60-image fast/deep five-dataset baseline.

All metrics are offline.  An abstention stays in the denominator and is also
reported separately.  Localization IoU is computed only for edited images
with a mask; authentic/generated images have no localization denominator.
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data/five_dataset_baseline60_20261206"
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT))


def _mask(shape, mask_path):
    if not mask_path:
        return None
    mask = cv2.imread(str(ROOT / mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return None
    if mask.shape != tuple(shape):
        mask = cv2.resize(mask, (shape[1], shape[0]),
                          interpolation=cv2.INTER_NEAREST)
    return mask > 0


def _bbox_iou(a, b):
    ay0, ax0, ay1, ax1 = a
    by0, bx0, by1, bx1 = b
    inter = max(0, min(ay1, by1) - max(ay0, by0)) * max(
        0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def localization(trace_path: Path, image_path: str, mask_path):
    if not mask_path:
        return None
    trace = load(trace_path)
    verdict = trace.get("final_verdict") or {}
    try:
        with Image.open(ROOT / image_path) as image:
            width, height = image.size
    except Exception:  # noqa: BLE001
        return None
    truth = _mask((height, width), mask_path)
    if truth is None:
        return None
    ys, xs = np.where(truth)
    if not ys.size:
        return None
    truth_bbox = [int(ys.min()), int(xs.min()),
                  int(ys.max()) + 1, int(xs.max()) + 1]
    best = 0.0
    for item in verdict.get("suspicious_regions") or []:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [int(round(float(v))) for v in bbox]
        y0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        x0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        y1 = max(y0 + 1, min(height, int(round(y1 / 1000 * height))))
        x1 = max(x0 + 1, min(width, int(round(x1 / 1000 * width))))
        best = max(best, _bbox_iou([y0, x0, y1, x1], truth_bbox))
    return round(best, 6)


def record_map(batch: str, mode: str):
    path = OUT / f"batch{batch}" / mode / "records.json"
    records = load(path)
    return {record["sample_id"]: record for record in records}


def metrics(rows, mode: str):
    n = len(rows)
    if not n:
        return None
    correct = sum(r[mode]["verdict"] == r["label"] for r in rows)
    abstain = sum(r[mode]["verdict"] == "Uncertain" for r in rows)
    real = [r for r in rows if r["class"] == "authentic"]
    real_fp = sum(r[mode]["verdict"] == "Fake" for r in real)
    calls = [int(r[mode]["expert_calls"] or 0) for r in rows]
    times = [float(r[mode]["elapsed_s"]) for r in rows]
    one_call = sum(
        int(r[mode]["expert_calls"] or 0) == 1
        and r[mode]["verdict"] == r["label"] for r in rows)
    result = {
        "n": n,
        "correct": correct,
        "correct_with_abstain_denominator": f"{correct}/{n}",
        "abstain": abstain,
        "real_n": len(real),
        "real_false_positive": real_fp,
        "real_false_positive_denominator": f"{real_fp}/{len(real)}" if real else "—",
        "one_call_correct": one_call,
        "calls_total": sum(calls),
        "calls_mean": round(statistics.mean(calls), 2),
        "elapsed_s_total": round(sum(times), 1),
        "elapsed_s_mean": round(statistics.mean(times), 2),
    }
    if mode == "deep":
        whole = sum(r[mode]["whole_image_generation"] == r["whole_image_generation"]
                    for r in rows)
        edited = [r for r in rows if r["class"] == "edited"]
        local_tampered = sum(r[mode]["local_manipulation"] == "Tampered"
                             for r in edited)
        not_edited = [r for r in rows if r["local_manipulation"] == "Not tampered"]
        local_fp = sum(r[mode]["local_manipulation"] == "Tampered"
                       for r in not_edited)
        ious = [r["iou"] for r in edited if r.get("iou") is not None]
        result.update({
            "whole_correct": whole,
            "edited_n": len(edited),
            "local_tampered": local_tampered,
            "local_tampered_denominator": f"{local_tampered}/{len(edited)}",
            "not_edited_n": len(not_edited),
            "local_false_positive": local_fp,
            "local_false_positive_denominator": (
                f"{local_fp}/{len(not_edited)}" if not_edited else "—"),
            "iou_mean": round(statistics.mean(ious), 3) if ious else None,
            "iou_n": len(ious),
        })
    return result


def main() -> int:
    samples = load(OUT / "samples_60.json")["samples"]
    fast = {}
    deep = {}
    for batch in ("1", "2"):
        fast.update(record_map(batch, "fast"))
        deep.update(record_map(batch, "deep"))
    missing = [s["sample_id"] for s in samples
               if s["sample_id"] not in fast or s["sample_id"] not in deep]
    if missing:
        raise SystemExit(f"missing records: {missing}")
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        f, d = fast[sid], deep[sid]
        trace_path = ROOT / d["trace_path"]
        iou = localization(trace_path, d["path"], d.get("mask_path"))
        rows.append({
            **sample,
            "fast": f,
            "deep": d,
            "iou": iou,
        })
    comparison = OUT / "comparison"
    comparison.mkdir(parents=True, exist_ok=True)
    per_image = []
    for r in rows:
        per_image.append({
            "sample_id": r["sample_id"], "dataset": r["dataset"],
            "class": r["class"], "group": r["group"], "batch": r["batch"],
            "pair_id": r["pair_id"], "label": r["label"],
            "whole_truth": r["whole_image_generation"],
            "local_truth": r["local_manipulation"],
            "path": r["path"], "mask_path": r["mask_path"],
            "fast": {
                "verdict": r["fast"]["verdict"],
                "first_tool": r["fast"]["first_tool"],
                "followup_calls": r["fast"]["followup_calls"],
                "executed_order": r["fast"]["executed_order"],
                "expert_calls": r["fast"]["expert_calls"],
                "elapsed_s": r["fast"]["elapsed_s"],
                "one_call_correct": (
                    int(r["fast"]["expert_calls"] or 0) == 1
                    and r["fast"]["verdict"] == r["label"]),
            },
            "deep": {
                "verdict": r["deep"]["verdict"],
                "whole_image_generation": r["deep"]["whole_image_generation"],
                "local_manipulation": r["deep"]["local_manipulation"],
                "first_tool": r["deep"]["first_tool"],
                "followup_calls": r["deep"]["followup_calls"],
                "executed_order": r["deep"]["executed_order"],
                "expert_calls": r["deep"]["expert_calls"],
                "elapsed_s": r["deep"]["elapsed_s"],
                "iou": r["iou"],
                "synthesis": r["deep"]["synthesis"],
                "trace_path": r["deep"]["trace_path"],
            },
        })
    (comparison / "per_image.json").write_text(
        json.dumps(per_image, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    summary = {}
    for mode in ("fast", "deep"):
        summary[mode] = {
            "all": metrics(rows, mode),
            "per_dataset": {
                dataset: metrics([r for r in rows if r["dataset"] == dataset],
                                 mode)
                for dataset in DATASETS
            },
        }
    (comparison / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = [
        "# Five-dataset fast/deep baseline (60 images)",
        "",
        "Rows use the fixed mainline runtime at `5278562`; each image is one "
        "independent session.  Abstain is included in the denominator and "
        "reported separately.  EditBench original/edited are both overall "
        "Fake; only their local truth differs.",
        "",
        "## Overall",
        "",
        "| mode | correct (incl. abstain in denom.) | abstain | real FP | calls total/mean | elapsed total/mean | one-call correct |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for mode in ("fast", "deep"):
        m = summary[mode]["all"]
        lines.append(
            f"| {mode} | {m['correct']}/{m['n']} | {m['abstain']} | "
            f"{m['real_false_positive_denominator']} | "
            f"{m['calls_total']}/{m['calls_mean']} | "
            f"{m['elapsed_s_total']} s/{m['elapsed_s_mean']} s | "
            f"{m['one_call_correct']}/{m['n']} |")
    lines += ["", "## Per dataset", "",
              "| dataset | mode | correct | abstain | real FP | calls | elapsed | one-call correct |",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for dataset in DATASETS:
        for mode in ("fast", "deep"):
            m = summary[mode]["per_dataset"][dataset]
            lines.append(
                f"| {dataset} | {mode} | {m['correct']}/{m['n']} | "
                f"{m['abstain']} | {m['real_false_positive_denominator']} | "
                f"{m['calls_total']}/{m['calls_mean']} | "
                f"{m['elapsed_s_total']} s/{m['elapsed_s_mean']} s | "
                f"{m['one_call_correct']}/{m['n']} |")
    lines += ["", "## Deep local metrics", "",
              "| dataset | whole correct | edited local Tampered | local FP on Not-tampered | IoU |",
              "|---|---:|---:|---:|---:|"]
    for dataset in DATASETS:
        m = summary["deep"]["per_dataset"][dataset]
        lines.append(
            f"| {dataset} | {m['whole_correct']}/{m['n']} | "
            f"{m['local_tampered_denominator']} | "
            f"{m['local_false_positive_denominator']} | "
            f"{m['iou_mean'] if m['iou_mean'] is not None else '—'} "
            f"(n={m['iou_n']}) |")
    lines += ["", "## Fast one-call correct", ""]
    fast_one = [r for r in per_image if r["fast"]["one_call_correct"]]
    for r in fast_one:
        lines.append(
            f"- `{r['sample_id']}` ({r['dataset']}): {r['fast']['verdict']} "
            f"via {'→'.join(r['fast']['executed_order'])}, "
            f"{r['fast']['elapsed_s']:.1f} s")
    lines += ["", "## Deep local additions", ""]
    for r in per_image:
        if r["class"] != "edited":
            continue
        local = r["deep"]["local_manipulation"]
        if local == "Tampered":
            lines.append(
                f"- `{r['sample_id']}` ({r['dataset']}): deep local Tampered, "
                f"IoU {r['deep']['iou'] if r['deep']['iou'] is not None else '—'}, "
                f"fast {r['fast']['verdict']}, "
                f"deep {r['deep']['verdict']}.")
    lines += ["", "## Trajectories", "",
              "- fast: `batch1/fast/traces/`, `batch2/fast/traces/`",
              "- deep: `batch1/deep/traces/`, `batch2/deep/traces/`",
              "- per-image JSON: `comparison/per_image.json`",
              ""]
    (comparison / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"n": len(rows), "summary": {
        mode: summary[mode]["all"] for mode in ("fast", "deep")}},
        ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
