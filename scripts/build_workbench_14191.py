#!/usr/bin/env python3
"""§14.191 unified review workbench for §14.192 60-image + §14.193 80-image."""
from __future__ import annotations

import argparse
import collections
import html
import json
import re
import sys
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import project_prediction  # noqa: E402

EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
BASELINE = ROOT / "sft_data/original_image_context_14185_20261223"
A1FIX = EXP / "A1Fix_60"
CROSS = EXP / "cross_domain80"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
EVAL30 = ROOT / "sft_data/eval30_standardized_14173_20261222"
CATNET_PILOT = ROOT / "sft_data/catnet_pilot50_14172_20261222"
MANIFEST60 = BASELINE / "manifests/samples_60_original.json"
MANIFEST16 = BASELINE / "manifests/samples_16_original.json"
TRUTH50 = PILOT / "manifests/truth_50.json"
TRUTH30 = EVAL30 / "manifests/truth_30.json"

ASSET_DIR = EXP / "workbench_assets_14191"
PLACEHOLDER = {
    "orig": "无原图",
    "mask": "无 GT 局部编辑掩码",
    "trufor": "TruFor 异常/可靠性图缺失",
    "pim": "PIM 未调用/无响应图",
    "catnet": "CAT-Net 图缺失",
}


def _j(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _records_dir(paths) -> dict:
    out = {}
    for p in paths:
        p = Path(p)
        if p.suffix == ".jsonl":
            if p.exists():
                for line in p.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        r = json.loads(line)
                        if r.get("sample_id"):
                            out[str(r["sample_id"])] = r
        else:
            if p.exists():
                data = _j(p, [])
                rows = data if isinstance(data, list) else data.get("records", [])
                for r in rows:
                    if isinstance(r, dict) and r.get("sample_id"):
                        out[str(r["sample_id"])] = r
    return out


def _slug(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(s))[:140]


def _load_img(path: Optional[Path]):
    if not path or not Path(path).exists():
        return None
    try:
        with Image.open(path) as im:
            return im.convert("RGB")
    except Exception:  # noqa: BLE001
        return None


def _save_thumb(img: Image.Image, path: Path, width=460):
    path.parent.mkdir(parents=True, exist_ok=True)
    if img.mode != "RGB":
        img = img.convert("RGB")
    if img.width > width:
        h = max(1, int(round(img.height * width / img.width)))
        img = img.resize((width, h), Image.LANCZOS)
    img.save(path, "JPEG", quality=78, optimize=True)
    return path


def _placeholder(text: str, path: Path):
    if path.exists():
        return path
    img = Image.new("RGB", (460, 220), (245, 245, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, 458, 218], outline=(200, 200, 200), width=2)
    try:
        font = ImageFont.load_default(size=16)
    except Exception:
        font = ImageFont.load_default()
    d.multiline_text((18, 18), text, fill=(120, 120, 120), spacing=5, font=font)
    return _save_thumb(img, path)


def _resolve_image_path(raw: str) -> Optional[Path]:
    if not raw:
        return None
    p = Path(raw)
    if p.is_absolute():
        return p if p.exists() else None
    for root in (ROOT,):
        q = root / p
        if q.exists():
            return q
    return None


def _trace(rec: dict) -> dict:
    tp = rec.get("trace_path")
    if not tp:
        return {}
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return _j(p, {}) or {}


def _sample_path(sample: dict, field: str) -> Optional[Path]:
    raw = sample.get(field)
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = ROOT / p
    return p if p.exists() else None


def _apply_mask(base: Image.Image, mask_img: Optional[Image.Image]):
    img = base.convert("RGBA")
    if mask_img is not None:
        m = mask_img.convert("L").resize(img.size, Image.NEAREST)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        px = overlay.load()
        mp = m.load()
        w, h = img.size
        for y in range(h):
            for x in range(w):
                if mp[x, y] > 0:
                    px[x, y] = (255, 210, 0, 85)
        img = Image.alpha_composite(img, overlay)
    return img


def _draw_regions(img: Image.Image, regions, color) -> Image.Image:
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img)
    w, h = img.size
    scale = max(1.0, w / 460.0)
    try:
        font = ImageFont.load_default(size=int(14 * scale))
    except Exception:
        font = ImageFont.load_default()
    for i, reg in enumerate(regions or []):
        if not isinstance(reg, dict):
            continue
        bbox = reg.get("bbox")
        if not (isinstance(bbox, (list, tuple)) and len(bbox) == 4):
            continue
        try:
            y0, x0, y1, x1 = [float(v) for v in bbox]
        except Exception:
            continue
        box = [int(round(x0 / 1000 * w)), int(round(y0 / 1000 * h)),
               int(round(x1 / 1000 * w)), int(round(y1 / 1000 * h))]
        d.rectangle(box, outline=color, width=max(2, int(3 * scale)))
        label = str(reg.get("candidate_id") or f"R{i+1}")
        d.text((box[0] + 3, max(0, box[1] + 2)), label, fill=color, font=font)
    return img


