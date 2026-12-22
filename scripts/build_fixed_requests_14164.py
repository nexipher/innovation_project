#!/usr/bin/env python3
"""§14.164 build fixed-request corpus for vLLM batch-invariance validation.

Reuses the §14.162 5-image factor traces (V1P1) and exact saved conversations.
Covers: original-only first turn, TruFor multi-image evidence, PIM multi-expert
evidence, LAST CHECK verdict turn, and independent synthesis.  Saves exact
message structure, PNG pixels, prompt text, prompt token IDs, and local
processor hashes so every request can be replayed byte-equivalently.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from PIL import Image  # noqa: E402
from transformers import Qwen3VLProcessor  # noqa: E402

from mllm.message_builder import collect_images  # noqa: E402
from replay_14162_common import (  # noqa: E402
    reconstruct_messages, render_prompt, sha16, to_openai_messages,
)
from state_machine.synthesis_report import prepare_independent_synthesis  # noqa: E402

EXP = ROOT / "sft_data/inference_acceleration_14164_20261221"
OUT = EXP / "fixed_requests"
SRC_EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"

SAMPLE_SPECS = [
    {
        "request_id": "orig_mnw0857",
        "category": "original_only_first_turn",
        "sample_prefix": "mnw__Real__DIV2K_valid_HR__0857__q95",
        "kind": "model_call", "turn": 1, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "only original image + initial instruction; shortest factor request",
    },
    {
        "request_id": "orig_autosplice41587",
        "category": "original_only_first_turn",
        "sample_prefix": "autosplice__41587__edited",
        "kind": "model_call", "turn": 1, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "only original image; factor sample 2",
    },
    {
        "request_id": "trufor_autosplice41587",
        "category": "trufor_multimage_evidence",
        "sample_prefix": "autosplice__41587__edited",
        "kind": "model_call", "turn": 4, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "after Probe+TruFor; original + diagnostic region + TruFor 3 maps (4 images)",
    },
    {
        "request_id": "trufor_mnw0857",
        "category": "trufor_multimage_evidence",
        "sample_prefix": "mnw__Real__DIV2K_valid_HR__0857__q95",
        "kind": "model_call", "turn": 4, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "after Probe+TruFor; 4 images; long context (>30k tokens)",
    },
    {
        "request_id": "pim_columbia_sub15",
        "category": "pim_multiexpert_evidence",
        "sample_prefix": "columbia__canong3_canonxt_sub_15__edited",
        "kind": "model_call", "turn": 6, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "after Probe+TruFor+PIM evidence; 6 images, multi-expert evidence",
    },
    {
        "request_id": "lastcheck_autosplice41587",
        "category": "last_check_verdict",
        "sample_prefix": "autosplice__41587__edited",
        "kind": "model_call", "turn": 5, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "LAST CHECK Not-tampered candidate review preceding this verdict turn",
    },
    {
        "request_id": "lastcheck_3aac",
        "category": "last_check_verdict",
        "sample_prefix": "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
        "kind": "model_call", "turn": 5, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "LAST CHECK Not-tampered candidate review preceding this verdict turn",
    },
    {
        "request_id": "lastcheck_eb016",
        "category": "last_check_verdict",
        "sample_prefix": "eb_gen_016_letter_style_real__edited",
        "kind": "model_call", "turn": 5, "attempt": 0,
        "max_new_tokens": 2048,
        "note": "LAST CHECK local closing review preceding this verdict turn",
    },
    {
        "request_id": "synthesis_mnw0857",
        "category": "independent_synthesis",
        "sample_prefix": "mnw__Real__DIV2K_valid_HR__0857__q95",
        "kind": "independent_synthesis",
        "max_new_tokens": 1024,
        "note": "standalone post-verdict synthesis; 5 images; budget 1024",
    },
    {
        "request_id": "synthesis_columbia_sub15",
        "category": "independent_synthesis",
        "sample_prefix": "columbia__canong3_canonxt_sub_15__edited",
        "kind": "independent_synthesis",
        "max_new_tokens": 1024,
        "note": "standalone post-verdict synthesis; 7 images; budget 1024",
    },
]
TOOL_CAP = {
    "probe_dino_expert": ("probe", "whole_image_origin"),
    "trufor_expert": ("trufor", "local_manipulation"),
    "pim_expert": ("pim", "local_manipulation"),
}


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _sha16_tensor(t):
    import numpy as np
    import torch
    b = t.detach().cpu().contiguous()
    if b.dtype in (torch.bfloat16, torch.float16):
        b = b.view(torch.uint16)
    return hashlib.sha256(np.ascontiguousarray(b.numpy()).tobytes()).hexdigest()[:16]


def pixel_sha(img: Image.Image) -> str:
    img = img.convert("RGB")
    raw = img.tobytes()
    return hashlib.sha256(
        f"{img.width}x{img.height}|".encode() + raw).hexdigest()


def save_image(img: Image.Image, outdir: Path, saved: dict) -> dict:
    img = img.convert("RGB")
    h = pixel_sha(img)
    hp = h[:16]
    path = outdir / f"{hp}.png"
    if not path.exists():
        img.save(path, format="PNG")
    # verify lossless RGB pixel identity through PNG round-trip
    check = Image.open(path).convert("RGB")
    assert pixel_sha(check) == h, f"PNG round-trip mismatch for {hp}"
    saved[h] = {
        "pixel_sha256": h, "sha16": hp,
        "path": f"fixed_requests/images/{hp}.png",
        "width": img.width, "height": img.height,
        "bytes_png": path.stat().st_size,
        "rgb_sha256": hashlib.sha256(img.tobytes()).hexdigest(),
    }
    return saved[h]


def serialize_messages(messages, outdir: Path, saved_images: dict):
    """Replace PIL image blocks by references to lossless PNG files."""
    out = []
    image_meta = []
    for mi, m in enumerate(messages):
        role = m.get("role")
        content = m.get("content")
        if isinstance(content, list):
            blocks = []
            for bi, b in enumerate(content):
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "image" and isinstance(b.get("image"), Image.Image):
                    meta = save_image(b["image"], outdir, saved_images)
                    image_meta.append({**meta, "message_index": mi, "block_index": bi})
                    blocks.append({"type": "image_ref", **meta})
                else:
                    blocks.append(dict(b))
            out.append({"role": role, "content": blocks})
        else:
            out.append({"role": role, "content": "" if content is None else str(content)})
    return out, image_meta


def load_record_trace(sample_id):
    recs = json.loads((SRC_EXP / "factor/V1P1/records.json").read_text(encoding="utf-8"))
    r = next(x for x in recs if x["sample_id"] == sample_id)
    tp = Path(r["trace_path"])
    tp = tp if tp.is_absolute() else ROOT / tp
    return r, json.loads(tp.read_text(encoding="utf-8")), str(tp.relative_to(ROOT))


def build_synthesis_messages(trace):
    fv = trace["final_verdict"]
    gpts = [m for m in trace["conversations"] if m.get("from") == "gpt"]
    final_output = gpts[-1]["value"]
    measured = {
        t.get("source"): t.get("evidence_id")
        for t in trace["evidence_chain"]
        if t.get("status", "measured") != "failed" and t.get("evidence_id")
    }
    failed = {
        t.get("source") for t in trace["evidence_chain"] if t.get("status") == "failed"
    }
    served = []
    for src in ("probe_dino_expert", "trufor_expert", "pim_expert"):
        tool, cap = TOOL_CAP[src]
        served.append({"tool": tool, "source": src, "capability": cap})
    prepared = prepare_independent_synthesis(
        final_verdict=fv,
        final_output=final_output,
        evidence_chain=trace["evidence_chain"],
        image_path=trace["image_path"],
        served_tools=served,
        measured_sources=measured,
        failed_sources=failed,
        halting_reason=(trace.get("metadata") or {}).get("halting_reason"),
    )
    return prepared


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    imgdir = OUT / "images"
    imgdir.mkdir(parents=True, exist_ok=True)
    proc = Qwen3VLProcessor.from_pretrained(
        MODEL_ID, revision=REVISION, local_files_only=True)
    saved_images = {}
    req_files = {}
    manifest_rows = []

    for spec in SAMPLE_SPECS:
        rec, trace, trace_rel = load_record_trace(spec["sample_prefix"])
        if spec["kind"] == "model_call":
            msgs = reconstruct_messages(trace, spec["turn"], spec["attempt"])
            expected_sha = next(
                c["prompt_sha256"] for c in trace["metadata"]["model_calls"]
                if c["turn"] == spec["turn"] and c["attempt"] == spec["attempt"])
            stored_stats = next(
                c.get("input_stats") or {} for c in trace["metadata"]["model_calls"]
                if c["turn"] == spec["turn"] and c["attempt"] == spec["attempt"])
            stored_proto = next(
                c.get("protocol_mode") for c in trace["metadata"]["model_calls"]
                if c["turn"] == spec["turn"] and c["attempt"] == spec["attempt"])
            stored_raw = next(
                c.get("raw_output") or "" for c in trace["metadata"]["model_calls"]
                if c["turn"] == spec["turn"] and c["attempt"] == spec["attempt"])
        else:
            prep = build_synthesis_messages(trace)
            msgs = prep["messages"]
            syn = trace["final_verdict"]["independent_synthesis"]
            expected_sha = syn["prompt_sha256"]
            stored_stats = dict(syn.get("input_stats") or {})
            stored_proto = None
            stored_raw = syn.get("raw_output") or ""

        prompt_text = render_prompt(proc, msgs)
        prompt_sha = sha16(prompt_text)
        images = collect_images(msgs)
        local_inputs = proc(text=[prompt_text], images=images if images else None,
                            return_tensors="pt")
        input_ids = local_inputs["input_ids"]
        input_stats = {
            "input_tokens": int(input_ids.shape[1]),
            "image_tokens": int((input_ids == 151655).sum()),
            "pil_images_attached": len(images),
        }
        hashes = {
            "prompt_sha16": prompt_sha,
            "input_ids_sha16": _sha16_tensor(input_ids),
            "pixel_values_sha16": (
                _sha16_tensor(local_inputs["pixel_values"])
                if local_inputs.get("pixel_values") is not None else None),
            "image_grid_thw_sha16": (
                _sha16_tensor(local_inputs["image_grid_thw"])
                if local_inputs.get("image_grid_thw") is not None else None),
            "mm_token_type_ids_sha16": (
                _sha16_tensor(local_inputs["mm_token_type_ids"])
                if local_inputs.get("mm_token_type_ids") is not None else None),
        }
        ser_msgs, image_meta = serialize_messages(msgs, imgdir, saved_images)
        oai_messages = to_openai_messages(msgs)
        request_payload = {
            "model": "qwen3-vl-8b",
            "messages": oai_messages,
            "max_tokens": spec["max_new_tokens"],
            "temperature": 0.0,
            "top_p": 1.0,
            "n": 1,
            "stream": False,
            "return_token_ids": True,
        }
        record = {
            "schema": "inference_accel_164_fixed_request/1",
            "generated_at": _now(),
            "request_id": spec["request_id"],
            "category": spec["category"],
            "note": spec["note"],
            "sample_id": spec["sample_prefix"],
            "source_trace": trace_rel,
            "source_kind": spec["kind"],
            "turn": spec.get("turn"),
            "attempt": spec.get("attempt"),
            "protocol_mode": stored_proto,
            "max_new_tokens": spec["max_new_tokens"],
            "expected_prompt_sha16": expected_sha,
            "reconstructed_prompt_sha16": prompt_sha,
            "prompt_sha_match": prompt_sha == expected_sha,
            "stored_input_stats": stored_stats,
            "local_input_stats": input_stats,
            "local_matches_stored_inputs": (
                stored_stats.get("input_tokens") in (None, input_stats["input_tokens"])
                and stored_stats.get("pil_images_attached") in
                (None, input_stats["pil_images_attached"])),
            "local_processor_hashes": hashes,
            "prompt_text": prompt_text,
            "prompt_token_ids": [int(x) for x in input_ids[0].tolist()],
            "messages": ser_msgs,
            "images": image_meta,
            "request_payload_schema": {
                "model": request_payload["model"],
                "max_tokens": request_payload["max_tokens"],
                "temperature": request_payload["temperature"],
                "top_p": request_payload["top_p"],
                "n": request_payload["n"],
                "stream": request_payload["stream"],
                "return_token_ids": request_payload["return_token_ids"],
                "messages_reconstructed_from_saved_refs": True,
            },
            "request_payload_sha16": sha16(json.dumps(
                request_payload, ensure_ascii=False, sort_keys=True)),
            "request_payload_bytes": len(json.dumps(
                request_payload, ensure_ascii=False)),
            "stored_reference_raw_output": stored_raw,
        }
        if not record["prompt_sha_match"] or not record["local_matches_stored_inputs"]:
            raise RuntimeError(f"reconstruction mismatch for {spec['request_id']}: "
                               f"sha={prompt_sha} exp={expected_sha} "
                               f"stats={input_stats} stored={stored_stats}")
        req_path = OUT / f"{spec['request_id']}.json"
        req_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
        req_files[spec["request_id"]] = str(req_path.relative_to(EXP))
        manifest_rows.append({
            "request_id": spec["request_id"],
            "category": spec["category"],
            "note": spec["note"],
            "sample_id": spec["sample_prefix"],
            "source_trace": trace_rel,
            "source_kind": spec["kind"],
            "turn": spec.get("turn"),
            "attempt": spec.get("attempt"),
            "protocol_mode": stored_proto,
            "max_new_tokens": spec["max_new_tokens"],
            "prompt_sha16": prompt_sha,
            "expected_prompt_sha16": expected_sha,
            "prompt_sha_match": True,
            "prompt_token_ids_sha16": hashes["input_ids_sha16"],
            "local_input_stats": input_stats,
            "local_processor_hashes": hashes,
            "images_attached": len(images),
            "image_sha16s": [im["sha16"] for im in image_meta],
            "request_file": str(req_path.relative_to(EXP)),
            "request_payload_bytes": len(json.dumps(request_payload, ensure_ascii=False)),
            "stored_reference_raw_output_sha16": sha16(stored_raw),
            "stored_reference_raw_output_len": len(stored_raw),
        })
        print(f"[fixed] {spec['request_id']:26s} {spec['category']:30s} "
              f"tokens={input_stats['input_tokens']:6d} imgs={len(images)} "
              f"prompt={prompt_sha} match={prompt_sha == expected_sha}", flush=True)

    manifest = {
        "schema": "inference_accel_164_fixed_requests/1",
        "generated_at": _now(),
        "source_exp": str(SRC_EXP.relative_to(ROOT)),
        "source_factor_run": "factor/V1P1",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "dtype": "bfloat16",
        "sampling": "greedy temperature=0 top_p=1",
        "budget": {"investigation": 2048, "synthesis": 1024},
        "requests_n": len(manifest_rows),
        "category_counts": {},
        "unique_images_n": len(saved_images),
        "unique_images": sorted(saved_images.values(), key=lambda x: x["sha16"]),
        "requests": manifest_rows,
    }
    from collections import Counter
    manifest["category_counts"] = dict(Counter(r["category"] for r in manifest_rows))
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[done] requests={len(manifest_rows)} unique_images={len(saved_images)} "
          f"out={OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
