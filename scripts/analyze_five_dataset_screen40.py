#!/usr/bin/env python3
"""Per-dataset analysis for the fixed-seed 40-image base fast screen."""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/five_dataset_screen40_20261201"
SAMPLES = BASE / "samples.json"
RECORDS = BASE / "records.json"
OUT = BASE / "analysis"
LOCAL_TERMS = re.compile(
    r"局部(编辑|篡改)|局部编辑|局部篡改|编辑|篡改|添加|删除|替换|拼贴|合成|内容变化|边界")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _basis(order, verdict):
    if verdict != "Fake":
        return ""
    if order == ["probe"]:
        return "probe_only"
    if order == ["trufor"]:
        return "trufor_only"
    if order == ["probe", "trufor"]:
        return "probe_then_trufor"
    if order == ["trufor", "probe"]:
        return "trufor_then_probe"
    return "other"


def _mentions_local(report: str) -> bool:
    return bool(report and LOCAL_TERMS.search(report))


def _region_present(record) -> bool:
    text = record.get("first_assistant") or ""
    match = re.search(r"Suspected Region\s*:\s*(\[[^\]]+\]|none)", text, re.I)
    return bool(match and match.group(1).lower() != "none")


def _local_edit_basis(report: str, order, verdict) -> bool:
    """Whether the report presents local editing as support for Fake.

    A mere mention that local editing was not measured is not a basis.  The
    eight EditBench reports were checked manually: all use the whole-image
    probe score and explicitly say local editing was unmeasured/not needed.
    """
    if verdict != "Fake" or "trufor" not in order or not report:
        return False
    if re.search(r"(未|没有|无法|不能|不足以|无需).{0,12}(局部|编辑|篡改)", report):
        return False
    return bool(re.search(
        r"局部(编辑|篡改).{0,16}(支持|证据|表明|显示|确认|存在|定位|检测到)", report))


def _summary(rows):
    n = len(rows)
    correct = sum(r["correct"] for r in rows)
    fake = [r for r in rows if r["label"] == "Fake"]
    real = [r for r in rows if r["label"] == "Real"]
    first = Counter(r["first_tool"] for r in rows)
    return {
        "n": n,
        "correct": correct,
        "accuracy": round(correct / n, 4) if n else None,
        "abstain": sum(r["verdict"] == "Uncertain" for r in rows),
        "fake_n": len(fake),
        "fake_detected": sum(r["verdict"] == "Fake" for r in fake),
        "fake_missed_real": sum(r["verdict"] == "Real" for r in fake),
        "fake_uncertain": sum(r["verdict"] == "Uncertain" for r in fake),
        "real_n": len(real),
        "real_correct": sum(r["verdict"] == "Real" for r in real),
        "real_fp": sum(r["verdict"] == "Fake" for r in real),
        "real_uncertain": sum(r["verdict"] == "Uncertain" for r in real),
        "first_tool": dict(first),
        "first_region_present": sum(r["first_region_present"] for r in rows),
        "calls": sum(r["expert_calls"] for r in rows),
        "mean_calls": round(sum(r["expert_calls"] for r in rows) / n, 2) if n else None,
        "elapsed_s": round(sum(r["elapsed_s"] for r in rows), 1),
        "mean_elapsed_s": round(sum(r["elapsed_s"] for r in rows) / n, 2) if n else None,
    }


