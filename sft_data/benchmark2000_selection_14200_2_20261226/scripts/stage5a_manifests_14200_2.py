#!/usr/bin/env python3
"""§14.200.2 Stage 5a: build candidate/reserve manifests, balanced 100x20 batches,
offline truth, preprocessing manifest, mask validation report, distribution
summary, and review status.  Model-visible inputs.json is strictly anonymized."""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import random
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_14200_2 import (ROOT, DS, EXP, OUT, WORK, SEED, CONTENT_CLASSES,
                            CONTENT_LABELS, ERA_BINS, DATASET_YEAR,
                            jload, jwrite, csv_write, sha256_bytes, sha256_file,
                            status_now)
from stage2_select_14200_2 import TARGETS, derive_reserve_targets

ERA_TARGETS = {"2000-2009": 100, "2010-2016": 300, "2017-2021": 350,
               "2022-2023": 500, "2024-2026": 750}
AREA_THRESHOLDS = {"small_lt_0.02": 0.02, "medium_0.02_to_0.15": 0.15,
                   "large_gt_0.15": None}


def area_bin(a):
    if a is None:
        return "not_applicable_weak_or_none"
    if a < 0.02:
        return "small_lt_0.02"
    if a <= 0.15:
        return "medium_0.02_to_0.15"
    return "large_gt_0.15"


def resolution_bin(w, h):
    side = max(w, h)
    if side < 512:
        return "long_side_lt_512"
    if side <= 1024:
        return "long_side_512_1024"
    if side <= 2048:
        return "long_side_1025_2048"
    return "long_side_gt_2048"


def assign_batches(formal, rng):
    # 100 batches x 20: 4 M1 + 6 M2 + 10 M3; truth patterns balanced
    # combinations A-P1/B-P1/A-P2/B-P2 each 25:
    # P1 truth totals R8 G4 T7 E1 ; P2 R8 G4 T6 E2
    # M1 R2 G2; M2 A R2 T4, B R3 T3; M3 = remainder.
    combos = [("A", "P1"), ("B", "P1"), ("A", "P2"), ("B", "P2")] * 25
    rng.shuffle(combos)
    batch_slots = []
    for bi, (m2p, tp) in enumerate(combos, start=1):
        total = ({"R": 8, "G": 4, "T": 7, "E": 1} if tp == "P1"
                 else {"R": 8, "G": 4, "T": 6, "E": 2})
        slots = collections.Counter()
        slots[("M1_whole_400", "R")] = 2
        slots[("M1_whole_400", "G")] = 2
        if m2p == "A":
            slots[("M2_local_600", "R")] = 2
            slots[("M2_local_600", "T")] = 4
        else:
            slots[("M2_local_600", "R")] = 3
            slots[("M2_local_600", "T")] = 3
        for tr in ("R", "G", "T", "E"):
            used = sum(v for (m, t), v in slots.items() if t == tr)
            rem = total[tr] - used
            if rem:
                slots[("M3_cross_1000", tr)] = rem
        assert sum(slots.values()) == 20, (bi, slots)
        for tr in ("R", "G", "T", "E"):
            assert sum(v for (m, t), v in slots.items() if t == tr) == total[tr]
        batch_slots.append(dict(slots))
    # verify module/truth global sums
    for m, t in {(m, t) for s in batch_slots for (m, t) in s}:
        tot = sum(s.get((m, t), 0) for s in batch_slots)
        # compare formal counts later
    # assign items: for each (module,truth), round-robin across datasets
    by_mt = collections.defaultdict(list)
    for it in formal:
        by_mt[(it["module"], it["truth_group"])].append(it)
    assigned = {}
    batch_items = collections.defaultdict(list)
    for key, items in by_mt.items():
        need_slots = []
        for bi, s in enumerate(batch_slots, start=1):
            need_slots.extend([bi] * s.get(key, 0))
        if len(need_slots) != len(items):
            raise RuntimeError(f"batch slot mismatch {key}: slots={len(need_slots)} items={len(items)}")
        ds_groups = collections.defaultdict(list)
        for it in items:
            ds_groups[it["dataset"]].append(it)
        for ds in ds_groups:
            rng.shuffle(ds_groups[ds])
        seq = []
        ds_names = sorted(ds_groups)
        idx = {d: 0 for d in ds_names}
        while any(idx[d] < len(ds_groups[d]) for d in ds_names):
            for d in ds_names:
                if idx[d] < len(ds_groups[d]):
                    seq.append(ds_groups[d][idx[d]])
                    idx[d] += 1
        assert len(seq) == len(need_slots)
        for it, bi in zip(seq, need_slots):
            assigned[it["sample_id"]] = bi
            batch_items[bi].append(it)
    out = []
    for bi in range(1, 101):
        arr = batch_items[bi]
        assert len(arr) == 20, (bi, len(arr))
        rng.shuffle(arr)
        counts = collections.Counter((x["module"], x["truth_group"]) for x in arr)
        for key, v in batch_slots[bi - 1].items():
            assert counts.get(key, 0) == v, (bi, key, counts, v)
        for order, it in enumerate(arr, start=1):
            rec = dict(it)
            rec["batch"] = bi
            rec["order"] = order
            out.append(rec)
    assert len(out) == 2000
    return out, batch_slots