def _render_mask(mask_img: Optional[Image.Image], size) -> Optional[Image.Image]:
    if mask_img is None:
        return None
    out = Image.new("RGB", size, (0, 0, 0))
    m = mask_img.convert("L").resize(size, Image.NEAREST)
    px = out.load()
    mp = m.load()
    for y in range(size[1]):
        for x in range(size[0]):
            px[x, y] = (255, 255, 255) if mp[x, y] > 0 else (0, 0, 0)
    return out


def _artifact_paths(rec: dict) -> dict:
    """Return trufor anomaly/reliability and pim response local asset source."""
    trace = _trace(rec)
    found = {}
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        src = str(tok.get("source") or "").lower()
        if "trufor" in src and "trufor" not in found:
            lay = tok.get("artifact_layout") or {}
            an = (lay.get("anomaly_map") or {}).get("path") if isinstance(lay, dict) else None
            cf = (lay.get("confidence_map") or {}).get("path") if isinstance(lay, dict) else None
            for item in tok.get("artifact_display_map") or []:
                vis = str(item.get("visible") or "")
                if vis.endswith("anomaly_map.png"):
                    an = an or item.get("actual")
                if vis.endswith(("reliability_map.png", "confidence_map.png")):
                    cf = cf or item.get("actual")
            found["trufor_anomaly"] = _resolve_image_path(an) if an else None
            found["trufor_reliability"] = _resolve_image_path(cf) if cf else None
        elif "pim" in src and "pim" not in found:
            an = None
            for item in tok.get("artifact_display_map") or []:
                vis = str(item.get("visible") or "")
                if vis.endswith("anomaly_map.png"):
                    an = an or item.get("actual")
            found["pim"] = _resolve_image_path(an) if an else None
            found["pim_set"] = True
    return found


def _expert_maps_80(sid: str, experts: dict) -> dict:
    tr = (experts["trufor"].get(sid) or {}).get("trufor") or {}
    pim = (experts["pim"].get(sid) or {}).get("pim") or {}
    cat = (experts["catnet"].get(sid) or {}).get("catnet") or {}
    return {
        "trufor_anomaly": _resolve_image_path(tr.get("anomaly_map_png")),
        "trufor_reliability": _resolve_image_path(tr.get("reliability_map_png")),
        "pim": _resolve_image_path(pim.get("response_map_png")),
        "catnet": _resolve_image_path(cat.get("heatmap_png")),
        "catnet_mask": _resolve_image_path(cat.get("mask_png")),
    }


def _expert_flags(sid, sample, experts):
    def map_hit(rec):
        mask = mask_data(sample)
        if not mask:
            return False
        region = rec.get("region_summary") or {}
        bbox = (rec.get("high_response_bbox_normalized_1000")
                or region.get("high_response_bbox_normalized_1000")
                or rec.get("pim_high_response_bbox_normalized_1000")
                or region.get("pim_high_response_bbox_normalized_1000"))
        return bool(bbox and regions_iou([{"bbox": bbox}], mask).get("hit")) \
            if bbox else False
    tr = (experts["trufor"].get(sid) or {}).get("trufor") or {}
    pim = (experts["pim"].get(sid) or {}).get("pim") or {}
    cat = (experts["catnet"].get(sid) or {}).get("catnet") or {}
    return {
        "trufor_hit": map_hit(tr), "pim_hit": map_hit(pim),
        "catnet_hit": map_hit(cat),
        "catnet_high": bool(cat.get("has_high_response")),
    }


def _load_experts_80():
    def grp(base, subs):
        out = {}
        for sub in subs:
            for b in ("batch1", "batch2"):
                out.update(_records_dir([base / sub / b / "records.json"]))
        return out
    return {
        "trufor": {**grp(PILOT, ["B_trufor"]), **grp(EVAL30, ["B_trufor"])},
        "pim": {**grp(PILOT, ["C_pim"]), **grp(EVAL30, ["C_pim"])},
        "catnet": {**grp(CATNET_PILOT, ["CAT_net"]), **grp(EVAL30, ["CAT_net"])},
    }


def _candidates_from_trace(trace: dict) -> list[dict]:
    by_id = {}
    for tok in trace.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        for c in tok.get("candidate_regions") or []:
            if not isinstance(c, dict):
                continue
            cid = str(c.get("candidate_id") or "")
            if not cid:
                continue
            item = by_id.setdefault(cid, {
                "candidate_id": cid,
                "bbox": c.get("bbox_normalized_1000"),
                "sources": c.get("sources") or [],
                "per_source": c.get("per_source") or {},
                "strong": bool(c.get("strong_candidate")),
                "overlap": c.get("overlap"),
            })
            if c.get("bbox_normalized_1000"):
                item["bbox"] = c.get("bbox_normalized_1000")
            if c.get("sources"):
                item["sources"] = c.get("sources")
            if c.get("per_source"):
                item["per_source"] = c.get("per_source")
            if c.get("strong_candidate"):
                item["strong"] = True
    return list(by_id.values())


