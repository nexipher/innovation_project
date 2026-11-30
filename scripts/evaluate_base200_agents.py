"""Compare the frozen base Agent's autonomous and fixed-dual 200-image runs
with the single-expert and fixed-threshold baselines.

Baselines are binary overall decisions.  The Agent table therefore reports
overall `final_verdict == Fake` per truth class in the main comparison; the
whole/local sub-item counts are diagnostic and are kept separate.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
DEFAULT_AUTO = ROOT / "sft_data/base200_20261130_autonomous/records.json"
DEFAULT_FIXED = ROOT / "sft_data/base200_20261130_fixed_dual/records.json"
DEFAULT_BASE = ROOT / "sft_data/base200_20261130_baselines/report.json"
DEFAULT_OUT = ROOT / "sft_data/base200_20261130_comparison"


def _load(path: Path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    if len(rows) != 200:
        raise SystemExit(f"expected 200 records in {path}, got {len(rows)}")
    return {row["sample_id"]: row for row in rows}


def _truth(row):
    return row["ground_truth"]


def _truth_class(row):
    if row["task_truth"]["local_manipulation"] == "Tampered":
        return "local_tampered"
    if row["task_truth"]["whole_image_generation"] == "AI-generated":
        return "generated"
    return "real"


def _summary(rows: dict) -> dict:
    values = list(rows.values())
    counts = {}
    for verdict in ("Real", "Fake", "Uncertain"):
        counts[verdict] = sum(1 for row in values
                              if row.get("final_verdict") == verdict)
    correct = sum(1 for row in values
                  if row.get("final_verdict") == _truth(row))
    abstain = counts["Uncertain"]
    no_conclusion = len(values) - sum(counts.values())
    by_class = {}
    for cls in ("real", "generated", "local_tampered"):
        subset = [row for row in values if _truth_class(row) == cls]
        c = sum(1 for row in subset if row.get("final_verdict") == _truth(row))
        a = sum(1 for row in subset if row.get("final_verdict") == "Uncertain")
        fake = sum(1 for row in subset if row.get("final_verdict") == "Fake")
        by_class[cls] = {
            "n": len(subset), "correct": c, "abstain": a, "fake": fake,
            "accuracy": round(c / len(subset), 4) if subset else None,
            "coverage": round((len(subset) - a) / len(subset), 4) if subset else None,
            "fake_rate": round(fake / len(subset), 4) if subset else None,
        }
    real = [row for row in values if _truth(row) == "Real"]
    generated = [row for row in values if _truth_class(row) == "generated"]
    local_tampered = [row for row in values
                      if _truth_class(row) == "local_tampered"]
    authentic = [row for row in values
                 if row.get("group") == "AutoSplice_Authentic"]
    calls = [int((row.get("counters") or {}).get("expert_calls") or 0)
             for row in values]
    elapsed = [float(row.get("elapsed_s") or 0) for row in values]
    return {
        "n": len(values),
        "overall": {
            "correct": correct,
            "accuracy": round(correct / len(values), 4),
            "abstain": abstain,
            "coverage": round((len(values) - abstain) / len(values), 4),
            "closed_accuracy": round(correct / (len(values) - abstain), 4)
            if len(values) > abstain else None,
            "wrong": len(values) - correct - abstain - no_conclusion,
            "no_conclusion": no_conclusion,
            "counts": counts,
            "by_truth_class": by_class,
        },
        "whole_subitem": {
            "generated_n": len(generated),
            "generated_detected": sum(
                1 for row in generated
                if row.get("whole_image_generation") == "AI-generated"),
            "real_n": len(real),
            "real_false_positive": sum(
                1 for row in real
                if row.get("whole_image_generation") == "AI-generated"),
        },
        "local_subitem": {
            "tampered_n": len(local_tampered),
            "tampered_detected": sum(
                1 for row in local_tampered
                if row.get("local_manipulation") == "Tampered"),
            "authentic_n": len(authentic),
            "authentic_fp": sum(
                1 for row in authentic
                if row.get("local_manipulation") == "Tampered"),
            "authentic_uncertain": sum(
                1 for row in authentic
                if row.get("local_manipulation") == "Uncertain"),
            "tampered_uncertain": sum(
                1 for row in local_tampered
                if row.get("local_manipulation") == "Uncertain"),
        },
        "calls": {
            "total": sum(calls),
            "mean": round(statistics.mean(calls), 2),
            "distribution": {str(k): calls.count(k) for k in sorted(set(calls))},
            "elapsed_s_total": round(sum(elapsed), 1),
            "elapsed_s_mean": round(statistics.mean(elapsed), 2),
            "elapsed_s_median": round(statistics.median(elapsed), 2),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auto", default=str(DEFAULT_AUTO))
    parser.add_argument("--fixed", default=str(DEFAULT_FIXED))
    parser.add_argument("--baselines", default=str(DEFAULT_BASE))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()
    auto = _load(Path(args.auto))
    fixed = _load(Path(args.fixed))
    if set(auto) != set(fixed):
        raise SystemExit("autonomous and fixed sample IDs differ")
    base = json.loads(Path(args.baselines).read_text(encoding="utf-8"))["metrics"]
    auto_sum = _summary(auto)
    fixed_sum = _summary(fixed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    payload = {"schema": "base200_agent_comparison/2",
               "auto": str(Path(args.auto).resolve().relative_to(ROOT)),
               "fixed": str(Path(args.fixed).resolve().relative_to(ROOT)),
               "baselines": base,
               "autonomous": auto_sum, "fixed_dual": fixed_sum,
               "metric_scope": {
                   "baselines": "overall binary decision on the Real/Fake task",
                   "agent_main": "final_verdict == Fake per truth class",
                   "agent_subitems": "whole_image_generation / local_manipulation only",
               }}
    (out / "report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rows = [
        ("单 PROBE ≥0.5", base["probe_0.5"]),
        ("单 TruFor ≥0.5", base["trufor_0.5"]),
        ("融合 OR（任一≥0.5）", base["fusion_or"]),
        ("融合 AND（两者≥0.5）", base["fusion_and"]),
    ]
    lines = [
        "# 冻结 base Agent：自主调用 vs 固定 PROBE→TruFor（200 张）",
        "",
        "输入为原 200 张 JPEG-q95；两组使用同一原版 Qwen3-VL 权重、系统提示、"
        "PROBE/TruFor 权重与预处理。自主组由 Agent 决定调用和结案；固定组前两轮强制 "
        "PROBE、TruFor，之后由同一 Qwen 结案。单专家/阈值融合复用独立专家分数。",
        "",
        "## 主表（总体 Real/Fake 口径）",
        "",
        "| 方法 | 总体判对/200 | 弃权/200 | 覆盖率 | 真图误报/60 | 生成图检出/80 | 局部篡改检出/60 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for label, metrics in rows:
        lines.append(f"| {label} | {metrics['correct']}/{metrics['n']} "
                     f"({metrics['accuracy']:.4f}) | 0 | 1.0 | "
                     f"{metrics['real_false_positive']}/{metrics['real_n']} | "
                     f"{metrics['generated_detected']}/{metrics['generated_n']} | "
                     f"{metrics['local_tampered_detected']}/{metrics['local_tampered_n']} |")
    for label, s in (("base 自主", auto_sum), ("base 固定双调用", fixed_sum)):
        o = s["overall"]
        cls = o["by_truth_class"]
        lines.append(f"| {label} | {o['correct']}/200 ({o['accuracy']:.4f}) | "
                     f"{o['abstain']} | {o['coverage']:.4f} | "
                     f"{cls['real']['fake']}/{cls['real']['n']} | "
                     f"{cls['generated']['fake']}/{cls['generated']['n']} | "
                     f"{cls['local_tampered']['fake']}/{cls['local_tampered']['n']} |")
    lines += [
        "",
        "基线为二值规则，弃权为 0。Agent 的“真图误报/生成图检出/局部篡改检出”"
        "均指总体 `final_verdict == Fake`，与基线口径一致；整图/局部分项见下表。",
        "",
        "## Agent 细节",
        "",
        "| 指标 | base 自主 | base 固定双调用 |",
        "|---|---:|---:|",
        f"| 总体正确 | {auto_sum['overall']['correct']}/200 | {fixed_sum['overall']['correct']}/200 |",
        f"| 弃权 | {auto_sum['overall']['abstain']} | {fixed_sum['overall']['abstain']} |",
        f"| 覆盖率 | {auto_sum['overall']['coverage']:.4f} | {fixed_sum['overall']['coverage']:.4f} |",
        f"| 已结案准确率 | {auto_sum['overall']['closed_accuracy']:.4f} | {fixed_sum['overall']['closed_accuracy']:.4f} |",
        f"| 总体真图误报（Fake） | {auto_sum['overall']['by_truth_class']['real']['fake']}/60 | {fixed_sum['overall']['by_truth_class']['real']['fake']}/60 |",
        f"| 总体生成图检出（Fake） | {auto_sum['overall']['by_truth_class']['generated']['fake']}/80 | {fixed_sum['overall']['by_truth_class']['generated']['fake']}/80 |",
        f"| 总体局部篡改检出（Fake） | {auto_sum['overall']['by_truth_class']['local_tampered']['fake']}/60 | {fixed_sum['overall']['by_truth_class']['local_tampered']['fake']}/60 |",
        f"| 整图子项：生成图检出 | {auto_sum['whole_subitem']['generated_detected']}/80 | {fixed_sum['whole_subitem']['generated_detected']}/80 |",
        f"| 整图子项：真图误报 | {auto_sum['whole_subitem']['real_false_positive']}/60 | {fixed_sum['whole_subitem']['real_false_positive']}/60 |",
        f"| 局部子项：局部 Tampered 检出 | {auto_sum['local_subitem']['tampered_detected']}/60 | {fixed_sum['local_subitem']['tampered_detected']}/60 |",
        f"| 局部子项：AutoSplice 真图局部误报 | {auto_sum['local_subitem']['authentic_fp']}/30 | {fixed_sum['local_subitem']['authentic_fp']}/30 |",
        f"| 专家调用总数 / 平均 | {auto_sum['calls']['total']} / {auto_sum['calls']['mean']} | {fixed_sum['calls']['total']} / {fixed_sum['calls']['mean']} |",
        f"| 总耗时 / 平均 | {auto_sum['calls']['elapsed_s_total']} s / {auto_sum['calls']['elapsed_s_mean']} s | {fixed_sum['calls']['elapsed_s_total']} s / {fixed_sum['calls']['elapsed_s_mean']} s |",
        "",
        "## 按真值类别（总体判对 / 弃权 / 误报 Fake）",
        "",
        "| 类别 | base 自主 | base 固定 |",
        "|---|---:|---:|",
    ]
    for cls in ("real", "generated", "local_tampered"):
        a = auto_sum["overall"]["by_truth_class"][cls]
        f = fixed_sum["overall"]["by_truth_class"][cls]
        lines.append(f"| {cls} (n={a['n']}) | {a['correct']}/{a['abstain']}/{a['fake']} | "
                     f"{f['correct']}/{f['abstain']}/{f['fake']} |")
    lines += [
        "",
        "## 口径",
        "",
        "- 总体正确 = `final_verdict` 与 `ground_truth` 完全一致；Uncertain 不计正确，"
        "但仍计入 200 分母；另外单列弃权、覆盖率和已结案准确率。",
        "- 主表 Agent 行使用总体 `final_verdict == Fake`，与单专家/融合的二值判定同口径；"
        "整图/局部分项只作诊断，不能与总体基线直接比较。",
        "- 单 PROBE 的整图生成检出/真图误报来自 PROBE score；单 TruFor 的生成图检出"
        "很低，是其局部 score 不是整图生成分数的直接结果。",
        "",
        "完整机器可读指标见 `report.json`。",
    ]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "autonomous": auto_sum["overall"],
                      "fixed_dual": fixed_sum["overall"],
                      "baselines": base}, ensure_ascii=False, indent=2)[:12000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
