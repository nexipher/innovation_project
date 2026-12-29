#!/usr/bin/env python3
"""§14.203 J FakeShield Stage 1/2 DTE-FDM + DTG official-compatible runner.

Reuses verified runtime312 env and deployed weights; runs official
FakeShield-main DTE-FDM `llava.eval.model_vqa` logic one image at a time:
DTG resnet50 -> automatic domain prefix -> official eval_jsonl question ->
llava_v1 template -> official process_images -> model.generate (fp16,
temperature=0.2, do_sample=True, top_p=None, num_beams=1, max_new_tokens=1024,
use_cache=True). Adds: fixed per-sample seed for resume reproducibility,
saving question/DTG/scores/raw text/token counts/parser/proxy/elapsed/VRAM,
per-batch atomic records/resume, progress updates, disk/GPU guards,
checkpoint commits/pushes. Does not modify external FakeShield deployment."""
from __future__ import annotations
import os, sys
# Must be set before torch/numpy import; parent shell should also set these.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("TORCH_FORCE_WEIGHTS_ONLY_LOAD", "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("PYTHONNOUSERSITE", "1")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import argparse, hashlib, json, random, shutil, subprocess, threading, time, traceback
from pathlib import Path
import i_fakevlm_14202_common as I  # reuse progress helpers? no; only generic? avoid side effects
sys.path.insert(0, SCRIPT_DIR)
import j_fakeshield_14203_common as J

J_LIGHT_PATHS = [
    "plan.md", "KNOWN_ISSUES.md", "claude_operation_log.md", ".gitignore",
    "scripts/j_fakeshield_14203_common.py", "scripts/prepare_benchmark2000_j_14203.py",
    "scripts/run_j_fakeshield_dte_14203.py", "scripts/run_j_fakeshield_loc_14203.py",
    "scripts/show_j_progress_14203.py", "scripts/validate_benchmark2000_j_batch001.py",
    "scripts/build_j_batch001_review_14203.py", "scripts/analyze_benchmark2000_j_14203.py",
    "scripts/render_benchmark2000_j_reports.py", "scripts/build_j_workbench_14203.py",
    "scripts/validate_j_workbench_14203.js", "scripts/validate_j_http_14203.py",
    "scripts/finalize_docs_j_14203.py",
    "sft_data/benchmark2000_j_fakeshield_14203/config",
    "sft_data/benchmark2000_j_fakeshield_14203/manifests",
    "sft_data/benchmark2000_j_fakeshield_14203/analysis",
    "sft_data/benchmark2000_j_fakeshield_14203/stage_reports",
    "sft_data/benchmark2000_j_fakeshield_14203/progress.json",
    "sft_data/benchmark2000_j_fakeshield_14203/progress.txt",
    "sft_data/benchmark2000_j_fakeshield_14203/progress.html",
    "sft_data/benchmark2000_j_fakeshield_14203/progress.jsonl",
    "sft_data/benchmark2000_j_fakeshield_14203/state.json",
    "sft_data/benchmark2000_j_fakeshield_14203/REPORT_14203.md",
    "sft_data/benchmark2000_j_fakeshield_14203/EXECUTIVE_SUMMARY_14203.md",
    "sft_data/benchmark2000_j_fakeshield_14203/summary.json",
    "sft_data/benchmark2000_j_fakeshield_14203/workbench_j_integrity.json",
    "sft_data/benchmark2000_j_fakeshield_14203/workbench_j_validation.json",
    "sft_data/benchmark2000_j_fakeshield_14203/workbench_j_http_validation.json",
    "sft_data/benchmark2000_j_fakeshield_14203/benchmark2000_j_review_14203.zip.sha256",
]


