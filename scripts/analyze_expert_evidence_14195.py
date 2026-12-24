#!/usr/bin/env python3
"""§14.195 offline expert evidence analysis (TruFor/PIM, 60+200+80 caches)."""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M


def write_csv(path: Path, rows: List[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = []
    seen = set()
    for r in rows:
        for k in r:
            if k not in seen:
                seen.add(k); keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _csv_val(r.get(k)) for k in keys})


def _csv_val(v):
    if isinstance(v, (dict, list, tuple)):
        return json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return v


def _public_sample_fields(s):
    keys = ["sample_id", "set_name", "eval_set", "subset", "dataset", "content_class",
            "base_type", "manipulation_type", "source_group",
            "truth_overall", "truth_local", "edited", "eligible_labeled", "in_cross80_primary",
            "resized", "standardized_input", "width", "height"]
    return {k: s.get(k) for k in keys}


def _set_scope_flags(rows: List[dict]) -> Dict[str, List[str]]:
    """Scopes used consistently by all aggregate analyses (dedup, labeled only)."""
    labeled = [r for r in rows if r["eligible_labeled"]]
    cross_primary = [r for r in labeled if r["set_name"] != "cross80" or r.get("subset") != "CORD"]
    # cross80 truth flag uses score_primary; defer to in_cross80_primary
    cross_primary = [r for r in labeled if r["set_name"] != "cross80" or r["in_cross80_primary"]]
    return {
        "orig60": [r["sample_id"] for r in labeled if r["set_name"] == "orig60"],
        "hist200": [r["sample_id"] for r in labeled if r["set_name"] == "hist200"],
        "cross80_primary76": [r["sample_id"] for r in cross_primary if r["set_name"] == "cross80"],
        "cross80_all80_labeled76": [r["sample_id"] for r in labeled if r["set_name"] == "cross80"],
        "combined336": [r["sample_id"] for r in labeled],
        "combined_all340_incl_CORD4": [r["sample_id"] for r in rows],
    }


def audit_manifest(rows: List[dict]) -> dict:
    def ids(sel):
        return {r["sample_id"] for r in rows if sel(r)}
    def sha_set(sel, field="input_sha256_file"):
        return {r[field] for r in rows if sel(r) and r.get(field)}
    by_set = {}
    for name, sel in [("orig60", lambda r: r["set_name"] == "orig60"),
                      ("hist200", lambda r: r["set_name"] == "hist200"),
                      ("cross80", lambda r: r["set_name"] == "cross80")]:
        sub = [r for r in rows if sel(r)]
        by_set[name] = {
            "raw_n": len(sub),
            "unique_sample_id_n": len(ids(lambda r: sel(r))),
            "unique_file_sha256_n": len(sha_set(sel)),
            "unique_bgr_sha256_n": len(sha_set(sel, "input_sha256_bgr")),
            "edited_n": sum(1 for r in sub if r["edited"]),
            "unedited_n": sum(1 for r in sub if r["eligible_labeled"] and not r["edited"]),
            "eligible_labeled_n": sum(1 for r in sub if r["eligible_labeled"]),
            "mask_expected_n": sum(1 for r in sub if r["edited"]),
            "mask_valid_n": sum(1 for r in sub if r.get("mask_valid")),
            "trufor_cache_n": sum(1 for r in sub if r["trufor_cache_exists"]),
            "pim_cache_n": sum(1 for r in sub if r["pim_cache_exists"]),
            "trufor_meta_sha_match_n": sum(1 for r in sub if r.get("trufor_meta_image_sha_match")),
            "datasets": dict(Counter(r["dataset"] for r in sub)),
            "resized_n": sum(1 for r in sub if r.get("resized") is True),
        }
    # overlap checks
    overlap = {}
    for a, b in [("orig60", "hist200"), ("orig60", "cross80"), ("hist200", "cross80")]:
        sa = ids(lambda r, a=a: r["set_name"] == a); sb = ids(lambda r, b=b: r["set_name"] == b)
        sha_a = sha_set(lambda r, a=a: r["set_name"] == a); sha_b = sha_set(lambda r, b=b: r["set_name"] == b)
        sg_a = {r["source_group"] for r in rows if r["set_name"] == a}
        sg_b = {r["source_group"] for r in rows if r["set_name"] == b}
        overlap[f"{a}__{b}"] = {
            "sample_id_intersection_n": len(sa & sb),
            "file_sha256_intersection_n": len(sha_a & sha_b),
            "bgr_sha256_intersection_n": len({r["input_sha256_bgr"] for r in rows if r["set_name"] == a} &
                                             {r["input_sha256_bgr"] for r in rows if r["set_name"] == b}),
            "source_group_intersection_n": len(sg_a & sg_b),
            "source_group_intersection_examples": sorted(sg_a & sg_b)[:10],
        }
    exact_sha_dups = [(h, n) for h, n in Counter(r["input_sha256_file"] for r in rows).items() if n > 1]
    exact_bgr_dups = [(h, n) for h, n in Counter(r.get("input_sha256_bgr") for r in rows).items() if n > 1]
    source_group_counts = Counter(r["source_group"] for r in rows)
    paired_groups = {k: v for k, v in source_group_counts.items() if v > 1}
    cross_set_source_groups = {}
    sg_sets = defaultdict(set)
    for r in rows:
        sg_sets[r["source_group"]].add(r["set_name"])
    for sg, sets in sg_sets.items():
        if len(sets) > 1:
            cross_set_source_groups[sg] = sorted(sets)
    labeled = [r for r in rows if r["eligible_labeled"]]
    return {
        "schema": "data_overlap_and_cache_audit_14195/1",
        "total_rows": len(rows),
        "unique_sample_id_n": len(ids(lambda r: True)),
        "unique_file_sha256_n": len(sha_set(lambda r: True)),
        "unique_bgr_sha256_n": len(sha_set(lambda r: True, "input_sha256_bgr")),
        "exact_file_sha_duplicates": exact_sha_dups,
        "exact_bgr_sha_duplicates": exact_bgr_dups,
        "by_set": by_set,
        "pairwise_overlap": overlap,
        "source_group_summary": {
            "unique_source_groups_n": len(source_group_counts),
            "paired_or_multi_sample_groups_n": len(paired_groups),
            "multi_sample_group_size_counts": dict(Counter(source_group_counts.values())),
            "cross_set_source_group_intersections_n": len(cross_set_source_groups),
            "cross_set_source_group_examples": dict(list(cross_set_source_groups.items())[:20]),
            "note": "original/edited or authentic/edited pairs share source_group; they are distinct evaluation images but paired analysis uses group bootstrap.",
        },
        "labels_and_eligibility": {
            "eligible_labeled_n": len(labeled),
            "edited_n": sum(1 for r in labeled if r["edited"]),
            "unedited_n": sum(1 for r in labeled if not r["edited"]),
            "unlabeled_observation_n": len(rows) - len(labeled),
            "unlabeled_samples": [(r["sample_id"], r["dataset"], r["set_name"]) for r in rows if not r["eligible_labeled"]],
            "cross80_primary_labeled_n": sum(1 for r in rows if r["set_name"] == "cross80" and r["eligible_labeled"] and r["in_cross80_primary"]),
            "cross80_resized_n": sum(1 for r in rows if r["set_name"] == "cross80" and r.get("resized") is True),
            "cross80_standardized_n": sum(1 for r in rows if r["set_name"] == "cross80" and r.get("standardized_input") is True),
        },
        "cache_audit": {
            "trufor_cache_present_n": sum(1 for r in rows if r["trufor_cache_exists"]),
            "pim_cache_present_n": sum(1 for r in rows if r["pim_cache_exists"]),
            "missing_trufor": [r["sample_id"] for r in rows if not r["trufor_cache_exists"]],
            "missing_pim": [r["sample_id"] for r in rows if not r["pim_cache_exists"]],
            "trufor_meta_image_sha_match_n": sum(1 for r in rows if r.get("trufor_meta_image_sha_match") is True),
            "trufor_meta_image_sha_mismatch": [r["sample_id"] for r in rows if r.get("trufor_meta_image_sha_match") is False],
            "trufor_weights_sha_values": sorted({r.get("trufor_meta_weights_sha") for r in rows if r.get("trufor_meta_weights_sha")}),
            "trufor_recipe_values": sorted({r.get("trufor_recipe_version") for r in rows if r.get("trufor_recipe_version")}),
            "baseline60_cache_path": str(M.BASELINE60_CACHE),
            "hist200_cache_path": str(M.HIST200_CACHE),
            "cross80_cache_paths": [str(M.PILOT_RECORDS / "cache"), str(M.EVAL30_RECORDS / "cache")],
            "note": "Cache keys were recomputed from the actual evaluation image bytes (cv2 BGR) + weights sha + recipe; all 340 matched present cache files. Raw cache files are NOT committed.",
        },
    }


