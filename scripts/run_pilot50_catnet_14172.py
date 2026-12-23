#!/usr/bin/env python3
"""§14.172 CAT-Net single-expert runner on §14.171 pilot50 (CPU/GPU).

Reuses the official CAT-Net repository and CAT_full_v2.pth.tar IJCV weights
with the official RGB + DCT-volume + quantization-table preprocessing
(`Splicing.data.AbstractDataset._create_tensor`, JPEG DCT coefficients read
directly via jpegio, no re-encoding).  Inference sees only the anonymous
manifest image paths; truth/masks are never read here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval200_14142_common import env_info, image_hash, setup_runtime_env  # noqa: E402
from state_machine.candidate_regions import build_candidates  # noqa: E402
from utils.eval_batch_records import (  # noqa: E402
    DEFAULT_REUSE_SOURCE, batch_record_counts, merge_batch_records,
    write_records_aligned,
)

EXP = ROOT / "sft_data/catnet_pilot50_14172_20261222"
DEFAULT_REPO = Path("/root/autodl-tmp/third_party/CAT-Net")
DEFAULT_WEIGHTS = DEFAULT_REPO / "output/splicing_dataset/CAT_full/CAT_full_v2.pth.tar"
DEFAULT_CFG = DEFAULT_REPO / "experiments/CAT_full.yaml"
HIGH = 0.5


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict]:
    out = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
    return out


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _gpu_monitor_start(interval_s: float = 0.15):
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


def _color_map(array: np.ndarray, out_path: Path) -> None:
    arr = np.clip(np.asarray(array, dtype=np.float64) * 255.0, 0, 255).astype(np.uint8)
    colored = cv2.applyColorMap(arr, cv2.COLORMAP_JET)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), colored)


def _load_official_model(repo: Path, cfg_path: Path, weights: Path, device: str):
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from lib.config import config, update_config
    from lib import models as cat_models

    args = argparse.Namespace(
        cfg=str(cfg_path),
        opts=["MODEL.PRETRAINED_RGB", "", "MODEL.PRETRAINED_DCT", ""],
    )
    update_config(config, args)
    torch.backends.cudnn.benchmark = bool(config.CUDNN.BENCHMARK)
    torch.backends.cudnn.deterministic = bool(config.CUDNN.DETERMINISTIC)
    torch.backends.cudnn.enabled = bool(config.CUDNN.ENABLED)
    model = cat_models.network_CAT.CAT_Net(config)
    ckpt = torch.load(str(weights), map_location="cpu")
    state = ckpt.get("state_dict", ckpt) if isinstance(ckpt, dict) else ckpt
    if not isinstance(state, dict):
        raise RuntimeError(f"unexpected checkpoint type: {type(ckpt)}")
    # Official tools/infer.py loads checkpoint['state_dict'] into FullModel.model
    # (i.e. raw CAT_Net).  Handle optional DataParallel module. prefix only.
    cleaned = {}
    for k, v in state.items():
        nk = k
        if nk.startswith("module."):
            nk = nk[len("module."):]
        cleaned[nk] = v
    # Try direct load, then optional model. prefix (raw FullModel wrapper key).
    load_state = cleaned
    try:
        res = model.load_state_dict(load_state, strict=True)
    except RuntimeError:
        if all(k.startswith("model.") for k in cleaned):
            res = model.load_state_dict(
                {k[len("model."):]: v for k, v in cleaned.items()}, strict=True)
        else:
            raise
    model.eval().to(device)
    return model, ckpt


def _load_ordered_dataset(repo: Path, samples: list[dict], image_root: Path | None = None):
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from Splicing.data.dataset_arbitrary import arbitrary
    # Official arbitrary dataset class; replace glob list with manifest order.
    if image_root is not None:
        glob_pattern = str(image_root / "*.jpg")
    elif samples:
        glob_pattern = str((ROOT / samples[0]["path"]).parent / "*.jpg")
    else:
        glob_pattern = str(ROOT / "dataset/pilot50/images/*.jpg")
    ds = arbitrary(crop_size=None, grid_crop=True,
                   blocks=("RGB", "DCTvol", "qtable"), DCT_channels=1,
                   tamp_list=glob_pattern, read_from_jpeg=True)
    ds.tamp_list = [str(ROOT / s["path"]) for s in samples]
    return ds


def _candidate_summary(candidates: list[dict]) -> list[dict]:
    out = []
    for cand in candidates or []:
        out.append({
            "candidate_id": cand.get("candidate_id"),
            "bbox_normalized_1000": cand.get("bbox_normalized_1000"),
            "bbox_pixels": cand.get("bbox_pixels"),
            "sources": cand.get("sources"),
            "mean_response": cand.get("mean_response"),
            "area_fraction": cand.get("area_fraction"),
            "high_response_pixels": cand.get("high_response_pixels"),
            "rank_score": cand.get("rank_score"),
        })
    return out


def run_batch(args) -> int:
    repo = args.repo.resolve()
    weights = args.weights.resolve()
    cfg = args.cfg.resolve()
    if not weights.exists():
        raise SystemExit(f"weights not found: {weights}")
    if not cfg.exists():
        raise SystemExit(f"config not found: {cfg}")
    setup_runtime_env(args.cache_dir) if args.cache_dir else None
    payload = _read_json(args.samples)
    samples = payload["samples"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    maps_dir = out / "maps"
    maps_dir.mkdir(parents=True, exist_ok=True)
    records_path = out / "records.jsonl"
    if args.force and records_path.exists():
        records_path.unlink()
        for fname in ("records.json", "batch_done.json", "run_meta.json",
                      "failures.json", "progress.jsonl", "progress.txt"):
            q = out / fname
            if q.exists():
                q.unlink()
    existing = {r["sample_id"]: r for r in _read_jsonl(records_path)}
    pending = [s for s in samples if s["sample_id"] not in existing]
    reused_preview = [s["sample_id"] for s in samples if s["sample_id"] in existing]
    if reused_preview:
        print(f"[CAT-Net reuse] {len(reused_preview)} existing record(s) "
              f"preserved: {','.join(reused_preview)} source={args.reuse_source}",
              flush=True)
    failures = []

    device = "cuda" if torch.cuda.is_available() else "cpu"
    if args.device:
        device = args.device
    torch.manual_seed(0)
    if device.startswith("cuda"):
        torch.cuda.manual_seed_all(0)

    started_at = datetime.now().isoformat(timespec="seconds")
    t_batch0 = time.perf_counter()
    gpu_finish = _gpu_monitor_start() if args.gpu_monitor else None
    t_load0 = time.perf_counter()
    model = None
    ckpt_info = {}
    timings = {}
    new_records = []
    if pending:
        model, ckpt = _load_official_model(repo, cfg, weights, device)
        load_s = round(time.perf_counter() - t_load0, 3)
        ckpt_info = {
            "epoch": ckpt.get("epoch") if isinstance(ckpt, dict) else None,
            "checkpoint_keys": list(ckpt.keys()) if isinstance(ckpt, dict) else None,
        }
        ds = _load_ordered_dataset(repo, samples, args.image_root)
        # map sample_id -> index in ds.tamp_list
        idx_by_sid = {s["sample_id"]: i for i, s in enumerate(samples)}
        progress_path = out / "progress.jsonl"
        last_progress_write = 0.0
        with torch.no_grad():
            for n, sample in enumerate(pending, 1):
                sid = sample["sample_id"]
                idx = idx_by_sid[sid]
                t0 = time.perf_counter()
                x, _label, qtable = ds.get_tamp(idx)
                pre_s = time.perf_counter() - t0
                image_bgr = cv2.imread(str(ROOT / sample["path"]))
                if image_bgr is None:
                    failures.append({"sample_id": sid, "error": "image unreadable"})
                    continue
                orig_h, orig_w = image_bgr.shape[:2]
                h_pad, w_pad = int(x.shape[1]), int(x.shape[2])
                if device.startswith("cuda"):
                    torch.cuda.reset_peak_memory_stats()
                    torch.cuda.synchronize()
                t1 = time.perf_counter()
                xb = x.unsqueeze(0).to(device, non_blocking=False)
                qb = qtable.unsqueeze(0).to(device, non_blocking=False)
                logits = model(xb, qb)
                if device.startswith("cuda"):
                    torch.cuda.synchronize()
                inf_s = time.perf_counter() - t1
                if device.startswith("cuda"):
                    peak_alloc = torch.cuda.max_memory_allocated() / 1e6
                    peak_res = torch.cuda.max_memory_reserved() / 1e6
                    mem_after = torch.cuda.memory_allocated() / 1e6
                else:
                    peak_alloc = peak_res = mem_after = None
                t2 = time.perf_counter()
                # Official tools/infer.py softmax class 1 at native output res.
                prob_raw = F.softmax(logits, dim=1)[0, 1].detach().float().cpu()
                raw_np = prob_raw.numpy().astype(np.float32)
                # Official validate path: upsample logits bilinearly to padded
                # input grid, then softmax; crop to original image bounds.
                logits_pad = F.interpolate(
                    logits, size=(h_pad, w_pad), mode="bilinear",
                    align_corners=False)
                prob_pad = F.softmax(logits_pad, dim=1)[0, 1].detach().float().cpu()
                aligned_np = prob_pad[:orig_h, :orig_w].numpy().astype(np.float32)
                stats = {}
                thresholds = {}
                for th in (0.5, 0.75, 0.9):
                    high = aligned_np >= th
                    thresholds[str(th)] = {
                        "has_high": bool(high.any()),
                        "high_fraction": float(high.mean()),
                        "high_pixels": int(high.sum()),
                        "peak": float(aligned_np.max()),
                    }
                high05 = aligned_np >= HIGH
                stats = {
                    "anomaly_peak": float(aligned_np.max()),
                    "anomaly_mean": float(aligned_np.mean()),
                    "high_response_fraction": float(high05.mean()),
                    "high_response_pixels": int(high05.sum()),
                    "raw_peak": float(raw_np.max()),
                    "raw_mean": float(raw_np.mean()),
                    "raw_shape": [int(raw_np.shape[0]), int(raw_np.shape[1])],
                    "padded_input_shape": [int(h_pad), int(w_pad)],
                    "original_shape": [int(orig_h), int(orig_w)],
                }
                if high05.any():
                    ys, xs = np.where(high05)
                    bbox = [int(ys.min()), int(xs.min()),
                            int(ys.max()) + 1, int(xs.max()) + 1]
                else:
                    bbox = None
                # build_candidates currently enumerates trufor_expert and
                # pim_expert slots; reuse the PIM slot name with the visible
                # source label "catnet" (no reliability map, same as PIM).
                candidates = build_candidates(
                    {"pim_expert": {"map": aligned_np, "conf": None}},
                    orig_h, orig_w,
                    source_labels={"pim_expert": "catnet"},
                    evidence_ids={"pim_expert": f"E-catnet-{sid[:10]}"},
                    max_candidates=5,
                )
                # Save raw + aligned float response maps, heatmap and binary mask.
                raw_path = maps_dir / f"{sid}__catnet_response_raw.npy"
                aligned_path = maps_dir / f"{sid}__catnet_response_aligned.npy"
                heat_path = maps_dir / f"{sid}__catnet_heatmap.png"
                mask_path = maps_dir / f"{sid}__catnet_mask_0.5.png"
                np.save(raw_path, raw_np)
                np.save(aligned_path, aligned_np)
                _color_map(aligned_np, heat_path)
                cv2.imwrite(str(mask_path), (high05.astype(np.uint8) * 255))
                post_s = time.perf_counter() - t2
                total_s = time.perf_counter() - t0
                rec = {
                    "group": "F_catnet",
                    "sample_id": sid,
                    "batch": sample.get("batch"),
                    "order": sample.get("order"),
                    "path": sample.get("path"),
                    "image_sha256": image_hash(image_bgr),
                    "image_size": [int(orig_h), int(orig_w)],
                    "catnet": {
                        "has_image_level_score": False,
                        "raw_metric": None,
                        "threshold": HIGH,
                        "has_high_response": bool(high05.any()),
                        "stats": stats,
                        "threshold_diagnostics": thresholds,
                        "high_response_bbox_pixels": bbox,
                        "high_response_bbox_normalized_1000": (
                            [int(round(bbox[0] / max(1, orig_h) * 1000)),
                             int(round(bbox[1] / max(1, orig_w) * 1000)),
                             int(round(bbox[2] / max(1, orig_h) * 1000)),
                             int(round(bbox[3] / max(1, orig_w) * 1000))]
                            if bbox else None
                        ),
                        "candidates": _candidate_summary(candidates),
                        "candidate_count": len(candidates),
                        "response_raw_npy": str(raw_path.relative_to(ROOT)),
                        "response_aligned_npy": str(aligned_path.relative_to(ROOT)),
                        "heatmap_png": str(heat_path.relative_to(ROOT)),
                        "mask_png": str(mask_path.relative_to(ROOT)),
                        "preprocess_s": round(pre_s, 4),
                        "inference_s": round(inf_s, 4),
                        "postprocess_s": round(post_s, 4),
                        "elapsed_s": round(total_s, 4),
                        "cuda_peak_allocated_mb": (round(peak_alloc, 1)
                                                   if peak_alloc is not None else None),
                        "cuda_peak_reserved_mb": (round(peak_res, 1)
                                                  if peak_res is not None else None),
                        "cuda_mem_after_mb": (round(mem_after, 1)
                                              if mem_after is not None else None),
                    },
                }
                new_records.append(rec)
                with records_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                with progress_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({
                        "t": datetime.now().isoformat(timespec="seconds"),
                        "sample_id": sid, "order": sample.get("order"),
                        "done": len(existing) + len(new_records),
                        "total": len(samples),
                        "elapsed_s": rec["catnet"]["elapsed_s"],
                        "peak": stats["anomaly_peak"],
                        "high_fraction": stats["high_response_fraction"],
                    }, ensure_ascii=False) + "\n")
                with (out / "progress.txt").open("a", encoding="utf-8") as fh:
                    fh.write(f"[CAT-Net {n}/{len(pending)}] {sid} order={sample.get('order')} "
                             f"peak={stats['anomaly_peak']:.6f} high_frac={stats['high_response_fraction']:.4f} "
                             f"pre={pre_s:.3f}s inf={inf_s:.3f}s total={total_s:.3f}s "
                             f"peak_alloc_mb={peak_alloc}\n")
                print(f"[CAT-Net {n}/{len(pending)}] {sid} peak={stats['anomaly_peak']:.4f} "
                      f"high={stats['high_response_fraction']:.4f} pre={pre_s:.3f}s "
                      f"inf={inf_s:.3f}s total={total_s:.3f}s", flush=True)
        timings = {
            "model_load_s": load_s,
            "batch_elapsed_s": round(time.perf_counter() - t_batch0, 3),
        }
        timings.update(ckpt_info)
    else:
        timings = {"skipped_existing": len(existing)}
    all_records, reused_ids = merge_batch_records(
        samples, existing, new_records, reuse_source=args.reuse_source)
    write_records_aligned(out, all_records)
    counts = batch_record_counts(all_records, reused_ids)
    _write_json(out / "failures.json", failures)
    gpu_summary = gpu_finish() if gpu_finish else None
    run_meta = {
        "schema": args.schema,
        "group": "F_catnet",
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
        "elapsed_s": round(time.perf_counter() - t_batch0, 3),
        "gpu_summary": gpu_summary,
        "timings": timings,
        "device": device,
        "environment": env_info(),
        "git_commit": env_info().get("git_commit"),
        "git_branch": env_info().get("git_branch"),
        "catnet": {
            "repo": str(repo),
            "repo_commit": os.popen(f"git -C {repo} rev-parse HEAD").read().strip(),
            "weights_path": str(weights),
            "weights_size_bytes": weights.stat().st_size,
            "weights_sha256": _sha256(weights),
            "config_path": str(cfg),
            "preprocessing": "official Splicing.data.dataset_arbitrary arbitrary + AbstractDataset._create_tensor; RGB [-1,1] + DCTvol 21ch + qtable 1ch from actual JPEG DCT/quant tables via jpegio; grid_crop=True, read_from_jpeg=True",
            "output_resolution": "native model logits/softmax; aligned map = bilinear upsample logits to padded input grid then softmax class1, cropped to original H,W",
            "threshold_primary": HIGH,
            "official_infer_reference": "tools/infer.py / experiments/CAT_full.yaml / output/splicing_dataset/CAT_full/CAT_full_v2.pth.tar",
        },
    }
    _write_json(out / "run_meta.json", run_meta)
    _write_json(out / "batch_done.json", {
        "group": "F_catnet", "n_records": len(all_records),
        "n_requested": len(samples),
        "done": len(all_records) == len(samples),
        "n_new_inferred": counts["n_new_inferred"],
        "n_reused": counts["n_reused"],
        "reused_sample_ids": counts["reused_sample_ids"],
        "finished_at": datetime.now().isoformat(timespec="seconds"),
    })
    with (out / "progress.txt").open("a", encoding="utf-8") as fh:
        if reused_ids:
            fh.write(f"[CAT-Net reuse] reused={len(reused_ids)} "
                     f"source={args.reuse_source} ids={','.join(reused_ids)}\n")
        fh.write(f"done CAT-Net: {len(all_records)}/{len(samples)} "
                 f"new={counts['n_new_inferred']} reused={counts['n_reused']} "
                 f"failures={len(failures)}\n")
    print(f"done CAT-Net: {len(all_records)}/{len(samples)} "
          f"new={counts['n_new_inferred']} reused={counts['n_reused']} "
          f"failures={len(failures)}", flush=True)
    return 0 if len(all_records) == len(samples) and not failures else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO)
    ap.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    ap.add_argument("--cfg", type=Path, default=DEFAULT_CFG)
    ap.add_argument("--device", default=None)
    ap.add_argument("--cache-dir", type=Path, default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--image-root", type=Path, default=None)
    ap.add_argument("--schema", default="pilot50_catnet_run_14172/1")
    ap.add_argument("--reuse-source", default=DEFAULT_REUSE_SOURCE,
                    help="provenance label for pre-existing reused records")
    ap.add_argument("--no-gpu-monitor", action="store_true")
    args = ap.parse_args()
    args.gpu_monitor = not args.no_gpu_monitor
    return run_batch(args)


if __name__ == "__main__":
    raise SystemExit(main())
