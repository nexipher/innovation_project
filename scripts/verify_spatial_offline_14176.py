#!/usr/bin/env python3
"""§14.176 verify geometry/candidates still equal §14.175 offline replay."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import replay_spatial_relations_14175 as R  # noqa: E402
from state_machine.candidate_regions import build_candidates_with_spatial  # noqa: E402


def _norm_rel(rel):
    drop = {"trufor_evidence_id", "pim_evidence_id", "trufor_candidate",
            "pim_candidate", "thresholds"}
    return {k: v for k, v in rel.items() if k not in drop}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=(
        ROOT / "sft_data/spatial_evidence_coverage_14175_20261223/real_compare/"
        "analysis_14176/offline_calculation_check.json"))
    args = ap.parse_args()
    truth = json.loads((ROOT / "dataset/eval80_standardized/offline/truth.json")
                       .read_text(encoding="utf-8"))
    lookup = R._load_records_lookup()
    scan_path = R.OUT_DEFAULT / "all80_spatial_scan.csv"
    rows = {r["sample_id"]: r for r in csv.DictReader(
        scan_path.open(encoding="utf-8"))}
    mismatches = []
    selected_checked = 0
    rels_checked = 0
    for sample in truth:
        sid = sample["sample_id"]
        maps, h, w, _b, _c = R._load_maps(sid, lookup)
        labels = {"trufor_expert": "trufor", "pim_expert": "pim"}
        ids = {"trufor_expert": "E-t", "pim_expert": "E-p"}
        step1 = build_candidates_with_spatial(
            {"trufor_expert": maps["trufor_expert"]}, h, w,
            source_labels=labels, evidence_ids=ids)
        step2 = build_candidates_with_spatial(
            maps, h, w, source_labels=labels, evidence_ids=ids,
            previous=step1["candidates"])
        step1p = build_candidates_with_spatial(
            {"pim_expert": maps["pim_expert"]}, h, w,
            source_labels=labels, evidence_ids=ids)
        step2r = build_candidates_with_spatial(
            maps, h, w, source_labels=labels, evidence_ids=ids,
            previous=step1p["candidates"])
        expected = rows[sid]
        got = {
            "step1_n": len(step1["candidates"]),
            "step1_ids": [c["candidate_id"] for c in step1["candidates"]],
            "step2_n": len(step2["candidates"]),
            "step2_ids": [c["candidate_id"] for c in step2["candidates"]],
            "relation_types": [r["spatial_relation"]
                               for r in step2["spatial_relations"]],
            "relation_count": len(step2["spatial_relations"]),
            "reverse_order_relation_types": [
                r["spatial_relation"] for r in step2r["spatial_relations"]],
            "merge_count": sum(1 for c in step2["candidates"]
                               if "merged_from" in c),
        }
        comparisons = {
            "step1_n": str(got["step1_n"]) == expected["step1_n"],
            "step1_ids": "|".join(got["step1_ids"]) == expected["step1_ids"],
            "step2_n": str(got["step2_n"]) == expected["step2_n"],
            "step2_ids": "|".join(got["step2_ids"]) == expected["step2_ids"],
            "relation_types": "|".join(got["relation_types"]) ==
                              expected["relation_types"],
            "relation_count": str(got["relation_count"]) ==
                              expected["relation_count"],
            "reverse_order_relation_types":
                "|".join(got["reverse_order_relation_types"]) ==
                expected["reverse_order_relation_types"],
            "merge_count": str(got["merge_count"]) == expected["merge_count"],
        }
        for name, ok in comparisons.items():
            if not ok:
                mismatches.append({"sample_id": sid, "field": name,
                                   "expected": expected.get(name),
                                   "got": got.get(name)})
        case_path = R.OUT_DEFAULT / "cases" / f"{sid}.json"
        if case_path.is_file():
            old = json.loads(case_path.read_text(encoding="utf-8"))
            old_rels = (old.get("step2_trufor_then_pim") or {}).get(
                "spatial_relations") or []
            if [_norm_rel(r) for r in old_rels] != [
                    _norm_rel(r) for r in step2["spatial_relations"]]:
                mismatches.append({"sample_id": sid,
                                   "field": "selected_relation_values",
                                   "expected": "§14.175 saved case",
                                   "got": "current"})
            selected_checked += 1
            rels_checked += len(step2["spatial_relations"])
    payload = {
        "schema": "spatial_offline_reuse_check_14176/1",
        "source": str(R.OUT_DEFAULT),
        "n_samples": len(truth),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches[:20],
        "selected_cases_compared": selected_checked,
        "selected_relations_compared": rels_checked,
        "all80_candidate_geometry_unchanged": len(mismatches) == 0,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
