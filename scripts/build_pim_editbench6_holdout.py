#!/usr/bin/env python3
"""Build six fresh EditBench dev pairs for the PIM prompt-rule check.

Pairs used in the PIM rule/tuning (015, 041, 088) and in the 40-image
overall screen (038, 058, 064, 086) are excluded.  The six remaining pairs
were chosen for attribute/scene coverage, without looking at expert scores.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
SOURCE = ROOT / "sft_data/editbench_dev20_20261201/manifest.json"
OUT = ROOT / "sft_data/pim_editbench6_20261201"
PAIRS = [
    "eb_gen_025_dog",             # material/color, painting
    "eb_gen_034_pangolin",        # color, real
    "eb_gen_050_bird",            # shape, real
    "eb_gen_076_rodent",          # size, indoor
    "eb_gen_102_cat",             # count, outdoor
    "eb_gen_112_letter_style_real",  # count/text, real
]


def main() -> None:
    payload = json.loads(SOURCE.read_text(encoding="utf-8"))
    inputs = {row["variant_id"]: row for row in payload["inputs"]}
    samples = []
    for pair in PAIRS:
        for variant in ("original", "edited"):
            row = inputs[f"{pair}__{variant}"]
            samples.append({
                "sample_id": row["variant_id"],
                "dataset": "EditBench",
                "pair_id": pair,
                "variant": variant,
                "label": "Fake",
                "local_label": "Tampered" if variant == "edited" else "Not tampered",
                "path": row["path"],
                "mask_path": row.get("mask_path"),
            })
    if len(samples) != 12:
        raise SystemExit(f"expected 12, got {len(samples)}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "samples.json").write_text(json.dumps({
        "schema": "pim_editbench6/1",
        "source": str(SOURCE.relative_to(ROOT)),
        "excluded_for_pim_rule": ["eb_gen_015_sawfish", "eb_gen_041_letter_style_real",
                                  "eb_gen_088_letter_style_real"],
        "excluded_for_prior_screen": ["eb_gen_038_gecko", "eb_gen_058_pangolin",
                                      "eb_gen_064_triangle", "eb_gen_086_gecko"],
        "selection": "six remaining pairs, chosen for attribute/scene coverage; no expert scores read",
        "pairs": PAIRS,
        "samples": samples,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", len(samples), "samples")
    for row in samples:
        print(row["sample_id"], row["variant"], row["local_label"])


if __name__ == "__main__":
    main()