def _version_view(rec: dict, sample: dict) -> dict:
    tr = _trace(rec)
    fv = tr.get("final_verdict") or {}
    proj = project_prediction(rec, tr)
    st = proj["final_status"]
    regions = rec.get("suspicious_regions") or fv.get("suspicious_regions") or []
    obj = (fv.get("validation_pipeline") or {}).get("objective_facts") or {}
    issues = []
    for chk in obj.get("checks") or []:
        if isinstance(chk, dict):
            for iss in chk.get("issues") or []:
                if isinstance(iss, dict):
                    issues.append(f"{iss.get('category')}:{iss.get('code')}")
    ek = fv.get("evidence_check") or {}
    for f in ek.get("findings") or []:
        if isinstance(f, dict):
            issues.append(str(f.get("kind") or "evidence_check"))
    conv = []
    for m in tr.get("conversations") or []:
        if isinstance(m, dict):
            conv.append({
                "from": m.get("from"),
                "value": str(m.get("value") or ""),
            })
    tool_order = rec.get("executed_order")
    if not tool_order:
        seq = []
        for tok in tr.get("evidence_chain") or []:
            if isinstance(tok, dict):
                nm = str(tok.get("call_id") or tok.get("source") or "")
                nm = nm.replace("_expert", "")
                if nm and nm not in seq:
                    seq.append(nm)
        tool_order = seq
    return {
        "sample_id": rec.get("sample_id"),
        "verdict": rec.get("verdict"),
        "local": rec.get("local_manipulation"),
        "report": rec.get("report") or fv.get("report") or "",
        "reasoning": rec.get("reasoning") or "",
        "synthesis": rec.get("synthesis") or fv.get("synthesis") or "",
        "certainty": rec.get("certainty"),
        "tool_order": tool_order,
        "first_tool": rec.get("first_tool"),
        "expert_calls": rec.get("expert_calls"),
        "model_turns": rec.get("model_turns"),
        "elapsed_s": rec.get("elapsed_s"),
        "regions": regions,
        "candidates": _candidates_from_trace(tr),
        "conversation": conv,
        "final_status": st,
        "failure_category": st.get("failure_category"),
        "failure_reason": st.get("failure_reason"),
        "validation_status": st.get("validation_status"),
        "verdict_accepted": st.get("verdict_accepted"),
        "synthesis_status": st.get("synthesis_status"),
        "report_generation_failed": st.get("report_generation_failed"),
        "objective_issues": sorted(set(issues)),
        "raw_overall": proj["raw_overall"],
        "raw_local": proj["raw_local"],
        "valid_overall": proj["valid_overall"],
        "valid_local": proj["valid_local"],
        "extra_final_used": bool(((fv.get("verdict_validation") or {}).get(
            "extra_final_only") or {}).get("used")),
        "report_check": fv.get("report_check"),
    }


def _correctness(v: dict, sample: dict):
    truth_o = sample.get("label")
    truth_l = sample.get("local_manipulation")
    accepted = bool(v["verdict_accepted"])
    overall_c = accepted and v["valid_overall"] == truth_o
    local_c = accepted and v["valid_local"] == truth_l
    mask = mask_data(sample)
    if mask and accepted and v["regions"]:
        loc = regions_iou(v["regions"], mask)
        hit = bool(loc.get("hit"))
        iou_b = loc.get("iou_bbox")
    else:
        hit = False
        iou_b = 0.0 if (truth_l == "Tampered" and accepted) else None
    return overall_c, local_c, hit, iou_b


