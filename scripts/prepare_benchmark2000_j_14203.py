#!/usr/bin/env python3
"""§14.203 Stage0 prepare/verify frozen benchmark2000 + deployed FakeShield env.

Verifies frozen data hashes/images/quotas/anonymity/A-I alignment; verifies all
26 FakeShield weight/CLIP files; records official code vs compatibility copies,
hashes, lightweight config/code snapshots, environment and protocol; writes
anonymous J batch manifests. Truth is read only here for offline verification;
manifests contain no truth/dataset fields."""
from __future__ import annotations
import collections, hashlib, json, os, shutil, subprocess, sys, tarfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J


def run_cmd(args, cwd=None, env=None, timeout=120):
    try:
        return subprocess.check_output(args, cwd=str(cwd) if cwd else None, env=env, text=True,
                                       stderr=subprocess.STDOUT, timeout=timeout).strip()
    except Exception as exc:  # noqa: BLE001
        return f"ERROR:{type(exc).__name__}:{exc}"


def verify_weight_manifest(folder, manifest_name):
    rows = J.jload(J.FS / manifest_name, [])
    out = []; errors = []
    for x in rows:
        p = J.FS / folder / x["name"]
        if not p.exists():
            errors.append(f"missing:{folder}/{x['name']}"); continue
        size_ok = p.stat().st_size == x["size"]
        h = hashlib.sha256()
        with open(p, "rb") as fh:
            for ch in iter(lambda: fh.read(1 << 20), b""):
                h.update(ch)
        actual = h.hexdigest()
        if len(x["sha"]) == 40:
            # manifest sha is git blob sha1 for small files (HF metadata)
            b = p.read_bytes()
            actual_blob = hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
            ok = actual_blob == x["sha"]
            actual_record = actual_blob; kind = "git_blob_sha1"
        else:
            ok = actual == x["sha"]; actual_record = actual; kind = "sha256"
        if not size_ok or not ok:
            errors.append(f"mismatch:{folder}/{x['name']}:size={size_ok}:hash={ok}")
        out.append({"path": f"{folder}/{x['name']}", "size": p.stat().st_size,
                    "expected_size": x["size"], "expected": x["sha"], "actual": actual_record,
                    "hash_kind": kind, "ok": bool(size_ok and ok), "repo": x.get("repo"), "rev": x.get("rev")})
    return out, errors


