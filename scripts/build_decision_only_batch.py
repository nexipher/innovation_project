#!/usr/bin/env python3
"""Build a batch that supervises only the first post-TruFor decision turn."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

CALL_RE = re.compile(r"<call_(probe|trufor|pim)>.*?</call_\1>", re.S)
DEFAULT_BASE = ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/train_normalized"
DEFAULT_OUT = ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202/train_decision"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _local_evidence(value: str) -> str | None:
    if not value.lstrip().startswith("{"):
        return None
    try:
        payload = json.loads(value)
    except ValueError:
        return None
    if payload.get("expert") in ("trufor", "pim"):
        return payload.get("expert")
    if payload.get("capability") == "local_manipulation":
        return payload.get("expert", "local")
    return None


def _reason(value: str) -> str:
    match = re.search(r"Tool Target & Hypothesis:\s*([^\n]+)", value)
    if match:
        return re.sub(r"\s+", " ", match.group(1)).strip()[:260]
    report = re.search(r'"report"\s*:\s*"([^"]*)"', value)
    if report:
        return report.group(1)[:260]
    return re.sub(r"\s+", " ", value).strip()[:260]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    base = args.base.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    records = _load(base / "records.json")
    new_records, audits = [], []
    for record in records:
        trace = _load(ROOT / record["trace_path"])
        conversations = trace["conversations"]
        assistant_indices = [i for i, turn in enumerate(conversations)
                             if turn.get("from") == "gpt"]
        selected = None
        audit = None
        for index, turn in enumerate(conversations):
            if turn.get("from") != "user":
                continue
            local = _local_evidence(turn.get("value", ""))
            if local != "trufor":
                continue
            nxt = next((j for j in range(index + 1, len(conversations))
                        if conversations[j].get("from") == "gpt"), None)
            if nxt is None:
                continue
            ordinal = assistant_indices.index(nxt)
            value = conversations[nxt].get("value", "")
            calls = sorted(set(CALL_RE.findall(value)))
            selected = ordinal
            audit = {
                "assistant_turn": ordinal,
                "conversation_turn": nxt,
                "after": local,
                "kind": "call" if calls else "closing",
                "calls": calls,
                "reason": _reason(value),
                "text_head": value[:500],
            }
            break
        if selected is None:
            raise SystemExit(f"{record['sample_id']}: no post-TruFor assistant turn")
        # The selected turn is the first assistant turn after the first
        # TruFor evidence; no later final report is supervised.
        new_record = dict(record)
        new_record["supervise_assistant_turns"] = [selected]
        new_record["loss_turns"] = [audit]
        trace_path = out / "traces" / f"{record['sample_id']}.json"
        trace_path.write_text(json.dumps(trace, ensure_ascii=False, indent=1) + "\n",
                              encoding="utf-8")
        new_record["trace_path"] = str(trace_path.relative_to(ROOT))
        new_records.append(new_record)
        audits.append({
            "sample_id": record["sample_id"],
            "short_id": record.get("short_id"),
            "assistant_turns": len(assistant_indices),
            "selected_assistant_turn": selected,
            "calls": audit["calls"],
            "kind": audit["kind"],
            "reason": audit["reason"],
        })
    (out / "records.json").write_text(
        json.dumps(new_records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "selection.json").write_text(json.dumps({
        "schema": "decision_only_selection/1",
        "sample_ids": [r["sample_id"] for r in new_records],
        "loss_mode": "first_post_trufor_decision_only",
        "note": "PIM post-return report and all earlier turns are context only",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "loss_turns.json").write_text(json.dumps({
        "schema": "decision_only_loss_turns/1", "samples": audits,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["sample_id", "short_id", "category", "ground_truth", "call_order",
              "supervise_assistant_turns", "image_path", "trace_path"]
    with (out / "training_list.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for record in new_records:
            writer.writerow({key: record.get(key) for key in fields})
    print(json.dumps({
        "samples": len(new_records),
        "selected": {a["sample_id"]: a["selected_assistant_turn"] for a in audits},
        "pim": sum("pim" in a["calls"] for a in audits),
        "close": sum("pim" not in a["calls"] for a in audits),
        "out": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
