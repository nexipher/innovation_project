#!/usr/bin/env python3
"""§14.198 per-stage completed-subset summary for stage commits."""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import full_regression_14198_common as C
import full_regression_14198_extract as X
import analyze_full_regression_14198 as A


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, required=True, choices=[1, 2, 3, 4])
    ap.add_argument("--bootstrap", type=int, default=1000)
    args = ap.parse_args()
    truth = X.load_truth()
    entries = C.load_all_arm_records(include_new=True)
    feats, missing, aux = X.extract_all(truth, entries)
    subsets = A.make_subsets(truth)
    iou_calc = X.iou_row_calc_factory(truth)
    out = A.OUT
    out.mkdir(parents=True, exist_ok=True)
    stage = args.stage
    if stage == 1:
        ids = subsets["orig60"]
        payload = {
            "stage": 1, "name": "orig60_fast_A0_A1",
            "counts": {"A0_records": len(A.all_feats(feats["A0"], ids)),
                       "A1_records": len(A.all_feats(feats["A1"], ids)),
                       "expected": 60},
            "fast_orig60": {
                arm: {k: v for k, v in A.X.fast_arm_metrics(A.all_feats(feats[arm], ids)).items()
                      if k != "per_image"}
                for arm in ("A0", "A1") if A.all_feats(feats[arm], ids)
            },
            "cost_orig60": {
                arm: A.X.cost_arm_metrics(A.all_feats(feats[arm], ids))
                for arm in ("A0", "A1") if A.all_feats(feats[arm], ids)
            },
            "paired_orig60": A.paired_statistics(
                feats["A0"], feats["A1"], ids, "fast", truth, B=args.bootstrap)
            if A.all_feats(feats["A0"], ids) and A.all_feats(feats["A1"], ids) else None,
            "missing": {k: len(v) for k, v in missing.items() if k in ("A0", "A1")},
        }
        fname = "stage1_orig60_fast.json"
    elif stage == 2:
        ids = subsets["orig60"]
        payload = {
            "stage": 2, "name": "orig60_deep_B0_B1",
            "counts": {"B0_records": len(A.all_feats(feats["B0"], ids)),
                       "B1_records": len(A.all_feats(feats["B1"], ids)),
                       "expected": 60},
            "deep_orig60": {
                arm: {k: v for k, v in A.X.deep_arm_metrics(
                    A.all_feats(feats[arm], ids), truth, iou_calc, A.group_defs()).items()
                    if k not in ("trufor_score_bands", "layers_membership")}
                for arm in ("B0", "B1") if A.all_feats(feats[arm], ids)
            },
            "cost_orig60": {
                arm: A.X.cost_arm_metrics(A.all_feats(feats[arm], ids))
                for arm in ("B0", "B1") if A.all_feats(feats[arm], ids)
            },
            "paired_orig60": A.paired_statistics(
                feats["B0"], feats["B1"], ids, "deep", truth, B=args.bootstrap)
            if A.all_feats(feats["B0"], ids) and A.all_feats(feats["B1"], ids) else None,
            "missing": {k: len(v) for k, v in missing.items() if k in ("B0", "B1")},
        }
        fname = "stage2_orig60_deep.json"
    elif stage == 3:
        ids = subsets["cross80_all80"]
        payload = {
            "stage": 3, "name": "cross80_fast_A0_A1",
            "counts": {"A0_records": len(A.all_feats(feats["A0"], ids)),
                       "A1_records": len(A.all_feats(feats["A1"], ids)),
                       "expected": 80},
            "fast_cross80_valid76": {
                arm: {k: v for k, v in A.X.fast_arm_metrics(A.all_feats(feats[arm], subsets["cross80_valid76"])).items()
                      if k != "per_image"}
                for arm in ("A0", "A1") if A.all_feats(feats[arm], ids)
            },
            "fast_cross80_cost_all80": {
                arm: A.X.cost_arm_metrics(A.all_feats(feats[arm], ids))
                for arm in ("A0", "A1") if A.all_feats(feats[arm], ids)
            },
            "paired_cross80_valid76": A.paired_statistics(
                feats["A0"], feats["A1"], subsets["cross80_valid76"], "fast", truth, B=args.bootstrap)
            if A.all_feats(feats["A0"], ids) and A.all_feats(feats["A1"], ids) else None,
            "missing": {k: len(v) for k, v in missing.items() if k in ("A0", "A1")},
        }
        fname = "stage3_cross80_fast.json"
    else:
        ids = subsets["cross80_all80"]
        payload = {
            "stage": 4, "name": "cross80_deep_B0_B1",
            "counts": {"B0_records": len(A.all_feats(feats["B0"], ids)),
                       "B1_records": len(A.all_feats(feats["B1"], ids)),
                       "expected": 80},
            "deep_cross80_valid76": {
                arm: {k: v for k, v in A.X.deep_arm_metrics(
                    A.all_feats(feats[arm], subsets["cross80_valid76"]), truth,
                    iou_calc, A.group_defs()).items()
                    if k not in ("trufor_score_bands", "layers_membership")}
                for arm in ("B0", "B1") if A.all_feats(feats[arm], ids)
            },
            "paired_cross80_valid76": A.paired_statistics(
                feats["B0"], feats["B1"], subsets["cross80_valid76"], "deep", truth, B=args.bootstrap)
            if A.all_feats(feats["B0"], ids) and A.all_feats(feats["B1"], ids) else None,
            "missing": {k: len(v) for k, v in missing.items() if k in ("B0", "B1")},
        }
        fname = "stage4_cross80_deep.json"
    payload["generated_at"] = A.now()
    payload["branch"] = "codex/trufor-evidence-adoption"
    payload["head"] = __import__("subprocess").check_output(
        ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True).strip()
    C.write_json(out / fname, A.jsonable(payload))
    print(json.dumps({"ok": True, "file": str(out / fname),
                      "stage": stage, "counts": payload["counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
