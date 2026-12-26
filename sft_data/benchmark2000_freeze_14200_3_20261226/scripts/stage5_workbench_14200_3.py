#!/usr/bin/env python3
"""§14.200.3 frozen workbench: build static offline HTML review workbench for
frozen benchmark2000_v1 (formal 2000 frozen + independent reserve 200) and a
standalone ZIP. No server/network required; localStorage review state."""
from __future__ import annotations

import collections
import hashlib
import json
import math
import shutil
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path('/root/autodl-tmp/innovation_project/sft_data/benchmark2000_selection_14200_2_20261226/scripts')))
from common_14200_2 import (ROOT, DS, CONTENT_LABELS, jload, jwrite,
                            sha256_bytes, sha256_file, status_now)
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
WORK = EXP / 'work'
OUT = ROOT / 'dataset/benchmark2000_v1'
OLD = ROOT / 'dataset/benchmark2000_v1_candidate'
OLD_WORK = ROOT / 'sft_data/benchmark2000_selection_14200_2_20261226/work'
WB = OUT / "review/workbench"
ASSETS = WB / "assets"
ZIP_PATH = OUT / "review/benchmark2000_frozen_review_workbench_20261226.zip"


def _resize_max(im, max_side):
    if max(im.size) <= max_side:
        return im
    sc = max_side / float(max(im.size))
    return im.resize((max(1, int(round(im.size[0] * sc))),
                      max(1, int(round(im.size[1] * sc)))), Image.Resampling.LANCZOS)


def build_one_asset(it, ref_root):
    sid = it["sample_id"]
    role = it["role"]
    asset = {}
    img_path = OUT / it["image"]
    with Image.open(img_path) as im:
        im.load()
        rgb = im.convert("RGB")
        # thumb max 320 q80
        th = _resize_max(rgb, 320)
        p = ASSETS / "thumb" / f"{sid}.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        th.save(p, format="JPEG", quality=80, subsampling=2, optimize=True)
        asset["thumb"] = f"assets/thumb/{sid}.jpg"
        # large max 1024 q84
        lg = _resize_max(rgb, 1024)
        p = ASSETS / "large" / f"{sid}.jpg"
        p.parent.mkdir(parents=True, exist_ok=True)
        lg.save(p, format="JPEG", quality=84, subsampling=2, optimize=True)
        asset["large"] = f"assets/large/{sid}.jpg"
        mq = it.get("mask_qa")
        if mq and it.get("mask_rel"):
            mp = OUT / it["mask_rel"]
            with Image.open(mp) as m:
                m.load()
                if it["mask_kind"] == "weak_boundary_edgemask_rgb":
                    mask_img = m.convert("RGB")
                    mask_img = _resize_max(mask_img, 768)
                    p = ASSETS / "mask" / f"{sid}.png"
                    p.parent.mkdir(parents=True, exist_ok=True)
                    mask_img.save(p, format="PNG", optimize=True)
                    asset["mask"] = f"assets/mask/{sid}.png"
                    # weak overlay: blend edgemask colors
                    ov = _resize_max(rgb, 768).convert("RGBA")
                    mk = mask_img.resize(ov.size, Image.Resampling.NEAREST).convert("RGBA")
                    blended = Image.blend(ov, mk, 0.45).convert("RGB")
                    p = ASSETS / "overlay" / f"{sid}.jpg"
                    p.parent.mkdir(parents=True, exist_ok=True)
                    blended.save(p, format="JPEG", quality=82, subsampling=2, optimize=True)
                    asset["overlay"] = f"assets/overlay/{sid}.jpg"
                    asset["weak_mask"] = True
                else:
                    # preserve 3-level values / binary L mask
                    if m.mode not in ("L", "RGB", "RGBA", "LA"):
                        m = m.convert("L")
                    if it["mask_kind"] == "exact_pixel_3level":
                        # save original levels nearest resized
                        m_l = m.convert("L")
                        m_small = _resize_max_nearest(m_l, 768)
                        p = ASSETS / "mask" / f"{sid}.png"
                        p.parent.mkdir(parents=True, exist_ok=True)
                        m_small.save(p, format="PNG", optimize=True)
                        asset["mask"] = f"assets/mask/{sid}.png"
                        fg_full = np.asarray(m_l) > 0
                    else:
                        m_l = m.convert("L")
                        # normalize >0 to binary 0/255 for display
                        arr = (np.asarray(m_l) > 0).astype(np.uint8) * 255
                        m_bin = Image.fromarray(arr, mode="L")
                        m_small = _resize_max_nearest(m_bin, 768)
                        p = ASSETS / "mask" / f"{sid}.png"
                        p.parent.mkdir(parents=True, exist_ok=True)
                        m_small.save(p, format="PNG", optimize=True)
                        asset["mask"] = f"assets/mask/{sid}.png"
                        fg_full = arr > 0
                    # overlay 768
                    ov_rgb = _resize_max(rgb, 768)
                    arr_img = np.asarray(ov_rgb).copy()
                    m_rs = Image.fromarray((fg_full.astype(np.uint8) * 255), mode="L").resize(
                        (arr_img.shape[1], arr_img.shape[0]), Image.Resampling.NEAREST)
                    fm = np.asarray(m_rs) > 0
                    red = np.array([255, 0, 0], dtype=np.float32)
                    if fm.any():
                        arr_img[fm] = (arr_img[fm].astype(np.float32) * 0.48 + red * 0.52).astype(np.uint8)
                    p = ASSETS / "overlay" / f"{sid}.jpg"
                    p.parent.mkdir(parents=True, exist_ok=True)
                    Image.fromarray(arr_img).save(p, format="JPEG", quality=82,
                                                  subsampling=2, optimize=True)
                    asset["overlay"] = f"assets/overlay/{sid}.jpg"
                    # crop around mask bbox with margin
                    bbox = mq.get("mask_bbox_norm")
                    if bbox and rgb.size[0] > 1 and rgb.size[1] > 1:
                        w, h = rgb.size
                        x0, y0, x1, y1 = bbox
                        bw, bh = x1 - x0, y1 - y0
                        mx = max(bw * 0.45, 0.04)
                        my = max(bh * 0.45, 0.04)
                        cx0 = int(max(0, (x0 - mx) * w))
                        cy0 = int(max(0, (y0 - my) * h))
                        cx1 = int(min(w, (x1 + mx) * w))
                        cy1 = int(min(h, (y1 + my) * h))
                        if cx1 - cx0 >= 16 and cy1 - cy0 >= 16:
                            crop = rgb.crop((cx0, cy0, cx1, cy1))
                            crop = _resize_max(crop, 640)
                            p = ASSETS / "crop" / f"{sid}.jpg"
                            p.parent.mkdir(parents=True, exist_ok=True)
                            crop.save(p, format="JPEG", quality=84, subsampling=2, optimize=True)
                            asset["crop"] = f"assets/crop/{sid}.jpg"
        if it.get("reference_qa", {}).get("ref_available"):
            rp = Path(it["reference_qa"]["ref_path"])
            if rp.exists():
                p = ASSETS / "ref" / f"{sid}.jpg"
                p.parent.mkdir(parents=True, exist_ok=True)
                with Image.open(rp) as rim:
                    rim = rim.convert("RGB")
                    rim = _resize_max(rim, 1024)
                    rim.save(p, format="JPEG", quality=84, subsampling=2, optimize=True)
                asset["ref"] = f"assets/ref/{sid}.jpg"
    return sid, asset


def _resize_max_nearest(im, max_side):
    if max(im.size) <= max_side:
        return im
    sc = max_side / float(max(im.size))
    return im.resize((max(1, int(round(im.size[0] * sc))),
                      max(1, int(round(im.size[1] * sc)))),
                     Image.Resampling.NEAREST)


def _build_before_asset(old_sid, old_rel, cache):
    if old_sid in cache:
        return cache[old_sid]
    src = OLD / old_rel
    if not src.exists():
        cache[old_sid] = {}
        return {}
    with Image.open(src) as im:
        im.load(); rgb = im.convert("RGB")
        lg = _resize_max(rgb, 1024)
        p = ASSETS / "before" / f"{old_sid}.jpg"; p.parent.mkdir(parents=True, exist_ok=True)
        lg.save(p, format="JPEG", quality=84, subsampling=2, optimize=True)
        th = _resize_max(rgb, 320)
        p2 = ASSETS / "before_thumb" / f"{old_sid}.jpg"; p2.parent.mkdir(parents=True, exist_ok=True)
        th.save(p2, format="JPEG", quality=80, subsampling=2, optimize=True)
    cache[old_sid] = {"before_asset": f"assets/before/{old_sid}.jpg",
                      "before_thumb": f"assets/before_thumb/{old_sid}.jpg"}
    return cache[old_sid]

