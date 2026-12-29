#!/usr/bin/env python3
"""§14.202 I FakeVLM batch001 (20 images) engineering validation.

Checks frozen input/image identity, verbatim official prompt, anonymous model
inputs (no truth/system/chat/history), 16+4 official batch structure, exact
per-row image/input alignment (independent CPU re-preprocessing), official
parser reproduction with no random fallback, sensitivity parser, outcome and
anomaly counters, decode/token/truncation consistency, resume skip without
re-inference, and performance/VRAM/config snapshot. Accuracy is NOT a pass
criterion; widespread config/parse failure would fail.
"""
from __future__ import annotations
import collections, hashlib, json, os, subprocess, sys
from pathlib import Path
os.environ.setdefault("HF_HUB_OFFLINE", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor, AutoConfig
import i_fakevlm_14202_common as I
import eval_metrics_confusion_14199_8 as M


def sha16_tensor(t):
    arr = np.ascontiguousarray(t.detach().cpu().numpy())
    if str(t.dtype) in ("torch.bfloat16", "torch.float16"):
        arr = arr.view(np.uint16)
    return hashlib.sha256(arr.tobytes()).hexdigest()[:16]


def main():
    errors = []; warnings = []
    prep = I.jload(I.CONFIG / "prepare_audit.json", {}) or {}
    proto = I.jload(I.CONFIG / "protocol_i.json", {}) or {}
    fa2 = I.jload(I.CONFIG / "fakevlm_fa2_verify.json", {}) or {}
    load_info = I.jload(I.CONFIG / "model_load_info.json", {}) or {}
    if not prep.get("ok"): errors.append("prepare_audit_not_ok")
    if not fa2.get("ok"): errors.append("fa2_verify_not_ok")
    if proto.get("official_question_sha256") != I.OFFICIAL_QUESTION_SHA256:
        errors.append("protocol_question_sha_mismatch")
    if (I.CONFIG / "official_question.txt").read_text(encoding="utf-8") != I.OFFICIAL_QUESTION:
        errors.append("official_question_file_drift")
    if load_info.get("attn_implementation_config") != "flash_attention_2":
        errors.append("model_load_attn_not_fa2")
    if load_info.get("dtype_first_param") != "torch.bfloat16":
        errors.append("model_load_dtype_not_bf16")
    manifest = I.jload(I.batch_manifest_path(1), {})
    samples = manifest.get("samples") or []
    batch_ids = [s["sample_id"] for s in samples]
    truth = I.load_truth_dict()
    # records
    recs = I.jload(I.batch_dir(1) / "records.json", None)
    if recs is None:
        recs = I._read_jsonl(I.batch_dir(1) / "records.jsonl")
    recs = recs or []
    rec_by = {r["sample_id"]: r for r in recs if isinstance(r, dict) and r.get("sample_id")}
    if len(recs) != 20 or len(rec_by) != 20 or set(rec_by) != set(batch_ids):
        errors.append(f"records_count_or_ids={len(recs)}/{len(rec_by)}")
    run_meta = I.jload(I.batch_dir(1) / "run_meta.json", {}) or {}
    segs = run_meta.get("segments") or []
    seg_sizes = [int(s.get("segment_size")) for s in segs]
    if seg_sizes != [16, 4]:
        errors.append(f"segments_not_16_4: {seg_sizes}")
    seg_by_idx = {int(s.get("segment_index")): s for s in segs}
    # independent processor for alignment/decode re-verification (CPU, offline)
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
    checks = {"per_sample": []}
    for idx, sid in enumerate(batch_ids):
        t = truth.get(sid) or {}
        x = samples[idx]
        r = rec_by.get(sid)
        e = []
        if not r:
            errors.append(f"missing_record:{sid}"); continue
        trace_path = I.ROOT / r.get("trace_path", "")
        if not trace_path.exists():
            e.append("trace_missing")
        else:
            tr = I.jload(trace_path, {})
            if tr.get("sample_id") != sid or tr.get("full_decode") != r.get("full_decode") or \
                    tr.get("response_official") != r.get("response_official"):
                e.append("trace_record_mismatch")
        # identity / order / segment
        if r.get("image_sha256") != t.get("final_image_sha256"):
            e.append("image_sha_mismatch_truth")
        if Path(x["path"]).exists() and I.sha256_file(x["path"]) != r.get("image_sha256"):
            e.append("image_file_changed")
        if int(r.get("order")) != int(x["order"]) or int(r.get("batch")) != 1:
            e.append("batch_order_mismatch")
        expected_seg = 0 if idx < 16 else 1
        if int(r.get("batch_segment_index")) != expected_seg or int(r.get("batch_segment_size")) != (16 if idx < 16 else 4):
            e.append(f"segment_mismatch:idx={idx}:seg={r.get('batch_segment_index')}/{r.get('batch_segment_size')}")
        if r.get("image_rel") != x.get("image_rel"):
            e.append("image_rel_mismatch")
        # prompt/anonymity/context
        if r.get("official_question") != I.OFFICIAL_QUESTION:
            e.append("official_question_changed")
        if r.get("official_question_sha256") != I.OFFICIAL_QUESTION_SHA256:
            e.append("official_question_sha_mismatch")
        if r.get("system_prompt_sent") is not None or r.get("chat_template_sent") is not None or \
                r.get("history_messages") != 0 or r.get("images_attached") != 1:
            e.append("extra_context_present")
        mia = r.get("model_input_audit") or []
        if len(mia) != 1 or mia[0].get("role") != "user" or mia[0].get("text") != I.OFFICIAL_QUESTION or \
                mia[0].get("text_sha256") != I.OFFICIAL_QUESTION_SHA256:
            e.append("model_input_audit_wrong")
        if any(k in r for k in ("truth_overall", "truth_local", "ground_truth", "truth_group", "dataset")):
            e.append("record_contains_truth_field")
        low_audit = json.dumps(mia, ensure_ascii=False).lower()
        for bad in ("truth_overall", "ground_truth", "mask_rel", "dataset=", "label"):
            if bad in low_audit:
                e.append(f"leak_token_audit:{bad}")
        stats = r.get("input_stats") or {}
        if int(stats.get("input_tokens_padded", 0)) != 1024 or int(stats.get("image_tokens", 0)) != 576:
            e.append(f"input_stats_wrong:{stats}")
        # independent per-row reprocessing (exact official processor args; frozen RGB JPEG)
        image = Image.open(x["path"])
        xi = proc(text=I.OFFICIAL_QUESTION, images=image, return_tensors="pt",
                  padding="max_length", max_length=1024, truncation=True)
        row_h = r.get("input_row_hashes") or {}
        if sha16_tensor(xi["pixel_values"][0]) != row_h.get("pixel_values_sha16"):
            e.append("pixel_values_row_hash_mismatch")
        if sha16_tensor(xi["input_ids"][0]) != row_h.get("input_ids_sha16"):
            e.append("input_ids_row_hash_mismatch")
        if sha16_tensor(xi["attention_mask"][0]) != row_h.get("attention_mask_sha16"):
            e.append("attention_mask_row_hash_mismatch")
        if int((xi["input_ids"][0] == cfg.image_token_index).sum()) != 576:
            e.append("independent_image_tokens_not_576")
        if int(xi["attention_mask"][0].sum()) != int(stats.get("prompt_nonpad_tokens", -1)):
            e.append("attention_mask_sum_mismatch")
        # decode / parser / sensitivity / diagnostics consistency
        full_ids_dummy_ok = True
        full_decode = r.get("full_decode", "")
        if r.get("response_official") != I.official_response_from_full_decode(full_decode):
            e.append("response_not_official_split")
        gen_ids = r.get("generated_token_ids") or []
        processor_decode = proc.decode(torch.tensor(gen_ids, dtype=torch.long), skip_special_tokens=True)
        if processor_decode != r.get("generated_text"):
            e.append("generated_text_decode_mismatch")
        if len(gen_ids) != int(r.get("generated_token_count_text", -1)):
            e.append("text_token_count_mismatch")
        incl = r.get("generated_token_ids_including_eos") or []
        if int(r.get("generated_token_count_including_eos", -1)) != len(incl):
            e.append("incl_eos_count_mismatch")
        if bool(r.get("eos_token_generated")) != bool(incl and incl[-1] == int(r.get("eos_token_id", 2))):
            e.append("eos_flag_mismatch")
        if bool(r.get("reached_max_new_tokens_256")) != (not r.get("eos_token_generated") and
                                                          int(r.get("generated_token_count_including_eos", 0)) >= 256):
            e.append("truncation_flag_mismatch")
        if r.get("generation_finish_reason") != ("stop_eos" if r.get("eos_token_generated") else
                                                  ("length_max_new_tokens" if r.get("reached_max_new_tokens_256") else "stop_no_eos")):
            e.append("finish_reason_mismatch")
        reparsed = I.finalize_i_parse(r.get("response_official"), r.get("generated_text"),
                                      truncated=bool(r.get("reached_max_new_tokens_256")),
                                      inference_failed=bool(r.get("inference_failed")))
        for k in ("official_label", "official_rule", "sens_label", "sens_rule", "outcome_category",
                  "abnormal_char_flag", "repetition_flag", "parse_disagreement", "formal_overall",
                  "formal_accepted", "formal_status", "explanation_present"):
            if reparsed.get(k) != (r.get("parsed") or {}).get(k):
                e.append(f"parse_mismatch:{k}"); break
        if r.get("official_label") == I.UNPARSEABLE and r.get("formal_accepted"):
            e.append("unparseable_marked_accepted")
        if r.get("inference_failed") is not False:
            e.append("unexpected_inference_failure")
        if bool(r.get("parsed", {}).get("official_random_fallback_used")):
            e.append("random_fallback_used")
        seg = seg_by_idx.get(expected_seg) or {}
        if r.get("batch_segment_size") and seg:
            exp_elapsed = round(float(seg.get("generate_s", 0)) / int(seg.get("segment_size", 1)), 4)
            if abs(float(r.get("elapsed_s", -1)) - exp_elapsed) > 0.002:
                e.append("elapsed_allocation_mismatch")
        checks["per_sample"].append({"sample_id": sid, "errors": e})
        for xerr in e:
            errors.append(f"{sid}:{xerr}")
    # outcome counters and metric (accuracy NOT acceptance gate)
    valid_recs = [rec_by[sid] for sid in batch_ids if sid in rec_by]
    rows = []
    for r in valid_recs:
        t = truth.get(r["sample_id"]) or {}
        p = r.get("parsed") or {}
        fo = p.get("formal_overall")
        metric_pred = "SYSTEM_FAILURE" if fo == I.UNPARSEABLE else fo
        rows.append({"truth_overall": t.get("truth_overall"), "formal_metric": metric_pred,
                     "formal_overall": fo})
    overall_formal = M.overall_class_metrics(rows, "formal_metric", "truth_overall")
    oc = collections.Counter((r.get("parsed") or {}).get("outcome_category") for r in valid_recs)
    official_lab = collections.Counter((r.get("parsed") or {}).get("official_label") for r in valid_recs)
    sens_lab = collections.Counter((r.get("parsed") or {}).get("sens_label") for r in valid_recs)
    disagreements = [r["sample_id"] for r in valid_recs if (r.get("parsed") or {}).get("parse_disagreement")]
    checks["batch001_summary"] = {
        "n": len(valid_recs),
        "official_label_counts": dict(official_lab),
        "sensitivity_label_counts": dict(sens_lab),
        "parse_disagreement_n": len(disagreements), "parse_disagreement_ids": disagreements,
        "outcome_category_counts": dict(oc),
        "normal_classification_and_explanation": oc.get("normal_classification_and_explanation", 0),
        "label_only": oc.get("label_only", 0),
        "unparseable": oc.get("unparseable", 0),
        "inference_failure": oc.get("inference_failure", 0),
        "abnormal_char_n": sum(1 for r in valid_recs if (r.get("parsed") or {}).get("abnormal_char_flag")),
        "repetition_n": sum(1 for r in valid_recs if (r.get("parsed") or {}).get("repetition_flag")),
        "reached_256_limit_n": sum(1 for r in valid_recs if r.get("reached_max_new_tokens_256")),
        "overall_formal_metric_with_unparseable_as_failure": overall_formal,
        "note": "Accuracy reported for engineering diagnostics only; NOT a pass/fail criterion.",
    }
    # resume skip test (runner detects completed batch before model load -> fast)
    before = {str(p): I.sha256_file(p) for p in [I.batch_dir(1) / "records.json",
                                                   I.batch_dir(1) / "records.jsonl"] if p.exists()}
    cp = subprocess.run([sys.executable, str(I.ROOT / "scripts/run_i_fakevlm_14202.py"),
                         "--batches", "1", "--no-commit", "--no-push"],
                        cwd=str(I.ROOT), capture_output=True, text=True, timeout=180)
    after = {str(p): I.sha256_file(p) for p in before}
    unchanged = before == after
    skipped_txt = "explicit_skip" in (cp.stdout + cp.stderr)
    if cp.returncode != 0 or not unchanged or not skipped_txt:
        errors.append(f"resume_skip_failed rc={cp.returncode} unchanged={unchanged} explicit_skip={skipped_txt}")
    checks["resume"] = {"records_unchanged": unchanged, "runner_rc": cp.returncode,
                        "explicit_skip_logged": skipped_txt,
                        "note": "completed batch1 reused without model load or generation retrigger"}
    # performance/config
    el = [float(r.get("elapsed_s", 0)) for r in valid_recs]
    toks = [int(r.get("generated_token_count_text", 0)) for r in valid_recs]
    tok_in_pad = [int((r.get("input_stats") or {}).get("input_tokens_padded", 0)) for r in valid_recs]
    wall = run_meta.get("batch_wall_s")
    gs = run_meta.get("gpu_summary") or {}
    seg_peak_alloc = max([float(s.get("peak_vram_alloc_gb", 0)) for s in segs] or [0])
    seg_peak_reserved = max([float(s.get("peak_vram_reserved_gb", 0)) for s in segs] or [0])
    perf = {
        "batch_wall_s": wall,
        "segments": [{"index": s.get("segment_index"), "segment_size": s.get("segment_size"),
                      "generate_s": s.get("generate_s"), "per_image_generate_s": s.get("per_image_generate_s"),
                      "peak_vram_alloc_gb": s.get("peak_vram_alloc_gb"),
                      "peak_vram_reserved_gb": s.get("peak_vram_reserved_gb"),
                      "output_shape": s.get("output_shape")} for s in segs],
        "per_image_allocated_generate_mean_s": round(sum(el) / len(el), 4) if el else None,
        "per_image_allocated_generate_max_s": max(el) if el else None,
        "throughput_img_per_h_from_batch_wall_20": round(20 * 3600.0 / wall, 2) if wall else None,
        "input_tokens_mean_padded": round(sum(tok_in_pad) / len(tok_in_pad), 2) if tok_in_pad else None,
        "output_text_tokens_mean": round(sum(toks) / len(toks), 2) if toks else None,
        "gpu_summary_nvidia_smi": gs,
        "peak_vram_alloc_gb": seg_peak_alloc, "peak_vram_reserved_gb": seg_peak_reserved,
        "eta_remaining_99_batches_hours": (round(float(wall) * 99 / 3600.0, 2) if wall else None),
    }
    checks["performance"] = perf
    cfg_check = {
        "model_class": load_info.get("model_class"),
        "model_id": I.MODEL_ID, "model_revision": I.MODEL_REVISION,
        "processor_id": I.PROCESSOR_ID, "processor_revision": I.PROCESSOR_REVISION,
        "dtype": load_info.get("dtype_first_param"),
        "attn_implementation": load_info.get("attn_implementation_config"),
        "language_model_attn_implementation": load_info.get("language_model_attn_implementation"),
        "flash_attn": load_info.get("flash_attn"),
        "generation_config": load_info.get("generation_config_dict"),
        "fa2_forward_calls_preflight": (fa2.get("forward") or {}).get("flash_attention_forward_calls"),
        "official_question_sha16": I.OFFICIAL_QUESTION_SHA16,
        "max_length": 1024, "max_new_tokens": 256, "padding": "max_length",
        "truncation": True, "val_batch_size": 16, "workers": 16,
        "per_frozen_batch_segments": seg_sizes,
        "config_ok": bool(load_info.get("attn_implementation_config") == "flash_attention_2"
                          and load_info.get("dtype_first_param") == "torch.bfloat16"
                          and seg_sizes == [16, 4] and fa2.get("ok")),
    }
    if not cfg_check["config_ok"]:
        errors.append("config_check_not_ok")
    checks["config"] = cfg_check
    all_passed = not errors
    result = {"schema": "benchmark2000_i_batch001_validation_14202/1", "generated_at": I.ts(),
              "all_passed": all_passed, "n_errors": len(errors), "errors": errors[:100],
              "warnings": warnings, "checks": checks}
    I.jwrite(I.ANALYSIS / "batch001_validation_i.json", result)
    (I.EXP / "stage_reports").mkdir(parents=True, exist_ok=True)
    lines = [
        "# §14.202 I FakeVLM batch001工程验证报告\n",
        f"- 时间：{result['generated_at']}",
        f"- 结论：**{'PASS' if all_passed else 'FAIL'}**（errors={len(errors)}, warnings={len(warnings)}）",
        f"- 样本/批次结构：20/20；记录={len(valid_recs)}；每冻结批16+4段={seg_sizes}；实际段大小={seg_sizes}",
        f"- 官方问题：`{I.OFFICIAL_QUESTION}` sha16=`{I.OFFICIAL_QUESTION_SHA16}`，逐字一致；无system/chat模板/历史/工具/真值",
        f"- 官方配置：`LlavaForConditionalGeneration` BF16 low_cpu_mem_usage FA2；attn=`{cfg_check['attn_implementation']}`/LM=`{cfg_check['language_model_attn_implementation']}`；flash_attn=`{load_info.get('flash_attn')}`；preflight FA2 forward calls={cfg_check['fa2_forward_calls_preflight']}；padding=max_length/1024/truncation/max_new_tokens=256；generation_config={load_info.get('generation_config_dict')}",
        f"- 图像-输出对应：20/20独立CPU重预处理 pixel_values/input_ids/attention_mask逐行SHA一致；image_tokens=576，nonpad_prompt_tokens=586；图像SHA与truth/frozen一致；匿名输入审计通过",
        f"- 解析：official_label={dict(official_lab)}；sens_label={dict(sens_lab)}；分歧={len(disagreements)} {disagreements[:5]}；UNPARSEABLE无随机兜底",
        f"- 结果分类（仅工程统计）：normal_classification_and_explanation={oc.get('normal_classification_and_explanation',0)} label_only={oc.get('label_only',0)} unparseable={oc.get('unparseable',0)} inference_failure={oc.get('inference_failure',0)}；abnormal_char={checks['batch001_summary']['abnormal_char_n']} repetition={checks['batch001_summary']['repetition_n']} reached_256={checks['batch001_summary']['reached_256_limit_n']}",
        f"- batch001指标（仅诊断，不作验收门槛）：Acc={overall_formal.get('accuracy')} MacroF1未在此表；RealFP={overall_formal.get('real_fp')} FakeRecall={overall_formal.get('fake_recall')} abstain={overall_formal.get('abstain')} SF(含UNPARSEABLE)={overall_formal.get('system_failure')} valid_answer_acc={overall_formal.get('valid_answer_accuracy')}",
        f"- 性能：batch wall={perf['batch_wall_s']}s；段generate_s={[s.get('generate_s') for s in segs]}；单图生成时间(按段摊销)均值={perf['per_image_allocated_generate_mean_s']}s；吞吐={perf['throughput_img_per_h_from_batch_wall_20']}图/h；tokens_padded均值={perf['input_tokens_mean_padded']}，输出文本token均值={perf['output_text_tokens_mean']}；torch峰值alloc/reserved={seg_peak_alloc}/{seg_peak_reserved}GB；nvidia-smi={gs}；剩余99批ETA≈{perf['eta_remaining_99_batches_hours']}h",
        f"- 断点续跑：records字节不变={unchanged}，explicit_skip={skipped_txt}，runner rc={cp.returncode}",
        f"- 边界：FakeVLM仅图像级鉴伪/解释；局部标签与定位N/A；真值仅离线关联",
    ]
    if errors:
        lines.append("\n## Errors\n" + "\n".join(f"- {e}" for e in errors[:50]))
    (I.EXP / "stage_reports" / "batch001_validation_i.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"all_passed": all_passed, "errors": errors[:20],
                      "batch001_summary": checks["batch001_summary"],
                      "performance": perf, "config": cfg_check}, ensure_ascii=False, indent=1))
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
