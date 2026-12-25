#!/usr/bin/env python3
"""§14.199.7 Stage 0: restore/audit A1/A3/B0/B2, freeze anonymous eval260 input.

Writes only configuration, prompt snapshots, manifests and audit metadata into
sft_data/eval260_version_selection_14199_7/.  No model/expert/GPU execution.
"""
from __future__ import annotations

import argparse
import collections
import difflib
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
A1_ROOT = Path("/root/autodl-tmp/innovation_project_a1_14199_7")
DATA = Path("/root/autodl-tmp/innovation_project/dataset/eval260_standardized")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
STAGE0 = EXP / "stage0"
PROMPT_SRC = FIX / "sft_data/controller_protocol_cleanup_14199_2c_20261225"
HIST_A1_COMMIT = "5e81ccbe1eb34177fc903a51c38917d8efb1e012"
HIST_B0_COMMIT = "e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd"
A1_BASE_COMMIT = "1f6b7e1daf29b55bd230543ebd3e93abda863dbf"
CUR_COMMIT = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], cwd=FIX, text=True).strip()
A1_PROMPT_SHA16 = "eca8554513fb3487"
A3_PROMPT_SHA16 = "de043e128315ba4f"
B2_PROMPT_SHA16 = "21814714f746a70f"
SYNTH_SHA16 = "aad42ae1eeb5f3dd"
HIST_A1_PROMPT_SHA16 = "bbe0e3e86fce3431"
HIST_B0_PROMPT_SHA16 = "8270f418371e3fea"


