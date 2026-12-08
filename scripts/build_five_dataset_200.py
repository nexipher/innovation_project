#!/usr/bin/env python3
"""Build the locked ~200-image five-dataset baseline before delivery/SFT.

Composition (one manifest, one order, one truth/mask set for every arm):
  GenImage   20 generated + 20 Real
  MNW        20 generated + 20 DIV2K Real
  AutoSplice 20 authentic + 20 forged (same-source pairs)
  Columbia   20 authentic + 20 spliced (no official same-source pairing)
  EditBench  20 generated originals + 20 edited (same-pair, both overall Fake)

All images are JPEG-q95.  Prior-use exclusion is source-unit based: every
source already seen in a prior run record, selected sample manifest, training
manifest or review disposition is excluded together with all its variants.
Catalog/split manifests are not treated as usage.  Truth and masks are stored
in the manifest for offline scoring only.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data/five_dataset_200_20261208"
SEED = 20261208
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")
TIERS = ("subtle", "mid", "obvious")

# Files that describe actual runs / selected samples, not catalogs or splits.
RUN_FILE_NAMES = {
    "records.json", "records.jsonl", "per_image.json", "per_sample.csv",
    "scores.jsonl", "dispositions.jsonl",
}
RUN_DIR_HINTS = (
    "base200", "deep_sft", "deep_evidence_sft", "sft_trial", "sft_deep_local",
    "sft_first_tool", "sft_candidates", "lora_small", "dual_mode",
    "columbia_uncompressed", "columbia_b7", "editbench_dev20",
    "five_dataset", "multiregion", "pim_", "autosplice_", "g8_acceptance",
    "deep_eval24", "deep_lora12", "deep60", "deep_smoke",
)
KEYS = {
    "sample_id", "source_id", "variant_id", "pair_id", "path", "source_path",
    "mask_path", "q95_path", "jpeg_reference_path", "jpeg_edited_path",
    "image_path", "trace_path", "raw_path", "stem", "file_stem",
    "dataset", "family", "group",
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def q95(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as image:
        image.convert("RGB").save(
            dst, "JPEG", quality=95, subsampling=2,
            optimize=False, progressive=False)


def mask_fraction(path: Path) -> float:
    mask = np.asarray(Image.open(path).convert("L")) > 0
    return round(float(mask.mean()), 6)


def camera2_mask(edgemask: Path, out: Path) -> float:
    arr = np.asarray(Image.open(edgemask).convert("RGB")).astype(int)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    green = (g > 140) & (g > r + 60) & (g > b + 60)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((green.astype(np.uint8) * 255), "L").save(out)
    return round(float(green.mean()), 6)


def worktree_roots():
    roots = []
    text = subprocess.run(
        ["git", "worktree", "list", "--porcelain"],
        cwd=ROOT, capture_output=True, text=True).stdout
    for line in text.splitlines():
        if line.startswith("worktree "):
            roots.append(Path(line.split(" ", 1)[1]))
    for path in Path("/root/autodl-tmp").glob("dual_*review_bundle*"):
        roots.append(path)
    return sorted(set(roots))


def wanted_run_file(path: Path) -> bool:
    name = path.name.lower()
    parent = str(path.parent).lower()
    if name in RUN_FILE_NAMES:
        return True
    if name.startswith("samples") and name.endswith(".json"):
        return True
    if name.endswith("_samples.json"):
        return True
    if name.startswith(("candidates", "selection", "shortlist", "review")) \
            and name.endswith(".json"):
        return True
    if name == "manifest.json":
        return any(hint in parent for hint in RUN_DIR_HINTS)
    return False


def scan_prior_sources(skip: Path):
    """Return used source units from actual prior runs, not pools/catalogs."""
    used = {key: set() for key in DATASETS}
    files = []

    def add_text(text: str, hint: str = "") -> None:
        for group, stem in re.findall(
                r"GenImage_q95/([A-Za-z0-9]+)/([^/\"'\s,|]+?)\.jpg", text):
            used["GenImage"].add(f"{group}/{stem}")
        for stem in re.findall(r"Real_q95/([^/\"'\s,|]+?)\.jpg", text):
            used["GenImage"].add(f"Real/{stem}")
        for group, stem in re.findall(
                r"genimage__([A-Za-z0-9]+)__([^/\"'\s,|]+?)__q95", text):
            used["GenImage"].add(f"{group}/{stem}")
        for group, stem in re.findall(
                r"\b(ADM|BigGAN|Glide|Midjourney|SD14|SD15|VQDM|Wukong|Real)/"
                r"([A-Za-z0-9_.-]+?)(?:\.(?:jpg|jpeg|png))?\b", text):
            used["GenImage"].add(f"{group}/{stem}")

        for group, stem in re.findall(
                r"jpeg_q95/(?:Fake|Real)/([^/\"'\s,|]+)/"
                r"([^/\"'\s,|]+?)\.jpg", text):
            used["MNW"].add(f"{group}/{stem}")
        for group, stem in re.findall(
                r"mnw__(?:Fake|Real)__([^/\"'\s,|]+?)__"
                r"([^/\"'\s,|]+?)__q95", text):
            used["MNW"].add(f"{group}/{stem}")
        for group, stem in re.findall(
                r"\b(Adobe_Firefly_v4|ByteDance_Seedream_v4|Google_Imagen4|"
                r"Midjourney_v7|DIV2K_valid_HR)/([A-Za-z0-9_.-]+?)"
                r"(?:\.(?:jpg|jpeg|png))?\b", text):
            used["MNW"].add(f"{group}/{stem}")

        low = text.lower()
        if "autosplice" in low or hint.lower() in ("autosplice", "autosplice_q95"):
            for base in re.findall(r"autosplice__(\d{5})", text):
                used["AutoSplice"].add(base)
            for base in re.findall(
                    r"AutoSplice_q95/(?:Authentic|Forged_JPEG100)/(\d{5})", text):
                used["AutoSplice"].add(base)
            for base in re.findall(r"AutoSplice/Mask/(\d{5})", text):
                used["AutoSplice"].add(base)
            for base in re.findall(r"\b(\d{5})_\d+\.jpg\b", text):
                used["AutoSplice"].add(base)
            for base in re.findall(r"\b(\d{5})\b", text):
                used["AutoSplice"].add(base)

        for stem in re.findall(
                r"\b((?:canon|kodak|nikon)[A-Za-z0-9_]*?_sub_\d+)\b", text):
            used["Columbia"].add(stem)
        for pair in re.findall(r"(eb_gen_\d+_[a-z0-9_]+)", text):
            for suffix in ("__original", "__edited", "__mask"):
                if pair.endswith(suffix):
                    pair = pair[:-len(suffix)]
            used["EditBench"].add(pair)

    def walk(obj, hint: str = "") -> None:
        if isinstance(obj, dict):
            nested_hint = str(obj.get("dataset") or obj.get("family") or hint or "")
            values = [value for key, value in obj.items()
                      if key in KEYS and isinstance(value, str)]
            if values:
                add_text(" | ".join(values), nested_hint)
            for value in obj.values():
                walk(value, nested_hint)
        elif isinstance(obj, list):
            for value in obj:
                walk(value, hint)

    for root in worktree_roots():
        base = root / "sft_data"
        if not base.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [name for name in dirnames
                           if name not in ("traces", "__pycache__", ".git")]
            current = Path(dirpath)
            if current == skip or skip in current.parents:
                continue
            for name in filenames:
                path = current / name
                if not wanted_run_file(path):
                    continue
                try:
                    if path.stat().st_size > 20 * 1024 * 1024:
                        continue
                except OSError:
                    continue
                files.append(str(path))
                suffix = path.suffix.lower()
                try:
                    if suffix == ".csv":
                        with path.open(newline="", encoding="utf-8",
                                       errors="ignore") as handle:
                            for row in csv.DictReader(handle):
                                add_text(" | ".join(
                                    str(value) for value in row.values() if value))
                    elif suffix == ".json":
                        walk(load(path))
                    elif suffix == ".jsonl":
                        for line in path.read_text(
                                encoding="utf-8", errors="ignore").splitlines():
                            if line.strip():
                                try:
                                    walk(json.loads(line))
                                except json.JSONDecodeError:
                                    pass
                except Exception:  # noqa: BLE001
                    continue

    # Keep only units that exist in the shipped source catalogs.  The raw
    # scan can pick up unrelated five-digit numbers or extension variants.
    gen_split = load(ROOT / "dataset/GenImage_q95/split_manifest.json")["sources"]
    used["GenImage"] = {unit for unit in used["GenImage"] if unit in gen_split}
    mnw_manifest = load(ROOT / "dataset/mnw_div2k/manifest.json")["samples"]
    mnw_units = {"/".join(str(Path(item["path"]).with_suffix("")).split("/")[1:])
                 for item in mnw_manifest}
    used["MNW"] = {unit for unit in used["MNW"] if unit in mnw_units}
    asp_split = load(
        ROOT / "dataset/AutoSplice_q95/split_manifest.json")["sources"]
    used["AutoSplice"] = {unit for unit in used["AutoSplice"] if unit in asp_split}
    col_units = {path.stem for path in
                 (ROOT / "dataset/Columbia/raw/4cam_splc").glob("*.tif")}
    col_units |= {path.stem for path in
                  (ROOT / "dataset/Columbia/raw/4cam_auth").glob("*.tif")}
    used["Columbia"] = {unit for unit in used["Columbia"] if unit in col_units}
    eb_units = {item["sample_id"] for item in load(
        ROOT / "sft_data/editbench_generated_20261130/manifest.json")["samples"]}
    used["EditBench"] = {unit for unit in used["EditBench"] if unit in eb_units}
    return used, files


def choose_tiers(items, key, low_n=7, mid_n=6, high_n=7):
    """Pick low/mid/high mask-area cases, deterministic within ties."""
    ordered = sorted(items, key=lambda item: (key(item), str(item["source_id"])))
    if len(ordered) < low_n + mid_n + high_n:
        raise SystemExit(f"need {low_n + mid_n + high_n} tier candidates, "
                         f"got {len(ordered)}")
    low = ordered[:low_n]
    high = ordered[-high_n:]
    chosen_ids = {id(item) for item in low + high}
    middle_pool = [item for item in ordered
                   if id(item) not in chosen_ids]
    median = float(np.median([key(item) for item in ordered]))
    middle_pool.sort(key=lambda item: (abs(key(item) - median),
                                       str(item["source_id"])))
    mid = middle_pool[:mid_n]
    return [{**item, "tier": "subtle"} for item in low] + \
           [{**item, "tier": "mid"} for item in mid] + \
           [{**item, "tier": "obvious"} for item in high]


def round_robin_batches(items, per_batch=5):
    """Deal a sorted list across four batches; keeps generator order spread."""
    batches = [[] for _ in range(4)]
    for index, item in enumerate(items):
        batches[index % 4].append(item)
    if any(len(batch) != per_batch for batch in batches):
        raise SystemExit(f"bad round-robin split: {[len(b) for b in batches]}")
    return batches


def assign_batches(items, per_batch=5, capacity=5):
    """Balance items across four batches, avoiding tier skew."""
    batches = [[] for _ in range(4)]
    # Rarest tier first, then most constrained.
    counts = Counter(item["tier"] for item in items)
    ordered = sorted(items, key=lambda item: (
        counts[item["tier"]], TIERS.index(item["tier"]),
        str(item["source_id"])))
    for item in ordered:
        choices = [index for index, batch in enumerate(batches)
                   if len(batch) < capacity]
        choices.sort(key=lambda index: (
            sum(1 for other in batches[index]
                if other["tier"] == item["tier"]),
            len(batches[index]), index))
        batches[choices[0]].append(item)
    if any(len(batch) != per_batch for batch in batches):
        raise SystemExit(f"bad batch split: {[len(b) for b in batches]}")
    return batches


def genimage_samples(used, rng):
    split = load(ROOT / "dataset/GenImage_q95/split_manifest.json")["sources"]
    fresh = [unit for unit, part in split.items()
             if part == "test" and unit not in used["GenImage"]]
    reals = sorted(unit for unit in fresh if unit.startswith("Real/"))
    by_group = defaultdict(list)
    for unit in fresh:
        if not unit.startswith("Real/"):
            by_group[unit.split("/", 1)[0]].append(unit)
    if len(reals) < 20:
        raise SystemExit(f"GenImage fresh Real {len(reals)} < 20")
    rng.shuffle(reals)
    reals = sorted(reals[:20])
    groups = sorted(by_group)
    if len(groups) != 8:
        raise SystemExit(f"unexpected GenImage generators: {groups}")
    rng.shuffle(groups)
    quota = {group: 2 for group in groups}
    for group in groups[:4]:
        quota[group] += 1
    fakes = []
    for group in groups:
        pool = sorted(by_group[group])
        rng.shuffle(pool)
        fakes.extend(pool[:quota[group]])
    if len(fakes) != 20:
        raise SystemExit(f"GenImage fake pick {len(fakes)} != 20")
    # Spread fake generators across batches.
    fakes.sort(key=lambda unit: (unit.split("/", 1)[0], unit))
    fake_batches = round_robin_batches(
        [{"source_id": unit} for unit in fakes])
    real_batches = round_robin_batches(
        [{"source_id": unit} for unit in reals])
    samples = []
    for index in range(4):
        batch = index + 1
        for item in fake_batches[index]:
            unit = item["source_id"]
            samples.append({
                "sample_id": f"genimage__{unit.replace('/', '__')}__q95",
                "dataset": "GenImage", "group": unit.split("/", 1)[0],
                "class": "generated", "variant": None, "pair_id": None,
                "source_id": unit, "label": "Fake",
                "whole_image_generation": "AI-generated",
                "local_manipulation": "Not tampered",
                "path": rel(ROOT / "dataset/GenImage_q95" / f"{unit}.jpg"),
                "mask_path": None, "mask_fraction": None,
                "note": "GenImage official q95 test partition; fresh source",
                "batch": batch,
            })
        for item in real_batches[index]:
            unit = item["source_id"]
            samples.append({
                "sample_id": f"genimage__{unit.replace('/', '__')}__q95",
                "dataset": "GenImage", "group": "Real",
                "class": "authentic", "variant": None, "pair_id": None,
                "source_id": unit, "label": "Real",
                "whole_image_generation": "Real",
                "local_manipulation": "Not tampered",
                "path": rel(ROOT / "dataset/Real_q95" /
                            f"{unit.split('/', 1)[1]}.jpg"),
                "mask_path": None, "mask_fraction": None,
                "note": "GenImage shared Real q95 test pool; fresh source",
                "batch": batch,
            })
    return samples


def mnw_samples(used, rng):
    manifest = load(ROOT / "dataset/mnw_div2k/manifest.json")["samples"]
    fake_pool = defaultdict(list)
    real_pool = []
    q95_root = ROOT / "dataset/mnw_div2k/inputs/jpeg_q95"
    for item in manifest:
        raw_unit = str(Path(item["path"]).with_suffix(""))
        unit = "/".join(raw_unit.split("/")[1:])
        if unit in used["MNW"]:
            continue
        if item["group"] == "DIV2K_valid_HR":
            stem = str(Path(item["path"]).stem)
            raw = ROOT / "dataset/mnw_div2k/Real/DIV2K_valid_HR" / f"{stem}.png"
            if raw.exists():
                real_pool.append({"unit": unit, "raw": raw, "stem": stem})
            continue
        q95_path = q95_root / item["path"]
        raw_path = ROOT / "dataset/mnw_div2k" / item["path"]
        if q95_path.exists():
            fake_pool[item["group"]].append(
                {"unit": unit, "q95": q95_path, "raw": None})
        elif raw_path.exists():
            fake_pool[item["group"]].append(
                {"unit": unit, "q95": None, "raw": raw_path})
    for group in sorted(fake_pool):
        rng.shuffle(fake_pool[group])
    if any(len(fake_pool[group]) < 5 for group in fake_pool):
        raise SystemExit(f"MNW fake fresh insufficient: "
                         f"{ {g: len(v) for g, v in fake_pool.items()} }")
    if len(real_pool) < 20:
        raise SystemExit(f"MNW fresh raw Real {len(real_pool)} < 20")
    rng.shuffle(real_pool)
    reals = real_pool[:20]
    fakes = []
    for group in sorted(fake_pool):
        fakes.extend(fake_pool[group][:5])
    fake_batches = round_robin_batches(
        [{"source_id": item["unit"]} for item in fakes])
    real_batches = round_robin_batches(
        [{"source_id": item["unit"]} for item in reals])
    out_q95 = OUT / "inputs/mnw_q95/Real/DIV2K_valid_HR"
    samples = []
    for index in range(4):
        batch = index + 1
        for item in fake_batches[index]:
            unit = item["source_id"]
            entry = next(value for value in fakes if value["unit"] == unit)
            if entry["q95"] is not None:
                fake_path = entry["q95"]
            else:
                fake_path = OUT / "inputs/mnw_q95" / entry["raw"].relative_to(
                    ROOT / "dataset/mnw_div2k")
                q95(entry["raw"], fake_path)
            samples.append({
                "sample_id": f"mnw__{unit.replace('/', '__')}__q95",
                "dataset": "MNW", "group": unit.split("/", 1)[0],
                "class": "generated", "variant": None, "pair_id": None,
                "source_id": unit, "label": "Fake",
                "whole_image_generation": "AI-generated",
                "local_manipulation": "Not tampered",
                "path": rel(fake_path),
                "mask_path": None, "mask_fraction": None,
                "note": "MNW external evaluation pool; fresh source "
                        "(q95 from raw when needed)",
                "batch": batch,
            })
        for item in real_batches[index]:
            entry = next(value for value in reals
                         if value["unit"] == item["source_id"])
            dst = out_q95 / f"{entry['stem']}.jpg"
            q95(entry["raw"], dst)
            samples.append({
                "sample_id": f"mnw__{entry['unit'].replace('/', '__')}__q95",
                "dataset": "MNW", "group": "DIV2K_valid_HR",
                "class": "authentic", "variant": None, "pair_id": None,
                "source_id": entry["unit"], "label": "Real",
                "whole_image_generation": "Real",
                "local_manipulation": "Not tampered",
                "path": rel(dst),
                "mask_path": None, "mask_fraction": None,
                "note": "MNW DIV2K Real raw PNG converted to q95; fresh source",
                "batch": batch,
            })
    return samples


def autosplice_samples(used, rng):
    split = load(ROOT / "dataset/AutoSplice_q95/split_manifest.json")["sources"]
    candidates = []
    for base, part in split.items():
        if part != "test" or base in used["AutoSplice"]:
            continue
        authentic = ROOT / "dataset/AutoSplice_q95/Authentic" / f"{base}.jpg"
        mask = ROOT / "dataset/AutoSplice/Mask" / f"{base}_mask.png"
        forged = sorted((ROOT / "dataset/AutoSplice_q95/Forged_JPEG100").glob(
            f"{base}_*.jpg"))
        if not authentic.exists() or not mask.exists() or not forged:
            continue
        candidates.append({
            "source_id": base, "authentic": authentic, "forged": forged[0],
            "mask": mask, "mask_fraction": mask_fraction(mask),
        })
    chosen = choose_tiers(candidates, lambda item: item["mask_fraction"])
    batches = assign_batches(chosen, capacity=5)
    samples = []
    for index in range(4):
        batch = index + 1
        for item in batches[index]:
            pair_id = f"autosplice__{item['source_id']}"
            samples.append({
                "sample_id": f"{pair_id}__authentic", "dataset": "AutoSplice",
                "group": item["tier"], "class": "authentic",
                "variant": "authentic", "pair_id": pair_id,
                "source_id": item["source_id"], "label": "Real",
                "whole_image_generation": "Real",
                "local_manipulation": "Not tampered",
                "path": rel(item["authentic"]), "mask_path": None,
                "mask_fraction": None,
                "note": "same-source authentic for the AutoSplice pair",
                "batch": batch,
            })
            samples.append({
                "sample_id": f"{pair_id}__edited", "dataset": "AutoSplice",
                "group": item["tier"], "class": "edited",
                "variant": "edited", "pair_id": pair_id,
                "source_id": item["source_id"], "label": "Fake",
                "whole_image_generation": "Real",
                "local_manipulation": "Tampered",
                "path": rel(item["forged"]), "mask_path": rel(item["mask"]),
                "mask_fraction": item["mask_fraction"],
                "note": "AutoSplice official test base; forged JPEG100 q95",
                "batch": batch,
            })
    return samples


def columbia_samples(used, rng):
    raw_splc = ROOT / "dataset/Columbia/raw/4cam_splc"
    raw_auth = ROOT / "dataset/Columbia/raw/4cam_auth"
    candidates = []
    for raw in sorted(raw_splc.glob("*.tif")):
        stem = raw.stem
        if stem in used["Columbia"]:
            continue
        edgemask = raw_splc / "edgemask" / f"{stem}_edgemask.jpg"
        if not edgemask.exists():
            continue
        arr = np.asarray(Image.open(edgemask).convert("RGB")).astype(int)
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
        green = (g > 140) & (g > r + 60) & (g > b + 60)
        candidates.append({
            "source_id": stem, "raw": raw, "edgemask": edgemask,
            "mask_fraction": round(float(green.mean()), 6),
        })
    chosen = choose_tiers(candidates, lambda item: item["mask_fraction"])
    auths = [{"source_id": path.stem, "raw": path, "tier": "mid"}
             for path in sorted(raw_auth.glob("*.tif"))
             if path.stem not in used["Columbia"]]
    if len(auths) < 20:
        raise SystemExit(f"Columbia fresh authentic {len(auths)} < 20")
    # Balance authentic camera prefixes against the edited prefixes.
    prefix_order = Counter(item["source_id"].split("_", 1)[0] for item in chosen)
    auths.sort(key=lambda item: (
        prefix_order.get(item["source_id"].split("_", 1)[0], 0),
        item["source_id"]))
    auths = auths[:20]
    edited_batches = assign_batches(chosen, capacity=5)
    auth_batches = round_robin_batches(auths)
    q95_dir = OUT / "inputs/columbia_q95"
    mask_dir = OUT / "inputs/columbia_masks"
    samples = []
    for index in range(4):
        batch = index + 1
        for item, auth in zip(edited_batches[index], auth_batches[index]):
            stem = item["source_id"]
            pair_id = f"columbia__{stem}"
            q_spliced = q95_dir / f"{stem}__spliced.jpg"
            q95(item["raw"], q_spliced)
            mask = mask_dir / f"{stem}__camera2.png"
            fraction = camera2_mask(item["edgemask"], mask)
            samples.append({
                "sample_id": f"{pair_id}__edited", "dataset": "Columbia",
                "group": item["tier"], "class": "edited", "variant": "edited",
                "pair_id": pair_id, "source_id": stem,
                "label": "Fake", "whole_image_generation": "Real",
                "local_manipulation": "Tampered",
                "path": rel(q_spliced), "mask_path": rel(mask),
                "mask_fraction": fraction,
                "note": "Columbia Uncompressed spliced; camera2 mask; q95",
                "batch": batch,
            })
            auth_stem = auth["source_id"]
            q_auth = q95_dir / f"{auth_stem}__authentic.jpg"
            q95(auth["raw"], q_auth)
            samples.append({
                "sample_id": f"{pair_id}__authentic", "dataset": "Columbia",
                "group": "authentic", "class": "authentic",
                "variant": "authentic", "pair_id": pair_id,
                "source_id": auth_stem, "label": "Real",
                "whole_image_generation": "Real",
                "local_manipulation": "Not tampered",
                "path": rel(q_auth), "mask_path": None,
                "mask_fraction": None,
                "note": "Columbia Uncompressed authentic; q95; balanced "
                        "contrast, no official same-source pairing",
                "batch": batch,
            })
    return samples


def editbench_samples(used, rng):
    manifest = load(
        ROOT / "sft_data/editbench_generated_20261130/manifest.json")["samples"]
    candidates = []
    for item in manifest:
        pair = item["sample_id"]
        if item.get("split") != "holdout" or not item.get("local_edit_verified"):
            continue
        if pair in used["EditBench"]:
            continue
        candidates.append({
            "source_id": pair,
            "original": ROOT / item["jpeg_reference_path"],
            "edited": ROOT / item["jpeg_edited_path"],
            "mask": ROOT / item["mask_path"],
            "mask_fraction": item["mask_fraction"],
        })
    chosen = choose_tiers(candidates, lambda item: item["mask_fraction"])
    batches = assign_batches(chosen, capacity=5)
    samples = []
    for index in range(4):
        batch = index + 1
        for item in batches[index]:
            pair_id = item["source_id"]
            samples.append({
                "sample_id": f"{pair_id}__original", "dataset": "EditBench",
                "group": item["tier"], "class": "generated_base",
                "variant": "original", "pair_id": pair_id,
                "source_id": pair_id, "label": "Fake",
                "whole_image_generation": "AI-generated",
                "local_manipulation": "Not tampered",
                "path": rel(item["original"]), "mask_path": None,
                "mask_fraction": None,
                "note": "generated base; overall Fake, local Not tampered",
                "batch": batch,
            })
            samples.append({
                "sample_id": f"{pair_id}__edited", "dataset": "EditBench",
                "group": item["tier"], "class": "edited", "variant": "edited",
                "pair_id": pair_id, "source_id": pair_id, "label": "Fake",
                "whole_image_generation": "AI-generated",
                "local_manipulation": "Tampered",
                "path": rel(item["edited"]), "mask_path": rel(item["mask"]),
                "mask_fraction": item["mask_fraction"],
                "note": "generated-base edit; overall Fake, local Tampered",
                "batch": batch,
            })
    return samples


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--used-json", type=Path, default=None,
                        help="reuse a prior excluded_sources.json")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.used_json:
        payload = load(args.used_json.resolve())
        used = {key: set(payload.get(key) or []) for key in DATASETS}
        files = payload.get("scan_files") or []
    else:
        used, files = scan_prior_sources(OUT)
    rng = random.Random(SEED)
    samples = []
    samples += genimage_samples(used, rng)
    samples += mnw_samples(used, rng)
    samples += autosplice_samples(used, rng)
    samples += columbia_samples(used, rng)
    samples += editbench_samples(used, rng)

    # Stable order: batch, dataset, class, tier, sample id.
    dataset_order = {name: index for index, name in enumerate(DATASETS)}
    class_order = {"generated": 0, "authentic": 0, "generated_base": 0,
                   "edited": 1}
    tier_order = {name: index for index, name in enumerate(TIERS)}
    samples.sort(key=lambda sample: (
        sample["batch"], dataset_order[sample["dataset"]],
        class_order.get(sample["class"], 0),
        tier_order.get(sample.get("group"), 9), sample["sample_id"]))
    for index, sample in enumerate(samples, 1):
        sample["order"] = index

    counts = dict(Counter(sample["dataset"] for sample in samples))
    batch_counts = dict(Counter(str(sample["batch"]) for sample in samples))
    truth_counts = {
        "real": sum(1 for sample in samples if sample["label"] == "Real"),
        "fake": sum(1 for sample in samples if sample["label"] == "Fake"),
        "whole_generated": sum(
            1 for sample in samples
            if sample["whole_image_generation"] == "AI-generated"),
        "real_base_edited": sum(
            1 for sample in samples
            if sample["whole_image_generation"] == "Real"
            and sample["local_manipulation"] == "Tampered"),
        "generated_base_edited": sum(
            1 for sample in samples
            if sample["whole_image_generation"] == "AI-generated"
            and sample["local_manipulation"] == "Tampered"),
    }
    expected = {"GenImage": 40, "MNW": 40, "AutoSplice": 40,
                "Columbia": 40, "EditBench": 40}
    if len(samples) != 200 or counts != expected \
            or batch_counts != {"1": 50, "2": 50, "3": 50, "4": 50}:
        raise SystemExit(f"bad selection: n={len(samples)} counts={counts} "
                         f"batches={batch_counts}")
    if truth_counts != {"real": 80, "fake": 120, "whole_generated": 80,
                        "real_base_edited": 40,
                        "generated_base_edited": 20}:
        raise SystemExit(f"bad truth counts: {truth_counts}")
    for sample in samples:
        if not (ROOT / sample["path"]).exists():
            raise SystemExit(f"missing selected file: {sample['path']}")
        if sample["mask_path"] and not (ROOT / sample["mask_path"]).exists():
            raise SystemExit(f"missing selected mask: {sample['mask_path']}")

    # Keep the derived-input directory exactly in sync with the manifest so a
    # rebuild after a seed change cannot leave stale q95 files behind.
    referenced = {(ROOT / sample["path"]).resolve() for sample in samples}
    referenced |= {(ROOT / sample["mask_path"]).resolve()
                   for sample in samples if sample["mask_path"]}
    inputs = OUT / "inputs"
    if inputs.exists():
        for path in inputs.rglob("*"):
            if path.is_file() and path.resolve() not in referenced:
                path.unlink()
        for path in sorted(inputs.rglob("*"), reverse=True):
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()

    excluded = {key: sorted(value) for key, value in used.items()}
    payload = {
        "schema": "five_dataset_200/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "seed": SEED,
        "purpose": "pre-delivery/pre-SFT five-dataset baseline; locked images",
        "batch_rule": "four batches of 50; each batch has 10 per dataset "
                      "(GenImage 5 fake + 5 Real, MNW 5 fake + 5 Real, "
                      "AutoSplice 5 authentic + 5 edited, Columbia 5 authentic "
                      "+ 5 edited, EditBench 5 original + 5 edited)",
        "rules": {
            "GenImage": "official q95 test split; 20 generated across all 8 "
                        "generators + 20 Real; fresh source units",
            "MNW": "20 generated (5 per generator) + 20 DIV2K Real; fresh "
                   "source units; raw PNG Real converted to q95",
            "AutoSplice": "20 official test bases, authentic + one forged "
                          "each; 7 subtle / 6 mid / 7 obvious mask tiers; "
                          "same-source pairs",
            "Columbia": "20 spliced + 20 authentic; fresh raw stems; "
                        "7 subtle / 6 mid / 7 obvious camera2-mask tiers; "
                        "no official same-source pairing",
            "EditBench": "20 verified holdout generated-base/edited pairs; "
                         "7 subtle / 6 mid / 7 obvious mask tiers; both "
                         "variants overall Fake",
        },
        "exclusion": {
            "rule": "source-unit exclusion from prior run records, selected "
                    "sample manifests, training manifests and review "
                    "dispositions; catalog/split files ignored",
            "counts": {key: len(value) for key, value in excluded.items()},
            "scan_files": files,
        },
        "counts": counts,
        "batch_counts": batch_counts,
        "truth_counts": truth_counts,
        "samples": samples,
    }
    (OUT / "samples_200.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "excluded_sources.json").write_text(
        json.dumps(excluded, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    lines = ["# Five-dataset 200 selection", "",
             f"Created: {payload['created_at']}", f"Seed: {SEED}", "",
             "## Counts", "", "| dataset | n |", "|---|---:|"]
    for key in DATASETS:
        lines.append(f"| {key} | {counts[key]} |")
    lines += ["", "## Truth composition", "",
              "| class | n |", "|---|---:|",
              f"| Real (overall) | {truth_counts['real']} |",
              f"| Fake (overall) | {truth_counts['fake']} |",
              f"| whole-image generated | {truth_counts['whole_generated']} |",
              f"| real-base edited | {truth_counts['real_base_edited']} |",
              f"| generated-base edited | {truth_counts['generated_base_edited']} |",
              "", "## Prior sources excluded", "",
              "| dataset | excluded source units |", "|---|---:|"]
    for key in DATASETS:
        lines.append(f"| {key} | {len(excluded[key])} |")
    lines += ["", "## Batch composition", "",
              "| batch | GenImage | MNW | AutoSplice | Columbia | EditBench | total |",
              "|---:|---:|---:|---:|---:|---:|---:|"]
    for batch in (1, 2, 3, 4):
        row = [sample for sample in samples if sample["batch"] == batch]
        lines.append(f"| {batch} | " + " | ".join(
            str(sum(1 for sample in row if sample["dataset"] == key))
            for key in DATASETS) + f" | {len(row)} |")
    lines += ["", "## Samples", "",
              "| batch | dataset | class | tier/group | sample | truth whole/local/overall |",
              "|---:|---|---|---|---|---|"]
    for sample in samples:
        lines.append(
            f"| {sample['batch']} | {sample['dataset']} | {sample['class']} | "
            f"{sample.get('group')} | `{sample['sample_id']}` | "
            f"{sample['whole_image_generation']}/"
            f"{sample['local_manipulation']}/{sample['label']} |")
    lines += ["", "Masks and truth are offline only. GenImage/MNW Real are "
              "whole-image Real; AutoSplice/Columbia edited are real-base "
              "Tampered; EditBench original/edited are both overall Fake and "
              "differ only in local truth.", ""]
    (OUT / "selection.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "counts": counts,
                      "batch_counts": batch_counts,
                      "truth_counts": truth_counts,
                      "excluded": {key: len(value)
                                   for key, value in excluded.items()},
                      "scan_files": len(files)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
