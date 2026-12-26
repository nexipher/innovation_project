#!/usr/bin/env python3
"""Stage 1 source providers: build unified offline candidate pools per dataset.

Every item carries provenance, truth R/G/T/E, source/base group keys, raw/mask/
reference descriptors, metadata and provisional content class (exact metadata
where available, otherwise classical automatic pre-classifier with confidence).
No model/expert inference for authentication; no raw data extraction.
"""
from __future__ import annotations

import argparse
import collections
import csv
import io
import json
import os
import random
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_14200_2 import (ROOT, DS, EXP, WORK, SEED, DATASET_YEAR, DATASET_YEAR_BASIS,
                            EDIT_METHOD_DATASET, HISTORICAL_UNSEEN_DATASETS, era_bin,
                            jload, jwrite, sha256_bytes, status_now)
from source_io_14200_2 import (get_tar_index, read_desc, read_zip_member,
                               read_nested_zip_member, get_lmdb_env)
from content_classifier_14200_2 import (classify_bytes_batch, load_meta_for_content,
                                        coco_content, editbench_content, casia_content)

POOLS = WORK / "pools"
DATASET = "GenImage"
EDITBENCH_ROOT = ROOT / "sft_data/editbench_generated_20261130"


def rng_for(name: str):
    return random.Random(SEED + sum((i + 1) * ord(ch) for i, ch in enumerate(name)))


def base_item(**kw):
    item = {
        "candidate_id": "", "dataset": "", "subsource": "", "truth_group": "",
        "label": "", "local": "", "source_id": "", "source_key": "",
        "base_group": "", "donor_group": "", "role_variant": "",
        "generator": "", "edit_method": "", "edit_detail": "",
        "era_year": 2023, "era_bin": "2022-2023",
        "era_basis": "", "content_class": "uncertain",
        "content_confidence": 0.0, "content_source": "unclassified",
        "content_flags": [], "history_unseen_dataset": False,
        "raw": None, "mask": None, "reference": None,
        "mask_kind": "none", "mask_quality": "none",
        "width": None, "height": None, "format": None,
        "meta": {}, "pre_flags": [],
    }
    item.update(kw)
    if not item["era_basis"]:
        item["era_basis"] = DATASET_YEAR_BASIS.get(item["dataset"], "")
    if not item["history_unseen_dataset"]:
        item["history_unseen_dataset"] = item["dataset"] in HISTORICAL_UNSEEN_DATASETS
    return item


def attach_auto_content(items, bytes_list):
    res = classify_bytes_batch(bytes_list, workers=20)
    if len(res) != len(items):
        raise RuntimeError(f"content result count mismatch {len(res)} != {len(items)}")
    DOC_DOMAINS = {"AIForge-Doc-v2", "DocTamper", "CORD"}
    for it, r in zip(items, res):
        # Generic photos are over-predicted as document_text by the classical
        # classifier; demote low-confidence non-domain document predictions to
        # the next non-document class and mark for review.
        if (it["dataset"] not in DOC_DOMAINS and r["content_class"] == "document_text"
                and r["content_confidence"] < 0.62):
            alt = [(c, p) for c, p in r.get("content_top3", [])
                   if c != "document_text"]
            if alt:
                r["content_class"] = alt[0][0]
                r["content_confidence"] = alt[0][1]
                r["content_flags"] = list(r.get("content_flags", [])) + ["auto_demoted_low_conf_document_prediction"]
                r["content_source"] = "auto_cv_extra_trees_v1_demoted_doc"
        r.pop("content_top3", None)
        it.update(r)
    return items


def attach_exact_content(items):
    for it in items:
        r = load_meta_for_content(it["dataset"], it["source_id"], it["meta"])
        if r:
            it.update(r)
    return items


def save_pool(name, items):
    POOLS.mkdir(parents=True, exist_ok=True)
    jwrite(POOLS / f"{name}.json", {
        "schema": "pool_14200_2/1", "dataset": name,
        "created_at": status_now(), "count": len(items), "items": items})
    print(f"[pool] {name}: {len(items)} items", flush=True)


def load_pool(name):
    p = POOLS / f"{name}.json"
    if not p.exists():
        raise FileNotFoundError(p)
    return jload(p)["items"]


# ---------------------------------------------------------------------------
# GenImage strict isolation
# ---------------------------------------------------------------------------
def build_genimage(hist):
    direct = hist["direct"].get("GenImage", set())
    train = hist["sft_train_split"].get("GenImage", set())
    fake = set()
    for g in ["ADM", "BigGAN", "Glide", "Midjourney", "SD14", "SD15", "VQDM", "Wukong"]:
        for f in os.listdir(DS / "GenImage_q95" / g):
            if f.endswith(".jpg"):
                fake.add(os.path.splitext(f)[0])
    real = {"Real/" + os.path.splitext(f)[0] for f in os.listdir(DS / "Real")
            if f.lower().endswith((".jpg", ".jpeg", ".png"))}
    allset = fake | real
    remaining = allset - (direct & allset) - (train & allset)
    items = []
    for key in sorted(remaining):
        if key.startswith("Real/"):
            stem = key[5:]
            # locate raw file
            matches = [DS / "Real" / f for f in os.listdir(DS / "Real")
                       if os.path.splitext(f)[0] == stem]
            if not matches:
                raise FileNotFoundError(f"GenImage raw real missing {stem}")
            raw_path = matches[0]
            it = base_item(
                candidate_id=f"GenImage:{key}", dataset="GenImage",
                subsource="Real", truth_group="R", label="Real",
                local="Not tampered", source_id=key, source_key=f"GenImage:{key}",
                base_group=f"GenImage:{key}", role_variant="real",
                generator="ImageNet/Real", edit_method="none", edit_detail="Real image, unedited",
                era_year=DATASET_YEAR["GenImage"], era_bin=era_bin(DATASET_YEAR["GenImage"]),
                raw={"kind": "file", "path": str(raw_path)},
                meta={"generator": "Real", "split_source": "GenImage_Test/Real"})
        else:
            g = None
            raw_path = None
            for gdir in ["ADM", "BigGAN", "Glide", "Midjourney", "SD14", "SD15", "VQDM", "Wukong"]:
                for ext in (".PNG", ".png", ".jpg"):
                    p = DS / "GenImage_Test" / gdir / f"{key}{ext}"
                    if p.exists():
                        g = gdir
                        raw_path = p
                        break
                if raw_path:
                    break
            if raw_path is None:
                raise FileNotFoundError(f"GenImage raw fake missing {key}")
            it = base_item(
                candidate_id=f"GenImage:{key}", dataset="GenImage",
                subsource=g, truth_group="G", label="Fake", local="Not tampered",
                source_id=key, source_key=f"GenImage:{key}",
                base_group=f"GenImage:{key}", role_variant="generated",
                generator=g, edit_method="full_generation",
                edit_detail=f"GenImage test generated by {g}",
                era_year=DATASET_YEAR["GenImage"], era_bin=era_bin(DATASET_YEAR["GenImage"]),
                raw={"kind": "file", "path": str(raw_path)},
                meta={"generator": g, "split_source": "GenImage_Test"})
        items.append(it)
    # classify content on 47 raw bytes
    bytes_list = [read_desc(it["raw"]) for it in items]
    attach_auto_content(items, bytes_list)
    return items


