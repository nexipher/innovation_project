#!/usr/bin/env python3
"""§14.166 C/D group: one fresh vLLM 0.35 server reused across four fixed
batches; BI off (C) or on (D); sample-level resume; exact §14.165 C/D config."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from vllm_14164_common import (  # noqa: E402
    MODEL_ID, MODEL_REVISION, SERVED_MODEL_NAME, VLLM_PY,
    parse_server_log_info, scrape_metrics, start_server, stop_server, write_json,
)

EXP_DEFAULT = ROOT / "sft_data/inference_acceleration_14166_20261221"
CACHE_DIR = ROOT / "sft_data/five_dataset_200_20261208/cache"
BATCHES = (1, 2, 3, 4)
GROUP_BI = {"C": False, "D": True}


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def sha256(p: Path):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def gpu_summary(samples, interval=0.25):
    if not samples:
        return {"n": 0, "gpu_util_mean": None, "gpu_util_max": None,
                "mem_used_mb_mean": None, "mem_used_mb_max": None}
    utils = [s["gpu_util_pct"] for s in samples]
    mems = [s["mem_used_mb"] for s in samples]
    us = sorted(utils); ms = sorted(mems)
    return {
        "n": len(samples), "interval_s": interval,
        "gpu_util_mean": round(sum(utils) / len(utils), 2),
        "gpu_util_p50": us[len(us) // 2],
        "gpu_util_p95": us[min(len(us) - 1, int(0.95 * (len(us) - 1)))],
        "gpu_util_max": max(utils),
        "mem_used_mb_mean": round(sum(mems) / len(mems), 1),
        "mem_used_mb_max": max(mems),
        "mem_total_mb": samples[-1].get("mem_total_mb"),
    }


def load_records_any(out: Path):
    recs = load_json(out / "records.json")
    if isinstance(recs, list) and recs:
        return recs
    p = out / "records.jsonl"
    outl = []
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    outl.append(json.loads(line))
                except Exception:  # noqa: BLE001
                    pass
    return outl


def _vllm_version():
    try:
        return subprocess.check_output(
            [VLLM_PY, "-c", "import importlib.metadata as m; print(m.version('vllm'))"],
            text=True, timeout=30, stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        return None


def _run_command(cmd, log_path: Path):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    started = now_iso()
    t0 = time.perf_counter()
    lines.append(f"# command_started_at={started}\n$ {' '.join(str(c) for c in cmd)}\n")
    proc = subprocess.Popen([str(c) for c in cmd], cwd=str(ROOT),
                            env=os.environ.copy(), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        lines.append(line)
        sys.stdout.write(line)
        sys.stdout.flush()
    rc = proc.wait()
    wall = round(time.perf_counter() - t0, 3)
    lines.append(f"\n# command_finished_at={now_iso()} rc={rc} subprocess_wall_s={wall}\n")
    log_path.write_text("".join(lines), encoding="utf-8")
    return rc, wall


def _batch_cmd(group: str, batch: int, manifest: Path, out: Path, arm: str,
               server_url: str, probe_cache: Path):
    return [
        sys.executable, str(ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(manifest),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "vllm_http",
        "--concurrency", "4",
        "--arm", arm,
        "--server-url", server_url,
        "--model-id", MODEL_ID,
        "--model-revision", MODEL_REVISION,
        "--served-model-name", SERVED_MODEL_NAME,
        "--max-model-len", "65536",
        "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", "4",
        "--max-num-batched-tokens", "8192",
        "--limit-images", "16",
        "--mm-processor-cache-gb", "4.0",
        "--seed", "0",
        "--log-submit-events",
        "--cache-dir", str(CACHE_DIR),
        "--probe-cache", str(probe_cache),
        "--enable-prefix-caching",
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=("C", "D"))
    ap.add_argument("--exp-dir", default=str(EXP_DEFAULT))
    args = ap.parse_args()
    group = args.group
    exp = Path(args.exp_dir).resolve()
    group_dir = exp / group
    group_dir.mkdir(parents=True, exist_ok=True)
    probe_cache_path = exp / "expert_cache/probe_cache.json"
    if not probe_cache_path.exists():
        raise SystemExit(f"missing probe cache {probe_cache_path}")
    samples_all = (load_json(exp / "samples_200.json") or {})["samples"]
    samples_by_id = {s["sample_id"]: s for s in samples_all}
    manifests = {}
    expected = {}
    for b in BATCHES:
        m = (load_json(exp / f"samples_batch{b}.json") or {})["samples"]
        manifests[b] = m
        expected[b] = [s["sample_id"] for s in m]

    existing_by_batch = {}
    pending = {}
    for b in BATCHES:
        out = group_dir / f"batch{b}"
        out.mkdir(parents=True, exist_ok=True)
        (out / "traces").mkdir(exist_ok=True)
        recs = load_records_any(out)
        by = {r.get("sample_id"): r for r in recs if r.get("sample_id") in set(expected[b])}
        existing_by_batch[b] = by
        missing = [sid for sid in expected[b] if sid not in by]
        if missing:
            pending[b] = missing
    if not pending:
        print(f"[{group}] all four batches already complete; nothing to run", flush=True)
        try:
            import progress_14166
            progress_14166.update_progress(exp)
        except Exception as exc:  # noqa: BLE001
            print(f"[{group}] progress warning: {exc}", flush=True)
        return 0

    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    from mllm.perf_profile import GpuSampler, perf_env_info

    group_started_at = now_iso()
    t_group0 = time.perf_counter()
    sampler = GpuSampler(0.25)
    sampler.start()
    env_before = perf_env_info()
    proc = log_f = None
    base_url = None
    smeta = None
    group_metrics_start = None
    batch_entries = []
    t_first_batch_start = None
    t_last_batch_end = None
    try:
        base_url, proc, smeta, log_f = start_server(
            group_dir, bi_enabled=GROUP_BI[group], dev_mode=False,
            enable_per_request_metrics=False, attention_backend="FLASH_ATTN",
            gpu_memory_utilization=0.78, max_model_len=65536,
            max_num_batched_tokens=8192, max_num_seqs=4,
            limit_images=16, mm_processor_cache_gb=4.0,
            seed=0, enable_prefix_caching=True)
        cold_start_s = smeta.get("cold_start_s")
        group_metrics_start = scrape_metrics(
            base_url, group_dir / "server_metrics_group_start.txt")
        for b in BATCHES:
            out = group_dir / f"batch{b}"
            ids = expected[b]
            old_map = existing_by_batch[b]
            missing = pending.get(b)
            if not missing:
                print(f"[{group}/batch{b}] already complete; skip", flush=True)
                continue
            partial = len(old_map) > 0
            manifest_to_use = exp / f"samples_batch{b}.json"
            backup = None
            if partial:
                tmp_manifest = exp / "logs" / f"tmp_{group}_batch{b}_resume.json"
                tmp_payload = dict(load_json(exp / f"samples_batch{b}.json"))
                tmp_payload["samples"] = [s for s in manifests[b]
                                          if s["sample_id"] in set(missing)]
                tmp_manifest.write_text(json.dumps(tmp_payload, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
                manifest_to_use = tmp_manifest
                backup = {
                    "out": out, "old_records": list(old_map.values()),
                    "old_failures": load_json(out / "failures.json", []) or [],
                    "old_perf": (out / "perf_calls.jsonl").read_text(encoding="utf-8")
                    if (out / "perf_calls.jsonl").exists() else "",
                    "old_gpu_samples": (out / "gpu_samples.jsonl").read_text(encoding="utf-8")
                    if (out / "gpu_samples.jsonl").exists() else "",
                    "old_run_meta": load_json(out / "run_meta.json", {}) or {},
                }
            arm = f"14166_{group}_batch{b}"
            cmd = _batch_cmd(group, b, manifest_to_use, out, arm, base_url, probe_cache_path)
            cmd_meta = {
                "group": group, "batch": b, "kind": "vllm", "bi_enabled": GROUP_BI[group],
                "manifest": str(manifest_to_use.relative_to(ROOT)) if ROOT in manifest_to_use.parents else str(manifest_to_use),
                "manifest_sha256": sha256(manifest_to_use),
                "full_manifest": f"samples_batch{b}.json",
                "full_manifest_sha256": sha256(exp / f"samples_batch{b}.json"),
                "samples_n": len(ids), "pending_n": len(missing),
                "resume_partial": partial,
                "cmd": cmd, "started_at": now_iso(),
                "server_url": base_url,
                "server_meta_path": str((group_dir / "vllm_server_meta.json").relative_to(ROOT)) if ROOT in (group_dir / "vllm_server_meta.json").parents else str(group_dir / "vllm_server_meta.json"),
                "max_new_tokens_investigation": 2048,
                "max_new_tokens_synthesis": 1024,
            }
            write_json(exp / "logs" / f"{group}_batch{b}.cmd.json", cmd_meta)
            batch_started_at = now_iso()
            if t_first_batch_start is None:
                t_first_batch_start = time.perf_counter()
            rc, sub_wall = _run_command(cmd, exp / "logs" / f"{group}_batch{b}.log")
            t_last_batch_end = time.perf_counter()
            batch_finished_at = now_iso()
            new_recs = load_json(out / "records.json", []) or []
            new_fails = load_json(out / "failures.json", []) or []
            new_meta = load_json(out / "run_meta.json", {}) or {}
            # merge partial resume if needed
            if backup is not None:
                old_by = {r["sample_id"]: r for r in backup["old_records"]}
                new_by = {r["sample_id"]: r for r in new_recs}
                merged = []
                for sid in ids:
                    if sid in new_by:
                        merged.append(new_by[sid])
                    elif sid in old_by:
                        merged.append(old_by[sid])
                failures = [f for f in backup["old_failures"]
                            if f.get("sample_id") not in {r["sample_id"] for r in merged}]
                failures += [f for f in new_fails
                             if f.get("sample_id") not in {r["sample_id"] for r in merged}]
                # perf calls: old + new (new file was truncated by new run)
                new_perf = (out / "perf_calls.jsonl").read_text(encoding="utf-8") \
                    if (out / "perf_calls.jsonl").exists() else ""
                (out / "perf_calls.jsonl").write_text(backup["old_perf"] + new_perf,
                                                      encoding="utf-8")
                new_gpu = (out / "gpu_samples.jsonl").read_text(encoding="utf-8") \
                    if (out / "gpu_samples.jsonl").exists() else ""
                merged_gpu_text = backup["old_gpu_samples"] + new_gpu
                (out / "gpu_samples.jsonl").write_text(merged_gpu_text, encoding="utf-8")
                gsamples = []
                for line in merged_gpu_text.splitlines():
                    if line.strip():
                        try:
                            gsamples.append(json.loads(line))
                        except Exception:  # noqa: BLE001
                            pass
                gsum = gpu_summary(gsamples)
                write_json(out / "gpu_summary.json", gsum)
                old_meta = backup["old_run_meta"]
                merged_meta = dict(new_meta)
                merged_meta.update({
                    "started_at": old_meta.get("started_at") or new_meta.get("started_at"),
                    "samples": ids,
                    "n_records": len(merged), "n_failures": len(failures),
                    "wall_elapsed_s": round(float(old_meta.get("wall_elapsed_s") or 0)
                                            + float(new_meta.get("wall_elapsed_s") or 0), 3),
                    "resumed_runs": (old_meta.get("resumed_runs") or []) + [{
                        "resumed_at": now_iso(), "pending_n": len(missing),
                        "new_records": len(new_recs), "new_failures": len(new_fails),
                        "new_wall_s": new_meta.get("wall_elapsed_s"),
                    }],
                    "gpu_summary": gsum,
                    "ok": (not failures and len(merged) == len(ids)),
                })
                if old_meta.get("server_metrics_before"):
                    merged_meta["server_metrics_before"] = old_meta["server_metrics_before"]
                write_json(out / "run_meta.json", merged_meta)
                recs = merged
                fails = failures
                run_meta = merged_meta
            else:
                recs = new_recs
                fails = new_fails
                run_meta = new_meta
            write_json(out / "records.json", recs)
            (out / "records.jsonl").write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs),
                encoding="utf-8")
            write_json(out / "failures.json", fails)
            (out / "failures.jsonl").write_text(
                "".join(json.dumps(f, ensure_ascii=False) + "\n" for f in fails),
                encoding="utf-8")
            got_ids = [r.get("sample_id") for r in recs]
            ok = (rc == 0 and len(recs) == len(ids) and len(fails) == 0
                  and got_ids == ids)
            b_entry = {
                "batch": f"batch{b}", "out": str(out.relative_to(ROOT)) if ROOT in out.parents else str(out),
                "manifest": f"samples_batch{b}.json",
                "manifest_sha256": cmd_meta["full_manifest_sha256"],
                "samples_n": len(ids), "records_n": len(recs),
                "failures_n": len(fails), "failures": fails[:5],
                "started_at": batch_started_at, "finished_at": batch_finished_at,
                "returncode": rc, "subprocess_wall_s": sub_wall,
                "batch_wall_s": sub_wall,
                "run_wall_s": run_meta.get("wall_elapsed_s"),
                "records_order_matches_manifest": got_ids == ids,
                "ok": ok,
            }
            batch_entries.append(b_entry)
            try:
                import progress_14166
                progress_14166.update_progress(exp)
            except Exception as exc:  # noqa: BLE001
                print(f"[{group}] progress warning: {exc}", flush=True)
            print(f"[{'DONE' if ok else 'FAIL'}] {group}/batch{b}: "
                  f"records={len(recs)}/{len(ids)} fails={len(fails)} rc={rc} wall={sub_wall}s",
                  flush=True)
            if not ok:
                raise RuntimeError(
                    f"{group} batch{b} failed rc={rc} records={len(recs)}/{len(ids)} "
                    f"failures={len(fails)} order_ok={got_ids == ids} first_failure={fails[:1]}")
        # finalize group
        total_wall = round(time.perf_counter() - t_group0, 3)
        gpu_all = sampler.stop()
        with (group_dir / "gpu_samples.jsonl").open("w", encoding="utf-8") as fh:
            for x in sampler.samples:
                fh.write(json.dumps(x) + "\n")
        write_json(group_dir / "gpu_summary.json", gpu_all)
        group_metrics_end = scrape_metrics(
            base_url, group_dir / "server_metrics_group_end.txt")
        server_log_info = parse_server_log_info(Path(smeta.get("log_path") or ""))
        engine_envs = []
        for p in (smeta or {}).get("process_tree") or []:
            if p.get("cmd") and any("EngineCore" in str(x) for x in p.get("cmd", [])):
                engine_envs.append({"pid": p.get("pid"),
                                    "env_selected": p.get("env_selected") or {}})
        stop_server(proc, log_f)
        proc = log_f = None
        # collect all batches (including skipped completed)
        all_entries = []
        recs_all = []
        fails_all = []
        executed_map = {e["batch"]: e for e in batch_entries}
        for b in BATCHES:
            out = group_dir / f"batch{b}"
            ids = expected[b]
            recs = load_records_any(out)
            by = {r.get("sample_id"): r for r in recs if r.get("sample_id") in set(ids)}
            ordered = [by[sid] for sid in ids if sid in by]
            fs = load_json(out / "failures.json", []) or []
            rm = load_json(out / "run_meta.json", {}) or {}
            recs_all += ordered
            fails_all += fs
            ex = executed_map.get(f"batch{b}")
            wall_b = (ex or {}).get("batch_wall_s") or rm.get("wall_elapsed_s")
            all_entries.append({
                "batch": f"batch{b}", "out": str(out.relative_to(ROOT)) if ROOT in out.parents else str(out),
                "manifest": f"samples_batch{b}.json",
                "manifest_sha256": sha256(exp / f"samples_batch{b}.json"),
                "samples_n": len(ids), "records_n": len(ordered),
                "failures_n": len(fs), "failures": fs[:5],
                "started_at": (ex or {}).get("started_at") or rm.get("started_at"),
                "finished_at": (ex or {}).get("finished_at") or rm.get("finished_at"),
                "wall_elapsed_s": wall_b,
                "subprocess_wall_s": wall_b,
                "batch_wall_s": wall_b,
                "run_wall_s": rm.get("wall_elapsed_s"),
                "records_order_matches_manifest": [r["sample_id"] for r in ordered] == ids,
                "ok": (not fs and len(ordered) == len(ids)),
            })
        batch_wall_span = round(sum(float(b.get("wall_elapsed_s") or 0)
                                    for b in all_entries), 3)
        gm = {
            "schema": "inference_accel_166_group_meta/1",
            "group": group, "kind": "vllm", "status": "completed",
            "bi_enabled": GROUP_BI[group],
            "runtime": "vllm_http", "concurrency": 4,
            "started_at": group_started_at, "finished_at": now_iso(),
            "cold_start_s": cold_start_s,
            "total_wall_s": total_wall,
            "batch_wall_s": (round(t_last_batch_end - t_first_batch_start, 3)
                             if t_first_batch_start is not None and t_last_batch_end is not None
                             else batch_wall_span),
            "inter_batch_gap_s": 0.0,
            "batches": all_entries,
            "records_n": len(recs_all), "failures_n": len(fails_all),
            "samples_n": sum(b["samples_n"] for b in all_entries),
            "enable_prefix_caching": True,
            "attention_backend_requested": "FLASH_ATTN",
            "gpu_memory_utilization": 0.78,
            "max_model_len": 65536,
            "max_num_seqs": 4,
            "max_num_batched_tokens": 8192,
            "limit_images": 16,
            "mm_processor_cache_gb": 4.0,
            "max_new_tokens_investigation": 2048,
            "max_new_tokens_synthesis": 1024,
            "seed": 0,
            "server_url": base_url,
            "server_meta": smeta,
            "server_cmd": (smeta or {}).get("cmd"),
            "vllm_version": _vllm_version(),
            "vllm_env": str(Path(VLLM_PY).parent.parent),
            "server_log_info": server_log_info,
            "engine_core_env": engine_envs,
            "server_metrics_group_start": group_metrics_start,
            "server_metrics_group_end": group_metrics_end,
            "gpu_summary_full_group": gpu_all,
            "cache_dir": str(CACHE_DIR.resolve()),
            "probe_cache": str(probe_cache_path.resolve()),
            "cache_policy": "A/C/D share identical historical 200-image probe/trufor/pim measurements; server once per group across four consecutive batches.",
        }
        write_json(group_dir / "group_meta.json", gm)
        try:
            import progress_14166
            progress_14166.update_progress(exp)
        except Exception as exc:  # noqa: BLE001
            print(f"[{group}] progress warning: {exc}", flush=True)
        print(f"[GROUP DONE] {group}: records={len(recs_all)}/200 failures={len(fails_all)} "
              f"total_wall={total_wall}s batch_wall={batch_wall_span}s cold={cold_start_s}s "
              f"gpu_peak={gpu_all.get('mem_used_mb_max')}MB", flush=True)
        return 0
    except Exception as exc:  # noqa: BLE001
        try:
            sampler.stop()
        except Exception:  # noqa: BLE001
            pass
        if proc is not None:
            stop_server(proc, log_f)
        print(f"[STOP] {group}: {type(exc).__name__}: {exc}", flush=True)
        try:
            import progress_14166
            progress_14166.update_progress(exp)
        except Exception:  # noqa: BLE001
            pass
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
