#!/usr/bin/env python3
"""§14.199.7 260-case HTML workbench: A1/A3 vs merged B0B2 (B0≡B2)."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
DATA = Path("/root/autodl-tmp/innovation_project/dataset/eval260_standardized")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
REVIEW = EXP / "review"
sys.path.insert(0, str(FIX))
sys.path.insert(0, str(FIX / "scripts"))
from eval200_14142_common import mask_data  # noqa: E402
import analyze_eval260_vs_14199_7 as A  # noqa: E402


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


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
    arr = np.nan_to_num(arr)
    lo, hi = float(np.min(arr)), float(np.max(arr))
    norm = (arr - lo) / (hi - lo) if hi > lo else np.zeros_like(arr)
    u8 = np.clip(norm * 255, 0, 255).astype(np.uint8)
    col = cv2.applyColorMap(u8, cv2.COLORMAP_JET)
    col = cv2.resize(col, (bgr.shape[1], bgr.shape[0]),
                     interpolation=cv2.INTER_LINEAR)
    save_jpeg(col, path)


def gt_overlay(bgr, mask, path):
    out = bgr.copy()
    if mask is not None:
        m = mask.astype(bool)
        red = np.zeros_like(out)
        red[:, :] = (0, 0, 255)
        out[m] = (out[m] * 0.45 + red[m] * 0.55).astype(np.uint8)
    save_jpeg(out, path)


def compact_final_verdict(fv):
    fv = fv if isinstance(fv, dict) else {}
    out = {k: fv.get(k) for k in (
        "verdict", "verdict_status", "local_manipulation", "report",
        "verdict_validation_failed", "conclusion", "turn_accounting",
        "final_status", "evidence_check", "model_candidate",
        "independent_synthesis", "synthesis_check") if k in fv}
    vv = fv.get("verdict_validation")
    if isinstance(vv, dict):
        checks = []
        for c in vv.get("checks") or []:
            if isinstance(c, dict):
                checks.append({k: c.get(k) for k in (
                    "turn", "status", "candidate_verdict", "reason",
                    "trigger_reason", "budget_mode", "extra_final_only") if k in c})
        out["verdict_validation"] = {
            k: vv.get(k) for k in (
                "status", "trigger_reason", "failure_reason", "checks",
                "extra_final_only", "original_verdict", "final_verdict",
                "original_output", "final_output", "objective_failure_reason",
                "turn_accounting") if k in vv}
        out["verdict_validation"]["checks"] = checks
    return out


def trace_digest(trace):
    conv = []
    packs = []
    for m in trace.get("conversations") or []:
        if not isinstance(m, dict):
            continue
        val = str(m.get("value") or "")
        parsed = None
        if val.lstrip().startswith("{"):
            try:
                parsed = json.loads(val)
            except Exception:  # noqa: BLE001
                parsed = None
        if isinstance(parsed, dict) and parsed.get("evidence_id"):
            packs.append(parsed)
            display = val[:2500] + (" …[完整模型可见证据包见下方 evidence_packs]"
                                    if len(val) > 2500 else "")
        else:
            display = val[:5000] + (" …[truncated]" if len(val) > 5000 else "")
        conv.append({"from": m.get("from"), "value": display})
    evs = []
    for t in trace.get("evidence_chain") or []:
        if not isinstance(t, dict):
            continue
        evs.append({
            "call_id": t.get("call_id"), "source": t.get("source"),
            "raw_metric": t.get("raw_metric"), "threshold": t.get("threshold"),
            "strength": t.get("strength"), "support": t.get("support"),
            "model_delivered": t.get("model_delivered"),
            "phenomenon": str(t.get("phenomenon") or "")[:700],
            "reasoning": str(t.get("reasoning") or "")[:700],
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
            "raw_output": "" if valid else raw[:3500],
            "effective_output": "" if (valid and eff == raw) else eff[:3500],
            "repair_type": mc.get("repair_type"),
            "correction_from_previous_attempt": "" if not mc.get("attempt")
            else str(mc.get("correction_from_previous_attempt") or "")[:2500],
        })
    return conv, evs, raw_calls, packs


def pim_events_for(trace):
    events = ((trace.get("metadata") or {}).get("investigation_events") or [])
    out = []
    for e in events:
        if not isinstance(e, dict) or e.get("kind") != "expert_request":
            continue
        if str(e.get("tool")) != "pim":
            continue
        if e.get("request_status", "executed") != "executed":
            continue
        out.append({k: e.get(k) for k in (
            "tool", "trigger", "turn", "phase", "requested_bbox",
            "trigger_reason", "reason") if k in e})
    return out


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
    smap = A.load_sample_map()
    wide = {r["sample_id"]: r for r in jload(EXP / "analysis/per_image_wide.json", [])}
    probes = {}
    trufor_recs = A._load_expert_records("B_trufor")
    pim_recs = A._load_expert_records("C_pim")
    probe_recs = A._load_expert_records("A_probe")
    cases = []
    missing_assets = []
    total_assets = 0
    for idx, sid in enumerate(sorted(smap, key=lambda s: smap[s].get("order") or 0), 1):
        s = smap[sid]
        row = wide.get(sid)
        if not row:
            raise SystemExit(f"missing per_image row: {sid}")
        cdir = cases_dir / sid
        cdir.mkdir(parents=True)
        img = cv2.imread(s["path"], cv2.IMREAD_COLOR)
        if img is None:
            raise SystemExit(f"cannot read {s['path']}")
        save_jpeg(img, cdir / "orig.jpg")
        md = mask_data(s)
        if md is not None:
            gt_overlay(img, md[2], cdir / "gt_overlay.jpg")
        tf = trufor_recs.get(sid) or {}
        tf_obj = tf.get("trufor") or {}
        trp = Path(str(tf_obj.get("map_cache_path") or ""))
        tr_score = tf_obj.get("score")
        if trp.exists():
            z = np.load(trp, allow_pickle=True)
            mp = z["map"]
            cp = z["conf"] if "conf" in z.files else None
            tr_score = float(np.asarray(z["score"]).reshape(-1)[0]) if "score" in z.files else tr_score
            heat(img, mp, cdir / "trufor_map.jpg")
            if cp is not None:
                heat(img, cp, cdir / "trufor_conf.jpg")
        pm = pim_recs.get(sid) or {}
        pm_obj = pm.get("pim") or {}
        pip = Path(str(pm_obj.get("map_cache_path") or ""))
        if pip.exists():
            z = np.load(pip, allow_pickle=True)
            pmap = (z["map_uint8"].astype(np.float32) / 255.0
                    if "map_uint8" in z.files else np.asarray(z["map"], dtype=np.float32))
            heat(img, pmap, cdir / "pim_map.jpg")
        arm_data = {}
        for canon in ("A1", "A3", "B0B2"):
            disp = "B0" if canon == "B0B2" else canon
            p = f"{disp}_"
            tp = row.get(f"{p}trace_path")
            trace = jload(tp, {}) if tp and Path(tp).exists() else {}
            conv, evs, raw_calls, packs = trace_digest(trace)
            fv = trace.get("final_verdict") or {}
            pim_events = pim_events_for(trace)
            order_str = str(row.get(f"{p}executed_order_str") or "")
            order_list = [x for x in order_str.split(">") if x and x != "None"]
            vv = fv.get("verdict_validation") or {}
            arm_data[canon] = {
                "mode": "deep" if canon == "B0B2" else "fast",
                "source_label": {"A1": "A1 §14.197 快判策略（统一工程）",
                                 "A3": "A3 §14.199.4 快判策略",
                                 "B0B2": "B0≡B2 §14.196/§14.199.3 深判策略（统一工程共享）"}[canon],
                "raw_overall": row.get(f"{p}raw_overall"),
                "formal_overall": row.get(f"{p}formal_overall"),
                "recorded_overall": row.get(f"{p}recorded_overall"),
                "raw_local": row.get(f"{p}raw_local"),
                "formal_local": row.get(f"{p}formal_local"),
                "state_overall": row.get(f"{p}overall_state"),
                "state_local": row.get(f"{p}local_state"),
                "overall_correct": (row.get(f"{p}overall_state") == "correct"),
                "verdict_accepted": row.get(f"{p}verdict_accepted"),
                "system_failure": row.get(f"{p}system_failure"),
                "failure_category": row.get(f"{p}failure_category"),
                "failure_reason": row.get(f"{p}failure_reason"),
                "objective_failure_reason": row.get(f"{p}objective_failure_reason"),
                "vv_status": row.get(f"{p}vv_status") or (vv.get("status") if isinstance(vv, dict) else None),
                "vv_failure_reason": (vv.get("failure_reason") if isinstance(vv, dict) else None),
                "order": order_list,
                "expert_calls": row.get(f"{p}expert_calls"),
                "model_turns": row.get(f"{p}model_turns"),
                "model_call_attempts": row.get(f"{p}model_call_attempts"),
                "format_retries": row.get(f"{p}format_retries"),
                "truncated_calls": row.get(f"{p}truncated_calls"),
                "elapsed_s": row.get(f"{p}elapsed_s"),
                "input_tokens": row.get(f"{p}input_tokens"),
                "generated_tokens": row.get(f"{p}generated_tokens"),
                "probe_score": row.get(f"{p}probe_score"),
                "trufor_score": row.get(f"{p}trufor_score"),
                "trufor_called": row.get(f"{p}trufor_called"),
                "pim_called": row.get(f"{p}pim_called"),
                "pim_call_count": row.get(f"{p}pim_call_count"),
                "pim_review_calls": row.get(f"{p}pim_review_calls"),
                "pim_same_region": row.get(f"{p}pim_same_region"),
                "pim_new_candidates_n": row.get(f"{p}pim_new_candidates_n"),
                "pim_negative_evidence": row.get(f"{p}pim_negative_evidence"),
                "strong_candidates_n": row.get(f"{p}strong_candidates_n"),
                "strong_on_gt_n": row.get(f"{p}strong_on_gt_n"),
                "strong_adoption_outcome": row.get(f"{p}strong_adoption_outcome"),
                "high_trufor_08": row.get(f"{p}high_trufor_08"),
                "iou_bbox_valid": row.get(f"{p}iou_bbox_valid"),
                "iou_mask_valid": row.get(f"{p}iou_mask_valid"),
                "loc_hit_valid": row.get(f"{p}loc_hit_valid"),
                "synthesis_status": row.get(f"{p}synthesis_status"),
                "synthesis": row.get(f"{p}synthesis") or "",
                "report": row.get(f"{p}report") or "",
                "reasoning": row.get(f"{p}reasoning") or "",
                "issue_codes": row.get(f"{p}vv_status") or "",
                "bg01_state_notes": row.get(f"{p}bg01_state_notes"),
                "bg01_stale_notes": row.get(f"{p}bg01_stale_notes"),
                "pim_event_details": pim_events,
                "final_verdict": compact_final_verdict(fv),
                "conversations": conv,
                "evidence_summary": evs,
                "model_visible_evidence_packs": packs,
                "raw_model_calls": raw_calls,
            }
        rels_assets = {}
        for fn in ("orig.jpg", "gt_overlay.jpg", "trufor_map.jpg",
                   "trufor_conf.jpg", "pim_map.jpg"):
            if (cdir / fn).exists():
                rels_assets[fn] = f"assets/cases/{sid}/{fn}"
                total_assets += 1
            elif fn == "orig.jpg":
                missing_assets.append(f"{sid}/{fn}")
        # flags / tags
        arms = arm_data
        state = lambda arm, key: row.get(f"{'B0' if arm == 'B0B2' else arm}_{key}")
        def any_arm(pred):
            return any(pred(arms[k], row, k) for k in arms)
        f = {
            "A1_vs_A3_changed": row.get("A1_vs_A3_formal_changed")
            or row.get("A1_vs_A3_state_changed"),
            "A3_fixed_vs_A1": row.get("A1_vs_A3_gain"),
            "A3_broke_vs_A1": row.get("A1_vs_A3_regression"),
            "version_diff_any": len({row.get(f"{p}formal_overall")
                                     for p in ("A1_", "A3_", "B0_")}) > 1,
            "fast_deep_diff": (row.get("A3_formal_overall") != row.get("B0_formal_overall")
                               or row.get("A1_formal_overall") != row.get("B0_formal_overall")),
            "abstain_any": any_arm(lambda a, r, k: a.get("formal_overall") == "Uncertain"),
            "real_fp_any": s.get("truth_overall") == "Real" and any_arm(
                lambda a, r, k: a.get("formal_overall") == "Fake"),
            "system_failure_any": any_arm(lambda a, r, k: not a.get("verdict_accepted")),
            "strong_any": any_arm(lambda a, r, k: _int(a.get("strong_candidates_n")) > 0),
            "strong_not_adopted_any": any_arm(
                lambda a, r, k: a.get("strong_adoption_outcome") in (
                    "rejected", "abstain", "system_failure")
                and _int(a.get("strong_on_gt_n")) > 0),
            "high_trufor_any": any_arm(lambda a, r, k: bool(a.get("high_trufor_08"))),
            "pim_called_any": any_arm(lambda a, r, k: bool(a.get("pim_called"))),
            "pim_review_any": any_arm(lambda a, r, k: _int(a.get("pim_review_calls")) > 0),
            "isolated237": bool(s.get("in_isolated237")),
            "cord10": bool(s.get("in_cord10")),
            "sft_overlap": bool(s.get("sft_split_v2_train_source_overlap")),
            "history_near": bool(s.get("history200_near_duplicate")),
            "truth_real": s.get("truth_overall") == "Real",
            "truth_fake": s.get("truth_overall") == "Fake",
            "truth_observation": s.get("truth_overall") not in ("Real", "Fake"),
            "group_R": s.get("group") == "R", "group_G": s.get("group") == "G",
            "group_T": s.get("group") == "T", "group_E": s.get("group") == "E",
        }
        case = {
            "key": sid, "sample_id": sid, "batch": s.get("batch"),
            "order": s.get("order"), "dataset": s.get("dataset"),
            "group": s.get("group") or "CORD",
            "raw_group": s.get("group"),
            "content_class": s.get("content_class"),
            "content": s.get("content"),
            "truth_overall": s.get("truth_overall") or "观察无标签",
            "truth_local": s.get("truth_local") or "观察无标签",
            "score_primary": bool(s.get("score_primary_bool")),
            "in_isolated237": bool(s.get("in_isolated237")),
            "in_cord10": bool(s.get("in_cord10")),
            "mask_kind": s.get("mask_kind"), "mask_category": s.get("mask_category"),
            "mask_ratio": s.get("mask_ratio"), "resized": s.get("resized"),
            "notes": s.get("notes"), "source_id": s.get("source_id"),
            "generation_method": s.get("generation_method"),
            "edit_method": s.get("edit_method"),
            "trufor_offline_score": tr_score,
            "assets": rels_assets, "arms": arm_data,
            "flags": f,
            "report_metric_row": {
                "A1_formal": row.get("A1_formal_overall"),
                "A3_formal": row.get("A3_formal_overall"),
                "B0_formal": row.get("B0_formal_overall"),
                "B2_formal": row.get("B2_formal_overall"),
                "A1_local": row.get("A1_formal_local"),
                "A3_local": row.get("A3_formal_local"),
                "B0_local": row.get("B0_formal_local"),
                "B2_local": row.get("B2_formal_local"),
            },
        }
        tags = []
        label_map = [
            ("A3_fixed_vs_A1", "A3改对vsA1"), ("A3_broke_vs_A1", "A3改错vsA1"),
            ("version_diff_any", "版本差异"), ("fast_deep_diff", "深浅差异"),
            ("abstain_any", "弃权"), ("real_fp_any", "真图误报"),
            ("system_failure_any", "系统失败"), ("strong_not_adopted_any", "强证据未采纳"),
            ("high_trufor_any", "高TruFor"), ("pim_called_any", "调用PIM"),
            ("pim_review_any", "PIM复核"), ("isolated237", "隔离237"),
            ("cord10", "CORD10"), ("sft_overlap", "SFT同源"), ("history_near", "历史近重复"),
        ]
        for k, lab in label_map:
            if f.get(k):
                tags.append(lab)
        case["tags"] = tags
        cases.append(case)
        if idx % 20 == 0:
            print(f"built {idx}/260", flush=True)
    flags = ["A1_vs_A3_changed", "A3_fixed_vs_A1", "A3_broke_vs_A1",
             "version_diff_any", "fast_deep_diff", "abstain_any", "real_fp_any",
             "system_failure_any", "strong_any", "strong_not_adopted_any",
             "high_trufor_any", "pim_called_any", "pim_review_any",
             "isolated237", "cord10", "sft_overlap", "history_near",
             "truth_real", "truth_fake", "truth_observation",
             "group_R", "group_G", "group_T", "group_E"]
    filter_counts = {k: sum(1 for c in cases if c["flags"].get(k)) for k in flags}
    datasets = sorted({c["dataset"] for c in cases if c["dataset"]})
    domains = sorted({c["content_class"] for c in cases if c["content_class"]})
    groups = ["R", "G", "T", "E", "CORD"]
    data = {
        "schema": "workbench_14199_7/1", "n": len(cases),
        "note": ("离线专家缓存图仅供审核参考；若某臂未实际调用专家，卡片标注 TruFor/PIM=否，"
                 "模型未见离线缓存图。B0 与 B2 统一工程下等价，共享 B0B2 结果；未制造差异。"),
        "datasets": datasets, "domains": domains, "groups": groups,
        "flags": flags, "cases": cases,
    }
    (out / "wb_data.js").write_text(
        "window.WB_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    (out / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    build = {
        "schema": "workbench_14199_7_build/1", "n_cases": len(cases),
        "assets_total": total_assets, "missing_asset_refs": missing_assets,
        "by_dataset": dict(collections.Counter(c["dataset"] for c in cases)),
        "by_group": dict(collections.Counter(c["group"] for c in cases)),
        "by_domain": dict(collections.Counter(c["content_class"] for c in cases)),
        "filter_counts": filter_counts, "datasets": datasets,
        "domains": domains, "groups": groups,
        "data_js_bytes": (out / "wb_data.js").stat().st_size,
        "html_bytes": (out / "index.html").stat().st_size,
    }
    (out / "workbench_14199_7_build.json").write_text(
        json.dumps(build, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zpath = EXP / "review_14199_7.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(out.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(out).as_posix())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    (EXP / "review_14199_7.zip.sha256").write_text(
        f"{sha}  review_14199_7.zip\n", encoding="utf-8")
    print(json.dumps({
        "ok": True, "n_cases": len(cases),
        "missing_asset_refs": missing_assets, "assets_total": total_assets,
        "build": {k: v for k, v in build.items() if k != "by_dataset"},
        "zip": str(zpath), "zip_bytes": zpath.stat().st_size,
        "zip_sha256": sha}, ensure_ascii=False, indent=1))


def _int(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return int(v)
    if isinstance(v, (list, dict)):
        return len(v)
    return 0


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.199.7 eval260 版本选型审核工作台（A1/A3 vs B0≡B2）</title>
<style>
:root{--bg:#0e1116;--card:#171c24;--line:#2b3340;--txt:#e6edf3;--muted:#9aa7b4;--accent:#6ee7b7;--warn:#fbbf24;--bad:#fb7185;--blue:#93c5fd;--purple:#c4b5fd}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:13px/1.45 system-ui,"Segoe UI",sans-serif}
header{padding:10px 16px;border-bottom:1px solid var(--line);background:#11161e;position:sticky;top:0;z-index:3}
h1{font-size:15px;margin:0 0 3px}.sub{color:var(--muted);font-size:11px}
.bar{display:flex;gap:5px;flex-wrap:wrap;align-items:center;margin-top:6px}
.bar input[type=search]{background:#0b0f14;border:1px solid var(--line);color:var(--txt);padding:5px 8px;border-radius:6px;min-width:240px}
.bar select{background:#0b0f14;border:1px solid var(--line);color:var(--txt);padding:4px 5px;border-radius:6px;font-size:11px}
.chips{display:flex;gap:4px;flex-wrap:wrap;margin-top:5px}
button{background:#1f2937;color:var(--txt);border:1px solid var(--line);padding:3px 7px;border-radius:999px;cursor:pointer;font-size:10px}
button.on{background:#064e3b;border-color:#10b981;color:#d1fae5}
main{padding:10px 12px;display:grid;grid-template-columns:repeat(auto-fill,minmax(900px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:9px}
.card h2{font-size:12px;margin:0 0 2px;word-break:break-all}
.meta{color:var(--muted);font-size:10px;margin-bottom:4px}
.tags{display:flex;gap:3px;flex-wrap:wrap;margin:3px 0 5px}
.tag{font-size:9px;background:#1f2937;border:1px solid var(--line);padding:1px 5px;border-radius:999px}
.tag.good{border-color:#10b981;color:#a7f3d0}.tag.bad{border-color:#fb7185;color:#fecdd3}.tag.warn{border-color:#fbbf24;color:#fde68a}
.verdict-strip{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;margin:5px 0}
.vcell{background:#0b0f14;border:1px solid var(--line);border-radius:5px;padding:4px 6px;font-size:10px}
.vcell .lab{color:var(--muted);font-size:9px}.vcell .vv{font-weight:700;color:var(--blue);font-size:12px}
.vcell.good{border-color:#10b981}.vcell.bad{border-color:#fb7185}.vcell.warn{border-color:#fbbf24}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:4px}
figure{margin:0;background:#0b0f14;border:1px solid var(--line);border-radius:5px;overflow:hidden}
figure img{width:100%;height:112px;object-fit:contain;background:#000;display:block;cursor:zoom-in}
figcaption{padding:2px 3px;font-size:8.5px;color:var(--muted);line-height:1.2}
.armrow{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin-top:6px}
.arm{background:#0b0f14;border:1px solid var(--line);border-radius:5px;padding:6px;font-size:10.5px}
.arm.deep{border-color:#7c3aed55}.arm h3{font-size:10.5px;margin:0 0 3px;color:#cbd5e1}
.verdict{font-weight:700;color:var(--blue)}.muted{color:var(--muted)}
.bad{color:#fecdd3}.good{color:#a7f3d0}.warn{color:#fde68a}
details{margin-top:3px}summary{cursor:pointer;color:var(--blue);font-size:10px}
pre{white-space:pre-wrap;word-break:break-word;background:#0b0f14;border:1px solid var(--line);padding:5px;border-radius:4px;font-size:10px;max-height:300px;overflow:auto;margin:3px 0}
table{border-collapse:collapse;width:100%;margin:3px 0;font-size:9.5px}
th,td{border-bottom:1px solid var(--line);padding:2px 3px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500}
.wrap{white-space:pre-wrap;word-break:break-word}.small{font-size:9.5px}
#modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.9);z-index:99;align-items:center;justify-content:center;flex-direction:column;padding:18px}
#modal img{max-width:96vw;max-height:88vh;object-fit:contain;border:1px solid #555;background:#000}
#modal .cap{color:#ddd;font-size:12px;margin-top:8px;text-align:center}
#modal .close{position:absolute;top:12px;right:18px;font-size:22px;color:#fff;cursor:pointer}
@media(max-width:1200px){.armrow{grid-template-columns:1fr}main{grid-template-columns:1fr}}
</style></head><body>
<header><h1>§14.199.7 eval260 正式版本选型审核工作台 · A1 vs A3 快判 / B0≡B2 深判共享</h1>
<div class="sub" id="sub"></div>
<div class="bar">
 <input id="q" type="search" placeholder="搜索 sample_id / 数据集 / 标签 / 报告 / 证据 / 失败原因…">
 <select id="ds"><option value="">数据集：全部</option></select>
 <select id="truth"><option value="">真值：全部</option><option value="Real">Real</option><option value="Fake">Fake</option><option value="观察无标签">观察无标签</option></select>
 <select id="group"><option value="">真值组别：全部</option><option value="R">R 真实未编辑</option><option value="G">G 整体生成</option><option value="T">T 真实底图局部编辑</option><option value="E">E 生成底图再编辑</option><option value="CORD">CORD观察</option></select>
 <select id="dom"><option value="">内容领域：全部</option></select>
 <select id="change"><option value="">改对/改错/差异：全部</option><option value="A3_fixed_vs_A1">A3改对 vs A1</option><option value="A3_broke_vs_A1">A3改错 vs A1</option><option value="version_diff_any">有版本差异</option><option value="fast_deep_diff">快深差异</option><option value="strong_not_adopted_any">强证据未采纳</option><option value="abstain_any">含弃权</option><option value="real_fp_any">含真图误报</option><option value="system_failure_any">含系统失败</option><option value="no_diff">无版本差异</option></select>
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
const CHIPS=[['all','全部'],['A3_fixed_vs_A1','A3改对vsA1'],['A3_broke_vs_A1','A3改错vsA1'],
 ['version_diff_any','版本差异'],['fast_deep_diff','快深差异'],['abstain_any','含弃权'],
 ['real_fp_any','真图误报'],['system_failure_any','系统失败'],['strong_not_adopted_any','强证据未采纳'],
 ['high_trufor_any','高TruFor'],['pim_called_any','调用PIM'],['pim_review_any','PIM复核'],
 ['isolated237','隔离237'],['cord10','CORD10'],['sft_overlap','SFT同源'],['history_near','历史近重复']];
CHIPS.forEach(([k,lab])=>{const b=document.createElement('button');b.textContent=lab;b.dataset.k=k;if(k==='all')b.classList.add('on');
 b.onclick=()=>{active=k;[...fEl.children].forEach(x=>x.classList.toggle('on',x.dataset.k===k));render();};fEl.appendChild(b);});
function fillSelect(id,vals){const el=document.getElementById(id);vals.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;el.appendChild(o);});}
fillSelect('ds',D.datasets); fillSelect('dom',D.domains||[]);
function match(c){
 if(active!=='all' && !c.flags[active]) return false;
 const ds=document.getElementById('ds').value, tv=document.getElementById('truth').value,
  gv=document.getElementById('group').value, dom=document.getElementById('dom').value,
  ch=document.getElementById('change').value;
 if(ds && c.dataset!==ds) return false;
 if(tv && c.truth_overall!==tv) return false;
 if(gv && c.group!==gv) return false;
 if(dom && c.content_class!==dom) return false;
 if(ch==='no_diff' && c.flags.version_diff_any) return false;
 else if(ch && ch!=='no_diff' && !c.flags[ch]) return false;
 const q=(document.getElementById('q').value||'').trim().toLowerCase();
 if(!q) return true;
 return JSON.stringify(c).toLowerCase().includes(q);
}
function openModal(src,cap){document.getElementById('mimg').src=src;document.getElementById('mcap').textContent=cap||'';document.getElementById('modal').style.display='flex';}
function closeModal(){document.getElementById('modal').style.display='none';document.getElementById('mimg').src='';}
document.getElementById('modal').addEventListener('click',e=>{if(e.target.id==='modal')closeModal();});
function tagClass(t){if(/改对|正确/.test(t)&&!/误|失败|改错/.test(t))return 'good';if(/误报|漏检|失败|改错|弃权|未采纳/.test(t))return 'bad';return 'warn';}
function armBlock(canon,label,c){
 const r=(c.arms||{})[canon]; if(!r) return `<div class="arm"><h3>${label}</h3><div class="muted">未运行/无记录</div></div>`;
 const order=(r.order||[]).join(' → ')||'—';
 const fail=r.failure_reason||r.failure_category||r.objective_failure_reason||r.vv_failure_reason||'—';
 const good=r.overall_correct, badCls=good?'good':((!r.verdict_accepted||r.vv_status==='failed'||r.system_failure)?'bad':'warn');
 const conv=(r.conversations||[]).map((m,i)=>`<details><summary>${i+1}. ${esc(m.from)}</summary><pre>${esc(m.value)}</pre></details>`).join('');
 const raws=(r.raw_model_calls||[]).map(m=>`<details><summary>turn ${m.turn} attempt ${m.attempt} mode=${esc(m.protocol_mode)} valid=${m.valid} code=${esc(m.format_error_code||'')}</summary><pre>RAW:\n${esc(m.raw_output)}\n\nEFFECTIVE:\n${esc(m.effective_output)}${m.correction_from_previous_attempt?'\n\nCORRECTION:\n'+esc(m.correction_from_previous_attempt):''}</pre></details>`).join('');
 const evs=(r.evidence_summary||[]).map(e=>`<details><summary>${esc(e.call_id||'')} · source=${esc(e.source||'')} · metric=${fmt(e.raw_metric)} · delivered=${esc(e.model_delivered||'')}</summary><pre>${esc(JSON.stringify(e,null,1))}</pre></details>`).join('');
 const packs=(r.model_visible_evidence_packs||[]).map((p,i)=>{
   const cs=(p.candidate_regions||[]).map(x=>`<tr><td>${esc(x.candidate_id)}</td><td>${esc((x.sources||[]).join('+')||'—')}</td><td>${esc(JSON.stringify(x.bbox_normalized_1000))}</td><td>${fmt(x.mean_response)}</td><td>${esc(x.response_band||'—')}</td><td>${fmt(x.reliability)}</td><td>${esc(x.reliability_band||'—')}</td><td>${x.strong_candidate===true?'是':(x.strong_candidate===false?'否':'—')}</td><td>${esc(x.strength_basis||'—')}</td></tr>`).join('');
   const table=cs?`<table><tr><th>ID</th><th>来源</th><th>bbox</th><th>响应</th><th>响应分档</th><th>可靠性</th><th>可靠性分档</th><th>strong</th><th>strength_basis</th></tr>${cs}</table>`:'<div class="muted">该证据包无 candidate_regions</div>';
   return `<details><summary>模型可见证据包 #${i+1} ${esc(p.expert||'')} · ${esc(p.evidence_id||'')}</summary>${table}<details><summary>完整模型可见 JSON</summary><pre>${esc(JSON.stringify(p,null,1))}</pre></details></details>`;
 }).join('');
 const pimEvents=(r.pim_event_details||[]).length?`<details><summary>PIM 实际调用事件 / 疑点</summary><pre>${esc(JSON.stringify(r.pim_event_details,null,1))}</pre></details>`:'';
 const synthesis=(r.mode==='deep')?`<details open><summary>深判 synthesis（${esc(r.synthesis_status||'—')}）</summary><pre>${esc(r.synthesis||'—')}</pre></details>`:'';
 const localLine=(r.mode==='deep')?`<div class="muted">local：raw=${esc(r.raw_local??'—')} · formal=${esc(r.formal_local??'—')} · state=${esc(r.state_local||'—')} · bbox/mask IoU=${fmt(r.iou_bbox_valid)}/${fmt(r.iou_mask_valid)} · hit=${r.loc_hit_valid?'是':'否'}</div>`:'';
 return `<div class="arm ${r.mode==='deep'?'deep':''}"><h3>${label}</h3>
 <div>raw：<span class="verdict">${esc(r.raw_overall??'—')}</span> · formal有效：<span class="verdict">${esc(r.formal_overall??'—')}</span> <span class="${badCls} small">${good?'✓正确':''}${r.verdict_accepted===false?' [验收失败]':''}${r.vv_status?' vv='+esc(r.vv_status):''}</span></div>
 ${localLine}
 <div class="muted">${esc(r.source_label||'')} · state=${esc(r.state_overall||'—')}</div>
 <div class="muted">调用顺序：${esc(order)} · TruFor=${r.trufor_called?'是':'否'} · PIM=${r.pim_called?'是(共'+(r.pim_call_count??0)+'次)':'否'}${r.pim_review_calls?' · PIM复核='+r.pim_review_calls:''}</div>
 <div class="muted">实测：PROBE=${fmt(r.probe_score)} · TruFor=${fmt(r.trufor_score)} · strong=${r.strong_candidates_n??0}(onGT=${r.strong_on_gt_n??0}) · 采纳=${esc(r.strong_adoption_outcome||'—')}</div>
 <div class="muted">耗时 ${fmt(r.elapsed_s,1)}s · calls ${r.expert_calls??'—'} · turns ${r.model_turns??'—'} · retries ${r.format_retries??'—'} · trunc ${r.truncated_calls??'—'} · synth=${esc(r.synthesis_status||'—')} · tokens ${r.input_tokens??'—'}/${r.generated_tokens??'—'}${r.bg01_stale_notes?' · BG01 stale='+r.bg01_stale_notes:''}</div>
 <div class="small ${badCls}">失败/校验：${esc(fail)} · category=${esc(r.failure_category||'—')}</div>
 ${synthesis}
 ${pimEvents}
 <details><summary>报告 / reasoning（点击展开）</summary><div class="wrap"><b>report:</b> ${esc(r.report||'')}</div><details><summary>reasoning</summary><pre>${esc(r.reasoning||'')}</pre></details></details>
 <details><summary>最终裁决原始对象 / 校验反馈</summary><pre>${esc(JSON.stringify(r.final_verdict||{},null,1).slice(0,30000))}</pre></details>
 <details><summary>模型可见证据包（专家证据 / 候选强度；模型实际收到 JSON）</summary>${packs||'<div class="muted">无</div>'}</details>
 <details><summary>关键证据 token 摘要（含原始候选）</summary>${evs||'<div class="muted">无</div>'}</details>
 <details><summary>模型原始回复 / 格式重试 / 校验反馈</summary>${raws||'<div class="muted">无</div>'}</details>
 <details><summary>对话（含系统提示/校验反馈/模型回复）</summary>${conv||'<div class="muted">无</div>'}</details>
 </div>`;
}
function vcell(label,val,state,accepted){
 const cls=(state==='correct')?'good':(state==='wrong')?'bad':((state==='abstain')?'warn':'');
 return `<div class="vcell ${cls}"><div class="lab">${esc(label)}</div><div class="vv">${esc(val??'—')}</div><div class="${cls}">${esc(state||'')}${accepted===false?' [验收失败]':''}</div></div>`;
}
function render(){
 const items=D.cases.filter(match);
 document.getElementById('sub').textContent=`显示 ${items.length}/${D.n} 个案例 · 正式250 + CORD10观察 · 四组名义：A1 / A3 / B0 / B2（统一工程下 B0≡B2 共享）· 离线图仅作审核参考`;
 listEl.innerHTML=items.map(c=>{
  const tags=(c.tags||[]).map(t=>`<span class="tag ${tagClass(t)}">${esc(t)}</span>`).join('');
  const fig=(key,cap,modalCap)=>{const p=c.assets[key];return p?`<figure><img class="zoomable" loading="lazy" src="${p}" alt="${esc(cap)}" onclick="openModal(this.src,this.dataset.cap)" data-cap="${esc(modalCap||cap)}"><figcaption>${esc(cap)}</figcaption></figure>`:'';};
  const a1=c.arms.A1||{}, a3=c.arms.A3||{}, bd=c.arms.B0B2||{};
  const st=(o)=>o.state_overall; const acc=(o)=>o.verdict_accepted;
  const rm=c.report_metric_row||{};
  const vstrip=[vcell('A1 快判',rm.A1_formal,a1.state_overall,a1.verdict_accepted),
    vcell('A3 快判',rm.A3_formal,a3.state_overall,a3.verdict_accepted),
    vcell('B0 深判(共享)',rm.B0_formal,bd.state_overall,bd.verdict_accepted),
    vcell('B2 深判(共享)',rm.B2_formal,bd.state_overall,bd.verdict_accepted)].join('');
  return `<section class="card" data-key="${esc(c.key)}">
   <h2>${esc(c.sample_id)}</h2>
   <div class="meta">#${c.order} · batch ${c.batch} · ${esc(c.dataset||'—')} · 组别 ${esc(c.group)} · 领域 ${esc(c.content_class||'—')} · 真值 ${esc(c.truth_overall)} / ${esc(c.truth_local)} · 隔离237=${c.in_isolated237?'是':'否'} · CORD10=${c.in_cord10?'是':'否'} · mask=${esc(c.mask_kind||'—')} (${esc(c.mask_category||'—')}) · gen=${esc(c.generation_method||'—')} · edit=${esc(c.edit_method||'—')}</div>
   <div class="tags">${tags}</div>
   <div class="verdict-strip">${vstrip}</div>
   <div class="grid">
     ${fig('orig.jpg','原始输入（标准化图）',`${c.sample_id} · 原始输入`)}
     ${fig('gt_overlay.jpg','离线GT掩码（仅评分）',`${c.sample_id} · GT掩码（仅离线评分）`)}
     ${fig('trufor_map.jpg',`TruFor异常图（离线缓存；A1调用=${a1.trufor_called?'是':'否'} A3调用=${a3.trufor_called?'是':'否'} B0/B2调用=${bd.trufor_called?'是':'否'}）`,`${c.sample_id} · TruFor异常图（离线缓存）`)}
     ${fig('trufor_conf.jpg','TruFor可靠性图（离线缓存）',`${c.sample_id} · TruFor可靠性图（离线缓存）`)}
     ${fig('pim_map.jpg',`PIM异常图（离线缓存；A1调用=${a1.pim_called?'是':'否'} A3调用=${a3.pim_called?'是':'否'} B0/B2调用=${bd.pim_called?'是':'否'}）`,`${c.sample_id} · PIM异常图（离线缓存）`)}
   </div>
   <div class="small muted">离线缓存图仅作审核参考；未实际调用时不是模型输入。PIM 无图级分数/可靠性图；B0 与 B2 统一工程下完全等价，共享 B0B2 深判结果。</div>
   <div class="armrow">${armBlock('A1','A1 §14.197 快判（统一工程表面）',c)}${armBlock('A3','A3 §14.199.4 快判',c)}${armBlock('B0B2','B0 ≡ B2 深判共享（统一工程）',c)}</div>
  </section>`;
 }).join('') || '<div class="card">没有匹配案例，请调整筛选或搜索。</div>';
}
['q','ds','truth','group','dom','change'].forEach(id=>document.getElementById(id).addEventListener('input',render));
render();
</script></body></html>
"""


if __name__ == "__main__":
    main()
