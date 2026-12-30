#!/usr/bin/env python3
"""§14.204 build incremental review delta package (JSON/CSV/file:// JS),
typical-issue set, random-200 marks, AI pre-review carry-through, blank human
review sheets and necessary G final-region overlay resources."""
from __future__ import annotations
import collections, csv, hashlib, json, shutil, sys, zipfile
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import explanation_consistency_14204_common as C

ANALYSIS = C.ANALYSIS
AUDIT = C.AUDIT
REVIEW = C.REVIEW_DELTA
DATA = REVIEW / "data"
CSVD = REVIEW / "csv"
ASSETS = REVIEW / "assets"
GOV = ASSETS / "g_final_regions"
FORMAL_REL = "../../benchmark2000_formal_14200/review/workbench"
J_REL = "../../benchmark2000_j_fakeshield_14203"


def jwrite(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def jwrite_compact(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def write_js(path, var, obj):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("window." + var + " = " + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + ";\n",
                    encoding="utf-8")


def wcsv(path, rows, fields=None):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        seen = set()
        for r in rows:
            for k in r:
                if k not in seen:
                    seen.add(k); fields.append(k)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            out = {}
            for k in fields:
                v = r.get(k)
                if isinstance(v, (dict, list)):
                    v = json.dumps(v, ensure_ascii=False)
                elif v is None:
                    v = ""
                out[k] = v
            w.writerow(out)


def load_csv_map(path, key_fields):
    out = {}
    p = Path(path)
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8")):
            out[tuple(r[k] for k in key_fields)] = r
    return out


def resource_map_template():
    return {
        "base_dir": "sft_data/benchmark2000_explanation_consistency_14204_20261230/review_delta",
        "original": FORMAL_REL + "/assets/images/<sid>.jpg",
        "thumb": FORMAL_REL + "/assets/thumbs/<sid>.jpg",
        "gt_mask": FORMAL_REL + "/assets/masks/<sid>.png",
        "gt_overlay": FORMAL_REL + "/assets/overlays/<sid>.jpg",
        "trufor_anomaly": FORMAL_REL + "/assets/maps/<sid>__trufor_anomaly.png",
        "trufor_reliability": FORMAL_REL + "/assets/maps/<sid>__trufor_reliability.png",
        "pim_response": FORMAL_REL + "/assets/maps/<sid>__pim_response.png",
        "formal_workbench_detail": FORMAL_REL + "/data/sample/<sid>.json",
        "J_mask": J_REL + "/localization/masks/<sid>.png",
        "J_overlay": J_REL + "/localization/overlays/<sid>.jpg",
        "J_workbench_detail": J_REL + "/review_j/data/sample/<sid>.json",
        "G_final_overlay": "assets/g_final_regions/<sid>.jpg",
    }


def resources_for(sid, truth, g_overlay_set):
    tpl = resource_map_template()
    out = {}
    for k in ("original", "thumb", "formal_workbench_detail", "J_workbench_detail"):
        out[k] = tpl[k].replace("<sid>", sid)
    if truth.get("mask_rel"):
        out["gt_mask"] = tpl["gt_mask"].replace("<sid>", sid)
        out["gt_overlay"] = tpl["gt_overlay"].replace("<sid>", sid)
        out["gt_mask_frozen"] = "../../../dataset/benchmark2000_v1/" + truth["mask_rel"]
    # expert heatmaps exist for all samples in formal workbench maps dir (per README asset count)
    for k in ("trufor_anomaly", "trufor_reliability", "pim_response"):
        out[k] = tpl[k].replace("<sid>", sid)
    # J mask/overlay only for valid mask or empty mask if file exists
    if (ROOT / "sft_data/benchmark2000_j_fakeshield_14203/localization/masks" / f"{sid}.png").exists():
        out["J_mask"] = tpl["J_mask"].replace("<sid>", sid)
        if (ROOT / "sft_data/benchmark2000_j_fakeshield_14203/localization/overlays" / f"{sid}.jpg").exists():
            out["J_overlay"] = tpl["J_overlay"].replace("<sid>", sid)
    if sid in g_overlay_set:
        out["G_final_overlay"] = tpl["G_final_overlay"].replace("<sid>", sid)
    return out


def make_g_overlays(gdetail_by_sid, target_sids):
    GOV.mkdir(parents=True, exist_ok=True)
    built = {}
    for sid in sorted(target_sids):
        g = gdetail_by_sid.get(sid) or {}
        regs = g.get("accepted_region_audits") or []
        bboxes = []
        for rr in regs:
            b = rr.get("bbox")
            if isinstance(b, list) and len(b) == 4:
                try:
                    bboxes.append([float(x) for x in b])
                except Exception:
                    pass
        if not bboxes:
            continue
        src = ROOT / "sft_data/benchmark2000_formal_14200/review/workbench/assets/images" / f"{sid}.jpg"
        if not src.exists():
            continue
        try:
            with Image.open(src) as im:
                im = im.convert("RGB")
                w, h = im.size
                scale = min(1.0, 768.0 / max(w, h))
                if scale < 1.0:
                    im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
                dr = ImageDraw.Draw(im)
                W, H = im.size
                for i, b in enumerate(bboxes):
                    y0, x0, y1, x1 = b
                    if max(y0, x0, y1, x1) <= 1.5:
                        y0, x0, y1, x1 = [v * 1000.0 for v in (y0, x0, y1, x1)]
                    # data bbox is [y0,x0,y1,x1] normalized 0..1000
                    px0 = int(max(0, min(W - 1, x0 / 1000.0 * W)))
                    py0 = int(max(0, min(H - 1, y0 / 1000.0 * H)))
                    px1 = int(max(0, min(W - 1, x1 / 1000.0 * W)))
                    py1 = int(max(0, min(H - 1, y1 / 1000.0 * H)))
                    if px1 <= px0: px1 = min(W - 1, px0 + 2)
                    if py1 <= py0: py1 = min(H - 1, py0 + 2)
                    dr.rectangle([px0, py0, px1, py1], outline=(255, 40, 40), width=max(2, min(W, H) // 200))
                    dr.text((px0 + 4, py0 + 4), f"G{i+1}", fill=(255, 40, 40))
                outp = GOV / f"{sid}.jpg"
                im.save(outp, quality=88, optimize=True)
            built[sid] = "assets/g_final_regions/" + sid + ".jpg"
        except Exception:
            continue
    return built


def main():
    C.ensure_dirs()
    for d in (DATA, CSVD, ASSETS, GOV):
        d.mkdir(parents=True, exist_ok=True)
    combined = C.jload(ANALYSIS / "explanation_combined_2000.json", [])
    if not combined:
        raise SystemExit("explanation_combined_2000.json missing")
    r200 = C.jload(ANALYSIS / "review_samples_200.json", {})
    r200_ids = {r["sample_id"] for r in (r200.get("samples") or [])}
    route = C.jload(AUDIT / "route94_detail.json", {}).get("samples", [])
    route_by_sid = {r["sample_id"]: r for r in route}
    gdetail = C.jload(AUDIT / "g_evidence_detail_2000.json", {}).get("samples", [])
    gdetail_by_sid = {r["sample_id"]: r for r in gdetail}
    cross = load_csv_map(ANALYSIS / "localization_explanation_cross.csv", ("sample_id", "group"))
    # mentions grouped
    mentions = collections.defaultdict(lambda: collections.defaultdict(list))
    mp = ANALYSIS / "sentence_mentions_2000.jsonl"
    if mp.exists():
        for line in mp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            m = json.loads(line)
            mentions[m["sample_id"]][m["group"]].append({k: m.get(k) for k in (
                "field", "sentence_index", "sentence", "modality", "affirmative_abnormal",
                "negated", "hypothetical", "excluded", "descriptive", "anomaly_terms",
                "object_terms", "object_categories", "object_domains", "direction_terms",
                "mapped_directions", "depth_terms", "direction_region", "evidence_types",
                "generic_forensic_only", "scope", "has_expert_mention", "has_reason_cue",
                "reliable_spatial", "affirmative_local_abnormal", "affirmative_global_abnormal",
                "object_only_affirmative")})
    # truth lookup from combined
    truth = {r["sample_id"]: r["truth"] for r in combined}
    by_sid = {r["sample_id"]: r for r in combined}
    glabels = ["G_auto_deep", "I_fakevlm", "J_fakeshield"]

    # ---------------- typical issue set ----------------
    issues = []  # rows: category, sample_id, group, reason, in_review_200
    def add_issue(cat, sid, group="", reason=""):
        if not sid or sid not in by_sid:
            return
        issues.append({"category": cat, "sample_id": sid, "group": group,
                       "reason": reason, "in_review_200": sid in r200_ids})

    # 1) all route94
    for r in route:
        add_issue("route94_official_route_anomaly", r["sample_id"], "J_fakeshield",
                  f"category={r.get('anomaly_category')}; status={r.get('mflm_status')}; "
                  f"truth_group={r.get('truth_group')}; mask_nonempty={r.get('mask_nonempty')}; "
                  f"iou_mask={r.get('iou_mask')}")
    # 2) high IoU but explanation negative/contradictory/label_only
    hi = [r for (sid, grp), r in cross.items() if r.get("high_iou_but_explanation_negative_or_contradictory") == "True"]
    hi.sort(key=lambda r: (-(float(r.get("loc_iou_mask_existing") or 0)), r["sample_id"]))
    for r in hi[:60]:
        add_issue("high_iou_but_explanation_suspicious", r["sample_id"], r["group"],
                  f"iou_bbox={r.get('loc_iou_bbox_existing')}; iou_mask={r.get('loc_iou_mask_existing')}; "
                  f"gt_explanation={r.get('gt_explanation_status')}; pred_explanation={r.get('pred_explanation_status')}")
    # 3) explanation clear/proxy-consistent with GT but localization wrong
    cl = [r for (sid, grp), r in cross.items()
          if r.get("gt_explanation_status") in ("consistent", "partial")
          and r.get("loc_hit_bbox") != "True" and r.get("loc_hit_mask") != "True"]
    cl.sort(key=lambda r: (r["group"], float(r.get("loc_iou_mask_existing") or 0), r["sample_id"]))
    per_g = collections.Counter()
    for r in cl:
        if per_g[r["group"]] >= 35:
            continue
        per_g[r["group"]] += 1
        add_issue("explanation_clear_but_localization_wrong", r["sample_id"], r["group"],
                  f"gt_explanation={r.get('gt_explanation_status')}; iou_bbox={r.get('loc_iou_bbox_existing')}; "
                  f"iou_mask={r.get('loc_iou_mask_existing')}")
    # 4) text-prediction contradictions G/J
    contra_states = {"text_negative_but_prediction_present", "text_affirmative_but_no_prediction",
                     "affirmative_global_vs_prediction", "contradictory", "affirmative_local_unmapped_with_prediction"}
    per_g = collections.Counter()
    for r in combined:
        for gl in ("J_fakeshield", "G_auto_deep"):
            gr = (r.get("groups") or {}).get(gl) or {}
            pc = gr.get("pred_consistency") or {}
            st = pc.get("status")
            if st in contra_states and per_g[(gl, st)] < 35:
                per_g[(gl, st)] += 1
                add_issue("text_prediction_contradiction", r["sample_id"], gl,
                          f"pred_status={st}; explanation_available={gr.get('explanation_available')}; "
                          f"pred_present={gr.get('prediction_present')}")
    # 5) strong evidence not adopted
    sn = [g for g in gdetail if ((g.get("candidate_adoption_summary") or {}).get("strong_candidates_not_adopted") or 0) > 0
          or "strong_candidate_not_adopted" in (g.get("spatial_finding_codes") or {})]
    sn.sort(key=lambda g: (-((g.get("candidate_adoption_summary") or {}).get("strong_candidates_not_adopted") or 0),
                           g["sample_id"]))
    for g in sn[:60]:
        cas = g.get("candidate_adoption_summary") or {}
        add_issue("strong_evidence_not_adopted", g["sample_id"], "G_auto_deep",
                  f"strong_candidates_not_adopted={cas.get('strong_candidates_not_adopted')}; "
                  f"strong_not_adopted_other_reference={cas.get('strong_not_adopted_other_reference')}; "
                  f"formal_local={g.get('formal_local')}")
    # 6) synthesis / original evidence inconsistency
    inc = []
    for g in gdetail:
        score = (g.get("ledger_findings_total_n") or 0) + (g.get("unmeasured_written_as_measured_n_tools") or 0) + \
                (g.get("measured_written_as_unmeasured_n_tools") or 0) + \
                (g.get("accepted_region_evidence_missing_n") or 0) + \
                (g.get("accepted_region_source_mismatch_n") or 0) + \
                (g.get("accepted_region_reason_numeric_unsupported_n") or 0) + \
                sum((tr.get("new_unsupported_fact_n") or 0) for tr in (g.get("stage_transfer") or {}).values()
                    if isinstance(tr, dict)) + (1 if g.get("synthesis_final_region_direction_disjoint") else 0)
        if score > 0:
            inc.append((score, g))
    inc.sort(key=lambda x: (-x[0], x[1]["sample_id"]))
    for score, g in inc[:60]:
        add_issue("synthesis_evidence_inconsistent", g["sample_id"], "G_auto_deep",
                  f"issue_score={score}; ledger_findings={g.get('ledger_findings_total_n')}; "
                  f"unmeasured_as_measured={g.get('unmeasured_written_as_measured_tools')}; "
                  f"measured_as_unmeasured={g.get('measured_written_as_unmeasured_tools')}; "
                  f"accepted_region_issues={g.get('accepted_region_evidence_missing_n')}/"
                  f"{g.get('accepted_region_source_mismatch_n')}/{g.get('accepted_region_reason_numeric_unsupported_n')}")
    # 7) three-way obvious disagreement
    dis = []
    for r in combined:
        labs = []
        for gl in glabels:
            gr = (r.get("groups") or {}).get(gl) or {}
            lab = gr.get("final_formal_overall") or gr.get("stated_overall_label")
            labs.append(lab if lab in ("Real", "Fake", "Uncertain") else "UNKNOWN")
        if len(set(labs)) >= 2:
            dis.append((r["sample_id"], labs))
    # prefer cases with 2+ distinct concrete Real/Fake labels
    dis.sort(key=lambda x: (len([z for z in x[1] if z in ("Real", "Fake")]), x[0]))
    for sid, labs in dis[:80]:
        add_issue("three_way_disagreement", sid, "", "labels(G,I,J)=" + ",".join(labs))
    # 8) all three good representative
    good = []
    for r in combined:
        gs = (r.get("groups") or {}).get("G_auto_deep") or {}
        is_ = (r.get("groups") or {}).get("I_fakevlm") or {}
        js = (r.get("groups") or {}).get("J_fakeshield") or {}
        if (gs.get("explanation_available") and gs.get("completeness_tier") == "complete_specific"
                and not gs.get("label_only_proxy")
                and is_.get("explanation_available") and is_.get("has_concrete_content")
                and (is_.get("evidence_types") or []) and not is_.get("label_only_proxy")
                and js.get("explanation_available") and js.get("completeness_tier") == "complete_specific"
                and gs.get("final_formal_overall") == r["truth"].get("truth_overall")
                and is_.get("final_formal_overall") == r["truth"].get("truth_overall")
                and js.get("final_formal_overall") == r["truth"].get("truth_overall")):
            good.append(r)
    # diversify content classes
    good_sorted = sorted(good, key=lambda r: (r["truth"].get("content_class") or "", r["sample_id"]))
    chosen_good = []; seen_cc = collections.Counter()
    for r in good_sorted:
        cc = r["truth"].get("content_class")
        if seen_cc[cc] >= 4:
            continue
        seen_cc[cc] += 1
        chosen_good.append(r)
        if len(chosen_good) >= 24:
            break
    for r in chosen_good:
        add_issue("all_three_good_representative", r["sample_id"], "",
                  f"content_class={r['truth'].get('content_class')}; dataset={r['truth'].get('dataset')}")

    # dedupe per category+sample+group
    seen = set(); issue_rows = []
    for x in issues:
        key = (x["category"], x["sample_id"], x["group"])
        if key in seen:
            continue
        seen.add(key); issue_rows.append(x)
    issue_counts = dict(collections.Counter(x["category"] for x in issue_rows))
    by_sample_cat = collections.defaultdict(lambda: collections.defaultdict(list))
    for x in issue_rows:
        if x["group"]:
            by_sample_cat[x["sample_id"]][x["category"]].append(x["group"])
        else:
            by_sample_cat[x["sample_id"]][x["category"]].append("ALL")
    issue_unique = sorted(by_sample_cat.keys())
    issue_payload = {
        "schema": "benchmark2000_explanation_issue_set_14204/1",
        "generated_at": C.ts(),
        "note": "typical issue set is separate from the random-200 representative sample; overlap is flagged but must not be mixed into representative human-quality denominators",
        "counts_by_category": issue_counts,
        "n_rows": len(issue_rows), "n_unique_samples": len(issue_unique),
        "overlap_with_review_200_n": len(set(issue_unique) & r200_ids),
        "overlap_with_review_200_sample_ids": sorted(set(issue_unique) & r200_ids),
        "rows": issue_rows,
        "by_sample": {sid: {cat: sorted(set(gl)) for cat, gl in cats.items()} for sid, cats in by_sample_cat.items()},
    }

    # ---------------- AI pre-review (if present; otherwise empty) ----------------
    ai = C.jload(ANALYSIS / "ai_prereview_14204.json", {}) or {}
    ai_reviews = ai.get("reviews") or []
    ai_by_sid = {r["sample_id"]: r for r in ai_reviews if isinstance(r, dict) and r.get("sample_id")}
    # target resources for G overlay: random200 + issue set + AI reviewed
    target_overlay = set(r200_ids) | set(issue_unique) | set(ai_by_sid.keys())
    g_overlay_map = make_g_overlays(gdetail_by_sid, target_overlay)

    # ---------------- assemble per-sample delta ----------------
    samples_2000 = []
    index_rows = []
    resources_check_missing = []
    for r in combined:
        sid = r["sample_id"]; t = r["truth"]
        res = resources_for(sid, t, set(g_overlay_map.keys()))
        # verify existence relative to review_delta
        for k, rel in res.items():
            if k == "gt_mask_frozen":
                base = REVIEW
            else:
                base = REVIEW
            if not (base / rel).exists():
                resources_check_missing.append({"sample_id": sid, "resource": k, "path": rel})
        groups = {}
        for gl in glabels:
            gr = (r.get("groups") or {}).get(gl) or {}
            keep = {k: gr.get(k) for k in (
                "group", "explanation_available", "missing_reason", "completeness_tier", "specificity_tier",
                "explicit_overall_judgment", "explicit_local_judgment", "explicit_any_judgment",
                "stated_overall_label", "stated_local_label_proxy", "final_formal_overall", "final_formal_local",
                "has_concrete_content", "has_suspicious_object_or_region", "negative_explanation_adequate",
                "has_anomaly_or_normality_description", "has_basis_or_evidence", "label_only_proxy",
                "label_only_strict_proxy", "boilerplate_only_proxy", "vague_generic_only_proxy",
                "has_object_and_location", "has_object_and_evidence", "generic_forensic_only",
                "lighting_shadow_any", "lighting_shadow_generic_clause", "has_affirmative_abnormal",
                "has_negative_statement", "has_reliable_spatial_affirmative", "has_uncertain_statement",
                "record_abnormal_char", "record_repetition", "record_truncated",
                "object_terms", "object_domains", "evidence_types", "anomaly_affirmative_evidence_types",
                "direction_terms", "mapped_directions", "content_domain_match_proxy",
                "gt_consistency", "pred_consistency", "prediction_present", "gt_status",
                "gt_detail_status", "gt_containment", "pred_status", "pred_containment",
                "raw_chars", "detemplated_chars", "segments_n", "affirmative_abnormal_segments_n",
                "affirmative_local_abnormal_segments_n", "reliable_spatial_mentions_n",
                "parse_status", "parse_rule", "dtg_label", "route_mismatch_type", "loc_status",
                "synthesis_status", "verdict", "local_manipulation")}
            # normalize prediction status into pred_consistency if only pred_status present
            groups[gl] = keep
        g_audit = gdetail_by_sid.get(sid)
        g_audit_compact = None
        if g_audit:
            g_audit_compact = {k: g_audit.get(k) for k in (
                "formal_overall", "formal_local", "synthesis_present", "executed_order", "measured_tools",
                "order_eq_audit_flags", "chain_eq_order", "evidence_audit_candidates_n",
                "strong_candidate_total_n", "has_strong_candidate", "candidate_adoption_summary",
                "strong_claim_without_strong_candidate", "strong_claim_fields",
                "no_strong_candidate_but_final_tampered_independent",
                "existing_weak_evidence_over_adoption", "existing_visual_expert_conflict",
                "existing_strong_hit_not_adopted", "existing_strong_fp_wrongly_adopted",
                "multi_source_candidates_n", "multi_source_low_overlap_merged_n",
                "spatial_findings_n", "spatial_finding_codes", "spatial_finding_status",
                "ledger_findings_total_n", "ledger_defect_n", "ledger_candidate_n",
                "ledger_findings_by_field", "ledger_kinds", "ledger_examples",
                "tool_claims", "unmeasured_written_as_measured_tools",
                "measured_written_as_unmeasured_tools", "id_and_bbox_audit",
                "numeric_citation_audit", "accepted_regions_n",
                "accepted_region_candidate_exact_n", "accepted_region_candidate_near_ge_0.9_n",
                "accepted_region_evidence_missing_n", "accepted_region_source_mismatch_n",
                "accepted_region_reason_numeric_unsupported_n", "accepted_region_audits",
                "field_directions", "final_region_direction_tags",
                "synthesis_final_region_direction_overlap", "synthesis_final_region_direction_disjoint",
                "stage_transfer", "stage_verdict_vs_final")}
        route_row = None
        if sid in route_by_sid:
            rr = route_by_sid[sid]
            route_row = {k: rr.get(k) for k in (
                "index", "sample_id", "batch", "order", "truth_group", "truth_overall", "truth_local",
                "dataset", "content_class", "is_true_edit", "dte_parsed_overall", "dte_parse_rule",
                "official_skip_substring_present", "route_mismatch_type", "decision_clean",
                "anomaly_category", "anomaly_category_note", "mflm_status", "mflm_question",
                "mflm_input_prefix_tampered", "mflm_input_contains_dte_description",
                "mflm_input_prefix_conflict_with_negative_text", "mflm_raw_output", "mask_nonempty",
                "pred_area_ratio", "iou_bbox", "iou_mask", "hit_bbox", "hit_mask", "pred_mask_path")}
        ai_row = ai_by_sid.get(sid)
        item = {
            "sample_id": sid, "truth": t,
            "review_sample_200": sid in r200_ids,
            "issue_categories": sorted((issue_payload["by_sample"].get(sid) or {}).keys()),
            "issue_groups_by_category": issue_payload["by_sample"].get(sid) or {},
            "resources": res,
            "groups": groups,
            "mentions": {gl: mentions[sid].get(gl, []) for gl in glabels},
            "route_audit_94": route_row,
            "g_evidence_audit": g_audit_compact,
            "ai_pre_review": ai_row,
            "human_review": {
                "status": "pending_independent_human_review",
                "fields_blank": True,
                "note": "AI pre-review (if present) is NOT independent human review; human scores left blank",
            },
        }
        samples_2000.append(item)
        # compact index for UI/filter
        idx = {
            "sample_id": sid,
            "batch": t.get("batch"), "order": t.get("order"),
            "dataset": t.get("dataset"), "module": t.get("module"),
            "truth_group": t.get("truth_group"), "truth_overall": t.get("truth_overall"),
            "truth_local": t.get("truth_local"), "content_class": t.get("content_class"),
            "edit_method": t.get("edit_method"), "mask_kind": t.get("mask_kind"),
            "mask_area_ratio": t.get("mask_area_ratio"),
            "localization_primary_metric_eligible": t.get("localization_primary_metric_eligible"),
            "review_sample_200": sid in r200_ids,
            "issue_categories": sorted((issue_payload["by_sample"].get(sid) or {}).keys()),
            "G_formal_overall": ((groups.get("G_auto_deep") or {}).get("final_formal_overall")),
            "G_formal_local": ((groups.get("G_auto_deep") or {}).get("final_formal_local")),
            "I_formal_overall": ((groups.get("I_fakevlm") or {}).get("final_formal_overall")),
            "J_formal_overall": ((groups.get("J_fakeshield") or {}).get("final_formal_overall")),
            "J_formal_local": ((groups.get("J_fakeshield") or {}).get("final_formal_local")),
            "G_explanation_available": (groups.get("G_auto_deep") or {}).get("explanation_available"),
            "G_completeness_tier": (groups.get("G_auto_deep") or {}).get("completeness_tier"),
            "I_completeness_tier": (groups.get("I_fakevlm") or {}).get("completeness_tier"),
            "J_completeness_tier": (groups.get("J_fakeshield") or {}).get("completeness_tier"),
            "G_gt_status": (groups.get("G_auto_deep") or {}).get("gt_consistency", {}).get("status") if isinstance((groups.get("G_auto_deep") or {}).get("gt_consistency"), dict) else (groups.get("G_auto_deep") or {}).get("gt_status"),
            "J_gt_status": (groups.get("J_fakeshield") or {}).get("gt_consistency", {}).get("status") if isinstance((groups.get("J_fakeshield") or {}).get("gt_consistency"), dict) else (groups.get("J_fakeshield") or {}).get("gt_status"),
            "G_pred_status": (groups.get("G_auto_deep") or {}).get("pred_consistency", {}).get("status") if isinstance((groups.get("G_auto_deep") or {}).get("pred_consistency"), dict) else None,
            "J_pred_status": (groups.get("J_fakeshield") or {}).get("pred_consistency", {}).get("status") if isinstance((groups.get("J_fakeshield") or {}).get("pred_consistency"), dict) else None,
            "route94_anomaly": sid in route_by_sid,
            "ai_pre_review_present": sid in ai_by_sid,
            "has_G_final_overlay": sid in g_overlay_map,
            "original": res.get("original"), "thumb": res.get("thumb"),
            "gt_mask": res.get("gt_mask"), "gt_overlay": res.get("gt_overlay"),
            "J_mask": res.get("J_mask"), "J_overlay": res.get("J_overlay"),
            "G_final_overlay": res.get("G_final_overlay"),
        }
        index_rows.append(idx)

    # ---------------- human review blank sheets ----------------
    rubric_fields = [
        "content_description_accuracy", "abnormal_object_accuracy", "spatial_location_accuracy",
        "evidence_rationality", "explanation_conclusion_consistency",
        "explanation_prediction_consistency", "unsupported_fact_or_hallucination",
    ]
    rubric = {
        "scale": "0/1/2 or N/A; 0=clearly wrong/fabricated, 1=partially correct/vague/unverifiable, 2=accurate and specific, N/A=not applicable or not reviewed; leave blank until independent human review",
        "fields": {
            "content_description_accuracy": "图片内容描述准确性",
            "abnormal_object_accuracy": "异常对象识别准确性",
            "spatial_location_accuracy": "空间位置准确性",
            "evidence_rationality": "判断依据合理性",
            "explanation_conclusion_consistency": "解释与最终结论一致性",
            "explanation_prediction_consistency": "解释与预测区域一致性（I/J无预测时N/A）",
            "unsupported_fact_or_hallucination": "是否存在无依据事实或明显幻觉（2=无幻觉、1=轻微/不确定、0=明显无依据事实；或按项目实际反向计分说明）",
        },
        "blank_policy": "AI pre-review is separately marked and never replaces independent human scores.",
    }
    def blank_row(sid, scope):
        cats = issue_payload["by_sample"].get(sid) or {}
        row = {"sample_id": sid, "review_scope": scope,
               "truth_group": truth[sid].get("truth_group"),
               "truth_overall": truth[sid].get("truth_overall"),
               "truth_local": truth[sid].get("truth_local"),
               "dataset": truth[sid].get("dataset"),
               "content_class": truth[sid].get("content_class"),
               "review_sample_200": sid in r200_ids,
               "issue_categories": "|".join(sorted(cats.keys())),
               "ai_pre_review_present": sid in ai_by_sid,
               "reviewer": "", "review_date": "", "manual_visual_note": ""}
        for f in rubric_fields:
            row[f] = ""
        return row
    random200_rows = [blank_row(x["sample_id"], "representative_random_200") for x in (r200.get("samples") or [])]
    issue_rows_blank = [blank_row(sid, "typical_issue_set") for sid in issue_unique]
    all_blank_rows = random200_rows + issue_rows_blank

    # ---------------- write data/json/js/csv ----------------
    template = resource_map_template()
    rmap = {
        "schema": "review_delta_resource_map_14204/1",
        "generated_at": C.ts(),
        "base_dir": template["base_dir"],
        "path_convention": "all resource paths in samples_index/samples_2000/resources are relative to review_delta/ unless noted; <sid> placeholder in templates",
        "templates": template,
        "existing_assets_policy": "original/thumb/GT mask/GT overlay/expert heatmaps/formal detail reference existing unified A-J workbench; J mask/overlay/detail reference existing J workbench; only G final-region overlays are generated in review_delta/assets/g_final_regions",
        "g_final_overlay_rule": "generated only for random-200 union typical-issue union AI-preview samples that have accepted G suspicious_regions bbox (no original images duplicated)",
        "g_final_overlay_samples_n": len(g_overlay_map),
        "g_final_overlay_samples": sorted(g_overlay_map.keys()),
        "per_sample_resources_n": len(samples_2000),
        "samples_index": "data/samples_index.json",
        "samples_2000": "data/samples_2000.json",
    }
    # write json files
    jwrite(DATA / "samples_index.json", index_rows)
    jwrite_compact(DATA / "samples_2000.json", samples_2000)
    jwrite(DATA / "review_samples_200.json", {**r200, "issue_overlap_sample_ids": sorted(set(issue_unique) & r200_ids),
                                             "samples": [dict(x, issue_categories=sorted((issue_payload["by_sample"].get(x["sample_id"]) or {}).keys()))
                                                         for x in (r200.get("samples") or [])]})
    jwrite(DATA / "issue_cases.json", issue_payload)
    jwrite(DATA / "route_audit_94.json", {"schema": "route94_audit_delta_14204/1", "generated_at": C.ts(),
                                         "n": len(route), "samples": route})
    g_index = []
    for g in gdetail:
        g_index.append({k: g.get(k) for k in (
            "sample_id", "truth_group", "dataset", "truth_overall", "truth_local",
            "formal_overall", "formal_local", "synthesis_present", "report_present", "reasoning_present",
            "executed_order", "measured_tools", "order_eq_audit_flags", "chain_eq_order",
            "evidence_audit_candidates_n", "strong_candidate_total_n", "has_strong_candidate",
            "candidate_adoption_summary", "strong_claim_without_strong_candidate", "strong_claim_fields",
            "no_strong_candidate_but_final_tampered_independent",
            "existing_weak_evidence_over_adoption", "existing_visual_expert_conflict",
            "existing_strong_hit_not_adopted", "existing_strong_fp_wrongly_adopted",
            "existing_reasonable_abstention", "multi_source_candidates_n", "multi_source_low_overlap_merged_n",
            "spatial_findings_n", "spatial_finding_codes", "spatial_finding_status",
            "ledger_findings_total_n", "ledger_defect_n", "ledger_candidate_n",
            "ledger_findings_by_field", "ledger_kinds", "ledger_examples", "tool_claims",
            "unmeasured_written_as_measured_tools", "measured_written_as_unmeasured_tools",
            "id_and_bbox_audit", "numeric_citation_audit", "accepted_regions_n",
            "accepted_region_candidate_exact_n", "accepted_region_candidate_near_ge_0.9_n",
            "accepted_region_evidence_missing_n", "accepted_region_source_mismatch_n",
            "accepted_region_reason_numeric_unsupported_n", "accepted_region_audits",
            "field_directions", "final_region_direction_tags",
            "synthesis_final_region_direction_overlap", "synthesis_final_region_direction_disjoint",
            "stage_transfer", "stage_verdict_vs_final")})
    jwrite(DATA / "g_evidence_audit_index.json", {"schema": "g_evidence_audit_delta_14204/1",
                                                  "generated_at": C.ts(), "n": len(g_index),
                                                  "samples": g_index})
    jwrite(DATA / "ai_prereview.json", {"schema": "ai_prereview_14204/1",
                                        "generated_at": ai.get("generated_at") or C.ts(),
                                        "reviewer": ai.get("reviewer") or "Claude Code AI visual pre-review (NOT independent human review)",
                                        "note": ai.get("note") or "AI pre-review only for selected typical cases; manual fields remain blank pending independent human review",
                                        "reviews": ai_reviews})
    human_payload = {"schema": "human_review_blank_14204/1", "generated_at": C.ts(),
                     "rubric": rubric, "random200_n": len(random200_rows),
                     "issue_unique_n": len(issue_rows_blank),
                     "fields_all_blank": True, "rows": all_blank_rows}
    jwrite(DATA / "human_review_blank.json", human_payload)
    jwrite(DATA / "resource_map.json", rmap)

    # js files
    write_js(DATA / "samples_index.js", "REVIEW_DELTA_14204_INDEX", index_rows)
    write_js(DATA / "samples_2000.js", "REVIEW_DELTA_14204_SAMPLES", samples_2000)
    write_js(DATA / "review_samples_200.js", "REVIEW_DELTA_14204_REVIEW200",
             C.jload(DATA / "review_samples_200.json", {}))
    write_js(DATA / "issue_cases.js", "REVIEW_DELTA_14204_ISSUE_CASES", issue_payload)
    write_js(DATA / "route_audit_94.js", "REVIEW_DELTA_14204_ROUTE94",
             C.jload(DATA / "route_audit_94.json", {}))
    write_js(DATA / "g_evidence_audit_index.js", "REVIEW_DELTA_14204_G_EVIDENCE",
             C.jload(DATA / "g_evidence_audit_index.json", {}))
    write_js(DATA / "ai_prereview.js", "REVIEW_DELTA_14204_AI_PREREVIEW",
             C.jload(DATA / "ai_prereview.json", {}))
    write_js(DATA / "human_review_blank.js", "REVIEW_DELTA_14204_HUMAN_REVIEW_BLANK", human_payload)
    write_js(DATA / "resource_map.js", "REVIEW_DELTA_14204_RESOURCE_MAP", rmap)

    # CSV files
    idx_csv = []
    for x in index_rows:
        idx_csv.append({**x, "issue_categories": "|".join(x.get("issue_categories") or [])})
    wcsv(CSVD / "samples_index.csv", idx_csv)
    wcsv(CSVD / "review_samples_200.csv", r200.get("samples") or [])
    wcsv(CSVD / "issue_cases.csv", issue_rows)
    wcsv(CSVD / "human_review_random200_blank.csv", random200_rows)
    wcsv(CSVD / "human_review_issue_cases_blank.csv", issue_rows_blank)
    # copy route/g evidence detail CSVs for convenience
    if (AUDIT / "route94_detail.csv").exists():
        shutil.copyfile(AUDIT / "route94_detail.csv", CSVD / "route94_detail.csv")
    if (ANALYSIS / "g_evidence_audit_2000.csv").exists():
        shutil.copyfile(ANALYSIS / "g_evidence_audit_2000.csv", CSVD / "g_evidence_audit_2000.csv")
    # flat per-sample delta CSV
    flat = []
    for x in samples_2000:
        gs = x["groups"].get("G_auto_deep") or {}
        is_ = x["groups"].get("I_fakevlm") or {}
        js = x["groups"].get("J_fakeshield") or {}
        flat.append({
            "sample_id": x["sample_id"],
            "truth_group": x["truth"].get("truth_group"), "truth_overall": x["truth"].get("truth_overall"),
            "truth_local": x["truth"].get("truth_local"), "dataset": x["truth"].get("dataset"),
            "content_class": x["truth"].get("content_class"),
            "review_sample_200": x["review_sample_200"],
            "issue_categories": "|".join(x["issue_categories"]),
            "route94_anomaly": x["sample_id"] in route_by_sid,
            "ai_pre_review_present": x["sample_id"] in ai_by_sid,
            "G_explanation_available": gs.get("explanation_available"),
            "G_completeness_tier": gs.get("completeness_tier"),
            "G_specificity_tier": gs.get("specificity_tier"),
            "G_gt_status": ((gs.get("gt_consistency") or {}).get("status") if isinstance(gs.get("gt_consistency"), dict) else gs.get("gt_status")),
            "G_pred_status": ((gs.get("pred_consistency") or {}).get("status") if isinstance(gs.get("pred_consistency"), dict) else None),
            "I_completeness_tier": is_.get("completeness_tier"),
            "I_specificity_tier": is_.get("specificity_tier"),
            "I_gt_status": ((is_.get("gt_consistency") or {}).get("status") if isinstance(is_.get("gt_consistency"), dict) else is_.get("gt_status")),
            "J_completeness_tier": js.get("completeness_tier"),
            "J_specificity_tier": js.get("specificity_tier"),
            "J_gt_status": ((js.get("gt_consistency") or {}).get("status") if isinstance(js.get("gt_consistency"), dict) else js.get("gt_status")),
            "J_pred_status": ((js.get("pred_consistency") or {}).get("status") if isinstance(js.get("pred_consistency"), dict) else None),
            "G_label_only_proxy": gs.get("label_only_proxy"),
            "I_label_only_proxy": is_.get("label_only_proxy"),
            "J_label_only_proxy": js.get("label_only_proxy"),
            "G_lighting_shadow_any": gs.get("lighting_shadow_any"),
            "I_lighting_shadow_any": is_.get("lighting_shadow_any"),
            "J_lighting_shadow_any": js.get("lighting_shadow_any"),
        })
    wcsv(CSVD / "samples_2000_delta.csv", flat)

    # field schema / README docs
    schema_md = f"""# §14.204 增量审核数据包字段说明

- 包目录：`sft_data/benchmark2000_explanation_consistency_14204_20261230/review_delta/`
- 关联键：`sample_id`（冻结 benchmark2000_v1）。
- 数据格式：`data/*.json` 与同名 `data/*.js`（`window.REVIEW_DELTA_14204_* = ...;`，可 file:// 直接 `<script src>` 加载）；`csv/` 提供主要表格 CSV。
- 本包不重复打包原图/GT 掩码/专家热图：通过 `data/resource_map.json` 与 `samples_2000[].resources` 相对 `review_delta/` 引用已有统一 A–J 工作台或 J 工作台资源；仅生成必要的 G 最终区域叠加增量 `assets/g_final_regions/<sid>.jpg`（`accepted_region_audits[].bbox`，仅在随机200/典型问题集/AI预审样本且存在 accepted G bbox 时生成，未复制原图）。
- `samples_index.json/js`：2000 条索引（truth 字段、G/I/J 正式与解释 tier/GT/Pred 状态、review_sample_200/issue_categories/route94_anomaly/ai_pre_review_present 标记、资源路径）。
- `samples_2000.json/js`：每样本增量详情：truth、groups（G/I/J 解释质量/具体性/依据/模板/GT与预测一致性代理、正式标签、对象/方位/关键词）、mentions（逐句提取：sentence, modality, anomaly_terms, object_terms/directions/evidence_types, scope, reliable_spatial 等，字段来源 field=primary）、route_audit_94（94 条逐条）、g_evidence_audit（G 证据/阶段传递审计）、ai_pre_review、human_review 空白状态。
- `review_samples_200.json/js/csv`：固定 seed=14204 分层随机 200（R80/G40/T65/E15；覆盖18数据集/6内容类）；`issue_overlap_sample_ids` 标明与典型问题集重叠，不混用于代表集总体人工质量。
- `issue_cases.json/js/csv`：典型问题集 rows（category/sample_id/group/reason/in_review_200）、by_sample、counts；类别：route94_official_route_anomaly、high_iou_but_explanation_suspicious、explanation_clear_but_localization_wrong、text_prediction_contradiction、strong_evidence_not_adopted、synthesis_evidence_inconsistent、three_way_disagreement、all_three_good_representative。
- `route_audit_94.json/js`：94 条路由异常逐条（decision/anomaly_category/MFLM 输入前缀与描述、状态、mask_nonempty、IoU、pixel 指标等）；`csv/route94_detail.csv` 同源。
- `g_evidence_audit_index.json/js`：G 2000 条证据审计（工具/证据ID/数值引用、accepted region 来源、强/弱证据、candidate_adoption、spatial findings、ledger findings、stage_transfer reasoning→report→synthesis），完整明细见 `../../analysis/g_evidence_audit_2000.csv` 与 `../../audit/g_evidence_detail_2000.json`；`csv/g_evidence_audit_2000.csv` 为副本。
- `ai_prereview.json/js`：Claude Code AI 视觉预审意见（仅典型个案；含 observation/scores/rationale；明确不是独立人工审核）。
- `human_review_blank.json/js` + `csv/human_review_random200_blank.csv` / `human_review_issue_cases_blank.csv`：独立人工审核空白表；字段 content_description_accuracy, abnormal_object_accuracy, spatial_location_accuracy, evidence_rationality, explanation_conclusion_consistency, explanation_prediction_consistency, unsupported_fact_or_hallucination（0/1/2/N/A，定义见 JSON rubric），全部留空 pending。
- `data/resource_map.json/js`：模板与样本资源映射；`samples_index`/`samples_2000[].resources` 中路径相对 `review_delta/`（除 `gt_mask_frozen` 相对该路径本身）。已有原图/GT/热图/详情引用 `../../benchmark2000_formal_14200/review/workbench/...`；J 掩码/叠加/详情引用 `../../benchmark2000_j_fakeshield_14203/...`；G 最终区域叠加为 `assets/g_final_regions/<sid>.jpg`。
- 重要声明：所有自动/规则字段是代理指标，不是人工解释正确率；AI 预审不是人工审核；统一工作台原文件未修改。
"""
    (REVIEW / "FIELD_SCHEMA_14204.md").write_text(schema_md, encoding="utf-8")
    readme = f"""# §14.204 增量审核数据包（G/I/J 解释质量、证据与定位一致性）

- 生成：{C.ts()}
- 用途：供本地统一 A–J 工作台按 `sample_id` 增量接入；原统一工作台/历史文件未改。
- 快速加载（file://）：
  ```html
  <script src="review_delta/data/resource_map.js"></script>
  <script src="review_delta/data/samples_index.js"></script>
  <script src="review_delta/data/samples_2000.js"></script>
  <script src="review_delta/data/review_samples_200.js"></script>
  <script src="review_delta/data/issue_cases.js"></script>
  <script src="review_delta/data/route_audit_94.js"></script>
  <script src="review_delta/data/g_evidence_audit_index.js"></script>
  <script src="review_delta/data/ai_prereview.js"></script>
  <script src="review_delta/data/human_review_blank.js"></script>
  ```
- 文件清单见 `FIELD_SCHEMA_14204.md`；资源路径见 `data/resource_map.json` 与 `samples_2000[].resources`。
- 统计：2000 样本；route94 审计 {len(route)} 条；典型问题集 {len(issue_unique)} 个唯一样本/{len(issue_rows)} 行；随机代表集200（与典型集重叠 {len(set(issue_unique)&r200_ids)} 个，已标记）；G 最终区域叠加增量 {len(g_overlay_map)} 张；人工字段全部空白 pending；AI 预审 {len(ai_reviews)} 条（非人工审核）。
- ZIP/SHA256：见包外 `review_delta_14204.zip`、`review_delta_14204.zip.sha256` 与 `review_delta_integrity.json`。
"""
    (REVIEW / "README_14204.md").write_text(readme, encoding="utf-8")

    # integrity check for refs that should exist
    # filter known optional/missing patterns: formal maps for unedited? check; J detail; etc.
    resources_check_missing = [x for x in resources_check_missing if not (
        x["resource"] == "gt_mask" and not truth.get(x["sample_id"], {}).get("mask_rel"))]
    integrity = {
        "schema": "review_delta_integrity_14204/1", "generated_at": C.ts(),
        "n_samples": len(samples_2000), "n_index_rows": len(index_rows),
        "n_route94": len(route), "n_issue_rows": len(issue_rows),
        "n_issue_unique_samples": len(issue_unique),
        "issue_overlap_review200_n": len(set(issue_unique) & r200_ids),
        "n_review200": len(r200.get("samples") or []),
        "n_mentions": sum(len(v) for x in samples_2000 for v in x["mentions"].values()),
        "n_g_final_overlays": len(g_overlay_map),
        "ai_pre_review_n": len(ai_reviews),
        "human_review_random200_rows": len(random200_rows),
        "human_review_issue_rows": len(issue_rows_blank),
        "all_human_score_fields_blank": all(all(r.get(f, "") == "" for f in rubric_fields) for r in all_blank_rows),
        "resource_refs_missing_n": len(resources_check_missing),
        "resource_refs_missing_sample": resources_check_missing[:30],
        "resources_policy": "existing original/thumb/GT/heatmaps/J masks refs are not duplicated; only G final overlays added",
    }
    jwrite(REVIEW / "review_delta_integrity.json", integrity)

    # ZIP
    zip_path = C.OUT / "review_delta_14204.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(REVIEW.rglob("*")):
            if p.is_file() and p.name != "review_delta_14204.zip":
                arc = Path("review_delta") / p.relative_to(REVIEW)
                zf.write(p, arc.as_posix())
    zip_sha = C.sha256_file(zip_path)
    (C.OUT / "review_delta_14204.zip.sha256").write_text(f"{zip_sha}  review_delta_14204.zip\n", encoding="utf-8")
    integrity["zip"] = {"path": "review_delta_14204.zip", "bytes": zip_path.stat().st_size, "sha256": zip_sha,
                        "files_n": sum(1 for p in REVIEW.rglob("*") if p.is_file())}
    jwrite(REVIEW / "review_delta_integrity.json", integrity)
    print(json.dumps({"samples": len(samples_2000), "issue_rows": len(issue_rows),
                      "issue_unique": len(issue_unique), "review200": len(r200.get("samples") or []),
                      "overlap_issue_review200": len(set(issue_unique) & r200_ids),
                      "g_overlays": len(g_overlay_map), "missing_refs": len(resources_check_missing),
                      "zip_bytes": integrity["zip"]["bytes"], "zip_sha256": zip_sha,
                      "issue_counts": issue_counts}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
