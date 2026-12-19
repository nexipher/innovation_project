#!/usr/bin/env python3
"""§14.154 three-image validation run on the §14.152 runtime configuration.

Reuses the exact §14.152 sample objects and phased runner (Qwen3-VL-8B
Base 0c351dd0, BF16/greedy/non-thinking, JPEG-q95, same expert cache,
turn budget 9, expert limit 5, max_new_tokens 2048, LAST CHECK and
candidate exclusion on, independent synthesis on).  Only the controller's
§14.154 final-label validation/budget change differs from §14.152.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data" / "deep_dual_investigation_14154_20261219"
S152 = ROOT / "sft_data" / "deep_dual_investigation_14152_20261219"
SAMPLES152 = S152 / "combined_60" / "samples_60.json"
RUNNER = ROOT / "scripts" / "run_deep_phased_14146.py"
CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache")

TARGET_IDS = [
    "columbia__canong3_kodakdcs330_sub_13__edited",
    "columbia__canong3_kodakdcs330_sub_18__edited",
    "eb_gen_016_letter_style_real__edited",
]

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
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def _env_snapshot() -> dict:
    info = {
        "time": _now(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "git_commit": _cmd(["git", "rev-parse", "HEAD"]),
        "git_branch": _cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "git_status_short": _cmd(["git", "status", "--short"]),
        "gpu": _cmd(["nvidia-smi",
                     "--query-gpu=name,memory.total,memory.free,memory.used",
                     "--format=csv,noheader"]),
        "cgroup_memory_limit": _cmd(
            ["cat", "/sys/fs/cgroup/memory/memory.limit_in_bytes"]),
        "cgroup_memory_usage": _cmd(
            ["cat", "/sys/fs/cgroup/memory/memory.usage_in_bytes"]),
        "date": _cmd(["date", "+%Y-%m-%d %H:%M:%S %Z"]),
    }
    try:
        import torch
        info.update({
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "cuda_available": bool(torch.cuda.is_available()),
            "cuda_device_count": int(torch.cuda.device_count()),
            "gpu_name": (torch.cuda.get_device_name(0)
                         if torch.cuda.is_available() else None),
        })
    except Exception as exc:  # noqa: BLE001
        info["torch_error"] = str(exc)
    return info


def build_manifest() -> Path:
    payload = json.loads(SAMPLES152.read_text(encoding="utf-8"))
    by_id = {x["sample_id"]: x for x in payload["samples"]}
    selected = []
    for sid in TARGET_IDS:
        if sid not in by_id:
            raise SystemExit(f"missing target sample: {sid}")
        selected.append(by_id[sid])
    for sample in selected:
        path = Path(sample["path"])
        if not path.is_absolute():
            path = ROOT / path
        if not path.exists():
            raise SystemExit(f"image missing: {path}")
    EXP.mkdir(parents=True, exist_ok=True)
    manifest = EXP / "samples_3.json"
    manifest.write_text(json.dumps({
        "schema": "deep_dual_14154_three_samples/1",
        "source": ("exact sample objects reused from §14.152 "
                   "combined_60/samples_60.json; order: sub13, sub18, eb016"),
        "n": len(selected),
        "samples": selected,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def validate_run(out: Path) -> dict:
    errors = []
    records_path = out / "records.json"
    failures_path = out / "failures.json"
    records = (json.loads(records_path.read_text(encoding="utf-8"))
               if records_path.exists() else [])
    failures = (json.loads(failures_path.read_text(encoding="utf-8"))
                if failures_path.exists() else [])
    if len(records) != len(TARGET_IDS):
        errors.append(f"records count {len(records)} != {len(TARGET_IDS)}")
    if failures:
        errors.append(f"failures count {len(failures)}")
    if [r.get("sample_id") for r in records] != TARGET_IDS:
        errors.append("record sample_id order mismatch")
    prompt_mismatch = []
    pc_path = out / "prompt_comparison.json"
    if pc_path.exists():
        pc = json.loads(pc_path.read_text(encoding="utf-8"))
        for key, expected in EXPECTED_ITEM_SHA.items():
            got = ((pc.get("items") or {}).get(key) or {}).get("sha16")
            if got != expected:
                prompt_mismatch.append({
                    "key": key, "expected": expected, "got": got})
    else:
        prompt_mismatch.append({"key": "prompt_comparison.json",
                                "expected": "present", "got": None})
    if prompt_mismatch:
        errors.append("prompt sha16 mismatch")
    artifact_mismatch = []
    for rec in records:
        artifacts = ((rec.get("phase_protocol") or {}).get(
            "prompt_artifacts") or {})
        for key, expected in EXPECTED_ARTIFACT_SHA.items():
            got = (artifacts.get(key) or {}).get("sha16")
            if got != expected:
                artifact_mismatch.append({
                    "sample_id": rec.get("sample_id"), "key": key,
                    "expected": expected, "got": got})
    if artifact_mismatch:
        errors.append("prompt_artifacts sha16 mismatch")
    return {
        "ok": not errors,
        "errors": errors,
        "n_records": len(records),
        "n_failures": len(failures),
        "prompt_mismatch": prompt_mismatch,
        "artifact_mismatch": artifact_mismatch,
        "sample_ids": [r.get("sample_id") for r in records],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-run", action="store_true")
    args = parser.parse_args()
    manifest = build_manifest()
    out = EXP / "runs" / "three"
    out.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(RUNNER),
        "--samples", str(manifest),
        "--out", str(out),
        "--cache-dir", str(CACHE),
        "--arm", "deep_dual_14154_three",
        "--start", "0", "--limit", str(len(TARGET_IDS)),
    ]
    env = dict(os.environ)
    env["FORENSIC_ALLOW_GPU"] = "1"
    env["FORENSIC_DEEP_SEPARATED_PHASES"] = "1"
    env_before = _env_snapshot()
    started = _now()
    log_path = out / "run.log"
    exit_code = 0
    if not args.skip_run:
        with log_path.open("w", encoding="utf-8") as lf:
            lf.write(f"# started_at {started}\n# date {env_before.get('date')}\n")
            lf.write(f"# cmd {' '.join(cmd)}\n")
            lf.write(f"# env_before {json.dumps(env_before, ensure_ascii=False)}\n")
            lf.flush()
            proc = subprocess.run(
                cmd, cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT)
            exit_code = proc.returncode
            lf.write(f"# finished_at {_now()} exit_code {exit_code}\n")
            lf.flush()
    validation = validate_run(out)
    summary = {
        "schema": "deep_dual_14154_three_run_summary/1",
        "started_at": started,
        "finished_at": _now(),
        "command": cmd,
        "exit_code": exit_code,
        "env_before": env_before,
        "env_after": _env_snapshot(),
        "validation": validation,
        "run_meta": str((out / "run_meta.json").relative_to(ROOT)),
    }
    (EXP / "run_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps({
        "exit_code": exit_code,
        "validation": validation,
        "out": str(out),
    }, ensure_ascii=False, indent=2))
    return 0 if (exit_code == 0 and validation["ok"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
