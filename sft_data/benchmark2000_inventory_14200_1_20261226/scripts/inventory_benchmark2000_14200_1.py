#!/usr/bin/env python3
"""§14.200.1 offline cloud dataset inventory and 2000-image feasibility scan.

Read-only on raw datasets / historical artifacts.  Never runs models/experts,
never downloads data, never extracts archives or rewrites source images.
Writes CSV/JSON artifacts under the EXP directory only.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
DS = ROOT / "dataset"
EXP = ROOT / "sft_data/benchmark2000_inventory_14200_1_20261226"
NOW = datetime.now().astimezone().isoformat(timespec="seconds")


def J(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(name, obj):
    p = EXP / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def du_mb(path):
    p = Path(path)
    if not p.exists():
        return 0.0
    try:
        return float(subprocess.check_output(["du", "-sm", str(p)], text=True)
                     .split()[0])
    except Exception:
        return 0.0


def walk_files(root, exts=None):
    out = []
    for dp, _, fs in os.walk(root):
        for f in fs:
            if exts and os.path.splitext(f)[1].lower() not in exts:
                continue
            out.append(os.path.join(dp, f))
    return out


def zip_files(path, exts=None):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
    if exts:
        names = [n for n in names if os.path.splitext(n)[1].lower() in exts]
    return names


def norm_key(ds, sid):
    ds = str(ds or "")
    sid = str(sid or "")
    if ds in ("AutoSplice", "AutoSplice_q95"):
        m = re.search(r"(\d+)", sid)
        return ("AutoSplice", m.group(1) if m else None)
    if ds in ("GenImage", "GenImage_q95"):
        if sid.startswith("Real/"):
            return ("GenImage", "Real/" + sid[5:])
        base = os.path.splitext(sid.split("/")[-1])[0]
        if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f-]{27,}", base):
            return ("GenImage", "Real/" + base)
        return ("GenImage", base)
    if ds == "EditBench":
        return ("EditBench", sid)
    if ds == "MNW":
        return ("MNW", os.path.splitext(sid.split("/")[-1])[0])
    if ds == "Columbia":
        return ("Columbia", os.path.splitext(sid.split("/")[-1])[0])
    if ds == "COVERAGE":
        return ("COVERAGE", re.sub(r"\D", "", sid.split("/")[-1]))
    if ds == "FakeFlickr":
        return ("FakeFlickr", sid.split("/")[-1])
    if ds in ("FFHQ-FM-GAN", "FFHQ-FM-Diffusion"):
        s = sid.replace("ffhq/", "").split("/")[-1]
        if s.isdigit():
            s = str(int(s))
        return (ds, s)
    if ds == "AIForge-Doc-v2":
        return ("AIForge-Doc-v2", sid[4:] if sid.startswith("doc/") else sid)
    if ds == "OpenForensics":
        return ("OpenForensics", sid[4:] if sid.startswith("Val/") else sid)
    if ds == "DocTamper":
        return ("DocTamper", sid)
    if ds == "CORD":
        return ("CORD", sid)
    if ds in ("Synthbuster", "Chameleon", "WildRF", "AIGI-Bench", "Korus",
              "IMD2020", "CoCoGlide", "Casia", "DSO-1", "NIST16"):
        return (ds, sid)
    return None


PATH_PATS = [
    (re.compile(r"GenImage_q95/([^/]+)/(.+)\.jpg$"),
     lambda m: ("GenImage", os.path.splitext(os.path.basename(m.group(0)))[0])),
    (re.compile(r"GenImage_Test/([^/]+)/(.+)\.(?:PNG|png|jpg)$"),
     lambda m: ("GenImage", os.path.splitext(m.group(2))[0])),
    (re.compile(r"dataset/Real(?:/_q95)?/([0-9a-f-]+)\.jpg$"),
     lambda m: ("GenImage", "Real/" + m.group(1))),
    (re.compile(r"AutoSplice(?:_q95)?/(?:Authentic|Forged_JPEG100|Forged_JPEG90|Forged_JPEG75)/(\d+)"),
     lambda m: ("AutoSplice", m.group(1))),
    (re.compile(r"AutoSplice/Mask/(\d+)_mask"),
     lambda m: ("AutoSplice", m.group(1))),
    (re.compile(r"Columbia/raw/4cam_(?:auth|splc)/([^/]+)\.tif"),
     lambda m: ("Columbia", m.group(1))),
    (re.compile(r"COVERAGE/image/(\d+)t?\.tif"),
     lambda m: ("COVERAGE", m.group(1))),
    (re.compile(r"mnw_div2k/(?:Fake/[^/]+|Real/DIV2K_valid_HR)/([^/]+)\.(?:jpg|png)"),
     lambda m: ("MNW", m.group(1))),
]


def add_path(path, out):
    if not isinstance(path, str):
        return
    p = path.replace("/root/autodl-tmp/innovation_project/", "")
    for pat, fn in PATH_PATS:
        m = pat.search(p)
        if m:
            ds, sid = fn(m)
            if sid:
                out[ds].add(sid)
            return


def scan_manifest(o, out):
    if isinstance(o, dict):
        ds = o.get("dataset") or o.get("raw_dataset")
        sid = o.get("source_id")
        if ds and sid is not None:
            r = norm_key(ds, sid)
            if r and r[1]:
                out[r[0]].add(r[1])
        for k, v in o.items():
            if isinstance(v, str) and k in (
                    "path", "image_path", "source_path", "original_path",
                    "image", "file", "source_file", "q95_path",
                    "raw_reference_path", "raw_edited_path",
                    "jpeg_reference_path", "jpeg_edited_path"):
                add_path(v, out)
            elif isinstance(v, (dict, list)):
                scan_manifest(v, out)
    elif isinstance(o, list):
        for x in o:
            scan_manifest(x, out)


# ---------------------------------------------------------------------------
# Historical overlap scan
# ---------------------------------------------------------------------------
def compute_history_usage():
    direct = collections.defaultdict(set)
    # 1) explicit historical evaluation manifests
    eval_files = [
        ROOT / "sft_data/full_regression_14199_3_20261225/manifests/orig60/samples_60.json",
        ROOT / "sft_data/five_dataset_200_20261208/samples_200.json",
        ROOT / "sft_data/pilot50_cross_domain_14171_20261222/manifests/truth_50.json",
        ROOT / "sft_data/eval30_standardized_14173_20261222/manifests/truth_30.json",
        DS / "eval260_standardized/offline/truth.json",
    ]
    eval_sets = collections.defaultdict(set)
    for p in eval_files:
        if not p.exists():
            continue
        d = J(p)
        arr = d if isinstance(d, list) else d.get("samples", [])
        scan_manifest(arr, eval_sets)
    for k, v in eval_sets.items():
        direct[k] |= v
    # 2) sft_data manifest / truth / samples / inputs / plan / validation manifests
    pat = re.compile(
        r"(manifest|truth|samples|inputs|plan|validation_manifest).*\.json$",
        re.I)
    manifest_sets = collections.defaultdict(set)
    n_files = 0
    for dp, ds, fs in os.walk(ROOT / "sft_data"):
        if any(x in dp for x in (
                "/analysis", "/records", "/traces", "/review", "/previews",
                "/eval260_version_selection_14199_7",
                "/eval260_version_selection_14199_8_20261226",
                "/final_base_freeze_14199_10_20261226",
                "/benchmark2000_inventory_14200_1_20261226")):
            continue
        for f in fs:
            if not pat.search(f):
                continue
            p = Path(dp) / f
            if "genimage_usage_history" in f:
                continue
            try:
                if p.stat().st_size > 12 * 1024 * 1024:
                    continue
                d = J(p)
            except Exception:
                continue
            n_files += 1
            scan_manifest(d, manifest_sets)
    for k, v in manifest_sets.items():
        direct[k] |= v
    # 3) MNW eval_plan 100-source dev/external baseline
    mp = J(DS / "mnw_div2k/eval_plan.json", {}) or {}
    mnw_plan = set()
    for g, arr in (mp.get("groups") or {}).items():
        for s in arr or []:
            if s.get("path"):
                mnw_plan.add(os.path.splitext(os.path.basename(s["path"]))[0])
    direct["MNW"] |= mnw_plan
    # 4) GenImage official historical usage audit
    audit = J(ROOT / "sft_data/g8_audit/genimage_usage_history_20261102.json", {}) or {}
    gn_used = set()
    gn_old_train = set()
    gn_old_val = set()
    gn_old_test = set()
    gn_holdout = set()
    for r in audit.get("sources", []):
        sid = r["source_id"]
        if sid.startswith("Real/"):
            key = "Real/" + sid[5:]
        else:
            key = os.path.splitext(sid.split("/")[-1])[0]
        if not r.get("no_known_use"):
            gn_used.add(key)
        if r.get("old_split") == "train":
            gn_old_train.add(key)
        elif r.get("old_split") == "val":
            gn_old_val.add(key)
        elif r.get("old_split") == "test":
            gn_old_test.add(key)
        elif r.get("old_split") == "holdout":
            gn_holdout.add(key)
    direct["GenImage"] |= gn_used
    # 5) SFT split partitions (reserved, separate from direct manifest use)
    sft_train = collections.defaultdict(set)
    sft_val = collections.defaultdict(set)
    sft_all_candidate = collections.defaultdict(set)
    sv = J(ROOT / "sft_data/split_v2.json", {}).get("sources", {})
    for k, v in sv.items():
        if k.startswith("Real/"):
            key = k
        else:
            base = os.path.splitext(k.split("/")[-1])[0]
            key = "Real/" + base if re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f-]{27,}", base) else base
        sft_all_candidate["GenImage"].add(key)
        if v.get("split") == "train":
            sft_train["GenImage"].add(key)
        else:
            sft_val["GenImage"].add(key)
    sc = J(ROOT / "sft_data/sft_candidates_20261127/split.json", {}) or {}
    for b, v in (sc.get("autosplice", {}).get("bases") or {}).items():
        sft_all_candidate["AutoSplice"].add(str(b))
        if v.get("split") == "train":
            sft_train["AutoSplice"].add(str(b))
        else:
            sft_val["AutoSplice"].add(str(b))
    for s, v in (sc.get("genimage", {}).get("sources") or {}).items():
        base = os.path.splitext(s.split("/")[-1])[0]
        key = "Real/" + base if re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f-]{27,}", base) else base
        sft_all_candidate["GenImage"].add(key)
        if v.get("split") == "train":
            sft_train["GenImage"].add(key)
        else:
            sft_val["GenImage"].add(key)
    return {
        "direct": {k: set(v) for k, v in direct.items()},
        "eval_explicit": {k: set(v) for k, v in eval_sets.items()},
        "manifest_scan": {k: set(v) for k, v in manifest_sets.items()},
        "manifest_files_scanned": n_files,
        "mnw_eval_plan": mnw_plan,
        "genimage_audit_known_use": gn_used,
        "genimage_old_split": {
            "train": gn_old_train, "val": gn_old_val,
            "test": gn_old_test, "holdout": gn_holdout},
        "sft_train_split": sft_train,
        "sft_val_split": sft_val,
        "sft_all_candidate": sft_all_candidate,
    }


# ---------------------------------------------------------------------------
# Inventory construction (actual filesystem / archive metadata)
# ---------------------------------------------------------------------------
def build_inventory(hist):
    rows = []
    details = {}

    def add(**kw):
        base = {
            "dataset_id": "", "dataset_name": "", "version_subset": "",
            "storage_path": "", "disk_size_mb": 0.0, "status": "",
            "container_format": "", "archive_or_files": "",
            "image_files": 0, "unique_source_groups": 0, "real_R": 0,
            "fake_G": 0, "tamper_T": 0, "edit_E": 0, "paired_cases": 0,
            "mask_count": 0, "mask_type": "none",
            "edit_methods_generators": "", "content_summary": "",
            "resolution_formats": "", "splits": "", "release_year": "",
            "truth_basis": "", "history_direct_overlap": 0,
            "sft_train_partition": 0, "isolated_remaining": 0,
            "isolation_note": "", "recommended_use": "",
            "probe_applicability": "", "trufor_pim_applicability": "",
            "notes": "", "history_sets": [], "isolated_breakdown": {},
        }
        base.update(kw)
        rows.append(base)
        return base

    # 1 GenImage
    gf = {}
    for g in ["ADM", "BigGAN", "Glide", "Midjourney", "SD14", "SD15", "VQDM", "Wukong"]:
        gf[g] = len([f for f in os.listdir(DS / "GenImage_q95" / g) if f.endswith(".jpg")])
    gr = len([f for f in os.listdir(DS / "Real") if f.endswith(".jpg")])
    gen_fake_set = set()
    for g in gf:
        for f in os.listdir(DS / "GenImage_q95" / g):
            if f.endswith(".jpg"):
                gen_fake_set.add(os.path.splitext(f)[0])
    gen_real_set = {"Real/" + os.path.splitext(f)[0]
                    for f in os.listdir(DS / "Real") if f.endswith(".jpg")}
    gen_all = gen_fake_set | gen_real_set
    direct = hist["direct"].get("GenImage", set()) & gen_all
    tr = hist["sft_train_split"].get("GenImage", set()) & gen_all
    val = hist["sft_val_split"].get("GenImage", set()) & gen_all
    rem_train_direct = gen_all - direct - tr
    rem_full_split = gen_all - direct - tr - val - (hist["genimage_old_split"]["holdout"] & gen_all)
    add(
        dataset_id="GenImage", dataset_name="GenImage (test + shared Real / ImageNet-derived real pool)",
        version_subset="GenImage_Test 8 generators + Real_1000 + q95 derivatives",
        storage_path="dataset/GenImage_Test; dataset/GenImage_q95; dataset/Real; dataset/Real_q95",
        disk_size_mb=du_mb(DS / "GenImage_Test") + du_mb(DS / "GenImage_q95") + du_mb(DS / "Real") + du_mb(DS / "Real_q95"),
        status="extracted_ready+derived_q95", container_format="PNG originals / JPEG-q95 derived",
        archive_or_files="8000 PNG fake + 1000 JPG Real; q95: 7999 unique fake + 1000 Real",
        image_files=8000 + 1000, unique_source_groups=len(gen_all),
        real_R=gr, fake_G=8000, tamper_T=0, edit_E=0, paired_cases=0, mask_count=0,
        mask_type="none",
        edit_methods_generators="8 generators: ADM, BigGAN, Glide, Midjourney, SD14, SD15, VQDM, Wukong (1000 each); 1 duplicate source excluded from splits",
        content_summary="ImageNet-like natural/animal/object scenes (no content labels; estimate)",
        resolution_formats="PNG fake 128-1024 px native; Real 500px JPG; q95 JPEG derivative",
        splits="q95 split_manifest: dev 6299 / val 1350 / test 1350 (test sealed); old SFT split_v2 train 8332 / val 284 / test 286 / holdout 98",
        release_year="2023",
        truth_basis="directory generator vs Real; source hash manifest",
        history_direct_overlap=len(direct), sft_train_partition=len(tr),
        isolated_remaining=len(rem_train_direct),
        isolation_note=f"direct known-use {len(direct)} (audit known_use 976 + explicit eval/plans), SFT train split {len(tr)}, val/test/holdout partitions; remaining after direct+train={len(rem_train_direct)} (fake/real breakdown see isolation_summary); full old-partition exclusion leaves {len(rem_full_split)}",
        recommended_use="Whole-generation standard 40R+40G; prefer remaining old_split test no_known_use (256:136 fake/120 real); do not reuse historical eval/manifests",
        probe_applicability="core whole-image benchmark; has public PROBE/AIGI-Detector results",
        trufor_pim_applicability="not applicable as local ground truth (no masks); used as R/G negative faces",
        notes="Real pool shared by all 8 generator groups; Real_q95 and GenImage_Test were also copied in some worktrees (count once).",
        isolated_breakdown={
            "direct_known_use": len(direct),
            "sft_train_excluded": len(tr),
            "remaining_after_direct_plus_train": len(rem_train_direct),
            "remaining_fake": len(rem_train_direct & gen_fake_set),
            "remaining_real": len(rem_train_direct & gen_real_set),
            "remaining_after_full_old_partition": len(rem_full_split),
        })
    details["GenImage"] = {
        "by_generator_q95": gf, "real": gr,
        "audit_no_known_use": 8024, "audit_known_use": len(hist["genimage_audit_known_use"]),
        "old_split": {k: len(v) for k, v in hist["genimage_old_split"].items()},
        "duplicate_exclusions": J(DS / "GenImage_q95/manifest.json").get("duplicates", {}),
    }

    # 2 Synthbuster
    sb_fake = zip_files(DS / "Synthbuster/synthbuster_candidates.zip", {".png", ".jpg", ".jpeg"})
    sb_real = zip_files(DS / "Synthbuster/real_RAISE_1k.zip", {".png"})
    sb_gens = collections.Counter(n.split("/")[1] for n in sb_fake)
    korus_stems = {os.path.splitext(os.path.basename(n))[0].lower()
                   for n in zip_files(DS / "Korus/Korus.zip", {".tif", ".png"})
                   if "/pristine/" in n}
    sb_fake_stems = {os.path.splitext(os.path.basename(n))[0].lower() for n in sb_fake}
    sb_real_stems = {os.path.splitext(os.path.basename(n))[0].lower() for n in sb_real}
    sb_overlap = len(sb_real_stems & korus_stems)
    add(
        dataset_id="Synthbuster", dataset_name="Synthbuster + real_RAISE_1k",
        version_subset="synthbuster_candidates.zip (63 fake) + real_RAISE_1k.zip (1000 real)",
        storage_path="dataset/Synthbuster",
        disk_size_mb=du_mb(DS / "Synthbuster"),
        status="zip_archive_readable_not_extracted", container_format="ZIP (PNG/JPEG mislabeled; mixed)",
        archive_or_files="63 fake PNG/JPEG + 1000 real PNG + license/source metadata",
        image_files=len(sb_fake) + len(sb_real), unique_source_groups=len(set(sb_fake) | set(sb_real)),
        real_R=len(sb_real), fake_G=len(sb_fake), tamper_T=0, edit_E=0,
        paired_cases=len(sb_fake_stems & sb_real_stems), mask_count=0,
        mask_type="none",
        edit_methods_generators="9 generators x 7 candidates: dalle2, dalle3, firefly, glide, midjourney-v5, SD1.3, SD1.4, SD2, SDXL; real RAISE-1k",
        content_summary="general natural scenes/objects (RAISE camera photos + generated text-to-image; no labels; estimate)",
        resolution_formats="fake 256-2688 px, real 1258x833 mostly PNG",
        splits="candidate subset only (no official train/val/test); local candidates not split",
        release_year="2023",
        truth_basis="directory generator vs real RAISE; SOURCE.json per-file hashes; SHA256SUMS real matches",
        history_direct_overlap=0, sft_train_partition=0,
        isolated_remaining=len(sb_fake) + len(sb_real),
        isolation_note=f"unused historically; 63 fake stems all present in real_RAISE_1k; {sb_overlap} RAISE real stems overlap Korus pristine (shared base risk)",
        recommended_use="Whole-generation standard 40R+40G (use 40 of 63 fake + 40 paired/non-Korus RAISE real); generator diversity strong",
        probe_applicability="has public PROBE-class benchmark coverage; high-res natural/generated",
        trufor_pim_applicability="R/G only no local mask",
        notes="Real_RAISE_1k zip SHA256 matched SHA256SUMS; candidate zip readable central dir; RAISE-1k may be a subset of full RAISE.",
        isolated_breakdown={
            "remaining_fake": len(sb_fake), "remaining_real": len(sb_real),
            "paired_fake_with_real": len(sb_fake_stems & sb_real_stems),
            "korus_raise_overlap_stems": sb_overlap,
            "fake_overlap_korus": len(sb_fake_stems & korus_stems),
        })

    # 3 Chameleon
    ch_files = zip_files(DS / "Chameleon/Chameleon.zip", {".jpg", ".jpeg", ".png"})
    ch_real = sum("/0_real/" in n for n in ch_files)
    ch_fake = sum("/1_fake/" in n for n in ch_files)
    add(
        dataset_id="Chameleon", dataset_name="Chameleon (AIDE benchmark)",
        version_subset="test only: 0_real + 1_fake",
        storage_path="dataset/Chameleon/Chameleon.zip", disk_size_mb=du_mb(DS / "Chameleon"),
        status="zip_archive_readable_not_extracted", container_format="ZIP of 26,033 JPG",
        archive_or_files="26033 JPG files",
        image_files=len(ch_files), unique_source_groups=len(ch_files),
        real_R=ch_real, fake_G=ch_fake, tamper_T=0, edit_E=0,
        paired_cases=0, mask_count=0, mask_type="none",
        edit_methods_generators="real Unsplash photos vs fake from Midjourney/DALL-E3/LoRA SD (metadata absent locally; public description)",
        content_summary="general natural/people/objects/scenes (no labels; estimate; broad diverse Unsplash/生成)",
        resolution_formats="sampled 120: RGB JPEG/PNG, W 450-1536 med500, H281-2688",
        splits="test only (0_real / 1_fake); no train/val",
        release_year="2024 (arXiv 2406; ICLR 2025)",
        truth_basis="0_real / 1_fake directories",
        history_direct_overlap=0, sft_train_partition=0,
        isolated_remaining=len(ch_files),
        isolation_note="unseen dataset historically; no source IDs/metadata; near-duplicate risk with other web/Unsplash pools unverified",
        recommended_use="Whole-generation standard 40R+40G + unseen cross-domain G/R; content preview needed",
        probe_applicability="public AIGC detection benchmark; strong global coverage",
        trufor_pim_applicability="R/G only; no local masks",
        notes="archive internal dates 2024-12-24; no metadata/local README; no train/val split.",
        isolated_breakdown={"remaining_real": ch_real, "remaining_fake": ch_fake})

    # 4 WildRF + SynthWildX missing
    wr_full = zip_files(DS / "WildRF/WildRF.zip", {".jpg", ".jpeg", ".jfif", ".png"})
    wr_test = zip_files(DS / "WildRF/WildRF_test_only.zip", {".jpg", ".jpeg", ".jfif", ".png"})
    wr_cat = collections.Counter()
    for n in wr_full:
        p = n.split("/")
        if p[1] == "test":
            wr_cat["/".join(p[1:4])] += 1
        else:
            wr_cat["/".join(p[1:3])] += 1
    wr_real = sum(v for k, v in wr_cat.items() if k.endswith("0_real"))
    wr_fake = sum(v for k, v in wr_cat.items() if k.endswith("1_fake"))
    add(
        dataset_id="WildRF", dataset_name="WildRF (in-the-wild social media AI images)",
        version_subset="full WildRF.zip (train+val+test) + WildRF_test_only.zip duplicate subset",
        storage_path="dataset/WildRF",
        disk_size_mb=du_mb(DS / "WildRF"),
        status="two zip_archives_readable_not_extracted", container_format="ZIP (jpg/png/jfif/jpeg)",
        archive_or_files="full 5613 images = train2712 / val398 / test2503; test_only duplicate 2503",
        image_files=len(wr_full), unique_source_groups=len(wr_full),
        real_R=wr_real, fake_G=wr_fake, tamper_T=0, edit_E=0,
        paired_cases=0, mask_count=0, mask_type="none",
        edit_methods_generators="real vs AI-generated social posts; generators unspecified; test platforms facebook/reddit/twitter",
        content_summary="social-media in-the-wild mix (people/scenes/objects/memes; no labels; estimate)",
        resolution_formats="sampled 120: PNG/JPEG, W512-6936 med1536; mixed RGB/RGBA/P",
        splits="train 1356R+1356F; val 199R+199F; test 1251R+1252F (facebook160+160, reddit750+750, twitter341+342)",
        release_year="2024",
        truth_basis="0_real / 1_fake directory labels; platform subdirs",
        history_direct_overlap=0, sft_train_partition=0,
        isolated_remaining=len(wr_full),
        isolation_note="unseen historically; test_only is exact subset of full (duplicate, count once); native social-media compression/screenshots; no source/duplicate index",
        recommended_use="Whole-generation standard 40R+40G and cross-domain unseen network/social 100; strong native social media propagation pool",
        probe_applicability="in-the-wild AI detection benchmark; good for cross-domain",
        trufor_pim_applicability="R/G only; no local annotations",
        notes="full zip 6.4GB + test_only 2.4GB duplicate; no SHA file; central directories readable; SynthWildX not local.",
        isolated_breakdown={"remaining_real": wr_real, "remaining_fake": wr_fake,
                            "test_only_duplicate_subset": len(wr_test),
                            "test_only_subset_of_full": set(wr_test) <= set(wr_full),
        })

    # 5 AIGI-Bench
    ag_files = []
    ag_gens = collections.Counter()
    for f in sorted(os.listdir(DS / "AIGI-Bench")):
        if f.endswith(".zip"):
            fs = zip_files(DS / "AIGI-Bench" / f, {".jpg", ".jpeg", ".png"})
            ag_files += fs
            gen = fs[0].split("/")[0] if fs else f
            ag_gens[gen] += len(fs)
    ag_real = sum("/0_real/" in n for n in ag_files)
    ag_fake = sum("/1_fake/" in n for n in ag_files)
    add(
        dataset_id="AIGI-Bench", dataset_name="AIGI-Bench (GLIDE/FLUX1-dev/DALLE-3/Midjourney zips)",
        version_subset="4 generator zip packages, 14 real +14 fake each (local subset)",
        storage_path="dataset/AIGI-Bench", disk_size_mb=du_mb(DS / "AIGI-Bench"),
        status="4 zip_archives_readable_not_extracted", container_format="ZIP (JPG/PNG)",
        archive_or_files="112 images total = 56 real +56 fake; SOURCE.json hash lists inside",
        image_files=len(ag_files), unique_source_groups=len(ag_files),
        real_R=ag_real, fake_G=ag_fake, tamper_T=0, edit_E=0,
        paired_cases=0, mask_count=0, mask_type="none",
        edit_methods_generators="GLIDE 14R+14F, FLUX1-dev 14R+14F, DALLE-3 14R+14F, Midjourney 14R+14F",
        content_summary="general image benchmarks (Ghibli?/natural objects/scenes; no labels; estimate)",
        resolution_formats="sampled: 256-1600 px; JPG/PNG; RGB",
        splits="per-generator 0_real/1_fake directories; no train/val split in local zips",
        release_year="2025",
        truth_basis="0_real / 1_fake directories; SOURCE.json provides per-file sha256",
        history_direct_overlap=0, sft_train_partition=0,
        isolated_remaining=len(ag_files),
        isolation_note="unseen historically; only 56 real + 56 fake locally (public AIGI-Bench is much larger; these archives are local subset); real/fake content matching unverified",
        recommended_use="Whole-generation standard 40R+40G (capacity 56+56 sufficient for 40/40); optionally download full official benchmark if larger diversity needed",
        probe_applicability="public AIGI-Bench benchmark coverage; includes newer FLUX1-dev",
        trufor_pim_applicability="R/G only",
        notes="target 80 can be met (40R+40G) from local subset; no masks; 4 archives total 104MB.",
        isolated_breakdown={"remaining_real": ag_real, "remaining_fake": ag_fake,
                            "by_generator": dict(ag_gens)})

    # 6 AutoSplice (raw + q95)
    as_man = J(DS / "AutoSplice_q95/pairing_manifest.json")
    as_bases = {str(s["source_id"]): s for s in as_man["sources"]}
    as_forged_bases = {b for b, v in as_bases.items() if v.get("forged")}
    as_auth_files = len(os.listdir(DS / "AutoSplice/Authentic"))
    as_forged = len(os.listdir(DS / "AutoSplice/Forged_JPEG100"))
    as_masks = len(os.listdir(DS / "AutoSplice/Mask"))
    as_caps = len(os.listdir(DS / "AutoSplice/Caption"))
    direct_as = hist["direct"].get("AutoSplice", set()) & set(as_bases)
    train_as = hist["sft_train_split"].get("AutoSplice", set()) & set(as_bases)
    val_as = hist["sft_val_split"].get("AutoSplice", set()) & set(as_bases)
    rem_as_train_direct = set(as_bases) - direct_as - train_as
    rem_as_all = set(as_bases) - direct_as - train_as - val_as - (
        hist["sft_all_candidate"].get("AutoSplice", set()) & set(as_bases))
    add(
        dataset_id="AutoSplice", dataset_name="AutoSplice (CVPRW 2023, Visual News + DALL-E2 text-prompt edits)",
        version_subset="raw AutoSplice + AutoSplice_q95 standardized derivative",
        storage_path="dataset/AutoSplice; dataset/AutoSplice_q95",
        disk_size_mb=du_mb(DS / "AutoSplice") + du_mb(DS / "AutoSplice_q95"),
        status="extracted_ready", container_format="JPG + PNG masks + JSON captions + derived q95",
        archive_or_files="Authentic 2273 JPG; Forged_JPEG100/90/75 each 3621 (same 3621 variants); Mask 1710 PNG; Caption1710 JSON; 1-3 variants/base",
        image_files=as_auth_files + as_forged,
        unique_source_groups=len(as_bases),
        real_R=as_auth_files, fake_G=0, tamper_T=len(as_forged_bases), edit_E=0,
        paired_cases=len(as_forged_bases), mask_count=as_masks, mask_type="binary pixel mask (shared per base; request region)",
        edit_methods_generators="DALL-E2 text-prompt local splice/replacement; 1710 forged bases, 3621 variants; JPEG75/90/100 copies of same variants",
        content_summary="news/media images from Visual News; captions available (object/scene/person/news; no normalized content labels)",
        resolution_formats="small/medium JPG; masks PNG matching base; q95 derivative",
        splits="q95 split_manifest: dev 1591 sources / val 340 / test 342 (test sealed); SFT candidate split 1956 train +217 val bases; dev/control 100 bases",
        release_year="2023",
        truth_basis="Authentic/ vs Forged_JPEG100; Mask per base; caption JSON; pairing_manifest",
        history_direct_overlap=len(direct_as), sft_train_partition=len(train_as),
        isolated_remaining=len(rem_as_train_direct),
        isolation_note=f"direct eval/dev/SFT manifests {len(direct_as)}, SFT candidate train {len(train_as)}, val {len(val_as)}, all candidate pool 2173; remaining after direct+train={len(rem_as_train_direct)} bases (forged {len(rem_as_train_direct & as_forged_bases)}), after full candidate pool+direct={len(rem_as_all)} bases",
        recommended_use="Cross-domain news/T local-edit source; use direct-unused bases (prefer forged base for T) but note all bases lie in historical SFT candidate/dev pool; not unseen dataset",
        probe_applicability="T local edits; PROBE is whole-image only; local experts primary",
        trufor_pim_applicability="pairing/mask per base; good TruFor/PIM local benchmark; mask shared by 1-3 variants",
        notes="All 2273 bases appear in historical SFT candidate split (2173) or dev/acceptance/eval manifests; only 1-3 forged variants share one mask; do not count JPEG75/90/100 as independent samples.",
        isolated_breakdown={
            "direct_overlap_bases": len(direct_as),
            "sft_train_bases": len(train_as), "sft_val_bases": len(val_as),
            "remaining_bases_after_direct_plus_train": len(rem_as_train_direct),
            "remaining_forged_after_direct_plus_train": len(rem_as_train_direct & as_forged_bases),
            "remaining_all_candidate_full": len(rem_as_all),
        })
    details["AutoSplice"] = {
        "counts": as_man.get("counts"), "splits": J(DS / "AutoSplice_q95/split_manifest.json").get("counts"),
        "forged_bases": len(as_forged_bases), "auth_only_bases": len(as_bases) - len(as_forged_bases),
        "captions": as_caps,
    }

    # 7 COVERAGE
    cov_imgs = os.listdir(DS / "COVERAGE/image")
    cov_real = sum(1 for f in cov_imgs if f.endswith(".tif") and not f[:-4].endswith("t"))
    cov_t = sum(1 for f in cov_imgs if f.endswith("t.tif"))
    direct_cov = {re.sub(r"\D", "", s) for s in hist["direct"].get("COVERAGE", set())}
    direct_cov &= {str(i) for i in range(1, 101)}
    rem_cov = {str(i) for i in range(1, 101)} - direct_cov
    add(
        dataset_id="COVERAGE", dataset_name="COVERAGE copy-move forgery database (ICIP 2016)",
        version_subset="100 authentic/tampered pairs + 3 mask types +4 MAT labels",
        storage_path="dataset/COVERAGE", disk_size_mb=du_mb(DS / "COVERAGE"),
        status="extracted_ready", container_format="TIFF images/masks + MAT labels",
        archive_or_files="image 200 TIF (100 orig +100 t*.tif); mask 300 TIF (copy/paste/forged x100); label4 MAT",
        image_files=len(cov_imgs), unique_source_groups=100,
        real_R=cov_real, fake_G=0, tamper_T=cov_t, edit_E=0,
        paired_cases=100, mask_count=len(os.listdir(DS / "COVERAGE/mask")),
        mask_type="pixel binary masks x3 (duplicated region, SGO/covered paste region, forged region)",
        edit_methods_generators="copy-move (self-similar genuine objects): rotation/scaling/translation/illumination/free-form/combination",
        content_summary="natural scenes with similar genuine objects (no normalized content labels; estimate)",
        resolution_formats="TIFF ~400-800px; L masks same size",
        splits="no official train/val/test; 100 pairs; 3 masks each; 4 MAT annotation files",
        release_year="2016",
        truth_basis="image/<n>.tif vs <n>t.tif; mask/*copy/paste/forged.tif; label/*.mat",
        history_direct_overlap=len(direct_cov), sft_train_partition=0,
        isolated_remaining=len(rem_cov),
        isolation_note=f"historical eval/dev used {len(direct_cov)} bases; {len(rem_cov)} bases remain (each R+T pair disjoint base recommendation)",
        recommended_use="Local tamper standard 25R+35T from distinct remaining bases (70 bases available)",
        probe_applicability="local copy-move; PROBE global not primary",
        trufor_pim_applicability="copy-move masks available; TruFor/PIM applicability moderate (copy-move may be subtle)",
        notes="3 masks per pair; 3-level semantics; avoid using both copy/paste as separate independent cases.",
        isolated_breakdown={"used_bases": len(direct_cov), "remaining_bases": len(rem_cov)})

    # 8 Columbia
    col_auth = [f for f in os.listdir(DS / "Columbia/raw/4cam_auth") if f.endswith(".tif")]
    col_splc = [f for f in os.listdir(DS / "Columbia/raw/4cam_splc") if f.endswith(".tif")]
    col_auth_edge = len([f for f in os.listdir(DS / "Columbia/raw/4cam_auth/edgemask") if f.endswith(".jpg")])
    col_splc_edge = len([f for f in os.listdir(DS / "Columbia/raw/4cam_splc/edgemask") if f.endswith(".jpg")])
    direct_col = hist["direct"].get("Columbia", set())
    col_auth_set = {os.path.splitext(f)[0] for f in col_auth}
    col_splc_set = {os.path.splitext(f)[0] for f in col_splc}
    direct_col_in = direct_col & (col_auth_set | col_splc_set)
    add(
        dataset_id="Columbia", dataset_name="Columbia 4-camera splicing dataset (ICME 2006; Hsu & Chang)",
        version_subset="4cam_auth 183 + 4cam_splc 180 + edgemask JPGs (2 variants/image) + duplicate tar.bz2",
        storage_path="dataset/Columbia", disk_size_mb=du_mb(DS / "Columbia"),
        status="extracted_ready+original_tar.bz2_duplicates", container_format="TIFF images/edgemask JPG + tar.bz2 archives",
        archive_or_files="auth 183 TIF; splc 180 TIF; auth edgemask 366 JPG; splc edgemask 362 JPG; 2 tar.bz2 duplicates",
        image_files=len(col_auth) + len(col_splc), unique_source_groups=len(col_auth_set | col_splc_set),
        real_R=len(col_auth), fake_G=0, tamper_T=len(col_splc), edit_E=0,
        paired_cases=len(col_splc), mask_count=col_auth_edge + col_splc_edge,
        mask_type="4-color edgemask JPG (near-boundary/far region of camera1/camera2; RGB lossy; 2 variants per image); NOT exact binary forged mask",
        edit_methods_generators="splicing between 4 cameras (canong3, nikond70, canonxt, kodakdcs330); 6 camera pairs x30; 85% indoor labs/desks/books, 15% outdoor cloudy",
        content_summary="mostly indoor desk/lab/books/objects 85%, outdoor cloudy 15% (README exact estimate)",
        resolution_formats="uncompressed TIFF 757x568-1152x768",
        splits="4cam_auth/ and 4cam_splc/; no official train/val split; edgemask subdirs",
        release_year="2006",
        truth_basis="4cam_auth/ vs 4cam_splc/ filenames; edgemask color codes; README",
        history_direct_overlap=len(direct_col_in), sft_train_partition=0,
        isolated_remaining=len((col_auth_set | col_splc_set) - direct_col_in),
        isolation_note=f"direct eval/dev used {len(direct_col_in)} filenames (auth {len(direct_col_in & col_auth_set)}, splc {len(direct_col_in & col_splc_set)}); remaining auth {len(col_auth_set - direct_col_in)}, splc {len(col_splc_set - direct_col_in)}; auth components may overlap spliced components (no base map) -> near-duplicate risk requires pHash/manual check",
        recommended_use="Local tamper standard 31R+29T using extracted TIFFs; treat edgemask as approximate/request boundary mask and note reliability",
        probe_applicability="splicing local; global tools weak",
        trufor_pim_applicability="TruFor/PIM may detect some; edgemask is not pixel-exact GT -> localization metrics need manual mapping/weak mask flag",
        notes="tar.bz2 duplicate of extracted raw; do not count twice; mask is 4-color region not binary; raw/splc source linkage not documented.",
        isolated_breakdown={
            "used_auth": len(direct_col_in & col_auth_set),
            "used_splc": len(direct_col_in & col_splc_set),
            "remaining_auth": len(col_auth_set - direct_col_in),
            "remaining_splc": len(col_splc_set - direct_col_in),
            "edgemask_auth": col_auth_edge, "edgemask_splc": col_splc_edge})

    # 9 Korus
    kz = zipfile.ZipFile(DS / "Korus/Korus.zip")
    k_files = [n for n in kz.namelist() if not n.endswith("/")]
    k_pristine = [n for n in k_files if "/pristine/" in n]
    k_tamp = [n for n in k_files if "/tampered-realistic/" in n]
    k_gt = [n for n in k_files if "/ground-truth/" in n]
    k_cam = collections.Counter(n.split("/")[1] for n in k_pristine)
    k_sha = hashlib.sha256((DS / "Korus/Korus.zip").read_bytes()).hexdigest()
    add(
        dataset_id="Korus", dataset_name="Korus Realistic Tampering Dataset v2.0 (2016)",
        version_subset="Korus.zip: 4 cameras x55 pristine/tampered-realistic/ground-truth",
        storage_path="dataset/Korus/Korus.zip", disk_size_mb=du_mb(DS / "Korus"),
        status="zip_archive_readable_SHA256_verified", container_format="ZIP (TIFF pristine/tampered, PNG ground truth, .mat PRNU)",
        archive_or_files="220 pristine TIF +220 tampered-realistic TIF +220 ground-truth PNG + 4 MAT + readme/license",
        image_files=len(k_pristine) + len(k_tamp), unique_source_groups=len(k_pristine),
        real_R=len(k_pristine), fake_G=0, tamper_T=len(k_tamp), edit_E=0,
        paired_cases=len(k_tamp), mask_count=len(k_gt),
        mask_type="3-level pixel PNG ground truth (values 0/128/255; 1920x1080); splice/insertion-removal regions",
        edit_methods_generators="realistic hand edits GIMP/Affinity (object insertion/removal); 4 cameras (Canon60D, NikonD90, NikonD7000, SonyA57); 55 each",
        content_summary="realistic camera photos (indoor/outdoor objects/scenes; no labels; estimate)",
        resolution_formats="1920x1080 RGB TIFF pristine/tampered; 1920x1080 L PNG masks",
        splits="no official split; 4 cameras x55 paired; 3-level GT masks",
        release_year="2016 (v2.0 Dec 2016; original 2016/2017)",
        truth_basis="pristine/ vs tampered-realistic/ per camera; ground-truth PNG; verified SHA256",
        history_direct_overlap=0, sft_train_partition=0, isolated_remaining=len(k_pristine),
        isolation_note=f"unseen historically; SHA256 matches Korus/SHA256SUMS ({k_sha[:12]}...); stems identical pristine/tampered/gt; 12 RAISE stems overlap Synthbuster real_RAISE_1k (base reuse risk)",
        recommended_use="Local tamper standard 30R+30T (distinct 60 bases) plus cross-domain unseen hard-real/T; 220 pairs total",
        probe_applicability="splice/removal local; PROBE whole-image not primary",
        trufor_pim_applicability="TruFor/PIM applicable; pixel GT (3-level), 1920x1080 may exceed standard input and need resize",
        notes="Korus download verified; Nikon D90/D7000 source from RAISE dataset; mask 3-level not binary.",
        isolated_breakdown={"remaining_pairs": len(k_pristine),
                            "remaining_cameras": dict(k_cam),
                            "sha256": k_sha,
                            "synthbuster_raise_overlap_stems": sb_overlap})

    # 10 IMD2020
    iz = zipfile.ZipFile(DS / "IMD2020/IMD2020.zip")
    i_files = [n for n in iz.namelist() if not n.endswith("/")]
    i_orig = [n for n in i_files if n.endswith("_orig.jpg")]
    i_mask = [n for n in i_files if n.endswith("_mask.png")]
    i_edit = [n for n in i_files if n not in set(i_orig + i_mask) and os.path.splitext(n)[1].lower() in (".jpg", ".png")]
    i_folders = {n.split("/")[0] for n in i_orig}
    add(
        dataset_id="IMD2020", dataset_name="IMD2020 (Image Manipulation Dataset 2020, realistic web tampering)",
        version_subset="IMD2020.zip: 414 original folders + 2010 edited images + 2010 masks",
        storage_path="dataset/IMD2020/IMD2020.zip", disk_size_mb=du_mb(DS / "IMD2020"),
        status="zip_archive_readable_not_extracted", container_format="ZIP (JPG originals/edits, PNG masks)",
        archive_or_files="414 *_orig.jpg; 2010 edited (1972 *_0.* +38 *_fake.jpg); 2010 *_mask.png; 414 folders",
        image_files=len(i_orig) + len(i_edit), unique_source_groups=len(i_folders),
        real_R=len(i_orig), fake_G=0, tamper_T=len(i_edit), edit_E=0,
        paired_cases=len(i_edit), mask_count=len(i_mask),
        mask_type="pixel RGBA PNG masks (0/255 alpha; mask size matches edit); binary",
        edit_methods_generators="realistic web tampering/photo editing; 414 original photos, 2010 edits (1-? per original); true web-tampered subset",
        content_summary="natural/web images (people/objects/scenes; no labels; estimate)",
        resolution_formats="sampled edits/masks 267-2661 px; JPG/PNG; original/edit pairs",
        splits="no official train/val/test in archive; folders by original id; z* folders included",
        release_year="2020",
        truth_basis="folder <id>/<id>_orig.jpg + edited + *_mask.png; all 1972+38 edits paired to 2010 masks",
        history_direct_overlap=0, sft_train_partition=0, isolated_remaining=len(i_folders),
        isolation_note="unseen historically; 414 original bases; 2010 edits share bases (up to multiple edits per original) -> choose distinct base folders across R/T; no SHA file; zip readable",
        recommended_use="Local tamper standard 45R+35T (80 distinct original folders) + unseen cross-domain T/R; do not count each edit as independent base",
        probe_applicability="local tampering; PROBE global not main",
        trufor_pim_applicability="TruFor/PIM applicable; binary pixel masks; image sizes varied",
        notes="User warned distinguish real web-tampered subset vs scaled training versions: local zip is the full IMD2020 archive with 414 originals and 2010 masks; no separate scaled-training copy found.",
        isolated_breakdown={"remaining_originals": len(i_orig),
                            "remaining_edits": len(i_edit),
                            "remaining_masks": len(i_mask),
                            "folders": len(i_folders)})

    # 11 CoCoGlide
    cg_rows = list(csv.DictReader(open(DS / "CoCoGlide/pairs.csv", encoding="utf-8")))
    cg_real = len([f for f in os.listdir(DS / "CoCoGlide/real") if f.endswith(".png")])
    cg_fake = len([f for f in os.listdir(DS / "CoCoGlide/fake") if f.endswith(".png")])
    cg_mask = len([f for f in os.listdir(DS / "CoCoGlide/mask") if f.endswith(".png")])
    cg_cats = collections.Counter()
    for r in cg_rows:
        stem = os.path.splitext(os.path.basename(r["real"]))[0]
        cat = re.sub(r"_\d+.*$", "", stem)
        cg_cats[cat] += 1
    add(
        dataset_id="CoCoGlide", dataset_name="CoCoGlide (TruFor CocoGlide: COCO val2017 real + GLIDE inpainting)",
        version_subset="CocoGlide extracted 512 pairs + duplicate CocoGlide.zip + SOURCE.txt",
        storage_path="dataset/CoCoGlide", disk_size_mb=du_mb(DS / "CoCoGlide"),
        status="extracted_ready+duplicate_zip", container_format="PNG real/fake/mask + CSV pairs",
        archive_or_files="real 512 PNG + fake 512 PNG + mask 512 PNG + pairs.csv (512 rows) + zip duplicate",
        image_files=cg_real + cg_fake, unique_source_groups=len(cg_rows),
        real_R=cg_real, fake_G=0, tamper_T=cg_fake, edit_E=0,
        paired_cases=len(cg_rows), mask_count=cg_mask,
        mask_type="pixel L binary PNG 0/255 (inpainting mask/request region); size matches image",
        edit_methods_generators="COCO val2017 real photos + GLIDE inpainting (generative local replacement); 512 pairs; source COCO val2017",
        content_summary="COCO val2017 categories exact (73 categories in filename): animals/objects/food/vehicles/indoor; mapped summary in content coverage",
        resolution_formats="PNG 256x256 often (COCO val images resized/Down?); masks same",
        splits="raw candidate pool no split (SOURCE.txt: raw candidate pool only; no split assigned)",
        release_year="2023 (TruFor CVPR 2023 dataset)",
        truth_basis="pairs.csv id->real/fake/mask; 512 complete pairs; CocoGlide.zip SHA in SOURCE.txt",
        history_direct_overlap=0, sft_train_partition=0, isolated_remaining=len(cg_rows),
        isolation_note="unseen historically; 512 COCO val2017 source IDs; no split; COCO base IDs may overlap COCO2017 public pool if raw COCO used; no other local historical dataset uses CoCoGlide",
        recommended_use="Local tamper standard 50R+30T (80 distinct pairs) + unseen cross-domain TGIF2 substitute / T-R; COCO content categories give exact content calibration",
        probe_applicability="local GLIDE inpainting; COCO real images; PROBE global not primary",
        trufor_pim_applicability="TruFor/PIM strong applicability (inpainting masks, COCO base); mask is pixel-level",
        notes="CocoGlide.zip duplicate of extracted; SOURCE sha256 fc848643...; all 512 triples complete.",
        isolated_breakdown={"remaining_pairs": len(cg_rows),
                            "coco_categories": dict(cg_cats),
                            "zip_sha256_declared": "fc848643ad0a81010ba2a6ab8c055762782f54e4fb9e407210dbfe1c3b538af9"})

    # 12 OpenForensics
    oz = zipfile.ZipFile(DS / "OpenForensics/Val.zip")
    of_files_list = [n for n in oz.namelist() if n.endswith(".jpg")]
    of_poly = J(DS / "OpenForensics/Val_poly.json")
    id2f = {i["id"]: os.path.basename(i["file_name"]) for i in of_poly["images"]}
    fake_ids = {a["image_id"] for a in of_poly["annotations"] if a["category_id"] == 1}
    of_fake_set = {id2f[i] for i in fake_ids}
    of_all_set = {os.path.basename(n) for n in of_files_list}
    of_real_set = of_all_set - of_fake_set
    direct_of = hist["direct"].get("OpenForensics", set()) & of_all_set
    add(
        dataset_id="OpenForensics", dataset_name="OpenForensics Val (face forgery/face manipulation, ICCV 2021)",
        version_subset="Val.zip 7308 JPG + Val_poly.json COCO-style annotations (Val split only)",
        storage_path="dataset/OpenForensics", disk_size_mb=du_mb(DS / "OpenForensics"),
        status="zip_archive_readable_not_extracted+polygon_json", container_format="ZIP JPG + JSON polygons/bboxes",
        archive_or_files="Val 7308 JPG; annotations15345 (category1 Fake10563, category0 Real4782); images 7299 with fake face +9 Real-only",
        image_files=len(of_all_set), unique_source_groups=len(of_all_set),
        real_R=len(of_real_set), fake_G=0, tamper_T=len(of_fake_set), edit_E=0,
        paired_cases=len(of_fake_set), mask_count=len(of_poly.get("annotations", [])),
        mask_type="polygon segmentation + bbox annotations for real/fake faces (COCO JSON; no raster PNG; rasterize polygons); face-region masks not exact edit masks",
        edit_methods_generators="face swapping/face manipulation; real vs fake face polygons; Val split only; multi-face images",
        content_summary="faces/people 100%; 7299 forged face images +9 real-only images",
        resolution_formats="JPEG W/H ~650-1024 typical (1024x683 etc)",
        splits="official Val split only; images 7308; no train/test; annotations per face (Real/Fake)",
        release_year="2021",
        truth_basis="Val_poly.json categories + annotations; every image has polygon annotations; image label fake if any category1 face; only 9 Real-only",
        history_direct_overlap=len(direct_of), sft_train_partition=0,
        isolated_remaining=len(of_all_set - direct_of),
        isolation_note=f"direct eval/dev used {len(direct_of)} images; remaining T {len(of_fake_set - direct_of)}, remaining Real-only {len(of_real_set - direct_of)}; real vs fake faces within same image share source content → use image-level label",
        recommended_use="Local tamper standard 9R+71T? (R only 9) + cross-domain face T; strong face local manipulation source",
        probe_applicability="face forgery local; PROBE whole-image auxiliary",
        trufor_pim_applicability="TruFor/PIM applicable with polygon-derived masks; face-region mask not edit boundary",
        notes="Val split only; no pixel mask files; annotations are per-face polygons; image-level labels need deriving (9 real-only).",
        isolated_breakdown={
            "remaining_tampered": len(of_fake_set - direct_of),
            "remaining_real_only": len(of_real_set - direct_of),
            "annotations_total": len(of_poly.get("annotations", [])),
            "annotation_categories": {"Real": sum(1 for a in of_poly["annotations"] if a["category_id"] == 0),
                                      "Fake": sum(1 for a in of_poly["annotations"] if a["category_id"] == 1)}})

    # 13 FFHQ-FM GAN & Diffusion
    gh_rows = list(csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_v0.csv", encoding="utf-8-sig")))
    gm_rows = list(csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_dm_v0.csv", encoding="utf-8-sig")))

    def norm_ff(s):
        s = str(s)
        return str(int(s)) if s.isdigit() else s

    gan_map = {}
    for r in gh_rows:
        m = re.search(r"/([^/]+)/[^/]+\.jpg$", r["PATH"])
        sid = norm_ff(m.group(1)) if m else None
        gan_map[sid] = r
    dm_map = {}
    for r in gm_rows:
        sid = norm_ff(os.path.splitext(r["REF_FILENAME"])[0])
        dm_map[sid] = r
    direct_gan = {norm_ff(s.replace("ffhq/", "")) for s in hist["direct"].get("FFHQ-FM-GAN", set())}
    direct_dm = {norm_ff(s.replace("ffhq/", "")) for s in hist["direct"].get("FFHQ-FM-Diffusion", set())}
    gan_used = direct_gan & set(gan_map)
    dm_used = direct_dm & set(dm_map)
    shared_ff = len(set(gan_map) & set(dm_map))
    add(
        dataset_id="FFHQ-FM-GAN", dataset_name="FFHQ-FM GAN Face Manipulation (2022; FFHQ real faces + GAN edits)",
        version_subset="test_jpg.zip: 1402 images = 652 GAN manipulated +750 pristine",
        storage_path="dataset/FFHQ-FM/test_jpg.zip + Test_jpg_v0.csv",
        disk_size_mb=du_mb(DS / "FFHQ-FM/test_jpg.zip") + 0.1,
        status="zip_archive_readable_not_extracted", container_format="ZIP JPG images + PNG masks (652 masks, only manipulated)",
        archive_or_files="1402 JPG (652 manipulated +750 pristine); 652 mask PNG RGB binary; CSV rows1402",
        image_files=len(gan_map), unique_source_groups=len(gan_map),
        real_R=sum(1 for r in gan_map.values() if r["IS_MANIPULATED"] == "0"),
        fake_G=0, tamper_T=sum(1 for r in gan_map.values() if r["IS_MANIPULATED"] == "1"), edit_E=0,
        paired_cases=sum(1 for r in gan_map.values() if r["IS_MANIPULATED"] == "1"),
        mask_count=652,
        mask_type="pixel RGB binary mask (0/255) for GAN manipulated faces; pristine have no mask (not zero file)",
        edit_methods_generators="GAN attribute edits (female/male/smile/not_smile/surprised/not_surprised/young/old) on FFHQ real faces; full-scene images",
        content_summary="faces / people 100%; edits 652; pristine 750 real face scenes",
        resolution_formats="JPG high-res 1365-8688 px in archive (need standardization resize)",
        splits="official test split only (test_jpg.zip); no train in local",
        release_year="2022",
        truth_basis="CSV IS_MANIPULATED/EDIT_METHOD; mask only for IS_MANIPULATED=1; folder per source id",
        history_direct_overlap=len(gan_used), sft_train_partition=0,
        isolated_remaining=len(set(gan_map) - gan_used),
        isolation_note=f"direct eval/dev used {len(gan_used)} sources; remaining T {sum(1 for k,r in gan_map.items() if r['IS_MANIPULATED']=='1' and k not in gan_used)}, remaining R {sum(1 for k,r in gan_map.items() if r['IS_MANIPULATED']=='0' and k not in gan_used)}; {shared_ff} FFHQ source IDs shared with Diffusion variant (base reuse risk)",
        recommended_use="Cross-domain face 60R/90T mix (with Diffusion/OpenForensics); T local face editing with pixel masks; 641T+737R isolated",
        probe_applicability="face manipulation; PROBE global auxiliary / spoof cues",
        trufor_pim_applicability="TruFor/PIM face-edit local detection; pixel masks available for manipulated; high-res resize sensitivity",
        notes="GAN pristine masks absent; FFHQ-FM has dedicated Diffusion test zip; no pixel masks for pristine; archive internal dates 2022-04.",
        isolated_breakdown={
            "used_T": sum(1 for k,r in gan_map.items() if r["IS_MANIPULATED"]=="1" and k in gan_used),
            "used_R": sum(1 for k,r in gan_map.items() if r["IS_MANIPULATED"]=="0" and k in gan_used),
            "remaining_T": sum(1 for k,r in gan_map.items() if r["IS_MANIPULATED"]=="1" and k not in gan_used),
            "remaining_R": sum(1 for k,r in gan_map.items() if r["IS_MANIPULATED"]=="0" and k not in gan_used),
            "shared_ffhq_ids_with_diffusion": shared_ff})

    add(
        dataset_id="FFHQ-FM-Diffusion", dataset_name="FFHQ-FM Diffusion Face Manipulation (2022; FFHQ real faces + Diffusion edits)",
        version_subset="test_jpg_dm.zip: 400 images =200 Diffusion manipulated +200 pristine",
        storage_path="dataset/FFHQ-FM/test_jpg_dm.zip + Test_jpg_dm_v0.csv",
        disk_size_mb=du_mb(DS / "FFHQ-FM/test_jpg_dm.zip"),
        status="zip_archive_readable_not_extracted", container_format="ZIP JPG images + PNG masks (400 masks incl zero for pristine)",
        archive_or_files="400 JPG (200 manipulated +200 pristine); 400 mask PNG (L/RGB binary; pristine all-zero); CSV rows400 with REF_FILENAME",
        image_files=len(dm_map), unique_source_groups=len(dm_map),
        real_R=sum(1 for r in dm_map.values() if r["IS_MANIPULATED"] == "0"),
        fake_G=0, tamper_T=sum(1 for r in dm_map.values() if r["IS_MANIPULATED"] == "1"), edit_E=0,
        paired_cases=sum(1 for r in dm_map.values() if r["IS_MANIPULATED"] == "1"),
        mask_count=len(dm_map),
        mask_type="pixel L/RGB PNG binary 0/255 copies for both manipulated and pristine; pristine masks all zero; face edit region",
        edit_methods_generators="Diffusion face edits on FFHQ real faces; 200 manipulated +200 pristine; mask covers edit region",
        content_summary="faces / people 100%; 200 edited +200 pristine",
        resolution_formats="JPG 467-2961 px sampled; masks same geometry",
        splits="official Diffusion test split; 400 images; no train in local",
        release_year="2022",
        truth_basis="CSV IS_MANIPULATED/EDIT_METHOD=Diffusion; masks; REF_FILENAME source ids",
        history_direct_overlap=len(dm_used), sft_train_partition=0,
        isolated_remaining=len(set(dm_map) - dm_used),
        isolation_note=f"direct eval/dev used {len(dm_used)} sources; remaining T {sum(1 for k,r in dm_map.items() if r['IS_MANIPULATED']=='1' and k not in dm_used)}, remaining R {sum(1 for k,r in dm_map.items() if r['IS_MANIPULATED']=='0' and k not in dm_used)}; 354 FFHQ source IDs shared with GAN variant -> avoid selecting same base across variants/modules",
        recommended_use="Cross-domain face T/R (pixel mask) and unseen? dataset seen; 188T+? R isolated; combine with GAN",
        probe_applicability="face manipulation; PROBE auxiliary",
        trufor_pim_applicability="TruFor/PIM face edit; pixel mask; high-res JPEG",
        notes="REF_FILENAME zero-padded IDs normalized; masks for pristine zero; GAN/Diffusion share 354 FFHQ source IDs.",
        isolated_breakdown={
            "used_T": sum(1 for k,r in dm_map.items() if r["IS_MANIPULATED"]=="1" and k in dm_used),
            "used_R": sum(1 for k,r in dm_map.items() if r["IS_MANIPULATED"]=="0" and k in dm_used),
            "remaining_T": sum(1 for k,r in dm_map.items() if r["IS_MANIPULATED"]=="1" and k not in dm_used),
            "remaining_R": sum(1 for k,r in dm_map.items() if r["IS_MANIPULATED"]=="0" and k not in dm_used),
            "shared_ffhq_ids_with_gan": shared_ff})

    # 14 CORD
    import polars as pl
    cord_n = pl.scan_parquet(DS / "CORD/test-00000-of-00001-9c204eb3f4e11791.parquet").select(pl.len()).collect()[0, 0]
    direct_cord = hist["direct"].get("CORD", set())
    cord_ids = {f"cord_{i:03d}" for i in range(1, int(cord_n) + 1)}
    add(
        dataset_id="CORD", dataset_name="CORD receipt test parquet (observation candidate only)",
        version_subset="test-00000-of-00001 parquet, 100 receipt images + OCR ground_truth only",
        storage_path="dataset/CORD/test-00000-of-00001-9c204eb3f4e11791.parquet",
        disk_size_mb=du_mb(DS / "CORD"), status="parquet_readable_not_extracted",
        container_format="Parquet (image.bytes PNG + ground_truth JSON OCR)",
        archive_or_files="1 parquet, 100 rows; 100 PNG images embedded; no tamper label/mask",
        image_files=int(cord_n), unique_source_groups=int(cord_n),
        real_R=int(cord_n), fake_G=0, tamper_T=0, edit_E=0,
        paired_cases=0, mask_count=0, mask_type="none (OCR ground truth only)",
        edit_methods_generators="real receipt photos; OCR ground_truth; no tampering labels",
        content_summary="documents/receipts 100% (Indonesian receipts; OCR fields)",
        resolution_formats="PNG varied; embedded bytes",
        splits="official test parquet only (100 rows)",
        release_year="2019 (CORD ICDAR 2019)",
        truth_basis="no tamper truth; ONLY observation candidate, not for formal Real/Fake scoring",
        history_direct_overlap=len(direct_cord & cord_ids), sft_train_partition=0,
        isolated_remaining=len(cord_ids - direct_cord),
        isolation_note="observation only; 14 historical observation ids overlap eval/pilot; do not include in scored R/G/T/E",
        recommended_use="Observation/document robustness only; not scored; use AIForge authentic+forged for document R/T",
        probe_applicability="observation only",
        trufor_pim_applicability="observation only",
        notes="100 receipts; parquet has image.bytes + ground_truth OCR; no truth masks; excluded from formal accuracy.")

    # 15 DocTamper
    scan = J(EXP / "doctamper_mask_scan.json", {})
    dt_counts = J((DS / "DocTamper/Testing/../..") / "unused") if False else None
    import lmdb
    dt_n = {}
    for sub in ["FCD", "SCD", "Testing"]:
        env = lmdb.open(str(DS / "DocTamper" / sub / "data.mdb"), readonly=True,
                        lock=False, subdir=False, max_dbs=20)
        with env.begin() as txn:
            dt_n[sub] = int(txn.get(b"num-samples"))
        env.close()
    direct_dt = hist["direct"].get("DocTamper", set())
    dt_ids = {f"{sp}_{i:09d}" for sp, n in dt_n.items() for i in range(n)}
    rem_dt = dt_ids - direct_dt
    add(
        dataset_id="DocTamper", dataset_name="DocTamper (FCD/SCD/Testing LMDB; document text tampering)",
        version_subset="FCD 2000 + SCD 18000 + Testing 30000 image-mask pairs",
        storage_path="dataset/DocTamper/{FCD,SCD,Testing}/data.mdb",
        disk_size_mb=du_mb(DS / "DocTamper"),
        status="lmdb_readable_not_extracted", container_format="LMDB data.mdb (keys image-xxxxxxxxx JPEG bytes + label-xxxxxxxxx PNG masks + num-samples)",
        archive_or_files="50000 image JPEG + 50000 pixel mask PNG; 0 authentic masks; all 50000 masks nonzero (full scan)",
        image_files=sum(dt_n.values()), unique_source_groups=sum(dt_n.values()),
        real_R=0, fake_G=0, tamper_T=sum(dt_n.values()), edit_E=0,
        paired_cases=sum(dt_n.values()), mask_count=sum(dt_n.values()),
        mask_type="pixel binary PNG 512x512 (0/255) in LMDB label-*; all masks non-empty; text tamper regions",
        edit_methods_generators="document text tampering (DocTamper FCD full-page / SCD scene / Testing); no authentic base stored; edit tools unspecified",
        content_summary="documents 100% (FCD/SCD/Testing printed documents)",
        resolution_formats="images JPEG embedded; label masks PNG 512x512 grayscale",
        splits="official FCD 2000 / SCD 18000 / Testing 30000; no authentic images",
        release_year="2023 (CVPR 2023)",
        truth_basis="every image has nonzero mask (forged document); no authentic class; mask key label-*",
        history_direct_overlap=len(direct_dt & dt_ids), sft_train_partition=0,
        isolated_remaining=len(rem_dt),
        isolation_note=f"direct eval/pilot used {len(direct_dt & dt_ids)} pairs; {len(rem_dt)} remaining; no base image stored, so all T; no authentic R",
        recommended_use="Cross-domain document T (40+); 49982 isolated; cannot provide R or G; mask 512x512 maybe resized",
        probe_applicability="document text tamper local; PROBE global not primary",
        trufor_pim_applicability="TruFor/PIM applicable, mask text regions 512x512; LMDB streaming decode needed",
        notes="Full mask scan verified 50000/50000 nonzero, shapes 512x512; zero authentic; all zero masks count.",
        isolated_breakdown={"FCD": dt_n["FCD"], "SCD": dt_n["SCD"], "Testing": dt_n["Testing"],
                            "full_mask_scan": scan})

    # 16 AIForge-Doc-v2
    az = zipfile.ZipFile(DS / "AIForge/AIForge-Doc-v2.0.2.zip")
    with az.open("AIForge-Doc-v2.0.2/metadata.jsonl") as f:
        af_meta = [json.loads(l) for l in f]
    af_images = len(zip_files(DS / "AIForge/AIForge-Doc-v2.0.2.zip", {".png"}))
    # count only images dirs
    af_all_names = zip_files(DS / "AIForge/AIForge-Doc-v2.0.2.zip", {".png"})
    af_imgs = [n for n in af_all_names if "/images/" in n]
    af_auth = [n for n in af_all_names if "/authentic/" in n]
    af_masks = [n for n in af_all_names if "/masks/" in n]
    af_pages = {r["image_id"] for r in af_meta}
    direct_af = hist["direct"].get("AIForge-Doc-v2", set()) & af_pages
    add(
        dataset_id="AIForge-Doc-v2", dataset_name="AIForge-Doc v2.0.2 (GPT-Image-2 document forgeries; paired authentic/mask)",
        version_subset="AIForge-Doc-v2.0.2.zip: TrainingSet2453 + TestingSet613 pairs",
        storage_path="dataset/AIForge/AIForge-Doc-v2.0.2.zip",
        disk_size_mb=du_mb(DS / "AIForge"), status="zip_archive_readable_not_extracted",
        container_format="ZIP PNG images/authentic/masks + metadata.jsonl + source_mapping.csv + checksums",
        archive_or_files=f"3066 forged PNG +3066 authentic PNG +3066 mask PNG; metadata rows{len(af_meta)}; checksums sha256 inside",
        image_files=len(af_imgs) + len(af_auth), unique_source_groups=len(af_pages),
        real_R=len(af_auth), fake_G=0, tamper_T=len(af_imgs), edit_E=0,
        paired_cases=len(af_meta), mask_count=len(af_masks),
        mask_type="pixel binary PNG 0/255 (authentic pixel0/tampered255), mask size matches image; 3066 masks",
        edit_methods_generators="OpenAI GPT-Image-2 (April 2026) document text edits; all assigned_tool=openai-gpt-image-2; sources CORD983/WildReceipt1336/SROIE329/xfund418",
        content_summary="documents 100%: receipts2648 (wildreceipt1336+cord983+sroie329) / forms418 xfund; languages en1665 id983 etc",
        resolution_formats="PNG varied W229-2480 H250-4096; masks same size binary",
        splits="TrainingSet2453 / TestingSet613; test has 6 duplicate training pages flagged + cross_generation_split.csv; page_group3035",
        release_year="2026 (v2.0.2 2026-12-03; created 2026-04-28)",
        truth_basis="metadata.jsonl + authentic/ and masks/ paired by id; mask binary; source_mapping.csv verified",
        history_direct_overlap=len(direct_af), sft_train_partition=0,
        isolated_remaining=len(af_pages - direct_af),
        isolation_note=f"direct eval/dev used {len(direct_af)} pages; remaining {len(af_pages-direct_af)} pages; 6 test duplicate training pages + page_group duplicates; authentics pair same page -> don't use same page across R/T",
        recommended_use="Cross-domain document R/T and T-doc; 3048 isolated pages; paired authentic+forged+mask excellent; avoid duplicate page_group across splits/modules",
        probe_applicability="document forgery local; PROBE global auxiliary",
        trufor_pim_applicability="TruFor/PIM applicable; pixel mask; GPT-Image-2 local text edits; document domain hard",
        notes="Paired benchmark; 3066 forged/3066 authentic; metadata page_group=3035; 6 test duplicate training pages; source docs from CORD/WildReceipt/SROIE/xfund.",
        isolated_breakdown={"by_source": dict(collections.Counter(r["source_dataset"] for r in af_meta)),
                            "by_doc_type": dict(collections.Counter(r["doc_type"] for r in af_meta)),
                            "by_split": dict(collections.Counter(r["split"] for r in af_meta)),
                            "duplicate_of_training_page": sum(1 for r in af_meta if r.get("duplicate_of_training_page")),
                            "unique_page_group": len({r["page_group"] for r in af_meta})})

    # 17 FakeFlickr
    ff_rows = list(csv.DictReader(open(
        DS / "FakeFlickr/pairs_real_rescaled-flux_1_dev-sd_3_5_large_flux_fill-sdxl_inpaint.csv",
        encoding="utf-8-sig")))
    ff_groups = {r["source_id"] for r in ff_rows}
    direct_ff = hist["direct"].get("FakeFlickr", set()) & ff_groups
    ff_counts = collections.Counter()
    for base in ("real_rescaled", "flux_1_dev", "sd_3_5_large"):
        for editor in ("flux_fill", "sdxl_inpaint"):
            ff_counts[(base, editor)] = sum(
                1 for r in ff_rows if r["base"] == base and r["editor"] == editor)
    add(
        dataset_id="FakeFlickr", dataset_name="FakeFlickr (paired real/Flickr + generated bases + recursive generative inpainting)",
        version_subset="local tar shards: 1000 source groups / 6000 pairing rows / 23 TAR / 3000 masks",
        storage_path="dataset/FakeFlickr/data/* + pairs_*.csv + local_test_files.json",
        disk_size_mb=du_mb(DS / "FakeFlickr"),
        status="tar_shards_readable_not_extracted", container_format="23 TAR shards (webp/png/jpg) + CSV pairing",
        archive_or_files="real1000 jpg; real_rescaled1000 png; flux_1_dev1000 webp (G); sd_3_5_large1000 webp (G); flux_fill_real1000+sdxl_real1000 (T); flux_fill/sdxl x flux_1_dev/sd_3_5_large =4000 E; masks3000 png",
        image_files=1000 + 1000 + 2000 + 2000 + 4000, unique_source_groups=len(ff_groups),
        real_R=1000, fake_G=2000, tamper_T=2000, edit_E=4000,
        paired_cases=len(ff_rows), mask_count=3000,
        mask_type="pixel binary PNG 0/255 masks per base (real_rescaled/flux_1_dev/sd_3_5_large) x1000; shared by 2 editors; request edit mask",
        edit_methods_generators="bases: real_rescaled (Flickr real), flux_1_dev & sd_3_5_large (pure AI G); editors: flux_fill & sdxl_inpaint; real base->T (2 editors); generated base->E (4 variants per source group)",
        content_summary="general Flickr/web content (unlabeled within inpainting pairs; estimate broad natural/people/objects); source_id shared across R/G/T/E",
        resolution_formats="mixed PNG/WebP/JPG ~672-1152 px; mask same size",
        splits="no official train/val/test in local shards; 1000 source groups; 6000 pairing rows all references verified",
        release_year="2026 (arXiv 2612.22133)",
        truth_basis="pairs CSV base_tar/edit_tar/mask_tar + tar membership; real/ vs flux/sd base; mask; all refs verified",
        history_direct_overlap=len(direct_ff), sft_train_partition=0,
        isolated_remaining=len(ff_groups - direct_ff),
        isolation_note=f"direct eval/dev used {len(direct_ff)} source groups; {len(ff_groups-direct_ff)} groups remaining; variants share source_id (R/G/T/E not independent); choose distinct source groups across buckets",
        recommended_use="E150 core (structured 4 base/editor variants; use distinct source groups), R/G/T cross-domain, E diversity; strong source for generated-base re-editing",
        probe_applicability="G fakes from FLUX/SD; R real; E/T local; public benchmark global+local",
        trufor_pim_applicability="T/E with pixel masks; request masks; good for local evaluation",
        notes="All 6000 CSV references exist in 23 tar members; 13000 tar members total; 3000 masks shared across two editors per base; source group shared across all variants -> avoid reuse across modules.",
        isolated_breakdown={
            "remaining_groups": len(ff_groups - direct_ff),
            "remaining_variants": {"R_original": len(ff_groups - direct_ff),
                                   "T_flux_fill": len(ff_groups - direct_ff),
                                   "T_sdxl_inpaint": len(ff_groups - direct_ff),
                                   "G_flux_1_dev": len(ff_groups - direct_ff),
                                   "G_sd_3_5_large": len(ff_groups - direct_ff),
                                   "E_variants_4x": 4 * len(ff_groups - direct_ff)},
            "by_base_editor": {f"{b}/{e}": n for (b, e), n in ff_counts.items()}})

    # 18 EditBench generated subset
    eb_man = J(ROOT / "sft_data/editbench_generated_20261130/manifest.json")
    eb_samples = eb_man["samples"]
    eb_ids = {s["sample_id"] for s in eb_samples}
    direct_eb = hist["direct"].get("EditBench", set()) & eb_ids
    eb_obj = collections.Counter(s.get("object_type") for s in eb_samples)
    eb_scene = collections.Counter(s.get("scene_type") for s in eb_samples)
    add(
        dataset_id="EditBench-generated", dataset_name="EditBench generated subset (Imagen generated base + Imagen Editor recursive edit)",
        version_subset="120 pairs (dev20 + holdout100); raw PNG + q95 inputs + masks + manifest",
        storage_path="sft_data/editbench_generated_20261130 (raw PNG not in git) + editbench_dev20/verification/derived copies",
        disk_size_mb=du_mb(ROOT / "sft_data/editbench_generated_20261130"),
        status="extracted_ready", container_format="PNG raw + JPEG-q95 inputs + PNG masks + CSV/manifest",
        archive_or_files="120 reference_generated PNG (pre-edit generated base) +120 edited PNG +120 masks + q95 inputs; raw/annotations_generated.csv",
        image_files=240, unique_source_groups=len(eb_ids),
        real_R=0, fake_G=len(eb_ids), tamper_T=0, edit_E=len(eb_ids),
        paired_cases=len(eb_ids), mask_count=len(eb_ids),
        mask_type="pixel binary PNG mask (request/imagen editor mask; mostly 0/255; mask fraction available); request region",
        edit_methods_generators="reference_generated (pure AI base) + im_generated_mask-rich_1 (Imagen Editor output); generated-base re-editing E; 120 pairs",
        content_summary="objects/animals/writing: object_type common40/uncommon40/writing40; scene real29/indoor30/outdoor30/painting31; 40 letter_style",
        resolution_formats="raw PNG high-res + q95 JPG; masks PNG same geometry",
        splits="official generated subset dev20/holdout100; historical eval260 used30; orig60/hist200 etc; 60 source IDs isolated",
        release_year="2023 (CVPR 2023)",
        truth_basis="manifest reference/edited/mask triplets; EDIT_METHOD=Imagen Editor; raw/annotations_generated.csv; 117/120 strict local edit; 3 edge",
        history_direct_overlap=len(direct_eb), sft_train_partition=0,
        isolated_remaining=len(eb_ids - direct_eb),
        isolation_note=f"direct eval/dev manifests used {len(direct_eb)} source IDs; {len(eb_ids-direct_eb)} source IDs (60) isolated; both reference_generated (G) and edited (E) share source -> can't use same source for G and E; no train split",
        recommended_use="E专项60/100 (isolated pairs; edited output E; masks); optional G reference images from unused pairs if needed; combine with FakeFlickr E for 150 E total",
        probe_applicability="generated base (reference) can serve G; edited local E; public EditBench benchmark includes natural subsets not local",
        trufor_pim_applicability="TruFor/PIM local E; masks request; 120-pair subset small",
        notes="raw PNG kept outside git; other sft_data editbench_* copies derived; local only generated subset (120), not full EditBench natural/coco subsets.",
        isolated_breakdown={
            "used_source_ids": len(direct_eb), "remaining_source_ids": len(eb_ids - direct_eb),
            "object_type": dict(eb_obj), "scene_type": dict(eb_scene),
            "letter_style": sum(1 for s in eb_samples if "letter_style" in str(s.get("file_stem"))),
            "dev": sum(1 for s in eb_samples if s.get("split") == "dev"),
            "holdout": sum(1 for s in eb_samples if s.get("split") == "holdout")})

    # 19 MNW
    mw_man = J(DS / "mnw_div2k/manifest.json")
    mw_samples = mw_man["samples"]
    mw_ids = {os.path.splitext(os.path.basename(s["path"]))[0] for s in mw_samples}
    mw_real = {os.path.splitext(os.path.basename(s["path"]))[0] for s in mw_samples if s.get("label") == "Real"}
    direct_mw = hist["direct"].get("MNW", set()) & mw_ids
    mw_groups = collections.Counter(s.get("group") for s in mw_samples)
    add(
        dataset_id="MNW", dataset_name="MNW (Microsoft-Northwestern-WITNESS benchmark; 4 generators + DIV2K real)",
        version_subset="mnw_div2k subset: 1000 fake (4 generators x250) +100 DIV2K_valid_HR real; jpeg_q95 derived inputs",
        storage_path="dataset/mnw_div2k", disk_size_mb=du_mb(DS / "mnw_div2k"),
        status="extracted_ready", container_format="JPG fake / PNG real / q95 JPG inputs + manifests",
        archive_or_files="Fake 1000 JPG (Adobe_Firefly_v4/ByteDance_Seedream_v4/Google_Imagen4/Midjourney_v7 each250); Real DIV2K 100 PNG; inputs100 q95 JPG; manifest1100",
        image_files=len(mw_ids), unique_source_groups=len(mw_ids),
        real_R=len(mw_real), fake_G=len(mw_ids) - len(mw_real), tamper_T=0, edit_E=0,
        paired_cases=0, mask_count=0, mask_type="none",
        edit_methods_generators="4 generators: Adobe_Firefly_v4, ByteDance_Seedream_v4, Google_Imagen4, Midjourney_v7 (250 each); real DIV2K_valid_HR 100 shared pool",
        content_summary="general generated prompts + DIV2K natural landscapes (no content labels; estimate)",
        resolution_formats="JPG fake varied (small-large); Real DIV2K PNG 2K; inputs q95 JPG; images_reencoded false",
        splits="composite benchmark no official pair split; eval_plan 20/group (100 sources, 200 original/q95 inputs); dev_final_split JSON",
        release_year="2025 (MNW launched July 2025)",
        truth_basis="manifest.json label/group/url; external eval only; not official paired set",
        history_direct_overlap=len(direct_mw), sft_train_partition=0,
        isolated_remaining=len(mw_ids - direct_mw),
        isolation_note=f"direct eval/dev manifests used {len(direct_mw)} sources (real {len(direct_mw & mw_real)}); remaining {len(mw_ids-direct_mw)} (real {len(mw_real-direct_mw)}); DIV2K real shared across generator groups and public DIV2K; no SFT reserved",
        recommended_use="Cross-domain substitute G/R (G/R diversity); not in original 2000 source quota but useful替补 and unseen? dataset historically used in eval260/history, so not unseen; support G content diversity",
        probe_applicability="public MNW benchmark; includes Firefly/Seedream/Imagen4/Midjourney7",
        trufor_pim_applicability="R/G only; no masks",
        notes="Composite benchmark caveat (not official paired); manifest says evaluation only; not historical unseen.",
        isolated_breakdown={"remaining_real": len(mw_real - direct_mw),
                            "remaining_fake": len((mw_ids - mw_real) - direct_mw),
                            "by_group": dict(mw_groups),
                            "remaining_by_group": dict(collections.Counter(
                                s.get("group") for s in mw_samples
                                if os.path.splitext(os.path.basename(s["path"]))[0] not in direct_mw))})

    # 20-25 missing targets
    missing_specs = [
        ("CASIA-v1plus", "CASIA v1+ / CASIA v1/v2 image tampering dataset",
         "missing; official portal down; third-party groundtruth masks available",
         "v1: 921 tampered/800 original (384x256); v2: 5123 tampered/7491 original (320-800px); splice/copy-move/retouch",
         "1990-2009 (v1 2009); v2 2013", "official forensics.idealtest.org offline; masks namtpham GitHub"),
        ("DSO-1", "DSO-1 (De Carvalho et al. 2013) splicing/illumination dataset",
         "missing; no standalone official page; distributed via aggregator/HiFi-IFDL",
         "100 tampered +100 authentic realistic splices with GT region annotations (illumination-consistent)",
         "2013", "no standalone official page; HiFi-IFDL/GitHub aggregator"),
        ("NIST16", "NIST16 / NC2016 Nimble Challenge tampering dataset",
         "missing; registration/license-gated NIST OpenMFC",
         "~560 tampered +564 authentic high-res images; splice/copy-move/removal; pixel masks",
         "2016", "mfc.nist.gov registration; DOI mds2-2410"),
        ("TGIF", "TGIF text-guided inpainting forgery dataset (WIFS 2024)",
         "missing; public GitHub repo (IDLabMedia/tgif-dataset)",
         "~75k fake images from MS-COCO val2017 real photos + objects text-guided inpainting; masks; SP/FR variants",
         "2024", "github.com/IDLabMedia/tgif-dataset; MS-COCO val2017"),
        ("TGIF2", "TGIF2 extended text-guided inpainting forgery dataset (2026)",
         "missing; public GitHub repo (IDLabMedia/tgif-dataset)",
         "~271k fake images from MS-COCO val2017 real photos; 6 generators incl SD2/SDXL/Firefly/FLUX1; SP & FR variants + masks",
         "2026 (arXiv 2603.28613)", "github.com/IDLabMedia/tgif-dataset; MS-COCO val2017"),
        ("SynthWildX", "SynthWildX in-the-wild AI image benchmark (GRIP-UNINA)",
         "missing; distributed as URL CSV (social images) not packaged images",
         "~500 real +~1.5k fake in-the-wild social images (3 commercial T2I generators); URL list; no masks",
         "2024", "github.com/grip-unina/ClipBased-SyntheticImageDetection/tree/main/data/synthwildx"),
    ]
    for did, name, status, cap, year, src in missing_specs:
        add(
            dataset_id=did, dataset_name=name, version_subset="not present locally",
            storage_path="(none)", disk_size_mb=0.0, status="missing",
            container_format="unknown", archive_or_files="0",
            image_files=0, unique_source_groups=0, real_R=0, fake_G=0, tamper_T=0,
            edit_E=0, paired_cases=0, mask_count=0,
            mask_type="unknown (missing)", edit_methods_generators=cap,
            content_summary="not available locally (see missing_datasets.csv)", resolution_formats="",
            splits="", release_year=year, truth_basis="not present",
            history_direct_overlap=0, sft_train_partition=0, isolated_remaining=0,
            isolation_note="absent on cloud storage (searched /root/autodl-tmp, worktrees, autodl-pub, caches)",
            recommended_use="see missing_datasets.csv acquisition class/substitute",
            probe_applicability="dataset-specific; not local", trufor_pim_applicability="not local",
            notes=f"source: {src}")

    # 21 derived evaluation assets (not independent raw inventory)
    eval_info = []
    for did, path, truth, loc in [
        ("pilot50 (derived)", DS / "pilot50", ROOT / "sft_data/pilot50_cross_domain_14171_20261222/manifests/truth_50.json", "cross80/derived"),
        ("eval30 (derived)", DS / "eval30", ROOT / "sft_data/eval30_standardized_14173_20261222/manifests/truth_30.json", "cross80/derived"),
        ("eval30_standardized (derived)", DS / "eval30_standardized", ROOT / "sft_data/eval30_standardized_14173_20261222/manifests/truth_30.json", "cross80/derived"),
        ("eval80_standardized (derived)", DS / "eval80_standardized", ROOT / "sft_data/eval80_standardized_14173_20261222/manifests/inputs.json", "derived"),
        ("eval260 (raw derived)", DS / "eval260", DS / "eval260_standardized/offline/truth.json", "eval260/derived"),
        ("eval260_standardized (derived)", DS / "eval260_standardized", DS / "eval260_standardized/offline/truth.json", "eval260/derived"),
    ]:
        t = J(truth, [])
        arr = t if isinstance(t, list) else (t.get("samples") or t.get("inputs") or [])
        n = len(arr) if arr else (len(os.listdir(path / "images")) if (path / "images").exists() else 0)
        eval_info.append({"dataset_id": did, "path": str(path), "n": n,
                          "disk_mb": du_mb(path),
                          "note": "derived evaluation asset; not new raw dataset; excluded from independent inventory counts"})
    # count masks in eval dirs
    details["derived_eval_assets"] = eval_info
    details["benchmark200_preview_zip"] = {
        "path": str(DS / "benchmark200_v2_preview.zip"),
        "disk_mb": du_mb(DS / "benchmark200_v2_preview.zip"),
        "n": 200, "note": "derived preview of history 200 (subset of eval260); not new raw inventory"}
    details["worktree_duplicates"] = {
        "note": "Worktrees contain duplicated copies/symlinks of AutoSplice_q95, GenImage_q95, mnw_div2k (and some links AutoSplice/Real/GenImage_Test/pilot50 to canonical). Counted once at canonical dataset/; do not double count.",
        "observed_worktrees": [str(p) for p in Path("/root/autodl-tmp").glob("innovation_project*")],
    }
    details["shared_public_storage"] = {
        "note": "Read-only shared /root/autodl-pub sets exist (COCO2017, COCO14, DIV2K, ImageNet, CelebA etc); they are generic base pools, not project evaluation datasets. CoCoGlide uses COCO val2017 and MNW uses DIV2K_valid_HR; avoid double counting COCO/DIV2K bases.",
        "paths": ["/root/autodl-pub/COCO2017", "/root/autodl-pub/COCO14",
                  "/root/autodl-pub/DIV2K", "/root/autodl-pub/ImageNet",
                  "/root/autodl-pub/CelebA"],
    }
    return rows, details


def write_inventory(rows, details):
    fields = list(rows[0].keys())
    with open(EXP / "inventory.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(r[k], ensure_ascii=False)
                            if isinstance(r[k], (dict, list)) else r[k])
                        for k in fields})
    jwrite("inventory.json", {
        "schema": "benchmark2000_inventory_14200_1/1",
        "created_at": NOW,
        "root": str(ROOT),
        "note": "Counts from actual cloud filesystem/archives; missing target datasets listed with status=missing. Raw datasets and large preview assets are not committed to git.",
        "rows": rows,
        "details": details,
    })
    return fields


def main():
    hist = compute_history_usage()
    rows, details = build_inventory(hist)
    fields = write_inventory(rows, details)
    # save isolation summary
    iso = {
        "schema": "benchmark2000_isolation_14200_1/1",
        "created_at": NOW,
        "definitions": {
            "direct_history_overlap": "Union of explicit historical evaluation manifests (orig60, history200, pilot50, eval30, eval260), sft_data manifest/truth/samples/inputs/plan files, MNW eval_plan, and GenImage official usage audit known_use flags.",
            "sft_train_partition": "split_v2 train sources for GenImage (8332) / sft_candidates split train bases for AutoSplice (1956); kept separate from direct overlap.",
            "isolated_remaining": "Inventory source groups minus direct overlap minus SFT train partition (see per-dataset breakdown; for GenImage also val/test/holdout partition caveats).",
            "source_group": "Dataset-specific base/source unit (GenImage source_id, AutoSplice base, FakeFlickr source_id, MNW filename, FFHQ id, etc.).",
        },
        "manifest_files_scanned": hist["manifest_files_scanned"],
        "explicit_eval_sources": {k: len(v) for k, v in hist["eval_explicit"].items()},
        "direct_overlap_sources": {k: len(v) for k, v in hist["direct"].items()},
        "genimage_audit": {
            "known_use": len(hist["genimage_audit_known_use"]),
            "old_split": {k: len(v) for k, v in hist["genimage_old_split"].items()},
            "no_known_use": 8024,
            "note": "Official g8_audit JSON: 976 known-use, 8024 no_known_use; all 9000 = old_split 8902 + calibration holdout 98. Remaining after direct+train split = 256 (old_split test no_known_use: 136 fake +120 real). Full old partition exclusion leaves 0.",
        },
        "sft_partition": {k: {kk: len(vv) for kk, vv in v.items()}
                          for k, v in collections.defaultdict(dict).items()} or {
            "GenImage": {"sft_candidates_train": len(hist["sft_train_split"].get("GenImage", set())),
                         "sft_candidates_val_test": len(hist["sft_val_split"].get("GenImage", set())),
                         "all_candidate_pool": len(hist["sft_all_candidate"].get("GenImage", set()))},
            "AutoSplice": {"sft_candidates_train": len(hist["sft_train_split"].get("AutoSplice", set())),
                           "sft_candidates_val": len(hist["sft_val_split"].get("AutoSplice", set())),
                           "all_candidate_pool": len(hist["sft_all_candidate"].get("AutoSplice", set()))},
        },
        "per_dataset": {r["dataset_id"]: {
            "image_files_or_records": r["image_files"],
            "unique_source_groups": r["unique_source_groups"],
            "truth_valid_pairs": r["paired_cases"],
            "real_R": r["real_R"], "fake_G": r["fake_G"],
            "tamper_T": r["tamper_T"], "edit_E": r["edit_E"],
            "mask_count": r["mask_count"], "mask_type": r["mask_type"],
            "history_direct_overlap": r["history_direct_overlap"],
            "sft_train_partition": r["sft_train_partition"],
            "isolated_remaining": r["isolated_remaining"],
            "isolated_breakdown": r.get("isolated_breakdown", {}),
            "isolation_note": r["isolation_note"],
        } for r in rows},
        "cross_dataset_source_relationships": [
            {"type": "RAISE shared base", "datasets": ["Synthbuster/real_RAISE_1k", "Korus"],
             "count": 12, "note": "12 RAISE stems occur in Korus pristine (Nikon D90/D7000) and Synthbuster real_RAISE_1k; 63 Synthbuster fake stems do not overlap Korus. Avoid reusing same RAISE base across datasets."},
            {"type": "FakeFlickr shared source_id", "datasets": ["FakeFlickr"],
             "count": 1000, "note": "Each source_id has real, real_rescaled, flux_1_dev, sd_3_5_large + 2 T edits + 4 E edits; 6000 pairing rows; source groups must be disjoint across modules; 3000 masks shared by 2 editors per base."},
            {"type": "FFHQ shared base", "datasets": ["FFHQ-FM-GAN", "FFHQ-FM-Diffusion"],
             "count": 354, "note": "354 FFHQ source IDs shared between GAN and Diffusion archives; avoid selecting same FFHQ id across variants/modules; GAN pristine masks absent, Diffusion pristine masks zero."},
            {"type": "AutoSplice base variants", "datasets": ["AutoSplice"],
             "count": 1710, "note": "2273 authentic bases; 1710 bases have 1-3 forged variants (3621 variants) sharing one mask/caption; Forged_JPEG75/90/100 are copies of same 3621 images; count base once."},
            {"type": "GenImage shared real pool", "datasets": ["GenImage"],
             "count": 1000, "note": "Same 1000 Real images serve all 8 generator groups; Real_q95 duplicate derivative; one duplicate fake source excluded from split manifest."},
            {"type": "AIForge paired authentic/forged/dual duplicate", "datasets": ["AIForge-Doc-v2"],
             "count": 3066, "note": "3066 forged/authentic/masks paired by id; 6 test pages duplicate training pages flagged; 3035 page_group for 3066 specs; choose page_group disjoint."},
            {"type": "CoCoGlide vs public COCO val2017", "datasets": ["CoCoGlide", "/root/autodl-pub/COCO2017"],
             "count": 512, "note": "CoCoGlide real/fake/mask derive from COCO val2017 image IDs; public COCO2017 archive on /root/autodl-pub contains same base photos; do not also draw those COCO IDs as independent Real."},
            {"type": "MNW vs DIV2K", "datasets": ["MNW", "/root/autodl-pub/DIV2K"],
             "count": 100, "note": "MNW Real group is DIV2K_valid_HR 100; public DIV2K contains same images; Real reused across four fake groups."},
            {"type": "Korus pristine/tampered GT", "datasets": ["Korus"],
             "count": 220, "note": "Same stems for pristine/tampered/ground-truth per camera; 220 pairs; 4 cameras x55; 12 RAISE overlap with Synthbuster."},
            {"type": "Worktree duplicates", "datasets": ["GenImage_q95", "AutoSplice_q95", "mnw_div2k"],
             "count": 12, "note": "Duplicated copies/symlinks across worktrees; count canonical dataset/ only; do not double count."},
        ],
        "near_duplicate_and_source_risks": [
            "Chameleon 26033 and WildRF 5613 have no source IDs/perceptual hash index; cross-dataset near duplicates with other web/Flickr/Unsplash pools not yet computed; need pHash sample in §14.200.2.",
            "AIGI-Bench local 112 images: real/fake content matching unverified; small subset of official benchmark; visual check needed.",
            "Columbia spliced images may share authentic-source components; no explicit base mapping; edgemask is lossy 4-color region not binary mask.",
            "FFHQ-FM GAN/Diffusion share 354 FFHQ IDs; must deduplicate by FFHQ source id across variants.",
            "AutoSplice q95/raw and JPEG75/90/100 variants duplicate identical sources; count base once.",
            "eval260/pilot50/eval30/eval80/benchmark200 preview and worktree copies are derived/replicated; excluded from independent inventory counts.",
            "No full pHash recomputation performed (per task scope); only source IDs/hashes/manifests used for isolation.",
        ],
    }
    jwrite("isolation_summary.json", iso)
    print("inventory rows", len(rows), "fields", len(fields))
    for r in rows:
        if r["dataset_id"] in ("GenImage", "AutoSplice", "FakeFlickr", "Korus", "IMD2020",
                               "CoCoGlide", "OpenForensics", "FFHQ-FM-GAN",
                               "FFHQ-FM-Diffusion", "AIForge-Doc-v2", "DocTamper",
                               "Chameleon", "WildRF", "AIGI-Bench", "Synthbuster",
                               "EditBench-generated", "MNW", "CORD", "Columbia",
                               "COVERAGE"):
            print(f"{r['dataset_id']}: files={r['image_files']} groups={r['unique_source_groups']} R/G/T/E={r['real_R']}/{r['fake_G']}/{r['tamper_T']}/{r['edit_E']} masks={r['mask_count']} direct={r['history_direct_overlap']} sft={r['sft_train_partition']} rem={r['isolated_remaining']}")


if __name__ == "__main__":
    main()
