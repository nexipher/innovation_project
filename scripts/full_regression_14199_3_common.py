#!/usr/bin/env python3
"""Shared read-only helpers for §14.199.3 full 140 x 6 regression."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
EXP = FIX / "sft_data/full_regression_14199_3_20261225"
BASE_14198 = MAIN / "sft_data/trufor_full_regression_14198_20261224"
BASE_14197 = MAIN / "sft_data/trufor_evidence_adoption_14197_20261224"
BASE_WT = Path("/root/autodl-tmp/innovation_project_baseline_14196")
sys.path.insert(0, str(FIX))

ARMS = ("A0", "A1", "A2", "B0", "B1", "B2")
HIST_ARMS = ("A0", "A1", "B0", "B1")
NEW_ARMS = ("A2", "B2")
FAST_ARMS = ("A0", "A1", "A2")
DEEP_ARMS = ("B0", "B1", "B2")

CACHES = {
    "orig60": {
        "cache_dir": "/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache",
        "probe_cache": "/root/autodl-tmp/innovation_project/sft_data/inference_acceleration_14165_20261221/expert_cache/probe_cache.json",
    },
    "pilot50": {
        "cache_dir": "/root/autodl-tmp/innovation_project/sft_data/pilot50_cross_domain_14171_20261222/cache",
        "probe_cache": "/root/autodl-tmp/innovation_project/sft_data/pilot50_cross_domain_14171_20261222/expert_measurements/probe_cache.json",
    },
    "eval30": {
        "cache_dir": "/root/autodl-tmp/innovation_project/sft_data/eval30_standardized_14173_20261222/cache",
        "probe_cache": "/root/autodl-tmp/innovation_project/sft_data/eval30_standardized_14173_20261222/expert_measurements/probe_cache.json",
    },
}

INITIAL_FAST_NEW = (
    "<image>\n请快速判断这张图像总体上更可能为 Real 还是 Fake。"
    "最终只交付总体结论和一句依据；仍须按系统提示的协议输出："
    "调用专家时先输出 <planning>...</planning> 再给唯一 <call_x>，"
    "结案时先输出 <reasoning>...</reasoning> 再给完整 <verdict>"
    "（JSON 仅含 verdict 和 report）；证据充分就结案，有疑点再补测。")
INITIAL_DEEP_NEW = (
    "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
    "首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。")
INITIAL_FAST_OLD = (
    "<image>\n请快速判断这张图像总体上更可能为 Real 还是 Fake。"
    "只回答总体结论和一句依据；证据充分就结案，有疑点再补测。")
INITIAL_DEEP_OLD = INITIAL_DEEP_NEW

ARM_META = {
    "A0": {"mode": "fast", "version": "§14.196 baseline fast",
           "prompt_hash": "7d4bfa117fab7a84", "synthesis": "baseline_14.196",
           "initial_user": INITIAL_FAST_OLD,
           "target_commit": "e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd",
           "source_kind": "reused"},
    "A1": {"mode": "fast", "version": "§14.197 new fast",
           "prompt_hash": "bbe0e3e86fce3431", "synthesis": "new_14.197",
           "initial_user": INITIAL_FAST_OLD,
           "target_commit": "5e81ccbe1eb34177fc903a51c38917d8efb1e012",
           "source_kind": "reused"},
    "A2": {"mode": "fast", "version": "§14.199.2c integrated fast",
           "prompt_hash": "eca8554513fb3487", "synthesis": "baseline_14.196",
           "initial_user": INITIAL_FAST_NEW,
           "target_commit": "1f6b7e1daf29b55bd230543ebd3e93abda863dbf",
           "source_kind": "new"},
    "B0": {"mode": "deep", "version": "§14.196 baseline deep",
           "prompt_hash": "8270f418371e3fea", "synthesis": "baseline_14.196",
           "initial_user": INITIAL_DEEP_OLD,
           "target_commit": "e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd",
           "source_kind": "reused"},
    "B1": {"mode": "deep", "version": "§14.197 new deep",
           "prompt_hash": "9f36f652cdb7e524", "synthesis": "new_14.197",
           "initial_user": INITIAL_DEEP_OLD,
           "target_commit": "5e81ccbe1eb34177fc903a51c38917d8efb1e012",
           "source_kind": "reused"},
    "B2": {"mode": "deep", "version": "§14.199.2c integrated deep",
           "prompt_hash": "21814714f746a70f", "synthesis": "baseline_14.196",
           "initial_user": INITIAL_DEEP_NEW,
           "target_commit": "1f6b7e1daf29b55bd230543ebd3e93abda863dbf",
           "source_kind": "new"},
}

H14197_DIRS = {
    ("A0", "orig16"): [BASE_14197 / "fast/A0"],
    ("A1", "orig16"): [BASE_14197 / "fast/A1"],
    ("B0", "orig16"): [BASE_14197 / "deep/B0"],
    ("B1", "orig16"): [BASE_14197 / "deep/B1"],
    ("A0", "cross12"): [BASE_14197 / "cross_domain_cases/fast_A0/pilot50",
                        BASE_14197 / "cross_domain_cases/fast_A0/eval30"],
    ("A1", "cross12"): [BASE_14197 / "cross_domain_cases/fast_A1/pilot50",
                        BASE_14197 / "cross_domain_cases/fast_A1/eval30"],
    ("B0", "cross12"): [BASE_14197 / "cross_domain_cases/B0/pilot50",
                        BASE_14197 / "cross_domain_cases/B0/eval30"],
    ("B1", "cross12"): [BASE_14197 / "cross_domain_cases/B1/pilot50",
                        BASE_14197 / "cross_domain_cases/B1/eval30"],
}
HIST_B0_REM44_DIRS = [
    MAIN / "sft_data/deep_a1_validation_fix_14191_20261224/A1Fix_60/remaining44/batch1",
    MAIN / "sft_data/deep_a1_validation_fix_14191_20261224/A1Fix_60/remaining44/batch2",
]
HIST_B0_CROSS68_DIRS = [
    MAIN / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/pilot50/batch1",
    MAIN / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/pilot50/batch2",
    MAIN / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/eval30_standardized/batch1",
    MAIN / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/eval30_standardized/batch2",
    MAIN / "sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/B1_A1Fix/pilot50/rerun_1002_hotfix",
]
BATCH_NAMES_14198 = ["orig44_batch1", "orig44_batch2",
                     "cross68_pilot50_batch1", "cross68_pilot50_batch2",
                     "cross68_eval30_batch1", "cross68_eval30_batch2"]

BATCH_MANIFESTS = {
    "orig60_batch1": EXP / "manifests/orig60/samples_orig60_batch1.json",
    "orig60_batch2": EXP / "manifests/orig60/samples_orig60_batch2.json",
    "cross80_pilot50_batch1": EXP / "manifests/cross80/samples_cross80_pilot50_batch1.json",
    "cross80_pilot50_batch2": EXP / "manifests/cross80/samples_cross80_pilot50_batch2.json",
    "cross80_eval30_batch1": EXP / "manifests/cross80/samples_cross80_eval30_batch1.json",
    "cross80_eval30_batch2": EXP / "manifests/cross80/samples_cross80_eval30_batch2.json",
}
STAGE_BATCHES = {
    1: ("A2", ["orig60_batch1", "orig60_batch2"]),
    2: ("B2", ["orig60_batch1", "orig60_batch2"]),
    3: ("A2", ["cross80_pilot50_batch1", "cross80_pilot50_batch2",
               "cross80_eval30_batch1", "cross80_eval30_batch2"]),
    4: ("B2", ["cross80_pilot50_batch1", "cross80_pilot50_batch2",
               "cross80_eval30_batch1", "cross80_eval30_batch2"]),
}
STAGE_NAMES = {
    0: "stage0_baseline_input_cache_runtime_audit",
    1: "orig60_fast_A2",
    2: "orig60_deep_B2",
    3: "cross80_fast_A2",
    4: "cross80_deep_B2",
    5: "full140_analysis_workbench",
}
ALL_BATCHES = list(BATCH_MANIFESTS)


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def wcsv(path, rows, fields=None):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def sha256_text(s):
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()


def load_manifest_samples(path):
    d = jload(path, None)
    if d is None:
        return []
    if isinstance(d, dict):
        return list(d.get("samples") or [])
    return list(d)


def load_truth():
    return {s["sample_id"]: s for s in load_manifest_samples(EXP / "manifests/samples_140.json")}


def load_records_from_dir(d):
    d = Path(d)
    out = {}
    for name in ("records.json", "records.jsonl"):
        p = d / name
        if not p.exists():
            continue
        if p.suffix == ".jsonl":
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
                    if x.strip()]
        else:
            data = jload(p, [])
            rows = data if isinstance(data, list) else data.get("records", [])
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                out[str(r["sample_id"])] = r
        if out:
            break
    return out


def resolve_trace_path(rec):
    tp = (rec or {}).get("trace_path")
    if not tp:
        return None
    p = Path(tp)
    if p.is_absolute():
        return p
    for root in (FIX, MAIN):
        cand = root / p
        if cand.exists():
            return cand
    return MAIN / p


def trace_of(rec):
    p = resolve_trace_path(rec)
    if p is None or not p.exists():
        return {}
    try:
        return jload(p, {}) or {}
    except Exception:  # noqa: BLE001
        return {}


def new_arm_dir(arm, batch):
    meta = ARM_META[arm]
    return EXP / ("fast" if meta["mode"] == "fast" else "deep") / arm / batch


def _historical_sources():
    srcs = {arm: [] for arm in HIST_ARMS}
    for (arm, setg), dirs in H14197_DIRS.items():
        for d in dirs:
            srcs[arm].append((d, "reused_14197", f"§14.197 {arm} {setg}"))
    for arm in ("A0", "A1", "B1"):
        for batch in BATCH_NAMES_14198:
            sub = "fast" if arm.startswith("A") else "deep"
            srcs[arm].append((BASE_14198 / sub / arm / batch, "new_14198",
                              f"§14.198 new {arm} {batch}"))
    for d in HIST_B0_REM44_DIRS:
        srcs["B0"].append((d, "reused_hist", "§14.192 A1-Fix60 remaining44"))
    for d in HIST_B0_CROSS68_DIRS:
        srcs["B0"].append((d, "reused_hist", "§14.193 B1_A1Fix cross80"))
    return srcs


def load_arm_entries(arm, samples_filter=None):
    """Return {sample_id: {record, trace_path, source_dir, source_kind, source_label}}."""
    out = {}
    if arm in HIST_ARMS:
        for d, kind, label in _historical_sources()[arm]:
            if not d.exists():
                continue
            for sid, rec in load_records_from_dir(d).items():
                out[sid] = {"record": rec, "trace_path": resolve_trace_path(rec),
                            "source_dir": str(d), "source_kind": "reused",
                            "source_label": label}
    elif arm in NEW_ARMS:
        for batch in ALL_BATCHES:
            d = new_arm_dir(arm, batch)
            if not d.exists():
                continue
            for sid, rec in load_records_from_dir(d).items():
                out[sid] = {"record": rec, "trace_path": resolve_trace_path(rec),
                            "source_dir": str(d), "source_kind": "new",
                            "source_label": f"§14.199.3 new {arm} {batch}"}
    if samples_filter is not None:
        out = {k: v for k, v in out.items() if k in samples_filter}
    return out


def aggregate_records(recs):
    s = {"n": len(recs), "model_calls": 0, "expert_calls": 0,
         "format_retries": 0, "truncations": 0, "validation_failures": 0,
         "input_tokens": 0, "generated_tokens": 0,
         "elapsed_s": [], "model_turns": 0, "expert_call_total": 0}
    for r in recs.values() if isinstance(recs, dict) else recs:
        s["model_calls"] += int(r.get("model_call_attempts") or len(r.get("model_calls") or []))
        s["expert_calls"] += int(r.get("expert_calls") or len(r.get("executed_order") or []))
        s["model_turns"] += int(r.get("model_turns") or 0)
        s["format_retries"] += int(r.get("format_retries") or 0)
        s["truncations"] += int(r.get("truncated_calls") or 0)
        vv = r.get("verdict_validation") or {}
        bad = bool(r.get("verdict_validation_failed")
                   or (isinstance(vv, dict) and vv.get("status") == "failed")
                   or str(r.get("verdict_status") or "").startswith("failed")
                   or r.get("evidence_check_status") == "failed")
        s["validation_failures"] += int(bad)
        s["input_tokens"] += int(r.get("input_tokens") or 0)
        s["generated_tokens"] += int(r.get("generated_tokens") or 0)
        if isinstance(r.get("elapsed_s"), (int, float)):
            s["elapsed_s"].append(float(r["elapsed_s"]))
    return s


def write_arm_index(arm):
    meta = ARM_META[arm]
    sub = "fast" if meta["mode"] == "fast" else "deep"
    idx = {"schema": "full_regression_14199_3_arm_index/1",
           "arm": arm, "mode": meta["mode"], "version": meta["version"],
           "prompt_hash": meta["prompt_hash"], "target_commit": meta["target_commit"],
           "code_root": str(FIX), "batches": {}, "n_total": 0}
    for batch in ALL_BATCHES:
        d = EXP / sub / arm / batch
        recs = load_records_from_dir(d)
        if not recs:
            continue
        bs = jload(d / "batch_status.json", {}) or {}
        idx["batches"][batch] = {
            "dir": str(d.relative_to(EXP)), "n": len(recs),
            "status": bs.get("status"), "wall_s": bs.get("wall_s"),
            "failures": bs.get("failures"), "rc": bs.get("rc"),
            "manifest_n": len(load_manifest_samples(BATCH_MANIFESTS[batch])),
        }
        idx["n_total"] += len(recs)
    jwrite(EXP / sub / arm / "index.json", idx)
    return idx
