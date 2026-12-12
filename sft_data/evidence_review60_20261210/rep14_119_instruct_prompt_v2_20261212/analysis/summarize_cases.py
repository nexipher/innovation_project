#!/usr/bin/env python3
"""Print one compact block per sample for manual §14.119 review."""
import json
import sys
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent

def main():
    run_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DIR
    rows = json.load(open(run_dir / "records.json"))
    for r in rows:
        trace = json.load(open(r["trace_path"]))
        verdict = trace.get("final_verdict") or {}
        cands = r.get("candidate_assessment_check") or []
        if isinstance(cands, dict):
            cands = cands.get("candidates") or []
        top = ""
        if cands:
            c = cands[0]
            top = (f"{c.get('candidate_id')} bbox={c.get('bbox_normalized_1000')} "
                   f"resp={c.get('mean_response')} rel={c.get('reliability')}")
        closure = [(x.get("kind"), x.get("after_check"), x.get("called_tool"))
                   for x in (r.get("last_check_checks") or [])]
        print(f"## {r['sample_id']}")
        print(f"verdict={r.get('verdict')} local={r.get('local_manipulation')} "
              f"certainty={r.get('certainty')} order={r.get('executed_order')}")
        print(f"probe={r.get('probe_score')} trufor={r.get('trufor_score')} "
              f"pim={r.get('pim_map_stats')}")
        print(f"top={top}")
        print(f"closure={closure}")
        print((r.get("report") or "").replace("\n", " "))
        print()

if __name__ == "__main__":
    main()