def log(msg: str, fname="j_dte_runner.log"):
    J.LOGS.mkdir(parents=True, exist_ok=True)
    line = f"[{J.ts()}] {msg}"
    print(line, flush=True)
    with (J.LOGS / fname).open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _light_files(paths):
    out = []
    for rel in paths:
        p = J.ROOT / rel
        if not p.exists():
            continue
        if p.is_file():
            if p.stat().st_size <= 25 * (1024 ** 2) and not p.name.startswith("per_image_long"):
                out.append(rel)
        else:
            for q in p.rglob("*"):
                if not q.is_file():
                    continue
                r = str(q.relative_to(J.ROOT))
                if q.stat().st_size > 25 * (1024 ** 2) or q.name.startswith("per_image_long"):
                    continue
                if any(part in ("batches", "logs", "review_j", "detection", "localization", "masks", "overlays") for part in q.parts):
                    # keep only config/manifests/analysis/stage_reports; never batches/logs/review
                    if "sft_data/benchmark2000_j_fakeshield_14203/config" not in r and \
                       "sft_data/benchmark2000_j_fakeshield_14203/manifests" not in r and \
                       "sft_data/benchmark2000_j_fakeshield_14203/analysis" not in r and \
                       "sft_data/benchmark2000_j_fakeshield_14203/stage_reports" not in r:
                        continue
                if q.name.startswith("progress.lock") or q.name.endswith((".zip", ".npz", ".png")):
                    continue
                if q.name == "tokenizer.json" and "snapshots" in q.parts:
                    continue
                out.append(r)
    return sorted(set(out))


def git_commit_push(message: str, allow_push=True):
    existing = _light_files(J_LIGHT_PATHS)
    if not existing:
        return True
    try:
        subprocess.check_call(["git", "add", "--"] + existing, cwd=str(J.ROOT))
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(J.ROOT)).returncode == 0:
            log("git: nothing to commit"); return True
        if "Co-Authored-By:" not in message:
            message = message + "\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"
        subprocess.check_call(["git", "commit", "-m", message], cwd=str(J.ROOT))
        log(f"git: committed {J.git_cmd('rev-parse', '--short', 'HEAD')}")
    except Exception as exc:  # noqa: BLE001
        log(f"git commit failed: {exc}"); return False
    if allow_push:
        ok = False
        for i in range(2):
            try:
                subprocess.check_call(["git", "push", "origin", "HEAD"], cwd=str(J.ROOT), timeout=30)
                ok = True; break
            except Exception as exc:  # noqa: BLE001
                log(f"git push attempt {i+1} failed: {exc}")
                time.sleep(2)
        log("git: pushed" if ok else "git: push temporarily failed; local commit preserved")
    return True


def pause(reason: str, batch: int | None = None, phase: str | None = None):
    log(f"PAUSE: {reason}")
    try:
        (J.EXP / "PAUSED_REASON.txt").write_text(f"[{J.ts()}] {reason}\n", encoding="utf-8")
    except Exception:
        pass
    try:
        st = J.jload(J.EXP / "state.json", {}) or {}
        st.update({"status": "paused", "paused_reason": reason, "current_batch": batch, "updated_at": J.ts()})
        J.jwrite(J.EXP / "state.json", st)
        J.update_progress(phase=phase, status="paused", current_batch=batch, event="paused", extra={"reason": reason})
    except Exception:
        pass
    return 2


def _mem_events():
    try:
        d = {}
        for line in Path("/sys/fs/cgroup/memory.events").read_text().splitlines():
            p = line.split()
            if len(p) == 2:
                try: d[p[0]] = int(p[1])
                except Exception: pass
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
        if not out: issues.append("no GPU")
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
        if not xs: return {"n": 0}
        return {"n": len(xs), "mem_used_mb_mean": round(sum(s["used_mb"] for s in xs) / len(xs), 1),
                "mem_used_mb_max": max(s["used_mb"] for s in xs),
                "mem_total_mb": xs[-1]["total_mb"],
                "gpu_util_mean": round(sum(s["util"] for s in xs) / len(xs), 2),
                "gpu_util_max": max(s["util"] for s in xs)}


def setup_official_imports():
    # Official-compatible working dir & import paths (must run after env vars, before llava import)
    os.chdir(str(J.FS_REPO))
    if str(J.FS_REPO / "DTE-FDM") not in sys.path:
        sys.path.insert(0, str(J.FS_REPO / "DTE-FDM"))
    import torch
    from PIL import Image
    from llava.constants import IMAGE_TOKEN_INDEX, DEFAULT_IMAGE_TOKEN, DEFAULT_IM_START_TOKEN, DEFAULT_IM_END_TOKEN
    from llava.conversation import conv_templates
    from llava.model.builder import load_pretrained_model
    from llava.utils import disable_torch_init
    from llava.mm_utils import tokenizer_image_token, process_images
    from llava.eval.model_vqa import DomainTagGenerator
    return {
        "torch": torch, "Image": Image, "IMAGE_TOKEN_INDEX": IMAGE_TOKEN_INDEX,
        "DEFAULT_IMAGE_TOKEN": DEFAULT_IMAGE_TOKEN, "DEFAULT_IM_START_TOKEN": DEFAULT_IM_START_TOKEN,
        "DEFAULT_IM_END_TOKEN": DEFAULT_IM_END_TOKEN, "conv_templates": conv_templates,
        "load_pretrained_model": load_pretrained_model, "disable_torch_init": disable_torch_init,
        "tokenizer_image_token": tokenizer_image_token, "process_images": process_images,
        "DomainTagGenerator": DomainTagGenerator,
    }