def _build_items():
    # 60
    sm60 = _j(MANIFEST60, {}).get("samples", [])
    a0 = {}
    a0.update(_records_dir([BASELINE / "A1_16/records.json",
                            BASELINE / "A1_remaining44/records.json"]))
    a1 = _records_dir([
        A1FIX / "16/records.json", A1FIX / "16/records.jsonl",
        A1FIX / "remaining44/batch1/records.json",
        A1FIX / "remaining44/batch1/records.jsonl",
        A1FIX / "remaining44/batch2/records.json",
        A1FIX / "remaining44/batch2/records.jsonl",
    ])
    items60 = []
    for s in sm60:
        sid = s["sample_id"]
        if sid not in a1:
            continue
        items60.append({
            "scope": "60", "sample_id": sid, "dataset": s.get("dataset"),
            "content_class": "natural", "group": s.get("group"),
            "truth_overall": s.get("label"),
            "truth_local": s.get("local_manipulation"),
            "sample": s,
            "versions": [
                ("A0_main", a0.get(sid), None),
                ("A1-Fix", a1.get(sid), None),
            ],
        })
    # 80
    truth80 = {}
    for rows, base in ((_j(TRUTH50, []), "dataset/pilot50"),
                       (_j(TRUTH30, []), "dataset/eval30_standardized")):
        for t in rows:
            s = dict(t)
            s["local_manipulation"] = t.get("local")
            s["path"] = str(Path(base) / "images" / f"{t['sample_id']}.jpg")
            s["mask_path"] = (str(Path(base) / t["mask"])
                              if t.get("mask") else None)
            cls = ("document" if t.get("dataset") in
                   ("DocTamper", "AIForge-Doc-v2") else
                   "face" if t.get("dataset") in
                   ("OpenForensics", "FFHQ-FM-GAN", "FFHQ-FM-Diffusion") else
                   "natural")
            s["content_class"] = cls
            truth80[str(t["sample_id"])] = s
    b0 = _records_dir([CROSS / "B0_main" / ds / b / f
                       for ds in ("pilot50", "eval30_standardized")
                       for b in ("batch1", "batch2")
                       for f in ("records.json", "records.jsonl")])
    b1 = _records_dir([CROSS / "B1_A1Fix" / ds / b / f
                       for ds in ("pilot50", "eval30_standardized")
                       for b in ("batch1", "batch2")
                       for f in ("records.json", "records.jsonl")])
    items80 = []
    for sid, s in truth80.items():
        if sid not in b1:
            continue
        items80.append({
            "scope": "80", "sample_id": sid,
            "dataset": s.get("dataset"),
            "content_class": s.get("content_class"),
            "group": s.get("group"),
            "truth_overall": s.get("label"),
            "truth_local": s.get("local_manipulation"),
            "sample": s,
            "versions": [
                ("B0_main", b0.get(sid), None),
                ("B1_A1-Fix", b1.get(sid), None),
            ],
        })
    return items60, items80


def _flags_from_trace(tr: dict, sample: dict) -> dict:
    mask = mask_data(sample)
    if not mask:
        return {"trufor_hit": False, "pim_hit": False}
    hits = {"trufor": False, "pim": False}
    for tok in tr.get("evidence_chain") or []:
        if not isinstance(tok, dict):
            continue
        src = str(tok.get("source") or "").lower()
        key = "trufor" if "trufor" in src else "pim" if "pim" in src else None
        if not key:
            continue
        for c in tok.get("candidate_regions") or []:
            bbox = c.get("bbox_normalized_1000") if isinstance(c, dict) else None
            if bbox and regions_iou([{"bbox": bbox}], mask).get("hit"):
                hits[key] = True
    return {"trufor_hit": hits["trufor"], "pim_hit": hits["pim"]}


