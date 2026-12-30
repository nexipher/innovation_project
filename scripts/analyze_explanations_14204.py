#!/usr/bin/env python3
"""§14.204 offline explanation quality + localization-consistency analysis
for G (autonomous deep B2) / I (FakeVLM) / J (FakeShield).

Read-only reuse of frozen benchmark2000 truth, G/I/J records/traces, existing
localization projections. Produces per-image/aggregate/stratified/paired files
and the fixed-seed 200-image representative sample. No model/expert calls.
"""
from __future__ import annotations
import argparse, collections, csv, json, math, random, re, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
import explanation_consistency_14204_common as C
from utils.eval_metrics import project_prediction

ANALYSIS = C.ANALYSIS
AUDIT = C.AUDIT
REVIEW_DELTA = C.REVIEW_DELTA
GROUPS = ["G", "I", "J"]
G_LABEL = C.GROUP_LABEL


def load_existing_localization():
    """Existing formal per-image localization fields for G/J (read-only)."""
    g = {}
    p = C.FORMAL / "analysis" / "per_image_wide.csv"
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8")):
            g[r["sample_id"]] = r
    j = {}
    p = C.FORMAL.parent / "benchmark2000_j_fakeshield_14203" / "analysis" / "per_image_comparison.csv"
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8")):
            j[r["sample_id"]] = r
    return g, j


def g_kwargs(rec, trace):
    out = {"formal_overall": None, "formal_local": None, "raw_overall": None, "raw_local": None,
           "valid_regions": [], "raw_regions": [], "local_applicable": True,
           "verdict_accepted": False, "failure_category": "missing_record"}
    if rec:
        try:
            pj = project_prediction(rec, trace or {})
            out.update({"formal_overall": pj.get("valid_overall"), "formal_local": pj.get("valid_local"),
                        "raw_overall": pj.get("raw_overall"), "raw_local": pj.get("raw_local"),
                        "valid_regions": pj.get("valid_regions") or [],
                        "raw_regions": pj.get("raw_regions") or [],
                        "local_applicable": bool(pj.get("local_applicable")),
                        "verdict_accepted": bool((pj.get("final_status") or {}).get("verdict_accepted")),
                        "failure_category": pj.get("failure_category")})
        except Exception as exc:
            out["projection_error"] = f"{type(exc).__name__}: {exc}"
    return out


def field_flat(profile):
    """Selected scalar fields for CSV / downstream."""
    if not profile:
        return {}
    keep_bool = [
        "explicit_overall_judgment", "explicit_local_judgment", "explicit_any_judgment",
        "has_concrete_content", "has_suspicious_object_or_region", "negative_explanation_adequate",
        "has_anomaly_or_normality_description", "has_basis_or_evidence", "label_only_proxy",
        "label_only_strict_proxy", "boilerplate_only_proxy",
        "vague_generic_only_proxy", "has_object_and_location", "has_object_and_evidence",
        "generic_forensic_only", "lighting_shadow_any", "lighting_shadow_generic_clause",
        "has_affirmative_abnormal", "has_negative_statement", "has_reliable_spatial_affirmative",
        "has_uncertain_statement", "has_descriptive_only", "has_visual_evidence_type",
        "expert_mention", "has_anomaly_terms", "detemplated_empty",
        "abnormal_char_flag", "repetition_flag_text", "record_abnormal_char",
        "record_repetition", "record_truncated",
    ]
    out = {"explanation_available": bool(profile.get("explanation_available")),
           "stated_overall_label": profile.get("stated_overall_label"),
           "stated_local_label_proxy": profile.get("stated_local_label_proxy"),
           "completeness_tier": profile.get("completeness_tier"),
           "specificity_tier": profile.get("specificity_tier"),
           "raw_chars": profile.get("raw_chars"), "detemplated_chars": profile.get("detemplated_chars"),
           "words_like": profile.get("words_like"), "segments_n": profile.get("segments_n"),
           "affirmative_abnormal_segments_n": profile.get("affirmative_abnormal_segments_n"),
           "affirmative_local_abnormal_segments_n": profile.get("affirmative_local_abnormal_segments_n"),
           "reliable_spatial_mentions_n": profile.get("reliable_spatial_mentions_n"),
           "negative_segments_n": profile.get("negative_segments_n"),
           "uncertain_segments_n": profile.get("uncertain_segments_n"),
           "descriptive_segments_n": profile.get("descriptive_segments_n"),
           "object_terms": profile.get("object_terms") or [],
           "object_domains": profile.get("object_domains") or [],
           "evidence_types": profile.get("evidence_types") or [],
           "anomaly_affirmative_evidence_types": profile.get("anomaly_affirmative_evidence_types") or [],
           "direction_terms": profile.get("direction_terms") or [],
           "mapped_directions": profile.get("mapped_directions") or [],
           "content_domain_match_proxy": profile.get("content_domain_match_proxy"),
           "detemplated_text_sha256": C.sha256_text(profile.get("detemplated_text") or ""),
           }
    for k in keep_bool:
        out[k] = bool(profile.get(k))
    return out


def content_domain_match(profile, t):
    doms = profile.get("object_domains") or []
    if not doms:
        return None
    cc = t.get("content_class")
    em = t.get("edit_method") or ""
    if cc in doms:
        return True
    if ("face" in em or "document" in em) and (
            ("human_face_anatomy" in (profile.get("evidence_types") or []) and "face" in em) or
            ("document_text" in doms and "document" in em)):
        return True
    return False


def gt_eval_for(profile, truth, gt_targets):
    if not profile.get("explanation_available"):
        return {"status": "missing_explanation", "spatial_evaluable": False,
                "detail_status": "missing_explanation"}
    t = truth
    edited = t.get("truth_local") == "Tampered"
    mentions = profile.get("segments") or []
    if edited:
        grid, meta = gt_targets.get(t["sample_id"], (None, None))
        r = C.evaluate_mentions_against_target(mentions, grid, meta, gt_negative=False)
        spatial_eval = bool(r.get("n_reliable_local_mentions", 0) > 0 and grid is not None)
        r["spatial_evaluable"] = spatial_eval
        if not spatial_eval:
            if any(m.get("affirmative_local_abnormal") for m in mentions):
                r["detail_status"] = "affirmative_local_unmapped_or_no_target"
            elif any(m.get("affirmative_abnormal") for m in mentions):
                r["detail_status"] = "affirmative_global_unmapped"
            elif any(m.get("negative_statement") for m in mentions):
                r["detail_status"] = "negative_no_local_claim"
            elif any(m.get("modality") in ("uncertain_or_hypothetical", "uncertain_statement") for m in mentions):
                r["detail_status"] = "uncertain_no_local_claim"
            else:
                r["detail_status"] = "descriptive_or_no_claim"
        else:
            r["detail_status"] = r.get("status")
        return r
    # unedited: GT negative (no edit region)
    r = C.evaluate_mentions_against_target(mentions, None, None, gt_negative=True)
    if r.get("status") == "no_claim" and (profile.get("has_negative_statement") or
                                          profile.get("stated_overall_label") == "Real"):
        r["status"] = "consistent_negative"
        r["detail_status"] = "consistent_negative"
    else:
        r["detail_status"] = r.get("status")
    r["spatial_evaluable"] = False
    return r


def pred_eval_for(profile, target_grid, target_meta, group):
    if group == "I":
        return {"status": "N/A_no_native_localization", "detail_status": "N/A_no_native_localization",
                "spatial_evaluable": False, "prediction_present": False}
    if not profile.get("explanation_available"):
        return {"status": "missing_explanation", "detail_status": "missing_explanation",
                "spatial_evaluable": False, "prediction_present": bool(target_grid is not None)}
    mentions = profile.get("segments") or []
    has_pred = bool((target_grid is not None and target_grid.any()) or (target_meta or {}).get("valid_prediction")
                    or (target_meta or {}).get("n_regions", 0) > 0)
    if has_pred:
        r = C.evaluate_mentions_against_target(mentions, target_grid, target_meta, gt_negative=False)
        spatial_eval = bool(r.get("n_reliable_local_mentions", 0) > 0)
        r["spatial_evaluable"] = spatial_eval
        if not spatial_eval:
            if any(m.get("affirmative_local_abnormal") for m in mentions):
                r["status"] = "affirmative_local_unmapped_with_prediction"
            elif any(m.get("affirmative_global_abnormal") for m in mentions):
                r["status"] = "affirmative_global_vs_prediction"
            elif any(m.get("affirmative_abnormal") for m in mentions):
                r["status"] = "affirmative_abnormal_unmapped_with_prediction"
            elif profile.get("has_negative_statement") or profile.get("stated_overall_label") == "Real":
                r["status"] = "text_negative_but_prediction_present"
            elif profile.get("has_uncertain_statement"):
                r["status"] = "uncertain_with_prediction"
            elif profile.get("has_descriptive_only"):
                r["status"] = "descriptive_with_prediction"
            else:
                r["status"] = "no_claim_with_prediction"
        r["detail_status"] = r["status"]
        r["prediction_present"] = True
        return r
    # no prediction target
    if any(m.get("affirmative_abnormal") for m in mentions):
        st = "text_affirmative_but_no_prediction"
    elif profile.get("has_negative_statement") or profile.get("stated_overall_label") == "Real":
        st = "consistent_negative_no_prediction"
    elif profile.get("has_uncertain_statement"):
        st = "uncertain_no_prediction"
    elif profile.get("has_descriptive_only"):
        st = "descriptive_no_prediction"
    else:
        st = "no_claim_no_prediction"
    return {"status": st, "detail_status": st, "spatial_evaluable": False,
            "prediction_present": False, "n_reliable_local_mentions": 0}


