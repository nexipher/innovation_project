#!/usr/bin/env python3
"""§14.202 Stage0 prepare/verify frozen benchmark2000 for I FakeVLM eval.

Verifies frozen dataset hashes/images/anonymity/quotas and A-G/H sample_id
alignment; records official FakeVLM repo/FakeClue/config/model/processor
metadata; writes anonymous I batch manifests and config snapshots. Truth is
read only here for offline verification; manifests sent to the model contain
only sample_id/path/image_rel/batch/order with label=null."""
from __future__ import annotations
import collections, json, os, statistics, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import i_fakevlm_14202_common as I

OFFICIAL_REPO_FILES = [
    "scripts/eval.py", "scripts/eval.sh", "scripts/eval_vllm.py",
    "arguments.py", "utils.py", "datasets.py", "supported_models.py",
    "loaders/llava_1_5.py", "loaders/base.py",
    "collators/llava_1_5.py", "collators/chat_template_monkey_patch.py",
    "README.md", "requirements.txt",
]


def env_versions():
    code = (
        "import json,sys\n"
        "out={'python':sys.version.split()[0]}\n"
        "for mod in ['torch','transformers','accelerate','timm','PIL','numpy','safetensors','tokenizers','flash_attn','ninja']:\n"
        "    try:\n"
        "        m=__import__(mod)\n"
        "        out[mod]=getattr(m,'__version__',None) or 'installed'\n"
        "    except Exception as e:\n"
        "        out[mod]='IMPORT_ERROR: '+type(e).__name__+':'+str(e)[:120]\n"
        "print(json.dumps(out))\n"
    )
    try:
        r = subprocess.check_output([str(I.ENV_PYTHON), "-c", code], text=True, timeout=120,
                                    env={**os.environ, "HF_HUB_OFFLINE": "1"})
        return json.loads(r.strip().splitlines()[-1])
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}


