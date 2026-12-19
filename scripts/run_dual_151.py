#!/usr/bin/env python3
"""§14.151 16-sample four-group (A/B/C/D) scheduler: pilot3 then automatic rest13.

Uses the unchanged §14.146/§14.147 phased runner/config with the §14.150
first-call/stopping/state code and the §14.151 deep-only local-evidence
adoption/fusion wording.  A/B/C reuse historical real results; this runner
produces only the D group.  Runs the first 3
representative samples, validates records/prompts, then automatically runs the
remaining 13.  Does not expand to the remaining 44 samples.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data" / "deep_dual_investigation_14151_20261219"
SRC16 = ROOT / "sft_data" / "deep_dual_investigation_14147_20261218" / "samples_16.json"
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
    "deep_user_request_after": "1beb437b0d5975e9",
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


def prepare() -> dict:
    EXP.mkdir(parents=True, exist_ok=True)
    data = json.loads(SRC16.read_text(encoding="utf-8"))
    assert len(data.get("samples") or []) == 16
    data = dict(data)
    data["source"] = (
        "§14.147 samples_16.json reused unchanged for §14.151 A/B/C/D comparison "
        "(A=§14.141 main baseline, B=§14.147 dual-target, C=§14.151 local-evidence adoption/fusion, "
        "D=§14.151 local-evidence adoption/fusion)")
    data["selection_source_commit"] = "§14.147 9af31122 / §14.149 e514a34c / §14.150 b9e9c1d7"
    (EXP / "samples_16.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"n": len(data["samples"]),
            "ids": [x["sample_id"] for x in data["samples"]]}


def _validate(out: Path, n_expected: int, start: int, limit: int) -> dict:
    errs = []
    records_path = out / "records.json"
    failures_path = out / "failures.json"
    if not records_path.exists():
        return {"ok": False, "errors": ["records.json missing"]}
    records = json.loads(records_path.read_text(encoding="utf-8"))
    failures = json.loads(failures_path.read_text(encoding="utf-8")) if failures_path.exists() else []
    all_samples = json.loads((EXP / "samples_16.json").read_text(encoding="utf-8"))["samples"]
    expected_ids = [x["sample_id"] for x in all_samples[start:start + limit]]
    rec_ids = [r.get("sample_id") for r in records]
    if len(records) != n_expected:
        errs.append(f"records count {len(records)} != {n_expected}")
    if failures:
        errs.append(f"failures count {len(failures)}")
    if rec_ids != expected_ids:
        errs.append("record sample_id order/set mismatch")

    prompt_got, prompt_mismatch = {}, []
    pc_path = out / "prompt_comparison.json"
    if pc_path.exists():
        pc = json.loads(pc_path.read_text(encoding="utf-8"))
        for key, expected in EXPECTED_ITEM_SHA.items():
            item = (pc.get("items") or {}).get(key) or {}
            info = {"sha16": item.get("sha16"), "chars": item.get("chars"),
                    "tokens": item.get("tokens")}
            prompt_got[key] = info
            if info["sha16"] != expected:
                prompt_mismatch.append({"key": key, "expected": expected, "got": info})
    else:
        prompt_mismatch.append({"key": "*", "expected": "prompt_comparison.json", "got": None})

    artifact_mismatch = []
    if records:
        arts = ((records[0].get("phase_protocol") or {}).get("prompt_artifacts") or {})
        for key, expected in EXPECTED_ARTIFACT_SHA.items():
            got = (arts.get(key) or {}).get("sha16")
            if got != expected:
                artifact_mismatch.append({"key": key, "expected": expected, "got": got})
    if prompt_mismatch:
        errs.append("prompt_comparison sha16 mismatch")
    if artifact_mismatch:
        errs.append("prompt_artifacts sha16 mismatch")
    return {
        "ok": not errs,
        "errors": errs,
        "n_records": len(records),
        "n_failures": len(failures),
        "sample_ids": rec_ids,
        "prompt_hashes": prompt_got,
        "prompt_mismatch": prompt_mismatch,
        "artifact_mismatch": artifact_mismatch,
        "trace_count": len(list((out / "traces").glob("*.json"))) if (out / "traces").exists() else 0,
    }


def _run_segment(name: str, start: int, limit: int) -> dict:
    out = EXP / "runs" / name
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "run.log"
    cmd = [
        sys.executable, str(RUNNER),
        "--samples", str(EXP / "samples_16.json"),
        "--out", str(out),
        "--cache-dir", str(CACHE),
        "--arm", "deep_dual_14151",
        "--start", str(start), "--limit", str(limit),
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
    with log_path.open("a", encoding="utf-8") as lf:
        lf.write(f"\n# finished_at {finished} returncode {rc} elapsed_s {elapsed}\n")
        lf.write(f"# env_after {json.dumps(_env_snapshot(), ensure_ascii=False)}\n")
    print(f"[{_now()}] END {name} rc={rc} elapsed={elapsed}s", flush=True)
    validation = _validate(out, limit, start, limit)
    validation.update({
        "returncode": rc, "started_at": started, "finished_at": finished,
        "elapsed_s": elapsed, "sample_start": start, "sample_limit": limit,
        "environment_before": env_before,
    })
    validation["ok"] = bool(validation["ok"] and rc == 0)
    if rc != 0:
        validation["errors"].append(f"runner exit code {rc}")
    return validation


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare-only", action="store_true")
    args = ap.parse_args()
    info = prepare()
    manifest = {"schema": "deep_dual_14151_batch_manifest/1",
                "generated_at": _now(), "samples": info,
                "segments": {
                    "pilot3": {"start": 0, "limit": 3},
                    "rest13": {"start": 3, "limit": 13},
                }}
    (EXP / "batch_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.prepare_only:
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0

    results = {}
    pilot = _run_segment("pilot3", 0, 3)
    results["pilot3"] = pilot
    (EXP / "run_status.json").write_text(
        json.dumps({"updated_at": _now(), "results": results}, ensure_ascii=False,
                   indent=2) + "\n", encoding="utf-8")
    if not pilot["ok"]:
        print("PILOT FAILED; not starting rest13:", json.dumps(pilot, ensure_ascii=False),
              flush=True)
        return 1
    rest = _run_segment("rest13", 3, 13)
    results["rest13"] = rest
    (EXP / "run_status.json").write_text(
        json.dumps({"updated_at": _now(), "results": results}, ensure_ascii=False,
                   indent=2) + "\n", encoding="utf-8")
    if not rest["ok"]:
        print("REST13 FAILED:", json.dumps(rest, ensure_ascii=False), flush=True)
        return 1
    print("ALL 16 COMPLETED AND VALIDATED", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
