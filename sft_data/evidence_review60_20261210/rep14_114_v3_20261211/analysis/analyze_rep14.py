#!/usr/bin/env python3
"""Compare the §14.114 16-sample arm with §14.113.4 full60 records."""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, "/tmp")
from analyze_60_compare import mask_data, iou_regions  # noqa: E402


def records(directory):
    data = json.load(open(Path(directory) / "records.json"))
    if isinstance(data, dict):
        return data
    return {row["sample_id"]: row for row in data}


def trace(record):
    return json.load(open(record["trace_path"]))


def final_parts(record):
    data = trace(record)
    verdict = data.get("final_verdict") or {}
    turns = [turn["value"] for turn in data.get("conversations", [])
             if turn.get("from") == "gpt"]
    last = turns[-1] if turns else ""
    reasoning = ""
    start = last.find("<reasoning>")
    end = last.find("</reasoning>")
    if start >= 0 and end > start:
        reasoning = last[start + len("<reasoning>"):end].strip()
    return {
        "trace": data,
        "verdict": verdict,
        "last": last,
        "reasoning": reasoning,
        "report": verdict.get("report") or record.get("report") or "",
        "synthesis": verdict.get("synthesis") or "",
    }


def metrics(rows, sample_map, old_rows=None):
    values = [r for r in rows if r["truth"] == "Real" or r["truth"] == "Fake"]
    real = [r for r in values if r["truth"] == "Real"]
    edited = [r for r in values if r["truth_local"] == "Tampered"]
    unedited = [r for r in values if r["truth_local"] != "Tampered"]
    ious = [r["iou"] for r in edited if isinstance(r["iou"], (int, float))]
    return {
        "n": len(values),
        "correct": sum(r["verdict"] == r["truth"] for r in values),
        "abstain": sum(r["verdict"] == "Uncertain" for r in values),
        "real_n": len(real),
        "real_correct": sum(r["verdict"] == "Real" for r in real),
        "real_fp": sum(r["verdict"] == "Fake" for r in real),
        "real_abstain": sum(r["verdict"] == "Uncertain" for r in real),
        "fake_n": len(values) - len(real),
        "fake_detected": sum(r["truth"] == "Fake" and r["verdict"] == "Fake"
                             for r in values),
        "local_edited_n": len(edited),
        "local_tampered": sum(r["local"] == "Tampered" for r in edited),
        "local_abstain": sum(r["local"] == "Uncertain" for r in edited),
        "local_fp": sum(r["local"] == "Tampered" for r in unedited),
        "iou": round(statistics.mean(ious), 4) if ious else None,
        "calls": sum(int(r["calls"] or 0) for r in values),
        "model_turns": sum(int(r["model_turns"] or 0) for r in values),
        "elapsed_s": round(sum(float(r["elapsed_s"] or 0) for r in values), 1),
    }


