#!/usr/bin/env python3
"""Build the §14.126 train-side candidate pool (CPU only).

The pool is selected from the dev/training side of AutoSplice and GenImage and
explicitly excludes every source used by the retained evaluation batches.  It
does not measure the experts and it does not read ground-truth masks into any
model-facing path.

Outputs (under ``--out``):
  pool_manifest.json   candidate rows with provenance and exclusion audit
  exclusion_audit.json paths/source ids that were excluded
  README.md            scope, counts and source rules
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _stable_key(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def _add_source(out: dict, source_id, path, source_path=None, **extra):
    if not source_id:
        return
    entry = out.setdefault(str(source_id), {"path": path, **extra})
    if source_path and not entry.get("source_path"):
        entry["source_path"] = source_path
    if path:
        entry.setdefault("paths", set()).add(path)


def load_eval_exclusions() -> dict:
    """Collect source ids and paths used by retained evaluation batches."""
    source_ids: dict[str, list[str]] = {}
    paths: dict[str, list[str]] = {}
    manifests = []

    # Every retained review/evaluation record under the evidence-review tree.
    review_root = ROOT / "sft_data/evidence_review60_20261210"
    for path in sorted(review_root.glob("**/records.json")):
        manifests.append(path)
        try:
            rows = _load(path)
        except (OSError, ValueError):
            continue
        if not isinstance(rows, list):
            continue
        for row in rows:
            sid = row.get("source_id")
            image = row.get("path") or row.get("image_path")
            if sid:
                source_ids.setdefault(str(sid), []).append(str(path.relative_to(ROOT)))
            if image:
                paths.setdefault(str(image), []).append(str(path.relative_to(ROOT)))

    for path in sorted(review_root.glob("**/samples.json")):
        manifests.append(path)
        try:
            payload = _load(path)
        except (OSError, ValueError):
            continue
        rows = payload.get("samples") if isinstance(payload, dict) else payload
        for row in rows or []:
            sid = row.get("source_id")
            image = row.get("path") or row.get("image_path")
            if sid:
                source_ids.setdefault(str(sid), []).append(str(path.relative_to(ROOT)))
            if image:
                paths.setdefault(str(image), []).append(str(path.relative_to(ROOT)))

    # The 200-image autonomous and fixed-dual batches.
    for name in ("sft_data/base200_20261130_autonomous/manifest.json",
                 "sft_data/base200_20261130_fixed_dual/manifest.json"):
        path = ROOT / name
        if not path.exists():
            continue
        manifests.append(path)
        payload = _load(path)
        for row in payload.get("samples") or []:
            sid = row.get("source_id")
            image = row.get("path") or row.get("image_path")
            if sid:
                source_ids.setdefault(str(sid), []).append(name)
            if image:
                paths.setdefault(str(image), []).append(name)

    # Other retained development/evaluation batches named in the plan.
    extras = [
        "sft_data/deep_eval24_20261202/records.json",
        "sft_data/five_dataset_screen40_20261201/records.json",
        "sft_data/five_dataset_screen40_20261201/deep_first_last/records.json",
        "sft_data/five_dataset_200_20261208/records.json",
    ]
    for name in extras:
        path = ROOT / name
        if not path.exists():
            continue
        manifests.append(path)
        try:
            rows = _load(path)
        except (OSError, ValueError):
            continue
        if not isinstance(rows, list):
            continue
        for row in rows:
            sid = row.get("source_id")
            image = row.get("path") or row.get("image_path")
            if sid:
                source_ids.setdefault(str(sid), []).append(name)
            if image:
                paths.setdefault(str(image), []).append(name)

    return {
        "source_ids": source_ids,
        "paths": paths,
        "manifests": [str(path.relative_to(ROOT)) for path in manifests],
    }


def _excluded(source_id: str, path: str, exclusions: dict) -> bool:
    if str(source_id) in exclusions["source_ids"]:
        return True
    if path in exclusions["paths"]:
        return True
    # Resolve the q95 path to its source form too.
    for candidate in (path, path.replace("_q95", "")):
        if candidate in exclusions["paths"]:
            return True
    return False


def _auto_entries(exclusions: dict):
    pairing = _load(ROOT / "dataset/AutoSplice_q95/pairing_manifest.json")
    split = _load(ROOT / "dataset/AutoSplice_q95/split_manifest.json")
    split_map = split.get("sources") or {}
    forged, authentic = [], []
    for source in pairing.get("sources") or []:
        sid = str(source.get("source_id"))
        if split_map.get(sid) != "dev":
            continue
        base = source.get("authentic") or {}
        q95 = base.get("q95_path")
        if q95 and not _excluded(sid, q95, exclusions):
            authentic.append({
                "sample_id": f"autosplice__{sid}__authentic__q95",
                "variant_id": f"autosplice__{sid}__authentic__q95",
                "dataset": "AutoSplice",
                "group": "AutoSplice_Authentic",
                "source_id": sid,
                "variant": "authentic",
                "path": q95,
                "source_path": base.get("path"),
                "q95_sha256": base.get("q95_sha256"),
                "width": base.get("width"),
                "height": base.get("height"),
                "mask_path": None,
                "ground_truth": "Real",
                "whole_image_generation": "Real",
                "local_manipulation": "Not tampered",
            })
        variants = source.get("forged") or []
        if not variants:
            continue
        # One variant per source; deterministic and spread over 0/1/2.
        pick = int(_stable_key("forged", sid), 16) % len(variants)
        item = variants[pick]
        fpath = item.get("q95_path")
        if not fpath or _excluded(sid, fpath, exclusions):
            continue
        mask = source.get("mask") or {}
        forged.append({
            "sample_id": f"autosplice__{sid}__{item.get('variant')}__q95",
            "variant_id": f"autosplice__{sid}__{item.get('variant')}__q95",
            "dataset": "AutoSplice",
            "group": "AutoSplice_Forged",
            "source_id": sid,
            "variant": str(item.get("variant")),
            "path": fpath,
            "source_path": item.get("source_path"),
            "q95_sha256": item.get("q95_sha256"),
            "width": item.get("width"),
            "height": item.get("height"),
            "mask_path": mask.get("path"),
            "mask_sha256": mask.get("sha256"),
            "mask_bbox": mask.get("bbox"),
            "mask_area_fraction": mask.get("area_fraction"),
            "ground_truth": "Fake",
            "whole_image_generation": "Real",
            "local_manipulation": "Tampered",
        })
    return forged, authentic


def _genimage_path(group: str, key: str) -> str:
    if group == "Real":
        return f"dataset/Real_q95/{key}.jpg"
    return f"dataset/GenImage_q95/{group}/{key}.jpg"


def _gen_entries(exclusions: dict):
    split = _load(ROOT / "dataset/GenImage_q95/split_manifest.json")
    split_map = split.get("sources") or {}
    fake, real = [], []
    for key, part in split_map.items():
        if part != "dev":
            continue
        group, stem = key.split("/", 1)
        path = _genimage_path(group, stem)
        sid = key
        if _excluded(sid, path, exclusions):
            continue
        row = {
            "sample_id": f"genimage__{group}__{stem}__q95",
            "variant_id": f"genimage__{group}__{stem}__q95",
            "dataset": "GenImage",
            "group": group,
            "source_id": sid,
            "variant": None,
            "path": path,
            "source_path": path.replace("_q95", ""),
            "q95_sha256": None,
            "mask_path": None,
            "mask_bbox": None,
            "ground_truth": "Real" if group == "Real" else "Fake",
            "whole_image_generation": "Real" if group == "Real" else "Fake",
            "local_manipulation": "Not tampered",
        }
        if group == "Real":
            real.append(row)
        else:
            fake.append(row)
    return fake, real


def _take(rows: list, n: int, salt: str) -> list:
    ordered = sorted(rows, key=lambda row: _stable_key(salt, row["sample_id"]))
    return ordered[:n]


def _take_round_robin(rows: list, n: int, salt: str) -> list:
    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(row)
    for group in groups:
        groups[group].sort(key=lambda row: _stable_key(salt, group, row["sample_id"]))
    out = []
    while len(out) < n:
        added = False
        for group in sorted(groups):
            if len(out) >= n:
                break
            if groups[group]:
                out.append(groups[group].pop(0))
                added = True
        if not added:
            break
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/sft_evidence60_20261212")
    parser.add_argument("--forged", type=int, default=50)
    parser.add_argument("--authentic", type=int, default=25)
    parser.add_argument("--gen-fake", type=int, default=25)
    parser.add_argument("--gen-real", type=int, default=15)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    exclusions = load_eval_exclusions()
    auto_forged, auto_auth = _auto_entries(exclusions)
    gen_fake, gen_real = _gen_entries(exclusions)

    forged = _take(auto_forged, args.forged, "forged")
    authentic = _take(auto_auth, args.authentic, "authentic")
    gen_fake = _take_round_robin(gen_fake, args.gen_fake, "gen-fake")
    gen_real = _take(gen_real, args.gen_real, "gen-real")

    samples = forged + authentic + gen_fake + gen_real
    if len({row["source_id"] for row in samples}) != len(samples):
        raise SystemExit("pool contains duplicate source ids")
    by_dataset = Counter(row["dataset"] for row in samples)
    payload = {
        "schema": "sft_evidence60_pool/1",
        "created_at": "2026-12-12",
        "purpose": "§14.126 training-side candidate pool; not an evaluation set",
        "source_rules": {
            "AutoSplice": "split_manifest source == dev; one variant per forged source",
            "GenImage": "split_manifest source == dev; no test/val",
            "MNW": "excluded: dev_final_split has only dev/extension/final, no independent training split",
            "deduplication": "one image per source_id; forged/authentic pairs share a source",
        },
        "exclusions": {
            "manifests_read": exclusions["manifests"],
            "source_id_count": len(exclusions["source_ids"]),
            "path_count": len(exclusions["paths"]),
        },
        "pool_counts": {
            "total": len(samples),
            "by_dataset": dict(by_dataset),
            "by_group": dict(Counter(row["group"] for row in samples)),
        },
        "samples": samples,
    }
    (out / "pool_manifest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    audit = {
        "schema": "sft_evidence60_exclusions/1",
        "created_at": "2026-12-12",
        "manifests": exclusions["manifests"],
        "source_ids": sorted(exclusions["source_ids"]),
        "paths": sorted(exclusions["paths"]),
        "pool_source_ids": [row["source_id"] for row in samples],
        "overlap_with_excluded_source_ids": sorted(
            set(row["source_id"] for row in samples)
            & set(exclusions["source_ids"])),
        "overlap_with_excluded_paths": sorted(
            set(row["path"] for row in samples) & set(exclusions["paths"])),
    }
    (out / "exclusion_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if audit["overlap_with_excluded_source_ids"]:
        raise SystemExit("pool overlaps retained evaluation source ids: "
                         f"{audit['overlap_with_excluded_source_ids'][:5]}")

    lines = [
        "# §14.126 训练候选池",
        "",
        "CPU 构建，仅选训练侧 dev；真实专家测量与轨迹构建在后续步骤。",
        "",
        "| 池 | 数量 |",
        "|---|---:|",
        f"| AutoSplice forged | {len(forged)} |",
        f"| AutoSplice authentic | {len(authentic)} |",
        f"| GenImage Fake | {len(gen_fake)} |",
        f"| GenImage Real | {len(gen_real)} |",
        f"| **合计** | **{len(samples)}** |",
        "",
        "## 隔离",
        "",
        f"- 读取评测清单 {len(exclusions['manifests'])} 份；排除源 id "
        f"{len(exclusions['source_ids'])} 个、路径 {len(exclusions['paths'])} 条。",
        "- AutoSplice 只用 `dev`，GenImage 只用 `dev`；test/val 未进入。",
        "- MNW 无独立训练划分（dev/extension/final 均属保留评测或留出），本轮为 0。",
        "- 同一 source_id 只取一张图；AutoSplice forged/authentic 不重复取同一源。",
        "",
        "真实专家测量结果和最终 60 条选择见后续 records/report；本文件不是训练集。",
    ]
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(payload["pool_counts"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
