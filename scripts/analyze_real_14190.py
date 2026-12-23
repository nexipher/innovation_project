#!/usr/bin/env python3
"""§14.190 real-comparison analyzer (CPU-only, read-only).

Reuses §14.189's per-arm analyzer so A0/A1/A2 use identical metric definitions.
Writes per-image comparison, gate checks, focus cases and message/prompt stats.
"""
from __future__ import annotations

import argparse
import collections
import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from state_machine.controller import (  # noqa: E402
    _latest_candidate_regions,
    _same_region_citation_findings,
    _structured_region_citation_findings,
)
from state_machine.investigation_state import InvestigationTracker, derive_tool_views  # noqa: E402
from state_machine.validation_pipeline import evaluate_objective_facts, validate_measurement_state  # noqa: E402
from utils.evidence_ledger import Ledger  # noqa: E402
from utils.parser import Parser  # noqa: E402

DEFAULT_EXP = ROOT / "sft_data/prompt_unification_14190_20261224"
OLD_EXP = ROOT / "sft_data/validation_pipeline_14189_20261223"
MANIFEST_16 = ROOT / "sft_data/original_image_context_14185_20261223/manifests/samples_16_original.json"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vp = load_module("vp14189_analyzer", ROOT / "scripts/analyze_validation_pipeline_14189.py")
pc = load_module("prompt_compare_14190", ROOT / "scripts/analyze_prompt_unification_14190.py")


def _json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def _write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_csv(path, rows, keys=None):
    if not rows:
        Path(path).write_text("", encoding="utf-8")
        return
    keys = keys or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for row in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False)
                            if isinstance(v, (dict, list)) else v)
                        for k, v in row.items() if k in keys})


def arm_rows(arm, arm_dir, samples):
    vp.SAMPLE_MANIFEST_SAMPLES = samples
    return vp.analyze_arm(arm, Path(arm_dir), {s["sample_id"]: s for s in samples})


