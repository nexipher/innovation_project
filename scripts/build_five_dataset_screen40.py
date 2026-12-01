#!/usr/bin/env python3
"""Select the fixed-seed 40-image five-dataset fast screen.

Composition:
  GenImage          4 generated (4 distinct generators) + 4 real
  MNW + DIV2K       1 from each of the four MNW generators + 4 DIV2K real
  AutoSplice        4 edited + their 4 same-source originals
  Columbia          4 spliced + 4 authentic
  EditBench gen.    4 edited + their 4 generated originals (both overall Fake)

All images are JPEG-q95.  Labels, pairing and masks stay in this manifest and
are used offline only.
"""

from __future__ import annotations

import csv
import json
import random
from collections import Counter
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/five_dataset_screen40_20261201"
SEED = 20261201
MNW_GROUPS = ["Adobe_Firefly_v4", "ByteDance_Seedream_v4",
              "Google_Imagen4", "Midjourney_v7"]


def _load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _row(sample_id, dataset, group, label, path, *, variant=None,
         source_id=None, pair_id=None, mask_path=None, **extra):
    return {
        "sample_id": sample_id,
        "dataset": dataset,
        "group": group,
        "label": label,
        "variant": variant,
        "source_id": source_id,
        "pair_id": pair_id,
        "path": path,
        "mask_path": mask_path,
        **extra,
    }


def main() -> None:
    rng = random.Random(SEED)
    samples = []

    # GenImage: 4 distinct fake generators + 4 real, no_known_use only.
    gen = _load("dataset/GenImage_q95/eval_dev_manifest_20261102.json")["inputs"]
    gen = [r for r in gen if r.get("no_known_use")]
    fake_groups = sorted({r["group"] for r in gen if r["label"] == "Fake"})
    chosen_groups = sorted(rng.sample(fake_groups, 4))
    for group in chosen_groups:
        pool = sorted([r for r in gen if r["label"] == "Fake" and r["group"] == group],
                      key=lambda r: r["variant_id"])
        r = rng.choice(pool)
        samples.append(_row(r["variant_id"], "GenImage", group, "Fake", r["path"],
                            source_id=r["source_id"]))
    real_pool = sorted([r for r in gen if r["label"] == "Real"],
                       key=lambda r: r["variant_id"])
    for r in rng.sample(real_pool, 4):
        samples.append(_row(r["variant_id"], "GenImage", "Real", "Real", r["path"],
                            source_id=r["source_id"]))

    # MNW: one from each generator + 4 DIV2K real.
    mnw = [r for r in _load("dataset/mnw_div2k/inputs_manifest.json")["inputs"]
           if r["condition"] == "jpeg_q95"]
    for group in MNW_GROUPS:
        pool = sorted([r for r in mnw if r["group"] == group], key=lambda r: r["variant_id"])
        r = rng.choice(pool)
        samples.append(_row(r["variant_id"], "MNW", group, "Fake", r["path"],
                            source_id=r["source_id"]))
    div2k = sorted([r for r in mnw if r["group"] == "DIV2K_valid_HR"],
                   key=lambda r: r["variant_id"])
    for r in rng.sample(div2k, 4):
        samples.append(_row(r["variant_id"], "MNW", "DIV2K_valid_HR", "Real", r["path"],
                            source_id=r["source_id"]))

    # AutoSplice: four distinct forged bases and their authentic counterparts.
    asp = _load("sft_data/g8_localization/autosplice_dev_subset_20261102.json")
    inputs = {r["variant_id"]: r for r in asp["inputs"]}
    forged_bases = sorted([b for b in asp["bases"] if b["variant_count"] > 0],
                          key=lambda b: b["source_id"])
    for base in rng.sample(forged_bases, 4):
        sid = base["source_id"]
        fakes = sorted([r for r in asp["inputs"]
                        if r["label"] == "Fake" and r["source_id"] == sid],
                       key=lambda r: r["variant_id"])
        fake = rng.choice(fakes)
        real = inputs[base["authentic"]["variant_id"]]
        pair = f"autosplice_{sid}"
        samples.append(_row(fake["variant_id"], "AutoSplice", sid, "Fake", fake["path"],
                            variant=fake.get("variant"), source_id=sid, pair_id=pair,
                            mask_path=fake.get("mask_path")))
        samples.append(_row(real["variant_id"], "AutoSplice", sid, "Real", real["path"],
                            variant="authentic", source_id=sid, pair_id=pair,
                            mask_path=real.get("mask_path")))

    # Columbia: four spliced + four authentic from the 25-image dev screen.
    col = _load("sft_data/columbia_uncompressed_20261201/manifest.json")["samples"]
    for kind, label, n in (("spliced", "Fake", 4), ("authentic", "Real", 4)):
        pool = sorted([s for s in col if s["kind"] == kind], key=lambda s: s["sample_id"])
        for s in rng.sample(pool, n):
            samples.append(_row(s["sample_id"], "Columbia", s["stem"], label,
                                s["q95_path"], variant=kind, source_id=s["stem"],
                                mask_path=s.get("camera2_mask") if kind == "spliced" else None))

    # EditBench generated: both variants are overall Fake (the source is generated).
    eb = _load("sft_data/editbench_dev20_20261201/manifest.json")
    inputs = {r["variant_id"]: r for r in eb["inputs"]}
    pairs = sorted(eb["samples"], key=lambda s: s["sample_id"])
    for pair in rng.sample(pairs, 4):
        sid = pair["sample_id"]
        for variant in ("original", "edited"):
            r = inputs[f"{sid}__{variant}"]
            samples.append(_row(r["variant_id"], "EditBench", sid, "Fake", r["path"],
                                variant=variant, source_id=sid, pair_id=sid,
                                mask_path=r.get("mask_path"),
                                local_edit=(variant == "edited")))

    if len(samples) != 40:
        raise SystemExit(f"expected 40 samples, got {len(samples)}")
    ids = [s["sample_id"] for s in samples]
    if len(set(ids)) != 40:
        raise SystemExit("duplicate sample ids")
    for sample in samples:
        if not (ROOT / sample["path"]).exists():
            raise SystemExit(f"missing image: {sample['path']}")

    OUT.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "five_dataset_screen40/1",
        "seed": SEED,
        "counts": dict(Counter(s["dataset"] for s in samples)),
        "rules": {
            "GenImage": "4 distinct fake generators + 4 real; no_known_use only",
            "MNW": "one random image per MNW generator + 4 DIV2K real",
            "AutoSplice": "4 random forged bases from the dev subset, one variant each, plus same-source authentic",
            "Columbia": "4 spliced + 4 authentic from the 25-image dev screen",
            "EditBench": "4 random dev pairs; both original and edited are overall Fake because the source is generated",
            "labels": "overall image truth; masks/pairing offline only",
        },
        "samples": samples,
    }
    (OUT / "samples.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "samples.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["sample_id", "dataset", "group", "label", "variant", "source_id",
                  "pair_id", "path", "mask_path", "local_edit"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows([{k: s.get(k) for k in fields} for s in samples])
    print(json.dumps(payload["counts"], ensure_ascii=False, indent=2))
    for d in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        print(d, [(s["group"], s["variant"], s["label"]) for s in samples if s["dataset"] == d])


if __name__ == "__main__":
    main()
