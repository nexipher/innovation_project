#!/usr/bin/env python3
"""§15.1 read-only raw-dataset inventory: canonical image rows, source groups,
exact duplicate links and frozen-test isolation.

No model/expert/GPU execution; only reads existing dataset archives/manifests
and benchmark2000 frozen truth/provenance. All outputs are offline metadata;
no new selection is made here.
"""
from __future__ import annotations

import collections
import csv
import gc
import hashlib
import pickle
import io
import json
import lmdb
import os
import re
import tarfile
import time
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "dataset"
OUT = ROOT / "sft_data" / "phase15_data_inventory_20270102"
FROZEN_DIR = DATASET / "benchmark2000_v1"
FREEZE_WORK = ROOT / "sft_data" / "benchmark2000_freeze_14200_3_20261226" / "work"


def now_ts() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def read_chunks_crc(path: Path):
    crc = 0
    size = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            crc = zlib.crc32(b, crc)
            size += len(b)
    return crc & 0xFFFFFFFF, size


def crc_bytes(data: bytes):
    return zlib.crc32(data) & 0xFFFFFFFF, len(data)


def sha256_bytes(data: bytes):
    return hashlib.sha256(data).hexdigest()


# Canonical dataset metadata used in inventory tables.
# license_status is conservative and evidence-based: only local files/README or
# explicit project notes count as documented; otherwise 'unverified_local'.
DATASET_META = {
    "AIForge-Doc-v2": dict(domain="document_text", license_status="documented_CC_BY_NC_SA_4_0",
                           license_note="README/LICENSE in zip: CC BY-NC-SA 4.0, academic non-commercial, gated"),
    "AIGI-Bench": dict(domain="general_image", license_status="unverified_local",
                       license_note="local SOURCE.json only; no license file; verify upstream before training"),
    "AutoSplice": dict(domain="real_base_local_edit", license_status="documented_academic_noncommercial",
                       license_note="README.txt: academic research only, noncommercial"),
    "CASIA": dict(domain="general_image", license_status="unverified_local",
                  license_note="no local license/readme; verify CASIA terms before training"),
    "COVERAGE": dict(domain="natural_photo_copy_move", license_status="documented_noncommercial_research",
                     license_note="readme.txt: copyright, non-commercial research only"),
    "Chameleon": dict(domain="general_image", license_status="documented_academic_only",
                      license_note="local phase14 plan notes Chameleon dataset academic only; verify upstream terms"),
    "CoCoGlide": dict(domain="natural_photo_local_edit", license_status="documented_component_licenses",
                      license_note="COCO annotations CC BY 4.0; Flickr images per-image licenses (incl. NC); per-image review needed"),
    "Columbia": dict(domain="indoor_photo_splicing", license_status="unverified_local",
                     license_note="README has citation/fair-use text, no explicit license; verify before training"),
    "CORD": dict(domain="document_text", license_status="unverified_local",
                 license_note="no standalone local license file; document images carry receipt info; no tamper truth"),
    "DocTamper": dict(domain="document_text", license_status="unverified_local",
                      license_note="no local license file; verify DocTamper terms before training"),
    "EditBench": dict(domain="generated_base_local_edit", license_status="unverified_local",
                      license_note="local subset README/annotations only; verify Google EditBench terms before training"),
    "FakeFlickr": dict(domain="mixed_natural_face_document_generated", license_status="unverified_local",
                       license_note="no local license file; Flickr-derived and generated images; verify upstream terms"),
    "FFHQ-FM-Diffusion": dict(domain="person_face", license_status="unverified_local",
                              license_note="FFHQ-derived faces; no local license file; verify FFHQ/FFHQ-FM terms"),
    "FFHQ-FM-GAN": dict(domain="person_face", license_status="unverified_local",
                        license_note="FFHQ-derived faces; no local license file; verify FFHQ/FFHQ-FM terms"),
    "GenImage": dict(domain="general_generation", license_status="unverified_local",
                     license_note="no local license file in raw GenImage/Real dirs; verify upstream terms"),
    "IMD2020": dict(domain="web_natural_edit", license_status="unverified_local",
                    license_note="no local license/readme; verify IMD2020 terms before training"),
    "Korus": dict(domain="camera_photo_local_edit", license_status="documented_educational_research",
                  license_note="zip readme.md: educational and research purposes only"),
    "MNW": dict(domain="external_generation", license_status="documented_eval_only",
                license_note="manifest/agent notes: MNW evaluation only, no training/SFT or commercial use; DIV2K academic"),
    "OpenForensics": dict(domain="person_face", license_status="unverified_local",
                          license_note="no local license file; verify OpenForensics terms before training"),
    "Synthbuster/RAISE-1k": dict(domain="natural_photo_generation", license_status="documented_noncommercial_RAISE",
                                 license_note="RAISE README/License PDF: non-commercial purposes; Synthbuster terms verify upstream"),
    "WildRF": dict(domain="social_media", license_status="unverified_local",
                   license_note="no local license file; verify WildRF terms before training"),
}


def empty_item(dataset, uid, group, label, locator, crc, size, **extra):
    row = {
        "dataset": dataset, "uid": str(uid), "group": str(group), "label": label,
        "locator": locator, "crc": int(crc) if crc is not None else None,
        "size": int(size) if size is not None else None,
        "mask_available": bool(extra.pop("mask_available", False)),
        "mask_kind": extra.pop("mask_kind", "none"),
        "role": extra.pop("role", ""),
        "split": extra.pop("split", ""),
    }
    row.update(extra)
    return row


def fkey_frozen(r):
    d = r["dataset"]
    if d == "AIForge-Doc-v2":
        return r["source_key"].split("AIForge:page_group:")[-1]
    if d == "CASIA":
        return r["base_group"].split("CASIA:base:")[-1]
    if d == "IMD2020":
        return r["source_key"].split("IMD2020:")[-1]
    if d.startswith("FFHQ-FM"):
        return r["source_key"].split("FFHQ:")[-1].lstrip("0") or "0"
    return r["source_id"]


def load_frozen():
    formal = json.loads((FROZEN_DIR / "truth.json").read_text())
    reserve = json.loads((FROZEN_DIR / "reserve" / "truth.json").read_text())
    prov = json.loads((FROZEN_DIR / "offline" / "source_provenance.json").read_text())
    rows = []
    for role, arr in (("formal", formal), ("reserve", reserve)):
        for r in arr:
            p = prov[role].get(r["sample_id"], {})
            rows.append({
                "sample_id": r["sample_id"], "role": role, "dataset": r["dataset"],
                "truth_group": r["truth_group"], "fkey": fkey_frozen(r),
                "source_id": r.get("source_id"), "source_key": r.get("source_key"),
                "base_group": r.get("base_group"), "donor_group": r.get("donor_group"),
                "provenance": p,
            })
    return rows


