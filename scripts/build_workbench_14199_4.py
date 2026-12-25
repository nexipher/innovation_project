#!/usr/bin/env python3
"""§14.199.4 140-case fast review workbench: actual A0/A1/A2/A3 comparison."""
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
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(MAIN / "scripts"))
from eval200_14142_common import mask_data  # noqa: E402

OLD_EXP = ROOT / "sft_data/full_regression_14199_3_20261225"
EXP = ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225"
REVIEW = EXP / "review"
DATA_MANIFEST = MAIN / "sft_data/expert_evidence_calibration_14195_20261224/data_manifest.json"
ARMS = ("A0", "A1", "A2", "A3")
FOCUS_IDS = {
    "70706d647efa67fa45d8", "784c2b3d6420bf6a386a",
    "c1fb228d0fc3038065ef", "d079f9cff5713a4fd680",
    "9160511fbf1d8b879e2e", "f71fdad79074fe38c525",
    "46335ce8308880218dd4", "3c8f31eb3b9336ae10e0",
    "26d2a7d1e34b48afe9fc",
}
NSF_FIX_IDS = {"70706d647efa67fa45d8", "784c2b3d6420bf6a386a"}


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


def compact_final_verdict(fv):
    fv = fv if isinstance(fv, dict) else {}
    out = {k: fv.get(k) for k in (
        "verdict", "verdict_status", "report", "verdict_validation_failed",
        "conclusion", "turn_accounting", "final_status", "evidence_check",
        "model_candidate") if k in fv}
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
            display = val[:2500] + (" …[完整模型可见证据包见下方 evidence_packs]" if len(val) > 2500 else "")
        else:
            display = val[:6000] + (" …[truncated]" if len(val) > 6000 else "")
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
            "correction_from_previous_attempt": "" if not mc.get("attempt") else str(
                mc.get("correction_from_previous_attempt") or "")[:3000],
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


