#!/usr/bin/env python3
"""§14.186 sequential remaining44 A0/A1 batch runner (22 + 22 per arm).

Keeps all runtime/prompt/config code unchanged.  Starts a fresh vLLM server per
22-sample batch via the frozen §14.185 runner, updates progress + stage stats
after every batch, and stops on any error/failure.  A0 runs from the clean
main-7a353523 detached worktree; A1 runs from the clean 546b18d2 worktree.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/original_image_context_14185_20261223"
A0_CWD = Path("/root/autodl-tmp/innovation_project_a0_14185")
A1_CWD = Path("/root/autodl-tmp/innovation_project_a1_14186")
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REV = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
CACHE_DIR = "/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache"
PROBE_CACHE = ("/root/autodl-tmp/innovation_project/sft_data/"
               "inference_acceleration_14165_20261221/expert_cache/probe_cache.json")
PROGRESS_LOG = EXP / "remaining44_run_14186.log"
PROGRESS_JSON = EXP / "progress_14186.json"
PROGRESS_MD = EXP / "progress_14186.md"

BATCHES = [
    ("A0", "batch1", A0_CWD, "A0_deep_vllm_d_14186_rem44_b1"),
    ("A0", "batch2", A0_CWD, "A0_deep_vllm_d_14186_rem44_b2"),
    ("A1", "batch1", A1_CWD, "A1_deep_vllm_d_14186_rem44_b1"),
    ("A1", "batch2", A1_CWD, "A1_deep_vllm_d_14186_rem44_b2"),
]


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S %Z")


def say(msg: str):
    line = f"[{now()}] {msg}"
    print(line, flush=True)
    with PROGRESS_LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def load_records_jsonl(path: Path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def batch_dirs(arm: str):
    return [EXP / f"{arm}_remaining44" / b for b in ("batch1", "batch2")]


def arm_all_records(arm: str):
    """Return records map for all completed samples of this arm (16 + rem44)."""
    samples60 = load_json(EXP / "manifests/samples_60_original.json")["samples"]
    order = {s["sample_id"]: i for i, s in enumerate(samples60)}
    recs = []
    recs.extend(load_records_jsonl(EXP / f"{arm}_16/records.jsonl"))
    for d in batch_dirs(arm):
        recs.extend(load_records_jsonl(d / "records.jsonl"))
    recs.sort(key=lambda r: order.get(r.get("sample_id"), 10**9))
    return recs


def _metrics_for(arm: str, sample_map: dict, recs: list):
    by_id = {r["sample_id"]: r for r in recs if r.get("sample_id")}
    overall_ok = overall_abstain = real_fp = real_abstain = 0
    local_ok = tp = fp = fn = unc = 0
    elapsed = []
    for sid, r in by_id.items():
        s = sample_map[sid]
        truth_o, truth_l = s["label"], s["local_manipulation"]
        po, pl = r.get("verdict"), r.get("local_manipulation")
        if po == truth_o:
            overall_ok += 1
        if po == "Uncertain":
            overall_abstain += 1
        if truth_o == "Real" and po == "Fake":
            real_fp += 1
        if truth_o == "Real" and po == "Uncertain":
            real_abstain += 1
        if pl == truth_l:
            local_ok += 1
        edited = truth_l == "Tampered"
        if edited and pl == "Tampered":
            tp += 1
        if not edited and pl == "Tampered":
            fp += 1
        if edited and pl != "Tampered":
            fn += 1
        if pl == "Uncertain":
            unc += 1
        if isinstance(r.get("elapsed_s"), (int, float)):
            elapsed.append(float(r["elapsed_s"]))
    n = len(by_id)
    return {
        "records": n,
        "overall_correct": overall_ok,
        "overall_accuracy": round(overall_ok / n, 4) if n else None,
        "overall_abstain": overall_abstain,
        "real_fp": real_fp,
        "real_abstain": real_abstain,
        "local_correct": local_ok,
        "local_accuracy": round(local_ok / n, 4) if n else None,
        "local_tp": tp,
        "local_fp": fp,
        "local_fn": fn,
        "local_uncertain": unc,
        "elapsed_total_s": round(sum(elapsed), 3),
        "elapsed_mean_s": round(sum(elapsed) / len(elapsed), 3) if elapsed else None,
    }


def combine_arm(arm: str):
    """Combine completed batch records/perf/failures into top-level arm dir."""
    samples44 = load_json(EXP / "manifests/samples_remaining44_abs.json")["samples"]
    sid_order = [s["sample_id"] for s in samples44]
    top = EXP / f"{arm}_remaining44"
    top.mkdir(parents=True, exist_ok=True)
    batch_recs = {}
    perf_lines = []
    failure_lines = []
    batch_meta = []
    for d in batch_dirs(arm):
        if (d / "records.jsonl").exists():
            for r in load_records_jsonl(d / "records.jsonl"):
                batch_recs[r["sample_id"]] = r
            if (d / "perf_calls.jsonl").exists():
                perf_lines.extend(d.joinpath("perf_calls.jsonl").read_text(
                    encoding="utf-8").splitlines())
            if (d / "failures.jsonl").exists():
                failure_lines.extend(d.joinpath("failures.jsonl").read_text(
                    encoding="utf-8").splitlines())
            meta = load_json(d / "run_meta.json", {})
            batch_meta.append({
                "batch": d.name,
                "started_at": meta.get("started_at"),
                "finished_at": meta.get("finished_at"),
                "wall_elapsed_s": meta.get("wall_elapsed_s"),
                "n_records": meta.get("n_records"),
                "n_failures": meta.get("n_failures"),
                "gpu_summary": meta.get("gpu_summary"),
                "run_meta": str((d / "run_meta.json").relative_to(ROOT)),
            })
    recs = [batch_recs[sid] for sid in sid_order if sid in batch_recs]
    # top-level combined records in manifest order
    (top / "records.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs),
        encoding="utf-8")
    (top / "records.json").write_text(
        json.dumps(recs, ensure_ascii=False), encoding="utf-8")
    (top / "perf_calls.jsonl").write_text(
        ("\n".join(x for x in perf_lines if x.strip()) + "\n") if perf_lines else "",
        encoding="utf-8")
    (top / "failures.jsonl").write_text(
        ("\n".join(x for x in failure_lines if x.strip()) + "\n") if failure_lines else "",
        encoding="utf-8")
    (top / "failures.json").write_text(
        json.dumps([json.loads(x) for x in failure_lines if x.strip()],
                   ensure_ascii=False), encoding="utf-8")
    # aggregate top-level run_meta for analyzer/config
    metas = [load_json(d / "run_meta.json", {}) for d in batch_dirs(arm)
             if (d / "run_meta.json").exists()]
    if metas:
        m0 = metas[0]
        starts = [m.get("started_at") for m in metas if m.get("started_at")]
        finishes = [m.get("finished_at") for m in metas if m.get("finished_at")]
        gpus = [m.get("gpu_summary") for m in metas if m.get("gpu_summary")]
        n_total = sum(g.get("n", 0) for g in gpus)
        mean_mem = (sum(g.get("mem_used_mb_mean", 0) * g.get("n", 0)
                        for g in gpus) / n_total) if n_total else None
        mean_util = (sum(g.get("gpu_util_mean", 0) * g.get("n", 0)
                         for g in gpus) / n_total) if n_total else None
        gpu_combined = None
        if gpus:
            gpu_combined = {
                "n": n_total,
                "interval_s": gpus[0].get("interval_s"),
                "gpu_util_mean": round(mean_util, 2) if mean_util is not None else None,
                "gpu_util_max": max(g.get("gpu_util_max") or 0 for g in gpus),
                "mem_used_mb_mean": round(mean_mem, 1) if mean_mem is not None else None,
                "mem_used_mb_max": max(g.get("mem_used_mb_max") or 0 for g in gpus),
                "mem_total_mb": max(g.get("mem_total_mb") or 0 for g in gpus),
                "note": "weighted mean/pooled max across batches; per-batch summaries above",
            }
        combined = {
            "schema": "original_image_context_14186_combined_run_meta/1",
            "arm": m0.get("arm"),
            "combined_from_batches": batch_meta,
            "runtime": m0.get("runtime"), "backend": m0.get("backend"),
            "mode": m0.get("mode"), "concurrency": m0.get("concurrency"),
            "model_id": m0.get("model_id"),
            "model_revision": m0.get("model_revision"),
            "served_model_name": m0.get("served_model_name"),
            "vllm_version": m0.get("vllm_version"),
            "server_cmd": m0.get("server_cmd"),
            "enable_prefix_caching": m0.get("enable_prefix_caching"),
            "batch_invariant": m0.get("batch_invariant"),
            "attention_backend": m0.get("attention_backend"),
            "max_model_len": m0.get("max_model_len"),
            "gpu_memory_utilization": m0.get("gpu_memory_utilization"),
            "max_num_seqs": m0.get("max_num_seqs"),
            "max_num_batched_tokens": m0.get("max_num_batched_tokens"),
            "limit_images": m0.get("limit_images"),
            "mm_processor_cache_gb": m0.get("mm_processor_cache_gb"),
            "seed": m0.get("seed"), "cache_dir": m0.get("cache_dir"),
            "probe_cache": m0.get("probe_cache"),
            "log_submit_events": m0.get("log_submit_events"),
            "samples": [s["sample_id"] for s in samples44],
            "started_at": min(starts) if starts else None,
            "finished_at": max(finishes) if finishes else None,
            "wall_elapsed_s": round(sum((m.get("wall_elapsed_s") or 0)
                                        for m in metas), 3),
            "n_records": len(recs), "n_failures": len([x for x in failure_lines if x.strip()]),
            "gpu_summary": gpu_combined,
            "env_before": m0.get("env_before"),
        }
        (top / "run_meta.json").write_text(
            json.dumps(combined, ensure_ascii=False, indent=2), encoding="utf-8")
    return recs


def update_progress():
    samples = load_json(EXP / "manifests/samples_60_original.json")["samples"]
    sample_map = {s["sample_id"]: s for s in samples}
    arms = {}
    rec_maps = {}
    for arm in ("A0", "A1"):
        recs = arm_all_records(arm)
        rec_maps[arm] = {r["sample_id"]: r for r in recs}
        arms[arm] = _metrics_for(arm, sample_map, recs)
        arms[arm]["completed_ids"] = len(rec_maps[arm])
    common = sorted(set(rec_maps["A0"]) & set(rec_maps["A1"]),
                    key=lambda x: [s["sample_id"] for s in samples].index(x))
    paired = {
        "common_samples": len(common),
        "overall_same": sum(1 for sid in common if
                            rec_maps["A0"][sid].get("verdict")
                            == rec_maps["A1"][sid].get("verdict")),
        "local_same": sum(1 for sid in common if
                          rec_maps["A0"][sid].get("local_manipulation")
                          == rec_maps["A1"][sid].get("local_manipulation")),
        "local_changed_ids": [
            sid for sid in common
            if rec_maps["A0"][sid].get("local_manipulation")
            != rec_maps["A1"][sid].get("local_manipulation")],
        "verdict_changed_ids": [
            sid for sid in common
            if rec_maps["A0"][sid].get("verdict")
            != rec_maps["A1"][sid].get("verdict")],
    }
    prog = {
        "schema": "original_image_context_14186_progress/1",
        "updated_at": now(),
        "phase": "remaining44",
        "completed_batches": [],
        "arms": arms,
        "paired": paired,
        "total_60": 60,
    }
    prev = load_json(PROGRESS_JSON, {})
    if prev and isinstance(prev.get("completed_batches"), list):
        prog["completed_batches"] = prev["completed_batches"]
    if PROGRESS_JSON.exists():
        pass
    # active progress files preserve batch history via separate batches list
    batch_status_files = [EXP / f"{arm}_remaining44" / d / "batch_status.json"
                          for arm in ("A0", "A1")
                          for d in ("batch1", "batch2")]
    for bf in batch_status_files:
        if bf.exists():
            st = load_json(bf, {})
            if any(x.get("arm") == st.get("arm") and x.get("batch") == st.get("batch")
                   for x in prog["completed_batches"]):
                prog["completed_batches"] = [
                    st if (x.get("arm") == st.get("arm")
                           and x.get("batch") == st.get("batch")) else x
                    for x in prog["completed_batches"]]
            else:
                prog["completed_batches"].append(st)
    PROGRESS_JSON.write_text(json.dumps(prog, ensure_ascii=False, indent=2),
                             encoding="utf-8")
    lines = ["# §14.186 remaining44 progress", "", f"Updated: {now()}", ""]
    lines.append("## Completed batches")
    if not prog["completed_batches"]:
        lines.append("- (none yet)")
    for x in prog["completed_batches"]:
        lines.append(
            f"- {x.get('arm')} {x.get('batch')}: status={x.get('status')} "
            f"records={x.get('records')} failures={x.get('failures')} "
            f"wall_s={x.get('wall_elapsed_s')} finished={x.get('finished_at')}")
    lines += ["", "## Stage metrics on all completed samples per arm"]
    for arm in ("A0", "A1"):
        a = arms[arm]
        lines.append(
            f"- {arm}: n={a['records']}/60 overall={a['overall_correct']} "
            f"({a['overall_accuracy']}) abstain={a['overall_abstain']} "
            f"real_fp={a['real_fp']} local={a['local_correct']} "
            f"({a['local_accuracy']}) TP={a['local_tp']} FP={a['local_fp']} "
            f"FN={a['local_fn']} Unc={a['local_uncertain']} "
            f"elapsed_mean={a['elapsed_mean_s']}s")
    lines += ["", "## Paired common samples", f"- common={paired['common_samples']} "
              f"overall_same={paired['overall_same']} local_same={paired['local_same']}",
              f"- local_changed_ids={paired['local_changed_ids']}",
              f"- verdict_changed_ids={paired['verdict_changed_ids']}"]
    PROGRESS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    say(f"PROGRESS A0={arms['A0']['records']}/60 A1={arms['A1']['records']}/60 "
        f"common={paired['common_samples']} local_changed={len(paired['local_changed_ids'])}")
    return prog


def run_batch(arm: str, batch: str, cwd: Path, arm_name: str):
    manifest = EXP / "manifests" / f"samples_remaining44_{batch}.json"
    out = EXP / f"{arm}_remaining44" / batch
    out.mkdir(parents=True, exist_ok=True)
    status_path = out / "batch_status.json"
    if status_path.exists() and load_json(status_path, {}).get("status") == "done":
        say(f"SKIP {arm} {batch} already done")
        return True
    expected = len(load_json(manifest)["samples"])
    cmd = [
        sys.executable, "scripts/run_vllm_14160.py",
        "--samples", str(manifest), "--out", str(out),
        "--mode", "deep", "--runtime", "vllm_http", "--concurrency", "4",
        "--arm", arm_name,
        "--vllm-bin", VLLM_BIN,
        "--model-id", MODEL_ID, "--model-revision", MODEL_REV,
        "--max-model-len", "65536", "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", "4", "--max-num-batched-tokens", "8192",
        "--limit-images", "16", "--mm-processor-cache-gb", "4.0",
        "--enable-prefix-caching", "--batch-invariant",
        "--attention-backend", "FLASH_ATTN", "--seed", "0",
        "--cache-dir", CACHE_DIR, "--probe-cache", PROBE_CACHE,
        "--log-submit-events",
    ]
    log_path = out / "run.log"
    started = now()
    say(f"START_BATCH {arm} {batch} cwd={cwd} out={out} n={expected}")
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"START {started}\n")
        fh.write("CMD " + " ".join(cmd) + "\n")
        fh.flush()
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=str(cwd), stdout=fh,
                              stderr=subprocess.STDOUT)
        elapsed = round(time.time() - t0, 3)
        finished = now()
        fh.write(f"END {finished} rc={proc.returncode} wrapper_elapsed_s={elapsed}\n")
        fh.flush()
    failures = []
    if (out / "failures.jsonl").exists():
        failures = [x for x in (out / "failures.jsonl").read_text(
            encoding="utf-8").splitlines() if x.strip()]
    recs = load_records_jsonl(out / "records.jsonl")
    meta = load_json(out / "run_meta.json", {})
    ok = (proc.returncode == 0 and len(recs) == expected and not failures
          and int(meta.get("n_failures", 1)) == 0)
    status = {
        "arm": arm, "batch": batch, "status": "done" if ok else "error",
        "exit_code": proc.returncode, "expected": expected,
        "records": len(recs), "failures": len(failures),
        "wall_elapsed_s": meta.get("wall_elapsed_s"),
        "wrapper_elapsed_s": elapsed,
        "started_at": meta.get("started_at") or started,
        "finished_at": meta.get("finished_at") or finished,
        "error": None if ok else (
            f"exit={proc.returncode} records={len(recs)}/{expected} "
            f"failures={len(failures)} meta_n_failures={meta.get('n_failures')}"),
    }
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    say(f"BATCH_DONE {arm} {batch} status={'done' if ok else 'error'} "
        f"records={len(recs)}/{expected} failures={len(failures)} "
        f"wall={meta.get('wall_elapsed_s')}s")
    if ok:
        combine_arm(arm)
        update_progress()
    else:
        say(f"ERROR {arm} {batch}: {status['error']}")
        combine_arm(arm)
        update_progress()
    return ok


def main():
    EXP.mkdir(parents=True, exist_ok=True)
    say("ALL_START remaining44 A0/A1 batches 22+22 (A0 b1,b2 -> A1 b1,b2)")
    for arm, batch, cwd, arm_name in BATCHES:
        ok = run_batch(arm, batch, cwd, arm_name)
        if not ok:
            say(f"ALL_STOP due to error in {arm} {batch}")
            return 1
    combine_arm("A0")
    combine_arm("A1")
    update_progress()
    say("ALL_DONE remaining44 A0/A1 complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
