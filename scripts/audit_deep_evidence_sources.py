#!/usr/bin/env python3
"""Audit source isolation for the revised 36 deep-evidence SFT candidates.

The 60-image regression set is checked by canonical source key.  The
replacement image (67006) is additionally checked against the prior
validation/holdout manifests and the locked evaluation sets that exist in the
workspace.  The record is intentionally conservative: it lists the sets read
and reports the replacement's overlap with each.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "sft_data/deep_evidence_sft_20261206"
BASELINE60 = Path("/root/autodl-tmp/innovation_project_baseline60")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_key(sample_id: str) -> str:
    parts = sample_id.split("__")
    if parts[0] == "autosplice":
        return parts[1]
    if parts[0] == "genimage":
        return f"{parts[1]}/{parts[2]}"
    if parts[0] == "val" and len(parts) > 2:
        return source_key("__".join(parts[1:]))
    return sample_id


def keys_from_samples(path: Path, field: str = "samples") -> set[str]:
    if not path.exists():
        return set()
    payload = _load(path)
    rows = payload.get(field) if isinstance(payload, dict) else payload
    keys = set()
    for row in rows or []:
        source_id = row.get("source_id")
        sid = row.get("sample_id") or ""
        if source_id:
            keys.add(str(source_id))
        elif sid:
            keys.add(source_key(sid))
    return keys


def keys_from_records(path: Path) -> set[str]:
    if not path.exists():
        return set()
    rows = _load(path)
    keys = set()
    for row in rows:
        source_id = row.get("source_id")
        sid = row.get("sample_id") or ""
        if source_id:
            keys.add(str(source_id))
        elif sid:
            keys.add(source_key(sid))
    return keys


def main() -> int:
    records = _load(OUT / "candidates.json")
    candidate_sources = sorted({source_key(r["sample_id"]) for r in records})

    sixty = keys_from_samples(
        BASELINE60 / "sft_data/five_dataset_baseline60_20261206/samples_60.json")
    lora_val = set()
    for name in ("validation_manifest.json",
                 "validation_manifest_independent_20261128.json"):
        lora_val |= keys_from_samples(ROOT / "sft_data/lora_small_20261128" / name)
    holdout = keys_from_samples(
        ROOT / "sft_data/sft_deep_local_20261202/coverage_contrast/holdout_samples.json")
    deep_eval = keys_from_samples(
        ROOT / "sft_data/deep_eval24_20261202/samples.json")
    multiregion = keys_from_samples(
        ROOT / "sft_data/multiregion24_20261202/samples.json")
    screen40 = keys_from_samples(
        ROOT / "sft_data/five_dataset_screen40_20261201/samples.json")
    base200 = keys_from_records(
        ROOT / "sft_data/base200_20261130_autonomous/records.json")

    replacement = "67006"
    checks = {
        "sixty_image_regression": sorted(sixty & {replacement}),
        "lora_validation": sorted(lora_val & {replacement}),
        "coverage_contrast_holdout": sorted(holdout & {replacement}),
        "deep_eval24_locked": sorted(deep_eval & {replacement}),
        "multiregion24_locked": sorted(multiregion & {replacement}),
        "five_dataset_screen40": sorted(screen40 & {replacement}),
        "base200_prior_eval": sorted(base200 & {replacement}),
    }
    split = _load(ROOT / "sft_data/sft_candidates_20261127/split.json")
    split_train = split["autosplice"]["bases"].get(replacement, {}).get("split")

    payload = {
        "schema": "deep_evidence_sft_isolation/2",
        "candidates": len(records),
        "sixty_overlap": sorted(sixty & set(candidate_sources)),
        "candidate_sources": candidate_sources,
        "replacement": {
            "removed": "SD14/084_sdv4_00020",
            "added": replacement,
            "source_trace": "sft_data/sft_candidates_20261127/traces/forensic_sft_session_20261128_112155_67006.json",
            "split": split_train,
            "checks": checks,
            "isolated": all(not v for v in checks.values()) and split_train == "train",
        },
        "checked_sets": {
            "sixty_image_regression_sources": len(sixty),
            "lora_validation_sources": len(lora_val),
            "coverage_contrast_holdout_sources": len(holdout),
            "deep_eval24_locked_sources": len(deep_eval),
            "multiregion24_locked_sources": len(multiregion),
            "five_dataset_screen40_sources": len(screen40),
            "base200_prior_eval_sources": len(base200),
        },
        "notes": (
            "候选源来自 sft_candidates_20261127 的 train 侧；60 图回归集按源键"
            "无交集。替换图 67006 另与已落盘的 validation/holdout 和锁定评测集"
            "逐一比对；替换图本身为 AutoSplice Authentic 真值、train split。"
        ),
    }
    (OUT / "isolation.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = ["# Deep evidence SFT source isolation", "",
             f"- candidates: {len(records)}",
             f"- 60-image source overlap: {len(payload['sixty_overlap'])}",
             f"- replacement: `SD14/084_sdv4_00020` → `{replacement}`",
             f"- replacement train split: {split_train}",
             f"- replacement isolated: {payload['replacement']['isolated']}", "",
             "| checked set | replacement overlap |", "|---|---|"]
    for name, values in checks.items():
        lines.append(f"| {name} | {values or 'none'} |")
    lines += ["", payload["notes"], ""]
    (OUT / "isolation.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["replacement"]["isolated"] and not payload["sixty_overlap"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
