#!/usr/bin/env python3
"""Analyze §14.124 16-image and supplement runs against A/B baselines."""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from PIL import Image  # noqa: E402
import numpy as np  # noqa: E402

LOCAL_TOOLS = {"trufor", "pim"}


def mask_data(sample):
    if not sample.get("mask_path"):
        return None
    image_path = Path(sample["path"])
    mask_path = Path(sample["mask_path"])
    with Image.open(image_path) as im:
        w, h = im.size
    mask = np.asarray(Image.open(mask_path).convert("L")) > 0
    if mask.shape != (h, w):
        mask = np.asarray(
            Image.open(mask_path).convert("L").resize((w, h), Image.NEAREST)
        ) > 0
    if not mask.any():
        return None
    ys, xs = np.where(mask)
    return w, h, mask, [ys.min(), xs.min(), ys.max() + 1, xs.max() + 1]


def bbox_iou(a, b):
    inter = (max(0, min(a[2], b[2]) - max(a[0], b[0]))
             * max(0, min(a[3], b[3]) - max(a[1], b[1])))
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def iou_regions(regions, mask_info):
    if mask_info is None:
        return 0.0
    w, h, _mask, tight = mask_info
    best = 0.0
    for item in regions or []:
        bbox = item.get("bbox") if isinstance(item, dict) else None
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [float(v) for v in bbox]
        py0 = max(0, min(h - 1, int(round(y0 / 1000 * h))))
        px0 = max(0, min(w - 1, int(round(x0 / 1000 * w))))
        py1 = max(py0 + 1, min(h, int(round(y1 / 1000 * h))))
        px1 = max(px0 + 1, min(w, int(round(x1 / 1000 * w))))
        best = max(best, bbox_iou([py0, px0, py1, px1], tight))
    return best


