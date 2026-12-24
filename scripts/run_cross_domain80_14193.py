#!/usr/bin/env python3
"""§14.193 paired B0(main fbe1c65b) vs B1(A1-Fix) cross-domain80 runner.

Four paired batches: pilot50 25, pilot50 25, eval30-standardized 15, 15.
Uses frozen §14.173 standardized inputs/masks/caches (no stale resized cache).
Resume-safe; appends progress.jsonl/progress.txt after each half and pair.
"""
from __future__ import annotations

import argparse
import collections
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
B0_ROOT = Path("/root/autodl-tmp/innovation_project_a0_14189")
EXP = ROOT / "sft_data/deep_a1_validation_fix_14191_20261224"
OUT_ROOT = EXP / "cross_domain80"
ADAPT_DIR = EXP / "cross_domain80" / "manifests"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REV = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
EVAL30 = ROOT / "sft_data/eval30_standardized_14173_20261222"
PROGRESS_JSONL = EXP / "progress.jsonl"
PROGRESS_TXT = EXP / "progress.txt"
PROGRESS_STATS = OUT_ROOT / "cumulative_stats.json"

BATCHES = [
    {
        "name": "pilot50_batch1", "dataset_set": "pilot50",
        "source_manifest": PILOT / "manifests/samples_batch1.json",
        "expected": 25, "truth": PILOT / "manifests/truth_50.json",
        "cache_dir": PILOT / "cache",
        "probe_cache": PILOT / "expert_measurements/probe_cache.json",
    },
    {
        "name": "pilot50_batch2", "dataset_set": "pilot50",
        "source_manifest": PILOT / "manifests/samples_batch2.json",
        "expected": 25, "truth": PILOT / "manifests/truth_50.json",
        "cache_dir": PILOT / "cache",
        "probe_cache": PILOT / "expert_measurements/probe_cache.json",
    },
    {
        "name": "eval30_batch1", "dataset_set": "eval30_standardized",
        "source_manifest": EVAL30 / "manifests/samples_batch1.json",
        "expected": 15, "truth": EVAL30 / "manifests/truth_30.json",
        "cache_dir": EVAL30 / "cache",
        "probe_cache": EVAL30 / "expert_measurements/probe_cache.json",
    },
    {
        "name": "eval30_batch2", "dataset_set": "eval30_standardized",
        "source_manifest": EVAL30 / "manifests/samples_batch2.json",
        "expected": 15, "truth": EVAL30 / "manifests/truth_30.json",
        "cache_dir": EVAL30 / "cache",
        "probe_cache": EVAL30 / "expert_measurements/probe_cache.json",
    },
]
ARMS = [
    ("B0_main", B0_ROOT, "fbe1c65b"),
    ("B1_A1Fix", ROOT, "A1-Fix"),
]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def _records(out: Path):
    p = out / "records.jsonl"
    if not p.exists():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except Exception:  # noqa: BLE001
                pass
    return rows


def _failures(out: Path):
    p = out / "failures.jsonl"
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()
            if x.strip()]