# ---------------------------------------------------------------------------
# Raw dataset scanners
# ---------------------------------------------------------------------------
def scan_aiforge(items, extras):
    p = DATASET / "AIForge" / "AIForge-Doc-v2.0.2.zip"
    z = zipfile.ZipFile(p)
    infos = {i.filename: i for i in z.infolist() if not i.is_dir()}
    md = [json.loads(l) for l in z.read("AIForge-Doc-v2.0.2/metadata.jsonl").decode("utf-8-sig").splitlines() if l.strip()]
    sm = list(csv.DictReader(io.StringIO(z.read("AIForge-Doc-v2.0.2/source_mapping.csv").decode("utf-8-sig"))))
    pg_by_spec = {m["spec_id"]: m["page_group"] for m in md}
    for s in sm:
        pg = pg_by_spec[s["spec_id"]]
        for role, member, lab, mask in (
            ("authentic", "AIForge-Doc-v2.0.2/" + s["authentic"], "R", False),
            ("forged", "AIForge-Doc-v2.0.2/" + s["forged"], "T", True),
        ):
            info = infos[member]
            uid = f"{role}:{s['spec_id']}"
            items.append(empty_item(
                "AIForge-Doc-v2", uid, pg, lab,
                {"kind": "zip", "path": str(p), "member": member},
                info.CRC, info.file_size,
                mask_available=mask, mask_kind="exact_pixel_binary" if mask else "none",
                role=role, split=s["split"], spec_id=s["spec_id"],
                authentic_hash=s["authentic_sha256"],
            ))
    extras["AIForge-Doc-v2"] = {
        "raw_image_files": sum(1 for n in infos if n.endswith(".png") and ("/images/" in n or "/authentic/" in n)),
        "raw_mask_files": sum(1 for n in infos if n.endswith(".png") and "/masks/" in n),
        "raw_specs": len(md),
        "raw_page_groups": len({m["page_group"] for m in md}),
        "unique_authentic_sha256": len({s["authentic_sha256"] for s in sm}),
        "group_size_dist": dict(collections.Counter(
            f"R{sum(1 for x in sm if pg_by_spec[x['spec_id']]==pg)}_T{sum(1 for x in md if x['page_group']==pg)}"
            for pg in {m["page_group"] for m in md})),
        "groups_with_multiple_specs": sum(1 for pg, n in collections.Counter(pg_by_spec.values()).items() if n > 1),
    }


def scan_aigi(items, extras):
    total = collections.Counter()
    groups = set()
    dup_crc = 0
    for p in sorted((DATASET / "AIGI-Bench").glob("*.zip")):
        z = zipfile.ZipFile(p)
        for i in z.infolist():
            if i.is_dir() or i.filename == "SOURCE.json":
                continue
            if not i.filename.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            parts = i.filename.split("/")
            gen = parts[0]
            cls = parts[1]
            stem = os.path.splitext(parts[-1])[0]
            grp = f"{gen}/{stem}"
            lab = "R" if cls == "0_real" else "G"
            items.append(empty_item(
                "AIGI-Bench", f"{gen}/{cls}/{stem}", grp, lab,
                {"kind": "zip", "path": str(p), "member": i.filename},
                i.CRC, i.file_size,
                role="real" if lab == "R" else "generated", split="test",
            ))
            total[lab] += 1
            groups.add(grp)
    extras["AIGI-Bench"] = {"raw_rows": sum(total.values()), "raw_groups": len(groups),
                            "raw_labels": dict(total), "raw_masks": 0,
                            "source_url_present": True}


def scan_autosplice(items, extras):
    root = DATASET / "AutoSplice"
    auth = sorted((root / "Authentic").glob("*.jpg"))
    forged = sorted((root / "Forged_JPEG100").glob("*.jpg"))
    masks = {os.path.basename(p).replace("_mask.png", "") for p in (root / "Mask").glob("*.png")}
    gem = {}
    for p in auth:
        base = p.stem
        crc, size = read_chunks_crc(p)
        items.append(empty_item("AutoSplice", f"R:{base}", base, "R",
                                {"kind": "file", "path": str(p)}, crc, size,
                                role="authentic", split="none", mask_kind="none"))
    for p in forged:
        # filename <base>_<variant>.jpg
        stem = p.stem
        base = stem.rsplit("_", 1)[0] if "_" in stem else stem
        crc, size = read_chunks_crc(p)
        items.append(empty_item("AutoSplice", f"T:{stem}", base, "T",
                                {"kind": "file", "path": str(p)}, crc, size,
                                role="forged_jpeg100", split="none",
                                mask_available=base in masks, mask_kind="exact_pixel_binary" if base in masks else "none"))
    extras["AutoSplice"] = {
        "raw_rows": len(auth) + len(forged), "raw_groups": len({p.stem for p in auth} | {p.stem.rsplit('_',1)[0] for p in forged}),
        "raw_labels": {"R": len(auth), "T": len(forged)},
        "raw_masks_shared_base": len(masks),
        "forged_jpeg90_75_derived_duplicates_not_counted": 2 * len(forged),
        "row_mask_available": sum(1 for p in forged if p.stem.rsplit('_', 1)[0] in masks),
    }


def scan_casia(items, extras):
    outer = zipfile.ZipFile(DATASET / "CASIA" / "CASIAv1.zip")
    au = zipfile.ZipFile(io.BytesIO(outer.read("数据集文件夹/CASIAv1/Au.zip")))
    mod = zipfile.ZipFile(io.BytesIO(outer.read("数据集文件夹/CASIAv1/Modified Tp.zip")))
    gt = zipfile.ZipFile(DATASET / "CASIA" / "CASIA 1.0 groundtruth.zip")
    gt_names = {i.filename.split("/")[-1].replace("_gt.png", "") for i in gt.infolist()
                if not i.is_dir() and i.filename.endswith(".png")}
    pool = json.loads((ROOT / "sft_data" / "benchmark2000_selection_14200_2_20261226" / "work" / "pools" / "CASIA.json").read_text())["items"]
    tmeta = {x["source_id"]: x["meta"] for x in pool if x["truth_group"] == "T"}
    for i in au.infolist():
        if i.is_dir() or not i.filename.lower().endswith(".jpg"):
            continue
        stem = os.path.splitext(os.path.basename(i.filename))[0]
        # Au_<cat>_<seq>
        m = re.match(r"Au_([a-z]+)_(\d+)$", stem)
        base = f"{m.group(1)}_{m.group(2)}" if m else stem.split("_", 1)[1]
        items.append(empty_item("CASIA", stem, base, "R",
                                {"kind": "nested_zip", "outer": str(DATASET / "CASIA" / "CASIAv1.zip"),
                                 "inner": "数据集文件夹/CASIAv1/Au.zip", "member": i.filename},
                                i.CRC, i.file_size, role="authentic", split="Au",
                                mask_kind="none"))
    for i in mod.infolist():
        if i.is_dir() or not i.filename.lower().endswith(".jpg"):
            continue
        stem = os.path.splitext(os.path.basename(i.filename))[0]
        meta = tmeta.get(stem)
        if meta:
            base = meta["base_primary"]
        else:
            m = re.search(r"_([a-z]{3}\d{4})_", stem)
            base = m.group(1) if m else stem
            base = re.sub(r"([a-z]{3})(\d{4})", r"\1_\2", base)
        has_mask = stem in gt_names
        items.append(empty_item("CASIA", stem, base, "T",
                                {"kind": "nested_zip", "outer": str(DATASET / "CASIA" / "CASIAv1.zip"),
                                 "inner": "数据集文件夹/CASIAv1/Modified Tp.zip", "member": i.filename},
                                i.CRC, i.file_size, role="tampered", split="Modified Tp",
                                mask_available=has_mask, mask_kind="exact_pixel_binary" if has_mask else "none"))
    extras["CASIA"] = {
        "raw_rows": len([x for x in items if x["dataset"] == "CASIA"]),
        "raw_groups": len({x["group"] for x in items if x["dataset"] == "CASIA"}),
        "raw_labels": {"R": sum(1 for x in items if x["dataset"] == "CASIA" and x["label"] == "R"),
                       "T": sum(1 for x in items if x["dataset"] == "CASIA" and x["label"] == "T")},
        "raw_masks": len(gt_names),
        "raw_tp_without_mask": [x["uid"] for x in items if x["dataset"] == "CASIA" and x["label"] == "T" and not x["mask_available"]],
        "original_tp_alternative_zip_note": "Original Tp.zip has 921 jpgs, 888 same-name/byte-identical to Modified Tp, 33 alternate names; not used by frozen benchmark; identity unresolved",
    }


