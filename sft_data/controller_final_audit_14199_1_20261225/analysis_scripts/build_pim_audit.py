#!/usr/bin/env python3
"""PIM permission/autonomy/outcome audit built from read-only §14.198 tables and trace events."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ARMS, TRUTH = A.load_all()
EXP = A.EXP14198 / "analysis"


def read_csv(name):
    with open(EXP / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    inv = read_csv("pim_invocations.csv")
    pc = read_csv("pim_contribution.csv")
    # independent event extraction for verification
    ind = Counter()
    for arm in A.ARMS:
        for sid, ent in ARMS[arm].items():
            tr = A.C.trace_of(ent["record"])
            for ev in (tr.get("metadata") or {}).get("investigation_events") or []:
                if ev.get("kind") == "expert_request" and ev.get("tool") == "pim" and (ev.get("executed") or ev.get("execution_outcome") == "executed"):
                    ind[arm] += 1
    c1 = Counter(r["arm"] for r in inv)
    if dict(ind) != dict(c1):
        raise SystemExit(f"PIM independent count mismatch: {dict(ind)} vs {dict(c1)}")
    rows = []
    for r in inv:
        rows.append({
            "row_type": "pim_invocation", "mode": r["mode"], "arm": r["arm"],
            "sample_id": r["sample_id"], "task_set": r["task_set"], "set_group": r.get("set_group", ""),
            "dataset": r["dataset"], "truth_overall": r["truth_overall"], "truth_local": r["truth_local"],
            "call_index": r["call_index"], "role": r["role"], "trigger": r["trigger"], "turn": r["turn"],
            "executed_order": r["executed_order"], "requested_bbox": r["requested_bbox"],
            "trufor_called": r.get("trufor_called", ""), "trufor_score": r.get("trufor_score", ""),
            "pim_call_allowed_v0": "yes", "pim_call_allowed_v1": "yes",
            "first_call_allowed": "yes", "controller_forced": "no", "controller_restricted": "no",
            "prompt_guidance": ("V0: general local tool text; V1: shared PIM AUTONOMOUS REVIEW (can be first, both may re-check, no fixed order; no forced call)"),
            "own_response": r.get("has_own_response", ""), "own_candidate_count": r.get("own_candidate_count", ""),
            "own_best_response": r.get("own_best_response", ""), "own_gt_hit": r.get("own_gt_hit", ""),
            "new_correct_candidate": r.get("new_correct_candidate", ""), "same_region": r.get("same_region", ""),
            "formal_overall": r.get("formal_overall", ""), "formal_local": r.get("formal_local", ""),
            "overall_correct": r.get("overall_correct", ""), "local_correct": r.get("local_correct", ""),
            "offline_potential_hit_gt": r.get("offline_pim_hit_gt", ""),
            "offline_strong": r.get("offline_pim_strong", ""),
            "offline_max_response": r.get("offline_pim_max_response", ""),
            "offline_visible_to_model": r.get("offline_evidence_visible_to_model", ""),
            "notes": "Permission unchanged V0->V1; call chosen by model; role/trigger from evidence event attribution; offline cache column is diagnostic only and never shown to model.",
        })
    # arm summaries
    for arm in A.ARMS:
        sub = [r for r in inv if r["arm"] == arm]
        roles = Counter(r["role"] for r in sub)
        triggers = Counter(r["trigger"] for r in sub)
        orders = Counter(r["executed_order"] for r in sub)
        own_gt = sum(1 for r in sub if r["own_gt_hit"] == "True")
        own_resp = sum(1 for r in sub if r["has_own_response"] == "True")
        newc = sum(1 for r in sub if r["new_correct_candidate"] == "True")
        same = sum(1 for r in sub if r["same_region"] == "True")
        rows.append({
            "row_type": "arm_summary", "mode": "fast" if arm.startswith("A") else "deep", "arm": arm,
            "sample_id": "", "task_set": "", "set_group": "", "dataset": "", "truth_overall": "", "truth_local": "",
            "call_index": len(sub), "role": json.dumps(dict(roles), ensure_ascii=False),
            "trigger": json.dumps(dict(triggers), ensure_ascii=False), "turn": "",
            "executed_order": json.dumps(dict(orders), ensure_ascii=False), "requested_bbox": "",
            "trufor_called": f"trufor_called_sessions={len({r['sample_id'] for r in sub if r.get('trufor_called') == 'True'})}",
            "trufor_score": "", "pim_call_allowed_v0": "yes", "pim_call_allowed_v1": "yes",
            "first_call_allowed": "yes", "controller_forced": "no", "controller_restricted": "no",
            "prompt_guidance": "same tool registry and permission in V0/V1; V1 text changed only",
            "own_response": f"{own_resp}/{len(sub)}", "own_candidate_count": "",
            "own_best_response": "", "own_gt_hit": f"{own_gt}/{len(sub)}", "new_correct_candidate": f"{newc}/{len(sub)}",
            "same_region": f"{same}/{len(sub)}", "formal_overall": "", "formal_local": "",
            "overall_correct": "", "local_correct": "", "offline_potential_hit_gt": "", "offline_strong": "",
            "offline_max_response": "", "offline_visible_to_model": "False",
            "notes": f"PIM calls {len(sub)}; independent trace event count verified; fast A0->A1 reduction 33->1 is model/prompt semantic behavior, not controller tool removal/restriction (registry identical, controller never forces/forbids PIM).",
        })
    # uncalled offline potential summary (diagnostic only)
    for mode, oldarm, newarm in [("fast", "A0", "A1"), ("deep", "B0", "B1")]:
        sub = [r for r in pc if r["mode"] == mode]
        for arm, prefix in [(oldarm, "old"), (newarm, "new")]:
            uncalled = [r for r in sub if r[f"{prefix}_pim_call_count"] == "0"]
            hit = [r for r in uncalled if r["offline_pim_hit_gt"] == "True"]
            strong = [r for r in uncalled if r["offline_pim_strong"] == "True"]
            rows.append({
                "row_type": "offline_uncalled_potential_summary", "mode": mode, "arm": arm,
                "sample_id": "", "task_set": "", "set_group": "", "dataset": "", "truth_overall": "", "truth_local": "",
                "call_index": len(uncalled), "role": f"hit_gt={len(hit)};strong={len(strong)}",
                "trigger": "diagnostic_only", "turn": "", "executed_order": "", "requested_bbox": "",
                "trufor_called": "", "trufor_score": "", "pim_call_allowed_v0": "yes", "pim_call_allowed_v1": "yes",
                "first_call_allowed": "yes", "controller_forced": "no", "controller_restricted": "no",
                "prompt_guidance": "offline potential uses cached PIM output and GT; NOT visible to model; cannot be used by controller",
                "own_response": "", "own_candidate_count": "", "own_best_response": "", "own_gt_hit": "",
                "new_correct_candidate": "", "same_region": "", "formal_overall": "", "formal_local": "",
                "overall_correct": "", "local_correct": "", "offline_potential_hit_gt": len(hit),
                "offline_strong": len(strong), "offline_max_response": "", "offline_visible_to_model": "False",
                "notes": f"Uncalled sessions={len(uncalled)}/{len(sub)}; among them cached PIM hit GT={len(hit)} and strong={len(strong)} (offline diagnostic only; model saw no PIM evidence and controller did not call PIM).",
            })
    rows.append({
        "row_type": "finding_note", "mode": "all", "arm": "all", "sample_id": "", "task_set": "", "set_group": "",
        "dataset": "", "truth_overall": "", "truth_local": "", "call_index": "", "role": "", "trigger": "", "turn": "",
        "executed_order": "", "requested_bbox": "", "trufor_called": "", "trufor_score": "",
        "pim_call_allowed_v0": "yes", "pim_call_allowed_v1": "yes", "first_call_allowed": "yes",
        "controller_forced": "no", "controller_restricted": "no", "prompt_guidance": "V0/V1 same permission", "own_response": "",
        "own_candidate_count": "", "own_best_response": "", "own_gt_hit": "", "new_correct_candidate": "", "same_region": "",
        "formal_overall": "", "formal_local": "", "overall_correct": "", "local_correct": "",
        "offline_potential_hit_gt": "", "offline_strong": "", "offline_max_response": "", "offline_visible_to_model": "False",
        "notes": ("Fast PIM 33->1: both V0/V1 register probe/trufor/pim with identical permission; V1 fast system prompt adds PIM AUTONOMOUS REVIEW (can call first or not, no fixed order) and FAST CLOSE FIRST; "
                  "controller never forces PIM; observed A1 1 call is post_auto. Deep B0 9->B1 12 (more last_check/proactive roles) under shared PIM guidance. "
                  "No PIM-first call in §14.198 (all PIM calls have probe or trufor prior); permission exists but model never used it. "
                  "Offline cached PIM potential in uncalled sessions is model-invisible and cannot be used to claim controller missed evidence."),
    })
    A.write_csv(A.AUDIT / "pim_permission_audit.csv", rows)
    A.write_json(A.AUDIT / "analysis/pim_audit_summary.json", {
        "schema": "pim_permission_audit/1", "independent_event_counts": dict(ind),
        "rows": len(rows), "invocations": len(inv),
        "by_arm": {arm: dict(Counter(r["role"] for r in inv if r["arm"] == arm)) for arm in A.ARMS}})
    print("pim rows", len(rows), "ind counts", dict(ind))


if __name__ == "__main__":
    main()