# ---------------------------------------------------------------------------
# Synthbuster / RAISE-1k
# ---------------------------------------------------------------------------
def build_synthbuster(hist):
    rng = rng_for("Synthbuster")
    fake_zip = DS / "Synthbuster/synthbuster_candidates.zip"
    real_zip = DS / "Synthbuster/real_RAISE_1k.zip"
    z = zipfile.ZipFile(fake_zip)
    fake_names = sorted(n for n in z.namelist() if n.startswith("synthbuster/")
                        and n.lower().endswith((".png", ".jpg", ".jpeg")))
    items = []
    fake_items = []
    for n in fake_names:
        parts = n.split("/")
        gen = parts[1]
        stem = Path(n).stem
        it = base_item(
            candidate_id=f"Synthbuster:{gen}:{stem}", dataset="Synthbuster/RAISE-1k",
            subsource="Synthbuster_fake", truth_group="G", label="Fake",
            local="Not tampered", source_id=stem,
            source_key=f"Synthbuster/RAISE-1k:{stem}",
            base_group=f"Synthbuster/RAISE-1k:{stem}", role_variant="generated",
            generator=gen, edit_method="full_generation",
            edit_detail=f"Synthbuster generated replica ({gen}) of RAISE base {stem}",
            era_year=DATASET_YEAR["Synthbuster"], era_bin=era_bin(DATASET_YEAR["Synthbuster"]),
            raw={"kind": "zip", "zip": str(fake_zip), "member": n},
            meta={"generator": gen, "stem": stem})
        fake_items.append(it)
    items.extend(fake_items)
    # RAISE real: classify deterministic 400 sample (need 78 formal+reserve)
    zr = zipfile.ZipFile(real_zip)
    real_names = sorted(n for n in zr.namelist() if n.lower().endswith(".png"))
    real_stems = [Path(n).stem for n in real_names]
    if len(real_stems) != 1000:
        raise RuntimeError(f"RAISE real count unexpected {len(real_stems)}")
    sample_stems = sorted(rng.sample(real_stems, min(400, len(real_stems))))
    name_by_stem = {Path(n).stem: n for n in real_names}
    real_items = []
    for stem in sample_stems:
        it = base_item(
            candidate_id=f"RAISE-1k:{stem}", dataset="Synthbuster/RAISE-1k",
            subsource="RAISE-1k_real", truth_group="R", label="Real",
            local="Not tampered", source_id=stem,
            source_key=f"Synthbuster/RAISE-1k:{stem}",
            base_group=f"Synthbuster/RAISE-1k:{stem}", role_variant="real",
            generator="RAISE camera", edit_method="none", edit_detail="RAISE-1k real photograph, unedited",
            era_year=DATASET_YEAR["RAISE"], era_bin=era_bin(DATASET_YEAR["RAISE"]),
            raw={"kind": "zip", "zip": str(real_zip), "member": name_by_stem[stem]},
            meta={"subsource": "RAISE-1k_real", "stem": stem})
        real_items.append(it)
    items.extend(real_items)
    attach_auto_content(fake_items, [read_desc(it["raw"]) for it in fake_items])
    attach_auto_content(real_items, [read_desc(it["raw"]) for it in real_items])
    return items


# ---------------------------------------------------------------------------
# Chameleon
# ---------------------------------------------------------------------------
def build_chameleon(hist):
    rng = rng_for("Chameleon")
    path = DS / "Chameleon/Chameleon.zip"
    z = zipfile.ZipFile(path)
    names = [n for n in z.namelist() if not n.endswith("/")]
    reals = sorted(n for n in names if "/0_real/" in n)
    fakes = sorted(n for n in names if "/1_fake/" in n)
    sample_r = sorted(rng.sample(reals, 1200))
    sample_g = sorted(rng.sample(fakes, 1200))
    items = []
    for role, arr in (("R", sample_r), ("G", sample_g)):
        subitems = []
        for n in arr:
            stem = Path(n).stem
            it = base_item(
                candidate_id=f"Chameleon:{stem}", dataset="Chameleon",
                subsource="real" if role == "R" else "fake",
                truth_group=role, label="Real" if role == "R" else "Fake",
                local="Not tampered", source_id=stem, source_key=f"Chameleon:{stem}",
                base_group=f"Chameleon:{stem}", role_variant="real" if role == "R" else "generated",
                generator="unknown" if role == "G" else "real",
                edit_method="none" if role == "R" else "full_generation",
                edit_detail="Chameleon real photograph" if role == "R" else "Chameleon fully generated image",
                era_year=DATASET_YEAR["Chameleon"], era_bin=era_bin(DATASET_YEAR["Chameleon"]),
                raw={"kind": "zip", "zip": str(path), "member": n},
                meta={"archive_member": n})
            subitems.append(it)
        attach_auto_content(subitems, [read_desc(it["raw"]) for it in subitems])
        items.extend(subitems)
    return items


# ---------------------------------------------------------------------------
# WildRF (test_only present)
# ---------------------------------------------------------------------------
def build_wildrf(hist):
    path = DS / "WildRF/WildRF_test_only.zip"
    z = zipfile.ZipFile(path)
    names = sorted(n for n in z.namelist() if not n.endswith("/"))
    items = []
    for chunk_start in range(0, len(names), 400):
        chunk = names[chunk_start:chunk_start + 400]
        subitems = []
        for n in chunk:
            parts = n.split("/")
            platform = parts[2] if len(parts) > 2 else "unknown"
            cls = parts[3] if len(parts) > 3 else "unknown"
            role = "R" if cls == "0_real" else "G"
            rel = "/".join(parts[1:])
            stem = os.path.splitext(rel)[0]
            it = base_item(
                candidate_id=f"WildRF:{stem}", dataset="WildRF",
                subsource=f"{platform}_{cls}", truth_group=role,
                label="Real" if role == "R" else "Fake", local="Not tampered",
                source_id=stem, source_key=f"WildRF:{stem}", base_group=f"WildRF:{stem}",
                role_variant="real" if role == "R" else "social_generated",
                generator="unknown" if role == "G" else "social_media_real",
                edit_method="none" if role == "R" else "full_generation",
                edit_detail=f"WildRF test native social image ({platform}, {cls})",
                era_year=DATASET_YEAR["WildRF"], era_bin=era_bin(DATASET_YEAR["WildRF"]),
                raw={"kind": "zip", "zip": str(path), "member": n},
                meta={"platform": platform, "archive_member": n,
                      "ext": os.path.splitext(n)[1].lower()})
            subitems.append(it)
        attach_auto_content(subitems, [read_desc(it["raw"]) for it in subitems])
        items.extend(subitems)
    return items


# ---------------------------------------------------------------------------
# AIGI-Bench
# ---------------------------------------------------------------------------
def build_aigi(hist):
    archives = sorted((DS / "AIGI-Bench").glob("aigibench_*.zip"))
    items = []
    for zp in archives:
        z = zipfile.ZipFile(zp)
        gen = zp.stem.replace("aigibench_", "")
        names = sorted(n for n in z.namelist() if not n.endswith("/")
                       and n.lower().endswith((".jpg", ".jpeg", ".png")))
        for n in names:
            parts = n.split("/")
            cls = parts[1] if len(parts) > 1 else "unknown"
            role = "R" if cls == "0_real" else "G"
            stem = Path(n).stem
            sid = f"{gen}/{stem}"
            it = base_item(
                candidate_id=f"AIGI-Bench:{sid}", dataset="AIGI-Bench",
                subsource=f"{gen}_{cls}", truth_group=role,
                label="Real" if role == "R" else "Fake", local="Not tampered",
                source_id=sid, source_key=f"AIGI-Bench:{gen}:{stem}",
                base_group=f"AIGI-Bench:{gen}:{stem}",
                role_variant="real" if role == "R" else "generated",
                generator=gen if role == "G" else "real",
                edit_method="none" if role == "R" else "full_generation",
                edit_detail=f"AIGI-Bench {gen} {'real' if role == 'R' else 'generated'}",
                era_year=DATASET_YEAR["AIGI-Bench"], era_bin=era_bin(DATASET_YEAR["AIGI-Bench"]),
                raw={"kind": "zip", "zip": str(zp), "member": n},
                meta={"generator": gen, "archive_member": n})
            items.append(it)
    attach_auto_content(items, [read_desc(it["raw"]) for it in items])
    return items


