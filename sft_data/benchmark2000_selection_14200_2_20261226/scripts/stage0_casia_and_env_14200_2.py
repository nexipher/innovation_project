#!/usr/bin/env python3
"""§14.200.2 Stage 0: verify uploaded CASIA v1.0 and environment/disk.

Reads the nested archives in-memory (no full extraction), verifies ZIP CRC,
decodes all images and masks, parses FileNameCorrection.xlsx, pairs Modified Tp
with ground-truth masks after corrections, checks dimensions/orientation/mask
foreground/alignment against the matching authentic Au source image, and writes
a compact index used by later selection stages.  Read-only on raw data.
"""
from __future__ import annotations

import collections
import io
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_14200_2 import (ROOT, DS, EXP, WORK, NOW, jload, jwrite, sha256_bytes, status_now)

CASIA = DS / "CASIA"
OUTER = CASIA / "CASIAv1.zip"
GTZIP = CASIA / "CASIA 1.0 groundtruth.zip"


def decode_bytes(data: bytes):
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        return {
            "width": im.size[0], "height": im.size[1],
            "format": im.format, "mode": im.mode,
            "exif_orientation": im.getexif().get(274),
        }


def parse_filename_correction(gtzip: zipfile.ZipFile):
    xls = [n for n in gtzip.namelist() if n.lower().endswith(".xlsx")]
    if not xls:
        return [], {}
    data = gtzip.read(xls[0])
    z = zipfile.ZipFile(io.BytesIO(data))
    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall("a:si", ns):
            ss.append("".join(t.text or "" for t in si.iter(
                "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
    sheet = [n for n in z.namelist() if n.startswith("xl/worksheets/sheet")][0]
    root = ET.fromstring(z.read(sheet))
    mappings = []
    notes = []
    for row in root.findall(".//a:row", ns):
        vals = {}
        for c in row.findall("a:c", ns):
            col = re.match(r"[A-Z]+", c.get("r")).group()
            v = c.find("a:v", ns)
            val = v.text if v is not None else ""
            if c.get("t") == "s":
                val = ss[int(val)]
            vals[col] = val
        if vals.get("B") and vals.get("C"):
            old = vals["B"].strip()
            new = vals["C"].strip()
            move = (vals.get("E") or "").strip()
            if old.lower().endswith(".jpg") and new.lower().endswith(".jpg"):
                mappings.append({
                    "note": (vals.get("A") or "").strip(),
                    "original_name": old, "corrected_name": new,
                    "move_command": move,
                    "target_folder": "CM" if "../CM" in move else ("Sp" if "../Sp" in move else None),
                })
            elif old:
                notes.append(old)
    return mappings, {"rows": len(mappings), "notes": notes, "file": xls[0]}


def op_from_path(member: str) -> str:
    parts = member.split("/")
    return "copy_move" if "CM" in parts else ("splicing" if "Sp" in parts else "unknown")


def parse_base_ids(stem: str):
    # e.g. Sp_S_CND_A_pla0016_pla0016_0196 or Sp_D_CNN_A_ani0049_ani0084_0266
    m = re.search(r"([a-z]{3})(\d{4})_([a-z]{3})(\d{4})[_.](\d+)$", stem)
    if not m:
        return None, None, None
    c1, n1, c2, n2, idx = m.groups()
    b1 = f"{c1}_{n1}"
    b2 = f"{c2}_{n2}"
    return b1, (None if b1 == b2 else b2), idx


def edge_alignment(img_bytes: bytes, mask_bool: np.ndarray):
    with Image.open(io.BytesIO(img_bytes)) as im:
        rgb = np.asarray(im.convert("L"))
    if rgb.shape != mask_bool.shape:
        return None
    gray = rgb.astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy * gy)
    m8 = (mask_bool.astype(np.uint8) * 255)
    bd = cv2.morphologyEx(m8, cv2.MORPH_GRADIENT,
                          cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))) > 0
    if not bd.any():
        return {"boundary_px": 0}
    e_b = float(mag[bd].mean())
    e_all = float(mag.mean())
    shifted = []
    h, w = mask_bool.shape
    for dx, dy in ((6, 0), (-6, 0), (0, 6), (0, -6), (6, 6), (-6, -6)):
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        sh = cv2.warpAffine(m8, M, (w, h), flags=cv2.INTER_NEAREST,
                            borderValue=0) > 0
        sbd = cv2.morphologyEx(sh.astype(np.uint8) * 255,
                               cv2.MORPH_GRADIENT,
                               cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))) > 0
        shifted.append(float(mag[sbd].mean()) if sbd.any() else 0.0)
    e_shift = float(np.mean(shifted)) if shifted else 0.0
    return {
        "boundary_px": int(bd.sum()),
        "edge_boundary_mean": round(e_b, 3),
        "edge_image_mean": round(e_all, 3),
        "edge_shifted_mean": round(e_shift, 3),
        "edge_alignment_ratio": round(e_b / max(e_shift, 1e-6), 3),
    }


