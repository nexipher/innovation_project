#!/usr/bin/env python3
"""§15.1/§15.2 perceptual near-duplicate screening helper (dHash/aHash).

Compares raw-pool candidates against frozen benchmark2000 perceptual hashes
using the same criteria as the prior eval260 isolation audit:
dHash Hamming <=4, aHash Hamming <=6, |log(aspect ratio)| <=0.05.

Usage examples:
  python3 scripts/phase15_near_dup_audit.py --datasets AIGI-Bench,COVERAGE
  python3 scripts/phase15_near_dup_audit.py --max-per-dataset 100 --seed 14204
  python3 scripts/phase15_near_dup_audit.py --all   # slow under 0.5 CPU cgroup
Read-only; no model/expert execution.
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import math
import pickle
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import phase15_inventory_common as C  # noqa: E402

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

OUT = C.OUT
FROZEN_HASH = ROOT / "sft_data" / "benchmark2000_freeze_14200_3_20261226" / "work" / "selected_hashes.json"


def hash_image_bytes(data: bytes):
    with Image.open(io.BytesIO(data)) as im:
        try:
            im.draft("L", (9, 8))
        except Exception:
            pass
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
        return {"ok": True, "width": w, "height": h, "aspect": (w / h) if h else None,
                "ahash": abits, "dhash": dbits}


def hamming(a: int, b: int) -> int:
    return int((a ^ b).bit_count())


def load_frozen_hashes():
    rows = json.loads(FROZEN_HASH.read_text())["items"]
    out = []
    for r in rows:
        if r.get("aspect") and r.get("dhash") is not None and r.get("ahash") is not None:
            out.append(r)
    return out


def load_items():
    pkl = OUT / "raw_items.pkl"
    if pkl.exists():
        with open(pkl, "rb") as f:
            ck = pickle.load(f)
        return ck["items"]
    items, _ = C.build_raw_items()
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datasets", default="")
    ap.add_argument("--max-per-dataset", type=int, default=0)
    ap.add_argument("--seed", type=int, default=14204)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default=str(OUT / "near_dup_audit.json"))
    args = ap.parse_args()
    wanted = {x.strip() for x in args.datasets.split(",") if x.strip()}
    frozen = load_frozen_hashes()
    f_aspect = np.array([r["aspect"] for r in frozen], dtype=np.float64)
    f_d = np.array([np.uint64(r["dhash"]) for r in frozen], dtype=np.uint64)
    f_a = np.array([np.uint64(r["ahash"]) for r in frozen], dtype=np.uint64)
    items = load_items()
    # Exclude items already removed by structural/exact-duplicate frozen isolation,
    # so the screen measures residual perceptual near-duplicates only.
    inv_path = OUT / "inventory_raw.json"
    if inv_path.exists():
        ex = set(json.loads(inv_path.read_text()).get("isolation", {}).get("excluded_raw_keys", []))
        items = [x for x in items if f"{x['dataset']}::{x['uid']}" not in ex]
    if not args.all:
        if wanted:
            items = [x for x in items if x["dataset"] in wanted]
        if args.max_per_dataset:
            rng = random.Random(args.seed)
            by = collections.defaultdict(list)
            for x in items:
                by[x["dataset"]].append(x)
            items = []
            for ds in sorted(by):
                arr = by[ds]
                if len(arr) > args.max_per_dataset:
                    arr = rng.sample(arr, args.max_per_dataset)
                items.extend(arr)
    # vectorized Hamming on uint64 via 16-bit lookup table
    lut = np.array([bin(i).count("1") for i in range(1 << 16)], dtype=np.uint8)

    def popcount64(arr):
        arr = arr.astype(np.uint64)
        out = np.zeros(arr.shape, dtype=np.uint8)
        for k in range(4):
            out = (out.astype(np.uint16) + lut[((arr >> np.uint64(16 * k)) & np.uint64(0xFFFF)).astype(np.uint32)]).astype(np.uint8)
        return out

    matches = []
    scanned = collections.Counter()
    failures = collections.Counter()
    t0 = time.time()
    for idx, it in enumerate(items):
        try:
            data = C.load_locator_bytes(it["locator"])
            h = hash_image_bytes(data)
            if not h["ok"]:
                continue
            scanned[it["dataset"]] += 1
            if h["aspect"] is None:
                continue
            aspect_diff = np.abs(np.log(h["aspect"] / f_aspect))
            cand = np.where(aspect_diff <= 0.05)[0]
            if len(cand) == 0:
                continue
            xd = np.bitwise_xor(np.full(len(cand), np.uint64(h["dhash"]), dtype=np.uint64), f_d[cand])
            dd = popcount64(xd)
            xa = np.bitwise_xor(np.full(len(cand), np.uint64(h["ahash"]), dtype=np.uint64), f_a[cand])
            da = popcount64(xa)
            hit = np.where((dd <= 4) & (da <= 6))[0]
            for j in hit:
                fr = frozen[cand[j]]
                matches.append({
                    "dataset": it["dataset"], "uid": it["uid"], "group": it["group"],
                    "label": it["label"], "frozen_dataset": fr["dataset"],
                    "frozen_role": fr["role"], "frozen_truth_group": fr["truth_group"],
                    "frozen_source_key": fr.get("source_key"),
                    "dhash_distance": int(dd[j]), "ahash_distance": int(da[j]),
                    "aspect_logdiff": round(float(aspect_diff[cand[j]]), 5),
                    "exact_sha256_match": False,
                })
        except Exception as exc:  # noqa: BLE001
            failures[it["dataset"]] += 1
    summary = {
        "schema": "phase15_near_dup_audit/1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "mode": "all" if args.all else ("datasets:" + ",".join(sorted(wanted)) if wanted else "sample"),
        "max_per_dataset": args.max_per_dataset,
        "seed": args.seed,
        "criteria": {"dhash_hamming_max": 4, "ahash_hamming_max": 6, "aspect_logdiff_max": 0.05},
        "n_items_considered": len(items),
        "scanned_by_dataset": dict(scanned),
        "failures_by_dataset": dict(failures),
        "n_matches": len(matches),
        "matches": matches,
        "elapsed_s": round(time.time() - t0, 2),
        "note": "Exact duplicate isolation is handled separately in inventory_raw.json; this script is the perceptual near-dup screen. Full --all scan is intentionally not run under the current 0.5-CPU cgroup within §15.1; use on §15.2 candidate pool.",
    }
    Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("mode", "n_items_considered", "n_matches", "elapsed_s")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
