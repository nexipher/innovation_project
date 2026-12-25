#!/usr/bin/env python3
"""§14.199.3 offline 140-case six-arm review workbench builder."""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(FIX))
sys.path.insert(0, str(FIX / "scripts"))
import full_regression_14199_3_common as C  # noqa: E402
from eval200_14142_common import mask_data  # noqa: E402

EXP = C.EXP
REVIEW = EXP / "review"
ASSETS = REVIEW / "assets"
CASES_DIR = ASSETS / "cases"
DATA_MANIFEST = MAIN / "sft_data/expert_evidence_calibration_14195_20261224/data_manifest.json"


def jload(p, default=None):
    return C.jload(p, default)


def save_jpeg(img, path, max_side=680, quality=80):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(img, np.ndarray):
        img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    if img.width > max_side or img.height > max_side:
        img = img.copy()
        img.thumbnail((max_side, max_side))
    img.convert("RGB").save(path, quality=quality, optimize=True)


def heat(bgr, arr, path):
    arr = np.asarray(arr, dtype=np.float32)
    if arr.ndim == 3:
        arr = arr.max(axis=2)
    lo, hi = float(np.nanmin(arr)), float(np.nanmax(arr))
    norm = (arr - lo) / (hi - lo) if hi > lo else np.zeros_like(arr)
    u8 = np.clip(norm * 255, 0, 255).astype(np.uint8)
    col = cv2.applyColorMap(u8, cv2.COLORMAP_JET)
    col = cv2.resize(col, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_LINEAR)
    save_jpeg(col, path)


def gt_overlay(bgr, mask, path):
    out = bgr.copy()
    if mask is not None:
        m = mask.astype(bool)
        red = np.zeros_like(out)
        red[:, :] = (0, 0, 255)
        out[m] = (out[m] * 0.45 + red[m] * 0.55).astype(np.uint8)
    save_jpeg(out, path)