def _augment_sample_meta(row: dict, s: dict) -> dict:
    return {**_public_sample_fields(s), **row}


def run_expert_analysis(rows: List[dict]):
    by_sid = {r["sample_id"]: r for r in rows}
    trufor_image_rows, pim_image_rows = [], []
    trufor_cand_rows, pim_cand_rows, merged_rows, spatial_rows = [], [], [], []
    pim_inc_rows = []
    missing_maps = []
    for k, s in enumerate(rows, 1):
        sid = s["sample_id"]
        maps = M.load_maps(s)
        if maps is None or maps.get("trufor") is None or maps.get("pim") is None:
            missing_maps.append(sid)
            continue
        h, w = maps["height"], maps["width"]
        md = M.mask_for_sample(s)
        trmap, trconf = maps["trufor"]["map"], maps["trufor"]["conf"]
        pmmap = maps["pim"]["map"]
        # pixel-level
        tr_pix = M.map_pixel_metrics(trmap, s, md, trconf)
        tr_pix["trufor_image_score"] = maps["trufor"]["score"]
        tr_pix["score_band"] = M._band_label(maps["trufor"]["score"], M.TRUFOR_SCORE_BANDS)
        pim_pix = M.map_pixel_metrics(pmmap, s, md, None)
        # candidates
        tr = M.component_metrics(trmap, trconf, s, "trufor", md)
        pm = M.component_metrics(pmmap, None, s, "pim", md)
        # highest response flags per expert
        for comps in (tr["components"], pm["components"]):
            if comps:
                best = max(comps, key=lambda c: (c["mean_response"], c["area_pixels"]))
                for c in comps:
                    c["is_highest_response_component"] = (c["component_id"] == best["component_id"])
        # merged both-expert candidates (runtime rule)
        merged = M.merge_candidates(tr["components"], pm["components"], trconf, h, w)
        gt = md[2] if md else None
        raw_to_merged = {}
        for mc in merged:
            mask = mc["mask"]
            area = int(mask.sum())
            mc_row = {
                "sample_id": sid, "set_name": s["set_name"], "subset": s["subset"],
                "dataset": s["dataset"], "truth_overall": s["truth_overall"],
                "truth_local": s["truth_local"], "edited": s["edited"],
                "eligible_labeled": s["eligible_labeled"], "expert_scope": "+".join(sorted(mc["sources"])),
                "candidate_id_both": mc["candidate_id"], "rank_both": mc["rank_both"],
                "top3_both": mc["top3_both"], "sources": mc["sources"],
                "bbox_normalized_1000": mc["bbox_normalized_1000"],
                "bbox_pixels": mc["bbox_pixels"], "area_fraction": mc["area_fraction"],
                "mean_response": mc["mean_response"], "peak_response": mc["peak_response"],
                "reliability": mc["reliability"], "rank_score": mc["rank_score"],
                "strong_any": mc["strong_any"], "strong_trufor": mc["strong_trufor"],
                "strong_pim": mc["strong_pim"], "merged_by_rule": mc["merged_by_rule"],
                "merge_iou": mc.get("merge_iou"), "raw_ids": mc["raw_ids"],
            }
            if gt is not None:
                inter = int((mask & gt).sum()); union = int((mask | gt).sum())
                mc_row.update({
                    "mask_iou_gt": round(inter / union if union else 0.0, 6),
                    "gt_coverage": round(inter / max(1, int(gt.sum())), 6),
                    "candidate_purity_on_gt": round(inter / max(1, area), 6),
                    "bbox_iou_gt": round(M._bbox_iou_pixels(mc["bbox_pixels"], md[3]), 6),
                    "hit_bbox_ge_0.1": bool(M._bbox_iou_pixels(mc["bbox_pixels"], md[3]) >= 0.1),
                })
            else:
                mc_row.update({"mask_iou_gt": None, "gt_coverage": None, "candidate_purity_on_gt": None,
                               "bbox_iou_gt": None, "hit_bbox_ge_0.1": False})
            merged_rows.append(mc_row)
            for e, comp in (mc.get("per_source") or {}).items():
                raw_to_merged[(e, comp["component_id"])] = mc_row
        # candidate rows
        for expert, res in (("trufor", tr), ("pim", pm)):
            for c in res["components"]:
                meta = {kk: vv for kk, vv in c.items() if kk != "mask" and not isinstance(vv, np.ndarray)}
                mc = raw_to_merged.get((expert, c["component_id"]), {})
                meta.update({
                    "both_merged_candidate_id": mc.get("candidate_id_both"),
                    "both_merged_top3": mc.get("top3_both"),
                    "both_merged_sources": mc.get("sources"),
                    "both_merged_merge_iou": mc.get("merge_iou"),
                    "both_merged_strong_any": mc.get("strong_any"),
                    "response_band": M._band_label(c["mean_response"], M.RESPONSE_BANDS) if expert == "trufor" else M._band_label(c["mean_response"], M.PIM_RESPONSE_BANDS),
                    "reliability_band": M._band_label(c.get("reliability_mean"), M.RELIABILITY_BANDS) if expert == "trufor" else None,
                })
                row = _augment_sample_meta(meta, s)
                row["expert"] = expert
                if expert == "trufor":
                    trufor_cand_rows.append(row)
                else:
                    pim_cand_rows.append(row)
        # image-level summaries from components
        tr_top = tr["components"][0] if tr["components"] else None
        tr_highest = max(tr["components"], key=lambda c: c["mean_response"]) if tr["components"] else None
        pm_top = pm["components"][0] if pm["components"] else None
        pm_highest = max(pm["components"], key=lambda c: c["mean_response"]) if pm["components"] else None
        for row, res, top, highest in ((tr_pix, tr, tr_top, tr_highest), (pim_pix, pm, pm_top, pm_highest)):
            row.update({
                "component_count": res["n_components"],
                "strong_candidate_n": sum(1 for c in res["components"] if c["strong_candidate"]),
                "has_strong_candidate": any(c["strong_candidate"] for c in res["components"]),
                "top1_rank_candidate_id": top["component_id"] if top else None,
                "top1_rank_bbox": top["bbox_normalized_1000"] if top else None,
                "top1_rank_mean_response": top["mean_response"] if top else None,
                "top1_rank_reliability": top.get("reliability_mean") if top else None,
                "top1_rank_hit_gt": top["hit_bbox_ge_0.1"] if top else False,
                "top1_rank_mask_iou_gt": top.get("mask_iou_gt") if top else None,
                "top1_rank_bbox_iou_gt": top.get("bbox_iou_gt") if top else None,
                "top1_rank_strong": top["strong_candidate"] if top else False,
                "highest_response_bbox": highest["bbox_normalized_1000"] if highest else None,
                "highest_response_mean": highest["mean_response"] if highest else None,
                "highest_response_hit_gt": highest["hit_bbox_ge_0.1"] if highest else False,
                "highest_response_is_rank_c1": bool(top and highest and top["component_id"] == highest["component_id"]),
                "max_component_mean_response": max((c["mean_response"] for c in res["components"]), default=None),
                "max_component_peak_response": max((c["peak_response"] for c in res["components"]), default=None),
                "max_component_rank_score": max((c["rank_score"] for c in res["components"]), default=None),
                "max_component_area_fraction": max((c["area_fraction"] for c in res["components"]), default=None),
                "max_component_purity_on_gt": (max((c.get("candidate_purity_on_gt") or 0 for c in res["components"]), default=None) if md is not None else None),
                "any_component_hit_gt": any(c["hit_bbox_ge_0.1"] for c in res["components"]),
                "any_component_mask_iou_ge_0.5": any(c.get("hit_mask_ge_0.5") for c in res["components"]),
                "best_candidate_mask_iou_gt": (max((c.get("mask_iou_gt") or 0 for c in res["components"]), default=0.0) if md is not None else None),
                "best_candidate_bbox_iou_gt": (max((c.get("bbox_iou_gt") or 0 for c in res["components"]), default=0.0) if md is not None else None),
                "best_candidate_gt_coverage": (max((c.get("gt_coverage_mask") or 0 for c in res["components"]), default=0.0) if md is not None else None),
                "merged_candidate_n": len(merged),
                "merged_strong_candidate_n": sum(1 for c in merged if c["strong_any"]),
            })
            row.update(_public_sample_fields(s))
        tr_pix["expert"] = "trufor"
        pim_pix["expert"] = "pim"
        # pim image-level derived natural log? keep numeric.
        trufor_image_rows.append(tr_pix); pim_image_rows.append(pim_pix)
        # spatial pairs
        for sp in M.spatial_pairs(tr["components"], pm["components"], md):
            sp.update(_public_sample_fields(s))
            spatial_rows.append(sp)
        if k % 50 == 0:
            print(f"  analyzed {k}/{len(rows)}", flush=True)
    return {
        "trufor_image_rows": trufor_image_rows, "pim_image_rows": pim_image_rows,
        "trufor_cand_rows": trufor_cand_rows, "pim_cand_rows": pim_cand_rows,
        "merged_rows": merged_rows, "spatial_rows": spatial_rows,
        "missing_maps": missing_maps,
    }


