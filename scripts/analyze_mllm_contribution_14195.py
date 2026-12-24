#!/usr/bin/env python3
"""§14.195 MLLM evidence adoption, simple baselines, PIM routing, domain/generalization."""
from __future__ import annotations

import csv
import glob
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, average_precision_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M
import analyze_expert_evidence_14195 as E
import review_14194_common as C
from state_machine.candidate_policy import trufor_strength_assessment, pim_strength_assessment

OUT = M.OUT


def read_csv(path: Path) -> List[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def bval(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


def fval(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except Exception:
        return None


def jval(v, default=None):
    if v is None or v == "":
        return default
    if isinstance(v, (list, dict)):
        return v
    try:
        return json.loads(v)
    except Exception:
        return default


def load_candidates_typed(path: Path) -> List[dict]:
    rows = read_csv(path)
    for r in rows:
        for k in ("bbox_normalized_1000", "per_source", "sources", "both_merged_sources"):
            if k in r:
                r[k] = jval(r.get(k), None)
        for k in ("strong_candidate", "top1_expert", "top3_expert", "hit_bbox_ge_0.1",
                  "hit_mask_ge_0.5", "intersects_gt", "is_highest_response_component",
                  "both_merged_top3", "both_merged_strong_any", "edited", "eligible_labeled",
                  "in_cross80_primary", "resized", "standardized_input",
                  "delivered_primary", "adopted_primary", "correct_adoption_primary",
                  "mllm_adoption_available"):
            if k in r:
                r[k] = bval(r.get(k)) if r.get(k) not in ("", None) else False
        for k in ("mean_response", "peak_response", "reliability_mean", "reliability_peak",
                  "reliability_min", "reliability_std", "rank_score", "area_fraction",
                  "bbox_area_fraction", "bbox_iou_gt", "mask_iou_gt", "gt_coverage_mask",
                  "candidate_purity_on_gt", "gt_coverage_bbox", "compactness_area_over_bbox",
                  "aspect_ratio", "share_of_total_high_pixels", "response_dispersion",
                  "top1_minus_top2_mean_response", "top1_minus_top2_peak_response",
                  "inside_minus_outside_mean_response", "n_components", "rank_in_expert",
                  "high_pixel_reliability_ge_0.6_frac", "width", "height", "both_merged_merge_iou"):
            if k in r:
                r[k] = fval(r.get(k))
    return rows


def load_image_rows_typed(path: Path) -> List[dict]:
    rows = read_csv(path)
    float_fields = ["trufor_image_score", "map_mean", "map_peak", "high_response_fraction",
                    "pixel_precision", "pixel_recall", "pixel_iou", "pixel_f1", "gt_coverage",
                    "prediction_purity", "gt_mean_response", "outside_gt_mean_response",
                    "gt_minus_outside_mean_response", "high_bbox_iou_gt", "high_bbox_mask_iou_gt",
                    "reliability_map_mean", "high_response_reliability_mean",
                    "max_component_mean_response", "max_component_peak_response",
                    "max_component_rank_score", "max_component_area_fraction",
                    "top1_rank_mean_response", "top1_rank_reliability", "top1_rank_mask_iou_gt",
                    "best_candidate_mask_iou_gt", "best_candidate_bbox_iou_gt",
                    "best_candidate_gt_coverage", "component_count", "anomaly_peak", "anomaly_mean"]
    bool_fields = ["edited", "eligible_labeled", "in_cross80_primary", "has_strong_candidate",
                   "top1_rank_hit_gt", "highest_response_hit_gt", "highest_response_is_rank_c1",
                   "any_component_hit_gt", "any_component_mask_iou_ge_0.5", "high_bbox_hit_ge_0.1"]
    for r in rows:
        for k in float_fields:
            if k in r: r[k] = fval(r.get(k))
        for k in bool_fields:
            if k in r: r[k] = bval(r.get(k))
    return rows


def _load_arm_rows():
    a0, a1 = C.load_60_records()
    b0 = C.load_arm80("B0_main")
    b1 = C.load_arm80("B1_A1Fix")
    return {
        "orig60_A0_mainref": (a0, "orig60", False),
        "orig60_A1Fix": (a1, "orig60", True),
        "cross80_B0_main": (b0, "cross80", False),
        "cross80_B1_A1Fix": (b1, "cross80", True),
    }


def _short_bbox(bbox):
    return "[" + ",".join(str(int(round(float(x)))) for x in bbox) + "]" if isinstance(bbox, list) and len(bbox) == 4 else None


def extract_trace_evidence(rec: dict, md) -> dict:
    """Parse actually called experts, delivered candidates, citations, and adoption."""
    trace = C.trace_for(rec)
    tokens = trace.get("evidence_chain") or []
    called = []
    called_tokens = []
    evidence_ids_all = set()
    delivered_top = []
    top_index = {}
    raw_entries = []
    for ti, tok in enumerate(tokens or []):
        if not isinstance(tok, dict):
            continue
        eid = tok.get("evidence_id")
        if eid: evidence_ids_all.add(str(eid))
        src_raw = str(tok.get("source") or "")
        src = {"trufor_expert": "trufor", "pim_expert": "pim", "probe_dino_expert": "probe"}.get(src_raw, src_raw)
        status = str(tok.get("status") or "measured")
        if src in ("trufor", "pim") and status != "failed":
            called.append(src)
            called_tokens.append({"index": ti, "source": src, "raw_source": src_raw,
                                  "status": status, "evidence_id": eid, "call_id": tok.get("call_id")})
        for ps in (tok.get("pim_region_check") or {}).get("prior_candidate_regions") or []:
            pass
        for cand in tok.get("candidate_regions") or []:
            if not isinstance(cand, dict):
                continue
            bbox = cand.get("bbox_normalized_1000")
            key = (cand.get("candidate_id"), tuple(bbox or []), tuple(sorted(cand.get("sources") or [])))
            if key not in top_index:
                entry = {
                    "candidate_id": cand.get("candidate_id"), "bbox": bbox,
                    "sources": list(cand.get("sources") or []),
                    "mean_response": cand.get("mean_response"),
                    "area_fraction": cand.get("area_fraction"),
                    "rank_score": cand.get("rank_score"),
                    "reliability": cand.get("reliability"),
                    "merge_iou": (cand.get("overlap") or {}).get("mask_iou") if isinstance(cand.get("overlap"), dict) else None,
                    "per_source": {},
                    "token_evidence_ids": [], "token_sources": [],
                    "adopted_as_tampered": False,
                    "strong_any": False, "strong_sources": [],
                }
                for e, data in (cand.get("per_source") or {}).items():
                    if not isinstance(data, dict):
                        continue
                    pe = {"bbox": data.get("bbox_normalized_1000"), "mean_response": data.get("mean_response"),
                          "reliability": data.get("reliability"), "evidence_id": data.get("evidence_id"),
                          "area_fraction": data.get("area_fraction")}
                    if e == "trufor":
                        pe["strong"] = bool(trufor_strength_assessment(pe["mean_response"], pe["reliability"])["strong_candidate"])
                    elif e == "pim":
                        pe["strong"] = bool(pim_strength_assessment(pe["mean_response"])["strong_candidate"])
                    else:
                        pe["strong"] = False
                    entry["per_source"][e] = pe
                    if pe["strong"]:
                        entry["strong_sources"].append(e)
                    raw_entries.append({"expert": e, "bbox": pe["bbox"], "mean_response": pe["mean_response"],
                                        "reliability": pe["reliability"], "evidence_id": pe["evidence_id"],
                                        "strong": pe["strong"], "candidate_key": key,
                                        "candidate_id": cand.get("candidate_id")})
                entry["strong_any"] = bool(entry["strong_sources"])
                top_index[key] = len(delivered_top)
                delivered_top.append(entry)
            idx = top_index[key]
            if eid and str(eid) not in delivered_top[idx]["token_evidence_ids"]:
                delivered_top[idx]["token_evidence_ids"].append(str(eid))
            if src and src not in delivered_top[idx]["token_sources"]:
                delivered_top[idx]["token_sources"].append(src)
    # citations in final suspicious_regions
    regions = rec.get("suspicious_regions") or []
    final_local = str(rec.get("local_manipulation") or "")
    cited = []
    citation_match_n = 0
    cited_hit_gt_n = 0
    bbox_iou_gt_max = 0.0
    citation_evidence_ids = []
    for reg in regions:
        if not isinstance(reg, dict):
            continue
        rb = reg.get("bbox")
        ev_ids = [str(x) for x in (reg.get("evidence") or [])]
        citation_evidence_ids += ev_ids
        best_iou = 0.0; best_idx = None; matched_by_ev = False
        for i, ent in enumerate(delivered_top):
            iou = M.bbox_iou_norm(rb, ent["bbox"])
            if iou > best_iou:
                best_iou = iou; best_idx = i
            all_ev = set(ent["token_evidence_ids"]) | {str(pe.get("evidence_id")) for pe in ent["per_source"].values() if pe.get("evidence_id")}
            if ev_ids and (set(ev_ids) & all_ev):
                matched_by_ev = True
        matched = bool(best_iou >= 0.5 or matched_by_ev)
        if matched:
            citation_match_n += 1
            if best_idx is not None and final_local == "Tampered":
                delivered_top[best_idx]["adopted_as_tampered"] = True
        hit_gt = False
        # proper GT hit from pixel bbox
        if md is not None and isinstance(rb, list) and len(rb) == 4:
            width, height, gmask, gt_bbox = md
            y0, x0, y1, x1 = [float(x) for x in rb]
            py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
            px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
            py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
            px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
            mpred = np.zeros((height, width), bool)
            mpred[py0:py1, px0:px1] = True
            inter = int((mpred & gmask).sum()); union = int((mpred | gmask).sum())
            biou = M._bbox_iou_pixels([py0, px0, py1, px1], gt_bbox)
            bbox_iou_gt_max = max(bbox_iou_gt_max, biou)
            hit_gt = bool(biou >= 0.1)
            reg["_offline_mask_iou_gt"] = round(inter / union if union else 0.0, 6)
            reg["_offline_bbox_iou_gt"] = round(biou, 6)
        cited.append({"bbox": rb, "evidence": ev_ids, "matched_delivered": matched,
                      "matched_candidate_id": delivered_top[best_idx]["candidate_id"] if matched and best_idx is not None else None,
                      "delivered_bbox_iou": round(best_iou, 4), "hit_gt_bbox_ge_0.1": hit_gt,
                      "hit_gt_mask_iou": reg.get("_offline_mask_iou_gt") if isinstance(reg, dict) else None})
        if hit_gt:
            cited_hit_gt_n += 1
    citation_evidence_valid = all(str(e) in evidence_ids_all for e in citation_evidence_ids) if citation_evidence_ids else True
    return {
        "called_experts": sorted(set(called)), "called_tokens": called_tokens,
        "delivered_top": delivered_top, "raw_entries": raw_entries,
        "evidence_ids_all": sorted(evidence_ids_all),
        "regions": regions, "cited": cited,
        "citation_match_n": citation_match_n, "citation_match_rate": (citation_match_n / len(cited)) if cited else None,
        "cited_hit_gt_n": cited_hit_gt_n, "cited_region_hit_gt": bool(cited_hit_gt_n > 0),
        "cited_region_hit_any_mask_iou_ge_0.1": bool(any((x.get("hit_gt_mask_iou") or 0) >= 0.1 for x in cited)),
        "cited_bbox_iou_gt_max": round(bbox_iou_gt_max, 6),
        "citation_evidence_ids_valid": bool(citation_evidence_valid),
        "n_cited_regions": len(cited),
    }


def match_raw_components(raw_rows: List[dict], ev: dict):
    """Match delivered per-source raw entries to independent raw component rows."""
    raw_by_exp = defaultdict(list)
    for r in raw_rows:
        raw_by_exp[r["expert"]].append(r)
    match = {}  # (expert, component_id) -> dict info
    for ent in ev["raw_entries"]:
        exp = ent["expert"]
        if exp not in ("trufor", "pim"):
            continue
        best = None; best_iou = 0.0
        for r in raw_by_exp[exp]:
            iou = M.bbox_iou_norm(ent.get("bbox"), r.get("bbox_normalized_1000"))
            if iou > best_iou:
                best_iou = iou; best = r
        if best is not None and best_iou >= 0.90:
            k = (exp, best["component_id"])
            info = match.setdefault(k, {"raw": best, "bbox_iou": best_iou, "candidate_keys": set(),
                                        "candidate_ids": set(), "evidence_ids": set(), "delivered": True,
                                        "strong": False, "tokens": set()})
            info["candidate_keys"].add(ent["candidate_key"])
            info["candidate_ids"].add(ent.get("candidate_id"))
            if ent.get("evidence_id"): info["evidence_ids"].add(str(ent["evidence_id"]))
            info["strong"] = info["strong"] or bool(ent.get("strong"))
    # build candidate_key -> adopted
    adopted_keys = set()
    for i, ent in enumerate(ev["delivered_top"]):
        if ent.get("adopted_as_tampered"):
            adopted_keys.add((ent.get("candidate_id"), tuple(ent.get("bbox") or []), tuple(sorted(ent.get("sources") or []))))
    for k, info in match.items():
        info["adopted"] = bool(info["candidate_keys"] & adopted_keys)
    # mark raw rows delivery/adoption (for candidate CSV enrichment)
    enrichment = {}
    for k, info in match.items():
        enrichment[k] = {
            "delivered_primary": True,
            "adopted_primary": bool(info["adopted"]),
            "candidate_ids": sorted(x for x in info["candidate_ids"] if x),
            "evidence_ids": sorted(info["evidence_ids"]),
            "delivered_strong_per_source": bool(info["strong"]),
        }
    return match, enrichment


def analyze_one_arm(arm_name: str, set_name: str, primary_arm: bool, rec: dict,
                    sample: dict, raw_rows: List[dict], spatial_rows: List[dict]) -> Tuple[dict, dict]:
    md = M.mask_for_sample(sample)
    ev = extract_trace_evidence(rec, md)
    match, enrichment = match_raw_components(raw_rows, ev)
    truth_overall = sample["truth_overall"]; truth_local = sample["truth_local"]
    edited = sample["edited"] and sample["eligible_labeled"]
    unedited = (not sample["edited"]) and sample["eligible_labeled"]
    local = rec.get("local_manipulation"); verdict = rec.get("verdict")
    local_correct = (local == truth_local) if sample["eligible_labeled"] else None
    overall_correct = (verdict == truth_overall) if sample["eligible_labeled"] else None
    called = set(ev["called_experts"])
    # raw hits by expert
    raw_by_exp = defaultdict(list)
    for r in raw_rows: raw_by_exp[r["expert"]].append(r)
    indep_hit = {e: any(bval(r.get("hit_bbox_ge_0.1")) for r in raw_by_exp.get(e, [])) for e in ("trufor", "pim")}
    indep_strong_hit = {e: any(bval(r.get("strong_candidate")) and bval(r.get("hit_bbox_ge_0.1")) for r in raw_by_exp.get(e, [])) for e in ("trufor", "pim")}
    indep_strong_any = {e: any(bval(r.get("strong_candidate")) for r in raw_by_exp.get(e, [])) for e in ("trufor", "pim")}
    delivered_hit_raw = {e: any(bval(r.get("hit_bbox_ge_0.1")) and (e, r["component_id"]) in match for r in raw_by_exp.get(e, [])) for e in ("trufor", "pim")}
    delivered_raw_hit_any = any(delivered_hit_raw.values())
    # delivered top candidates hit gt
    def top_hit(ent):
        if md is None or not ent.get("bbox"): return False
        width, height, gmask, _ = md
        y0, x0, y1, x1 = [float(x) for x in ent["bbox"]]
        py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
        px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
        return M._bbox_iou_pixels([py0, px0, py1, px1], md[3]) >= 0.1
    for ent in ev["delivered_top"]:
        ent["hit_gt"] = bool(top_hit(ent))
    delivered_any_candidate = bool(ev["delivered_top"])
    delivered_any_strong = any(ent.get("strong_any") for ent in ev["delivered_top"])
    delivered_trufor_strong = any(("trufor" in (ent.get("strong_sources") or [])) for ent in ev["delivered_top"])
    delivered_pim_strong = any(("pim" in (ent.get("strong_sources") or [])) for ent in ev["delivered_top"])
    delivered_strong_hit = any(ent.get("strong_any") and ent.get("hit_gt") for ent in ev["delivered_top"])
    delivered_any_hit = any(ent.get("hit_gt") for ent in ev["delivered_top"])
    delivered_any_strong_off_gt = bool(delivered_any_strong and not delivered_strong_hit)
    # delivered same-region pair from spatial rows matched to delivered raw comps
    delivered_pairs = []
    for sp in spatial_rows:
        tk = ("trufor", sp.get("trufor_component_id")); pk = ("pim", sp.get("pim_component_id"))
        if tk in match and pk in match and bval(sp.get("same_region_actual_mask")):
            delivered_pairs.append(sp)
    delivered_same_region = bool(delivered_pairs)
    # raw hit components not delivered (for called experts)
    raw_hit_not_delivered = []
    for e in ("trufor", "pim"):
        if e not in called: continue
        for r in raw_by_exp.get(e, []):
            if bval(r.get("hit_bbox_ge_0.1")) and (e, r["component_id"]) not in match:
                raw_hit_not_delivered.append(f"{e}:{r['component_id']}")
    any_hit_delivered = bool(delivered_raw_hit_any or delivered_any_hit)
    # uncalled potential remedial
    uncalled = sorted(set(["trufor", "pim"]) - called)
    uncalled_hit = [e for e in uncalled if indep_hit[e]]
    uncalled_strong = [e for e in uncalled if indep_strong_any[e]]
    correct_adopt = bool(local == "Tampered" and ev["cited_region_hit_gt"] and (ev["citation_match_n"] > 0))
    # A-K flags (multi-label; truth-labeled only)
    flags = {k: False for k in list("ABCDEFGHIJK") + ["N"]}
    if sample["eligible_labeled"]:
        if edited:
            flags["A"] = bool(any_hit_delivered and correct_adopt)
            flags["B"] = bool(any_hit_delivered and not correct_adopt)
            flags["G"] = bool(any_hit_delivered and local == "Uncertain")
            nonstrong_correct = bool(correct_adopt and delivered_any_candidate and not delivered_any_strong)
            flags["F"] = bool(nonstrong_correct and delivered_same_region and len(called & {"trufor", "pim"}) >= 2)
            flags["E"] = bool(nonstrong_correct and not flags["F"])
            flags["I"] = bool(raw_hit_not_delivered)
            flags["J"] = bool(local_correct and local == "Tampered" and not (ev["cited_region_hit_gt"] and ev["citation_match_n"] > 0 and ev["citation_evidence_ids_valid"]))
            flags["K"] = bool((not correct_adopt) and uncalled_hit)
            flags["H"] = bool(local == "Uncertain" and not any_hit_delivered)
        else:  # unedited labeled
            flags["C"] = bool(delivered_any_candidate and local == "Not tampered")
            flags["D"] = bool(delivered_any_candidate and local == "Tampered")
            flags["H"] = bool(local == "Uncertain")
            flags["J"] = bool(local_correct and local == "Not tampered" and (len(ev["regions"]) > 0 or not ev["citation_evidence_ids_valid"]))
            flags["K"] = bool((not (local == "Not tampered")) and uncalled_hit)
            if local == "Not tampered" and not delivered_any_candidate:
                flags["N"] = True
            # if no hit notion for unedited? A-K A/B... false
        # primary type
        if edited:
            if flags["A"] and flags["F"]: primary = "F"
            elif flags["A"] and flags["E"]: primary = "E"
            elif flags["A"]: primary = "A"
            elif flags["G"]: primary = "G"
            elif flags["B"] and flags["I"]: primary = "I"
            elif flags["B"]: primary = "B"
            elif flags["J"]: primary = "J"
            elif flags["K"]: primary = "K"
            elif flags["H"]: primary = "H"
            else: primary = "unclassified_missed_edit"
        else:
            if flags["D"]: primary = "D"
            elif flags["C"]: primary = "C"
            elif flags["H"]: primary = "H"
            elif flags["J"]: primary = "J"
            elif flags["K"]: primary = "K"
            elif flags["N"]: primary = "N"
            elif local == "Not tampered": primary = "N"
            else: primary = "other"
    else:
        primary = "unlabeled_observation"
    # delivered candidate summary compact
    dc_summary = []
    for ent in ev["delivered_top"]:
        dc_summary.append({
            "candidate_id": ent["candidate_id"], "bbox": ent["bbox"], "sources": ent["sources"],
            "mean_response": ent["mean_response"], "reliability": ent["reliability"],
            "strong_any": ent["strong_any"], "strong_sources": ent["strong_sources"],
            "per_source": {e: {"bbox": d.get("bbox"), "mean_response": d.get("mean_response"),
                               "reliability": d.get("reliability"), "strong": d.get("strong"),
                               "evidence_id": d.get("evidence_id")}
                           for e, d in ent["per_source"].items()},
            "hit_gt": ent.get("hit_gt"), "adopted_as_tampered": ent.get("adopted_as_tampered"),
            "token_sources": ent.get("token_sources"),
        })
    row = {
        "arm": arm_name, "primary_arm": bool(primary_arm), "set_name": set_name,
        **{k: sample.get(k) for k in ["sample_id", "subset", "dataset", "content_class", "base_type",
                                      "manipulation_type", "source_group", "truth_overall", "truth_local",
                                      "edited", "eligible_labeled", "in_cross80_primary", "resized"]},
        "verdict": verdict, "local_manipulation": local,
        "overall_correct": overall_correct, "local_correct": local_correct,
        "local_uncertain": bool(local == "Uncertain"), "local_tampered": bool(local == "Tampered"),
        "called_experts": sorted(called), "called_expert_n": len(called),
        "trufor_called": "trufor" in called, "pim_called": "pim" in called,
        "executed_order": rec.get("executed_order"), "first_tool": rec.get("first_tool"),
        "n_delivered_candidates": len(ev["delivered_top"]),
        "delivered_any_candidate": delivered_any_candidate,
        "delivered_any_strong": delivered_any_strong,
        "delivered_trufor_strong": delivered_trufor_strong,
        "delivered_pim_strong": delivered_pim_strong,
        "delivered_strong_hit": delivered_strong_hit,
        "delivered_any_strong_off_gt": delivered_any_strong_off_gt,
        "delivered_any_hit": delivered_any_hit,
        "delivered_raw_hit_any": delivered_raw_hit_any,
        "delivered_same_region_pair": delivered_same_region,
        "delivered_any_strong_same_region": bool(delivered_any_strong and delivered_same_region),
        "indep_trufor_hit": indep_hit["trufor"], "indep_pim_hit": indep_hit["pim"],
        "indep_trufor_strong_hit": indep_strong_hit["trufor"], "indep_pim_strong_hit": indep_strong_hit["pim"],
        "indep_trufor_strong_any": indep_strong_any["trufor"], "indep_pim_strong_any": indep_strong_any["pim"],
        "delivered_trufor_hit": delivered_hit_raw["trufor"], "delivered_pim_hit": delivered_hit_raw["pim"],
        "raw_hit_not_delivered": raw_hit_not_delivered,
        "uncalled_experts": uncalled, "uncalled_hit_experts": uncalled_hit,
        "uncalled_strong_experts": uncalled_strong,
        "n_cited_regions": ev["n_cited_regions"], "cited_region_hit_gt": ev["cited_region_hit_gt"],
        "cited_region_hit_any_mask_iou_ge_0.1": ev["cited_region_hit_any_mask_iou_ge_0.1"],
        "cited_bbox_iou_gt_max": ev["cited_bbox_iou_gt_max"],
        "citation_match_n": ev["citation_match_n"], "citation_match_rate": ev["citation_match_rate"],
        "citation_evidence_ids_valid": ev["citation_evidence_ids_valid"],
        "correct_tampered_adoption": correct_adopt,
        "suspicious_regions": ev["regions"], "cited_regions": ev["cited"],
        **{f"flag_{k}": flags[k] for k in flags},
        "primary_type": primary,
        "evidence_check_status": rec.get("evidence_check_status"),
        "report": rec.get("report"), "reasoning": rec.get("reasoning"), "synthesis": rec.get("synthesis"),
        "trace_path": rec.get("trace_path"), "delivered_candidates_summary": dc_summary,
        "raw_match_n": len(match),
        "raw_match_keys": sorted(f"{e}:{r['component_id']}" for e, r in
                                 [(k[0], {"component_id": k[1]}) for k in match]),
        "raw_hit_not_delivered_n": len(raw_hit_not_delivered),
    }
    return row, enrichment


def enrich_candidates(rows_manifest: List[dict], cand_t: List[dict], cand_p: List[dict],
                      arm_rows: List[dict], enrichments: Dict[str, Dict[str, dict]]):
    """Write primary-arm delivery/adoption fields back to candidate metrics rows."""
    by_sample_t = defaultdict(list); by_sample_p = defaultdict(list)
    for r in cand_t: by_sample_t[r["sample_id"]].append(r)
    for r in cand_p: by_sample_p[r["sample_id"]].append(r)
    # primary arm mapping by sample
    primary_recs = {"orig60": "orig60_A1Fix", "cross80": "cross80_B1_A1Fix"}
    enrich_by_sid = {}
    for arm, rows in enrichments.items():
        for sid, emap in rows.items():
            enrich_by_sid[(arm, sid)] = emap
    for r in cand_t + cand_p:
        sid = r["sample_id"]
        if sid not in {x["sample_id"] for x in rows_manifest}:
            continue
        smap = next((x for x in rows_manifest if x["sample_id"] == sid), None)
        if smap is None: continue
        p_arm = primary_recs.get(smap["set_name"])
        r["primary_arm"] = p_arm
        if p_arm:
            emap = enrich_by_sid.get((p_arm, sid), {})
            key = (r["expert"], r["component_id"])
            info = emap.get(key)
            r["delivered_primary"] = bool(info)
            if info:
                r["adopted_primary"] = bool(info.get("adopted_primary"))
                r["correct_adoption_primary"] = bool(info.get("adopted_primary") and smap["edited"] and bval(r.get("hit_bbox_ge_0.1")))
                r["delivered_candidate_ids"] = info.get("candidate_ids")
                r["delivered_evidence_ids"] = info.get("evidence_ids")
            else:
                r["adopted_primary"] = False
                r["correct_adoption_primary"] = False
            r["mllm_adoption_available"] = bool(info)
        else:
            r["delivered_primary"] = False; r["adopted_primary"] = False
            r["correct_adoption_primary"] = False; r["mllm_adoption_available"] = False
    return cand_t, cand_p


def agent_local_metrics(rows: List[dict], scope_ids: List[str], subset_label: str) -> dict:
    ids = set(scope_ids)
    sub = [r for r in rows if r["sample_id"] in ids and r.get("eligible_labeled")]
    y_true = [1 if r["truth_local"] == "Tampered" else 0 for r in sub]
    y_pred = [1 if r["local_manipulation"] == "Tampered" else 0 for r in sub]
    bm = M.binary_metrics(y_true, y_pred)
    unc_e = sum(1 for r in sub if r["truth_local"] == "Tampered" and r["local_manipulation"] == "Uncertain")
    unc_u = sum(1 for r in sub if r["truth_local"] == "Not tampered" and r["local_manipulation"] == "Uncertain")
    correct_label = sum(1 for r in sub if r["local_correct"])
    correct_label_overall = sum(1 for r in sub if r["overall_correct"])
    pred_t = [r for r in sub if r["local_manipulation"] == "Tampered"]
    loc_hit_t = sum(1 for r in pred_t if r["cited_region_hit_gt"])
    return {
        "method": subset_label, "n": len(sub), "edited_n": sum(y_true), "unedited_n": len(y_true) - sum(y_true),
        **bm,
        "uncertain_edited": unc_e, "uncertain_unedited": unc_u,
        "abstention_rate": round((unc_e + unc_u) / len(sub), 6) if sub else None,
        "coverage": round((len(sub) - unc_e - unc_u) / len(sub), 6) if sub else None,
        "local_label_correct_n": correct_label,
        "local_label_correct_rate": round(correct_label / len(sub), 6) if sub else None,
        "overall_correct_n": correct_label_overall,
        "overall_correct_rate": round(correct_label_overall / len(sub), 6) if sub else None,
        "predicted_tampered_n": len(pred_t),
        "localization_hit_n_among_tampered": loc_hit_t,
        "localization_hit_rate_among_predicted_tampered": round(loc_hit_t / len(pred_t), 6) if pred_t else None,
        "both_label_and_localization_correct_n": sum(1 for r in sub if r["local_correct"] and (r["local_manipulation"] != "Tampered" or r["cited_region_hit_gt"]) and r["local_manipulation"] != "Uncertain"),
    }


def rule_prediction(sid: str, rule: str, cand_by_sid: Dict[str, List[dict]], tr_img: Dict[str, dict], sample: dict):
    """Return (positive, trigger bbox, hit_bbox_0.1, mask_iou) for fixed independent-cache rules."""
    tc = sorted(cand_by_sid.get(sid, []), key=lambda r: r.get("rank_in_expert") or 999)
    trow = [r for r in tc if r["expert"] == "trufor"]
    prow = [r for r in tc if r["expert"] == "pim"]
    md = M.mask_for_sample(sample)
    def hit_bbox(bbox):
        if md is None or not bbox: return False, None
        width, height, gmask, gt_bbox = md
        y0, x0, y1, x1 = [float(x) for x in bbox]
        py0 = max(0, min(height - 1, int(round(y0 / 1000 * height))))
        px0 = max(0, min(width - 1, int(round(x0 / 1000 * width))))
        py1 = max(py0 + 1, min(height, int(round(y1 / 1000 * height))))
        px1 = max(px0 + 1, min(width, int(round(x1 / 1000 * width))))
        return M._bbox_iou_pixels([py0, px0, py1, px1], gt_bbox) >= 0.1, None
    if rule == "trufor_image_score_ge_0.5":
        img = tr_img.get(sid, {})
        if (fval(img.get("trufor_image_score")) or 0) >= 0.5:
            trig = trow[0] if trow else None
            return True, (trig["bbox_normalized_1000"] if trig else None), (bval(trig.get("hit_bbox_ge_0.1")) if trig else False), (trig.get("mask_iou_gt") if trig else None)
        return False, None, False, None
    if rule == "trufor_strong":
        trig = next((r for r in trow if bval(r.get("strong_candidate"))), None)
    elif rule == "pim_strong":
        trig = next((r for r in prow if bval(r.get("strong_candidate"))), None)
    elif rule == "trufor_or_pim_strong":
        trig = next((r for r in tc if bval(r.get("strong_candidate"))), None)
    elif rule == "trufor_and_pim_strong_anywhere":
        tstrong = any(bval(r.get("strong_candidate")) for r in trow)
        pstrong = any(bval(r.get("strong_candidate")) for r in prow)
        trig = next((r for r in tc if bval(r.get("strong_candidate"))), None) if (tstrong and pstrong) else None
    elif rule == "dual_same_region_any":
        # use spatial relation from candidate bbox/masks? We don't have raw masks here; spatial CSV later
        return None, None, None, None
    else:
        return False, None, False, None
    if trig is None:
        return False, None, False, None
    return True, trig["bbox_normalized_1000"], bval(trig.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")


def evaluate_binary_rule_local(rule_rows: List[Tuple[int, int, bool]]) -> dict:
    """rows: (truth_local_edited_int, pred_positive_int, loc_hit_bool)."""
    y_true = [r[0] for r in rule_rows]; y_pred = [r[1] for r in rule_rows]
    bm = M.binary_metrics(y_true, y_pred)
    pred_n = sum(y_pred); loc_hit = sum(1 for r in rule_rows if r[1] and r[2])
    tp_hit = sum(1 for r in rule_rows if r[0] and r[1] and r[2])
    return {**bm, "predicted_positive_n": pred_n,
            "localization_hit_n_among_predicted": loc_hit,
            "localization_hit_rate_among_predicted": round(loc_hit / pred_n, 6) if pred_n else None,
            "both_label_and_loc_correct_n": sum(1 for r in rule_rows if (r[0] == r[1]) and (not r[1] or r[2])),
            "both_label_and_loc_correct_rate": round(sum(1 for r in rule_rows if (r[0] == r[1]) and (not r[1] or r[2])) / len(rule_rows), 6) if rule_rows else None}


def compute_baselines(rows_manifest: List[dict], cand_all: List[dict], tr_img_rows: List[dict],
                      spatial_rows: List[dict], adoption_rows: List[dict], scopes: Dict[str, List[str]]) -> Tuple[List[dict], dict]:
    sample_by_sid = {s["sample_id"]: s for s in rows_manifest}
    tr_img = {r["sample_id"]: r for r in tr_img_rows}
    cand_by_sid = defaultdict(list)
    for r in cand_all: cand_by_sid[r["sample_id"]].append(r)
    sp_by_sid = defaultdict(list)
    for r in spatial_rows: sp_by_sid[r["sample_id"]].append(r)
    def spatial_rule(sid, mode):
        tc = {("trufor", r["component_id"]): r for r in cand_by_sid[sid] if r["expert"] == "trufor"}
        pc = {("pim", r["component_id"]): r for r in cand_by_sid[sid] if r["expert"] == "pim"}
        for sp in sp_by_sid.get(sid, []):
            if not bval(sp.get("same_region_actual_mask")):
                continue
            tr = tc.get(("trufor", sp["trufor_component_id"])); pr = pc.get(("pim", sp["pim_component_id"]))
            if tr is None or pr is None: continue
            if mode == "any":
                trig = tr if (tr.get("rank_score") or 0) >= (pr.get("rank_score") or 0) else pr
                return True, trig["bbox_normalized_1000"], bval(trig.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")
            if mode == "with_strong" and (bval(tr.get("strong_candidate")) or bval(pr.get("strong_candidate"))):
                trig = tr if bval(tr.get("strong_candidate")) else pr
                return True, trig["bbox_normalized_1000"], bval(tr.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")
            if mode == "both_nonstrong" and (not bval(tr.get("strong_candidate"))) and (not bval(pr.get("strong_candidate"))):
                trig = tr if (tr.get("rank_score") or 0) >= (pr.get("rank_score") or 0) else pr
                return True, trig["bbox_normalized_1000"], bval(trig.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")
        return False, None, False, None
    rules = ["trufor_image_score_ge_0.5", "trufor_strong", "pim_strong", "trufor_or_pim_strong",
             "trufor_and_pim_strong_anywhere", "dual_same_region_any", "dual_same_region_with_strong",
             "dual_same_region_both_nonstrong"]
    out_rows = []
    for scope in ["orig60", "hist200", "cross80_primary76", "combined336"]:
        sids = scopes[scope]
        for rule in rules:
            rr = []
            for sid in sids:
                s = sample_by_sid[sid]
                expanded = rule.replace("dual_same_region_any", "dual_same_region_any")
                if rule in ("dual_same_region_any", "dual_same_region_with_strong", "dual_same_region_both_nonstrong"):
                    mode = {"dual_same_region_any": "any", "dual_same_region_with_strong": "with_strong", "dual_same_region_both_nonstrong": "both_nonstrong"}[rule]
                    pos, bbox, hit, miou = spatial_rule(sid, mode)
                else:
                    pos, bbox, hit, miou = rule_prediction(sid, rule, cand_by_sid, tr_img, s)
                rr.append((1 if s["truth_local"] == "Tampered" else 0, 1 if pos else 0, bool(hit)))
            bm = evaluate_binary_rule_local(rr)
            out_rows.append({"scope": scope, "rule": rule, "family": "fixed_dual_or_expert_rule",
                             "n": len(rr), "edited_n": sum(x[0] for x in rr),
                             "unedited_n": len(rr) - sum(x[0] for x in rr), **bm})
    # Agent actual / same-evidence rules on arms
    by_arm = defaultdict(list)
    for r in adoption_rows: by_arm[r["arm"]].append(r)
    arm_scopes = [
        ("orig60_A1Fix", "orig60", "orig60_A1Fix"),
        ("orig60_A0_mainref", "orig60", "orig60_A0_mainref"),
        ("cross80_B1_A1Fix", "cross80_primary76", "cross80_B1_A1Fix"),
        ("cross80_B0_main", "cross80_primary76", "cross80_B0_main"),
    ]
    for arm, scope, armkey in arm_scopes:
        arm_rows = by_arm.get(armkey, [])
        ids = set(scopes[scope])
        sub = [r for r in arm_rows if r["sample_id"] in ids and r.get("eligible_labeled")]
        # actual agent metrics
        am = agent_local_metrics(arm_rows, scopes[scope], f"agent_actual::{arm}")
        out_rows.append({"scope": scope, "rule": f"agent_actual::{arm}", "family": "agent_actual",
                         "n": am["n"], "edited_n": am["edited_n"], "unedited_n": am["unedited_n"],
                         **{k: am.get(k) for k in ["tp", "fp", "fn", "tn", "precision", "recall", "f1",
                                                   "fpr", "specificity", "accuracy", "balanced_accuracy",
                                                   "predicted_positive_n"] if k in am},
                         "predicted_positive_n": am.get("predicted_tampered_n", am.get("predicted_positive_n")),
                         "local_label_correct_n": am.get("local_label_correct_n"),
                         "local_label_correct_rate": am.get("local_label_correct_rate"),
                         "localization_hit_n_among_predicted": am.get("localization_hit_n_among_tampered"),
                         "localization_hit_rate_among_predicted": am.get("localization_hit_rate_among_predicted_tampered"),
                         "both_label_and_loc_correct_n": am.get("both_label_and_localization_correct_n"),
                         "both_label_and_loc_correct_rate": (round(am["both_label_and_localization_correct_n"] / am["n"], 6) if am["n"] else None),
                         "abstention_rate": am.get("abstention_rate"), "coverage": am.get("coverage"),
                         "overall_correct_rate": am.get("overall_correct_rate")})
        # actual-agent same-evidence strong rules: only use delivered strong flags from arm rows
        for rule_name, pred_fn in [
            ("called_delivered_any_strong", lambda r: r["delivered_any_strong"]),
            ("called_delivered_trufor_strong", lambda r: r["delivered_trufor_strong"]),
            ("called_delivered_pim_strong", lambda r: r["delivered_pim_strong"]),
            ("called_delivered_strong_hit_gt", lambda r: r["delivered_strong_hit"]),
        ]:
            rr = []
            for r in sub:
                pos = bool(pred_fn(r))
                loc_hit = bool(r["cited_region_hit_gt"]) if pos else False
                # for rule localization: use delivered candidate hit? if pos as strong, rule would cite strong candidate; use any strong hit vs any strong off?
                if rule_name == "called_delivered_strong_hit_gt":
                    # oracle-like referencing on-GT strong; not a pure runtime rule (uses GT); name marked
                    loc_hit = bool(r["delivered_strong_hit"])
                rr.append((1 if r["truth_local"] == "Tampered" else 0, 1 if pos else 0, loc_hit))
            bm = evaluate_binary_rule_local(rr)
            out_rows.append({"scope": scope, "rule": f"{rule_name}::{arm}", "family": "agent_same_delivered_evidence",
                             "n": len(rr), "edited_n": sum(x[0] for x in rr),
                             "unedited_n": len(rr) - sum(x[0] for x in rr), **bm,
                             "note": "rule uses only the experts/candidates actually delivered in this arm; strong_hit variant uses GT to mark localization (not a pure runtime rule)"})
    # paired current combined scope 136
    current_ids = [r["sample_id"] for r in adoption_rows if r["arm"] in ("orig60_A1Fix", "cross80_B1_A1Fix")
                   and r.get("eligible_labeled") and (r.get("set_name") != "cross80" or r.get("in_cross80_primary"))]
    current_ids = sorted(set(current_ids))
    am = agent_local_metrics([r for r in adoption_rows if r["arm"] in ("orig60_A1Fix", "cross80_B1_A1Fix")],
                             current_ids, "agent_actual::current_A1Fix60_plus_B1_primary76")
    out_rows.append({"scope": "current_primary136", "rule": "agent_actual::current_A1Fix60_plus_B1_primary76",
                     "family": "agent_actual", "n": am["n"], "edited_n": am["edited_n"], "unedited_n": am["unedited_n"],
                     **{k: am.get(k) for k in ["tp", "fp", "fn", "tn", "precision", "recall", "f1",
                                               "fpr", "specificity", "accuracy", "balanced_accuracy"]},
                     "predicted_positive_n": am.get("predicted_tampered_n"),
                     "local_label_correct_n": am.get("local_label_correct_n"),
                     "local_label_correct_rate": am.get("local_label_correct_rate"),
                     "localization_hit_n_among_predicted": am.get("localization_hit_n_among_tampered"),
                     "localization_hit_rate_among_predicted": am.get("localization_hit_rate_among_predicted_tampered"),
                     "both_label_and_loc_correct_n": am.get("both_label_and_localization_correct_n"),
                     "both_label_and_loc_correct_rate": (round(am["both_label_and_localization_correct_n"] / am["n"], 6) if am["n"] else None),
                     "abstention_rate": am.get("abstention_rate"), "coverage": am.get("coverage"),
                     "overall_correct_rate": am.get("overall_correct_rate")})
    # fixed rules on current136 sample set for direct comparison
    for rule in rules:
        rr = []
        for sid in current_ids:
            s = sample_by_sid[sid]
            if rule in ("dual_same_region_any", "dual_same_region_with_strong", "dual_same_region_both_nonstrong"):
                pos, bbox, hit, miou = spatial_rule(sid, {"dual_same_region_any": "any", "dual_same_region_with_strong": "with_strong", "dual_same_region_both_nonstrong": "both_nonstrong"}[rule])
            else:
                pos, bbox, hit, miou = rule_prediction(sid, rule, cand_by_sid, tr_img, s)
            rr.append((1 if s["truth_local"] == "Tampered" else 0, 1 if pos else 0, bool(hit)))
        bm = evaluate_binary_rule_local(rr)
        out_rows.append({"scope": "current_primary136", "rule": f"fixed_full_evidence::{rule}",
                         "family": "fixed_full_evidence", "n": len(rr), "edited_n": sum(x[0] for x in rr),
                         "unedited_n": len(rr) - sum(x[0] for x in rr), **bm})
    return out_rows, {}


def build_mllm_contribution(adoption_rows: List[dict], cand_t: List[dict], cand_p: List[dict],
                           baselines: List[dict], simple_rows: List[dict]) -> dict:
    """Compute primary MLLM contribution + threshold-dependence + net gain vs baselines."""
    prim = [r for r in adoption_rows if r["primary_arm"] and r.get("eligible_labeled")]
    prim_edit = [r for r in prim if r["edited"]]
    prim_unedit = [r for r in prim if not r["edited"]]
    # correction: primary_arm on cross80 includes only primary76 labeled (CORD excluded by eligible_labeled)
    counts = {}
    for arm in ["orig60_A1Fix", "orig60_A0_mainref", "cross80_B1_A1Fix", "cross80_B0_main"]:
        rows = [r for r in adoption_rows if r["arm"] == arm and r.get("eligible_labeled")]
        if arm.startswith("cross80"):
            rows = [r for r in rows if r.get("in_cross80_primary")]
        counts[arm] = {
            "n": len(rows), "edited_n": sum(1 for r in rows if r["edited"]),
            "unedited_n": sum(1 for r in rows if not r["edited"]),
            "local_label_correct_n": sum(1 for r in rows if r["local_correct"]),
            "overall_correct_n": sum(1 for r in rows if r["overall_correct"]),
            "primary_type_counts": dict(Counter(r["primary_type"] for r in rows)),
            "flag_counts": {k: sum(1 for r in rows if r.get(f"flag_{k}")) for k in list("ABCDEFGHIJK") + ["N"]},
            "called_expert_counts": dict(Counter(",".join(r["called_experts"] or []) for r in rows)),
            "pim_called_n": sum(1 for r in rows if r["pim_called"]),
            "trufor_called_n": sum(1 for r in rows if r["trufor_called"]),
        }
    # primary combined (A1Fix60 + B1 primary76)
    prim_primary_arms = [r for r in adoption_rows if r["arm"] in ("orig60_A1Fix", "cross80_B1_A1Fix")
                         and r.get("eligible_labeled") and (r.get("set_name") != "cross80" or r.get("in_cross80_primary"))]
    p_edit = [r for r in prim_primary_arms if r["edited"]]
    p_unedit = [r for r in prim_primary_arms if not r["edited"]]
    flag_counts = {k: sum(1 for r in prim_primary_arms if r.get(f"flag_{k}")) for k in list("ABCDEFGHIJK") + ["N"]}
    type_counts = dict(Counter(r["primary_type"] for r in prim_primary_arms))
    # threshold reliance on primary arms
    def frac(num, den): return round(num / den, 6) if den else None
    strong_exists = [r for r in prim_primary_arms if r["delivered_any_strong"]]
    no_strong = [r for r in prim_primary_arms if not r["delivered_any_strong"]]
    strong_hit = [r for r in prim_primary_arms if r["delivered_strong_hit"]]
    strong_off = [r for r in prim_primary_arms if r["delivered_any_strong_off_gt"]]
    nonstrong_hit = [r for r in prim_primary_arms if (not r["delivered_any_strong"]) and r["delivered_raw_hit_any"]]
    nonstrong_miss = [r for r in prim_primary_arms if (not r["delivered_any_strong"]) and not r["delivered_raw_hit_any"]]
    text_not_strong = [r for r in prim_primary_arms if re.search(r"未达到?强|非强候选|不属于强候选|未达强档|not\s+strong|below\s+strong", (str(r.get("report") or "") + " " + str(r.get("reasoning") or "")), re.I)]
    text_not_strong_abstain = [r for r in text_not_strong if r["local_manipulation"] in ("Uncertain", "Not tampered")]
    nonstrong_correct = [r for r in prim_primary_arms if (not r["delivered_any_strong"]) and r["local_manipulation"] == "Tampered" and r["cited_region_hit_gt"] and r.get("local_correct")]
    apparent_correct_wrong_citation = [r for r in prim_primary_arms if (r.get("local_correct") or r.get("overall_correct")) and (r.get("flag_J") or (r["local_manipulation"] == "Tampered" and not r["citation_evidence_ids_valid"]))]
    # near threshold from candidate rows (primary arms sample union)
    prim_sids = {r["sample_id"] for r in prim_primary_arms}
    def cand_near(exp, lo_r, hi_r, lo_c=None, hi_c=None):
        out = []
        for r in (cand_t if exp == "trufor" else cand_p):
            if r["sample_id"] not in prim_sids or not bval(r.get("delivered_primary")):
                continue
            mr = fval(r.get("mean_response"))
            if mr is None or not (lo_r <= mr < hi_r): continue
            if lo_c is not None:
                rel = fval(r.get("reliability_mean"))
                if rel is None or not (lo_c <= rel < hi_c): continue
            out.append(r)
        n = len(out); adopted = sum(1 for r in out if bval(r.get("adopted_primary")))
        correct = sum(1 for r in out if bval(r.get("correct_adoption_primary")))
        return {"n_delivered": n, "adopted_n": adopted, "adopted_rate": frac(adopted, n),
                "correct_adoption_n": correct, "correct_adoption_rate": frac(correct, n)}
    threshold_dependence = {
        "scope": "primary current arms A1Fix60 + B1_cross80_primary76 labeled",
        "n_samples": len(prim_primary_arms), "edited_n": len(p_edit), "unedited_n": len(p_unedit),
        "strong_candidate_exists": {"n": len(strong_exists), "local_tampered_n": sum(1 for r in strong_exists if r["local_manipulation"] == "Tampered"),
                                     "local_tampered_rate": frac(sum(1 for r in strong_exists if r["local_manipulation"] == "Tampered"), len(strong_exists)),
                                     "not_tampered_n": sum(1 for r in strong_exists if r["local_manipulation"] == "Not tampered"),
                                     "uncertain_n": sum(1 for r in strong_exists if r["local_manipulation"] == "Uncertain")},
        "no_strong_candidate": {"n": len(no_strong), "local_tampered_n": sum(1 for r in no_strong if r["local_manipulation"] == "Tampered"),
                                "local_tampered_rate": frac(sum(1 for r in no_strong if r["local_manipulation"] == "Tampered"), len(no_strong))},
        "strong_candidate_hit_true_location": {"n": len(strong_hit),
                                               "wrong_reject_local_not_tampered_or_uncertain_n": sum(1 for r in strong_hit if r["local_manipulation"] != "Tampered"),
                                               "wrong_reject_rate_not_tampered_or_uncertain": frac(sum(1 for r in strong_hit if r["local_manipulation"] != "Tampered"), len(strong_hit)),
                                               "correct_adoption_n": sum(1 for r in strong_hit if r.get("correct_tampered_adoption")),
                                               "correct_adoption_rate": frac(sum(1 for r in strong_hit if r.get("correct_tampered_adoption")), len(strong_hit)),
                                               "not_tampered_rate": frac(sum(1 for r in strong_hit if r["local_manipulation"] == "Not tampered"), len(strong_hit)),
                                               "uncertain_rate": frac(sum(1 for r in strong_hit if r["local_manipulation"] == "Uncertain"), len(strong_hit))},
        "strong_candidate_not_hit_gt": {"n": len(strong_off),
                                        "correct_reject_not_tampered_n": sum(1 for r in strong_off if r["local_manipulation"] == "Not tampered"),
                                        "correct_reject_not_tampered_rate": frac(sum(1 for r in strong_off if r["local_manipulation"] == "Not tampered"), len(strong_off)),
                                        "not_tampered_or_uncertain_n": sum(1 for r in strong_off if r["local_manipulation"] in ("Not tampered", "Uncertain")),
                                        "not_tampered_or_uncertain_rate": frac(sum(1 for r in strong_off if r["local_manipulation"] in ("Not tampered", "Uncertain")), len(strong_off)),
                                        "local_tampered_wrong_accept_n": sum(1 for r in strong_off if r["local_manipulation"] == "Tampered")},
        "nonstrong_delivered_hit_gt": {"n": len(nonstrong_hit),
                                        "correct_adoption_n": sum(1 for r in nonstrong_hit if r["local_manipulation"] == "Tampered" and r["cited_region_hit_gt"] and r.get("local_correct")),
                                        "correct_adoption_rate": frac(sum(1 for r in nonstrong_hit if r["local_manipulation"] == "Tampered" and r["cited_region_hit_gt"] and r.get("local_correct")), len(nonstrong_hit)),
                                        "local_tampered_rate": frac(sum(1 for r in nonstrong_hit if r["local_manipulation"] == "Tampered"), len(nonstrong_hit))},
        "nonstrong_delivered_no_hit_gt": {"n": len(nonstrong_miss),
                                          "wrong_accept_local_tampered_n": sum(1 for r in nonstrong_miss if r["local_manipulation"] == "Tampered"),
                                          "wrong_accept_rate": frac(sum(1 for r in nonstrong_miss if r["local_manipulation"] == "Tampered"), len(nonstrong_miss))},
        "explicit_not_strong_text": {"samples_mentioning_n": len(text_not_strong),
                                     "then_uncertain_or_not_tampered_n": len(text_not_strong_abstain),
                                     "then_uncertain_or_not_tampered_rate": frac(len(text_not_strong_abstain), len(text_not_strong))},
        "correct_tampered_without_strong_delivered": {"n": len(nonstrong_correct), "sample_ids": [r["sample_id"] for r in nonstrong_correct]},
        "apparent_correct_but_citation_or_evidence_wrong": {"n": len(apparent_correct_wrong_citation), "sample_ids": [r["sample_id"] for r in apparent_correct_wrong_citation]},
        "near_threshold_delivered_candidate_adoption": {
            "trufor_mean_0.70_0.75": cand_near("trufor", 0.70, 0.75),
            "trufor_mean_0.75_0.80": cand_near("trufor", 0.75, 0.80),
            "trufor_mean_0.70_0.75_rel_ge_0.60": cand_near("trufor", 0.70, 0.75, 0.60, 1.01),
            "trufor_mean_0.75_0.80_rel_0.55_0.60": cand_near("trufor", 0.75, 0.80, 0.55, 0.60),
            "trufor_mean_0.75_0.80_rel_ge_0.60": cand_near("trufor", 0.75, 0.80, 0.60, 1.01),
            "trufor_rel_0.55_0.60_mean_ge_0.75": cand_near("trufor", 0.75, 1.01, 0.55, 0.60),
            "trufor_rel_0.60_0.65_mean_ge_0.75": cand_near("trufor", 0.75, 1.01, 0.60, 0.65),
            "pim_mean_0.80_0.90": cand_near("pim", 0.80, 0.90),
            "pim_mean_0.90_1.01": cand_near("pim", 0.90, 1.01),
        },
        "note": "adoption flags only for actually delivered candidates; strong = existing candidate_policy own-region thresholds; no GT is used by model rules; correct_adoption/correct_reject here are descriptive offline labels.",
    }
    # net gain/loss vs selected fixed rules on current136 (label and label+loc)
    sample_by_sid = {r["sample_id"]: r for r in prim_primary_arms}
    roles = {r["sample_id"]: r for r in prim_primary_arms}
    # Build rule predictions cache from simple_rows? recompute from baseline rows not detailed; we'll compare using newly computed helper passed? We'll accept simple_rows not needed; compute using cands here.
    tr_img = {}
    cand_by_sid = defaultdict(list)
    for r in cand_t + cand_p: cand_by_sid[r["sample_id"]].append(r)
    sample_meta = {r["sample_id"]: r for r in prim_primary_arms}
    # get raw sample info from cand rows? use sample_meta lacks path/mask_path; load manifest
    manifest = M.build_manifest()
    smap = {s["sample_id"]: s for s in manifest}
    # spatial by sample from dual CSV? cannot easily; use candidate rows lack spatial; load spatial CSV
    spatial_rows = []
    sp_path = OUT / "dual_expert_spatial_analysis.csv"
    if sp_path.exists():
        for r in read_csv(sp_path):
            r["same_region_actual_mask"] = bval(r.get("same_region_actual_mask"))
            spatial_rows.append(r)
    sp_by_sid = defaultdict(list)
    for r in spatial_rows: sp_by_sid[r["sample_id"]].append(r)
    # need tr_img rows: load trufor_image_metrics typed? just read trufor score from JSON pipeline; load CSV map
    tr_img_rows = read_csv(OUT / "trufor_image_metrics.csv")
    tr_img = {r["sample_id"]: r for r in tr_img_rows}
    def rule_for_sid(sid, rule):
        s = smap[sid]
        if rule in ("dual_same_region_any", "dual_same_region_with_strong", "dual_same_region_both_nonstrong"):
            # inline spatial from spatial_rows
            tc = {r["component_id"]: r for r in cand_by_sid[sid] if r["expert"] == "trufor"}
            pc = {r["component_id"]: r for r in cand_by_sid[sid] if r["expert"] == "pim"}
            for sp in sp_by_sid.get(sid, []):
                if not sp.get("same_region_actual_mask"): continue
                tr = tc.get(sp["trufor_component_id"]); pr = pc.get(sp["pim_component_id"])
                if tr is None or pr is None: continue
                if rule == "dual_same_region_any":
                    trig = tr if (tr.get("rank_score") or 0) >= (pr.get("rank_score") or 0) else pr
                    return True, trig.get("bbox_normalized_1000"), bval(trig.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")
                if rule == "dual_same_region_with_strong" and (bval(tr.get("strong_candidate")) or bval(pr.get("strong_candidate"))):
                    trig = tr if bval(tr.get("strong_candidate")) else pr
                    return True, trig.get("bbox_normalized_1000"), bval(trig.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")
                if rule == "dual_same_region_both_nonstrong" and not bval(tr.get("strong_candidate")) and not bval(pr.get("strong_candidate")):
                    trig = tr if (tr.get("rank_score") or 0) >= (pr.get("rank_score") or 0) else pr
                    return True, trig.get("bbox_normalized_1000"), bval(trig.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")
            return False, None, False, None
        # others no spatial
        if rule == "trufor_image_score_ge_0.5":
            img = tr_img.get(sid, {})
            if (fval(img.get("trufor_image_score")) or 0) >= 0.5:
                tc = sorted([r for r in cand_by_sid[sid] if r["expert"] == "trufor"], key=lambda r: r.get("rank_in_expert") or 999)
                trig = tc[0] if tc else None
                return True, (trig.get("bbox_normalized_1000") if trig else None), (bval(trig.get("hit_bbox_ge_0.1")) if trig else False), (trig.get("mask_iou_gt") if trig else None)
            return False, None, False, None
        tc = sorted(cand_by_sid.get(sid, []), key=lambda r: r.get("rank_in_expert") or 999)
        trow = [r for r in tc if r["expert"] == "trufor"]; prow = [r for r in tc if r["expert"] == "pim"]
        if rule == "trufor_strong":
            trig = next((r for r in trow if bval(r.get("strong_candidate"))), None)
        elif rule == "pim_strong":
            trig = next((r for r in prow if bval(r.get("strong_candidate"))), None)
        elif rule == "trufor_or_pim_strong":
            trig = next((r for r in tc if bval(r.get("strong_candidate"))), None)
        elif rule == "trufor_and_pim_strong_anywhere":
            ts = any(bval(r.get("strong_candidate")) for r in trow); ps = any(bval(r.get("strong_candidate")) for r in prow)
            trig = next((r for r in tc if bval(r.get("strong_candidate"))), None) if ts and ps else None
        else:
            trig = None
        if trig is None: return False, None, False, None
        return True, trig.get("bbox_normalized_1000"), bval(trig.get("hit_bbox_ge_0.1")), trig.get("mask_iou_gt")
    net_vs = {}
    rules_compare = ["trufor_image_score_ge_0.5", "trufor_strong", "pim_strong", "trufor_or_pim_strong",
                     "trufor_and_pim_strong_anywhere", "dual_same_region_any", "dual_same_region_with_strong"]
    for rule in rules_compare:
        label_gain = []; label_loss = []; both_gain = []; both_loss = []
        for sid, r in roles.items():
            truth_edited = 1 if r["truth_local"] == "Tampered" else 0
            pos, bbox, hit, miou = rule_for_sid(sid, rule)
            rule_pred = 1 if pos else 0
            agent_pred = 1 if r["local_manipulation"] == "Tampered" else 0
            agent_label_ok = (agent_pred == truth_edited) and r["local_manipulation"] != "Uncertain"
            rule_label_ok = (rule_pred == truth_edited)
            agent_both = bool(agent_label_ok and (agent_pred == 0 or r["cited_region_hit_gt"]))
            rule_both = bool(rule_label_ok and (rule_pred == 0 or hit))
            if agent_label_ok and not rule_label_ok: label_gain.append(sid)
            if rule_label_ok and not agent_label_ok: label_loss.append(sid)
            if agent_both and not rule_both: both_gain.append(sid)
            if rule_both and not agent_both: both_loss.append(sid)
        net_vs[rule] = {
            "label_only": {"gain_n": len(label_gain), "loss_n": len(label_loss), "net_gain": len(label_gain) - len(label_loss),
                           "gain_ids": label_gain, "loss_ids": label_loss},
            "label_plus_localization": {"gain_n": len(both_gain), "loss_n": len(both_loss), "net_gain": len(both_gain) - len(both_loss),
                                        "gain_ids": both_gain, "loss_ids": both_loss},
        }
    # historical 200 agent supplementary (old versions; single-listed)
    hist = {}
    hist_manifest = {s["sample_id"]: s for s in manifest if s["set_name"] == "hist200"}
    for arm_letter in ("A", "C", "D"):
        recs = {}
        for p in glob.glob(str(M.ROOT / f"sft_data/inference_acceleration_14166_20261221/{arm_letter}/batch*/records.json")):
            d = json.load(open(p)); rows_ = d if isinstance(d, list) else d.get("records", [])
            for r in rows_:
                if r.get("sample_id"): recs[str(r["sample_id"])] = r
        if not recs: continue
        yt, yp = [], []; loc_hits = 0; pred_t = 0; overall_correct = 0; local_correct = 0
        for sid, r in recs.items():
            s = hist_manifest.get(sid)
            if not s: continue
            truth = 1 if s["truth_local"] == "Tampered" else 0
            local = r.get("local_manipulation")
            pred = 1 if local == "Tampered" else 0
            yt.append(truth); yp.append(pred)
            if local == s["truth_local"]: local_correct += 1
            if r.get("verdict") == s["truth_overall"]: overall_correct += 1
            if pred:
                pred_t += 1
                md = M.mask_for_sample(s)
                hit = False
                if md is not None:
                    for reg in r.get("suspicious_regions") or []:
                        if isinstance(reg, dict):
                            rb = reg.get("bbox")
                            if isinstance(rb, list) and len(rb) == 4:
                                width, height, gmask, gt_bbox = md
                                py0 = max(0, min(height - 1, int(round(rb[0] / 1000 * height))))
                                px0 = max(0, min(width - 1, int(round(rb[1] / 1000 * width))))
                                py1 = max(py0 + 1, min(height, int(round(rb[2] / 1000 * height))))
                                px1 = max(px0 + 1, min(width, int(round(rb[3] / 1000 * width))))
                                if M._bbox_iou_pixels([py0, px0, py1, px1], gt_bbox) >= 0.1:
                                    hit = True; break
                loc_hits += hit
        bm = M.binary_metrics(yt, yp)
        hist[f"hist200_legacy_{arm_letter}"] = {
            "n": len(yt), **bm, "local_label_correct_n": local_correct,
            "local_label_correct_rate": round(local_correct / len(yt), 6) if yt else None,
            "overall_correct_n": overall_correct,
            "overall_correct_rate": round(overall_correct / len(yt), 6) if yt else None,
            "predicted_tampered_n": pred_t, "localization_hit_among_tampered": loc_hits,
            "localization_hit_rate_among_tampered": round(loc_hits / pred_t, 6) if pred_t else None,
            "note": "historical §14.166 inference-acceleration arm records; old runtime/prompt, NOT mixed with current A1-Fix60/B1-80 behavior statistics",
        }
    summary = {
        "schema": "mllm_contribution_summary_14195/1",
        "note": "Primary MLLM behavior = A1Fix60 + B1 cross80 primary76; A0/B0 paired main references shown separately; historical 200 legacy arms single-listed.",
        "arm_counts": counts,
        "primary_combined_A1Fix60_plus_B1primary76": {
            "n": len(prim_primary_arms), "edited_n": sum(1 for r in prim_primary_arms if r["edited"]),
            "unedited_n": sum(1 for r in prim_primary_arms if not r["edited"]),
            "primary_type_counts": type_counts,
            "flag_counts": flag_counts,
            "local_label_correct_n": sum(1 for r in prim_primary_arms if r["local_correct"]),
            "local_label_correct_rate": frac(sum(1 for r in prim_primary_arms if r["local_correct"]), len(prim_primary_arms)),
            "overall_correct_n": sum(1 for r in prim_primary_arms if r["overall_correct"]),
            "overall_correct_rate": frac(sum(1 for r in prim_primary_arms if r["overall_correct"]), len(prim_primary_arms)),
            "correct_tampered_adoption_n": sum(1 for r in prim_primary_arms if r["correct_tampered_adoption"]),
            "local_uncertain_n": sum(1 for r in prim_primary_arms if r["local_manipulation"] == "Uncertain"),
            "pim_called_n": sum(1 for r in prim_primary_arms if r["pim_called"]),
            "trufor_called_n": sum(1 for r in prim_primary_arms if r["trufor_called"]),
        },
        "threshold_dependence": threshold_dependence,
        "net_gain_vs_fixed_rules_current136": net_vs,
        "historical200_agent_supplement": hist,
        "abstention_observation": {
            "primary_type_H_reasonable_abstain_n": sum(1 for r in prim_primary_arms if r.get("flag_H")),
            "primary_type_H_edited_n": sum(1 for r in prim_primary_arms if r.get("flag_H") and r["edited"]),
            "primary_type_H_unedited_n": sum(1 for r in prim_primary_arms if r.get("flag_H") and not r["edited"]),
            "note": "H flag = Uncertain with no delivered expert hit (edited) or Uncertain on unedited; G flag separately = edited expert hit but Uncertain.",
        },
    }
    return summary


def build_domain_summary(rows_manifest: List[dict], cand_all: List[dict], tr_img_rows: List[dict],
                         adoption_rows: List[dict], scope_sets: Dict[str, List[str]]) -> List[dict]:
    by_sid = {s["sample_id"]: s for s in rows_manifest}
    cand_by_sid = defaultdict(list)
    for r in cand_all: cand_by_sid[r["sample_id"]].append(r)
    tr_img = {r["sample_id"]: r for r in str_img_rows(tr_img_rows)}
    prim_agent = {}
    for r in adoption_rows:
        if r["arm"] == "orig60_A1Fix" and r.get("set_name") == "orig60":
            prim_agent[r["sample_id"]] = r
        elif r["arm"] == "cross80_B1_A1Fix" and r.get("set_name") == "cross80" and r.get("in_cross80_primary"):
            prim_agent[r["sample_id"]] = r
    def agg(sids, dimension, value):
        subs = [by_sid[sid] for sid in sids if sid in by_sid and by_sid[sid]["eligible_labeled"]]
        if not subs: return None
        edited = [s for s in subs if s["edited"]]; unedited = [s for s in subs if not s["edited"]]
        def has_t_strong(sid):
            return any(r["expert"] == "trufor" and bval(r.get("strong_candidate")) for r in cand_by_sid[sid])
        def has_p_strong(sid):
            return any(r["expert"] == "pim" and bval(r.get("strong_candidate")) for r in cand_by_sid[sid])
        def has_t_hit(sid):
            return any(r["expert"] == "trufor" and bval(r.get("hit_bbox_ge_0.1")) for r in cand_by_sid[sid])
        def has_p_hit(sid):
            return any(r["expert"] == "pim" and bval(r.get("hit_bbox_ge_0.1")) for r in cand_by_sid[sid])
        t_strong = sum(1 for s in subs if has_t_strong(s["sample_id"]))
        p_strong = sum(1 for s in subs if has_p_strong(s["sample_id"]))
        t_strong_edit = sum(1 for s in edited if has_t_strong(s["sample_id"]))
        p_strong_edit = sum(1 for s in edited if has_p_strong(s["sample_id"]))
        t_strong_unedit = t_strong - t_strong_edit; p_strong_unedit = p_strong - p_strong_edit
        t_hit_edit = sum(1 for s in edited if has_t_hit(s["sample_id"]))
        p_hit_edit = sum(1 for s in edited if has_p_hit(s["sample_id"]))
        both_hit_edit = sum(1 for s in edited if has_t_hit(s["sample_id"]) and has_p_hit(s["sample_id"]))
        pim_only_hit = sum(1 for s in edited if (not has_t_hit(s["sample_id"])) and has_p_hit(s["sample_id"]))
        agent_rows = [prim_agent[s["sample_id"]] for s in subs if s["sample_id"] in prim_agent]
        agent_unsup = [r for r in agent_rows if r.get("eligible_labeled")]
        return {
            "dimension": dimension, "value": value, "n_labeled": len(subs),
            "edited_n": len(edited), "unedited_n": len(unedited),
            "n_valid_masks": sum(1 for s in edited if s.get("mask_valid")),
            "trufor_image_score_ge_0.5_n": sum(1 for s in subs if (fval(tr_img.get(s["sample_id"], {}).get("trufor_image_score")) or 0) >= 0.5),
            "trufor_strong_any_n": t_strong, "trufor_strong_edited_n": t_strong_edit,
            "trufor_strong_unedited_false_n": t_strong_unedit,
            "pim_strong_any_n": p_strong, "pim_strong_edited_n": p_strong_edit,
            "pim_strong_unedited_false_n": p_strong_unedit,
            "trufor_hit_edited_n": t_hit_edit, "pim_hit_edited_n": p_hit_edit,
            "both_experts_hit_edited_n": both_hit_edit, "pim_only_hit_edited_n": pim_only_hit,
            "agent_n": len(agent_unsup),
            "agent_local_correct_n": sum(1 for r in agent_unsup if r["local_correct"]),
            "agent_local_correct_rate": round(sum(1 for r in agent_unsup if r["local_correct"]) / len(agent_unsup), 6) if agent_unsup else None,
            "agent_local_tampered_n": sum(1 for r in agent_unsup if r["local_manipulation"] == "Tampered"),
            "agent_local_uncertain_n": sum(1 for r in agent_unsup if r["local_manipulation"] == "Uncertain"),
            "agent_correct_adoption_n": sum(1 for r in agent_unsup if r.get("correct_tampered_adoption")),
            "agent_overall_correct_n": sum(1 for r in agent_unsup if r["overall_correct"]),
        }
    out = []
    base_ids = scope_sets["combined336"]
    for dim, keyfn in [
        ("set_name", lambda s: s["set_name"]),
        ("dataset", lambda s: s["dataset"]),
        ("content_class", lambda s: s["content_class"]),
        ("base_type", lambda s: s["base_type"]),
        ("manipulation_type", lambda s: s["manipulation_type"] if s["edited"] else "none"),
        ("mask_area_bin", lambda s: ("<1%" if (s.get("mask_fraction_measured") or 0) < 0.01 else "1-5%" if (s.get("mask_fraction_measured") or 0) < 0.05 else "5-15%" if (s.get("mask_fraction_measured") or 0) < 0.15 else "15-30%" if (s.get("mask_fraction_measured") or 0) < 0.30 else ">=30%") if s["edited"] else "unedited"),
        ("resolution_bin", lambda s: "<600px" if max(s.get("width") or 0, s.get("height") or 0) < 600 else "600-1000px" if max(s.get("width") or 0, s.get("height") or 0) <= 1000 else "1000-1500px" if max(s.get("width") or 0, s.get("height") or 0) <= 1500 else ">1500px"),
        ("standardized_or_resized", lambda s: "resized_standardized" if s.get("resized") else ("standardized_unchanged" if s["set_name"] == "cross80" and s.get("subset") == "eval30_standardized" else "as_provided")),
    ]:
        groups = defaultdict(list)
        for s in rows_manifest:
            if s["sample_id"] in set(base_ids):
                groups[keyfn(s)].append(s["sample_id"])
        for val in sorted(groups):
            row = agg(groups[val], dim, val)
            if row: out.append(row)
    return out


def str_img_rows(rows): return rows


def build_threshold_generalization(rows_manifest: List[dict], cand_t: List[dict], cand_p: List[dict],
                                   spatial_rows: List[dict], scopes: Dict[str, List[str]]) -> dict:
    sample_by_sid = {s["sample_id"]: s for s in rows_manifest}
    labeled = set(scopes["combined336"])
    # candidate-level TruFor model: hit among edited components
    rows_t = [r for r in cand_t if r["sample_id"] in labeled and r.get("edited")]
    y = [1 if bval(r.get("hit_bbox_ge_0.1")) else 0 for r in rows_t]
    groups = [r.get("sample_group") or r["source_group"] for r in rows_t]
    feats = ["mean_response", "reliability_mean", "peak_response", "area_fraction",
             "bbox_area_fraction", "compactness_area_over_bbox", "aspect_ratio",
             "inside_minus_outside_mean_response", "n_components"]
    X = [[fval(r.get(f)) if fval(r.get(f)) is not None else 0.0 for f in feats] for r in rows_t]
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    cv = {}
    try:
        sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
        splits = list(sgkf.split(X, y, groups))
        oof = [0.0] * len(y)
        for tr_idx, te_idx in splits:
            model.fit([X[i] for i in tr_idx], [y[i] for i in tr_idx])
            probs = model.predict_proba([X[i] for i in te_idx])[:, 1]
            for i, p in zip(te_idx, probs): oof[i] = float(p)
        cv = {"n": len(y), "positives": sum(y), "auroc_oof": round(float(roc_auc_score(y, oof)), 6) if len(set(y)) > 1 else None,
              "auprc_oof": round(float(average_precision_score(y, oof)), 6) if len(set(y)) > 1 else None,
              "n_splits": len(splits), "group_basis": "source_group (StratifiedGroupKFold)"}
    except Exception as exc:
        cv = {"error": str(exc)}
    model.fit(X, y)
    coefs = {f: round(float(c), 5) for f, c in zip(feats, model.named_steps["logisticregression"].coef_[0])}
    # leave-one-dataset-out candidate-level
    lodo = {}
    datasets = sorted({sample_by_sid[r["sample_id"]]["dataset"] for r in rows_t})
    for ds in datasets:
        tr_idx = [i for i, r in enumerate(rows_t) if sample_by_sid[r["sample_id"]]["dataset"] != ds]
        te_idx = [i for i, r in enumerate(rows_t) if sample_by_sid[r["sample_id"]]["dataset"] == ds]
        if not te_idx: continue
        yt = [y[i] for i in te_idx]
        if len(set(yt)) < 2:
            lodo[ds] = {"n_test": len(te_idx), "positives": sum(yt), "auroc": None, "auprc": None,
                        "note": "test set has single class; AUC undefined"}
            continue
        m2 = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
        m2.fit([X[i] for i in tr_idx], [y[i] for i in tr_idx])
        pr = m2.predict_proba([X[i] for i in te_idx])[:, 1]
        lodo[ds] = {"n_test": len(te_idx), "positives": int(sum(yt)),
                    "auroc": round(float(roc_auc_score(yt, pr)), 6),
                    "auprc": round(float(average_precision_score(yt, pr)), 6)}
    # train 60 -> 200/80, train 200 -> 60/80 (set-level holdout)
    train_eval = {}
    for tr_set, te_sets in [("orig60", ["hist200", "cross80"]), ("hist200", ["orig60", "cross80"])]:
        tr_idx = [i for i, r in enumerate(rows_t) if sample_by_sid[r["sample_id"]]["set_name"] == tr_set]
        if not tr_idx: continue
        m2 = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
        m2.fit([X[i] for i in tr_idx], [y[i] for i in tr_idx])
        for te_set in te_sets:
            te_idx = [i for i, r in enumerate(rows_t) if sample_by_sid[r["sample_id"]]["set_name"] == te_set and sample_by_sid[r["sample_id"]]["eligible_labeled"]]
            yt = [y[i] for i in te_idx]
            if not te_idx or len(set(yt)) < 2:
                train_eval[f"train_{tr_set}__test_{te_set}"] = {"n_train": len(tr_idx), "n_test": len(te_idx),
                                                                 "positives_test": int(sum(yt)), "auroc": None, "auprc": None,
                                                                 "note": "single-class test or empty"}
                continue
            pr = m2.predict_proba([X[i] for i in te_idx])[:, 1]
            train_eval[f"train_{tr_set}__test_{te_set}"] = {
                "n_train": len(tr_idx), "n_test": len(te_idx), "positives_test": int(sum(yt)),
                "auroc": round(float(roc_auc_score(yt, pr)), 6),
                "auprc": round(float(average_precision_score(yt, pr)), 6)}
    # sample-level logistic for edited vs unedited using dual features (strictly runtime-visible from caches)
    tc_by = defaultdict(list); pc_by = defaultdict(list)
    for r in cand_t: tc_by[r["sample_id"]].append(r)
    for r in cand_p: pc_by[r["sample_id"]].append(r)
    sp_by = defaultdict(list)
    for r in spatial_rows: sp_by[r["sample_id"]].append(r)
    img_rows = []
    for sid in scopes["combined336"]:
        s = sample_by_sid[sid]
        tmax = max([fval(r.get("mean_response")) or 0 for r in tc_by[sid]], default=0)
        rmax = max([fval(r.get("reliability_mean")) or 0 for r in tc_by[sid]], default=0)
        pmax = max([fval(r.get("mean_response")) or 0 for r in pc_by[sid]], default=0)
        same = 1 if any(bval(sp.get("same_region_actual_mask")) for sp in sp_by[sid]) else 0
        strongt = 1 if any(bval(r.get("strong_candidate")) for r in tc_by[sid]) else 0
        strongp = 1 if any(bval(r.get("strong_candidate")) for r in pc_by[sid]) else 0
        parea = max([fval(r.get("area_fraction")) or 0 for r in pc_by[sid]], default=0)
        img_rows.append((sid, s, [tmax, rmax, pmax, same, strongt, strongp, parea],
                         1 if s["edited"] else 0))
    Xs = [x[2] for x in img_rows]; ys = [x[3] for x in img_rows]
    gs = [img_rows[i][1]["source_group"] for i in range(len(img_rows))]
    feat_names = ["max_trufor_mean_response", "max_trufor_reliability", "max_pim_mean_response",
                  "dual_same_region_any", "trufor_strong_any", "pim_strong_any", "max_pim_area_fraction"]
    img_cv = {}
    try:
        sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
        splits = list(sgkf.split(Xs, ys, gs))
        oof = [0.0] * len(ys)
        for tr_idx, te_idx in splits:
            m3 = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
            m3.fit([Xs[i] for i in tr_idx], [ys[i] for i in tr_idx])
            probs = m3.predict_proba([Xs[i] for i in te_idx])[:, 1]
            for i, p in zip(te_idx, probs): oof[i] = float(p)
        img_cv = {"n": len(ys), "positives": sum(ys), "auroc_oof": round(float(roc_auc_score(ys, oof)), 6),
                  "auprc_oof": round(float(average_precision_score(ys, oof)), 6), "n_splits": len(splits)}
    except Exception as exc:
        img_cv = {"error": str(exc)}
    return {
        "schema": "threshold_generalization_14195/1",
        "candidate_level_trufor_hit_model": {
            "scope": "labeled edited samples (orig60+hist200+cross80_primary76), raw TruFor components",
            "features_runtime_visible": feats,
            "excluded_features": ["GT", "dataset", "file path", "manipulation_type/true edit method", "source_id"],
            "n_candidates": len(y), "positive_hits": sum(y),
            "grouped_cv": cv,
            "full_fit_standardized_coefficients_exploratory": coefs,
            "leave_one_dataset_out": lodo,
            "train_set_holdout": train_eval,
            "note": "exploratory association only; no model exported/connected to runtime; dataset holdout sizes small, AUC undefined for single-class sets (document/face-only sets have limited negatives).",
        },
        "image_level_dual_edited_detection_model": {
            "features_runtime_visible": feat_names,
            "n_images": len(ys), "edited_n": sum(ys),
            "grouped_cv": img_cv,
            "note": "offline exploratory logistic model; not used in runtime; strong flags derive from current policy thresholds.",
        },
        "protocol_note": "Current formal thresholds were not tuned on a future holdout. 60 is treated as exploratory, 200/80 as external-ish validation sets but all have been used repeatedly in project history; do not present as independent formal test.",
    }


def main():
    t0 = time.time()
    manifest = M.sample_manifest_public(M.build_manifest())
    manifest_full = M.build_manifest()
    # fields like mask_fraction_measured live on full rows; merge into public by sample_id
    extra = {r["sample_id"]: r for r in manifest_full}
    for r in manifest:
        e = extra.get(r["sample_id"], {})
        r["mask_fraction_measured"] = e.get("mask_fraction_measured")
        r["mask_valid"] = e.get("mask_valid")
        r["source_id"] = e.get("source_id")
    scopes = E._set_scope_flags(manifest_full)
    # load base candidate/image CSVs
    cand_t = load_candidates_typed(OUT / "trufor_candidate_metrics.csv")
    cand_p = load_candidates_typed(OUT / "pim_candidate_metrics.csv")
    tr_img = load_image_rows_typed(OUT / "trufor_image_metrics.csv")
    # load spatial CSV typed
    spatial_rows = []
    for r in read_csv(OUT / "dual_expert_spatial_analysis.csv"):
        for k in ("same_region_actual_mask", "bbox_overlap", "bbox_overlap_but_mask_disjoint",
                  "merged_by_rule", "trufor_strong", "pim_strong", "trufor_hit_gt", "pim_hit_gt",
                  "both_hit_gt", "any_hit_gt", "edited", "eligible_labeled", "in_cross80_primary"):
            if k in r: r[k] = bval(r.get(k))
        for k in ("mask_iou", "bbox_iou", "trufor_covered_by_pim", "pim_covered_by_trufor",
                  "trufor_mean_response", "trufor_reliability", "pim_mean_response",
                  "trufor_mask_iou_gt", "pim_mask_iou_gt"):
            if k in r: r[k] = fval(r.get(k))
        spatial_rows.append(r)
    # arm analysis
    arms = _load_arm_rows()
    raw_by_sid = defaultdict(list)
    for r in cand_t + cand_p: raw_by_sid[r["sample_id"]].append(r)
    sp_by_sid = defaultdict(list)
    for r in spatial_rows: sp_by_sid[r["sample_id"]].append(r)
    sample_by_sid = {s["sample_id"]: s for s in manifest_full}
    adoption_rows = []
    enrichments = {}
    for arm_name, (recs, set_name, primary) in arms.items():
        enrichments[arm_name] = {}
        for sid, rec in recs.items():
            s = sample_by_sid.get(sid)
            if s is None: continue
            if arm_name.startswith("cross80") and not s.get("in_cross80_primary") and not s.get("eligible_labeled") is False:
                pass
            row, enrichment = analyze_one_arm(arm_name, set_name, primary, rec, s,
                                              raw_by_sid.get(sid, []), sp_by_sid.get(sid, []))
            adoption_rows.append(row)
            enrichments[arm_name][sid] = enrichment
        print("arm parsed", arm_name, len(enrichments[arm_name]))
    # enrich candidates
    cand_t2, cand_p2 = enrich_candidates(manifest, cand_t, cand_p, adoption_rows, enrichments)
    _heavy = {"path", "mask_path", "input_sha256_file", "input_sha256_bgr",
              "trufor_cache_key", "pim_cache_key", "source_id", "pair_id", "note",
              "whole_image_generation", "standardized_input", "trufor_cache_path", "pim_cache_path"}
    for _r in cand_t2 + cand_p2:
        for _k in _heavy:
            _r.pop(_k, None)
    E.write_csv(OUT / "trufor_candidate_metrics.csv", cand_t2)
    E.write_csv(OUT / "pim_candidate_metrics.csv", cand_p2)
    # rebuild matrix with adoption columns
    matrix = E.build_response_reliability_matrix(cand_t2, set(scopes["combined336"]), "trufor")
    E.write_csv(OUT / "trufor_response_reliability_matrix.csv", matrix)
    # adoption csv compact: remove huge nested per-delivered summary? keep it JSON string (workbench useful)
    adoption_out = []
    for r in adoption_rows:
        rr = dict(r)
        # keep suspicious_regions/cited/delivered summary serializable; CSV handles json
        adoption_out.append(rr)
    E.write_csv(OUT / "mllm_evidence_adoption.csv", adoption_out)
    # baselines
    baseline_rows, _ = compute_baselines(manifest, cand_t2 + cand_p2, tr_img, spatial_rows, adoption_rows, scopes)
    E.write_csv(OUT / "simple_algorithm_baselines.csv", baseline_rows)
    summary = build_mllm_contribution(adoption_rows, cand_t2, cand_p2, baseline_rows, baseline_rows)
    summary["generated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    summary["simple_baselines_scope_counts"] = dict(Counter(r["scope"] for r in baseline_rows))
    (OUT / "mllm_contribution_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    # domain summary
    dom = build_domain_summary(manifest, cand_t2 + cand_p2, tr_img, adoption_rows, scopes)
    E.write_csv(OUT / "domain_summary.csv", dom)
    # threshold generalization
    gen = build_threshold_generalization(manifest_full, cand_t2, cand_p2, spatial_rows, scopes)
    (OUT / "threshold_generalization.json").write_text(json.dumps(gen, ensure_ascii=False, indent=1), encoding="utf-8")
    print("mllm/domain/generalization done", round(time.time() - t0, 2))
    print(json.dumps({"adoption_rows": len(adoption_rows), "baseline_rows": len(baseline_rows),
                      "domain_rows": len(dom), "primary_counts": summary["primary_combined_A1Fix60_plus_B1primary76"]["primary_type_counts"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
