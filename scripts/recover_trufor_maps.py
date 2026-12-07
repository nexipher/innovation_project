#!/usr/bin/env python3
"""Recover the 16 missing TruFor map pairs for the review platform.

No original artifact/cache matched the source images.  This script therefore
runs TruFor on the exact same input images with the registered weights and
preprocess, saves anomaly/confidence canvases, and records both the original
trace score and the rerun score.  The manifest marks every image as offline
review-only; it must not be treated as new model evidence.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SFT = ROOT / "sft_data/deep_evidence_sft_20261206"
OUT = SFT / "review_platform/recovered_trufor"
MANIFEST = OUT / "manifest.json"

MISSING = [
    "autosplice__48152__0__q95",
    "autosplice__56646__0__q95",
    "autosplice__71090__1__q95",
    "autosplice__40323__authentic__q95",
    "autosplice__60480__authentic__q95",
    "autosplice__41158__authentic__q95",
    "autosplice__45713__authentic__q95",
    "autosplice__44608__authentic__q95",
    "autosplice__68120__2__q95",
    "autosplice__62150__1__q95",
    "autosplice__56257__2__q95",
    "autosplice__73185__1__q95",
    "autosplice__49342__0__q95",
    "autosplice__45722__1__q95",
    "autosplice__45883__1__q95",
    "autosplice__55107__0__q95",
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ["TRUFOR_RESULTS"] = str(OUT / "cache")

    from experts.trufor import TruForExpert
    from utils.image_utils import ImageUtils

    candidates = {row["sample_id"]: row
                  for row in load(SFT / "candidates.json")}
    selected = [candidates[sid] for sid in MISSING]
    images = {sid: ImageUtils.load_image(str(ROOT / candidates[sid]["image_path"]))
              for sid in MISSING}
    expert = TruForExpert(device="cuda")
    reason = expert.unavailable_reason()
    if reason:
        raise SystemExit(reason)

    started = datetime.now().isoformat(timespec="seconds")
    results = expert.analyze_many(images, progress=True)
    records = []
    OUT.mkdir(parents=True, exist_ok=True)
    for sid in MISSING:
        image = images[sid]
        key = expert.cache_key(image)
        arrays = expert.cached_result(key)
        if arrays is None:
            raise RuntimeError(f"cache result missing after analysis: {sid}")
        expert._last = arrays
        artifacts = expert.render_artifacts(image)
        target = OUT / sid
        target.mkdir(parents=True, exist_ok=True)
        anomaly_path = target / "trufor_anomaly.png"
        confidence_path = target / "trufor_confidence.png"
        if not cv2.imwrite(str(anomaly_path), artifacts["anomaly_map"]):
            raise RuntimeError(f"failed to write {anomaly_path}")
        if not cv2.imwrite(str(confidence_path), artifacts["confidence_map"]):
            raise RuntimeError(f"failed to write {confidence_path}")

        source_trace = load(ROOT / candidates[sid]["source_trace"])
        original = next(
            (token for token in source_trace.get("evidence_chain") or []
             if token.get("source") == "trufor_expert"),
            None,
        )
        original_score = original.get("raw_metric") if original else None
        rerun_score = float(np.asarray(arrays["score"]).reshape(-1)[0])
        source_image_path = source_trace.get("image_path")
        input_matches = bool(
            source_image_path
            and os.path.realpath(ROOT / candidates[sid]["image_path"])
            == os.path.realpath(source_image_path)
        )
        records.append({
            "sample_id": sid,
            "image_path": candidates[sid]["image_path"],
            "image_sha256": hashlib.sha256(
                np.ascontiguousarray(image).tobytes()).hexdigest(),
            "source_trace": candidates[sid]["source_trace"],
            "source_trace_image_path": source_image_path,
            "input_matches_source_trace": input_matches,
            "original_evidence_id": original.get("evidence_id") if original else None,
            "original_score": original_score,
            "rerun_score": rerun_score,
            "score_delta": (None if original_score is None
                            else round(rerun_score - float(original_score), 9)),
            "weights": expert.provenance().as_dict(),
            "preprocess": "原图 BGR → 原图 PNG → TruFor test.py 批量目录前向",
            "map_scope": "full_image_anomaly_and_confidence_maps",
            "recipe_version": "trufor-v1",
            "treatment": "rerun_offline_only",
            "note": "原轨迹缺 TruFor 图；复跑图，仅供离线审核，不进入原工具轮前证据",
            "anomaly_png": str(anomaly_path.relative_to(OUT)),
            "confidence_png": str(confidence_path.relative_to(OUT)),
        })
        print(f"{sid}: original={original_score} rerun={rerun_score} "
              f"delta={records[-1]['score_delta']}")

    manifest = {
        "schema": "deep_sft_trufor_recovery/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "started_at": started,
        "reason": ("No original TruFor artifacts or cache matched the 16 source "
                   "images; rerun on identical inputs, registered weights and "
                   "trufor-v1 preprocessing."),
        "count": len(records),
        "records": records,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(f"wrote {MANIFEST} ({len(records)} records)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
