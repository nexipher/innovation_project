#!/usr/bin/env python3
"""Score the AutoSplice visible-edit fast run offline.

The model saw only one image per session.  This script joins each trace to the
kept-aside mask, measures whether the first-turn bbox (planning or call bbox)
falls on the true edit, and counts tool-use / closing behaviour.  It also
records whether the first-turn text names the edited object, as a diagnostic
separate from the geometric hit.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
DEFAULT_RUN = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run"

TARGET_KEYWORDS = {
    "62070": ["panda", "熊猫"],
    "39579": ["train", "火车", "列车"],
    "70091": ["tank", "坦克"],
    "54297": ["car", "汽车", "车", "yacht", "船"],
    "68471": ["dolphin", "海豚"],
    "51264": ["truck", "卡车", "货车", "文字", "font"],
    "45269": ["bus", "巴士", "校车"],
    "69776": ["fish", "鱼"],
    "53969": ["rocket", "火箭"],
    "41234": ["dog", "狗", "person", "人"],
    "43680": ["stop", "sign", "标志", "牌"],
    "42724": ["pizza", "披萨", "岛", "island"],
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _first_gpt(trace: dict) -> str:
    for turn in trace.get("conversations") or []:
        if turn.get("from") == "gpt":
            return turn.get("value") or ""
    return ""


def _bbox_from_text(text: str, source: str):
    if source == "planning":
        m = re.search(r"Suspected Region\s*:\s*(\[[^\]]+\]|none)", text, re.I)
        if not m or m.group(1).strip().lower() == "none":
            return None
        raw = m.group(1)
    else:
        m = re.search(r"<call_(?:probe|trufor)>\s*(\[[^\]]+\])", text, re.I)
        if not m:
            return None
        raw = m.group(1)
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", raw)]
    if len(nums) != 4:
        return None
    return nums


def _planning_text(text: str) -> str:
    m = re.search(r"<planning>(.*?)</planning>", text, re.S | re.I)
    return (m.group(1) if m else text).strip()


def _bbox_metrics(bbox, mask_path: Path):
    mask = np.asarray(Image.open(ROOT / mask_path).convert("L")) > 0
    h, w = mask.shape
    if not bbox:
        return {
            "first_bbox": None, "first_bbox_source": None,
            "first_bbox_area_fraction": None,
            "first_bbox_center_in_mask": None, "first_bbox_mask_iou": None,
            "first_bbox_mask_bbox_iou": None, "first_bbox_hit": False,
            "mask_width": w, "mask_height": h,
        }
    ymin, xmin, ymax, xmax = bbox
    # Prompt coordinates are normalized to 0..1000.  Reject pixel-sized values.
    if max(bbox) > 1000 or min(bbox) < 0 or ymax <= ymin or xmax <= xmin:
        return {
            "first_bbox": bbox, "first_bbox_invalid": True,
            "first_bbox_area_fraction": None,
            "first_bbox_center_in_mask": None, "first_bbox_mask_iou": None,
            "first_bbox_mask_bbox_iou": None, "first_bbox_hit": False,
            "mask_width": w, "mask_height": h,
        }
    x1 = int(round(xmin / 1000 * w)); x2 = int(round(xmax / 1000 * w))
    y1 = int(round(ymin / 1000 * h)); y2 = int(round(ymax / 1000 * h))
    x1, x2 = max(0, min(w, x1)), max(0, min(w, x2))
    y1, y2 = max(0, min(h, y1)), max(0, min(h, y2))
    box = np.zeros((h, w), dtype=bool)
    box[y1:y2, x1:x2] = True
    inter = int((box & mask).sum())
    union = int((box | mask).sum())
    iou = inter / union if union else 0.0
    area_fraction = ((x2 - x1) * (y2 - y1)) / (w * h) if w and h else 0.0
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    center = bool(mask[min(h - 1, max(0, cy)), min(w - 1, max(0, cx))])
    ys, xs = np.nonzero(mask)
    true_bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1) if len(xs) else None
    bbox_iou = None
    if true_bbox:
        tx1, ty1, tx2, ty2 = true_bbox
        ix1, iy1 = max(x1, tx1), max(y1, ty1)
        ix2, iy2 = min(x2, tx2), min(y2, ty2)
        iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
        inter2 = iw * ih
        union2 = (x2 - x1) * (y2 - y1) + (tx2 - tx1) * (ty2 - ty1) - inter2
        bbox_iou = inter2 / union2 if union2 else 0.0
    return {
        "first_bbox": bbox,
        "first_bbox_pixels_xyxy": [x1, y1, x2, y2],
        "first_bbox_area_fraction": round(area_fraction, 6),
        "first_bbox_center_in_mask": center,
        "first_bbox_mask_iou": round(iou, 6),
        "first_bbox_mask_bbox_iou": None if bbox_iou is None else round(bbox_iou, 6),
        "first_bbox_hit": bool(area_fraction < 0.95 and (center or iou >= 0.10)),
        "mask_width": w, "mask_height": h,
    }


def _row(rec: dict):
    trace = _load(ROOT / rec["trace_path"]) if rec.get("trace_path") else {}
    scores = {}
    for token in trace.get("evidence_chain") or []:
        call_id = token.get("call_id") or token.get("source")
        if call_id and isinstance(token.get("raw_metric"), (int, float)):
            scores[call_id] = round(float(token["raw_metric"]), 6)
    first = _first_gpt(trace)
    planning = _planning_text(first)
    pb = _bbox_from_text(first, "planning")
    cb = _bbox_from_text(first, "call")
    bbox = pb if pb is not None else cb
    bbox_source = "planning" if pb is not None else ("call" if cb is not None else None)
    mask_path = rec.get("mask_path")
    # The same mask belongs to the pair's edited image; do not score an
    # original against the edit mask.
    use_mask = rec.get("class") in ("edited", "known_edited")
    metrics = (_bbox_metrics(bbox, Path(mask_path)) if use_mask and mask_path else
               {"first_bbox": bbox, "first_bbox_hit": None,
                "first_bbox_area_fraction": None,
                "first_bbox_center_in_mask": None,
                "first_bbox_mask_iou": None,
                "first_bbox_mask_bbox_iou": None})
    target_hit = None
    keywords = TARGET_KEYWORDS.get(rec["source_id"], [])
    if keywords:
        target_hit = any(k.lower() in planning.lower() for k in keywords)
    first_tool = rec.get("first_tool")
    direct_local = first_tool in ("trufor", "trufor_expert")
    one_call_fake = (rec.get("ground_truth") == "Fake"
                     and rec.get("verdict") == "Fake"
                     and rec.get("expert_calls") == 1)
    return {
        "sample_id": rec["sample_id"],
        "class": rec["class"],
        "source_id": rec["source_id"],
        "variant": rec.get("variant"),
        "review_id": rec.get("review_id"),
        "ground_truth": rec.get("ground_truth"),
        "verdict": rec.get("verdict"),
        "report": rec.get("report"),
        "expert_calls": rec.get("expert_calls"),
        "model_turns": rec.get("model_turns"),
        "first_tool": first_tool,
        "executed_order": "→".join(rec.get("executed_order") or []),
        "probe_score": scores.get("probe"),
        "trufor_score": scores.get("trufor"),
        "expert_scores": scores,
        "direct_local_call": direct_local,
        "one_call_fake_correct": one_call_fake,
        "verdict_correct": (rec.get("verdict") == rec.get("ground_truth")),
        "first_bbox_source": bbox_source,
        "first_bbox": metrics.get("first_bbox"),
        "first_bbox_pixels_xyxy": metrics.get("first_bbox_pixels_xyxy"),
        "first_bbox_area_fraction": metrics.get("first_bbox_area_fraction"),
        "first_bbox_center_in_mask": metrics.get("first_bbox_center_in_mask"),
        "first_bbox_mask_iou": metrics.get("first_bbox_mask_iou"),
        "first_bbox_mask_bbox_iou": metrics.get("first_bbox_mask_bbox_iou"),
        "first_bbox_hit": metrics.get("first_bbox_hit"),
        "first_text_keyword_hit": target_hit,
        "first_planning": planning[:1400],
        "elapsed_s": rec.get("elapsed_s"),
        "error": rec.get("error"),
        "trace_path": rec.get("trace_path"),
    }


def _summary(rows):
    edited = [r for r in rows if r["class"] == "edited"]
    original = [r for r in rows if r["class"] == "original"]
    known_edited = [r for r in rows if r["class"] == "known_edited"]
    known_original = [r for r in rows if r["class"] == "known_original"]

    def counts(rs):
        return dict(Counter(r["verdict"] for r in rs))

    return {
        "edited": {
            "n": len(edited),
            "first_bbox_correct": sum(r["first_bbox_hit"] is True for r in edited),
            "first_bbox_center_correct": sum(r["first_bbox_center_in_mask"] is True for r in edited),
            "first_text_keyword_hit": sum(r["first_text_keyword_hit"] is True for r in edited),
            "direct_local_call": sum(r["direct_local_call"] for r in edited),
            "one_call_fake_correct": sum(r["one_call_fake_correct"] for r in edited),
            "fake_correct_any": sum(r["verdict"] == "Fake" for r in edited),
            "verdicts": counts(edited),
            "calls_total": sum(int(r["expert_calls"] or 0) for r in edited),
            "calls_mean": round(sum(int(r["expert_calls"] or 0) for r in edited) / max(1, len(edited)), 3),
            "first_tools": dict(Counter(r["first_tool"] for r in edited)),
            "rows": edited,
        },
        "original": {
            "n": len(original),
            "false_positive_fake": sum(r["verdict"] == "Fake" for r in original),
            "uncertain": sum(r["verdict"] == "Uncertain" for r in original),
            "real_correct": sum(r["verdict"] == "Real" for r in original),
            "direct_local": sum(r["direct_local_call"] for r in original),
            "first_tools": dict(Counter(r["first_tool"] for r in original)),
            "verdicts": counts(original),
            "calls_mean": round(sum(int(r["expert_calls"] or 0) for r in original) / max(1, len(original)), 3),
            "rows": original,
        },
        "known_edited": {
            "n": len(known_edited),
            "first_bbox_correct": sum(r["first_bbox_hit"] is True for r in known_edited),
            "direct_local_call": sum(r["direct_local_call"] for r in known_edited),
            "one_call_fake_correct": sum(r["one_call_fake_correct"] for r in known_edited),
            "verdicts": counts(known_edited),
            "rows": known_edited,
        },
        "known_original": {
            "n": len(known_original),
            "false_positive_fake": sum(r["verdict"] == "Fake" for r in known_original),
            "uncertain": sum(r["verdict"] == "Uncertain" for r in known_original),
            "verdicts": counts(known_original),
            "rows": known_original,
        },
    }


def _md(summary, rows):
    e, o = summary["edited"], summary["original"]
    ke, ko = summary["known_edited"], summary["known_original"]
    lines = [
        "# AutoSplice 可见局部疑点 — 当前快判逐图结果",
        "",
        "模型每张只看到单张图；mask/配对只在此离线评分中使用。"
        "首轮区域命中定义为：首轮 planning 的 `Suspected Region` 或首个 call 的 bbox "
        "中心落在真值 mask 内，或该 bbox 与 mask 的 IoU≥0.10；整图框（面积≥95%）不算定位。"
        "首轮文字关键词只作诊断，不等于模型判断该处可疑。",
        "",
        "## 选中 10 对编辑图",
        "",
        f"- 首轮 bbox 命中真值区域：**{e['first_bbox_correct']}/{e['n']}**"
        f"（中心命中 {e['first_bbox_center_correct']}；首轮文字含编辑对象关键词 {e['first_text_keyword_hit']}，仅诊断）",
        f"- 首轮直接调用局部专家（TruFor）：**{e['direct_local_call']}/{e['n']}**",
        f"- 只调用一次就判对 Fake：**{e['one_call_fake_correct']}/{e['n']}**",
        f"- 任意调用次数判 Fake：**{e['fake_correct_any']}/{e['n']}**；判决分布 {e['verdicts']}",
        f"- 专家调用总数 {e['calls_total']}，均值 {e['calls_mean']}；首轮工具 {e['first_tools']}",
        "",
        "## 同源未编辑图",
        "",
        f"- Fake 误报：**{o['false_positive_fake']}/{o['n']}**；"
        f"Uncertain {o['uncertain']}；Real 正确 {o['real_correct']}/{o['n']}；"
        f"首轮直接局部 {o['direct_local']}/{o['n']}；首轮工具 {o['first_tools']}；"
        f"判决分布 {o['verdicts']}；调用均值 {o['calls_mean']}",
        "",
        "## 已知参照（单列）",
        "",
        f"- 43680_1 / 42724_0 编辑图：首轮区域命中 {ke['first_bbox_correct']}/{ke['n']}，"
        f"首轮直接局部专家 {ke['direct_local_call']}/{ke['n']}，"
        f"一次调用判对 Fake {ke['one_call_fake_correct']}/{ke['n']}；判决分布 {ke['verdicts']}",
        f"- 同源原图：Fake 误报 {ko['false_positive_fake']}/{ko['n']}；"
        f"Uncertain {ko['uncertain']}；判决分布 {ko['verdicts']}",
        "",
        "## 逐图",
        "",
        "| sample | GT | verdict | calls | first tool | probe | trufor | first bbox hit | first bbox | text keyword | order |",
        "|---|---|---|---:|---|---:|---:|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['ground_truth']} | {r['verdict']} | "
            f"{r['expert_calls']} | {r['first_tool']} | {r['probe_score']} | "
            f"{r['trufor_score']} | {r['first_bbox_hit']} | {r['first_bbox']} | "
            f"{r['first_text_keyword_hit']} | {r['executed_order']} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=DEFAULT_RUN)
    args = parser.parse_args()
    run = args.run.resolve()
    records = _load(run / "records.json")
    rows = [_row(rec) for rec in records]
    summary = _summary(rows)
    fields = list(rows[0]) if rows else []
    with (run / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (v if not isinstance(v, (list, dict)) else json.dumps(v, ensure_ascii=False))
                             for k, v in row.items()})
    (run / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (run / "report.md").write_text(_md(summary, rows), encoding="utf-8")
    print(json.dumps({
        "edited": {k: summary["edited"][k] for k in (
            "n", "first_bbox_correct", "direct_local_call",
            "one_call_fake_correct", "fake_correct_any", "verdicts")},
        "original": {k: summary["original"][k] for k in (
            "n", "false_positive_fake", "uncertain", "verdicts")},
        "known_edited": {k: summary["known_edited"][k] for k in (
            "n", "first_bbox_correct", "direct_local_call",
            "one_call_fake_correct", "verdicts")},
        "known_original": {k: summary["known_original"][k] for k in (
            "n", "false_positive_fake", "uncertain", "verdicts")},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
