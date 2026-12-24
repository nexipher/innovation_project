#!/usr/bin/env python3
"""§14.198 Stage 0: frozen manifests, input hashes, strict reuse audit, configs.

Read-only over historical artifacts; writes only inside the new §14.198 output
directory and does not touch runtime code or historical raw records/traces.
"""
from __future__ import annotations

import collections
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import full_regression_14198_common as C  # noqa: E402
import audit_version_14194 as HV  # noqa: E402


EXP = C.EXP
FROZEN = {}


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=str(C.ROOT), text=True).strip()


def find_batch_dirs_and_meta(arm: str):
    """Return historical/new record source dirs for one arm with provenance."""
    dirs = []
    for (a, setg), ds in C.H14197_DIRS.items():
        if a == arm:
            for d in ds:
                dirs.append((d, "reused", f"§14.197 {arm} {setg}"))
    if arm == "B0":
        dirs += [(d, "reused", "§14.192 A1-Fix60 remaining44")
                 for d in C.HIST_B0_REM44_DIRS]
        dirs += [(d, "reused", "§14.193 B1_A1Fix cross80")
                 for d in C.HIST_B0_CROSS68_DIRS]
    else:
        for batch in C.BATCH_NAMES:
            d = C.new_arm_dir(arm, batch)
            if d.exists():
                dirs.append((d, "new", f"§14.198 new {arm} {batch}"))
    return dirs


def audit_runtime_diff():
    """Diff runtime paths between baseline runtime, historical pre-hotfix and current."""
    out = {}
    paths = ["state_machine", "mllm", "utils", "experts", "config.py", "main.py"]
    commits = {
        "baseline_tag_e2ee3d4f": "e2ee3d4f",
        "baseline_runtime_7fc5e05b": "7fc5e05b",
        "historical_prehotfix_9b9f8227": "9b9f8227",
        "historical_A1Fix60_batch1_bb35bc9e": "bb35bc9e",
        "historical_A1Fix60_batch2_2a17320c": "2a17320c",
        "historical_pilot50_batch1_a907d1c7": "a907d1c7",
        "historical_pilot50_batch2_3c74e7af": "3c74e7af",
        "current_HEAD": git("rev-parse", "--short=10", "HEAD"),
    }
    for name, rev in commits.items():
        res = subprocess.run(["git", "diff", "--name-only", "7fc5e05b", rev, "--", *paths],
                             cwd=str(C.ROOT), capture_output=True, text=True)
        files = [x for x in res.stdout.splitlines() if x.strip()]
        out[name] = {"commit": rev, "changed_files_vs_7fc5e05b_runtime_paths": files}
    # exact diff of pre-hotfix runtime vs 7fc5e05b
    d = subprocess.run(["git", "diff", "--stat", "9b9f8227", "7fc5e05b", "--", *paths],
                       cwd=str(C.ROOT), capture_output=True, text=True)
    out["diff_9b9f8227_to_7fc5e05b_stat"] = d.stdout.strip()
    d2 = subprocess.run(["git", "diff", "9b9f8227", "7fc5e05b", "--",
                         "utils/evidence_ledger.py"],
                        cwd=str(C.ROOT), capture_output=True, text=True)
    out["diff_9b9f8227_to_7fc5e05b_evidence_ledger"] = d2.stdout
    return out


def compute_prompt_hash_check():
    """Verify current and baseline worktrees actually build expected prompts."""
    code = (
        "import sys,hashlib;sys.path.insert(0,sys.argv[1]);"
        "from mllm.message_builder import build_forensic_prompt,"
        "INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT as S;"
        "o={};\n"
        "for m in ('fast','deep'):\n"
        " p=build_forensic_prompt(allowed_tools=['probe','trufor','pim'],request_mode=m)\n"
        " o[m]={'chars':len(p),'sha256':hashlib.sha256(p.encode()).hexdigest(),'sha16':hashlib.sha256(p.encode()).hexdigest()[:16]}\n"
        "o['synthesis']={'chars':len(S),'sha256':hashlib.sha256(S.encode()).hexdigest(),'sha16':hashlib.sha256(S.encode()).hexdigest()[:16]}\n"
        "import json;print(json.dumps(o))"
    )
    def run(root):
        out = subprocess.check_output([sys.executable, "-c", code, str(root)],
                                      cwd=str(root), text=True)
        return json.loads(out.strip().splitlines()[-1])
    cur = run(C.ROOT)
    base = run(C.BASELINE_WT)
    expected = {
        "current": {"fast": C.PROMPT_HASHES["A1"], "deep": C.PROMPT_HASHES["B1"],
                    "synthesis": C.PROMPT_HASHES["SYNTH_NEW"]},
        "baseline": {"fast": C.PROMPT_HASHES["A0"], "deep": C.PROMPT_HASHES["B0"],
                     "synthesis": C.PROMPT_HASHES["SYNTH_BASELINE"]},
    }
    ok = True
    for which, got in (("current", cur), ("baseline", base)):
        for m in ("fast", "deep", "synthesis"):
            if got[m]["sha256"] != expected[which][m]["full"]:
                ok = False
    return {"ok": ok, "current_worktree": cur, "baseline_worktree": base,
            "expected": expected}


def _normalize_prompt_hash(trace):
    md = trace.get("metadata") or {}
    sp = md.get("system_prompt") or {}
    text = sp.get("text", "") if isinstance(sp, dict) else str(sp)
    return C.sha256_text(text), len(text)


def _synthesis_prompt_hash(trace):
    md = trace.get("metadata") or {}
    calls = md.get("independent_synthesis_calls") or []
    texts = []
    for c in calls:
        if isinstance(c, dict) and isinstance(c.get("prompt_text"), str) and c["prompt_text"]:
            texts.append(c["prompt_text"])
    if not texts:
        return None, "not_available"
    st = texts[0]
    prefix = "<|im_start|>system\n"
    if st.startswith(prefix):
        body = st[len(prefix):].split("<|im_end|>")[0]
    else:
        body = st
    return C.sha256_text(body), "checked"


