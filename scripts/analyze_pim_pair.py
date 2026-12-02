#!/usr/bin/env python3
"""Analyze the forced-PIM pair on 40489/43686/57276.

The two arms use the same image, the same normalized suspect bbox and the same
PROBE -> TruFor prefix.  The treatment arm executes one real PIM call on the
same bbox, then the same Base model concludes.  Masks and the region-level PIM
statistics are computed here, offline, and never enter the dialogue.
"""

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
        "diagnostics_14_45/pim_pair")
SAMPLES = BASE / "samples.json"
CACHE = (ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/"
         "eval10/cache/pim_raw")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _trace(record: dict) -> dict:
    return _load(ROOT / record["trace_path"])


def _pim_token(trace: dict) -> dict:
    for token in trace.get("evidence_chain") or []:
        if token.get("source") == "pim_expert":
            return token
    return {}


def _trufor_token(trace: dict) -> dict:
    for token in trace.get("evidence_chain") or []:
        if token.get("source") == "trufor_expert":
            return token
    return {}


def _mask_metrics(pred: np.ndarray, mask_path: str, shape) -> dict:
    mask = cv2.imread(str(ROOT / mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return {}
    if mask.shape != tuple(shape):
        mask = cv2.resize(mask, (shape[1], shape[0]),
                          interpolation=cv2.INTER_NEAREST)
    truth = mask > 0
    pred = pred.astype(bool)
    inter = int((truth & pred).sum())
    union = int((truth | pred).sum())
    return {
        "iou": round(inter / union, 6) if union else 0.0,
        "precision": (round(inter / int(pred.sum()), 6)
                      if pred.sum() else None),
        "recall": (round(inter / int(truth.sum()), 6)
                   if truth.sum() else None),
        "truth_pixels": int(truth.sum()),
    }


def _bbox_iou(a, b) -> float:
    ay0, ax0, ay1, ax1 = a
    by0, bx0, by1, bx1 = b
    inter = max(0, min(ay1, by1) - max(ay0, by0)) * max(
        0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter)
    return round(inter / union, 6) if union > 0 else 0.0


def _model_bbox_iou(verdict: dict, mask_path: str, shape) -> dict:
    mask = cv2.imread(str(ROOT / mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return {}
    if mask.shape != tuple(shape):
        mask = cv2.resize(mask, (shape[1], shape[0]),
                          interpolation=cv2.INTER_NEAREST)
    truth = mask > 0
    value = 0
    for region in verdict.get("suspicious_regions") or []:
        bbox = region.get("bbox")
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        # suspicious_regions use normalized [ymin, xmin, ymax, xmax].
        y0, x0, y1, x1 = bbox
        y0 = int(round(y0 / 1000 * shape[0]))
        x0 = int(round(x0 / 1000 * shape[1]))
        y1 = int(round(y1 / 1000 * shape[0]))
        x1 = int(round(x1 / 1000 * shape[1]))
        y0, x0 = max(0, min(shape[0], y0)), max(0, min(shape[1], x0))
        y1, x1 = max(0, min(shape[0], y1)), max(0, min(shape[1], x1))
        if y1 <= y0 or x1 <= x0:
            continue
        region_mask = np.zeros_like(truth)
        region_mask[y0:y1, x0:x1] = True
        inter = int((truth & region_mask).sum())
        union = int((truth | region_mask).sum())
        value = max(value, inter / union if union else 0.0)
    return {
        "model_bbox_iou": round(value, 6),
        "model_has_region": bool(verdict.get("suspicious_regions")),
    }


def _pim_region_summary(prob: np.ndarray, bbox_norm) -> dict:
    height, width = prob.shape
    ymin, xmin, ymax, xmax = bbox_norm
    y0 = int(round(ymin / 1000 * height))
    x0 = int(round(xmin / 1000 * width))
    y1 = int(round(ymax / 1000 * height))
    x1 = int(round(xmax / 1000 * width))
    y0, x0 = max(0, min(height, y0)), max(0, min(width, x0))
    y1, x1 = max(0, min(height, y1)), max(0, min(width, x1))
    region = prob[y0:y1, x0:x1]
    high = region >= 0.5
    return {
        "bbox_pixels": [y0, x0, y1, x1],
        "pixels": int(region.size),
        "high_fraction": round(float(high.mean()), 6) if region.size else None,
        "peak": round(float(region.max()), 6) if region.size else None,
        "mean": round(float(region.mean()), 6) if region.size else None,
    }


def _evidence_text(trace: dict, expert: str) -> dict:
    for message in trace.get("conversations") or []:
        if message.get("from") != "user":
            continue
        value = message.get("value") or ""
        if not value.lstrip().startswith("{"):
            continue
        try:
            payload = json.loads(value)
        except ValueError:
            continue
        if payload.get("expert") == expert:
            return payload
    return {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=SAMPLES)
    parser.add_argument("--close", type=Path, default=BASE / "close/records.json")
    parser.add_argument("--pim", type=Path, default=BASE / "pim/records.json")
    parser.add_argument("--pim-cache", type=Path, default=CACHE)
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
    close = {r["sample_id"]: r for r in _load(args.close)}
    pim = {r["sample_id"]: r for r in _load(args.pim)}
    expert = PIMExpert(device="cpu", results_dir=str(args.pim_cache.resolve()))

    rows = []
    for sample_id, sample in samples.items():
        close_record, pim_record = close[sample_id], pim[sample_id]
        close_trace, pim_trace = _trace(close_record), _trace(pim_record)
        image = ImageUtils.load_image(str(ROOT / sample["path"]))
        prob = expert._get_map(image)
        height, width = prob.shape
        mask_path = sample["mask_path"]
        pim_map_metrics = _mask_metrics(prob >= 0.5, mask_path, prob.shape)
        close_local = close_record.get("local_manipulation")
        pim_local = pim_record.get("local_manipulation")
        pim_token = _pim_token(pim_trace)
        trufor_close = _trufor_token(close_trace)
        trufor_pim = _trufor_token(pim_trace)
        close_region = (trufor_close.get("region_summary") or {})
        pim_region = (trufor_pim.get("region_summary") or {})
        region = _pim_region_summary(prob, sample["bbox"])
        pim_evidence = _evidence_text(pim_trace, "pim")
        close_model = _model_bbox_iou(
            close_trace.get("final_verdict") or {}, mask_path, (height, width))
        pim_model = _model_bbox_iou(
            pim_trace.get("final_verdict") or {}, mask_path, (height, width))
        rows.append({
            "sample_id": sample_id,
            "pair_id": sample["pair_id"],
            "truth_local": sample["local_label"],
            "expected_action": sample["expected_action"],
            "bbox_normalized_1000": sample["bbox"],
            "close": {
                "local": close_local,
                "local_correct": close_local == sample["local_label"],
                "verdict": close_record.get("verdict"),
                "report": close_record.get("report"),
                "synthesis": close_record.get("synthesis"),
                "trufor_region_summary": close_region,
                "pim_called": close_record.get("pim_called"),
                "model_bbox": close_model,
            },
            "pim": {
                "local": pim_local,
                "local_correct": pim_local == sample["local_label"],
                "verdict": pim_record.get("verdict"),
                "report": pim_record.get("report"),
                "synthesis": pim_record.get("synthesis"),
                "pim_called": pim_record.get("pim_called"),
                "trufor_region_summary": pim_region,
                "pim_map_stats": pim_record.get("pim_map_stats"),
                "pim_delivered_expert": pim_evidence.get("expert"),
                "pim_delivered_high_fraction": (
                    (pim_evidence.get("map_stats") or {}).get(
                        "high_response_fraction")),
                "model_bbox": pim_model,
            },
            "pim_map": {
                "shape": [int(height), int(width)],
                "global_high_fraction": round(float((prob >= 0.5).mean()), 6),
                "global_peak": round(float(prob.max()), 6),
                "region": region,
                "mask": pim_map_metrics,
                "high_response_bbox": pim_token.get("high_response_bbox_xyxy"),
            },
            "change": {
                "local_changed": close_local != pim_local,
                "local_moved_toward_truth": (
                    close_local != sample["local_label"]
                    and pim_local == sample["local_label"]),
                "local_correct_gain": (
                    int(pim_local == sample["local_label"])
                    - int(close_local == sample["local_label"])),
            },
        })

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = [
            "sample_id", "truth_local", "close_local", "pim_local",
            "local_changed", "trufor_region_high", "pim_region_high",
            "pim_region_peak", "pim_region_mean", "pim_global_high",
            "pim_map_iou", "pim_map_recall", "pim_map_precision",
            "close_model_bbox_iou", "pim_model_bbox_iou",
            "close_has_region", "pim_has_region",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "sample_id": row["sample_id"],
                "truth_local": row["truth_local"],
                "close_local": row["close"]["local"],
                "pim_local": row["pim"]["local"],
                "local_changed": row["change"]["local_changed"],
                "trufor_region_high": (
                    row["close"]["trufor_region_summary"].get(
                        "anomaly_high_fraction")),
                "pim_region_high": row["pim_map"]["region"]["high_fraction"],
                "pim_region_peak": row["pim_map"]["region"]["peak"],
                "pim_region_mean": row["pim_map"]["region"]["mean"],
                "pim_global_high": row["pim_map"]["global_high_fraction"],
                "pim_map_iou": row["pim_map"]["mask"].get("iou"),
                "pim_map_recall": row["pim_map"]["mask"].get("recall"),
                "pim_map_precision": row["pim_map"]["mask"].get("precision"),
                "close_model_bbox_iou": row["close"]["model_bbox"].get(
                    "model_bbox_iou"),
                "pim_model_bbox_iou": row["pim"]["model_bbox"].get(
                    "model_bbox_iou"),
                "close_has_region": row["close"]["model_bbox"].get(
                    "model_has_region"),
                "pim_has_region": row["pim"]["model_bbox"].get(
                    "model_has_region"),
            })

    summary = {
        "schema": "pim_pair_analysis/1",
        "images": len(rows),
        "note": "PIM map and mask metrics are offline only; they never entered the dialogue.",
        "rows": rows,
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = [
        "# 强制补测 PIM 配对（3 图）", "",
        "同一图、同一 bbox、同一 `probe→trufor` 前缀；处理组额外执行一次真实 PIM，"
        "随后同一 Base 结案。掩码与区域统计仅离线核对。", "",
        "| 图 | 真值局部 | close | forced PIM | TruFor 区域高响应 | PIM 区域高响应 | PIM 峰值 | PIM 全局热区 | PIM 掩码 IoU / recall | 模型 bbox IoU close / PIM |",
        "|---|---|---|---|---:|---:|---:|---:|---|---|",
    ]
    for row in rows:
        close = row["close"]
        pim = row["pim"]
        lines.append(
            f"| `{row['pair_id']}` | {row['truth_local']} | "
            f"{close['local']} | {pim['local']} | "
            f"{_pct(close['trufor_region_summary'].get('anomaly_high_fraction'))} | "
            f"{_pct(row['pim_map']['region']['high_fraction'])} | "
            f"{row['pim_map']['region']['peak']:.3f} | "
            f"{_pct(row['pim_map']['global_high_fraction'])} | "
            f"{_num(row['pim_map']['mask'].get('iou'))} / "
            f"{_num(row['pim_map']['mask'].get('recall'))} | "
            f"{_num(close['model_bbox'].get('model_bbox_iou'))} / "
            f"{_num(pim['model_bbox'].get('model_bbox_iou'))} |")
    lines += ["", "## 逐图 PIM 补到的证据与结论", ""]
    for row in rows:
        close, pim = row["close"], row["pim"]
        lines += [
            f"### `{row['pair_id']}`",
            f"- close：局部 `{close['local']}`；{close['report']}",
            f"- forced PIM：局部 `{pim['local']}`；{pim['report']}",
            f"- PIM 原疑点区域：高响应 "
            f"{_pct(row['pim_map']['region']['high_fraction'])}，峰值 "
            f"{row['pim_map']['region']['peak']:.3f}，均值 "
            f"{row['pim_map']['region']['mean']:.3f}；全局高响应 "
            f"{_pct(row['pim_map']['global_high_fraction'])}。",
            f"- PIM 热图相对掩码：IoU "
            f"{_num(row['pim_map']['mask'].get('iou'))}，recall "
            f"{_num(row['pim_map']['mask'].get('recall'))}，precision "
            f"{_num(row['pim_map']['mask'].get('precision'))}。",
            f"- 模型最终 suspicious_regions：close "
            f"{_region_state(close['model_bbox'])}，PIM "
            f"{_region_state(pim['model_bbox'])}。",
            "",
        ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": summary["schema"],
        "images": len(rows),
        "local_changed": sum(r["change"]["local_changed"] for r in rows),
        "local_moved_toward_truth": sum(
            r["change"]["local_moved_toward_truth"] for r in rows),
    }, ensure_ascii=False, indent=2))
    return 0


def _pct(value) -> str:
    return "—" if value is None else f"{value:.1%}"


def _num(value) -> str:
    return "—" if value is None else f"{value:.3f}"


def _region_state(item: dict) -> str:
    if not item.get("model_has_region"):
        return "无 bbox"
    return f"bbox IoU {_num(item.get('model_bbox_iou'))}"


if __name__ == "__main__":
    raise SystemExit(main())