def main() -> int:
    ext = jload(WORK / "extracted_records.json")
    iso = jload(EXP / "analysis/isolation_report.json")
    formal = ext["formal"]
    reserve = ext["reserve"]
    assert len(formal) == 2000 and len(reserve) == 200
    rng = random.Random(SEED)
    formal, batch_slots = assign_batches(formal, rng)
    rng.shuffle(reserve)
    for i, it in enumerate(reserve, start=1):
        it["reserve_order"] = i
        it["batch"] = None
        it["order"] = i
    # add batch/order to formal already in records; re-sort formal by batch/order
    formal.sort(key=lambda x: (x["batch"], x["order"]))
    # suspected near-duplicate flags from isolation report
    near = collections.defaultdict(list)
    for p in iso["within_selected_near_duplicates"]["pairs_sample"]:
        for a, b in ((p["a_sample_id"], p["b_sample_id"]), (p["b_sample_id"], p["a_sample_id"])):
            near[a].append({
                "kind": "within_selected", "other_sample_id": b,
                "other_candidate": p["b_candidate"] if a == p["a_sample_id"] else p["a_candidate"],
                "dhash": p["dhash"], "ahash": p["ahash"], "phash": p["phash"],
                "aspect_logdiff": p["aspect_logdiff"],
                "note": "Suspected visual near-duplicate; AIForge distinct XFUND form pages; requires manual review; not automatically equated to duplicate."})
    seen_hist = set()
    for r in iso["selected_vs_history_near_duplicates"]["unexpected_rows_sample"]:
        key = (r["sample_id"], r["hist_source_id"], r["hist_group"])
        if key in seen_hist:
            continue
        seen_hist.add(key)
        near[r["sample_id"]].append({
            "kind": "history", "hist_group": r["hist_group"],
            "hist_dataset": r["hist_dataset"], "hist_source_id": r["hist_source_id"],
            "hist_path": r["hist_path_or_desc"],
            "dhash": r["dhash"], "ahash": r["ahash"], "phash": r["phash"],
            "aspect_logdiff": r["aspect_logdiff"],
            "note": "Suspected visual near-duplicate by dHash/aHash threshold; pHash high (14) and different XFUND form source; manual review only."})
    # review status and pending decision rules
    review = {"formal": {}, "reserve": {}}
    for role, arr in (("formal", formal), ("reserve", reserve)):
        for it in arr:
            sid = it["sample_id"]
            reasons = []
            if sid in near:
                reasons.append("near_duplicate_suspected")
            mf = set(it.get("mask_flags", []))
            if mf & {"mask_near_full", "mask_large_gt80pct"}:
                reasons.append("mask_large_or_full_region_ge80pct")
            qf = set(it.get("quality_flags", []))
            if "very_dark" in qf:
                reasons.append("image_very_dark")
            if "very_bright" in qf and it["dataset"] != "AIForge-Doc-v2":
                reasons.append("image_very_bright_non_document")
            if (it["content_source"].startswith("auto")
                    and it["content_confidence"] < 0.30):
                reasons.append("content_class_auto_very_low_confidence")
            auto_serious = reasons[:]
            soft = sorted(set(it.get("mask_flags", []) + it.get("quality_flags", [])
                              + it.get("content_flags", [])))
            auto_status = ("needs_human" if auto_serious else
                           ("pass_with_notes" if soft else "pass"))
            rec = {
                "sample_id": sid, "role": role, "candidate_id": it["candidate_id"],
                "dataset": it["dataset"], "module": it["module"],
                "truth_group": it["truth_group"],
                "auto_check_status": auto_status,
                "auto_check_passed": len(auto_serious) == 0,
                "auto_check_serious_reasons": auto_serious,
                "auto_informational_flags": soft,
                "needs_human_decision": bool(auto_serious),
                "decision_reasons": reasons,
                "initial_human_decision": None,
                "human_reviewed": False,
                "near_duplicate_suspected": sid in near,
                "near_duplicate_matches": near.get(sid, []),
                "content_class": it["content_class"],
                "content_source": it["content_source"],
                "content_confidence": it["content_confidence"],
                "mask_kind": it["mask_kind"], "mask_quality": it["mask_quality"],
                "mask_area_ratio": (it.get("mask_qa") or {}).get("mask_area_ratio"),
                "reference_available": bool(it.get("reference_qa", {}).get("ref_available")),
            }
            review[role][sid] = rec
    jwrite(OUT / "manifests/review_status.json", {
        "schema": "review_status_14200_2/1", "created_at": status_now(),
        "rules": {
            "auto_check_separate_from_human": "auto_check_status/auto_check_passed are automatic; human decisions are stored in workbench localStorage (not prepopulated); export/import JSON/CSV records human status separately.",
            "needs_human_decision_reasons": [
                "near_duplicate_suspected", "mask_large_or_full_region_ge80pct",
                "image_very_dark", "image_very_bright_non_document",
                "content_class_auto_very_low_confidence"],
            "informational_not_pending": [
                "mask_multi_region (single/multi-region distribution)",
                "mask_very_small (small-target distribution; mostly AIForge/DocTamper text fields)",
                "very_bright AIForge white receipt/form documents",
                "mild hash proximity flagged separately as near_duplicate_suspected"],
        },
        "summary": {
            "formal": dict(collections.Counter(
                v["auto_check_status"] for v in review["formal"].values())),
            "reserve": dict(collections.Counter(
                v["auto_check_status"] for v in review["reserve"].values())),
            "formal_needs_human": sum(1 for v in review["formal"].values() if v["needs_human_decision"]),
            "reserve_needs_human": sum(1 for v in review["reserve"].values() if v["needs_human_decision"]),
            "formal_reason_counts": dict(collections.Counter(
                r for v in review["formal"].values() for r in v["decision_reasons"])),
            "reserve_reason_counts": dict(collections.Counter(
                r for v in review["reserve"].values() for r in v["decision_reasons"])),
        },
        "formal": review["formal"], "reserve": review["reserve"],
    })
    # attach review info into records
    for it in formal:
        it["_review"] = review["formal"][it["sample_id"]]
        it["near_duplicate_suspected"] = it["sample_id"] in near
        it["near_duplicate_matches"] = near.get(it["sample_id"], [])
        it["batch"] = it["batch"]; it["order"] = it["order"]
    for it in reserve:
        it["_review"] = review["reserve"][it["sample_id"]]
        it["near_duplicate_suspected"] = it["sample_id"] in near
        it["near_duplicate_matches"] = near.get(it["sample_id"], [])
    # anonymized model-visible inputs
    inputs = [{"sample_id": it["sample_id"], "image": it["image"],
               "batch": it["batch"], "order": it["order"]} for it in formal]
    jwrite(OUT / "inputs.json", inputs)
    reserve_inputs = [{"sample_id": it["sample_id"], "image": it["image"],
                       "reserve_order": it["reserve_order"]} for it in reserve]
    jwrite(OUT / "reserve/inputs.json", reserve_inputs)
    # truth.json (offline full, formal)
    def truth_rec(it, role):
        rv = it["_review"]
        loc_bbox = bool(it.get("mask_qa") and it["mask_qa"].get("bbox_iou_applicable"))
        loc_mask = bool(it.get("mask_qa") and it["mask_qa"].get("mask_iou_applicable"))
        return {
            "sample_id": it["sample_id"], "role": role,
            "candidate_id": it["candidate_id"],
            "image": it["image"], "mask": it.get("mask_rel"),
            "batch": it.get("batch"), "order": it.get("order"),
            "reserve_order": it.get("reserve_order"),
            "module": it["module"], "quota_row": it["quota_row"],
            "subquota": it["subquota"], "planned_dataset": it["planned_dataset"],
            "dataset": it["dataset"], "subsource": it["subsource"],
            "planned_truth": it["planned_truth"],
            "truth_group": it["truth_group"], "label": it["label"],
            "local": it["local"], "overall_truth": it["label"],
            "local_truth": it["local"],
            "content_class": it["content_class"],
            "content_label": CONTENT_LABELS.get(it["content_class"], it["content_class"]),
            "content_confidence": it["content_confidence"],
            "content_source": it["content_source"],
            "content_flags": it.get("content_flags", []),
            "era_year": it["era_year"], "era_bin": it["era_bin"],
            "era_basis": it.get("era_basis"),
            "generator": it.get("generator"), "edit_method": it.get("edit_method"),
            "edit_detail": it.get("edit_detail"),
            "source_id": it["source_id"], "source_key": it["source_key"],
            "base_group": it.get("base_group"), "donor_group": it.get("donor_group"),
            "history_unseen_dataset": it.get("history_unseen_dataset"),
            "substitution": it.get("substitution", False),
            "substitution_note": it.get("substitution_note", ""),
            "original_width": it["original_width"], "original_height": it["original_height"],
            "original_display_width": it["display_original_width"],
            "original_display_height": it["display_original_height"],
            "original_format": it["original_format"],
            "original_exif_orientation": it["original_exif_orientation"],
            "resized": it["resized"], "scale": it["scale"],
            "final_width": it["final_width"], "final_height": it["final_height"],
            "processing": it["processing"],
            "original_image_sha256": it["original_image_sha256"],
            "final_image_sha256": it["final_image_sha256"],
            "mask_kind": it["mask_kind"], "mask_quality": it["mask_quality"],
            "mask_rel": it.get("mask_rel"), "mask_qa": it.get("mask_qa"),
            "mask_flags": it.get("mask_flags", []),
            "quality_flags": it.get("quality_flags", []),
            "bbox_iou_applicable": loc_bbox, "mask_iou_applicable": loc_mask,
            "local_classification_applicable": True,
            "overall_classification_applicable": True,
            "localization_quality": (it.get("mask_qa") or {}).get("localization_quality"),
            "reference_available": bool(it.get("reference_qa", {}).get("ref_available")),
            "reference_sha256": it.get("reference_qa", {}).get("ref_sha256"),
            "meta": it.get("meta", {}),
            "auto_check_status": rv["auto_check_status"],
            "auto_check_passed": rv["auto_check_passed"],
            "auto_check_serious_reasons": rv["auto_check_serious_reasons"],
            "auto_informational_flags": rv["auto_informational_flags"],
            "needs_human_decision": rv["needs_human_decision"],
            "decision_reasons": rv["decision_reasons"],
            "near_duplicate_suspected": rv["near_duplicate_suspected"],
            "near_duplicate_matches": rv["near_duplicate_matches"],
        }
    truth_formal = [truth_rec(it, "formal") for it in formal]
    truth_reserve = [truth_rec(it, "reserve") for it in reserve]
    jwrite(OUT / "truth.json", truth_formal)
    jwrite(OUT / "reserve/truth.json", truth_reserve)
    # offline provenance
    prov = {"schema": "source_provenance/1", "created_at": status_now(),
            "formal": {}, "reserve": {}}
    for role, arr in (("formal", formal), ("reserve", reserve)):
        for it in arr:
            prov[role][it["sample_id"]] = {
                "candidate_id": it["candidate_id"], "dataset": it["dataset"],
                "source_id": it["source_id"], "source_key": it["source_key"],
                "raw": it["raw"], "mask": it.get("mask"), "reference": it.get("reference"),
                "meta": it.get("meta", {}), "pre_flags": it.get("pre_flags", []),
                "substitution": it.get("substitution", False),
                "substitution_note": it.get("substitution_note", ""),
                "quota_row": it["quota_row"], "module": it["module"],
                "subquota": it["subquota"],
            }
    jwrite(OUT / "offline/source_provenance.json", prov)
    # candidate / reserve manifests csv+json
    def flat(it, role):
        return {
            "sample_id": it["sample_id"], "role": role,
            "candidate_id": it["candidate_id"], "module": it["module"],
            "quota_row": it["quota_row"], "subquota": it["subquota"],
            "planned_dataset": it["planned_dataset"], "dataset": it["dataset"],
            "subsource": it["subsource"], "planned_truth": it["planned_truth"],
            "truth_group": it["truth_group"], "label": it["label"], "local": it["local"],
            "content_class": it["content_class"],
            "content_label": CONTENT_LABELS.get(it["content_class"], it["content_class"]),
            "content_confidence": it["content_confidence"],
            "content_source": it["content_source"],
            "content_flags": ";".join(it.get("content_flags", [])),
            "era_year": it["era_year"], "era_bin": it["era_bin"],
            "generator": it.get("generator"), "edit_method": it.get("edit_method"),
            "edit_detail": it.get("edit_detail"), "source_id": it["source_id"],
            "source_key": it["source_key"], "base_group": it.get("base_group"),
            "donor_group": it.get("donor_group"),
            "history_unseen_dataset": it.get("history_unseen_dataset"),
            "batch": it.get("batch"), "order": it.get("order"),
            "reserve_order": it.get("reserve_order"),
            "image": it["image"], "mask_rel": it.get("mask_rel"),
            "original_width": it["original_width"], "original_height": it["original_height"],
            "final_width": it["final_width"], "final_height": it["final_height"],
            "original_format": it["original_format"], "resized": it["resized"],
            "scale": it["scale"], "original_image_sha256": it["original_image_sha256"],
            "final_image_sha256": it["final_image_sha256"],
            "mask_kind": it["mask_kind"], "mask_quality": it["mask_quality"],
            "mask_area_ratio": (it.get("mask_qa") or {}).get("mask_area_ratio"),
            "mask_multi_region": (it.get("mask_qa") or {}).get("multi_region"),
            "bbox_iou_applicable": (it.get("mask_qa") or {}).get("bbox_iou_applicable"),
            "mask_iou_applicable": (it.get("mask_qa") or {}).get("mask_iou_applicable"),
            "auto_check_status": it["_review"]["auto_check_status"],
            "auto_check_passed": it["_review"]["auto_check_passed"],
            "needs_human_decision": it["_review"]["needs_human_decision"],
            "decision_reasons": ";".join(it["_review"]["decision_reasons"]),
            "near_duplicate_suspected": it["_review"]["near_duplicate_suspected"],
            "reference_available": bool(it.get("reference_qa", {}).get("ref_available")),
            "substitution": it.get("substitution", False),
            "substitution_note": it.get("substitution_note", ""),
            "quality_flags": ";".join(it.get("quality_flags", [])),
            "mask_flags": ";".join(it.get("mask_flags", [])),
        }
    cand_flat = [flat(it, "formal") for it in formal]
    res_flat = [flat(it, "reserve") for it in reserve]
    jwrite(OUT / "manifests/candidate_manifest.json", cand_flat)
    jwrite(OUT / "manifests/reserve_manifest.json", res_flat)
    csv_write(OUT / "manifests/candidate_manifest.csv", cand_flat)
    csv_write(OUT / "manifests/reserve_manifest.csv", res_flat)
    # preprocessing manifest (all 2200)
    prep_rows = []
    for role, arr in (("formal", formal), ("reserve", reserve)):
        for it in arr:
            mq = it.get("mask_qa") or {}
            prep_rows.append({
                "role": role, "sample_id": it["sample_id"],
                "candidate_id": it["candidate_id"], "dataset": it["dataset"],
                "source_id": it["source_id"], "raw_kind": it["raw"]["kind"],
                "original_format": it["original_format"],
                "original_width": it["original_width"],
                "original_height": it["original_height"],
                "original_exif_orientation": it["original_exif_orientation"],
                "resized": it["resized"], "scale": it["scale"],
                "final_width": it["final_width"], "final_height": it["final_height"],
                "processing": it["processing"],
                "original_image_sha256": it["original_image_sha256"],
                "final_image_sha256": it["final_image_sha256"],
                "mask_kind": it["mask_kind"], "mask_quality": it["mask_quality"],
                "mask_final_sha256": mq.get("mask_final_sha256"),
                "mask_final_width": mq.get("mask_final_width"),
                "mask_final_height": mq.get("mask_final_height"),
                "mask_area_ratio": mq.get("mask_area_ratio"),
                "mask_multi_region": mq.get("multi_region"),
                "mask_original_sha256": mq.get("mask_original_sha256"),
                "mask_processing": ("nearest_neighbor_resize_plus_png" if mq else "none"),
                "reference_available": bool(it.get("reference_qa", {}).get("ref_available")),
                "reference_sha256": it.get("reference_qa", {}).get("ref_sha256"),
            })
    csv_write(OUT / "manifests/preprocessing_manifest.csv", prep_rows)
    # mask validation report
    def mask_report(arr):
        masks = [x for x in arr if x.get("mask_qa")]
        kinds = collections.Counter(x["mask_kind"] for x in masks)
        quals = collections.Counter(x["mask_quality"] for x in masks)
        areas = [x["mask_qa"]["mask_area_ratio"] for x in masks
                 if x["mask_qa"].get("mask_area_ratio") is not None]
        return {
            "n_images": len(arr), "n_masks": len(masks),
            "mask_kind_counts": dict(kinds), "mask_quality_counts": dict(quals),
            "area_ratio_quantiles": {str(q): round(float(np.percentile(areas, q)), 6)
                                      for q in (0, 1, 5, 25, 50, 75, 95, 99, 100)} if areas else {},
            "area_bins": dict(collections.Counter(area_bin(x["mask_qa"].get("mask_area_ratio"))
                                                  for x in masks)),
            "multi_region_masks": sum(1 for x in masks if x["mask_qa"].get("multi_region")),
            "single_region_masks": sum(1 for x in masks if x["mask_qa"].get("multi_region") is False),
            "non_pending_weak_boundary_masks": kinds.get("weak_boundary_edgemask_rgb", 0),
            "bbox_iou_applicable": sum(1 for x in masks if x["mask_qa"].get("bbox_iou_applicable")),
            "mask_iou_applicable": sum(1 for x in masks if x["mask_qa"].get("mask_iou_applicable")),
            "exact_binary_pixel_masks": kinds.get("exact_pixel_binary", 0),
            "exact_3level_pixel_masks": kinds.get("exact_pixel_3level", 0),
            "request_region_pixel_masks": kinds.get("exact_pixel_request_region", 0),
            "polygon_rasterized_masks": kinds.get("polygon_rasterized", 0),
            "weak_boundary_edgemask_rgb": kinds.get("weak_boundary_edgemask_rgb", 0),
            "near_full_ge95_masks": sum(1 for x in masks if x["mask_qa"].get("mask_area_ratio") is not None and x["mask_qa"]["mask_area_ratio"] >= 0.95),
            "large_gt80pct_masks": [x["sample_id"] for x in masks if "mask_large_gt80pct" in x.get("mask_flags", [])],
            "validation_failures": iso["mask_file_checks"]["failures_n"],
        }
    mask_rep = {
        "schema": "mask_validation_report_14200_2/1", "created_at": status_now(),
        "area_bin_thresholds": {"small": "<0.02", "medium": "0.02-0.15", "large": ">0.15"},
        "formal": mask_report(formal), "reserve": mask_report(reserve),
        "semantics": {
            "exact_pixel_binary": "Original dataset pixel-level binary mask (CASIA/COVERAGE/FFHQ-FM/AIForge/DocTamper/IMD2020/CoCoGlide); nearest-neighbour resize only.",
            "exact_pixel_3level": "Korus 0/128/255 pixel ground truth preserved; not binarized.",
            "exact_pixel_request_region": "FakeFlickr/EditBench pixel-level request/edit-region mask; shared per base across two editors in FakeFlickr.",
            "polygon_rasterized": "OpenForensics polygon face regions rasterized to binary mask; face-region GT, not exact edit mask.",
            "weak_boundary_edgemask_rgb": "Columbia 4-color JPG edge/region map preserved as weak boundary/region annotation; NOT binary exact mask; bbox/mask IoU not claimed.",
            "none": "R/G images: no localization mask expected."},
    }
    jwrite(OUT / "manifests/mask_validation_report.json", mask_rep)
    jwrite(EXP / "analysis/mask_validation_report.json", mask_rep)
    # distribution summary
    dist_rows = []

    def add_dist(section, dim, key, subkey, value, target=None, gap=None, note=""):
        dist_rows.append({"section": section, "dimension": dim, "key": key,
                          "subkey": subkey, "value": value,
                          "target": target if target is not None else "",
                          "gap": gap if gap is not None else "", "note": note})
    for role, arr in (("formal", formal), ("reserve", reserve)):
        add_dist(role, "total", "all", "", len(arr))
        for m, c in sorted(collections.Counter(x["module"] for x in arr).items()):
            add_dist(role, "module", m, "", c)
        for t, c in sorted(collections.Counter(x["truth_group"] for x in arr).items()):
            add_dist(role, "truth_group", t, "", c)
        dt = collections.Counter((x["dataset"], x["truth_group"]) for x in arr)
        for (d, t), c in sorted(dt.items()):
            add_dist(role, "dataset_truth", d, t, c)
        ds = collections.Counter(x["dataset"] for x in arr)
        for d, c in sorted(ds.items()):
            add_dist(role, "dataset_total", d, "", c)
        for (t, cl), c in sorted(collections.Counter(
                (x["truth_group"], x["content_class"]) for x in arr).items()):
            tgt = (TARGETS if role == "formal" else derive_reserve_targets())[t][cl]
            add_dist(role, "content_truth", f"{t}/{cl}", cl, c, target=tgt, gap=c - tgt)
        for cl, c in sorted(collections.Counter(x["content_class"] for x in arr).items()):
            tgt_total = sum((TARGETS if role == "formal" else derive_reserve_targets())[t][cl]
                            for t in ("R", "G", "T", "E"))
            add_dist(role, "content_total", cl, "", c, target=tgt_total, gap=c - tgt_total)
        for e, c in sorted(collections.Counter(x["era_bin"] for x in arr).items()):
            tgt = ERA_TARGETS.get(e) if role == "formal" else None
            add_dist(role, "era", e, "", c, target=tgt, gap=(c - tgt) if tgt is not None else None)
        for gen, c in sorted(collections.Counter(x.get("generator") or "unknown" for x in arr).items()):
            add_dist(role, "generator", gen, "", c)
        for em, c in sorted(collections.Counter(x.get("edit_method") or "none" for x in arr).items()):
            add_dist(role, "edit_method", em, "", c)
        for mk, c in sorted(collections.Counter(x["mask_kind"] for x in arr).items()):
            add_dist(role, "mask_kind", mk, "", c)
        for mq, c in sorted(collections.Counter(x["mask_quality"] for x in arr).items()):
            add_dist(role, "mask_quality", mq, "", c)
        for binname in ("small_lt_0.02", "medium_0.02_to_0.15", "large_gt_0.15",
                        "not_applicable_weak_or_none"):
            c = sum(1 for x in arr if area_bin((x.get("mask_qa") or {}).get("mask_area_ratio")) == binname)
            add_dist(role, "mask_area_bin", binname, "", c)
        for mr in (True, False, None):
            c = sum(1 for x in arr if (x.get("mask_qa") or {}).get("multi_region") is mr)
            add_dist(role, "mask_multi_region", str(mr), "", c)
        for fmt, c in sorted(collections.Counter(x["original_format"] for x in arr).items()):
            add_dist(role, "original_format", fmt, "", c)
        for rb, c in sorted(collections.Counter(resolution_bin(x["original_width"], x["original_height"]) for x in arr).items()):
            add_dist(role, "original_resolution_bin", rb, "", c)
        for sb, c in sorted(collections.Counter(resolution_bin(x["final_width"], x["final_height"]) for x in arr).items()):
            add_dist(role, "final_resolution_bin", sb, "", c)
        add_dist(role, "resized", "true", "", sum(1 for x in arr if x["resized"]))
        add_dist(role, "resized", "false", "", sum(1 for x in arr if not x["resized"]))
        add_dist(role, "exif_orientation_non1", str(True), "", sum(1 for x in arr if x["original_exif_orientation"] not in (None, 1)))
        for src, c in sorted(collections.Counter(x["content_source"] for x in arr).items()):
            add_dist(role, "content_source", src, "", c)
        add_dist(role, "content_metadata_confirmed", "true", "", sum(1 for x in arr if not x["content_source"].startswith("auto")))
        add_dist(role, "content_auto_classified", "true", "", sum(1 for x in arr if x["content_source"].startswith("auto")))
        add_dist(role, "history_unseen_dataset", "true", "", sum(1 for x in arr if x.get("history_unseen_dataset")))
        if role == "formal":
            add_dist(role, "cross_domain_M3_history_unseen_dataset", "true", "", sum(
                1 for x in arr if x["module"] == "M3_cross_1000" and x.get("history_unseen_dataset")))
            add_dist(role, "cross_domain_M3_seen_dataset_new_sample", "true", "", sum(
                1 for x in arr if x["module"] == "M3_cross_1000" and not x.get("history_unseen_dataset")))
        add_dist(role, "localization_bbox_iou_applicable", "true", "", sum(
            1 for x in arr if (x.get("mask_qa") or {}).get("bbox_iou_applicable")))
        add_dist(role, "localization_mask_iou_applicable", "true", "", sum(
            1 for x in arr if (x.get("mask_qa") or {}).get("mask_iou_applicable")))
        add_dist(role, "needs_human_decision", "true", "", sum(1 for x in arr if x["_review"]["needs_human_decision"]))
        add_dist(role, "auto_check_passed", "true", "", sum(1 for x in arr if x["_review"]["auto_check_passed"]))
        add_dist(role, "substitution_items", "true", "", sum(1 for x in arr if x.get("substitution")))
    csv_write(OUT / "manifests/distribution_summary.csv", dist_rows)
    jwrite(OUT / "manifests/distribution_summary.json", {
        "schema": "distribution_summary_14200_2/1", "created_at": status_now(),
        "targets": {"content_truth_formal": TARGETS,
                    "content_truth_reserve": derive_reserve_targets(),
                    "era_formal": ERA_TARGETS, "area_bins": AREA_THRESHOLDS},
        "rows": dist_rows})
    # copy isolation report / summaries
    shutil.copyfile(EXP / "analysis/isolation_report.json",
                    OUT / "manifests/isolation_report.json")
    # analysis copies
    for src, name in [
        (EXP / "analysis/isolation_report.json", "isolation_report.json"),
        (EXP / "analysis/mask_validation_report.json", "mask_validation_report.json"),
        (EXP / "analysis/casia_audit.json", "casia_audit.json"),
        (EXP / "analysis/autosplice_strict_audit.json", "autosplice_strict_audit.json"),
    ]:
        if Path(src).exists():
            shutil.copyfile(src, OUT / "analysis" / name)
    # README
    readme = f"""# benchmark2000_v1_candidate（§14.200.2 正式候选 2000 + 候补 200；未冻结）

生成：{status_now()}；固定随机种子 {SEED}；正式 Base 未修改（运行时 ff2f5370）。

## 目录结构
- `inputs.json`：**模型可见**正式匿名清单（仅 sample_id / image / batch / order；100批×20；不含数据集、真值、掩码、来源）。
- `truth.json`：正式候选离线真值/元数据（2000；不得作为模型输入）。
- `images/`：正式标准化图片 2000 张（EXIF 方向修正；长边≤2048、像素≤2,359,296；仅必要时 LANCZOS 缩放一次后 JPEG-q95 subsampling=2；sample_id=sha256(jpeg)[:20]）。
- `masks/`：正式 T/E 掩码 {{mask_mask_count_formal}} 张 PNG；R/G 无掩码。
- `reserve/`：独立候补 200（`images/` 200、`masks/` {{mask_mask_count_reserve}}、`inputs.json`、`truth.json`、`reserve_manifest.*` 在 manifests）。候补不计入正式统计，与正式集无共享 source/base/page_group；formal–reserve near-dup=0。
- `manifests/`：`candidate_manifest.csv/json`、`reserve_manifest.csv/json`、`preprocessing_manifest.csv`、`isolation_report.json`、`distribution_summary.csv/json`、`mask_validation_report.json`、`review_status.json`、`batches.json`。
- `offline/source_provenance.json`：原始描述符/源成员/替换记录（离线，不得暴露给模型）。
- `review/`：静态审核工作台与独立ZIP。
- `analysis/`：CASIA/AutoSplice/隔离/掩码轻量报告副本。

## 真值与定位类型
R=Real/Not tampered；G=Fake/Not tampered；T=Fake/Tampered（真实底图局部篡改）；E=Fake/Tampered（AI生成底图再次局部编辑）。
掩码严格区分：exact_pixel_binary / exact_pixel_3level(Korus) / exact_pixel_request_region(FakeFlickr/EditBench) / polygon_rasterized(OpenForensics face region) / weak_boundary_edgemask_rgb(Columbia weak boundary) / none。
Columbia 弱边界、OpenForensics polygon 栅格化与精确像素掩码不混作相同精度定位真值；`mask_validation_report.json` 与每样本 `mask_kind/mask_quality/bbox_iou_applicable/mask_iou_applicable` 记录适用性。

## 批次
100 批 × 20：每批精确 4 M1 + 6 M2 + 10 M3；R8/G4 固定，T/E 按 50 批 (T7,E1) + 50 批 (T6,E2) 交替；M2 与 M3 细分按 A/B×P1/P2 四组合各25批平衡（见 manifests/batches.json）。后续七组评测必须使用同一 inputs.json 与批次。

## 状态
本轮不冻结测试集；自动检查与人工审核分离，人工决定由工作台 localStorage 导入导出；待人工决策样本见 review_status.json 与工作台“待人工决策”页。未运行任何鉴伪模型/专家推理（内容标签为元数据或离线自动预分类，并非鉴伪证据）。
"""
    readme = readme.replace("mask_mask_count_formal", str(mask_rep["formal"]["n_masks"]))
    readme = readme.replace("mask_mask_count_reserve", str(mask_rep["reserve"]["n_masks"]))
    (OUT / "README.md").write_text(readme, encoding="utf-8")
    # batches json
    batch_summary = []
    for bi in range(1, 101):
        arr = [x for x in formal if x["batch"] == bi]
        batch_summary.append({
            "batch": bi, "n": len(arr),
            "sample_ids": [x["sample_id"] for x in sorted(arr, key=lambda z: z["order"])],
            "modules": dict(collections.Counter(x["module"] for x in arr)),
            "truth": dict(collections.Counter(x["truth_group"] for x in arr)),
            "datasets": dict(collections.Counter(x["dataset"] for x in arr)),
        })
    jwrite(OUT / "manifests/batches.json", {"schema": "batches_14200_2/1",
                                           "batches": batch_summary})
    jwrite(WORK / "formal_with_batches.json", formal)
    jwrite(WORK / "reserve_with_order.json", reserve)
    # concise summary
    summary = {
        "schema": "stage5a_summary/1", "created_at": status_now(),
        "formal_n": len(formal), "reserve_n": len(reserve),
        "formal_datasets": dict(collections.Counter(x["dataset"] for x in formal)),
        "formal_dataset_truth": {f"{d}/{t}": c for (d, t), c in
                                 sorted(collections.Counter((x["dataset"], x["truth_group"]) for x in formal).items())},
        "formal_truth": dict(collections.Counter(x["truth_group"] for x in formal)),
        "reserve_truth": dict(collections.Counter(x["truth_group"] for x in reserve)),
        "review_summary": jload(OUT / "manifests/review_status.json")["summary"],
        "mask_formal": {k: mask_rep["formal"][k] for k in (
            "n_masks", "mask_kind_counts", "bbox_iou_applicable", "mask_iou_applicable",
            "area_bins", "multi_region_masks", "single_region_masks")},
        "mask_reserve": {k: mask_rep["reserve"][k] for k in (
            "n_masks", "mask_kind_counts", "bbox_iou_applicable", "mask_iou_applicable",
            "area_bins", "multi_region_masks", "single_region_masks")},
        "unseen_cross_domain_formal": sum(1 for x in formal if x["module"] == "M3_cross_1000" and x.get("history_unseen_dataset")),
    }
    jwrite(EXP / "analysis/stage5a_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
