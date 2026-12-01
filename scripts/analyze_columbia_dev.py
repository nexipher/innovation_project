#!/usr/bin/env python3
"""Offline scoring/report for the Columbia Uncompressed dev fast run."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
RUN = ROOT / "sft_data/columbia_uncompressed_20261201/fast_run"
OUT = ROOT / "sft_data/columbia_uncompressed_20261201/analysis"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _first_gpt(trace):
    return next((t.get("value") or "" for t in trace.get("conversations", [])
                 if t.get("from") == "gpt"), "")


def _planning(text):
    m = re.search(r"<planning>(.*?)</planning>", text, re.S | re.I)
    return (m.group(1) if m else text).strip()


def _bbox(text, source):
    if source == "planning":
        m = re.search(r"Suspected Region\s*:\s*(\[[^\]]+\]|none)", text, re.I)
        if not m or m.group(1).lower() == "none":
            return None
        raw = m.group(1)
    else:
        m = re.search(r"<call_(?:probe|trufor)>\s*(\[[^\]]+\])", text, re.I)
        if not m:
            return None
        raw = m.group(1)
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", raw)]
    return nums if len(nums) == 4 else None


def _mask_metrics(bbox, mask_path):
    mask = np.asarray(Image.open(ROOT / mask_path).convert("L")) > 0
    h, w = mask.shape
    if not bbox or max(bbox) > 1000 or min(bbox) < 0:
        return {"bbox": bbox, "hit": False, "center": None, "iou": None}
    ymin, xmin, ymax, xmax = bbox
    x1, x2 = round(xmin / 1000 * w), round(xmax / 1000 * w)
    y1, y2 = round(ymin / 1000 * h), round(ymax / 1000 * h)
    box = np.zeros((h, w), bool)
    box[y1:y2, x1:x2] = True
    inter = (box & mask).sum()
    union = (box | mask).sum()
    iou = float(inter / union) if union else 0.0
    center = bool(mask[min(h - 1, (y1 + y2) // 2), min(w - 1, (x1 + x2) // 2)])
    return {"bbox": bbox, "hit": bool(center or iou >= 0.10),
            "center": center, "iou": round(iou, 6)}


def _field(text, name):
    m = re.search(rf"{name}\s*:\s*(.+)", text, re.I)
    return m.group(1).strip() if m else ""


GLOBAL_SPECIFIC = {
    "columbia__canong3_canonxt_sub_04__spliced",
    "columbia__canong3_canonxt_sub_07__spliced",
}
GLOBAL_WEAK = {
    "columbia__canong3_canonxt_sub_09__spliced",
    "columbia__canong3_nikond70_sub_03__spliced",
    "columbia__canonxt_kodakdcs330_sub_04__spliced",
}
NO_CLUE = {
    "columbia__canong3_canonxt_sub_12__spliced",
    "columbia__canong3_kodakdcs330_sub_01__spliced",
    "columbia__canong3_nikond70_sub_15__spliced",
    "columbia__nikond70_canonxt_sub_04__spliced",
}


def _disposition(rec, first_tool):
    if first_tool == "trufor":
        return "local_specific"
    if rec["sample_id"] in GLOBAL_SPECIFIC:
        return "global_specific"
    if rec["sample_id"] in GLOBAL_WEAK:
        return "global_weak"
    if rec["sample_id"] in NO_CLUE:
        return "no_clue"
    return "other"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    records = _load(RUN / "records.json")
    rows = []
    for rec in records:
        trace = _load(ROOT / rec["trace_path"])
        first = _first_gpt(trace)
        planning = _planning(first)
        pb = _bbox(first, "planning")
        cb = _bbox(first, "call")
        bbox = pb if pb is not None else cb
        mask = (rec.get("mask_path") if rec["class"] == "edited" else None)
        metrics = _mask_metrics(bbox, mask) if mask else {
            "bbox": bbox, "hit": None, "center": None, "iou": None}
        anomaly = _field(planning, "Suspected Anomalies")
        region = _field(planning, "Suspected Region")
        rows.append({
            "sample_id": rec["sample_id"],
            "kind": rec["kind"],
            "class": rec["class"],
            "verdict": rec["verdict"],
            "first_tool": rec.get("first_tool"),
            "direct_local_call": rec.get("direct_local_call"),
            "disposition": _disposition(rec, rec.get("first_tool")),
            "first_region": region,
            "first_anomaly": anomaly,
            "first_bbox": bbox,
            "bbox_center_in_mask": metrics["center"],
            "bbox_mask_iou": metrics["iou"],
            "bbox_hit": metrics["hit"],
            "expert_calls": rec.get("expert_calls"),
            "executed_order": "→".join(rec.get("executed_order") or []),
            "probe_score": rec.get("probe_score"),
            "trufor_score": rec.get("trufor_score"),
            "elapsed_s": rec.get("elapsed_s"),
            "report": rec.get("report"),
            "trace_path": rec["trace_path"],
        })
    fields = list(rows[0])
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    spliced = [r for r in rows if r["kind"] == "spliced"]
    auth = [r for r in rows if r["kind"] == "authentic"]
    def fake_evidence(rs):
        out = Counter()
        for r in rs:
            if r["verdict"] != "Fake":
                continue
            order = r["executed_order"]
            if order == "probe":
                out["probe_only"] += 1
            elif order == "trufor":
                out["trufor_only"] += 1
            elif "probe" in order and "trufor" in order:
                out["both"] += 1
            else:
                out["other"] += 1
        return dict(out)
    summary = {
        "schema": "columbia_dev_analysis/1",
        "spliced": {
            "n": len(spliced),
            "local_first": sum(r["first_tool"] == "trufor" for r in spliced),
            "local_first_rate": round(sum(r["first_tool"] == "trufor" for r in spliced) / len(spliced), 3),
            "bbox_hit": sum(r["bbox_hit"] is True for r in spliced),
            "first_bbox_present": sum(r["first_bbox"] is not None for r in spliced),
            "mask_aligned": all(
                s.get("mask_stats", {}).get("width") == s["width"]
                and s.get("mask_stats", {}).get("height") == s["height"]
                for s in _load(ROOT / "sft_data/columbia_uncompressed_20261201/manifest.json")["samples"]
                if s["kind"] == "spliced"),
            "fake": sum(r["verdict"] == "Fake" for r in spliced),
            "fake_rate": round(sum(r["verdict"] == "Fake" for r in spliced) / len(spliced), 3),
            "uncertain": sum(r["verdict"] == "Uncertain" for r in spliced),
            "real": sum(r["verdict"] == "Real" for r in spliced),
            "calls": sum(int(r["expert_calls"] or 0) for r in spliced),
            "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in spliced), 1),
            "fake_evidence": fake_evidence(spliced),
            "one_call_fake": sum(r["verdict"] == "Fake" and int(r["expert_calls"] or 0) == 1
                                 for r in spliced),
            "dispositions": dict(Counter(r["disposition"] for r in spliced)),
        },
        "authentic": {
            "n": len(auth),
            "local_first": sum(r["first_tool"] == "trufor" for r in auth),
            "fake_fp": sum(r["verdict"] == "Fake" for r in auth),
            "uncertain": sum(r["verdict"] == "Uncertain" for r in auth),
            "real": sum(r["verdict"] == "Real" for r in auth),
            "calls": sum(int(r["expert_calls"] or 0) for r in auth),
            "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in auth), 1),
        },
        "total": {
            "n": len(rows),
            "calls": sum(int(r["expert_calls"] or 0) for r in rows),
            "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in rows), 1),
        },
        "rows": rows,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# Columbia Uncompressed 自动预筛开发小试",
        "",
        "15 张拼接图 + 10 张真图；当前 Base Qwen、fast、FIRST LOOK 关闭、"
        "probe+trufor；模型只看单张 q95 图，官方 mask 只离线评分。",
        "",
        "## 汇总",
        "",
        f"- 拼接图局部首调：**{summary['spliced']['local_first']}/15**（{summary['spliced']['local_first_rate']:.1%}）",
        f"- 拼接图首轮 bbox 命中 camera2 mask：**{summary['spliced']['bbox_hit']}/15**"
        f"（首轮 bbox 出现 {summary['spliced']['first_bbox_present']}/15；官方 mask 尺寸对齐 "
        f"{summary['spliced']['mask_aligned']}/15）",
        f"- 拼接图一次调用判对 Fake：**{summary['spliced']['one_call_fake']}/15**",
        f"- 拼接图检出 Fake：**{summary['spliced']['fake']}/15**（{summary['spliced']['fake_rate']:.1%}）；"
        f"Uncertain {summary['spliced']['uncertain']}、Real {summary['spliced']['real']}",
        f"- 首轮分类：局部具体疑点 {summary['spliced']['dispositions'].get('local_specific', 0)}、"
        f"具体疑点但仍先全局 {summary['spliced']['dispositions'].get('global_specific', 0)}、"
        f"弱线索但仍先全局 {summary['spliced']['dispositions'].get('global_weak', 0)}、"
        f"未指出具体疑点 {summary['spliced']['dispositions'].get('no_clue', 0)}",
        f"- 真图 Fake 误报：**{summary['authentic']['fake_fp']}/10**；Uncertain {summary['authentic']['uncertain']}；"
        f"Real {summary['authentic']['real']}/10",
        f"- 调用总数：拼接 {summary['spliced']['calls']}、真图 {summary['authentic']['calls']}；"
        f"总耗时 {summary['total']['elapsed']} s",
        f"- Fake 证据来源：{summary['spliced']['fake_evidence']}",
        "",
        "## 逐图",
        "",
        "| sample | kind | verdict | first tool | disposition | bbox hit | calls | time | evidence | 首轮疑点 |",
        "|---|---|---|---|---|---|---:|---:|---|---|",
    ]
    for r in rows:
        evidence = r["executed_order"]
        clue = r["first_anomaly"].replace("|", "/")[:80]
        lines.append(f"| `{r['sample_id']}` | {r['kind']} | {r['verdict']} | "
                     f"{r['first_tool']} | {r['disposition']} | {r['bbox_hit']} | {r['expert_calls']} | "
                     f"{r['elapsed_s']} | {evidence} | {clue} |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("spliced", "authentic", "total")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
