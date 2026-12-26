#!/usr/bin/env python3
"""Collect historical image references (raw/std/derived/SFT/candidate/trajectories/LoRA)
for §14.200.2 isolation and near-duplicate screening.  Read-only."""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_14200_2 import ROOT, DS, EXP, WORK, jload, jwrite, status_now
from source_io_14200_2 import get_tar_index, get_lmdb_env

IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".jfif")
entries = {}
counts = {}


def add_file(path, dataset=None, source_id=None, group="", extra=None):
    p = Path(path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists() or not p.is_file() or p.stat().st_size == 0:
        return False
    key = f"file:{p}"
    if key not in entries:
        entries[key] = {"kind": "file", "path": str(p), "dataset": dataset or "",
                        "source_id": str(source_id or ""), "group": group,
                        "extra": extra or {}}
        counts[group] = counts.get(group, 0) + 1
    return True


def add_desc(desc, dataset=None, source_id=None, group="", extra=None):
    key = "desc:" + json.dumps(desc, sort_keys=True, ensure_ascii=False)
    if key not in entries:
        entries[key] = {"kind": "desc", "desc": desc, "dataset": dataset or "",
                        "source_id": str(source_id or ""), "group": group,
                        "extra": extra or {}}
        counts[group] = counts.get(group, 0) + 1


def walk_paths(o, group, out, depth=0):
    if depth > 8:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str) and k in (
                    "path", "image_path", "source_image", "source_path",
                    "original_path", "image", "file", "q95_path",
                    "raw_reference_path", "raw_edited_path",
                    "jpeg_reference_path", "jpeg_edited_path"):
                if v.lower().endswith(IMG_EXT) and (v.startswith("/") or "/" in v):
                    out.add(v)
            elif isinstance(v, (dict, list)):
                walk_paths(v, group, out, depth + 1)
    elif isinstance(o, list):
        for x in o:
            walk_paths(x, group, out, depth + 1)


