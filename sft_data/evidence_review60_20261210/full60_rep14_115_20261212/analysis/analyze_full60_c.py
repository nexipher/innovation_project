#!/usr/bin/env python3
"""§14.115 C full-60 evaluation against the §14.113.4 full-60 arm.

Runtime truth is never read; truth fields are used only for offline scoring.
"""
import argparse
import collections
import csv
import json
import re
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LOCAL = {"trufor", "pim"}
TOOLS = ("probe", "trufor", "pim")


def mask_data(sample):
    if not sample.get("mask_path"):
        return None
    with Image.open(sample["path"]) as im:
        w, h = im.size
    mask = np.asarray(Image.open(sample["mask_path"]).convert("L")) > 0
    if mask.shape != (h, w):
        mask = np.asarray(Image.open(sample["mask_path"]).convert("L").resize(
            (w, h), Image.NEAREST)) > 0
    if not mask.any():
        return None
    ys, xs = np.where(mask)
    return w, h, mask, [ys.min(), xs.min(), ys.max() + 1, xs.max() + 1]


def bbox_iou(a, b):
    inter = (max(0, min(a[2], b[2]) - max(a[0], b[0]))
             * max(0, min(a[3], b[3]) - max(a[1], b[1])))
    union = ((a[2] - a[0]) * (a[3] - a[1])
             + (b[2] - b[0]) * (b[3] - b[1]) - inter)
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


def load_records(directory):
    raw = json.load(open(Path(directory) / "records.json"))
    if isinstance(raw, dict):
        return raw
    return {row["sample_id"]: row for row in raw}


def evidence_tokens(trace):
    found = []
    for turn in trace.get("conversations", []):
        if turn.get("from") != "user":
            continue
        text = turn.get("value") or ""
        if not text.lstrip().startswith("{"):
            continue
        try:
            token = json.loads(text)
        except Exception:
            continue
        if isinstance(token, dict) and token.get("candidate_regions"):
            found.append(token)
    return found


def candidate_info(trace, expert, mask_info):
    best = None
    for token in evidence_tokens(trace):
        if token.get("expert") != expert:
            continue
        for cand in token.get("candidate_regions") or []:
            bbox = cand.get("bbox_normalized_1000")
            if not (isinstance(bbox, list) and len(bbox) == 4):
                continue
            iou = iou_regions([{"bbox": bbox}], mask_info)
            if best is None or iou > best["iou"]:
                best = {"iou": round(iou, 4), "bbox": bbox,
                        "mean_response": cand.get("mean_response"),
                        "reliability": cand.get("reliability"),
                        "candidate_id": cand.get("candidate_id")}
    return best


def verdicts(trace):
    out = []
    for turn in trace.get("conversations", []):
        if turn.get("from") != "gpt":
            continue
        text = turn.get("value") or ""
        match = re.search(r"<verdict>(.*?)</verdict>", text, re.S)
        if not match:
            continue
        try:
            value = json.loads(match.group(1))
        except Exception:
            continue
        out.append(value)
    return out


def verdict_before_pim(trace):
    previous = None
    for turn in trace.get("conversations", []):
        if turn.get("from") != "gpt":
            continue
        text = turn.get("value") or ""
        if "<call_pim>" in text:
            return previous
        match = re.search(r"<verdict>(.*?)</verdict>", text, re.S)
        if match:
            try:
                previous = json.loads(match.group(1))
            except Exception:
                pass
    return None


