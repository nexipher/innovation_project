#!/usr/bin/env python3
"""§14.171 build compact HTML review workbench for pilot50 (cloud-only bundle).

The workbench contains original pilot50 images/truth masks and heatmaps, so it
is kept out of Git and packaged as a separate zip under the experiment dir.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_csv(path: Path):
    with open(path, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def _load_group_records(group: str) -> dict:
    out = {}
    for batch in ("batch1", "batch2"):
        p = EXP / group / batch / "records.json"
        if p.exists():
            for rec in _read_json(p):
                out[rec["sample_id"]] = rec
    return out


def _load_audits(prefix: str) -> dict:
    out = {}
    p = EXP / "analysis" / f"audit_{prefix}.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            out[item["sample_id"]] = item["audit"]
    return out


def _trace_for(rec: dict):
    tp = rec.get("trace_path")
    if not tp:
        return None
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return None
    try:
        return _read_json(p)
    except Exception:  # noqa: BLE001
        return None


def _copy(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.exists():
        shutil.copy2(src, dst)
        return True
    return False


def _draw_boxes(image_path: Path, boxes: list[dict], out_path: Path,
                color=(0, 255, 255)):
    img = cv2.imread(str(image_path))
    if img is None:
        return False
    h, w = img.shape[:2]
    for item in boxes or []:
        bbox = item.get("bbox_normalized_1000") or item.get("bbox")
        if not (isinstance(bbox, (list, tuple)) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [float(v) for v in bbox]
        p0 = (max(0, int(round(x0 / 1000 * w))), max(0, int(round(y0 / 1000 * h))))
        p1 = (min(w - 1, int(round(x1 / 1000 * w))), min(h - 1, int(round(y1 / 1000 * h))))
        col = (0, 0, 255) if item.get("strong_candidate") else (
            (0, 128, 255) if item.get("sources") == ["pim"] or "pim" in (item.get("sources") or []) else color)
        cv2.rectangle(img, p0, p1, col, 2)
        label = str(item.get("candidate_id") or item.get("label") or "")
        if item.get("strong_candidate"):
            label += "★"
        cv2.putText(img, label, (p0[0], max(14, p0[1] - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() in (".jpg", ".jpeg"):
        cv2.imwrite(str(out_path), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    else:
        cv2.imwrite(str(out_path), img)
    return True


def _make_overlay(image_path: Path, mask_path: Path, out_path: Path):
    img = cv2.imread(str(image_path))
    if img is None:
        return False
    h, w = img.shape[:2]
    try:
        with Image.open(mask_path) as im:
            m = np.asarray(im.convert("L"))
        if m.shape[:2] != (h, w):
            m = cv2.resize(m, (w, h), interpolation=cv2.INTER_NEAREST)
    except Exception:  # noqa: BLE001
        return False
    overlay = img.copy()
    red = np.zeros_like(img)
    red[:, :, 2] = 255
    mask_bool = m > 0
    overlay[mask_bool] = (0.45 * overlay[mask_bool] + 0.55 * red[mask_bool]).astype(np.uint8)
    cv2.imwrite(str(out_path), overlay)
    return True


def _compact_events(audit: dict) -> list[dict]:
    out = []
    for ev in (audit or {}).get("investigation_events") or []:
        kind = ev.get("kind")
        if kind not in ("expert_request", "expert_measurement", "expert_failure",
                        "first_verdict_attempt", "feedback", "termination",
                        "unavailable_tool_request", "duplicate_call_skipped"):
            continue
        out.append({
            "seq": ev.get("seq"), "turn": ev.get("turn"), "kind": kind,
            "tool": ev.get("tool"), "trigger": ev.get("trigger"),
            "role": ev.get("pim_call_role"), "status": ev.get("request_status"),
            "feedback": ev.get("feedback_kind"), "verdict": ev.get("verdict"),
            "local": ev.get("local_manipulation"),
            "evidence_id": ev.get("evidence_id"),
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=EXP / "workbench")
    ap.add_argument("--zip", type=Path, default=EXP / "pilot50_workbench_14171.zip")
    args = ap.parse_args()
    wb = args.out
    assets = wb / "assets"
    for sub in ("images", "masks", "overlays", "trufor", "pim", "candidates", "regions"):
        (assets / sub).mkdir(parents=True, exist_ok=True)
    rows = _read_csv(EXP / "analysis/per_image.csv")
    summary = _read_json(EXP / "analysis/summary.json")
    error_attr = _read_json(EXP / "analysis/error_attribution.json")
    err_by = {x["sample_id"]: x for x in error_attr.get("per_image") or []}
    groups = {
        "A": _load_group_records("A_probe"),
        "B": _load_group_records("B_trufor"),
        "C": _load_group_records("C_pim"),
        "D": _load_group_records("D_fast"),
        "E": _load_group_records("E_deep"),
    }
    audits = {"D": _load_audits("D_fast"), "E": _load_audits("E_deep")}
    data = []
    for row in rows:
        sid = row["sample_id"]
        rec_b = groups["B"].get(sid, {}).get("trufor") or {}
        rec_c = groups["C"].get(sid, {}).get("pim") or {}
        rec_d = groups["D"].get(sid) or {}
        rec_e = groups["E"].get(sid) or {}
        trace_d = _trace_for(rec_d)
        trace_e = _trace_for(rec_e)
        image_rel = row.get("image_path") or ""
        image_path = ROOT / image_rel
        mask_rel = row.get("mask_path") or ""
        mask_path = ROOT / mask_rel if mask_rel else None
        # copy/main assets
        orig_out = assets / "images" / f"{sid}.jpg"
        _copy(image_path, orig_out)
        entry = {
            "sample_id": sid,
            "dataset": row.get("dataset"),
            "source_id": row.get("source_id"),
            "truth_group": row.get("group"),
            "truth_label": row.get("label"),
            "truth_local": row.get("local"),
            "score_primary": row.get("score_primary"),
            "mask_kind": row.get("mask_kind"),
            "mask_ratio": row.get("mask_ratio"),
            "notes": row.get("notes"),
            "width": row.get("width"), "height": row.get("height"),
            "images": {"original": f"assets/images/{sid}.jpg"},
            "A": {
                "score": row.get("A_probe_score"),
                "decision": row.get("A_probe_decision"),
                "band": row.get("A_probe_band"),
            },
            "B": {
                "score": rec_b.get("score"),
                "local_decision": rec_b.get("local_decision"),
                "strong_candidate": rec_b.get("strong_candidate"),
                "strength_basis": rec_b.get("strength_basis"),
                "stats": rec_b.get("stats"),
                "candidates": rec_b.get("candidates") or [],
                "region_summary": rec_b.get("region_summary"),
            },
            "C": {
                "has_image_level_score": False,
                "peak": (rec_c.get("stats") or {}).get("anomaly_peak"),
                "high_fraction": (rec_c.get("stats") or {}).get("high_response_fraction"),
                "threshold_diagnostics": rec_c.get("threshold_diagnostics"),
                "strong_candidate": rec_c.get("strong_candidate"),
                "candidates": rec_c.get("candidates") or [],
                "region_summary": rec_c.get("region_summary"),
            },
            "D_fast": {
                "verdict": rec_d.get("verdict"),
                "local": rec_d.get("local_manipulation"),
                "verdict_status": rec_d.get("verdict_status"),
                "report": rec_d.get("report"),
                "reasoning": rec_d.get("reasoning"),
                "synthesis": rec_d.get("synthesis"),
                "first_tool": rec_d.get("first_tool"),
                "executed_order": rec_d.get("executed_order"),
                "expert_calls": rec_d.get("expert_calls"),
                "model_turns": rec_d.get("model_turns"),
                "halting_reason": rec_d.get("halting_reason"),
                "pim_called": rec_d.get("pim_called"),
                "format_retries": rec_d.get("format_retries"),
                "verdict_validation_failed": rec_d.get("verdict_validation_failed"),
                "suspicious_regions": rec_d.get("suspicious_regions") or [],
                "elapsed_s": rec_d.get("elapsed_s"),
                "events": _compact_events(audits["D"].get(sid) or {}),
                "abstention": (audits["D"].get(sid) or {}).get("abstention_reasons"),
                "spatial": (audits["D"].get(sid) or {}).get("spatial_evidence_audit"),
                "evidence_audit": (audits["D"].get(sid) or {}).get("evidence_audit"),
                "trace_path": rec_d.get("trace_path"),
            },
            "E_deep": {
                "verdict": rec_e.get("verdict"),
                "local": rec_e.get("local_manipulation"),
                "verdict_status": rec_e.get("verdict_status"),
                "report": rec_e.get("report"),
                "reasoning": rec_e.get("reasoning"),
                "synthesis": rec_e.get("synthesis"),
                "first_tool": rec_e.get("first_tool"),
                "executed_order": rec_e.get("executed_order"),
                "expert_calls": rec_e.get("expert_calls"),
                "model_turns": rec_e.get("model_turns"),
                "halting_reason": rec_e.get("halting_reason"),
                "pim_called": rec_e.get("pim_called"),
                "format_retries": rec_e.get("format_retries"),
                "verdict_validation_failed": rec_e.get("verdict_validation_failed"),
                "suspicious_regions": rec_e.get("suspicious_regions") or [],
                "elapsed_s": rec_e.get("elapsed_s"),
                "events": _compact_events(audits["E"].get(sid) or {}),
                "abstention": (audits["E"].get(sid) or {}).get("abstention_reasons"),
                "spatial": (audits["E"].get(sid) or {}).get("spatial_evidence_audit"),
                "evidence_audit": (audits["E"].get(sid) or {}).get("evidence_audit"),
                "trace_path": rec_e.get("trace_path"),
            },
            "outcomes": {
                "A_overall": row.get("A_probe_overall_outcome"),
                "B_local": row.get("B_trufor_local_outcome"),
                "D_overall": row.get("D_fast_overall_outcome"),
                "D_local": row.get("D_fast_local_outcome"),
                "E_overall": row.get("E_deep_overall_outcome"),
                "E_local": row.get("E_deep_local_outcome"),
            },
            "error": err_by.get(sid) or {},
        }
        # images / masks / heatmaps
        if mask_path and mask_path.exists():
            mask_out = assets / "masks" / f"{sid}.png"
            _copy(mask_path, mask_out)
            entry["images"]["mask"] = f"assets/masks/{sid}.png"
            overlay_out = assets / "overlays" / f"{sid}.jpg"
            if _make_overlay(image_path, mask_path, overlay_out):
                entry["images"]["overlay"] = f"assets/overlays/{sid}.jpg"
        for key, rel in (("trufor_anomaly", rec_b.get("anomaly_map_png")),
                         ("trufor_reliability", rec_b.get("reliability_map_png")),
                         ("pim_response", rec_c.get("response_map_png"))):
            if rel:
                src = ROOT / rel
                ext = src.suffix or ".png"
                sub = "pim" if key == "pim_response" else "trufor"
                dst = assets / sub / f"{sid}__{key}{ext}"
                if _copy(src, dst):
                    entry["images"][key] = f"assets/{sub}/{dst.name}"
        # candidate/agent boxes
        if _draw_boxes(image_path, entry["B"]["candidates"],
                       assets / "candidates" / f"{sid}__B.jpg"):
            entry["images"]["B_candidates"] = f"assets/candidates/{sid}__B.jpg"
        if _draw_boxes(image_path, entry["C"]["candidates"],
                       assets / "candidates" / f"{sid}__C.jpg"):
            entry["images"]["C_candidates"] = f"assets/candidates/{sid}__C.jpg"
        for group_key, name, regs in (("D", "D", rec_d.get("suspicious_regions") or []),
                                      ("E", "E", rec_e.get("suspicious_regions") or [])):
            if regs:
                items = [{"bbox": r.get("bbox"), "candidate_id": f"r{i+1}"}
                         for i, r in enumerate(regs) if isinstance(r, dict)]
                if _draw_boxes(image_path, items,
                               assets / "regions" / f"{sid}__{name}.jpg"):
                    entry["images"][f"{name}_regions"] = (
                        f"assets/regions/{sid}__{name}.jpg")
        data.append(entry)
    (wb / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    def _script_json(obj):
        return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")
    html = _HTML_TEMPLATE.replace("__DATA__", _script_json(data))
    html = html.replace("__SUMMARY__", _script_json({
        "overall": summary.get("overall"),
        "local": summary.get("local"),
        "cost": summary.get("cost"),
        "truth_counts": summary.get("truth_counts"),
    }))
    (wb / "index.html").write_text(html, encoding="utf-8")
    if (EXP / "REPORT.md").exists():
        shutil.copy2(EXP / "REPORT.md", wb / "REPORT.md")
    if (EXP / "analysis/per_image.csv").exists():
        shutil.copy2(EXP / "analysis/per_image.csv", wb / "per_image.csv")
    # package zip (cloud-only; ignored by git)
    if args.zip:
        args.zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(wb.rglob("*")):
                if p.is_file():
                    zf.write(p, p.relative_to(wb))
        print(f"zip {args.zip} {args.zip.stat().st_size/1e6:.2f} MB")
    print(f"workbench {wb} samples={len(data)}")
    return 0


_HTML_TEMPLATE = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>§14.171 pilot50 审核工作台</title>
<style>
:root{--bg:#f5f6f8;--card:#fff;--ink:#1f2937;--muted:#6b7280;--border:#e5e7eb;--accent:#2563eb;--warn:#b45309;--bad:#b91c1c;--ok:#047857}
*{box-sizing:border-box}
body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:20;background:#111827;color:#fff;padding:10px 14px}
header h1{margin:0;font-size:16px;font-weight:600;display:inline-block}
header .meta{color:#9ca3af;font-size:12px;margin-left:10px}
.controls{display:flex;flex-wrap:wrap;gap:8px;padding:10px 14px;background:#fff;border-bottom:1px solid var(--border);position:sticky;top:47px;z-index:10}
.controls label{font-size:12px;color:var(--muted);display:flex;flex-direction:column;gap:2px}
select,input[type=search]{font:inherit;padding:4px 6px;border:1px solid var(--border);border-radius:4px;background:#fff;min-width:110px}
.count{margin-left:auto;align-self:center;color:var(--muted);font-size:12px}
main{padding:12px;display:flex;flex-direction:column;gap:8px;max-width:1900px;margin:0 auto}
.sample{background:var(--card);border:1px solid var(--border);border-radius:6px;overflow:hidden}
.sample summary{cursor:pointer;padding:7px 10px;display:flex;flex-wrap:wrap;gap:8px;align-items:center;list-style:none}
.sample summary::-webkit-details-marker{display:none}
.sample summary .sid{font-family:ui-monospace,Menlo,monospace;font-weight:600}
.tag{display:inline-block;padding:1px 6px;border-radius:10px;font-size:11px;background:#eef2ff;color:#3730a3;white-space:nowrap}
.tag.dataset{background:#ecfdf5;color:#065f46}
.tag.bad{background:#fef2f2;color:var(--bad)}
.tag.ok{background:#ecfdf5;color:var(--ok)}
.tag.warn{background:#fffbeb;color:var(--warn)}
.tag.muted{background:#f3f4f6;color:#4b5563}
.body{padding:8px 10px 12px;border-top:1px solid var(--border)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:10px}
.panel{border:1px solid var(--border);border-radius:5px;padding:7px}
.panel h3{font-size:12px;margin:0 0 6px;color:#374151}
.thumbs{display:flex;flex-wrap:wrap;gap:6px}
.thumb{position:relative;background:#111;border-radius:4px;overflow:hidden;max-width:100%}
.thumb img{display:block;max-height:230px;max-width:100%;object-fit:contain}
.thumb .cap{position:absolute;left:0;bottom:0;background:rgba(0,0,0,.62);color:#fff;font-size:10px;padding:1px 5px}
.verdicts{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:6px}
.kv{font-size:12px;color:#374151;margin:2px 0}
.kv b{color:#111827}
pre{white-space:pre-wrap;word-break:break-word;background:#f9fafb;border:1px solid var(--border);border-radius:4px;padding:6px;margin:4px 0;font-size:11.5px;max-height:220px;overflow:auto}
.cands{width:100%;border-collapse:collapse;font-size:11px;margin-top:4px}
.cands th,.cands td{border:1px solid var(--border);padding:2px 4px;text-align:left;vertical-align:top}
.cands th{background:#f9fafb;color:#4b5563}
details.sub{margin:4px 0}
details.sub summary{cursor:pointer;color:var(--accent);font-size:12px}
.small{font-size:11px;color:var(--muted)}
@media(max-width:700px){.grid{grid-template-columns:1fr}.controls{position:static}}
</style>
</head>
<body>
<header><h1>§14.171 pilot50 审核工作台</h1><span class="meta">匿名图像 + 离线真值；五组：A单PROBE / B单TruFor / C单PIM / D快判 / E深判</span></header>
<div class="controls">
  <label>数据集<select id="f_dataset"><option value="">全部</option></select></label>
  <label>真值类型 R/G/T/E<select id="f_group"><option value="">全部</option></select></label>
  <label>预测结果<select id="f_pred"><option value="">全部</option></select></label>
  <label>错误类型<select id="f_error"><option value="">全部</option></select></label>
  <label>搜索 sample_id / source<input id="f_search" type="search" placeholder="sample id / source"/></label>
  <span class="count" id="count"></span>
</div>
<main id="main"></main>
<script>
const DATA = __DATA__;
const SUMMARY = __SUMMARY__;
function esc(x){return String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function predKey(d){
  const e=d.E_deep||{}, f=d.D_fast||{};
  return `E:${e.verdict||'-'}/${e.local||'-'} | D:${f.verdict||'-'}/${f.local||'-'}`;
}
function errorTags(d){
  const e=d.error||{}, tags=[];
  if(e.expert_issue) tags.push(e.expert_issue);
  if(e.E_uncalled_pim_would_hit) tags.push('E_uncalled_pim_would_hit');
  if(e.E_uncalled_trufor_would_hit) tags.push('E_uncalled_trufor_would_hit');
  if(e.strong_hit_not_adopted_E) tags.push('strong_hit_not_adopted_E');
  if(e.E_deep_local_conservative) tags.push('E_local_conservative');
  if(e.E_deep_local_visual_conflict) tags.push('E_local_visual_conflict');
  const o=d.outcomes||{};
  for(const k of Object.keys(o)){ if(o[k]==='error') tags.push('error:'+k); if(o[k]==='active_abstain') tags.push('abstain:'+k);}
  const ab=(d.E_deep.abstention||{});
  for(const dim of ['overall','local']){
    const x=(ab[dim]||{});
    if(x.primary_reason) tags.push('E_reason:'+x.primary_reason);
    for(const s of (x.subreasons||[])) tags.push('E_sub:'+(s.code||s));
  }
  const sp=((d.E_deep.spatial||{}).findings||[]);
  for(const f of sp) tags.push('spatial:'+(f.code||f.finding_code||'finding'));
  return Array.from(new Set(tags));
}
function outcomeTag(x){
  const s=String(x||'');
  const cls=s==='correct'?'ok':s==='error'?'bad':s==='active_abstain'?'warn':'muted';
  return `<span class="tag ${cls}">${esc(s||'N/A')}</span>`;
}
function fillSelect(id, values){
  const sel=document.getElementById(id);
  for(const v of values){const o=document.createElement('option');o.value=v;o.textContent=v;sel.appendChild(o);}
}
const dsVals=[...new Set(DATA.map(d=>d.dataset))].sort();
const grpVals=[...new Set(DATA.map(d=>d.truth_group||'CORD/NA'))].sort();
const predVals=[...new Set(DATA.map(predKey))].sort();
const errVals=[...new Set(DATA.flatMap(errorTags))].sort();
fillSelect('f_dataset',dsVals);fillSelect('f_group',grpVals);fillSelect('f_pred',predVals);fillSelect('f_error',errVals);
function imgTag(src,cap){ if(!src) return ''; return `<div class="thumb"><img loading="lazy" src="${esc(src)}"><span class="cap">${esc(cap)}</span></div>`; }
function candTable(cands){
  if(!cands||!cands.length) return '<div class="small">无高响应候选</div>';
  return `<table class="cands"><tr><th>ID</th><th>bbox</th><th>来源</th><th>响应</th><th>可靠性</th><th>强</th><th>面积</th></tr>`+
    cands.map(c=>`<tr><td>${esc(c.candidate_id)}</td><td>[${(c.bbox_normalized_1000||[]).join(', ')}]</td><td>${esc((c.sources||[]).join('/'))}</td><td>${c.mean_response!=null?(+c.mean_response).toFixed(3):''}</td><td>${c.reliability!=null?(+c.reliability).toFixed(3):'N/A(PIM无)'}</td><td>${c.strong_candidate?'<b>★强</b>':''}</td><td>${c.area_fraction!=null?(+c.area_fraction).toFixed(3):''}</td></tr>`).join('')+`</table>`;
}
function eventsTable(events){
  if(!events||!events.length) return '<div class="small">无事件</div>';
  return `<table class="cands"><tr><th>#</th><th>轮</th><th>类型</th><th>工具/反馈</th><th>触发</th><th>角色</th><th>状态/裁决</th></tr>`+
    events.map(e=>`<tr><td>${e.seq}</td><td>${e.turn??''}</td><td>${esc(e.kind)}</td><td>${esc(e.tool||e.feedback||e.verdict||'')}</td><td>${esc(e.trigger||'')}</td><td>${esc(e.role||'')}</td><td>${esc(e.status||e.local||'')}</td></tr>`).join('')+`</table>`;
}
function auditText(ab){
  if(!ab) return '';
  const parts=[];
  for(const dim of ['overall','local']){
    const x=ab[dim]||{};
    if(!x.label_uncertain) continue;
    parts.push(`<div class="kv"><b>${dim} Uncertain</b>: ${esc(x.abstention_kind)} / ${esc(x.primary_reason||'')} / ${esc(x.upper_category||'')} / sub=${esc((x.subreasons||[]).map(s=>s.code||s).join(','))} / assessment=${esc(x.assessment||'')}</div>`);
    if(x.raw_text_excerpt) parts.push(`<pre>${esc(x.raw_text_excerpt)}</pre>`);
  }
  return parts.join('')||'<div class="small">无弃权</div>';
}
function spatialText(sp){
  const fs=(sp&&sp.findings)||[];
  if(!fs.length) return '<div class="small">无空间审计 finding</div>';
  return fs.map(f=>`<div class="kv"><span class="tag warn">${esc(f.code||f.finding_code)}</span> ${esc(f.audit_status||'')} bbox=${esc(JSON.stringify(f.bbox||f.bbox_normalized_1000||null))}<pre>${esc(JSON.stringify(f,null,2).slice(0,1200))}</pre></div>`).join('');
}
function render(){
  const fd=document.getElementById('f_dataset').value;
  const fg=document.getElementById('f_group').value;
  const fp=document.getElementById('f_pred').value;
  const fe=document.getElementById('f_error').value;
  const fs=document.getElementById('f_search').value.trim().toLowerCase();
  const main=document.getElementById('main'); main.innerHTML='';
  let shown=0;
  for(const d of DATA){
    const g=d.truth_group||'CORD/NA';
    const tags=errorTags(d);
    if(fd && d.dataset!==fd) continue;
    if(fg && g!==fg) continue;
    if(fp && predKey(d)!==fp) continue;
    if(fe && !tags.includes(fe)) continue;
    if(fs && !(String(d.sample_id).toLowerCase().includes(fs)||String(d.source_id||'').toLowerCase().includes(fs))) continue;
    shown++;
    const o=d.outcomes||{};
    const e=d.E_deep||{}, f=d.D_fast||{};
    const tagHtml=tags.slice(0,10).map(t=>`<span class="tag ${t.startsWith('error:')?'bad':t.startsWith('abstain:')?'warn':t.startsWith('spatial:')?'warn':'muted'}">${esc(t)}</span>`).join('');
    const el=document.createElement('details'); el.className='sample';
    el.innerHTML=`<summary>
      <span class="sid">${esc(d.sample_id)}</span>
      <span class="tag dataset">${esc(d.dataset)}</span>
      <span class="tag">${esc(g)} 真值:${esc(d.truth_label||'-')}/${esc(d.truth_local||'-')}</span>
      <span class="tag">${esc(d.notes||'')}</span>
      ${outcomeTag(o.E_overall)}<span class="small">E总</span>
      ${outcomeTag(o.E_local)}<span class="small">E局</span>
      ${outcomeTag(o.D_overall)}<span class="small">D总</span>
      ${outcomeTag(o.D_local)}<span class="small">D局</span>
      ${outcomeTag(o.B_local)}<span class="small">B局</span>
      ${outcomeTag(o.A_overall)}<span class="small">A总</span>
      ${tagHtml}
    </summary>
    <div class="body">
      <div class="verdicts">
        <span class="tag">A PROBE ${d.A.score!=null?(+d.A.score).toFixed(4):'-'} (${esc(d.A.band||'')}) → ${esc(d.A.decision||'-')}</span>
        <span class="tag">B TruFor ${d.B.score!=null?(+d.B.score).toFixed(4):'-'} → ${esc(d.B.local_decision||'-')} ${d.B.strong_candidate?'★强':''}</span>
        <span class="tag">C PIM 无图级分类 peak=${d.C.peak!=null?(+d.C.peak).toFixed(3):'-'} high=${d.C.high_fraction!=null?(+d.C.high_fraction).toFixed(4):'-'}</span>
        <span class="tag">D快判 ${esc(f.verdict||'-')}/${esc(f.local||'-')} ${esc(f.verdict_status||'')}</span>
        <span class="tag">E深判 ${esc(e.verdict||'-')}/${esc(e.local||'-')} ${esc(e.verdict_status||'')}</span>
        ${d.error&&d.error.expert_issue?`<span class="tag warn">${esc(d.error.expert_issue)}</span>`:''}
      </div>
      <div class="grid">
        <div class="panel"><h3>原图 / 真值掩码 / 叠加（mask_kind=${esc(d.mask_kind||'无')} ratio=${esc(d.mask_ratio??'')}）</h3>
          <div class="thumbs">${imgTag(d.images.original,'原图')}${imgTag(d.images.mask,'真值掩码')}${imgTag(d.images.overlay,'叠加')}</div>
          <div class="kv small">${esc(d.notes||'')} · ${d.width}×${d.height} · source_id=${esc(d.source_id)}</div>
        </div>
        <div class="panel"><h3>专家 B TruFor：异常图 / 可靠性图 / 候选</h3>
          <div class="thumbs">${imgTag(d.images.trufor_anomaly,'TruFor异常图')}${imgTag(d.images.trufor_reliability,'TruFor可靠性图')}${imgTag(d.images.B_candidates,'TruFor候选')}</div>
          <div class="kv"><b>score</b> ${d.B.score} · <b>local_decision</b> ${esc(d.B.local_decision)} · <b>strong</b> ${d.B.strong_candidate} · <b>basis</b> ${esc(d.B.strength_basis||'')}</div>
          ${candTable(d.B.candidates)}
        </div>
        <div class="panel"><h3>专家 C PIM：响应图 / 候选（无图级分数）</h3>
          <div class="thumbs">${imgTag(d.images.pim_response,'PIM响应图')}${imgTag(d.images.C_candidates,'PIM候选')}</div>
          <div class="kv"><b>peak</b> ${d.C.peak} · <b>high_fraction</b> ${d.C.high_fraction} · <b>threshold diag</b> ${esc(JSON.stringify(d.C.threshold_diagnostics||{}))}</div>
          ${candTable(d.C.candidates)}
        </div>
        <div class="panel"><h3>Agent 快判 D（fast_batch_c6）</h3>
          <div class="thumbs">${imgTag(d.images.D_regions,'D快判定位框')}</div>
          <div class="kv"><b>verdict</b> ${esc(f.verdict)}/${esc(f.local)} · <b>status</b> ${esc(f.verdict_status)} · <b>first</b> ${esc(f.first_tool)} · <b>order</b> ${esc((f.executed_order||[]).join('→'))} · <b>calls</b> ${esc(f.expert_calls)} · <b>turns</b> ${esc(f.model_turns)} · <b>stop</b> ${esc(f.halting_reason)} · <b>elapsed</b> ${esc(f.elapsed_s)}s</div>
          <details class="sub"><summary>快判 report / synthesis</summary><div class="kv"><b>report</b></div><pre>${esc(f.report||'')}</pre><div class="kv"><b>synthesis</b></div><pre>${esc(f.synthesis||'')}</pre></details>
          <details class="sub"><summary>快判工具调用路径</summary>${eventsTable(f.events)}</details>
        </div>
        <div class="panel"><h3>Agent 深判 E（deep_vllm_d）</h3>
          <div class="thumbs">${imgTag(d.images.E_regions,'E深判定位框')}</div>
          <div class="kv"><b>verdict</b> ${esc(e.verdict)}/${esc(e.local)} · <b>status</b> ${esc(e.verdict_status)} · <b>first</b> ${esc(e.first_tool)} · <b>order</b> ${esc((e.executed_order||[]).join('→'))} · <b>calls</b> ${esc(e.expert_calls)} · <b>turns</b> ${esc(e.model_turns)} · <b>stop</b> ${esc(e.halting_reason)} · <b>elapsed</b> ${esc(e.elapsed_s)}s</div>
          <details class="sub"><summary>深判 report / reasoning / synthesis</summary><div class="kv"><b>report</b></div><pre>${esc(e.report||'')}</pre><div class="kv"><b>reasoning</b></div><pre>${esc(e.reasoning||'')}</pre><div class="kv"><b>synthesis</b></div><pre>${esc(e.synthesis||'')}</pre></details>
          <details class="sub"><summary>深判工具调用路径</summary>${eventsTable(e.events)}</details>
        </div>
        <div class="panel"><h3>D快判：弃权原因 / 证据采纳 / 空间引用审计</h3>
          <details class="sub"><summary>evidence_audit</summary><pre>${esc(JSON.stringify(f.evidence_audit||{},null,2))}</pre></details>
          <div class="kv"><b>abstention</b></div>${auditText(f.abstention)}
          <details class="sub"><summary>空间审计 finding</summary>${spatialText(f.spatial)}</details>
        </div>
        <div class="panel"><h3>E深判：弃权原因 / 证据采纳 / 空间引用审计</h3>
          <details class="sub" open><summary>evidence_audit</summary><pre>${esc(JSON.stringify(e.evidence_audit||{},null,2))}</pre></details>
          <div class="kv"><b>abstention</b></div>${auditText(e.abstention)}
          <details class="sub" open><summary>空间审计 finding</summary>${spatialText(e.spatial)}</details>
        </div>
      </div>
    </div>`;
    main.appendChild(el);
  }
  document.getElementById('count').textContent=`显示 ${shown} / ${DATA.length} 样本`;
}
for(const id of ['f_dataset','f_group','f_pred','f_error','f_search']){
  document.getElementById(id).addEventListener('input',render);
  document.getElementById(id).addEventListener('change',render);
}
render();
</script>
</body>
</html>'''


if __name__ == "__main__":
    raise SystemExit(main())
