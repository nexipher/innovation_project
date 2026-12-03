#!/usr/bin/env python3
"""Freeze the unseen 24-image set for the main/branch comparison.

Rules:
- 4 edited + 4 unedited per dataset (AutoSplice, Columbia, EditBench).
- Exclude every source already used by prior sample lists / the EditBench
  dev20 manifest, and both variants of that source.
- Columbia: the curated q95 pool is smaller than 8 unseen sources, so pick
  raw stems with no prior reference under sft_data and convert them with the
  same q95/mask pipeline as the existing Columbia inputs.
- Masks are for offline scoring only; no expert score is read while selecting.
"""

from __future__ import annotations

import json
import random
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sft_data/unseen24_20261203"
COL_Q95 = OUT / "columbia/inputs_q95"
COL_MASKS = OUT / "columbia/masks"
SEED = 20261203


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _prior_sources() -> dict[str, set[str]]:
    used = {"AutoSplice": set(), "Columbia": set(), "EditBench": set()}
    for path in sorted(ROOT.glob("sft_data/**/samples.json")):
        if OUT in path.parents:
            continue
        data = _load(path)
        for sample in data.get("samples") or []:
            _add_used(used, sample.get("path") or "")
    for path in sorted(ROOT.glob("sft_data/**/cases.json")):
        if OUT in path.parents:
            continue
        data = _load(path)
        for case in data.get("cases") or []:
            _add_used(used, case.get("trace") or "")
    dev = _load(ROOT / "sft_data/editbench_dev20_20261201/manifest.json")
    for pair in dev.get("existing5") or []:
        used["EditBench"].add(pair)
    for pair in dev.get("new15") or []:
        used["EditBench"].add(pair)
    return used


def _add_used(used: dict[str, set[str]], path: str) -> None:
    match = re.search(
        r"AutoSplice_q95/(?:Authentic|Forged_JPEG100)/([^/]+)\.jpg$", path)
    if match:
        stem = match.group(1)
        used["AutoSplice"].add(re.sub(r"_\d+$", "", stem))
        return
    match = re.search(r"columbia[^/]*/inputs_q95/([^/]+)\.jpg$", path)
    if match:
        used["Columbia"].add(
            re.sub(r"__(?:spliced|authentic)$", "", match.group(1)))
        return
    match = re.search(r"editbench[^/]*/inputs_jpeg_q95/([^/]+)\.jpg$", path)
    if match:
        used["EditBench"].add(
            re.sub(r"__(?:edited|original)$", "", match.group(1)))


def _take(pool: list[str], count: int, rng: random.Random) -> list[str]:
    pool = sorted(set(pool))
    rng.shuffle(pool)
    if len(pool) < count:
        raise SystemExit(f"not enough candidates: {len(pool)} < {count}")
    return sorted(pool[:count])


def _unreferenced(stem: str) -> bool:
    cmd = ["grep", "-RlF", "--include=*.json", "--include=*.md",
           "--include=*.csv", "--include=*.txt", stem, str(ROOT / "sft_data")]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True)
    hits = [line for line in proc.stdout.splitlines()
            if str(OUT) not in line]
    return not hits


def _q95(src: Path, dst: Path) -> tuple[int, int]:
    image = Image.open(src).convert("RGB")
    dst.parent.mkdir(parents=True, exist_ok=True)
    image.save(dst, "JPEG", quality=95, subsampling=2,
               optimize=False, progressive=False)
    return image.size


def _write_camera2_mask(edgemask: Path, dst: Path,
                        size: tuple[int, int]) -> None:
    arr = np.asarray(Image.open(edgemask).convert("RGB")).astype(int)
    height, width = arr.shape[:2]
    if (width, height) != size:
        raise SystemExit(f"edgemask/image size mismatch: {edgemask}")
    red, green, blue = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    mask = (green > 140) & (green > red + 60) & (green > blue + 60)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((mask.astype(np.uint8) * 255), "L").save(dst)


