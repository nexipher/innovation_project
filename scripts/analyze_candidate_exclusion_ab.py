#!/usr/bin/env python3
"""Compare candidate_exclusion off (A) and on (B) on the 5-image A/B set."""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from state_machine.controller import (  # noqa: E402
    _candidate_exclusion_gap,
    _candidate_explained,
    _candidate_is_local,
    _candidate_segment_has_reference,
)

BASE = ROOT / "sft_data/candidate_exclusion_ab_20261203"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _records(path: Path):
    return {row["sample_id"]: row for row in _load(path)}


def _trace(record: dict) -> dict:
    return _load(ROOT / record["trace_path"])


def _assistant_text(trace: dict) -> str:
    turns = [turn.get("value") or ""
             for turn in trace.get("conversations") or []
             if turn.get("from") == "gpt"]
    return turns[-1] if turns else ""


def _final_text(trace: dict, record: dict) -> str:
    verdict = trace.get("final_verdict") or {}
    return "\n".join([
        _assistant_text(trace),
        str(record.get("report") or ""),
        str(record.get("synthesis") or ""),
        str(verdict.get("report") or ""),
        str(verdict.get("synthesis") or ""),
    ])


def _latest_candidates(trace: dict) -> list[dict]:
    tokens = [token for token in trace.get("evidence_chain") or []
              if isinstance(token.get("candidate_regions"), list)]
    return list((tokens[-1] if tokens else {}).get("candidate_regions") or [])


def _exclusion_checks(record: dict) -> list[dict]:
    return [row for row in (record.get("last_check_checks") or [])
            if row.get("kind") == "candidate_exclusion"]


def _snippets(text: str, candidate: dict, limit: int = 220) -> list[str]:
    found = []
    for segment in re.split(r"[。；;\n]", text or ""):
        if (_candidate_segment_has_reference(segment, candidate)
                or _candidate_explained(segment, candidate)):
            clean = " ".join(segment.split())
            if clean and clean not in found:
                found.append(clean[:limit])
    return found


def _candidate_audit(trace: dict, record: dict) -> list[dict]:
    text = _final_text(trace, record)
    out = []
    for candidate in _latest_candidates(trace):
        out.append({
            "candidate_id": candidate.get("candidate_id"),
            "bbox": candidate.get("bbox_normalized_1000"),
            "bbox_normalized_1000": candidate.get("bbox_normalized_1000"),
            "sources": candidate.get("sources"),
            "rank_score": candidate.get("rank_score"),
            "mean_response": candidate.get("mean_response"),
            "area_fraction": candidate.get("area_fraction"),
            "reliability": candidate.get("reliability"),
            "local": _candidate_is_local(candidate),
            "explained": _candidate_explained(text, candidate),
            "snippets": _snippets(text, candidate),
        })
    return out


def _candidate_mask_iou(sample: dict, candidate: dict):
    if not sample.get("mask_path"):
        return None
    bbox = candidate.get("bbox_normalized_1000")
    if not (isinstance(bbox, list) and len(bbox) == 4):
        return None
    try:
        with Image.open(ROOT / sample["path"]) as image:
            width, height = image.size
        mask = cv2.imread(str(ROOT / sample["mask_path"]),
                          cv2.IMREAD_GRAYSCALE)
        if mask is None:
            return None
        if mask.shape != (height, width):
            mask = cv2.resize(mask, (width, height),
                              interpolation=cv2.INTER_NEAREST)
        ys, xs = np.where(mask > 0)
        if not ys.size:
            return None
        truth_bbox = [int(ys.min()), int(xs.min()),
                      int(ys.max()) + 1, int(xs.max()) + 1]
        y0, x0, y1, x1 = [int(round(float(v))) for v in bbox]
        y0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        x0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        y1 = max(y0 + 1, min(height, int(round(y1 / 1000 * height))))
        x1 = max(x0 + 1, min(width, int(round(x1 / 1000 * width))))
        inter = max(0, min(y1, truth_bbox[2]) - max(y0, truth_bbox[0])) * max(
            0, min(x1, truth_bbox[3]) - max(x0, truth_bbox[1]))
        union = ((y1 - y0) * (x1 - x0)
                 + (truth_bbox[2] - truth_bbox[0])
                 * (truth_bbox[3] - truth_bbox[1]) - inter)
        return round(inter / union, 6) if union else 0.0
    except Exception:
        return None


