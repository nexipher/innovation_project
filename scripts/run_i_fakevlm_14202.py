#!/usr/bin/env python3
"""§14.202 I FakeVLM official batch runner on frozen benchmark2000.

Official protocol: LlavaForConditionalGeneration BF16, low_cpu_mem_usage,
FlashAttention-2, verbatim prompt '<image>Does the image looks real/fake?',
padding=max_length, max_length=1024, truncation=True, max_new_tokens=256,
model generation_config, val_batch_size=16, workers=16, shuffle=False,
pin_memory=True. Every frozen 20-image batch is run as 16+4 segments using an
official-style torch DataLoader over the 20 images (one iterator yields 16 then
4). One model load; per-batch atomic landing; resume/dedup; progress every
batch; checkpoint and git commit/push every 10 batches; pause on disk <8GiB,
FS/attention/backend drift, OOM or inference failure without substituting any
non-official configuration."""
from __future__ import annotations
import argparse, collections, hashlib, json, os, shutil, subprocess, sys, threading, time, traceback
from datetime import datetime
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from transformers import AutoConfig, AutoProcessor, LlavaForConditionalGeneration

sys.path.insert(0, str(Path(__file__).resolve().parent))
import i_fakevlm_14202_common as I

I_LIGHT_PATHS = [
    "plan.md", "KNOWN_ISSUES.md", "claude_operation_log.md", ".gitignore",
    "scripts/i_fakevlm_14202_common.py", "scripts/prepare_benchmark2000_i_14202.py",
    "scripts/verify_fakevlm_fa2_14202.py", "scripts/run_i_fakevlm_14202.py",
    "scripts/show_i_progress_14202.py", "scripts/validate_benchmark2000_i_batch001.py",
    "scripts/analyze_benchmark2000_i_14202.py", "scripts/render_benchmark2000_i_reports.py",
    "scripts/build_i_workbench_14202.py", "scripts/validate_i_workbench_14202.js",
    "scripts/analyze_benchmark2000_9groups_14202.py", "scripts/render_benchmark2000_9groups_reports_14202.py",
    "sft_data/benchmark2000_i_fakevlm_14202/config",
    "sft_data/benchmark2000_i_fakevlm_14202/manifests",
    "sft_data/benchmark2000_i_fakevlm_14202/analysis",
    "sft_data/benchmark2000_i_fakevlm_14202/stage_reports",
    "sft_data/benchmark2000_i_fakevlm_14202/official_repo",
    "sft_data/benchmark2000_i_fakevlm_14202/progress.json",
    "sft_data/benchmark2000_i_fakevlm_14202/progress.txt",
    "sft_data/benchmark2000_i_fakevlm_14202/progress.html",
    "sft_data/benchmark2000_i_fakevlm_14202/progress.jsonl",
    "sft_data/benchmark2000_i_fakevlm_14202/state.json",
    "sft_data/benchmark2000_i_fakevlm_14202/REPORT_14202.md",
    "sft_data/benchmark2000_i_fakevlm_14202/EXECUTIVE_SUMMARY_14202.md",
    "sft_data/benchmark2000_i_fakevlm_14202/summary.json",
    "sft_data/benchmark2000_i_fakevlm_14202/workbench_i_integrity.json",
    "sft_data/benchmark2000_i_fakevlm_14202/workbench_i_validation.json",
    "sft_data/benchmark2000_i_fakevlm_14202/benchmark2000_i_review_delta_14202.zip.sha256",
]