def template_stats_for_group(rows, group):
    avail = [r for r in rows if r.get("_raw_text")]
    n = len(avail)
    raw_norms = [C.normalize_dup(r["_raw_text"], digits=False) for r in avail]
    det_norms = [r["_profile"].get("detemplated_text") or C.detemplated_normal_form(r["_raw_text"], group)
                 for r in avail]
    raw_cnt = collections.Counter(x for x in raw_norms if x)
    det_cnt = collections.Counter(x for x in det_norms if x)
    raw_dup = sum(1 for x in raw_norms if x and raw_cnt[x] >= 2)
    det_dup = sum(1 for x in det_norms if x and det_cnt[x] >= 2)
    # clauses from detemplated text
    clause_docs = collections.defaultdict(set)
    doc_clauses = []
    clause_instance_n = 0
    for i, r in enumerate(avail):
        txt = r["_profile"].get("detemplated_text") or ""
        cls = []
        for s in C.split_sentences(txt):
            c = C.normalize_clause(s)
            if len(c.replace(" ", "")) >= 8:
                cls.append(c)
                clause_docs[c].add(i)
        cls = list(dict.fromkeys(cls))
        doc_clauses.append(cls)
        clause_instance_n += len(cls)
    common = {c for c, ds in clause_docs.items() if len(ds) >= 5}
    sample_common = sum(1 for cls in doc_clauses if any(c in common for c in cls))
    template_instances = sum(1 for cls in doc_clauses for c in cls if c in common)
    top_clauses = sorted(((len(ds), c) for c, ds in clause_docs.items()), reverse=True)[:25]
    # pairwise char 4-gram Jaccard (deterministic sample)
    grams = []
    for r in avail:
        txt = (r["_profile"].get("detemplated_text") or "").replace(" ", "")
        grams.append(set(txt[i:i + 4] for i in range(max(0, len(txt) - 3))) if len(txt) >= 4 else set())
    rng = random.Random(C.SEED)
    pairs = []
    if n >= 2:
        for _ in range(min(3000, max(500, n * 2))):
            i, j = rng.randrange(n), rng.randrange(n)
            if i == j:
                continue
            a, b = grams[i], grams[j]
            if not a or not b:
                continue
            pairs.append(len(a & b) / len(a | b))
    pairs.sort()
    def pct(v, q):
        if not v: return None
        return round(v[int(q * (len(v) - 1))], 4)
    light_docs = sum(1 for r in avail if r["_profile"].get("lighting_shadow_any"))
    light_generic_docs = sum(1 for r in avail if r["_profile"].get("lighting_shadow_generic_clause"))
    light_clauses = collections.Counter()
    for r in avail:
        for s in (r["_profile"].get("segments") or []):
            if "lighting_shadow_reflection" in (s.get("evidence_types") or []):
                c = C.normalize_clause(s.get("sentence") or "")
                if len(c.replace(" ", "")) >= 6:
                    light_clauses[c] += 1
    return {
        "group": G_LABEL[group], "n_available": n, "n_total": len(rows),
        "raw_unique_normalized_n": len(raw_cnt), "raw_duplicate_sample_n": raw_dup,
        "raw_duplicate_sample_rate": C.rate(raw_dup, n),
        "detemplated_unique_normalized_n": len(det_cnt),
        "detemplated_duplicate_sample_n": det_dup,
        "detemplated_duplicate_sample_rate": C.rate(det_dup, n),
        "detemplated_unique_rate": C.rate(len(det_cnt), n),
        "clause_instances_n": clause_instance_n,
        "clause_common_min5_docs_n": len(common),
        "sample_has_common_clause_n": sample_common,
        "sample_has_common_clause_rate": C.rate(sample_common, n),
        "template_clause_instance_ratio": C.rate(template_instances, clause_instance_n),
        "pairwise_char4_jaccard_n": len(pairs),
        "pairwise_char4_jaccard_mean": round(sum(pairs) / len(pairs), 4) if pairs else None,
        "pairwise_char4_jaccard_median": pct(pairs, 0.5),
        "pairwise_char4_jaccard_p90": pct(pairs, 0.9),
        "lighting_shadow_docs_n": light_docs,
        "lighting_shadow_docs_rate": C.rate(light_docs, n),
        "lighting_shadow_generic_clause_docs_n": light_generic_docs,
        "lighting_shadow_generic_clause_docs_rate": C.rate(light_generic_docs, n),
        "top_clauses": [{"count": c, "normalized_clause": cl[:240]} for c, cl in top_clauses[:20]],
        "top_lighting_clauses": [{"count": c, "normalized_clause": cl[:240]}
                                 for cl, c in light_clauses.most_common(12)],
    }


