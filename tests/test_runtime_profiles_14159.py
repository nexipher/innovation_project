"""CPU tests for §14.159 named runtime profiles and fast c6 launch entry."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.runtime_profiles import (  # noqa: E402
    FAST_BATCH_C6_PROFILE, PROFILES, apply_profile_to_namespace,
    get_profile, list_profiles,
)
import run_fast_batch_c6 as fast_entry  # noqa: E402
import run_perf_14156 as perf_runner  # noqa: E402


def test_default_serial_remains_default_without_profile():
    args = perf_runner.parse_args(["--mode", "fast", "--out", "/tmp/out"])
    assert args.profile is None
    assert args.runtime == "baseline"
    assert args.release_mode == "per_sample"
    assert args.concurrency == 1
    assert args.max_batch == 0
    assert args.image_cache is False
    assert args.preprocess_cache is False
    assert args.memory_profile == "auto"


def test_fast_batch_c6_profile_fields_exact():
    assert "fast_batch_c6" in PROFILES
    assert "default_serial" in PROFILES
    args = perf_runner.parse_args(["--profile", "fast_batch_c6", "--out", "/tmp/out"])
    assert args.profile == "fast_batch_c6"
    assert args.mode == "fast"
    assert args.runtime == "shared_batch"
    assert args.concurrency == 6
    assert args.max_batch == 6
    assert args.memory_profile == "auto"
    assert args.length_similarity_ratio == 2.0
    assert args.batch_window_ms == 500.0
    assert args.memory_safe is True
    assert args.image_cache is True
    assert args.preprocess_cache is True
    assert args.release_mode == "none"
    assert args.expert_reserve_gb == 0.0
    # profile copy is isolated from mutable global defaults
    profile = get_profile("fast_batch_c6")
    profile["concurrency"] = 99
    assert FAST_BATCH_C6_PROFILE["concurrency"] == 6


def test_default_serial_profile_and_conflicting_mode():
    args = perf_runner.parse_args(
        ["--profile", "default_serial", "--mode", "deep", "--out", "/tmp/out"])
    assert args.runtime == "baseline"
    assert args.release_mode == "per_sample"
    assert args.concurrency == 1
    assert args.image_cache is False
    assert args.preprocess_cache is False
    with pytest.raises(SystemExit):
        perf_runner.parse_args(
            ["--profile", "fast_batch_c6", "--mode", "deep", "--out", "/tmp/out"])
    with pytest.raises(SystemExit):
        perf_runner.parse_args(["--out", "/tmp/out"])


def test_fast_batch_c6_wrapper_command_contains_profile_and_passthrough():
    args = fast_entry.build_arg_parser().parse_args([
        "--samples", "/tmp/samples_200.json",
        "--out", "/tmp/fast_out",
        "--probe-cache", "/tmp/probe_cache.json",
        "--cache-dir", "/tmp/cache",
        "--arm", "fast200_c6",
        "--max-samples", "5",
    ])
    cmd = fast_entry.build_runner_command(args)
    assert cmd[:2] == [sys.executable, str(fast_entry.RUNNER)]
    assert cmd[2:4] == ["--profile", "fast_batch_c6"]
    joined = " ".join(cmd)
    for token in ("--samples /tmp/samples_200.json", "--out /tmp/fast_out",
                  "--probe-cache /tmp/probe_cache.json", "--cache-dir /tmp/cache",
                  "--arm fast200_c6", "--max-samples 5"):
        assert token in joined
    assert "--runtime" not in cmd  # supplied by named profile in runner
    assert "--mode" not in cmd


def test_fast_batch_c6_wrapper_dry_run_prints_command(capsys):
    rc = fast_entry.main([
        "--samples", "/tmp/samples.json", "--out", "/tmp/out", "--dry-run",
    ])
    assert rc == 0
    out = capsys.readouterr().out
    assert "--profile fast_batch_c6" in out
    assert "--samples /tmp/samples.json" in out


def test_apply_profile_unknown_raises():
    with pytest.raises(ValueError):
        get_profile("nonexistent")
    assert list_profiles() == (
        "default_serial", "fast_batch_c6",
        "deep_serial_a", "deep_vllm_c", "deep_vllm_d",
    )
    class NS:
        pass
    ns = NS()
    apply_profile_to_namespace(ns, "default_serial")
    assert ns.runtime == "baseline" and ns.release_mode == "per_sample"
