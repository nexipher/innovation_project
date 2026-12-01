#!/usr/bin/env python3
"""Analyze the three-image PIM follow-up regression."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/pim_followup_20261201"
SAMPLES = BASE / "samples.json"
PIM = BASE / "pim_arm/records.json"
TRUFOR = ROOT / "sft_data/pim_acceptance_20261201/trufor_arm/records.json"
OUT = BASE / "comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _last(rec):
    checks = rec.get("last_check_checks") or []
    return [{"kind": c.get("kind"), "candidate": c.get("candidate_verdict") or
             c.get("verdict"), "after": c.get("after_check"),
             "called_tool": c.get("called_tool"),
             "called_expert": c.get("called_expert")} for c in checks]


def main() -> int:
    samples = _load(SAMPLES)["samples"]
    pim = {r["sample_id"]: r for r in _load(PIM)}
    tf = {r["sample_id"]: r for r in _load(TRUFOR)}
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
            "pim_artifacts": b.get("pim_artifacts") or [],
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

    called = [r for r in rows if r["pim_called"]]
    local_changed = [r for r in rows if r["trufor_local"] != r["pim_local"]]
    source_changed = [r for r in rows if r["trufor_verdict"] != r["pim_verdict"]]
    summary = {
        "schema": "pim_followup3_analysis/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "trufor_arm_overall_correct": sum(r["trufor_verdict"] == "Fake" for r in rows),
        "pim_arm_overall_correct": sum(r["pim_verdict"] == "Fake" for r in rows),
        "trufor_arm_local_correct": sum(
            r["trufor_local"] == r["local_label"] for r in rows),
        "pim_arm_local_correct": sum(
            r["pim_local"] == r["local_label"] for r in rows),
        "pim_called": len(called),
        "pim_called_ids": [r["sample_id"] for r in called],
        "local_changed": [{"sample_id": r["sample_id"],
                           "trufor": r["trufor_local"], "pim": r["pim_local"]}
                          for r in local_changed],
        "overall_changed": [{"sample_id": r["sample_id"],
                             "trufor": r["trufor_verdict"],
                             "pim": r["pim_verdict"]}
                            for r in source_changed],
        "rows": rows,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# PIM 第二位局部专家 — 3 图回归",
        "",
        "Base Qwen deep，FIRST LOOK + LAST CHECK 开启；三专家池 probe+trufor+pim；"
        "与 §14.29 的 probe+trufor 结果逐图比较。",
        "",
        "| sample | 基线 verdict/local | PIM arm verdict/local | order | PIM called | PIM high | PIM IoU | region |",
        "|---|---|---|---|---|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['trufor_verdict']}/{r['trufor_local']} | "
            f"{r['pim_verdict']}/{r['pim_local']} | {r['pim_order']} | "
            f"{'Y' if r['pim_called'] else 'N'} | "
            f"{r['pim_high'] if r['pim_high'] is not None else '—'} | "
            f"{r['pim_iou'] if r['pim_iou'] is not None else '—'} | "
            f"{r['pim_region'] or '—'} |")
    lines += [
        "",
        f"- PIM 实际调用 **{len(called)}/3**：{', '.join(r['sample_id'] for r in called) or '无'}。",
        f"- 局部结论变化 **{len(local_changed)}** 张；总体结论变化 **{len(source_changed)}** 张。",
        f"- 总体判 Fake：基线 {summary['trufor_arm_overall_correct']}/3，PIM arm "
        f"{summary['pim_arm_overall_correct']}/3；局部分项正确：基线 "
        f"{summary['trufor_arm_local_correct']}/3，PIM arm "
        f"{summary['pim_arm_local_correct']}/3。",
    ]
    for r in rows:
        lines.append(
            f"- `{r['sample_id']}`：LAST CHECK `{r['pim_last']}`；"
            f"PIM high {r['pim_high']}, IoU {r['pim_iou']}, "
            f"region {r['pim_region']}, source `{r['pim_region_source']}`。")
    lines += [
        "",
        "## 重点结论",
        "",
        "- **041 edited**：模型先指出右下角蓝色 M，TruFor 在该处可靠性低；LAST CHECK "
        "触发 PIM 复核，PIM 高响应落在 M 区域（high 0.1050，IoU 0.5148，region "
        "[387,606,1000,1000]）。模型调用后仍因 PIM 无置信图/图级分数而保留局部 "
        "Uncertain；总体从 Fake 变为 Uncertain。复核发生了，但没有改变局部结论。",
        "- **088 edited**：模型没有把该图局部判为可疑（local Not tampered），未触发 "
        "PIM；仍为 Real/Not tampered，局部漏检未改善。",
        "- **015 原图**：LAST CHECK 的 PIM 复核被触发，但模型以“现有证据足够”跳过，"
        "PIM 未调用；局部保持 Uncertain，没有把水印误判为 Tampered。",
        "",
        "## 产物",
        "",
        "- `pim_arm/{records.json,run_meta.json,traces/}`；",
        "- `comparison/{per_image.csv,summary.json,report.md}`。",
        "",
        "## 边界",
        "",
        "3 张回归样本；PIM 无图级分数/置信图；未改阈值、对齐裁剪或开关默认值。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
