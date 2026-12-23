#!/usr/bin/env python3
"""§14.171 pilot50 single-expert runner (groups A PROBE, B TruFor, C PIM).

Inference sees only anonymous images from the manifest; ground truth and
masks are never read here.  Raw maps are stored in the shared pilot cache
(TRUFOR_RESULTS/PIM_RESULTS) so Agent groups D/E reuse exactly the same
measurements, and PROBE results are written to probe_cache.json for D/E.
"""
from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import (  # noqa: E402
    HIGH, env_info, image_hash, setup_runtime_env,
)
from state_machine.candidate_regions import build_candidates  # noqa: E402
from state_machine.candidate_policy import candidate_strength_assessment  # noqa: E402
from utils.score_semantics import raw_score_band  # noqa: E402
from utils.eval_batch_records import (  # noqa: E402
    DEFAULT_REUSE_SOURCE, batch_record_counts, merge_batch_records,
    write_records_aligned,
)



def _gpu_monitor_start(interval_s: float = 0.15):
    """Background nvidia-smi memory sampler for accurate batch peak VRAM."""
    stop = threading.Event()
    samples = []

    def loop():
        while not stop.is_set():
            now = datetime.now().isoformat(timespec="seconds")
            try:
                out = __import__("subprocess").check_output([
                    "nvidia-smi", "--query-gpu=memory.used",
                    "--format=csv,noheader,nounits"], text=True, timeout=5)
                vals = [int(x.strip()) for x in out.strip().splitlines()
                        if x.strip().isdigit()]
                if vals:
                    samples.append({"t": now, "used_mb": max(vals)})
            except Exception:  # noqa: BLE001
                pass
            stop.wait(interval_s)

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()

    def finish():
        stop.set()
        thread.join(timeout=2)
        return {
            "samples_n": len(samples),
            "peak_used_mb": max((x["used_mb"] for x in samples), default=None),
            "min_used_mb": min((x["used_mb"] for x in samples), default=None),
            "last_used_mb": samples[-1]["used_mb"] if samples else None,
        }
    return finish

def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict]:
    out = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
    return out


def _result_dict(result) -> dict:
    if hasattr(result, "__dataclass_fields__"):
        from dataclasses import asdict
        return asdict(result)
    if hasattr(result, "__dict__"):
        return dict(vars(result))
    return dict(result)


def _color_map(array, out_path: Path, target_hw=None) -> None:
    if array is None:
        return
    arr = np.asarray(array, dtype=np.float64)
    if target_hw is not None and arr.shape[:2] != tuple(target_hw):
        arr = cv2.resize(arr, (int(target_hw[1]), int(target_hw[0])),
                         interpolation=cv2.INTER_LINEAR)
    scaled = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    colored = cv2.applyColorMap(scaled, cv2.COLORMAP_JET)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), colored)


def _candidate_summary(candidates: list[dict]) -> list[dict]:
    out = []
    for cand in candidates or []:
        strength = candidate_strength_assessment(cand)
        out.append({
            "candidate_id": cand.get("candidate_id"),
            "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
            "bbox_pixels": cand.get("bbox_pixels"),
            "sources": cand.get("sources"),
            "mean_response": cand.get("mean_response"),
            "area_fraction": cand.get("area_fraction"),
            "high_response_pixels": cand.get("high_response_pixels"),
            "reliability": cand.get("reliability"),
            "reliability_source": cand.get("reliability_source"),
            "rank_score": cand.get("rank_score"),
            "strong_candidate": bool(strength.get("strong_candidate")),
            "strength_basis": strength.get("strength_basis"),
            "strong_basis": strength.get("strength_basis"),
            "per_source": strength.get("per_source"),
            "aligned_evidence": cand.get("aligned_evidence"),
            "overlap": cand.get("overlap"),
        })
    return out


def _load_probe_cache(path: Path | None) -> dict:
    if path and path.exists():
        try:
            return _read_json(path)
        except Exception:  # noqa: BLE001
            return {}
    return {}


