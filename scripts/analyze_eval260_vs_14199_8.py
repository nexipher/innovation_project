#!/usr/bin/env python3
"""§14.199.8 corrected offline analysis of the existing 780 eval260 sessions.

No model/expert/GPU execution; reads §14.199.7 raw records/traces and Stage1
expert cache read-only; writes a new corrected §14.199.8 output tree.
"""
from __future__ import annotations

import collections
import csv
import glob
import json
import math
import os
import random
import statistics
import sys
from datetime import datetime
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = FIX / "sft_data/eval260_version_selection_14199_7"
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
OUT = EXP8 / "analysis"
sys.path.insert(0, str(FIX))
sys.path.insert(0, str(FIX / "scripts"))
import analyze_eval260_vs_14199_7 as A7  # noqa: E402
import eval_metrics_confusion_14199_8 as M  # noqa: E402

CANON = ("A1", "A3", "B0B2")
DISPLAY = ("A1", "A3", "B0", "B2")
ALIAS = {"A1": "A1", "A3": "A3", "B0": "B0B2", "B2": "B0B2"}
GROUP_DIR = A7.GROUP_DIR
CONTENT_CLASS = A7.CONTENT_CLASS
SYSTEM_FAILURE = M.SYSTEM_FAILURE


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def wcsv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else
                            (json.dumps(r.get(k), ensure_ascii=False)
                             if isinstance(r.get(k), (dict, list)) else r.get(k)))
                        for k in fields})


def r4(v):
    return None if v is None else round(float(v), 4)


def _ratio(a, b):
    return (float(a) / float(b)) if b else None


