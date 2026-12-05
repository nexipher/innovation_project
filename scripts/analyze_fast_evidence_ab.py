#!/usr/bin/env python3
"""Compare the main and modified fast arms for §14.64."""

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
            "local_called": any(tool in ("trufor", "pim") for tool in calls),
            "expert_calls": record.get("expert_calls"),
            "model_turns": record.get("model_turns"),
            "elapsed_s": record.get("elapsed_s"),
            "correct": record.get("correct"),
            "one_call_correct": record.get("one_call_correct"),
            "scores": record.get("scores") or {},
            "trace_path": record.get("trace_path"),
        }
    return rows


def _outcome(sample: dict, main: dict, mod: dict) -> str:
    truth = sample["ground_truth"]
    main_v, mod_v = main["verdict"], mod["verdict"]
    if truth == "Fake" and mod_v == "Fake" and main_v != "Fake":
        return "挽回漏检"
    if truth == "Fake" and main_v == "Fake" and mod_v != "Fake":
        return "丢失检出"
    if truth == "Real" and mod_v == "Fake" and main_v != "Fake":
        return "新增误报"
    if truth == "Real" and main_v == "Fake" and mod_v != "Fake":
        return "消除误报"
    if mod_v == "Uncertain" and main_v != "Uncertain":
        return "新增弃权"
    if mod_v != "Uncertain" and main_v == "Uncertain":
        return "消除弃权"
    if mod_v == truth and main_v == truth:
        return "保持正确"
    if mod_v != truth and main_v != truth:
        return "保持错误"
    return "标签变化"


