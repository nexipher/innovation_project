#!/usr/bin/env python3
"""Build the six-image PIM acceptance manifest (three EditBench pairs)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/pim_acceptance_20261201"
SOURCE = ROOT / "sft_data/editbench_dev20_20261201/manifest.json"
PAIRS = ["eb_gen_041_letter_style_real", "eb_gen_088_letter_style_real",
         "eb_gen_015_sawfish"]


def main() -> None:
    payload = json.loads(SOURCE.read_text(encoding="utf-8"))
    inputs = {row["variant_id"]: row for row in payload["inputs"]}
    samples = []
    for pair in PAIRS:
        for variant in ("original", "edited"):
            row = inputs[f"{pair}__{variant}"]
            # EditBench generated originals and their edits are both overall Fake.
            samples.append({
                "sample_id": row["variant_id"],
                "dataset": "EditBench",
                "group": pair,
                "pair_id": pair,
                "variant": variant,
                "label": "Fake",
                "local_label": "Tampered" if variant == "edited" else "Not tampered",
                "path": row["path"],
                "mask_path": row.get("mask_path"),
            })
    if len(samples) != 6:
        raise SystemExit(f"expected 6, got {len(samples)}")
    BASE.mkdir(parents=True, exist_ok=True)
    (BASE / "samples.json").write_text(json.dumps({
        "schema": "pim_acceptance6/1",
        "source": str(SOURCE.relative_to(ROOT)),
        "pairs": PAIRS,
        "samples": samples,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", len(samples), "samples")
    for row in samples:
        print(row["sample_id"], row["variant"], row["local_label"])


if __name__ == "__main__":
    main()