def _int(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return int(v)
    if isinstance(v, (list, dict)):
        return len(v)
    return 0


def _flat(row):
    out = {}
    for k, v in row.items():
        out[k] = (json.dumps(v, ensure_ascii=False)
                  if isinstance(v, (dict, list)) else v)
    return out


def build_features():
    smap = A7.load_sample_map()
    mask_cache = {sid: (A7.mask_data(s) if s.get("mask_path") else None)
                  for sid, s in smap.items()}
    probe_recs = A7._load_expert_records("A_probe")
    trufor_recs = A7._load_expert_records("B_trufor")
    pim_recs = A7._load_expert_records("C_pim")
    features = {}
    bg01_notes = []
    batch_meta_cache = {}
    for canon in CANON:
        recs = A7.load_group_records(canon)
        missing = sorted(set(smap) - set(recs))
        if missing:
            raise SystemExit(f"missing records {canon}: {len(missing)}")
        features[canon] = {}
        for sid, sample in sorted(smap.items(), key=lambda kv: kv[1].get("order") or 0):
            rec = recs[sid]
            f, notes = A7.extract_features(canon, sid, rec, sample, mask_cache,
                                           pim_stage1=pim_recs)
            rdir = rec.get("_batch_dir")
            if rdir and rdir not in batch_meta_cache:
                batch_meta_cache[rdir] = jload(Path(rdir) / "run_meta.json", {}) or {}
            rm = batch_meta_cache.get(rdir) or {}
            gs = rm.get("gpu_summary") if isinstance(rm.get("gpu_summary"), dict) else {}
            peak_mb = (gs.get("peak_used_mb") or gs.get("mem_used_mb_max")
                       or gs.get("max_used_mb") or 0) if gs else 0
            f["batch_wall_s"] = rm.get("wall_elapsed_s")
            f["batch_server_startup_s"] = rm.get("server_startup_s")
            f["batch_peak_vram_gb"] = (round(float(peak_mb) / 1024.0, 3)
                                       if gs else None)
            # Recompute effective cache telemetry cleanly:
            ets = rec.get("expert_timings") or []
            tele_true = sum(1 for x in ets if isinstance(x, dict) and x.get("cached") is True)
            pim_verified = 0
            uncached_real = 0
            for x in ets:
                if not isinstance(x, dict) or x.get("cached") is True:
                    continue
                is_pim = str(x.get("tool")) == "pim" or str(x.get("source")) == "pim_expert"
                if is_pim and f.get("pim_cache_hits_verified_telemetry_false"):
                    pim_verified += 1
                elif is_pim:
                    # check cache file exists via Stage1 record
                    mp = ((pim_recs.get(sid) or {}).get("pim") or {}).get("map_cache_path")
                    if mp and Path(str(mp)).exists():
                        pim_verified += 1
                    else:
                        uncached_real += 1
                else:
                    uncached_real += 1
            f["expert_calls_cached_telemetry"] = tele_true
            f["pim_cache_hits_verified_telemetry_false"] = pim_verified
            f["expert_calls_cached"] = tele_true + pim_verified
            f["expert_calls_uncached"] = uncached_real
            features[canon][sid] = f
            bg01_notes.extend(notes)
    return smap, mask_cache, probe_recs, trufor_recs, pim_recs, features, bg01_notes


def compute_block(rows, scope_name, canon):
    out = {"scope": scope_name, "group": canon, "n": len(rows)}
    labels = {r.get("truth_overall") for r in rows}
    if labels & {"Real", "Fake"}:
        out["formal"] = M.overall_class_metrics(rows, "formal_overall", "truth_overall")
        out["raw"] = M.overall_class_metrics(rows, "raw_overall", "truth_overall")
    else:
        out["formal"] = None
        out["raw"] = None
        out["formal_verdict_counts"] = dict(collections.Counter(
            str(r.get("formal_overall")) for r in rows))
        out["raw_verdict_counts"] = dict(collections.Counter(
            str(r.get("raw_overall")) for r in rows))
        out["accepted_n"] = sum(1 for r in rows if r.get("verdict_accepted"))
        out["system_failure_n"] = sum(1 for r in rows if r.get("system_failure"))
        out["active_abstain_n"] = sum(
            1 for r in rows if r.get("formal_overall") == "Uncertain"
            and r.get("verdict_accepted"))
    if canon == "B0B2":
        local_rows = [r for r in rows if r.get("truth_local") in
                      ("Tampered", "Not tampered")]
        out["local_formal"] = M.local_detection_metrics(
            local_rows, "formal_local", "truth_local")
        out["local_raw"] = M.local_detection_metrics(
            local_rows, "raw_local", "truth_local")
        # local coverage and localization (denominators explicit)
        edited = [r for r in local_rows if r.get("truth_local") == "Tampered"]
        loc_scope = [r for r in edited if r.get("mask_available")]
        def loc_stats(prefix):
            def val(r, fld):
                v = r.get(fld)
                return float(v) if isinstance(v, (int, float)) else None
            ib = [val(r, f"iou_bbox_{prefix}") for r in loc_scope]
            im = [val(r, f"iou_mask_{prefix}") for r in loc_scope]
            ib0 = [(x if x is not None else 0.0) for x in ib]
            im0 = [(x if x is not None else 0.0) for x in im]
            hits = sum(1 for r in loc_scope if r.get(f"loc_hit_{prefix}"))
            avail = sum(1 for x in ib if x is not None)
            return {
                "denominator_n": len(loc_scope),
                "iou_available_n": avail,
                "no_prediction_n": sum(1 for r in loc_scope
                                       if isinstance(r.get(f"iou_bbox_{prefix}"), (int, float))
                                       and float(r.get(f"iou_bbox_{prefix}")) == 0.0
                                       and float(r.get(f"iou_mask_{prefix}") or 0.0) == 0.0),
                "iou_bbox_mean": r4(sum(ib0) / len(ib0)) if ib0 else None,
                "iou_mask_mean": r4(sum(im0) / len(im0)) if im0 else None,
                "hit_n": hits, "hit_rate": r4(_ratio(hits, len(loc_scope))),
            }
        out["localization_formal"] = loc_stats("valid")
        out["localization_raw"] = loc_stats("raw")
        out["local_coverage"] = {
            "n": len(rows),
            "any_local_tool_called_n": sum(
                1 for r in rows if r.get("trufor_called") or r.get("pim_called")),
            "any_local_tool_called_rate": r4(_ratio(
                sum(1 for r in rows if r.get("trufor_called") or r.get("pim_called")),
                len(rows))),
            "trufor_called_n": sum(1 for r in rows if r.get("trufor_called")),
            "pim_called_n": sum(1 for r in rows if r.get("pim_called")),
            "local_measured_local_n": sum(
                1 for r in local_rows if r.get("formal_local") not in (None, SYSTEM_FAILURE)),
            "edited_with_mask_n": len(loc_scope),
        }
    else:
        out["local_formal"] = None
        out["local_raw"] = None
        out["localization_formal"] = None
        out["localization_raw"] = None
        out["local_coverage"] = None
    ev_pass = sum(1 for r in rows if r.get("evidence_check_status") == "pass")
    ev_fail = sum(1 for r in rows if r.get("evidence_check_status") not in (None, "pass"))
    out["report_consistency"] = {
        "n": len(rows),
        "evidence_check_pass_n": ev_pass,
        "evidence_check_fail_n": ev_fail,
        "evidence_check_pass_rate": r4(_ratio(ev_pass, len(rows))),
        "spatial_audit_defect_sessions_n": sum(
            1 for r in rows if _int(r.get("spatial_n_defect")) > 0),
        "report_nonempty_n": sum(1 for r in rows if str(r.get("report") or "").strip()),
        "synthesis_completed_n": sum(
            1 for r in rows if r.get("synthesis_status") == "completed"),
        "synthesis_applicable": canon == "B0B2",
        "synthesis_completed_rate": (r4(_ratio(
            sum(1 for r in rows if r.get("synthesis_status") == "completed"),
            len(rows))) if canon == "B0B2" else None),
    }
    return out


def compact_row(dimension, stratum, block):
    f = block.get("formal") or {}
    r = block.get("raw") or {}
    lf = block.get("local_formal") or {}
    lr = block.get("local_raw") or {}
    locf = block.get("localization_formal") or {}
    return {
        "dimension": dimension, "stratum": stratum, "group": block["group"],
        "scope": block["scope"], "n": block["n"],
        "formal_correct": f.get("correct"), "formal_accuracy": f.get("accuracy"),
        "formal_wrong": f.get("wrong"), "formal_abstain": f.get("abstain"),
        "formal_sf": f.get("system_failure"),
        "formal_abstain_rate": f.get("abstain_rate"),
        "formal_sf_rate": f.get("system_failure_rate"),
        "formal_valid_answer_acc": f.get("valid_answer_accuracy"),
        "real_n": f.get("real_n"), "real_tp": f.get("real_tp"),
        "real_fn_as_fake": f.get("real_fn_as_fake"),
        "real_fp": f.get("real_fp"),
        "real_abstain": f.get("real_abstain"),
        "real_sf": f.get("real_system_failure"),
        "real_predicted_n": f.get("predicted_real_n"),
        "real_fp_rate": f.get("real_fp_rate"),
        "real_precision": f.get("real_precision"),
        "real_recall": f.get("real_recall"), "real_f1": f.get("real_f1"),
        "fake_n": f.get("fake_n"), "fake_tp": f.get("fake_tp"),
        "fake_fn_as_real": f.get("fake_fn_as_real"),
        "fake_wrong": f.get("fake_wrong"),
        "fake_abstain": f.get("fake_abstain"),
        "fake_sf": f.get("fake_system_failure"),
        "fake_predicted_n": f.get("predicted_fake_n"),
        "fake_miss": f.get("fake_miss"),
        "fake_miss_rate": f.get("fake_miss_rate"),
        "fake_wrong_rate": f.get("fake_wrong_rate"),
        "fake_precision": f.get("fake_precision"),
        "fake_recall": f.get("fake_recall"), "fake_f1": f.get("fake_f1"),
        "raw_correct": r.get("correct"), "raw_accuracy": r.get("accuracy"),
        "raw_wrong": r.get("wrong"), "raw_abstain": r.get("abstain"),
        "raw_sf": r.get("system_failure"),
        "raw_real_precision": r.get("real_precision"),
        "raw_real_recall": r.get("real_recall"), "raw_real_f1": r.get("real_f1"),
        "raw_fake_precision": r.get("fake_precision"),
        "raw_fake_recall": r.get("fake_recall"), "raw_fake_f1": r.get("fake_f1"),
        "local_n": lf.get("n"), "local_tp": lf.get("tp"), "local_fp": lf.get("fp"),
        "local_fn": lf.get("fn"),
        "local_fn_explicit_not_tampered": lf.get("fn_explicit_not_tampered"),
        "local_fn_uncertain": lf.get("fn_uncertain"),
        "local_fn_system_failure": lf.get("fn_system_failure"),
        "local_tn": lf.get("tn"), "local_precision": lf.get("precision"),
        "local_recall": lf.get("recall"), "local_f1": lf.get("f1"),
        "local_accuracy": lf.get("accuracy"),
        "local_abstain": lf.get("abstain"),
        "local_abstain_rate": lf.get("abstain_rate"),
        "local_sf": lf.get("system_failure"),
        "local_sf_rate": lf.get("system_failure_rate"),
        "both_correct": lf.get("both_correct"),
        "loc_denominator": locf.get("denominator_n"),
        "loc_hit_n": locf.get("hit_n"), "loc_hit_rate": locf.get("hit_rate"),
        "loc_bbox_iou_mean": locf.get("iou_bbox_mean"),
        "loc_mask_iou_mean": locf.get("iou_mask_mean"),
        "local_covered_n": (block.get("local_coverage") or {}).get("any_local_tool_called_n"),
        "local_coverage_rate": (block.get("local_coverage") or {}).get("any_local_tool_called_rate"),
    }


def agent_autonomy_block(rows, scope_name, canon, mode):
    n = len(rows)
    first = collections.Counter(str(r.get("first_tool") or "none") for r in rows)
    calls_by_tool = collections.Counter()
    for r in rows:
        for t in r.get("executed_order") or []:
            calls_by_tool[str(t)] += 1
    distinct = collections.Counter(r.get("distinct_experts") for r in rows)
    trig = collections.Counter()
    for r in rows:
        for k in ("trigger_first_call", "trigger_proactive",
                  "trigger_last_check_retest", "trigger_fast_real_review",
                  "trigger_post_verdict_auto", "trigger_other"):
            trig[k] += _int(r.get(k))
    # fast has no deep LAST CHECK; trigger=last_check_retest in fast events is
    # actually closing_gap feedback retest.
    fast_closing_gap = trig["trigger_last_check_retest"] if mode == "fast" else 0
    deep_last_check_retest = trig["trigger_last_check_retest"] if mode == "deep" else 0
    autonomous_calls = (trig["trigger_first_call"] + trig["trigger_proactive"]
                        + trig["trigger_post_verdict_auto"])
    controller_calls = (deep_last_check_retest + fast_closing_gap
                        + trig["trigger_fast_real_review"] + trig["trigger_other"])
    acc = [r for r in rows if r.get("verdict_accepted")]
    def cnt(pred):
        return sum(1 for r in rows if pred(r))
    pim_roles = collections.Counter()
    for r in rows:
        pim_roles.update(r.get("pim_roles") or {})
    skipped = sum(_int(r.get("skipped_duplicate_calls")) for r in rows)
    triggered = cnt(lambda r: r.get("last_check_triggered"))
    checks_total = sum(_int(r.get("last_check_checks_n")) for r in rows)
    return {
        "scope": scope_name, "group": canon, "n": n, "accepted_n": len(acc),
        "first_tool_counts": dict(first),
        "first_tool_rates": {k: r4(_ratio(v, n)) for k, v in first.items()},
        "first_probe_n": first.get("probe", 0),
        "first_trufor_n": first.get("trufor", 0),
        "first_pim_n": first.get("pim", 0),
        "first_none_n": first.get("none", 0),
        "expert_calls_total": sum(_int(r.get("expert_calls")) for r in rows),
        "calls_by_tool": dict(calls_by_tool),
        "trigger_counts": dict(trig),
        "trigger_sum_equals_expert_calls": (
            sum(trig.values()) == sum(_int(r.get("expert_calls")) for r in rows)),
        "distinct_experts_counts": {str(k): v for k, v in sorted(
            distinct.items(), key=lambda x: str(x[0]))},
        "single_expert_sessions": distinct.get(1, 0),
        "dual_expert_sessions": distinct.get(2, 0),
        "triple_expert_sessions": distinct.get(3, 0),
        "zero_expert_sessions": distinct.get(0, 0),
        "single_expert_rate": r4(_ratio(distinct.get(1, 0), n)),
        "dual_expert_rate": r4(_ratio(distinct.get(2, 0), n)),
        "triple_expert_rate": r4(_ratio(distinct.get(3, 0), n)),
        "autonomous_calls_n": autonomous_calls,
        "controller_feedback_calls_n": controller_calls,
        "autonomous_tool_choice_calls": trig["trigger_first_call"] + trig["trigger_proactive"] + trig["trigger_post_verdict_auto"],
        "controller_feedback_deep_last_check_retest_calls": deep_last_check_retest,
        "controller_feedback_fast_closing_gap_retest_calls": fast_closing_gap,
        "controller_feedback_fast_real_review_calls": trig["trigger_fast_real_review"],
        "proactive_investigation_calls_n": trig["trigger_proactive"],
        "proactive_pre_verdict_calls_n": sum(
            _int(r.get("proactive_pre_verdict_calls")) for r in rows),
        "proactive_pre_verdict_samples_n": cnt(
            lambda r: _int(r.get("proactive_pre_verdict_calls")) > 0),
        "post_verdict_autonomous_calls_n": trig["trigger_post_verdict_auto"],
        "last_check_triggered_n": triggered if mode == "deep" else 0,
        "last_check_triggered_rate": (r4(_ratio(triggered, n)) if mode == "deep" else 0.0),
        "last_check_checks_total": checks_total if mode == "deep" else 0,
        "last_check_retest_calls_n": deep_last_check_retest,
        "last_check_retest_samples_n": (cnt(
            lambda r: _int(r.get("trigger_last_check_retest")) > 0) if mode == "deep" else 0),
        "fast_closing_gap_retest_calls_n": fast_closing_gap,
        "fast_real_review_calls_n": trig["trigger_fast_real_review"],
        "fast_real_review_samples_n": cnt(
            lambda r: _int(r.get("trigger_fast_real_review")) > 0),
        "pim_called_sessions_n": cnt(lambda r: r.get("pim_called")),
        "pim_called_rate": r4(_ratio(cnt(lambda r: r.get("pim_called")), n)),
        "pim_calls_total": sum(_int(r.get("pim_call_count")) for r in rows),
        "pim_first_call_sessions_n": cnt(
            lambda r: _int(r.get("pim_first_call_n")) > 0),
        "pim_review_calls_n": sum(_int(r.get("pim_review_calls")) for r in rows),
        "pim_review_sessions_n": cnt(lambda r: _int(r.get("pim_review_calls")) > 0),
        "pim_role_counts": dict(pim_roles),
        "pim_same_region_sessions_n": cnt(lambda r: bool(r.get("pim_same_region"))),
        "pim_new_candidate_sessions_n": cnt(
            lambda r: _int(r.get("pim_new_candidates_n")) > 0),
        "pim_new_candidates_total": sum(_int(r.get("pim_new_candidates_n")) for r in rows),
        "pim_negative_evidence_sessions_n": cnt(
            lambda r: bool(r.get("pim_negative_evidence"))),
        "pim_high_response_sessions_n": cnt(
            lambda r: r.get("pim_has_high_response") is True),
        "pim_strong_sessions_n": cnt(lambda r: r.get("pim_strong_candidate") is True),
        "strong_present_sessions_n": cnt(
            lambda r: _int(r.get("strong_candidates_n")) > 0),
        "strong_present_rate": r4(_ratio(
            cnt(lambda r: _int(r.get("strong_candidates_n")) > 0), n)),
        "strong_on_gt_sessions_n": cnt(lambda r: _int(r.get("strong_on_gt_n")) > 0),
        "strong_adopted_sessions_n": cnt(lambda r: r.get("strong_adopted")),
        "strong_rejected_sessions_n": cnt(lambda r: r.get("strong_rejected")),
        "strong_abstained_sessions_n": cnt(lambda r: r.get("strong_abstained")),
        "strong_system_failure_sessions_n": cnt(lambda r: r.get("strong_system_failure")),
        "strong_on_gt_adopted_sessions_n": cnt(lambda r: r.get("strong_on_gt_adopted")),
        "strong_on_gt_not_adopted_sessions_n": cnt(
            lambda r: r.get("strong_on_gt_not_adopted")),
        "strong_off_gt_adopted_sessions_n": cnt(lambda r: r.get("strong_off_gt_adopted")),
        "high_trufor08_sessions_n": cnt(lambda r: r.get("high_trufor_08")),
        "high_trufor08_adopted_n": cnt(lambda r: r.get("high_trufor_08")
                                       and r.get("strong_adoption_outcome") == "adopted"),
        "high_trufor08_rejected_n": cnt(lambda r: r.get("high_trufor_08")
                                        and r.get("strong_adoption_outcome") == "rejected"),
        "high_trufor08_abstained_n": cnt(lambda r: r.get("high_trufor_08")
                                         and r.get("strong_adoption_outcome") == "abstain"),
        "high_trufor08_sf_n": cnt(lambda r: r.get("high_trufor_08")
                                  and r.get("strong_adoption_outcome") == "system_failure"),
        "skipped_duplicate_calls_n": skipped,
        "skipped_duplicate_sessions_n": cnt(
            lambda r: _int(r.get("skipped_duplicate_calls")) > 0),
        "suppressed_duplicate_count_n": sum(
            _int(r.get("suppressed_duplicate_count")) for r in rows),
        "unavailable_tool_calls_n": sum(
            _int(r.get("unavailable_tool_calls")) for r in rows),
        "failed_tool_calls_n": sum(_int(r.get("failed_tool_calls")) for r in rows),
        "repeated_action_turns_n": sum(
            _int(r.get("repeated_action_turns")) for r in rows),
        "invalid_action_turns_n": sum(
            _int(r.get("invalid_action_turns")) for r in rows),
    }


def engineering_cost_block(rows, scope_name, canon, mode):
    n = len(rows)
    def total(field):
        return sum(_int(r.get(field)) for r in rows)
    et = [r.get("elapsed_s") for r in rows if isinstance(r.get("elapsed_s"), (int, float))]
    inv = [r.get("investigation_elapsed_s") for r in rows
           if isinstance(r.get("investigation_elapsed_s"), (int, float))]
    syn_el = [r.get("synthesis_elapsed_s") for r in rows
              if isinstance(r.get("synthesis_elapsed_s"), (int, float))]
    # unique batch timings touched by this scope
    batch_rows = {}
    for r in rows:
        b = r.get("batch")
        if b not in batch_rows:
            batch_rows[b] = r
    wall_sum = sum(float(r.get("batch_wall_s") or 0) for r in batch_rows.values())
    startup_sum = sum(float(r.get("batch_server_startup_s") or 0)
                      for r in batch_rows.values())
    peak_batch = max([float(r.get("batch_peak_vram_gb") or 0)
                      for r in batch_rows.values()] or [0.0])
    num_batches = len(batch_rows)
    completed_in_touched = num_batches * 20
    cached_true = total("expert_calls_cached")
    uncached = total("expert_calls_uncached")
    pim_verified = total("pim_cache_hits_verified_telemetry_false")
    correction_attempted = sum(1 for r in rows if r.get("correction_attempted"))
    correction_adopted = sum(1 for r in rows if r.get("correction_adopted"))
    correction_accepted = sum(
        1 for r in rows if r.get("correction_attempted") and r.get("verdict_accepted"))
    syn_done = sum(1 for r in rows if r.get("synthesis_status") == "completed")
    syn_fail = sum(1 for r in rows
                   if r.get("synthesis_status") not in (None, "completed")) \
        if mode == "deep" else 0
    return {
        "scope": scope_name, "group": canon, "mode": mode, "n": n,
        "model_turns_total": total("model_turns"),
        "model_turns_mean": r4(_ratio(total("model_turns"), n)),
        "model_turns_p50": round(statistics.median(
            [r["model_turns"] for r in rows if isinstance(r.get("model_turns"), (int, float))]), 3)
        if any(isinstance(r.get("model_turns"), (int, float)) for r in rows) else None,
        "model_call_attempts_total": total("model_call_attempts"),
        "model_call_attempts_mean": r4(_ratio(total("model_call_attempts"), n)),
        "input_tokens_total": total("input_tokens"),
        "input_tokens_mean": r4(_ratio(total("input_tokens"), n)),
        "generated_tokens_total": total("generated_tokens"),
        "generated_tokens_mean": r4(_ratio(total("generated_tokens"), n)),
        "format_retries_total": total("format_retries"),
        "format_retry_sessions_n": sum(
            1 for r in rows if _int(r.get("format_retries")) > 0),
        "format_invalid_attempts_total": total("format_retry_invalid_attempts"),
        "format_invalid_categories": dict(collections.Counter(
            k for r in rows for k, v in (r.get("format_invalid_categories") or {}).items() for _ in range(v))),
        "truncated_calls_total": total("truncated_calls"),
        "truncated_sessions_n": sum(
            1 for r in rows if _int(r.get("truncated_calls")) > 0),
        "protocol_violations_total": total("protocol_violations"),
        "validation_failed_sessions_n": sum(
            1 for r in rows if r.get("validation_failed")),
        "validation_failed_rate": r4(_ratio(
            sum(1 for r in rows if r.get("validation_failed")), n)),
        "objective_validation_failed_sessions_n": sum(
            1 for r in rows if r.get("objective_validation_failed")),
        "objective_validation_failure_rate": r4(_ratio(
            sum(1 for r in rows if r.get("objective_validation_failed")), n)),
        "evidence_check_failed_sessions_n": sum(
            1 for r in rows if r.get("evidence_check_status") not in (None, "pass")),
        "spatial_audit_defect_sessions_n": sum(
            1 for r in rows if _int(r.get("spatial_n_defect")) > 0),
        "correction_attempted_sessions_n": correction_attempted,
        "correction_adopted_sessions_n": correction_adopted,
        "correction_accepted_sessions_n": correction_accepted,
        "correction_adopted_rate_of_attempted": r4(_ratio(
            correction_adopted, correction_attempted)),
        "correction_accepted_rate_of_attempted": r4(_ratio(
            correction_accepted, correction_attempted)),
        "correction_events_total": total("correction_events"),
        "extra_final_only_sessions_n": sum(
            1 for r in rows if r.get("extra_final_only_used")),
        "extra_final_only_turns_total": total("extra_final_only_turns"),
        "forced_conclusion_sessions_n": sum(
            1 for r in rows if _int(r.get("forced_conclusion_turns")) > 0),
        "forced_conclusion_turns_total": total("forced_conclusion_turns"),
        "budget_exhausted_sessions_n": sum(
            1 for r in rows if r.get("budget_exhausted")),
        "budget_exhausted_rate": r4(_ratio(
            sum(1 for r in rows if r.get("budget_exhausted")), n)),
        "synthesis_applicable": mode == "deep",
        "synthesis_completed_n": syn_done,
        "synthesis_failed_n": syn_fail,
        "synthesis_completed_rate": (r4(_ratio(syn_done, n))
                                     if mode == "deep" else None),
        "synthesis_elapsed_mean_s": r4(_ratio(sum(syn_el), len(syn_el)))
        if syn_el else None,
        "synthesis_elapsed_p50_s": round(statistics.median(syn_el), 3) if syn_el else None,
        "synthesis_input_tokens_total": total("synthesis_input_tokens"),
        "synthesis_generated_tokens_total": total("synthesis_generated_tokens"),
        "elapsed_s_mean": r4(_ratio(sum(et), len(et))) if et else None,
        "elapsed_s_p50": round(statistics.median(et), 3) if et else None,
        "elapsed_s_p95": A7.pct(et, 0.95) if hasattr(A7, "pct") else (
            round(sorted(et)[int(0.95 * (len(et) - 1))], 3) if et else None),
        "elapsed_s_sum": round(sum(et), 3) if et else None,
        "investigation_elapsed_s_mean": r4(_ratio(sum(inv), len(inv))) if inv else None,
        "expert_calls_total": total("expert_calls"),
        "expert_calls_cached": cached_true,
        "expert_calls_cached_telemetry": total("expert_calls_cached_telemetry"),
        "pim_cache_hits_verified_telemetry_false": pim_verified,
        "expert_calls_uncached": uncached,
        "expert_cache_hit_rate": r4(_ratio(cached_true, cached_true + uncached)),
        "peak_vram_gb_record_max": max(
            [float(r.get("peak_vram_gb") or 0) for r in rows] or [0.0]),
        "batch_peak_vram_gb_max": peak_batch if batch_rows else None,
        "batch_wall_s_sum": r4(wall_sum) if batch_rows else None,
        "batch_count_touched": num_batches,
        "server_startup_s_sum": r4(startup_sum) if batch_rows else None,
        "throughput_scope_images_per_hour_batch_wall": (
            round(n / (wall_sum / 3600.0), 2) if wall_sum else None),
        "throughput_touched_batch_sessions_per_hour_batch_wall": (
            round(completed_in_touched / (wall_sum / 3600.0), 2) if wall_sum else None),
    }


def single_expert_corrected(smap, probe_recs, trufor_recs, pim_recs, mask_cache):
    scopes = {"full250": A7.scope_membership(smap, "full250"),
              "isolated237": A7.scope_membership(smap, "isolated237")}
    out = {}
    rows_csv = []
    loc_json = {}
    loc_csv = []
    for scope, ids in scopes.items():
        probe_rows = []
        tf_rows = []
        pim_rows = []
        for sid in ids:
            t = smap[sid]
            label = t.get("truth_overall")
            local = t.get("truth_local")
            pr = (probe_recs.get(sid) or {}).get("probe") or {}
            tf = (trufor_recs.get(sid) or {}).get("trufor") or {}
            pm = (pim_recs.get(sid) or {}).get("pim") or {}
            p_score = pr.get("raw_score")
            tf_score = tf.get("score")
            if label in ("Real", "Fake"):
                pred = "Fake" if isinstance(p_score, (int, float)) and p_score >= 0.5 else "Real"
                probe_rows.append({"truth_overall": label, "formal_overall": pred,
                                   "raw_overall": pred, "probe_score": p_score})
            if local in ("Tampered", "Not tampered"):
                tf_pred = ("Tampered" if isinstance(tf_score, (int, float))
                           and tf_score >= 0.5 else "Not tampered")
                tf_rows.append({"truth_local": local, "formal_local": tf_pred,
                                "raw_local": tf_pred, "truth_overall": label,
                                "trufor_score": tf_score,
                                "strong": bool(tf.get("strong_candidate"))})
                pim_high = bool(pm.get("has_high_response"))
                pim_strong = bool(pm.get("strong_candidate"))
                pim_rows.append({"truth_local": local, "formal_local":
                                 "Tampered" if pim_high else "Not tampered",
                                 "raw_local": "Tampered" if pim_high else "Not tampered",
                                 "truth_overall": label,
                                 "has_high_response": pim_high,
                                 "strong_candidate": pim_strong})
        probe = {
            "formal": M.overall_class_metrics(probe_rows, "formal_overall", "truth_overall"),
            "raw": M.overall_class_metrics(probe_rows, "raw_overall", "truth_overall"),
            "definition": "PROBE raw score >= 0.5 -> Fake else Real; no abstain/SF; precision denominator = accepted predicted class",
        }
        tf = M.local_detection_metrics(tf_rows, "formal_local", "truth_local")
        tf["raw"] = M.local_detection_metrics(tf_rows, "raw_local", "truth_local")
        tf["definition"] = "TruFor image-level score >= 0.5 -> Tampered else Not tampered; no abstain/SF; local F1 exact from unrounded P/R"
        # PIM diagnostic binary matrices (not a formal classifier)
        pim_diag = {}
        for field, name in (("has_high_response", "map>=0.5_high_response"),
                            ("strong_candidate", "strong_candidate(mean>=0.90)")):
            edited = [r for r in pim_rows if r["truth_local"] == "Tampered"]
            unedited = [r for r in pim_rows if r["truth_local"] == "Not tampered"]
            tp = sum(1 for r in edited if r[field])
            fp = sum(1 for r in unedited if r[field])
            fn = len(edited) - tp
            tn = len(unedited) - fp
            prf = M.binary_prf_counts(tp, fp, fn, tn)
            prf["tampered_detection_rate"] = r4(_ratio(tp, len(edited)))
            prf["untampered_fp_rate"] = r4(_ratio(fp, len(unedited)))
            prf["definition"] = ("diagnostic only (PIM has no image-level score/confidence/reliability); "
                                 "not a formal prediction")
            pim_diag[name] = prf
        out[scope] = {"probe": probe, "trufor_local": tf, "pim_diagnostic": pim_diag}
        # localization per scope (read-only maps)
        loc = A7.localization_single_tables(ids, smap, trufor_recs, pim_recs, mask_cache)
        loc_json[scope] = {
            "trufor": A7.aggregate_localization(loc["trufor"], "trufor_map"),
            "pim": A7.aggregate_localization(loc["pim"], "pim_map"),
        }
        # flat CSV rows
        pf = probe["formal"]
        rows_csv.append({"expert": "probe", "dimension": "scope", "stratum": scope,
                         "scope": scope, **{k: pf.get(k) for k in (
                             "n", "correct", "wrong", "abstain", "system_failure",
                             "accuracy", "real_n", "real_correct", "real_fp",
                             "real_precision", "real_recall", "real_f1",
                             "fake_n", "fake_correct", "fake_wrong", "fake_miss",
                             "fake_precision", "fake_recall", "fake_f1")},
                         "confusion": pf.get("confusion")})
        lf = tf
        rows_csv.append({"expert": "trufor", "dimension": "scope", "stratum": scope,
                         "scope": scope, **{k: lf.get(k) for k in (
                             "n", "edited_n", "unedited_n", "tp", "fp", "fn",
                             "fn_explicit_not_tampered", "fn_uncertain",
                             "fn_system_failure", "tn", "precision", "recall",
                             "f1", "accuracy")},
                         "confusion": lf.get("confusion")})
        for nm in ("map>=0.5_high_response", "strong_candidate(mean>=0.90)"):
            m = pim_diag[nm]
            rows_csv.append({"expert": "pim", "dimension": "scope", "stratum": scope,
                             "scope": scope, "metric_variant": nm,
                             **{k: m.get(k) for k in (
                                 "n", "tp", "fp", "fn", "tn", "precision",
                                 "recall", "f1", "accuracy",
                                 "tampered_detection_rate", "untampered_fp_rate")}})
        for exp in ("trufor", "pim"):
            loc_csv.append({"expert": exp, "dimension": "scope", "stratum": scope,
                            "scope": scope, **loc_json[scope][exp]})
    # full250 breakdown by dataset/domain/mask_category/mask_kind
    full_ids = scopes["full250"]
    loc_all = A7.localization_single_tables(full_ids, smap, trufor_recs, pim_recs, mask_cache)
    loc_by_sid = {"trufor": {r["sample_id"]: r for r in loc_all["trufor"]},
                  "pim": {r["sample_id"]: r for r in loc_all["pim"]}}
    for dim, fn in (("dataset", lambda r: str(r.get("dataset") or "none")),
                    ("domain", lambda r: str(r.get("content_class") or "none")),
                    ("mask_category", lambda r: str(r.get("mask_category") or "none")),
                    ("mask_kind", lambda r: str(r.get("mask_kind") or "none"))):
        for stratum in sorted({fn(smap[sid]) for sid in full_ids}):
            ids = [sid for sid in full_ids if fn(smap[sid]) == stratum]
            if not ids:
                continue
            sub = single_expert_for_ids(ids, smap, probe_recs, trufor_recs, pim_recs)
            pf = sub["probe"]["formal"]
            rows_csv.append({"expert": "probe", "dimension": dim, "stratum": stratum,
                             "scope": "full250", **{k: pf.get(k) for k in (
                                 "n", "correct", "wrong", "real_n", "real_correct",
                                 "real_fp", "real_precision", "real_recall",
                                 "real_f1", "fake_n", "fake_correct", "fake_wrong",
                                 "fake_miss", "fake_precision", "fake_recall", "fake_f1",
                                 "accuracy")}})
            tfl = sub["trufor_local"]
            rows_csv.append({"expert": "trufor", "dimension": dim, "stratum": stratum,
                             "scope": "full250", **{k: tfl.get(k) for k in (
                                 "n", "edited_n", "unedited_n", "tp", "fp", "fn",
                                 "fn_explicit_not_tampered", "fn_uncertain",
                                 "fn_system_failure", "tn", "precision", "recall",
                                 "f1", "accuracy")}})
            for nm in ("map>=0.5_high_response", "strong_candidate(mean>=0.90)"):
                m = sub["pim_diagnostic"][nm]
                rows_csv.append({"expert": "pim", "dimension": dim, "stratum": stratum,
                                 "scope": "full250", "metric_variant": nm,
                                 **{k: m.get(k) for k in (
                                     "n", "tp", "fp", "fn", "tn", "precision",
                                     "recall", "f1", "accuracy",
                                     "tampered_detection_rate", "untampered_fp_rate")}})
            for exp, loc_key, map_key in (("trufor", "trufor", "trufor_map"),
                                          ("pim", "pim", "pim_map")):
                subrows = [loc_by_sid[loc_key][sid] for sid in ids
                           if sid in loc_by_sid[loc_key]]
                agg = A7.aggregate_localization(subrows, map_key)
                loc_csv.append({"expert": exp, "dimension": dim, "stratum": stratum,
                                "scope": "full250", **agg})
    return out, rows_csv, loc_json, loc_csv


def single_expert_for_ids(ids, smap, probe_recs, trufor_recs, pim_recs):
    probe_rows, tf_rows, pim_rows = [], [], []
    for sid in ids:
        t = smap[sid]
        label, local = t.get("truth_overall"), t.get("truth_local")
        p_score = ((probe_recs.get(sid) or {}).get("probe") or {}).get("raw_score")
        tf = (trufor_recs.get(sid) or {}).get("trufor") or {}
        pm = (pim_recs.get(sid) or {}).get("pim") or {}
        if label in ("Real", "Fake"):
            pred = "Fake" if isinstance(p_score, (int, float)) and p_score >= 0.5 else "Real"
            probe_rows.append({"truth_overall": label, "formal_overall": pred})
        if local in ("Tampered", "Not tampered"):
            tf_pred = ("Tampered" if isinstance(tf.get("score"), (int, float))
                       and tf.get("score") >= 0.5 else "Not tampered")
            tf_rows.append({"truth_local": local, "formal_local": tf_pred})
            pim_rows.append({"truth_local": local,
                             "has_high_response": bool(pm.get("has_high_response")),
                             "strong_candidate": bool(pm.get("strong_candidate"))})
    pim_diag = {}
    for field, name in (("has_high_response", "map>=0.5_high_response"),
                        ("strong_candidate", "strong_candidate(mean>=0.90)")):
        edited = [r for r in pim_rows if r["truth_local"] == "Tampered"]
        unedited = [r for r in pim_rows if r["truth_local"] == "Not tampered"]
        tp = sum(1 for r in edited if r[field])
        fp = sum(1 for r in unedited if r[field])
        fn = len(edited) - tp
        tn = len(unedited) - fp
        m = M.binary_prf_counts(tp, fp, fn, tn)
        m["tampered_detection_rate"] = r4(_ratio(tp, len(edited)))
        m["untampered_fp_rate"] = r4(_ratio(fp, len(unedited)))
        pim_diag[name] = m
    return {
        "probe": {"formal": M.overall_class_metrics(probe_rows, "formal_overall", "truth_overall")},
        "trufor_local": M.local_detection_metrics(tf_rows, "formal_local", "truth_local"),
        "pim_diagnostic": pim_diag,
    }


def agent_vs_single_corrected(features, probe_pred, trufor_pred, smap):
    def correct_overall(f, sid):
        t = smap[sid].get("truth_overall")
        return bool(f[sid].get("verdict_accepted") and f[sid].get("formal_overall") == t)
    def correct_local(f, sid):
        t = smap[sid].get("truth_local")
        return bool(f[sid].get("verdict_accepted") and f[sid].get("formal_local") == t)
    out = {}
    for canon in CANON:
        out[canon] = {}
        for scope in ("full250", "isolated237"):
            ids = A7.scope_membership(smap, scope)
            ids_overall = [s for s in ids if smap[s].get("truth_overall") in ("Real", "Fake")]
            rows = []
            for sid in ids_overall:
                a = correct_overall(features[canon], sid)
                p = probe_pred.get(sid) == smap[sid].get("truth_overall")
                rows.append({"agent": a, "single": p, "sid": sid})
            def summarize(rows):
                both_c = sum(1 for r in rows if r["agent"] and r["single"])
                resc = [r["sid"] for r in rows if r["agent"] and not r["single"]]
                intro = [r["sid"] for r in rows if not r["agent"] and r["single"]]
                both_w = sum(1 for r in rows if not r["agent"] and not r["single"])
                return {
                    "n": len(rows), "both_correct": both_c,
                    "agent_correct_single_wrong_rescued": len(resc),
                    "agent_wrong_single_correct_introduced": len(intro),
                    "both_wrong": both_w, "rescued_ids": resc, "introduced_ids": intro,
                    "rescued_rate": r4(_ratio(len(resc), len(rows))),
                    "introduced_rate": r4(_ratio(len(intro), len(rows))),
                }
            res = {"probe_overall": summarize(rows)}
            if canon == "B0B2":
                ids_local = [s for s in ids if smap[s].get("truth_local") in
                             ("Tampered", "Not tampered")]
                lrows = []
                for sid in ids_local:
                    a = correct_local(features[canon], sid)
                    t = smap[sid].get("truth_local")
                    s = trufor_pred.get(sid) == t
                    lrows.append({"agent": a, "single": s, "sid": sid})
                res["trufor_local"] = summarize(lrows)
            out[canon][scope] = res
    return out


def paired_corrected(features, smap):
    def state(f, sid, dim):
        return f[sid].get("overall_state" if dim == "overall" else "local_state")
    def block(fa, fb, ids, pair, dim, equivalent=False):
        if dim == "local" and pair == "A1_vs_A3":
            return {"pair": pair, "dimension": dim, "n": 0,
                    "note": "fast local not applicable"}
        ids_lab = [sid for sid in ids
                   if smap[sid].get("truth_overall") in ("Real", "Fake")
                   and (dim == "overall" or smap[sid].get("truth_local") in
                        ("Tampered", "Not tampered"))]
        trans = collections.Counter()
        ca_map, cb_map = {}, {}
        for sid in ids_lab:
            sa, sb = state(fa, sid, dim), state(fb, sid, dim)
            ca_map[sid] = sa == "correct"
            cb_map[sid] = sb == "correct"
            trans[f"{sa}->{sb}"] += 1
        ca = sum(1 for sid in ids_lab if ca_map[sid])
        cb = sum(1 for sid in ids_lab if cb_map[sid])
        fixed = sum(1 for sid in ids_lab if cb_map[sid] and not ca_map[sid])
        broke = sum(1 for sid in ids_lab if ca_map[sid] and not cb_map[sid])
        p = M.mcnemar_exact_two_sided(broke, fixed)
        ci = M.paired_bootstrap_ci(ids_lab, ca_map, cb_map, seed=0, n_boot=2000)
        return {
            "pair": pair, "dimension": dim, "equivalent_shared": bool(equivalent),
            "n": len(ids_lab),
            "transitions": dict(sorted(trans.items())),
            "correct_a": ca, "accuracy_a": r4(_ratio(ca, len(ids_lab))),
            "correct_b": cb, "accuracy_b": r4(_ratio(cb, len(ids_lab))),
            "delta_pp": round((cb - ca) / len(ids_lab) * 100.0, 2) if ids_lab else None,
            "fixed_n": fixed, "broke_n": broke,
            "discordant_b_correct_a_not": fixed,
            "discordant_a_correct_b_not": broke,
            "mcnemar_exact_p": round(p, 6),
            "bootstrap_ci95_pp": list(ci) if ci else None,
        }
    out = {}
    for pair, ca, cb, dims in (("A1_vs_A3", "A1", "A3", ("overall",)),
                               ("B0_vs_B2", "B0B2", "B0B2", ("overall", "local")),
                               ("A1_vs_B0B2", "A1", "B0B2", ("overall",)),
                               ("A3_vs_B0B2", "A3", "B0B2", ("overall",))):
        out[pair] = {}
        for scope in ("full250", "isolated237"):
            ids = A7.scope_membership(smap, scope)
            out[pair][scope] = {}
            for dim in dims:
                out[pair][scope][dim] = block(
                    features[ca], features[cb], ids, pair, dim,
                    equivalent=(pair == "B0_vs_B2"))
    # changed rows A1->A3
    for scope in ("full250", "isolated237"):
        ids = A7.scope_membership(smap, scope)
        changed = []
        for sid in ids:
            if sid not in features["A1"] or sid not in features["A3"]:
                continue
            fa, fb = features["A1"][sid], features["A3"][sid]
            if (fa.get("formal_overall") == fb.get("formal_overall")
                    and fa.get("raw_overall") == fb.get("raw_overall")
                    and fa.get("overall_state") == fb.get("overall_state")):
                continue
            s = smap[sid]
            if fb.get("overall_state") == "correct" and fa.get("overall_state") != "correct":
                cclass = "fixed"
            elif fa.get("overall_state") == "correct" and fb.get("overall_state") != "correct":
                cclass = "broke"
            else:
                cclass = "state_change"
            changed.append({
                "scope": scope, "sample_id": sid, "dataset": s.get("dataset"),
                "group": s.get("group"), "content_class": s.get("content_class"),
                "truth_overall": s.get("truth_overall"),
                "truth_local": s.get("truth_local"),
                "change_class": cclass,
                "A1_formal_overall": fa.get("formal_overall"),
                "A3_formal_overall": fb.get("formal_overall"),
                "A1_raw_overall": fa.get("raw_overall"),
                "A3_raw_overall": fb.get("raw_overall"),
                "A1_overall_state": fa.get("overall_state"),
                "A3_overall_state": fb.get("overall_state"),
                "A1_verdict_accepted": fa.get("verdict_accepted"),
                "A3_verdict_accepted": fb.get("verdict_accepted"),
                "A1_executed_order": fa.get("executed_order_str"),
                "A3_executed_order": fb.get("executed_order_str"),
                "A1_probe_score": fa.get("probe_score"),
                "A3_probe_score": fb.get("probe_score"),
                "A1_trufor_score": fa.get("trufor_score"),
                "A3_trufor_score": fb.get("trufor_score"),
                "A1_report": (fa.get("report") or "")[:800],
                "A3_report": (fb.get("report") or "")[:800],
            })
        out["A1_vs_A3"][scope]["changed_n"] = len(changed)
        out["A1_vs_A3"][scope]["changed_rows"] = changed
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    smap, mask_cache, probe_recs, trufor_recs, pim_recs, features, bg01_notes = build_features()
    scopes = {s: A7.scope_membership(smap, s) for s in ("full250", "isolated237", "cord10")}
    print("features built", {k: len(v) for k, v in features.items()}, flush=True)

    # per-image wide/long (same data as §14.199.7, new directory; raw/formal explicit)
    wide, long_rows = [], []
    for sid, sample in sorted(smap.items(), key=lambda kv: kv[1].get("order") or 0):
        base = {
            "sample_id": sid, "batch": sample.get("batch"),
            "order": sample.get("order"), "dataset": sample.get("dataset"),
            "group": sample.get("group"), "content": sample.get("content"),
            "content_class": sample.get("content_class"),
            "mask_kind": sample.get("mask_kind"),
            "mask_category": sample.get("mask_category"),
            "generation_method": sample.get("generation_method"),
            "edit_method": sample.get("edit_method"),
            "notes": sample.get("notes"),
            "truth_overall": sample.get("truth_overall"),
            "truth_local": sample.get("truth_local"),
            "score_primary": sample.get("score_primary_bool"),
            "in_isolated237": sample.get("in_isolated237"),
            "in_cord10": sample.get("in_cord10"),
            "sft_overlap": sample.get("sft_split_v2_train_source_overlap"),
            "history200_near": sample.get("history200_near_duplicate"),
        }
        w = dict(base)
        for disp in DISPLAY:
            canon = ALIAS[disp]
            f = features[canon][sid]
            lr = {**base, "display_group": disp, "canonical_group": canon,
                  **{k: v for k, v in f.items() if k not in (
                      "batch", "order", "truth_overall", "truth_local", "dataset",
                      "group", "content", "content_class", "mask_kind",
                      "mask_category", "notes", "generation_method", "edit_method")}}
            long_rows.append(_flat(lr))
            for k, v in f.items():
                if k in ("sample_id", "batch", "order", "truth_overall",
                         "truth_local", "dataset", "group", "content",
                         "content_class", "mask_kind", "mask_category", "notes",
                         "generation_method", "edit_method", "strong_candidate_rows",
                         "bg01_mismatches", "feedback_kinds", "feedback_roles",
                         "correction_feedback_kinds", "pim_roles",
                         "pim_relation_types", "format_invalid_categories",
                         "expert_timings", "mode", "canonical_group"):
                    continue
                w[f"{disp}_{k}"] = v
            for field in ("report", "synthesis", "reasoning"):
                w[f"{disp}_{field}"] = f.get(field)
        a1, a3 = features["A1"][sid], features["A3"][sid]
        w["A1_vs_A3_formal_changed"] = a1.get("formal_overall") != a3.get("formal_overall")
        w["A1_vs_A3_state_changed"] = a1.get("overall_state") != a3.get("overall_state")
        w["A1_vs_A3_gain"] = (a3.get("overall_state") == "correct"
                              and a1.get("overall_state") != "correct")
        w["A1_vs_A3_regression"] = (a1.get("overall_state") == "correct"
                                    and a3.get("overall_state") != "correct")
        w["B0_vs_B2_equivalent"] = True
        wide.append(w)
    jwrite(OUT / "per_image_wide.json", wide)
    wcsv(OUT / "per_image_wide.csv", [_flat(r) for r in wide])
    jwrite(OUT / "per_image_long.json", long_rows)
    wcsv(OUT / "per_image_long.csv", long_rows)
    print("per_image written", len(wide), len(long_rows), flush=True)

    # scope blocks + classification metrics
    scope_blocks = {}
    classification_rows = []
    confusion = {}
    for canon in CANON:
        scope_blocks[canon] = {}
        confusion[canon] = {}
        for scope in ("full250", "isolated237", "cord10"):
            rows = [features[canon][s] for s in scopes[scope]]
            blk = compute_block(rows, scope, canon)
            scope_blocks[canon][scope] = blk
            confusion[canon][scope] = {
                "formal": (blk.get("formal") or {}).get("confusion"),
                "raw": (blk.get("raw") or {}).get("confusion"),
                "local_formal": (blk.get("local_formal") or {}).get("confusion"),
                "local_raw": (blk.get("local_raw") or {}).get("confusion"),
            }
            for disp in DISPLAY:
                if ALIAS[disp] == canon:
                    row = compact_row("scope", scope, blk)
                    row["group"] = disp
                    classification_rows.append(row)
    wcsv(OUT / "classification_metrics.csv", classification_rows)
    wcsv(OUT / "scope_summary_250_237_cord.csv", classification_rows)
    jwrite(OUT / "confusion_matrices_14199_8.json", confusion)

    # breakdowns
    dim_fns = {
        "dataset": lambda r: str(r.get("dataset") or "none"),
        "domain": lambda r: str(r.get("content_class") or "none"),
        "group_RGTE": lambda r: str(r.get("group") or "CORD"),
        "content": lambda r: str(r.get("content") or "none"),
        "mask_category": lambda r: str(r.get("mask_category") or "none"),
        "mask_kind": lambda r: str(r.get("mask_kind") or "none"),
        "generation_method": lambda r: str(r.get("generation_method") or "none"),
        "edit_method": lambda r: str(r.get("edit_method") or "none"),
    }
    breakdowns = {}
    full_ids = scopes["full250"]
    for dim, fn in dim_fns.items():
        dim_json = {}
        rows_out = []
        strata = sorted({fn(features["A1"][sid]) for sid in full_ids})
        for canon in CANON:
            dim_json[canon] = {}
            for stratum in strata:
                ids = [sid for sid in full_ids if fn(features[canon][sid]) == stratum]
                if not ids:
                    continue
                blk = compute_block([features[canon][s] for s in ids],
                                    f"{dim}:{stratum}", canon)
                dim_json[canon][stratum] = blk
                for disp in DISPLAY:
                    if ALIAS[disp] == canon:
                        row = compact_row(dim, stratum, blk)
                        row["group"] = disp
                        rows_out.append(row)
        breakdowns[dim] = dim_json
        wcsv(OUT / f"{dim}_summary.csv", rows_out)
    jwrite(OUT / "breakdowns_14199_8.json", breakdowns)

    # agent autonomy + engineering/cost
    agent_json = {c: {} for c in CANON}
    eng_json = {c: {} for c in CANON}
    agent_rows, eng_rows = [], []
    for canon in CANON:
        mode = "fast" if canon in ("A1", "A3") else "deep"
        for scope in ("full250", "isolated237", "cord10"):
            rows = [features[canon][s] for s in scopes[scope]]
            ab = agent_autonomy_block(rows, scope, canon, mode)
            eb = engineering_cost_block(rows, scope, canon, mode)
            agent_json[canon][scope] = ab
            eng_json[canon][scope] = eb
            for disp in DISPLAY:
                if ALIAS[disp] == canon:
                    ar = {**ab, "group": disp}; ar.pop("scope", None)
                    agent_rows.append({"scope": scope, **ar})
                    er = {**eb, "group": disp}; er.pop("scope", None)
                    eng_rows.append({"scope": scope, **er})
    jwrite(OUT / "agent_autonomy_14199_8.json", agent_json)
    jwrite(OUT / "engineering_cost_14199_8.json", eng_json)
    wcsv(OUT / "agent_autonomy.csv", [_flat(r) for r in agent_rows])
    wcsv(OUT / "engineering_cost.csv", [_flat(r) for r in eng_rows])

    # BG01
    bg_rows = []
    for n in bg01_notes:
        bg_rows.append({
            "group": n["group"], "sample_id": n["sample_id"],
            "conversation_index": n["conversation_index"],
            "model_turns": n["model_turns"], "expert_calls": n["expert_calls"],
            "visible_expert_remaining": n["visible"][0],
            "visible_expert_limit": n["visible"][1],
            "visible_model_remaining": n["visible"][2],
            "visible_model_limit": n["visible"][3],
            "visible_budget": n["visible"][4],
            "visible_action": n["visible"][5],
            "actual_expert_remaining": n["actual"][0],
            "actual_model_remaining": n["actual"][2],
            "actual_budget": n["actual"][4],
            "stale_fields": n["stale_fields"], "stale": n["stale"],
        })
    wcsv(OUT / "bg01_real_run_notes.csv", bg_rows)
    wcsv(OUT / "bg01_real_run_stale.csv", [r for r in bg_rows if r["stale"]])
    bg_summary = {
        "schema": "bg01_real_run_check_14199_8/1",
        "generated_at": now(),
        "scope": "all 780 real sessions; every state note delivered to model",
        "state_notes_checked": len(bg01_notes),
        "stale_notes": sum(1 for x in bg01_notes if x["stale"]),
        "expert_budget_stale": sum(1 for x in bg01_notes
                                   if "expert_calls_remaining" in x["stale_fields"]),
        "model_budget_stale": sum(1 for x in bg01_notes
                                  if "model_turns_remaining" in x["stale_fields"]),
        "budget_label_stale": sum(1 for x in bg01_notes
                                  if "budget_label" in x["stale_fields"]),
        "exhausted_action_stale": sum(1 for x in bg01_notes
                                      if "exhausted_action" in x["stale_fields"]),
        "by_group": {c: {
            "n_notes": sum(1 for n in bg01_notes if n["group"] == c),
            "stale_notes": sum(1 for n in bg01_notes if n["group"] == c and n["stale"]),
            "sessions_checked": len({n["sample_id"] for n in bg01_notes if n["group"] == c}),
        } for c in CANON},
    }
    jwrite(OUT / "bg01_real_run_check.json", bg_summary)

    # single expert corrected
    single_json, single_csv, loc_json, loc_csv = single_expert_corrected(
        smap, probe_recs, trufor_recs, pim_recs, mask_cache)
    jwrite(OUT / "single_expert_summary.json", {
        "schema": "eval260_single_expert_14199_8/1",
        "generated_at": now(),
        "definitions": {
            "probe": "raw score >= 0.5 -> Fake else Real; existing threshold; no abstain/SF; precision denominator = predicted Fake (or Real) total",
            "trufor_local": "image-level score >= 0.5 -> Tampered else Not tampered; existing threshold; local P/R/F1 from exact counts; FN split available in local metrics (zero abstain/SF for deterministic single expert)",
            "pim": "map-only diagnostic: map>=0.5 high response and strong_candidate(mean>=0.90); no formal image-level score/local label; diagnostic only",
        },
        "scopes": single_json,
        "localization": loc_json,
    })
    wcsv(OUT / "single_expert_summary.csv", single_csv)
    jwrite(OUT / "single_expert_localization.json", loc_json)
    wcsv(OUT / "single_expert_localization.csv", loc_csv)
    # Agent vs single
    probe_pred = {}
    for sid, rec in probe_recs.items():
        p = (rec.get("probe") or {}).get("raw_score")
        probe_pred[sid] = "Fake" if isinstance(p, (int, float)) and p >= 0.5 else "Real"
    trufor_pred = {}
    for sid, rec in trufor_recs.items():
        sc = (rec.get("trufor") or {}).get("score")
        trufor_pred[sid] = "Tampered" if isinstance(sc, (int, float)) and sc >= 0.5 else "Not tampered"
    avs = agent_vs_single_corrected(features, probe_pred, trufor_pred, smap)
    jwrite(OUT / "agent_vs_single_expert.json", avs)
    rescue_rows = []
    for canon in CANON:
        for scope in ("full250", "isolated237"):
            for key in ("probe_overall", "trufor_local"):
                b = (avs[canon][scope] or {}).get(key)
                if not b:
                    continue
                for kind, field in (("rescued", "rescued_ids"),
                                    ("introduced", "introduced_ids")):
                    for sid in b.get(field) or []:
                        f = features[canon][sid]
                        s = smap[sid]
                        rescue_rows.append({
                            "group": canon, "scope": scope,
                            "comparison": key, "kind": kind, "sample_id": sid,
                            "dataset": s.get("dataset"),
                            "content_class": s.get("content_class"),
                            "truth_overall": s.get("truth_overall"),
                            "truth_local": s.get("truth_local"),
                            "agent_formal_overall": f.get("formal_overall"),
                            "agent_formal_local": f.get("formal_local"),
                            "verdict_accepted": f.get("verdict_accepted"),
                            "probe_score": f.get("probe_score"),
                            "trufor_score": f.get("trufor_score"),
                            "single_pred": (probe_pred.get(sid) if key == "probe_overall"
                                            else trufor_pred.get(sid)),
                            "executed_order": f.get("executed_order_str"),
                            "report": (f.get("report") or "")[:500],
                        })
    wcsv(OUT / "agent_rescue_introduced_cases.csv", rescue_rows)

    # paired corrected
    paired = paired_corrected(features, smap)
    # CORD observation changes
    cord_rows = []
    for sid in scopes["cord10"]:
        fa, fb = features["A1"][sid], features["A3"][sid]
        cord_rows.append({
            "sample_id": sid, "dataset": smap[sid].get("dataset"),
            "A1_formal_overall": fa.get("formal_overall"),
            "A3_formal_overall": fb.get("formal_overall"),
            "A1_raw_overall": fa.get("raw_overall"),
            "A3_raw_overall": fb.get("raw_overall"),
            "A1_verdict_accepted": fa.get("verdict_accepted"),
            "A3_verdict_accepted": fb.get("verdict_accepted"),
            "A1_executed_order": fa.get("executed_order_str"),
            "A3_executed_order": fb.get("executed_order_str"),
            "A1_report": fa.get("report"), "A3_report": fb.get("report"),
        })
    paired["A1_vs_A3"]["cord10_observation"] = cord_rows
    # extract changed rows to separate files before writing summary
    for scope in ("full250", "isolated237"):
        ch = paired["A1_vs_A3"][scope].pop("changed_rows", [])
        jwrite(OUT / f"paired_changes_A1_A3_{scope}.json", ch)
        if scope == "full250":
            wcsv(OUT / "paired_changes_A1_A3_full250.csv", [_flat(r) for r in ch])
    wcsv(OUT / "paired_changes_A1_A3_cord10.csv", cord_rows)
    jwrite(OUT / "paired_summary_14199_8.json", paired)
    jwrite(OUT / "paired_B0_vs_B2.json", {
        "schema": "eval260_paired_B0_vs_B2_14199_8/1",
        "generated_at": now(), "equivalent_shared": True,
        "canonical_group": "B0B2",
        "proof": str(EXP7 / "stage0/proof/B0_B2_equivalence.json"),
        "result": paired["B0_vs_B2"],
    })

    # before/after comparison against §14.199.7 summary
    old_summary = jload(EXP7 / "analysis/summary_14199_7.json", {}) or {}
    fix_rows = []
    # Groups A1/A3/B0B2 (B0 and B2 were identical in §14.199.7; report once as B0B2)
    for disp in ("A1", "A3", "B0"):
        canon = ALIAS[disp]
        group_out = "B0B2" if disp in ("B0", "B2") else disp
        for scope in ("full250", "isolated237"):
            oldb = (((old_summary.get("groups") or {}).get(disp) or {})
                    .get("scopes") or {}).get(scope) or {}
            newb = scope_blocks[canon][scope]
            for source in ("formal", "raw"):
                o = oldb.get(source) or {}
                nb = newb.get(source) or {}
                for field in ("real_precision", "real_recall", "real_f1",
                              "fake_precision", "fake_recall", "fake_f1"):
                    fix_rows.append({
                        "group": group_out, "scope": scope, "source": source,
                        "metric": field, "old_14199_7": o.get(field),
                        "new_14199_8": nb.get(field),
                        "changed": o.get(field) != nb.get(field),
                    })
    # PROBE single-expert before/after (old §14.199.7 single_expert table vs new exact)
    for scope in ("full250", "isolated237"):
        for source in ("formal", "raw"):
            o = (((old_summary.get("single_expert") or {}).get(scope) or {})
                 .get("probe") or {}).get(source) or {}
            nb = ((single_json.get(scope) or {}).get("probe") or {}).get(source) or {}
            for field in ("real_precision", "real_recall", "real_f1",
                          "fake_precision", "fake_recall", "fake_f1"):
                fix_rows.append({
                    "group": "PROBE", "scope": scope, "source": source,
                    "metric": field, "old_14199_7": o.get(field),
                    "new_14199_8": nb.get(field),
                    "changed": o.get(field) != nb.get(field),
                })
    jwrite(OUT / "before_after_metric_fix.json", fix_rows)
    wcsv(OUT / "before_after_metric_fix.csv", fix_rows)

    summary = {
        "schema": "eval260_version_selection_summary_14199_8/1",
        "generated_at": now(),
        "branch": "codex/controller-objective-validation-fix",
        "base_commit": "b409c806",
        "source_experiment": str(EXP7),
        "no_model_or_expert_rerun": True,
        "scope_counts": {k: len(v) for k, v in scopes.items()},
        "merged_groups": {"B0": "B0B2", "B2": "B0B2"},
        "definitions": {
            "formal": "system accepted verdict only; active Uncertain = abstain; validation/format/runtime failure = system failure; all stay in overall denominator",
            "raw": "model-submitted legal label even if later rejected; non-parseable/missing label = system failure",
            "real_precision": "TP_real / (TP_real + truth_Fake_pred_Real); denominator is all accepted predictions of Real",
            "fake_precision": "TP_fake / (TP_fake + truth_Real_pred_Fake); denominator is all accepted predictions of Fake",
            "recall": "TP_class / all truth samples of class; abstain and system failures in denominator",
            "f1": "2*precision*recall/(precision+recall) computed from unrounded intermediate ratios; final rounded 4 decimals",
            "local": "Tampered/Not tampered; precision denominator = predicted Tampered; recall denominator = all truth Tampered (including explicit miss/Uncertain/SF); FN split explicit_not_tampered/uncertain/system_failure; F1 exact",
            "localization": "edited images with truth mask; missing/no predicted regions contribute 0 IoU and 0 hit; denominators per scope/mask category reported",
            "synthesis": "deep only; fast N/A (not 0%)",
            "throughput": "scope images/hour and touched-batch sessions/hour both reported; stage full260 uses touched-batch metric",
        },
        "groups": {disp: {"canonical_group": ALIAS[disp],
                          "scopes": {scope: scope_blocks[ALIAS[disp]][scope]
                                     for scope in ("full250", "isolated237", "cord10")}}
                   for disp in DISPLAY},
        "confusion_matrices": confusion,
        "breakdowns": breakdowns,
        "agent_autonomy": agent_json,
        "engineering_cost": eng_json,
        "bg01_real_run_check": bg_summary,
        "single_expert": single_json,
        "single_expert_localization": loc_json,
        "agent_vs_single_expert": avs,
        "paired": paired,
        "before_after_metric_fix": fix_rows,
    }
    jwrite(OUT / "summary_14199_8.json", summary)
    print("summary written", flush=True)
    for disp in DISPLAY:
        b = scope_blocks[ALIAS[disp]]["full250"]
        f, r = b.get("formal") or {}, b.get("raw") or {}
        lf = b.get("local_formal") or {}
        print(disp, "formal", f.get("correct"), "/", b.get("n"), f.get("accuracy"),
              "realP/F1", f.get("real_precision"), f.get("real_f1"),
              "fakeP/F1", f.get("fake_precision"), f.get("fake_f1"),
              "raw", r.get("correct"), r.get("real_precision"), r.get("fake_precision"),
              "localF1", lf.get("f1"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