def load_arm(directory, sample_map):
    records = load_records(directory)
    rows = {}
    for sid, sample in sample_map.items():
        record = records[sid]
        trace = json.load(open(record["trace_path"]))
        final = trace.get("final_verdict") or {}
        verdict = final.get("verdict") or record.get("verdict") or "Uncertain"
        local = (final.get("local_manipulation")
                 or record.get("local_manipulation") or "Uncertain")
        order = record.get("executed_order") or []
        status = (record.get("inference_status")
                  or final.get("inference_status") or "")
        timed_out = bool(record.get("timed_out") or status == "timeout")
        failed = bool(record.get("inference_failed") or status == "failed")
        format_failure = bool(
            record.get("halting_reason") == "format_failure"
            or status == "format_failure"
            or (record.get("halting_reason") and "format" in str(
                record.get("halting_reason"))))
        model_abstain = (verdict == "Uncertain" and not timed_out
                         and not failed and not format_failure)
        mask_info = mask_data(sample)
        final_iou = (iou_regions(final.get("suspicious_regions"), mask_info)
                     if sample["local_manipulation"] == "Tampered" else None)
        trufor = record.get("trufor_score")
        pim = record.get("pim_map_stats") or {}
        pim_peak = pim.get("anomaly_peak")
        pim_frac = pim.get("high_response_fraction")
        strong = bool(
            (isinstance(trufor, (int, float)) and trufor >= 0.6)
            or (isinstance(pim_peak, (int, float)) and pim_peak >= 0.8
                and isinstance(pim_frac, (int, float)) and pim_frac >= 0.005))
        local_called = bool(set(order) & LOCAL)
        candidates = {}
        best = None
        for expert in order:
            if expert not in LOCAL:
                continue
            info = candidate_info(trace, expert, mask_info)
            candidates[expert] = info
            if info and (best is None or info["iou"] > best["iou"]):
                info = dict(info)
                info["expert"] = expert
                best = info
        checks = record.get("last_check_checks") or []
        conflict_checks = [
            row for row in checks
            if "local_tampered_overall_not_fake" in (row.get("issues") or [])]
        pre_pim = verdict_before_pim(trace) if "pim" in order else None
        rows[sid] = {
            "sample_id": sid,
            "dataset": sample["dataset"],
            "truth": sample["label"],
            "truth_local": sample["local_manipulation"],
            "verdict": verdict,
            "local": local,
            "certainty": final.get("certainty"),
            "order": order,
            "path": "→".join(order) or "—",
            "first_tool": order[0] if order else None,
            "pim_first": bool(order and order[0] == "pim"),
            "pim_called": "pim" in order,
            "pim_review": ("pim" in order and "trufor" in order
                           and order.index("pim") > order.index("trufor")),
            "trufor_after_pim": ("trufor" in order and "pim" in order
                                 and order.index("trufor") > order.index("pim")),
            "both_local": LOCAL.issubset(set(order)),
            "calls": int(record.get("expert_calls") or len(order)),
            "turns": int(record.get("model_turns") or 0),
            "elapsed": float(record.get("elapsed_s") or 0),
            "timed_out": timed_out,
            "inference_failed": failed,
            "format_failure": format_failure,
            "model_abstain": model_abstain,
            "local_called": local_called,
            "local_coverage": local_called,
            "final_iou": round(final_iou, 4) if isinstance(
                final_iou, (int, float)) else None,
            "best_candidate": best,
            "candidates": candidates,
            "best_candidate_iou": best["iou"] if best else None,
            "strong": strong,
            "trufor_score": trufor,
            "pim_peak": pim_peak,
            "pim_fraction": pim_frac,
            "conflict": bool(local == "Tampered" and verdict != "Fake"),
            "conflict_checks": conflict_checks,
            "pre_pim": pre_pim,
            "final": final,
            "report": final.get("report") or record.get("report") or "",
            "trace_path": record["trace_path"],
        }
    return rows