def adapt_manifest(batch: dict) -> Path:
    ADAPT_DIR.mkdir(parents=True, exist_ok=True)
    dst = ADAPT_DIR / f"samples_{batch['name']}.json"
    if dst.exists():
        return dst
    src = _read_json(batch["source_manifest"], {}) or {}
    samples = []
    for s in src.get("samples") or []:
        s = dict(s)
        p = Path(str(s.get("path") or ""))
        if not p.is_absolute():
            s["path"] = str(ROOT / p)
        samples.append(s)
    dst.write_text(json.dumps({**src, "samples": samples},
                              ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    return dst


def preflight() -> dict:
    info = {"time": now_utc()}
    for key, path in (
            ("memory_max", "/sys/fs/cgroup/memory.max"),
            ("memory_current", "/sys/fs/cgroup/memory.current"),
            ("memory_events", "/sys/fs/cgroup/memory.events")):
        try:
            info[key] = Path(path).read_text(encoding="utf-8").strip()
        except Exception:  # noqa: BLE001
            pass
    try:
        info["gpu"] = subprocess.check_output(
            ["nvidia-smi", "-L"], text=True, timeout=15).strip()
    except Exception as exc:  # noqa: BLE001
        info["gpu"] = f"ERROR: {exc}"
    return info


def cumulative_stats() -> dict:
    from utils.eval_metrics import project_prediction
    truth_by = {}
    for b in BATCHES:
        for t in (_read_json(b["truth"], []) or []):
            truth_by[t["sample_id"]] = t
    out = {}
    for arm_name, _, _ in ARMS:
        rows = []
        for b in BATCHES:
            rows.extend(_records(OUT_ROOT / arm_name / b["dataset_set"] /
                                 b["name"].split("_", 1)[1]))
        counts = collections.Counter()
        by_dataset = collections.defaultdict(collections.Counter)
        for rec in rows:
            sid = rec.get("sample_id")
            t = truth_by.get(sid) or {}
            truth_o = t.get("label")
            truth_l = t.get("local")
            proj = project_prediction(rec)
            accepted = bool(proj["final_status"].get("verdict_accepted"))
            ds = str(t.get("dataset") or "unknown")
            if accepted and proj["recorded_overall"] == truth_o:
                counts["valid_overall_correct"] += 1
                by_dataset[ds]["valid_overall_correct"] += 1
            if accepted and proj["recorded_local"] == truth_l:
                counts["valid_local_correct"] += 1
                by_dataset[ds]["valid_local_correct"] += 1
            if not accepted:
                counts["not_accepted"] += 1
                by_dataset[ds]["not_accepted"] += 1
            if proj["recorded_overall"] == truth_o:
                counts["raw_overall_correct"] += 1
            if proj["recorded_local"] == truth_l:
                counts["raw_local_correct"] += 1
        out[arm_name] = {
            "n": len(rows),
            **{k: counts[k] for k in (
                "raw_overall_correct", "raw_local_correct",
                "valid_overall_correct", "valid_local_correct",
                "not_accepted")},
            "by_dataset": {k: dict(v) for k, v in sorted(by_dataset.items())},
        }
    PROGRESS_STATS.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS_STATS.write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return out


def progress(batch_name: str, done: int, total: int, failures: int,
             elapsed: float, note: str):
    remaining = max(0, total - done)
    line = {
        "time": now_utc(), "version": "B0/B1", "task": "§14.193",
        "batch": batch_name, "completed": done, "total_expected": total,
        "failures": failures,
        "cumulative_elapsed_s": round(elapsed, 3),
        "note": note,
    }
    with PROGRESS_JSONL.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")
    stats = cumulative_stats()
    PROGRESS_TXT.write_text(
        "task=§14.193 cross-domain80 B0(main fbe1c65b) vs B1(A1-Fix)\n"
        f"updated_at={line['time']}\nbatch={batch_name}\n"
        f"completed={done}/{total}\nfailures={failures}\n"
        f"cumulative_elapsed_s={line['cumulative_elapsed_s']}\n"
        f"stats={json.dumps(stats, ensure_ascii=False)}\n"
        f"resume={OUT_ROOT}/<arm>/<dataset_set>/<batch>\n"
        f"note={note}\n", encoding="utf-8")


def run_arm(batch_name: str, arm_name: str, code_root: Path,
            manifest: Path, cache_dir: Path, probe_cache: Path,
            out: Path, expected: int) -> tuple[int, int, float, bool]:
    out.mkdir(parents=True, exist_ok=True)
    status_path = out / "batch_status.json"
    if status_path.exists() and _read_json(status_path, {}).get(
            "status") == "done" and len(_records(out)) == expected:
        return len(_records(out)), 0, 0.0, True
    cmd = [
        sys.executable, str(code_root / "scripts/run_vllm_14160.py"),
        "--samples", str(manifest), "--out", str(out),
        "--mode", "deep", "--runtime", "vllm_http", "--concurrency", "4",
        "--arm", f"{arm_name}_{batch_name}_14193",
        "--vllm-bin", VLLM_BIN,
        "--model-id", MODEL_ID, "--model-revision", MODEL_REV,
        "--max-model-len", "65536", "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", "4", "--max-num-batched-tokens", "8192",
        "--limit-images", "16", "--mm-processor-cache-gb", "4.0",
        "--enable-prefix-caching", "--batch-invariant",
        "--attention-backend", "FLASH_ATTN", "--seed", "0",
        "--cache-dir", str(cache_dir), "--probe-cache", str(probe_cache),
        "--log-submit-events",
    ]
    log = out / "run.log"
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"START {now_utc()}\nCMD " + " ".join(cmd) + "\n")
        fh.flush()
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=str(code_root), stdout=fh,
                              stderr=subprocess.STDOUT)
        wall = round(time.time() - t0, 3)
        fh.write(f"END {now_utc()} rc={proc.returncode} wall={wall}\n")
        fh.flush()
    recs = _records(out)
    fails = _failures(out)
    ok = proc.returncode == 0 and len(recs) == expected and not fails
    status_path.write_text(json.dumps({
        "batch": batch_name, "arm": arm_name, "code_root": str(code_root),
        "manifest": str(manifest), "cache_dir": str(cache_dir),
        "probe_cache": str(probe_cache), "expected": expected,
        "records": len(recs), "failures": len(fails),
        "returncode": proc.returncode, "wall": wall,
        "status": "done" if ok else "failed", "finished_at": now_utc(),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{arm_name} {batch_name}: {len(recs)}/{expected} "
          f"failures={len(fails)} rc={proc.returncode} wall={wall}s",
          flush=True)
    return len(recs), len(fails), wall, ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only-batch", default=None)
    ap.add_argument("--only-arm", default=None)
    args = ap.parse_args()
    EXP.mkdir(parents=True, exist_ok=True)
    pf = preflight()
    print("PREFLIGHT", json.dumps(pf, ensure_ascii=False), flush=True)
    if "ERROR" in str(pf.get("gpu")):
        print("GPU preflight failed", flush=True)
        return 2
    total = 80 * 2
    elapsed = 0.0
    for batch in BATCHES:
        if args.only_batch and args.only_batch != batch["name"]:
            continue
        manifest = adapt_manifest(batch)
        if not batch["probe_cache"].exists():
            print("missing probe cache", batch["probe_cache"], flush=True)
            return 2
        if not batch["cache_dir"].exists():
            print("missing cache dir", batch["cache_dir"], flush=True)
            return 2
        for arm_name, code_root, _ in ARMS:
            if args.only_arm and args.only_arm != arm_name:
                continue
            out = OUT_ROOT / arm_name / batch["dataset_set"] / \
                batch["name"].split("_", 1)[1]
            _, fails, wall, ok = run_arm(
                batch["name"], arm_name, code_root, manifest,
                batch["cache_dir"], batch["probe_cache"], out,
                batch["expected"])
            elapsed += wall
            done = sum(len(_records(OUT_ROOT / a / b["dataset_set"] /
                                    b["name"].split("_", 1)[1]))
                       for b in BATCHES for a, _, _ in ARMS)
            progress(batch["name"], done, total, fails, elapsed,
                     f"{arm_name}_batch_done" if ok else
                     f"{arm_name}_batch_failed")
            if not ok:
                print(f"stopping on failed {arm_name} {batch['name']}",
                      flush=True)
                return 1
    done = sum(len(_records(OUT_ROOT / a / b["dataset_set"] /
                            b["name"].split("_", 1)[1]))
               for b in BATCHES for a, _, _ in ARMS)
    requested = [b for b in BATCHES
                 if not args.only_batch or b["name"] == args.only_batch]
    requested_arms = [a for a in ARMS
                      if not args.only_arm or a[0] == args.only_arm]
    expected_requested = sum(b["expected"] for b in requested) * len(
        requested_arms)
    note = ("all_pairs_done" if done == total
            else f"requested_batches_done_{done}_of_{total}")
    progress(requested[-1]["name"] if requested else "complete",
             done, total, 0, elapsed, note)
    return 0 if (done == total or expected_requested > 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
