#!/usr/bin/env python3
"""Strict candidate-level adoption / PIM usage summary for §14.190 arms."""
from __future__ import annotations
import argparse, collections, json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
import sys
sys.path.insert(0, str(ROOT))
from state_machine.candidate_policy import candidate_strength_assessment  # noqa: E402
EXP = ROOT / "sft_data/prompt_unification_14190_20261224"
OLD = ROOT / "sft_data/validation_pipeline_14189_20261223"


def iou(a, b):
    if not (isinstance(a, list) and isinstance(b, list) and len(a) == len(b) == 4):
        return 0.0
    ay0, ax0, ay1, ax1 = map(float, a); by0, bx0, by1, bx1 = map(float, b)
    inter = max(0, min(ay1, by1) - max(ay0, by0)) * max(0, min(ax1, bx1) - max(ax0, bx0))
    ua = (ay1 - ay0) * (ax1 - ax0) + (by1 - by0) * (bx1 - bx0) - inter
    return inter / ua if ua > 0 else 0.0


def is_cited(cand, regions):
    cid = str(cand.get("candidate_id") or "")
    bbox = cand.get("bbox_normalized_1000")
    for reg in regions or []:
        if not isinstance(reg, dict):
            continue
        if cid and str(reg.get("candidate_id") or "") == cid:
            return True
        if bbox and iou(bbox, reg.get("bbox")) >= 0.5:
            return True
    return False


def analyze_arm(arm, arm_dir):
    records = json.loads((Path(arm_dir) / "records.json").read_text(encoding="utf-8"))
    out_rows = []
    stats = collections.Counter()
    for rec in records:
        trace = json.loads((ROOT / rec["trace_path"]).read_text(encoding="utf-8"))
        fv = trace.get("final_verdict") or {}
        regions = fv.get("suspicious_regions") or []
        local = fv.get("local_manipulation")
        cands = []
        seen = set()
        for tok in trace.get("evidence_chain") or []:
            if not isinstance(tok, dict):
                continue
            if tok.get("capability") != "local_manipulation":
                continue
            for c in tok.get("candidate_regions") or []:
                if not isinstance(c, dict):
                    continue
                cid = c.get("candidate_id")
                per = c.get("per_source") or {}
                # classify each candidate once per (source token? candidate id+bbox+sources)
                key = (cid, tuple(c.get("bbox_normalized_1000") or []))
                if key in seen:
                    continue
                seen.add(key)
                trufor = per.get("trufor") or {}
                pim = per.get("pim") or {}
                assessment = candidate_strength_assessment(c)
                strong = bool(assessment.get("strong_candidate"))
                tf_mean = trufor.get("mean_response", c.get("mean_response") if "trufor" in (c.get("sources") or []) else None)
                tf_rel = trufor.get("reliability", c.get("reliability") if "trufor" in (c.get("sources") or []) else None)
                midlow = bool(
                    isinstance(tf_mean, (int, float)) and tf_mean >= 0.75
                    and (not isinstance(tf_rel, (int, float)) or tf_rel < 0.60))
                cat = "strong" if strong else ("trufor_high_midlow_rel" if midlow else "weak_or_unconfirmed")
                adopted = bool(local == "Tampered" and is_cited(c, regions))
                stats[f"{cat}_n"] += 1
                if adopted:
                    stats[f"{cat}_adopted_n"] += 1
                cands.append({
                    "candidate_id": cid, "bbox": c.get("bbox_normalized_1000"),
                    "sources": c.get("sources"), "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "strong_candidate": strong, "midlow_trufor": midlow,
                    "category": cat, "adopted": adopted,
                })
        pim_called = any((t.get("source") or "") == "pim_expert" and t.get("status", "measured") != "failed"
                         for t in trace.get("evidence_chain") or [])
        tf_called = any((t.get("source") or "") == "trufor_expert" and t.get("status", "measured") != "failed"
                        for t in trace.get("evidence_chain") or [])
        stats["pim_called_samples"] += int(pim_called)
        stats["trufor_called_samples"] += int(tf_called)
        stats["local_tampered_samples"] += int(local == "Tampered")
        out_rows.append({
            "sample_id": rec["sample_id"], "arm": arm,
            "verdict": fv.get("verdict"), "local_manipulation": local,
            "strong_n": sum(1 for c in cands if c["category"] == "strong"),
            "strong_adopted_n": sum(1 for c in cands if c["category"] == "strong" and c["adopted"]),
            "midlow_n": sum(1 for c in cands if c["category"] == "trufor_high_midlow_rel"),
            "midlow_adopted_n": sum(1 for c in cands if c["category"] == "trufor_high_midlow_rel" and c["adopted"]),
            "weak_n": sum(1 for c in cands if c["category"] == "weak_or_unconfirmed"),
            "weak_adopted_n": sum(1 for c in cands if c["category"] == "weak_or_unconfirmed" and c["adopted"]),
            "pim_called": pim_called, "trufor_called": tf_called, "candidates": cands,
        })
    return out_rows, dict(stats)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default=str(EXP))
    args = ap.parse_args()
    exp = Path(args.exp)
    dirs = {
        "A0": OLD / "real_compare/A0_16",
        "A1": OLD / "real_compare/A1_16",
        "A2": exp / "real_compare/A2_16",
    }
    all_rows = []; summary = {}
    for arm, d in dirs.items():
        rows, st = analyze_arm(arm, d)
        all_rows.extend(rows); summary[arm] = st
    out = exp / "analysis"
    (out / "candidate_adoption_16.json").write_text(json.dumps({"summary": summary, "rows": all_rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    for arm, st in summary.items():
        print(arm, dict(st))


if __name__ == "__main__":
    main()