def build_response_reliability_matrix(cand_rows: List[dict], sample_scope_ids: set,
                                      expert: str = "trufor") -> List[dict]:
    """Long matrix for all samples (labeled only, in scope) with view rows."""
    rows = []
    rows_all = [r for r in cand_rows if r["sample_id"] in sample_scope_ids and r.get("eligible_labeled")]
    if expert == "trufor":
        res_bands = M.band_labels(M.RESPONSE_BANDS); rel_bands = M.band_labels(M.RELIABILITY_BANDS)
        n_unedited_total = len({r["sample_id"] for r in rows_all if not r["edited"]})
    else:
        res_bands = M.band_labels(M.PIM_RESPONSE_BANDS); rel_bands = ["N/A"]
        n_unedited_total = len({r["sample_id"] for r in rows_all if not r["edited"]})
    views = {
        "all_raw_components": lambda r: True,
        "top1_rank_c1": lambda r: r.get("rank_in_expert") == 1,
        "highest_response_component": lambda r: bool(r.get("is_highest_response_component")),
        "strong_candidates_only": lambda r: bool(r.get("strong_candidate")),
        "delivered_primary": lambda r: bool(r.get("delivered_primary")),
        "raw_not_delivered_primary": lambda r: r.get("primary_arm") is not None and not bool(r.get("delivered_primary")),
    }
    for view_name, pred in views.items():
        sub = [r for r in rows_all if pred(r)]
        for rb in res_bands:
            for lb in rel_bands:
                cell = [r for r in sub if r.get("response_band") == rb and (expert != "trufor" or r.get("reliability_band") == lb)]
                sids = {r["sample_id"] for r in cell}
                edited_rows = [r for r in cell if r.get("edited")]
                unedited_rows = [r for r in cell if not r.get("edited")]
                unedited_images = {r["sample_id"] for r in unedited_rows}
                edited_images = {r["sample_id"] for r in edited_rows}
                hit_rows = [r for r in edited_rows if r.get("hit_bbox_ge_0.1")]
                avail = [r for r in cell if r.get("mllm_adoption_available")]
                adopted = [r for r in avail if r.get("adopted_primary")]
                correct_adopt = [r for r in avail if r.get("correct_adoption_primary")]
                vals_miou = [r.get("mask_iou_gt") for r in edited_rows if isinstance(r.get("mask_iou_gt"), (int, float))]
                vals_cov = [r.get("gt_coverage_mask") for r in edited_rows if isinstance(r.get("gt_coverage_mask"), (int, float))]
                vals_purity = [r.get("candidate_purity_on_gt") for r in edited_rows if isinstance(r.get("candidate_purity_on_gt"), (int, float))]
                rows.append({
                    "expert": expert, "view": view_name,
                    "response_band": rb, "reliability_band": lb,
                    "n_images": len(sids), "n_candidates": len(cell),
                    "n_edited_images": len(edited_images), "n_unedited_images": len(unedited_images),
                    "n_candidates_edited": len(edited_rows), "n_candidates_unedited": len(unedited_rows),
                    "candidate_hit_rate_edited": M.wilson_ci(len(hit_rows), len(edited_rows))["rate"] if edited_rows else None,
                    "candidate_hit_k": len(hit_rows), "candidate_hit_n": len(edited_rows),
                    "mean_mask_iou_gt": round(float(np.mean(vals_miou)), 6) if vals_miou else None,
                    "mean_gt_coverage": round(float(np.mean(vals_cov)), 6) if vals_cov else None,
                    "mean_candidate_purity": round(float(np.mean(vals_purity)), 6) if vals_purity else None,
                    "unedited_candidate_fraction": round(len(unedited_rows) / len(cell), 6) if cell else None,
                    "unedited_image_false_response_rate": round(len(unedited_images) / n_unedited_total, 6) if n_unedited_total else None,
                    "mllm_available_candidates": len(avail),
                    "mllm_adoption_rate": round(len(adopted) / len(avail), 6) if avail else None,
                    "mllm_adopted_k": len(adopted),
                    "mllm_correct_adoption_rate": round(len(correct_adopt) / len(avail), 6) if avail else None,
                    "mllm_correct_adoption_k": len(correct_adopt),
                    "scope_note": f"labeled samples in combined scope 336; unedited total denominator in scope={n_unedited_total}; adoption only primary current arms A1Fix60+B1 80 available",
                })
    return rows