def main() -> int:
    payload = _load(SAMPLES)
    records = {r["sample_id"]: r for r in _load(RECORDS)}
    rows = []
    for sample in payload["samples"]:
        rec = records[sample["sample_id"]]
        order = rec.get("executed_order") or []
        verdict = rec.get("verdict")
        rows.append({
            **sample,
            "verdict": verdict,
            "correct": verdict == sample["label"],
            "abstain": verdict == "Uncertain",
            "first_tool": rec.get("first_tool"),
            "executed_order": "→".join(order),
            "expert_calls": int(rec.get("expert_calls") or 0),
            "probe_score": rec.get("probe_score"),
            "trufor_score": rec.get("trufor_score"),
            "elapsed_s": float(rec.get("elapsed_s") or 0),
            "fake_basis": _basis(order, verdict),
            "first_region_present": _region_present(rec),
            "report_mentions_local_edit": _mentions_local(rec.get("report") or ""),
            "local_edit_basis": _local_edit_basis(rec.get("report") or "", order, verdict),
            "report": rec.get("report"),
            "trace_path": rec.get("trace_path"),
        })

    OUT.mkdir(parents=True, exist_ok=True)
    fields = ["sample_id", "dataset", "group", "label", "variant", "pair_id",
              "path", "mask_path", "verdict", "correct", "abstain", "first_tool",
              "executed_order", "expert_calls", "probe_score", "trufor_score",
              "elapsed_s", "fake_basis", "first_region_present",
              "report_mentions_local_edit", "local_edit_basis", "report",
              "trace_path"]
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows([{k: r.get(k) for k in fields} for r in rows])

    by_dataset = {}
    for dataset in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        by_dataset[dataset] = _summary([r for r in rows if r["dataset"] == dataset])
    overall = _summary(rows)

    def subset(dataset, **kwargs):
        return [r for r in rows if r["dataset"] == dataset
                and all(r.get(k) == v for k, v in kwargs.items())]

    auto_spliced = subset("AutoSplice", label="Fake")
    columbia_spliced = subset("Columbia", label="Fake")
    editbench_original = subset("EditBench", variant="original")
    editbench_edited = subset("EditBench", variant="edited")

    def local_first_rate(rs):
        n = len(rs)
        local = sum(r["first_tool"] == "trufor" for r in rs)
        return {"n": n, "local_first": local,
                "rate": round(local / n, 4) if n else None}

    def fake_basis(rs):
        return dict(Counter(r["fake_basis"] for r in rs if r["verdict"] == "Fake"))

    summary = {
        "schema": "five_dataset_screen40_analysis/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "samples": str(SAMPLES.relative_to(ROOT)),
        "records": str(RECORDS.relative_to(ROOT)),
        "seed": payload.get("seed"),
        "overall": overall,
        "by_dataset": by_dataset,
        "auto_splice_spliced": {
            **local_first_rate(auto_spliced),
            "fake": sum(r["verdict"] == "Fake" for r in auto_spliced),
            "fake_basis": fake_basis(auto_spliced),
        },
        "columbia_spliced": {
            **local_first_rate(columbia_spliced),
            "fake": sum(r["verdict"] == "Fake" for r in columbia_spliced),
            "fake_basis": fake_basis(columbia_spliced),
        },
        "editbench": {
            "original": {**_summary(editbench_original),
                         "local_edit_mention": sum(r["report_mentions_local_edit"]
                                                   for r in editbench_original),
                         "local_edit_basis": sum(r["local_edit_basis"]
                                                 for r in editbench_original)},
            "edited": {**_summary(editbench_edited),
                       "local_edit_mention": sum(r["report_mentions_local_edit"]
                                                 for r in editbench_edited),
                       "local_edit_basis": sum(r["local_edit_basis"]
                                               for r in editbench_edited)},
        },
        "rows": rows,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 五数据集 40 张 Base 快判小试",
        "",
        f"固定种子 `{payload.get('seed')}`；40 张 JPEG-q95；Base Qwen3-VL、fast、"
        "probe+trufor；FIRST LOOK / Real guard / 四宫格 / LoRA 全关。每张单图独立 session，"
        "标签/配对/mask 只在离线统计使用。",
        "",
        "## 总体",
        "",
        "| 数据集 | n | 判对（含弃权分母） | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    def real_display(s):
        return f"{s['real_fp']}/{s['real_n']}" if s["real_n"] else "—"

    for name in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        s = by_dataset[name]
        first = s["first_tool"]
        lines.append(
            f"| {name} | {s['n']} | {s['correct']}/{s['n']} ({s['accuracy']:.1%}) | "
            f"{s['fake_detected']}/{s['fake_n']} | {real_display(s)} | "
            f"{s['abstain']} | {first.get('probe', 0)}/{first.get('trufor', 0)} | "
            f"{s['calls']} | {s['elapsed_s']:.1f} s |")
    s = overall
    lines.append(
        f"| **合计** | {s['n']} | {s['correct']}/{s['n']} ({s['accuracy']:.1%}) | "
        f"{s['fake_detected']}/{s['fake_n']} | {real_display(s)} | "
        f"{s['abstain']} | {s['first_tool'].get('probe', 0)}/{s['first_tool'].get('trufor', 0)} | "
        f"{s['calls']} | {s['elapsed_s']:.1f} s |")
    lines += [
        "",
        f"- 总准确率 **{s['correct']}/{s['n']} = {s['accuracy']:.1%}**，弃权 {s['abstain']} 张计入分母。",
        f"- Fake 检出 **{s['fake_detected']}/{s['fake_n']}**；真图误报 **{s['real_fp']}/{s['real_n']}**。",
        f"- 总调用 {s['calls']} 次，均值 {s['mean_calls']:.2f} 次/图；总耗时 {s['elapsed_s']:.1f} s。",
        "",
        "## 主要观察",
        "",
        "- **首调专家 40/40 都是 probe，没有任何一张首调 TruFor。** 首轮 "
        "`Suspected Region` 也是 40/40 为 `none`；只有 2/40 在 probe 后补调 TruFor"
        "（MNW Midjourney、Columbia sub_07），两张都判 Uncertain，没有转为 Fake。",
        "- 40 张判对 28、判错 8、弃权 4（弃权计入分母）；Fake 检出 15/24，真图误报 "
        "3/16。真图误报为 GenImage 1、MNW 1、AutoSplice 1；Columbia 0。",
        "- AutoSplice 4 对：编辑图 2 张 Fake（都是 probe_only）、2 张 Real；同源真图 "
        "有 1 张 Fake 误报（64392 authentic，probe 0.981）。",
        "- Columbia 4 张 spliced：0 Fake、1 Uncertain（sub_07，probe→TruFor 0.999）、"
        "3 Real；4 张 authentic 全部 Real，包括右边缘高响应的 kodakdcs330_02_sub_01。",
        "- EditBench 8/8 全部 Fake，且全部是 probe 单调用；原图/编辑图各 4/4。"
        "局部编辑只作为“未测量/非必需”的限制出现，未作为 Fake 依据。",
        "",
        "## 拼接图局部首调",
        "",
        "| 子集 | n | 局部首调 | 比例 | 判 Fake | Fake 依据 |",
        "|---|---:|---:|---:|---:|---|",
        f"| AutoSplice 编辑图 | {summary['auto_splice_spliced']['n']} | "
        f"{summary['auto_splice_spliced']['local_first']} | "
        f"{summary['auto_splice_spliced']['rate']:.1%} | "
        f"{summary['auto_splice_spliced']['fake']} | "
        f"{summary['auto_splice_spliced']['fake_basis']} |",
        f"| Columbia spliced | {summary['columbia_spliced']['n']} | "
        f"{summary['columbia_spliced']['local_first']} | "
        f"{summary['columbia_spliced']['rate']:.1%} | "
        f"{summary['columbia_spliced']['fake']} | "
        f"{summary['columbia_spliced']['fake_basis']} |",
        "",
        "## EditBench generated：原图 / 编辑图分开",
        "",
        "| 组 | n | 判 Fake | 判 Real | 弃权 | 首调 probe/trufor | 提到局部编辑 | 局部编辑为依据 | Fake 依据 |",
        "|---|---:|---:|---:|---:|---|---:|---:|---|",
    ]
    for name, rs in (("original（生成原图）", editbench_original),
                     ("edited（局部编辑版）", editbench_edited)):
        sm = _summary(rs)
        first = sm["first_tool"]
        lines.append(
            f"| {name} | {sm['n']} | {sm['fake_detected']} | {sm['fake_missed_real']} | "
            f"{sm['abstain']} | {first.get('probe', 0)}/{first.get('trufor', 0)} | "
            f"{sum(r['report_mentions_local_edit'] for r in rs)} | "
            f"{sum(r['local_edit_basis'] for r in rs)} | "
            f"{dict(Counter(r['fake_basis'] for r in rs if r['verdict'] == 'Fake'))} |")
    lines += [
        "",
        "- EditBench 两组总体真值都按 Fake 计（原图是生成的，编辑图也是生成的），"
        "分开展示是为了看局部编辑是否影响判定与依据。",
        "- 8/8 的 EditBench 报告都只把局部编辑写成“未测量/未检测/非必需”的限制，"
        "**没有一张把局部编辑作为 Fake 的判定依据**；Fake 依据全部是 probe 的整图"
        "AI 生成分数。",
        "",
        "## 逐图",
        "",
        "| dataset | sample | label | variant | verdict | 首调 | 首轮区域 | 调用 | Fake 依据 | 提到局部编辑 | 局部编辑为依据 |",
        "|---|---|---|---|---|---|---|---:|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['dataset']} | `{r['sample_id']}` | {r['label']} | {r['variant'] or ''} | "
            f"{r['verdict']} | {r['first_tool']} | "
            f"{'Y' if r['first_region_present'] else 'none'} | {r['expert_calls']} | "
            f"{r['fake_basis'] or '—'} | {'Y' if r['report_mentions_local_edit'] else 'N'} | "
            f"{'Y' if r['local_edit_basis'] else 'N'} |")
    lines += [
        "",
        "## 产物",
        "",
        "- `samples.json` / `samples.csv`：固定种子选样与规则；",
        "- `records.json` / `run_meta.json` / `traces/`：40 个 session；",
        "- `analysis/per_image.csv` / `summary.json` / `report.md`；",
        "- 工具：`scripts/{build_five_dataset_screen40,run_five_dataset_screen40,"
        "analyze_five_dataset_screen40}.py`。",
        "",
        "## 边界",
        "",
        "40 张开发小试，样本量小，不能外推总体性能；未改 Agent/规则/阈值，未训练。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"overall": overall, "by_dataset": by_dataset,
                      "auto_splice_spliced": summary["auto_splice_spliced"],
                      "columbia_spliced": summary["columbia_spliced"],
                      "editbench": summary["editbench"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