# ---------------------------------------------------------------------------
# CASIA v1.0
# ---------------------------------------------------------------------------
def build_casia(hist):
    idx = jload(WORK / "casia_index.json")
    outer = str(DS / "CASIA/CASIAv1.zip")
    gt = str(DS / "CASIA/CASIA 1.0 groundtruth.zip")
    items = []
    for e in idx["authentic"]:
        cat = e.get("category")
        content = (load_meta_for_content("CASIA", e["source_id"], {"category": cat})
                   or {"content_class": "uncertain", "content_confidence": 0.0,
                       "content_source": "unclassified", "content_flags": []})
        it = base_item(
            candidate_id=f"CASIA:{e['source_id']}", dataset="CASIA",
            subsource="authentic", truth_group="R", label="Real",
            local="Not tampered", source_id=e["source_id"],
            source_key=f"CASIA:{e['source_id']}", base_group=f"CASIA:base:{e['base']}",
            donor_group="", role_variant="authentic", generator="camera/real",
            edit_method="none", edit_detail="CASIA v1.0 authentic image",
            era_year=DATASET_YEAR["CASIA"], era_bin=era_bin(DATASET_YEAR["CASIA"]),
            raw={"kind": "nested_zip", "outer": outer, "inner_suffix": "Au.zip",
                 "member": e["member"]},
            mask=None, mask_kind="none", mask_quality="none",
            width=e["width"], height=e["height"], format=e["format"],
            meta={"category": cat, "base_key": e["base"]})
        it.update(content)
        items.append(it)
    for r in idx["tampered"]:
        if not r.get("usable"):
            continue
        op = r["operation"]
        cat1 = r["base_primary"].split("_")[0]
        content = (load_meta_for_content("CASIA", r["source_id"], {"category": cat1})
                   or {"content_class": "uncertain", "content_confidence": 0.0,
                       "content_source": "unclassified", "content_flags": []})
        edits = "copy-move" if op == "copy_move" else "splicing"
        it = base_item(
            candidate_id=f"CASIA:{r['source_id']}", dataset="CASIA",
            subsource=op, truth_group="T", label="Fake", local="Tampered",
            source_id=r["source_id"], source_key=f"CASIA:{r['source_id']}",
            base_group=f"CASIA:base:{r['base_primary']}" if r.get("base_primary") else "",
            donor_group=f"CASIA:base:{r['base_donor']}" if r.get("base_donor") else "",
            role_variant=op, generator="camera/real",
            edit_method="copy_move" if op == "copy_move" else "splicing",
            edit_detail=f"CASIA v1.0 {edits} (Modified Tp; corrected filename)",
            era_year=DATASET_YEAR["CASIA"], era_bin=era_bin(DATASET_YEAR["CASIA"]),
            raw={"kind": "nested_zip", "outer": outer,
                 "inner_suffix": "Modified Tp.zip", "member": r["member"]},
            mask={"kind": "zip", "zip": gt, "member": r["mask"]["path"]},
            reference=None, mask_kind="exact_pixel_binary",
            mask_quality="exact_pixel", width=r["width"], height=r["height"],
            format=r["format"],
            meta={"operation": op, "base_primary": r["base_primary"],
                  "base_donor": r["base_donor"], "mask_area_ratio": r["mask_area_ratio"],
                  "mask_original_sha256": r["mask"]["sha256"],
                  "mask_values": r["mask_values"],
                  "mask_original_path": r["mask"]["path"]},
            pre_flags=list(r.get("mask_flags", [])))
        it.update(content)
        items.append(it)
    return items


# ---------------------------------------------------------------------------
# Columbia
# ---------------------------------------------------------------------------
def build_columbia(hist):
    direct = hist["direct"].get("Columbia", set())
    items = []
    for role, folder in (("R", "4cam_auth"), ("T", "4cam_splc")):
        base = DS / "Columbia/raw" / folder
        files = sorted(p for p in base.iterdir()
                       if p.is_file() and p.suffix.lower() in (".tif", ".tiff", ".jpg", ".png"))
        subitems = []
        for p in files:
            stem = p.stem
            if stem in direct:
                continue
            it = base_item(
                candidate_id=f"Columbia:{stem}", dataset="Columbia",
                subsource=folder, truth_group=role,
                label="Real" if role == "R" else "Fake",
                local="Not tampered" if role == "R" else "Tampered",
                source_id=stem, source_key=f"Columbia:{stem}",
                base_group=f"Columbia:{stem}", role_variant=folder,
                generator="4-camera real", edit_method="none" if role == "R" else "splicing",
                edit_detail="Columbia authentic" if role == "R" else "Columbia 4-camera spliced",
                era_year=DATASET_YEAR["Columbia"], era_bin=era_bin(DATASET_YEAR["Columbia"]),
                raw={"kind": "file", "path": str(p)},
                meta={"camera_hint": stem.split("_")[0]})
            if role == "T":
                em = base / "edgemask"
                c1 = em / f"{stem}_edgemask.jpg"
                c2 = em / f"{stem}_edgemask_3.jpg"
                mp = c1 if c1.exists() else (c2 if c2.exists() else None)
                if mp is None:
                    it["pre_flags"].append("missing_edgemask")
                else:
                    it["mask"] = {"kind": "file", "path": str(mp)}
                    it["mask_kind"] = "weak_boundary_edgemask_rgb"
                    it["mask_quality"] = "weak_boundary"
                    it["meta"]["mask_variant"] = mp.name
            else:
                it["mask_kind"] = "none"
                it["mask_quality"] = "none"
            subitems.append(it)
        attach_auto_content(subitems, [read_desc(it["raw"]) for it in subitems])
        items.extend(subitems)
    return items


# ---------------------------------------------------------------------------
# COVERAGE
# ---------------------------------------------------------------------------
def build_coverage(hist):
    direct = {str(x) for x in hist["direct"].get("COVERAGE", set())}
    items = []
    for i in range(1, 101):
        sid = str(i)
        if sid in direct:
            continue
        auth = DS / f"COVERAGE/image/{i}.tif"
        tamp = DS / f"COVERAGE/image/{i}t.tif"
        mask = DS / f"COVERAGE/mask/{i}forged.tif"
        if not auth.exists() or not tamp.exists() or not mask.exists():
            continue
        # classify authentic once, assign same content class to pair
        tmp = base_item()
        # classify via classify function directly using bytes
        clsres = classify_bytes_batch([auth.read_bytes()], workers=1)[0]
        for role, rawp in (("R", auth), ("T", tamp)):
            it = base_item(
                candidate_id=f"COVERAGE:{sid}:{role}", dataset="COVERAGE",
                subsource="original" if role == "R" else "tampered",
                truth_group=role, label="Real" if role == "R" else "Fake",
                local="Not tampered" if role == "R" else "Tampered",
                source_id=sid, source_key=f"COVERAGE:{sid}",
                base_group=f"COVERAGE:{sid}", role_variant="original" if role == "R" else "forged",
                generator="camera/real",
                edit_method="none" if role == "R" else "copy_move",
                edit_detail="COVERAGE original" if role == "R" else "COVERAGE copy-move forged region",
                era_year=DATASET_YEAR["COVERAGE"], era_bin=era_bin(DATASET_YEAR["COVERAGE"]),
                raw={"kind": "file", "path": str(rawp)},
                mask=None if role == "R" else {"kind": "file", "path": str(mask)},
                reference={"kind": "file", "path": str(auth)} if role == "T" else None,
                mask_kind="none" if role == "R" else "exact_pixel_binary",
                mask_quality="none" if role == "R" else "exact_pixel",
                meta={"base_id": sid, "mask_variant": "forged",
                      "alt_masks": [str(DS / f"COVERAGE/mask/{i}{k}.tif")
                                    for k in ("copy", "paste")]})
            it.update(clsres)
            items.append(it)
    return items