def _trigger_rule(row: dict, rule_type: str, rt: float, relt: float = 0.0):
    if rule_type == "trufor_score":
        return True, None
    if rule_type == "trufor_response":
        return row["mean_response"] >= rt, row
    if rule_type == "trufor_reliability":
        return row.get("reliability_mean") is not None and row["reliability_mean"] >= rt, row
    if rule_type == "trufor_joint":
        return row["mean_response"] >= rt and row.get("reliability_mean") is not None and row["reliability_mean"] >= relt, row
    if rule_type == "trufor_product":
        return (row["mean_response"] * (row.get("reliability_mean") or 0.0)) >= rt, row
    if rule_type == "pim_mean":
        return row["mean_response"] >= rt, row
    if rule_type == "trufor_strong":
        return row["mean_response"] >= 0.75 and (row.get("reliability_mean") is not None and row["reliability_mean"] >= 0.60), row
    if rule_type == "pim_strong":
        return row["mean_response"] >= 0.90, row
    return False, row


def run_threshold_sweeps(cand_rows: List[dict], image_rows: List[dict], scope_sets: Dict[str, List[str]]) -> List[dict]:
    """Image-level binary local-Tampered rules; no abstention for fixed rules."""
    rows_by_sid = defaultdict(list)
    for r in cand_rows:
        rows_by_sid[r["sample_id"]].append(r)
    img_by_sid = {r["sample_id"]: r for r in image_rows}
    scope_defs = [("orig60", scope_sets["orig60"]), ("hist200", scope_sets["hist200"]),
                  ("cross80_primary76", scope_sets["cross80_primary76"]),
                  ("combined336", scope_sets["combined336"])]
    sweep_rows = []
    def eval_rule(scope_name, sids, rule_type, rt, relt=0.0, only_if_empty=False):
        y_true, y_pred = [], []
        pred_n = 0; tp_hit = 0; tp_bbox_iou = []; tp_mask_iou = []
        for sid in sids:
            img = img_by_sid[sid]
            truth = 1 if img["truth_local"] == "Tampered" else 0
            comps = sorted(rows_by_sid[sid], key=lambda r: r.get("rank_in_expert") or 999)
            trigger = None
            if rule_type == "trufor_score":
                if (img.get("trufor_image_score") or 0) >= rt:
                    trigger = comps[0] if comps else None
            else:
                for c in comps:
                    ok, _ = _trigger_rule(c, rule_type, rt, relt)
                    if ok:
                        trigger = c; break
            pred = 1 if trigger is not None else 0
            y_true.append(truth); y_pred.append(pred)
            if pred:
                pred_n += 1
                if truth == 1 and trigger is not None and trigger.get("hit_bbox_ge_0.1"):
                    tp_hit += 1
                if truth == 1 and trigger is not None:
                    if trigger.get("bbox_iou_gt") is not None: tp_bbox_iou.append(trigger["bbox_iou_gt"])
                    if trigger.get("mask_iou_gt") is not None: tp_mask_iou.append(trigger["mask_iou_gt"])
        bm = M.binary_metrics(y_true, y_pred)
        # localization hit rate: among predicted positives, triggering candidate bbox hit GT (unedited always no hit)
        loc_hit_pred = tp_hit / pred_n if pred_n else 0.0
        edited_n = sum(y_true); unedited_n = len(y_true) - edited_n
        return {
            "scope": scope_name, "rule_type": rule_type,
            "response_threshold": rt, "reliability_threshold": relt if rule_type in ("trufor_joint",) else None,
            "edited_n": edited_n, "unedited_n": unedited_n,
            **bm,
            "coverage_all": round(pred_n / len(sids), 6) if sids else None,
            "coverage_edited_recall": bm["recall"],
            "localization_hit_rate_among_predicted_positive": round(loc_hit_pred, 6),
            "localization_hit_count_among_predicted_positive": tp_hit,
            "tp_bbox_iou_mean": round(float(np.mean(tp_bbox_iou)), 6) if tp_bbox_iou else None,
            "tp_mask_iou_mean": round(float(np.mean(tp_mask_iou)), 6) if tp_mask_iou else None,
            "formal_current_rule": bool(rule_type == "trufor_joint" and abs(rt - 0.75) < 1e-9 and abs(relt - 0.60) < 1e-9) or bool(rule_type == "pim_mean" and abs(rt - 0.90) < 1e-9),
            "protocol": "binary image-level: predicted positive if any candidate meets rule; no abstention; triggering candidate = highest rank meeting rule; loc hit bboxIoU>=0.1; no GT used by rule",
        }
    # TruFor response x reliability sweep
    resp_ts = [0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90]
    rel_ts = [0.30, 0.40, 0.50, 0.55, 0.60, 0.65, 0.70, 0.80]
    rules = [("trufor_response", [(t, 0.0) for t in resp_ts]),
             ("trufor_reliability", [(t, 0.0) for t in rel_ts]),
             ("trufor_joint", [(r, c) for r in resp_ts for c in rel_ts]),
             ("trufor_product", [(t, 0.0) for t in [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]])]
    # additional image-level TruFor score sweep
    score_ts = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.9]
    # evaluate on scope
    for scope_name, sids in scope_defs:
        for rt in score_ts:
            r = eval_rule(scope_name, sids, "trufor_score", rt, 0.0)
            r["rule_type"] = "trufor_image_score"; r["formal_current_rule"] = abs(rt - 0.5) < 1e-9
            sweep_rows.append(r)
        for rule_type, pairs in rules:
            for rt, relt in pairs:
                if rule_type == "trufor_joint" and ((scope_name == "orig60" and False)):
                    pass
                r = eval_rule(scope_name, sids, rule_type, rt, relt)
                sweep_rows.append(r)
    return sweep_rows