def build_flags(case, row, a2_high_ids):
    f = {}
    f["A3_gain_vs_A2"] = bool(row.get("A3_gain_vs_A2"))
    f["A3_worse_vs_A2"] = bool(row.get("A3_worse_vs_A2"))
    f["A3_gain_vs_A1"] = bool(row.get("A3_gain_vs_A1"))
    f["A3_worse_vs_A1"] = bool(row.get("A3_worse_vs_A1"))
    f["gain_any"] = bool(f["A3_gain_vs_A2"] or f["A3_gain_vs_A1"])
    f["regression_any"] = bool(f["A3_worse_vs_A2"] or f["A3_worse_vs_A1"])
    f["changed_any"] = bool(any(
        row.get(f"{a}_formal_overall") != row.get(f"{b}_formal_overall")
        for a, b in (("A3", "A2"), ("A3", "A1"), ("A3", "A0"))))
    f["new_real_fp_A3"] = bool(row.get("A3_new_fp_vs_A2") or row.get("A3_new_fp_vs_A1"))
    f["real_fp_any"] = bool(row.get("truth_overall") == "Real" and any(
        row.get(f"{a}_formal_overall") == "Fake" for a in ARMS))
    f["fn_any"] = bool(row.get("truth_overall") == "Fake" and
                       row.get("A3_formal_overall") != "Fake")
    f["abstain_any"] = bool(any(row.get(f"{a}_formal_overall") == "Uncertain"
                                for a in ARMS))
    f["system_failure_any"] = bool(any(
        row.get(f"{a}_overall_system_failure") for a in ARMS))
    f["new_system_failure_A3"] = bool(
        row.get("A3_new_sf_vs_A2") or row.get("A3_new_sf_vs_A1"))
    f["engineering_validation_failed"] = bool(any(
        (row.get(f"{a}_failure_reason") or "") not in ("", None)
        and (row.get(f"{a}_failure_category") or "none") != "none"
        or row.get(f"{a}_verdict_accepted") is False
        for a in ARMS))
    f["controller_false_reject_fixed"] = bool(
        row.get("sample_id") in NSF_FIX_IDS
        and row.get("A3_formal_overall") in ("Real", "Fake"))
    f["focus_degraded"] = bool(row.get("sample_id") in FOCUS_IDS)
    f["focus_sample"] = bool(row.get("sample_id") in FOCUS_IDS)
    f["high_trufor_A2_18"] = bool(row.get("sample_id") in a2_high_ids)
    f["pim_called_A3"] = bool("pim" in str(row.get("A3_executed_order") or ""))
    f["pim_added_A3"] = bool(f["pim_called_A3"]
                             and "pim" not in str(row.get("A2_executed_order") or ""))
    f["pim_removed_A3"] = bool("pim" in str(row.get("A2_executed_order") or "")
                               and not f["pim_called_A3"])
    f["orig60"] = row.get("task_set") == "orig60"
    f["cross80"] = row.get("task_set") == "cross80"
    f["cord_observation"] = not bool(row.get("score_primary"))
    case["flags"] = f
    tags = []
    labels = [
        ("A3_gain_vs_A2", "A3改对(vsA2)"), ("A3_worse_vs_A2", "A3改错(vsA2)"),
        ("A3_gain_vs_A1", "A3改对(vsA1)"), ("A3_worse_vs_A1", "A3改错(vsA1)"),
        ("new_real_fp_A3", "A3新增真图误报"), ("real_fp_any", "存在真图误报"),
        ("fn_any", "A3漏检"), ("abstain_any", "弃权"),
        ("system_failure_any", "系统/校验失败"),
        ("new_system_failure_A3", "A3新增系统失败"),
        ("controller_false_reject_fixed", "误拒修复样本"),
        ("engineering_validation_failed", "工程校验失败"),
        ("focus_degraded", "上轮退化/误拒重点"),
        ("high_trufor_A2_18", "A2高TruFor18"),
        ("pim_called_A3", "A3调用PIM"), ("pim_added_A3", "A3新增PIM"),
        ("pim_removed_A3", "A3减少PIM"),
        ("cord_observation", "CORD观察"), ("orig60", "原60"), ("cross80", "跨域80"),
    ]
    for k, lab in labels:
        if f.get(k):
            tags.append(lab)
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
    truth_payload = jload(EXP / "manifests/samples_140.json", {})
    samples = truth_payload.get("samples") or []
    per_image = {r["sample_id"]: r for r in jload(
        EXP / "analysis/per_image.json", [])}
    summary = jload(EXP / "analysis/summary_14199_4.json", {}) or {}
    a2_high_ids = set((summary.get("high_trufor") or {}).get(
        "A2_high_samples_18") or [])
    dm = {r["sample_id"]: r for r in (jload(DATA_MANIFEST, {}).get("samples") or [])}
    cases = []
    missing_assets = []
    total_assets = 0
    for idx, s in enumerate(samples, 1):
        sid = s["sample_id"]
        row = per_image.get(sid)
        if not row:
            raise SystemExit(f"missing per_image row: {sid}")
        slug = f"{s.get('set_group')}__{sid}"
        cdir = cases_dir / slug
        cdir.mkdir(parents=True)
        img = cv2.imread(s["path"], cv2.IMREAD_COLOR)
        if img is None:
            raise SystemExit(f"cannot read {s['path']}")
        # offline cache images (for reference only; arm block says called or not)
        save_jpeg(img, cdir / "orig.jpg")
        mask = s.get("mask_path")
        if mask and Path(mask).exists():
            try:
                md_obj = mask_data(s)
                if md_obj is not None:
                    gt_overlay(img, md_obj[2], cdir / "gt_overlay.jpg")
            except Exception:  # noqa: BLE001
                pass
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
        for arm in ARMS:
            tp = row.get(f"{arm}_trace_path")
            trace = jload(tp, {}) if tp and Path(tp).exists() else {}
            conv, evs, raw_calls, packs = trace_digest(trace)
            fv = trace.get("final_verdict") or {}
            pim_events = pim_events_for(trace)
            order = str(row.get(f"{arm}_executed_order") or "")
            order_list = [x for x in order.split(">") if x]
            vv = fv.get("verdict_validation") or {}
            arm_data[arm] = {
                "mode": "fast",
                "source_label": ("§14.199.4 A3" if arm == "A3"
                                 else f"reused {arm}"),
                "raw_overall": row.get(f"{arm}_raw_overall"),
                "formal_overall": row.get(f"{arm}_formal_overall"),
                "state_overall": row.get(f"{arm}_state"),
                "overall_correct": row.get(f"{arm}_overall_correct"),
                "overall_system_failure": row.get(f"{arm}_overall_system_failure"),
                "order": order_list,
                "expert_calls": row.get(f"{arm}_expert_calls"),
                "model_turns": row.get(f"{arm}_model_turns"),
                "model_call_attempts": row.get(f"{arm}_model_call_attempts"),
                "format_retries": row.get(f"{arm}_format_retries"),
                "truncated_calls": row.get(f"{arm}_truncated_calls"),
                "elapsed_s": row.get(f"{arm}_elapsed_s"),
                "input_tokens": row.get(f"{arm}_input_tokens"),
                "generated_tokens": row.get(f"{arm}_generated_tokens"),
                "synthesis_status": row.get(f"{arm}_synthesis_status"),
                "report": row.get(f"{arm}_report") or "",
                "reasoning": row.get(f"{arm}_reasoning") or "",
                "synthesis": row.get(f"{arm}_synthesis") or "",
                "issue_codes": row.get(f"{arm}_issue_codes") or "",
                "failure_category": row.get(f"{arm}_failure_category"),
                "failure_reason": row.get(f"{arm}_failure_reason"),
                "verdict_accepted": row.get(f"{arm}_verdict_accepted"),
                "pim_called": "pim" in order_list,
                "pim_event_details": pim_events,
                "trufor_called": "trufor" in order_list,
                "trufor_called_text": "是" if "trufor" in order_list else "否",
                "pim_called_text": "是" if "pim" in order_list else "否",
                "vv_status": vv.get("status") if isinstance(vv, dict) else None,
                "vv_failure_reason": (vv.get("failure_reason")
                                      if isinstance(vv, dict) else None),
                "objective_failure_reason": (vv.get("objective_failure_reason")
                                             if isinstance(vv, dict) else None),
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
                rels_assets[fn] = f"assets/cases/{slug}/{fn}"
                total_assets += 1
            elif fn in ("orig.jpg",):
                missing_assets.append(f"{slug}/{fn}")
        case = {
            "key": slug, "set_group": s.get("set_group"),
            "task_set": s.get("task_set"), "sample_id": sid,
            "dataset": s.get("dataset"), "source_id": s.get("source_id"),
            "content_class": dm.get(sid, {}).get("content_class"),
            "base_type": dm.get(sid, {}).get("base_type"),
            "truth_overall": s.get("truth_overall"),
            "truth_local": s.get("truth_local"),
            "score_primary": bool(s.get("score_primary")),
            "mask_ratio": s.get("mask_ratio"), "resized": s.get("resized"),
            "trufor_offline_score": tr_score,
            "assets": rels_assets, "arms": arm_data,
        }
        build_flags(case, row, a2_high_ids)
        cases.append(case)
        if idx % 20 == 0:
            print(f"built {idx}/140", flush=True)
    flags = ["gain_any", "regression_any", "changed_any", "A3_gain_vs_A2",
             "A3_worse_vs_A2", "A3_gain_vs_A1", "A3_worse_vs_A1",
             "new_real_fp_A3", "real_fp_any", "fn_any", "abstain_any",
             "system_failure_any", "new_system_failure_A3",
             "engineering_validation_failed", "controller_false_reject_fixed",
             "focus_degraded", "focus_sample", "high_trufor_A2_18",
             "pim_called_A3", "pim_added_A3", "pim_removed_A3",
             "orig60", "cross80", "cord_observation"]
    filter_counts = {k: sum(1 for c in cases if c["flags"].get(k)) for k in flags}
    datasets = sorted({c["dataset"] for c in cases if c["dataset"]})
    domains = sorted({c["content_class"] for c in cases if c["content_class"]})
    data = {
        "schema": "workbench_14199_4/1", "n": len(cases),
        "note": ("离线专家缓存图仅供审核参考；若某臂未实际调用专家，卡片明确标注 "
                 "TruFor/PIM=否，模型未见离线缓存图。"),
        "datasets": datasets, "domains": domains, "flags": flags, "cases": cases,
    }
    (out / "wb_data.js").write_text(
        "window.WB_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    (out / "index.html").write_text(HTML_TEMPLATE, encoding="utf-8")
    build = {
        "schema": "workbench_14199_4_build/1", "n_cases": len(cases),
        "assets_total": total_assets, "missing_asset_refs": missing_assets,
        "by_set_group": dict(collections.Counter(c["set_group"] for c in cases)),
        "by_dataset": dict(collections.Counter(c["dataset"] for c in cases)),
        "by_domain": dict(collections.Counter(c["content_class"] for c in cases)),
        "filter_counts": filter_counts, "datasets": datasets, "domains": domains,
        "search_check_sample": cases[0]["sample_id"],
        "data_js_bytes": (out / "wb_data.js").stat().st_size,
        "html_bytes": (out / "index.html").stat().st_size,
        "a2_high_trufor_18_n": len(a2_high_ids),
    }
    (out / "workbench_14199_4_build.json").write_text(
        json.dumps(build, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zpath = EXP / "review_14199_4.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(out.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(out).as_posix())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    (EXP / "review_14199_4.zip.sha256").write_text(
        f"{sha}  review_14199_4.zip\n", encoding="utf-8")
    print(json.dumps({
        "ok": True, "n_cases": len(cases),
        "missing_asset_refs": missing_assets, "assets_total": total_assets,
        "build": build, "zip": str(zpath), "zip_bytes": zpath.stat().st_size,
        "zip_sha256": sha}, ensure_ascii=False, indent=1))


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.199.4 快判A3 · 完整140图审核工作台（A0/A1/A2/A3）</title>
<style>
:root{--bg:#0e1116;--card:#171c24;--line:#2b3340;--txt:#e6edf3;--muted:#9aa7b4;--accent:#6ee7b7;--warn:#fbbf24;--bad:#fb7185;--blue:#93c5fd}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:13px/1.5 system-ui,"Segoe UI",sans-serif}
header{padding:12px 18px;border-bottom:1px solid var(--line);background:#11161e;position:sticky;top:0;z-index:3}
h1{font-size:16px;margin:0 0 4px}.sub{color:var(--muted);font-size:11px}
.bar{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:7px}
.bar input[type=search]{background:#0b0f14;border:1px solid var(--line);color:var(--txt);padding:6px 9px;border-radius:6px;min-width:260px}
.bar select{background:#0b0f14;border:1px solid var(--line);color:var(--txt);padding:5px 6px;border-radius:6px;font-size:12px}
.chips{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}
button{background:#1f2937;color:var(--txt);border:1px solid var(--line);padding:4px 8px;border-radius:999px;cursor:pointer;font-size:11px}
button.on{background:#064e3b;border-color:#10b981;color:#d1fae5}
main{padding:12px 16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(760px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:11px}
.card h2{font-size:13px;margin:0 0 3px;word-break:break-all}
.meta{color:var(--muted);font-size:11px;margin-bottom:5px}
.tags{display:flex;gap:4px;flex-wrap:wrap;margin:4px 0 7px}
.tag{font-size:10px;background:#1f2937;border:1px solid var(--line);padding:1px 6px;border-radius:999px}
.tag.good{border-color:#10b981;color:#a7f3d0}.tag.bad{border-color:#fb7185;color:#fecdd3}.tag.warn{border-color:#fbbf24;color:#fde68a}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:5px}
figure{margin:0;background:#0b0f14;border:1px solid var(--line);border-radius:6px;overflow:hidden}
figure img{width:100%;height:118px;object-fit:contain;background:#000;display:block;cursor:zoom-in}
figcaption{padding:2px 4px;font-size:9px;color:var(--muted);line-height:1.25}
.armrow{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin-top:7px}
.arm{background:#0b0f14;border:1px solid var(--line);border-radius:6px;padding:8px;font-size:11px}
.arm h3{font-size:11px;margin:0 0 3px;color:#cbd5e1}
.verdict{font-weight:700;color:var(--blue)}.muted{color:var(--muted)}
.bad{color:#fecdd3}.good{color:#a7f3d0}.warn{color:#fde68a}
details{margin-top:4px}summary{cursor:pointer;color:var(--blue);font-size:11px}
pre{white-space:pre-wrap;word-break:break-word;background:#0b0f14;border:1px solid var(--line);padding:6px;border-radius:5px;font-size:11px;max-height:320px;overflow:auto;margin:4px 0}
table{border-collapse:collapse;width:100%;margin:4px 0;font-size:10px}
th,td{border-bottom:1px solid var(--line);padding:2px 4px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500}
.wrap{white-space:pre-wrap;word-break:break-word}.small{font-size:10px}
#modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:99;align-items:center;justify-content:center;flex-direction:column;padding:20px}
#modal img{max-width:96vw;max-height:88vh;object-fit:contain;border:1px solid #555;background:#000}
#modal .cap{color:#ddd;font-size:12px;margin-top:8px;text-align:center}
#modal .close{position:absolute;top:12px;right:18px;font-size:22px;color:#fff;cursor:pointer}
@media(max-width:1100px){.armrow{grid-template-columns:1fr}main{grid-template-columns:1fr}}
</style></head><body>
<header><h1>§14.199.4 快判证据采纳/PIM 复核 · A3 完整140图审核工作台（A0/A1/A2/A3 对照）</h1>
<div class="sub" id="sub"></div>
<div class="bar">
 <input id="q" type="search" placeholder="搜索 sample_id / 数据集 / 标签 / 报告 / 证据 / 失败原因…">
 <select id="ds"><option value="">数据集：全部</option></select>
 <select id="dom"><option value="">内容领域：全部</option></select>
 <select id="callsA3"><option value="">A3专家调用：全部</option><option value="0">0</option><option value="1">1</option><option value="2">2</option><option value="3+">3+</option></select>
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
const CHIPS=[['all','全部'],['gain_any','A3改对/增益'],['regression_any','A3改错/退化'],['changed_any','有变化'],
 ['A3_gain_vs_A2','A3改对(vsA2)'],['A3_worse_vs_A2','A3改错(vsA2)'],['A3_gain_vs_A1','A3改对(vsA1)'],['A3_worse_vs_A1','A3改错(vsA1)'],
 ['new_real_fp_A3','A3新增真图误报'],['real_fp_any','真图误报'],['fn_any','A3漏检'],['abstain_any','弃权'],
 ['system_failure_any','系统/校验失败'],['new_system_failure_A3','A3新增系统失败'],
 ['engineering_validation_failed','工程校验失败'],['controller_false_reject_fixed','NSF误拒修复样本'],
 ['focus_degraded','上轮8退化+2误拒重点'],['high_trufor_A2_18','A2高TruFor18'],['pim_called_A3','A3调用PIM'],
 ['pim_added_A3','A3新增PIM'],['pim_removed_A3','A3减少PIM'],['orig60','原60'],['cross80','跨域80'],
 ['cord_observation','CORD观察']];
CHIPS.forEach(([k,lab])=>{const b=document.createElement('button');b.textContent=lab;b.dataset.k=k;if(k==='all')b.classList.add('on');
 b.onclick=()=>{active=k;[...fEl.children].forEach(x=>x.classList.toggle('on',x.dataset.k===k));render();};fEl.appendChild(b);});
function fillSelect(id,vals){const el=document.getElementById(id);vals.forEach(v=>{const o=document.createElement('option');o.value=v;o.textContent=v;el.appendChild(o);});}
fillSelect('ds',D.datasets); fillSelect('dom',D.domains||[]);
function callsMatch(v,sel){if(!sel)return true;if(v==null)return false;if(sel==='3+')return v>=3;return String(v)===sel;}
function match(c){
 if(active!=='all' && !c.flags[active]) return false;
 const ds=document.getElementById('ds').value, dom=document.getElementById('dom').value,
  ca=document.getElementById('callsA3').value;
 if(ds && c.dataset!==ds) return false;
 if(dom && c.content_class!==dom) return false;
 if(!callsMatch(c.arms.A3&&c.arms.A3.expert_calls,ca)) return false;
 const q=(document.getElementById('q').value||'').trim().toLowerCase();
 if(!q) return true;
 return JSON.stringify(c).toLowerCase().includes(q);
}
function openModal(src,cap){document.getElementById('mimg').src=src;document.getElementById('mcap').textContent=cap||'';document.getElementById('modal').style.display='flex';}
function closeModal(){document.getElementById('modal').style.display='none';document.getElementById('mimg').src='';}
document.getElementById('modal').addEventListener('click',e=>{if(e.target.id==='modal')closeModal();});
function tagClass(t){if(/改对|修复|正确/.test(t)&&!/误|退化|失败|改错/.test(t))return 'good';if(/误报|漏检|退化|失败|改错/.test(t))return 'bad';return 'warn';}
function armBlock(arm,label,c){
 const r=c.arms[arm]; if(!r) return `<div class="arm"><h3>${label}</h3><div class="muted">未运行/无记录</div></div>`;
 const order=(r.order||[]).join(' → ')||'—';
 const fail=r.failure_reason||r.failure_category||r.objective_failure_reason||r.vv_failure_reason||'—';
 const valBad=(!r.verdict_accepted||r.vv_status==='failed'||r.overall_system_failure)?'bad':'';
 const conv=(r.conversations||[]).map((m,i)=>`<details><summary>${i+1}. ${esc(m.from)}</summary><pre>${esc(m.value)}</pre></details>`).join('');
 const raws=(r.raw_model_calls||[]).map(m=>`<details><summary>turn ${m.turn} attempt ${m.attempt} mode=${esc(m.protocol_mode)} valid=${m.valid} code=${esc(m.format_error_code||'')}</summary><pre>RAW:\n${esc(m.raw_output)}\n\nEFFECTIVE:\n${esc(m.effective_output)}${m.correction_from_previous_attempt?'\n\nCORRECTION:\n'+esc(m.correction_from_previous_attempt):''}</pre></details>`).join('');
 const evs=(r.evidence_summary||[]).map(e=>`<details><summary>${esc(e.call_id||'')} · source=${esc(e.source||'')} · metric=${fmt(e.raw_metric)} · delivered=${esc(e.model_delivered||'')}</summary><pre>${esc(JSON.stringify(e,null,1))}</pre></details>`).join('');
 const packs=(r.model_visible_evidence_packs||[]).map((p,i)=>{
   const cs=(p.candidate_regions||[]).map(x=>`<tr><td>${esc(x.candidate_id)}</td><td>${esc((x.sources||[]).join('+')||'—')}</td><td>${esc(JSON.stringify(x.bbox_normalized_1000))}</td><td>${fmt(x.mean_response)}</td><td>${esc(x.response_band||'—')}</td><td>${fmt(x.reliability)}</td><td>${esc(x.reliability_band||'—')}</td><td>${x.strong_candidate===true?'是':(x.strong_candidate===false?'否':'—')}</td><td>${esc(x.strength_basis||'—')}</td></tr>`).join('');
   const table=cs?`<table><tr><th>ID</th><th>来源</th><th>bbox</th><th>响应</th><th>响应分档</th><th>可靠性</th><th>可靠性分档</th><th>strong</th><th>strength_basis</th></tr>${cs}</table>`:'<div class="muted">该证据包无 candidate_regions</div>';
   return `<details><summary>模型可见证据包 #${i+1} ${esc(p.expert||'')} · ${esc(p.evidence_id||'')}</summary>${table}<details><summary>完整模型可见 JSON</summary><pre>${esc(JSON.stringify(p,null,1))}</pre></details></details>`;
 }).join('');
 const pimEvents=(r.pim_event_details||[]).length?`<details><summary>PIM 实际调用事件 / 疑点</summary><pre>${esc(JSON.stringify(r.pim_event_details,null,1))}</pre></details>`:'';
 return `<div class="arm"><h3>${label}</h3>
 <div>raw：<span class="verdict">${esc(r.raw_overall??'—')}</span> · formal有效：<span class="verdict">${esc(r.formal_overall??'—')}</span> <span class="${valBad} small">${r.verdict_accepted===false?'[验收失败]':''}${r.vv_status?' vv='+esc(r.vv_status):''}</span></div>
 <div class="muted">来源：${esc(r.source_label||'')} · 状态：${esc(r.state_overall||'—')}</div>
 <div class="muted">实际调用顺序：${esc(order)} · TruFor=${esc(r.trufor_called_text)} · PIM=${esc(r.pim_called_text)}</div>
 <div class="muted">耗时 ${fmt(r.elapsed_s,1)}s · calls ${r.expert_calls??'—'} · turns ${r.model_turns??'—'} · retries ${r.format_retries??'—'} · trunc ${r.truncated_calls??'—'} · synth=${esc(r.synthesis_status||'—')} · tokens ${r.input_tokens??'—'}/${r.generated_tokens??'—'}</div>
 <div class="small ${valBad}">失败原因/校验：${esc(fail)} · categories=${esc(r.failure_category||'—')} · issues=${esc(r.issue_codes||'—')}</div>
 ${pimEvents}
 <details><summary>报告 / reasoning（点击展开）</summary><div class="wrap"><b>report:</b> ${esc(r.report||'')}</div><details><summary>reasoning</summary><pre>${esc(r.reasoning||'')}</pre></details></details>
 <details><summary>最终裁决原始对象 / 校验反馈</summary><pre>${esc(JSON.stringify(r.final_verdict||{},null,1).slice(0,30000))}</pre></details>
 <details><summary>模型可见证据包（专家证据 / 候选强度；模型实际收到 JSON）</summary>${packs||'<div class="muted">无</div>'}</details>
 <details><summary>关键证据 token 摘要（含原始候选）</summary>${evs||'<div class="muted">无</div>'}</details>
 <details><summary>模型原始回复 / 格式重试 / 校验反馈</summary>${raws||'<div class="muted">无</div>'}</details>
 <details><summary>对话（含系统提示/校验反馈/模型回复）</summary>${conv||'<div class="muted">无</div>'}</details>
 </div>`;
}
function render(){
 const items=D.cases.filter(match);
 document.getElementById('sub').textContent=`显示 ${items.length}/${D.n} 个案例 · 有效136 + CORD4观察 · 离线图仅作审核参考，未调用专家时模型不可见`;
 listEl.innerHTML=items.map(c=>{
  const tags=(c.tags||[]).map(t=>`<span class="tag ${tagClass(t)}">${esc(t)}</span>`).join('');
  const fig=(key,cap,modalCap)=>{const p=c.assets[key];return p?`<figure><img class="zoomable" loading="lazy" src="${p}" alt="${esc(cap)}" onclick="openModal(this.src,this.dataset.cap)" data-cap="${esc(modalCap||cap)}"><figcaption>${esc(cap)}</figcaption></figure>`:'';};
  const a0=c.arms.A0||{}, a1=c.arms.A1||{}, a2=c.arms.A2||{}, a3=c.arms.A3||{};
  const calls=(x)=>x.trufor_called_text==='是'?'是':'否';
  return `<section class="card" data-key="${esc(c.key)}">
   <h2>${esc(c.sample_id)}</h2>
   <div class="meta">${esc(c.set_group)} · ${esc(c.task_set)} · ${esc(c.dataset||'—')} · 领域 ${esc(c.content_class||'—')} · 底图 ${esc(c.base_type||'—')} · GT ${esc(c.truth_overall)} / ${esc(c.truth_local)} · TruFor离线图级分 ${fmt(c.trufor_offline_score)} · mask=${fmt(c.mask_ratio)} · resized=${!!c.resized}</div>
   <div class="tags">${tags}</div>
   <div class="grid">
     ${fig('orig.jpg','原始输入',`${c.sample_id} · 原始输入`)}
     ${fig('gt_overlay.jpg','离线GT掩码（仅评分）',`${c.sample_id} · GT掩码（仅离线评分）`)}
     ${fig('trufor_map.jpg',`TruFor异常图（离线缓存；A0调用=${calls(a0)} A1调用=${calls(a1)} A2调用=${calls(a2)} A3调用=${calls(a3)}）`,`${c.sample_id} · TruFor异常图（离线缓存）`)}
     ${fig('trufor_conf.jpg','TruFor可靠性图（离线缓存）',`${c.sample_id} · TruFor可靠性图（离线缓存）`)}
     ${fig('pim_map.jpg',`PIM异常图（离线缓存；A0调用=${a0.pim_called_text||'否'} A1调用=${a1.pim_called_text||'否'} A2调用=${a2.pim_called_text||'否'} A3调用=${a3.pim_called_text||'否'}）`,`${c.sample_id} · PIM异常图（离线缓存）`)}
   </div>
   <div class="small muted">离线缓存图仅作审核参考；未实际调用时不是模型输入。PIM 无图级分数/可靠性图。</div>
   <div class="armrow">${armBlock('A0','A0 baseline-14.196 快判',c)}${armBlock('A1','A1 §14.197 快判',c)}</div>
   <div class="armrow">${armBlock('A2','A2 §14.199.2c 集成快判',c)}${armBlock('A3','A3 §14.199.4 快判证据采纳',c)}</div>
  </section>`;
 }).join('') || '<div class="card">没有匹配案例，请调整筛选或搜索。</div>';
}
['q','ds','dom','callsA3'].forEach(id=>document.getElementById(id).addEventListener('input',render));
render();
</script></body></html>
"""


if __name__ == "__main__":
    main()
