#!/usr/bin/env python3
"""§14.195 additional aggregate tables: TruFor bands, PIM bands/routing, dual fusion, CIs."""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M
import analyze_mllm_contribution_14195 as MM
import analyze_expert_evidence_14195 as E

OUT = M.OUT
bval = MM.bval
fval = MM.fval


def read_typed_candidates(path):
    return MM.load_candidates_typed(path)


def read_typed_images(path):
    return MM.load_image_rows_typed(path)


def read_adoption():
    rows = MM.read_csv(OUT / "mllm_evidence_adoption.csv")
    bool_fields = ["primary_arm", "local_correct", "overall_correct", "local_uncertain",
                   "local_tampered", "trufor_called", "pim_called", "delivered_any_candidate",
                   "delivered_any_strong", "delivered_trufor_strong", "delivered_pim_strong",
                   "delivered_strong_hit", "delivered_any_strong_off_gt", "delivered_any_hit",
                   "delivered_raw_hit_any", "delivered_same_region_pair",
                   "delivered_any_strong_same_region", "indep_trufor_hit", "indep_pim_hit",
                   "indep_trufor_strong_hit", "indep_pim_strong_hit", "indep_trufor_strong_any",
                   "indep_pim_strong_any", "delivered_trufor_hit", "delivered_pim_hit",
                   "cited_region_hit_gt", "cited_region_hit_any_mask_iou_ge_0.1",
                   "citation_evidence_ids_valid", "correct_tampered_adoption", "edited",
                   "eligible_labeled", "in_cross80_primary", "resized"]
    bool_fields += [f"flag_{k}" for k in list("ABCDEFGHIJK") + ["N"]]
    float_fields = ["cited_bbox_iou_gt_max", "citation_match_n", "citation_match_rate",
                    "n_cited_regions", "n_delivered_candidates", "raw_match_n",
                    "raw_hit_not_delivered_n", "cited_region_hit_gt"]
    for r in rows:
        for k in bool_fields:
            if k in r: r[k] = MM.bval(r.get(k))
        for k in float_fields:
            if k in r: r[k] = MM.fval(r.get(k))
        if "cited_region_hit_gt" in r and not isinstance(r["cited_region_hit_gt"], bool):
            r["cited_region_hit_gt"] = MM.bval(r.get("cited_region_hit_gt"))
        for k in ("in_cross80_primary",):
            if k in r and not isinstance(r[k], bool):
                r[k] = MM.bval(r.get(k))
    return rows


def read_spatial():
    rows = []
    for r in MM.read_csv(OUT / "dual_expert_spatial_analysis.csv"):
        for k in ("same_region_actual_mask", "bbox_overlap", "bbox_overlap_but_mask_disjoint",
                  "merged_by_rule", "trufor_strong", "pim_strong", "trufor_hit_gt", "pim_hit_gt",
                  "both_hit_gt", "any_hit_gt", "edited", "eligible_labeled", "in_cross80_primary"):
            if k in r: r[k] = MM.bval(r.get(k))
        for k in ("mask_iou", "bbox_iou", "trufor_covered_by_pim", "pim_covered_by_trufor",
                  "trufor_mean_response", "trufor_reliability", "pim_mean_response",
                  "trufor_mask_iou_gt", "pim_mask_iou_gt"):
            if k in r: r[k] = MM.fval(r.get(k))
        rows.append(r)
    return rows


