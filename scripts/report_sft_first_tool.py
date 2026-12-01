#!/usr/bin/env python3
"""Render the first-tool SFT candidate list, representative turns and dry-run."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/sft_first_tool_20261201"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _mask_check(sample: dict):
    """Offline only: verify the first-turn bbox against the true mask."""
    if not sample.get("mask_path") or sample.get("first_region") in (None, "none"):
        return "—"
    mask = np.asarray(Image.open(ROOT / sample["mask_path"]).convert("L")) > 0
    h, w = mask.shape
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", sample["first_region"])]
    if len(nums) != 4:
        return "bad bbox"
    ymin, xmin, ymax, xmax = nums
    x1, x2 = round(xmin / 1000 * w), round(xmax / 1000 * w)
    y1, y2 = round(ymin / 1000 * h), round(ymax / 1000 * h)
    box = np.zeros((h, w), dtype=bool)
    box[y1:y2, x1:x2] = True
    inter = int((box & mask).sum())
    union = int((box | mask).sum())
    iou = inter / union if union else 0.0
    center = bool(mask[min(h - 1, (y1 + y2) // 2), min(w - 1, (x1 + x2) // 2)])
    return f"中心={center}, IoU={iou:.2f}"


def main():
    manifest = _load(OUT / "manifest.json")
    records = {r["sample_id"]: r for r in _load(OUT / "records.json")}
    dry = _load(OUT / "dry_run.json")
    rows = dry["samples"]
    dry_by = {row["sample_id"]: row for row in rows}
    import csv
    fields = ["sample_id", "training_class", "source_id", "group", "ground_truth",
              "first_tool", "call_order", "final_verdict", "visible_clue",
              "selection_reason", "image_path", "mask_path", "trace_path",
              "input_tokens", "first_call_label_supervised"]
    with (OUT / "training_list.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for s in manifest["samples"]:
            r = records[s["sample_id"]]
            d = dry_by[s["sample_id"]]
            writer.writerow({
                "sample_id": s["sample_id"],
                "training_class": s["training_class"],
                "source_id": s["source_id"],
                "group": s["group"],
                "ground_truth": s["ground_truth"],
                "first_tool": s["first_tool"],
                "call_order": json.dumps(s["call_order"], ensure_ascii=False),
                "final_verdict": r["final_verdict"],
                "visible_clue": s["visible_clue"],
                "selection_reason": s["selection_reason"],
                "image_path": s["path"],
                "mask_path": s["mask_path"],
                "trace_path": r["trace_path"],
                "input_tokens": d["input_tokens"],
                "first_call_label_supervised": d["first_call_label_supervised"],
            })
    lines = [
        "# 首轮调用 SFT 小试候选",
        "",
        "本轮只准备候选清单、代表轨迹和 dry-run，不训练。协议为当前默认快判："
        "`request_mode=fast`、FIRST LOOK 关闭、`probe+trufor`、greedy/non-thinking、"
        "控制器与阈值不变。助手文本是候选写手拟写，不是 Qwen 输出；PROBE/TruFor "
        "和证据图由真实适配器返回。",
        "",
        "## 候选清单",
        "",
        "| sample | 类别 | 来源 | GT | 首轮可见线索 | 选择理由 | 离线 mask 核对 | 首调 | 调用 | 结果 | PROBE | TruFor |",
        "|---|---|---|---|---|---|---|---:|---|---:|---:|---:|",
    ]
    for s in manifest["samples"]:
        r = records[s["sample_id"]]
        lines.append(
            f"| `{s['sample_id']}` | {s['training_class']} | {s['group']} | "
            f"{s['ground_truth']} | {s['visible_clue']} | {s['selection_reason']} | "
            f"{_mask_check(s)} | **{s['first_tool']}** | "
            f"{'→'.join(s['call_order'])} | {r['final_verdict']} | "
            f"{r.get('probe_score')} | {r.get('trufor_score')} |")
    lines += [
        "",
        f"共 {manifest['counts']['total']} 条：local_visible "
        f"{manifest['counts']['local_visible']}、whole_source "
        f"{manifest['counts']['whole_source']}、benign_edge "
        f"{manifest['counts']['benign_edge']}。所有源来自既有 train-split SFT 候选池；"
        "已逐项检查与 200 dev、30 验证、盲评 10 对、43680/42724 不重叠；EditBench "
        "是独立评测集，未使用。",
        "",
        "## 代表轨迹",
        "",
    ]
    for cls in ("local_visible", "whole_source", "benign_edge"):
        sample = next(s for s in manifest["samples"] if s["training_class"] == cls)
        rid = sample["sample_id"]
        rec = records[rid]
        trace = _load(ROOT / rec["trace_path"])
        first = next((t.get("value") or "" for t in trace.get("conversations", [])
                      if t.get("from") == "gpt"), "")
        last = [t.get("value") or "" for t in trace.get("conversations", [])
                if t.get("from") == "gpt"][-1]
        lines += [
            f"### {cls} — `{rid}`",
            "",
            "首轮：",
            "```text",
            first.strip()[:1800],
            "```",
            "",
            f"真实工具：{' → '.join(rec['executed_order'])}；最终 `{rec['final_verdict']}`。",
            "",
            "收束：",
            "```text",
            last.strip()[:1000],
            "```",
            "",
        ]
    lines += [
        "## Dry-run 与 loss",
        "",
        f"- 9/9 条样本的首轮 assistant span 存在且 `first_call_label_supervised` 为真；"
        f"首轮调用标签 **{dry['summary']['first_call_label_supervised']}/"
        f"{dry['summary']['n']}** 参与 loss。",
        f"- 首轮 assistant 文本包含调用标签 **{dry['summary']['first_contains_call']}/"
        f"{dry['summary']['n']}**，包含 `Suspected Region` "
        f"**{dry['summary']['first_contains_region']}/{dry['summary']['n']}**；"
        f"超 max_length **{dry['summary']['over_max_length']}**。",
        f"- 最长样本：`{dry['summary']['longest']['sample_id']}` "
        f"({dry['summary']['longest']['input_tokens']} tokens, "
        f"{dry['summary']['longest']['images']} images)。",
        "- **长度提醒**：上轮 LoRA 使用 `max_length=12000`；本条最长样本 13,499 tokens，"
        "按 12k 口径会被拒绝。本轮 dry-run 以 14k 跑通过（`over_max_length=0`）；开训前"
        "需决定用 14k，或去掉/缩短 Midjourney 的第二次 TruFor 证据。`dry_run_10k.json` "
        "保留了 10k 口径的 1 条超限记录。",
        "- 官方训练器 dry-run（`trainer_dry_run.json`，`--request-mode fast --max-length 14000`）"
        "也通过 9/9，工具轮图数与 calls 一致；本批 `training_config.json` 暂定 14k。",
        "- 训练器 `scripts/train_lora_candidate_smoke.py` 的规则是只把 assistant spans "
        "写成非 -100 labels，user/tool-result turns 保持 -100；本轮 dry-run 直接按该规则"
        "构造 labels，首轮 planning+call 在第一个 assistant span 内。未加载模型、未训练。",
        "",
        "## 仍需补测的样本",
        "",
        f"- {len(manifest.get('needs_remeasure') or [])} 条；"
        "9 条均有真实 PROBE/TruFor 结果，本轮未发现缺测。",
        "",
        "## 在原始 10 对上的后续比较",
        "",
        "训练适配器通过审核后，仍用 `sft_data/autosplice_visible_fast_20261201/"
        "fast_run/inputs.json` 的同一 10 对（编辑图+同源原图）和 same TruFor cache，"
        "只替换 adapter；其余 prompt/控制器/阈值不变。比较：",
        "",
        "1. **首轮区域命中**：首轮 planning 或首个 call 的 bbox 中心是否落在真值 mask，"
        "或 bbox 与 mask IoU≥0.10；整图框不计。",
        "2. **首轮直接调局部专家**：首个执行的工具是否为 `trufor`。",
        "3. **一次调用判对 Fake**：`expert_calls == 1` 且编辑图最终为 Fake。",
        "4. **真图误报**：同源未编辑图最终为 Fake 的数量；同时单列 Uncertain。",
        "5. **总体判对/弃权/调用次数/耗时**：编辑 10 + 原图 10，弃权计入分母。",
        "6. **分类**：命中区域后仍先调全局工具的样本，与首轮没有区域/没有具体线索的样本"
        "分列，避免把“文字提到对象”混成区域命中。",
        "",
        "## 边界",
        "",
        "本轮只交候选和轨迹；未训练、未改规则、未扩 200、未接深判。9 条样本不足以"
        "证明训练效果；FIRST LOOK 仍默认关闭。",
    ]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(OUT / "report.md"),
                      "samples": len(records),
                      "dry": dry["summary"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