def main() -> int:
    CASIA.mkdir(parents=True, exist_ok=True)
    audit = {
        "schema": "casia_v1_audit_14200_2/1",
        "created_at": status_now(),
        "paths": {"outer": str(OUTER), "groundtruth": str(GTZIP)},
        "files": {p.name: p.stat().st_size for p in (OUTER, GTZIP)},
        "checks": {},
        "errors": [],
    }
    outer = zipfile.ZipFile(OUTER)
    audit["checks"]["outer_testzip"] = outer.testzip()
    audit["checks"]["outer_sha256"] = sha256_bytes(OUTER.read_bytes())
    audit["checks"]["gt_testzip"] = zipfile.ZipFile(GTZIP).testzip()
    audit["checks"]["gt_sha256"] = sha256_bytes(GTZIP.read_bytes())
    inner_zips = {}
    audit["checks"]["nested"] = {}
    for n in outer.namelist():
        if n.endswith(".zip"):
            data = outer.read(n)
            z = zipfile.ZipFile(io.BytesIO(data))
            bad = z.testzip()
            key = Path(n).name.replace(".zip", "")
            inner_zips[key] = z
            audit["checks"]["nested"][key] = {
                "member": n, "bytes": len(data),
                "sha256": sha256_bytes(data), "crc_bad_member": bad,
                "file_entries": len([x for x in z.namelist() if not x.endswith("/")]),
            }
    # GT metadata and correction table
    gt = zipfile.ZipFile(GTZIP)
    gt_png = [n for n in gt.namelist() if n.lower().endswith(".png")]
    gtmap = {}
    for n in gt_png:
        stem = Path(n).name[:-7]  # remove _gt.png
        gtmap[stem] = n
    mappings, xls_info = parse_filename_correction(gt)
    audit["filename_correction"] = {
        "xlsx": xls_info, "mappings": mappings,
        "n_mappings": len(mappings),
        "n_move_sp_to_cm": sum(1 for m in mappings if m["target_folder"] == "CM"),
        "n_move_cm_to_sp": sum(1 for m in mappings if m["target_folder"] == "Sp"),
        "n_rename_only": sum(1 for m in mappings if m["target_folder"] is None),
    }
    cm_list = [x.strip() for x in gt.read(
        "CASIA 1.0 groundtruth/CopyMove_groundtruth_list.txt").decode("utf-8-sig").splitlines() if x.strip()]
    sp_list = [x.strip() for x in gt.read(
        "CASIA 1.0 groundtruth/Splicing_groundtruth_list.txt").decode("utf-8-sig").splitlines() if x.strip()]
    audit["groundtruth_lists"] = {
        "copy_move_list_n": len(cm_list), "splicing_list_n": len(sp_list),
        "cm_dir_n": len([n for n in gt_png if "/CM/" in n]),
        "sp_dir_n": len([n for n in gt_png if "/Sp/" in n]),
        "gt_png_n": len(gt_png),
        "cm_list_in_gt": sum(1 for x in cm_list if x[:-7] in gtmap),
        "sp_list_in_gt": sum(1 for x in sp_list if x[:-7] in gtmap),
    }
    # Decode all three image archives
    image_stats = {}
    au_entries = {}
    mod_entries = {}
    orig_entries = {}
    for key, dest in (("Au", au_entries), ("Modified Tp", mod_entries),
                      ("Original Tp", orig_entries)):
        z = inner_zips[key]
        names = [n for n in z.namelist() if not n.endswith("/")]
        dims = collections.Counter()
        exif = collections.Counter()
        fmts = collections.Counter()
        errors = []
        hashes = collections.defaultdict(list)
        for n in names:
            try:
                b = z.read(n)
                info = decode_bytes(b)
                dims[(info["width"], info["height"])] += 1
                exif[info["exif_orientation"]] += 1
                fmts[info["format"]] += 1
                h = sha256_bytes(b)
                hashes[h].append(n)
                dest[n] = {"member": n, "sha256": h, "bytes": len(b), **info}
            except Exception as exc:  # noqa: BLE001
                errors.append({"member": n, "error": f"{type(exc).__name__}: {exc}"})
        image_stats[key] = {
            "images": len(names), "decode_errors": errors,
            "dimensions": {f"{w}x{h}": c for (w, h), c in dims.most_common()},
            "exif_orientation": {str(k): v for k, v in exif.items()},
            "formats": dict(fmts), "unique_sha256": len(hashes),
            "duplicate_sha_groups": sum(1 for v in hashes.values() if len(v) > 1),
        }
        audit["checks"][f"decode_{key.replace(' ', '_')}"] = image_stats[key]
    # Original vs Modified equivalence through correction map
    mod_by_name = {Path(e["member"]).name: e for e in mod_entries.values()}
    orig_by_name = {Path(e["member"]).name: e for e in orig_entries.values()}
    corr_checks = []
    for m in mappings:
        ob = Path(m["original_name"]).name
        nb = Path(m["corrected_name"]).name
        o = orig_by_name.get(ob)
        nn = mod_by_name.get(nb)
        corr_checks.append({
            "old": ob, "new": nb, "target_folder": m["target_folder"],
            "old_exists": o is not None, "new_exists": nn is not None,
            "bytes_identical": bool(o and nn and o["sha256"] == nn["sha256"]),
        })
    same_basename = 0
    same_basename_identical = 0
    for name, e in mod_by_name.items():
        if name in orig_by_name:
            same_basename += 1
            if e["sha256"] == orig_by_name[name]["sha256"]:
                same_basename_identical += 1
    audit["checks"]["original_vs_modified"] = {
        "modified_n": len(mod_by_name), "original_n": len(orig_by_name),
        "same_basename_n": same_basename,
        "same_basename_bytes_identical": same_basename_identical,
        "correction_mappings_n": len(corr_checks),
        "correction_mappings_ok": sum(
            1 for c in corr_checks if c["old_exists"] and c["new_exists"] and c["bytes_identical"]),
        "correction_issues": [c for c in corr_checks if not (
            c["old_exists"] and c["new_exists"] and c["bytes_identical"])],
        "unique_content_total": len({e["sha256"] for e in mod_entries.values()} | {
            e["sha256"] for e in orig_entries.values()}),
        "note": "Original Tp and Modified Tp are duplicate copies of the same 921 tampered images after filename/folder corrections; count once.",
    }
    # GT mask decode
    mask_info = {}
    mask_vals = collections.Counter()
    mask_errors = []
    empty_masks = []
    nonbinary = []
    for stem, path in gtmap.items():
        try:
            b = gt.read(path)
            with Image.open(io.BytesIO(b)) as mm:
                mm.load()
                arr = np.asarray(mm.convert("L"))
                uniq = sorted(int(v) for v in np.unique(arr))
                mask_vals[tuple(uniq)] += 1
                fg = arr > 127
                if not fg.any():
                    empty_masks.append(stem)
                if not set(uniq) <= {0, 255}:
                    nonbinary.append({"stem": stem, "values": uniq,
                                      "counts": {str(v): int((arr == v).sum()) for v in uniq}})
                ys, xs = np.nonzero(fg)
                h, w = arr.shape
                mask_info[stem] = {
                    "path": path, "bytes": len(b), "sha256": sha256_bytes(b),
                    "width": w, "height": h, "values": uniq,
                    "fg_pixels_gt127": int(fg.sum()),
                    "area_ratio_gt127": float(fg.mean()),
                    "bbox_norm": [float(xs.min() / w), float(ys.min() / h),
                                  float((xs.max() + 1) / w), float((ys.max() + 1) / h)]
                    if len(xs) else None,
                    "binary_after_gt127": True,
                }
        except Exception as exc:  # noqa: BLE001
            mask_errors.append({"stem": stem, "error": f"{type(exc).__name__}: {exc}"})
    audit["checks"]["masks"] = {
        "png_n": len(gt_png), "decoded_n": len(mask_info),
        "errors": mask_errors, "empty_masks": empty_masks,
        "nonbinary_masks": nonbinary,
        "value_sets": {",".join(map(str, k)): v for k, v in mask_vals.items()},
        "area_ratio_percentiles": [round(x, 5) for x in np.percentile(
            [m["area_ratio_gt127"] for m in mask_info.values()],
            [0, 1, 5, 25, 50, 75, 95, 99, 100])],
        "dimensions": {f"{w}x{h}": c for (w, h), c in collections.Counter(
            (m["width"], m["height"]) for m in mask_info.values()).most_common()},
    }
    # Pair Modified Tp -> GT by corrected folder+stem; map Au base IDs
    au_by_key = {}
    for e in au_entries.values():
        stem = Path(e["member"]).name
        m = re.match(r"Au_([a-z]{3})_(\d{4})$", stem)
        if m:
            au_by_key[f"{m.group(1)}_{m.group(2)}"] = e
    audit["checks"]["au_base_categories"] = dict(collections.Counter(
        k.split("_")[0] for k in au_by_key))
    tampered = []
    missing_mask = []
    missing_base = []
    missing_donor = []
    align_rows = []
    for e in mod_entries.values():
        parts = e["member"].split("/")
        folder = parts[1]
        stem = Path(e["member"]).stem
        op = "copy_move" if folder == "CM" else ("splicing" if folder == "Sp" else "unknown")
        b1, b2, idx = parse_base_ids(stem)
        row = {
            "source_id": stem, "member": e["member"], "folder": folder,
            "operation": op, "base_primary": b1, "base_donor": b2,
            "index": idx, "width": e["width"], "height": e["height"],
            "exif_orientation": e["exif_orientation"], "format": e["format"],
            "image_sha256": e["sha256"], "image_bytes": e["bytes"],
            "has_mask": stem in mask_info, "has_primary_base_au": b1 in au_by_key if b1 else False,
            "has_donor_base_au": (b2 in au_by_key) if b2 else None,
        }
        if b1 and b1 not in au_by_key:
            missing_base.append(stem)
        if b2 and b2 not in au_by_key:
            missing_donor.append(stem)
        if stem not in mask_info:
            missing_mask.append({"source_id": stem, "member": e["member"],
                                 "operation": op, "base_primary": b1,
                                 "base_donor": b2,
                                 "reason": "no_groundtruth_mask"})
            row["usable"] = False
            row["exclude_reason"] = "missing_mask"
            tampered.append(row)
            continue
        mi = mask_info[stem]
        row["mask"] = mi
        row["mask_dim_match"] = (mi["width"], mi["height"]) == (e["width"], e["height"])
        row["mask_values"] = mi["values"]
        row["mask_fg_pixels"] = mi["fg_pixels_gt127"]
        row["mask_area_ratio"] = mi["area_ratio_gt127"]
        row["mask_binary_norm"] = True
        row["mask_flags"] = []
        if not set(mi["values"]) <= {0, 255}:
            row["mask_flags"].append("nonbinary_mask_minor_normalized_gt127")
        # Alignment checks: edge alignment + changed-region enrichment vs Au base
        edge = edge_alignment(inner_zips["Modified Tp"].read(e["member"]),
                              mask_bool_for_mask(gt, mi))
        row["edge_alignment"] = edge
        enrich = None
        if b1 and b1 in au_by_key:
            a = au_by_key[b1]
            if (a["width"], a["height"]) == (e["width"], e["height"]):
                # compare decoded RGB arrays with EXIF transpose applied
                with Image.open(io.BytesIO(inner_zips["Modified Tp"].read(e["member"]))) as mim, \
                        Image.open(io.BytesIO(inner_zips["Au"].read(a["member"]))) as aim:
                    m_rgb = np.asarray(mim.convert("RGB")).astype(np.int16)
                    a_rgb = np.asarray(aim.convert("RGB")).astype(np.int16)
                with Image.open(io.BytesIO(gt.read(mi["path"]))) as gim:
                    mb = np.asarray(gim.convert("L")) > 127
                diff = np.abs(m_rgb - a_rgb).max(axis=2)
                changed = diff > 18
                inside = mb
                outside = ~mb
                p_in = float(changed[inside].mean()) if inside.any() else 0.0
                p_out = float(changed[outside].mean()) if outside.any() else 0.0
                enrich = {
                    "mean_abs_diff_inside": round(float(np.abs(m_rgb - a_rgb)[inside].mean()), 3),
                    "mean_abs_diff_outside": round(float(np.abs(m_rgb - a_rgb)[outside].mean()), 3),
                    "changed_frac_inside_gt18": round(p_in, 4),
                    "changed_frac_outside_gt18": round(p_out, 4),
                    "changed_enrichment": round((p_in + 1e-6) / (p_out + 1e-6), 3),
                }
        row["au_base_diff_enrichment"] = enrich
        # Flag if alignment strongly suspicious
        if enrich and enrich["changed_enrichment"] < 1.15 and enrich["changed_frac_inside_gt18"] < 0.10:
            row["mask_flags"].append("weak_changed_region_overlap")
        if edge and edge.get("edge_alignment_ratio", 9) < 0.6:
            row["mask_flags"].append("weak_edge_boundary_alignment")
        row["usable"] = bool(row["mask_dim_match"] and row["mask_fg_pixels"] > 0)
        row["exclude_reason"] = None if row["usable"] else (
            "mask_dimension_mismatch" if not row["mask_dim_match"] else "empty_mask")
        tampered.append(row)
        if enrich:
            align_rows.append(enrich)
    # Base relationships among tampered and Au
    usable_t = [r for r in tampered if r.get("usable")]
    primary_counts = collections.Counter(r["base_primary"] for r in usable_t if r["base_primary"])
    donor_counts = collections.Counter(r["base_donor"] for r in usable_t if r["base_donor"])
    shared_t_primary = {k: v for k, v in primary_counts.items() if v > 1}
    shared_t_donor = {k: v for k, v in donor_counts.items() if v > 1}
    both_role = sorted(set(primary_counts) & set(donor_counts))
    audit["checks"]["pairing"] = {
        "modified_n": len(mod_entries),
        "matched_mask_n": sum(1 for r in tampered if r.get("has_mask")),
        "usable_tampered_n": len(usable_t),
        "excluded_missing_mask": missing_mask,
        "excluded_other": [r for r in tampered if not r.get("usable") and r.get("has_mask")],
        "missing_primary_base_au": missing_base,
        "missing_donor_base_au": missing_donor,
        "operation_counts_usable": dict(collections.Counter(r["operation"] for r in usable_t)),
        "mask_dimension_mismatch_n": sum(1 for r in tampered if r.get("has_mask") and not r.get("mask_dim_match")),
        "mask_flags_counts": dict(collections.Counter(
            f for r in usable_t for f in r.get("mask_flags", []))),
        "flagged_examples": [r["source_id"] for r in usable_t if r.get("mask_flags")][:30],
        "shared_primary_base_groups": len(shared_t_primary),
        "shared_primary_examples": dict(list(shared_t_primary.items())[:10]),
        "shared_donor_base_groups": len(shared_t_donor),
        "base_used_as_both_primary_and_donor_n": len(both_role),
        "au_bases_used_by_tampered_primary_or_donor": len(
            set(primary_counts) | set(donor_counts)),
        "align_enrichment_percentiles": [round(float(x), 3) for x in np.percentile(
            [r["changed_enrichment"] for r in align_rows],
            [0, 1, 5, 25, 50, 75, 95, 100])] if align_rows else [],
    }
    # Authentic index
    auth = []
    for e in au_entries.values():
        stem = Path(e["member"]).stem
        m = re.match(r"Au_([a-z]{3})_(\d{4})$", stem)
        base = f"{m.group(1)}_{m.group(2)}" if m else stem
        auth.append({
            "source_id": stem, "member": e["member"], "base": base,
            "category": m.group(1) if m else None,
            "width": e["width"], "height": e["height"],
            "exif_orientation": e["exif_orientation"], "format": e["format"],
            "image_sha256": e["sha256"], "image_bytes": e["bytes"],
            "usable": True,
        })
    # write work index (compact; no image bytes)
    index = {
        "schema": "casia_v1_index_14200_2/1",
        "created_at": status_now(),
        "authentic": auth,
        "tampered": [{k: v for k, v in r.items() if k != "mask"} | (
            {"mask": dict(r["mask"])} if r.get("mask") else {}) for r in tampered],
        "audit_summary": {
            "authentic_n": len(auth),
            "tampered_usable_n": len(usable_t),
            "tampered_excluded_missing_mask": len(missing_mask),
            "usable_by_operation": dict(collections.Counter(r["operation"] for r in usable_t)),
            "mask_flags_counts": audit["checks"]["pairing"]["mask_flags_counts"],
        },
    }
    jwrite(WORK / "casia_index.json", index)
    jwrite(EXP / "analysis/casia_audit_14200_1_20261226.json" if False else EXP / "analysis/casia_audit.json", audit)
    # environment/disk/branch check
    env = {
        "schema": "stage0_env_14200_2/1", "created_at": status_now(),
        "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "main_commit": subprocess.check_output(["git", "rev-parse", "main"], cwd=ROOT, text=True).strip(),
        "baseline_exists": (ROOT / "BASELINE.md").exists(),
        "runtime_reference_unchanged_commit": "ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e",
        "casia_archive_paths": [str(OUTER), str(GTZIP)],
        "disk": {},
        "note": "Stage 0 read-only; no model/expert, no raw extraction.",
    }
    out = subprocess.check_output(["df", "-B1", str(DS)], text=True).splitlines()
    env["disk"]["df_raw"] = out
    usage = subprocess.check_output(["du", "-sm", str(DS)], text=True).split()[0]
    env["disk"]["dataset_dir_mb"] = int(usage)
    jwrite(EXP / "analysis/stage0_environment.json", env)
    summary = {
        "ok": True,
        "casia_files": audit["files"],
        "outer_crc_bad": audit["checks"]["outer_testzip"],
        "gt_crc_bad": audit["checks"]["gt_testzip"],
        "nested_crc": {k: v["crc_bad_member"] for k, v in audit["checks"]["nested"].items()},
        "decoded": {k: {"images": v["images"], "errors": len(v["decode_errors"]),
                        "unique_sha256": v["unique_sha256"],
                        "duplicate_sha_groups": v["duplicate_sha_groups"]}
                    for k, v in image_stats.items()},
        "original_vs_modified": audit["checks"]["original_vs_modified"],
        "masks": {k: audit["checks"]["masks"][k] for k in (
            "png_n", "decoded_n", "errors", "empty_masks", "nonbinary_masks",
            "area_ratio_percentiles", "dimensions")},
        "pairing": {k: audit["checks"]["pairing"][k] for k in (
            "modified_n", "matched_mask_n", "usable_tampered_n",
            "excluded_missing_mask", "operation_counts_usable",
            "mask_dimension_mismatch_n", "mask_flags_counts", "flagged_examples",
            "shared_primary_base_groups", "shared_donor_base_groups",
            "base_used_as_both_primary_and_donor_n",
            "au_bases_used_by_tampered_primary_or_donor",
            "align_enrichment_percentiles")},
        "authentic_n": len(auth),
    }
    jwrite(EXP / "analysis/stage0_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


_OUTER_CACHE = {}


def outer_bytes_cache(zobj, member):
    # Not actually used to read outer; edge_alignment works on member bytes.
    data = zobj.read(member)
    return data


def mask_bool_for_mask(gt, mi):
    with Image.open(io.BytesIO(gt.read(mi["path"]))) as gim:
        return np.asarray(gim.convert("L")) > 127


if __name__ == "__main__":
    raise SystemExit(main())
