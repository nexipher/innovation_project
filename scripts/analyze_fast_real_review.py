#!/usr/bin/env python3
"""§14.72 fixed Real review vs §14.71 action protocol (same 12 images)."""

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


def _trace_view(record: dict) -> dict:
    trace_path = record.get("trace_path")
    if not trace_path:
        return {}
    path = Path(trace_path)
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        return {}
    trace = _load(path)
    final = trace.get("final_verdict") or {}
    metadata = trace.get("metadata") or {}
    checks = final.get("fast_real_check") or metadata.get(
        "fast_real_guard_checks") or []
    counters = metadata.get("counters") or metadata
    return {
        "review_checks": checks,
        "review_sent": bool(checks),
        "review_actions": [check.get("review_action") for check in checks],
        "review_after": [check.get("after_check") for check in checks],
        "review_fallback": [check.get("fallback") for check in checks],
        "protocol_violations": counters.get("protocol_violations"),
        "format_failure_turns": counters.get("format_failure_turns"),
        "model_turn_count": counters.get("model_turn_count"),
    }


def _parse(path: Path) -> dict:
    rows = {}
    for record in _load(path):
        calls = _norm_calls(record)
        trace = _trace_view(record)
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
            **trace,
        }
    return rows


def _metrics(rows: list[dict], side: str) -> dict:
    edited = [row for row in rows if row["edited"]]
    unedited = [row for row in rows if not row["edited"] and row["truth"] == "Real"]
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
        "first_tools": dict(Counter(row[side]["first_tool"] for row in rows)),
        "tools": dict(Counter(tool for row in rows
                              for tool in row[side]["calls"])),
        "review_sent": sum(bool(row[side].get("review_sent")) for row in rows),
        "review_actions": dict(Counter(
            action for row in rows
            for action in (row[side].get("review_actions") or [])
            if action)),
        "review_after": dict(Counter(
            after for row in rows
            for after in (row[side].get("review_after") or [])
            if after)),
        "protocol_violations": sum(row[side].get("protocol_violations") or 0
                                   for row in rows),
        "format_failure_turns": sum(row[side].get("format_failure_turns") or 0
                                    for row in rows),
    }


def _review_outcome(row: dict) -> str:
    new = row["new"]
    calls = new["calls"]
    followup = len(calls) > 1
    actions = new.get("review_actions") or []
    if not new.get("review_sent"):
        outcome = "未触发复核"
    elif new["verdict"] == "Fake":
        outcome = "补测后判对" if followup else "直接判 Fake"
    elif new["verdict"] == "Real":
        outcome = "补测后仍判 Real" if followup else "坚持 Real"
    elif new["verdict"] == "Uncertain":
        outcome = "补测后弃权" if followup else "复核后弃权"
    else:
        outcome = "其他"
    return outcome, followup, actions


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
        })
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_image.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    p = _metrics(rows, "prev")
    n = _metrics(rows, "new")
    # The five edited images that submitted Real on low PROBE alone in §14.71.
    low_edited = [
        row for row in rows
        if row["edited"] and row["truth"] == "Fake"
        and row["prev"]["verdict"] == "Uncertain"
        and row["prev"]["calls"] == ["probe"]]
    lines = [
        "# §14.72 快判固定 Real 复核 12 图复跑（14.71 → 固定复核）",
        "",
        "## 配置",
        "",
        "- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；"
        "Base Qwen3-VL-8B-Instruct、non-thinking、greedy、三专家、同 cache、"
        "FIRST LOOK=false、LAST CHECK=false，`fast_real_guard=False`。",
        "- 上一版：`32e4232`（§14.71 动作语义协议）；本版：固定 Real 复核，"
        "与 FIRST LOOK / LAST CHECK 开关无关。",
        "- 快判只评总体标签；未编辑真实图以 overall Fake 计误报。",
        "",
        "## 总览",
        "",
        "| 指标 | §14.71 | §14.72 |",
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
        f"| 触发 Real 复核 | {p['review_sent']}/12 | {n['review_sent']}/12 |",
        f"| 复核动作 | {p['review_actions']} | {n['review_actions']} |",
        f"| 复核结果标记 | {p['review_after']} | {n['review_after']} |",
        f"| 协议违规 / 格式失败轮 | {p['protocol_violations']} / "
        f"{p['format_failure_turns']} | {n['protocol_violations']} / "
        f"{n['format_failure_turns']} |",
        "",
        "## 此前仅凭低 PROBE 提交 Real 的 5 张编辑图",
        "",
        "| 样本 | §14.71 | §14.72 标签 | §14.72 调用 | 复核动作 | 结果 |",
        "|---|---|---|---|---|---|",
    ]
    for row in low_edited:
        outcome, followup, actions = _review_outcome(row)
        lines.append(
            f"| {row['sample_id']} | {row['prev']['verdict']} | "
            f"{row['new']['verdict']} | "
            f"{'→'.join(row['new']['calls']) or '无'} | "
            f"{', '.join(a for a in actions if a) or '—'} | {outcome} |")
    lines += [
        "",
        f"- 其中实际补测（出现第二次专家调用）："
        f"{sum(1 for row in low_edited if _review_outcome(row)[1])}/5。",
        f"- 补测后判对（Fake）："
        f"{sum(1 for row in low_edited if _review_outcome(row)[0] == '补测后判对')}/5。",
        f"- 仍判 Real："
        f"{sum(1 for row in low_edited if row['new']['verdict'] == 'Real')}/5。",
        "",
        "## 重点样本",
        "",
        "| 样本 | §14.71 | §14.72 | 调用 | 耗时 |",
        "|---|---|---|---|---|",
    ]
    for sample_id in (
            "columbia__canong3_canonxt_sub_12__edited",
            "genimage__midjourney__165"):
        row = next(item for item in rows if item["sample_id"] == sample_id)
        lines.append(
            f"| {sample_id} | {row['prev']['verdict']} | "
            f"{row['new']['verdict']} | "
            f"{'→'.join(row['new']['calls']) or '无'} | "
            f"{row['new']['elapsed_s']}s |")
    lines += [
        "",
        "## 逐图",
        "",
        "| 样本 | 真值 | §14.71 | §14.72 | 复核动作 | 结果 |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        outcome, _followup, actions = _review_outcome(row)
        lines.append(
            f"| {row['sample_id']} | {row['truth']} | "
            f"{row['prev']['verdict']} "
            f"({('→'.join(row['prev']['calls'])) or '无'}) | "
            f"{row['new']['verdict']} "
            f"({('→'.join(row['new']['calls'])) or '无'}, "
            f"{row['new']['elapsed_s']}s) | "
            f"{', '.join(a for a in actions if a) or '—'} | {outcome} |")
    lines += [
        "",
        "## 说明",
        "",
        "- “补测”指 Real 复核后出现第二次专家调用；“补测后判对”指最终总体 Fake。",
        "- 复核动作来自 trace 的 `fast_real_check[].review_action`；"
        "`verdict` 表示模型在复核轮直接给出裁决，`call` 表示发起合法调用，"
        "`no_legal_action` 表示复核轮没有合法动作并按预复核 Real 采纳。",
        "- 协议违规/格式失败轮从 trace metadata counters 汇总。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "schema": "fast_real_review_analysis/1",
        "cases": len(rows),
        "output": str(out),
        "prev": p,
        "new": n,
        "low_edited": [
            {"sample_id": row["sample_id"],
             "prev": row["prev"]["verdict"],
             "new": row["new"]["verdict"],
             "calls": row["new"]["calls"],
             "review_actions": row["new"].get("review_actions"),
             "outcome": _review_outcome(row)[0]}
            for row in low_edited],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
