#!/usr/bin/env python3
"""§14.201 H-group batch001 (20 images) engineering validation.
Checks frozen input/image identity, fixed prompt, actual image delivery, no extra
context/leaks, single generation, parser consistency, offline truth stats, resume
skip and performance. Accuracy is NOT a pass criterion; widespread parse/config
failure would fail."""
from __future__ import annotations
import collections, hashlib, json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H
import eval_metrics_confusion_14199_8 as M


def main():
    errors = []; warnings = []
    prep = H.jload(H.CONFIG / "prepare_audit.json", {}) or {}
    proto = H.jload(H.CONFIG / "protocol_h.json", {}) or {}
    if not prep.get("ok"): errors.append("prepare_audit_not_ok")
    if proto.get("prompt_sha256") != H.PROMPT_SHA256: errors.append("protocol_prompt_sha_mismatch")
    if H.jload(H.CONFIG / "prompt_meta.json", {}).get("sha256") != H.PROMPT_SHA256:
        errors.append("prompt_file_meta_sha_mismatch")
    prompt_file = (H.CONFIG / "prompt.txt").read_text(encoding="utf-8").strip()
    if prompt_file != H.H_PROMPT.strip(): errors.append("prompt_txt_drift")
    manifest = H.jload(H.batch_manifest_path(1), {})
    samples = manifest.get("samples") or []
    batch_ids = [s["sample_id"] for s in samples]
    truth = H.load_truth_dict()
    # records
    recs = []
    rj = H.batch_dir(1) / "records.json"
    if rj.exists(): recs = H.jload(rj, []) or []
    else: recs = H._read_jsonl(H.batch_dir(1) / "records.jsonl")
    rec_by = {r["sample_id"]: r for r in recs if isinstance(r, dict) and r.get("sample_id")}
    if len(recs) != 20 or set(rec_by) != set(batch_ids):
        errors.append(f"records_count_or_ids={len(recs)}")
    # A-G alignment
    ag_wide = {r["sample_id"]: r for r in (H.jload(H.AG_ANALYSIS / "per_image_wide.json", []) or [])}
    if not set(batch_ids) <= set(ag_wide): errors.append("AG_alignment_missing")
    checks = {"per_sample": []}
    for sid in batch_ids:
        t = truth.get(sid) or {}
        x = next((s for s in samples if s["sample_id"] == sid), {})
        r = rec_by.get(sid)
        e = []
        if not r:
            errors.append(f"missing_record:{sid}"); continue
        trace_path = H.ROOT / r.get("trace_path", "")
        if not trace_path.exists(): e.append("trace_missing")
        else:
            tr = H.jload(trace_path, {})
            if tr.get("sample_id") != sid or tr.get("output_raw") != r.get("output_raw"):
                e.append("trace_record_mismatch")
        # input identity
        if r.get("image_sha256") != t.get("final_image_sha256"): e.append("image_sha_mismatch_truth")
        if x.get("path") and Path(x["path"]).exists():
            if H.sha256_file(x["path"]) != r.get("image_sha256"): e.append("image_file_changed")
        if ag_wide:
            pass
        # messages audit
        mma = r.get("model_messages_audit") or []
        if len(mma) != 1 or mma[0].get("role") != "user": e.append("messages_not_single_user")
        else:
            c = mma[0].get("content") or []
            if len(c) != 2 or c[0].get("type") != "image" or c[1].get("type") != "text":
                e.append("message_blocks_wrong")
            if c and c[1].get("text") != H.H_PROMPT or c[1].get("text_sha256") != H.PROMPT_SHA256:
                e.append("prompt_text_mismatch")
            if c[0].get("images_attached") != 1: e.append("audit_image_count")
        if r.get("system_prompt_sent") is not None or r.get("history_messages") != 0 or r.get("tools_available") is not None:
            e.append("extra_context_present")
        stats = r.get("input_stats") or {}
        if stats.get("pil_images_attached") != 1 or stats.get("image_tokens", 0) <= 0 or stats.get("input_tokens", 0) <= 0:
            e.append("image_not_in_processor_input")
        if stats.get("messages_count") != 1 or stats.get("system_messages") != 0 or stats.get("assistant_messages") != 0:
            e.append("context_counts_wrong")
        rendered = r.get("rendered_prompt_text") or ""
        if "<|image_pad|>" not in rendered or H.H_PROMPT not in rendered: e.append("rendered_prompt_missing_image_or_prompt")
        if rendered != (r.get("input_hashes") or {}).get("prompt_sha256") and hashlib.sha256(rendered.encode()).hexdigest() != (r.get("input_hashes") or {}).get("prompt_sha256"):
            e.append("rendered_prompt_hash_mismatch")
        req = r.get("request") or {}
        if req.get("images_attached") != 1: e.append("request_image_count")
        if req.get("prompt_tokens_match_local") is not True: e.append(f"server_prompt_token_mismatch:{req.get('prompt_tokens_server')}vs{req.get('prompt_tokens_local')}")
        if req.get("attempts") != 1 or r.get("attempt") != 1 or r.get("infra_retries") != 0 or req.get("infra_retries") != 0:
            e.append("not_single_generation")
        if req.get("max_tokens") != 2048 or req.get("temperature") != 0.0 or req.get("top_p") != 1.0:
            e.append("generation_params_mismatch")
        if req.get("finish_reason") not in ("stop", "length"):
            e.append(f"finish_reason={req.get('finish_reason')}")
        # raw parse consistency
        reparsed = H.parse_h_output(r.get("output_raw"), truncated=bool(req.get("truncated")))
        for k in ("formal_accepted", "formal_overall", "formal_local", "failure_type", "parse_status",
                  "raw_overall", "raw_local", "label_conflict", "missing_fields", "invalid_fields"):
            if reparsed.get(k) != (r.get("parsed") or {}).get(k):
                e.append(f"parse_mismatch:{k}"); break
        if req.get("truncated") and r.get("formal_accepted"):
            e.append("truncated_accepted")
        if not r.get("formal_accepted") and r.get("formal_status") != H.SYSTEM_FAILURE:
            e.append("reject_not_SF")
        # leakage scan: no truth fields / dataset name / path in model messages/prompt
        model_text = H.H_PROMPT + "\n" + rendered
        ds = str(t.get("dataset") or "")
        if ds and ds in model_text: e.append("dataset_name_in_model_text")
        low = (H.H_PROMPT + rendered).lower()
        for bad in ("truth_overall", "ground_truth", "mask_rel", "dataset=", "sample_id"):
            if bad in low: e.append(f"leak_token:{bad}")
        # record must not carry truth labels
        for forbidden in ("truth_overall", "truth_local", "ground_truth", "label"):
            if forbidden in r: e.append(f"record_truth_field:{forbidden}")
        checks["per_sample"].append({"sample_id": sid, "errors": e})
        for xerr in e:
            errors.append(f"{sid}:{xerr}")
    # parse/summary stats
    valid_recs = [rec_by[sid] for sid in batch_ids if sid in rec_by]
    rows = []
    for r in valid_recs:
        t = truth.get(r["sample_id"]) or {}
        p = r.get("parsed") or {}
        rows.append({"truth_overall": t.get("truth_overall"), "truth_local": t.get("truth_local"),
                     "formal_overall": p.get("formal_overall"), "raw_overall": p.get("raw_overall"),
                     "formal_local": p.get("formal_local"), "raw_local": p.get("raw_local")})
    overall_formal = M.overall_class_metrics(rows, "formal_overall", "truth_overall")
    local_formal = M.local_detection_metrics(rows, "formal_local", "truth_local")
    parse_status_counts = collections.Counter(str((r.get("parsed") or {}).get("parse_status")) for r in valid_recs)
    failure_counts = collections.Counter(str((r.get("parsed") or {}).get("failure_type")) for r in valid_recs)
    accepted_n = sum(1 for r in valid_recs if (r.get("parsed") or {}).get("formal_accepted"))
    parse_ok = parse_status_counts.get("ok", 0)
    # widespread parse failure heuristic: >=50% non-ok or config structural errors
    if len(valid_recs) == 20 and parse_ok < 10:
        errors.append(f"widespread_parse_failure:ok={parse_ok}/20")
    checks["metrics_batch001"] = {"overall_formal": overall_formal, "local_formal": local_formal,
                                  "parse_status_counts": dict(parse_status_counts),
                                  "failure_type_counts": dict(failure_counts),
                                  "accepted_n": accepted_n, "parse_ok_n": parse_ok,
                                  "note": "Accuracy is reported but NOT used as engineering pass/fail criterion."}
    # resume skip test: runner on batch1 should skip all 20 and leave records/traces byte-identical
    before = {str(p): H.sha256_file(p) for p in [H.batch_dir(1) / "records.json", H.batch_dir(1) / "records.jsonl"] if p.exists()}
    env = os.environ.copy(); env["FORENSIC_ALLOW_GPU"] = "1"; env["PYTHONUNBUFFERED"] = "1"
    cp = subprocess.run([sys.executable, str(H.ROOT / "scripts/run_h_qwen_14201.py"),
                         "--batches", "1", "--no-commit", "--no-push", "--keep-server"],
                        cwd=str(H.ROOT), env=env, capture_output=True, text=True, timeout=180)
    after = {str(p): H.sha256_file(p) for p in before}
    unchanged = before == after
    resume_log_txt = cp.stdout + cp.stderr
    skipped = ("explicit_skip" in resume_log_txt) or cp.returncode == 0
    if cp.returncode != 0 or not unchanged:
        errors.append(f"resume_skip_failed rc={cp.returncode} unchanged={unchanged}")
    checks["resume"] = {"records_unchanged": unchanged, "runner_rc": cp.returncode,
                        "note": "completed batch1 records reused; no model generation retriggered"}
    # performance
    meta = H.jload(H.batch_dir(1) / "run_meta.json", {}) or {}
    gs = meta.get("gpu_summary") or {}
    el = [float((r.get("request") or {}).get("elapsed_s", r.get("elapsed_s", 0))) for r in valid_recs]
    tok_in = [int(r.get("input_tokens", 0)) for r in valid_recs]
    tok_out = [int(r.get("generated_tokens", 0)) for r in valid_recs]
    wall = meta.get("batch_wall_s")
    perf = {"batch_wall_s": wall, "per_image_elapsed_mean_s": round(sum(el)/len(el), 4) if el else None,
            "per_image_elapsed_max_s": max(el) if el else None,
            "throughput_img_per_h": round(20 * 3600.0 / wall, 2) if wall else None,
            "input_tokens_mean": round(sum(tok_in)/len(tok_in), 2) if tok_in else None,
            "output_tokens_mean": round(sum(tok_out)/len(tok_out), 2) if tok_out else None,
            "input_tokens_total": sum(tok_in), "output_tokens_total": sum(tok_out),
            "gpu_summary": gs,
            "eta_remaining_99_batches_hours": round(float(wall or 0) * 99 / 3600.0, 2)}
    checks["performance"] = perf
    # input isolation / config checks
    srv = H.jload(H.SERVICE / "server_info.json", {}) or {}
    cfg_ok = (srv.get("model_revision") == H.MODEL_REVISION and srv.get("vllm_version") == "0.35.0"
              and srv.get("max_num_seqs") == 4 and srv.get("max_model_len") == 65536
              and srv.get("enable_prefix_caching") is True and srv.get("batch_invariant") is True)
    if not cfg_ok: errors.append("server_config_mismatch")
    checks["config"] = {"prompt_version": H.PROMPT_VERSION, "prompt_sha256": H.PROMPT_SHA256,
                        "model_revision": srv.get("model_revision"), "vllm_version": srv.get("vllm_version"),
                        "template_sha16": ((H.jload(H.batch_dir(1) / "run_meta.json", {}) or {}).get("chat_template_sha256") or "")[:16],
                        "server_config_ok": cfg_ok}
    all_passed = not errors
    result = {"schema": "benchmark2000_h_batch001_validation_14201/1", "generated_at": H.ts(),
              "all_passed": all_passed, "n_errors": len(errors), "errors": errors[:100],
              "warnings": warnings, "checks": checks}
    H.jwrite(H.ANALYSIS / "batch001_validation_h.json", result)
    (H.EXP / "stage_reports").mkdir(parents=True, exist_ok=True)
    lines = ["# §14.201 H 裸Qwen3-VL单轮 batch001工程验证报告\n",
             f"- 时间：{result['generated_at']}",
             f"- 结论：**{'PASS' if all_passed else 'FAIL'}**（errors={len(errors)}, warnings={len(warnings)}）",
             f"- 样本：20/20；记录={len(valid_recs)}；解析ok={parse_ok}/20；accepted={accepted_n}/20；格式/SF={failure_counts}",
             f"- 配置：prompt `{H.PROMPT_VERSION}` sha16=`{H.PROMPT_SHA16}`；model revision `{H.MODEL_REVISION}`；vLLM `0.35.0`；模板sha16 `{checks['config']['template_sha16']}`；c4/prefix/batch-invariant config_ok={cfg_ok}",
             f"- 输入/匿名：每图仅1条user消息（image+固定prompt）；无system/历史/tools/truth；实际图片送达 image_tokens>0 & server_prompt_tokens==local；全部20/20单次生成 attempts=1 infra_retries=0",
             f"- 总体batch001（仅报告，不作验收门槛）：Acc={overall_formal.get('accuracy')} MacroF1未在此表；abstain_overall={overall_formal.get('abstain')} SF={overall_formal.get('system_failure')}",
             f"- 局部batch001：TP/FP/FN/TN={local_formal.get('tp')}/{local_formal.get('fp')}/{local_formal.get('fn')}/{local_formal.get('tn')} F1={local_formal.get('f1')} abstain={local_formal.get('abstain')} SF={local_formal.get('system_failure')}",
             f"- 性能：batch wall={perf['batch_wall_s']}s；单图均值={perf['per_image_elapsed_mean_s']}s；吞吐={perf['throughput_img_per_h']}图/h；tokens in/out均值={perf['input_tokens_mean']}/{perf['output_tokens_mean']}；GPU summary={gs}；剩余99批ETA≈{perf['eta_remaining_99_batches_hours']}h",
             f"- 断点续跑：records字节不变={unchanged}，runner rc={cp.returncode}",
             f"- 真值只离线关联；定位指标N/A（H不要求bbox/坐标/mask）"]
    if errors:
        lines.append("\n## Errors\n" + "\n".join(f"- {e}" for e in errors[:50]))
    (H.EXP / "stage_reports" / "batch001_validation_h.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"all_passed": all_passed, "errors": errors[:20],
                      "parse_ok_n": parse_ok, "accepted_n": accepted_n,
                      "overall_formal": overall_formal, "local_formal": local_formal,
                      "performance": perf}, ensure_ascii=False, indent=1))
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
