"""CPU tests for §14.167 formal deep runtime profiles A/C/D and launcher."""
from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.runtime_profiles import (  # noqa: E402
    DEEP_SERIAL_A_PROFILE, DEEP_VLLM_C_PROFILE, DEEP_VLLM_D_PROFILE,
    DEEP_PROFILES, PROFILES, get_profile, resolve_deep_profile_name,
)
import run_deep_profile as deep_entry  # noqa: E402
import run_perf_14156 as perf_runner  # noqa: E402


def test_deep_profiles_exact_values_and_aliases():
    assert resolve_deep_profile_name("A") == "deep_serial_a"
    assert resolve_deep_profile_name("C") == "deep_vllm_c"
    assert resolve_deep_profile_name("D") == "deep_vllm_d"
    assert resolve_deep_profile_name("deep_vllm_c") == "deep_vllm_c"
    assert set(DEEP_PROFILES) == {"A", "C", "D"}
    assert PROFILES["deep_serial_a"] is DEEP_SERIAL_A_PROFILE
    assert PROFILES["deep_vllm_c"] is DEEP_VLLM_C_PROFILE
    assert PROFILES["deep_vllm_d"] is DEEP_VLLM_D_PROFILE
    with pytest.raises(ValueError):
        resolve_deep_profile_name("X")

    a = get_profile("deep_serial_a")
    assert a["mode"] == "deep"
    assert a["runtime"] == "baseline"
    assert a["release_mode"] == "per_sample"
    assert a["concurrency"] == 1
    assert a["prefix_cache"] is False

    c = get_profile("deep_vllm_c")
    d = get_profile("deep_vllm_d")
    assert c["runtime"] == "vllm_http" and c["mode"] == "deep"
    assert c["vllm_version"] == "0.35.0"
    assert c["concurrency"] == 4
    assert c["enable_prefix_caching"] is True
    assert c["batch_invariant"] is False
    assert c["attention_backend"] == "FLASH_ATTN"
    assert c["max_model_len"] == 65536
    assert c["gpu_memory_utilization"] == 0.78
    assert c["max_num_seqs"] == 4
    assert c["max_num_batched_tokens"] == 8192
    assert c["limit_images"] == 16
    assert c["mm_processor_cache_gb"] == 4.0
    assert c["seed"] == 0
    assert c["vllm_bin"].endswith("/vllm_env_14164/bin/vllm")
    assert d["batch_invariant"] is True
    assert {k: v for k, v in d.items() if k not in ("profile", "batch_invariant")} == {
        k: v for k, v in c.items() if k not in ("profile", "batch_invariant")
    }
    # profile copies are isolated
    c["concurrency"] = 99
    assert DEEP_VLLM_C_PROFILE["concurrency"] == 4


def test_a_profile_uses_existing_serial_runner_and_default_unchanged():
    # No profile keeps original serial defaults and still requires --mode.
    default = perf_runner.parse_args(["--mode", "deep", "--out", "/tmp/out"])
    assert default.runtime == "baseline"
    assert default.release_mode == "per_sample"
    assert default.concurrency == 1
    assert default.prefix_cache is False
    a = perf_runner.parse_args(
        ["--profile", "deep_serial_a", "--out", "/tmp/out"])
    assert a.profile == "deep_serial_a"
    assert a.mode == "deep"
    assert a.runtime == "baseline"
    assert a.release_mode == "per_sample"
    assert a.concurrency == 1
    assert a.prefix_cache is False
    # fast profile remains unchanged
    fast = perf_runner.parse_args(["--profile", "fast_batch_c6", "--out", "/tmp/out"])
    assert fast.mode == "fast" and fast.concurrency == 6 and fast.runtime == "shared_batch"
    # vLLM profiles are routed through the deep profile launcher, not run_perf
    with pytest.raises(SystemExit):
        perf_runner.parse_args(["--profile", "deep_vllm_c", "--out", "/tmp/out"])
    with pytest.raises(SystemExit):
        perf_runner.parse_args(["--profile", "deep_vllm_d", "--out", "/tmp/out"])


