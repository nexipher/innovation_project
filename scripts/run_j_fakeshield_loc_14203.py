#!/usr/bin/env python3
"""§14.203 J FakeShield MFLM localization runner (official no-box compatible).

Reuses verified runtime312 env with smoke/loc vendored transformers 4.28.0
(Transformers 4.37.2 not used here). Loads MFLM once per process, reads DTE
records, skips samples exactly when official substring "has not been tampered
with" appears in DTE raw output, otherwise drives MFLM with the current DTE
raw description and official explanatory question list (deterministic
per-sample seed) using the official no-box path: BF16, image_size=1024,
model_max_length=1536, max_tokens_new=512, num_beams=1, bboxes=None,
region_encoder never called. Saves original-size lossless 0/255 PNG masks and
full raw localization records; distinct statuses for skip/valid/empty/noSEG/
inference failure/postprocess failure; resume/dedup; progress; disk/GPU guard;
checkpoint commits/pushes."""
from __future__ import annotations
import os, sys
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("TORCH_FORCE_WEIGHTS_ONLY_LOAD", "1")
os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("PYTHONNOUSERSITE", "1")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import argparse, hashlib, importlib.util, json, random, shutil, subprocess, threading, time, traceback
from pathlib import Path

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


def log(msg: str):
    J.LOGS.mkdir(parents=True, exist_ok=True)
    line = f"[{J.ts()}] {msg}"
    print(line, flush=True)
    with (J.LOGS / "j_loc_runner.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def git_commit_push(message: str, allow_push=True):
    files = []
    for rel in J_LIGHT_PATHS:
        p = J.ROOT / rel
        if not p.exists(): continue
        if p.is_file():
            if p.stat().st_size <= 25 * 1024 * 1024 and not p.name.startswith("per_image_long"):
                files.append(rel)
        else:
            for q in p.rglob("*"):
                if not q.is_file(): continue
                r = str(q.relative_to(J.ROOT))
                if q.stat().st_size > 25 * 1024 * 1024 or q.name.startswith("per_image_long"): continue
                if any(part in ("batches", "logs", "review_j", "masks", "overlays") for part in q.parts):
                    if not any(r.startswith(f"sft_data/benchmark2000_j_fakeshield_14203/{d}") for d in
                               ("config", "manifests", "analysis", "stage_reports")):
                        continue
                if q.name.startswith("progress.lock") or q.name.endswith((".zip", ".npz", ".png", ".jpg")):
                    continue
                if q.name == "tokenizer.json" and "snapshots" in q.parts:
                    continue
                files.append(r)
    files = sorted(set(files))
    if not files: return True
    try:
        subprocess.check_call(["git", "add", "--"] + files, cwd=str(J.ROOT))
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(J.ROOT)).returncode == 0:
            log("git: nothing to commit"); return True
        if "Co-Authored-By:" not in message:
            message += "\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>"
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


def pause(reason: str, batch=None):
    log(f"PAUSE: {reason}")
    try:
        (J.EXP / "PAUSED_REASON.txt").write_text(f"[{J.ts()}] {reason}\n", encoding="utf-8")
    except Exception: pass
    try:
        st = J.jload(J.EXP / "state.json", {}) or {}
        st.update({"status": "paused", "paused_reason": reason, "current_batch": batch, "updated_at": J.ts()})
        J.jwrite(J.EXP / "state.json", st)
        J.update_progress(phase="mflm_localization", status="paused", current_batch=batch,
                          event="paused", extra={"reason": reason})
    except Exception: pass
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
        if free < min_disk_gb: issues.append(f"disk free {free:.2f}GB < {min_disk_gb}GiB")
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
            except Exception: pass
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