def load_models(M):
    torch = M["torch"]
    t0 = time.perf_counter()
    M["disable_torch_init"]()
    DTG = M["DomainTagGenerator"](model_path="./weight/fakeshield-v1-22b/DTG.pth")
    tokenizer, model, image_processor, context_len = M["load_pretrained_model"](
        "./weight/fakeshield-v1-22b/DTE-FDM", None, "llava-v1.5-13b")
    load_s = time.perf_counter() - t0
    torch.cuda.synchronize()
    meta = {
        "loaded_at": J.ts(), "load_seconds": round(load_s, 3),
        "cwd": os.getcwd(), "model_path_arg": "./weight/fakeshield-v1-22b/DTE-FDM",
        "model_path_resolved": str(J.FS_DTE_MODEL), "dtg_arg": "./weight/fakeshield-v1-22b/DTG.pth",
        "dtg_path_resolved": str(J.FS_DTG),
        "model_class": model.__class__.__name__, "model_training_mode": bool(model.training),
        "model_dtype_first_param": str(next(model.parameters()).dtype),
        "model_device_first_param": str(next(model.parameters()).device),
        "model_config_name_or_path": getattr(model.config, "_name_or_path", None),
        "model_config_mm_use_im_start_end": getattr(model.config, "mm_use_im_start_end", None),
        "model_config_image_aspect_ratio": getattr(model.config, "image_aspect_ratio", None),
        "model_config_mm_vision_tower": getattr(model.config, "mm_vision_tower", None),
        "vision_tower_class": model.get_vision_tower().__class__.__name__ if hasattr(model, "get_vision_tower") else None,
        "vision_tower_name": getattr(model.get_vision_tower(), "vision_tower_name", None) if hasattr(model, "get_vision_tower") else None,
        "vision_tower_loaded": getattr(model.get_vision_tower(), "is_loaded", None) if hasattr(model, "get_vision_tower") else None,
        "context_len": context_len,
        "image_processor_class": image_processor.__class__.__name__,
        "image_processor_crop_size": getattr(image_processor, "crop_size", None),
        "tokenizer_class": tokenizer.__class__.__name__,
        "tokenizer_vocab_size": len(tokenizer),
        "tokenizer_model_max_length": getattr(tokenizer, "model_max_length", None),
        "dtg_model_class": DTG.model.__class__.__name__, "dtg_device": str(DTG.device),
        "dtg_num_classes": DTG.num_classes,
        "torch": torch.__version__, "torch_cuda": torch.version.cuda,
        "transformers": __import__("transformers").__version__,
        "gpu": torch.cuda.get_device_name(0),
        "cuda_allocated_after_load_gb": round(torch.cuda.memory_allocated() / 1024 ** 3, 3),
        "cuda_reserved_after_load_gb": round(torch.cuda.memory_reserved() / 1024 ** 3, 3),
        "official_config": J.DTE_CONFIG_OFFICIAL,
        "seed_scheme": f"torch.manual_seed({J.DTE_SEED_BASE}+global_index); cuda.manual_seed_all",
    }
    J.jwrite(J.CONFIG / "dte_model_load_info.json", meta)
    return DTG, tokenizer, model, image_processor, context_len, meta


