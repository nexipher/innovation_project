#!/usr/bin/env python3
"""Build the 25-image TruFor input manifest for the Columbia dev screen.

The 15 spliced rows carry the official camera2 mask for offline scoring only;
the 10 authentic rows have no mask.  Image paths are the same JPEG-q95 files
used by the fast screen.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
BASE = ROOT / "sft_data/columbia_uncompressed_20261201"
MANIFEST = BASE / "manifest.json"
OUT = BASE / "trufor_inputs.json"


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    inputs = []
    for sample in manifest["samples"]:
        spliced = sample["kind"] == "spliced"
        inputs.append({
            "variant_id": sample["sample_id"],
            "source_id": sample["stem"],
            "variant": sample["kind"],
            "label": "Fake" if spliced else "Real",
            "path": sample["q95_path"],
            "mask_path": sample.get("camera2_mask") if spliced else None,
            "official_mask": sample.get("official_mask"),
            "camera2_mask": sample.get("camera2_mask"),
            "width": sample["width"],
            "height": sample["height"],
        })
    if len(inputs) != 25 or sum(r["label"] == "Fake" for r in inputs) != 15:
        raise SystemExit("expected 25 inputs with 15 spliced")
    OUT.write_text(json.dumps({
        "schema": "columbia_trufor_inputs/1",
        "source": str(MANIFEST.relative_to(ROOT)),
        "samples": len(inputs),
        "inputs": inputs,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} inputs={len(inputs)}")


if __name__ == "__main__":
    main()