def build_autosplice(used: set[str], rng: random.Random) -> list[dict]:
    authentic = {
        path.stem: path
        for path in (ROOT / "dataset/AutoSplice_q95/Authentic").glob("*.jpg")
    }
    forged: dict[str, list[Path]] = {}
    for path in (ROOT / "dataset/AutoSplice_q95/Forged_JPEG100").glob("*.jpg"):
        match = re.match(r"(.+)_(\d+)$", path.stem)
        if match:
            forged.setdefault(match.group(1), []).append(path)
    mask_dir = ROOT / "dataset/AutoSplice/Mask"
    edit_pool = [
        stem for stem in forged
        if stem in authentic and (mask_dir / f"{stem}_mask.png").exists()
        and stem not in used
    ]
    plain_pool = [
        stem for stem in authentic
        if stem not in used
    ]
    edit_stems = _take(edit_pool, 4, rng)
    plain_stems = _take(
        [stem for stem in plain_pool if stem not in edit_stems], 4, rng)
    samples = []
    for stem in edit_stems:
        variant = sorted(forged[stem])[0]
        samples.append({
            "sample_id": f"autosplice__{stem}__{variant.stem.split('_')[-1]}__q95",
            "dataset": "AutoSplice",
            "edited": True,
            "pair_id": f"as__{stem}",
            "path": str(variant.relative_to(ROOT)),
            "label": "Fake",
            "whole_image_generation": "Real",
            "local_manipulation": "Tampered",
            "mask_path": str((mask_dir / f"{stem}_mask.png").relative_to(ROOT)),
            "note": "AutoSplice forged q95; unseen base",
        })
    for stem in plain_stems:
        samples.append({
            "sample_id": f"autosplice__{stem}__authentic__q95",
            "dataset": "AutoSplice",
            "edited": False,
            "pair_id": f"as__{stem}",
            "path": str(authentic[stem].relative_to(ROOT)),
            "label": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "mask_path": None,
            "note": "AutoSplice authentic q95; unseen base",
        })
    return samples


def build_editbench(used: set[str], rng: random.Random) -> list[dict]:
    base = ROOT / "sft_data/editbench_generated_20261130"
    inputs = base / "inputs_jpeg_q95"
    masks = base / "masks"
    pairs = {}
    for path in inputs.glob("*__edited.jpg"):
        pair = path.name[:-len("__edited.jpg")]
        original = inputs / f"{pair}__original.jpg"
        mask = masks / f"{pair}__mask.png"
        if original.exists() and mask.exists():
            pairs[pair] = (original, path, mask)
    unseen = [pair for pair in pairs if pair not in used]
    chosen = _take(unseen, 8, rng)
    edit_pairs, plain_pairs = chosen[:4], chosen[4:]
    samples = []
    for pair in edit_pairs:
        original, edited, mask = pairs[pair]
        samples.append({
            "sample_id": f"editbench__{pair}__edited",
            "dataset": "EditBench",
            "edited": True,
            "pair_id": f"eb__{pair}",
            "path": str(edited.relative_to(ROOT)),
            "label": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Tampered",
            "mask_path": str(mask.relative_to(ROOT)),
            "note": "EditBench generated + verified local edit; unseen pair",
        })
    for pair in plain_pairs:
        original, edited, mask = pairs[pair]
        samples.append({
            "sample_id": f"editbench__{pair}__original",
            "dataset": "EditBench",
            "edited": False,
            "pair_id": f"eb__{pair}",
            "path": str(original.relative_to(ROOT)),
            "label": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Not tampered",
            "mask_path": None,
            "note": "EditBench generated reference; unseen pair",
        })
    return samples


