#!/usr/bin/env python3
"""Compare the §14.14 fast baseline with the fast FIRST LOOK prompt variant."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run"
VAR = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_first_look_run"
OUT = ROOT / "sft_data/autosplice_visible_fast_20261201/first_look_comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(path: Path):
    s = _load(path / "summary.json")
    return ({r["sample_id"]: r for r in s["edited"]["rows"]},
            {r["sample_id"]: r for r in s["original"]["rows"]},
            {r["sample_id"]: r for r in s["known_edited"]["rows"]},
            {r["sample_id"]: r for r in s["known_original"]["rows"]})


def _overall(edited, original):
    rows = list(edited.values()) + list(original.values())
    return {
        "n": len(rows),
        "correct": sum(r["verdict"] == r["ground_truth"] for r in rows),
        "edited_fake": sum(r["verdict"] == "Fake" for r in edited.values()),
        "real_correct": sum(r["verdict"] == "Real" for r in original.values()),
        "original_fake_fp": sum(r["verdict"] == "Fake" for r in original.values()),
        "uncertain": sum(r["verdict"] == "Uncertain" for r in rows),
        "calls": sum(int(r["expert_calls"] or 0) for r in rows),
        "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in rows), 1),
        "verdicts": dict(Counter(r["verdict"] for r in rows)),
    }


def _category(new):
    if new["first_bbox_hit"] is True:
        return ("region_hit_local_first" if new["direct_local_call"]
                else "region_hit_global_first")
    return ("no_region_text_object" if new["first_text_keyword_hit"]
            else "no_region_no_object")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    be, bo, bke, bko = _rows(BASE)
    ve, vo, vke, vko = _rows(VAR)
    rows = []
    for sid in sorted(be):
        b, v = be[sid], ve[sid]
        rows.append({
            "sample_id": sid, "source_id": b["source_id"],
            "review_id": b["review_id"], "class": "edited",
            "baseline_verdict": b["verdict"], "variant_verdict": v["verdict"],
            "baseline_calls": b["expert_calls"], "variant_calls": v["expert_calls"],
            "baseline_first_tool": b["first_tool"], "variant_first_tool": v["first_tool"],
            "baseline_first_bbox_hit": b["first_bbox_hit"],
            "variant_first_bbox_hit": v["first_bbox_hit"],
            "baseline_direct_local": b["direct_local_call"],
            "baseline_one_call_fake": b["one_call_fake_correct"],
            "variant_first_bbox": v["first_bbox"],
            "variant_first_bbox_source": v["first_bbox_source"],
            "variant_first_text_keyword_hit": v["first_text_keyword_hit"],
            "variant_direct_local": v["direct_local_call"],
            "variant_one_call_fake": v["one_call_fake_correct"],
            "category": _category(v),
            "baseline_probe": b["probe_score"], "variant_probe": v["probe_score"],
            "baseline_trufor": b["trufor_score"], "variant_trufor": v["trufor_score"],
            "baseline_elapsed": b["elapsed_s"], "variant_elapsed": v["elapsed_s"],
            "variant_report": v["report"],
            "variant_first_planning": v["first_planning"],
        })
    for sid in sorted(bo):
        b, v = bo[sid], vo[sid]
        rows.append({
            "sample_id": sid, "source_id": b["source_id"],
            "review_id": b["review_id"], "class": "original",
            "baseline_verdict": b["verdict"], "variant_verdict": v["verdict"],
            "baseline_calls": b["expert_calls"], "variant_calls": v["expert_calls"],
            "baseline_first_tool": b["first_tool"], "variant_first_tool": v["first_tool"],
            "baseline_first_bbox_hit": None, "variant_first_bbox_hit": None,
            "baseline_direct_local": b["direct_local_call"],
            "baseline_one_call_fake": b["one_call_fake_correct"],
            "variant_first_bbox": v["first_bbox"], "variant_first_bbox_source": v["first_bbox_source"],
            "variant_first_text_keyword_hit": v["first_text_keyword_hit"],
            "variant_direct_local": v["direct_local_call"],
            "variant_one_call_fake": v["one_call_fake_correct"],
            "category": "original",
            "baseline_probe": b["probe_score"], "variant_probe": v["probe_score"],
            "baseline_trufor": b["trufor_score"], "variant_trufor": v["trufor_score"],
            "baseline_elapsed": b["elapsed_s"], "variant_elapsed": v["elapsed_s"],
            "variant_report": v["report"],
            "variant_first_planning": v["first_planning"],
        })
    fields = list(rows[0])
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    edited = {r["sample_id"]: r for r in rows if r["class"] == "edited"}
    original = {r["sample_id"]: r for r in rows if r["class"] == "original"}
    categories = Counter(r["category"] for r in edited.values())
    base_overall = _overall(be, bo)
    var_overall = _overall(ve, vo)
    base_edited = {
        "n": len(be),
        "first_bbox_hit": sum(r["first_bbox_hit"] is True for r in be.values()),
        "direct_local": sum(r["direct_local_call"] for r in be.values()),
        "one_call_fake": sum(r["one_call_fake_correct"] for r in be.values()),
        "fake": sum(r["verdict"] == "Fake" for r in be.values()),
        "real": sum(r["verdict"] == "Real" for r in be.values()),
        "uncertain": sum(r["verdict"] == "Uncertain" for r in be.values()),
        "calls": sum(int(r["expert_calls"] or 0) for r in be.values()),
        "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in be.values()), 1),
    }
    var_edited = {
        "n": len(ve),
        "first_bbox_hit": sum(r["first_bbox_hit"] is True for r in ve.values()),
        "direct_local": sum(r["direct_local_call"] for r in ve.values()),
        "one_call_fake": sum(r["one_call_fake_correct"] for r in ve.values()),
        "fake": sum(r["verdict"] == "Fake" for r in ve.values()),
        "real": sum(r["verdict"] == "Real" for r in ve.values()),
        "uncertain": sum(r["verdict"] == "Uncertain" for r in ve.values()),
        "calls": sum(int(r["expert_calls"] or 0) for r in ve.values()),
        "elapsed": round(sum(float(r["elapsed_s"] or 0) for r in ve.values()), 1),
    }
    known = {
        "baseline_edited": {k: bke[k]["verdict"] for k in sorted(bke)},
        "variant_edited": {k: vke[k]["verdict"] for k in sorted(vke)},
        "baseline_original": {k: bko[k]["verdict"] for k in sorted(bko)},
        "variant_original": {k: vko[k]["verdict"] for k in sorted(vko)},
        "variant_edited_first_bbox_hit": {k: vke[k]["first_bbox_hit"] for k in sorted(vke)},
        "variant_edited_direct_local": {k: vke[k]["direct_local_call"] for k in sorted(vke)},
        "variant_edited_one_call_fake": {k: vke[k]["one_call_fake_correct"] for k in sorted(vke)},
    }
    summary = {
        "schema": "autosplice_first_look_comparison/1",
        "baseline": {"path": str(BASE.relative_to(ROOT)), "overall": base_overall,
                     "edited": base_edited},
        "variant": {"path": str(VAR.relative_to(ROOT)), "overall": var_overall,
                    "edited": var_edited},
        "categories": dict(categories),
        "known": known,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# AutoSplice 快判首轮观察：基线 vs FIRST LOOK 提示",
        "",
        "同一 10 对 + 43680/42724；每张独立单图。只改 fast 首轮观察提示；"
        "控制器、结案规则、专家、阈值、缓存口径不变。",
        "",
        "## 编辑图（10）",
        "",
        "| 指标 | 基线 | FIRST LOOK |",
        "|---|---:|---:|",
        f"| 首轮 bbox 命中真值区域 | {base_edited['first_bbox_hit']}/10 | **{var_edited['first_bbox_hit']}/10** |",
        f"| 首轮直接调用局部专家 | {base_edited['direct_local']}/10 | **{var_edited['direct_local']}/10** |",
        f"| 一次调用判对 Fake | {base_edited['one_call_fake']}/10 | **{var_edited['one_call_fake']}/10** |",
        f"| Fake / Real / Uncertain | {base_edited['fake']} / {base_edited['real']} / {base_edited['uncertain']} | **{var_edited['fake']} / {var_edited['real']} / {var_edited['uncertain']}** |",
        f"| 调用总数 | {base_edited['calls']} | **{var_edited['calls']}** |",
        f"| 编辑图耗时 | {base_edited['elapsed']} s | **{var_edited['elapsed']} s** |",
        "",
        "首轮分类（FIRST LOOK）：",
        f"- 命中区域且直接局部专家：**{categories.get('region_hit_local_first', 0)}**",
        f"- 命中区域但仍先调全局工具：**{categories.get('region_hit_global_first', 0)}**",
        f"- 未命中区域、文字提到对象：**{categories.get('no_region_text_object', 0)}**",
        f"- 未命中区域、文字也未提对象：**{categories.get('no_region_no_object', 0)}**",
        "",
        "## 全部 20 张选中样本",
        "",
        "| 指标 | 基线 | FIRST LOOK |",
        "|---|---:|---:|",
        f"| 总体判对 | {base_overall['correct']}/20 | **{var_overall['correct']}/20** |",
        f"| 编辑图 Fake | {base_overall['edited_fake']}/10 | **{var_overall['edited_fake']}/10** |",
        f"| 原图 Real 正确 | {base_overall['real_correct']}/10 | **{var_overall['real_correct']}/10** |",
        f"| 原图 Fake 误报 | {base_overall['original_fake_fp']}/10 | **{var_overall['original_fake_fp']}/10** |",
        f"| 弃权 | {base_overall['uncertain']} | **{var_overall['uncertain']}** |",
        f"| 调用总数 | {base_overall['calls']} | **{var_overall['calls']}** |",
        f"| 总耗时 | {base_overall['elapsed']} s | **{var_overall['elapsed']} s** |",
        "",
        "## 已知参照（单列）",
        "",
        f"- 43680_1：基线 {known['baseline_edited'].get('43680_1__known_edited')} → "
        f"FIRST LOOK {known['variant_edited'].get('43680_1__known_edited')}；"
        f"variant 首轮区域 {known['variant_edited_first_bbox_hit'].get('43680_1__known_edited')}，"
        f"直接局部 {known['variant_edited_direct_local'].get('43680_1__known_edited')}，"
        f"一次 Fake {known['variant_edited_one_call_fake'].get('43680_1__known_edited')}。",
        f"- 42724_0：基线 {known['baseline_edited'].get('42724_0__known_edited')} → "
        f"FIRST LOOK {known['variant_edited'].get('42724_0__known_edited')}；"
        f"variant 首轮区域 {known['variant_edited_first_bbox_hit'].get('42724_0__known_edited')}，"
        f"直接局部 {known['variant_edited_direct_local'].get('42724_0__known_edited')}，"
        f"一次 Fake {known['variant_edited_one_call_fake'].get('42724_0__known_edited')}。",
        f"- 43680 原图：{known['baseline_original'].get('43680__known_original')} → "
        f"{known['variant_original'].get('43680__known_original')}；"
        f"42724 原图：{known['baseline_original'].get('42724__known_original')} → "
        f"{known['variant_original'].get('42724__known_original')}。",
        "",
        "## 逐图",
        "",
        "| sample | class | base verdict | var verdict | base tool | var tool | base bbox hit | var bbox hit | base local | var local | base one-call | var one-call | calls (base→var) | category |",
        "|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['class']} | {r['baseline_verdict']} | "
            f"{r['variant_verdict']} | {r['baseline_first_tool']} | {r['variant_first_tool']} | "
            f"{r['baseline_first_bbox_hit']} | {r['variant_first_bbox_hit']} | "
            f"{r['baseline_direct_local'] if 'baseline_direct_local' in r else ''} | "
            f"{r['variant_direct_local']} | "
            f"{r['baseline_one_call_fake'] if 'baseline_one_call_fake' in r else ''} | "
            f"{r['variant_one_call_fake']} | {r['baseline_calls']}→{r['variant_calls']} | "
            f"{r['category']} |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"baseline": base_overall, "variant": var_overall,
                      "baseline_edited": base_edited, "variant_edited": var_edited,
                      "categories": dict(categories), "known": known},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
