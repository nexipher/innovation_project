#!/usr/bin/env python3
"""§14.199.7 Stages 2–5: run A1 fast, A3 fast, and merged B0B2 deep on eval260.

Per-batch resume, progress.jsonl/progress.txt, runtime/prompt/cache validation,
and stage stats.  Does not touch strategy or source code.  Stage 5 reuses the
merged B0B2 deep result (B0 == B2 under unified engineering; see Stage 0 proof).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
A1_ROOT = Path("/root/autodl-tmp/innovation_project_a1_14199_7")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REV = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"

STAGE_GROUPS = {2: "A1", 3: "A3", 4: "B0B2", 5: "B0B2_REUSE"}
STAGE_NAMES = {2: "A1_fast_260", 3: "A3_fast_260",
               4: "B0B2_deep_260", 5: "B2_reuse_equivalence"}
GROUP_DIR = {"A1": "fast/A1", "A3": "fast/A3", "B0B2": "deep/B0B2"}
GROUP_MODE = {"A1": "fast", "A3": "fast", "B0B2": "deep"}
GROUP_PROMPT = {"A1": "eca8554513fb3487", "A3": "de043e128315ba4f",
                "B0B2": "21814714f746a70f"}
GROUP_INITIAL_FILE = {"A1": "A1_fast_unified_initial_user.txt",
                      "A3": "A3_fast_initial_user.txt",
                      "B0B2": "B0B2_deep_unified_initial_user.txt"}


def ts() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    tmp.replace(p)


def sha16(text: str) -> str:
    import hashlib
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def append_log(stage: int, msg: str):
    line = f"[{ts()}] stage{stage} {msg}\n"
    for p in (EXP / "run.log", EXP / f"stage{stage}" / "run.log"):
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(line)
    print(line.rstrip(), flush=True)


def load_truth():
    d = jload(EXP / "manifests/offline_truth_14199_7.json")
    return d["truth"]


def load_jsonl(p):
    if not Path(p).exists():
        return []
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines()
            if x.strip()]


def load_records(out_dir: Path):
    p = out_dir / "records.json"
    if p.exists():
        d = jload(p)
        return d if isinstance(d, list) else (d.get("records") or [])
    p = out_dir / "records.jsonl"
    if p.exists():
        return load_jsonl(p)
    return []


def build_command(group: str, batch: int, out_dir: Path) -> tuple[list[str], dict]:
    man = EXP / "manifests/batches" / f"eval260_batch{batch:02d}.json"
    probe = EXP / "expert_measurements/probe_cache.json"
    cache = EXP / "expert_cache"
    root = A1_ROOT if group == "A1" else FIX
    arm = f"{group}_14199_7_batch{batch:02d}"
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    if GROUP_MODE[group] == "fast":
        env["FORENSIC_ALLOW_GPU"] = "1"
        cmd = [sys.executable, str(root / "scripts/run_fast_batch_c6.py"),
               "--samples", str(man), "--out", str(out_dir),
               "--probe-cache", str(probe), "--cache-dir", str(cache),
               "--arm", arm]
    else:
        cmd = [sys.executable, str(FIX / "scripts/run_vllm_14160.py"),
               "--samples", str(man), "--out", str(out_dir),
               "--mode", "deep", "--runtime", "vllm_http",
               "--concurrency", "4", "--arm", arm,
               "--vllm-bin", VLLM_BIN,
               "--model-id", MODEL_ID, "--model-revision", MODEL_REV,
               "--served-model-name", "qwen3-vl-8b",
               "--max-model-len", "65536", "--gpu-memory-utilization", "0.78",
               "--max-num-seqs", "4", "--max-num-batched-tokens", "8192",
               "--limit-images", "16", "--mm-processor-cache-gb", "4.0",
               "--enable-prefix-caching", "--batch-invariant",
               "--attention-backend", "FLASH_ATTN", "--seed", "0",
               "--cache-dir", str(cache), "--probe-cache", str(probe),
               "--log-submit-events"]
    return cmd, env


def expected_initial(group: str) -> str:
    return (EXP / "stage0/prompts" / GROUP_INITIAL_FILE[group]).read_text(
        encoding="utf-8").rstrip("\n")


_PIM_CACHE_INDEX = None


def _pim_cache_path_for(sid: str):
    global _PIM_CACHE_INDEX
    if _PIM_CACHE_INDEX is None:
        _PIM_CACHE_INDEX = {}
        p = EXP / "expert_measurements/C_pim/records.json"
        if p.exists():
            try:
                for r in jload(p):
                    if isinstance(r, dict) and r.get("sample_id"):
                        mp = (r.get("pim") or {}).get("map_cache_path")
                        if mp:
                            _PIM_CACHE_INDEX[str(r["sample_id"])] = str(mp)
            except Exception:  # noqa: BLE001
                _PIM_CACHE_INDEX = {}
    return _PIM_CACHE_INDEX.get(str(sid))


def validate_batch(out_dir: Path, group: str, batch: int, samples: list) -> dict:
    errors = []
    if not out_dir.exists():
        return {"ok": False, "errors": ["out_dir_missing"]}
    recs = load_records(out_dir)
    failures = []
    fp = out_dir / "failures.json"
    if fp.exists():
        try:
            f = jload(fp)
            failures = f if isinstance(f, list) else [f]
        except Exception:  # noqa: BLE001
            failures = []
    fpl = out_dir / "failures.jsonl"
    if fpl.exists():
        for line in fpl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                failures.append(json.loads(line))
    expected_ids = [s["sample_id"] for s in samples]
    by_id = {str(r.get("sample_id")): r for r in recs}
    if len(recs) != len(expected_ids):
        errors.append(f"records_count={len(recs)} expected={len(expected_ids)}")
    if set(by_id) != set(expected_ids):
        errors.append("sample_id_set_mismatch")
    if failures:
        errors.append(f"failures={len(failures)}")
    meta = jload(out_dir / "run_meta.json") if (out_dir / "run_meta.json").exists() else {}
    mode = GROUP_MODE[group]
    if mode == "fast":
        expected_meta = {
            "runtime": "shared_batch", "mode": "fast",
            "profile": "fast_batch_c6", "concurrency": 6,
            "max_batch": 6, "batch_window_ms": 500.0,
            "memory_safe": True, "image_cache": True,
            "preprocess_cache": True, "prefix_cache": False,
            "release_mode": "none", "real_experts": False,
        }
    else:
        expected_meta = {
            "runtime": "vllm_http", "backend": "vllm_http", "mode": "deep",
            "concurrency": 4, "vllm_version": "0.35.0",
            "model_id": MODEL_ID, "model_revision": MODEL_REV,
            "enable_prefix_caching": True, "batch_invariant": True,
            "attention_backend": "FLASH_ATTN", "max_model_len": 65536,
            "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
            "max_num_batched_tokens": 8192, "limit_images": 16,
            "mm_processor_cache_gb": 4.0, "seed": 0,
            "real_experts": False,
        }
    for k, v in expected_meta.items():
        if meta.get(k) != v:
            errors.append(f"run_meta.{k}={meta.get(k)!r} expected={v!r}")
    if str(meta.get("cache_dir")) != str(EXP / "expert_cache"):
        errors.append("run_meta.cache_dir_mismatch")
    if str(meta.get("probe_cache")) != str(EXP / "expert_measurements/probe_cache.json"):
        errors.append("run_meta.probe_cache_mismatch")
    if meta.get("samples") != expected_ids:
        errors.append("run_meta.samples_mismatch")
    if not str(meta.get("arm", "")).startswith(f"{group}_14199_7_"):
        errors.append(f"run_meta.arm_mismatch:{meta.get('arm')}")
    sample_map = {s["sample_id"]: s for s in samples}
    initial_user = expected_initial(group)
    try:
        from datetime import datetime as _dt
        batch_start_epoch = _dt.fromisoformat(str(meta.get("started_at"))).timestamp()
    except Exception:  # noqa: BLE001
        batch_start_epoch = None
    prompt_ok = init_ok = trace_ok = image_ok = final_ok = 0
    cached_true = uncached_telemetry = pim_verified_hits = cached_false_real = 0
    for sid, rec in by_id.items():
        tp = Path(str(rec.get("trace_path") or ""))
        if not tp.is_absolute():
            tp = FIX / tp
        if not tp.exists():
            errors.append(f"missing_trace:{sid}")
            continue
        tr = jload(tp)
        trace_ok += 1
        md = tr.get("metadata") or {}
        sp = ((md.get("system_prompt") or {}).get("text")
              if isinstance(md.get("system_prompt"), dict) else "")
        if sha16(sp) == GROUP_PROMPT[group]:
            prompt_ok += 1
        else:
            errors.append(f"prompt_hash:{sid}:{sha16(sp)}")
        conv = tr.get("conversations") or []
        first = conv[0].get("value") if conv and isinstance(conv[0], dict) else None
        if first == initial_user:
            init_ok += 1
        else:
            errors.append(f"initial_user:{sid}")
        tr_img = Path(str(tr.get("image_path") or ""))
        if tr_img.resolve() == Path(sample_map[sid]["path"]).resolve():
            image_ok += 1
        else:
            errors.append(f"image_path:{sid}")
        fv = tr.get("final_verdict")
        if isinstance(fv, dict) and fv.get("verdict"):
            final_ok += 1
        else:
            errors.append(f"missing_final_verdict:{sid}")
        for et in (rec.get("expert_timings") or []):
            if et.get("cached") is True:
                cached_true += 1
                continue
            uncached_telemetry += 1
            is_pim = (str(et.get("tool")) == "pim"
                      or str(et.get("source")) == "pim_expert")
            mp = _pim_cache_path_for(sid) if is_pim else None
            verified = False
            if mp and Path(mp).exists() and batch_start_epoch is not None:
                try:
                    verified = (Path(mp).stat().st_mtime <= batch_start_epoch + 5.0)
                except OSError:
                    verified = False
            if verified:
                # Known PIM telemetry artifact: PIMExpert._get_map() cache hits
                # return the cached map without appending a timing entry, so
                # SessionExpertProxy marks cached=False. Verify by cache file
                # existence + pre-batch mtime (a miss rewrites the npz).
                pim_verified_hits += 1
            else:
                cached_false_real += 1
    if cached_false_real:
        errors.append(f"expert_cache_misses={cached_false_real}")
    return {
        "ok": not errors,
        "errors": errors[:50],
        "n_errors": len(errors),
        "records": len(recs),
        "failures": len(failures),
        "prompt_ok": prompt_ok,
        "initial_ok": init_ok,
        "trace_ok": trace_ok,
        "image_path_ok": image_ok,
        "final_ok": final_ok,
        "expert_calls_cached": cached_true + pim_verified_hits,
        "expert_calls_cached_telemetry": cached_true,
        "expert_calls_uncached": cached_false_real,
        "expert_calls_uncached_telemetry": uncached_telemetry,
        "pim_cache_hits_verified_telemetry_false": pim_verified_hits,
        "run_meta_config": expected_meta,
        "wall_elapsed_s": meta.get("wall_elapsed_s"),
        "server_startup_s": meta.get("server_startup_s"),
        "gpu_summary": meta.get("gpu_summary"),
        "vllm_server_log": str(out_dir / "vllm_server.log")
        if (out_dir / "vllm_server.log").exists() else None,
    }


def is_system_failure(rec: dict) -> bool:
    if rec.get("verdict_validation_failed") is True:
        return True
    ab = (rec.get("abstention_reasons") or {}).get("overall") or {}
    if ab.get("abstention_kind") == "system_execution_failure":
        return True
    if ab.get("system_execution_failure") is True:
        return True
    if rec.get("halting_reason") in ("system_execution_failure",
                                     "inference_failure"):
        return True
    return False


def _int(v) -> int:
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    if isinstance(v, list):
        return len(v)
    if isinstance(v, dict):
        return len(v)
    return 0


def aggregate_progress(records: list, truth: dict, group: str,
                       batch_walls: dict | None = None) -> dict:
    primary = [r for r in records
               if (truth.get(str(r.get("sample_id"))) or {}).get("score_primary") is True]
    cord = [r for r in records
            if (truth.get(str(r.get("sample_id"))) or {}).get("score_primary") is False]
    counts = {"completed": len(records), "primary_completed": len(primary),
              "cord_completed": len(cord), "correct": 0, "wrong": 0,
              "active_abstain": 0, "system_failure": 0,
              "real_total": 0, "real_correct": 0, "real_fp": 0,
              "fake_total": 0, "fake_correct": 0, "fake_miss": 0,
              "local_tp": 0, "local_fp": 0, "local_fn": 0,
              "local_tn_correct": 0, "local_abstain": 0,
              "expert_calls": 0, "probe_calls": 0, "trufor_calls": 0,
              "pim_calls": 0, "format_retries": 0, "truncated_calls": 0,
              "protocol_violations": 0, "validation_failures": 0,
              "extra_final_only": 0, "budget_exhausted": 0,
              "synthesis_completed": 0, "synthesis_failed": 0}
    elapsed_list = []
    peak_vram = 0.0
    for rec in records:
        sid = str(rec.get("sample_id"))
        tr = truth.get(sid) or {}
        order = rec.get("executed_order") or []
        counts["expert_calls"] += int(rec.get("expert_calls") or len(order) or 0)
        counts["probe_calls"] += sum(1 for x in order if x == "probe")
        counts["trufor_calls"] += sum(1 for x in order if x == "trufor")
        counts["pim_calls"] += sum(1 for x in order if x == "pim")
        counts["format_retries"] += _int(rec.get("format_retries"))
        counts["truncated_calls"] += _int(rec.get("truncated_calls"))
        counts["protocol_violations"] += _int(rec.get("protocol_violations"))
        if rec.get("verdict_validation_failed"):
            counts["validation_failures"] += 1
        counts["extra_final_only"] += _int(rec.get("extra_final_only_count"))
        if rec.get("budget_exhausted") or rec.get("halting_reason") == "budget_exhausted":
            counts["budget_exhausted"] += 1
        if rec.get("synthesis_status") == "completed":
            counts["synthesis_completed"] += 1
        elif rec.get("synthesis_status") not in (None, "completed"):
            counts["synthesis_failed"] += 1
        if isinstance(rec.get("elapsed_s"), (int, float)):
            elapsed_list.append(float(rec["elapsed_s"]))
        if isinstance(rec.get("peak_vram_gb"), (int, float)):
            peak_vram = max(peak_vram, float(rec["peak_vram_gb"]))
        if tr.get("score_primary") is not True:
            continue
        label = tr.get("label")
        local_truth = tr.get("local")
        accepted = not is_system_failure(rec)
        verdict = rec.get("verdict")
        system_failure = not accepted
        active_abstain = accepted and verdict == "Uncertain"
        if label in ("Real", "Fake"):
            counts["real_total" if label == "Real" else "fake_total"] += 1
            if accepted and verdict == label:
                counts["correct"] += 1
                counts["real_correct" if label == "Real" else "fake_correct"] += 1
            elif accepted and verdict in ("Real", "Fake"):
                counts["wrong"] += 1
                if label == "Real":
                    counts["real_fp"] += 1
                else:
                    counts["fake_miss"] += 1
            elif active_abstain:
                counts["active_abstain"] += 1
            elif system_failure:
                counts["system_failure"] += 1
        if local_truth in ("Tampered", "Not tampered") and accepted:
            local_pred = rec.get("local_manipulation")
            if local_truth == "Tampered":
                if local_pred == "Tampered":
                    counts["local_tp"] += 1
                elif local_pred == "Uncertain" or local_pred is None:
                    counts["local_abstain"] += 1
                else:
                    counts["local_fn"] += 1
            else:
                if local_pred == "Not tampered":
                    counts["local_tn_correct"] += 1
                elif local_pred == "Tampered":
                    counts["local_fp"] += 1
                elif local_pred == "Uncertain" or local_pred is None:
                    counts["local_abstain"] += 1
    counts["elapsed_mean_s"] = round(sum(elapsed_list) / len(elapsed_list), 3) if elapsed_list else None
    if elapsed_list:
        s = sorted(elapsed_list)
        counts["elapsed_p50_s"] = round(s[len(s) // 2], 3)
    else:
        counts["elapsed_p50_s"] = None
    counts["peak_vram_gb_record"] = round(peak_vram, 3)
    if batch_walls:
        counts["batch_wall_sum_s"] = round(sum(
            float(v.get("wall_elapsed_s") or 0) for v in batch_walls.values()), 3)
        counts["server_startup_sum_s"] = round(sum(
            float(v.get("server_startup_s") or 0) for v in batch_walls.values()), 3)
        peaks = [float(((v.get("gpu_summary") or {}).get("peak_used_mb") or 0))
                 for v in batch_walls.values() if isinstance(v.get("gpu_summary"), dict)]
        counts["peak_vram_gb_batch"] = round(max(peaks, default=0) / 1024.0, 3)
    return counts


def update_progress(stage: int, group: str, status: str, batch_done: int = 0,
                    batches_total: int = 13, counts: dict | None = None,
                    eta_s: float | None = None, extra: dict | None = None):
    counts = counts or {}
    now = ts()
    stage_dir = EXP / f"stage{stage}"
    stage_dir.mkdir(parents=True, exist_ok=True)
    rec = {
        "schema": "eval260_progress_14199_7/1",
        "timestamp": now,
        "stage": stage,
        "stage_name": STAGE_NAMES[stage],
        "group": group,
        "status": status,
        "batches_done": batch_done,
        "batches_total": batches_total,
        "current_batch": batch_done if status == "completed" else min(batches_total, batch_done + 1),
        "eta_s": round(eta_s, 1) if isinstance(eta_s, (int, float)) else None,
        **counts,
        **(extra or {}),
    }
    with (EXP / "progress.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    # Rewrite human-readable progress from stage status files.
    lines = ["§14.199.7 eval260 version selection progress",
             f"updated_at: {now}",
             ""]
    for s in (2, 3, 4, 5):
        sf = EXP / f"stage{s}/stage_status.json"
        if not sf.exists():
            lines.append(f"Stage {s} ({STAGE_NAMES[s]}): pending")
            continue
        st = jload(sf)
        c = st.get("counts") or {}
        lines.append(
            f"Stage {s} ({STAGE_NAMES[s]}): {st.get('status')} "
            f"batches {st.get('batches_done')}/{st.get('batches_total')} "
            f"completed {c.get('completed', 0)}/260"
            + (f" [primary250 {c.get('primary_completed', 0)}, CORD10 {c.get('cord_completed', 0)}]"
               if c else ""))
        if c:
            lines.append(
                "  primary250: correct={} wrong={} abstain={} system_failure={} "
                "RealFP={} FakeMiss={}".format(
                    c.get("correct", 0), c.get("wrong", 0),
                    c.get("active_abstain", 0), c.get("system_failure", 0),
                    c.get("real_fp", 0), c.get("fake_miss", 0)))
            lines.append(
                "  cost/quality: expert_calls={} PIM={} localTP/FP/FN={}/{}/{} "
                "format_retries={} trunc={} validation_failures={} "
                "peak_vram={}GB elapsed_sum={}s wall_sum={}s ETA={}s".format(
                    c.get("expert_calls", 0), c.get("pim_calls", 0),
                    c.get("local_tp", 0), c.get("local_fp", 0), c.get("local_fn", 0),
                    c.get("format_retries", 0), c.get("truncated_calls", 0),
                    c.get("validation_failures", 0),
                    c.get("peak_vram_gb_batch") or c.get("peak_vram_gb_record"),
                    c.get("elapsed_sum_s", ""), c.get("batch_wall_sum_s", ""),
                    st.get("eta_s")))
        else:
            lines.append(f"  status_detail: {st.get('detail', '')}")
    (EXP / "progress.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return rec


def stage_status(stage: int, group: str, payload: dict):
    stage_dir = EXP / f"stage{stage}"
    jwrite(stage_dir / "stage_status.json", payload)
    jwrite(stage_dir / f"stage{stage}_{group}_stats.json", payload)


def run_stage(stage: int, max_batch: int = 13) -> int:
    group = STAGE_GROUPS[stage]
    if stage == 5:
        return reuse_b2(stage)
    stage_dir = EXP / f"stage{stage}"
    stage_dir.mkdir(parents=True, exist_ok=True)
    group_dir = EXP / GROUP_DIR[group]
    group_dir.mkdir(parents=True, exist_ok=True)
    truth = load_truth()
    manifest_all = jload(EXP / "manifests/samples_260_anonymous.json")["samples"]
    batches = jload(EXP / "manifests/batches/eval260_batch01.json")
    status_path = stage_dir / "stage_status.json"
    prev = jload(status_path) if status_path.exists() else {}
    started_epoch = prev.get("started_epoch") or time.time()
    try:
        from zoneinfo import ZoneInfo
        started_at = datetime.fromtimestamp(started_epoch, ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    except Exception:  # noqa: BLE001
        started_at = ts()

    all_records = []
    batch_meta = {}
    batch_index = []
    batch_walls = {}
    for batch in range(1, min(13, max_batch) + 1):
        samples = jload(EXP / "manifests/batches" / f"eval260_batch{batch:02d}.json")["samples"]
        out_dir = group_dir / f"eval260_batch{batch:02d}"
        val = validate_batch(out_dir, group, batch, samples) if out_dir.exists() else {"ok": False}
        if val.get("ok") and (out_dir / "records.json").exists():
            jwrite(out_dir / "validation.json", val)
            append_log(stage, f"{group} batch {batch:02d} resume: already complete ({val['records']} records)")
            recs = load_records(out_dir)
            all_records.extend(recs)
            batch_meta[batch] = val
            batch_walls[batch] = val
            batch_index.append({"batch": batch, "dir": str(out_dir), "status": "reused_complete",
                                "records": len(recs), "ok": True,
                                **{k: val.get(k) for k in (
                                    "prompt_ok", "initial_ok", "trace_ok",
                                    "image_path_ok", "final_ok",
                                    "expert_calls_cached", "expert_calls_uncached",
                                    "wall_elapsed_s", "server_startup_s",
                                    "gpu_summary")}})
            continue
        if out_dir.exists():
            # Partial/failed previous attempt: preserve it, never silently mix.
            tag = datetime.now().strftime("%Y%m%d_%H%M%S")
            dest = out_dir.with_name(out_dir.name + f".partial_{tag}")
            out_dir.rename(dest)
            append_log(stage, f"{group} batch {batch:02d} preserved incomplete dir -> {dest.name}")
        cmd, env = build_command(group, batch, out_dir)
        append_log(stage, f"{group} batch {batch:02d} start: {' '.join(cmd)}")
        log_path = stage_dir / f"{group}_batch{batch:02d}.log"
        t0 = time.time()
        with log_path.open("a", encoding="utf-8") as logf:
            logf.write(f"[{ts()}] CMD: {' '.join(cmd)}\n")
            logf.flush()
            rc = subprocess.call(cmd, cwd=str(A1_ROOT if group == "A1" else FIX),
                                 env=env, stdout=logf, stderr=subprocess.STDOUT)
        wall_sub = round(time.time() - t0, 3)
        if rc != 0:
            tail = ""
            try:
                tail = "\n".join(log_path.read_text(encoding="utf-8",
                                                    errors="replace").splitlines()[-40:])
            except Exception:  # noqa: BLE001
                pass
            oom = bool(re.search(r"out of memory|OutOfMemory|CUDA error.*memory|OOM",
                                 tail, re.I))
            detail = f"batch {batch:02d} failed rc={rc} oom={oom}; partial preserved at {out_dir}"
            append_log(stage, f"{group} {detail}")
            payload = {
                "schema": "eval260_stage_status_14199_7/1",
                "stage": stage, "stage_name": STAGE_NAMES[stage], "group": group,
                "status": "needs_attention", "detail": detail,
                "started_at": started_at, "started_epoch": started_epoch,
                "updated_at": ts(), "batches_done": batch - 1,
                "batches_total": 13, "current_batch": batch,
                "eta_s": None, "counts": aggregate_progress(
                    all_records, truth, group, batch_walls),
            }
            stage_status(stage, group, payload)
            update_progress(stage, group, "needs_attention", batch - 1, 13,
                            payload["counts"], None,
                            {"error": detail, "oom": oom,
                             "log_tail": tail[-1500:]})
            return 2
        val = validate_batch(out_dir, group, batch, samples)
        jwrite(out_dir / "validation.json", val)
        if not val.get("ok"):
            detail = f"batch {batch:02d} validation failed: {val.get('errors')[:5]}"
            append_log(stage, f"{group} {detail}")
            payload = {
                "schema": "eval260_stage_status_14199_7/1",
                "stage": stage, "stage_name": STAGE_NAMES[stage], "group": group,
                "status": "needs_attention", "detail": detail,
                "started_at": started_at, "started_epoch": started_epoch,
                "updated_at": ts(), "batches_done": batch - 1,
                "batches_total": 13, "current_batch": batch,
                "eta_s": None, "counts": aggregate_progress(
                    all_records, truth, group, batch_walls),
            }
            stage_status(stage, group, payload)
            update_progress(stage, group, "needs_attention", batch - 1, 13,
                            payload["counts"], None, {"error": detail})
            return 2
        recs = load_records(out_dir)
        all_records.extend(recs)
        batch_meta[batch] = val
        batch_walls[batch] = val
        batch_index.append({"batch": batch, "dir": str(out_dir), "status": "completed",
                            "records": len(recs), "ok": True,
                            "subprocess_wall_s": wall_sub,
                            **{k: val.get(k) for k in (
                                "prompt_ok", "initial_ok", "trace_ok",
                                "image_path_ok", "final_ok",
                                "expert_calls_cached", "expert_calls_uncached",
                                "wall_elapsed_s", "server_startup_s",
                                "gpu_summary")}})
        counts = aggregate_progress(all_records, truth, group, batch_walls)
        # ETA from average batch wall of completed batches.
        walls = [float(v.get("wall_elapsed_s") or 0) for v in batch_walls.values()]
        avg_wall = sum(walls) / len(walls) if walls else None
        eta = avg_wall * (13 - batch) if avg_wall is not None else None
        counts["elapsed_sum_s"] = round(sum(
            float((v.get("wall_elapsed_s") or 0)) for v in batch_walls.values()), 3)
        payload = {
            "schema": "eval260_stage_status_14199_7/1",
            "stage": stage, "stage_name": STAGE_NAMES[stage], "group": group,
            "status": "running" if batch < 13 else "completed",
            "detail": f"batch {batch:02d} completed",
            "started_at": started_at, "started_epoch": started_epoch,
            "updated_at": ts(), "batches_done": batch,
            "batches_total": 13, "current_batch": batch if batch == 13 else batch + 1,
            "eta_s": round(eta, 1) if eta is not None else None,
            "counts": counts,
            "batches": batch_index,
        }
        stage_status(stage, group, payload)
        update_progress(stage, group,
                        "completed" if batch == 13 else "running",
                        batch, 13, counts, eta,
                        {"batch_validation_ok": True})
        append_log(stage, f"{group} batch {batch:02d} done: records={len(recs)} wall={wall_sub}s "
                          f"prompt={val.get('prompt_ok')}/20 init={val.get('initial_ok')}/20 "
                          f"cache_calls={val.get('expert_calls_cached')} "
                          f"primary correct={counts['correct']} wrong={counts['wrong']} "
                          f"abstain={counts['active_abstain']} sf={counts['system_failure']} "
                          f"expert={counts['expert_calls']} pim={counts['pim_calls']} "
                          f"localTP/FP={counts['local_tp']}/{counts['local_fp']}")
    if max_batch < 13:
        counts = aggregate_progress(all_records, truth, group, batch_walls)
        counts["elapsed_sum_s"] = round(sum(
            float((v.get("wall_elapsed_s") or 0)) for v in batch_walls.values()), 3)
        payload = {
            "schema": "eval260_stage_status_14199_7/1",
            "stage": stage, "stage_name": STAGE_NAMES[stage], "group": group,
            "status": "paused_partial", "detail": f"stopped after batch {max_batch} by --max-batch",
            "started_at": started_at, "started_epoch": started_epoch,
            "updated_at": ts(), "batches_done": min(13, max_batch),
            "batches_total": 13, "current_batch": min(13, max_batch) + 1,
            "eta_s": None, "counts": counts, "batches": batch_index,
        }
        stage_status(stage, group, payload)
        update_progress(stage, group, "paused_partial", min(13, max_batch), 13,
                        counts, None, {"max_batch": max_batch})
        return 0
    # final summary
    counts = aggregate_progress(all_records, truth, group, batch_walls)
    counts["elapsed_sum_s"] = round(sum(
        float((v.get("wall_elapsed_s") or 0)) for v in batch_walls.values()), 3)
    counts["expert_calls_cached"] = sum(int(v.get("expert_calls_cached") or 0)
                                        for v in batch_walls.values())
    counts["expert_calls_uncached"] = sum(int(v.get("expert_calls_uncached") or 0)
                                          for v in batch_walls.values())
    payload = {
        "schema": "eval260_stage_summary_14199_7/1",
        "stage": stage, "stage_name": STAGE_NAMES[stage], "group": group,
        "status": "completed", "detail": "all 13 batches complete and validated",
        "started_at": started_at, "started_epoch": started_epoch,
        "updated_at": ts(), "finished_at": ts(),
        "batches_done": 13, "batches_total": 13, "current_batch": 13,
        "eta_s": 0.0, "counts": counts, "batches": batch_index,
        "validation_ok": len(all_records) == 260
        and len({r["sample_id"] for r in all_records}) == 260
        and all(b.get("ok") for b in batch_index),
    }
    stage_status(stage, group, payload)
    jwrite(group_dir / "index.json", {
        "schema": "eval260_group_index_14199_7/1",
        "stage": stage, "group": group, "mode": GROUP_MODE[group],
        "prompt_hash": GROUP_PROMPT[group],
        "n_batches": 13, "n_records": len(all_records),
        "primary250": 250, "cord10": 10,
        "status": "completed",
        "batches": batch_index,
        "counts": counts,
    })
    update_progress(stage, group, "completed", 13, 13, counts, 0.0,
                    {"validation_ok": payload["validation_ok"]})
    append_log(stage, f"{group} STAGE {stage} COMPLETE records={len(all_records)} primary="
                      f"{counts['correct']}/{counts['primary_completed']} "
                      f"expert={counts['expert_calls']} wall_sum={counts['elapsed_sum_s']}s")
    return 0


def reuse_b2(stage: int) -> int:
    """Stage 5: reuse merged B0B2 deep results for B2 (and B0)."""
    deep_status_path = EXP / "stage4/stage_status.json"
    if not deep_status_path.exists():
        print("stage4 deep B0B2 status missing; run stage 4 first")
        return 2
    deep = jload(deep_status_path)
    if deep.get("status") != "completed" or deep.get("batches_done") != 13:
        print(f"stage4 deep B0B2 not complete: {deep.get('status')}")
        return 2
    stage_dir = EXP / "stage5"
    stage_dir.mkdir(parents=True, exist_ok=True)
    counts = deep.get("counts") or {}
    reuse = {
        "schema": "eval260_stage5_B2_reuse_14199_7/1",
        "stage": 5, "stage_name": STAGE_NAMES[5],
        "group": "B2", "canonical_shared_group": "B0B2",
        "status": "completed", "updated_at": ts(),
        "equivalent_to_stage4": True,
        "source_stage": 4,
        "source_status_file": str(deep_status_path),
        "equivalence_proof": str(EXP / "stage0/proof/B0_B2_equivalence.json"),
        "reason": "B0 and B2 are fully equivalent under §14.199.6 unified engineering; "
                  "the shared deep run is reused once for both columns, as required.",
        "batches_done": 13, "batches_total": 13,
        "counts": counts,
        "reused_group_map": {"B0": "B0B2", "B2": "B0B2"},
    }
    jwrite(stage_dir / "stage_status.json", reuse)
    jwrite(stage_dir / "stage5_B2_reuse_stats.json", reuse)
    jwrite(stage_dir / "stage5_B2_reuse.json", reuse)
    update_progress(5, "B2", "completed", 13, 13, counts, 0.0,
                    {"reused_from_stage4": True, "canonical_shared_group": "B0B2"})
    append_log(5, "B2 STAGE 5 REUSE: reused merged B0B2 deep results (equivalent under unified fixes)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, choices=(2, 3, 4, 5), required=True)
    ap.add_argument("--max-batch", type=int, default=13)
    args = ap.parse_args()
    return run_stage(args.stage, max_batch=args.max_batch)


if __name__ == "__main__":
    raise SystemExit(main())
