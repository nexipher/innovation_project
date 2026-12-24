#!/usr/bin/env python3
"""§14.194 active investigation + PIM counterfactual analysis (60 and 80)."""
from __future__ import annotations

import csv
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import review_14194_common as C  # noqa: E402


def _trace(rec):
    return C.trace_for(rec)


def _first_state_text(trace):
    for m in C.parse_messages(trace):
        if m["role"] == "user" and m["text"].startswith("[System: 本会话状态"):
            return m["text"]
    return ""


def _last_check_kinds(rec, trace):
    checks = rec.get("last_check_checks")
    if not checks:
        checks = ((trace.get("final_verdict") or {}).get("last_check_checks") or [])
    return [c.get("kind") for c in checks if isinstance(c, dict)]


def _first_verdict_and_tools(trace, rec):
    calls = C.parse_calls(trace)
    tools_before = []
    fv_idx = None
    for i, c in enumerate(calls):
        out = c.get("raw_output") or c.get("effective_output") or ""
        acts = C.assistant_action(out)
        for a in acts:
            if a.startswith("call_"):
                tools_before.append(a.replace("call_", ""))
        if "verdict" in acts:
            fv_idx = i
            break
    fva = rec.get("first_verdict_attempt") or {}
    return tools_before, fva


def analyze_60():
    a0, a1 = C.load_60_records()
    truth60 = {s["sample_id"]: s for s in json.load(open(
        C.ORIG60 / "manifests/samples_60_original.json"))["samples"]}
    rows = []
    state_contradiction_A0 = 0
    state_unmeasured_A1 = 0
    call1_same = 0
    state_diff = 0
    for sid in a0:
        r0, r1 = a0[sid], a1[sid]
        t0, t1 = _trace(r0), _trace(r1)
        calls0, calls1 = C.parse_calls(t0), C.parse_calls(t1)
        if calls0 and calls1 and calls0[0].get("prompt_text") == calls1[0].get("prompt_text"):
            call1_same += 1
        st0, st1 = _first_state_text(t0), _first_state_text(t1)
        if st0 != st1:
            state_diff += 1
        # old contradiction: local unmeasured yet note says "已有一份局部证据"
        if "已有一份局部证据" in st0 and "trufor：尚未测量" in st0:
            state_contradiction_A0 += 1
        local_part = st1.split("局部编辑与定位（local_manipulation）", 1)[-1] if "局部编辑与定位（local_manipulation）" in st1 else ""
        if "状态：Unmeasured" in local_part.split("尚可调用", 1)[0]:
            state_unmeasured_A1 += 1
        tb0, fva0 = _first_verdict_and_tools(t0, r0)
        tb1, fva1 = _first_verdict_and_tools(t1, r1)
        local_before0 = any(x in ("trufor", "pim") for x in tb0)
        local_before1 = any(x in ("trufor", "pim") for x in tb1)
        # official event triggers
        def triggers(rec):
            ev = rec.get("investigation_events") or []
            req = [e for e in ev if e.get("kind") == "expert_request" and e.get("request_status", "executed") == "executed"]
            return [(e.get("trigger"), e.get("tool")) for e in req]
        tr0, tr1 = triggers(r0), triggers(r1)
        rows.append({
            "sample_id": sid,
            "dataset": truth60[sid].get("dataset"),
            "truth_overall": truth60[sid].get("label"),
            "truth_local": truth60[sid].get("local_manipulation"),
            "A0_verdict": r0.get("verdict"), "A0_local": r0.get("local_manipulation"),
            "A1_verdict": r1.get("verdict"), "A1_local": r1.get("local_manipulation"),
            "A0_first_tool": r0.get("first_tool"), "A1_first_tool": r1.get("first_tool"),
            "A0_order": ">".join(r0.get("executed_order") or []),
            "A1_order": ">".join(r1.get("executed_order") or []),
            "A0_local_before_first_verdict": local_before0,
            "A1_local_before_first_verdict": local_before1,
            "A0_first_verdict_local": fva0.get("local_manipulation"),
            "A1_first_verdict_local": fva1.get("local_manipulation"),
            "A0_triggers": tr0, "A1_triggers": tr1,
            "A0_last_check_kinds": _last_check_kinds(r0, t0),
            "A1_last_check_kinds": _last_check_kinds(r1, t1),
            "A0_first_state": st0, "A1_first_state": st1,
            "state_changed": st0 != st1,
            "A0_state_contradiction": ("已有一份局部证据" in st0 and "trufor：尚未测量" in st0),
            "A1_state_explicit_unmeasured": ("状态：Unmeasured" in st1),
            "call1_prompt_identical": bool(calls0 and calls1 and calls0[0].get("prompt_text") == calls1[0].get("prompt_text")),
            "call1_output_identical": bool(calls0 and calls1 and (calls0[0].get("raw_output") or calls0[0].get("effective_output")) == (calls1[0].get("raw_output") or calls1[0].get("effective_output"))),
        })
    # official aggregate metrics from events
    metrics = {}
    for arm, recs in (("A0", a0), ("A1", a1)):
        req = []
        for rec in recs.values():
            for e in rec.get("investigation_events") or []:
                if e.get("kind") == "expert_request" and e.get("request_status", "executed") == "executed":
                    req.append((e.get("trigger"), e.get("tool")))
        lc = Counter(k for r in recs.values() for k in _last_check_kinds(r, _trace(r)))
        metrics[arm] = {
            "trigger_counts": {f"{t}/{tl}": n for (t, tl), n in Counter(req).items()},
            "proactive_calls": sum(1 for t, _ in req if t == "proactive_investigation"),
            "retest_calls": sum(1 for t, _ in req if t == "last_check_retest"),
            "pim_calls": sum(1 for _, tl in req if tl == "pim"),
            "last_check_checks_total": sum(lc.values()),
            "last_check_kinds": dict(lc),
            "first_tools": dict(Counter(r.get("first_tool") for r in recs.values())),
        }
    # retest sample groups
    retest_groups = {}
    for arm, recs in (("A0", a0), ("A1", a1)):
        early = set(); local = set(); ret = set(); ret_early = set(); ret_local = set()
        for sid, rec in recs.items():
            tr = _trace(rec)
            tb, _ = _first_verdict_and_tools(tr, rec)
            lb = any(x in ("trufor", "pim") for x in tb)
            (local if lb else early).add(sid)
            ev = rec.get("investigation_events") or []
            if any(e.get("trigger") == "last_check_retest" for e in ev):
                ret.add(sid)
                (ret_local if lb else ret_early).add(sid)
        retest_groups[arm] = {
            "early_verdict_samples": len(early), "local_before_samples": len(local),
            "retest_samples": len(ret), "retest_early": len(ret_early),
            "retest_local_before": len(ret_local),
            "early_retest_rate": round(len(ret_early) / len(early), 4) if early else None,
        }
    # proactive-changed samples + one concrete example from state/prompt
    gained = [r for r in rows if r["A1_local_before_first_verdict"] and not r["A0_local_before_first_verdict"]]
    lost = [r for r in rows if r["A0_local_before_first_verdict"] and not r["A1_local_before_first_verdict"]]
    # collect compact state extracts for a few examples
    examples = {}
    for sid in [r["sample_id"] for r in gained[:6]]:
        r = next(x for x in rows if x["sample_id"] == sid)
        examples[sid] = {
            "A0_order": r["A0_order"], "A1_order": r["A1_order"],
            "A0_first_verdict_local": r["A0_first_verdict_local"],
            "A1_first_verdict_local": r["A1_first_verdict_local"],
            "A0_first_state_excerpt": r["A0_first_state"][-450:],
            "A1_first_state_excerpt": r["A1_first_state"][-520:],
            "A0_report": a0[sid].get("report"),
            "A1_report": a1[sid].get("report"),
        }
    out = {
        "schema": "behavior_cause_14194/1",
        "aggregate": metrics,
        "retest_groups": retest_groups,
        "state_note_comparison": {
            "call1_prompt_identical_60": call1_same,
            "call1_output_identical_60": sum(1 for r in rows if r["call1_output_identical"]),
            "first_state_text_diff_60": state_diff,
            "A0_first_state_has_unmeasured_but_claims_local_evidence": state_contradiction_A0,
            "A1_first_state_has_explicit_Unmeasured": state_unmeasured_A1,
        },
        "proactive_gained_n": len(gained), "proactive_lost_n": len(lost),
        "proactive_gained": [r["sample_id"] for r in gained],
        "proactive_lost": [r["sample_id"] for r in lost],
        "examples": examples,
        "per_sample": rows,
    }
    return out


