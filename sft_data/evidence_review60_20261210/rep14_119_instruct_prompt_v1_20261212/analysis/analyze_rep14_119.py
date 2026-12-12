#!/usr/bin/env python3
"""§14.117 four-arm comparison: A/B/C Instruct, D Thinking."""
import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_60_compare import mask_data, iou_regions  # noqa: E402

LOCAL_TOOLS = {"trufor", "pim"}
TOOLS = ("probe", "trufor", "pim")


def load_records(directory):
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
    return {"trace": data, "verdict": verdict, "last": last}


def valid_local_measurement(record):
    return bool(record.get("trufor_score") is not None
                or record.get("pim_map_stats"))


def local_signal(record):
    trufor = record.get("trufor_score")
    pim = record.get("pim_map_stats") or {}
    peak = pim.get("anomaly_peak")
    fraction = pim.get("high_response_fraction")
    strong_trufor = isinstance(trufor, (int, float)) and trufor >= 0.6
    strong_pim = (isinstance(peak, (int, float)) and peak >= 0.8
                  and isinstance(fraction, (int, float)) and fraction >= 0.005)
    return bool(strong_trufor or strong_pim), {
        "trufor_score": trufor,
        "pim_peak": peak,
        "pim_high_fraction": fraction,
        "strong": bool(strong_trufor or strong_pim),
    }


def review_summary(record):
    rows = record.get("last_check_checks") or []
    closure = [row for row in rows if row.get("kind") == "closure_review"]
    return {
        "total": len(rows),
        "closure": len(closure),
        "retest": sum(row.get("after_check") == "called" for row in closure),
        "explain": sum(row.get("after_check") ==
                       "concluded_without_new_measurement" for row in closure),
        "kinds": [row.get("kind") for row in rows],
        "after": [row.get("after_check") for row in closure],
    }


def row_for(record, sample):
    parts = final_parts(record)
    verdict = (parts["verdict"].get("verdict")
               or record.get("verdict") or "Uncertain")
    local = (parts["verdict"].get("local_manipulation")
             or record.get("local_manipulation") or "Uncertain")
    order = record.get("executed_order") or []
    iou = None
    if sample["local_manipulation"] == "Tampered":
        iou = iou_regions(parts["verdict"].get("suspicious_regions"),
                          mask_data(sample))
    strong, signal = local_signal(record)
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample["dataset"],
        "truth": sample["label"],
        "truth_local": sample["local_manipulation"],
        "verdict": verdict,
        "local": local,
        "verdict_summary": f"{verdict}/{local}",
        "inference_status": (record.get("inference_status")
                             or parts["verdict"].get("inference_status")),
        "halting_reason": record.get("halting_reason"),
        "timed_out": bool(record.get("timed_out")
                           or parts["verdict"].get("inference_status") == "timeout"),
        "inference_failed": bool(
            record.get("inference_failed")
            or parts["verdict"].get("inference_status") == "failed"),
        "thinking_truncated_calls": record.get(
            "thinking_truncated_calls", 0),
        "repetition_suspected_calls": record.get(
            "repetition_suspected_calls", 0),
        "calls": int(record.get("expert_calls") or 0),
        "order": order,
        "path": "→".join(order) or "—",
        "first_tool": order[0] if order else None,
        "tool_calls": {tool: tool in order for tool in TOOLS},
        "both_local": LOCAL_TOOLS.issubset(set(order)),
        "pim_after_trufor": (
            "pim" in order and "trufor" in order
            and order.index("pim") > order.index("trufor")),
        "local_measured": valid_local_measurement(record),
        "strong_local_signal": strong,
        "signal": signal,
        "iou": round(iou, 4) if isinstance(iou, (int, float)) else None,
        "turns": int(record.get("model_turns") or 0),
        "elapsed": float(record.get("elapsed_s") or 0),
        "review": review_summary(record),
        "region_count": len(parts["verdict"].get("suspicious_regions") or []),
        "generated_tokens": record.get("generated_tokens"),
        "thinking_chars": record.get("thinking_chars"),
        "final_chars": record.get("final_chars"),
        "truncated_calls": record.get("truncated_calls"),
        "format_retries": record.get("format_retries"),
        "protocol_violations": record.get("protocol_violations"),
        "peak_vram_gb": record.get("peak_vram_gb"),
        "report": parts["verdict"].get("report") or record.get("report") or "",
        "trace_path": record.get("trace_path"),
    }