def process_one(sample, M, DTG, tokenizer, model, image_processor, batch):
    torch = M["torch"]; Image = M["Image"]
    sid = sample["sample_id"]; gi = int(sample["global_index"]); order = int(sample["order"])
    path = Path(sample["path"])
    t0 = time.perf_counter(); start_iso = J.ts()
    image_sha = J.sha256_file(path)
    # ---- DTG official predict (plus raw scores for audit) ----
    dtg_t0 = time.perf_counter()
    dtg_label = int(DTG.predict(str(path)))
    image_rgb = Image.open(path).convert("RGB")
    with torch.no_grad():
        dtg_tensor = DTG.transform(image_rgb).unsqueeze(0).to(DTG.device)
        dtg_logits = DTG.model(dtg_tensor)
        dtg_probs = torch.softmax(dtg_logits.float(), dim=1)[0].detach().cpu().tolist()
        dtg_argmax = int(torch.argmax(dtg_logits, dim=1).item())
    dtg_elapsed = time.perf_counter() - dtg_t0
    if dtg_argmax != dtg_label:
        raise RuntimeError(f"DTG predict/score label mismatch {dtg_label} vs {dtg_argmax}")
    if dtg_label not in J.DTG_PREFIX:
        raise RuntimeError(f"DTG unexpected label {dtg_label}")
    qs = J.DTG_PREFIX[dtg_label] + J.DTE_PS_TEXT
    actual_question = qs
    # ---- official prompt assembly (model_vqa.py) ----
    if model.config.mm_use_im_start_end:
        qs_prompt = M["DEFAULT_IM_START_TOKEN"] + M["DEFAULT_IMAGE_TOKEN"] + M["DEFAULT_IM_END_TOKEN"] + "\n" + qs
    else:
        qs_prompt = M["DEFAULT_IMAGE_TOKEN"] + "\n" + qs
    conv = M["conv_templates"]["llava_v1"].copy()
    conv.append_message(conv.roles[0], qs_prompt)
    conv.append_message(conv.roles[1], None)
    prompt = conv.get_prompt()
    input_ids = M["tokenizer_image_token"](prompt, tokenizer, M["IMAGE_TOKEN_INDEX"], return_tensors="pt").unsqueeze(0).cuda()
    image = Image.open(path).convert("RGB")
    image_tensor = M["process_images"]([image], image_processor, model.config)[0]
    prompt_token_count = int(input_ids.shape[1])
    # ---- fixed reproducible sampling seed ----
    seed = int(J.DTE_SEED_BASE + gi)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    # ---- official generate call (verbatim parameters) ----
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    gen_t0 = time.perf_counter()
    with torch.inference_mode():
        output_ids = model.generate(
            input_ids,
            images=image_tensor.unsqueeze(0).half().cuda(),
            image_sizes=[image.size],
            do_sample=True if 0.2 > 0 else False,
            temperature=0.2,
            top_p=None,
            num_beams=1,
            max_new_tokens=1024,
            use_cache=True,
        )
    torch.cuda.synchronize()
    gen_elapsed = time.perf_counter() - gen_t0
    peak_alloc = torch.cuda.max_memory_allocated() / 1024 ** 3
    peak_reserved = torch.cuda.max_memory_reserved() / 1024 ** 3
    # decode exactly as official model_vqa.py
    raw_decoded = tokenizer.batch_decode(output_ids, skip_special_tokens=True)[0]
    raw_output = raw_decoded.strip()
    out_ids = output_ids[0].detach().cpu().tolist()
    generated_count = len(out_ids)
    eos_id = int(tokenizer.eos_token_id)
    eos_generated = bool(out_ids and int(out_ids[-1]) == eos_id)
    truncated = bool(generated_count >= 1024 and not eos_generated)
    parsed = J.parse_dte_output(raw_output, truncated=truncated, inference_failed=False)
    diag = J.text_diagnostics(raw_output, generated_tokens=generated_count, max_new_tokens=1024,
                              eos_generated=eos_generated)
    expl = J.explanation_proxy_metrics(raw_output, parsed)
    route = J.route_analysis(parsed, raw_output)
    elapsed = round(time.perf_counter() - t0, 4)
    rec = {
        "schema": "benchmark2000_j_dte_record_14203/1", "group": "J_fakeshield_dte",
        "sample_id": sid, "batch": batch, "order": order, "global_index": gi,
        "image_rel": sample["image_rel"], "image_path": str(path), "image_sha256": image_sha,
        "image_size_wh": [int(image.size[0]), int(image.size[1])],
        "dtg": {
            "label": dtg_label, "label_name": J.DTG_CLASS_NAMES[dtg_label],
            "prefix": J.DTG_PREFIX[dtg_label], "logits": [float(x) for x in dtg_logits[0].detach().cpu().tolist()],
            "probs": [float(x) for x in dtg_probs], "argmax": dtg_argmax,
            "official_predict_label": dtg_label, "elapsed_s": round(dtg_elapsed, 4),
            "model": "torchvision resnet50 DTG.pth official DomainTagGenerator.predict",
        },
        "actual_question": actual_question,
        "actual_question_sha256": J.sha256_text(actual_question),
        "official_ps_text": J.DTE_PS_TEXT,
        "prompt_after_template": prompt,
        "prompt_sha256": J.sha256_text(prompt),
        "prompt_token_count": prompt_token_count,
        "seed": seed, "seed_base": J.DTE_SEED_BASE,
        "model_input_audit": [{
            "role": "user", "image_rel": sample["image_rel"],
            "question": actual_question, "question_sha256": J.sha256_text(actual_question),
            "images_attached": 1, "system_prompt_sent": "official llava_v1 template system prompt (model_vqa.py)",
            "truth_or_dataset_sent": None,
        }],
        "generation_params": {"conv_mode": "llava_v1", "temperature": 0.2, "do_sample": True,
                              "top_p": None, "num_beams": 1, "max_new_tokens": 1024, "use_cache": True,
                              "model_dtype": "float16"},
        "output_ids_len": generated_count,
        "output_ids_token_count_definition": "len(output_ids[0]) from LLaVA generate(inputs_embeds); equals generated tokens",
        "generated_token_ids": out_ids,
        "eos_token_id": eos_id, "eos_generated": eos_generated,
        "truncated": truncated, "generated_token_count": generated_count,
        "raw_decoded_unstripped": raw_decoded, "raw_output": raw_output,
        "raw_output_sha256": J.sha256_text(raw_output),
        "parsed": parsed,
        "diagnostics": {k: v for k, v in diag.items() if k != "normalized_text"},
        "normalized_text": diag.get("normalized_text"),
        "explanation_proxy": expl,
        "route": route,
        "elapsed_s": elapsed, "dtg_elapsed_s": round(dtg_elapsed, 4),
        "generation_elapsed_s": round(gen_elapsed, 4),
        "peak_vram_alloc_gb": round(peak_alloc, 3),
        "peak_vram_reserved_gb": round(peak_reserved, 3),
        "inference_failed": False, "inference_error": None,
        "attempts": 1, "started_at": start_iso, "finished_at": J.ts(),
        "trace_path": str((J.det_batch_dir(batch) / "traces" / f"{sid}.json").relative_to(J.ROOT)),
    }
    return rec