def run_pim_sweep(cand_rows: List[dict], image_rows: List[dict], scope_sets: Dict[str, List[str]]) -> List[dict]:
    rows_by_sid = defaultdict(list)
    for r in cand_rows:
        rows_by_sid[r["sample_id"]].append(r)
    img_by_sid = {r["sample_id"]: r for r in image_rows}
    scope_defs = [("orig60", scope_sets["orig60"]), ("hist200", scope_sets["hist200"]),
                  ("cross80_primary76", scope_sets["cross80_primary76"]),
                  ("combined336", scope_sets["combined336"])]
    ts = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
    out = []
    for scope_name, sids in scope_defs:
        for t in ts:
            y_true, y_pred = [], []
            pred_n = tp_hit = 0; tp_bbox_iou = []; tp_mask_iou = []
            for sid in sids:
                img = img_by_sid[sid]
                truth = 1 if img["truth_local"] == "Tampered" else 0
                comps = sorted(rows_by_sid[sid], key=lambda r: r.get("rank_in_expert") or 999)
                trig = next((c for c in comps if c["mean_response"] >= t), None)
                pred = 1 if trig is not None else 0
                y_true.append(truth); y_pred.append(pred)
                if pred:
                    pred_n += 1
                    if truth == 1 and trig.get("hit_bbox_ge_0.1"):
                        tp_hit += 1
                    if truth == 1:
                        if trig.get("bbox_iou_gt") is not None: tp_bbox_iou.append(trig["bbox_iou_gt"])
                        if trig.get("mask_iou_gt") is not None: tp_mask_iou.append(trig["mask_iou_gt"])
            bm = M.binary_metrics(y_true, y_pred)
            out.append({
                "scope": scope_name, "rule_type": "pim_component_mean_response",
                "response_threshold": t,
                "edited_n": sum(y_true), "unedited_n": len(y_true) - sum(y_true),
                **bm,
                "coverage_all": round(pred_n / len(sids), 6) if sids else None,
                "coverage_edited_recall": bm["recall"],
                "localization_hit_rate_among_predicted_positive": round(tp_hit / pred_n, 6) if pred_n else 0.0,
                "localization_hit_count_among_predicted_positive": tp_hit,
                "tp_bbox_iou_mean": round(float(np.mean(tp_bbox_iou)), 6) if tp_bbox_iou else None,
                "tp_mask_iou_mean": round(float(np.mean(tp_mask_iou)), 6) if tp_mask_iou else None,
                "formal_current_rule": abs(t - 0.90) < 1e-9,
                "protocol": "PIM has no official image score/reliability; offline derived rule: any candidate component mean_response>=threshold; loc hit bboxIoU>=0.1; candidate extraction already at map>=0.5 (no extrapolation below 0.5)",
            })
    return out