def main() -> int:
    # 1 explicit eval manifests
    for p, grp in [
        (ROOT / "sft_data/full_regression_14199_3_20261225/manifests/orig60/samples_60.json", "eval_orig60"),
        (ROOT / "sft_data/five_dataset_200_20261208/samples_200.json", "eval_history200"),
    ]:
        d = jload(p)
        for s in (d.get("samples") or []):
            add_file(s.get("path"), s.get("dataset"), s.get("source_id"), grp,
                     {"sample_id": s.get("sample_id")})
    for p, base, grp in [
        (ROOT / "sft_data/pilot50_cross_domain_14171_20261222/manifests/truth_50.json",
         DS / "pilot50/images", "eval_pilot50"),
        (ROOT / "sft_data/eval30_standardized_14173_20261222/manifests/truth_30.json",
         DS / "eval30_standardized/images", "eval_eval30"),
    ]:
        for t in jload(p):
            add_file(base / f"{t['sample_id']}.jpg", t.get("dataset"), t.get("source_id"), grp,
                     {"sample_id": t.get("sample_id")})
    raw_in = jload(DS / "eval260/inputs.json")
    raw_truth = jload(DS / "eval260/offline/truth.json")
    for inp, t in zip(raw_in, raw_truth):
        add_file(DS / "eval260" / inp["image"], t.get("dataset"), t.get("source_id"),
                 "eval_eval260_raw", {"sample_id": t.get("sample_id")})
        add_file(DS / "eval260_standardized/images" / f"{t['sample_id']}.jpg",
                 t.get("dataset"), t.get("source_id"), "eval_eval260_std",
                 {"sample_id": t.get("sample_id")})
    # 2 MNW eval_plan
    mp = jload(DS / "mnw_div2k/eval_plan.json", {}) or {}
    for g, arr in (mp.get("groups") or {}).items():
        for s in arr or []:
            if s.get("path"):
                add_file(DS / "mnw_div2k" / s["path"], "MNW",
                         os.path.splitext(os.path.basename(s["path"]))[0],
                         "mnw_eval_plan")
    # 3 GenImage split_v2 + audit known use
    sv = jload(ROOT / "sft_data/split_v2.json").get("sources", {})
    for k, v in sv.items():
        add_file(v.get("path"), "GenImage", k, "sft_split_v2_all",
                 {"split": v.get("split")})
    aud = jload(ROOT / "sft_data/g8_audit/genimage_usage_history_20261102.json", {})
    for r in aud.get("sources", []):
        sid = r["source_id"]
        key = ("Real/" + sid[5:]) if sid.startswith("Real/") else sid.split("/")[-1]
        if not r.get("no_known_use"):
            add_file(r.get("q95_path") or r.get("source_path"), "GenImage", key,
                     "genimage_audit_known_use",
                     {"usage_flags": r.get("usage_flags"), "usage_roles": r.get("usage_roles")})
    # 4 AutoSplice q95 all files (candidate pool contains almost all bases)
    for sub in ("Authentic", "Forged_JPEG100"):
        d = DS / "AutoSplice_q95" / sub
        if d.exists():
            for p in d.iterdir():
                if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    m = re.match(r"(\d+)", p.stem)
                    add_file(p, "AutoSplice", m.group(1) if m else p.stem,
                             "autosplice_q95_all")
    # 5 other direct history datasets from §14.200.1 history cache
    hist = jload(WORK / "history_usage.json")
    direct = {k: set(v) for k, v in hist["direct"].items()}
    # Columbia
    cmap = {}
    for sub in ("4cam_auth", "4cam_splc"):
        for p in (DS / "Columbia/raw" / sub).iterdir():
            if p.is_file() and p.suffix.lower() in (".tif", ".tiff"):
                cmap[p.stem] = p
    for sid in direct.get("Columbia", set()):
        if sid in cmap:
            add_file(cmap[sid], "Columbia", sid, "history_direct_other")
    # COVERAGE
    for sid in direct.get("COVERAGE", set()):
        for name in (f"{sid}.tif", f"{sid}t.tif"):
            add_file(DS / "COVERAGE/image" / name, "COVERAGE", sid, "history_direct_other")
    # EditBench
    eb = ROOT / "sft_data/editbench_generated_20261130"
    for r in csv.DictReader(open(eb / "sources.csv", newline="", encoding="utf-8")):
        if r["sample_id"] in direct.get("EditBench", set()):
            for k in ("raw_reference_path", "raw_edited_path", "jpeg_reference_path", "jpeg_edited_path"):
                add_file(r.get(k), "EditBench", r["sample_id"], "history_direct_other")
    # FakeFlickr
    ffrows = list(csv.DictReader(open(
        DS / "FakeFlickr/pairs_real_rescaled-flux_1_dev-sd_3_5_large_flux_fill-sdxl_inpaint.csv",
        newline="", encoding="utf-8")))
    ff_by = {}
    for r in ffrows:
        rr = {k.lstrip("\ufeff"): v for k, v in r.items()}
        ff_by.setdefault(str(rr["source_id"]), []).append(rr)
    tar_idx = {}

    def tdesc(tar_rel, member, ds, sid):
        idx = tar_idx.get(tar_rel)
        if idx is None:
            idx = get_tar_index(str(DS / "FakeFlickr" / tar_rel))
            tar_idx[tar_rel] = idx
        if member not in idx:
            cand = [k for k in idx if Path(k).name == Path(member).name]
            if len(cand) == 1:
                member = cand[0]
            else:
                return False
        d = dict(idx[member]); d["kind"] = "tar"
        add_desc(d, ds, sid, "history_direct_other")
        return True
    for sid in direct.get("FakeFlickr", set()):
        for rr in ff_by.get(str(sid), []):
            for tk, mk in (("original_tar", "original_member"),
                           ("base_tar", "base_member"),
                           ("edit_tar", "edit_member")):
                if rr.get(tk) and rr.get(mk):
                    tdesc(rr[tk], rr[mk], "FakeFlickr", sid)
    # FFHQ GAN
    zgan = DS / "FFHQ-FM/test_jpg.zip"
    for r in csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_v0.csv", newline="", encoding="utf-8-sig")):
        m = re.match(r"(\d+)", r["FILENAME"])
        sid = str(int(m.group(1))) if m else Path(r["FILENAME"]).stem
        if sid in direct.get("FFHQ-FM-GAN", set()):
            add_desc({"kind": "zip", "zip": str(zgan), "member": r["PATH"]},
                     "FFHQ-FM-GAN", sid, "history_direct_other")
    zdm = DS / "FFHQ-FM/test_jpg_dm.zip"
    for r in csv.DictReader(open(DS / "FFHQ-FM/Test_jpg_dm_v0.csv", newline="", encoding="utf-8-sig")):
        m = re.match(r"(\d+)", r["REF_FILENAME"])
        sid = str(int(m.group(1))) if m else Path(r["REF_FILENAME"]).stem
        if sid in direct.get("FFHQ-FM-Diffusion", set()):
            member = f"test_jpg_dm/{r['FILENAME']}"
            add_desc({"kind": "zip", "zip": str(zdm), "member": member},
                     "FFHQ-FM-Diffusion", sid, "history_direct_other")
    # AIForge
    zai = DS / "AIForge/AIForge-Doc-v2.0.2.zip"
    z = __import__("zipfile").ZipFile(zai)
    meta_lines = z.read("AIForge-Doc-v2.0.2/metadata.jsonl").decode().splitlines()
    for line in meta_lines:
        if not line.strip():
            continue
        r = json.loads(line)
        iid = str(r.get("image_id", ""))
        if iid in direct.get("AIForge-Doc-v2", set()):
            prefix = "AIForge-Doc-v2.0.2/"
            add_desc({"kind": "zip", "zip": str(zai), "member": prefix + r["image"]},
                     "AIForge-Doc-v2", iid, "history_direct_other")
            add_desc({"kind": "zip", "zip": str(zai),
                      "member": prefix + r["image"].replace("/images/", "/authentic/")},
                     "AIForge-Doc-v2", iid, "history_direct_other")
    # DocTamper
    for sid in direct.get("DocTamper", set()):
        m = re.match(r"(FCD|SCD|Testing)_(\d+)", sid)
        if not m:
            continue
        split, idx = m.group(1), int(m.group(2))
        add_desc({"kind": "lmdb", "path": str(DS / f"DocTamper/{split}"),
                  "key": f"image-{idx:09d}"}, "DocTamper", sid, "history_direct_other")
    # OpenForensics
    for sid in direct.get("OpenForensics", set()):
        add_desc({"kind": "zip", "zip": str(DS / "OpenForensics/Val.zip"),
                  "member": f"Val/{Path(sid).name}"}, "OpenForensics", Path(sid).stem,
                 "history_direct_other")
    # 5b explicit Columbia derived dev sets and EditBench verification-5
    for d in ["sft_data/columbia_uncompressed_20261201", "sft_data/columbia_b7_20261202"]:
        mp = ROOT / d / "manifest.json"
        if mp.exists():
            m = jload(mp)
            for sm in m.get("samples", []):
                st = sm.get("stem") or (sm.get("sample_id", "").split("__")[-2]
                                       if "__" in sm.get("sample_id", "") else None)
                if not st and sm.get("raw_path"):
                    st = Path(sm["raw_path"]).stem
                for k in ("q95_path", "raw_path"):
                    if sm.get(k):
                        add_file(sm[k], "Columbia", st, "columbia_dev")
                qdir = ROOT / d / "inputs_q95"
                # also q95_dir filenames handled via manifest q95_path; extra inputs:
            if (ROOT / d / "inputs_q95").is_dir():
                for f in os.listdir(ROOT / d / "inputs_q95"):
                    if f.lower().endswith(".jpg"):
                        add_file(ROOT / d / "inputs_q95" / f, "Columbia",
                                 f.rsplit(".", 1)[0].split("__")[0], "columbia_dev")
    ev = ROOT / "sft_data/editbench_verification_20261128"
    if (ev / "analysis/trufor/inputs").is_dir():
        for f in sorted(os.listdir(ev / "analysis/trufor/inputs")):
            if "__edited.jpg" in f or "__original.jpg" in f:
                sid = f.split("__")[0]
                add_file(ev / "analysis/trufor/inputs" / f, "EditBench", sid,
                         "editbench_verification_processed")
    # 6 SFT trial/LoRA/manifests path scan
    scan_files = [
        ROOT / "sft_data/sft_trial_20261130/manifest.json",
        ROOT / "sft_data/lora_small_20261128/run_manifest.json",
        ROOT / "sft_data/sft_first_tool_20261201/manifest.json",
        ROOT / "sft_data/sft_deep_local_20261202/manifest.json",
        ROOT / "sft_data/sft_candidates_20261127/manifest.json",
    ]
    for fp in scan_files:
        if fp.exists():
            found = set()
            walk_paths(jload(fp), "sft_manifest", found)
            for ps in found:
                # paths may be relative to ROOT or to sft_data
                if not add_file(ps, None, None, "sft_manifest"):
                    add_file(ROOT / "sft_data" / ps, None, None, "sft_manifest")
    # scan all sft_data manifest-like json for any extra image paths
    pat = re.compile(r"(manifest|truth|samples|inputs|plan|validation_manifest).*\.json$", re.I)
    scanned = 0
    for dp, dn, fs in os.walk(ROOT / "sft_data"):
        if any(x in dp for x in ("/analysis", "/records", "/traces", "/review",
                                 "/previews", "/benchmark2000_selection_14200_2_20261226",
                                 "/benchmark2000_inventory_14200_1_20261226",
                                 "/final_base_freeze_14199_10_20261226",
                                 "/eval260_version_selection_14199_7",
                                 "/eval260_version_selection_14199_8_20261226")):
            continue
        for f in fs:
            if not pat.search(f):
                continue
            p = Path(dp) / f
            try:
                if p.stat().st_size > 12 * 1024 * 1024:
                    continue
                d = jload(p)
            except Exception:
                continue
            scanned += 1
            found = set()
            walk_paths(d, "sft_manifest_scan", found)
            for ps in found:
                pnorm = str(ps)
                if ("/sft_data/editbench_generated_20261130/" in pnorm
                        or pnorm.startswith("sft_data/editbench_generated_20261130/")
                        or "/sft_data/editbench_verification_20261128/" in pnorm
                        or pnorm.startswith("sft_data/editbench_verification_20261128/")):
                    continue
                if not add_file(ps, None, None, "sft_manifest_scan"):
                    add_file(ROOT / "sft_data" / ps, None, None, "sft_manifest_scan")
    out = {"schema": "history_refs_14200_2/1", "created_at": status_now(),
           "n_entries": len(entries), "counts_by_group": counts,
           "manifests_scanned": scanned, "entries": list(entries.values())}
    jwrite(WORK / "history_refs.json", out)
    print(json.dumps({"n_entries": len(entries), "counts_by_group": counts,
                      "manifests_scanned": scanned}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
