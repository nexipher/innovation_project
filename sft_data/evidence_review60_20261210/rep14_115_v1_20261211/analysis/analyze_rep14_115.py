#!/usr/bin/env python3
"""§14.115 three-arm (A=§14.113.4, B=§14.114, C=§14.115) comparison."""
import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_60_compare import mask_data, iou_regions  # noqa: E402

LOCAL_TOOLS = {"trufor", "pim"}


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


def valid_local_measurement(record):
    return bool(record.get("trufor_score") is not None
                or record.get("pim_map_stats"))


def local_signal(record):
    """Heuristic: did the local tool itself return a strong candidate?"""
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


def local_path(record):
    order = record.get("executed_order") or []
    return "→".join(order) or "—"


def reviews(record):
    return record.get("last_check_checks") or []


def review_summary(record):
    rows = reviews(record)
    closure = [row for row in rows if row.get("kind") == "closure_review"]
    retest = sum(row.get("after_check") == "called" for row in closure)
    explain = sum(row.get("after_check") == "concluded_without_new_measurement"
                  for row in closure)
    return {
        "total": len(rows),
        "closure": len(closure),
        "retest": retest,
        "explain": explain,
        "kinds": [row.get("kind") for row in rows],
    }


def row_for(record, sample):
    parts = final_parts(record)
    verdict = (parts["verdict"].get("verdict")
               or record.get("verdict") or "Uncertain")
    local = (parts["verdict"].get("local_manipulation")
             or record.get("local_manipulation") or "Uncertain")
    iou = None
    mask = mask_data(sample)
    if sample["local_manipulation"] == "Tampered":
        iou = iou_regions(parts["verdict"].get("suspicious_regions"), mask)
    strong, signal = local_signal(record)
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample["dataset"],
        "truth": sample["label"],
        "truth_local": sample["local_manipulation"],
        "verdict": verdict,
        "local": local,
        "calls": int(record.get("expert_calls") or 0),
        "order": record.get("executed_order") or [],
        "path": local_path(record),
        "local_measured": valid_local_measurement(record),
        "local_tools": [tool for tool in (record.get("executed_order") or [])
                        if tool in LOCAL_TOOLS],
        "signal": signal,
        "strong_local_signal": strong,
        "iou": round(iou, 4) if isinstance(iou, (int, float)) else None,
        "turns": int(record.get("model_turns") or 0),
        "elapsed": float(record.get("elapsed_s") or 0),
        "review": review_summary(record),
        "verdict_summary": f"{verdict}/{local}",
        "region_count": len(parts["verdict"].get("suspicious_regions") or []),
        "trace": record.get("trace_path"),
        "report": parts["report"],
        "reasoning": parts["reasoning"],
    }


