#!/usr/bin/env python3
"""§14.199.4 A3 stage 0: frozen inputs, reuse audit, cache and runtime config."""
from __future__ import annotations

import collections
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP = ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225"
OLD = ROOT / "sft_data/full_regression_14199_3_20261225"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import full_regression_14199_3_common as C  # noqa: E402
from mllm.message_builder import (  # noqa: E402
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
from mllm.initial_context import DEEP_INITIAL_TASK, FAST_INITIAL_TASK  # noqa: E402
from mllm.runtime_profiles import (  # noqa: E402
    DEEP_VLLM_D_PROFILE, FAST_BATCH_C6_PROFILE)


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def main():
    samples = json.loads((EXP / "manifests/samples_140.json").read_text(
        encoding="utf-8"))["samples"]
    ids = [s["sample_id"] for s in samples]
    assert len(samples) == 140 and len(set(ids)) == 140
    # Manifest checksums must equal the §14.199.3 frozen manifests.
    old_checks = json.loads((OLD / "manifests/manifest_checksums.json").read_text(
        encoding="utf-8"))
    new_checks = json.loads((EXP / "manifests/manifest_checksums.json").read_text(
        encoding="utf-8"))
    assert old_checks == new_checks
    fast_prompt = build_forensic_prompt(("probe", "trufor", "pim"),
                                        request_mode="fast")
    deep_prompt = build_forensic_prompt(("probe", "trufor", "pim"),
                                        request_mode="deep")
    prompt_info = {
        "fast": {"chars": len(fast_prompt), "sha16": sha(fast_prompt)[:16],
                 "sha256": sha(fast_prompt)},
        "deep": {"chars": len(deep_prompt), "sha16": sha(deep_prompt)[:16],
                 "sha256": sha(deep_prompt)},
        "synthesis": {
            "chars": len(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT),
            "sha16": sha(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT)[:16],
            "sha256": sha(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT)},
    }
    assert prompt_info["fast"]["sha16"] == "de043e128315ba4f"
    assert prompt_info["deep"]["sha16"] == "21814714f746a70f"
    assert prompt_info["synthesis"]["sha16"] == "aad42ae1eeb5f3dd"
    # Reuse audit: all six historical/new arms have all 140 sample IDs.
    arm_counts = {}
    arm_dirs = {}
    for arm in ("A0", "A1", "A2", "B0", "B1", "B2"):
        entries = C.load_arm_entries(arm, samples_filter=set(ids))
        missing = sorted(set(ids) - set(entries))
        arm_counts[arm] = {"n": len(entries), "missing": missing[:10],
                           "complete": len(entries) == 140 and not missing}
        arm_dirs[arm] = {
            "sources": sorted({entry["source_dir"]
                               for entry in entries.values()})[:8]}
    assert all(v["complete"] for v in arm_counts.values())
    # Caches used by A3.
    cache_audit = {}
    for key, paths in C.CACHES.items():
        cd = Path(paths["cache_dir"])
        pc = Path(paths["probe_cache"])
        cache_audit[key] = {
            "cache_dir": str(cd), "cache_exists": cd.exists(),
            "cache_files": sum(1 for _ in cd.rglob("*")) if cd.exists() else 0,
            "probe_cache": str(pc), "probe_cache_exists": pc.exists(),
            "probe_cache_sha256": (
                hashlib.sha256(pc.read_bytes()).hexdigest()
                if pc.exists() else None),
        }
    old_cfg = json.loads((OLD / "configs/experiment_config.json").read_text(
        encoding="utf-8"))
    arm_meta = {
        "A0": {"mode": "fast", "version": "§14.196 baseline fast",
               "prompt_hash": "7d4bfa117fab7a84", "reused_from": str(OLD)},
        "A1": {"mode": "fast", "version": "§14.197 new fast",
               "prompt_hash": "bbe0e3e86fce3431", "reused_from": str(OLD)},
        "A2": {"mode": "fast", "version": "§14.199.2c integrated fast",
               "prompt_hash": "eca8554513fb3487", "reused_from": str(OLD)},
        "A3": {"mode": "fast", "version": "§14.199.4 fast evidence adoption",
               "prompt_hash": prompt_info["fast"]["sha16"],
               "prompt_sha256": prompt_info["fast"]["sha256"],
               "prompt_chars": prompt_info["fast"]["chars"],
               "initial_task": FAST_INITIAL_TASK,
               "code_root": str(ROOT), "head": subprocess.check_output(
                   ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True).strip()},
        "B0": {"mode": "deep", "version": "§14.196 baseline deep",
               "prompt_hash": "8270f418371e3fea", "reused_from": str(OLD)},
        "B1": {"mode": "deep", "version": "§14.197 new deep",
               "prompt_hash": "9f36f652cdb7e524", "reused_from": str(OLD)},
        "B2": {"mode": "deep", "version": "§14.199.2c integrated deep",
               "prompt_hash": "21814714f746a70f", "reused_from": str(OLD)},
    }
    experiment_config = {
        "schema": "fast_evidence_adoption_14199_4_experiment_config/1",
        "created_at": now(),
        "branch": "codex/controller-objective-validation-fix",
        "head": arm_meta["A3"]["head"],
        "reused_arms": ["A0", "A1", "A2", "B0", "B1", "B2"],
        "reused_experiment": str(OLD),
        "new_arms": {"A3": arm_meta["A3"]},
        "arms": arm_meta,
        "prompts": prompt_info,
        "initial_tasks": {"fast": FAST_INITIAL_TASK,
                          "deep": DEEP_INITIAL_TASK},
        "runtime": {"fast": old_cfg["runtime"]["fast"],
                    "deep": old_cfg["runtime"]["deep"]},
        "runtime_profiles": {"fast": FAST_BATCH_C6_PROFILE,
                             "deep": DEEP_VLLM_D_PROFILE},
        "caches": old_cfg["caches"],
        "stages": [
            {"stage": 1, "name": "orig60_fast_A3", "arms": ["A3"],
             "new_sessions": 60},
            {"stage": 2, "name": "cross80_fast_A3", "arms": ["A3"],
             "new_sessions": 80},
            {"stage": 3, "name": "full140_analysis_workbench", "new_sessions": 0},
        ],
        "notes": [
            "A3 replaces only the fast system prompt/evidence pack/tool-return "
            "notes/controller wording; B2 deep config stays read-only.",
            "Inputs, caches, model, vLLM profile, concurrency and evaluation "
            "definitions are identical to §14.199.3.",
        ],
    }
    stage0 = {
        "schema": "stage0_a3_14199_4/1",
        "created_at": now(),
        "head": arm_meta["A3"]["head"],
        "prompt_info": prompt_info,
        "inputs": {
            "samples_n": len(samples),
            "orig60_n": sum(1 for s in samples if s["task_set"] == "orig60"),
            "cross80_n": sum(1 for s in samples if s["task_set"] == "cross80"),
            "labeled_formal_n": sum(
                1 for s in samples if s.get("score_primary")
                and s.get("truth_overall") and s.get("truth_local")),
            "manifest_checksums_match_14199_3": old_checks == new_checks,
        },
        "reuse_arm_audit": arm_counts,
        "cache_audit": cache_audit,
        "deep_isolation": {
            "deep_prompt_unchanged_sha16": prompt_info["deep"]["sha16"],
            "synthesis_unchanged_sha16": prompt_info["synthesis"]["sha16"],
            "deep_initial_task_chars": len(DEEP_INITIAL_TASK),
        },
    }
    jwrite(EXP / "configs/experiment_config.json", experiment_config)
    jwrite(EXP / "configs/stage0_audit.json", stage0)
    print(json.dumps({
        "prompts": prompt_info,
        "inputs": stage0["inputs"],
        "arm_counts": {k: v["complete"] for k, v in arm_counts.items()},
        "caches": {k: v["cache_exists"] for k, v in cache_audit.items()},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
