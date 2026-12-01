#!/usr/bin/env python3
"""Compare the Base one-image arm with the four-local-view arm."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run"
VIEWS = ROOT / "sft_data/autosplice_visible_fast_20261201/local_views_run"
HINT = ROOT / "sft_data/autosplice_visible_fast_20261201/first_action_hint_base/summary.json"
OUT = ROOT / "sft_data/autosplice_visible_fast_20261201/local_views_comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(path: Path):
    s = _load(path / "summary.json")
    return ({r["sample_id"]: r for r in s["edited"]["rows"]},
            {r["sample_id"]: r for r in s["original"]["rows"]})


def _stats(edited, original):
    e, o = list(edited.values()), list(original.values())
    return {
        "edited": {
            "n": len(e),
            "first_bbox_hit": sum(r["first_bbox_hit"] is True for r in e),
            "direct_local": sum(r["direct_local_call"] for r in e),
            "one_call_fake": sum(r["one_call_fake_correct"] for r in e),
            "fake": sum(r["verdict"] == "Fake" for r in e),
            "real": sum(r["verdict"] == "Real" for r in e),
            "uncertain": sum(r["verdict"] == "Uncertain" for r in e),
            "calls": sum(int(r["expert_calls"] or 0) for r in e),
            "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in e), 1),
        },
        "original": {
            "n": len(o),
            "direct_local": sum(r["direct_local_call"] for r in o),
            "fake_fp": sum(r["verdict"] == "Fake" for r in o),
            "uncertain": sum(r["verdict"] == "Uncertain" for r in o),
            "real_correct": sum(r["verdict"] == "Real" for r in o),
            "calls": sum(int(r["expert_calls"] or 0) for r in o),
            "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in o), 1),
        },
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    be, bo = _rows(BASE)
    ve, vo = _rows(VIEWS)
    if set(be) != set(ve) or set(bo) != set(vo):
        raise SystemExit("Base and view arms do not cover the same samples")
    rows = []
    for sid in sorted(be):
        b, v = be[sid], ve[sid]
        rows.append({
            "sample_id": sid, "class": "edited",
            "base_verdict": b["verdict"], "view_verdict": v["verdict"],
            "base_first_tool": b["first_tool"], "view_first_tool": v["first_tool"],
            "base_bbox_hit": b["first_bbox_hit"], "view_bbox_hit": v["first_bbox_hit"],
            "base_local": b["direct_local_call"], "view_local": v["direct_local_call"],
            "base_one_call_fake": b["one_call_fake_correct"],
            "view_one_call_fake": v["one_call_fake_correct"],
            "base_calls": b["expert_calls"], "view_calls": v["expert_calls"],
            "base_elapsed": b["elapsed_s"], "view_elapsed": v["elapsed_s"],
            "view_report": v["report"],
        })
    for sid in sorted(bo):
        b, v = bo[sid], vo[sid]
        rows.append({
            "sample_id": sid, "class": "original",
            "base_verdict": b["verdict"], "view_verdict": v["verdict"],
            "base_first_tool": b["first_tool"], "view_first_tool": v["first_tool"],
            "base_bbox_hit": None, "view_bbox_hit": None,
            "base_local": b["direct_local_call"], "view_local": v["direct_local_call"],
            "base_one_call_fake": b["one_call_fake_correct"],
            "view_one_call_fake": v["one_call_fake_correct"],
            "base_calls": b["expert_calls"], "view_calls": v["expert_calls"],
            "base_elapsed": b["elapsed_s"], "view_elapsed": v["elapsed_s"],
            "view_report": v["report"],
        })
    fields = list(rows[0])
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    base, views = _stats(be, bo), _stats(ve, vo)
    hint = _load(HINT)
    summary = {
        "schema": "local_views_comparison/1",
        "base": base, "views": views,
        "manual_hint_reference": {
            "local_first": hint["local_first"], "n": hint["n"],
            "note": "§14.18 Base first-action hint reference only",
        },
        "view_input_check": {
            "n": len(_load(VIEWS / "records.json")),
            "all_five_images": all(
                r["first_input_stats"].get("pil_images_attached") == 5
                for r in _load(VIEWS / "records.json")),
        },
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    b, v = base, views
    lines = [
        "# Base 原图 vs Base + 2×2 局部视图",
        "",
        "同一 10 对、同一 Base Qwen/专家/控制器/阈值/TruFor cache；对照组只看原图（§14.14 fast_run），"
        "实验组首轮附 4 个 60%×60%、约 20% 重叠的局部视图。人工提示组 8/10 只作首调参照。",
        "",
        "## 编辑图（10）",
        "",
        "| 指标 | 原图 | 原图 + 局部视图 |",
        "|---|---:|---:|",
        f"| 首轮 bbox 命中真值区域 | {b['edited']['first_bbox_hit']}/10 | **{v['edited']['first_bbox_hit']}/10** |",
        f"| 首轮直接调局部专家 | {b['edited']['direct_local']}/10 | **{v['edited']['direct_local']}/10** |",
        f"| 一次调用判对 Fake | {b['edited']['one_call_fake']}/10 | **{v['edited']['one_call_fake']}/10** |",
        f"| Fake / Real / Uncertain | {b['edited']['fake']} / {b['edited']['real']} / {b['edited']['uncertain']} | **{v['edited']['fake']} / {v['edited']['real']} / {v['edited']['uncertain']}** |",
        f"| 调用总数 | {b['edited']['calls']} | **{v['edited']['calls']}** |",
        f"| 编辑图耗时 | {b['edited']['elapsed']} s | **{v['edited']['elapsed']} s** |",
        "",
        "## 同源未编辑图（10）",
        "",
        "| 指标 | 原图 | 原图 + 局部视图 |",
        "|---|---:|---:|",
        f"| 首轮直接调局部专家 | {b['original']['direct_local']}/10 | **{v['original']['direct_local']}/10** |",
        f"| Fake 误报 | {b['original']['fake_fp']}/10 | **{v['original']['fake_fp']}/10** |",
        f"| Uncertain | {b['original']['uncertain']} | **{v['original']['uncertain']}** |",
        f"| Real 正确 | {b['original']['real_correct']}/10 | **{v['original']['real_correct']}/10** |",
        f"| 调用总数 | {b['original']['calls']} | **{v['original']['calls']}** |",
        f"| 原图耗时 | {b['original']['elapsed']} s | **{v['original']['elapsed']} s** |",
        "",
        f"- 人工提示参照（§14.18，仅首调）：Base 局部首调 {hint['local_first']}/{hint['n']}。",
        f"- 视图输入核查：{summary['view_input_check']['n']}/20 条首轮均报告 5 张 PIL 图；"
        f"all_five={summary['view_input_check']['all_five_images']}。",
        "",
        "## 逐图",
        "",
        "| sample | class | base | views | base tool | views tool | base bbox | views bbox | base local | views local | base 1call | views 1call | calls |",
        "|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['class']} | {r['base_verdict']} | {r['view_verdict']} | "
            f"{r['base_first_tool']} | {r['view_first_tool']} | {r['base_bbox_hit']} | "
            f"{r['view_bbox_hit']} | {r['base_local']} | {r['view_local']} | "
            f"{r['base_one_call_fake']} | {r['view_one_call_fake']} | "
            f"{r['base_calls']}→{r['view_calls']} |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("base", "views")},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
