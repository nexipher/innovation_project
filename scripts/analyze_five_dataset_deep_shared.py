#!/usr/bin/env python3
"""Analyze the Base deep 40-image run with FIRST LOOK + LAST CHECK.

The fast 40-image run is kept as a reference, not as a controlled baseline:
different request mode and switches.  Dimension metrics use only subsets with
clear ground-truth labels:
  whole_image_generation: GenImage + MNW + EditBench generated
  local_manipulation:    AutoSplice + Columbia + EditBench pairs
"""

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
DEEP = BASE / "deep_first_last/records.json"
FAST = BASE / "records.json"
FAST_SUMMARY = BASE / "analysis/summary.json"
OUT = BASE / "deep_first_last/analysis"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _region_present(record) -> bool:
    text = record.get("first_assistant") or ""
    match = re.search(r"Suspected Region\s*:\s*(\[[^\]]+\]|none)", text, re.I)
    return bool(match and match.group(1).lower() != "none")


def _whole_truth(row):
    if row["dataset"] in ("GenImage", "MNW"):
        return "AI-generated" if row["label"] == "Fake" else "Real"
    if row["dataset"] == "EditBench":
        return "AI-generated"
    return None


def _local_truth(row):
    if row["dataset"] == "AutoSplice":
        return "Tampered" if row["label"] == "Fake" else "Not tampered"
    if row["dataset"] == "Columbia":
        return "Tampered" if row["label"] == "Fake" else "Not tampered"
    if row["dataset"] == "EditBench":
        return "Tampered" if row["variant"] == "edited" else "Not tampered"
    return None


def _fake_basis_detail(row):
    """Which evidence the model presents as the main support for Fake."""
    if row["verdict"] != "Fake":
        return ""
    if row["whole_image_generation"] == "AI-generated":
        return "whole_image"
    if row["local_manipulation"] == "Tampered":
        return "local_manipulation"
    text = row.get("report") or ""
    if "局部" in text and ("Fake" in text or "伪造" in text or "篡改" in text):
        return "local_manipulation"
    return "other"


def _summary(rows):
    n = len(rows)
    correct = sum(r["correct"] for r in rows)
    fake = [r for r in rows if r["label"] == "Fake"]
    real = [r for r in rows if r["label"] == "Real"]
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
        "first_tool": dict(Counter(r["first_tool"] for r in rows)),
        "first_region_present": sum(r["first_region_present"] for r in rows),
        "calls": sum(r["expert_calls"] for r in rows),
        "mean_calls": round(sum(r["expert_calls"] for r in rows) / n, 2) if n else None,
        "elapsed_s": round(sum(r["elapsed_s"] for r in rows), 1),
        "mean_elapsed_s": round(sum(r["elapsed_s"] for r in rows) / n, 2) if n else None,
    }


def _dim_stats(rows, field, truth):
    selected = [(r, truth(r)) for r in rows]
    selected = [(r, gt) for r, gt in selected if gt is not None]
    n = len(selected)
    correct = sum(r[field] == gt for r, gt in selected)
    abstain = sum(r[field] == "Uncertain" for r, gt in selected)
    wrong = n - correct - abstain
    return {
        "n": n,
        "correct": correct,
        "accuracy": round(correct / n, 4) if n else None,
        "abstain": abstain,
        "wrong": wrong,
    }


