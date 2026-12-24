#!/usr/bin/env python3
"""§14.198 compact offline review workbench for all 140 cases (relative paths)."""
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

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import full_regression_14198_common as C  # noqa: E402
from eval200_14142_common import mask_data, regions_iou  # noqa: E402

EXP = C.EXP
REVIEW = EXP / "review"
ASSETS = REVIEW / "assets"
CASES_DIR = ASSETS / "cases"
DATA_MANIFEST = ROOT / "sft_data/expert_evidence_calibration_14195_20261224/data_manifest.json"


def jload(p, default=None):
    return C.jload(p, default)


def save_jpeg(img, path, max_side=680, quality=80):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(img, np.ndarray):
        img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    if img.width > max_side or img.height > max_side:
        img = img.copy(); img.thumbnail((max_side, max_side))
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
        red = np.zeros_like(out); red[:, :] = (0, 0, 255)
        out[m] = (out[m] * 0.45 + red[m] * 0.55).astype(np.uint8)
    save_jpeg(out, path)


def cand_overlay(bgr, cands, path):
    out = bgr.copy(); h, w = out.shape[:2]
    for c in cands or []:
        bbox = c.get("bbox")
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [float(v) for v in bbox]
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


def trace_digest(trace):
    conv = []
    for m in trace.get("conversations") or []:
        if isinstance(m, dict):
            val = str(m.get("value") or "")
            conv.append({"from": m.get("from"), "value": val[:5000]})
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
    return conv, evs


def score_band(v):
    if not isinstance(v, (int, float)):
        return "unknown"
    if v < 0.2: return "<0.2"
    if v < 0.4: return "0.2-0.4"
    if v < 0.5: return "0.4-0.5"
    if v < 0.6: return "0.5-0.6"
    if v < 0.75: return "0.6-0.75"
    if v < 0.8: return "0.75-0.8"
    return ">=0.8"