def log(msg: str):
    I.LOGS.mkdir(parents=True, exist_ok=True)
    line = f"[{I.ts()}] {msg}"
    print(line, flush=True)
    with (I.LOGS / "i_runner.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _light_files(paths):
    out = []
    for rel in paths:
        p = I.ROOT / rel
        if not p.exists():
            continue
        if p.is_file():
            if p.stat().st_size <= 25 * (1024 ** 2) and not p.name.startswith("per_image_long"):
                out.append(rel)
        else:
            for q in p.rglob("*"):
                if not q.is_file():
                    continue
                r = str(q.relative_to(I.ROOT))
                if q.stat().st_size > 25 * (1024 ** 2) or q.name.startswith("per_image_long"):
                    continue
                if any(part in ("batches", "logs", "service", "review_i") for part in q.parts):
                    continue
                if q.name.startswith("progress.lock") or q.name.endswith((".zip", ".npz", ".png")):
                    continue
                if q.name == "tokenizer.json" and "snapshots" in q.parts:
                    continue
                if q.name == "test.json" and "fakeclue" in q.parts:
                    continue
                out.append(r)
    return sorted(set(out))


def git_commit_push(message: str, allow_push=True):
    existing = _light_files(I_LIGHT_PATHS)
    if not existing:
        return True
    try:
        subprocess.check_call(["git", "add", "--"] + existing, cwd=str(I.ROOT))
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(I.ROOT)).returncode == 0:
            log("git: nothing to commit"); return True
        full_msg = message
        if "Co-Authored-By:" not in full_msg:
            full_msg = full_msg + "\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"
        subprocess.check_call(["git", "commit", "-m", full_msg], cwd=str(I.ROOT))
        hd = I.git_cmd("rev-parse", "--short", "HEAD")
        log(f"git: committed {hd}")
    except Exception as exc:  # noqa: BLE001
        log(f"git commit failed: {exc}"); return False
    if allow_push:
        ok = False
        for i in range(2):
            try:
                subprocess.check_call(["git", "push", "origin", "HEAD"], cwd=str(I.ROOT), timeout=30)
                ok = True; break
            except Exception as exc:  # noqa: BLE001
                log(f"git push attempt {i+1} failed: {exc}")
                time.sleep(2)
        log("git: pushed" if ok else "git: push temporarily failed; local commit preserved")
    return True


def pause(reason: str, batch: int | None = None):
    log(f"PAUSE: {reason}")
    try:
        (I.EXP / "PAUSED_REASON.txt").write_text(f"[{I.ts()}] {reason}\n", encoding="utf-8")
    except Exception:
        pass
    try:
        st = I.jload(I.EXP / "state.json", {}) or {}
        st.update({"status": "paused", "paused_reason": reason, "current_batch": batch, "updated_at": I.ts()})
        I.jwrite(I.EXP / "state.json", st)
        I.update_progress(current_batch=batch, status="paused", event="paused", extra={"reason": reason})
    except Exception:
        pass
    return 2


def _mem_events():
    try:
        txt = Path("/sys/fs/cgroup/memory.events").read_text()
        d = {}
        for line in txt.splitlines():
            parts = line.split()
            if len(parts) == 2:
                try:
                    d[parts[0]] = int(parts[1])
                except Exception:
                    pass
        return d
    except Exception:
        return {}


def check_env(min_disk_gb=8.0, oom_baseline=None):
    issues = []
    try:
        st = os.statvfs("/root/autodl-tmp")
        free = st.f_bavail * st.f_frsize / (1024 ** 3)
        if free < min_disk_gb:
            issues.append(f"disk free {free:.2f}GB < {min_disk_gb}GiB")
    except Exception as exc:
        issues.append(f"disk check failed: {exc}")
    ev = _mem_events()
    if oom_baseline is not None and ev.get("oom_kill", 0) > int(oom_baseline):
        issues.append(f"cgroup oom_kill increased baseline={oom_baseline} now={ev}")
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.total,memory.used",
                                       "--format=csv,noheader,nounits"], text=True, timeout=15).strip()
        if not out:
            issues.append("no GPU")
    except Exception as exc:
        issues.append(f"gpu check failed: {exc}")
    return issues


class GpuMon:
    def __init__(self):
        self.samples = []; self.stop_evt = threading.Event()
        self.t = threading.Thread(target=self._run, daemon=True); self.t.start()
    def _run(self):
        while not self.stop_evt.is_set():
            try:
                out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                                               "--format=csv,noheader,nounits"], text=True, timeout=5).strip().splitlines()[0]
                a = [float(x.strip()) for x in out.split(",")]
                self.samples.append({"t": time.time(), "used_mb": a[0], "total_mb": a[1], "util": a[2]})
            except Exception:
                pass
            self.stop_evt.wait(0.5)
    def stop(self):
        self.stop_evt.set(); self.t.join(timeout=3)
    def summary(self, since_t=None):
        xs = [s for s in self.samples if since_t is None or s["t"] >= since_t]
        if not xs:
            return {"n": 0}
        return {"n": len(xs), "mem_used_mb_mean": round(sum(s["used_mb"] for s in xs) / len(xs), 1),
                "mem_used_mb_max": max(s["used_mb"] for s in xs),
                "mem_total_mb": xs[-1]["total_mb"],
                "gpu_util_mean": round(sum(s["util"] for s in xs) / len(xs), 2),
                "gpu_util_max": max(s["util"] for s in xs)}


