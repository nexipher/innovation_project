#!/usr/bin/env python3
"""Compare the two six-pair EditBench PIM arms."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/pim_editbench6_20261201"
OUT = BASE / "comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _last(rec):
    return [{"kind": c.get("kind"), "candidate": c.get("candidate_verdict") or
             c.get("verdict"), "after": c.get("after_check"),
             "called_tool": c.get("called_tool"),
             "called_expert": c.get("called_expert")}
            for c in (rec.get("last_check_checks") or [])]


def main() -> int:
    samples = _load(BASE / "samples.json")["samples"]
    tf = {r["sample_id"]: r for r in _load(BASE / "trufor_arm/records.json")}
    pim = {r["sample_id"]: r for r in _load(BASE / "pim_arm/records.json")}
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        a, b = tf[sid], pim[sid]
        layout = (b.get("pim_layout") or {}).get("anomaly_map") or {}
        rows.append({
            **sample,
            "trufor_verdict": a["verdict"],
            "pim_verdict": b["verdict"],
            "trufor_whole": a.get("whole_image_generation"),
            "pim_whole": b.get("whole_image_generation"),
            "trufor_local": a.get("local_manipulation"),
            "pim_local": b.get("local_manipulation"),
            "trufor_order": "→".join(a.get("executed_order") or []),
            "pim_order": "→".join(b.get("executed_order") or []),
            "pim_called": b.get("pim_called"),
            "pim_high": (b.get("pim_map_stats") or {}).get("high_response_fraction"),
            "pim_peak": (b.get("pim_map_stats") or {}).get("anomaly_peak"),
            "pim_iou": b.get("pim_iou"),
            "pim_region": layout.get("region_normalized_1000"),
            "pim_region_source": layout.get("region_source"),
            "trufor_last": _last(a),
            "pim_last": _last(b),
            "trufor_report": a.get("report"),
            "pim_report": b.get("report"),
        })
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    def ok_overall(r, which):
        return r.get("verdict") == "Fake"
    called = [r for r in rows if r["pim_called"]]
    local_changed = [r for r in rows if r["trufor_local"] != r["pim_local"]]
    overall_changed = [r for r in rows if r["trufor_verdict"] != r["pim_verdict"]]
    original_fp = [r for r in rows if r["variant"] == "original"
                   and r["trufor_local"] != "Tampered" and r["pim_local"] == "Tampered"]
    edited_recovered = [r for r in rows if r["variant"] == "edited"
                        and r["trufor_local"] != "Tampered" and r["pim_local"] == "Tampered"]
    edited_lost = [r for r in rows if r["variant"] == "edited"
                   and r["trufor_local"] == "Tampered" and r["pim_local"] != "Tampered"]
    summary = {
        "schema": "pim_editbench6_analysis/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "pairs": len(rows) // 2,
        "images": len(rows),
        "trufor_overall_correct": sum(ok_overall(r, "trufor") for r in tf.values()),
        "pim_overall_correct": sum(ok_overall(r, "pim") for r in pim.values()),
        "trufor_local_correct": sum(r.get("local_manipulation") ==
                                   next(s for s in samples
                                        if s["sample_id"] == r["sample_id"])["local_label"]
                                   for r in tf.values()),
        "pim_local_correct": sum(r.get("local_manipulation") ==
                                next(s for s in samples
                                     if s["sample_id"] == r["sample_id"])["local_label"]
                                for r in pim.values()),
        "pim_called": len(called),
        "pim_called_ids": [r["sample_id"] for r in called],
        "local_changes": [{"sample_id": r["sample_id"], "trufor": r["trufor_local"],
                           "pim": r["pim_local"]} for r in local_changed],
        "overall_changes": [{"sample_id": r["sample_id"],
                             "trufor": r["trufor_verdict"],
                             "pim": r["pim_verdict"]} for r in overall_changed],
        "original_local_false_positive": [r["sample_id"] for r in original_fp],
        "edited_local_recovered": [r["sample_id"] for r in edited_recovered],
        "edited_local_lost": [r["sample_id"] for r in edited_lost],
        "trufor_calls": sum(int(r.get("expert_calls") or 0) for r in tf.values()),
        "pim_calls": sum(int(r.get("expert_calls") or 0) for r in pim.values()),
        "trufor_elapsed_s": round(sum(float(r.get("elapsed_s") or 0) for r in tf.values()), 1),
        "pim_elapsed_s": round(sum(float(r.get("elapsed_s") or 0) for r in pim.values()), 1),
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# PIM 深判 — 6 对 EditBench 新样本",
        "",
        "12 张 q95（6 对原图+编辑图）；Base Qwen deep；FIRST LOOK + LAST CHECK 开启；"
        "Arm A `probe+trufor`，Arm B `probe+trufor+pim`；PIM 只在模型自主选择时调用。",
        "",
        "## 总体",
        "",
        "| arm | 总体判 Fake | 局部分项正确 | 调用 | 耗时 |",
        "|---|---:|---:|---:|---:|",
        f"| probe+trufor | {summary['trufor_overall_correct']}/12 | "
        f"{summary['trufor_local_correct']}/12 | {summary['trufor_calls']} | "
        f"{summary['trufor_elapsed_s']:.1f} s |",
        f"| probe+trufor+pim | {summary['pim_overall_correct']}/12 | "
        f"{summary['pim_local_correct']}/12 | {summary['pim_calls']} | "
        f"{summary['pim_elapsed_s']:.1f} s |",
        "",
        f"- PIM 实际调用 **{len(called)}/12**：{', '.join(r['sample_id'] for r in called) or '无'}。",
        f"- 局部结论变化 **{len(local_changed)}** 张；总体结论变化 **{len(overall_changed)}** 张。",
        f"- 原图新增局部 Tampered 误报：{', '.join(r['sample_id'] for r in original_fp) or '无'}。",
        f"- 编辑图局部补回：{', '.join(r['sample_id'] for r in edited_recovered) or '无'}；"
        f"局部丢失：{', '.join(r['sample_id'] for r in edited_lost) or '无'}。",
        "",
        "## 逐对",
        "",
        "| pair | variant | TruFor verdict/local | PIM arm verdict/local | order | PIM | high | IoU | region |",
        "|---|---|---|---|---|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['pair_id']} | {r['variant']} | {r['trufor_verdict']}/"
            f"{r['trufor_local']} | {r['pim_verdict']}/{r['pim_local']} | "
            f"{r['pim_order']} | {'Y' if r['pim_called'] else 'N'} | "
            f"{r['pim_high'] if r['pim_high'] is not None else '—'} | "
            f"{r['pim_iou'] if r['pim_iou'] is not None else '—'} | "
            f"{r['pim_region'] or '—'} |")
    lines += [
        "",
        "## PIM 调用与变化",
        "",
    ]
    if not called:
        lines.append("- 本轮模型没有实际调用 PIM。")
    for r in called:
        lines.append(
            f"- `{r['sample_id']}`：order `{r['pim_order']}`；high {r['pim_high']}，"
            f"IoU {r['pim_iou']}，region {r['pim_region']}；local "
            f"{r['trufor_local']} → {r['pim_local']}。")
    lines += [
        "",
        "## 局部变化",
        "",
    ]
    if not local_changed:
        lines.append("- 局部结论没有变化。")
    for item in summary["local_changes"]:
        lines.append(f"- `{item['sample_id']}`：{item['trufor']} → {item['pim']}。")
    lines += [
        "",
        "## 总体变化",
        "",
    ]
    if not overall_changed:
        lines.append("- 总体结论没有变化。")
    for item in summary["overall_changes"]:
        lines.append(f"- `{item['sample_id']}`：{item['trufor']} → {item['pim']}。")
    lines += [
        "",
        "## 产物",
        "",
        "- `trufor_arm/{records.json,run_meta.json,traces/}`；",
        "- `pim_arm/{records.json,run_meta.json,traces/}`；",
        "- `comparison/{per_image.csv,summary.json,report.md}`；",
        "- 选样：`samples.json`；工具：`scripts/{build_pim_editbench6_holdout,"
        "run_pim_acceptance6,analyze_pim_editbench6}.py`。",
        "",
        "## 边界",
        "",
        "6 对开发样本，未参与本轮提示词/规则调整；EditBench 100 对留出集未动。"
        "PIM 无图级分数/置信图；未改阈值、对齐裁剪或开关默认值。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items()}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