def load_records(directory: Path):
    data = json.loads((directory / "records.json").read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {row["sample_id"]: row for row in data}


def load_trace(record):
    path = Path(record["trace_path"])
    if not path.is_absolute():
        path = ROOT / path
    return json.loads(path.read_text(encoding="utf-8"))


def final_parts(record, trace):
    verdict = trace.get("final_verdict") or {}
    return {
        "verdict": verdict,
        "verdict_label": (verdict.get("verdict") or record.get("verdict")
                          or "Uncertain"),
        "local": (verdict.get("local_manipulation")
                  or record.get("local_manipulation") or "Uncertain"),
        "report": verdict.get("report") or record.get("report") or "",
        "synthesis": verdict.get("synthesis") or "",
        "regions": verdict.get("suspicious_regions") or [],
    }


def local_measurement(record):
    return bool(record.get("trufor_score") is not None
                or record.get("pim_map_stats"))


def strong_signal(record):
    trufor = record.get("trufor_score")
    pim = record.get("pim_map_stats") or {}
    peak = pim.get("anomaly_peak")
    fraction = pim.get("high_response_fraction")
    return bool((isinstance(trufor, (int, float)) and trufor >= 0.6)
                or (isinstance(peak, (int, float)) and peak >= 0.8
                    and isinstance(fraction, (int, float)) and fraction >= 0.005))


def pim_details(record, trace, parts):
    order = [str(x) for x in (record.get("executed_order") or [])]
    pim_ids = {
        str(token.get("evidence_id"))
        for token in (trace.get("evidence_chain") or [])
        if token.get("source") == "pim_expert" and token.get("evidence_id")
    }
    adopted = bool(pim_ids & {
        str(eid) for region in (parts["regions"] or [])
        for eid in (region.get("evidence") or [])})
    idx = order.index("pim") if "pim" in order else None
    after_trufor = bool(idx is not None and "trufor" in order[:idx])
    after_any_local = bool(idx is not None
                           and any(x in LOCAL_TOOLS for x in order[:idx]))
    return {
        "pim_called": idx is not None,
        "pim_first": bool(idx == 0),
        "pim_after_trufor": after_trufor,
        "pim_after_any_local": after_any_local,
        "pim_evidence_ids": sorted(pim_ids),
        "pim_adopted_in_regions": adopted,
        "order": order,
    }


def review_details(record):
    checks = record.get("last_check_checks") or []
    kinds = collections.Counter(str(x.get("kind")) for x in checks)
    closure = [x for x in checks if x.get("kind") == "closure_review"]
    validation = record.get("verdict_validation") or {}
    status = validation.get("status")
    original_local = validation.get("original_local")
    return {
        "last_check_total": len(checks),
        "last_check_kinds": dict(kinds),
        "closure_review": len(closure),
        "closure_retest": sum(
            x.get("after_check") == "called" for x in closure),
        "closure_explain": sum(
            x.get("after_check") == "concluded_without_new_measurement"
            for x in closure),
        "validation_status": status,
        "validation_failed": bool(record.get("verdict_validation_failed")),
        "validation_original_local": original_local,
        "validation_rewrite_success": bool(
            status == "pass" and validation.get("original_output") is not None),
        "validation_ungrounded_local_downgrade": bool(
            validation.get("ungrounded_local_downgrade")),
        "validation_local_downgrade": bool(
            original_local == "Tampered"),
        "validation_checks": len(validation.get("checks") or []),
    }


def row_for(record, sample):
    trace = load_trace(record)
    parts = final_parts(record, trace)
    iou = None
    if sample.get("local_manipulation") == "Tampered":
        iou = iou_regions(parts["regions"], mask_data(sample))
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample.get("dataset"),
        "truth": sample.get("label"),
        "truth_local": sample.get("local_manipulation"),
        "verdict": parts["verdict_label"],
        "local": parts["local"],
        "calls": int(record.get("expert_calls") or 0),
        "order": record.get("executed_order") or [],
        "local_measured": local_measurement(record),
        "local_tools": [x for x in (record.get("executed_order") or [])
                        if x in LOCAL_TOOLS],
        "strong_signal": strong_signal(record),
        "iou": round(float(iou), 4) if isinstance(iou, (int, float)) else None,
        "turns": int(record.get("model_turns") or 0),
        "generated_tokens": int(record.get("generated_tokens") or 0),
        "truncated_calls": int(record.get("truncated_calls") or 0),
        "format_retries": int(record.get("format_retries") or 0),
        "elapsed": float(record.get("elapsed_s") or 0),
        "region_count": len(parts["regions"]),
        "pim": pim_details(record, trace, parts),
        "review": review_details(record),
        "validation_local_downgrade": bool(
            (review_details(record).get("validation_original_local") == "Tampered")
            and parts["local"] != "Tampered"),
        "report": parts["report"],
        "synthesis": parts["synthesis"],
        "trace_path": record.get("trace_path"),
    }