def compare_rows(rows_by_arm, samples):
    by = {arm: {r["sample_id"]: r for r in rows}
          for arm, rows in rows_by_arm.items()}
    out = []
    for sample in samples:
        sid = sample["sample_id"]
        a0 = by["A0"].get(sid)
        a1 = by["A1"].get(sid)
        a2 = by["A2"].get(sid)
        if not (a0 and a1 and a2):
            continue
        out.append({
            "sample_id": sid,
            "dataset": sample.get("dataset"),
            "group": sample.get("group"),
            "class": sample.get("class"),
            "truth_overall": sample["label"],
            "truth_local": sample["local_manipulation"],
            "a0_verdict": a0["pred_overall"], "a0_local": a0["pred_local"],
            "a1_verdict": a1["pred_overall"], "a1_local": a1["pred_local"],
            "a2_verdict": a2["pred_overall"], "a2_local": a2["pred_local"],
            "overall_correct_a0": a0["overall_correct"],
            "overall_correct_a1": a1["overall_correct"],
            "overall_correct_a2": a2["overall_correct"],
            "local_correct_a0": a0["local_correct"],
            "local_correct_a1": a1["local_correct"],
            "local_correct_a2": a2["local_correct"],
            "both_correct_a0": a0["both_correct"],
            "both_correct_a1": a1["both_correct"],
            "both_correct_a2": a2["both_correct"],
            "loc_bbox_iou_a0": a0.get("loc_bbox_iou"),
            "loc_bbox_iou_a1": a1.get("loc_bbox_iou"),
            "loc_bbox_iou_a2": a2.get("loc_bbox_iou"),
            "loc_mask_iou_a0": a0.get("loc_mask_iou"),
            "loc_mask_iou_a1": a1.get("loc_mask_iou"),
            "loc_mask_iou_a2": a2.get("loc_mask_iou"),
            "loc_hit_a0": a0.get("loc_hit"),
            "loc_hit_a1": a1.get("loc_hit"),
            "loc_hit_a2": a2.get("loc_hit"),
            "first_verdict_before_local_a0": a0["state"]["first_verdict_before_local_measurement"],
            "first_verdict_before_local_a1": a1["state"]["first_verdict_before_local_measurement"],
            "first_verdict_before_local_a2": a2["state"]["first_verdict_before_local_measurement"],
            "first_verdict_probe_only_a0": a0["state"]["first_verdict_probe_only"],
            "first_verdict_probe_only_a1": a1["state"]["first_verdict_probe_only"],
            "first_verdict_probe_only_a2": a2["state"]["first_verdict_probe_only"],
            "measured_claims_unmeasured_a0": a0["state"]["measured_but_claims_unmeasured_n"],
            "measured_claims_unmeasured_a1": a1["state"]["measured_but_claims_unmeasured_n"],
            "measured_claims_unmeasured_a2": a2["state"]["measured_but_claims_unmeasured_n"],
            "feedback_turns_a0": a0["closing"]["feedback_turns"],
            "feedback_turns_a1": a1["closing"]["feedback_turns"],
            "feedback_turns_a2": a2["closing"]["feedback_turns"],
            "feedback_kinds_a2": a2["closing"]["feedback_kind_counts"],
            "last_check_kinds_a2": a2["closing"]["last_check_check_kinds"],
            "objective_runtime_issues_a2": a2["closing"]["objective_runtime_issue_codes"],
            "offline_objective_codes_a2": a2["closing"]["offline_objective_codes"],
            "validation_failed_a2": a2["closing"]["verdict_validation_failed"],
            "silent_report_rewrite_a2": a2["closing"]["silent_report_rewrite"],
            "label_rewrite_a2": a2["closing"]["label_rewrite"],
            "turns_a0": a0["cost"]["model_turns"],
            "turns_a1": a1["cost"]["model_turns"],
            "turns_a2": a2["cost"]["model_turns"],
            "expert_calls_a0": a0["cost"]["expert_calls"],
            "expert_calls_a1": a1["cost"]["expert_calls"],
            "expert_calls_a2": a2["cost"]["expert_calls"],
            "input_tokens_a0": a0["cost"]["all_prompt_tokens"],
            "input_tokens_a1": a1["cost"]["all_prompt_tokens"],
            "input_tokens_a2": a2["cost"]["all_prompt_tokens"],
            "generated_tokens_a0": a0["cost"]["all_generated_tokens"],
            "generated_tokens_a1": a1["cost"]["all_generated_tokens"],
            "generated_tokens_a2": a2["cost"]["all_generated_tokens"],
            "elapsed_s_a0": a0["cost"]["elapsed_s"],
            "elapsed_s_a1": a1["cost"]["elapsed_s"],
            "elapsed_s_a2": a2["cost"]["elapsed_s"],
            "a2_report": a2["stored_report"],
            "a2_formal_outputs": a2["visible"]["raw_formal_outputs"],
            "a2_feedback_texts": a2["visible"]["feedback_texts"],
        })
    return out


