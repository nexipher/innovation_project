#!/usr/bin/env python3
"""Compare the formal deep runs after the candidate-policy wording fix.

The new runs are autonomous: the model chooses PROBE/TruFor/PIM from the
original image.  The previous round is the fixed-evidence replay in
``sft_data/candidate_decision_replay_20261203_round2``; masks are offline-only.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PREV = ROOT / "sft_data/candidate_decision_replay_20261203_round2"
SAMPLES = ROOT / "sft_data/candidate_followup_20261203/samples.json"
EXPECTED = {
    "autosplice__39436__1__q95": {
        "local": "Tampered", "bbox": True},
    "editbench__eb_gen_004_cat__edited": {
        "local": "Uncertain", "whole": "AI-generated", "overall": "Fake"},
    "editbench__eb_gen_006_cat__original": {
        "local": "Not tampered", "whole": "AI-generated", "overall": "Fake"},
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _short(sample_id: str) -> str:
    if sample_id.startswith("autosplice__"):
        return "AS39436_1"
    if "eb_gen_004_cat__edited" in sample_id:
        return "EB004 edited"
    if "eb_gen_006_cat__original" in sample_id:
        return "EB006 original"
    return sample_id


def _turns(trace: dict) -> list[dict]:
    return trace.get("conversations") or []


def _final_text(trace: dict) -> str:
    for turn in reversed(_turns(trace)):
        if turn.get("from") == "gpt":
            return str(turn.get("value") or "")
    return ""


def _cited_ids(trace: dict) -> list[str]:
    return sorted(set(re.findall(r"E-[0-9a-fA-F]{6,}", _final_text(trace))))


def _check_rows(trace: dict) -> list[dict]:
    checks = (trace.get("metadata") or {}).get("last_check_checks") or []
    rows = []
    for item in checks:
        if not isinstance(item, dict):
            continue
        rows.append({
            "kind": item.get("kind"),
            "before": item.get("candidate_verdict"),
            "after_check": item.get("after_check"),
            "called_tool": item.get("called_tool"),
            "called_expert": item.get("called_expert"),
            "issues": item.get("issues") or [],
            "candidate_ids": item.get("candidate_ids") or [],
            "policy_reasons": item.get("policy_reasons") or [],
            "uncertain_dimensions": item.get("uncertain_dimensions") or [],
        })
    return rows


def _final_bboxes(trace: dict) -> list[list[int]]:
    verdict = trace.get("final_verdict") or {}
    boxes = []
    for region in verdict.get("suspicious_regions") or []:
        if not isinstance(region, dict):
            continue
        bbox = region.get("bbox")
        if isinstance(bbox, list) and len(bbox) == 4:
            boxes.append([int(round(float(v))) for v in bbox])
    return boxes


def _bbox_iou(image_path: Path, mask_path: Path | None,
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


def _labels(row: dict) -> str:
    return (f"{row.get('whole_image_generation')}/"
            f"{row.get('local_manipulation')}/{row.get('verdict')}")


def _previous_trace_order(sample_id: str) -> list[str]:
    cases = _load(ROOT / "sft_data/candidate_decision_replay_20261203/cases.json")
    case = next(item for item in cases["cases"]
                if item["sample_id"] == sample_id)
    trace = _load(ROOT / case["trace"])
    return [token.get("call_id") or token.get("source")
            for token in trace.get("evidence_chain") or []]


def _diagnosis(record: dict, previous: dict, trace: dict,
               checks: list[dict]) -> list[str]:
    notes = []
    order = record.get("executed_order") or []
    prev_order = _previous_trace_order(record["sample_id"])
    prev_p = previous.get("parsed") or {}
    new_p = trace.get("final_verdict") or {}
    labels_same = _labels(prev_p) == _labels(new_p)
    prev_boxes = [region.get("bbox") for region in
                  (prev_p.get("suspicious_regions") or [])
                  if isinstance(region, dict)]
    new_boxes = _final_bboxes(trace)
    boxes_same = prev_boxes == new_boxes
    if not labels_same:
        if order == prev_order:
            notes.append("分类：证据解读/结案（调用顺序相同，标签不同）")
        else:
            notes.append("分类：工具选择 + 证据解读/结案")
    elif order != prev_order:
        notes.append("分类：工具选择（调用不同，最终标签一致）")
    else:
        notes.append("分类：无标签差异（调用与固定回放一致）")
    if order != prev_order:
        notes.append(f"工具选择不同：上一轮 {prev_order}，本轮 {order}")
    if record.get("pim_called") != ("pim" in prev_order):
        notes.append(
            f"PIM 使用不同：上一轮 {'调用' if 'pim' in prev_order else '未调用'}，"
            f"本轮 {'调用' if record.get('pim_called') else '未调用'}")
    if not labels_same:
        notes.append(f"标签不同：上一轮 {_labels(prev_p)}，本轮 {_labels(new_p)}")
    if not boxes_same:
        notes.append(f"定位框不同：上一轮 {prev_boxes}，本轮 {new_boxes}")
    if checks:
        notes.append("本轮触发复核：" + "、".join(
            str(item.get("kind")) for item in checks))
    return notes


def _tool_status_contradictions(trace: dict, text: str) -> list[str]:
    measured = [
        item.get("tool") for item in
        (((trace.get("final_verdict") or {}).get("tool_status") or {})
         .get("measured") or [])
        if isinstance(item, dict)]
    found = []
    for tool in measured:
        if not tool:
            continue
        if re.search(rf"未调用.{{0,4}}{re.escape(tool)}", text):
            found.append(tool)
        elif re.search(rf"{re.escape(tool)}.{{0,4}}未调用", text):
            found.append(tool)
    return sorted(set(found))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    records = _load(args.records)
    previous = {
        row["sample_id"]: row
        for row in _load(PREV / "replay/modified.json")}
    samples = {item["sample_id"]: item
               for item in _load(SAMPLES)["samples"]}
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for record in records:
        sample_id = record["sample_id"]
        trace = _load(ROOT / record["trace_path"])
        sample = samples[sample_id]
        prev = previous.get(sample_id, {})
        checks = _check_rows(trace)
        boxes = _final_bboxes(trace)
        box_iou = []
        for bbox in boxes:
            iou = _bbox_iou(
                ROOT / sample["path"],
                ROOT / sample["mask_path"] if sample.get("mask_path") else None,
                bbox)
            box_iou.append(iou)
        expected = EXPECTED.get(sample_id, {})
        target_notes = []
        for field, wanted in expected.items():
            if field == "bbox":
                if bool(boxes) != bool(wanted):
                    target_notes.append(
                        f"bbox {'缺失' if wanted else '不应给出'}")
                continue
            actual = (trace.get("final_verdict") or {}).get({
                "whole": "whole_image_generation",
                "local": "local_manipulation",
                "overall": "verdict",
            }[field])
            if actual != wanted:
                target_notes.append(f"{field}={actual}（期望 {wanted}）")
        rows.append({
            "sample_id": sample_id,
            "short": _short(sample_id),
            "target_met": not target_notes,
            "target_notes": target_notes,
            "truth": {
                "label": sample.get("label"),
                "whole": sample.get("whole_image_generation"),
                "local": sample.get("local_manipulation"),
            },
            "previous_replay": {
                "labels": _labels(prev.get("parsed") or {}),
                "whole": (prev.get("parsed") or {}).get(
                    "whole_image_generation"),
                "local": (prev.get("parsed") or {}).get("local_manipulation"),
                "overall": (prev.get("parsed") or {}).get("verdict"),
                "bboxes": [
                    region.get("bbox") for region in
                    (prev.get("parsed") or {}).get("suspicious_regions") or []
                    if isinstance(region, dict)],
            },
            "current": {
                "labels": _labels(trace.get("final_verdict") or {}),
                "whole": (trace.get("final_verdict") or {}).get(
                    "whole_image_generation"),
                "local": (trace.get("final_verdict") or {}).get(
                    "local_manipulation"),
                "overall": (trace.get("final_verdict") or {}).get("verdict"),
                "bboxes": boxes,
                "bbox_mask_iou": box_iou,
                "certainty": (trace.get("final_verdict") or {}).get(
                    "certainty"),
                "calls": record.get("executed_order") or [],
                "first_tool": record.get("first_tool"),
                "pim_called": record.get("pim_called"),
                "expert_calls": record.get("expert_calls"),
                "model_turns": record.get("model_turns"),
                "halting_reason": record.get("halting_reason"),
                "cited_evidence_ids": _cited_ids(trace),
                "checks": checks,
                "candidate_assessment_check": (
                    trace.get("final_verdict") or {}).get(
                        "candidate_assessment_check"),
                "report": (trace.get("final_verdict") or {}).get("report"),
                "synthesis": (trace.get("final_verdict") or {}).get(
                    "synthesis"),
                "tool_status_contradictions": _tool_status_contradictions(
                    trace, "\n".join([
                        str((trace.get("final_verdict") or {}).get(
                            "report") or ""),
                        str((trace.get("final_verdict") or {}).get(
                            "synthesis") or ""),
                        _final_text(trace)])),
                "trace_path": record["trace_path"],
            },
            "diagnosis": _diagnosis(record, prev, trace, checks),
        })
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = [
        "# 候选证据规则修正后的正式深判（3 图）",
        "",
        "## 配置",
        "",
        "- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM。",
        "- 从原图开始自主调用；FIRST LOOK=false，LAST CHECK=true，aligned_pim，共享专家缓存。",
        "- 对照：上一轮固定证据重放（`sft_data/candidate_decision_replay_20261203_round2/`）。",
        "- 掩码只用于离线核对。",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 whole/local | 上轮重放 whole/local/overall; bbox | 本轮 whole/local/overall; bbox | 实际调用 | 引用证据 ID | 复核 |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        prev = row["previous_replay"]
        cur = row["current"]
        bbox_text = "；".join(str(b) for b in cur["bboxes"]) or "无"
        prev_bbox = "；".join(str(b) for b in prev["bboxes"]) or "无"
        checks = "、".join(
            f"{item['kind']}({item.get('before')}→{item.get('after_check')})"
            for item in cur["checks"]) or "未触发"
        lines.append(
            f"| {row['short']} | {row['truth']['whole']}/"
            f"{row['truth']['local']} | {prev['labels']}; {prev_bbox} | "
            f"{cur['labels']}; {bbox_text} | "
            f"{'→'.join(cur['calls']) or '无'}（first={cur['first_tool']}, "
            f"PIM={'是' if cur['pim_called'] else '否'}） | "
            f"{', '.join(cur['cited_evidence_ids']) or '无'} | {checks} |")
    lines += ["", "## 逐图详情", ""]
    for row in rows:
        cur = row["current"]
        lines.append(f"### {row['short']}")
        target = "达成" if row["target_met"] else (
            "未达成：" + "；".join(row["target_notes"]))
        lines.append(f"- 本轮目标：{target}")
        lines.append(f"- 真值：whole={row['truth']['whole']}，"
                     f"local={row['truth']['local']}，label={row['truth']['label']}")
        lines.append(f"- 上轮固定证据重放：{row['previous_replay']['labels']}；"
                     f"bbox={row['previous_replay']['bboxes']}")
        lines.append(f"- 本轮正式深判：{cur['labels']}；bbox={cur['bboxes']}；"
                     f"certainty={cur['certainty']}")
        lines.append(f"- 实际调用：{cur['calls']}；first={cur['first_tool']}；"
                     f"PIM={'是' if cur['pim_called'] else '否'}；"
                     f"expert_calls={cur['expert_calls']}；"
                     f"model_turns={cur['model_turns']}；"
                     f"halting={cur['halting_reason']}")
        lines.append(f"- 引用证据 ID：{cur['cited_evidence_ids'] or '无'}")
        if cur["tool_status_contradictions"]:
            lines.append(
                "- 工具状态矛盾："
                + "、".join(cur["tool_status_contradictions"])
                + "（实际已测量；最终 synthesis 仍写成未调用）")
        else:
            lines.append("- 工具状态矛盾：无")
        if cur["bboxes"]:
            lines.append(f"- 离线 bbox/mask IoU：{cur['bbox_mask_iou']}")
        if cur["checks"]:
            for item in cur["checks"]:
                lines.append(
                    f"- 复核：{item['kind']}；before={item['before']}；"
                    f"after_check={item['after_check']}；"
                    f"called={item.get('called_tool') or item.get('called_expert')}；"
                    f"issues={item['issues']}；"
                    f"candidate_ids={item['candidate_ids']}；"
                    f"policy_reasons={item['policy_reasons']}")
        else:
            lines.append("- 复核：未触发")
        audit = cur.get("candidate_assessment_check")
        if audit:
            lines.append(f"- 候选术语审计：{audit.get('status')}；"
                         f"引用={audit.get('cited_ids')}；"
                         f"未评估={audit.get('unassessed_ids')}")
        else:
            lines.append("- 候选术语审计：无")
        lines.append(f"- 差异：{'；'.join(row['diagnosis'])}")
        lines.append(f"- 报告：{cur['report']}")
        lines.append("")
    lines += ["", "## 结论", ""]
    for row in rows:
        status = "达成" if row["target_met"] else (
            "未达成：" + "；".join(row["target_notes"]))
        lines.append(f"- {row['short']}：{status}。"
                     + "；".join(row["diagnosis"]))
    lines += [
        "",
        "## 说明",
        "",
        "- 本轮从原图开始，模型自主选择工具；专家真实执行。",
        "- 上轮是固定证据重放，不调用专家；两轮的调用条件不同，差异按"
        "工具选择/证据解读/结案分别记录。",
        "- 掩码只用于离线 bbox IoU，不进入模型输入。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "candidate_rule_fix_analysis/1",
        "cases": len(rows),
        "output": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