# ---------------------------------------------------------------------------
# Korus
# ---------------------------------------------------------------------------
def build_korus(hist):
    zpath = DS / "Korus/Korus.zip"
    z = zipfile.ZipFile(zpath)
    names = [n for n in z.namelist() if not n.endswith("/")]
    # RAISE real stems for base-overlap exclusion
    zr = zipfile.ZipFile(DS / "Synthbuster/real_RAISE_1k.zip")
    raise_stems = {Path(n).stem for n in zr.namelist() if n.lower().endswith(".png")}
    by = collections.defaultdict(dict)
    for n in names:
        m = re.match(r"data-images/([^/]+)/(pristine|tampered-realistic|ground-truth)/([^/]+)\.(?:TIF|tif|png|PNG)$", n)
        if m:
            cam, kind, stem = m.groups()
            by[stem].setdefault(cam, {})[kind] = n
    stems = sorted(by)
    items = []
    for stem in stems:
        cams = by[stem]
        cam = sorted(cams)[0]
        rec = cams[cam]
        if stem in raise_stems:
            continue  # avoid Korus/RAISE shared source base
        if not all(k in rec for k in ("pristine", "tampered-realistic", "ground-truth")):
            continue
        pristine_b = z.read(rec["pristine"])
        cls = classify_bytes_batch([pristine_b], workers=1)[0]
        base = dict(
            dataset="Korus", subsource=cam, source_id=stem,
            source_key=f"Korus:{stem}", base_group=f"Korus:{stem}",
            generator=f"camera {cam}",
            era_year=DATASET_YEAR["Korus"], era_bin=era_bin(DATASET_YEAR["Korus"]),
            meta={"camera": cam, "original_stem": stem,
                  "pristine_member": rec["pristine"],
                  "tampered_member": rec["tampered-realistic"],
                  "gt_member": rec["ground-truth"]})
        it_r = base_item(
            candidate_id=f"Korus:{stem}:R", label="Real", local="Not tampered",
            truth_group="R", role_variant="pristine",
            edit_method="none", edit_detail="Korus pristine camera image",
            raw={"kind": "zip", "zip": str(zpath), "member": rec["pristine"]},
            mask=None, mask_kind="none", mask_quality="none", **base)
        it_t = base_item(
            candidate_id=f"Korus:{stem}:T", label="Fake", local="Tampered",
            truth_group="T", role_variant="tampered",
            edit_method="realistic_tampering",
            edit_detail=f"Korus realistic tampering ({cam}): splice/insert/remove",
            raw={"kind": "zip", "zip": str(zpath), "member": rec["tampered-realistic"]},
            mask={"kind": "zip", "zip": str(zpath), "member": rec["ground-truth"]},
            reference={"kind": "zip", "zip": str(zpath), "member": rec["pristine"]},
            mask_kind="exact_pixel_3level", mask_quality="exact_pixel_3level", **base)
        it_r.update({k: cls[k] for k in ("content_class", "content_confidence",
                                         "content_source", "content_flags")})
        it_t.update({k: cls[k] for k in ("content_class", "content_confidence",
                                         "content_source", "content_flags")})
        items.extend([it_r, it_t])
    return items


# ---------------------------------------------------------------------------
# IMD2020
# ---------------------------------------------------------------------------
def build_imd2020(hist):
    zpath = DS / "IMD2020/IMD2020.zip"
    z = zipfile.ZipFile(zpath)
    names = [n for n in z.namelist() if not n.endswith("/")]
    by_folder = collections.defaultdict(list)
    for n in names:
        folder = n.split("/")[0]
        by_folder[folder].append(n)
    items = []
    folders = sorted(by_folder)
    orig_bytes_list = []
    good_folders = []
    for folder in folders:
        orig = f"{folder}/{folder}_orig.jpg"
        if orig not in names:
            # maybe other extension
            cand = [n for n in by_folder[folder] if n.endswith("_orig.jpg")]
            if not cand:
                continue
            orig = cand[0]
        good_folders.append((folder, orig))
        orig_bytes_list.append(z.read(orig))
    cls_list = classify_bytes_batch(orig_bytes_list, workers=20)
    content_by_folder = {}
    for (folder, orig), cls in zip(good_folders, cls_list):
        content_by_folder[folder] = cls
        it_r = base_item(
            candidate_id=f"IMD2020:{folder}:R", dataset="IMD2020",
            subsource="original", truth_group="R", label="Real",
            local="Not tampered", source_id=folder,
            source_key=f"IMD2020:{folder}", base_group=f"IMD2020:{folder}",
            role_variant="original", generator="web real image",
            edit_method="none", edit_detail="IMD2020 original web image",
            era_year=DATASET_YEAR["IMD2020"], era_bin=era_bin(DATASET_YEAR["IMD2020"]),
            raw={"kind": "zip", "zip": str(zpath), "member": orig},
            mask=None, mask_kind="none", mask_quality="none",
            meta={"original_member": orig, "folder": folder})
        it_r.update(cls)
        items.append(it_r)
        # edits in this folder
        edits = []
        for n in sorted(by_folder[folder]):
            if n == orig or n.lower().endswith("_mask.png"):
                continue
            if not n.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue
            stem = os.path.splitext(n)[0]
            mask = f"{folder}/{os.path.basename(stem)}_mask.png"
            if mask not in names:
                # try stem + _mask with same ext replaced
                mask2 = os.path.splitext(n)[0] + "_mask.png"
                mask2 = mask2.replace(f"{folder}/{folder}/", f"{folder}/")
                if mask2 in names:
                    mask = mask2
            if mask not in names:
                continue
            edits.append((n, mask))
        for n, mask in edits:
            estem = Path(n).stem
            it_t = base_item(
                candidate_id=f"IMD2020:{folder}:{estem}", dataset="IMD2020",
                subsource="edited", truth_group="T", label="Fake",
                local="Tampered", source_id=f"{folder}/{estem}",
                source_key=f"IMD2020:{folder}", base_group=f"IMD2020:{folder}",
                role_variant=estem, generator="web tampered image",
                edit_method="web_image_tampering",
                edit_detail="IMD2020 realistic web tampering (one of multiple edits per original)",
                era_year=DATASET_YEAR["IMD2020"], era_bin=era_bin(DATASET_YEAR["IMD2020"]),
                raw={"kind": "zip", "zip": str(zpath), "member": n},
                mask={"kind": "zip", "zip": str(zpath), "member": mask},
                reference={"kind": "zip", "zip": str(zpath), "member": orig},
                mask_kind="exact_pixel_binary", mask_quality="exact_pixel",
                meta={"folder": folder, "original_member": orig, "edit_member": n,
                      "mask_member": mask})
            it_t.update(cls)
            items.append(it_t)
    return items


