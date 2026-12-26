#!/usr/bin/env python3
"""Build deterministic selection blacklist combining:
- invalid/full masks (>=95%) and raw-byte duplicate clusters in pools;
- cross-dataset/cross-variant historical leakage found in Stage 4:
  Chameleon real == GenImage Real UUIDs; Columbia derived dev sets;
  EditBench verification-5; FFHQ GAN/Diffusion historical ID union;
  OpenForensics Val near-duplicates to historical eval/pilot images;
- selected-vs-selected suspected near-duplicate replacement.
Run after pools / raw duplicate audit / openforensics hist near scan exist."""
from __future__ import annotations

import collections
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_14200_2 import ROOT, DS, WORK, jload, jwrite, status_now

NAMES = ["Synthbuster", "WildRF", "IMD2020", "FakeFlickr", "Chameleon", "Columbia",
         "EditBench", "FFHQ-FM-GAN", "FFHQ-FM-Diffusion", "OpenForensics"]


def main() -> int:
    raw = jload(WORK / "raw_duplicates_14200_2.json")["datasets"]
    pools = {n: jload(WORK / "pools" / f"{n}.json")["items"] for n in NAMES}
    black = {}

    def add(cid, reason):
        if cid not in black:
            black[cid] = reason

    # 0 full/near-full masks
    for cid, reason in [
        ("FakeFlickr:7645680482:E:sd_3_5_large:sdxl_inpaint", "mask area ~1.0 full-image mask (non-local)"),
        ("FakeFlickr:4606522320:E:sd_3_5_large:flux_fill", "mask area 0.9667 near-full mask >95%"),
    ]:
        add(cid, reason)
    # 1 IMD duplicate-original folders
    folder_items = collections.defaultdict(list)
    for it in pools["IMD2020"]:
        folder_items[it["meta"]["folder"]].append(it)
    folder_excl = set()
    for g in raw["IMD2020"]["duplicates"]:
        rfold = [x[0].split(":")[1] for x in g["items"] if x[1] == "R"]
        if len(rfold) >= 2:
            folds = sorted(set(rfold))
            for f in folds[1:]:
                folder_excl.add(f)
    for f in folder_excl:
        for it in folder_items[f]:
            add(it["candidate_id"], f"IMD2020 duplicate-original folder {f} merged into canonical folder")
    # 2 raw duplicate clusters
    for name in ["Synthbuster", "WildRF", "IMD2020"]:
        for g in raw[name]["duplicates"]:
            ids = sorted(x[0] for x in g["items"])
            avail = [i for i in ids if i not in black]
            if not avail:
                continue
            canon = avail[0]
            for i in ids:
                if i != canon:
                    add(i, f"raw-byte duplicate cluster sha256={g['sha256'][:16]}… canonical={canon}")
    # 3 Chameleon real overlap with GenImage Real UUIDs
    rg = {os.path.splitext(f)[0] for f in os.listdir(DS / "Real")
          if f.lower().endswith((".jpg", ".png"))}
    for it in pools["Chameleon"]:
        if it["source_id"] in rg:
            add(it["candidate_id"], "Chameleon real UUID is identical to GenImage Real pool image (cross-dataset base reuse)")
    # 4 Columbia derived dev stems
    cstems = set()
    for d in ["sft_data/columbia_uncompressed_20261201", "sft_data/columbia_b7_20261202"]:
        mp = ROOT / d / "manifest.json"
        if not mp.exists():
            continue
        m = jload(mp)
        for s in m.get("samples", []):
            st = s.get("stem") or (s.get("sample_id", "").split("__")[-2]
                                   if "__" in s.get("sample_id", "") else None)
            if not st and s.get("raw_path"):
                st = Path(s["raw_path"]).stem
            if st:
                cstems.add(st)
        qdir = ROOT / d / "inputs_q95"
        if qdir.is_dir():
            for f in os.listdir(qdir):
                if f.lower().endswith(".jpg"):
                    cstems.add(f.rsplit(".", 1)[0].split("__")[0])
    for it in pools["Columbia"]:
        if it["source_id"] in cstems:
            add(it["candidate_id"], "Columbia historical derived dev image (columbia_uncompressed_20261201 / columbia_b7_20261202)")
    add("Columbia:canonxt_kodakdcs330_sub_17",
        "Columbia selected-vs-selected near-duplicate suspected with authentic canonxt_08_sub_04 (dHash4/aHash1/pHash10)")
    # 5 EditBench verification-5
    ev = {"eb_gen_015_sawfish", "eb_gen_025_dog", "eb_gen_029_pig",
          "eb_gen_064_triangle", "eb_gen_114_three"}
    for it in pools["EditBench"]:
        if it["source_id"] in ev:
            add(it["candidate_id"], "EditBench image previously processed in editbench_verification_20261128 (TruFor/agent verification run)")
    # 6 FFHQ cross-variant historical ID union
    h = jload(WORK / "history_usage.json")
    gan = set(h["direct"].get("FFHQ-FM-GAN", []))
    diff = set(h["direct"].get("FFHQ-FM-Diffusion", []))
    union = gan | diff
    for name in ["FFHQ-FM-GAN", "FFHQ-FM-Diffusion"]:
        for it in pools[name]:
            m = re.match(r"ffhq/(\d+)", it["source_id"])
            sid = str(int(m.group(1))) if m else ""
            if sid in union:
                add(it["candidate_id"], "FFHQ base id used historically in FFHQ-FM GAN/Diffusion union (cross-variant historical base reuse)")
    # 7 OpenForensics hist near
    ofp = WORK / "openforensics_hist_near_matches.json"
    if ofp.exists():
        for m in jload(ofp).get("matched_candidates", []):
            add(m["candidate_id"], "OpenForensics Val near-duplicate of historical eval/pilot50 OpenForensics image (visual duplicate with different filename)")
    # 7b FakeFlickr all pool masks >=95% area (and all-white/empty)
    ffs = WORK / "fakeflickr_mask_scan.json"
    if ffs.exists():
        for cid in jload(ffs).get("bad_candidate_ids", []):
            add(cid, "FakeFlickr mask area >=95% (full/near-full mask, not local) or empty")
    # 7c CoCoGlide (and any other non-FakeFlickr pool) masks with area >=95%
    aps = WORK / "all_pool_mask_scan.json"
    if aps.exists():
        per = jload(aps).get("per_dataset", {})
        for dsn, v in per.items():
            if v.get("ge95", 0) > 0 and dsn != "FakeFlickr":
                for ex in v.get("bad_examples", []):
                    if isinstance(ex, list) and len(ex) >= 2 and isinstance(ex[1], (int, float)) and ex[1] >= 0.95:
                        add(ex[0], f"{dsn} mask area >=95% (full/near-full mask, not local)")
    bl = {"schema": "selection_blacklist/4", "created_at": status_now(),
          "candidate_ids": sorted(black), "n": len(black),
          "counts_by_reason_prefix": dict(collections.Counter(
              (re.sub(r"[^A-Za-z0-9_-]+", "_", v).split("_")[0]
               if False else v[:28]) for v in black.values())),
          "reasons": black}
    jwrite(WORK / "selection_blacklist.json", bl)
    print(json.dumps({"n": len(black),
                      "by_dataset_prefix": collections.Counter(
                          c.split(":")[0] for c in black).most_common()},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