def scan_coverage(items, extras):
    imgdir = DATASET / "COVERAGE" / "image"
    for f in sorted(imgdir.glob("*.tif")):
        stem = f.stem
        if stem.endswith("t"):
            base = stem[:-1]
            has_mask = (DATASET / "COVERAGE" / "mask" / f"{base}forged.tif").exists()
            crc, size = read_chunks_crc(f)
            items.append(empty_item("COVERAGE", stem, base, "T", {"kind": "file", "path": str(f)},
                                    crc, size, role="tampered", split="official",
                                    mask_available=has_mask, mask_kind="exact_pixel_binary" if has_mask else "none"))
        else:
            crc, size = read_chunks_crc(f)
            items.append(empty_item("COVERAGE", stem, stem, "R", {"kind": "file", "path": str(f)},
                                    crc, size, role="original", split="official", mask_kind="none"))
    cov = [x for x in items if x["dataset"] == "COVERAGE"]
    extras["COVERAGE"] = {"raw_rows": len(cov), "raw_groups": len({x["group"] for x in cov}),
                          "raw_labels": dict(collections.Counter(x["label"] for x in cov)),
                          "raw_masks": len(list((DATASET / "COVERAGE" / "mask").glob("*.tif"))),
                          "mask_files_note": "300 mask files (copy/paste/forged per pair); forged mask used per T row"}


def scan_chameleon(items, extras):
    p = DATASET / "Chameleon" / "Chameleon.zip"
    z = zipfile.ZipFile(p)
    for i in z.infolist():
        if i.is_dir() or not i.filename.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        parts = i.filename.split("/")
        # Chameleon/test/{0_real,1_fake}/<uuid>.jpg
        lab = "R" if "/0_real/" in i.filename else "G"
        stem = os.path.splitext(os.path.basename(i.filename))[0]
        items.append(empty_item("Chameleon", stem, stem, lab,
                                {"kind": "zip", "path": str(p), "member": i.filename},
                                i.CRC, i.file_size, role="real" if lab == "R" else "fake", split="test"))
    ch = [x for x in items if x["dataset"] == "Chameleon"]
    extras["Chameleon"] = {"raw_rows": len(ch), "raw_groups": len({x["group"] for x in ch}),
                           "raw_labels": dict(collections.Counter(x["label"] for x in ch)), "raw_masks": 0}


def scan_cocoglide(items, extras):
    root = DATASET / "CoCoGlide"
    pairs = list(csv.DictReader(open(root / "pairs.csv")))
    for r in pairs:
        g = r["id"]
        for lab, rel, has_mask, role in (("R", r["real"], False, "real"), ("T", r["fake"], True, "fake")):
            p = root / rel
            crc, size = read_chunks_crc(p)
            m = root / r["mask"] if has_mask else None
            items.append(empty_item("CoCoGlide", f"{lab}:{g}", g, lab,
                                    {"kind": "file", "path": str(p)}, crc, size,
                                    role=role, split="none", mask_available=bool(m and m.exists()),
                                    mask_kind="exact_pixel_binary" if has_mask else "none",
                                    mask_path=str(m) if m else None))
    cc = [x for x in items if x["dataset"] == "CoCoGlide"]
    extras["CoCoGlide"] = {"raw_rows": len(cc), "raw_groups": len({x["group"] for x in cc}),
                           "raw_labels": dict(collections.Counter(x["label"] for x in cc)),
                           "raw_masks": len(pairs)}


def build_columbia_groups():
    cm = json.loads((FREEZE_WORK / "columbia_splc_source_map_full_14200_3.json").read_text())
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    auth_dir = DATASET / "Columbia" / "raw" / "4cam_auth"
    splc_dir = DATASET / "Columbia" / "raw" / "4cam_splc"
    auth = sorted(p.stem for p in auth_dir.glob("*.tif"))
    splc = sorted(p.stem for p in splc_dir.glob("*.tif"))
    for a in auth:
        find(a)
    for s in splc:
        e = cm["splc_map"].get(s, {})
        bg = (e.get("cam1_background") or {}).get("source_stem")
        pt = ((e.get("cam2_patch") or {}).get("best_cam2") or {}).get("source_stem")
        if bg:
            find(bg)
            if pt:
                union(bg, pt)
    splc_comp = {}
    for s in splc:
        e = cm["splc_map"].get(s, {})
        bg = (e.get("cam1_background") or {}).get("source_stem")
        splc_comp[s] = find(bg) if bg else None
    return auth, splc, find, splc_comp, cm


def scan_columbia(items, extras):
    auth, splc, find, splc_comp, cm = build_columbia_groups()
    root = DATASET / "Columbia" / "raw"
    for a in auth:
        p = root / "4cam_auth" / f"{a}.tif"
        crc, size = read_chunks_crc(p)
        group = "tile:" + find(a)
        items.append(empty_item("Columbia", f"R:{a}", group, "R",
                                {"kind": "file", "path": str(p)}, crc, size,
                                role="4cam_auth", split="4cam_auth", mask_kind="none", alias=a))
    for s in splc:
        p = root / "4cam_splc" / f"{s}.tif"
        crc, size = read_chunks_crc(p)
        mp = root / "4cam_splc" / "edgemask" / f"{s}_edgemask.jpg"
        comp = splc_comp.get(s)
        group = "tile:" + comp if comp else "splc:" + s
        items.append(empty_item("Columbia", f"T:{s}", group, "T",
                                {"kind": "file", "path": str(p)}, crc, size,
                                role="4cam_splc", split="4cam_splc",
                                mask_available=mp.exists(), mask_kind="weak_boundary_edgemask_rgb" if mp.exists() else "none",
                                mask_path=str(mp) if mp.exists() else None, alias=s))
    col = [x for x in items if x["dataset"] == "Columbia"]
    comps = collections.defaultdict(list)
    for x in col:
        comps[x["group"]].append(x)
    extras["Columbia"] = {
        "raw_rows": len(col), "raw_auth": sum(1 for x in col if x["label"] == "R"),
        "raw_splc": sum(1 for x in col if x["label"] == "T"),
        "raw_auth_tiles": len(auth), "raw_splc_mapped": len(splc),
        "source_components": len(comps),
        "component_sizes": dict(collections.Counter(f"{sum(1 for y in v if y['label']=='R')}R_{sum(1 for y in v if y['label']=='T')}T" for v in comps.values())),
        "largest_component": max((len(v) for v in comps.values()), default=0),
        "raw_masks_weak_edge": sum(1 for x in col if x["mask_available"]),
        "columbia_map_patch_null": sum(1 for s in splc if not ((cm["splc_map"].get(s, {}).get("cam2_patch") or {}).get("best_cam2"))),
    }


