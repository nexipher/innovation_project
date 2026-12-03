#!/usr/bin/env python3
"""Report the 3-image same-region citation check against d09a466 traces."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _records(path: Path, root: Path) -> dict:
    rows = {}
    for record in _load(path):
        trace = _load(root / record["trace_path"])
        rows[record["sample_id"]] = (record, trace)
    return rows


def _labels(verdict: dict) -> str:
    return (f"{verdict.get('whole_image_generation')}/"
            f"{verdict.get('local_manipulation')}/{verdict.get('verdict')}")


def _bboxes(verdict: dict) -> list[list[int]]:
    boxes = []
    for region in verdict.get("suspicious_regions") or []:
        if isinstance(region, dict) and isinstance(region.get("bbox"), list):
            boxes.append([int(round(float(v))) for v in region["bbox"]])
    return boxes


def _final_text(trace: dict) -> str:
    for turn in reversed(trace.get("conversations") or []):
        if turn.get("from") == "gpt":
            return str(turn.get("value") or "")
    return ""


def _cited(trace: dict) -> list[str]:
    return sorted(set(re.findall(r"E-[0-9a-fA-F]{6,}", _final_text(trace))))


def _iou(image_path: Path, mask_path: Path | None,
         bbox: list[int]) -> float | None:
    if not mask_path or not mask_path.exists():
        return None
    try:
        with Image.open(image_path) as image:
            width, height = image.size
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if mask is None:
            return None
        if mask.shape != (height, width):
            mask = cv2.resize(mask, (width, height),
                              interpolation=cv2.INTER_NEAREST)
        ys, xs = np.where(mask > 0)
        if not ys.size:
            return None
        truth = [int(ys.min()), int(xs.min()),
                 int(ys.max()) + 1, int(xs.max()) + 1]
        y0, x0, y1, x1 = bbox
        y0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        x0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        y1 = max(y0 + 1, min(height, int(round(y1 / 1000 * height))))
        x1 = max(x0 + 1, min(width, int(round(x1 / 1000 * width))))
        inter = max(0, min(y1, truth[2]) - max(y0, truth[0])) * max(
            0, min(x1, truth[3]) - max(x0, truth[1]))
        union = ((y1 - y0) * (x1 - x0)
                 + (truth[2] - truth[0]) * (truth[3] - truth[1]) - inter)
        return round(inter / union, 3) if union else 0.0
    except Exception:
        return None


def _short(sample_id: str) -> str:
    if sample_id == "autosplice__39406__authentic__q95":
        return "AS 39406 authentic"
    if sample_id == "autosplice__39406__0__q95":
        return "AS 39406_0 edited"
    if sample_id == "columbia__canong3_canonxt_sub_02__spliced":
        return "COL canonxt_sub_02"
    return sample_id


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-records", type=Path, required=True)
    parser.add_argument("--baseline-root", type=Path, required=True)
    parser.add_argument("--new-records", type=Path, required=True)
    parser.add_argument("--new-root", type=Path, required=True)
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = {item["sample_id"]: item
               for item in _load(args.samples)["samples"]}
    baseline = _records(args.baseline_records, args.baseline_root)
    new = _records(args.new_records, args.new_root)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for sample_id, sample in samples.items():
        base_record, base_trace = baseline[sample_id]
        new_record, new_trace = new[sample_id]
        base_v = base_trace.get("final_verdict") or {}
        new_v = new_trace.get("final_verdict") or {}
        check = (new_v.get("evidence_check") or {})
        same = check.get("same_region_check") or {}
        new_boxes = _bboxes(new_v)
        base_boxes = _bboxes(base_v)
        ious = []
        for box in new_boxes:
            ious.append(_iou(
                args.new_root / sample["path"],
                args.new_root / sample["mask_path"]
                if sample.get("mask_path") else None,
                box))
        rows.append({
            "sample_id": sample_id,
            "short": _short(sample_id),
            "truth": sample.get("local_manipulation"),
            "baseline": {
                "labels": _labels(base_v),
                "bboxes": base_boxes,
                "calls": base_record.get("executed_order") or [],
                "cited": _cited(base_trace),
            },
            "new": {
                "labels": _labels(new_v),
                "bboxes": new_boxes,
                "bbox_iou": ious,
                "calls": new_record.get("executed_order") or [],
                "cited": _cited(new_trace),
                "evidence_check": {
                    "status": check.get("status"),
                    "findings": check.get("findings") or [],
                    "after_correction": check.get("after_correction") or [],
                    "same_region_check": same,
                    "correction_note": check.get("correction_note"),
                },
            },
        })
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = [
        "# 同区证据引用核对：d09a466 vs 本轮（3 图）",
        "",
        "## 配置",
        "",
        "- 基线：`d09a466` 的 branch trace；本轮：当前分支同区引用核对代码。",
        "- Base Qwen3-VL-8B-Instruct，non-thinking，PROBE/TruFor/PIM；"
        "FIRST LOOK=false，LAST CHECK=true，aligned_pim，同一专家缓存。",
        "- 三图：AS39406 authentic、AS39406_0 edited、Columbia canonxt_sub_02。",
        "- 掩码只用于离线 IoU。",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 local | d09a466 | 本轮 | 核对 | 最终 bbox |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        same = row["new"]["evidence_check"]["same_region_check"] or {}
        status = same.get("status") or "无记录"
        lines.append(
            f"| {row['short']} | {row['truth']} | {row['baseline']['labels']} | "
            f"{row['new']['labels']} | {status} | "
            f"{row['new']['bboxes'] or '无'} |")
    lines += ["", "## 逐图详情", ""]
    for row in rows:
        b = row["baseline"]
        n = row["new"]
        check = n["evidence_check"]
        same = check["same_region_check"] or {}
        lines.append(f"### {row['short']}")
        lines.append(f"- 真值 local：{row['truth']}")
        lines.append(f"- d09a466：{b['labels']}；bbox={b['bboxes']}；"
                     f"calls={b['calls']}；cited={b['cited']}")
        lines.append(f"- 本轮：{n['labels']}；bbox={n['bboxes']}；"
                     f"IoU={n['bbox_iou']}；calls={n['calls']}；"
                     f"cited={n['cited']}")
        lines.append(f"- 同区核对：status={same.get('status')}；"
                     f"findings={json.dumps(same.get('findings'), ensure_ascii=False)}")
        if same.get("after_correction"):
            lines.append(f"- 纠正后仍存在："
                         f"{json.dumps(same.get('after_correction'), ensure_ascii=False)}")
        if check.get("correction_note"):
            lines.append(f"- 纠正提示：{check['correction_note']}")
        lines.append(f"- evidence_check status：{check.get('status')}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- 核对只在结论明确声称两位专家同区一致并共同支持 Tampered 时触发。",
        "- 单专家支持、或分别说明两位专家不同热区时，不触发。",
        "- 纠正复用证据账本的一次机会；不新增 LAST CHECK，最终标签由模型决定。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"schema": "same_region_check_analysis/1",
                      "cases": len(rows), "output": str(out)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
