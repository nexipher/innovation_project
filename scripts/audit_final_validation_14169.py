#!/usr/bin/env python3
"""§14.169 offline replay of the final-label validation gate on existing records.

Reads already-produced records only (no model inference); confirms that
normal legal verdicts do not trigger a validation correction or extra
final-only turn.
"""
from __future__ import annotations

import argparse
import glob
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from state_machine.controller import _local_tampered_overall_conflict  # noqa: E402

DEFAULT_SOURCES = [
    ("14141_full60", "sft_data/deep_review_independent_synthesis_14141_20261215/full60/batch*/records.json"),
    ("14166_A", "sft_data/inference_acceleration_14166_20261221/A/batch*/records.json"),
    ("14166_C", "sft_data/inference_acceleration_14166_20261221/C/batch*/records.json"),
    ("14166_D", "sft_data/inference_acceleration_14166_20261221/D/batch*/records.json"),
]


def scan_source(pattern: str):
    records = []
    files = sorted(glob.glob(str(ROOT / pattern)))
    for path in files:
        records.extend(json.loads(Path(path).read_text(encoding="utf-8")))
    statuses = Counter()
    triggers = 0
    extra_used = 0
    missing_validation = 0
    for record in records:
        fv = record.get("final_verdict") or record
        verdict = str(fv.get("verdict") or "")
        local = fv.get("local_manipulation")
        if _local_tampered_overall_conflict({"verdict": verdict, "local_manipulation": local}):
            triggers += 1
        vv = fv.get("verdict_validation")
        if not vv:
            missing_validation += 1
        else:
            statuses[str(vv.get("status"))] += 1
            if (vv.get("extra_final_only") or {}).get("used"):
                extra_used += 1
    return {
        "files_n": len(files),
        "records_n": len(records),
        "final_label_conflicts": triggers,
        "would_trigger_validation_correction": triggers,
        "missing_verdict_validation": missing_validation,
        "verdict_validation_status_counts": dict(statuses),
        "extra_final_only_used_n": extra_used,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    report = {
        "schema": "final_validation_replay_14169/1",
        "note": "Offline scan of existing main records; no inference and no label changes.",
        "sources": {},
    }
    total = 0
    for name, pattern in DEFAULT_SOURCES:
        report["sources"][name] = scan_source(pattern)
        total += report["sources"][name]["records_n"]
    report["total_records_n"] = total
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
