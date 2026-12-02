#!/usr/bin/env python3
"""Compare old vs aligned PIM evidence on three forged + two authentic images."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

BASE = (ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/"
        "diagnostics_14_46")
SAMPLES = BASE / "samples5.json"
CACHE = (ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/"
         "eval10/cache/pim_raw")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _trace(record: dict) -> dict:
    return _load(ROOT / record["trace_path"])


def _pim_token(trace: dict) -> dict:
    return next((token for token in trace.get("evidence_chain") or []
                 if token.get("source") == "pim_expert"), {})


def _mask(shape, mask_path: str):
    mask = cv2.imread(str(ROOT / mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return None
    if mask.shape != tuple(shape):
        mask = cv2.resize(mask, (shape[1], shape[0]),
                          interpolation=cv2.INTER_NEAREST)
    return mask > 0


def _mask_metrics(pred: np.ndarray, shape, mask_path: str) -> dict:
    truth = _mask(shape, mask_path)
    if truth is None:
        return {}
    inter = int((truth & pred).sum())
    union = int((truth | pred).sum())
    return {
        "iou": round(inter / union, 6) if union else 0.0,
        "recall": (round(inter / int(truth.sum()), 6)
                   if truth.sum() else None),
        "precision": (round(inter / int(pred.sum()), 6)
                      if pred.sum() else None),
    }


def _bbox_iou(a, b) -> float:
    ay0, ax0, ay1, ax1 = a
    by0, bx0, by1, bx1 = b
    inter = max(0, min(ay1, by1) - max(ay0, by0)) * max(
        0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _model_bbox_metrics(verdict: dict, shape, mask_path: str) -> dict:
    truth = _mask(shape, mask_path) if mask_path else None
    best, regions = 0.0, []
    for item in verdict.get("suspicious_regions") or []:
        bbox = item.get("bbox")
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [int(round(float(v))) for v in bbox]
        y0 = max(0, min(shape[0], int(round(y0 / 1000 * shape[0]))))
        x0 = max(0, min(shape[1], int(round(x0 / 1000 * shape[1]))))
        y1 = max(0, min(shape[0], int(round(y1 / 1000 * shape[0]))))
        x1 = max(0, min(shape[1], int(round(x1 / 1000 * shape[1]))))
        if y1 <= y0 or x1 <= x0:
            continue
        if truth is None:
            regions.append({"bbox": bbox, "bbox_mask_iou": None})
            continue
        pred = np.zeros_like(truth)
        pred[y0:y1, x0:x1] = True
        iou = _bbox_iou([y0, x0, y1, x1], _truth_bbox(truth))
        best = max(best, iou)
        regions.append({"bbox": bbox, "bbox_mask_iou": round(iou, 6)})
    return {"mask_available": truth is not None,
            "best_bbox_iou": round(best, 6) if truth is not None else None,
            "regions": regions}


def _truth_bbox(truth: np.ndarray):
    ys, xs = np.where(truth)
    if not ys.size:
        return [0, 0, 0, 0]
    return [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]


def _pim_region_summary(prob: np.ndarray, bbox_norm) -> dict:
    height, width = prob.shape
    ymin, xmin, ymax, xmax = [int(round(float(v))) for v in bbox_norm]
    y0 = max(0, min(height - 1, int(round(ymin / 1000 * height))))
    x0 = max(0, min(width - 1, int(round(xmin / 1000 * width))))
    y1 = max(y0 + 1, min(height, int(round(ymax / 1000 * height))))
    x1 = max(x0 + 1, min(width, int(round(xmax / 1000 * width))))
    region = prob[y0:y1, x0:x1]
    high = region >= 0.5
    all_high = prob >= 0.5
    return {
        "high_fraction": round(float(high.mean()), 6),
        "peak": round(float(region.max()), 6),
        "mean": round(float(region.mean()), 6),
        "global_high_fraction": round(float(all_high.mean()), 6),
        "high_inside_requested_fraction": (
            round(float(high.sum() / max(1, all_high.sum())), 6)),
    }


def _assistant_text(trace: dict) -> str:
    return "\n".join(message.get("value", "") for message in trace["conversations"]
                     if message.get("from") == "gpt")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=SAMPLES)
    parser.add_argument("--old", type=Path, default=BASE / "old")
    parser.add_argument("--new", type=Path, default=BASE / "new_v2")
    parser.add_argument("--out", type=Path, default=BASE / "comparison")
    args = parser.parse_args()

    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    from experts.pim import PIMExpert
    from utils.image_utils import ImageUtils

    samples = {s["sample_id"]: s for s in _load(args.samples)["samples"]}
    old = {r["sample_id"]: r for r in _load(args.old / "records.json")}
    new = {r["sample_id"]: r for r in _load(args.new / "records.json")}
    expert = PIMExpert(device="cpu", results_dir=str(CACHE.resolve()))

    rows = []
    for sample_id, sample in samples.items():
        old_record, new_record = old[sample_id], new[sample_id]
        old_trace, new_trace = _trace(old_record), _trace(new_record)
        image = ImageUtils.load_image(str(ROOT / sample["path"]))
        prob = expert._get_map(image)
        shape = prob.shape
        old_pim = _pim_token(old_trace)
        new_pim = _pim_token(new_trace)
        mask_path = sample.get("mask_path")
        pim_mask = (_mask_metrics(prob >= 0.5, shape, mask_path)
                    if mask_path else {})
        old_bbox = _model_bbox_metrics(
            old_trace.get("final_verdict") or {}, shape, mask_path)
        new_bbox = _model_bbox_metrics(
            new_trace.get("final_verdict") or {}, shape, mask_path)
        rows.append({
            "sample_id": sample_id,
            "set": sample.get("set"),
            "truth_local": sample["local_label"],
            "old": {
                "verdict": old_record.get("verdict"),
                "whole": old_record.get("whole_image_generation"),
                "local": old_record.get("local_manipulation"),
                "pim_called": old_record.get("pim_called"),
                "order": old_record.get("executed_order"),
                "report": old_record.get("report"),
                "synthesis": old_record.get("synthesis"),
                "pim_map_stats": old_pim.get("map_stats"),
                "bbox": old_bbox,
            },
            "new": {
                "verdict": new_record.get("verdict"),
                "whole": new_record.get("whole_image_generation"),
                "local": new_record.get("local_manipulation"),
                "pim_called": new_record.get("pim_called"),
                "order": new_record.get("executed_order"),
                "report": new_record.get("report"),
                "synthesis": new_record.get("synthesis"),
                "pim_map_stats": new_pim.get("map_stats"),
                "region_summary": new_pim.get("region_summary"),
                "aligned_evidence": new_pim.get("aligned_evidence"),
                "model_image_layout": list(
                    (new_pim.get("model_image_layout") or {}).keys()),
                "last_check_checks": new_trace.get("metadata", {}).get(
                    "last_check_checks") or [],
                "bbox": new_bbox,
            },
            "pim_offline": {
                "region": _pim_region_summary(prob, sample["bbox"]),
                "mask": pim_mask,
            },
            "local_correct": {
                "old": old_record.get("local_manipulation") == sample["local_label"],
                "new": new_record.get("local_manipulation") == sample["local_label"],
            },
            "report_mentions_pim_location": {
                "old": any(text in (old_record.get("report") or "")
                           for text in ("[", "区域")),
                "new": any(text in (new_record.get("report") or "")
                           for text in ("[", "区域", "高响应")),
            },
        })

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["sample_id", "set", "truth_local", "old_local", "new_local",
                  "old_verdict", "new_verdict", "old_regions", "new_regions",
                  "pim_region_high", "pim_mask_iou", "pim_mask_recall",
                  "old_bbox_iou", "new_bbox_iou", "new_aligned", "new_checks"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "sample_id": row["sample_id"],
                "set": row["set"],
                "truth_local": row["truth_local"],
                "old_local": row["old"]["local"],
                "new_local": row["new"]["local"],
                "old_verdict": row["old"]["verdict"],
                "new_verdict": row["new"]["verdict"],
                "old_regions": len(row["old"]["bbox"].get("regions") or []),
                "new_regions": len(row["new"]["bbox"].get("regions") or []),
                "pim_region_high": row["pim_offline"]["region"]["high_fraction"],
                "pim_mask_iou": row["pim_offline"]["mask"].get("iou"),
                "pim_mask_recall": row["pim_offline"]["mask"].get("recall"),
                "old_bbox_iou": row["old"]["bbox"].get("best_bbox_iou"),
                "new_bbox_iou": row["new"]["bbox"].get("best_bbox_iou"),
                "new_aligned": row["new"]["aligned_evidence"],
                "new_checks": ";".join(
                    check.get("kind", "") for check in row["new"]["last_check_checks"]),
            })

    summary = {
        "schema": "joint_pim_consistency/1",
        "images": len(rows),
        "old_local_correct": sum(row["local_correct"]["old"] for row in rows),
        "new_local_correct": sum(row["local_correct"]["new"] for row in rows),
        "old_false_positive_authentic": sum(
            row["set"] == "authentic_stress"
            and row["old"]["local"] == "Tampered" for row in rows),
        "new_false_positive_authentic": sum(
            row["set"] == "authentic_stress"
            and row["new"]["local"] == "Tampered" for row in rows),
        "old_regions": sum(len(row["old"]["bbox"].get("regions") or [])
                           for row in rows),
        "new_regions": sum(len(row["new"]["bbox"].get("regions") or [])
                           for row in rows),
        "new_aligned_tokens": sum(bool(row["new"]["aligned_evidence"])
                                  for row in rows),
        "rows": rows,
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = [
        "# PIM 证据呈现与结案一致性：旧/新对照（5 图）", "",
        "同一 Base、同一 `probe→trufor→pim` 实测证据和 bbox。旧版：old PIM pack、"
        "旧提示、`last_check=false`；新版：4 面板对齐、PIM 区域内摘要、新提示、"
        "`last_check=true`。掩码仅离线。", "",
        "| 图 | 真值局部 | 旧局部 | 新局部 | 旧/新最终区域框 | PIM 原疑点高响应 | PIM mask IoU/recall | 新检查 |",
        "|---|---|---|---|---|---:|---|---|",
    ]
    for row in rows:
        old_regions = row["old"]["bbox"].get("regions") or []
        new_regions = row["new"]["bbox"].get("regions") or []
        lines.append(
            f"| `{row['sample_id'].split('__')[2]}` | {row['truth_local']} | "
            f"{row['old']['local']} | {row['new']['local']} | "
            f"{len(old_regions)} / {len(new_regions)} | "
            f"{row['pim_offline']['region']['high_fraction']:.1%} | "
            f"{_num(row['pim_offline']['mask'].get('iou'))} / "
            f"{_num(row['pim_offline']['mask'].get('recall'))} | "
            f"{','.join(c.get('kind','') for c in row['new']['last_check_checks']) or '—'} |")
    lines += ["", "## 逐图理由", ""]
    for row in rows:
        lines += [
            f"### `{row['sample_id'].split('__')[2]}`（真值 {row['truth_local']}）",
            f"- 旧：`{row['old']['verdict']}/{row['old']['whole']}/{row['old']['local']}`；"
            f"{row['old']['report']}",
            f"- 新：`{row['new']['verdict']}/{row['new']['whole']}/{row['new']['local']}`；"
            f"{row['new']['report']}",
            f"- 新 PIM 摘要：原疑点内高响应 "
            f"{_pct(row['new']['region_summary'].get('pim_high_fraction'))}，"
            f"实际高响应框 "
            f"{row['new']['region_summary'].get('pim_high_response_bbox_normalized_1000')}，"
            f"落在请求框内比例 "
            f"{_pct(row['new']['region_summary'].get('pim_high_inside_requested_fraction'))}。",
            "",
        ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in summary.items()
                      if key != "rows"}, ensure_ascii=False, indent=2))
    return 0


def _num(value) -> str:
    return "—" if value is None else f"{value:.3f}"


def _pct(value) -> str:
    return "—" if value is None else f"{value:.1%}"


if __name__ == "__main__":
    raise SystemExit(main())
