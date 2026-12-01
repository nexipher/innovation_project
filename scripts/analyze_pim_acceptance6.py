#!/usr/bin/env python3
"""Compare the two six-image PIM acceptance arms."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/pim_acceptance_20261201"
OUT = BASE / "comparison"
TF = BASE / "trufor_arm/records.json"
PIM = BASE / "pim_arm/records.json"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _last_change(rec):
    checks = rec.get("last_check_checks") or []
    if not checks:
        return None
    candidate = checks[0].get("candidate_verdict") or checks[0].get("verdict")
    return {"candidate": candidate, "final": rec.get("verdict"),
            "changed": candidate != rec.get("verdict"),
            "after": checks[0].get("after_check")}


def _local_ok(row):
    return row["local_label"] == "Tampered" and row["local"] == "Tampered" or \
        row["local_label"] == "Not tampered" and row["local"] == "Not tampered"


def main() -> int:
    samples = {s["sample_id"]: s for s in _load(BASE / "samples.json")["samples"]}
    tf = {r["sample_id"]: r for r in _load(TF)}
    pim = {r["sample_id"]: r for r in _load(PIM)}
    rows = []
    for sid, sample in samples.items():
        a, b = tf[sid], pim[sid]
        layout = (b.get("pim_layout") or {}).get("anomaly_map") or {}
        row = {
            **sample,
            "trufor_verdict": a["verdict"],
            "pim_verdict": b["verdict"],
            "trufor_whole": a.get("whole_image_generation"),
            "pim_whole": b.get("whole_image_generation"),
            "trufor_local": a.get("local_manipulation"),
            "pim_local": b.get("local_manipulation"),
            "overall_changed": a["verdict"] != b["verdict"],
            "local_changed": a.get("local_manipulation") != b.get("local_manipulation"),
            "trufor_order": "→".join(a.get("executed_order") or []),
            "pim_order": "→".join(b.get("executed_order") or []),
            "pim_called": bool(b.get("pim_called")),
            "pim_high_fraction": (b.get("pim_map_stats") or {}).get(
                "high_response_fraction"),
            "pim_peak": (b.get("pim_map_stats") or {}).get("anomaly_peak"),
            "pim_iou": b.get("pim_iou"),
            "pim_region": layout.get("region_normalized_1000"),
            "pim_region_source": layout.get("region_source"),
            "pim_artifacts": b.get("pim_artifacts") or [],
            "trufor_calls": a.get("expert_calls"),
            "pim_calls": b.get("expert_calls"),
            "trufor_elapsed": a.get("elapsed_s"),
            "pim_elapsed": b.get("elapsed_s"),
            "trufor_last": _last_change(a),
            "pim_last": _last_change(b),
            "trufor_report": a.get("report"),
            "pim_report": b.get("report"),
        }
        rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    def calls(arm):
        return sum(int(r.get("expert_calls") or 0) for r in arm.values())

    def elapsed(arm):
        return round(sum(float(r.get("elapsed_s") or 0) for r in arm.values()), 1)

    def correct(arm):
        return sum(r.get("verdict") == "Fake" for r in arm.values())

    def local_ok(arm):
        return sum(r.get("local_manipulation") == samples[r["sample_id"]]["local_label"]
                   for r in arm.values())

    pim_calls = [r for r in rows if r["pim_called"]]
    local_changes = [r for r in rows if r["local_changed"]]
    overall_changes = [r for r in rows if r["overall_changed"]]
    original_local_fp = [
        r for r in rows if r["variant"] == "original"
        and r["trufor_local"] != "Tampered" and r["pim_local"] == "Tampered"]
    edited_local_recovered = [
        r for r in rows if r["variant"] == "edited"
        and r["trufor_local"] != "Tampered" and r["pim_local"] == "Tampered"]
    edited_local_lost = [
        r for r in rows if r["variant"] == "edited"
        and r["trufor_local"] == "Tampered" and r["pim_local"] != "Tampered"]

    summary = {
        "schema": "pim_acceptance6_comparison/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "samples": len(rows),
        "trufor_arm": {"correct": correct(tf), "local_correct": local_ok(tf),
                       "calls": calls(tf), "elapsed_s": elapsed(tf)},
        "pim_arm": {"correct": correct(pim), "local_correct": local_ok(pim),
                    "calls": calls(pim), "elapsed_s": elapsed(pim)},
        "pim_called": len(pim_calls),
        "pim_called_ids": [r["sample_id"] for r in pim_calls],
        "local_changes": [{"sample_id": r["sample_id"],
                           "variant": r["variant"],
                           "trufor": r["trufor_local"],
                           "pim": r["pim_local"]} for r in local_changes],
        "overall_changes": [{"sample_id": r["sample_id"],
                             "trufor": r["trufor_verdict"],
                             "pim": r["pim_verdict"]} for r in overall_changes],
        "original_local_false_positive": [r["sample_id"] for r in original_local_fp],
        "edited_local_recovered": [r["sample_id"] for r in edited_local_recovered],
        "edited_local_lost": [r["sample_id"] for r in edited_local_lost],
        "last_check": {
            "trufor_triggered": sum(bool(r.get("last_check_checks")) for r in tf.values()),
            "pim_triggered": sum(bool(r.get("last_check_checks")) for r in pim.values()),
        },
        "rows": rows,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# PIM 深判验收 — EditBench 041 / 088 / 015",
        "",
        "6 张 q95（3 对原图+编辑图）；Base Qwen deep；FIRST LOOK + LAST CHECK 开启；"
        "Arm A `probe+trufor`，Arm B `probe+trufor+pim`。PIM 只在模型自主选择时调用。",
        "",
        "## 总体",
        "",
        "| arm | 总体判 Fake | 局部分项正确 | 调用 | 耗时 |",
        "|---|---:|---:|---:|---:|",
        f"| probe+trufor | {summary['trufor_arm']['correct']}/6 | "
        f"{summary['trufor_arm']['local_correct']}/6 | {summary['trufor_arm']['calls']} | "
        f"{summary['trufor_arm']['elapsed_s']:.1f} s |",
        f"| probe+trufor+pim | {summary['pim_arm']['correct']}/6 | "
        f"{summary['pim_arm']['local_correct']}/6 | {summary['pim_arm']['calls']} | "
        f"{summary['pim_arm']['elapsed_s']:.1f} s |",
        "",
        f"- PIM 实际调用 **{len(pim_calls)}/6**：{', '.join(r['sample_id'] for r in pim_calls) or '无'}。",
        f"- 局部结论变化 **{len(local_changes)}** 张；总体结论变化 **{len(overall_changes)}** 张。",
        f"- 原图新增局部 Tampered 误报：{', '.join(r['sample_id'] for r in original_local_fp) or '无'}。",
        f"- 编辑图局部补回：{', '.join(r['sample_id'] for r in edited_local_recovered) or '无'}；"
        f"局部丢失：{', '.join(r['sample_id'] for r in edited_local_lost) or '无'}。",
        "",
        "## 逐对",
        "",
        "| pair | variant | TruFor verdict (whole/local) | PIM arm verdict (whole/local) | order (PIM arm) | PIM called | PIM high | PIM IoU | regional |",
        "|---|---|---|---|---|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['pair_id']} | {r['variant']} | {r['trufor_verdict']} "
            f"({r['trufor_whole']}/{r['trufor_local']}) | {r['pim_verdict']} "
            f"({r['pim_whole']}/{r['pim_local']}) | {r['pim_order']} | "
            f"{'Y' if r['pim_called'] else 'N'} | "
            f"{r['pim_high_fraction'] if r['pim_high_fraction'] is not None else '—'} | "
            f"{r['pim_iou'] if r['pim_iou'] is not None else '—'} | "
            f"{r['pim_region'] or '—'} |")
    lines += [
        "",
        "## PIM 调用与局部变化",
        "",
    ]
    if not pim_calls:
        lines.append("- 本轮模型没有实际调用 PIM；Arm B 与 Arm A 的差异仅来自 prompt 里多了一个可选工具。")
        lines.append(
            "- 逐条 trace 显示，模型在 041、088、015 都以“TruFor 已测量/足够，"
            "PIM 非必需”为由跳过；PIM 的“文字/水印低置信区域应复核”提示没有改变"
            "它的工具选择。")
        lines.append(
            "- 唯一总体变化是 041 edited：TruFor 组 Fake，PIM 组改为 Uncertain；"
            "这不是 PIM 证据带来的改判，而是模型没有调用 PIM、只调用 TruFor 后"
            "把整图维度留成 Uncertain。")
    for r in pim_calls:
        lines.append(
            f"- `{r['sample_id']}`：order `{r['pim_order']}`；PIM high "
            f"{r['pim_high_fraction']}，peak {r['pim_peak']}，IoU {r['pim_iou']}，"
            f"region {r['pim_region']}；局部 {r['trufor_local']} → {r['pim_local']}。")
    lines += [
        "",
        "## LAST CHECK",
        "",
        f"- Arm A 触发 {summary['last_check']['trufor_triggered']}/6；"
        f"Arm B 触发 {summary['last_check']['pim_triggered']}/6。",
        "",
        "## 解释与建议",
        "",
        "- PIM 适配器本身已跑通：官方权重 strict load；单张 041 edited 的 PIM 高响应"
        "面积 0.1050，与既有 `pim_new15` 结果一致；mock 管线可生成 original+anomaly "
        "两栏证据，且 token 明确 `score_available=False`、无图级分数。",
        "- 但 Base Qwen 在这 6 个 session 中没有选择 PIM。原因是模型把 TruFor 的"
        "一次局部测量当作已经覆盖局部问题，并把水印/文字区域解释为水印而非编辑。",
        "- 因而本轮不能声称 PIM 提供了新的 Agent 证据，也不能据此估计 PIM 的"
        "误报；PIM 在 041/088/015 的离线潜力仍只能引用既有独立评测"
        "（§14.12：IoU 0.421/0.500/0.620）。",
        "- 建议不要默认把 PIM 接入深判；若继续，应先做“第二位局部专家”选择策略"
        "的小批对照（例如 LAST CHECK 明确要求复核文字/水印区域），并重新验收。",
        "",
        "## 产物",
        "",
        "- `trufor_arm/{records.json,run_meta.json,traces/}`；",
        "- `pim_arm/{records.json,run_meta.json,traces/}`；",
        "- `comparison/{per_image.csv,summary.json,report.md}`；",
        "- 工具：`scripts/{build_pim_acceptance6,run_pim_acceptance6,"
        "analyze_pim_acceptance6}.py`。",
        "",
        "## 边界",
        "",
        "只验收 3 对 EditBench 案例，样本量小；PIM 无图级分数、无置信图，局部判断仍由模型结合原图作出。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