# ---------------------------------------------------------------------------
# CoCoGlide
# ---------------------------------------------------------------------------
def build_cocoglide(hist):
    root = DS / "CoCoGlide"
    rows = list(csv.DictReader(open(root / "pairs.csv", newline="", encoding="utf-8")))
    items = []
    for r in rows:
        sid = str(r["id"]).strip()
        cat = r["real"].split("/")[-1].rsplit("_", 1)[0]
        content = load_meta_for_content("CoCoGlide", sid, {"coco_category": cat}) or {
            "content_class": "products_food_indoor", "content_confidence": 0.3,
            "content_source": "fallback_coco_unmapped", "content_flags": ["content_auto_low_confidence"]}
        realp = root / r["real"]
        fakep = root / r["fake"]
        maskp = root / r["mask"]
        it_r = base_item(
            candidate_id=f"CoCoGlide:{sid}:R", dataset="CoCoGlide",
            subsource=cat, truth_group="R", label="Real", local="Not tampered",
            source_id=sid, source_key=f"CoCoGlide:{sid}", base_group=f"CoCoGlide:{sid}",
            role_variant="real", generator="COCO val2017 real",
            edit_method="none", edit_detail="COCO val2017 real photograph",
            era_year=DATASET_YEAR["CoCoGlide"], era_bin=era_bin(DATASET_YEAR["CoCoGlide"]),
            raw={"kind": "file", "path": str(realp)}, mask=None,
            mask_kind="none", mask_quality="none",
            meta={"coco_category": cat, "coco_id": sid, "mask_variant": "request_region"})
        it_t = base_item(
            candidate_id=f"CoCoGlide:{sid}:T", dataset="CoCoGlide",
            subsource=cat, truth_group="T", label="Fake", local="Tampered",
            source_id=sid, source_key=f"CoCoGlide:{sid}", base_group=f"CoCoGlide:{sid}",
            role_variant="glide_inpainting", generator="GLIDE",
            edit_method="glide_inpainting",
            edit_detail="GLIDE text-guided inpainting on COCO val2017 real image",
            era_year=DATASET_YEAR["CoCoGlide"], era_bin=era_bin(DATASET_YEAR["CoCoGlide"]),
            raw={"kind": "file", "path": str(fakep)},
            mask={"kind": "file", "path": str(maskp)},
            reference={"kind": "file", "path": str(realp)},
            mask_kind="exact_pixel_binary", mask_quality="exact_pixel",
            meta={"coco_category": cat, "coco_id": sid, "mask_variant": "request_region"})
        it_r.update(content)
        it_t.update(content)
        items.extend([it_r, it_t])
    return items


# ---------------------------------------------------------------------------
# OpenForensics (Val only, polygon rasterized masks)
# ---------------------------------------------------------------------------
def build_openforensics(hist):
    direct = {str(x) for x in hist["direct"].get("OpenForensics", set())}
    zpath = DS / "OpenForensics/Val.zip"
    poly_path = DS / "OpenForensics/Val_poly.json"
    z = zipfile.ZipFile(zpath)
    names = [n for n in z.namelist() if not n.endswith("/")]
    name_set = set(names)
    data = json.load(open(poly_path, encoding="utf-8"))
    cats = {c["id"]: c["name"] for c in data["categories"]}
    ann_by_img = collections.defaultdict(list)
    for a in data["annotations"]:
        ann_by_img[a["image_id"]].append(a)
    items = []
    for im in data["images"]:
        fn = im["file_name"]
        base = Path(fn).name
        stem = Path(fn).stem
        member = f"Val/{base}"
        if member not in name_set:
            continue
        if base in direct or stem in direct or f"{stem}.jpg" in direct:
            continue
        anns = ann_by_img.get(im["id"], [])
        fake = [a for a in anns if cats.get(a.get("category_id")) == "Fake"]
        real = [a for a in anns if cats.get(a.get("category_id")) == "Real"]
        if fake:
            role = "T"; label = "Fake"; local = "Tampered"
        elif real:
            role = "R"; label = "Real"; local = "Not tampered"
        else:
            continue
        area_ratio = None
        if fake:
            area_ratio = min(1.0, sum(float(a.get("area") or 0) for a in fake)
                             / max(1, im["width"] * im["height"]))
        is_t = role == "T"
        it = base_item(
            candidate_id=f"OpenForensics:{stem}:{role}", dataset="OpenForensics",
            subsource="fake_face" if is_t else "real_only",
            truth_group=role, label=label, local=local,
            source_id=stem, source_key=f"OpenForensics:{stem}",
            base_group=f"OpenForensics:{stem}", role_variant="face_manipulation" if is_t else "real_face",
            generator="real/synthetic face (OpenForensics)",
            edit_method="face_manipulation" if is_t else "none",
            edit_detail="OpenForensics face manipulation (fake face polygons)" if is_t else "OpenForensics real-only faces",
            era_year=DATASET_YEAR["OpenForensics"], era_bin=era_bin(DATASET_YEAR["OpenForensics"]),
            raw={"kind": "zip", "zip": str(zpath), "member": member},
            mask={"kind": "polygon_json", "json": str(poly_path), "image_id": im["id"],
                  "category": "Fake"} if is_t else None,
            reference=None,
            mask_kind="polygon_rasterized" if is_t else "none",
            mask_quality="polygon_rasterized" if is_t else "none",
            width=im["width"], height=im["height"], format="JPEG",
            meta={"n_fake_faces": len(fake), "n_real_faces": len(real),
                  "fake_area_ratio_approx": area_ratio,
                  "fake_bboxes": [a.get("bbox") for a in fake[:10]],
                  "json_image_id": im["id"], "file_name": fn})
        r = load_meta_for_content("OpenForensics", stem, {})
        it.update(r)
        items.append(it)
    return items


# ---------------------------------------------------------------------------
# FFHQ-FM GAN
# ---------------------------------------------------------------------------
def build_ffhq_gan(hist):
    direct = {str(x) for x in hist["direct"].get("FFHQ-FM-GAN", set())}
    zpath = DS / "FFHQ-FM/test_jpg.zip"
    z = zipfile.ZipFile(zpath)
    znames = set(z.namelist())
    rows = list(csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_v0.csv",
                                    newline="", encoding="utf-8-sig")))
    items = []
    for r in rows:
        fn = r["FILENAME"]
        m = re.match(r"(\d+)", fn)
        sid_int = str(int(m.group(1))) if m else Path(fn).stem
        if sid_int in direct:
            continue
        path = r["PATH"]
        if path not in znames:
            # path is like test_jpg/69983/... already matches zip names
            continue
        if r["IS_MANIPULATED"] == "0":
            it = base_item(
                candidate_id=f"FFHQ-FM-GAN:{sid_int}:R", dataset="FFHQ-FM-GAN",
                subsource="pristine", truth_group="R", label="Real",
                local="Not tampered", source_id=f"ffhq/{sid_int}",
                source_key=f"FFHQ:{sid_int}", base_group=f"FFHQ:{sid_int}",
                role_variant="pristine", generator="FFHQ real face",
                edit_method="none", edit_detail="FFHQ pristine face",
                era_year=DATASET_YEAR["FFHQ-FM-GAN"], era_bin=era_bin(DATASET_YEAR["FFHQ-FM-GAN"]),
                raw={"kind": "zip", "zip": str(zpath), "member": path},
                mask=None, mask_kind="none", mask_quality="none",
                meta={"ffhq_id": sid_int, "filename": fn})
        else:
            mask_name = r["EDIT_MASK"]
            folder = path.rsplit("/", 1)[0]
            mask_member = f"{folder}/{mask_name}"
            if mask_member not in znames:
                # search basename fallback
                cand = [n for n in znames if Path(n).name == mask_name]
                if not cand:
                    continue
                mask_member = cand[0]
            it = base_item(
                candidate_id=f"FFHQ-FM-GAN:{sid_int}:{r['EDIT_NAME']}", dataset="FFHQ-FM-GAN",
                subsource="gan_manipulated", truth_group="T", label="Fake",
                local="Tampered", source_id=f"ffhq/{sid_int}",
                source_key=f"FFHQ:{sid_int}", base_group=f"FFHQ:{sid_int}",
                role_variant="gan_manipulated", generator="GAN face attribute manipulation",
                edit_method="gan_face_attribute_edit", edit_detail=f"FFHQ-FM GAN edit: {r['EDIT_NAME']}",
                era_year=DATASET_YEAR["FFHQ-FM-GAN"], era_bin=era_bin(DATASET_YEAR["FFHQ-FM-GAN"]),
                raw={"kind": "zip", "zip": str(zpath), "member": path},
                mask={"kind": "zip", "zip": str(zpath), "member": mask_member},
                reference=None, mask_kind="exact_pixel_binary", mask_quality="exact_pixel",
                meta={"ffhq_id": sid_int, "filename": fn, "edit_name": r["EDIT_NAME"],
                      "edit_method": r["EDIT_METHOD"], "mask_member": mask_member})
        r2 = load_meta_for_content("FFHQ-FM-GAN", sid_int, {})
        it.update(r2)
        items.append(it)
    return items