def test_deep_launcher_a_command_and_dry_run(capsys):
    args = deep_entry.build_arg_parser().parse_args([
        "--profile", "A", "--samples", "/tmp/samples.json", "--out", "/tmp/out",
        "--probe-cache", "/tmp/probe.json", "--cache-dir", "/tmp/cache",
        "--arm", "formal_a", "--max-samples", "7", "--expert-reserve-gb", "1.5",
    ])
    cmd = deep_entry.build_runner_command(args)
    assert cmd[:2] == [sys.executable, str(deep_entry.RUN_PERF)]
    assert cmd[2:4] == ["--profile", "deep_serial_a"]
    joined = " ".join(cmd)
    for token in ("--samples /tmp/samples.json", "--out /tmp/out",
                  "--probe-cache /tmp/probe.json", "--cache-dir /tmp/cache",
                  "--arm formal_a", "--max-samples 7", "--expert-reserve-gb 1.5"):
        assert token in joined
    assert "vllm" not in joined
    rc = deep_entry.main([
        "--profile", "A", "--samples", "/tmp/samples.json", "--out", "/tmp/out",
        "--dry-run",
    ])
    assert rc == 0
    printed = capsys.readouterr().out
    assert "--profile deep_serial_a" in printed


@pytest.mark.parametrize("profile,flag", [("C", "--no-batch-invariant"),
                                          ("D", "--batch-invariant")])
def test_deep_launcher_c_d_commands(profile, flag, capsys):
    args = deep_entry.build_arg_parser().parse_args([
        "--profile", profile, "--samples", "/tmp/samples.json", "--out", "/tmp/out",
        "--probe-cache", "/tmp/probe.json", "--cache-dir", "/tmp/cache",
        "--arm", f"formal_{profile}", "--max-samples", "3",
    ])
    cmd = deep_entry.build_runner_command(args)
    assert cmd[:2] == [sys.executable, str(deep_entry.RUN_VLLM)]
    joined = " ".join(cmd)
    for token in (
        "--mode deep", "--runtime vllm_http", "--concurrency 4",
        "--vllm-bin /root/autodl-tmp/vllm_env_14164/bin/vllm",
        "--max-model-len 65536", "--gpu-memory-utilization 0.78",
        "--max-num-seqs 4", "--max-num-batched-tokens 8192",
        "--limit-images 16", "--mm-processor-cache-gb 4.0",
        "--seed 0", "--attention-backend FLASH_ATTN",
        "--enable-prefix-caching", "--log-submit-events",
        "--samples /tmp/samples.json", "--out /tmp/out",
        "--probe-cache /tmp/probe.json", "--cache-dir /tmp/cache",
        "--arm formal_" + profile, "--max-samples 3",
    ):
        assert token in joined
    assert flag in cmd
    assert ("--no-batch-invariant" if flag == "--batch-invariant"
            else "--batch-invariant") not in cmd
    rc = deep_entry.main([
        "--profile", profile, "--samples", "/tmp/samples.json", "--out", "/tmp/out",
        "--dry-run",
    ])
    assert rc == 0
    printed = capsys.readouterr().out
    assert "--runtime vllm_http" in printed and flag in printed
    # printed command must be shell-safe
    assert shlex.split(printed)[0] == sys.executable


def test_deep_launcher_rejects_vllm_only_option_and_real_experts_passthrough():
    args = deep_entry.build_arg_parser().parse_args([
        "--profile", "C", "--samples", "/tmp/s", "--out", "/tmp/o",
        "--expert-reserve-gb", "1.0",
    ])
    with pytest.raises(SystemExit):
        deep_entry.build_runner_command(args)
    args_a = deep_entry.build_arg_parser().parse_args([
        "--profile", "deep_serial_a", "--samples", "/tmp/s", "--out", "/tmp/o",
        "--real-experts",
    ])
    assert "--real-experts" in deep_entry.build_runner_command(args_a)
    args_d = deep_entry.build_arg_parser().parse_args([
        "--profile", "deep_vllm_d", "--samples", "/tmp/s", "--out", "/tmp/o",
        "--vllm-bin", "/custom/vllm", "--real-experts",
    ])
    cmd_d = deep_entry.build_runner_command(args_d)
    assert "/custom/vllm" in cmd_d and "--real-experts" in cmd_d


def test_vllm_runner_cli_exposes_batch_invariant_and_attention_backend():
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_vllm_14160.py"), "--help"],
        cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    assert out.returncode == 0
    assert "--batch-invariant" in out.stdout
    assert "--no-batch-invariant" in out.stdout
    assert "--attention-backend" in out.stdout