def scan_doctamper(items, extras):
    splits = [("Testing", 30000), ("SCD", 18000), ("FCD", 2000)]
    counts = {}
    for split, n in splits:
        p = DATASET / "DocTamper" / split
        env = lmdb.open(str(p), readonly=True, lock=False, max_dbs=1)
        cnt = 0
        with env.begin() as txn:
            for k, v in txn.cursor():
                if not k.startswith(b"image-"):
                    continue
                idx = int(k.split(b"-")[1])
                body = v
                crc = zlib.crc32(body) & 0xFFFFFFFF
                sid = f"{split}_{idx:09d}"
                items.append(empty_item("DocTamper", sid, sid, "T",
                                        {"kind": "lmdb", "path": str(p), "key": k.decode()},
                                        crc, len(body), role="document_tamper", split=split,
                                        mask_available=True, mask_kind="exact_pixel_binary"))
                cnt += 1
        counts[split] = cnt
        env.close()
    extras["DocTamper"] = {"raw_rows": sum(counts.values()), "raw_groups": sum(counts.values()),
                           "raw_labels": {"T": sum(counts.values())},
                           "raw_masks": sum(counts.values()), "raw_split": counts}


def scan_editbench(items, extras):
    root = ROOT / "sft_data" / "editbench_generated_20261130"
    src = list(csv.DictReader(open(root / "sources.csv")))
    for r in src:
        g = r["sample_id"]
        for role, rel_path, lab, has_mask in (
            ("reference", r["raw_reference_path"], "G", False),
            ("edited", r["raw_edited_path"], "E", True),
        ):
            p = ROOT / rel_path
            crc, size = read_chunks_crc(p)
            mp = ROOT / r["raw_mask_path"] if has_mask else None
            items.append(empty_item("EditBench", f"{role}:{g}", g, lab,
                                    {"kind": "file", "path": str(p)}, crc, size,
                                    role=role, split=r.get("split", ""),
                                    mask_available=bool(mp and mp.exists()),
                                    mask_kind="exact_pixel_request_region" if has_mask else "none",
                                    mask_path=str(mp) if mp else None))
    eb = [x for x in items if x["dataset"] == "EditBench"]
    extras["EditBench"] = {"raw_rows": len(eb), "raw_groups": len({x["group"] for x in eb}),
                           "raw_labels": dict(collections.Counter(x["label"] for x in eb)),
                           "raw_masks": len(src)}


def scan_fakeflickr(items, extras):
    root = DATASET / "FakeFlickr" / "data"
    # Pre-scan each tar once: compute crc32/size for every file member.
    tar_crc = {}
    tar_files = list(root.glob("*/*.tar"))
    for tp in tar_files:
        with tarfile.open(tp) as tf:
            for m in tf:
                if not m.isfile():
                    continue
                f = tf.extractfile(m)
                if f is None:
                    continue
                crc = 0; size = 0
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    crc = zlib.crc32(b, crc); size += len(b)
                tar_crc[(str(tp), m.name)] = (crc & 0xFFFFFFFF, size)
    def add_tar_member(dataset, uid, group, label, tp, member, role, mask_available=False, mask_kind="none"):
        crc, size = tar_crc[(str(tp), member)]
        items.append(empty_item(dataset, uid, group, label,
                                {"kind": "tar", "tar": str(tp), "member": member},
                                crc, size, role=role, split="none",
                                mask_available=mask_available, mask_kind=mask_kind))
    # helper to iterate tar members
    def members(sub):
        out = []
        for tp in sorted((root / sub).glob("*.tar")):
            with tarfile.open(tp) as tf:
                for m in tf:
                    if m.isfile():
                        out.append((tp, m.name))
        return out
    for tp, member in members("real"):
        sid = os.path.splitext(os.path.basename(member))[0]
        add_tar_member("FakeFlickr", f"Rorig:{sid}", sid, "R", tp, member, "real_original")
    for tp, member in members("real_rescaled"):
        sid = os.path.splitext(os.path.basename(member))[0]
        add_tar_member("FakeFlickr", f"Rresc:{sid}", sid, "R", tp, member, "real_rescaled_base")
    for sub, lab, role in (("flux_1_dev", "G", "generated_flux_base"), ("sd_3_5_large", "G", "generated_sd_base")):
        for tp, member in members(sub):
            sid = os.path.splitext(os.path.basename(member))[0]
            add_tar_member("FakeFlickr", f"{lab}:{sid}:{sub}", sid, lab, tp, member, role)
    edit_sets = [
        ("flux_fill_real_rescaled", "T", "real_edit_flux_fill", True),
        ("sdxl_inpaint_real_rescaled", "T", "real_edit_sdxl_inpaint", True),
        ("flux_fill_flux_1_dev", "E", "gen_edit_flux_fill", True),
        ("sdxl_inpaint_flux_1_dev", "E", "gen_edit_sdxl_inpaint", True),
        ("flux_fill_sd_3_5_large", "E", "gen_edit_flux_fill", True),
        ("sdxl_inpaint_sd_3_5_large", "E", "gen_edit_sdxl_inpaint", True),
    ]
    for sub, lab, role, has_mask in edit_sets:
        for tp, member in members(sub):
            sid = os.path.splitext(os.path.basename(member))[0]
            add_tar_member("FakeFlickr", f"{lab}:{sid}:{sub}", sid, lab, tp, member, role,
                           has_mask, "exact_pixel_request_region" if has_mask else "none")
    ff = [x for x in items if x["dataset"] == "FakeFlickr"]
    extras["FakeFlickr"] = {
        "raw_rows": len(ff), "raw_groups": len({x["group"] for x in ff}),
        "raw_labels_rows": dict(collections.Counter(x["label"] for x in ff)),
        "rows_by_role": dict(collections.Counter(x["role"] for x in ff)),
        "row_mask_available": sum(1 for x in ff if x["mask_available"]),
        "base_mask_files": len(list((root / "masks").glob("*/*.tar"))) and sum(1 for tp in (root / "masks").glob("*/*.tar") for _ in tarfile.open(tp)),
        "mask_files_note": "3 masks per source (real/flux/sd bases), shared by 2 editors per base",
    }


def norm_ffhq_id(s):
    s = str(s).split("/")[-1].split(".")[0]
    return s.lstrip("0") or "0"


