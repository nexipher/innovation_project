"""§14.159 named runtime profiles for the forensic inference runner.

The default remains the original serial runtime (`default_serial`).  The
fast-mode batch evaluation profile (`fast_batch_c6`) is the configuration
validated on 60 images in §14.158.  Deep mode keeps the original serial
configuration; shared_batch remains available as an experimental CLI option
but is not the formal deep evaluation profile.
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

PROFILES: dict[str, dict[str, Any]] = {
    "default_serial": DEFAULT_SERIAL_PROFILE,
    "fast_batch_c6": FAST_BATCH_C6_PROFILE,
}


def list_profiles() -> tuple[str, ...]:
    """Return available named profile names in a stable order."""
    return tuple(PROFILES)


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
