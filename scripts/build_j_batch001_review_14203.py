#!/usr/bin/env python3
"""§14.203 build lightweight batch001 (20-image) J FakeShield review page:
original image + GT overlay/mask + DTG + raw DTE answer + predicted mask/overlay
+ localization answer + F/G/H/I side-by-side. Reuses original seven-group
workbench images/GT via relative paths; no original workbench modification."""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J

SEVEN_REL = "../../benchmark2000_formal_14200/review/workbench"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()


def make_overlay(img_path, mask_path, out_path):
    base = Image.open(img_path).convert("RGB")
    mask = Image.open(mask_path).convert("L")
    if mask.size != base.size:
        mask = mask.resize(base.size, Image.NEAREST)
    arr = np.asarray(base).astype(np.float32)
    m = (np.asarray(mask) > 0)
    red = np.array([255.0, 32.0, 32.0], dtype=np.float32)
    arr[m] = arr[m] * 0.45 + red * 0.55
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, format="JPEG", quality=86)


def main():
    J.ensure_dirs()
    (J.REVIEW / "data").mkdir(parents=True, exist_ok=True)
    truth = J.load_truth_dict()
    manifest = J.jload(J.batch_manifest_path(1), {}) or {}
    samples = manifest.get("samples") or []
    det = {r["sample_id"]: r for r in (J.jload(J.det_batch_dir(1) / "records.json", []) or [])}
    loc = {r["sample_id"]: r for r in (J.jload(J.loc_batch_dir(1) / "records.json", []) or [])}
    i_rows = {r["sample_id"]: r for r in (J.jload(J.I_ANALYSIS / "per_image_comparison.json", []) or [])}
    ag_rows = {}
    for r in (J.jload(J.AG_ANALYSIS / "per_image_long.json", []) or []):
        if r.get("group") in ("F_fast", "G_auto_deep") and r.get("sample_id") in {s["sample_id"] for s in samples}:
            ag_rows[(r["group"], r["sample_id"])] = r
    missing = []; cards = []
    for s in samples:
        sid = s["sample_id"]; t = truth.get(sid) or {}
        dr = det.get(sid) or {}; lr = loc.get(sid) or {}
        ir = i_rows.get(sid) or {}
        old_wb = J.AG_REVIEW
        img_rel = f"{SEVEN_REL}/assets/images/{sid}.jpg"
        thumb_rel = f"{SEVEN_REL}/assets/thumbs/{sid}.jpg"
        if not (J.AG_REVIEW / f"assets/images/{sid}.jpg").exists(): missing.append(f"orig_image:{sid}")
        if not (J.AG_REVIEW / f"assets/thumbs/{sid}.jpg").exists(): missing.append(f"thumb:{sid}")
        gt_mask_rel = gt_ov_rel = None
        if t.get("mask_rel"):
            if (J.AG_REVIEW / f"assets/masks/{sid}.png").exists():
                gt_mask_rel = f"{SEVEN_REL}/assets/masks/{sid}.png"
            else: missing.append(f"gt_mask:{sid}")
            if (J.AG_REVIEW / f"assets/overlays/{sid}.jpg").exists():
                gt_ov_rel = f"{SEVEN_REL}/assets/overlays/{sid}.jpg"
            else: missing.append(f"gt_overlay:{sid}")
        pred_mask_rel = pred_ov_rel = None
        mp = lr.get("pred_mask_path")
        if mp and (J.ROOT / mp).exists():
            pred_mask_rel = "../" + "/".join(Path(mp).parts[-3:])  # localization/masks/<sid>.png relative to review_j
            # build overlay for valid/empty masks
            ov = J.OVERLAYS / f"{sid}.jpg"
            try:
                make_overlay(J.DATA / t["image"], J.ROOT / mp, ov)
                pred_ov_rel = f"../localization/overlays/{sid}.jpg"
            except Exception as exc:
                missing.append(f"pred_overlay_build:{sid}:{exc}")
        frow = ag_rows.get(("F_fast", sid), {}); grow = ag_rows.get(("G_auto_deep", sid), {})
        item = {
            "sample_id": sid, "batch": 1, "order": s["order"], "global_index": s["global_index"],
            "truth": {k: t.get(k) for k in ("dataset", "module", "truth_group", "truth_overall", "truth_local",
                                            "content_class", "content_label", "edit_method", "generator",
                                            "mask_kind", "mask_area_ratio", "history_unseen_dataset")},
            "image_rel": img_rel, "thumb_rel": thumb_rel, "gt_mask_rel": gt_mask_rel, "gt_overlay_rel": gt_ov_rel,
            "pred_mask_rel": pred_mask_rel, "pred_overlay_rel": pred_ov_rel,
            "dtg": dr.get("dtg"), "actual_question": dr.get("actual_question"), "dte_raw_output": dr.get("raw_output"),
            "dte_parsed": dr.get("parsed"), "dte_route": dr.get("route"), "dte_explanation_proxy": dr.get("explanation_proxy"),
            "dte_diagnostics": dr.get("diagnostics"), "dte_seed": dr.get("seed"),
            "dte_elapsed_s": dr.get("elapsed_s"), "dte_token_count": dr.get("generated_token_count"),
            "dte_peak_vram_reserved_gb": dr.get("peak_vram_reserved_gb"),
            "loc_status": lr.get("status"), "loc_question": lr.get("question"), "loc_question_seed": lr.get("question_seed"),
            "loc_input_description": lr.get("localization_input_description"),
            "loc_raw_output": lr.get("raw_output"), "loc_seg_count": lr.get("seg_count"),
            "loc_pred_masks_n": lr.get("pred_masks_n"), "loc_pred_area_ratio": lr.get("pred_area_ratio"),
            "loc_pred_bbox_norm_1000": lr.get("pred_bbox_norm_1000"), "loc_elapsed_s": lr.get("elapsed_s"),
            "loc_peak_vram_reserved_gb": lr.get("peak_vram_reserved_gb"), "loc_error": lr.get("error"),
            "loc_input_size_wh": lr.get("input_image_size_wh"), "loc_mask_size_wh": lr.get("pred_mask_size_wh"),
            "F_fast": {"formal_overall": ir.get("F_fast__formal_overall"), "raw_overall": ir.get("F_fast__raw_overall"),
                       "report_text": frow.get("report_text")},
            "G_auto_deep": {"formal_overall": ir.get("G_auto_deep__formal_overall"),
                            "formal_local": ir.get("G_auto_deep__formal_local"),
                            "raw_overall": ir.get("G_auto_deep__raw_overall"),
                            "report_text": grow.get("report_text"), "synthesis_text": grow.get("synthesis_text")},
            "H_qwen": {"formal_overall": ir.get("H_qwen__formal_overall"), "formal_local": ir.get("H_qwen__formal_local"),
                       "report": ir.get("H_report"), "output_raw": ir.get("H_output_raw")},
            "I_fakevlm": {"formal_overall": ir.get("I_fakevlm__formal_overall"),
                          "sens_label": ir.get("I_sens_label"), "outcome_category": ir.get("I_outcome_category"),
                          "response_official": ir.get("I_response_official"),
                          "generated_text": ir.get("I_generated_text")},
            "other_groups": {g: {"formal_overall": ir.get(f"{g}__formal_overall"),
                                 "formal_local": ir.get(f"{g}__formal_local")}
                             for g in ("A_probe", "B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple")},
        }
        cards.append(item)
    J.jwrite(J.REVIEW / "data/batch001_detail.json", {"generated_at": J.ts(), "n": len(cards), "samples": cards})
    rows_html = []
    for c in cards:
        sid = c["sample_id"]; t = c["truth"]; lr = c["loc_status"]
        def chip(v):
            v = "" if v is None else str(v)
            cl = "sf" if v in ("SYSTEM_FAILURE", "UNPARSEABLE") else ("warn" if v == "Uncertain" else "ok")
            return f'<span class="chip {cl}">{v or "—"}</span>'
        gal = f'<figure><a href="{c["image_rel"]}" target="_blank"><img loading="lazy" src="{c["image_rel"]}" alt="original"></a><figcaption>原始图片（复用原工作台）</figcaption></figure>'
        if c["gt_overlay_rel"]:
            gal += f'<figure><a href="{c["gt_overlay_rel"]}" target="_blank"><img loading="lazy" src="{c["gt_overlay_rel"]}"></a><figcaption>GT掩码叠加</figcaption></figure>'
        if c["gt_mask_rel"]:
            gal += f'<figure><a href="{c["gt_mask_rel"]}" target="_blank"><img loading="lazy" src="{c["gt_mask_rel"]}"></a><figcaption>GT掩码</figcaption></figure>'
        if c["pred_mask_rel"]:
            gal += f'<figure><a href="{c["pred_mask_rel"]}" target="_blank"><img loading="lazy" src="{c["pred_mask_rel"]}"></a><figcaption>J FakeShield预测掩码 ({c["loc_mask_size_wh"]})</figcaption></figure>'
        if c["pred_overlay_rel"]:
            gal += f'<figure><a href="{c["pred_overlay_rel"]}" target="_blank"><img loading="lazy" src="{c["pred_overlay_rel"]}"></a><figcaption>J预测掩码叠加</figcaption></figure>'
        dtg = c.get("dtg") or {}
        dp = c.get("dte_parsed") or {}; route = c.get("dte_route") or {}; ex = c.get("dte_explanation_proxy") or {}
        rows_html.append(f"""<section class="card" data-sid="{sid}" data-truth="{t.get('truth_overall')}" data-loc="{lr}" data-joverall="{dp.get('unified_overall')}">
<div class="head"><b>{sid}</b> · b1#{c['order']} · 真值 <b>{t.get('truth_overall')}</b> / <b>{t.get('truth_local')}</b> · {t.get('dataset')} · {t.get('module')} · {t.get('content_class')} · {t.get('edit_method')}</div>
<div class="chips">J总体{chip(dp.get('unified_overall'))} J文字局部{chip(dp.get('dte_local_text'))} J定位={chip(lr)} H{chip((c.get('H_qwen') or {}).get('formal_overall'))} F{chip((c.get('F_fast') or {}).get('formal_overall'))} G{chip((c.get('G_auto_deep') or {}).get('formal_overall'))} I{chip((c.get('I_fakevlm') or {}).get('formal_overall'))}</div>
<div class="gallery">{gal}</div>
<div class="grid2">
<div class="panel"><h3>DTG + 检测与解释 (DTE-FDM)</h3>
<p><b>DTG预测：</b>{dtg.get('label_name')} (label={dtg.get('label')}, probs={dtg.get('probs')})</p>
<p><b>实际输入问题：</b><code>{c.get('actual_question')}</code></p>
<p><b>解析：</b>{dp.get('unified_overall')} / {dp.get('dte_tamper_status')} · rule={dp.get('parse_rule')} · route={route.get('route_action')} · mismatch={route.get('route_mismatch_type')} · seed={c.get('dte_seed')} · tokens={c.get('dte_token_count')} · elapsed={c.get('dte_elapsed_s')}s</p>
<p><b>解释代理：</b>valid={ex.get('valid_explanation_rule')} label_only={ex.get('label_only_rule')} object={ex.get('object_terms_proxy')} spatial={ex.get('spatial_terms_proxy')} evidence={ex.get('evidence_terms_proxy')[:8]}</p>
<pre>{c.get('dte_raw_output')}</pre></div>
<div class="panel"><h3>局部定位 (MFLM)</h3>
<p><b>状态：</b>{lr} · question_seed={c.get('loc_question_seed')} · input_size={c.get('loc_input_size_wh')} · mask_size={c.get('loc_mask_size_wh')} · seg_count={c.get('loc_seg_count')} · pred_masks_n={c.get('loc_pred_masks_n')} · area_ratio={c.get('loc_pred_area_ratio')} · bbox1000={c.get('loc_pred_bbox_norm_1000')} · elapsed={c.get('loc_elapsed_s')}s · error={c.get('loc_error')}</p>
<p><b>定位问题：</b><code>{c.get('loc_question')}</code></p>
<p><b>输入DTE原始描述：</b><code>{c.get('loc_input_description')}</code></p>
<pre>{c.get('loc_raw_output')}</pre></div>
</div>
<div class="grid2">
<div class="panel"><h3>F / G / H / I 对照</h3>
<p><b>F快判：</b>{chip((c.get('F_fast') or {}).get('formal_overall'))} {str((c.get('F_fast') or {}).get('report_text'))[:700]}</p>
<p><b>G深判：</b>{chip((c.get('G_auto_deep') or {}).get('formal_overall'))}/{chip((c.get('G_auto_deep') or {}).get('formal_local'))} {str((c.get('G_auto_deep') or {}).get('report_text'))[:700]}</p>
<p><b>H裸Qwen：</b>{chip((c.get('H_qwen') or {}).get('formal_overall'))}/{chip((c.get('H_qwen') or {}).get('formal_local'))} {str((c.get('H_qwen') or {}).get('report'))[:700]}</p>
<p><b>I FakeVLM：</b>{chip((c.get('I_fakevlm') or {}).get('formal_overall'))} {str((c.get('I_fakevlm') or {}).get('generated_text'))[:700]}</p></div>
<div class="panel"><h3>其他组</h3><pre>{json.dumps(c.get('other_groups'), ensure_ascii=False, indent=1)}</pre></div>
</div></section>""")
    html = f"""<!doctype html><html lang="zh"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.203 J FakeShield batch001 首批20张验收审核页</title>
<style>body{{font-family:system-ui;margin:0;background:#f5f6f8;color:#1d2733}}header{{padding:12px 18px;background:#fff;border-bottom:1px solid #d9dee5;position:sticky;top:0;z-index:5}}h1{{font-size:18px;margin:0 0 4px}}.muted{{font-size:12px;color:#66717f}}.filters{{margin-top:6px;font-size:12px}}.filters select,input{{font-size:12px;padding:4px 6px}}.card{{background:#fff;border:1px solid #d9dee5;border-radius:8px;margin:12px 16px;padding:10px 12px}}.head{{font-size:13px;margin-bottom:6px}}.chips{{display:flex;gap:4px;flex-wrap:wrap;margin-bottom:6px}}.chip{{font-size:11px;border:1px solid #cfd6df;border-radius:3px;padding:1px 5px}}.chip.ok{{background:#e8f6ec}}.chip.warn{{background:#fff6df}}.chip.sf{{background:#e7e2f7}}.gallery{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:8px;margin:8px 0}}.gallery figure{{margin:0;border:1px solid #dfe4ea;border-radius:5px;padding:4px}}.gallery img{{width:100%;height:160px;object-fit:contain;background:#f0f2f5}}.gallery figcaption{{font-size:10px;text-align:center;color:#5a6572}}.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}@media(max-width:900px){{.grid2{{grid-template-columns:1fr}}}}.panel{{border:1px solid #dfe4ea;border-radius:6px;padding:6px 8px;font-size:12px}}h3{{font-size:13px;margin:4px 0}}pre{{white-space:pre-wrap;word-break:break-word;font-size:11px;background:#f7f9fb;border:1px solid #e7ebf0;border-radius:4px;padding:6px;max-height:260px;overflow:auto}}code{{font-size:11px;word-break:break-word}}</style></head><body>
<header><h1>§14.203 J FakeShield batch001 首批20张工程验收审核页</h1>
<div class="muted">展示原图、GT掩码/叠加、DTG、FakeShield原始回答、预测掩码/叠加、定位回答及 F/G/H/I 并列；图片/GT复用原七组工作台相对路径；自动结果非人工审核。</div>
<div class="filters">筛选：<select id="f_truth"><option value="">真值全部</option><option>Real</option><option>Fake</option></select>
<select id="f_loc"><option value="">定位状态全部</option><option>skipped_official_not_tampered</option><option>valid_nonempty_mask</option><option>empty_mask</option><option>no_seg_no_valid_seg</option><option>localization_inference_failed</option><option>postprocess_failed</option></select>
<select id="f_j"><option value="">J总体全部</option><option>Real</option><option>Fake</option><option>UNPARSEABLE</option></select>
<span id="cnt"></span></div></header>
<main id="cards">{''.join(rows_html)}</main>
<script>
const cards=[...document.querySelectorAll('.card')];
const ft=document.getElementById('f_truth'),fl=document.getElementById('f_loc'),fj=document.getElementById('f_j'),cnt=document.getElementById('cnt');
function apply(){{let n=0;for(const c of cards){{const ok=(!ft.value||c.dataset.truth===ft.value)&&(!fl.value||c.dataset.loc===fl.value)&&(!fj.value||c.dataset.joverall===fj.value);c.style.display=ok?'':'none';if(ok)n++;}}cnt.textContent='显示 '+n+'/'+cards.length;}}
[ft,fl,fj].forEach(e=>e.onchange=apply);apply();
</script></body></html>"""
    (J.REVIEW / "batch001.html").write_text(html, encoding="utf-8")
    J.jwrite(J.REVIEW / "batch001_meta.json", {
        "schema": "benchmark2000_j_batch001_review_14203/1", "generated_at": J.ts(),
        "n_samples": len(cards), "missing_refs": missing, "seven_group_workbench_base": SEVEN_REL,
        "note": "lightweight first-20 review page; original images/GT reused via relative paths; overlays for J masks generated under localization/overlays; automatic flags only",
    })
    print(json.dumps({"n_samples": len(cards), "missing_refs": len(missing), "missing": missing[:20],
                      "html": str(J.REVIEW / "batch001.html")}, ensure_ascii=False, indent=1))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
