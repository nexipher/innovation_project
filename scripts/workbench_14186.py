#!/usr/bin/env python3
"""§14.186 compact HTML review workbench generator (CPU only).

Selects cases with local-label changes, significant localization changes,
PIM-call changes (or final-label changes) and renders side-by-side original/
GT-mask/TruFor anomaly+reliability/PIM-response panels plus A0/A1 key model
answers.  All images are resized thumbnails under workbench_assets_14186/;
the HTML references them with relative paths.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_14186 as an  # noqa: E402

EXP_DEFAULT = ROOT / "sft_data/original_image_context_14185_20261223"
EVIDENCE_ROOTS = [
    ROOT,
    Path("/root/autodl-tmp/innovation_project_a0_14185"),
    Path("/root/autodl-tmp/innovation_project_a1_14186"),
]


def _slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(s))[:120]


def _load_img(path: Optional[Path]) -> Optional[Image.Image]:
    if not path or not path.exists():
        return None
    try:
        with Image.open(path) as im:
            return im.convert("RGB")
    except Exception:  # noqa: BLE001
        return None


def _fit_width(img: Image.Image, width: int = 430) -> Image.Image:
    if img.width <= width:
        return img
    h = max(1, int(round(img.height * width / img.width)))
    return img.resize((width, h), Image.LANCZOS)


def _save_thumb(img: Image.Image, path: Path, fmt: str = "JPEG", width: int = 430):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = _fit_width(img, width)
    if fmt.upper() == "JPEG":
        img.save(path, "JPEG", quality=78, optimize=True)
    else:
        img.save(path, "PNG", optimize=True)


def _placeholder(text: str, path: Path, size=(430, 220)):
    img = Image.new("RGB", size, (245, 245, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, size[0] - 2, size[1] - 2], outline=(200, 200, 200), width=2)
    try:
        font = ImageFont.load_default(size=18)
    except Exception:  # noqa: BLE001
        font = ImageFont.load_default()
    d.multiline_text((20, 20), text, fill=(120, 120, 120), spacing=6, font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "JPEG", quality=85)


def _resolve_artifact(actual: str) -> Optional[Path]:
    if not actual:
        return None
    p = Path(actual)
    if p.is_absolute():
        return p if p.exists() else None
    for root in EVIDENCE_ROOTS:
        q = root / actual
        if q.exists():
            return q
    # last resort: basename search in known evidence dirs
    return None


def _sample_path(sample: dict, field: str) -> Optional[Path]:
    raw = sample.get(field)
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = ROOT / p
    return p if p.exists() else None


def _bbox_px(bbox, width, height):
    try:
        y0, x0, y1, x1 = (float(v) for v in bbox)
    except Exception:  # noqa: BLE001
        return None
    return [int(round(x0 / 1000 * width)), int(round(y0 / 1000 * height)),
            int(round(x1 / 1000 * width)), int(round(y1 / 1000 * height))]


def render_original_overlay(base_img: Image.Image, mask_img: Optional[Image.Image],
                            regions: List[dict], color, label: str,
                            mask_color=(255, 210, 0)) -> Image.Image:
    img = base_img.convert("RGBA")
    if mask_img is not None:
        m = mask_img.convert("L").resize(img.size, Image.NEAREST)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        px = overlay.load()
        mp = m.load()
        w, h = img.size
        for y in range(h):
            for x in range(w):
                if mp[x, y] > 0:
                    px[x, y] = (mask_color[0], mask_color[1], mask_color[2], 80)
        img = Image.alpha_composite(img, overlay)
    d = ImageDraw.Draw(img)
    w, h = img.size
    scale = max(1.0, w / 430.0)
    try:
        font = ImageFont.load_default(size=int(16 * scale))
    except Exception:  # noqa: BLE001
        font = ImageFont.load_default()
    for i, reg in enumerate(regions or []):
        bbox = reg.get("bbox") if isinstance(reg, dict) else None
        box = _bbox_px(bbox, w, h) if bbox else None
        if not box:
            continue
        d.rectangle(box, outline=color, width=max(2, int(3 * scale)))
        cid = reg.get("candidate_id") or f"R{i+1}"
        d.text((box[0] + 3, max(0, box[1] + 2)), f"{label}:{cid}", fill=color, font=font)
    d.text((6, 6), f"{label} boxes=Suspicious regions | yellow=GT mask", fill=color, font=font)
    return img.convert("RGB")


def render_mask(mask_img: Optional[Image.Image], size) -> Optional[Image.Image]:
    if mask_img is None:
        return None
    m = mask_img.convert("L").resize(size, Image.NEAREST)
    out = Image.new("RGB", size, (20, 20, 20))
    px = out.load()
    mp = m.load()
    w, h = size
    for y in range(h):
        for x in range(w):
            if mp[x, y] > 0:
                px[x, y] = (255, 220, 40)
    return out


def find_expert_artifacts(rec: dict) -> Dict[str, Dict[str, Any]]:
    """Return trufor/pim map artifact info from trace evidence_chain."""
    out: Dict[str, Dict[str, Any]] = {}
    trace = an.get_trace(rec)
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        src = str(tok.get("source") or "").lower()
        eid = tok.get("evidence_id")
        if "trufor" in src:
            anomaly = None
            conf = None
            lay = tok.get("artifact_layout") or {}
            if isinstance(lay, dict):
                if isinstance(lay.get("anomaly_map"), dict):
                    anomaly = lay["anomaly_map"].get("path")
                if isinstance(lay.get("confidence_map"), dict):
                    conf = lay["confidence_map"].get("path")
            if not anomaly or not conf:
                for item in tok.get("artifact_display_map") or []:
                    vis = str(item.get("visible") or "")
                    if vis.endswith("anomaly_map.png"):
                        anomaly = anomaly or item.get("actual")
                    if vis.endswith("reliability_map.png") or vis.endswith("confidence_map.png"):
                        conf = conf or item.get("actual")
            out["trufor"] = {
                "evidence_id": eid,
                "anomaly_path": _resolve_artifact(anomaly) if anomaly else None,
                "reliability_path": _resolve_artifact(conf) if conf else None,
                "raw_metric": tok.get("raw_metric"),
                "candidate_regions": tok.get("candidate_regions") or [],
                "pim_region_check": tok.get("pim_region_check"),
            }
        elif "pim" in src:
            anomaly = None
            for item in tok.get("artifact_display_map") or []:
                vis = str(item.get("visible") or "")
                if vis.endswith("anomaly_map.png"):
                    anomaly = anomaly or item.get("actual")
            lay = tok.get("model_image_layout") or {}
            if not anomaly and isinstance(lay, dict) and isinstance(lay.get("anomaly_map"), dict):
                anomaly = lay["anomaly_map"].get("path")
            out["pim"] = {
                "evidence_id": eid,
                "response_path": _resolve_artifact(anomaly) if anomaly else None,
                "raw_metric": tok.get("raw_metric"),
                "candidate_regions": tok.get("candidate_regions") or [],
                "pim_region_check": tok.get("pim_region_check"),
            }
    return out


def _fmt_pct(v):
    if v is None:
        return "—"
    return f"{v*100:.1f}%"


def _case_selected(row: dict, focus_ids: set) -> tuple[bool, List[str]]:
    tags = []
    if row.get("verdict_changed") or row.get("local_changed") or row.get("overall_correct_changed") or row.get("local_correct_changed"):
        tags.append("最终标签/正确性变化")
    if row.get("local_changed"):
        tags.append(f"局部 {row.get('A0_local_manipulation')}→{row.get('A1_local_manipulation')}")
    if row.get("verdict_changed"):
        tags.append(f"总体 {row.get('A0_verdict')}→{row.get('A1_verdict')}")
    if row.get("truth_local") == "Tampered":
        ib = row.get("iou_bbox_delta")
        im = row.get("iou_mask_delta")
        loc_changed = (
            row.get("loc_hit_changed") or
            (ib is not None and abs(ib) >= 0.1) or
            (im is not None and abs(im) >= 0.05) or
            row.get("label_correct_loc_correct") !=
            (row.get("A1_quality") or {}).get("label_correct_loc_correct")
        )
        if loc_changed:
            tags.append("定位变化")
    if row.get("pim_changed"):
        tags.append("PIM调用变化")
    if row.get("order_changed"):
        tags.append("专家顺序变化")
    if row.get("sample_id") in focus_ids:
        tags.append("重点案例")
    return bool(tags), tags


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=Path, default=EXP_DEFAULT)
    ap.add_argument("--phase", choices=("60", "16"), default="60")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    exp = args.exp.resolve()
    phase = args.phase
    out_html = args.out or (exp / "workbench_14186.html")
    assets = out_html.parent / "workbench_assets_14186"
    assets.mkdir(parents=True, exist_ok=True)
    s60, s16, s44 = an.load_samples(exp)
    samples = s60 if phase == "60" else s16
    smap = {s["sample_id"]: s for s in samples}
    maps = {arm: an.record_phase_map(exp, phase, arm) for arm in an.ARMS}
    rows = {}
    for s in samples:
        sid = s["sample_id"]
        r0 = maps["A0"].get(sid); r1 = maps["A1"].get(sid)
        if not r0 or not r1:
            continue
        q0 = an.quality_metrics(r0, s, exp); q1 = an.quality_metrics(r1, s, exp)
        c0 = an.cost_fields(r0); c1 = an.cost_fields(r1)
        b0 = an.active_fields(r0, an.base._behavior_fields(r0), an.get_trace(r0))
        b1 = an.active_fields(r1, an.base._behavior_fields(r1), an.get_trace(r1))
        row = {
            "sample_id": sid, "dataset": s.get("dataset"), "category": an.sample_category(s),
            "group": s.get("group"), "variant": s.get("variant"),
            "truth_overall": s.get("label"), "truth_local": s.get("local_manipulation"),
            "mask_fraction": s.get("mask_fraction"),
            "A0_verdict": r0.get("verdict"), "A1_verdict": r1.get("verdict"),
            "A0_local_manipulation": r0.get("local_manipulation"),
            "A1_local_manipulation": r1.get("local_manipulation"),
            "A0_overall_correct": q0["overall_correct"], "A1_overall_correct": q1["overall_correct"],
            "A0_local_correct": q0["local_correct"], "A1_local_correct": q1["local_correct"],
            "A0_iou_bbox": q0["iou_bbox"], "A1_iou_bbox": q1["iou_bbox"],
            "A0_iou_mask": q0["iou_mask"], "A1_iou_mask": q1["iou_mask"],
            "A0_loc_hit": q0["loc_hit"], "A1_loc_hit": q1["loc_hit"],
            "iou_bbox_delta": (round((q1["iou_bbox"] or 0) - (q0["iou_bbox"] or 0), 4)
                               if q0["iou_bbox"] is not None and q1["iou_bbox"] is not None else None),
            "iou_mask_delta": (round((q1["iou_mask"] or 0) - (q0["iou_mask"] or 0), 4)
                               if q0["iou_mask"] is not None and q1["iou_mask"] is not None else None),
            "loc_hit_changed": q0["loc_hit"] != q1["loc_hit"],
            "label_correct_loc_correct": q0["label_correct_loc_correct"],
            "verdict_changed": r0.get("verdict") != r1.get("verdict"),
            "local_changed": r0.get("local_manipulation") != r1.get("local_manipulation"),
            "overall_correct_changed": q0["overall_correct"] != q1["overall_correct"],
            "local_correct_changed": q0["local_correct"] != q1["local_correct"],
            "order_changed": r0.get("executed_order") != r1.get("executed_order"),
            "pim_changed": (b0.get("pim_samples") != b1.get("pim_samples")
                            or b0.get("pim_requests") != b1.get("pim_requests")
                            or b0.get("pim_trigger_counts") != b1.get("pim_trigger_counts")),
            "A0_record": r0, "A1_record": r1,
            "A0_quality": q0, "A1_quality": q1,
            "A0_cost": c0, "A1_cost": c1,
            "A0_active": b0, "A1_active": b1,
            "A0_candidates": an.candidate_audit(s, r0, "A0", phase, exp),
            "A1_candidates": an.candidate_audit(s, r1, "A1", phase, exp),
        }
        rows[sid] = row
    focus_ids = {
        "autosplice__44747__edited", "autosplice__55762__edited",
        "autosplice__67476__edited", "mnw__Real__DIV2K_valid_HR__0824__q95",
        "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
        "eb_gen_024_cat__original", "eb_gen_024_cat__edited",
        "eb_gen_026_bird__original", "eb_gen_026_bird__edited",
        "autosplice__51724__authentic", "autosplice__51724__edited",
        "columbia__canonxt_kodakdcs330_sub_19__edited",
        "columbia__canonxt_kodakdcs330_sub_11__edited",
        "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95",
    }
    selected = []
    for s in samples:
        sid = s["sample_id"]
        if sid not in rows:
            continue
        ok, tags = _case_selected(rows[sid], focus_ids)
        if ok:
            selected.append((sid, tags))
    # order: local label changes first, then PIM, then localization/focus
    def _prio(item):
        sid, tags = item
        r = rows[sid]
        return (
            0 if r["local_changed"] else (2 if r["pim_changed"] else 3),
            r["dataset"] or "", sid,
        )
    selected.sort(key=_prio)
    # placeholders
    placeholder_gt = assets / "_placeholder_gt.jpg"
    placeholder_pim = assets / "_placeholder_pim.jpg"
    placeholder_orig = assets / "_placeholder_orig.jpg"
    _placeholder("无 GT 局部编辑掩码\n(非局部编辑样本)", placeholder_gt)
    _placeholder("PIM 未调用 / 无 PIM 响应图", placeholder_pim)
    _placeholder("缺少图片", placeholder_orig)

    cards_html = []
    nav_rows = []
    for idx, (sid, tags) in enumerate(selected):
        r = rows[sid]
        s = smap[sid]
        slug = f"case_{idx}_{_slug(sid)}"
        nav_rows.append((slug, sid, r["dataset"], r["local_changed"], r["pim_changed"]))
        orig_path = _sample_path(s, "path")
        mask_path = _sample_path(s, "mask_path") if s.get("local_manipulation") == "Tampered" else None
        base_img = _load_img(orig_path) or _load_img(placeholder_orig)
        mask_img = _load_img(mask_path)
        # assets per arm overlays
        asset_map = {}
        for arm in ("A0", "A1"):
            rec = r[f"{arm}_record"]
            q = r[f"{arm}_quality"]
            overlay = render_original_overlay(
                base_img, mask_img, q.get("suspicious_regions") or [],
                (31, 119, 255) if arm == "A0" else (255, 45, 85), arm)
            fn = _slug(f"{sid}_{arm}_orig_overlay.jpg")
            _save_thumb(overlay, assets / fn)
            asset_map[f"{arm}_orig"] = fn
        gt_img = render_mask(mask_img, base_img.size)
        gt_fn = None
        if gt_img is not None:
            gt_fn = _slug(f"{sid}_gtmask.jpg")
            _save_thumb(gt_img, assets / gt_fn)
        else:
            gt_fn = placeholder_gt.name
        # expert maps: use A1 artifact if present, else A0; PIM prefer arm(s) that called it
        art0 = find_expert_artifacts(r["A0_record"])
        art1 = find_expert_artifacts(r["A1_record"])
        art = art1 if (art1.get("trufor") or art1.get("pim")) else art0
        trufor = art.get("trufor") or (art1.get("trufor") or art0.get("trufor"))
        pim = art.get("pim") or art1.get("pim") or art0.get("pim")
        if pim:
            which = "A1" if art1.get("pim") else "A0"
        else:
            which = "A0/A1"
        def _map_asset(path: Optional[Path], role: str, ph: Path) -> tuple[str, bool]:
            img = _load_img(path)
            if img is None:
                return ph.name, False
            fn = _slug(f"{sid}_{role}.jpg")
            _save_thumb(img, assets / fn)
            return fn, True
        tf_an_fn, tf_an_ok = _map_asset((trufor or {}).get("anomaly_path"), "trufor_anomaly", placeholder_orig)
        tf_rel_fn, tf_rel_ok = _map_asset((trufor or {}).get("reliability_path"), "trufor_reliability", placeholder_orig)
        pim_fn, pim_ok = _map_asset((pim or {}).get("response_path"), "pim_response", placeholder_pim)
        tf_eid = (trufor or {}).get("evidence_id") or "未调用/缺失"
        pim_eid = (pim or {}).get("evidence_id") or "未调用/缺失"

        def _ans_col(arm: str) -> str:
            rec = r[f"{arm}_record"]
            q = r[f"{arm}_quality"]
            c = r[f"{arm}_cost"]
            act = r[f"{arm}_active"]
            cands = r[f"{arm}_candidates"]
            cand_rows_html = []
            for cand in cands:
                cand_rows_html.append(
                    "<tr>"
                    f"<td>{html.escape(str(cand.get('candidate_id')))}</td>"
                    f"<td>{html.escape(str(cand.get('bbox_normalized_1000')))}</td>"
                    f"<td>{html.escape(str(cand.get('expert_sources')))}</td>"
                    f"<td>{('%.3f' % cand['trufor_region_response']) if isinstance(cand.get('trufor_region_response'), (int,float)) else '—'}"
                    f"/{('%.3f' % cand['trufor_region_reliability']) if isinstance(cand.get('trufor_region_reliability'), (int,float)) else '—'}</td>"
                    f"<td>{('%.3f' % cand['pim_region_response']) if isinstance(cand.get('pim_region_response'), (int,float)) else '—'}</td>"
                    f"<td>{'★' if cand.get('is_strong_candidate') else ''}</td>"
                    f"<td>{html.escape(str(cand.get('region_class')))}</td>"
                    f"<td>{'%.2f/%.2f' % ((cand.get('bbox_iou_gt_bbox') or 0), (cand.get('bbox_mask_iou') or 0)) if cand.get('bbox_iou_gt_bbox') is not None else '—'}</td>"
                    f"<td>{'YES' if cand.get('adopted_as_tampered_strict') else 'no'}"
                    f"{' / direct' if cand.get('direct_cited_suspicious_region') else ''}</td>"
                    f"<td>{'EXCL' if (cand.get('existing_specific_exclusion_rule_hit') or cand.get('existing_exclusion_basis_rule_hit')) else ''}</td>"
                    "</tr>"
                )
            rep = html.escape(str(rec.get("report") or ""))
            rea = html.escape(str(rec.get("reasoning") or ""))
            regs = rec.get("suspicious_regions") or []
            reg_html = "<br>".join(
                f"{html.escape(str(x.get('bbox')))}: {html.escape(str(x.get('reason') or '')[:220])}"
                for x in regs if isinstance(x, dict)) or "（无 suspicious_regions）"
            vclass = "badge fake" if rec.get("verdict") == "Fake" else (
                "badge real" if rec.get("verdict") == "Real" else "badge unc")
            lclass = "badge bad" if q.get("local_correct") else "badge warn"
            return f"""
            <div class="anscol">
              <h3>{arm} 最终裁决 <span class="{vclass}">{html.escape(str(rec.get('verdict')))}</span>
                  <span class="{lclass}">{html.escape(str(rec.get('local_manipulation')))}</span>
                  <small>truth: {html.escape(str(s.get('label')))} / {html.escape(str(s.get('local_manipulation')))}</small></h3>
              <div class="kv">
                <span>overall {'✓' if q['overall_correct'] else ('△ abstain' if q['overall_abstain'] else '✗')}</span>
                <span>local {'✓' if q['local_correct'] else '✗'}</span>
                <span>order: {html.escape(str(rec.get('executed_order')))}</span>
                <span>turns {rec.get('model_turns')} / attempts {len(rec.get('model_calls') or [])}</span>
                <span>PIM {act.get('pim_requests')} ({html.escape(str(act.get('pim_trigger_counts')))})</span>
                <span>elapsed {('%.1fs' % rec['elapsed_s']) if isinstance(rec.get('elapsed_s'), (int,float)) else '—'}</span>
                <span>input {c.get('input_tokens')} / visual {c.get('visual_tokens')} / gen {c.get('generated_tokens')}</span>
                <span>bbox IoU {('%.4f' % q['iou_bbox']) if isinstance(q.get('iou_bbox'), (int,float)) else '—'} / mask IoU {('%.4f' % q['iou_mask']) if isinstance(q.get('iou_mask'), (int,float)) else '—'} / hit {q.get('loc_hit')}</span>
                <span>first verdict: {html.escape(str((rec.get('first_verdict_attempt') or {}).get('verdict')))}/{html.escape(str((rec.get('first_verdict_attempt') or {}).get('local_manipulation')))}</span>
              </div>
              <div class="fbox"><b>Report</b><br>{rep}</div>
              <details class="fbox" {'open' if r['local_changed'] or r['verdict_changed'] else ''}><summary><b>Reasoning</b></summary>{rea}</details>
              <details class="fbox"><summary><b>Suspicious regions</b></summary>{reg_html}</details>
              <details class="fbox" {'open' if cands else ''}><summary><b>Candidates ({len(cands)})</b></summary>
                <table class="cand"><thead><tr><th>id</th><th>bbox</th><th>src</th><th>TF r/rel</th><th>PIM r</th><th>S</th><th>GT</th><th>IoU b/m</th><th>adopted</th><th>excl</th></tr></thead>
                <tbody>{''.join(cand_rows_html)}</tbody></table>
              </details>
            </div>
            """
        # verdict/local difference text
        diff_bits = []
        if r["verdict_changed"]:
            diff_bits.append(f"总体 {r['A0_verdict']} → {r['A1_verdict']}")
        if r["local_changed"]:
            diff_bits.append(f"局部 {r['A0_local_manipulation']} → {r['A1_local_manipulation']}")
        if r["truth_local"] == "Tampered":
            diff_bits.append(
                f"IoU bbox {('%.3f' % (r['A0_iou_bbox'] or 0))}→{('%.3f' % (r['A1_iou_bbox'] or 0))}, "
                f"mask {('%.3f' % (r['A0_iou_mask'] or 0))}→{('%.3f' % (r['A1_iou_mask'] or 0))}")
        if r["pim_changed"]:
            diff_bits.append(
                f"PIM {r['A0_active'].get('pim_requests')}→{r['A1_active'].get('pim_requests')} "
                f"triggers {r['A0_active'].get('pim_trigger_counts')}→{r['A1_active'].get('pim_trigger_counts')}")
        diff_text = " | ".join(diff_bits) or "（无标签/定位/PIM 变化）"
        tags_html = " ".join(f'<span class="tag">{html.escape(t)}</span>' for t in tags)
        card = f"""
        <section class="case" id="{slug}" data-dataset="{html.escape(str(r['dataset']))}" data-tags="{html.escape(' '.join(tags))}">
          <h2>{idx+1}. {html.escape(sid)} {tags_html}</h2>
          <div class="meta">dataset={html.escape(str(r['dataset']))} | category={html.escape(str(r['category']))} | group={html.escape(str(r['group']))}/{html.escape(str(r['variant']))} | truth={html.escape(str(s.get('label')))}/{html.escape(str(s.get('local_manipulation')))} | mask_fraction={s.get('mask_fraction')}</div>
          <div class="diff">{html.escape(diff_text)}</div>
          <div class="imgrow">
            <figure><img loading="lazy" src="workbench_assets_14186/{asset_map['A0_orig']}"><figcaption>A0 原图 + GT mask + A0 suspicious_regions（蓝）</figcaption></figure>
            <figure><img loading="lazy" src="workbench_assets_14186/{asset_map['A1_orig']}"><figcaption>A1 原图 + GT mask + A1 suspicious_regions（红）</figcaption></figure>
            <figure><img loading="lazy" src="workbench_assets_14186/{gt_fn}"><figcaption>GT 局部编辑掩码{'' if gt_img is not None else '（无）'}</figcaption></figure>
            <figure><img loading="lazy" src="workbench_assets_14186/{tf_an_fn}"><figcaption>TruFor 异常图 {html.escape(str(tf_eid))} {'(missing)' if not tf_an_ok else ''}</figcaption></figure>
            <figure><img loading="lazy" src="workbench_assets_14186/{tf_rel_fn}"><figcaption>TruFor 可靠性图 {html.escape(str(tf_eid))} {'(missing)' if not tf_rel_ok else ''}</figcaption></figure>
            <figure><img loading="lazy" src="workbench_assets_14186/{pim_fn}"><figcaption>PIM 响应图 {html.escape(str(pim_eid))} [{which}] {'(未调用)' if not pim else ''}</figcaption></figure>
          </div>
          <div class="answers">
            {_ans_col('A0')}
            {_ans_col('A1')}
          </div>
        </section>
        """
        cards_html.append(card)

    nav_html = "\n".join(
        f'<a href="#{slug}" class="navitem" data-dataset="{html.escape(str(ds))}">{html.escape(sid)}'
        f'{" [L]" if lc else ""}{" [PIM]" if pc else ""}</a>'
        for slug, sid, ds, lc, pc in nav_rows)
    datasets = sorted({r["dataset"] for sid, _ in selected for r in [rows[sid]]})
    html_doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>§14.186 A0/A1 局部证据采纳审核工作台 ({len(selected)} cases)</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Noto Sans CJK SC", sans-serif; margin: 0; background: #f5f6f8; color: #1f2328; font-size: 13px; }}
header {{ position: sticky; top: 0; z-index: 10; background: #fff; border-bottom: 1px solid #ddd; padding: 10px 18px; }}
header h1 {{ margin: 0 0 4px; font-size: 18px; }}
.controls {{ margin: 6px 0 0; }}
.controls button {{ margin: 2px 4px 2px 0; padding: 3px 8px; border: 1px solid #bbb; background: #fff; border-radius: 4px; cursor: pointer; font-size: 12px; }}
.controls button.active {{ background: #1f6feb; color: #fff; border-color: #1f6feb; }}
.layout {{ display: flex; }}
nav {{ width: 250px; flex: 0 0 250px; height: calc(100vh - 105px); overflow-y: auto; position: sticky; top: 105px; border-right: 1px solid #ddd; background: #fafbfc; padding: 8px; box-sizing: border-box; }}
nav .navitem {{ display: block; padding: 3px 4px; color: #1f6feb; text-decoration: none; font-size: 11px; border-radius: 3px; }}
nav .navitem:hover {{ background: #e8f0fe; }}
main {{ flex: 1; padding: 12px 18px 40px; min-width: 0; }}
.case {{ background: #fff; border: 1px solid #d0d7de; border-radius: 8px; margin: 0 0 18px; padding: 10px 14px 14px; scroll-margin-top: 110px; }}
.case h2 {{ margin: 2px 0 4px; font-size: 15px; }}
.meta {{ color: #57606a; font-size: 12px; margin-bottom: 3px; word-break: break-all; }}
.diff {{ background: #fff8e6; border-left: 3px solid #d29922; padding: 4px 8px; margin: 5px 0 8px; font-size: 12px; }}
.tag {{ display: inline-block; background: #eef2f7; color: #374151; border-radius: 8px; padding: 0 6px; font-size: 11px; font-weight: normal; margin-left: 3px; }}
.imgrow {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 8px; margin: 8px 0; }}
.imgrow figure {{ margin: 0; background: #fafbfc; border: 1px solid #eee; padding: 4px; }}
.imgrow img {{ width: 100%; height: auto; display: block; }}
.imgrow figcaption {{ font-size: 11px; color: #57606a; margin-top: 3px; }}
.answers {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
@media (max-width: 1100px) {{ .answers {{ grid-template-columns: 1fr; }} }}
.anscol {{ background: #fbfcfd; border: 1px solid #e5e7eb; border-radius: 6px; padding: 8px 10px; min-width: 0; }}
.anscol h3 {{ margin: 0 0 5px; font-size: 14px; }}
.badge {{ display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 12px; margin-right: 2px; color: #fff; }}
.badge.fake {{ background: #cf222e; }} .badge.real {{ background: #1a7f37; }} .badge.unc {{ background: #9a6700; }}
.badge.bad {{ background: #1a7f37; }} .badge.warn {{ background: #bc4c00; }}
.kv {{ display: flex; flex-wrap: wrap; gap: 3px 10px; font-size: 11px; color: #374151; margin: 4px 0; }}
.fbox {{ margin: 5px 0; padding: 5px 7px; background: #fff; border: 1px solid #e5e7eb; border-radius: 4px; font-size: 12px; white-space: pre-wrap; word-break: break-word; max-height: 360px; overflow: auto; }}
details.fbox {{ max-height: none; }}
details.fbox > div, details.fbox > summary {{ outline: none; }}
details.fbox[open] {{ max-height: 460px; overflow: auto; }}
table.cand {{ width: 100%; border-collapse: collapse; font-size: 10px; white-space: normal; }}
table.cand th, table.cand td {{ border: 1px solid #ddd; padding: 2px 3px; vertical-align: top; }}
table.cand th {{ background: #f0f2f4; }}
</style></head>
<body>
<header>
  <h1>§14.186 A0 (main 7a353523) vs A1 (546b18d2) — 局部证据采纳/定位/PIM 变化审核工作台</h1>
  <div>phase={phase}; selected {len(selected)} cases / {len(rows)} paired; 标签：★strong, GT overlap IoU bbox/mask; adopted=严格直接引用最终 suspicious_regions. 点击候选表/Reasoning 展开。</div>
  <div class="controls">
    <button class="active" onclick="filterCases('ALL', this)">全部</button>
    {''.join(f'<button onclick="filterCases({html.escape(json.dumps(d))}, this)">{html.escape(d)}</button>' for d in datasets)}
    <button onclick="filterCases('LOCAL_CHANGED', this)">局部标签变化</button>
    <button onclick="filterCases('PIM_CHANGED', this)">PIM变化</button>
    <button onclick="filterCases('FOCUS', this)">重点案例</button>
  </div>
</header>
<div class="layout">
<nav>{nav_html}</nav>
<main>{''.join(cards_html)}</main>
</div>
<script>
function filterCases(mode, btn) {{
  document.querySelectorAll('.controls button').forEach(b=>b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  let visible = 0;
  document.querySelectorAll('section.case').forEach(el=>{{
    let show = true;
    if (mode === 'ALL') show = true;
    else if (mode === 'LOCAL_CHANGED') show = el.dataset.tags.includes('局部 ');
    else if (mode === 'PIM_CHANGED') show = el.dataset.tags.includes('PIM调用变化');
    else if (mode === 'FOCUS') show = el.dataset.tags.includes('重点案例');
    else show = el.dataset.dataset === mode;
    el.style.display = show ? '' : 'none';
    if (show) visible++;
  }});
  document.querySelectorAll('nav .navitem').forEach(a=>{{
    const target = document.querySelector(a.getAttribute('href'));
    a.style.display = target && target.style.display !== 'none' ? '' : 'none';
  }});
}}
</script>
</body></html>
"""
    out_html.write_text(html_doc, encoding="utf-8")
    print(f"workbench written: {out_html} cases={len(selected)} assets={assets}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
