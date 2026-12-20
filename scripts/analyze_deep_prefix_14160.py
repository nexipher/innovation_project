#!/usr/bin/env python3
"""§14.160 exact token-level prefix/bottleneck analysis for the deep 12-image
§14.157 48GB serial baseline (reused as the §14.160 A group reference).

Reconstructs the exact Qwen3-VL input_ids (including image-token expansion)
from each deep trace call's prompt_text and attached images, validates against
the recorded input/image token counts, then computes exact multimodal-safe
prefix reuse between consecutive investigation calls, cross-session shared
system-prefix length, repeated image attachments, and the phase time budget.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT / "sft_data/inference_acceleration_14157_20261220/baseline48/deep"
OUT_DIR = ROOT / "sft_data/inference_acceleration_14160_20261220/analysis"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
PH = "<|vision_start|><|image_pad|><|vision_end|>"


def _ev_map(trace):
    out = {}
    for turn in trace.get("conversations") or []:
        paths = turn.get("image_paths") or []
        if not paths:
            continue
        m = re.search(r'"evidence_id"\s*:\s*"([^"]+)"', str(turn.get("value") or ""))
        if m:
            out[m.group(1)] = paths
    return out


def _map_images(prompt, sample_path, ev_map):
    out = []
    i = 0
    while True:
        idx = prompt.find(PH, i)
        if idx < 0:
            break
        j = idx
        cnt = 0
        while prompt.startswith(PH, j):
            cnt += 1
            j += len(PH)
        after = prompt[j:j + 500]
        if after.startswith("请分析"):
            out.append([sample_path])
        else:
            m = re.search(r'"evidence_id"\s*:\s*"([^"]+)"', after)
            if not m:
                raise RuntimeError(f"no evidence_id after image placeholder: {after[:120]!r}")
            paths = ev_map.get(m.group(1))
            if not paths or len(paths) < cnt:
                raise RuntimeError(f"evidence {m.group(1)} has paths {paths}, need {cnt}")
            out.append(paths[:cnt])
        i = j
    return [p for run in out for p in run]


def _safe_prefix(prev_ids, prev_blocks, cur_ids, cur_blocks):
    n = min(len(prev_ids), len(cur_ids))
    i = 0
    while i < n and prev_ids[i] == cur_ids[i]:
        i += 1
    safe = i
    cur_by_start = {b["start"]: b for b in cur_blocks}
    for b in prev_blocks:
        if b["start"] >= safe:
            break
        nb = cur_by_start.get(b["start"])
        if (nb is None or nb["end"] != b["end"] or nb["grid"] != b["grid"]
                or b["end"] > safe):
            safe = min(safe, b["start"])
            break
    return safe


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-dir", type=Path, default=BASE_DIR)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args()
    from transformers import Qwen3VLProcessor
    proc = Qwen3VLProcessor.from_pretrained(
        MODEL_ID, revision=REVISION, local_files_only=True)
    tok = proc.tokenizer
    iid = int(tok.convert_tokens_to_ids("<|image_pad|>"))
    image_info_cache = {}

    def img_info(path):
        if path in image_info_cache:
            return image_info_cache[path]
        fp = Path(path)
        fp = fp if fp.is_absolute() else ROOT / fp
        raw = fp.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()[:16]
        img = Image.open(fp).convert("RGB")
        ip = proc.image_processor(images=[img], return_tensors="pt")
        grid = [int(x) for x in ip["image_grid_thw"][0].tolist()]
        patches = 1
        for x in grid:
            patches *= x
        tokens = patches // 4
        info = {"path": path, "sha": sha, "grid": grid, "tokens": tokens}
        image_info_cache[path] = info
        return info

    def expand(prompt, paths):
        parts = prompt.split("<|image_pad|>")
        if len(parts) - 1 != len(paths):
            raise RuntimeError(f"placeholders {len(parts)-1} != images {len(paths)}")
        ids = []
        blocks = []
        k = 0
        for pi, part in enumerate(parts):
            if part:
                ids.extend(tok(part, add_special_tokens=False)["input_ids"])
            if pi < len(parts) - 1:
                inf = img_info(paths[k])
                start = len(ids)
                ids.extend([iid] * inf["tokens"])
                blocks.append({"start": start, "end": start + inf["tokens"],
                               "path": paths[k], "sha": inf["sha"],
                               "grid": inf["grid"], "tokens": inf["tokens"]})
                k += 1
        return ids, blocks

    records = json.loads((args.baseline_dir / "records.json").read_text(encoding="utf-8"))
    perf = [json.loads(line) for line in
            (args.baseline_dir / "perf_calls.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]
    calls = [e for e in perf if e.get("schema") == "perf_call_14156/1"]
    by_sess_kind = defaultdict(list)
    for c in calls:
        by_sess_kind[(c["session_id"], c.get("kind"))].append(c)

    summary = {
        "schema": "inference_accel_prefix_analysis_14160/1",
        "baseline_dir": str(args.baseline_dir.relative_to(ROOT)),
        "samples": [], "calls": [], "totals": {}, "perf_by_kind": {},
        "cross_session_first_call": {},
        "all_records": len(records),
    }
    total_in = total_reused = total_recompute = 0
    img_attach = 0
    unique_imgs = set()
    img_tokens_total = 0
    img_tokens_reused = 0
    first_pairs = []
    validation_errors = []
    for rec in records:
        sid = rec["sample_id"]
        trace = json.loads((ROOT / rec["trace_path"]).read_text(encoding="utf-8"))
        ev = _ev_map(trace)
        mcs = trace["metadata"]["model_calls"]
        call_rows = []
        prev_ids = prev_blocks = None
        unique_imgs_s = set()
        for idx, mc in enumerate(mcs):
            paths = _map_images(mc["prompt_text"], rec["path"], ev)
            ids, blocks = expand(mc["prompt_text"], paths)
            if len(ids) != mc["input_stats"].get("input_tokens") or \
                    ids.count(iid) != mc["input_stats"].get("image_tokens"):
                validation_errors.append({"sample_id": sid, "call": idx,
                                          "reconstructed": [len(ids), ids.count(iid)],
                                          "recorded": mc["input_stats"]})
            if idx == 0:
                first_pairs.append((ids, blocks))
            if prev_ids is None:
                safe = naive = 0
            else:
                safe = _safe_prefix(prev_ids, prev_blocks, ids, blocks)
                n = min(len(prev_ids), len(ids))
                i = 0
                while i < n and prev_ids[i] == ids[i]:
                    i += 1
                naive = i
            # count image tokens reused inside the safe prefix
            reused_img_tok = 0
            for b in blocks:
                if b["end"] <= safe:
                    reused_img_tok += b["tokens"]
            row = {
                "sample_id": sid, "call_index": idx,
                "input_tokens": len(ids), "image_tokens": ids.count(iid),
                "n_images": len(paths), "safe_prefix_tokens": safe,
                "naive_token_prefix": naive,
                "recomputed_tokens": len(ids) - safe,
                "hit_ratio": round(safe / max(1, len(ids)), 4),
                "reused_image_tokens": reused_img_tok,
                "new_image_tokens": ids.count(iid) - reused_img_tok,
                "images": [img_info(p)["sha"] for p in paths],
            }
            call_rows.append(row)
            total_in += len(ids)
            total_reused += safe
            total_recompute += len(ids) - safe
            img_attach += len(paths)
            img_tokens_total += ids.count(iid)
            img_tokens_reused += reused_img_tok
            for p in paths:
                unique_imgs.add(img_info(p)["sha"])
                unique_imgs_s.add(img_info(p)["sha"])
            prev_ids, prev_blocks = ids, blocks
        summary["samples"].append({
            "sample_id": sid, "n_calls": len(call_rows),
            "input_tokens": sum(x["input_tokens"] for x in call_rows),
            "safe_reused_tokens": sum(x["safe_prefix_tokens"] for x in call_rows),
            "naive_reused_tokens": sum(x["naive_token_prefix"] for x in call_rows),
            "recomputed_tokens": sum(x["recomputed_tokens"] for x in call_rows),
            "hit_ratio": round(sum(x["safe_prefix_tokens"] for x in call_rows) /
                               max(1, sum(x["input_tokens"] for x in call_rows)), 4),
            "image_attachments": sum(x["n_images"] for x in call_rows),
            "unique_images": len(unique_imgs_s),
            "image_tokens_total": sum(x["image_tokens"] for x in call_rows),
            "position": "A_reference",
            "calls": call_rows,
        })
        for x in call_rows:
            summary["calls"].append(x)

    summary["totals"] = {
        "n_samples": len(records), "n_investigation_calls": len(summary["calls"]),
        "total_input_tokens": total_in,
        "safe_reused_tokens": total_reused,
        "recomputed_tokens": total_recompute,
        "hit_ratio_safe": round(total_reused / max(1, total_in), 4),
        "naive_reused_tokens": sum(x["naive_token_prefix"] for x in summary["calls"]),
        "naive_hit_ratio": round(sum(x["naive_token_prefix"] for x in summary["calls"]) /
                                 max(1, total_in), 4),
        "non_first_calls_input_tokens": total_in - sum(
            x["input_tokens"] for x in summary["calls"] if x["call_index"] == 0),
        "non_first_calls_reused_tokens": total_reused,
        "hit_ratio_non_first_calls": round(
            total_reused / max(1, total_in - sum(
                x["input_tokens"] for x in summary["calls"] if x["call_index"] == 0)), 4),
        "image_attachments_total": img_attach,
        "unique_images_total": len(unique_imgs),
        "redundant_image_attachments": img_attach - len(unique_imgs),
        "image_tokens_total": img_tokens_total,
        "image_tokens_reused_in_prefix": img_tokens_reused,
        "image_tokens_new_in_suffix": img_tokens_total - img_tokens_reused,
        "validation_errors": validation_errors,
    }
    # cross-session shared safe prefix across first calls
    lcp = None
    first_img_start = None
    for ids, blocks in first_pairs:
        if lcp is None:
            lcp = list(ids)
        else:
            n = min(len(lcp), len(ids))
            i = 0
            while i < n and lcp[i] == ids[i]:
                i += 1
            lcp = lcp[:i]
        if blocks:
            st = blocks[0]["start"]
            first_img_start = st if first_img_start is None else min(first_img_start, st)
    safe_cross = min(len(lcp), first_img_start if first_img_start is not None else len(lcp))
    summary["cross_session_first_call"] = {
        "naive_lcp_tokens": len(lcp),
        "safe_system_prefix_tokens": safe_cross,
        "first_image_start": first_img_start,
        "note": "common prefix capped before first image tokens; not safe to extend through different images",
    }
    for kind in ("investigation", "synthesis"):
        xs = [c for c in calls if c.get("kind") == kind]
        summary["perf_by_kind"][kind] = {
            "n": len(xs),
            "input_tokens": sum(c.get("input_tokens", 0) for c in xs),
            "generated_tokens": sum(c.get("generated_tokens", 0) for c in xs),
            "generate_s": round(sum(c.get("generate_s", 0) for c in xs), 3),
            "ttft_s": round(sum(c.get("ttft_s", 0) for c in xs), 3),
            "decode_s": round(sum(c.get("decode_s", 0) for c in xs), 3),
            "vision_encoder_s": round(sum(c.get("vision_encoder_s") or 0 for c in xs), 3),
            "processor_s": round(sum(c.get("processor_s", 0) for c in xs), 3),
            "images_attached": sum(c.get("images_attached", 0) for c in xs),
            "image_tokens": sum(c.get("image_tokens", 0) for c in xs),
            "elapsed_total_s": round(sum(c.get("elapsed_total_s", 0) for c in xs), 3),
            "mean_input_tokens": round(sum(c.get("input_tokens", 0) for c in xs) /
                                       max(1, len(xs)), 1),
        }
    meta = json.loads((args.baseline_dir / "run_meta.json").read_text(encoding="utf-8"))
    wall = float(meta.get("wall_elapsed_s") or 0)
    inv = summary["perf_by_kind"]["investigation"]
    syn = summary["perf_by_kind"]["synthesis"]
    total_elapsed_calls = inv["elapsed_total_s"] + syn["elapsed_total_s"]
    summary["time_budget"] = {
        "wall_elapsed_s": wall,
        "investigation_generate_s": inv["generate_s"],
        "investigation_ttft_s": inv["ttft_s"],
        "investigation_decode_s": inv["decode_s"],
        "investigation_vision_s": inv["vision_encoder_s"],
        "investigation_processor_s": inv["processor_s"],
        "synthesis_generate_s": syn["generate_s"],
        "synthesis_ttft_s": syn["ttft_s"],
        "synthesis_decode_s": syn["decode_s"],
        "synthesis_vision_s": syn["vision_encoder_s"],
        "synthesis_processor_s": syn["processor_s"],
        "synthesis_elapsed_s": syn["elapsed_total_s"],
        "all_decode_s": round(inv["decode_s"] + syn["decode_s"], 3),
        "all_ttft_s": round(inv["ttft_s"] + syn["ttft_s"], 3),
        "all_vision_s": round(inv["vision_encoder_s"] + syn["vision_encoder_s"], 3),
        "all_processor_s": round(inv["processor_s"] + syn["processor_s"], 3),
        "controller_expert_residual_s": round(wall - total_elapsed_calls, 3),
        "percent_of_wall": {
            "all_decode": round((inv["decode_s"] + syn["decode_s"]) / wall * 100, 2),
            "all_ttft_prefill": round((inv["ttft_s"] + syn["ttft_s"]) / wall * 100, 2),
            "investigation_decode": round(inv["decode_s"] / wall * 100, 2),
            "investigation_ttft": round(inv["ttft_s"] / wall * 100, 2),
            "synthesis_total": round(syn["elapsed_total_s"] / wall * 100, 2),
            "vision": round((inv["vision_encoder_s"] + syn["vision_encoder_s"]) / wall * 100, 2),
            "processor": round((inv["processor_s"] + syn["processor_s"]) / wall * 100, 2),
            "residual": round((wall - total_elapsed_calls) / wall * 100, 2),
        },
        "theoretical_single_stream_if_all_prefill_zero_speedup": round(
            wall / max(1.0, wall - (inv["ttft_s"] + syn["ttft_s"])), 3),
        "theoretical_single_stream_if_token_est_91pct_prefill_saved_speedup": round(
            wall / max(1.0, wall - 0.91 * (inv["ttft_s"] + syn["ttft_s"])), 3),
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    out_path = args.out_dir / "prefix_analysis_14160.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "wrote": str(out_path),
        "totals": summary["totals"],
        "cross_session_first_call": summary["cross_session_first_call"],
        "perf_by_kind": summary["perf_by_kind"],
        "time_budget": summary["time_budget"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