def subset_metrics(rows):
    values = list(rows.values())
    real = [r for r in values if r["truth"] == "Real"]
    edited = [r for r in values if r["truth_local"] == "Tampered"]
    unedited = [r for r in values if r["truth_local"] != "Tampered"]
    ious = [r["final_iou"] for r in edited
            if isinstance(r["final_iou"], (int, float))]
    return {
        "n": len(values),
        "correct": sum(r["verdict"] == r["truth"] for r in values),
        "abstain": sum(r["verdict"] == "Uncertain" for r in values),
        "model_abstain": sum(r["model_abstain"] for r in values),
        "timeout": sum(r["timed_out"] for r in values),
        "inference_failed": sum(r["inference_failed"] for r in values),
        "format_failure": sum(r["format_failure"] for r in values),
        "real_n": len(real),
        "real_correct": sum(r["verdict"] == "Real" for r in real),
        "real_fp": sum(r["verdict"] == "Fake" for r in real),
        "real_abstain": sum(r["verdict"] == "Uncertain" for r in real),
        "fake_n": len(values) - len(real),
        "fake_detected": sum(r["truth"] == "Fake" and r["verdict"] == "Fake"
                             for r in values),
        "edited_n": len(edited),
        "local_tampered": sum(r["local"] == "Tampered" for r in edited),
        "local_not": sum(r["local"] == "Not tampered" for r in edited),
        "local_abstain": sum(r["local"] == "Uncertain" for r in edited),
        "local_fp": sum(r["local"] == "Tampered" for r in unedited),
        "iou": round(statistics.mean(ious), 4) if ious else None,
        "calls": sum(r["calls"] for r in values),
        "mean_calls": (round(statistics.mean([r["calls"] for r in values]), 2)
                       if values else None),
        "turns": sum(r["turns"] for r in values),
        "elapsed": round(sum(r["elapsed"] for r in values), 1),
        "mean_elapsed": (round(statistics.mean(
            [r["elapsed"] for r in values]), 1) if values else None),
        "local_coverage": sum(r["local_coverage"] for r in values),
        "coverage_edited": sum(r["local_coverage"] for r in edited),
        "coverage_unedited": sum(r["local_coverage"] for r in unedited),
        "pim_calls": sum(r["pim_called"] for r in values),
        "pim_first": sum(r["pim_first"] for r in values),
        "pim_review": sum(r["pim_review"] for r in values),
        "both_local": sum(r["both_local"] for r in values),
        "conflict_final": sum(r["conflict"] for r in values),
        "conflict_checked": sum(bool(r["conflict_checks"]) for r in values),
    }


def miss_type(row):
    if row["truth_local"] != "Tampered" or row["local"] == "Tampered":
        return "adopted" if row["local"] == "Tampered" else None
    if not row["local_called"]:
        return "not_called"
    best = row["best_candidate_iou"]
    if best is None or best < 0.1:
        return "expert_not_localized"
    if best >= 0.3 and row["strong"]:
        return "localized_strong_not_adopted"
    return "localized_but_weak"