def build_pim_incremental(cand_rows_t: List[dict], cand_rows_p: List[dict], spatial_rows: List[dict], image_rows_t: List[dict], all_rows: List[dict]) -> List[dict]:
    by_s = defaultdict(lambda: {"trufor": [], "pim": []})
    for r in cand_rows_t: by_s[r["sample_id"]]["trufor"].append(r)
    for r in cand_rows_p: by_s[r["sample_id"]]["pim"].append(r)
    sp_by_s = defaultdict(list)
    for r in spatial_rows: sp_by_s[r["sample_id"]].append(r)
    img_t = {r["sample_id"]: r for r in image_rows_t}
    out = []
    for s in all_rows:
        sid = s["sample_id"]; tc = by_s[sid]["trufor"]; pc = by_s[sid]["pim"]
        t_hit = any(c.get("hit_bbox_ge_0.1") for c in tc)
        p_hit = any(c.get("hit_bbox_ge_0.1") for c in pc)
        t_strong = any(c.get("strong_candidate") for c in tc)
        p_strong = any(c.get("strong_candidate") for c in pc)
        t_strong_hit = any(c.get("strong_candidate") and c.get("hit_bbox_ge_0.1") for c in tc)
        p_strong_hit = any(c.get("strong_candidate") and c.get("hit_bbox_ge_0.1") for c in pc)
        # best links
        pairs = sp_by_s[sid]
        same_pairs = [p for p in pairs if p.get("same_region_actual_mask")]
        T_hit_ids = {c["component_id"] for c in tc if c.get("hit_bbox_ge_0.1")}
        P_hit_ids = {c["component_id"] for c in pc if c.get("hit_bbox_ge_0.1")}
        pim_support_hit_t = any(p["trufor_component_id"] in T_hit_ids and p["pim_component_id"] in P_hit_ids and p.get("same_region_actual_mask") for p in pairs)
        pim_support_t_hit_anypim = any(p["trufor_component_id"] in T_hit_ids and p.get("same_region_actual_mask") for p in pairs)
        pim_conflict = bool(t_hit and p_strong and not p_hit)
        low_rel_t_hit = any(c.get("hit_bbox_ge_0.1") and (c.get("reliability_mean") is not None and c["reliability_mean"] < 0.60) for c in tc)
        t_low_rel_p_support = bool(low_rel_t_hit and pim_support_t_hit_anypim)
        both_miss = not t_hit and not p_hit
        # category flags 1..8 (multi-label; definitions stored in summary)
        cat_flags = {
            "cat1_trufor_hit_pim_no_new_value": bool(t_hit and not (p_hit and not any(p["trufor_component_id"] in T_hit_ids and p["pim_component_id"] in P_hit_ids and p.get("same_region_actual_mask") for p in pairs))),
            "cat2_trufor_hit_pim_independent_support": bool(t_hit and pim_support_hit_t),
            "cat3_trufor_hit_pim_conflict": bool(pim_conflict),
            "cat4_trufor_miss_pim_hit": bool((not t_hit) and p_hit),
            "cat5_trufor_correct_low_rel_pim_same_region_support": t_low_rel_p_support,
            "cat6_trufor_false_response_pim_no_support": bool((not s["edited"]) and tc and (not pim_support_t_hit_anypim)),
            "cat7_pim_introduces_new_wrong_anomaly": bool((not s["edited"]) and (not t_strong) and (p_strong or (pc and (not t_hit))) and any(c.get("strong_candidate") for c in pc)),
            "cat8_both_insufficient": bool((s["edited"]) and both_miss),
        }
        # simpler incremental value class (for report aggregate)
        if s["edited"]:
            if (not t_hit) and p_hit:
                cls = "pim_adds_true_localization"
            elif t_hit and pim_support_hit_t:
                cls = "both_hit_same_region_support"
            elif t_hit and p_hit:
                cls = "both_hit_different_region_or_unsupported"
            elif t_hit and not p_hit:
                cls = "trufor_only_hit"
            elif not t_hit and not p_hit:
                cls = "both_miss"
            else:
                cls = "other"
        else:
            if p_strong:
                cls = "unedited_pim_false_strong_response"
            elif p_hit:
                cls = "unedited_false_hit_impossible"
            elif pc:
                cls = "unedited_pim_nonstrong_response"
            else:
                cls = "unedited_no_pim_candidate"
        row = {**_public_sample_fields(s),
               "trufor_hit": t_hit, "pim_hit": p_hit,
               "trufor_strong_any": t_strong, "pim_strong_any": p_strong,
               "trufor_strong_hit": t_strong_hit, "pim_strong_hit": p_strong_hit,
               "both_hit": bool(t_hit and p_hit), "trufor_only_hit": bool(t_hit and not p_hit),
               "pim_only_hit": bool((not t_hit) and p_hit), "both_miss": both_miss,
               "trufor_hit_low_reliability": bool(low_rel_t_hit),
               "pim_same_region_support_for_trufor_hit": bool(pim_support_t_hit_anypim or pim_support_hit_t),
               "pim_conflict_with_trufor_hit": pim_conflict,
               "pim_incremental_class": cls,
               **cat_flags}
        out.append(row)
    return out