def trufor_image_band_summary(tr_img, manifest, adoption, scopes):
    sample_by_sid = {s["sample_id"]: s for s in manifest}
    prim_agent = {}
    for r in adoption:
        if r["arm"] == "orig60_A1Fix" and r["set_name"] == "orig60" and r.get("eligible_labeled"):
            prim_agent[r["sample_id"]] = r
        elif r["arm"] == "cross80_B1_A1Fix" and r["set_name"] == "cross80" and r.get("in_cross80_primary") and r.get("eligible_labeled"):
            prim_agent[r["sample_id"]] = r
    out = []
    by_sid = {r["sample_id"]: r for r in tr_img}
    for scope in ["orig60", "hist200", "cross80_primary76", "combined336"]:
        sids = scopes[scope]
        for band in M.band_labels(M.TRUFOR_SCORE_BANDS):
            sub = [by_sid[sid] for sid in sids if sid in by_sid and by_sid[sid].get("score_band") == band and by_sid[sid].get("eligible_labeled")]
            edited = [r for r in sub if r["truth_local"] == "Tampered"]
            unedited = [r for r in sub if r["truth_local"] == "Not tampered"]
            def rate(k, n): return round(k / n, 6) if n else None
            def meanf(rows, f):
                vals = [r.get(f) for r in rows if isinstance(r.get(f), (int, float))]
                return round(float(np.mean(vals)), 6) if vals else None
            ag = [prim_agent[r["sample_id"]] for r in sub if r["sample_id"] in prim_agent]
            out.append({
                "scope": scope, "score_band": band, "n": len(sub),
                "edited_n": len(edited), "unedited_n": len(unedited),
                "edited_fraction": rate(len(edited), len(sub)),
                "top1_candidate_hit_rate_edited": rate(sum(1 for r in edited if r.get("top1_rank_hit_gt")), len(edited)),
                "top1_candidate_hit_k": sum(1 for r in edited if r.get("top1_rank_hit_gt")),
                "top1_candidate_hit_n": len(edited),
                "any_candidate_hit_rate_edited": rate(sum(1 for r in edited if r.get("any_component_hit_gt")), len(edited)),
                "map_high_bbox_hit_rate_edited": rate(sum(1 for r in edited if r.get("high_bbox_hit_ge_0.1")), len(edited)),
                "mean_top1_candidate_mask_iou_edited": meanf(edited, "top1_rank_mask_iou_gt"),
                "mean_best_candidate_mask_iou_edited": meanf(edited, "best_candidate_mask_iou_gt"),
                "mean_pixel_mask_iou_edited": meanf(edited, "pixel_iou"),
                "unedited_any_high_response_rate": rate(sum(1 for r in unedited if (r.get("high_response_fraction") or 0) > 0), len(unedited)),
                "unedited_strong_candidate_rate": rate(sum(1 for r in unedited if r.get("has_strong_candidate")), len(unedited)),
                "agent_available_n": len(ag),
                "agent_local_tampered_n": sum(1 for r in ag if r["local_manipulation"] == "Tampered"),
                "agent_local_tampered_rate": rate(sum(1 for r in ag if r["local_manipulation"] == "Tampered"), len(ag)),
                "agent_correct_adoption_n": sum(1 for r in ag if r["correct_tampered_adoption"]),
                "agent_correct_adoption_rate": rate(sum(1 for r in ag if r["correct_tampered_adoption"]), len(ag)),
                "agent_note": "adoption columns only on current primary arms A1Fix60 + B1 primary76 subset; blank/0 for hist200 only scope",
            })
    return out


def pim_band_summary(pim_cand, pim_img, scopes):
    by_sid = defaultdict(list)
    for r in pim_cand: by_sid[r["sample_id"]].append(r)
    img_by_sid = {r["sample_id"]: r for r in pim_img}
    out = []
    for scope in ["orig60", "hist200", "cross80_primary76", "combined336"]:
        sids = scopes[scope]
        unedited_total = sum(1 for sid in sids if sid in img_by_sid and img_by_sid[sid]["truth_local"] == "Not tampered")
        for band in M.band_labels(M.PIM_RESPONSE_BANDS):
            rows = [r for sid in sids for r in by_sid.get(sid, []) if r["eligible_labeled"] and r.get("response_band") == band]
            edited = [r for r in rows if r["edited"]]; unedited = [r for r in rows if not r["edited"]]
            edited_imgs = {r["sample_id"] for r in edited}; unedited_imgs = {r["sample_id"] for r in unedited}
            avail = [r for r in rows if r.get("mllm_adoption_available")]
            adopted = [r for r in avail if r.get("adopted_primary")]
            correct = [r for r in avail if r.get("correct_adoption_primary")]
            def meanf(rows_, f):
                vals = [r.get(f) for r in rows_ if isinstance(r.get(f), (int, float))]
                return round(float(np.mean(vals)), 6) if vals else None
            hit = sum(1 for r in edited if r.get("hit_bbox_ge_0.1"))
            out.append({
                "scope": scope, "response_band": band,
                "n_candidates": len(rows), "n_images": len({r["sample_id"] for r in rows}),
                "n_edited_candidates": len(edited), "n_unedited_candidates": len(unedited),
                "n_edited_images": len(edited_imgs), "n_unedited_images": len(unedited_imgs),
                "candidate_hit_k": hit, "candidate_hit_n": len(edited),
                "candidate_hit_rate_edited": round(hit / len(edited), 6) if edited else None,
                "mean_mask_iou_gt_edited": meanf(edited, "mask_iou_gt"),
                "mean_gt_coverage_edited": meanf(edited, "gt_coverage_mask"),
                "mean_candidate_purity_edited": meanf(edited, "candidate_purity_on_gt"),
                "unedited_false_response_image_rate": round(len(unedited_imgs) / unedited_total, 6) if unedited_total else None,
                "unedited_false_response_image_k": len(unedited_imgs), "unedited_total_n": unedited_total,
                "mllm_available_delivered_n": len(avail),
                "mllm_adoption_rate": round(len(adopted) / len(avail), 6) if avail else None,
                "mllm_correct_adoption_rate": round(len(correct) / len(avail), 6) if avail else None,
            })
    return out


