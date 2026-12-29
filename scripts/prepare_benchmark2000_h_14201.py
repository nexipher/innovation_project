#!/usr/bin/env python3
"""§14.201 prepare/verify frozen benchmark2000 for H bare-Qwen single-turn eval.

Verifies frozen hashes, per-image SHA/sample_id identity, inputs/truth alignment,
quotas and anonymous inputs; writes independent H manifests/config/prompt/protocol.
Truth is read only here for offline verification; model inputs contain sample_id/
path/batch/order only (label=null)."""
from __future__ import annotations
import collections, json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H


def main():
    H.ensure_dirs()
    (H.MANIFESTS / "batches").mkdir(parents=True, exist_ok=True)
    (H.CONFIG / "prompt.txt").write_text(H.H_PROMPT + "\n", encoding="utf-8")
    errors = []
    frozen = {}
    for rel, expected in H.FROZEN_HASHES.items():
        p = H.DATA / rel
        actual = H.sha256_file(p) if p.exists() else None
        ok = actual == expected
        frozen[rel] = {"expected": expected, "actual": actual, "ok": ok, "bytes": p.stat().st_size if p.exists() else None}
        if not ok:
            errors.append(f"frozen_hash_mismatch:{rel}")
    inputs = H.jload(H.DATA / "inputs.json", [])
    truth_rows = H.jload(H.DATA / "truth.json", [])
    truth = {t["sample_id"]: t for t in truth_rows}
    if len(inputs) != 2000 or len(truth) != 2000 or len({x["sample_id"] for x in inputs}) != 2000:
        errors.append(f"count_error inputs={len(inputs)} truth={len(truth)}")
    input_keys = set()
    for x in inputs:
        input_keys |= set(x.keys())
    if input_keys != {"sample_id", "image", "batch", "order"}:
        errors.append(f"inputs_not_anonymous:{sorted(input_keys)}")
    batches = collections.defaultdict(list)
    sha_rows = []
    for x in inputs:
        sid = x["sample_id"]; b = int(x["batch"]); o = int(x["order"])
        batches[b].append(x)
        if sid not in truth:
            errors.append(f"truth_missing:{sid}"); continue
        t = truth[sid]
        if t.get("image") != x["image"] or int(t.get("batch")) != b or int(t.get("order")) != o:
            errors.append(f"input_truth_align:{sid}")
        p = H.DATA / x["image"]
        if not p.exists():
            errors.append(f"image_missing:{sid}"); continue
        sh = H.sha256_file(p)
        if sh != t.get("final_image_sha256"):
            errors.append(f"image_sha_mismatch:{sid}")
        if sid != sh[:20]:
            errors.append(f"sample_id_not_sha_prefix:{sid}:{sh[:20]}")
        sha_rows.append({"sample_id": sid, "image": x["image"], "batch": b, "order": o,
                         "file_sha256": sh, "truth_final_image_sha256": t.get("final_image_sha256"),
                         "sha_ok": sh == t.get("final_image_sha256") and sid == sh[:20]})
    # batches/orders/quotas
    for b in range(1, 101):
        xs = batches.get(b, [])
        orders = sorted(int(x["order"]) for x in xs)
        if len(xs) != 20 or orders != list(range(1, 21)):
            errors.append(f"batch_error:{b}:n={len(xs)}:orders={orders[:3]}...")
        payload = {"schema": "benchmark2000_h_batch_14201/1", "batch": b,
                   "n_samples": len(xs),
                   "samples": [{"sample_id": x["sample_id"],
                                "path": str((H.DATA / x["image"]).resolve()),
                                "image_rel": x["image"], "batch": b, "order": int(x["order"]),
                                "label": None} for x in sorted(xs, key=lambda z: int(z["order"]))]}
        H.jwrite(H.MANIFESTS / "batches" / f"h_batch{b:03d}.json", payload)
    all_samples = [s for b in range(1, 101)
                   for s in (H.jload(H.MANIFESTS / "batches" / f"h_batch{b:03d}.json", {}).get("samples") or [])]
    H.jwrite(H.MANIFESTS / "h_samples_2000_anonymous.json",
             {"schema": "benchmark2000_h_samples_14201/1", "n_samples": len(all_samples),
              "note": "anonymous model inputs only: sample_id/path/image_rel/batch/order; label=null",
              "samples": all_samples})
    H.jwrite(H.MANIFESTS / "h_batch_index.json",
             {"schema": "benchmark2000_h_batch_index_14201/1", "batches": [
                 {"batch": b, "n_samples": 20, "path": str(H.batch_manifest_path(b))} for b in range(1, 101)]})
    H.jwrite(H.CONFIG / "images_sha_verified.json",
             {"schema": "benchmark2000_h_image_sha_14201/1", "n": len(sha_rows),
              "all_ok": all(r["sha_ok"] for r in sha_rows) and len(sha_rows) == 2000,
              "rows": sha_rows})
    # truth distribution check
    cnt_overall = collections.Counter(t.get("label") for t in truth_rows)
    cnt_local = collections.Counter(t.get("local") for t in truth_rows)
    cnt_group = collections.Counter(t.get("truth_group") for t in truth_rows)
    cnt_mod = collections.Counter(t.get("module") for t in truth_rows)
    cnt_ds = collections.Counter(t.get("dataset") for t in truth_rows)
    if cnt_overall != {"Real": 800, "Fake": 1200}: errors.append(f"overall_dist:{cnt_overall}")
    if cnt_local != {"Not tampered": 1200, "Tampered": 800}: errors.append(f"local_dist:{cnt_local}")
    if cnt_group != {"R": 800, "G": 400, "T": 650, "E": 150}: errors.append(f"group_dist:{cnt_group}")
    # existing seven groups alignment
    existing_wide = H.jload(H.AG_ANALYSIS / "per_image_wide.json", [])
    existing_ids = {r["sample_id"] for r in existing_wide}
    if existing_ids != {x["sample_id"] for x in inputs}:
        errors.append(f"existing_AG_sample_ids_mismatch n={len(existing_ids)}")
    # environment / base runtime drift
    try:
        diff = os.popen(f"cd {H.ROOT} && git diff --name-only {H.BASE_RUNTIME_COMMIT} -- main.py config.py mllm experts state_machine utils").read().strip()
    except Exception as exc:
        diff = f"error:{exc}"
    if diff:
        errors.append(f"runtime_code_drift:{diff[:200]}")
    # protocol snapshot
    protocol = {
        "schema": "benchmark2000_h_protocol_14201/1",
        "created_at": H.ts(),
        "prompt_version": H.PROMPT_VERSION,
        "prompt_sha256": H.PROMPT_SHA256, "prompt_sha16": H.PROMPT_SHA16,
        "prompt_file": "config/prompt.txt",
        "model": {"model_id": H.MODEL_ID, "revision": H.MODEL_REVISION,
                  "path": H.MODEL_PATH, "dtype": "bfloat16", "do_sample": False,
                  "temperature": 0.0, "top_p": 1.0, "seed": 0, "max_new_tokens": 2048,
                  "max_model_len": 65536, "thinking": False, "lora": None},
        "server": {"vllm_bin": H.VLLM_BIN, "vllm_version": "0.35.0",
                   "served_model_name": "qwen3-vl-8b", "host": "127.0.0.1",
                   "max_num_seqs": 4, "max_num_batched_tokens": 8192,
                   "gpu_memory_utilization": 0.78, "limit_mm_per_prompt": {"image": 16},
                   "mm_processor_cache_gb": 4.0, "enable_prefix_caching": True,
                   "batch_invariant": True, "attention_backend": "FLASH_ATTN",
                   "seed": 0, "generation_config": "vllm", "disable_log_requests": True,
                   "concurrency": 4},
        "input": {"dataset_root": "dataset/benchmark2000_v1",
                  "inputs_sha256": H.FROZEN_HASHES["inputs.json"],
                  "truth_sha256": H.FROZEN_HASHES["truth.json"],
                  "candidate_manifest_sha256": H.FROZEN_HASHES["manifests/candidate_manifest.csv"],
                  "anonymous_fields": ["sample_id", "path", "image_rel", "batch", "order", "label(null)"],
                  "fields_sent_to_model": ["one image (original frozen JPEG decoded RGB->PNG dataURL, same as G)",
                                           "one fixed user text H prompt"],
                  "system_prompt_sent": None, "history_messages": 0,
                  "tools_available": None, "ground_truth_sent": None},
        "generation_contract": {
            "single_turn_direct_qa": True, "single_generation_per_image": True,
            "model_correction_retries": 0, "label_retry": 0,
            "agent_controller": False, "experts": False, "evidence_pack": False,
            "tool_cache": False, "last_check": False, "independent_synthesis": False,
            "localization_expected": False,
            "note": "H does not receive tools/evidence/bbox/mask/coordinates; localization metrics N/A"},
        "parser": {
            "version": "h_parser_v1_20261229",
            "allow_outer_whitespace": True,
            "allow_single_markdown_fence": True,
            "strict_json_object": True,
            "required_fields": ["verdict", "local", "report"],
            "legal_verdict": list(H.LEGAL_VERDICT),
            "legal_local": list(H.LEGAL_LOCAL),
            "report_rule": "must be non-empty string; not used to guess labels",
            "label_conflict_rule": "local == 'Tampered' and verdict != 'Fake' => label_conflict (prompt rule: confirmed local tampering requires overall Fake)",
            "no_label_guessing_from_report": True,
            "no_label_rewriting": True,
            "no_retry_for_better_answer": True,
        },
        "formal_metric_protocol": {
            "denominator": 2000,
            "formal_system_failure_cases": ["inference_failure", "truncated (finish_reason=length)",
                                            "format_failure (empty/non-JSON/non-object)",
                                            "field_failure (missing/invalid field or empty report)",
                                            "label_conflict"],
            "formal_accepted": "non-truncated JSON object with exact legal verdict/local labels, non-empty report string, no label conflict",
            "uncertain": "formal accepted label 'Uncertain' counted as abstention in denominator; not as predicted Real/Fake/Tampered",
            "raw_metric": "raw_overall use parsed legal verdict field when JSON object parsed (even if conflict/truncated); else None; raw_local analogous; raw metrics reported alongside formal",
            "field_parseable": "field present with valid type/label: verdict in legal set, local in legal set, report non-empty string; rates reported separately",
            "localization": "N/A for H (no bbox/mask/coordinates requested or expected)",
        },
        "analysis": {"reuse_AG": "read existing benchmark2000_formal_14200 records/analysis; no A-G rerun",
                     "truth_joined_offline_by_sample_id": True},
    }
    H.jwrite(H.CONFIG / "protocol_h.json", protocol)
    H.jwrite(H.CONFIG / "prompt_meta.json",
             {"prompt_version": H.PROMPT_VERSION, "sha256": H.PROMPT_SHA256,
              "sha16": H.PROMPT_SHA16, "chars": len(H.H_PROMPT),
              "lines": len(H.H_PROMPT.splitlines()), "prompt_file": "config/prompt.txt",
              "created_at": H.ts()})
    env = {"timestamp": H.ts(), "git_head": H.git_cmd("rev-parse", "HEAD"),
           "git_branch": H.git_cmd("rev-parse", "--abbrev-ref", "HEAD"),
           "base_runtime_commit": H.BASE_RUNTIME_COMMIT, "main_commit": H.MAIN_COMMIT,
           "runtime_diff_vs_base": diff,
           "disk_df": os.popen("df -h /root/autodl-tmp").read().strip(),
           "gpu": os.popen("nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv,noheader 2>/dev/null").read().strip(),
           "python": sys.version.split()[0],
           "vllm_version": os.popen(f"{H.VLLM_BIN} --version 2>/dev/null | tail -1").read().strip(),
           "cgroup_memory_max": open("/sys/fs/cgroup/memory.max").read().strip() if os.path.exists("/sys/fs/cgroup/memory.max") else None,
           "memory_events": open("/sys/fs/cgroup/memory.events").read().strip() if os.path.exists("/sys/fs/cgroup/memory.events") else None,
           "model_snapshot": H.MODEL_PATH,
           "external_eval_touched": False}
    H.jwrite(H.CONFIG / "environment_h.json", env)
    H.jwrite(H.CONFIG / "h_config.json", {
        "schema": "benchmark2000_h_config_14201/1", "created_at": H.ts(),
        "exp_dir": str(H.EXP), "prompt_version": H.PROMPT_VERSION,
        "prompt_sha256": H.PROMPT_SHA256,
        "model_id": H.MODEL_ID, "model_revision": H.MODEL_REVISION,
        "vllm_bin": H.VLLM_BIN, "vllm_version": "0.35.0",
        "concurrency": 4, "max_model_len": 65536, "max_new_tokens": 2048,
        "prefix_caching": True, "batch_invariant": True,
        "attention_backend": "FLASH_ATTN", "seed": 0,
        "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
        "max_num_batched_tokens": 8192, "limit_images": 16,
        "mm_processor_cache_gb": 4.0, "served_model_name": "qwen3-vl-8b",
        "batch_size": 20, "batches": 100, "n_samples": 2000,
        "disk_min_free_gb": 8.0, "checkpoint_every_batches": 10,
        "prompt_unchanged_during_run": True,
    })
    H.jwrite(H.CONFIG / "frozen_verified_hashes.json",
             {"schema": "benchmark2000_h_frozen_14201/1", "checked_at": H.ts(),
              "files": frozen, "images_checked": len(sha_rows),
              "images_all_ok": all(r["sha_ok"] for r in sha_rows),
              "inputs_anonymous": input_keys == {"sample_id", "image", "batch", "order"},
              "truth_counts": {"overall": dict(cnt_overall), "local": dict(cnt_local),
                               "truth_group": dict(cnt_group), "module": dict(cnt_mod),
                               "datasets": dict(cnt_ds)}})
    audit = {"schema": "benchmark2000_h_prepare_14201/1", "created_at": H.ts(),
             "ok": not errors, "n_errors": len(errors), "errors": errors[:100],
             "n_inputs": len(inputs), "n_truth": len(truth_rows), "n_batches": len(batches),
             "n_anonymous_samples": len(all_samples),
             "existing_AG_sample_ids_n": len(existing_ids),
             "prompt_version": H.PROMPT_VERSION, "prompt_sha16": H.PROMPT_SHA16,
             "prompt_sha256": H.PROMPT_SHA256}
    H.jwrite(H.CONFIG / "prepare_audit.json", audit)
    print(json.dumps(audit, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
