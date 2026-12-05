#!/usr/bin/env python3
"""Compare the §14.75 A/B on 10 AutoSplice pairs (20 images)."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _calls(record: dict) -> list[str]:
    out = []
    for tool in record.get("executed_order") or []:
        if tool in ("probe_dino_expert", "probe"):
            out.append("probe")
        elif tool in ("trufor_expert", "trufor"):
            out.append("trufor")
        elif tool in ("pim_expert", "pim"):
            out.append("pim")
        else:
            out.append(str(tool))
    return out


def _trace(record: dict) -> dict:
    path = record.get("trace_path")
    if not path:
        return {}
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / target
    if not target.exists():
        return {}
    trace = _load(target)
    final = trace.get("final_verdict") or {}
    metadata = trace.get("metadata") or {}
    counters = metadata.get("counters") or metadata
    return {
        "review": final.get("fast_real_check") or [],
        "hints": final.get("fast_local_evidence_hints") or [],
        "protocol_violations": counters.get("protocol_violations"),
        "format_failure_turns": counters.get("format_failure_turns"),
        "model_turn_count": counters.get("model_turn_count"),
    }


def _rows(path: Path) -> dict:
    out = {}
    for record in _load(path):
        calls = _calls(record)
        out[record["sample_id"]] = {
            "verdict": record.get("verdict"),
            "report": record.get("report"),
            "calls": calls,
            "first_tool": calls[0] if calls else None,
            "local_called": any(tool in ("trufor", "pim") for tool in calls),
            "expert_calls": record.get("expert_calls"),
            "elapsed_s": record.get("elapsed_s"),
            "correct": record.get("correct"),
            **_trace(record),
        }
    return out


def _metrics(rows: list[dict], side: str) -> dict:
    return {
        "n": len(rows),
        "correct": sum(row[side]["correct"] for row in rows),
        "fake": sum(row[side]["verdict"] == "Fake" for row in rows),
        "real": sum(row[side]["verdict"] == "Real" for row in rows),
        "abstain": sum(row[side]["verdict"] == "Uncertain" for row in rows),
        "first_local": sum(row[side]["first_tool"] in ("trufor", "pim")
                           for row in rows),
        "local_called": sum(row[side]["local_called"] for row in rows),
        "calls_total": sum(row[side]["expert_calls"] or 0 for row in rows),
        "calls_mean": round(
            sum(row[side]["expert_calls"] or 0 for row in rows) / len(rows), 2)
        if rows else 0,
        "elapsed_total": round(
            sum(row[side]["elapsed_s"] or 0 for row in rows), 1),
        "elapsed_mean": round(
            sum(row[side]["elapsed_s"] or 0 for row in rows) / len(rows), 2)
        if rows else 0,
        "first_tools": dict(Counter(row[side]["first_tool"] for row in rows)),
        "tools": dict(Counter(tool for row in rows
                              for tool in row[side]["calls"])),
        "review_sent": sum(bool(row[side].get("review")) for row in rows),
        "format_failure_turns": sum(
            row[side].get("format_failure_turns") or 0 for row in rows),
        "protocol_violations": sum(
            row[side].get("protocol_violations") or 0 for row in rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--a-records", type=Path, required=True)
    parser.add_argument("--b-records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = _load(args.samples)["samples"]
    a_rows = _rows(args.a_records)
    b_rows = _rows(args.b_records)
    rows = []
    for sample in samples:
        sid = sample["sample_id"]
        rows.append({
            **sample,
            "A": a_rows[sid],
            "B": b_rows[sid],
        })
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    groups = {key: [row for row in rows if row["group"] == key]
              for key in ("obvious", "subtle")}
    edited = {key: [row for row in group if row["edited"]]
              for key, group in groups.items()}
    auth = {key: [row for row in group if not row["edited"]]
            for key, group in groups.items()}
    ma = _metrics(rows, "A")
    mb = _metrics(rows, "B")
    lines = [
        "# §14.76 快判 A/B：无候选提示 vs 候选提示（10 对 AutoSplice）",
        "",
        "## 配置",
        "",
        "- A：`b6439b1`（§14.74，局部专家返回后无候选提示）；"
        "B：`a5b99fe`（§14.75，加入候选提示）。",
        "- 10 对 AutoSplice（5 明显 + 5 隐蔽），同源 authentic 对照；"
        "20 张 JPEG-q95，Base Qwen non-thinking、greedy；PROBE/TruFor/PIM；"
        "`fast_real_guard=False`，FIRST LOOK=false，LAST CHECK=false，同 cache。",
        "- 每张只输入一张图，模型自主首调、补测、结案。",
        "",
        "## 总览",
        "",
        "| 指标 | A | B |",
        "|---|---:|---:|",
        f"| 总体正确 | {ma['correct']}/20 | {mb['correct']}/20 |",
        f"| 编辑 Fake | {sum(row['A']['verdict'] == 'Fake' for row in rows if row['edited'])}/10 | "
        f"{sum(row['B']['verdict'] == 'Fake' for row in rows if row['edited'])}/10 |",
        f"| 真图误报 Fake | {sum(row['A']['verdict'] == 'Fake' for row in rows if not row['edited'])}/10 | "
        f"{sum(row['B']['verdict'] == 'Fake' for row in rows if not row['edited'])}/10 |",
        f"| 弃权 | {ma['abstain']}/20 | {mb['abstain']}/20 |",
        f"| 首调局部 | {ma['first_local']}/20 | {mb['first_local']}/20 |",
        f"| 实际调局部 | {ma['local_called']}/20 | {mb['local_called']}/20 |",
        f"| 调用总数/平均 | {ma['calls_total']}/{ma['calls_mean']} | "
        f"{mb['calls_total']}/{mb['calls_mean']} |",
        f"| 平均耗时 s | {ma['elapsed_mean']} | {mb['elapsed_mean']} |",
        f"| 总耗时 s | {ma['elapsed_total']} | {mb['elapsed_total']} |",
        f"| 格式失败轮 | {ma['format_failure_turns']} | "
        f"{mb['format_failure_turns']} |",
        "",
        "## 分组",
        "",
        "| 组 | 指标 | A | B |",
        "|---|---|---:|---:|",
    ]
    for key, label in (("obvious", "明显"), ("subtle", "隐蔽")):
        ea = _metrics(edited[key], "A")
        eb = _metrics(edited[key], "B")
        aa = _metrics(auth[key], "A")
        ab = _metrics(auth[key], "B")
        lines += [
            f"| {label}编辑 | 编辑 Fake | {ea['fake']}/5 | {eb['fake']}/5 |",
            f"| {label}编辑 | 首调局部 | {ea['first_local']}/5 | {eb['first_local']}/5 |",
            f"| {label}编辑 | 实际调局部 | {ea['local_called']}/5 | {eb['local_called']}/5 |",
            f"| {label}编辑 | 弃权 | {ea['abstain']}/5 | {eb['abstain']}/5 |",
            f"| {label}编辑 | 平均调用 | {ea['calls_mean']} | {eb['calls_mean']} |",
            f"| {label}编辑 | 平均耗时 s | {ea['elapsed_mean']} | {eb['elapsed_mean']} |",
            f"| {label}真图 | 误报 Fake | {aa['fake']}/5 | {ab['fake']}/5 |",
            f"| {label}真图 | 弃权 | {aa['abstain']}/5 | {ab['abstain']}/5 |",
        ]
    lines += ["", "## 逐图", "",
              "| 样本 | 组 | 真值 | A 最终/调用 | B 最终/调用 | 变化 |",
              "|---|---|---|---|---|---|"]
    for row in rows:
        a, b = row["A"], row["B"]
        if a["verdict"] == b["verdict"] and a["calls"] == b["calls"]:
            change = "无变化"
        elif a["verdict"] != b["verdict"]:
            change = "标签变化"
        else:
            change = "调用变化"
        lines.append(
            f"| {row['sample_id']} | {row['group']} | {row['ground_truth']} | "
            f"{a['verdict']} ({'→'.join(a['calls']) or '无'}) | "
            f"{b['verdict']} ({'→'.join(b['calls']) or '无'}) | {change} |")
    lines += ["", "## 挽回/忽略/新增误报", ""]
    recovered = [row for row in rows if row["edited"]
                 and row["A"]["verdict"] != "Fake"
                 and row["B"]["verdict"] == "Fake"]
    ignored = [row for row in rows if row["edited"]
               and row["B"]["verdict"] != "Fake"]
    new_fp = [row for row in rows if not row["edited"]
              and row["A"]["verdict"] != "Fake"
              and row["B"]["verdict"] == "Fake"]
    lines += [
        "- 挽回漏检：" + ("、".join(row["sample_id"] for row in recovered)
                         or "无"),
        "- B 仍忽略：" + ("、".join(row["sample_id"] for row in ignored)
                         or "无"),
        "- B 新增误报：" + ("、".join(row["sample_id"] for row in new_fp)
                          or "无"),
        "",
        "## 说明",
        "",
        "- 明显/隐蔽分组、配对关系和掩码只用于离线评分；模型每次只看到一张图。",
        "- 格式失败轮与协议违规从 trace metadata counters 汇总。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "fast_ab_pairs_analysis/1",
        "cases": len(rows),
        "output": str(out),
        "A": ma,
        "B": mb,
        "recovered": [row["sample_id"] for row in recovered],
        "ignored": [row["sample_id"] for row in ignored],
        "new_fp": [row["sample_id"] for row in new_fp],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
