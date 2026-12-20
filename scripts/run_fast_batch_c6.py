#!/usr/bin/env python3
"""§14.159 named launch entry for the formal fast-mode batch evaluation profile.

This is the reusable fast-mode c6 configuration validated on 60 images in
§14.158: shared_batch, concurrency/max_batch=6, dynamic48 auto memory profile,
length-similarity 2.0, 500 ms batch window, memory-safe, image-cache,
preprocess-cache, release-mode none.  Default commands without --profile (and
main.py single-image runs) remain original serial baseline/per-sample.

Example:
  FORENSIC_ALLOW_GPU=1 python scripts/run_fast_batch_c6.py \
    --samples sft_data/<manifest>/samples_200.json \
    --out sft_data/<run>/fast_batch_c6 \
    --probe-cache <complete_probe_cache.json> --cache-dir <baseline_cache>
"""
from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNER = ROOT / "scripts/run_perf_14156.py"
PROFILE_NAME = "fast_batch_c6"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=f"Run fast mode with the named {PROFILE_NAME} batch profile")
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--probe-cache", type=Path, default=None)
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument("--arm", default=None)
    parser.add_argument("--max-samples", type=int, default=None)
    parser.add_argument("--real-experts", action="store_true")
    parser.add_argument("--expert-reserve-gb", type=float, default=None)
    parser.add_argument("--dry-run", action="store_true",
                        help="print the resolved command and exit without running")
    return parser


def build_runner_command(args: argparse.Namespace) -> list[str]:
    cmd = [
        sys.executable, str(RUNNER),
        "--profile", PROFILE_NAME,
        "--samples", str(args.samples),
        "--out", str(args.out),
    ]
    if args.probe_cache is not None:
        cmd += ["--probe-cache", str(args.probe_cache)]
    if args.cache_dir is not None:
        cmd += ["--cache-dir", str(args.cache_dir)]
    if args.arm is not None:
        cmd += ["--arm", args.arm]
    if args.max_samples is not None:
        cmd += ["--max-samples", str(args.max_samples)]
    if args.real_experts:
        cmd += ["--real-experts"]
    if args.expert_reserve_gb is not None:
        cmd += ["--expert-reserve-gb", str(args.expert_reserve_gb)]
    return cmd


def main(argv=None) -> int:
    args = build_arg_parser().parse_args(argv)
    cmd = build_runner_command(args)
    if args.dry_run:
        print(" ".join(shlex.quote(str(x)) for x in cmd))
        return 0
    return subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