def batch_done_ok(batch: int):
    d = J.det_batch_dir(batch)
    payload = J.jload(J.batch_manifest_path(batch), {}) or {}
    samples = payload.get("samples") or []
    if not (d / "batch_done.json").exists():
        return False
    rows = J.jload(d / "records.json", None) or []
    ids = [r.get("sample_id") for r in rows if isinstance(r, dict)]
    done = J.jload(d / "batch_done.json", {}) or {}
    return bool(done.get("done") and len(samples) == 20 and len(rows) == 20
                and len(set(ids)) == 20 and set(ids) == {s["sample_id"] for s in samples})


def load_existing_batch(batch: int):
    d = J.det_batch_dir(batch)
    rows = J.jload(d / "records.json", None)
    if not isinstance(rows, list):
        rows = J._read_jsonl(d / "records.jsonl")
    return {r["sample_id"]: r for r in rows if isinstance(r, dict) and r.get("sample_id")}


def run_batch(batch, M, DTG, tokenizer, model, image_processor, gpu_mon):
    payload = J.jload(J.batch_manifest_path(batch), {}) or {}
    samples = payload.get("samples") or []
    d = J.det_batch_dir(batch); d.mkdir(parents=True, exist_ok=True)
    (d / "traces").mkdir(exist_ok=True)
    if batch_done_ok(batch):
        return {"batch": batch, "n_records": 20, "n_new": 0, "n_reused": 20, "skipped": True,
                "wall_s": 0.0, "complete": True}
    existing = load_existing_batch(batch)
    pending = [s for s in samples if s["sample_id"] not in existing]
    if not pending:
        if len(existing) == 20 and set(existing) == {s["sample_id"] for s in samples}:
            J.jwrite(d / "batch_done.json", {"group": "J_fakeshield_dte", "batch": batch,
                     "n_records": 20, "n_requested": 20, "done": True, "finished_at": J.ts(),
                     "resumed_complete": True})
            return {"batch": batch, "n_records": 20, "n_new": 0, "n_reused": 20, "skipped": True,
                    "wall_s": 0.0, "complete": True}
    log(f"[J-DTE b{batch:03d}] start n=20 pending={len(pending)} reused={len(existing)}")
    wall_t0 = time.perf_counter(); batch_start_t = time.time()
    new_records = []; failures = [] ; consec_fail = 0
    for s in pending:
        sid = s["sample_id"]
        try:
            rec = process_one(s, M, DTG, tokenizer, model, image_processor, batch)
            consec_fail = 0
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {exc}"
            log(f"[J-DTE b{batch:03d}] SAMPLE_FAIL {sid}: {err}\n{traceback.format_exc()[:2000]}")
            if isinstance(exc, MemoryError) or "out of memory" in str(exc).lower() or "CUDA" in type(exc).__name__:
                raise
            consec_fail += 1
            failures.append({"sample_id": sid, "batch": batch, "error": err, "timestamp": J.ts(),
                             "traceback": traceback.format_exc()[:3000]})
            with (d / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            if consec_fail >= 3:
                raise RuntimeError(f"three consecutive DTE sample failures; last={err}")
            continue
        J.jwrite(d / "traces" / f"{sid}.json", rec)
        existing[sid] = rec; new_records.append(rec)
        with (d / "records.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        log(f"[J-DTE b{batch:03d}] {sid} dtg={rec['dtg']['label_name']}({rec['dtg']['probs']}) "
            f"label={rec['parsed']['unified_overall']}({rec['parsed']['dte_tamper_status']},{rec['parsed']['parse_rule']}) "
            f"route={rec['route']['route_action']} tok={rec['generated_token_count']} trunc={rec['truncated']} "
            f"t={rec['elapsed_s']}s peak={rec['peak_vram_reserved_gb']}GB text={rec['raw_output'][:120]!r}")
    recs = [existing[s["sample_id"]] for s in samples if s["sample_id"] in existing]
    J.jwrite(d / "records.json", recs)
    with (d / "records.jsonl").open("w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    J.jwrite(d / "failures.json", failures)
    wall = round(time.perf_counter() - wall_t0, 3)
    gs = gpu_mon.summary(batch_start_t)
    J.jwrite(d / "gpu_summary.json", gs)
    J.jwrite(d / "run_meta.json", {
        "schema": "benchmark2000_j_dte_run_meta_14203/1", "group": "J_fakeshield_dte", "batch": batch,
        "batch_wall_s": wall, "n_requested": 20, "n_records": len(recs),
        "n_new_inferred": len(new_records), "n_reused": len(recs) - len(new_records),
        "n_failed": len(failures), "gpu_summary": gs,
        "seed_base": J.DTE_SEED_BASE, "generation_params": J.DTE_CONFIG_OFFICIAL,
        "started_at": J.ts(), "finished_at": J.ts(),
    })
    complete = len(recs) == 20 and not failures and set(existing) == {s["sample_id"] for s in samples}
    if complete:
        J.jwrite(d / "batch_done.json", {"group": "J_fakeshield_dte", "batch": batch,
                 "n_records": 20, "n_requested": 20, "done": True,
                 "n_new_inferred": len(new_records), "n_reused": len(recs) - len(new_records),
                 "finished_at": J.ts()})
    return {"batch": batch, "n_records": len(recs), "n_new": len(new_records),
            "n_reused": len(recs) - len(new_records), "skipped": False,
            "wall_s": wall, "failures": len(failures), "complete": complete}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--batches", default="")
    ap.add_argument("--checkpoint-every", type=int, default=10)
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-commit", action="store_true")
    ap.add_argument("--keep-model-state", action="store_true", help="no-op; process exits after batches")
    args = ap.parse_args()
    J.ensure_dirs()
    batches = ([int(x) for x in args.batches.split(",") if x.strip()]
               if args.batches else list(range(args.batch_start, args.batch_end + 1)))
    state = J.jload(J.EXP / "state.json", {}) or {}
    state.update({"phase": "dte_detection", "status": "running",
                  "started_at": state.get("started_at") or J.ts(),
                  "current_batch": batches[0], "paused_reason": None, "updated_at": J.ts()})
    J.jwrite(J.EXP / "state.json", state)
    (J.EXP / "PAUSED_REASON.txt").unlink(missing_ok=True)
    prep = J.jload(J.CONFIG / "prepare_audit.json", {}) or {}
    if not prep.get("ok"):
        return pause("prepare_audit_not_ok", batches[0], "dte_detection")
    proto = J.jload(J.CONFIG / "protocol_j.json", {}) or {}
    if proto.get("official_question", {}).get("dte_ps_text") != J.DTE_PS_TEXT:
        return pause("dte_prompt_sha_drift", batches[0], "dte_detection")
    oom_baseline = _mem_events().get("oom_kill", 0)
    issues = check_env(8.0, oom_baseline)
    if issues:
        return pause("; ".join(issues), batches[0], "dte_detection")
    for rel, expected in J.FROZEN_HASHES.items():
        if J.sha256_file(J.DATA / rel) != expected:
            return pause(f"frozen_hash_drift_before_run:{rel}", batches[0], "dte_detection")
    pending = [b for b in batches if not batch_done_ok(b)]
    if not pending:
        log(f"explicit_skip: all requested DTE batches already complete batches={batches}")
        J.update_progress(phase="dte_detection", status="running", current_batch=batches[-1],
                          event="explicit_skip", extra={"skipped": True})
        return 0
    M = setup_official_imports()
    log(f"loading DTE-FDM + DTG in {os.getcwd()} (runtime312 official-compatible path)")
    DTG, tokenizer, model, image_processor, context_len, load_meta = load_models(M)
    log(f"DTE loaded: {load_meta['model_class']} dtype={load_meta['model_dtype_first_param']} "
        f"training={load_meta['model_training_mode']} vision_tower={load_meta['vision_tower_name']} "
        f"context_len={context_len} load={load_meta['load_seconds']}s reserved={load_meta['cuda_reserved_after_load_gb']}GB")
    gpu_mon = GpuMon()
    try:
        J.update_progress(phase="dte_detection", status="running", current_batch=batches[0],
                          event="dte_run_start", extra={"batches": batches, "model_load_s": load_meta["load_seconds"]})
        for batch in batches:
            issues = check_env(8.0, oom_baseline)
            if issues:
                return pause("; ".join(issues), batch, "dte_detection")
            J.update_progress(phase="dte_detection", status="running", current_batch=batch,
                              event="dte_batch_start", extra={"batch": batch})
            try:
                meta = run_batch(batch, M, DTG, tokenizer, model, image_processor, gpu_mon)
            except Exception as exc:  # noqa: BLE001
                log(f"[J-DTE b{batch:03d}] BATCH_EXCEPTION {type(exc).__name__}: {exc}\n{traceback.format_exc()[:3000]}")
                return pause(f"DTE batch{batch:03d} failed: {type(exc).__name__}: {str(exc)[:600]}", batch, "dte_detection")
            J.update_progress(phase="dte_detection", status="running", current_batch=batch,
                              event="dte_batch_done" if meta["complete"] else "dte_batch_incomplete",
                              extra=meta)
            log(f"J-DTE batch{batch:03d} " + json.dumps(meta, ensure_ascii=False))
            if not meta["complete"]:
                return pause(f"DTE batch{batch:03d} incomplete failures={meta.get('failures')}", batch, "dte_detection")
            if batch % args.checkpoint_every == 0:
                snap_dir = J.ANALYSIS / "progress_snapshots"; snap_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(J.EXP / "progress.json", snap_dir / f"J_detection_batch{batch:03d}.json")
                if not args.no_commit:
                    git_commit_push(f"chore(plan-14.203): J_fakeshield DTE checkpoint batch{batch:03d}",
                                    allow_push=not args.no_push)
    finally:
        gpu_mon.stop()
    done_batches = sum(1 for b in range(1, 101) if batch_done_ok(b))
    if done_batches == 100:
        log("all 100 J DTE batches complete")
        J.update_progress(phase="dte_detection", status="dte_complete", current_batch=100,
                          event="all_dte_batches_complete")
    else:
        J.update_progress(phase="dte_detection", status="requested_batches_complete",
                          current_batch=batches[-1], event="requested_dte_batches_complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