def pim_counterfactual_60():
    a0, a1 = C.load_60_records()
    truth60 = {s["sample_id"]: s for s in json.load(open(
        C.ORIG60 / "manifests/samples_60_original.json"))["samples"]}
    pim_csv = {r["sample_id"]: r for r in csv.DictReader(open(
        ROOT / "sft_data/investigation_audit_14170_20261222/D1_60/pim_contribution.csv",
        encoding="utf-8-sig"))}
    rows = []
    for sid, r in a1.items():
        t = truth60[sid]
        tr = _trace(r)
        # actual PIM triggers
        pim_triggers = [e.get("trigger") for e in r.get("investigation_events") or []
                        if e.get("kind") == "expert_request" and str(e.get("tool")) == "pim"
                        and e.get("request_status", "executed") == "executed"]
        # TruFor candidates
        trtok = next((tok for tok in tr.get("evidence_chain") or [] if tok.get("source") == "trufor_expert"), None)
        cands = (trtok or {}).get("candidate_regions") or []
        strong = [c for c in cands if (c.get("mean_response") or 0) >= .75 and (c.get("reliability") or 0) >= .60]
        sample = {"path": t["path"], "mask_path": t.get("mask_path")}
        hits = []
        for c in cands:
            bs = C.bbox_stats(c.get("bbox_normalized_1000"), sample) if t.get("mask_path") else {}
            if bs.get("hit_iou_bbox_ge_0.1"):
                hits.append(c.get("candidate_id"))
        top = max(cands, key=lambda c: c.get("mean_response") or 0) if cands else {}
        cache = pim_csv[sid]
        local_ok = ((r.get("local_manipulation") == "Not tampered" and t.get("local_manipulation") == "Not tampered") or
                    (r.get("local_manipulation") == "Tampered" and t.get("local_manipulation") == "Tampered"))
        rows.append({
            "sample_id": sid, "dataset": t["dataset"],
            "truth_overall": t.get("label"), "truth_local": t.get("local_manipulation"),
            "A1_verdict": r.get("verdict"), "A1_local": r.get("local_manipulation"),
            "A1_local_correct": local_ok,
            "A1_order": ">".join(r.get("executed_order") or []),
            "pim_called_A1": bool(r.get("pim_called")), "pim_triggers_A1": pim_triggers,
            "trufor_graph": r.get("trufor_score"),
            "trufor_candidate_count": len(cands),
            "trufor_top_response": top.get("mean_response"),
            "trufor_top_reliability": top.get("reliability"),
            "trufor_strong_n": len(strong),
            "trufor_hits_gt": bool(hits), "trufor_hit_ids": hits,
            "pim_cache_potential": cache.get("cache_pim_potential_value"),
            "pim_cache_high_fraction": cache.get("cache_pim_high_fraction"),
            "pim_cache_peak": cache.get("cache_pim_peak"),
            "pim_cache_hits_gt": cache.get("cache_pim_hits_true_mask"),
            "pim_cache_high_in_mask": cache.get("cache_pim_high_in_mask_fraction"),
            "A0_local": a0[sid].get("local_manipulation"),
            "A0_pim_called": bool(a0[sid].get("pim_called")),
        })
    # derive classes
    for row in rows:
        pim_called = row["pim_called_A1"]
        strong = row["trufor_strong_n"] > 0
        cache_hit = str(row["pim_cache_hits_gt"]).lower() == "true"
        if strong and not pim_called:
            row["pim_value_class"] = "trufor_already_sufficient_stop_without_pim"
        elif pim_called:
            row["pim_value_class"] = "pim_actually_called"
        elif not row["A1_local_correct"] and cache_hit:
            row["pim_value_class"] = "clear_pim_review_value_not_called"
        elif not row["A1_local_correct"] and not cache_hit:
            row["pim_value_class"] = "pim_cache_not_on_gt_unlikely_solve_alone"
        else:
            row["pim_value_class"] = "no_obvious_pim_value"
    counts = Counter(r["pim_value_class"] for r in rows)
    out = {"schema": "pim_counterfactual_60_14194/1", "counts": dict(counts), "rows": rows}
    return out