def compare_rows_200(rows_by_arm):
    by = {arm: {r["sample_id"]: r for r in rows}
          for arm, rows in rows_by_arm.items()}
    out = []
    for sid in sorted(set(by["B0"]) & set(by["B1"])):
        b0 = by["B0"][sid]
        b1 = by["B1"][sid]
        out.append({
            "sample_id": sid, "dataset": b1.get("dataset"),
            "group": b1.get("group"), "class": b1.get("class"),
            "truth_overall": b1["truth_overall"],
            "truth_local": b1["truth_local"],
            "b0_verdict": b0["pred_overall"], "b0_local": b0["pred_local"],
            "b1_verdict": b1["pred_overall"], "b1_local": b1["pred_local"],
            "overall_correct_b0": b0["overall_correct"],
            "overall_correct_b1": b1["overall_correct"],
            "local_correct_b0": b0["local_correct"],
            "local_correct_b1": b1["local_correct"],
            "both_correct_b0": b0["both_correct"],
            "both_correct_b1": b1["both_correct"],
            "loc_bbox_iou_b0": b0.get("loc_bbox_iou"),
            "loc_bbox_iou_b1": b1.get("loc_bbox_iou"),
            "loc_mask_iou_b0": b0.get("loc_mask_iou"),
            "loc_mask_iou_b1": b1.get("loc_mask_iou"),
            "loc_hit_b0": b0.get("loc_hit"), "loc_hit_b1": b1.get("loc_hit"),
            "first_verdict_before_local_b0": b0["state"]["first_verdict_before_local_measurement"],
            "first_verdict_before_local_b1": b1["state"]["first_verdict_before_local_measurement"],
            "feedback_turns_b0": b0["closing"]["feedback_turns"],
            "feedback_turns_b1": b1["closing"]["feedback_turns"],
            "turns_b0": b0["cost"]["model_turns"], "turns_b1": b1["cost"]["model_turns"],
            "expert_calls_b0": b0["cost"]["expert_calls"],
            "expert_calls_b1": b1["cost"]["expert_calls"],
            "input_tokens_b0": b0["cost"]["all_prompt_tokens"],
            "input_tokens_b1": b1["cost"]["all_prompt_tokens"],
            "generated_tokens_b0": b0["cost"]["all_generated_tokens"],
            "generated_tokens_b1": b1["cost"]["all_generated_tokens"],
            "elapsed_s_b0": b0["cost"]["elapsed_s"],
            "elapsed_s_b1": b1["cost"]["elapsed_s"],
            "b1_report": b1["stored_report"],
        })
    return out


def gate_16(summaries, rows):
    d = summaries["A2"]["detection"]
    c = summaries["A2"]["cost"]
    st = summaries["A2"]["state_consistency"]
    cl = summaries["A2"]["closing_validation"]
    a1c = summaries["A1"]["cost"]
    checks = {
        "no_failures": bool(
            (summaries["A2"]["batch"].get("n_failures") or 0) == 0
            and len(rows) == 16),
        "overall_correct_ge_12": d["overall_correct"] >= 12,
        "local_correct_ge_8": d["local_correct"] >= 8,
        "local_tp_ge_5": d["local_tp"] >= 5,
        "local_fp_le_3": d["local_fp"] <= 3,
        "loc_hit_ge_3": d["loc_hit_n"] >= 3,
        "real_fp_le_2": d["real_fp"] <= 2,
        "no_silent_or_validation_failure": bool(
            cl.get("silent_report_rewrite_sessions_n", 0) == 0
            and cl.get("label_rewrite_sessions_n", 0) == 0
            and cl.get("validation_failed_sessions_n", 0) == 0),
        "no_abnormal_cost_or_investigation_regression": bool(
            c.get("all_input_tokens_total", 0) <= (a1c.get("all_input_tokens_total", 1) * 1.30)
            and c.get("elapsed_s_total", 0) <= (a1c.get("elapsed_s_total", 1) * 1.30)
            and c.get("all_generated_tokens_total", 0)
            <= (a1c.get("all_generated_tokens_total", 1) * 1.20)
            and d.get("local_uncertain", 0) <= (
                summaries["A1"]["detection"].get("local_uncertain", 0) + 2)),
    }
    return {"checks": checks, "all_passed": all(checks.values())}


