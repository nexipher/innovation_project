#!/usr/bin/env python3
"""§14.194 local Uncertain re-classification (60 and 80, read-only)."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import review_14194_common as C  # noqa: E402

LABELS = {
    1: "Unmeasured",
    2: "Unavailable",
    3: "Budget limited",
    4: "Insufficient evidence",
    5: "Conflicting evidence",
    6: "Unresolved suspicion",
    7: "Unnecessary abstention",
    8: "System failure",
}

# Curated evidence-based distinctions (exact key = f"{arm}|{sample_id}").
CLASS7 = {
    "60_A0|eb_gen_081_ostrich__original",  # strong TruFor on explicit watermark; Not tampered decidable
    "60_A1Fix|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",  # strong right-edge strip with concrete edge explanation
    "80_B0|81a965c731e831c4655e",  # strong GT candidate (0.960/0.950), truth Tampered, no concrete exclusion
    "80_B0|3ec3e624d6466fdbb052",  # two strong GT candidates, truth Tampered
    "80_B1|3ec3e624d6466fdbb052",
    "80_B0|ba0730606167d3fa6ad8",  # CORD observation; strong on clear printed receipt text explained as natural print
    "80_B1|b045ba65a07af2c85940",  # CORD observation; strong on clearly blurred receipt area explained as print/blur
}
CLASS5 = {
    "60_A0|eb_gen_026_bird__edited",  # c1 broad on-GT high response vs c2 strong watermark / PIM off-region
    "60_A0|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",  # TruFor strong right-edge vs PIM strong central body
    "80_B0|fdd6f06bf661b6b9c3e4",  # CORD observation; TruFor high bottom vs PIM high central, disjoint
}
CLASS4_OVERRIDE = {
    "60_A1Fix|eb_gen_026_bird__original",  # strongest response is watermark c2 (excluded); remaining c1 below high/strong
}
CLASS6_OVERRIDE = {
    "60_A0|autosplice__51724__authentic",  # concrete visual reflection mismatch with medium/non-confirming evidence
}


def main():
    a0, a1 = C.load_60_records()
    b0 = C.load_arm80("B0_main")
    b1 = C.load_arm80("B1_A1Fix")
    truth80 = C.load_truth()
    truth60 = {s["sample_id"]: s for s in json.load(open(
        C.ORIG60 / "manifests/samples_60_original.json"))["samples"]}
    rows = []
    for arm, recs, truth in (("60_A0", a0, truth60), ("60_A1Fix", a1, truth60),
                             ("80_B0", b0, truth80), ("80_B1", b1, truth80)):
        for sid, r in recs.items():
            if r.get("local_manipulation") != "Uncertain":
                continue
            t = truth.get(sid, {})
            key = f"{arm}|{sid}"
            ea = r.get("evidence_audit") or {}
            loc = ((r.get("abstention_reasons") or {}).get("local") or {})
            inv = (r.get("investigation_state") or {}).get("local_investigation") or {}
            fs = (C.trace_for(r).get("final_verdict") or {}).get("final_status") or {}
            measured = list(inv.get("measured_tools") or [])
            unavailable = (inv.get("status") == "Unavailable") or bool(inv.get("failed_tools"))
            budget_exhausted = bool((r.get("investigation_state") or {}).get("budget", {}).get("exhausted"))
            system_failure = (fs.get("validation_status") == "failed" or
                              fs.get("failure_category") not in (None, "none"))
            max_tru = ea.get("trufor_candidate_max_mean")
            max_local = ea.get("local_candidate_max_mean")
            max_any = max([v for v in (max_tru, max_local) if isinstance(v, (int, float))], default=0.0)
            if system_failure:
                cls = 8
            elif budget_exhausted:
                cls = 3
            elif unavailable:
                cls = 2
            elif not measured:
                cls = 1
            elif key in CLASS7:
                cls = 7
            elif key in CLASS5:
                cls = 5
            elif key in CLASS4_OVERRIDE:
                cls = 4
            elif key in CLASS6_OVERRIDE:
                cls = 6
            elif max_any >= 0.75:
                cls = 6
            else:
                cls = 4
            primary = t.get("dataset") != "CORD"
            rows.append({
                "arm": arm, "sample_id": sid, "dataset": t.get("dataset"),
                "truth_overall": t.get("label"), "truth_local": t.get("local_manipulation"),
                "primary76": primary,
                "class_code": cls, "class": LABELS[cls],
                "measured_tools": measured,
                "local_status": inv.get("status"),
                "blocking_reason": inv.get("blocking_reason"),
                "unavailable_reason": inv.get("unavailable_reason"),
                "budget_exhausted": budget_exhausted,
                "system_failure": system_failure,
                "primary_abstention_reason": loc.get("primary_reason"),
                "abstention_reason_codes": [x.get("code") for x in loc.get("reasons") or []],
                "subreason_codes": [x.get("code") for x in loc.get("subreasons") or []],
                "trufor_candidate_max_mean": max_tru,
                "local_candidate_max_mean": max_local,
                "high_response_low_reliability_present": ea.get("high_response_low_reliability_present"),
                "strong_trufor_candidate_present": ea.get("strong_trufor_candidate_present"),
                "pim_measured": ea.get("pim_measured"),
                "pim_called": bool(r.get("pim_called")),
                "executed_order": ">".join(r.get("executed_order") or []),
                "report": r.get("report"),
                "reasoning": r.get("reasoning"),
            })
    def count(rows_):
        return {LABELS[k]: sum(1 for r in rows_ if r["class_code"] == k) for k in range(1, 9)}
    by_arm = {arm: count([r for r in rows if r["arm"] == arm]) for arm in ("60_A0", "60_A1Fix", "80_B0", "80_B1")}
    primary_rows = [r for r in rows if r["primary76"]]
    out = {
        "schema": "abstention_reclassification_14194/1",
        "definition": {
            "1": "no local measurement performed before closure",
            "2": "local capability unavailable or measurement failure",
            "3": "budget exhausted before local investigation",
            "4": "local measured, candidate/response quality below strong/high threshold; evidence insufficient",
            "5": "actual conflicting expert/region evidence (disjoint high responses / region conflict)",
            "6": "local measured, concrete high-response (>=0.75) candidate or explicit localized suspicion remains unresolved",
            "7": "sufficient evidence to decide (strong reliable evidence, or concrete exclusion structure) but Uncertain; includes CORD observations",
            "8": "format/validation/system failure",
        },
        "counts_all_arms": count(rows),
        "counts_primary76": count(primary_rows),
        "counts_by_arm": by_arm,
        "n_cases": len(rows),
        "n_primary_cases": len(primary_rows),
        "cord_observations": [{"arm": r["arm"], "sample_id": r["sample_id"], "class": r["class"]} for r in rows if not r["primary76"]],
        "rows": rows,
    }
    path = C.OUT / "analysis/abstention_classification.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = ["arm", "sample_id", "dataset", "truth_overall", "truth_local", "primary76",
              "class_code", "class", "measured_tools", "local_status", "blocking_reason",
              "budget_exhausted", "system_failure", "primary_abstention_reason",
              "abstention_reason_codes", "subreason_codes", "trufor_candidate_max_mean",
              "local_candidate_max_mean", "high_response_low_reliability_present",
              "strong_trufor_candidate_present", "pim_called", "executed_order"]
    with (C.OUT / "analysis/abstention_classification.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(r[k], ensure_ascii=False) if isinstance(r[k], (list, dict)) else r[k]) for k in fields})
    print(json.dumps({k: out[k] for k in ("counts_all_arms", "counts_primary76", "counts_by_arm", "n_cases", "n_primary_cases", "cord_observations")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
