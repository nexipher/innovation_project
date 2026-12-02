#!/usr/bin/env python3
"""Old B vs multi-region-candidate B on the locked 24-image set."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_deep_eval24 import (  # noqa: E402
    _bbox_iou,
    _case,
    _fmt,
    _load,
    _mask,
    _records,
    _summarise,
    _trace,
)

BASE = ROOT / "sft_data/multiregion24_20261202"
HIT_IOU = 0.10
PIM_NEW_FRACTION = 0.05


def _norm_to_pixels(bbox, height: int, width: int):
    if not isinstance(bbox, list) or len(bbox) != 4:
        return None
    ymin, xmin, ymax, xmax = [int(round(float(v))) for v in bbox]
    return [
        max(0, min(height - 1, int(round(ymin / 1000 * height)))),
        max(0, min(width - 1, int(round(xmin / 1000 * width)))),
        max(1, min(height, int(round(ymax / 1000 * height)))),
        max(1, min(width, int(round(xmax / 1000 * width)))),
    ]


def _truth_bbox(sample):
    try:
        with Image.open(ROOT / sample["path"]) as image:
            width, height = image.size
    except Exception:
        return None, None
    truth = _mask((height, width), sample.get("mask_path"))
    if truth is None:
        return None, None
    ys, xs = np.where(truth)
    if not ys.size:
        return None, None
    return truth, [int(ys.min()), int(xs.min()),
                   int(ys.max()) + 1, int(xs.max()) + 1]


def _candidate_token(trace: dict):
    tokens = [token for token in trace.get("evidence_chain") or []
              if isinstance(token.get("candidate_regions"), list)]
    return tokens[-1] if tokens else None


def _assistant_text(trace: dict) -> str:
    return "\n".join(turn.get("value") or ""
                     for turn in trace.get("conversations") or []
                     if turn.get("from") == "gpt")


def _candidate_audit(trace: dict, sample: dict) -> dict:
    token = _candidate_token(trace)
    candidates = list((token or {}).get("candidate_regions") or [])
    text = _assistant_text(trace)
    cited_ids = [c.get("candidate_id") for c in candidates
                 if c.get("candidate_id")
                 and re.search(r"\b" + re.escape(str(c["candidate_id"])) + r"\b",
                               text, re.I)]
    bbox_cited = False
    for candidate in candidates:
        bbox = candidate.get("bbox_normalized_1000")
        if not isinstance(bbox, list) or len(bbox) != 4:
            continue
        want = [str(int(round(float(v)))) for v in bbox]
        if all(value in text for value in want):
            bbox_cited = True
            break
    truth, truth_bbox = _truth_bbox(sample)
    height, width = (truth.shape if truth is not None else (0, 0))
    hits = []
    for candidate in candidates:
        bbox = _norm_to_pixels(candidate.get("bbox_normalized_1000"),
                               height, width) if truth is not None else None
        iou = (_bbox_iou(bbox, truth_bbox)
               if bbox is not None and truth_bbox is not None else None)
        hits.append(iou)
    if not sample.get("edited") or truth is None:
        hits = []
    top1 = bool(hits and hits[0] is not None and hits[0] >= HIT_IOU)
    top2 = any(hit is not None and hit >= HIT_IOU for hit in hits[:2])
    top3 = any(hit is not None and hit >= HIT_IOU for hit in hits[:3])
    return {
        "candidate_delivered": token is not None,
        "candidate_count": len(candidates),
        "candidate_bboxes": [c.get("bbox_normalized_1000")
                             for c in candidates],
        "candidate_hits": hits,
        "candidate_top1_hit": top1,
        "candidate_top2_hit": top2,
        "candidate_top3_hit": top3,
        "candidate_best_iou": max([h for h in hits if h is not None],
                                  default=None),
        "candidate_miss": bool(sample.get("edited") and truth is not None
                               and not top3),
        "candidate_id_cited": bool(cited_ids),
        "candidate_cited_ids": cited_ids,
        "candidate_bbox_cited": bbox_cited,
    }


def _pim_audit(trace: dict, sample: dict) -> dict:
    pim = next((token for token in trace.get("evidence_chain") or []
                if token.get("source") == "pim_expert"), None)
    trufor = next((token for token in trace.get("evidence_chain") or []
                   if token.get("source") == "trufor_expert"), None)
    result = {
        "pim_called": pim is not None,
        "pim_bbox_1000": None,
        "trufor_bbox_1000": None,
        "pim_mask_iou": None,
        "trufor_mask_iou": None,
        "pim_new_mask_fraction": None,
        "pim_added": None,
    }
    if pim is None:
        return result
    summary = pim.get("region_summary") or {}
    pim_bbox = (pim.get("high_response_bbox_1000")
                or summary.get("pim_high_response_bbox_normalized_1000"))
    layout = (trufor or {}).get("model_image_layout") or {}
    trufor_bbox = ((layout.get("original_crop") or {})
                   .get("region_normalized_1000"))
    result["pim_bbox_1000"] = pim_bbox
    result["trufor_bbox_1000"] = trufor_bbox
    truth, truth_bbox = _truth_bbox(sample)
    if truth is None or truth_bbox is None:
        return result
    height, width = truth.shape
    pim_px = _norm_to_pixels(pim_bbox, height, width)
    tru_px = _norm_to_pixels(trufor_bbox, height, width)
    result["pim_mask_iou"] = (_bbox_iou(pim_px, truth_bbox)
                              if pim_px else None)
    result["trufor_mask_iou"] = (_bbox_iou(tru_px, truth_bbox)
                                 if tru_px else None)
    if pim_px:
        pim_mask = np.zeros_like(truth)
        pim_mask[pim_px[0]:pim_px[2], pim_px[1]:pim_px[3]] = True
        tru_mask = np.zeros_like(truth)
        if tru_px:
            tru_mask[tru_px[0]:tru_px[2], tru_px[1]:tru_px[3]] = True
        total = int(truth.sum())
        if total:
            result["pim_new_mask_fraction"] = float(
                (truth & pim_mask & ~tru_mask).sum()) / total
            result["pim_added"] = result["pim_new_mask_fraction"] >= PIM_NEW_FRACTION
    return result


def _short(sid: str) -> str:
    if sid.startswith("autosplice__"):
        rest = sid[len("autosplice__"):].split("__")
        return f"AS {rest[0]}" + (" auth" if rest[1] == "authentic" else "_" + rest[1])
    if sid.startswith("columbia__"):
        rest = sid[len("columbia__"):].split("__")
        return "COL " + rest[0].replace("canong3_", "").replace(
            "canonxt_", "").replace("nikond70_", "") + (
            " edit" if rest[1] == "spliced" else " auth")
    if sid.startswith("editbench__"):
        rest = sid[len("editbench__"):].split("__")
        return "EB " + rest[0].replace("eb_gen_", "") + (
            " orig" if rest[1] == "original" else " edit")
    return sid


def _write_report(path, rows, sums, focus):
    lines = [
        "# 旧 B vs 多区域候选 B：新 24 图",
        "",
        "## 配置",
        "",
        "- oldB：commit `489803c9` 旧 B；candidateB：独立 worktree `innovation_project_b7`。",
        "- 两臂同一 Base Qwen、三专家、cache、FIRST LOOK=false、LAST CHECK=true、aligned_pim；"
        "都从原图自主深判。",
        "- 24 图：AutoSplice/Columbia/EditBench 各 4 编辑 + 4 未编辑；"
        "AutoSplice/EditBench 同源配对，Columbia 官方无同源配对。",
        "- 候选：TruFor/PIM 已生成 map 的 `map>=0.5` 连通区域，"
        "rank = mean(response) * sqrt(area fraction)；两专家同时返回时按 mask IoU>=0.20 "
        "贪心合并，合并区并集、分数取高者，保留独有区域；只投递前 3 个。",
        "- 候选定位命中阈值：候选 bbox 与编辑 mask bbox IoU >= 0.10。",
        "",
        "## 汇总",
        "",
        "| 指标 | oldB | candidateB |",
        "|---|---:|---:|",
    ]
    for key, label in [
        ("whole_correct", "整图正确"), ("local_correct", "局部正确"),
        ("overall_correct", "总体正确"), ("local_abstain", "局部弃权"),
        ("edited_local_correct", "编辑局部正确"),
        ("unedited_local_false_positive", "未编辑局部误报"),
        ("edited_unlocalized", "编辑未定位"),
        ("edited_iou_mean_all", "编辑 IoU（全部）"),
        ("edited_iou_mean_localized", "编辑 IoU（有框）"),
        ("mean_calls", "平均调用"), ("mean_elapsed_s", "平均耗时(s)"),
        ("pim_calls", "PIM 调用"),
    ]:
        lines.append(f"| {label} | {_fmt(sums['old'].get(key))} | "
                     f"{_fmt(sums['new'].get(key))} |")
    lines += [
        "",
        f"- 候选投递：candidateB {focus['candidate_delivered']}/12 编辑图有候选列表；"
        f"编辑图 top1/top2/top3 命中 **{focus['top1']}/{focus['top2']}/{focus['top3']}**（12 张编辑图）。",
        f"- Qwen 编辑局部检出（Tampered）：candidateB {focus['qwen_local_detect']}/12；"
        f"总体 Fake：{focus['qwen_overall_fake']}/12。",
        f"- 候选已命中但 Qwen 局部仍漏检：**{focus['candidate_hit_local_miss']}** 张；"
        f"总体仍漏检：**{focus['candidate_hit_overall_miss']}** 张。",
        f"- 候选本身没覆盖编辑区（top3 全不命中）：**{focus['candidate_miss']}** 张。",
        f"- 模型引用候选编号：**{focus['candidate_id_cited']}/24** 张"
        f"（编辑图 {focus['candidate_id_cited_edited']}/12）；"
        f"引用候选 bbox 数字：{focus['candidate_bbox_cited']}/24"
        f"（编辑图 {focus['candidate_bbox_cited_edited']}/12，数字全命中为宽松审计）。",
        f"- PIM 调用：{focus['pim_calls']}；其中补出 TruFor 未覆盖编辑区："
        f"**{focus['pim_added']}** 张。",
        "",
        "## 前 3 候选命中（编辑图）",
        "",
        "| 样本 | 候选数 | c1/c2/c3 IoU | top1 | top2 | top3 | Qwen 局部 | Qwen 总体 | 引用编号/bbox | 标记 |",
        "|---|---:|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        if not row["edited"]:
            continue
        ious = "/".join(_fmt(v) for v in row["candidate_hits"][:3]) or "—"
        marks = []
        if row["candidate_top3_hit"] and row["new_local"] != "Tampered":
            marks.append("候选命中但局部漏检")
        if row["candidate_top3_hit"] and row["new_overall"] != "Fake":
            marks.append("候选命中但总体漏检")
        if row["candidate_miss"]:
            marks.append("候选未覆盖")
        lines.append(
            f"| {_short(row['sample_id'])} | {row['candidate_count']} | "
            f"{ious} | {'是' if row['candidate_top1_hit'] else '否'} | "
            f"{'是' if row['candidate_top2_hit'] else '否'} | "
            f"{'是' if row['candidate_top3_hit'] else '否'} | "
            f"{row['new_local']} | {row['new_overall']} | "
            f"{'是' if row['candidate_id_cited'] else '否'}/"
            f"{'是' if row['candidate_bbox_cited'] else '否'} | "
            f"{'；'.join(marks) or '—'} |")
    lines += [
        "",
        "## 逐图（全部 24）",
        "",
        "| 样本 | 真值（整/局） | oldB（总/整/局） | candidateB（总/整/局） | "
        "候选 top1/2/3 | 候选 IoU c1/c2/c3 | PIM 补区 | 旧/新调用 | 旧/新耗时(s) |",
        "|---|---|---|---|---|---|---|---:|---:|",
    ]
    for row in rows:
        ious = "/".join(_fmt(v) for v in row["candidate_hits"][:3]) or "—"
        pim = "—"
        if row["pim_called"]:
            pim = ("是" if row["pim_added"] else "否")
            if row["pim_new_mask_fraction"] is not None:
                pim += f"({row['pim_new_mask_fraction']:.3f})"
        lines.append(
            f"| {_short(row['sample_id'])} | {row['truth_whole']}/{row['truth_local']} | "
            f"{row['old_overall']}/{row['old_whole']}/{row['old_local']} | "
            f"{row['new_overall']}/{row['new_whole']}/{row['new_local']} | "
            f"{'是' if row['candidate_top1_hit'] else '否'}/"
            f"{'是' if row['candidate_top2_hit'] else '否'}/"
            f"{'是' if row['candidate_top3_hit'] else '否'} | {ious} | {pim} | "
            f"{'→'.join(row['old_order'])} / {'→'.join(row['new_order'])} | "
            f"{row['old_elapsed_s']}/{row['new_elapsed_s']} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=BASE / "samples.json")
    parser.add_argument("--out", type=Path, default=BASE / "comparison")
    args = parser.parse_args()
    payload = _load(args.samples)
    samples = {row["sample_id"]: row for row in payload["samples"]}
    old_records = _records(BASE / "oldB/records.json")
    new_records = _records(BASE / "candidateB/records.json")
    rows = []
    old_cases = []
    new_cases = []
    for sid, sample in samples.items():
        if sid not in old_records or sid not in new_records:
            continue
        old = _case(sample, old_records[sid])
        new = _case(sample, new_records[sid])
        old_cases.append(old)
        new_cases.append(new)
        new.update(_candidate_audit(_trace(new_records[sid]), sample))
        new.update(_pim_audit(_trace(new_records[sid]), sample))
        row = {
            "sample_id": sid,
            "dataset": sample["dataset"],
            "pair_id": sample.get("pair_id"),
            "edited": bool(sample.get("edited")),
            "truth_whole": sample["whole_image_generation"],
            "truth_local": sample["local_manipulation"],
            "truth_overall": sample["label"],
            "old_whole": old["whole"], "old_local": old["local"],
            "old_overall": old["overall"],
            "old_order": old["order"], "old_calls": old["calls"],
            "old_elapsed_s": old["elapsed_s"],
            "old_iou": old["localization_iou"],
            "new_whole": new["whole"], "new_local": new["local"],
            "new_overall": new["overall"],
            "new_order": new["order"], "new_calls": new["calls"],
            "new_elapsed_s": new["elapsed_s"],
            "new_iou": new["localization_iou"],
            "new_bbox": (new["localization_regions"] or [{}])[0].get("bbox")
            if new["localization_regions"] else None,
        }
        row.update({key: new[key] for key in (
            "candidate_delivered", "candidate_count", "candidate_bboxes",
            "candidate_hits", "candidate_top1_hit", "candidate_top2_hit",
            "candidate_top3_hit", "candidate_best_iou", "candidate_miss",
            "candidate_id_cited", "candidate_cited_ids", "candidate_bbox_cited",
            "pim_called", "pim_bbox_1000", "trufor_bbox_1000",
            "pim_mask_iou", "trufor_mask_iou", "pim_new_mask_fraction",
            "pim_added")})
        row["qwen_local_miss"] = bool(row["edited"] and row["new_local"] != "Tampered")
        row["qwen_overall_miss"] = bool(row["edited"] and row["new_overall"] != "Fake")
        row["candidate_hit_local_miss"] = bool(
            row["candidate_top3_hit"] and row["qwen_local_miss"])
        row["candidate_hit_overall_miss"] = bool(
            row["candidate_top3_hit"] and row["qwen_overall_miss"])
        rows.append(row)
    sums = {"old": _summarise(old_cases), "new": _summarise(new_cases)}
    edited = [r for r in rows if r["edited"]]
    focus = {
        "candidate_delivered": sum(r["candidate_delivered"] for r in edited),
        "top1": sum(r["candidate_top1_hit"] for r in edited),
        "top2": sum(r["candidate_top2_hit"] for r in edited),
        "top3": sum(r["candidate_top3_hit"] for r in edited),
        "candidate_miss": sum(r["candidate_miss"] for r in edited),
        "candidate_id_cited": sum(r["candidate_id_cited"] for r in rows),
        "candidate_id_cited_edited": sum(
            r["candidate_id_cited"] for r in edited),
        "candidate_bbox_cited": sum(r["candidate_bbox_cited"] for r in rows),
        "candidate_bbox_cited_edited": sum(
            r["candidate_bbox_cited"] for r in edited),
        "qwen_local_detect": sum(r["new_local"] == "Tampered" for r in edited),
        "qwen_overall_fake": sum(r["new_overall"] == "Fake" for r in edited),
        "candidate_hit_local_miss": sum(r["candidate_hit_local_miss"] for r in edited),
        "candidate_hit_overall_miss": sum(r["candidate_hit_overall_miss"] for r in edited),
        "pim_calls": sum(r["pim_called"] for r in rows),
        "pim_added": sum(bool(r["pim_added"]) for r in edited),
    }
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fields = ["sample_id", "dataset", "pair_id", "edited", "truth_whole",
              "truth_local", "truth_overall", "old_whole", "old_local",
              "old_overall", "old_order", "old_calls", "old_elapsed_s",
              "old_iou", "new_whole", "new_local", "new_overall", "new_order",
              "new_calls", "new_elapsed_s", "new_iou", "new_bbox",
              "candidate_delivered", "candidate_count", "candidate_bboxes",
              "candidate_hits", "candidate_top1_hit", "candidate_top2_hit",
              "candidate_top3_hit", "candidate_best_iou", "candidate_miss",
              "qwen_local_miss", "qwen_overall_miss",
              "candidate_hit_local_miss", "candidate_hit_overall_miss",
              "pim_called", "pim_bbox_1000", "trufor_bbox_1000",
              "pim_mask_iou", "trufor_mask_iou", "pim_new_mask_fraction",
              "pim_added"]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: ("|".join(str(v) for v in row[key])
                      if key in ("old_order", "new_order", "candidate_bboxes",
                                 "candidate_hits", "candidate_cited_ids")
                      else row[key])
                for key in fields
            })
    (out / "summary.json").write_text(json.dumps({
        "schema": "b7_multi_region/1",
        "samples": payload,
        "old": sums["old"],
        "new": sums["new"],
        "focus": focus,
        "rows": rows,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_report(out / "report.md", rows, sums, focus)
    print(json.dumps({"old": sums["old"], "new": sums["new"],
                      "focus": focus}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