def _mask_iou(sample: dict, regions: list[dict]):
    if not sample.get("mask_path") or not regions:
        return None, []
    try:
        with Image.open(ROOT / sample["path"]) as image:
            width, height = image.size
        mask = cv2.imread(str(ROOT / sample["mask_path"]),
                          cv2.IMREAD_GRAYSCALE)
        if mask is None:
            return None, []
        if mask.shape != (height, width):
            mask = cv2.resize(mask, (width, height),
                              interpolation=cv2.INTER_NEAREST)
        truth = mask > 0
        ys, xs = np.where(truth)
        if not ys.size:
            return None, []
        truth_bbox = [int(ys.min()), int(xs.min()),
                      int(ys.max()) + 1, int(xs.max()) + 1]
        ious = []
        for region in regions:
            bbox = region.get("bbox")
            if not (isinstance(bbox, list) and len(bbox) == 4):
                continue
            y0, x0, y1, x1 = [int(round(float(v))) for v in bbox]
            y0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
            x0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
            y1 = max(y0 + 1, min(height, int(round(y1 / 1000 * height))))
            x1 = max(x0 + 1, min(width, int(round(x1 / 1000 * width))))
            inter = max(0, min(y1, truth_bbox[2]) - max(y0, truth_bbox[0])) * max(
                0, min(x1, truth_bbox[3]) - max(x0, truth_bbox[1]))
            union = ((y1 - y0) * (x1 - x0)
                     + (truth_bbox[2] - truth_bbox[0])
                     * (truth_bbox[3] - truth_bbox[1]) - inter)
            ious.append(round(inter / union, 6) if union else 0.0)
        return (max(ious) if ious else None), ious
    except Exception:
        return None, []


def _case(sample: dict, record: dict) -> dict:
    trace = _trace(record)
    verdict = trace.get("final_verdict") or {}
    checks = _exclusion_checks(record)
    candidates = _candidate_audit(trace, record)
    for candidate in candidates:
        candidate["mask_iou"] = _candidate_mask_iou(sample, candidate)
    candidate_ious = [c["mask_iou"] for c in candidates
                      if isinstance(c.get("mask_iou"), (int, float))]
    text = _final_text(trace, record)
    gap = _candidate_exclusion_gap(text, _latest_candidates(trace))
    regions = verdict.get("suspicious_regions") or []
    iou, ious = _mask_iou(sample, regions)
    check = checks[0] if checks else None
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample["dataset"],
        "edited": bool(sample.get("edited")),
        "truth_overall": sample["label"],
        "truth_whole": sample["whole_image_generation"],
        "truth_local": sample["local_manipulation"],
        "overall": verdict.get("verdict"),
        "whole": verdict.get("whole_image_generation"),
        "local": verdict.get("local_manipulation"),
        "report": record.get("report"),
        "synthesis": record.get("synthesis"),
        "order": record.get("executed_order") or [],
        "calls": len(record.get("executed_order") or []),
        "elapsed_s": record.get("elapsed_s"),
        "triggered": bool(check),
        "trigger": check,
        "check_kinds": [row.get("kind") for row in
                        (record.get("last_check_checks") or [])],
        "after_check": (check or {}).get("after_check"),
        "called_tool": (check or {}).get("called_tool"),
        "trigger_ids": (check or {}).get("candidate_ids") or [],
        "candidates": candidates,
        "best_candidate_iou": max(candidate_ious) if candidate_ious else None,
        "posthoc_gap_ids": (gap or {}).get("candidate_ids") or [],
        "posthoc_gap": gap,
        "has_region": bool(regions),
        "best_iou": iou,
        "region_ious": ious,
        "trace_path": record.get("trace_path"),
    }


