#!/usr/bin/env python3
"""§14.175 prepare the 16-sample A0/A1 real deep-compare inputs.

Builds a shared read-only-by-convention expert cache view by symlinking the
already measured TruFor/PIM cache entries from the §14.171 pilot50 and §14.173
standardized exp caches, merges the corresponding probe caches, and writes one
absolute-path sample manifest consumed by both A0 (main §14.174) and A1
(§14.175).  No model or expert inference is run here and no tracked file is
modified.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from replay_spatial_relations_14175 import (  # noqa: E402
    PILOT_EXP, SELECTED, STD_EXP, _load_records_lookup,
)

TRUTH_PATH = ROOT / "dataset/eval80_standardized/offline/truth.json"
DEFAULT_OUT = ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/real_compare"


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--selected", default=",".join(SELECTED))
    args = ap.parse_args()
    selected = [s.strip() for s in args.selected.split(",") if s.strip()]
    out = args.out.resolve()
    shared_cache = out / "shared" / "cache"
    for sub in ("trufor_raw", "pim_raw"):
        (shared_cache / sub).mkdir(parents=True, exist_ok=True)

    truth = {t["sample_id"]: t for t in json.loads(
        TRUTH_PATH.read_text(encoding="utf-8"))}
    lookup = _load_records_lookup()
    probe_maps = []
    for path in (
            STD_EXP / "expert_measurements/probe_cache.json",
            PILOT_EXP / "expert_measurements/probe_cache.json"):
        probe_maps.append(json.loads(path.read_text(encoding="utf-8")))

    probe_selected = {}
    manifest_rows = []
    cache_rows = []
    csv_rows = []
    for order, sid in enumerate(selected, 1):
        if sid not in truth:
            raise SystemExit(f"missing truth for {sid}")
        if sid not in lookup:
            raise SystemExit(f"missing expert records for {sid}")
        image = ROOT / "dataset/eval80_standardized/images" / f"{sid}.jpg"
        if not image.is_file():
            raise SystemExit(f"missing standardized image: {image}")
        if sid not in probe_maps[0] and sid not in probe_maps[1]:
            raise SystemExit(f"missing probe cache for {sid}")
        probe_selected[sid] = probe_maps[0].get(sid) or probe_maps[1][sid]
        # Prefer the standardized experiment cache when a sample appears in
        # both caches so A0/A1 use the exact standardized-input records.
        t_rec = lookup[sid]["B_trufor"]["trufor"]
        p_rec = lookup[sid]["C_pim"]["pim"]
        cp_entries = []
        for expert_name, rec, sub in (
                ("trufor", t_rec, "trufor_raw"),
                ("pim", p_rec, "pim_raw")):
            cache_path = Path(rec["map_cache_path"]).resolve()
            if not cache_path.is_file():
                raise SystemExit(f"missing cached map for {sid} {expert_name}: {cache_path}")
            source_dir = cache_path.parent
            key = source_dir.name
            link = shared_cache / sub / key
            if link.is_symlink() or link.exists():
                if link.resolve() != source_dir:
                    raise SystemExit(
                        f"cache key collision for {key}: {link.resolve()} vs {source_dir}")
            else:
                os.symlink(source_dir, link, target_is_directory=True)
            cp_entries.append({
                "expert": expert_name,
                "cache_key": key,
                "source_dir": str(source_dir),
                "shared_link": str(link),
                "map_file": str(link / cache_path.name),
                "exists": (link / cache_path.name).is_file(),
            })
        cache_rows.append({"sample_id": sid, "entries": cp_entries})
        manifest_rows.append({
            "sample_id": sid,
            "path": str(image),
            "batch": 1,
            "order": order,
            "label": "Unknown",
        })
        t = truth[sid]
        csv_rows.append({
            "sample_id": sid, "dataset": t.get("dataset"),
            "source_id": t.get("source_id"), "label": t.get("label"),
            "local": t.get("local"), "truth_group": t.get("group"),
            "resized": t.get("resized"), "width": t.get("width"),
            "height": t.get("height"),
            "path": str(image),
        })

    manifest_path = out / "manifests" / "samples_16.json"
    _write_json(manifest_path, {
        "schema": "spatial_evidence_real_compare_14175/1",
        "samples": manifest_rows,
    })
    probe_path = out / "shared" / "probe_cache_16.json"
    _write_json(probe_path, probe_selected)
    _write_json(out / "shared" / "shared_cache_manifest.json", {
        "schema": "spatial_evidence_shared_cache_14175/1",
        "cache_dir": str(shared_cache),
        "entries": cache_rows,
    })
    with (out / "selected_samples_metadata.csv").open(
            "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)
    missing_cache = [row["sample_id"] for row in cache_rows
                     if not all(e["exists"] for e in row["entries"])]
    print(json.dumps({
        "out": str(out),
        "n": len(selected),
        "manifest": str(manifest_path),
        "probe_cache": str(probe_path),
        "shared_cache": str(shared_cache),
        "missing_cache": missing_cache,
    }, ensure_ascii=False, indent=2))
    return 0 if not missing_cache else 1


if __name__ == "__main__":
    raise SystemExit(main())