def fmt(value):
    return "—" if value is None else str(value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--a-dir", required=True)
    parser.add_argument("--c-dir", required=True)
    parser.add_argument("--samples", default="/tmp/samples_60_abs.json")
    parser.add_argument("--rep16", default="/tmp/samples_rep16.json")
    parser.add_argument("--old-c16", default=None)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    sample_map = {x["sample_id"]: x
                  for x in json.load(open(args.samples))["samples"]}
    rep_ids = {x["sample_id"]
               for x in json.load(open(args.rep16))["samples"]}
    a = load_arm(args.a_dir, sample_map)
    c = load_arm(args.c_dir, sample_map)
    a_rep = {k: v for k, v in a.items() if k in rep_ids}
    c_rep = {k: v for k, v in c.items() if k in rep_ids}
    a_other = {k: v for k, v in a.items() if k not in rep_ids}
    c_other = {k: v for k, v in c.items() if k not in rep_ids}
    old_c16 = None
    c16_changes = []
    if args.old_c16:
        old_c16 = load_arm(args.old_c16, {k: v for k, v in sample_map.items()
                                         if k in rep_ids})
        for sid in sorted(rep_ids):
            ov, nv = old_c16[sid], c[sid]
            if (ov["verdict"], ov["local"]) != (nv["verdict"], nv["local"]):
                c16_changes.append({
                    "sample_id": sid,
                    "truth": nv["truth"],
                    "truth_local": nv["truth_local"],
                    "old_verdict": ov["verdict"], "old_local": ov["local"],
                    "new_verdict": nv["verdict"], "new_local": nv["local"],
                    "old_path": ov["path"], "new_path": nv["path"],
                    "old_iou": ov["final_iou"], "new_iou": nv["final_iou"],
                })
    payload = {
        "schema": "full60_c_eval/1",
        "n": len(sample_map),
        "a_metrics": subset_metrics(a),
        "c_metrics": subset_metrics(c),
        "a_rep16": subset_metrics(a_rep),
        "c_rep16": subset_metrics(c_rep),
        "a_other44": subset_metrics(a_other),
        "c_other44": subset_metrics(c_other),
        "old_c16": subset_metrics(old_c16) if old_c16 else None,
        "c16_reproduction_changes": c16_changes,
        "miss_types": collections.Counter(
            miss_type(r) for r in c.values()
            if r["truth_local"] == "Tampered"),
        "pim_review_cases": [],
        "pim_first_cases": [],
        "conflict_cases": [],
        "errors": [],
        "per_image": [],
    }
    for sid, sample in sample_map.items():
        av, cv = a[sid], c[sid]
        payload["per_image"].append({
            "sample_id": sid,
            "dataset": sample["dataset"],
            "truth": sample["label"],
            "truth_local": sample["local_manipulation"],
            "a_verdict": av["verdict"], "a_local": av["local"],
            "a_iou": av["final_iou"], "a_path": av["path"],
            "a_calls": av["calls"], "a_elapsed": av["elapsed"],
            "c_verdict": cv["verdict"], "c_local": cv["local"],
            "c_iou": cv["final_iou"], "c_path": cv["path"],
            "c_calls": cv["calls"], "c_elapsed": cv["elapsed"],
            "c_turns": cv["turns"],
            "c_best_candidate_iou": cv["best_candidate_iou"],
            "c_strong": cv["strong"],
            "c_miss_type": miss_type(cv),
            "c_conflict": cv["conflict"],
            "c_report": cv["report"],
            "c_trace": cv["trace_path"],
        })
        if cv["pim_first"]:
            payload["pim_first_cases"].append({
                "sample_id": sid,
                "truth": sample["label"],
                "truth_local": sample["local_manipulation"],
                "order": cv["path"],
                "final_verdict": cv["verdict"],
                "final_local": cv["local"],
                "trufor_candidate": cv["candidates"].get("trufor"),
                "pim_candidate": cv["candidates"].get("pim"),
                "pim_peak": cv["pim_peak"],
                "pim_fraction": cv["pim_fraction"],
                "final_iou": cv["final_iou"],
                "report": cv["report"],
                "trace": cv["trace_path"],
            })
        if cv["pim_review"]:
            pre = cv["pre_pim"] or {}
            payload["pim_review_cases"].append({
                "sample_id": sid,
                "truth": sample["label"],
                "truth_local": sample["local_manipulation"],
                "order": cv["path"],
                "pre_pim_verdict": pre.get("verdict"),
                "pre_pim_local": pre.get("local_manipulation"),
                "final_verdict": cv["verdict"],
                "final_local": cv["local"],
                "trufor_candidate": cv["candidates"].get("trufor"),
                "pim_candidate": cv["candidates"].get("pim"),
                "pim_peak": cv["pim_peak"],
                "pim_fraction": cv["pim_fraction"],
                "final_iou": cv["final_iou"],
                "report": cv["report"],
                "trace": cv["trace_path"],
            })
        if cv["conflict"] or cv["conflict_checks"]:
            payload["conflict_cases"].append({
                "sample_id": sid,
                "truth": sample["label"],
                "truth_local": sample["local_manipulation"],
                "final_verdict": cv["verdict"],
                "final_local": cv["local"],
                "final_conflict": cv["conflict"],
                "checks": cv["conflict_checks"],
                "report": cv["report"],
                "trace": cv["trace_path"],
            })
        if (cv["timed_out"] or cv["inference_failed"]
                or cv["format_failure"] or cv["model_abstain"]):
            payload["errors"].append({
                "sample_id": sid,
                "verdict": cv["verdict"], "local": cv["local"],
                "timed_out": cv["timed_out"],
                "inference_failed": cv["inference_failed"],
                "format_failure": cv["format_failure"],
                "model_abstain": cv["model_abstain"],
                "path": cv["path"], "elapsed": cv["elapsed"],
                "report": cv["report"], "trace": cv["trace_path"],
            })
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    json.dump(payload, open(out / "report.json", "w"),
              ensure_ascii=False, indent=1, default=lambda o: dict(o))
    rows = payload["per_image"]
    changed = [r for r in rows
               if (r["a_verdict"], r["a_local"]) != (r["c_verdict"], r["c_local"])]
    lines = [
        "# §14.115 C full-60 evaluation",
        "",
        "## Aggregate (A §14.113.4 vs C §14.115)",
        "",
        "| metric | A | C |", "|---|---:|---:|",
    ]
    for label, key in [
        ("overall correct /60", "correct"), ("abstain", "abstain"),
        ("model abstain", "model_abstain"), ("timeout", "timeout"),
        ("inference failed", "inference_failed"),
        ("format failure", "format_failure"),
        ("real correct /24", "real_correct"), ("real FP", "real_fp"),
        ("fake detected /36", "fake_detected"),
        ("local Tampered /18", "local_tampered"),
        ("local Not /18", "local_not"),
        ("local abstain /18", "local_abstain"),
        ("local FP /42", "local_fp"), ("IoU", "iou"),
        ("calls", "calls"), ("turns", "turns"),
        ("local coverage /60", "local_coverage"),
        ("coverage edited /18", "coverage_edited"),
        ("coverage unedited /42", "coverage_unedited"),
        ("PIM calls", "pim_calls"), ("PIM first", "pim_first"),
        ("PIM review", "pim_review"),
        ("local T / overall non-Fake", "conflict_final"),
        ("elapsed s", "elapsed"),
    ]:
        lines.append(f"| {label} | {fmt(payload['a_metrics'][key])} | "
                     f"{fmt(payload['c_metrics'][key])} |")
    lines += ["", "## 16 representative vs other 44", "",
              "| metric | A 16 | C 16 | A 44 | C 44 |",
              "|---|---:|---:|---:|---:|"]
    for label, key in [
        ("overall correct", "correct"), ("abstain", "abstain"),
        ("real correct", "real_correct"), ("real FP", "real_fp"),
        ("fake detected", "fake_detected"),
        ("local Tampered", "local_tampered"),
        ("local abstain", "local_abstain"), ("local FP", "local_fp"),
        ("IoU", "iou"), ("calls", "calls"), ("elapsed s", "elapsed"),
        ("local coverage", "local_coverage"),
        ("PIM calls", "pim_calls"),
    ]:
        lines.append(
            f"| {label} | {fmt(payload['a_rep16'][key])} | "
            f"{fmt(payload['c_rep16'][key])} | "
            f"{fmt(payload['a_other44'][key])} | "
            f"{fmt(payload['c_other44'][key])} |")
    if old_c16:
        lines += ["", "## Old §14.115 C 16 vs new full-60 16 subset", "",
                  "| metric | old C16 | new C16 |", "|---|---:|---:|"]
        for label, key in [
            ("overall correct", "correct"), ("abstain", "abstain"),
            ("real correct", "real_correct"), ("real FP", "real_fp"),
            ("fake detected", "fake_detected"),
            ("local Tampered", "local_tampered"),
            ("local abstain", "local_abstain"), ("local FP", "local_fp"),
            ("IoU", "iou"), ("calls", "calls"), ("turns", "turns"),
            ("elapsed s", "elapsed"), ("local coverage", "local_coverage"),
            ("PIM calls", "pim_calls"),
        ]:
            lines.append(f"| {label} | {fmt(payload['old_c16'][key])} | "
                         f"{fmt(payload['c_rep16'][key])} |")
        if c16_changes:
            lines += ["", "| new-vs-old sample | truth | old | new |",
                      "|---|---|---|---|"]
            for r in c16_changes:
                lines.append(
                    f"| `{r['sample_id']}` | {r['truth']}/{r['truth_local']} | "
                    f"{r['old_verdict']}/{r['old_local']} | "
                    f"{r['new_verdict']}/{r['new_local']} |")
        else:
            lines += ["", "No verdict/local changes in the 16 representative samples."]
    lines += ["", "## Changed images", "",
              "| sample | truth | A | C | C path | C calls | C miss |",
              "|---|---|---|---|---|---:|---|"]
    for r in changed:
        lines.append(
            f"| `{r['sample_id']}` | {r['truth']}/{r['truth_local']} | "
            f"{r['a_verdict']}/{r['a_local']} | "
            f"{r['c_verdict']}/{r['c_local']} | {r['c_path']} | "
            f"{r['c_calls']} | {r['c_miss_type'] or '—'} |")
    lines += ["", "## Edited-image miss types", "",
              "| type | count | samples |", "|---|---:|---|"]
    grouped = collections.defaultdict(list)
    for r in rows:
        if r["truth_local"] == "Tampered":
            grouped[r["c_miss_type"]].append(r["sample_id"])
    for key, ids in sorted(grouped.items()):
        lines.append(f"| {key} | {len(ids)} | {', '.join(ids)} |")
    lines += ["", "## PIM review cases", "",
              "| sample | order | before | after | PIM candidate | PIM peak/frac | final IoU |",
              "|---|---|---|---|---|---|---:|"]
    for r in payload["pim_review_cases"]:
        lines.append(
            f"| `{r['sample_id']}` | {r['order']} | "
            f"{r['pre_pim_verdict']}/{r['pre_pim_local']} | "
            f"{r['final_verdict']}/{r['final_local']} | "
            f"{json.dumps(r['pim_candidate'], ensure_ascii=False)} | "
            f"{r['pim_peak']}/{r['pim_fraction']} | "
            f"{fmt(r['final_iou'])} |")
    lines += ["", "## PIM first cases", "",
              "| sample | order | final | PIM candidate | TruFor candidate | final IoU |",
              "|---|---|---|---|---|---:|"]
    for r in payload["pim_first_cases"]:
        lines.append(
            f"| `{r['sample_id']}` | {r['order']} | "
            f"{r['final_verdict']}/{r['final_local']} | "
            f"{json.dumps(r['pim_candidate'], ensure_ascii=False)} | "
            f"{json.dumps(r['trufor_candidate'], ensure_ascii=False)} | "
            f"{fmt(r['final_iou'])} |")
    lines += ["", "## Local-T / overall-non-Fake checks", "",
              "| sample | final | conflict | check turns |",
              "|---|---|---|---|"]
    for r in payload["conflict_cases"]:
        checks = "; ".join(
            f"turn={x.get('turn')} after={x.get('after_check')} "
            f"tool={x.get('called_tool')}" for x in r["checks"])
        lines.append(f"| `{r['sample_id']}` | {r['final_verdict']}/"
                     f"{r['final_local']} | {r['final_conflict']} | {checks} |")
    lines += ["", "## Errors / abstention", "",
              "| sample | verdict/local | timeout | failed | format | model abstain |",
              "|---|---|---|---|---|---|"]
    for r in payload["errors"]:
        lines.append(
            f"| `{r['sample_id']}` | {r['verdict']}/{r['local']} | "
            f"{r['timed_out']} | {r['inference_failed']} | "
            f"{r['format_failure']} | {r['model_abstain']} |")
    lines += ["", "## Full per-image comparison", "",
              "See `per_image.md` / `per_image.csv`; edited-image details are in "
              "`edited_cases.md`, PIM reviews in `pim_review.md`, and conflicts "
              "in `conflicts.md`."]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    columns = ["sample_id", "dataset", "truth", "truth_local",
               "a_verdict", "a_local", "a_iou", "a_path", "a_calls",
               "c_verdict", "c_local", "c_iou", "c_path", "c_calls",
               "c_turns", "c_best_candidate_iou", "c_strong",
               "c_miss_type", "c_conflict", "c_elapsed"]
    with open(out / "per_image.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key) for key in columns})
    pm = ["# Per-image comparison (60)", "",
          "| sample | truth | A | C | C path | C calls | A IoU | C IoU | best cand IoU | miss |",
          "|---|---|---|---|---|---:|---:|---:|---:|---|"]
    for row in rows:
        pm.append(
            f"| `{row['sample_id']}` | {row['truth']}/{row['truth_local']} | "
            f"{row['a_verdict']}/{row['a_local']} | "
            f"{row['c_verdict']}/{row['c_local']} | {row['c_path']} | "
            f"{row['c_calls']} | {fmt(row['a_iou'])} | {fmt(row['c_iou'])} | "
            f"{fmt(row['c_best_candidate_iou'])} | {row['c_miss_type'] or '—'} |")
    (out / "per_image.md").write_text("\n".join(pm) + "\n", encoding="utf-8")

    ec = ["# Edited-image cases", "",
          "| sample | truth | A | C | C path | local experts | best candidate | strong | final IoU | miss |",
          "|---|---|---|---|---|---|---|---|---:|---|"]
    for row in rows:
        if row["truth_local"] != "Tampered":
            continue
        crow = c[row["sample_id"]]
        cand = crow["candidates"]
        parts = []
        for expert in ("trufor", "pim"):
            info = cand.get(expert)
            if info:
                parts.append(
                    f"{expert}: iou={info['iou']} bbox={info['bbox']} "
                    f"resp={info.get('mean_response')} rel={info.get('reliability')}")
            elif expert in crow["order"]:
                parts.append(f"{expert}: no candidate")
        ec.append(
            f"| `{row['sample_id']}` | {row['truth']}/{row['truth_local']} | "
            f"{row['a_verdict']}/{row['a_local']} | "
            f"{row['c_verdict']}/{row['c_local']} | {row['c_path']} | "
            f"{', '.join(x for x in crow['order'] if x in LOCAL) or '—'} | "
            f"{'; '.join(parts) or '—'} | {crow['strong']} | "
            f"{fmt(row['c_iou'])} | {row['c_miss_type']} |")
    (out / "edited_cases.md").write_text("\n".join(ec) + "\n", encoding="utf-8")

    pim = ["# PIM review cases", ""]
    for item in payload["pim_review_cases"]:
        pim += [f"## {item['sample_id']}", "",
                f"- truth: {item['truth']}/{item['truth_local']}",
                f"- order: {item['order']}",
                f"- before PIM: {item['pre_pim_verdict']}/{item['pre_pim_local']}",
                f"- final: {item['final_verdict']}/{item['final_local']}",
                f"- TruFor candidate: {json.dumps(item.get('trufor_candidate'), ensure_ascii=False)}",
                f"- PIM candidate: {json.dumps(item.get('pim_candidate'), ensure_ascii=False)}",
                f"- PIM peak/fraction: {item.get('pim_peak')}/{item.get('pim_fraction')}",
                f"- final IoU: {fmt(item.get('final_iou'))}",
                f"- report: {item.get('report')}",
                f"- trace: `{item.get('trace')}`", ""]
    (out / "pim_review.md").write_text("\n".join(pim) + "\n", encoding="utf-8")
    pf = ["# PIM first cases", ""]
    for item in payload["pim_first_cases"]:
        pf += [f"## {item['sample_id']}", "",
               f"- truth: {item['truth']}/{item['truth_local']}",
               f"- order: {item['order']}",
               f"- final: {item['final_verdict']}/{item['final_local']}",
               f"- TruFor candidate: {json.dumps(item.get('trufor_candidate'), ensure_ascii=False)}",
               f"- PIM candidate: {json.dumps(item.get('pim_candidate'), ensure_ascii=False)}",
               f"- PIM peak/fraction: {item.get('pim_peak')}/{item.get('pim_fraction')}",
               f"- final IoU: {fmt(item.get('final_iou'))}",
               f"- report: {item.get('report')}",
               f"- trace: `{item.get('trace')}`", ""]
    (out / "pim_first.md").write_text("\n".join(pf) + "\n", encoding="utf-8")

    cf = ["# Local-T / overall-non-Fake checks", ""]
    for item in payload["conflict_cases"]:
        cf += [f"## {item['sample_id']}", "",
               f"- truth: {item['truth']}/{item['truth_local']}",
               f"- final: {item['final_verdict']}/{item['final_local']}",
               f"- final conflict: {item['final_conflict']}",
               f"- checks: {json.dumps(item['checks'], ensure_ascii=False)}",
               f"- report: {item.get('report')}",
               f"- trace: `{item.get('trace')}`", ""]
    (out / "conflicts.md").write_text("\n".join(cf) + "\n", encoding="utf-8")
    print("\n".join(lines[:40]))


if __name__ == "__main__":
    main()