def _render_card(item: dict, idx: int, assets: Path, experts80: dict) -> dict:
    sid = item["sample_id"]
    s = item["sample"]
    slug = f"c{idx}_{_slug(sid)}"
    base_img = _load_img(_sample_path(s, "path"))
    mask_path = (_sample_path(s, "mask_path")
                 if s.get("local_manipulation") == "Tampered" else None)
    mask_img = _load_img(mask_path)
    ph_orig = _placeholder(PLACEHOLDER["orig"], assets / "_ph_orig.jpg")
    ph_mask = _placeholder(PLACEHOLDER["mask"], assets / "_ph_mask.jpg")
    ph_tf = _placeholder(PLACEHOLDER["trufor"], assets / "_ph_tf.jpg")
    ph_pim = _placeholder(PLACEHOLDER["pim"], assets / "_ph_pim.jpg")
    ph_cat = _placeholder(PLACEHOLDER["catnet"], assets / "_ph_cat.jpg")
    base_img = base_img or _load_img(ph_orig)
    asset_map = {}
    for vname, rec, _ in item["versions"]:
        if not rec:
            continue
        view = _version_view(rec, s)
        item.setdefault("_views", {})[vname] = view
        overlay = _draw_regions(
            _apply_mask(base_img, mask_img), view["regions"],
            (31, 119, 255) if vname.startswith(("A0", "B0")) else (255, 45, 85))
        fn = f"{slug}_{_slug(vname)}_overlay.jpg"
        _save_thumb(overlay, assets / fn)
        asset_map[f"{vname}_overlay"] = fn
    # GT mask
    if mask_img is not None:
        gt_img = _render_mask(mask_img, base_img.size)
        fn = f"{slug}_gt.jpg"
        _save_thumb(gt_img, assets / fn)
        asset_map["gt"] = fn
    else:
        asset_map["gt"] = ph_mask.name
    # expert maps
    src_maps = {}
    if item["scope"] == "60":
        for vname, rec, _ in item["versions"]:
            if rec:
                m = _artifact_paths(rec)
                for k in ("trufor_anomaly", "trufor_reliability", "pim"):
                    if m.get(k) and k not in src_maps:
                        src_maps[k] = m[k]
    else:
        m = _expert_maps_80(sid, experts80)
        src_maps.update({k: v for k, v in m.items() if v})
    for role, key in (("trufor_anomaly", "trufor_anomaly"),
                      ("trufor_reliability", "trufor_reliability"),
                      ("pim", "pim"), ("catnet", "catnet")):
        img = _load_img(src_maps.get(key))
        if img is None:
            asset_map[role] = ph_cat.name if role == "catnet" else (
                ph_pim.name if role == "pim" else ph_tf.name)
        else:
            fn = f"{slug}_{role}.jpg"
            _save_thumb(img, assets / fn)
            asset_map[role] = fn
    item["_asset_map"] = asset_map
    item["_slug"] = slug
    # tags and correctness
    v0 = item["_views"].get(item["versions"][0][0], {})
    v1 = item["_views"].get(item["versions"][1][0], {})
    c0 = _correctness(v0, s) if v0 else (False, False, False, None)
    c1 = _correctness(v1, s) if v1 else (False, False, False, None)
    tags = []
    if (not c0[0] and c1[0]) or (not c0[1] and c1[1]):
        tags.append("newly_correct")
    if (c0[0] and not c1[0]) or (c0[1] and not c1[1]):
        tags.append("new_miss_or_degraded")
    if s.get("label") == "Real" and (c1[0] is False or c1[1] is False):
        if v1.get("valid_overall") == "Fake" or v1.get("valid_local") == "Tampered":
            tags.append("Real_FP")
    if c1[1] and s.get("local_manipulation") == "Tampered" and not c1[2]:
        tags.append("label_correct_location_wrong")
    if s.get("local_manipulation") == "Tampered":
        flags = {}
        if item["scope"] == "80":
            flags = _expert_flags(sid, s, experts80)
        elif v1:
            flags = _flags_from_trace(_trace(item["versions"][1][1]), s)
        if flags.get("trufor_hit") or flags.get("pim_hit"):
            if not c1[1]:
                tags.append("expert_localized_model_rejected")
        if flags.get("catnet_hit") and not (flags.get("trufor_hit") or flags.get("pim_hit")):
            tags.append("catnet_supplement")
    if s.get("dataset") in ("DocTamper", "AIForge-Doc-v2"):
        tags.append("document")
    if s.get("content_class") == "face":
        tags.append("face")
    if not c1[0] and not c1[1]:
        tags.append("both_wrong_or_failed")
    if c0[1] and not c1[1]:
        tags.append("local_degraded")
    if not c0[1] and c1[1]:
        tags.append("local_improved")
    # validation/measurement/numeric issues
    for vname, v in item["_views"].items():
        if v.get("failure_category") not in (None, "none", "pass"):
            if v.get("failure_category") in ("objective_validation_failed",
                                             "correction_failed",
                                             "format_or_unparseable",
                                             "budget_exhausted_no_legal_verdict"):
                tags.append("validation_failure")
        if any(("misattributed" in x or "region" in x or "measurement" in x
                or "label" in x or "evidence" in x)
               for x in v.get("objective_issues") or []):
            tags.append("objective_issue")
    item["_tags"] = sorted(set(tags))
    item["_correctness"] = {"v0": {"overall": c0[0], "local": c0[1],
                                   "loc_hit": c0[2], "iou_bbox": c0[3]},
                            "v1": {"overall": c1[0], "local": c1[1],
                                   "loc_hit": c1[2], "iou_bbox": c1[3]}}
    return item


def _fmt_status(v: dict):
    if not v:
        return ""
    bits = []
    if v.get("verdict_accepted"):
        bits.append("accepted")
    else:
        bits.append(f"NOT accepted/{v.get('failure_category')}")
    if v.get("validation_status"):
        bits.append(v["validation_status"])
    if v.get("synthesis_status"):
        bits.append("synth=" + str(v["synthesis_status"]))
    if v.get("report_generation_failed"):
        bits.append("report_failed")
    return " · ".join(bits)


def _html_escape(x):
    return html.escape(str(x if x is not None else ""))