def dual_fusion_comparison(manifest, cand_t, cand_p, spatial, baselines, scopes):
    sample_by_sid = {s["sample_id"]: s for s in manifest}
    labeled = set(scopes["combined336"])
    t_by = defaultdict(list); p_by = defaultdict(list); sp_by = defaultdict(list)
    for r in cand_t:
        if r["sample_id"] in labeled: t_by[r["sample_id"]].append(r)
    for r in cand_p:
        if r["sample_id"] in labeled: p_by[r["sample_id"]].append(r)
    for r in spatial:
        if r["sample_id"] in labeled: sp_by[r["sample_id"]].append(r)
    out = []
    # relation-level summary
    rel_groups = defaultdict(list)
    for r in spatial:
        if r["sample_id"] not in labeled: continue
        rel_groups[r["spatial_relation"]].append(r)
        if r.get("bbox_overlap_but_mask_disjoint"):
            rel_groups["bbox_overlap_mask_disjoint"].append(r)
    for rel, rows in sorted(rel_groups.items()):
        sids = {r["sample_id"] for r in rows}
        ed_sids = {r["sample_id"] for r in rows if sample_by_sid[r["sample_id"]]["edited"]}
        un_sids = {r["sample_id"] for r in rows if not sample_by_sid[r["sample_id"]]["edited"] and sample_by_sid[r["sample_id"]].get("eligible_labeled")}
        # per unique sample any hit etc
        t_hit = sum(1 for r in rows if r.get("trufor_hit_gt"))
        p_hit = sum(1 for r in rows if r.get("pim_hit_gt"))
        both = sum(1 for r in rows if r.get("both_hit_gt"))
        miou = [r.get("mask_iou") for r in rows if isinstance(r.get("mask_iou"), (int, float))]
        out.append({
            "section": "spatial_relation_pairs", "name": rel,
            "n_samples": len(sids), "n_pairs": len(rows),
            "edited_n": len(ed_sids), "unedited_n": len(un_sids),
            "trufor_hit_pairs_n": t_hit, "pim_hit_pairs_n": p_hit, "both_hit_pairs_n": both,
            "trufor_hit_pair_rate": round(t_hit / len(rows), 6) if rows else None,
            "pim_hit_pair_rate": round(p_hit / len(rows), 6) if rows else None,
            "both_hit_pair_rate": round(both / len(rows), 6) if rows else None,
            "mean_pair_mask_iou": round(float(np.mean(miou)), 6) if miou else None,
            "note": "pair-level descriptive; not independent evidence",
        })
    # sample-level scenarios
    def hb(d):
        return any(r.get("hit_bbox_ge_0.1") for r in d)
    def best_iou(rows):
        vals = [r.get("mask_iou_gt") for r in rows if isinstance(r.get("mask_iou_gt"), (int, float))]
        return max(vals) if vals else None
    def best_cov(rows):
        vals = [r.get("gt_coverage_mask") for r in rows if isinstance(r.get("gt_coverage_mask"), (int, float))]
        return max(vals) if vals else None
    scenario_samples = defaultdict(set)
    for sid in labeled:
        s = sample_by_sid[sid]
        tr = t_by.get(sid, []); pm = p_by.get(sid, []); sp = sp_by.get(sid, [])
        t_strong = any(bval(r.get("strong_candidate")) for r in tr)
        p_strong = any(bval(r.get("strong_candidate")) for r in pm)
        same = [r for r in sp if r.get("same_region_actual_mask")]
        cont = [r for r in sp if r.get("spatial_relation") == "containment"]
        conditions = {
            "T_strong_P_strong_same_region": any(r.get("same_region_actual_mask") and r.get("trufor_strong") and r.get("pim_strong") for r in sp),
            "T_strong_P_nonstrong_same_region": any(r.get("same_region_actual_mask") and r.get("trufor_strong") and not r.get("pim_strong") for r in sp),
            "T_nonstrong_P_strong_same_region": any(r.get("same_region_actual_mask") and not r.get("trufor_strong") and r.get("pim_strong") for r in sp),
            "T_nonstrong_P_nonstrong_same_region": any(r.get("same_region_actual_mask") and not r.get("trufor_strong") and not r.get("pim_strong") for r in sp),
            "T_high_response_low_reliability_P_same_region": any(r.get("same_region_actual_mask") and (r.get("trufor_mean_response") or 0) >= 0.75 and (r.get("trufor_reliability") is None or (r.get("trufor_reliability") or 0) < 0.60) for r in sp),
            "different_regions": bool(tr and pm and not same),
            "containment": bool(cont),
            "unedited_both_high_response_off_gt": bool((not s["edited"]) and t_strong and any((r.get("mean_response") or 0) >= 0.75 for r in pm)),
            "one_expert_only": bool(bool(tr) ^ bool(pm)),
            "both_no_candidates": bool(not tr and not pm),
        }
        for k, v in conditions.items():
            if v: scenario_samples[k].add(sid)
    for sc, sids in sorted(scenario_samples.items()):
        sl = sorted(sids)
        ed = [sid for sid in sl if sample_by_sid[sid]["edited"]]
        un = [sid for sid in sl if not sample_by_sid[sid]["edited"]]
        def srate(ids, fn):
            return round(sum(1 for sid in ids if fn(sid)) / len(ids), 6) if ids else None
        out.append({
            "section": "dual_expert_scenarios", "name": sc,
            "n_samples": len(sl), "edited_n": len(ed), "unedited_n": len(un),
            "any_hit_rate_edited": srate(ed, lambda sid: hb(t_by.get(sid, [])) or hb(p_by.get(sid, []))),
            "trufor_hit_rate_edited": srate(ed, lambda sid: hb(t_by.get(sid, []))),
            "pim_hit_rate_edited": srate(ed, lambda sid: hb(p_by.get(sid, []))),
            "both_experts_hit_same_sample_rate_edited": srate(ed, lambda sid: hb(t_by.get(sid, [])) and hb(p_by.get(sid, []))),
            "unedited_any_candidate_rate": srate(un, lambda sid: bool(t_by.get(sid) or p_by.get(sid))),
            "unedited_strong_response_rate": srate(un, lambda sid: any(bval(r.get("strong_candidate")) for r in t_by.get(sid, []) + p_by.get(sid, []))),
            "mean_best_mask_iou_edited": (round(float(np.mean([x for x in [best_iou(t_by.get(sid, []) + p_by.get(sid, [])) for sid in ed] if x is not None])), 6) if ed and any(best_iou(t_by.get(sid, []) + p_by.get(sid, [])) is not None for sid in ed) else None),
            "mean_best_gt_coverage_edited": (round(float(np.mean([x for x in [best_cov(t_by.get(sid, []) + p_by.get(sid, [])) for sid in ed] if x is not None])), 6) if ed and any(best_cov(t_by.get(sid, []) + p_by.get(sid, [])) is not None for sid in ed) else None),
            "sample_ids_preview": ",".join(sl[:15]),
        })
    # fusion rule metrics on combined336
    for r in baselines:
        if r["scope"] != "combined336" or not r["rule"].startswith(("trufor_", "pim_", "dual_")):
            continue
        out.append({
            "section": "fusion_rules_combined336", "name": r["rule"],
            "n_samples": r["n"], "edited_n": r["edited_n"], "unedited_n": r["unedited_n"],
            "tp": r.get("tp"), "fp": r.get("fp"), "fn": r.get("fn"), "tn": r.get("tn"),
            "precision": r.get("precision"), "recall": r.get("recall"), "f1": r.get("f1"),
            "fpr": r.get("fpr"), "specificity": r.get("specificity"),
            "balanced_accuracy": r.get("balanced_accuracy"),
            "predicted_positive_n": r.get("predicted_positive_n"),
            "localization_hit_rate_among_predicted": r.get("localization_hit_rate_among_predicted"),
            "both_label_and_loc_correct_rate": r.get("both_label_and_loc_correct_rate"),
        })
    return out