# ---------------------------------------------------------------------------
# FFHQ-FM Diffusion (manipulated T only used in plan; include all T)
# ---------------------------------------------------------------------------
def build_ffhq_diffusion(hist):
    direct = {str(x) for x in hist["direct"].get("FFHQ-FM-Diffusion", set())}
    zpath = DS / "FFHQ-FM/test_jpg_dm.zip"
    z = zipfile.ZipFile(zpath)
    znames = set(z.namelist())
    rows = list(csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_dm_v0.csv",
                                    newline="", encoding="utf-8-sig")))
    items = []
    for r in rows:
        if r["IS_MANIPULATED"] != "1":
            continue
        ref = r["REF_FILENAME"]
        m = re.match(r"(\d+)", ref)
        sid_int = str(int(m.group(1))) if m else Path(ref).stem
        if sid_int in direct:
            continue
        fn = r["FILENAME"]
        image_member = f"test_jpg_dm/{fn}"
        mask_member = f"test_jpg_dm/{r['EDIT_MASK']}"
        if image_member not in znames or mask_member not in znames:
            continue
        it = base_item(
            candidate_id=f"FFHQ-FM-Diffusion:{sid_int}", dataset="FFHQ-FM-Diffusion",
            subsource="diffusion_manipulated", truth_group="T", label="Fake",
            local="Tampered", source_id=f"ffhq/{sid_int}",
            source_key=f"FFHQ:{sid_int}", base_group=f"FFHQ:{sid_int}",
            role_variant="diffusion_manipulated", generator="Diffusion face edit",
            edit_method="diffusion_face_edit", edit_detail="FFHQ-FM Diffusion face manipulation",
            era_year=DATASET_YEAR["FFHQ-FM-Diffusion"],
            era_bin=era_bin(DATASET_YEAR["FFHQ-FM-Diffusion"]),
            raw={"kind": "zip", "zip": str(zpath), "member": image_member},
            mask={"kind": "zip", "zip": str(zpath), "member": mask_member},
            reference=None, mask_kind="exact_pixel_binary", mask_quality="exact_pixel",
            meta={"ffhq_id": sid_int, "ref_filename": ref,
                  "filename": fn, "mask_member": mask_member})
        r2 = load_meta_for_content("FFHQ-FM-Diffusion", sid_int, {})
        it.update(r2)
        items.append(it)
    return items


# ---------------------------------------------------------------------------
# AIForge-Doc-v2
# ---------------------------------------------------------------------------
def build_aiforge(hist):
    direct = {str(x).replace("doc/", "") for x in hist["direct"].get("AIForge-Doc-v2", set())}
    zpath = DS / "AIForge/AIForge-Doc-v2.0.2.zip"
    z = zipfile.ZipFile(zpath)
    zset = set(z.namelist())
    meta_name = "AIForge-Doc-v2.0.2/metadata.jsonl"
    rows = [json.loads(line) for line in z.read(meta_name).decode("utf-8").splitlines() if line.strip()]
    items = []
    for r in rows:
        if r.get("duplicate_of_training_page"):
            continue
        image_id = str(r.get("image_id", ""))
        if image_id in direct:
            continue
        prefix = "AIForge-Doc-v2.0.2/"
        image = prefix + r["image"]
        mask = prefix + r["mask"]
        split = r["split"].capitalize() + "Set"
        auth = prefix + f"{split}/authentic/{r['new_id']}.png"
        # normalize split name: metadata split is training/testing
        if auth not in zset:
            # try TestingSet/TrainingSet based on image path
            auth = prefix + r["image"].replace("/images/", "/authentic/")
        if image not in zset or mask not in zset or auth not in zset:
            continue
        page_group = str(r.get("page_group", r.get("new_id")))
        common_meta = {
            "spec_id": r.get("spec_id"), "image_id": image_id,
            "source_dataset": r.get("source_dataset"), "doc_type": r.get("doc_type"),
            "language": r.get("language"), "field_name": r.get("field_name"),
            "split": r.get("split"), "page_group": page_group,
            "assigned_tool": r.get("assigned_tool"),
            "bbox_xyxy": r.get("bbox_xyxy"), "new_id": r.get("new_id")}
        for role, member, maskmem, refmem in (
                ("R", auth, None, None),
                ("T", image, mask, auth)):
            is_t = role == "T"
            it = base_item(
                candidate_id=f"AIForge-Doc-v2:{r.get('spec_id')}:{role}",
                dataset="AIForge-Doc-v2", subsource=r.get("split", "unknown"),
                truth_group=role, label="Fake" if is_t else "Real",
                local="Tampered" if is_t else "Not tampered",
                source_id=image_id, source_key=f"AIForge:page_group:{page_group}",
                base_group=f"AIForge:page_group:{page_group}",
                role_variant="forged" if is_t else "authentic",
                generator="openai-gpt-image-2" if is_t else "source_document",
                edit_method="gpt_image_document_edit" if is_t else "none",
                edit_detail=("AIForge GPT-Image-2 document field edit" if is_t
                             else "AIForge authentic document page"),
                era_year=DATASET_YEAR["AIForge-Doc-v2"],
                era_bin=era_bin(DATASET_YEAR["AIForge-Doc-v2"]),
                raw={"kind": "zip", "zip": str(zpath), "member": member},
                mask={"kind": "zip", "zip": str(zpath), "member": maskmem} if is_t else None,
                reference={"kind": "zip", "zip": str(zpath), "member": refmem} if is_t else None,
                mask_kind="exact_pixel_binary" if is_t else "none",
                mask_quality="exact_pixel" if is_t else "none",
                meta=dict(common_meta))
            r2 = load_meta_for_content("AIForge-Doc-v2", image_id, {})
            it.update(r2)
            items.append(it)
    return items


# ---------------------------------------------------------------------------
# DocTamper (LMDB)
# ---------------------------------------------------------------------------
def build_doctamper(hist):
    direct = set(hist["direct"].get("DocTamper", set()))
    specs = [("FCD", 2000, 160), ("SCD", 18000, 260), ("Testing", 30000, 260)]
    rng = rng_for("DocTamper")
    items = []
    for split, n, sample_n in specs:
        path = DS / f"DocTamper/{split}"
        env = get_lmdb_env(str(path))
        with env.begin() as txn:
            keys = [k.decode() for k, _ in txn.cursor()]
        img_keys = sorted(k for k in keys if k.startswith("image-"))
        if len(img_keys) != n:
            pass
        # deterministic spread sample indices
        idxs = sorted(rng.sample(range(len(img_keys)), min(sample_n, len(img_keys))))
        cands = []
        for idx in idxs:
            sid = f"{split}_{idx:09d}"
            if sid in direct:
                continue
            k = img_keys[idx]
            label_key = k.replace("image-", "label-", 1)
            mask_bytes = read_desc({"kind": "lmdb", "path": str(path), "key": label_key})
            import numpy as _np
            with Image.open(io.BytesIO(mask_bytes)) as mm:
                arr = _np.asarray(mm.convert("L"))
                fg = arr > 0
                area = float(fg.mean())
                vals = sorted(int(x) for x in _np.unique(arr))
                h, w = arr.shape
                if not fg.any():
                    continue
            it = base_item(
                candidate_id=f"DocTamper:{sid}", dataset="DocTamper",
                subsource=split, truth_group="T", label="Fake", local="Tampered",
                source_id=sid, source_key=f"DocTamper:{sid}", base_group=f"DocTamper:{sid}",
                role_variant="document_tamper", generator="unknown_document_tamper",
                edit_method="document_text_tampering",
                edit_detail=f"DocTamper {split} text tamper",
                era_year=DATASET_YEAR["DocTamper"], era_bin=era_bin(DATASET_YEAR["DocTamper"]),
                raw={"kind": "lmdb", "path": str(path), "key": k},
                mask={"kind": "lmdb", "path": str(path), "key": label_key},
                reference=None, mask_kind="exact_pixel_binary", mask_quality="exact_pixel",
                width=w, height=h, format="JPEG",
                meta={"split": split, "index": idx,
                      "mask_area_ratio": round(area, 6),
                      "mask_values": vals, "image_key": k, "label_key": label_key,
                      "mask_foreground_rule": "nonzero"})
            r2 = load_meta_for_content("DocTamper", sid, {})
            it.update(r2)
            cands.append(it)
        items.extend(cands)
    return items


