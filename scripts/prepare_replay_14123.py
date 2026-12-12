#!/usr/bin/env python3
"""Build §14.123 offline evidence replay inputs from a prior C full-60 run.

This is a diagnostic fixture builder; it does not touch the Agent pipeline.
It reuses the already-delivered TruFor/PROBE tokens and TruFor raw maps from
the expert cache, and renders tight and expanded same-region TruFor crops
(original / anomaly / confidence) around the first candidate bbox.
"""
import hashlib
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "sft_data/evidence_review60_20261210/full60_rep14_115_20261212"
OUT = ROOT / "sft_data/evidence_review60_20261210/rep14_123_evidence_replay_20261212"
CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache/trufor_raw")
SAMPLES = Path("/tmp/samples_60_abs.json")
IDS = [
    "columbia__canonxt_kodakdcs330_sub_11__edited",
    "columbia__canong3_kodakdcs330_sub_04__edited",
    "eb_gen_026_bird__original",
    "autosplice__67476__edited",
]


def image_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def find_cache(score):
    """Find the raw TruFor result by its recorded score.

    The cache's image hash is computed over the in-memory BGR array, not the
    JPEG bytes, so the file hash does not match.  The score (plus its map
    statistics) is the stable identity of the same measurement.
    """
    best = None
    for meta in CACHE.glob("*/meta.json"):
        data = json.load(open(meta))
        value = (data.get("stats") or {}).get("score")
        if not isinstance(value, (int, float)):
            continue
        delta = abs(float(value) - float(score))
        if best is None or delta < best[0]:
            best = (delta, meta.parent)
    return best[1] if best and best[0] <= 0.002 else None


def token_from_trace(record, expert):
    trace = json.load(open(ROOT / record["trace_path"]))
    for turn in trace.get("conversations", []):
        if turn.get("from") != "user":
            continue
        text = turn.get("value") or ""
        if not text.lstrip().startswith("{"):
            continue
        try:
            token = json.loads(text)
        except Exception:
            continue
        if token.get("expert") == expert:
            return token
    raise RuntimeError(f"no {expert} token for {record['sample_id']}")


def render(record, token, sample):
    cache_dir = find_cache(record.get("trufor_score"))
    if cache_dir is None:
        raise RuntimeError(f"no TruFor cache for {record['sample_id']}")
    result = np.load(cache_dir / "result.npz")
    image = Image.open(ROOT / record["path"]).convert("RGB")
    w, h = image.size
    bbox = token["candidate_regions"][0]["bbox_normalized_1000"]
    y0, x0, y1, x1 = [float(v) for v in bbox]
    px = (max(0, min(w - 1, int(round(x0 / 1000 * w)))),
          max(0, min(h - 1, int(round(y0 / 1000 * h)))),
          max(1, min(w, int(round(x1 / 1000 * w)))),
          max(1, min(h, int(round(y1 / 1000 * h)))))
    out = OUT / "inputs" / record["sample_id"]
    out.mkdir(parents=True, exist_ok=True)
    image.crop(px).save(out / "original_crop.png")
    bw, bh = px[2] - px[0], px[3] - px[1]
    mx, my = max(24, int(round(bw * 0.25))), max(24, int(round(bh * 0.25)))
    cx = (max(0, px[0] - mx), max(0, px[1] - my),
          min(w, px[2] + mx), min(h, px[3] + my))
    image.crop(cx).save(out / "context_crop.png")
    for name, key in (("anomaly_map", "map"), ("confidence_map", "conf")):
        arr = np.asarray(result[key], dtype=np.float32)
        arr = cv2.resize(arr, (w, h), interpolation=cv2.INTER_LINEAR)
        arr = np.clip(arr, 0.0, 1.0)
        if name == "anomaly_map":
            vis = cv2.applyColorMap((arr * 255).astype(np.uint8), cv2.COLORMAP_JET)
        else:
            vis = cv2.cvtColor((arr * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
        rendered = Image.fromarray(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB))
        rendered.crop(px).save(out / f"{name}.png")
        rendered.crop(cx).save(out / f"context_{name}.png")
    clean = {k: v for k, v in token.items()
             if k not in ("artifact_layout", "visual_artifacts",
                          "model_image_layout", "diagnostic_region_image")}
    return {"sample_id": record["sample_id"], "image": record["path"],
            "mask_path": sample.get("mask_path"), "truth": sample["label"],
            "truth_local": sample["local_manipulation"],
            "trufor": clean, "candidate_bbox": bbox,
            "crop": str(out / "original_crop.png"),
            "anomaly": str(out / "anomaly_map.png"),
            "confidence": str(out / "confidence_map.png"),
            "context_crop": str(out / "context_crop.png"),
            "context_anomaly": str(out / "context_anomaly_map.png"),
            "context_confidence": str(out / "context_confidence_map.png"),
            "context_bbox_pixels": cx,
            "candidate_bbox_pixels": px,
            "cache": str(cache_dir)}


def main():
    samples = {x["sample_id"]: x for x in json.load(open(SAMPLES))["samples"]}
    records = {r["sample_id"]: r for r in json.load(open(RUN / "records.json"))}
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for sid in IDS:
        record, sample = records[sid], samples[sid]
        trufor = token_from_trace(record, "trufor")
        probe = token_from_trace(record, "probe")
        manifest.append(render(record, trufor, sample) | {
            "probe": probe,
        })
    (OUT / "inputs" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps([m["sample_id"] for m in manifest], ensure_ascii=False))


if __name__ == "__main__":
    main()