def metrics(rows):
    values = list(rows)
    real = [r for r in values if r["truth"] == "Real"]
    fake = [r for r in values if r["truth"] == "Fake"]
    edited = [r for r in values if r["truth_local"] == "Tampered"]
    unedited = [r for r in values if r["truth_local"] != "Tampered"]
    ious = [r["iou"] for r in edited if isinstance(r["iou"], (int, float))]
    distribution = collections.Counter(r["calls"] for r in values)
    both = [
        r for r in values
        if r["verdict"] == r["truth"] and r["local"] == r["truth_local"]
    ]
    return {
        "n": len(values),
        "correct": sum(r["verdict"] == r["truth"] for r in values),
        "abstain": sum(r["verdict"] == "Uncertain" for r in values),
        "real_n": len(real),
        "real_correct": sum(r["verdict"] == "Real" for r in real),
        "real_fp": sum(r["verdict"] == "Fake" for r in real),
        "real_abstain": sum(r["verdict"] == "Uncertain" for r in real),
        "fake_n": len(fake),
        "fake_detected": sum(r["verdict"] == "Fake" for r in fake),
        "edited_n": len(edited),
        "local_tampered": sum(r["local"] == "Tampered" for r in edited),
        "local_abstain": sum(r["local"] == "Uncertain" for r in edited),
        "local_not_tampered": sum(r["local"] == "Not tampered" for r in edited),
        "local_fp": sum(r["local"] == "Tampered" for r in unedited),
        "unedited_n": len(unedited),
        "iou": round(statistics.mean(ious), 4) if ious else None,
        "both_correct": len(both),
        "calls": sum(r["calls"] for r in values),
        "call_distribution": dict(sorted(distribution.items())),
        "mean_calls": round(statistics.mean([r["calls"] for r in values]), 2),
        "local_coverage": sum(r["local_measured"] for r in values),
        "local_coverage_edited": sum(r["local_measured"] for r in edited),
        "local_coverage_unedited": sum(r["local_measured"] for r in unedited),
        "turns": sum(r["turns"] for r in values),
        "generated_tokens": sum(r["generated_tokens"] for r in values),
        "truncated_calls": sum(r["truncated_calls"] for r in values),
        "format_retries": sum(r["format_retries"] for r in values),
        "elapsed": round(sum(r["elapsed"] for r in values), 1),
        "probe_calls": sum("probe" in r["order"] for r in values),
        "trufor_calls": sum("trufor" in r["order"] for r in values),
        "pim_calls": sum(r["pim"]["pim_called"] for r in values),
        "probe_first": sum(bool(r["order"]) and r["order"][0] == "probe"
                           for r in values),
        "trufor_first": sum(bool(r["order"]) and r["order"][0] == "trufor"
                            for r in values),
        "pim_first": sum(r["pim"]["pim_first"] for r in values),
        "expert_count_distribution": dict(sorted(collections.Counter(
            len(set(r["order"])) for r in values).items())),
        "pim_after_trufor": sum(r["pim"]["pim_after_trufor"] for r in values),
        "pim_after_any_local": sum(r["pim"]["pim_after_any_local"] for r in values),
        "pim_adopted": sum(r["pim"]["pim_adopted_in_regions"] for r in values),
        "last_check_total": sum(r["review"]["last_check_total"] for r in values),
        "closure_reviews": sum(r["review"]["closure_review"] for r in values),
        "closure_retest": sum(r["review"]["closure_retest"] for r in values),
        "closure_explain": sum(r["review"]["closure_explain"] for r in values),
        "validation_rewrite_success": sum(
            r["review"]["validation_rewrite_success"] for r in values),
        "validation_failed": sum(r["review"]["validation_failed"] for r in values),
        "validation_ungrounded_downgrade": sum(
            r["review"]["validation_ungrounded_local_downgrade"]
            for r in values),
        "validation_local_downgrade": sum(
            r.get("validation_local_downgrade") for r in values),
        "local_tampered_overall_not_fake": sum(
            r["local"] == "Tampered" and r["verdict"] != "Fake"
            for r in values),
        "strong_signal_not_local_tampered": sum(
            r["truth_local"] == "Tampered" and r["strong_signal"]
            and r["local"] != "Tampered" for r in values),
    }


