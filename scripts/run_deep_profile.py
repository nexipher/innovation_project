#!/usr/bin/env python3
"""§14.167 formal deep-mode runtime launcher for profiles A / C / D.

Profiles (see mllm/runtime_profiles.py and
docs/development/FORMAL_RUNTIME_CONFIG_14167.md):

* A (`deep_serial_a`): Transformers raw serial, concurrency 1, release
  per_sample, no experimental Prefix Cache.  Default / formal quality
  baseline / single-image interactive configuration.  Single-image runs
  remain `python main.py --image <path> --mllm qwen`; this launcher is for
  manifest/batch runs via scripts/run_perf_14156.py.
* C (`deep_vllm_c`): vLLM 0.35 HTTP, concurrency 4, FLASH_ATTN, Prefix Cache
  on, Batch Invariance off (VLLM_BATCH_INVARIANT=0).  Fast development and
  batch experiments.
* D (`deep_vllm_d`): same as C with Batch Invariance on
  (VLLM_BATCH_INVARIANT=1).  Preferred reproducible configuration for
  large-scale batch evaluation.

Only runtime/acceleration parameters differ; all profiles share the unchanged
forensic strategy, expert tool pool, prompts, controller, evidence checking
and independent synthesis.  The default serial entry and fast_batch_c6
profile are untouched.  Importing this module never imports vLLM, so an
environment without vLLM can still use A.

Examples:
  FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile A \
    --samples <samples.json> --out <out_dir> \
    --probe-cache <probe_cache.json> --cache-dir <expert_cache_dir>

  FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile C \
    --samples <samples.json> --out <out_dir> \
    --probe-cache <probe_cache.json> --cache-dir <expert_cache_dir>

  FORENSIC_ALLOW_GPU=1 python scripts/run_deep_profile.py --profile D \
    --samples <samples.json> --out <out_dir> \
    --probe-cache <probe_cache.json> --cache-dir <expert_cache_dir>

Use `--dry-run` to print the exact runner command without loading a model/GPU.
"""
from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mllm.runtime_profiles import (  # noqa: E402
    DEEP_PROFILES, get_profile, resolve_deep_profile_name,
)

RUN_PERF = ROOT / "scripts/run_perf_14156.py"
RUN_VLLM = ROOT / "scripts/run_vllm_14160.py"
PROFILE_CHOICES = ("A", "C", "D", "deep_serial_a", "deep_vllm_c", "deep_vllm_d")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run formal §14.167 deep profile A/C/D via the validated runners")
    parser.add_argument("--profile", "--config", dest="profile", required=True,
                        choices=PROFILE_CHOICES,
                        help="A/deep_serial_a, C/deep_vllm_c, or D/deep_vllm_d")
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--probe-cache", type=Path, default=None)
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument("--arm", default=None)
    parser.add_argument("--max-samples", type=int, default=None)
    parser.add_argument("--real-experts", action="store_true")
    parser.add_argument("--expert-reserve-gb", type=float, default=None,
                        help="A profile only (Transformers shared_batch reserve); "
                             "not supported by the vLLM C/D profiles")
    parser.add_argument("--vllm-bin", default=None,
                        help="override vLLM executable for C/D (default from profile: "
                             "formal isolated vLLM 0.35 venv)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the resolved command and exit without running")
    return parser


def build_runner_command(args: argparse.Namespace) -> list[str]:
    try:
        name = resolve_deep_profile_name(args.profile)
    except ValueError as exc:
        raise SystemExit(str(exc))
    profile = get_profile(name)
    if name == "deep_serial_a":
        cmd = [
            sys.executable, str(RUN_PERF),
            "--profile", name,
            "--samples", str(args.samples),
            "--out", str(args.out),
        ]
        if args.probe_cache is not None:
            cmd += ["--probe-cache", str(args.probe_cache)]
        if args.cache_dir is not None:
            cmd += ["--cache-dir", str(args.cache_dir)]
        if args.arm is not None:
            cmd += ["--arm", str(args.arm)]
        if args.max_samples is not None:
            cmd += ["--max-samples", str(args.max_samples)]
        if args.real_experts:
            cmd += ["--real-experts"]
        if args.expert_reserve_gb is not None:
            cmd += ["--expert-reserve-gb", str(args.expert_reserve_gb)]
        return cmd

    if args.expert_reserve_gb is not None:
        raise SystemExit("--expert-reserve-gb is only supported by the A profile")
    vllm_bin = str(args.vllm_bin or profile["vllm_bin"])
    cmd = [
        sys.executable, str(RUN_VLLM),
        "--samples", str(args.samples),
        "--out", str(args.out),
        "--mode", "deep",
        "--runtime", "vllm_http",
        "--concurrency", str(profile["concurrency"]),
        "--vllm-bin", vllm_bin,
        "--model-id", str(profile["model_id"]),
        "--model-revision", str(profile["model_revision"]),
        "--served-model-name", str(profile["served_model_name"]),
        "--max-model-len", str(profile["max_model_len"]),
        "--gpu-memory-utilization", str(profile["gpu_memory_utilization"]),
        "--max-num-seqs", str(profile["max_num_seqs"]),
        "--max-num-batched-tokens", str(profile["max_num_batched_tokens"]),
        "--limit-images", str(profile["limit_images"]),
        "--mm-processor-cache-gb", str(profile["mm_processor_cache_gb"]),
        "--seed", str(profile["seed"]),
        "--batch-invariant" if profile["batch_invariant"] else "--no-batch-invariant",
        "--attention-backend", str(profile["attention_backend"]),
        "--enable-prefix-caching",
        "--log-submit-events",
    ]
    if args.probe_cache is not None:
        cmd += ["--probe-cache", str(args.probe_cache)]
    if args.cache_dir is not None:
        cmd += ["--cache-dir", str(args.cache_dir)]
    if args.arm is not None:
        cmd += ["--arm", str(args.arm)]
    if args.max_samples is not None:
        cmd += ["--max-samples", str(args.max_samples)]
    if args.real_experts:
        cmd += ["--real-experts"]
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