def pim_counterfactual_80():
    b0 = C.load_arm80("B0_main"); b1 = C.load_arm80("B1_A1Fix")
    truth = C.load_truth()
    attr = list(csv.DictReader(open(C.EXP / "cross_domain80/analysis/attribution_B1_A1Fix.csv", encoding="utf-8")))
    attr_by = {r["sample_id"]: r for r in attr}
    rows = []
    for sid, r in b1.items():
        t = truth[sid]
        if not t.get("score_primary", True):
            # truth from load_truth has no score_primary; derive primary = dataset != CORD
            pass
        if t.get("dataset") == "CORD":
            continue
        tr = _trace(r)
        cands_tr = []
        trtok = next((tok for tok in tr.get("evidence_chain") or [] if tok.get("source") == "trufor_expert"), None)
        cands_tr = (trtok or {}).get("candidate_regions") or []
        strong = [c for c in cands_tr if (c.get("mean_response") or 0) >= .75 and (c.get("reliability") or 0) >= .60]
        pim_triggers = [e.get("trigger") for e in r.get("investigation_events") or []
                        if e.get("kind") == "expert_request" and str(e.get("tool")) == "pim"
                        and e.get("request_status", "executed") == "executed"]
        ar = attr_by.get(sid, {})
        local_ok = (r.get("local_manipulation") == t.get("local_manipulation"))
        rows.append({
            "sample_id": sid, "dataset": t.get("dataset"),
            "content_class": t.get("content_class"),
            "truth_overall": t.get("label"), "truth_local": t.get("local_manipulation"),
            "B1_verdict": r.get("verdict"), "B1_local": r.get("local_manipulation"),
            "B1_local_correct": local_ok,
            "B1_order": ">".join(r.get("executed_order") or []),
            "pim_called_B1": bool(r.get("pim_called")), "pim_triggers_B1": pim_triggers,
            "trufor_graph": r.get("trufor_score"),
            "trufor_candidate_count": len(cands_tr),
            "trufor_strong_n": len(strong),
            "trufor_hit": ar.get("trufor_hit"),
            "pim_hit": ar.get("pim_hit"),
            "existing_hit": ar.get("existing_hit"),
            "pim_high": ar.get("pim_high"),
            "attribution_category": ar.get("attribution_category"),
            "trufor_top_response": max((c.get("mean_response") or 0 for c in cands_tr), default=None),
        })
    for row in rows:
        strong = row["trufor_strong_n"] > 0
        pim_hit = str(row["pim_hit"]).lower() == "true"
        pim_called = row["pim_called_B1"]
        if strong and not pim_called:
            row["pim_value_class"] = "trufor_already_sufficient_stop_without_pim"
        elif pim_called:
            row["pim_value_class"] = "pim_actually_called"
        elif not row["B1_local_correct"] and pim_hit:
            row["pim_value_class"] = "clear_pim_review_value_not_called"
        elif not row["B1_local_correct"] and not pim_hit:
            row["pim_value_class"] = "pim_cache_not_on_gt_unlikely_solve_alone"
        else:
            row["pim_value_class"] = "no_obvious_pim_value"
    counts = Counter(r["pim_value_class"] for r in rows)
    return {"schema": "pim_counterfactual_80_14194/1", "counts": dict(counts), "rows": rows}


def main():
    out = {"behavior_60": analyze_60(), "pim_60": pim_counterfactual_60(), "pim_80": pim_counterfactual_80()}
    path = C.OUT / "analysis/investigation_pim_analysis.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # CSVs
    for name, rows, fields in [
        ("pim_counterfactual_60.csv", out["pim_60"]["rows"], None),
        ("pim_counterfactual_80.csv", out["pim_80"]["rows"], None),
        ("behavior_60_per_sample.csv", out["behavior_60"]["per_sample"], None),
    ]:
        if not rows:
            continue
        keys = fields or list(rows[0].keys())
        with (C.OUT / "analysis" / name).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items()})
    print(json.dumps({
        "behavior_aggregate": out["behavior_60"]["aggregate"],
        "retest_groups": out["behavior_60"]["retest_groups"],
        "state": out["behavior_60"]["state_note_comparison"],
        "proactive_gained_n": out["behavior_60"]["proactive_gained_n"],
        "proactive_lost_n": out["behavior_60"]["proactive_lost_n"],
        "pim60_counts": out["pim_60"]["counts"],
        "pim80_counts": out["pim_80"]["counts"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
