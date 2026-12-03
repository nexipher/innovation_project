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

from replay_candidate_decision import (  # noqa: E402
    _candidate_package,
    _enriched_tokens,
)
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
          stored: dict, stored_c7d6: dict) -> dict:
    package = _candidate_package(trace)
    raw = str(modified.get("raw") or "")
    assessment = _candidate_assessment_audit(raw, package)
    timeline = []
    for source, token in _enriched_tokens(trace).items():
        timeline.append({
            "source": source,
            "candidate_ids": [
                item.get("candidate_id")
                for item in token.get("candidate_regions") or []],
            "sources": [
                item.get("sources")
                for item in token.get("candidate_regions") or []],
            "has_overlap": [
                bool(item.get("overlap"))
                for item in token.get("candidate_regions") or []],
            "evidence_id": token.get("evidence_id"),
        })
    cited_evidence_ids = sorted(set(
        re.findall(r"E-[0-9a-fA-F]{6,}", raw)))
    b = baseline.get("parsed") or {}
    m = modified.get("parsed") or {}
    stored_v = stored or {}
    c7_v = (stored_c7d6 or {}).get("parsed") or {}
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
        "stored_c7d6": {
            "overall": c7_v.get("verdict"),
            "whole": c7_v.get("whole_image_generation"),
            "local": c7_v.get("local_manipulation"),
            "report": c7_v.get("report"),
            "synthesis": c7_v.get("synthesis"),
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
            "last_check": modified.get("last_check"),
            "consistency_check": modified.get("consistency_check"),
        },
        "candidate_assessment": assessment,
        "candidate_timeline": timeline,
        "cited_evidence_ids": cited_evidence_ids,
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
    c7d6_path = base / "replay/modified.json"
    c7d6 = (_records(c7d6_path) if c7d6_path.exists() else {})
    rows = []
    for case in cases:
        trace = _load(ROOT / case["trace"])
        rows.append(_case(
            case, trace, baseline[case["sample_id"]],
            modified[case["sample_id"]], trace.get("final_verdict") or {},
            c7d6.get(case["sample_id"]) or {}))
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 固定证据结案重放：c7d6e880 vs 修改版",
        "",
        "## 配置",
        "",
        "- 固定三张图的专家测量/图像；不调用专家；只重放最后一次结案。",
        "- 两臂共用同一证据轮次和固定测量，只丢弃各自存储的最终 verdict。",
        "- 最后候选提示按各自版本的正式规则重发：基线保留 c7d6 原提示；修改版使用当前 policy。",
        "- 基线：c7d6e880 的正式 system prompt + 同一逐轮候选包。",
        "- 修改版：当前正式 system prompt（共享候选证据 policy）+ 当前候选提示 + 允许一次候选 LAST CHECK / 结案一致性复核。",
        "- 掩码只用于离线候选/定位核对。",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值局部 | B_on 存储 whole/局部/总体 | c7d6 存储 whole/局部/总体 | c7d6 prompt 重放 whole/局部/总体 | 修改版 whole/局部/总体 | LAST CHECK 前→后 | 工具状态矛盾 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        st = row["stored_e517"]
        c7 = row["stored_c7d6"]
        ba = row["baseline_replay"]
        mo = row["modified_replay"]
        check = mo.get("last_check") or {}
        consistency = mo.get("consistency_check") or {}
        check_parts = []
        for label, item in (("候选", check), ("一致性", consistency)):
            if not item:
                continue
            before = item.get("before") or {}
            after = item.get("after") or {}
            check_parts.append(
                f"{label} {before.get('whole')}/{before.get('local')}/"
                f"{before.get('overall')}→{after.get('whole')}/"
                f"{after.get('local')}/{after.get('overall')}")
        check_text = "；".join(check_parts) or "未触发"
        lines.append(
            f"| {_short(row['sample_id'])} | {row['truth_local']} | "
            f"{st['whole']}/{st['local']}/{st['overall']} | "
            f"{c7['whole']}/{c7['local']}/{c7['overall']} | "
            f"{ba['whole']}/{ba['local']}/{ba['overall']} | "
            f"{mo['whole']}/{mo['local']}/{mo['overall']} | "
            f"{check_text} | "
            f"{', '.join(row['tool_status_contradictions']) or '无'} |")
    lines += ["", "## 候选评估", ""]
    for row in rows:
        lines.append(f"### {_short(row['sample_id'])}")
        assess = row["candidate_assessment"]
        lines.append(
            f"- 评估状态：{assess['status']}；引用 {assess['cited_ids']}；"
            f"未评估 {assess['unassessed_ids']}")
        lines.append(
            "- 重放时序："
            + "；".join(
                f"{item['source']}={item['candidate_ids']}"
                f"(sources={item['sources']}, overlap={item['has_overlap']}, "
                f"evidence={item['evidence_id']})"
                for item in row["candidate_timeline"])
            or "—")
        check = row["modified_replay"].get("last_check") or {}
        if check:
            lines.append(
                "- 候选 LAST CHECK：触发 " + ", ".join(
                    f"{item['candidate_id']}={item['reason']}"
                    for item in check.get("reasons") or [])
                + f"；{check.get('before')} → {check.get('after')}")
        else:
            lines.append("- 候选 LAST CHECK：未触发")
        consistency = row["modified_replay"].get("consistency_check") or {}
        if consistency:
            lines.append(
                "- 结案一致性复核："
                f"{consistency.get('before')} → {consistency.get('after')}")
        else:
            lines.append("- 结案一致性复核：未触发")
        lines.append(
            f"- 模型引用证据 ID：{row['cited_evidence_ids'] or '无'}")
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
        lines.append(f"- c7d6 存储输出：{row['stored_c7d6']['report']}")
        lines.append(f"- c7d6 prompt 重放输出：{row['baseline_replay']['report']}")
        lines.append(f"- 修改版原始输出：{row['modified_replay']['report']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- 重放只重新生成最后一次结案，不重新执行专家；图像和工具返回来自固定 trace。",
        "- 两臂使用相同证据轮次；修改版按当前控制器重发候选提示并保留一次复核。",
        "- 工具状态由控制器记录生成；报告前缀为控制器状态。",
        "- 逐候选 `cX=支持编辑|可解释|仍存疑` 审计本轮为 partial：模型引用了 candidate_id 和证据 ID，但未逐项写出固定术语；审计只记录，不改最终标签。",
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
