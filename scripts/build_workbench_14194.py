#!/usr/bin/env python3
"""§14.194 build standalone relative-path review workbench (HTML + assets)."""
from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import review_14194_common as C  # noqa: E402
from scripts.analyze_fp60_14194 import FP_IDS, POS_IDS, POS_NOTES  # noqa: E402

OUT = C.OUT
ASSETS = OUT / "workbench_14194_assets"

ABSTENTION_IDS = [
    "60_A1Fix|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",
    "80_B0|81a965c731e831c4655e",
    "80_B1|3ec3e624d6466fdbb052",
    "80_B0|ba0730606167d3fa6ad8",
    "60_A1Fix|genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95",
    "80_B1|3a0c3df5995babd37357",
    "60_A0|autosplice__55762__edited",
    "60_A0|eb_gen_026_bird__edited",
    "80_B0|fdd6f06bf661b6b9c3e4",
    "60_A0|autosplice__44747__authentic",
    "80_B0|8f4d24a2978eca6e9c6c",
    "60_A1Fix|eb_gen_024_cat__original",
]
FACE_DOC_IDS = [
    ("46335ce8308880218dd4", "face", "FFHQ-FM-GAN 3108：B0 Real/Not tampered → B1 Fake/Tampered，典型人脸领域改善。"),
    ("26d2a7d1e34b48afe9fc", "face", "FFHQ-FM-GAN 39674：B0 Real/Not → B1 Fake/Tampered，新增正确。"),
    ("d65c4d2827e6735fec67", "face", "FFHQ-FM-Diffusion 21781：TruFor/PIM命中但两臂均Real/Not tampered，强证据未采纳失败。"),
    ("1a4ee05b9cc22fbf8fff", "face", "FFHQ-FM-GAN 41624：两臂均Real/Not tampered，专家无命中失败。"),
    ("b0b0e12a9c309b4da2cd", "face", "FFHQ-FM-Diffusion 54652：Real/Not tampered，B0 Uncertain/Not → B1 Real/Not，合理拒答改善。"),
    ("779d011aa66b4a08b65e", "document", "AIForge-Doc-v2 wildreceipt：B0 Real/Not → B1 Fake/Tampered，文档典型改善（TruFor命中）。"),
    ("3ff4b93e53f580a90b45", "document", "DocTamper SCD_000016343：TruFor/PIM命中仍未采纳，两臂Real/Not失败。"),
    ("7a272a2256dbb7023fdc", "document", "AIForge-Doc-v2 wildreceipt：两臂Fake/Tampered正确；B0旧ledger证据检查failed，B1 hotfix运行时pass。"),
    ("163d58d9ec501ba3ddf0", "document", "DocTamper SCD_000006825：PIM命中但两臂Real/Not失败，文档定位/采纳弱项。"),
    ("d721a0f013541a565768", "document", "DocTamper SCD_000006618：TruFor/PIM/CAT命中，两臂Fake/Tampered正确。"),
]
SUGGEST_BY_CAUSE = {
    "A": "专家未定位真实编辑区：不应要求控制器改标签；记录域缺口，后续换/补专家或SFT域能力，生成阶段不把专家无响应当阴性证明。",
    "B": "专家高响应但可靠性/定位不足：校准非强候选采纳阈值，明确何时需要PIM/视觉复核；保留拒绝非强候选的谨慎，但避免强候选误拒。",
    "C": "候选提取/投递丢失：核查/修复投递结构；本15张未发现投递丢失（top候选与独立一致）。",
    "D": "模型收到有效证据却因肉眼未见编辑否决：提示/SFT校准强证据与视觉关系，不以“无可见痕迹”单独排除可靠专家证据。",
    "E": "模型用缺少支持的自然纹理/光照/反光解释排除异常：提示/SFT反证约束，要求具体同区结构证据与可核验位置形状。",
    "F": "存在PIM复核机会但未调用：研究PIM路由/价值门控，在TruFor非强高响应或边界处主动复核；历史缓存不代表必改判。",
    "G": "双专家有效同区支持未采纳：提示/SFT校准同区证据采纳与强档口径，勿把PIM无可靠性误读为高可靠性。",
    "H": "全局证据干扰局部：强化总体/局部独立判断的提示与示例，避免PROBE低分抵消局部强证据。",
    "I": "控制器反馈/预算/结案流程改变判断：核查反馈时机与权限；本轮未发现由正确改错误，但LAST CHECK触发补测后存在过度采纳风险。",
    "J": "当前证据下合理弃权：保留该边界/弃权，不以GT倒推模型必有错；针对性改善证据覆盖。",
    "K": "其他：自然结构/整图生成伪影/水印/反光被误作局部编辑或测量状态混淆；按具体失败说明做提示/SFT与校验校准。",
}


def _safe_image(path, max_side=900):
    try:
        if not path or not Path(path).exists():
            return None
        im = Image.open(path)
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        elif im.mode == "L":
            im = im.convert("RGB")
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side))
        return im
    except Exception:
        return None


