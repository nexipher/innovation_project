"""Compare base vs LoRA autonomous Agent on the 30-image independent set.

Reports overall Real/Fake correctness, real false positives, generated and
local-tampered detection, abstention, expert calls, and the scheduling /
closing / evidence-interpretation changes behind any difference.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
DEFAULT_OUT = ROOT / "sft_data/sft_trial_20261130/validation_independent"


def _load(path: Path) -> dict:
    rows = json.loads(path.read_text(encoding="utf-8"))
    if len(rows) != 30:
        raise SystemExit(f"expected 30 records in {path}, got {len(rows)}")
    return {row["sample_id"]: row for row in rows}


def _truth(row: dict, key: str):
    return (row.get("task_truth") or {}).get(key)


def _class(row: dict) -> str:
    if _truth(row, "local_manipulation") == "Tampered":
        return "tampered"
    if _truth(row, "whole_image_generation") == "AI-generated":
        return "generated"
    return "real"


def _correct(row: dict) -> bool:
    return row.get("final_verdict") == row.get("ground_truth")


def _both(row: dict) -> bool:
    return (row.get("whole_image_generation") == _truth(row, "whole_image_generation")
            and row.get("local_manipulation") == _truth(row, "local_manipulation"))


def _scores(row: dict) -> dict:
    out = {}
    for evidence in row.get("evidence") or []:
        source = evidence.get("source") or evidence.get("expert")
        value = evidence.get("raw_metric")
        if source and isinstance(value, (int, float)):
            out[source] = round(float(value), 6)
    return out


def _calls(row: dict) -> int:
    return int(row.get("expert_calls") or 0)


def _call_order(row: dict) -> list:
    try:
        trace = json.loads((ROOT / row["trace_path"]).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError):
        return []
    if trace.get("call_order"):
        return list(trace["call_order"])
    calls = []
    for entry in (trace.get("metadata") or {}).get("model_calls") or []:
        tags = re.findall(r"<call_(probe|trufor)>", entry.get("raw_output", ""))
        if tags:
            calls.append(tags[-1])
    return calls


def _summary(rows: dict) -> dict:
    values = list(rows.values())
    counts = Counter(row.get("final_verdict") for row in values)
    correct = sum(1 for row in values if _correct(row))
    abstain = counts.get("Uncertain", 0)
    classes = {}
    for name in ("real", "generated", "tampered"):
        subset = [row for row in values if _class(row) == name]
        classes[name] = {
            "n": len(subset),
            "correct": sum(1 for row in subset if _correct(row)),
            "abstain": sum(1 for row in subset
                           if row.get("final_verdict") == "Uncertain"),
            "overall_fake": sum(1 for row in subset
                                if row.get("final_verdict") == "Fake"),
            "local_tampered": sum(1 for row in subset
                                  if row.get("local_manipulation") == "Tampered"),
            "local_not_tampered": sum(1 for row in subset
                                      if row.get("local_manipulation") == "Not tampered"),
            "local_uncertain": sum(1 for row in subset
                                   if row.get("local_manipulation") == "Uncertain"),
            "both_correct": sum(1 for row in subset if _both(row)),
        }
    calls = [_calls(row) for row in values]
    return {
        "n": len(values),
        "overall_correct": correct,
        "accuracy": round(correct / len(values), 4),
        "abstain": abstain,
        "coverage": round((len(values) - abstain) / len(values), 4),
        "closed_accuracy": round(correct / (len(values) - abstain), 4)
        if len(values) > abstain else None,
        "counts": dict(counts),
        "by_class": classes,
        "real_false_positive": classes["real"]["overall_fake"],
        "generated_detected": classes["generated"]["overall_fake"],
        "tampered_detected": classes["tampered"]["overall_fake"],
        "local_tampered_detected": classes["tampered"]["local_tampered"],
        "real_local_false_positive": classes["real"]["local_tampered"],
        "both_correct": sum(1 for row in values if _both(row)),
        "calls_total": sum(calls),
        "calls_mean": round(statistics.mean(calls), 3),
        "call_distribution": dict(Counter(calls)),
        "elapsed_s_total": round(sum(float(row.get("elapsed_s") or 0)
                                     for row in values), 1),
        "halting_reasons": dict(Counter(row.get("halting_reason") for row in values)),
        "certainty": dict(Counter(row.get("certainty") for row in values)),
    }


def _evidence_text(row: dict) -> str:
    scores = _scores(row)
    parts = []
    if "probe_dino_expert" in scores:
        parts.append(f"PROBE {scores['probe_dino_expert']:.4f}")
    if "trufor_expert" in scores:
        parts.append(f"TruFor {scores['trufor_expert']:.4f}")
    return "; ".join(parts) or "—"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()
    out = Path(args.out)
    base = _load(out / "base/records.json")
    lora = _load(out / "lora/records.json")
    if set(base) != set(lora):
        raise SystemExit("base and LoRA sample IDs differ")
    base_end = json.loads((out / "base/run_end.json").read_text(encoding="utf-8"))
    lora_end = json.loads((out / "lora/run_end.json").read_text(encoding="utf-8"))
    base_sum, lora_sum = _summary(base), _summary(lora)

    ids = sorted(base)
    rows = []
    for sid in ids:
        b, r = base[sid], lora[sid]
        rows.append({
            "sample_id": sid,
            "class": _class(b),
            "ground_truth": b.get("ground_truth"),
            "truth_whole": _truth(b, "whole_image_generation"),
            "truth_local": _truth(b, "local_manipulation"),
            "base_overall": b.get("final_verdict"),
            "base_whole": b.get("whole_image_generation"),
            "base_local": b.get("local_manipulation"),
            "base_calls": _calls(b),
            "base_call_order": _call_order(b),
            "base_correct": _correct(b),
            "lora_overall": r.get("final_verdict"),
            "lora_whole": r.get("whole_image_generation"),
            "lora_local": r.get("local_manipulation"),
            "lora_calls": _calls(r),
            "lora_call_order": _call_order(r),
            "lora_correct": _correct(r),
            "base_halting": b.get("halting_reason"),
            "lora_halting": r.get("halting_reason"),
            "evidence": _evidence_text(b),
            "base_report": b.get("report"),
            "lora_report": r.get("report"),
        })

    added_calls = [row for row in rows if row["lora_calls"] > row["base_calls"]]
    dropped_calls = [row for row in rows if row["lora_calls"] < row["base_calls"]]
    newly_correct = [row for row in rows if row["lora_correct"] and not row["base_correct"]]
    newly_wrong = [row for row in rows if row["base_correct"] and not row["lora_correct"]]
    same_calls_changed_overall = [
        row for row in rows
        if row["base_calls"] == row["lora_calls"]
        and row["base_overall"] != row["lora_overall"]]
    same_calls_changed_local = [
        row for row in rows
        if row["base_calls"] == row["lora_calls"]
        and row["base_local"] != row["lora_local"]]
    changed_local = [row for row in rows if row["base_local"] != row["lora_local"]]
    changed_whole = [row for row in rows if row["base_whole"] != row["lora_whole"]]

    payload = {
        "schema": "sft_trial_validation_comparison/1",
        "base": base_sum,
        "lora": lora_sum,
        "base_run": base_end,
        "lora_run": lora_end,
        "delta": {
            "overall_correct": lora_sum["overall_correct"] - base_sum["overall_correct"],
            "real_false_positive": lora_sum["real_false_positive"] - base_sum["real_false_positive"],
            "generated_detected": lora_sum["generated_detected"] - base_sum["generated_detected"],
            "tampered_detected": lora_sum["tampered_detected"] - base_sum["tampered_detected"],
            "local_tampered_detected": lora_sum["local_tampered_detected"] - base_sum["local_tampered_detected"],
            "abstain": lora_sum["abstain"] - base_sum["abstain"],
            "calls_total": lora_sum["calls_total"] - base_sum["calls_total"],
        },
        "added_call_cases": added_calls,
        "dropped_call_cases": dropped_calls,
        "newly_correct": newly_correct,
        "newly_wrong": newly_wrong,
        "same_calls_changed_overall": same_calls_changed_overall,
        "same_calls_changed_local": same_calls_changed_local,
        "per_sample": rows,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "comparison.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out / "per_sample.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# 30 张独立验证：base 自主 vs LoRA 自主",
        "",
        "- 同一 30 图、同一系统 prompt、同一 PROBE/TruFor、同一贪心 non-thinking "
        "自主流程；仅 Qwen 是否加载本轮 LoRA adapter 不同。",
        "- 总体判对按 `final_verdict == ground_truth`；Uncertain 计入 30 分母并单列。",
        "",
        "## 主表",
        "",
        "| 指标 | base | LoRA | Δ |",
        "|---|---:|---:|---:|",
        f"| 总体判对/30 | {base_sum['overall_correct']} | {lora_sum['overall_correct']} | "
        f"{lora_sum['overall_correct'] - base_sum['overall_correct']:+d} |",
        f"| 总体准确率 | {base_sum['accuracy']:.4f} | {lora_sum['accuracy']:.4f} | "
        f"{lora_sum['accuracy'] - base_sum['accuracy']:+.4f} |",
        f"| 弃权/30 | {base_sum['abstain']} | {lora_sum['abstain']} | "
        f"{lora_sum['abstain'] - base_sum['abstain']:+d} |",
        f"| 覆盖率 | {base_sum['coverage']:.4f} | {lora_sum['coverage']:.4f} | — |",
        f"| 已结案准确率 | {base_sum['closed_accuracy']:.4f} | {lora_sum['closed_accuracy']:.4f} | — |",
        f"| 真图总体误报/10 | {base_sum['real_false_positive']} | {lora_sum['real_false_positive']} | "
        f"{lora_sum['real_false_positive'] - base_sum['real_false_positive']:+d} |",
        f"| 生成图总体检出/10 | {base_sum['generated_detected']} | {lora_sum['generated_detected']} | "
        f"{lora_sum['generated_detected'] - base_sum['generated_detected']:+d} |",
        f"| 篡改图总体检出/10 | {base_sum['tampered_detected']} | {lora_sum['tampered_detected']} | "
        f"{lora_sum['tampered_detected'] - base_sum['tampered_detected']:+d} |",
        f"| 篡改图局部 Tampered/10 | {base_sum['local_tampered_detected']} | {lora_sum['local_tampered_detected']} | "
        f"{lora_sum['local_tampered_detected'] - base_sum['local_tampered_detected']:+d} |",
        f"| 真图局部误报/10 | {base_sum['real_local_false_positive']} | {lora_sum['real_local_false_positive']} | "
        f"{lora_sum['real_local_false_positive'] - base_sum['real_local_false_positive']:+d} |",
        f"| 两分项同时判对/30 | {base_sum['both_correct']} | {lora_sum['both_correct']} | "
        f"{lora_sum['both_correct'] - base_sum['both_correct']:+d} |",
        f"| 专家调用总数 | {base_sum['calls_total']} | {lora_sum['calls_total']} | "
        f"{lora_sum['calls_total'] - base_sum['calls_total']:+d} |",
        f"| 平均每会话调用 | {base_sum['calls_mean']} | {lora_sum['calls_mean']} | — |",
        f"| 调用分布 | `{base_sum['call_distribution']}` | `{lora_sum['call_distribution']}` | — |",
        f"| 总耗时 | {base_sum['elapsed_s_total']} s | {lora_sum['elapsed_s_total']} s | — |",
        f"| 峰值显存 | {base_end.get('peak_allocated_gb')} GB | {lora_end.get('peak_allocated_gb')} GB | — |",
        "",
        "## 按真值类别",
        "",
        "| 类别 | n | base 判对 | LoRA 判对 | base 弃权 | LoRA 弃权 | base 局部 Tampered | LoRA 局部 Tampered |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("real", "generated", "tampered"):
        b, r = base_sum["by_class"][name], lora_sum["by_class"][name]
        lines.append(f"| {name} | {b['n']} | {b['correct']} | {r['correct']} | "
                     f"{b['abstain']} | {r['abstain']} | {b['local_tampered']} | "
                     f"{r['local_tampered']} |")
    lines += [
        "",
        "## 补调与结案",
        "",
        f"- 调用变化：base→LoRA 增加调用 **{len(added_calls)}** 条，减少调用 "
        f"**{len(dropped_calls)}** 条。",
        f"- 结案原因：base `{base_sum['halting_reasons']}`；LoRA "
        f"`{lora_sum['halting_reasons']}`。",
        f"- 新判对 **{len(newly_correct)}** 条，新判错 **{len(newly_wrong)}** 条。",
        f"- 调用数相同但总体结论改变 **{len(same_calls_changed_overall)}** 条；"
        f"调用数相同但局部结论改变 **{len(same_calls_changed_local)}** 条。",
        "",
        "### 增加调用",
        "",
        "| sample | class | calls | base 调用 | LoRA 调用 | base | LoRA | 证据 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in added_calls:
        lines.append(f"| `{row['sample_id']}` | {row['class']} | "
                     f"{row['base_calls']}→{row['lora_calls']} | "
                     f"{row['base_call_order']} | {row['lora_call_order']} | "
                     f"{row['base_overall']} | {row['lora_overall']} | {row['evidence']} |")
    lines += [
        "",
        "### 减少调用",
        "",
        "| sample | class | calls | base 调用 | LoRA 调用 | base | LoRA | 证据 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in dropped_calls:
        lines.append(f"| `{row['sample_id']}` | {row['class']} | "
                     f"{row['base_calls']}→{row['lora_calls']} | "
                     f"{row['base_call_order']} | {row['lora_call_order']} | "
                     f"{row['base_overall']} | {row['lora_overall']} | {row['evidence']} |")
    lines += [
        "",
        "## 证据判读变化（局部）",
        "",
        "| sample | class | 证据 | base local | LoRA local | base overall | LoRA overall |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in changed_local:
        lines.append(f"| `{row['sample_id']}` | {row['class']} | {row['evidence']} | "
                     f"{row['base_local']} | {row['lora_local']} | "
                     f"{row['base_overall']} | {row['lora_overall']} |")
    lines += [
        "",
        "## 新判对 / 新判错",
        "",
        "| 类型 | sample | class | base | LoRA | 证据 |",
        "|---|---|---|---|---|---|",
    ]
    for label, group in (("新判对", newly_correct), ("新判错", newly_wrong)):
        for row in group:
            lines.append(f"| {label} | `{row['sample_id']}` | {row['class']} | "
                         f"{row['base_overall']} | {row['lora_overall']} | "
                         f"{row['evidence']} |")
    lines += [
        "",
        "## 口径",
        "",
        "- 真图 = 5 AutoSplice 真图 + 5 Real，共 10；生成图 = 10；篡改图 = 10。",
        "- 生成图的局部真值为 Not tampered（独立验证清单），所以整图/局部两项都可核对；"
        "当前规则不使用 Not applicable。",
        "- 补调看调用次数和调用变化；结案看弃权、halt 原因和已结案准确率；"
        "证据判读看相同调用下局部/总体结论是否改变。",
        "",
        "逐图：`per_sample.csv`；完整指标：`comparison.json`。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"base": base_sum, "lora": lora_sum,
                      "delta": payload["delta"], "added_calls": len(added_calls),
                      "dropped_calls": len(dropped_calls),
                      "newly_correct": len(newly_correct),
                      "newly_wrong": len(newly_wrong),
                      "report": str(out / "report.md")},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