def note_stats(record, marker):
    data = trace(record)
    values = [turn["value"] for turn in data.get("conversations", [])
              if turn.get("from") == "user" and marker in turn["value"]]
    return {
        "count": len(values),
        "characters": [len(value) for value in values],
        "mean": round(statistics.mean([len(v) for v in values]), 1)
        if values else 0,
        "max": max((len(v) for v in values), default=0),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", required=True)
    parser.add_argument("--old-dir", required=True)
    parser.add_argument("--samples", default="/tmp/samples_rep16.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    sample_map = {
        item["sample_id"]: item
        for item in json.load(open(args.samples))["samples"]
    }
    old_records = records(args.old_dir)
    new_records = records(args.new_dir)
    rows = []
    for sid, sample in sample_map.items():
        old = old_records[sid]
        new = new_records[sid]
        old_parts = final_parts(old)
        new_parts = final_parts(new)
        mask = mask_data(sample)
        new_iou = (iou_regions(new_parts["verdict"].get("suspicious_regions"), mask)
                   if sample["local_manipulation"] == "Tampered" else None)
        old_iou = (iou_regions(old_parts["verdict"].get("suspicious_regions"), mask)
                   if sample["local_manipulation"] == "Tampered" else None)
        rows.append({
            "sample_id": sid,
            "dataset": sample["dataset"],
            "truth": sample["label"],
            "truth_local": sample["local_manipulation"],
            "old_verdict": old_parts["verdict"].get("verdict") or old.get("verdict"),
            "old_local": old_parts["verdict"].get("local_manipulation")
            or old.get("local_manipulation"),
            "new_verdict": new_parts["verdict"].get("verdict") or new.get("verdict"),
            "new_local": new_parts["verdict"].get("local_manipulation")
            or new.get("local_manipulation"),
            "old_calls": old.get("expert_calls"),
            "new_calls": new.get("expert_calls"),
            "old_order": old.get("executed_order"),
            "new_order": new.get("executed_order"),
            "old_turns": old.get("model_turns"),
            "new_turns": new.get("model_turns"),
            "old_elapsed": old.get("elapsed_s"),
            "new_elapsed": new.get("elapsed_s"),
            "old_checks": [c.get("kind") for c in
                           (old_parts["verdict"].get("last_check_checks") or [])],
            "new_checks": [c.get("kind") for c in
                           (new_parts["verdict"].get("last_check_checks") or [])],
            "old_regions": old_parts["verdict"].get("suspicious_regions") or [],
            "new_regions": new_parts["verdict"].get("suspicious_regions") or [],
            "old_iou": round(old_iou, 4) if isinstance(old_iou, (int, float)) else None,
            "new_iou": round(new_iou, 4) if isinstance(new_iou, (int, float)) else None,
            "old_report": old_parts["report"],
            "new_report": new_parts["report"],
            "old_synthesis": old_parts["synthesis"],
            "new_synthesis": new_parts["synthesis"],
            "old_reasoning": old_parts["reasoning"],
            "new_reasoning": new_parts["reasoning"],
            "verdict": new_parts["verdict"].get("verdict") or new.get("verdict"),
            "local": new_parts["verdict"].get("local_manipulation")
            or new.get("local_manipulation"),
            "calls": new.get("expert_calls"),
            "model_turns": new.get("model_turns"),
            "elapsed_s": new.get("elapsed_s"),
            "old_hint": note_stats(old, "深判局部证据提示"),
            "new_hint": note_stats(new, "深判局部证据提示"),
            "old_status": note_stats(old, "本会话状态"),
            "new_status": note_stats(new, "本会话状态"),
            "new_feedback": [
                turn["value"] for turn in new_parts["trace"].get("conversations", [])
                if turn.get("from") == "user" and "LAST CHECK" in turn["value"]],
        })
        rows[-1]["iou"] = rows[-1]["new_iou"]
    new_metrics = metrics(rows, sample_map)
    old_metrics = metrics(rows, sample_map)
    # Recompute old metrics from old fields; keep row structure simple.
    old_rows = []
    for row in rows:
        old_rows.append(dict(
            row,
            verdict=row["old_verdict"],
            local=row["old_local"],
            calls=row["old_calls"],
            model_turns=row["old_turns"],
            elapsed_s=row["old_elapsed"],
            iou=row["old_iou"],
        ))
    old_metrics = metrics(old_rows, sample_map)
    old_metrics = {
        **old_metrics,
        "calls": sum(int(r["old_calls"] or 0) for r in rows),
        "model_turns": sum(int(r["old_turns"] or 0) for r in rows),
        "elapsed_s": round(sum(float(r["old_elapsed"] or 0) for r in rows), 1),
    }
    new_metrics = {
        **new_metrics,
        "calls": sum(int(r["new_calls"] or 0) for r in rows),
        "model_turns": sum(int(r["new_turns"] or 0) for r in rows),
        "elapsed_s": round(sum(float(r["new_elapsed"] or 0) for r in rows), 1),
    }

    changes = []
    for row in rows:
        old_correct = row["old_verdict"] == row["truth"]
        new_correct = row["new_verdict"] == row["truth"]
        if old_correct != new_correct:
            changes.append({
                "sample_id": row["sample_id"],
                "effect": "fixed" if new_correct else "worsened",
                "truth": row["truth"],
                "old": f"{row['old_verdict']}/{row['old_local']}",
                "new": f"{row['new_verdict']}/{row['new_local']}",
            })
        if row["old_verdict"] != row["new_verdict"]:
            changes.append({
                "sample_id": row["sample_id"],
                "effect": "verdict_changed",
                "truth": row["truth"],
                "old": f"{row['old_verdict']}/{row['old_local']}",
                "new": f"{row['new_verdict']}/{row['new_local']}",
            })

    checks = {}
    for row in rows:
        for kind in row["old_checks"]:
            checks.setdefault("old", {}).setdefault(kind, 0)
            checks["old"][kind] += 1
        for kind in row["new_checks"]:
            checks.setdefault("new", {}).setdefault(kind, 0)
            checks["new"][kind] += 1

    feedback = [value for row in rows for value in row["new_feedback"]]
    payload = {
        "schema": "rep14_114/1",
        "old_metrics": old_metrics,
        "new_metrics": new_metrics,
        "changes": changes,
        "checks": checks,
        "prompt": {
            "old_deep3_chars": 41654,
            "new_deep3_chars": 14410,
            "reduction_percent": round((1 - 14410 / 41654) * 100, 1),
            "old_hash": "c5236351e347a021",
            "new_hash": "01b7324d5cc803bd",
        },
        "hints": {
            "old_local_mean_chars": round(statistics.mean(
                [x for row in rows for x in row["old_hint"]["characters"]]), 1)
            if any(row["old_hint"]["characters"] for row in rows) else 0,
            "new_local_mean_chars": round(statistics.mean(
                [x for row in rows for x in row["new_hint"]["characters"]]), 1)
            if any(row["new_hint"]["characters"] for row in rows) else 0,
            "old_status_mean_chars": round(statistics.mean(
                [x for row in rows for x in row["old_status"]["characters"]]), 1)
            if any(row["old_status"]["characters"] for row in rows) else 0,
            "new_status_mean_chars": round(statistics.mean(
                [x for row in rows for x in row["new_status"]["characters"]]), 1)
            if any(row["new_status"]["characters"] for row in rows) else 0,
        },
        "feedback_count": len(feedback),
        "feedback_examples": feedback[:4],
        "rows": rows,
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    json.dump(payload, open(out / "report.json", "w"), ensure_ascii=False, indent=1)
    lines = [
        "# §14.114 代表 16 图对照",
        "",
        "## 指标",
        "",
        "| 指标 | §14.113.4 | §14.114 |",
        "|---|---:|---:|",
        f"| 总体判对 /16 | {old_metrics['correct']} | {new_metrics['correct']} |",
        f"| 总体弃权 | {old_metrics['abstain']} | {new_metrics['abstain']} |",
        f"| 真图判对 | {old_metrics['real_correct']}/{old_metrics['real_n']} | {new_metrics['real_correct']}/{new_metrics['real_n']} |",
        f"| 真图误报 | {old_metrics['real_fp']} | {new_metrics['real_fp']} |",
        f"| 真图弃权 | {old_metrics['real_abstain']} | {new_metrics['real_abstain']} |",
        f"| 局部 Tampered | {old_metrics['local_tampered']}/{old_metrics['local_edited_n']} | {new_metrics['local_tampered']}/{new_metrics['local_edited_n']} |",
        f"| 局部误报 | {old_metrics['local_fp']} | {new_metrics['local_fp']} |",
        f"| IoU | {old_metrics['iou']} | {new_metrics['iou']} |",
        f"| 专家调用 | {old_metrics['calls']} | {new_metrics['calls']} |",
        f"| 模型轮次 | {old_metrics['model_turns']} | {new_metrics['model_turns']} |",
        f"| 耗时 s | {old_metrics['elapsed_s']} | {new_metrics['elapsed_s']} |",
        "",
        "## 提示词",
        "",
        f"- 深判三专家系统提示：41654 → 14410 字符（-{payload['prompt']['reduction_percent']}%）",
        f"- 局部证据提示均值：{payload['hints']['old_local_mean_chars']} → {payload['hints']['new_local_mean_chars']} 字符",
        f"- 状态提示均值：{payload['hints']['old_status_mean_chars']} → {payload['hints']['new_status_mean_chars']} 字符",
        f"- LAST CHECK 反馈：{payload['feedback_count']} 条",
        "",
        "## 逐图",
        "",
        "| sample | truth | old | new | calls | checks |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| `{row['sample_id']}` | {row['truth']}/{row['truth_local']} "
            f"| {row['old_verdict']}/{row['old_local']} "
            f"| {row['new_verdict']}/{row['new_local']} "
            f"| {row['old_calls']}→{row['new_calls']} "
            f"| {','.join(row['old_checks']) or '—'}→{','.join(row['new_checks']) or '—'} |")
    lines += ["", "## 改判", ""]
    for change in changes:
        lines.append(
            f"- {change['effect']}: `{change['sample_id']}` "
            f"{change['old']} → {change['new']}")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "old_metrics": old_metrics,
        "new_metrics": new_metrics,
        "checks": checks,
        "prompt": payload["prompt"],
        "hints": payload["hints"],
        "feedback_count": payload["feedback_count"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