def parse_pair(text):
    if not isinstance(text, str) or "/" not in text:
        return None, None
    verdict, local = text.split("/", 1)
    return verdict.strip(), local.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--c-dir", required=True)
    parser.add_argument("--samples", default="/tmp/samples_rep16.json")
    parser.add_argument("--supp-dir", default=None)
    parser.add_argument("--supp-samples", default=None)
    parser.add_argument("--prior-report", required=True)
    parser.add_argument(
        "--b-dir",
        default=str(ROOT / "sft_data/evidence_review60_20261210/"
                    "rep14_115_v1_20261211"),
        help="§14.115 original records directory (B baseline)")
    parser.add_argument("--d-dir", default=None,
                        help="optional §14.124 records directory for a D comparison")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    sample_map = {x["sample_id"]: x
                  for x in json.loads(Path(args.samples).read_text())["samples"]}
    c_records = load_records(Path(args.c_dir))
    rows = [row_for(c_records[sid], sample)
            for sid, sample in sample_map.items() if sid in c_records]
    c_metrics = metrics(rows)

    prior = json.loads(Path(args.prior_report).read_text())
    changes = {x["sample_id"]: x for x in prior.get("changes") or []}
    # B is §14.115, not the middle arm of the older §14.115 report table
    # (that middle arm was §14.114).  Read B's original records by sample_id.
    b_records = load_records(Path(args.b_dir))
    b_rows = [row_for(b_records[sid], sample)
              for sid, sample in sample_map.items() if sid in b_records]
    b_by_id = {row["sample_id"]: row for row in b_rows}
    b_metrics = metrics(b_rows)
    both_a = 0
    for row in rows:
        change = changes.get(row["sample_id"]) or {}
        av, al = parse_pair(change.get("A"))
        if av == row["truth"] and al == row["truth_local"]:
            both_a += 1
    comparison = {
        "A": dict(prior["metrics"]["A"]),
        "B": b_metrics,
        "C": c_metrics,
    }
    d_by_id = {}
    if args.d_dir:
        d_records = load_records(Path(args.d_dir))
        d_rows = [row_for(d_records[sid], sample)
                  for sid, sample in sample_map.items() if sid in d_records]
        d_by_id = {row["sample_id"]: row for row in d_rows}
        comparison["D"] = metrics(d_rows)
    comparison["A"]["both_correct"] = both_a
    per_image = []
    for row in rows:
        change = changes.get(row["sample_id"]) or {}
        brow = b_by_id.get(row["sample_id"]) or {}
        drow = d_by_id.get(row["sample_id"]) or {}
        per_image.append({
            "sample_id": row["sample_id"],
            "truth": f"{row['truth']}/{row['truth_local']}",
            "A": change.get("A"),
            "B": f"{brow.get('verdict')}/{brow.get('local')}",
            "C": f"{row['verdict']}/{row['local']}",
            "A_calls": change.get("A_calls"),
            "B_calls": brow.get("calls"),
            "B_order": brow.get("order"),
            "B_iou": brow.get("iou"),
            **({"D": f"{drow.get('verdict')}/{drow.get('local')}",
                "D_calls": drow.get("calls"),
                "D_iou": drow.get("iou"),
                "D_order": drow.get("order")} if drow else {}),
            "C_calls": row["calls"],
            "C_order": row["order"],
            "C_iou": row["iou"],
            "C_local_measured": row["local_measured"],
            "C_strong_signal": row["strong_signal"],
            "C_pim": row["pim"],
            "C_review": row["review"],
            "C_turns": row["turns"],
            "C_generated_tokens": row["generated_tokens"],
            "C_truncated_calls": row["truncated_calls"],
            "C_elapsed": row["elapsed"],
            "C_report": row["report"],
            "C_synthesis": row["synthesis"],
            "trace_path": row["trace_path"],
        })

    supplement = None
    if args.supp_dir and args.supp_samples:
        supp_samples = {
            x["sample_id"]: x
            for x in json.loads(Path(args.supp_samples).read_text())["samples"]}
        supp_records = load_records(Path(args.supp_dir))
        supp_rows = [row_for(supp_records[sid], sample)
                     for sid, sample in supp_samples.items()
                     if sid in supp_records]
        supplement = {
            "n": len(supp_rows),
            "metrics": metrics(supp_rows),
            "rows": supp_rows,
        }

    payload = {
        "schema": "rep14_124/1",
        "c_dir": str(Path(args.c_dir)),
        "b_dir": str(Path(args.b_dir)),
        "d_dir": str(Path(args.d_dir)) if args.d_dir else None,
        "samples": args.samples,
        "metrics": comparison,
        "per_image": per_image,
        "supplement": supplement,
    }
    (out / "report.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({
        "C": c_metrics,
        "A": {k: comparison["A"].get(k) for k in (
            "correct", "abstain", "real_fp", "local_tampered", "local_fp",
            "iou", "calls", "both_correct")},
        "B": {k: comparison["B"].get(k) for k in (
            "correct", "abstain", "real_fp", "local_tampered", "local_fp",
            "iou", "calls", "both_correct")},
        "supplement": supplement["metrics"] if supplement else None,
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
