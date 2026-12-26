#!/usr/bin/env python3
"""§14.199.6 offline source/hash/near-duplicate isolation audit for eval260.

Compares eval260 (raw + standardized) against:
- 原60图 manifest (samples_60.json)
- 历史200图 manifest (samples_200.json)
- 跨域80图 (pilot50 truth_50 + eval30_standardized truth_30)
- 已知 SFT 训练/候选样本 (split_v2 train + SFT manifests)
Reports source overlap, exact hash overlap and perceptual near-duplicate
candidates (dHash<=4, aHash<=6, same aspect within 5%).  Never substitutes or
drops samples.  Read-only; no model/expert/GPU execution.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
MAIN_ROOT = Path("/root/autodl-tmp/innovation_project")


def _json_write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _hashes(path: Path):
    try:
        with Image.open(path) as im:
            fmt = im.format
            w, h = im.size
            im.draft("L", (9, 8))
            gray = im.convert("L")
            a = np.asarray(gray.resize((8, 8), Image.Resampling.BILINEAR),
                           dtype=np.float32)
            abits = 0
            for bit in (a > a.mean()).flatten():
                abits = (abits << 1) | int(bool(bit))
            d = np.asarray(gray.resize((9, 8), Image.Resampling.BILINEAR),
                           dtype=np.float32)
            dbits = 0
            for bit in (d[:, 1:] > d[:, :-1]).flatten():
                dbits = (dbits << 1) | int(bool(bit))
            return {
                "ok": True, "width": w, "height": h, "format": fmt,
                "aspect": w / float(h) if h else None,
                "ahash": abits, "dhash": dbits,
            }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def _dist(a: int, b: int) -> int:
    return int((a ^ b).bit_count())


def _norm_source(dataset: str, source_id: str):
    ds = str(dataset or "")
    sid = str(source_id or "")
    if ds == "AutoSplice":
        m = re.search(r"(\d+)", sid)
        sid = m.group(1) if m else sid
    return ds, sid


def _parse_sft_sample_id(sid: str):
    """Infer dataset/source_id from SFT sample_id conventions."""
    sid = str(sid or "")
    if sid.startswith("autosplice__"):
        m = re.match(r"autosplice__(\d+)", sid)
        if m:
            return "AutoSplice", m.group(1)
    if sid.startswith("genimage__"):
        parts = sid.split("__")
        # genimage__Gen__source__q95 ; source may contain __ rarely
        if len(parts) >= 4:
            generator = parts[1]
            source = "__".join(parts[2:-1])
            return "GenImage", source
        if len(parts) == 3:
            return "GenImage", parts[1]
    if sid.startswith("single_probe__") or sid.startswith("single_trufor__"):
        inner = sid.split("__", 1)[1]
        if inner.startswith("autosplice__"):
            return _parse_sft_sample_id(inner)
        if inner.startswith("genimage__"):
            return _parse_sft_sample_id(inner)
    return None, sid


def _ref_entry(path, dataset, source_id, sample_id, *, extra_hashes=None):
    path = Path(path)
    exists = path.exists()
    h = _hashes(path) if exists else {"ok": False, "error": "missing"}
    sha = _sha(path) if exists else None
    return {
        "path": str(path), "exists": exists,
        "dataset": dataset, "source_id": source_id,
        "normalized_dataset": _norm_source(dataset, source_id)[0],
        "normalized_source_id": _norm_source(dataset, source_id)[1],
        "sample_id": sample_id,
        "sha256": sha,
        "extra_hashes": dict(extra_hashes or {}),
        "perceptual": h,
    }


def _load_refs(main_root: Path, repo_root: Path):
    groups = {}
    # 1. original60
    orig = json.loads((repo_root / "sft_data/full_regression_14199_3_20261225/"
                       "manifests/orig60/samples_60.json").read_text(encoding="utf-8"))
    groups["orig60"] = {
        "manifest": "sft_data/full_regression_14199_3_20261225/manifests/orig60/samples_60.json",
        "entries": [
            _ref_entry(s["path"], s["dataset"], s["source_id"], s["sample_id"],
                       extra_hashes={"manifest_sha256": s.get("sha256")})
            for s in orig["samples"]],
    }
    # 2. history 200
    hist = json.loads((repo_root / "sft_data/five_dataset_200_20261208/"
                       "samples_200.json").read_text(encoding="utf-8"))
    groups["history200"] = {
        "manifest": "sft_data/five_dataset_200_20261208/samples_200.json",
        "entries": [
            _ref_entry(main_root / s["path"], s["dataset"], s["source_id"],
                       s["sample_id"])
            for s in hist["samples"]],
    }
    # 3. cross-domain 80: pilot50 + eval30_standardized
    p50 = json.loads((repo_root / "sft_data/pilot50_cross_domain_14171_20261222/"
                      "manifests/truth_50.json").read_text(encoding="utf-8"))
    e30 = json.loads((repo_root / "sft_data/eval30_standardized_14173_20261222/"
                      "manifests/truth_30.json").read_text(encoding="utf-8"))
    cross_entries = []
    for t in p50:
        p = main_root / "dataset/pilot50/images" / f"{t['sample_id']}.jpg"
        cross_entries.append(_ref_entry(
            p, t["dataset"], t["source_id"], t["sample_id"],
            extra_hashes={"manifest_sha256": t.get("sha256")}))
    for t in e30:
        p = (main_root / "dataset/eval30_standardized/images" /
             f"{t['sample_id']}.jpg")
        cross_entries.append(_ref_entry(
            p, t["dataset"], t["source_id"], t["sample_id"],
            extra_hashes={
                "manifest_standardized_sha256": t.get("sha256"),
                "manifest_original_sha256": t.get("original_sha256"),
                "source_file": t.get("source_file"),
            }))
    groups["cross80"] = {
        "manifest": [
            "sft_data/pilot50_cross_domain_14171_20261222/manifests/truth_50.json",
            "sft_data/eval30_standardized_14173_20261222/manifests/truth_30.json"],
        "entries": cross_entries,
    }
    # 4. SFT known training/candidate samples
    split = json.loads((repo_root / "sft_data/split_v2.json").read_text(encoding="utf-8"))
    split_entries = []
    for key, v in split["sources"].items():
        if v.get("split") != "train":
            continue
        ds = "GenImage"
        sid = key.split("/")[-1]
        p = main_root / v["path"]
        split_entries.append(_ref_entry(p, ds, sid, key))
    groups["sft_split_v2_train"] = {
        "manifest": "sft_data/split_v2.json (split=train, 8332)",
        "entries": split_entries,
    }
    sft_manifests = {
        "sft_candidates_20261127": (
            "sft_data/sft_candidates_20261127/manifest.json", "samples"),
        "sft_first_tool_20261201": (
            "sft_data/sft_first_tool_20261201/manifest.json", "samples"),
        "sft_deep_local_20261202": (
            "sft_data/sft_deep_local_20261202/manifest.json", "samples"),
    }
    sft_records = {}
    for name, (rel, key) in sft_manifests.items():
        d = json.loads((repo_root / rel).read_text(encoding="utf-8"))
        samples = d.get(key) or []
        recs = []
        for s in samples:
            path_rel = s.get("path") or s.get("image_path") or s.get("source_path")
            p = (main_root / path_rel) if path_rel else None
            if p is not None and not p.exists():
                alt = main_root / str(path_rel).replace("AutoSplice_q95/", "AutoSplice/")
                if alt.exists():
                    p = alt
            ds, sid = _parse_sft_sample_id(s.get("sample_id"))
            if ds is None and s.get("source_id"):
                # fallback from kind/group/path
                txt = str(s.get("kind") or s.get("group") or path_rel or "")
                ds = "AutoSplice" if "autosplice" in txt.lower() else (
                    "GenImage" if "genimage" in txt.lower() else "")
                sid = str(s.get("source_id"))
            if sid is None and s.get("source_id"):
                sid = str(s.get("source_id"))
            if p is None:
                e = {"path": None, "exists": False, "dataset": ds or "",
                     "source_id": sid or "", "normalized_dataset": ds or "",
                     "normalized_source_id": _norm_source(ds or "", sid or "")[1],
                     "sample_id": s.get("sample_id"), "sha256": None,
                     "extra_hashes": {}, "perceptual": {"ok": False,
                                                       "error": "no path"}}
            else:
                e = _ref_entry(p, ds or "", sid or "", s.get("sample_id"),
                               extra_hashes={"q95_sha256": s.get("q95_sha256")})
            recs.append(e)
        sft_records[name] = recs
        groups[name] = {
            "manifest": rel,
            "entries": recs,
        }
    # lora/sft_trial actual training manifests: collect sample ids/source ids,
    # resolve path/image_path where the manifest has it, else reuse by sample_id.
    candidate_paths = {}
    for recs in sft_records.values():
        for e in recs:
            candidate_paths[e["sample_id"]] = e
    for name, rel, key in (
            ("sft_trial_20261130", "sft_data/sft_trial_20261130/manifest.json",
             "rows"),
            ("lora_small_20261128",
             "sft_data/lora_small_20261128/run_manifest.json", "data.samples")):
        d = json.loads((repo_root / rel).read_text(encoding="utf-8"))
        if key == "data.samples":
            samples = (d.get("data") or {}).get("samples") or []
        else:
            samples = d.get(key) or []
        recs = []
        for s in samples:
            sid_str = s.get("sample_id")
            p_rel = s.get("image_path") or s.get("path")
            if not p_rel and sid_str in candidate_paths:
                base = candidate_paths[sid_str]
                p = Path(base["path"]) if base.get("path") else None
                recs.append(base)
                continue
            p = (main_root / p_rel) if p_rel else None
            ds, sid = _parse_sft_sample_id(sid_str)
            if ds is None:
                ds, sid = "", str(s.get("source_id") or "")
            if p is not None:
                recs.append(_ref_entry(p, ds, sid, sid_str,
                                       extra_hashes={
                                           "manifest_source_id": s.get("source_id")}))
            else:
                recs.append({
                    "path": None, "exists": False, "dataset": ds,
                    "source_id": sid, "normalized_dataset": ds,
                    "normalized_source_id": _norm_source(ds, sid)[1],
                    "sample_id": sid_str, "sha256": None,
                    "extra_hashes": {}, "perceptual": {"ok": False,
                                                       "error": "no path"}})
        groups[name] = {"manifest": rel, "entries": recs}
    return groups


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset-root", type=Path,
                    default=MAIN_ROOT / "dataset")
    ap.add_argument("--out-report", type=Path,
                    default=ROOT / "sft_data/final_validation_fixes_14199_6_20261225/"
                            "analysis/eval260_isolation_14199_6.json")
    ap.add_argument("--std-report", type=Path, default=None)
    args = ap.parse_args()
    ds_root = args.dataset_root.resolve()
    raw_dir = ds_root / "eval260"
    std_dir = ds_root / "eval260_standardized"
    raw_inputs = json.loads((raw_dir / "inputs.json").read_text(encoding="utf-8"))
    raw_truth = json.loads((raw_dir / "offline/truth.json").read_text(encoding="utf-8"))
    std_truth = json.loads((std_dir / "offline/truth.json").read_text(encoding="utf-8"))
    std_by_id = {t["sample_id"]: t for t in std_truth}
    eval_entries = []
    for inp, t in zip(raw_inputs, raw_truth):
        sid = t["sample_id"]
        raw_path = raw_dir / inp["image"]
        std_path = std_dir / "images" / f"{sid}.jpg"
        st = std_by_id[sid]
        eval_entries.append({
            "sample_id": sid,
            "dataset": t["dataset"],
            "source_id": t["source_id"],
            "normalized_dataset": _norm_source(t["dataset"], t["source_id"])[0],
            "normalized_source_id": _norm_source(t["dataset"], t["source_id"])[1],
            "raw_path": str(raw_path),
            "std_path": str(std_path),
            "raw_sha256": t["sha256"],
            "std_sha256": st["sha256"],
            "raw_perceptual": _hashes(raw_path),
            "std_perceptual": _hashes(std_path),
        })
    groups = _load_refs(args.dataset_root.resolve().parent, ROOT)

    # Build per-group summaries and overlaps.
    report_groups = {}
    all_near_rows = []
    all_exact_rows = []
    all_source_rows = []
    for gname, g in groups.items():
        refs = g["entries"]
        ref_source_keys = defaultdict(list)
        ref_hashes = defaultdict(list)
        ref_perc = []
        for e in refs:
            key = (e["normalized_dataset"], e["normalized_source_id"])
            ref_source_keys[key].append(e)
            if e.get("sha256"):
                ref_hashes[e["sha256"]].append(e)
            for hk, hv in (e.get("extra_hashes") or {}).items():
                if hv:
                    ref_hashes[hv].append(
                        {**e, "_hash_kind": hk})
            if e.get("perceptual", {}).get("ok"):
                ref_perc.append(e)
        source_rows = []
        exact_rows = []
        near_rows = []
        for ev in eval_entries:
            k = (ev["normalized_dataset"], ev["normalized_source_id"])
            for ref in ref_source_keys.get(k, []):
                source_rows.append({
                    "eval_sample_id": ev["sample_id"],
                    "eval_dataset": ev["dataset"],
                    "eval_source_id": ev["source_id"],
                    "ref_sample_id": ref["sample_id"],
                    "ref_dataset": ref["dataset"],
                    "ref_source_id": ref["source_id"],
                    "ref_path": ref["path"],
                })
            for side, sha in (("raw", ev["raw_sha256"]),
                              ("standardized", ev["std_sha256"])):
                for ref in ref_hashes.get(sha, []):
                    exact_rows.append({
                        "eval_sample_id": ev["sample_id"],
                        "eval_side": side,
                        "eval_sha256": sha,
                        "ref_sample_id": ref["sample_id"],
                        "ref_path": ref["path"],
                        "ref_hash_kind": ref.get("_hash_kind", "file"),
                    })
            evp = ev["raw_perceptual"]
            if not evp.get("ok"):
                continue
            for ref in ref_perc:
                rp = ref["perceptual"]
                if not rp.get("ok"):
                    continue
                aspect_diff = abs(math.log(evp["aspect"] / rp["aspect"])) \
                    if evp.get("aspect") and rp.get("aspect") else 9.0
                d_d = _dist(evp["dhash"], rp["dhash"])
                d_a = _dist(evp["ahash"], rp["ahash"])
                if d_d <= 4 and d_a <= 6 and aspect_diff <= 0.05:
                    near_rows.append({
                        "eval_sample_id": ev["sample_id"],
                        "eval_dataset": ev["dataset"],
                        "eval_source_id": ev["source_id"],
                        "ref_sample_id": ref["sample_id"],
                        "ref_dataset": ref["dataset"],
                        "ref_source_id": ref["source_id"],
                        "ref_path": ref["path"],
                        "dhash_distance": d_d,
                        "ahash_distance": d_a,
                        "aspect_logdiff": round(aspect_diff, 5),
                    })
        all_source_rows.extend(source_rows)
        all_exact_rows.extend(exact_rows)
        all_near_rows.extend([{**r, "ref_group": gname} for r in near_rows])
        report_groups[gname] = {
            "manifest": g["manifest"],
            "n_ref": len(refs),
            "n_ref_paths_existing": sum(1 for e in refs if e.get("exists")),
            "n_ref_perceptual_ok": len(ref_perc),
            "source_overlap_n": len(source_rows),
            "source_overlap_unique_eval_samples_n": len(
                {r["eval_sample_id"] for r in source_rows}),
            "exact_hash_overlap_n": len(exact_rows),
            "exact_hash_overlap_unique_eval_samples_n": len(
                {r["eval_sample_id"] for r in exact_rows}),
            "near_duplicate_n": len(near_rows),
            "near_duplicate_unique_eval_samples_n": len(
                {r["eval_sample_id"] for r in near_rows}),
            "source_overlap_rows": source_rows,
            "exact_hash_overlap_rows": exact_rows,
            "near_duplicate_rows": near_rows,
        }
    # Union of SFT groups (excluding split? report both total all SFT and actual manifests)
    sft_groups = [g for g in report_groups if g.startswith("sft_")]
    sft_union_sources = []
    sft_union_near = []
    sft_union_exact = []
    for g in sft_groups:
        sft_union_sources.extend(
            [{**r, "group": g} for r in report_groups[g]["source_overlap_rows"]])
        sft_union_near.extend(
            [{**r, "group": g} for r in report_groups[g]["near_duplicate_rows"]])
        sft_union_exact.extend(
            [{**r, "group": g} for r in report_groups[g]["exact_hash_overlap_rows"]])
    # Deduplicate union rows by (eval,ref_group,ref_path/sample)
    def _dedup(rows, keys):
        seen = set(); out = []
        for r in rows:
            k = tuple(r.get(x) for x in keys)
            if k in seen:
                continue
            seen.add(k); out.append(r)
        return out
    sft_union_sources = _dedup(sft_union_sources, ["eval_sample_id", "ref_path", "ref_sample_id", "group"])
    sft_union_near = _dedup(sft_union_near, ["eval_sample_id", "ref_path", "ref_sample_id", "group"])
    sft_union_exact = _dedup(sft_union_exact, ["eval_sample_id", "side", "ref_path", "group"])

    eval_by_ds = Counter(t["dataset"] for t in raw_truth)
    result = {
        "schema": "eval260_isolation_14199_6/1",
        "scope": (
            "offline source/hash/near-duplicate check; eval260 raw and "
            "standardized vs orig60/history200/cross80/known SFT training "
            "samples; no sample replacement"),
        "near_duplicate_criteria": {
            "dhash_hamming_max": 4, "ahash_hamming_max": 6,
            "aspect_ratio_logdiff_max": 0.05,
        },
        "eval260": {
            "n": len(eval_entries),
            "datasets": dict(sorted(eval_by_ds.items())),
            "exact_source_keys": len({
                (e["normalized_dataset"], e["normalized_source_id"])
                for e in eval_entries}),
        },
        "groups": report_groups,
        "sft_union": {
            "groups": sft_groups,
            "source_overlap_n": len(sft_union_sources),
            "source_overlap_unique_eval_samples_n": len(
                {r["eval_sample_id"] for r in sft_union_sources}),
            "exact_hash_overlap_n": len(sft_union_exact),
            "exact_hash_overlap_unique_eval_samples_n": len(
                {r["eval_sample_id"] for r in sft_union_exact}),
            "near_duplicate_n": len(sft_union_near),
            "near_duplicate_unique_eval_samples_n": len(
                {r["eval_sample_id"] for r in sft_union_near}),
            "source_overlap_rows": sft_union_sources,
            "exact_hash_overlap_rows": sft_union_exact,
            "near_duplicate_rows": sft_union_near,
        },
    }
    _json_write(args.out_report, result)
    if args.std_report:
        _json_write(args.std_report, result)
    # CSV of all source/hash/near rows for quick review
    base = args.out_report.with_suffix("")
    for suffix, rows in (("source_overlap", all_source_rows),
                         ("exact_hash_overlap", all_exact_rows),
                         ("near_duplicates", all_near_rows)):
        path = Path(str(base) + f"_{suffix}.csv")
        fields = list(rows[0].keys()) if rows else ["none"]
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
    print(json.dumps({
        "groups": {
            g: {k: report_groups[g][k] for k in (
                "n_ref", "n_ref_paths_existing", "source_overlap_n",
                "source_overlap_unique_eval_samples_n",
                "exact_hash_overlap_n", "exact_hash_overlap_unique_eval_samples_n",
                "near_duplicate_n", "near_duplicate_unique_eval_samples_n")}
            for g in report_groups},
        "sft_union": {
            k: result["sft_union"][k] for k in (
                "source_overlap_n", "source_overlap_unique_eval_samples_n",
                "exact_hash_overlap_n", "exact_hash_overlap_unique_eval_samples_n",
                "near_duplicate_n", "near_duplicate_unique_eval_samples_n")},
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
