#!/usr/bin/env python3
"""Compare main a36f24b8 and the fixed branch on the frozen unseen-24 set."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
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
        return f"AS {parts[1]}_{parts[2]}" if len(parts) > 3 else f"AS {parts[1]}"
    if sid.startswith("columbia__"):
        return "COL " + sid.split("__")[1].replace("canong3_", "g3_")
    if sid.startswith("editbench__"):
        return "EB " + sid.split("__")[1]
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


def _evidence_check(trace: dict) -> dict:
    verdict = trace.get("final_verdict") or {}
    check = verdict.get("evidence_check") or {}
    same = check.get("same_region_check") or {}
    return {
        "status": check.get("status"),
        "same_region_status": same.get("status"),
        "same_region_findings": len(same.get("findings") or []),
        "same_region_after": len(same.get("after_correction") or []),
        "correction_note": check.get("correction_note"),
    }


def _diff(main_row: dict, branch_row: dict) -> list[str]:
    diffs = []
    if main_row["calls"] != branch_row["calls"]:
        diffs.append("工具选择")
    if main_row["whole"] != branch_row["whole"]:
        diffs.append("证据解读（整图）")
    if (main_row["local"] != branch_row["local"]
            or main_row["bboxes"] != branch_row["bboxes"]):
        diffs.append("证据解读（局部）")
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
            "elapsed_s": record.get("elapsed_s"),
            "bboxes": boxes,
            "bbox_iou": ious,
            "cited": _cited_ids(trace),
            "checks": _checks(record, trace),
            "evidence_check": _evidence_check(trace),
            "report": record.get("report"),
            "synthesis": record.get("synthesis"),
            "trace_path": str(trace_path),
        }
    return rows


def _metrics(rows: list[dict], side: str) -> dict:
    edited = [row for row in rows if row["edited"]]
    unedited = [row for row in rows if not row["edited"]]
    return {
        "whole_correct": sum(r[side]["whole"] == r["truth"]["whole"]
                             for r in rows),
        "overall_correct": sum(r[side]["overall"] == r["truth"]["label"]
                               for r in rows),
        "edited_whole_correct": sum(r[side]["whole"] == r["truth"]["whole"]
                                    for r in edited),
        "edited_overall_correct": sum(
            r[side]["overall"] == r["truth"]["label"] for r in edited),
        "unedited_whole_correct": sum(
            r[side]["whole"] == r["truth"]["whole"] for r in unedited),
        "unedited_overall_correct": sum(
            r[side]["overall"] == r["truth"]["label"] for r in unedited),
        "edited_local": sum(r[side]["local"] == "Tampered" for r in edited),
        "edited_iou": round(sum(
            max((v for v in r[side]["bbox_iou"] if v is not None),
                default=0.0) for r in edited) / len(edited), 3),
        "unedited_not": sum(r[side]["local"] == "Not tampered"
                            for r in unedited),
        "unedited_fp": sum(r[side]["local"] == "Tampered"
                           for r in unedited),
        "unedited_uncertain": sum(r[side]["local"] == "Uncertain"
                                  for r in unedited),
        "unedited_bbox": sum(bool(r[side]["bboxes"]) for r in unedited),
        "overall_uncertain": sum(r[side]["overall"] == "Uncertain"
                                 for r in rows),
        "local_uncertain": sum(r[side]["local"] == "Uncertain"
                               for r in rows),
        "expert_calls": round(sum(
            r[side]["expert_calls"] or 0 for r in rows) / len(rows), 2),
        "call_tools": dict(Counter(
            tool for r in rows for tool in r[side]["calls"])),
    }


def _dataset_metrics(rows: list[dict], side: str) -> list[dict]:
    out = []
    for dataset in ("AutoSplice", "Columbia", "EditBench"):
        subset = [row for row in rows if row["dataset"] == dataset]
        metrics = _metrics(subset, side)
        out.append({"dataset": dataset, **metrics})
    return out


def _fmt_ids(rows: list[dict]) -> str:
    return "、".join(row["short"] for row in rows) or "无"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--main-records", type=Path, required=True)
    parser.add_argument("--branch-records", type=Path, required=True)
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--main-label", default="main a36f24b8")
    parser.add_argument("--branch-label", default="branch e57af01")
    args = parser.parse_args()
    samples = {item["sample_id"]: item
               for item in _load(args.samples)["samples"]}
    main_rows = _parse_side(args.main_records, args.root, samples)
    branch_rows = _parse_side(args.branch_records, args.root, samples)
    rows = []
    for sample_id, sample in samples.items():
        m = main_rows[sample_id]
        b = branch_rows[sample_id]
        rows.append({
            "sample_id": sample_id,
            "short": m["short"],
            "dataset": sample.get("dataset"),
            "edited": bool(sample.get("edited")),
            "truth": {
                "label": sample.get("label"),
                "whole": sample.get("whole_image_generation"),
                "local": sample.get("local_manipulation"),
                "note": sample.get("note"),
            },
            "main": m,
            "branch": b,
            "diff": _diff(m, b),
        })
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    m_counts = _metrics(rows, "main")
    b_counts = _metrics(rows, "branch")
    m_ds = _dataset_metrics(rows, "main")
    b_ds = _dataset_metrics(rows, "branch")
    edited = [r for r in rows if r["edited"]]
    unedited = [r for r in rows if not r["edited"]]
    new_detections = [
        r for r in edited
        if r["branch"]["local"] == "Tampered"
        and r["main"]["local"] != "Tampered"]
    lost_detections = [
        r for r in edited
        if r["main"]["local"] == "Tampered"
        and r["branch"]["local"] != "Tampered"]
    new_fps = [
        r for r in unedited
        if r["branch"]["local"] == "Tampered"
        and r["main"]["local"] != "Tampered"]
    resolved_fps = [
        r for r in unedited
        if r["main"]["local"] == "Tampered"
        and r["branch"]["local"] != "Tampered"]
    local_abstain = [
        r for r in rows if r["branch"]["local"] == "Uncertain"]
    overall_abstain = [
        r for r in rows if r["branch"]["overall"] == "Uncertain"]
    main_local_abstain = [
        r for r in rows if r["main"]["local"] == "Uncertain"]
    main_overall_abstain = [
        r for r in rows if r["main"]["overall"] == "Uncertain"]

    lines = [
        "# unseen24：main 与固定实验分支正式深判对照",
        "",
        "## 配置",
        "",
        f"- main：`{args.main_label}`（无 candidate_exclusion 开关）；"
        f"实验分支：`{args.branch_label}`（`--candidate-exclusion on`）。",
        "- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；"
        "PROBE/TruFor/PIM。",
        "- 从原图开始自主调用；FIRST LOOK=false，LAST CHECK=true，"
        "aligned_pim，同一专家缓存。",
        "- 24 张：每数据集 4 编辑 + 4 未编辑；源图排除此前规则调整/错例"
        "样本及其变体（清单见 `sft_data/unseen24_20261203/selection.md`）。",
        "- 掩码只做离线评分；弃权单列，不算检出。",
        "",
        "## 总览",
        "",
        f"| 指标 | {args.main_label} | {args.branch_label} |",
        "|---|---|---|",
        f"| 整图正确 | {m_counts['whole_correct']}/24 | "
        f"{b_counts['whole_correct']}/24 |",
        f"| 总体正确 | {m_counts['overall_correct']}/24 | "
        f"{b_counts['overall_correct']}/24 |",
        f"| 编辑图整图正确 | {m_counts['edited_whole_correct']}/12 | "
        f"{b_counts['edited_whole_correct']}/12 |",
        f"| 编辑图总体正确 | {m_counts['edited_overall_correct']}/12 | "
        f"{b_counts['edited_overall_correct']}/12 |",
        f"| 未编辑图整图正确 | {m_counts['unedited_whole_correct']}/12 | "
        f"{b_counts['unedited_whole_correct']}/12 |",
        f"| 未编辑图总体正确 | {m_counts['unedited_overall_correct']}/12 | "
        f"{b_counts['unedited_overall_correct']}/12 |",
        f"| 编辑图局部 Tampered | {m_counts['edited_local']}/12 | "
        f"{b_counts['edited_local']}/12 |",
        f"| 编辑图定位 IoU 均值 | {m_counts['edited_iou']} | "
        f"{b_counts['edited_iou']} |",
        f"| 未编辑图 local Not | {m_counts['unedited_not']}/12 | "
        f"{b_counts['unedited_not']}/12 |",
        f"| 未编辑图 local Tampered 误报 | {m_counts['unedited_fp']}/12 | "
        f"{b_counts['unedited_fp']}/12 |",
        f"| 未编辑图 local Uncertain | {m_counts['unedited_uncertain']}/12 | "
        f"{b_counts['unedited_uncertain']}/12 |",
        f"| 未编辑图输出 bbox | {m_counts['unedited_bbox']}/12 | "
        f"{b_counts['unedited_bbox']}/12 |",
        f"| 总体 Uncertain 弃权 | {m_counts['overall_uncertain']}/24 | "
        f"{b_counts['overall_uncertain']}/24 |",
        f"| 局部 Uncertain 弃权 | {m_counts['local_uncertain']}/24 | "
        f"{b_counts['local_uncertain']}/24 |",
        f"| 平均专家调用 | {m_counts['expert_calls']} | "
        f"{b_counts['expert_calls']} |",
        f"| 实际调用 probe/trufor/pim | "
        f"{m_counts['call_tools'].get('probe', 0)}/"
        f"{m_counts['call_tools'].get('trufor', 0)}/"
        f"{m_counts['call_tools'].get('pim', 0)} | "
        f"{b_counts['call_tools'].get('probe', 0)}/"
        f"{b_counts['call_tools'].get('trufor', 0)}/"
        f"{b_counts['call_tools'].get('pim', 0)} |",
        "",
        "## 分数据集",
        "",
        "| 数据集 | 侧 | 整图正确 | 总体正确 | 编辑局部 Tampered | "
        "编辑 IoU | 未编辑误报 | 未编辑弃权 | 总体弃权 | 平均调用 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for m_row, b_row in zip(m_ds, b_ds):
        for label, row in ((args.main_label, m_row),
                           (args.branch_label, b_row)):
            lines.append(
                f"| {row['dataset']} | {label} | "
                f"{row['whole_correct']}/8 | {row['overall_correct']}/8 | "
                f"{row['edited_local']}/4 | {row['edited_iou']} | "
                f"{row['unedited_fp']}/4 | {row['unedited_uncertain']}/4 | "
                f"{row['overall_uncertain']}/8 | {row['expert_calls']} |")
    lines += [
        "",
        "## 新增/减少",
        "",
        f"- 新增检出（编辑图，branch Tampered 且 main 非 Tampered）："
        f"{_fmt_ids(new_detections)}（{len(new_detections)}）",
        f"- 减少检出（编辑图，main Tampered 且 branch 非 Tampered）："
        f"{_fmt_ids(lost_detections)}（{len(lost_detections)}）",
        f"- 新增误报（未编辑图，branch Tampered 且 main 非 Tampered）："
        f"{_fmt_ids(new_fps)}（{len(new_fps)}）",
        f"- 减少误报（未编辑图，main Tampered 且 branch 非 Tampered）："
        f"{_fmt_ids(resolved_fps)}（{len(resolved_fps)}）",
        f"- branch 局部弃权：{_fmt_ids(local_abstain)}"
        f"（{len(local_abstain)}）",
        f"- branch 总体弃权：{_fmt_ids(overall_abstain)}"
        f"（{len(overall_abstain)}）",
        f"- main 局部弃权：{_fmt_ids(main_local_abstain)}"
        f"（{len(main_local_abstain)}）",
        f"- main 总体弃权：{_fmt_ids(main_overall_abstain)}"
        f"（{len(main_overall_abstain)}）",
        "",
        "## 新增检出/误报明细",
        "",
        "| 类型 | 样本 | 真值 | main | branch | bbox IoU | "
        "main 调用 | branch 调用 | 差异 | branch 同区核对 |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for kind, subset in (("新增检出", new_detections),
                         ("新增误报", new_fps),
                         ("减少检出", lost_detections),
                         ("减少误报", resolved_fps)):
        for row in subset:
            m, b = row["main"], row["branch"]
            m_iou = "/".join(str(v) for v in m["bbox_iou"]) or "无"
            b_iou = "/".join(str(v) for v in b["bbox_iou"]) or "无"
            same = b["evidence_check"].get("same_region_status") or "无"
            lines.append(
                f"| {kind} | {row['short']} | {row['truth']['whole']}/"
                f"{row['truth']['local']} | {m['labels']} | {b['labels']} | "
                f"{m_iou}→{b_iou} | {'→'.join(m['calls']) or '无'} | "
                f"{'→'.join(b['calls']) or '无'} | "
                f"{', '.join(row['diff']) or '无'} | {same} |")
    lines += [
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 whole/local | main 标签; bbox IoU | "
        "branch 标签; bbox IoU | main 调用 | branch 调用 | 差异 |",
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
            f"{row['truth']['local']} | {m['labels']}; {m_box}; "
            f"IoU {m_iou} | {b['labels']}; {b_box}; IoU {b_iou} | "
            f"{'→'.join(m['calls']) or '无'} | "
            f"{'→'.join(b['calls']) or '无'} | "
            f"{', '.join(row['diff']) or '无'} |")
    lines += ["", "## 逐图详情", ""]
    for row in rows:
        m, b = row["main"], row["branch"]
        lines.append(f"### {row['short']}")
        lines.append(f"- 真值：whole={row['truth']['whole']}，"
                     f"local={row['truth']['local']}，"
                     f"label={row['truth']['label']}；"
                     f"{row['truth'].get('note') or ''}")
        lines.append(f"- main：{m['labels']}；bbox={m['bboxes']}；"
                     f"IoU={m['bbox_iou']}；calls={m['calls']}；"
                     f"expert_calls={m['expert_calls']}；cited={m['cited']}")
        lines.append(f"- branch：{b['labels']}；bbox={b['bboxes']}；"
                     f"IoU={b['bbox_iou']}；calls={b['calls']}；"
                     f"expert_calls={b['expert_calls']}；cited={b['cited']}")
        for label, side in (("main", m), ("branch", b)):
            if side["checks"]:
                lines.append(
                    f"- {label} 复核："
                    + "；".join(
                        f"{c['kind']}({c['before']}→{c['after_check']}"
                        f"{'/' + str(c['called']) if c['called'] else ''})"
                        for c in side["checks"]))
        if b["evidence_check"].get("status") not in (None, "pass",
                                                     "pass_after_correction"):
            lines.append(
                f"- branch evidence_check：{b['evidence_check'].get('status')}；"
                f"同区 {b['evidence_check'].get('same_region_status')}"
                f"（findings {b['evidence_check'].get('same_region_findings')}，"
                f"after {b['evidence_check'].get('same_region_after')}）")
        lines.append(f"- 差异：{', '.join(row['diff']) or '无'}")
        lines.append(f"- main 报告：{m['report']}")
        lines.append(f"- branch 报告：{b['report']}")
        lines.append(f"- branch trace：{b['trace_path']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- 新增检出/新增误报以 main 为参照，只统计 local=Tampered；"
        "Uncertain 不计入检出，单独列出。",
        "- 差异分类：调用顺序不同→工具选择；whole/local/bbox 不同→"
        "证据解读；overall 或复核结果不同→结案。",
        "- 掩码只用于离线定位 IoU；未编辑图的 mask 不参与模型输入。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "unseen24_ab_analysis/1",
        "cases": len(rows),
        "new_detections": len(new_detections),
        "new_fps": len(new_fps),
        "output": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
