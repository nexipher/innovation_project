#!/usr/bin/env python3
"""§14.197 compact offline review workbench (relative paths, no CDN)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import expert_evidence_14195_common as M  # noqa: E402
from eval200_14142_common import mask_data, regions_iou  # noqa: E402

BASE = ROOT / "sft_data/trufor_evidence_adoption_14197_20261224"
REVIEW = BASE / "review"
ASSETS = REVIEW / "assets"
CASES = ASSETS / "cases"
BASE60_CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache")


def jload(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def load_records(d):
    d = Path(d)
    paths = []
    for name in ("records.json", "records.jsonl"):
        p = d / name
        if p.exists():
            paths.append(p); break
    if not paths:
        paths = sorted(d.rglob("records.json"))
    out = {}
    for p in paths:
        if p.suffix == ".jsonl":
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        else:
            x = jload(p, []); rows = x if isinstance(x, list) else x.get("records", [])
        for r in rows:
            if r.get("sample_id"): out[r["sample_id"]] = r
    return out


def trace_of(rec):
    tp = (rec or {}).get("trace_path")
    if not tp:
        return {}
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return jload(p, {}) or {}


def save_jpeg(img, path, max_side=720, quality=84):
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


def cand_overlay(bgr, candidates, path):
    out = bgr.copy(); h, w = out.shape[:2]
    for c in candidates or []:
        bbox = c.get("bbox_normalized_1000") or c.get("bbox")
        if not (isinstance(bbox, list) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [float(v) for v in bbox]
        p0 = (max(0, int(x0 / 1000 * w)), max(0, int(y0 / 1000 * h)))
        p1 = (min(w - 1, int(x1 / 1000 * w)), min(h - 1, int(y1 / 1000 * h)))
        src = "+".join(str(x) for x in (c.get("expert_sources") or c.get("sources") or []))
        col = (255, 0, 255) if "pim" in src.lower() and "trufor" not in src.lower() else (255, 255, 0)
        cv2.rectangle(out, p0, p1, col, 2)
        label = f"{c.get('candidate_id', '?')} {src} m={c.get('trufor_region_response', c.get('mean_response', 0)):.2f}" if isinstance(c.get('trufor_region_response', c.get('mean_response')), (int, float)) else f"{c.get('candidate_id', '?')} {src}"
        cv2.putText(out, label, (p0[0] + 2, max(12, p0[1] - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, 1, cv2.LINE_AA)
    save_jpeg(out, path)


def collect_candidates(trace, mask=None):
    out = []
    audit = ((trace.get("metadata") or {}).get("candidate_adoption_audit") or {})
    cands = audit.get("candidates") if isinstance(audit, dict) else None
    if cands:
        for c in cands:
            if not isinstance(c, dict):
                continue
            bbox = c.get("bbox_normalized_1000")
            hit = None; bi = None; mi = None
            if mask is not None and bbox:
                ir = regions_iou([{"bbox": bbox}], mask)
                hit = bool(ir.get("hit")); bi = ir.get("iou_bbox"); mi = ir.get("iou_mask")
            out.append({
                "candidate_id": c.get("candidate_id"),
                "sources": c.get("expert_sources") or [],
                "bbox": bbox,
                "mean_response": c.get("trufor_region_response"),
                "pim_response": c.get("pim_region_response"),
                "reliability": c.get("trufor_region_reliability"),
                "strong": bool(c.get("is_strong_candidate")),
                "strength_basis": c.get("strength_basis"),
                "adopted": bool(c.get("adopted_as_tampered")),
                "cited_in_regions": bool(c.get("cited_in_final_suspicious_regions")),
                "referenced_in_text": bool(c.get("referenced_in_final_text")),
                "outcome_class": c.get("outcome_class"),
                "gt_hit_bbox_0.1": hit, "gt_bbox_iou": bi, "gt_mask_iou": mi,
                "same_region_support": bool(c.get("two_local_experts_same_region_support")),
            })
    return out


def collect_relations(trace):
    rels = []
    seen = set()
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        for r in tok.get("candidate_spatial_relations") or []:
            if not isinstance(r, dict):
                continue
            key = json.dumps({k: r.get(k) for k in (
                "trufor_candidate_id", "pim_candidate_id", "spatial_relation",
                "containment", "mask_iou")}, sort_keys=True, ensure_ascii=False)
            if key in seen:
                continue
            seen.add(key)
            rels.append({k: r.get(k) for k in (
                "relation_id", "trufor_candidate_id", "pim_candidate_id",
                "spatial_relation", "containment", "mask_iou",
                "trufor_covered_by_pim", "pim_covered_by_trufor",
                "merged_by_existing_rule", "mask_basis") if k in r})
    return rels


def interp_flags(text):
    t = str(text or "")
    return {
        "mentions_nonstrong": bool(re.search(r"未达强|非强|strong_candidate|0\.75|0\.60", t)),
        "visual_rejection": bool(re.search(r"画面自然|看起来自然|视觉.{0,6}自然|无明显.{0,6}(?:痕迹|接缝)|未见明显|纹理自然|光照自然|符合.{0,6}逻辑", t)),
        "mentions_pim": bool(re.search(r"\bPIM\b|pim", t, re.I)),
        "mentions_uncertain": "Uncertain" in t or "不确定" in t,
    }


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", type=Path, default=REVIEW); args = ap.parse_args()
    review = args.out; assets = review / "assets"; cases_dir = assets / "cases"
    if review.exists():
        shutil.rmtree(review)
    cases_dir.mkdir(parents=True)
    summary = jload(BASE / "analysis/summary.json", {}) or {}
    frozen = jload(BASE / "frozen_manifest.json", {})
    evalids = {x["sample_id"] for x in jload(ROOT / "sft_data/eval30_standardized_14173_20261222/manifests/truth_30.json", [])}
    arms = {
        "orig16": {"B0": load_records(BASE / "deep/B0"), "B1": load_records(BASE / "deep/B1"),
                   "A0": load_records(BASE / "fast/A0"), "A1": load_records(BASE / "fast/A1")},
        "cross12": {"B0": load_records(BASE / "cross_domain_cases/B0"),
                    "B1": load_records(BASE / "cross_domain_cases/B1"),
                    "A0": load_records(BASE / "cross_domain_cases/fast_A0"),
                    "A1": load_records(BASE / "cross_domain_cases/fast_A1")},
    }
    sample_meta = {}
    for s in frozen.get("original16", {}).get("samples", []):
        sample_meta[("orig16", s["sample_id"])] = {
            **s, "truth_overall": s.get("label"), "truth_local": s.get("local_manipulation"),
            "cache": str(BASE60_CACHE)}
    truth_cross = frozen.get("cross12_truth", {})
    cross_paths = {x["sample_id"]: x for x in frozen.get("cross12", [])}
    for sid, t in truth_cross.items():
        mp = cross_paths[sid]
        ds = "eval30_standardized_14173_20261222" if sid in evalids else "pilot50_cross_domain_14171_20261222"
        sample_meta[("cross12", sid)] = {
            **mp, "dataset": t.get("dataset"), "group": t.get("group"),
            "truth_overall": t.get("label"), "truth_local": t.get("local"),
            "reason": mp.get("reason"),
            "cache": str(ROOT / "sft_data" / ds / "cache")}
    cases = []
    missing = 0
    for set_name in ("orig16", "cross12"):
        sids = [s["sample_id"] for s in frozen["original16"]["samples"]] if set_name == "orig16" else list(truth_cross)
        for idx, sid in enumerate(sids, 1):
            meta = sample_meta[(set_name, sid)]
            slug = f"{set_name}__{sid}"
            cdir = cases_dir / slug; cdir.mkdir()
            img = cv2.imread(meta["path"], cv2.IMREAD_COLOR)
            md = mask_data(meta) if meta.get("mask_path") else None
            mask = md[2] if md else None
            save_jpeg(img, cdir / "orig.jpg")
            if mask is not None:
                gt_overlay(img, mask, cdir / "gt_overlay.jpg")
            # maps from cache
            tk, pk = M.cache_keys_for_image(img)
            trp = Path(meta["cache"]) / "trufor_raw" / tk / "result.npz"
            pip = Path(meta["cache"]) / "pim_raw" / pk / "map.npz"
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
                pm = z["map_uint8"].astype(np.float32) / 255.0 if "map_uint8" in z.files else np.asarray(z["map"], dtype=np.float32)
                heat(img, pm, cdir / "pim_map.jpg")
            arm_data = {}
            for arm in ("B0", "B1", "A0", "A1"):
                rec = arms[set_name].get(arm, {}).get(sid, {})
                trace = trace_of(rec)
                ad = (trace.get("metadata") or {})
                c_meta = ad.get("candidate_adoption_audit") or {}
                csum = rec.get("candidate_adoption_audit_summary") or {}
                cands = collect_candidates(trace, md)
                if arm in ("B0", "B1") and cands:
                    cand_overlay(img, cands, cdir / f"cand_{arm}.jpg")
                called = rec.get("executed_order") or []
                pim_called = bool(rec.get("pim_called") or "pim" in called)
                if arm in ("B0", "B1"):
                    report = rec.get("report") or ""; reasoning = rec.get("reasoning") or ""
                    synthesis = rec.get("synthesis") or ""
                    rec_out = {
                        "verdict": rec.get("verdict"), "local": rec.get("local_manipulation"),
                        "verdict_status": rec.get("verdict_status"),
                        "suspicious_regions": rec.get("suspicious_regions") or [],
                        "report": report, "reasoning_excerpt": reasoning[:4000],
                        "synthesis": synthesis, "synthesis_status": rec.get("synthesis_status"),
                        "order": called, "first_tool": rec.get("first_tool"),
                        "pim_called": pim_called, "trufor_score": rec.get("trufor_score"),
                        "probe_score": rec.get("probe_score"),
                        "candidates": cands, "relations": collect_relations(trace),
                        "pim_offline_only": (not pim_called),
                        "pim_token_present": bool(any((t.get("call_id") == "pim" or t.get("source") == "pim_expert")
                                                      for t in (trace.get("evidence_chain") or []))),
                        "flags": interp_flags(report + " " + reasoning),
                        "last_check_checks": [{"kind": c.get("kind"), "after_check": c.get("after_check"),
                                               "issues": c.get("issues")} for c in (rec.get("last_check_checks") or [])],
                        "elapsed_s": rec.get("elapsed_s"), "expert_calls": rec.get("expert_calls"),
                        "model_turns": rec.get("model_turns"), "format_retries": rec.get("format_retries"),
                        "input_tokens": rec.get("input_tokens"), "generated_tokens": rec.get("generated_tokens"),
                        "trace_file": rec.get("trace_path"),
                        "cand_summary": csum,
                    }
                    if pim_called and not any((t.get("call_id") == "pim" or t.get("source") == "pim_expert")
                                              for t in (trace.get("evidence_chain") or [])):
                        rec_out["pim_offline_only"] = True
                else:
                    rec_out = {
                        "verdict": rec.get("verdict"), "report": rec.get("report") or "",
                        "order": called, "first_tool": rec.get("first_tool"),
                        "pim_called": pim_called, "trufor_score": rec.get("trufor_score"),
                        "probe_score": rec.get("probe_score"),
                        "elapsed_s": rec.get("elapsed_s"), "format_retries": rec.get("format_retries"),
                        "expert_calls": rec.get("expert_calls"), "model_turns": rec.get("model_turns"),
                        "input_tokens": rec.get("input_tokens"), "generated_tokens": rec.get("generated_tokens"),
                        "flags": interp_flags(rec.get("report") or ""),
                    }
                arm_data[arm] = rec_out
            # change tags and summary
            b0, b1 = arm_data["B0"], arm_data["B1"]
            def correct(arm, overall=True, local=True):
                r = arm_data[arm]
                ok_o = (r.get("verdict") == meta.get("truth_overall"))
                ok_l = (r.get("local") == meta.get("truth_local"))
                return ok_o and (ok_l if local else True)
            tags = []
            if correct("B1") and not correct("B0"):
                tags.append("added_correct")
            if correct("B0") and not correct("B1"):
                tags.append("added_error")
            if meta.get("truth_local") == "Tampered" and b1.get("local") != "Tampered":
                tags.append("local_miss")
            if meta.get("truth_local") != "Tampered" and b1.get("local") == "Tampered":
                tags.append("local_fp")
            if b1.get("local") == "Uncertain":
                tags.append("local_abstain")
            if any(c.get("strong") and c.get("gt_hit_bbox_0.1") and not c.get("adopted")
                   for c in (b1.get("candidates") or [])):
                tags.append("strong_rejected")
            if any((isinstance(c.get("mean_response"), (int, float)) and c["mean_response"] >= 0.75
                    and (not isinstance(c.get("reliability"), (int, float)) or c["reliability"] < 0.60)
                    and c.get("adopted") and c.get("gt_hit_bbox_0.1"))
                   for c in (b1.get("candidates") or [])):
                tags.append("medium_low_reliability_correct_adopted")
            if b1.get("pim_called") and not b0.get("pim_called"):
                tags.append("added_pim_call")
            if b0.get("pim_called") and not b1.get("pim_called"):
                tags.append("reduced_pim_call")
            fast_diff = False
            if arm_data.get("A0") and arm_data.get("A1"):
                if arm_data["A0"].get("verdict") != arm_data["A1"].get("verdict"):
                    fast_diff = True
                if arm_data["A0"].get("verdict") != b0.get("verdict") or arm_data["A1"].get("verdict") != b1.get("verdict"):
                    fast_diff = True
            if fast_diff:
                tags.append("fast_deep_diff")
            # verify assets
            rels_assets = {}
            for fn in ("orig.jpg", "gt_overlay.jpg", "trufor_map.jpg", "trufor_conf.jpg", "pim_map.jpg",
                       "cand_B0.jpg", "cand_B1.jpg"):
                if (cdir / fn).exists():
                    rels_assets[fn] = f"assets/cases/{slug}/{fn}"
                else:
                    if fn in ("orig.jpg", "trufor_map.jpg"):
                        missing += 1
            cases.append({
                "key": slug, "set": set_name, "sample_id": sid,
                "dataset": meta.get("dataset"), "group": meta.get("group"),
                "truth_overall": meta.get("truth_overall"), "truth_local": meta.get("truth_local"),
                "mask_ratio": meta.get("mask_ratio"), "resized": meta.get("resized"),
                "reason": meta.get("reason"),
                "trufor_offline_score": tr_score,
                "assets": rels_assets,
                "arms": arm_data,
                "tags": sorted(set(tags)),
                "changed": b0.get("verdict") != b1.get("verdict") or b0.get("local") != b1.get("local")
                           or arm_data.get("A0", {}).get("verdict") != arm_data.get("A1", {}).get("verdict"),
            })
    # data JS
    data = {"schema": "workbench_14197/1", "n": len(cases), "cases": cases,
            "filters": [
                ["all", "全部"], ["added_correct", "新增正确"], ["added_error", "新增错误"],
                ["local_miss", "局部漏检"], ["local_fp", "局部误报"], ["local_abstain", "局部弃权"],
                ["strong_rejected", "强证据被否决"], ["medium_low_reliability_correct_adopted", "中低可靠正确采纳"],
                ["added_pim_call", "新增PIM调用"], ["reduced_pim_call", "减少PIM调用"],
                ["fast_deep_diff", "快判/深判差异"], ["changed", "有变化"]],
            "note": "PIM/TruFor 离线缓存图仅用于复核；若某臂未实际调用该专家，卡片明确标注“离线参考，模型本轮不可见”。"}
    (review / "wb_data.js").write_text("window.WB_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    html = HTML_TEMPLATE
    (review / "index.html").write_text(html, encoding="utf-8")
    build = {"n_cases": len(cases), "missing_asset_refs": missing,
             "by_set": {"orig16": sum(1 for c in cases if c["set"] == "orig16"),
                        "cross12": sum(1 for c in cases if c["set"] == "cross12")}}
    (review / "workbench_14197_build.json").write_text(json.dumps(build, ensure_ascii=False, indent=2) + "\n")
    zpath = BASE / "review_14197.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(review.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(review).as_posix())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    (BASE / "review_14197.zip.sha256").write_text(f"{sha}  review_14197.zip\n")
    print(json.dumps({**build, "zip": str(zpath), "zip_sha256": sha, "zip_bytes": zpath.stat().st_size}, ensure_ascii=False))


HTML_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.197 TruFor evidence adoption workbench</title>
<style>
:root{--bg:#0e1116;--card:#171c24;--line:#2b3340;--txt:#e6edf3;--muted:#9aa7b4;--accent:#6ee7b7;--warn:#fbbf24;--bad:#fb7185}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:14px/1.55 system-ui,"Segoe UI",sans-serif}
header{padding:18px 24px;border-bottom:1px solid var(--line);background:#11161e;position:sticky;top:0;z-index:2}
h1{font-size:18px;margin:0 0 6px} .sub{color:var(--muted);font-size:12px}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:10px}
input[type=search]{background:#0b0f14;border:1px solid var(--line);color:var(--txt);padding:8px 10px;border-radius:6px;min-width:260px}
button{background:#1f2937;color:var(--txt);border:1px solid var(--line);padding:6px 10px;border-radius:999px;cursor:pointer;font-size:12px}
button.on{background:#064e3b;border-color:#10b981;color:#d1fae5}
main{padding:18px 24px;display:grid;gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}
.card h2{font-size:15px;margin:0 0 4px;word-break:break-all}
.meta{color:var(--muted);font-size:12px;margin-bottom:8px}
.tags{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 12px}
.tag{font-size:11px;background:#1f2937;border:1px solid var(--line);padding:2px 7px;border-radius:999px}
.tag.good{border-color:#10b981;color:#a7f3d0}.tag.bad{border-color:#fb7185;color:#fecdd3}.tag.warn{border-color:#fbbf24;color:#fde68a}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px}
figure{margin:0;background:#0b0f14;border:1px solid var(--line);border-radius:8px;overflow:hidden}
figure img{width:100%;height:170px;object-fit:contain;background:#000;display:block}
figcaption{padding:5px 7px;font-size:11px;color:var(--muted)}
.offline{color:#fbbf24;font-weight:600}
table{border-collapse:collapse;width:100%;margin:8px 0;font-size:12px}
th,td{border-bottom:1px solid var(--line);padding:5px 6px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:500}
details{margin-top:8px}summary{cursor:pointer;color:#93c5fd}
pre{white-space:pre-wrap;word-break:break-word;background:#0b0f14;border:1px solid var(--line);padding:8px;border-radius:6px;font-size:12px;max-height:360px;overflow:auto}
.armrow{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:8px}
.arm{background:#0b0f14;border:1px solid var(--line);border-radius:8px;padding:10px}
.arm h3{font-size:13px;margin:0 0 4px}
.verdict{font-weight:700;color:#93c5fd}.muted{color:var(--muted)}.wrap{white-space:pre-wrap;word-break:break-word}
@media(max-width:800px){.armrow{grid-template-columns:1fr}}
</style></head><body>
<header><h1>§14.197 TruFor 证据语义与采纳方式 · 审核工作台</h1>
<div class="sub" id="sub"></div>
<div class="bar"><input id="q" type="search" placeholder="搜索 sample_id / 数据集 / 标签 / 报告文本…"><span id="filters"></span></div>
</header><main id="list"></main>
<script src="wb_data.js"></script><script>
const D=window.WB_DATA; const fmt=(v,d=3)=>typeof v==='number'?v.toFixed(d):(v==null?'—':String(v));
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let active='all';
const listEl=document.getElementById('list'), qEl=document.getElementById('q'), fEl=document.getElementById('filters');
document.getElementById('sub').textContent=`${D.n} 个案例 · 原16图 + 跨域12例 · 模型未调用专家的缓存图明确标为离线参考（模型本轮不可见）`;
function match(c){
 if(active!=='all'){ if(active==='changed'){ if(!c.changed) return false; } else if(!(c.tags||[]).includes(active)) return false; }
 const q=(qEl.value||'').trim().toLowerCase(); if(!q) return true;
 return JSON.stringify(c).toLowerCase().includes(q);
}
function tagClass(t){ if(['added_correct','medium_low_reliability_correct_adopted'].includes(t)) return 'good';
 if(['added_error','local_fp','strong_rejected'].includes(t)) return 'bad'; return 'warn'; }
function candTable(cands){ if(!cands||!cands.length) return '<div class="muted">无已交付候选</div>';
 return `<table><tr><th>ID</th><th>来源</th><th>bbox</th><th>响应</th><th>可靠性</th><th>强</th><th>GT命中</th><th>采纳/引用</th><th>分类</th></tr>`+cands.map(c=>`<tr><td>${esc(c.candidate_id)}</td><td>${esc((c.sources||[]).join('+'))}</td><td>${esc(JSON.stringify(c.bbox))}</td><td>${fmt(c.mean_response)}</td><td>${fmt(c.reliability)}</td><td>${c.strong?'是':'否'}</td><td>${c['gt_hit_bbox_0.1']===true?'是':(c['gt_hit_bbox_0.1']===false?'否':'—')}</td><td>${c.adopted?'采纳':'未采纳'}${c.cited_in_regions?'/引用':''}</td><td>${esc(c.outcome_class||'')}</td></tr>`).join('')+`</table>`;
}
function armBlock(arm,label,c,isFast){
 const r=c.arms[arm]; if(!r||!Object.keys(r).length) return `<div class="arm"><h3>${label}</h3><div class="muted">未运行/无记录</div></div>`;
 const order=(r.order||[]).join(' → ')||'—';
 const imgs=[]; if(!isFast && c.assets[`cand_${arm}.jpg`]) imgs.push(`<figure><img loading="lazy" src="${c.assets[`cand_${arm}.jpg`]}"><figcaption>${label} 已交付候选框</figcaption></figure>`);
 const flags=r.flags||{};
 return `<div class="arm"><h3>${label}</h3>
 <div>判定：<span class="verdict">${esc(r.verdict??'—')}</span>${!isFast?` / ${esc(r.local??'—')}`:''} ${r.verdict_status?`<span class="muted">(${esc(r.verdict_status)})</span>`:''}</div>
 <div class="muted">工具顺序：${esc(order)} · PIM实际调用：${r.pim_called?'是':'否'} · 耗时 ${fmt(r.elapsed_s,1)}s · calls ${r.expert_calls??'—'} · turns ${r.model_turns??'—'} · retries ${r.format_retries??'—'}</div>
 ${imgs.join('')}
 ${!isFast?`<details open><summary>候选证据与 GT 命中</summary>${candTable(r.candidates)}${(r.candidates||[]).some(x=>x.gt_hit_bbox_0_1==='')?'':''}</details>`:''}
 <details><summary>关键报告/推理摘录</summary><div class="wrap">${esc(r.report||'')}</div>${r.reasoning_excerpt?`<pre>${esc(r.reasoning_excerpt)}</pre>`:''}</details>
 ${!isFast?`<details><summary>独立 synthesis</summary><pre>${esc(r.synthesis||'（无）')}</pre></details>`:''}
 <details><summary>证据理解标记 / 调查审计</summary><div class="muted">nonstrong=${!!flags.mentions_nonstrong} · visual_rejection=${!!flags.visual_rejection} · PIM=${!!flags.mentions_pim}</div>${!isFast?`<pre>${esc(JSON.stringify({last_check:r.last_check_checks,relations:r.relations},null,1))}</pre>`:''}</details>
 </div>`;
}
function render(){
 const items=D.cases.filter(match);
 listEl.innerHTML=items.map(c=>{
  const b0=c.arms.B0, b1=c.arms.B1;
  const tags=(c.tags||[]).map(t=>`<span class="tag ${tagClass(t)}">${esc(t)}</span>`).join('');
  const fig=(key,cap)=>c.assets[key]?`<figure><img loading="lazy" src="${c.assets[key]}"><figcaption>${cap}</figcaption></figure>`:'';
  const pimNote=(a)=>{const r=c.arms[a]; return r&&r.pim_offline_only?'<span class="offline">离线参考（模型本轮未调用，模型不可见）</span>':''};
  return `<section class="card" data-key="${esc(c.key)}">
   <h2>${esc(c.sample_id)}</h2>
   <div class="meta">${esc(c.set)} · ${esc(c.dataset||'—')} · truth ${esc(c.truth_overall)} / ${esc(c.truth_local)} · TruFor离线图级分 ${fmt(c.trufor_offline_score)} · mask ${fmt(c.mask_ratio)} · resized=${!!c.resized} ${c.reason?'· '+esc(c.reason):''}</div>
   <div class="tags">${tags}</div>
   <div class="grid">
     ${fig('orig.jpg','原始输入 (JPEG-q95/标准输入)')}
     ${fig('gt_overlay.jpg','离线 GT 掩码（仅评分）')}
     ${fig('trufor_map.jpg','TruFor 异常图（离线缓存）')}
     ${fig('trufor_conf.jpg','TruFor 可靠性图（离线缓存）')}
     ${c.assets['pim_map.jpg']?`<figure><img loading="lazy" src="${c.assets['pim_map.jpg']}"><figcaption>PIM 异常图（离线参考）<br>${pimNote('B1')||pimNote('B0')}</figcaption></figure>`:''}
   </div>
   <div class="armrow">${armBlock('B0','B0 baseline-14.196 深判',c,false)}${armBlock('B1','B1 §14.197 深判',c,false)}</div>
   <div class="armrow">${armBlock('A0','A0 baseline-14.196 快判',c,true)}${armBlock('A1','A1 §14.197 快判',c,true)}</div>
   <details><summary>当前变化与离线归因</summary><div class="wrap">truth=${esc(c.truth_overall)}/${esc(c.truth_local)}；B0=${esc(b0.verdict)}/${esc(b0.local)} → B1=${esc(b1.verdict)}/${esc(b1.local)}；快判 A0=${esc(c.arms.A0&&c.arms.A0.verdict)} → A1=${esc(c.arms.A1&&c.arms.A1.verdict)}。标签：${esc((c.tags||[]).join(', ')||'无')}</div></details>
  </section>`;
 }).join('') || '<div class="card">没有匹配案例</div>';
}
D.filters.forEach(([k,lab])=>{const b=document.createElement('button'); b.textContent=lab; b.dataset.k=k;
 if(k==='all') b.classList.add('on');
 b.onclick=()=>{active=k; [...fEl.children].forEach(x=>x.classList.toggle('on',x.dataset.k===k)); render();};
 fEl.appendChild(b);});
qEl.addEventListener('input',render); render();
</script></body></html>
"""

if __name__ == "__main__":
    main()
