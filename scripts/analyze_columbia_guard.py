#!/usr/bin/env python3
"""Compare the Columbia 25-image fast run with and without the Real guard.

The baseline is the existing ``fast_run/records.json``; the guard run is the
new ``fast_run_guard_20261201/records.json``.  The comparison is descriptive:
how many of the seven previously missed spliced images changed, whether any
authentic image became a new false positive, whether the first-tool path was
preserved, and the extra calls/time.
"""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/columbia_uncompressed_20261201"
BASELINE = BASE / "fast_run/records.json"
GUARD = BASE / "fast_run_guard_20261201/records.json"
TRUFOR = BASE / "trufor_analysis/per_image.csv"
OUT = BASE / "guard_comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _scores() -> dict:
    with TRUFOR.open(encoding="utf-8") as handle:
        return {row["sample_id"]: row for row in csv.DictReader(handle)}


def _calls(records) -> int:
    return sum(int(r.get("expert_calls") or 0) for r in records)


def _elapsed(records) -> float:
    return round(sum(float(r.get("elapsed_s") or 0) for r in records), 1)


def main() -> int:
    baseline = {r["sample_id"]: r for r in _load(BASELINE)}
    guard = {r["sample_id"]: r for r in _load(GUARD)}
    independent = _scores()
    manifest = _load(BASE / "manifest.json")["samples"]
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    for sample in manifest:
        sid = sample["sample_id"]
        b, g = baseline[sid], guard[sid]
        b_first = b.get("first_tool")
        g_first = g.get("first_tool")
        checks = g.get("fast_real_guard_checks") or []
        row = {
            "sample_id": sid,
            "kind": sample["kind"],
            "baseline_verdict": b.get("verdict"),
            "guard_verdict": g.get("verdict"),
            "changed": b.get("verdict") != g.get("verdict"),
            "baseline_first_tool": b_first,
            "guard_first_tool": g_first,
            "local_first_preserved": bool(b_first == "trufor" and g_first == "trufor"),
            "baseline_order": "→".join(b.get("executed_order") or []),
            "guard_order": "→".join(g.get("executed_order") or []),
            "baseline_calls": int(b.get("expert_calls") or 0),
            "guard_calls": int(g.get("expert_calls") or 0),
            "call_delta": int(g.get("expert_calls") or 0) - int(b.get("expert_calls") or 0),
            "baseline_elapsed_s": float(b.get("elapsed_s") or 0),
            "guard_elapsed_s": float(g.get("elapsed_s") or 0),
            "elapsed_delta_s": round(float(g.get("elapsed_s") or 0)
                                     - float(b.get("elapsed_s") or 0), 2),
            "probe_score": g.get("probe_score"),
            "trufor_score": g.get("trufor_score"),
            "independent_trufor_score": float(independent[sid]["trufor_score"]),
            "guard_triggered": bool(checks),
            "guard_check_count": len(checks),
            "guard_after_checks": [c.get("after_check") for c in checks],
            "baseline_report": b.get("report"),
            "guard_report": g.get("report"),
        }
        rows.append(row)

    spliced = [r for r in rows if r["kind"] == "spliced"]
    auth = [r for r in rows if r["kind"] == "authentic"]
    b_spliced_fake = [r for r in spliced if r["baseline_verdict"] == "Fake"]
    g_spliced_fake = [r for r in spliced if r["guard_verdict"] == "Fake"]
    b_spliced_real = [r for r in spliced if r["baseline_verdict"] == "Real"]
    recovered = [r for r in b_spliced_real if r["guard_verdict"] == "Fake"]
    recovered_uncertain = [r for r in b_spliced_real if r["guard_verdict"] == "Uncertain"]
    still_real = [r for r in b_spliced_real if r["guard_verdict"] == "Real"]
    degraded = [r for r in b_spliced_fake if r["guard_verdict"] != "Fake"]
    b_auth_fp = [r for r in auth if r["baseline_verdict"] == "Fake"]
    g_auth_fp = [r for r in auth if r["guard_verdict"] == "Fake"]
    new_fp = [r for r in auth if r["baseline_verdict"] == "Real"
              and r["guard_verdict"] == "Fake"]
    new_uncertain = [r for r in auth if r["baseline_verdict"] == "Real"
                     and r["guard_verdict"] == "Uncertain"]
    still_real_auth = [r for r in auth if r["guard_verdict"] == "Real"]

    b_local = sum(1 for r in spliced if r["baseline_first_tool"] == "trufor")
    g_local = sum(1 for r in spliced if r["guard_first_tool"] == "trufor")
    preserved_local = sum(1 for r in spliced if r["local_first_preserved"])
    focus = [r for r in rows if r["sample_id"] ==
             "columbia__kodakdcs330_02_sub_01__authentic"][0]

    summary = {
        "schema": "columbia_guard_comparison/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "baseline": str(BASELINE.relative_to(ROOT)),
        "guard": str(GUARD.relative_to(ROOT)),
        "spliced": {
            "n": len(spliced),
            "baseline_fake": len(b_spliced_fake),
            "guard_fake": len(g_spliced_fake),
            "baseline_missed": len(b_spliced_real),
            "recovered_fake": len(recovered),
            "recovered_uncertain": len(recovered_uncertain),
            "still_real": len(still_real),
            "degraded_from_fake": len(degraded),
            "recovered_ids": [r["sample_id"] for r in recovered],
            "recovered_uncertain_ids": [r["sample_id"] for r in recovered_uncertain],
            "still_real_ids": [r["sample_id"] for r in still_real],
            "degraded_ids": [r["sample_id"] for r in degraded],
        },
        "authentic": {
            "n": len(auth),
            "baseline_fp": len(b_auth_fp),
            "guard_fp": len(g_auth_fp),
            "new_fp": len(new_fp),
            "new_uncertain": len(new_uncertain),
            "still_real": len(still_real_auth),
            "new_fp_ids": [r["sample_id"] for r in new_fp],
            "new_uncertain_ids": [r["sample_id"] for r in new_uncertain],
        },
        "calls": {
            "baseline": _calls(list(baseline.values())),
            "guard": _calls(list(guard.values())),
            "delta": _calls(list(guard.values())) - _calls(list(baseline.values())),
            "baseline_spliced": _calls([baseline[r["sample_id"]] for r in spliced]),
            "guard_spliced": _calls([guard[r["sample_id"]] for r in spliced]),
            "baseline_auth": _calls([baseline[r["sample_id"]] for r in auth]),
            "guard_auth": _calls([guard[r["sample_id"]] for r in auth]),
        },
        "timing": {
            "baseline_s": _elapsed(list(baseline.values())),
            "guard_s": _elapsed(list(guard.values())),
            "delta_s": round(_elapsed(list(guard.values()))
                             - _elapsed(list(baseline.values())), 1),
        },
        "first_tool": {
            "baseline_local_spliced": b_local,
            "guard_local_spliced": g_local,
            "preserved_local": preserved_local,
        },
        "guard": {
            "triggered": sum(1 for r in rows if r["guard_triggered"]),
            "triggered_spliced": sum(1 for r in spliced if r["guard_triggered"]),
            "triggered_auth": sum(1 for r in auth if r["guard_triggered"]),
            "after_called": sum(1 for r in rows for c in r["guard_after_checks"]
                                if c == "called"),
            "after_concluded": sum(1 for r in rows for c in r["guard_after_checks"]
                                   if c == "concluded_without_new_measurement"),
        },
        "focus_right_edge_authentic": focus,
        "rows": rows,
    }
    (OUT / "comparison.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Columbia 25 图 — 快判 Real 结案 guard 回归",
        "",
        "基线为现有 `fast_run/records.json`；guard 为新增 `fast_run_guard_20261201/`。"
        "同一批 q95、同一 Base Qwen、PROBE/TruFor、阈值、预算；FIRST LOOK 关闭。",
        "",
        "## 总体",
        "",
        "| 指标 | 基线 | guard | 变化 |",
        "|---|---:|---:|---:|",
        f"| 拼接图判 Fake | {len(b_spliced_fake)}/15 | {len(g_spliced_fake)}/15 | "
        f"{len(g_spliced_fake) - len(b_spliced_fake):+d} |",
        f"| 原漏检 7 张中判 Fake | 0/7 | {len(recovered)}/7 | +{len(recovered)} |",
        f"| 原漏检 7 张中判 Uncertain | 0/7 | {len(recovered_uncertain)}/7 | "
        f"+{len(recovered_uncertain)} |",
        f"| 原漏检 7 张中仍判 Real | 7/7 | {len(still_real)}/7 | "
        f"{len(still_real) - 7:+d} |",
        f"| 真图判 Fake | {len(b_auth_fp)}/10 | {len(g_auth_fp)}/10 | "
        f"{len(g_auth_fp) - len(b_auth_fp):+d} |",
        f"| 真图判 Uncertain | 0/10 | {len(new_uncertain)}/10 | "
        f"+{len(new_uncertain)} |",
        f"| 调用总数 | {summary['calls']['baseline']} | {summary['calls']['guard']} | "
        f"{summary['calls']['delta']:+d} |",
        f"| 总耗时 | {summary['timing']['baseline_s']:.1f} s | "
        f"{summary['timing']['guard_s']:.1f} s | {summary['timing']['delta_s']:+.1f} s |",
        f"| 拼接图局部首调 | {b_local}/15 | {g_local}/15 | {g_local - b_local:+d} |",
        f"| guard 触发 | — | {summary['guard']['triggered']}/25 | — |",
        "",
        "## 原漏检 7 张",
        "",
        "| sample | 基线 | guard | 首调 | guard 调用 | 额外调用 | 独立 TruFor | guard 触发/跟进 |",
        "|---|---|---|---|---|---:|---:|---|",
    ]
    for r in [x for x in rows if x["kind"] == "spliced" and x["baseline_verdict"] == "Real"]:
        checks = f"{r['guard_check_count']} / {','.join(str(c) for c in r['guard_after_checks']) or '—'}"
        lines.append(
            f"| `{r['sample_id']}` | {r['baseline_verdict']} | {r['guard_verdict']} | "
            f"{r['guard_first_tool']} | {r['guard_order']} | {r['call_delta']:+d} | "
            f"{r['independent_trufor_score']:.4f} | {checks} |")
    lines += [
        "",
        f"- 挽回为 Fake：{', '.join(r['sample_id'] for r in recovered) or '无'}。",
        f"- 改为 Uncertain：{', '.join(r['sample_id'] for r in recovered_uncertain) or '无'}。",
        f"- 仍为 Real：{', '.join(r['sample_id'] for r in still_real) or '无'}。",
        "",
        "## 真图 10 张",
        "",
        "| sample | 基线 | guard | 首调 | guard 调用 | PROBE | 独立 TruFor | guard 触发 |",
        "|---|---|---|---|---|---:|---:|---|",
    ]
    for r in auth:
        lines.append(
            f"| `{r['sample_id']}` | {r['baseline_verdict']} | {r['guard_verdict']} | "
            f"{r['guard_first_tool']} | {r['guard_order']} | "
            f"{r['probe_score'] if r['probe_score'] is not None else '—'} | "
            f"{r['independent_trufor_score']:.4f} | "
            f"{'Y' if r['guard_triggered'] else 'N'} |")
    lines += [
        "",
        f"- 新增真图 Fake 误报：**{len(new_fp)}/10**"
        f"（{', '.join(r['sample_id'] for r in new_fp) or '无'}）。",
        f"- 新增真图 Uncertain：**{len(new_uncertain)}/10**"
        f"（{', '.join(r['sample_id'] for r in new_uncertain) or '无'}）。",
        "",
        "## 右边缘高响应真图（重点）",
        "",
        f"- `{focus['sample_id']}`：基线 **{focus['baseline_verdict']}**，"
        f"guard **{focus['guard_verdict']}**；首调 `{focus['guard_first_tool']}`，"
        f"guard 调用 `{focus['guard_order']}`，额外调用 {focus['call_delta']:+d}。",
        f"- PROBE `{focus['probe_score']}`，独立 TruFor `{focus['independent_trufor_score']:.4f}`；"
        f"guard 触发 {focus['guard_check_count']} 次，跟进 "
        f"{focus['guard_after_checks'] or '—'}。",
        f"- guard 报告：{focus['guard_report']}",
        "- 该图 TruFor 的高响应主要在右边缘窄条和底部椅脚/轮子；guard 触发后模型"
        "**没有调用 TruFor**，仍判 Real。没有新增误报，但这也说明“高响应非内容区”"
        "没有被模型当作编辑证据。",
        "",
        "## 为什么 0 张改判",
        "",
        "- guard 在 7 张原漏检上全部触发；6 张补调了 TruFor，1 张"
        "（`nikond70_canonxt_sub_04`）以“无局部可疑区域”说明后直接维持 Real。",
        "- 6 张补调的 TruFor 独立分数为 **0.8353–0.9999**，异常图/可靠性图也在"
        "编辑区给出高响应；但模型在报告里一致地以“高响应只是候选、"
        "没有具体内容变化证据”为由维持 Real。",
        "- 这正是当前提示词的高门槛：它没有被高分直接推成 Fake，但也没有把"
        "“可靠区域的高响应 + 原图中的弱疑点”组合成足以判 Fake 的局部证据。"
        "因此 0 张改判不是 guard 没触发，而是模型对局部证据的采信标准没有改变。",
        "- 代价是 +7 次调用、+154.4 s；收益是 0 张改判，真图 0 新增 Fake/Uncertain。"
        "按当前行为，不建议直接采用该 guard 作为默认快判规则。",
        "",
        "## 首调路径",
        "",
        f"- 拼接图局部首调：基线 {b_local}/15 → guard {g_local}/15；"
        f"基线局部首调被保留 {preserved_local}/{b_local}。",
        "- 逐图首调见 `per_image.csv` 的 `baseline_first_tool` / `guard_first_tool`；"
        "guard 只在模型准备判 Real 时追加检查，不改变首轮看图/选工具规则。",
        "",
        "## 产物",
        "",
        "- `fast_run_guard_20261201/{records.json,run_meta.json,traces/}`；",
        "- `guard_comparison/{per_image.csv,comparison.json,report.md}`；",
        "- `guard_run.log`；工具 `scripts/{run_columbia_dev_fast,analyze_columbia_guard}.py`。",
        "",
        "## 边界",
        "",
        "只跑 Columbia 15+10 开发集；未改专家、阈值、深判，未训练，FIRST LOOK 关闭。"
        "样本量小，不能外推总体性能。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items()
                      if k in ("spliced", "authentic", "calls", "timing",
                               "first_tool", "guard")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
