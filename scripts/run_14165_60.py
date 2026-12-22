#!/usr/bin/env python3
"""§14.165 60-image three-config validation runner (A, C1, C2, D1, D2).

A  = Transformers serial baseline, two 30-image batches (30+30), same §14.161 manifest.
C1 = vLLM 0.35 c4 + Prefix Cache on, BI off, one continuous fresh server across 30+30.
C2 = vLLM 0.35 c4 + Prefix Cache on, BI off, fresh server, 30+30.
D1 = vLLM 0.35 c4 + Prefix Cache on, BI on,  fresh server, 30+30.
D2 = vLLM 0.35 c4 + Prefix Cache on, BI on,  fresh server, fixed 12-sample reversed manifest.

Order is enforced: A -> C1 -> C2 -> D1 -> D2.  Each group writes batch progress,
cmd/logs, server metrics, GPU samples, group_meta.json and logs/run_progress_14165.json.
On OOM / inference failure / service error / cache error / count/order mismatch the
runner preserves progress, stops the active server and stops before subsequent groups.
"""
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

from mllm.perf_profile import GpuSampler  # noqa: E402
from vllm_14164_common import (  # noqa: E402
    VLLM_BIN, VLLM_PY, MODEL_ID, MODEL_REVISION, SERVED_MODEL_NAME,
    now_iso, parse_server_log_info, scrape_metrics, start_server,
    stop_server, write_json,
)

EXP = ROOT / "sft_data/inference_acceleration_14165_20261221"
BASELINE_CACHE = Path(
    "/root/autodl-tmp/innovation_project_baseline60/sft_data/"
    "five_dataset_baseline60_20261206/cache")

ROUNDS = [
    {"round": "A_serial", "kind": "baseline", "bi": None,
     "batches": [("batch1", "samples_batch1.json"),
                 ("batch2", "samples_batch2.json")]},
    {"round": "C1", "kind": "vllm", "bi": False,
     "batches": [("batch1", "samples_batch1.json"),
                 ("batch2", "samples_batch2.json")]},
    {"round": "C2", "kind": "vllm", "bi": False,
     "batches": [("batch1", "samples_batch1.json"),
                 ("batch2", "samples_batch2.json")]},
    {"round": "D1", "kind": "vllm", "bi": True,
     "batches": [("batch1", "samples_batch1.json"),
                 ("batch2", "samples_batch2.json")]},
    {"round": "D2", "kind": "vllm", "bi": True,
     "batches": [("batch1", "d2_manifest.json")]},
]


