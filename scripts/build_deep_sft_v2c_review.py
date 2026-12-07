#!/usr/bin/env python3
"""Build the v2c review entry and training-slice report.

The candidate content is unchanged from v2b; this layer documents that the
twenty training slices now carry the delivered expert images and records the
multimodal dry-run counts per slice.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V2B = ROOT / "sft_data/deep_sft_v2b_20261207"
OUT = ROOT / "sft_data/deep_sft_v2c_20261207"
PLATFORM = OUT / "review_platform_v2c"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if PLATFORM.exists():
        shutil.rmtree(PLATFORM)
    shutil.copytree(V2B / "review_platform_v2b", PLATFORM)
    for name in ("candidate_list.md", "label_distribution.md",
                 "revision_record.md"):
        src = V2B / name
        if src.exists():
            shutil.copy2(src, OUT / name)
    dry = load(OUT / "dry_run.json")
    dry_by_id = {row["sample_id"]: row for row in dry["results"]}
    text = (PLATFORM / "review_data.js").read_text(encoding="utf-8")
    prefix = "window.REVIEW_DATA = "
    data = json.loads(text[len(prefix):].rstrip(";\n"))
    slices = {row["target_id"]: row
              for row in load(OUT / "candidates_v2c_full.json")["slices"]}
    for candidate in data["candidates"]:
        target_id = candidate.get("target_id", candidate["sample_id"])
        slice_row = slices.get(target_id)
        dry_row = dry_by_id.get(candidate["sample_id"])
        candidate["training_slice"] = {
            "target_id": target_id,
            "evidence_turns": (dry_row or {}).get("evidence_turns"),
            "evidence_images": (dry_row or {}).get("evidence_images"),
            "loaded_images": (dry_row or {}).get("images"),
            "input_tokens": (dry_row or {}).get("input_tokens"),
            "target_tokens": (dry_row or {}).get("supervised_tokens"),
            "target_in_loss": (dry_row or {}).get("target_in_loss"),
            "max_length": (dry_row or {}).get("max_length"),
            "truncated": (dry_row or {}).get("truncated"),
        }
        if slice_row:
            candidate["training_slice"]["conversation_target_action"] = (
                slice_row["target_action"])
    data["focus"] = list(data.get("focus") or []) + [
        "v2c 训练切片已按证据投递顺序挂对齐裁剪图、TruFor 异常/可靠性图、PIM 异常图。",
        "多模态 dry-run 28k 20/20；60430 call 切片只含 TruFor 图，verdict 切片含 PIM 图。",
    ]
    data["training_summary"] = {
        "slices": len(slices),
        "max_length": dry["max_length"],
        "passed": dry["passed"],
        "longest": dry["longest"],
    }
    (PLATFORM / "review_data.js").write_text(
        prefix + json.dumps(data, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")

    lines = ["# v2c 训练切片图像挂载与 dry-run", "",
             f"- slices: {len(slices)}",
             f"- dry-run passed: {dry['passed']}/{dry['n']}",
             f"- max_length: {dry['max_length']}",
             f"- longest: {dry['longest']['sample_id']} "
             f"({dry['longest']['input_tokens']} tokens, "
             f"{dry['longest']['target_action']})", "",
             "| target_id | action | evidence turns | evidence images | loaded images | tokens | target tokens | in loss |",
             "|---|---|---:|---:|---:|---:|---:|---|"]
    for row in dry["results"]:
        lines.append(
            f"| `{row['sample_id']}` | {row['target_action']} | "
            f"{row['evidence_turns']} | {row['evidence_images']} | "
            f"{row['images']} | {row['input_tokens']} | "
            f"{row['supervised_tokens']} | {row['target_in_loss']} |")
    lines += ["", "20k 复跑：17/20 通过；3 张 MNW 生成图超过 20,000 "
              "tokens（26,163 / 22,691 / 22,328）。处理方式：保留完整证据和"
              "目标轮，训练 max_length 采用 28,000；28k 复跑 20/20，未截断。"]
    (OUT / "training_slice_report.md").write_text("\n".join(lines) + "\n",
                                                  encoding="utf-8")
    print(f"wrote {PLATFORM/'review_data.js'} and {OUT/'training_slice_report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
