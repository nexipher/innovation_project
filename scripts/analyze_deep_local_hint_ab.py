#!/usr/bin/env python3
"""Deep A/B: main deep flow vs deep local-evidence candidate hint."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SIDE_KEYS = ("A", "B")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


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


def _bbox_iou(a, b) -> float:
    ay0, ax0, ay1, ax1 = a
    by0, bx0, by1, bx1 = b
    inter = max(0, min(ay1, by1) - max(ay0, by0)) * max(
        0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _localization(verdict: dict, image_path: str, mask_path) -> dict:
    try:
        with Image.open(ROOT / image_path) as image:
            width, height = image.size
    except Exception:  # noqa: BLE001
        return {"has_region": False, "best_iou": None, "regions": []}
    truth = _mask((height, width), mask_path)
    regions = verdict.get("suspicious_regions") or []
    result = {"has_region": bool(regions), "best_iou": None, "regions": []}
    if truth is None:
        return result
    ys, xs = np.where(truth)
    if not ys.size:
        return result
    truth_bbox = [int(ys.min()), int(xs.min()),
                  int(ys.max()) + 1, int(xs.max()) + 1]
    best = 0.0
    for item in regions:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [int(round(float(v))) for v in bbox]
        y0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        x0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        y1 = max(y0 + 1, min(height, int(round(y1 / 1000 * height))))
        x1 = max(x0 + 1, min(width, int(round(x1 / 1000 * width))))
        iou = _bbox_iou([y0, x0, y1, x1], truth_bbox)
        best = max(best, iou)
        result["regions"].append({"bbox": bbox, "mask_iou": round(iou, 6)})
    result["best_iou"] = round(best, 6)
    return result


def _rows(path: Path):
    out = {}
    for record in _load(path):
        trace_path = Path(record["trace_path"])
        if not trace_path.is_absolute():
            trace_path = ROOT / trace_path
        trace = _load(trace_path) if trace_path.exists() else {}
        verdict = trace.get("final_verdict") or {}
        loc = _localization(verdict, record["path"], record.get("mask_path"))
        out[record["sample_id"]] = {
            "verdict": record.get("verdict"),
            "whole": record.get("whole_image_generation"),
            "local": record.get("local_manipulation"),
            "report": record.get("report"),
            "synthesis": record.get("synthesis"),
            "calls": record.get("executed_order") or [],
            "expert_calls": record.get("expert_calls"),
            "elapsed_s": record.get("elapsed_s"),
            "localization": loc,
            "hints": verdict.get("deep_local_evidence_hints") or [],
            "last_check": record.get("last_check_checks") or [],
        }
    return out


def _metrics(rows, side):
    whole = sum(row[side]["whole"] == "Real" for row in rows)
    local_tampered = sum(row[side]["local"] == "Tampered" for row in rows)
    overall = sum(row[side]["verdict"] == row["label"] for row in rows)
    abstain = sum(row[side]["verdict"] == "Uncertain" for row in rows)
    calls = sum(row[side]["expert_calls"] or 0 for row in rows)
    elapsed = sum(row[side]["elapsed_s"] or 0 for row in rows)
    ious = [row[side]["localization"]["best_iou"] or 0.0
            for row in rows if row["edited"]]
    localized = [row[side]["localization"]["best_iou"] for row in rows
                 if row["edited"] and row[side]["localization"]["best_iou"] is not None]
    return {
        "n": len(rows),
        "whole_correct": whole,
        "local_tampered": local_tampered,
        "overall_correct": overall,
        "abstain": abstain,
        "calls_total": calls,
        "calls_mean": round(calls / len(rows), 2) if rows else 0,
        "elapsed_total": round(elapsed, 1),
        "elapsed_mean": round(elapsed / len(rows), 2) if rows else 0,
        "iou_mean_all": round(statistics.mean(ious), 3) if ious else None,
        "iou_mean_localized": (
            round(statistics.mean(localized), 3) if localized else None),
        "localized_n": len(localized),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--a-records", type=Path, required=True)
    parser.add_argument("--b-records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = _load(args.samples)["samples"]
    a_rows = _rows(args.a_records)
    b_rows = _rows(args.b_records)
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        rows.append({
            **sample,
            "A": a_rows[sid],
            "B": b_rows[sid],
        })
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    groups = {key: [row for row in rows if row["group"] == key]
              for key in ("obvious", "subtle")}
    lines = [
        "# §14.80 深判局部证据提示 A/B（10 对 AutoSplice）",
        "",
        "## 配置",
        "",
        "- A：main `de87114` 深判流程；B：`exp/deep-local-hint`，只在深判"
        "局部证据返回后加入候选提示。",
        "- 10 对 AutoSplice（5 明显 + 5 隐蔽），同源 authentic 对照，20 张"
        "JPEG-q95；Base Qwen non-thinking、三专家、同 cache；FIRST LOOK=false，"
        "LAST CHECK=true，candidate_exclusion=on。",
        "- 配对、组别和掩码只用于离线评分；模型每次只看到一张图。",
        "",
        "## 总览",
        "",
        "| 指标 | A | B |",
        "|---|---:|---:|",
    ]
    for group, label in (("all", "全部"), ("obvious", "明显"), ("subtle", "隐蔽")):
        subset = rows if group == "all" else groups[group]
        ma, mb = _metrics(subset, "A"), _metrics(subset, "B")
        if group == "all":
            lines += [
                f"| 整图判对 | {ma['whole_correct']}/20 | {mb['whole_correct']}/20 |",
                f"| 编辑局部 Tampered | {sum(r['A']['local'] == 'Tampered' for r in subset if r['edited'])}/10 | "
                f"{sum(r['B']['local'] == 'Tampered' for r in subset if r['edited'])}/10 |",
                f"| 总体判对 | {ma['overall_correct']}/20 | {mb['overall_correct']}/20 |",
                f"| 未编辑局部 Tampered 误报 | {sum(r['A']['local'] == 'Tampered' for r in subset if not r['edited'])}/10 | "
                f"{sum(r['B']['local'] == 'Tampered' for r in subset if not r['edited'])}/10 |",
                f"| 弃权 | {ma['abstain']}/20 | {mb['abstain']}/20 |",
                f"| 定位 IoU（全部/已定位） | {ma['iou_mean_all']}/{ma['iou_mean_localized']} | "
                f"{mb['iou_mean_all']}/{mb['iou_mean_localized']} |",
                f"| 调用总数/平均 | {ma['calls_total']}/{ma['calls_mean']} | "
                f"{mb['calls_total']}/{mb['calls_mean']} |",
                f"| 平均耗时 | {ma['elapsed_mean']} s | {mb['elapsed_mean']} s |",
            ]
        else:
            lines += [
                f"| {label} 整图判对 | {ma['whole_correct']}/10 | {mb['whole_correct']}/10 |",
                f"| {label} 编辑局部 Tampered | {sum(r['A']['local'] == 'Tampered' for r in subset if r['edited'])}/5 | "
                f"{sum(r['B']['local'] == 'Tampered' for r in subset if r['edited'])}/5 |",
                f"| {label} 总体判对 | {ma['overall_correct']}/10 | {mb['overall_correct']}/10 |",
                f"| {label} 真图局部误报 | {sum(r['A']['local'] == 'Tampered' for r in subset if not r['edited'])}/5 | "
                f"{sum(r['B']['local'] == 'Tampered' for r in subset if not r['edited'])}/5 |",
                f"| {label} 弃权 | {ma['abstain']}/10 | {mb['abstain']}/10 |",
                f"| {label} 定位 IoU（全部/已定位） | {ma['iou_mean_all']}/{ma['iou_mean_localized']} | "
                f"{mb['iou_mean_all']}/{mb['iou_mean_localized']} |",
                f"| {label} 调用/平均 | {ma['calls_total']}/{ma['calls_mean']} | "
                f"{mb['calls_total']}/{mb['calls_mean']} |",
                f"| {label} 平均耗时 | {ma['elapsed_mean']} s | {mb['elapsed_mean']} s |",
            ]
    lines += ["", "## 逐图", "",
              "| 样本 | 组 | 真值 | A 整图/局部/总体 | B 整图/局部/总体 | A 调用 | B 调用 | A IoU | B IoU |",
              "|---|---|---|---|---|---|---|---|---|"]
    for row in rows:
        def fmt(side):
            x = row[side]
            iou = x["localization"]["best_iou"]
            return (f"{x['whole']}/{x['local']}/{x['verdict']}", iou)
        a, ai = fmt("A")
        b, bi = fmt("B")
        lines.append(
            f"| {row['sample_id']} | {row['group']} | {row['label']} | "
            f"{a} | {b} | {'→'.join(row['A']['calls']) or '无'} | "
            f"{'→'.join(row['B']['calls']) or '无'} | "
            f"{ai if ai is not None else '—'} | {bi if bi is not None else '—'} |")
    lines += ["", "## 隐蔽编辑的结案说明", ""]
    for row in groups["subtle"]:
        if not row["edited"]:
            continue
        lines.append(f"### {row['sample_id']}")
        lines.append(f"- A：{row['A']['verdict']} / {row['A']['local']}；"
                     f"{row['A']['report'] or ''}")
        lines.append(f"- B：{row['B']['verdict']} / {row['B']['local']}；"
                     f"{row['B']['report'] or ''}")
        if row["B"]["synthesis"]:
            lines.append(f"- B synthesis：{row['B']['synthesis']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- 整图真值均为 Real（AutoSplice 原图是真实照片）；编辑图的局部真值为"
        " Tampered，总体为 Fake。",
        "- IoU 使用模型 `suspicious_regions` bbox 与离线编辑掩码 bbox；"
        "全部按未定位计 0，已定位子集另列。",
        "- 弃权按总体 verdict=Uncertain 计。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "deep_local_hint_ab/1",
        "cases": len(rows),
        "output": str(out),
        "A": _metrics(rows, "A"),
        "B": _metrics(rows, "B"),
        "obvious": {"A": _metrics(groups["obvious"], "A"),
                    "B": _metrics(groups["obvious"], "B")},
        "subtle": {"A": _metrics(groups["subtle"], "A"),
                   "B": _metrics(groups["subtle"], "B")},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
