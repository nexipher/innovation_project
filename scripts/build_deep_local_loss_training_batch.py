#!/usr/bin/env python3
"""Build the seven-trace batch that supervises only local-evidence turns.

The full conversation and all tool images are preserved.  Training labels are
limited to the assistant turns that decide follow-up after a local expert
returns (TruFor -> PIM or closing; PIM -> closing).  The first description,
first call and other turns remain context only.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

CALL_RE = re.compile(r"<call_(probe|trufor|pim)>.*?</call_\1>", re.S)
DEFAULT_BASE = ROOT / "sft_data/sft_deep_local_20261202/train_7x2"
DEFAULT_OUT = ROOT / "sft_data/sft_deep_local_20261202/train_localonly_7x2"


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _is_local_evidence(value: str) -> bool:
    if not value.lstrip().startswith("{"):
        return False
    try:
        payload = json.loads(value)
    except ValueError:
        return False
    return (payload.get("expert") in ("trufor", "pim")
            or payload.get("capability") == "local_manipulation")


def _next_assistant(conversations: list, start: int) -> int | None:
    for index in range(start + 1, len(conversations)):
        if conversations[index].get("from") == "gpt":
            return index
    return None


def _reason(value: str) -> str:
    match = re.search(r"Tool Target & Hypothesis:\s*([^\n]+)", value)
    if match:
        return re.sub(r"\s+", " ", match.group(1)).strip()[:240]
    report = re.search(r'"report"\s*:\s*"([^"]*)"', value)
    if report:
        return report.group(1)[:240]
    return re.sub(r"\s+", " ", value).strip()[:240]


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
        selected: list[int] = []          # assistant ordinal
        audit_turns = []
        local_evidence_seen = False
        for conversation_index, turn in enumerate(conversations):
            if turn.get("from") != "user" or not _is_local_evidence(turn.get("value", "")):
                continue
            local_evidence_seen = True
            nxt = _next_assistant(conversations, conversation_index)
            if nxt is None:
                continue
            ordinal = assistant_indices.index(nxt)
            value = conversations[nxt].get("value", "")
            tags = CALL_RE.findall(value)
            # After PIM, a PROBE call is whole-image context, not a local
            # follow-up decision.  A PIM call after TruFor is supervised.
            if tags == ["probe"]:
                continue
            if ordinal not in selected:
                selected.append(ordinal)
                audit_turns.append({
                    "assistant_turn": ordinal,
                    "conversation_turn": nxt,
                    "after_local_evidence": _local_name(turn.get("value", "")),
                    "kind": "followup_decision" if tags else "closing",
                    "calls": tags,
                    "reason": _reason(value),
                })
        if local_evidence_seen:
            final_ordinal = len(assistant_indices) - 1
            if final_ordinal not in selected:
                selected.append(final_ordinal)
                value = conversations[assistant_indices[final_ordinal]].get("value", "")
                audit_turns.append({
                    "assistant_turn": final_ordinal,
                    "conversation_turn": assistant_indices[final_ordinal],
                    "after_local_evidence": "final",
                    "kind": "closing",
                    "calls": [],
                    "reason": _reason(value),
                })
        selected.sort()
        if not selected:
            raise SystemExit(f"{record['sample_id']}: no local-evidence turns selected")
        new_trace = copy.deepcopy(trace)
        trace_path = out / "traces" / f"{record['sample_id']}.json"
        trace_path.write_text(
            json.dumps(new_trace, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        new_record = dict(record)
        new_record.update({
            "trace_path": str(trace_path.relative_to(ROOT)),
            "supervise_assistant_turns": selected,
            "loss_turns": audit_turns,
        })
        new_records.append(new_record)
        audits.append({
            "sample_id": record["sample_id"],
            "assistant_turns": len(assistant_indices),
            "supervised_assistant_turns": selected,
            "context_assistant_turns": [i for i in range(len(assistant_indices))
                                        if i not in selected],
            "turns": audit_turns,
        })
    (out / "records.json").write_text(
        json.dumps(new_records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "selection.json").write_text(
        json.dumps({"schema": "deep_local_loss_selection/1",
                    "sample_ids": [r["sample_id"] for r in new_records],
                    "loss_mode": "local_evidence_turns_only",
                    "context": "first description, first call and other turns are context"},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "loss_turns.json").write_text(
        json.dumps({"schema": "deep_local_loss_turns/1", "samples": audits},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["sample_id", "short_id", "ground_truth", "call_order",
              "supervise_assistant_turns", "image_path", "trace_path"]
    with (out / "training_list.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for record in new_records:
            writer.writerow({key: record.get(key) for key in fields})
    print(json.dumps({
        "samples": len(new_records),
        "supervised_turns": {a["sample_id"]: a["supervised_assistant_turns"]
                             for a in audits},
        "out": str(out),
    }, ensure_ascii=False, indent=2))
    return 0


def _local_name(value: str) -> str:
    try:
        payload = json.loads(value)
        return payload.get("expert", "local")
    except ValueError:
        return "local"


if __name__ == "__main__":
    raise SystemExit(main())