# ---------------------------------------------------------------------------
# FakeFlickr
# ---------------------------------------------------------------------------
def build_fakeflickr(hist):
    direct = {str(x) for x in hist["direct"].get("FakeFlickr", set())}
    root = DS / "FakeFlickr"
    csvp = root / "pairs_real_rescaled-flux_1_dev-sd_3_5_large_flux_fill-sdxl_inpaint.csv"
    raw_rows = list(csv.DictReader(open(csvp, newline="", encoding="utf-8")))
    rows = []
    for r in raw_rows:
        rr = {k.lstrip("\ufeff"): v for k, v in r.items()}
        rr["source_id"] = str(rr["source_id"])
        rows.append(rr)
    by_group = collections.defaultdict(list)
    for r in rows:
        by_group[r["source_id"]].append(r)
    # tar index
    tar_index = {}
    for tar_rel in sorted({r[k] for r in rows for k in ("original_tar", "base_tar", "edit_tar", "mask_tar") if r.get(k)}):
        idx = get_tar_index(str(DS / "FakeFlickr" / tar_rel))
        tar_index[tar_rel] = idx
    def td(tar_rel, member):
        idx = tar_index[tar_rel]
        if member not in idx:
            base_cands = [k for k in idx if Path(k).name == Path(member).name]
            if len(base_cands) != 1:
                raise KeyError(f"tar member missing {tar_rel}:{member} (cands={base_cands[:3]})")
            member = base_cands[0]
        d = dict(idx[member])
        d["kind"] = "tar"
        return d
    groups = sorted(g for g in by_group if g not in direct)
    # pick first row per group for original path
    items = []
    # classify all group real original bytes in chunks
    group_real_bytes = []
    for g in groups:
        r0 = by_group[g][0]
        group_real_bytes.append(read_desc(td(r0["original_tar"], r0["original_member"])))
    content_chunks = []
    for cs in range(0, len(groups), 300):
        chunk = group_real_bytes[cs:cs + 300]
        content_chunks.extend(classify_bytes_batch(chunk, workers=20))
    content_by_group = dict(zip(groups, content_chunks))
    for g in groups:
        grows = by_group[g]
        r0 = grows[0]
        orig_desc = td(r0["original_tar"], r0["original_member"])
        cls = content_by_group[g]
        # index row combos
        by_be = {(r["base"], r["editor"]): r for r in grows}
        base_row = {}
        for r in grows:
            base_row.setdefault(r["base"], r)
        it = base_item(
            candidate_id=f"FakeFlickr:{g}:R:original", dataset="FakeFlickr",
            subsource="real", truth_group="R", label="Real", local="Not tampered",
            source_id=g, source_key=f"FakeFlickr:{g}", base_group=f"FakeFlickr:{g}",
            role_variant="real_original", generator="Flickr real",
            edit_method="none", edit_detail="FakeFlickr original real Flickr image",
            era_year=DATASET_YEAR["FakeFlickr"], era_bin=era_bin(DATASET_YEAR["FakeFlickr"]),
            raw=orig_desc, mask=None, mask_kind="none", mask_quality="none",
            width=int(r0.get("width") or 0) or None, height=int(r0.get("height") or 0) or None,
            meta={"source_id": g, "base": "real", "editor": "none"})
        it.update(cls)
        items.append(it)
        for base in ("flux_1_dev", "sd_3_5_large"):
            br = base_row.get(base)
            if not br:
                continue
            bdesc = td(br["base_tar"], br["base_member"])
            it = base_item(
                candidate_id=f"FakeFlickr:{g}:G:{base}", dataset="FakeFlickr",
                subsource=f"generated_{base}", truth_group="G", label="Fake",
                local="Not tampered", source_id=g, source_key=f"FakeFlickr:{g}",
                base_group=f"FakeFlickr:{g}", role_variant=f"generated_base_{base}",
                generator=base, edit_method="none",
                edit_detail=f"FakeFlickr fully generated base ({base})",
                era_year=DATASET_YEAR["FakeFlickr"], era_bin=era_bin(DATASET_YEAR["FakeFlickr"]),
                raw=bdesc, mask=None, mask_kind="none", mask_quality="none",
                width=int(br.get("width") or 0) or None, height=int(br.get("height") or 0) or None,
                meta={"source_id": g, "base": base, "editor": "none"})
            it.update(cls)
            items.append(it)
        for editor in ("flux_fill", "sdxl_inpaint"):
            tr = by_be.get(("real_rescaled", editor))
            if tr:
                it = base_item(
                    candidate_id=f"FakeFlickr:{g}:T:{editor}", dataset="FakeFlickr",
                    subsource=f"real_edit_{editor}", truth_group="T", label="Fake",
                    local="Tampered", source_id=g, source_key=f"FakeFlickr:{g}",
                    base_group=f"FakeFlickr:{g}", role_variant=f"real_rescaled_{editor}",
                    generator="real_photo_base", edit_method=editor,
                    edit_detail=f"FakeFlickr {editor} edit on real_rescaled base",
                    era_year=DATASET_YEAR["FakeFlickr"], era_bin=era_bin(DATASET_YEAR["FakeFlickr"]),
                    raw=td(tr["edit_tar"], tr["edit_member"]),
                    mask=td(tr["mask_tar"], tr["mask_member"]),
                    reference=orig_desc,
                    mask_kind="exact_pixel_request_region", mask_quality="request_region",
                    width=int(tr.get("width") or 0) or None, height=int(tr.get("height") or 0) or None,
                    meta={"source_id": g, "base": "real_rescaled", "editor": editor})
                it.update(cls)
                items.append(it)
        for base in ("flux_1_dev", "sd_3_5_large"):
            br = base_row.get(base)
            if not br:
                continue
            bdesc = td(br["base_tar"], br["base_member"])
            for editor in ("flux_fill", "sdxl_inpaint"):
                er = by_be.get((base, editor))
                if not er:
                    continue
                it = base_item(
                    candidate_id=f"FakeFlickr:{g}:E:{base}:{editor}", dataset="FakeFlickr",
                    subsource=f"gen_base_{base}_{editor}", truth_group="E", label="Fake",
                    local="Tampered", source_id=g, source_key=f"FakeFlickr:{g}",
                    base_group=f"FakeFlickr:{g}", role_variant=f"{base}_{editor}",
                    generator=base, edit_method=f"{base}+{editor}",
                    edit_detail=f"FakeFlickr secondary edit {editor} on generated base {base}",
                    era_year=DATASET_YEAR["FakeFlickr"], era_bin=era_bin(DATASET_YEAR["FakeFlickr"]),
                    raw=td(er["edit_tar"], er["edit_member"]),
                    mask=td(er["mask_tar"], er["mask_member"]),
                    reference=bdesc,
                    mask_kind="exact_pixel_request_region", mask_quality="request_region",
                    width=int(er.get("width") or 0) or None, height=int(er.get("height") or 0) or None,
                    meta={"source_id": g, "base": base, "editor": editor,
                          "generator_base": base})
                it.update(cls)
                items.append(it)
    return items


