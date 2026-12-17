#!/usr/bin/env python3
"""§14.142 seven-group locked 200-image analysis.

Reads the experiment directory produced by run_experts200_14142.py and
run_agent200_14142.py, computes all five metric sections, per-batch and
cumulative summaries, paired McNemar tests, §14.112 historical comparison and
writes summary.json / per_image.csv / report.md / analysis.md / cases.md plus
PROGRESS.md.  Masks and truth are used offline only.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.eval200_14142_common import (  # noqa: E402
    DATASETS, EXPERIMENT_DIR, GROUPS, HIGH, bbox_iou, mask_data,
    now_iso, regions_iou,
)

EXP_GROUPS = list(GROUPS)
OVERALL_GROUPS = ["A_probe", "D_fixed_dual", "E_fixed_triple", "F_fast",
                  "G_auto_deep"]
LOCAL_GROUPS = ["B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple",
                "G_auto_deep"]
AGENT_GROUPS = ["D_fixed_dual", "E_fixed_triple", "F_fast", "G_auto_deep"]
GROUP_LABELS = {
    "A_probe": "A PROBE 单专家",
    "B_trufor": "B TruFor 单专家",
    "C_pim": "C PIM 单专家",
    "D_fixed_dual": "D 固定双专家深判",
    "E_fixed_triple": "E 固定三专家深判",
    "F_fast": "F 自主快判",
    "G_auto_deep": "G 自主深判",
}
ABSTAIN_LABELS = {"Uncertain", None, "", "N/A"}

# Optional reuse of the §14.141 synthesis audit helpers.
try:
    from analyze_14141_synthesis import (  # noqa: E402
        _allowed_measurements, _findings_for_synthesis, _value_supported,
        NUM_RE, BBOX_RE, PERCENT_RE)
    from compare_synthesis_v2_14141 import _natural_jargon  # noqa: E402
    from compare_synthesis_v3_14141 import _semantic_checks  # noqa: E402
    SYNTH_HELPERS = True
except Exception:  # noqa: BLE001
    SYNTH_HELPERS = False

    def _natural_jargon(text):
        return {}

    def _semantic_checks(text, record, trace):
        return {}


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict]:
    out = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


def _load_records(path: Path) -> dict[str, dict]:
    if path.exists():
        payload = _read_json(path)
        if isinstance(payload, dict):
            payload = payload.get("records") or []
        return {r["sample_id"]: r for r in payload if r.get("sample_id")}
    jl = path.with_suffix(".jsonl")
    if jl.exists():
        return {r["sample_id"]: r for r in _read_jsonl(jl)
                if r.get("sample_id")}
    return {}


def _stats(values: list[float]) -> dict:
    vals = [float(v) for v in values if isinstance(v, (int, float))
            and not isinstance(v, bool) and math.isfinite(float(v))]
    if not vals:
        return {"n": 0, "mean": None, "median": None, "p95": None,
                "min": None, "max": None, "total": 0.0}
    arr = sorted(vals)
    p95 = arr[min(len(arr) - 1, int(math.ceil(0.95 * len(arr))) - 1)]
    return {
        "n": len(arr),
        "mean": round(statistics.mean(arr), 4),
        "median": round(statistics.median(arr), 4),
        "p95": round(p95, 4),
        "min": round(arr[0], 4),
        "max": round(arr[-1], 4),
        "total": round(sum(arr), 3),
    }


def _quantile(values, q):
    vals = sorted(float(v) for v in values
                  if isinstance(v, (int, float)) and not isinstance(v, bool))
    if not vals:
        return None
    if len(vals) == 1:
        return round(vals[0], 4)
    pos = (len(vals) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return round(vals[lo], 4)
    return round(vals[lo] + (vals[hi] - vals[lo]) * (pos - lo), 4)


def _auroc(labels: list[bool], scores: list[float]) -> float | None:
    pairs = [(bool(y), float(s)) for y, s in zip(labels, scores)
             if isinstance(s, (int, float)) and not isinstance(s, bool)]
    if not pairs:
        return None
    n_pos = sum(y for y, _ in pairs)
    n_neg = len(pairs) - n_pos
    if n_pos == 0 or n_neg == 0:
        return None
    ordered = sorted(pairs, key=lambda x: x[1])
    rank_sum = 0.0
    i = 0
    while i < len(ordered):
        j = i
        while j + 1 < len(ordered) and ordered[j + 1][1] == ordered[i][1]:
            j += 1
        avg_rank = (i + 1 + j + 1) / 2.0
        for k in range(i, j + 1):
            if ordered[k][0]:
                rank_sum += avg_rank
        i = j + 1
    return round((rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg), 4)


def _average_precision(labels: list[bool], scores: list[float]) -> float | None:
    pairs = [(bool(y), float(s)) for y, s in zip(labels, scores)
             if isinstance(s, (int, float)) and not isinstance(s, bool)]
    positives = sum(y for y, _ in pairs)
    if not pairs or positives == 0:
        return None
    pairs.sort(key=lambda x: x[1], reverse=True)
    tp = fp = 0
    prev_recall = 0.0
    ap = 0.0
    for idx, (y, s) in enumerate(pairs):
        if idx + 1 < len(pairs) and pairs[idx + 1][1] == s:
            continue
        group = pairs[:idx + 1]
        tp = sum(1 for yy, _ in group if yy)
        fp = len(group) - tp
        recall = tp / positives
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        ap += (recall - prev_recall) * precision
        prev_recall = recall
    return round(ap, 4)


def _score_distribution(values: list[float]) -> dict:
    vals = [float(v) for v in values if isinstance(v, (int, float))
            and not isinstance(v, bool)]
    if not vals:
        return {"n": 0}
    return {
        "n": len(vals),
        "mean": round(statistics.mean(vals), 4),
        "median": round(statistics.median(vals), 4),
        "std": round(statistics.pstdev(vals), 4),
        "min": round(min(vals), 4),
        "max": round(max(vals), 4),
        "p10": _quantile(vals, 0.10),
        "p25": _quantile(vals, 0.25),
        "p75": _quantile(vals, 0.75),
        "p90": _quantile(vals, 0.90),
    }


def _prf(tp: int, fp: int, fn: int, tn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None
          and (precision + recall) > 0 else None)
    tpr = recall
    tnr = tn / (tn + fp) if (tn + fp) else None
    balanced = ((tpr or 0.0) + (tnr or 0.0)) / 2 if (
        tpr is not None and tnr is not None) else None
    return {
        "precision": round(precision, 4) if precision is not None else None,
        "recall": round(recall, 4) if recall is not None else None,
        "f1": round(f1, 4) if f1 is not None else None,
        "balanced_accuracy": round(balanced, 4)
        if balanced is not None else None,
    }


def _is_abstain_overall(entry: dict) -> bool:
    return entry.get("verdict") in ABSTAIN_LABELS or not entry.get("available")


def _is_abstain_local(entry: dict) -> bool:
    return entry.get("local") in ABSTAIN_LABELS


def _overall_metrics(rows: list[dict], group: str) -> dict:
    entries = [(r, r["groups"].get(group)) for r in rows
               if r["groups"].get(group) and
               r["groups"][group].get("available")]
    n = len(entries)
    base = {"applicable": group in OVERALL_GROUPS, "n": n,
            "n_scope": len(rows), "n_available": n,
            "n_missing": len(rows) - n}
    if group not in OVERALL_GROUPS:
        base.update({"status": "N/A",
                     "reason": "该组没有总体真假判定（B/C 为单专家局部/异常响应口径）"})
        return base
    if n == 0:
        base.update({"status": "not_run"})
        return base
    correct = abstain = real_fp = fake_detected = 0
    real_n = fake_n = real_correct = 0
    determined = determined_correct = 0
    cats = {"pure_generated": [0, 0], "real_base_edited": [0, 0],
            "generated_base_edited": [0, 0]}
    for r, e in entries:
        pred = e.get("overall_pred")
        truth = r["truth"]
        abst = pred in ABSTAIN_LABELS
        is_correct = (not abst and pred == truth)
        if is_correct:
            correct += 1
        if abst:
            abstain += 1
        else:
            determined += 1
            if is_correct:
                determined_correct += 1
        if truth == "Real":
            real_n += 1
            if pred == "Real":
                real_correct += 1
            if pred == "Fake":
                real_fp += 1
        else:
            fake_n += 1
            if pred == "Fake":
                fake_detected += 1
        if r["truth_whole"] == "AI-generated" and r["truth_local"] != "Tampered":
            cat = "pure_generated"
        elif r["truth_whole"] == "Real" and r["truth_local"] == "Tampered":
            cat = "real_base_edited"
        elif (r["truth_whole"] == "AI-generated"
              and r["truth_local"] == "Tampered"):
            cat = "generated_base_edited"
        else:
            cat = None
        if cat:
            cats[cat][1] += 1
            if pred == "Fake":
                cats[cat][0] += 1
    tp, fp, fn, tn = fake_detected, real_fp, fake_n - fake_detected, real_correct
    prf = _prf(tp, fp, fn, tn)
    base.update({
        "status": "ok",
        "correct": correct,
        "accuracy_with_abstain_denominator": round(correct / n, 4),
        "abstain": abstain,
        "abstain_rate": round(abstain / n, 4),
        "real_n": real_n,
        "real_correct": real_correct,
        "real_false_positive": real_fp,
        "fake_n": fake_n,
        "fake_detected": fake_detected,
        **prf,
        "determined_n": determined,
        "determined_correct": determined_correct,
        "determined_accuracy": round(determined_correct / determined, 4)
        if determined else None,
        "coverage": round(determined / n, 4),
        "pure_generated_n": cats["pure_generated"][1],
        "pure_generated_fake": cats["pure_generated"][0],
        "real_base_edited_n": cats["real_base_edited"][1],
        "real_base_edited_fake": cats["real_base_edited"][0],
        "generated_base_edited_n": cats["generated_base_edited"][1],
        "generated_base_edited_fake": cats["generated_base_edited"][0],
    })
    if group == "A_probe":
        labels = [r["truth"] == "Fake" for r, _ in entries]
        scores = [e.get("score") for _, e in entries]
        base["score_distribution"] = _score_distribution(scores)
        base["auroc_fake"] = _auroc(labels, scores)
        base["ap_fake"] = _average_precision(labels, scores)
        for key, label in (("real", "Real"), ("fake", "Fake")):
            base[f"score_distribution_{key}"] = _score_distribution(
                [e.get("score") for r, e in entries if r["truth"] == label])
    return base


def _local_metrics(rows: list[dict], group: str) -> dict:
    entries = [(r, r["groups"].get(group)) for r in rows
               if r["groups"].get(group) and
               r["groups"][group].get("available")]
    n = len(entries)
    base = {"applicable": group in LOCAL_GROUPS, "n_scope": len(rows),
            "n_available": n, "n_missing": len(rows) - n}
    if group not in LOCAL_GROUPS:
        reason = ("该组没有局部判定输出（单专家 PROBE 只给整图分数）"
                  if group == "A_probe" else
                  "F 自主快判沿用 §14.133 快判 schema，无局部判定/区域输出")
        base.update({"status": "N/A", "reason": reason})
        return base
    if n == 0:
        base.update({"status": "not_run"})
        return base
    edited = [(r, e) for r, e in entries if r["truth_local"] == "Tampered"]
    unedited = [(r, e) for r, e in entries if r["truth_local"] != "Tampered"]
    tp = sum(1 for r, e in edited if e.get("local_pred") == "Tampered")
    fn = len(edited) - tp
    fp = sum(1 for r, e in unedited if e.get("local_pred") == "Tampered")
    tn = len(unedited) - fp
    prf = _prf(tp, fp, fn, tn)
    local_abstain_edited = sum(
        1 for r, e in edited if e.get("local_abstain"))
    local_abstain_all = sum(1 for r, e in entries if e.get("local_abstain"))
    local_correct_unedited = sum(
        1 for r, e in unedited
        if e.get("local_pred") == "Not tampered")
    coverage_n = sum(1 for r, e in entries if e.get("local_expert_covered"))
    coverage_edited_n = sum(1 for r, e in edited
                            if e.get("local_expert_covered"))

    def _edited_iou(rows_subset, key, zero_missing=False):
        vals = []
        for r, e in rows_subset:
            v = e.get(key)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                vals.append(float(v))
            elif zero_missing:
                vals.append(0.0)
        return _stats(vals)

    all_bbox = _edited_iou(edited, "region_iou_bbox", zero_missing=True)
    all_mask = _edited_iou(edited, "region_iou_mask", zero_missing=True)
    # Primary §14.112 map / region IoU uses the existing non-null method for
    # B/C; agent region IoU is 0 when no region was emitted.
    if group in ("B_trufor", "C_pim"):
        bbox_legacy = _edited_iou(edited, "region_iou_bbox", False)
        mask_legacy = _edited_iou(edited, "region_iou_mask", False)
        bbox_primary = bbox_legacy
        mask_primary = mask_legacy
    else:
        bbox_primary = all_bbox
        mask_primary = all_mask
    final_subset = [(r, e) for r, e in edited
                    if e.get("local_pred") == "Tampered"]
    final_bbox = _edited_iou(final_subset, "region_iou_bbox",
                             zero_missing=True)
    final_mask = _edited_iou(final_subset, "region_iou_mask",
                             zero_missing=True)
    loc_hits_edited = sum(1 for r, e in edited if e.get("region_hit"))
    loc_hits_final = sum(1 for r, e in final_subset if e.get("region_hit"))
    region_any_edited = sum(1 for r, e in edited if e.get("region_hit"))
    final_tampered_hit = sum(
        1 for r, e in edited
        if e.get("local_pred") == "Tampered" and e.get("region_hit"))
    retained_uncertain = sum(
        1 for r, e in edited
        if e.get("local_pred") == "Uncertain"
        and e.get("suspicious_region_count", 0) > 0)
    real_base = [(r, e) for r, e in edited if r["truth_whole"] == "Real"]
    gen_base = [(r, e) for r, e in edited
                if r["truth_whole"] == "AI-generated"]
    base.update({
        "status": "ok",
        "edited_n": len(edited),
        "edited_detected": tp,
        "unedited_n": len(unedited),
        "local_false_positive": fp,
        "unedited_local_correct": local_correct_unedited,
        "local_abstain_edited": local_abstain_edited,
        "local_abstain_rate_edited": round(
            local_abstain_edited / len(edited), 4) if edited else None,
        "local_abstain_all": local_abstain_all,
        "local_abstain_rate_all": round(
            local_abstain_all / n, 4) if n else None,
        **prf,
        "local_expert_coverage_n": coverage_n,
        "local_expert_coverage": round(coverage_n / n, 4) if n else None,
        "local_expert_coverage_edited_n": coverage_edited_n,
        "local_expert_coverage_edited": round(
            coverage_edited_n / len(edited), 4) if edited else None,
        "all_edited_iou_bbox_mean": bbox_primary.get("mean"),
        "all_edited_iou_bbox_n": bbox_primary.get("n"),
        "all_edited_iou_mask_mean": mask_primary.get("mean"),
        "all_edited_iou_mask_n": mask_primary.get("n"),
        "all_edited_iou_bbox_zero_imputed_mean": all_bbox.get("mean"),
        "all_edited_iou_mask_zero_imputed_mean": all_mask.get("mean"),
        "all_edited_bbox_iou": bbox_primary,
        "all_edited_mask_iou": mask_primary,
        "final_tampered_subset_n": len(final_subset),
        "final_tampered_subset_iou_bbox_mean": final_bbox.get("mean"),
        "final_tampered_subset_iou_mask_mean": final_mask.get("mean"),
        "final_tampered_subset_region_hit": loc_hits_final,
        "final_tampered_subset_region_hit_rate": round(
            loc_hits_final / len(final_subset), 4) if final_subset else None,
        "final_tampered_decision_n": len(final_subset),
        "final_tampered_decision_rate": round(
            len(final_subset) / len(edited), 4) if edited else None,
        "agent_region_hit_edited": region_any_edited,
        "agent_region_hit_rate_edited": round(
            region_any_edited / len(edited), 4) if edited else None,
        "final_tampered_and_localization_correct": final_tampered_hit,
        "final_tampered_and_localization_correct_rate": round(
            final_tampered_hit / len(edited), 4) if edited else None,
        "edited_localization_hit": loc_hits_edited,
        "localization_hit_rate": round(
            loc_hits_edited / len(edited), 4) if edited else None,
        "uncertain_with_retained_regions": retained_uncertain,
        "real_base_edited_n": len(real_base),
        "real_base_edited_detected": sum(
            1 for r, e in real_base if e.get("local_pred") == "Tampered"),
        "generated_base_edited_n": len(gen_base),
        "generated_base_edited_detected": sum(
            1 for r, e in gen_base if e.get("local_pred") == "Tampered"),
        "expert_heatmap_hit_edited": sum(
            1 for r, e in edited if e.get("expert_heatmap_hit")),
        "called_expert_heatmap_hit_edited": sum(
            1 for r, e in edited if e.get("called_heatmap_hit")),
    })
    if group == "B_trufor":
        base["score_distribution"] = _score_distribution(
            [e.get("score") for _, e in entries])
        base["score_auroc_fake_diagnostic"] = _auroc(
            [r["truth"] == "Fake" for r, _ in entries],
            [e.get("score") for _, e in entries])
        base["map_has_high_edited"] = sum(
            1 for r, e in edited if e.get("map_has_high"))
        base["map_has_high_unedited_fp"] = sum(
            1 for r, e in unedited if e.get("map_has_high"))
        base["map_high_fraction_edited"] = _stats(
            [e.get("high_fraction") for _, e in edited])
        base["map_high_fraction_unedited"] = _stats(
            [e.get("high_fraction") for _, e in unedited])
        base["unedited_high_fraction"] = base["map_high_fraction_unedited"]
        base["map_peak_edited"] = _stats(
            [e.get("peak") for _, e in edited])
        base["map_peak_unedited"] = _stats(
            [e.get("peak") for _, e in unedited])

        def _rel(rows_subset):
            vals = []
            for _, e in rows_subset:
                rs = e.get("region_summary") or {}
                v = rs.get("high_response_confidence_mean")
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    vals.append(float(v))
            return _stats(vals)

        base["trufor_high_response_edited_n"] = sum(
            1 for _, e in edited
            if (e.get("region_summary") or {}).get(
                "has_significant_high_response"))
        base["trufor_high_response_unedited_n"] = sum(
            1 for _, e in unedited
            if (e.get("region_summary") or {}).get(
                "has_significant_high_response"))
        base["trufor_high_response_confidence_mean"] = _rel(entries)
        base["trufor_high_response_confidence_mean_edited"] = _rel(edited)
        base["trufor_high_response_confidence_mean_unedited"] = _rel(unedited)
    if group == "C_pim":
        base["map_has_high_edited"] = sum(
            1 for r, e in edited if e.get("map_has_high"))
        base["map_has_high_unedited_fp"] = sum(
            1 for r, e in unedited if e.get("map_has_high"))
        base["map_high_fraction_edited"] = _stats(
            [e.get("high_fraction") for _, e in edited])
        base["map_high_fraction_unedited"] = _stats(
            [e.get("high_fraction") for _, e in unedited])
        base["map_peak_edited"] = _stats(
            [e.get("peak") for _, e in edited])
        base["map_peak_unedited"] = _stats(
            [e.get("peak") for _, e in unedited])
        base["map_high_fraction_in_mask_edited"] = _stats(
            [e.get("high_fraction_in_mask") for _, e in edited])
    # Expert complementarity B vs C.
    b_hits = sum(1 for r, e in edited
                 if (r["groups"].get("B_trufor") or {}).get("region_hit"))
    c_hits = sum(1 for r, e in edited
                 if (r["groups"].get("C_pim") or {}).get("region_hit"))
    both_hits = sum(
        1 for r, e in edited
        if (r["groups"].get("B_trufor") or {}).get("region_hit")
        and (r["groups"].get("C_pim") or {}).get("region_hit"))
    base["trufor_pim_complementarity"] = {
        "edited_n": len(edited),
        "trufor_hits": b_hits,
        "pim_hits": c_hits,
        "both_hit": both_hits,
        "trufor_only": b_hits - both_hits,
        "pim_only": c_hits - both_hits,
        "both_miss": len(edited) - (b_hits + c_hits - both_hits),
        "union_hit": b_hits + c_hits - both_hits,
    }
    return base


def _parse_json_verdicts(text: str):
    out = []
    for m in re.finditer(r"<verdict>\s*(\{.*?\})\s*</verdict>", text or "", re.S):
        try:
            out.append(json.loads(m.group(1)))
        except Exception:  # noqa: BLE001
            pass
    return out


def _trace_summary(rec: dict, cache: dict) -> dict:
    sid = rec.get("sample_id")
    key = (sid, rec.get("exp_group") or rec.get("arm"))
    if key in cache:
        return cache[key]
    p = rec.get("trace_path")
    trace = {}
    if p:
        pp = Path(p)
        if not pp.is_absolute():
            pp = ROOT / pp
        if pp.exists():
            try:
                trace = _read_json(pp)
            except Exception:  # noqa: BLE001
                trace = {}
    conv = trace.get("conversations") or []
    meta = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    chain = trace.get("evidence_chain") or []
    forced_seq = list(rec.get("forced_call_sequence") or [])
    n_forced = len(forced_seq)
    call_re = re.compile(r"<call_(probe|trufor|pim)(?:\s*\[[^\]]*\])?\s*>")
    block_re = re.compile(
        r"<(planning|reasoning)>.*?</\1>", re.S | re.I)

    def _executable_call_text(value: str) -> str:
        return block_re.sub("", value or "")

    gpt_turns = [(i, t) for i, t in enumerate(conv)
                 if t.get("from") == "gpt"]
    # Conversation-level classification of model-chosen follow-up attempts.
    # Tags buried inside <planning>/<reasoning> are prose, not calls.
    autonomous_attempts = 0
    feedback_attempts = 0
    forced_model_turns = 0
    first_call_model_chosen = None
    seen_call_turn = False
    gpt_call_events = []
    for gi, (turn_idx, turn) in enumerate(gpt_turns):
        value = turn.get("value") or ""
        calls = call_re.findall(_executable_call_text(value))
        is_forced = gi < n_forced and calls == [forced_seq[gi]]
        if gi < n_forced and is_forced:
            forced_model_turns += 1
            seen_call_turn = True
            continue
        if not calls:
            continue
        prev_user = ""
        for j in range(turn_idx - 1, -1, -1):
            if conv[j].get("from") == "user":
                prev_user = conv[j].get("value") or ""
                break
        is_feedback = (
            prev_user.startswith("[System:")
            and "本会话状态" not in prev_user[:40]
            and any(k in prev_user for k in (
                "LAST CHECK", "格式错误", "输出位置错误", "反馈", "修正",
                "缺少", "冲突", "补测", "证据澄清", "预算", "信息增益",
                "结论", "复核", "请只", "请补", "Real 复核",
                "复核提示", "证据提示")))
        if not seen_call_turn:
            first_call_model_chosen = calls[0]
            seen_call_turn = True
        else:
            if is_feedback:
                feedback_attempts += len(calls)
            else:
                autonomous_attempts += len(calls)
        gpt_call_events.append({
            "turn": gi + 1, "calls": calls, "feedback": is_feedback,
            "prev_user_head": prev_user[:120],
        })
    # LAST CHECK triggers from conversation.
    lc_trigger_turns = []
    for i, turn in enumerate(conv):
        if turn.get("from") == "user" and "LAST CHECK" in (turn.get("value") or ""):
            lc_trigger_turns.append(i)
    post_check_followups = 0
    for i in lc_trigger_turns:
        for j in range(i + 1, len(conv)):
            if conv[j].get("from") == "gpt":
                if "<verdict>" in (conv[j].get("value") or ""):
                    break
                post_check_followups += len(call_re.findall(
                    _executable_call_text(conv[j].get("value") or "")))
    # PIM audit from conversation / evidence chain.
    pim_tok = next((t for t in chain
                    if (t.get("call_id") or t.get("source")) in
                    ("pim", "pim_expert")), None)
    pim_check = (pim_tok or {}).get("pim_region_check") or {}
    requested = pim_check.get("requested_region")
    requested_region_called = isinstance(requested, dict)
    same_region_support = False
    if isinstance(requested, dict):
        same_region_support = bool(
            requested.get("same_region_support")
            or requested.get("overlaps")
            or requested.get("pim_high_response_overlaps_requested")
            or requested.get("overlap"))
    independent_candidates = len(
        pim_check.get("independent_candidates") or [])
    # Pre/post verdict around a non-forced PIM call.
    pim_verdict_changed = None
    pim_local_changed = None
    if "pim" in (rec.get("executed_order") or []):
        model_calls = meta.get("model_calls") or []
        pim_idx = None
        for idx, call in enumerate(model_calls):
            if "<call_pim" in (call.get("raw_output") or ""):
                pim_idx = idx
                break
        if pim_idx is not None:
            pre = None
            post = None
            for call in reversed(model_calls[:pim_idx]):
                vv = _parse_json_verdicts(call.get("raw_output") or "")
                if vv:
                    pre = vv[-1]
                    break
            for call in model_calls[pim_idx + 1:]:
                vv = _parse_json_verdicts(call.get("raw_output") or "")
                if vv:
                    post = vv[-1]
                    break
            if pre is not None and post is not None:
                pim_verdict_changed = pre.get("verdict") != post.get("verdict")
                pim_local_changed = (
                    pre.get("local_manipulation")
                    != post.get("local_manipulation"))
                if pim_local_changed and post.get("local_manipulation") == "Tampered":
                    pass
            elif pre is not None:
                pim_verdict_changed = rec.get("verdict") != pre.get("verdict")
                pim_local_changed = (
                    rec.get("local_manipulation")
                    != pre.get("local_manipulation"))
    # Latest verdict before LAST CHECK vs final.
    lc_conclusion_changed = None
    if lc_trigger_turns:
        before = []
        for j in range(lc_trigger_turns[0]):
            if conv[j].get("from") == "gpt":
                vv = _parse_json_verdicts(conv[j].get("value") or "")
                before.extend(vv)
        if before:
            lc_conclusion_changed = (
                before[-1].get("verdict") != rec.get("verdict")
                or before[-1].get("local_manipulation")
                != rec.get("local_manipulation"))
    checks = (fv.get("last_check_checks")
              or meta.get("last_check_checks") or [])
    review_audit = meta.get("review_action_permission_audit") or (
        fv.get("review_action_permission_audit") or {})
    review_summary = review_audit.get("summary") or {}
    adoption_summary = (meta.get("candidate_adoption_audit") or {}).get(
        "summary") or rec.get("candidate_adoption_audit_summary") or {}
    out = {
        "conversation_turns": len(conv),
        "gpt_turns": len(gpt_turns),
        "forced_model_turns": forced_model_turns,
        "first_call_model_chosen": first_call_model_chosen,
        "autonomous_followup_attempts": autonomous_attempts,
        "controller_feedback_followup_attempts": feedback_attempts,
        "last_check_triggers": len(lc_trigger_turns),
        "last_check_checks": len(checks),
        "last_check_check_kinds": dict(Counter(
            c.get("kind") for c in checks if isinstance(c, dict))),
        "last_check_after_check_called": sum(
            c.get("after_check") == "called" for c in checks
            if isinstance(c, dict)),
        "last_check_post_followups": post_check_followups,
        "last_check_conclusion_changed": lc_conclusion_changed,
        "review_rounds_total": review_summary.get("review_rounds_total"),
        "review_rounds_with_model_retest": review_summary.get(
            "review_rounds_with_model_retest"),
        "pim_requested_region_called": requested_region_called,
        "pim_requested_same_region_support": same_region_support,
        "pim_independent_candidates": independent_candidates,
        "pim_pre_to_post_verdict_changed": pim_verdict_changed,
        "pim_pre_to_post_local_changed": pim_local_changed,
        "adoption_summary": adoption_summary,
    }
    cache[key] = out
    return out


def _build_rows(exp_dir: Path, samples: list[dict], through_batch: int,
                trace_cache: dict):
    scope = [s for s in samples if s["batch"] <= through_batch]
    experts_by_sid: dict[str, dict] = {}
    group_maps = {g: {} for g in EXP_GROUPS}
    failures = {}
    for batch in range(1, through_batch + 1):
        bdir = exp_dir / f"batch{batch}"
        exp_dir_b = bdir / "experts"
        exp_records = _load_records(exp_dir_b / "expert_records.json")
        experts_by_sid.update(exp_records)
        for g, sub in (("A_probe", "A_probe"), ("B_trufor", "B_trufor"),
                       ("C_pim", "C_pim")):
            recs = _load_records(exp_dir_b / sub / "records.json")
            group_maps[g].update(recs)
        for g in ("D_fixed_dual", "E_fixed_triple", "F_fast", "G_auto_deep"):
            recs = _load_records(bdir / g / "records.json")
            group_maps[g].update(recs)
        for fpath in list(bdir.glob("*/failures.json")) + [
                exp_dir_b / "failures.json"]:
            if fpath.exists():
                try:
                    payload = _read_json(fpath)
                except Exception:  # noqa: BLE001
                    payload = []
                if isinstance(payload, list):
                    for failure in payload:
                        sid = failure.get("sample_id")
                        if sid:
                            failures[sid] = failure
    mask_cache: dict[str, object] = {}

    def _mask(sample):
        sid = sample["sample_id"]
        if sid not in mask_cache:
            mask_cache[sid] = mask_data(sample)
        return mask_cache[sid]

    rows = []
    for sample in scope:
        sid = sample["sample_id"]
        exp = experts_by_sid.get(sid) or {}
        mask = _mask(sample)
        probe = exp.get("probe") or {}
        trufor = exp.get("trufor") or {}
        pim = exp.get("pim") or {}
        tmap = trufor.get("map_metrics") or {}
        pmap = pim.get("map_metrics") or {}
        trs = trufor.get("region_summary") or {}
        prs = pim.get("region_summary") or {}
        row = {
            "sample_id": sid, "dataset": sample["dataset"],
            "dataset_group": sample.get("group"), "class": sample.get("class"),
            "variant": sample.get("variant"), "pair_id": sample.get("pair_id"),
            "batch": sample["batch"], "order": sample.get("order"),
            "truth": sample["label"],
            "truth_whole": sample["whole_image_generation"],
            "truth_local": sample["local_manipulation"],
            "mask_path": sample.get("mask_path"), "path": sample["path"],
            "mask_ok": mask is not None,
            "expert": {
                "probe_score": probe.get("score"),
                "probe_threshold": probe.get("threshold"),
                "probe_elapsed_s": probe.get("elapsed_s"),
                "trufor_score": trufor.get("score"),
                "trufor_elapsed_s": trufor.get("elapsed_s"),
                "trufor_map_metrics": tmap,
                "trufor_region_summary": trs,
                "pim_elapsed_s": pim.get("elapsed_s"),
                "pim_map_metrics": pmap,
                "pim_region_summary": prs,
            },
            "groups": {},
        }
        # Expert heatmap hits on edited images (map>=0.5 candidate bbox IoU>=0.1).
        trufor_hit = bool(tmap.get("hit"))
        pim_hit = bool(pmap.get("hit"))
        expert_any_hit = trufor_hit or pim_hit
        row["expert"]["trufor_map_hit"] = trufor_hit
        row["expert"]["pim_map_hit"] = pim_hit
        row["expert"]["expert_any_map_hit"] = expert_any_hit
        # TruFor high-response + reliability bands (public §14.112 region summary).
        th_resp = bool(trs.get("has_significant_high_response"))
        th_rel = trs.get("high_response_confidence_mean")
        row["expert"]["trufor_high_response"] = th_resp
        row["expert"]["trufor_high_response_reliability"] = th_rel
        # PIM/TruFor same-region high-response overlap (bboxes normalized 1000).
        tb = trs.get("high_response_bbox_normalized_1000")
        pb = prs.get("pim_high_response_bbox_normalized_1000")
        same_region = False
        if (th_resp and prs.get("has_significant_high_response")
                and isinstance(tb, list) and len(tb) == 4
                and isinstance(pb, list) and len(pb) == 4):
            same_region = bbox_iou(tb, pb) >= 0.1
        row["expert"]["trufor_pim_high_same_region"] = same_region
        row["expert"]["trufor_pim_same_region_iou"] = (
            round(bbox_iou(tb, pb), 4)
            if (isinstance(tb, list) and len(tb) == 4
                and isinstance(pb, list) and len(pb) == 4) else None)
        row["expert"]["pim_high_response"] = bool(
            prs.get("has_significant_high_response"))
        row["failures"] = failures.get(sid)

        # A PROBE
        rec_a = group_maps["A_probe"].get(sid) or (
            exp if "probe" in exp else None)
        if rec_a and "probe" in rec_a:
            p = rec_a["probe"]
            score = p.get("score")
            pred = ("Fake" if isinstance(score, (int, float)) and score >= HIGH
                    else "Real" if isinstance(score, (int, float)) else None)
            row["groups"]["A_probe"] = {
                "available": score is not None,
                "verdict": pred, "overall_pred": pred,
                "abstain": False, "score": score,
                "threshold": p.get("threshold", HIGH),
                "support": p.get("support"),
                "elapsed_s": p.get("elapsed_s"),
                "overall_correct": pred == sample["label"],
            }
        else:
            row["groups"]["A_probe"] = {"available": False}
        # B TruFor
        rec_b = group_maps["B_trufor"].get(sid) or (
            exp if "trufor" in exp else None)
        if rec_b and "trufor" in rec_b:
            t = rec_b["trufor"]
            score = t.get("score")
            tmap_b = t.get("map_metrics") or tmap
            trs_b = t.get("region_summary") or trs
            local_pred = ("Tampered"
                          if isinstance(score, (int, float)) and score >= HIGH
                          else "Not tampered" if isinstance(score, (int, float))
                          else None)
            row["groups"]["B_trufor"] = {
                "available": score is not None,
                "score": score, "threshold": t.get("threshold", HIGH),
                "local_pred": local_pred, "local": local_pred,
                "local_abstain": False,
                "local_expert_covered": True,
                "map_hit": bool(tmap_b.get("hit")),
                "region_hit": bool(tmap_b.get("hit")),
                "region_iou_bbox": tmap_b.get("iou_bbox"),
                "region_iou_mask": tmap_b.get("iou_mask"),
                "high_fraction": tmap_b.get("high_fraction"),
                "high_fraction_in_mask": tmap_b.get("high_fraction_in_mask"),
                "peak": tmap_b.get("peak"),
                "map_has_high": bool(tmap_b.get("has_high")),
                "pred_bbox_1000": tmap_b.get("pred_bbox_1000"),
                "elapsed_s": t.get("elapsed_s"),
                "region_summary": trs_b,
                "local_correct": local_pred == sample["local_manipulation"],
            }
        else:
            row["groups"]["B_trufor"] = {"available": False}
        # C PIM
        rec_c = group_maps["C_pim"].get(sid) or (
            exp if "pim" in exp else None)
        if rec_c and "pim" in rec_c:
            m = rec_c["pim"]
            mmap = m.get("map_metrics") or pmap
            prs_c = m.get("region_summary") or prs
            has_high = bool(mmap.get("has_high"))
            local_pred = "Tampered" if has_high else "Not tampered"
            row["groups"]["C_pim"] = {
                "available": True,
                "local_pred": local_pred, "local": local_pred,
                "local_abstain": False,
                "local_expert_covered": True,
                "map_hit": bool(mmap.get("hit")),
                "region_hit": bool(mmap.get("hit")),
                "region_iou_bbox": mmap.get("iou_bbox"),
                "region_iou_mask": mmap.get("iou_mask"),
                "high_fraction": mmap.get("high_fraction"),
                "high_fraction_in_mask": mmap.get("high_fraction_in_mask"),
                "peak": mmap.get("peak"),
                "map_has_high": has_high,
                "pred_bbox_1000": mmap.get("pred_bbox_1000"),
                "elapsed_s": m.get("elapsed_s"),
                "region_summary": prs_c,
                "local_correct": local_pred == sample["local_manipulation"],
            }
        else:
            row["groups"]["C_pim"] = {"available": False}

        # Agent groups D/E/F/G
        for g in AGENT_GROUPS:
            rec = group_maps[g].get(sid)
            if not rec:
                row["groups"][g] = {"available": False}
                continue
            order = list(rec.get("executed_order") or [])
            called = set(order)
            local_covered = bool(called & {"trufor", "pim"})
            # suspicious regions vs truth mask
            reg = regions_iou(rec.get("suspicious_regions") or [], mask)
            local = rec.get("local_manipulation")
            verdict = rec.get("verdict")
            local_applicable = g in LOCAL_GROUPS
            local_abstain = (local in ABSTAIN_LABELS) if local_applicable else False
            overall_abstain = verdict in ABSTAIN_LABELS
            ts = _trace_summary(rec, trace_cache)
            # Expert-availability fields used for adoption attribution.
            trufor_called = "trufor" in called
            pim_called = "pim" in called
            if g in LOCAL_GROUPS:
                if local_covered:
                    called_hit = (
                        (trufor_called and trufor_hit)
                        or (pim_called and pim_hit))
                else:
                    called_hit = False
            else:
                called_hit = False
            entry = {
                "available": True,
                "verdict": verdict, "overall_pred": verdict,
                "whole_image_generation": rec.get("whole_image_generation"),
                "local_manipulation": local,
                "output_schema": rec.get("output_schema"),
                "abstain": overall_abstain,
                "overall_correct": (not overall_abstain
                                    and verdict == sample["label"]),
                "local": local if local_applicable else None,
                "local_pred": local if local_applicable else None,
                "local_abstain": local_abstain if local_applicable else None,
                "local_applicable": local_applicable,
                "local_expert_covered": local_covered,
                "suspicious_region_count": len(
                    rec.get("suspicious_regions") or []),
                "suspicious_regions": rec.get("suspicious_regions") or [],
                "region_iou_bbox": reg.get("iou_bbox"),
                "region_iou_mask": reg.get("iou_mask"),
                "region_hit": bool(reg.get("hit")),
                "region_pred_bbox": reg.get("bbox"),
                "expert_heatmap_hit": expert_any_hit,
                "called_heatmap_hit": called_hit,
                "first_tool": rec.get("first_tool"),
                "executed_order": order,
                "expert_calls": rec.get("expert_calls", len(order)),
                "model_turns": rec.get("model_turns"),
                "halting_reason": rec.get("halting_reason"),
                "report": rec.get("report"),
                "synthesis": rec.get("synthesis"),
                "synthesis_status": rec.get("synthesis_status"),
                "synthesis_failure_reason": rec.get(
                    "synthesis_failure_reason"),
                "synthesis_context_version": rec.get(
                    "synthesis_context_version"),
                "certainty": rec.get("certainty"),
                "verdict_status": rec.get("verdict_status"),
                "probe_score": rec.get("probe_score"),
                "trufor_score": rec.get("trufor_score"),
                "pim_called": pim_called,
                "trace_path": rec.get("trace_path"),
                "forced_calls": rec.get("forced_calls") or [],
                "forced_call_sequence": rec.get("forced_call_sequence") or [],
                "forced_call_count": rec.get("forced_call_count"),
                "fixed_calls_requested": rec.get("fixed_calls_requested") or [],
                "elapsed_s": rec.get("elapsed_s"),
                "investigation_elapsed_s": rec.get("investigation_elapsed_s"),
                "synthesis_elapsed_s": rec.get("synthesis_elapsed_s"),
                "expert_inference_s": rec.get("expert_inference_s"),
                "expert_lookup_s": rec.get("expert_lookup_s"),
                "expert_timings": rec.get("expert_timings") or [],
                "generated_tokens": rec.get("generated_tokens"),
                "input_tokens": rec.get("input_tokens"),
                "investigation_generated_tokens": rec.get(
                    "investigation_generated_tokens"),
                "investigation_input_tokens": rec.get(
                    "investigation_input_tokens"),
                "synthesis_generated_tokens": rec.get(
                    "synthesis_generated_tokens"),
                "synthesis_input_tokens": rec.get("synthesis_input_tokens"),
                "model_call_attempts": rec.get("model_call_attempts"),
                "format_retries": rec.get("format_retries"),
                "protocol_violations": rec.get("protocol_violations"),
                "truncated_calls": rec.get("truncated_calls"),
                "synthesis_truncated": rec.get("synthesis_truncated"),
                "peak_vram_gb": rec.get("peak_vram_gb"),
                "verdict_validation_failed": rec.get(
                    "verdict_validation_failed"),
                "verdict_validation": rec.get("verdict_validation"),
                "evidence_check_status": rec.get("evidence_check_status"),
                "synthesis_frozen_fields_preserved": rec.get(
                    "synthesis_frozen_fields_preserved"),
                "synthesis_evidence_chain_preserved": rec.get(
                    "synthesis_evidence_chain_preserved"),
                "synthesis_call_attempts": rec.get("synthesis_call_attempts"),
                "synthesis_retry_count": rec.get("synthesis_retry_count"),
                "synthesis_raw_output": rec.get("synthesis_raw_output"),
                "last_check_checks": rec.get("last_check_checks") or [],
                "last_check_unresolved": rec.get("last_check_unresolved"),
                "local_followup_hints": rec.get("local_followup_hints") or [],
                "candidate_followup_hints": rec.get(
                    "candidate_followup_hints") or [],
                "unavailable_tool_calls": rec.get("unavailable_tool_calls") or [],
                "failed_tool_calls": rec.get("failed_tool_calls") or [],
                "suppressed_duplicate_count": rec.get(
                    "suppressed_duplicate_count"),
                "skipped_duplicate_calls": rec.get("skipped_duplicate_calls"),
                "candidate_adoption_audit_summary": rec.get(
                    "candidate_adoption_audit_summary") or {},
                "review_action_permission_audit_summary": rec.get(
                    "review_action_permission_audit_summary") or {},
                "trace_summary": ts,
                "group_config": rec.get("group_config") or {},
            }
            if local_applicable:
                entry["both_correct"] = bool(
                    entry["overall_correct"]
                    and local == sample["local_manipulation"])
            else:
                entry["both_correct"] = None
            # PIM post-followup changes come from trace summary.
            entry["pim_review_after_other"] = (
                pim_called and rec.get("first_tool") != "pim")
            entry["pim_pre_to_post_verdict_changed"] = ts.get(
                "pim_pre_to_post_verdict_changed")
            entry["pim_pre_to_post_local_changed"] = ts.get(
                "pim_pre_to_post_local_changed")
            row["groups"][g] = entry
        rows.append(row)
    return rows, failures


def _autonomy_metrics(rows: list[dict], group: str) -> dict:
    entries = [(r, r["groups"].get(group)) for r in rows
               if r["groups"].get(group) and
               r["groups"][group].get("available")]
    base = {"applicable": group in AGENT_GROUPS, "n": len(entries)}
    if group not in AGENT_GROUPS:
        base.update({"status": "N/A",
                     "reason": "单专家组无 Agent 自主调用流程"})
        return base
    if not entries:
        base.update({"status": "not_run"})
        return base
    first_counts = Counter()
    tool_totals = Counter()
    path_counts = Counter()
    path_stats = defaultdict(lambda: {"n": 0, "correct": 0, "abstain": 0,
                                      "elapsed": []})
    single_correct = 0
    calls_list = []
    turns_list = []
    for r, e in entries:
        order = e.get("executed_order") or []
        for tool in order:
            tool_totals[tool] += 1
        if order:
            first_counts[order[0]] += 1
        path = ">".join(order) if order else "(none)"
        path_counts[path] += 1
        ps = path_stats[path]
        ps["n"] += 1
        if e.get("overall_correct"):
            ps["correct"] += 1
        if e.get("abstain"):
            ps["abstain"] += 1
        ps["elapsed"].append(e.get("elapsed_s") or 0.0)
        calls_list.append(len(order))
        turns_list.append(int(e.get("model_turns") or 0))
        if len(order) == 1 and e.get("overall_correct"):
            single_correct += 1
    total_calls = sum(tool_totals.values())
    path_summary = {}
    for path, st in sorted(path_stats.items()):
        path_summary[path] = {
            "samples": st["n"],
            "correct": st["correct"],
            "accuracy": round(st["correct"] / st["n"], 4),
            "abstain": st["abstain"],
            "abstain_rate": round(st["abstain"] / st["n"], 4),
            "elapsed_s": _stats(st["elapsed"]),
        }
    pim_first = first_counts.get("pim", 0)
    pim_calls = tool_totals.get("pim", 0)
    pim_entries = [(r, e) for r, e in entries
                   if "pim" in (e.get("executed_order") or [])]
    pim_review_after_other = sum(
        1 for _, e in pim_entries if e.get("first_tool") != "pim")
    pim_same_region = sum(
        1 for r, e in pim_entries
        if r["expert"].get("trufor_pim_high_same_region"))
    pim_independent = sum(
        1 for r, e in pim_entries
        if (e.get("trace_summary") or {}).get("pim_independent_candidates", 0) > 0)
    pim_verdict_changes = sum(
        1 for _, e in pim_entries
        if e.get("pim_pre_to_post_verdict_changed") is True)
    pim_local_changes = sum(
        1 for _, e in pim_entries
        if e.get("pim_pre_to_post_local_changed") is True)
    lc_triggered = sum(
        1 for _, e in entries
        if (e.get("trace_summary") or {}).get("last_check_triggers", 0) > 0)
    lc_triggers_total = sum(
        int((e.get("trace_summary") or {}).get("last_check_triggers") or 0)
        for _, e in entries)
    lc_post_followups = sum(
        int((e.get("trace_summary") or {}).get(
            "last_check_post_followups") or 0)
        for _, e in entries)
    lc_changed = sum(
        1 for _, e in entries
        if (e.get("trace_summary") or {}).get(
            "last_check_conclusion_changed") is True)
    lc_changed_checked = sum(
        1 for _, e in entries
        if (e.get("trace_summary") or {}).get(
            "last_check_conclusion_changed") is not None)
    autonomous_attempts = sum(
        int((e.get("trace_summary") or {}).get(
            "autonomous_followup_attempts") or 0) for _, e in entries)
    feedback_attempts = sum(
        int((e.get("trace_summary") or {}).get(
            "controller_feedback_followup_attempts") or 0) for _, e in entries)
    base.update({
        "status": "ok",
        "first_tool_counts": dict(first_counts),
        "tool_call_counts": dict(tool_totals),
        "tool_call_ratios": {
            k: round(v / total_calls, 4) if total_calls else None
            for k, v in tool_totals.items()},
        "calls_total": total_calls,
        "calls_mean": round(statistics.mean(calls_list), 4)
        if calls_list else None,
        "single_expert_call_samples": sum(1 for c in calls_list if c == 1),
        "double_expert_call_samples": sum(1 for c in calls_list if c == 2),
        "triple_expert_call_samples": sum(1 for c in calls_list if c >= 3),
        "one_call_correct": single_correct,
        "average_expert_calls": round(statistics.mean(calls_list), 4)
        if calls_list else None,
        "call_path_distribution": path_summary,
        "accuracy_abstain_time_by_call_path": path_summary,
        "model_turns": _stats(turns_list),
        "autonomous_followup_call_attempts": autonomous_attempts,
        "controller_feedback_followup_call_attempts": feedback_attempts,
        "pim_first_call_samples": pim_first,
        "pim_total_calls": pim_calls,
        "pim_proactive_review_samples": pim_review_after_other,
        "pim_same_region_support_samples": pim_same_region,
        "pim_independent_findings_samples": pim_independent,
        "pim_pre_to_post_verdict_changes": pim_verdict_changes,
        "pim_pre_to_post_local_changes": pim_local_changes,
        "last_check_triggered_samples": lc_triggered,
        "last_check_triggers_total": lc_triggers_total,
        "last_check_post_followups": lc_post_followups,
        "last_check_conclusion_changes": lc_changed,
        "last_check_conclusion_checked_samples": lc_changed_checked,
        "last_check_check_kinds": dict(sum(
            (Counter((e.get("trace_summary") or {}).get(
                "last_check_check_kinds") or {}) for _, e in entries),
            Counter())),
    })
    return base


def _adoption_metrics(rows: list[dict], group: str) -> dict:
    entries = [(r, r["groups"].get(group)) for r in rows
               if r["groups"].get(group) and
               r["groups"][group].get("available")]
    base = {"applicable": group in AGENT_GROUPS, "n": len(entries)}
    if group not in AGENT_GROUPS:
        base.update({"status": "N/A"})
        return base
    if not entries:
        base.update({"status": "not_run"})
        return base

    def band(score):
        if not isinstance(score, (int, float)):
            return "missing"
        if score < 0.4:
            return "low"
        if score < 0.6:
            return "middle"
        return "high"

    probe_verdict = defaultdict(Counter)
    for r, e in entries:
        b = band(r["expert"].get("probe_score"))
        probe_verdict[b][str(e.get("verdict"))] += 1
    # TruFor high response + high / mid-low reliability.
    def trufor_cases(reliability_high: bool):
        subset = []
        for r, e in entries:
            ex = r["expert"]
            if not ex.get("trufor_high_response"):
                continue
            rel = ex.get("trufor_high_response_reliability")
            if not isinstance(rel, (int, float)):
                continue
            if reliability_high and rel < 0.6:
                continue
            if not reliability_high and rel >= 0.6:
                continue
            subset.append((r, e))
        called = [(r, e) for r, e in subset
                  if "trufor" in (e.get("executed_order") or [])]
        def summarize(items):
            n = len(items)
            if not n:
                return {"n": 0}
            vc = Counter(e.get("local") for _, e in items)
            return {
                "n": n,
                "final_tampered": vc.get("Tampered", 0),
                "final_tampered_rate": round(vc.get("Tampered", 0) / n, 4),
                "final_not_tampered": vc.get("Not tampered", 0),
                "final_uncertain": vc.get("Uncertain", 0)
                + vc.get(None, 0),
                "adoption_tampered_rate": round(
                    vc.get("Tampered", 0) / n, 4),
                "abstention_rate": round(
                    (vc.get("Uncertain", 0) + vc.get(None, 0)) / n, 4),
                "verdict_counts": dict(vc),
            }
        return {"all_matching": summarize(subset),
                "trufor_called": summarize(called)}
    # PIM same-region-with-TruFor adoption among PIM-called samples.
    same_subset = [(r, e) for r, e in entries
                   if "pim" in (e.get("executed_order") or [])
                   and r["expert"].get("trufor_pim_high_same_region")]
    def local_summary(items):
        n = len(items)
        if not n:
            return {"n": 0}
        vc = Counter(e.get("local") for _, e in items)
        return {
            "n": n,
            "final_tampered": vc.get("Tampered", 0),
            "final_tampered_rate": round(vc.get("Tampered", 0) / n, 4),
            "final_not_tampered": vc.get("Not tampered", 0),
            "final_uncertain": vc.get("Uncertain", 0) + vc.get(None, 0),
        }
    # Edited expert hit but MLLM not Tampered.
    edited = [(r, e) for r, e in entries
              if r["truth_local"] == "Tampered"]
    unedited = [(r, e) for r, e in entries
                if r["truth_local"] != "Tampered"]
    hit_edited = [(r, e) for r, e in edited
                  if r["expert"].get("expert_any_map_hit")]
    hit_not_tampered = [(r, e) for r, e in hit_edited
                        if e.get("local") != "Tampered"]
    hit_not_tampered_called = [
        (r, e) for r, e in hit_not_tampered
        if e.get("local_expert_covered")]
    hit_not_tampered_uncalled = [
        (r, e) for r, e in hit_not_tampered
        if not e.get("local_expert_covered")]
    # Unedited false response filtered by MLLM.
    false_resp = [(r, e) for r, e in unedited
                  if r["expert"].get("trufor_map_metrics", {}).get("has_high")
                  or r["expert"].get("pim_map_metrics", {}).get("has_high")]
    filtered_not_tampered = [
        (r, e) for r, e in false_resp
        if e.get("local") == "Not tampered"]
    filtered_non_tampered = [
        (r, e) for r, e in false_resp
        if e.get("local") != "Tampered"]
    # Expert miss on true edit region and uncalled local expert misses.
    expert_missed_edited = [
        (r, e) for r, e in edited
        if not r["expert"].get("expert_any_map_hit")]
    expert_missed_agent_miss = [
        (r, e) for r, e in expert_missed_edited
        if e.get("local") != "Tampered"]
    local_miss = [(r, e) for r, e in edited
                  if e.get("local") != "Tampered"]
    uncalled_miss = [
        (r, e) for r, e in local_miss
        if not e.get("local_expert_covered")
        and r["expert"].get("expert_any_map_hit")]
    called_unadopted_miss = [
        (r, e) for r, e in local_miss
        if e.get("local_expert_covered")
        and r["expert"].get("expert_any_map_hit")]
    base.update({
        "status": "ok",
        "verdict_distribution_by_probe_band": {
            k: dict(v) for k, v in probe_verdict.items()},
        "probe_band_definition": "low:<0.4, middle:[0.4,0.6), high:>=0.6 (five-bin RAW_SCORE_BANDS grouped)",
    })
    if group == "F_fast":
        na = {"status": "N/A",
              "reason": "F 快判 schema 只输出总体 verdict/report，无 local_manipulation 与 suspicious_regions，局部证据采纳指标不适用"}
        base.update({
            "trufor_high_response_high_reliability": na,
            "trufor_high_response_mid_low_reliability": na,
            "pim_same_region_with_trufor": na,
            "edited_expert_hit_but_not_tampered": na,
            "unedited_expert_false_response_filtered": na,
            "expert_itself_missed_true_edit": {
                "expert_missed_edited_n": len(expert_missed_edited),
                "note": "expert-only diagnostic; F has no local final decision",
            },
            "edited_local_miss_breakdown": na,
        })
        return base
    base.update({
        "trufor_high_response_high_reliability": trufor_cases(True),
        "trufor_high_response_mid_low_reliability": trufor_cases(False),
        "pim_same_region_with_trufor": local_summary(same_subset),
        "edited_expert_hit_but_not_tampered": {
            "edited_expert_hits_n": len(hit_edited),
            "not_tampered_n": len(hit_not_tampered),
            "not_tampered_local_expert_called_n": len(hit_not_tampered_called),
            "not_tampered_local_expert_uncalled_n": len(
                hit_not_tampered_uncalled),
            "sample_ids": [r["sample_id"] for r, _ in hit_not_tampered],
        },
        "unedited_expert_false_response_filtered": {
            "unedited_expert_has_high_n": len(false_resp),
            "filtered_to_not_tampered_n": len(filtered_not_tampered),
            "filtered_non_tampered_n": len(filtered_non_tampered),
            "still_tampered_fp_n": len(false_resp) - len(filtered_non_tampered),
        },
        "expert_itself_missed_true_edit": {
            "expert_missed_edited_n": len(expert_missed_edited),
            "agent_also_missed_n": len(expert_missed_agent_miss),
            "agent_tampered_despite_expert_miss_n": (
                len(expert_missed_edited) - len(expert_missed_agent_miss)),
            "note": "expert miss = neither TruFor nor PIM map>=0.5 bbox IoU>=0.1; masks offline only",
        },
        "edited_local_miss_breakdown": {
            "total_local_miss_n": len(local_miss),
            "local_expert_uncalled_with_expert_hit_n": len(uncalled_miss),
            "called_with_expert_hit_unadopted_n": len(
                called_unadopted_miss),
            "expert_itself_missed_n": sum(
                1 for r, e in local_miss
                if not r["expert"].get("expert_any_map_hit")),
        },
    })
    return base


def _synthesis_audit(rows: list[dict], group: str) -> dict:
    entries = [(r, r["groups"].get(group)) for r in rows
               if r["groups"].get(group) and
               r["groups"][group].get("available")]
    if group not in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        return {"applicable": False, "status": "N/A",
                "reason": "fast 模式无独立 synthesis"}
    if not entries:
        return {"applicable": True, "status": "not_run", "n": 0}
    status_counts = Counter(e.get("synthesis_status") for _, e in entries)
    frozen_ok = sum(bool(e.get("synthesis_frozen_fields_preserved"))
                    for _, e in entries)
    evidence_ok = sum(bool(e.get("synthesis_evidence_chain_preserved"))
                      for _, e in entries)
    completed_entries = [(r, e) for r, e in entries
                         if e.get("synthesis_status") == "completed"]
    completed_frozen_ok = sum(
        bool(e.get("synthesis_frozen_fields_preserved"))
        for _, e in completed_entries)
    completed_evidence_ok = sum(
        bool(e.get("synthesis_evidence_chain_preserved"))
        for _, e in completed_entries)
    finding_counts = Counter()
    defects = warnings = 0
    jargon_samples = []
    semantic_samples = {}
    numeric_total = numeric_supported = 0
    bbox_total = bbox_unsupported = 0
    percent_total = percent_unsupported = 0
    cjk_lengths = []
    for r, e in completed_entries:
        text = e.get("synthesis") or ""
        cjk_lengths.append(len(re.findall(r"[一-鿿]", text)))
        trace = _load_trace(e)
        if SYNTH_HELPERS:
            try:
                allowed, bboxes = _allowed_measurements(
                    trace, e, e.get("suspicious_regions") or [])
                decs = [float(x) for x in NUM_RE.findall(text)]
                numeric_total += len(decs)
                numeric_supported += sum(
                    1 for d in decs if _value_supported(d, allowed))
                bboxes_claimed = [
                    tuple(int(x) for x in m.groups())
                    for m in BBOX_RE.finditer(text)]
                bbox_total += len(bboxes_claimed)
                bbox_unsupported += sum(
                    1 for b in bboxes_claimed if b not in bboxes)
                percents = [float(x) for x in PERCENT_RE.findall(text)]
                percent_total += len(percents)
                percent_unsupported += sum(
                    1 for p in percents
                    if not _value_supported(p, allowed))
                findings = _findings_for_synthesis(
                    text, label="base200_14142", record=e, trace=trace,
                    frozen_regions=e.get("suspicious_regions") or [],
                    report=e.get("report") or "",
                    reasoning=r.get("reasoning") or "")
                for f in findings:
                    if f.get("kind") != "summary_signal":
                        finding_counts[f.get("kind")] += 1
                        if f.get("severity") == "defect":
                            defects += 1
                        elif f.get("severity") == "warning":
                            warnings += 1
            except Exception as exc:  # noqa: BLE001
                finding_counts["check_error:" + type(exc).__name__] += 1
            try:
                sem = _semantic_checks(text, e, trace)
                if sem:
                    semantic_samples[r["sample_id"]] = sem
            except Exception:  # noqa: BLE001
                pass
            try:
                jarg = _natural_jargon(text)
                if jarg:
                    jargon_samples.append({"sample_id": r["sample_id"],
                                           "hits": jarg})
            except Exception:  # noqa: BLE001
                pass
    completed = status_counts.get("completed", 0)
    numeric_unsupported = max(0, numeric_total - numeric_supported)
    cite_total = numeric_total + bbox_total + percent_total
    cite_bad = numeric_unsupported + bbox_unsupported + percent_unsupported
    return {
        "applicable": True, "status": "ok", "n": len(entries),
        "status_counts": dict(status_counts),
        "skipped_reasons": dict(Counter(
            str(e.get("synthesis_failure_reason"))
            for _, e in entries
            if e.get("synthesis_status") not in (None, "completed"))),
        "completed": completed,
        "failed": status_counts.get("failed", 0),
        "skipped_invalid_verdict": status_counts.get(
            "skipped_invalid_verdict", 0),
        "success_rate": round(completed / len(entries), 4),
        "frozen_fields_preserved": frozen_ok,
        "frozen_fields_preserved_rate": round(frozen_ok / len(entries), 4),
        "completed_frozen_fields_preserved": completed_frozen_ok,
        "completed_frozen_fields_preserved_rate": round(
            completed_frozen_ok / len(completed_entries), 4)
        if completed_entries else None,
        "evidence_chain_preserved": evidence_ok,
        "evidence_chain_preserved_rate": round(evidence_ok / len(entries), 4),
        "completed_evidence_chain_preserved": completed_evidence_ok,
        "completed_evidence_chain_preserved_rate": round(
            completed_evidence_ok / len(completed_entries), 4)
        if completed_entries else None,
        "call_attempts": sum(int(e.get("synthesis_call_attempts") or 0)
                             for _, e in entries),
        "retries": sum(int(e.get("synthesis_retry_count") or 0)
                       for _, e in entries),
        "truncated": sum(bool(e.get("synthesis_truncated"))
                         for _, e in entries),
        "avg_cjk_chars": round(statistics.mean(cjk_lengths), 1)
        if cjk_lengths else None,
        "avg_cjk_chars_denominator": len(cjk_lengths),
        "numeric_claims_total": numeric_total,
        "numeric_claims_supported": numeric_supported,
        "bbox_claims_total": bbox_total,
        "bbox_claims_unsupported": bbox_unsupported,
        "percent_claims_total": percent_total,
        "percent_claims_unsupported": percent_unsupported,
        "citation_claims_total": cite_total,
        "citation_claims_supported": max(0, cite_total - cite_bad),
        "evidence_citation_accuracy": round(
            max(0, cite_total - cite_bad) / cite_total, 4)
        if cite_total else None,
        "findings_counts": dict(finding_counts),
        "defect_total": defects, "warning_total": warnings,
        "jargon_leakage_samples": jargon_samples,
        "jargon_leakage_sample_count": len(jargon_samples),
        "semantic_issue_samples": semantic_samples,
        "semantic_issue_sample_count": len(semantic_samples),
    }


def _load_trace(entry: dict) -> dict:
    p = entry.get("trace_path")
    if not p:
        return {}
    pp = Path(p)
    if not pp.is_absolute():
        pp = ROOT / pp
    try:
        return _read_json(pp) if pp.exists() else {}
    except Exception:  # noqa: BLE001
        return {}


def _cost_metrics(rows: list[dict], group: str, experts_by_sid: dict) -> dict:
    entries = [(r, r["groups"].get(group)) for r in rows
               if r["groups"].get(group) and
               r["groups"][group].get("available")]
    base = {"n": len(entries)}
    if not entries:
        base.update({"status": "not_run"})
        return base
    if group in ("A_probe", "B_trufor", "C_pim"):
        tool = {"A_probe": "probe", "B_trufor": "trufor",
                "C_pim": "pim"}[group]
        elapsed = [e.get("elapsed_s") for _, e in entries]
        base.update({
            "status": "ok",
            "group_type": "single_expert",
            "expert_inference_s": _stats(elapsed),
            "single_expert_inference_s": _stats(elapsed),
            "cached_investigation_s": {"status": "N/A"},
            "synthesis_s": {"status": "N/A"},
            "agent_full_cached_s": {"status": "N/A"},
            "estimated_no_cache_end_to_end_s": {
                **_stats(elapsed), "formula": "single expert actual inference"},
            "model_turns": {"status": "N/A"},
            "tokens": {"status": "N/A"},
            "format_retries": None,
            "truncation": None,
            "budget_exhaustion": None,
            "label_consistency_failures": None,
            "evidence_check_failures": None,
            "peak_vram_gb": None,
        })
        return base
    # Agent groups
    lookup_s = [e.get("expert_lookup_s") for _, e in entries]
    cold_estimates = []
    est_nocache = []
    for r, e in entries:
        sid = r["sample_id"]
        exp = experts_by_sid.get(sid) or {}
        order = e.get("executed_order") or []
        cold = 0.0
        for tool in set(order):
            rec = exp.get(tool) or {}
            t = rec.get("elapsed_s")
            if isinstance(t, (int, float)):
                cold += float(t)
        cold_estimates.append(cold)
        elapsed = e.get("elapsed_s")
        lookup = e.get("expert_lookup_s")
        if isinstance(elapsed, (int, float)):
            est_nocache.append(max(0.0, float(elapsed)
                                   - float(lookup or 0.0) + cold))
    inv = [e.get("investigation_elapsed_s") for _, e in entries]
    syn = [e.get("synthesis_elapsed_s") for _, e in entries
           if group != "F_fast"]
    full = [e.get("elapsed_s") for _, e in entries]
    turns = [e.get("model_turns") for _, e in entries]
    in_tok = [e.get("investigation_input_tokens") for _, e in entries]
    gen_tok = [e.get("investigation_generated_tokens") for _, e in entries]
    syn_in = [e.get("synthesis_input_tokens") for _, e in entries
              if group != "F_fast"]
    syn_gen = [e.get("synthesis_generated_tokens") for _, e in entries
               if group != "F_fast"]
    halting = Counter(str(e.get("halting_reason")) for _, e in entries)
    budget_exhausted = sum(
        1 for _, e in entries
        if any(k in str(e.get("halting_reason") or "").lower()
               for k in ("budget", "exhaust", "info_gain", "forced")))
    label_fail = sum(
        1 for _, e in entries
        if e.get("verdict_validation_failed") is True
        or (isinstance(e.get("verdict_validation"), dict)
            and e["verdict_validation"].get("status") == "failed"))
    evid_fail = sum(1 for _, e in entries
                    if e.get("evidence_check_status") == "failed")
    base.update({
        "status": "ok",
        "group_type": "agent",
        "expert_inference_s": _stats(
            [e.get("expert_inference_s") for _, e in entries]),
        "expert_lookup_s": _stats(lookup_s),
        "cold_expert_estimate_s": _stats(cold_estimates),
        "cached_investigation_s": _stats(inv),
        "synthesis_s": (_stats(syn) if group != "F_fast" else {
            "status": "N/A"}),
        "agent_full_cached_s": _stats(full),
        "estimated_no_cache_end_to_end_s": {
            **_stats(est_nocache),
            "formula": "measured agent full cached elapsed - cached expert lookup "
                       "time + sum of actual cold inference time for executed experts",
        },
        "model_turns": _stats(turns),
        "tokens": {
            "investigation_input": _stats(in_tok),
            "investigation_generated": _stats(gen_tok),
            "synthesis_input": (_stats(syn_in) if group != "F_fast"
                                else {"status": "N/A"}),
            "synthesis_generated": (_stats(syn_gen) if group != "F_fast"
                                    else {"status": "N/A"}),
            "total_input": _stats([
                (a or 0) + (b or 0) for a, b in zip(
                    in_tok,
                    syn_in if group != "F_fast" else [0] * len(in_tok))]),
            "total_generated": _stats([
                (a or 0) + (b or 0) for a, b in zip(
                    gen_tok,
                    syn_gen if group != "F_fast" else [0] * len(gen_tok))]),
        },
        "format_retries": {
            "total": sum(int(e.get("format_retries") or 0)
                         for _, e in entries),
            "samples": sum(1 for _, e in entries
                           if int(e.get("format_retries") or 0) > 0),
        },
        "truncation": {
            "total_calls": sum(int(e.get("truncated_calls") or 0)
                               for _, e in entries),
            "samples": sum(1 for _, e in entries
                           if int(e.get("truncated_calls") or 0) > 0),
            "synthesis_truncated_samples": sum(
                1 for _, e in entries if e.get("synthesis_truncated")),
        },
        "protocol_violations_total": sum(
            int(e.get("protocol_violations") or 0) for _, e in entries),
        "halting_reasons": dict(halting),
        "budget_exhaustion": budget_exhausted,
        "label_consistency_failures": label_fail,
        "evidence_check_failures": evid_fail,
        "peak_vram_gb_max": max(
            [float(e.get("peak_vram_gb") or 0) for _, e in entries] or [0.0]),
        "peak_vram_gb_mean": round(statistics.mean(
            [float(e.get("peak_vram_gb") or 0) for _, e in entries]), 4),
        "synthesis": _synthesis_audit(rows, group),
    })
    return base


def _mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / (2 ** n)
    # Keep precision for tiny exact two-sided p values instead of rounding
    # them down to 0.0 in the summary table.
    return float(f"{min(1.0, 2.0 * tail):.10g}")


def _paired_tests(rows: list[dict], metric: str) -> list[dict]:
    if metric == "overall":
        groups = OVERALL_GROUPS
    else:
        groups = LOCAL_GROUPS
    tests = []
    for i, g1 in enumerate(groups):
        for g2 in groups[i + 1:]:
            both = []
            for r in rows:
                e1 = r["groups"].get(g1) or {}
                e2 = r["groups"].get(g2) or {}
                if not (e1.get("available") and e2.get("available")):
                    continue
                if metric == "overall":
                    c1 = bool(e1.get("overall_correct"))
                    c2 = bool(e2.get("overall_correct"))
                else:
                    c1 = (e1.get("local_pred") == r["truth_local"])
                    c2 = (e2.get("local_pred") == r["truth_local"])
                both.append((c1, c2))
            if not both:
                continue
            b = sum(1 for c1, c2 in both if c1 and not c2)
            c = sum(1 for c1, c2 in both if not c1 and c2)
            tests.append({
                "comparison": f"{g1} vs {g2}",
                "metric": metric,
                "n": len(both),
                "first_correct_second_wrong": b,
                "first_wrong_second_correct": c,
                "net_wins_first_minus_second": b - c,
                "mcnemar_exact_p_two_sided": _mcnemar_exact(b, c),
                "first_correct": sum(c1 for c1, _ in both),
                "second_correct": sum(c2 for _, c2 in both),
            })
    return tests


def _per_dataset(rows: list[dict]) -> dict:
    out = {}
    for ds in DATASETS:
        sub = [r for r in rows if r["dataset"] == ds]
        if not sub:
            continue
        out[ds] = {
            "n": len(sub),
            "overall": {g: _overall_metrics(sub, g)
                        for g in OVERALL_GROUPS},
            "local": {g: _local_metrics(sub, g) for g in LOCAL_GROUPS},
        }
    return out


def _historical_comparison(exp_dir: Path, rows: list[dict]) -> dict:
    ref_dir = exp_dir / "reference_14112"
    summary_path = ref_dir / "summary.json"
    per_image_path = ref_dir / "per_image.json"
    if not summary_path.exists():
        return {"available": False}
    hist_summary = _read_json(summary_path)
    hist_rows = _read_json(per_image_path) if per_image_path.exists() else []
    hb = {r["sample_id"]: r for r in hist_rows}
    mapping = {"F_fast": "fast", "G_auto_deep": "auto_deep",
               "E_fixed_triple": "fixed_deep"}
    changes = {}
    new_by = {r["sample_id"]: r for r in rows}
    for new_group, old_arm in mapping.items():
        items = []
        counts = Counter()
        for sid, r in new_by.items():
            e = (r["groups"].get(new_group) or {})
            h = hb.get(sid)
            if not e.get("available") or not h:
                continue
            nv, nh = e.get("verdict"), h.get(f"{old_arm}_verdict")
            nl = e.get("local") if e.get("local_applicable") else None
            hl = h.get(f"{old_arm}_local") if old_arm != "fast" else None
            n_ok = nv == r["truth"]
            h_ok = nh == r["truth"]
            item = {
                "sample_id": sid, "dataset": r["dataset"],
                "truth": r["truth"], "truth_local": r["truth_local"],
                "new_verdict": nv, "hist_verdict": nh,
                "new_local": nl, "hist_local": hl,
                "new_correct": n_ok, "hist_correct": h_ok,
                "new_abstain": bool(e.get("abstain")),
                "hist_abstain": nh in ("Uncertain", None),
                "new_real_fp": r["truth"] == "Real" and nv == "Fake",
                "hist_real_fp": r["truth"] == "Real" and nh == "Fake",
            }
            if old_arm != "fast":
                item["new_local_tampered"] = nl == "Tampered"
                item["hist_local_tampered"] = hl == "Tampered"
                item["new_local_fp"] = (
                    r["truth_local"] != "Tampered" and nl == "Tampered")
                item["hist_local_fp"] = (
                    r["truth_local"] != "Tampered" and hl == "Tampered")
                if r["truth_local"] == "Tampered":
                    if nl == "Tampered" and hl != "Tampered":
                        counts["local_new_correct"] += 1
                    if hl == "Tampered" and nl != "Tampered":
                        counts["local_lost_correct"] += 1
                else:
                    if nl == "Tampered" and hl != "Tampered":
                        counts["local_new_fp"] += 1
                    if hl == "Tampered" and nl != "Tampered":
                        counts["local_removed_fp"] += 1
            if n_ok and not h_ok:
                counts["overall_new_correct"] += 1
            if h_ok and not n_ok:
                counts["overall_lost_correct"] += 1
            if item["new_real_fp"] and not item["hist_real_fp"]:
                counts["new_real_fp"] += 1
            if item["hist_real_fp"] and not item["new_real_fp"]:
                counts["removed_real_fp"] += 1
            if item["new_abstain"] and not item["hist_abstain"]:
                counts["new_abstain"] += 1
            if item["hist_abstain"] and not item["new_abstain"]:
                counts["removed_abstain"] += 1
            items.append(item)
        changes[new_group] = {
            "historical_arm": old_arm,
            "n": len(items),
            "counts": dict(counts),
            "items": items,
        }
    hist_config = {
        "source_branch": "exp/base200-baseline-20261208",
        "source_commit": "3d684271",
        "historical_base_commit": "176b03689b7269a1c3c2bc51d95110fa92577dd6",
        "new_base_commit": "5d8e603a23bda7f2b9aa0c39aad294e8a32513cd",
        "historical_gpu": "NVIDIA GeForce RTX 4090 49,140 MiB (run_config)",
        "new_gpu": "NVIDIA GeForce RTX 4080 SUPER 32,760 MiB (actual environment)",
        "historical_fast_prompt": {
            "chars": 27754, "sha256_prefix16": "7d4bfa117fab7a84"},
        "historical_deep_prompt": {
            "chars": 40758, "sha256_prefix16": "58355f92451b7248"},
        "new_formal_deep_prompt_3tool": {
            "chars": 44569, "sha256_prefix16": "8270f418371e3fea"},
        "historical_synthesis": "无 §14.141 独立 natural_report_v3 synthesis；报告来自结案字段",
        "new_deep_synthesis": "冻结裁决后独立 synthesis natural_report_v3，max_new_tokens=1024",
        "historical_deep_max_new_tokens": 1024,
        "new_deep_investigation_max_new_tokens": 2048,
        "historical_fixed_deep_wrapper": "run_deep_eval7.FixedThenQwen(allow_followup=False, 末尾附加固定工具序列完成提示)",
        "new_fixed_wrapper": "mllm.fixed_dual.FixedDualMLLM（无末尾附加提示；D 仅两工具池，E 三工具池）",
        "controller_policy_base": "当前 main 正式 Base 5d8e603a vs 历史 176b0368；提示词/证据包/LAST CHECK/标签一致性/报告层均有后续演化，比较需按同口径注明差异",
        "historical_evidence_paths": "同一锁定 samples_200.json（sha256 1801031b…）：样本 path 字段均为 dataset/...jpg；trace image_path 为绝对 dataset 路径，证据条目使用匿名 image_map/evidence_id；专家缓存位于 sft_data/five_dataset_200_20261208/cache",
        "new_evidence_paths": "复用同一 samples_200.json 与样本/掩码/匿名证据路径；本轮专家缓存为全新 sft_data/base200_full_comparison_14142_20261216/cache（未复用历史缓存）；deep 证据包/报告层使用当前 Base 5d8e603a（3 工具提示 44,569 chars；D 固定双专家为 2 工具 40,808 chars）",
        "historical_metric_differences": "历史 §14.112：fast/auto_deep/fixed_deep；无 D 固定双专家臂、无冻结裁决后的独立 natural_report_v3 synthesis；历史 fixed_deep 为三专家固定；历史记录缺少本轮扩展的自主性细分/采纳审计/stage_timing/token/格式重试等字段，指标口径按本轮七组扩展（D/E/F/G 自主性、采纳归因、McNemar、synthesis 审计），数值不可直接等同于同口径增益",
        "historical_metrics": hist_summary.get("metrics", {}),
        "historical_experts": hist_summary.get("experts", {}),
        "historical_summary_overall": {
            "n": hist_summary.get("n"),
            "metrics": hist_summary.get("metrics", {}),
        },
    }
    return {"available": True, "config_differences": hist_config,
            "paired_changes": changes}


def _make_cases(rows: list[dict], summary: dict) -> str:
    lines = ["# §14.142 典型与逐图对照案例", "",
             "生成时间：" + now_iso(),
             "说明：真值与掩码仅用于离线分析；历史对照来自 §14.112 汇总。", ""]
    lines += ["## 1. 单专家与 Agent 关键案例", ""]
    # New-correct / lost changes vs historical per paired mapping.
    for new_group, info in (summary.get("historical_comparison", {})
                             .get("paired_changes", {}) or {}).items():
        counts = info.get("counts") or {}
        lines += [f"### {GROUP_LABELS[new_group]} ↔ 历史 {info.get('historical_arm')}", "",
                  f"- 总体新挽回正确：{counts.get('overall_new_correct', 0)}；"
                  f"新丢失正确：{counts.get('overall_lost_correct', 0)}；"
                  f"新增真图FP：{counts.get('new_real_fp', 0)}；"
                  f"移除真图FP：{counts.get('removed_real_fp', 0)}；"
                  f"局部新挽回：{counts.get('local_new_correct', 0)}；"
                  f"局部丢失：{counts.get('local_lost_correct', 0)}；"
                  f"新增局部FP：{counts.get('local_new_fp', 0)}；"
                  f"移除局部FP：{counts.get('local_removed_fp', 0)}。", ""]
        interesting = []
        for it in info.get("items") or []:
            if (it["new_correct"] != it["hist_correct"]
                    or it.get("new_local_tampered") != it.get("hist_local_tampered")
                    or it.get("new_real_fp") != it.get("hist_real_fp")
                    or it.get("new_abstain") != it.get("hist_abstain")):
                interesting.append(it)
        for it in interesting[:100]:
            lines.append(
                f"- `{it['sample_id']}` [{it['dataset']}] truth={it['truth']}/"
                f"{it['truth_local']}: 新={it['new_verdict']}/{it['new_local']} "
                f"历史={it['hist_verdict']}/{it['hist_local']}")
        if len(interesting) > 100:
            lines.append(f"- …其余 {len(interesting) - 100} 条见 per_image.json")
        lines.append("")
    # Expert-missed, unadopted, filtered, and single-expert contradicting cases.
    lines += ["## 2. 证据采纳与专家互补案例", ""]
    for r in rows:
        if r["truth_local"] != "Tampered":
            continue
        ex = r["expert"]
        if not ex.get("expert_any_map_hit"):
            continue
        for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
            e = r["groups"].get(g) or {}
            if e.get("available") and e.get("local") != "Tampered":
                lines.append(
                    f"- 专家命中但 {g} 未判 Tampered：`{r['sample_id']}` "
                    f"[{r['dataset']}] truth={r['truth_local']}，"
                    f"专家 hit(TruFor={ex.get('trufor_map_hit')},PIM={ex.get('pim_map_hit')})，"
                    f"Agent={e.get('local')}，调用={e.get('executed_order')}")
    # Cases where final Tampered but localization wrong or expert miss.
    lines += ["", "### 最终 Tampered 且定位正确/失败案例（样本）", ""]
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        picked = []
        for r in rows:
            e = r["groups"].get(g) or {}
            if (r["truth_local"] == "Tampered" and e.get("available")
                    and e.get("local") == "Tampered"):
                picked.append(
                    f"`{r['sample_id']}` hit={e.get('region_hit')} "
                    f"bboxIoU={e.get('region_iou_bbox')}")
        lines.append(f"- {g} 编辑图 final Tampered {len(picked)} 张：" +
                     "；".join(picked[:25]) + (" …" if len(picked) > 25 else ""))
    lines += ["", "## 3. 单专家分数案例", ""]
    # PROBE false negatives / false positives, TruFor/PIM localization misses.
    a_fp = [r["sample_id"] for r in rows
            if r["truth"] == "Real" and (r["groups"].get("A_probe") or {}).get("verdict") == "Fake"]
    a_fn = [r["sample_id"] for r in rows
            if r["truth"] == "Fake" and (r["groups"].get("A_probe") or {}).get("verdict") == "Real"]
    lines.append(f"- PROBE 真图 FP（{len(a_fp)}）：" + "，".join(a_fp[:60]))
    lines.append(f"- PROBE Fake 漏检（{len(a_fn)}）：" + "，".join(a_fn[:60]))
    missed = [r["sample_id"] for r in rows
              if r["truth_local"] == "Tampered"
              and not r["expert"].get("expert_any_map_hit")]
    lines.append(f"- TruFor/PIM 均未定位命中的编辑图（{len(missed)}）："
                 + "，".join(missed[:80]))
    lines += ["", "## 4. 逐图弃权、真图FP、局部误报与漏判清单", ""]
    for g in OVERALL_GROUPS:
        if m := summary["metrics"][g]["overall"]:
            if m.get("status") != "ok":
                continue
            abst = [r["sample_id"] for r in rows
                    if r["groups"].get(g, {}).get("available")
                    and r["groups"][g].get("overall_pred") in ABSTAIN_LABELS]
            fp = [r["sample_id"] for r in rows
                  if r["truth"] == "Real"
                  and (r["groups"].get(g) or {}).get("overall_pred") == "Fake"]
            fn = [r["sample_id"] for r in rows
                  if r["truth"] == "Fake"
                  and (r["groups"].get(g) or {}).get("overall_pred") == "Real"]
            lines.append(
                f"- {GROUP_LABELS[g]} 总体弃权({len(abst)})："
                + ("，".join(abst[:80]) or "无")
                + f"；真图FP({len(fp)})：" + ("，".join(fp[:60]) or "无")
                + f"；Fake漏检({len(fn)})：" + ("，".join(fn[:60]) or "无"))
    for g in LOCAL_GROUPS:
        m = summary["metrics"][g]["local"]
        if m.get("status") != "ok":
            continue
        abst = [r["sample_id"] for r in rows
                if r["truth_local"] == "Tampered"
                and (r["groups"].get(g) or {}).get("local_pred") in ABSTAIN_LABELS]
        fp = [r["sample_id"] for r in rows
              if r["truth_local"] != "Tampered"
              and (r["groups"].get(g) or {}).get("local_pred") == "Tampered"]
        fn = [r["sample_id"] for r in rows
              if r["truth_local"] == "Tampered"
              and (r["groups"].get(g) or {}).get("local_pred") == "Not tampered"]
        retained = [r["sample_id"] for r in rows
                    if r["truth_local"] == "Tampered"
                    and (r["groups"].get(g) or {}).get("local_pred") == "Uncertain"
                    and (r["groups"].get(g) or {}).get("suspicious_region_count", 0) > 0]
        lines.append(
            f"- {GROUP_LABELS[g]} 局部：编辑弃权({len(abst)})："
            + ("，".join(abst[:60]) or "无")
            + f"；未编辑局部FP({len(fp)})：" + ("，".join(fp[:60]) or "无")
            + f"；编辑Not tampered漏判({len(fn)})：" + ("，".join(fn[:60]) or "无")
            + f"；Uncertain保留候选({len(retained)})：" + ("，".join(retained[:40]) or "无"))
    return "\n".join(lines) + "\n"


def _fmt(v, digits=3):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


def _build_report(summary: dict) -> tuple[str, str]:
    m = summary["metrics"]
    lines = [
        "# §14.142 正式 Base 200 图七组横向评测报告",
        "",
        f"- 生成时间：{summary['generated_at']}",
        f"- 当前范围：batch 1..{summary['through_batch']}，"
        f"scope={summary['n_scope']} 张，"
        f"七组记录状态：" + "，".join(
            f"{g}={m[g]['overall'].get('n_available', 0)}/"
            f"{m[g]['local'].get('n_available', 0)}"
            for g in EXP_GROUPS),
        f"- 清单：`sft_data/base200_full_comparison_14142_20261216/samples_200.json`"
        "（与 §14.112 锁定 200 图一致：GenImage/MNW/AutoSplice/Columbia/EditBench 各 40；"
        "Real 80 / Fake 120；纯生成 60、真实底图编辑 40、生成底图再编辑 20）。",
        "- 模型：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16、greedy、non-thinking、无 LoRA；"
        "深判 max_new_tokens=2048，独立 synthesis max_new_tokens=1024；"
        "所有 MLLM 输出本轮新生成，专家原始输出每图 fresh 推理一次后供缓存读取。",
        f"- 环境：{summary['environment'].get('gpu')}",
        f"- 运行时/记录失败：{len(summary.get('failures') or [])}；弃权与 synthesis 跳过/失败按正式口径在分母中保留并单列。",
        "",
        "## 1. 总体真假判定（总体正确/200、Fake 检出/120、Real 正确/80、Real FP/80、弃权率、P/R/F1/BA、确定样本准确率与覆盖率、三类编辑/生成检测）",
        "",
        "| 组 | n | 正确 | 弃权 | 真图FP | Fake检出 | 精度 | 召回 | F1 | BA | 确定准确/覆盖 | 纯生成 | 真实底图编辑 | 生成底图再编辑 | AUROC/AP |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g in OVERALL_GROUPS:
        x = m[g]["overall"]
        if x.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — | — | — | — | — | — | — | — |")
            continue
        det = f"{x['determined_accuracy']:.3f}/{x['coverage']:.3f}" if x.get("determined_accuracy") is not None else "—"
        auroc = (f"{x.get('auroc_fake')}/{x.get('ap_fake')}"
                 if g == "A_probe" else "—")
        lines.append(
            f"| {GROUP_LABELS[g]} | {x['n']} | {x['correct']} | {x['abstain']} | "
            f"{x['real_false_positive']}/{x['real_n']} | {x['fake_detected']}/{x['fake_n']} | "
            f"{_fmt(x['precision'])} | {_fmt(x['recall'])} | {_fmt(x['f1'])} | "
            f"{_fmt(x['balanced_accuracy'])} | {det} | "
            f"{x['pure_generated_fake']}/{x['pure_generated_n']} | "
            f"{x['real_base_edited_fake']}/{x['real_base_edited_n']} | "
            f"{x['generated_base_edited_fake']}/{x['generated_base_edited_n']} | {auroc} |")
    xa = m["A_probe"]["overall"]
    if xa.get("status") == "ok":
        sd = xa.get("score_distribution") or {}
        lines += ["", f"- A PROBE 分数分布：均值 {_fmt(sd.get('mean'),4)}、中位 "
                  f"{_fmt(sd.get('median'),4)}、P10/P25/P75/P90="
                  f"{_fmt(sd.get('p10'),4)}/{_fmt(sd.get('p25'),4)}/"
                  f"{_fmt(sd.get('p75'),4)}/{_fmt(sd.get('p90'),4)}；"
                  f"AUROC={_fmt(xa.get('auroc_fake'),4)}，AP={_fmt(xa.get('ap_fake'),4)}。"]
    lines += ["", "> B/C 无原生总体真伪裁决；C 不把异常图峰值当作总体真实性分数，故总体栏 N/A。", ""]
    lines += [
        "## 2. 局部编辑与定位",
        "",
        "| 组 | 编辑局部阳性(Tampered)/60 | 未编辑局部FP/140 | 未编辑局部正确/140 | 局部弃权(编辑) | P/R/F1 | 局部专家覆盖 | 专家热图命中(编辑) | 已调用专家热图命中(编辑) | Agent区域定位命中(编辑) | 最终Tampered+定位正确/60 | 全部编辑bbox/mask IoU | 最终Tampered子集bbox/mask IoU | 总体+局部同时正确 | 真实底图/生成底图编辑Tampered |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for g in LOCAL_GROUPS:
        x = m[g]["local"]
        if x.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — | — | — | — | — | — | — | — |")
            continue
        both = (f"{sum(1 for r in summary['_rows'] if r['groups'].get(g,{}).get('both_correct'))}/{x['n_available']}"
                if g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep") else "—")
        prf = (f"{_fmt(x['precision'])}/{_fmt(x['recall'])}/{_fmt(x['f1'])}")
        iou_all = (f"{_fmt(x['all_edited_iou_bbox_mean'])}/"
                   f"{_fmt(x['all_edited_iou_mask_mean'])}")
        iou_fin = (f"{_fmt(x['final_tampered_subset_iou_bbox_mean'])}/"
                   f"{_fmt(x['final_tampered_subset_iou_mask_mean'])}"
                   f" (n={x['final_tampered_subset_n']})")
        if g in ("B_trufor", "C_pim"):
            expert_hit = f"{x['edited_localization_hit']}/{x['edited_n']}"
            called_hit = f"{x['edited_localization_hit']}/{x['edited_n']}"
            agent_region_hit = "—"
            expected_sep = (f"{x['real_base_edited_detected']}/{x['real_base_edited_n']}/"
                            f"{x['generated_base_edited_detected']}/{x['generated_base_edited_n']}")
        else:
            expert_hit = f"{x.get('expert_heatmap_hit_edited', 0)}/{x['edited_n']}"
            called_hit = f"{x.get('called_expert_heatmap_hit_edited', 0)}/{x['edited_n']}"
            agent_region_hit = f"{x['edited_localization_hit']}/{x['edited_n']}"
            expected_sep = (f"{x['real_base_edited_detected']}/{x['real_base_edited_n']}/"
                            f"{x['generated_base_edited_detected']}/{x['generated_base_edited_n']}")
        lines.append(
            f"| {GROUP_LABELS[g]} | {x['edited_detected']}/{x['edited_n']} | "
            f"{x['local_false_positive']}/{x['unedited_n']} | "
            f"{x['unedited_local_correct']}/{x['unedited_n']} | "
            f"{x['local_abstain_edited']} | {prf} | "
            f"{_fmt(x['local_expert_coverage'])} | {expert_hit} | {called_hit} | "
            f"{agent_region_hit} | "
            f"{x['final_tampered_and_localization_correct']}/{x['edited_n']} | "
            f"{iou_all} | {iou_fin} | {both} | {expected_sep} |")
    lines += ["",
              "- 局部指标口径：B TruFor 用图级 score>=0.5 作局部阳性决策（§14.112）；C PIM 用异常图 map>=0.5 has_high 作局部阳性决策（无原生图级分数）；D/E/G 为最终 local_manipulation=Tampered。"
              "`专家热图命中(编辑)` 是专家 map>=0.5 候选框 bbox IoU>=0.1 的编辑图数（B/C 自身热图；D/E/G 为 TruFor/PIM 任一命中）；`已调用专家热图命中` 限定 Agent 实际调用到的专家；"
              "`Agent区域定位命中` 为编辑图最终 suspicious_regions（含保留候选的 Uncertain）bbox IoU>=0.1 数量；`最终Tampered+定位正确` 还在最终 Tampered 的编辑图上统计命中，二者分开保留。",
              "- `全部编辑 IoU` 按 §14.112 区域方法：Agent 输出 suspicious_regions 归一化 1000 坐标，"
              "空区域按 0 计入；B/C 使用 map>=0.5 高响应对应候选框，"
              "保留原 §14.112 的“非空候选均值”口径并另在 summary 给出 zero-imputed 值。",
              "- `最终Tampered子集 IoU` 限定最终 local_manipulation=Tampered 的编辑图；"
              "若最终 Uncertain 仍保留 suspicious_regions，其候选框计入全部编辑 IoU 但不计入最终 Tampered 子集；"
              "本表相关 Uncertain 保留候选数见 summary 各组的 `uncertain_with_retained_regions`。",
              "- `真实底图/生成底图编辑Tampered` 列为 `真实底图编辑命中/40 / 生成底图编辑命中/20`。",
              ""]
    # per dataset table
    lines += ["## 3. 五数据集对照", "",
              "| 数据集 | n | A 正确 | B 编辑定位命中 | C 编辑定位命中 | D 总/局 | E 总/局 | F 总/弃 | G 总/局 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for ds, d in summary["per_dataset"].items():
        def ov(g):
            x = d["overall"].get(g) or {}
            if x.get("status") != "ok":
                return "—"
            return f"{x['correct']}/{x['abstain']}"
        def loc(g):
            x = d["local"].get(g) or {}
            if x.get("status") != "ok":
                return "—"
            return f"{x['edited_detected']}/{x['local_false_positive']}"
        lines.append(
            f"| {ds} | {d['n']} | {ov('A_probe')} | "
            f"{loc('B_trufor')} | {loc('C_pim')} | {loc('D_fixed_dual')} | "
            f"{loc('E_fixed_triple')} | {ov('F_fast')} | {loc('G_auto_deep')} |")
    lines += ["", "> D/E/G 的局部栏为 编辑图Tampered/未编辑图局部FP；A/F 无局部判定。", ""]
    lines += ["### 3.1 单专家按数据集响应强度、可靠性与定位", "",
              "| 数据集 | n | B 编辑/未编辑 n | B 局部T / FP | B 定位命中/编辑 | B 编辑/未编辑显著高响应样本数 | B 未编辑高响应面积均值 | B TruFor 高响应可靠性均值(编辑/未编辑) | C 局部T / FP | C 定位命中/编辑 | C 编辑/未编辑高响应面积均值 | C 编辑/未编辑峰值均值 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for ds, d in summary["per_dataset"].items():
        b = (d.get("local") or {}).get("B_trufor") or {}
        c = (d.get("local") or {}).get("C_pim") or {}
        if b.get("status") != "ok" or c.get("status") != "ok":
            lines.append(f"| {ds} | {d['n']} | — | — | — | — | — | — | — | — | — | — |")
            continue
        def _m(dct, key):
            v = dct.get(key)
            if isinstance(v, dict) and v.get("n", 0) > 0:
                return _fmt(v.get("mean"), 4)
            return "—"
        def _ratio(num, den):
            return f"{num}/{den}" if den else "—"
        lines.append(
            f"| {ds} | {d['n']} | {b.get('edited_n', 0)}/{b.get('unedited_n', 0)} | "
            f"{b.get('edited_detected', 0)}/{b.get('local_false_positive', 0)} | "
            f"{b.get('edited_localization_hit', 0)}/{b.get('edited_n', 0)} | "
            f"{b.get('trufor_high_response_edited_n', 0)}/{b.get('trufor_high_response_unedited_n', 0)} | "
            f"{_m(b, 'map_high_fraction_unedited')} | "
            f"{_m(b, 'trufor_high_response_confidence_mean_edited')}/"
            f"{_m(b, 'trufor_high_response_confidence_mean_unedited')} | "
            f"{c.get('edited_detected', 0)}/{c.get('local_false_positive', 0)} | "
            f"{c.get('edited_localization_hit', 0)}/{c.get('edited_n', 0)} | "
            f"{_m(c, 'map_high_fraction_edited')}/{_m(c, 'map_high_fraction_unedited')} | "
            f"{_m(c, 'map_peak_edited')}/{_m(c, 'map_peak_unedited')} |")
    lines += ["",
              "- B TruFor 响应强度看 score 分布与 map>=0.5 高响应面积/数量，可靠性看 `high_response_confidence_mean`（仅高响应候选均值）；C PIM 无图级 score，报告 map 高响应面积与峰值（仅作异常图响应统计，不作总体真伪分数）。"
              "每数据集编辑图数量因数据集结构不同（GenImage/MNW 无局部编辑，EditBench 20 张生成底图再编辑，AutoSplice/Columbia 各 20 张真实底图编辑）；未编辑数为该数据集 n 减编辑数。",
              ""]
    # autonomy
    lines += ["## 4. Agent 自主性与调用路径（D/E/F/G）", "",
              "| 组 | 首调分布 | 调用总数 | 场均调用 | 单/双/三专家调用 | 一次调用判对 | 自主/反馈触发后续调用 | PIM首调/总调用 | LAST CHECK触发样本/后续调用/结论变化 |",
              "|---|---|---:|---:|---|---:|---|---|---|"]
    for g in AGENT_GROUPS:
        x = summary["autonomy"][g]
        if x.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — | — |")
            continue
        lines.append(
            f"| {GROUP_LABELS[g]} | {x['first_tool_counts']} | {x['calls_total']} | "
            f"{_fmt(x['calls_mean'],2)} | {x['single_expert_call_samples']}/"
            f"{x['double_expert_call_samples']}/{x['triple_expert_call_samples']} | "
            f"{x['one_call_correct']} | {x['autonomous_followup_call_attempts']}/"
            f"{x['controller_feedback_followup_call_attempts']} | "
            f"{x['pim_first_call_samples']}/{x['pim_total_calls']} | "
            f"{x['last_check_triggered_samples']}/{x['last_check_post_followups']}/"
            f"{x['last_check_conclusion_changes']} |")
        for path, ps in x["call_path_distribution"].items():
            lines.append(
                f"| ↳ {path} | n={ps['samples']} | 正确={ps['correct']} | "
                f"准确={ps['accuracy']:.3f} | 弃权={ps['abstain']} | "
                f"均值耗时={_fmt(ps['elapsed_s'].get('mean'),1)}s | | | |")
    lines += ["",
              "- 自主调用 vs 控制器反馈触发：依据 trace 中模型回合前一条用户消息判定；"
              "证据包/初始提示/“本会话状态”后的模型自行调用计入自主，"
              "格式纠错/LAST CHECK/证据澄清等 `[System:` 反馈后的调用计入控制器反馈触发；"
              "固定组前 N 个强制回合单列 forced。",
              "- D/E 固定序列由 `FixedDualMLLM` 程序控制，重复/不可用调用由控制器跳过，不产生额外专家推理。", ""]
    lines += ["### 4.1 各专家调用比例、PIM 复核与 LAST CHECK 细项", "",
              "| 组 | 专家调用次数/比例 | PIM主动复核/总调用 | PIM同区支持/独立发现 | PIM调用前后 verdict/local 变化 | LAST CHECK触发样本/检查次数/后追调/结论变化 | LAST CHECK检查类型 |",
              "|---|---|---:|---|---:|---|---|"]
    for g in AGENT_GROUPS:
        x = summary["autonomy"][g]
        if x.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — |")
            continue
        counts = x.get("tool_call_counts") or {}
        ratios = x.get("tool_call_ratios") or {}
        comp = "，".join(
            f"{k}={counts.get(k, 0)}({_fmt(ratios.get(k), 4)})"
            for k in ("probe", "trufor", "pim"))
        pim_review = f"{x.get('pim_proactive_review_samples', 0)}/{x.get('pim_total_calls', 0)}"
        pim_support = (f"{x.get('pim_same_region_support_samples', 0)}/"
                       f"{x.get('pim_independent_findings_samples', 0)}")
        pim_change = (f"{x.get('pim_pre_to_post_verdict_changes', 0)}/"
                      f"{x.get('pim_pre_to_post_local_changes', 0)}")
        lc = (f"{x.get('last_check_triggered_samples', 0)}/"
              f"{x.get('last_check_triggers_total', 0)}/"
              f"{x.get('last_check_post_followups', 0)}/"
              f"{x.get('last_check_conclusion_changes', 0)}")
        kinds = x.get("last_check_check_kinds") or {}
        lines.append(
            f"| {GROUP_LABELS[g]} | {comp} | {pim_review} | {pim_support} | "
            f"{pim_change} | {lc} | {kinds or '—'} |")
    lines += ["",
              "- `PIM主动复核/总调用` 表示 PIM 在首调之后作为主动复核/追调的样本数/总调用数；`同区支持/独立发现` 按 PIM 返回的 requested region 与其他专家高响应区重叠及独立候选区分；"
              "`PIM调用前后 verdict/local 变化` 统计调用 PIM 后结论字段是否变化。",
              "- D 固定双专家不调用 PIM；E 固定三专家每次调用 PIM；F/G 的 PIM 由模型自主决定。", ""]
    # adoption
    lines += ["## 5. 专家证据采纳", "",
              "| 组 | PROBE 低/中/高区间 verdict 分布 | TruFor 高响应+高可靠采纳(Tampered率) | TruFor 中低可靠采纳/弃权 | PIM 与 TruFor 同区采纳 | 专家命中但未Tampered | 未编辑假响应被过滤 | 专家自身漏检 |",
              "|---|---|---|---|---|---:|---:|---:|"]
    for g in AGENT_GROUPS:
        x = summary["adoption"][g]
        if x.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — |")
            continue
        hh_v = x["trufor_high_response_high_reliability"]
        ml_v = x["trufor_high_response_mid_low_reliability"]
        same = x["pim_same_region_with_trufor"]
        if hh_v.get("status") == "N/A":
            lines.append(
                f"| {GROUP_LABELS[g]} | {x['verdict_distribution_by_probe_band']} | "
                f"N/A | N/A | N/A | N/A | N/A | "
                f"{x['expert_itself_missed_true_edit']['expert_missed_edited_n']} |")
            continue
        hh = hh_v["trufor_called"]
        ml = ml_v["trufor_called"]
        lines.append(
            f"| {GROUP_LABELS[g]} | {x['verdict_distribution_by_probe_band']} | "
            f"{hh.get('final_tampered',0)}/{hh.get('n',0)} "
            f"({_fmt(hh.get('final_tampered_rate'))}) | "
            f"T={ml.get('final_tampered',0)}/U={ml.get('final_uncertain',0)}/"
            f"N={ml.get('n',0)} | "
            f"{same.get('final_tampered',0)}/{same.get('n',0)} "
            f"({_fmt(same.get('final_tampered_rate'))}) | "
            f"{x['edited_expert_hit_but_not_tampered']['not_tampered_n']}/"
            f"{x['edited_expert_hit_but_not_tampered']['edited_expert_hits_n']} | "
            f"{x['unedited_expert_false_response_filtered']['filtered_to_not_tampered_n']}/"
            f"{x['unedited_expert_false_response_filtered']['unedited_expert_has_high_n']} | "
            f"{x['expert_itself_missed_true_edit']['expert_missed_edited_n']} |")
    lines += ["",
              "- PROBE 三档定义：低 <0.4，中 [0.4,0.6)，高 >=0.6（对应 RAW_SCORE_BANDS 五档的合并读数）；"
              "分布键为 verdict 计数。",
              "- TruFor 高响应 = region_summary.has_significant_high_response；"
              "高可靠 = high_response_confidence_mean >=0.6，中低可靠 <0.6。",
              "- PIM 与 TruFor 同区 = 两专家高响应 bbox 归一化 IoU>=0.1；采纳率按已调用 PIM 样本统计最终 local=Tampered 比例。",
              "- 编辑局部漏判归因（D/E/G）："]
    for gg in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        ad = summary["adoption"].get(gg) or {}
        mb = ad.get("edited_local_miss_breakdown") or {}
        if mb:
            lines.append(
                f"  - {GROUP_LABELS[gg]}：总漏判 {mb.get('total_local_miss_n')} = "
                f"本地专家未调用但可命中 {mb.get('local_expert_uncalled_with_expert_hit_n')} + "
                f"已调用命中但未采纳 {mb.get('called_with_expert_hit_unadopted_n')} + "
                f"专家自身漏检 {mb.get('expert_itself_missed_n')}。")
    lines += ["",
              "- 专家自身漏检按离线掩码评估：TruFor/PIM 均无 map>=0.5 候选框 IoU>=0.1；掩码从未提供给模型或专家。", ""]
    # cost
    lines += ["## 6. 工程与成本", "",
              "| 组 | 模型轮次 mean/median/P95 | 输入/输出 token 均值(调查+合成) | 格式重试/截断/预算耗尽 | 标签一致性失败/证据检查失败 | 单专家实测或专家缓存读取 mean/median/P95 (s) | 冷专家路径和 mean/median/P95 (s) | 缓存调查 mean/median/P95 (s) | 独立 synthesis mean/median/P95 (s) | Agent 缓存全流程 mean/median/P95 (s) | 无缓存估算 mean/median/P95 (s) | 峰值显存 GB max/mean |",
              "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    cost = summary["cost"]
    for g in EXP_GROUPS:
        x = cost[g]
        if x.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — | — | — | — | — |")
            continue
        def _st3(d):
            if not isinstance(d, dict) or d.get("status") == "N/A" or d.get("n", 0) == 0:
                return "—"
            return (f"{_fmt(d.get('mean'),2)}/{_fmt(d.get('median'),2)}/"
                    f"{_fmt(d.get('p95'),2)}")
        if x.get("group_type") == "single_expert":
            lines.append(
                f"| {GROUP_LABELS[g]} | N/A | N/A | N/A | N/A | "
                f"{_st3(x['single_expert_inference_s'])} | — | N/A | N/A | N/A | "
                f"{_st3(x['estimated_no_cache_end_to_end_s'])} | N/A |")
        else:
            tok = x["tokens"]
            lines.append(
                f"| {GROUP_LABELS[g]} | {_st3(x['model_turns'])} | "
                f"{_fmt(tok['total_input'].get('mean'),0)}/{_fmt(tok['total_generated'].get('mean'),0)} | "
                f"{x['format_retries']['total']}/{x['truncation']['total_calls']}/{x['budget_exhaustion']} | "
                f"{x['label_consistency_failures']}/{x['evidence_check_failures']} | "
                f"{_st3(x['expert_inference_s'])} | {_st3(x.get('cold_expert_estimate_s'))} | "
                f"{_st3(x['cached_investigation_s'])} | "
                f"{_st3(x['synthesis_s'])} | {_st3(x['agent_full_cached_s'])} | "
                f"{_st3(x['estimated_no_cache_end_to_end_s'])} | "
                f"{_fmt(x.get('peak_vram_gb_max'),2)}/{_fmt(x.get('peak_vram_gb_mean'),2)} |")
    lines += ["",
              "- 实测与估算分开：A/B/C 的“单专家实测”为本轮 fresh cache 冷推理实际墙钟耗时；D/E/F/G 的“专家缓存读取”为命中缓存读取耗时，“冷专家路径和”为实际调用专家在本轮 fresh cache 的冷推理耗时之和。"
              "`Agent 缓存全流程` 为本轮真实墙钟耗时（专家命中 fresh 缓存）；`无缓存估算` = 缓存全流程实测耗时 - 缓存专家读取耗时 + 实际调用专家在本轮 fresh cache 下的冷推理耗时之和。"
              "单专家组只有实际推理耗时，无缓存估算与实测相同。",
              "- 单专家耗时统计包含每批首个样本的模型/权重冷加载尖峰（A PROBE 为 4 个约 28s 的样本，其余样本中位 0.22s；TruFor/PIM 也按每图实测）；均值、中位数、P95 分列，避免只看均值误解。",
              "- 格式重试/截断/预算耗尽、标签一致性失败/证据检查失败为全 scope 计数；完整逐图 token、模型轮次、峰值显存分位等见 `summary.json` 的 `cost` 与 `per_image.json`。",
              ""]
    lines += ["### 6.1 独立 synthesis 质量（D/E/G）", "",
              "| 组 | 完成/失败/跳过(总200) | 冻结字段保持(完成) | 证据链保持(完成) | 证据引用准确率 | 术语/内部泄漏样本 | 语义问题样本 | 缺陷/警告 | 平均中文字符(完成) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        s = cost[g].get("synthesis") or {}
        if s.get("status") != "ok":
            lines.append(f"| {GROUP_LABELS[g]} | — | — | — | — | — | — | — | — |")
            continue
        completed = s.get("completed", 0)
        cf = s.get("completed_frozen_fields_preserved")
        ce = s.get("completed_evidence_chain_preserved")
        cf = cf if cf is not None else s.get('frozen_fields_preserved')
        ce = ce if ce is not None else s.get('evidence_chain_preserved')
        lines.append(
            f"| {GROUP_LABELS[g]} | {s['completed']}/{s['failed']}/"
            f"{s['skipped_invalid_verdict']} | "
            f"{cf}/{completed} | {ce}/{completed} | "
            f"{_fmt(s.get('evidence_citation_accuracy'),4)} | "
            f"{s['jargon_leakage_sample_count']} | "
            f"{s['semantic_issue_sample_count']} | "
            f"{s['defect_total']}/{s['warning_total']} | "
            f"{_fmt(s.get('avg_cjk_chars'),1)} |")
    lines += ["",
              "- 完成/失败/跳过以独立 synthesis 调用状态计；跳过包含 `skipped_invalid_verdict`（如 no_parseable_conclusion 或结案校验失败），不生成 synthesis 文本，但最终 verdict/local 保留并按正式口径留在总体/局部指标分母与弃权统计中。"
              "冻结字段与证据链保持率按完成 synthesis 的样本统计；引用/术语/语义检查针对完成文本。"
              + (" 跳过原因：" + "；".join(
                  f"{GROUP_LABELS[g]}={cost[g].get('synthesis', {}).get('skipped_reasons')}"
                  for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep")
                  if (cost[g].get("synthesis") or {}).get("skipped_reasons")) + "。"),
              "- 本轮运行时/记录失败数："
              + str(len(summary.get("failures") or [])) +
              "；任何失败样本若存在均保留在 `summary.json` 的 `failures` 与原组 `failures.json`。", ""]
    lines += ["", "## 7. 配对显著性与 McNemar 检验", "",
              "| 比较 | 指标 | n | 前者对后者错 | 前者错后者对 | 净胜 | 双侧精确检验 p |",
              "|---|---|---:|---:|---:|---:|---:|"]
    for t in summary["paired_tests"]:
        pval = t['mcnemar_exact_p_two_sided']
        pstr = f"{pval:.3g}" if isinstance(pval, (int, float)) else str(pval)
        lines.append(
            f"| {t['comparison']} | {t['metric']} | {t['n']} | "
            f"{t['first_correct_second_wrong']} | {t['first_wrong_second_correct']} | "
            f"{t['net_wins_first_minus_second']} | {pstr} |")
    lines += ["", "## 8. 与 §14.112 历史 200 图对照", ""]
    hc = summary.get("historical_comparison") or {}
    if hc.get("available"):
        hcfg = hc["config_differences"]
        lines += [
            f"- 历史来源：`{hcfg['source_branch']}` commit `{hcfg['source_commit']}`，"
            f"历史 Base `{hcfg['historical_base_commit'][:8]}`；本轮 Base `{hcfg['new_base_commit'][:8]}`。",
            f"- 硬件：历史 {hcfg['historical_gpu']}；本轮 {hcfg['new_gpu']}。",
            f"- 提示词：历史 fast {hcfg['historical_fast_prompt']['chars']} 字符"
            f"（sha16 `{hcfg['historical_fast_prompt']['sha256_prefix16']}`）、"
            f"历史 deep {hcfg['historical_deep_prompt']['chars']} 字符"
            f"（sha16 `{hcfg['historical_deep_prompt']['sha256_prefix16']}`）；"
            f"本轮正式深判 3 工具提示 {hcfg['new_formal_deep_prompt_3tool']['chars']} 字符"
            f"（sha16 `{hcfg['new_formal_deep_prompt_3tool']['sha256_prefix16']}`）。",
            f"- 历史独立 synthesis：{hcfg['historical_synthesis']}；本轮：{hcfg['new_deep_synthesis']}。",
            f"- 历史 deep max_new_tokens={hcfg['historical_deep_max_new_tokens']}；"
            f"本轮调查 max_new_tokens={hcfg['new_deep_investigation_max_new_tokens']}。",
            f"- 固定组包装：历史 {hcfg['historical_fixed_deep_wrapper']}；"
            f"本轮 {hcfg['new_fixed_wrapper']}。",
            f"- 控制器差异：{hcfg['controller_policy_base']}。",
            f"- 证据路径差异：历史 {hcfg.get('historical_evidence_paths')}；"
            f"本轮 {hcfg.get('new_evidence_paths')}。",
            f"- 评测口径差异：{hcfg.get('historical_metric_differences')}。",
            "",
            "| 新组 ↔ 历史臂 | n | 总体新挽回 | 总体新丢失 | 新真图FP | 移除真图FP | 局部新挽回 | 局部丢失 | 新局部FP | 移除局部FP |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for ng, info in hc["paired_changes"].items():
            c = info["counts"]
            lines.append(
                f"| {GROUP_LABELS[ng]} ↔ {info['historical_arm']} | {info['n']} | "
                f"{c.get('overall_new_correct',0)} | {c.get('overall_lost_correct',0)} | "
                f"{c.get('new_real_fp',0)} | {c.get('removed_real_fp',0)} | "
                f"{c.get('local_new_correct',0)} | {c.get('local_lost_correct',0)} | "
                f"{c.get('new_local_fp',0)} | {c.get('local_removed_fp',0)} |")
    else:
        lines.append("- 历史对照文件不可用。")
    lines += ["", "## 9. 初步结论与待办", "",
              "- 详细研究问题回答、瓶颈归因与 SFT 建议见 `analysis.md`；逐图变更见 `per_image.csv` 与 `cases.md`。",
              "- 当前为进度快照/最终汇总（由 analyze_base200_14142.py 自动生成）。", ""]
    report = "\n".join(lines) + "\n"
    analysis = _build_analysis(summary)
    return report, analysis


def _build_analysis(summary: dict) -> str:
    m = summary["metrics"]
    lines = ["# §14.142 七组横向评测分析", "",
             f"生成时间：{summary['generated_at']}；范围 batch 1..{summary['through_batch']}，"
             f"scope={summary['n_scope']}。", "",
             "## 1. 评测口径与可比性说明", "",
             "- 数据：§14.112 锁定 200 张 JPEG-q95 清单、顺序、真值、掩码和四批划分；"
             "每批 50 张（每数据集 10；5+5 类别平衡）；真值与掩码仅离线评测。",
             "- A PROBE 单专家：raw image-level score，阈值 0.5，>=(0.5) 判 Fake；"
             "报告 overall 指标、分数分布、AUROC/AP、纯生成/真实底图编辑/生成底图再编辑检测、真图 FP 与推理成本。",
             "- B TruFor 单专家：§14.112 图级分数与定位口径；score>=0.5 作局部 Tampered 决策及未编辑局部 FP；"
             "定位命中 = map>=0.5 候选框 bbox IoU>=0.1；iou/mask 计算沿用 §14.112。",
             "- C PIM 单专家：无原生图级分数，按异常图准则 map>=0.5（has_high 作局部阳性决策；"
             "高响应面积/峰值/掩码内高响应分布仅作响应统计）；不把峰值当总体真实性分数；定位命中同 map 候选框 IoU>=0.1。",
             "- D 固定双专家深判：PROBE→TruFor 各一次（固定工具池仅 probe/trufor，"
             "由当前 `FixedDualMLLM` 强制前两回合），之后正式深判 MLLM 综合证据结案+独立 synthesis；"
             "E 固定三专家：PROBE→TruFor→PIM 各一次由 `FixedDualMLLM` 强制，工具池三专家。"
             "D/E 复用当前正式深判证据包、候选区域、分数描述、工具状态、结案协议、标签一致性与独立 synthesis；"
             "固定序列程序控制，重复/不可用调用由控制器跳过，不产生额外专家推理。",
             "- F 自主快判：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16、greedy、non-thinking、无 LoRA、"
             "max_new_tokens=1024、FIRST LOOK=false、fast_first_look=false、LAST CHECK=false、fast_real_guard=false、"
             "candidate_exclusion=false、三专家池、匿名路径、无独立 synthesis；模型自主首调/追调/结案。",
             "- G 自主深判：同一 Base，BF16、greedy、non-thinking、无 LoRA、FIRST LOOK=false、LAST CHECK=true、"
             "candidate_exclusion=true、三专家池、匿名路径、调查 max_new_tokens=2048、独立 synthesis `natural_report_v3` "
             "max_new_tokens=1024；模型自主首调/追调/复核/结案。",
             "- 缓存：A/B/C 及 D/E/F/G 共用本轮新建 fresh cache 的每图一次专家原始推理；"
             "A/B/C 用实际冷推理耗时，D/E/F/G 只读缓存；所有 MLLM 调查/裁决/报告/synthesis 本轮新生成，"
             "未复用历史模型答案。",
             "- 弃权口径：总体 Uncertain/无有效结论计弃权并留在分母；局部 Uncertain 计局部弃权并留在分母；"
             "确定样本准确率与覆盖率单列。F 无局部判定，A 无局部判定，B/C 无总体真伪裁决，对应指标明确 N/A。",
             "",
             "## 2. 七组总体与局部结果要点", ""]
    # key numbers programmatically
    def short_overall(g):
        x = m[g]["overall"]
        if x.get("status") != "ok":
            return f"{GROUP_LABELS[g]}：N/A"
        return (f"{GROUP_LABELS[g]}：总体 {x['correct']}/{x['n']} "
                f"({x['accuracy_with_abstain_denominator']:.3f})，弃权 {x['abstain']}，"
                f"真图FP {x['real_false_positive']}/{x['real_n']}，"
                f"Fake检出 {x['fake_detected']}/{x['fake_n']}，"
                f"纯生成 {x['pure_generated_fake']}/{x['pure_generated_n']}，"
                f"真实底图编辑 {x['real_base_edited_fake']}/{x['real_base_edited_n']}，"
                f"生成底图再编辑 {x['generated_base_edited_fake']}/{x['generated_base_edited_n']}"
                + (f"，AUROC {x.get('auroc_fake')}，AP {x.get('ap_fake')}"
                   if g == "A_probe" else ""))
    def short_local(g):
        x = m[g]["local"]
        if x.get("status") != "ok":
            return f"{GROUP_LABELS[g]} 局部：N/A"
        return (f"{GROUP_LABELS[g]} 局部：编辑Tampered {x['edited_detected']}/{x['edited_n']}，"
                f"未编辑FP {x['local_false_positive']}/{x['unedited_n']}，"
                f"编辑弃权 {x['local_abstain_edited']}，P/R/F1="
                f"{_fmt(x['precision'])}/{_fmt(x['recall'])}/{_fmt(x['f1'])}，"
                f"定位命中 {x['edited_localization_hit']}/{x['edited_n']}，"
                f"全部编辑IoU {_fmt(x['all_edited_iou_bbox_mean'])}/"
                f"{_fmt(x['all_edited_iou_mask_mean'])}，"
                f"最终Tampered子集IoU {_fmt(x['final_tampered_subset_iou_bbox_mean'])}/"
                f"{_fmt(x['final_tampered_subset_iou_mask_mean'])}，"
                f"最终Tampered+定位正确 {x['final_tampered_and_localization_correct']}")
    for g in EXP_GROUPS:
        lines.append("- " + short_overall(g))
        if g in LOCAL_GROUPS:
            lines.append("- " + short_local(g))
    lines += ["", "### 2.1 五数据集", ""]
    for ds, d in summary["per_dataset"].items():
        lines.append(f"- **{ds}**（n={d['n']}）：")
        for g in OVERALL_GROUPS:
            x = d["overall"].get(g) or {}
            if x.get("status") == "ok":
                lines.append(f"  - {GROUP_LABELS[g]} 总体 {x['correct']}/{x['n']}，"
                             f"弃权 {x['abstain']}，真图FP {x['real_false_positive']}/{x['real_n']}，"
                             f"Fake {x['fake_detected']}/{x['fake_n']}，"
                             f"真实底图编辑 {x['real_base_edited_fake']}/{x['real_base_edited_n']}，"
                             f"生成底图再编辑 {x['generated_base_edited_fake']}/{x['generated_base_edited_n']}")
        for g in LOCAL_GROUPS:
            x = d["local"].get(g) or {}
            if x.get("status") == "ok":
                lines.append(f"  - {GROUP_LABELS[g]} 局部 {x['edited_detected']}/{x['edited_n']}，"
                             f"FP {x['local_false_positive']}/{x['unedited_n']}，"
                             f"定位命中 {x['edited_localization_hit']}/{x['edited_n']}，"
                             f"IoU {_fmt(x['all_edited_iou_bbox_mean'])}")
    lines += ["", "## 3. 研究问题回答（最终 200 张完整结果）", ""]

    def _pt(g1, g2, metric):
        for t in summary.get("paired_tests") or []:
            if t.get("metric") != metric:
                continue
            if t.get("comparison") == f"{g1} vs {g2}":
                return t
            if t.get("comparison") == f"{g2} vs {g1}":
                return {
                    **t,
                    "first_correct_second_wrong": t["first_wrong_second_correct"],
                    "first_wrong_second_correct": t["first_correct_second_wrong"],
                    "net_wins_first_minus_second": -t["net_wins_first_minus_second"],
                }
        return None

    def _pt_text(g1, g2, metric):
        t = _pt(g1, g2, metric)
        if not t:
            return ""
        p = t["mcnemar_exact_p_two_sided"]
        pstr = f"{p:.3g}" if isinstance(p, (int, float)) else str(p)
        return (f"同 200 样本配对：前者对后者错 {t['first_correct_second_wrong']}、"
                f"前者错后者对 {t['first_wrong_second_correct']}，"
                f"净胜 {t['net_wins_first_minus_second']:+d}，McNemar 双侧精确 p={pstr}")

    # Q1 Agent improve single expert?
    lines.append("### Q1. Agent 能否提升单专家总体或局部能力？")
    for g in ("F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"):
        x = m[g]["overall"]
        a = m["A_probe"]["overall"]
        if x.get("status") == "ok" and a.get("status") == "ok":
            lines.append(f"- {GROUP_LABELS[g]} 对比 A：总体正确 {x['correct']} vs {a['correct']} "
                         f"（Δ{x['correct']-a['correct']:+d}），真图FP {x['real_false_positive']} vs "
                         f"{a['real_false_positive']}，Fake检出 {x['fake_detected']} vs {a['fake_detected']}；"
                         + _pt_text(g, "A_probe", "overall") + "。")
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        x = m[g]["local"]
        b = m["B_trufor"]["local"]
        c = m["C_pim"]["local"]
        if x.get("status") == "ok" and b.get("status") == "ok" and c.get("status") == "ok":
            lines.append(f"- {GROUP_LABELS[g]} 对比单专家局部：Tampered {x['edited_detected']}/{x['edited_n']} "
                         f"vs TruFor(score>=0.5) {b['edited_detected']}/{b['edited_n']}、"
                         f"PIM(map high) {c['edited_detected']}/{c['edited_n']}；"
                         f"定位命中(Agent区域) {x['edited_localization_hit']} vs TruFor/PIM "
                         f"{b['edited_localization_hit']}/{c['edited_localization_hit']}；局部FP "
                         f"{x['local_false_positive']}/{x['unedited_n']} vs "
                         f"{b['local_false_positive']}/{b['unedited_n']}、"
                         f"{c['local_false_positive']}/{c['unedited_n']}。")
    lines.append("- 结论：Agent 相对 PROBE 总体有明显提升的是 D 固定双专家（161 vs 147，+14，p=0.029）和 F 快判（160 vs 147，+13，p=0.024）；E 固定三专家总体 +7 未达统计显著，G 自主深判 +3 且弃权 25 张。"
                 "局部上 Agent 的精确率/FP 控制优于 PIM 单专家，但召回低于 PIM 单专家与 TruFor 局部命中；Agent 的最终 Tampered 决策受结案/证据采纳影响，不是把专家热图命中直接转成 Tampered。")
    lines.append("- 局部可信度上，最终 Tampered 子集的 bbox/mask IoU（D 0.681/0.608、E 0.680/0.605、G 0.672/0.604）显著高于单专家全编辑 IoU（约 0.50/0.44），说明 Agent 判为 Tampered 时定位更准，但以漏掉 Uncertain/未采纳样本为代价。")
    lines += ["", "### Q2. 自主调用能否在保持/提升准确率的同时减少调用与耗时？"]
    for g in AGENT_GROUPS:
        a = summary["autonomy"][g]
        if a.get("status") == "ok":
            cost = summary["cost"][g]
            lines.append(f"- {GROUP_LABELS[g]}：调用 {a['calls_total']}（均 {a['calls_mean']}），"
                         f"路径 {list(a['call_path_distribution'].keys())}，"
                         f"首调 {a['first_tool_counts']}，一次调用判对 {a['one_call_correct']}，"
                         f"缓存全流程均值 {_fmt(cost['agent_full_cached_s'].get('mean'),1)}s，"
                         f"估算无缓存均值 {_fmt(cost['estimated_no_cache_end_to_end_s'].get('mean'),1)}s。")
    lines.append("- 结论：F 自主快判平均 1.615 次调用、30.7s，低于 D 固定双专家（2 次、57.8s）和 E 固定三专家（3 次、91.8s），总体 160 与 D 161 基本持平（配对差 1，p=1.0）；G 自主深判平均 2.085 次、110.4s，调用比 E 少 183 次但比 D 多 17 次，耗时高于 E（因调查轮次/LAST CHECK 及独立 synthesis）。自主选择在快判上显著省调用/时间，但在深判上并未同时做到省时与维持准确率（G 160→150 总体、弃权 25）。")
    lines += ["", "### Q3. 第三专家 PIM 是否有互补价值？"]
    bc = (m["C_pim"]["local"].get("trufor_pim_complementarity")
          if m["C_pim"]["local"].get("status") == "ok" else None)
    if bc:
        lines.append(f"- 单专家定位互补（编辑 {bc['edited_n']}）：TruFor∩PIM={bc['both_hit']}，"
                     f"仅TruFor={bc['trufor_only']}，仅PIM={bc['pim_only']}，"
                     f"并集={bc['union_hit']}，共同漏检={bc['both_miss']}。PIM 单独补 3 张、TruFor 单独补 8 张；"
                     "PIM 高召回（59/60）但未编辑高响应 121/140，假阳性高。")
    for a, b in (("D_fixed_dual", "E_fixed_triple"), ("G_auto_deep", "E_fixed_triple")):
        xa, xb = m[a]["overall"], m[b]["overall"]
        la, lb = m[a]["local"], m[b]["local"]
        if xa.get("status") == "ok" and xb.get("status") == "ok":
            lines.append(f"- {GROUP_LABELS[a]} vs {GROUP_LABELS[b]}：总体 {xa['correct']} vs {xb['correct']}，"
                         f"局部 {la['edited_detected']} vs {lb['edited_detected']}，局部FP "
                         f"{la['local_false_positive']} vs {lb['local_false_positive']}；"
                         f"调用 {summary['autonomy'][a]['calls_total']} vs {summary['autonomy'][b]['calls_total']}，"
                         f"耗时 {_fmt(summary['cost'][a]['agent_full_cached_s'].get('mean'),1)}s vs "
                         f"{_fmt(summary['cost'][b]['agent_full_cached_s'].get('mean'),1)}s；"
                         + _pt_text(a, b, "overall") + "；局部配对："
                         + _pt_text(a, b, "local") + "。")
    lines.append("- 结论：PIM 作为第三专家确实提供与 TruFor 不同的定位信息（并集 57/60、共同漏检仅 3/60），但接入深判后 D→E 局部召回 +10（34→44）、局部FP +27（12→39）、总体正确 -7（161→154，非显著）、总体真图FP +15（13→28）；其互补收益被过度采纳/局部误报部分抵消，需靠证据采纳与校准而非继续增加调用次数获利。")
    lines += ["", "### Q4. 自主深判相对快判多花的成本买到了什么？"]
    f, gs = m["F_fast"], m["G_auto_deep"]
    if f["overall"].get("status") == "ok" and gs["overall"].get("status") == "ok":
        lines.append(f"- F 快判总体 {f['overall']['correct']}/{f['overall']['n']}，弃权 {f['overall']['abstain']}，"
                     f"真图FP {f['overall']['real_false_positive']}，"
                     f"调用 {summary['autonomy']['F_fast']['calls_total']}，"
                     f"耗时均值 {_fmt(summary['cost']['F_fast']['agent_full_cached_s'].get('mean'),1)}s；"
                     f"G 自主深判总体 {gs['overall']['correct']}/{gs['overall']['n']}，弃权 {gs['overall']['abstain']}，"
                     f"真图FP {gs['overall']['real_false_positive']}，"
                     f"调用 {summary['autonomy']['G_auto_deep']['calls_total']}，"
                     f"缓存耗时均值 {_fmt(summary['cost']['G_auto_deep']['agent_full_cached_s'].get('mean'),1)}s"
                     f"（调查 {_fmt(summary['cost']['G_auto_deep']['cached_investigation_s'].get('mean'),1)}s + "
                     f"synthesis {_fmt(summary['cost']['G_auto_deep']['synthesis_s'].get('mean'),1)}s）；"
                     f"分别高 {_fmt(summary['cost']['G_auto_deep']['agent_full_cached_s'].get('mean'),1)}s/"
                     f"{_fmt(summary['cost']['F_fast']['agent_full_cached_s'].get('mean'),1)}s="
                     f"{_fmt((summary['cost']['G_auto_deep']['agent_full_cached_s'].get('mean') or 0)/(summary['cost']['F_fast']['agent_full_cached_s'].get('mean') or 1),2)}x；"
                     "此外 G 提供局部 Tampered 决策与 suspicious_regions 定位，F 无此能力；"
                     + _pt_text("F_fast", "G_auto_deep", "overall") + "。")
        lines.append("- 结论：在样本相同的 200 张上，快判总体正确 160 高于深判 150、弃权 16 低于 25、耗时约为深判 28%；深判的额外成本主要换来局部决策/定位与报告层结构，但总体没有提升，且更多 Uncertain/复核后改判；当前深判的成本-收益不划算，SFT 应优先修深判证据采纳/结案校准而不是继续加长调查。")
    lines += ["", "### Q5. 主要瓶颈：专家能力、工具选择、证据采纳还是最终裁决？"]
    for g in ("D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
        ad = summary["adoption"][g]
        if ad.get("status") == "ok":
            miss = ad["edited_local_miss_breakdown"]
            hitnot = ad["edited_expert_hit_but_not_tampered"]
            lines.append(f"- {GROUP_LABELS[g]}：编辑漏判 {miss['total_local_miss_n']} = "
                         f"专家自身漏检 {miss['expert_itself_missed_n']} + "
                         f"本地专家未调用但专家可命中 {miss['local_expert_uncalled_with_expert_hit_n']} + "
                         f"已调用命中但未采纳 {miss['called_with_expert_hit_unadopted_n']}；"
                         f"专家命中但未判 Tampered 共 {hitnot['not_tampered_n']}/{hitnot['edited_expert_hits_n']}。")
    lines.append("- 结论：三组的专家自身漏检均为 3，未调用可命中专家为 0，而编辑漏判主要来自“已调用专家命中但未采纳”（D 23、E 13、G 24）；因此主要瓶颈是**证据采纳与最终裁决校准**，而非专家能力或工具选择。E 虽把未采纳降到 13，但同时对未编辑高响应过度判 Tampered（局部FP 39、真图FP 28），说明采纳阈值/语义校准和假阳性抑制同样关键。")
    lines += ["", "### Q6. SFT 重点建议", ""]
    lines += [
        "- 优先针对“已返回同区强局部证据但最终未判 Tampered/局部 Uncertain”的样本做证据采纳与结案校准；"
        "同时在真实底图编辑与生成底图再编辑上区分“真图底图+局部拼接”与“整图生成”的表述。",
        "- 训练/评测中保留 LAST CHECK、候选排除、同区可靠性与报告层约束；"
        "针对未编辑图（尤其 GenImage/MNW 纯生成与真实图）的高响应假阳性做降噪与拒答校准，"
        "避免以增加局部 FP 换取召回。",
        "- 对快慢路径分别优化：快判保持低调用与低耗时；深判聚焦证据采纳、工具选择（PIM 互补调用）与独立 synthesis 的引用忠实度。",
        "- 本轮仅评测与分析，不修改运行时决策策略、专家阈值、提示词或控制器，不启动 SFT。",
        "",
        "## 4. 与 §14.112 历史结果对照及口径差异", ""]
    hc = summary.get("historical_comparison") or {}
    if hc.get("available"):
        cfg = hc["config_differences"]
        for k in ("source_branch", "source_commit", "historical_base_commit",
                  "new_base_commit", "historical_gpu", "new_gpu",
                  "historical_fast_prompt", "historical_deep_prompt",
                  "new_formal_deep_prompt_3tool", "historical_synthesis",
                  "new_deep_synthesis", "historical_deep_max_new_tokens",
                  "new_deep_investigation_max_new_tokens",
                  "historical_fixed_deep_wrapper", "new_fixed_wrapper",
                  "controller_policy_base", "historical_evidence_paths",
                  "new_evidence_paths", "historical_metric_differences"):
            lines.append(f"- `{k}`：{cfg.get(k)}")
        lines += ["", "### 4.1 历史 §14.112 指标（对照参考，来自历史 comparison/summary.json）", ""]
        hm = cfg.get("historical_metrics") or {}
        for arm in ("fast", "auto_deep", "fixed_deep"):
            x = hm.get(arm) or {}
            if not x:
                continue
            lines.append(
                f"- 历史 {arm}：总体 {x.get('correct')}/{x.get('n')}，弃权 {x.get('abstain')}，"
                f"真图FP {x.get('real_false_positive')}/{x.get('real_n')}，"
                f"Fake {x.get('fake_detected')}/{x.get('fake_n')}，"
                f"纯生成 {x.get('generated_only_fake')}/{x.get('generated_only_n')}，"
                f"真实底图编辑 {x.get('edited_real_base_fake')}/{x.get('edited_real_base_n')}，"
                f"生成底图再编辑 {x.get('generated_edited_fake')}/{x.get('generated_edited_n')}，"
                f"局部Tampered {x.get('local_tampered')}，局部FP {x.get('local_false_positive')}，"
                f"调用 {x.get('calls_total')}，耗时 {x.get('elapsed_s_total')}s。")
        lines += ["", "### 4.2 逐图得失（本轮 vs 历史同映射臂）", ""]
        for ng, info in hc["paired_changes"].items():
            c = info["counts"]
            lines.append(f"- {GROUP_LABELS[ng]} ↔ 历史 {info['historical_arm']}："
                         f"总体新挽回 {c.get('overall_new_correct',0)}、新丢失 {c.get('overall_lost_correct',0)}；"
                         f"新真图FP {c.get('new_real_fp',0)}、移除 {c.get('removed_real_fp',0)}；"
                         f"局部新挽回 {c.get('local_new_correct',0)}、丢失 {c.get('local_lost_correct',0)}；"
                         f"新局部FP {c.get('new_local_fp',0)}、移除 {c.get('local_removed_fp',0)}。"
                         "逐图明细见 `per_image.csv`/`cases.md`。")
    lines += ["", "## 5. 产物索引", "",
              "- `samples_200.json/csv`：锁定清单副本；`run_config.json`：运行配置；"
              "`PROGRESS.md`：阶段进度；`run.log`/`progress_state.json`：逐图进度日志；"
              "`batch{1..4}/experts/`：A/B/C 与缓存；`batch{1..4}/{D_fixed_dual,E_fixed_triple,F_fast,G_auto_deep}/`：记录与轨迹；"
              "`summary.json`、`per_image.csv`、`per_image.json`、`report.md`、`analysis.md`、`cases.md`：本轮汇总；"
              "`analysis/`：分阶段/分批快照；`reference_14112/`：历史对照源文件。", ""]
    return "\n".join(lines) + "\n"


def _write_progress(exp_dir: Path, summary: dict, rows: list[dict],
                    stage_group: str | None = None) -> None:
    path = exp_dir / "PROGRESS.md"
    lines = [f"# §14.142 200 图七组横向评测进度", "",
             f"- 最后更新：{summary['generated_at']}",
             f"- 当前范围：batch 1..{summary['through_batch']}，"
             f"scope n={summary['n_scope']}",
             f"- 当前阶段/组：{stage_group or 'cumulative snapshot'}", "",
             "| 批 | 组 | 已完成记录 | 状态 | 备注 |",
             "|---|---|---:|---|---|"]
    for batch in range(1, summary["through_batch"] + 1):
        bdir = exp_dir / f"batch{batch}"
        exp_rec = _load_records(bdir / "experts" / "expert_records.json")
        lines.append(f"| {batch} | A/B/C 专家（fresh cache） | {len(exp_rec)}/50 | "
                     f"{'完成' if len(exp_rec)==50 else '进行中/待续'} | "
                     f"cache: cache/ |")
        for g in AGENT_GROUPS:
            recs = _load_records(bdir / g / "records.json")
            lines.append(f"| {batch} | {GROUP_LABELS[g]} | {len(recs)}/50 | "
                         f"{'完成' if len(recs)==50 else '进行中/待续'} | |")
    lines += ["", "## 当前累计对照（快速摘要）", "",
              "| 组 | 总体正确 | 弃权 | 真图FP | Fake检出 | 局部Tampered | 局部FP | 调用 | 缓存全流程均值s |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in EXP_GROUPS:
        o = summary["metrics"][g]["overall"]
        l = summary["metrics"][g]["local"]
        c = summary["cost"].get(g) or {}
        full = c.get("agent_full_cached_s") or c.get("single_expert_inference_s") or {}
        lines.append(
            f"| {GROUP_LABELS[g]} | "
            f"{(str(o.get('correct'))+'/'+str(o.get('n'))) if o.get('status')=='ok' else '—'} | "
            f"{o.get('abstain','—') if o.get('status')=='ok' else '—'} | "
            f"{(str(o.get('real_false_positive'))+'/'+str(o.get('real_n'))) if o.get('status')=='ok' else '—'} | "
            f"{(str(o.get('fake_detected'))+'/'+str(o.get('fake_n'))) if o.get('status')=='ok' else '—'} | "
            f"{(str(l.get('edited_detected'))+'/'+str(l.get('edited_n'))) if l.get('status')=='ok' else '—'} | "
            f"{(str(l.get('local_false_positive'))+'/'+str(l.get('unedited_n'))) if l.get('status')=='ok' else '—'} | "
            f"{(summary['autonomy'].get(g) or {}).get('calls_total','—') if g in AGENT_GROUPS else '—'} | "
            f"{_fmt(full.get('mean'),1)} |")
    lines += ["", "详细表见 `report.md`；实时逐图日志见 `run.log` 与 `progress_state.json`。", ""]
    tmp = path.with_suffix(".md.tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp-dir", type=Path, default=EXPERIMENT_DIR)
    parser.add_argument("--through-batch", type=int, default=None)
    parser.add_argument("--stage-group", default=None)
    parser.add_argument("--snapshot-name", default=None)
    args = parser.parse_args()
    exp_dir = args.exp_dir.resolve()
    manifest = exp_dir / "samples_200.json"
    payload = _read_json(manifest)
    samples = payload["samples"]
    if args.through_batch is None:
        present = []
        for b in (1, 2, 3, 4):
            if (exp_dir / f"batch{b}").exists():
                present.append(b)
        through = max(present) if present else 0
        # If batch N has any complete group, count it; otherwise highest
        # batch with data. This is explicit when orchestrator passes it.
        through = args.through_batch or through
    else:
        through = args.through_batch
    through = max(1, min(4, through))
    trace_cache: dict = {}
    rows, failures = _build_rows(exp_dir, samples, through, trace_cache)
    experts_by_sid = {}
    for batch in range(1, through + 1):
        experts_by_sid.update(_load_records(
            exp_dir / f"batch{batch}" / "experts" / "expert_records.json"))
    summary = {
        "schema": "base200_seven_group_14142/1",
        "generated_at": now_iso(),
        "through_batch": through,
        "n_scope": len(rows),
        "n_manifest": len(samples),
        "environment": {},
        "failures": failures,
        "metrics": {
            g: {
                "overall": _overall_metrics(rows, g),
                "local": _local_metrics(rows, g),
            } for g in EXP_GROUPS
        },
        "per_dataset": _per_dataset(rows),
        "autonomy": {g: _autonomy_metrics(rows, g) for g in AGENT_GROUPS},
        "adoption": {g: _adoption_metrics(rows, g) for g in AGENT_GROUPS},
        "cost": {g: _cost_metrics(rows, g, experts_by_sid)
                 for g in EXP_GROUPS},
        "paired_tests": _paired_tests(rows, "overall") + _paired_tests(
            rows, "local"),
        "historical_comparison": _historical_comparison(exp_dir, rows),
        "expert_single_metrics": {
            "B_trufor_local": _local_metrics(rows, "B_trufor"),
            "C_pim_local": _local_metrics(rows, "C_pim"),
        },
    }
    # environment from first available run_meta
    env = {}
    for batch in range(1, through + 1):
        for rel in (f"batch{batch}/experts/run_meta.json",
                    f"batch{batch}/G_auto_deep/run_meta.json"):
            p = exp_dir / rel
            if p.exists():
                meta = _read_json(p)
                env = meta.get("environment") or {}
                if env:
                    break
        if env:
            break
    summary["environment"] = env
    # Attach rows for report building without serializing them into summary.
    summary_with_rows = dict(summary)
    summary_with_rows["_rows"] = rows
    report, analysis = _build_report(summary_with_rows)
    cases = _make_cases(rows, summary)

    def write_outputs(out_dir: Path, prefix: str = ""):
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{prefix}summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        (out_dir / f"{prefix}report.md").write_text(report, encoding="utf-8")
        (out_dir / f"{prefix}analysis.md").write_text(analysis, encoding="utf-8")
        (out_dir / f"{prefix}cases.md").write_text(cases, encoding="utf-8")
        fields = ["sample_id", "dataset", "batch", "truth", "truth_whole",
                  "truth_local", "mask_ok", "probe_score", "trufor_score",
                  "trufor_map_hit", "pim_map_hit", "expert_any_map_hit"]
        for g in EXP_GROUPS:
            fields += [f"{g}_available", f"{g}_verdict", f"{g}_local",
                       f"{g}_local_pred", f"{g}_order", f"{g}_elapsed",
                       f"{g}_iou_bbox", f"{g}_iou_mask", f"{g}_region_hit"]
        with (out_dir / f"{prefix}per_image.csv").open(
                "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            for r in rows:
                flat = {k: r.get(k) for k in
                        ("sample_id", "dataset", "batch", "truth",
                         "truth_whole", "truth_local", "mask_ok",
                         "probe_score", "trufor_score", "trufor_map_hit",
                         "pim_map_hit", "expert_any_map_hit")}
                flat.update({k: r["expert"].get(k) for k in (
                    "probe_score", "trufor_score", "trufor_map_hit",
                    "pim_map_hit", "expert_any_map_hit")})
                for g in EXP_GROUPS:
                    e = r["groups"].get(g) or {}
                    flat[f"{g}_available"] = bool(e.get("available"))
                    flat[f"{g}_verdict"] = e.get("verdict")
                    flat[f"{g}_local"] = e.get("local")
                    flat[f"{g}_local_pred"] = e.get("local_pred")
                    flat[f"{g}_order"] = ">".join(e.get("executed_order") or [])
                    flat[f"{g}_elapsed"] = e.get("elapsed_s")
                    flat[f"{g}_iou_bbox"] = e.get("region_iou_bbox")
                    flat[f"{g}_iou_mask"] = e.get("region_iou_mask")
                    flat[f"{g}_region_hit"] = e.get("region_hit")
                w.writerow(flat)
        (out_dir / f"{prefix}per_image.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    write_outputs(exp_dir)
    _write_progress(exp_dir, summary, rows, args.stage_group)
    snap_name = args.snapshot_name or f"through_batch{through}"
    write_outputs(exp_dir / "analysis" / snap_name)
    # Per-batch comparison snapshots for every completed batch in scope.
    for b in range(1, through + 1):
        sub_rows = [r for r in rows if r["batch"] == b]
        if not sub_rows:
            continue
        batch_summary = {
            "schema": "base200_seven_group_batch_14142/1",
            "generated_at": now_iso(), "batch": b,
            "n": len(sub_rows),
            "metrics": {
                g: {"overall": _overall_metrics(sub_rows, g),
                    "local": _local_metrics(sub_rows, g)}
                for g in EXP_GROUPS},
            "per_dataset": _per_dataset(sub_rows),
            "autonomy": {g: _autonomy_metrics(sub_rows, g)
                         for g in AGENT_GROUPS},
            "adoption": {g: _adoption_metrics(sub_rows, g)
                         for g in AGENT_GROUPS},
            "cost": {g: _cost_metrics(sub_rows, g, experts_by_sid)
                     for g in EXP_GROUPS},
            "paired_tests": _paired_tests(sub_rows, "overall")
            + _paired_tests(sub_rows, "local"),
        }
        bdir = exp_dir / f"batch{b}" / "comparison"
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "summary.json").write_text(
            json.dumps(batch_summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
        (bdir / "report.md").write_text(
            f"# Batch {b} §14.142 七组对照\n\n```json\n"
            + json.dumps({g: {"overall": batch_summary["metrics"][g]["overall"],
                              "local": batch_summary["metrics"][g]["local"]}
                          for g in EXP_GROUPS}, ensure_ascii=False, indent=2)
            + "\n```\n", encoding="utf-8")
    print(json.dumps({
        "exp_dir": str(exp_dir), "through_batch": through,
        "n_scope": len(rows), "failures": len(failures),
        "snapshot": str(exp_dir / "analysis" / snap_name),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
