#!/usr/bin/env python3
"""§14.197 analysis: fast A0/A1 + deep B0/B1 on frozen 16 & cross12.

Read-only over run records/traces; writes analysis summaries only.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import dual_metrics, project_prediction  # noqa: E402

BASE = ROOT / "sft_data/trufor_evidence_adoption_14197_20261224"


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def load_records(arm_dir: Path):
    out = {}
    candidates = []
    for name in ("records.json", "records.jsonl"):
        p = arm_dir / name
        if p.exists():
            candidates.append(p)
    if not candidates:
        for p in sorted(arm_dir.rglob("records.json")):
            candidates.append(p)
    for p in candidates:
        if p.suffix == ".jsonl":
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
                    if x.strip()]
        else:
            data = jload(p, [])
            rows = data if isinstance(data, list) else data.get("records", [])
        for r in rows:
            if r.get("sample_id"):
                out[str(r["sample_id"])] = r
    return out


def trace_of(rec):
    tp = rec.get("trace_path")
    if not tp:
        return {}
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return jload(p, {}) or {}


def build_samples():
    frozen = jload(BASE / "frozen_manifest.json", {})
    orig = {}
    for s in frozen.get("original16", {}).get("samples", []):
        s = dict(s)
        if not s.get("mask_path"):
            # original16 stored mask_path in manifest; ensure absolute
            pass
        orig[s["sample_id"]] = {
            **s,
            "truth_overall": s.get("label"),
            "truth_local": s.get("local_manipulation"),
            "set": "orig16",
        }
    cross = {}
    truth = frozen.get("cross12_truth", {})
    paths = {x["sample_id"]: x for x in frozen.get("cross12", [])}
    for sid, t in truth.items():
        meta = paths.get(sid, {})
        cross[sid] = {
            "sample_id": sid,
            "dataset": t.get("dataset"),
            "group": t.get("group"),
            "label": t.get("label"),
            "local_manipulation": t.get("local"),
            "path": meta.get("path"),
            "mask_path": meta.get("mask_path"),
            "mask_ratio": t.get("mask_ratio"),
            "resized": t.get("resized", False),
            "truth_overall": t.get("label"),
            "truth_local": t.get("local"),
            "reason": meta.get("reason"),
            "set": "cross12",
        }
    return orig, cross


def fast_metrics(records, samples):
    n = len(records)
    c = collections.Counter()
    per = []
    for sid, r in records.items():
        s = samples.get(sid, {})
        truth = s.get("truth_overall")
        v = r.get("verdict")
        order = list(r.get("executed_order") or [])
        row = {
            "sample_id": sid, "truth": truth, "verdict": v,
            "overall_correct": v == truth,
            "abstain": v == "Uncertain",
            "order": order, "first_tool": r.get("first_tool"),
            "expert_calls": r.get("expert_calls") or 0,
            "turns": r.get("model_turns") or 0,
            "format_retries": r.get("format_retries") or 0,
            "truncated": r.get("truncated_calls") or 0,
            "protocol_violations": r.get("protocol_violations") or 0,
            "verdict_status": r.get("verdict_status"),
            "input_tokens": r.get("input_tokens") or 0,
            "generated_tokens": r.get("generated_tokens") or 0,
            "elapsed_s": r.get("elapsed_s") or 0.0,
            "report": r.get("report") or "",
            "probe_score": r.get("probe_score"),
            "trufor_score": r.get("trufor_score"),
            "pim_called": bool(r.get("pim_called")),
            "trace_path": r.get("trace_path"),
        }
        # system failure if no legal model verdict
        fs = project_prediction(r, trace_of(r)).get("final_status", {})
        row["system_failure"] = not bool(fs.get("model_submitted")) or bool(
            fs.get("failure_category") in ("format_or_unparseable", "runtime_error"))
        if truth == "Real":
            likely = sid.lower().startswith(("mnw__", "autosplice__51724__authentic", "genimage__real"))
            row["real_like"] = True
        else:
            row["real_like"] = False
        per.append(row)
        c["n"] += 1
        if v == truth:
            c["correct"] += 1
        elif v == "Uncertain":
            c["abstain"] += 1
        else:
            c["wrong"] += 1
        if truth == "Real":
            c["real_n"] += 1
            if v == "Real": c["real_correct"] += 1
            elif v == "Fake": c["real_fp"] += 1
            elif v == "Uncertain": c["real_abstain"] += 1
        else:
            c["fake_n"] += 1
            if v == "Fake": c["fake_detect"] += 1
            elif v == "Real": c["fake_miss"] += 1
            elif v == "Uncertain": c["fake_abstain"] += 1
        for t in order:
            c[f"calls_{t}"] += 1
        c["calls_total"] += len(order)
        c["single_expert_correct"] += int(
            len(order) == 1 and v == truth and v != "Uncertain")
        c["strong_probe_continue"] += int(
            bool(order and order[0] == "probe" and len(order) > 1
                 and isinstance(r.get("probe_score"), (int, float))
                 and float(r.get("probe_score")) >= 0.5))
        c["trufor_called"] += int("trufor" in order)
        c["trufor_score_high"] += int(
            "trufor" in order and isinstance(r.get("trufor_score"), (int, float))
            and float(r.get("trufor_score")) >= 0.8)
        c["trufor_strong_direct_correct"] += int(
            bool("trufor" in order and order[-1] == "trufor" and v == truth
                 and v != "Uncertain" and isinstance(r.get("trufor_score"), (int, float))
                 and float(r.get("trufor_score")) >= 0.8))
        c["pim_called"] += int("pim" in order)
        c["format_retries"] += row["format_retries"]
        c["truncated"] += row["truncated"]
        c["protocol_violations"] += row["protocol_violations"]
        c["system_failure"] += int(row["system_failure"])
        c["input_tokens"] += row["input_tokens"]
        c["generated_tokens"] += row["generated_tokens"]
        c["elapsed_total"] += row["elapsed_s"]
        c[f"first_{r.get('first_tool') or 'none'}"] += 1
    first = collections.Counter(r.get("first_tool") for r in records.values())
    elapsed = [r.get("elapsed_s") or 0 for r in records.values()]
    return {
        "n": n,
        "overall_correct": c["correct"],
        "overall_accuracy": round(c["correct"] / n, 4) if n else None,
        "overall_wrong": c["wrong"],
        "overall_abstain": c["abstain"],
        "overall_abstain_rate": round(c["abstain"] / n, 4) if n else None,
        "real_n": c["real_n"], "real_correct": c["real_correct"],
        "real_fp": c["real_fp"], "real_abstain": c["real_abstain"],
        "fake_n": c["fake_n"], "fake_detect": c["fake_detect"],
        "fake_miss": c["fake_miss"], "fake_abstain": c["fake_abstain"],
        "first_tools": dict(first),
        "calls_total": c["calls_total"],
        "calls_probe": c["calls_probe"], "calls_trufor": c["calls_trufor"],
        "calls_pim": c["calls_pim"],
        "calls_mean": round(c["calls_total"] / n, 4) if n else None,
        "single_expert_correct": c["single_expert_correct"],
        "strong_probe_continue": c["strong_probe_continue"],
        "trufor_called": c["trufor_called"],
        "trufor_score_high": c["trufor_score_high"],
        "trufor_strong_direct_correct": c["trufor_strong_direct_correct"],
        "pim_called": c["pim_called"],
        "format_retries": c["format_retries"],
        "truncated": c["truncated"],
        "protocol_violations": c["protocol_violations"],
        "system_failure": c["system_failure"],
        "input_tokens_total": c["input_tokens"],
        "generated_tokens_total": c["generated_tokens"],
        "elapsed_s_total": round(c["elapsed_total"], 3),
        "elapsed_s_mean": round(statistics.mean(elapsed), 4) if elapsed else None,
        "elapsed_s_median": round(statistics.median(elapsed), 4) if elapsed else None,
        "per_image": per,
    }


def deep_rows(records, samples):
    rows = []
    for sid, rec in records.items():
        s = samples.get(sid)
        if not s:
            continue
        tr = trace_of(rec)
        proj = project_prediction(rec, tr)
        rows.append({
            "sample_id": sid, "sample": s,
            "truth_overall": s.get("truth_overall"),
            "truth_local": s.get("truth_local"),
            "final_status": proj["final_status"],
            "raw_overall": proj["raw_overall"], "raw_local": proj["raw_local"],
            "raw_regions": proj["raw_regions"],
            "valid_overall": proj["valid_overall"], "valid_local": proj["valid_local"],
            "valid_regions": proj["valid_regions"],
            "recorded_overall": proj["recorded_overall"],
            "recorded_local": proj["recorded_local"],
        })
    return rows


def iou_calc(regions, sample):
    md = mask_data(sample)
    if not md:
        return {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
    return regions_iou(regions or [], md)


def candidate_adoption(rows, records):
    out = []
    for row in rows:
        sid = row["sample_id"]
        rec = records.get(sid, {})
        tr = trace_of(rec)
        md = mask_data(row["sample"])
        audit = (tr.get("metadata") or {}).get("candidate_adoption_audit") or {}
        cands = audit.get("candidates") if isinstance(audit, dict) else None
        if not cands:
            continue
        final_local = row["recorded_local"]
        final_overall = row["recorded_overall"]
        for c in cands:
            if not isinstance(c, dict):
                continue
            bbox = c.get("bbox_normalized_1000")
            gt_hit = False
            gt_bbox_iou = None
            gt_mask_iou = None
            if md is not None and isinstance(bbox, list) and len(bbox) == 4:
                ir = regions_iou([{"bbox": bbox}], md)
                gt_hit = bool(ir.get("hit"))
                gt_bbox_iou = ir.get("iou_bbox")
                gt_mask_iou = ir.get("iou_mask")
            per_src = c.get("per_source_strength") or {}
            tr_src = per_src.get("trufor") or {}
            mean = c.get("trufor_region_response")
            rel = c.get("trufor_region_reliability")
            strong = bool(c.get("is_strong_candidate"))
            adopted = bool(c.get("adopted_as_tampered"))
            cited = bool(c.get("cited_in_final_suspicious_regions"))
            ref = bool(c.get("referenced_in_final_text"))
            if adopted and gt_hit:
                cls = "correct_adoption"
            elif adopted and not gt_hit:
                cls = "wrong_adoption"
            elif (not adopted) and gt_hit and strong:
                cls = "strong_hit_rejected"
            elif (not adopted) and gt_hit:
                cls = "nonstrong_hit_rejected"
            else:
                cls = "not_adopted"
            out.append({
                "arm_set": row.get("set"),
                "arm": row.get("arm"),
                "sample_id": sid,
                "dataset": row["sample"].get("dataset"),
                "truth_overall": row.get("truth_overall"),
                "truth_local": row.get("truth_local"),
                "final_overall": final_overall,
                "final_local": final_local,
                "candidate_id": c.get("candidate_id"),
                "sources": "+".join(str(x) for x in (c.get("expert_sources") or [])),
                "bbox": bbox,
                "mean_response": mean,
                "reliability": rel,
                "deep_strong_candidate": strong,
                "response_band": c.get("response_band"),
                "reliability_band": c.get("reliability_band"),
                "high_response_lower_reliability": bool(
                    isinstance(mean, (int, float)) and mean >= 0.75
                    and (not isinstance(rel, (int, float)) or rel < 0.60)),
                "gt_hit_bbox_ge_0.1": gt_hit,
                "gt_bbox_iou": gt_bbox_iou,
                "gt_mask_iou": gt_mask_iou,
                "cited_in_regions": cited,
                "referenced_in_text": ref,
                "adopted_as_tampered": adopted,
                "outcome_class": cls,
                "audit_outcome_class": c.get("outcome_class"),
                "two_local_experts_same_region_support": bool(
                    c.get("two_local_experts_same_region_support")),
            })
    return out


def adoption_summary(rows, adoption):
    by_arm = collections.defaultdict(list)
    for r in adoption:
        by_arm[(r["arm_set"], r["arm"])].append(r)
    out = {}
    for (aset, arm), items in by_arm.items():
        def cnt(pred):
            return sum(1 for x in items if pred(x))
        out.setdefault(aset, {})[arm] = {
            "candidates_delivered": len(items),
            "candidates_on_gt_hit": cnt(lambda x: x["gt_hit_bbox_ge_0.1"]),
            "correct_adoption": cnt(lambda x: x["outcome_class"] == "correct_adoption"),
            "wrong_adoption": cnt(lambda x: x["outcome_class"] == "wrong_adoption"),
            "strong_candidates": cnt(lambda x: x["deep_strong_candidate"]),
            "strong_on_gt": cnt(lambda x: x["deep_strong_candidate"] and x["gt_hit_bbox_ge_0.1"]),
            "strong_on_gt_adopted": cnt(lambda x: x["deep_strong_candidate"] and x["gt_hit_bbox_ge_0.1"] and x["adopted_as_tampered"]),
            "strong_off_gt_adopted": cnt(lambda x: x["deep_strong_candidate"] and not x["gt_hit_bbox_ge_0.1"] and x["adopted_as_tampered"]),
            "strong_on_gt_rejected": cnt(lambda x: x["deep_strong_candidate"] and x["gt_hit_bbox_ge_0.1"] and not x["adopted_as_tampered"]),
            "high_response_lower_rel": cnt(lambda x: x["high_response_lower_reliability"]),
            "high_response_lower_rel_adopted": cnt(lambda x: x["high_response_lower_reliability"] and x["adopted_as_tampered"]),
            "high_response_lower_rel_correct_adopted": cnt(lambda x: x["high_response_lower_reliability"] and x["outcome_class"] == "correct_adoption"),
            "nonstrong_on_gt_adopted": cnt(lambda x: (not x["deep_strong_candidate"]) and x["gt_hit_bbox_ge_0.1"] and x["adopted_as_tampered"]),
            "nonstrong_on_gt_rejected": cnt(lambda x: (not x["deep_strong_candidate"]) and x["gt_hit_bbox_ge_0.1"] and not x["adopted_as_tampered"]),
        }
        a = out[aset][arm]
        def rate(k, d):
            v = a.get(k); den = a.get(d)
            return round(v / den, 4) if isinstance(den, int) and den > 0 else None
        a["candidate_adoption_rate"] = rate("correct_adoption", "candidates_delivered")
        a["strong_on_gt_adoption_rate"] = rate("strong_on_gt_adopted", "strong_on_gt")
        a["strong_off_gt_wrong_adoption_rate"] = rate("strong_off_gt_adopted", "strong_candidates")
        a["high_response_lower_rel_adoption_rate"] = rate("high_response_lower_rel_adopted", "high_response_lower_rel")
        a["high_response_lower_rel_correct_adoption_rate"] = rate("high_response_lower_rel_correct_adopted", "high_response_lower_rel")
        a["nonstrong_on_gt_adoption_rate"] = rate("nonstrong_on_gt_adopted", "candidates_on_gt_hit")
    return out


def classify_pim_roles(rec, trace):
    evs = rec.get("investigation_events") or []
    reqs = [e for e in evs if isinstance(e, dict)
            and e.get("kind") == "expert_request"]
    executed = [e for e in reqs if e.get("request_status", "executed") == "executed"
                and e.get("executed", True) is not False]
    pim = [e for e in executed if str(e.get("tool")) == "pim"]
    roles = []
    for e in pim:
        trig = str(e.get("trigger") or "")
        phase = str(e.get("phase") or "")
        if trig == "last_check_retest":
            roles.append("last_check")
        elif trig == "post_verdict_autonomous":
            roles.append("post_auto")
        elif trig == "proactive_investigation":
            roles.append("proactive_first" if len(executed) == 1 or e is executed[0] else "proactive_after_tool")
        else:
            roles.append(trig or phase or "other")
    if not roles and "pim" in (rec.get("executed_order") or []):
        roles = ["unspecified"]
    return roles


def sample_layers(sample, trace):
    toks = trace.get("evidence_chain") or []
    tf = next((t for t in toks if t.get("call_id") == "trufor"
               or t.get("source") == "trufor_expert"), None)
    pim = next((t for t in toks if t.get("call_id") == "pim"
                or t.get("source") == "pim_expert"), None)
    layers = []
    tf_score = None
    cand_stats = []
    if tf:
        tf_score = tf.get("raw_metric")
        for c in tf.get("candidate_regions") or []:
            if not isinstance(c, dict):
                continue
            data = (c.get("per_source") or {}).get("trufor") or {}
            mean = data.get("mean_response", c.get("mean_response"))
            rel = data.get("reliability", c.get("reliability"))
            if not (isinstance(mean, (int, float)) and isinstance(rel, (int, float))):
                continue
            cand_stats.append({"id": c.get("candidate_id"), "mean": mean, "rel": rel,
                               "strong": mean >= 0.75 and rel >= 0.60})
        if isinstance(tf_score, (int, float)):
            score = float(tf_score)
            high_c = [c for c in cand_stats if c["mean"] >= 0.75]
            high_rel = [c for c in high_c if c["rel"] >= 0.60]
            if score >= 0.8:
                if high_rel:
                    layers.append("trufor_high_region_high_rel")
                elif high_c:
                    layers.append("trufor_high_region_lower_rel")
                else:
                    layers.append("trufor_high_no_strong")
            elif score >= 0.4:
                strong_c = [c for c in cand_stats if c["strong"]]
                if strong_c and len(high_c) <= 1:
                    layers.append("trufor_mid_isolated_strong")
                else:
                    layers.append("trufor_mid_other")
            else:
                if high_c:
                    layers.append("trufor_low_region_strong")
                else:
                    layers.append("trufor_low_region_weak")
    else:
        layers.append("no_trufor_measurement")
    # cross-expert spatial flags
    if tf and pim:
        rels = [r for r in (tf.get("candidate_spatial_relations") or []) if isinstance(r, dict)]
        if any(r.get("spatial_relation") != "disjoint" for r in rels):
            layers.append("dual_same_region_support")
        elif rels:
            layers.append("dual_disjoint_or_no_overlap")
    return layers, tf_score, cand_stats, bool(pim)


def deep_metrics_with_extra(rows, records, arm_label, aset):
    dm = dual_metrics(rows, iou_calculator=iou_calc)
    valid = dm["system_formally_valid"]
    raw = dm["raw_model_verdict"]
    # layers/cost/pim contribution per sample
    layers = collections.defaultdict(list)
    for row in rows:
        sid = row["sample_id"]
        rec = records.get(sid, {})
        tr = trace_of(rec)
        ls, tf_score, cs, pim_measured = sample_layers(row["sample"], tr)
        row["layers"] = ls
        row["trufor_image_score"] = tf_score
        row["trufor_candidates"] = cs
        row["pim_measured_trace"] = pim_measured
        md = mask_data(row["sample"])
        iou = iou_calc(row["valid_regions"], row["sample"])
        row["iou_bbox"] = iou.get("iou_bbox")
        row["iou_mask"] = iou.get("iou_mask")
        row["loc_hit"] = bool(iou.get("hit"))
        row["local_correct"] = (row["valid_local"] == row["truth_local"])
        row["overall_correct"] = (row["valid_overall"] == row["truth_overall"])
        for l in ls:
            layers[l].append(row)
    layer_summary = {}
    for l, items in sorted(layers.items()):
        un = sum(1 for r in items if r["truth_local"] != "Tampered")
        ed = len(items) - un
        layer_summary[l] = {
            "sample_ids": [r["sample_id"] for r in items],
            "n": len(items), "edited_n": ed, "unedited_n": un,
            "overall_correct": sum(r["overall_correct"] for r in items),
            "local_correct": sum(r["local_correct"] for r in items),
            "correct_adoption": sum(
                1 for r in items
                if r["truth_local"] == "Tampered" and r["valid_local"] == "Tampered"
                and r["loc_hit"]),
            "wrong_adoption": sum(
                1 for r in items
                if r["valid_local"] == "Tampered"
                and not (r["truth_local"] == "Tampered" and r["loc_hit"])),
            "correct_exclusion": sum(
                1 for r in items
                if r["truth_local"] != "Tampered" and r["valid_local"] == "Not tampered"),
            "wrong_rejection": sum(
                1 for r in items
                if r["truth_local"] == "Tampered" and r["valid_local"] == "Not tampered"),
            "abstain": sum(1 for r in items if r["valid_local"] == "Uncertain"),
            "pim_autonomous_review": sum(
                1 for r in items
                if any(role in ("proactive_first", "proactive_after_tool", "post_auto")
                       for role in classify_pim_roles(records.get(r["sample_id"], {}),
                                                      trace_of(records.get(r["sample_id"], {}))))),
        }
    # cost
    recs = [records[r["sample_id"]] for r in rows if r["sample_id"] in records]
    def vals(k):
        return [x.get(k) for x in recs if isinstance(x.get(k), (int, float))]
    elapsed = vals("elapsed_s")
    cost = {
        "n": len(recs),
        "expert_calls_total": sum(int(x.get("expert_calls") or 0) for x in recs),
        "expert_calls_mean": round(statistics.mean(vals("expert_calls")), 4) if vals("expert_calls") else None,
        "model_turns_total": sum(int(x.get("model_turns") or 0) for x in recs),
        "model_turns_mean": round(statistics.mean(vals("model_turns")), 4) if vals("model_turns") else None,
        "model_call_attempts_total": sum(int(x.get("model_call_attempts") or 0) for x in recs),
        "format_retries_total": sum(int(x.get("format_retries") or 0) for x in recs),
        "truncated_calls_total": sum(int(x.get("truncated_calls") or 0) for x in recs),
        "input_tokens_total": sum(int(x.get("input_tokens") or 0) for x in recs),
        "generated_tokens_total": sum(int(x.get("generated_tokens") or 0) for x in recs),
        "synthesis_input_tokens_total": sum(int(x.get("synthesis_input_tokens") or 0) for x in recs),
        "synthesis_generated_tokens_total": sum(int(x.get("synthesis_generated_tokens") or 0) for x in recs),
        "elapsed_s_total": round(sum(elapsed), 3) if elapsed else None,
        "elapsed_s_mean": round(statistics.mean(elapsed), 4) if elapsed else None,
        "elapsed_s_median": round(statistics.median(elapsed), 4) if elapsed else None,
        "synthesis_completed": sum(1 for x in recs if x.get("synthesis_status") == "completed"),
        "synthesis_status_counts": dict(collections.Counter(str(x.get("synthesis_status")) for x in recs)),
        "verdict_status_counts": dict(collections.Counter(str(x.get("verdict_status")) for x in recs)),
        "pim_called_n": sum(1 for x in recs if x.get("pim_called") or "pim" in (x.get("executed_order") or [])),
    }
    # dataset breakdown (valid)
    by_dataset = {}
    for row in rows:
        ds = str(row["sample"].get("dataset") or "unknown")
        d = by_dataset.setdefault(ds, {"n": 0, "edited_n": 0, "overall_correct": 0,
                                       "local_correct": 0, "local_tp": 0, "local_fp": 0,
                                       "local_fn": 0, "loc_hit": 0})
        d["n"] += 1
        ed = row["truth_local"] == "Tampered"
        if ed: d["edited_n"] += 1
        d["overall_correct"] += int(row["overall_correct"])
        d["local_correct"] += int(row["local_correct"])
        if ed and row["valid_local"] == "Tampered": d["local_tp"] += 1
        if ed and row["valid_local"] != "Tampered": d["local_fn"] += 1
        if (not ed) and row["valid_local"] == "Tampered": d["local_fp"] += 1
        if ed and row["loc_hit"]: d["loc_hit"] += 1
    synth_lengths = [len(str(x.get("synthesis") or "")) for x in recs]
    synth_quality = {
        "synthesis_completed_n": sum(1 for x in recs if x.get("synthesis_status") == "completed"),
        "synthesis_nonempty_n": sum(1 for n in synth_lengths if n > 0),
        "synthesis_chars_mean": round(statistics.mean(synth_lengths), 1) if synth_lengths else None,
        "failed_or_missing_n": sum(1 for x in recs if x.get("synthesis_status") != "completed"),
    }
    return {"dual_metrics": dm, "raw": raw, "valid": valid,
            "layers": layer_summary, "cost": cost, "by_dataset": by_dataset,
            "synthesis_quality": synth_quality}


def pim_contribution_rows(rec0, rec1, samples, set_name=""):
    rows = []
    for sid in sorted(set(rec0) | set(rec1)):
        s = samples.get(sid, {})
        r0, r1 = rec0.get(sid, {}), rec1.get(sid, {})
        if not r0 and not r1:
            continue
        roles0 = classify_pim_roles(r0, trace_of(r0))
        roles1 = classify_pim_roles(r1, trace_of(r1))
        c0 = bool(r0.get("pim_called") or "pim" in (r0.get("executed_order") or []))
        c1 = bool(r1.get("pim_called") or "pim" in (r1.get("executed_order") or []))
        changed = (r0.get("verdict") != r1.get("verdict")
                   or r0.get("local_manipulation") != r1.get("local_manipulation"))
        # PIM own candidate/response presence in token (actual call only)
        def pim_info(rec):
            tr = trace_of(rec)
            tok = next((t for t in (tr.get("evidence_chain") or [])
                        if t.get("call_id") == "pim" or t.get("source") == "pim_expert"), None)
            if not tok:
                return {"pim_has_own_response": False, "pim_same_region": False,
                        "pim_response": None, "pim_hit_gt": False}
            md = mask_data(s)
            hit = False
            best = None
            for c in tok.get("candidate_regions") or []:
                if not isinstance(c, dict) or "pim" not in (c.get("sources") or []):
                    continue
                mean = ((c.get("per_source") or {}).get("pim") or {}).get("mean_response", c.get("mean_response"))
                if isinstance(mean, (int, float)):
                    best = max(best or 0, float(mean))
                if md and c.get("bbox_normalized_1000"):
                    ir = regions_iou([{"bbox": c.get("bbox_normalized_1000")}], md)
                    if ir.get("hit"):
                        hit = True
            rels = [r for r in (tok.get("candidate_spatial_relations") or []) if isinstance(r, dict)]
            same = any(r.get("spatial_relation") != "disjoint" for r in rels)
            return {"pim_has_own_response": bool(best is not None),
                    "pim_same_region": same, "pim_response": best,
                    "pim_hit_gt": hit}
        i0, i1 = pim_info(r0), pim_info(r1)
        rows.append({
            "set": set_name,
            "sample_id": sid, "dataset": s.get("dataset"),
            "truth_overall": s.get("truth_overall"),
            "truth_local": s.get("truth_local"),
            "pim_called_B0": c0, "pim_called_B1": c1,
            "pim_roles_B0": "+".join(roles0), "pim_roles_B1": "+".join(roles1),
            "call_change": ("added" if c1 and not c0 else
                            "removed" if c0 and not c1 else "same"),
            "pim_has_own_response_B0": i0["pim_has_own_response"],
            "pim_has_own_response_B1": i1["pim_has_own_response"],
            "pim_same_region_B0": i0["pim_same_region"],
            "pim_same_region_B1": i1["pim_same_region"],
            "pim_response_B0": i0["pim_response"],
            "pim_response_B1": i1["pim_response"],
            "pim_hit_gt_B0": i0["pim_hit_gt"], "pim_hit_gt_B1": i1["pim_hit_gt"],
            "verdict_B0": r0.get("verdict"), "verdict_B1": r1.get("verdict"),
            "local_B0": r0.get("local_manipulation"), "local_B1": r1.get("local_manipulation"),
            "overall_changed": r0.get("verdict") != r1.get("verdict"),
            "local_changed": r0.get("local_manipulation") != r1.get("local_manipulation"),
            "outcome_correct_B0": (r0.get("verdict") == s.get("truth_overall")
                                   and r0.get("local_manipulation") == s.get("truth_local")),
            "outcome_correct_B1": (r1.get("verdict") == s.get("truth_overall")
                                   and r1.get("local_manipulation") == s.get("truth_local")),
        })
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=BASE / "analysis")
    args = ap.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    orig, cross = build_samples()
    samples16 = {**orig}
    samples_cross = {**cross}
    fast_arms = {"A0": load_records(BASE / "fast/A0"),
                 "A1": load_records(BASE / "fast/A1")}
    deep_arms = {"B0": load_records(BASE / "deep/B0"),
                 "B1": load_records(BASE / "deep/B1")}
    cross_arms = {"B0": load_records(BASE / "cross_domain_cases/B0"),
                  "B1": load_records(BASE / "cross_domain_cases/B1")}
    cross_fast_arms = {"A0": load_records(BASE / "cross_domain_cases/fast_A0"),
                       "A1": load_records(BASE / "cross_domain_cases/fast_A1")}
    summary = {"schema": "trufor_evidence_adoption_14197_analysis/1",
               "fast_16": {}, "deep_16": {}, "cross_deep": {},
               "adoption": {}, "pim": {}, "cross_fast": {}}

    # fast
    for arm, recs in fast_arms.items():
        summary["fast_16"][arm] = fast_metrics(recs, samples16)
    for arm, recs in cross_fast_arms.items():
        if recs:
            summary["cross_fast"][arm] = fast_metrics(recs, samples_cross)
    # deep
    adoption_all = []
    for arm, recs in deep_arms.items():
        rows = deep_rows(recs, samples16)
        for r in rows:
            r["set"] = "orig16"; r["arm"] = arm
        extra = deep_metrics_with_extra(rows, recs, arm, "orig16")
        summary["deep_16"][arm] = {**extra, "per_image": rows}
        adoption_all.extend(candidate_adoption(rows, recs))
    # cross deep
    for arm, recs in cross_arms.items():
        rows = deep_rows(recs, samples_cross)
        for r in rows:
            r["set"] = "cross12"; r["arm"] = arm
        extra = deep_metrics_with_extra(rows, recs, arm, "cross12")
        summary["cross_deep"][arm] = {**extra, "per_image": rows}
        adoption_all.extend(candidate_adoption(rows, recs))
    summary["adoption"] = adoption_summary(
        [r for r in summary["deep_16"]["B0"].get("per_image", [])] +
        [r for r in summary["deep_16"]["B1"].get("per_image", [])] +
        [r for r in summary["cross_deep"]["B0"].get("per_image", [])] +
        [r for r in summary["cross_deep"]["B1"].get("per_image", [])],
        adoption_all)
    # PIM contribution
    pim16 = pim_contribution_rows(deep_arms["B0"], deep_arms["B1"], samples16, "orig16")
    pimcross = pim_contribution_rows(cross_arms["B0"], cross_arms["B1"], samples_cross, "cross12")
    summary["pim"] = {
        "orig16": {"n": len(pim16),
                   "calls_B0": sum(r["pim_called_B0"] for r in pim16),
                   "calls_B1": sum(r["pim_called_B1"] for r in pim16),
                   "call_changes": dict(collections.Counter(r["call_change"] for r in pim16)),
                   "rows": pim16},
        "cross12": {"n": len(pimcross),
                    "calls_B0": sum(r["pim_called_B0"] for r in pimcross),
                    "calls_B1": sum(r["pim_called_B1"] for r in pimcross),
                    "call_changes": dict(collections.Counter(r["call_change"] for r in pimcross)),
                    "rows": pimcross},
    }
    # per-image CSV (deep + fast)
    per_rows = []
    for arm, recs in fast_arms.items():
        for p in summary["fast_16"][arm]["per_image"]:
            per_rows.append({
                "set": "orig16", "mode": "fast", "arm": arm,
                "sample_id": p["sample_id"], "dataset": None,
                "truth_overall": p["truth"],
                "overall": p["verdict"], "local": "",
                "overall_correct": p["overall_correct"],
                "local_correct": "", "loc_hit": "", "bbox_iou": "", "mask_iou": "",
                "expert_calls": p["expert_calls"], "order": "+".join(p["order"]),
                "turns": p["turns"], "format_retries": p["format_retries"],
                "elapsed_s": p["elapsed_s"], "pim_trigger": "pim_called" if p["pim_called"] else "",
                "report": p["report"],
            })
    for arm, recs in cross_fast_arms.items():
        if arm not in summary["cross_fast"]:
            continue
        for p in summary["cross_fast"][arm]["per_image"]:
            per_rows.append({
                "set": "cross12", "mode": "fast", "arm": arm,
                "sample_id": p["sample_id"], "dataset": None,
                "truth_overall": p["truth"],
                "overall": p["verdict"], "local": "",
                "overall_correct": p["overall_correct"],
                "local_correct": "", "loc_hit": "", "bbox_iou": "", "mask_iou": "",
                "expert_calls": p["expert_calls"], "order": "+".join(p["order"]),
                "turns": p["turns"], "format_retries": p["format_retries"],
                "elapsed_s": p["elapsed_s"], "pim_trigger": "pim_called" if p["pim_called"] else "",
                "report": p["report"],
            })
    for aset, arms in (("orig16", deep_arms), ("cross12", cross_arms)):
        for arm, recs in arms.items():
            if not recs:
                continue
            rows = (summary["deep_16"] if aset == "orig16" else summary["cross_deep"])[arm]["per_image"]
            for p in rows:
                rec = recs.get(p["sample_id"], {})
                per_rows.append({
                    "set": aset, "mode": "deep", "arm": arm,
                    "sample_id": p["sample_id"],
                    "dataset": p["sample"].get("dataset"),
                    "truth_overall": p["truth_overall"],
                    "overall": p["recorded_overall"], "local": p["recorded_local"],
                    "overall_correct": p["overall_correct"],
                    "local_correct": p["local_correct"],
                    "loc_hit": p["loc_hit"],
                    "bbox_iou": p["iou_bbox"], "mask_iou": p["iou_mask"],
                    "expert_calls": rec.get("expert_calls"),
                    "order": "+".join(rec.get("executed_order") or []),
                    "turns": rec.get("model_turns"),
                    "format_retries": rec.get("format_retries"),
                    "elapsed_s": rec.get("elapsed_s"),
                    "pim_trigger": "+".join(classify_pim_roles(rec, trace_of(rec))),
                    "layers": "|".join(p.get("layers") or []),
                    "report": rec.get("report") or "",
                    "synthesis": rec.get("synthesis") or "",
                })
    def write_csv(path, rows, fields=None):
        if not rows:
            path.write_text("")
            return
        if fields is None:
            fields = list(rows[0])
        with path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader(); w.writerows(rows)
    write_csv(out / "per_image.csv", per_rows)
    write_csv(out / "evidence_adoption.csv", adoption_all)
    write_csv(out / "pim_contribution.csv", pim16 + pimcross)
    # cost comparison csv
    cost_rows = []
    for aset, arms in (("orig16_fast", fast_arms),):
        for arm, recs in arms.items():
            m = summary["fast_16"][arm]
            cost_rows.append({"set": aset, "arm": arm, "n": m["n"],
                              "expert_calls_mean": m["calls_mean"],
                              "expert_calls_total": m["calls_total"],
                              "model_turns_mean": round(sum(p["turns"] for p in m["per_image"]) / m["n"], 4),
                              "format_retries": m["format_retries"],
                              "truncated": m["truncated"],
                              "system_failure": m["system_failure"],
                              "input_tokens_total": m["input_tokens_total"],
                              "generated_tokens_total": m["generated_tokens_total"],
                              "elapsed_s_total": m["elapsed_s_total"],
                              "elapsed_s_mean": m["elapsed_s_mean"]})
    for arm in ("A0", "A1"):
        if arm in summary["cross_fast"]:
            m = summary["cross_fast"][arm]
            cost_rows.append({"set": "cross12_fast", "arm": arm, "n": m["n"],
                              "expert_calls_mean": m["calls_mean"],
                              "expert_calls_total": m["calls_total"],
                              "model_turns_mean": round(sum(p["turns"] for p in m["per_image"]) / m["n"], 4),
                              "format_retries": m["format_retries"],
                              "truncated": m["truncated"],
                              "system_failure": m["system_failure"],
                              "input_tokens_total": m["input_tokens_total"],
                              "generated_tokens_total": m["generated_tokens_total"],
                              "elapsed_s_total": m["elapsed_s_total"],
                              "elapsed_s_mean": m["elapsed_s_mean"]})
    for aset, key, arms in (("orig16_deep", "deep_16", deep_arms),
                            ("cross12_deep", "cross_deep", cross_arms)):
        for arm, recs in arms.items():
            if not recs:
                continue
            c = summary[key][arm]["cost"]
            v = summary[key][arm]["valid"]
            cost_rows.append({"set": aset, "arm": arm, "n": c["n"],
                              "expert_calls_mean": c["expert_calls_mean"],
                              "expert_calls_total": c["expert_calls_total"],
                              "model_turns_mean": c["model_turns_mean"],
                              "format_retries": c["format_retries_total"],
                              "truncated": c["truncated_calls_total"],
                              "system_failure": v["overall_system_failure"],
                              "input_tokens_total": c["input_tokens_total"],
                              "generated_tokens_total": c["generated_tokens_total"],
                              "synthesis_completed": c["synthesis_completed"],
                              "elapsed_s_total": c["elapsed_s_total"],
                              "elapsed_s_mean": c["elapsed_s_mean"]})
    write_csv(out / "cost_comparison.csv", cost_rows)
    # stratified summary CSV
    strat_rows = []
    for aset, key in (("orig16", "deep_16"), ("cross12", "cross_deep")):
        for arm in ("B0", "B1"):
            if arm not in summary[key]:
                continue
            for layer, vals in (summary[key][arm].get("layers") or {}).items():
                strat_rows.append({"set": aset, "arm": arm, "layer": layer, **vals})
    write_csv(out / "stratified_summary.csv", strat_rows)
    # changed cases markdown (key originals preserved for every changed case)
    def case_brief(set_name, arm, recs, samples):
        lines = []
        for sid, rec in recs.items():
            s = samples.get(sid, {})
            tr = trace_of(rec)
            toks = tr.get("evidence_chain") or []
            tf = next((t for t in toks if t.get("call_id") == "trufor" or t.get("source") == "trufor_expert"), None)
            cands = []
            if tf:
                for c in tf.get("candidate_regions") or []:
                    d = (c.get("per_source") or {}).get("trufor") or {}
                    cands.append(f"{c.get('candidate_id')}: bbox={c.get('bbox_normalized_1000')} mean={d.get('mean_response', c.get('mean_response'))} rel={d.get('reliability', c.get('reliability'))}")
            pim_lines = []
            for m in tr.get("conversations") or []:
                if isinstance(m, dict) and m.get("from") in ("gpt", "assistant"):
                    v = str(m.get("value") or "")
                    if "pim" in v.lower() or "PIM" in v:
                        for seg in re.split(r"(?<=[。\n])", v):
                            if "pim" in seg.lower():
                                pim_lines.append(seg.strip()[:260])
            lines.append({
                "sample_id": sid, "dataset": s.get("dataset"),
                "truth": f"{s.get('truth_overall')}/{s.get('truth_local')}",
                "verdict": f"{rec.get('verdict')}/{rec.get('local_manipulation')}",
                "order": " -> ".join(rec.get("executed_order") or []),
                "trufor_score": rec.get("trufor_score"),
                "trufor_candidates": cands,
                "report": rec.get("report") or "",
                "reasoning_excerpt": (rec.get("reasoning") or "")[:1800],
                "synthesis": rec.get("synthesis") or "",
                "pim_sentences": pim_lines[:6],
                "synthesis_status": rec.get("synthesis_status"),
                "verdict_status": rec.get("verdict_status"),
                "last_check": [{"kind": c.get("kind"), "after_check": c.get("after_check"), "issues": c.get("issues")}
                               for c in (rec.get("last_check_checks") or [])],
            })
        return lines
    changed = []
    for set_name, arms, samples in (("orig16", deep_arms, samples16), ("cross12", cross_arms, samples_cross)):
        if "B0" not in arms or "B1" not in arms:
            continue
        b0, b1 = arms["B0"], arms["B1"]
        changed.append(f"\n## {set_name} 深判 B0 → B1\n")
        for sid in sorted(set(b0) | set(b1)):
            if sid not in b0 or sid not in b1:
                continue
            r0, r1 = b0[sid], b1[sid]
            s = samples.get(sid, {})
            changed_flag = (r0.get("verdict") != r1.get("verdict")
                            or r0.get("local_manipulation") != r1.get("local_manipulation"))
            # include changed plus every case with strong/high-evidence rejection or PIM change
            info1 = case_brief(set_name, "B1", {sid: r1}, samples)[0]
            if not changed_flag:
                continue
            changed.append(f"### {sid} ({s.get('dataset')}; GT {s.get('truth_overall')}/{s.get('truth_local')})\n")
            changed.append(f"- B0: **{r0.get('verdict')}/{r0.get('local_manipulation')}** order={r0.get('executed_order')} report={r0.get('report')}\n")
            changed.append(f"- B1: **{r1.get('verdict')}/{r1.get('local_manipulation')}** order={r1.get('executed_order')} report={r1.get('report')}\n")
            changed.append(f"- TruFor 图级分: {info1.get('trufor_score')}; 候选: {'; '.join(info1.get('trufor_candidates') or []) or '无'}\n")
            changed.append(f"- B1 reasoning 摘录: {info1.get('reasoning_excerpt','')[:1200].replace(chr(10),' ')}\n")
            changed.append(f"- B1 synthesis: {info1.get('synthesis','')[:800].replace(chr(10),' ')}\n")
            if info1.get("pim_sentences"):
                changed.append(f"- B1 PIM 决策语句: {' | '.join(info1['pim_sentences'])}\n")
    changed.append("\n## orig16 快判 A0 → A1\n")
    for sid in sorted(set(fast_arms["A0"]) | set(fast_arms["A1"])):
        r0, r1 = fast_arms["A0"].get(sid, {}), fast_arms["A1"].get(sid, {})
        if not r0 or not r1:
            continue
        if r0.get("verdict") != r1.get("verdict"):
            changed.append(f"- {sid}: A0={r0.get('verdict')} → A1={r1.get('verdict')} | A0 report={r0.get('report')} | A1 report={r1.get('report')}\n")
    (out / "changed_cases.md").write_text("# §14.197 结论变化样本与关键原文\n" + "".join(changed), encoding="utf-8")
    # summary (without giant per_image duplicate? keep per_image but compact)
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({
        "fast_16": {a: {k: v for k, v in summary["fast_16"][a].items() if k != "per_image"}
                    for a in summary["fast_16"]},
        "deep_16_valid": {a: summary["deep_16"][a]["valid"] for a in summary["deep_16"]},
        "cross_deep_valid": {a: summary["cross_deep"][a]["valid"] for a in summary["cross_deep"]},
        "cross_fast": {a: {k: v for k, v in summary["cross_fast"][a].items() if k != "per_image"}
                       for a in summary["cross_fast"]},
        "adoption": summary["adoption"],
        "pim_calls": {k: {"calls_B0": v["calls_B0"], "calls_B1": v["calls_B1"], "changes": v["call_changes"]}
                      for k, v in summary["pim"].items()},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