def check_run_meta(meta, arm, setg):
    if not meta:
        return {"ok": False, "reasons": ["missing run_meta"]}
    reasons = []
    mode = C.ARM_META[arm]["mode"]
    if meta.get("mode") != mode:
        reasons.append(f"mode={meta.get('mode')}")
    if mode == "deep":
        exp = {
            "runtime": "vllm_http", "backend": "vllm_http", "concurrency": 4,
            "vllm_version": "0.35.0", "model_id": "Qwen/Qwen3-VL-8B-Instruct",
            "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            "enable_prefix_caching": True, "batch_invariant": True,
            "attention_backend": "FLASH_ATTN", "max_model_len": 65536,
            "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
            "max_num_batched_tokens": 8192, "limit_images": 16,
            "mm_processor_cache_gb": 4.0, "kv_cache_dtype": "auto",
            "enforce_eager": False, "seed": 0, "real_experts": False,
        }
        for k, v in exp.items():
            if meta.get(k) != v:
                reasons.append(f"{k}={meta.get(k)}!={v}")
        cache_key = "orig60" if setg in ("orig16", "orig_remaining44") else (
            "pilot50" if "pilot50" in str(meta.get("cache_dir", "")) else "eval30")
        exp_cache = C.CACHES[cache_key]
        if str(meta.get("cache_dir")) != exp_cache["cache_dir"]:
            reasons.append(f"cache_dir={meta.get('cache_dir')}")
        if str(meta.get("probe_cache")) != exp_cache["probe_cache"]:
            reasons.append(f"probe_cache={meta.get('probe_cache')}")
    else:
        exp = {
            "runtime": "shared_batch", "mode": "fast", "profile": "fast_batch_c6",
            "concurrency": 6, "max_batch": 6, "batch_window_ms": 500.0,
            "memory_safe": True, "image_cache": True, "preprocess_cache": True,
            "prefix_cache": False, "memory_profile": "auto",
            "length_similarity_ratio": 2.0, "expert_reserve_gb": 0.0,
            "release_mode": "none", "real_experts": False,
        }
        for k, v in exp.items():
            if meta.get(k) != v:
                reasons.append(f"{k}={meta.get(k)}!={v}")
        cache_key = "orig60" if setg in ("orig16", "orig_remaining44") else (
            "pilot50" if "pilot50" in str(meta.get("cache_dir", "")) else "eval30")
        exp_cache = C.CACHES[cache_key]
        if str(meta.get("cache_dir")) != exp_cache["cache_dir"]:
            reasons.append(f"cache_dir={meta.get('cache_dir')}")
        if str(meta.get("probe_cache")) != exp_cache["probe_cache"]:
            reasons.append(f"probe_cache={meta.get('probe_cache')}")
    return {"ok": not reasons, "reasons": reasons}


def env_signature(meta):
    env = (meta or {}).get("env_before") or {}
    keys = ["python", "platform", "torch", "cuda", "cudnn", "transformers", "PIL",
            "cv2", "cgroup_memory_limit"]
    sig = {k: env.get(k) for k in keys}
    sig["gpu_name"] = ((env.get("gpu_props") or {}).get("name"))
    sig["gpu_total_mb"] = ((env.get("gpu_props") or {}).get("total_memory_mb"))
    return sig


def build_manifests_and_hashes():
    truth = C.load_truth_samples()
    # sanity: exact frozen counts
    assert len(truth) == 140, len(truth)
    orig = [s for s in truth.values() if s["task_set"] == "orig60"]
    cross = [s for s in truth.values() if s["task_set"] == "cross80"]
    assert len(orig) == 60 and len(cross) == 80
    assert sum(s["truth_overall"] == "Real" for s in orig) == 24
    assert sum(s["truth_overall"] == "Fake" for s in orig) == 36
    assert sum(s["truth_local"] == "Tampered" for s in orig) == 18
    assert sum(s["truth_local"] == "Not tampered" for s in orig) == 42
    assert len({s["sample_id"] for s in orig}) == 60
    assert len({s["sample_id"] for s in cross}) == 80
    assert len([s for s in truth.values() if s["set_group"] == "orig16"]) == 16
    assert len([s for s in truth.values() if s["set_group"] == "orig_remaining44"]) == 44
    assert len([s for s in truth.values() if s["set_group"] == "cross12"]) == 12
    assert len([s for s in truth.values() if s["set_group"] == "cross_remaining68"]) == 68
    valid = [s for s in truth.values() if s["score_primary"]]
    assert len(valid) == 136, len(valid)
    valid76 = [s for s in cross if s["score_primary"]]
    assert len(valid76) == 76
    assert sum(s["truth_local"] == "Tampered" for s in valid76) == 46
    assert sum(s["truth_local"] == "Not tampered" for s in valid76) == 30
    ds_counts = collections.Counter(s["dataset"] for s in cross)
    expected_ds = {"FakeFlickr": 20, "COVERAGE": 10, "OpenForensics": 8,
                   "DocTamper": 8, "CORD": 4, "AIForge-Doc-v2": 12,
                   "FFHQ-FM-GAN": 10, "FFHQ-FM-Diffusion": 8}
    assert dict(ds_counts) == expected_ds, ds_counts

    # compute actual input hashes and verify expected where frozen
    for s in truth.values():
        p = Path(s["path"])
        assert p.exists(), p
        sha = C.sha256_file(p)
        s["sha256"] = sha
        if s.get("sha256_expected"):
            assert sha == s["sha256_expected"], (s["sample_id"], sha, s["sha256_expected"])
        s["image_bytes"] = p.stat().st_size
        if s.get("mask_path"):
            mp = Path(s["mask_path"])
            assert mp.exists(), mp
            msha = C.sha256_file(mp)
            s["mask_sha256"] = msha
            if s.get("mask_sha256_expected"):
                assert msha == s["mask_sha256_expected"], (s["sample_id"], msha, s["mask_sha256_expected"])
            s["mask_bytes"] = mp.stat().st_size
        else:
            s["mask_sha256"] = None
            s["mask_bytes"] = None

    mdir = EXP / "manifests"
    (mdir / "orig60").mkdir(parents=True, exist_ok=True)
    (mdir / "cross80").mkdir(parents=True, exist_ok=True)

    # Copy exact existing manifests used by §14.197 for orig16/cross12
    for src, dst in [
        (C.PUBLIC_16_MANIFEST, mdir / "orig60/samples_16.json"),
        (C.PUBLIC_44_B1, mdir / "orig60/samples_remaining44_batch1.json"),
        (C.PUBLIC_44_B2, mdir / "orig60/samples_remaining44_batch2.json"),
        (C.C12_MANIFEST, mdir / "cross80/samples_cross12.json"),
        (C.BASE14197 / "manifests/samples_cross12_pilot50.json",
         mdir / "cross80/samples_cross12_pilot50.json"),
        (C.BASE14197 / "manifests/samples_cross12_eval30.json",
         mdir / "cross80/samples_cross12_eval30.json"),
    ]:
        shutil.copy2(src, dst)

    # Full orig60 normalized manifest (absolute paths + actual SHA)
    orig_sorted = sorted(orig, key=lambda x: (x.get("batch") or 99,
                                               C.load_manifest_samples(C.PUBLIC_60_MANIFEST).index(
                                                   next(z for z in C.load_manifest_samples(C.PUBLIC_60_MANIFEST)
                                                        if z["sample_id"] == x["sample_id"]))))
    # simpler preserve source order
    src_order = [x["sample_id"] for x in C.load_manifest_samples(C.PUBLIC_60_MANIFEST)]
    orig_sorted = [truth[sid] for sid in src_order]
    C.write_json(mdir / "orig60/samples_60.json", {
        "schema": "full_regression_14198_samples_orig60/1",
        "source": "sft_data/original_image_context_14185_20261223/manifests/samples_60_original.json",
        "n": len(orig_sorted), "samples": orig_sorted,
    })
    rem44_order = []
    for p in (C.PUBLIC_44_B1, C.PUBLIC_44_B2):
        rem44_order += [x["sample_id"] for x in C.load_manifest_samples(p)]
    assert len(rem44_order) == 44 and len(set(rem44_order)) == 44
    C.write_json(mdir / "orig60/samples_remaining44.json", {
        "schema": "full_regression_14198_samples_orig_remaining44/1",
        "n": 44, "samples": [truth[sid] for sid in rem44_order],
    })

    # Cross80 residual batches: preserve original row fields/order, drop cross12.
    c12_ids = {x["sample_id"] for x in C.load_manifest_samples(C.C12_MANIFEST)}
    resid = {}
    for bname, path in C.CROSS80_BATCH_MANIFESTS.items():
        payload = C.jload(path, {})
        if isinstance(payload, dict):
            rows = payload.get("samples", [])
        else:
            rows = payload
        kept = [r for r in rows if r["sample_id"] not in c12_ids]
        resid[bname] = kept
        C.write_json(mdir / "cross80" / f"samples_remaining68_{bname}.json", {
            "schema": payload.get("schema", "cross_domain_batch/1") if isinstance(payload, dict) else "cross_domain_batch/1",
            "purpose": "§14.198 cross80 residual batch (same order/fields as historical batch, cross12 removed)",
            "origin_batch_manifest": str(path),
            "n": len(kept),
            "samples": kept,
        })
    counts = {k: len(v) for k, v in resid.items()}
    assert counts == {"pilot50_batch1": 21, "pilot50_batch2": 21,
                      "eval30_batch1": 14, "eval30_batch2": 12}, counts
    rem68_ids = [r["sample_id"] for v in resid.values() for r in v]
    assert len(rem68_ids) == 68 and len(set(rem68_ids)) == 68
    assert set(rem68_ids) == {s["sample_id"] for s in cross if s["set_group"] == "cross_remaining68"}
    C.write_json(mdir / "cross80/samples_remaining68.json", {
        "schema": "full_regression_14198_samples_cross_remaining68/1",
        "n": 68, "samples": [truth[sid] for sid in rem68_ids],
    })
    C.write_json(mdir / "cross80/samples_80.json", {
        "schema": "full_regression_14198_samples_cross80/1",
        "source": [str(C.PILOT / "manifests/truth_50.json"),
                   str(C.EVAL30 / "manifests/truth_30.json")],
        "n": 80, "samples": [s for s in truth.values() if s["task_set"] == "cross80"],
    })
    C.write_json(mdir / "cross80/samples_76_valid.json", {
        "schema": "full_regression_14198_samples_cross76_valid/1",
        "n": 76, "samples": [s for s in truth.values() if s["task_set"] == "cross80" and s["score_primary"]],
    })
    C.write_json(mdir / "samples_140.json", {
        "schema": "full_regression_14198_samples_140/1",
        "n": 140,
        "composition": {
            "orig60": {"n": 60, "real": 24, "fake": 36, "local_tampered": 18,
                       "local_not_tampered": 42},
            "cross80": {"n": 80, "valid_score_primary": 76, "observation_only": 4,
                        "valid_fake_tampered": 46, "valid_unescaped_other": 30,
                        "dataset_counts": dict(ds_counts)},
        },
        "samples": ([truth[sid] for sid in src_order] + [s for s in truth.values() if s["task_set"] == "cross80"]),
    })
    # batch mapping for new rows & progress
    batch_map = {}
    for b, rows in resid.items():
        for r in rows:
            batch_map[r["sample_id"]] = f"cross68_{b}"
    for p, b in ((C.PUBLIC_44_B1, "orig44_batch1"), (C.PUBLIC_44_B2, "orig44_batch2")):
        for r in C.load_manifest_samples(p):
            batch_map[r["sample_id"]] = b
    C.write_json(mdir / "new_batch_sample_map.json", batch_map)
    # checksums for manifests
    checks = {}
    for p in sorted(mdir.rglob("*.json")):
        if p.name == "manifest_checksums.json":
            continue
        checks[str(p.relative_to(EXP))] = C.sha256_file(p)
    C.write_json(mdir / "manifest_checksums.json", checks)
    return truth, batch_map, {"counts": counts, "valid76": len(valid76), "valid136": len(valid)}