def _build_html(items, out_html: Path, assets_name: str):
    cards = []
    for idx, item in enumerate(items):
        s = item["sample"]
        sid = item["sample_id"]
        am = item["_asset_map"]
        slug = item["_slug"]
        views = item["_views"]
        vnames = [x[0] for x in item["versions"]]
        v0 = views.get(vnames[0], {})
        v1 = views.get(vnames[1], {})
        tags = item["_tags"]
        # filter attributes
        expert_pattern = "other"
        if v1:
            order = [str(x).lower() for x in (v1.get("tool_order") or [])]
            if "pim" in order and "trufor" in order:
                expert_pattern = "trufor+pim"
            elif "trufor" in order:
                expert_pattern = "trufor_only"
            elif "probe" in order:
                expert_pattern = "probe_only"
        change_type = tags[0] if tags else "unchanged"
        def img_tag(fn, alt, cls="thumb"):
            return (f'<img class="{cls}" loading="lazy" src="{assets_name}/{_html_escape(fn)}" '
                    f'alt="{_html_escape(alt)}" onclick="zoom(this.src,this.alt)">')
        def cand_table(v):
            rows = []
            for c in (v.get("candidates") or [])[:8]:
                ps = c.get("per_source") or {}
                resp = []
                for src, st in ps.items():
                    if isinstance(st, dict):
                        resp.append(f"{src}: m={st.get('mean_response')} r={st.get('reliability')}")
                rows.append(
                    "<tr><td>" + _html_escape(c.get("candidate_id")) +
                    "</td><td>" + _html_escape(c.get("bbox")) +
                    "</td><td>" + _html_escape(",".join(c.get("sources") or [])) +
                    "</td><td>" + _html_escape("; ".join(resp)) +
                    "</td></tr>")
            if not rows:
                return "<div class='muted'>无候选中继</div>"
            return ("<table class='mini'><tr><th>candidate</th><th>bbox</th>"
                    "<th>sources</th><th>per_source</th></tr>" + "".join(rows) + "</table>")
        def conv_html(v):
            chunks = []
            for m in v.get("conversation") or []:
                role = m.get("from")
                val = m.get("value") or ""
                chunks.append(f"<div class='msg {role}'><b>{_html_escape(role)}</b>"
                              f"<pre>{_html_escape(val)}</pre></div>")
            return ("<details class='conv'><summary>展开完整对话（"
                    f"{len(v.get('conversation') or [])} 条）</summary>"
                    + "".join(chunks) + "</details>")
        def ver_col(name, v):
            if not v:
                return f"<div class='vcol'><h4>{_html_escape(name)}</h4><div class='muted'>无记录</div></div>"
            correct = ""
            if name == vnames[0]:
                c = item["_correctness"]["v0"]
            else:
                c = item["_correctness"]["v1"]
            badges = (
                f"<span class='badge {'ok' if c['overall'] else 'bad'}'>overall "
                f"{_html_escape(v.get('valid_overall'))}</span> "
                f"<span class='badge {'ok' if c['local'] else 'bad'}'>local "
                f"{_html_escape(v.get('valid_local'))}</span> "
                f"<span class='badge {'ok' if c['loc_hit'] else 'muted'}'>loc_hit "
                f"{_html_escape(c['loc_hit'])}</span>")
            issues = ", ".join(v.get("objective_issues") or [])
            return f"""
            <div class="vcol">
              <h4>{_html_escape(name)}</h4>
              <div class="kv"><b>order</b> {_html_escape(v.get('tool_order'))} · turns {_html_escape(v.get('model_turns'))} · calls {_html_escape(v.get('expert_calls'))} · elapsed {_html_escape(v.get('elapsed_s'))}s</div>
              <div>{badges}</div>
              <div class="kv"><b>recorded</b> verdict={_html_escape(v.get('verdict'))} / local={_html_escape(v.get('local'))} / certainty={_html_escape(v.get('certainty'))}</div>
              <div class="kv"><b>status</b> {_html_escape(_fmt_status(v))} · extra_final={_html_escape(v.get('extra_final_used'))}</div>
              <div class="kv"><b>objective</b> {_html_escape(issues or '—')}</div>
              <div class="kv"><b>report</b></div><div class="report">{_html_escape(v.get('report'))}</div>
              <div class="kv"><b>synthesis</b></div><div class="report small">{_html_escape(v.get('synthesis'))}</div>
              <details><summary>reasoning / suspicious_regions / candidates</summary>
                <pre class="reason">{_html_escape(v.get('reasoning'))}</pre>
                <pre class="reason">{_html_escape(json.dumps(v.get('regions') or [], ensure_ascii=False, indent=2))}</pre>
                {cand_table(v)}
              </details>
              {conv_html(v)}
            </div>"""
        truth = f"{s.get('label')}/{s.get('local_manipulation')}"
        card = f"""
        <article class="card" id="{slug}" data-dataset="{_html_escape(item['dataset'])}"
          data-class="{_html_escape(item['content_class'])}" data-truth="{_html_escape(truth)}"
          data-scope="{_html_escape(item['scope'])}" data-tags="{_html_escape(' '.join(tags))}"
          data-pattern="{_html_escape(expert_pattern)}" data-change="{_html_escape(change_type)}">
          <header>
            <h3>{_html_escape(item['scope'])} · {_html_escape(item['dataset'])} · {_html_escape(sid)}</h3>
            <div class="muted">{_html_escape(item['content_class'])} · truth={_html_escape(truth)} · group={_html_escape(item.get('group'))}</div>
            <div class="tags">{''.join(f"<span class='tag'>{_html_escape(t)}</span>" for t in tags)}</div>
          </header>
          <div class="panels">
            <figure>{img_tag(am.get(f'{vnames[0]}_overlay','_ph_orig.jpg'), 'v0 overlay')}<figcaption>{_html_escape(vnames[0])} 原图+GT+regions</figcaption></figure>
            <figure>{img_tag(am.get(f'{vnames[1]}_overlay','_ph_orig.jpg'), 'v1 overlay')}<figcaption>{_html_escape(vnames[1])} 原图+GT+regions</figcaption></figure>
            <figure>{img_tag(am.get('gt','_ph_mask.jpg'),'GT mask')}<figcaption>GT 局部编辑掩码</figcaption></figure>
            <figure>{img_tag(am.get('trufor_anomaly','_ph_tf.jpg'),'TruFor anomaly')}<figcaption>TruFor 异常图</figcaption></figure>
            <figure>{img_tag(am.get('trufor_reliability','_ph_tf.jpg'),'TruFor reliability')}<figcaption>TruFor 可靠性图</figcaption></figure>
            <figure>{img_tag(am.get('pim','_ph_pim.jpg'),'PIM')}<figcaption>PIM 响应图</figcaption></figure>
            <figure>{img_tag(am.get('catnet','_ph_cat.jpg'),'CAT-Net')}<figcaption>CAT-Net 热图</figcaption></figure>
          </div>
          <div class="vers">
            {ver_col(vnames[0], v0)}
            {ver_col(vnames[1], v1)}
          </div>
        </article>"""
        cards.append((idx, card))
    datasets = sorted({i["dataset"] for i in items if i.get("dataset")})
    classes = sorted({i["content_class"] for i in items if i.get("content_class")})
    truth_vals = sorted({f"{i['truth_overall']}/{i['truth_local']}" for i in items})
    tag_vals = sorted({t for i in items for t in i["_tags"]})
    pattern_vals = ["trufor+pim", "trufor_only", "probe_only", "other"]
    JS_SCRIPT = """<script>
const ids=['f_scope','f_dataset','f_class','f_truth','f_tag','f_pattern']; const f={}; ids.forEach(x=>f[x]=document.getElementById(x));
function apply(){{
 let shown=0;
 document.querySelectorAll('.card').forEach(c=>{{
  let ok=true;
  if(f.f_scope.value && c.dataset.scope!==f.f_scope.value) ok=false;
  if(f.f_dataset.value && c.dataset.dataset!==f.f_dataset.value) ok=false;
  if(f.f_class.value && c.dataset.class!==f.f_class.value) ok=false;
  if(f.f_truth.value && c.dataset.truth!==f.f_truth.value) ok=false;
  if(f.f_tag.value && !(c.dataset.tags.split(' ').includes(f.f_tag.value))) ok=false;
  if(f.f_pattern.value && c.dataset.pattern!==f.f_pattern.value) ok=false;
  const q=document.getElementById('f_search').value.toLowerCase();
  if(q && !c.innerText.toLowerCase().includes(q)) ok=false;
  c.style.display=ok?'':'none'; if(ok) shown++;
 }});
 document.getElementById('shown').textContent='显示 '+shown+' / {len(items)}';
}}
ids.forEach(x=>f[x].addEventListener('change',apply));
document.getElementById('f_search').addEventListener('input',apply);
function zoom(src,alt){{document.getElementById('lightbox-img').src=src;document.getElementById('lightbox-img').alt=alt;document.getElementById('lightbox').style.display='flex';}}
apply();
</script>"""
    html_doc = f"""<!doctype html><html><head><meta charset="utf-8">
<title>§14.191/192/193 A1-Fix 60+80 审阅工作台</title>
<style>
body{{font-family:system-ui,-apple-system,Segoe UI,Arial,sans-serif;margin:16px;background:#f7f7f9;color:#222}}
h1{{margin:0 0 8px}} .filters{{position:sticky;top:0;background:#fff;padding:10px;border:1px solid #ddd;z-index:5;display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
select,input{{padding:4px}} .card{{background:#fff;border:1px solid #ddd;border-radius:8px;margin:14px 0;padding:10px}}
header h3{{margin:0 0 4px;font-size:16px}} .muted{{color:#666;font-size:12px}}
.tags{{margin-top:4px}} .tag{{display:inline-block;background:#eef2ff;color:#3730a3;border-radius:4px;padding:1px 6px;margin:2px;font-size:12px}}
.panels{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:8px;margin:8px 0}}
figure{{margin:0}} figure img{{width:100%;border:1px solid #ddd;cursor:zoom-in}} figcaption{{font-size:11px;color:#555}}
.vers{{display:grid;grid-template-columns:1fr 1fr;gap:12px}} .vcol{{border-top:2px solid #ddd;padding-top:6px;font-size:12px;min-width:0}}
.kv{{margin:3px 0}} .report{{white-space:pre-wrap;background:#fafafa;border:1px solid #eee;padding:5px;max-height:160px;overflow:auto}} .small{{font-size:11px}}
.badge{{display:inline-block;border-radius:4px;padding:1px 6px;font-size:11px;margin:2px;background:#eee}} .badge.ok{{background:#dcfce7;color:#166534}} .badge.bad{{background:#fee2e2;color:#991b1b}}
details{{margin:4px 0}} pre{{white-space:pre-wrap;word-break:break-word;font-size:11px;background:#f8f8f8;border:1px solid #eee;padding:5px;max-height:240px;overflow:auto}}
table.mini{{border-collapse:collapse;width:100%;font-size:10px}} table.mini td,table.mini th{{border:1px solid #ddd;padding:2px;vertical-align:top}}
.msg{{margin:4px 0}} .msg pre{{max-height:200px}} .msg.user{{border-left:3px solid #93c5fd;padding-left:5px}} .msg.gpt,.msg.assistant{{border-left:3px solid #fca5a5;padding-left:5px}}
#lightbox{{display:none;position:fixed;inset:0;background:rgba(0,0,0,.85);z-index:20;align-items:center;justify-content:center;cursor:zoom-out}} #lightbox img{{max-width:96vw;max-height:92vh}}
</style></head><body>
<h1>§14.191–§14.193 A1-Fix 统一审阅工作台（60图 + 跨域80图）</h1>
<div class="muted">共 {len(items)} 个样本。左侧两列分别为 v0 基线 / v1 A1-Fix；图片可点击放大；每版本包含工具顺序、首裁/结案、客观校验、候选与完整对话。资源均相对路径 <code>{_html_escape(assets_name)}/</code>。</div>
<div class="filters">
<label>范围<select id="f_scope"><option value="">全部</option><option>60</option><option>80</option></select></label>
<label>数据集<select id="f_dataset"><option value="">全部</option>{''.join(f'<option>{_html_escape(d)}</option>' for d in datasets)}</select></label>
<label>内容类<select id="f_class"><option value="">全部</option>{''.join(f'<option>{_html_escape(c)}</option>' for c in classes)}</select></label>
<label>真值<select id="f_truth"><option value="">全部</option>{''.join(f'<option>{_html_escape(d)}</option>' for d in truth_vals)}</select></label>
<label>变化/标签<select id="f_tag"><option value="">全部</option>{''.join(f'<option>{_html_escape(t)}</option>' for t in tag_vals)}</select></label>
<label>专家调用模式<select id="f_pattern"><option value="">全部</option>{''.join(f'<option>{_html_escape(p)}</option>' for p in pattern_vals)}</select></label>
<label>搜索<input id="f_search" placeholder="sample/dataset"></label>
<span id="shown"></span>
</div>
{''.join(c for _, c in cards)}
<div id="lightbox" onclick="this.style.display='none'"><img id="lightbox-img"></div>
{JS_SCRIPT}</body></html>"""
    out_html.write_text(html_doc, encoding="utf-8")
    return len(html_doc)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EXP / "workbench_14191.html"))
    args = ap.parse_args()
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    experts80 = _load_experts_80()
    items60, items80 = _build_items()
    all_items = items60 + items80
    # prioritize cases with tags, but include all
    rendered = []
    for idx, item in enumerate(all_items):
        rendered.append(_render_card(item, idx, ASSET_DIR, experts80))
    # order: priority tags first
    prio_tags = {"validation_failure", "objective_issue", "newly_correct",
                 "new_miss_or_degraded", "Real_FP", "catnet_supplement",
                 "expert_localized_model_rejected", "label_correct_location_wrong",
                 "both_wrong_or_failed"}
    rendered.sort(key=lambda x: (-len(set(x["_tags"]) & prio_tags),
                                 -len(x["_tags"]), x["scope"], str(x["dataset"]),
                                 x["sample_id"]))
    size = _build_html(rendered, Path(args.out), ASSET_DIR.name)
    print(json.dumps({
        "items60": len(items60), "items80": len(items80),
        "html_bytes": size, "assets": len(list(ASSET_DIR.glob('*.jpg'))),
        "html": str(args.out),
        "tag_counts": dict(collections.Counter(
            t for it in rendered for t in it["_tags"])),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