def main():
    I.ensure_dirs()
    (I.MANIFESTS / "batches").mkdir(parents=True, exist_ok=True)
    (I.CONFIG / "official_question.txt").write_text(I.OFFICIAL_QUESTION, encoding="utf-8")
    errors = []
    frozen = {}
    for rel, expected in I.FROZEN_HASHES.items():
        p = I.DATA / rel
        actual = I.sha256_file(p) if p.exists() else None
        ok = actual == expected
        frozen[rel] = {"expected": expected, "actual": actual, "ok": ok,
                       "bytes": p.stat().st_size if p.exists() else None}
        if not ok:
            errors.append(f"frozen_hash_mismatch:{rel}")
    inputs = I.jload(I.DATA / "inputs.json", [])
    truth_rows = I.jload(I.DATA / "truth.json", [])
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
        p = I.DATA / x["image"]
        if not p.exists():
            errors.append(f"image_missing:{sid}"); continue
        sh = I.sha256_file(p)
        if sh != t.get("final_image_sha256"):
            errors.append(f"image_sha_mismatch:{sid}")
        if sid != sh[:20]:
            errors.append(f"sample_id_not_sha_prefix:{sid}:{sh[:20]}")
        sha_rows.append({"sample_id": sid, "image": x["image"], "batch": b, "order": o,
                         "file_sha256": sh, "truth_final_image_sha256": t.get("final_image_sha256"),
                         "sha_ok": sh == t.get("final_image_sha256") and sid == sh[:20]})
    for b in range(1, 101):
        xs = batches.get(b, [])
        orders = sorted(int(x["order"]) for x in xs)
        if len(xs) != 20 or orders != list(range(1, 21)):
            errors.append(f"batch_error:{b}:n={len(xs)}:orders={orders[:3]}...")
        payload = {"schema": "benchmark2000_i_batch_14202/1", "batch": b,
                   "n_samples": len(xs),
                   "samples": [{"sample_id": x["sample_id"],
                                "path": str((I.DATA / x["image"]).resolve()),
                                "image_rel": x["image"], "batch": b, "order": int(x["order"]),
                                "label": None} for x in sorted(xs, key=lambda z: int(z["order"]))]}
        I.jwrite(I.MANIFESTS / "batches" / f"i_batch{b:03d}.json", payload)
    all_samples = [s for b in range(1, 101)
                   for s in (I.jload(I.MANIFESTS / "batches" / f"i_batch{b:03d}.json", {}).get("samples") or [])]
    I.jwrite(I.MANIFESTS / "i_samples_2000_anonymous.json",
             {"schema": "benchmark2000_i_samples_14202/1", "n_samples": len(all_samples),
              "note": "anonymous model inputs only: sample_id/path/image_rel/batch/order; label=null",
              "samples": all_samples})
    I.jwrite(I.MANIFESTS / "i_batch_index.json",
             {"schema": "benchmark2000_i_batch_index_14202/1", "batches": [
                 {"batch": b, "n_samples": 20, "path": str(I.batch_manifest_path(b))} for b in range(1, 101)]})
    I.jwrite(I.CONFIG / "images_sha_verified.json",
             {"schema": "benchmark2000_i_image_sha_14202/1", "n": len(sha_rows),
              "all_ok": all(r["sha_ok"] for r in sha_rows) and len(sha_rows) == 2000,
              "rows": sha_rows})
    cnt_overall = collections.Counter(t.get("label") for t in truth_rows)
    cnt_local = collections.Counter(t.get("local") for t in truth_rows)
    cnt_group = collections.Counter(t.get("truth_group") for t in truth_rows)
    cnt_mod = collections.Counter(t.get("module") for t in truth_rows)
    cnt_ds = collections.Counter(t.get("dataset") for t in truth_rows)
    if cnt_overall != {"Real": 800, "Fake": 1200}: errors.append(f"overall_dist:{cnt_overall}")
    if cnt_local != {"Not tampered": 1200, "Tampered": 800}: errors.append(f"local_dist:{cnt_local}")
    if cnt_group != {"R": 800, "G": 400, "T": 650, "E": 150}: errors.append(f"group_dist:{cnt_group}")
    # existing A-G + H sample id alignment
    existing_wide = I.jload(I.AG_ANALYSIS / "per_image_wide.json", [])
    existing_ids = {r["sample_id"] for r in existing_wide}
    if existing_ids != {x["sample_id"] for x in inputs}:
        errors.append(f"existing_AG_sample_ids_mismatch n={len(existing_ids)}")
    h_ids = {r["sample_id"] for r in I.jload(I.H_ANALYSIS / "per_image_comparison.json", [])}
    if h_ids != {x["sample_id"] for x in inputs}:
        errors.append(f"existing_H_sample_ids_mismatch n={len(h_ids)}")
    # runtime code drift vs formal Base
    try:
        diff = os.popen(f"cd {I.ROOT} && git diff --name-only {I.BASE_RUNTIME_COMMIT} -- main.py config.py mllm experts state_machine utils").read().strip()
    except Exception as exc:
        diff = f"error:{exc}"
    if diff:
        errors.append(f"runtime_code_drift:{diff[:200]}")

    # official repo hashes / FakeClue test.json verification
    repo_hashes = {}
    for rel in OFFICIAL_REPO_FILES:
        p = I.OFFICIAL_REPO / rel
        if not p.exists():
            errors.append(f"official_repo_file_missing:{rel}")
            repo_hashes[rel] = {"exists": False}
        else:
            repo_hashes[rel] = {"exists": True, "bytes": p.stat().st_size, "sha256": I.sha256_file(p)}
    I.jwrite(I.CONFIG / "official_repo_hashes.json", {
        "schema": "benchmark2000_i_official_repo_14202/1", "checked_at": I.ts(),
        "repo_url": "https://github.com/opendatalab/FakeVLM",
        "repo_default_branch": "main",
        "github_api_tree_sha": I.OFFICIAL_REPO_TREE_SHA,
        "note": "raw GitHub API/raw.githubusercontent fetch; git clone timed out on box; files tracked individually",
        "files": repo_hashes,
    })
    fakeclue_path = I.OFFICIAL_REPO / "fakeclue/test.json"
    fakeclue_meta = {
        "schema": "benchmark2000_i_fakeclue_test_14202/1", "checked_at": I.ts(),
        "dataset": "lingcco/FakeClue", "revision": I.FAKECLUE_REVISION,
        "path": "data_json/test.json",
        "expected_sha256": I.FAKECLUE_TEST_SHA256,
    }
    if fakeclue_path.exists():
        sh = I.sha256_file(fakeclue_path)
        d = I.jload(fakeclue_path, [])
        first_users = collections.Counter((x.get("conversations") or [{}])[0].get("value") for x in d)
        roles = collections.Counter(tuple(c.get("from") for c in (x.get("conversations") or [])) for x in d)
        fakeclue_meta.update({
            "exists": True, "bytes": fakeclue_path.stat().st_size, "sha256": sh,
            "sha_ok": sh == I.FAKECLUE_TEST_SHA256, "n_items": len(d),
            "labels": dict(collections.Counter(x.get("label") for x in d)),
            "cate_counts": dict(collections.Counter(x.get("cate") for x in d)),
            "conversation_roles": {str(k): v for k, v in roles.items()},
            "first_user_values": {k: v for k, v in first_users.items()},
            "all_first_user_exact_official_question": (
                len(first_users) == 1 and I.OFFICIAL_QUESTION in first_users and first_users[I.OFFICIAL_QUESTION] == len(d)),
            "single_turn_human_gpt_only": list(roles.keys()) == [("human", "gpt")],
            "example_keys": sorted(d[0].keys()) if d else [],
            "example": {k: (v if k != "conversations" else [
                {"from": c.get("from"), "value": c.get("value")} for c in v[:2]]) for k, v in d[0].items()} if d else None,
        })
        if sh != I.FAKECLUE_TEST_SHA256:
            errors.append("fakeclue_test_sha_mismatch")
        if not fakeclue_meta["all_first_user_exact_official_question"]:
            errors.append("fakeclue_first_user_question_mismatch")
        if not fakeclue_meta["single_turn_human_gpt_only"]:
            errors.append("fakeclue_conversation_shape_mismatch")
    else:
        fakeclue_meta["exists"] = False
        errors.append("fakeclue_test_json_missing")
    I.jwrite(I.CONFIG / "fakeclue_test_meta.json", fakeclue_meta)

    # model/processor metadata + sha256
    model_files = {}
    for p in sorted(I.MODEL_PATH.iterdir()):
        if p.is_file():
            model_files[p.name] = {"bytes": p.stat().st_size, "sha256": I.sha256_file(p)}
    processor_files = {}
    for p in sorted(I.PROCESSOR_PATH.iterdir()):
        if p.is_file():
            processor_files[p.name] = {"bytes": p.stat().st_size, "sha256": I.sha256_file(p)}
    I.jwrite(I.CONFIG / "model_processor_file_hashes.json", {
        "schema": "benchmark2000_i_model_processor_14202/1", "checked_at": I.ts(),
        "model": {"id": I.MODEL_ID, "revision": I.MODEL_REVISION, "path": str(I.MODEL_PATH),
                  "files": model_files},
        "processor": {"id": I.PROCESSOR_ID, "revision": I.PROCESSOR_REVISION,
                      "path": str(I.PROCESSOR_PATH), "files": processor_files},
        "external_gpu_verify": {
            "status": I.jload(I.EXTERNAL / "status.json", {}),
            "gpu_verify_py_sha256": I.sha256_file(I.EXTERNAL / "gpu_verify.py"),
            "gpu_verify_log_sha256": I.sha256_file(I.EXTERNAL / "gpu_verify.log"),
            "gpu_verify_jsonl_sha256": I.sha256_file(I.EXTERNAL / "gpu_verify.jsonl"),
            "gpu_verify_note": "prior gpu_verify used SDPA; current §14.202 formal run must use verified FlashAttention-2 after isolated build",
        },
    })
    # snapshot lightweight configs into config/ (not weights)
    import shutil
    snap = I.CONFIG / "snapshots"; snap.mkdir(parents=True, exist_ok=True)
    for name in ("config.json", "generation_config.json", "preprocessor_config.json",
                 "processor_config.json", "tokenizer_config.json", "tokenizer.json", "special_tokens_map.json"):
        p = I.MODEL_PATH / name
        if p.exists():
            shutil.copy2(p, snap / f"model__{name}")
    for name in ("config.json", "preprocessor_config.json", "tokenizer_config.json",
                 "tokenizer.json", "special_tokens_map.json", "added_tokens.json"):
        p = I.PROCESSOR_PATH / name
        if p.exists():
            shutil.copy2(p, snap / f"processor__{name}")

    # protocol/config snapshots
    protocol = {
        "schema": "benchmark2000_i_protocol_14202/1", "created_at": I.ts(),
        "official_question": I.OFFICIAL_QUESTION,
        "official_question_sha256": I.OFFICIAL_QUESTION_SHA256,
        "official_question_sha16": I.OFFICIAL_QUESTION_SHA16,
        "question_file": "config/official_question.txt",
        "question_rule": "verbatim official prompt; no system prompt/chat template/explanation or output-format constraints added",
        "official_reference": {
            "repo": "https://github.com/opendatalab/FakeVLM",
            "scripts_eval_sh": "python scripts/eval.py --model_path ... --val_batch_size 16 --workers 16 --output_path ... --test_json_file ... --data_base_test ...",
            "scripts_eval_py_label_logic": "response = decode(output[i], skip_special_tokens=True).split('?')[-1]; 'real' in response.split('.')[0].lower() -> pred=1(Real); elif 'fake' in ... -> pred=0(Fake); else second sentence real/fake; else official random.choice([0,1]) REPLACED by UNPARSEABLE",
            "fakeclue_test_json": "5000 items, all conversations[0].value == official question; human->gpt single assistant turn; labels 0=Fake/1=Real",
        },
        "model": {
            "class": "LlavaForConditionalGeneration", "model_id": I.MODEL_ID,
            "revision": I.MODEL_REVISION, "path": str(I.MODEL_PATH),
            "processor_id": I.PROCESSOR_ID, "processor_revision": I.PROCESSOR_REVISION,
            "processor_path": str(I.PROCESSOR_PATH),
            "dtype": "bfloat16", "low_cpu_mem_usage": True,
            "attention": "flash_attention_2", "official_arg": "use_flash_attention_2=True",
            "local_equivalent_args": "attn_implementation='flash_attention_2' (transformers 5.x API; verified effective model.config._attn_implementation='flash_attention_2' and flash_attn import)",
            "revision_arg_note": "local model/processor already pinned at required HF revisions; loaded local_files_only offline",
            "confidence": False, "eval": True,
        },
        "inference": {
            "official_eval_script": "scripts/eval.py",
            "official_eval_sh": "scripts/eval.sh",
            "padding": "max_length", "max_length": 1024, "truncation": True,
            "max_new_tokens": 256,
            "generation_config": "model/generation_config.json (no do_sample; greedy default)",
            "val_batch_size": 16, "workers": 16, "shuffle": False, "pin_memory": True,
            "per_frozen_batch_segments": [16, 4],
            "per_frozen_batch_note": "each frozen 20-image batch run as 16+4 segments as required; DataLoader num_workers=16 per frozen batch",
            "prompt_used_for_every_image": I.OFFICIAL_QUESTION,
            "image_loading": "PIL.Image.open(path) as official eval.py; all 2000 frozen images verified RGB, processor do_convert_rgb=true",
            "system_prompt": None, "chat_template": None, "history": 0,
        },
        "decoding_records": {
            "full_decode": "processor.decode(output[i], skip_special_tokens=True) on full sequence",
            "official_response": "full_decode.split('?')[-1] exact",
            "generated_text": "processor.decode(generated_ids, skip_special_tokens=True) on generated segment only",
            "saved_fields": ["full_decode", "response_official", "generated_text",
                             "generated_token_ids", "non_pad_token_count", "text_token_count",
                             "eos_token_generated", "reached_max_new_tokens_256",
                             "generation_finish_reason", "elapsed_batch_s", "elapsed_allocated_per_image_s",
                             "image/prompt input sha256", "peak_vram"],
        },
        "parser": {
            "version": "i_fakevlm_official_parser_no_random_v1_20261229",
            "reproduce_official_eval_py": True,
            "random_guess_fallback_removed": True,
            "unparseable_label": I.UNPARSEABLE,
            "unparseable_in_formal_denominator": True,
            "sensitivity_parser": {
                "version": "i_whole_word_generated_only_sens_v1_20261229",
                "input": "generated_text only (no prompt/question text)",
                "regex": "(?<![A-Za-z])(real|fake)(?![A-Za-z]) case-insensitive",
                "rule": "first sentence (before first '.'): one word type -> that; both -> earliest occurrence; none -> search whole generated text, earliest occurrence; none -> UNPARSEABLE",
                "retain_all_disagreement_raw_texts": True,
            },
        },
        "outcome_categories": {
            "normal_classification_and_explanation": "official label Real/Fake and explanation_present (substantive text >=3 alnum/CJK chars after stripping leading label sentence/phrase)",
            "label_only": "official label Real/Fake and no substantive explanation remainder (trailing stray abnormal chars alone count as label_only)",
            "unparseable": "official parser yields UNPARSEABLE (no random guess)",
            "inference_failure": "generation/inference exception or empty record",
            "overlap_diagnostics": ["abnormal_char_flag (non-ASCII char outside safe punctuation or control char; e.g. Cyrillic U+042A)",
                                    "repetition_flag (8-gram repeated >=3 or same-char run >=12 or long phrase repeated 3x)",
                                    "reached_256_limit (generation ended by max_new_tokens=256 without EOS)",
                                    "inference_failure"],
        },
        "formal_metric_protocol": {
            "denominator": 2000,
            "overall_mapping": {"R": "Real", "G/T/E": "Fake"},
            "predicted_labels": ["Real", "Fake", I.UNPARSEABLE],
            "unparseable_rule": "UNPARSEABLE stays in formal denominator as incorrect/formal failure; not scored as Real/Fake predicted class; separate unparseable/SF counts reported; no abstain option exists for FakeVLM",
            "real_fp": "truth Real predicted Fake (Real FP as in prior groups); Fake recall = Fake TP / 1200 truth Fake",
            "macro_f1": "unrounded F1 Real/Fake average; handled None for empty subsets in breakdowns",
            "explanation_rate": "normal_classification_and_explanation / 2000; also among accepted labels",
            "localization": "N/A: FakeVLM evaluated only at image-level forgery/explanation; no local labels/localization assigned",
            "analysis_reuse": "A-G and H existing per-image results reused unchanged; no rerun",
        },
    }
    I.jwrite(I.CONFIG / "protocol_i.json", protocol)
    I.jwrite(I.CONFIG / "i_config.json", {
        "schema": "benchmark2000_i_config_14202/1", "created_at": I.ts(),
        "exp_dir": str(I.EXP), "official_question_sha256": I.OFFICIAL_QUESTION_SHA256,
        "model_id": I.MODEL_ID, "model_revision": I.MODEL_REVISION,
        "processor_id": I.PROCESSOR_ID, "processor_revision": I.PROCESSOR_REVISION,
        "env_python": str(I.ENV_PYTHON),
        "batch_size_frozen": 20, "segments": [16, 4], "batches": 100, "n_samples": 2000,
        "val_batch_size": 16, "workers": 16, "max_length": 1024,
        "max_new_tokens": 256, "dtype": "bfloat16", "attention": "flash_attention_2",
        "disk_min_free_gb": 8.0, "checkpoint_every_batches": 10,
        "question_unchanged_during_run": True,
    })
    env = {
        "timestamp": I.ts(), "git_head": I.git_cmd("rev-parse", "HEAD"),
        "git_branch": I.git_cmd("rev-parse", "--abbrev-ref", "HEAD"),
        "base_runtime_commit": I.BASE_RUNTIME_COMMIT, "main_commit": I.MAIN_COMMIT,
        "runtime_diff_vs_base": diff,
        "disk_df": os.popen("df -h /root/autodl-tmp").read().strip(),
        "gpu": os.popen("nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv,noheader 2>/dev/null").read().strip(),
        "env_versions": env_versions(),
        "cgroup_memory_max": open("/sys/fs/cgroup/memory.max").read().strip() if os.path.exists("/sys/fs/cgroup/memory.max") else None,
        "memory_events": open("/sys/fs/cgroup/memory.events").read().strip() if os.path.exists("/sys/fs/cgroup/memory.events") else None,
        "external_fakevlm_path": str(I.EXTERNAL),
        "external_fakeshield_touched": False,
    }
    I.jwrite(I.CONFIG / "environment_i.json", env)
    I.jwrite(I.CONFIG / "frozen_verified_hashes.json", {
        "schema": "benchmark2000_i_frozen_14202/1", "checked_at": I.ts(),
        "files": frozen, "images_checked": len(sha_rows),
        "images_all_ok": all(r["sha_ok"] for r in sha_rows),
        "inputs_anonymous": input_keys == {"sample_id", "image", "batch", "order"},
        "truth_counts": {"overall": dict(cnt_overall), "local": dict(cnt_local),
                         "truth_group": dict(cnt_group), "module": dict(cnt_mod),
                         "datasets": dict(cnt_ds)},
    })
    audit = {
        "schema": "benchmark2000_i_prepare_14202/1", "created_at": I.ts(),
        "ok": not errors, "n_errors": len(errors), "errors": errors[:100],
        "n_inputs": len(inputs), "n_truth": len(truth_rows), "n_batches": len(batches),
        "n_anonymous_samples": len(all_samples),
        "existing_AG_sample_ids_n": len(existing_ids),
        "existing_H_sample_ids_n": len(h_ids),
        "question_sha16": I.OFFICIAL_QUESTION_SHA16,
        "question_sha256": I.OFFICIAL_QUESTION_SHA256,
        "fakeclue_test_ok": bool(fakeclue_meta.get("sha_ok") and fakeclue_meta.get("all_first_user_exact_official_question")),
    }
    I.jwrite(I.CONFIG / "prepare_audit.json", audit)
    print(json.dumps(audit, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
