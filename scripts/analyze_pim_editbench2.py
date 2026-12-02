#!/usr/bin/env python3
"""Compare the four-image shared-rule acceptance run with the old B arm."""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
NEW = ROOT / "sft_data/pim_editbench2_20261202"
OLD = ROOT / "sft_data/pim_editbench6_20261201"
OUT = NEW / "comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _trace_verdict(record: dict) -> dict:
    path = ROOT / record["trace_path"]
    trace = _load(path)
    return trace.get("final_verdict") or {}


def _first_reason(record: dict) -> str:
    trace = _load(ROOT / record["trace_path"])
    for turn in trace.get("conversations", []):
        if turn.get("from") not in ("gpt", "assistant"):
            continue
        text = turn.get("value") or ""
        match = re.search(r"Tool Target & Hypothesis:\s*(.+)", text)
        return (match.group(1).strip() if match else "")[:300]
    return ""


def main() -> int:
    samples = _load(NEW / "samples.json")["samples"]
    new = {r["sample_id"]: r for r in _load(NEW / "pim_arm/records.json")}
    old = {r["sample_id"]: r for r in _load(OLD / "pim_arm/records.json")}
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        n, o = new[sid], old[sid]
        nv, ov = _trace_verdict(n), _trace_verdict(o)
        rows.append({
            **sample,
            "old_verdict": ov.get("verdict"),
            "new_verdict": nv.get("verdict"),
            "old_whole": ov.get("whole_image_generation"),
            "new_whole": nv.get("whole_image_generation"),
            "old_local": ov.get("local_manipulation"),
            "new_local": nv.get("local_manipulation"),
            "old_certainty": ov.get("certainty"),
            "new_certainty": nv.get("certainty"),
            "old_order": "→".join(o.get("executed_order") or []),
            "new_order": "→".join(n.get("executed_order") or []),
            "old_first": o.get("first_tool"),
            "new_first": n.get("first_tool"),
            "old_calls": o.get("expert_calls"),
            "new_calls": n.get("expert_calls"),
            "old_pim": o.get("pim_called"),
            "new_pim": n.get("pim_called"),
            "old_probe": o.get("probe_score"),
            "new_probe": n.get("probe_score"),
            "old_trufor": o.get("trufor_score"),
            "new_trufor": n.get("trufor_score"),
            "old_reason": _first_reason(o),
            "new_reason": _first_reason(n),
            "old_elapsed": o.get("elapsed_s"),
            "new_elapsed": n.get("elapsed_s"),
        })
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    def ok(record, key):
        return record[key] == "Fake"

    local_changed = [r for r in rows if r["old_local"] != r["new_local"]]
    overall_changed = [r for r in rows if r["old_verdict"] != r["new_verdict"]]
    whole_changed = [r for r in rows if r["old_whole"] != r["new_whole"]]
    first_changed = [r for r in rows if r["old_first"] != r["new_first"]]
    summary = {
        "schema": "pim_editbench2_analysis/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "images": len(rows),
        "old_overall_correct": sum(ok(r, "old_verdict") for r in rows),
        "new_overall_correct": sum(ok(r, "new_verdict") for r in rows),
        "old_local_correct": sum(r["old_local"] == r["local_label"] for r in rows),
        "new_local_correct": sum(r["new_local"] == r["local_label"] for r in rows),
        "old_calls": sum(int(r["old_calls"] or 0) for r in rows),
        "new_calls": sum(int(r["new_calls"] or 0) for r in rows),
        "old_elapsed_s": round(sum(float(r["old_elapsed"] or 0) for r in rows), 1),
        "new_elapsed_s": round(sum(float(r["new_elapsed"] or 0) for r in rows), 1),
        "new_pim_calls": sum(bool(r["new_pim"]) for r in rows),
        "first_tool_changes": [r["sample_id"] for r in first_changed],
        "local_changes": [{"sample_id": r["sample_id"], "old": r["old_local"],
                           "new": r["new_local"]} for r in local_changed],
        "whole_changes": [{"sample_id": r["sample_id"], "old": r["old_whole"],
                           "new": r["new_whole"]} for r in whole_changed],
        "overall_changes": [{"sample_id": r["sample_id"], "old": r["old_verdict"],
                             "new": r["new_verdict"]} for r in overall_changed],
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 共用局部专家选择规则 — 4 图 Base Qwen 验收",
        "",
        "两对 EditBench 开发样本（原图+编辑图，共 4 张）；Base Qwen deep；"
        "B 组 `probe+trufor+pim`；FIRST LOOK + LAST CHECK 开启；PIM 只在模型自主选择时调用。",
        "旧版结果取自 `pim_editbench6_20261201/pim_arm` 同 4 张记录。",
        "",
        "## 总体",
        "",
        "| 指标 | 旧版 | 新版 |",
        "|---|---:|---:|",
        f"| 总体判 Fake | {summary['old_overall_correct']}/4 | {summary['new_overall_correct']}/4 |",
        f"| 局部分项正确 | {summary['old_local_correct']}/4 | {summary['new_local_correct']}/4 |",
        f"| 专家调用 | {summary['old_calls']} | {summary['new_calls']} |",
        f"| 耗时 | {summary['old_elapsed_s']:.1f} s | {summary['new_elapsed_s']:.1f} s |",
        "",
        f"- 新版 PIM 实际调用 **{summary['new_pim_calls']}/4**。",
        f"- 首调专家变化 **{len(first_changed)}/4**：{summary['first_tool_changes'] or '无'}。",
        f"- 局部结论变化 **{len(local_changed)}**："
        + ("、".join(f"`{x['sample_id']}` {x['old']}→{x['new']}" for x in summary["local_changes"]) or "无") + "。",
        f"- 整图分项变化 **{len(whole_changed)}**："
        + ("、".join(f"`{x['sample_id']}` {x['old']}→{x['new']}" for x in summary["whole_changes"]) or "无") + "。",
        f"- 总体结论变化 **{len(overall_changed)}**。",
        "",
        "## 逐图",
        "",
        "| sample | old verdict/whole/local | new verdict/whole/local | old order | new order | new first reason |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['old_verdict']}/{r['old_whole']}/{r['old_local']} | "
            f"{r['new_verdict']}/{r['new_whole']}/{r['new_local']} | {r['old_order']} | "
            f"{r['new_order']} | {r['new_reason']} |")
    lines += [
        "",
        "## 逐图判读",
        "",
        "- `eb_gen_034_pangolin__original`：新版首调 TruFor，指认秋千上的动物为具体区域；"
        "TruFor 0.3100 低于阈值，异常图几乎全蓝，可靠性高。模型没有补测 PROBE/PIM，"
        "LAST CHECK 只把 `whole_image_generation=AI-generated` 修正为 Uncertain，"
        "整体仍判 Fake。旧版同一张先调 TruFor、再调 PROBE（0.5175），整图 AI-generated。"
        "**变化：整图 AI-generated→Uncertain，调用 2→1；局部 Uncertain 不变。**",
        "- `eb_gen_034_pangolin__edited`：新版首调 PROBE（0.4669，Real），再调 TruFor"
        "（0.4352，低于阈值）；局部 Not tampered、总体 Real，与旧版一致。"
        "该图真值为 Fake/Tampered，两张都错；PIM 未调用。",
        "- `eb_gen_112_letter_style_real__original`：新版首调 PROBE（0.7837，AI-generated），"
        "再调 TruFor（0.3172，低可靠性）；局部 Uncertain、总体 Fake，与旧版一致。",
        "- `eb_gen_112_letter_style_real__edited`：新版首调 TruFor，指认红色立体数字/上方红线；"
        "TruFor 0.2489 低于阈值，异常图在数字处有响应但可靠性图低；随后 PROBE 0.9432。"
        "局部从旧版 Uncertain 变为 Not tampered，总体 Fake 不变。真值为 Tampered，"
        "因此新版把“低可靠性热图”直接写成 Not tampered，比旧版更肯定地错。PIM 未调用。",
        "",
        "## 结论",
        "",
        "- 新版规则没有让模型在 4 张图上选择 PIM；`局部证据复核提示` 仍然被模型以"
        "“TruFor 已覆盖/不需要”跳过。",
        "- 首调专家 4/4 与旧版相同：看到具体区域时仍选 TruFor，而不是 PIM。",
        "- 行为变化两处：034 original 跳过 PROBE，整图降为 Uncertain；112 edited 把"
        "低可靠性热图写成 Not tampered（相对真值更差）。",
        "- 本批不能证明新规则改善 PIM 使用或局部判读；PIM 默认启用仍缺乏依据。",
        "",
        "## 产物",
        "",
        "- `pim_arm/{records.json,run_meta.json,traces/}`；",
        "- `comparison/{per_image.csv,summary.json,report.md}`；",
        "- 选样：`samples.json`；工具：`scripts/{run_pim_acceptance6,"
        "analyze_pim_editbench2}.py`。",
        "",
        "## 边界",
        "",
        "两对开发样本、4 张图；未使用 EditBench 100 对留出集；PIM 没有图级分数/"
        "可靠性图；未改阈值、对齐裁剪、FIRST LOOK/LAST CHECK 默认值；未训练。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