def run_probe(samples, images, out: Path, probe_cache_path: Path | None):
    from main import build_probe_expert
    probe = build_probe_expert("qwen")
    if probe is None:
        raise SystemExit("PROBE unavailable")
    # Load once before per-image timing; cold load recorded separately.
    t_load = time.perf_counter()
    probe.preload()
    load_s = round(time.perf_counter() - t_load, 3)
    probe_cache = _load_probe_cache(probe_cache_path)
    records = []
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        image = images[sid]
        t0 = time.perf_counter()
        result = probe.analyze(image)
        elapsed = round(time.perf_counter() - t0, 4)
        score = float(result.raw_metric)
        band = raw_score_band(score)
        rec = {
            "group": "A_probe",
            "sample_id": sid,
            "batch": sample.get("batch"),
            "order": sample.get("order"),
            "path": sample.get("path"),
            "image_sha256": image_hash(image),
            "image_size": [int(image.shape[0]), int(image.shape[1])],
            "probe": {
                "raw_score": score,
                "threshold": HIGH,
                "decision": "Fake" if score >= HIGH else "Real",
                "direction": "higher_is_fake",
                "band": band.get("english") if band else None,
                "band_label": band.get("label") if band else None,
                "band_range": band.get("range") if band else None,
                "support": result.support,
                "strength": result.strength,
                "elapsed_s": elapsed,
                "metadata": result.metadata,
            },
        }
        records.append(rec)
        probe_cache[sid] = _result_dict(result)
        with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if probe_cache_path:
            _write_json(probe_cache_path, probe_cache)
        print(f"[A {index}/{len(samples)}] {sid} score={score:.6f} "
              f"decision={rec['probe']['decision']} band={rec['probe']['band']} "
              f"elapsed={elapsed}s", flush=True)
    timings = {"model_load_s": load_s}
    return records, timings


def run_trufor(samples, images, out: Path, cache: Path):
    from experts.trufor import TruForExpert
    trufor = TruForExpert(device="cuda")
    out.mkdir(parents=True, exist_ok=True)
    # Batch inference in one subprocess for this batch of 25 (same cache format
    # as per-image analyze_many/_score; one real forward per image).
    t0 = time.perf_counter()
    results = trufor.analyze_many(
        {s["sample_id"]: images[s["sample_id"]] for s in samples})
    batch_elapsed = round(time.perf_counter() - t0, 3)
    records = []
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        image = images[sid]
        h, w = image.shape[:2]
        result = results[sid]
        key = trufor.cache_key(image)
        cache_path = cache / "trufor_raw" / key / "result.npz"
        arrays = dict(np.load(cache_path, allow_pickle=True)) if cache_path.exists() else {}
        if arrays:
            trufor._last = arrays
        region = trufor.region_summary(image_shape=(h, w)) if arrays else {}
        maps = trufor.delivered_maps() if arrays else {"map": None, "conf": None}
        candidates = build_candidates(
            {"trufor_expert": {"map": maps.get("map"),
                               "conf": maps.get("conf")}},
            h, w,
            source_labels={"trufor_expert": "trufor"},
            evidence_ids={"trufor_expert": f"E-trufor-{key[:10]}"},
            max_candidates=5) if maps.get("map") is not None else []
        cand_summary = _candidate_summary(candidates)
        strong_any = any(c["strong_candidate"] for c in cand_summary)
        strength_basis = (cand_summary[0]["strength_basis"] if cand_summary
                          else "no high-response candidate (map>=0.5)")
        score = float(result.raw_metric)
        # Save visual maps (diagnostic heatmaps) alongside raw cache path.
        maps_dir = out / "maps"
        _color_map(maps.get("map"), maps_dir / f"{sid}__trufor_anomaly.png", (h, w))
        _color_map(maps.get("conf"), maps_dir / f"{sid}__trufor_reliability.png", (h, w))
        rec = {
            "group": "B_trufor",
            "sample_id": sid,
            "batch": sample.get("batch"),
            "order": sample.get("order"),
            "path": sample.get("path"),
            "image_sha256": image_hash(image),
            "image_size": [int(h), int(w)],
            "trufor": {
                "score": score,
                "threshold": HIGH,
                "local_decision": "Tampered" if score >= HIGH else "Not tampered",
                "support": result.support,
                "stats": result.metadata.get("stats") or {},
                "region_summary": region,
                "strong_candidate": bool(strong_any),
                "strength_basis": strength_basis,
                "strong_basis": strength_basis,
                "candidates": cand_summary,
                "map_cache_path": str(cache_path),
                "anomaly_map_png": str((maps_dir / f"{sid}__trufor_anomaly.png").relative_to(ROOT)),
                "reliability_map_png": str((maps_dir / f"{sid}__trufor_reliability.png").relative_to(ROOT)),
                "cache_key": key,
                "batch_elapsed_s": batch_elapsed if index == 1 else None,
                "per_image_mean_s": round(batch_elapsed / max(1, len(samples)), 4),
            },
        }
        records.append(rec)
        with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[B {index}/{len(samples)}] {sid} score={score:.6f} "
              f"decision={rec['trufor']['local_decision']} "
              f"strong={rec['trufor']['strong_candidate']} "
              f"cands={len(cand_summary)} batch_elapsed={batch_elapsed}s", flush=True)
    timings = {
        "batch_elapsed_s": batch_elapsed,
        "batch_images": len(samples),
        "per_image_mean_s": round(batch_elapsed / max(1, len(samples)), 4),
        "trufor_timings": list(getattr(trufor, "timings", [])),
    }
    return records, timings


