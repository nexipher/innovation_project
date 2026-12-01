#!/usr/bin/env python3
"""Score the 100 MNW/DIV2K q95 inputs with Community Forensics 384.

The official model architecture is vit_small_patch16_384 from timm, with the
official 384 checkpoint loaded from the published safetensors.  Test
preprocessing follows the official dataloader: Resize(440) -> CenterCrop(384)
-> [0,1] tensor -> ImageNet normalization.  The output is sigmoid(logit).
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from safetensors.torch import load_file
from torchvision import transforms

ROOT = Path("/root/autodl-tmp/innovation_project")
MODEL_DIR = ROOT.parent / "third_party/community_forensics/model_384"
MANIFEST = ROOT / "dataset/mnw_div2k/inputs_manifest.json"
OUT = ROOT / "sft_data/commfor_mnw_20261201"
MODEL_REPO = "OwensLab/commfor-model-384"
MODEL_REVISION = "6076002bf0d9dd37537f965ee2f06f826c333b61"
CODE_COMMIT = "ee5b71d43db0f3779e1edd64ee927b13f2dd6ad4"
PREPROCESSOR_REVISION = "3540a3f0d688f8bf492a8aed48613b891f88047e"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def build_model():
    import timm
    state = load_file(str(MODEL_DIR / "model.safetensors"))
    # Official ViTClassifier stores the backbone under self.vit, so every
    # published key carries a "vit." prefix.
    state = {k.removeprefix("vit."): v for k, v in state.items()}
    model = timm.create_model(
        "vit_small_patch16_384.augreg_in21k_ft_in1k",
        pretrained=False, num_classes=1,
    )
    missing, unexpected = model.load_state_dict(state, strict=False)
    if missing or unexpected:
        raise RuntimeError(f"state mismatch missing={missing} unexpected={unexpected}")
    model.eval().to("cuda")
    return model


def build_transform():
    return transforms.Compose([
        transforms.Resize(440),
        transforms.CenterCrop(384),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225]),
    ])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args()
    out = args.out.resolve()
    if (out / "scores.jsonl").exists():
        raise SystemExit(f"scores already exist: {out}")
    if not torch.cuda.is_available():
        raise SystemExit("CUDA unavailable")
    out.mkdir(parents=True, exist_ok=True)

    manifest = load_json(MANIFEST)
    rows = [x for x in manifest["inputs"] if x["condition"] == "jpeg_q95"]
    rows.sort(key=lambda x: x["variant_id"])
    if args.limit:
        rows = rows[:args.limit]
    print(f"inputs={len(rows)} model={MODEL_REPO}@{MODEL_REVISION[:8]}", flush=True)
    model = build_model()
    transform = build_transform()
    records = []
    started = time.perf_counter()
    for start in range(0, len(rows), args.batch_size):
        batch = rows[start:start + args.batch_size]
        images = [Image.open(ROOT / r["path"]).convert("RGB") for r in batch]
        tensors = torch.stack([transform(im) for im in images]).to("cuda")
        with torch.inference_mode():
            logits = model(tensors).reshape(-1)
            scores = torch.sigmoid(logits).float().cpu().numpy()
        for r, score in zip(batch, scores):
            rec = {
                "sample_id": r["variant_id"],
                "variant_id": r["variant_id"],
                "source_id": r["source_id"],
                "group": r["group"],
                "generator": r.get("generator"),
                "label": r["label"],
                "path": r["path"],
                "condition": r["condition"],
                "cf_score": float(score),
                "cf_predicted": "Fake" if float(score) >= 0.5 else "Real",
            }
            records.append(rec)
        print(f"[{min(start + len(batch), len(rows))}/{len(rows)}] done", flush=True)
    elapsed = round(time.perf_counter() - started, 2)
    with (out / "scores.jsonl").open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    fields = ["sample_id", "variant_id", "source_id", "group", "generator", "label",
              "condition", "path", "cf_score", "cf_predicted"]
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    meta = {
        "schema": "commfor_mnw_eval/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "model_repo": MODEL_REPO,
        "model_revision": MODEL_REVISION,
        "code_commit": CODE_COMMIT,
        "preprocessor_revision": PREPROCESSOR_REVISION,
        "model_file": str((MODEL_DIR / "model.safetensors").relative_to(ROOT.parent)),
        "model_sha256": "b89f36275f3bf5e2b040eee36597a8f19db051bff9a473a9cf7b2466284fb387",
        "model_bytes": (MODEL_DIR / "model.safetensors").stat().st_size,
        "input_manifest": str(MANIFEST.relative_to(ROOT)),
        "inputs": len(records),
        "preprocess": "Resize(440) -> CenterCrop(384) -> ToTensor [0,1] -> ImageNet normalization",
        "logit_transform": "sigmoid once",
        "threshold": 0.5,
        "elapsed_s": elapsed,
        "batch_size": args.batch_size,
    }
    (out / "run_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