def _placeholder(text, size=(360, 240)):
    im = Image.new("RGB", size, (36, 32, 32))
    dr = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    dr.multiline_text((16, 16), text, fill=(230, 190, 180), font=font, spacing=4)
    return im


def _save(im, name, max_side=1000):
    if im is None:
        return None
    im = im.copy()
    im.thumbnail((min(max_side, 420), min(max_side, 420)))
    path = ASSETS / name
    im.save(path, quality=72)
    return f"workbench_14194_assets/{name}"


def _overlay_mask(img, mask_path, alpha=0.42):
    try:
        mk = Image.open(mask_path).convert("L").resize(img.size, Image.NEAREST)
        arr = np.asarray(img).astype(float)
        m = np.asarray(mk) > 0
        arr[..., 0][m] = arr[..., 0][m] * (1 - alpha) + 255 * alpha
        arr[..., 1][m] *= (1 - alpha)
        arr[..., 2][m] *= (1 - alpha)
        return Image.fromarray(arr.astype("uint8"))
    except Exception:
        return None


def _draw_boxes(img, regions=None, cands=None, pim_cands=None):
    im = img.copy()
    dr = ImageDraw.Draw(im)
    w, h = im.size
    def box(b, color, label):
        try:
            y0, x0, y1, x1 = [float(v) for v in b]
        except Exception:
            return
        px0, py0 = x0 / 1000 * w, y0 / 1000 * h
        px1, py1 = x1 / 1000 * w, y1 / 1000 * h
        dr.rectangle([px0, py0, px1, py1], outline=color, width=3)
        if label:
            dr.text((px0 + 3, py0 + 3), label, fill=color)
    for i, r in enumerate(regions or []):
        if isinstance(r, dict) and r.get("bbox"):
            box(r["bbox"], (255, 40, 40), f"model region {i+1}")
    for c in (cands or [])[:4]:
        if c.get("bbox_normalized_1000"):
            cid = c.get("candidate_id", "")
            resp = c.get("mean_response")
            rel = c.get("reliability")
            lab = f"TruFor {cid} {resp:.2f}" if isinstance(resp, (int, float)) else f"TruFor {cid}"
            if isinstance(rel, (int, float)):
                lab += f"/{rel:.2f}"
            box(c["bbox_normalized_1000"], (255, 190, 30), lab)
    for c in (pim_cands or [])[:2]:
        if c.get("bbox_normalized_1000"):
            resp = c.get("mean_response")
            lab = f"PIM {c.get('candidate_id','')} {resp:.2f}" if isinstance(resp, (int, float)) else f"PIM {c.get('candidate_id','')}"
            box(c["bbox_normalized_1000"], (40, 210, 255), lab)
    return im


def _crop_region(img, sample, bbox):
    try:
        if bbox:
            y0, x0, y1, x1 = [float(v) for v in bbox]
            w, h = img.size
            px0, py0 = max(0, int(x0 / 1000 * w) - 8), max(0, int(y0 / 1000 * h) - 8)
            px1, py1 = min(w, int(x1 / 1000 * w) + 8), min(h, int(y1 / 1000 * h) + 8)
            if px1 - px0 > 10 and py1 - py0 > 10:
                return img.crop((px0, py0, px1, py1))
        if sample and sample.get("mask_path") and Path(sample["mask_path"]).exists():
            md = C.mask_data(sample)
            if md:
                width, height, mask, tb = md
                y0, x0, y1, x1 = tb
                return img.crop((max(0, x0 - 10), max(0, y0 - 10), min(width, x1 + 10), min(height, y1 + 10)))
    except Exception:
        pass
    return None


def _find_artifact(arts, suffix):
    for k, v in (arts or {}).items():
        if str(k).endswith(suffix):
            p = Path(v)
            if not p.is_absolute():
                p = ROOT / p
            if p.exists():
                return p
    return None


def _trace_artifacts(trace):
    out = {}
    for tok in trace.get("evidence_chain") or []:
        src = tok.get("source")
        key = "trufor" if src == "trufor_expert" else ("pim" if src == "pim_expert" else None)
        if not key:
            continue
        arts = {}
        for item in tok.get("artifact_display_map") or []:
            if isinstance(item, dict):
                arts[item.get("visible") or ""] = item.get("actual")
        out[key] = arts
    return out


def _cand_rows_from_token(tok, rec, sample=None):
    ea = (rec.get("evidence_audit") or {}) if rec else {}
    smap = {c.get("candidate_id"): (c.get("strong_candidate"), c.get("strength_basis"))
            for c in ea.get("candidates") or []}
    rows = []
    for c in (tok or {}).get("candidate_regions") or []:
        cid = c.get("candidate_id")
        sb = smap.get(cid)
        row = {"candidate_id": cid, "sources": c.get("sources"),
               "bbox": c.get("bbox_normalized_1000"),
               "mean_response": c.get("mean_response"), "reliability": c.get("reliability"),
               "area_fraction": c.get("area_fraction"),
               "strong_candidate": sb[0] if sb else c.get("strong_candidate"),
               "strength_basis": sb[1] if sb else c.get("strength_basis")}
        if sample and sample.get("mask_path"):
            row["gt"] = C.bbox_stats(c.get("bbox_normalized_1000"), sample)
        rows.append(row)
    return rows