def _fmt(value):
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _mean(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return round(statistics.mean(values), 3) if values else None


def _summarise(cases: list[dict]) -> dict:
    edited = [c for c in cases if c["edited"]]
    unedited = [c for c in cases if not c["edited"]]
    return {
        "n": len(cases),
        "local_correct": sum(c["local"] == c["truth_local"] for c in cases),
        "edited_local_correct": sum(
            c["local"] == c["truth_local"] for c in edited),
        "unedited_local_correct": sum(
            c["local"] == c["truth_local"] for c in unedited),
        "unedited_false_positive": sum(
            c["local"] == "Tampered" for c in unedited),
        "local_abstain": sum(c["local"] == "Uncertain" for c in cases),
        "overall_abstain": sum(c["overall"] == "Uncertain" for c in cases),
        "triggered": sum(c["triggered"] for c in cases),
        "triggered_edited": sum(c["triggered"] for c in edited),
        "triggered_unedited": sum(c["triggered"] for c in unedited),
        "called_after_trigger": sum(
            c["triggered"] and c["after_check"] == "called" for c in cases),
        "posthoc_gap": sum(bool(c["posthoc_gap_ids"]) for c in cases),
        "mean_calls": _mean([c["calls"] for c in cases]),
        "mean_elapsed_s": _mean([c["elapsed_s"] for c in cases]),
    }


def _short(sid: str) -> str:
    if sid.startswith("autosplice__"):
        rest = sid[len("autosplice__"):].split("__")
        return f"AS {rest[0]}_{rest[1].replace('1', '1')}"
    if sid.startswith("columbia__"):
        name = sid[len("columbia__"):].split("__")[0]
        return "COL " + name.replace("canong3_", "").replace("_sub_", " sub_")
    if sid.startswith("editbench__"):
        name = sid[len("editbench__"):].split("__")[0]
        kind = "edited" if sid.endswith("__edited") else "original"
        return "EB " + name.replace("eb_gen_", "") + " " + kind
    return sid


def _join(values):
    return "→".join(values) if values else "—"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    base = args.base.resolve()
    out = (args.out or base / "comparison").resolve()
    payload = _load(base / "samples.json")
    samples = {row["sample_id"]: row for row in payload["samples"]}
    arms = {
        "A": _records(base / "A_off" / "records.json"),
        "B": _records(base / "B_on" / "records.json"),
    }
    cases = {arm: {sid: _case(samples[sid], records[sid])
                   for sid in samples if sid in records}
             for arm, records in arms.items()}
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for sid, sample in samples.items():
        a = cases["A"].get(sid) or {}
        b = cases["B"].get(sid) or {}
        rows.append({
            "sample_id": sid,
            "edited": sample.get("edited"),
            "truth_local": sample["local_manipulation"],
            "A_local": a.get("local"),
            "B_local": b.get("local"),
            "A_overall": a.get("overall"),
            "B_overall": b.get("overall"),
            "A_trigger": a.get("triggered"),
            "B_trigger": b.get("triggered"),
            "B_after_check": b.get("after_check"),
            "B_called_tool": b.get("called_tool"),
            "B_trigger_ids": ",".join(b.get("trigger_ids") or []),
            "A_checks": ",".join(a.get("check_kinds") or []),
            "B_checks": ",".join(b.get("check_kinds") or []),
            "A_posthoc_gap": ",".join(a.get("posthoc_gap_ids") or []),
            "B_posthoc_gap": ",".join(b.get("posthoc_gap_ids") or []),
            "A_order": "→".join(a.get("order") or []),
            "B_order": "→".join(b.get("order") or []),
            "A_best_iou": a.get("best_iou"),
            "B_best_iou": b.get("best_iou"),
            "A_candidate_iou": a.get("best_candidate_iou"),
            "B_candidate_iou": b.get("best_candidate_iou"),
            "A_trace": a.get("trace_path"),
            "B_trace": b.get("trace_path"),
        })

    fields = list(rows[0]) if rows else []
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    rescued = [sid for sid in samples
               if samples[sid].get("edited")
               and (cases["A"].get(sid) or {}).get("local") != "Tampered"
               and (cases["B"].get(sid) or {}).get("local") == "Tampered"]
    new_abstain = [sid for sid in samples
                   if (cases["A"].get(sid) or {}).get("local") != "Uncertain"
                   and (cases["B"].get(sid) or {}).get("local") == "Uncertain"]
    new_false_positive = [sid for sid in samples
                          if not samples[sid].get("edited")
                          and (cases["B"].get(sid) or {}).get("local") == "Tampered"
                          and (cases["A"].get(sid) or {}).get("local") != "Tampered"]
    a_expected = [sid for sid in samples
                  if (cases["A"].get(sid) or {}).get("posthoc_gap_ids")
                  and not (cases["A"].get(sid) or {}).get("triggered")]
    b_missed = [sid for sid in samples
                if (cases["B"].get(sid) or {}).get("posthoc_gap_ids")
                and not (cases["B"].get(sid) or {}).get("triggered")]
    b_triggered_not_tampered = [
        sid for sid in samples
        if (cases["B"].get(sid) or {}).get("triggered")
        and (cases["B"].get(sid) or {}).get("local") != "Tampered"]
    summary = {
        "schema": "candidate_exclusion_ab/1",
        "n": len(samples),
        "arms": {arm: _summarise(list(by_sid.values()))
                 for arm, by_sid in cases.items()},
        "rescued_edited_miss": rescued,
        "new_local_abstain": new_abstain,
        "new_unedited_false_positive": new_false_positive,
        "A_expected_but_off": a_expected,
        "B_expected_but_not_triggered": b_missed,
        "B_triggered_but_not_tampered": b_triggered_not_tampered,
        "A_missing_records": sorted(set(samples) - set(cases["A"])),
        "B_missing_records": sorted(set(samples) - set(cases["B"])),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_image.json").write_text(
        json.dumps({"samples": samples, "A": cases["A"], "B": cases["B"]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# candidate_exclusion A/B：5 图逐图对照",
        "",
        "## 配置",
        "",
        "- A：`candidate_exclusion=off`；B：`candidate_exclusion=on`。",
        "- 两组共用多区域候选、稳定 ID、LAST CHECK、同一 Base Qwen、",
        "  `probe/trufor/pim`、FIRST LOOK=false、LAST CHECK=true、aligned_pim。",
        "- 同一专家缓存；两次运行各自生成模型输出。掩码只用于离线 IoU。",
        "",
        "## 汇总",
        "",
        "| 指标 | A（关闭） | B（开启） |",
        "|---|---:|---:|",
    ]
    for key, label in [
        ("local_correct", "局部正确"),
        ("edited_local_correct", "编辑图局部正确"),
        ("unedited_local_correct", "未编辑图局部正确"),
        ("unedited_false_positive", "未编辑局部误报"),
        ("local_abstain", "局部弃权"),
        ("overall_abstain", "总体弃权"),
        ("triggered", "候选复核触发"),
        ("called_after_trigger", "触发后补测"),
        ("mean_calls", "平均调用"),
        ("mean_elapsed_s", "平均耗时(s)"),
    ]:
        lines.append(f"| {label} | {summary['arms']['A'][key]} | "
                     f"{summary['arms']['B'][key]} |")
    lines += [
        "",
        f"- 编辑漏检挽回：{', '.join(_short(x) for x in rescued) or '无'}",
        f"- 新增局部弃权：{', '.join(_short(x) for x in new_abstain) or '无'}",
        f"- 未编辑新增误报：{', '.join(_short(x) for x in new_false_positive) or '无'}",
        f"- A 组（开关关闭）本应触发：{', '.join(_short(x) for x in a_expected) or '无'}",
        f"- B 组应触发但未触发：{', '.join(_short(x) for x in b_missed) or '无'}",
        f"- B 组触发后仍非 Tampered：{', '.join(_short(x) for x in b_triggered_not_tampered) or '无'}",
        "",
        "## B 组应触发但未触发",
        "",
        "| 样本 | 真值局部 | B 局部 | B 检查 | 候选（最大 mask IoU） | B 报告摘录 |",
        "|---|---|---|---|---|---|",
    ]
    for sid in b_missed:
        case = cases["B"].get(sid) or {}
        candidates = [c for c in case.get("candidates") or []
                      if c.get("local")]
        candidate_text = ", ".join(
            f"{c['candidate_id']}({_fmt(c.get('mask_iou'))})"
            for c in candidates)
        report = " ".join(str(case.get("report") or "").split())[:180]
        lines.append(
            f"| {_short(sid)} | {case.get('truth_local')} | "
            f"{case.get('local')} | {','.join(case.get('check_kinds') or []) or '—'} | "
            f"{candidate_text or '无局部候选'} | {report or '—'} |")
    lines += [
        "",
        "## 逐图",
        "",
        "| 样本 | 真值局部 | A 局部/总体 | B 局部/总体 | A 触发 | B 触发 | B 触发后 | A/B 检查 | B 调用 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {_short(row['sample_id'])} | {row['truth_local']} | "
            f"{row['A_local']}/{row['A_overall']} | "
            f"{row['B_local']}/{row['B_overall']} | "
            f"{'是' if row['A_trigger'] else '否'} | "
            f"{'是' if row['B_trigger'] else '否'} | "
            f"{row['B_after_check'] or '—'} | "
            f"{row['A_checks'] or '—'} / {row['B_checks'] or '—'} | "
            f"{row['A_order']} / {row['B_order']} |")
    lines += ["", "## B 组触发明细", ""]
    for sid in samples:
        case = cases["B"].get(sid) or {}
        if not case.get("triggered"):
            continue
        lines.append(f"### {_short(sid)}")
        lines.append(f"- 触发候选：{', '.join(case.get('trigger_ids') or [])}")
        lines.append(f"- 触发后：{case.get('after_check')}；补测工具：{case.get('called_tool') or '—'}")
        lines.append(f"- 最终局部：{case.get('local')}；调用：{_join(case.get('order'))}")
        for candidate in case.get("candidates") or []:
            if not candidate.get("local"):
                continue
            lines.append(
                f"- {candidate['candidate_id']} bbox={candidate['bbox']} "
                f"mean={candidate['mean_response']} rel={candidate['reliability']} "
                f"mask_iou={candidate.get('mask_iou')} "
                f"explained={candidate['explained']}")
            for snippet in candidate.get("snippets") or []:
                lines.append(f"  - 摘录：{snippet}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- `A 组本应触发` 是用 A 的最终局部标签和候选所做的离线复核；A 关闭，",
        "  所以不会出现在 `last_check_checks`。",
        "- `B 应触发但未触发` 是 B 的最终局部标签仍为 Not tampered、最终文本",
        "  仍无法解释同区域候选，但审计中没有 `candidate_exclusion`。",
        "- 解释是否属于“猜测”需要结合摘录人工判断；脚本只标记是否在同一条",
        "  区域说明中同时出现候选 ID/完整 bbox 与排除依据。",
        "",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