def sha16_tensor(t):
    arr = np.ascontiguousarray(t.detach().cpu().numpy())
    if str(t.dtype) in ("torch.bfloat16", "torch.float16"):
        arr = arr.view(np.uint16)
    return hashlib.sha256(arr.tobytes()).hexdigest()[:16]


class OfficialStyleDataset(Dataset):
    """Mirrors official scripts/eval.py legion_cls_dataset.__getitem__ exactly for
    text/image/processor args, but returns sample_id/path instead of truth labels.
    All frozen images are RGB (verified Stage0), so Image.open is equivalent to
    Image.open(...).convert('RGB'); processor do_convert_rgb=true."""
    def __init__(self, samples, processor):
        super().__init__()
        self.samples = samples
        self.processor = processor

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        s = self.samples[idx]
        image = Image.open(s["path"])
        inputs = self.processor(
            text=I.OFFICIAL_QUESTION,
            images=image,
            return_tensors="pt",
            padding="max_length",
            max_length=1024,
            truncation=True,
        )
        return inputs, s["sample_id"], s["path"]


def setup_processor_and_config():
    cfg = AutoConfig.from_pretrained(str(I.MODEL_PATH), local_files_only=True)
    proc = AutoProcessor.from_pretrained(
        str(I.PROCESSOR_PATH), local_files_only=True,
        patch_size=cfg.vision_config.patch_size,
        vision_feature_select_strategy=cfg.vision_feature_select_strategy,
        num_additional_image_tokens=1,
    )
    proc.patch_size = cfg.vision_config.patch_size
    proc.num_additional_image_tokens = 1
    proc.vision_feature_select_strategy = cfg.vision_feature_select_strategy
    return proc, cfg


def load_official_model():
    """Official config: LlavaForConditionalGeneration, BF16, low_cpu_mem_usage,
    FlashAttention 2. transformers 5.14 removed use_flash_attention_2 kwarg;
    attn_implementation='flash_attention_2' is the direct API equivalent.
    torch_dtype kept as official kwarg (accepted as BC alias in 5.14)."""
    t0 = time.perf_counter()
    model, info = LlavaForConditionalGeneration.from_pretrained(
        str(I.MODEL_PATH),
        torch_dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
        attn_implementation="flash_attention_2",
        local_files_only=True,
        use_safetensors=True,
        output_loading_info=True,
    )
    load_s = time.perf_counter() - t0
    for k in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs"):
        if info.get(k):
            raise RuntimeError(f"model loading issue {k}: {str(info[k])[:800]}")
    model.eval()
    model = model.cuda()
    attn = getattr(model.config, "_attn_implementation", None)
    if attn != "flash_attention_2":
        raise RuntimeError(f"effective attention implementation is {attn!r}, expected flash_attention_2")
    inner = getattr(model, "model", None) or model
    lm_attn = getattr(getattr(getattr(inner, "language_model", None), "config", None), "_attn_implementation", None)
    first_layers = None
    try:
        lm = inner.language_model
        layers = getattr(getattr(lm, "model", lm), "layers")
        first_layers = layers[0].self_attn.__class__.__name__
    except Exception:
        pass
    try:
        import flash_attn
        fa = {"version": getattr(flash_attn, "__version__", None), "file": flash_attn.__file__}
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"flash_attn import failed after load: {exc}")
    meta = {
        "loaded_at": I.ts(), "load_seconds": round(load_s, 3),
        "model_class": model.__class__.__name__,
        "model_path": str(I.MODEL_PATH),
        "attn_implementation_config": attn,
        "language_model_attn_implementation": lm_attn,
        "first_language_layer_self_attn_class": first_layers,
        "dtype_first_param": str(next(model.parameters()).dtype),
        "device_first_param": str(next(model.parameters()).device),
        "flash_attn": fa,
        "torch_version": torch.__version__, "torch_cuda": torch.version.cuda,
        "transformers_version": __import__("transformers").__version__,
        "generation_config_dict": model.generation_config.to_dict(),
        "eos_token_id": model.generation_config.eos_token_id,
        "pad_token_id": model.generation_config.pad_token_id,
        "bos_token_id": model.generation_config.bos_token_id,
        "loading_info_counts": {k: len(v) for k, v in info.items() if isinstance(v, (list, tuple))},
        "official_kwargs_mapping": {
            "official_use_flash_attention_2": True,
            "used_attn_implementation": "flash_attention_2",
            "note": "transformers 5.14 removed use_flash_attention_2 kwarg; attn_implementation='flash_attention_2' is equivalent and verified effective",
        },
        "cuda_device_name": torch.cuda.get_device_name(0),
    }
    I.jwrite(I.CONFIG / "model_load_info.json", meta)
    return model, info, meta