def _cand_rows_from_expert(name, rec, sample=None):
    x = (rec or {}).get(name) or {}
    rows = []
    for c in x.get("candidates") or []:
        row = {"candidate_id": c.get("candidate_id"), "sources": c.get("sources"),
               "bbox": c.get("bbox_normalized_1000"),
               "mean_response": c.get("mean_response"), "reliability": c.get("reliability"),
               "area_fraction": c.get("area_fraction"),
               "strong_candidate": c.get("strong_candidate"),
               "strength_basis": c.get("strength_basis") or c.get("strong_basis"),
               "reliability_source": c.get("reliability_source")}
        if sample and sample.get("mask_path"):
            row["gt"] = C.bbox_stats(c.get("bbox_normalized_1000"), sample)
        rows.append(row)
    return rows


def _fmt_candidate_table(rows, is_pim=False):
    if not rows:
        return '<div class="muted">无候选（或未调用/无独立测量）</div>'
    h = ['<table class="cand"><tr><th>id</th><th>来源</th><th>bbox(Y0,X0,Y1,X1/1000)</th><th>响应</th><th>可靠性</th><th>strong</th><th>area</th><th>GT maskIoU / bboxIoU / 覆盖</th></tr>']
    for r in rows:
        gt = r.get("gt") or {}
        gtxt = "—"
        if gt:
            gtxt = f"{gt.get('mask_iou_gt')} / {gt.get('bbox_iou_gt')} / {gt.get('gt_coverage_inside_bbox')}" + (" <b>hit</b>" if gt.get("hit_iou_bbox_ge_0.1") else "")
        h.append("<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in [
            r.get("candidate_id"), "/".join(r.get("sources") or []) or "—",
            r.get("bbox"), r.get("mean_response"),
            r.get("reliability") if not is_pim or r.get("reliability") is not None else "None(PIM无可靠性图)",
            r.get("strong_candidate"), r.get("area_fraction"), gtxt]) + "</tr>")
    h.append("</table>")
    return "".join(h)


def _conv_html(trace):
    msgs = C.parse_messages(trace)
    parts = []
    for i, m in enumerate(msgs):
        role = m["role"] or "?"
        text = m["text"] or ""
        imgs = m.get("images") or []
        vis = "".join(f'<div class="muted">[image attachment] {html.escape(str(x))}</div>' for x in imgs)
        parts.append(f'<div class="msg {role}"><div class="mrole">#{i} {role}</div><pre>{html.escape(text)}</pre>{vis}</div>')
    return "".join(parts)


def _load_all():
    a0, a1 = C.load_60_records()
    b0 = C.load_arm80("B0_main")
    b1 = C.load_arm80("B1_A1Fix")
    truth80 = C.load_truth()
    truth60 = {s["sample_id"]: s for s in json.load(open(
        C.ORIG60 / "manifests/samples_60_original.json"))["samples"]}
    experts = C.load_experts80()
    return {"a0": a0, "a1": a1, "b0": b0, "b1": b1,
            "truth60": truth60, "truth80": truth80, "experts": experts}


