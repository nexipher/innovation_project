#!/usr/bin/env python3
"""§14.203 J FakeShield batch001 (20 images) KIR engineering validation.
Checks official environment/weights/compat, frozen input/anonymity, DTE-FDM+DTG
outputs/parser, MFLM current-description routing, mask generation/size/alignment,
status separation (skip/valid/empty/noSEG/failure), offline truth metrics,
resume skip, and performance/VRAM. Accuracy is NOT a pass criterion."""
from __future__ import annotations
import collections, hashlib, json, os, random, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J
import eval_metrics_confusion_14199_8 as M


def main():
    errors = []; warnings = []
    prep = J.jload(J.CONFIG / "prepare_audit.json", {}) or {}
    proto = J.jload(J.CONFIG / "protocol_j.json", {}) or {}
    env = J.jload(J.CONFIG / "environment_j.json", {}) or {}
    wv = J.jload(J.CONFIG / "model_weight_verification.json", {}) or {}
    compat = J.jload(J.CONFIG / "compat_summary.json", {}) or {}
    dte_meta = J.jload(J.CONFIG / "dte_model_load_info.json", {}) or {}
    loc_meta = J.jload(J.CONFIG / "mflm_model_load_info.json", {}) or {}
    if not prep.get("ok"): errors.append("prepare_audit_not_ok")
    if not wv.get("all_ok") or wv.get("total_files_n") != 26: errors.append("weights_verify_not_ok")
    if J.jload(J.CONFIG / "official_repo_verification.json", {}).get("different"): errors.append("official_repo_diff")
    if not (compat.get("checks") or {}).get("region_encoder_set_none"): errors.append("compat_region_encoder_check_failed")
    if proto.get("official_question", {}).get("dte_ps_text") != J.DTE_PS_TEXT: errors.append("protocol_ps_text_mismatch")
    if dte_meta.get("model_dtype_first_param") != "torch.float16": errors.append("dte_dtype_not_fp16")
    if loc_meta.get("model_dtype_first_param") != "torch.bfloat16": errors.append("mflm_dtype_not_bf16")
    truth = J.load_truth_dict()
    manifest = J.jload(J.batch_manifest_path(1), {}) or {}
    samples = manifest.get("samples") or []
    batch_ids = [s["sample_id"] for s in samples]
    sample_by = {s["sample_id"]: s for s in samples}
    det = J.jload(J.det_batch_dir(1) / "records.json", None) or []
    loc = J.jload(J.loc_batch_dir(1) / "records.json", None) or []
    det_by = {r["sample_id"]: r for r in det if isinstance(r, dict) and r.get("sample_id")}
    loc_by = {r["sample_id"]: r for r in loc if isinstance(r, dict) and r.get("sample_id")}
    if len(det) != 20 or len(det_by) != 20 or set(det_by) != set(batch_ids):
        errors.append(f"dte_records_count_or_ids={len(det)}/{len(det_by)}")
    if len(loc) != 20 or len(loc_by) != 20 or set(loc_by) != set(batch_ids):
        errors.append(f"loc_records_count_or_ids={len(loc)}/{len(loc_by)}")
    checks = {"per_sample": []}
    for idx, sid in enumerate(batch_ids):
        t = truth.get(sid) or {}; s = sample_by[sid]
        dr = det_by.get(sid); lr = loc_by.get(sid)
        e = []
        if not dr:
            errors.append(f"missing_dte:{sid}"); continue
        # trace match
        tp = J.ROOT / dr.get("trace_path", "")
        if not tp.exists(): e.append("dte_trace_missing")
        else:
            tr = J.jload(tp, {}) or {}
            if tr.get("sample_id") != sid or tr.get("raw_output") != dr.get("raw_output") or tr.get("seed") != dr.get("seed"):
                e.append("dte_trace_mismatch")
        # image identity/order/anonymity
        if dr.get("image_sha256") != t.get("final_image_sha256"): e.append("image_sha_mismatch_truth")
        if Path(s["path"]).exists() and J.sha256_file(Path(s["path"])) != dr.get("image_sha256"): e.append("image_file_changed")
        if int(dr.get("order")) != int(s["order"]) or int(dr.get("batch")) != 1 or int(dr.get("global_index")) != int(s["global_index"]):
            e.append("dte_order_or_batch_mismatch")
        if int(dr.get("seed")) != J.DTE_SEED_BASE + int(s["global_index"]): e.append("dte_seed_mismatch")
        # DTG
        dtg = dr.get("dtg") or {}
        if dtg.get("label") not in (0, 1, 2) or dtg.get("label") != dtg.get("argmax"): e.append("dtg_label_bad")
        if dtg.get("prefix") != J.DTG_PREFIX.get(dtg.get("label")): e.append("dtg_prefix_bad")
        probs = dtg.get("probs") or []
        if len(probs) != 3 or any(p < -1e-6 or p > 1 + 1e-6 for p in probs) or abs(sum(probs) - 1.0) > 1e-3:
            e.append("dtg_probs_bad")
        # question/prompt/anonymity
        aq = dr.get("actual_question") or ""
        if aq != (J.DTG_PREFIX[dtg.get("label")] + J.DTE_PS_TEXT):
            e.append("actual_question_not_official_combo")
        prompt = dr.get("prompt_after_template") or ""
        if J.DTE_PS_TEXT not in prompt or "<image>" not in prompt: e.append("prompt_missing_official_question_or_image_token")
        if dr.get("prompt_sha256") != J.sha256_text(prompt): e.append("prompt_sha_mismatch")
        if int(dr.get("prompt_token_count", 0)) <= 0: e.append("prompt_tokens_zero")
        low = (aq + "\n" + prompt).lower()
        if str(t.get("dataset") or "").lower() and str(t.get("dataset") or "").lower() in low:
            e.append("dataset_leak_in_prompt")
        for bad in ("truth_overall", "truth_local", "ground_truth", "dataset=", "mask_rel"):
            if bad in low: e.append(f"leak_token:{bad}")
        mia = dr.get("model_input_audit") or []
        if len(mia) != 1 or mia[0].get("question") != aq or mia[0].get("images_attached") != 1:
            e.append("model_input_audit_bad")
        gp = dr.get("generation_params") or {}
        if gp.get("conv_mode") != "llava_v1" or gp.get("temperature") != 0.2 or gp.get("do_sample") is not True \
                or gp.get("top_p") is not None or gp.get("num_beams") != 1 or gp.get("max_new_tokens") != 1024 \
                or gp.get("use_cache") is not True:
            e.append("generation_params_mismatch")
        # token/decode/parser consistency
        ids = dr.get("generated_token_ids") or []
        if int(dr.get("generated_token_count", -1)) != len(ids) or int(dr.get("output_ids_len", -1)) != len(ids):
            e.append("dte_token_count_mismatch")
        if dr.get("raw_output") != (dr.get("raw_decoded_unstripped") or "").strip():
            e.append("dte_raw_decode_strip_mismatch")
        if bool(dr.get("eos_generated")) != bool(ids and int(ids[-1]) == int(dr.get("eos_token_id", 2))):
            e.append("dte_eos_flag_mismatch")
        if bool(dr.get("truncated")) != (len(ids) >= 1024 and not dr.get("eos_generated")):
            e.append("dte_trunc_flag_mismatch")
        reparsed = J.parse_dte_output(dr.get("raw_output") or "", truncated=bool(dr.get("truncated")),
                                      inference_failed=bool(dr.get("inference_failed")))
        for k in ("unified_overall", "dte_tamper_status", "dte_local_text", "parse_status", "parse_rule",
                  "contradiction_flag", "positive_match_n", "negative_match_n"):
            if reparsed.get(k) != (dr.get("parsed") or {}).get(k):
                e.append(f"dte_parse_mismatch:{k}"); break
        reexpl = J.explanation_proxy_metrics(dr.get("raw_output") or "", dr.get("parsed") or {})
        for k in ("valid_explanation_rule", "label_only_rule", "object_mention_proxy",
                  "spatial_location_proxy", "specific_evidence_proxy", "detection_explanation_contradiction"):
            if reexpl.get(k) != (dr.get("explanation_proxy") or {}).get(k):
                e.append(f"dte_expl_proxy_mismatch:{k}"); break
        reroute = J.route_analysis(dr.get("parsed") or {}, dr.get("raw_output") or "")
        if reroute != (dr.get("route") or {}): e.append("dte_route_mismatch")
        if dr.get("inference_failed") is not False: e.append("dte_unexpected_inference_failure")
        if not isinstance(dr.get("elapsed_s"), (int, float)) or dr.get("elapsed_s") <= 0:
            e.append("dte_elapsed_bad")
        # ---- localization ----
        if not lr:
            errors.append(f"missing_loc:{sid}"); continue
        tp2 = J.ROOT / lr.get("trace_path", "")
        if not tp2.exists(): e.append("loc_trace_missing")
        else:
            tr2 = J.jload(tp2, {}) or {}
            if tr2.get("sample_id") != sid or tr2.get("status") != lr.get("status") or tr2.get("raw_output") != lr.get("raw_output"):
                e.append("loc_trace_mismatch")
        if lr.get("image_sha256") != dr.get("image_sha256"): e.append("loc_image_sha_mismatch")
        if lr.get("dte_raw_output") != dr.get("raw_output"): e.append("loc_not_using_current_dte_raw_output")
        if lr.get("dte_raw_output_sha256") != J.sha256_text(dr.get("raw_output") or ""): e.append("loc_dte_raw_sha_mismatch")
        if lr.get("route") != dr.get("route"): e.append("loc_route_mismatch")
        if lr.get("official_skip_substring_present") != (dr.get("route") or {}).get("official_skip_substring_present"):
            e.append("loc_skip_flag_mismatch")
        if dr.get("route", {}).get("official_skip_substring_present"):
            if lr.get("status") != "skipped_official_not_tampered" or lr.get("inference_run") is not False:
                e.append("official_skip_not_recorded_as_skip")
            if lr.get("pred_mask_path") is not None or lr.get("raw_output") is not None:
                e.append("skip_has_mask_or_raw")
        else:
            if lr.get("inference_run") is not True: e.append("entered_loc_not_run")
            q = lr.get("question")
            if q not in J.EXPLANATORY_QUESTION_LIST: e.append("loc_question_not_official_list")
            qseed = int(lr.get("question_seed", -1))
            if qseed != J.LOC_QUESTION_SEED_BASE + int(s["global_index"]): e.append("loc_question_seed_mismatch")
            rng = random.Random(qseed)
            if rng.choice(J.EXPLANATORY_QUESTION_LIST) != q: e.append("loc_question_not_reproducible_from_seed")
            if lr.get("localization_input_description") != dr.get("raw_output"): e.append("loc_input_description_mismatch")
            expected_full = ("This photo has been tampered. The following is a description of the tampering area and the basis for judgment: \n"
                             + (dr.get("raw_output") or "") + "\n" + " {}".format(q))
            if lr.get("localization_full_input_text") != expected_full: e.append("loc_full_input_text_mismatch")
            prompt2 = lr.get("prompt") or ""
            if q not in prompt2: e.append("loc_prompt_missing_question")
            if dr.get("raw_output") and dr.get("raw_output") not in prompt2: e.append("loc_prompt_missing_dte_description")
            if lr.get("prompt_sha256") != J.sha256_text(prompt2): e.append("loc_prompt_sha_mismatch")
            if lr.get("input_image_size_wh") != dr.get("image_size_wh"): e.append("loc_image_size_mismatch")
            if lr.get("bboxes_passed") is not None or lr.get("region_encoder_used") is not False:
                e.append("loc_external_bbox_or_region_encoder")
            raw = lr.get("raw_output") or ""
            if int(lr.get("seg_count", -1)) != raw.count("[SEG]") and lr.get("raw_output") is not None:
                e.append("loc_seg_count_mismatch")
            status = lr.get("status")
            if status in ("valid_nonempty_mask", "empty_mask"):
                mp = J.ROOT / (lr.get("pred_mask_path") or "")
                if not mp.exists(): e.append("valid_mask_file_missing")
                else:
                    with Image.open(mp) as im:
                        size = [int(im.size[0]), int(im.size[1])]
                        mode = im.mode
                        arr = np.asarray(im)
                    if size != lr.get("input_image_size_wh"): e.append("mask_size_not_original")
                    if mode != "L": e.append("mask_not_L_mode")
                    vals = set(np.unique(arr).tolist())
                    if not vals <= {0, 255}: e.append(f"mask_not_binary_0_255:{sorted(vals)[:5]}")
                    pm = arr > 0
                    if int(pm.sum()) != int(lr.get("pred_area_px", -1)): e.append("mask_area_px_mismatch")
                    now = int(lr.get("output_ids_filtered_len") or 0)
                    if status == "valid_nonempty_mask" and not pm.any(): e.append("valid_but_empty_mask")
                    if status == "empty_mask" and pm.any(): e.append("empty_but_nonzero_mask")
                    if pm.any():
                        ys, xs = np.where(pm)
                        oh, ow = lr["input_image_size_wh"][1], lr["input_image_size_wh"][0]
                        bb = [int(round(ys.min() / oh * 1000)), int(round(xs.min() / ow * 1000)),
                              int(round((ys.max() + 1) / oh * 1000)), int(round((xs.max() + 1) / ow * 1000))]
                        if bb != lr.get("pred_bbox_norm_1000"): e.append("mask_bbox_norm_mismatch")
            elif status == "no_seg_no_valid_seg":
                if "[SEG]" in raw and int(lr.get("pred_masks_n") or 0) > 0 and lr.get("mask_api_returned"):
                    e.append("no_seg_status_inconsistent")
            elif status in ("localization_inference_failed", "postprocess_failed"):
                if not lr.get("error"): e.append("failure_status_without_error")
            else:
                e.append(f"unknown_loc_status:{status}")
        checks["per_sample"].append({"sample_id": sid, "errors": e})
        for x in e:
            errors.append(f"{sid}:{x}")
    # summarize statuses + metrics (diagnostics only)
    det_recs = [det_by[s] for s in batch_ids if s in det_by]
    loc_recs = [loc_by[s] for s in batch_ids if s in loc_by]
    det_rows = []
    for r in det_recs:
        t = truth[r["sample_id"]]
        fo = (r.get("parsed") or {}).get("unified_overall")
        det_rows.append({"truth_overall": t["truth_overall"], "formal_overall": "SYSTEM_FAILURE" if fo == J.UNPARSEABLE else fo})
    overall_metric = M.overall_class_metrics(det_rows, "formal_overall", "truth_overall")
    loc_status_counts = collections.Counter(r.get("status") for r in loc_recs)
    # text-based local metrics (batch1 diagnostic)
    tl_rows = [{"truth_local": truth[r["sample_id"]]["truth_local"],
                "formal_local": (r.get("parsed") or {}).get("dte_local_text")} for r in det_recs]
    local_text_metric = M.local_detection_metrics(tl_rows, "formal_local", "truth_local")
    mask_rows = []
    for r in loc_recs:
        sid = r["sample_id"]; t = truth[sid]
        st = r.get("status")
        if st == "valid_nonempty_mask": pred = "Tampered"
        elif st == "skipped_official_not_tampered": pred = "Not tampered"
        else: pred = "SYSTEM_FAILURE"
        mask_rows.append({"truth_local": t["truth_local"], "formal_local": pred})
    local_mask_metric = M.local_detection_metrics(mask_rows, "formal_local", "truth_local")
    dte_wall = (J.jload(J.det_batch_dir(1) / "run_meta.json", {}) or {}).get("batch_wall_s")
    loc_wall = (J.jload(J.loc_batch_dir(1) / "run_meta.json", {}) or {}).get("batch_wall_s")
    dte_gpu = (J.jload(J.det_batch_dir(1) / "gpu_summary.json", {}) or {})
    loc_gpu = (J.jload(J.loc_batch_dir(1) / "gpu_summary.json", {}) or {})
    checks["batch001_summary"] = {
        "dte_n": len(det_recs), "loc_n": len(loc_recs),
        "dtg_label_counts": dict(collections.Counter((r.get("dtg") or {}).get("label_name") for r in det_recs)),
        "dte_parse_status_counts": dict(collections.Counter((r.get("parsed") or {}).get("parse_status") for r in det_recs)),
        "dte_label_counts": dict(collections.Counter((r.get("parsed") or {}).get("unified_overall") for r in det_recs)),
        "dte_rule_counts": dict(collections.Counter((r.get("parsed") or {}).get("parse_rule") for r in det_recs)),
        "route_mismatch_counts": dict(collections.Counter((r.get("route") or {}).get("route_mismatch_type") for r in det_recs)),
        "route_mismatch_samples": [{"sample_id": r["sample_id"], "type": r["route"].get("route_mismatch_type"),
                                    "dte_status": (r.get("parsed") or {}).get("dte_tamper_status")}
                                   for r in det_recs if (r.get("route") or {}).get("route_mismatch_type") not in ("consistent_skip_negative", "consistent_enter_positive")],
        "dte_truncated_n": sum(1 for r in det_recs if r.get("truncated")),
        "dte_abnormal_char_n": sum(1 for r in det_recs if (r.get("diagnostics") or {}).get("abnormal_char_flag")),
        "dte_repetition_n": sum(1 for r in det_recs if (r.get("diagnostics") or {}).get("repetition_flag")),
        "dte_valid_explanation_proxy_n": sum(1 for r in det_recs if (r.get("explanation_proxy") or {}).get("valid_explanation_rule")),
        "dte_label_only_proxy_n": sum(1 for r in det_recs if (r.get("explanation_proxy") or {}).get("label_only_rule")),
        "loc_status_counts": dict(loc_status_counts),
        "loc_skipped_official_n": loc_status_counts.get("skipped_official_not_tampered", 0),
        "loc_valid_mask_n": loc_status_counts.get("valid_nonempty_mask", 0),
        "loc_empty_mask_n": loc_status_counts.get("empty_mask", 0),
        "loc_no_seg_n": loc_status_counts.get("no_seg_no_valid_seg", 0),
        "loc_inference_failed_n": loc_status_counts.get("localization_inference_failed", 0),
        "loc_postprocess_failed_n": loc_status_counts.get("postprocess_failed", 0),
        "overall_metric_batch001": overall_metric,
        "local_text_metric_batch001": local_text_metric,
        "local_mask_metric_batch001": local_mask_metric,
        "note": "Accuracy/loc metrics are diagnostics only, NOT engineering pass/fail criteria.",
    }
    # resume skip tests (early skip before model load)
    before_d = {str(p): J.sha256_file(p) for p in [J.det_batch_dir(1)/"records.json", J.det_batch_dir(1)/"records.jsonl"] if p.exists()}
    envv = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
            "TORCH_FORCE_WEIGHTS_ONLY_LOAD": "1", "OMP_NUM_THREADS": "4", "PYTHONNOUSERSITE": "1"}
    cp_d = subprocess.run([str(J.FS_PY), str(J.ROOT / "scripts/run_j_fakeshield_dte_14203.py"),
                           "--batches", "1", "--no-commit", "--no-push"],
                          cwd=str(J.ROOT), env=envv, capture_output=True, text=True, timeout=120)
    after_d = {str(p): J.sha256_file(p) for p in before_d}
    dte_skip_ok = cp_d.returncode == 0 and before_d == after_d and "explicit_skip" in (cp_d.stdout + cp_d.stderr)
    before_l = {str(p): J.sha256_file(p) for p in [J.loc_batch_dir(1)/"records.json", J.loc_batch_dir(1)/"records.jsonl"] if p.exists()}
    cp_l = subprocess.run([str(J.FS_PY), str(J.ROOT / "scripts/run_j_fakeshield_loc_14203.py"),
                           "--batches", "1", "--no-commit", "--no-push"],
                          cwd=str(J.ROOT), env=envv, capture_output=True, text=True, timeout=120)
    after_l = {str(p): J.sha256_file(p) for p in before_l}
    loc_skip_ok = cp_l.returncode == 0 and before_l == after_l and "explicit_skip" in (cp_l.stdout + cp_l.stderr)
    if not dte_skip_ok: errors.append(f"dte_resume_skip_failed rc={cp_d.returncode}")
    if not loc_skip_ok: errors.append(f"loc_resume_skip_failed rc={cp_l.returncode}")
    checks["resume"] = {"dte_records_unchanged": before_d == after_d, "dte_runner_rc": cp_d.returncode,
                        "loc_records_unchanged": before_l == after_l, "loc_runner_rc": cp_l.returncode,
                        "dte_explicit_skip": "explicit_skip" in (cp_d.stdout + cp_d.stderr),
                        "loc_explicit_skip": "explicit_skip" in (cp_l.stdout + cp_l.stderr)}
    # positive mask smoke fallback evidence from deployment if batch1 has no positive masks
    smoke_masks = sorted((J.FS_LOC.parent / "masks").glob("*.png")) if (J.FS_LOC.parent / "masks").exists() else []
    smoke_positive = []
    if smoke_masks:
        import numpy as _np
        for p in smoke_masks:
            with Image.open(p) as im:
                a = _np.asarray(im.convert("L"))
                if (a > 0).any():
                    smoke_positive.append({"name": p.name, "size": list(im.size), "positive_frac": round(float((a > 0).mean()), 5)})
    checks["deployment_smoke_positive_examples"] = smoke_positive
    if checks["batch001_summary"]["loc_valid_mask_n"] == 0 and not smoke_positive:
        warnings.append("no positive localization mask in batch1 and no deployment smoke positive example")
    checks["performance"] = {
        "dte_batch_wall_s": dte_wall, "loc_batch_wall_s": loc_wall,
        "dte_load_s": dte_meta.get("load_seconds"), "loc_load_seconds": loc_meta.get("load_seconds"),
        "dte_mean_image_elapsed_s": round(sum(float(r.get("elapsed_s", 0)) for r in det_recs) / max(1, len(det_recs)), 4),
        "loc_mean_processed_elapsed_s": round(sum(float(r.get("elapsed_s", 0)) for r in loc_recs if r.get("inference_run")) / max(1, sum(1 for r in loc_recs if r.get("inference_run"))), 4),
        "dte_peak_alloc/reserved_gb": [dte_meta.get("peak_vram_alloc_gb_batch001"), dte_meta.get("peak_vram_reserved_gb_batch001")],
        "dte_gpu_summary": dte_gpu, "loc_gpu_summary": loc_gpu,
        "disk_free_gb_now": round(os.statvfs("/root/autodl-tmp").f_bavail * os.statvfs("/root/autodl-tmp").f_frsize / 1024 ** 3, 2),
    }
    checks["config"] = {
        "env_python": env.get("env_python"),
        "dte": {"model_class": dte_meta.get("model_class"), "dtype": dte_meta.get("model_dtype_first_param"),
                "training": dte_meta.get("model_training_mode"), "vision_tower": dte_meta.get("vision_tower_name"),
                "context_len": dte_meta.get("context_len"), "load_seconds": dte_meta.get("load_seconds")},
        "mflm": {"model_class": loc_meta.get("model_class"), "dtype": loc_meta.get("model_dtype_first_param"),
                 "training": loc_meta.get("model_training_mode"), "vision_tower": loc_meta.get("vision_tower_config"),
                 "region_encoder": loc_meta.get("region_encoder"),
                 "tokenizer": loc_meta.get("tokenizer_class"), "tokenizer_use_fast": loc_meta.get("tokenizer_use_fast"),
                 "transformers": loc_meta.get("transformers_version"),
                 "transformers_file": loc_meta.get("transformers_file"),
                 "load_seconds": loc_meta.get("load_seconds")},
        "weights_all_ok": wv.get("all_ok"), "weights_files_n": wv.get("total_files_n"),
        "official_repo_commit": J.OFFICIAL_REPO_COMMIT,
        "official_repo_tar_diff_n": len(J.jload(J.CONFIG / "official_repo_verification.json", {}).get("different") or []),
        "compat_modified_files": compat.get("modified_or_added_compat_files"),
    }
    all_passed = not errors
    result = {"schema": "benchmark2000_j_batch001_validation_14203/1", "generated_at": J.ts(),
              "all_passed": all_passed, "n_errors": len(errors), "errors": errors[:100],
              "warnings": warnings, "checks": checks}
    J.jwrite(J.ANALYSIS / "batch001_validation_j.json", result)
    (J.EXP / "stage_reports").mkdir(parents=True, exist_ok=True)
    bs = checks["batch001_summary"]; perf = checks["performance"]; cfg = checks["config"]
    lines = [
        "# §14.203 J FakeShield batch001工程验收报告\n",
        f"- 时间：{result['generated_at']}",
        f"- 结论：**{'PASS' if all_passed else 'FAIL'}**（errors={len(errors)}, warnings={len(warnings)}）",
        f"- 环境/权重：runtime312；DTE `{cfg['dte']['model_class']}` {cfg['dte']['dtype']} training={cfg['dte']['training']} vision_tower={cfg['dte']['vision_tower']} load={cfg['dte']['load_seconds']}s；MFLM `{cfg['mflm']['model_class']}` {cfg['mflm']['dtype']} training={cfg['mflm']['training']} tokenizer={cfg['mflm']['tokenizer']} use_fast={cfg['mflm']['tokenizer_use_fast']} vendored_transformers={cfg['mflm']['transformers']} region_encoder={cfg['mflm']['region_encoder']} load={cfg['mflm']['load_seconds']}s",
        f"- 权重/官方代码：26文件哈希全通过={cfg['weights_all_ok']}；官方repo 490文件vs tar差异={cfg['official_repo_tar_diff_n']}；兼容修改={cfg['compat_modified_files']}；mflm无框路径无region_encoder/external bbox",
        f"- 冻结输入：20/20 sample_id/批次/顺序/global_index/图像SHA对应；匿名输入仅冻结JPEG+DTG域前缀+官方eval_jsonl完整问题（sha256 {J.sha256_text(J.DTE_PS_TEXT)[:16]}…）；无dataset/truth/GT/其他组信息；seed=14203+global_index",
        f"- DTE-FDM+DTG：20/20执行；DTG预测分布={bs['dtg_label_counts']}; 官方解析={bs['dte_label_counts']} rules={bs['dte_rule_counts']} unparseable/inferfail={bs['dte_parse_status_counts']}; 截断={bs['dte_truncated_n']} 异常字符={bs['dte_abnormal_char_n']} 重复={bs['dte_repetition_n']} valid_explanation_proxy={bs['dte_valid_explanation_proxy_n']} label_only_proxy={bs['dte_label_only_proxy_n']}",
        f"- 路由：official skip={bs['loc_skipped_official_n']}/20；route mismatch={bs['route_mismatch_counts']}",
        f"- MFLM定位状态：{bs['loc_status_counts']}（正常跳过 / 有效非空掩码 / 空掩码 / 无有效SEG / 推理失败 / 后处理失败 分别记录，不混为Not tampered）",
        f"- 定位链路：MFLM输入描述逐条==本轮DTE原始输出；官方解释问题列表+固定seed可复现；bboxes=None/region_encoder未调用；掩码原始尺寸无损0/255 PNG并逐张核对尺寸/二值/面积/bbox；正例样本数={bs['loc_valid_mask_n']}；部署smoke正例={checks['deployment_smoke_positive_examples']}",
        f"- batch001诊断指标（非验收门槛）：DTE总体Acc={bs['overall_metric_batch001'].get('accuracy')} macroF1未列；local_text F1={bs['local_text_metric_batch001'].get('f1')} TP/FP/FN/TN={bs['local_text_metric_batch001'].get('tp')}/{bs['local_text_metric_batch001'].get('fp')}/{bs['local_text_metric_batch001'].get('fn')}/{bs['local_text_metric_batch001'].get('tn')}；local_mask F1={bs['local_mask_metric_batch001'].get('f1')}",
        f"- 性能：DTE batch wall={perf['dte_batch_wall_s']}s（单图均值{perf['dte_mean_image_elapsed_s']}s；load {perf['dte_load_s']}s）；LOC batch wall={perf['loc_batch_wall_s']}s（进入定位样本单图均值{perf['loc_mean_processed_elapsed_s']}s；load {perf['loc_load_seconds']}s）；DTE GPU={perf['dte_gpu_summary']}；LOC GPU={perf['loc_gpu_summary']}；磁盘剩余={perf['disk_free_gb_now']}GB",
        f"- 断点续跑：DTE unchanged={checks['resume']['dte_records_unchanged']} explicit_skip={checks['resume']['dte_explicit_skip']} rc={checks['resume']['dte_runner_rc']}；LOC unchanged={checks['resume']['loc_records_unchanged']} explicit_skip={checks['resume']['loc_explicit_skip']} rc={checks['resume']['loc_runner_rc']}",
    ]
    if errors:
        lines.append("\n## Errors\n" + "\n".join(f"- {e}" for e in errors[:50]))
    if warnings:
        lines.append("\n## Warnings\n" + "\n".join(f"- {e}" for e in warnings[:20]))
    (J.EXP / "stage_reports" / "batch001_validation_j.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"all_passed": all_passed, "errors": errors[:20], "warnings": warnings[:10],
                      "batch001_summary": bs, "performance": perf, "config": cfg}, ensure_ascii=False, indent=1))
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