def batch_is_done(batch: int):
    d = I.batch_dir(batch)
    payload = I.jload(I.batch_manifest_path(batch), {}) or {}
    samples = payload.get("samples") or []
    if not (d / "batch_done.json").exists() or not (d / "records.json").exists():
        return False
    done_meta = I.jload(d / "batch_done.json", {}) or {}
    old = I.jload(d / "records.json", []) or []
    ids = [r.get("sample_id") for r in old if isinstance(r, dict)]
    return bool(done_meta.get("done") and len(samples) == 20 and len(old) == 20
                and len(set(ids)) == 20 and set(ids) == {s["sample_id"] for s in samples})


def run_batch(batch: int, model, processor, gpu_mon, sha_by_sid, oom_baseline):
    payload = I.jload(I.batch_manifest_path(batch))
    samples = payload["samples"]
    d = I.batch_dir(batch); d.mkdir(parents=True, exist_ok=True)
    (d / "traces").mkdir(exist_ok=True)
    # resume/dedup: only reuse when batch_done.json complete; partial batch reruns atomically as 16+4
    if batch_is_done(batch):
        return {"batch": batch, "n_records": 20, "n_new": 0, "n_reused": 20,
                "skipped": True, "wall_s": 0.0, "failures": 0, "complete": True,
                "segments": (I.jload(d / "run_meta.json", {}) or {}).get("segments", [])}
    partial_old = []
    if (d / "records.json").exists():
        x = I.jload(d / "records.json", None)
        if isinstance(x, list):
            partial_old = x
    batch_start_t = time.time(); wall_t0 = time.perf_counter()
    old_attempts = {r.get("sample_id"): int(r.get("attempts") or 1) for r in partial_old if isinstance(r, dict)}
    log(f"[I b{batch:03d}] start n=20 segments=16+4 workers=16 partial_old={len(partial_old)}")
    ds = OfficialStyleDataset(samples, processor)
    loader = DataLoader(ds, batch_size=16, shuffle=False, num_workers=16, pin_memory=True)
    records = []
    segments_meta = []
    failures = []
    seg_idx = 0
    try:
        for inputs, sids, paths in loader:
            sids = list(sids); paths = list(paths)
            expected = [s["sample_id"] for s in samples[seg_idx * 16:]]
            if seg_idx == 0:
                expected = [s["sample_id"] for s in samples[:16]]
            else:
                expected = [s["sample_id"] for s in samples[16:]]
            if sids != expected:
                raise RuntimeError(f"dataloader order mismatch batch{batch} seg{seg_idx}: {sids[:3]} vs {expected[:3]}")
            n = len(sids)
            if n not in (16, 4):
                raise RuntimeError(f"unexpected segment batch size {n}")
            seg_t0 = time.perf_counter()
            # exact official tensor handling
            for k in ("input_ids", "attention_mask", "pixel_values"):
                inputs[k] = inputs[k].squeeze().to("cuda")
            if tuple(inputs["input_ids"].shape) != (n, 1024):
                raise RuntimeError(f"input_ids shape {tuple(inputs['input_ids'].shape)} != ({n},1024)")
            if tuple(inputs["pixel_values"].shape) != (n, 3, 336, 336):
                raise RuntimeError(f"pixel_values shape {tuple(inputs['pixel_values'].shape)}")
            img_tok_counts = (inputs["input_ids"] == 32000).sum(dim=1).tolist()
            attn_counts = inputs["attention_mask"].sum(dim=1).tolist()
            if any(int(x) != 576 for x in img_tok_counts):
                raise RuntimeError(f"image token count !=576: {img_tok_counts}")
            transfer_s = time.perf_counter() - seg_t0
            row_hashes = []
            for r_i in range(n):
                row_hashes.append({
                    "sample_id": sids[r_i],
                    "pixel_values_sha16": sha16_tensor(inputs["pixel_values"][r_i]),
                    "input_ids_sha16": sha16_tensor(inputs["input_ids"][r_i]),
                    "attention_mask_sha16": sha16_tensor(inputs["attention_mask"][r_i]),
                    "image_tokens": int(img_tok_counts[r_i]),
                    "nonpad_prompt_tokens": int(attn_counts[r_i]),
                })
            # exact official generate call (no extra generation args)
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
            gen_t0 = time.perf_counter()
            with torch.no_grad():
                output = model.generate(**inputs, max_new_tokens=256)
            torch.cuda.synchronize()
            gen_s = time.perf_counter() - gen_t0
            peak_alloc = torch.cuda.max_memory_allocated() / (1024 ** 3)
            peak_reserved = torch.cuda.max_memory_reserved() / (1024 ** 3)
            cur_alloc = torch.cuda.memory_allocated() / (1024 ** 3)
            dec_t0 = time.perf_counter()
            input_len = int(inputs["input_ids"].shape[-1])
            out_len = int(output.shape[-1])
            pad_id = int(processor.tokenizer.pad_token_id)
            eos_id = int(processor.tokenizer.eos_token_id)
            seg_records = []
            for r_i in range(n):
                sid = sids[r_i]
                full_ids = output[r_i].detach().cpu()
                full_decode = processor.decode(full_ids, skip_special_tokens=True)
                response_official = I.official_response_from_full_decode(full_decode)
                raw_gen = [int(x) for x in full_ids[input_len:].tolist()]
                # strip trailing pad tokens only (generation pads finished rows to batch max)
                trimmed = list(raw_gen)
                while trimmed and trimmed[-1] == pad_id:
                    trimmed.pop()
                eos_present = bool(trimmed and trimmed[-1] == eos_id)
                non_pad_count_with_eos = len(trimmed)
                if eos_present:
                    text_ids = trimmed[:-1]
                    finish_reason = "stop_eos"
                    reach_limit = False
                else:
                    text_ids = trimmed
                    reach_limit = bool(non_pad_count_with_eos >= 256 or len(raw_gen) >= 256)
                    finish_reason = "length_max_new_tokens" if reach_limit else "stop_no_eos"
                generated_text = processor.decode(torch.tensor(text_ids, dtype=torch.long), skip_special_tokens=True)
                truncated = reach_limit
                parsed = I.finalize_i_parse(response_official, generated_text,
                                            truncated=truncated, inference_failed=False)
                image_path = paths[r_i]
                sha_row = sha_by_sid.get(sid, {})
                rec = {
                    "schema": "benchmark2000_i_fakevlm_record_14202/1",
                    "group": "I_fakevlm", "sample_id": sid, "batch": batch,
                    "order": int(samples[seg_idx * 16 + r_i]["order"]) if seg_idx == 0 else int(samples[16 + r_i]["order"]),
                    "image_rel": samples[seg_idx * 16 + r_i]["image_rel"] if seg_idx == 0 else samples[16 + r_i]["image_rel"],
                    "image_path": image_path,
                    "image_sha256": sha_row.get("file_sha256"),
                    "official_question": I.OFFICIAL_QUESTION,
                    "official_question_sha256": I.OFFICIAL_QUESTION_SHA256,
                    "official_question_sha16": I.OFFICIAL_QUESTION_SHA16,
                    "system_prompt_sent": None,
                    "chat_template_sent": None,
                    "history_messages": 0,
                    "images_attached": 1,
                    "model_input_audit": [{
                        "role": "user", "image_rel": samples[seg_idx * 16 + r_i]["image_rel"] if seg_idx == 0 else samples[16 + r_i]["image_rel"],
                        "text": I.OFFICIAL_QUESTION, "text_sha256": I.OFFICIAL_QUESTION_SHA256,
                    }],
                    "input_stats": {
                        "input_tokens_padded": input_len,
                        "prompt_nonpad_tokens": int(attn_counts[r_i]),
                        "image_tokens": int(img_tok_counts[r_i]),
                        "text_prompt_tokens": int(attn_counts[r_i]) - int(img_tok_counts[r_i]),
                        "left_pad_tokens": int(input_len - attn_counts[r_i]),
                        "pixel_values_shape": list(inputs["pixel_values"].shape[1:]),
                        "pixel_values_dtype_sent_to_model": str(inputs["pixel_values"].dtype),
                    },
                    "input_row_hashes": row_hashes[r_i],
                    "batch_segment_index": seg_idx,
                    "batch_segment_size": n,
                    "batch_generate_s": round(gen_s, 4),
                    "elapsed_s": round(gen_s / n, 4),
                    "elapsed_definition": "batch_generate_seconds_allocated_per_image_in_segment",
                    "segment_peak_vram_alloc_gb": round(peak_alloc, 3),
                    "segment_peak_vram_reserved_gb": round(peak_reserved, 3),
                    "segment_cur_vram_alloc_after_gen_gb": round(cur_alloc, 3),
                    "generated_raw_slots": len(raw_gen),
                    "generated_token_ids": text_ids,
                    "generated_token_ids_including_eos": trimmed,
                    "generated_token_count_text": len(text_ids),
                    "generated_token_count_including_eos": non_pad_count_with_eos,
                    "generated_slots_raw": len(raw_gen),
                    "eos_token_generated": eos_present,
                    "eos_token_id": eos_id,
                    "pad_token_id": pad_id,
                    "reached_max_new_tokens_256": reach_limit,
                    "generation_finish_reason": finish_reason,
                    "input_len": input_len,
                    "output_len": out_len,
                    "full_decode": full_decode,
                    "response_official": response_official,
                    "generated_text": generated_text,
                    "parsed": parsed,
                    "official_label": parsed.get("official_label"),
                    "official_rule": parsed.get("official_rule"),
                    "sens_label": parsed.get("sens_label"),
                    "sens_rule": parsed.get("sens_rule"),
                    "parse_disagreement": parsed.get("parse_disagreement"),
                    "formal_overall": parsed.get("formal_overall"),
                    "formal_accepted": parsed.get("formal_accepted"),
                    "formal_status": parsed.get("formal_status"),
                    "outcome_category": parsed.get("outcome_category"),
                    "abnormal_char_flag": parsed.get("abnormal_char_flag"),
                    "repetition_flag": parsed.get("repetition_flag"),
                    "attempts": int(old_attempts.get(sid, 1)) if partial_old else 1,
                    "resumed_partial_rerun": bool(partial_old),
                    "inference_failed": False,
                    "inference_error": None,
                    "started_at": I.ts(),
                    "finished_at": I.ts(),
                    "trace_path": str((d / "traces" / f"{sid}.json").relative_to(I.ROOT)),
                }
                I.jwrite(d / "traces" / f"{sid}.json", rec)
                seg_records.append(rec)
                rec["_seg_idx"] = seg_idx
                records.append(rec)
            decode_s = time.perf_counter() - dec_t0
            seg_meta = {
                "segment_index": seg_idx, "segment_size": n, "sample_ids": sids,
                "transfer_s": round(transfer_s, 4), "generate_s": round(gen_s, 4),
                "decode_and_build_s": round(decode_s, 4),
                "per_image_generate_s": round(gen_s / n, 4),
                "peak_vram_alloc_gb": round(peak_alloc, 3),
                "peak_vram_reserved_gb": round(peak_reserved, 3),
                "output_shape": list(output.shape),
                "image_tokens_all_576": all(int(x) == 576 for x in img_tok_counts),
                "nonpad_prompt_tokens_all_586": all(int(x) == 586 for x in attn_counts),
                "started_at": I.ts(), "finished_at": I.ts(),
            }
            segments_meta.append(seg_meta)
            log(f"[I b{batch:03d}] segment{seg_idx} n={n} gen={gen_s:.2f}s per_img={gen_s/n:.3f}s peak_alloc={peak_alloc:.2f}GB peak_reserved={peak_reserved:.2f}GB out={list(output.shape)}")
            for rec in seg_records:
                p = rec["parsed"]
                print(f"[I b{batch:03d}] {rec['sample_id']} official={rec['official_label']} sens={rec['sens_label']} "
                      f"outcome={rec['outcome_category']} tok={rec['generated_token_count_text']} "
                      f"trunc={rec['reached_max_new_tokens_256']} abn={rec['abnormal_char_flag']} rep={rec['repetition_flag']} "
                      f"t={rec['elapsed_s']}s text={rec['generated_text'][:90]!r}", flush=True)
                rec.pop("_seg_idx", None)
            seg_idx += 1
            # release tensors before next segment
            del output, inputs
            torch.cuda.empty_cache()
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
        log(f"[I b{batch:03d}] EXCEPTION {err}\n{traceback.format_exc()[:2500]}")
        failures.append({"batch": batch, "error": err, "type": type(exc).__name__,
                         "timestamp": I.ts(), "traceback": traceback.format_exc()[:4000]})
        I.jwrite(d / "failures.json", failures)
        with (d / "failures.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
        raise
    records.sort(key=lambda r: (int(r["order"]), r["sample_id"]))
    I.jwrite(d / "records.json", records)
    with (d / "records.jsonl").open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    I.jwrite(d / "failures.json", failures)
    wall = round(time.perf_counter() - wall_t0, 3)
    gs = gpu_mon.summary(batch_start_t)
    I.jwrite(d / "gpu_summary.json", gs)
    run_meta = {
        "schema": "benchmark2000_i_run_meta_14202/1", "group": "I_fakevlm", "batch": batch,
        "batch_wall_s": wall, "n_requested": 20, "n_records": len(records),
        "n_new_inferred": len(records), "n_reused": 0, "n_failed": 0,
        "segments": segments_meta,
        "official_question": I.OFFICIAL_QUESTION,
        "official_question_sha256": I.OFFICIAL_QUESTION_SHA256,
        "model_id": I.MODEL_ID, "model_revision": I.MODEL_REVISION,
        "processor_id": I.PROCESSOR_ID, "processor_revision": I.PROCESSOR_REVISION,
        "dtype": "bfloat16", "attention": "flash_attention_2",
        "max_length": 1024, "padding": "max_length", "truncation": True,
        "max_new_tokens": 256, "val_batch_size": 16, "workers": 16,
        "per_frozen_batch_segments": [16, 4], "shuffle": False, "pin_memory": True,
        "gpu_summary": gs, "started_at": I.ts(), "finished_at": I.ts(),
    }
    I.jwrite(d / "run_meta.json", run_meta)
    complete = len(records) == 20 and seg_idx == 2 and all(s["segment_size"] in (16, 4) for s in segments_meta)
    if complete:
        I.jwrite(d / "batch_done.json", {
            "group": "I_fakevlm", "batch": batch, "n_records": len(records),
            "n_requested": 20, "done": True, "n_new_inferred": len(records),
            "n_reused": 0, "finished_at": I.ts(),
        })
    return {"batch": batch, "n_records": len(records), "n_new": len(records), "n_reused": 0,
            "skipped": False, "wall_s": wall, "failures": 0, "complete": complete,
            "segments": segments_meta}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--batches", default="")
    ap.add_argument("--checkpoint-every", type=int, default=10)
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-commit", action="store_true")
    ap.add_argument("--finalize", action="store_true")
    args = ap.parse_args()
    I.ensure_dirs()
    batches = ([int(x) for x in args.batches.split(",") if x.strip()]
               if args.batches else list(range(args.batch_start, args.batch_end + 1)))
    state = I.jload(I.EXP / "state.json", {}) or {}
    state.update({"status": "running", "started_at": state.get("started_at") or I.ts(),
                  "current_batch": batches[0], "paused_reason": None, "updated_at": I.ts()})
    I.jwrite(I.EXP / "state.json", state)
    (I.EXP / "PAUSED_REASON.txt").unlink(missing_ok=True)
    prep = I.jload(I.CONFIG / "prepare_audit.json", {}) or {}
    if not prep.get("ok"):
        return pause("prepare_audit_not_ok", batches[0])
    proto = I.jload(I.CONFIG / "protocol_i.json", {}) or {}
    if proto.get("official_question_sha256") != I.OFFICIAL_QUESTION_SHA256:
        return pause("official_question_sha_drift", batches[0])
    fa2 = I.jload(I.CONFIG / "fakevlm_fa2_verify.json", {}) or {}
    if not fa2.get("ok"):
        return pause("fa2_preflight_not_ok", batches[0])
    oom_baseline = (_mem_events().get("oom_kill", 0))
    issues = check_env(8.0, oom_baseline)
    if issues:
        return pause("; ".join(issues), batches[0])
    # Stage0 frozen hash recheck (light)
    for rel, expected in I.FROZEN_HASHES.items():
        if I.sha256_file(I.DATA / rel) != expected:
            return pause(f"frozen_hash_drift_before_run:{rel}", batches[0])
    if I.sha256_file(I.CONFIG / "official_question.txt") != I.OFFICIAL_QUESTION_SHA256:
        return pause("official_question_file_sha_drift", batches[0])
    pending = [b for b in batches if not batch_is_done(b)]
    if not pending:
        log(f"explicit_skip: all requested batches already complete (dedup) batches={batches}; no model load/inference")
        I.update_progress(current_batch=batches[-1], status="running", event="explicit_skip",
                          extra={"batches": batches, "skipped": True})
        return 0
    sha_by_sid = {r["sample_id"]: r for r in (I.jload(I.CONFIG / "images_sha_verified.json", {}) or {}).get("rows", [])}
    log(f"loading FakeVLM model once from {I.MODEL_PATH}")
    processor, cfg = setup_processor_and_config()
    model, load_info, load_meta = load_official_model()
    log(f"model loaded: dtype={load_meta['dtype_first_param']} attn={load_meta['attn_implementation_config']} "
        f"lm_attn={load_meta['language_model_attn_implementation']} flash_attn={load_meta['flash_attn']}")
    gpu_mon = GpuMon()
    try:
        I.update_progress(current_batch=batches[0], status="running", event="run_start",
                          extra={"batches": batches, "attention": "flash_attention_2",
                                 "model_load_seconds": load_meta["load_seconds"]})
        for batch in batches:
            issues = check_env(8.0, oom_baseline)
            if issues:
                return pause("; ".join(issues), batch)
            I.update_progress(current_batch=batch, status="running", event="batch_start", extra={"batch": batch})
            try:
                meta = run_batch(batch, model, processor, gpu_mon, sha_by_sid, oom_baseline)
            except Exception as exc:  # noqa: BLE001
                return pause(f"batch{batch:03d} failed: {type(exc).__name__}: {str(exc)[:500]}", batch)
            I.update_progress(current_batch=batch, status="running",
                              event="batch_done" if meta["complete"] else "batch_incomplete",
                              extra={k: v for k, v in meta.items() if k != "segments"})
            log(f"I batch{batch:03d} " + json.dumps({k: v for k, v in meta.items() if k != "segments"}, ensure_ascii=False))
            if not meta["complete"]:
                return pause(f"I batch{batch:03d} incomplete", batch)
            if batch % args.checkpoint_every == 0:
                snap_dir = I.ANALYSIS / "progress_snapshots"; snap_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(I.EXP / "progress.json", snap_dir / f"I_fakevlm_batch{batch:03d}.json")
                if not args.no_commit:
                    git_commit_push(f"chore(plan-14.202): I_fakevlm checkpoint batch{batch:03d}",
                                    allow_push=not args.no_push)
        complete_all = all(
            (I.jload(I.batch_dir(b) / "batch_done.json", {}) or {}).get("done")
            for b in range(1, 101))
    finally:
        gpu_mon.stop()
    if complete_all:
        I.update_progress(current_batch=100, status="completed", event="all_batches_complete")
        log("all 100 I batches complete")
        if args.finalize:
            for script in ("analyze_benchmark2000_i_14202.py", "render_benchmark2000_i_reports.py",
                           "build_i_workbench_14202.py"):
                sp = I.ROOT / "scripts" / script
                if sp.exists():
                    log(f"final step start {script}")
                    rc = subprocess.call([sys.executable, str(sp)], cwd=str(I.ROOT))
                    log(f"final step {script} rc={rc}")
                else:
                    log(f"final step {script} missing")
            I.update_progress(current_batch=100, status="completed", event="all_complete_finalized")
            if not args.no_commit:
                git_commit_push("feat(plan-14.202): I FakeVLM 2000 complete + nine-group analysis/report",
                                allow_push=not args.no_push)
    else:
        I.update_progress(current_batch=batches[-1], status="completed", event="requested_batches_complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
