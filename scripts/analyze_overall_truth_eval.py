#!/usr/bin/env python3
"""Report the new deep metrics once: overall truth, local, FP, IoU.

Input is a JSON list (or {"samples": [...]}) of records carrying either
`task_truth`/`local_truth` or the new `overall_truth`, plus `final_verdict` or
`verdict`.  Old records are interpreted through their old fields; new records
are marked by `output_schema=deep_overall_truth_v1`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.eval_overall_truth import evaluate_overall_truth  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("records")
    parser.add_argument("--out")
    args = parser.parse_args()
    payload = json.loads(Path(args.records).read_text(encoding="utf-8"))
    records = payload.get("samples") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise SystemExit("records must be a list or {'samples': [...]}")
    report = evaluate_overall_truth(records)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
