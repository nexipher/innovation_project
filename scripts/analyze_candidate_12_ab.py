#!/usr/bin/env python3
"""Compare main (a36f24b8) and the fixed experiment branch on 12 images.

Both arms start from the original image and choose PROBE/TruFor/PIM
autonomously.  Masks are used offline only for localization IoU and
unedited-image checks.
"""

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


def _short(sample: dict) -> str:
    sid = sample["sample_id"]
    if sid.startswith("autosplice__"):
        parts = sid.split("__")
        base = parts[1]
        variant = parts[2] if len(parts) > 2 else ""
        return f"AS {base}_{variant}" if variant else f"AS {base}"
    if sid.startswith("columbia__"):
        return "COL " + sid.split("__")[1].replace("canong3_", "g3_")
    if "eb_gen_007" in sid:
        return "EB007 horse " + ("edited" if "edited" in sid else "original")
    if "eb_gen_013" in sid:
        return "EB013 sloth " + ("edited" if "edited" in sid else "original")
    return sid


def _labels(row: dict) -> str:
    return (f"{row.get('whole_image_generation')}/"
            f"{row.get('local_manipulation')}/{row.get('verdict')}")


def _final_text(trace: dict) -> str:
    for turn in reversed(trace.get("conversations") or []):
        if turn.get("from") == "gpt":
            return str(turn.get("value") or "")
    return ""


def _cited_ids(trace: dict) -> list[str]:
    return sorted(set(re.findall(r"E-[0-9a-fA-F]{6,}", _final_text(trace))))


def _bboxes(trace: dict) -> list[list[int]]:
    verdict = trace.get("final_verdict") or {}
    boxes = []
    for region in verdict.get("suspicious_regions") or []:
        if not isinstance(region, dict):
            continue
        bbox = region.get("bbox")
        if isinstance(bbox, list) and len(bbox) == 4:
            boxes.append([int(round(float(v))) for v in bbox])
    return boxes


def _checks(record: dict, trace: dict) -> list[dict]:
    rows = record.get("last_check_checks")
    if rows is None:
        rows = (trace.get("metadata") or {}).get("last_check_checks") or []
    out = []
    for item in rows or []:
        if not isinstance(item, dict):
            continue
        out.append({
            "kind": item.get("kind"),
            "before": item.get("candidate_verdict", item.get("verdict")),
            "after_check": item.get("after_check"),
            "called": item.get("called_tool") or item.get("called_expert"),
            "issues": item.get("issues") or [],
            "candidate_ids": item.get("candidate_ids") or [],
            "policy_reasons": item.get("policy_reasons") or [],
        })
    return out


def _calls(record: dict, trace: dict) -> list[str]:
    order = record.get("executed_order")
    if order:
        return list(order)
    return [token.get("call_id") or token.get("source")
            for token in trace.get("evidence_chain") or []]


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


def _tool_contradictions(record: dict, trace: dict) -> list[str]:
    status = record.get("tool_status") or (
        (trace.get("final_verdict") or {}).get("tool_status") or {})
    measured = [item.get("tool") for item in status.get("measured") or []
                if isinstance(item, dict)]
    text = "\n".join([
        str(record.get("report") or ""),
        str(record.get("synthesis") or ""),
        _final_text(trace),
    ])
    found = []
    for tool in measured:
        if not tool:
            continue
        escaped = re.escape(tool)
        if re.search(
                rf"未调用.{{0,4}}{escaped}(?!\s*(?:以|之)?外)", text):
            found.append(tool)
        elif re.search(rf"{escaped}.{{0,4}}未调用", text):
            found.append(tool)
    return sorted(set(found))


def _diff(main_row: dict, branch_row: dict) -> list[str]:
    diffs = []
    if main_row["calls"] != branch_row["calls"]:
        diffs.append("工具选择")
    if main_row["whole"] != branch_row["whole"]:
        diffs.append("证据解读（整图）")
    if (main_row["local"] != branch_row["local"]
            or main_row["bboxes"] != branch_row["bboxes"]):
        diffs.append("局部证据判断")
    if (main_row["overall"] != branch_row["overall"]
            or [(c["kind"], c["after_check"]) for c in main_row["checks"]]
            != [(c["kind"], c["after_check"]) for c in branch_row["checks"]]):
        diffs.append("结案")
    return diffs