def summarize_pim_features(cand_rows_p: List[dict], pim_image_rows: List[dict], scope_sets: Dict[str, List[str]]) -> dict:
    """Feature AUROC for PIM derived features on labeled combined336."""
    labeled = set(scope_sets["combined336"])
    rows = [r for r in cand_rows_p if r["sample_id"] in labeled and r["eligible_labeled"]]
    # candidate hit vs non-hit among edited
    edited_rows = [r for r in rows if r["edited"]]
    y_hit = [1 if r.get("hit_bbox_ge_0.1") else 0 for r in edited_rows]
    feats = ["mean_response", "peak_response", "area_fraction", "bbox_area_fraction",
             "compactness_area_over_bbox", "share_of_total_high_pixels", "top1_minus_top2_mean_response",
             "inside_minus_outside_mean_response", "response_dispersion", "n_components",
             "peak_response"]  # peak also in bbox? keep candidate peak
    auroc = {}
    for f in feats:
        vals = [r.get(f) for r in edited_rows]
        res = M.safe_auc(y_hit, vals)
        auroc[f] = res
    # image-level edited vs unedited derived metrics
    imgs = [r for r in pim_image_rows if r["sample_id"] in labeled and r["eligible_labeled"]]
    y_edit = [1 if r["truth_local"] == "Tampered" else 0 for r in imgs]
    img_feats = ["map_peak", "map_mean", "high_response_fraction",
                 "max_component_mean_response", "max_component_peak_response",
                 "max_component_rank_score", "max_component_area_fraction",
                 "component_count", "any_component_hit_gt"]  # last is oracle, exclude from reported? compute but mark
    img_auc = {}
    for f in img_feats:
        if f.startswith("any_component_hit"):
            continue
        img_auc[f] = M.safe_auc(y_edit, [r.get(f) for r in imgs])
    return {
        "schema": "pim_feature_analysis_14195/1",
        "candidate_level_hit_auroc_edited_components": {
            "n_candidates": len(edited_rows), "positive_hits": sum(y_hit), "auroc": auroc,
            "note": "candidate-level hit = bbox IoU GT >=0.1 among edited-image raw PIM components; exploratory, not a calibrated probability",
        },
        "image_level_edited_vs_unedited_auroc": {
            "n_images": len(imgs), "edited_n": sum(y_edit), "auroc": img_auc,
            "note": "PIM has no official image-level score; all metrics here are OUR offline derived features (max/mean/area/concentration).",
        },
    }