def main():
    if ASSETS.exists():
        shutil.rmtree(ASSETS)
    ASSETS.mkdir(parents=True)
    data = _load_all()
    nat = json.load(open(OUT / "analysis/natural15_analysis.json"))
    nat_by = {x["sample_id"]: x for x in nat["images"]}
    fp = json.load(open(OUT / "analysis/fp60_analysis.json"))
    fp_by = {x["sample_id"]: x for x in fp["fp_cases"]}
    abst = json.load(open(OUT / "analysis/abstention_classification.json"))
    abst_by_key = {f"{r['arm']}|{r['sample_id']}": r for r in abst["rows"]}
    cards = []
    idx = [0]

    def build_card(card):
        idx[0] += 1
        cid = f"c{idx[0]:02d}"
        group = card["group"]
        sid = card["sample_id"]
        sample = card["sample"]
        arm_specs = card["arms"]  # [(key,label,rec)]
        base_img = _safe_image(sample.get("path"), 1200)
        if base_img is None:
            base_img = _placeholder("original image unavailable")
        # base assets
        orig_rel = _save(base_img, f"{cid}_orig.jpg", 900)
        mask_path = sample.get("mask_path")
        mask_img = _safe_image(mask_path, 900) if mask_path and Path(mask_path).exists() else None
        if mask_img is not None:
            mask_rel = _save(mask_img, f"{cid}_gt_mask.jpg", 700)
            gt_overlay = _overlay_mask(base_img, mask_path)
            gtov_rel = _save(gt_overlay, f"{cid}_gt_overlay.jpg", 900)
        else:
            mask_rel = _save(_placeholder("no GT mask (unedited / whole-image sample)", (420, 280)), f"{cid}_gt_mask_ph.jpg", 700)
            gtov_rel = _save(_placeholder("GT overlay N/A (Not tampered)", (420, 280)), f"{cid}_gt_overlay_ph.jpg", 900)
        # arm assets, reports, candidates
        arm_html = []
        arm_img_rows = []
        for key, label, rec in arm_specs:
            trace = C.trace_for(rec)
            fv = trace.get("final_verdict") or {}
            tokens = {tok.get("source"): tok for tok in (trace.get("evidence_chain") or [])}
            tr_tok = tokens.get("trufor_expert")
            pim_tok = tokens.get("pim_expert")
            arts = _trace_artifacts(trace)
            # maps
            if tr_tok is not None:
                an_path = _find_artifact(arts.get("trufor"), "/anomaly_map.png")
                rel_path = _find_artifact(arts.get("trufor"), "/reliability_map.png")
                crop_path = _find_artifact(arts.get("trufor"), "/original_crop.png")
            else:
                an_path = rel_path = crop_path = None
            # for 80, fallback to independent maps also when actual token artifact absent (mark offline)
            if card.get("expert_records") is not None and card.get("use_offline_experts"):
                er = card["expert_records"]
                trx = (er.get("trufor") or {}).get(sid) or {}
                trx = trx.get("trufor") or {}
                pmx = (er.get("pim") or {}).get(sid) or {}
                pmx = pmx.get("pim") or {}
                if tr_tok is not None:
                    an_path = an_path or (ROOT / trx.get("anomaly_map_png")) if trx.get("anomaly_map_png") else an_path
                    rel_path = rel_path or (ROOT / trx.get("reliability_map_png")) if trx.get("reliability_map_png") else rel_path
                pim_map_path = (ROOT / pmx.get("response_map_png")) if pmx.get("response_map_png") else None
                tr_cands = _cand_rows_from_expert("trufor", er.get(sid), sample)
                pim_cands = _cand_rows_from_expert("pim", er.get(sid), sample)
                tr_actual = tr_tok is not None
                pim_actual = pim_tok is not None
                offline_pim_note = "离线独立冻结测量（本arm未调用）" if not pim_actual else "实际调用（与缓存同值）"
            else:
                pim_map_path = _find_artifact(arts.get("pim"), "/anomaly_map.png") if pim_tok else None
                tr_cands = _cand_rows_from_token(tr_tok, rec, sample) if tr_tok else []
                pim_cands = _cand_rows_from_token(pim_tok, rec, sample) if pim_tok else []
                tr_actual = tr_tok is not None
                pim_actual = pim_tok is not None
                offline_pim_note = "实际调用" if pim_actual else "未调用；离线PIM缓存见下表/说明"
            if an_path is None:
                an_path = trx.get("anomaly_map_png") if False else None
            an_rel = _save(_safe_image(an_path), f"{cid}_{key}_trufor_anomaly.jpg") if an_path and _safe_image(an_path) else _save(_placeholder("TruFor anomaly: not called / unavailable (model-visible map)", (420, 280)), f"{cid}_{key}_trufor_anomaly_ph.jpg")
            rel_rel = _save(_safe_image(rel_path), f"{cid}_{key}_trufor_reliability.jpg") if rel_path and _safe_image(rel_path) else _save(_placeholder("TruFor reliability: not called / unavailable", (420, 280)), f"{cid}_{key}_trufor_reliability_ph.jpg")
            # For 60 maps we saved model-visible panel; for 80 maps are heatmaps
            pim_rel = _save(_safe_image(pim_map_path), f"{cid}_{key}_pim_response.jpg") if pim_map_path and _safe_image(pim_map_path) else _save(_placeholder("PIM response: not called / no saved map", (420, 280)), f"{cid}_{key}_pim_response_ph.jpg")
            # crop
            top_box = None
            if tr_cands:
                top_box = tr_cands[0].get("bbox")
            if top_box is None and sample.get("mask_path"):
                md = C.mask_data(sample)
                if md:
                    width, height, mask, tb = md
                    top_box = [tb[0]/height*1000, tb[1]/width*1000, tb[2]/height*1000, tb[3]/width*1000]
            crop = _crop_region(base_img, sample, top_box)
            crop_rel = _save(crop, f"{cid}_{key}_crop.jpg", 700) if crop else _save(_placeholder("crop unavailable", (420, 280)), f"{cid}_{key}_crop_ph.jpg")
            # overlay candidates/model regions
            overlay = _draw_boxes(base_img, rec.get("suspicious_regions") or [],
                                  tr_cands, pim_cands if pim_actual else [])
            ov_rel = _save(overlay, f"{cid}_{key}_candidates.jpg", 900)
            # actual triggers/evidence
            ev_sources = [tok.get("source") for tok in trace.get("evidence_chain") or []]
            actual_called = []
            for s, lab in (("probe_dino_expert", "PROBE"), ("trufor_expert", "TruFor"), ("pim_expert", "PIM")):
                if s in ev_sources:
                    actual_called.append(lab)
            order = ">".join(rec.get("executed_order") or [])
            msgs = C.parse_messages(trace)
            lc_msgs = [m["text"] for m in msgs if m["role"] == "user" and m["text"].startswith("[System:") and "LAST CHECK" in m["text"]]
            summary = C.summarize_trace(trace, rec)
            lc_checks = rec.get("last_check_checks") or fv.get("last_check_checks") or []
            lc_kinds = [c.get("kind") for c in lc_checks if isinstance(c, dict)]
            # expert table
            table = _fmt_candidate_table(tr_cands, is_pim=False)
            pim_table = _fmt_candidate_table(pim_cands, is_pim=True)
            offline_pim_extra = ""
            if card.get("d1_pim") is not None and not pim_actual:
                d1 = card["d1_pim"]
                offline_pim_extra = (
                    f'<div class="offline-note">离线独立PIM缓存（D1_60，不在本会话调用）：potential={html.escape(str(d1.get("cache_pim_potential_value")))}；'
                    f'high_fraction={html.escape(str(d1.get("cache_pim_high_fraction")))}；peak={html.escape(str(d1.get("cache_pim_peak")))}；'
                    f'hits_mask={html.escape(str(d1.get("cache_pim_hits_true_mask")))}；high_in_mask={html.escape(str(d1.get("cache_pim_high_in_mask_fraction")))}</div>')
            elif card.get("use_offline_experts") and not pim_actual and card.get("expert_records"):
                offline_pim_extra = f'<div class="offline-note">{html.escape(offline_pim_note)}：上方PIM响应图与候选来自冻结独立测量；不能当作本会话实际调用。</div>'
            arm_img_rows.append(f'''<div class="armrow"><h4>{html.escape(label)} · verdict <span class="badge">{html.escape(str(rec.get('verdict')))} / {html.escape(str(rec.get('local_manipulation')))}</span> · order <code>{html.escape(order)}</code> · actual called: <span class="ok">{html.escape(", ".join(actual_called) or "—")}</span></h4>
<div class="imgs">
<figure><img src="{ov_rel}" loading="lazy"><figcaption>{html.escape(label)} candidate overlay（红=model suspicious_regions，黄=TruFor候选，蓝=PIM候选[仅实际调用时绘制]）</figcaption></figure>
<figure><img src="{an_rel}" loading="lazy"><figcaption>TruFor anomaly（{'实际调用' if tr_actual else '未调用/占位'}）</figcaption></figure>
<figure><img src="{rel_rel}" loading="lazy"><figcaption>TruFor reliability（{'实际调用' if tr_actual else '未调用/占位'}）</figcaption></figure>
<figure><img src="{pim_rel}" loading="lazy"><figcaption>PIM response（{html.escape(offline_pim_note)}）</figcaption></figure>
<figure><img src="{crop_rel}" loading="lazy"><figcaption>top candidate / GT crop</figcaption></figure>
</div>
<div class="experts"><b>TruFor候选（{'会话实际交付' if tr_actual else '未调用'}；值与独立记录top一致）</b>{table}</div>
<div class="experts"><b>PIM候选（{'实际调用' if pim_actual else '离线独立缓存/未调用'}）</b>{pim_table}{offline_pim_extra}</div>
<details open class="report"><summary>最终 report / reasoning / synthesis</summary><div class="report-content"><b>verdict/local:</b> {html.escape(str(rec.get('verdict')))} / {html.escape(str(rec.get('local_manipulation')))} · certainty={html.escape(str(rec.get('certainty')))}
<div><b>report:</b><pre>{html.escape(str(rec.get('report') or ''))}</pre></div>
<div><b>reasoning:</b><pre>{html.escape(str(rec.get('reasoning') or ''))}</pre></div>
<div><b>synthesis:</b><pre>{html.escape(str(rec.get('synthesis') or ''))}</pre></div>
<div><b>validation:</b> {html.escape(json.dumps(fv.get('final_status') or {}, ensure_ascii=False))}</div></div></details>
<details class="lc"><summary>LAST CHECK 反馈（{len(lc_msgs)}条消息；checks={html.escape(str(lc_kinds))}）</summary>{''.join(f'<pre class="lcm">{html.escape(x)}</pre>' for x in lc_msgs) or '<div class="muted">无 LAST CHECK 反馈</div>'}</details>''')
        # card-level image row
        imgs = f'''
<div class="imgs baseimgs">
<figure><img src="{orig_rel}" loading="lazy"><figcaption>原图（待检输入）</figcaption></figure>
<figure><img src="{mask_rel}" loading="lazy"><figcaption>GT 掩码（仅离线归因; 非运行时输入）</figcaption></figure>
<figure><img src="{gtov_rel}" loading="lazy"><figcaption>GT 叠加图（仅离线）</figcaption></figure>
</div>'''
        # conversation full
        conv_parts = []
        for key, label, rec in arm_specs:
            trace = C.trace_for(rec)
            conv_parts.append(f'<details class="conv"><summary>{html.escape(label)} 完整对话（{len(C.parse_messages(trace))}条消息）</summary>{_conv_html(trace)}</details>')
        cause = card.get("cause", "")
        secondary = card.get("secondary", [])
        suggestion = card.get("suggestion") or SUGGEST_BY_CAUSE.get(cause[:1], "结合失败说明做提示/SFT校准；不以控制器硬改标签替代模型判断。")
        note = card.get("note", "")
        tags = card.get("tags", [])
        tags_html = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in tags)
        search_blob = f"{sid} {card.get('dataset','')} {cause} {secondary} {note} {' '.join(tags)}".lower()
        body = f'''
<article class="card" data-dataset="{html.escape(str(card.get('dataset') or ''))}" data-type="{html.escape(' '.join(tags))}" data-cause="{html.escape(str(cause))}" data-search="{html.escape(search_blob)}">
<header><span class="cid">{cid}</span> <b>{html.escape(sid)}</b> <span class="tag group">{html.escape(group)}</span> <span class="tag">{html.escape(str(card.get('dataset') or ''))}</span> {tags_html}
<div class="truth">GT: {html.escape(str(card.get('truth_overall')))} / {html.escape(str(card.get('truth_local')))} · 主要失败/分类: <span class="badge cause">{html.escape(str(cause))}</span> {('次要: ' + html.escape(','.join(secondary))) if secondary else ''}</div></header>
<div class="note">{html.escape(note)}</div>
{imgs}
<div class="arms">{''.join(arm_img_rows)}</div>
<div class="suggest"><b>建议处理方式：</b>{html.escape(suggestion)}</div>
{''.join(conv_parts)}
</article>'''
        cards.append({"html": body, "dataset": card.get("dataset"), "tags": tags, "cause": cause})

    # 1) natural 15
    for sid, x in nat_by.items():
        sample = data["truth80"][sid]
        recs0 = data["b0"][sid]; recs1 = data["b1"][sid]
        cur = {
            "cause": x.get("A1Fix_primary_cause"), "secondary": x.get("A1Fix_secondary_causes") or [],
            "note": x.get("A1Fix_failure_note") or "",
            "tags": ["漏检", "自然图像15张漏检", "A1Fix局部0/15"],
        }
        build_card({
            "group": "三、跨域自然图像15张漏检（A1-Fix 0/15）", "sample_id": sid,
            "dataset": f"{x.get('dataset')} / {x.get('source_id')}",
            "truth_overall": x.get("truth_overall"), "truth_local": x.get("truth_local"),
            "sample": sample, "arms": [("B0", "main B0", recs0), ("B1", "B1 A1-Fix", recs1)],
            "expert_records": data["experts"], "use_offline_experts": True,
            **cur,
        })
    # 2) fp60
    for sid in FP_IDS:
        x = fp_by[sid]; sample = data["truth60"][sid]
        build_card({
            "group": "四、原60图局部误报（A1-Fix 5张；A0 2张）", "sample_id": sid,
            "dataset": x.get("dataset"), "truth_overall": x.get("truth_overall"),
            "truth_local": x.get("truth_local"), "sample": sample,
            "arms": [("A0", "main A0", data["a0"][sid]), ("A1", "A1-Fix", data["a1"][sid])],
            "cause": x.get("primary_cause"), "secondary": x.get("secondary_causes") or [],
            "note": x.get("failure_note"), "tags": ["误报", "原60图局部FP", x.get("fp_status")],
        })
    # 3) positives
    for sid in POS_IDS:
        sample = data["truth60"][sid]
        build_card({
            "group": "五、正确采纳正例（与误报形态对照）", "sample_id": sid,
            "dataset": sample.get("dataset"), "truth_overall": sample.get("label"),
            "truth_local": sample.get("local_manipulation"), "sample": sample,
            "arms": [("A0", "main A0", data["a0"][sid]), ("A1", "A1-Fix", data["a1"][sid])],
            "cause": "正例", "secondary": [], "note": POS_NOTES.get(sid, ""),
            "suggestion": "保留为正确采纳正例；对照 FP 分析可见真实内容变化/双专家同区支持/强候选 on-GT 与自然边缘/水印/宽泛PIM响应之间的区别，供提示/SFT校准使用。",
            "tags": ["正例", "正确采纳", "自然图像"],
        })
    # 4) abstention representatives
    for key in ABSTENTION_IDS:
        arm, sid = key.split("|", 1)
        r = abst_by_key[key]
        if arm.startswith("60"):
            sample = data["truth60"][sid]
            arms = [("A0", "main A0", data["a0"][sid]), ("A1", "A1-Fix", data["a1"][sid])]
            er = None; offline = False
        else:
            sample = data["truth80"][sid]
            arms = [("B0", "main B0", data["b0"][sid]), ("B1", "B1 A1-Fix", data["b1"][sid])]
            er = data["experts"]; offline = True
        build_card({
            "group": "六、合理/不合理弃权边界案例", "sample_id": sid,
            "dataset": sample.get("dataset"), "truth_overall": sample.get("label"),
            "truth_local": sample.get("local_manipulation"), "sample": sample,
            "arms": arms, "expert_records": er, "use_offline_experts": offline,
            "cause": r["class"], "secondary": [],
            "note": f"目标案例 arm={arm}（{r['class']}）：truth={r.get('truth_overall')}/{r.get('truth_local')}；primary_reason={r.get('primary_abstention_reason')}；subreasons={r.get('subreason_codes')}；measured={r.get('measured_tools')}；order={r.get('executed_order')}。分类说明：{r.get('class')}。",
            "suggestion": SUGGEST_BY_CAUSE.get({"Insufficient evidence": "B", "Unnecessary abstention": "D", "Unresolved suspicion": "D", "Conflicting evidence": "G", "Unmeasured": "A"}.get(r["class"], "K"), SUGGEST_BY_CAUSE.get("D")),
            "tags": ["弃权", r["class"], "目标arm=" + arm],
        })
    # 5) face/doc examples
    for sid, cls, note in FACE_DOC_IDS:
        sample = data["truth80"][sid]
        # attach offline expert records for both arms; PIM maps labelled offline if not called
        build_card({
            "group": "七、人脸/文档典型改善与失败", "sample_id": sid,
            "dataset": f"{sample.get('dataset')} / {cls}", "truth_overall": sample.get("label"),
            "truth_local": sample.get("local_manipulation"), "sample": sample,
            "arms": [("B0", "main B0", data["b0"][sid]), ("B1", "B1 A1-Fix", data["b1"][sid])],
            "expert_records": data["experts"], "use_offline_experts": True,
            "cause": "典型改善" if ("改善" in note or "正确" in note) else "典型失败",
            "secondary": [], "note": note,
            "suggestion": "人脸/文档改善案例保留为领域证据；失败案例按具体原因（强候选未采纳/专家无命中/水印自然解释）做提示、SFT或域专家增强，不将个例写死为控制器标签规则。",
            "tags": ["人脸" if cls == "face" else "文档", "改善" if ("改善" in note or "正确" in note) else "失败"],
        })
    # HTML
    datasets = sorted({c["dataset"].split(" / ")[0] for c in cards if c.get("dataset")})
    types = sorted({t for c in cards for t in c["tags"]})
    causes = sorted({str(c["cause"]) for c in cards})
    options = lambda vals: "".join(f"<option value=\"{html.escape(str(v))}\">{html.escape(str(v))}</option>" for v in vals)
    doc = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.194 审核工作台 — 60+80 对照</title>
