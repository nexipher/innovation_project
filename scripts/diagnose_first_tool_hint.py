#!/usr/bin/env python3
"""First-action diagnosis with a human hint, without executing any expert.

For each of the 10 blind-review edited images, the user turn adds only the
reviewer's normalized point and visible-clue text.  No verdict, mask, pairing,
expert score or source ID enters the model prompt.  The model is asked to make
its normal fast-mode first action; the script records that action and stops.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

REVIEW = ROOT / "sft_data/autosplice_visible_fast_20261201/review"
SELECTED = ROOT / "sft_data/autosplice_visible_fast_20261201/annotation_check/selected_for_fast.json"
ANNOTATIONS = Path("/root/autodl-tmp/autosplice_visible_review_annotations.json")
OUT_BASE = ROOT / "sft_data/autosplice_visible_fast_20261201/first_action_hint_base"
OUT_LORA = ROOT / "sft_data/autosplice_visible_fast_20261201/first_action_hint_lora"
ADAPTER = ROOT / "sft_data/sft_first_tool_20261201/train_9x2/adapter"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _inputs():
    manifest = _load(REVIEW / "manifest.json")
    selected = _load(SELECTED)
    ann = {row["review_id"]: row for row in _load(ANNOTATIONS)["items"]}
    order = {row["review_id"]: row for row in manifest["part1_order"]}
    candidates = {row["source_id"]: row for row in manifest["candidates"]}
    rows = []
    for item in selected:
        rid = item["review_id"]
        entry = order[rid]
        source = candidates[entry["source_id"]]
        a = ann[rid]
        rows.append({
            "sample_id": f"{source['source_id']}_{source['variant']}",
            "review_id": rid,
            "source_id": source["source_id"],
            "variant": source["variant"],
            "path": source["edited_path"],
            "x": a["x"],
            "y": a["y"],
            "note": a["note"],
            "hint": (
                f"图归一化位置 x={a['x']:.3f}, y={a['y']:.3f} 附近有一处我观察到的线索："
                f"{a['note']}。请自行判断是否存在具体局部疑点，并按当前 SOP 选择下一步动作。"
            ),
        })
    return rows


def _parse_first(text: str):
    from utils.parser import Parser
    calls = Parser.executable_calls(text, known_tools=("probe", "trufor"))
    if calls:
        name, bbox = calls[0]
        return name, bbox, "call"
    if Parser.parse_verdict(text) is not None:
        return "verdict", None, "verdict"
    return None, None, "none"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--adapter", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    out = (args.out or (OUT_LORA if args.adapter else OUT_BASE)).resolve()
    if out.exists():
        raise SystemExit(f"output exists: {out}")
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    out.mkdir(parents=True, exist_ok=True)

    from mllm.message_builder import build_forensic_prompt
    from mllm.qwen3_client import Qwen3VLClient

    rows = _inputs()
    system_prompt = build_forensic_prompt(
        ("probe", "trufor"), request_mode="fast", fast_first_look=False)
    client = Qwen3VLClient(
        system_prompt=system_prompt,
        inference_mode="non-thinking",
        do_sample=False,
        temperature=0.0,
        local_files_only=True,
        adapter_path=(str(args.adapter.resolve()) if args.adapter else None),
    )
    records = []
    for index, row in enumerate(rows, 1):
        client.reset()
        started = time.perf_counter()
        raw = client.generate(str(ROOT / row["path"]), [{
            "from": "user",
            "value": "<image>\n" + row["hint"],
        }])
        elapsed = round(time.perf_counter() - started, 2)
        tool, bbox, kind = _parse_first(raw)
        planning = None
        try:
            from utils.parser import Parser
            planning = Parser.parse_planning(raw)
        except Exception:
            pass
        region = None
        if planning:
            m = re.search(r"Suspected Region\s*:\s*(\[[^\]]+\]|none)", planning, re.I)
            region = m.group(1) if m else None
        record = {
            **row,
            "label": "lora_hint" if args.adapter else "base_hint",
            "first_action_kind": kind,
            "first_tool": tool,
            "first_bbox": bbox,
            "first_region": region,
            "first_planning": planning,
            "raw_output": raw,
            "model_attempts": client.call_log(),
            "elapsed_s": elapsed,
            "adapter": str(args.adapter.resolve()) if args.adapter else None,
        }
        records.append(record)
        print(f"[{index}/{len(rows)}] {row['sample_id']} -> {kind}:{tool} "
              f"{elapsed:.1f}s", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["sample_id", "review_id", "source_id", "variant", "x", "y",
              "note", "hint", "label", "first_action_kind", "first_tool",
              "first_bbox", "first_region", "elapsed_s"]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for r in records:
            writer.writerow({k: (json.dumps(r.get(k), ensure_ascii=False)
                                 if isinstance(r.get(k), list) else r.get(k))
                             for k in fields})
    counts = {}
    for r in records:
        counts[r["first_tool"]] = counts.get(r["first_tool"], 0) + 1
    summary = {
        "schema": "first_action_hint/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "label": "lora_hint" if args.adapter else "base_hint",
        "adapter": str(args.adapter.resolve()) if args.adapter else None,
        "n": len(records),
        "local_first": sum(r["first_tool"] == "trufor" for r in records),
        "global_first": sum(r["first_tool"] == "probe" for r in records),
        "verdict_first": sum(r["first_tool"] == "verdict" for r in records),
        "no_action": sum(r["first_tool"] is None for r in records),
        "first_tool_counts": counts,
        "elapsed_s": round(sum(r["elapsed_s"] for r in records), 1),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(
        "# 首调提示诊断\n\n"
        f"- label: `{summary['label']}`\n"
        f"- 10 张编辑图，首轮只解析动作，不执行专家。\n"
        f"- 首调局部 `{summary['local_first']}/10`，首调全局 `{summary['global_first']}/10`，"
        f"直接 verdict `{summary['verdict_first']}/10`，无动作 `{summary['no_action']}/10`。\n"
        f"- 耗时 `{summary['elapsed_s']} s`。\n",
        encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