def build_flags(c, feats, eng_map, pim_flags):
    a0, a1, b0, b1 = (c["arms"].get(k, {}) for k in ("A0", "A1", "B0", "B1"))
    def ok(a, dim):
        if not a:
            return None
        if dim == "overall":
            return bool(a.get("overall_correct"))
        return bool(a.get("local_correct"))
    def state(a, dim):
        if not a:
            return None
        if dim == "overall":
            return a.get("state_overall")
        return a.get("state_local")
    fo = c["truth_overall"]; fl = c["truth_local"]
    flags = {}
    # change / gain / regression
    fast_gain = (state(a0, "overall") in ("wrong", "uncertain", "system_failure")
                 and state(a1, "overall") == "correct")
    fast_reg = (state(a0, "overall") == "correct"
                and state(a1, "overall") in ("wrong", "uncertain", "system_failure"))
    deep_gain = bool((state(b0, "overall") in ("wrong", "uncertain", "system_failure") and state(b1, "overall") == "correct")
                     or (state(b0, "local") in ("wrong", "uncertain", "system_failure") and state(b1, "local") == "correct"))
    deep_reg = bool((state(b0, "overall") == "correct" and state(b1, "overall") in ("wrong", "uncertain", "system_failure"))
                    or (state(b0, "local") == "correct" and state(b1, "local") in ("wrong", "uncertain", "system_failure")))
    flags["gain_any"] = fast_gain or deep_gain
    flags["regression_any"] = fast_reg or deep_reg
    flags["fast_gain"] = fast_gain
    flags["fast_regression"] = fast_reg
    flags["deep_gain"] = deep_gain
    flags["deep_regression"] = deep_reg
    flags["changed_any"] = bool(
        a0.get("formal_overall") != a1.get("formal_overall")
        or b0.get("formal_overall") != b1.get("formal_overall")
        or b0.get("formal_local") != b1.get("formal_local")
        or b0.get("raw_overall") != b1.get("raw_overall"))
    # FP / FN / abstain / system failure
    flags["real_fp_any"] = bool(
        (fo == "Real" and (a1.get("formal_overall") == "Fake" or b1.get("formal_overall") == "Fake")))
    flags["real_fp_A1"] = bool(fo == "Real" and a1.get("formal_overall") == "Fake")
    flags["real_fp_B1"] = bool(fo == "Real" and b1.get("formal_overall") == "Fake")
    flags["local_fp_B1"] = bool(fl == "Not tampered" and b1.get("formal_local") == "Tampered")
    flags["fast_fn_A1"] = bool(fo == "Fake" and a1.get("formal_overall") != "Fake")
    flags["local_fn_B1"] = bool(fl == "Tampered" and b1.get("formal_local") != "Tampered")
    flags["fn_any"] = flags["fast_fn_A1"] or flags["local_fn_B1"]
    flags["abstain_any"] = bool(
        a1.get("formal_overall") == "Uncertain" or b1.get("formal_overall") == "Uncertain"
        or b1.get("formal_local") == "Uncertain")
    flags["abstain_A1"] = bool(a1.get("formal_overall") == "Uncertain")
    flags["abstain_B1"] = bool(b1.get("formal_overall") == "Uncertain" or b1.get("formal_local") == "Uncertain")
    flags["system_failure_any"] = bool(
        any(a.get("overall_system_failure") or a.get("validation_failed")
            for a in (a0, a1, b0, b1) if a))
    flags["engineering_validation_failed"] = bool(
        any(a.get("validation_failed") or a.get("evidence_check_failed")
            for a in (a0, a1, b0, b1) if a))
    # subsets
    flags["orig16"] = c["set_group"] == "orig16"
    flags["cross12"] = c["set_group"] == "cross12"
    flags["remaining44"] = c["set_group"] == "orig_remaining44"
    flags["cross_remaining68"] = c["set_group"] == "cross_remaining68"
    flags["cord_observation"] = not c["score_primary"]
    # PIM add/remove
    flags["pim_added_deep"] = pim_flags["deep"]["added"]
    flags["pim_removed_deep"] = pim_flags["deep"]["removed"]
    flags["pim_added_fast"] = pim_flags["fast"]["added"]
    flags["pim_removed_fast"] = pim_flags["fast"]["removed"]
    flags["pim_added_any"] = flags["pim_added_deep"] or flags["pim_added_fast"]
    flags["pim_removed_any"] = flags["pim_removed_deep"] or flags["pim_removed_fast"]
    flags["controller_issue"] = bool(eng_map.get(c["sample_id"]))
    c["flags"] = flags
    c["engineering_issue_ids"] = eng_map.get(c["sample_id"], [])
    # display tags
    tags = []
    for k, label in (
        ("fast_gain", "快判增益"), ("fast_regression", "快判退化"),
        ("deep_gain", "深判增益"), ("deep_regression", "深判退化"),
        ("real_fp_any", "真图误报"), ("local_fp_B1", "局部误报"),
        ("local_fn_B1", "局部漏检"), ("abstain_any", "弃权"),
        ("system_failure_any", "系统/校验失败"),
        ("pim_added_any", "PIM新增"), ("pim_removed_any", "PIM减少"),
        ("remaining44", "remaining44"), ("cross_remaining68", "跨域剩余68"),
        ("engineering_validation_failed", "工程校验"),
    ):
        if flags.get(k):
            tags.append(label)
    c["tags"] = tags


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
    truth_payload = jload(EXP / "manifests/samples_140.json", {})
    truth = {s["sample_id"]: s for s in truth_payload.get("samples", [])}
    feat_payload = jload(EXP / "analysis/case_features.json", {})
    feats = feat_payload.get("arms", {})
    all_entries = C.load_all_arm_records(include_new=True)
    dm = {r["sample_id"]: r for r in jload(DATA_MANIFEST, {}).get("samples", [])}
    # engineering issue map
    eng_map = collections.defaultdict(list)
    eng_csv = EXP / "analysis/engineering_issues.csv"
    if eng_csv.exists():
        with open(eng_csv, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                for tok in str(r.get("sample_ids") or "").split(";"):
                    tok = tok.strip()
                    if not tok:
                        continue
                    sid = tok.split(":")[-1]
                    if sid:
                        eng_map[sid].append(r.get("issue_id"))
    # paired changes / PIM pair mapping
    pim_pair = {}
    for r in csv.DictReader(open(EXP / "analysis/pim_contribution.csv", encoding="utf-8")):
        pim_pair.setdefault(r["sample_id"], {})[r["mode"]] = r.get("pair_category")
    cases = []
    missing_assets = []
    total_assets = 0
    for idx, sid in enumerate(truth, 1):
        s = truth[sid]
        slug = f"{s['set_group']}__{sid}"
        cdir = cases_dir / slug
        cdir.mkdir()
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
            mp = z["map"]; cp = z["conf"] if "conf" in z.files else None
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
        for arm in ("A0", "A1", "B0", "B1"):
            f = feats.get(arm, {}).get(sid)
            if not f:
                arm_data[arm] = {}
                continue
            rec_entry = all_entries.get(arm, {}).get(sid, {})
            rec = rec_entry.get("record", {})
            trace = C.trace_of(rec)
            conv, evs = trace_digest(trace)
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
                "strong": c.get("is_strong_candidate"),
                "gt_hit": c.get("gt_hit_bbox_ge_0.1"),
                "gt_bbox_iou": c.get("gt_bbox_iou"), "gt_mask_iou": c.get("gt_mask_iou"),
                "adopted": c.get("adopted_as_tampered"),
                "cited_in_regions": c.get("cited_in_regions"),
                "referenced_in_text": c.get("referenced_in_text"),
                "outcome_class": c.get("outcome_class"),
                "high_low": c.get("high_response_lower_reliability"),
                "same_region": c.get("two_local_experts_same_region_support"),
                "layer_primary_id": c.get("layer_primary_id"),
            } for c in f.get("candidates", [])]
            arm_data[arm] = {
                "mode": f["mode"],
                "source_kind": f["source_kind"],
                "source_label": f["source_label"],
                "raw_overall": f["raw_overall"], "raw_local": f["raw_local"] if is_deep else None,
                "formal_overall": f["formal_overall"],
                "formal_local": f["formal_local"] if is_deep else None,
                "recorded_overall": f["recorded_overall"],
                "recorded_local": f["recorded_local"] if is_deep else None,
                "state_overall": ("system_failure" if f["overall_system_failure"] else
                                  "uncertain" if f["formal_overall"] == "Uncertain" else
                                  "correct" if f["overall_correct"] else
                                  "wrong" if f["truth_overall"] else "unlabeled"),
                "state_local": ("system_failure" if f["local_system_failure"] else
                                "uncertain" if f["formal_local"] == "Uncertain" else
                                "correct" if f["local_correct"] else
                                "wrong" if f["truth_local"] else "unlabeled"),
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
                "input_tokens": f["input_tokens"],
                "generated_tokens": f["generated_tokens"],
                "visual_tokens": f["visual_tokens"],
                "synthesis_status": f["synthesis_status"],
                "synthesis_input_tokens": f["synthesis_input_tokens"],
                "synthesis_generated_tokens": f["synthesis_generated_tokens"],
                "pim_called": f["pim_called"], "pim_roles": f["pim_roles"],
                "pim_triggers": f["pim_triggers"],
                "pim_event_details": f.get("pim_event_details") or [],
                "pim_roles_text": "+".join(f["pim_roles"]),
                "pim_offline_only": (not f["pim_called"]),
                "pim_offline_hit_gt": f["offline_pim_hit"],
                "pim_offline_top1_hit_gt": f["offline_pim_top1_hit"],
                "pim_offline_strong": f["offline_pim_strong"],
                "pim_offline_max_response": f["offline_pim_max_response"],
                "trufor_called": f["trufor_called"],
                "trufor_offline_only": (not f["trufor_called"]),
                "trufor_called_text": "是" if f["trufor_called"] else "否",
                "pim_called_text": "是" if f["pim_called"] else "否",
                "probe_score": f["probe_score"], "trufor_score": f["trufor_score"],
                "trufor_offline_hit_gt": f["offline_tru_hit"],
                "probe_only_local_claim": bool(
                    is_deep and not any(t in f["executed_order"] for t in ("trufor", "pim"))
                    and f["formal_local"] in ("Tampered", "Not tampered")),
                "layer_primary_id": f["layer_primary_id"] if is_deep else None,
                "layer_primary_label": f["layer_primary_label"] if is_deep else None,
                "layer_primary_definition": f["layer_definition"] if is_deep else None,
                "layer_membership_ids": f["layer_membership_ids"] if is_deep else [],
                "candidates": cands, "relations": [],
                "natural_visual_rejection": f["natural_visual_rejection"],
                "report": f["report"], "reasoning": f["reasoning"],
                "reasoning_excerpt": f["reasoning"][:5000],
                "synthesis": f["synthesis"],
                "evidence_check_status": f["evidence_check_status"],
                "evidence_defects": f["evidence_defects"],
                "evidence_check_failed": bool(f["evidence_check_status"] == "failed"
                                              or f["evidence_defects"]),
                "vv_status": f["vv_status"], "vv_fail_reasons": f["vv_fail_reasons"],
                "validation_failed": bool(f["vv_status"] == "failed"
                                          or f["final_status"].get("verdict_accepted") is False),
                "failure_category": f["final_status"].get("failure_category"),
                "report_check": f["report_check"], "synthesis_check": f["synthesis_check"],
                "objective_categories": f["objective_categories"],
                "attribution_categories": f["attribution_categories"],
                "last_check_checks": last_checks,
                "repeated_action_turns": f["repeated_action_turns"],
                "invalid_action_turns": f["invalid_action_turns"],
                "unavailable_tool_calls": f["unavailable_tool_calls"],
                "failed_tool_calls": f["failed_tool_calls"],
                "conversations": conv, "evidence_summary": evs,
            }
        # assets
        rels_assets = {}
        for fn in ("orig.jpg", "gt_overlay.jpg", "trufor_map.jpg", "trufor_conf.jpg",
                   "pim_map.jpg", "cand_B0.jpg", "cand_B1.jpg"):
            if (cdir / fn).exists():
                rels_assets[fn] = f"assets/cases/{slug}/{fn}"
                total_assets += 1
            elif fn in ("orig.jpg", "trufor_map.jpg"):
                missing_assets.append(f"{slug}/{fn}")
        # layer/strength display
        b0, b1 = arm_data["B0"], arm_data["B1"]
        strength_flags = []
        for arm_name, a in (("B0", b0), ("B1", b1)):
            cands = a.get("candidates") or []
            if cands:
                strength_flags.append("has_candidates")
            else:
                strength_flags.append("no_candidates")
            if any(c["strong"] for c in cands): strength_flags.append("has_strong")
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
        off_pim = feats.get("B1", {}).get(sid, {})
        case = {
            "key": slug, "set_group": s["set_group"], "task_set": s["task_set"],
            "sample_id": sid, "dataset": s["dataset"], "source_id": s.get("source_id"),
            "truth_overall": s["truth_overall"], "truth_local": s["truth_local"],
            "score_primary": bool(s["score_primary"]),
            "base_type": dm.get(sid, {}).get("base_type"), "mask_ratio": s.get("mask_ratio"),
            "resized": s.get("resized"),
            "observed_14197": bool(s.get("observed_14197")),
            "remaining_unobserved": bool(s.get("remaining_unobserved")),
            "trufor_offline_score": tr_score if tr_score is not None else off_pim.get("trufor_score"),
            "trufor_band": score_band(tr_score if tr_score is not None else off_pim.get("trufor_score")),
            "offline_pim_hit_gt": off_pim.get("offline_pim_hit"),
            "offline_pim_top1_hit_gt": off_pim.get("offline_pim_top1_hit"),
            "offline_pim_strong": off_pim.get("offline_pim_strong"),
            "offline_pim_max_response": off_pim.get("offline_pim_max_response"),
            "offline_trufor_hit_gt": off_pim.get("offline_tru_hit"),
            "assets": rels_assets,
            "arms": arm_data,
            "strength_flags": strength_flags,
            "strength_label": ",".join(strength_flags) if strength_flags else "none",
        }
        # PIM paired flags
        pm = pim_pair.get(sid, {})
        pim_flags = {
            "deep": {"added": pm.get("deep") == "old_not_new_called",
                     "removed": pm.get("deep") == "old_called_new_not"},
            "fast": {"added": pm.get("fast") == "old_not_new_called",
                     "removed": pm.get("fast") == "old_called_new_not"},
        }
        build_flags(case, feats, eng_map, pim_flags)
        cases.append(case)
        if idx % 20 == 0:
            print(f"built {idx}/140", flush=True)

    # verify filter/search coverage
    flags = ["gain_any", "regression_any", "real_fp_any", "local_fp_B1", "fn_any",
             "abstain_any", "system_failure_any", "remaining44", "cross_remaining68",
             "orig16", "cross12", "cord_observation", "pim_added_deep",
             "pim_removed_deep", "pim_added_fast", "pim_removed_fast",
             "controller_issue", "changed_any"]
    filter_counts = {k: sum(1 for c in cases if c["flags"].get(k)) for k in flags}
    datasets = sorted({c["dataset"] for c in cases if c["dataset"]})
    bands = sorted({c["trufor_band"] for c in cases})
    strength_options = sorted({x for c in cases for x in c["strength_flags"]})
    # data JS
    data = {
        "schema": "workbench_14198/1",
        "n": len(cases),
        "note": ("离线专家缓存图与离线 PIM/TruFor 读数供审核；若某臂未实际调用专家，"
                 "卡片明确标注模型不可见，不得将离线缓存视为模型输入。"),
        "datasets": datasets, "score_bands": bands,
        "strength_options": strength_options,
        "flags": flags,
        "cases": cases,
    }
    (out / "wb_data.js").write_text(
        "window.WB_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    (out / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    build = {
        "schema": "workbench_14198_build/1",
        "n_cases": len(cases),
        "assets_total": total_assets,
        "missing_asset_refs": missing_assets,
        "by_set_group": dict(collections.Counter(c["set_group"] for c in cases)),
        "by_dataset": dict(collections.Counter(c["dataset"] for c in cases)),
        "filter_counts": filter_counts,
        "datasets": datasets, "score_bands": bands, "strength_options": strength_options,
        "search_check_sample": cases[0]["sample_id"],
        "data_js_bytes": (out / "wb_data.js").stat().st_size,
        "html_bytes": (out / "index.html").stat().st_size,
        "relative_references_only": True,
    }
    (out / "workbench_14198_build.json").write_text(
        json.dumps(build, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zpath = EXP / "review_14198.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(out.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(out).as_posix())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    (EXP / "review_14198.zip.sha256").write_text(f"{sha}  review_14198.zip\n", encoding="utf-8")
    print(json.dumps({
        "ok": True, "n_cases": len(cases), "missing_asset_refs": missing_assets,
        "assets_total": total_assets, "build": build,
        "zip": str(zpath), "zip_bytes": zpath.stat().st_size, "zip_sha256": sha,
    }, ensure_ascii=False, indent=1))


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.198 完整配对回归审核工作台（140图）</title>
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
main{padding:12px 16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(620px,1fr));gap:12px}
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
.armrow{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin-top:6px}
.arm{background:#0b0f14;border:1px solid var(--line);border-radius:6px;padding:7px;font-size:11px}
.arm h3{font-size:11px;margin:0 0 3px;color:#cbd5e1}
.verdict{font-weight:700;color:var(--blue)}.muted{color:var(--muted)}
.bad{color:#fecdd3}.good{color:#a7f3d0}.warn{color:#fde68a}
details{margin-top:4px}summary{cursor:pointer;color:var(--blue);font-size:11px}
pre{white-space:pre-wrap;word-break:break-word;background:#0b0f14;border:1px solid var(--line);padding:6px;border-radius:5px;font-size:11px;max-height:240px;overflow:auto;margin:4px 0}
table{border-collapse:collapse;width:100%;margin:4px 0;font-size:10px}
th,td{border-bottom:1px solid var(--line);padding:2px 4px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500}
.wrap{white-space:pre-wrap;word-break:break-word}.small{font-size:10px}
#modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:99;align-items:center;justify-content:center;flex-direction:column;padding:20px}
#modal img{max-width:96vw;max-height:88vh;object-fit:contain;border:1px solid #555;background:#000}
#modal .cap{color:#ddd;font-size:12px;margin-top:8px;text-align:center}
#modal .close{position:absolute;top:12px;right:18px;font-size:22px;color:#fff;cursor:pointer}
@media(max-width:760px){.armrow{grid-template-columns:1fr}main{grid-template-columns:1fr}}
</style></head><body>
<header><h1>§14.198 原60 + 跨域80 · 四组完整配对回归审核工作台</h1>
<div class="sub" id="sub"></div>
<div class="bar">
 <input id="q" type="search" placeholder="搜索 sample_id / 数据集 / 标签 / 报告 / 证据…">
 <select id="ds"><option value="">数据集：全部</option></select>
 <select id="band"><option value="">TruFor图级分数段：全部</option></select>
 <select id="strength"><option value="">候选强度：全部</option></select>
 <select id="callsA1"><option value="">快判A1专家调用：全部</option><option value="0">0</option><option value="1">1</option><option value="2">2</option><option value="3+">3+</option></select>
 <select id="callsB1"><option value="">深判B1专家调用：全部</option><option value="0">0</option><option value="1">1</option><option value="2">2</option><option value="3+">3+</option></select>
 <select id="layerB1"><option value="">深判B1层：全部</option><option value="1">1 强响应高可靠</option><option value="2">2 强响应低可靠</option><option value="3">3 >=0.8无强候选</option><option value="4">4 0.5-0.8有异常区</option><option value="5">5 低分强局部</option><option value="6">6 分数与局部均弱</option><option value="7">7 TruFor+PIM同区</option><option value="8">8 TruFor+PIM不同区/冲突</option><option value="9">9 未调用TruFor</option></select>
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
const CHIPS=[['all','全部'],['gain_any','增益'],['regression_any','退化'],['changed_any','有变化'],['real_fp_any','真图误报'],['local_fp_B1','局部误报'],['fn_any','漏检'],['abstain_any','弃权'],['system_failure_any','系统/校验失败'],['remaining44','仅remaining44'],['cross_remaining68','跨域剩余68'],['orig16','原16'],['cross12','跨域12'],['cord_observation','CORD观察'],['pim_added_deep','深PIM新增'],['pim_removed_deep','深PIM减少'],['pim_added_fast','快PIM新增'],['pim_removed_fast','快PIM减少'],['controller_issue','控制器工程问题']];
CHIPS.forEach(([k,lab])=>{const b=document.createElement('button');b.textContent=lab;b.dataset.k=k;if(k==='all')b.classList.add('on');
 b.onclick=()=>{active=k;[...fEl.children].forEach(x=>x.classList.toggle('on',x.dataset.k===k));render();};fEl.appendChild(b);});
function fillSelect(id,vals){const el=document.getElementById(id);vals.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;el.appendChild(o);});}
fillSelect('ds',D.datasets); fillSelect('band',D.score_bands);
const strengthLabels={has_candidates:'有候选',no_candidates:'无候选',has_strong:'有强候选',strong_rejected:'强候选被拒',strong_adopted:'强候选被采纳',high_low_adopted:'高响应中低可靠采纳',high_low_correct_adopted:'高响应中低可靠正确采纳',strong_off_gt_adopted:'强候选误采纳',nonstrong_gt_adopted:'非强GT候选采纳'};
const strengthEl=document.getElementById('strength');
D.strength_options.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=strengthLabels[v]||v;strengthEl.appendChild(o);});
function callsMatch(v,sel){if(!sel)return true;if(v==null)return false;if(sel==='3+')return v>=3;return String(v)===sel;}
function match(c){
 if(active!=='all' && !c.flags[active]) return false;
 const ds=document.getElementById('ds').value, band=document.getElementById('band').value,
  st=document.getElementById('strength').value, ca=document.getElementById('callsA1').value,
  cb=document.getElementById('callsB1').value, lb=document.getElementById('layerB1').value;
 if(ds && c.dataset!==ds) return false;
 if(band && c.trufor_band!==band) return false;
 if(st && !(c.strength_flags||[]).includes(st)) return false;
 if(!callsMatch(c.arms.A1&&c.arms.A1.expert_calls,ca)) return false;
 if(!callsMatch(c.arms.B1&&c.arms.B1.expert_calls,cb)) return false;
 if(lb && String((c.arms.B1&&c.arms.B1.layer_primary_id)||'')!==lb) return false;
 const q=(document.getElementById('q').value||'').trim().toLowerCase();
 if(!q) return true;
 return JSON.stringify(c).toLowerCase().includes(q);
}
function openModal(src,cap){document.getElementById('mimg').src=src;document.getElementById('mcap').textContent=cap||'';document.getElementById('modal').style.display='flex';}
function closeModal(){document.getElementById('modal').style.display='none';document.getElementById('mimg').src='';}
document.getElementById('modal').addEventListener('click',e=>{if(e.target.id==='modal')closeModal();});
function tagClass(t){if(/增益|正确|采纳/.test(t)&&!/误|退化|失败/.test(t))return 'good';if(/误报|漏检|退化|失败|拒绝/.test(t))return 'bad';return 'warn';}
function candTable(cands){if(!cands||!cands.length) return '<div class="muted">无已交付候选（该臂未调用/无候选）</div>';
 return `<table><tr><th>ID</th><th>来源</th><th>bbox</th><th>响应</th><th>可靠性</th><th>强</th><th>GT命中</th><th>定位IoU</th><th>采纳/引用</th><th>分类</th></tr>`+
 cands.map(c=>`<tr><td>${esc(c.candidate_id)}</td><td>${esc((c.sources||[]).join('+'))}</td><td>${esc(JSON.stringify(c.bbox))}</td><td>${fmt(c.mean_response)}</td><td>${fmt(c.reliability)}</td><td>${c.strong?'是':'否'}</td><td>${c.gt_hit===true?'是':(c.gt_hit===false?'否':'—')}</td><td>${fmt(c.gt_bbox_iou,2)}/${fmt(c.gt_mask_iou,2)}</td><td>${c.adopted?'采纳':'未采纳'}${c.cited_in_regions?'/引用':''}</td><td>${esc(c.outcome_class||'')}</td></tr>`).join('')+`</table>`;
}
function armBlock(arm,label,c,isFast){
 const r=c.arms[arm]; if(!r||!r.mode) return `<div class="arm"><h3>${label}</h3><div class="muted">未运行/无记录</div></div>`;
 const order=(r.order||[]).join(' → ')||'—';
 const valBad=(r.validation_failed||r.vv_status==='failed'||r.evidence_check_status==='failed')?'bad':'';
 const imgs=[];
 if(!isFast && c.assets[`cand_${arm}.jpg`]) imgs.push(`<figure><img class="zoomable" src="${c.assets[`cand_${arm}.jpg`]}" alt="${label} 已交付候选框" onclick="openModal(this.src,this.alt)"><figcaption>${label} 已交付候选框（仅实际调用交付）</figcaption></figure>`);
 const conv=(r.conversations||[]).map((m,i)=>`<details><summary>${i+1}. ${esc(m.from)}</summary><pre>${esc(m.value)}</pre></details>`).join('');
 const evs=(r.evidence_summary||[]).map(e=>`<details><summary>${esc(e.call_id||'')} · source=${esc(e.source||'')} · metric=${fmt(e.raw_metric)}</summary><pre>${esc(JSON.stringify(e,null,1))}</pre></details>`).join('');
 const cands=r.candidates||[];
 const pimOffline = r.pim_offline_only ? '<span class="offline">PIM未实际调用；离线PIM缓存模型不可见</span>' : '';
 const truOffline = r.trufor_offline_only ? '<span class="offline">TruFor未实际调用；离线TruFor缓存模型不可见</span>' : '';
 return `<div class="arm"><h3>${label}</h3>
 <div>raw：<span class="verdict">${esc(r.raw_overall??'—')}</span>${!isFast?' / '+esc(r.raw_local??'—'):''} · formal有效：<span class="verdict">${esc(r.formal_overall??'—')}</span>${!isFast?' / '+esc(r.formal_local??'—'):''} <span class="${valBad} small">${r.validation_failed?'[校验失败]':''}${r.evidence_check_status?' evc='+esc(r.evidence_check_status):''}${r.vv_status?' vv='+esc(r.vv_status):''}</span></div>
 <div class="muted">实际调用顺序：${esc(order)} · TruFor实际调用=${r.trufor_called_text} · PIM实际调用=${r.pim_called_text}${r.pim_roles_text?' ('+esc(r.pim_roles_text)+')':''} · 耗时 ${fmt(r.elapsed_s,1)}s · calls ${r.expert_calls??'—'} · turns ${r.model_turns??'—'} · retries ${r.format_retries??'—'} · trunc ${r.truncated_calls??'—'} · synth=${esc(r.synthesis_status||'—')}</div>
 ${!isFast?`<div class="muted">层级：${esc(r.layer_primary_id||'—')} ${esc(r.layer_primary_label||'')} ${r.layer_membership_ids&&r.layer_membership_ids.length>1?'(membership '+esc(r.layer_membership_ids.join('|'))+')':''} · TruFor分=${fmt(r.trufor_score)} · PROBE=${fmt(r.probe_score)} · 候选=${cands.length}</div>`:''}
 <div class="small">${truOffline} ${pimOffline}</div>
 ${imgs.join('')}
 ${!isFast?`<details ${arm==='B1'?'open':''}><summary>已交付关键证据 / 候选 / 定位</summary>${candTable(cands)}<pre>${esc(JSON.stringify({relations:r.relations,last_check:r.last_check_checks,pim_events:r.pim_event_details,objective:r.objective_categories},null,1))}</pre></details>`:''}
 <details><summary>报告 / reasoning / synthesis（点击展开）</summary><div class="wrap"><b>report:</b> ${esc(r.report||'')}</div><details><summary>reasoning</summary><pre>${esc(r.reasoning||'')}</pre></details>${!isFast?`<details><summary>independent synthesis</summary><pre>${esc(r.synthesis||'（无）')}</pre></details>`:''}</details>
 <details><summary>关键证据 token 摘要</summary>${evs||'<div class="muted">无</div>'}</details>
 <details><summary>对话</summary>${conv||'<div class="muted">无</div>'}</details>
 <details><summary>校验/缺陷/归因</summary><pre>${esc(JSON.stringify({evidence_defects:r.evidence_defects,report_check:r.report_check,synthesis_check:r.synthesis_check,attribution:r.attribution_categories},null,1))}</pre></details>
 </div>`;
}
function render(){
 const items=D.cases.filter(match);
 document.getElementById('sub').textContent=`显示 ${items.length}/${D.n} 个案例 · 原60(16+44) + 跨域80(12+68) · CORD4观察不计标签 · 离线图仅作审核参考，未调用专家时模型不可见`;
 listEl.innerHTML=items.map(c=>{
  const b0=c.arms.B0||{}, b1=c.arms.B1||{}, a0=c.arms.A0||{}, a1=c.arms.A1||{};
  const tags=(c.tags||[]).map(t=>`<span class="tag ${tagClass(t)}">${esc(t)}</span>`).join('');
  const fig=(key,cap,modalCap)=>{const p=c.assets[key];return p?`<figure><img class="zoomable" loading="lazy" src="${p}" alt="${esc(cap)}" onclick="openModal(this.src,this.dataset.cap)" data-cap="${esc(modalCap||cap)}"><figcaption>${esc(cap)}</figcaption></figure>`:'';};
  const b0pim=b0.pim_called===true, b1pim=b1.pim_called===true, b0tru=b0.trufor_called===true, b1tru=b1.trufor_called===true;
  return `<section class="card" data-key="${esc(c.key)}">
   <h2>${esc(c.sample_id)}</h2>
   <div class="meta">${esc(c.set_group)} · ${esc(c.task_set)} · ${esc(c.dataset||'—')} · GT ${esc(c.truth_overall)} / ${esc(c.truth_local)} · TruFor离线图级分 ${fmt(c.trufor_offline_score)} (${esc(c.trufor_band)}) · 已观察=${!!c.observed_14197} · mask=${fmt(c.mask_ratio)} · resized=${!!c.resized}</div>
   <div class="tags">${tags}</div>
   ${c.engineering_issue_ids&&c.engineering_issue_ids.length?`<div class="small warn">工程问题：${esc(c.engineering_issue_ids.join(', '))}</div>`:''}
   <div class="grid">
     ${fig('orig.jpg','原始输入 (JPEG-q95/标准输入)',`${c.sample_id} · 原始输入`)}
     ${fig('gt_overlay.jpg','离线GT掩码（仅评分）',`${c.sample_id} · GT掩码（仅离线评分）`)}
     ${fig('trufor_map.jpg',`TruFor异常图（离线缓存；B0调用=${b0tru?'是':'否'} B1调用=${b1tru?'是':'否'}）`,`${c.sample_id} · TruFor异常图（离线缓存）`)}
     ${fig('trufor_conf.jpg',`TruFor可靠性图（离线缓存）`,`${c.sample_id} · TruFor可靠性图（离线缓存）`)}
     ${fig('pim_map.jpg',`PIM异常图（离线缓存；B0调用=${b0pim?'是':'否'} B1调用=${b1pim?'是':'否'}）${!b0pim&&!b1pim?' · 模型不可见':''}`,`${c.sample_id} · PIM异常图（离线缓存）`)}
   </div>
   <div class="small muted">离线PIM缓存：hitGT=${!!c.offline_pim_hit_gt} top1Hit=${!!c.offline_pim_top1_hit_gt} strong=${!!c.offline_pim_strong} max=${fmt(c.offline_pim_max_response)}；离线TruFor：hitGT=${!!c.offline_trufor_hit_gt}。未实际调用时该证据不作为模型输入。</div>
   <div class="armrow">${armBlock('B0','B0 baseline-14.196 深判',c,false)}${armBlock('B1','B1 §14.197 深判（新）',c,false)}</div>
   <div class="armrow">${armBlock('A0','A0 baseline-14.196 快判',c,true)}${armBlock('A1','A1 §14.197 快判（新）',c,true)}</div>
  </section>`;
 }).join('') || '<div class="card">没有匹配案例，请调整筛选或搜索。</div>';
}
['q','ds','band','strength','callsA1','callsB1','layerB1'].forEach(id=>document.getElementById(id).addEventListener('input',render));
render();
</script></body></html>
"""

if __name__ == "__main__":
    main()
