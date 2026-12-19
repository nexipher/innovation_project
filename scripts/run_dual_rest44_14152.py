#!/usr/bin/env python3
"""§14.152 remaining-44 evaluation scheduler on the §14.151 runtime.

Reuses the exact §14.149 remaining-44 sample manifests / batch1-batch2 split,
runs batch1 (22) then automatically batch2 (22) through the unchanged phased
runner with the §14.151 prompts/controller/experts, validates prompt hashes
and batch records, and records per-batch progress/environment.  Does not modify
runtime code, prompts, controller or expert configuration.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data" / "deep_dual_investigation_14152_20261219"
SRC149 = ROOT / "sft_data" / "deep_dual_investigation_14149_20261219"
S60 = ROOT / "sft_data" / "deep_review_delivery_14138_20261215" / "samples_60.json"
S16 = ROOT / "sft_data" / "deep_dual_investigation_14151_20261219" / "samples_16.json"
RUNNER = ROOT / "scripts" / "run_deep_phased_14146.py"
CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache")

EXPECTED_ITEM_SHA = {
    "before_deep_prompt": "eb2ffa1a5ff4169e",
    "investigation_system_prompt": "59b81f8413427d85",
    "formal_verdict_system_prompt": "e8a1db02d24f8b73",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "c6eb36c8f4bd0971",
    "verdict_schema_line": "57f93864bcf8f928",
}
EXPECTED_ARTIFACT_SHA = {
    "before_deep_prompt": "eb2ffa1a5ff4169e",
    "investigation_system_prompt": "59b81f8413427d85",
    "formal_verdict_system_prompt": "e8a1db02d24f8b73",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "c6eb36c8f4bd0971",
    "verdict_schema_line": "57f93864bcf8f928",
    "deep_user_request_before": "0b467349a8676bec",
    "deep_user_request_after": "1beb437b0d5975e9",
    "fast_user_request": "0b467349a8676bec",
    "finish_investigation_structure": "00db8f18bbbb2d28",
    "finish_investigation_guidance": "d21cecb7eff9080a",
}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _cmd(args):
    try:
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                              timeout=30).stdout.strip()
    except Exception as exc:
        return f"error: {exc}"


def _env_snapshot() -> dict:
    info = {
        "time": _now(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_commit": _cmd(["git", "rev-parse", "HEAD"]),
        "git_branch": _cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "git_status_short": _cmd(["git", "status", "--short"]),
        "gpu": _cmd(["nvidia-smi", "--query-gpu=name,memory.total,memory.free,memory.used",
                     "--format=csv,noheader"]),
        "cgroup_memory_limit": _cmd(["cat", "/sys/fs/cgroup/memory/memory.limit_in_bytes"]),
        "cgroup_memory_usage": _cmd(["cat", "/sys/fs/cgroup/memory/memory.usage_in_bytes"]),
        "disk_free": _cmd(["df", "-h", str(ROOT)]),
    }
    try:
        import torch
        info.update({
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "cuda_available": bool(torch.cuda.is_available()),
            "cuda_device_count": int(torch.cuda.device_count()),
            "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        })
    except Exception as exc:
        info["torch_error"] = str(exc)
    for module, key in (("transformers", "transformers"), ("PIL", "pillow"), ("cv2", "opencv")):
        try:
            info[key] = __import__(module).__version__
        except Exception:
            pass
    return info


def build_manifests() -> dict:
    s60 = json.loads(S60.read_text(encoding="utf-8"))
    s16 = json.loads(S16.read_text(encoding="utf-8"))
    ids16 = {x["sample_id"] for x in s16["samples"]}
    rem = [x for x in s60["samples"] if x["sample_id"] not in ids16]
    assert len(rem) == 44, len(rem)
    # Reuse §14.149 manifests exactly (same sample lists, order and 22/22 split).
    src44 = json.loads((SRC149 / "samples_44.json").read_text(encoding="utf-8"))
    assert [x["sample_id"] for x in src44["samples"]] == [x["sample_id"] for x in rem]
    b1 = json.loads((SRC149 / "samples_batch1.json").read_text(encoding="utf-8"))
    b2 = json.loads((SRC149 / "samples_batch2.json").read_text(encoding="utf-8"))
    ids1 = [x["sample_id"] for x in b1["samples"]]
    ids2 = [x["sample_id"] for x in b2["samples"]]
    assert len(ids1) == len(ids2) == 22
    assert not (set(ids1) & set(ids2))
    assert set(ids1 + ids2) == {x["sample_id"] for x in rem}
    # Also verify the stored sample objects match the 14149 definitions.
    src_by_id = {x["sample_id"]: x for x in src44["samples"]}
    for x in b1["samples"] + b2["samples"]:
        assert x == src_by_id[x["sample_id"]], x["sample_id"]
    EXP.mkdir(parents=True, exist_ok=True)
    base_meta = {
        "schema": "deep_dual_14152_samples/1",
        "source": ("§14.149 remaining-44 manifests reused exactly (same samples/order/22+22 split); "
                   "run on unchanged §14.151 runtime (dac41618)"),
        "selection_source_commit": "§14.149 e514a34c / §14.151 dac41618",
        "reused_from_exp": "sft_data/deep_dual_investigation_14149_20261219",
        "excluded_16_manifest": "sft_data/deep_dual_investigation_14151_20261219/samples_16.json",
        "n": 44,
        "split_method": ("deterministic per-dataset alternating over sorted "
                         "(local_manipulation,label,sample_id), then tail rebalance to 22/22; "
                         "original order restored within each batch (exact §14.149 manifests)"),
    }
    (EXP / "samples_44.json").write_text(
        json.dumps({**base_meta, "samples": rem}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    for idx, src in enumerate([b1, b2], 1):
        meta = {**base_meta, "n": 22, "run_batch": f"batch{idx}",
                "batch_counts": {
                    "dataset": dict(Counter(x["dataset"] for x in src["samples"])),
                    "label": dict(Counter(x["label"] for x in src["samples"])),
                    "local_manipulation": dict(Counter(
                        x["local_manipulation"] for x in src["samples"])),
                }}
        (EXP / f"samples_batch{idx}.json").write_text(
            json.dumps({**meta, "samples": src["samples"]}, ensure_ascii=False, indent=2),
            encoding="utf-8")
    return {
        "n_remaining": 44,
        "excluded_16": sorted(ids16),
        "batches": {
            "batch1": {"n": len(ids1), "ids": ids1,
                       "datasets": dict(Counter(x["dataset"] for x in b1["samples"])),
                       "labels": dict(Counter(x["label"] for x in b1["samples"])),
                       "local": dict(Counter(x["local_manipulation"] for x in b1["samples"]))},
            "batch2": {"n": len(ids2), "ids": ids2,
                       "datasets": dict(Counter(x["dataset"] for x in b2["samples"])),
                       "labels": dict(Counter(x["label"] for x in b2["samples"])),
                       "local": dict(Counter(x["local_manipulation"] for x in b2["samples"]))},
        },
        "matches_14149_manifests": True,
    }


def _check_prompts(batch_dir: Path):
    pc = json.loads((batch_dir / "prompt_comparison.json").read_text(encoding="utf-8"))
    got = {k: (v.get("sha16"), v.get("chars"), v.get("tokens"))
           for k, v in (pc.get("items") or {}).items()}
    mismatches = []
    for k, expected in EXPECTED_ITEM_SHA.items():
        if k not in got or got[k][0] != expected:
            mismatches.append({"key": k, "expected": expected, "got": got.get(k)})
    return got, mismatches


def _validate_batch(batch_dir: Path, manifest: Path, n_expected: int = 22) -> dict:
    errs = []
    records_path = batch_dir / "records.json"
    failures_path = batch_dir / "failures.json"
    if not records_path.exists():
        return {"ok": False, "errors": ["records.json missing"]}
    records = json.loads(records_path.read_text(encoding="utf-8"))
    failures = json.loads(failures_path.read_text(encoding="utf-8")) if failures_path.exists() else []
    manifest_ids = [x["sample_id"] for x in json.loads(manifest.read_text(encoding="utf-8"))["samples"]]
    rec_ids = [r.get("sample_id") for r in records]
    if len(records) != n_expected:
        errs.append(f"records count {len(records)} != {n_expected}")
    if failures:
        errs.append(f"failures count {len(failures)}")
    if rec_ids != manifest_ids:
        errs.append("record sample_id order/set mismatch")
    if len(set(rec_ids)) != len(rec_ids):
        errs.append("duplicate sample_id in records")
    prompt_got, prompt_mismatch = ({}, ["prompt_comparison.json missing"])
    if (batch_dir / "prompt_comparison.json").exists():
        prompt_got, prompt_mismatch = _check_prompts(batch_dir)
        if prompt_mismatch:
            errs.append("prompt_comparison sha16 mismatch")
    artifact_mismatch = []
    for rec in records:
        arts = ((rec.get("phase_protocol") or {}).get("prompt_artifacts") or {})
        for key, expected in EXPECTED_ARTIFACT_SHA.items():
            got = (arts.get(key) or {}).get("sha16")
            if got != expected:
                artifact_mismatch.append({
                    "sample_id": rec.get("sample_id"), "key": key,
                    "expected": expected, "got": got})
    if artifact_mismatch:
        errs.append("prompt_artifacts sha16 mismatch")
    run_meta_path = batch_dir / "run_meta.json"
    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8")) if run_meta_path.exists() else {}
    trace_count = (len(list((batch_dir / "traces").glob("*.json")))
                   if (batch_dir / "traces").exists() else 0)
    if trace_count != n_expected:
        errs.append(f"trace count {trace_count} != {n_expected}")
    return {
        "ok": not errs,
        "errors": errs,
        "n_records": len(records),
        "n_failures": len(failures),
        "sample_ids": rec_ids,
        "prompt_hashes": prompt_got,
        "prompt_mismatch": prompt_mismatch,
        "artifact_mismatch": artifact_mismatch[:10],
        "n_artifact_mismatches": len(artifact_mismatch),
        "trace_count": trace_count,
        "run_meta_summary": {
            k: run_meta.get(k) for k in (
                "started_at", "finished_at", "arm", "model", "model_revision",
                "cache_dir", "separated_phases", "last_check", "candidate_exclusion",
                "turn_budget", "max_new_tokens", "decoding", "inference_mode", "dtype")
            if k in run_meta},
        "run_meta_environment": run_meta.get("environment"),
    }


def _run_batch(idx: int) -> dict:
    name = f"batch{idx}"
    manifest = EXP / f"samples_batch{idx}.json"
    out = EXP / "runs" / name
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "run.log"
    cmd = [
        sys.executable, str(RUNNER),
        "--samples", str(manifest),
        "--out", str(out),
        "--cache-dir", str(CACHE),
        "--arm", "deep_dual_14152_rest44",
        "--start", "0", "--limit", "22",
    ]
    env = dict(os.environ)
    env["FORENSIC_ALLOW_GPU"] = "1"
    env["FORENSIC_DEEP_SEPARATED_PHASES"] = "1"
    env_before = _env_snapshot()
    started = _now()
    print(f"\n[{_now()}] START {name}: {' '.join(cmd)}", flush=True)
    t0 = time.perf_counter()
    with log_path.open("w", encoding="utf-8") as lf:
        lf.write(f"# started_at {started}\n# cmd {' '.join(cmd)}\n")
        lf.write(f"# env_before {json.dumps(env_before, ensure_ascii=False)}\n")
        lf.flush()
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert proc.stdout is not None
        for line in proc.stdout:
            lf.write(line)
            lf.flush()
            print(f"[{name}] {line}", end="", flush=True)
        rc = proc.wait()
    elapsed = round(time.perf_counter() - t0, 2)
    finished = _now()
    env_after = _env_snapshot()
    with log_path.open("a", encoding="utf-8") as lf:
        lf.write(f"\n# finished_at {finished} returncode {rc} elapsed_s {elapsed}\n")
        lf.write(f"# env_after {json.dumps(env_after, ensure_ascii=False)}\n")
    print(f"[{_now()}] END {name} rc={rc} elapsed={elapsed}s", flush=True)
    validation = _validate_batch(out, manifest)
    validation.update({
        "returncode": rc, "started_at": started, "finished_at": finished,
        "elapsed_s": elapsed, "environment_before": env_before,
        "environment_after": env_after,
    })
    validation["ok"] = bool(validation["ok"] and rc == 0)
    if rc != 0:
        validation["errors"].append(f"runner exit code {rc}")
    return validation


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare-only", action="store_true")
    args = ap.parse_args()
    EXP.mkdir(parents=True, exist_ok=True)
    manifests = build_manifests()
    (EXP / "batch_manifest.json").write_text(
        json.dumps({**manifests, "generated_at": _now()}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "ids"}
                      for k, v in manifests["batches"].items()}, ensure_ascii=False, indent=2))
    if args.prepare_only:
        print("prepare-only done")
        return 0
    env_start = _env_snapshot()
    if not env_start.get("cuda_available"):
        (EXP / "run_error.json").write_text(json.dumps(
            {"error": "CUDA unavailable", "env": env_start}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print("ERROR: CUDA unavailable", flush=True)
        return 2
    status = {"schema": "deep_dual_14152_rest44_run/1", "started_at": _now(),
              "environment_start": env_start, "batches": {}, "status": "running"}
    summary_path = EXP / "run_meta.json"
    status_path = EXP / "run_status.json"
    summary_path.write_text(json.dumps(status, ensure_ascii=False, indent=2),
                            encoding="utf-8")
    status_path.write_text(json.dumps(status, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    for idx in (1, 2):
        result = _run_batch(idx)
        status["batches"][f"batch{idx}"] = result
        status["updated_at"] = _now()
        if not result["ok"]:
            status["status"] = f"failed_at_batch{idx}"
            status["error"] = result["errors"]
            status["environment_end"] = _env_snapshot()
            for p in (summary_path, status_path):
                p.write_text(json.dumps(status, ensure_ascii=False, indent=2),
                             encoding="utf-8")
            print(f"ERROR: batch{idx} validation/running failed: {result['errors']}", flush=True)
            return 1
        status["status"] = f"batch{idx}_completed"
        for p in (summary_path, status_path):
            p.write_text(json.dumps(status, ensure_ascii=False, indent=2),
                         encoding="utf-8")
        # Update combined 44 when batch2 completes; after batch1 write partial status.
    recs = []
    for idx in (1, 2):
        recs.extend(json.loads(
            (EXP / "runs" / f"batch{idx}" / "records.json").read_text(encoding="utf-8")))
    (EXP / "records_44.json").write_text(
        json.dumps(recs, ensure_ascii=False, indent=2), encoding="utf-8")
    status["status"] = "completed"
    status["finished_at"] = _now()
    status["environment_end"] = _env_snapshot()
    status["n_records_44"] = len(recs)
    status["failures_total"] = sum(
        len(json.loads((EXP / "runs" / f"batch{i}" / "failures.json").read_text(encoding="utf-8")))
        for i in (1, 2))
    for p in (summary_path, status_path):
        p.write_text(json.dumps(status, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    print(f"[{_now()}] ALL DONE: 44 records, 0 failures", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
