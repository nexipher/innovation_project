#!/usr/bin/env python3
"""§14.142: run PROBE/TruFor/PIM once per locked image into the fresh cache.

The three experts are evaluated as single experts (groups A/B/C) and their raw
outputs are cached under the experiment's fresh cache directory; groups D/E/F/G
only read that cache.  Masks are read offline for §14.112 metrics and are never
shown to the experts.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.eval200_14142_common import (  # noqa: E402
    HIGH, env_info, image_hash, load_samples, map_metrics, mask_data,
    result_dict, setup_runtime_env,
)


def _write_json(path: Path, payload) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path, required=True)
    parser.add_argument("--batch", type=int, default=None)
    parser.add_argument("--fresh-cache", action="store_true",
                        help="refuse to run if the raw cache already has files")
    args = parser.parse_args()
    cache = setup_runtime_env(args.cache_dir)
    if args.fresh_cache:
        existing = []
        for sub in ("trufor_raw", "pim_raw"):
            d = cache / sub
            if d.exists():
                existing.extend(p for p in d.rglob("*") if p.is_file())
        if existing:
            raise SystemExit(
                f"fresh cache requested but {len(existing)} raw files exist in {cache}; "
                "§14.142 requires one real inference per image in a fresh cache")

    from main import build_probe_expert
    from experts.trufor import TruForExpert
    from experts.pim import PIMExpert

    probe = build_probe_expert("qwen")
    if probe is None:
        raise SystemExit("PROBE unavailable")
    trufor = TruForExpert(device="cuda")
    pim = PIMExpert(device="cuda")

    samples = load_samples(args.samples.resolve(), args.batch)
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "A_probe").mkdir(exist_ok=True)
    (out / "B_trufor").mkdir(exist_ok=True)
    (out / "C_pim").mkdir(exist_ok=True)

    existing_records: dict[str, dict] = {}
    if (out / "expert_records.jsonl").exists():
        for line in (out / "expert_records.jsonl").read_text(
                encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                existing_records[rec["sample_id"]] = rec
    probe_cache: dict[str, dict] = {}
    if (out / "probe_cache.json").exists():
        probe_cache = json.loads(
            (out / "probe_cache.json").read_text(encoding="utf-8"))

    failures: list[dict] = []
    started_at = datetime.now().isoformat(timespec="seconds")
    run_started = time.perf_counter()
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        if sid in existing_records:
            print(f"[{index}/{len(samples)}] {sid} already done; skip", flush=True)
            continue
        image = cv2.imread(str(ROOT / sample["path"]))
        if image is None:
            failures.append({"sample_id": sid, "expert": "input",
                             "error": "image unreadable"})
            continue
        height, width = image.shape[:2]
        mask = mask_data(sample)
        rec = {
            "sample_id": sid, "dataset": sample["dataset"],
            "group": sample.get("group"), "class": sample.get("class"),
            "variant": sample.get("variant"), "pair_id": sample.get("pair_id"),
            "source_id": sample.get("source_id"),
            "batch": sample["batch"], "order": sample.get("order"),
            "path": sample["path"], "label": sample["label"],
            "whole_image_generation": sample.get("whole_image_generation"),
            "local_manipulation": sample.get("local_manipulation"),
            "mask_path": sample.get("mask_path"),
            "mask_fraction": sample.get("mask_fraction"),
            "image_size": [height, width],
            "image_sha256": image_hash(image),
            "mask_ok": mask is not None,
        }
        try:
            started = time.perf_counter()
            p = probe.analyze(image)
            probe_elapsed = round(time.perf_counter() - started, 3)
            rec["probe"] = {
                "score": float(p.raw_metric),
                "threshold": float(p.metadata.get("threshold", HIGH)),
                "support": p.support,
                "elapsed_s": probe_elapsed,
            }
            probe_cache[sid] = result_dict(p)
            _write_json(out / "probe_cache.json", probe_cache)
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sid, "expert": "probe",
                             "error": repr(exc)})
        try:
            started = time.perf_counter()
            t = trufor.analyze(image)
            trufor_elapsed = round(time.perf_counter() - started, 3)
            tsummary = trufor.region_summary(image_shape=(height, width))
            tmap = trufor._last.get("map") if trufor._last else None
            cached = bool(getattr(trufor, "timings", [{}])[-1].get("cached"))
            rec["trufor"] = {
                "score": float(t.raw_metric),
                "threshold": float(t.metadata.get("threshold", HIGH)),
                "support": t.support,
                "stats": t.metadata.get("stats") or {},
                "region_summary": tsummary,
                "map_metrics": map_metrics(tmap, height, width, mask),
                "elapsed_s": trufor_elapsed,
                "cached": cached,
            }
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sid, "expert": "trufor",
                             "error": repr(exc)})
        try:
            started = time.perf_counter()
            m = pim.analyze(image)
            pim_elapsed = round(time.perf_counter() - started, 3)
            msummary = pim.region_summary(image_shape=(height, width))
            mmap = pim._last_map
            cached = bool(getattr(pim, "timings", [{}])[-1].get("cached"))
            rec["pim"] = {
                "threshold": float(m.metadata.get("threshold", HIGH)),
                "stats": m.metadata.get("stats") or {},
                "region_summary": msummary,
                "map_metrics": map_metrics(mmap, height, width, mask),
                "elapsed_s": pim_elapsed,
                "cached": cached,
            }
        except Exception as exc:  # noqa: BLE001
            failures.append({"sample_id": sid, "expert": "pim",
                             "error": repr(exc)})
        existing_records[sid] = rec
        with (out / "expert_records.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        elapsed = time.perf_counter() - run_started
        done = len(existing_records)
        avg = elapsed / max(1, done)
        eta = avg * (len(samples) - done)
        print(f"[{index}/{len(samples)}] {sid} "
              f"probe={rec.get('probe', {}).get('score')} "
              f"trufor={rec.get('trufor', {}).get('score')} "
              f"pim_high={((rec.get('pim') or {}).get('map_metrics') or {}).get('high_fraction')} "
              f"elapsed={elapsed:.1f}s eta={eta:.0f}s", flush=True)

    records = [existing_records[s["sample_id"]] for s in samples
               if s["sample_id"] in existing_records]
    _write_json(out / "expert_records.json", records)
    _write_json(out / "failures.json", failures)
    for name, key in (("A_probe", "probe"), ("B_trufor", "trufor"),
                      ("C_pim", "pim")):
        group_records = []
        for rec in records:
            if key not in rec:
                continue
            entry = {k: v for k, v in rec.items()
                     if k not in ("probe", "trufor", "pim")}
            entry[key] = rec[key]
            group_records.append(entry)
        _write_json(out / name / "records.json", group_records)
    _write_json(out / "run_meta.json", {
        "schema": "base200_experts_14142/1",
        "batch": args.batch,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(records), "failed": len(failures),
        "probe_threshold": HIGH, "trufor_threshold": HIGH,
        "pim_map_threshold": HIGH, "pim_rule":
            "map>=0.5; candidate bbox from high pixels; hit if bbox IoU>=0.1",
        "cache_dir": str(cache),
        "fresh_cache": bool(args.fresh_cache),
        "environment": env_info(),
    })
    print(f"done: {out} ({len(records)} records, {len(failures)} failures)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
