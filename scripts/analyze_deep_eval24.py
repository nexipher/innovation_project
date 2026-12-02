#!/usr/bin/env python3
"""Summarise the locked 24-image, three-arm Base deep evaluation."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/deep_eval24_20261202"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _records(path: Path):
    return {row["sample_id"]: row for row in _load(path)}


def _trace(record: dict) -> dict:
    return _load(ROOT / record["trace_path"])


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


def _localization(verdict: dict, image_path: Path, mask_path) -> dict:
    try:
        with Image.open(ROOT / image_path) as image:
            width, height = image.size
    except Exception:
        return {"has_region": False, "best_iou": None, "regions": []}
    truth = _mask((height, width), mask_path)
    regions = verdict.get("suspicious_regions") or []
    result = {"has_region": bool(regions), "best_iou": None, "regions": []}
    if truth is None:
        return result
    truth_ys, truth_xs = np.where(truth)
    if not truth_ys.size:
        return result
    truth_bbox = [int(truth_ys.min()), int(truth_xs.min()),
                  int(truth_ys.max()) + 1, int(truth_xs.max()) + 1]
    best = 0.0
    for item in regions:
        bbox = item.get("bbox")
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


def _pim_token(trace: dict) -> dict:
    return next((token for token in trace.get("evidence_chain") or []
                 if token.get("source") == "pim_expert"), {})


def _case(sample: dict, record: dict) -> dict:
    trace = _trace(record)
    verdict = trace.get("final_verdict") or {}
    local = verdict.get("local_manipulation")
    whole = verdict.get("whole_image_generation")
    overall = verdict.get("verdict")
    pim = _pim_token(trace)
    localization = _localization(
        verdict, Path(sample["path"]), sample.get("mask_path"))
    checks = record.get("last_check_checks") or []
    consistency = [check for check in checks
                   if check.get("kind") == "closing_consistency"]
    text = "\n".join([str(record.get("report") or ""),
                      str(record.get("synthesis") or "")])
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample["dataset"],
        "pair_id": sample.get("pair_id"),
        "edited": bool(sample.get("edited")),
        "truth_whole": sample["whole_image_generation"],
        "truth_local": sample["local_manipulation"],
        "truth_overall": sample["label"],
        "whole": whole,
        "local": local,
        "overall": overall,
        "whole_correct": whole == sample["whole_image_generation"],
        "local_correct": local == sample["local_manipulation"],
        "overall_correct": overall == sample["label"],
        "whole_abstain": whole == "Uncertain",
        "local_abstain": local == "Uncertain",
        "overall_abstain": overall == "Uncertain",
        "first_tool": record.get("first_tool"),
        "order": record.get("executed_order") or [],
        "calls": len(record.get("executed_order") or []),
        "model_turns": record.get("model_turns"),
        "elapsed_s": record.get("elapsed_s"),
        "pim_called": bool(record.get("pim_called")),
        "pim_map_stats": record.get("pim_map_stats"),
        "pim_region_summary": pim.get("region_summary"),
        "pim_aligned": bool(pim.get("aligned_evidence")),
        "pim_mentioned": "pim" in text.lower(),
        "closing_consistency": bool(consistency),
        "closing_checks": consistency,
        "has_region": localization["has_region"],
        "localization_iou": localization["best_iou"],
        "localization_regions": localization["regions"],
        "report": record.get("report"),
        "synthesis": record.get("synthesis"),
    }


def _mean(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return round(statistics.mean(values), 4) if values else None


def _summarise(cases: list[dict]) -> dict:
    edited = [c for c in cases if c["edited"]]
    unedited = [c for c in cases if not c["edited"]]
    localized = [c for c in edited
                 if c["has_region"] and c["localization_iou"] is not None]
    return {
        "n": len(cases),
        "whole_correct": sum(c["whole_correct"] for c in cases),
        "local_correct": sum(c["local_correct"] for c in cases),
        "overall_correct": sum(c["overall_correct"] for c in cases),
        "whole_abstain": sum(c["whole_abstain"] for c in cases),
        "local_abstain": sum(c["local_abstain"] for c in cases),
        "overall_abstain": sum(c["overall_abstain"] for c in cases),
        "edited_n": len(edited),
        "edited_local_correct": sum(c["local_correct"] for c in edited),
        "unedited_n": len(unedited),
        "unedited_local_correct": sum(c["local_correct"] for c in unedited),
        "unedited_local_false_positive": sum(
            c["local"] == "Tampered" for c in unedited),
        "edited_unlocalized": sum(
            not c["has_region"] for c in edited),
        "edited_iou_mean_all": _mean([
            c["localization_iou"] if c["localization_iou"] is not None else 0.0
            for c in edited]),
        "edited_iou_mean_localized": _mean([
            c["localization_iou"] for c in localized]),
        "mean_calls": _mean([c["calls"] for c in cases]),
        "mean_elapsed_s": _mean([c["elapsed_s"] for c in cases]),
        "pim_calls": sum(c["pim_called"] for c in cases),
        "closing_consistency": sum(c["closing_consistency"] for c in cases),
    }


def _fmt(value):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, default=BASE / "samples.json")
    parser.add_argument("--a", type=Path, default=BASE / "A/records.json")
    parser.add_argument("--b", type=Path, default=BASE / "B/records.json")
    parser.add_argument("--c", type=Path, default=BASE / "C/records.json")
    parser.add_argument("--out", type=Path, default=BASE / "comparison")
    args = parser.parse_args()

    samples = {row["sample_id"]: row for row in _load(args.samples)["samples"]}
    arms = {"A": _records(args.a), "B": _records(args.b), "C": _records(args.c)}
    cases = {}
    for arm, records in arms.items():
        cases[arm] = [_case(samples[sid], records[sid])
                      for sid in samples if sid in records]
    missing = {arm: sorted(set(samples) - set(records))
               for arm, records in arms.items()}
    summary = {"schema": "deep_eval24/1", "missing": missing,
               "arms": {}, "by_dataset": {}}
    for arm, rows in cases.items():
        summary["arms"][arm] = _summarise(rows)
        summary["by_dataset"][arm] = {}
        for dataset in ("AutoSplice", "Columbia", "EditBench"):
            summary["by_dataset"][arm][dataset] = _summarise(
                [row for row in rows if row["dataset"] == dataset])

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fields = [
        "sample_id", "dataset", "pair_id", "edited",
        "truth_whole", "truth_local", "truth_overall",
        "A_whole", "A_local", "A_overall", "A_local_correct",
        "B_whole", "B_local", "B_overall", "B_local_correct",
        "C_whole", "C_local", "C_overall", "C_local_correct",
        "A_order", "A_calls", "A_first_tool", "A_elapsed_s",
        "B_order", "B_calls", "B_first_tool", "B_elapsed_s",
        "C_order", "C_calls", "C_first_tool", "C_elapsed_s",
        "A_pim", "B_pim", "C_pim",
        "A_closing", "B_closing", "C_closing",
        "A_region", "B_region", "C_region",
        "A_iou", "B_iou", "C_iou",
    ]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sid, sample in samples.items():
            row = {
                "sample_id": sid,
                "dataset": sample["dataset"],
                "pair_id": sample.get("pair_id"),
                "edited": sample.get("edited"),
                "truth_whole": sample["whole_image_generation"],
                "truth_local": sample["local_manipulation"],
                "truth_overall": sample["label"],
            }
            for arm in ("A", "B", "C"):
                case = next((c for c in cases[arm] if c["sample_id"] == sid), {})
                prefix = arm
                row[f"{prefix}_whole"] = case.get("whole")
                row[f"{prefix}_local"] = case.get("local")
                row[f"{prefix}_overall"] = case.get("overall")
                row[f"{prefix}_local_correct"] = case.get("local_correct")
                row[f"{prefix}_order"] = ">".join(case.get("order") or [])
                row[f"{prefix}_calls"] = case.get("calls")
                row[f"{prefix}_first_tool"] = case.get("first_tool")
                row[f"{prefix}_elapsed_s"] = case.get("elapsed_s")
                row[f"{prefix}_pim"] = case.get("pim_called")
                row[f"{prefix}_closing"] = case.get("closing_consistency")
                row[f"{prefix}_region"] = case.get("has_region")
                row[f"{prefix}_iou"] = case.get("localization_iou")
            writer.writerow(row)

    (out / "summary.json").write_text(
        json.dumps({**summary, "cases": cases}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = ["# 24 图 × 3 组深判对照", "",
             "A 默认自主；B 自主 + LAST CHECK + aligned_pim；C 固定 PROBE→TruFor→PIM。",
             "弃权保留在分母并单列；IoU 仅对编辑图并使用离线掩码。", ""]
    for arm in ("A", "B", "C"):
        lines += [f"## {arm}", "",
                  "| 数据集 | n | 整图正确 | 局部正确 | 局部弃权 | 编辑局部正确 | 未编辑误报 | 未定位 | 平均 IoU(全部/已定位) | 平均调用 | 平均耗时(s) | PIM 调用 | 结案澄清 |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|"]
        for dataset in ("AutoSplice", "Columbia", "EditBench", "ALL"):
            item = (summary["arms"][arm] if dataset == "ALL"
                    else summary["by_dataset"][arm][dataset])
            lines.append(
                f"| {dataset} | {item['n']} | {item['whole_correct']} | "
                f"{item['local_correct']} | {item['local_abstain']} | "
                f"{item['edited_local_correct']}/{item['edited_n']} | "
                f"{item['unedited_local_false_positive']}/{item['unedited_n']} | "
                f"{item['edited_unlocalized']}/{item['edited_n']} | "
                f"{_fmt(item['edited_iou_mean_all'])} / "
                f"{_fmt(item['edited_iou_mean_localized'])} | "
                f"{_fmt(item['mean_calls'])} | {_fmt(item['mean_elapsed_s'])} | "
                f"{item['pim_calls']}/{item['n']} | "
                f"{item['closing_consistency']} |")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({arm: summary["arms"][arm] for arm in ("A", "B", "C")},
                     ensure_ascii=False, indent=2))
    if any(missing.values()):
        print("MISSING", json.dumps(missing, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
