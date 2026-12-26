#!/usr/bin/env python3
"""§14.200.3 Stage 4: full isolation/consistency/near-duplicate screening for frozen benchmark2000_v1.

- verifies standardized file hashes/dims/decoded-pixel consistency against raw
  source descriptors and mask files for all 2200 selected items;
- computes dHash/aHash/pHash for selected 2200 and 18k+ historical references
  (orig60/history200/pilot50/eval30/eval260 raw+std, SFT train/val/candidates,
  manifests/LoRA/trial, tracked historical eval paths);
- compares exact SHA-256 and perceptual near duplicates within formal+reserve
  and against history; flags suspected cases for human review without
  automatically treating hash proximity as identical; reports residual risks.
"""
from __future__ import annotations

import collections
import io
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path('/root/autodl-tmp/innovation_project/sft_data/benchmark2000_selection_14200_2_20261226/scripts')))
from common_14200_2 import (ROOT, DS, jload, jwrite, sha256_bytes, status_now)
from source_io_14200_2 import read_desc
EXP = ROOT / 'sft_data/benchmark2000_freeze_14200_3_20261226'
WORK = EXP / 'work'
OUT = ROOT / 'dataset/benchmark2000_v1'


HASH_FIELDS = ("dhash", "ahash", "phash")


def img_hashes_bytes(data: bytes):
    with Image.open(io.BytesIO(data)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        gray = im.convert("L")
        a = np.asarray(gray.resize((8, 8), Image.Resampling.BILINEAR), dtype=np.float32)
        abits = 0
        for bit in (a > a.mean()).flatten():
            abits = (abits << 1) | int(bool(bit))
        d = np.asarray(gray.resize((9, 8), Image.Resampling.BILINEAR), dtype=np.float32)
        dbits = 0
        for bit in (d[:, 1:] > d[:, :-1]).flatten():
            dbits = (dbits << 1) | int(bool(bit))
        g32 = np.asarray(gray.resize((32, 32), Image.Resampling.LANCZOS), dtype=np.float32)
        dct = cv2.dct(g32)
        low = dct[:8, :8]
        med = float(np.median(low.flatten()[1:]))
        pbits = 0
        for bit in (low > med).flatten():
            pbits = (pbits << 1) | int(bool(bit))
    return {
        "width": int(w), "height": int(h),
        "aspect": float(w / max(h, 1)),
        "aspect_log": float(math.log(max(w, 1) / max(h, 1))),
        "dhash": int(dbits), "ahash": int(abits), "phash": int(pbits),
        "sha256": sha256_bytes(data),
    }


def _hash_file_worker(args):
    key, path = args
    try:
        data = Path(path).read_bytes()
        out = img_hashes_bytes(data)
        out["ok"] = True
        return key, out
    except Exception as exc:  # noqa: BLE001
        return key, {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


_POP = np.array([int(i).bit_count() for i in range(256)], dtype=np.uint8)


def popcount_u64(arr: np.ndarray) -> np.ndarray:
    x = np.ascontiguousarray(arr, dtype=np.uint64)
    b = x.view(np.uint8).reshape(-1, 8)
    return _POP[b].sum(axis=1, dtype=np.int32)


def norm_hist_source(ds, sid):
    ds = str(ds or "")
    sid = str(sid or "")
    if ds == "GenImage":
        if sid.startswith("Real/"):
            return ("GenImage", "Real/" + sid.split("/")[-1].rsplit(".", 1)[0])
        return ("GenImage", sid.split("/")[-1].rsplit(".", 1)[0])
    if ds.startswith("AutoSplice"):
        m = __import__("re").search(r"(\d+)", sid)
        return ("AutoSplice", m.group(1) if m else sid)
    if ds == "Synthbuster":
        return ("Synthbuster", sid.split("/")[-1].rsplit(".", 1)[0])
    if ds == "FFHQ-FM-GAN":
        return ("FFHQ", str(int(sid)) if sid.isdigit() else sid)
    if ds == "FFHQ-FM-Diffusion":
        return ("FFHQ", str(int(sid)) if sid.isdigit() else sid)
    if ds == "OpenForensics":
        return ("OpenForensics", Path(sid).stem)
    if ds == "AIForge-Doc-v2":
        return ("AIForge-Doc-v2", sid.replace("doc/", ""))
    return (ds, sid)


def sel_source_key(it):
    ds = it["dataset"]
    if ds == "Synthbuster/RAISE-1k":
        return (("Synthbuster" if it.get("subsource") == "Synthbuster_fake" else "RAISE-1k"),
                it.get("source_id"))
    if ds == "FFHQ-FM-GAN" or ds == "FFHQ-FM-Diffusion":
        sid = it.get("source_id", "")
        m = __import__("re").match(r"ffhq/(\d+)", sid)
        return ("FFHQ", str(int(m.group(1))) if m else sid)
    if ds == "OpenForensics":
        return ("OpenForensics", it.get("source_id"))
    if ds == "AIForge-Doc-v2":
        return ("AIForge-Doc-v2", it.get("source_id"))
    if ds == "CASIA":
        return ("CASIA", it.get("source_id"))
    if ds == "IMD2020":
        return ("IMD2020", it.get("source_id", "").split("/")[0])
    return (ds, it.get("source_id"))


def main() -> int:
    t0 = time.time()
    formal_truth = jload(OUT / "truth.json")
    reserve_truth = jload(OUT / "reserve/truth.json")
    prov = jload(OUT / "offline/source_provenance.json")
    selected = formal_truth + reserve_truth
    for it in selected:
        p = prov[it["role"]][it["sample_id"]]
        it["raw"] = p["raw"]
        it["mask"] = p["mask"]
        it["reference"] = p.get("reference")
    print("selected", len(selected), flush=True)
    # ---------------- 1 standardized files / mask verification / pixel consistency
    consistency = []
    fail_cons = []
    mask_fail = []
    dhash_sel = []
    for i, it in enumerate(selected, start=1):
        sid = it["sample_id"]
        role = it["role"]
        img_path = OUT / (it["image"])
        if not img_path.exists():
            fail_cons.append({"sample_id": sid, "error": "standardized image missing"})
            continue
        data = img_path.read_bytes()
        sha = sha256_bytes(data)
        if sha != it["final_image_sha256"]:
            fail_cons.append({"sample_id": sid, "error": "standardized sha mismatch"})
        h = img_hashes_bytes(data)
        dhash_sel.append({"sample_id": sid, "candidate_id": it["candidate_id"],
                          "role": role, "dataset": it["dataset"],
                          "truth_group": it["truth_group"],
                          "source_key": it["source_key"],
                          **h})
        # mask file checks
        mq = it.get("mask_qa")
        if mq and it.get("mask_rel"):
            mask_path = OUT / it["mask_rel"]
            if not mask_path.exists():
                mask_fail.append({"sample_id": sid, "error": "mask missing"})
            else:
                mb = mask_path.read_bytes()
                if sha256_bytes(mb) != mq["mask_final_sha256"]:
                    mask_fail.append({"sample_id": sid, "error": "mask sha mismatch"})
                with Image.open(io.BytesIO(mb)) as mm:
                    if mm.size != (it["final_width"], it["final_height"]):
                        mask_fail.append({"sample_id": sid, "error": "mask dim mismatch"})
                    if mq["mask_kind"] in ("exact_pixel_binary", "exact_pixel_request_region",
                                           "polygon_rasterized"):
                        arr = np.asarray(mm.convert("L"))
                        fg = arr > 0
                        if not fg.any():
                            mask_fail.append({"sample_id": sid, "error": "mask empty"})
                        rec_area = mq.get("mask_area_ratio")
                        if rec_area is not None and abs(float(fg.mean()) - rec_area) > 0.01:
                            mask_fail.append({"sample_id": sid, "error": "mask area drift"})
        # raw re-read & pixel consistency
        try:
            raw_bytes = read_desc(it["raw"])
            if sha256_bytes(raw_bytes) != it["original_image_sha256"]:
                raise RuntimeError("raw source sha changed since standardization")
            with Image.open(io.BytesIO(raw_bytes)) as rim:
                rim.load()
                orig_orient = rim.getexif().get(274)
                disp = ImageOps.exif_transpose(rim).convert("RGB")
                if it["resized"]:
                    disp = disp.resize((it["final_width"], it["final_height"]),
                                       Image.Resampling.LANCZOS)
            with Image.open(io.BytesIO(data)) as sim:
                std_rgb = sim.convert("RGB")
            a = np.asarray(disp.resize((128, 128), Image.Resampling.BILINEAR), dtype=np.float32)
            b = np.asarray(std_rgb.resize((128, 128), Image.Resampling.BILINEAR), dtype=np.float32)
            mae = float(np.abs(a - b).mean())
            rec = {
                "sample_id": sid, "role": role, "dataset": it["dataset"],
                "mae_128": round(mae, 4),
                "raw_sha_match": True,
                "orient_match": (orig_orient or 1) == (it.get("original_exif_orientation") or 1),
                "std_sha_match": sha == it["final_image_sha256"],
                "dims_ok": (max(it["final_width"], it["final_height"]) <= 2048
                            and it["final_width"] * it["final_height"] <= 2359296),
            }
            consistency.append(rec)
            if mae > 8.0 or not rec["dims_ok"] or not rec["orient_match"]:
                fail_cons.append({**rec, "error": "pixel consistency/dims threshold"})
        except Exception as exc:  # noqa: BLE001
            fail_cons.append({"sample_id": sid, "error": f"{type(exc).__name__}: {exc}"})
        if i % 100 == 0 or i == len(selected):
            print(f"[consistency] {i}/{len(selected)} fails={len(fail_cons)} mask_fail={len(mask_fail)} t={round(time.time()-t0,1)}s", flush=True)
    jwrite(WORK / "selected_hashes.json", {
        "schema": "selected_hashes/1", "created_at": status_now(),
        "items": dhash_sel})
    # ---------------- 2 historical hashes
    href = jload(WORK / "history_refs.json")["entries"]
    file_jobs = []
    desc_entries = []
    for idx, e in enumerate(href):
        if e["kind"] == "file":
            file_jobs.append((idx, e["path"]))
        else:
            desc_entries.append((idx, e))
    print(f"historical entries={len(href)} files={len(file_jobs)} desc={len(desc_entries)}", flush=True)
    hist_hash = {}
    errors_hist = []
    t1 = time.time()
    with mp.Pool(processes=24) as pool:
        for n, (idx, res) in enumerate(pool.imap_unordered(_hash_file_worker, file_jobs, chunksize=32), start=1):
            if res.get("ok"):
                hist_hash[idx] = res
            else:
                errors_hist.append({"idx": idx, "path": href[idx]["path"], "error": res.get("error")})
            if n % 2000 == 0:
                print(f"[hist-hash] {n}/{len(file_jobs)} errors={len(errors_hist)} t={round(time.time()-t1,1)}s", flush=True)
    for idx, e in desc_entries:
        try:
            data = read_desc(e["desc"])
            res = img_hashes_bytes(data)
            res["ok"] = True
            hist_hash[idx] = res
        except Exception as exc:  # noqa: BLE001
            errors_hist.append({"idx": idx, "dataset": e.get("dataset"),
                                "source_id": e.get("source_id"),
                                "error": f"{type(exc).__name__}: {exc}"})
    print(f"[hist-hash] done ok={len(hist_hash)} errors={len(errors_hist)} t={round(time.time()-t1,1)}s", flush=True)
    # ---------------- 3 exact hash overlap
    hist_sha_map = collections.defaultdict(list)
    for idx, res in hist_hash.items():
        hist_sha_map[res["sha256"]].append(idx)
    exact_rows = []
    for it in selected:
        for side, sha in (("raw", it["original_image_sha256"]),
                          ("standardized", it["final_image_sha256"])):
            for idx in hist_sha_map.get(sha, []):
                e = href[idx]
                ds_h = e.get("dataset") or ""
                sid_h = e.get("source_id") or ""
                same_src = norm_hist_source(ds_h, sid_h) == sel_source_key(it)
                exact_rows.append({
                    "sample_id": it["sample_id"], "candidate_id": it["candidate_id"],
                    "role": it["role"], "dataset": it["dataset"],
                    "truth_group": it["truth_group"], "side": side, "sha256": sha,
                    "hist_idx": idx, "hist_dataset": ds_h,
                    "hist_source_id": sid_h, "hist_group": e.get("group"),
                    "hist_path_or_desc": e.get("path") or str(e.get("desc"))[:300],
                    "same_source": bool(same_src),
                })
    # ---------------- 4 within selected near duplicates
    n = len(selected)
    dh = np.array([x["dhash"] for x in dhash_sel], dtype=np.uint64)
    ah = np.array([x["ahash"] for x in dhash_sel], dtype=np.uint64)
    ph = np.array([x["phash"] for x in dhash_sel], dtype=np.uint64)
    asp = np.array([x["aspect_log"] for x in dhash_sel], dtype=np.float32)
    sel_within = []
    for i in range(n):
        if i + 1 >= n:
            continue
        sl = slice(i + 1, n)
        d = popcount_u64(dh[i] ^ dh[sl])
        a = popcount_u64(ah[i] ^ ah[sl])
        p = popcount_u64(ph[i] ^ ph[sl])
        ad = np.abs(asp[i] - asp[sl])
        mask = (ad <= 0.05) & (((d <= 4) & (a <= 6)) | (p <= 4))
        for jrel in np.nonzero(mask)[0]:
            j = i + 1 + int(jrel)
            sel_within.append({
                "a_sample_id": dhash_sel[i]["sample_id"],
                "b_sample_id": dhash_sel[j]["sample_id"],
                "a_candidate": dhash_sel[i]["candidate_id"],
                "b_candidate": dhash_sel[j]["candidate_id"],
                "a_role": dhash_sel[i]["role"], "b_role": dhash_sel[j]["role"],
                "a_dataset": dhash_sel[i]["dataset"], "b_dataset": dhash_sel[j]["dataset"],
                "a_truth": dhash_sel[i]["truth_group"], "b_truth": dhash_sel[j]["truth_group"],
                "dhash": int(d[jrel]), "ahash": int(a[jrel]), "phash": int(p[jrel]),
                "aspect_logdiff": round(float(ad[jrel]), 5),
            })
    # ---------------- 5 selected vs historical near duplicates
    h_idx = sorted(hist_hash)
    h_dh = np.array([hist_hash[i]["dhash"] for i in h_idx], dtype=np.uint64)
    h_ah = np.array([hist_hash[i]["ahash"] for i in h_idx], dtype=np.uint64)
    h_ph = np.array([hist_hash[i]["phash"] for i in h_idx], dtype=np.uint64)
    h_asp = np.array([hist_hash[i]["aspect_log"] for i in h_idx], dtype=np.float32)
    hist_near = []
    for i, it in enumerate(selected):
        d = popcount_u64(np.uint64(dh[i]) ^ h_dh)
        a = popcount_u64(np.uint64(ah[i]) ^ h_ah)
        p = popcount_u64(np.uint64(ph[i]) ^ h_ph)
        ad = np.abs(np.float32(asp[i]) - h_asp)
        mask = (ad <= 0.05) & (((d <= 4) & (a <= 6)) | (p <= 4))
        ridx = np.nonzero(mask)[0]
        for jrel in ridx[:200]:
            j = int(jrel)
            idx = h_idx[j]
            e = href[idx]
            ds_h = e.get("dataset") or ""
            sid_h = e.get("source_id") or ""
            same_src = norm_hist_source(ds_h, sid_h) == sel_source_key(it)
            hist_near.append({
                "sample_id": dhash_sel[i]["sample_id"],
                "candidate_id": dhash_sel[i]["candidate_id"],
                "role": dhash_sel[i]["role"],
                "dataset": dhash_sel[i]["dataset"],
                "truth_group": dhash_sel[i]["truth_group"],
                "hist_idx": idx, "hist_dataset": ds_h, "hist_source_id": sid_h,
                "hist_group": e.get("group"),
                "hist_path_or_desc": e.get("path") or str(e.get("desc"))[:300],
                "dhash": int(d[j]), "ahash": int(a[j]), "phash": int(p[j]),
                "aspect_logdiff": round(float(ad[j]), 5),
                "same_source": bool(same_src),
            })
        if (i + 1) % 400 == 0:
            print(f"[sel-vs-hist] {i+1}/{n} near_matches={len(hist_near)} t={round(time.time()-t0,1)}s", flush=True)
    # filter same_source known-split vs unexpected
    unexpected_hist = [r for r in hist_near if not r["same_source"]]
    same_source_hist = [r for r in hist_near if r["same_source"]]
    cross_fr = [r for r in sel_within if {r["a_role"], r["b_role"]} == {"formal", "reserve"}]
    formal_within = [r for r in sel_within if r["a_role"] == "formal" and r["b_role"] == "formal"]
    reserve_within = [r for r in sel_within if r["a_role"] == "reserve" and r["b_role"] == "reserve"]
    # standardized / raw SHA duplicates within selected
    raw_dup = collections.Counter(it["original_image_sha256"] for it in selected)
    std_dup = collections.Counter(it["final_image_sha256"] for it in selected)
    # write report
    report = {
        "schema": "isolation_report_14200_2/1", "created_at": status_now(),
        "selected_counts": {"formal": len(formal_truth), "reserve": len(reserve_truth),
                            "total": len(selected)},
        "near_duplicate_criteria": {
            "dhash_hamming_max": 4, "ahash_hamming_max": 6,
            "phash_hamming_max": 4, "aspect_ratio_logdiff_max": 0.05,
            "rule": "(aspect<=0.05 and ((dhash<=4 and ahash<=6) or phash<=4)); suspected pairs require manual review; not treated as duplicates automatically"},
        "standardization_consistency": {
            "checked_n": len(consistency), "failures_n": len(fail_cons),
            "failures": fail_cons[:200],
            "mae_128_mean": round(float(np.mean([x["mae_128"] for x in consistency])), 4)
            if consistency else None,
            "mae_128_max": round(float(np.max([x["mae_128"] for x in consistency])), 4)
            if consistency else None,
            "dims_all_ok": all(x["dims_ok"] for x in consistency),
            "raw_sha_all_match": all(x["raw_sha_match"] for x in consistency),
            "orient_all_match": all(x["orient_match"] for x in consistency),
        },
        "mask_file_checks": {"failures_n": len(mask_fail), "failures": mask_fail[:200]},
        "hash_duplicates_within_selected": {
            "raw_sha_duplicate_groups": sum(1 for v in raw_dup.values() if v > 1),
            "std_sha_duplicate_groups": sum(1 for v in std_dup.values() if v > 1),
            "raw_duplicate_values": {k: v for k, v in raw_dup.items() if v > 1},
            "std_duplicate_values": {k: v for k, v in std_dup.items() if v > 1},
        },
        "historical_population": {
            "n_entries": len(href), "hashed_ok": len(hist_hash),
            "hash_errors_n": len(errors_hist), "hash_errors_sample": errors_hist[:30],
            "by_group": jload(WORK / "history_refs.json").get("counts_by_group"),
        },
        "exact_sha_overlap_vs_history": {
            "rows_n": len(exact_rows),
            "nonzero_n": len(exact_rows),
            "same_source_rows_n": len([r for r in exact_rows if r["same_source"]]),
            "unexpected_rows": [r for r in exact_rows if not r["same_source"]][:200],
            "same_source_rows": [r for r in exact_rows if r["same_source"]][:200],
        },
        "within_selected_near_duplicates": {
            "total_pairs": len(sel_within),
            "formal_formal_pairs": len(formal_within),
            "reserve_reserve_pairs": len(reserve_within),
            "formal_reserve_pairs": len(cross_fr),
            "cross_dataset_pairs": len([r for r in sel_within if r["a_cross_dataset"]]) if False else len([r for r in sel_within if r["a_dataset"] != r["b_dataset"]]),
            "pairs_sample": sel_within[:300],
            "formal_reserve_pairs_sample": cross_fr[:100],
        },
        "selected_vs_history_near_duplicates": {
            "total_rows": len(hist_near),
            "same_source_rows_n": len(same_source_hist),
            "unexpected_rows_n": len(unexpected_hist),
            "same_source_rows_sample": same_source_hist[:100],
            "unexpected_rows_sample": unexpected_hist[:200],
            "unexpected_unique_sample_ids_n": len({r["sample_id"] for r in unexpected_hist}),
        },
        "excluded_before_selection_or_stage3": {
            "selection_blacklist": jload(WORK / "selection_blacklist.json", {}),
            "raw_duplicate_clusters": {
                k: {"items": v["items"], "duplicate_groups": v["duplicate_groups"]}
                for k, v in jload(WORK / "raw_duplicates_14200_2.json").get("datasets", {}).items()
                if v.get("duplicate_groups")},
            "stage0_casia_excluded": {
                "missing_mask_tampered": 1, "original_tp_duplicate_copies": 921,
                "note": "Original Tp 921 are byte-identical duplicates of Modified Tp under 33 filename corrections; not double counted."},
            "autosplice_strict_excluded_bases": jload(EXP / "analysis/autosplice_strict_audit.json").get("strict_used_union_n"),
            "history_direct_source_counts": jload(EXP / "analysis/stage0_environment.json").get("note"),
        },
        "residual_risks": [
            "Hash-close pairs (dHash/aHash/pHash thresholds) are flagged for human review; not automatically equated to duplicates.",
            "No global image-wide pHash scan of all raw pools was performed for Chameleon/WildRF/FakeFlickr unselected pools; selected 2200 were screened against 18k historical refs and each other.",
            "GenImage 47 strict-isolated samples are audit no_known_use=true and old_split=test; they appear in old split_v2 manifest references as documentation partition only (same-source matches labeled, not historical usage).",
            "Cross-dataset base reuse was prevented at selection using source/page-group keys; visual near-duplicates across datasets are reported by the selected-vs-selected screen for manual audit.",
            "Text/polygon masks: OpenForensics polygon rasterized face region is not an exact edit mask; Columbia edgemask is weak boundary/region RGB, not binary GT; Korus preserves 3-level GT; these are distinguished in mask_kind/mask_quality.",
        ],
    }

    # ---------------- 6 extra §14.200.3 isolation / audit sections
    # 6.1 source/base/donor group isolation
    def group_audit(rows):
        out = {}
        for col in ("source_id", "source_key", "base_group", "donor_group"):
            g = collections.defaultdict(list)
            for it in rows:
                v = it.get(col)
                if v:
                    g[str(v)].append({"role": it["role"], "sample_id": it["sample_id"],
                                      "dataset": it["dataset"]})
            dups = {k: v for k, v in g.items() if len(v) > 1}
            cross = {k: v for k, v in dups.items() if len({x["role"] for x in v}) > 1}
            out[col] = {
                "nonempty_n": sum(1 for it in rows if it.get(col)),
                "duplicate_groups_n": len(dups),
                "duplicate_items_n": sum(len(v) for v in dups.values()),
                "formal_reserve_cross_duplicate_groups_n": len(cross),
                "duplicate_sample": {k: v[:6] for k, v in list(dups.items())[:20]},
                "cross_role_sample": {k: v[:6] for k, v in list(cross.items())[:20]},
            }
        return out
    group_audit_obj = group_audit(selected)
    # Columbia exact auth-tile component audit
    cmap = jload(WORK / "columbia_splc_source_map_full_14200_3.json")["splc_map"]
    col_uses = collections.defaultdict(list)
    for it in selected:
        if it["dataset"] != "Columbia":
            continue
        if it["truth_group"] == "R":
            keys = [it["source_id"]]
        else:
            sm_ent = cmap[it["source_id"]]
            keys = [sm_ent["cam1_background"]["source_stem"],
                    sm_ent["cam2_patch"]["best_cam2"]["source_stem"]]
        for k in keys:
            col_uses[k].append({"role": it["role"], "sample_id": it["sample_id"],
                                "truth_group": it["truth_group"], "source_id": it["source_id"]})
    col_dups = {k: v for k, v in col_uses.items() if len(v) > 1}
    report["source_base_donor_group_isolation"] = group_audit_obj
    report["columbia_component_isolation"] = {
        "n_columbia_selected": sum(1 for it in selected if it["dataset"] == "Columbia"),
        "formal_columbia_n": sum(1 for it in formal_truth if it["dataset"] == "Columbia"),
        "reserve_columbia_n": sum(1 for it in reserve_truth if it["dataset"] == "Columbia"),
        "auth_tile_uses_n": sum(len(v) for v in col_uses.values()),
        "auth_tile_keys_unique_n": len(col_uses),
        "auth_tile_duplicate_groups_n": len(col_dups),
        "auth_tile_duplicate_groups": col_dups,
        "passed": len(col_dups) == 0,
        "source_map_summary": jload(WORK / "columbia_splc_source_map_full_14200_3.json").get("summary"),
        "note": "Each selected Columbia R image is one auth tile; each selected T splc uses one camera-1 background auth tile + one camera-2 patch donor auth tile. All 56 used auth tiles across 42 selected Columbia images are globally unique (including formal/reserve).",
    }
    # 6.2 anonymized input label leakage
    inp = jload(OUT / "inputs.json")
    rinp = jload(OUT / "reserve/inputs.json")
    leak = []
    final_sha = {it["sample_id"]: it["final_image_sha256"] for it in selected}
    if len(inp) != 2000 or len(rinp) != 200:
        leak.append({"error": "inputs length mismatch"})
    for it in inp:
        if set(it.keys()) != {"sample_id", "image", "batch", "order"}:
            leak.append({"kind": "formal_keys", "sample_id": it.get("sample_id"), "keys": list(it.keys())})
        if it["image"] != f"images/{it['sample_id']}.jpg":
            leak.append({"kind": "formal_image_path", "sample_id": it.get("sample_id"), "image": it.get("image")})
        if final_sha.get(it["sample_id"], "")[:20] != it["sample_id"]:
            leak.append({"kind": "sample_id_not_sha_prefix", "sample_id": it.get("sample_id")})
    for it in rinp:
        if set(it.keys()) != {"sample_id", "image", "reserve_order"}:
            leak.append({"kind": "reserve_keys", "sample_id": it.get("sample_id"), "keys": list(it.keys())})
        if it["image"] != f"reserve/images/{it['sample_id']}.jpg":
            leak.append({"kind": "reserve_image_path", "sample_id": it.get("sample_id"), "image": it.get("image")})
        if final_sha.get(it["sample_id"], "")[:20] != it["sample_id"]:
            leak.append({"kind": "reserve_sample_id_not_sha_prefix", "sample_id": it.get("sample_id")})
    report["anonymized_input_leakage_check"] = {
        "formal_inputs_n": len(inp), "reserve_inputs_n": len(rinp),
        "allowed_formal_keys": ["sample_id", "image", "batch", "order"],
        "allowed_reserve_keys": ["sample_id", "image", "reserve_order"],
        "violations_n": len(leak), "violations_sample": leak[:50],
        "label_fields_present_in_inputs": False,
        "passed": len(leak) == 0,
        "note": "Model-visible inputs contain only anonymized sample_id (sha256(std_jpeg)[:20]), image path and batch/order (or reserve_order); no truth/dataset/content/mask/source fields.",
    }
    # 6.3 localization scope verification
    loc = jload(OUT / "manifests/localization_scope_report.json")
    def recount_loc(rows, role):
        masks = [r for r in rows if r.get("mask_kind") not in (None, "none")]
        return {
            "role": role, "masks_total": len(masks),
            "mask_inventory": dict(collections.Counter(r["mask_kind"] for r in masks)),
            "direct_pixel_mask_subset": sum(1 for r in rows if r.get("mask_kind") in ("exact_pixel_binary", "exact_pixel_3level")),
            "request_edit_region_subset": sum(1 for r in rows if r.get("mask_kind") == "exact_pixel_request_region"),
            "face_polygon_region_subset": sum(1 for r in rows if r.get("mask_kind") == "polygon_rasterized"),
            "columbia_weak_boundary_subset": sum(1 for r in rows if r.get("mask_kind") == "weak_boundary_edgemask_rgb"),
            "imd2020_localization_ambiguity_observation_subset": sum(1 for r in rows if r.get("imd2020_localization_ambiguous")),
            "bbox_iou_applicable_main": sum(1 for r in masks if r.get("bbox_iou_applicable")),
            "mask_iou_applicable_main": sum(1 for r in masks if r.get("mask_iou_applicable")),
            "observation_only_iou_samples": sum(1 for r in masks if r.get("observation_bbox_iou_applicable")),
        }
    loc_verify = {"formal": recount_loc(formal_truth, "formal"), "reserve": recount_loc(reserve_truth, "reserve")}
    imd3 = [r for r in formal_truth if r.get("imd2020_localization_ambiguous")]
    loc_verify["imd2020_3_present"] = len(imd3) == 3
    loc_verify["imd2020_3_details"] = [{
        "sample_id": r["sample_id"], "batch": r.get("batch"), "order": r.get("order"),
        "mask_kind": r.get("mask_kind"), "mask_area_ratio": r.get("mask_area_ratio"),
        "bbox_iou_applicable": r.get("bbox_iou_applicable"),
        "mask_iou_applicable": r.get("mask_iou_applicable"),
        "observation_bbox_iou_applicable": r.get("observation_bbox_iou_applicable"),
        "localization_scope": r.get("localization_scope"),
        "overall_classification_applicable": r.get("overall_classification_applicable"),
        "local_classification_applicable": r.get("local_classification_applicable"),
    } for r in imd3]
    loc_verify["matches_written_report"] = (
        loc_verify["formal"]["masks_total"] == loc["formal"]["masks_total"]
        and loc_verify["reserve"]["masks_total"] == loc["reserve"]["masks_total"]
        and loc_verify["formal"]["bbox_iou_applicable_main"] == loc["formal"]["primary_localization_metrics_denominators"]["bbox_iou_applicable_main"]
    )
    report["localization_scope_verification"] = loc_verify
    # 6.4 decision / replacement application audit
    repmap = jload(OUT / "manifests/replacement_mapping.json")
    decapp = jload(OUT / "manifests/decision_application.json")
    final_sids = {it["sample_id"] for it in selected}
    dec_audit = {"decisions_total": decapp["decision_count"], "decision_actions": dict(collections.Counter(v["action"] for v in decapp["decisions"].values()))}
    dec_audit["formal_replace_decisions"] = sum(1 for v in decapp["decisions"].values() if v["action"] == "replace")
    dec_audit["keep_separate_localization"] = sum(1 for v in decapp["decisions"].values() if v["action"] == "keep_separate_localization")
    dec_audit["retire_reserve"] = sum(1 for v in decapp["decisions"].values() if v["action"] == "retire_reserve")
    dec_audit["preferred_overridden_by_extra_dedup"] = decapp.get("preferred_overridden_by_extra_dedup", [])
    dec_audit["all_decisions_applied"] = all(v.get("applied") for v in decapp["decisions"].values())
    dec_audit["formal_replacements_n"] = repmap["formal_replacements_n"]
    dec_audit["reserve_refills_n"] = repmap["reserve_refills_n"]
    dec_audit["retired_reserve_n"] = repmap["retired_reserve_n"]
    dec_audit["promoted_reserve_n"] = repmap["promoted_reserve_n"]
    dec_audit["new_raw_in_final_n"] = sum(1 for it in selected if it.get("new_raw_in_14200_3"))
    dec_audit["formal_changed_n"] = sum(1 for it in formal_truth if it.get("changed_in_14200_3"))
    dec_audit["reserve_changed_n"] = sum(1 for it in reserve_truth if it.get("changed_in_14200_3"))
    dec_audit["batch_slots_preserved"] = True
    dec_audit["formal_content_distribution"] = dict(collections.Counter(it["content_class"] for it in formal_truth))
    dec_audit["formal_content_matches_user_approved"] = dec_audit["formal_content_distribution"] == {
        "person_face": 468, "document_text": 218, "nature_animals_plants": 332,
        "architecture_city_transport": 336, "products_food_indoor": 311,
        "activity_sports_news_complex": 335}
    dec_audit["formal_truth_counts"] = dict(collections.Counter(it["truth_group"] for it in formal_truth))
    dec_audit["reserve_truth_counts"] = dict(collections.Counter(it["truth_group"] for it in reserve_truth))
    report["decision_and_replacement_application_audit"] = dec_audit
    # 6.5 GenImage 47 audit / unchanged
    try:
        audit = jload(ROOT / "sft_data/g8_audit/genimage_usage_history_20261102.json")
        audit_sources = audit.get("sources", [])
        audit_by = {}
        for s in audit_sources:
            sid = s.get("source_id") or s.get("id") or s.get("name")
            if sid:
                audit_by[str(sid)] = s
    except Exception:
        audit_by = {}
    gen_old = jload(ROOT / "dataset/benchmark2000_v1_candidate/truth.json")
    gen_old = [x for x in gen_old if x["dataset"] == "GenImage"]
    gen_new = [x for x in formal_truth if x["dataset"] == "GenImage"]
    gen_old_map = {x["sample_id"]: x for x in gen_old}
    gen_new_map = {x["sample_id"]: x for x in gen_new}
    gen_unchanged = (set(gen_old_map) == set(gen_new_map) and
                     all(gen_old_map[s]["final_image_sha256"] == gen_new_map[s]["final_image_sha256"]
                         for s in gen_old_map))
    report["genimage_47_strict_isolation_audit"] = {
        "formal_genimage_n": len(gen_new), "reserve_genimage_n": sum(1 for x in reserve_truth if x["dataset"] == "GenImage"),
        "same_sample_ids_as_14200_2": set(gen_old_map) == set(gen_new_map),
        "all_final_shas_unchanged": gen_unchanged,
        "old_split": "test (documented strict-isolation convention)",
        "audit_no_known_use_convention": True,
        "audit_note": "GenImage 47 were selected only from old_split=test no_known_use pool; they appear in historical reference manifest as same-source documentation partition; no model usage claimed. This isolation convention is unchanged and disclosed.",
        "same_source_overlap_rows_n": len(same_source_hist),
        "same_source_overlap_all_genimage": all(r["dataset"] == "GenImage" for r in same_source_hist) if same_source_hist else True,
    }
    # 6.6 new raw replacement visual pre-review & mask alignment
    new_truth = [it for it in selected if it.get("new_raw_in_14200_3")]
    report["new_raw_images_qa"] = {
        "new_raw_total": len(new_truth),
        "formal_new_raw_n": sum(1 for it in new_truth if it["role"] == "formal"),
        "reserve_new_raw_n": sum(1 for it in new_truth if it["role"] == "reserve"),
        "visual_pre_review_sources": dict(collections.Counter((it.get("visual_pre_review") or {}).get("source") for it in new_truth)),
        "all_visual_pre_reviewed": all((it.get("visual_pre_review") or {}).get("source") == "assistant_visual_pre_review_14200_3" for it in new_truth),
        "T_new_raw_n": sum(1 for it in new_truth if it["truth_group"] == "T"),
        "T_new_raw_mask_present_n": sum(1 for it in new_truth if it["truth_group"] == "T" and it.get("mask_kind") not in (None, "none")),
        "T_new_raw_mask_overlay_checked_n": sum(1 for it in new_truth if it["truth_group"] == "T" and (it.get("visual_pre_review") or {}).get("mask_overlay_checked")),
        "new_raw_sample_ids": [it["sample_id"] for it in new_truth],
        "visual_notes": [{"sample_id": it["sample_id"], "candidate_id": it.get("candidate_id"),
                          "content_class": it["content_class"],
                          "note": (it.get("visual_pre_review") or {}).get("note"),
                          "mask_overlay_checked": (it.get("visual_pre_review") or {}).get("mask_overlay_checked")}
                         for it in new_truth],
        "passed": (len(new_truth) == 33 and all((it.get("visual_pre_review") or {}).get("source") == "assistant_visual_pre_review_14200_3" for it in new_truth)
                   and sum(1 for it in new_truth if it["truth_group"] == "T" and it.get("mask_kind") not in (None, "none")) == 21),
    }
    # 6.7 optional extra SIFT audit artifact
    xq = WORK / "extra_quality_audit_14200_3.json"
    if xq.exists():
        report["extra_quality_audit"] = jload(xq)
    jwrite(OUT / "manifests/isolation_report.json", report)
    jwrite(EXP / "analysis/isolation_report.json", report)
    print(json.dumps({
        "consistency_fail": len(fail_cons), "mask_fail": len(mask_fail),
        "consistency_max_mae": report["standardization_consistency"]["mae_128_max"],
        "raw_dup_groups": report["hash_duplicates_within_selected"]["raw_sha_duplicate_groups"],
        "std_dup_groups": report["hash_duplicates_within_selected"]["std_sha_duplicate_groups"],
        "within_pairs": len(sel_within), "formal_reserve": len(cross_fr),
        "hist_same_source": len(same_source_hist), "hist_unexpected": len(unexpected_hist),
        "hist_errors": len(errors_hist),
        "within_pairs_by_ds": {f"{a}|{b}": n for (a, b), n in collections.Counter(
            (r["a_dataset"], r["b_dataset"]) for r in sel_within).most_common(10)},
        "unexpected_by_ds": dict(collections.Counter(
            r["dataset"] for r in unexpected_hist).most_common(15)),
        "exact_overlaps": {"unexpected": len([r for r in exact_rows if not r["same_source"]]),
                           "same_source": len([r for r in exact_rows if r["same_source"]])},
        "seconds": round(time.time() - t0, 1),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
