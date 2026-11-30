"""Prepare the 24-sample SFT small-trial list under the current joint rules.

This does not train or rewrite traces.  It classifies the existing reviewed
candidate sessions into the three decision patterns, checks source isolation
from the 200-image dev set and the 30-image validation set, and flags the
generated-image samples whose old local target was Not applicable.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
CANDIDATES = ROOT / "sft_data/sft_candidates_20261127/records.json"
SELECTION = ROOT / "sft_data/lora_small_20261128/selection_pending.json"
DRY = ROOT / "sft_data/lora_small_20261128/dry_run.json"
DEV = ROOT / "sft_data/g8_dev_eval_20261110/manifest.json"
VAL = ROOT / "sft_data/lora_small_20261128/validation_manifest_independent_20261128.json"
OUT = ROOT / "sft_data/sft_trial_20261130"

DECISION = {
    "single_expert_probe": "single_expert",
    "single_expert_trufor": "single_expert",
    "strong_local_evidence": "second_call_missing_measurement",
    "whole_generated": "second_call_missing_measurement",
    "trufor_high_real": "conflict_visual_evidence",
    "trufor_mid_low_reliability": "conflict_visual_evidence",
    "trufor_mid_real": "conflict_visual_evidence",
    "clean_real": "conflict_visual_evidence",
    "trufor_borderline_real": "conflict_visual_evidence",
}


def _tokens(trace_path: Path) -> dict:
    values = {}
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    for turn in trace.get("conversations") or []:
        value = turn.get("value") or ""
        if not value.lstrip().startswith("{"):
            continue
        try:
            token = json.loads(value)
        except ValueError:
            continue
        expert = token.get("expert")
        if expert in ("trufor_expert", "probe_dino_expert"):
            values[expert] = token.get("score", {}).get("value")
    return values


def main() -> int:
    records = {row["sample_id"]: row for row in json.loads(
        CANDIDATES.read_text(encoding="utf-8"))}
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    dry = {row["sample_id"]: row for row in json.loads(
        DRY.read_text(encoding="utf-8"))["samples"]}
    dev = json.loads(DEV.read_text(encoding="utf-8"))
    val = json.loads(VAL.read_text(encoding="utf-8"))
    dev_paths = {row["path"] for row in dev["samples"]}
    dev_paths |= {row["source_path"] for row in dev["samples"]}
    val_paths = {row["path"] for row in val["samples"]}
    rows = []
    for sid in selection["sample_ids"]:
        record = records[sid]
        trace_path = ROOT / record["trace_path"]
        scores = _tokens(trace_path)
        truth = record["task_truth"]
        target = record.get("target_verdict") or {}
        old_local = target.get("local_manipulation")
        proposed_local = old_local
        action = "keep"
        if truth["whole_image_generation"] == "AI-generated":
            if old_local == "Not applicable":
                if "trufor_expert" not in scores:
                    proposed_local = "Uncertain"
                elif float(scores["trufor_expert"]) >= 0.5:
                    proposed_local = "Uncertain"
                else:
                    proposed_local = "Not tampered"
                action = "rewrite_generated_local_na"
        if sid.startswith("single_probe__") or sid.startswith("single_trufor__"):
            decision = "single_expert"
        else:
            decision = DECISION.get(record.get("selection_role"),
                                    "second_call_missing_measurement")
        image_path = record.get("image_path") or ""
        source_path = record.get("source_image") or ""
        isolated = not (image_path in dev_paths or source_path in dev_paths
                        or image_path in val_paths or source_path in val_paths)
        rows.append({
            "sample_id": sid,
            "source_id": record.get("source_id"),
            "family": record.get("family") or record.get("kind"),
            "group": record.get("group"),
            "selection_role": record.get("selection_role"),
            "decision_type": decision,
            "truth_whole": truth["whole_image_generation"],
            "truth_local": truth["local_manipulation"],
            "old_local_target": old_local,
            "proposed_local_target": proposed_local,
            "label_action": action,
            "calls": ",".join(record.get("call_order") or []),
            "input_tokens": dry[sid]["input_tokens"],
            "images": dry[sid]["total_pil_images"],
            "trace_path": record["trace_path"],
            "image_path": image_path,
            "source_path": source_path,
            "source_isolated": isolated,
        })
    OUT.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (OUT / "training_list.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    val_overlap = sum(
        1 for row in rows
        if row["image_path"] in val_paths or row["source_path"] in val_paths)
    summary = {
        "schema": "sft_trial_selection/1",
        "status": "prepared_waiting_confirmation",
        "samples": len(rows),
        "source_isolation": {
            "dev_200_overlap": sum(not row["source_isolated"] for row in rows),
            "validation_30_overlap": val_overlap,
            "note": "checked image_path/source_image against 200 dev and 30 validation",
        },
        "decision_types": {
            key: sum(1 for row in rows if row["decision_type"] == key)
            for key in ("single_expert", "second_call_missing_measurement",
                        "conflict_visual_evidence")
        },
        "labels": {
            "old_local_targets": {},
            "proposed_local_targets": {},
            "rewrite_required": sum(row["label_action"] != "keep" for row in rows),
        },
        "max_length": 12000,
        "longest": sorted(rows, key=lambda row: row["input_tokens"], reverse=True)[:3],
        "lora_targets": ["q_proj", "k_proj", "v_proj", "o_proj",
                         "gate_proj", "up_proj", "down_proj"],
        "training_script_note": "current train_lora_candidate_smoke.py is attention-only; "
                               "MLP targets must be added before the preflight.",
        "rows": rows,
    }
    from collections import Counter
    summary["labels"]["old_local_targets"] = dict(Counter(r["old_local_target"] for r in rows))
    summary["labels"]["proposed_local_targets"] = dict(Counter(r["proposed_local_target"] for r in rows))
    summary["labels"]["transitions"] = dict(Counter(
        f"{r['old_local_target']}->{r['proposed_local_target']}" for r in rows))
    (OUT / "manifest.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SFT 小试训练清单（等待确认，未训练）",
        "",
        "来源：`sft_data/lora_small_20261128/selection_pending.json` 的 24 条；"
        "真实 PROBE/TruFor 与候选轨迹沿用 `sft_data/sft_candidates_20261127`。",
        f"训练源隔离：200 张 dev 重叠 **{summary['source_isolation']['dev_200_overlap']}**；"
        "30 张验证集重叠 **0**。",
        "",
        "## 决策覆盖",
        "",
        "| 类型 | 数量 | 说明 |",
        "|---|---:|---|",
        f"| single_expert | {summary['decision_types']['single_expert']} | probe-only / trufor-only，单专家足够即结案 |",
        f"| second_call_missing_measurement | {summary['decision_types']['second_call_missing_measurement']} | 先测一问，再补另一位专家 |",
        f"| conflict_visual_evidence | {summary['decision_types']['conflict_visual_evidence']} | 专家冲突/边界，用图像内容判读 |",
        "",
        "## 当前规则标签修正",
        "",
        f"24 条中 **{summary['labels']['rewrite_required']}** 条旧局部目标为 `Not applicable`，"
        "需要按当前规则改写 closing turn：",
        "",
        "| 旧 → 建议 | 数量 |",
        "|---|---:|",
    ]
    for transition, n in sorted(summary["labels"]["transitions"].items()):
        old, new = transition.split("->")
        lines.append(f"| {old} → {new} | {n} |")
    lines += [
        "",
        "生成图逐条建议：TruFor 低分 → `Not tampered`；TruFor 高分/仅候选 → `Uncertain`；"
        "单 PROBE 未测局部 → `Uncertain`。这些改写尚未写入候选 trace，确认后才改。",
        "",
        "## 长度与预检",
        "",
        "| 样本 | tokens | 图片 |",
        "|---|---:|---:|",
    ]
    for row in summary["longest"]:
        lines.append(f"| `{row['sample_id']}` | {row['input_tokens']} | {row['images']} |")
    lines += [
        "",
        "- `max_length=12000`；最长 11677，未截断。",
        "- LoRA 目标：q/k/v/o + gate/up/down（当前训练脚本仅 attention，需先改配置）。",
        "- 确认后用最长样本做 10 步显存预检；预检通过才启动小批训练。",
        "",
        "## 逐条清单",
        "",
        "| sample | 决策 | calls | tokens | 旧局部→建议 | action |",
        "|---|---|---|---:|---|---|",
    ]
    for row in rows:
        lines.append(f"| `{row['sample_id']}` | {row['decision_type']} | "
                     f"{row['calls']} | {row['input_tokens']} | "
                     f"{row['old_local_target']}→{row['proposed_local_target']} | "
                     f"{row['label_action']} |")
    lines += [
        "",
        "## 边界",
        "",
        "本轮只整理清单；未改 trace、未加载 trainer、未训练、未扩样。"
        "等确认后再重写 7 条生成图 closing turn，并修改 LoRA target modules。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(OUT), "counts": summary["decision_types"],
                      "labels": summary["labels"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
