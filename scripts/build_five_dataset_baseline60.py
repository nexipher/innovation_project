#!/usr/bin/env python3
"""Build the 60-image five-dataset fast/deep baseline.

Selection rules:
- GenImage: official q95 test partition; six fake generators (one each) and
  six shared Real images, label-balanced.
- MNW: six fake images across the four generators and six DIV2K Real images.
- AutoSplice: six base sources from the official test partition, each with
  authentic + forged q95; two large-mask, two median-mask and two small-mask.
- Columbia: six spliced raw sources (two large/two median/two small camera2
  masks) and six authentic raw sources; no official same-source pairing is
  claimed, so pairing is only a balanced edit/authentic contrast.
- EditBench: six generated-base/edited pairs from the 100-pair holdout, two
  large-mask, two median-mask and two small-mask; both variants are overall
  Fake and the comparison is the local label.

All prior sample manifests under the known experiment worktrees are scanned
for source IDs; the selected sources are excluded from that union.  Masks and
pair IDs stay offline.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data/five_dataset_baseline60_20261206"
SEED = 20261206
DEFAULT_EXPERIMENT_ROOTS = [
    "/root/autodl-tmp/innovation_project",
    "/root/autodl-tmp/innovation_project_fast_evidence",
    "/root/autodl-tmp/innovation_project_deep_hint",
    "/root/autodl-tmp/innovation_project_b7",
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan_prior_sources(roots):
    used = {key: set() for key in
            ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")}
    files = []
    for root in roots:
        base = Path(root)
        if not base.exists():
            continue
        files.extend(sorted(base.glob("sft_data/**/samples*.json")))
        files.extend(sorted(base.glob("sft_data/**/records.json")))
        for name in (
                "sft_data/dual_mode20_20261130/manifest.json",
                "sft_data/columbia_uncompressed_20261201/manifest.json",
                "sft_data/columbia_b7_20261202/manifest.json",
                "sft_data/editbench_dev20_20261201/manifest.json"):
            candidate = base / name
            if candidate.exists():
                files.append(candidate)
    for path in files:
        try:
            payload = load(path)
        except Exception:  # noqa: BLE001
            continue
        samples = payload.get("samples") if isinstance(payload, dict) else payload
        if not isinstance(samples, list):
            continue
        for sample in samples:
            if not isinstance(sample, dict):
                continue
            dataset = str(sample.get("dataset") or "")
            text = " ".join(str(sample.get(key) or "") for key in (
                "dataset", "sample_id", "source_id", "pair_id", "path",
                "mask_path"))
            if "GenImage" in text:
                for group, stem in re.findall(
                        r"GenImage_q95/([A-Za-z0-9]+)/([^/\" ]+)\.jpg", text):
                    used["GenImage"].add(f"{group}/{stem}")
                for stem in re.findall(
                        r"Real_q95/([^/\" ]+)\.jpg", text):
                    used["GenImage"].add(f"Real/{stem}")
            if dataset == "MNW" or "mnw" in text.lower():
                for group, stem in re.findall(
                        r"jpeg_q95/(?:Fake|Real)/([^/\" ]+)/([^/\" ]+)\.jpg",
                        text):
                    used["MNW"].add(f"{group}/{stem}")
            if dataset == "AutoSplice" or "AutoSplice" in text:
                for base in re.findall(r"(?:AutoSplice[^0-9]{0,20}|as__|autosplice__)?(\d{5})",
                                       text):
                    used["AutoSplice"].add(base)
            if dataset == "Columbia" or "columbia" in text.lower():
                for stem in re.findall(
                        r"((?:canon|kodak|nikon)[A-Za-z0-9_]*?_sub_\d+)", text):
                    used["Columbia"].add(stem)
            if dataset == "EditBench" or "editbench" in text.lower():
                for pair in re.findall(r"(eb_gen_\d+_[a-z0-9_]+)", text):
                    for suffix in ("__original", "__edited", "__mask"):
                        if pair.endswith(suffix):
                            pair = pair[:-len(suffix)]
                    used["EditBench"].add(pair)
    return used, files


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


def q95(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as image:
        image.convert("RGB").save(
            dst, "JPEG", quality=95, subsampling=2,
            optimize=False, progressive=False)


def choose_tiers(items, key, rng):
    """Two large, two median and two small items, deterministic within ties."""
    ordered = sorted(items, key=lambda x: (key(x), x["source_id"]))
    if len(ordered) < 6:
        raise SystemExit(f"need six items, got {len(ordered)}")
    low = ordered[:2]
    high = ordered[-2:]
    middle_pool = ordered[2:-2]
    median = sorted(middle_pool, key=lambda x: abs(key(x) - (
        key(ordered[2]) + key(ordered[-3])) / 2))
    mid = median[:2]
    chosen = []
    for tier, group in (("subtle", low), ("mid", mid), ("obvious", high)):
        for item in group:
            chosen.append({**item, "tier": tier})
    return chosen


def build_genimage(used, rng):
    split = load(ROOT / "dataset/GenImage_q95/split_manifest.json")["sources"]
    groups = {}
    reals = []
    for source, part in split.items():
        if part != "test" or source in used["GenImage"]:
            continue
        if source.startswith("Real/"):
            reals.append(source)
        else:
            group = source.split("/", 1)[0]
            groups.setdefault(group, []).append(source)
    if len(reals) < 6:
        raise SystemExit("not enough GenImage test reals")
    generator_names = sorted(groups)
    rng.shuffle(generator_names)
    fakes = []
    for generator in generator_names:
        if len(fakes) == 6:
            break
        choices = sorted(groups[generator])
        rng.shuffle(choices)
        fakes.append(choices[0])
    reals = sorted(reals)
    rng.shuffle(reals)
    reals = reals[:6]
    samples = []
    for index, source in enumerate(fakes):
        samples.append({
            "sample_id": f"genimage__{source.replace('/', '__')}__q95",
            "dataset": "GenImage",
            "group": source.split("/", 1)[0],
            "class": "generated",
            "variant": None,
            "pair_id": None,
            "source_id": source,
            "label": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Not tampered",
            "path": rel(ROOT / "dataset/GenImage_q95" / f"{source}.jpg"),
            "mask_path": None,
            "mask_fraction": None,
            "note": "GenImage official q95 test partition",
            "batch": 1 if index % 2 == 0 else 2,
        })
    for index, source in enumerate(reals):
        samples.append({
            "sample_id": f"genimage__{source.replace('/', '__')}__q95",
            "dataset": "GenImage",
            "group": "Real",
            "class": "authentic",
            "variant": None,
            "pair_id": None,
            "source_id": source,
            "label": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "path": rel(ROOT / "dataset/Real_q95" / f"{source.split('/', 1)[1]}.jpg"),
            "mask_path": None,
            "mask_fraction": None,
            "note": "GenImage shared Real q95 test pool",
            "batch": 1 if index % 2 == 0 else 2,
        })
    return samples


def build_mnw(used, rng):
    manifest = load(ROOT / "dataset/mnw_div2k/manifest.json")["samples"]
    groups = {}
    reals = []
    for item in manifest:
        path = str(Path(item["path"]).with_suffix(".jpg"))
        key = path.rsplit(".", 1)[0]
        if key in used["MNW"]:
            continue
        if not (ROOT / "dataset/mnw_div2k/inputs/jpeg_q95" / path).exists():
            continue
        group = item["group"]
        entry = {"source_id": key, "path": path, "group": group}
        if group == "DIV2K_valid_HR":
            reals.append(entry)
        else:
            groups.setdefault(group, []).append(entry)
    for values in groups.values():
        rng.shuffle(values)
    rng.shuffle(reals)
    fake_counts = {group: 2 for group in sorted(groups)}
    for group in sorted(groups)[2:]:
        fake_counts[group] = 1
    fakes = []
    for group, count in fake_counts.items():
        fakes.extend(groups[group][:count])
    fakes = fakes[:6]
    reals = reals[:6]
    if len(fakes) < 6 or len(reals) < 6:
        raise SystemExit(f"not enough MNW: fake={len(fakes)} real={len(reals)}")
    samples = []
    for index, entry in enumerate(fakes):
        samples.append({
            "sample_id": f"mnw__{entry['source_id'].replace('/', '__')}__q95",
            "dataset": "MNW",
            "group": entry["group"],
            "class": "generated",
            "variant": None,
            "pair_id": None,
            "source_id": entry["source_id"],
            "label": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Not tampered",
            "path": rel(ROOT / "dataset/mnw_div2k/inputs/jpeg_q95" / entry["path"]),
            "mask_path": None,
            "mask_fraction": None,
            "note": "MNW external evaluation pool",
            "batch": 1 if index % 2 == 0 else 2,
        })
    for index, entry in enumerate(reals):
        samples.append({
            "sample_id": f"mnw__{entry['source_id'].replace('/', '__')}__q95",
            "dataset": "MNW",
            "group": "Real",
            "class": "authentic",
            "variant": None,
            "pair_id": None,
            "source_id": entry["source_id"],
            "label": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "path": rel(ROOT / "dataset/mnw_div2k/inputs/jpeg_q95" / entry["path"]),
            "mask_path": None,
            "mask_fraction": None,
            "note": "MNW DIV2K Real pool",
            "batch": 1 if index % 2 == 0 else 2,
        })
    return samples


def build_autosplice(used, rng):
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
            "source_id": base,
            "authentic": authentic,
            "forged": forged[0],
            "mask": mask,
            "mask_fraction": mask_fraction(mask),
        })
    chosen = choose_tiers(candidates, lambda x: x["mask_fraction"], rng)
    samples = []
    for index, item in enumerate(chosen):
        pair_id = f"autosplice__{item['source_id']}"
        samples.append({
            "sample_id": f"{pair_id}__authentic",
            "dataset": "AutoSplice",
            "group": item["tier"],
            "class": "authentic",
            "variant": "authentic",
            "pair_id": pair_id,
            "source_id": item["source_id"],
            "label": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "path": rel(item["authentic"]),
            "mask_path": None,
            "mask_fraction": None,
            "note": "same-source authentic for the AutoSplice pair",
            "batch": 1 if index % 2 == 0 else 2,
        })
        samples.append({
            "sample_id": f"{pair_id}__edited",
            "dataset": "AutoSplice",
            "group": item["tier"],
            "class": "edited",
            "variant": "edited",
            "pair_id": pair_id,
            "source_id": item["source_id"],
            "label": "Fake",
            "whole_image_generation": "Real",
            "local_manipulation": "Tampered",
            "path": rel(item["forged"]),
            "mask_path": rel(item["mask"]),
            "mask_fraction": item["mask_fraction"],
            "note": "AutoSplice official test base; forged JPEG100 q95",
            "batch": 1 if index % 2 == 0 else 2,
        })
    return samples


def build_columbia(used, rng):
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
            "source_id": stem,
            "raw": raw,
            "edgemask": edgemask,
            "mask_fraction": round(float(green.mean()), 6),
        })
    chosen = choose_tiers(candidates, lambda x: x["mask_fraction"], rng)
    auths = [p for p in sorted(raw_auth.glob("*.tif"))
             if p.stem not in used["Columbia"]]
    rng.shuffle(auths)
    samples = []
    q95_dir = OUT / "columbia_q95"
    mask_dir = OUT / "columbia_masks"
    for index, item in enumerate(chosen):
        stem = item["source_id"]
        prefix = stem.split("_", 1)[0]
        matched = next((p for p in auths if p.stem.startswith(prefix)), None)
        if matched is None:
            matched = auths.pop()
        else:
            auths.remove(matched)
        pair_id = f"columbia__{stem}"
        q_spliced = q95_dir / f"{stem}__spliced.jpg"
        q_auth = q95_dir / f"{matched.stem}__authentic.jpg"
        q95(item["raw"], q_spliced)
        q95(matched, q_auth)
        mask = mask_dir / f"{stem}__camera2.png"
        fraction = camera2_mask(item["edgemask"], mask)
        samples.append({
            "sample_id": f"{pair_id}__authentic",
            "dataset": "Columbia",
            "group": item["tier"],
            "class": "authentic",
            "variant": "authentic",
            "pair_id": pair_id,
            "source_id": matched.stem,
            "label": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "path": rel(q_auth),
            "mask_path": None,
            "mask_fraction": None,
            "note": "balanced authentic contrast; no official same-source pairing",
            "batch": 1 if index % 2 == 0 else 2,
        })
        samples.append({
            "sample_id": f"{pair_id}__edited",
            "dataset": "Columbia",
            "group": item["tier"],
            "class": "edited",
            "variant": "edited",
            "pair_id": pair_id,
            "source_id": stem,
            "label": "Fake",
            "whole_image_generation": "Real",
            "local_manipulation": "Tampered",
            "path": rel(q_spliced),
            "mask_path": rel(mask),
            "mask_fraction": fraction,
            "note": "Columbia Uncompressed spliced; q95 generated locally",
            "batch": 1 if index % 2 == 0 else 2,
        })
    return samples


def build_editbench(used, rng):
    manifest = load(ROOT / "sft_data/editbench_generated_20261130/manifest.json")
    dev_pairs = set()
    for path in (ROOT / "sft_data/editbench_dev20_20261201").glob("manifest.json"):
        if path.exists():
            dev = load(path)
            dev_pairs |= {s["sample_id"] for s in dev.get("samples", [])}
    candidates = []
    for item in manifest["samples"]:
        pair = item["sample_id"]
        if item.get("split") != "holdout":
            continue
        if pair in used["EditBench"] or pair in dev_pairs:
            continue
        if not item.get("local_edit_verified"):
            continue
        candidates.append({
            "source_id": pair,
            "original": ROOT / item["jpeg_reference_path"],
            "edited": ROOT / item["jpeg_edited_path"],
            "mask": ROOT / item["mask_path"],
            "mask_fraction": item["mask_fraction"],
        })
    chosen = choose_tiers(candidates, lambda x: x["mask_fraction"], rng)
    samples = []
    for index, item in enumerate(chosen):
        pair_id = item["source_id"]
        samples.append({
            "sample_id": f"{pair_id}__original",
            "dataset": "EditBench",
            "group": item["tier"],
            "class": "generated_base",
            "variant": "original",
            "pair_id": pair_id,
            "source_id": pair_id,
            "label": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Not tampered",
            "path": rel(item["original"]),
            "mask_path": None,
            "mask_fraction": None,
            "note": "generated base; overall Fake, local comparison is Not tampered",
            "batch": 1 if index % 2 == 0 else 2,
        })
        samples.append({
            "sample_id": f"{pair_id}__edited",
            "dataset": "EditBench",
            "group": item["tier"],
            "class": "edited",
            "variant": "edited",
            "pair_id": pair_id,
            "source_id": pair_id,
            "label": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Tampered",
            "path": rel(item["edited"]),
            "mask_path": rel(item["mask"]),
            "mask_fraction": item["mask_fraction"],
            "note": "generated-base edit; overall Fake, local comparison is Tampered",
            "batch": 1 if index % 2 == 0 else 2,
        })
    return samples


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-root", action="append",
                        default=None, help="extra root(s) with prior sft_data")
    args = parser.parse_args()
    roots = DEFAULT_EXPERIMENT_ROOTS + (args.experiment_root or [])
    used, files = scan_prior_sources(roots)
    rng = random.Random(SEED)
    samples = []
    samples += build_genimage(used, rng)
    samples += build_mnw(used, rng)
    samples += build_autosplice(used, rng)
    samples += build_columbia(used, rng)
    samples += build_editbench(used, rng)
    counts = {}
    for sample in samples:
        counts[sample["dataset"]] = counts.get(sample["dataset"], 0) + 1
    batch_counts = {}
    for sample in samples:
        batch_counts[str(sample["batch"])] = batch_counts.get(
            str(sample["batch"]), 0) + 1
    if len(samples) != 60 or counts != {
            "GenImage": 12, "MNW": 12, "AutoSplice": 12,
            "Columbia": 12, "EditBench": 12} or batch_counts != {"1": 30, "2": 30}:
        raise SystemExit(f"bad selection: n={len(samples)} counts={counts} "
                         f"batches={batch_counts}")
    for sample in samples:
        path = ROOT / sample["path"]
        if not path.exists():
            raise SystemExit(f"missing selected file: {sample['path']}")
        if sample["mask_path"] and not (ROOT / sample["mask_path"]).exists():
            raise SystemExit(f"missing selected mask: {sample['mask_path']}")
    OUT.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "five_dataset_baseline60/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "seed": SEED,
        "purpose": "current-mainline fast/deep cross-dataset baseline; fixed runtime",
        "batch_rule": "two batches of 30; each batch has 6 images per dataset and both modes",
        "rules": {
            "GenImage": "official q95 test split; 6 fake (distinct generators when possible) + 6 Real",
            "MNW": "6 fake across the four generators + 6 DIV2K Real",
            "AutoSplice": "6 test base sources; 2 large/2 median/2 small mask; authentic + forged",
            "Columbia": "6 spliced raw (2 large/2 median/2 small camera2 mask) + 6 authentic; no official same-source pairing",
            "EditBench": "6 verified holdout pairs; 2 large/2 median/2 small mask; original and edited are both overall Fake",
        },
        "exclusion_sources": [str(Path(p)) for p in files],
        "excluded_counts": {key: len(value) for key, value in used.items()},
        "counts": counts,
        "batch_counts": batch_counts,
        "samples": samples,
    }
    (OUT / "samples_60.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "excluded_sources.json").write_text(
        json.dumps({key: sorted(value) for key, value in used.items()},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Five-dataset baseline 60 selection", "",
             f"Created: {payload['created_at']}", f"Seed: {SEED}", "",
             "## Counts", "", "| dataset | n |", "|---|---:|"]
    for key in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        lines.append(f"| {key} | {counts[key]} |")
    lines += ["", "## Prior sources excluded", "",
              "| dataset | excluded source units |", "|---|---:|"]
    for key in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        lines.append(f"| {key} | {len(used[key])} |")
    lines += ["", "## Samples", "",
              "| batch | dataset | class | tier/group | sample | truth whole/local/overall |",
              "|---:|---|---|---|---|---|"]
    for sample in sorted(samples, key=lambda x: (
            x["batch"], ["GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"].index(
                x["dataset"]), x["sample_id"])):
        lines.append(
            f"| {sample['batch']} | {sample['dataset']} | {sample['class']} | "
            f"{sample['group']} | `{sample['sample_id']}` | "
            f"{sample['whole_image_generation']}/{sample['local_manipulation']}/"
            f"{sample['label']} |")
    lines += ["", "EditBench original/edited are both overall Fake; the local truth "
              "differs (Not tampered vs Tampered). Columbia has no official "
              "same-source pairing; the authentic image is a balanced contrast, "
              "not a pixel pair.", ""]
    (OUT / "selection.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "counts": counts,
                      "batch_counts": batch_counts,
                      "excluded": payload["excluded_counts"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