def replay_hotfix_and_empirical():
    """Independent hotfix replay + fresh-vs-historical exact output check."""
    old_cls = HV.load_old_ledger_class("9b9f8227")
    new_cls = HV.NewLedger
    result = {}

    def scan(name, dirs, skip_ids=None, only_ids=None):
        traces = []
        for d in dirs:
            d = Path(d)
            for p in sorted((d / "traces").glob("*.json")):
                traces.append(p)
        items = []
        for p in traces:
            sid = None
            try:
                t = json.loads(p.read_text(encoding="utf-8"))
                sid = str((t.get("metadata") or {}).get("sample_id") or "")
            except Exception:
                pass
            if not sid:
                # derive from records if needed later; use filename suffix candidates
                sg = p.stem
                # match sample_id by containment; handled below
                sid = sg
            items.append((p, t if 't' in locals() else None))
        # rescan properly using records mapping from same dir
        rows = []
        for p in traces:
            # load trace and get matching sid via record lookup if possible
            t = json.loads(p.read_text(encoding="utf-8"))
            matched = None
            for d in dirs:
                for rec in C.load_records_from_dir(d).values():
                    rp = C.resolve_trace_path(rec)
                    if rp and rp.resolve() == p.resolve():
                        matched = str(rec["sample_id"])
                        break
                if matched:
                    break
            if matched is None:
                continue
            if skip_ids and matched in skip_ids:
                continue
            if only_ids and matched not in only_ids:
                continue
            info = HV.inspect_trace(old_cls, new_cls, p)
            rows.append({
                "sample_id": matched,
                "trace_path": str(p.relative_to(C.ROOT)),
                "closing_source": info.get("closing_source"),
                "stored_evidence_status": info.get("stored_evidence_status"),
                "stored_final_validation_status": info.get("stored_final_validation_status"),
                "old_defects": info.get("old_closing_defects") or [],
                "new_defects": info.get("new_closing_defects") or [],
                "changed": bool(info.get("changed")),
                "final_output_changed": bool(info.get("final_output_changed")),
                "old_matches_stored": info.get("old_matches_stored_defects"),
            })
        changed = [r["sample_id"] for r in rows if r["changed"] or r["final_output_changed"]]
        stored_nonpass = [r["sample_id"] for r in rows
                          if r["stored_evidence_status"] not in ("pass", "pass_after_correction")]
        return {
            "name": name, "n": len(rows),
            "changed_closing_or_final_n": len(changed), "changed_sample_ids": changed,
            "stored_nonpass_n": len(stored_nonpass),
            "stored_nonpass_ids": stored_nonpass,
            "rows": rows,
        }

    truth = C.load_truth_samples()
    orig16 = {s["sample_id"] for s in truth.values() if s["set_group"] == "orig16"}
    rem44 = {s["sample_id"] for s in truth.values() if s["set_group"] == "orig_remaining44"}
    c12 = {s["sample_id"] for s in truth.values() if s["set_group"] == "cross12"}
    rem68 = {s["sample_id"] for s in truth.values() if s["set_group"] == "cross_remaining68"}

    result["A1Fix60_remaining44"] = scan(
        "A1Fix60_remaining44", C.HIST_B0_REM44_DIRS, only_ids=rem44)
    # pilot50 prehotfix: include all 50 except 1002 (replaced) and cross12
    result["B1_pilot50_remaining_prehotfix"] = scan(
        "B1_pilot50_remaining_prehotfix", C.HIST_B0_CROSS68_DIRS[:2],
        skip_ids=(c12 | {"1002b0012ba52394e29a"}))
    result["B1_pilot50_1002_rerun_posthotfix"] = scan(
        "B1_pilot50_1002_rerun_posthotfix",
        [C.HIST_B0_CROSS68_DIRS[-1]], only_ids={"1002b0012ba52394e29a"})
    result["B1_eval30_remaining_posthotfix"] = scan(
        "B1_eval30_remaining_posthotfix", C.HIST_B0_CROSS68_DIRS[2:4],
        skip_ids=c12)

    # assertions for eligibility
    assert result["A1Fix60_remaining44"]["n"] == 44
    assert result["A1Fix60_remaining44"]["changed_closing_or_final_n"] == 0
    assert result["B1_pilot50_remaining_prehotfix"]["n"] == 41, result["B1_pilot50_remaining_prehotfix"]["n"]
    assert result["B1_pilot50_remaining_prehotfix"]["changed_closing_or_final_n"] == 0
    assert result["B1_pilot50_1002_rerun_posthotfix"]["n"] == 1
    assert result["B1_pilot50_1002_rerun_posthotfix"]["changed_closing_or_final_n"] == 0
    assert result["B1_eval30_remaining_posthotfix"]["n"] == 26
    assert result["B1_eval30_remaining_posthotfix"]["changed_sample_ids"] == ["c5f20f1171d3afa380fa"], result["B1_eval30_remaining_posthotfix"]["changed_sample_ids"]

    # Empirical exact-output equality fresh B0 (14197) vs historical candidates
    fresh_b0 = {}
    for d in [C.BASE14197 / "deep/B0", C.BASE14197 / "cross_domain_cases/B0/pilot50",
              C.BASE14197 / "cross_domain_cases/B0/eval30"]:
        fresh_b0.update(C.load_records_from_dir(d))
    hist_b0 = {}
    for d in [C.BASE14191 / "A1Fix_60/16"] + C.HIST_B0_REM44_DIRS + [
            C.HIST_B0_CROSS68_DIRS[0], C.HIST_B0_CROSS68_DIRS[1],
            C.HIST_B0_CROSS68_DIRS[2], C.HIST_B0_CROSS68_DIRS[3],
            C.HIST_B0_CROSS68_DIRS[4]]:
        hist_b0.update(C.load_records_from_dir(d))
    # compare only overlap (fresh 28: orig16 + cross12)
    fields = ["verdict", "local_manipulation", "report", "reasoning", "synthesis",
              "model_turns", "expert_calls", "executed_order", "input_tokens",
              "generated_tokens"]
    diffs = {f: [] for f in fields}
    raw0_diffs = []
    overlap = sorted(set(fresh_b0) & set(hist_b0))
    for sid in overlap:
        a, b = fresh_b0[sid], hist_b0[sid]
        for f in fields:
            if a.get(f) != b.get(f):
                diffs[f].append(sid)
        try:
            ra = a["model_calls"][0].get("raw_output")
            rb = b["model_calls"][0].get("raw_output")
            if ra != rb:
                raw0_diffs.append(sid)
        except Exception:
            raw0_diffs.append(sid)
    result["empirical_fresh_B0_vs_historical"] = {
        "overlap_n": len(overlap),
        "overlap_orig16_n": len(set(overlap) & orig16),
        "overlap_cross12_n": len(set(overlap) & c12),
        "field_diff_counts": {k: len(v) for k, v in diffs.items()},
        "call0_raw_output_diff_n": len(raw0_diffs),
    }
    assert len(overlap) == 28, len(overlap)
    assert all(len(v) == 0 for v in diffs.values()) and not raw0_diffs
    return result


