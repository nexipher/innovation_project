#!/usr/bin/env python3
"""Shared read-only helpers for §14.198 full paired regression (140 x 4)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/trufor_full_regression_14198_20261224"
BASE14197 = ROOT / "sft_data/trufor_evidence_adoption_14197_20261224"
BASE14191 = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
BASE14194 = ROOT / "sft_data/deep_validation_review_14194_20261224"
BASELINE_WT = Path("/root/autodl-tmp/innovation_project_baseline_14196")

ORIG_SOURCE = ROOT / "sft_data/original_image_context_14185_20261223/manifests"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
EVAL30 = ROOT / "sft_data/eval30_standardized_14173_20261222"
PUBLIC_60_MANIFEST = ORIG_SOURCE / "samples_60_original.json"
PUBLIC_16_MANIFEST = BASE14197 / "manifests/samples_16.json"
PUBLIC_44_B1 = ORIG_SOURCE / "samples_remaining44_batch1.json"
PUBLIC_44_B2 = ORIG_SOURCE / "samples_remaining44_batch2.json"
C12_MANIFEST = BASE14197 / "manifests/samples_cross12.json"
CROSS80_BATCH_MANIFESTS = {
    "pilot50_batch1": BASE14191 / "cross_domain80/manifests/samples_pilot50_batch1.json",
    "pilot50_batch2": BASE14191 / "cross_domain80/manifests/samples_pilot50_batch2.json",
    "eval30_batch1": BASE14191 / "cross_domain80/manifests/samples_eval30_batch1.json",
    "eval30_batch2": BASE14191 / "cross_domain80/manifests/samples_eval30_batch2.json",
}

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

PROMPT_HASHES = {
    "A0": {"fast": "7d4bfa117fab7a84", "full": "7d4bfa117fab7a84497cb4ba43045ebf004fd2a4bff0ba472e76955bf9533ea3", "chars": 27754},
    "A1": {"fast": "bbe0e3e86fce3431", "full": "bbe0e3e86fce343165724bdf55d252c481c4e7f19cfb44b260b6dbb44e3e6773", "chars": 33167},
    "B0": {"deep": "8270f418371e3fea", "full": "8270f418371e3fea1887e70ef2cdf15fe1bc4fc33a4bc4f570984afc87f3dd24", "chars": 44569},
    "B1": {"deep": "9f36f652cdb7e524", "full": "9f36f652cdb7e524c529535bd23c58267f5b616ca38ffb6092486689e8ada2c6", "chars": 45833},
    "SYNTH_BASELINE": {"fast": "aad42ae1eeb5f3dd", "full": "aad42ae1eeb5f3ddc56884dbfaa8891c7b56f6b53107fe99503a18c73b931a72", "chars": 1865},
    "SYNTH_NEW": {"fast": "476b1bfb677b9414", "full": "476b1bfb677b9414d0718923376741744f35b976ba981d13af5691b40dfcc2e7", "chars": 1992},
}

INITIAL_USER_FAST = "<image>\n请快速判断这张图像总体上更可能为 Real 还是 Fake。只回答总体结论和一句依据；证据充分就结案，有疑点再补测。"
INITIAL_USER_DEEP = "<image>\n请分析这张图像的真实性，并使用法证工具箱开展多轮质证。首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。"

ARM_META = {
    "A0": {
        "mode": "fast", "version": "§14.196 baseline fast",
        "prompt_hash": PROMPT_HASHES["A0"]["fast"],
        "synth_hash": PROMPT_HASHES["SYNTH_BASELINE"]["fast"],
        "synthesis": "baseline_14.196",
        "target_commit": "e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd",
        "target_runtime_commit": "7fc5e05b",
        "code_root": str(BASELINE_WT),
    },
    "A1": {
        "mode": "fast", "version": "§14.197 new fast",
        "prompt_hash": PROMPT_HASHES["A1"]["fast"],
        "synth_hash": PROMPT_HASHES["SYNTH_NEW"]["fast"],
        "synthesis": "new_14.197",
        "target_commit": "5e81ccbe1eb34177fc903a51c38917d8efb1e012",
        "target_runtime_commit": "fca1e19e",
        "code_root": str(ROOT),
    },
    "B0": {
        "mode": "deep", "version": "§14.196 baseline deep",
        "prompt_hash": PROMPT_HASHES["B0"]["deep"],
        "synth_hash": PROMPT_HASHES["SYNTH_BASELINE"]["fast"],
        "synthesis": "baseline_14.196",
        "target_commit": "e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd",
        "target_runtime_commit": "7fc5e05b",
        "code_root": str(BASELINE_WT),
    },
    "B1": {
        "mode": "deep", "version": "§14.197 new deep",
        "prompt_hash": PROMPT_HASHES["B1"]["deep"],
        "synth_hash": PROMPT_HASHES["SYNTH_NEW"]["fast"],
        "synthesis": "new_14.197",
        "target_commit": "5e81ccbe1eb34177fc903a51c38917d8efb1e012",
        "target_runtime_commit": "fca1e19e",
        "code_root": str(ROOT),
    },
}

# Reused sources from §14.197 (all 4 arms on orig16 & cross12), plus historical
# baseline deep runs for B0 remaining44 / remaining68 (read-only, never rewritten).
H14197_DIRS = {
    ("A0", "orig16"): [BASE14197 / "fast/A0"],
    ("A1", "orig16"): [BASE14197 / "fast/A1"],
    ("B0", "orig16"): [BASE14197 / "deep/B0"],
    ("B1", "orig16"): [BASE14197 / "deep/B1"],
    ("A0", "cross12"): [BASE14197 / "cross_domain_cases/fast_A0/pilot50",
                        BASE14197 / "cross_domain_cases/fast_A0/eval30"],
    ("A1", "cross12"): [BASE14197 / "cross_domain_cases/fast_A1/pilot50",
                        BASE14197 / "cross_domain_cases/fast_A1/eval30"],
    ("B0", "cross12"): [BASE14197 / "cross_domain_cases/B0/pilot50",
                        BASE14197 / "cross_domain_cases/B0/eval30"],
    ("B1", "cross12"): [BASE14197 / "cross_domain_cases/B1/pilot50",
                        BASE14197 / "cross_domain_cases/B1/eval30"],
}
HIST_B0_REM44_DIRS = [
    BASE14191 / "A1Fix_60/remaining44/batch1",
    BASE14191 / "A1Fix_60/remaining44/batch2",
]
HIST_B0_CROSS68_DIRS = [
    BASE14191 / "cross_domain80/B1_A1Fix/pilot50/batch1",
    BASE14191 / "cross_domain80/B1_A1Fix/pilot50/batch2",
    BASE14191 / "cross_domain80/B1_A1Fix/eval30_standardized/batch1",
    BASE14191 / "cross_domain80/B1_A1Fix/eval30_standardized/batch2",
    BASE14191 / "cross_domain80/B1_A1Fix/pilot50/rerun_1002_hotfix",
]

# New run directories created by §14.198 (only missing positions).
BATCH_NAMES = ["orig44_batch1", "orig44_batch2", "cross68_pilot50_batch1",
               "cross68_pilot50_batch2", "cross68_eval30_batch1",
               "cross68_eval30_batch2"]


def new_arm_dir(arm: str, batch: str) -> Path:
    return EXP / ("fast" if ARM_META[arm]["mode"] == "fast" else "deep") / arm / batch


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_manifest_samples(path):
    d = jload(path, None)
    if d is None:
        return []
    if isinstance(d, dict):
        return list(d.get("samples") or [])
    return list(d)


def load_records_from_dir(d: Path):
    """Return {sample_id: record} from records.json then records.jsonl (dedupe)."""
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
        break
    return out


def resolve_trace_path(rec):
    tp = (rec or {}).get("trace_path")
    if not tp:
        return None
    p = Path(tp)
    if not p.is_absolute():
        p = ROOT / p
    return p


def trace_of(rec):
    p = resolve_trace_path(rec)
    if p is None or not p.exists():
        return {}
    return jload(p, {}) or {}


def load_truth_samples():
    """Build normalized frozen 140-sample truth map from §14.185–§14.197 inputs."""
    frozen = jload(BASE14197 / "frozen_manifest.json", {})
    orig16_ids = {x["sample_id"] for x in frozen.get("original16", {}).get("samples", [])}
    c12_ids = set((frozen.get("cross12_truth") or {}).keys())
    c12_paths = {x["sample_id"]: x for x in frozen.get("cross12", [])}
    samples = {}
    for src in load_manifest_samples(PUBLIC_60_MANIFEST):
        s = dict(src)
        rel = s.get("path", "")
        s["path"] = str(ROOT / rel) if not Path(rel).is_absolute() else rel
        if s.get("mask_path") and not Path(s["mask_path"]).is_absolute():
            s["mask_path"] = str(ROOT / s["mask_path"])
        sid = str(s["sample_id"])
        s["task_set"] = "orig60"
        s["set_group"] = "orig16" if sid in orig16_ids else "orig_remaining44"
        s["truth_overall"] = s.get("label")
        s["truth_local"] = s.get("local_manipulation")
        s["score_primary"] = True
        s["observed_14197"] = sid in orig16_ids
        s["remaining_unobserved"] = sid not in orig16_ids
        s["batch_dataset"] = "orig60"
        samples[sid] = s
    truth50 = jload(PILOT / "manifests/truth_50.json", [])
    truth30 = jload(EVAL30 / "manifests/truth_30.json", [])
    for rows, base, img_base, batch_ds in (
            (truth50, PILOT, ROOT / "dataset/pilot50", "pilot50"),
            (truth30, EVAL30, ROOT / "dataset/eval30_standardized", "eval30")):
        for t in rows:
            sid = str(t["sample_id"])
            t = dict(t)
            meta = c12_paths.get(sid, {})
            mask = t.get("mask")
            mask_path = None
            if mask:
                mask_path = str(img_base / mask) if not Path(mask).is_absolute() else mask
            samples[sid] = {
                "sample_id": sid,
                "task_set": "cross80",
                "set_group": "cross12" if sid in c12_ids else "cross_remaining68",
                "dataset": t.get("dataset"),
                "source_id": t.get("source_id"),
                "group": t.get("group"),
                "label": t.get("label"),
                "truth_overall": t.get("label"),
                "truth_local": t.get("local"),
                "local_manipulation": t.get("local"),
                "mask_ratio": t.get("mask_ratio"),
                "resized": t.get("resized", meta.get("resized", False)),
                "score_primary": bool(t.get("score_primary", True)),
                "notes": t.get("notes"),
                "path": str(img_base / "images" / f"{sid}.jpg"),
                "mask_path": mask_path,
                "sha256_expected": t.get("sha256"),
                "mask_sha256_expected": t.get("mask_sha256"),
                "observed_14197": sid in c12_ids,
                "remaining_unobserved": sid not in c12_ids,
                "batch_dataset": batch_ds,
                "c12_manifest": meta,
            }
    # store expected hashes for 14197 original16 frozen manifest
    f16 = {x["sample_id"]: x for x in frozen.get("original16", {}).get("samples", [])}
    for sid, x in f16.items():
        if sid in samples:
            samples[sid]["sha256_expected"] = x.get("sha256")
            samples[sid]["mask_sha256_expected"] = x.get("mask_sha256")
    return samples


def load_all_arm_records(include_new=True):
    """Load records per arm with provenance.

    Returns {arm: {sid: {"record":..., "source_dir":..., "source_kind":
    "reused"|"new", "source_label":...}}}.
    Historical pilot50 old 1002 is overwritten by the post-hotfix rerun in
    HIST_B0_CROSS68_DIRS because the rerun directory is loaded last.
    """
    truth = load_truth_samples()
    out = {arm: {} for arm in ("A0", "A1", "B0", "B1")}

    def add(arm, d, kind, label):
        d = Path(d)
        recs = load_records_from_dir(d)
        for sid, r in recs.items():
            out[arm][sid] = {
                "record": r, "source_dir": str(d), "source_kind": kind,
                "source_label": label,
            }

    for (arm, setg), dirs in H14197_DIRS.items():
        for d in dirs:
            add(arm, d, "reused", f"§14.197 {arm} {setg}")
    for d in HIST_B0_REM44_DIRS:
        add("B0", d, "reused", "§14.192 A1-Fix60 remaining44")
    for d in HIST_B0_CROSS68_DIRS:
        lbl = ("§14.193 B1_A1Fix pilot50 rerun1002(post-hotfix)"
               if "rerun_1002_hotfix" in str(d) else
               "§14.193 B1_A1Fix cross80")
        add("B0", d, "reused", lbl)
    if include_new:
        for arm in ("A0", "A1", "B1"):
            for batch in BATCH_NAMES:
                d = new_arm_dir(arm, batch)
                if d.exists():
                    add(arm, d, "new", f"§14.198 new {arm} {batch}")
    # keep only known 140 truth ids
    for arm in out:
        out[arm] = {sid: v for sid, v in out[arm].items() if sid in truth}
    return out