def _load_existing_expert_csvs():
    """Typed reload of expert metrics CSVs written by a previous run (resume path)."""
    import analyze_mllm_contribution_14195 as MM
    res = {
        "trufor_image_rows": MM.load_image_rows_typed(M.OUT / "trufor_image_metrics.csv"),
        "pim_image_rows": MM.load_image_rows_typed(M.OUT / "pim_image_metrics.csv"),
        "trufor_cand_rows": MM.load_candidates_typed(M.OUT / "trufor_candidate_metrics.csv"),
        "pim_cand_rows": MM.load_candidates_typed(M.OUT / "pim_candidate_metrics.csv"),
        "merged_rows": [], "spatial_rows": [], "missing_maps": [],
    }
    # spatial rows keep strings for CSV; parse fields needed by pim incremental
    for r in MM.read_csv(M.OUT / "dual_expert_spatial_analysis.csv"):
        for k in ("same_region_actual_mask", "bbox_overlap", "bbox_overlap_but_mask_disjoint",
                  "merged_by_rule", "trufor_strong", "pim_strong", "trufor_hit_gt", "pim_hit_gt",
                  "both_hit_gt", "any_hit_gt"):
            if k in r: r[k] = MM.bval(r.get(k))
        res["spatial_rows"].append(r)
    return res


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--resume", action="store_true"); args = ap.parse_args()
    t0 = time.time()
    M.OUT.mkdir(parents=True, exist_ok=True)
    (M.OUT / "figures").mkdir(exist_ok=True)
    rows = M.build_manifest(verbose=True)
    scopes = _set_scope_flags(rows)
    # manifest + audit
    manifest_public = M.sample_manifest_public(rows)
    write_csv(M.OUT / "data_manifest.csv", manifest_public)
    (M.OUT / "data_manifest.json").write_text(json.dumps({
        "schema": "data_manifest_14195/1",
        "n": len(manifest_public),
        "scope_ids": {k: len(v) for k, v in scopes.items()},
        "samples": manifest_public,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    audit = audit_manifest(rows)
    audit["scope_sizes"] = {k: len(v) for k, v in scopes.items()}
    (M.OUT / "data_overlap_and_cache_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=1), encoding="utf-8")
    print("manifest/audit done", round(time.time() - t0, 2))
    # expert metrics
    if args.resume and (M.OUT / "trufor_candidate_metrics.csv").exists() and (M.OUT / "dual_expert_spatial_analysis.csv").exists():
        print("resume: loading existing expert metric CSVs", flush=True)
        res = _load_existing_expert_csvs()
    else:
        res = run_expert_analysis(rows)
        if res["missing_maps"]:
            print("WARNING missing maps", res["missing_maps"][:10], len(res["missing_maps"]))
        # base CSV writes (MLLM script will later enrich adoption columns + matrix)
        write_csv(M.OUT / "trufor_image_metrics.csv", res["trufor_image_rows"])
        write_csv(M.OUT / "pim_image_metrics.csv", res["pim_image_rows"])
        write_csv(M.OUT / "trufor_candidate_metrics.csv", res["trufor_cand_rows"])
        write_csv(M.OUT / "pim_candidate_metrics.csv", res["pim_cand_rows"])
        write_csv(M.OUT / "merged_candidate_metrics.csv", res["merged_rows"])
        write_csv(M.OUT / "dual_expert_spatial_analysis.csv", res["spatial_rows"])
    print("expert metrics done", round(time.time() - t0, 2), "cands",
          len(res["trufor_cand_rows"]), len(res["pim_cand_rows"]), "spatial", len(res["spatial_rows"]))
    # matrix for combined labeled 336 (adoption columns blank until MLLM script enriches)
    matrix = build_response_reliability_matrix(res["trufor_cand_rows"], set(scopes["combined336"]), "trufor")
    write_csv(M.OUT / "trufor_response_reliability_matrix.csv", matrix)
    # sweeps
    tr_sweep = run_threshold_sweeps(res["trufor_cand_rows"], res["trufor_image_rows"], scopes)
    pim_sweep = run_pim_sweep(res["pim_cand_rows"], res["pim_image_rows"], scopes)
    write_csv(M.OUT / "trufor_threshold_sweep.csv", tr_sweep)
    write_csv(M.OUT / "pim_threshold_sweep.csv", pim_sweep)
    # PIM incremental
    pim_inc = build_pim_incremental(res["trufor_cand_rows"], res["pim_cand_rows"],
                                    res["spatial_rows"], res["trufor_image_rows"], rows)
    write_csv(M.OUT / "pim_incremental_value.csv", pim_inc)
    pim_feat = summarize_pim_features(res["pim_cand_rows"], res["pim_image_rows"], scopes)
    (M.OUT / "pim_feature_analysis.json").write_text(json.dumps(pim_feat, ensure_ascii=False, indent=1), encoding="utf-8")
    print("sweeps/pim done", round(time.time() - t0, 2))
    # quick summary for inspection
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "manifest_audit": audit,
        "n_trufor_components": len(res["trufor_cand_rows"]),
        "n_pim_components": len(res["pim_cand_rows"]),
        "n_spatial_pairs": len(res["spatial_rows"]),
        "pim_incremental_class_counts": dict(Counter(r["pim_incremental_class"] for r in pim_inc if r["eligible_labeled"])),
        "pim_incremental_cat_counts": {k: sum(1 for r in pim_inc if r["eligible_labeled"] and r.get(k)) for k in [
            "cat1_trufor_hit_pim_no_new_value", "cat2_trufor_hit_pim_independent_support",
            "cat3_trufor_hit_pim_conflict", "cat4_trufor_miss_pim_hit",
            "cat5_trufor_correct_low_rel_pim_same_region_support",
            "cat6_trufor_false_response_pim_no_support",
            "cat7_pim_introduces_new_wrong_anomaly", "cat8_both_insufficient"]},
    }
    (M.OUT / "expert_analysis_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "manifest_audit"}, ensure_ascii=False, indent=1))
    print("done in", round(time.time() - t0, 2), "s")


if __name__ == "__main__":
    main()
