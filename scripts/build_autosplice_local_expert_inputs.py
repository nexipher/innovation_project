#!/usr/bin/env python3
"""Build the 20-image (10-pair) PIM/TruFor input manifest for AutoSplice.

The pairs are the ten blind-reviewed selections from plan.md §14.14.  Each pair
contributes one edited JPEG-q95 image and its same-source unedited q95 image.
The shared edit mask is carried for both rows so that the unedited image can be
scored in the same region offline; it is never given to either model.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
SOURCE = ROOT / "sft_data/autosplice_visible_fast_20261201/fast_run/inputs.json"
OUT = ROOT / "sft_data/autosplice_pim_trufor_20261201/inputs.json"
SELECTED = ["A02", "A03", "A06", "A11", "A12", "A14", "A15", "A18", "A19", "A20"]


def main() -> None:
    rows = json.loads(SOURCE.read_text(encoding="utf-8"))
    by_review = {}
    for row in rows:
        if row.get("review_id") in SELECTED:
            by_review.setdefault(row["review_id"], []).append(row)
    inputs = []
    for review in SELECTED:
        pair = by_review[review]
        if len(pair) != 2:
            raise SystemExit(f"{review}: expected 2 rows, got {len(pair)}")
        edited = next(r for r in pair if r["class"] == "edited")
        original = next(r for r in pair if r["class"] == "original")
        for row, variant in ((edited, "edited"), (original, "original")):
            inputs.append({
                "variant_id": f"autosplice__{row['source_id']}__{row['variant']}__{variant}__q95",
                "source_id": row["source_id"],
                "variant": variant,
                "review_id": review,
                "label": "Fake" if variant == "edited" else "Real",
                "path": row["path"],
                "mask_path": row["mask_path"],
                "mask_fraction": row["mask_fraction"],
                "selection_reason": row["selection_reason"],
            })
    if len(inputs) != 20:
        raise SystemExit(f"expected 20 inputs, got {len(inputs)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "schema": "autosplice_local_expert_inputs/1",
        "source": str(SOURCE.relative_to(ROOT)),
        "selected_reviews": SELECTED,
        "pairs": len(SELECTED),
        "inputs": inputs,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} inputs={len(inputs)}")


if __name__ == "__main__":
    main()
