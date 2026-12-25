#!/usr/bin/env python3
"""Verify the 980-session replay input counts and duplicate relationships."""
from __future__ import annotations

import collections
import csv
import glob
import hashlib
import json
import os
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
OUT = ROOT / "sft_data/final_validation_fixes_14199_5_20261225/analysis"
HIST_MANIFEST = ROOT / "sft_data/controller_protocol_cleanup_14199_2c_20261225/replay560_manifest.csv"
SETS = [
    ("A2", "sft_data/full_regression_14199_3_20261225/fast/A2/*/traces/*.json"),
    ("B2", "sft_data/full_regression_14199_3_20261225/deep/B2/*/traces/*.json"),
    ("A3", "sft_data/fast_evidence_adoption_14199_4_20261225/fast/A3/*/traces/*.json"),
]


def main():
    entries = []
    with open(HIST_MANIFEST, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            entries.append({
                "group": "historical_560", "arm": row["arm"],
                "mode": row["mode"], "manifest_sample_id": row["sample_id"],
                "trace_path": row["trace_path"], "source_label": row["source_label"],
            })
    for arm, pattern in SETS:
        group = "new_280" if arm in ("A2", "B2") else "A3_140"
        mode = "fast" if arm in ("A2", "A3") else "deep"
        for p in sorted(glob.glob(str(ROOT / pattern))):
            entries.append({
                "group": group, "arm": arm, "mode": mode,
                "manifest_sample_id": "", "trace_path": p,
                "source_label": "A3" if arm == "A3" else "A2/B2",
            })
    by_arm = collections.defaultdict(list)
    paths = collections.Counter()
    trace_ids = collections.Counter()
    shas = collections.Counter()
    image_raw = collections.defaultdict(set)
    image_norm = collections.defaultdict(set)
    trace_samples = collections.defaultdict(set)
    for e in entries:
        path = Path(e["trace_path"])
        trace = json.loads(path.read_text(encoding="utf-8"))
        tid = str(trace.get("id") or "")
        img = str(trace.get("image_path") or "")
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        paths[str(path)] += 1
        trace_ids[tid] += 1
        shas[sha] += 1
        image_raw[e["arm"]].add(img)
        real_img = os.path.realpath(img)
        image_norm[e["arm"]].add(real_img)
        trace_samples[e["arm"]].add(e["manifest_sample_id"] or img)
        by_arm[e["arm"]].append({
            "group": e["group"], "mode": e["mode"],
            "trace_path": str(path), "trace_id": tid,
            "image_path": img, "image_realpath": real_img,
            "trace_sha256": sha,
        })
    all_norm = set.intersection(*[set(v) for v in image_norm.values()])
    all_arms_same_norm = all(
        image_norm[arm] == image_norm["A0"] for arm in image_norm)
    norm_diffs = {
        arm: sorted(image_norm["A0"] - image_norm[arm])
        for arm in sorted(image_norm) if arm != "A0"}
    # trace IDs differ by session timestamp by design; sample/image sets repeat
    # the same 140 images across the 7 arms.
    result = {
        "schema": "replay_dataset_integrity_14199_5/1",
        "total_entries": len(entries),
        "group_counts": dict(collections.Counter(e["group"] for e in entries)),
        "arm_counts": dict(collections.Counter(e["arm"] for e in entries)),
        "mode_counts": dict(collections.Counter(e["mode"] for e in entries)),
        "unique_trace_paths": len(paths),
        "duplicate_trace_paths": {k: v for k, v in paths.items() if v > 1},
        "unique_trace_ids": len(trace_ids),
        "duplicate_trace_ids": {k: v for k, v in trace_ids.items() if v > 1},
        "unique_trace_file_sha256": len(shas),
        "duplicate_trace_file_sha256": {k: v for k, v in shas.items() if v > 1},
        "per_arm_relation": {},
        "all_arms_same_normalized_image_set": all_arms_same_norm,
        "common_normalized_image_count": len(all_norm),
        "normalized_image_diffs_vs_A0": norm_diffs,
        "notes": [
            "980 = historical 560 (A0/A1/B0/B1 x140) + §14.199.3 280 (A2/B2 x140) + §14.199.4 A3 140.",
            "Each of the 7 arms contains 140 distinct images; all 7 arms use the same 140-image set after path normalization.",
            "Trace files are distinct sessions (980 unique paths, trace IDs and SHA256 hashes); repeated images across arms are intended paired comparisons, not duplicate session rows.",
            "Historical vs new image_path strings differ for one Columbia sample only by '/root/autodl-tmp/innovation_project/../innovation_project_baseline60/...' vs '/root/autodl-tmp/innovation_project_baseline60/...'; os.path.realpath resolves the same file.",
        ],
    }
    for arm in sorted(by_arm):
        result["per_arm_relation"][arm] = {
            "rows": len(by_arm[arm]),
            "unique_trace_paths": len({x["trace_path"] for x in by_arm[arm]}),
            "unique_trace_ids": len({x["trace_id"] for x in by_arm[arm]}),
            "unique_normalized_images": len(image_norm[arm]),
            "unique_raw_image_paths": len(image_raw[arm]),
            "sample_id_repeat_note": (
                "historical manifest sample_id is dataset-level; new arms use "
                "session trace id as sample_id; image sets are the pairing key."),
        }
    (OUT / "replay_validation_14199_5_dataset_relations.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    print(json.dumps({
        "total_entries": result["total_entries"],
        "group_counts": result["group_counts"],
        "arm_counts": result["arm_counts"],
        "unique_trace_paths": result["unique_trace_paths"],
        "unique_trace_ids": result["unique_trace_ids"],
        "unique_trace_file_sha256": result["unique_trace_file_sha256"],
        "all_arms_same_normalized_image_set":
            result["all_arms_same_normalized_image_set"],
        "common_normalized_image_count":
            result["common_normalized_image_count"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