def scan_ffhq(items, extras):
    root = DATASET / "FFHQ-FM"
    rows = list(csv.DictReader(open(root / "Test_jpg_v0.csv")))
    z = zipfile.ZipFile(root / "test_jpg.zip")
    zinfo = {i.filename: i for i in z.infolist() if not i.is_dir()}
    for r in rows:
        fid = norm_ffhq_id(r["FILENAME"].split("_")[0])
        member = "test_jpg/" + r["PATH"].split("test_jpg/")[-1]
        info = zinfo[member]
        lab = "R" if r["IS_MANIPULATED"] == "0" else "T"
        items.append(empty_item("FFHQ-FM-GAN", r["FILENAME"], fid, lab,
                                {"kind": "zip", "path": str(root / "test_jpg.zip"), "member": member},
                                info.CRC, info.file_size,
                                role="gan_manipulated" if lab == "T" else "pristine",
                                split="GAN", mask_available=(lab == "T"),
                                mask_kind="exact_pixel_binary" if lab == "T" else "none"))
    zdm = zipfile.ZipFile(root / "test_jpg_dm.zip")
    zinfo_dm = {i.filename: i for i in zdm.infolist() if not i.is_dir()}
    meta = list(csv.DictReader(io.StringIO(zdm.read("test_jpg_dm/metadata.csv").decode())))
    for r in meta:
        fid = norm_ffhq_id(r["ref_filename"])
        member = "test_jpg_dm/" + r["image_filename"]
        info = zinfo_dm[member]
        lab = "T" if r["edited"] == "True" else "R"
        items.append(empty_item("FFHQ-FM-Diffusion", r["image_filename"], fid, lab,
                                {"kind": "zip", "path": str(root / "test_jpg_dm.zip"), "member": member},
                                info.CRC, info.file_size,
                                role="diffusion_manipulated" if lab == "T" else "pristine",
                                split="Diffusion", mask_available=(lab == "T"),
                                mask_kind="exact_pixel_binary" if lab == "T" else "none",
                                ffhq_ref=r["ref_filename"]))
    ff = [x for x in items if x["dataset"].startswith("FFHQ-FM")]
    extras["FFHQ-FM"] = {
        "raw_rows": len(ff), "raw_groups": len({x["group"] for x in ff}),
        "raw_labels": dict(collections.Counter(x["label"] for x in ff)),
        "raw_by_subset": {
            "GAN": dict(collections.Counter(x["label"] for x in ff if x["dataset"] == "FFHQ-FM-GAN")),
            "Diffusion": dict(collections.Counter(x["label"] for x in ff if x["dataset"] == "FFHQ-FM-Diffusion")),
        },
        "raw_masks_nonempty": sum(1 for x in ff if x["mask_available"]),
        "gan_diffusion_shared_ffhq_groups": len({x["group"] for x in ff if x["dataset"] == "FFHQ-FM-GAN"} &
                                                 {x["group"] for x in ff if x["dataset"] == "FFHQ-FM-Diffusion"}),
        "diffusion_pristine_masks_zero_placeholder": True,
    }


def scan_genimage(items, extras):
    real_dir = DATASET / "Real"
    for p in sorted(real_dir.glob("*.jpg")):
        crc, size = read_chunks_crc(p)
        stem = p.stem
        items.append(empty_item("GenImage", f"R:{stem}", "Real/" + stem, "R",
                                {"kind": "file", "path": str(p)}, crc, size,
                                role="Real", split="Real", mask_kind="none"))
    for gen_dir in sorted((DATASET / "GenImage_Test").iterdir()):
        if not gen_dir.is_dir():
            continue
        gen = gen_dir.name
        for p in sorted(gen_dir.glob("*")):
            if not p.is_file() or p.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                continue
            stem = p.stem
            crc, size = read_chunks_crc(p)
            items.append(empty_item("GenImage", f"G:{stem}", stem, "G",
                                    {"kind": "file", "path": str(p)}, crc, size,
                                    role="generated", split=gen, mask_kind="none"))
    gi = [x for x in items if x["dataset"] == "GenImage"]
    extras["GenImage"] = {"raw_rows": len(gi), "raw_groups": len({x["group"] for x in gi}),
                          "raw_labels": dict(collections.Counter(x["label"] for x in gi)),
                          "raw_masks": 0,
                          "generator_counts": dict(collections.Counter(x["split"] for x in gi))}


def scan_imd2020(items, extras):
    p = DATASET / "IMD2020" / "IMD2020.zip"
    z = zipfile.ZipFile(p)
    mask_stems = {}
    for i in z.infolist():
        if i.is_dir():
            continue
        bn = os.path.basename(i.filename)
        if bn.lower().endswith("_mask.png"):
            mask_stems[i.filename[: -len("_mask.png")]] = True
    for i in z.infolist():
        if i.is_dir():
            continue
        if not i.filename.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        bn = os.path.basename(i.filename)
        folder = i.filename.split("/")[0]
        if bn.lower().endswith("_mask.png"):
            continue
        if "_orig." in bn.lower():
            lab, role, has_mask, kind = "R", "original", False, "none"
            uid = f"R:{folder}"
        else:
            lab, role, has_mask, kind = "T", "edited", True, "exact_pixel_binary"
            uid = "T:" + os.path.splitext(i.filename)[0]
        items.append(empty_item("IMD2020", uid, folder, lab,
                                {"kind": "zip", "path": str(p), "member": i.filename},
                                i.CRC, i.file_size, role=role, split="none",
                                mask_available=has_mask, mask_kind=kind))
    im = [x for x in items if x["dataset"] == "IMD2020"]
    extras["IMD2020"] = {"raw_rows": len(im), "raw_groups": len({x["group"] for x in im}),
                         "raw_labels": dict(collections.Counter(x["label"] for x in im)),
                         "raw_masks": sum(1 for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith("_mask.png"))}


def scan_korus(items, extras):
    p = DATASET / "Korus" / "Korus.zip"
    z = zipfile.ZipFile(p)
    for i in z.infolist():
        if i.is_dir():
            continue
        parts = i.filename.split("/")
        if len(parts) < 4:
            continue
        cam, sub = parts[1], parts[2]
        stem = os.path.splitext(parts[-1])[0]
        if sub == "pristine":
            items.append(empty_item("Korus", f"R:{cam}:{stem}", stem, "R",
                                    {"kind": "zip", "path": str(p), "member": i.filename},
                                    i.CRC, i.file_size, role="pristine", split=cam,
                                    mask_kind="none"))
        elif sub == "tampered-realistic":
            items.append(empty_item("Korus", f"T:{cam}:{stem}", stem, "T",
                                    {"kind": "zip", "path": str(p), "member": i.filename},
                                    i.CRC, i.file_size, role="tampered", split=cam,
                                    mask_available=True, mask_kind="exact_pixel_3level"))
    ko = [x for x in items if x["dataset"] == "Korus"]
    extras["Korus"] = {"raw_rows": len(ko), "raw_groups": len({x["group"] for x in ko}),
                       "raw_labels": dict(collections.Counter(x["label"] for x in ko)),
                       "raw_masks": sum(1 for i in z.infolist() if not i.is_dir() and "/ground-truth/" in i.filename)}


def scan_mnw(items, extras):
    root = DATASET / "mnw_div2k"
    m = json.loads((root / "manifest.json").read_text())
    for s in m["samples"]:
        p = root / s["path"]
        crc, size = read_chunks_crc(p)
        lab = "G" if s["label"] == "Fake" else "R"
        grp = s["path"]
        items.append(empty_item("MNW", s["path"], grp, lab,
                                {"kind": "file", "path": str(p)}, crc, size,
                                role=s["group"], split="external_eval", mask_kind="none",
                                license_block="eval_only_no_training"))
    mn = [x for x in items if x["dataset"] == "MNW"]
    extras["MNW"] = {"raw_rows": len(mn), "raw_groups": len({x["group"] for x in mn}),
                     "raw_labels": dict(collections.Counter(x["label"] for x in mn)),
                     "raw_masks": 0,
                     "license_note": "manifest purpose: External evaluation only; do not use for SFT; MNW no training/commercial; DIV2K academic"}