def build_columbia(used: set[str], rng: random.Random) -> list[dict]:
    raw = ROOT / "dataset/Columbia/raw"
    spliced_dir = raw / "4cam_splc"
    auth_dir = raw / "4cam_auth"
    curated = set()
    for directory in (ROOT / "sft_data/columbia_uncompressed_20261201/inputs_q95",
                      ROOT / "sft_data/columbia_b7_20261202/inputs_q95"):
        for path in directory.glob("*.jpg"):
            curated.add(re.sub(r"__(?:spliced|authentic)$", "", path.stem))
    spliced_pool = [
        path.stem for path in spliced_dir.glob("*.tif")
        if (spliced_dir / "edgemask" / f"{path.stem}_edgemask.jpg").exists()
        and path.stem not in used and path.stem not in curated
    ]
    auth_pool = [
        path.stem for path in auth_dir.glob("*.tif")
        if path.stem not in used and path.stem not in curated
    ]
    chosen_spliced = []
    for stem in sorted(set(spliced_pool)):
        if _unreferenced(stem):
            chosen_spliced.append(stem)
        if len(chosen_spliced) == 4:
            break
    chosen_auth = []
    for stem in sorted(set(auth_pool)):
        if _unreferenced(stem):
            chosen_auth.append(stem)
        if len(chosen_auth) == 4:
            break
    if len(chosen_spliced) < 4 or len(chosen_auth) < 4:
        raise SystemExit("not enough unreferenced Columbia raw stems")
    samples = []
    for stem in chosen_spliced:
        src = spliced_dir / f"{stem}.tif"
        image = COL_Q95 / f"{stem}__spliced.jpg"
        mask = COL_MASKS / f"{stem}__camera2.png"
        size = _q95(src, image)
        _write_camera2_mask(
            spliced_dir / "edgemask" / f"{stem}_edgemask.jpg", mask, size)
        samples.append({
            "sample_id": f"columbia__{stem}__spliced",
            "dataset": "Columbia",
            "edited": True,
            "pair_id": f"col__{stem}",
            "path": str(image.relative_to(ROOT)),
            "label": "Fake",
            "whole_image_generation": "Real",
            "local_manipulation": "Tampered",
            "mask_path": str(mask.relative_to(ROOT)),
            "note": "Columbia official spliced; unseen raw stem, q95",
        })
    for stem in chosen_auth:
        src = auth_dir / f"{stem}.tif"
        image = COL_Q95 / f"{stem}__authentic.jpg"
        _q95(src, image)
        samples.append({
            "sample_id": f"columbia__{stem}__authentic",
            "dataset": "Columbia",
            "edited": False,
            "pair_id": f"col__{stem}",
            "path": str(image.relative_to(ROOT)),
            "label": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "mask_path": None,
            "note": "Columbia official authentic; unseen raw stem, q95",
        })
    return samples


def main() -> int:
    used = _prior_sources()
    rng = random.Random(SEED)
    autosplice = build_autosplice(used["AutoSplice"], rng)
    columbia = build_columbia(used["Columbia"], rng)
    editbench = build_editbench(used["EditBench"], rng)
    samples = autosplice + columbia + editbench
    ids = [sample["sample_id"] for sample in samples]
    if len(samples) != 24 or len(set(ids)) != 24:
        raise SystemExit(f"bad sample count: {len(samples)}")
    for dataset in ("AutoSplice", "Columbia", "EditBench"):
        rows = [sample for sample in samples if sample["dataset"] == dataset]
        edited = sum(bool(sample["edited"]) for sample in rows)
        if len(rows) != 8 or edited != 4:
            raise SystemExit(f"bad {dataset} split: {len(rows)}/{edited}")
    payload = {
        "schema": "unseen24/1",
        "created_at": "2026-12-03",
        "seed": SEED,
        "note": "4 edited + 4 unedited per dataset; masks offline only; "
                "sources excluded if used by a prior sample list or the "
                "EditBench dev20 manifest; Columbia uses unreferenced raw stems.",
        "counts": {dataset: {
            "total": 8,
            "edited": 4,
            "unedited": 4,
        } for dataset in ("AutoSplice", "Columbia", "EditBench")},
        "samples": samples,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "samples.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps({
        "schema": "unseen24/1",
        "samples": len(samples),
        "out": str(OUT / "samples.json"),
        "ids": ids,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
