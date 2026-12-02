#!/usr/bin/env python3
"""Build the seven-trace deep-local SFT batch.

Only assistant text is normalized: each call turn keeps exactly one call tag,
and the planning rationale names the tool (PROBE / TruFor / PIM).  User
evidence turns, tool images and the full conversation are preserved unchanged.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

DEFAULT_IDS = [
    "autosplice__45713__authentic__q95",
    "autosplice__41158__authentic__q95",
    "autosplice__40323__authentic__q95",
    "autosplice__40745__1__q95",
    "autosplice__56646__0__q95",
    "autosplice__45883__1__q95",
    "autosplice__48152__0__q95",
]
LABELS = {"probe": "PROBE", "trufor": "TruFor", "pim": "PIM"}
CALL_RE = re.compile(r"<call_(probe|trufor|pim)>.*?</call_\1>", re.S)
REASON_RE = re.compile(r"(Tool Target & Hypothesis:\s*)([^\n]*)")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_turn(text: str, expected: str, turn_index: int) -> tuple[str, dict]:
    matches = CALL_RE.findall(text)
    calls = sorted(set(matches))
    if calls != [expected]:
        raise SystemExit(
            f"turn {turn_index}: call tags {calls} != expected [{expected}]")
    if len(matches) != 1:
        # Remove every tag, then append exactly one action tag.
        text = CALL_RE.sub("", text)
        text = text.rstrip() + f"\n<call_{expected}></call_{expected}>"
    match = REASON_RE.search(text)
    if not match:
        raise SystemExit(f"turn {turn_index}: missing Tool Target & Hypothesis")
    reason = match.group(2).strip()
    reason = re.sub(r"^[—–\-]+\s*", "", reason)
    label = LABELS[expected]
    if not reason.lower().startswith(label.lower()):
        reason = f"{label} — {reason}" if reason else label
    text = text[:match.start(2)] + reason + text[match.end(2):]
    return text, {
        "turn": turn_index,
        "tool": expected,
        "original_call_tags": len(matches),
        "normalized_call_tags": len(CALL_RE.findall(text)),
        "reason_names_tool": reason.lower().startswith(label.lower()),
        "reason": reason[:240],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-dir", type=Path,
                        default=ROOT / "sft_data/sft_deep_local_20261202")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/sft_deep_local_20261202/train_7x2")
    parser.add_argument("--ids", nargs="*", default=DEFAULT_IDS)
    args = parser.parse_args()
    candidate_dir = args.candidate_dir.resolve()
    out = args.out.resolve()
    traces_dir = out / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    records = {row["sample_id"]: row for row in
               _load(candidate_dir / "records.json")}
    training_records, audit = [], []
    for sample_id in args.ids:
        record = records.get(sample_id)
        if not record:
            raise SystemExit(f"missing candidate record: {sample_id}")
        trace_path = ROOT / (record.get("trajectory_path")
                             or record["trace_path"])
        trace = _load(trace_path)
        expected = list(record["call_order"])
        assistant_turns = [i for i, turn in enumerate(trace["conversations"])
                           if turn.get("from") == "gpt"]
        call_turns = [i for i in assistant_turns
                      if CALL_RE.search(trace["conversations"][i].get("value", ""))]
        if len(call_turns) != len(expected):
            raise SystemExit(
                f"{sample_id}: {len(call_turns)} call turns != {len(expected)} calls")
        turn_audit = []
        call_index = 0
        for index in assistant_turns:
            turn = trace["conversations"][index]
            text = turn.get("value", "")
            matches = CALL_RE.findall(text)
            if not matches:
                if index == assistant_turns[-1]:
                    continue
                raise SystemExit(f"{sample_id}: assistant turn {index} has no call tag")
            if call_index >= len(expected):
                raise SystemExit(f"{sample_id}: extra call turn {index}")
            normalized, meta = normalize_turn(text, expected[call_index], index)
            turn["value"] = normalized
            turn_audit.append(meta)
            call_index += 1
        if call_index != len(expected):
            raise SystemExit(f"{sample_id}: normalized {call_index} calls")
        normalized_path = traces_dir / f"{sample_id}.json"
        normalized_path.write_text(
            json.dumps(trace, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        training_records.append({
            "sample_id": sample_id,
            "short_id": record.get("short_id"),
            "category": record.get("category"),
            "review_status": record.get("review_status"),
            "image_path": record.get("path") or record["image_path"],
            "source_image": record.get("source_path") or record.get("source_image"),
            "ground_truth": record["ground_truth"],
            "task_truth": record.get("task_truth"),
            "call_order": expected,
            "trace_path": str(normalized_path.relative_to(ROOT)),
            "original_trace_path": (record.get("trajectory_path")
                                    or record["trace_path"]),
        })
        audit.append({
            "sample_id": sample_id,
            "assistant_turns": len(assistant_turns),
            "call_turns": len(call_turns),
            "calls": expected,
            "turns": turn_audit,
            "normalized_trace": str(normalized_path.relative_to(ROOT)),
        })
    (out / "records.json").write_text(
        json.dumps(training_records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "selection.json").write_text(
        json.dumps({"schema": "deep_local_training_selection/1",
                    "sample_ids": args.ids,
                    "excluded": {"A2": "reference_only; local-edit truth unverified",
                                 "C2": "control only; no trajectory"}},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "normalization_audit.json").write_text(
        json.dumps({"schema": "deep_local_training_normalization/1",
                    "samples": audit}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    fields = ["sample_id", "short_id", "category", "review_status",
              "ground_truth", "task_truth", "call_order", "image_path",
              "source_image", "trace_path", "original_trace_path"]
    with (out / "training_list.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(training_records)
    print(json.dumps({"samples": len(training_records),
                      "calls": {row["sample_id"]: row["call_order"]
                                for row in training_records},
                      "out": str(out)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