def scan_openforensics(items, extras):
    p = DATASET / "OpenForensics" / "Val.zip"
    z = zipfile.ZipFile(p)
    zinfo = {i.filename: i for i in z.infolist() if not i.is_dir()}
    meta = json.loads((DATASET / "OpenForensics" / "Val_poly.json").read_text())
    cats = {c["id"]: c["name"] for c in meta["categories"]}
    fake_by_img = collections.Counter()
    for a in meta["annotations"]:
        if cats[a["category_id"]] == "Fake":
            fake_by_img[a["image_id"]] += 1
    img_names = {}
    for im in meta["images"]:
        bn = os.path.basename(im["file_name"])
        img_names[bn] = im["id"]
    for i in z.infolist():
        if i.is_dir() or not i.filename.lower().endswith(".jpg"):
            continue
        bn = os.path.basename(i.filename)
        iid = img_names.get(bn)
        nf = fake_by_img.get(iid, 0)
        lab = "T" if nf > 0 else "R"
        stem = os.path.splitext(bn)[0]
        items.append(empty_item("OpenForensics", stem, stem, lab,
                                {"kind": "zip", "path": str(p), "member": i.filename},
                                i.CRC, i.file_size, role="fake_face" if lab == "T" else "real_only",
                                split="Val", mask_available=(lab == "T"),
                                mask_kind="polygon_rasterized" if lab == "T" else "none",
                                n_fake_faces=nf))
    of = [x for x in items if x["dataset"] == "OpenForensics"]
    extras["OpenForensics"] = {"raw_rows": len(of), "raw_groups": len({x["group"] for x in of}),
                               "raw_labels": dict(collections.Counter(x["label"] for x in of)),
                               "raw_masks_polygon_images": sum(1 for x in of if x["mask_available"]),
                               "images_with_fake_faces": sum(1 for x in of if x["label"] == "T"),
                               "real_only_images": sum(1 for x in of if x["label"] == "R")}


def scan_synthbuster(items, extras):
    zr = zipfile.ZipFile(DATASET / "Synthbuster" / "real_RAISE_1k.zip")
    zf = zipfile.ZipFile(DATASET / "Synthbuster" / "synthbuster_candidates.zip")
    for z, lab, role, zp in ((zr, "R", "RAISE-1k_real", DATASET / "Synthbuster" / "real_RAISE_1k.zip"),
                             (zf, "G", "Synthbuster_fake", DATASET / "Synthbuster" / "synthbuster_candidates.zip")):
        for i in z.infolist():
            if i.is_dir() or not i.filename.lower().endswith(".png"):
                continue
            stem = os.path.splitext(os.path.basename(i.filename))[0]
            gen = i.filename.split("/")[1] if lab == "G" and len(i.filename.split("/")) > 2 else "RAISE-1k"
            items.append(empty_item("Synthbuster/RAISE-1k", f"{lab}:{gen}:{stem}", stem, lab,
                                    {"kind": "zip", "path": str(zp), "member": i.filename},
                                    i.CRC, i.file_size, role=role, split=gen, mask_kind="none"))
    sb = [x for x in items if x["dataset"] == "Synthbuster/RAISE-1k"]
    extras["Synthbuster/RAISE-1k"] = {"raw_rows": len(sb), "raw_groups": len({x["group"] for x in sb}),
                                      "raw_labels": dict(collections.Counter(x["label"] for x in sb)),
                                      "raw_masks": 0,
                                      "raw_fake_generators": dict(collections.Counter(x["split"] for x in sb if x["label"] == "G"))}


def scan_wildrf(items, extras):
    p = DATASET / "WildRF" / "WildRF.zip"
    z = zipfile.ZipFile(p)
    for i in z.infolist():
        if i.is_dir():
            continue
        parts = i.filename.split("/")
        if len(parts) < 4:
            continue
        if parts[1] in ("train", "val"):
            split, platform, cls, fname = parts[1], "none", parts[2], parts[3]
        elif parts[1] == "test" and len(parts) >= 5:
            split, platform, cls, fname = parts[1], parts[2], parts[3], parts[4]
        else:
            continue
        stem = os.path.splitext(fname)[0]
        grp = f"{split}/{platform}/{cls}/{stem}" if split == "test" else f"{split}/{cls}/{stem}"
        lab = "R" if cls == "0_real" else "G"
        items.append(empty_item("WildRF", grp, grp, lab,
                                {"kind": "zip", "path": str(p), "member": i.filename},
                                i.CRC, i.file_size, role=cls, split=split,
                                platform=platform, mask_kind="none"))
    wf = [x for x in items if x["dataset"] == "WildRF"]
    extras["WildRF"] = {"raw_rows": len(wf), "raw_groups": len({x["group"] for x in wf}),
                        "raw_labels": dict(collections.Counter(x["label"] for x in wf)),
                        "raw_splits": dict(collections.Counter(x["split"] for x in wf)),
                        "raw_masks": 0}


def scan_cord(items, extras):
    p = DATASET / "CORD" / "test-00000-of-00001-9c204eb3f4e11791.parquet"
    n = 0
    try:
        import pyarrow.parquet as pq
        t = pq.read_table(p, columns=["image"])
        for row in t.to_pylist():
            n += 1
        use = "pyarrow"
    except Exception:
        try:
            import polars as pl
            df = pl.read_parquet(p)
            n = len(df)
            use = "polars"
        except Exception as e:
            n = 0; use = f"unavailable:{e}"
    extras["CORD"] = {"raw_rows": n if n else "100 (manifest/doc count; parquet reader unavailable)",
                      "raw_labels": {"unlabeled": n if n else 100}, "raw_masks": 0,
                      "reader": use,
                      "note": "no tamper/real truth or masks; observation only unless paired with external labelling"}


SCANNERS = [
    scan_aiforge, scan_aigi, scan_autosplice, scan_casia, scan_coverage, scan_chameleon,
    scan_cocoglide, scan_columbia, scan_doctamper, scan_editbench, scan_fakeflickr,
    scan_ffhq, scan_genimage, scan_imd2020, scan_korus, scan_mnw, scan_openforensics,
    scan_synthbuster, scan_wildrf, scan_cord,
]


def build_raw_items():
    items = []
    extras = {}
    for fn in SCANNERS:
        t0 = time.time()
        fn(items, extras)
        print(f"[scan] {fn.__name__}: cumulative items={len(items)} ({time.time()-t0:.1f}s)", flush=True)
    return items, extras


def load_locator_bytes(locator, cache=None):
    kind = locator["kind"]
    if kind == "file":
        return Path(locator["path"]).read_bytes()
    if kind == "zip":
        with zipfile.ZipFile(locator["path"]) as z:
            return z.read(locator["member"])
    if kind == "nested_zip":
        with zipfile.ZipFile(locator["outer"]) as z:
            inner = zipfile.ZipFile(io.BytesIO(z.read(locator["inner"])))
            return inner.read(locator["member"])
    if kind == "tar":
        with tarfile.open(locator["tar"]) as tf:
            f = tf.extractfile(locator["member"])
            return f.read()
    if kind == "lmdb":
        env = lmdb.open(locator["path"], readonly=True, lock=False, max_dbs=1)
        with env.begin() as txn:
            b = txn.get(locator["key"].encode())
        env.close()
        return b
    raise ValueError(kind)


