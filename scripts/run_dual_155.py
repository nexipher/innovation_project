#!/usr/bin/env python3
"""§14.155 representative then remaining-60 runner on the §14.154 runtime.

The model, experts, thresholds, JPEG-q95 inputs, cache, FIRST LOOK, LAST
CHECK, phase separation, synthesis and budgets are identical to §14.152 and
§14.154.  Only the §14.155 investigation-end semantics prompt, spatial
evidence-pack/check changes and the new investigation prompts differ.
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
EXP = ROOT / "sft_data" / "deep_dual_investigation_14155_20261219"
S152_SAMPLES = (ROOT / "sft_data" /
                "deep_dual_investigation_14152_20261219/combined_60/samples_60.json")
S15116 = ROOT / "sft_data" / "deep_dual_investigation_14151_20261219/samples_16.json"
RUNNER = ROOT / "scripts" / "run_deep_phased_14146.py"
CACHE = Path("/root/autodl-tmp/innovation_project_baseline60/"
             "sft_data/five_dataset_baseline60_20261206/cache")

# 16 reused §14.151 representatives + 16 supplementary key cases, deduplicated.
REPRESENTATIVE_ORDER = [
    # user-requested key cases
    "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95",
    "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95",
    "eb_gen_081_ostrich__original",
    "eb_gen_026_bird__original",
    "eb_gen_016_letter_style_real__original",
    "eb_gen_026_bird__edited",
    "eb_gen_016_letter_style_real__edited",
    "autosplice__44747__edited",
    "autosplice__41587__edited",
    "autosplice__67476__edited",
    "autosplice__63067__edited",
    "columbia__canong3_kodakdcs330_sub_04__edited",
    "columbia__canonxt_kodakdcs330_sub_11__edited",
    "columbia__canong3_kodakdcs330_sub_13__edited",
    "columbia__canong3_kodakdcs330_sub_18__edited",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "genimage__Midjourney__303_midjourney_198__q95",
    # typical probe-first finish then LAST CHECK pullback cases
    "genimage__Wukong__425_wukong_image188__q95",
    "genimage__ADM__161_adm_85__q95",
    "autosplice__44747__authentic",
    # remaining §14.151 16 representatives (deduplicated)
    "mnw__Real__DIV2K_valid_HR__0858__q95",
    "autosplice__51724__authentic",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "autosplice__55762__edited",
    "eb_gen_024_cat__original",
    "eb_gen_024_cat__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "genimage__SD15__836_sdv5_00039__q95",
    "eb_gen_110_gecko__edited",
    "autosplice__51724__edited",
]

EXPECTED_ITEM_SHA = {
    "before_deep_prompt": "eb2ffa1a5ff4169e",
    "investigation_system_prompt": "f97df71b6efa5d2d",
    "formal_verdict_system_prompt": "e8a1db02d24f8b73",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "38c3cab14ecafb5b",
    "verdict_schema_line": "57f93864bcf8f928",
}
EXPECTED_ARTIFACT_SHA = {
    "before_deep_prompt": "eb2ffa1a5ff4169e",
    "investigation_system_prompt": "f97df71b6efa5d2d",
    "formal_verdict_system_prompt": "e8a1db02d24f8b73",
    "phase_switch_formal_template": "a6eaafc2484b7648",
    "last_check_return_template": "38c3cab14ecafb5b",
    "verdict_schema_line": "57f93864bcf8f928",
    "deep_user_request_before": "0b467349a8676bec",
    "deep_user_request_after": "1beb437b0d5975e9",
    "fast_user_request": "0b467349a8676bec",
    "finish_investigation_structure": "c89d4ee97b3e1289",
    "finish_investigation_guidance": "305e15c9098df384",
}


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _cmd(args):
    try:
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                              timeout=30).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def _env_snapshot():
    info = {
        "time": _now(),
        "date": _cmd(["date", "+%Y-%m-%d %H:%M:%S %Z"]),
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


def build_manifests():
    samples = json.loads(S152_SAMPLES.read_text(encoding="utf-8"))["samples"]
    by_id = {item["sample_id"]: item for item in samples}
    assert len(by_id) == 60, len(by_id)
    order = list(dict.fromkeys(REPRESENTATIVE_ORDER))
    assert len(order) == len(REPRESENTATIVE_ORDER) == 32, (
        len(order), len(REPRESENTATIVE_ORDER))
    src16 = {item["sample_id"] for item in json.loads(
        S15116.read_text(encoding="utf-8"))["samples"]}
    assert src16.issubset(set(order)), sorted(src16 - set(order))
    missing = [sid for sid in order if sid not in by_id]
    assert not missing, missing
    rep = [by_id[sid] for sid in order]
    remaining_ids = [item["sample_id"] for item in samples
                     if item["sample_id"] not in set(order)]
    rem = [by_id[sid] for sid in remaining_ids]
    assert len(rem) == 28, len(rem)
    EXP.mkdir(parents=True, exist_ok=True)

    def write_manifest(name, items, note):
        payload = {
            "schema": "deep_dual_14155_samples/1",
            "source": ("exact sample objects reused from §14.152 "
                       "combined_60/samples_60.json"),
            "note": note,
            "n": len(items),
            "samples": items,
        }
        path = EXP / name
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
        return path

    rep_path = write_manifest(
        "samples_representative.json", rep,
        "§14.151 16 representatives + 16 supplementary key cases, deduplicated")
    write_manifest("samples_remaining.json", rem,
                   "original 60 minus representative 32; original sample order")
    mid = len(rem) // 2
    b1 = write_manifest("samples_remaining_batch1.json", rem[:mid],
                        "remaining 28 split batch1 (original order)")
    b2 = write_manifest("samples_remaining_batch2.json", rem[mid:],
                        "remaining 28 split batch2 (original order)")
    meta = {
        "schema": "deep_dual_14155_manifests/1",
        "representative_n": len(rep),
        "representative_ids": order,
        "representative_counts": {
            "dataset": dict(Counter(x["dataset"] for x in rep)),
            "label": dict(Counter(x["label"] for x in rep)),
            "local_manipulation": dict(Counter(
                x["local_manipulation"] for x in rep)),
        },
        "remaining_n": len(rem),
        "remaining_ids": remaining_ids,
        "remaining_batches": {
            "batch1": [x["sample_id"] for x in rem[:mid]],
            "batch2": [x["sample_id"] for x in rem[mid:]],
        },
        "source_16_all_in_representative": sorted(src16),
        "files": {
            "representative": str(rep_path.relative_to(ROOT)),
            "remaining": "samples_remaining.json",
            "remaining_batch1": "samples_remaining_batch1.json",
            "remaining_batch2": "samples_remaining_batch2.json",
        },
    }
    (EXP / "manifest_summary.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return meta


def validate_run(out: Path, expected_ids: list[str]) -> dict:
    errors = []
    records_path = out / "records.json"
    records = (json.loads(records_path.read_text(encoding="utf-8"))
               if records_path.exists() else [])
    failures = (json.loads((out / "failures.json").read_text(encoding="utf-8"))
                if (out / "failures.json").exists() else [])
    if len(records) != len(expected_ids):
        errors.append(f"records count {len(records)} != {len(expected_ids)}")
    if failures:
        errors.append(f"failures count {len(failures)}")
    if [r.get("sample_id") for r in records] != expected_ids:
        errors.append("record sample_id order mismatch")
    prompt_mismatch = []
    pc_path = out / "prompt_comparison.json"
    if pc_path.exists():
        pc = json.loads(pc_path.read_text(encoding="utf-8"))
        for key, expected in EXPECTED_ITEM_SHA.items():
            got = ((pc.get("items") or {}).get(key) or {}).get("sha16")
            if got != expected:
                prompt_mismatch.append({"key": key, "expected": expected,
                                        "got": got})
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
    trace_count = (len(list((out / "traces").glob("*.json")))
                   if (out / "traces").exists() else 0)
    if trace_count != len(expected_ids):
        errors.append(f"trace count {trace_count} != {len(expected_ids)}")
    return {
        "ok": not errors,
        "errors": errors,
        "n_records": len(records),
        "n_failures": len(failures),
        "trace_count": trace_count,
        "sample_ids": [r.get("sample_id") for r in records],
        "prompt_mismatch": prompt_mismatch,
        "artifact_mismatch": artifact_mismatch[:10],
    }


def _run_one(stage: str, manifest: Path, out: Path, expected_ids: list[str],
             arm: str) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, str(RUNNER),
        "--samples", str(manifest),
        "--out", str(out),
        "--cache-dir", str(CACHE),
        "--arm", arm,
        "--start", "0", "--limit", str(len(expected_ids)),
    ]
    env = dict(os.environ)
    env["FORENSIC_ALLOW_GPU"] = "1"
    env["FORENSIC_DEEP_SEPARATED_PHASES"] = "1"
    env_before = _env_snapshot()
    started = _now()
    log_path = out / "run.log"
    print(f"[{_now()}] START {stage}: {len(expected_ids)} samples -> {out}",
          flush=True)
    t0 = time.perf_counter()
    with log_path.open("w", encoding="utf-8") as lf:
        lf.write(f"# started_at {started}\n# date {env_before.get('date')}\n")
        lf.write(f"# cmd {' '.join(cmd)}\n")
        lf.write(f"# env_before {json.dumps(env_before, ensure_ascii=False)}\n")
        lf.flush()
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=lf,
                                stderr=subprocess.STDOUT)
        rc = proc.wait()
        lf.write(f"# finished_at {_now()} exit_code {rc}\n")
        lf.flush()
    elapsed = round(time.perf_counter() - t0, 2)
    validation = validate_run(out, expected_ids)
    summary = {
        "schema": "deep_dual_14155_run_stage/1",
        "stage": stage,
        "started_at": started,
        "finished_at": _now(),
        "elapsed_s": elapsed,
        "exit_code": rc,
        "command": cmd,
        "manifest": str(manifest.relative_to(ROOT)),
        "out": str(out.relative_to(ROOT)),
        "env_before": env_before,
        "env_after": _env_snapshot(),
        "validation": validation,
    }
    (out / "run_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"[{_now()}] DONE {stage}: rc={rc} elapsed={elapsed}s "
          f"validation.ok={validation['ok']}", flush=True)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["manifest", "representative",
                                            "remaining", "all"],
                        default="manifest")
    args = parser.parse_args()
    meta = build_manifests()
    if args.stage == "manifest":
        print(json.dumps({
            "representative_n": meta["representative_n"],
            "representative_counts": meta["representative_counts"],
            "representative_ids": meta["representative_ids"],
            "remaining_n": meta["remaining_n"],
            "remaining_batches": meta["remaining_batches"],
        }, ensure_ascii=False, indent=2))
        return 0
    if args.stage in ("representative", "all"):
        ids = meta["representative_ids"]
        rep = _run_one(
            "representative", EXP / "samples_representative.json",
            EXP / "runs" / "representative", ids,
            "deep_dual_14155_representative")
        if not rep["validation"]["ok"] or rep["exit_code"] != 0:
            print(json.dumps({"stage": "representative", "summary": rep},
                             ensure_ascii=False, indent=2))
            return 1
        if args.stage == "representative":
            return 0
    if args.stage in ("remaining", "all"):
        stages = []
        for idx in (1, 2):
            ids = meta["remaining_batches"][f"batch{idx}"]
            summary = _run_one(
                f"remaining_batch{idx}",
                EXP / f"samples_remaining_batch{idx}.json",
                EXP / "runs" / f"batch{idx}", ids,
                f"deep_dual_14155_remaining_b{idx}")
            stages.append(summary)
            if not summary["validation"]["ok"] or summary["exit_code"] != 0:
                print(json.dumps({"stages": stages}, ensure_ascii=False,
                                 indent=2))
                return 1
        (EXP / "run_remaining_summary.json").write_text(
            json.dumps({"stages": stages}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