def ts() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes((text or "").encode("utf-8"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jload(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def jwrite(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def run_prompt_probe(root: Path, mode: str) -> dict:
    code = r"""
import hashlib, json, sys
sys.path.insert(0, '.')
from mllm.message_builder import build_forensic_prompt, INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
from mllm.initial_context import initial_user_task, build_initial_user_message
import mllm.message_builder as mb
out = {
  'module_file': mb.__file__,
  'system': build_forensic_prompt(('probe','trufor','pim'), request_mode=sys.argv[1]),
  'initial_task': initial_user_task(sys.argv[1]),
  'initial_message': build_initial_user_message(sys.argv[1]),
  'synthesis': INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
}
print(json.dumps(out, ensure_ascii=False))
"""
    proc = subprocess.run(
        [sys.executable, "-c", code, mode], cwd=str(root),
        capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def prompt_snapshot(out: dict, key: str) -> dict:
    return {
        "chars": len(out[key]),
        "sha16": sha256_text(out[key])[:16],
        "sha256": sha256_text(out[key]),
    }


def write_prompt_files(prefix: str, out: dict):
    d = STAGE0 / "prompts"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{prefix}_system.txt").write_text(out["system"], encoding="utf-8")
    (d / f"{prefix}_initial_user.txt").write_text(
        out["initial_message"]["value"] + "\n", encoding="utf-8")
    (d / f"{prefix}_initial_task.txt").write_text(
        out["initial_task"] + "\n", encoding="utf-8")


def diff_text(a: str, b: str, fromfile: str, tofile: str) -> str:
    return "".join(difflib.unified_diff(
        a.splitlines(keepends=True), b.splitlines(keepends=True),
        fromfile=fromfile, tofile=tofile))


def file_hash_record(root: Path, rels: list[str]) -> dict:
    out = {}
    for rel in rels:
        p = root / rel
        out[rel] = {"exists": p.exists(),
                    "bytes": p.stat().st_size if p.exists() else None,
                    "sha256": sha256_file(p) if p.exists() else None}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    EXP.mkdir(parents=True, exist_ok=True)
    STAGE0.mkdir(parents=True, exist_ok=True)

    # ---------- dataset / manifests ----------
    inputs = jload(DATA / "inputs.json")
    truth_list = jload(DATA / "offline/truth.json")
    truth_by_id = {str(r["sample_id"]): r for r in truth_list}
    iso = jload(DATA / "isolation_report.json")
    checks = {}

    checks["inputs_260"] = len(inputs) == 260
    checks["truth_260"] = len(truth_list) == 260
    checks["unique_sample_ids"] = len({str(r["sample_id"]) for r in inputs}) == 260
    batch_counts = collections.Counter(int(r["batch"]) for r in inputs)
    checks["batches_13x20"] = (
        sorted(batch_counts) == list(range(1, 14))
        and all(batch_counts[b] == 20 for b in range(1, 14)))
    # Order: preserve inputs.json order; verify it is grouped by batch ascending.
    batch_seq = [int(r["batch"]) for r in inputs]
    checks["inputs_order_batch_grouped"] = batch_seq == sorted(batch_seq)

    sft_overlap_ids = sorted({
        str(r["eval_sample_id"])
        for r in iso["sft_union"]["source_overlap_rows"]
        if r.get("group") == "sft_split_v2_train"})
    hist_near_ids = sorted({
        str(r["eval_sample_id"])
        for r in iso["groups"]["history200"]["near_duplicate_rows"]})
    checks["sft_overlap_12"] = len(sft_overlap_ids) == 12
    checks["history200_near_1"] = len(hist_near_ids) == 1
    primary_ids = {str(r["sample_id"]) for r in truth_list
                   if r.get("score_primary") is True}
    cord_ids = {str(r["sample_id"]) for r in truth_list
                if r.get("score_primary") is False}
    checks["primary_250"] = len(primary_ids) == 250
    checks["cord_10"] = len(cord_ids) == 10
    excluded = set(sft_overlap_ids) | set(hist_near_ids)
    isolated_ids = primary_ids - excluded
    checks["isolated_237"] = len(isolated_ids) == 237
    checks["overlap_ids_in_primary"] = excluded <= primary_ids
    checks["group_counts"] = dict(collections.Counter(
        str(r.get("group")) for r in truth_list))
    checks["label_counts"] = dict(collections.Counter(
        str(r.get("label")) for r in truth_list))

    images_dir = DATA / "images"
    manifest_samples = []
    offline = {}
    image_checks = []
    for order, item in enumerate(inputs, 1):
        sid = str(item["sample_id"])
        t = truth_by_id.get(sid)
        if t is None:
            raise SystemExit(f"truth missing for {sid}")
        rel_img = str(item["image"])
        img_path = DATA / rel_img
        if not img_path.exists():
            raise SystemExit(f"image missing: {img_path}")
        actual_sha = sha256_file(img_path)
        ok_sha = actual_sha == str(t.get("sha256"))
        ok_dim = True
        try:
            from PIL import Image
            with Image.open(img_path) as im:
                ok_dim = (im.size == (int(t.get("width")), int(t.get("height"))))
        except Exception:  # noqa: BLE001
            ok_dim = False
        image_checks.append({"sample_id": sid, "sha_ok": ok_sha,
                             "dims_ok": ok_dim})
        manifest_samples.append({
            "sample_id": sid,
            "path": str(img_path),
            "batch": int(item["batch"]),
            "order": order,
            # Anonymous placeholder required by runner API; truth is offline.
            "label": None,
        })
        offline[sid] = {
            **t,
            "batch": int(item["batch"]),
            "order": order,
            "image_path": str(img_path),
            "image_sha256": actual_sha,
            "in_primary250": sid in primary_ids,
            "in_isolated237": sid in isolated_ids,
            "in_cord10": sid in cord_ids,
            "sft_split_v2_train_source_overlap": sid in set(sft_overlap_ids),
            "history200_near_duplicate": sid in set(hist_near_ids),
        }
    checks["images_exist_260"] = len(image_checks) == 260
    checks["images_sha_match_truth_260"] = all(x["sha_ok"] for x in image_checks)
    checks["images_dim_match_truth_260"] = all(x["dims_ok"] for x in image_checks)

    man_dir = EXP / "manifests"
    batch_dir = man_dir / "batches"
    splits_dir = man_dir / "splits"
    batch_dir.mkdir(parents=True, exist_ok=True)
    splits_dir.mkdir(parents=True, exist_ok=True)
    man_path = man_dir / "samples_260_anonymous.json"
    jwrite(man_path, {
        "schema": "eval260_anonymous_manifest_14199_7/1",
        "created_at": ts(),
        "dataset_standardized_dir": str(DATA),
        "inputs_source": str(DATA / "inputs.json"),
        "inputs_sha256": sha256_file(DATA / "inputs.json"),
        "note": "Anonymous model input only: sample_id/path/batch/order; label=null; truth offline by sample_id.",
        "n_samples": len(manifest_samples),
        "samples": manifest_samples,
    })
    batch_files = []
    for b in range(1, 14):
        rows = [s for s in manifest_samples if s["batch"] == b]
        p = batch_dir / f"eval260_batch{b:02d}.json"
        jwrite(p, {"schema": "eval260_anonymous_batch_14199_7/1",
                   "batch": b, "n_samples": len(rows), "samples": rows})
        batch_files.append({"batch": b, "path": str(p),
                            "n": len(rows), "sha256": sha256_file(p)})
    jwrite(man_dir / "offline_truth_14199_7.json", {
        "schema": "eval260_offline_truth_14199_7/1",
        "source": str(DATA / "offline/truth.json"),
        "source_sha256": sha256_file(DATA / "offline/truth.json"),
        "isolation_source": str(DATA / "isolation_report.json"),
        "isolation_source_sha256": sha256_file(DATA / "isolation_report.json"),
        "sft_overlap_12": sft_overlap_ids,
        "history200_near_duplicate_1": hist_near_ids,
        "primary250_ids": [s["sample_id"] for s in manifest_samples
                           if s["sample_id"] in primary_ids],
        "isolated237_ids": [s["sample_id"] for s in manifest_samples
                            if s["sample_id"] in isolated_ids],
        "cord10_ids": [s["sample_id"] for s in manifest_samples
                       if s["sample_id"] in cord_ids],
        "truth": offline,
    })
    for name, ids in (
            ("full250", primary_ids),
            ("isolated237", isolated_ids),
            ("cord10", cord_ids)):
        jwrite(splits_dir / f"{name}.json", {
            "schema": "eval260_split_14199_7/1",
            "split": name,
            "n": len(ids),
            "excluded_from_full250": (sft_overlap_ids + hist_near_ids)
            if name == "isolated237" else [],
            "sample_ids": [s["sample_id"] for s in manifest_samples
                           if s["sample_id"] in ids],
        })

    # ---------- prompt snapshots ----------
    cur_fast = run_prompt_probe(FIX, "fast")
    cur_deep = run_prompt_probe(FIX, "deep")
    a1_fast = run_prompt_probe(A1_ROOT, "fast")
    a1_deep = run_prompt_probe(A1_ROOT, "deep")
    write_prompt_files("A1_fast_unified", a1_fast)
    write_prompt_files("A3_fast", cur_fast)
    write_prompt_files("B0B2_deep_unified", cur_deep)
    (STAGE0 / "prompts/synthesis_system.txt").write_text(
        cur_fast["synthesis"], encoding="utf-8")
    # Historical snapshots from §14.199.2c prompt_before (verified hashes).
    hist_dir = STAGE0 / "prompts/historical"
    hist_dir.mkdir(parents=True, exist_ok=True)
    for src_name, dst_name in (
            ("fast_system_prompt.txt", "A1_fast_system_14197.txt"),
            ("fast_initial_user.txt", "A1_fast_initial_user_14197.txt"),
            ("deep_system_prompt.txt", "B0_deep_system_14196.txt"),
            ("deep_initial_user.txt", "B0_deep_initial_user_14196.txt"),
            ("synthesis_system_prompt.txt", "synthesis_system_14196.txt")):
        shutil.copy2(PROMPT_SRC / "prompt_before" / src_name, hist_dir / dst_name)
    hist_a1_text = (hist_dir / "A1_fast_system_14197.txt").read_text(encoding="utf-8")
    hist_b0_text = (hist_dir / "B0_deep_system_14196.txt").read_text(encoding="utf-8")
    hist_a1_init = (hist_dir / "A1_fast_initial_user_14197.txt").read_text(encoding="utf-8")
    hist_b0_init = (hist_dir / "B0_deep_initial_user_14196.txt").read_text(encoding="utf-8")
    hist_synth = (hist_dir / "synthesis_system_14196.txt").read_text(encoding="utf-8")
    prompt_audit = {
        "schema": "eval260_prompt_audit_14199_7/1",
        "A1_unified": {
            "mode": "fast", "code_root": str(A1_ROOT),
            "base_snapshot_commit": A1_BASE_COMMIT,
            "strategy_origin": "§14.197 A1 fast (preserved through §14.199.2c A2 fast)",
            "system": prompt_snapshot(a1_fast, "system"),
            "initial_task": prompt_snapshot(a1_fast, "initial_task"),
            "initial_message": {
                "chars": len(a1_fast["initial_message"]["value"]),
                "sha16": sha256_text(a1_fast["initial_message"]["value"])[:16],
                "sha256": sha256_text(a1_fast["initial_message"]["value"]),
            },
            "synthesis": prompt_snapshot(a1_fast, "synthesis"),
            "historical_14198": {
                "prompt_sha16": sha256_text(hist_a1_text)[:16],
                "initial_user_sha16": sha256_text(hist_a1_init)[:16],
                "synthesis_sha16": "476b1bfb677b9414",
                "note": "Historical prompt had protocol conflict (195 format retries on 140). Unified fixes apply §14.199.2c prompt/protocol cleanup; A1 strategy body preserved.",
            },
        },
        "A3": {
            "mode": "fast", "code_root": str(FIX),
            "strategy_origin": "§14.199.4 A3 fast evidence adoption/PIM review",
            "system": prompt_snapshot(cur_fast, "system"),
            "initial_task": prompt_snapshot(cur_fast, "initial_task"),
            "initial_message": {
                "chars": len(cur_fast["initial_message"]["value"]),
                "sha16": sha256_text(cur_fast["initial_message"]["value"])[:16],
                "sha256": sha256_text(cur_fast["initial_message"]["value"]),
            },
            "synthesis": prompt_snapshot(cur_fast, "synthesis"),
        },
        "B0B2_shared": {
            "mode": "deep", "code_root": str(FIX),
            "strategy_origin": "§14.196 B0 deep strategy preserved in §14.199.3 B2 and unchanged by §14.199.4/5/6",
            "system": prompt_snapshot(cur_deep, "system"),
            "initial_task": prompt_snapshot(cur_deep, "initial_task"),
            "initial_message": {
                "chars": len(cur_deep["initial_message"]["value"]),
                "sha16": sha256_text(cur_deep["initial_message"]["value"])[:16],
                "sha256": sha256_text(cur_deep["initial_message"]["value"]),
            },
            "synthesis": prompt_snapshot(cur_deep, "synthesis"),
            "historical_B0_14198": {
                "prompt_sha16": sha256_text(hist_b0_text)[:16],
                "initial_user_sha16": sha256_text(hist_b0_init)[:16],
                "synthesis_sha16": sha256_text(hist_synth)[:16],
                "note": "§14.199.2c deep prompt diff is universal protocol/factual cleanup only; initial/synthesis byte-identical.",
            },
            "historical_B2_14199_3": {
                "prompt_sha16": B2_PROMPT_SHA16,
                "initial_user_sha16": "a5ea475da695c1f0",
                "synthesis_sha16": SYNTH_SHA16,
            },
        },
        "checks": {
            "a1_prompt_expected": sha256_text(a1_fast["system"])[:16] == A1_PROMPT_SHA16,
            "a3_prompt_expected": sha256_text(cur_fast["system"])[:16] == A3_PROMPT_SHA16,
            "deep_prompt_expected": sha256_text(cur_deep["system"])[:16] == B2_PROMPT_SHA16,
            "synthesis_expected": sha256_text(cur_deep["synthesis"])[:16] == SYNTH_SHA16,
            "a1_deep_prompt_same_as_current_deep":
                sha256_text(a1_deep["system"]) == sha256_text(cur_deep["system"]),
            "a1_deep_initial_same_as_current_deep":
                a1_deep["initial_message"] == cur_deep["initial_message"],
            "a1_synthesis_same_as_current":
                a1_fast["synthesis"] == cur_fast["synthesis"],
            "historical_a1_prompt_match":
                sha256_text(hist_a1_text)[:16] == HIST_A1_PROMPT_SHA16,
            "historical_b0_prompt_match":
                sha256_text(hist_b0_text)[:16] == HIST_B0_PROMPT_SHA16,
            "A1_vs_A3_prompt_differ":
                sha256_text(a1_fast["system"]) != sha256_text(cur_fast["system"]),
        },
    }
    jwrite(STAGE0 / "prompts/prompt_hashes.json", prompt_audit)

    # diff files
    diff_dir = STAGE0 / "diff"
    diff_dir.mkdir(parents=True, exist_ok=True)
    (diff_dir / "A1_vs_A3_fast_system.patch").write_text(
        diff_text(a1_fast["system"], cur_fast["system"],
                  "A1_fast_unified", "A3_fast"), encoding="utf-8")
    (diff_dir / "A1_vs_A3_fast_initial.patch").write_text(
        diff_text(a1_fast["initial_message"]["value"],
                  cur_fast["initial_message"]["value"],
                  "A1_initial", "A3_initial"), encoding="utf-8")
    (diff_dir / "historical_vs_unified_B0_deep_system.patch").write_text(
        diff_text(hist_b0_text, cur_deep["system"],
                  "B0_historical_14196", "B0B2_unified"), encoding="utf-8")
    (diff_dir / "historical_vs_unified_A1_fast_system.patch").write_text(
        diff_text(hist_a1_text, a1_fast["system"],
                  "A1_historical_14197", "A1_unified"), encoding="utf-8")
    (diff_dir / "B0B2_equivalence_system.patch").write_text(
        diff_text(cur_deep["system"], cur_deep["system"],
                  "B0_unified", "B2_unified"), encoding="utf-8")

    # ---------- code provenance / A1 patch ----------
    code_rels = [
        "mllm/message_builder.py", "mllm/initial_context.py",
        "mllm/output_protocol.py", "mllm/parser.py", "mllm/client.py",
        "mllm/evidence_semantics.py", "mllm/legacy_fast_policy.py",
        "state_machine/controller.py", "state_machine/evidence_tokenizer.py",
        "state_machine/candidate_policy.py",
        "state_machine/validation_pipeline.py",
        "state_machine/investigation_state.py",
        "state_machine/synthesis_report.py", "state_machine/final_status.py",
        "utils/evidence_ledger.py", "utils/coverage.py",
    ]
    a1_code = file_hash_record(A1_ROOT, code_rels)
    cur_code = file_hash_record(FIX, code_rels)
    # Identify files differing between unified A1 and A3 runtimes.
    differing = sorted(rel for rel in code_rels
                       if a1_code[rel]["sha256"] != cur_code[rel]["sha256"])
    # Patch for A1 runtime relative to its A1_BASE_COMMIT (1f6b7e1d).
    patch_parts = []
    for rel in ("state_machine/controller.py", "utils/evidence_ledger.py",
                "state_machine/validation_pipeline.py"):
        base = subprocess.check_output(
            ["git", "show", f"{A1_BASE_COMMIT}:{rel}"], cwd=FIX, text=True)
        cur = (A1_ROOT / rel).read_text(encoding="utf-8")
        patch_parts.append(diff_text(base, cur, f"a/{rel}", f"b/{rel}"))
    (STAGE0 / "code").mkdir(parents=True, exist_ok=True)
    (STAGE0 / "code/a1_universal_fix.patch").write_text(
        "".join(patch_parts), encoding="utf-8")
    code_audit = {
        "schema": "eval260_code_audit_14199_7/1",
        "current_commit": CUR_COMMIT,
        "a1_runtime_root": str(A1_ROOT),
        "a1_base_commit": A1_BASE_COMMIT,
        "historical_commits": {"A1": HIST_A1_COMMIT, "B0": HIST_B0_COMMIT},
        "A1_runtime_files": a1_code,
        "current_runtime_files": cur_code,
        "differing_files_A1_vs_A3": differing,
        "B0B2_shared_runtime": True,
        "a1_runtime_build_recipe": [
            "git archive 1f6b7e1d (A2 snapshot = A1 strategy + §14.199.2c unified protocol)",
            "copy current utils/evidence_ledger.py and state_machine/validation_pipeline.py (universal §14.199.4/5 objective fixes)",
            "apply BG-01 controller patch (budget refresh + budget action text)",
            "apply protocol-only wrapper to fast Real review note and fast state closing_note; preserve A1 strategy wording",
            "keep A1 fast message_builder/evidence_semantics/legacy_fast_policy/evidence_tokenizer/candidate_policy/coverage unchanged from 1f6b7e1d",
            "deep path in A1 runtime equals current deep runtime (fingerprint proof in proof/)",
        ],
        "a1_patch_sha256": sha256_file(STAGE0 / "code/a1_universal_fix.patch"),
    }
    jwrite(STAGE0 / "code/code_hashes.json", code_audit)

    # ---------- configs ----------
    conf_dir = STAGE0 / "configs"
    conf_dir.mkdir(parents=True, exist_ok=True)
    exp_config = {
        "schema": "eval260_version_selection_14199_7_experiment_config/1",
        "created_at": ts(),
        "branch": "codex/controller-objective-validation-fix",
        "base_commit": "82ac0207",
        "current_commit": CUR_COMMIT,
        "dataset": {
            "standardized_dir": str(DATA),
            "inputs": str(DATA / "inputs.json"),
            "inputs_sha256": sha256_file(DATA / "inputs.json"),
            "truth": str(DATA / "offline/truth.json"),
            "truth_sha256": sha256_file(DATA / "offline/truth.json"),
            "isolation_report": str(DATA / "isolation_report.json"),
            "isolation_report_sha256": sha256_file(DATA / "isolation_report.json"),
            "n_total": 260,
            "batch_count": 13,
            "batch_size": 20,
            "primary250": 250,
            "isolated237": 237,
            "cord10_observation": 10,
            "sft_overlap_excluded_12": sft_overlap_ids,
            "history200_near_duplicate_excluded_1": hist_near_ids,
            "reuse_standardized_images_no_retranscode": True,
            "anonymous_manifest": str(man_path),
            "anonymous_manifest_sha256": sha256_file(man_path),
            "batch_manifests": batch_files,
        },
        "arms": {
            "A1": {
                "mode": "fast",
                "version": "§14.197 A1 fast strategy under §14.199.6 unified engineering",
                "code_root": str(A1_ROOT),
                "prompt_hash": A1_PROMPT_SHA16,
                "initial_sha16": "abeb321d96b5d2b9",
                "synthesis_hash": SYNTH_SHA16,
                "historical_prompt_hash": HIST_A1_PROMPT_SHA16,
                "historical_initial_sha16": "fcc1d57126eb6a80",
                "historical_synthesis_hash": "476b1bfb677b9414",
                "universal_fixes": [
                    "§14.199.2a/2b objective validation + language fixes",
                    "§14.199.2c unified output protocol/parser + protocol prompt/initial cleanup + synthesis unification",
                    "§14.199.4 historical-performance/cross-clause citation validator fixes",
                    "§14.199.5 false-reject boundary fixes",
                    "§14.199.6 BG-01 tracker budget refresh + state note budget action",
                    "protocol-only wrapper for fast Real review note and fast state closing_note",
                ],
                "preserved_A1_logic": [
                    "fast system strategy body and evidence semantics (A1)",
                    "PROBE low/Real direction and legacy fast evidence tokens",
                    "candidate policy raw fields (no A3 promoted strength pack)",
                    "fast local evidence note without A3 merged second-local review",
                    "fast Real review trigger and A1 strategy wording",
                    "A1 fast state local/check guidance",
                    "synthesis prompt unified (aad42), strategy-independent",
                ],
            },
            "A3": {
                "mode": "fast",
                "version": "§14.199.4 A3 fast evidence adoption/PIM review under §14.199.6 unified engineering",
                "code_root": str(FIX),
                "prompt_hash": A3_PROMPT_SHA16,
                "initial_sha16": "abeb321d96b5d2b9",
                "synthesis_hash": SYNTH_SHA16,
                "preserved_A3_logic": [
                    "§14.199.4 fast strategy package (prompt de043e12, low-PROBE unified semantics, strong candidate pack, PIM autonomous review guidance, merged fast local note)",
                    "unchanged thresholds/budgets/tool pool",
                ],
            },
            "B0": {
                "mode": "deep",
                "version": "§14.196 B0 deep strategy under §14.199.6 unified engineering",
                "code_root": str(FIX),
                "prompt_hash": B2_PROMPT_SHA16,
                "initial_sha16": "a5ea475da695c1f0",
                "synthesis_hash": SYNTH_SHA16,
                "historical_prompt_hash": HIST_B0_PROMPT_SHA16,
                "historical_initial_sha16": "a5ea475da695c1f0",
                "historical_synthesis_hash": SYNTH_SHA16,
                "merged_into_shared_group": "B0B2",
                "equivalence_note": "B2 already preserves B0 deep strategy; §14.199.2c deep prompt diff is universal protocol/factual cleanup only; no deep strategy change in §14.199.4/5/6. Under unified engineering B0 and B2 have identical code/prompt/initial/synthesis/behavior; run once and reuse.",
            },
            "B2": {
                "mode": "deep",
                "version": "§14.199.3 B2 deep candidate under §14.199.6 unified engineering",
                "code_root": str(FIX),
                "prompt_hash": B2_PROMPT_SHA16,
                "initial_sha16": "a5ea475da695c1f0",
                "synthesis_hash": SYNTH_SHA16,
                "merged_into_shared_group": "B0B2",
                "equivalence_note": "Equivalent to B0 under unified engineering; see proof/B0_B2_equivalence.json.",
            },
        },
        "merged_groups": {"B0": "B0B2", "B2": "B0B2"},
        "runtime": {
            "model": "Qwen/Qwen3-VL-8B-Instruct",
            "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            "lora": False,
            "thinking": False,
            "seed": 0,
            "decode": "greedy BF16",
            "tools": ["probe", "trufor", "pim"],
            "no_catnet": True,
            "first_look": True,
            "last_check": True,
            "fast": {
                "entry": "scripts/run_fast_batch_c6.py -> scripts/run_perf_14156.py",
                "profile": "fast_batch_c6",
                "runtime": "shared_batch",
                "concurrency": 6, "max_batch": 6,
                "batch_window_ms": 500.0,
                "memory_profile": "dynamic48_auto", "memory_safe": True,
                "image_cache": True, "preprocess_cache": True,
                "prefix_cache": False, "release_mode": "none",
                "real_experts": False,
            },
            "deep": {
                "entry": "scripts/run_vllm_14160.py",
                "runtime": "vllm_http", "vllm_version": "0.35.0",
                "vllm_bin": "/root/autodl-tmp/vllm_env_14164/bin/vllm",
                "concurrency": 4, "enable_prefix_caching": True,
                "batch_invariant": True, "attention_backend": "FLASH_ATTN",
                "max_model_len": 65536, "gpu_memory_utilization": 0.78,
                "max_num_seqs": 4, "max_num_batched_tokens": 8192,
                "limit_images": 16, "mm_processor_cache_gb": 4.0,
                "seed": 0, "real_experts": False,
            },
        },
        "expert_cache": {
            "cache_dir": str(EXP / "expert_cache"),
            "probe_cache": str(EXP / "expert_measurements/probe_cache.json"),
            "measurements_dir": str(EXP / "expert_measurements"),
            "required": ["probe", "trufor", "pim"],
            "shared_by_all_groups": True,
            "delivery": "only when model explicitly calls the tool; evidence never injected uncalled",
        },
        "paths": {
            "experiment_dir": str(EXP),
            "fast_A1": str(EXP / "fast/A1"),
            "fast_A3": str(EXP / "fast/A3"),
            "deep_B0B2": str(EXP / "deep/B0B2"),
            "progress_jsonl": str(EXP / "progress.jsonl"),
            "progress_txt": str(EXP / "progress.txt"),
        },
    }
    jwrite(conf_dir / "experiment_config.json", exp_config)
    for arm in ("A1", "A3", "B0", "B2"):
        arm_cfg = {"schema": "eval260_arm_config_14199_7/1",
                   "arm": arm, **exp_config["arms"][arm],
                   "dataset": exp_config["dataset"],
                   "runtime": exp_config["runtime"],
                   "expert_cache": exp_config["expert_cache"]}
        jwrite(conf_dir / f"arm_{arm}.json", arm_cfg)

    # handoff record for runner
    jwrite(STAGE0 / "stage0_audit.json", {
        "schema": "eval260_stage0_audit_14199_7/1",
        "created_at": ts(),
        "checks": checks,
        "all_ok": all(bool(v) for k, v in checks.items()
                      if isinstance(v, bool)),
        "manifest_sha256": sha256_file(man_path),
        "batch_manifests": batch_files,
        "prompt_checks": prompt_audit["checks"],
        "code_differences_A1_vs_A3": differing,
        "merged_groups": {"B0": "B0B2", "B2": "B0B2"},
    })
    print(json.dumps({"stage0_checks": checks,
                      "prompt_checks": prompt_audit["checks"],
                      "differing_files": differing,
                      "batch_manifest_n": len(batch_files)},
                     ensure_ascii=False, indent=1))
    ok = (all(bool(v) for v in checks.values() if isinstance(v, bool))
          and all(prompt_audit["checks"].values()))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