def pim_routing(manifest, cand_t, cand_p, spatial, adoption, scopes):
    sample_by_sid = {s["sample_id"]: s for s in manifest}
    t_by = defaultdict(list); p_by = defaultdict(list)
    for r in cand_t: t_by[r["sample_id"]].append(r)
    for r in cand_p: p_by[r["sample_id"]].append(r)
    prim = {}
    for r in adoption:
        if r["arm"] == "orig60_A1Fix" and r["set_name"] == "orig60" and r.get("eligible_labeled"):
            prim[r["sample_id"]] = r
        elif r["arm"] == "cross80_B1_A1Fix" and r["set_name"] == "cross80" and r.get("in_cross80_primary") and r.get("eligible_labeled"):
            prim[r["sample_id"]] = r
    def t_hit(sid): return any(bval(r.get("hit_bbox_ge_0.1")) for r in t_by[sid])
    def p_hit(sid): return any(bval(r.get("hit_bbox_ge_0.1")) for r in p_by[sid])
    def t_strong(sid): return any(bval(r.get("strong_candidate")) for r in t_by[sid])
    def p_strong(sid): return any(bval(r.get("strong_candidate")) for r in p_by[sid])
    def t_top(sid):
        rows = sorted(t_by[sid], key=lambda r: r.get("rank_in_expert") or 999)
        return rows[0] if rows else None
    routes = {
        "all_pim": lambda sid: True,
        "only_no_strong_trufor": lambda sid: not t_strong(sid),
        "trufor_high_response_low_reliability": lambda sid: any((r.get("mean_response") or 0) >= 0.75 and (r.get("reliability_mean") is not None and r.get("reliability_mean") < 0.60) for r in t_by[sid]),
        "trufor_no_clear_candidate_top1_mean_lt_0.70": lambda sid: (t_top(sid) is None) or ((t_top(sid).get("mean_response") or 0) < 0.70),
        "no_strong_and_top1_mean_ge_0.60": lambda sid: (not t_strong(sid)) and t_top(sid) is not None and (t_top(sid).get("mean_response") or 0) >= 0.60,
        "no_strong_or_high_response_low_reliability": lambda sid: (not t_strong(sid)) or any((r.get("mean_response") or 0) >= 0.75 and (r.get("reliability_mean") is not None and r.get("reliability_mean") < 0.60) for r in t_by[sid]),
        "no_strong_and_pim_candidate_exists": lambda sid: (not t_strong(sid)) and bool(p_by[sid]),
        "all_edited_or_no_strong": lambda sid: sample_by_sid[sid]["edited"] or (not t_strong(sid)),
    }
    out = []
    scopes_eval = [("combined336", scopes["combined336"])]
    # current primary agent actual on 136
    prim_ids = sorted(prim.keys())
    for scope, sids in scopes_eval:
        for name, fn in routes.items():
            called = [sid for sid in sids if fn(sid)]
            edited = [sid for sid in sids if sample_by_sid[sid]["edited"]]
            unedited = [sid for sid in sids if not sample_by_sid[sid]["edited"]]
            called_e = [sid for sid in called if sample_by_sid[sid]["edited"]]
            called_u = [sid for sid in called if not sample_by_sid[sid]["edited"]]
            new_hits = [sid for sid in called_e if (not t_hit(sid)) and p_hit(sid)]
            p_hit_called = [sid for sid in called_e if p_hit(sid)]
            both_hit_called = [sid for sid in called_e if t_hit(sid) and p_hit(sid)]
            uncalled_p_hit = [sid for sid in edited if sid not in called and p_hit(sid)]
            uncalled_new_p_hit = [sid for sid in edited if sid not in called and (not t_hit(sid)) and p_hit(sid)]
            called_new_p_hit = [sid for sid in called_e if not t_hit(sid) and p_hit(sid)]
            combined_cov = sum(1 for sid in edited if t_hit(sid) or (fn(sid) and p_hit(sid)))
            p_strong_called = [sid for sid in called if p_strong(sid)]
            p_strong_false_u = [sid for sid in called_u if p_strong(sid)]
            p_any_false_u = [sid for sid in called_u if bool(p_by[sid])]
            no_p_hit_called = [sid for sid in called if not p_hit(sid)]
            out.append({
                "scope": scope, "route": name, "n_samples_total": len(sids),
                "n_called": len(called), "call_rate_vs_all": round(len(called) / len(sids), 6) if sids else None,
                "edited_called_n": len(called_e), "unedited_called_n": len(called_u),
                "pim_hit_among_called_edited_n": len(p_hit_called),
                "pim_new_hit_without_trufor_hit_n": len(new_hits),
                "both_hit_same_sample_n": len(both_hit_called),
                "uncalled_edited_pim_hit_missed_n": len(uncalled_p_hit),
                "uncalled_edited_new_pim_hit_without_trufor_hit_n": len(uncalled_new_p_hit),
                "called_edited_new_pim_hit_without_trufor_hit_n": len(called_new_p_hit),
                "combined_evidence_localization_coverage_edited_n": combined_cov,
                "combined_evidence_localization_coverage_edited_rate": round(combined_cov / len(edited), 6) if edited else None,
                "pim_strong_called_n": len(p_strong_called),
                "unedited_pim_strong_false_n": len(p_strong_false_u),
                "unedited_pim_any_response_n": len(p_any_false_u),
                "called_without_any_pim_hit_n": len(no_p_hit_called),
                "cost_proxy_calls_per_100_samples": round(len(called) / len(sids) * 100, 2) if sids else None,
                "note": "theoretical offline coverage using fixed caches; NOT MLLM decision gain; route uses runtime-visible cache fields only",
            })
    # current agent actual
    called = [sid for sid in prim_ids if prim[sid]["pim_called"]]
    edited = [sid for sid in prim_ids if sample_by_sid[sid]["edited"]]
    unedited = [sid for sid in prim_ids if not sample_by_sid[sid]["edited"]]
    called_e = [sid for sid in called if sample_by_sid[sid]["edited"]]
    called_u = [sid for sid in called if not sample_by_sid[sid]["edited"]]
    new_hits = [sid for sid in called_e if not t_hit(sid) and p_hit(sid)]
    uncalled_p_hit = [sid for sid in edited if sid not in called and p_hit(sid)]
    uncalled_new_p_hit = [sid for sid in edited if sid not in called and (not t_hit(sid)) and p_hit(sid)]
    called_new_p_hit = [sid for sid in called_e if not t_hit(sid) and p_hit(sid)]
    combined_cov = sum(1 for sid in edited if t_hit(sid) or (sid in called and p_hit(sid)))
    out.append({
        "scope": "current_primary136", "route": "current_agent_autonomous_actual",
        "n_samples_total": len(prim_ids), "n_called": len(called),
        "call_rate_vs_all": round(len(called) / len(prim_ids), 6) if prim_ids else None,
        "edited_called_n": len(called_e), "unedited_called_n": len(called_u),
        "pim_hit_among_called_edited_n": sum(1 for sid in called_e if p_hit(sid)),
        "pim_new_hit_without_trufor_hit_n": len(new_hits),
        "both_hit_same_sample_n": sum(1 for sid in called_e if t_hit(sid) and p_hit(sid)),
        "uncalled_edited_pim_hit_missed_n": len(uncalled_p_hit),
        "uncalled_edited_new_pim_hit_without_trufor_hit_n": len(uncalled_new_p_hit),
        "called_edited_new_pim_hit_without_trufor_hit_n": len(called_new_p_hit),
        "combined_evidence_localization_coverage_edited_n": combined_cov,
        "combined_evidence_localization_coverage_edited_rate": round(combined_cov / len(edited), 6) if edited else None,
        "pim_strong_called_n": sum(1 for sid in called if p_strong(sid)),
        "unedited_pim_strong_false_n": sum(1 for sid in called_u if p_strong(sid)),
        "unedited_pim_any_response_n": sum(1 for sid in called_u if bool(p_by[sid])),
        "called_without_any_pim_hit_n": sum(1 for sid in called if not p_hit(sid)),
        "cost_proxy_calls_per_100_samples": round(len(called) / len(prim_ids) * 100, 2) if prim_ids else None,
        "note": "actual primary Agent (A1Fix60+B1 primary76) calls; offline hit labels used only for retrospective evaluation",
    })
    return out