def metrics(rows):
    values = list(rows)
    real = [r for r in values if r["truth"] == "Real"]
    edited = [r for r in values if r["truth_local"] == "Tampered"]
    unedited = [r for r in values if r["truth_local"] != "Tampered"]
    ious = [r["iou"] for r in edited if isinstance(r["iou"], (int, float))]
    distribution = collections.Counter(r["calls"] for r in values)
    tool_calls = {tool: sum(r["tool_calls"][tool] for r in values)
                  for tool in TOOLS}
    first_calls = {tool: sum(r["first_tool"] == tool for r in values)
                   for tool in TOOLS}
    generated = [r["generated_tokens"] for r in values
                 if isinstance(r["generated_tokens"], (int, float))]
    thinking = [r["thinking_chars"] for r in values
                if isinstance(r["thinking_chars"], (int, float))]
    final_chars = [r["final_chars"] for r in values
                   if isinstance(r["final_chars"], (int, float))]
    vram = [r["peak_vram_gb"] for r in values
            if isinstance(r["peak_vram_gb"], (int, float))]
    return {
        "n": len(values),
        "correct": sum(r["verdict"] == r["truth"] for r in values),
        "abstain": sum(r["verdict"] == "Uncertain" for r in values),
        "model_abstain": sum(
            r["verdict"] == "Uncertain"
            and not r["timed_out"] and not r["inference_failed"]
            and r.get("halting_reason") != "format_failure"
            for r in values),
        "timeout_samples": sum(r["timed_out"] for r in values),
        "inference_failed_samples": sum(r["inference_failed"] for r in values),
        "format_failure_samples": sum(
            r.get("halting_reason") == "format_failure" for r in values),
        "thinking_truncated_calls": sum(
            int(r["thinking_truncated_calls"] or 0) for r in values),
        "repetition_suspected_calls": sum(
            int(r["repetition_suspected_calls"] or 0) for r in values),
        "real_n": len(real),
        "real_correct": sum(r["verdict"] == "Real" for r in real),
        "real_fp": sum(r["verdict"] == "Fake" for r in real),
        "real_abstain": sum(r["verdict"] == "Uncertain" for r in real),
        "fake_n": len(values) - len(real),
        "fake_detected": sum(r["truth"] == "Fake" and r["verdict"] == "Fake"
                             for r in values),
        "edited_n": len(edited),
        "local_tampered": sum(r["local"] == "Tampered" for r in edited),
        "local_not_tampered": sum(r["local"] == "Not tampered"
                                  for r in edited),
        "local_abstain": sum(r["local"] == "Uncertain" for r in edited),
        "local_fp": sum(r["local"] == "Tampered" for r in unedited),
        "unedited_n": len(unedited),
        "iou": round(statistics.mean(ious), 4) if ious else None,
        "calls": sum(r["calls"] for r in values),
        "call_distribution": dict(sorted(distribution.items())),
        "mean_calls": round(statistics.mean([r["calls"] for r in values]), 2),
        "tool_calls": tool_calls,
        "first_calls": first_calls,
        "both_local": sum(r["both_local"] for r in values),
        "pim_after_trufor": sum(r["pim_after_trufor"] for r in values),
        "pim_edited_n": sum(r["tool_calls"]["pim"] for r in edited),
        "pim_edited_tampered": sum(
            r["tool_calls"]["pim"] and r["local"] == "Tampered"
            for r in edited),
        "pim_unedited_n": sum(r["tool_calls"]["pim"] for r in unedited),
        "pim_unedited_fp": sum(
            r["tool_calls"]["pim"] and r["local"] == "Tampered"
            for r in unedited),
        "both_local_edited_tampered": sum(
            r["both_local"] and r["local"] == "Tampered" for r in edited),
        "local_coverage": sum(r["local_measured"] for r in values),
        "local_coverage_edited": sum(r["local_measured"] for r in edited),
        "local_coverage_unedited": sum(r["local_measured"] for r in unedited),
        "turns": sum(r["turns"] for r in values),
        "elapsed": round(sum(r["elapsed"] for r in values), 1),
        "reviews": sum(r["review"]["total"] for r in values),
        "closure_reviews": sum(r["review"]["closure"] for r in values),
        "closure_retest": sum(r["review"]["retest"] for r in values),
        "closure_explain": sum(r["review"]["explain"] for r in values),
        "generated_tokens": sum(generated) if generated else None,
        "thinking_chars": sum(thinking) if thinking else None,
        "final_chars": sum(final_chars) if final_chars else None,
        "truncated_calls": (sum(r["truncated_calls"] for r in values)
                            if values and values[0]["truncated_calls"]
                            is not None else None),
        "format_retries": (sum(r["format_retries"] for r in values)
                           if values and values[0]["format_retries"]
                           is not None else None),
        "protocol_violations": (
            sum(r["protocol_violations"] for r in values)
            if values and values[0]["protocol_violations"] is not None
            else None),
        "peak_vram_gb": max(vram) if vram else None,
        "mean_generated_tokens": (round(statistics.mean(generated), 1)
                                  if generated else None),
        "mean_final_chars": (round(statistics.mean(final_chars), 1)
                             if final_chars else None),
    }