def cand_overlay(bgr, cands, path):
    out = bgr.copy()
    h, w = out.shape[:2]
    for c in cands or []:
        bbox = c.get("bbox")
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        try:
            y0, x0, y1, x1 = [float(v) for v in bbox]
        except Exception:  # noqa: BLE001
            continue
        p0 = (max(0, int(x0 / 1000 * w)), max(0, int(y0 / 1000 * h)))
        p1 = (min(w - 1, int(x1 / 1000 * w)), min(h - 1, int(y1 / 1000 * h)))
        src = str(c.get("sources") or "")
        col = (255, 0, 255) if "pim" in src.lower() and "trufor" not in src.lower() else (255, 255, 0)
        cv2.rectangle(out, p0, p1, col, 2)
        label = f"{c.get('candidate_id', '?')} {src} m={c.get('mean_response', 0):.2f}" \
            if isinstance(c.get("mean_response"), (int, float)) else f"{c.get('candidate_id', '?')} {src}"
        cv2.putText(out, label, (p0[0] + 2, max(12, p0[1] - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, col, 1, cv2.LINE_AA)
    save_jpeg(out, path)


def compact_final_verdict(fv):
    fv = fv if isinstance(fv, dict) else {}
    out = {k: fv.get(k) for k in (
        "verdict", "verdict_status", "local_manipulation", "suspicious_regions",
        "certainty", "primary_evidence", "verdict_validation_failed",
        "conclusion", "turn_accounting", "final_status",
        "last_check_unresolved", "review_action_permission_audit") if k in fv}
    vv = fv.get("verdict_validation")
    if isinstance(vv, dict):
        checks = []
        for c in vv.get("checks") or []:
            if isinstance(c, dict):
                checks.append({k: c.get(k) for k in (
                    "turn", "status", "candidate_verdict", "candidate_local",
                    "reason", "trigger_reason", "budget_mode", "extra_final_only",
                    "merged_review_types", "corrected_calls_requested",
                    "corrected_calls_executed") if k in c})
        out["verdict_validation"] = {
            k: vv.get(k) for k in (
                "status", "trigger_reason", "failure_reason", "checks",
                "extra_final_only", "original_verdict", "final_verdict",
                "original_local", "final_local", "local_downgrade",
                "local_downgrade_audit", "turn_accounting") if k in vv}
        out["verdict_validation"]["checks"] = checks
    syn = fv.get("independent_synthesis")
    if isinstance(syn, dict):
        out["independent_synthesis"] = {
            k: syn.get(k) for k in ("status", "failure_reason", "output_text",
                                    "raw_output", "elapsed_s", "input_tokens",
                                    "generated_tokens", "truncated") if k in syn}
    return out


def trace_digest(trace):
    conv = []
    for m in trace.get("conversations") or []:
        if isinstance(m, dict):
            val = str(m.get("value") or "")
            if val.startswith("{") and '"evidence_id"' in val[:200]:
                val = val[:1000] + (" …[evidence token truncated; see evidence_summary]" if len(val) > 1000 else "")
            else:
                val = val[:5000]
            conv.append({"from": m.get("from"), "value": val})
    evs = []
    for t in trace.get("evidence_chain") or []:
        if not isinstance(t, dict):
            continue
        cr = []
        for c in t.get("candidate_regions") or []:
            if not isinstance(c, dict):
                continue
            cr.append({
                "candidate_id": c.get("candidate_id"),
                "sources": c.get("sources") or (list((c.get("per_source") or {}).keys())),
                "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                "mean_response": c.get("mean_response"),
                "reliability": c.get("reliability"),
            })
        evs.append({
            "call_id": t.get("call_id"), "source": t.get("source"),
            "raw_metric": t.get("raw_metric"), "threshold": t.get("threshold"),
            "strength": t.get("strength"), "support": t.get("support"),
            "region_normalized_1000": t.get("region_normalized_1000"),
            "map_stats": t.get("map_stats"), "model_delivered": t.get("model_delivered"),
            "candidate_regions": cr,
            "spatial_relations": t.get("candidate_spatial_relations") or [],
            "phenomenon": str(t.get("phenomenon") or "")[:700],
            "reasoning": str(t.get("reasoning") or "")[:700],
            "condition_metadata": t.get("condition_metadata"),
        })
    raw_calls = []
    for mc in ((trace.get("metadata") or {}).get("model_calls") or []):
        if not isinstance(mc, dict):
            continue
        raw = str(mc.get("raw_output") or "")
        eff = str(mc.get("effective_output") or "")
        valid = bool(mc.get("valid"))
        raw_calls.append({
            "turn": mc.get("turn"), "attempt": mc.get("attempt"),
            "protocol_mode": mc.get("protocol_mode"), "valid": valid,
            "format_error_code": mc.get("format_error_code"),
            "format_error": mc.get("format_error"),
            # valid output is already in conversations; keep invalid raw output
            "raw_output": "" if valid else raw[:3000],
            "effective_output": "" if (valid and eff == raw) else eff[:3000],
            "repair_type": mc.get("repair_type"),
            "correction_from_previous_attempt": "" if not mc.get("attempt") else str(
                mc.get("correction_from_previous_attempt") or "")[:2500],
        })
    return conv, evs, raw_calls


def score_band(v):
    if not isinstance(v, (int, float)):
        return "unknown"
    if v < 0.2:
        return "<0.2"
    if v < 0.4:
        return "0.2-0.4"
    if v < 0.5:
        return "0.4-0.5"
    if v < 0.6:
        return "0.5-0.6"
    if v < 0.75:
        return "0.6-0.75"
    if v < 0.8:
        return "0.75-0.8"
    return ">=0.8"


def state_of(f, dim):
    if not f:
        return "missing"
    truth = f.get("truth_overall") if dim == "overall" else f.get("truth_local")
    pred = f.get("formal_overall") if dim == "overall" else f.get("formal_local")
    if not truth:
        return "unlabeled"
    if f.get("overall_system_failure") if dim == "overall" else f.get("local_system_failure"):
        return "system_failure"
    if pred == "Uncertain":
        return "uncertain"
    return "correct" if pred == truth else "wrong"


def build_flags(case, feats):
    a0, a1, a2 = (feats.get(k, {}).get(case["sample_id"]) for k in ("A0", "A1", "A2"))
    b0, b1, b2 = (feats.get(k, {}).get(case["sample_id"]) for k in ("B0", "B1", "B2"))
    fo = case["truth_overall"]; fl = case["truth_local"]
    f = {}

    def st(x, dim):
        return state_of(x, dim) if x else "missing"

    def gain(old, new, dims=("overall",)):
        if not old or not new:
            return False
        return any(st(old, d) in ("wrong", "uncertain", "system_failure")
                   and st(new, d) == "correct" for d in dims)

    def reg(old, new, dims=("overall",)):
        if not old or not new:
            return False
        return any(st(old, d) == "correct"
                   and st(new, d) in ("wrong", "uncertain", "system_failure") for d in dims)

    f["fast_gain_A2_vs_A1"] = gain(a1, a2)
    f["fast_regression_A2_vs_A1"] = reg(a1, a2)
    f["fast_gain_A2_vs_A0"] = gain(a0, a2)
    f["fast_regression_A2_vs_A0"] = reg(a0, a2)
    f["deep_gain_B2_vs_B0"] = gain(b0, b2, ("overall", "local"))
    f["deep_regression_B2_vs_B0"] = reg(b0, b2, ("overall", "local"))
    f["deep_gain_B2_vs_B1"] = gain(b1, b2, ("overall", "local"))
    f["deep_regression_B2_vs_B1"] = reg(b1, b2, ("overall", "local"))
    f["gain_any"] = bool(f["fast_gain_A2_vs_A1"] or f["fast_gain_A2_vs_A0"]
                         or f["deep_gain_B2_vs_B0"] or f["deep_gain_B2_vs_B1"])
    f["regression_any"] = bool(f["fast_regression_A2_vs_A1"] or f["fast_regression_A2_vs_A0"]
                               or f["deep_regression_B2_vs_B0"] or f["deep_regression_B2_vs_B1"])
    f["changed_any"] = bool(
        any(x and y and x.get("formal_overall") != y.get("formal_overall")
            for x, y in ((a1, a2), (a0, a2), (b0, b2), (b1, b2)))
        or any(x and y and x.get("formal_local") != y.get("formal_local")
               for x, y in ((b0, b2), (b1, b2)))
        or any(x and y and x.get("raw_overall") != y.get("raw_overall")
               for x, y in ((a1, a2), (b0, b2))))
    f["real_fp_any"] = bool(any(
        x and fo == "Real" and x.get("formal_overall") == "Fake"
        for x in (a0, a1, a2, b0, b1, b2)))
    f["real_fp_A2"] = bool(fo == "Real" and a2 and a2.get("formal_overall") == "Fake")
    f["real_fp_B2"] = bool(fo == "Real" and b2 and b2.get("formal_overall") == "Fake")
    f["new_real_fp_A2"] = bool(f["real_fp_A2"] and a1 and a1.get("formal_overall") != "Fake")
    f["new_real_fp_B2"] = bool(f["real_fp_B2"] and b0 and b0.get("formal_overall") != "Fake")
    f["local_fp_B2"] = bool(fl == "Not tampered" and b2 and b2.get("formal_local") == "Tampered")
    f["new_local_fp_B2"] = bool(f["local_fp_B2"] and b0 and b0.get("formal_local") != "Tampered")
    f["fast_fn_A2"] = bool(fo == "Fake" and a2 and a2.get("formal_overall") != "Fake")
    f["deep_fn_B2"] = bool(fl == "Tampered" and b2 and b2.get("formal_local") != "Tampered")
    f["fn_any"] = bool(f["fast_fn_A2"] or f["deep_fn_B2"])
    f["abstain_any"] = bool(any(
        x and (x.get("formal_overall") == "Uncertain"
               or (x.get("mode") == "deep" and x.get("formal_local") == "Uncertain"))
        for x in (a0, a1, a2, b0, b1, b2)))
    f["system_failure_any"] = bool(any(
        x and (x.get("overall_system_failure") or x.get("local_system_failure"))
        for x in (a0, a1, a2, b0, b1, b2)))
    f["new_system_failure_A2"] = bool(
        a2 and (a2.get("overall_system_failure") or a2.get("local_system_failure"))
        and not (a1 and (a1.get("overall_system_failure") or a1.get("local_system_failure"))))
    f["new_system_failure_B2"] = bool(
        b2 and (b2.get("overall_system_failure") or b2.get("local_system_failure"))
        and not (b0 and (b0.get("overall_system_failure") or b0.get("local_system_failure"))))
    f["engineering_validation_failed"] = bool(any(
        x and (x.get("validation_failed") or x.get("evidence_check_failed")
               or x.get("evidence_check_status") == "failed")
        for x in (a0, a1, a2, b0, b1, b2)))
    f["orig60"] = case["task_set"] == "orig60"
    f["cross80"] = case["task_set"] == "cross80"
    f["orig16"] = case["set_group"] == "orig16"
    f["remaining44"] = case["set_group"] == "orig_remaining44"
    f["cross12"] = case["set_group"] == "cross12"
    f["cross_remaining68"] = case["set_group"] == "cross_remaining68"
    f["cord_observation"] = not case["score_primary"]
    f["pim_added_deep"] = bool(b2 and b2.get("pim_called") and not (b0 and b0.get("pim_called")))
    f["pim_removed_deep"] = bool(b0 and b0.get("pim_called") and not (b2 and b2.get("pim_called")))
    f["pim_added_fast"] = bool(a2 and a2.get("pim_called") and not (a1 and a1.get("pim_called")))
    f["pim_removed_fast"] = bool(a1 and a1.get("pim_called") and not (a2 and a2.get("pim_called")))
    f["controller_issue"] = bool(case.get("engineering_issue_ids"))
    case["flags"] = f
    tags = []
    label_map = [
        ("fast_gain_A2_vs_A1", "快判改对(vsA1)"), ("fast_regression_A2_vs_A1", "快判改错(vsA1)"),
        ("fast_gain_A2_vs_A0", "快判改对(vsA0)"), ("fast_regression_A2_vs_A0", "快判改错(vsA0)"),
        ("deep_gain_B2_vs_B0", "深判改对(vsB0)"), ("deep_regression_B2_vs_B0", "深判改错(vsB0)"),
        ("deep_gain_B2_vs_B1", "深判改对(vsB1)"), ("deep_regression_B2_vs_B1", "深判改错(vsB1)"),
        ("new_real_fp_A2", "快判新增真图误报"), ("new_real_fp_B2", "深判新增真图误报"),
        ("new_local_fp_B2", "深判新增局部误报"), ("local_fp_B2", "深判局部误报"),
        ("fn_any", "漏检"), ("abstain_any", "弃权"),
        ("new_system_failure_A2", "快判新增系统失败"), ("new_system_failure_B2", "深判新增系统失败"),
        ("system_failure_any", "系统/校验失败"), ("engineering_validation_failed", "工程校验"),
        ("pim_added_deep", "深PIM新增"), ("pim_removed_deep", "深PIM减少"),
        ("pim_added_fast", "快PIM新增"), ("pim_removed_fast", "快PIM减少"),
        ("cord_observation", "CORD观察"), ("orig60", "原60"), ("cross80", "跨域80"),
    ]
    for k, label in label_map:
        if f.get(k):
            tags.append(label)
    case["tags"] = tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REVIEW)
    args = ap.parse_args()
    out = args.out
    assets = out / "assets"
    cases_dir = assets / "cases"
    if out.exists():
        shutil.rmtree(out)
    cases_dir.mkdir(parents=True)
    truth = C.load_truth()
    feat_payload = jload(EXP / "analysis/case_features.json", {})
    feats = feat_payload.get("arms", {})
    entries = {arm: C.load_arm_entries(arm) for arm in C.ARMS}
    dm = {r["sample_id"]: r for r in (jload(DATA_MANIFEST, {}).get("samples") or [])}
    eng_map = collections.defaultdict(list)
    eng_csv = EXP / "analysis/engineering_issues.csv"
    if eng_csv.exists():
        for r in csv.DictReader(open(eng_csv, encoding="utf-8")):
            for tok in str(r.get("sample_ids") or "").split(";"):
                tok = tok.strip()
                if tok:
                    sid = tok.split(":")[-1]
                    eng_map[sid].append(r.get("issue_id"))
    cases = []
    missing_assets = []
    total_assets = 0
    for idx, (sid, s) in enumerate(truth.items(), 1):
        slug = f"{s.get('set_group')}__{sid}"
        cdir = cases_dir / slug
        cdir.mkdir(parents=True)
        img = cv2.imread(s["path"], cv2.IMREAD_COLOR)
        if img is None:
            raise SystemExit(f"cannot read {s['path']}")
        md = mask_data(s) if s.get("mask_path") else None
        mask = md[2] if md else None
        save_jpeg(img, cdir / "orig.jpg")
        if mask is not None:
            gt_overlay(img, mask, cdir / "gt_overlay.jpg")
        cache_paths = dm.get(sid, {})
        trp = Path(cache_paths.get("trufor_cache_path", ""))
        pip = Path(cache_paths.get("pim_cache_path", ""))
        tr_score = None
        if trp.exists():
            z = np.load(trp, allow_pickle=True)
            mp = z["map"]
            cp = z["conf"] if "conf" in z.files else None
            tr_score = float(np.asarray(z["score"]).reshape(-1)[0]) if "score" in z.files else None
            heat(img, mp, cdir / "trufor_map.jpg")
            if cp is not None:
                heat(img, cp, cdir / "trufor_conf.jpg")
        if pip.exists():
            z = np.load(pip, allow_pickle=True)
            pm = (z["map_uint8"].astype(np.float32) / 255.0
                  if "map_uint8" in z.files else np.asarray(z["map"], dtype=np.float32))
            heat(img, pm, cdir / "pim_map.jpg")
        arm_data = {}
        for arm in C.ARMS:
            f = feats.get(arm, {}).get(sid)
            if not f:
                arm_data[arm] = {}
                continue
            ent = entries[arm].get(sid) or {}
            rec = ent.get("record") or {}
            trace = C.trace_of(rec)
            conv, evs, raw_calls = trace_digest(trace)
            is_deep = C.ARM_META[arm]["mode"] == "deep"
            if is_deep and f.get("candidates"):
                cand_overlay(img, f["candidates"], cdir / f"cand_{arm}.jpg")
            fv = trace.get("final_verdict") or {}
            evidence_check = fv.get("evidence_check") if isinstance(fv.get("evidence_check"), dict) else {}
            last_checks = f.get("last_check_checks") or []
            cands = [{
                "candidate_id": c.get("candidate_id"), "sources": c.get("source_list"),
                "bbox": c.get("bbox"), "mean_response": c.get("mean_response"),
                "reliability": c.get("reliability"), "pim_region_response": c.get("pim_region_response"),
                "strong": c.get("is_strong_candidate"), "gt_hit": c.get("gt_hit_bbox_ge_0.1"),
                "gt_bbox_iou": c.get("gt_bbox_iou"), "gt_mask_iou": c.get("gt_mask_iou"),
                "adopted": c.get("adopted_as_tampered"),
                "cited_in_regions": c.get("cited_in_regions"),
                "referenced_in_text": c.get("referenced_in_text"),
                "outcome_class": c.get("outcome_class"),
                "high_low": c.get("high_response_lower_reliability"),
                "same_region": c.get("two_local_experts_same_region_support"),
                "layer_primary_id": c.get("layer_primary_id"),
            } for c in f.get("candidates", [])]
            relations = []
            for tok in trace.get("evidence_chain") or []:
                rel = tok.get("candidate_spatial_relations") if isinstance(tok, dict) else None
                if isinstance(rel, list):
                    relations.extend(rel)
            arm_data[arm] = {
                "mode": f["mode"], "source_kind": f["source_kind"],
                "source_label": f["source_label"],
                "raw_overall": f["raw_overall"], "raw_local": f["raw_local"] if is_deep else None,
                "formal_overall": f["formal_overall"],
                "formal_local": f["formal_local"] if is_deep else None,
                "recorded_overall": f["recorded_overall"],
                "recorded_local": f["recorded_local"] if is_deep else None,
                "state_overall": state_of(f, "overall"),
                "state_local": state_of(f, "local") if is_deep else None,
                "overall_correct": f["overall_correct"],
                "local_correct": f["local_correct"] if is_deep else None,
                "overall_system_failure": f["overall_system_failure"],
                "local_system_failure": f["local_system_failure"],
                "order": f["executed_order"], "first_tool": f["first_tool"],
                "expert_calls": f["expert_calls"], "model_turns": f["model_turns"],
                "model_call_attempts": f["model_call_attempts"],
                "format_retries": f["format_retries"],
                "truncated_calls": f["truncated_calls"],
                "elapsed_s": f["elapsed_s"],
                "input_tokens": f["input_tokens"], "generated_tokens": f["generated_tokens"],
                "visual_tokens": f["visual_tokens"],
                "synthesis_status": f["synthesis_status"],
                "synthesis_input_tokens": f["synthesis_input_tokens"],
                "synthesis_generated_tokens": f["synthesis_generated_tokens"],
                "pim_called": f["pim_called"], "pim_roles": f["pim_roles"],
                "pim_triggers": f["pim_triggers"], "pim_event_details": f.get("pim_event_details") or [],
                "pim_roles_text": "+".join(f["pim_roles"]),
                "pim_offline_only": not f["pim_called"],
                "pim_offline_hit_gt": f["offline_pim_hit"],
                "pim_offline_top1_hit_gt": f["offline_pim_top1_hit"],
                "pim_offline_strong": f["offline_pim_strong"],
                "pim_offline_max_response": f["offline_pim_max_response"],
                "trufor_called": f["trufor_called"], "trufor_offline_only": not f["trufor_called"],
                "trufor_called_text": "是" if f["trufor_called"] else "否",
                "pim_called_text": "是" if f["pim_called"] else "否",
                "probe_score": f["probe_score"], "trufor_score": f["trufor_score"],
                "trufor_offline_hit_gt": f["offline_tru_hit"],
                "layer_primary_id": f["layer_primary_id"] if is_deep else None,
                "layer_primary_label": f["layer_primary_label"] if is_deep else None,
                "layer_primary_definition": f["layer_definition"] if is_deep else None,
                "layer_membership_ids": f["layer_membership_ids"] if is_deep else [],
                "candidates": cands, "relations": relations,
                "natural_visual_rejection": f["natural_visual_rejection"],
                "report": f["report"], "reasoning": f["reasoning"],
                "reasoning_excerpt": f["reasoning"][:5000],
                "synthesis": f["synthesis"],
                "evidence_check_status": f["evidence_check_status"],
                "evidence_defects": f["evidence_defects"],
                "evidence_check_failed": bool(f["evidence_check_status"] == "failed" or f["evidence_defects"]),
                "vv_status": f["vv_status"], "vv_fail_reasons": f["vv_fail_reasons"],
                "validation_failed": bool(f["vv_status"] == "failed"
                                          or f["final_status"].get("verdict_accepted") is False),
                "failure_category": f["final_status"].get("failure_category"),
                "report_check": f["report_check"], "synthesis_check": f["synthesis_check"],
                "certainty_check": f["certainty_check"], "coverage_check": f["coverage_check"],
                "objective_categories": f["objective_categories"],
                "attribution_categories": f["attribution_categories"],
                "last_check_checks": last_checks,
                "repeated_action_turns": f["repeated_action_turns"],
                "invalid_action_turns": f["invalid_action_turns"],
                "unavailable_tool_calls": f["unavailable_tool_calls"],
                "failed_tool_calls": f["failed_tool_calls"],
                "final_verdict": compact_final_verdict(fv),
                "evidence_check": evidence_check,
                "conversations": conv, "evidence_summary": evs, "raw_model_calls": raw_calls,
            }
        rels_assets = {}
        for fn in ("orig.jpg", "gt_overlay.jpg", "trufor_map.jpg", "trufor_conf.jpg",
                   "pim_map.jpg", "cand_B0.jpg", "cand_B1.jpg", "cand_B2.jpg"):
            if (cdir / fn).exists():
                rels_assets[fn] = f"assets/cases/{slug}/{fn}"
                total_assets += 1
            elif fn in ("orig.jpg", "trufor_map.jpg"):
                missing_assets.append(f"{slug}/{fn}")
        b0, b1, b2 = (arm_data.get(k, {}) for k in ("B0", "B1", "B2"))
        strength_flags = []
        for arm_name, a in (("B0", b0), ("B1", b1), ("B2", b2)):
            cands = a.get("candidates") or []
            strength_flags.append("has_candidates" if cands else "no_candidates")
            if any(c["strong"] for c in cands):
                strength_flags.append("has_strong")
            if any(c["strong"] and c["gt_hit"] and not c["adopted"] for c in cands):
                strength_flags.append("strong_rejected")
            if any(c["strong"] and c["gt_hit"] and c["adopted"] for c in cands):
                strength_flags.append("strong_adopted")
            if any(c["high_low"] and c["adopted"] for c in cands):
                strength_flags.append("high_low_adopted")
            if any(c["high_low"] and c["outcome_class"] == "correct_adoption" for c in cands):
                strength_flags.append("high_low_correct_adopted")
            if any(c["strong"] and not c["gt_hit"] and c["adopted"] for c in cands):
                strength_flags.append("strong_off_gt_adopted")
            if any((not c["strong"]) and c["gt_hit"] and c["adopted"] for c in cands):
                strength_flags.append("nonstrong_gt_adopted")
        strength_flags = sorted(set(strength_flags))
        b1f = feats.get("B1", {}).get(sid, {})
        case = {
            "key": slug, "set_group": s.get("set_group"), "task_set": s.get("task_set"),
            "sample_id": sid, "dataset": s.get("dataset"), "source_id": s.get("source_id"),
            "content_class": dm.get(sid, {}).get("content_class"),
            "base_type": dm.get(sid, {}).get("base_type"),
            "truth_overall": s.get("truth_overall"), "truth_local": s.get("truth_local"),
            "score_primary": bool(s.get("score_primary")),
            "mask_ratio": s.get("mask_ratio"), "resized": s.get("resized"),
            "observed_14197": bool(s.get("observed_14197")),
            "remaining_unobserved": bool(s.get("remaining_unobserved")),
            "trufor_offline_score": tr_score if tr_score is not None else b1f.get("trufor_score"),
            "trufor_band": score_band(tr_score if tr_score is not None else b1f.get("trufor_score")),
            "offline_pim_hit_gt": b1f.get("offline_pim_hit"),
            "offline_pim_top1_hit_gt": b1f.get("offline_pim_top1_hit"),
            "offline_pim_strong": b1f.get("offline_pim_strong"),
            "offline_pim_max_response": b1f.get("offline_pim_max_response"),
            "offline_trufor_hit_gt": b1f.get("offline_tru_hit"),
            "assets": rels_assets, "arms": arm_data,
            "strength_flags": strength_flags,
            "strength_label": ",".join(strength_flags) if strength_flags else "none",
            "engineering_issue_ids": eng_map.get(sid, []),
        }
        build_flags(case, feats)
        cases.append(case)
        if idx % 20 == 0:
            print(f"built {idx}/140", flush=True)
    flags = ["gain_any", "regression_any", "changed_any",
             "new_real_fp_A2", "new_real_fp_B2", "real_fp_any",
             "new_local_fp_B2", "local_fp_B2", "fn_any", "abstain_any",
             "system_failure_any", "new_system_failure_A2", "new_system_failure_B2",
             "engineering_validation_failed", "controller_issue",
             "orig60", "cross80", "orig16", "remaining44", "cross12",
             "cross_remaining68", "cord_observation",
             "pim_added_deep", "pim_removed_deep", "pim_added_fast", "pim_removed_fast"]
    filter_counts = {k: sum(1 for c in cases if c["flags"].get(k)) for k in flags}
    datasets = sorted({c["dataset"] for c in cases if c["dataset"]})
    domains = sorted({c["content_class"] for c in cases if c["content_class"]})
    bands = sorted({c["trufor_band"] for c in cases})
    strength_options = sorted({x for c in cases for x in c["strength_flags"]})
    data = {
        "schema": "workbench_14199_3/1", "n": len(cases),
        "note": ("离线专家缓存图与离线 PIM/TruFor 读数供审核；若某臂未实际调用专家，"
                 "卡片明确标注模型不可见，不得将离线缓存视为模型输入。"),
        "datasets": datasets, "domains": domains, "score_bands": bands,
        "strength_options": strength_options, "flags": flags, "cases": cases,
    }
    (out / "wb_data.js").write_text(
        "window.WB_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    (out / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    build = {
        "schema": "workbench_14199_3_build/1", "n_cases": len(cases),
        "assets_total": total_assets, "missing_asset_refs": missing_assets,
        "by_set_group": dict(collections.Counter(c["set_group"] for c in cases)),
        "by_dataset": dict(collections.Counter(c["dataset"] for c in cases)),
        "by_domain": dict(collections.Counter(c["content_class"] for c in cases)),
        "filter_counts": filter_counts, "datasets": datasets, "domains": domains,
        "score_bands": bands, "strength_options": strength_options,
        "search_check_sample": cases[0]["sample_id"],
        "data_js_bytes": (out / "wb_data.js").stat().st_size,
        "html_bytes": (out / "index.html").stat().st_size,
        "relative_references_only": True,
    }
    (out / "workbench_14199_3_build.json").write_text(
        json.dumps(build, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zpath = EXP / "review_14199_3.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(out.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(out).as_posix())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    (EXP / "review_14199_3.zip.sha256").write_text(f"{sha}  review_14199_3.zip\n", encoding="utf-8")
    print(json.dumps({"ok": True, "n_cases": len(cases),
                      "missing_asset_refs": missing_assets,
                      "assets_total": total_assets, "build": build,
                      "zip": str(zpath), "zip_bytes": zpath.stat().st_size,
                      "zip_sha256": sha}, ensure_ascii=False, indent=1))


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.199.3 六组完整140图审核工作台</title>
<style>
:root{--bg:#0e1116;--card:#171c24;--line:#2b3340;--txt:#e6edf3;--muted:#9aa7b4;--accent:#6ee7b7;--warn:#fbbf24;--bad:#fb7185;--blue:#93c5fd}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:13px/1.5 system-ui,"Segoe UI",sans-serif}
header{padding:12px 18px;border-bottom:1px solid var(--line);background:#11161e;position:sticky;top:0;z-index:3}
h1{font-size:16px;margin:0 0 4px}.sub{color:var(--muted);font-size:11px}
.bar{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:7px}
.bar input[type=search]{background:#0b0f14;border:1px solid var(--line);color:var(--txt);padding:6px 9px;border-radius:6px;min-width:240px}
.bar select{background:#0b0f14;border:1px solid var(--line);color:var(--txt);padding:5px 6px;border-radius:6px;font-size:12px}
.chips{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}
button{background:#1f2937;color:var(--txt);border:1px solid var(--line);padding:4px 8px;border-radius:999px;cursor:pointer;font-size:11px}
button.on{background:#064e3b;border-color:#10b981;color:#d1fae5}
main{padding:12px 16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(680px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:11px}
.card h2{font-size:13px;margin:0 0 3px;word-break:break-all}
.meta{color:var(--muted);font-size:11px;margin-bottom:5px}
.tags{display:flex;gap:4px;flex-wrap:wrap;margin:4px 0 7px}
.tag{font-size:10px;background:#1f2937;border:1px solid var(--line);padding:1px 6px;border-radius:999px}
.tag.good{border-color:#10b981;color:#a7f3d0}.tag.bad{border-color:#fb7185;color:#fecdd3}.tag.warn{border-color:#fbbf24;color:#fde68a}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(96px,1fr));gap:5px}
figure{margin:0;background:#0b0f14;border:1px solid var(--line);border-radius:6px;overflow:hidden}
figure img{width:100%;height:112px;object-fit:contain;background:#000;display:block;cursor:zoom-in}
figcaption{padding:2px 4px;font-size:9px;color:var(--muted);line-height:1.25}
.offline{color:#fbbf24;font-weight:600}
.armrow{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;margin-top:6px}
.arm{background:#0b0f14;border:1px solid var(--line);border-radius:6px;padding:7px;font-size:11px}
.arm h3{font-size:11px;margin:0 0 3px;color:#cbd5e1}
.verdict{font-weight:700;color:var(--blue)}.muted{color:var(--muted)}
.bad{color:#fecdd3}.good{color:#a7f3d0}.warn{color:#fde68a}
details{margin-top:4px}summary{cursor:pointer;color:var(--blue);font-size:11px}
pre{white-space:pre-wrap;word-break:break-word;background:#0b0f14;border:1px solid var(--line);padding:6px;border-radius:5px;font-size:11px;max-height:260px;overflow:auto;margin:4px 0}
table{border-collapse:collapse;width:100%;margin:4px 0;font-size:10px}
th,td{border-bottom:1px solid var(--line);padding:2px 4px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500}
.wrap{white-space:pre-wrap;word-break:break-word}.small{font-size:10px}
.arm img{width:100%;max-height:150px;object-fit:contain;background:#000;border:1px solid var(--line);border-radius:4px;margin-top:4px;cursor:zoom-in}
#modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:99;align-items:center;justify-content:center;flex-direction:column;padding:20px}
#modal img{max-width:96vw;max-height:88vh;object-fit:contain;border:1px solid #555;background:#000}
#modal .cap{color:#ddd;font-size:12px;margin-top:8px;text-align:center}
#modal .close{position:absolute;top:12px;right:18px;font-size:22px;color:#fff;cursor:pointer}
@media(max-width:1100px){.armrow{grid-template-columns:1fr}main{grid-template-columns:1fr}}
</style></head><body>
<header><h1>§14.199.3 原60 + 跨域80 · 六组（A0/A1/A2 · B0/B1/B2）完整回归审核工作台</h1>
<div class="sub" id="sub"></div>
<div class="bar">
 <input id="q" type="search" placeholder="搜索 sample_id / 数据集 / 标签 / 报告 / 证据…">
 <select id="ds"><option value="">数据集：全部</option></select>
 <select id="dom"><option value="">内容领域：全部</option></select>
 <select id="band"><option value="">TruFor图级分数段：全部</option></select>
 <select id="strength"><option value="">候选强度：全部</option></select>
 <select id="callsA2"><option value="">快判A2专家调用：全部</option><option value="0">0</option><option value="1">1</option><option value="2">2</option><option value="3+">3+</option></select>
 <select id="callsB2"><option value="">深判B2专家调用：全部</option><option value="0">0</option><option value="1">1</option><option value="2">2</option><option value="3+">3+</option></select>
 <select id="layerB2"><option value="">深判B2层：全部</option><option value="1">1 强响应高可靠</option><option value="2">2 强响应低可靠</option><option value="3">3 >=0.8无强候选</option><option value="4">4 0.5-0.8有异常区</option><option value="5">5 低分强局部</option><option value="6">6 分数与局部均弱</option><option value="7">7 TruFor+PIM同区</option><option value="8">8 TruFor+PIM不同区/冲突</option><option value="9">9 未调用TruFor</option></select>
</div>
<div class="chips" id="filters"></div>
</header>
<main id="list"></main>
<div id="modal"><span class="close" onclick="closeModal()">×</span><img id="mimg"><div class="cap" id="mcap"></div></div>
<script src="wb_data.js"></script><script>
const D=window.WB_DATA;
const fmt=(v,d=3)=>typeof v==='number'?v.toFixed(d):(v==null?'—':String(v));
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const listEl=document.getElementById('list'), fEl=document.getElementById('filters');
let active='all';
const CHIPS=[['all','全部'],['gain_any','改对/增益'],['regression_any','改错/退化'],['changed_any','有变化'],
 ['new_real_fp_A2','快判新增真图误报'],['new_real_fp_B2','深判新增真图误报'],['real_fp_any','真图误报'],
 ['new_local_fp_B2','深判新增局部误报'],['local_fp_B2','深判局部误报'],['fn_any','漏检'],['abstain_any','弃权'],
 ['system_failure_any','系统/校验失败'],['new_system_failure_A2','快判新增系统失败'],['new_system_failure_B2','深判新增系统失败'],
 ['engineering_validation_failed','工程校验'],['controller_issue','控制器工程问题'],['orig60','原60'],['cross80','跨域80'],
 ['orig16','原16'],['remaining44','仅remaining44'],['cross12','跨域12'],['cross_remaining68','跨域剩余68'],
 ['cord_observation','CORD观察'],['pim_added_deep','深PIM新增'],['pim_removed_deep','深PIM减少'],
 ['pim_added_fast','快PIM新增'],['pim_removed_fast','快PIM减少']];
CHIPS.forEach(([k,lab])=>{const b=document.createElement('button');b.textContent=lab;b.dataset.k=k;if(k==='all')b.classList.add('on');
 b.onclick=()=>{active=k;[...fEl.children].forEach(x=>x.classList.toggle('on',x.dataset.k===k));render();};fEl.appendChild(b);});
function fillSelect(id,vals){const el=document.getElementById(id);vals.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;el.appendChild(o);});}
fillSelect('ds',D.datasets); fillSelect('dom',D.domains||[]); fillSelect('band',D.score_bands);
const strengthLabels={has_candidates:'有候选',no_candidates:'无候选',has_strong:'有强候选',strong_rejected:'强候选被拒',strong_adopted:'强候选被采纳',high_low_adopted:'高响应中低可靠采纳',high_low_correct_adopted:'高响应中低可靠正确采纳',strong_off_gt_adopted:'强候选误采纳',nonstrong_gt_adopted:'非强GT候选采纳'};
const strengthEl=document.getElementById('strength');
D.strength_options.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=strengthLabels[v]||v;strengthEl.appendChild(o);});
function callsMatch(v,sel){if(!sel)return true;if(v==null)return false;if(sel==='3+')return v>=3;return String(v)===sel;}
function match(c){
 if(active!=='all' && !c.flags[active]) return false;
 const ds=document.getElementById('ds').value, dom=document.getElementById('dom').value,
  band=document.getElementById('band').value, st=document.getElementById('strength').value,
  ca=document.getElementById('callsA2').value, cb=document.getElementById('callsB2').value,
  lb=document.getElementById('layerB2').value;
 if(ds && c.dataset!==ds) return false;
 if(dom && c.content_class!==dom) return false;
 if(band && c.trufor_band!==band) return false;
 if(st && !(c.strength_flags||[]).includes(st)) return false;
 if(!callsMatch(c.arms.A2&&c.arms.A2.expert_calls,ca)) return false;
 if(!callsMatch(c.arms.B2&&c.arms.B2.expert_calls,cb)) return false;
 if(lb && String((c.arms.B2&&c.arms.B2.layer_primary_id)||'')!==lb) return false;
 const q=(document.getElementById('q').value||'').trim().toLowerCase();
 if(!q) return true;
 return JSON.stringify(c).toLowerCase().includes(q);
}
function openModal(src,cap){document.getElementById('mimg').src=src;document.getElementById('mcap').textContent=cap||'';document.getElementById('modal').style.display='flex';}
function closeModal(){document.getElementById('modal').style.display='none';document.getElementById('mimg').src='';}
document.getElementById('modal').addEventListener('click',e=>{if(e.target.id==='modal')closeModal();});
function tagClass(t){if(/改对|正确|采纳/.test(t)&&!/误|退化|失败|拒绝|改错/.test(t))return 'good';if(/误报|漏检|退化|失败|拒绝|改错/.test(t))return 'bad';return 'warn';}
function candTable(cands){if(!cands||!cands.length) return '<div class="muted">无已交付候选（该臂未调用/无候选）</div>';
 return `<table><tr><th>ID</th><th>来源</th><th>bbox</th><th>响应</th><th>可靠性</th><th>强</th><th>GT命中</th><th>定位IoU</th><th>采纳/引用</th><th>分类</th></tr>`+
 cands.map(c=>`<tr><td>${esc(c.candidate_id)}</td><td>${esc((c.sources||[]).join('+'))}</td><td>${esc(JSON.stringify(c.bbox))}</td><td>${fmt(c.mean_response)}</td><td>${fmt(c.reliability)}</td><td>${c.strong?'是':'否'}</td><td>${c.gt_hit===true?'是':(c.gt_hit===false?'否':'—')}</td><td>${fmt(c.gt_bbox_iou,2)}/${fmt(c.gt_mask_iou,2)}</td><td>${c.adopted?'采纳':'未采纳'}${c.cited_in_regions?'/引用':''}</td><td>${esc(c.outcome_class||'')}</td></tr>`).join('')+`</table>`;
}
function armBlock(arm,label,c,isFast){
 const r=c.arms[arm]; if(!r||!r.mode) return `<div class="arm"><h3>${label}</h3><div class="muted">未运行/无记录</div></div>`;
 const order=(r.order||[]).join(' → ')||'—';
 const valBad=(r.validation_failed||r.vv_status==='failed'||r.evidence_check_status==='failed')?'bad':'';
 const candImg=(!isFast && c.assets[`cand_${arm}.jpg`])?`<img class="zoomable" loading="lazy" src="${c.assets[`cand_${arm}.jpg`]}" alt="${label} 已交付候选框" onclick="openModal(this.src,this.alt+': ${esc(c.sample_id)}')">`:'';
 const conv=(r.conversations||[]).map((m,i)=>`<details><summary>${i+1}. ${esc(m.from)}</summary><pre>${esc(m.value)}</pre></details>`).join('');
 const raws=(r.raw_model_calls||[]).map(m=>`<details><summary>turn ${m.turn} attempt ${m.attempt} mode=${esc(m.protocol_mode)} valid=${m.valid} code=${esc(m.format_error_code||'')}</summary><pre>RAW:\n${esc(m.raw_output)}\n\nEFFECTIVE:\n${esc(m.effective_output)}${m.correction_from_previous_attempt?'\n\nCORRECTION:\n'+esc(m.correction_from_previous_attempt):''}</pre></details>`).join('');
 const evs=(r.evidence_summary||[]).map(e=>`<details><summary>${esc(e.call_id||'')} · source=${esc(e.source||'')} · metric=${fmt(e.raw_metric)}</summary><pre>${esc(JSON.stringify(e,null,1))}</pre></details>`).join('');
 const cands=r.candidates||[];
 const pimOffline = r.pim_offline_only ? '<span class="offline">PIM未实际调用；离线PIM缓存模型不可见</span>' : '';
 const truOffline = r.trufor_offline_only ? '<span class="offline">TruFor未实际调用；离线TruFor缓存模型不可见</span>' : '';
 return `<div class="arm"><h3>${label}</h3>
 <div>raw：<span class="verdict">${esc(r.raw_overall??'—')}</span>${!isFast?' / '+esc(r.raw_local??'—'):''} · formal有效：<span class="verdict">${esc(r.formal_overall??'—')}</span>${!isFast?' / '+esc(r.formal_local??'—'):''} <span class="${valBad} small">${r.validation_failed?'[校验失败]':''}${r.evidence_check_status?' evc='+esc(r.evidence_check_status):''}${r.vv_status?' vv='+esc(r.vv_status):''}</span></div>
 <div class="muted">来源：${esc(r.source_label||r.source_kind||'')}</div>
 <div class="muted">实际调用顺序：${esc(order)} · TruFor=${r.trufor_called_text} · PIM=${r.pim_called_text}${r.pim_roles_text?' ('+esc(r.pim_roles_text)+')':''}</div>
 <div class="muted">耗时 ${fmt(r.elapsed_s,1)}s · calls ${r.expert_calls??'—'} · turns ${r.model_turns??'—'} · retries ${r.format_retries??'—'} · trunc ${r.truncated_calls??'—'} · synth=${esc(r.synthesis_status||'—')} · tokens ${r.input_tokens??'—'}/${r.generated_tokens??'—'}</div>
 ${!isFast?`<div class="muted">层级：${esc(r.layer_primary_id||'—')} ${esc(r.layer_primary_label||'')} ${r.layer_membership_ids&&r.layer_membership_ids.length>1?'(membership '+esc(r.layer_membership_ids.join('|'))+')':''} · TruFor分=${fmt(r.trufor_score)} · PROBE=${fmt(r.probe_score)} · 候选=${cands.length}</div>`:''}
 <div class="small">${truOffline} ${pimOffline}</div>
 ${candImg}
 ${!isFast?`<details><summary>已交付关键证据 / 候选 / 定位</summary>${candTable(cands)}<pre>${esc(JSON.stringify({relations:r.relations,last_check:r.last_check_checks,pim_events:r.pim_event_details,objective:r.objective_categories,certainty:r.certainty_check,coverage:r.coverage_check},null,1))}</pre></details>`:''}
 <details><summary>报告 / reasoning / synthesis（点击展开）</summary><div class="wrap"><b>report:</b> ${esc(r.report||'')}</div><details><summary>reasoning</summary><pre>${esc(r.reasoning||'')}</pre></details>${!isFast?`<details><summary>independent synthesis</summary><pre>${esc(r.synthesis||'（无）')}</pre></details>`:''}</details>
 <details><summary>最终裁决原始对象</summary><pre>${esc(JSON.stringify(r.final_verdict||{},null,1).slice(0,30000))}</pre></details>
 <details><summary>关键证据 token 摘要</summary>${evs||'<div class="muted">无</div>'}</details>
 <details><summary>模型原始回复 / 格式重试 / 校验反馈</summary>${raws||'<div class="muted">无</div>'}</details>
 <details><summary>对话（含系统提示/校验反馈/模型回复）</summary>${conv||'<div class="muted">无</div>'}</details>
 <details><summary>校验/缺陷/归因</summary><pre>${esc(JSON.stringify({evidence_defects:r.evidence_defects,report_check:r.report_check,synthesis_check:r.synthesis_check,attribution:r.attribution_categories},null,1))}</pre></details>
 </div>`;
}
function render(){
 const items=D.cases.filter(match);
 document.getElementById('sub').textContent=`显示 ${items.length}/${D.n} 个案例 · 有效136 + CORD4观察 · 离线图仅作审核参考，未调用专家时模型不可见`;
 listEl.innerHTML=items.map(c=>{
  const tags=(c.tags||[]).map(t=>`<span class="tag ${tagClass(t)}">${esc(t)}</span>`).join('');
  const fig=(key,cap,modalCap)=>{const p=c.assets[key];return p?`<figure><img class="zoomable" loading="lazy" src="${p}" alt="${esc(cap)}" onclick="openModal(this.src,this.dataset.cap)" data-cap="${esc(modalCap||cap)}"><figcaption>${esc(cap)}</figcaption></figure>`:'';};
  const b0=c.arms.B0||{}, b1=c.arms.B1||{}, b2=c.arms.B2||{}, a0=c.arms.A0||{}, a1=c.arms.A1||{}, a2=c.arms.A2||{};
  const pimLabel=`PIM异常图（离线缓存；B0调用=${b0.pim_called===true?'是':'否'} B1调用=${b1.pim_called===true?'是':'否'} B2调用=${b2.pim_called===true?'是':'否'}）`;
  return `<section class="card" data-key="${esc(c.key)}">
   <h2>${esc(c.sample_id)}</h2>
   <div class="meta">${esc(c.set_group)} · ${esc(c.task_set)} · ${esc(c.dataset||'—')} · 领域 ${esc(c.content_class||'—')} · 底图 ${esc(c.base_type||'—')} · GT ${esc(c.truth_overall)} / ${esc(c.truth_local)} · TruFor离线图级分 ${fmt(c.trufor_offline_score)} (${esc(c.trufor_band)}) · 已观察=${!!c.observed_14197} · mask=${fmt(c.mask_ratio)} · resized=${!!c.resized}</div>
   <div class="tags">${tags}</div>
   ${c.engineering_issue_ids&&c.engineering_issue_ids.length?`<div class="small warn">工程问题：${esc(c.engineering_issue_ids.join(', '))}</div>`:''}
   <div class="grid">
     ${fig('orig.jpg','原始输入',`${c.sample_id} · 原始输入`)}
     ${fig('gt_overlay.jpg','离线GT掩码（仅评分）',`${c.sample_id} · GT掩码（仅离线评分）`)}
     ${fig('trufor_map.jpg',`TruFor异常图（离线缓存；B0调用=${b0.trufor_called===true?'是':'否'} B1调用=${b1.trufor_called===true?'是':'否'} B2调用=${b2.trufor_called===true?'是':'否'}）`,`${c.sample_id} · TruFor异常图（离线缓存）`)}
     ${fig('trufor_conf.jpg','TruFor可靠性图（离线缓存）',`${c.sample_id} · TruFor可靠性图（离线缓存）`)}
     ${fig('pim_map.jpg',pimLabel,`${c.sample_id} · PIM异常图（离线缓存）`)}
   </div>
   <div class="small muted">离线PIM缓存：hitGT=${!!c.offline_pim_hit_gt} top1Hit=${!!c.offline_pim_top1_hit_gt} strong=${!!c.offline_pim_strong} max=${fmt(c.offline_pim_max_response)}；离线TruFor：hitGT=${!!c.offline_trufor_hit_gt}。未实际调用时该证据不作为模型输入。</div>
   <div class="armrow">${armBlock('B0','B0 baseline-14.196 深判',c,false)}${armBlock('B1','B1 §14.197 深判',c,false)}${armBlock('B2','B2 §14.199.2c 集成深判',c,false)}</div>
   <div class="armrow">${armBlock('A0','A0 baseline-14.196 快判',c,true)}${armBlock('A1','A1 §14.197 快判',c,true)}${armBlock('A2','A2 §14.199.2c 集成快判',c,true)}</div>
  </section>`;
 }).join('') || '<div class="card">没有匹配案例，请调整筛选或搜索。</div>';
}
['q','ds','dom','band','strength','callsA2','callsB2','layerB2'].forEach(id=>document.getElementById(id).addEventListener('input',render));
render();
</script></body></html>
"""

if __name__ == "__main__":
    main()
