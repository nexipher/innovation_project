#!/usr/bin/env python3
"""§14.200.5 ABC single-expert persistent batch runner for frozen benchmark2000.

Loads PROBE / TruFor / PIM once per group and processes allocated batches
(001..100, 20 images each) sequentially, writing independent per-batch records,
maps, failures, run_meta and batch_done markers. Raw TruFor/PIM maps are stored
in the shared EXP/expert_cache so F/G/D/E read the exact same cache files.
Resumable by batch + partial records. Anonymous images only; masks/truth are
never read by experts.
"""
from __future__ import annotations
import argparse, json, sys, time
from datetime import datetime
from pathlib import Path
import cv2

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
from eval200_14142_common import (HIGH, env_info, image_hash, setup_runtime_env)
from run_pilot50_experts_14171 import (
    _candidate_summary, _color_map, _gpu_monitor_start, _read_json, _read_jsonl,
    _result_dict, _write_json, _load_probe_cache,
)
from state_machine.candidate_regions import build_candidates
from utils.eval_batch_records import batch_record_counts, merge_batch_records, write_records_aligned
from utils.score_semantics import raw_score_band
from benchmark2000_progress import update_progress


def log(msg: str):
    C.LOGS.mkdir(parents=True, exist_ok=True)
    line = f"[{C.ts()}] {msg}"
    print(line, flush=True)
    with (C.LOGS / "experts.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load_batch_samples(batch: int):
    return C.jload(C.batch_path(batch))["samples"]


def pending_and_done(batch_dir: Path, samples):
    existing = {r["sample_id"]: r for r in _read_jsonl(batch_dir / "records.jsonl")}
    pending = [s for s in samples if s["sample_id"] not in existing]
    return existing, pending


def run_group_a(batches, probe_cache_path: Path):
    from main import build_probe_expert
    probe = build_probe_expert("qwen")
    if probe is None:
        raise SystemExit("PROBE unavailable")
    t_load = time.perf_counter(); probe.preload(); load_s = round(time.perf_counter() - t_load, 3)
    log(f"A probe loaded in {load_s}s")
    probe_cache = _load_probe_cache(probe_cache_path)
    for batch in batches:
        samples = load_batch_samples(batch)
        out = C.group_out_dir("A_probe", batch); out.mkdir(parents=True, exist_ok=True)
        existing, pending = pending_and_done(out, samples)
        if not pending:
            if not (out / "batch_done.json").exists():
                _write_json(out / "batch_done.json", {
                    "group": "A_probe", "batch": batch, "n_records": len(existing),
                    "n_requested": len(samples), "done": len(existing) == len(samples),
                    "finished_at": C.ts(), "resumed_complete": True})
            log(f"A batch{batch:03d} already complete ({len(existing)}/{len(samples)})")
            continue
        images = {}
        failures = []
        for s in pending:
            img = cv2.imread(s["path"])
            if img is None:
                failures.append({"sample_id": s["sample_id"], "error": "image unreadable", "path": s["path"]})
            else:
                images[s["sample_id"]] = img
        t0 = time.perf_counter(); new_records = []
        for index, s in enumerate(pending, 1):
            sid = s["sample_id"]; image = images[sid]
            t = time.perf_counter(); result = probe.analyze(image); elapsed = round(time.perf_counter() - t, 4)
            score = float(result.raw_metric); band = raw_score_band(score)
            rec = {
                "group": "A_probe", "sample_id": sid, "batch": s.get("batch"),
                "order": s.get("order"), "path": s.get("path"),
                "image_sha256": image_hash(image),
                "image_size": [int(image.shape[0]), int(image.shape[1])],
                "probe": {
                    "raw_score": score, "threshold": HIGH,
                    "decision": "Fake" if score >= HIGH else "Real",
                    "direction": "higher_is_fake",
                    "band": band.get("english") if band else None,
                    "band_label": band.get("label") if band else None,
                    "band_range": band.get("range") if band else None,
                    "support": result.support, "strength": result.strength,
                    "elapsed_s": elapsed, "metadata": result.metadata,
                },
                "cached": bool(getattr(probe, "timings", [{}])[-1].get("cached")) if getattr(probe, "timings", None) else False,
            }
            new_records.append(rec)
            probe_cache[sid] = _result_dict(result)
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[A b{batch:03d} {index}/{len(pending)}] {sid} score={score:.6f} decision={rec['probe']['decision']} elapsed={elapsed}s", flush=True)
        _write_json(probe_cache_path, probe_cache)
        all_records, reused_ids = merge_batch_records(samples, existing, new_records)
        write_records_aligned(out, all_records)
        _write_json(out / "failures.json", failures)
        counts = batch_record_counts(all_records, reused_ids)
        batch_elapsed = round(time.perf_counter() - t0, 3)
        _write_json(out / "run_meta.json", {
            "schema": "benchmark2000_expert_cache_14200/1", "group": "A", "batch": batch,
            "samples": str(C.batch_path(batch)), "n_requested": len(samples),
            "n_records": len(all_records), "n_resumed": len(samples) - len(pending),
            "n_new_inferred": counts["n_new_inferred"], "n_reused": counts["n_reused"],
            "reused_sample_ids": counts["reused_sample_ids"], "n_failed": len(failures),
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "elapsed_s": batch_elapsed, "timings": {"model_load_s": load_s},
            "cache_dir": str(C.EXPERT_CACHE), "probe_cache": str(probe_cache_path),
            "environment": env_info(), "git_commit": C.git_cmd("rev-parse", "HEAD"),
            "git_branch": C.git_cmd("rev-parse", "--abbrev-ref", "HEAD")})
        _write_json(out / "batch_done.json", {
            "group": "A_probe", "batch": batch, "n_records": len(all_records),
            "n_requested": len(samples), "done": len(all_records) == len(samples),
            "n_new_inferred": counts["n_new_inferred"], "n_reused": counts["n_reused"],
            "finished_at": C.ts()})
        log(f"A batch{batch:03d} done {len(all_records)}/{len(samples)} new={counts['n_new_inferred']} elapsed={batch_elapsed}s failures={len(failures)}")
        update_progress("A_probe", batch, {"n_records": len(all_records), "n_requested": len(samples), "n_new": counts['n_new_inferred'], "n_reused": counts['n_reused'], "wall_elapsed_s": batch_elapsed, "failures": len(failures)}, event="batch_done", stage="14.200.5")


def run_group_b(batches, cache: Path):
    from experts.trufor import TruForExpert
    trufor = TruForExpert(device="cuda")
    log("B TruFor loaded")
    for batch in batches:
        samples = load_batch_samples(batch)
        out = C.group_out_dir("B_trufor", batch); out.mkdir(parents=True, exist_ok=True)
        existing, pending = pending_and_done(out, samples)
        if not pending:
            if not (out / "batch_done.json").exists():
                _write_json(out / "batch_done.json", {
                    "group": "B_trufor", "batch": batch, "n_records": len(existing),
                    "n_requested": len(samples), "done": len(existing) == len(samples),
                    "finished_at": C.ts(), "resumed_complete": True})
            log(f"B batch{batch:03d} already complete ({len(existing)}/{len(samples)})")
            continue
        images = {}
        failures = []
        for s in pending:
            img = cv2.imread(s["path"])
            if img is None:
                failures.append({"sample_id": s["sample_id"], "error": "image unreadable", "path": s["path"]})
            else:
                images[s["sample_id"]] = img
        t0 = time.perf_counter()
        results = trufor.analyze_many({s["sample_id"]: images[s["sample_id"]] for s in pending if s["sample_id"] in images})
        batch_elapsed = round(time.perf_counter() - t0, 3)
        maps_dir = out / "maps"; new_records = []
        for index, s in enumerate(pending, 1):
            sid = s["sample_id"]; image = images[sid]; h, w = image.shape[:2]
            result = results[sid]; key = trufor.cache_key(image)
            cache_path = cache / "trufor_raw" / key / "result.npz"
            import numpy as np
            arrays = dict(np.load(cache_path, allow_pickle=True)) if cache_path.exists() else {}
            if arrays:
                trufor._last = arrays
            region = trufor.region_summary(image_shape=(h, w)) if arrays else {}
            maps = trufor.delivered_maps() if arrays else {"map": None, "conf": None}
            candidates = build_candidates(
                {"trufor_expert": {"map": maps.get("map"), "conf": maps.get("conf")}},
                h, w, source_labels={"trufor_expert": "trufor"},
                evidence_ids={"trufor_expert": f"E-trufor-{key[:10]}"},
                max_candidates=5) if maps.get("map") is not None else []
            cand_summary = _candidate_summary(candidates)
            strong_any = any(c["strong_candidate"] for c in cand_summary)
            strength_basis = (cand_summary[0]["strength_basis"] if cand_summary
                              else "no high-response candidate (map>=0.5)")
            score = float(result.raw_metric)
            _color_map(maps.get("map"), maps_dir / f"{sid}__trufor_anomaly.png", (h, w))
            _color_map(maps.get("conf"), maps_dir / f"{sid}__trufor_reliability.png", (h, w))
            rec = {
                "group": "B_trufor", "sample_id": sid, "batch": s.get("batch"),
                "order": s.get("order"), "path": s.get("path"),
                "image_sha256": image_hash(image), "image_size": [int(h), int(w)],
                "trufor": {
                    "score": score, "threshold": HIGH,
                    "local_decision": "Tampered" if score >= HIGH else "Not tampered",
                    "support": result.support, "stats": result.metadata.get("stats") or {},
                    "region_summary": region, "strong_candidate": bool(strong_any),
                    "strength_basis": strength_basis, "strong_basis": strength_basis,
                    "candidates": cand_summary, "map_cache_path": str(cache_path),
                    "anomaly_map_png": str((maps_dir / f"{sid}__trufor_anomaly.png").relative_to(ROOT)),
                    "reliability_map_png": str((maps_dir / f"{sid}__trufor_reliability.png").relative_to(ROOT)),
                    "cache_key": key, "batch_elapsed_s": batch_elapsed if index == 1 else None,
                    "per_image_mean_s": round(batch_elapsed / max(1, len(pending)), 4),
                },
            }
            new_records.append(rec)
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[B b{batch:03d} {index}/{len(pending)}] {sid} score={score:.6f} decision={rec['trufor']['local_decision']} strong={rec['trufor']['strong_candidate']} cands={len(cand_summary)}", flush=True)
        all_records, reused_ids = merge_batch_records(samples, existing, new_records)
        write_records_aligned(out, all_records)
        _write_json(out / "failures.json", failures)
        counts = batch_record_counts(all_records, reused_ids)
        _write_json(out / "run_meta.json", {
            "schema": "benchmark2000_expert_cache_14200/1", "group": "B", "batch": batch,
            "samples": str(C.batch_path(batch)), "n_requested": len(samples),
            "n_records": len(all_records), "n_resumed": len(samples) - len(pending),
            "n_new_inferred": counts["n_new_inferred"], "n_reused": counts["n_reused"],
            "reused_sample_ids": counts["reused_sample_ids"], "n_failed": len(failures),
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "elapsed_s": batch_elapsed,
            "timings": {"batch_elapsed_s": batch_elapsed, "batch_images": len(pending),
                        "per_image_mean_s": round(batch_elapsed / max(1, len(pending)), 4),
                        "trufor_timings": list(getattr(trufor, "timings", []))},
            "cache_dir": str(cache), "environment": env_info(),
            "git_commit": C.git_cmd("rev-parse", "HEAD"),
            "git_branch": C.git_cmd("rev-parse", "--abbrev-ref", "HEAD")})
        _write_json(out / "batch_done.json", {
            "group": "B_trufor", "batch": batch, "n_records": len(all_records),
            "n_requested": len(samples), "done": len(all_records) == len(samples),
            "finished_at": C.ts()})
        log(f"B batch{batch:03d} done {len(all_records)}/{len(samples)} elapsed={batch_elapsed}s failures={len(failures)}")
        update_progress("B_trufor", batch, {"n_records": len(all_records), "n_requested": len(samples), "n_new": counts['n_new_inferred'], "n_reused": counts['n_reused'], "wall_elapsed_s": batch_elapsed, "failures": len(failures)}, event="batch_done", stage="14.200.5")


def run_group_c(batches, cache: Path):
    from experts.pim import PIMExpert
    import numpy as np
    pim = PIMExpert(device="cuda")
    log("C PIM loaded")
    for batch in batches:
        samples = load_batch_samples(batch)
        out = C.group_out_dir("C_pim", batch); out.mkdir(parents=True, exist_ok=True)
        existing, pending = pending_and_done(out, samples)
        if not pending:
            if not (out / "batch_done.json").exists():
                _write_json(out / "batch_done.json", {
                    "group": "C_pim", "batch": batch, "n_records": len(existing),
                    "n_requested": len(samples), "done": len(existing) == len(samples),
                    "finished_at": C.ts(), "resumed_complete": True})
            log(f"C batch{batch:03d} already complete ({len(existing)}/{len(samples)})")
            continue
        failures = []; new_records = []; maps_dir = out / "maps"
        t_all0 = time.perf_counter()
        for index, s in enumerate(pending, 1):
            sid = s["sample_id"]; img = cv2.imread(s["path"])
            if img is None:
                failures.append({"sample_id": sid, "error": "image unreadable"}); continue
            h, w = img.shape[:2]
            before_t = len(getattr(pim, "_timings", []))
            t0 = time.perf_counter(); result = pim.analyze(img); elapsed = round(time.perf_counter() - t0, 4)
            map_array = pim._last_map; key = pim._cache_key(img)
            cache_path = cache / "pim_raw" / key / "map.npz"
            region = pim.region_summary(image_shape=(h, w))
            candidates = build_candidates(
                {"pim_expert": {"map": map_array, "conf": None}}, h, w,
                source_labels={"pim_expert": "pim"},
                evidence_ids={"pim_expert": f"E-pim-{key[:10]}"},
                max_candidates=5) if map_array is not None else []
            cand_summary = _candidate_summary(candidates)
            thresholds = {}
            if map_array is not None:
                arr = np.asarray(map_array, dtype=np.float64)
                for th in (0.5, 0.75, 0.9):
                    high = arr >= th
                    thresholds[str(th)] = {"has_high": bool(high.any()),
                                           "high_fraction": float(high.mean()),
                                           "high_pixels": int(high.sum()),
                                           "peak": float(arr.max())}
            _color_map(map_array, maps_dir / f"{sid}__pim_response.png", (h, w))
            rec = {
                "group": "C_pim", "sample_id": sid, "batch": s.get("batch"),
                "order": s.get("order"), "path": s.get("path"),
                "image_sha256": image_hash(img), "image_size": [int(h), int(w)],
                "pim": {
                    "has_image_level_score": False, "raw_metric": None, "threshold": HIGH,
                    "has_high_response": bool(thresholds.get("0.5", {}).get("has_high")),
                    "stats": result.metadata.get("stats") or {}, "region_summary": region,
                    "threshold_diagnostics": thresholds,
                    "strong_candidate": any(c["strong_candidate"] for c in cand_summary),
                    "candidates": cand_summary, "map_cache_path": str(cache_path),
                    "response_map_png": str((maps_dir / f"{sid}__pim_response.png").relative_to(ROOT)),
                    "cache_key": key, "elapsed_s": elapsed,
                    "timings_delta": list(getattr(pim, "_timings", [])[before_t:]),
                },
            }
            new_records.append(rec)
            with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[C b{batch:03d} {index}/{len(pending)}] {sid} high={rec['pim']['has_high_response']} peak={rec['pim']['stats'].get('anomaly_peak')} elapsed={elapsed}s", flush=True)
        batch_elapsed = round(time.perf_counter() - t_all0, 3)
        all_records, reused_ids = merge_batch_records(samples, existing, new_records)
        write_records_aligned(out, all_records)
        _write_json(out / "failures.json", failures)
        counts = batch_record_counts(all_records, reused_ids)
        _write_json(out / "run_meta.json", {
            "schema": "benchmark2000_expert_cache_14200/1", "group": "C", "batch": batch,
            "samples": str(C.batch_path(batch)), "n_requested": len(samples),
            "n_records": len(all_records), "n_resumed": len(samples) - len(pending),
            "n_new_inferred": counts["n_new_inferred"], "n_reused": counts["n_reused"],
            "reused_sample_ids": counts["reused_sample_ids"], "n_failed": len(failures),
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "finished_at": datetime.now().isoformat(timespec="seconds"),
            "elapsed_s": batch_elapsed,
            "timings": {"batch_elapsed_s": batch_elapsed, "pim_timings": list(getattr(pim, "_timings", []))},
            "cache_dir": str(cache), "environment": env_info(),
            "git_commit": C.git_cmd("rev-parse", "HEAD"),
            "git_branch": C.git_cmd("rev-parse", "--abbrev-ref", "HEAD")})
        _write_json(out / "batch_done.json", {
            "group": "C_pim", "batch": batch, "n_records": len(all_records),
            "n_requested": len(samples), "done": len(all_records) == len(samples),
            "finished_at": C.ts()})
        log(f"C batch{batch:03d} done {len(all_records)}/{len(samples)} elapsed={batch_elapsed}s failures={len(failures)}")
        update_progress("C_pim", batch, {"n_records": len(all_records), "n_requested": len(samples), "n_new": counts['n_new_inferred'], "n_reused": counts['n_reused'], "wall_elapsed_s": batch_elapsed, "failures": len(failures)}, event="batch_done", stage="14.200.5")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=("A", "B", "C"), required=True)
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--cache-dir", type=Path, default=C.EXPERT_CACHE)
    ap.add_argument("--probe-cache", type=Path,
                    default=C.EXPERT_MEAS / "probe_cache.json")
    args = ap.parse_args()
    C.ensure_dirs()
    if args.group == "A":
        (C.EXPERT_MEAS / "A_probe").mkdir(parents=True, exist_ok=True)
    elif args.group == "B":
        (C.EXPERT_MEAS / "B_trufor").mkdir(parents=True, exist_ok=True)
    else:
        (C.EXPERT_MEAS / "C_pim").mkdir(parents=True, exist_ok=True)
    cache = setup_runtime_env(args.cache_dir.resolve())
    batches = list(range(args.batch_start, args.batch_end + 1))
    if args.group == "A":
        run_group_a(batches, args.probe_cache.resolve())
    elif args.group == "B":
        run_group_b(batches, cache)
    else:
        run_group_c(batches, cache)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