def run_pim(samples, images, out: Path, cache: Path):
    from experts.pim import PIMExpert
    pim = PIMExpert(device="cuda")
    out.mkdir(parents=True, exist_ok=True)
    records = []
    t_all0 = time.perf_counter()
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        image = images[sid]
        h, w = image.shape[:2]
        before_t = len(getattr(pim, "_timings", []))
        t0 = time.perf_counter()
        result = pim.analyze(image)
        elapsed = round(time.perf_counter() - t0, 4)
        map_array = pim._last_map
        key = pim._cache_key(image)
        cache_path = cache / "pim_raw" / key / "map.npz"
        region = pim.region_summary(image_shape=(h, w))
        candidates = build_candidates(
            {"pim_expert": {"map": map_array, "conf": None}},
            h, w,
            source_labels={"pim_expert": "pim"},
            evidence_ids={"pim_expert": f"E-pim-{key[:10]}"},
            max_candidates=5) if map_array is not None else []
        cand_summary = _candidate_summary(candidates)
        # No image-level classification is constructed for PIM; threshold
        # diagnostics are saved separately as diagnostic map presence only.
        thresholds = {}
        if map_array is not None:
            arr = np.asarray(map_array, dtype=np.float64)
            for th in (0.5, 0.75, 0.9):
                high = arr >= th
                thresholds[str(th)] = {
                    "has_high": bool(high.any()),
                    "high_fraction": float(high.mean()),
                    "high_pixels": int(high.sum()),
                    "peak": float(arr.max()),
                }
        maps_dir = out / "maps"
        _color_map(map_array, maps_dir / f"{sid}__pim_response.png", (h, w))
        rec = {
            "group": "C_pim",
            "sample_id": sid,
            "batch": sample.get("batch"),
            "order": sample.get("order"),
            "path": sample.get("path"),
            "image_sha256": image_hash(image),
            "image_size": [int(h), int(w)],
            "pim": {
                "has_image_level_score": False,
                "raw_metric": None,
                "threshold": HIGH,
                "has_high_response": bool(thresholds.get("0.5", {}).get("has_high")),
                "stats": result.metadata.get("stats") or {},
                "region_summary": region,
                "threshold_diagnostics": thresholds,
                "strong_candidate": any(c["strong_candidate"] for c in cand_summary),
                "candidates": cand_summary,
                "map_cache_path": str(cache_path),
                "response_map_png": str((maps_dir / f"{sid}__pim_response.png").relative_to(ROOT)),
                "cache_key": key,
                "elapsed_s": elapsed,
                "timings_delta": list(getattr(pim, "_timings", [])[before_t:]),
            },
        }
        records.append(rec)
        with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[C {index}/{len(samples)}] {sid} high={rec['pim']['has_high_response']} "
              f"peak={rec['pim']['stats'].get('anomaly_peak')} "
              f"high_frac={rec['pim']['stats'].get('high_response_fraction')} "
              f"cands={len(cand_summary)} elapsed={elapsed}s", flush=True)
    timings = {
        "batch_elapsed_s": round(time.perf_counter() - t_all0, 3),
        "pim_timings": list(getattr(pim, "_timings", [])),
    }
    return records, timings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=("A", "B", "C"), required=True)
    ap.add_argument("--samples", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache-dir", type=Path, required=True)
    ap.add_argument("--probe-cache", type=Path, default=None)
    ap.add_argument("--force", action="store_true",
                    help="ignore existing records.jsonl and re-run this batch")
    ap.add_argument("--schema", default="pilot50_expert_run_14171/1",
                    help="run_meta schema label for this evaluation run")
    ap.add_argument("--reuse-source", default=DEFAULT_REUSE_SOURCE,
                    help="provenance label for pre-existing reused records")
    args = ap.parse_args()
    cache = setup_runtime_env(args.cache_dir)
    payload = _read_json(args.samples)
    samples = payload["samples"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "records.jsonl"
    failures_path = out / "failures.json"
    if args.force and records_path.exists():
        records_path.unlink()
        for fname in ("records.json", "batch_done.json", "run_meta.json"):
            q = out / fname
            if q.exists():
                q.unlink()
    existing = {r["sample_id"]: r for r in _read_jsonl(records_path)}
    pending = [s for s in samples if s["sample_id"] not in existing]
    reused_preview = [s["sample_id"] for s in samples if s["sample_id"] in existing]
    if reused_preview:
        print(f"[reuse {args.group}] {len(reused_preview)} existing record(s) "
              f"preserved: {','.join(reused_preview)} source={args.reuse_source}",
              flush=True)
    images = {}
    failures = []
    for s in pending:
        p = ROOT / s["path"]
        img = cv2.imread(str(p))
        if img is None:
            failures.append({"sample_id": s["sample_id"], "error": "image unreadable",
                             "path": str(p)})
        else:
            images[s["sample_id"]] = img
    if failures:
        _write_json(failures_path, failures)
        raise SystemExit(f"image load failures: {failures}")
    started_at = datetime.now().isoformat(timespec="seconds")
    t0 = time.perf_counter()
    gpu_finish = _gpu_monitor_start()
    if pending:
        if args.group == "A":
            new_records, timings = run_probe(
                pending, images, out, args.probe_cache)
        elif args.group == "B":
            new_records, timings = run_trufor(pending, images, out, cache)
        else:
            new_records, timings = run_pim(pending, images, out, cache)
        if args.probe_cache and args.group == "A":
            # run_probe already persisted per sample; ensure final merge exists
            pass
    else:
        new_records, timings = [], {"skipped_existing": len(existing)}
    all_records, reused_ids = merge_batch_records(
        samples, existing, new_records, reuse_source=args.reuse_source)
    write_records_aligned(out, all_records)
    counts = batch_record_counts(all_records, reused_ids)
    _write_json(out / "failures.json", failures)
    _write_json(out / "run_meta.json", {
        "schema": args.schema,
        "group": args.group,
        "samples": str(args.samples),
        "n_requested": len(samples),
        "n_records": len(all_records),
        "n_resumed": len(samples) - len(pending),
        "n_new_inferred": counts["n_new_inferred"],
        "n_reused": counts["n_reused"],
        "reused_sample_ids": counts["reused_sample_ids"],
        "reuse_source": args.reuse_source if reused_ids else None,
        "n_failed": len(failures),
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "gpu_summary": gpu_finish(),
        "cache_dir": str(cache),
        "probe_cache": str(args.probe_cache) if args.probe_cache else None,
        "timings": timings,
        "environment": env_info(),
        "git_commit": env_info().get("git_commit"),
        "git_branch": env_info().get("git_branch"),
    })
    # Mark completion for resume.
    _write_json(out / "batch_done.json", {
        "group": args.group, "n_records": len(all_records),
        "n_requested": len(samples), "done": len(all_records) == len(samples),
        "n_new_inferred": counts["n_new_inferred"],
        "n_reused": counts["n_reused"],
        "reused_sample_ids": counts["reused_sample_ids"],
        "finished_at": datetime.now().isoformat(timespec="seconds"),
    })
    print(f"done {args.group}: {len(all_records)}/{len(samples)} "
          f"new={counts['n_new_inferred']} reused={counts['n_reused']} "
          f"failures={len(failures)}", flush=True)
    return 0 if len(all_records) == len(samples) and not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