def bootstrap_ci(pairs, groups, n_boot=1000, seed=20261224):
    """pairs: list of (truth_edited, pred_positive, loc_hit); group bootstrap F1 CI."""
    by_g = defaultdict(list)
    for p, g in zip(pairs, groups): by_g[g].append(p)
    keys = sorted(by_g)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        chosen = rng.choice(len(keys), size=len(keys), replace=True)
        sample = []
        for idx in chosen: sample += by_g[keys[int(idx)]]
        yt = [x[0] for x in sample]; yp = [x[1] for x in sample]
        bm = M.binary_metrics(yt, yp)
        vals.append(bm["f1"])
    vals = np.array(vals)
    return {"f1_boot_mean": round(float(vals.mean()), 6), "f1_ci95_lo": round(float(np.percentile(vals, 2.5)), 6),
            "f1_ci95_hi": round(float(np.percentile(vals, 97.5)), 6), "n_groups": len(keys), "n_boot": n_boot}


def statistical_ci(manifest, cand_t, cand_p, spatial, adoption, baselines, scopes):
    sample_by_sid = {s["sample_id"]: s for s in manifest}
    res = {"schema": "statistical_ci_summary_14195/1", "wilson": {}, "group_bootstrap": {}}
    # Agent primary arms Wilson
    prim = [r for r in adoption if r["arm"] in ("orig60_A1Fix", "cross80_B1_A1Fix") and r.get("eligible_labeled")
            and (r.get("set_name") != "cross80" or r.get("in_cross80_primary"))]
    for arm, rows in [("orig60_A1Fix", [r for r in prim if r["arm"] == "orig60_A1Fix"]),
                      ("cross80_B1_A1Fix", [r for r in prim if r["arm"] == "cross80_B1_A1Fix"]),
                      ("current_primary136", prim)]:
        n = len(rows)
        res["wilson"][f"agent_{arm}_local_label_correct"] = M.wilson_ci(sum(1 for r in rows if r["local_correct"]), n)
        res["wilson"][f"agent_{arm}_correct_tampered_adoption"] = M.wilson_ci(sum(1 for r in rows if r["correct_tampered_adoption"]), n)
        res["wilson"][f"agent_{arm}_false_positive_tampered_on_unedited"] = M.wilson_ci(
            sum(1 for r in rows if (not r["edited"]) and r["local_manipulation"] == "Tampered"),
            sum(1 for r in rows if not r["edited"]))
        res["wilson"][f"agent_{arm}_local_uncertain"] = M.wilson_ci(sum(1 for r in rows if r["local_manipulation"] == "Uncertain"), n)
        res["wilson"][f"agent_{arm}_overall_correct"] = M.wilson_ci(sum(1 for r in rows if r["overall_correct"]), n)
    # baselines Wilson for main rules combined336
    for r in baselines:
        if r["scope"] in ("combined336", "orig60", "hist200", "cross80_primary76") and r["rule"] in (
                "trufor_image_score_ge_0.5", "trufor_strong", "pim_strong", "trufor_or_pim_strong",
                "trufor_and_pim_strong_anywhere", "dual_same_region_any", "dual_same_region_with_strong"):
            n = int(r["n"]); tp = int(r["tp"]); rec_n = int(r["edited_n"])
            res["wilson"][f"{r['scope']}__{r['rule']}__recall"] = M.wilson_ci(tp, rec_n)
            res["wilson"][f"{r['scope']}__{r['rule']}__precision"] = M.wilson_ci(tp, tp + int(r["fp"]))
    # group bootstrap F1 for key predictions
    labeled = set(scopes["combined336"])
    by_sid = defaultdict(list)
    for r in cand_t + cand_p: by_sid[r["sample_id"]].append(r)
    sp_by = defaultdict(list)
    for r in spatial: sp_by[r["sample_id"]].append(r)
    def rule_pairs(rule, sids):
        pairs = []; groups = []
        for sid in sids:
            s = sample_by_sid[sid]
            rows = sorted(by_sid[sid], key=lambda r: r.get("rank_in_expert") or 999)
            trow = [r for r in rows if r["expert"] == "trufor"]; prow = [r for r in rows if r["expert"] == "pim"]
            trig = None
            if rule == "trufor_strong": trig = next((r for r in trow if bval(r.get("strong_candidate"))), None)
            elif rule == "pim_strong": trig = next((r for r in prow if bval(r.get("strong_candidate"))), None)
            elif rule == "dual_same_region_with_strong":
                for sp in sp_by[sid]:
                    if not sp.get("same_region_actual_mask"): continue
                    tr = next((r for r in trow if r["component_id"] == sp["trufor_component_id"]), None)
                    pr = next((r for r in prow if r["component_id"] == sp["pim_component_id"]), None)
                    if tr is None or pr is None: continue
                    if bval(tr.get("strong_candidate")) or bval(pr.get("strong_candidate")):
                        trig = tr if bval(tr.get("strong_candidate")) else pr; break
            pairs.append((1 if s["edited"] else 0, 1 if trig is not None else 0, bool(trig and bval(trig.get("hit_bbox_ge_0.1")))))
            groups.append(s["source_group"])
        return pairs, groups
    for rule in ["trufor_strong", "pim_strong", "dual_same_region_with_strong"]:
        pairs, groups = rule_pairs(rule, scopes["combined336"])
        res["group_bootstrap"][f"{rule}__combined336"] = bootstrap_ci(pairs, groups)
    # Agent primary combined F1 group bootstrap
    pairs = [(1 if r["edited"] else 0, 1 if r["local_manipulation"] == "Tampered" else 0, bool(r["cited_region_hit_gt"])) for r in prim]
    groups = [r["source_group"] for r in prim]
    res["group_bootstrap"]["agent_current_primary136"] = bootstrap_ci(pairs, groups)
    res["note"] = "Wilson intervals for proportions; group bootstrap resamples source_group (1000 draws, seed 20261224) for F1 only; small n and repeated historical use mean these are descriptive, not formal independent-test CIs."
    return res


