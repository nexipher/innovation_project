#!/usr/bin/env python3
"""Compare the e517167e and modified fixed-evidence conclusion replays."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from replay_candidate_decision import _candidate_package  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _candidate_assessment_audit,
    _candidate_is_local,
)

BASE = ROOT / "sft_data/candidate_decision_replay_20261203"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _records(path: Path):
    return {row["sample_id"]: row for row in _load(path)}


def _short(sid: str) -> str:
    if sid.startswith("autosplice__"):
        return "AS39436_1"
    if "eb_gen_004_cat__edited" in sid:
        return "EB004 edited"
    if "eb_gen_006_cat__original" in sid:
        return "EB006 original"
    return sid


def _candidate_iou(sample: dict, candidate: dict, image_path: str):
    mask_path = sample.get("mask_path")
    if not mask_path:
        return None
    bbox = candidate.get("bbox_normalized_1000")
    if not (isinstance(bbox, list) and len(bbox) == 4):
        return None
    try:
        with Image.open(ROOT / image_path) as image:
            width, height = image.size
        mask = cv2.imread(str(ROOT / mask_path), cv2.IMREAD_GRAYSCALE)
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
        y0, x0, y1, x1 = [int(round(float(v))) for v in bbox]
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


def _contradiction(record: dict) -> list[str]:
    measured = [item["tool"] for item in
                (record.get("status") or {}).get("measured") or []]
    text = "\n".join([
        str(record.get("raw") or ""),
        str((record.get("parsed") or {}).get("report") or ""),
        str((record.get("parsed") or {}).get("synthesis") or ""),
    ])
    found = []
    for tool in measured:
        escaped = re.escape(tool)
        if re.search(
                rf"(?i)\b{escaped}\b\s*(?:工具)?\s*(?:未调用|未使用|未测量|未执行)"
                rf"|(?:未调用|未使用|未测量|未执行)\s*(?:工具)?\s*\b{escaped}\b",
                text):
            found.append(tool)
    return found


def _case(sample: dict, trace: dict, baseline: dict, modified: dict,
          stored: dict) -> dict:
    package = _candidate_package(trace)
    raw = str(modified.get("raw") or "")
    assessment = _candidate_assessment_audit(raw, package)
    b = baseline.get("parsed") or {}
    m = modified.get("parsed") or {}
    stored_v = stored or {}
    return {
        "sample_id": sample["sample_id"],
        "truth_local": sample.get("local_manipulation"),
        "truth_overall": sample.get("label"),
        "stored_e517": {
            "overall": stored_v.get("verdict"),
            "whole": stored_v.get("whole_image_generation"),
            "local": stored_v.get("local_manipulation"),
            "report": stored_v.get("report"),
            "synthesis": stored_v.get("synthesis"),
        },
        "baseline_replay": {
            "overall": b.get("verdict"),
            "whole": b.get("whole_image_generation"),
            "local": b.get("local_manipulation"),
            "report": b.get("report"),
            "synthesis": b.get("synthesis"),
            "calls": baseline.get("calls_written"),
        },
        "modified_replay": {
            "overall": m.get("verdict"),
            "whole": m.get("whole_image_generation"),
            "local": m.get("local_manipulation"),
            "report": m.get("report"),
            "synthesis": m.get("synthesis"),
            "calls": modified.get("calls_written"),
            "tool_status": m.get("tool_status"),
            "tool_status_corrections": m.get("tool_status_corrections"),
        },
        "candidate_assessment": assessment,
        "candidates": [
            {
                "candidate_id": item.get("candidate_id"),
                "bbox": item.get("bbox_normalized_1000"),
                "sources": item.get("sources"),
                "mask_iou": _candidate_iou(sample, item, trace["image_path"]),
                "per_source": item.get("per_source"),
                "overlap": item.get("overlap"),
            }
            for item in package
        ],
        "tool_status_contradictions": _contradiction(modified),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--replay", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    base = args.base.resolve()
    replay = (args.replay or base / "replay").resolve()
    out = (args.out or base / "comparison").resolve()
    out.mkdir(parents=True, exist_ok=True)
    cases = _load(base / "cases.json")["cases"]
    baseline = _records(replay / "baseline.json")
    modified = _records(replay / "modified.json")
    rows = []
    for case in cases:
        trace = _load(ROOT / case["trace"])
        rows.append(_case(
            case, trace, baseline[case["sample_id"]],
            modified[case["sample_id"]], trace.get("final_verdict") or {}))
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 固定证据结案重放：e517167e vs 修改版",
        "",
        "## 配置",
        "",
        "- 固定三张图的专家测量/图像；不调用专家；只重放最后一次结案。",
        "- 基线：e517167e 的 system prompt + 旧候选包。",
        "- 修改版：per_source/overlap 候选包 + 候选证据决策规则 + 控制器工具状态。",
        "- 掩码只用于离线候选/定位核对。",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值局部 | e517167e 局部/总体 | 基线重放 局部/总体 | 修改版 局部/总体 | 修改版工具状态矛盾 |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        st = row["stored_e517"]
        ba = row["baseline_replay"]
        mo = row["modified_replay"]
        lines.append(
            f"| {_short(row['sample_id'])} | {row['truth_local']} | "
            f"{st['local']}/{st['overall']} | "
            f"{ba['local']}/{ba['overall']} | "
            f"{mo['local']}/{mo['overall']} | "
            f"{', '.join(row['tool_status_contradictions']) or '无'} |")
    lines += ["", "## 候选评估", ""]
    for row in rows:
        lines.append(f"### {_short(row['sample_id'])}")
        assess = row["candidate_assessment"]
        lines.append(
            f"- 评估状态：{assess['status']}；引用 {assess['cited_ids']}；"
            f"未评估 {assess['unassessed_ids']}")
        for candidate in row["candidates"]:
            if not candidate["sources"]:
                continue
            lines.append(
                f"- {candidate['candidate_id']} bbox={candidate['bbox']} "
                f"sources={candidate['sources']} mask_iou={candidate['mask_iou']}")
            for source, stats in (candidate.get("per_source") or {}).items():
                lines.append(
                    f"  - {source}: bbox={stats.get('bbox_normalized_1000')} "
                    f"mean={stats.get('mean_response')} "
                    f"rel={stats.get('reliability')}")
            if candidate.get("overlap"):
                ov = candidate["overlap"]
                lines.append(
                    f"  - overlap: bbox={ov.get('bbox_normalized_1000')} "
                    f"area={ov.get('area_fraction')} iou={ov.get('mask_iou')} "
                    f"trufor_rel={ov.get('trufor_reliability_mean')}")
        lines.append(f"- 基线原始输出：{row['baseline_replay']['report']}")
        lines.append(f"- 修改版原始输出：{row['modified_replay']['report']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- 重放只改变结案输入/提示，不重新执行专家；图像和工具返回来自固定 trace。",
        "- 工具状态由控制器记录生成；修改版报告前缀为控制器状态。",
        "",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "schema": "candidate_decision_replay_analysis/1",
        "cases": len(rows),
        "output": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