def sample_review_200(truth, sids, seed=C.SEED):
    rng = random.Random(seed)
    quotas = {"R": 80, "G": 40, "T": 65, "E": 15}
    all_datasets = sorted({truth[s]["dataset"] for s in sids})
    all_contents = sorted({truth[s]["content_class"] for s in sids})
    chosen = []
    # First greedily cover all datasets/content globally using compatible group quota
    # by allocating one per dataset in a group that has it and remaining quota.
    need_ds = set(all_datasets); need_cc = set(all_contents)
    by_group = {g: [s for s in sids if truth[s]["truth_group"] == g] for g in quotas}
    counts = {g: 0 for g in quotas}
    # fill per group quotas
    for g in ["T", "E", "G", "R"]:  # smaller groups first for coverage
        pool = list(by_group[g])
        rng.shuffle(pool)
        q = quotas[g]
        sel = []
        # cover datasets present in group not yet covered
        for ds in sorted(need_ds):
            if len(sel) >= q:
                break
            if any(truth[x]["dataset"] == ds for x in sel):
                continue
            cand = [x for x in pool if truth[x]["dataset"] == ds and x not in chosen and x not in sel]
            if cand:
                sel.append(cand[0])
        # cover content classes not yet covered
        for cc in sorted(need_cc):
            if len(sel) >= q:
                break
            if any(truth[x]["content_class"] == cc for x in sel):
                continue
            cand = [x for x in pool if truth[x]["content_class"] == cc and x not in chosen and x not in sel]
            if cand:
                sel.append(cand[0])
        # fill remaining with diversity preference (prefer unseen dataset within group then random)
        remaining = [x for x in pool if x not in chosen and x not in sel]
        rng.shuffle(remaining)
        if len(sel) < q:
            # prefer datasets with fewer selected samples globally
            ds_count = collections.Counter(truth[x]["dataset"] for x in chosen + sel)
            remaining.sort(key=lambda x: (ds_count[truth[x]["dataset"]], rng.random()))
            sel.extend(remaining[:q - len(sel)])
        chosen.extend(sel[:q])
        counts[g] = len(sel[:q])
        need_ds = set(all_datasets) - {truth[x]["dataset"] for x in chosen}
        need_cc = set(all_contents) - {truth[x]["content_class"] for x in chosen}
    # repair global dataset/content missing by swap within same group from redundant strata
    for _ in range(4):
        missing_ds = set(all_datasets) - {truth[x]["dataset"] for x in chosen}
        missing_cc = set(all_contents) - {truth[x]["content_class"] for x in chosen}
        if not missing_ds and not missing_cc:
            break
        changed = False
        for g in ["R", "T", "G", "E"]:
            gsel = [x for x in chosen if truth[x]["truth_group"] == g]
            pool = [x for x in by_group[g] if x not in chosen]
            target = None
            for ds in sorted(missing_ds):
                cand = [x for x in pool if truth[x]["dataset"] == ds]
                if cand:
                    target = cand[0]; break
            if target is None:
                for cc in sorted(missing_cc):
                    cand = [x for x in pool if truth[x]["content_class"] == cc]
                    if cand:
                        target = cand[0]; break
            if target is None:
                continue
            # replace a sample in a redundant dataset/content if possible
            ds_cnt = collections.Counter(truth[x]["dataset"] for x in chosen)
            cc_cnt = collections.Counter(truth[x]["content_class"] for x in chosen)
            removable = [x for x in gsel if ds_cnt[truth[x]["dataset"]] > 1 and cc_cnt[truth[x]["content_class"]] > 1]
            if not removable:
                removable = [x for x in gsel if ds_cnt[truth[x]["dataset"]] > 1]
            if removable:
                old = rng.choice(removable)
                chosen.remove(old); chosen.append(target); changed = True
        if not changed:
            break
    chosen = sorted(chosen, key=lambda x: (int(truth[x].get("batch") or 0), int(truth[x].get("order") or 0)))
    ds_cov = sorted({truth[x]["dataset"] for x in chosen})
    cc_cov = sorted({truth[x]["content_class"] for x in chosen})
    return chosen, {
        "seed": seed, "n": len(chosen),
        "truth_group_counts": dict(collections.Counter(truth[x]["truth_group"] for x in chosen)),
        "quota_expected": quotas,
        "dataset_coverage_n": len(ds_cov), "datasets_total": len(all_datasets),
        "datasets_missing": sorted(set(all_datasets) - set(ds_cov)),
        "content_coverage_n": len(cc_cov), "contents_total": len(all_contents),
        "contents_missing": sorted(set(all_contents) - set(cc_cov)),
        "dataset_counts": dict(collections.Counter(truth[x]["dataset"] for x in chosen)),
        "content_counts": dict(collections.Counter(truth[x]["content_class"] for x in chosen)),
        "note": "fixed-seed stratified representative sample; separate from typical-issue set and not used for overall human quality unless actually reviewed",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()
    C.ensure_dirs()
    truth = C.load_truth()
    inputs = C.load_inputs()
    sids = [r["sample_id"] for r in inputs]
    if args.limit:
        sids = sids[:args.limit]
    sset = set(sids)
    print(f"[14204] sids={len(sids)}", flush=True)

    # load existing localization fields
    g_wide, j_wide = load_existing_localization()

    # G records / projections and targets
    g_recs = C.load_g_records(with_trace=False)
    g_proj = {}
    g_pred_targets = {}
    g_meta = {}
    for k, sid in enumerate(sids):
        rec = g_recs.get(sid)
        trace = {}
        tp = rec.get("trace_path") if rec else None
        if tp:
            p = Path(tp) if Path(tp).is_absolute() else ROOT / tp
            trace = C.jload(p, {}) or {}
        pj = g_kwargs(rec, trace)
        g_proj[sid] = pj
        regions = pj.get("valid_regions") or []
        bboxes = []
        for reg in regions:
            if isinstance(reg, dict):
                b = reg.get("bbox") or reg.get("bbox_normalized_1000") or reg.get("bbox_norm")
                if isinstance(b, list) and len(b) == 4:
                    bboxes.append(b)
        grid, meta = C.target_from_bboxes(bboxes)
        if meta is None:
            meta = {}
        meta["valid_prediction"] = bool(regions)
        g_pred_targets[sid] = (grid, meta)
        # preserve trace path for later scripts
        g_meta[sid] = {"synthesis_status": rec.get("synthesis_status") if rec else None,
                       "trace_path": tp, "valid_regions_n": len(regions)}
        if (k + 1) % 500 == 0:
            print(f"  G projection {k+1}/{len(sids)}", flush=True)

    # I raw
    i_raw = C.load_i_raw()
    # J det/loc
    j_det, j_loc = C.load_j_records()
    # GT mask targets
    gt_targets = {}
    for sid in sids:
        t = truth[sid]
        if t.get("truth_local") == "Tampered" and t.get("mask_rel"):
            mp = C.DATA / t["mask_rel"]
            grid, meta = C.target_from_mask(mp, t.get("mask_area_ratio"), t.get("mask_multi_region"))
            if meta.get("n_regions") == 0 and not mp.exists():
                meta["missing_mask_file"] = True
            gt_targets[sid] = (grid, meta)
        else:
            gt_targets[sid] = (None, None)
    # J prediction mask targets
    j_pred_targets = {}
    for sid in sids:
        lr = j_loc.get(sid) or {}
        if lr.get("status") == "valid_nonempty_mask" and lr.get("pred_mask_path"):
            mp = Path(lr["pred_mask_path"])
            if not mp.is_absolute():
                mp = ROOT / mp
            grid, meta = C.target_from_mask(mp)
            meta["mask_path"] = lr.get("pred_mask_path")
            meta["status"] = lr.get("status")
            meta["valid_prediction"] = True
            j_pred_targets[sid] = (grid, meta)
        else:
            j_pred_targets[sid] = (None, {"status": lr.get("status"), "kind": "none"})

    # ---------------- per-group explanation profiles ----------------
    by_group = {g: {} for g in GROUPS}
    mention_lines = []
    extra_meta = {g: {} for g in GROUPS}
    for k, sid in enumerate(sids):
        t = truth[sid]
        # G
        rec_g = g_recs.get(sid) or {}
        tr_g = {}
        tp = rec_g.get("trace_path")
        if tp:
            p = Path(tp) if Path(tp).is_absolute() else ROOT / tp
            tr_g = C.jload(p, {}) or {}
        text_g = rec_g.get("synthesis") or ""
        pj = g_proj.get(sid) or {}
        # recompute projection with trace only if needed consistent
        if pj.get("formal_overall") is None and rec_g:
            pj2 = g_kwargs(rec_g, tr_g)
            g_proj[sid] = pj2; pj = pj2
        extra_g = {
            "record_abnormal_char": False,
            "record_repetition": bool(rec_g.get("synthesis_truncated")) if rec_g.get("synthesis") else False,
            "record_truncated": bool(rec_g.get("synthesis_truncated")) if rec_g.get("synthesis") else False,
            "final_formal_overall": pj.get("formal_overall"),
            "final_formal_local": pj.get("formal_local"),
            "synthesis_status": rec_g.get("synthesis_status"),
            "verdict": rec_g.get("verdict"), "local_manipulation": rec_g.get("local_manipulation"),
            "synthesis_failure_reason": rec_g.get("synthesis_failure_reason"),
        }
        if text_g:
            prof_g = C.complete_explanation_profile(text_g, "G", rec=None, extra_flags=extra_g)
            prof_g["content_domain_match_proxy"] = content_domain_match(prof_g, t)
        else:
            # explicit separate no-synthesis profile (never substitute report/reasoning)
            prof_g = C.complete_explanation_profile("", "G", rec=None, extra_flags=extra_g)
            prof_g.update({"missing_reason": "no_synthesis",
                           "synthesis_status": rec_g.get("synthesis_status"),
                           "content_domain_match_proxy": None})
        # attach fields
        prof_g["group"] = "G"; prof_g["group_label"] = G_LABEL["G"]; prof_g["sample_id"] = sid
        prof_g["gt_consistency"] = gt_eval_for(prof_g, t, gt_targets)
        prof_g["pred_consistency"] = pred_eval_for(prof_g, g_pred_targets[sid][0], g_pred_targets[sid][1], "G")
        by_group["G"][sid] = prof_g

        # I
        rec_i = i_raw.get(sid) or {}
        text_i = rec_i.get("response_official") or rec_i.get("generated_text") or rec_i.get("full_decode") or ""
        extra_i = {
            "record_abnormal_char": bool(rec_i.get("abnormal_char_flag")),
            "record_repetition": bool(rec_i.get("repetition_flag")),
            "record_truncated": bool(rec_i.get("reached_256_limit")),
            "official_label": rec_i.get("official_label"),
            "outcome_category": rec_i.get("outcome_category"),
            "explanation_present_record": rec_i.get("explanation_present"),
            "final_formal_overall": rec_i.get("official_label"),
            "final_formal_local": None,
        }
        if text_i:
            prof_i = C.complete_explanation_profile(text_i, "I", rec=rec_i, extra_flags=extra_i)
            prof_i["content_domain_match_proxy"] = content_domain_match(prof_i, t)
        else:
            prof_i = C.complete_explanation_profile("", "I", rec=rec_i, extra_flags=extra_i)
            prof_i.update({"missing_reason": "no_response", "content_domain_match_proxy": None})
        prof_i["group"] = "I"; prof_i["group_label"] = G_LABEL["I"]; prof_i["sample_id"] = sid
        prof_i["gt_consistency"] = gt_eval_for(prof_i, t, gt_targets)
        prof_i["pred_consistency"] = pred_eval_for(prof_i, None, None, "I")
        by_group["I"][sid] = prof_i

        # J
        rec_j = j_det.get(sid) or {}
        text_j = rec_j.get("raw_output") or ""
        diag_j = rec_j.get("diagnostics") or {}
        lr = j_loc.get(sid) or {}
        extra_j = {
            "record_abnormal_char": bool(diag_j.get("abnormal_char_flag")),
            "record_repetition": bool(diag_j.get("repetition_flag")),
            "record_truncated": bool(rec_j.get("truncated") or diag_j.get("reached_max_new_tokens")),
            "final_formal_overall": (rec_j.get("parsed") or {}).get("unified_overall"),
            "final_formal_local": (rec_j.get("parsed") or {}).get("dte_local_text"),
            "parse_status": (rec_j.get("parsed") or {}).get("parse_status"),
            "parse_rule": (rec_j.get("parsed") or {}).get("parse_rule"),
            "dtg_label": (rec_j.get("dtg") or {}).get("label"),
            "route_mismatch_type": (rec_j.get("route") or {}).get("route_mismatch_type"),
            "loc_status": lr.get("status"),
        }
        if text_j:
            prof_j = C.complete_explanation_profile(text_j, "J", rec=rec_j, extra_flags=extra_j)
            prof_j["content_domain_match_proxy"] = content_domain_match(prof_j, t)
        else:
            prof_j = C.complete_explanation_profile("", "J", rec=rec_j, extra_flags=extra_j)
            prof_j.update({"missing_reason": "no_dte_response", "content_domain_match_proxy": None})
        prof_j["group"] = "J"; prof_j["group_label"] = G_LABEL["J"]; prof_j["sample_id"] = sid
        prof_j["gt_consistency"] = gt_eval_for(prof_j, t, gt_targets)
        prof_j["pred_consistency"] = pred_eval_for(prof_j, j_pred_targets[sid][0], j_pred_targets[sid][1], "J")
        by_group["J"][sid] = prof_j

        # collect mentions jsonl (compact)
        for g, prof in (("G", prof_g), ("I", prof_i), ("J", prof_j)):
            for seg in prof.get("segments") or []:
                mention_lines.append({"sample_id": sid, "group": G_LABEL[g], "field": "primary",
                                      **{k: seg.get(k) for k in (
                                          "sentence_index", "sentence", "modality", "affirmative_abnormal",
                                          "negated", "hypothetical", "excluded", "descriptive", "has_anomaly_terms",
                                          "anomaly_terms", "object_terms", "object_categories", "object_domains",
                                          "direction_terms", "mapped_directions", "depth_terms",
                                          "direction_region", "evidence_types", "generic_forensic_only",
                                          "scope", "has_expert_mention", "has_reason_cue",
                                          "reliable_spatial", "affirmative_local_abnormal",
                                          "affirmative_global_abnormal", "object_only_affirmative")}})
        if (k + 1) % 500 == 0:
            print(f"  profiles {k+1}/{len(sids)}", flush=True)

    # save mentions jsonl
    if not args.no_write:
        with (ANALYSIS / "sentence_mentions_2000.jsonl").open("w", encoding="utf-8") as fh:
            for m in mention_lines:
                fh.write(json.dumps(m, ensure_ascii=False) + "\n")

    # per-group per-image outputs
    per_group_rows = {g: [] for g in GROUPS}
    combined_by_sid = {sid: {} for sid in sids}
    for g in GROUPS:
        jl = []
        csv_rows = []
        for sid in sids:
            p = by_group[g][sid]
            t = truth[sid]
            row = {"sample_id": sid, "group": G_LABEL[g],
                   "truth_group": t["truth_group"], "truth_overall": t["truth_overall"],
                   "truth_local": t["truth_local"], "dataset": t["dataset"],
                   "content_class": t["content_class"], "module": t["module"],
                   "mask_kind": t.get("mask_kind"),
                   "final_formal_overall": p.get("final_formal_overall"),
                   "final_formal_local": p.get("final_formal_local"),
                   **field_flat(p),
                   "gt_consistency": {k: v for k, v in (p.get("gt_consistency") or {}).items()
                                      if k != "mention_results"},
                   "gt_mention_results": (p.get("gt_consistency") or {}).get("mention_results"),
                   "pred_consistency": {k: v for k, v in (p.get("pred_consistency") or {}).items()
                                        if k != "mention_results"},
                   "pred_mention_results": (p.get("pred_consistency") or {}).get("mention_results"),
                   "detemplated_text": p.get("detemplated_text"),
                   "segments_n_saved": len(p.get("segments") or []),
                   "prediction_present": (p.get("pred_consistency") or {}).get("prediction_present"),
                   }
            jl.append(row)
            flat = dict(row)
            for k in ("gt_consistency", "pred_consistency", "gt_mention_results", "pred_mention_results",
                      "segments", "detemplated_text", "anomaly_terms"):
                if k in flat:
                    if isinstance(flat[k], (dict, list)):
                        flat[k] = json.dumps(flat[k], ensure_ascii=False)
            # drop very long raw lists in CSV? keep json for evidence types/object domains
            for k in ("object_terms", "object_domains", "evidence_types", "anomaly_affirmative_evidence_types",
                      "direction_terms", "mapped_directions"):
                flat[k] = "|".join(str(x) for x in (flat.get(k) or []))
            if "gt_consistency" in flat and isinstance(flat["gt_consistency"], dict):
                flat["gt_status"] = flat["gt_consistency"].get("status")
                flat["gt_detail_status"] = flat["gt_consistency"].get("detail_status")
                flat["gt_containment"] = flat["gt_consistency"].get("max_containment")
                flat.pop("gt_consistency", None)
            if "pred_consistency" in flat and isinstance(flat["pred_consistency"], dict):
                flat["pred_status"] = flat["pred_consistency"].get("status")
                flat["pred_containment"] = flat["pred_consistency"].get("max_containment")
                flat.pop("pred_consistency", None)
            csv_rows.append(flat)
            combined_by_sid[sid][g] = row
        per_group_rows[g] = jl
        if not args.no_write:
            C.jwrite(ANALYSIS / f"explanation_{G_LABEL[g]}_per_image.json", jl)
            C.wcsv(ANALYSIS / f"explanation_{G_LABEL[g]}_per_image.csv", csv_rows)
    # combined compact wide JSON for downstream/review_delta
    compact = []
    for sid in sids:
        t = truth[sid]
        compact.append({"sample_id": sid,
                        "truth": {k: t.get(k) for k in (
                            "batch", "order", "dataset", "module", "truth_group", "truth_overall",
                            "truth_local", "content_class", "content_label", "edit_method", "generator",
                            "mask_kind", "mask_area_ratio", "mask_rel", "localization_primary_metric_eligible",
                            "mask_subsets", "history_unseen_dataset")},
                        "groups": {G_LABEL[g]: combined_by_sid[sid][g] for g in GROUPS}})
    if not args.no_write:
        C.jwrite(ANALYSIS / "explanation_combined_2000.json", compact)

    # ---------------- aggregate summaries ----------------
    def agg_explanation(g):
        rows = per_group_rows[g]
        avail = [r for r in rows if r.get("explanation_available")]
        n = len(rows); na = len(avail)
        def cnt(field):
            return sum(1 for r in avail if r.get(field))
        def rt(field):
            return C.rate(cnt(field), na)
        tier = collections.Counter(r.get("completeness_tier") for r in avail)
        spec = collections.Counter(r.get("specificity_tier") for r in avail)
        comp_tiers = ["complete_specific", "partial", "generic_forensic_only", "weak_or_vague",
                      "label_only_or_boilerplate", "empty"]
        spec_tiers = ["specific_object_location_and_evidence", "specific_object_and_evidence",
                      "specific_object_and_location", "specific_object_only", "location_only",
                      "generic_forensic_only", "label_only_or_boilerplate", "vague_or_other"]
        ev_counts = {name: sum(1 for r in avail if name in (r.get("evidence_types") or []))
                     for name, _ in C.EVIDENCE_TYPES}
        ev_aff_counts = {name: sum(1 for r in avail if name in (r.get("anomaly_affirmative_evidence_types") or []))
                         for name, _ in C.EVIDENCE_TYPES}
        match_vals = [r.get("content_domain_match_proxy") for r in rows if r.get("content_domain_match_proxy") is not None]
        return {
            "group": G_LABEL[g], "n_total": n, "n_available": na,
            "n_missing": n - na,
            "missing_reasons": dict(collections.Counter(r.get("missing_reason") or ("none" if r.get("explanation_available") else "unknown") for r in rows)),
            "explanation_available_rate": C.rate(na, n),
            "explicit_overall_judgment_n": cnt("explicit_overall_judgment"), "explicit_overall_judgment_rate": rt("explicit_overall_judgment"),
            "explicit_local_judgment_n": cnt("explicit_local_judgment"), "explicit_local_judgment_rate": rt("explicit_local_judgment"),
            "explicit_any_judgment_n": cnt("explicit_any_judgment"), "explicit_any_judgment_rate": rt("explicit_any_judgment"),
            "stated_verdict_available_n": sum(1 for r in avail if r.get("stated_overall_label") in ("Real", "Fake", "Uncertain")),
            "stated_verdict_matches_final_n": sum(1 for r in avail if r.get("stated_overall_label") in ("Real", "Fake", "Uncertain")
                                                  and r.get("stated_overall_label") == r.get("final_formal_overall")),
            "stated_verdict_matches_final_rate": C.rate(sum(1 for r in avail if r.get("stated_overall_label") in ("Real", "Fake", "Uncertain")
                                                             and r.get("stated_overall_label") == r.get("final_formal_overall")),
                                                         sum(1 for r in avail if r.get("stated_overall_label") in ("Real", "Fake", "Uncertain"))),
            "has_concrete_content_n": cnt("has_concrete_content"), "has_concrete_content_rate": rt("has_concrete_content"),
            "has_suspicious_object_or_region_n": cnt("has_suspicious_object_or_region"),
            "has_suspicious_object_or_region_rate": rt("has_suspicious_object_or_region"),
            "negative_explanation_adequate_n": cnt("negative_explanation_adequate"),
            "negative_explanation_adequate_rate": rt("negative_explanation_adequate"),
            "has_anomaly_or_normality_description_n": cnt("has_anomaly_or_normality_description"),
            "has_anomaly_or_normality_description_rate": rt("has_anomaly_or_normality_description"),
            "has_basis_or_evidence_n": cnt("has_basis_or_evidence"), "has_basis_or_evidence_rate": rt("has_basis_or_evidence"),
            "label_only_proxy_n": cnt("label_only_proxy"), "label_only_proxy_rate": rt("label_only_proxy"),
            "label_only_strict_proxy_n": cnt("label_only_strict_proxy"), "label_only_strict_proxy_rate": rt("label_only_strict_proxy"),
            "boilerplate_only_proxy_n": cnt("boilerplate_only_proxy"), "boilerplate_only_proxy_rate": rt("boilerplate_only_proxy"),
            "vague_generic_only_proxy_n": cnt("vague_generic_only_proxy"), "vague_generic_only_proxy_rate": rt("vague_generic_only_proxy"),
            "has_object_and_location_n": cnt("has_object_and_location"), "has_object_and_location_rate": rt("has_object_and_location"),
            "has_object_and_evidence_n": cnt("has_object_and_evidence"), "has_object_and_evidence_rate": rt("has_object_and_evidence"),
            "generic_forensic_only_n": cnt("generic_forensic_only"), "generic_forensic_only_rate": rt("generic_forensic_only"),
            "lighting_shadow_any_n": cnt("lighting_shadow_any"), "lighting_shadow_any_rate": rt("lighting_shadow_any"),
            "lighting_shadow_generic_clause_n": cnt("lighting_shadow_generic_clause"),
            "lighting_shadow_generic_clause_rate": rt("lighting_shadow_generic_clause"),
            "has_affirmative_abnormal_n": cnt("has_affirmative_abnormal"), "has_affirmative_abnormal_rate": rt("has_affirmative_abnormal"),
            "has_negative_statement_n": cnt("has_negative_statement"), "has_negative_statement_rate": rt("has_negative_statement"),
            "has_reliable_spatial_affirmative_n": cnt("has_reliable_spatial_affirmative"),
            "has_reliable_spatial_affirmative_rate": rt("has_reliable_spatial_affirmative"),
            "record_abnormal_char_n": sum(1 for r in rows if r.get("record_abnormal_char")),
            "record_repetition_n": sum(1 for r in rows if r.get("record_repetition")),
            "record_truncated_n": sum(1 for r in rows if r.get("record_truncated")),
            "text_abnormal_char_n": sum(1 for r in avail if r.get("abnormal_char_flag")),
            "text_repetition_n": sum(1 for r in avail if r.get("repetition_flag_text")),
            "completeness_tier_counts": {k: tier.get(k, 0) for k in comp_tiers},
            "completeness_tier_rates": {k: C.rate(tier.get(k, 0), na) for k in comp_tiers},
            "specificity_tier_counts": {k: spec.get(k, 0) for k in spec_tiers},
            "specificity_tier_rates": {k: C.rate(spec.get(k, 0), na) for k in spec_tiers},
            "evidence_types_n": ev_counts, "evidence_types_rate": {k: C.rate(v, na) for k, v in ev_counts.items()},
            "anomaly_affirmative_evidence_types_n": ev_aff_counts,
            "content_domain_match_proxy_n": sum(1 for x in match_vals if x is True),
            "content_domain_match_proxy_rate": C.rate(sum(1 for x in match_vals if x is True), len(match_vals)),
            "content_domain_match_proxy_denom": len(match_vals),
            "avg_segments_n": round(sum(r.get("segments_n") or 0 for r in avail) / na, 2) if na else None,
            "avg_raw_chars": round(sum(r.get("raw_chars") or 0 for r in avail) / na, 1) if na else None,
            "avg_detemplated_chars": round(sum(r.get("detemplated_chars") or 0 for r in avail) / na, 1) if na else None,
        }

    expl_summary = {G_LABEL[g]: agg_explanation(g) for g in GROUPS}
    # template stats need raw texts and profiles; pull from records via sid maps
    template_summaries = {}
    for g in GROUPS:
        trows = []
        for sid in sids:
            p = by_group[g][sid]
            if g == "G":
                raw = (g_recs.get(sid) or {}).get("synthesis") or ""
            elif g == "I":
                raw = (i_raw.get(sid) or {}).get("response_official") or (i_raw.get(sid) or {}).get("generated_text") or ""
            else:
                raw = (j_det.get(sid) or {}).get("raw_output") or ""
            trows.append({"sample_id": sid, "_raw_text": raw, "_profile": p, "truth": truth[sid]})
        template_summaries[G_LABEL[g]] = template_stats_for_group(trows, g)

    # ---------------- consistency summaries ----------------
    def consistency_summary(g, subset_ids, target_kind="gt"):
        rows = per_group_rows[g]
        id_set = set(subset_ids)
        out = {"group": G_LABEL[g], "subset": target_kind, "n": len(subset_ids)}
        statuses = collections.Counter()
        detail = collections.Counter()
        eval_n = 0; caution_n = 0
        contain_vals = []
        for sid in subset_ids:
            p = by_group[g][sid]
            r = p.get("gt_consistency") if target_kind == "gt" else p.get("pred_consistency")
            st = r.get("status")
            statuses[st] += 1
            detail[r.get("detail_status") or st] += 1
            if target_kind == "gt":
                if r.get("spatial_evaluable"):
                    eval_n += 1
                if r.get("caution_large_or_multiregion"):
                    caution_n += 1
            else:
                if r.get("spatial_evaluable"):
                    eval_n += 1
                if r.get("caution_large_or_multiregion"):
                    caution_n += 1
            if isinstance(r.get("max_containment"), (int, float)):
                contain_vals.append(r["max_containment"])
        out.update({
            "evaluable_n": eval_n, "evaluable_rate": C.rate(eval_n, len(subset_ids)),
            "status_counts": dict(statuses), "detail_counts": dict(detail),
            "consistent_n": statuses.get("consistent", 0),
            "partial_n": statuses.get("partial", 0),
            "contradictory_n": statuses.get("contradictory", 0),
            "consistent_rate_all": C.rate(statuses.get("consistent", 0), len(subset_ids)),
            "consistent_rate_evaluable": C.rate(statuses.get("consistent", 0), eval_n),
            "partial_rate_evaluable": C.rate(statuses.get("partial", 0), eval_n),
            "contradictory_rate_evaluable": C.rate(statuses.get("contradictory", 0), eval_n),
            "caution_large_or_multiregion_n": caution_n,
            "mean_max_containment": C.mean(contain_vals),
            "prediction_present_n": sum(1 for sid in subset_ids if (by_group[g][sid].get("pred_consistency") or {}).get("prediction_present")),
        })
        return out

    edited_ids = [s for s in sids if truth[s]["truth_local"] == "Tampered"]
    primary_ids = [s for s in sids if truth[s].get("localization_primary_metric_eligible")]
    gt_consistency = {}
    pred_consistency = {}
    for g in GROUPS:
        gt_consistency[G_LABEL[g]] = {
            "edited_800": consistency_summary(g, edited_ids, "gt"),
            "primary_783": consistency_summary(g, primary_ids, "gt"),
            "all_2000": consistency_summary(g, sids, "gt"),
        }
        if g in ("G", "J"):
            pred_consistency[G_LABEL[g]] = {
                "all_2000": consistency_summary(g, sids, "pred"),
                "edited_800": consistency_summary(g, edited_ids, "pred"),
                "primary_783": consistency_summary(g, primary_ids, "pred"),
            }
        else:
            pred_consistency[G_LABEL[g]] = {"all_2000": {"group": G_LABEL[g], "n": len(sids), "status_counts": {"N/A_no_native_localization": len(sids)},
                                                          "note": "FakeVLM has no native localization output"}}

    # ---------------- stratified table ----------------
    stratum_rows = []
    dims = [("truth_group", lambda t: t.get("truth_group")),
            ("dataset", lambda t: t.get("dataset")),
            ("content_class", lambda t: t.get("content_class")),
            ("module", lambda t: t.get("module")),
            ("mask_kind", lambda t: t.get("mask_kind") if t.get("truth_local") == "Tampered" else None)]
    # global det text per group for unique rate inside stratum
    det_norm_by_group = {}
    for g in GROUPS:
        det_norm_by_group[g] = {sid: (by_group[g][sid].get("detemplated_text") or "") for sid in sids}
    for dim, fn in dims:
        vals = sorted({str(fn(truth[s])) for s in sids if fn(truth[s]) is not None})
        for val in vals:
            ids = [s for s in sids if str(fn(truth[s])) == val]
            for g in GROUPS:
                avail = [s for s in ids if by_group[g][s].get("explanation_available")]
                n = len(ids); na = len(avail)
                if na == 0:
                    continue
                def cnt_field(f):
                    return sum(1 for s in avail if by_group[g][s].get(f))
                def rt_field(f):
                    return C.rate(cnt_field(f), na)
                edited_sub = [s for s in ids if truth[s]["truth_local"] == "Tampered"]
                primary_sub = [s for s in ids if truth[s].get("localization_primary_metric_eligible")]
                def gt_counts(sub):
                    c = collections.Counter()
                    for s in sub:
                        st = (by_group[g][s].get("gt_consistency") or {}).get("status")
                        c[st] += 1
                    return dict(c)
                def pred_counts(sub):
                    c = collections.Counter()
                    for s in sub:
                        st = (by_group[g][s].get("pred_consistency") or {}).get("status")
                        c[st] += 1
                    return dict(c)
                dets = [det_norm_by_group[g][s] for s in avail]
                uniq = len(set(x for x in dets if x))
                stratum_rows.append({
                    "dimension": dim, "stratum": val, "group": G_LABEL[g],
                    "n": n, "n_available": na, "explanation_available_rate": C.rate(na, n),
                    "explicit_any_judgment_rate": rt_field("explicit_any_judgment"),
                    "has_concrete_content_rate": rt_field("has_concrete_content"),
                    "has_suspicious_object_or_region_rate": rt_field("has_suspicious_object_or_region"),
                    "has_anomaly_or_normality_description_rate": rt_field("has_anomaly_or_normality_description"),
                    "has_basis_or_evidence_rate": rt_field("has_basis_or_evidence"),
                    "label_only_proxy_rate": rt_field("label_only_proxy"),
                    "vague_generic_only_proxy_rate": rt_field("vague_generic_only_proxy"),
                    "object_and_location_rate": rt_field("has_object_and_location"),
                    "generic_forensic_only_rate": rt_field("generic_forensic_only"),
                    "lighting_shadow_any_rate": rt_field("lighting_shadow_any"),
                    "lighting_shadow_generic_clause_rate": rt_field("lighting_shadow_generic_clause"),
                    "has_reliable_spatial_affirmative_rate": rt_field("has_reliable_spatial_affirmative"),
                    "detemplated_unique_rate": C.rate(uniq, na),
                    "edited_n": len(edited_sub),
                    "gt_edited_status_counts": gt_counts(edited_sub),
                    "gt_edited_consistent_n": sum(1 for s in edited_sub if (by_group[g][s].get("gt_consistency") or {}).get("status") == "consistent"),
                    "gt_edited_partial_n": sum(1 for s in edited_sub if (by_group[g][s].get("gt_consistency") or {}).get("status") == "partial"),
                    "gt_edited_contradictory_n": sum(1 for s in edited_sub if (by_group[g][s].get("gt_consistency") or {}).get("status") == "contradictory"),
                    "primary_n": len(primary_sub),
                    "gt_primary_status_counts": gt_counts(primary_sub),
                    "gt_primary_consistent_n": sum(1 for s in primary_sub if (by_group[g][s].get("gt_consistency") or {}).get("status") == "consistent"),
                    "gt_primary_partial_n": sum(1 for s in primary_sub if (by_group[g][s].get("gt_consistency") or {}).get("status") == "partial"),
                    "gt_primary_contradictory_n": sum(1 for s in primary_sub if (by_group[g][s].get("gt_consistency") or {}).get("status") == "contradictory"),
                    "pred_all_status_counts": pred_counts(ids) if g in ("G", "J") else {},
                    "pred_primary_status_counts": pred_counts(primary_sub) if g in ("G", "J") else {},
                })

    # ---------------- paired statistics ----------------
    paired_rows = []
    common_ids = [s for s in sids if by_group["G"][s].get("explanation_available")]
    # explanation binary metrics
    metrics = [
        ("explicit_overall_judgment", "explicit_overall_judgment"),
        ("explicit_any_judgment", "explicit_any_judgment"),
        ("has_concrete_content", "has_concrete_content"),
        ("has_suspicious_object_or_region", "has_suspicious_object_or_region"),
        ("has_anomaly_or_normality_description", "has_anomaly_or_normality_description"),
        ("has_basis_or_evidence", "has_basis_or_evidence"),
        ("label_only_proxy", "label_only_proxy"),
        ("vague_generic_only_proxy", "vague_generic_only_proxy"),
        ("has_object_and_location", "has_object_and_location"),
        ("generic_forensic_only", "generic_forensic_only"),
        ("lighting_shadow_any", "lighting_shadow_any"),
        ("lighting_shadow_generic_clause", "lighting_shadow_generic_clause"),
        ("has_reliable_spatial_affirmative", "has_reliable_spatial_affirmative"),
    ]
    def binval(p, field):
        if not p.get("explanation_available"):
            return None
        return 1 if p.get(field) else 0
    for pair in [("G", "J"), ("G", "I"), ("I", "J")]:
        a, b = pair
        for mname, mfield in metrics:
            va = [binval(by_group[a][s], mfield) for s in common_ids]
            vb = [binval(by_group[b][s], mfield) for s in common_ids]
            st = C.paired_binary(va, vb, ids=common_ids)
            if st:
                paired_rows.append({"dimension": "explanation_quality", "metric": mname, "pair": f"{G_LABEL[a]}_vs_{G_LABEL[b]}",
                                    "baseline": G_LABEL[a], "control": G_LABEL[b], **st})
        for ctype in C.EVIDENCE_TYPES:
            name = ctype[0]
            va = [1 if (by_group[a][s].get("explanation_available") and name in (by_group[a][s].get("evidence_types") or [])) else (0 if by_group[a][s].get("explanation_available") else None) for s in common_ids]
            vb = [1 if (by_group[b][s].get("explanation_available") and name in (by_group[b][s].get("evidence_types") or [])) else (0 if by_group[b][s].get("explanation_available") else None) for s in common_ids]
            st = C.paired_binary(va, vb, ids=common_ids)
            if st:
                paired_rows.append({"dimension": "evidence_type", "metric": name, "pair": f"{G_LABEL[a]}_vs_{G_LABEL[b]}",
                                    "baseline": G_LABEL[a], "control": G_LABEL[b], **st})
    # GT consistency paired: coverage (evaluable) and consistency among all/edited & primary
    for sub_name, sub_ids in (("edited_800", edited_ids), ("primary_783", primary_ids)):
        for pair in [("G", "J"), ("G", "I"), ("I", "J")]:
            a, b = pair
            for metric_name, fn in (
                ("gt_spatial_evaluable", lambda p: 1 if p.get("explanation_available") and (p.get("gt_consistency") or {}).get("spatial_evaluable") else (None if not p.get("explanation_available") else 0)),
                ("gt_consistent_all_denom", lambda p: 1 if p.get("explanation_available") and (p.get("gt_consistency") or {}).get("status") == "consistent" else (None if not p.get("explanation_available") else 0)),
                ("gt_contradictory_all_denom", lambda p: 1 if p.get("explanation_available") and (p.get("gt_consistency") or {}).get("status") == "contradictory" else (None if not p.get("explanation_available") else 0)),
            ):
                va = [fn(by_group[a][s]) for s in sub_ids]
                vb = [fn(by_group[b][s]) for s in sub_ids]
                st = C.paired_binary(va, vb, ids=sub_ids)
                if st:
                    paired_rows.append({"dimension": f"explanation_gt_{sub_name}", "metric": metric_name,
                                        "pair": f"{G_LABEL[a]}_vs_{G_LABEL[b]}", "baseline": G_LABEL[a],
                                        "control": G_LABEL[b], **st})
            # among both evaluable
            both_eval = [s for s in sub_ids if by_group[a][s].get("explanation_available") and by_group[b][s].get("explanation_available")
                         and (by_group[a][s].get("gt_consistency") or {}).get("spatial_evaluable")
                         and (by_group[b][s].get("gt_consistency") or {}).get("spatial_evaluable")]
            if both_eval:
                for metric_name, status in (("gt_consistent_among_both_evaluable", "consistent"),
                                            ("gt_contradictory_among_both_evaluable", "contradictory")):
                    va = [1 if (by_group[a][s].get("gt_consistency") or {}).get("status") == status else 0 for s in both_eval]
                    vb = [1 if (by_group[b][s].get("gt_consistency") or {}).get("status") == status else 0 for s in both_eval]
                    st = C.paired_binary(va, vb, ids=both_eval)
                    if st:
                        paired_rows.append({"dimension": f"explanation_gt_{sub_name}_both_evaluable", "metric": metric_name,
                                            "pair": f"{G_LABEL[a]}_vs_{G_LABEL[b]}", "baseline": G_LABEL[a],
                                            "control": G_LABEL[b], **st})
    # Explanation-prediction G vs J
    for sub_name, sub_ids in (("all_2000", sids), ("edited_800", edited_ids), ("primary_783", primary_ids)):
        for metric_name, fn in (
            ("pred_present", lambda p: 1 if p.get("explanation_available") and (p.get("pred_consistency") or {}).get("prediction_present") else (None if not p.get("explanation_available") else 0)),
            ("pred_spatial_evaluable", lambda p: 1 if p.get("explanation_available") and (p.get("pred_consistency") or {}).get("spatial_evaluable") else (None if not p.get("explanation_available") else 0)),
            ("pred_consistent_all_denom", lambda p: 1 if p.get("explanation_available") and (p.get("pred_consistency") or {}).get("status") == "consistent" else (None if not p.get("explanation_available") else 0)),
            ("pred_contradictory_all_denom", lambda p: 1 if p.get("explanation_available") and (p.get("pred_consistency") or {}).get("status") == "contradictory" else (None if not p.get("explanation_available") else 0)),
            ("text_negative_but_prediction_present", lambda p: 1 if p.get("explanation_available") and (p.get("pred_consistency") or {}).get("status") == "text_negative_but_prediction_present" else (None if not p.get("explanation_available") else 0)),
            ("text_affirmative_but_no_prediction", lambda p: 1 if p.get("explanation_available") and (p.get("pred_consistency") or {}).get("status") == "text_affirmative_but_no_prediction" else (None if not p.get("explanation_available") else 0)),
        ):
            va = [fn(by_group["G"][s]) for s in sub_ids]
            vb = [fn(by_group["J"][s]) for s in sub_ids]
            st = C.paired_binary(va, vb, ids=sub_ids)
            if st:
                paired_rows.append({"dimension": f"explanation_prediction_{sub_name}", "metric": metric_name,
                                    "pair": f"{G_LABEL['G']}_vs_{G_LABEL['J']}", "baseline": G_LABEL["G"],
                                    "control": G_LABEL["J"], **st})
        both_eval = [s for s in sub_ids if by_group["G"][s].get("explanation_available") and by_group["J"][s].get("explanation_available")
                     and (by_group["G"][s].get("pred_consistency") or {}).get("spatial_evaluable")
                     and (by_group["J"][s].get("pred_consistency") or {}).get("spatial_evaluable")]
        if both_eval:
            for status in ("consistent", "contradictory"):
                va = [1 if (by_group["G"][s].get("pred_consistency") or {}).get("status") == status else 0 for s in both_eval]
                vb = [1 if (by_group["J"][s].get("pred_consistency") or {}).get("status") == status else 0 for s in both_eval]
                st = C.paired_binary(va, vb, ids=both_eval)
                if st:
                    paired_rows.append({"dimension": f"explanation_prediction_{sub_name}_both_evaluable",
                                        "metric": f"pred_{status}_among_both_evaluable",
                                        "pair": f"{G_LABEL['G']}_vs_{G_LABEL['J']}",
                                        "baseline": G_LABEL["G"], "control": G_LABEL["J"], **st})

    # ---------------- localization x explanation cross table (Table5) ----------------
    cross_rows = []
    cross_summary = {}
    for g in ("G", "J"):
        label = G_LABEL[g]
        for sid in primary_ids:
            p = by_group[g][sid]
            t = truth[sid]
            if g == "G":
                gw = g_wide.get(sid) or {}
                iou_b = _to_float(gw.get("G_auto_deep__loc_iou_bbox"))
                iou_m = _to_float(gw.get("G_auto_deep__loc_iou_mask"))
                hit_b = bool(iou_b is not None and iou_b >= 0.1)
                hit_m = bool(iou_m is not None and iou_m >= 0.1)
                loc_source = "G_final_prediction_formal_existing"
            else:
                jw = j_wide.get(sid) or {}
                iou_b = _to_float(jw.get("J_iou_bbox"))
                iou_m = _to_float(jw.get("J_iou_mask"))
                hit_b = bool(jw.get("J_hit_bbox") in (True, "True", "true") or (iou_b is not None and iou_b >= 0.1))
                hit_m = bool(jw.get("J_hit_mask") in (True, "True", "true") or (iou_m is not None and iou_m >= 0.1))
                loc_source = "J_formal_mask_existing"
            gt_st = (p.get("gt_consistency") or {}).get("detail_status") or (p.get("gt_consistency") or {}).get("status")
            gt_best = (p.get("gt_consistency") or {}).get("status")
            pred_st = (p.get("pred_consistency") or {}).get("status")
            cross_rows.append({"sample_id": sid, "group": label, "truth_group": t["truth_group"],
                               "dataset": t["dataset"], "content_class": t["content_class"],
                               "mask_kind": t.get("mask_kind"), "truth_local": t["truth_local"],
                               "loc_iou_bbox_existing": iou_b, "loc_iou_mask_existing": iou_m,
                               "loc_hit_bbox": hit_b, "loc_hit_mask": hit_m, "loc_source": loc_source,
                               "gt_explanation_status": gt_best, "gt_explanation_detail": gt_st,
                               "pred_explanation_status": pred_st,
                               "explanation_available": p.get("explanation_available"),
                               "has_concrete_content": p.get("has_concrete_content"),
                               "label_only_proxy": p.get("label_only_proxy"),
                               "high_iou_ge_0.5": bool((iou_m or iou_b or 0) >= 0.5),
                               "high_iou_but_explanation_negative_or_contradictory": bool(
                                   ((iou_m or iou_b or 0) >= 0.5) and (
                                       (p.get("stated_overall_label") == "Real") or
                                       (gt_best == "contradictory") or p.get("label_only_proxy"))),
                               "explanation_pred_consistent_but_both_gt_low": bool(
                                   pred_st == "consistent" and not hit_b and not hit_m),
                               "text_negative_but_prediction_present": pred_st == "text_negative_but_prediction_present",
                               "text_affirmative_but_no_prediction": pred_st == "text_affirmative_but_no_prediction",
                               })
        # aggregate cross categories
        rows_g = [r for r in cross_rows if r["group"] == label]
        c = collections.Counter()
        for r in rows_g:
            c[(r["loc_hit_bbox"], r["gt_explanation_status"])] += 1
        combos = collections.Counter()
        for r in rows_g:
            combos[(r["gt_explanation_status"], r["loc_hit_bbox"])] += 1
        cross_summary[label] = {
            "n": len(rows_g),
            "prediction_gt_hit_bbox_n": sum(1 for r in rows_g if r["loc_hit_bbox"]),
            "prediction_gt_hit_mask_n": sum(1 for r in rows_g if r["loc_hit_mask"]),
            "gt_explanation_spatial_evaluable_n": sum(1 for r in rows_g if r["gt_explanation_status"] in ("consistent", "partial", "contradictory")),
            "gt_explanation_consistent_n": sum(1 for r in rows_g if r["gt_explanation_status"] == "consistent"),
            "gt_explanation_contradictory_n": sum(1 for r in rows_g if r["gt_explanation_status"] == "contradictory"),
            "gt_explanation_partial_n": sum(1 for r in rows_g if r["gt_explanation_status"] == "partial"),
            "status_by_loc_hit_bbox": {f"{st}|hit={hit}": v for (hit, st), v in c.items()},
            "combo_gt_status_x_loc_hit_bbox": {f"{st}|hit={hit}": v for (st, hit), v in combos.items()},
            "high_iou_ge_0.5_n": sum(1 for r in rows_g if r["high_iou_ge_0.5"]),
            "high_iou_but_explanation_negative_or_contradictory_n": sum(1 for r in rows_g if r["high_iou_but_explanation_negative_or_contradictory"]),
            "explanation_pred_consistent_but_both_gt_low_n": sum(1 for r in rows_g if r["explanation_pred_consistent_but_both_gt_low"]),
            "text_negative_but_prediction_present_n": sum(1 for r in rows_g if r["text_negative_but_prediction_present"]),
            "text_affirmative_but_no_prediction_n": sum(1 for r in rows_g if r["text_affirmative_but_no_prediction"]),
        }

    # ---------------- review sample 200 ----------------
    r200_ids, r200_meta = sample_review_200(truth, sids, seed=C.SEED)
    r200_rows = []
    for sid in r200_ids:
        t = truth[sid]
        r200_rows.append({"sample_id": sid, "batch": t.get("batch"), "order": t.get("order"),
                          "truth_group": t["truth_group"], "truth_overall": t["truth_overall"],
                          "truth_local": t["truth_local"], "dataset": t["dataset"],
                          "content_class": t["content_class"], "module": t["module"],
                          "edit_method": t.get("edit_method"), "mask_kind": t.get("mask_kind"),
                          "review_sample_200": True, "selection": "stratified_random_seed_14204"})

    # ---------------- write outputs ----------------
    if not args.no_write:
        C.jwrite(ANALYSIS / "explanation_quality_summary.json", expl_summary)
        C.wcsv(ANALYSIS / "explanation_quality_summary.csv",
               [{k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                 for k, v in r.items()} for r in expl_summary.values()])
        C.jwrite(ANALYSIS / "template_repetition_summary.json", template_summaries)
        C.wcsv(ANALYSIS / "template_repetition_summary.csv",
               [{k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                 for k, v in r.items() if k not in ("top_clauses", "top_lighting_clauses")}
                for r in template_summaries.values()])
        C.jwrite(ANALYSIS / "explanation_gt_consistency_summary.json", {"edited_ids_n": len(edited_ids), "primary_ids_n": len(primary_ids),
                                                                       "by_group": gt_consistency})
        gt_csv = []
        for _glabel, _gdata in gt_consistency.items():
            for k, v2 in _gdata.items():
                gt_csv.append({"group": v2.get("group"), "subset": k, "n": v2.get("n"),
                               "evaluable_n": v2.get("evaluable_n"), "evaluable_rate": v2.get("evaluable_rate"),
                               "consistent_n": v2.get("consistent_n"), "partial_n": v2.get("partial_n"),
                               "contradictory_n": v2.get("contradictory_n"),
                               "consistent_rate_all": v2.get("consistent_rate_all"),
                               "consistent_rate_evaluable": v2.get("consistent_rate_evaluable"),
                               "partial_rate_evaluable": v2.get("partial_rate_evaluable"),
                               "contradictory_rate_evaluable": v2.get("contradictory_rate_evaluable"),
                               "caution_large_or_multiregion_n": v2.get("caution_large_or_multiregion_n"),
                               "status_counts": json.dumps(v2.get("status_counts") or {}, ensure_ascii=False)})
        C.wcsv(ANALYSIS / "explanation_gt_consistency_summary.csv", gt_csv)
        C.jwrite(ANALYSIS / "explanation_prediction_consistency_summary.json", pred_consistency)
        C.wcsv(ANALYSIS / "explanation_prediction_consistency_summary.csv",
               [{"group": v2.get("group"), "subset": k, "n": v2.get("n"),
                 "evaluable_n": v2.get("evaluable_n"), "evaluable_rate": v2.get("evaluable_rate"),
                 "prediction_present_n": v2.get("prediction_present_n"),
                 "consistent_n": v2.get("consistent_n"), "partial_n": v2.get("partial_n"),
                 "contradictory_n": v2.get("contradictory_n"),
                 "consistent_rate_all": v2.get("consistent_rate_all"),
                 "consistent_rate_evaluable": v2.get("consistent_rate_evaluable"),
                 "text_negative_but_prediction_present_n": (v2.get("status_counts") or {}).get("text_negative_but_prediction_present", 0),
                 "text_affirmative_but_no_prediction_n": (v2.get("status_counts") or {}).get("text_affirmative_but_no_prediction", 0),
                 "status_counts": json.dumps(v2.get("status_counts") or {}, ensure_ascii=False)}
                for v in pred_consistency.values() for k, v2 in v.items() if isinstance(v2, dict) and "n" in v2])
        C.jwrite(ANALYSIS / "explanation_by_stratum.json", {"rows": stratum_rows})
        C.wcsv(ANALYSIS / "explanation_by_stratum.csv",
               [{k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                 for k, v in r.items()} for r in stratum_rows])
        C.jwrite(ANALYSIS / "paired_explanation_consistency.json", {"rows": paired_rows})
        C.wcsv(ANALYSIS / "paired_explanation_consistency.csv", paired_rows)
        C.jwrite(ANALYSIS / "localization_explanation_cross.json", {"summary": cross_summary, "rows_n": len(cross_rows)})
        C.wcsv(ANALYSIS / "localization_explanation_cross.csv", cross_rows)
        C.jwrite(ANALYSIS / "review_samples_200.json", {"meta": r200_meta, "samples": r200_rows})
        C.wcsv(ANALYSIS / "review_samples_200.csv", r200_rows)
        summary = {
            "schema": "benchmark2000_explanation_consistency_14204_summary/1",
            "generated_at": C.ts(),
            "scope": "offline reuse of G/I/J records/traces/truth; no model/expert rerun; automatic/rule proxies only",
            "n_samples": len(sids),
            "explanation_quality": expl_summary,
            "template_repetition": template_summaries,
            "gt_consistency": gt_consistency,
            "prediction_consistency": pred_consistency,
            "localization_explanation_cross": cross_summary,
            "paired_n_rows": len(paired_rows),
            "review_sample_200_meta": r200_meta,
        }
        C.jwrite(ANALYSIS / "summary_explanations_14204.json", summary)
        C.jwrite(C.OUT / "summary_explanations_14204.json", summary)
    print(json.dumps({"sids": len(sids), "mentions": len(mention_lines),
                      "G_no_synthesis": sum(1 for s in sids if not by_group["G"][s].get("explanation_available")),
                      "review200_n": len(r200_ids), "review200_ds_cov": r200_meta["dataset_coverage_n"],
                      "review200_cc_cov": r200_meta["content_coverage_n"]}, ensure_ascii=False))
    return 0


def _to_float(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except Exception:
        return None


if __name__ == "__main__":
    raise SystemExit(main())