<style>
body{{font-family:-apple-system,"Segoe UI","Microsoft YaHei",Arial,sans-serif;background:#111;color:#dedede;margin:0;padding:14px}}
h1{{font-size:20px;margin:4px 0}} h2{{font-size:16px}} .top{{position:sticky;top:0;z-index:20;background:#151515;border:1px solid #333;padding:10px;border-radius:8px}}
.controls{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;}} select,input{{background:#222;color:#eee;border:1px solid #555;border-radius:4px;padding:5px}}
.card{{background:#181818;border:1px solid #333;border-radius:8px;margin:14px 0;padding:12px;}}
.card header{{font-size:15px;line-height:1.7}} .cid{{background:#2b4b6b;padding:1px 6px;border-radius:4px}}
.tag{{display:inline-block;background:#2b2b2b;border:1px solid #444;border-radius:10px;padding:1px 7px;margin:2px;font-size:12px}}
.tag.group{{background:#25402d}} .badge{{background:#333;border:1px solid #666;padding:1px 6px;border-radius:4px}}
.badge.cause{{background:#4a3030}} .truth{{font-size:13px;color:#bfbfbf;margin-top:4px}}
.note{{color:#f0d8a8;background:#242017;border-left:3px solid #c99;padding:7px 9px;margin:8px 0;font-size:13px;line-height:1.5}}
.imgs{{display:flex;flex-wrap:wrap;gap:8px;margin:7px 0}} figure{{margin:0;background:#0d0d0d;border:1px solid #333;padding:4px;width:320px}}
figure img{{max-width:100%;max-height:290px;display:block;margin:0 auto}} figcaption{{font-size:11px;color:#aaa;margin-top:3px;line-height:1.35}}
.arms{{display:flex;flex-wrap:wrap;gap:12px}} .armrow{{flex:1 1 640px;background:#141414;border:1px solid #2f2f2f;padding:8px;border-radius:6px}}
.armrow h4{{margin:3px 0 6px;font-size:14px}} .ok{{color:#8fd18f}} table.cand{{width:100%;border-collapse:collapse;font-size:11px;margin:4px 0 8px}} table.cand td,table.cand th{{border:1px solid #333;padding:2px 4px;text-align:left;vertical-align:top}}
.experts{{font-size:12px;margin-top:5px}} pre{{white-space:pre-wrap;word-break:break-word;background:#0d0d0d;border:1px solid #2c2c2c;padding:7px;max-height:320px;overflow:auto;font-size:12px}}
.report summary,.lc summary,.conv summary{{cursor:pointer;color:#9cc7ee;font-size:12px;margin:5px 0}}
.offline-note{{color:#e0b070;font-size:11px;border-left:2px solid #c89;padding-left:6px;margin:4px 0}}
.msg{{border-left:3px solid #444;margin:4px 0;padding:2px 6px}} .msg.gpt{{border-left-color:#4d8}} .msg.user{{border-left-color:#68f}} .mrole{{font-size:11px;color:#999}}
.muted{{color:#888;font-size:12px}} .suggest{{background:#1b2420;border-left:3px solid #6c9;padding:7px 9px;font-size:12px;margin:8px 0}}
.legend{{font-size:12px;color:#bbb;line-height:1.6}} .hidden{{display:none}}
figure img{{cursor:zoom-in}} #lightbox{{display:none;position:fixed;inset:0;z-index:99;background:rgba(0,0,0,.92);padding:24px;text-align:center}} #lightbox.on{{display:block}} #lightbox img{{max-width:96vw;max-height:92vh;display:inline-block}} #lightbox .cap{{color:#ddd;font-size:13px;margin-top:8px}}
</style></head><body>
<div class="top">
<h1>§14.194 审核工作台 · 跨域自然15张漏检 / 60图局部误报 / 正确采纳正例 / 弃权边界 / 人脸与文档</h1>
<div class="legend">所有图像/路径均为相对路径；下载本 HTML + <code>workbench_14194_assets/</code> 文件夹到同一目录即可 Windows 离线打开。GT 掩码/叠加仅用于离线归因，不是运行时模型输入；图中明确标注“实际调用” vs “离线独立缓存（未在会话调用）”。红框=模型 suspicious_regions，黄框=TruFor候选，蓝框=PIM候选（仅实际调用时绘制；离线PIM在图注标注）。</div>
<div class="controls">
<label>数据集 <select id="f_ds"><option value="">全部</option>{options(datasets)}</select></label>
<label>类型/标签 <select id="f_type"><option value="">全部</option>{options(types)}</select></label>
<label>主因/分类 <select id="f_cause"><option value="">全部</option>{options(causes)}</select></label>
<label>搜索 <input id="f_q" placeholder="sample id / text" size="24"></label>
<span id="stats" class="muted"></span>
</div></div>
<div id="cards">{''.join(c["html"] for c in cards)}</div>
<div id="lightbox" onclick="this.classList.remove('on')"><img id="lb_img" src=""><div class="cap" id="lb_cap"></div></div>
<script>
document.addEventListener('click',e=>{{if(e.target.tagName==='IMG'&&e.target.closest('figure')){{document.getElementById('lb_img').src=e.target.src;document.getElementById('lb_cap').textContent=e.target.closest('figure').querySelector('figcaption')?.textContent||'';document.getElementById('lightbox').classList.add('on');}}}});
const cards=[...document.querySelectorAll('.card')];
function apply(){{
 const ds=document.getElementById('f_ds').value, tp=document.getElementById('f_type').value,
       cs=document.getElementById('f_cause').value, q=document.getElementById('f_q').value.toLowerCase();
 let n=0;
 for(const c of cards){{
  const ok=(!ds||c.dataset.dataset.split(' / ')[0]===ds)&&
   (!tp||c.dataset.type.includes(tp))&&(!cs||c.dataset.cause===cs)&&(!q||c.dataset.search.includes(q));
  c.classList.toggle('hidden',!ok); if(ok)n++;
 }}
 document.getElementById('stats').textContent=`显示 ${{n}} / ${{cards.length}} 卡片`;
}}
for(const id of ['f_ds','f_type','f_cause','f_q']) document.getElementById(id).addEventListener('input',apply);
apply();
</script></body></html>'''
    html_path = OUT / "workbench_14194.html"
    html_path.write_text(doc, encoding="utf-8")
    # basic asset check
    import re
    srcs = re.findall(r'src="([^"]+)"', doc)
    missing = [s for s in srcs if not (OUT / s).exists()]
    import zipfile
    zpath = OUT / "workbench_14194.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(html_path, "workbench_14194.html")
        for fp in sorted(ASSETS.iterdir()):
            z.write(fp, f"workbench_14194_assets/{fp.name}")
    print(json.dumps({"html": str(html_path), "html_bytes": html_path.stat().st_size,
                      "zip": str(zpath), "zip_bytes": zpath.stat().st_size,
                      "cards": len(cards), "src_refs": len(srcs),
                      "unique_assets": len(set(srcs)), "missing": missing,
                      "asset_files": len(list(ASSETS.iterdir()))}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
