#!/usr/bin/env python3
"""§14.199.3 Stage 0: baseline/input/cache/runtime audit and frozen run manifests.

Read-only over §14.198 historical artifacts and dataset inputs; writes only in
the §14.199.3 output directory.  No model/expert/GPU execution.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP = FIX / "sft_data/full_regression_14199_3_20261225"
BASE_14198 = ROOT / "sft_data/trufor_full_regression_14198_20261224"
BASE_14197 = ROOT / "sft_data/trufor_evidence_adoption_14197_20261224"
BASE_WT = Path("/root/autodl-tmp/innovation_project_baseline_14196")
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
MODEL_REV = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_SNAP = Path("/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots") / MODEL_REV

sys.path.insert(0, str(FIX))
from mllm.message_builder import (  # noqa: E402
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
from mllm.initial_context import (  # noqa: E402
    DEEP_INITIAL_TASK, FAST_INITIAL_TASK)
from mllm.runtime_profiles import FAST_BATCH_C6_PROFILE, DEEP_VLLM_D_PROFILE  # noqa: E402

CACHES = {
    "orig60": {
        "cache_dir": Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache"),
        "probe_cache": Path("/root/autodl-tmp/innovation_project/sft_data/inference_acceleration_14165_20261221/expert_cache/probe_cache.json"),
    },
    "pilot50": {
        "cache_dir": Path("/root/autodl-tmp/innovation_project/sft_data/pilot50_cross_domain_14171_20261222/cache"),
        "probe_cache": Path("/root/autodl-tmp/innovation_project/sft_data/pilot50_cross_domain_14171_20261222/expert_measurements/probe_cache.json"),
    },
    "eval30": {
        "cache_dir": Path("/root/autodl-tmp/innovation_project/sft_data/eval30_standardized_14173_20261222/cache"),
        "probe_cache": Path("/root/autodl-tmp/innovation_project/sft_data/eval30_standardized_14173_20261222/expert_measurements/probe_cache.json"),
    },
}
HIST_PROMPT = {"A0": "7d4bfa117fab7a84", "A1": "bbe0e3e86fce3431",
               "B0": "8270f418371e3fea", "B1": "9f36f652cdb7e524"}
NEW_PROMPT = {"A2": "eca8554513fb3487", "B2": "21814714f746a70f"}
SYNTH_NEW = "aad42ae1eeb5f3dd"
# Historical source dirs from §14.198 common (read-only final results A0/A1/B0/B1).
H14197_DIRS = {
    ("A0", "orig16"): [BASE_14197 / "fast/A0"],
    ("A1", "orig16"): [BASE_14197 / "fast/A1"],
    ("B0", "orig16"): [BASE_14197 / "deep/B0"],
    ("B1", "orig16"): [BASE_14197 / "deep/B1"],
    ("A0", "cross12"): [BASE_14197 / "cross_domain_cases/fast_A0/pilot50",
                        BASE_14197 / "cross_domain_cases/fast_A0/eval30"],
    ("A1", "cross12"): [BASE_14197 / "cross_domain_cases/fast_A1/pilot50",
                        BASE_14197 / "cross_domain_cases/fast_A1/eval30"],
    ("B0", "cross12"): [BASE_14197 / "cross_domain_cases/B0/pilot50",
                        BASE_14197 / "cross_domain_cases/B0/eval30"],
    ("B1", "cross12"): [BASE_14197 / "cross_domain_cases/B1/pilot50",
                        BASE_14197 / "cross_domain_cases/B1/eval30"],
}
HIST_B0_REM44_DIRS = [
    ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/A1Fix_60/remaining44/batch1",
    ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/A1Fix_60/remaining44/batch2",
]
HIST_B0_CROSS68_DIRS = [
    ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/pilot50/batch1",
    ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/pilot50/batch2",
    ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/eval30_standardized/batch1",
    ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/eval30_standardized/batch2",
    ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/pilot50/rerun_1002_hotfix",
]
BATCH_NAMES_14198 = ["orig44_batch1", "orig44_batch2",
                     "cross68_pilot50_batch1", "cross68_pilot50_batch2",
                     "cross68_eval30_batch1", "cross68_eval30_batch2"]
HIST_INIT_FAST = ("<image>\n请快速判断这张图像总体上更可能为 Real 还是 Fake。"
                  "只回答总体结论和一句依据；证据充分就结案，有疑点再补测。")
HIST_INIT_DEEP = ("<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
                  "首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。")


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(s):
    return sha256_bytes((s or "").encode("utf-8"))


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def run(cmd, cwd=None, timeout=60):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout)
        return {"rc": r.returncode, "stdout": r.stdout.strip()[-4000:],
                "stderr": r.stderr.strip()[-2000:]}
    except Exception as exc:  # noqa: BLE001
        return {"rc": None, "error": repr(exc)}


def audit_inputs():
    src = BASE_14198 / "manifests/samples_140.json"
    dst_dir = EXP / "manifests"
    (dst_dir / "orig60").mkdir(parents=True, exist_ok=True)
    (dst_dir / "cross80").mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst_dir / "samples_140.json")
    payload = jload(src)
    samples = payload["samples"]
    assert len(samples) == 140
    assert len({s["sample_id"] for s in samples}) == 140
    # compose stage manifests purely by slicing the frozen order
    orig = [s for s in samples if s["task_set"] == "orig60"]
    cross = [s for s in samples if s["task_set"] == "cross80"]
    assert len(orig) == 60 and len(cross) == 80
    assert [s["sample_id"] for s in orig] + [s["sample_id"] for s in cross] == [
        s["sample_id"] for s in samples]
    def write_man(rel, rows):
        p = dst_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        jwrite(p, {"schema": "full_regression_14199_3_manifest/1",
                   "n": len(rows), "samples": rows})
        return p
    # original 60 split 30/30 preserving order
    write_man("orig60/samples_60.json", orig)
    write_man("orig60/samples_orig60_batch1.json", orig[:30])
    write_man("orig60/samples_orig60_batch2.json", orig[30:])
    # cross80 split by source dataset, preserving relative order
    pilot = [s for s in cross if s.get("batch_dataset") == "pilot50"]
    eval30 = [s for s in cross if s.get("batch_dataset") == "eval30"]
    assert len(pilot) == 50 and len(eval30) == 30, (len(pilot), len(eval30))
    assert [s["sample_id"] for s in pilot] + [s["sample_id"] for s in eval30] == [
        s["sample_id"] for s in cross]
    write_man("cross80/samples_80.json", cross)
    write_man("cross80/samples_cross80_pilot50_batch1.json", pilot[:25])
    write_man("cross80/samples_cross80_pilot50_batch2.json", pilot[25:])
    write_man("cross80/samples_cross80_eval30_batch1.json", eval30[:15])
    write_man("cross80/samples_cross80_eval30_batch2.json", eval30[15:])
    # per-batch coverage
    batch_files = {
        "orig60_batch1": orig[:30], "orig60_batch2": orig[30:],
        "cross80_pilot50_batch1": pilot[:25],
        "cross80_pilot50_batch2": pilot[25:],
        "cross80_eval30_batch1": eval30[:15],
        "cross80_eval30_batch2": eval30[15:],
    }
    flat = [s["sample_id"] for rows in batch_files.values() for s in rows]
    assert len(flat) == 140 and len(set(flat)) == 140
    assert flat == [s["sample_id"] for s in samples]
    # input file hashes
    missing, mismatched, mask_missing, mask_mismatch = [], [], [], []
    image_bytes = 0
    mask_n = 0
    for s in samples:
        p = Path(s["path"])
        if not p.exists():
            missing.append({"sample_id": s["sample_id"], "path": str(p)})
            continue
        image_bytes += p.stat().st_size
        exp = s.get("sha256") or s.get("sha256_expected")
        if exp and sha256_file(p) != exp:
            mismatched.append({"sample_id": s["sample_id"],
                               "expected": exp, "actual": sha256_file(p)})
        mp = s.get("mask_path")
        if mp:
            mask_n += 1
            m = Path(mp)
            if not m.exists():
                mask_missing.append({"sample_id": s["sample_id"], "path": str(m)})
                continue
            mexp = s.get("mask_sha256") or s.get("mask_sha256_expected")
            if mexp and sha256_file(m) != mexp:
                mask_mismatch.append({"sample_id": s["sample_id"], "expected": mexp,
                                      "actual": sha256_file(m)})
    truth = {
        "n": len(samples),
        "orig60": len(orig), "cross80": len(cross),
        "score_primary_true": sum(1 for s in samples if bool(s.get("score_primary"))),
        "score_primary_false": sum(1 for s in samples if not bool(s.get("score_primary"))),
        "score_primary_false_ids": [s["sample_id"] for s in samples
                                    if not bool(s.get("score_primary"))],
        "score_primary_false_datasets": [s.get("dataset") for s in samples
                                         if not bool(s.get("score_primary"))],
        "labels": dict(collections.Counter(s.get("truth_overall") for s in samples)),
        "truth_local": dict(collections.Counter(s.get("truth_local") for s in samples)),
        "task_set": dict(collections.Counter(s.get("task_set") for s in samples)),
        "dataset": dict(collections.Counter(s.get("dataset") for s in samples)),
        "group": dict(collections.Counter(s.get("group") for s in samples)),
        "orig_breakdown": {
            "real": sum(1 for s in orig if s.get("truth_overall") == "Real"),
            "fake": sum(1 for s in orig if s.get("truth_overall") == "Fake"),
            "local_tampered": sum(1 for s in orig if s.get("truth_local") == "Tampered"),
            "local_not": sum(1 for s in orig if s.get("truth_local") != "Tampered"),
        },
        "cross_labels": dict(collections.Counter(s.get("truth_overall") for s in cross)),
        "cross_local": dict(collections.Counter(s.get("truth_local") for s in cross)),
        "image_bytes": image_bytes,
        "masks": mask_n,
        "missing_images": missing, "image_hash_mismatches": mismatched,
        "missing_masks": mask_missing, "mask_hash_mismatches": mask_mismatch,
    }
    checksums = {}
    for p in sorted(dst_dir.rglob("*.json")):
        if p.name == "manifest_checksums.json":
            continue
        checksums[str(p.relative_to(EXP))] = sha256_file(p)
    jwrite(dst_dir / "manifest_checksums.json", checksums)
    assert not missing and not mismatched and not mask_missing and not mask_mismatch
    assert truth["score_primary_true"] == 136 and truth["score_primary_false"] == 4
    assert all(d == "CORD" for d in truth["score_primary_false_datasets"])
    return truth, checksums, {k: [s["sample_id"] for s in v] for k, v in batch_files.items()}


def _load_records_from_dir(d):
    out = {}
    for name in ("records.json", "records.jsonl"):
        p = Path(d) / name
        if not p.exists():
            continue
        if p.suffix == ".jsonl":
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
                    if x.strip()]
        else:
            data = jload(p, [])
            rows = data if isinstance(data, list) else data.get("records", [])
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                out[str(r["sample_id"])] = r
        if out:
            break
    return out


def _baseline_sources():
    srcs = {arm: [] for arm in ("A0", "A1", "B0", "B1")}
    for (arm, setg), dirs in H14197_DIRS.items():
        for d in dirs:
            srcs[arm].append((d, "reused_14197", f"§14.197 {arm} {setg}"))
    for arm in ("A0", "A1", "B1"):
        for batch in BATCH_NAMES_14198:
            sub = "fast" if arm.startswith("A") else "deep"
            srcs[arm].append((BASE_14198 / sub / arm / batch, "new_14198",
                              f"§14.198 new {arm} {batch}"))
    for d in HIST_B0_REM44_DIRS:
        srcs["B0"].append((d, "reused_hist", "§14.192 A1-Fix60 remaining44"))
    for d in HIST_B0_CROSS68_DIRS:
        srcs["B0"].append((d, "reused_hist", "§14.193 B1_A1Fix cross80"))
    return srcs


def _resolve_trace(rec):
    tp = rec.get("trace_path")
    if not tp:
        return None
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return p


def audit_baselines(samples):
    src = BASE_14198 / "reuse_audit.json"
    audit = jload(src)
    rows = audit.get("rows") or []
    assert len(rows) == 560, len(rows)
    sample_ids = {s["sample_id"] for s in samples}
    failures = []
    by_arm = {}
    sources = _baseline_sources()
    for arm in ("A0", "A1", "B0", "B1"):
        recs = {}
        prov = {}
        for d, kind, label in sources[arm]:
            if not d.exists():
                failures.append({"arm": arm, "issue": "source_dir_missing", "dir": str(d)})
                continue
            got = _load_records_from_dir(d)
            for sid, rec in got.items():
                if sid in sample_ids:
                    recs[sid] = rec
                    prov[sid] = {"source_dir": str(d), "kind": kind, "label": label}
        missing = sorted(sample_ids - set(recs))
        extra = sorted(set(recs) - sample_ids)
        if missing:
            failures.append({"arm": arm, "issue": "missing_samples", "ids": missing[:10]})
        if extra:
            failures.append({"arm": arm, "issue": "extra_samples", "ids": extra[:10]})
        trace_info = {}
        prompt_hashes = collections.Counter()
        missing_traces = []
        missing_fv = []
        init_bad = []
        for sid in sorted(sample_ids):
            rec = recs.get(sid)
            if not rec:
                continue
            tp = _resolve_trace(rec)
            if tp is None or not tp.exists():
                missing_traces.append({"sample_id": sid, "trace_path": str(tp)})
                continue
            tr = jload(tp, {})
            meta = tr.get("metadata") or {}
            sp = (meta.get("system_prompt") or {}).get("text") if isinstance(meta.get("system_prompt"), dict) else ""
            ph = sha256_text(sp or "")[:16]
            prompt_hashes[ph] += 1
            conv = tr.get("conversations") or []
            first = conv[0].get("value") if conv and isinstance(conv[0], dict) else None
            exp_init = HIST_INIT_FAST if arm.startswith("A") else HIST_INIT_DEEP
            if first != exp_init:
                init_bad.append(sid)
            if not tr.get("final_verdict"):
                missing_fv.append(sid)
            trace_info[sid] = {"prompt_sha16": ph,
                               "model_calls": len(meta.get("model_calls") or []),
                               "trace_path": str(tp), "trace_bytes": tp.stat().st_size}
            if ph != HIST_PROMPT[arm]:
                failures.append({"arm": arm, "sample_id": sid,
                                 "issue": "historical_prompt_hash_mismatch",
                                 "expected": HIST_PROMPT[arm], "actual": ph})
        if missing_traces:
            failures.append({"arm": arm, "issue": "missing_traces",
                             "examples": missing_traces[:5]})
        if missing_fv:
            failures.append({"arm": arm, "issue": "trace_missing_final_verdict",
                             "examples": missing_fv[:10]})
        if init_bad:
            failures.append({"arm": arm, "issue": "initial_prompt_mismatch",
                             "examples": init_bad[:10]})
        by_arm[arm] = {
            "sample_id": sid_val for sid_val in sample_ids
        }
        by_arm[arm] = {sid: {**recs[sid], "_provenance": prov[sid],
                             "_trace_info": trace_info.get(sid)}
                       for sid in sample_ids if sid in recs}
    # summarize
    summary = {}
    for arm in ("A0", "A1", "B0", "B1"):
        recs = by_arm[arm]
        summary[arm] = {
            "records": len(recs),
            "missing_samples": len(sample_ids - set(recs)),
            "prompt_hashes": dict(collections.Counter(
                (r.get("_trace_info") or {}).get("prompt_sha16") for r in recs.values())),
            "provenance": dict(collections.Counter(
                (r.get("_provenance") or {}).get("kind") for r in recs.values())),
            "trace_bytes": sum(int((r.get("_trace_info") or {}).get("trace_bytes") or 0)
                               for r in recs.values()),
            "model_call_attempts": sum(int((r.get("_trace_info") or {}).get("model_calls") or 0)
                                       for r in recs.values()),
            "verdict_counts": dict(collections.Counter(
                str(r.get("verdict")) for r in recs.values())),
        }
    hist_status = jload(BASE_14198 / "sequence_status.json", {})
    # reuse_audit own row coverage check
    row_keys = collections.defaultdict(set)
    for row in rows:
        row_keys[row.get("arm")].add(row.get("sample_id"))
    for arm in ("A0", "A1", "B0", "B1"):
        if row_keys[arm] != sample_ids:
            failures.append({"arm": arm, "issue": "reuse_audit_row_set_mismatch"})
    return {
        "schema": "stage0_baseline_audit_14199_3/1",
        "source": str(src),
        "source_sha256": sha256_file(src),
        "rows": len(rows),
        "by_arm": summary,
        "failures": failures,
        "historical_sequence_totals": hist_status.get("totals"),
        "historical_current_stage": hist_status.get("current_stage"),
        "all_ok": not failures,
        "note": ("A0/A1/B0/B1 final results loaded read-only from their verified "
                 "§14.198 sources (historical §14.197/§14.191/§14.193 plus new §14.198 batches)"),
    }, by_arm


def audit_caches():
    out = {}
    for name, cfg in CACHES.items():
        cdir = cfg["cache_dir"]
        p = cfg["probe_cache"]
        files = [x for x in cdir.rglob("*") if x.is_file()] if cdir.exists() else []
        out[name] = {
            "cache_dir": str(cdir),
            "cache_exists": cdir.exists(),
            "cache_files": len(files),
            "cache_bytes": sum(x.stat().st_size for x in files),
            "cache_subdirs": sorted(x.name for x in cdir.iterdir()
                                    if x.is_dir()) if cdir.exists() else [],
            "probe_cache": str(p),
            "probe_cache_exists": p.exists(),
            "probe_cache_bytes": p.stat().st_size if p.exists() else None,
            "probe_cache_sha256": sha256_file(p) if p.exists() else None,
            "probe_cache_entries": (len(jload(p, {})) if p.exists() and
                                    isinstance(jload(p, {}), (dict, list)) else None),
        }
    return out


def audit_runtime():
    git_head = run(["git", "rev-parse", "HEAD"], cwd=FIX)["stdout"]
    git_status = run(["git", "status", "--porcelain"], cwd=FIX)["stdout"]
    prompt_info = {}
    for mode in ("fast", "deep"):
        text = build_forensic_prompt(("probe", "trufor", "pim"), request_mode=mode)
        prompt_info[mode] = {
            "chars": len(text), "sha16": sha256_text(text)[:16],
            "sha256": sha256_text(text),
        }
    prompt_info["synthesis"] = {
        "chars": len(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT),
        "sha16": sha256_text(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT)[:16],
        "sha256": sha256_text(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT),
    }
    model_config = MODEL_SNAP / "config.json"
    env_info = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "gpu": run(["nvidia-smi", "--query-gpu=index,name,memory.total,memory.used,driver_version",
                    "--format=csv,noheader"], timeout=15),
        "cgroup_memory_max": Path("/sys/fs/cgroup/memory.max").read_text().strip()
        if Path("/sys/fs/cgroup/memory.max").exists() else None,
        "cgroup_memory_current": Path("/sys/fs/cgroup/memory.current").read_text().strip()
        if Path("/sys/fs/cgroup/memory.current").exists() else None,
        "disk_free_bytes": shutil.disk_usage(FIX).free,
        "vllm_bin": VLLM_BIN,
        "vllm_bin_exists": Path(VLLM_BIN).exists(),
        "vllm_version": run([
            "/root/autodl-tmp/vllm_env_14164/bin/python", "-c",
            "import importlib.metadata as m; print(m.version('vllm'))"], timeout=30),
        "vllm_python": run(["/root/autodl-tmp/vllm_env_14164/bin/python", "--version"], timeout=15),
        "model_id": MODEL_ID, "model_revision": MODEL_REV,
        "model_snapshot": str(MODEL_SNAP),
        "model_snapshot_exists": MODEL_SNAP.exists(),
        "model_config_sha256": sha256_file(model_config) if model_config.exists() else None,
        "env_forensic": {k: v for k, v in sorted(os.environ.items())
                         if k.startswith(("FORENSIC_", "VLLM_", "PROBE_", "TRUFOR_", "PIM_"))},
    }
    hist_cfg = jload(BASE_14198 / "configs/experiment_14198_config.json", {})
    # Compare current named profiles / planned run args with historical config.
    planned_fast = {
        "runtime": "shared_batch", "profile": "fast_batch_c6",
        **{k: FAST_BATCH_C6_PROFILE.get(k) for k in (
            "concurrency", "max_batch", "batch_window_ms", "memory_profile",
            "length_similarity_ratio", "memory_safe", "image_cache",
            "preprocess_cache", "release_mode")},
        "prefix_cache": False,
        "tools": ["probe", "trufor", "pim"], "real_experts": False,
    }
    planned_deep = {
        "runtime": "vllm_http", "concurrency": 4,
        "vllm_bin": VLLM_BIN, "vllm_version": "0.35.0",
        "model_id": MODEL_ID, "model_revision": MODEL_REV,
        "enable_prefix_caching": True, "batch_invariant": True,
        "attention_backend": "FLASH_ATTN", "max_model_len": 65536,
        "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
        "max_num_batched_tokens": 8192, "limit_images": 16,
        "mm_processor_cache_gb": 4.0, "seed": 0,
        "tools": ["probe", "trufor", "pim"], "real_experts": False,
    }
    hist_fast = (hist_cfg.get("runtime") or {}).get("fast", {})
    hist_deep = (hist_cfg.get("runtime") or {}).get("deep", {})
    diffs = {"fast": {}, "deep": {}}
    for k, v in planned_fast.items():
        if k in hist_fast and hist_fast.get(k) != v:
            diffs["fast"][k] = {"historical": hist_fast.get(k), "planned": v}
    for k, v in planned_deep.items():
        if k in hist_deep and hist_deep.get(k) != v:
            diffs["deep"][k] = {"historical": hist_deep.get(k), "planned": v}
    prompt_relation = {
        "new_fast": prompt_info["fast"]["sha16"],
        "new_deep": prompt_info["deep"]["sha16"],
        "new_synthesis": prompt_info["synthesis"]["sha16"],
        "historical_arm_prompts": HIST_PROMPT,
        "historical_initial_fast": HIST_INIT_FAST,
        "historical_initial_deep": HIST_INIT_DEEP,
        "new_initial_fast": "<image>\n" + FAST_INITIAL_TASK,
        "new_initial_deep": "<image>\n" + DEEP_INITIAL_TASK,
        "differences_vs_historical": {
            "A1_to_A2_system_prompt": {
                "historical": HIST_PROMPT["A1"], "new": prompt_info["fast"]["sha16"],
                "expected_due_to": "§14.199.2c unified output protocol/fast schema/PIM/rule7/initial",
            },
            "B0_to_B2_system_prompt": {
                "historical": HIST_PROMPT["B0"], "new": prompt_info["deep"]["sha16"],
                "expected_due_to": "§14.199.2c unified output protocol/PIM/primary_evidence/rule7",
            },
            "B1_to_B2_system_prompt": {
                "historical": HIST_PROMPT["B1"], "new": prompt_info["deep"]["sha16"],
                "expected_due_to": "B2 uses §14.199.2c integrated deep (B0-based + protocol cleanup), not B1 §14.197 deep",
            },
            "fast_initial_user": "changed in §14.199.2c (adds wrapper requirement; 66->204 chars)",
            "deep_initial_user": "unchanged",
            "synthesis_prompt": {
                "new": prompt_info["synthesis"]["sha16"],
                "B0_historical": "aad42ae1eeb5f3dd",
                "B1_historical": "476b1bfb677b9414",
                "note": "B2/B0 synthesis system matches baseline; B1 historical synthesis used §14.197 new prompt",
            },
        },
    }
    runtime_diff = run([
        "git", "diff", "--name-only", "1f6b7e1d", "--",
        "state_machine", "mllm", "utils", "experts", "config.py", "main.py",
        "scripts/run_perf_14156.py", "scripts/run_fast_batch_c6.py",
        "scripts/run_vllm_14160.py"], cwd=FIX)["stdout"]
    return {
        "schema": "stage0_runtime_audit_14199_3/1",
        "created_at": now(),
        "branch": run(["git", "branch", "--show-current"], cwd=FIX)["stdout"],
        "head": git_head,
        "runtime_paths_diff_vs_1f6b7e1d": [x for x in runtime_diff.splitlines() if x.strip()],
        "tracked_status_clean": git_status.strip() == "",
        "tracked_status": git_status.strip().splitlines() if git_status.strip() else [],
        "prompts": prompt_info,
        "prompt_relation": prompt_relation,
        "profiles": {"fast_batch_c6": FAST_BATCH_C6_PROFILE,
                     "deep_vllm_d": DEEP_VLLM_D_PROFILE},
        "planned_fast": planned_fast,
        "planned_deep": planned_deep,
        "historical_runtime_config": hist_cfg.get("runtime"),
        "planned_vs_historical_runtime_diffs": diffs,
        "historical_config": {
            "path": str(BASE_14198 / "configs/experiment_14198_config.json"),
            "sha256": sha256_file(BASE_14198 / "configs/experiment_14198_config.json"),
            "branch": hist_cfg.get("branch"), "head": hist_cfg.get("head"),
            "arms": list((hist_cfg.get("arms") or {}).keys()),
        },
        "environment": env_info,
        "baseline_worktree_exists": BASE_WT.exists(),
        "checks": {
            "head_expected_1f6b7e1d": git_head.startswith("1f6b7e1d"),
            "fast_prompt_expected": prompt_info["fast"]["sha16"] == "eca8554513fb3487",
            "deep_prompt_expected": prompt_info["deep"]["sha16"] == "21814714f746a70f",
            "synthesis_prompt_expected": prompt_info["synthesis"]["sha16"] == "aad42ae1eeb5f3dd",
            "fast_runtime_params_match_14198": not diffs["fast"],
            "deep_runtime_params_match_14198": not diffs["deep"],
            "runtime_paths_unchanged_vs_1f6b7e1d": not [
                x for x in runtime_diff.splitlines() if x.strip()],
            "model_snapshot_exists": env_info["model_snapshot_exists"],
            "vllm_bin_exists": env_info["vllm_bin_exists"],
        },
    }


def main():
    EXP.mkdir(parents=True, exist_ok=True)
    truth, checksums, batch_map = audit_inputs()
    baseline, _ = audit_baselines(jload(EXP / "manifests/samples_140.json")["samples"])
    caches = audit_caches()
    runtime = audit_runtime()
    jwrite(EXP / "configs/stage0_audit.json", {
        "schema": "stage0_audit_14199_3/1",
        "created_at": now(),
        "truth": truth,
        "manifests": checksums,
        "batch_map": {k: {"n": len(v), "sample_ids": v} for k, v in batch_map.items()},
    })
    jwrite(EXP / "configs/baseline_14198_audit.json", baseline)
    jwrite(EXP / "configs/cache_audit.json", caches)
    jwrite(EXP / "configs/runtime_equivalence_14199_3.json", runtime)
    experiment_config = {
        "schema": "full_regression_14199_3_experiment_config/1",
        "created_at": now(),
        "branch": runtime["branch"], "head": runtime["head"],
        "baseline_14198": str(BASE_14198),
        "reused_arms": ["A0", "A1", "B0", "B1"],
        "new_arms": {
            "A2": {"mode": "fast", "version": "§14.199.2c integrated fast",
                   "prompt_hash": "eca8554513fb3487",
                   "prompt_sha256": runtime["prompts"]["fast"]["sha256"],
                   "prompt_chars": runtime["prompts"]["fast"]["chars"],
                   "initial_task": FAST_INITIAL_TASK,
                   "code_root": str(FIX), "head": runtime["head"]},
            "B2": {"mode": "deep", "version": "§14.199.2c integrated deep",
                   "prompt_hash": "21814714f746a70f",
                   "prompt_sha256": runtime["prompts"]["deep"]["sha256"],
                   "prompt_chars": runtime["prompts"]["deep"]["chars"],
                   "initial_task": DEEP_INITIAL_TASK,
                   "synthesis_prompt_hash": "aad42ae1eeb5f3dd",
                   "code_root": str(FIX), "head": runtime["head"]},
        },
        "runtime": {"fast": runtime["planned_fast"],
                    "deep": runtime["planned_deep"]},
        "caches": {k: {"cache_dir": str(v["cache_dir"]),
                       "probe_cache": str(v["probe_cache"])} for k, v in CACHES.items()},
        "dataset_names": {
            "orig60": "manifests/orig60/samples_60.json",
            "cross80": "manifests/cross80/samples_80.json",
            "full140": "manifests/samples_140.json",
        },
        "batch_manifests": {
            "orig60_batch1": "manifests/orig60/samples_orig60_batch1.json",
            "orig60_batch2": "manifests/orig60/samples_orig60_batch2.json",
            "cross80_pilot50_batch1": "manifests/cross80/samples_cross80_pilot50_batch1.json",
            "cross80_pilot50_batch2": "manifests/cross80/samples_cross80_pilot50_batch2.json",
            "cross80_eval30_batch1": "manifests/cross80/samples_cross80_eval30_batch1.json",
            "cross80_eval30_batch2": "manifests/cross80/samples_cross80_eval30_batch2.json",
        },
        "stages": [
            {"stage": 0, "name": "stage0_audit", "new_sessions": 0},
            {"stage": 1, "name": "orig60_fast_A2", "arms": ["A2"], "new_sessions": 60},
            {"stage": 2, "name": "orig60_deep_B2", "arms": ["B2"], "new_sessions": 60},
            {"stage": 3, "name": "cross80_fast_A2", "arms": ["A2"], "new_sessions": 80},
            {"stage": 4, "name": "cross80_deep_B2", "arms": ["B2"], "new_sessions": 80},
            {"stage": 5, "name": "full140_analysis_workbench", "new_sessions": 0},
        ],
    }
    jwrite(EXP / "configs/experiment_config.json", experiment_config)
    checks = {
        "inputs_all_ok": not (truth["missing_images"] or truth["image_hash_mismatches"]
                              or truth["missing_masks"] or truth["mask_hash_mismatches"]),
        "truth_140_136_4": (truth["n"] == 140 and truth["score_primary_true"] == 136
                            and truth["score_primary_false"] == 4),
        "baseline_all_ok": baseline["all_ok"],
        "caches_all_exist": all(v["cache_exists"] and v["probe_cache_exists"]
                                for v in caches.values()),
        **runtime["checks"],
    }
    checks["stage0_all_ok"] = all(bool(v) for v in checks.values())
    jwrite(EXP / "configs/stage0_checks.json", checks)
    print(json.dumps({"checks": checks, "truth": truth,
                      "baseline_failures": baseline["failures"][:5],
                      "runtime_checks": runtime["checks"]},
                     ensure_ascii=False, indent=1))
    if not checks["stage0_all_ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
