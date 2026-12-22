#!/usr/bin/env python3
"""§14.172 build compact local HTML review workbench for CAT-Net vs TruFor/PIM.

Contains original pilot50 images/masks and heatmaps, so it is local-only and
packaged separately as a zip under the §14.172 experiment directory.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/catnet_pilot50_14172_20261222"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
THRESHOLDS = ("0.5", "0.75", "0.9")
METHODS = (("TruFor", "TruFor"), ("PIM", "PIM"), ("CAT-Net", "CAT-Net"))


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_csv(path: Path):
    with open(path, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def _load_records(group_root: Path) -> dict:
    out = {}
    for batch in ("batch1", "batch2"):
        p = group_root / batch / "records.json"
        if p.exists():
            for rec in _read_json(p):
                out[rec["sample_id"]] = rec
    return out


def _copy(src: Path, dst: Path) -> bool:
    if not src.exists():
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def _draw_boxes(image_path: Path, boxes: list[dict], out_path: Path, color):
    img = cv2.imread(str(image_path))
    if img is None:
        return False
    h, w = img.shape[:2]
    for item in boxes or []:
        bbox = item.get("bbox_normalized_1000")
        if not (isinstance(bbox, (list, tuple)) and len(bbox) == 4):
            continue
        y0, x0, y1, x1 = [float(v) for v in bbox]
        p0 = (max(0, int(round(x0 / 1000 * w))), max(0, int(round(y0 / 1000 * h))))
        p1 = (min(w - 1, int(round(x1 / 1000 * w))), min(h - 1, int(round(y1 / 1000 * h))))
        cv2.rectangle(img, p0, p1, color, 2)
        label = str(item.get("candidate_id") or "")
        cv2.putText(img, label, (p0[0], max(14, p0[1] - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1, cv2.LINE_AA)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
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
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), overlay)
    return True


def _float(v):
    if v in (None, "", "None"):
        return None
    try:
        return float(v)
    except Exception:  # noqa: BLE001
        return None


def _bool(v):
    return str(v).lower() == "true"


def _method_metrics(row: dict, method: str, th: str):
    return {
        "hit": _bool(row.get(f"{method}_hit_{th}")),
        "has_high": _bool(row.get(f"{method}_has_high_{th}")),
        "iou_bbox": _float(row.get(f"{method}_iou_bbox_{th}")),
        "mask_coverage": _float(row.get(f"{method}_mask_coverage_{th}")),
        "high_fraction": _float(row.get(f"{method}_high_fraction_{th}")),
        "high_fraction_in_mask": _float(row.get(f"{method}_high_fraction_in_mask_{th}")),
        "peak": _float(row.get(f"{method}_peak_{th}")),
        "mean": _float(row.get(f"{method}_mean_{th}")),
        "pixel_iou": _float(row.get(f"{method}_pixel_iou_{th}")),
        "pixel_f1": _float(row.get(f"{method}_pixel_f1_{th}")),
        "tp": int(float(row.get(f"{method}_pixel_tp_{th}") or 0)),
        "fp": int(float(row.get(f"{method}_pixel_fp_{th}") or 0)),
        "fn": int(float(row.get(f"{method}_pixel_fn_{th}") or 0)),
        "bbox_1000": row.get(f"{method}_bbox_1000_{th}") or None,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=EXP / "workbench")
    ap.add_argument("--zip", type=Path, default=EXP / "catnet_pilot50_workbench_14172.zip")
    args = ap.parse_args()
    wb = args.out
    assets = wb / "assets"
    for sub in ("images", "masks", "overlays", "trufor", "pim", "catnet", "candidates"):
        (assets / sub).mkdir(parents=True, exist_ok=True)
    rows = _read_csv(EXP / "analysis/per_image.csv")
    metrics = _read_json(EXP / "analysis/metrics.json")
    comp = _read_json(EXP / "analysis/complementarity.json")
    b_recs = _load_records(PILOT / "B_trufor")
    c_recs = _load_records(PILOT / "C_pim")
    cat_recs = _load_records(EXP / "CAT_net")
    data = []
    hits_by_sid = {}
    for r in rows:
        if _bool(r.get("score_primary")) and r.get("local") == "Tampered":
            hits_by_sid[r["sample_id"]] = {
                "TruFor": _bool(r.get("TruFor_hit_0.5")),
                "PIM": _bool(r.get("PIM_hit_0.5")),
                "CAT-Net": _bool(r.get("CAT-Net_hit_0.5")),
            }
    for row in rows:
        sid = row["sample_id"]
        image_rel = row.get("image_path") or f"dataset/pilot50/images/{sid}.jpg"
        image_path = ROOT / image_rel
        mask_rel = row.get("mask_path")
        mask_path = ROOT / "dataset/pilot50" / mask_rel if mask_rel else None
        orig_out = assets / "images" / f"{sid}.jpg"
        _copy(image_path, orig_out)
        images = {"original": f"assets/images/{sid}.jpg"}
        if mask_path and mask_path.exists():
            mask_out = assets / "masks" / f"{sid}.png"
            _copy(mask_path, mask_out)
            images["mask"] = f"assets/masks/{sid}.png"
            overlay_out = assets / "overlays" / f"{sid}.jpg"
            if _make_overlay(image_path, mask_path, overlay_out):
                images["overlay"] = f"assets/overlays/{sid}.jpg"
        b = (b_recs.get(sid) or {}).get("trufor") or {}
        c = (c_recs.get(sid) or {}).get("pim") or {}
        cat = (cat_recs.get(sid) or {}).get("catnet") or {}
        for key, rel, sub, fname in (
                ("trufor_anomaly", b.get("anomaly_map_png"), "trufor", f"{sid}__trufor_anomaly.png"),
                ("trufor_reliability", b.get("reliability_map_png"), "trufor", f"{sid}__trufor_reliability.png"),
                ("pim_response", c.get("response_map_png"), "pim", f"{sid}__pim_response.png")):
            if rel:
                src = ROOT / rel
                dst = assets / sub / fname
                if _copy(src, dst):
                    images[key] = f"assets/{sub}/{fname}"
        if cat.get("heatmap_png"):
            src = ROOT / cat["heatmap_png"]
            dst = assets / "catnet" / f"{sid}__catnet_heatmap.png"
            if _copy(src, dst):
                images["catnet_heatmap"] = f"assets/catnet/{dst.name}"
        if cat.get("mask_png"):
            src = ROOT / cat["mask_png"]
            dst = assets / "catnet" / f"{sid}__catnet_mask_0.5.png"
            if _copy(src, dst):
                images["catnet_mask"] = f"assets/catnet/{dst.name}"
        # candidate overlays
        if _draw_boxes(image_path, b.get("candidates") or [],
                       assets / "candidates" / f"{sid}__B.jpg", (0, 255, 255)):
            images["B_candidates"] = f"assets/candidates/{sid}__B.jpg"
        if _draw_boxes(image_path, c.get("candidates") or [],
                       assets / "candidates" / f"{sid}__C.jpg", (0, 140, 255)):
            images["C_candidates"] = f"assets/candidates/{sid}__C.jpg"
        if _draw_boxes(image_path, cat.get("candidates") or [],
                       assets / "candidates" / f"{sid}__CAT.jpg", (255, 0, 255)):
            images["CAT_candidates"] = f"assets/candidates/{sid}__CAT.jpg"
        # tags for complementarity
        tags = []
        if _bool(row.get("score_primary")):
            if row.get("local") == "Tampered":
                h = hits_by_sid.get(sid, {})
                if not h.get("TruFor") and not h.get("PIM") and h.get("CAT-Net"):
                    tags.append("existing_both_miss_cat_hit")
                if (h.get("TruFor") or h.get("PIM")) and not h.get("CAT-Net"):
                    tags.append("existing_hit_cat_miss")
                if h.get("TruFor") and h.get("PIM") and h.get("CAT-Net"):
                    tags.append("all_three_hit")
                if not h.get("TruFor") and not h.get("PIM") and not h.get("CAT-Net"):
                    tags.append("all_three_miss")
            elif row.get("local") == "Not tampered":
                if _bool(row.get("CAT-Net_has_high_0.5")):
                    tags.append("unedited_cat_high")
                if _bool(row.get("CAT-Net_has_high_0.5")) and not (
                        _bool(row.get("TruFor_has_high_0.5")) or _bool(row.get("PIM_has_high_0.5"))):
                    tags.append("cat_unique_false_positive")
        entry = {
            "sample_id": sid,
            "dataset": row.get("dataset"),
            "source_id": row.get("source_id"),
            "truth_group": row.get("group"),
            "truth_label": row.get("label"),
            "truth_local": row.get("local"),
            "score_primary": _bool(row.get("score_primary")),
            "mask_kind": row.get("mask_kind"),
            "mask_ratio": _float(row.get("mask_ratio")),
            "notes": row.get("notes"),
            "width": int(float(row.get("width") or 0)),
            "height": int(float(row.get("height") or 0)),
            "images": images,
            "tags": tags,
            "hit_pattern": "".join([
                "T" if _bool(row.get("TruFor_hit_0.5")) else "-",
                "P" if _bool(row.get("PIM_hit_0.5")) else "-",
                "C" if _bool(row.get("CAT-Net_hit_0.5")) else "-",
            ]) if _bool(row.get("score_primary")) else "CORD",
            "metrics": {
                str(th): {m: _method_metrics(row, m, str(th)) for m, _ in METHODS}
                for th in THRESHOLDS
            },
            "B": {"score": b.get("score"), "local_decision": b.get("local_decision"),
                  "strong_candidate": b.get("strong_candidate"),
                  "strength_basis": b.get("strength_basis"),
                  "stats": b.get("stats"), "candidates": b.get("candidates") or []},
            "C": {"has_image_level_score": False,
                  "peak": (c.get("stats") or {}).get("anomaly_peak"),
                  "high_fraction": (c.get("stats") or {}).get("high_response_fraction"),
                  "threshold_diagnostics": c.get("threshold_diagnostics"),
                  "candidates": c.get("candidates") or []},
            "CAT": {"has_image_level_score": False,
                    "stats": cat.get("stats"),
                    "threshold_diagnostics": cat.get("threshold_diagnostics"),
                    "high_response_bbox_1000": cat.get("high_response_bbox_normalized_1000"),
                    "candidates": cat.get("candidates") or [],
                    "candidate_count": cat.get("candidate_count"),
                    "preprocess_s": cat.get("preprocess_s"),
                    "inference_s": cat.get("inference_s"),
                    "postprocess_s": cat.get("postprocess_s"),
                    "elapsed_s": cat.get("elapsed_s"),
                    "cuda_peak_allocated_mb": cat.get("cuda_peak_allocated_mb"),
                    "cuda_peak_reserved_mb": cat.get("cuda_peak_reserved_mb")},
        }
        data.append(entry)
    _write_data = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    summary = {
        "methods": {m: metrics["methods"][m]["0.5"] for m, _ in METHODS},
        "cost": metrics["cost"],
        "complementarity": {
            "edited_31": {k: v for k, v in comp["edited_31"].items()
                          if k not in ("existing_both_miss_cat_hit",
                                       "existing_at_least_one_hit_cat_miss",
                                       "existing_both_hit_cat_miss",
                                       "all_three_hit", "all_three_miss",
                                       "hit_patterns", "coverage_by_dataset")},
            "unedited_15": comp["unedited_15"]["thresholds"],
        },
        "definitions": metrics.get("definitions"),
    }
    html = _HTML_TEMPLATE.replace("__DATA__", _write_data)
    html = html.replace("__SUMMARY__", json.dumps(summary, ensure_ascii=False).replace("</", "<\\/"))
    (wb / "data.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (wb / "index.html").write_text(html, encoding="utf-8")
    for fname, dst in (("REPORT.md", "REPORT.md"), ("analysis/per_image.csv", "per_image.csv"),
                       ("analysis/metrics_by_method.csv", "metrics_by_method.csv"),
                       ("analysis/metrics_thresholds.csv", "metrics_thresholds.csv"),
                       ("analysis/metrics_by_dataset.csv", "metrics_by_dataset.csv"),
                       ("analysis/cord_observation.csv", "cord_observation.csv")):
        src = EXP / fname
        if src.exists():
            shutil.copy2(src, wb / dst)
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
<title>§14.172 CAT-Net vs TruFor/PIM 审核工作台</title>
<style>
:root{--bg:#f5f6f8;--card:#fff;--ink:#1f2937;--muted:#6b7280;--border:#e5e7eb;--accent:#2563eb;--warn:#b45309;--bad:#b91c1c;--ok:#047857}
*{box-sizing:border-box}
body{margin:0;font:13px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink)}
header{position:sticky;top:0;z-index:20;background:#111827;color:#fff;padding:9px 14px}
header h1{margin:0;font-size:16px;font-weight:600;display:inline-block}
header .meta{color:#9ca3af;font-size:12px;margin-left:10px}
.tiles{display:flex;flex-wrap:wrap;gap:8px;padding:8px 14px;background:#fff;border-bottom:1px solid var(--border)}
.tile{border:1px solid var(--border);border-radius:6px;padding:6px 9px;min-width:150px;background:#fafafa}
.tile b{display:block;font-size:15px;color:#111827}.tile span{font-size:11px;color:var(--muted)}
.controls{display:flex;flex-wrap:wrap;gap:8px;padding:9px 14px;background:#fff;border-bottom:1px solid var(--border);position:sticky;top:43px;z-index:10}
.controls label{font-size:12px;color:var(--muted);display:flex;flex-direction:column;gap:2px}
select,input[type=search]{font:inherit;padding:4px 6px;border:1px solid var(--border);border-radius:4px;background:#fff;min-width:105px}
.count{margin-left:auto;align-self:center;color:var(--muted);font-size:12px}
main{padding:12px;display:flex;flex-direction:column;gap:8px;max-width:1950px;margin:0 auto}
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
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(430px,1fr));gap:10px}
.panel{border:1px solid var(--border);border-radius:5px;padding:7px}
.panel h3{font-size:12px;margin:0 0 6px;color:#374151}
.thumbs{display:flex;flex-wrap:wrap;gap:6px}
.thumb{position:relative;background:#111;border-radius:4px;overflow:hidden;max-width:100%}
.thumb img{display:block;max-height:240px;max-width:100%;object-fit:contain}
.thumb .cap{position:absolute;left:0;bottom:0;background:rgba(0,0,0,.62);color:#fff;font-size:10px;padding:1px 5px}
.kv{font-size:12px;color:#374151;margin:2px 0}
.kv b{color:#111827}
pre{white-space:pre-wrap;word-break:break-word;background:#f9fafb;border:1px solid var(--border);border-radius:4px;padding:6px;margin:4px 0;font-size:11.5px;max-height:200px;overflow:auto}
table.m{width:100%;border-collapse:collapse;font-size:11px;margin-top:4px}
table.m th,table.m td{border:1px solid var(--border);padding:2px 4px;text-align:left;vertical-align:top}
table.m th{background:#f9fafb;color:#4b5563}
.small{font-size:11px;color:var(--muted)}
@media(max-width:700px){.grid{grid-template-columns:1fr}.controls{position:static}}
</style>
</head>
<body>
<header><h1>§14.172 CAT-Net 与 TruFor/PIM 逐图对照工作台</h1><span class="meta">Pilot50（46 主指标 + 4 CORD 观察）；CAT-Net 无官方图级分数，仅像素/区域定位诊断</span></header>
<div class="tiles" id="tiles"></div>
<div class="controls">
  <label>数据集<select id="f_dataset"><option value="">全部</option></select></label>
  <label>真值类型 R/G/T/E<select id="f_group"><option value="">全部</option></select></label>
  <label>阈值<select id="f_th"><option value="0.5">0.5</option><option value="0.75">0.75</option><option value="0.9">0.9</option></select></label>
  <label>命中组合(编辑图 T/P/C)<select id="f_pattern"><option value="">全部</option></select></label>
  <label>标签/互补性<select id="f_tag"><option value="">全部</option></select></label>
  <label>搜索 sample_id / source<input id="f_search" type="search" placeholder="sample id / source"/></label>
  <span class="count" id="count"></span>
</div>
<main id="main"></main>
<script>
const DATA = __DATA__;
const SUMMARY = __SUMMARY__;
function esc(x){return String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function fmt(v,d=3){return (v===null||v===undefined||Number.isNaN(Number(v)))?'N/A':Number(v).toFixed(d);}
function pct(v){return (v===null||v===undefined)?'N/A':(100*Number(v)).toFixed(1)+'%';}
function imgTag(src,cap){ if(!src) return ''; return `<div class="thumb"><img loading="lazy" src="${esc(src)}"><span class="cap">${esc(cap)}</span></div>`; }
function candTable(cands){
  if(!cands||!cands.length) return '<div class="small">无高响应候选</div>';
  return `<table class="m"><tr><th>ID</th><th>bbox</th><th>来源</th><th>区域响应</th><th>面积占比</th><th>高响应像素</th><th>排序分</th></tr>`+
   cands.map(c=>`<tr><td>${esc(c.candidate_id)}</td><td>[${(c.bbox_normalized_1000||[]).join(', ')}]</td><td>${esc((c.sources||[]).join('/'))}</td><td>${fmt(c.mean_response)}</td><td>${fmt(c.area_fraction,4)}</td><td>${esc(c.high_response_pixels)}</td><td>${fmt(c.rank_score)}</td></tr>`).join('')+`</table>`;
}
function fillSelect(id, values){
  const sel=document.getElementById(id);
  for(const v of values){const o=document.createElement('option');o.value=v;o.textContent=v;sel.appendChild(o);}
}
const dsVals=[...new Set(DATA.map(d=>d.dataset))].sort();
const grpVals=[...new Set(DATA.map(d=>d.truth_group||'CORD/NA'))].sort();
const patVals=[...new Set(DATA.map(d=>d.hit_pattern))].sort();
const tagVals=[...new Set(DATA.flatMap(d=>d.tags||[]))].sort();
fillSelect('f_dataset',dsVals);fillSelect('f_group',grpVals);fillSelect('f_pattern',patVals);fillSelect('f_tag',tagVals);
function metricTable(d,th){
  let rows='';
  for(const m of ['TruFor','PIM','CAT-Net']){
    const x=((d.metrics||{})[th]||{})[m]||{};
    rows+=`<tr><td>${m}</td><td>${x.has_high?'是':'否'}</td><td>${x.hit?'<b>命中</b>':'漏检'}</td><td>${fmt(x.iou_bbox,3)}</td><td>${fmt(x.mask_coverage,3)}</td><td>${fmt(x.pixel_iou,3)}</td><td>${fmt(x.pixel_f1,3)}</td><td>${esc(x.tp??'-')} / ${esc(x.fp??'-')} / ${esc(x.fn??'-')}</td><td>${pct(x.high_fraction)}</td><td>${fmt(x.high_fraction_in_mask,3)}</td><td>${fmt(x.peak,4)}</td></tr>`;
  }
  return `<table class="m"><tr><th>方法</th><th>高响应</th><th>bbox hit</th><th>bbox IoU</th><th>mask覆盖</th><th>像素IoU</th><th>像素F1</th><th>TP/FP/FN</th><th>高响应面积</th><th>mask内高响应占比</th><th>peak</th></tr>${rows}</table>`;
}
function renderTiles(){
  const m=SUMMARY.methods||{};
  const cost=SUMMARY.cost||{};
  const tiles=[];
  for(const name of ['TruFor','PIM','CAT-Net']){
    const x=m[name]||{};
    tiles.push(`<div class="tile"><b>${name}</b><span>编辑图hit ${x.edited?.hit_n??'-'}/${x.edited?.n??'-'} (${pct(x.edited?.hit_rate)})<br>像素macro IoU / F1 ${fmt(x.edited?.macro_pixel_iou)} / ${fmt(x.edited?.macro_pixel_f1)}<br>未编辑图有高响应 ${x.unedited?.any_high_n??'-'}/${x.unedited?.n??'-'} (${pct(x.unedited?.any_high_rate)})<br>单图 ${fmt(cost[name]?.inference_s_mean??cost[name]?.elapsed_mean_s,3)}s · VRAM峰值 ${fmt(cost[name]?.peak_vram_mb??cost[name]?.nvidia_smi_peak_used_mb,0)}MB</span></div>`);
  }
  const c=SUMMARY.complementarity?.edited_31||{};
  tiles.push(`<div class="tile"><b>专家互补（编辑31）</b><span>TruFor&PIM 均漏但 CAT 命中：<b>${c.existing_both_miss_cat_hit_n??'-'}</b><br>现有专家命中但 CAT 漏：${c.existing_at_least_one_hit_cat_miss_n??'-'}<br>三者均命中：${c.all_three_hit_n??'-'} · 三者均失败：${c.all_three_miss_n??'-'}</span></div>`);
  const u=SUMMARY.complementarity?.unedited_15||{};
  tiles.push(`<div class="tile"><b>未编辑图新增误响应</b><span>CAT 有高响应 0.5/0.75/0.9：${u['0.5']?.catnet_any_high_n??'-'} / ${u['0.75']?.catnet_any_high_n??'-'} / ${u['0.9']?.catnet_any_high_n??'-'}<br>CAT独有高响应 0.5：${u['0.5']?.catnet_unique_any_high_n??'-'} · 额外FP像素图：${u['0.5']?.catnet_added_false_images_n??'-'}</span></div>`);
  document.getElementById('tiles').innerHTML=tiles.join('');
}
function render(){
  const fd=document.getElementById('f_dataset').value;
  const fg=document.getElementById('f_group').value;
  const fth=document.getElementById('f_th').value;
  const fp=document.getElementById('f_pattern').value;
  const ft=document.getElementById('f_tag').value;
  const fs=document.getElementById('f_search').value.trim().toLowerCase();
  const main=document.getElementById('main'); main.innerHTML='';
  let shown=0;
  for(const d of DATA){
    const g=d.truth_group||'CORD/NA';
    if(fd && d.dataset!==fd) continue;
    if(fg && g!==fg) continue;
    if(fp && d.hit_pattern!==fp) continue;
    if(ft && !(d.tags||[]).includes(ft)) continue;
    if(fs && !(String(d.sample_id).toLowerCase().includes(fs)||String(d.source_id||'').toLowerCase().includes(fs))) continue;
    shown++;
    const el=document.createElement('details'); el.className='sample';
    const tagHtml=(d.tags||[]).map(t=>`<span class="tag ${t==='all_three_miss'||t.includes('cat_miss')?'bad':t.includes('cat_hit')||t==='all_three_hit'?'ok':'warn'}">${esc(t)}</span>`).join('');
    el.innerHTML=`<summary>
      <span class="sid">${esc(d.sample_id)}</span>
      <span class="tag dataset">${esc(d.dataset)}</span>
      <span class="tag">${esc(g)} 真值:${esc(d.truth_label||'-')}/${esc(d.truth_local||'-')}</span>
      <span class="tag">mask=${esc(d.mask_kind||'-')} ratio=${fmt(d.mask_ratio,4)}</span>
      <span class="tag">命中组合 ${esc(d.hit_pattern)}</span>
      ${tagHtml}
      <span class="small">${esc(d.notes||'')}</span>
    </summary>
    <div class="body">
      <div class="grid">
        <div class="panel"><h3>原图 / GT 掩码 / 叠加</h3>
          <div class="thumbs">${imgTag(d.images.original,'原图')}${imgTag(d.images.mask,'GT掩码')}${imgTag(d.images.overlay,'叠加')}</div>
          <div class="kv small">${esc(d.notes||'')} · ${d.width}×${d.height} · source_id=${esc(d.source_id)}</div>
        </div>
        <div class="panel"><h3>定位指标（阈值=${esc(fth)}；同一口径对照）</h3>
          ${metricTable(d,fth)}
          <div class="kv small">bbox hit = map≥阈值并集bbox 与真值mask bbox IoU≥0.1（§14.112/§14.171 口径）；像素IoU/F1按原图分辨率vs GT掩码；CORD 无GT不计算IoU/hit。CAT-Net 无图级分数，peak 不当作图级篡改概率。</div>
        </div>
        <div class="panel"><h3>TruFor：异常图 / 可靠性图 / 候选</h3>
          <div class="thumbs">${imgTag(d.images.trufor_anomaly,'TruFor异常图')}${imgTag(d.images.trufor_reliability,'TruFor可靠性图')}${imgTag(d.images.B_candidates,'TruFor候选')}</div>
          <div class="kv"><b>score</b> ${fmt(d.B.score,4)} · <b>decision</b> ${esc(d.B.local_decision||'-')} · <b>strong</b> ${esc(d.B.strong_candidate)} · <b>basis</b> ${esc(d.B.strength_basis||'')}</div>
          ${candTable(d.B.candidates)}
        </div>
        <div class="panel"><h3>PIM：响应图 / 候选（无图级分数）</h3>
          <div class="thumbs">${imgTag(d.images.pim_response,'PIM响应图')}${imgTag(d.images.C_candidates,'PIM候选')}</div>
          <div class="kv"><b>peak</b> ${fmt(d.C.peak,4)} · <b>high_fraction(0.5)</b> ${pct(d.C.high_fraction)} · <b>threshold diag</b> <span class="small">${esc(JSON.stringify(d.C.threshold_diagnostics||{}))}</span></div>
          ${candTable(d.C.candidates)}
        </div>
        <div class="panel"><h3>CAT-Net：响应热图 / 0.5二值掩码 / 候选（无官方图级分数）</h3>
          <div class="thumbs">${imgTag(d.images.catnet_heatmap,'CAT-Net响应热图')}${imgTag(d.images.catnet_mask,'CAT-Net 0.5掩码')}${imgTag(d.images.CAT_candidates,'CAT候选')}</div>
          <div class="kv"><b>peak</b> ${fmt(d.CAT.stats?.anomaly_peak,4)} · <b>mean</b> ${fmt(d.CAT.stats?.anomaly_mean,4)} · <b>high_fraction(0.5)</b> ${pct(d.CAT.stats?.high_response_fraction)} · <b>raw_shape</b> ${esc((d.CAT.stats?.raw_shape||[]).join('×'))} · <b>padded</b> ${esc((d.CAT.stats?.padded_input_shape||[]).join('×'))}</div>
          <div class="kv small"><b>thresholds</b> ${esc(JSON.stringify(d.CAT.threshold_diagnostics||{}))}</div>
          <div class="kv small"><b>pre</b> ${fmt(d.CAT.preprocess_s,3)}s · <b>inf</b> ${fmt(d.CAT.inference_s,3)}s · <b>post</b> ${fmt(d.CAT.postprocess_s,3)}s · <b>total</b> ${fmt(d.CAT.elapsed_s,3)}s · <b>CUDA peak alloc/reserved</b> ${fmt(d.CAT.cuda_peak_allocated_mb,1)}/${fmt(d.CAT.cuda_peak_reserved_mb,1)}MB</div>
          ${candTable(d.CAT.candidates)}
        </div>
      </div>
    </div>`;
    main.appendChild(el);
  }
  document.getElementById('count').textContent=`显示 ${shown} / ${DATA.length} 样本`;
}
renderTiles();
for(const id of ['f_dataset','f_group','f_th','f_pattern','f_tag','f_search']){
  document.getElementById(id).addEventListener('input',render);
  document.getElementById(id).addEventListener('change',render);
}
render();
</script>
</body>
</html>'''


if __name__ == "__main__":
    raise SystemExit(main())