def load_loc_test_module():
    """Load smoke/loc/test.py with its vendored transformers (4.28.0) taking
    precedence over env transformers (4.37.2). cwd must be FakeShield-main."""
    os.chdir(str(J.FS_REPO))
    if str(J.FS_LOC) not in sys.path:
        sys.path.insert(0, str(J.FS_LOC))
    spec = importlib.util.spec_from_file_location("j_smoke_loc_test", str(J.FS_LOC / "test.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_mflm(loc_test):
    t0 = time.perf_counter()
    # exact CLI args equivalent to smoke/loc test.py invocation
    args = loc_test.parse_args([
        "--version", "./weight/fakeshield-v1-22b/MFLM",
        "--DTE-FDM-output", str(J.EXP / "localization/_placeholder_dte.jsonl"),
        "--MFLM-output", str(J.MASKS),
    ])
    args.local_rank = 0
    J.MASKS.mkdir(parents=True, exist_ok=True)
    tokenizer = loc_test.setup_tokenizer_and_special_tokens(args)
    model = loc_test.initialize_model(args, tokenizer)
    model = loc_test.prepare_model_for_inference(model, args)
    global_enc_processor = loc_test.CLIPImageProcessor.from_pretrained(model.config.vision_tower)
    transform = loc_test.ResizeLongestSide(args.image_size)
    model.eval()
    loc_test.args = args
    loc_test.tokenizer = tokenizer
    loc_test.model = model
    loc_test.global_enc_processor = global_enc_processor
    loc_test.transform = transform
    load_s = time.perf_counter() - t0
    import torch
    meta = {
        "loaded_at": J.ts(), "load_seconds": round(load_s, 3), "cwd": os.getcwd(),
        "model_arg": "./weight/fakeshield-v1-22b/MFLM", "model_path_resolved": str(J.FS_MFLM_MODEL),
        "compat_script": str(J.FS_LOC / "test.py"), "compat_script_sha256": J.sha256_file(J.FS_LOC / "test.py"),
        "model_class": model.__class__.__name__, "model_training_mode": bool(model.training),
        "model_dtype_first_param": str(next(model.parameters()).dtype),
        "model_device_first_param": str(next(model.parameters()).device),
        "vision_tower_config": model.config.vision_tower,
        "vision_tower_class": type(model.get_vision_tower()).__name__,
        "vision_tower_loaded": getattr(model.get_vision_tower(), "is_loaded", None),
        "region_encoder": str(getattr(model.get_model(), "region_encoder", "MISSING")),
        "tokenizer_class": tokenizer.__class__.__name__,
        "tokenizer_use_fast": getattr(tokenizer, "is_fast", None),
        "tokenizer_vocab_size": len(tokenizer),
        "tokenizer_model_max_length": getattr(tokenizer, "model_max_length", None),
        "args": {k: getattr(args, k) for k in ("precision", "image_size", "model_max_length", "conv_type",
                                              "use_mm_start_end", "vision_tower", "version")},
        "transformers_file": __import__("transformers").__file__,
        "transformers_version": __import__("transformers").__version__,
        "tokenizers_version": __import__("tokenizers").__version__,
        "torch": torch.__version__, "torch_cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0),
        "cuda_allocated_after_load_gb": round(torch.cuda.memory_allocated() / 1024 ** 3, 3),
        "cuda_reserved_after_load_gb": round(torch.cuda.memory_reserved() / 1024 ** 3, 3),
        "official_config": J.MFLM_CONFIG_OFFICIAL,
        "compat_no_box_note": "smoke/loc no-box copy: region_encoder=None, assert bboxes is None, bboxes=None passed; Gradio removed; tokenizer constraint <0.16 relaxed for tokenizers 0.15.2; PNG suffix; random.seed(0) at import replaced per-sample deterministic seed.",
    }
    J.jwrite(J.CONFIG / "mflm_model_load_info.json", meta)
    return loc_test, args, tokenizer, model, global_enc_processor, transform, meta


def inference_capture(loc_test, input_str, input_image_path):
    """Exact copy of smoke/loc/test.py inference() with two audit-only changes:
    (a) seg_mask initialized None so missing [SEG] returns raw text instead of
    UnboundLocalError; (b) returns raw text / SEG counts / prompt / sizes.
    Model calls, preprocessing, generation, decode and prepare_mask unchanged."""
    import cv2, torch
    args = loc_test.args; tokenizer = loc_test.tokenizer; model = loc_test.model
    global_enc_processor = loc_test.global_enc_processor; transform = loc_test.transform
    bbox_img = []
    input_image = input_image_path
    input_str = input_str.replace("&lt;", "<").replace("&gt;", ">")
    prompt = input_str
    prompt = f"The {loc_test.DEFAULT_IMAGE_TOKEN} provides an overview of the picture." + "\n" + prompt
    if args.use_mm_start_end:
        replace_token = (loc_test.DEFAULT_IM_START_TOKEN + loc_test.DEFAULT_IMAGE_TOKEN + loc_test.DEFAULT_IM_END_TOKEN)
        prompt = prompt.replace(loc_test.DEFAULT_IMAGE_TOKEN, replace_token)
    conv = loc_test.conversation_lib.conv_templates[args.conv_type].copy()
    conv.messages = []
    conv.append_message(conv.roles[0], prompt)
    conv.append_message(conv.roles[1], "")
    prompt = conv.get_prompt()
    image_np = cv2.imread(input_image)
    if image_np is None:
        raise RuntimeError(f"cv2.imread failed: {input_image}")
    image_np = cv2.cvtColor(image_np, cv2.COLOR_BGR2RGB)
    orig_h, orig_w = image_np.shape[:2]
    original_size_list = [image_np.shape[:2]]
    global_enc_image = global_enc_processor.preprocess(image_np, return_tensors="pt")["pixel_values"][0].unsqueeze(0).cuda()
    global_enc_image = global_enc_image.bfloat16()
    image = transform.apply_image(image_np)
    resize_list = [image.shape[:2]]
    grounding_enc_image = loc_test.grounding_enc_processor(
        torch.from_numpy(image).permute(2, 0, 1).contiguous()).unsqueeze(0).cuda()
    grounding_enc_image = grounding_enc_image.bfloat16()
    post_h, post_w = global_enc_image.shape[1:3]
    bboxes = None
    if len(bbox_img) > 0:
        bboxes = loc_test.region_enc_processor((orig_h, orig_w), (post_h, post_w), bbox_img)
    input_ids = loc_test.tokenizer_image_token(prompt, tokenizer, return_tensors="pt").unsqueeze(0).cuda()
    assert bboxes is None
    torch.cuda.synchronize()
    torch.cuda.reset_peak_memory_stats()
    t_eval = time.perf_counter()
    output_ids, pred_masks = model.evaluate(
        global_enc_image, grounding_enc_image, input_ids, resize_list, original_size_list,
        max_tokens_new=512, bboxes=bboxes)
    torch.cuda.synchronize()
    eval_s = time.perf_counter() - t_eval
    peak_alloc = torch.cuda.max_memory_allocated() / 1024 ** 3
    peak_reserved = torch.cuda.max_memory_reserved() / 1024 ** 3
    seq_len_full = int(output_ids.shape[-1])
    filtered = output_ids[0][output_ids[0] != loc_test.IMAGE_TOKEN_INDEX]
    text_output_raw = tokenizer.decode(filtered, skip_special_tokens=False)
    text_output = text_output_raw.replace("\n", "").replace("  ", " ")
    text_output = text_output.split("ASSISTANT: ")[-1]
    seg_count = int(text_output.count("[SEG]"))
    pred_masks_n = int(len(pred_masks)) if pred_masks is not None else 0
    seg_mask = None; mask_api_returned = False; prepare_error = None
    if "[SEG]" in text_output:
        try:
            save_img, seg_mask = loc_test.prepare_mask(pred_masks, text_output)
            mask_api_returned = seg_mask is not None
        except Exception as exc:  # noqa: BLE001
            prepare_error = f"{type(exc).__name__}: {exc}"
    return {
        "prompt": prompt, "prompt_sha256": J.sha256_text(prompt),
        "prompt_token_count": int(input_ids.shape[1]),
        "input_image_size_wh": [int(orig_w), int(orig_h)],
        "resize_list": [list(map(int, x)) for x in resize_list],
        "global_enc_shape": list(global_enc_image.shape),
        "grounding_enc_shape": list(grounding_enc_image.shape),
        "bboxes_passed": None, "region_encoder_used": False,
        "output_sequences_len_full": seq_len_full,
        "output_ids_filtered_len": int(filtered.shape[0]),
        "output_ids_filtered": [int(x) for x in filtered.detach().cpu().tolist()],
        "eos_generated": bool(filtered.numel() > 0 and int(filtered[-1].item()) == int(tokenizer.eos_token_id)),
        "generated_token_count": int(filtered.shape[0]),
        "text_output_raw_internal": text_output_raw,
        "raw_output": text_output,
        "seg_count": seg_count, "pred_masks_n": pred_masks_n,
        "mask_api_returned": mask_api_returned, "prepare_error": prepare_error,
        "seg_mask": seg_mask,
        "evaluate_s": round(eval_s, 4),
        "peak_vram_alloc_gb": round(peak_alloc, 3),
        "peak_vram_reserved_gb": round(peak_reserved, 3),
    }


def process_one_loc(loc_test, tokenizer, model, dte_rec, sample, batch):
    sid = sample["sample_id"]; gi = int(sample["global_index"]); order = int(sample["order"])
    path = Path(sample["path"])
    t0 = time.perf_counter(); start_iso = J.ts()
    dte_raw = dte_rec.get("raw_output")
    route = dte_rec.get("route") or J.route_analysis(dte_rec.get("parsed") or {}, dte_raw or "")
    base = {
        "schema": "benchmark2000_j_mflm_record_14203/1", "group": "J_fakeshield_mflm",
        "sample_id": sid, "batch": batch, "order": order, "global_index": gi,
        "image_rel": sample["image_rel"], "image_path": str(path),
        "image_sha256": J.sha256_file(path),
        "dte_raw_output": dte_raw, "dte_raw_output_sha256": J.sha256_text(dte_raw or ""),
        "dte_parsed": {"unified_overall": (dte_rec.get("parsed") or {}).get("unified_overall"),
                       "dte_tamper_status": (dte_rec.get("parsed") or {}).get("dte_tamper_status"),
                       "parse_rule": (dte_rec.get("parsed") or {}).get("parse_rule")},
        "official_skip_substring_present": bool(route.get("official_skip_substring_present")),
        "route": route, "started_at": start_iso,
        "no_truth_or_dataset_sent": True,
    }
    # Official skip path
    if route.get("official_skip_substring_present"):
        base.update({
            "status": "skipped_official_not_tampered", "elapsed_s": 0.0,
            "inference_run": False, "skip_reason": "official exact substring 'has not been tampered with' present in DTE raw output",
            "input_image_size_wh": [int(x) for x in dte_rec.get("image_size_wh") or []],
            "pred_mask_path": None, "pred_mask_exists": False, "pred_mask_size_wh": None,
            "pred_area_px": 0, "pred_area_ratio": 0.0, "pred_bbox_norm_1000": None,
            "seg_count": None, "question": None, "question_seed": None,
            "localization_input_description": None, "localization_full_input_text": None,
            "prompt": None, "raw_output": None, "generated_token_count": None,
            "error": None, "finished_at": J.ts(),
        })
        return base
    # deterministic official question choice
    q_seed = int(J.LOC_QUESTION_SEED_BASE + gi)
    random.seed(q_seed)
    question = random.choice(J.EXPLANATORY_QUESTION_LIST)
    loc_input = ("This photo has been tampered. The following is a description of the tampering area and the basis for judgment: \n"
                 + (dte_raw or "") + "\n" + " {}".format(question))
    base.update({
        "question_seed": q_seed, "question": question, "question_list": J.EXPLANATORY_QUESTION_LIST,
        "localization_input_description": dte_raw,
        "localization_full_input_text": loc_input,
    })
    try:
        res = inference_capture(loc_test, loc_input, str(path))
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {exc}"
        if "out of memory" in str(exc).lower():
            raise
        base.update({
            "status": "localization_inference_failed", "elapsed_s": round(time.perf_counter() - t0, 4),
            "inference_run": True, "error": err, "traceback": traceback.format_exc()[:4000],
            "pred_mask_path": None, "pred_mask_exists": False, "pred_mask_size_wh": None,
            "pred_area_px": 0, "pred_area_ratio": 0.0, "pred_bbox_norm_1000": None,
            "seg_count": None, "raw_output": None, "generated_token_count": None,
            "peak_vram_alloc_gb": None, "peak_vram_reserved_gb": None,
            "finished_at": J.ts(),
        })
        return base
    # postprocessing / save
    status = None; mask_path = None; mask_size = None; area_px = 0; area_ratio = 0.0; bbox_norm = None
    save_error = None
    seg_mask = res.pop("seg_mask", None)
    if res.get("prepare_error"):
        status = "postprocess_failed"; save_error = res.get("prepare_error")
    elif res["seg_count"] <= 0 or res["pred_masks_n"] <= 0 or seg_mask is None:
        status = "no_seg_no_valid_seg"
    else:
        try:
            import numpy as np
            from PIL import Image
            mask_path = J.MASKS / f"{sid}.png"
            seg_mask.save(mask_path, format="PNG")
            with Image.open(mask_path) as im:
                mask_size = list(im.size)
                arr = np.asarray(im.convert("L"))
                boolm = arr > 0
                area_px = int(boolm.sum())
                orig_w, orig_h = res["input_image_size_wh"]
                area_ratio = float(area_px) / float(orig_w * orig_h)
                if mask_size != [orig_w, orig_h]:
                    status = "postprocess_failed"; save_error = f"mask_size {mask_size} != original {[orig_w, orig_h]}"
                elif area_px == 0:
                    status = "empty_mask"
                else:
                    ys, xs = np.where(boolm)
                    pbox = [int(ys.min()), int(xs.min()), int(ys.max()) + 1, int(xs.max()) + 1]
                    bbox_norm = [int(round(pbox[0] / orig_h * 1000)), int(round(pbox[1] / orig_w * 1000)),
                                 int(round(pbox[2] / orig_h * 1000)), int(round(pbox[3] / orig_w * 1000))]
                    status = "valid_nonempty_mask"
        except Exception as exc:  # noqa: BLE001
            status = "postprocess_failed"; save_error = f"{type(exc).__name__}: {exc}"
    elapsed = round(time.perf_counter() - t0, 4)
    base.update({
        "status": status, "elapsed_s": elapsed, "inference_run": True,
        "error": save_error, "bitmap_save_error": save_error if status == "postprocess_failed" else None,
        "input_image_size_wh": res["input_image_size_wh"], "resize_list": res["resize_list"],
        "global_enc_shape": res["global_enc_shape"], "grounding_enc_shape": res["grounding_enc_shape"],
        "bboxes_passed": None, "region_encoder_used": False,
        "official_question": res["prompt"],  # prompt after template (contains official question; same field as prompt)
        "prompt": res["prompt"], "prompt_sha256": res["prompt_sha256"], "prompt_token_count": res["prompt_token_count"],
        "output_sequences_len_full": res["output_sequences_len_full"],
        "output_ids_filtered_len": res["output_ids_filtered_len"],
        "output_ids_filtered": res["output_ids_filtered"],
        "generated_token_count": res["generated_token_count"],
        "eos_generated": res["eos_generated"],
        "truncated": bool(res["generated_token_count"] >= 512 and not res["eos_generated"]),
        "text_output_raw_internal": res["text_output_raw_internal"],
        "raw_output": res["raw_output"], "seg_count": res["seg_count"], "pred_masks_n": res["pred_masks_n"],
        "mask_api_returned": res["mask_api_returned"],
        "pred_mask_path": str(mask_path.relative_to(J.ROOT)) if mask_path else None,
        "pred_mask_exists": bool(mask_path and Path(mask_path).exists()),
        "pred_mask_size_wh": mask_size,
        "pred_area_px": int(area_px), "pred_area_ratio": float(area_ratio),
        "pred_bbox_norm_1000": bbox_norm,
        "evaluate_s": res["evaluate_s"],
        "peak_vram_alloc_gb": res["peak_vram_alloc_gb"],
        "peak_vram_reserved_gb": res["peak_vram_reserved_gb"],
        "trace_path": str((J.loc_batch_dir(batch) / "traces" / f"{sid}.json").relative_to(J.ROOT)),
        "finished_at": J.ts(),
    })
    if status == "postprocess_failed" and mask_path and mask_path.exists():
        # quarantined mask path recorded but not used as valid prediction
        base["pred_mask_exists"] = False
    return base


def loc_batch_done_ok(batch: int):
    d = J.loc_batch_dir(batch)
    payload = J.jload(J.batch_manifest_path(batch), {}) or {}
    samples = payload.get("samples") or []
    if not (d / "batch_done.json").exists():
        return False
    rows = J.jload(d / "records.json", None) or []
    ids = [r.get("sample_id") for r in rows if isinstance(r, dict)]
    done = J.jload(d / "batch_done.json", {}) or {}
    return bool(done.get("done") and len(samples) == 20 and len(rows) == 20
                and len(set(ids)) == 20 and set(ids) == {s["sample_id"] for s in samples})


def load_existing_loc(batch: int):
    d = J.loc_batch_dir(batch)
    rows = J.jload(d / "records.json", None)
    if not isinstance(rows, list):
        rows = J._read_jsonl(d / "records.jsonl")
    return {r["sample_id"]: r for r in rows if isinstance(r, dict) and r.get("sample_id")}


def run_batch_loc(batch, loc_test, tokenizer, model, det_by_sid):
    payload = J.jload(J.batch_manifest_path(batch), {}) or {}
    samples = payload.get("samples") or []
    d = J.loc_batch_dir(batch); d.mkdir(parents=True, exist_ok=True); (d / "traces").mkdir(exist_ok=True)
    if loc_batch_done_ok(batch):
        return {"batch": batch, "n_records": 20, "n_new": 0, "n_reused": 20, "skipped": True,
                "wall_s": 0.0, "complete": True}
    existing = load_existing_loc(batch)
    # ensure skip records always materialized; pending = needed & not existing
    missing_det = [s["sample_id"] for s in samples if s["sample_id"] not in det_by_sid]
    if missing_det:
        raise RuntimeError(f"detection records missing for batch{batch}: {missing_det[:5]}")
    pending = []
    for s in samples:
        sid = s["sample_id"]
        if sid in existing:
            continue
        dte_rec = det_by_sid[sid]
        route = dte_rec.get("route") or {}
        if route.get("official_skip_substring_present"):
            rec = {
                "schema": "benchmark2000_j_mflm_record_14203/1", "group": "J_fakeshield_mflm",
                "sample_id": sid, "batch": batch, "order": int(s["order"]), "global_index": int(s["global_index"]),
                "image_rel": s["image_rel"], "image_path": s["path"], "image_sha256": J.sha256_file(Path(s["path"])),
                "dte_raw_output": dte_rec.get("raw_output"),
                "dte_raw_output_sha256": J.sha256_text(dte_rec.get("raw_output") or ""),
                "dte_parsed": {"unified_overall": (dte_rec.get("parsed") or {}).get("unified_overall"),
                               "dte_tamper_status": (dte_rec.get("parsed") or {}).get("dte_tamper_status"),
                               "parse_rule": (dte_rec.get("parsed") or {}).get("parse_rule")},
                "official_skip_substring_present": True, "route": route,
                "no_truth_or_dataset_sent": True,
                "status": "skipped_official_not_tampered", "elapsed_s": 0.0, "inference_run": False,
                "skip_reason": "official exact substring 'has not been tampered with' present in DTE raw output",
                "input_image_size_wh": [int(x) for x in dte_rec.get("image_size_wh") or []],
                "pred_mask_path": None, "pred_mask_exists": False, "pred_mask_size_wh": None,
                "pred_area_px": 0, "pred_area_ratio": 0.0, "pred_bbox_norm_1000": None,
                "seg_count": None, "question": None, "question_seed": None,
                "localization_input_description": None, "localization_full_input_text": None,
                "prompt": None, "raw_output": None, "generated_token_count": None,
                "error": None, "attempts": 1, "started_at": J.ts(), "finished_at": J.ts(),
                "trace_path": str((d / "traces" / f"{sid}.json").relative_to(J.ROOT)),
            }
            J.jwrite(d / "traces" / f"{sid}.json", rec)
            existing[sid] = rec
            with (d / "records.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        else:
            pending.append(s)
    log(f"[J-LOC b{batch:03d}] start need_localization={len(pending)} existing_skip_or_done={len(existing)}")
    if pending:
        # model is loaded once by caller; if caller passed None (all skipped) no load needed
        pass
    elif model is None:
        # all records skip/complete; finalize batch
        pass
    t0 = time.perf_counter(); batch_start_t = time.time()
    new_records = []; failures = []; consec_fail = 0
    for s in pending:
        sid = s["sample_id"]
        try:
            rec = process_one_loc(loc_test, tokenizer, model, det_by_sid[sid], s, batch)
            consec_fail = 0
        except Exception as exc:  # noqa: BLE001
            err = f"{type(exc).__name__}: {exc}"
            log(f"[J-LOC b{batch:03d}] SAMPLE_FAIL {sid}: {err}\n{traceback.format_exc()[:2000]}")
            if "out of memory" in str(exc).lower():
                raise
            consec_fail += 1
            failures.append({"sample_id": sid, "batch": batch, "error": err, "timestamp": J.ts(),
                             "traceback": traceback.format_exc()[:3000]})
            with (d / "failures.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
            if consec_fail >= 3:
                raise RuntimeError(f"three consecutive MFLM sample failures; last={err}")
            continue
        J.jwrite(d / "traces" / f"{sid}.json", rec)
        existing[sid] = rec; new_records.append(rec)
        with (d / "records.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        log(f"[J-LOC b{batch:03d}] {sid} status={rec['status']} seg={rec.get('seg_count')} masks={rec.get('pred_masks_n')} "
            f"area={rec.get('pred_area_ratio')} t={rec.get('elapsed_s')}s peak={rec.get('peak_vram_reserved_gb')}GB "
            f"raw={str(rec.get('raw_output'))[:100]!r}")
    recs = [existing[s["sample_id"]] for s in samples if s["sample_id"] in existing]
    J.jwrite(d / "records.json", recs)
    with (d / "records.jsonl").open("w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    J.jwrite(d / "failures.json", failures)
    wall = round(time.perf_counter() - t0, 3)
    gs = gpu_mon.summary(batch_start_t) if "gpu_mon" in globals() else {}
    J.jwrite(d / "gpu_summary.json", gs)
    J.jwrite(d / "run_meta.json", {
        "schema": "benchmark2000_j_loc_run_meta_14203/1", "group": "J_fakeshield_mflm", "batch": batch,
        "batch_wall_s": wall, "n_requested": 20, "n_records": len(recs),
        "n_new_inferred": len(new_records), "n_reused": len(recs) - len(new_records),
        "n_failed": len(failures), "gpu_summary": gs,
        "question_seed_base": J.LOC_QUESTION_SEED_BASE, "mflm_config": J.MFLM_CONFIG_OFFICIAL,
        "started_at": J.ts(), "finished_at": J.ts(),
    })
    complete = len(recs) == 20 and not failures and set(existing) == {s["sample_id"] for s in samples}
    if complete:
        J.jwrite(d / "batch_done.json", {"group": "J_fakeshield_mflm", "batch": batch,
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
    ap.add_argument("--load-model-if-all-skipped", action="store_true")
    args = ap.parse_args()
    J.ensure_dirs()
    batches = ([int(x) for x in args.batches.split(",") if x.strip()]
               if args.batches else list(range(args.batch_start, args.batch_end + 1)))
    state = J.jload(J.EXP / "state.json", {}) or {}
    state.update({"phase": "mflm_localization", "status": "running",
                  "started_at": state.get("started_at") or J.ts(),
                  "current_batch": batches[0], "paused_reason": None, "updated_at": J.ts()})
    J.jwrite(J.EXP / "state.json", state)
    (J.EXP / "PAUSED_REASON.txt").unlink(missing_ok=True)
    prep = J.jload(J.CONFIG / "prepare_audit.json", {}) or {}
    if not prep.get("ok"):
        return pause("prepare_audit_not_ok", batches[0])
    proto = J.jload(J.CONFIG / "protocol_j.json", {}) or {}
    if proto.get("mflm", {}).get("skip_rule") is None:
        return pause("mflm_protocol_missing", batches[0])
    oom_baseline = _mem_events().get("oom_kill", 0)
    issues = check_env(8.0, oom_baseline)
    if issues:
        return pause("; ".join(issues), batches[0])
    for rel, expected in J.FROZEN_HASHES.items():
        if J.sha256_file(J.DATA / rel) != expected:
            return pause(f"frozen_hash_drift_before_run:{rel}", batches[0])
    det_by_sid, _ = J.load_records("detection")
    # Determine batches with work (skip-only batches can be completed without model load)
    pending_batches = [b for b in batches if not loc_batch_done_ok(b)]
    if not pending_batches:
        log(f"explicit_skip: all requested LOC batches already complete batches={batches}")
        J.update_progress(phase="mflm_localization", status="running", current_batch=batches[-1],
                          event="explicit_skip", extra={"skipped": True})
        return 0
    # check any needed inference among pending batches
    need_model = False
    for b in pending_batches:
        payload = J.jload(J.batch_manifest_path(b), {}) or {}
        for s in payload.get("samples") or []:
            drec = det_by_sid.get(s["sample_id"])
            if not drec:
                return pause(f"detection_missing_batch{b}_sample{s['sample_id']}", b)
            route = drec.get("route") or {}
            if not route.get("official_skip_substring_present"):
                need_model = True; break
        if need_model: break
    loc_test = None
    if need_model:
        log(f"loading MFLM in {J.FS_REPO} (smoke/loc vendored transformers 4.28.0 no-box path)")
        loc_test = load_loc_test_module()
        loc_test, loc_args, tokenizer, model, global_enc_processor, transform, load_meta = load_mflm(loc_test)
        log(f"MFLM loaded: {load_meta['model_class']} dtype={load_meta['model_dtype_first_param']} "
            f"training={load_meta['model_training_mode']} transformers={load_meta['transformers_version']} "
            f"region_encoder={load_meta['region_encoder']} load={load_meta['load_seconds']}s "
            f"reserved={load_meta['cuda_reserved_after_load_gb']}GB")
    else:
        log("all pending batches are official-skip only; model not loaded")
    global gpu_mon
    gpu_mon = GpuMon()
    try:
        J.update_progress(phase="mflm_localization", status="running", current_batch=pending_batches[0],
                          event="loc_run_start", extra={"batches": pending_batches})
        for batch in pending_batches:
            issues = check_env(8.0, oom_baseline)
            if issues:
                return pause("; ".join(issues), batch)
            J.update_progress(phase="mflm_localization", status="running", current_batch=batch,
                              event="loc_batch_start", extra={"batch": batch})
            try:
                meta = run_batch_loc(batch, loc_test, locals().get("tokenizer"), locals().get("model"), det_by_sid)
            except Exception as exc:  # noqa: BLE001
                log(f"[J-LOC b{batch:03d}] BATCH_EXCEPTION {type(exc).__name__}: {exc}\n{traceback.format_exc()[:3000]}")
                return pause(f"LOC batch{batch:03d} failed: {type(exc).__name__}: {str(exc)[:600]}", batch)
            J.update_progress(phase="mflm_localization", status="running", current_batch=batch,
                              event="loc_batch_done" if meta["complete"] else "loc_batch_incomplete",
                              extra=meta)
            log(f"J-LOC batch{batch:03d} " + json.dumps(meta, ensure_ascii=False))
            if not meta["complete"]:
                return pause(f"LOC batch{batch:03d} incomplete failures={meta.get('failures')}", batch)
            if batch % args.checkpoint_every == 0:
                snap_dir = J.ANALYSIS / "progress_snapshots"; snap_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(J.EXP / "progress.json", snap_dir / f"J_localization_batch{batch:03d}.json")
                if not args.no_commit:
                    git_commit_push(f"chore(plan-14.203): J_fakeshield LOC checkpoint batch{batch:03d}",
                                    allow_push=not args.no_push)
    finally:
        gpu_mon.stop()
    done_batches = sum(1 for b in range(1, 101) if loc_batch_done_ok(b))
    if done_batches == 100:
        log("all 100 J LOC batches complete")
        J.update_progress(phase="mflm_localization", status="loc_complete", current_batch=100,
                          event="all_loc_batches_complete")
    else:
        J.update_progress(phase="mflm_localization", status="requested_batches_complete",
                          current_batch=batches[-1], event="requested_loc_batches_complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