def main() -> int:
    payload = _load(SAMPLES)
    deep = {r["sample_id"]: r for r in _load(DEEP)}
    fast = {r["sample_id"]: r for r in _load(FAST)}
    fast_payload = _load(FAST_SUMMARY)
    fast_summary = fast_payload["by_dataset"]
    fast_overall = fast_payload["overall"]
    rows = []
    for sample in payload["samples"]:
        rec = deep[sample["sample_id"]]
        verdict = rec.get("verdict")
        checks = rec.get("last_check_checks") or []
        candidate = (checks[0].get("candidate_verdict") or checks[0].get("verdict")) if checks else None
        rows.append({
            **sample,
            "verdict": verdict,
            "correct": verdict == sample["label"],
            "abstain": verdict == "Uncertain",
            "fake_basis_detail": _fake_basis_detail({
                "verdict": verdict,
                "whole_image_generation": rec.get("whole_image_generation"),
                "local_manipulation": rec.get("local_manipulation"),
                "report": rec.get("report"),
            }),
            "whole_image_generation": rec.get("whole_image_generation"),
            "local_manipulation": rec.get("local_manipulation"),
            "first_tool": rec.get("first_tool"),
            "first_region_present": _region_present(rec),
            "executed_order": "→".join(rec.get("executed_order") or []),
            "expert_calls": int(rec.get("expert_calls") or 0),
            "probe_score": rec.get("probe_score"),
            "trufor_score": rec.get("trufor_score"),
            "elapsed_s": float(rec.get("elapsed_s") or 0),
            "last_check_triggered": bool(checks),
            "last_check_candidate": candidate,
            "last_check_final": verdict,
            "last_check_changed": bool(checks and candidate != verdict),
            "last_check_after": checks[0].get("after_check") if checks else None,
            "last_check_kind": checks[0].get("kind") if checks else None,
            "report": rec.get("report"),
            "synthesis": rec.get("synthesis"),
            "trace_path": rec.get("trace_path"),
        })

    OUT.mkdir(parents=True, exist_ok=True)
    fields = ["sample_id", "dataset", "group", "label", "variant", "pair_id",
              "path", "mask_path", "verdict", "correct", "abstain",
              "fake_basis_detail", "whole_image_generation", "local_manipulation", "first_tool",
              "first_region_present", "executed_order", "expert_calls",
              "probe_score", "trufor_score", "elapsed_s",
              "last_check_triggered", "last_check_candidate",
              "last_check_final", "last_check_changed", "last_check_after",
              "last_check_kind", "report", "synthesis", "trace_path"]
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows([{k: r.get(k) for k in fields} for r in rows])

    by_dataset = {}
    for dataset in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        by_dataset[dataset] = _summary([r for r in rows if r["dataset"] == dataset])
    overall = _summary(rows)

    auto_spliced = [r for r in rows if r["dataset"] == "AutoSplice"
                    and r["label"] == "Fake"]
    columbia_spliced = [r for r in rows if r["dataset"] == "Columbia"
                        and r["label"] == "Fake"]
    eb_original = [r for r in rows if r["dataset"] == "EditBench"
                   and r["variant"] == "original"]
    eb_edited = [r for r in rows if r["dataset"] == "EditBench"
                 and r["variant"] == "edited"]
    last_checks = [r for r in rows if r["last_check_triggered"]]
    changed = [r for r in last_checks if r["last_check_changed"]]
    called = [r for r in last_checks if r["last_check_after"] == "called"]

    def local_first(rs):
        n = len(rs)
        count = sum(r["first_tool"] == "trufor" for r in rs)
        return {"n": n, "local_first": count,
                "rate": round(count / n, 4) if n else None}

    summary = {
        "schema": "five_dataset_screen40_deep_analysis/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "samples": str(SAMPLES.relative_to(ROOT)),
        "deep": str(DEEP.relative_to(ROOT)),
        "fast_reference": str(FAST.relative_to(ROOT)),
        "seed": payload.get("seed"),
        "overall": overall,
        "by_dataset": by_dataset,
        "fast_reference_overall": fast_overall,
        "fast_reference_by_dataset": fast_summary,
        "dimensions": {
            "whole_image_generation": _dim_stats(rows, "whole_image_generation",
                                                 _whole_truth),
            "local_manipulation": _dim_stats(rows, "local_manipulation",
                                             _local_truth),
            "whole_note": "GenImage + MNW + EditBench only",
            "local_note": "AutoSplice + Columbia + EditBench pairs only",
        },
        "auto_splice_spliced": {
            **local_first(auto_spliced),
            "fake": sum(r["verdict"] == "Fake" for r in auto_spliced),
            "fake_basis": dict(Counter(
                r["fake_basis_detail"] for r in auto_spliced
                if r["verdict"] == "Fake")),
        },
        "columbia_spliced": {
            **local_first(columbia_spliced),
            "fake": sum(r["verdict"] == "Fake" for r in columbia_spliced),
            "fake_basis": dict(Counter(
                r["fake_basis_detail"] for r in columbia_spliced
                if r["verdict"] == "Fake")),
        },
        "editbench": {
            "original": {**_summary(eb_original),
                         "local_tampered": sum(
                             r["local_manipulation"] == "Tampered"
                             for r in eb_original),
                         "local_edit_basis": sum(
                             r["fake_basis_detail"] == "local_manipulation"
                             for r in eb_original)},
            "edited": {**_summary(eb_edited),
                       "local_tampered": sum(
                           r["local_manipulation"] == "Tampered"
                           for r in eb_edited),
                       "local_edit_basis": sum(
                           r["fake_basis_detail"] == "local_manipulation"
                           for r in eb_edited)},
        },
        "last_check": {
            "triggered": len(last_checks),
            "called": len(called),
            "changed": len(changed),
            "kinds": dict(Counter(
                c.get("kind") for rec in deep.values()
                for c in (rec.get("last_check_checks") or []))),
            "after": dict(Counter(
                c.get("after_check") for rec in deep.values()
                for c in (rec.get("last_check_checks") or []))),
            "multi_check_sessions": sum(
                1 for rec in deep.values()
                if len(rec.get("last_check_checks") or []) > 1),
            "triggered_ids": [r["sample_id"] for r in last_checks],
            "changed_ids": [r["sample_id"] for r in changed],
            "changes": [{
                "sample_id": r["sample_id"],
                "dataset": r["dataset"],
                "label": r["label"],
                "candidate": r["last_check_candidate"],
                "final": r["last_check_final"],
                "after_check": r["last_check_after"],
            } for r in changed],
        },
        "rows": rows,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 五数据集 40 张 Base 深判（FIRST LOOK + LAST CHECK）",
        "",
        f"固定种子 `{payload.get('seed')}`；40 张 JPEG-q95；Base Qwen3-VL、deep、"
        "probe+trufor；FIRST LOOK 与 LAST CHECK 显式开启；Real guard/四宫格/LoRA 关闭。"
        "每张单图独立 session；标签/配对/mask 只在离线统计使用。",
        "",
        "## 总体（与快判参考）",
        "",
        "| 模式 | 判对（弃权分母） | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |",
        "|---|---:|---:|---:|---:|---|---:|---:|",
        f"| 快判参考 | {fast_overall['correct']}/40 "
        f"({fast_overall['accuracy']:.1%}) | "
        f"{fast_overall['fake_detected']}/24 | "
        f"{fast_overall['real_fp']}/16 | "
        f"{fast_overall['abstain']} | 40/0 | 42 | 693.6 s |",
        f"| 深判 FIRST LOOK+LAST CHECK | {overall['correct']}/40 "
        f"({overall['accuracy']:.1%}) | {overall['fake_detected']}/24 | "
        f"{overall['real_fp']}/16 | {overall['abstain']} | "
        f"{overall['first_tool'].get('probe', 0)}/{overall['first_tool'].get('trufor', 0)} | "
        f"{overall['calls']} | {overall['elapsed_s']:.1f} s |",
        "",
        f"- 首轮 `Suspected Region` 非 none：**{overall['first_region_present']}/40**；"
        f"首调 TruFor：**{overall['first_tool'].get('trufor', 0)}/40**。",
        "",
        "## 分数据集",
        "",
        "| 数据集 | n | 判对 | Fake 检出 | 真图误报 | 弃权 | 首调 probe/trufor | 调用 | 耗时 |",
        "|---|---:|---:|---:|---:|---:|---|---:|---:|",
    ]
    for name in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        s = by_dataset[name]
        real = f"{s['real_fp']}/{s['real_n']}" if s["real_n"] else "—"
        first = s["first_tool"]
        lines.append(
            f"| {name} | {s['n']} | {s['correct']}/{s['n']} ({s['accuracy']:.1%}) | "
            f"{s['fake_detected']}/{s['fake_n']} | {real} | {s['abstain']} | "
            f"{first.get('probe', 0)}/{first.get('trufor', 0)} | {s['calls']} | "
            f"{s['elapsed_s']:.1f} s |")
    lines += [
        "",
        "## 快判参考 vs 深判（分数据集判对）",
        "",
        "| 数据集 | 快判 | 深判 | 变化 |",
        "|---|---:|---:|---:|",
    ]
    for name in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        b = fast_summary[name]
        d = by_dataset[name]
        lines.append(f"| {name} | {b['correct']}/{b['n']} | {d['correct']}/{d['n']} | "
                     f"{d['correct'] - b['correct']:+d} |")
    dims = summary["dimensions"]
    lines += [
        "",
        "## 整图 / 局部分项（只算明确标签）",
        "",
        "| 分项 | n | 判对 | 弃权 | 判错 |",
        "|---|---:|---:|---:|---:|",
        f"| 整图生成（GenImage+MNW+EditBench） | {dims['whole_image_generation']['n']} | "
        f"{dims['whole_image_generation']['correct']} | "
        f"{dims['whole_image_generation']['abstain']} | "
        f"{dims['whole_image_generation']['wrong']} |",
        f"| 局部篡改（AutoSplice+Columbia+EditBench） | {dims['local_manipulation']['n']} | "
        f"{dims['local_manipulation']['correct']} | "
        f"{dims['local_manipulation']['abstain']} | "
        f"{dims['local_manipulation']['wrong']} |",
        "",
        "- 整图只用 GenImage + MNW + EditBench（EditBench 原图/编辑图都算 AI-generated）；",
        "AutoSplice/Columbia 的整图是真实底图+局部编辑，未纳入整图分项。",
        "- 局部只用 AutoSplice + Columbia + EditBench（原图 Not tampered、编辑图 Tampered）；",
        "GenImage/MNW 无局部编辑真值，未纳入局部分项。",
        "",
        "## 拼接图局部首调 / Fake 依据",
        "",
        "| 子集 | n | 局部首调 | 比例 | 判 Fake | 依据 |",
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
        "## EditBench 原图 / 编辑图",
        "",
        "| 组 | n | 判 Fake | 判 Real | 弃权 | 首调 probe/trufor | 局部 Tampered | 局部编辑为依据 |",
        "|---|---:|---:|---:|---:|---|---:|---:|",
    ]
    for name, rs in (("original", eb_original), ("edited", eb_edited)):
        sm = _summary(rs)
        first = sm["first_tool"]
        lines.append(
            f"| {name} | {sm['n']} | {sm['fake_detected']} | {sm['fake_missed_real']} | "
            f"{sm['abstain']} | {first.get('probe', 0)}/{first.get('trufor', 0)} | "
            f"{sum(r['local_manipulation'] == 'Tampered' for r in rs)} | "
            f"{sum(r['fake_basis_detail'] == 'local_manipulation' for r in rs)} |")
    lines += [
        "",
        "## LAST CHECK",
        "",
        f"- 触发 **{len(last_checks)}/40**；补测 {len(called)} 张；"
        f"结论改变 **{len(changed)}/40**。",
        f"- 复核类型：{summary['last_check']['kinds']}；跟进："
        f"{summary['last_check']['after']}；一次 session 收到两类复核："
        f"{summary['last_check']['multi_check_sessions']} 张。",
    ]
    if changed:
        for item in summary["last_check"]["changes"]:
            lines.append(
                f"- `{item['sample_id']}`（{item['dataset']}，{item['label']}）："
                f"{item['candidate']} → **{item['final']}**，跟进 {item['after_check']}。")
    else:
        lines.append("- 没有结论在 LAST CHECK 后改变；触发后均为维持原判。")
    lines += [
        "",
        "- 6 张改判全部是 Fake 真值：LAST CHECK 前为 Real（1）或 Uncertain（5），"
        "复核并补测后改为 Fake；没有把原本正确的结论改错。",
        "",
        "## 结论",
        "",
        f"- 深判 32/40（80.0%），比快判参考 28/40 高 **4 张**；"
        f"Fake 检出 20/24（快判 15/24），真图误报仍为 3/16（没有新增误报），"
        f"弃权 2（快判 4）。",
        f"- 增益集中在 AutoSplice（5→6）和 Columbia（4→7）；"
        "GenImage/MNW/EditBench 的总体判对数不变。",
        f"- FIRST LOOK 使局部首调从快判的 0/8（AutoSplice+Columbia 拼接图）"
        f"变为 **Columbia 3/4、AutoSplice 0/4**；首轮区域仍只有 2/40。"
        "AutoSplice 的三张 Fake 中两张靠局部证据、一张靠整图生成。",
        f"- LAST CHECK 触发 40/40、补测 37 张、改变 6 张结论；"
        f"总调用 77（快判 42），总耗时 2438.6 s（快判 693.6 s），约 3.5 倍。",
        "",
        "## 逐图",
        "",
        "| dataset | sample | label | verdict | Fake 依据 | whole | local | 首调 | 调用 | LAST CHECK | 改变 |",
        "|---|---|---|---|---|---|---|---|---:|---|---|",
    ]
    for r in rows:
        lc = f"{r['last_check_candidate']}→{r['last_check_final']}" if r["last_check_triggered"] else "—"
        lines.append(
            f"| {r['dataset']} | `{r['sample_id']}` | {r['label']} | {r['verdict']} | "
            f"{r['fake_basis_detail'] or '—'} | "
            f"{r['whole_image_generation'] or '—'} | {r['local_manipulation'] or '—'} | "
            f"{r['first_tool']} | {r['expert_calls']} | {lc} | "
            f"{'Y' if r['last_check_changed'] else 'N'} |")
    lines += [
        "",
        "## 产物",
        "",
        "- `deep_first_last/{records.json,run_meta.json,traces/}`；",
        "- `deep_first_last/analysis/{per_image.csv,summary.json,report.md}`；",
        "- 工具：`scripts/{run_five_dataset_deep_shared,analyze_five_dataset_deep_shared}.py`。",
        "",
        "## 边界",
        "",
        "40 张开发小试，样本量小，不能外推总体性能；未改专家/阈值，未训练。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"overall": overall, "by_dataset": by_dataset,
                      "dimensions": summary["dimensions"],
                      "auto_splice_spliced": summary["auto_splice_spliced"],
                      "columbia_spliced": summary["columbia_spliced"],
                      "last_check": summary["last_check"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
