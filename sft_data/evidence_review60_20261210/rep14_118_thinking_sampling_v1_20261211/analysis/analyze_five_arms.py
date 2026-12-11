#!/usr/bin/env python3
"""Five-arm A/B/C/D/E report for §14.118."""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_rep14_117 import (  # noqa: E402
    effect, failure_type, load_records, metrics, row_for,
)

ARMS = "ABCDE"


def both_correct(row, sample):
    return (row["verdict"] == sample["label"]
            and row["local"] == sample["local_manipulation"])


def main():
    parser = argparse.ArgumentParser()
    for arm in ARMS:
        parser.add_argument(f"--{arm.lower()}-dir", required=True)
    parser.add_argument("--samples", default="/tmp/samples_rep16.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    sample_map = {item["sample_id"]: item
                  for item in json.load(open(args.samples))["samples"]}
    dirs = {arm: getattr(args, f"{arm.lower()}_dir") for arm in ARMS}
    records = {arm: load_records(path) for arm, path in dirs.items()}
    rows = {arm: {} for arm in ARMS}
    for arm in ARMS:
        for sid, sample in sample_map.items():
            rows[arm][sid] = row_for(records[arm][sid], sample)
    metrics_by_arm = {arm: metrics(rows[arm].values()) for arm in ARMS}
    for arm in ARMS:
        m = metrics_by_arm[arm]
        m["both_correct"] = sum(
            both_correct(rows[arm][sid], sample)
            for sid, sample in sample_map.items())
        m["accuracy"] = round(m["correct"] / m["n"], 4) if m["n"] else None
        normal = [rows[arm][sid]["elapsed"] for sid in sample_map
                  if not rows[arm][sid]["timed_out"]
                  and not rows[arm][sid]["inference_failed"]]
        all_elapsed = [rows[arm][sid]["elapsed"] for sid in sample_map]
        m["normal_n"] = len(normal)
        m["normal_avg_s"] = round(statistics.mean(normal), 1) if normal else None
        m["all_avg_s"] = round(statistics.mean(all_elapsed), 1) if all_elapsed else None
        m["both_local_correct"] = sum(
            rows[arm][sid]["both_local"]
            and rows[arm][sid]["local"] == "Tampered"
            for sid, sample in sample_map.items()
            if sample["local_manipulation"] == "Tampered")
    edited = [sid for sid, sample in sample_map.items()
              if sample["local_manipulation"] == "Tampered"]
    failure_counts = {}
    for arm in ARMS:
        failure_counts[arm] = {}
        for sid in edited:
            kind = failure_type(rows[arm][sid])
            if kind:
                failure_counts[arm][kind] = failure_counts[arm].get(kind, 0) + 1

    def fmt(value):
        return "—" if value is None else str(value)

    table = [
        ("总体判对 /16", "correct"), ("总体准确率", "accuracy"),
        ("总体弃权", "abstain"), ("模型主动弃权", "model_abstain"),
        ("超时样本", "timeout_samples"), ("推理失败样本", "inference_failed_samples"),
        ("真图判对 /4", "real_correct"), ("真图误报", "real_fp"),
        ("Fake 检出 /12", "fake_detected"),
        ("局部 Tampered /8", "local_tampered"),
        ("局部 Not tampered /8", "local_not_tampered"),
        ("局部弃权 /8", "local_abstain"), ("局部误报 /8", "local_fp"),
        ("IoU（8 编辑图）", "iou"), ("总体+局部同时判对", "both_correct"),
        ("专家调用", "calls"), ("平均调用", "mean_calls"),
        ("局部覆盖 /16", "local_coverage"),
        ("双局部专家复核", "both_local"),
        ("PIM 调用/首调", "pim"),
        ("PIM 在 TruFor 后", "pim_after_trufor"),
        ("closure 补测", "closure_retest"),
        ("closure 解释", "closure_explain"),
        ("模型轮次", "turns"), ("总耗时 s", "elapsed"),
        ("正常样本均值 s", "normal_avg_s"), ("全部样本均值 s", "all_avg_s"),
    ]
    lines = ["# §14.118 Thinking 采样五组对照", "",
             "| 指标 | A | B | C | D greedy | E sampling |",
             "|---|---:|---:|---:|---:|---:|"]
    for label, key in table:
        cells = []
        for arm in ARMS:
            m = metrics_by_arm[arm]
            if key == "pim":
                cells.append(f"{m['tool_calls']['pim']}/"
                             f"{m['first_calls']['pim']}")
            else:
                cells.append(fmt(m.get(key)))
        lines.append("| " + label + " | " + " | ".join(cells) + " |")
    lines += ["", "## 每图对照", "",
              "| sample | truth | A | B | C | D | E | E status | E path |",
              "|---|---|---|---|---|---|---|---|---|"]
    for sid, sample in sample_map.items():
        cells = [f"`{sid}`", f"{sample['label']}/{sample['local_manipulation']}"]
        for arm in ARMS:
            r = rows[arm][sid]
            cells.append(f"{r['verdict']}/{r['local']}")
        erow = rows["E"][sid]
        cells += [erow["inference_status"] or "ok", erow["path"]]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## C→D/E 变化", ""]
    for sid, sample in sample_map.items():
        c = rows["C"][sid]["verdict"]
        for arm in ("D", "E"):
            a = rows[arm][sid]["verdict"]
            eff = effect(c, a, sample["label"])
            if eff != "same":
                lines.append(
                    f"- C→{arm} {eff}: `{sid}` {rows['C'][sid]['verdict']}/"
                    f"{rows['C'][sid]['local']} → {rows[arm][sid]['verdict']}/"
                    f"{rows[arm][sid]['local']}（{rows[arm][sid]['path']}）")
    lines += ["", "## 编辑图失败类型", "",
              "| 类型 | A | B | C | D | E |", "|---|---:|---:|---:|---:|---:|"]
    for kind in ("no_local_measurement", "expert_negative",
                 "model_failed_to_adopt"):
        lines.append("| " + kind + " | " + " | ".join(
            str(failure_counts[arm].get(kind, 0)) for arm in ARMS) + " |")
    payload = {
        "schema": "rep14_118/1",
        "metrics": metrics_by_arm,
        "failure_counts": failure_counts,
        "dirs": dirs,
        "rows": {arm: rows[arm] for arm in ARMS},
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    json.dump(payload, open(out / "five_arm_report.json", "w"),
              ensure_ascii=False, indent=1)
    (out / "five_arm_report.md").write_text("\n".join(lines) + "\n",
                                            encoding="utf-8")
    print(json.dumps(metrics_by_arm, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
