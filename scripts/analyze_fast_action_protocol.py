#!/usr/bin/env python3
"""§14.71 fast action protocol vs §14.70 gate fix (same 12 images)."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _norm_calls(record: dict) -> list[str]:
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


def _trace_counters(record: dict) -> dict:
    trace_path = record.get("trace_path")
    if not trace_path:
        return {}
    path = Path(trace_path)
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        return {}
    metadata = (_load(path).get("metadata") or {})
    counters = metadata.get("counters") or metadata
    return {
        "protocol_violations": counters.get("protocol_violations"),
        "format_failure_turns": counters.get("format_failure_turns"),
        "model_turn_count": counters.get("model_turn_count"),
    }


def _parse(path: Path) -> dict:
    rows = {}
    for record in _load(path):
        calls = _norm_calls(record)
        counters = _trace_counters(record)
        rows[record["sample_id"]] = {
            "verdict": record.get("verdict"),
            "report": record.get("report"),
            "calls": calls,
            "first_tool": calls[0] if calls else None,
            "expert_calls": record.get("expert_calls"),
            "elapsed_s": record.get("elapsed_s"),
            "correct": record.get("correct"),
            "one_call_correct": record.get("one_call_correct"),
            "local_called": any(tool in ("trufor", "pim") for tool in calls),
            "trace_path": record.get("trace_path"),
            **counters,
        }
    return rows


def _metrics(rows: list[dict], side: str) -> dict:
    edited = [row for row in rows if row["edited"]]
    unedited = [row for row in rows if not row["edited"] and row["truth"] == "Real"]
    counters = [row[side].get("protocol_violations") or 0 for row in rows]
    format_turns = [row[side].get("format_failure_turns") or 0 for row in rows]
    model_turns = [row[side].get("model_turn_count") or 0 for row in rows]
    return {
        "correct": sum(row[side]["correct"] for row in rows),
        "edited_fake": sum(row[side]["verdict"] == "Fake" for row in edited),
        "edited_n": len(edited),
        "unedited_fp": sum(row[side]["verdict"] == "Fake" for row in unedited),
        "unedited_n": len(unedited),
        "abstain": sum(row[side]["verdict"] == "Uncertain" for row in rows),
        "one_call_correct": sum(row[side]["one_call_correct"] for row in rows),
        "local_called": sum(row[side]["local_called"] for row in rows),
        "calls_mean": round(sum(row[side]["expert_calls"] or 0 for row in rows)
                            / len(rows), 2),
        "calls_total": sum(row[side]["expert_calls"] or 0 for row in rows),
        "elapsed_mean": round(sum(row[side]["elapsed_s"] or 0 for row in rows)
                              / len(rows), 2),
        "elapsed_total": round(sum(row[side]["elapsed_s"] or 0 for row in rows), 1),
        "model_turns_mean": round(sum(model_turns) / len(rows), 2),
        "protocol_violations": sum(counters),
        "format_failure_turns": sum(format_turns),
        "first_tools": dict(Counter(row[side]["first_tool"] for row in rows)),
        "tools": dict(Counter(tool for row in rows
                              for tool in row[side]["calls"])),
    }


def _change(prev: dict, new: dict) -> str:
    if prev["verdict"] == new["verdict"] and prev["calls"] == new["calls"]:
        return "无变化"
    if prev["verdict"] == new["verdict"]:
        if new["calls"] == prev["calls"][:len(new["calls"])]:
            return "补测减少"
        if new["calls"][:len(prev["calls"])] == prev["calls"]:
            return "补测增加"
        return "调用变化"
    return "标签变化"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--prev-records", type=Path, required=True)
    parser.add_argument("--new-records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    samples = _load(args.samples)["samples"]
    prev_rows = _parse(args.prev_records)
    new_rows = _parse(args.new_records)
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
            "prev": prev_rows[sid],
            "new": new_rows[sid],
            "change": _change(prev_rows[sid], new_rows[sid]),
        })
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    p = _metrics(rows, "prev")
    n = _metrics(rows, "new")
    lines = [
        "# §14.71 快判动作协议 12 图复跑（14.70 → 动作语义）",
        "",
        "## 配置",
        "",
        "- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；"
        "Base Qwen3-VL-8B-Instruct、non-thinking、greedy、三专家、同 cache、"
        "FIRST LOOK=false、LAST CHECK=false，从原图自主调用。",
        "- 上一版：`48ba2e9`（§14.70 门控/账本修复）；本版：动作语义协议，"
        "删除 `<closing>`/`<closing_reason>` 及门控重试。",
        "- 快判只评总体标签；未编辑真实图以 overall Fake 计误报。",
        "",
        "## 总览",
        "",
        "| 指标 | §14.70 | §14.71 |",
        "|---|---|---|",
        f"| 总体正确 | {p['correct']}/12 | {n['correct']}/12 |",
        f"| 编辑图判 Fake | {p['edited_fake']}/{p['edited_n']} | "
        f"{n['edited_fake']}/{n['edited_n']} |",
        f"| 未编辑真实图误报 Fake | {p['unedited_fp']}/{p['unedited_n']} | "
        f"{n['unedited_fp']}/{n['unedited_n']} |",
        f"| 弃权 | {p['abstain']}/12 | {n['abstain']}/12 |",
        f"| 一次调用判对 | {p['one_call_correct']}/12 | "
        f"{n['one_call_correct']}/12 |",
        f"| 调用局部专家 | {p['local_called']}/12 | {n['local_called']}/12 |",
        f"| 专家调用总数 / 平均 | {p['calls_total']} / {p['calls_mean']} | "
        f"{n['calls_total']} / {n['calls_mean']} |",
        f"| 平均模型轮数 | {p['model_turns_mean']} | {n['model_turns_mean']} |",
        f"| 平均耗时 s | {p['elapsed_mean']} | {n['elapsed_mean']} |",
        f"| 总耗时 s | {p['elapsed_total']} | {n['elapsed_total']} |",
        f"| 首调 probe/pim/trufor | "
        f"{p['first_tools'].get('probe', 0)}/"
        f"{p['first_tools'].get('pim', 0)}/"
        f"{p['first_tools'].get('trufor', 0)} | "
        f"{n['first_tools'].get('probe', 0)}/"
        f"{n['first_tools'].get('pim', 0)}/"
        f"{n['first_tools'].get('trufor', 0)} |",
        f"| probe/trufor/pim 调用 | "
        f"{p['tools'].get('probe', 0)}/{p['tools'].get('trufor', 0)}/"
        f"{p['tools'].get('pim', 0)} | "
        f"{n['tools'].get('probe', 0)}/{n['tools'].get('trufor', 0)}/"
        f"{n['tools'].get('pim', 0)} |",
        f"| 协议违规 / 格式失败轮 | {p['protocol_violations']} / "
        f"{p['format_failure_turns']} | {n['protocol_violations']} / "
        f"{n['format_failure_turns']} |",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 | §14.70 | §14.71 | 变化 |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        def fmt(side):
            x = row[side]
            return (f"{x['verdict']} ({'→'.join(x['calls']) or '无'}, "
                    f"{x['elapsed_s']}s)")
        lines.append(
            f"| {row['sample_id']} | {row['truth']} | {fmt('prev')} | "
            f"{fmt('new')} | {row['change']} |")
    lines += ["", "## 逐图说明", ""]
    for row in rows:
        lines.append(f"### {row['sample_id']}")
        lines.append(f"- 类别/真值：{row['class']} / {row['truth']}；"
                     f"{row['note'] or ''}")
        for label, side in (("§14.70", "prev"), ("§14.71", "new")):
            x = row[side]
            lines.append(f"- {label}：{x['verdict']}；calls={x['calls']}；"
                         f"{x['elapsed_s']}s；{x['report']}")
        lines.append(f"- 变化：{row['change']}")
        lines.append("")
    lines += [
        "## 说明",
        "",
        "- “一次调用判对”= 总体正确且只调用一个专家。",
        "- 协议违规/格式失败轮从 trace metadata counters 汇总；"
        "用于确认动作协议是否仍触发格式纠正。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "fast_action_protocol_analysis/1",
        "cases": len(rows),
        "output": str(out),
        "prev": p,
        "new": n,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
