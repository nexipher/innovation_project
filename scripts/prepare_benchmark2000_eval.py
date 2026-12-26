#!/usr/bin/env python3
"""§14.200.4 Stage 0: verify frozen benchmark2000_v1, build anonymous 2000/100-batch
manifests + offline truth mapping, save config/environment/protocol snapshots.
No model/GPU execution here."""
from __future__ import annotations
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import benchmark2000_common as C

def main():
    C.ensure_dirs()
    audit = {"schema": "benchmark2000_eval_prepare_14200/1", "created_at": C.ts()}
    # 1 frozen hashes
    frozen = {}
    for rel, expect in C.FROZEN_HASHES.items():
        p = C.DATA / rel
        actual = C.sha256_file(p)
        frozen[rel] = {"exists": p.exists(), "expected": expect, "actual": actual,
                       "ok": actual == expect}
        if actual != expect:
            raise SystemExit(f"frozen hash mismatch {rel}: {actual} != {expect}")
    audit["frozen_hashes"] = frozen
    inputs = C.jload(C.DATA / "inputs.json")
    truth = C.jload(C.DATA / "truth.json")
    if len(inputs) != 2000 or len(truth) != 2000:
        raise SystemExit("frozen inputs/truth must be 2000")
    truth_by = {r["sample_id"]: r for r in truth}
    if set(truth_by) != {r["sample_id"] for r in inputs}:
        raise SystemExit("inputs/truth sample_id mismatch")
    if len({r["sample_id"] for r in inputs}) != 2000:
        raise SystemExit("duplicate sample ids")
    # check required frozen interface files
    for rel in ["images", "masks", "manifests/candidate_manifest.csv", "truth.json",
                "inputs.json", "manifests/batches.json", "manifests/localization_scope_report.json"]:
        if not (C.DATA / rel).exists():
            raise SystemExit(f"missing frozen path {rel}")
    # 2 build anonymous samples (no truth/dataset/labels)
    by_batch = collections.defaultdict(list)
    for r in inputs:
        by_batch[int(r["batch"])].append(r)
    if sorted(by_batch) != list(range(1, 101)):
        raise SystemExit("batches must be 1..100")
    batches = []
    all_samples = []
    for b in range(1, 101):
        arr = sorted(by_batch[b], key=lambda x: int(x["order"]))
        if len(arr) != 20:
            raise SystemExit(f"batch {b} n={len(arr)}")
        if [int(x["order"]) for x in arr] != list(range(1, 21)):
            raise SystemExit(f"batch {b} order mismatch")
        samples = []
        for r in arr:
            sid = r["sample_id"]
            img = C.DATA / r["image"]
            if not img.exists():
                raise SystemExit(f"missing image {img}")
            t = truth_by[sid]
            if int(t.get("batch") or -1) != b or int(t.get("order") or -1) != int(r["order"]):
                raise SystemExit(f"truth batch/order mismatch {sid}")
            samples.append({"sample_id": sid,
                            "path": str(img.resolve()),
                            "batch": b, "order": int(r["order"]),
                            "label": None})
        payload = {"schema": "benchmark2000_batch_anonymous/1",
                   "batch": b, "n_samples": len(samples), "samples": samples}
        C.jwrite(C.batch_path(b), payload)
        batches.append({"batch": b, "n": len(samples),
                        "sample_ids": [s["sample_id"] for s in samples]})
        all_samples.extend(samples)
        # batch balance check from truth
        ts_ = [truth_by[s["sample_id"]] for s in samples]
        mc = collections.Counter(t["module"] for t in ts_)
        tc = collections.Counter(t["truth_group"] for t in ts_)
        if mc != {"M1_whole_400": 4, "M2_local_600": 6, "M3_cross_1000": 10} or tc["R"] != 8 or tc["G"] != 4:
            raise SystemExit(f"batch {b} balance mismatch {mc} {tc}")
    C.jwrite(C.MANIFESTS / "samples_2000_anonymous.json", {
        "schema": "benchmark2000_samples_anonymous/1", "created_at": C.ts(),
        "n_samples": len(all_samples), "samples": all_samples})
    C.jwrite(C.MANIFESTS / "batches_index.json", {
        "schema": "benchmark2000_batches_index/1", "created_at": C.ts(),
        "n_batches": 100, "batches": batches})
    audit["batches"] = {"n": 100, "per_batch": 20, "total": len(all_samples)}
    # 3 offline truth mapping
    truth_offline = {}
    for t in truth:
        sid = t["sample_id"]
        truth_offline[sid] = {
            "sample_id": sid, "role": "formal",
            "dataset": t["dataset"], "subsource": t.get("subsource"),
            "truth_group": t["truth_group"], "truth_overall": t["label"],
            "truth_local": t["local"], "module": t["module"],
            "quota_row": t.get("quota_row"),
            "batch": t.get("batch"), "order": t.get("order"),
            "image": f"dataset/benchmark2000_v1/{t['image']}",
            "mask_rel": t.get("mask_rel"), "mask_kind": t.get("mask_kind"),
            "mask_quality": t.get("mask_quality"),
            "mask_area_ratio": t.get("mask_area_ratio"),
            "mask_qa": t.get("mask_qa"),
            "localization_scope": t.get("localization_scope"),
            "mask_subsets": t.get("mask_subsets", []),
            "bbox_iou_applicable": t.get("bbox_iou_applicable"),
            "mask_iou_applicable": t.get("mask_iou_applicable"),
            "localization_primary_metric_eligible": t.get("localization_primary_metric_eligible"),
            "observation_bbox_iou_applicable": t.get("observation_bbox_iou_applicable"),
            "observation_mask_iou_applicable": t.get("observation_mask_iou_applicable"),
            "imd2020_localization_ambiguous": t.get("imd2020_localization_ambiguous"),
            "content_class": t.get("content_class"), "content_label": t.get("content_label"),
            "era_bin": t.get("era_bin"), "era_year": t.get("era_year"),
            "edit_method": t.get("edit_method"), "edit_detail": t.get("edit_detail"),
            "generator": t.get("generator"),
            "history_unseen_dataset": t.get("history_unseen_dataset"),
            "source_id": t.get("source_id"), "base_group": t.get("base_group"),
            "donor_group": t.get("donor_group"),
            "candidate_id": t.get("candidate_id"),
            "scoring_primary": True,
        }
    C.jwrite(C.MANIFESTS / "offline_truth_benchmark2000.json", {
        "schema": "benchmark2000_offline_truth/1", "created_at": C.ts(),
        "inputs_sha256": C.FROZEN_HASHES["inputs.json"],
        "truth_sha256": C.FROZEN_HASHES["truth.json"],
        "candidate_manifest_sha256": C.FROZEN_HASHES["manifests/candidate_manifest.csv"],
        "truth": truth_offline})
    audit["truth_counts"] = {
        "truth_group": dict(collections.Counter(t["truth_group"] for t in truth)),
        "truth_local": dict(collections.Counter(t["local"] for t in truth)),
        "module": dict(collections.Counter(t["module"] for t in truth)),
        "dataset": dict(collections.Counter(t["dataset"] for t in truth)),
        "mask_kind": dict(collections.Counter(t.get("mask_kind") for t in truth)),
        "localization_primary_eligible": sum(1 for t in truth if t.get("localization_primary_metric_eligible")),
        "imd_ambiguous": [t["sample_id"] for t in truth if t.get("imd2020_localization_ambiguous")],
    }
    # 4 config/environment snapshots
    env = C.env_snapshot()
    prompts = C.prompt_snapshot()
    weights = C.weights_snapshot()
    runtime = C.runtime_code_snapshot()
    # verify expected prompt hashes
    prompt_checks = {
        "A3_system_sha16_ok": prompts["A3_fast"]["system_sha16"] == C.A3_PROMPT_SHA16,
        "B2_system_sha16_ok": prompts["B2_deep"]["system_sha16"] == C.B2_PROMPT_SHA16,
        "synthesis_sha16_ok": prompts["synthesis"]["sha16"] == C.SYNTH_PROMPT_SHA16,
        "D_toolpool2_system_sha16": prompts["D_fixed_dual_deep"]["system_sha16"],
    }
    weight_expected = {
        "probe_dino": "c8caa9bad54c029e4d22e1909c4673e46a239d8419a986e0ab461d423a450156",
        "trufor": "ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844",
        "pim": "ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882",
    }
    weight_checks = {k: weights[k]["sha256"] == v for k, v in weight_expected.items()}
    # git base runtime unchanged vs ff2f5370 for runtime paths
    diff_runtime = C.git_cmd("diff", "--name-only", C.BASE_RUNTIME_COMMIT, "HEAD", "--",
                             "main.py", "config.py", "mllm", "experts", "state_machine", "utils")
    audit["config_checks"] = {"prompts": prompt_checks, "weights": weight_checks,
                              "runtime_diff_vs_ff2f5370_paths": diff_runtime.splitlines()}
    C.jwrite(C.CONFIG / "env_snapshot.json", env)
    C.jwrite(C.CONFIG / "prompt_snapshot.json", prompts)
    C.jwrite(C.CONFIG / "weights_snapshot.json", weights)
    C.jwrite(C.CONFIG / "runtime_code_snapshot.json", runtime)
    C.jwrite(C.CONFIG / "frozen_verified_hashes.json", {
        "frozen_dir": str(C.DATA), "hashes": frozen,
        "frozen_md_sha256": C.sha256_file(C.DATA / "BENCHMARK2000_FROZEN.md"),
        "sha256sums_sha256": C.sha256_file(C.DATA / "SHA256SUMS") if (C.DATA/"SHA256SUMS").exists() else None,
        "candidate_retained": (C.ROOT/"dataset/benchmark2000_v1_candidate").exists(),
    })
    protocol = {
        "schema": "benchmark2000_evaluation_protocol_14200/1", "created_at": C.ts(),
        "dataset": "dataset/benchmark2000_v1", "formal_n": 2000, "reserve_excluded": 200,
        "batch_rule": "100 batches x 20; frozen batch/order/sample_id; strict group order A,B,C,F,G,D,E",
        "groups": {
            "A_probe": {"type": "single_expert", "n": 2000, "threshold": 0.5,
                        "metric": "PROBE raw score sigmoid >=0.5 -> Fake"},
            "B_trufor": {"type": "single_expert", "n": 2000,
                         "score_threshold": 0.5, "map_threshold": 0.5,
                         "metric": "TruFor image score >=0.5 -> Fake; local map>=0.5"},
            "C_pim": {"type": "single_expert", "n": 2000, "map_threshold": 0.5,
                      "metric": "PIM map>=0.5 local only; no image-level score"},
            "F_fast": {"type": "agent_fast_A3", "n": 2000, "profile": "fast_batch_c6",
                       "tools": ["probe", "trufor", "pim"],
                       "first_look": False, "fast_last_check": False,
                       "candidate_exclusion": False,
                       "system_prompt_sha16": C.A3_PROMPT_SHA16},
            "G_auto_deep": {"type": "agent_deep_B2", "n": 2000,
                            "backend": "vllm 0.35.0", "concurrency": 4,
                            "prefix_cache": True, "batch_invariant": True,
                            "tools": ["probe", "trufor", "pim"],
                            "last_check": True, "candidate_exclusion": True,
                            "system_prompt_sha16": C.B2_PROMPT_SHA16,
                            "synthesis_prompt_sha16": C.SYNTH_PROMPT_SHA16},
            "D_fixed_dual": {"type": "fixed_agent_deep_B2", "n": 2000,
                             "backend": "vllm 0.35.0", "concurrency": 4,
                             "prefix_cache": True, "batch_invariant": True,
                             "tools": ["probe", "trufor"],
                             "fixed_calls": ["probe", "trufor"],
                             "last_check": True, "candidate_exclusion": True,
                             "system_prompt_sha16": prompts["D_fixed_dual_deep"]["system_sha16"],
                             "prompt_note": "D tool pool probe+trufor => system prompt differs from B2 three-tool canonical prompt; recorded separately."},
            "E_fixed_triple": {"type": "fixed_agent_deep_B2", "n": 2000,
                               "backend": "vllm 0.35.0", "concurrency": 4,
                               "prefix_cache": True, "batch_invariant": True,
                               "tools": ["probe", "trufor", "pim"],
                               "fixed_calls": ["probe", "trufor", "pim"],
                               "last_check": True, "candidate_exclusion": True,
                               "system_prompt_sha16": C.B2_PROMPT_SHA16},
        },
        "model": {"id": C.MODEL_ID, "revision": C.MODEL_REVISION,
                  "dtype": "bfloat16", "no_lora": True, "thinking": False,
                  "greedy": True, "temperature": 0.0, "seed": 0,
                  "max_model_len": 65536, "gpu_memory_utilization": 0.78,
                  "max_num_seqs": 4, "max_num_batched_tokens": 8192,
                  "limit_images": 16, "mm_processor_cache_gb": 4.0,
                  "attention_backend": "FLASH_ATTN"},
        "expert_thresholds": {"probe_full_image": 0.5, "trufor_score": 0.5,
                              "trufor_map": 0.5, "trufor_strong_mean": 0.75,
                              "trufor_strong_reliability": 0.60,
                              "pim_map": 0.5, "pim_strong_mean": 0.90},
        "metrics": {"overall": "scripts/eval_metrics_confusion_14199_8.py confusion-matrix; formal denominator 2000; Uncertain/SF stay in denominator; also valid-answer accuracy reported separately",
                    "local": "Tampered 800 vs Not tampered 1200; TP/FP/FN/TN; abstain and SF split",
                    "localization": {"primary_bbox_iou_n": 783, "primary_mask_iou_n": 783,
                                     "direct_pixel_subset_n": 482,
                                     "request_region_subset_n": 210,
                                     "face_polygon_subset_n": 91,
                                     "columbia_weak_boundary_subset_n": 14,
                                     "imd2020_ambiguity_observation_subset_n": 3}},
        "input_policy": "anonymous manifests only sample_id/path/batch/order/label=null; truth offline by sample_id; no recompression; frozen JPEG-q95 images only; candidate200 excluded.",
        "run_policy": "persistent background with per-batch atomic progress; resume completed batches; sequential groups; no rerun for normal model errors/abstention/system failures; pause on OOM/service failure/config drift/input error/disk shortage.",
    }
    C.jwrite(C.CONFIG / "evaluation_protocol.json", protocol)
    audit["env_ok_gpu"] = "cuda_available" in env and env.get("cuda_available")
    audit["vllm_version"] = env.get("vllm_version")
    audit["protocol_checks"] = prompt_checks
    audit["weight_checks"] = weight_checks
    C.jwrite(C.CONFIG / "prepare_audit.json", audit)
    print(json.dumps({"frozen_ok": True, "batches": audit["batches"],
                      "truth_counts": audit["truth_counts"],
                      "prompt_checks": prompt_checks, "weight_checks": weight_checks,
                      "runtime_diff_vs_base": diff_runtime.splitlines(),
                      "vllm_version": env.get("vllm_version")},
                     ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
