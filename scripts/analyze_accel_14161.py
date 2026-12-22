#!/usr/bin/env python3
"""§14.161: analyze deep 60-image A(Transformers serial) vs B(vLLM c4) vs C(vLLM c6).

Supports:
  --phase A1|A2|B1|B2|C1|C2 : write phase statistics after one 30-image batch.
  (default)                  : aggregate all 60 images x 3 groups, compute
    accuracy/localization/call-path/LAST CHECK/synthesis/performance/diff/
    consistency metrics, write per-image CSV/JSON, changed cases, summary.json.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_accel_14157 import classify_change, score_accuracy  # noqa: E402
from analyze_accel_14158 import call_path_metrics, category_of, overall_metrics  # noqa: E402
from eval200_14142_common import mask_data, regions_iou  # noqa: E402

EXP = ROOT / "sft_data/inference_acceleration_14161_20261220"
OUT = EXP / "analysis"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
PHASES = [
    ("A1", "A", "A_serial/batch1", "samples_batch1.json"),
    ("A2", "A", "A_serial/batch2", "samples_batch2.json"),
    ("B1", "B", "B_vllm_c4/batch1", "samples_batch1.json"),
    ("B2", "B", "B_vllm_c4/batch2", "samples_batch2.json"),
    ("C1", "C", "C_vllm_c6/batch1", "samples_batch1.json"),
    ("C2", "C", "C_vllm_c6/batch2", "samples_batch2.json"),
]
PHASE_MAP = {p[0]: p for p in PHASES}
GROUP_PHASES = {"A": ["A1", "A2"], "B": ["B1", "B2"], "C": ["C1", "C2"]}
GROUP_DIRS = {"A": "A_serial", "B": "B_vllm_c4", "C": "C_vllm_c6"}
GROUP_LABELS = {
    "A": "A Transformers 原始串行（48GB重跑）",
    "B": "B vLLM 并发4 + Prefix Cache",
    "C": "C vLLM 并发6 + Prefix Cache",
}


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def load_jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def rnd(v, nd=3):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    return round(float(v), nd)


def fmt(v, nd=2):
    if v is None:
        return "N/A"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, int):
        return str(v)
    return f"{float(v):.{nd}f}"


def mean(vals):
    xs = [float(v) for v in vals if v is not None]
    return round(sum(xs) / len(xs), 4) if xs else None


def pct(vals, q):
    xs = sorted(float(v) for v in vals if v is not None)
    if not xs:
        return None
    if len(xs) == 1:
        return xs[0]
    pos = q * (len(xs) - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return xs[lo]
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def normalize_tool(value):
    s = str(value or "")
    if s in ("probe", "probe_dino_expert"):
        return "probe"
    if s in ("trufor", "trufor_expert"):
        return "trufor"
    if s in ("pim", "pim_expert"):
        return "pim"
    return s


def _trace(rec):
    tp = rec.get("trace_path") if rec else None
    if not tp:
        return None
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def _trace_evidence(trace):
    out = defaultdict(list)
    for e in (trace or {}).get("evidence_chain") or []:
        tool = normalize_tool(e.get("call_id") or e.get("source") or "")
        out[tool].append((e.get("support"), e.get("raw_metric")))
    return dict(out)


def _evidence_compare(a_trace, b_trace):
    ea = _trace_evidence(a_trace)
    eb = _trace_evidence(b_trace)
    common = sorted(set(ea) & set(eb))
    mism = []
    compared = 0
    for tool in common:
        sa = sorted(ea[tool], key=lambda z: (str(z[0]), str(z[1])))
        sb = sorted(eb[tool], key=lambda z: (str(z[0]), str(z[1])))
        if len(sa) != len(sb):
            mism.append({"tool": tool, "reason": "count_diff", "a_n": len(sa), "b_n": len(sb)})
            continue
        for i, (xa, xb) in enumerate(zip(sa, sb)):
            compared += 1
            diff = None
            if isinstance(xa[1], (int, float)) and isinstance(xb[1], (int, float)):
                diff = abs(float(xa[1]) - float(xb[1]))
            if xa[0] != xb[0] or (diff is not None and diff > 1e-6):
                mism.append({"tool": tool, "index": i, "a": xa, "b": xb, "abs_diff": diff})
    return {
        "common_tools": common,
        "only_a": sorted(set(ea) - set(eb)),
        "only_b": sorted(set(eb) - set(ea)),
        "compared_tokens": compared,
        "mismatches": mism,
        "consistent_common": len(mism) == 0,
    }


def _sha16_tensor(t):
    b = t.detach().cpu().contiguous()
    if b.dtype in (torch.bfloat16, torch.float16):
        b = b.view(torch.uint16)
    return hashlib.sha256(np.ascontiguousarray(b.numpy()).tobytes()).hexdigest()[:16]


def _first_hashes_from_trace(rec, processor, cache):
    sid = rec["sample_id"]
    if sid in cache:
        return cache[sid]
    trace = _trace(rec)
    mcs = (trace or {}).get("metadata", {}).get("model_calls") or []
    if not mcs:
        cache[sid] = None
        return None
    prompt = mcs[0].get("prompt_text") or ""
    img_path = Path(rec["path"])
    if not img_path.is_absolute():
        img_path = ROOT / img_path
    try:
        img = Image.open(img_path).convert("RGB")
        inp = processor(text=[prompt], images=[img], return_tensors="pt")
    except Exception as exc:  # noqa: BLE001
        cache[sid] = {"error": str(exc)}
        return cache[sid]
    out = {
        "prompt_sha16": hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16],
        "input_tokens": int(inp["input_ids"].shape[1]),
        "image_tokens": int((inp["input_ids"] == 151655).sum()),
        "input_ids_sha16": _sha16_tensor(inp["input_ids"]),
        "pixel_values_sha16": (_sha16_tensor(inp["pixel_values"])
                               if inp.get("pixel_values") is not None else None),
        "image_grid_thw_sha16": (_sha16_tensor(inp["image_grid_thw"])
                                 if inp.get("image_grid_thw") is not None else None),
        "mm_token_type_ids_sha16": (_sha16_tensor(inp["mm_token_type_ids"])
                                    if inp.get("mm_token_type_ids") is not None else None),
    }
    cache[sid] = out
    return out


def _first_call_event(perf_calls, sid):
    for ev in perf_calls:
        if (ev.get("schema") == "perf_call_14156/1"
                and ev.get("session_id") == sid
                and ev.get("kind") == "investigation"
                and int(ev.get("call_index") or 0) == 1
                and int(ev.get("attempt") or 0) == 0):
            return ev
    return None


def _metric_delta(before, after, needle=""):
    if not before or not after:
        return {}
    mb = before.get("metrics") or {}
    ma = after.get("metrics") or {}
    keys = sorted(set(k for k in list(mb) + list(ma)
                      if needle in k and not k.endswith("_created")
                      and not k.endswith("_bucket")))
    out = {}
    for k in keys:
        vb = mb.get(k, 0.0)
        va = ma.get(k, 0.0)
        out[k] = {"before": vb, "after": va, "delta": round(va - vb, 4)}
    return out


def _parse_vllm_log_stats(log_path: Path):
    if log_path is None or not log_path.exists():
        return None
    kv, run, wait, hit = [], [], [], []
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.search(r"Running:\s*(\d+)\s*reqs,\s*Waiting:\s*(\d+)\s*reqs,\s*"
                      r"GPU KV cache usage:\s*([0-9.]+)%,\s*Prefix cache hit rate:\s*([0-9.]+)%",
                      line)
        if m:
            run.append(int(m.group(1)))
            wait.append(int(m.group(2)))
            kv.append(float(m.group(3)))
            hit.append(float(m.group(4)))
    if not kv:
        return {"n_periodic_lines": 0}
    return {
        "n_periodic_lines": len(kv),
        "kv_cache_usage_pct_max": max(kv),
        "kv_cache_usage_pct_mean": round(sum(kv) / len(kv), 3),
        "running_max": max(run),
        "running_mean_logged": round(sum(run) / len(run), 3),
        "waiting_max": max(wait),
        "prefix_cache_hit_rate_pct_last": hit[-1],
        "prefix_cache_hit_rate_pct_mean": round(sum(hit) / len(hit), 3),
    }


def _local_info(records, samples, traces):
    byid = {r["sample_id"]: r for r in records}
    out = {}
    for s in samples:
        sid = s["sample_id"]
        r = byid.get(sid)
        ltruth = s.get("local_manipulation")
        local = r.get("local_manipulation") if r else None
        verdict = r.get("verdict") if r else None
        truth = s.get("label")
        trace = traces.get(sid)
        ev_tools = set(_trace_evidence(trace).keys()) if trace else set()
        order = [normalize_tool(x) for x in (r.get("executed_order") or [])] if r else []
        measured = bool(ev_tools & {"trufor", "pim"}) or any(t in ("trufor", "pim") for t in order)
        if r is not None:
            if r.get("trufor_score") is not None or r.get("pim_called"):
                measured = True
        out[sid] = {
            "truth_overall": truth,
            "truth_local": ltruth,
            "verdict": verdict,
            "local": local,
            "overall_ok": bool(r is not None and verdict == truth),
            "overall_abstain": bool(verdict == "Uncertain"),
            "local_ok": bool(r is not None and local == ltruth),
            "local_abstain": bool(local == "Uncertain"),
            "local_invalid": bool(local not in ("Tampered", "Not tampered", "Uncertain")),
            "local_measured": measured,
            "local_measure_tools": sorted(ev_tools & {"trufor", "pim"}),
            "executed_order": order,
            "record_present": r is not None,
        }
    return out


def local_metrics(per_local, sample_ids):
    sids = list(sample_ids)
    n = len(sids)
    correct = abstain = invalid = 0
    edited_n = unedited_n = 0
    tp = fn = fn_nottampered = fp = tn = 0
    abs_ed = abs_uned = 0
    measured_n = 0
    measured_correct = 0
    measured_edited = measured_unedited = 0
    measured_correct_edited = measured_correct_unedited = 0
    both = 0
    for sid in sids:
        x = per_local[sid]
        tr = x["truth_local"]
        loc = x["local"]
        ok = bool(x["record_present"] and loc == tr)
        correct += int(ok)
        abstain += int(x["record_present"] and loc == "Uncertain")
        invalid += int(x["record_present"] and x["local_invalid"])
        both += int(x["overall_ok"] and ok)
        if x["local_measured"]:
            measured_n += 1
            measured_correct += int(ok)
        if tr == "Tampered":
            edited_n += 1
            tp += int(loc == "Tampered")
            fn += int(loc != "Tampered")
            fn_nottampered += int(loc == "Not tampered")
            abs_ed += int(loc == "Uncertain")
            if x["local_measured"]:
                measured_edited += 1
                measured_correct_edited += int(ok)
        else:
            unedited_n += 1
            fp += int(loc == "Tampered")
            tn += int(loc == "Not tampered")
            abs_uned += int(loc == "Uncertain")
            if x["local_measured"]:
                measured_unedited += 1
                measured_correct_unedited += int(ok)
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / edited_n if edited_n else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and (precision + recall) > 0 else None)
    return {
        "n": n,
        "local_correct": correct,
        "local_accuracy": rnd(correct / n, 4) if n else None,
        "local_abstain": abstain,
        "local_abstain_rate": rnd(abstain / n, 4) if n else None,
        "local_invalid": invalid,
        "local_tp": tp,
        "local_fn": fn,
        "local_fn_not_tampered": fn_nottampered,
        "local_fp": fp,
        "local_tn": tn,
        "edited_n": edited_n,
        "unedited_n": unedited_n,
        "local_detection_tp": tp,
        "local_detection_rate": rnd(tp / edited_n, 4) if edited_n else None,
        "local_edited_abstain": abs_ed,
        "local_edited_abstain_rate": rnd(abs_ed / edited_n, 4) if edited_n else None,
        "local_fp_rate": rnd(fp / unedited_n, 4) if unedited_n else None,
        "local_unedited_abstain": abs_uned,
        "local_unedited_abstain_rate": rnd(abs_uned / unedited_n, 4) if unedited_n else None,
        "local_precision": rnd(precision, 4),
        "local_recall": rnd(recall, 4),
        "local_f1": rnd(f1, 4),
        "local_measured_n": measured_n,
        "local_measure_coverage": rnd(measured_n / n, 4) if n else None,
        "local_correct_among_measured": measured_correct,
        "local_accuracy_among_measured": rnd(measured_correct / measured_n, 4) if measured_n else None,
        "local_measured_edited_n": measured_edited,
        "local_measured_unedited_n": measured_unedited,
        "local_measured_coverage_edited": rnd(measured_edited / edited_n, 4) if edited_n else None,
        "local_measured_coverage_unedited": rnd(measured_unedited / unedited_n, 4) if unedited_n else None,
        "local_accuracy_among_measured_edited": rnd(measured_correct_edited / measured_edited, 4) if measured_edited else None,
        "local_accuracy_among_measured_unedited": rnd(measured_correct_unedited / measured_unedited, 4) if measured_unedited else None,
        "both_correct": both,
        "both_correct_rate": rnd(both / n, 4) if n else None,
    }


def spatial_metrics(records, samples, per_local):
    byid = {r["sample_id"]: r for r in records}
    edited = [s for s in samples if s.get("local_manipulation") == "Tampered"]
    all_iou_b, all_iou_m, all_hit = [], [], 0
    has_mask_edited = 0
    by_local = defaultdict(lambda: {"n": 0, "with_region_n": 0, "bbox_count": 0,
                                    "iou_b": [], "iou_m": [], "hits": 0,
                                    "both_region_iou_b": [], "both_region_iou_m": []})
    unedited_unc_with_region = []
    per_sample = {}
    for s in edited:
        sid = s["sample_id"]
        rec = byid.get(sid) or {}
        mask = mask_data(s)
        regions = rec.get("suspicious_regions") or []
        local_label = per_local.get(sid, {}).get("local") or rec.get("local_manipulation")
        bucket = by_local[str(local_label)]
        bucket["n"] += 1
        bucket["bbox_count"] += len(regions)
        if regions:
            bucket["with_region_n"] += 1
        info = {"local": local_label, "has_region": bool(regions),
                "bbox_count": len(regions)}
        if mask is not None:
            has_mask_edited += 1
            ri = regions_iou(regions, mask) if regions else {"iou_bbox": 0.0, "iou_mask": 0.0, "hit": False}
            b = float(ri.get("iou_bbox") or 0.0)
            m = float(ri.get("iou_mask") or 0.0)
            hit = bool(ri.get("hit"))
            info.update({"iou_bbox": rnd(b, 4), "iou_mask": rnd(m, 4), "hit": hit})
            all_iou_b.append(b)
            all_iou_m.append(m)
            all_hit += int(hit and bool(regions))
            bucket["iou_b"].append(b)
            bucket["iou_m"].append(m)
            bucket["hits"] += int(hit and bool(regions))
            if regions:
                bucket["both_region_iou_b"].append(b)
                bucket["both_region_iou_m"].append(m)
        per_sample[sid] = info
    for s in samples:
        if s.get("local_manipulation") == "Tampered":
            continue
        sid = s["sample_id"]
        rec = byid.get(sid) or {}
        regions = rec.get("suspicious_regions") or []
        if per_local.get(sid, {}).get("local") == "Uncertain" and regions:
            unedited_unc_with_region.append({"sample_id": sid, "bbox_count": len(regions)})

    def _bucket_summary(b):
        return {
            "n": b["n"],
            "with_region_n": b["with_region_n"],
            "bbox_count": b["bbox_count"],
            "iou_bbox_mean_zero_imputed": rnd(statistics.mean(b["iou_b"]), 4) if b["iou_b"] else None,
            "iou_mask_mean_zero_imputed": rnd(statistics.mean(b["iou_m"]), 4) if b["iou_m"] else None,
            "bbox_hit_rate": rnd(b["hits"] / max(1, len(b["iou_b"])), 4) if b["iou_b"] else None,
            "with_region_iou_bbox_mean": rnd(statistics.mean(b["both_region_iou_b"]), 4) if b["both_region_iou_b"] else None,
            "with_region_iou_mask_mean": rnd(statistics.mean(b["both_region_iou_m"]), 4) if b["both_region_iou_m"] else None,
        }
    return {
        "edited_n": len(edited),
        "edited_with_mask_n": has_mask_edited,
        "unified_all_edited_iou_bbox_mean_zero_imputed": rnd(statistics.mean(all_iou_b), 4) if all_iou_b else None,
        "unified_all_edited_iou_mask_mean_zero_imputed": rnd(statistics.mean(all_iou_m), 4) if all_iou_m else None,
        "unified_all_edited_bbox_hit_rate": rnd(all_hit / max(1, len(all_iou_b)), 4) if all_iou_b else None,
        "by_local_label_edited": {k: _bucket_summary(v) for k, v in sorted(by_local.items())},
        "true_tampered_localization": _bucket_summary(by_local.get("Tampered", {
            "n": 0, "with_region_n": 0, "bbox_count": 0, "iou_b": [], "iou_m": [],
            "hits": 0, "both_region_iou_b": [], "both_region_iou_m": []})),
        "uncertain_retained_edited": _bucket_summary(by_local.get("Uncertain", {
            "n": 0, "with_region_n": 0, "bbox_count": 0, "iou_b": [], "iou_m": [],
            "hits": 0, "both_region_iou_b": [], "both_region_iou_m": []})),
        "not_tampered_edited": _bucket_summary(by_local.get("Not tampered", {
            "n": 0, "with_region_n": 0, "bbox_count": 0, "iou_b": [], "iou_m": [],
            "hits": 0, "both_region_iou_b": [], "both_region_iou_m": []})),
        "unedited_uncertain_with_retained_regions_n": len(unedited_unc_with_region),
        "unedited_uncertain_with_retained_regions": unedited_unc_with_region[:20],
        "per_edited_sample": per_sample,
    }


def call_behavior_metrics(records, samples, traces, failures):
    cp = call_path_metrics(records, samples, failures)
    byid = {r["sample_id"]: r for r in records}
    distinct_dist = Counter()
    call_count_dist = Counter()
    pim_positions = Counter()
    pim_after_other = 0
    pim_after_trufor = 0
    pim_first = 0
    last_check_samples = 0
    last_check_total = 0
    last_check_kinds = Counter()
    last_check_after = Counter()
    last_check_called_tools = Counter()
    last_check_followup_samples = 0
    last_check_unresolved = 0
    verdict_validation_status = Counter()
    verdict_validation_failed = 0
    verdict_validation_local_downgrade = 0
    final_label_inconsistent = 0
    synth_status = Counter()
    synth_check_status = Counter()
    evidence_check_status = Counter()
    ev_finding_kinds = Counter()
    ev_finding_sources = Counter()
    ev_finding_examples = []
    synthesis_truncated = 0
    synthesis_failure_reasons = Counter()
    synth_gen_tokens = []
    synth_input_tokens = []
    synth_elapsed = []
    synth_retry_count = []
    synth_call_attempts = []
    frozen_preserved = 0
    evidence_chain_preserved = 0
    report_chars = []
    for s in samples:
        sid = s["sample_id"]
        r = byid.get(sid)
        if not r:
            continue
        order = [normalize_tool(x) for x in (r.get("executed_order") or [])]
        distinct = set(x for x in order if x in ("probe", "trufor", "pim"))
        distinct_dist[len(distinct)] += 1
        call_count_dist[len(order)] += 1
        for i, t in enumerate(order):
            if t == "pim":
                pim_positions[i + 1] += 1
                if i == 0:
                    pim_first += 1
                if i > 0:
                    pim_after_other += 1
                if "trufor" in order[:i]:
                    pim_after_trufor += 1
        lcc = r.get("last_check_checks") or []
        if lcc:
            last_check_samples += 1
        last_check_total += len(lcc)
        followup = False
        for c in lcc:
            last_check_kinds[str(c.get("kind"))] += 1
            last_check_after[str(c.get("after_check"))] += 1
            tool = c.get("called_tool")
            if tool:
                last_check_called_tools[normalize_tool(tool)] += 1
            if c.get("after_check") == "called" or tool:
                followup = True
        if followup:
            last_check_followup_samples += 1
        unres = r.get("last_check_unresolved") or []
        last_check_unresolved += len(unres)
        if r.get("verdict_validation_failed"):
            verdict_validation_failed += 1
        vv = r.get("verdict_validation") or {}
        verdict_validation_status[str(vv.get("status"))] += 1
        if vv.get("local_downgrade"):
            verdict_validation_local_downgrade += 1
        if str(r.get("local_manipulation") or "").lower() == "tampered" and r.get("verdict") != "Fake":
            final_label_inconsistent += 1
        synth_status[str(r.get("synthesis_status"))] += 1
        synthesis_truncated += int(bool(r.get("synthesis_truncated")))
        if r.get("synthesis_failure_reason"):
            synthesis_failure_reasons[str(r.get("synthesis_failure_reason"))] += 1
        if r.get("synthesis_generated_tokens") is not None:
            synth_gen_tokens.append(int(r.get("synthesis_generated_tokens")))
        if r.get("synthesis_input_tokens") is not None:
            synth_input_tokens.append(int(r.get("synthesis_input_tokens")))
        if r.get("synthesis_elapsed_s") is not None:
            synth_elapsed.append(float(r.get("synthesis_elapsed_s")))
        if r.get("synthesis_output_text"):
            report_chars.append(len(str(r.get("synthesis_output_text"))))
        tr = traces.get(sid) or {}
        fv = tr.get("final_verdict") or {}
        ind = fv.get("independent_synthesis") or {}
        if ind:
            if ind.get("retry_count") is not None:
                synth_retry_count.append(int(ind.get("retry_count")))
            if ind.get("call_attempts") is not None:
                synth_call_attempts.append(int(ind.get("call_attempts")))
            frozen_preserved += int(ind.get("frozen_fields_preserved") is True)
            evidence_chain_preserved += int(ind.get("evidence_chain_preserved") is True)
        sc = fv.get("synthesis_check")
        if isinstance(sc, dict):
            synth_check_status[str(sc.get("status") or sc.get("ok") or "present")] += 1
        elif sc is not None:
            synth_check_status[str(sc)] += 1
        ev = fv.get("evidence_check")
        if isinstance(ev, dict):
            evidence_check_status[str(ev.get("status"))] += 1
            for f in ev.get("findings") or []:
                ev_finding_kinds[str(f.get("kind"))] += 1
                ev_finding_sources[str(f.get("source"))] += 1
                if len(ev_finding_examples) < 50:
                    ev_finding_examples.append({
                        "sample_id": sid, "kind": f.get("kind"),
                        "source": f.get("source"), "field": f.get("field"),
                        "sentence": str(f.get("sentence") or "")[:240],
                        "why": str(f.get("why") or "")[:240],
                    })
        else:
            evidence_check_status[str(r.get("evidence_check_status"))] += 1
    cp.update({
        "distinct_expert_count_distribution": {str(k): v for k, v in sorted(distinct_dist.items())},
        "distinct_expert_1_n": distinct_dist.get(1, 0),
        "distinct_expert_2_n": distinct_dist.get(2, 0),
        "distinct_expert_3_n": distinct_dist.get(3, 0),
        "distinct_expert_1_rate": rnd(distinct_dist.get(1, 0) / 60, 4),
        "distinct_expert_2_rate": rnd(distinct_dist.get(2, 0) / 60, 4),
        "distinct_expert_3_rate": rnd(distinct_dist.get(3, 0) / 60, 4),
        "call_count_exact_distribution": {str(k): v for k, v in sorted(call_count_dist.items())},
        "pim_total_calls": cp["tool_calls"].get("pim", 0),
        "pim_first_n": pim_first,
        "pim_after_other_expert_n": pim_after_other,
        "pim_after_trufor_n": pim_after_trufor,
        "pim_position_counts": {str(k): v for k, v in sorted(pim_positions.items())},
        "last_check_samples_n": last_check_samples,
        "last_check_total_checks": last_check_total,
        "last_check_kind_counts": dict(last_check_kinds),
        "last_check_after_check_counts": dict(last_check_after),
        "last_check_called_tool_counts": dict(last_check_called_tools),
        "last_check_followup_samples_n": last_check_followup_samples,
        "last_check_unresolved_n": last_check_unresolved,
        "verdict_validation_failed_n": verdict_validation_failed,
        "verdict_validation_status_counts": dict(verdict_validation_status),
        "verdict_validation_local_downgrade_n": verdict_validation_local_downgrade,
        "final_label_inconsistent_n": final_label_inconsistent,
        "synthesis_status_counts": dict(synth_status),
        "synthesis_completed_n": synth_status.get("completed", 0),
        "synthesis_truncated_n": synthesis_truncated,
        "synthesis_failure_reason_counts": dict(synthesis_failure_reasons),
        "synthesis_generated_tokens_sum": sum(synth_gen_tokens) if synth_gen_tokens else None,
        "synthesis_generated_tokens_mean": mean(synth_gen_tokens),
        "synthesis_generated_tokens_p50": rnd(pct(synth_gen_tokens, .5), 3) if synth_gen_tokens else None,
        "synthesis_generated_tokens_max": max(synth_gen_tokens) if synth_gen_tokens else None,
        "synthesis_input_tokens_sum": sum(synth_input_tokens) if synth_input_tokens else None,
        "synthesis_elapsed_s_sum": rnd(sum(synth_elapsed), 3) if synth_elapsed else None,
        "synthesis_elapsed_s_mean": rnd(mean(synth_elapsed), 3) if synth_elapsed else None,
        "synthesis_retry_count_sum": sum(synth_retry_count) if synth_retry_count else None,
        "synthesis_call_attempts_sum": sum(synth_call_attempts) if synth_call_attempts else None,
        "synthesis_frozen_fields_preserved_n": frozen_preserved,
        "synthesis_evidence_chain_preserved_n": evidence_chain_preserved,
        "synthesis_check_status_counts": dict(synth_check_status),
        "evidence_check_status_counts": dict(evidence_check_status),
        "evidence_check_finding_kinds": dict(ev_finding_kinds),
        "evidence_check_finding_sources": dict(ev_finding_sources),
        "evidence_check_finding_examples": ev_finding_examples,
        "report_chars_mean": rnd(mean(report_chars), 1) if report_chars else None,
        "report_chars_min": min(report_chars) if report_chars else None,
        "report_chars_max": max(report_chars) if report_chars else None,
    })
    return cp


def _first_divergence(trace_a, trace_b):
    ma = (trace_a or {}).get("metadata", {}).get("model_calls") or []
    mb = (trace_b or {}).get("metadata", {}).get("model_calls") or []
    out = {
        "a_model_calls_n": len(ma), "b_model_calls_n": len(mb),
        "first_diff_call_index": None, "a_turn": None, "b_turn": None,
        "a_attempt": None, "b_attempt": None,
        "a_raw_len": None, "b_raw_len": None, "first_diff_char": None,
        "a_raw_head": None, "b_raw_head": None,
        "prompt_sha_equal": None, "input_stats_equal": None,
        "all_raw_equal": len(ma) == len(mb) and all(
            (x.get("raw_output") or "") == (y.get("raw_output") or "")
            for x, y in zip(ma, mb)),
        "classification": None,
    }
    for i in range(max(len(ma), len(mb))):
        if i >= len(ma) or i >= len(mb):
            out["first_diff_call_index"] = i
            x = ma[i] if i < len(ma) else {}
            y = mb[i] if i < len(mb) else {}
        else:
            x, y = ma[i], mb[i]
        ra = x.get("raw_output") or ""
        rb = y.get("raw_output") or ""
        if ra == rb and (x.get("valid") == y.get("valid")) and (x.get("format_error") == y.get("format_error")):
            continue
        diff_pos = None
        for j in range(min(len(ra), len(rb))):
            if ra[j] != rb[j]:
                diff_pos = j
                break
        if diff_pos is None and len(ra) != len(rb):
            diff_pos = min(len(ra), len(rb))
        out.update({
            "first_diff_call_index": i,
            "a_turn": x.get("turn"), "b_turn": y.get("turn"),
            "a_attempt": x.get("attempt"), "b_attempt": y.get("attempt"),
            "a_raw_len": len(ra), "b_raw_len": len(rb),
            "first_diff_char": diff_pos,
            "a_raw_head": ra[:260], "b_raw_head": rb[:260],
            "a_valid": x.get("valid"), "b_valid": y.get("valid"),
            "prompt_sha_equal": (x.get("prompt_sha256") == y.get("prompt_sha256"))
            if x.get("prompt_sha256") and y.get("prompt_sha256") else None,
            "input_stats_equal": (x.get("input_stats") == y.get("input_stats"))
            if x.get("input_stats") and y.get("input_stats") else None,
        })
        if out["prompt_sha_equal"] is False or out["input_stats_equal"] is False:
            out["classification"] = "first_call_prompt_or_input_stats_different"
        elif i == 0:
            out["classification"] = "first_model_call_output_divergence_with_equal_first_prompt"
        else:
            out["classification"] = f"output_divergence_at_call_{i}"
        break
    if out["first_diff_call_index"] is None:
        # raw outputs equal across all calls; maybe order/verdict differs
        out["classification"] = "raw_outputs_equal_but_behavior_diff_elsewhere"
    return out


def _classify_local_change(a, b, truth):
    if a == b:
        return None
    a_ok = a == truth
    b_ok = b == truth
    a_abs = a == "Uncertain"
    b_abs = b == "Uncertain"
    if a_abs and b_abs:
        return "abstain_to_abstain_change"
    if a_abs:
        return "abstain_to_correct" if b_ok else "abstain_to_error"
    if b_abs:
        return "correct_to_abstain" if a_ok else "error_to_abstain"
    if a_ok and not b_ok:
        return "correct_to_error"
    if not a_ok and b_ok:
        return "error_to_correct"
    return "wrong_to_wrong_label_change"


def _coord_boxes(rec):
    out = []
    for x in (rec or {}).get("suspicious_regions") or []:
        if isinstance(x, dict) and isinstance(x.get("bbox"), list):
            out.append(tuple(x["bbox"]))
    return tuple(out)


def _combine_batch_data(exp: Path, phases, samples):
    records, events, failures, metas, traces, gpu = [], [], [], [], {}, []
    for phase in phases:
        if phase not in PHASE_MAP:
            continue
        _, group, rel, _ = PHASE_MAP[phase]
        rd = exp / rel
        if not rd.exists():
            continue
        recs = load_json(rd / "records.json", []) or []
        records.extend(recs)
        events.extend(load_jsonl(rd / "perf_calls.jsonl"))
        failures.extend(load_json(rd / "failures.json", []) or [])
        metas.append((phase, group, load_json(rd / "run_meta.json", {}) or {}))
        gpu.extend(load_jsonl(rd / "gpu_samples.jsonl"))
        for r in recs:
            traces[r["sample_id"]] = _trace(r)
    return records, events, failures, metas, traces, gpu


def _prefix_stats(calls, group_meta):
    enabled = bool(group_meta.get("enable_prefix_caching")) if group_meta else False
    if not enabled:
        return None
    prompt_all = sum(int(c.get("input_tokens") or 0) for c in calls)
    reused_all = sum(int(c.get("vllm_cached_prompt_tokens") or 0) for c in calls)
    first_reused = sum(
        int(c.get("vllm_cached_prompt_tokens") or 0) for c in calls
        if c.get("kind") == "investigation" and int(c.get("call_index") or 0) == 1
        and int(c.get("attempt") or 0) == 0)
    first_prompt = sum(
        int(c.get("input_tokens") or 0) for c in calls
        if c.get("kind") == "investigation" and int(c.get("call_index") or 0) == 1
        and int(c.get("attempt") or 0) == 0)
    nonfirst_prompt = prompt_all - first_prompt
    nonfirst_reused = reused_all - first_reused
    return {
        "backend": "vllm_usage_prompt_tokens_details",
        "n_calls": len(calls),
        "reused_tokens": reused_all,
        "recomputed_tokens": prompt_all - reused_all,
        "prompt_tokens_total": prompt_all,
        "hit_ratio": round(reused_all / max(1, prompt_all), 4),
        "first_call_reused_tokens_total": first_reused,
        "first_call_prompt_tokens_total": first_prompt,
        "first_call_hit_ratio": round(first_reused / max(1, first_prompt), 4),
        "nonfirst_reused_tokens": nonfirst_reused,
        "nonfirst_prompt_tokens_total": nonfirst_prompt,
        "hit_ratio_non_first": round(nonfirst_reused / max(1, nonfirst_prompt), 4),
    }


def analyze_group(exp: Path, group: str, samples, traces=None):
    phases = GROUP_PHASES[group]
    records, events, failures, metas, combined_traces, gpu_samples = _combine_batch_data(exp, phases, samples)
    if traces is None:
        traces = combined_traces
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    gdir = exp / GROUP_DIRS[group]
    group_meta = load_json(gdir / "group_meta.json", {}) or {}
    is_vllm = group in ("B", "C")
    # timing
    batch_walls = [float(m.get("wall_elapsed_s") or 0) for _, _, m in metas]
    if is_vllm:
        cold_start = float(group_meta.get("cold_start_s") or 0)
        service_wall = float(group_meta.get("service_wall_s") or sum(batch_walls))
        total_wall = float(group_meta.get("total_wall_s") or (cold_start + service_wall))
        startup_s = cold_start
        steady_wall = service_wall
        model_load_s = cold_start
    else:
        total_wall = sum(batch_walls)
        model_load_s = 0.0
        seen_batches = set()
        for rec in records:
            b = rec.get("batch")
            if b in seen_batches:
                continue
            seen_batches.add(b)
            ml = (rec.get("runtime_meta") or {}).get("model_load_s")
            if ml is not None:
                model_load_s += float(ml)
        startup_s = model_load_s
        service_wall = total_wall
        steady_wall = max(0.0, total_wall - model_load_s)
        cold_start = None
    # session latencies
    raw_elapsed = [float(r.get("elapsed_s") or 0) for r in records]
    adjusted = list(raw_elapsed)
    if not is_vllm:
        # subtract per-batch one-time model load from first session of each batch
        seen_batch = set()
        for i, rec in enumerate(records):
            b = rec.get("batch")
            if b not in seen_batch and i < len(adjusted):
                seen_batch.add(b)
                ml = (rec.get("runtime_meta") or {}).get("model_load_s") or 0.0
                adjusted[i] = max(0.0, adjusted[i] - float(ml))
    # tokens / calls
    gen_tokens = sum(int(c.get("generated_tokens") or 0) for c in calls)
    in_tokens = sum(int(c.get("input_tokens") or 0) for c in calls)
    inv_calls = [c for c in calls if c.get("kind") == "investigation"]
    syn_calls = [c for c in calls if c.get("kind") == "synthesis"]
    ttfts = [float(c.get("ttft_s")) for c in calls if c.get("ttft_s") is not None]
    dec_rates = [float(c.get("decode_tokens_per_s")) for c in calls if c.get("decode_tokens_per_s") is not None]
    decode_sum = sum(float(c.get("decode_s") or 0) for c in calls if c.get("decode_s") is not None)
    ttft_sum = sum(float(c.get("ttft_s") or 0) for c in calls if c.get("ttft_s") is not None)
    vision_s = sum(float(c.get("vision_encoder_s") or 0) for c in calls if c.get("vision_encoder_s") is not None)
    vision_calls = [c.get("vision_encoder_calls") for c in calls if c.get("vision_encoder_calls") is not None]
    processor_s = sum(float(c.get("processor_s") or 0) for c in calls)
    expert_timings = [x for r in records for x in (r.get("expert_timings") or [])]
    # server aggregate deltas across batches
    server_agg = None
    server_prefix_summary = None
    mm_q = mm_h = preempt = None
    server_metrics_wall = None
    if is_vllm:
        keys = [
            "vllm:prompt_tokens_total", "vllm:generation_tokens_total",
            "vllm:request_success_total",
            "vllm:request_prefill_time_seconds_sum",
            "vllm:request_decode_time_seconds_sum",
            "vllm:request_queue_time_seconds_sum",
            "vllm:time_to_first_token_seconds_sum",
            "vllm:e2e_request_latency_seconds_sum",
            "vllm:prefix_cache_queries_total", "vllm:prefix_cache_hits_total",
            "vllm:mm_cache_queries_total", "vllm:mm_cache_hits_total",
            "vllm:num_preemptions_total",
        ]
        dsum = {k: 0.0 for k in keys}
        for _, _, m in metas:
            before = m.get("server_metrics_before") or {}
            after = m.get("server_metrics_after") or {}
            dm = _metric_delta(before, after, "")
            for k in keys:
                if k in dm:
                    dsum[k] += float(dm[k]["delta"] or 0.0)
        pt = dsum.get("vllm:prompt_tokens_total")
        gt = dsum.get("vllm:generation_tokens_total")
        pf = dsum.get("vllm:request_prefill_time_seconds_sum")
        dc = dsum.get("vllm:request_decode_time_seconds_sum")
        qs = dsum.get("vllm:request_queue_time_seconds_sum")
        sn = dsum.get("vllm:request_success_total")
        tt = dsum.get("vllm:time_to_first_token_seconds_sum")
        ee = dsum.get("vllm:e2e_request_latency_seconds_sum")
        server_agg = {
            "prompt_tokens_total": pt, "generation_tokens_total": gt,
            "request_success_total": sn,
            "request_prefill_time_sum_s": rnd(pf, 3),
            "request_decode_time_sum_s": rnd(dc, 3),
            "request_queue_time_sum_s": rnd(qs, 4),
            "time_to_first_token_sum_s": rnd(tt, 3),
            "e2e_request_latency_sum_s": rnd(ee, 3),
            "prefill_tokens_per_s_from_prefill_sum": rnd(pt / pf, 2) if pf else None,
            "decode_tokens_per_s_from_decode_sum": rnd(gt / dc, 2) if dc else None,
            "queue_time_mean_s": rnd(qs / sn, 4) if sn else None,
            "ttft_mean_s_server": rnd(tt / sn, 4) if sn else None,
            "e2e_latency_mean_s_server": rnd(ee / sn, 4) if sn else None,
            "prompt_tokens_per_wall_s": rnd(pt / service_wall, 2) if service_wall else None,
            "generation_tokens_per_wall_s": rnd(gt / service_wall, 2) if service_wall else None,
        }
        pq = dsum.get("vllm:prefix_cache_queries_total")
        ph = dsum.get("vllm:prefix_cache_hits_total")
        server_prefix_summary = {
            "queries_tokens": pq, "hit_tokens": ph,
            "recomputed_tokens_approx": rnd(pq - ph, 3) if pq and ph is not None else None,
            "hit_ratio_server": round(ph / pq, 4) if pq else None,
        }
        mm_q = dsum.get("vllm:mm_cache_queries_total")
        mm_h = dsum.get("vllm:mm_cache_hits_total")
        preempt = dsum.get("vllm:num_preemptions_total")
        # wall metrics from batch server_metrics_wall samples
        server_metrics_wall = {}
        # parse group log
    log_stats = _parse_vllm_log_stats(gdir / "vllm_server.log") if is_vllm else None
    # gpu combined
    util = [float(g.get("gpu_util_pct") or 0) for g in gpu_samples if g.get("gpu_util_pct") is not None]
    mem = [float(g.get("mem_used_mb") or 0) for g in gpu_samples if g.get("mem_used_mb") is not None]
    full_gpu = group_meta.get("gpu_summary_full_group") or {}
    if full_gpu.get("n"):
        gpu_util_mean = full_gpu.get("gpu_util_mean")
        gpu_util_max = full_gpu.get("gpu_util_max")
        gpu_mem_max = full_gpu.get("mem_used_mb_max")
    else:
        gpu_util_mean = rnd(statistics.mean(util), 2) if util else None
        gpu_util_max = max(util) if util else None
        gpu_mem_max = max(mem) if mem else None
    prefix_stats = _prefix_stats(calls, group_meta)
    # synthesis timing from records
    synth_elapsed_rec = [float(r.get("synthesis_elapsed_s")) for r in records if r.get("synthesis_elapsed_s") is not None]
    inv_elapsed_rec = [float(r.get("investigation_elapsed_s")) for r in records if r.get("investigation_elapsed_s") is not None]
    perf = {
        "n_records": len(records), "n_expected": len(samples), "n_failures": len(failures),
        "batch_walls_s": [rnd(x, 3) for x in batch_walls],
        "cold_start_s": rnd(cold_start, 3) if cold_start is not None else None,
        "startup_s": rnd(startup_s, 3),
        "model_load_s_sum": rnd(model_load_s, 3),
        "service_wall_s": rnd(service_wall, 3),
        "steady_wall_s": rnd(steady_wall, 3),
        "total_wall_s": rnd(total_wall, 3),
        "inter_batch_gap_s": group_meta.get("inter_batch_gap_s"),
        "images_per_hour_total_wall": rnd(len(samples) / (total_wall / 3600.0), 3) if total_wall else None,
        "images_per_hour_service_wall": rnd(len(samples) / (service_wall / 3600.0), 3) if service_wall else None,
        "amortized_wall_s_per_image": rnd(total_wall / max(1, len(samples)), 3) if total_wall else None,
        "amortized_service_s_per_image": rnd(service_wall / max(1, len(samples)), 3) if service_wall else None,
        "session_elapsed_mean_s": rnd(mean(adjusted), 4),
        "session_elapsed_p50_s": rnd(pct(adjusted, .5), 3),
        "session_elapsed_p95_s": rnd(pct(adjusted, .95), 3),
        "session_elapsed_max_s": rnd(max(adjusted), 3) if adjusted else None,
        "session_elapsed_raw_mean_s": rnd(mean(raw_elapsed), 4),
        "session_latency_note": "A first session per batch minus that batch's model_load_s; B/C session elapsed includes vLLM queue/batching; raw_mean provided",
        "total_input_tokens": in_tokens,
        "total_output_tokens": gen_tokens,
        "investigation_calls_n": len(inv_calls),
        "investigation_input_tokens_total": sum(int(c.get("input_tokens") or 0) for c in inv_calls),
        "investigation_generated_tokens_total": sum(int(c.get("generated_tokens") or 0) for c in inv_calls),
        "synthesis_calls_n": len(syn_calls),
        "synthesis_input_tokens_total": sum(int(c.get("input_tokens") or 0) for c in syn_calls),
        "synthesis_generated_tokens_total": sum(int(c.get("generated_tokens") or 0) for c in syn_calls),
        "synthesis_elapsed_total_s_sum": rnd(sum(synth_elapsed_rec), 3) if synth_elapsed_rec else None,
        "synthesis_elapsed_mean_s": rnd(mean(synth_elapsed_rec), 3) if synth_elapsed_rec else None,
        "investigation_elapsed_total_s_sum": rnd(sum(inv_elapsed_rec), 3) if inv_elapsed_rec else None,
        "mean_input_tokens_per_call": rnd(mean([c.get("input_tokens") for c in calls]), 3),
        "mean_output_tokens_per_call": rnd(mean([c.get("generated_tokens") for c in calls]), 3),
        "max_input_tokens_per_call": max((int(c.get("input_tokens") or 0) for c in calls), default=None),
        "max_output_tokens_per_call": max((int(c.get("generated_tokens") or 0) for c in calls), default=None),
        "gpu_generate_s_sum": rnd(ttft_sum + decode_sum, 3),
        "gpu_ttft_s_sum": rnd(ttft_sum, 3),
        "gpu_decode_window_s": rnd(decode_sum, 3),
        "gpu_decode_tokens_per_s": rnd(gen_tokens / decode_sum, 3) if decode_sum else None,
        "gpu_prefill_tokens_per_s_approx": rnd(in_tokens / ttft_sum, 1) if ttft_sum else None,
        "ttft_mean_s": rnd(mean(ttfts), 4),
        "ttft_p50_s": rnd(pct(ttfts, .5), 4),
        "ttft_p95_s": rnd(pct(ttfts, .95), 4),
        "decode_tokens_per_s_mean_call": rnd(mean(dec_rates), 3),
        "decode_tokens_per_s_median_call": rnd(pct(dec_rates, .5), 3),
        "vision_encoder_s_sum": rnd(vision_s, 4),
        "vision_encoder_calls_sum": sum(vision_calls) if vision_calls else None,
        "processor_s_sum": rnd(processor_s, 4),
        "image_attachments_total": sum(int(c.get("images_attached") or 0) for c in calls),
        "image_tokens_total": sum(int(c.get("image_tokens") or 0) for c in calls),
        "expert_timing_s_sum": rnd(sum(float(x.get("elapsed_s") or 0) for x in expert_timings), 4),
        "expert_wait_s_sum": rnd(sum(float(x.get("wait_s") or 0) for x in expert_timings), 4),
        "gpu_util_mean": gpu_util_mean,
        "gpu_util_max": gpu_util_max,
        "gpu_mem_used_mb_max": gpu_mem_max,
        "gpu_summary_full_group": full_gpu if full_gpu else {
            "n": len(gpu_samples),
            "gpu_util_mean": gpu_util_mean,
            "gpu_util_max": gpu_util_max,
            "mem_used_mb_max": gpu_mem_max,
        },
        "prefix_cache": prefix_stats,
        "vllm_server_metrics": ({
            "prefix_cache_summary": server_prefix_summary,
            "mm_cache_queries_delta": mm_q,
            "mm_cache_hits_delta": mm_h,
            "num_preemptions_delta": preempt,
            "server_aggregate": server_agg,
        } if is_vllm else None),
        "vllm_server_log_stats": log_stats,
        "long_tail_top5": sorted(
            [{"sample_id": r.get("sample_id"), "elapsed_s": r.get("elapsed_s"),
              "calls": r.get("expert_calls"), "turns": r.get("model_turns"),
              "verdict": r.get("verdict"), "local": r.get("local_manipulation")}
             for r in records],
            key=lambda x: float(x.get("elapsed_s") or 0), reverse=True)[:5],
    }
    # accuracy/localization
    acc = score_accuracy(records, samples)
    om = overall_metrics(records, samples)
    per_local = _local_info(records, samples, traces)
    lm = local_metrics(per_local, [s["sample_id"] for s in samples])
    spatial = spatial_metrics(records, samples, per_local)
    # dataset / category
    subset_metrics = {}
    for ds in ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench"):
        sub_samples = [s for s in samples if s.get("dataset") == ds]
        sids = [s["sample_id"] for s in sub_samples]
        if sub_samples:
            o = overall_metrics(records, sub_samples)
            l = local_metrics(per_local, sids)
            subset_metrics[ds] = {
                "n": len(sub_samples),
                "overall": {k: o.get(k) for k in ("correct", "accuracy_with_abstain_denominator", "abstain", "real_false_positive", "fake_missed_to_real", "fake_abstain")},
                "local": {k: l.get(k) for k in ("local_correct", "local_accuracy", "local_detection_tp", "local_tp", "local_fn", "local_fp", "local_abstain", "local_precision", "local_recall", "local_f1", "both_correct", "both_correct_rate")},
            }
    for cat in ("real_unedited", "whole_image_generated", "real_base_edited", "generated_base_edited"):
        sub_samples = [s for s in samples if category_of(s) == cat]
        sids = [s["sample_id"] for s in sub_samples]
        if sub_samples:
            o = overall_metrics(records, sub_samples)
            l = local_metrics(per_local, sids)
            subset_metrics[cat] = {
                "n": len(sub_samples),
                "overall": {k: o.get(k) for k in ("correct", "accuracy_with_abstain_denominator", "abstain", "real_false_positive", "fake_missed_to_real", "fake_abstain")},
                "local": {k: l.get(k) for k in ("local_correct", "local_accuracy", "local_detection_tp", "local_tp", "local_fn", "local_fp", "local_abstain", "local_precision", "local_recall", "local_f1", "both_correct", "both_correct_rate")},
            }
    calls_behavior = call_behavior_metrics(records, samples, traces, failures)
    # combine standard accuracy + overall metrics
    accuracy = dict(acc)
    accuracy.update({
        "overall_accuracy_with_abstain_denominator": om.get("accuracy_with_abstain_denominator"),
        "overall_balanced_accuracy": om.get("balanced_accuracy"),
        "overall_precision": om.get("precision"),
        "overall_recall": om.get("recall"),
        "overall_f1": om.get("f1"),
        "overall_real_false_positive": om.get("real_false_positive"),
        "overall_fake_missed_to_real": om.get("fake_missed_to_real"),
        "overall_fake_abstain": om.get("fake_abstain"),
        "overall_abstain": om.get("abstain"),
        "overall_abstain_rate": om.get("abstain_rate"),
        "overall_outcome_counts": om.get("outcome_counts"),
        "overall_prf_inputs": om.get("prf_inputs"),
        "overall_real_n": om.get("real_n"), "overall_real_correct": om.get("real_correct"),
        "overall_fake_n": om.get("fake_n"), "overall_fake_detected": om.get("fake_detected"),
        "determined_accuracy": om.get("determined_accuracy"),
    })
    return {
        "group": group, "label": GROUP_LABELS[group], "backend": "vllm_http" if is_vllm else "transformers",
        "runtime": "vllm_http" if is_vllm else "baseline",
        "concurrency": 1 if group == "A" else (4 if group == "B" else 6),
        "phases": phases, "group_meta": group_meta,
        "performance": perf, "accuracy": accuracy,
        "local_metrics": lm, "spatial": spatial,
        "calls": calls_behavior, "subsets": subset_metrics,
        "prefix_cache_enabled_flag": bool(group_meta.get("enable_prefix_caching")) if is_vllm else False,
        "records_count": len(records), "failures": failures,
        "_records": records, "_calls": calls, "_traces": traces, "_per_local": per_local,
    }


def analyze_phase(exp: Path, phase: str):
    if phase not in PHASE_MAP:
        raise SystemExit(f"unknown phase {phase}")
    _, group, rel, samples_file = PHASE_MAP[phase]
    rd = exp / rel
    samples = load_json(exp / samples_file, {}).get("samples", [])
    records = load_json(rd / "records.json", []) or []
    failures = load_json(rd / "failures.json", []) or []
    meta = load_json(rd / "run_meta.json", {}) or {}
    events = load_jsonl(rd / "perf_calls.jsonl")
    calls = [e for e in events if e.get("schema") == "perf_call_14156/1"]
    traces = {r["sample_id"]: _trace(r) for r in records}
    per_local = _local_info(records, samples, traces)
    lm = local_metrics(per_local, [s["sample_id"] for s in samples if s["sample_id"] in {r["sample_id"] for r in records}])
    om = overall_metrics(records, samples)
    cp = call_path_metrics(records, samples, failures)
    payload = {
        "schema": "inference_accel_161_phase_stats/1",
        "phase": phase, "group": group, "out_dir": rel,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "n_expected": len(samples), "n_records": len(records), "n_failures": len(failures),
        "wall_elapsed_s": meta.get("wall_elapsed_s"),
        "return_ok": len(records) == len(samples) and len(failures) == 0,
        "overall_correct": om.get("correct"), "overall_acc": om.get("accuracy_with_abstain_denominator"),
        "overall_abstain": om.get("abstain"),
        "local_correct": lm.get("local_correct"), "local_accuracy": lm.get("local_accuracy"),
        "local_tp": lm.get("local_tp"), "local_fp": lm.get("local_fp"), "local_abstain": lm.get("local_abstain"),
        "both_correct": lm.get("both_correct"),
        "tool_calls": cp.get("tool_calls"), "total_expert_calls": cp.get("total_expert_calls"),
        "model_turns_total": cp.get("model_turns_total"),
        "truncated_calls_total": cp.get("truncated_calls_total"),
        "format_retries_total": cp.get("format_retries_total"),
        "budget_exhausted_n": cp.get("budget_exhausted_n"),
        "synthesis_completed_n": sum(1 for r in records if r.get("synthesis_status") == "completed"),
        "total_input_tokens": sum(int(c.get("input_tokens") or 0) for c in calls),
        "total_output_tokens": sum(int(c.get("generated_tokens") or 0) for c in calls),
        "gpu_summary": meta.get("gpu_summary"),
        "server_startup_s": meta.get("server_startup_s"),
        "failures": failures[:5],
    }
    out = exp / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"phase_{phase}_stats.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [
        f"# §14.161 Phase {phase} ({group})",
        "",
        f"- records: {payload['n_records']}/{payload['n_expected']}, failures={payload['n_failures']}, ok={payload['return_ok']}",
        f"- wall_elapsed_s: {fmt(payload['wall_elapsed_s'], 2)}",
        f"- overall correct/acc/abstain: {payload['overall_correct']}/{payload['overall_acc']}/{payload['overall_abstain']}",
        f"- local correct/acc/TP/FP/abstain/both: {payload['local_correct']}/{payload['local_accuracy']}/{payload['local_tp']}/{payload['local_fp']}/{payload['local_abstain']}/{payload['both_correct']}",
        f"- tools: {payload['tool_calls']}, total={payload['total_expert_calls']}, turns={payload['model_turns_total']}",
        f"- trunc={payload['truncated_calls_total']}, retries={payload['format_retries_total']}, budget={payload['budget_exhausted_n']}, synthesis_completed={payload['synthesis_completed_n']}",
        f"- tokens in/out: {payload['total_input_tokens']}/{payload['total_output_tokens']}",
        f"- gpu: {json.dumps(payload['gpu_summary'], ensure_ascii=False)}",
    ]
    (out / f"phase_{phase}_stats.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"[phase {phase}] records={len(records)}/{len(samples)} ok={payload['return_ok']} wall={payload['wall_elapsed_s']}s")
    return payload


def build_input_consistency(groups, samples):
    from transformers import Qwen3VLProcessor
    processor = Qwen3VLProcessor.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
    cache = {}
    a = groups["A"]
    a_recs = {r["sample_id"]: r for r in a["_records"]}
    a_hashes = {}
    for s in samples:
        rec = a_recs.get(s["sample_id"])
        if rec:
            a_hashes[s["sample_id"]] = _first_hashes_from_trace(rec, processor, cache)
    out = {}
    for gname in ("B", "C"):
        g = groups[gname]
        recs = {r["sample_id"]: r for r in g["_records"]}
        perf = g["_calls"]
        counts = Counter()
        mismatches = []
        ev_stats = {"samples_with_common_tools": 0, "consistent": 0,
                    "mismatches": [], "only_a": [], "only_b": [],
                    "tool_set_differences": []}
        for s in samples:
            sid = s["sample_id"]
            ar = a_recs.get(sid)
            br = recs.get(sid)
            if not ar or not br:
                continue
            ah = a_hashes.get(sid) or {}
            at = _trace(ar)
            bt = _trace(br)
            amc = ((at or {}).get("metadata") or {}).get("model_calls") or []
            bmc = ((bt or {}).get("metadata") or {}).get("model_calls") or []
            if amc and bmc:
                if amc[0].get("prompt_sha256") == bmc[0].get("prompt_sha256"):
                    counts["first_prompt_sha_equal"] += 1
                else:
                    mismatches.append({"sample_id": sid, "field": "prompt_sha256",
                                       "a": amc[0].get("prompt_sha256"), "b": bmc[0].get("prompt_sha256")})
                ai = amc[0].get("input_stats") or {}
                bi = bmc[0].get("input_stats") or {}
                for key in ("input_tokens", "image_tokens", "pil_images_attached"):
                    if ai.get(key) == bi.get(key):
                        counts[f"first_{key}_equal"] += 1
                    else:
                        mismatches.append({"sample_id": sid, "field": key, "a": ai.get(key), "b": bi.get(key)})
            ev = _first_call_event(perf, sid)
            if ev:
                ih = ev.get("input_hashes") or {}
                for key in ("input_ids_sha16", "pixel_values_sha16", "image_grid_thw_sha16", "mm_token_type_ids_sha16"):
                    if ih.get(key) and ah.get(key):
                        if ih[key] == ah[key]:
                            counts[f"first_{key}_equal"] += 1
                        else:
                            mismatches.append({"sample_id": sid, "field": key, "a": ah.get(key), "b": ih.get(key)})
                if ev.get("prompt_tokens_match_local") is False:
                    mismatches.append({"sample_id": sid, "field": "vllm_prompt_tokens",
                                       "local": ev.get("input_tokens"), "server": ev.get("vllm_prompt_tokens")})
            ec = _evidence_compare(at, bt)
            if ec["only_a"] or ec["only_b"]:
                ev_stats["tool_set_differences"].append({"sample_id": sid, "only_a": ec["only_a"], "only_b": ec["only_b"]})
            if ec["common_tools"]:
                ev_stats["samples_with_common_tools"] += 1
                if ec["consistent_common"]:
                    ev_stats["consistent"] += 1
                else:
                    ev_stats["mismatches"].append({"sample_id": sid, **ec})
            else:
                ev_stats["only_a"].append({"sample_id": sid, "only_a": ec["only_a"]})
                ev_stats["only_b"].append({"sample_id": sid, "only_b": ec["only_b"]})
        pcs = [c for c in perf if c.get("schema") == "perf_call_14156/1"]
        vm = [c.get("prompt_tokens_match_local") for c in pcs]
        out[gname] = {
            "first_call_checks": dict(counts),
            "mismatches": mismatches,
            "evidence_consistency": ev_stats,
            "vllm_prompt_tokens_match_local_true": sum(x is True for x in vm),
            "vllm_prompt_tokens_match_local_false": sum(x is False for x in vm),
            "vllm_prompt_tokens_match_local_unknown": sum(x is None for x in vm),
        }
    # B vs C direct first prompt/input checks
    b_recs = {r["sample_id"]: r for r in groups["B"]["_records"]}
    c_recs = {r["sample_id"]: r for r in groups["C"]["_records"]}
    bc = Counter()
    for s in samples:
        br, cr = b_recs.get(s["sample_id"]), c_recs.get(s["sample_id"])
        if not br or not cr:
            continue
        bt, ct = _trace(br), _trace(cr)
        bm = ((bt or {}).get("metadata") or {}).get("model_calls") or []
        cm = ((ct or {}).get("metadata") or {}).get("model_calls") or []
        if bm and cm:
            if bm[0].get("prompt_sha256") == cm[0].get("prompt_sha256"):
                bc["first_prompt_sha_equal"] += 1
            if bm[0].get("input_stats") == cm[0].get("input_stats"):
                bc["first_input_stats_equal"] += 1
        ec = _evidence_compare(bt, ct)
        if ec["common_tools"] and ec["consistent_common"]:
            bc["evidence_common_consistent"] += 1
    out["B_vs_C"] = dict(bc)
    return out, a_hashes


def _group_pair_changes(recs_a, recs_b, samples, traces_a, traces_b, pair_name):
    bya = {r["sample_id"]: r for r in recs_a}
    byb = {r["sample_id"]: r for r in recs_b}
    changes = []
    summary = Counter()
    for s in samples:
        sid = s["sample_id"]
        ra, rb = bya.get(sid), byb.get(sid)
        if not ra or not rb:
            continue
        va, vb = ra.get("verdict"), rb.get("verdict")
        la, lb = ra.get("local_manipulation"), rb.get("local_manipulation")
        oa = [normalize_tool(x) for x in (ra.get("executed_order") or [])]
        ob = [normalize_tool(x) for x in (rb.get("executed_order") or [])]
        box_a, box_b = _coord_boxes(ra), _coord_boxes(rb)
        item = {"sample_id": sid, "pair": pair_name,
                "truth_overall": s.get("label"), "truth_local": s.get("local_manipulation"),
                "a_verdict": va, "b_verdict": vb,
                "a_local": la, "b_local": lb,
                "a_order": oa, "b_order": ob,
                "a_turns": ra.get("model_turns"), "b_turns": rb.get("model_turns"),
                "a_bboxes": ra.get("suspicious_regions"), "b_bboxes": rb.get("suspicious_regions"),
                "a_evidence_check": ra.get("evidence_check_status"), "b_evidence_check": rb.get("evidence_check_status"),
                "a_synthesis_status": ra.get("synthesis_status"), "b_synthesis_status": rb.get("synthesis_status"),
                "overall_changed": va != vb,
                "overall_change_class": classify_change(va, vb, s.get("label")) if va != vb else None,
                "local_changed": la != lb,
                "local_change_class": _classify_local_change(la, lb, s.get("local_manipulation")) if la != lb else None,
                "edited_tampered_lost": bool(s.get("local_manipulation") == "Tampered" and la == "Tampered" and lb != "Tampered"),
                "unedited_new_fp": bool(s.get("local_manipulation") != "Tampered" and la != "Tampered" and lb == "Tampered"),
                "expert_order_changed": oa != ob,
                "expert_count_changed": len(oa) != len(ob),
                "bbox_changed": box_a != box_b,
                "first_divergence": _first_divergence(traces_a.get(sid), traces_b.get(sid)),
                "a_evidence": _trace_evidence(traces_a.get(sid)),
                "b_evidence": _trace_evidence(traces_b.get(sid)),
                "a_final_report": ra.get("report"),
                "b_final_report": rb.get("report"),
                "a_synthesis": ra.get("synthesis"),
                "b_synthesis": rb.get("synthesis"),
                "a_synthesis_check": ((traces_a.get(sid) or {}).get("final_verdict") or {}).get("synthesis_check"),
                "b_synthesis_check": ((traces_b.get(sid) or {}).get("final_verdict") or {}).get("synthesis_check"),
                "a_evidence_check_detail": ((traces_a.get(sid) or {}).get("final_verdict") or {}).get("evidence_check"),
                "b_evidence_check_detail": ((traces_b.get(sid) or {}).get("final_verdict") or {}).get("evidence_check")}
        if va != vb:
            summary["overall_label_changed"] += 1
        if la != lb:
            summary["local_label_changed"] += 1
        if item["edited_tampered_lost"]:
            summary["edited_tampered_lost"] += 1
        if item["unedited_new_fp"]:
            summary["unedited_new_fp"] += 1
        if oa != ob:
            summary["expert_order_changed"] += 1
        if len(oa) != len(ob):
            summary["expert_count_changed"] += 1
        if box_a != box_b:
            summary["bbox_changed"] += 1
        if (va != vb or la != lb or oa != ob or box_a != box_b):
            changes.append(item)
    return changes, dict(summary)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", type=Path, default=EXP)
    parser.add_argument("--phase", default=None)
    args = parser.parse_args()
    exp = args.exp.resolve()
    if args.phase:
        analyze_phase(exp, args.phase)
        return 0
    samples = load_json(exp / "samples_60.json", {}).get("samples", [])
    if len(samples) != 60:
        raise SystemExit(f"bad samples: {len(samples)}")
    groups = {}
    for g in ("A", "B", "C"):
        print(f"analyze group {g}", flush=True)
        groups[g] = analyze_group(exp, g, samples)
    # input/evidence consistency
    print("input consistency", flush=True)
    consistency, a_hashes = build_input_consistency(groups, samples)
    # per-image rows and pair changes
    rows = []
    for s in samples:
        sid = s["sample_id"]
        row = {"sample_id": sid, "dataset": s.get("dataset"), "class": s.get("class"),
               "category": category_of(s), "truth_label": s.get("label"),
               "truth_local": s.get("local_manipulation")}
        for g in ("A", "B", "C"):
            rec = next((r for r in groups[g]["_records"] if r["sample_id"] == sid), {})
            row[f"{g}_verdict"] = rec.get("verdict")
            row[f"{g}_local"] = rec.get("local_manipulation")
            row[f"{g}_order"] = ",".join(normalize_tool(x) for x in (rec.get("executed_order") or []))
            row[f"{g}_expert_calls"] = rec.get("expert_calls")
            row[f"{g}_turns"] = rec.get("model_turns")
            row[f"{g}_format_retries"] = rec.get("format_retries")
            row[f"{g}_truncated_calls"] = rec.get("truncated_calls")
            row[f"{g}_budget_exhausted"] = "budget" in str(rec.get("halting_reason") or "").lower()
            row[f"{g}_verdict_validation_failed"] = rec.get("verdict_validation_failed")
            row[f"{g}_evidence_check"] = rec.get("evidence_check_status")
            row[f"{g}_synthesis_status"] = rec.get("synthesis_status")
            row[f"{g}_elapsed_s"] = rec.get("elapsed_s")
            row[f"{g}_input_tokens"] = rec.get("input_tokens")
            row[f"{g}_generated_tokens"] = rec.get("generated_tokens")
            row[f"{g}_synthesis_elapsed_s"] = rec.get("synthesis_elapsed_s")
            row[f"{g}_synthesis_generated_tokens"] = rec.get("synthesis_generated_tokens")
            row[f"{g}_bboxes"] = rec.get("suspicious_regions")
        rows.append(row)
    pairs = {}
    for pa, pb, name in (("A", "B", "A_vs_B"), ("A", "C", "A_vs_C"), ("B", "C", "B_vs_C")):
        changes, csum = _group_pair_changes(
            groups[pa]["_records"], groups[pb]["_records"], samples,
            groups[pa]["_traces"], groups[pb]["_traces"], name)
        pairs[name] = {"summary": csum, "changed_n": len(changes), "changed_samples": changes}
    # write outputs
    out = exp / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    groups_public = {}
    for g, data in groups.items():
        pub = {k: v for k, v in data.items() if not k.startswith("_")}
        pub["input_consistency_vs_A"] = consistency.get(g) if g != "A" else None
        groups_public[g] = pub
    summary = {
        "schema": "inference_accel_161_analysis/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "samples_n": len(samples),
        "groups": groups_public,
        "pairs": {k: {"summary": v["summary"], "changed_n": v["changed_n"]} for k, v in pairs.items()},
        "input_consistency": consistency,
        "per_image_file": "per_image.json/csv",
        "changed_cases_file": "changed_cases.json",
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "per_image.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    with (out / "per_image.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
                        for k, v in r.items()})
    (out / "changed_cases.json").write_text(json.dumps(pairs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out / 'summary.json'}, per_image.json/csv, changed_cases.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