def metrics(rows):
    values = list(rows)
    real = [r for r in values if r["truth"] == "Real"]
    edited = [r for r in values if r["truth_local"] == "Tampered"]
    unedited = [r for r in values if r["truth_local"] != "Tampered"]
    ious = [r["iou"] for r in edited if isinstance(r["iou"], (int, float))]
    distribution = collections.Counter(r["calls"] for r in values)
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
        "edited_n": len(edited),
        "local_tampered": sum(r["local"] == "Tampered" for r in edited),
        "local_abstain": sum(r["local"] == "Uncertain" for r in edited),
        "local_not_tampered": sum(r["local"] == "Not tampered" for r in edited),
        "local_fp": sum(r["local"] == "Tampered" for r in unedited),
        "unedited_n": len(unedited),
        "iou": round(statistics.mean(ious), 4) if ious else None,
        "calls": sum(r["calls"] for r in values),
        "call_distribution": dict(sorted(distribution.items())),
        "mean_calls": round(statistics.mean([r["calls"] for r in values]), 2),
        "local_coverage": sum(r["local_measured"] for r in values),
        "local_coverage_edited": sum(r["local_measured"] for r in edited),
        "local_coverage_unedited": sum(r["local_measured"] for r in unedited),
        "turns": sum(r["turns"] for r in values),
        "elapsed": round(sum(r["elapsed"] for r in values), 1),
        "reviews": sum(r["review"]["total"] for r in values),
        "closure_reviews": sum(r["review"]["closure"] for r in values),
        "closure_retest": sum(r["review"]["retest"] for r in values),
        "closure_explain": sum(r["review"]["explain"] for r in values),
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
    old_ok = old == truth
    new_ok = new == truth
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
    parser.add_argument("--samples", default="/tmp/samples_rep16.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    sample_map = {
        item["sample_id"]: item
        for item in json.load(open(args.samples))["samples"]
    }
    records = {
        "A": load_records(args.a_dir),
        "B": load_records(args.b_dir),
        "C": load_records(args.c_dir),
    }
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
        for arm in ("A", "B", "C"):
            row = by_arm[arm][sid]
            entry[arm] = {
                "verdict": row["verdict"],
                "local": row["local"],
                "path": row["path"],
                "review": row["review"],
                "iou": row["iou"],
                "failure": failure_type(row),
                "strong_signal": row["strong_local_signal"],
                "signal": row["signal"],
            }
        edits.append(entry)

    changes = []
    for sid, sample in sample_map.items():
        a = by_arm["A"][sid]["verdict_summary"]
        b = by_arm["B"][sid]["verdict_summary"]
        c = by_arm["C"][sid]["verdict_summary"]
        changes.append({
            "sample_id": sid,
            "truth": f"{sample['label']}/{sample['local_manipulation']}",
            "A": a,
            "B": b,
            "C": c,
            "C_vs_A": effect(by_arm["A"][sid]["verdict"],
                             by_arm["C"][sid]["verdict"], sample["label"]),
            "C_vs_B": effect(by_arm["B"][sid]["verdict"],
                             by_arm["C"][sid]["verdict"], sample["label"]),
            "A_calls": by_arm["A"][sid]["calls"],
            "B_calls": by_arm["B"][sid]["calls"],
            "C_calls": by_arm["C"][sid]["calls"],
        })

    failure_counts = {}
    for arm in ("A", "B", "C"):
        failure_counts[arm] = dict(collections.Counter(
            entry[arm]["failure"] for entry in edits
            if entry[arm]["failure"]))
    payload = {
        "schema": "rep14_115/1",
        "metrics": metrics_by_arm,
        "failure_counts": failure_counts,
        "edited": edits,
        "changes": changes,
        "samples": sorted(sample_map),
        "dirs": {"A": args.a_dir, "B": args.b_dir, "C": args.c_dir},
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    json.dump(payload, open(out / "report.json", "w"),
              ensure_ascii=False, indent=1)

    def fmt(value):
        return "—" if value is None else str(value)

    lines = [
        "# §14.115 深判调查目标修正：16 图三臂对照",
        "",
        "## 指标",
        "",
        "| 指标 | A §14.113.4 | B §14.114 | C §14.115 |",
        "|---|---:|---:|---:|",
    ]
    keys = [
        ("总体判对 /16", "correct"),
        ("总体弃权", "abstain"),
        ("真图判对", "real_correct"),
        ("真图误报", "real_fp"),
        ("真图弃权", "real_abstain"),
        ("局部 Tampered /8", "local_tampered"),
        ("局部 Not tampered /8", "local_not_tampered"),
        ("局部弃权 /8", "local_abstain"),
        ("局部误报 /8", "local_fp"),
        ("IoU（8 编辑图）", "iou"),
        ("专家调用", "calls"),
        ("模型轮次", "turns"),
        ("LAST CHECK 总数", "reviews"),
        ("closure_review", "closure_reviews"),
        ("closure 后补测", "closure_retest"),
        ("closure 后解释结案", "closure_explain"),
        ("局部覆盖 /16", "local_coverage"),
        ("编辑图局部覆盖 /8", "local_coverage_edited"),
        ("未编辑图局部覆盖 /8", "local_coverage_unedited"),
        ("耗时 s", "elapsed"),
    ]
    for label, key in keys:
        lines.append("| " + label + " | " + " | ".join(
            fmt(metrics_by_arm[arm].get(key)) for arm in ("A", "B", "C")) + " |")
    lines += ["", "## 专家调用数分布", "",
              "| 调用数 | A | B | C |", "|---:|---:|---:|---:|"]
    for count in range(1, 4):
        lines.append("| " + str(count) + " | " + " | ".join(
            str(metrics_by_arm[arm]["call_distribution"].get(count, 0))
            for arm in ("A", "B", "C")) + " |")
    lines += ["", "## 编辑图失败类型", "",
              "| 类型 | A | B | C |", "|---|---:|---:|---:|"]
    for label, key in (("无局部测量", "no_local_measurement"),
                       ("专家阴性/弱", "expert_negative"),
                       ("模型未采纳强信号", "model_failed_to_adopt")):
        lines.append("| " + label + " | " + " | ".join(
            str(failure_counts[arm].get(key, 0)) for arm in ("A", "B", "C"))
            + " |")
    lines += ["", "## 编辑图局部调查路径", "",
              "| sample | A | B | C | B review | C review | B failure | C failure |",
              "|---|---|---|---|---|---|---|---|"]
    for entry in edits:
        cells = []
        for arm in ("A", "B", "C"):
            item = entry[arm]
            cells.append(f"{item['verdict']}/{item['local']} `{item['path']}`")
        def review_text(item):
            review = item["review"]
            if not review["closure"]:
                return "—"
            return (f"{review['closure']}次"
                    f"（补测{review['retest']}/解释{review['explain']}）")
        lines.append("| `" + entry["sample_id"] + "` | " + " | ".join(cells)
                     + " | " + review_text(entry["B"])
                     + " | " + review_text(entry["C"])
                     + " | " + (entry["B"]["failure"] or "—")
                     + " | " + (entry["C"]["failure"] or "—") + " |")
    lines += ["", "## 逐图总体对照", "",
              "| sample | truth | A | B | C | C vs B | calls A/B/C |",
              "|---|---|---|---|---|---|---|"]
    for change in changes:
        lines.append(
            f"| `{change['sample_id']}` | {change['truth']} | {change['A']} "
            f"| {change['B']} | {change['C']} | {change['C_vs_B']} "
            f"| {change['A_calls']}/{change['B_calls']}/{change['C_calls']} |")
    lines += ["", "## 关键改判", ""]
    for change in changes:
        if change["C_vs_B"] != "same" or change["C_vs_A"] != "same":
            lines.append(
                f"- `{change['sample_id']}`：A {change['A']} → B {change['B']} "
                f"→ C {change['C']}（C vs A: {change['C_vs_A']}；"
                f"C vs B: {change['C_vs_B']}）")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"metrics": metrics_by_arm, "changes": changes},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