def _parse_side(records_path: Path, root: Path, samples: dict) -> dict:
    rows = {}
    for record in _load(records_path):
        sample = samples[record["sample_id"]]
        trace_path = root / record["trace_path"]
        trace = _load(trace_path)
        verdict = trace.get("final_verdict") or {}
        boxes = _bboxes(trace)
        ious = [
            _iou(root / sample["path"],
                 root / sample["mask_path"] if sample.get("mask_path") else None,
                 box)
            for box in boxes]
        rows[record["sample_id"]] = {
            "sample_id": record["sample_id"],
            "short": _short(sample),
            "labels": _labels(verdict),
            "whole": verdict.get("whole_image_generation"),
            "local": verdict.get("local_manipulation"),
            "overall": verdict.get("verdict"),
            "certainty": verdict.get("certainty"),
            "calls": _calls(record, trace),
            "first_tool": record.get("first_tool"),
            "pim_called": record.get("pim_called"),
            "expert_calls": record.get("expert_calls"),
            "model_turns": record.get("model_turns"),
            "bboxes": boxes,
            "bbox_iou": ious,
            "cited": _cited_ids(trace),
            "checks": _checks(record, trace),
            "tool_contradictions": _tool_contradictions(record, trace),
            "candidate_check": record.get("candidate_assessment_check"),
            "report": record.get("report"),
            "synthesis": record.get("synthesis"),
            "trace_path": str(trace_path),
        }
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--main-root", type=Path, required=True)
    parser.add_argument("--branch-root", type=Path, required=True)
    parser.add_argument("--main-records", type=Path, required=True)
    parser.add_argument("--branch-records", type=Path, required=True)
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = {item["sample_id"]: item
               for item in _load(args.samples)["samples"]}
    main_rows = _parse_side(args.main_records, args.main_root, samples)
    branch_rows = _parse_side(args.branch_records, args.branch_root, samples)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for sample_id, sample in samples.items():
        m = main_rows[sample_id]
        b = branch_rows[sample_id]
        edited = bool(sample.get("edited"))
        row = {
            "sample_id": sample_id,
            "short": m["short"],
            "dataset": sample.get("dataset"),
            "edited": edited,
            "truth": {
                "label": sample.get("label"),
                "whole": sample.get("whole_image_generation"),
                "local": sample.get("local_manipulation"),
                "note": sample.get("note"),
            },
            "main": m,
            "branch": b,
            "diff": _diff(m, b),
        }
        rows.append(row)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    def counts(rows, side):
        edited = [r for r in rows if r["edited"]]
        unedited = [r for r in rows if not r["edited"]]
        return {
            "whole_correct": sum(
                r[side]["whole"] == r["truth"]["whole"] for r in rows),
            "overall_correct": sum(
                r[side]["overall"] == r["truth"]["label"] for r in rows),
            "edited_whole_correct": sum(
                r[side]["whole"] == r["truth"]["whole"] for r in edited),
            "edited_overall_correct": sum(
                r[side]["overall"] == r["truth"]["label"] for r in edited),
            "unedited_whole_correct": sum(
                r[side]["whole"] == r["truth"]["whole"] for r in unedited),
            "unedited_overall_correct": sum(
                r[side]["overall"] == r["truth"]["label"] for r in unedited),
            "edited_local": sum(
                r[side]["local"] == "Tampered" for r in edited),
            "edited_iou": round(sum(
                max((v for v in r[side]["bbox_iou"] if v is not None),
                    default=0.0) for r in edited) / len(edited), 3),
            "unedited_not": sum(
                r[side]["local"] == "Not tampered" for r in unedited),
            "unedited_fp": sum(
                r[side]["local"] == "Tampered" for r in unedited),
            "unedited_uncertain": sum(
                r[side]["local"] == "Uncertain" for r in unedited),
            "unedited_bbox": sum(
                bool(r[side]["bboxes"]) for r in unedited),
            "overall_uncertain": sum(
                r[side]["overall"] == "Uncertain" for r in rows),
            "local_uncertain": sum(
                r[side]["local"] == "Uncertain" for r in rows),
            "expert_calls": round(sum(
                r[side]["expert_calls"] or 0 for r in rows) / len(rows), 2),
        }

    main_counts = counts(rows, "main")
    branch_counts = counts(rows, "branch")
    lines = [
        "# 12 图 main 与实验分支正式深判对照",
        "",
        "## 配置",
        "",
        "- main：`a36f24b8`；实验分支：`da4c96d`（`5b4500fb` + 工具状态表述修复）。",
        "- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM。",
        "- 从原图自主调用；FIRST LOOK=false，LAST CHECK=true，aligned_pim，同一专家缓存。",
        "- 6 张编辑图 + 6 张未编辑图；每数据集 4 张。未使用 §14.59/§14.60 的 AS39436_1、EB004、EB006；未编辑 EB007/EB013 原图带可见 Imagen 水印。",
        "- 掩码只做离线评分。",
        "",
        "## 总览",
        "",
        "| 指标 | main a36f24b8 | branch da4c96d |",
        "|---|---|---|",
        f"| 整图正确 | {main_counts['whole_correct']}/12 | {branch_counts['whole_correct']}/12 |",
        f"| 总体正确 | {main_counts['overall_correct']}/12 | {branch_counts['overall_correct']}/12 |",
        f"| 编辑图整图正确 | {main_counts['edited_whole_correct']}/6 | {branch_counts['edited_whole_correct']}/6 |",
        f"| 编辑图总体正确 | {main_counts['edited_overall_correct']}/6 | {branch_counts['edited_overall_correct']}/6 |",
        f"| 未编辑图整图正确 | {main_counts['unedited_whole_correct']}/6 | {branch_counts['unedited_whole_correct']}/6 |",
        f"| 未编辑图总体正确 | {main_counts['unedited_overall_correct']}/6 | {branch_counts['unedited_overall_correct']}/6 |",
        f"| 编辑图局部 Tampered | {main_counts['edited_local']}/6 | {branch_counts['edited_local']}/6 |",
        f"| 编辑图定位 IoU 均值 | {main_counts['edited_iou']} | {branch_counts['edited_iou']} |",
        f"| 未编辑图 local Not | {main_counts['unedited_not']}/6 | {branch_counts['unedited_not']}/6 |",
        f"| 未编辑图 local Tampered 误报 | {main_counts['unedited_fp']}/6 | {branch_counts['unedited_fp']}/6 |",
        f"| 未编辑图 local Uncertain | {main_counts['unedited_uncertain']}/6 | {branch_counts['unedited_uncertain']}/6 |",
        f"| 未编辑图输出 bbox | {main_counts['unedited_bbox']}/6 | {branch_counts['unedited_bbox']}/6 |",
        f"| 总体 Uncertain 弃权 | {main_counts['overall_uncertain']}/12 | {branch_counts['overall_uncertain']}/12 |",
        f"| 局部 Uncertain | {main_counts['local_uncertain']}/12 | {branch_counts['local_uncertain']}/12 |",
        f"| 平均专家调用 | {main_counts['expert_calls']} | {branch_counts['expert_calls']} |",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 whole/local | main whole/local/总体; bbox IoU | branch whole/local/总体; bbox IoU | main 调用 | branch 调用 | 差异 |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        m, b = row["main"], row["branch"]
        m_iou = "/".join(str(v) for v in m["bbox_iou"]) or "无"
        b_iou = "/".join(str(v) for v in b["bbox_iou"]) or "无"
        m_box = "；".join(str(x) for x in m["bboxes"]) or "无"
        b_box = "；".join(str(x) for x in b["bboxes"]) or "无"
        lines.append(
            f"| {row['short']} | {row['truth']['whole']}/"
            f"{row['truth']['local']} | {m['labels']}; {m_box}; IoU {m_iou} | "
            f"{b['labels']}; {b_box}; IoU {b_iou} | "
            f"{'→'.join(m['calls'])} | {'→'.join(b['calls'])} | "
            f"{', '.join(row['diff']) or '无'} |")
    lines += ["", "## 逐图详情", ""]
    for row in rows:
        m, b = row["main"], row["branch"]
        lines.append(f"### {row['short']}")
        lines.append(f"- 真值：whole={row['truth']['whole']}，"
                     f"local={row['truth']['local']}，label={row['truth']['label']}；"
                     f"{row['truth'].get('note') or ''}")
        lines.append(f"- main：{m['labels']}；bbox={m['bboxes']}；"
                     f"IoU={m['bbox_iou']}；calls={m['calls']}；"
                     f"expert_calls={m['expert_calls']}；"
                     f"cited={m['cited']}")
        lines.append(f"- branch：{b['labels']}；bbox={b['bboxes']}；"
                     f"IoU={b['bbox_iou']}；calls={b['calls']}；"
                     f"expert_calls={b['expert_calls']}；"
                     f"cited={b['cited']}")
        for label, side in (("main", m), ("branch", b)):
            if side["checks"]:
                lines.append(
                    f"- {label} 复核："
                    + "；".join(
                        f"{c['kind']}({c['before']}→{c['after_check']}"
                        f"{'/' + str(c['called']) if c['called'] else ''})"
                        for c in side["checks"]))
            if side["tool_contradictions"]:
                lines.append(
                    f"- {label} 工具状态矛盾："
                    + "、".join(side["tool_contradictions"]))
        lines.append(f"- 差异：{', '.join(row['diff']) or '无'}")
        lines.append(f"- main 报告：{m['report']}")
        lines.append(f"- branch 报告：{b['report']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- 两臂均从原图自主调用；main 无候选证据 policy/工具状态修复，branch 有。",
        "- 掩码只用于离线定位 IoU；未编辑图的 mask 不参与模型输入。",
        "- 差异按工具选择、局部证据判断、结案三类归属；同一图可有多个类别。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "candidate_12_ab_analysis/1",
        "cases": len(rows),
        "output": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