def _sha256(p: Path):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _load_json(path: Path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def _run_command(cmd, log_path: Path, master, progress_cb=None):
    log_path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    started = now_iso()
    t0 = time.perf_counter()

    def emit(line):
        lines.append(line)
        master.write(line)
        master.flush()
        print(line, end="", flush=True)
        if progress_cb is not None:
            try:
                progress_cb(line)
            except Exception:  # noqa: BLE001
                pass

    emit(f"# command_started_at={started}\n$ {' '.join(str(c) for c in cmd)}\n")
    proc = subprocess.Popen(
        [str(c) for c in cmd], cwd=str(ROOT), env=os.environ.copy(),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        emit(line)
    rc = proc.wait()
    wall = round(time.perf_counter() - t0, 3)
    emit(f"\n# command_finished_at={now_iso()} rc={rc} subprocess_wall_s={wall}\n")
    log_path.write_text("".join(lines), encoding="utf-8")
    return rc, wall


def _server_namespace_args():
    return dict(gpu_memory_utilization=0.78, max_model_len=65536,
                max_num_batched_tokens=8192, max_num_seqs=4,
                limit_images=16, mm_processor_cache_gb=4.0,
                seed=0, enable_prefix_caching=True)


def _vllm_batch_cmd(manifest: Path, out: Path, arm: str, server_url: str):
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
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(EXP / "expert_cache/probe_cache.json"),
        "--enable-prefix-caching",
    ]


def _baseline_batch_cmd(manifest: Path, out: Path, arm: str):
    return [
        sys.executable, str(ROOT / "scripts/run_perf_14156.py"),
        "--samples", str(manifest),
        "--out", str(out),
        "--mode", "deep",
        "--runtime", "baseline",
        "--release-mode", "per_sample",
        "--concurrency", "1",
        "--cache-dir", str(BASELINE_CACHE),
        "--probe-cache", str(EXP / "expert_cache/probe_cache.json"),
        "--arm", arm,
    ]


def _vllm_version():
    try:
        return subprocess.check_output(
            [VLLM_PY, "-c", "import importlib.metadata as m; print(m.version('vllm'))"],
            text=True, timeout=30, stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        return None


def _round_done_ok(round_dir: Path, round_conf: dict):
    gm_path = round_dir / "group_meta.json"
    if not gm_path.exists():
        return False
    try:
        gm = json.loads(gm_path.read_text(encoding="utf-8"))
        if gm.get("status") != "completed":
            return False
        for batch_name, manifest_file in round_conf["batches"]:
            out = round_dir / batch_name
            recs = _load_json(out / "records.json", []) or []
            fails = _load_json(out / "failures.json", []) or []
            exp_ids = [s["sample_id"] for s in _load_json(EXP / manifest_file)["samples"]]
            if fails or len(recs) != len(exp_ids) or [r.get("sample_id") for r in recs] != exp_ids:
                return False
        return True
    except Exception:  # noqa: BLE001
        return False


def run_round(conf: dict, progress: dict, progress_path: Path, master):
    rd = conf["round"]
    round_dir = EXP / rd
    round_dir.mkdir(parents=True, exist_ok=True)
    if _round_done_ok(round_dir, conf):
        print(f"[skip completed] {rd}", flush=True)
        progress.setdefault("rounds", {}).setdefault(rd, {})
        progress["rounds"][rd].update({"ok": True, "skipped": True,
                                       "status": "completed"})
        write_json(progress_path, progress)
        return True
    started_at = now_iso()
    t_round0 = time.perf_counter()
    sampler = GpuSampler(0.25)
    sampler.start()
    entry = {
        "round": rd, "kind": conf["kind"], "bi_enabled": conf["bi"],
        "started_at": started_at, "status": "running",
        "batches_requested": [b[0] for b in conf["batches"]],
        "batches_done": [], "current": None,
    }
    progress.setdefault("rounds", {})[rd] = entry
    progress["current_round"] = rd
    progress["updated_at"] = now_iso()
    write_json(progress_path, progress)
    proc = log_f = base_url = smeta = None
    group_metrics_start = None
    batch_metrics = {}
    batch_entries = []
    try:
        if conf["kind"] == "vllm":
            base_url, proc, smeta, log_f = start_server(
                round_dir, bi_enabled=bool(conf["bi"]), dev_mode=False,
                enable_per_request_metrics=False,
                attention_backend="FLASH_ATTN", **_server_namespace_args())
            entry["cold_start_s"] = smeta["cold_start_s"]
            entry["server_url"] = base_url
            group_metrics_start = scrape_metrics(
                base_url, round_dir / "server_metrics_group_start.txt")
            write_json(progress_path, progress)
        # baseline and vllm share the batch execution loop
        t_first_batch_start = None
        last_batch_end = None
        for bi, (batch_name, manifest_file) in enumerate(conf["batches"]):
            manifest = EXP / manifest_file
            manifest_samples = _load_json(manifest)["samples"]
            expected_ids = [s["sample_id"] for s in manifest_samples]
            out = round_dir / batch_name
            out.mkdir(parents=True, exist_ok=True)
            arm = f"14165_{rd}_{batch_name}"
            if conf["kind"] == "baseline":
                cmd = _baseline_batch_cmd(manifest, out, arm)
            else:
                cmd = _vllm_batch_cmd(manifest, out, arm, base_url)
            cmd_meta = {
                "round": rd, "batch": batch_name, "kind": conf["kind"],
                "bi_enabled": conf["bi"],
                "manifest": str(manifest.relative_to(ROOT)),
                "manifest_sha256": _sha256(manifest),
                "samples_n": len(manifest_samples),
                "cmd": cmd, "started_at": now_iso(),
                "max_new_tokens_investigation": 2048,
                "max_new_tokens_synthesis": 1024,
                "server_meta": smeta,
            }
            write_json(EXP / "logs" / f"{rd}_{batch_name}.cmd.json", cmd_meta)
            batch_started_at = now_iso()
            entry["current"] = {
                "batch": batch_name, "expected_n": len(expected_ids),
                "completed_lines": 0, "started_at": batch_started_at,
            }
            progress["current_round"] = rd
            progress["updated_at"] = now_iso()
            write_json(progress_path, progress)

            def progress_cb(line, _rd=rd, _batch=batch_name, _n=len(expected_ids)):
                s = line.strip()
                if s.startswith("[") and "]" in s:
                    inside = s[1:s.find("]")]
                    if "/" in inside:
                        try:
                            done = int(inside.split("/")[0])
                            p = progress.setdefault("rounds", {}).setdefault(_rd, {})
                            cur = p.get("current") or {}
                            if cur.get("batch") == _batch:
                                cur["completed_lines"] = max(
                                    int(cur.get("completed_lines") or 0), done)
                                cur["last_line"] = s[:240]
                                progress["updated_at"] = now_iso()
                                write_json(progress_path, progress)
                        except Exception:  # noqa: BLE001
                            pass

            if t_first_batch_start is None:
                t_first_batch_start = time.perf_counter()
            if base_url:
                batch_metrics[f"{batch_name}_start"] = scrape_metrics(
                    base_url, round_dir / f"server_metrics_{batch_name}_start.txt")
            t_b0 = time.perf_counter()
            rc, sub_wall = _run_command(
                cmd, EXP / "logs" / f"{rd}_{batch_name}.log", master,
                progress_cb=progress_cb)
            batch_actual = round(time.perf_counter() - t_b0, 3)
            batch_finished_at = now_iso()
            last_batch_end = time.perf_counter()
            if base_url:
                batch_metrics[f"{batch_name}_end"] = scrape_metrics(
                    base_url, round_dir / f"server_metrics_{batch_name}_end.txt")
            recs = _load_json(out / "records.json", []) or []
            fails = _load_json(out / "failures.json", []) or []
            run_meta = _load_json(out / "run_meta.json", {}) or {}
            got_ids = [r.get("sample_id") for r in recs]
            ok = (rc == 0 and len(recs) == len(expected_ids)
                  and len(fails) == 0 and got_ids == expected_ids)
            b_entry = {
                "batch": batch_name, "out": str(out.relative_to(ROOT)),
                "manifest": manifest_file,
                "manifest_sha256": _sha256(manifest),
                "samples_n": len(expected_ids),
                "started_at": batch_started_at,
                "finished_at": batch_finished_at,
                "returncode": rc,
                "subprocess_wall_s": sub_wall,
                "batch_wall_s": batch_actual,
                "run_wall_s": run_meta.get("wall_elapsed_s"),
                "records_n": len(recs),
                "failures_n": len(fails),
                "failures": fails[:5],
                "records_order_matches_manifest": got_ids == expected_ids,
                "ok": ok,
            }
            batch_entries.append(b_entry)
            entry["batches_done"].append(b_entry)
            entry["current"] = None
            entry["updated_at"] = now_iso()
            progress["updated_at"] = now_iso()
            write_json(progress_path, progress)
            print(f"[{'DONE' if ok else 'FAIL'}] {rd}/{batch_name}: "
                  f"records={len(recs)}/{len(expected_ids)} fails={len(fails)} "
                  f"rc={rc} wall={batch_actual}s", flush=True)
            if not ok:
                stop_reason = (f"round {rd} batch {batch_name} failed rc={rc} "
                               f"records={len(recs)}/{len(expected_ids)} "
                               f"failures={len(fails)} order_ok={got_ids == expected_ids}; "
                               f"failure_sample={fails[:1]}")
                entry.update({"status": "stopped_on_failure", "ok": False,
                              "stop_reason": stop_reason})
                progress["status"] = "stopped_on_failure"
                progress["stop_reason"] = stop_reason
                progress["stopped_at"] = now_iso()
                write_json(progress_path, progress)
                raise RuntimeError(stop_reason)
        # all batches ok: finalize group meta
        total_wall = round(time.perf_counter() - t_round0, 3)
        batch_wall_span = (round(last_batch_end - t_first_batch_start, 3)
                           if t_first_batch_start and last_batch_end else None)
        gpu_summary = sampler.stop()
        # persist raw gpu samples
        with (round_dir / "gpu_samples.jsonl").open("w", encoding="utf-8") as fh:
            for s in getattr(sampler, "samples", []):
                fh.write(json.dumps(s) + "\n")
        server_log_info = {}
        if smeta is not None:
            server_log_info = parse_server_log_info(Path(smeta.get("log_path") or ""))
        group_metrics_end = None
        if base_url:
            group_metrics_end = scrape_metrics(
                base_url, round_dir / "server_metrics_group_end.txt")
            stop_server(proc, log_f)
            proc = log_f = None
        engine_envs = []
        for p in (smeta or {}).get("process_tree") or []:
            if p.get("cmd") and any("EngineCore" in str(x) for x in p.get("cmd", [])):
                engine_envs.append({"pid": p.get("pid"),
                                    "env_selected": p.get("env_selected") or {}})
        recs_all = []
        fails_all = []
        for b in batch_entries:
            bo = ROOT / b["out"]
            recs_all += _load_json(bo / "records.json", []) or []
            fails_all += _load_json(bo / "failures.json", []) or []
        gm = {
            "schema": "inference_accel_165_group_meta/1",
            "round": rd, "kind": conf["kind"], "status": "completed",
            "bi_enabled": conf["bi"],
            "runtime": "baseline" if conf["kind"] == "baseline" else "vllm_http",
            "concurrency": 1 if conf["kind"] == "baseline" else 4,
            "started_at": started_at, "finished_at": now_iso(),
            "cold_start_s": entry.get("cold_start_s"),
            "model_load_s_per_batch": [
                ((r.get("runtime_meta") or {}).get("model_load_s"))
                for r in recs_all if (r.get("runtime_meta") or {}).get("model_load_s") is not None],
            "total_wall_s": total_wall,
            "batch_wall_s": batch_wall_span,
            "subprocess_wall_sum_s": round(sum(b["subprocess_wall_s"] for b in batch_entries), 3),
            "inter_batch_gap_s": (
                round(batch_entries[1]["started_at"] and 0.0, 3)
                if len(batch_entries) > 1 else None),
            "batches": batch_entries,
            "records_n": len(recs_all), "failures_n": len(fails_all),
            "samples_n": sum(b["samples_n"] for b in batch_entries),
            "enable_prefix_caching": True if conf["kind"] == "vllm" else False,
            "attention_backend_requested": "FLASH_ATTN" if conf["kind"] == "vllm" else None,
            "gpu_memory_utilization": 0.78 if conf["kind"] == "vllm" else None,
            "max_model_len": 65536 if conf["kind"] == "vllm" else None,
            "max_num_seqs": 4 if conf["kind"] == "vllm" else 1,
            "max_num_batched_tokens": 8192 if conf["kind"] == "vllm" else None,
            "limit_images": 16, "mm_processor_cache_gb": 4.0,
            "max_new_tokens_investigation": 2048,
            "max_new_tokens_synthesis": 1024,
            "seed": 0 if conf["kind"] == "vllm" else None,
            "server_url": base_url,
            "server_meta": smeta,
            "server_cmd": (smeta or {}).get("cmd"),
            "vllm_version": _vllm_version() if conf["kind"] == "vllm" else None,
            "vllm_env": str(Path(VLLM_PY).parent.parent) if conf["kind"] == "vllm" else None,
            "server_log_info": server_log_info,
            "engine_core_env": engine_envs,
            "server_metrics_group_start": group_metrics_start,
            "server_metrics_group_end": group_metrics_end,
            "server_metrics_batches": batch_metrics,
            "gpu_summary_full_group": gpu_summary,
        }
        # exact inter-batch gap from batch entries
        if len(batch_entries) > 1:
            from datetime import datetime as _dt
            try:
                t1 = _dt.fromisoformat(batch_entries[0]["finished_at"])
                t2 = _dt.fromisoformat(batch_entries[1]["started_at"])
                gm["inter_batch_gap_s"] = round((t2 - t1).total_seconds(), 3)
            except Exception:  # noqa: BLE001
                pass
        write_json(round_dir / "group_meta.json", gm)
        entry.update({
            "status": "completed", "ok": True,
            "finished_at": now_iso(),
            "total_wall_s": total_wall,
            "batch_wall_s": batch_wall_span,
            "cold_start_s": entry.get("cold_start_s"),
            "records_n": len(recs_all),
            "failures_n": len(fails_all),
            "out": str(round_dir.relative_to(ROOT)),
        })
        progress["rounds"][rd] = entry
        progress["updated_at"] = now_iso()
        write_json(progress_path, progress)
        print(f"[ROUND DONE] {rd}: records={len(recs_all)}/{gm['samples_n']} "
              f"total_wall={total_wall}s batch_wall={batch_wall_span}s "
              f"cold={entry.get('cold_start_s')}s", flush=True)
        return True
    except Exception as exc:  # noqa: BLE001
        try:
            sampler.stop()
        except Exception:  # noqa: BLE001
            pass
        if proc is not None:
            stop_server(proc, log_f)
        msg = f"{type(exc).__name__}: {exc}"
        entry.update({"status": "stopped_on_failure", "ok": False,
                      "error": msg, "finished_at": now_iso(),
                      "total_wall_s": round(time.perf_counter() - t_round0, 3)})
        progress["rounds"][rd] = entry
        progress["status"] = "stopped_on_failure"
        progress["stop_reason"] = progress.get("stop_reason") or msg
        progress["stopped_at"] = now_iso()
        progress["updated_at"] = now_iso()
        write_json(progress_path, progress)
        print(f"[STOP] {rd}: {msg}", flush=True)
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", default="A_serial,C1,C2,D1,D2",
                    help="comma-separated subset in canonical order")
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    if not (EXP / "expert_cache/probe_cache.json").exists():
        raise SystemExit("missing probe cache")
    wanted = [x.strip() for x in args.rounds.split(",") if x.strip()]
    selected = [r for r in ROUNDS if r["round"] in wanted]
    if [r["round"] for r in selected] != wanted:
        raise SystemExit(f"unknown or out-of-order rounds: {wanted}")
    # validate manifests before starting
    check = {}
    for conf in selected:
        for batch_name, mf in conf["batches"]:
            m = _load_json(EXP / mf)
            check[f"{conf['round']}/{batch_name}"] = {
                "manifest": mf, "samples_n": len(m.get("samples") or []),
                "sha256": _sha256(EXP / mf),
            }
    if args.check_only:
        print(json.dumps({"rounds": [r["round"] for r in selected],
                          "batches": check}, ensure_ascii=False, indent=2))
        return 0
    progress_path = EXP / "logs/run_progress_14165.json"
    progress = (_load_json(progress_path) or {
        "schema": "inference_accel_165_progress/1",
        "started_at": now_iso(), "rounds": {},
    })
    progress.setdefault("rounds", {})
    progress.setdefault("started_at", now_iso())
    progress["rounds_requested"] = [r["round"] for r in selected]
    progress["status"] = "running"
    write_json(progress_path, progress)
    master_path = EXP / "logs/master.log"
    with master_path.open("a", encoding="utf-8") as master:
        master.write(f"\n===== §14.165 run started {now_iso()} "
                     f"rounds={progress['rounds_requested']} =====\n")
        master.flush()
        for conf in selected:
            ok = run_round(conf, progress, progress_path, master)
            if not ok:
                master.write(f"\n===== STOPPED ON FAILURE {now_iso()} "
                             f"round={conf['round']} =====\n")
                master.flush()
                return 2
        progress["status"] = "completed"
        progress["finished_at"] = now_iso()
        progress["updated_at"] = now_iso()
        progress.pop("current_round", None)
        write_json(progress_path, progress)
        master.write(f"\n===== ALL DONE {now_iso()} =====\n")
        master.flush()
    print(f"all rounds completed: {[r['round'] for r in selected]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
