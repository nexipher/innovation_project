#!/usr/bin/env python3
"""Read-only progress viewer for §14.201 H group."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--refresh", action="store_true", help="recompute snapshot from records (offline)")
    args = ap.parse_args()
    if args.refresh:
        snap = H.update_progress(event="manual_refresh")
    else:
        snap = H.jload(H.EXP / "progress.json", None)
        if not snap:
            snap = H.update_progress(event="manual_refresh")
    if args.json:
        print(json.dumps(snap, ensure_ascii=False, indent=1))
    else:
        p = H.EXP / "progress.txt"
        print(p.read_text(encoding="utf-8") if p.exists() else json.dumps(snap, ensure_ascii=False, indent=1))
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