def _summary(rows: list[dict], side: str, edited: bool | None = None) -> dict:
    subset = [r for r in rows
              if edited is None or bool(r["edited"]) == edited]
    return {
        "n": len(subset),
        "correct": sum(r[side]["correct"] for r in subset),
        "abstain": sum(r[side]["verdict"] == "Uncertain" for r in subset),
        "fake": sum(r[side]["verdict"] == "Fake" for r in subset),
        "one_call_correct": sum(r[side]["one_call_correct"] for r in subset),
        "local_called": sum(r[side]["local_called"] for r in subset),
        "calls_mean": round(sum(r[side]["expert_calls"] or 0 for r in subset)
                            / len(subset), 2) if subset else 0,
        "elapsed_mean": round(sum(r[side]["elapsed_s"] or 0 for r in subset)
                              / len(subset), 2) if subset else 0,
        "elapsed_total": round(sum(r[side]["elapsed_s"] or 0
                                   for r in subset), 1),
        "tools": dict(Counter(tool for r in subset
                              for tool in r[side]["calls"])),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--main-records", type=Path, required=True)
    parser.add_argument("--modified-records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = _load(args.samples)["samples"]
    main_rows = _parse(args.main_records)
    mod_rows = _parse(args.modified_records)
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        m, b = main_rows[sid], mod_rows[sid]
        outcome = _outcome(sample, m, b)
        issue = ""
        if sample["ground_truth"] == "Fake" and b["verdict"] != "Fake" and not b["local_called"]:
            issue = "首调/补测问题（未调局部专家）"
        elif sample["ground_truth"] == "Fake" and b["verdict"] != "Fake" and b["local_called"]:
            issue = "证据判读问题"
        rows.append({
            "sample_id": sid,
            "class": sample["class"],
            "dataset": sample["dataset"],
            "edited": sample["edited"],
            "truth": sample["ground_truth"],
            "note": sample.get("note"),
            "prior": sample.get("prior"),
            "main": m,
            "modified": b,
            "outcome": outcome,
            "issue": issue,
        })
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    edited = [r for r in rows if r["edited"]]
    unedited_real = [r for r in rows
                     if not r["edited"] and r["truth"] == "Real"]
    generated = [r for r in rows
                 if r["class"] == "generated_probe_correct"]

    def summary(side):
        return _summary(rows, side)

    m_all, b_all = summary("main"), summary("modified")
    m_ed, b_ed = _summary(edited, "main"), _summary(edited, "modified")
    m_un, b_un = _summary(unedited_real, "main"), _summary(unedited_real, "modified")
    m_gen, b_gen = _summary(generated, "main"), _summary(generated, "modified")
    recovered = [r for r in rows if r["outcome"] == "挽回漏检"]
    new_fp = [r for r in rows if r["outcome"] == "新增误报"]
    new_abstain = [r for r in rows
                   if r["modified"]["verdict"] == "Uncertain"
                   and r["main"]["verdict"] != "Uncertain"]
    lost = [r for r in rows if r["outcome"] == "丢失检出"]
    lines = [
        "# 快判局部证据判断 A/B（main vs modified）",
        "",
        "## 配置",
        "",
        "- main：`d6fea6d`；modified：`exp/fast-local-evidence`，只改 "
        "`mllm/message_builder.py` 的 fast 证据判断。",
        "- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；"
        "PROBE/TruFor/PIM；FIRST LOOK=false，LAST CHECK=false。",
        "- 12 张：6 张此前局部专家强证据仍漏检的编辑图、3 张未编辑高响应"
        "真实图、3 张 PROBE 单次判对的生成图。",
        "- 快判只评总体标签；掩码不参与模型输入。",
        "",
        "## 总览",
        "",
        "| 指标 | main | modified |",
        "|---|---|---|",
        f"| 总体正确 | {m_all['correct']}/12 | {b_all['correct']}/12 |",
        f"| 弃权 | {m_all['abstain']}/12 | {b_all['abstain']}/12 |",
        f"| 一次调用判对 | {m_all['one_call_correct']}/12 | "
        f"{b_all['one_call_correct']}/12 |",
        f"| 调用了局部专家 | {m_all['local_called']}/12 | "
        f"{b_all['local_called']}/12 |",
        f"| 平均专家调用 | {m_all['calls_mean']} | {b_all['calls_mean']} |",
        f"| 平均耗时 s | {m_all['elapsed_mean']} | {b_all['elapsed_mean']} |",
        f"| 总耗时 s | {m_all['elapsed_total']} | {b_all['elapsed_total']} |",
        f"| 工具调用 probe/trufor/pim | "
        f"{m_all['tools'].get('probe', 0)}/"
        f"{m_all['tools'].get('trufor', 0)}/"
        f"{m_all['tools'].get('pim', 0)} | "
        f"{b_all['tools'].get('probe', 0)}/"
        f"{b_all['tools'].get('trufor', 0)}/"
        f"{b_all['tools'].get('pim', 0)} |",
        "",
        "## 分类",
        "",
        "| 子集 | 指标 | main | modified |",
        "|---|---|---|---|",
        f"| 编辑强证据漏检 | 判对 | {m_ed['correct']}/{m_ed['n']} | "
        f"{b_ed['correct']}/{b_ed['n']} |",
        f"| 编辑强证据漏检 | 弃权 | {m_ed['abstain']}/{m_ed['n']} | "
        f"{b_ed['abstain']}/{b_ed['n']} |",
        f"| 编辑强证据漏检 | 一次调用判对 | "
        f"{m_ed['one_call_correct']}/{m_ed['n']} | "
        f"{b_ed['one_call_correct']}/{b_ed['n']} |",
        f"| 未编辑高响应真实图 | 判对 | {m_un['correct']}/{m_un['n']} | "
        f"{b_un['correct']}/{b_un['n']} |",
        f"| 未编辑高响应真实图 | 误报 Fake | "
        f"{m_un['fake']}/{m_un['n']} | {b_un['fake']}/{b_un['n']} |",
        f"| 生成图 PROBE 单次判对 | 判对 | "
        f"{m_gen['correct']}/{m_gen['n']} | "
        f"{b_gen['correct']}/{b_gen['n']} |",
        f"| 生成图 PROBE 单次判对 | 一次调用判对 | "
        f"{m_gen['one_call_correct']}/{m_gen['n']} | "
        f"{b_gen['one_call_correct']}/{b_gen['n']} |",
        "",
        f"- 挽回漏检：{len(recovered)}（"
        + ("、".join(r["sample_id"] for r in recovered) or "无") + "）",
        f"- 新增误报：{len(new_fp)}（"
        + ("、".join(r["sample_id"] for r in new_fp) or "无") + "）",
        f"- 新增弃权：{len(new_abstain)}（"
        + ("、".join(r["sample_id"] for r in new_abstain) or "无") + "）",
        f"- 丢失检出：{len(lost)}（"
        + ("、".join(r["sample_id"] for r in lost) or "无") + "）",
        "",
        "## 逐图",
        "",
        "| 样本 | 类别 | 真值 | main | main 调用/耗时 | "
        "modified | modified 调用/耗时 | 结果 | 问题归属 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        m, b = row["main"], row["modified"]
        lines.append(
            f"| {row['sample_id']} | {row['class']} | {row['truth']} | "
            f"{m['verdict']} | {'→'.join(m['calls']) or '无'}/"
            f"{m['elapsed_s']}s | {b['verdict']} | "
            f"{'→'.join(b['calls']) or '无'}/{b['elapsed_s']}s | "
            f"{row['outcome']} | {row['issue'] or '—'} |")
    lines += ["", "## 逐图说明", ""]
    for row in rows:
        m, b = row["main"], row["modified"]
        lines.append(f"### {row['sample_id']}")
        lines.append(f"- 类别/真值：{row['class']} / {row['truth']}；"
                     f"{row['note'] or ''}")
        lines.append(f"- 先验证据：{row['prior'] or '无'}")
        lines.append(f"- main：{m['verdict']}；calls={m['calls']}；"
                     f"one_call_correct={m['one_call_correct']}；"
                     f"{m['elapsed_s']}s；{m['report']}")
        lines.append(f"- modified：{b['verdict']}；calls={b['calls']}；"
                     f"one_call_correct={b['one_call_correct']}；"
                     f"{b['elapsed_s']}s；{b['report']}")
        lines.append(f"- 结果：{row['outcome']}；问题归属："
                     f"{row['issue'] or '—'}")
        lines.append(f"- modified trace：{b['trace_path']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- 快判只输出总体 verdict + 一句 report，没有局部标签/bbox；"
        "“漏检”指编辑图总体未判 Fake。",
        "- 若编辑图未判 Fake 且整个会话未调用 TruFor/PIM，记为"
        "首调/补测问题；调用了局部专家仍未判 Fake 记为证据判读问题。",
        "- 一次调用判对 = 总体正确且只调用一个专家。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "fast_evidence_ab_analysis/1",
        "cases": len(rows),
        "recovered": len(recovered),
        "new_fp": len(new_fp),
        "output": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
