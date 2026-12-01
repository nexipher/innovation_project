#!/usr/bin/env python3
"""Fast-only Real-closing comparison on the original 20 JPEG-q95 images.

Two variants use the same samples, Base Qwen, PROBE, TruFor, thresholds,
turn/call budgets and TruFor cache:

  baseline  current fast closing rules (fast_real_guard=False)
  guard     one extra closing check when the model is about to close Real
            after a low whole-image score while a local tool is still
            callable and unmeasured

The guard never supplies a label: the model may call a local tool, justify
Real, or return Uncertain.  This script records per-image first tool, first
planning suspicion, whether a follow-up happened, and the final verdict.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
import os
import re
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from main import build_pipeline  # noqa: E402
from utils.logger import SessionLogger  # noqa: E402

MANIFEST = ROOT / "sft_data/dual_mode20_20261130/manifest.json"
SCORES = ROOT / "sft_data/dual_mode20_20261130/independent_scores.json"
TRUFOR_CACHE = ROOT / "sft_data/dual_mode20_20261130/trufor_raw"
OUT_ROOT = ROOT / "sft_data/fast_real_guard_20261201"
FOCUS = ["pair_55810_forged", "pair_53693_forged", "pair_41145_forged",
         "pair_67038_forged", "pair_55526_forged"]


def _load_samples() -> list[dict]:
    samples = json.loads(MANIFEST.read_text(encoding="utf-8"))["samples"]
    if len(samples) != 20:
        raise SystemExit(f"expected 20 samples, got {len(samples)}")
    return samples


def _first_planning(trace: dict) -> tuple[str, str]:
    for turn in trace.get("conversations") or []:
        if turn.get("from") != "gpt":
            continue
        match = re.search(r"<planning>(.*?)</planning>", turn.get("value") or "",
                          re.S | re.I)
        if match:
            planning = match.group(1).strip()
            suspicion = []
            for key in ("Suspected Region", "Suspected Anomalies"):
                found = re.search(rf"{key}\s*:\s*(.+)", planning, re.I)
                if found:
                    suspicion.append(f"{key}: {found.group(1).strip()}")
            return planning, " | ".join(suspicion)
        break
    return "", ""


def _trace_view(path: Path) -> dict:
    trace = json.loads(path.read_text(encoding="utf-8"))
    chain = trace.get("evidence_chain") or []
    order = [token.get("call_id") or token.get("source") for token in chain]
    scores = {}
    for token in chain:
        source = token.get("source")
        raw = token.get("raw_metric")
        if source and isinstance(raw, (int, float)):
            scores[source] = round(float(raw), 6)
    planning, suspicion = _first_planning(trace)
    metadata = trace.get("metadata") or {}
    return {
        "executed_order": order,
        "first_tool": order[0] if order else None,
        "followup_tools": order[1:],
        "executed_probe_score": scores.get("probe_dino_expert"),
        "executed_trufor_score": scores.get("trufor_expert"),
        "first_planning": planning[:1200],
        "first_suspicion": suspicion[:500],
        "guard_checks": metadata.get("fast_real_guard_checks") or [],
        "fast_real_guard": bool(metadata.get("fast_real_guard")),
    }


def _record(sample: dict, result: dict, elapsed: float, score: dict) -> dict:
    trace_path = Path(result["sft_data_path"]).resolve()
    view = _trace_view(trace_path)
    verdict = result["final_verdict"]
    return {
        "sample_id": sample["sample_id"],
        "pair_id": sample.get("pair_id"),
        "class": sample["class"],
        "path": sample["path"],
        "ground_truth": sample["ground_truth"],
        "whole_truth": sample.get("whole_truth"),
        "local_truth": sample.get("local_truth"),
        "mask_fraction": sample.get("mask_fraction"),
        "verdict": verdict.get("verdict"),
        "report": verdict.get("report"),
        "expert_calls": result["expert_call_count"],
        "model_turns": result["model_turn_count"],
        "skipped_duplicate_calls": result["skipped_duplicate_calls"],
        "halting_reason": result["halting_reason"],
        "elapsed_s": round(elapsed, 2),
        "trace_path": str(trace_path.relative_to(ROOT)),
        **view,
        # Fixed independent scores travel with every row, whether or not the
        # model chose that tool in this session.
        "probe_score": score.get("probe_score"),
        "trufor_score": score.get("trufor_score"),
    }


def _summary(records: list[dict]) -> dict:
    correct = sum(1 for r in records if r["verdict"] == r["ground_truth"])
    abstain = sum(1 for r in records if r["verdict"] == "Uncertain")
    authentic = [r for r in records if r["class"] == "authentic"]
    forged = [r for r in records if r["class"] == "forged"]
    generated = [r for r in records if r["class"] == "generated"]
    calls = [int(r["expert_calls"]) for r in records]
    times = [float(r["elapsed_s"]) for r in records]
    return {
        "n": len(records),
        "correct": correct,
        "accuracy": round(correct / len(records), 4),
        "abstain": abstain,
        "coverage": round((len(records) - abstain) / len(records), 4),
        "authentic_n": len(authentic),
        "real_correct": sum(1 for r in authentic if r["verdict"] == "Real"),
        "real_false_positive": sum(1 for r in authentic if r["verdict"] == "Fake"),
        "forged_n": len(forged),
        "forged_detected": sum(1 for r in forged if r["verdict"] == "Fake"),
        "forged_abstained": sum(1 for r in forged if r["verdict"] == "Uncertain"),
        "forged_missed": sum(1 for r in forged if r["verdict"] == "Real"),
        "generated_n": len(generated),
        "generated_detected": sum(1 for r in generated if r["verdict"] == "Fake"),
        "calls_total": sum(calls),
        "calls_mean": round(statistics.mean(calls), 3),
        "elapsed_s_total": round(sum(times), 1),
        "elapsed_s_mean": round(statistics.mean(times), 2),
        "elapsed_s_median": round(statistics.median(times), 2),
        "guard_fired": sum(1 for r in records if r["guard_checks"]),
        "guard_followed": sum(1 for r in records
                              if any(c.get("after_check") == "called"
                                     for c in r["guard_checks"])),
    }


def _run_variant(samples: list[dict], scores: dict, variant: str,
                 guard: bool) -> list[dict]:
    out = OUT_ROOT / variant
    if (out / "records.json").exists():
        raise SystemExit(f"{out} already has records; use a new --out")
    out.mkdir(parents=True, exist_ok=True)
    os.environ["TRUFOR_RESULTS"] = str(TRUFOR_CACHE)
    fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor"),
        request_mode="fast", fast_real_guard=guard)
    records = []
    for index, sample in enumerate(samples, 1):
        logger = SessionLogger(sft_dir=str(out / "traces"))
        fsm._logger = logger
        started = time.perf_counter()
        result = fsm.run(str(ROOT / sample["path"]),
                         ground_truth=sample["ground_truth"])
        elapsed = time.perf_counter() - started
        record = _record(sample, result, elapsed, scores[sample["sample_id"]])
        records.append(record)
        (out / "records.jsonl").open("a", encoding="utf-8").write(
            json.dumps(record, ensure_ascii=False) + "\n")
        print(f"[{variant} {index}/{len(samples)}] {sample['sample_id']} "
              f"verdict={record['verdict']} calls={record['expert_calls']} "
              f"turns={record['model_turns']} guard={len(record['guard_checks'])} "
              f"{elapsed:.1f}s", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "summary.json").write_text(
        json.dumps(_summary(records), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return records


def _focus_rows(baseline: list[dict], guard: list[dict]) -> list[dict]:
    b = {r["sample_id"]: r for r in baseline}
    g = {r["sample_id"]: r for r in guard}
    rows = []
    for sample_id in FOCUS:
        before, after = b[sample_id], g[sample_id]
        if before["verdict"] == "Fake":
            category = "baseline_already_correct"
        elif after["verdict"] == "Fake":
            category = "recovered_after_followup"
        elif after["verdict"] == "Uncertain":
            category = "changed_to_abstain"
        else:
            category = "still_missed"
        rows.append({
            "sample_id": sample_id,
            "probe_score": before["probe_score"],
            "trufor_score": before["trufor_score"],
            "baseline_verdict": before["verdict"],
            "baseline_calls": before["expert_calls"],
            "guard_verdict": after["verdict"],
            "guard_calls": after["expert_calls"],
            "guard_fired": bool(after["guard_checks"]),
            "guard_order": "→".join(after["executed_order"]),
            "category": category,
        })
    return rows


def _write_outputs(samples, baseline, guard) -> None:
    # Early records predate the independent-score columns; fill them from the
    # frozen independent_scores.json so the report never formats None.
    independent = json.loads(SCORES.read_text(encoding="utf-8"))
    for record in list(baseline) + list(guard):
        fixed = independent.get(record["sample_id"], {})
        if record.get("probe_score") is None:
            record["probe_score"] = fixed.get("probe_score")
        if record.get("trufor_score") is None:
            record["trufor_score"] = fixed.get("trufor_score")
    bsum, gsum = _summary(baseline), _summary(guard)
    focus = _focus_rows(baseline, guard)
    comparison = {
        "schema": "fast_real_guard20/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "manifest": str(MANIFEST.relative_to(ROOT)),
        "trufor_cache": str(TRUFOR_CACHE.relative_to(ROOT)),
        "baseline": bsum,
        "guard": gsum,
        "delta": {
            "correct": gsum["correct"] - bsum["correct"],
            "abstain": gsum["abstain"] - bsum["abstain"],
            "real_false_positive": (gsum["real_false_positive"]
                                    - bsum["real_false_positive"]),
            "forged_detected": (gsum["forged_detected"]
                                - bsum["forged_detected"]),
            "forged_missed": gsum["forged_missed"] - bsum["forged_missed"],
            "calls": gsum["calls_total"] - bsum["calls_total"],
            "time_s": round(gsum["elapsed_s_total"] - bsum["elapsed_s_total"], 1),
        },
        "focus": focus,
        "per_image": [
            {
                "sample_id": sample["sample_id"],
                "class": sample["class"],
                "baseline": next(r for r in baseline
                                 if r["sample_id"] == sample["sample_id"]),
                "guard": next(r for r in guard
                              if r["sample_id"] == sample["sample_id"]),
            }
            for sample in samples
        ],
    }
    (OUT_ROOT / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    rows = []
    b = {r["sample_id"]: r for r in baseline}
    g = {r["sample_id"]: r for r in guard}
    for sample in samples:
        sid = sample["sample_id"]
        before, after = b[sid], g[sid]
        rows.append({
            "sample_id": sid,
            "class": sample["class"],
            "ground_truth": sample["ground_truth"],
            "probe_score": before["probe_score"],
            "trufor_score": before["trufor_score"],
            "baseline_verdict": before["verdict"],
            "baseline_calls": before["expert_calls"],
            "baseline_first_tool": before["first_tool"],
            "baseline_followup": "→".join(before["followup_tools"]),
            "baseline_guard": bool(before["guard_checks"]),
            "guard_verdict": after["verdict"],
            "guard_calls": after["expert_calls"],
            "guard_first_tool": after["first_tool"],
            "guard_followup": "→".join(after["followup_tools"]),
            "guard_guard": bool(after["guard_checks"]),
            "guard_first_suspicion": after["first_suspicion"],
            "baseline_time_s": before["elapsed_s"],
            "guard_time_s": after["elapsed_s"],
            "baseline_report": before["report"],
            "guard_report": after["report"],
        })
    with (OUT_ROOT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    _write_report(samples, baseline, guard, bsum, gsum, focus)


def _write_report(samples, baseline, guard, bsum, gsum, focus) -> None:
    b = {r["sample_id"]: r for r in baseline}
    g = {r["sample_id"]: r for r in guard}
    lines = [
        "# 快判 Real 结案条件对照（20 张 JPEG-q95）",
        "",
        f"- 基线变体：`baseline`（`fast_real_guard=False`）",
        f"- 对照变体：`guard`（仅在模型准备判 Real 时增加一次结案检查）",
        f"- 样本：{MANIFEST.relative_to(ROOT)}；同一 Base Qwen、PROBE、TruFor、"
        "阈值、轮数/调用预算和 TruFor 缓存。",
        "- 本轮 baseline 是接口解耦后的当前 fast 版本，不是 §14.7 的旧 fast；"
        "两组只在本轮内比较。",
        "- 弃权计入 20 分母并单列；篡改图检出指总体判 Fake。",
        "",
        "## 指标",
        "",
        "| 指标 | baseline | guard | 变化 |",
        "|---|---:|---:|---:|",
        f"| 总体判对/20 | {bsum['correct']} | {gsum['correct']} | "
        f"{gsum['correct'] - bsum['correct']:+d} |",
        f"| 弃权 | {bsum['abstain']} | {gsum['abstain']} | "
        f"{gsum['abstain'] - bsum['abstain']:+d} |",
        f"| coverage | {bsum['coverage']} | {gsum['coverage']} | "
        f"{gsum['coverage'] - bsum['coverage']:+.4f} |",
        f"| 真图误报/8 | {bsum['real_false_positive']} | "
        f"{gsum['real_false_positive']} | "
        f"{gsum['real_false_positive'] - bsum['real_false_positive']:+d} |",
        f"| 篡改图检出/8 | {bsum['forged_detected']} | "
        f"{gsum['forged_detected']} | "
        f"{gsum['forged_detected'] - bsum['forged_detected']:+d} |",
        f"| 篡改图漏检（Real）/8 | {bsum['forged_missed']} | "
        f"{gsum['forged_missed']} | "
        f"{gsum['forged_missed'] - bsum['forged_missed']:+d} |",
        f"| 生成图检出/4 | {bsum['generated_detected']} | "
        f"{gsum['generated_detected']} | "
        f"{gsum['generated_detected'] - bsum['generated_detected']:+d} |",
        f"| 调用总数/均值 | {bsum['calls_total']}/{bsum['calls_mean']} | "
        f"{gsum['calls_total']}/{gsum['calls_mean']} | "
        f"{gsum['calls_total'] - bsum['calls_total']:+d} |",
        f"| 总耗时/均值 | {bsum['elapsed_s_total']}/{bsum['elapsed_s_mean']} | "
        f"{gsum['elapsed_s_total']}/{gsum['elapsed_s_mean']} | "
        f"{gsum['elapsed_s_total'] - bsum['elapsed_s_total']:+.1f} s |",
        f"| guard 触发/跟进 | — | {gsum['guard_fired']}/{gsum['guard_followed']} | — |",
        "",
        "## 历史漏检 5 张",
        "",
        "| sample | PROBE | TruFor | baseline 判定/调用 | guard 判定/调用 | 类别 |",
        "|---|---:|---:|---|---|---|",
    ]
    for row in focus:
        lines.append(
            f"| `{row['sample_id']}` | {row['probe_score']:.4f} | "
            f"{row['trufor_score']:.4f} | {row['baseline_verdict']} / "
            f"{row['baseline_calls']} | {row['guard_verdict']} / "
            f"{row['guard_calls']} | {row['category']} |")
    counts = Counter(row["category"] for row in focus)
    extra_authentic = sum(
        max(0, g[sample["sample_id"]]["expert_calls"]
            - b[sample["sample_id"]]["expert_calls"])
        for sample in samples if sample["class"] == "authentic")
    extra_forged = sum(
        max(0, g[sample["sample_id"]]["expert_calls"]
            - b[sample["sample_id"]]["expert_calls"])
        for sample in samples if sample["class"] == "forged")
    first_none = sum(
        1 for sample in samples
        if "none" in (g[sample["sample_id"]]["first_suspicion"] or "").lower()
        or "无明显" in (g[sample["sample_id"]]["first_suspicion"] or "")
        or "无可见" in (g[sample["sample_id"]]["first_suspicion"] or "")
        or "无。" in (g[sample["sample_id"]]["first_suspicion"] or ""))
    lines += [
        "",
        "## 结论",
        "",
        f"- 历史漏检 5 张：补测后判对 **{counts.get('recovered_after_followup', 0)}**，"
        f"改为弃权 **{counts.get('changed_to_abstain', 0)}**，"
        f"仍漏检 **{counts.get('still_missed', 0)}**。"
        "另有 `pair_72394_forged` 仍为 Real，因此篡改图 Real 漏检为 "
        f"{bsum['forged_missed']}→{gsum['forged_missed']}。",
        f"- 总体判对不变（{bsum['correct']}→{gsum['correct']}）；弃权 "
        f"{bsum['abstain']}→{gsum['abstain']}；真图误报 "
        f"{bsum['real_false_positive']}→{gsum['real_false_positive']}。",
        f"- 多调用 {gsum['calls_total'] - bsum['calls_total']} 次"
        f"（真实图 {extra_authentic} 次，篡改图 {extra_forged} 次），"
        f"多耗时 {gsum['elapsed_s_total'] - bsum['elapsed_s_total']:.1f} s。",
        f"- 首轮 planning 未提出具体局部疑点的图：**{first_none}/20**。"
        "本批 guard 的补测主要由低整图分触发，而不是视觉局部疑点。",
        "- `55810_forged`/`67038_forged` 在 TruFor 高响应后改为 Uncertain；"
        "`53693_forged`/`41145_forged`/`55526_forged` 仍判 Real（TruFor "
        "0.552/0.549/0.987，模型以可靠性低、中或高响应区域无内容变化为由维持 Real）。"
        "本轮没有把任何一张历史漏检改为 Fake，因此“漏检”减少来自改为弃权，"
        "不是来自补测后判对。",
        "",
    ]
    lines += [
        "",
        "## 逐图",
        "",
        "| sample | 类别 | 首调 | 首轮疑点 | 补测 | baseline | guard | 耗时 s |",
        "|---|---|---|---|---|---|---|---:|",
    ]
    for sample in samples:
        sid = sample["sample_id"]
        before, after = b[sid], g[sid]
        suspicion = (after["first_suspicion"] or "—").replace("|", "/")
        if len(suspicion) > 90:
            suspicion = suspicion[:87] + "..."
        lines.append(
            f"| `{sid}` | {sample['class']} | {after['first_tool'] or '—'} | "
            f"{suspicion} | {'→'.join(after['followup_tools']) or '—'} | "
            f"{before['verdict']} ({before['expert_calls']}) | "
            f"{after['verdict']} ({after['expert_calls']}) | "
            f"{before['elapsed_s']:.1f}/{after['elapsed_s']:.1f} |")
    (OUT_ROOT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=("baseline", "guard", "report"),
                        required=True)
    args = parser.parse_args()
    if not TRUFOR_CACHE.is_dir():
        raise SystemExit(f"missing TruFor cache: {TRUFOR_CACHE}")
    samples = _load_samples()
    scores = json.loads(SCORES.read_text(encoding="utf-8"))
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    if args.variant == "report":
        baseline_path = OUT_ROOT / "baseline/records.json"
        guard_path = OUT_ROOT / "guard/records.json"
        if not baseline_path.exists() or not guard_path.exists():
            raise SystemExit("report needs both baseline/records.json and "
                             "guard/records.json")
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        guard = json.loads(guard_path.read_text(encoding="utf-8"))
        _write_outputs(samples, baseline, guard)
        print(json.dumps({"baseline": _summary(baseline),
                          "guard": _summary(guard)}, ensure_ascii=False, indent=2))
        return 0
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    guard = args.variant == "guard"
    records = _run_variant(samples, scores, args.variant, guard)
    print(json.dumps(_summary(records), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
