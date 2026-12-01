#!/usr/bin/env python3
"""Compare the four first-action arms: Base/LoRA x no-hint/hint."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/autosplice_visible_fast_20261201/first_action_hint_comparison"
BASE = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run"
LORA = ROOT / "sft_data/autosplice_visible_fast_20261201/lora_eval"
BASE_HINT = ROOT / "sft_data/autosplice_visible_fast_20261201/first_action_hint_base"
LORA_HINT = ROOT / "sft_data/autosplice_visible_fast_20261201/first_action_hint_lora"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _nohint(path: Path):
    s = _load(path / "summary.json")
    return {r["sample_id"].replace("__edited", ""): r["first_tool"]
            for r in s["edited"]["rows"]}


def _hint(path: Path):
    return {r["sample_id"]: r["first_tool"] for r in _load(path / "records.json")}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    base_n = _nohint(BASE)
    lora_n = _nohint(LORA)
    base_h = _hint(BASE_HINT)
    lora_h = _hint(LORA_HINT)
    ids = sorted(base_n)
    if set(ids) != set(base_h) or set(ids) != set(lora_h) or set(ids) != set(lora_n):
        raise SystemExit("sample sets differ across arms")
    rows = []
    for sid in ids:
        rows.append({
            "sample_id": sid,
            "base_nohint": base_n[sid], "base_hint": base_h[sid],
            "lora_nohint": lora_n[sid], "lora_hint": lora_h[sid],
            "base_switched": base_n[sid] != "trufor" and base_h[sid] == "trufor",
            "lora_switched": lora_n[sid] != "trufor" and lora_h[sid] == "trufor",
        })
    fields = list(rows[0])
    with (OUT / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    def count(arm):
        return {k: sum(r[arm] == k for r in rows) for k in ("probe", "trufor", "verdict", None)}
    summary = {
        "schema": "first_action_hint_comparison/1",
        "n": len(rows),
        "base_nohint": count("base_nohint"),
        "base_hint": count("base_hint"),
        "lora_nohint": count("lora_nohint"),
        "lora_hint": count("lora_hint"),
        "base_local_nohint": sum(r["base_nohint"] == "trufor" for r in rows),
        "base_local_hint": sum(r["base_hint"] == "trufor" for r in rows),
        "lora_local_nohint": sum(r["lora_nohint"] == "trufor" for r in rows),
        "lora_local_hint": sum(r["lora_hint"] == "trufor" for r in rows),
        "base_switched_to_local": sum(r["base_switched"] for r in rows),
        "lora_switched_to_local": sum(r["lora_switched"] for r in rows),
        "lora_extra_local_vs_base": sum(r["lora_hint"] == "trufor" for r in rows) -
                                  sum(r["base_hint"] == "trufor" for r in rows),
        "lora_hint_flips_vs_base": [
            {"sample_id": r["sample_id"], "base_hint": r["base_hint"],
             "lora_hint": r["lora_hint"]}
            for r in rows if r["base_hint"] != r["lora_hint"]
        ],
        "rows": rows,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 首调诊断：Base / LoRA × 无提示 / 有提示",
        "",
        "10 张编辑图；有提示组只在用户输入加入盲审坐标与可见线索，不含结论、mask、配对或分数；"
        "只解析首个有效动作，不执行专家。无提示组复用已有 `fast_run` / `lora_eval`。",
        "",
        "## 汇总",
        "",
        "| 组 | 首调 probe | 首调 trufor | 直接 verdict | 无动作 |",
        "|---|---:|---:|---:|---:|",
    ]
    for key, label in (("base_nohint", "Base 无提示"), ("base_hint", "Base 有提示"),
                       ("lora_nohint", "LoRA 无提示"), ("lora_hint", "LoRA 有提示")):
        c = summary[key]
        lines.append(f"| {label} | {c['probe']} | {c['trufor']} | {c['verdict']} | {c[None]} |")
    lines += [
        "",
        f"- Base 有提示后改为首调局部：**{summary['base_switched_to_local']}/10**。",
        f"- LoRA 有提示后改为首调局部：**{summary['lora_switched_to_local']}/10**。",
        f"- LoRA 相对 Base 有提示的额外局部首调：**{summary['lora_extra_local_vs_base']:+d}**。",
        "",
        "## 逐图",
        "",
        "| sample | Base 无提示 | Base 有提示 | LoRA 无提示 | LoRA 有提示 |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| `{r['sample_id']}` | {r['base_nohint']} | {r['base_hint']} | "
                     f"{r['lora_nohint']} | {r['lora_hint']} |")
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