# ---------------------------------------------------------------------------
# EditBench generated subset
# ---------------------------------------------------------------------------
def build_editbench(hist):
    direct = set(hist["direct"].get("EditBench", set()))
    rows = list(csv.DictReader(open(EDITBENCH_ROOT / "sources.csv",
                                    newline="", encoding="utf-8")))
    ann = {x["index"]: x for x in csv.DictReader(
        open(EDITBENCH_ROOT / "annotations_generated.csv",
             newline="", encoding="utf-8"))}
    items = []
    for r in rows:
        sid = r["sample_id"]
        if sid in direct:
            continue
        a = ann.get(str(r["annotation_index"]), {})
        raw_edit = ROOT / r["raw_edited_path"]
        raw_mask = ROOT / r["raw_mask_path"]
        raw_ref = ROOT / r["raw_reference_path"]
        if not (raw_edit.exists() and raw_mask.exists() and raw_ref.exists()):
            continue
        meta = {"prompt_full": a.get("prompt_full", ""), "obj_1": a.get("obj_1", ""),
                "object_type": r.get("object_type", ""),
                "scene_type": r.get("scene_type", ""),
                "attribute": r.get("attribute", ""), "split": r.get("split", ""),
                "mask_fraction": r.get("mask_fraction"),
                "pairing_status": r.get("pairing_status")}
        it = base_item(
            candidate_id=f"EditBench:{sid}", dataset="EditBench",
            subsource=r.get("object_type", "generated"),
            truth_group="E", label="Fake", local="Tampered",
            source_id=sid, source_key=f"EditBench:{sid}", base_group=f"EditBench:{sid}",
            role_variant="generated_edit", generator="Imagen Editor (Google)",
            edit_method="imagen_editor_inpaint",
            edit_detail=f"EditBench generated base edited by Imagen Editor ({r.get('object_type','')})",
            era_year=DATASET_YEAR["EditBench"], era_bin=era_bin(DATASET_YEAR["EditBench"]),
            raw={"kind": "file", "path": str(raw_edit)},
            mask={"kind": "file", "path": str(raw_mask)},
            reference={"kind": "file", "path": str(raw_ref)},
            mask_kind="exact_pixel_request_region", mask_quality="request_region",
            meta=meta)
        r2 = load_meta_for_content("EditBench", sid, meta)
        it.update(r2)
        items.append(it)
    return items


# ---------------------------------------------------------------------------
# AutoSplice strict audit (no pool used under full SFT candidate exclusion)
# ---------------------------------------------------------------------------
def build_autosplice_audit(hist):
    direct = hist["direct"].get("AutoSplice", set())
    allcand = hist["sft_all_candidate"].get("AutoSplice", set())
    train = hist["sft_train_split"].get("AutoSplice", set())
    # all base ids across raw dirs
    bases = set()
    for d in ("Authentic", "Forged_JPEG100", "Forged_JPEG90", "Forged_JPEG75"):
        p = DS / "AutoSplice" / d
        if p.exists():
            for f in p.iterdir():
                if f.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    bases.add(f.stem.split("_")[0] if "_" in f.stem else f.stem)
    # collect numeric base ids from files: authentic 39406.jpg; forged like 39406_1.jpg?
    bases = set()
    for p in (DS / "AutoSplice/Authentic").iterdir():
        if p.is_file():
            bases.add(Path(p).stem)
    forged_bases = set()
    for d in ("Forged_JPEG100", "Forged_JPEG90", "Forged_JPEG75"):
        for p in (DS / "AutoSplice" / d).iterdir():
            if p.is_file():
                m = re.match(r"(\d+)", p.stem)
                if m:
                    forged_bases.add(m.group(1))
    allb = bases | forged_bases
    strict_used = (direct | allcand) & allb
    remain = allb - strict_used
    train_only_remain = allb - ((direct | train) & allb)
    return {
        "schema": "autosplice_strict_audit/1",
        "base_count": len(allb), "forged_base_count": len(forged_bases),
        "direct_n": len(direct & allb), "sft_all_candidate_n": len(allcand & allb),
        "sft_train_n": len(train & allb),
        "strict_used_union_n": len(strict_used),
        "strict_remaining_bases": sorted(remain),
        "strict_remaining_n": len(remain),
        "after_direct_plus_train_remaining_n": len(train_only_remain),
        "after_direct_plus_train_forged_n": len(train_only_remain & forged_bases),
        "decision": "Exclude entire AutoSplice source from formal/reserve under '所有已知SFT训练、验证、候选' strict interpretation; substitute R20+T30 in M3 with FakeFlickr unseen source groups (recorded in selection).",
    }


PROVIDERS = {
    "GenImage": build_genimage,
    "Synthbuster": build_synthbuster,
    "Chameleon": build_chameleon,
    "WildRF": build_wildrf,
    "AIGI-Bench": build_aigi,
    "CASIA": build_casia,
    "Columbia": build_columbia,
    "COVERAGE": build_coverage,
    "Korus": build_korus,
    "IMD2020": build_imd2020,
    "CoCoGlide": build_cocoglide,
    "OpenForensics": build_openforensics,
    "FFHQ-FM-GAN": build_ffhq_gan,
    "FFHQ-FM-Diffusion": build_ffhq_diffusion,
    "AIForge-Doc-v2": build_aiforge,
    "DocTamper": build_doctamper,
    "FakeFlickr": build_fakeflickr,
    "EditBench": build_editbench,
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", nargs="*", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--skip-history", action="store_true")
    args = ap.parse_args()
    names = args.datasets or list(PROVIDERS.keys())
    hist_path = WORK / "history_usage.json"
    if args.skip_history and hist_path.exists():
        raw = jload(hist_path)
        hist = {k: ({kk: set(vv) for kk, vv in v.items()} if isinstance(v, dict) and k in ("direct", "sft_train_split", "sft_val_split", "sft_all_candidate") else v)
                for k, v in raw.items()}
    else:
        from common_14200_2 import load_history_usage
        hist = load_history_usage()
        ser = {}
        for k, v in hist.items():
            if isinstance(v, dict) and k == "genimage_old_split":
                ser[k] = {kk: sorted(vv) for kk, vv in v.items()}
            elif isinstance(v, dict):
                ser[k] = {kk: sorted(vv) for kk, vv in v.items()} if v and all(isinstance(x, set) for x in v.values()) else v
            elif isinstance(v, set):
                ser[k] = sorted(v)
            else:
                ser[k] = v
        jwrite(hist_path, ser)
        print("history usage scanned and cached", flush=True)
    for name in names:
        if name == "AutoSplice":
            aud = build_autosplice_audit(hist)
            jwrite(EXP / "analysis/autosplice_strict_audit.json", aud)
            print("[audit] AutoSplice", {k: aud[k] for k in ("base_count", "strict_used_union_n", "strict_remaining_n", "after_direct_plus_train_remaining_n")}, flush=True)
            continue
        out = POOLS / f"{name}.json"
        if out.exists() and not args.force:
            print(f"[skip] {name} exists", flush=True)
            continue
        print(f"[build] {name}...", flush=True)
        fn = PROVIDERS[name]
        items = fn(hist)
        save_pool(name, items)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