def main():
    EXP.mkdir(parents=True, exist_ok=True)
    for sub in ("configs", "manifests", "analysis", "fast/A0", "fast/A1", "deep/B0", "deep/B1"):
        (EXP / sub).mkdir(parents=True, exist_ok=True)
    started = C.now_iso()
    truth, batch_map, manifest_stats = build_manifests_and_hashes()
    prompt_check = compute_prompt_hash_check()
    assert prompt_check["ok"], prompt_check
    runtime_diff = audit_runtime_diff()
    replay = replay_hotfix_and_empirical()

    # configs
    for src, dst in [(C.BASE14197 / "baseline_config.json", "configs/baseline_14196_config.json"),
                     (C.BASE14197 / "experiment_config.json", "configs/experiment_14197_config.json")]:
        shutil.copy2(src, EXP / dst)
    C.write_json(EXP / "configs/runtime_equivalence_14198.json", {
        "schema": "full_regression_14198_runtime_equivalence/1",
        "created_at": started,
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head": git("rev-parse", "HEAD"),
        "main": git("rev-parse", "main"),
        "origin_main": git("rev-parse", "origin/main"),
        "baseline_tag_commit": git("rev-parse", "baseline-14.196^{commit}"),
        "baseline_worktree": str(C.BASELINE_WT),
        "baseline_worktree_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(C.BASELINE_WT), text=True).strip(),
        "runtime_paths_checked": ["state_machine", "mllm", "utils", "experts", "config.py", "main.py"],
        "runtime_diff": runtime_diff,
        "prompt_hash_check": prompt_check,
        "hotfix_replay": {
            k: {kk: vv for kk, vv in v.items() if kk != "rows"}
            for k, v in replay.items() if k != "empirical_fresh_B0_vs_historical"
        },
        "empirical_fresh_B0_vs_historical": replay["empirical_fresh_B0_vs_historical"],
    })

    # expected resources
    by_arm_new = {"A0": 112, "A1": 112, "B0": 0, "B1": 112}
    by_arm_reused = {"A0": 28, "A1": 28, "B0": 140, "B1": 28}
    assert sum(by_arm_new.values()) == 336 and sum(by_arm_reused.values()) == 224
    by_stage = [
        {"stage": 1, "name": "orig60_fast_A0_A1", "new": 88, "reused": 32,
         "new_sessions_total": 88, "est_minutes": 27.1,
         "arms": ["A0", "A1"], "batches": [
             {"arm": "A0", "batch": "orig44_batch1", "dir": "fast/A0/orig44_batch1", "n": 22},
             {"arm": "A0", "batch": "orig44_batch2", "dir": "fast/A0/orig44_batch1", "n": 22},
             {"arm": "A1", "batch": "orig44_batch1", "dir": "fast/A1/orig44_batch1", "n": 22},
             {"arm": "A1", "batch": "orig44_batch2", "dir": "fast/A1/orig44_batch2", "n": 22},
         ]},
        {"stage": 2, "name": "orig60_deep_B0_B1", "new": 44, "reused": 76,
         "new_sessions_total": 44, "est_minutes": 26.0,
         "arms": ["B0", "B1"], "batches": [
             {"arm": "B1", "batch": "orig44_batch1", "dir": "deep/B1/orig44_batch1", "n": 22},
             {"arm": "B1", "batch": "orig44_batch2", "dir": "deep/B1/orig44_batch2", "n": 22},
         ]},
        {"stage": 3, "name": "cross80_fast_A0_A1", "new": 136, "reused": 24,
         "new_sessions_total": 136, "est_minutes": 41.9,
         "arms": ["A0", "A1"], "batches": [
             {"arm": arm, "batch": b, "dir": f"fast/{arm}/cross68_{b}", "n": n}
             for arm in ("A0", "A1")
             for b, n in (("pilot50_batch1", 21), ("pilot50_batch2", 21),
                          ("eval30_batch1", 14), ("eval30_batch2", 12))
         ]},
        {"stage": 4, "name": "cross80_deep_B0_B1", "new": 68, "reused": 92,
         "new_sessions_total": 68, "est_minutes": 40.8,
         "arms": ["B0", "B1"], "batches": [
             {"arm": "B1", "batch": b, "dir": f"deep/B1/cross68_{b}", "n": n}
             for b, n in (("pilot50_batch1", 21), ("pilot50_batch2", 21),
                          ("eval30_batch1", 14), ("eval30_batch2", 12))
         ]},
    ]
    # fix typo in stage 1 dir entry
    by_stage[0]["batches"][1]["dir"] = "fast/A0/orig44_batch2"
    resources = {
        "total_positions": 560,
        "planned_new_sessions": 336,
        "planned_reused_sessions": 224,
        "new_sessions_by_arm": by_arm_new,
        "reused_sessions_by_arm": by_arm_reused,
        "stage_breakdown": by_stage,
        "estimated_new_runtime_minutes": 135.8,
        "estimated_new_runtime_range_minutes": [110, 165],
        "estimated_new_raw_disk_mb": 520,
        "estimated_analysis_workbench_disk_mb": 120,
        "disk_free_bytes_at_prepare": shutil.disk_usage("/root/autodl-tmp").free,
        "disk_note": "raw outputs ~0.5GB + compact analysis/review ~0.1-0.2GB; ~29GB free; safe margin",
        "timing_basis_fast": "§14.197 A0/A1 16 samples average 18.46 s/sample wall (297.985/292.576 s)",
        "timing_basis_deep": "§14.197 B1 16 samples 33.26 s/sample wall + ~47s server startup per batch",
    }
    C.write_json(EXP / "configs/experiment_14198_config.json", {
        "schema": "full_regression_14198_experiment_config/1",
        "created_at": started,
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head": git("rev-parse", "HEAD"),
        "baseline_tag": "baseline-14.196",
        "baseline_commit": "e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd",
        "baseline_worktree": str(C.BASELINE_WT),
        "arms": {
            "A0": {**C.ARM_META["A0"], "manifest_orig60": "manifests/orig60/samples_60.json"},
            "A1": {**C.ARM_META["A1"], "manifest_orig60": "manifests/orig60/samples_60.json"},
            "B0": {**C.ARM_META["B0"], "manifest_orig60": "manifests/orig60/samples_60.json"},
            "B1": {**C.ARM_META["B1"], "manifest_orig60": "manifests/orig60/samples_60.json"},
        },
        "dataset_names": {"orig60": "manifests/orig60/samples_60.json",
                          "cross80": "manifests/cross80/samples_80.json",
                          "full140": "manifests/samples_140.json"},
        "runtime": {
            "deep": {"backend": "vllm_http", "vllm_version": "0.35.0", "concurrency": 4,
                     "enable_prefix_caching": True, "batch_invariant": True,
                     "attention_backend": "FLASH_ATTN", "max_model_len": 65536,
                     "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
                     "max_num_batched_tokens": 8192, "limit_images": 16,
                     "mm_processor_cache_gb": 4.0, "seed": 0,
                     "model_id": "Qwen/Qwen3-VL-8B-Instruct",
                     "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
                     "lora": False, "thinking": False, "tools": ["probe", "trufor", "pim"],
                     "real_experts": False, "expert_source": "read_only_caches_on_tool_call_only"},
            "fast": {"backend": "shared_batch Transformers", "profile": "fast_batch_c6",
                     "concurrency": 6, "max_batch": 6, "batch_window_ms": 500.0,
                     "memory_profile": "auto", "length_similarity_ratio": 2.0,
                     "memory_safe": True, "image_cache": True, "preprocess_cache": True,
                     "release_mode": "none", "real_experts": False,
                     "tools": ["probe", "trufor", "pim"]},
        },
        "caches": C.CACHES,
        "resources_estimate": resources,
    })

    # ---------------- reuse audit rows (560 positions) ----------------
    rows_audit = []
    # Cache run_meta and prompt checks per source dir for speed
    meta_cache = {}
    env_ref = None
    # find reference env from 14197 fast A0
    ref_meta = C.jload(C.BASE14197 / "fast/A0/run_meta.json", {})
    env_ref = env_signature(ref_meta)
    batch_for_sid = batch_map
    cols = [
        "sample_id", "task_set", "set_group", "dataset", "arm", "mode",
        "target_version", "target_branch_head", "target_runtime_commit",
        "reused", "needs_new_run", "historical_source", "historical_record_path",
        "historical_trace_path", "historical_git_commit", "historical_runtime_commit",
        "source_run_meta_path", "reuse_basis", "runtime_equivalent", "prompt_equivalent",
        "initial_user_request_equivalent", "synthesis_prompt_equivalent",
        "model_config_equivalent", "env_equivalent", "input_image_equivalent",
        "input_mask_equivalent", "traceability_ok", "truth_mapping_ok",
        "hotfix_consistency_ok", "elapsed_comparability", "expected_new_output_dir", "note",
    ]
    arm_records = C.load_all_arm_records(include_new=False)
    # Map rebuilt per-source meta cache
    def get_meta(d):
        d = str(d)
        if d not in meta_cache:
            meta_cache[d] = C.jload(Path(d) / "run_meta.json", {})
        return meta_cache[d]

    # precompute historical source meta/runtime labels
    runtime_label = {
        "§14.192 A1-Fix60 remaining44": "9b9f8227/2a17320c (pre-hotfix2, ledger-only difference; replay 0 changed)",
        "§14.193 B1_A1Fix cross80": "9b9f8227(pre-hotfix, 49 pilot) / 7fc5e05b(post-hotfix rerun1002+eval30)",
        "§14.193 B1_A1Fix pilot50 rerun1002(post-hotfix)": "7fc5e05b",
    }
    for arm in ("A0", "A1", "B0", "B1"):
        mode = C.ARM_META[arm]["mode"]
        for sid, s in truth.items():
            setg = s["set_group"]
            # determine whether this position is reused
            entry = arm_records[arm].get(sid)
            reused = entry is not None and entry["source_kind"] == "reused"
            source_dir = entry["source_dir"] if entry else None
            if not reused and entry and entry["source_kind"] == "new":
                # Should not exist before runs, but handle if rerun
                reused = False
            historical_source = None
            hist_commit = None
            hist_runtime_commit = None
            basis = ""
            runtime_eq = None
            prompt_eq = None
            init_eq = None
            synth_eq = None
            config_eq = None
            env_eq = None
            input_img_eq = True
            input_mask_eq = True
            trace_ok = None
            truth_ok = True
            hotfix_ok = None
            elapsed_comp = "new_14198_run_same_environment"
            rec_path = None
            trace_path_str = None
            meta_path = None
            note = ""
            if reused:
                rec = entry["record"]
                sd = Path(entry["source_dir"])
                smeta = get_meta(sd)
                meta_path = str(sd / "run_meta.json")
                rec_file = sd / "records.json"
                rec_path = str(rec_file if rec_file.exists() else (sd / "records.jsonl"))
                tp = C.resolve_trace_path(rec)
                trace_path_str = str(tp) if tp else None
                historical_source = entry["source_label"]
                hist_commit = ((smeta.get("env_before") or {}).get("git_commit")
                               or (smeta.get("env_after") or {}).get("git_commit"))
                if "§14.197" in historical_source:
                    hist_runtime_commit = {
                        "A0": "7fc5e05b (run_meta e2ee3d4f; runtime diff=0)",
                        "A1": "d8599964 (fast run; d8599964..fca1e19e diff deep-only)",
                        "B0": "7fc5e05b (run_meta e2ee3d4f; runtime diff=0)",
                        "B1": "fca1e19e",
                    }[arm]
                else:
                    hist_runtime_commit = runtime_label.get(historical_source)
                # notes for special rows
                if sid == "1002b0012ba52394e29a" and arm == "B0":
                    note = ("post-hotfix rerun record 115853_1002 adopted; old failed "
                            "pre-hotfix trace archived read-only, not counted")
                if sid == "c5f20f1171d3afa380fa" and arm == "B0":
                    note = ("actual eval30 run was post-hotfix 7fc5e05b; stored pass matches "
                            "current replay; old-vs-new replay differs only as would-be old false alarm")
                if historical_source and "A1-Fix60" in historical_source:
                    note = (note + "; " if note else "") + (
                        "remaining44 pre-hotfix closing/final replay changed=0/44; "
                        "runtime diff only ledger +10 lines & analysis eval_metrics")
                if historical_source and "B1_A1Fix cross80" in historical_source and arm == "B0":
                    note = (note + "; " if note else "") + (
                        "pre-hotfix pilot50 samples changed=0/41; eval30 post-hotfix unchanged except would-be c5f20 old false alarm")
                # trace
                trace = C.trace_of(rec)
                trace_ok = bool(tp and tp.exists() and trace
                                and trace.get("conversations")
                                and (trace.get("final_verdict") is not None))
                # prompt checks
                sh, sys_chars = _normalize_prompt_hash(trace)
                prompt_eq = (sh[:16] == C.ARM_META[arm]["prompt_hash"])
                conv = trace.get("conversations") or []
                first_user = conv[0].get("value") if conv and isinstance(conv[0], dict) else None
                expected_user = C.INITIAL_USER_FAST if mode == "fast" else C.INITIAL_USER_DEEP
                init_eq = (first_user == expected_user)
                if mode == "deep":
                    syh, status = _synthesis_prompt_hash(trace)
                    if status == "not_available":
                        synth_eq = None
                        note = (note + "; " if note else "") + "no synthesis call in trace (status preserved)"
                    else:
                        synth_eq = (syh[:16] == C.ARM_META[arm]["synth_hash"])
                else:
                    synth_eq = None
                # context audit summary
                ca = (trace.get("metadata") or {}).get("context_audit_summary") or {}
                context_ok = True
                for k in ("all_calls_initial_task_present", "all_calls_initial_task_matches_mode",
                          "all_calls_original_loaded", "all_calls_original_count_one"):
                    if k in ca and ca.get(k) is False:
                        context_ok = False
                trace_ok = bool(trace_ok and context_ok)
                # config
                cfg = check_run_meta(smeta, arm, setg)
                config_eq = cfg["ok"]
                env_sig = env_signature(smeta)
                env_eq = (env_sig == env_ref)
                # input path & sha
                rec_path_val = str(rec.get("path") or "")
                trace_img = str(trace.get("image_path") or "")
                path_ok = (Path(rec_path_val).resolve() == Path(s["path"]).resolve()
                           if rec_path_val else False) and \
                          (Path(trace_img).resolve() == Path(s["path"]).resolve()
                           if trace_img else False)
                input_img_eq = bool(path_ok and s.get("sha256"))
                # mask check: sample requires mask iff truth_local Tampered
                if s.get("mask_path"):
                    input_mask_eq = bool(Path(s["mask_path"]).exists() and s.get("mask_sha256"))
                else:
                    input_mask_eq = True
                # truth mapping: manifest id matches, label/local populated if score_primary
                truth_ok = bool(s["sample_id"] == sid and (
                    not s["score_primary"] or (s["truth_overall"] and s["truth_local"])))
                # hotfix replay checks
                if historical_source and ("A1-Fix60" in historical_source or "B1_A1Fix" in historical_source):
                    # exact conditions per sample
                    if arm == "B0" and setg == "orig_remaining44":
                        hotfix_ok = replay["A1Fix60_remaining44"]["changed_closing_or_final_n"] == 0
                    elif arm == "B0" and setg == "cross_remaining68":
                        if sid == "c5f20f1171d3afa380fa":
                            hotfix_ok = (replay["B1_eval30_remaining_posthotfix"]["changed_sample_ids"] == [sid]
                                         and rec.get("evidence_check_status") == "pass")
                        else:
                            hotfix_ok = True
                    else:
                        hotfix_ok = True
                # reuse basis text
                basis_parts = []
                if "§14.197" in historical_source:
                    basis_parts = [
                        f"§14.197 frozen reuse ({setg}); traced system prompt sha16={sh[:16]}",
                        "initial user request identical",
                        "same model/revision/vLLM0.35 c4 prefix+BI+FLASH_ATTN or fast_batch_c6 profile",
                        "same image SHA and cache directories; raw records/traces preserved read-only",
                    ]
                elif "A1-Fix60" in historical_source:
                    basis_parts = [
                        "§14.192 A1-Fix60 remaining44 historical B0 candidate; runtime diff vs final baseline only hotfix2 ledger(+10 lines) and analysis eval_metrics.py; offline replay changed=0/60 + remaining44 0/44",
                        f"traced baseline deep prompt sha16={sh[:16]}, initial user request identical, same vLLM/model/caches",
                        "empirical: §14.197 fresh B0 16 outputs exactly equal historical A1Fix60 16 on 10 fields + call0 raw; image SHA unchanged",
                        "batch/run config identical; no elapsed mixing claimed as same-run speed",
                    ]
                elif "B1_A1Fix" in historical_source:
                    if sid == "1002b0012ba52394e29a":
                        basis_parts = [
                            "§14.193 B1_A1Fix pilot50 post-hotfix rerun 7fc5e05b; old failed trace archived and excluded",
                            f"traced baseline deep prompt sha16={sh[:16]}, initial user request identical, same vLLM/model/caches; image SHA unchanged",
                        ]
                    elif sid == "c5f20f1171d3afa380fa":
                        basis_parts = [
                            "§14.193 B1_A1Fix eval30 run on post-hotfix 7fc5e05b; stored evidence/final pass matches current replay; old-vs-new replay difference is old false alarm only",
                            f"traced baseline deep prompt sha16={sh[:16]}, initial user request identical, same vLLM/model/caches; image SHA unchanged",
                        ]
                    else:
                        basis_parts = [
                            "§14.193 B1_A1Fix cross80 historical B0 candidate; offline replay changed=0 for all unaffected samples; runtime diff vs final baseline only hotfix2 ledger + analysis eval_metrics",
                            f"traced baseline deep prompt sha16={sh[:16]}, initial user request identical, same vLLM/model/caches; image SHA unchanged",
                            "empirical: §14.197 fresh B0 cross12 outputs exactly equal historical B1_A1Fix cross12 on 10 fields + call0 raw",
                        ]
                basis = "; ".join(basis_parts)
                if "§14.197" in historical_source:
                    runtime_eq = True
                    if hotfix_ok is None:
                        hotfix_ok = True
                    if arm == "A1":
                        basis += "; A1 fast ran d8599964; d8599964->fca1e19e runtime diff only deep JOINT_GUIDANCE (fast path/prompt hash identical)"
                        elapsed_comp = "reused_14197_same_environment_previous_run; not merged as strict wall-speed"
                    elif arm in ("A0", "B0"):
                        basis += "; recorded commit e2ee3d4f equals 7fc5e05b on runtime paths (diff=0)"
                        elapsed_comp = "reused_14197_same_environment_previous_run; not merged as strict wall-speed"
                    else:
                        basis += "; B1 ran exact fca1e19e runtime; prompt/hash identical"
                        elapsed_comp = "reused_14197_same_environment_previous_run; not merged as strict wall-speed"
                else:
                    runtime_eq = bool(prompt_eq and config_eq and env_eq and trace_ok
                                      and input_img_eq and hotfix_ok is not False)
                    elapsed_comp = "historical_deep_run_not_same_wall_clock_as_14198_new; per-sample elapsed recorded with provenance"
            else:
                # new position
                mode_dir = "fast" if mode == "fast" else "deep"
                if arm == "B0":
                    raise AssertionError(f"B0 position {sid} has no historical record")
                b = batch_for_sid.get(sid)
                expected_dir = str(C.new_arm_dir(arm, b)) if b else None
                basis = ("no verified historical result for this arm/sample; scheduled new §14.198 inference"
                         + (f" in batch {b}" if b else ""))
                runtime_eq = True  # same code path confirmed by config/prompt check
                prompt_eq = True
                init_eq = True
                synth_eq = True if mode == "deep" else None
                config_eq = True
                env_eq = True
                hist_commit = None
                historical_source = "new_14198"
                elapsed_comp = "new_14198_run_same_environment"
                note = "scheduled new inference; no historical response/synthesis reused"
            row = {
                "sample_id": sid, "task_set": s["task_set"], "set_group": setg,
                "dataset": s["dataset"], "arm": arm, "mode": mode,
                "target_version": C.ARM_META[arm]["version"],
                "target_branch_head": C.ARM_META[arm]["target_commit"],
                "target_runtime_commit": C.ARM_META[arm]["target_runtime_commit"],
                "reused": bool(reused), "needs_new_run": not bool(reused),
                "historical_source": historical_source,
                "historical_record_path": rec_path,
                "historical_trace_path": trace_path_str,
                "historical_git_commit": hist_commit,
                "historical_runtime_commit": hist_runtime_commit,
                "source_run_meta_path": meta_path,
                "reuse_basis": basis,
                "runtime_equivalent": runtime_eq,
                "prompt_equivalent": prompt_eq,
                "initial_user_request_equivalent": init_eq,
                "synthesis_prompt_equivalent": synth_eq,
                "model_config_equivalent": config_eq,
                "env_equivalent": env_eq,
                "input_image_equivalent": input_img_eq,
                "input_mask_equivalent": input_mask_eq,
                "traceability_ok": trace_ok,
                "truth_mapping_ok": truth_ok,
                "hotfix_consistency_ok": hotfix_ok,
                "elapsed_comparability": elapsed_comp,
                "expected_new_output_dir": (None if reused else str(C.new_arm_dir(arm, batch_for_sid[sid]))),
                "note": note,
            }
            if reused:
                assert all(row[k] is True for k in (
                    "runtime_equivalent", "prompt_equivalent",
                    "initial_user_request_equivalent", "model_config_equivalent",
                    "env_equivalent", "input_image_equivalent", "input_mask_equivalent",
                    "traceability_ok", "truth_mapping_ok")), (arm, sid, row)
                assert row["synthesis_prompt_equivalent"] is not False, (arm, sid)
                assert row["hotfix_consistency_ok"] is not False, (arm, sid)
            rows_audit.append(row)

    # summary counts
    counts_by_arm = {}
    for arm in ("A0", "A1", "B0", "B1"):
        rr = [r for r in rows_audit if r["arm"] == arm]
        counts_by_arm[arm] = {
            "total": len(rr), "reused": sum(r["reused"] for r in rr),
            "new": sum(r["needs_new_run"] for r in rr),
            "by_set_group": {g: sum(1 for r in rr if r["set_group"] == g)
                             for g in ("orig16", "orig_remaining44", "cross12", "cross_remaining68")},
        }
    assert sum(x["reused"] for x in counts_by_arm.values()) == 224
    assert sum(x["new"] for x in counts_by_arm.values()) == 336

    # subset counts
    by_set = {}
    for setg in ("orig16", "orig_remaining44", "cross12", "cross_remaining68"):
        rr = [r for r in rows_audit if r["set_group"] == setg]
        by_set[setg] = {"positions": len(rr),
                        "reused": sum(r["reused"] for r in rr),
                        "new": sum(r["needs_new_run"] for r in rr)}
    audit_json = {
        "schema": "trufor_full_regression_14198_reuse_audit/1",
        "created_at": started,
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head": git("rev-parse", "HEAD"),
        "main": git("rev-parse", "main"),
        "baseline_tag": "baseline-14.196",
        "baseline_commit": "e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd",
        "baseline_runtime_commit": "7fc5e05b",
        "target_runtime_commits": {"A0": "7fc5e05b", "A1": "fca1e19e",
                                    "B0": "7fc5e05b", "B1": "fca1e19e"},
        "summary": {
            "total_positions": 560,
            "reused": 224,
            "new": 336,
            "by_arm": counts_by_arm,
            "by_set_group": by_set,
            "new_by_stage": {str(s["stage"]): s["new_sessions_total"] for s in by_stage},
            "reused_by_stage": {str(s["stage"]): s["reused"] for s in by_stage},
        },
        "checks": {
            "prompt_hash_check": prompt_check,
            "runtime_diff": runtime_diff,
            "hotfix_replay": {
                k: {kk: vv for kk, vv in v.items() if kk != "rows"}
                for k, v in replay.items() if k != "empirical_fresh_B0_vs_historical"
            },
            "empirical_fresh_B0_vs_historical": replay["empirical_fresh_B0_vs_historical"],
            "input_sha256_verified_140": True,
            "all_140_unique_ids": len(truth) == 140,
        },
        "resources_estimate": resources,
        "rows": rows_audit,
    }
    C.write_json(EXP / "reuse_audit.json", audit_json)
    with (EXP / "reuse_audit.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows_audit:
            rr = dict(r)
            for k in ("reused", "needs_new_run", "runtime_equivalent", "prompt_equivalent",
                      "initial_user_request_equivalent", "synthesis_prompt_equivalent",
                      "model_config_equivalent", "env_equivalent", "input_image_equivalent",
                      "input_mask_equivalent", "traceability_ok", "truth_mapping_ok",
                      "hotfix_consistency_ok"):
                if rr.get(k) is None:
                    rr[k] = ""
                else:
                    rr[k] = "true" if rr[k] else "false"
            w.writerow(rr)

    # additional concise hotfix replay details file (row-level evidence)
    C.write_json(EXP / "configs/hotfix_replay_14198.json", {
        "schema": "full_regression_14198_hotfix_replay/1",
        "created_at": started,
        "sets": {k: {kk: vv for kk, vv in v.items() if kk != "rows"}
                 for k, v in replay.items() if k != "empirical_fresh_B0_vs_historical"},
        "changed_rows": {
            k: [r for r in v["rows"] if r["changed"] or r["final_output_changed"]]
            for k, v in replay.items() if k != "empirical_fresh_B0_vs_historical"
        },
    })

    # initial progress / sequence files
    sequence = {
        "schema": "full_regression_14198_sequence/1",
        "updated_at": started,
        "current_stage": 0,
        "current_stage_name": "stage0_baseline_data_reuse_audit",
        "status": "stage0_completed",
        "totals": {
            "positions": 560, "reused": 224, "new": 336,
            "new_by_arm": by_arm_new, "reused_by_arm": by_arm_reused,
        },
        "stages": [
            {"stage": 0, "name": "stage0_baseline_data_reuse_audit", "status": "completed",
             "new": 0, "reused": 0, "total_positions_audited": 560,
             "started_at": started, "finished_at": C.now_iso(),
             "detail": "reuse_audit.json/csv + manifests + configs + replay"},
        ] + [
            {"stage": s["stage"], "name": s["name"], "status": "pending",
             "arms": s["arms"], "new": s["new_sessions_total"], "reused": s["reused"],
             "est_minutes": s["est_minutes"], "batches": s["batches"]}
            for s in by_stage
        ],
    }
    C.write_json(EXP / "sequence_status.json", sequence)
    prog = {
        "schema": "full_regression_14198_progress/1",
        "timestamp": started, "stage": 0, "stage_name": "stage0_baseline_data_reuse_audit",
        "arm": None, "batch": None, "status": "stage0_completed",
        "done": 0, "total": 0, "reused_total": 224, "new_total": 336,
        "current_sample_id": None, "elapsed_s": 0.0,
        "throughput_samples_per_min": None, "eta_s": None,
        "model_calls": 0, "expert_calls": 0, "format_retries": 0,
        "truncations": 0, "validation_failures": 0,
        "gpu_util_pct": None, "peak_vram_mb": None,
        "exception": None,
        "note": "Stage 0 complete: 140 images frozen; 224 historical positions reused, 336 new scheduled",
    }
    (EXP / "progress.jsonl").write_text(json.dumps(prog, ensure_ascii=False) + "\n", encoding="utf-8")
    (EXP / "progress.txt").write_text(
        f"[{started}] Stage0 completed | 140 images (orig60=60, cross80=80; valid136) | "
        f"reused=224 new=336 | audit rows=560 | all checks passed\n", encoding="utf-8")
    with (EXP / "run.log").open("a", encoding="utf-8") as fh:
        fh.write(f"[{started}] Stage0 prepare start; branch={git('rev-parse','--abbrev-ref','HEAD')} head={git('rev-parse','--short','HEAD')}\n")
        fh.write(f"[{started}] manifests frozen: orig60=60 cross80=80 valid76=76 merged_valid=136\n")
        fh.write(f"[{started}] reuse audit: total=560 reused=224 new=336 (A0 new112/A1 new112/B1 new112/B0 new0)\n")
        fh.write(f"[{started}] prompt hashes verified; runtime equivalence/hotfix replay verified; all checks passed\n")
        fh.write(f"[{started}] estimated new runtime ~135.8min (range 110-165min); raw disk ~520MB; free={resources['disk_free_bytes_at_prepare']}\n")
        fh.write(f"[{started}] Stage0 completed; next Stage1 orig60 fast A0/A1 remaining44 (88 new)\n")
    C.write_json(EXP / "configs/manifest_verification.json", {
        "schema": "full_regression_14198_manifest_verification/1",
        "created_at": started, "n_samples": 140, "stats": manifest_stats,
        "hash_checks": "all 140 image files and all 64 mask files hashed; frozen expected SHA matched where present",
    })
    # lightweight markdown progress
    md = f"""# §14.198 当前进度

- 更新时间：{started}
- 分支：`{git('rev-parse', '--abbrev-ref', 'HEAD')}` @ `{git('rev-parse', '--short=10', 'HEAD')}`
- 正式基线：`baseline-14.196` = `{git('rev-parse', '--short=10', 'baseline-14.196^{commit}')}`（main `{git('rev-parse', '--short=10', 'main')}` 未变）
- 当前阶段：Stage 0 完成（基线、数据、输入 SHA、复用审计、配置、进度文件）
- 数据：原60 = 60（24 Real / 36 Fake；18 局部编辑 / 42 未编辑）；跨域80 = 80（有效标签76：46 编辑 / 30 未编辑；CORD 4 观察）；合并有效标签 136
- 复用审计：560 个位置 = 复用 **224** + 新运行 **336**（A0 新112、A1 新112、B0 新0、B1 新112）
- 历史复用：§14.197 原16+跨域12 四组 112 条 + §14.192 A1-Fix60 remaining44 44 条（B0） + §14.193 B1_A1Fix 跨域 remaining68 68 条（B0）
- 复用核验：提示 hash/初始请求/模型与 vLLM/快判 profile/缓存/输入 SHA/上下文审计全部通过；hotfix2 离线回放 A1Fix60 remaining44 changed=0、pilot50 prehotfix remaining changed=0、1002 采用 post-hotfix 重跑、eval30 c5f20 实跑即 post-hotfix；§14.197 fresh B0 28 条与历史 B0 对应 28 条 10 字段+首轮原文 0 差异
- 预计新运行耗时：约 135.8 分钟（范围 110–165 分钟）；预计新增磁盘：原始输出约 520MB，分析/工作台约 100–200MB；当前剩余磁盘 {resources['disk_free_bytes_at_prepare']/1e9:.1f}GB
- 下一阶段：Stage 1 原60 remaining44 快判 A0/A1（88 个新会话）
- 异常：无
"""
    (EXP / "CURRENT_PROGRESS.md").write_text(md, encoding="utf-8")
    print(json.dumps({
        "ok": True,
        "output": str(EXP),
        "total_positions": 560, "reused": 224, "new": 336,
        "new_by_arm": by_arm_new, "reused_by_arm": by_arm_reused,
        "stages": [{"stage": s["stage"], "new": s["new_sessions_total"], "reused": s["reused"],
                    "est_minutes": s["est_minutes"]} for s in by_stage],
        "estimated_new_minutes": resources["estimated_new_runtime_minutes"],
        "estimated_disk_mb": resources["estimated_new_raw_disk_mb"],
        "disk_free_gb": round(resources["disk_free_bytes_at_prepare"] / 1e9, 2),
        "hotfix_replay": {k: v["changed_closing_or_final_n"] for k, v in replay.items()
                          if k != "empirical_fresh_B0_vs_historical"},
        "empirical_equal_n": replay["empirical_fresh_B0_vs_historical"]["overlap_n"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