def verify_exact_duplicates(items):
    """Verify CRC32+size collision groups with SHA-256, batching archive opens."""
    by_crc = collections.defaultdict(list)
    for it in items:
        if it["crc"] is None:
            continue
        by_crc[(it["crc"], it["size"])].append(it)
    multi = [g for g in by_crc.values() if len(g) >= 2]
    members = [it for g in multi for it in g]
    # Deduplicate locator fetch requests by uid
    by_kind = collections.defaultdict(list)
    for it in members:
        by_kind[it["locator"]["kind"]].append(it)
    sha_by_uid = {}
    # files
    for it in by_kind.get("file", []):
        sha_by_uid[it["uid"]] = sha256_bytes(Path(it["locator"]["path"]).read_bytes())
    # zip archives (single open per archive)
    zgroups = collections.defaultdict(list)
    for it in by_kind.get("zip", []):
        zgroups[it["locator"]["path"]].append(it)
    for path, arr in zgroups.items():
        with zipfile.ZipFile(path) as z:
            for it in arr:
                sha_by_uid[it["uid"]] = sha256_bytes(z.read(it["locator"]["member"]))
    # nested zips
    ngroups = collections.defaultdict(list)
    for it in by_kind.get("nested_zip", []):
        ngroups[(it["locator"]["outer"], it["locator"]["inner"])].append(it)
    for (outer, inner), arr in ngroups.items():
        with zipfile.ZipFile(outer) as zo:
            zi = zipfile.ZipFile(io.BytesIO(zo.read(inner)))
            for it in arr:
                sha_by_uid[it["uid"]] = sha256_bytes(zi.read(it["locator"]["member"]))
    # tar archives (single scan per tar)
    tgroups = collections.defaultdict(list)
    for it in by_kind.get("tar", []):
        tgroups[it["locator"]["tar"]].append(it)
    for tar_path, arr in tgroups.items():
        wanted = {it["locator"]["member"] for it in arr}
        with tarfile.open(tar_path) as tf:
            for m in tf:
                if m.isfile() and m.name in wanted:
                    data = tf.extractfile(m).read()
                    for it in arr:
                        if it["locator"]["member"] == m.name:
                            sha_by_uid[it["uid"]] = sha256_bytes(data)
    # lmdb (single env per db)
    lgroups = collections.defaultdict(list)
    for it in by_kind.get("lmdb", []):
        lgroups[it["locator"]["path"]].append(it)
    for db_path, arr in lgroups.items():
        env = lmdb.open(db_path, readonly=True, lock=False, max_dbs=1)
        with env.begin() as txn:
            for it in arr:
                data = txn.get(it["locator"]["key"].encode())
                sha_by_uid[it["uid"]] = sha256_bytes(data) if data is not None else None
        env.close()
    verified_dups = []
    for group in multi:
        sub = collections.defaultdict(list)
        for it in group:
            sha = sha_by_uid.get(it["uid"])
            it["exact_sha256"] = sha
            if sha:
                sub[sha].append(it)
        for sha, ms in sub.items():
            if len(ms) >= 2:
                verified_dups.append({
                    "sha256": sha, "crc32": ms[0]["crc"], "bytes": ms[0]["size"],
                    "members": [{"dataset": m["dataset"], "uid": m["uid"],
                                 "group": m["group"], "label": m["label"]} for m in ms],
                })
    return verified_dups


class DSU:
    def __init__(self, n):
        self.p = list(range(n))
    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def compute_isolation(items, frozen_rows):
    # node key = dataset::group; structural groups union rows inside dataset.
    # exact duplicate groups union nodes across datasets too.
    node_index = {}
    def node_for(dataset, group):
        k = f"{dataset}::{group}"
        if k not in node_index:
            node_index[k] = len(node_index)
        return node_index[k]
    for it in items:
        node_for(it["dataset"], it["group"])
    dsu = DSU(len(node_index))
    # Merge FFHQ-FM-GAN / FFHQ-FM-Diffusion groups sharing the same FFHQ identity.
    fhq_nodes = collections.defaultdict(list)
    for it in items:
        if it["dataset"].startswith("FFHQ-FM"):
            fhq_nodes[it["group"]].append(node_index[f"{it['dataset']}::{it['group']}"])
    for arr in fhq_nodes.values():
        for x in arr[1:]:
            dsu.union(arr[0], x)
    # union exact sha groups
    by_sha = collections.defaultdict(list)
    for it in items:
        # Only verified duplicates have exact_sha256 set; but collision verification sets it for all groups size>=2.
        # Also union all items with same (crc,size) verified group via exact_sha256.
        if it.get("exact_sha256"):
            by_sha[it["exact_sha256"]].append((it["dataset"], it["group"]))
    for sha, pairs in by_sha.items():
        n0 = node_for(*pairs[0])
        for d, g in pairs[1:]:
            dsu.union(n0, node_for(d, g))
    # map frozen sample to node via dataset+fkey; for cross-dataset dataset labels mapping:
    # frozen AIForge group fkey=page_group -> raw group page_group; etc.
    frozen_nodes = {}
    missing_frozen = []
    for fr in frozen_rows:
        ds = fr["dataset"]
        fk = fr["fkey"]
        # FFHQ frozen keys split GAN/Diff-*; raw groups merged by canonical FFHQ id
        if ds.startswith("FFHQ-FM"):
            # raw items exist in both subsets; either matches (and they are unioned)
            k = f"{ds}::{fk}"
            if k not in node_index:
                other = "FFHQ-FM-Diffusion" if ds == "FFHQ-FM-GAN" else "FFHQ-FM-GAN"
                k = f"{other}::{fk}"
            idx = node_index.get(k)
        elif ds == "Columbia":
            arr = [node_index[f"Columbia::{it['group']}"] for it in items
                   if it["dataset"] == "Columbia" and it.get("alias") == fk]
            idx = arr[0] if arr else None
        else:
            idx = node_index.get(f"{ds}::{fk}")
        if idx is not None:
            frozen_nodes.setdefault(dsu.find(idx), []).append(fr)
        else:
            missing_frozen.append({"dataset": ds, "fkey": fk, "sample_id": fr["sample_id"]})
    # Also map frozen samples via provenance exact raw path for datasets where fkey might mismatch (defensive)
    # Count all components: remaining = components with no frozen node.
    for i in range(len(node_index)):
        dsu.find(i)
    comp_items = collections.defaultdict(list)
    for it in items:
        comp_items[dsu.find(node_index[f"{it['dataset']}::{it['group']}"])].append(it)
    frozen_comps = set(frozen_nodes.keys())
    per_ds = {}
    datasets = sorted({it["dataset"] for it in items})
    for ds in datasets:
        ds_items = [it for it in items if it["dataset"] == ds]
        ds_comps = collections.defaultdict(list)
        for it in ds_items:
            ds_comps[dsu.find(node_index[f"{ds}::{it['group']}"])].append(it)
        frozen_ds_comps = {c for c in ds_comps if c in frozen_comps}
        excl_items = [it for c in frozen_ds_comps for it in ds_comps[c]]
        rem_items = [it for c, arr in ds_comps.items() if c not in frozen_comps for it in arr]
        rem_comps = [c for c in ds_comps if c not in frozen_comps]
        # exact dedup within remaining
        seen_sha = set()
        unique_rem = []
        for it in rem_items:
            sha = it.get("exact_sha256") or f"{it['crc']}:{it['size']}:{it['dataset']}:{it['uid']}"
            if sha in seen_sha:
                continue
            seen_sha.add(sha)
            unique_rem.append(it)
        per_ds[ds] = {
            "raw_rows": len(ds_items), "raw_source_nodes": len(ds_comps),
            "raw_labels_rows": dict(collections.Counter(it["label"] for it in ds_items)),
            "row_mask_available": sum(1 for it in ds_items if it["mask_available"]),
            "frozen_rows_in_raw": len(excl_items),
            "frozen_components_touched": len(frozen_ds_comps),
            "excluded_rows_all": len(excl_items),
            "excluded_labels": dict(collections.Counter(it["label"] for it in excl_items)),
            "excluded_source_nodes": len(frozen_ds_comps),
            "remaining_rows": len(rem_items),
            "remaining_labels": dict(collections.Counter(it["label"] for it in rem_items)),
            "remaining_rows_exact_unique": len(unique_rem),
            "remaining_rows_exact_unique_labels": dict(collections.Counter(it["label"] for it in unique_rem)),
            "remaining_source_nodes": len(rem_comps),
            "remaining_mask_available": sum(1 for it in rem_items if it["mask_available"]),
            "excluded_rows_breakdown": "all rows in any component touching frozen formal/reserve (same structural group or verified exact duplicate, including cross-dataset exact duplicates)",
        }
    # global remaining (components without any frozen sample)
    rem_all = []
    for c, arr in comp_items.items():
        if c in frozen_comps:
            continue
        rem_all.extend(arr)
    seen = set(); rem_unique = []
    for it in rem_all:
        sha = it.get("exact_sha256") or f"{it['crc']}:{it['size']}:{it['dataset']}:{it['uid']}"
        if sha in seen:
            continue
        seen.add(sha); rem_unique.append(it)
    excluded_keys = sorted({f"{it['dataset']}::{it['uid']}" for c in frozen_comps for it in comp_items[c]})
    return {
        "per_dataset": per_ds,
        "excluded_raw_keys": excluded_keys,
        "frozen_mapping_missing": missing_frozen,
        "raw_rows_total_label_counts": dict(collections.Counter(it["label"] for it in items)),
        "remaining_rows_total_label_counts": dict(collections.Counter(it["label"] for it in rem_all)),
        "remaining_rows_exact_unique_global": len(rem_unique),
        "remaining_rows_exact_unique_global_labels": dict(collections.Counter(it["label"] for it in rem_unique)),
        "excluded_rows_total": len(items) - len(rem_all),
        "frozen_samples": len(frozen_rows),
        "frozen_components_global": len(frozen_comps),
        "raw_rows_total": len(items),
        "raw_components_total": len(comp_items),
        "remaining_rows_total": sum(v["remaining_rows"] for v in per_ds.values()),
        "remaining_rows_exact_unique_total": sum(v["remaining_rows_exact_unique"] for v in per_ds.values()),
        "remaining_components_total_sum_per_dataset": sum(v["remaining_source_nodes"] for v in per_ds.values()),
        "remaining_components_global_unique": sum(1 for c in comp_items if c not in frozen_comps),
    }