def main():
    J.ensure_dirs()
    (J.MANIFESTS / "batches").mkdir(parents=True, exist_ok=True)
    errors = []
    # ---- frozen data ----
    frozen = {}
    for rel, expected in J.FROZEN_HASHES.items():
        p = J.DATA / rel
        actual = J.sha256_file(p) if p.exists() else None
        ok = actual == expected
        frozen[rel] = {"expected": expected, "actual": actual, "ok": ok,
                       "bytes": p.stat().st_size if p.exists() else None}
        if not ok: errors.append(f"frozen_hash_mismatch:{rel}")
    inputs = J.jload(J.DATA / "inputs.json", [])
    truth_rows = J.jload(J.DATA / "truth.json", [])
    truth = {t["sample_id"]: t for t in truth_rows}
    if len(inputs) != 2000 or len(truth) != 2000 or len({x["sample_id"] for x in inputs}) != 2000:
        errors.append(f"count_error inputs={len(inputs)} truth={len(truth)}")
    input_keys = set()
    for x in inputs: input_keys |= set(x.keys())
    if input_keys != {"sample_id", "image", "batch", "order"}:
        errors.append(f"inputs_not_anonymous:{sorted(input_keys)}")
    batches = collections.defaultdict(list); sha_rows = []
    # global index in frozen input order
    sid_to_global = {}
    for gi, x in enumerate(inputs):
        sid = x["sample_id"]; b = int(x["batch"]); o = int(x["order"])
        batches[b].append(x); sid_to_global[sid] = gi
        if sid not in truth:
            errors.append(f"truth_missing:{sid}"); continue
        t = truth[sid]
        if t.get("image") != x["image"] or int(t.get("batch")) != b or int(t.get("order")) != o:
            errors.append(f"input_truth_align:{sid}")
        p = J.DATA / x["image"]
        if not p.exists():
            errors.append(f"image_missing:{sid}"); continue
        sh = J.sha256_file(p)
        if sh != t.get("final_image_sha256"): errors.append(f"image_sha_mismatch:{sid}")
        if sid != sh[:20]: errors.append(f"sample_id_not_sha_prefix:{sid}:{sh[:20]}")
        sha_rows.append({"sample_id": sid, "image": x["image"], "batch": b, "order": o,
                         "file_sha256": sh, "truth_final_image_sha256": t.get("final_image_sha256"),
                         "sha_ok": sh == t.get("final_image_sha256") and sid == sh[:20]})
    for b in range(1, 101):
        xs = batches.get(b, [])
        orders = sorted(int(x["order"]) for x in xs)
        if len(xs) != 20 or orders != list(range(1, 21)):
            errors.append(f"batch_error:{b}:n={len(xs)}:orders={orders[:3]}...")
        payload = {"schema": "benchmark2000_j_batch_14203/1", "batch": b, "n_samples": len(xs),
                   "samples": [{"sample_id": x["sample_id"], "global_index": sid_to_global[x["sample_id"]],
                                "path": str((J.DATA / x["image"]).resolve()),
                                "image_rel": x["image"], "batch": b, "order": int(x["order"]),
                                "label": None} for x in sorted(xs, key=lambda z: int(z["order"]))]}
        J.jwrite(J.MANIFESTS / "batches" / f"j_batch{b:03d}.json", payload)
    all_samples = [s for b in range(1, 101)
                   for s in (J.jload(J.MANIFESTS / "batches" / f"j_batch{b:03d}.json", {}).get("samples") or [])]
    J.jwrite(J.MANIFESTS / "j_samples_2000_anonymous.json",
             {"schema": "benchmark2000_j_samples_14203/1", "n_samples": len(all_samples),
              "note": "anonymous model inputs only: sample_id/global_index/path/image_rel/batch/order; label=null",
              "samples": all_samples})
    J.jwrite(J.MANIFESTS / "j_batch_index.json",
             {"schema": "benchmark2000_j_batch_index_14203/1",
              "batches": [{"batch": b, "n_samples": 20, "path": str(J.batch_manifest_path(b))} for b in range(1, 101)]})
    J.jwrite(J.CONFIG / "images_sha_verified.json",
             {"schema": "benchmark2000_j_image_sha_14203/1", "n": len(sha_rows),
              "all_ok": all(r["sha_ok"] for r in sha_rows) and len(sha_rows) == 2000, "rows": sha_rows})
    cnt_overall = collections.Counter(t.get("label") for t in truth_rows)
    cnt_local = collections.Counter(t.get("local") for t in truth_rows)
    cnt_group = collections.Counter(t.get("truth_group") for t in truth_rows)
    cnt_mod = collections.Counter(t.get("module") for t in truth_rows)
    cnt_ds = collections.Counter(t.get("dataset") for t in truth_rows)
    if cnt_overall != {"Real": 800, "Fake": 1200}: errors.append(f"overall_dist:{cnt_overall}")
    if cnt_local != {"Not tampered": 1200, "Tampered": 800}: errors.append(f"local_dist:{cnt_local}")
    if cnt_group != {"R": 800, "G": 400, "T": 650, "E": 150}: errors.append(f"group_dist:{cnt_group}")
    # A-I alignment
    i_rows = J.jload(J.I_ANALYSIS / "per_image_comparison.json", []) or []
    i_ids = {r["sample_id"] for r in i_rows}
    if len(i_rows) != 2000 or i_ids != {x["sample_id"] for x in inputs}:
        errors.append(f"existing_AI_sample_ids_mismatch n={len(i_ids)}")
    h_rows_ids = {r["sample_id"] for r in (J.jload(J.H_ANALYSIS / "per_image_comparison.json", []) or [])}
    if h_rows_ids != {x["sample_id"] for x in inputs}:
        errors.append(f"existing_H_sample_ids_mismatch n={len(h_rows_ids)}")
    try:
        diff_runtime = os.popen(f"cd {J.ROOT} && git diff --name-only {J.BASE_RUNTIME_COMMIT} -- main.py config.py mllm experts state_machine utils").read().strip()
    except Exception as exc:
        diff_runtime = f"error:{exc}"
    if diff_runtime: errors.append(f"runtime_code_drift:{diff_runtime[:200]}")

    # ---- verify weights + clip ----
    weights_checked, w_err = verify_weight_manifest("weights", "manifest.json")
    clip_checked, c_err = verify_weight_manifest("clip", "clip.json")
    errors.extend(w_err + c_err)
    J.jwrite(J.CONFIG / "model_weight_verification.json", {
        "schema": "benchmark2000_j_weight_verify_14203/1", "checked_at": J.ts(),
        "fs_root": str(J.FS), "weights_repo": J.WEIGHT_REPO, "weights_rev": J.WEIGHT_REV,
        "clip_repo": J.CLIP_REPO, "clip_rev": J.CLIP_REV,
        "weights_files_n": len(weights_checked), "weights_all_ok": all(x["ok"] for x in weights_checked),
        "clip_files_n": len(clip_checked), "clip_all_ok": all(x["ok"] for x in clip_checked),
        "total_files_n": len(weights_checked) + len(clip_checked),
        "all_ok": all(x["ok"] for x in weights_checked + clip_checked),
        "weights": weights_checked, "clip": clip_checked,
    })

    # ---- official repo integrity vs repo.tar.gz ----
    repo_tar = J.FS / "repo.tar.gz"
    tar_info = {"exists": repo_tar.exists(), "sha256": J.sha256_file(repo_tar) if repo_tar.exists() else None,
                "official_repo_commit": J.OFFICIAL_REPO_COMMIT, "files_checked": 0, "different": [], "missing": []}
    with tarfile.open(repo_tar, "r:gz") as tf:
        names = [m.name for m in tf.getmembers() if m.isfile()]
        prefix = names[0].split("/")[0] + "/" if names else ""
        for n in names:
            if not n.startswith(prefix): continue
            rel = n[len(prefix):]
            if rel.endswith(".pyc") or "/__pycache__/" in rel: continue
            p = J.FS_REPO / rel
            tar_info["files_checked"] += 1
            if not p.exists():
                tar_info["missing"].append(rel); continue
            if hashlib.sha256(tf.extractfile(n).read()).hexdigest() != J.sha256_file(p):
                tar_info["different"].append(rel)
    if tar_info["different"] or tar_info["missing"]:
        errors.append(f"official_repo_vs_tar_mismatch diff={len(tar_info['different'])} missing={len(tar_info['missing'])}")
    J.jwrite(J.CONFIG / "official_repo_verification.json", tar_info)

    # ---- code hashes + compatibility summary ----
    code_files = []
    for sub in ["DTE-FDM/llava", "MFLM/model", "MFLM/tools", "scripts", "playground/eval_jsonl.py"]:
        p = J.FS_REPO / sub
        if p.is_file():
            code_files.append(p)
        elif p.is_dir():
            code_files.extend([q for q in p.rglob("*") if q.is_file() and "__pycache__" not in q.parts and not q.name.endswith(".pyc")])
    for p in [J.FS_LOC / "test.py", J.FS / "prepare_loc.py", J.FS / "smoke_check.sh",
              J.FS / "DEPLOYMENT.md", J.FS_REPO / "README.md", J.FS_REPO / "scripts/test.sh"]:
        if p.exists(): code_files.append(p)
    code_hashes = {}
    for p in sorted(set(code_files)):
        try:
            key = str(p.relative_to(J.FS))
        except Exception:
            key = str(p)
        code_hashes[key] = {"bytes": p.stat().st_size, "sha256": J.sha256_file(p)}
    J.jwrite(J.CONFIG / "official_code_hashes.json", {
        "schema": "benchmark2000_j_code_hashes_14203/1", "checked_at": J.ts(),
        "official_repo_commit_declared": J.OFFICIAL_REPO_COMMIT,
        "repo_tar": tar_info, "files": code_hashes,
    })
    # compatibility copy diffs: smoke/loc vs MFLM original
    diff_list = []
    for sub in ["model", "tools"]:
        for p in (J.FS_REPO / "MFLM" / sub).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".pyc": continue
            rel = p.relative_to(J.FS_REPO / "MFLM"); q = J.FS_LOC / rel
            if not q.exists() or J.sha256_file(p) != J.sha256_file(q):
                diff_list.append(str(rel))
    if J.sha256_file(J.FS_REPO / "MFLM/test.py") != J.sha256_file(J.FS_LOC / "test.py"):
        diff_list.append("test.py")
    # capture textual diffs (small)
    compat_dir = J.CONFIG / "compat"; compat_dir.mkdir(parents=True, exist_ok=True)
    diff_cmd = run_cmd(["diff", "-u", str(J.FS_REPO / "MFLM/test.py"), str(J.FS_LOC / "test.py")])
    (compat_dir / "diff_MFLM_test_py_vs_smoke_loc_test_py.txt").write_text(diff_cmd + "\n", encoding="utf-8")
    diff_arch = run_cmd(["diff", "-u", str(J.FS_REPO / "MFLM/model/llava/llava_with_region_arch.py"),
                         str(J.FS_LOC / "model/llava/llava_with_region_arch.py")])
    (compat_dir / "diff_llava_with_region_arch.txt").write_text(diff_arch + "\n", encoding="utf-8")
    # copy small snapshots
    snap_dir = J.CONFIG / "snapshots"; snap_dir.mkdir(parents=True, exist_ok=True)
    snap_map = [
        (J.FS_WEIGHTS / "DTE-FDM/config.json", "DTE_FDM__config.json"),
        (J.FS_WEIGHTS / "DTE-FDM/generation_config.json", "DTE_FDM__generation_config.json"),
        (J.FS_WEIGHTS / "DTE-FDM/tokenizer_config.json", "DTE_FDM__tokenizer_config.json"),
        (J.FS_WEIGHTS / "DTE-FDM/special_tokens_map.json", "DTE_FDM__special_tokens_map.json"),
        (J.FS_WEIGHTS / "MFLM/config.json", "MFLM__config.json"),
        (J.FS_WEIGHTS / "MFLM/generation_config.json", "MFLM__generation_config.json"),
        (J.FS_WEIGHTS / "MFLM/tokenizer_config.json", "MFLM__tokenizer_config.json"),
        (J.FS_WEIGHTS / "MFLM/special_tokens_map.json", "MFLM__special_tokens_map.json"),
        (J.FS_WEIGHTS / "MFLM/added_tokens.json", "MFLM__added_tokens.json"),
        (J.FS_CLIP / "config.json", "CLIP__config.json"),
        (J.FS_CLIP / "preprocessor_config.json", "CLIP__preprocessor_config.json"),
        (J.FS_REPO / "DTE-FDM/llava/eval/model_vqa.py", "code__DTE_FDM_model_vqa.py"),
        (J.FS_REPO / "playground/eval_jsonl.py", "code__eval_jsonl.py"),
        (J.FS_REPO / "scripts/test.sh", "code__official_test.sh"),
        (J.FS_LOC / "test.py", "code__compat_smoke_loc_test.py"),
        (J.FS / "prepare_loc.py", "code__prepare_loc.py"),
        (J.FS / "smoke_check.sh", "code__smoke_check.sh"),
        (J.FS / "DEPLOYMENT.md", "code__DEPLOYMENT.md"),
    ]
    snap_files = {}
    for src, dst in snap_map:
        if src.exists():
            shutil.copy2(src, snap_dir / dst)
            snap_files[dst] = {"source": str(src), "bytes": src.stat().st_size, "sha256": J.sha256_file(src)}
        else:
            errors.append(f"snapshot_source_missing:{src}")
    # compatibility evidence from code text
    loc_test_txt = (J.FS_LOC / "test.py").read_text(encoding="utf-8")
    arch_txt = (J.FS_LOC / "model/llava/llava_with_region_arch.py").read_text(encoding="utf-8")
    compat_checks = {
        "smoke_loc_test_sha256": J.sha256_file(J.FS_LOC / "test.py"),
        "original_mflm_test_sha256": J.sha256_file(J.FS_REPO / "MFLM/test.py"),
        "smoke_loc_arch_sha256": J.sha256_file(J.FS_LOC / "model/llava/llava_with_region_arch.py"),
        "original_mflm_arch_sha256": J.sha256_file(J.FS_REPO / "MFLM/model/llava/llava_with_region_arch.py"),
        "modified_files_vs_original_mflm": sorted(diff_list),
        "gradio_import_removed": "import gradio" not in loc_test_txt,
        "random_seed_0_added": "random.seed(0)" in loc_test_txt,
        "png_lossless_suffix_added": 'filename+".png"' in loc_test_txt,
        "no_seg_print_added": 'print("NO_SEG")' in loc_test_txt,
        "assert_bboxes_none_added": "assert bboxes is None" in loc_test_txt,
        "region_encoder_set_none": "self.region_encoder = None" in arch_txt,
        "region_encoder_call_raises_no_box_only": 'raise RuntimeError("no-box inference only")' in arch_txt,
        "official_test_py_uses_region_encoder_only_if_bboxes_nonempty": "if len(bbox_img) > 0:" in loc_test_txt,
        "no_bbox_passed_in_cli": "'boxes': []" in loc_test_txt,
        "vendored_transformers_dir_exists": (J.FS_LOC / "transformers").is_dir(),
        "vendored_transformers_version": "4.28.0 (recorded via env_versions.mflm_vendored)",
        "torch_force_weights_only_load_env_in_smoke": "TORCH_FORCE_WEIGHTS_ONLY_LOAD=1" in (J.FS / "smoke_check.sh").read_text(encoding="utf-8"),
        "no_box_path_impact_assessment": "For bboxes=None (all formal 2000 samples), llava_with_region_arch sets mlvl_reg_features=[None,...]; region_encoder is never called; raise guard only triggers if bboxes is non-empty. Gradio UI import removed; tokenizer compatibility constraint relaxed to <0.16 for installed tokenizers 0.15.2; PNG suffix added for lossless mask save; random.seed(0) added in smoke copy. Model inference path otherwise unchanged.",
    }
    J.jwrite(J.CONFIG / "compat_summary.json", {
        "schema": "benchmark2000_j_compat_summary_14203/1", "checked_at": J.ts(),
        "modified_or_added_compat_files": diff_list, "checks": compat_checks,
        "compat_snapshot_files": snap_files,
    })

    # ---- environment versions ----
    env_py = str(J.FS_PY)
    env_code = (
        "import sys,json,torch,cv2,PIL,numpy,transformers,tokenizers,accelerate,shortuuid\n"
        "o={'python':sys.version.split()[0],'torch':torch.__version__,'torch_cuda':torch.version.cuda,"
        "'cuda_available':bool(torch.cuda.is_available()),'transformers':transformers.__version__,"
        "'transformers_file':transformers.__file__,'tokenizers':tokenizers.__version__,"
        "'cv2':cv2.__version__,'PIL':PIL.__version__,'numpy':numpy.__version__,"
        "'accelerate':accelerate.__version__,'shortuuid':shortuuid.__version__}\n"
        "print(json.dumps(o))\n"
    )
    env_versions = {}
    try:
        r = subprocess.check_output([env_py, "-c", env_code], text=True, timeout=120,
                                    cwd=str(J.FS_REPO), env={**os.environ, "HF_HUB_OFFLINE": "1",
                                                             "TRANSFORMERS_OFFLINE": "1", "PYTHONNOUSERSITE": "1"})
        env_versions = json.loads(r.strip().splitlines()[-1])
    except Exception as exc:
        errors.append(f"env_version_check_failed:{exc}")
    # MFLM vendored transformers version (cwd FakeShield-main, PYTHONPATH smoke/loc)
    mflm_vendor = {}
    try:
        ev = {**os.environ, "PYTHONPATH": str(J.FS_LOC), "HF_HUB_OFFLINE": "1",
              "TRANSFORMERS_OFFLINE": "1", "TORCH_FORCE_WEIGHTS_ONLY_LOAD": "1", "PYTHONNOUSERSITE": "1"}
        r2 = subprocess.check_output([env_py, "-c",
                                     "import json,transformers,tokenizers;print(json.dumps({'transformers':transformers.__version__,'transformers_file':transformers.__file__,'tokenizers':tokenizers.__version__}))"],
                                     cwd=str(J.FS_REPO), env=ev, text=True, timeout=120, stderr=subprocess.STDOUT)
        mflm_vendor = json.loads(r2.strip().splitlines()[-1])
    except Exception as exc:
        errors.append(f"mflm_vendor_version_check_failed:{exc}")
    env_versions["mflm_vendored"] = mflm_vendor
    environment = {
        "timestamp": J.ts(), "git_head": J.git_cmd("rev-parse", "HEAD"),
        "git_branch": J.git_cmd("rev-parse", "--abbrev-ref", "HEAD"),
        "base_runtime_commit": J.BASE_RUNTIME_COMMIT, "main_commit": J.MAIN_COMMIT,
        "start_head": J.START_HEAD, "runtime_diff_vs_base": diff_runtime,
        "disk_df": os.popen("df -h /root/autodl-tmp").read().strip(),
        "gpu": os.popen("nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version --format=csv,noheader 2>/dev/null").read().strip(),
        "env_python": env_py, "env_versions": env_versions,
        "weights_manifest_summary": {k: J.jload(J.CONFIG / "model_weight_verification.json", {}).get(k)
                                      for k in ("total_files_n", "all_ok", "weights_files_n", "clip_files_n")},
        "official_repo_tar_summary": tar_info,
        "cgroup_memory_max": open("/sys/fs/cgroup/memory.max").read().strip() if os.path.exists("/sys/fs/cgroup/memory.max") else None,
        "memory_events": open("/sys/fs/cgroup/memory.events").read().strip() if os.path.exists("/sys/fs/cgroup/memory.events") else None,
        "external_fakeshield_root": str(J.FS),
        "external_fakeshield_read_only_reuse": True,
        "note": "runtime312 is verified GPU env; Python3.9 env NOT used; official repo files unchanged vs repo.tar.gz; only smoke/loc compatibility copy for MFLM no-box path",
    }
    J.jwrite(J.CONFIG / "environment_j.json", environment)

    # ---- protocol/config ----
    protocol = {
        "schema": "benchmark2000_j_protocol_14203/1", "created_at": J.ts(),
        "official_repo_commit": J.OFFICIAL_REPO_COMMIT,
        "official_repo_verification": tar_info,
        "weights_repo": J.WEIGHT_REPO, "weights_rev": J.WEIGHT_REV,
        "clip_repo": J.CLIP_REPO, "clip_rev": J.CLIP_REV,
        "env_python": env_py, "env_versions": env_versions,
        "official_question": {
            "dte_ps_text": J.DTE_PS_TEXT, "dte_ps_text_sha256": J.sha256_text(J.DTE_PS_TEXT),
            "source": "FakeShield-main/playground/eval_jsonl.py ps_text verbatim",
            "dtg_prefixes": {str(k): v for k, v in J.DTG_PREFIX.items()},
            "dtg_class_names": {str(k): v for k, v in J.DTG_CLASS_NAMES.items()},
            "dtg_model": "torchvision resnet50(pretrained=False) 3-class DTG.pth, transform Resize(256)/CenterCrop(224)/ToTensor/ImageNet norm; official predict()",
            "dtg_automatic": True, "dataset_editing_does_not_set_domain": True,
        },
        "dte_fdm": {
            **J.DTE_CONFIG_OFFICIAL,
            "loading": "load_pretrained_model(model_path, None, 'llava-v1.5-13b') fp16 device_map=auto; official DTG + model_vqa.generate",
            "seed_scheme": "sample_seed = DTE_SEED_BASE(14203) + global_index (frozen inputs order 0..1999); torch.manual_seed(seed) before every generate; record seed; resumable/reproducible",
            "save_fields": ["actual question after DTG prefix", "DTG label/scores/probs", "raw answer",
                            "raw token ids/count/eos/truncated", "parsed tamper status/rule/span",
                            "explanation proxy fields", "route/skip analysis", "elapsed", "GPU peak"],
        },
        "mflm": {
            **J.MFLM_CONFIG_OFFICIAL,
            "loading": "cwd FakeShield-main; PYTHONPATH=smoke/loc (vendored transformers 4.28.0/tokenizers0.15.2); tokenizer use_fast=False; GLaMMForCausalLM bf16 low_cpu_mem_usage; CLIP vision tower local openai symlink to ../clip",
            "seed_scheme": "question_seed = LOC_QUESTION_SEED_BASE(14203) + global_index; random.seed(seed) before random.choice(EXPLANATORY_QUESTION_LIST); record question and seed; deterministic/resumable",
            "official_skip_rule": "skip if exact substring 'has not been tampered with' in DTE raw output; do not silently alter official behavior; analyze natural-language expression vs route mismatches",
            "statuses": ["skipped_official_not_tampered", "valid_nonempty_mask", "empty_mask",
                         "no_seg_no_valid_seg", "localization_inference_failed", "postprocess_failed"],
            "mask_format": "lossless PNG L mode 0/255 at original image size; official prepare_mask postprocessing (no custom threshold changes)",
            "compat_note": "smoke/loc copy from MFLM: removed gradio import, random.seed added, PNG suffix added, NO_SEG print added, assert bboxes None; llava_with_region_arch region_encoder=None and raises only if non-empty external bbox; no-box path unaffected",
        },
        "input_anonymity": {
            "fields_sent": ["one frozen anonymous JPEG image (path images/<sample_id>.jpg; no recompression)",
                            "official DTE question + DTG automatic domain prefix", "official MFLM explanatory question list selection"],
            "not_sent": ["dataset", "truth/label/local", "GT mask/bbox", "other group results A-I", "sample_id does not encode truth beyond frozen prefix but path is anonymous hash"],
            "truth_joined_offline_by_sample_id": True,
        },
        "formal_metric_protocol": {
            "denominator": 2000,
            "mapping": {"R": "Real", "G/T/E": "Fake"},
            "dte_parser": "explicit final tamper judgment before Judgment basis; template stripped; negation/conditional handling; UNPARSEABLE in formal denominator as failure; no random guess; positive->Fake/Tampered; negative->Real/Not tampered",
            "local_text": "DTE parsed tamper status: positive->Tampered; negative->Not tampered; UNPARSEABLE->SYSTEM_FAILURE in formal local metrics",
            "local_mask": "mask_nonempty_formal: valid nonempty predicted mask -> Tampered; normal official skip (official substring) -> Not tampered; entered but empty/noSEG/failure -> SYSTEM_FAILURE (not silently Not tampered); mask_nonempty_binary also reported separately as pure nonempty indicator",
            "subsets": {"full_2000": 2000, "R_G_1200_whole_generation": 1200, "R_T_1450_real_vs_realbase_tamper": 1450,
                        "G_E_550_generated_base_local_edit_distinction": 550, "T_E_800_edited_detection_localization": 800,
                        "R_G_1200_no_local_edit_false_positive": 1200},
            "localization": {
                "edited_n": 800, "primary_denominator": 783,
                "columbia_weak_boundary": 14, "imd2020_ambiguity": 3,
                "formats": "① end-to-end primary783 formal denominator (skip/miss/failure zero-imputed); ② conditional entered localization edited samples; ③ conditional valid nonempty mask samples; plus 800/Columbia14/IMD3/mask_kind strata",
                "metrics": ["bbox IoU", "mask IoU", "hit bbox IoU>=0.1", "hit mask IoU>=0.1",
                            "pixel precision/recall/F1 (per-sample mean zero-imputed + micro aggregate)",
                            "predicted area ratio", "empty mask rate", "valid mask generation rate"],
                "truth_bbox": "bbox from frozen GT mask pixels [y0,x0,y1+1,x1+1]; mask pixels >0; same bbox_iou/regions protocol as benchmark2000 formal",
                "comparison_groups": ["B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple", "G_auto_deep"],
            },
            "explanation": {
                "automatic": ["valid explanation proxy", "label_only proxy", "object mention proxy",
                              "spatial location proxy", "specific evidence proxy", "abnormal chars",
                              "repetition", "truncation", "normalized template duplicate rate",
                              "contradiction flags", "explanation-mask inconsistency proxies"],
                "proxy_marked": True,
                "manual_visual_review_separate": "not fabricated; reported separately only if actually performed; automatic/proxy not equated to human correctness",
            },
            "no_extra_mllm_scoring": True,
        },
        "boundaries": {"no_base_changes": True, "no_sft": True, "no_main_merge": True,
                       "no_other_external_models": True, "no_self_cleanup_other_experiments": True,
                       "disk_min_free_gb": 8.0, "checkpoint_every_batches": 10},
    }
    J.jwrite(J.CONFIG / "protocol_j.json", protocol)
    J.jwrite(J.CONFIG / "j_config.json", {
        "schema": "benchmark2000_j_config_14203/1", "created_at": J.ts(),
        "exp_dir": str(J.EXP), "fs_root": str(J.FS), "env_python": env_py,
        "dte_model": str(J.FS_DTE_MODEL), "dtg": str(J.FS_DTG), "mflm_model": str(J.FS_MFLM_MODEL),
        "sam": str(J.FS_SAM), "clip": str(J.FS_CLIP), "compat_loc": str(J.FS_LOC),
        "batch_size": 20, "batches": 100, "n_samples": 2000,
        "dte_max_new_tokens": 1024, "mflm_max_tokens_new": 512,
        "dte_seed_base": J.DTE_SEED_BASE, "loc_question_seed_base": J.LOC_QUESTION_SEED_BASE,
        "disk_min_free_gb": 8.0, "checkpoint_every_batches": 10,
    })
    J.jwrite(J.CONFIG / "frozen_verified_hashes.json", {
        "schema": "benchmark2000_j_frozen_14203/1", "checked_at": J.ts(),
        "files": frozen, "images_checked": len(sha_rows),
        "images_all_ok": all(r["sha_ok"] for r in sha_rows),
        "inputs_anonymous": input_keys == {"sample_id", "image", "batch", "order"},
        "truth_counts": {"overall": dict(cnt_overall), "local": dict(cnt_local),
                         "truth_group": dict(cnt_group), "module": dict(cnt_mod),
                         "datasets": dict(cnt_ds)},
    })
    audit = {
        "schema": "benchmark2000_j_prepare_14203/1", "created_at": J.ts(),
        "ok": not errors, "n_errors": len(errors), "errors": errors[:100],
        "n_inputs": len(inputs), "n_truth": len(truth_rows), "n_batches": len(batches),
        "n_anonymous_samples": len(all_samples), "existing_AI_sample_ids_n": len(i_ids),
        "weights_files_n": len(weights_checked), "clip_files_n": len(clip_checked),
        "weights_all_ok": all(x["ok"] for x in weights_checked + clip_checked),
        "official_repo_tar_files_checked": tar_info["files_checked"],
        "official_repo_tar_diff_n": len(tar_info["different"]),
        "compat_modified_files": sorted(diff_list),
    }
    J.jwrite(J.CONFIG / "prepare_audit.json", audit)
    print(json.dumps(audit, ensure_ascii=False, indent=1))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