def build_data():
    formal = jload(OUT / "truth.json")
    reserve = jload(OUT / "reserve/truth.json")
    review = jload(OUT / "manifests/review_status.json")
    repmap = jload(OUT / "manifests/replacement_mapping.json")
    loc_scope = jload(OUT / "manifests/localization_scope_report.json")
    decapp = jload(OUT / "manifests/decision_application.json")
    iso_full = jload(OUT / "manifests/isolation_report.json")
    old_ext = jload(OLD_WORK / "extracted_records.json")
    ref_map = {}
    for role0 in ("formal", "reserve"):
        for it0 in old_ext[role0]:
            ref_map[it0["sample_id"]] = it0.get("reference_qa") or {"ref_available": False}
    old_man = {r["sample_id"]: r for r in (
        jload(OLD / "manifests/candidate_manifest.json") +
        jload(OLD / "manifests/reserve_manifest.json"))}
    items = [dict(t) for t in formal] + [dict(t) for t in reserve]
    for it in items:
        it.setdefault("role", "formal" if it in formal else "reserve")
    if WB.exists():
        shutil.rmtree(WB)
    for sub in ("thumb", "large", "mask", "overlay", "crop", "ref", "before", "before_thumb"):
        (ASSETS / sub).mkdir(parents=True, exist_ok=True)
    # attach reference_qa for old retained items (reference images not model input)
    for it in items:
        if not it.get("reference_qa"):
            it["reference_qa"] = ref_map.get(it["sample_id"], {"ref_available": False})
    # build before assets for replacement/retirement mapping
    before_cache = {}
    pair_rows = []
    for row in repmap["rows"]:
        old_sid = row["slot_old_sample_id"]
        old_rec = old_man.get(old_sid)
        old_rel = old_rec["image"] if old_rec else None
        if old_rel:
            ba = _build_before_asset(old_sid, old_rel, before_cache)
        else:
            ba = {}
        new_sid = row.get("replacement_sample_id") or ""
        pair_rows.append({
            "slot_role": row["role_slot"], "slot_old_sample_id": old_sid,
            "old_dataset": row.get("old_dataset"), "old_source_id": row.get("old_source_id"),
            "old_visual_class": row.get("content_class"), "old_truth": old_rec.get("truth_group") if old_rec else None,
            "old_mask_kind": old_rec.get("mask_kind") if old_rec else None,
            "batch": row.get("batch"), "order": row.get("order"),
            "module": row.get("module"), "truth_group": row.get("truth_group"),
            "removal_reason": row.get("removal_reason"),
            "replacement_kind": row.get("replacement_kind"),
            "replacement_sample_id": new_sid or None,
            "new_dataset": row.get("replacement_dataset"),
            "new_source_id": row.get("replacement_source_id"),
            "new_visual_class": row.get("replacement_visual_class"),
            "new_visual_note": row.get("replacement_visual_note"),
            "reason": row.get("replacement_visual_note"),
            "before_asset": ba.get("before_asset"),
            "before_thumb": ba.get("before_thumb"),
            "after_thumb": None, "after_large": None,
        })
    asset_map = {}
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(build_one_asset, it, WORK / "ref_std") for it in items]
        for i, f in enumerate(futs, start=1):
            sid, asset = f.result()
            asset_map[sid] = asset
            if i % 100 == 0:
                print(f"[assets] {i}/{len(items)} t={round(time.time()-t0,1)}s", flush=True)
    for p in pair_rows:
        ns = p.get("replacement_sample_id")
        if ns and ns in asset_map:
            p["after_thumb"] = asset_map[ns].get("thumb")
            p["after_large"] = asset_map[ns].get("large")
    module_labels = {"M1_whole_400": "M1 400 整图生成标准", "M2_local_600": "M2 600 局部篡改标准",
                     "M3_cross_1000": "M3 1000 跨领域泛化"}
    loc_by_sid = {}
    for r in formal + reserve:
        loc_by_sid[r["sample_id"]] = r
    pair_by_new = {}
    for p in pair_rows:
        if p.get("replacement_sample_id"):
            pair_by_new[p["replacement_sample_id"]] = p
    cases = []
    for it in items:
        sid = it["sample_id"]; role = it["role"]
        rv = review[role][sid]
        mq = it.get("mask_qa") or {}
        area = mq.get("mask_area_ratio", it.get("mask_area_ratio"))
        area_bin = ("weak_or_none" if area is None else
                    "small" if area < 0.02 else
                    "medium" if area <= 0.15 else "large")
        assets = asset_map[sid]
        vp = it.get("visual_pre_review") or {}
        dd = it.get("delegated_decision")
        rinfo = None
        p = pair_by_new.get(sid)
        if p:
            rinfo = {
                "old_sample_id": p["slot_old_sample_id"], "before_asset": p.get("before_asset"),
                "old_dataset": p.get("old_dataset"), "old_source_id": p.get("old_source_id"),
                "old_visual_class": p.get("old_visual_class"), "old_truth": p.get("old_truth"),
                "replacement_type": p.get("replacement_kind"), "reason": p.get("removal_reason"),
                "decision_source": it.get("replacement_decision_source"),
                "replacement_group": it.get("replacement_group"),
                "replacement_reason": it.get("replacement_reason"),
                "new_source_id": it.get("source_id"), "new_dataset": it.get("dataset"),
            }
        elif it.get("replacement_type") == "reserve_raw_refill":
            rinfo = {"old_sample_id": it.get("refill_for_vacant_reserve_sample_id"),
                     "before_asset": None, "replacement_type": "reserve_raw_refill",
                     "reason": it.get("replacement_reason")}
        change_kind = None
        if it.get("replacement_type") in ("reserve_promote", "raw_pool"):
            change_kind = "formal_replacement"
        elif it.get("replacement_type") == "reserve_raw_refill":
            change_kind = "reserve_refill"
        cc = it.get("content_class")
        cases.append({
            "key": sid, "sample_id": sid, "role": role,
            "candidate_id": it["candidate_id"],
            "module": it["module"], "module_label": module_labels.get(it["module"], it["module"]),
            "quota_row": it["quota_row"], "subquota": it["subquota"],
            "dataset": it["dataset"], "subsource": it["subsource"],
            "planned_dataset": it.get("planned_dataset"),
            "truth": it["truth_group"], "truth_label": it["label"],
            "overall_truth": it["label"], "local_truth": it["local"],
            "local": it["local"],
            "content_class": cc, "content_label": CONTENT_LABELS.get(cc, cc),
            "content_source": it.get("content_source"),
            "content_confidence": it.get("content_confidence"),
            "content_flags": it.get("content_flags", []),
            "auto_content_class": it.get("auto_content_class"),
            "auto_content_label": it.get("auto_content_label"),
            "auto_content_source": it.get("auto_content_source"),
            "auto_content_confidence": it.get("auto_content_confidence"),
            "auto_content_low_confidence": bool(it.get("auto_content_confidence") is not None and float(it.get("auto_content_confidence")) < 0.30),
            "visual_pre_review": vp, "visual_pre_review_changed": it.get("visual_pre_review_changed"),
            "delegated_decision": dd,
            "changed_in_14200_3": it.get("changed_in_14200_3"),
            "new_raw_in_14200_3": it.get("new_raw_in_14200_3"),
            "replacement_type": it.get("replacement_type"),
            "replacement_for_sample_id": it.get("replacement_for_sample_id"),
            "replacement_visual_note": it.get("replacement_visual_note"),
            "replacement_decision_source": it.get("replacement_decision_source"),
            "replacement_group": it.get("replacement_group"),
            "replacement_reason": it.get("replacement_reason"),
            "replacement_info": rinfo, "change_kind": change_kind,
            "era_bin": it["era_bin"], "era_year": it["era_year"],
            "generator": it["generator"], "edit_method": it["edit_method"],
            "edit_detail": it["edit_detail"], "source_id": it["source_id"],
            "source_key": it["source_key"], "base_group": it["base_group"],
            "donor_group": it.get("donor_group"),
            "columbia_source_map": it.get("columbia_source_map"),
            "history_unseen_dataset": bool(it["history_unseen_dataset"]),
            "isolation_class": ("history_unseen_dataset" if it["history_unseen_dataset"] else "seen_dataset_new_sample"),
            "substitution": it["substitution"], "substitution_note": it["substitution_note"],
            "batch": it.get("batch"), "order": it.get("order"),
            "reserve_order": it.get("reserve_order"),
            "mask_kind": it["mask_kind"], "mask_quality": it["mask_quality"],
            "mask_area": area, "mask_area_pct": round(area * 100, 3) if area is not None else None,
            "area_bin": area_bin, "multi_region": mq.get("multi_region"),
            "mask_components": mq.get("mask_components_significant"),
            "mask_bbox_norm": mq.get("mask_bbox_norm"),
            "width": it["final_width"], "height": it["final_height"],
            "original_width": it["original_width"], "original_height": it["original_height"],
            "resized": it["resized"], "scale": it["scale"],
            "orig_format": it["original_format"],
            "orig_sha": it["original_image_sha256"], "std_sha": it["final_image_sha256"],
            "quality_flags": it.get("quality_flags", []),
            "mask_flags": it.get("mask_flags", []),
            "auto_check_status": rv["auto_check_status"],
            "auto_check_passed": rv["auto_check_passed"],
            "auto_serious_reasons": rv["auto_check_serious_reasons"],
            "auto_flags": rv["auto_informational_flags"],
            "needs_human_decision": rv["needs_human_decision"],
            "decision_reasons": rv["decision_reasons"],
            "near_duplicate_suspected": rv["near_duplicate_suspected"],
            "near_duplicate_matches": rv["near_duplicate_matches"],
            "bbox_iou_applicable": it.get("bbox_iou_applicable"),
            "mask_iou_applicable": it.get("mask_iou_applicable"),
            "observation_bbox_iou_applicable": it.get("observation_bbox_iou_applicable"),
            "observation_mask_iou_applicable": it.get("observation_mask_iou_applicable"),
            "localization_primary_metric_eligible": it.get("localization_primary_metric_eligible"),
            "localization_scope": it.get("localization_scope"),
            "mask_subsets": it.get("mask_subsets", []),
            "imd2020_localization_ambiguous": it.get("imd2020_localization_ambiguous", False),
            "reference_available": it["reference_available"],
            "assets": assets,
        })
    f_list = [c for c in cases if c["role"] == "formal"]
    r_list = [c for c in cases if c["role"] == "reserve"]
    def count(cs, key): return dict(collections.Counter(c[key] for c in cs))
    datasets = sorted({c["dataset"] for c in cases})
    content_truth_formal = {f"{t}/{cl}": sum(1 for c in f_list if c["truth"] == t and c["content_class"] == cl)
                            for t in ("R", "G", "T", "E") for cl in CONTENT_LABELS if cl != "uncertain"}
    content_truth_reserve = {f"{t}/{cl}": sum(1 for c in r_list if c["truth"] == t and c["content_class"] == cl)
                             for t in ("R", "G", "T", "E") for cl in CONTENT_LABELS if cl != "uncertain"}
    target_content_formal_actual = {t: {cl: sum(1 for c in f_list if c["truth"] == t and c["content_class"] == cl)
                                        for cl in CONTENT_LABELS if cl != "uncertain"} for t in ("R", "G", "T", "E")}
    target_content_reserve_actual = {t: {cl: sum(1 for c in r_list if c["truth"] == t and c["content_class"] == cl)
                                         for cl in CONTENT_LABELS if cl != "uncertain"} for t in ("R", "G", "T", "E")}
    auto_summary = {
        "formal": dict(collections.Counter(c["auto_check_status"] for c in f_list)),
        "reserve": dict(collections.Counter(c["auto_check_status"] for c in r_list)),
        "formal_needs_human": sum(1 for c in f_list if c["needs_human_decision"]),
        "reserve_needs_human": sum(1 for c in r_list if c["needs_human_decision"]),
        "formal_reason_counts": dict(collections.Counter(r for c in f_list for r in c["decision_reasons"])),
        "reserve_reason_counts": dict(collections.Counter(r for c in r_list for r in c["decision_reasons"])),
    }
    iso = iso_full
    manifest_sha_c = sha256_file(OUT / "manifests/candidate_manifest.csv")
    manifest_sha_r = sha256_file(OUT / "manifests/reserve_manifest.csv")
    frozen_info = {
        "status": "FROZEN", "frozen_path": "dataset/benchmark2000_v1",
        "candidate_dir_retained": "dataset/benchmark2000_v1_candidate",
        "formal_n": len(f_list), "reserve_n": len(r_list),
        "reserve_independent": True,
        "manifest_candidate_sha256": manifest_sha_c,
        "manifest_reserve_sha256": manifest_sha_r,
        "inputs_formal_sha256": sha256_file(OUT / "inputs.json"),
        "inputs_reserve_sha256": sha256_file(OUT / "reserve/inputs.json"),
        "truth_formal_sha256": sha256_file(OUT / "truth.json"),
        "truth_reserve_sha256": sha256_file(OUT / "reserve/truth.json"),
        "formal_visual_content_distribution": count(f_list, "content_class"),
        "approved_formal_visual_distribution": {
            "person_face": 468, "document_text": 218, "nature_animals_plants": 332,
            "architecture_city_transport": 336, "products_food_indoor": 311,
            "activity_sports_news_complex": 335},
        "formal_distribution_matches_approved": count(f_list, "content_class") == {
            "person_face": 468, "document_text": 218, "nature_animals_plants": 332,
            "architecture_city_transport": 336, "products_food_indoor": 311,
            "activity_sports_news_complex": 335},
        "auto_vs_visual_changed_n": sum(1 for c in cases if c.get("visual_pre_review_changed")),
        "replacement_summary": {
            "formal_replacements_n": repmap["formal_replacements_n"],
            "reserve_refills_n": repmap["reserve_refills_n"],
            "retired_reserve_n": repmap["retired_reserve_n"],
            "promoted_reserve_n": repmap["promoted_reserve_n"],
            "new_raw_total_n": sum(1 for c in cases if c.get("new_raw_in_14200_3")),
            "changed_formal_n": sum(1 for c in f_list if c.get("changed_in_14200_3")),
            "changed_reserve_n": sum(1 for c in r_list if c.get("changed_in_14200_3")),
            "delegated_decisions_actions": dict(collections.Counter(
                v.get("action") for v in decapp["decisions"].values())),
            "preferred_overridden_by_extra_dedup": decapp.get("preferred_overridden_by_extra_dedup", []),
        },
        "localization_scope": {
            "definitions": loc_scope.get("definitions", {}),
            "imd2020_localization_ambiguity_sample_ids": loc_scope.get("imd2020_localization_ambiguity_sample_ids", []),
            "formal": loc_scope["formal"],
            "reserve": loc_scope["reserve"],
        },
    }
    data = {
        "schema": "benchmark2000_frozen_workbench_data/1",
        "generated_at": status_now(),
        "formal_n": len(f_list), "reserve_n": len(r_list), "total_n": len(cases),
        "frozen_info": frozen_info,
        "targets": {
            "module": {"M1_whole_400": 400, "M2_local_600": 600, "M3_cross_1000": 1000},
            "truth": {"R": 800, "G": 400, "T": 650, "E": 150},
            "reserve_truth": {"R": 80, "G": 40, "T": 65, "E": 15},
            "content_truth_formal": target_content_formal_actual,
            "content_truth_reserve": target_content_reserve_actual,
            "era_formal": {"2000-2009": 100, "2010-2016": 300, "2017-2021": 350,
                           "2022-2023": 500, "2024-2026": 750},
        },
        "summary": {
            "datasets": datasets,
            "modules": sorted(count(f_list, "module")),
            "module_counts_formal": count(f_list, "module"),
            "truth_counts_formal": count(f_list, "truth"),
            "truth_counts_reserve": count(r_list, "truth"),
            "dataset_counts_formal": count(f_list, "dataset"),
            "dataset_counts_reserve": count(r_list, "dataset"),
            "dataset_truth_formal": {f"{d}/{t}": n for (d, t), n in sorted(collections.Counter(
                (c["dataset"], c["truth"]) for c in f_list).items())},
            "content_counts_formal": count(f_list, "content_class"),
            "content_truth_formal": content_truth_formal,
            "content_counts_reserve": count(r_list, "content_class"),
            "content_truth_reserve": content_truth_reserve,
            "era_counts_formal": count(f_list, "era_bin"),
            "era_counts_reserve": count(r_list, "era_bin"),
            "edit_methods_formal": count(f_list, "edit_method"),
            "generators_formal": count(f_list, "generator"),
            "mask_kinds_formal": count(f_list, "mask_kind"),
            "mask_kinds_reserve": count(r_list, "mask_kind"),
            "area_bins_formal": count([c for c in f_list if c["mask_kind"] != "none"], "area_bin"),
            "multi_region_formal": dict(collections.Counter(
                str(c["multi_region"]) for c in f_list if c["mask_kind"] != "none")),
            "auto_summary": auto_summary,
            "frozen_info": frozen_info,
            "isolation": {
                "selected_consistency_failures": iso["standardization_consistency"]["failures_n"],
                "mask_file_failures": iso["mask_file_checks"]["failures_n"],
                "raw_duplicate_groups": iso["hash_duplicates_within_selected"]["raw_sha_duplicate_groups"],
                "std_duplicate_groups": iso["hash_duplicates_within_selected"]["std_sha_duplicate_groups"],
                "within_near_pairs": iso["within_selected_near_duplicates"]["total_pairs"],
                "formal_reserve_near_pairs": iso["within_selected_near_duplicates"]["formal_reserve_pairs"],
                "hist_same_source_rows": iso["selected_vs_history_near_duplicates"]["same_source_rows_n"],
                "hist_unexpected_rows": iso["selected_vs_history_near_duplicates"]["unexpected_rows_n"],
                "exact_unexpected": iso["exact_sha_overlap_vs_history"]["rows_n"] - iso["exact_sha_overlap_vs_history"]["same_source_rows_n"],
                "blacklist_n": iso["excluded_before_selection_or_stage3"]["selection_blacklist"].get("n"),
                "historical_refs": iso["historical_population"]["n_entries"],
                "base_donor_group_duplicates_n": sum(
                    iso["source_base_donor_group_isolation"][k]["duplicate_groups_n"]
                    for k in ("source_id", "source_key", "base_group", "donor_group")),
                "columbia_auth_tile_dup_groups": iso["columbia_component_isolation"]["auth_tile_duplicate_groups_n"],
                "columbia_auth_tile_uses_n": iso["columbia_component_isolation"]["auth_tile_uses_n"],
                "label_leakage_violations_n": iso["anonymized_input_leakage_check"]["violations_n"],
                "genimage47_unchanged": iso["genimage_47_strict_isolation_audit"]["all_final_shas_unchanged"],
            },
            "quality": {
                "formal_auto_pass": sum(1 for c in f_list if c["auto_check_passed"]),
                "formal_needs_human": sum(1 for c in f_list if c["needs_human_decision"]),
                "formal_masks": sum(1 for c in f_list if c["mask_kind"] != "none"),
                "formal_exact_binary": sum(1 for c in f_list if c["mask_kind"] == "exact_pixel_binary"),
                "formal_exact_3level": sum(1 for c in f_list if c["mask_kind"] == "exact_pixel_3level"),
                "formal_request_region": sum(1 for c in f_list if c["mask_kind"] == "exact_pixel_request_region"),
                "formal_polygon": sum(1 for c in f_list if c["mask_kind"] == "polygon_rasterized"),
                "formal_weak_boundary": sum(1 for c in f_list if c["mask_kind"] == "weak_boundary_edgemask_rgb"),
                "formal_bbox_iou_applicable": sum(1 for c in f_list if c["bbox_iou_applicable"]),
                "formal_mask_iou_applicable": sum(1 for c in f_list if c["mask_iou_applicable"]),
                "cross_domain_unseen_formal": sum(1 for c in f_list if c["module"] == "M3_cross_1000" and c["history_unseen_dataset"]),
            },
        },
        "replacement_pairs": pair_rows,
        "cases": cases,
    }
    jwrite(WB / "data.js.tmp.json", data)
    (WB / "data.js").write_text(
        "window.WB_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    (WB / "data.js.tmp.json").unlink()
    return data

HTML = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>§14.200.3 冻结2000+独立候补200 数据审核工作台</title>
<style>
:root{--bg:#f3f5f8;--panel:#fff;--panel2:#f8fafc;--line:#d9e0e8;--txt:#18212b;--muted:#64707d;--accent:#1d4ed8;--good:#15803d;--warn:#b45309;--bad:#b91c1c;--r:#0f766e;--g:#1d4ed8;--t:#b45309;--e:#7c3aed;--thumb:200px}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:12.5px/1.42 system-ui,"Segoe UI","Noto Sans CJK SC",sans-serif}
header{position:sticky;top:0;z-index:10;background:#14202e;color:#eef3f8;padding:8px 14px;box-shadow:0 1px 4px rgba(0,0,0,.25)}
header h1{font-size:15px;margin:0 0 2px;font-weight:700}
.sub{font-size:11px;color:#b7c4d2}
.toprow{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:6px}
.tab{background:#223247;color:#dce7f3;border:1px solid #354b63;border-radius:6px;padding:4px 9px;cursor:pointer;font-size:11.5px}
.tab.on{background:#2563eb;border-color:#60a5fa;color:#fff;font-weight:700}
.badge{display:inline-block;font-size:10px;border-radius:10px;padding:1px 6px;background:#e2e8f0;color:#334155;white-space:nowrap}
.badge.r{background:#ccfbf1;color:#115e59}.badge.g{background:#dbeafe;color:#1e40af}.badge.t{background:#fef3c7;color:#92400e}.badge.e{background:#ede9fe;color:#5b21b6}
.badge.good{background:#dcfce7;color:#166534}.badge.warn{background:#fef3c7;color:#92400e}.badge.bad{background:#fee2e2;color:#991b1b}
.toolbar{background:var(--panel);border-bottom:1px solid var(--line);padding:7px 12px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;position:sticky;top:73px;z-index:8}
.toolbar select,.toolbar input[type=search],.toolbar input[type=number],.modal select,.modal textarea,.modal input[type=text]{background:#fff;border:1px solid var(--line);border-radius:5px;padding:4px 6px;font-size:11.5px;color:var(--txt)}
.toolbar input[type=search]{min-width:220px;flex:1 1 220px}
.toolbar button,.btn{background:#eef2f7;border:1px solid var(--line);border-radius:5px;padding:4px 8px;font-size:11px;cursor:pointer;color:#233046}
.toolbar button:hover,.btn:hover{background:#e2e9f1}
.btn.primary{background:#2563eb;color:#fff;border-color:#1d4ed8}.btn.good{background:#15803d;color:#fff;border-color:#166534}.btn.bad{background:#b91c1c;color:#fff;border-color:#991b1b}
main{padding:10px 12px 40px}
.overview{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:10px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px}
.panel h2{font-size:13px;margin:0 0 6px}
.statgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:6px}
.stat{background:var(--panel2);border:1px solid var(--line);border-radius:6px;padding:6px 8px}
.stat .n{font-size:19px;font-weight:800;color:#0f172a}.stat .l{font-size:10.5px;color:var(--muted)}
table.tbl{width:100%;border-collapse:collapse;font-size:11px}
.tbl th,.tbl td{border-bottom:1px solid #e5eaf0;padding:2px 4px;text-align:left;vertical-align:top}
.tbl th{color:var(--muted);font-weight:600;background:#f8fafc}
.tbl td.num,.tbl th.num{text-align:right;font-variant-numeric:tabular-nums}
.bar{height:7px;background:#e5eaf0;border-radius:4px;overflow:hidden;min-width:60px;display:inline-block;vertical-align:middle;margin-left:4px}
.bar i{display:block;height:100%;background:#3b82f6}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(var(--thumb),1fr));gap:7px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:7px;padding:5px;cursor:pointer;display:flex;flex-direction:column;gap:4px;transition:box-shadow .12s}
.card:hover{box-shadow:0 2px 9px rgba(15,23,42,.16);border-color:#93c5fd}
.thumbwrap{position:relative;background:#0b1016;border-radius:5px;overflow:hidden;aspect-ratio:var(--thumb)/calc(var(--thumb)*.72);display:flex;align-items:center;justify-content:center}
.thumbwrap img{width:100%;height:100%;object-fit:contain;display:block}
.cardsid{font-size:10px;font-family:ui-monospace,Consolas,monospace;color:#0f172a;word-break:break-all;font-weight:700}
.cardmeta{font-size:10px;color:var(--muted);line-height:1.28;word-break:break-word}
.badges{display:flex;gap:3px;flex-wrap:wrap}
.card .flagbadge{font-size:9px;padding:0 4px;border-radius:8px;background:#fee2e2;color:#991b1b;border:1px solid #fecaca}
.card .flagbadge.info{background:#e0f2fe;color:#075985;border-color:#bae6fd}
.card .flagbadge.ok{background:#dcfce7;color:#166534;border-color:#bbf7d0}
.humanbadge{position:absolute;top:4px;left:4px;font-size:9px;padding:1px 5px;border-radius:8px;font-weight:700}
.h-pass{background:#15803d;color:#fff}.h-replace{background:#b91c1c;color:#fff}.h-uncertain{background:#b45309;color:#fff}.h-pending{background:#475569;color:#fff}.h-adjust{background:#7c3aed;color:#fff}
.pager{display:flex;gap:5px;align-items:center;flex-wrap:wrap;margin:8px 0}
.pager button{padding:3px 8px}
.modal{display:none;position:fixed;inset:0;background:rgba(4,9,16,.78);z-index:50;padding:14px;overflow:auto}
.modal.open{display:block}
.modalbox{max-width:1500px;margin:0 auto;background:#fff;border-radius:9px;padding:12px;position:relative}
.modalclose{position:fixed;top:12px;right:16px;background:#111827;color:#fff;border:0;border-radius:50%;width:34px;height:34px;font-size:20px;cursor:pointer;z-index:60}
.mtop{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(320px,.9fr);gap:12px}
@media(max-width:1000px){.mtop{grid-template-columns:1fr}.toolbar{top:92px}}
.viewer{background:#0b1016;border-radius:7px;padding:7px;min-height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px}
.viewer img{max-width:100%;max-height:66vh;object-fit:contain;display:block}
.viewer .cap{color:#cbd5e1;font-size:11px}
.sidebyside{display:grid;grid-template-columns:1fr 1fr;gap:7px;width:100%}
.sidebyside figure{margin:0;background:#0b1016;border-radius:5px;padding:4px;text-align:center}
.sidebyside img{width:100%;max-height:60vh;object-fit:contain}
.sidebyside figcaption{color:#cbd5e1;font-size:10px;margin-top:3px}
.thumbbar{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}
.thumbbar figure{margin:0;width:118px;background:#0b1016;border-radius:5px;padding:3px;text-align:center;cursor:pointer;border:2px solid transparent}
.thumbbar figure.on{border-color:#60a5fa}
.thumbbar img{width:100%;height:82px;object-fit:contain;display:block}
.thumbbar figcaption{font-size:9px;color:#cbd5e1;line-height:1.15}
.metatable{width:100%;border-collapse:collapse;font-size:11px;margin:5px 0}
.metatable th,.metatable td{border-bottom:1px solid #e5eaf0;padding:2px 4px;text-align:left;vertical-align:top;word-break:break-word}
.metatable th{width:105px;color:var(--muted);font-weight:600}
.reviewbox{background:#f8fafc;border:1px solid var(--line);border-radius:7px;padding:8px;margin-top:8px}
.reviewbox h3{font-size:12.5px;margin:0 0 5px}
.revbtns{display:flex;gap:4px;flex-wrap:wrap;margin-bottom:5px}
.revbtns button.on{box-shadow:0 0 0 2px #2563eb inset;font-weight:700}
.revblock{background:#f8fafc;border:1px solid var(--line);border-radius:6px;padding:6px;margin-top:8px}
.reslist{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:5px;max-height:250px;overflow:auto}
.resitem{border:1px solid var(--line);border-radius:5px;padding:4px;font-size:10px;background:#fff}
.resitem img{width:100%;height:78px;object-fit:contain;background:#0b1016;display:block;border-radius:3px}
.resitem.sel{border-color:#7c3aed;box-shadow:0 0 0 1px #7c3aed inset}
.small{font-size:10.5px;color:var(--muted)}
.mono{font-family:ui-monospace,Consolas,monospace;font-size:10.5px;word-break:break-all}
.note{font-size:11px;color:#334155;white-space:pre-wrap}
.statusmsg{position:fixed;bottom:14px;left:50%;transform:translateX(-50%);background:#14202e;color:#fff;padding:7px 14px;border-radius:7px;font-size:12px;z-index:99;display:none}
details summary{cursor:pointer;color:#1d4ed8;font-size:11px}
.frozenbanner{grid-column:1/-1;background:#ecfdf5;border:1px solid #86efac;border-radius:8px;padding:9px 12px}
.frozenbanner h2{color:#166534;margin:0 0 5px}
.pairgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(430px,1fr));gap:9px}
.pairbox{background:#fff;border:1px solid var(--line);border-radius:7px;padding:7px}
.pairimgs{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.pairimgs figure{margin:0;background:#0b1016;border-radius:4px;padding:3px;text-align:center}
.pairimgs img{width:100%;height:170px;object-fit:contain;display:block}
.pairimgs figcaption{font-size:9.5px;color:#cbd5e1;padding:2px}
.pairmeta{font-size:10px;color:#334155;margin-top:4px;line-height:1.35}
.diffnew{color:#166534;font-weight:700}.difauto{color:#92400e}
pre{white-space:pre-wrap;word-break:break-word;font-size:10.5px;background:#f1f5f9;border:1px solid var(--line);border-radius:5px;padding:5px;max-height:240px;overflow:auto}
</style></head>
<body>
<div id="app"></div>
<div id="modal" class="modal"><button class="modalclose" id="modalclose">×</button><div class="modalbox" id="modalbox"></div></div>
<div class="statusmsg" id="statusmsg"></div>
<script src="data.js"></script>
<script src="app.js"></script>
</body></html>
"""

APP_JS = r"""
(function(){
'use strict';
const D = window.WB_DATA;
const LS_KEY = 'benchmark2000_review_v1_frozen';
const STATUS_OPTS = [
 ['pass','通过'],['replace','需替换'],['truth_uncertain','真值存疑'],
 ['mask_uncertain','掩码存疑'],['content_adjust','内容分类调整'],['pending','待进一步确认']
];
const CONTENT_OPTS = [
 ['person_face','人物、人脸'],['document_text','文档、票据、海报、场景文字'],
 ['nature_animals_plants','风景、动物、植物'],['architecture_city_transport','建筑、城市、交通'],
 ['products_food_indoor','商品、食物、室内物品'],['activity_sports_news_complex','活动、体育、新闻、复杂合成']
];
const CONTENT_LABELS = Object.fromEntries(CONTENT_OPTS);
const TRUTH_LABEL = {R:'R 真实未编辑',G:'G 完整AI生成',T:'T 真实底图局部篡改',E:'E AI底图二次编辑'};
const MODULE_SHORT = {M1_whole_400:'400整图',M2_local_600:'600局部',M3_cross_1000:'1000跨域'};
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function fmt(v,d){const n=Number(v);return isFinite(n)?n.toFixed(d):'—';}
function emptyState(){return {reviews:{},replacements:{},ui:{thumb:200,pageSize:60,tab:'overview',sort:'batch'}};}
let memState=null;
function loadState(){
  if(memState) return memState;
  let st=emptyState();
  try{const raw=window.localStorage.getItem(LS_KEY); if(raw){const p=JSON.parse(raw); if(p&&typeof p==='object'){st=Object.assign(st,p); st.reviews=p.reviews||{}; st.replacements=p.replacements||{}; st.ui=Object.assign({thumb:200,pageSize:60,tab:'overview',sort:'batch'},p.ui||{});}}}catch(e){}
  memState=st; return st;
}
function saveState(st){
  memState=st;
  try{window.localStorage.setItem(LS_KEY,JSON.stringify(st));}catch(e){}
  return st;
}
function setDecision(st,sid,status,note,adjust){
  st.reviews[sid]={status:status||'',note:note||'',content_adjust:adjust||'',updated_at:new Date().toISOString()};
  if(!status && !note && !adjust) delete st.reviews[sid];
  saveState(st); return st;
}
function clearDecision(st,sid){delete st.reviews[sid]; saveState(st); return st;}
function setReplacement(st,formalSid,reserveSid){
  if(reserveSid) st.replacements[formalSid]=reserveSid; else delete st.replacements[formalSid];
  saveState(st); return st;
}
function getArea(c){return (c.mask_area==null)?null:Number(c.mask_area)*100;}
function matchFilters(c, f, st){
  if(!f) return true;
  if(f.needsHuman && !c.needs_human_decision) return false;
  if(f.role && f.role!=='all' && c.role!==f.role) return false;
  if(f.module && c.module!==f.module) return false;
  if(f.dataset && c.dataset!==f.dataset) return false;
  if(f.truth && c.truth!==f.truth) return false;
  if(f.content && c.content_class!==f.content) return false;
  if(f.era && c.era_bin!==f.era) return false;
  if(f.edit && c.edit_method!==f.edit) return false;
  if(f.maskKind && c.mask_kind!==f.maskKind) return false;
  if(f.areaBin && c.area_bin!==f.areaBin) return false;
  if(f.areaMin!=null && f.areaMin!=='' && isFinite(Number(f.areaMin))){const a=getArea(c); if(a==null||a<Number(f.areaMin)) return false;}
  if(f.areaMax!=null && f.areaMax!=='' && isFinite(Number(f.areaMax))){const a=getArea(c); if(a==null||a>Number(f.areaMax)) return false;}
  if(f.unseen && String(c.history_unseen_dataset)!==f.unseen) return false;
  if(f.change){
    if(f.change==='changed'){ if(!c.changed_in_14200_3) return false; }
    else if(f.change==='formal_replace'){ if(c.change_kind!=='formal_replacement') return false; }
    else if(f.change==='reserve_refill'){ if(c.change_kind!=='reserve_refill') return false; }
    else if(f.change==='new_raw'){ if(!c.new_raw_in_14200_3) return false; }
    else if(f.change==='none'){ if(c.changed_in_14200_3) return false; }
  }
  if(f.locScope){
    if(f.locScope==='imd_ambiguity'){ if(!c.imd2020_localization_ambiguous) return false; }
    else if(c.localization_scope!==f.locScope) return false;
  }
  if(f.risk && f.risk!=='all'){
    if(f.risk==='near_dup' && !c.near_duplicate_suspected) return false;
    if(f.risk==='mask_large' && !(c.mask_flags||[]).some(x=>x==='mask_large_gt80pct'||x==='mask_near_full')) return false;
    if(f.risk==='content_low' && !c.auto_content_low_confidence) return false;
    if(f.risk==='quality_anomaly' && !c.needs_human_decision) return false;
    if(f.risk==='no_suspected' && c.needs_human_decision) return false;
  }
  if(f.reviewStatus && f.reviewStatus!=='all'){
    const rv=(st.reviews||{})[c.sample_id];
    const stat=(rv&&rv.status)||'';
    if(f.reviewStatus==='unreviewed'){ if(stat) return false; }
    else if(f.reviewStatus==='needs_human'){ if(!c.needs_human_decision) return false; }
    else if(stat!==f.reviewStatus) return false;
  }
  if(f.q){
    const q=String(f.q).trim().toLowerCase();
    if(q){
      const hay=[c.sample_id,c.candidate_id,c.source_id,c.source_key,c.dataset,c.subsource,c.edit_method,c.generator,c.content_label,c.content_class,c.auto_content_label,c.auto_content_class,c.truth_label,c.mask_kind,c.quota_row,c.localization_scope,c.replacement_type,c.replacement_for_sample_id,(c.delegated_decision?JSON.stringify(c.delegated_decision):''),(c.visual_pre_review?JSON.stringify(c.visual_pre_review):''),(c.auto_serious_reasons||[]).join(' '),(c.decision_reasons||[]).join(' '),((st.reviews||{})[c.sample_id]||{}).note||''].join(' ').toLowerCase();
      if(!hay.includes(q)) return false;
    }
  }
  return true;
}
function sortCases(arr, sortKey){
  const a=arr.slice();
  if(sortKey==='sample_id') a.sort((x,y)=>x.sample_id.localeCompare(y.sample_id));
  else if(sortKey==='dataset') a.sort((x,y)=>x.dataset.localeCompare(y.dataset)||x.sample_id.localeCompare(y.sample_id));
  else if(sortKey==='area') a.sort((x,y)=>(x.mask_area==null?-1:x.mask_area)-(y.mask_area==null?-1:y.mask_area));
  else if(sortKey==='batch') a.sort((x,y)=>((x.role==='formal'?0:1)-(y.role==='formal'?0:1))||((x.batch||999)-(y.batch||999))||((x.order||0)-(y.order||0)));
  else if(sortKey==='pending') a.sort((x,y)=>(y.needs_human_decision?1:0)-(x.needs_human_decision?1:0)||x.dataset.localeCompare(y.dataset));
  return a;
}
function filterCases(cases, f, st){
  return sortCases((cases||D.cases).filter(c=>matchFilters(c,f,st||emptyState())), (f&&f.sort)||'batch');
}
function statusCounts(st){
  const c={pass:0,replace:0,truth_uncertain:0,mask_uncertain:0,content_adjust:0,pending:0,unreviewed:0};
  for(const sid in (st.reviews||{})){const s=st.reviews[sid].status; if(s&&c[s]!=null)c[s]++;}
  const reviewed=Object.keys(st.reviews||{}).length;
  c.unreviewed=Math.max(0,D.total_n-reviewed);
  c.reviewed=reviewed;
  c.human_passed=c.pass;
  return c;
}
function renderCard(c,st){
  const rv=(st.reviews||{})[c.sample_id];
  const hstat=rv&&rv.status?rv.status:'';
  const hmap={pass:['h-pass','通过'],replace:['h-replace','需替换'],truth_uncertain:['h-uncertain','真值存疑'],mask_uncertain:['h-uncertain','掩码存疑'],content_adjust:['h-adjust','内容调整'],pending:['h-pending','待定']};
  const rep=(st.replacements||{})[c.sample_id];
  const flags=[];
  if(c.needs_human_decision) flags.push('<span class="flagbadge">待人工</span>');
  if(c.near_duplicate_suspected) flags.push('<span class="flagbadge">疑似近重复</span>');
  if((c.mask_flags||[]).some(x=>x==='mask_large_gt80pct')) flags.push('<span class="flagbadge info">大区域≥80%</span>');
  if((c.mask_flags||[]).some(x=>x==='mask_multi_region')) flags.push('<span class="flagbadge info">多区域</span>');
  if(rv&&rv.note) flags.push('<span class="flagbadge info">有备注</span>');
  if(rep) flags.push('<span class="flagbadge info">已建议候补</span>');
  const ar=c.mask_area_pct==null?'无掩码/弱标注':fmt(c.mask_area_pct,1)+'%';
  return `<article class="card" data-sid="${esc(c.sample_id)}" onclick="WB_UI.open('${esc(c.sample_id)}')">
  <div class="thumbwrap"><img loading="lazy" src="${esc(c.assets.thumb||'')}" alt="${esc(c.sample_id)}">${hstat?`<span class="humanbadge ${hmap[hstat][0]}">${esc(hmap[hstat][1])}</span>`:''}</div>
  <div class="cardsid">${esc(c.sample_id)}</div>
  <div class="badges"><span class="badge ${c.truth.toLowerCase()}">${esc(c.truth)} · ${esc(c.truth_label)}/${esc(c.local)}</span><span class="badge">${esc(MODULE_SHORT[c.module]||c.module)}</span>${c.substitution?'<span class="badge warn">替补</span>':''}</div>
  <div class="cardmeta"><b>${esc(c.dataset)}</b>${c.role==='reserve'?' · 候补':''}${c.batch?' · B'+c.batch+'/'+c.order:''}<br>${esc(c.content_label)} · ${esc(c.era_bin)}<br>${esc(c.mask_kind)} · 面积 ${esc(ar)}</div>
  <div class="badges">${flags.join('')}</div></article>`;
}
function renderCards(cases,st,page,pageSize){
  const total=cases.length; const pages=Math.max(1,Math.ceil(total/pageSize));
  const p=Math.max(1,Math.min(page||1,pages));
  const slice=cases.slice((p-1)*pageSize,p*pageSize);
  return {page:p,pages,total,html:slice.map(c=>renderCard(c,st)).join('')};
}
function csvEscape(v){v=String(v==null?'':v);return /[",\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;}
function exportJSON(st){
  return JSON.stringify({schema:'benchmark2000_review_export/1',exported_at:new Date().toISOString(),reviews:st.reviews||{},replacements:st.replacements||{}},null,1);
}
function parseJSONImport(st,text){
  const p=JSON.parse(text);
  let n=0;
  if(p&&typeof p==='object'){
    if(p.reviews&&typeof p.reviews==='object'){for(const sid in p.reviews){const r=p.reviews[sid];if(r&&typeof r==='object'){st.reviews[sid]=Object.assign({},r);n++;}}}
    if(p.replacements&&typeof p.replacements==='object'){for(const a in p.replacements){if(p.replacements[a]){st.replacements[a]=p.replacements[a];}}}
  }
  saveState(st); return {imported_reviews:n,replacements:Object.keys(st.replacements||{}).length};
}
function exportCSV(st){
  const head=['sample_id','role','dataset','truth','module','auto_check_status','auto_check_passed','human_status','human_note','content_adjust','replacement_suggestion','updated_at'];
  const lines=[head.join(',')];
  for(const c of D.cases){
    const rv=(st.reviews||{})[c.sample_id]||{};
    lines.push([c.sample_id,c.role,c.dataset,c.truth,c.module,c.auto_check_status,c.auto_check_passed,rv.status||'',rv.note||'',rv.content_adjust||'',(st.replacements||{})[c.sample_id]||'',rv.updated_at||''].map(csvEscape).join(','));
  }
  return lines.join('\n');
}
function parseCSVLine(line){
  const out=[];let cur='';let q=false;
  for(let i=0;i<line.length;i++){const ch=line[i];if(q){if(ch==='"'){if(line[i+1]==='"'){cur+='"';i++;}else q=false;}else cur+=ch;}else{if(ch==='"')q=true;else if(ch===','){out.push(cur);cur='';}else cur+=ch;}}
  out.push(cur);return out;
}
function importCSV(st,text){
  const lines=String(text||'').replace(/^\uFEFF/,'').split(/\r?\n/).filter(x=>x.trim().length);
  if(!lines.length) return {imported_reviews:0,replacements:0};
  const head=parseCSVLine(lines[0]);
  const idx={};head.forEach((h,i)=>idx[h.trim()]=i);
  let n=0;
  for(let i=1;i<lines.length;i++){
    const cols=parseCSVLine(lines[i]);
    const sid=cols[idx.sample_id]; if(!sid) continue;
    const hs=(cols[idx.human_status]||'').trim();
    const note=(cols[idx.human_note]||'').trim();
    const adj=(cols[idx.content_adjust]||'').trim();
    if(hs||note||adj){
      st.reviews[sid]={status:hs,note:note,content_adjust:adj,updated_at:cols[idx.updated_at]||new Date().toISOString()};n++;
    }
    const rep=(cols[idx.replacement_suggestion]||'').trim();
    if(rep && idx.replacement_suggestion!=null) st.replacements[sid]=rep;
  }
  saveState(st); return {imported_reviews:n,replacements:Object.keys(st.replacements||{}).length};
}
function computeHomeStats(st){
  const s=D.summary; const sc=statusCounts(st);
  const pending=st?null:null;
  return {
    sc:sc,
    auto_pass_formal:s.quality.formal_auto_pass,
    auto_needs_formal:s.quality.formal_needs_human,
    auto_pass_reserve:(s.auto_summary.reserve.pass||0)+(s.auto_summary.reserve.pass_with_notes||0),
    human_reviewed:sc.reviewed,
    human_passed:sc.human_passed,
    pending_total:(sc.pending||0)+(sc.truth_uncertain||0)+(sc.mask_uncertain||0)+(sc.replace||0)
  };
}
// ---------------- UI ----------------
const UI_STATE={filters:{role:'all',module:'',dataset:'',truth:'',content:'',era:'',edit:'',maskKind:'',areaBin:'',areaMin:'',areaMax:'',unseen:'',change:'',locScope:'',risk:'all',reviewStatus:'all',q:'',sort:'batch'},page:1,tab:'overview',curSid:null,viewKind:'large'};
function el(id){return document.getElementById(id);}
function showMsg(t){const e=el('statusmsg'); if(e){e.textContent=t;e.style.display='block';clearTimeout(showMsg._t);showMsg._t=setTimeout(()=>{e.style.display='none';},2600);}}
function opts(list,val,labelFn){return list.map(x=>{const v=Array.isArray(x)?x[0]:x;const l=Array.isArray(x)?x[1]:(labelFn?labelFn(x):x);return `<option value="${esc(v)}" ${String(val)===String(v)?'selected':''}>${esc(l)}</option>`;}).join('');}
function buildFilters(){
  const st=loadState(); const f=UI_STATE.filters;
  const s=D.summary;
  const datasets=s.datasets; const edits=Object.keys(s.edit_methods_formal).sort();
  const maskKinds=[...new Set([...Object.keys(s.mask_kinds_formal),...Object.keys(s.mask_kinds_reserve)])].sort();
  const q=(id,ph)=>`<input id="${id}" type="search" placeholder="${ph}" value="${esc(f.q)}">`;
  return `
   <div class="toolbar" id="toolbar">
    <select id="f_role">${opts([['all','正式+候补'],['formal','正式候选2000'],['reserve','候补200']],f.role)}</select>
    <select id="f_module"><option value="">模块：全部</option>${opts(Object.keys(s.module_counts_formal).map(m=>[m,MODULE_SHORT[m]||m]),f.module)}</select>
    <select id="f_dataset"><option value="">数据集：全部</option>${opts(datasets,f.dataset)}</select>
    <select id="f_truth"><option value="">R/G/T/E：全部</option>${opts([['R','R 真实'],['G','G 完整生成'],['T','T 局部篡改'],['E','E 二次编辑']],f.truth)}</select>
    <select id="f_content"><option value="">内容类别：全部</option>${opts(CONTENT_OPTS,f.content)}</select>
    <select id="f_era"><option value="">年代：全部</option>${opts(Object.keys(D.targets.era_formal),f.era)}</select>
    <select id="f_edit"><option value="">编辑方式/生成器：全部</option>${opts(edits,f.edit)}</select>
    <select id="f_maskkind"><option value="">掩码类型：全部</option>${opts(maskKinds,f.maskKind)}</select>
    <select id="f_areabin"><option value="">面积分档：全部</option>${opts([['small','小目标 <2%'],['medium','中目标 2–15%'],['large','大范围 >15%'],['weak_or_none','弱标注/无']],f.areaBin)}</select>
    <input id="f_areamin" type="number" step="0.1" min="0" max="100" placeholder="面积%≥" value="${esc(f.areaMin)}" style="width:72px">
    <input id="f_areamax" type="number" step="0.1" min="0" max="100" placeholder="面积%≤" value="${esc(f.areaMax)}" style="width:72px">
    <select id="f_unseen"><option value="">历史未见：全部</option>${opts([['true','历史未见数据集'],['false','已见数据集新样本']],f.unseen)}</select>
    <select id="f_change"><option value="">§14.200.3变更：全部</option>${opts([['changed','全部变更/新增'],['formal_replace','正式替换'],['reserve_refill','候补补齐'],['new_raw','新增原始图'],['none','未变更']],f.change)}</select>
    <select id="f_locscope"><option value="">定位计分口径：全部</option>${opts([['direct_pixel_mask_subset','直接像素级掩码'],['request_edit_region_subset','请求编辑区域掩码'],['face_polygon_region_subset','人脸polygon区域'],['columbia_weak_boundary_subset','Columbia弱边界'],['imd_ambiguity','IMD2020定位歧义观察'],['classification_only_no_mask','仅分类无掩码']],f.locScope)}</select>
    <select id="f_risk"><option value="all">风险/异常：全部</option>${opts([['near_dup','疑似近重复'],['mask_large','掩码大区域≥80%'],['content_low','自动内容分类（非元数据）'],['quality_anomaly','自动待人工/异常'],['no_suspected','无自动异常']],f.risk==='all'?'all':f.risk)}</select>
    <select id="f_review"><option value="all">人工状态：全部</option>${opts([['unreviewed','未审核'],['needs_human','自动待人工'],['pass','通过'],['replace','需替换'],['truth_uncertain','真值存疑'],['mask_uncertain','掩码存疑'],['content_adjust','内容分类调整'],['pending','待进一步确认']],f.reviewStatus)}</select>
    <select id="f_sort">${opts([['batch','排序：批次'],['sample_id','按 sample_id'],['dataset','按数据集'],['area','按掩码面积'],['pending','待人工优先']],f.sort)}</select>
    ${q('f_q','搜索 sample_id / source_id / dataset / 编辑方式 / 备注…')}
    <button id="f_reset">重置</button>
    <label class="small">缩略图 <input id="f_thumb" type="range" min="160" max="420" step="10" value="${st.ui.thumb||200}"></label>
    <select id="f_pagesize">${opts([['40','40/页'],['60','60/页'],['100','100/页'],['200','200/页']],String(st.ui.pageSize||60))}</select>
   </div>`;
}
function tabCounts(st){
  const sc=statusCounts(st);
  return `正式冻结 2000 · 独立候补 200 · §14.200.3变更 55 · 自动待人工 ${D.summary.quality.formal_needs_human} · 已人工审核 ${sc.reviewed} · 人工通过 ${sc.human_passed}`;
}
function frozenBanner(s){
  const fi=s.frozen_info||{}; const rp=fi.replacement_summary||{};
  return `<section class="frozenbanner"><h2>正式冻结状态 · ${esc(fi.frozen_path)}</h2>
   <div class="small" style="color:#166534"><b>FROZEN</b> · 正式 ${fi.formal_n} + 独立候补 ${fi.reserve_n}（候补不计正式成绩） · 原始候选目录保留 ${esc(fi.candidate_dir_retained)} · 生成于 ${esc(D.generated_at)}</div>
   <table class="tbl" style="margin-top:5px"><tr><th>冻结文件</th><th>SHA-256</th></tr>
    <tr><td>manifests/candidate_manifest.csv</td><td class="mono">${esc(fi.manifest_candidate_sha256)}</td></tr>
    <tr><td>manifests/reserve_manifest.csv</td><td class="mono">${esc(fi.manifest_reserve_sha256)}</td></tr>
    <tr><td>truth.json</td><td class="mono">${esc(fi.truth_formal_sha256)}</td></tr>
    <tr><td>inputs.json（匿名）</td><td class="mono">${esc(fi.inputs_formal_sha256)}</td></tr></table>
   <div class="small" style="margin-top:5px">最终正式视觉预审内容分布与用户认可一致=<b>${fi.formal_distribution_matches_approved}</b> · auto→visual分类变化 ${fi.auto_vs_visual_changed_n} 张 · 正式替换 ${rp.formal_replacements_n} · 候补补齐 ${rp.reserve_refills_n} · 候补停用 ${rp.retired_reserve_n} · 候补升正式 ${rp.promoted_reserve_n} · 新增raw图 ${rp.new_raw_total_n} · 20项决策=${esc(JSON.stringify(rp.delegated_decisions_actions||{}))}</div>
   <div class="small">本轮冻结仅完成数据；正式Base保持§14.199.11不变，未启动MLLM/专家/七组评测/SFT。</div>
  </section>`;
}
function locScopeTable(s){
  const ls=(s.frozen_info||{}).localization_scope||{}; const f=ls.formal||{}; const pf=f.primary_localization_metrics_denominators||{};
  const sub=f.subsets||{};
  const rows=[['直接像素级掩码（binary+3level）',sub.direct_pixel_mask_subset],['请求编辑区域掩码（request region）',sub.request_edit_region_subset],['人脸 polygon 区域',sub.face_polygon_region_subset],['Columbia 弱边界',sub.columbia_weak_boundary_subset],['IMD2020 定位歧义观察子集',sub.imd2020_localization_ambiguity_observation_subset]].map(([n,x])=>`<tr><td>${esc(n)}</td><td class="num">${x?x.n:0}</td><td class="num">${x?x.bbox_iou_applicable_primary:0}</td><td class="num">${x?x.mask_iou_applicable_primary:0}</td></tr>`).join('');
  const ids=(ls.imd2020_localization_ambiguity_sample_ids||[]).join(', ');
  return `<section class="panel"><h2>定位计分适用范围（最终冻结分母）</h2>
    <table class="tbl"><tr><th>子集</th><th class="num">正式数量</th><th class="num">bbox IoU 主指标适用</th><th class="num">mask IoU 主指标适用</th></tr>${rows}
     <tr><th>总掩码</th><th class="num">${f.masks_total||0}</th><th class="num">${pf.bbox_iou_applicable_main||0}</th><th class="num">${pf.mask_iou_applicable_main||0}</th></tr></table>
    <p class="small">总体分类/局部 classifications 适用范围均为正式2000（候补200单独统计）。主要定位指标分母：bbox IoU=${pf.bbox_iou_applicable_main}，mask IoU=${pf.mask_iou_applicable_main}（800掩码 - Columbia弱边界${pf.excluded_weak_boundary} - IMD2020定位歧义${pf.excluded_imd2020_ambiguity_3}×观察子集）。IMD2020歧义样本 ${esc(ids)} 保留原图/原GT掩码/分类真值，仅另列观察子集。</p>
    <p class="small">掩码类型：${esc(Object.entries(f.mask_inventory||{}).map(([k,v])=>k+'='+v).join(' · '))}</p>
   </section>`;
}
function replacementSummaryPanel(s){
  const fi=s.frozen_info||{}; const rp=fi.replacement_summary||{}; const pairs=s.replacement_pairs||[];
  const fmtReasons=Object.entries(Object.groupBy?{}:{}).length?null:null;
  const over=(rp.preferred_overridden_by_extra_dedup||[]).map(x=>`<li>${esc(x.decision_replaced_sample_id)} preferred→${esc(x.decision_preferred_sample_id)}：${esc(x.reason)}</li>`).join('');
  return `<section class="panel"><h2>§14.200.3 替换/候补补齐与决策依据</h2>
   <p class="small">正式替换 <b>${rp.formal_replacements_n}</b>（16项委托决策正式替换中实际覆盖 + 13张额外Columbia精确auth-tile同源去重；优先原有候补22张，原始残余池7张）；候补补齐 <b>${rp.reserve_refills_n}</b>；停用 <b>${rp.retired_reserve_n}</b>；候补升正式 <b>${rp.promoted_reserve_n}</b>。全部替换保持原batch/order槽位与module/truth平衡；候补补齐保持reserve_order。</p>
   <p class="small">全部2200保留本地视觉预审分类与来源；33张新增raw均经contact-sheet视觉预审（T类21张均完成掩码叠加对齐检查）。20项委托决策均已落实；其中3项决策的preferred样本本身因额外camera2 donor复用被严格去重移除（记录理由）：</p>
   <ul class="small">${over||'<li>无</li>'}</ul>
   <p class="small">替换前后逐项对照见“替换/候补变更”标签页（${pairs.length}条，含停用记录）。</p>
  </section>`;
}
function renderReplacementTab(){
  const pairs=D.replacement_pairs||[];
  const rows=pairs.map(p=>{
    const newTag=p.replacement_sample_id?`<span class="badge good">替换后</span>`:`<span class="badge bad">停用/待补</span>`;
    const after=p.after_thumb?`<img src="${esc(p.after_thumb)}" loading="lazy">`:`<div class="small" style="padding:30px;text-align:center;color:#64748b">无替换后样本（候补停用/槽位已补齐由其他记录表示）</div>`;
    return `<div class="pairbox">
      <div class="pairimgs">
       <figure>${p.before_thumb?`<img src="${esc(p.before_thumb)}" loading="lazy">`:'<div class="small">无旧图</div>'}<figcaption>替换前 ${esc(p.slot_old_sample_id)} · ${esc(p.old_dataset||'')} · ${esc(p.old_visual_class||'')}</figcaption></figure>
       <figure onclick="${p.replacement_sample_id?`WB_UI.open('${esc(p.replacement_sample_id)}')`:''}" style="${p.replacement_sample_id?'cursor:pointer':''}">${after}<figcaption>${newTag} ${p.replacement_sample_id?esc(p.replacement_sample_id)+' · '+esc(p.new_dataset||'')+' · '+esc(p.new_visual_class||''):'—'}</figcaption></figure>
      </div>
      <div class="pairmeta">槽位角色=${esc(p.slot_role)} · 模块=${esc(MODULE_SHORT[p.module]||p.module||'')} · 真值=${esc(p.truth_group||'')} · batch/order=${esc(p.batch||'')}/${esc(p.order||'')}<br>原因/决策：${esc(p.removal_reason||'')} · ${esc(p.replacement_kind||'')} · ${esc(p.reason||p.new_visual_note||'')}</div>
    </div>`;}).join('');
  return `<main><div class="panel"><h2>§14.200.3 替换/候补补齐前后对照（${pairs.length}条）</h2><p class="small">点击“替换后”图像可打开新样本详情核验视觉预审分类、掩码和定位适用范围；旧样本仅作对照，不在冻结正式集中。</p></div><div class="pairgrid">${rows}</div></main>`;
}
function renderHome(){
  const s=D.summary; const st=loadState(); const sc=statusCounts(st);
  const tg=D.targets;
  function tableRows(rows){return rows.map(r=>`<tr>${r.map((v,i)=>`<td class="${i>0?'num':''}">${v}</td>`).join('')}</tr>`).join('');}
  const dsRows=Object.keys(s.dataset_counts_formal).sort().map(d=>{
    const f=s.dataset_counts_formal[d]||0; const r=s.dataset_counts_reserve[d]||0;
    const t=['R','G','T','E'].map(tr=>s.dataset_truth_formal[d+'/'+tr]||0).join('/');
    return `<tr><td>${esc(d)}</td><td class="num">${f}</td><td class="num">${r}</td><td class="num">${t}</td></tr>`;
  }).join('');
  const contentRows=Object.keys(CONTENT_LABELS).filter(c=>c!=='uncertain').map(cl=>{
    const cells=['R','G','T','E'].map(t=>{
      const actual=s.content_truth_formal[t+'/'+cl]||0; const tgt=tg.content_truth_formal[t][cl]||0;
      const diff=actual-tgt; const cls=diff===0?'':(diff>0?'color:#b45309':'color:#b91c1c');
      return `<td class="num" style="${cls}">${actual} / ${tgt}${diff!==0?' ('+(diff>0?'+':'')+diff+')':''}</td>`;
    }).join('');
    return `<tr><td>${esc(CONTENT_LABELS[cl])}</td>${cells}</tr>`;
  }).join('');
  const eraRows=Object.keys(tg.era_formal).map(e=>{
    const a=s.era_counts_formal[e]||0,t=tg.era_formal[e],d=a-t;
    return `<tr><td>${esc(e)}</td><td class="num">${a}</td><td class="num">${t}</td><td class="num" style="${d===0?'':'color:#b91c1c'}">${d>0?'+':''}${d}</td></tr>`;
  }).join('');
  const reasonRows=Object.entries(s.auto_summary.formal_reason_counts||{}).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`<tr><td>${esc(k)}</td><td class="num">${v}</td></tr>`).join('')||'<tr><td colspan="2">无</td></tr>';
  const moduleRows=Object.keys(tg.module).map(m=>{
    const a=s.module_counts_formal[m]||0,t=tg.module[m];
    return `<tr><td>${esc(MODULE_SHORT[m]||m)}</td><td class="num">${a}</td><td class="num">${t}</td><td class="num">${a-t}</td></tr>`;
  }).join('');
  const truthRows=Object.keys(tg.truth).map(tr=>`<tr><td>${esc(tr)} ${esc((TRUTH_LABEL[tr]||'').slice(2))}</td><td class="num">${s.truth_counts_formal[tr]||0}</td><td class="num">${tg.truth[tr]}</td><td class="num">${(s.truth_counts_formal[tr]||0)-tg.truth[tr]}</td></tr>`).join('');
  const iso=s.isolation;
  return `<main><div class="overview">
   ${frozenBanner(s)}
   <section class="panel"><h2>总览 · 正式冻结与独立候补</h2>
    <div class="statgrid">
      <div class="stat"><div class="n">2000</div><div class="l">正式候选</div></div>
      <div class="stat"><div class="n">200</div><div class="l">独立候补</div></div>
      <div class="stat"><div class="n">${s.quality.formal_auto_pass}</div><div class="l">自动检查通过(正式)</div></div>
      <div class="stat"><div class="n">${s.quality.formal_needs_human}</div><div class="l">自动待人工(正式)</div></div>
      <div class="stat"><div class="n">${sc.reviewed}</div><div class="l">人工已审核</div></div>
      <div class="stat"><div class="n">${sc.human_passed}</div><div class="l">人工审核通过</div></div>
    </div>
    <p class="small">自动化检查与人工审核分别记录：自动检查由状态/掩码/近重复规则生成；人工审核由本工作台保存到 localStorage，并支持 JSON/CSV 导入导出。本轮不自动修改正式候选清单。</p>
    <table class="tbl"><tr><th>模块</th><th class="num">实际</th><th class="num">目标</th><th class="num">差</th></tr>${moduleRows}</table>
    <table class="tbl" style="margin-top:6px"><tr><th>真值组别</th><th class="num">实际</th><th class="num">目标</th><th class="num">差</th></tr>${truthRows}</table>
   </section>
   <section class="panel"><h2>数据集贡献（正式 / 候补 / 正式 R-G-T-E）</h2>
    <table class="tbl"><tr><th>数据集</th><th class="num">正式</th><th class="num">候补</th><th class="num">R/G/T/E</th></tr>${dsRows}<tr><th>TOTAL</th><th class="num">2000</th><th class="num">200</th><th class="num">800/400/650/150</th></tr></table>
   </section>
   <section class="panel"><h2>内容类别 × 真值（最终本地视觉预审分类；原自动分类保留）</h2>
    <table class="tbl"><tr><th>内容类别</th><th class="num">R 实/目</th><th class="num">G 实/目</th><th class="num">T 实/目</th><th class="num">E 实/目</th></tr>${contentRows}</table>
    <p class="small">全部2200已应用本地视觉预审分类（原自动分类保留于样本详情/truth的auto_content_*字段）；正式2000最终分布与用户认可分布一致=${s.frozen_info.formal_distribution_matches_approved}；auto→visual类别变化 ${s.frozen_info.auto_vs_visual_changed_n} 张；内容调整不改R/G/T/E、总体/局部真值和掩码。</p>
   </section>
   <section class="panel"><h2>年代分布（数据集首次公开/版本年份；二级目标）</h2>
    <table class="tbl"><tr><th>年代</th><th class="num">实际</th><th class="num">目标</th><th class="num">差</th></tr>${eraRows}</table>
   </section>
   <section class="panel"><h2>隔离、去重与质量</h2>
    <div class="statgrid">
      <div class="stat"><div class="n">${iso.selected_consistency_failures}</div><div class="l">像素一致性失败</div></div>
      <div class="stat"><div class="n">${iso.mask_file_failures}</div><div class="l">掩码文件失败</div></div>
      <div class="stat"><div class="n">${iso.raw_duplicate_groups+iso.std_duplicate_groups}</div><div class="l">正式+候补重复组</div></div>
      <div class="stat"><div class="n">${iso.within_near_pairs}</div><div class="l">内部疑似近重复对</div></div>
      <div class="stat"><div class="n">${iso.formal_reserve_near_pairs}</div><div class="l">正式-候补近重复</div></div>
      <div class="stat"><div class="n">${iso.exact_unexpected}</div><div class="l">历史精确重叠(意外)</div></div>
    </div>
    <p class="small">历史参考 ${iso.historical_refs} 张；历史同源同图 ${iso.hist_same_source_rows} 条（GenImage 严格隔离47张旧 test split 无已知使用参考）；历史疑似近重复 ${iso.hist_unexpected_rows} 条（AIForge XFUND 表单模板相似，pHash=14，待人工确认）；选样隔离黑名单排除 ${iso.blacklist_n} 个候选。“疑似近重复”不自动等同于重复。<br>§14.200.3冻结复查：source/base/donor重复组=${iso.base_donor_group_duplicates_n}；Columbia底图auth-tile复用组=${iso.columbia_auth_tile_dup_groups}（${iso.columbia_auth_tile_uses_n}个tile唯一）；匿名输入标签泄露违规=${iso.label_leakage_violations_n}；GenImage47保持原口径=${iso.genimage47_unchanged}。</p>
   </section>
   <section class="panel"><h2>掩码与定位真值</h2>
    <table class="tbl">
     <tr><th>类型</th><th class="num">正式数量</th></tr>
     <tr><td>R/G 无定位掩码</td><td class="num">1200</td></tr>
     <tr><td>exact_pixel_binary 精确二值像素</td><td class="num">${s.quality.formal_exact_binary}</td></tr>
     <tr><td>exact_pixel_3level Korus三级像素</td><td class="num">${s.quality.formal_exact_3level}</td></tr>
     <tr><td>exact_pixel_request_region 请求/编辑区域</td><td class="num">${s.quality.formal_request_region}</td></tr>
     <tr><td>polygon_rasterized OpenForensics人脸区域</td><td class="num">${s.quality.formal_polygon}</td></tr>
     <tr><td>weak_boundary_edgemask_rgb Columbia弱边界(非精确)</td><td class="num">${s.quality.formal_weak_boundary}</td></tr>
     <tr><td>bbox IoU 适用 / mask IoU 适用</td><td class="num">${s.quality.formal_bbox_iou_applicable} / ${s.quality.formal_mask_iou_applicable}</td></tr>
    </table>
    <p class="small">掩码面积分档：小 &lt;2%，中 2–15%，大 &gt;15%（Columbia 弱边界单列，不计精确面积）；Korus 保留 0/128/255；OpenForensics 为 polygon 栅格化 face-region；FakeFlickr 同一 base 的 mask 供两编辑器共享。</p>
   </section>
   <section class="panel"><h2>待人工决策原因（自动初判）</h2>
    <table class="tbl"><tr><th>原因</th><th class="num">正式数量</th></tr>${reasonRows}</table>
    <p class="small">自动初判待人工 ${s.auto_summary.formal_needs_human} 张（正式）/ ${s.auto_summary.reserve_needs_human} 张（候补）；点击“待人工决策”页集中浏览。内容低置信度占多数，是自动预分类而非鉴伪结论。</p>
   </section>
   <section class="panel"><h2>审核进度（localStorage）</h2>
    <table class="tbl"><tr><th>状态</th><th class="num">数量</th></tr>
     <tr><td>未审核</td><td class="num">${sc.unreviewed}</td></tr>
     <tr><td>通过</td><td class="num">${sc.pass}</td></tr>
     <tr><td>需替换</td><td class="num">${sc.replace}</td></tr>
     <tr><td>真值存疑</td><td class="num">${sc.truth_uncertain}</td></tr>
     <tr><td>掩码存疑</td><td class="num">${sc.mask_uncertain}</td></tr>
     <tr><td>内容分类调整</td><td class="num">${sc.content_adjust}</td></tr>
     <tr><td>待进一步确认</td><td class="num">${sc.pending}</td></tr>
     <tr><td>建议替换关系</td><td class="num">${Object.keys(st.replacements||{}).length}</td></tr>
    </table>
    <p class="small">数据：${esc(D.formal_n)} 正式 + ${esc(D.reserve_n)} 候补；生成于 ${esc(D.generated_at)}。正式测试集已冻结（dataset/benchmark2000_v1）；候补200独立保存，不计正式成绩。</p>
   </section>
   ${locScopeTable(s)}
   ${replacementSummaryPanel(s)}
  </div></main>`;
}
function renderReview(){
  const st=loadState(); const f=UI_STATE.filters;
  const cases=filterCases(D.cases,Object.assign({},f,{needsHuman:UI_STATE.tab==='pending'}),st);
  const ui=st.ui; const pageSize=Number(ui.pageSize||60);
  const r=renderCards(cases,st,UI_STATE.page,pageSize);
  UI_STATE.page=r.page;
  const pager=`<div class="pager">
    <button ${r.page<=1?'disabled':''} id="pg_first">« 首页</button>
    <button ${r.page<=1?'disabled':''} id="pg_prev">‹ 上一页</button>
    <span class="small">第 ${r.page} / ${r.pages} 页 · 共 ${r.total} 张（${UI_STATE.tab==='pending'?'自动待人工决策':UI_STATE.tab==='formal'?'正式候选':UI_STATE.tab==='reserve'?'候补':'全部'}）</span>
    <button ${r.page>=r.pages?'disabled':''} id="pg_next">下一页 ›</button>
    <button ${r.page>=r.pages?'disabled':''} id="pg_last">末页 »</button>
    <span class="small">第 <input id="pg_jump" type="number" min="1" max="${r.pages}" value="${r.page}" style="width:55px"> 页 <button id="pg_go">跳转</button></span>
    <button id="btn_export_json">导出JSON</button>
    <button id="btn_export_csv">导出CSV</button>
    <label class="btn">导入JSON<input id="file_import_json" type="file" accept=".json" style="display:none"></label>
    <label class="btn">导入CSV<input id="file_import_csv" type="file" accept=".csv" style="display:none"></label>
   </div>`;
  const content=r.total?`<div class="grid" id="cards">${r.html}</div>`:`<div class="panel">没有匹配样本，请调整筛选或搜索。</div>`;
  return `<main>${pager}${content}${pager}</main>`;
}
function render(){
  const app=el('app'); if(!app) return;
  const st=loadState(); const tab=UI_STATE.tab;
  const tabs=[['overview','总览'],['all','全部样本 2200'],['formal','正式冻结 2000'],['reserve','独立候补 200'],['replace','替换/候补变更 '+D.replacement_pairs.length],['pending','待人工决策 '+D.summary.quality.formal_needs_human+'（正式）']];
  const nav=tabs.map(([k,l])=>`<button class="tab ${tab===k?'on':''}" data-tab="${k}">${esctext(l)}</button>`).join('');
  const html=`<header><h1>§14.200.3 2000+200 冻结测试集审核工作台 · 正式2000（FROZEN） + 独立候补200</h1>
   <div class="sub">${esctext(tabCounts(st))} · 自动检查与人工审核分开记录 · 内容/年代为二级目标 · 静态离线本地运行</div>
   <div class="toprow">${nav}<span style="flex:1"></span><button class="tab" id="top_export_json">导出JSON</button><button class="tab" id="top_export_csv">导出CSV</button><label class="tab">导入JSON<input id="top_import_json" type="file" accept=".json" style="display:none"></label><label class="tab">导入CSV<input id="top_import_csv" type="file" accept=".csv" style="display:none"></label></div>
   ${(tab==='overview'||tab==='replace')?'':buildFilters()}</header>
   ${tab==='overview'?renderHome():(tab==='replace'?renderReplacementTab():renderReview())}`;
  app.innerHTML=html;
  bind();
}
function esctext(s){return esc(s);}
function bind(){
  const st=loadState();
  document.querySelectorAll('[data-tab]').forEach(b=>{b.onclick=()=>{UI_STATE.tab=b.dataset.tab;UI_STATE.page=1;if(b.dataset.tab==='formal')UI_STATE.filters.role='formal';else if(b.dataset.tab==='reserve')UI_STATE.filters.role='reserve';else UI_STATE.filters.role='all';render();};});
  const thumb=el('f_thumb'); if(thumb){thumb.oninput=()=>{const v=Number(thumb.value);st.ui.thumb=v;saveState(st);document.documentElement.style.setProperty('--thumb',v+'px');};}
  const bindSel=(id,key)=>{const e=el(id); if(e) e.onchange=()=>{UI_STATE.filters[key]=e.value;UI_STATE.page=1;render();};};
  [['f_role','role'],['f_module','module'],['f_dataset','dataset'],['f_truth','truth'],['f_content','content'],['f_era','era'],['f_edit','edit'],['f_maskkind','maskKind'],['f_areabin','areaBin'],['f_unseen','unseen'],['f_change','change'],['f_locscope','locScope'],['f_risk','risk'],['f_review','reviewStatus'],['f_sort','sort']].forEach(([id,k])=>bindSel(id,k));
  ['f_areamin','f_areamax'].forEach(id=>{const e=el(id); if(e) e.onchange=()=>{UI_STATE.filters[id==='f_areamin'?'areaMin':'areaMax']=e.value;UI_STATE.page=1;render();};});
  const q=el('f_q'); if(q){let t;q.oninput=()=>{clearTimeout(t);t=setTimeout(()=>{UI_STATE.filters.q=q.value;UI_STATE.page=1;render();const nq=el('f_q'); if(nq){nq.focus();nq.setSelectionRange(nq.value.length,nq.value.length);} },220);};}
  const ps=el('f_pagesize'); if(ps) ps.onchange=()=>{st.ui.pageSize=Number(ps.value);saveState(st);UI_STATE.page=1;render();};
  const reset=el('f_reset'); if(reset) reset.onclick=()=>{UI_STATE.filters=Object.assign({},UI_STATE.filters,{module:'',dataset:'',truth:'',content:'',era:'',edit:'',maskKind:'',areaBin:'',areaMin:'',areaMax:'',unseen:'',change:'',locScope:'',risk:'all',reviewStatus:'all',q:'',sort:'batch'});UI_STATE.page=1;render();};
  const setPage=fn=>{const cur=UI_STATE.page;const n=fn(cur);UI_STATE.page=Math.max(1,n);render();};
  const first=el('pg_first'); if(first) first.onclick=()=>setPage(()=>1);
  const prev=el('pg_prev'); if(prev) prev.onclick=()=>setPage(p=>p-1);
  const next=el('pg_next'); if(next) next.onclick=()=>setPage(p=>p+1);
  const last=el('pg_last'); if(last) last.onclick=()=>{const f=UI_STATE.filters;const total=filterCases(D.cases,Object.assign({},f,{needsHuman:UI_STATE.tab==='pending'}),loadState()).length;const ps=Number(loadState().ui.pageSize||60);setPage(()=>Math.max(1,Math.ceil(total/ps)));};
  const go=el('pg_go'); if(go) go.onclick=()=>{const v=el('pg_jump'); if(v) setPage(()=>Number(v.value)||1);};
  const bindExport=(id,fn)=>{const e=el(id); if(e) e.onclick=()=>{const st2=loadState();const text=fn(st2);downloadFile(fn===exportJSON?'benchmark2000_review_export.json':'benchmark2000_review_export.csv',text,fn===exportJSON?'application/json':'text/csv');showMsg('已导出到下载文件');};};
  ['btn_export_json','top_export_json'].forEach(id=>bindExport(id,exportJSON));
  ['btn_export_csv','top_export_csv'].forEach(id=>bindExport(id,exportCSV));
  const bindImport=(id,parser)=>{const e=el(id); if(e) e.onchange=async()=>{const f=e.files&&e.files[0]; if(!f) return; const text=await f.text(); try{const res=parser(loadState(),text); showMsg('导入完成：人工记录 '+res.imported_reviews+' 条，替换建议 '+res.replacements+' 条'); render();}catch(err){showMsg('导入失败：'+err.message);} e.value='';};};
  ['file_import_json','top_import_json'].forEach(id=>bindImport(id,parseJSONImport));
  ['file_import_csv','top_import_csv'].forEach(id=>bindImport(id,importCSV));
  const mc=el('modalclose'); if(mc) mc.onclick=closeModal;
  const modal=el('modal'); if(modal) modal.onclick=(ev)=>{if(ev.target===modal) closeModal();};
  document.onkeydown=(ev)=>{if(ev.key==='Escape') closeModal();};
}
function downloadFile(name,text,mime){
  const blob=new Blob([text],{type:mime+';charset=utf-8'});
  const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download=name; document.body.appendChild(a); a.click(); setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove();},1000);
}
function closeModal(){const m=el('modal'); if(m) m.classList.remove('open'); UI_STATE.curSid=null;}
function renderModal(){
  const sid=UI_STATE.curSid; if(!sid) return;
  const c=D.cases.find(x=>x.sample_id===sid); if(!c) return;
  const st=loadState(); const rv=(st.reviews||{})[sid]||{};
  const rep=(st.replacements||{})[sid]||'';
  const a=c.assets; const view=UI_STATE.viewKind;
  const views=[['large','标准化输入（正式/模型可见）',a.large,'标准化 JPEG-q95，长边≤2048'],['ref','原始参考图（不进入模型输入）',a.ref,'仅审核并排参考'],['mask','GT 掩码',a.mask,c.mask_kind],['overlay','GT 半透明叠加',a.overlay,c.mask_kind],['crop','编辑区域细节裁剪',a.crop,'围绕GT bbox扩边裁剪']].filter(v=>v[2]);
  const cur=views.find(v=>v[0]===view)||views[0];
  let mainHtml='';
  if(view==='side' && a.ref){mainHtml=`<div class="sidebyside"><figure><img src="${esc(a.large)}"><figcaption>标准化输入（模型输入）</figcaption></figure><figure><img src="${esc(a.ref)}"><figcaption>原始参考图（不进入模型输入）</figcaption></figure></div>`;}
  else mainHtml=`<img src="${esc(cur[2])}" id="mainimg"><div class="cap">${esc(cur[1])} · ${esc(cur[3]||'')}</div>`;
  const thumbs=views.map(v=>`<figure class="${cur[0]===v[0]?'on':''}" onclick="WB_UI.setView('${v[0]}')"><img loading="lazy" src="${esc(v[2])}"><figcaption>${esc(v[1])}</figcaption></figure>`).join('')+(a.ref?`<figure class="${view==='side'?'on':''}" onclick="WB_UI.setView('side')"><img loading="lazy" src="${esc(a.ref)}"><figcaption>并排对照 输入|参考</figcaption></figure>`:'');
  const statusBtns=STATUS_OPTS.map(([k,l])=>`<button class="btn ${rv.status===k?'on':''}" data-rstatus="${k}" onclick="WB_UI.pickStatus('${k}')">${esc(l)}</button>`).join('');
  const adjOpts=`<option value="">（不调整内容类别）</option>`+CONTENT_OPTS.map(([k,l])=>`<option value="${k}" ${rv.content_adjust===k?'selected':''}>${esc(l)}</option>`).join('');
  const meta=[['sample_id',c.sample_id],['角色',c.role+(c.role==='formal'?` · 批次 ${c.batch} / 顺序 ${c.order}`:` · 候补序号 ${c.reserve_order}`)],['数据集 / 来源',c.dataset+' / '+c.subsource],['模块 / 配额桶',(MODULE_SHORT[c.module]||c.module)+' / '+c.quota_row+' / '+c.subquota],['真值',`${c.truth} · ${TRUTH_LABEL[c.truth]} | overall=${c.overall_truth} | local=${c.local_truth}`],['内容类别（最终视觉预审）',`${c.content_label} (${c.content_class}) · 来源=${c.content_source} · changed=${c.visual_pre_review_changed} · 备注=${(c.visual_pre_review||{}).note||''}`],
   ['原自动分类（保留）',`${c.auto_content_label||'—'} (${c.auto_content_class||'—'}) · 来源=${c.auto_content_source||'—'} · 置信=${fmt(c.auto_content_confidence,2)}`],
   ['§14.200.3变更/替换',`changed=${c.changed_in_14200_3} · new_raw=${c.new_raw_in_14200_3} · type=${c.replacement_type||'—'} · for=${c.replacement_for_sample_id||'—'} · source=${c.replacement_decision_source||'—'} · note=${c.replacement_visual_note||''}`],
   ['委托决策记录',c.delegated_decision?JSON.stringify(c.delegated_decision):'无（不在20项委托决策中；保留/额外去重记录见替换映射）'],
   ['定位计分适用范围',`${c.localization_scope} · subsets=${(c.mask_subsets||[]).join('|')||'none'} · bboxIoU_main=${c.bbox_iou_applicable} · maskIoU_main=${c.mask_iou_applicable} · obs_bbox=${c.observation_bbox_iou_applicable} · obs_mask=${c.observation_mask_iou_applicable} · IMD_ambiguity=${c.imd2020_localization_ambiguous} · primary_eligible=${c.localization_primary_metric_eligible}`],
   ['Columbia底图组件',c.columbia_source_map?JSON.stringify(c.columbia_source_map):'—'],['年代',`${c.era_bin} · 数据集年份 ${c.era_year}`],['生成器 / 编辑',`${c.generator} / ${c.edit_method} · ${c.edit_detail}`],['原始来源ID',`${c.source_id} · source_key=${c.source_key}`],['历史未见',String(c.history_unseen_dataset)+' · '+c.isolation_class],['替换记录',c.substitution?('是：'+c.substitution_note):'否'],['尺寸',`原始 ${c.original_width}×${c.original_height} (${c.orig_format}) → 标准化 ${c.width}×${c.height} · resized=${c.resized} scale=${fmt(c.scale,4)}`],['掩码',`${c.mask_kind} / ${c.mask_quality} · 面积=${c.mask_area_pct==null?'—':fmt(c.mask_area_pct,2)+'%'} (${c.area_bin}) · 多区域=${c.multi_region} · 显著连通域=${c.mask_components}`],['定位适用性',`bbox IoU=${c.bbox_iou_applicable} · mask IoU=${c.mask_iou_applicable}`],['自动检查',`${c.auto_check_status} · passed=${c.auto_check_passed}`+(c.auto_serious_reasons.length?(' · 待人工原因='+c.auto_serious_reasons.join(',')):'')+(c.auto_flags.length?(' · 提示='+c.auto_flags.join(',')):'')],['SHA-256',`std ${c.std_sha.slice(0,20)}… · orig ${c.orig_sha.slice(0,20)}…`]];
  const metaRows=meta.map(([k,v])=>`<tr><th>${esc(k)}</th><td>${esc(v)}</td></tr>`).join('');
  const nd=c.near_duplicate_matches&&c.near_duplicate_matches.length?`<div class="revblock"><b>疑似近重复/同源提示（需人工判断，不自动判重）</b><pre>${esc(JSON.stringify(c.near_duplicate_matches,null,1))}</pre></div>`:'';
  const ri=c.replacement_info;
  const repBlock=ri?`<div class="revblock"><b>§14.200.3 替换/补齐前后对照</b>
    <div class="sidebyside">
     <figure>${ri.before_asset?`<img src="${esc(ri.before_asset)}" loading="lazy">`:'<div class="small">无旧图</div>'}<figcaption>替换前 ${esc(ri.old_sample_id||'—')} · ${esc(ri.old_dataset||'')} · ${esc(ri.old_source_id||'')} · ${esc(ri.old_visual_class||'')}</figcaption></figure>
     <figure><img src="${esc(c.assets.large)}" loading="lazy"><figcaption>替换后 ${esc(c.sample_id)} · ${esc(c.dataset)} · ${esc(c.source_id)} · ${esc(c.content_label)}</figcaption></figure>
    </div>
    <div class="small">原因：${esc(ri.reason||ri.replacement_reason||'')} · type=${esc(ri.replacement_type||'')} · reason/group=${esc(ri.replacement_group||'')} · ${esc(ri.replacement_reason||'')} · source=${esc(ri.decision_source||'')}</div>
   </div>`:'';
  const vpBlock=c.visual_pre_review?`<div class="revblock"><b>本地/助手视觉预审依据</b><pre>${esc(JSON.stringify(c.visual_pre_review,null,1))}</pre></div>`:'';
  const similar=()=>{
    if(c.role!=='formal') return '<div class="revblock small">候补样本不设置建议替换关系。</div>';
    const list=D.cases.filter(x=>x.role==='reserve'&&x.module===c.module&&x.truth===c.truth).sort((x,y)=>(x.content_class===c.content_class?0:1)-(y.content_class===c.content_class?0:1)||x.dataset.localeCompare(y.dataset)).slice(0,24);
    const items=list.map(x=>`<div class="resitem ${rep===x.sample_id?'sel':''}" onclick="WB_UI.setReplacement('${esc(c.sample_id)}','${esc(x.sample_id)}')"><img loading="lazy" src="${esc(x.assets.thumb)}"><div><b>${esc(x.sample_id)}</b></div><div>${esc(x.dataset)} · ${esc(x.content_label)}</div><div>${esc(x.mask_kind)} · ${x.mask_area_pct==null?'—':fmt(x.mask_area_pct,1)+'%'}</div></div>`).join('');
    return `<div class="revblock"><h3>同类候补（同模块同真值；可记录建议替换，不自动修改正式清单）</h3><div class="small">当前建议候补：${rep?esc(rep):'未选择'} <button class="btn" onclick="WB_UI.setReplacement('${esc(c.sample_id)}','')">清除建议</button></div><div class="reslist">${items||'<span class="small">无同类候补</span>'}</div></div>`;
  };
  const html=`<div class="mtop">
   <div><div class="viewer" id="viewer">${mainHtml}</div><div class="thumbbar">${thumbs}</div></div>
   <div>
    <h2 style="font-size:13px;margin:0 0 5px">样本详情与审核 · ${esc(c.sample_id)} <span class="badge ${c.truth.toLowerCase()}">${esc(c.truth)}</span> ${c.needs_human_decision?'<span class="badge bad">自动待人工</span>':'<span class="badge good">自动通过</span>'}</h2>
    <table class="metatable">${metaRows}</table>
    ${nd}${repBlock}${vpBlock}
    <div class="reviewbox"><h3>人工审核（保存到 localStorage）</h3>
     <div class="revbtns">${statusBtns}</div>
     <div class="small" style="color:#7c3aed;font-weight:600;margin-bottom:3px">当前人工状态：${rv.status?esc((STATUS_OPTS.find(x=>x[0]===rv.status)||['','未选择'])[1]):'未审核'}${rv.content_adjust?' · 内容调整→'+esc((CONTENT_OPTS.find(x=>x[0]===rv.content_adjust)||['',''])[1]):''}</div>
     <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:4px"><label class="small">内容分类调整 <select id="rv_adjust" style="width:260px">${adjOpts}</select></label></div>
     <textarea id="rv_note" rows="3" style="width:100%" placeholder="备注/理由/替换说明…">${esc(rv.note||'')}</textarea>
     <div style="margin-top:5px;display:flex;gap:5px"><button class="btn good" id="rv_save">保存审核</button><button class="btn bad" id="rv_clear">清除本样本审核</button></div>
     <div class="small">自动检查：${esc(c.auto_check_status)}（不改写人工状态）；人工审核通过需显式选择“通过”并保存。</div>
    </div>
    ${similar()}
   </div>
  </div>`;
  const box=el('modalbox'); if(box) box.innerHTML=html;
  const m=el('modal'); if(m) m.classList.add('open');
  const b=el('rv_save'); if(b) b.onclick=()=>{const st2=loadState();const cur=(st2.reviews||{})[sid]||{};const status=UI_STATE._pickStatus!=null?UI_STATE._pickStatus:(cur.status||'');const note=el('rv_note').value;const adj=el('rv_adjust').value;setDecision(st2,sid,status,note,adj);UI_STATE._pickStatus=undefined;showMsg('已保存人工审核');render();renderModal();};
  const cl=el('rv_clear'); if(cl) cl.onclick=()=>{const st2=loadState();clearDecision(st2,sid);UI_STATE._pickStatus=undefined;showMsg('已清除人工审核');render();renderModal();};
}
const WB_UI={
 open(sid){UI_STATE.curSid=sid;UI_STATE.viewKind='large';UI_STATE._pickStatus=undefined;renderModal();},
 setView(v){UI_STATE.viewKind=v;renderModal();},
 pickStatus(k){UI_STATE._pickStatus=k;const st=loadState();const cur=(st.reviews||{})[UI_STATE.curSid]||{};const note=(el('rv_note')||{}).value||cur.note||'';const adj=(el('rv_adjust')||{}).value||cur.content_adjust||'';setDecision(st,UI_STATE.curSid,k,note,adj);showMsg('已选择状态：'+((STATUS_OPTS.find(x=>x[0]===k)||['',''])[1]));render();renderModal();},
 setReplacement(fsid,rsid){const st=loadState();setReplacement(st,fsid,rsid);showMsg(rsid?('已记录建议替换→'+rsid):'已清除建议替换');render();renderModal();},
 close(){closeModal();}
};
function initUI(){
  document.documentElement.style.setProperty('--thumb',(loadState().ui.thumb||200)+'px');
  render();
}
window.WB_APP={emptyState,loadState,saveState,setDecision,clearDecision,setReplacement,matchFilters,filterCases,sortCases,renderCard,renderCards,exportJSON,parseJSONImport,exportCSV,importCSV,parseCSVLine,computeHomeStats,statusCounts,initUI};
window.WB_UI=WB_UI;
if(window.__WB_NO_INIT__!==true && typeof document!=='undefined' && document.getElementById('app')) initUI();
})();
"""


def main() -> int:
    t0 = time.time()
    data = build_data()
    WB.mkdir(parents=True, exist_ok=True)
    (WB / "index.html").write_text(HTML, encoding="utf-8")
    (WB / "app.js").write_text(APP_JS, encoding="utf-8")
    readme = """§14.200.3 冻结2000+独立候补200 审核工作台（离线静态版）

使用方法：
1. 解压本 ZIP 到 Windows 本地任意目录（路径尽量不含特殊符号）。
2. 双击 index.html，用 Chrome / Edge 打开即可；无需服务器、无需联网。
3. 首页为冻结状态与总览；顶部标签切换“全部样本 2200 / 正式冻结 2000 / 独立候补 200 / 替换·候补变更 59 / 待人工决策”。
4. 点击任意卡片打开详情：可查看标准化输入、GT 掩码、半透明叠加、编辑区域裁剪；有原始参考图时可并排查看（参考图不进入模型输入）；同时展示本地视觉预审分类、原自动分类、委托决策依据、替换前后对照和定位计分适用范围。
5. 审核操作（通过/需替换/真值存疑/掩码存疑/内容分类调整/待进一步确认/备注）保存在浏览器 localStorage；可随时导出 JSON/CSV（新key=benchmark2000_review_v1_frozen）。
6. 导入 JSON/CSV 可恢复/合并审核记录；筛选栏新增“§14.200.3变更”和“定位计分口径”筛选；替换/候补变更页展示替换前旧样本与替换后新样本对照（旧样本仅作对照，不在冻结正式集）。
7. 自动检查状态与人工审核状态分开记录；“待人工决策”是自动初判，不代表真值错误。

注意：
- 本页图片为压缩预览/中等分辨率显示资源，正式评测必须使用 dataset/benchmark2000_v1/images、truth.json、inputs.json 与 manifests/batches.json；参考图不进入模型输入。
- 全部2200内容分类已应用本地视觉预审分类（原自动分类保留在 auto_content_* 与 truth 字段）；不要将自动分类或近重复哈希接近直接当最终真值/重复。
- 正式测试集已冻结于 dataset/benchmark2000_v1；候补200独立保存，不计正式成绩。冻结后所有后续评测使用同一输入、真值、sample_id、批次；原候选目录 dataset/benchmark2000_v1_candidate 保留。
"""
    (WB / "README.txt").write_text(readme, encoding="utf-8")
    # validate all asset refs
    missing = []
    for c in data["cases"]:
        for k, rel in (c["assets"] or {}).items():
            if not isinstance(rel, str):
                continue
            if not (WB / rel).exists():
                missing.append(rel)
    print(f"[assets-check] missing={len(missing)}", flush=True)
    # zip
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as zf:
        for p in sorted(WB.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(WB).as_posix())
    sha = sha256_file(ZIP_PATH)
    (ZIP_PATH.with_suffix(ZIP_PATH.suffix + ".sha256")).write_text(
        f"{sha}  {ZIP_PATH.name}\n", encoding="utf-8")
    # asset sizes
    n_assets = sum(1 for p in (ASSETS).rglob("*") if p.is_file())
    sizes = {d.name: sum(p.stat().st_size for p in d.rglob("*") if p.is_file())
             for d in sorted(ASSETS.iterdir()) if d.is_dir()}
    summary = {
        "schema": "workbench_summary_14200_3/1", "created_at": status_now(),
        "cases": data["total_n"], "formal_n": data["formal_n"], "reserve_n": data["reserve_n"],
        "workbench_dir": str(WB), "assets_n": n_assets, "assets_missing": missing,
        "assets_bytes": sizes, "assets_total_mb": round(sum(sizes.values()) / 1e6, 2),
        "workbench_dir_mb": round(sum(p.stat().st_size for p in WB.rglob("*") if p.is_file()) / 1e6, 2),
        "zip_path": str(ZIP_PATH), "zip_bytes": ZIP_PATH.stat().st_size,
        "zip_mb": round(ZIP_PATH.stat().st_size / 1e6, 2),
        "zip_sha256": sha,
        "html_bytes": (WB / "index.html").stat().st_size,
        "app_js_bytes": (WB / "app.js").stat().st_size,
        "data_js_bytes": (WB / "data.js").stat().st_size,
        "seconds": round(time.time() - t0, 1),
    }
    jwrite(EXP / "analysis/workbench_summary.json", summary)
    jwrite(OUT / "manifests/workbench_summary.json", summary)
    jwrite(OUT / "review/workbench_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
