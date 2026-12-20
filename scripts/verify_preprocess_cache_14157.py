#!/usr/bin/env python3
"""Verify §14.157 preprocess cache produces bit-exact Qwen3VLProcessor outputs
versus the unmodified processor for representative images/text."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import torch  # noqa: E402
from transformers import Qwen3VLProcessor  # noqa: E402

from mllm.inference_runtime import SharedBackend  # noqa: E402
from mllm.qwen3_client import MODEL_ID, MODEL_REVISION  # noqa: E402
import mllm.message_builder as mb  # noqa: E402


def _same(a, b):
    from collections.abc import Mapping
    if torch.is_tensor(a) or torch.is_tensor(b):
        return torch.is_tensor(a) and torch.is_tensor(b) and a.shape == b.shape and a.dtype == b.dtype and torch.equal(a, b)
    if isinstance(a, Mapping) and isinstance(b, Mapping):
        return list(a.keys()) == list(b.keys()) and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14157_20261220/samples_12.json")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14157_20261220/analysis/preprocess_cache_verification.json")
    args = parser.parse_args()
    samples = json.loads(args.samples.read_text(encoding="utf-8"))["samples"][:4]
    t0 = time.perf_counter()
    proc = Qwen3VLProcessor.from_pretrained(
        MODEL_ID, revision=MODEL_REVISION, local_files_only=True)
    load_s = round(time.perf_counter() - t0, 3)
    # construct minimal backend for cache wrapper
    backend = object.__new__(SharedBackend)
    backend.processor = proc
    backend._orig_process_images = None
    backend._image_key_by_id = {}
    import threading
    backend._stats_lock = threading.Lock()
    backend._stats = {"preprocess_cache_hits": 0, "preprocess_cache_misses": 0}
    images = []
    for s in samples:
        p = ROOT / s["path"]
        im = mb._load_image(str(p))
        images.append((s["sample_id"], p, im))
    # reference unmodified output for all images / two images
    text = "<|im_start|>system\nYou are a forensic analyst.<|im_end|>\n<|im_start|>user\n<image>\n<image>\nDescribe images.<|im_end|>\n"
    ref_multi = proc(text=[text], images=[im for _, _, im in images[:2]], return_tensors="pt")
    ref_imgs = proc._process_images([im for _, _, im in images[:2]])
    for sid, p, im in images:
        st = p.stat()
        backend._image_key_by_id[id(im)] = (str(p.resolve()), st.st_mtime_ns, st.st_size)
    backend._install_preprocess_cache()
    out_cached = proc(text=[text], images=[im for _, _, im in images[:2]], return_tensors="pt")
    out_imgs = proc._process_images([im for _, _, im in images[:2]])
    # repeat to exercise hits
    out_cached2 = proc(text=[text], images=[im for _, _, im in images[:2]], return_tensors="pt")
    result = {
        "processor_load_s": load_s,
        "n_images": len(images),
        "n_cached_images_tested": 2,
        "full_processor_outputs_equal": {
            "input_ids": bool(torch.equal(ref_multi["input_ids"], out_cached["input_ids"])) if "input_ids" in ref_multi and "input_ids" in out_cached else None,
            "pixel_values": bool(torch.equal(ref_multi["pixel_values"], out_cached["pixel_values"])),
            "image_grid_thw": bool(torch.equal(ref_multi["image_grid_thw"], out_cached["image_grid_thw"])),
            "mm_token_type_ids": bool(torch.equal(ref_multi.get("mm_token_type_ids"), out_cached.get("mm_token_type_ids"))),
            "attention_mask": bool(torch.equal(ref_multi["attention_mask"], out_cached["attention_mask"])),
            "repeat_call_equal": bool(torch.equal(out_cached["pixel_values"], out_cached2["pixel_values"]) and torch.equal(out_cached["input_ids"], out_cached2["input_ids"])),
        },
        "process_images_equal": _same(ref_imgs, out_imgs),
        "stats": dict(backend._stats),
    }
    result["all_equal"] = all(result["full_processor_outputs_equal"].values()) and result["process_images_equal"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["all_equal"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