def _merge_arm_dir(name, component_dirs, dest):
    """Build a read-only aggregate records/perf dir for a multi-batch arm."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    records = []
    perf_lines = []
    wall = startup = 0.0
    failures = 0
    gpu = {}
    for d in component_dirs:
        d = Path(d)
        recs = _json(d / "records.json", []) or []
        records.extend(recs)
        pc = d / "perf_calls.jsonl"
        if pc.exists():
            perf_lines.extend([ln for ln in pc.read_text(encoding="utf-8").splitlines()
                               if ln.strip()])
        meta = _json(d / "run_meta.json", {}) or {}
        if not meta:
            # remaining44 top level or batch meta
            gm = _json(d / "group_meta.json", {}) or {}
            meta = gm
        wall += float(meta.get("wall_elapsed_s") or 0)
        startup += float(meta.get("server_startup_s") or 0)
        failures += int(meta.get("n_failures") or 0)
        gs = meta.get("gpu_summary") or {}
        if gs:
            gpu.setdefault("samples", []).append(gs)
    (dest / "records.json").write_text(
        json.dumps(records, ensure_ascii=False), encoding="utf-8")
    (dest / "perf_calls.jsonl").write_text(
        "\n".join(perf_lines) + ("\n" if perf_lines else ""), encoding="utf-8")
    meta = {
        "schema": "merged_arm_14190/1", "arm": name,
        "n_records": len(records), "n_failures": failures,
        "wall_elapsed_s": round(wall, 3),
        "server_startup_s": round(startup, 3),
        "wall_total_including_server_startup_s": round(wall + startup, 3),
        "throughput_samples_per_s": round(len(records) / wall, 5) if wall else None,
        "gpu_summary_parts": gpu.get("samples", []),
    }
    (dest / "run_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return dest


def _components_60(exp, old_exp):
    base = ROOT / "sft_data/original_image_context_14185_20261223"
    return {
        "A0": [base / "A1_16", base / "A1_remaining44/batch1",
               base / "A1_remaining44/batch2"],
        "A1": [old_exp / "real_compare/A1_16",
               exp / "real_compare/A1_remaining44/batch1",
               exp / "real_compare/A1_remaining44/batch2"],
        "A2": [exp / "real_compare/A2_16",
               exp / "real_compare/A2_remaining44/batch1",
               exp / "real_compare/A2_remaining44/batch2"],
    }


def _components_200(exp, old_exp):
    base = ROOT / "sft_data/prompt_unification_14190_20261224/real_compare"
    return {
        "B0": [base / f"B0_200/batch{i}" for i in range(1, 5)],
        "B1": [base / f"B1_200/batch{i}" for i in range(1, 5)],
    }


def _gate_common(summary, ref_summary):
    d = summary["detection"]
    c = summary["cost"]
    st = summary["state_consistency"]
    cl = summary["closing_validation"]
    return {
        "engineering_stable": bool(
            (summary.get("batch", {}).get("n_failures") or 0) == 0
            and cl.get("silent_report_rewrite_sessions_n", 0) == 0
            and cl.get("label_rewrite_sessions_n", 0) == 0
            and cl.get("validation_failed_sessions_n", 0) == 0),
    }


def gate_60(summaries, rows):
    ref = summaries["A0"]
    out = {}
    for arm in ("A1", "A2"):
        s = summaries[arm]
        d = s["detection"]
        st = s["state_consistency"]
        cl = s["closing_validation"]
        c = s["cost"]
        refd = ref["detection"]
        refc = ref["cost"]
        improvements = {
            "local_f1_gt_ref": d["local_f1"] > refd["local_f1"],
            "loc_hit_gt_ref": d["loc_hit_n"] > refd["loc_hit_n"],
            "both_correct_gt_ref": d["both_correct"] > refd["both_correct"],
            "proactive_first_local_gt_ref": (
                st.get("first_verdict_before_local_measurement_n", 0)
                > ref["state_consistency"].get(
                    "first_verdict_before_local_measurement_n", 0)),
            "overall_efficiency_gt_ref": bool(
                (c.get("elapsed_s_total") or 0) < (refc.get("elapsed_s_total") or 0)
                or (c.get("all_input_tokens_total") or 0)
                < (refc.get("all_input_tokens_total") or 0)),
        }
        checks = {
            **_gate_common(s, ref),
            "overall_correct_ge_48": d["overall_correct"] >= 48,
            "local_correct_ge_38": d["local_correct"] >= 38,
            "both_correct_ge_35": d["both_correct"] >= 35,
            "local_tp_ge_9": d["local_tp"] >= 9,
            "local_fp_le_4": d["local_fp"] <= 4,
            "loc_hit_ge_9": d["loc_hit_n"] >= 9,
            "real_fp_increase_le_2": d["real_fp"] <= refd["real_fp"] + 2,
            "at_least_one_improvement": any(improvements.values()),
            "no_abnormal_cost_or_abstention": bool(
                c.get("expert_calls_total", 0) <= max(
                    1, refc.get("expert_calls_total", 1) * 1.25)
                and c.get("model_turns_total", 0) <= max(
                    1, refc.get("model_turns_total", 1) * 1.25)
                and d["local_uncertain"] <= refd["local_uncertain"] + 2),
        }
        out[arm] = {
            "checks": checks, "improvements": improvements,
            "all_passed": all(checks.values()),
        }
    selection = None
    if out["A2"]["all_passed"]:
        selection = "A2"
    elif out["A1"]["all_passed"]:
        selection = "A1"
    out["selection"] = selection
    out["comparison"] = {
        "A1_vs_A2": {
            "overall_correct": [summaries["A1"]["detection"]["overall_correct"],
                                summaries["A2"]["detection"]["overall_correct"]],
            "local_correct": [summaries["A1"]["detection"]["local_correct"],
                              summaries["A2"]["detection"]["local_correct"]],
            "local_f1": [summaries["A1"]["detection"]["local_f1"],
                         summaries["A2"]["detection"]["local_f1"]],
            "local_fp": [summaries["A1"]["detection"]["local_fp"],
                         summaries["A2"]["detection"]["local_fp"]],
            "loc_hit": [summaries["A1"]["detection"]["loc_hit_n"],
                        summaries["A2"]["detection"]["loc_hit_n"]],
        }
    }
    return out


def gate_200(summaries, rows):
    b0 = summaries["B0"]
    b1 = summaries["B1"]
    out = {
        "B0_n": b0["n"], "B1_n": b1["n"],
        "changed": sum(1 for r in rows if (
            r["b1_verdict"] != r["b0_verdict"]
            or r["b1_local"] != r["b0_local"])),
        "improved_overall": sum(
            1 for r in rows if not r["overall_correct_b0"] and r["overall_correct_b1"]),
        "regressed_overall": sum(
            1 for r in rows if r["overall_correct_b0"] and not r["overall_correct_b1"]),
        "improved_local": sum(
            1 for r in rows if not r["local_correct_b0"] and r["local_correct_b1"]),
        "regressed_local": sum(
            1 for r in rows if r["local_correct_b0"] and not r["local_correct_b1"]),
    }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default=str(DEFAULT_EXP))
    ap.add_argument("--stage", default="16")
    args = ap.parse_args()
    exp = Path(args.exp)
    out_dir = exp / "analysis"
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.stage == "16":
        manifest = _json(MANIFEST_16)
        samples = manifest["samples"]
        dirs = {
            "A0": OLD_EXP / "real_compare/A0_16",
            "A1": OLD_EXP / "real_compare/A1_16",
            "A2": exp / "real_compare/A2_16",
        }
        arms = ("A0", "A1", "A2")
    elif args.stage == "60":
        manifest = _json(ROOT / "sft_data/original_image_context_14185_20261223/manifests/samples_60_original.json")
        samples = manifest["samples"]
        comps = _components_60(exp, OLD_EXP)
        dirs = {}
        for arm, cd in comps.items():
            missing = [str(x) for x in cd if not (Path(x) / "records.json").exists()]
            if missing:
                raise SystemExit(f"missing components for {arm}: {missing}")
            dirs[arm] = _merge_arm_dir(arm, cd, out_dir / "merged" / f"{arm}_60")
        arms = ("A0", "A1", "A2")
    elif args.stage == "200":
        manifest = _json(ROOT / "sft_data/inference_acceleration_14166_20261221/samples_200.json")
        samples = manifest["samples"]
        comps = _components_200(exp, OLD_EXP)
        dirs = {}
        for arm, cd in comps.items():
            missing = [str(x) for x in cd if not (Path(x) / "records.json").exists()]
            if missing:
                raise SystemExit(f"missing components for {arm}: {missing}")
            dirs[arm] = _merge_arm_dir(arm, cd, out_dir / "merged" / f"{arm}_200")
        arms = ("B0", "B1")
    else:
        raise SystemExit("stage must be 16/60/200")
    rows_by_arm = {}
    summaries = {}
    for arm, d in dirs.items():
        rows, summary = arm_rows(arm, d, samples)
        rows_by_arm[arm] = rows
        summaries[arm] = summary
    if args.stage == "16":
        rows = compare_rows(rows_by_arm, samples)
    elif args.stage == "60":
        rows = compare_rows(rows_by_arm, samples)
    else:
        rows = compare_rows_200(rows_by_arm)
    gate = gate_16(summaries, rows) if args.stage == "16" else None
    if args.stage == "60":
        gate = gate_60(summaries, rows)
    if args.stage == "200":
        gate = gate_200(summaries, rows)
    _write(out_dir / f"summary_{args.stage}.json", {
        "schema": f"real_compare_14190_{args.stage}/1",
        "arms": {arm: summaries[arm] for arm in arms},
        "gate": gate,
    })
    _write(out_dir / f"per_image_{args.stage}.json", rows)
    _write_csv(out_dir / f"per_image_{args.stage}.csv", rows)
    # Cases with label/local changes or focus samples.
    focus_ids = [
        "autosplice__51724__authentic", "mnw__Real__DIV2K_valid_HR__0824__q95",
        "autosplice__67476__edited", "autosplice__55762__edited",
        "eb_gen_024_cat__edited", "eb_gen_024_cat__original",
        "eb_gen_026_bird__original", "eb_gen_026_bird__edited",
        "autosplice__44747__edited",
        "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    ]
    changed = [r for r in rows if (
        r["a2_verdict"] != r["a1_verdict"] or r["a2_local"] != r["a1_local"]
        or r["a1_verdict"] != r["a0_verdict"] or r["a1_local"] != r["a0_local"]
        or r["sample_id"] in focus_ids)]
    _write(out_dir / f"cases_{args.stage}.json", changed)
    # Prompt/message stats: compare A1 and A2 actual traces.
    import glob
    a1_traces = [json.loads(Path(p).read_text(encoding="utf-8"))
                 for p in sorted(glob.glob(str(dirs["A1"] / "traces/*.json")))]
    a2_traces = [json.loads(Path(p).read_text(encoding="utf-8"))
                 for p in sorted(glob.glob(str(dirs["A2"] / "traces/*.json")))]
    stats = {
        "a1_runtime_message_stats": pc.summarize_messages(a1_traces),
        "a2_runtime_message_stats": pc.summarize_messages(a2_traces),
    }
    prompt_compare = _json(out_dir / "prompt_compare_before_after.json")
    if prompt_compare:
        prompt_compare["a2_runtime_message_stats"] = stats["a2_runtime_message_stats"]
        _write(out_dir / "prompt_compare_before_after.json", prompt_compare)
    _write(out_dir / f"message_stats_{args.stage}.json", stats)
    compact = {arm: {k: summaries[arm][k] for k in (
        "n", "detection", "state_consistency", "closing_validation",
        "synthesis", "batch")} for arm in arms}
    for arm in arms:
        compact[arm]["cost"] = summaries[arm]["cost"]
    print(json.dumps({
        "gate": gate,
        "detection": {arm: summaries[arm]["detection"] for arm in arms},
        "cost": {arm: {k: summaries[arm]["cost"].get(k) for k in (
            "all_input_tokens_total", "all_generated_tokens_total",
            "expert_calls_total", "model_turns_total", "elapsed_s_total")}
            for arm in arms},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
