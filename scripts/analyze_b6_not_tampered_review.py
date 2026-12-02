#!/usr/bin/env python3
"""Compare old B with the B6 Not-tampered high-response review."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_deep_eval24 import (  # noqa: E402
    _case,
    _fmt,
    _load,
    _records,
    _summarise,
    _trace,
)

BASE = ROOT / "sft_data/deep_eval24_20261202"
COLUMBIA = (
    "columbia__canong3_kodakdcs330_sub_01__spliced",
    "columbia__nikond70_canonxt_sub_04__spliced",
)
OLD_CORRECT_EDITED = (
    "autosplice__39457__0__q95",
    "autosplice__39549__0__q95",
    "editbench__eb_gen_002_bird__edited",
    "editbench__eb_gen_003_monkey__edited",
)
KIND = "not_tampered_high_response_review"


def _trigger(trace: dict) -> dict:
    checks = (trace.get("final_verdict") or {}).get("last_check_checks") or []
    found = [row for row in checks if row.get("kind") == KIND]
    if not found:
        return {
            "triggered": False,
            "trigger_count": 0,
            "trufor_score": None,
            "hotspot_region_normalized_1000": None,
            "high_response_pixels": None,
            "high_response_confidence_mean": None,
            "after_check": None,
            "called_tool": None,
        }
    row = found[0]
    return {
        "triggered": True,
        "trigger_count": len(found),
        "trufor_score": row.get("trufor_score"),
        "hotspot_region_normalized_1000": row.get(
            "hotspot_region_normalized_1000"),
        "high_response_pixels": row.get("high_response_pixels"),
        "high_response_confidence_mean": row.get(
            "high_response_confidence_mean"),
        "after_check": row.get("after_check"),
        "called_tool": row.get("called_tool"),
    }


def _short(sid: str) -> str:
    if sid.startswith("autosplice__"):
        rest = sid[len("autosplice__"):].split("__")
        return f"AS {rest[0]}" + (" auth" if rest[1] == "authentic" else "_0")
    if sid.startswith("editbench__"):
        rest = sid[len("editbench__"):].split("__")
        return "EB " + rest[0].replace("eb_gen_", "") + (
            " orig" if rest[1] == "original" else " edit")
    if sid.startswith("columbia__"):
        rest = sid[len("columbia__"):]
        name = rest.split("__")[0]
        return "COL " + name.replace("canong3_", "").replace(
            "nikond70_", "").replace("_sub_", " sub")
    return sid


def _change(old_local: str, new_local: str) -> str:
    if old_local == new_local:
        return "stay_" + old_local
    return f"{old_local}→{new_local}"


def _write_report(path, cases, sums, samples, focus):
    lines = [
        "# 旧 B + Not tampered 高响应复核：12 图对照",
        "",
        "## 配置",
        "",
        "- 起点：commit `489803c9` 的旧 B；独立 worktree `innovation_project_b6`。",
        "- 唯一变量：深判 LAST CHECK 的 Not tampered 高响应复核。"
        "触发条件为局部 Not tampered、TruFor 图级分数 >=0.90、"
        "主要热区高响应像素平均可靠性 >=0.80；每会话最多一次。",
        "- 工具池、证据包、专家阈值、PIM 选择规则、其他控制器逻辑、"
        "FIRST LOOK=false、LAST CHECK=true、aligned_pim 不变。",
        "- 12 图：§14.51 的 5 对 10 图 + 旧 B 判成 Not tampered 的"
        " Columbia 两张编辑图。旧 B 直接复用。",
        "",
        "## 汇总",
        "",
        "| 指标 | 旧 B | B6 |",
        "|---|---:|---:|",
    ]
    for key, label in [
        ("whole_correct", "整图正确"), ("local_correct", "局部正确"),
        ("overall_correct", "总体正确"), ("whole_abstain", "整图弃权"),
        ("local_abstain", "局部弃权"), ("overall_abstain", "总体弃权"),
        ("edited_n", "编辑图数"), ("edited_local_correct", "编辑局部正确"),
        ("unedited_n", "未编辑图数"),
        ("unedited_local_correct", "未编辑局部正确"),
        ("unedited_local_false_positive", "未编辑局部误报"),
        ("edited_unlocalized", "编辑未定位"),
        ("edited_iou_mean_all", "编辑 IoU（全部）"),
        ("edited_iou_mean_localized", "编辑 IoU（有框）"),
        ("mean_calls", "平均调用"), ("mean_elapsed_s", "平均耗时(s)"),
        ("pim_calls", "PIM 调用"),
    ]:
        lines.append(f"| {label} | {_fmt(sums['old'].get(key))} | "
                     f"{_fmt(sums['new'].get(key))} |")
    lines += [
        "",
        f"- 触发：B6 **{focus['triggered_count']}/{len(samples)}** 图；"
        f"触发后改为 Tampered {focus['to_tampered']} 张、"
        f"改为 Uncertain {focus['to_uncertain']} 张、"
        f"维持 Not tampered {focus['stay_not']} 张；"
        f"触发会话调用 PIM {focus['triggered_pim']} 次。",
        "",
        "## 旧 B 判对的 4 张编辑图",
        "",
        "| 样本 | 旧 B 局部 | B6 局部 | 保住 | 触发 | 旧/新调用 |",
        "|---|---|---|---|---|---|",
    ]
    for row in focus["kept"]:
        lines.append(
            f"| {_short(row['sample_id'])} | {row['old_local']} | "
            f"{row['new_local']} | {'是' if row['kept'] else '否'} | "
            f"{'是' if row['triggered'] else '否'} | "
            f"{row['old_order']} / {row['new_order']} |")
    lines += [
        "",
        "## 39406_0 与两张 Columbia",
        "",
        "| 样本 | 真值局部 | 旧 B（总/整/局） | B6（总/整/局） | 触发 | 触发后 | bbox/IoU |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in focus["targets"]:
        lines.append(
            f"| {_short(row['sample_id'])} | {row['truth_local']} | "
            f"{row['old_overall']}/{row['old_whole']}/{row['old_local']} | "
            f"{row['new_overall']}/{row['new_whole']}/{row['new_local']} | "
            f"{'是' if row['triggered'] else '否'} | "
            f"{row['after_check'] or '—'} | "
            f"{row['new_bbox'] or '—'}/{_fmt(row['new_iou'])} |")
    lines += [
        "",
        "## 未编辑图",
        "",
        "| 样本 | 旧 B（总/整/局） | B6（总/整/局） | 旧/新局部误报 | 触发 |",
        "|---|---|---|---|---|",
    ]
    for row in focus["unedited"]:
        lines.append(
            f"| {_short(row['sample_id'])} | "
            f"{row['old_overall']}/{row['old_whole']}/{row['old_local']} | "
            f"{row['new_overall']}/{row['new_whole']}/{row['new_local']} | "
            f"{'是' if row['old_local'] == 'Tampered' else '否'}/"
            f"{'是' if row['new_local'] == 'Tampered' else '否'} | "
            f"{'是' if row['triggered'] else '否'} |")
    lines += [
        "",
        "## 逐图",
        "",
        "| 样本 | 真值（整/局） | 旧 B（总/整/局） | B6（总/整/局） | "
        "触发 | 分数/可靠性 | 热区 | 旧/新调用 | 新 bbox/IoU |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in cases:
        lines.append(
            f"| {_short(row['sample_id'])} | "
            f"{row['truth_whole']}/{row['truth_local']} | "
            f"{row['old_overall']}/{row['old_whole']}/{row['old_local']} | "
            f"{row['new_overall']}/{row['new_whole']}/{row['new_local']} | "
            f"{'是' if row['triggered'] else '否'} | "
            f"{_fmt(row['trufor_score'])}/{_fmt(row['high_response_confidence_mean'])} | "
            f"{row['hotspot_region_normalized_1000'] or '—'} | "
            f"{'→'.join(row['old_order'])} / {'→'.join(row['new_order'])} | "
            f"{row['new_bbox'] or '—'}/{_fmt(row['new_iou'])} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=BASE / "B6_samples.json")
    parser.add_argument("--out", type=Path,
                        default=BASE / "comparison_B6")
    args = parser.parse_args()
    payload = _load(args.samples)
    samples = {row["sample_id"]: row for row in payload["samples"]}
    records = {
        "old": _records(BASE / "B/records.json"),
        "new": _records(BASE / "B6/records.json"),
    }
    cases = {}
    for arm, recs in records.items():
        rows = []
        for sid, sample in samples.items():
            if sid not in recs:
                continue
            case = _case(sample, recs[sid])
            case.update(_trigger(_trace(recs[sid])))
            rows.append(case)
        cases[arm] = rows
    old = {r["sample_id"]: r for r in cases["old"]}
    new = {r["sample_id"]: r for r in cases["new"]}
    rows = []
    for sid, sample in samples.items():
        o = old[sid]
        n = new[sid]
        n["old_local"] = o["local"]
        n["old_whole"] = o["whole"]
        n["old_overall"] = o["overall"]
        n["old_order"] = o["order"]
        n["old_calls"] = o["calls"]
        n["old_elapsed_s"] = o["elapsed_s"]
        n["old_pim"] = o["pim_called"]
        n["old_iou"] = o["localization_iou"]
        n["new_order"] = n["order"]
        n["new_local"] = n["local"]
        n["new_whole"] = n["whole"]
        n["new_overall"] = n["overall"]
        n["new_bbox"] = (n.get("localization_regions") or [{}])[0].get("bbox") \
            if n.get("localization_regions") else None
        n["new_iou"] = n.get("localization_iou")
        n["change"] = _change(o["local"], n["local"])
        rows.append(n)
    sums = {
        "old": _summarise(list(old.values())),
        "new": _summarise(list(new.values())),
    }
    triggered = [r for r in rows if r["triggered"]]
    kept = []
    for sid in OLD_CORRECT_EDITED:
        kept.append({
            "sample_id": sid,
            "old_local": old[sid]["local"],
            "new_local": new[sid]["local"],
            "kept": bool(old[sid]["local_correct"] and new[sid]["local_correct"]),
            "triggered": new[sid]["triggered"],
            "old_order": "→".join(old[sid]["order"]),
            "new_order": "→".join(new[sid]["order"]),
        })
    targets = []
    for sid in ("autosplice__39406__0__q95",) + COLUMBIA:
        targets.append(rows[[r["sample_id"] for r in rows].index(sid)])
    unedited = [r for r in rows if not r["edited"]]
    focus = {
        "triggered_count": len(triggered),
        "to_tampered": sum(r["new_local"] == "Tampered" for r in triggered),
        "to_uncertain": sum(r["new_local"] == "Uncertain" for r in triggered),
        "stay_not": sum(r["new_local"] == "Not tampered" for r in triggered),
        "triggered_pim": sum("pim" in r["order"] for r in triggered),
        "kept": kept,
        "targets": targets,
        "unedited": unedited,
    }
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fields = ["sample_id", "dataset", "pair_id", "edited", "truth_whole",
              "truth_local", "truth_overall", "old_whole", "old_local",
              "old_overall", "old_order", "old_calls", "old_elapsed_s",
              "old_pim", "old_iou", "new_whole", "new_local", "new_overall",
              "new_order", "new_calls", "new_elapsed_s", "new_pim", "new_iou",
              "new_bbox", "change", "triggered", "trufor_score",
              "hotspot_region_normalized_1000", "high_response_pixels",
              "high_response_confidence_mean", "after_check", "called_tool"]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "sample_id": row["sample_id"],
                "dataset": row["dataset"],
                "pair_id": row["pair_id"],
                "edited": row["edited"],
                "truth_whole": row["truth_whole"],
                "truth_local": row["truth_local"],
                "truth_overall": row["truth_overall"],
                "old_whole": row["old_whole"],
                "old_local": row["old_local"],
                "old_overall": row["old_overall"],
                "old_order": "→".join(row["old_order"]),
                "old_calls": row["old_calls"],
                "old_elapsed_s": row["old_elapsed_s"],
                "old_pim": row["old_pim"],
                "old_iou": row["old_iou"],
                "new_whole": row["new_whole"],
                "new_local": row["new_local"],
                "new_overall": row["new_overall"],
                "new_order": "→".join(row["new_order"]),
                "new_calls": row["calls"],
                "new_elapsed_s": row["elapsed_s"],
                "new_pim": row["pim_called"],
                "new_iou": row["new_iou"],
                "new_bbox": row["new_bbox"],
                "change": row["change"],
                "triggered": row["triggered"],
                "trufor_score": row["trufor_score"],
                "hotspot_region_normalized_1000": row[
                    "hotspot_region_normalized_1000"],
                "high_response_pixels": row["high_response_pixels"],
                "high_response_confidence_mean": row[
                    "high_response_confidence_mean"],
                "after_check": row["after_check"],
                "called_tool": row["called_tool"],
            })
    (out / "summary.json").write_text(json.dumps({
        "schema": "b6_not_tampered_review/1",
        "samples": payload,
        "old": sums["old"],
        "new": sums["new"],
        "focus": focus,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_report(out / "report.md", rows, sums, samples, focus)
    print(json.dumps({"old": sums["old"], "new": sums["new"],
                      "focus": focus}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