def main():
    import sys
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "logs").mkdir(exist_ok=True)
    t0 = time.time()
    reuse = "--reuse" in sys.argv and (OUT / "raw_items.pkl").exists()
    if reuse:
        with open(OUT / "raw_items.pkl", "rb") as f:
            ck = pickle.load(f)
        items, extras = ck["items"], ck["extras"]
        print(f"[scan] reused {len(items)} raw items", flush=True)
    else:
        items, extras = build_raw_items()
        print(f"[scan] built {len(items)} raw items in {time.time()-t0:.1f}s", flush=True)
        gc.collect()
        with open(OUT / "raw_items.pkl", "wb") as f:
            pickle.dump({"items": items, "extras": extras}, f, protocol=4)
    frozen_rows = load_frozen()
    dups = verify_exact_duplicates(items)
    print(f"[dup] verified duplicate groups={len(dups)} in {time.time()-t0:.1f}s", flush=True)
    iso = compute_isolation(items, frozen_rows)
    # save
    out = {
        "schema": "phase15_data_inventory_20270102/1",
        "generated_at": now_ts(),
        "branch": "codex/final-decision-model",
        "base_main": "8282b59ec43fefec9cf41aef4c8c32ff495c8fb4",
        "method": {
            "isolation": "source-group components (structural group keys + verified exact byte duplicates + Columbia auth-tile graph) minus any component touching frozen formal2000 or reserve200; historical-use samples are NOT excluded",
            "hash": "CRC32+uncompressed size grouped first; SHA-256 recomputed for every multi-member CRC collision to verify exact duplicates",
            "near_dup": "see phase15_near_dup_audit.json (perceptual scan scope recorded separately)",
        },
        "dataset_meta": DATASET_META,
        "dataset_scans": extras,
        "isolation": iso,
        "n_items": len(items),
        "duplicate_groups": dups,
    }
    (OUT / "inventory_raw.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    # CSV per dataset
    rows = []
    for ds in sorted(iso["per_dataset"]):
        v = iso["per_dataset"][ds]
        ex = extras.get(ds, {})
        meta = DATASET_META.get(ds, {})
        rows.append({
            "dataset": ds, "domain": meta.get("domain", ""),
            "license_status": meta.get("license_status", ""), "license_note": meta.get("license_note", ""),
            "raw_rows": v["raw_rows"], "raw_groups": v["raw_source_nodes"],
            "raw_R": v["raw_labels_rows"].get("R", 0), "raw_G": v["raw_labels_rows"].get("G", 0),
            "raw_T": v["raw_labels_rows"].get("T", 0), "raw_E": v["raw_labels_rows"].get("E", 0),
            "raw_masks": v["row_mask_available"],
            "frozen_rows": v["frozen_rows_in_raw"], "frozen_groups": v["frozen_components_touched"],
            "remaining_rows": v["remaining_rows"], "remaining_groups": v["remaining_source_nodes"],
            "remaining_exact_unique": v["remaining_rows_exact_unique"],
            "remaining_R": v["remaining_labels"].get("R", 0), "remaining_G": v["remaining_labels"].get("G", 0),
            "remaining_T": v["remaining_labels"].get("T", 0), "remaining_E": v["remaining_labels"].get("E", 0),
            "remaining_masks": v["remaining_mask_available"],
            "raw_detail": json.dumps(ex, ensure_ascii=False, sort_keys=True),
        })
    with open(OUT / "dataset_inventory.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    (OUT / "dataset_inventory.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    # save items compact only summary; large per-item not required? Save per-dataset examples/exact dup summary
    (OUT / "exact_duplicate_groups.json").write_text(json.dumps(dups, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "datasets": len(rows), "items": len(items), "dup_groups": len(dups),
                      "elapsed_s": round(time.time()-t0, 1)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
