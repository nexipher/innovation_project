#!/usr/bin/env python3
"""Three-arm comparison for §14.66: main, 0a3da0b1, 3c5d3fa9 (12 images)."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _norm_calls(row: dict) -> list[str]:
    out = []
    for tool in row.get("executed_order") or []:
        if tool in ("probe_dino_expert", "probe"):
            out.append("probe")
        elif tool in ("trufor_expert", "trufor"):
            out.append("trufor")
        elif tool in ("pim_expert", "pim"):
            out.append("pim")
        else:
            out.append(str(tool))
    return out


def _parse(path: Path) -> dict:
    rows = {}
    for record in _load(path):
        calls = _norm_calls(record)
        rows[record["sample_id"]] = {
            "verdict": record.get("verdict"),
            "report": record.get("report"),
            "calls": calls,
            "first_tool": calls[0] if calls else None,
            "followup": calls[1:],
            "local_called": any(t in ("trufor", "pim") for t in calls),
            "expert_calls": record.get("expert_calls"),
            "elapsed_s": record.get("elapsed_s"),
            "correct": record.get("correct"),
            "one_call_correct": record.get("one_call_correct"),
            "trace_path": record.get("trace_path"),
        }
    return rows


def _metrics(rows: list[dict], side: str) -> dict:
    edited = [r for r in rows if r["edited"]]
    unedited = [r for r in rows if not r["edited"] and r["truth"] == "Real"]
    return {
        "correct": sum(r[side]["correct"] for r in rows),
        "edited_fake": sum(r[side]["verdict"] == "Fake" for r in edited),
        "edited_n": len(edited),
        "unedited_fp": sum(r[side]["verdict"] == "Fake" for r in unedited),
        "unedited_n": len(unedited),
        "abstain": sum(r[side]["verdict"] == "Uncertain" for r in rows),
        "one_call_correct": sum(r[side]["one_call_correct"] for r in rows),
        "calls_mean": round(sum(r[side]["expert_calls"] or 0 for r in rows)
                            / len(rows), 2),
        "elapsed_mean": round(sum(r[side]["elapsed_s"] or 0 for r in rows)
                              / len(rows), 2),
        "elapsed_total": round(sum(r[side]["elapsed_s"] or 0 for r in rows), 1),
        "first_tools": dict(Counter(r[side]["first_tool"] for r in rows)),
        "local_called": sum(r[side]["local_called"] for r in rows),
        "tools": dict(Counter(t for r in rows for t in r[side]["calls"])),
    }


def _change(prev: dict, fixed: dict) -> str:
    if prev["calls"] == fixed["calls"]:
        if prev["verdict"] != fixed["verdict"]:
            return "证据判读"
        return "无变化"
    if prev["first_tool"] == fixed["first_tool"]:
        if len(fixed["calls"]) > len(prev["calls"]):
            return "补测变化"
        return "补测取消/减少"
    return "首调变化"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--main-records", type=Path, required=True)
    parser.add_argument("--prev-records", type=Path, required=True)
    parser.add_argument("--fixed-records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = _load(args.samples)["samples"]
    main_rows = _parse(args.main_records)
    prev_rows = _parse(args.prev_records)
    fixed_rows = _parse(args.fixed_records)
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        rows.append({
            "sample_id": sid,
            "class": sample["class"],
            "dataset": sample["dataset"],
            "edited": sample["edited"],
            "truth": sample["ground_truth"],
            "note": sample.get("note"),
            "main": main_rows[sid],
            "prev": prev_rows[sid],
            "fixed": fixed_rows[sid],
            "change_prev_to_fixed": _change(prev_rows[sid], fixed_rows[sid]),
        })
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    m = _metrics(rows, "main")
    p = _metrics(rows, "prev")
    f = _metrics(rows, "fixed")
    lines = [
        "# §14.66 快判三版本对照（main / 0a3da0b1 / 3c5d3fa9）",
        "",
        "## 配置",
        "",
        "- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；"
        "Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、"
        "LAST CHECK=false，从原图自主调用。",
        "- main：`d6fea6d2`；上一版：`0a3da0b1`；修复版：`3c5d3fa9`。",
        "- 快判只评总体标签；未编辑真实图以 overall Fake 计误报。",
        "",
        "## 总览",
        "",
        "| 指标 | main | 0a3da0b1 | 3c5d3fa9 |",
        "|---|---|---|---|",
        f"| 总体正确 | {m['correct']}/12 | {p['correct']}/12 | "
        f"{f['correct']}/12 |",
        f"| 编辑图判 Fake | {m['edited_fake']}/6 | "
        f"{p['edited_fake']}/6 | {f['edited_fake']}/6 |",
        f"| 未编辑真实图误报 Fake | {m['unedited_fp']}/3 | "
        f"{p['unedited_fp']}/3 | {f['unedited_fp']}/3 |",
        f"| 弃权 | {m['abstain']}/12 | {p['abstain']}/12 | "
        f"{f['abstain']}/12 |",
        f"| 一次调用判对 | {m['one_call_correct']}/12 | "
        f"{p['one_call_correct']}/12 | {f['one_call_correct']}/12 |",
        f"| 调用局部专家 | {m['local_called']}/12 | "
        f"{p['local_called']}/12 | {f['local_called']}/12 |",
        f"| 平均专家调用 | {m['calls_mean']} | {p['calls_mean']} | "
        f"{f['calls_mean']} |",
        f"| 平均耗时 s | {m['elapsed_mean']} | {p['elapsed_mean']} | "
        f"{f['elapsed_mean']} |",
        f"| 总耗时 s | {m['elapsed_total']} | {p['elapsed_total']} | "
        f"{f['elapsed_total']} |",
        f"| 首调 probe/pim/trufor | "
        f"{m['first_tools'].get('probe', 0)}/"
        f"{m['first_tools'].get('pim', 0)}/"
        f"{m['first_tools'].get('trufor', 0)} | "
        f"{p['first_tools'].get('probe', 0)}/"
        f"{p['first_tools'].get('pim', 0)}/"
        f"{p['first_tools'].get('trufor', 0)} | "
        f"{f['first_tools'].get('probe', 0)}/"
        f"{f['first_tools'].get('pim', 0)}/"
        f"{f['first_tools'].get('trufor', 0)} |",
        f"| probe/trufor/pim 调用 | "
        f"{m['tools'].get('probe', 0)}/{m['tools'].get('trufor', 0)}/"
        f"{m['tools'].get('pim', 0)} | "
        f"{p['tools'].get('probe', 0)}/{p['tools'].get('trufor', 0)}/"
        f"{p['tools'].get('pim', 0)} | "
        f"{f['tools'].get('probe', 0)}/{f['tools'].get('trufor', 0)}/"
        f"{f['tools'].get('pim', 0)} |",
        "",
        "## 重点",
        "",
        "- Midjourney 165：main probe Fake；0a3da0b1 probe→trufor Uncertain；"
        "3c5d3fa9 probe Fake。",
        "- COL `canonxt_sub_12`：main probe→trufor Fake；0a3da0b1 pim Fake；"
        "3c5d3fa9 pim Fake。",
        "- 上轮四张 PROBE 单调用 Real 的编辑漏检：AS 55810/67038、"
        "COL `kodakdcs330_sub_01` 仍 probe-only Real；AS 55526 变为 "
        "probe-only Uncertain。均未挽回。",
        "- 上轮唯一挽回的 COL `canonxt_sub_09`：0a3da0b1 pim→trufor Fake；"
        "3c5d3fa9 pim-only Uncertain，挽回丢失。",
        "- 未编辑高响应 AS 52926：3c5d3fa9 probe→trufor→pim Fake，"
        "新增 1 张误报、3 次调用、95.42 s。",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 | main | 0a3da0b1 | 3c5d3fa9 | 变化 |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        def fmt(side):
            x = row[side]
            return (f"{x['verdict']} ({'→'.join(x['calls']) or '无'}, "
                    f"{x['elapsed_s']}s)")
        lines.append(
            f"| {row['sample_id']} | {row['truth']} | {fmt('main')} | "
            f"{fmt('prev')} | {fmt('fixed')} | "
            f"{row['change_prev_to_fixed']} |")
    lines += ["", "## 逐图说明", ""]
    for row in rows:
        lines.append(f"### {row['sample_id']}")
        lines.append(f"- 类别/真值：{row['class']} / {row['truth']}；"
                     f"{row['note'] or ''}")
        for label, side in (("main", "main"), ("0a3da0b1", "prev"),
                            ("3c5d3fa9", "fixed")):
            x = row[side]
            lines.append(f"- {label}：{x['verdict']}；calls={x['calls']}；"
                         f"{x['elapsed_s']}s；{x['report']}")
        lines.append(f"- 变化（0a3da0b1→3c5d3fa9）："
                     f"{row['change_prev_to_fixed']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- “编辑图判 Fake”只看总体标签，不看局部字段；弃权单列，不算检出。",
        "- 变化分类：首调不同=首调变化；首调相同但调用序列变长/变短=补测变化/"
        "补测取消；调用相同而标签变化=证据判读。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "fast_evidence_three/1",
        "cases": len(rows),
        "output": str(out),
        "main": m,
        "prev": p,
        "fixed": f,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
