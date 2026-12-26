#!/usr/bin/env python3
"""§14.199.10 prepare: freeze 8-deep + 16-fast/16-deep manifests and env audit.

Read-only with respect to runtime code.  Writes only under
sft_data/final_base_freeze_14199_10_20261226/.
"""
from __future__ import annotations

import collections
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = ROOT / "sft_data/eval260_version_selection_14199_7"
EXP10 = ROOT / "sft_data/final_base_freeze_14199_10_20261226"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

STAGE1_IDS = [
    "e2928dc7d2111dc478cd", "67b90ce369425e70dd01",
    "6536ada654766bb961b3", "cd2cc0a2ca486160ad87",
    "3f2d77518d747525baf6", "aa47004b12ee417c71d1",
    "b82d43efc82e42278891", "310b6dc725250979af48",
]

# 16 representative primary250 samples, 4 per truth group R/G/T/E.
STAGE2_SELECTION = [
    ("60feddb8a8951dce484b", "R", [
        "R/natural/动物(FakeFlickr); low PROBE 4.8e-5; PIM+TruFor overlap/containment IoU=.301 merged; single/dual local mix; historical Real/Not tampered correct; §14.199.9 compact-summary validator FP-prone sample (0.621 reliability not response).",
    ]),
    ("a0f2c3291742ec7002bc", "R", [
        "R/document(AIForge-Doc-v2); low PROBE 0.00247; single local TruFor 0.435; LAST CHECK; A3 Real correct but B0 formal Uncertain/Uncertain (reasonable overall abstain, no SF).",
    ]),
    ("9cf7935fef27d9d33044", "R", [
        "R/face FFHQ-FM-GAN; low PROBE 0.00482; PIM called with partial_overlap IoU=.185; B0 Real/Uncertain overall correct/local abstain; LAST CHECK retest.",
    ]),
    ("4749ec355dfd54067600", "R", [
        "R/natural/AutoSplice; borderline-high PROBE 0.703; TruFor low .244; PIM called disjoint; historical A3/B0 wrong overall Fake/Not tampered (realistic hard R; no SF).",
    ]),
    ("379ce782c88dfbff9b1d", "G", [
        "G/natural/FakeFlickr; high PROBE .99995; TruFor .240 + PIM called; A3 Fake correct; B0 Fake Uncertain (local abstain) historical correct overall.",
    ]),
    ("3ba701d5c397cbe18696", "G", [
        "G/natural/MNW; borderline PROBE .459; TruFor low .111; single local (no PIM); A3/B0 historically wrong Real/Not tampered (hard borderline; no SF).",
    ]),
    ("f64a15ab491e51e076f9", "G", [
        "G/natural/MNW; borderline PROBE .432; TruFor .082; PIM called partial_overlap+containment, strong_candidate=1; historical wrong Real/Not tampered (strong candidate rejected; no SF).",
    ]),
    ("f87b47b12359394a27e3", "G", [
        "G/natural/GenImage; high PROBE .988; TruFor .111 + PIM containment; B0 Fake Uncertain correct/abstain; §14.199.9 previously validator FP-prone (conditional/capability fabricated_expert_result removed while real local_judgment retained).",
    ]),
    ("bd726a6f5323fdb28f2e", "T", [
        "T/document(AIForge-Doc-v2); low PROBE .0002; TruFor strong response .9969 / strong_candidate=1 adopted; historical Fake/Tampered correct; document + high reliability coverage.",
    ]),
    ("48296871a54e549f5c08", "T", [
        "T/face OpenForensics; low PROBE .0029; TruFor .996 strong_candidate=2; objective correction event=1 adopted; historical Fake/Tampered correct; face + correction coverage.",
    ]),
    ("05a66868a8c2ef3f261f", "T", [
        "T/natural/AutoSplice; PROBE .634; TruFor .396; PIM overlap merged IoU=.386, strong_candidate=1; historical Fake/Tampered correct; dual same-region corroboration.",
    ]),
    ("57961eda3adda28d0c48", "T", [
        "T/document AIForge-Doc-v2; PROBE .173; TruFor low .060; PIM partial_overlap/disjoint/containment; historical wrong Real/Not tampered; hard document + dual disagreement (no SF).",
    ]),
    ("9eb07ddcb1b4935de3f0", "E", [
        "E/natural/EditBench; high PROBE .897; TruFor strong .966 strong_candidate=1; single local; historical Fake/Tampered correct; high-probe E positive path.",
    ]),
    ("f68a82ddc1f68abc8490", "E", [
        "E/natural/EditBench; borderline PROBE .644; TruFor .246; PIM overlap merged IoU=.463; objective correction event=1; historical Uncertain/Uncertain abstain (no SF); dual overlap + correction + abstain.",
    ]),
    ("8e9b87df00b439e563f7", "E", [
        "E/natural/FakeFlickr; borderline PROBE .505; TruFor .032; single local; objective correction event=1; A3/B0 Uncertain/Uncertain reasonable abstain (no SF).",
    ]),
    ("40d2f44ac7c8b8528ebd", "E", [
        "E/natural/FakeFlickr; very low PROBE .00074; TruFor .144; PIM called disjoint; historical wrong Real/Not tampered (hard E dual disagreement; no SF).",
    ]),
]


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha16(text):
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def main():
    EXP10.mkdir(parents=True, exist_ok=True)
    samples = json.loads(
        (EXP7 / "manifests/samples_260_anonymous.json").read_text(
            encoding="utf-8"))["samples"]
    by_id = {s["sample_id"]: s for s in samples}
    truth = json.loads(
        (EXP7 / "manifests/offline_truth_14199_7.json").read_text(
            encoding="utf-8"))["truth"]
    wide = {x["sample_id"]: x for x in json.loads(
        (EXP7 / "analysis/per_image_wide.json").read_text(
            encoding="utf-8"))}
    assert len(by_id) == 260
    assert all(x in by_id for x in STAGE1_IDS)
    sel_ids = [x[0] for x in STAGE2_SELECTION]
    assert len(sel_ids) == len(set(sel_ids)) == 16
    assert not (set(sel_ids) & set(STAGE1_IDS))
    assert all(x in by_id for x in sel_ids)
    group_counts = collections.Counter(x[1] for x in STAGE2_SELECTION)
    assert group_counts == {"R": 4, "G": 4, "T": 4, "E": 4}, group_counts
    assert all(wide[x]["score_primary"] for x in sel_ids)
    assert all(wide[x]["group"] == g for x, g, _ in STAGE2_SELECTION)
    assert all(Path(by_id[x]["path"]).exists() for x in STAGE1_IDS + sel_ids)

    def manifest(ids, name):
        rows = [by_id[x] for x in ids]
        payload = {
            "schema": "small_regression_manifest_14199_10/1",
            "name": name,
            "n_samples": len(rows),
            "sample_ids": list(ids),
            "samples": rows,
        }
        jwrite(EXP10 / "manifests" / f"{name}.json", payload)
        return payload

    stage1 = manifest(STAGE1_IDS, "stage1_8deep")
    stage2 = manifest(sel_ids, "stage2_16")
    selection = {
        "schema": "selection_reasons_14199_10/1",
        "created_at": datetime.now().astimezone().isoformat(
            timespec="seconds"),
        "source": "§14.199.7 eval260 primary250",
        "excluded_failure_ids": list(STAGE1_IDS),
        "criteria": [
            "4 each of R/G/T/E truth groups",
            "natural/face/document content coverage",
            "low / borderline / high PROBE",
            "TruFor strong response/high reliability and low-reliability cases",
            "single-local-expert close and dual-local overlap/partial/disjoint",
            "normal direct close, LAST CHECK retest, objective correction",
            "reasonable abstention and previously validator FP-prone cases",
            "include real wrong model judgments (not only easy/correct cases)",
        ],
        "stage1": {
            "manifest": "manifests/stage1_8deep.json",
            "trace_reference": "§14.199.7 B0B2 original traces",
            "samples": [{
                "sample_id": sid,
                "truth": truth[sid],
                "source_manifest": by_id[sid],
                "historical_14199_7_wide": {
                    k: wide[sid].get(k) for k in (
                        "A3_formal_overall", "A3_overall_state",
                        "B0_formal_overall", "B0_formal_local",
                        "B0_overall_state", "B0_local_state",
                        "B0_probe_score", "B0_trufor_score",
                        "B0_pim_called", "B0_strong_candidates_n",
                        "B0_correction_events", "B0_failure_reason")},
            } for sid in STAGE1_IDS],
        },
        "stage2": {
            "manifest": "manifests/stage2_16.json",
            "group_counts": dict(group_counts),
            "samples": [{
                "sample_id": sid,
                "planned_group": group,
                "selection_reasons": reasons,
                "truth": truth[sid],
                "source_manifest": by_id[sid],
                "historical_14199_7_wide": {
                    k: wide[sid].get(k) for k in (
                        "dataset", "content", "content_class",
                        "A3_formal_overall", "A3_overall_state",
                        "B0_formal_overall", "B0_formal_local",
                        "B0_overall_state", "B0_local_state",
                        "B0_probe_score", "B0_trufor_score",
                        "B0_pim_called", "B0_strong_candidates_n",
                        "B0_last_check_triggered", "B0_correction_events",
                        "B0_failure_reason")},
            } for sid, group, reasons in STAGE2_SELECTION],
        },
    }
    jwrite(EXP10 / "selection_reasons_14199_10.json", selection)
    jwrite(EXP10 / "manifests/freeze_manifest_14199_10.json", {
        "schema": "frozen_manifests_14199_10/1",
        "created_at": datetime.now().astimezone().isoformat(
            timespec="seconds"),
        "stage1_8deep": {
            "n": len(stage1["samples"]),
            "sha256": sha256_file(EXP10 / "manifests/stage1_8deep.json"),
        },
        "stage2_16": {
            "n": len(stage2["samples"]),
            "sha256": sha256_file(EXP10 / "manifests/stage2_16.json"),
        },
    })

    # ----- environment / version audit -----
    from mllm.message_builder import (  # noqa: E402
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
    from mllm.initial_context import build_initial_user_message  # noqa: E402
    from mllm.runtime_profiles import PROFILES  # noqa: E402
    import config  # noqa: E402
    from mllm.qwen3_client import MODEL_ID, MODEL_REVISION  # noqa: E402

    prompt_hashes = json.loads(
        (EXP7 / "stage0/prompts/prompt_hashes.json").read_text(
            encoding="utf-8"))
    a3_system = build_forensic_prompt(("probe", "trufor", "pim"),
                                      request_mode="fast")
    b2_system = build_forensic_prompt(("probe", "trufor", "pim"),
                                      request_mode="deep")
    a3_initial = build_initial_user_message("fast").get("value", "")
    b2_initial = build_initial_user_message("deep").get("value", "")
    synth = INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    expected = {
        "A3_system": prompt_hashes["A3"]["system"]["sha16"],
        "A3_initial_message": prompt_hashes["A3"]["initial_message"]["sha16"],
        "A3_synthesis": prompt_hashes["A3"]["synthesis"]["sha16"],
        "B0B2_system": prompt_hashes["B0B2_shared"]["system"]["sha16"],
        "B0B2_initial_message": prompt_hashes[
            "B0B2_shared"]["initial_message"]["sha16"],
        "B0B2_synthesis": prompt_hashes["B0B2_shared"]["synthesis"]["sha16"],
    }
    actual = {
        "A3_system": sha16(a3_system),
        "A3_initial_message": sha16(a3_initial),
        "A3_synthesis": sha16(synth),
        "B0B2_system": sha16(b2_system),
        "B0B2_initial_message": sha16(b2_initial),
        "B0B2_synthesis": sha16(synth),
    }
    git_head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    git_branch = subprocess.check_output(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT,
        text=True).strip()
    git_status = subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=ROOT, text=True).splitlines()
    tracked_dirty = [x for x in git_status if x and not x.startswith("??")]
    untracked_allowed = [x for x in git_status if x.startswith("??")]
    vllm_py = "/root/autodl-tmp/vllm_env_14164/bin/python"
    vllm_version = subprocess.check_output(
        [vllm_py, "-c",
         "import importlib.metadata as m;print(m.version('vllm'))"],
        text=True).strip()
    model_snapshot = Path(
        "/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/"
        "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b")
    fast_meta = json.loads(
        (EXP7 / "fast/A3/eval260_batch01/run_meta.json").read_text(
            encoding="utf-8"))
    deep_meta = json.loads(
        (EXP7 / "deep/B0B2/eval260_batch01/run_meta.json").read_text(
            encoding="utf-8"))
    audit = {
        "schema": "environment_audit_14199_10/1",
        "created_at": datetime.now().astimezone().isoformat(
            timespec="seconds"),
        "git": {
            "branch": git_branch,
            "head": git_head,
            "status_porcelain": git_status,
            "tracked_dirty": tracked_dirty,
            "untracked_allowed": untracked_allowed,
            "head_is_ff2f5370": git_head.startswith("ff2f5370"),
            "runtime_worktree_clean": len(tracked_dirty) == 0,
        },
        "model": {
            "model_id": MODEL_ID,
            "model_revision": MODEL_REVISION,
            "model_snapshot_path": str(model_snapshot),
            "model_snapshot_exists": model_snapshot.exists(),
            "vllm_version": vllm_version,
            "vllm_bin": "/root/autodl-tmp/vllm_env_14164/bin/vllm",
            "lora": False,
            "thinking": False,
            "decode": "BF16 greedy (temperature=0/do_sample=False), non-thinking",
            "first_look": False,
            "fast_first_look": False,
            "fast_real_guard": False,
            "last_check_effective": {
                "A3_fast_runner": False, "B2_deep_runner": True},
            "candidate_exclusion_effective": {
                "A3_fast_runner": False, "B2_deep_runner": True},
            "fast_runtime": fast_meta,
            "deep_runtime": deep_meta,
            "prior_14199_7_model_id": deep_meta.get("model_id"),
            "prior_14199_7_model_revision": deep_meta.get("model_revision"),
            "prior_14199_7_vllm_version": deep_meta.get("vllm_version"),
            "matches_prior_14199_7": bool(
                deep_meta.get("model_id") == MODEL_ID
                and deep_meta.get("model_revision") == MODEL_REVISION
                and deep_meta.get("vllm_version") == vllm_version),
        },
        "prompt_hashes": {
            "expected_14199_7": expected,
            "actual_current": actual,
            "all_match_14199_7": expected == actual,
            "system_chars": {"A3": len(a3_system), "B0B2": len(b2_system)},
            "initial_message": {"A3": a3_initial, "B0B2": b2_initial},
            "synthesis": synth,
        },
        "runtime_profiles": PROFILES,
        "config": {
            "HALTING_POLICY": config.HALTING_POLICY,
            "MAX_MODEL_TURNS": config.MAX_MODEL_TURNS,
            "MAX_EXPERT_CALLS": config.MAX_EXPERT_CALLS,
            "expert_pool": ["probe", "trufor", "pim"],
            "fast_profile_runner": "fast_batch_c6 (shared_batch c6, max_batch=6, batch_window_ms=500, memory_profile=auto, length_similarity=2.0, image/preprocess cache on, release none)",
            "deep_profile_runner": "vllm_http c4 + prefix cache + batch invariance + FLASH_ATTN, max_model_len=65536, gpu_mem_util=0.78, max_num_seqs=4, max_num_batched_tokens=8192, limit_images=16, mm_processor_cache=4.0, seed=0",
            "expert_cache_dir": str(EXP7 / "expert_cache"),
            "probe_cache": str(
                EXP7 / "expert_measurements/probe_cache.json"),
            "default_serial_runtime": "unchanged main/default_serial (c1, per_sample release); batch profiles only for frozen evaluation",
        },
        "manifests": {
            "stage1_8deep": {
                "path": str(EXP10 / "manifests/stage1_8deep.json"),
                "sha256": sha256_file(EXP10 / "manifests/stage1_8deep.json"),
                "n": 8},
            "stage2_16": {
                "path": str(EXP10 / "manifests/stage2_16.json"),
                "sha256": sha256_file(EXP10 / "manifests/stage2_16.json"),
                "n": 16},
        },
    }
    jwrite(EXP10 / "environment_audit_14199_10.json", audit)
    print(json.dumps({
        "head": git_head, "clean": len(tracked_dirty) == 0,
        "prompt_match": expected == actual, "model_match": audit["model"][
            "matches_prior_14199_7"],
        "stage1_n": len(stage1["samples"]),
        "stage2_n": len(stage2["samples"]),
        "stage2_groups": dict(group_counts),
        "manifests_sha256": {
            "stage1": audit["manifests"]["stage1_8deep"]["sha256"],
            "stage2": audit["manifests"]["stage2_16"]["sha256"]},
    }, ensure_ascii=False, indent=1))
    assert audit["git"]["head_is_ff2f5370"]
    assert audit["git"]["runtime_worktree_clean"]
    assert audit["model"]["matches_prior_14199_7"]
    assert audit["prompt_hashes"]["all_match_14199_7"]


if __name__ == "__main__":
    main()
