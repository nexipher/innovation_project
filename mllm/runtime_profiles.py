"""§14.159/§14.167 named runtime profiles for the forensic inference runner.

The default remains the original serial runtime (`default_serial`).  The
fast-mode batch evaluation profile (`fast_batch_c6`) is the configuration
validated on 60 images in §14.158.  §14.167 adds the three formal deep-mode
configurations validated on the fixed 200-image comparison in §14.166:

* `deep_serial_a`: Transformers raw serial c1, release per_sample, no
  experimental Prefix Cache — default/formal quality baseline and
  single-image interactive configuration.
* `deep_vllm_c`: vLLM 0.35 HTTP, concurrency 4, Prefix Cache on,
  Batch Invariance off (`VLLM_BATCH_INVARIANT=0`) — fast development and
  batch experiments.
* `deep_vllm_d`: same as C with Batch Invariance on
  (`VLLM_BATCH_INVARIANT=1`) — preferred reproducible configuration for
  large-scale batch evaluation.

The base profiles `default_serial` and `fast_batch_c6` are unchanged.
vLLM profiles are pure data/configuration and import no vLLM package; an
environment without vLLM can still use A (`main.py` / `default_serial` /
`deep_serial_a`).  All deep profiles share the unchanged forensic strategy,
prompt/tool protocol, controller, evidence validation and independent
synthesis; see docs/development/FORMAL_RUNTIME_CONFIG_14167.md.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

DEFAULT_SERIAL_PROFILE: dict[str, Any] = {
    "profile": "default_serial",
    "runtime": "baseline",
    "release_mode": "per_sample",
    "concurrency": 1,
    "max_batch": 0,
    "batch_window_ms": 15.0,
    "memory_safe": True,
    "image_cache": False,
    "preprocess_cache": False,
    "memory_profile": "auto",
    "length_similarity_ratio": 2.0,
}

FAST_BATCH_C6_PROFILE: dict[str, Any] = {
    "profile": "fast_batch_c6",
    "mode": "fast",
    "runtime": "shared_batch",
    "concurrency": 6,
    "max_batch": 6,
    "memory_profile": "auto",
    "length_similarity_ratio": 2.0,
    "batch_window_ms": 500.0,
    "memory_safe": True,
    "image_cache": True,
    "preprocess_cache": True,
    "release_mode": "none",
}

DEEP_SERIAL_A_PROFILE: dict[str, Any] = {
    "profile": "deep_serial_a",
    "mode": "deep",
    "runtime": "baseline",
    "release_mode": "per_sample",
    "concurrency": 1,
    "max_batch": 0,
    "batch_window_ms": 15.0,
    "memory_safe": True,
    "image_cache": False,
    "preprocess_cache": False,
    "memory_profile": "auto",
    "length_similarity_ratio": 2.0,
    "prefix_cache": False,
}

DEEP_VLLM_C_PROFILE: dict[str, Any] = {
    "profile": "deep_vllm_c",
    "mode": "deep",
    "runtime": "vllm_http",
    "concurrency": 4,
    "vllm_version": "0.35.0",
    "vllm_bin": "/root/autodl-tmp/vllm_env_14164/bin/vllm",
    "vllm_env": "/root/autodl-tmp/vllm_env_14164",
    "batch_invariant": False,
    "enable_prefix_caching": True,
    "attention_backend": "FLASH_ATTN",
    "max_model_len": 65536,
    "gpu_memory_utilization": 0.78,
    "max_num_seqs": 4,
    "max_num_batched_tokens": 8192,
    "limit_images": 16,
    "mm_processor_cache_gb": 4.0,
    "seed": 0,
    "model_id": "Qwen/Qwen3-VL-8B-Instruct",
    "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
    "served_model_name": "qwen3-vl-8b",
}

DEEP_VLLM_D_PROFILE: dict[str, Any] = {
    **DEEP_VLLM_C_PROFILE,
    "profile": "deep_vllm_d",
    "batch_invariant": True,
}

DEEP_PROFILES: dict[str, dict[str, Any]] = {
    "A": DEEP_SERIAL_A_PROFILE,
    "C": DEEP_VLLM_C_PROFILE,
    "D": DEEP_VLLM_D_PROFILE,
}
DEEP_PROFILE_ALIASES: dict[str, str] = {
    "A": "deep_serial_a",
    "C": "deep_vllm_c",
    "D": "deep_vllm_d",
}

PROFILES: dict[str, dict[str, Any]] = {
    "default_serial": DEFAULT_SERIAL_PROFILE,
    "fast_batch_c6": FAST_BATCH_C6_PROFILE,
    "deep_serial_a": DEEP_SERIAL_A_PROFILE,
    "deep_vllm_c": DEEP_VLLM_C_PROFILE,
    "deep_vllm_d": DEEP_VLLM_D_PROFILE,
}

# Profiles accepted by the Transformers runner scripts/run_perf_14156.py.
RUNNER_PROFILES: tuple[str, ...] = (
    "default_serial", "fast_batch_c6", "deep_serial_a",
)


def list_profiles() -> tuple[str, ...]:
    """Return available named profile names in a stable order."""
    return tuple(PROFILES)


def resolve_deep_profile_name(value: str) -> str:
    """Resolve A/C/D labels or full names to a canonical deep profile name."""
    if value in DEEP_PROFILE_ALIASES:
        return DEEP_PROFILE_ALIASES[value]
    if value in ("deep_serial_a", "deep_vllm_c", "deep_vllm_d"):
        return value
    raise ValueError(
        f"unknown deep runtime profile: {value!r}; available: "
        f"{', '.join(DEEP_PROFILE_ALIASES)} / deep_serial_a, deep_vllm_c, deep_vllm_d")


def get_profile(name: str) -> dict[str, Any]:
    """Return a deep copy of a named runtime profile."""
    if name not in PROFILES:
        raise ValueError(
            f"unknown runtime profile: {name!r}; available: {', '.join(PROFILES)}")
    return deepcopy(PROFILES[name])


def apply_profile_to_namespace(args: Any, name: str) -> dict[str, Any]:
    """Apply a named profile to an argparse Namespace and return its values."""
    profile = get_profile(name)
    for key, value in profile.items():
        setattr(args, key, value)
    return profile


def describe_profile(name: str) -> Mapping[str, Any]:
    """Read-only-style helper returning a copy for logging/auditing."""
    return get_profile(name)
