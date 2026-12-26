#!/usr/bin/env python3
"""Lightweight progress viewer for benchmark2000 formal seven-group evaluation.

Prints current progress (or JSON with --json). --watch N refreshes every N seconds
and rewrites progress.json/txt/html. A human can also open review/progress.html
or review/workbench/index.html (final workbench) anytime.
"""
from __future__ import annotations
import argparse, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_progress as P


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--watch", type=float, default=0.0)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    return P.main(["--json"] * int(args.json) + ["--write"] * int(args.write) +
                  (["--watch", str(args.watch)] if args.watch > 0 else []))


if __name__ == "__main__":
    raise SystemExit(main())
