#!/usr/bin/env python3
"""§14.192 A1-Fix full60 analysis and 16-image A1 vs A1-Fix comparison."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import (  # noqa: E402
    dual_metrics_from_records,
    project_prediction,
)

EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
A1FIX = EXP / "A1Fix_60"
BASELINE = ROOT / "sft_data/original_image_context_14185_20261223"
A1_ORIG16 = ROOT / "sft_data/validation_pipeline_14189_20261223/real_compare/A1_16/records.json"
MANIFEST60 = ROOT / ("sft_data/original_image_context_14185_20261223/manifests/"
                     "samples_60_original.json")
MANIFEST16 = ROOT / ("sft_data/original_image_context_14185_20261223/manifests/"
                     "samples_16_original.json")


def _json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _load_records(paths) -> list[dict]:
    rows = []
    for p in paths:
        p = Path(p)
        if not p.exists():
            continue
        if p.suffix == ".jsonl":
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rows.append(json.loads(line))
        else:
            data = _json(p, [])
            rows.extend(data if isinstance(data, list) else data.get("records", []))
    return rows


def _by_id(rows):
    return {r["sample_id"]: r for r in rows if r.get("sample_id")}


def _trace_for(rec: dict) -> dict:
    tp = rec.get("trace_path")
    if not tp:
        return {}
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return _json(p, {}) or {}


def _iou_fn(regions, sample):
    mask = mask_data(sample)
    return regions_iou(regions or [], mask) if mask else {}


def _save_csv(path: Path, rows: list[dict], keys=None):
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    if keys is None:
        keys = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (dict, list)) else v)
                        for k, v in r.items() if k in keys})


def _load_main_reference() -> dict[str, dict]:
    rows = _load_records([
        BASELINE / "A1_16/records.json",
        BASELINE / "A1_remaining44/records.json",
        BASELINE / "A1_remaining44/batch1/records.json",
        BASELINE / "A1_remaining44/batch2/records.json",
    ])
    return _by_id(rows)


def _load_a1fix_all() -> dict[str, dict]:
    rows = _load_records([
        A1FIX / "16/records.json", A1FIX / "16/records.jsonl",
        A1FIX / "remaining44/batch1/records.json",
        A1FIX / "remaining44/batch1/records.jsonl",
        A1FIX / "remaining44/batch2/records.json",
        A1FIX / "remaining44/batch2/records.jsonl",
    ])
    return _by_id(rows)


def _subset_metrics(records: list[dict], sample_map: dict,
                    subset_ids=None) -> dict:
    if subset_ids is not None:
        wanted = set(subset_ids)
        records = [r for r in records if r.get("sample_id") in wanted]
    rows = []
    for rec in records:
        trace = _trace_for(rec)
        proj = project_prediction(rec, trace)
        sample = sample_map.get(rec["sample_id"], {})
        rows.append({
            "sample_id": rec["sample_id"],
            "truth_overall": sample.get("label"),
            "truth_local": sample.get("local_manipulation"),
            "sample": sample,
            "final_status": proj["final_status"],
            "raw_overall": proj["raw_overall"],
            "raw_local": proj["raw_local"],
            "raw_regions": proj["raw_regions"],
            "valid_overall": proj["valid_overall"],
            "valid_local": proj["valid_local"],
            "valid_regions": proj["valid_regions"],
        })
    from utils.eval_metrics import dual_metrics
    return dual_metrics(
        rows, iou_calculator=_iou_fn) if rows else {
        "n": 0}


def _conversation_diff(a_trace: dict, b_trace: dict) -> dict:
    a = [m for m in (a_trace.get("conversations") or []) if isinstance(m, dict)]
    b = [m for m in (b_trace.get("conversations") or []) if isinstance(m, dict)]
    first_user_eq = bool(a and b and a[0].get("from") == "user"
                         and b[0].get("from") == "user"
                         and str(a[0].get("value")) == str(b[0].get("value")))
    a_asst = [m for m in a if m.get("from") in ("gpt", "assistant")]
    b_asst = [m for m in b if m.get("from") in ("gpt", "assistant")]
    first_asst_eq = bool(
        a_asst and b_asst
        and str(a_asst[0].get("value")) == str(b_asst[0].get("value")))
    first_diff = None
    for i in range(min(len(a), len(b))):
        if a[i].get("from") != b[i].get("from") or str(a[i].get("value")) != str(b[i].get("value")):
            first_diff = {
                "index": i,
                "role_a": a[i].get("from"), "role_b": b[i].get("from"),
                "a_excerpt": str(a[i].get("value"))[:300],
                "b_excerpt": str(b[i].get("value"))[:300],
            }
            break
    if first_diff is None and len(a) != len(b):
        first_diff = {
            "index": min(len(a), len(b)),
            "role_a": a[min(len(a), len(b)) - 1].get("from") if a else None,
            "role_b": b[min(len(b), len(a)) - 1].get("from") if b else None,
            "note": f"message count differs {len(a)} vs {len(b)}",
        }
    cause = "identical"
    if first_diff:
        idx = first_diff["index"]
        if idx == 0:
            cause = "initial_user_message_diff"
        elif idx == 1:
            cause = "first_assistant_response_diff"
        elif first_diff.get("role_b") == "user" and str(
                first_diff.get("b_excerpt") or "").startswith("[System:"):
            cause = "validation_or_feedback_message_diff"
        else:
            cause = "later_conversation_diff"
    return {
        "first_user_equal": first_user_eq,
        "first_assistant_equal": first_asst_eq,
        "message_count_a": len(a), "message_count_b": len(b),
        "first_diff": first_diff,
        "divergence_cause": cause,
        "identical_conversation": first_diff is None,
    }


def compare_16() -> dict:
    m16 = {s["sample_id"]: s for s in _json(
        EXP / "cross_domain80/manifests/samples_16_original.json", {})
        .get("samples", [])} if (EXP / "cross_domain80/manifests/samples_16_original.json").exists() else {}
    manifest = _json(MANIFEST16, {}).get("samples", [])
    a1_orig = _by_id(_json(A1_ORIG16, []) or [])
    a1fix = _by_id(_load_records([A1FIX / "16/records.json", A1FIX / "16/records.jsonl"]))
    per = []
    for sample in manifest:
        sid = sample["sample_id"]
        old, new = a1_orig.get(sid) or {}, a1fix.get(sid) or {}
        old_tr, new_tr = _trace_for(old), _trace_for(new)
        conv = _conversation_diff(old_tr, new_tr) if old and new else {}
        old_fv = old_tr.get("final_verdict") or {}
        new_fv = new_tr.get("final_verdict") or {}
        def _simple(rec, tr):
            proj = project_prediction(rec, tr)
            fv = tr.get("final_verdict") or {}
            return {
                "verdict": rec.get("verdict"), "local": rec.get("local_manipulation"),
                "report": rec.get("report"), "verdict_status": rec.get("verdict_status"),
                "validation_failed": rec.get("verdict_validation_failed"),
                "synthesis_status": rec.get("synthesis_status"),
                "failure_category": proj["final_status"].get("failure_category"),
                "verdict_accepted": proj["final_status"].get("verdict_accepted"),
                "expert_calls": rec.get("expert_calls"),
                "model_turns": rec.get("model_turns"),
                "report_preserved": (fv.get("report_check") or {}).get("verbatim_preserved"),
                "extra_final_used": bool(((fv.get("verdict_validation") or {}).get("extra_final_only") or {}).get("used")),
                "objective_failures": (fv.get("validation_pipeline") or {}).get("objective_facts", {}).get("status"),
            }
        per.append({
            "sample_id": sid,
            "truth": [sample.get("label"), sample.get("local_manipulation")],
            "a1_original": _simple(old, old_tr),
            "a1_fix": _simple(new, new_tr),
            "conversation": conv,
            "same_verdict": old.get("verdict") == new.get("verdict"),
            "same_local": old.get("local_manipulation") == new.get("local_manipulation"),
            "same_report": old.get("report") == new.get("report"),
            "same_first_assistant": conv.get("first_assistant_equal"),
            "same_first_user": conv.get("first_user_equal"),
        })
    return {
        "n": len(per),
        "first_user_equal_n": sum(1 for x in per if x["conversation"].get("first_user_equal")),
        "first_assistant_equal_n": sum(1 for x in per if x["conversation"].get("first_assistant_equal")),
        "identical_conversation_n": sum(1 for x in per if x["conversation"].get("identical_conversation")),
        "divergence_cause_counts": dict(Counter(
            x["conversation"].get("divergence_cause") for x in per)),
        "same_verdict_n": sum(1 for x in per if x["same_verdict"]),
        "same_local_n": sum(1 for x in per if x["same_local"]),
        "same_report_n": sum(1 for x in per if x["same_report"]),
        "per_image": per,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "analysis_60"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = _json(MANIFEST60, {}).get("samples", [])
    sample_map = {s["sample_id"]: s for s in manifest}
    ids16 = [s["sample_id"] for s in _json(MANIFEST16, {}).get("samples", [])]
    ids_remaining = [s["sample_id"] for s in manifest if s["sample_id"] not in set(ids16)]
    main_rec = _load_main_reference()
    fix_rec = _load_a1fix_all()
    main_list = [main_rec[s["sample_id"]] for s in manifest if s["sample_id"] in main_rec]
    fix_list = [fix_rec[s["sample_id"]] for s in manifest if s["sample_id"] in fix_rec]
    summary = {
        "schema": "a1fix_60_analysis_14192/1",
        "n_expected": 60,
        "n_main": len(main_list), "n_a1fix": len(fix_list),
        "subsets": {
            "16": {
                "main": _subset_metrics(main_list, sample_map, ids16),
                "a1fix": _subset_metrics(fix_list, sample_map, ids16),
            },
            "remaining44": {
                "main": _subset_metrics(main_list, sample_map, ids_remaining),
                "a1fix": _subset_metrics(fix_list, sample_map, ids_remaining),
            },
            "60": {
                "main": _subset_metrics(main_list, sample_map),
                "a1fix": _subset_metrics(fix_list, sample_map),
            },
        },
        "compare_16": compare_16(),
        "a1fix_final_status_counts": dict(Counter(
            project_prediction(r, _trace_for(r))["final_status"].get(
                "failure_category") for r in fix_list)),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    _save_csv(out / "compare_16.csv", summary["compare_16"]["per_image"])
    # Per image rows with dual projection
    per_rows = []
    for rec in fix_list:
        proj = project_prediction(rec, _trace_for(rec))
        sample = sample_map.get(rec["sample_id"], {})
        per_rows.append({
            "sample_id": rec["sample_id"],
            "dataset": sample.get("dataset"),
            "truth_overall": sample.get("label"),
            "truth_local": sample.get("local_manipulation"),
            "recorded_overall": proj["recorded_overall"],
            "recorded_local": proj["recorded_local"],
            "raw_overall": proj["raw_overall"],
            "raw_local": proj["raw_local"],
            "valid_overall": proj["valid_overall"],
            "valid_local": proj["valid_local"],
            "failure_category": proj["final_status"].get("failure_category"),
            "failure_reason": proj["final_status"].get("failure_reason"),
            "verdict_accepted": proj["final_status"].get("verdict_accepted"),
            "synthesis_status": proj["final_status"].get("synthesis_status"),
            "report_generation_failed": proj["final_status"].get("report_generation_failed"),
            "report": rec.get("report"),
            "trace_path": rec.get("trace_path"),
        })
    _save_csv(out / "per_image_a1fix60.csv", per_rows)
    print(json.dumps({
        "n_main": len(main_list), "n_a1fix": len(fix_list),
        "60_main_raw": {k: summary["subsets"]["60"]["main"][
            "raw_model_verdict"].get(k) for k in (
            "overall_correct", "local_correct", "local_tp", "local_fp",
            "local_fn", "local_uncertain", "local_precision", "local_recall",
            "local_f1", "loc_hit_n", "loc_bbox_iou_mean", "loc_mask_iou_mean")},
        "60_a1fix_raw": {k: summary["subsets"]["60"]["a1fix"][
            "raw_model_verdict"].get(k) for k in (
            "overall_correct", "local_correct", "local_tp", "local_fp",
            "local_fn", "local_uncertain", "local_precision", "local_recall",
            "local_f1", "loc_hit_n", "loc_bbox_iou_mean", "loc_mask_iou_mean")},
        "60_a1fix_valid": {k: summary["subsets"]["60"]["a1fix"][
            "system_formally_valid"].get(k) for k in (
            "overall_correct", "local_correct", "local_tp", "local_fp",
            "local_fn", "local_uncertain", "local_precision", "local_recall",
            "local_f1", "loc_hit_n", "loc_bbox_iou_mean", "loc_mask_iou_mean",
            "overall_system_failure", "local_system_failure")},
        "compare_16": {k: v for k, v in summary["compare_16"].items()
                       if k != "per_image"},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