def main():
    manifest = M.build_manifest()
    # add mask_fraction fields from full rows
    scopes = E._set_scope_flags(manifest)
    cand_t = read_typed_candidates(OUT / "trufor_candidate_metrics.csv")
    cand_p = read_typed_candidates(OUT / "pim_candidate_metrics.csv")
    tr_img = read_typed_images(OUT / "trufor_image_metrics.csv")
    pim_img = read_typed_images(OUT / "pim_image_metrics.csv")
    spatial = read_spatial()
    adoption = read_adoption()
    baselines = []
    for r in MM.read_csv(OUT / "simple_algorithm_baselines.csv"):
        for k in ("tp", "fp", "fn", "tn", "n", "edited_n", "unedited_n", "predicted_positive_n", "localization_hit_n_among_predicted", "both_label_and_loc_correct_n"):
            if k in r: r[k] = MM.fval(r.get(k))
        for k in ("precision", "recall", "f1", "fpr", "specificity", "accuracy", "balanced_accuracy",
                  "localization_hit_rate_among_predicted", "both_label_and_loc_correct_rate",
                  "local_label_correct_rate", "abstention_rate", "coverage", "overall_correct_rate"):
            if k in r: r[k] = MM.fval(r.get(k))
        baselines.append(r)
    E.write_csv(OUT / "trufor_image_band_summary.csv", trufor_image_band_summary(tr_img, manifest, adoption, scopes))
    E.write_csv(OUT / "pim_response_band_summary.csv", pim_band_summary(cand_p, pim_img, scopes))
    E.write_csv(OUT / "dual_expert_fusion_comparison.csv", dual_fusion_comparison(manifest, cand_t, cand_p, spatial, baselines, scopes))
    E.write_csv(OUT / "pim_routing_analysis.csv", pim_routing(manifest, cand_t, cand_p, spatial, adoption, scopes))
    ci = statistical_ci(manifest, cand_t, cand_p, spatial, adoption, baselines, scopes)
    (OUT / "statistical_ci_summary.json").write_text(json.dumps(ci, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"trufor_bands_rows": len(E.read_csv if False else []),
                      "status": "ok", "ci_keys": len(ci["wilson"])}, ensure_ascii=False)[:300])
    print("done")


if __name__ == "__main__":
    main()