def failure_type(row):
    if row["truth_local"] != "Tampered" or row["local"] == "Tampered":
        return None
    if not row["local_measured"]:
        return "no_local_measurement"
    if row["strong_local_signal"]:
        return "model_failed_to_adopt"
    return "expert_negative"


def effect(old, new, truth):
    old_ok, new_ok = old == truth, new == truth
    if old_ok and not new_ok:
        return "worsened"
    if new_ok and not old_ok:
        return "fixed"
    if old != new:
        return "changed"
    return "same"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--a-dir", required=True)
    parser.add_argument("--b-dir", required=True)
    parser.add_argument("--c-dir", required=True)
    parser.add_argument("--d-dir", required=True)
    parser.add_argument("--samples", default="/tmp/samples_rep16.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    sample_map = {item["sample_id"]: item
                  for item in json.load(open(args.samples))["samples"]}
    dirs = {"A": args.a_dir, "B": args.b_dir, "C": args.c_dir,
            "D": args.d_dir}
    records = {arm: load_records(path) for arm, path in dirs.items()}
    rows = {arm: [] for arm in records}
    by_arm = {arm: {} for arm in records}
    for sid, sample in sample_map.items():
        for arm, data in records.items():
            row = row_for(data[sid], sample)
            rows[arm].append(row)
            by_arm[arm][sid] = row
    metrics_by_arm = {arm: metrics(rows[arm]) for arm in rows}
    edits = []
    for sid, sample in sample_map.items():
        if sample["local_manipulation"] != "Tampered":
            continue
        entry = {"sample_id": sid}
        for arm in "ABCD":
            row = by_arm[arm][sid]
            entry[arm] = {
                "verdict": row["verdict"], "local": row["local"],
                "path": row["path"], "review": row["review"],
                "iou": row["iou"], "failure": failure_type(row),
                "strong_signal": row["strong_local_signal"],
                "signal": row["signal"],
            }
        edits.append(entry)
    changes = []
    for sid, sample in sample_map.items():
        item = {"sample_id": sid,
                "truth": f"{sample['label']}/{sample['local_manipulation']}"}
        for arm in "ABCD":
            item[arm] = by_arm[arm][sid]["verdict_summary"]
            item[f"{arm}_calls"] = by_arm[arm][sid]["calls"]
            item[f"{arm}_path"] = by_arm[arm][sid]["path"]
            item[f"{arm}_review"] = by_arm[arm][sid]["review"]
        item["D_vs_C"] = effect(by_arm["C"][sid]["verdict"],
                                by_arm["D"][sid]["verdict"],
                                sample["label"])
        item["D_vs_A"] = effect(by_arm["A"][sid]["verdict"],
                                by_arm["D"][sid]["verdict"],
                                sample["label"])
        changes.append(item)
    failure_counts = {
        arm: dict(collections.Counter(
            entry[arm]["failure"] for entry in edits if entry[arm]["failure"]))
        for arm in "ABCD"
    }
    payload = {
        "schema": "rep14_116/1",
        "metrics": metrics_by_arm,
        "failure_counts": failure_counts,
        "edited": edits,
        "changes": changes,
        "dirs": dirs,
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    json.dump(payload, open(out / "report.json", "w"),
              ensure_ascii=False, indent=1)

    def fmt(value):
        return "—" if value is None else str(value)

    lines = [
        "# §14.119 Instruct 局部提示改写对照",
        "",
        "## 指标",
        "",
        "| 指标 | A §14.113.4 | B §14.114 | C §14.115 | R §14.119 Instruct rewrite |",
        "|---|---:|---:|---:|---:|",
    ]
    keys = [
        ("总体判对 /16", "correct"), ("总体弃权", "abstain"),
        ("真图判对 /4", "real_correct"), ("真图误报", "real_fp"),
        ("真图弃权", "real_abstain"), ("Fake 检出 /12", "fake_detected"),
        ("局部 Tampered /8", "local_tampered"),
        ("局部 Not tampered /8", "local_not_tampered"),
        ("局部弃权 /8", "local_abstain"), ("局部误报 /8", "local_fp"),
        ("IoU（8 编辑图）", "iou"), ("专家调用", "calls"),
        ("模型轮次", "turns"), ("LAST CHECK 总数", "reviews"),
        ("closure_review", "closure_reviews"),
        ("closure 补测", "closure_retest"),
        ("closure 解释结案", "closure_explain"),
        ("局部覆盖 /16", "local_coverage"),
        ("PROBE 调用/首调", "probe"),
        ("TruFor 调用/首调", "trufor"),
        ("PIM 调用/首调", "pim"),
        ("双局部专家样本", "both_local"),
        ("PIM 在 TruFor 后", "pim_after_trufor"),
        ("编辑图 PIM / 其中 Tampered", "pim_edited"),
        ("未编辑图 PIM / 其中误报", "pim_unedited"),
        ("双局部且编辑 Tampered", "both_local_edited_tampered"),
        ("生成 token 总量", "generated_tokens"),
        ("Thinking 字符总量", "thinking_chars"),
        ("正式回答字符总量", "final_chars"),
        ("截断调用", "truncated_calls"),
        ("格式重试", "format_retries"),
        ("协议违规", "protocol_violations"),
        ("峰值显存 GB", "peak_vram_gb"),
        ("耗时 s", "elapsed"),
    ]
    for label, key in keys:
        cells = []
        for arm in "ABCD":
            metric = metrics_by_arm[arm]
            if key in ("probe", "trufor", "pim"):
                calls = metric["tool_calls"][key]
                first = metric["first_calls"][key]
                cells.append(f"{calls}/{first}")
            elif key == "pim_edited":
                cells.append(f"{metric['pim_edited_n']}/"
                             f"{metric['pim_edited_tampered']}")
            elif key == "pim_unedited":
                cells.append(f"{metric['pim_unedited_n']}/"
                             f"{metric['pim_unedited_fp']}")
            else:
                cells.append(fmt(metric.get(key)))
        lines.append("| " + label + " | " + " | ".join(cells) + " |")
    lines += ["", "## 专家调用数分布", "",
              "| 调用数 | A | B | C | D |", "|---:|---:|---:|---:|---:|"]
    for count in range(1, 4):
        lines.append("| " + str(count) + " | " + " | ".join(
            str(metrics_by_arm[arm]["call_distribution"].get(count, 0))
            for arm in "ABCD") + " |")
    lines += ["", "## 编辑图局部路径与失败类型", "",
              "| sample | A | B | C | D | D 路径 | D 失败 |",
              "|---|---|---|---|---|---|---|"]
    for entry in edits:
        cells = ["`" + entry["sample_id"] + "`"]
        for arm in "ABCD":
            cell = f"{entry[arm]['verdict']}/{entry[arm]['local']}"
            cells.append(cell)
        lines.append("| " + " | ".join(cells) + " | "
                     + entry["D"]["path"] + " | "
                     + (entry["D"]["failure"] or "—") + " |")
    lines += ["", "## 逐图四组裁决", "",
              "| sample | truth | A | B | C | D | D status | D vs C | calls A/B/C/D | D path |",
              "|---|---|---|---|---|---|---|---|---|"]
    for item in changes:
        lines.append(
            f"| `{item['sample_id']}` | {item['truth']} | {item['A']} "
            f"| {item['B']} | {item['C']} | {item['D']} | "
            f"{by_arm['D'][item['sample_id']]['inference_status'] or 'ok'} "
            f"| {item['D_vs_C']} "
            f"| {item['A_calls']}/{item['B_calls']}/{item['C_calls']}/"
            f"{item['D_calls']} | {item['D_path']} |")
    lines += ["", "## R 改判（相对 C）", ""]
    for item in changes:
        if item["D_vs_C"] != "same":
            lines.append(f"- {item['D_vs_C']}: `{item['sample_id']}` "
                         f"{item['C']} → {item['D']}（{item['D_path']}）")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"metrics": metrics_by_arm,
                      "failure_counts": failure_counts},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
