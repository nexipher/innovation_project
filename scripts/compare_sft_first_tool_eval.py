#!/usr/bin/env python3
"""Compare Base and LoRA on the original 10 AutoSplice blind-review pairs."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run"
LORA = ROOT / "sft_data/autosplice_visible_fast_20261201/lora_eval"
OUT = ROOT / "sft_data/autosplice_visible_fast_20261201/sft_first_tool_eval_comparison"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(path: Path):
    s = _load(path / "summary.json")
    return ({r["sample_id"]: r for r in s["edited"]["rows"]},
            {r["sample_id"]: r for r in s["original"]["rows"]},
            {r["sample_id"]: r for r in s["known_edited"]["rows"]},
            {r["sample_id"]: r for r in s["known_original"]["rows"]})


def _block(label, edited, original):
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


def _category(row):
    if row["first_bbox_hit"] is True:
        return ("region_hit_local_first" if row["direct_local_call"]
                else "region_hit_global_first")
    return ("no_region_text_object" if row["first_text_keyword_hit"]
            else "no_region_no_object")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    be, bo, bke, bko = _rows(BASE)
    le, lo, lke, lko = _rows(LORA)
    rows = []
    for sid in sorted(be):
        b, x = be[sid], le[sid]
        rows.append({
            "sample_id": sid, "class": "edited", "review_id": b["review_id"],
            "base_verdict": b["verdict"], "lora_verdict": x["verdict"],
            "base_calls": b["expert_calls"], "lora_calls": x["expert_calls"],
            "base_first_tool": b["first_tool"], "lora_first_tool": x["first_tool"],
            "base_bbox_hit": b["first_bbox_hit"], "lora_bbox_hit": x["first_bbox_hit"],
            "base_local": b["direct_local_call"], "lora_local": x["direct_local_call"],
            "base_one_call_fake": b["one_call_fake_correct"],
            "lora_one_call_fake": x["one_call_fake_correct"],
            "base_probe": b["probe_score"], "lora_probe": x["probe_score"],
            "base_trufor": b["trufor_score"], "lora_trufor": x["trufor_score"],
            "lora_category": _category(x),
            "base_report": b["report"], "lora_report": x["report"],
        })
    for sid in sorted(bo):
        b, x = bo[sid], lo[sid]
        rows.append({
            "sample_id": sid, "class": "original", "review_id": b["review_id"],
            "base_verdict": b["verdict"], "lora_verdict": x["verdict"],
            "base_calls": b["expert_calls"], "lora_calls": x["expert_calls"],
            "base_first_tool": b["first_tool"], "lora_first_tool": x["first_tool"],
            "base_bbox_hit": None, "lora_bbox_hit": None,
            "base_local": b["direct_local_call"], "lora_local": x["direct_local_call"],
            "base_one_call_fake": b["one_call_fake_correct"],
            "lora_one_call_fake": x["one_call_fake_correct"],
            "base_probe": b["probe_score"], "lora_probe": x["probe_score"],
            "base_trufor": b["trufor_score"], "lora_trufor": x["trufor_score"],
            "lora_category": "original",
            "base_report": b["report"], "lora_report": x["report"],
        })
    fields = list(rows[0])
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    base = _block("base", be, bo)
    lora = _block("lora", le, lo)
    known = {
        "base_edited": {k: bke[k]["verdict"] for k in sorted(bke)},
        "lora_edited": {k: lke[k]["verdict"] for k in sorted(lke)},
        "base_original": {k: bko[k]["verdict"] for k in sorted(bko)},
        "lora_original": {k: lko[k]["verdict"] for k in sorted(lko)},
        "lora_edited_bbox": {k: lke[k]["first_bbox_hit"] for k in sorted(lke)},
        "lora_edited_local": {k: lke[k]["direct_local_call"] for k in sorted(lke)},
    }
    summary = {"schema": "sft_first_tool_eval_comparison/1",
               "base": base, "lora": lora, "known": known}
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    b, x = base, lora
    lines = [
        "# Base vs LoRA — 原盲审 10 对",
        "",
        "Base 复用 §14.14 `fast_run` 的 24 张结果；LoRA 用同一批输入、同一 fast prompt"
        "（FIRST LOOK 关闭）、同一控制器/专家/阈值/TruFor cache 新跑；唯一变化是是否"
        "加载 LoRA adapter。",
        "",
        "## 编辑图（10）",
        "",
        "| 指标 | Base | LoRA |",
        "|---|---:|---:|",
        f"| 首轮 bbox 命中真值区域 | {b['edited']['first_bbox_hit']}/10 | **{x['edited']['first_bbox_hit']}/10** |",
        f"| 首轮直接调局部专家 | {b['edited']['direct_local']}/10 | **{x['edited']['direct_local']}/10** |",
        f"| 一次调用判对 Fake | {b['edited']['one_call_fake']}/10 | **{x['edited']['one_call_fake']}/10** |",
        f"| Fake / Real / Uncertain | {b['edited']['fake']} / {b['edited']['real']} / {b['edited']['uncertain']} | **{x['edited']['fake']} / {x['edited']['real']} / {x['edited']['uncertain']}** |",
        f"| 调用总数 | {b['edited']['calls']} | **{x['edited']['calls']}** |",
        f"| 编辑图耗时 | {b['edited']['elapsed']} s | **{x['edited']['elapsed']} s** |",
        "",
        "## 同源未编辑图（10）",
        "",
        "| 指标 | Base | LoRA |",
        "|---|---:|---:|",
        f"| 首轮直接调局部专家 | {b['original']['direct_local']}/10 | **{x['original']['direct_local']}/10** |",
        f"| Fake 误报 | {b['original']['fake_fp']}/10 | **{x['original']['fake_fp']}/10** |",
        f"| Uncertain | {b['original']['uncertain']} | **{x['original']['uncertain']}** |",
        f"| Real 正确 | {b['original']['real_correct']}/10 | **{x['original']['real_correct']}/10** |",
        f"| 调用总数 | {b['original']['calls']} | **{x['original']['calls']}** |",
        f"| 原图耗时 | {b['original']['elapsed']} s | **{x['original']['elapsed']} s** |",
        "",
        "## 已知参照（单列）",
        "",
        f"- 43680_1：Base {known['base_edited'].get('43680_1__known_edited')} → "
        f"LoRA {known['lora_edited'].get('43680_1__known_edited')}；"
        f"LoRA 首轮区域 {known['lora_edited_bbox'].get('43680_1__known_edited')}，"
        f"直接局部 {known['lora_edited_local'].get('43680_1__known_edited')}。",
        f"- 42724_0：Base {known['base_edited'].get('42724_0__known_edited')} → "
        f"LoRA {known['lora_edited'].get('42724_0__known_edited')}；"
        f"LoRA 首轮区域 {known['lora_edited_bbox'].get('42724_0__known_edited')}，"
        f"直接局部 {known['lora_edited_local'].get('42724_0__known_edited')}。",
        "",
        "## 逐图",
        "",
        "| sample | class | base | lora | base tool | lora tool | base bbox | lora bbox | base local | lora local | base 1call | lora 1call | calls | category |",
        "|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['sample_id']}` | {r['class']} | {r['base_verdict']} | "
            f"{r['lora_verdict']} | {r['base_first_tool']} | {r['lora_first_tool']} | "
            f"{r['base_bbox_hit']} | {r['lora_bbox_hit']} | {r['base_local']} | "
            f"{r['lora_local']} | {r['base_one_call_fake']} | {r['lora_one_call_fake']} | "
            f"{r['base_calls']}→{r['lora_calls']} | {r['lora_category']} |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
