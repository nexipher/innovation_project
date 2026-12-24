#!/usr/bin/env python3
"""§14.198 staged background runner with live progress and batch resume.

Runs only the missing new sessions (336); reuses verified historical results via
separate provenance and never rewrites their raw records/traces.  Does not alter
runtime code, prompts, model, experts or strategy.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_regression_14198_common as C  # noqa: E402

EXP = C.EXP
SEQ = EXP / "sequence_status.json"
PROGRESS_JSONL = EXP / "progress.jsonl"
PROGRESS_TXT = EXP / "progress.txt"
RUN_LOG = EXP / "run.log"
CURRENT_MD = EXP / "CURRENT_PROGRESS.md"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"


def ts():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(msg):
    with RUN_LOG.open("a", encoding="utf-8") as fh:
        fh.write(f"[{ts()}] {msg}\n")


def jload(p, default=None):
    return C.jload(p, default)


def jwrite(p, obj):
    C.write_json(p, obj)


def gpu_sample():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used",
             "--format=csv,noheader,nounits"], text=True, timeout=3)
        parts = [x.strip() for x in out.strip().splitlines()[0].split(",")]
        return float(parts[0]), float(parts[1])
    except Exception:
        return None, None


def manifest_for_batch(batch):
    if batch == "orig44_batch1":
        return EXP / "manifests/orig60/samples_remaining44_batch1.json"
    if batch == "orig44_batch2":
        return EXP / "manifests/orig60/samples_remaining44_batch2.json"
    if batch.startswith("cross68_"):
        suffix = batch[len("cross68_"):]
        return EXP / "manifests/cross80" / f"samples_remaining68_{suffix}.json"
    if batch in ("pilot50_batch1", "pilot50_batch2", "eval30_batch1", "eval30_batch2"):
        return EXP / "manifests/cross80" / f"samples_remaining68_{batch}.json"
    raise ValueError(batch)


def cache_for_batch(batch):
    if batch.startswith("orig44"):
        return C.CACHES["orig60"]
    if "pilot50" in batch:
        return C.CACHES["pilot50"]
    if "eval30" in batch:
        return C.CACHES["eval30"]
    raise ValueError(batch)


def build_command(arm, batch, out_dir=None):
    man = manifest_for_batch(batch)
    if out_dir is None:
        out_dir = C.new_arm_dir(arm, batch)
    cache = cache_for_batch(batch)
    mode = C.ARM_META[arm]["mode"]
    arm_tag = f"{arm}_14198_{batch}"
    if mode == "fast":
        cwd = C.BASELINE_WT if arm == "A0" else C.ROOT
        cmd = [
            sys.executable, str(cwd / "scripts/run_fast_batch_c6.py"),
            "--samples", str(man), "--out", str(out_dir),
            "--probe-cache", cache["probe_cache"],
            "--cache-dir", cache["cache_dir"],
            "--arm", arm_tag,
        ]
        env = dict(os.environ)
        env["FORENSIC_ALLOW_GPU"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        return cmd, str(cwd), env
    # deep B1 only (B0 all reused)
    cmd = [
        sys.executable, str(C.ROOT / "scripts/run_vllm_14160.py"),
        "--samples", str(man), "--out", str(out_dir),
        "--mode", "deep", "--runtime", "vllm_http", "--concurrency", "4",
        "--arm", arm_tag,
        "--vllm-bin", VLLM_BIN,
        "--model-id", "Qwen/Qwen3-VL-8B-Instruct",
        "--model-revision", "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "--served-model-name", "qwen3-vl-8b",
        "--max-model-len", "65536", "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", "4", "--max-num-batched-tokens", "8192",
        "--limit-images", "16", "--mm-processor-cache-gb", "4.0",
        "--enable-prefix-caching", "--batch-invariant",
        "--attention-backend", "FLASH_ATTN", "--seed", "0",
        "--cache-dir", cache["cache_dir"],
        "--probe-cache", cache["probe_cache"],
        "--log-submit-events",
    ]
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    return cmd, str(C.ROOT), env


def load_completed_batch_stats(out_dir, manifest_ids):
    recs = C.load_records_from_dir(out_dir)
    failures = jload(out_dir / "failures.json", []) or []
    if not isinstance(failures, list):
        failures = []
    complete = (len(recs) == len(manifest_ids) and set(recs) == set(manifest_ids)
                and len(failures) == 0)
    return complete, aggregate_records(recs), failures


def aggregate_records(recs):
    s = {
        "n": len(recs), "model_calls": 0, "expert_calls": 0,
        "format_retries": 0, "truncations": 0, "validation_failures": 0,
        "input_tokens": 0, "generated_tokens": 0,
    }
    for r in recs.values():
        s["model_calls"] += int(r.get("model_call_attempts") or len(r.get("model_calls") or []))
        s["expert_calls"] += int(r.get("expert_calls") or len(r.get("executed_order") or []))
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
    return s


def tail_stats(path):
    out = {"n": 0, "model_calls": 0, "expert_calls": 0, "format_retries": 0,
           "truncations": 0, "validation_failures": 0}
    if not path.exists():
        return out
    last = None
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                last = r
                out["n"] += 1
                out["model_calls"] += int(r.get("model_call_attempts") or len(r.get("model_calls") or []))
                out["expert_calls"] += int(r.get("expert_calls") or len(r.get("executed_order") or []))
                out["format_retries"] += int(r.get("format_retries") or 0)
                out["truncations"] += int(r.get("truncated_calls") or 0)
                vv = r.get("verdict_validation") or {}
                bad = bool(r.get("verdict_validation_failed")
                           or (isinstance(vv, dict) and vv.get("status") == "failed")
                           or str(r.get("verdict_status") or "").startswith("failed")
                           or r.get("evidence_check_status") == "failed")
                out["validation_failures"] += int(bad)
    except Exception:
        pass
    out["last_sample_id"] = last.get("sample_id") if isinstance(last, dict) else None
    return out


def tail_log_progress(log_path):
    if not log_path.exists():
        return None, None, False
    try:
        data = log_path.read_text(encoding="utf-8", errors="ignore")[-8192:]
    except Exception:
        return None, None, False
    oom = bool(re.search(r"CUDA out of memory|OutOfMemoryError|\bOOM\b", data, re.I))
    matches = re.findall(r"\[(\d+)/(\d+)\]\s+(\S+)", data)
    if matches:
        _, _, sid = matches[-1]
        return sid, matches[-1], oom
    return None, None, oom


def render_progress(state):
    prog = {
        "schema": "full_regression_14198_progress/1",
        "timestamp": ts(),
        "stage": state.get("stage"),
        "stage_name": state.get("stage_name"),
        "arm": state.get("arm"),
        "batch": state.get("batch"),
        "status": state.get("status"),
        "done": state.get("stage_new_done", 0),
        "total": state.get("stage_new_total", 0),
        "batch_done": state.get("batch_done", 0),
        "batch_total": state.get("batch_total", 0),
        "reused_total": 224,
        "new_total": 336,
        "overall_new_done": state.get("base_new_done", 0) + state.get("stage_new_done", 0),
        "stage_reused": state.get("stage_reused", 0),
        "current_sample_id": state.get("current_sample_id"),
        "started_at": state.get("stage_started_at") or state.get("batch_started_at"),
        "batch_started_at": state.get("batch_started_at"),
        "elapsed_s": round(state.get("elapsed_s", 0.0), 1),
        "throughput_samples_per_min": state.get("throughput"),
        "eta_s": state.get("eta_s"),
        "model_calls": state.get("stats", {}).get("model_calls", 0),
        "expert_calls": state.get("stats", {}).get("expert_calls", 0),
        "format_retries": state.get("stats", {}).get("format_retries", 0),
        "truncations": state.get("stats", {}).get("truncations", 0),
        "validation_failures": state.get("stats", {}).get("validation_failures", 0),
        "gpu_util_pct": state.get("gpu_util"),
        "peak_vram_mb": state.get("peak_vram_mb"),
        "exception": state.get("exception"),
    }
    with PROGRESS_JSONL.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(prog, ensure_ascii=False) + "\n")
    PROGRESS_TXT.write_text(
        f"[{prog['timestamp']}] stage={prog['stage']} {prog['stage_name']} "
        f"arm={prog['arm']} batch={prog['batch']} status={prog['status']} "
        f"new_done={prog['done']}/{prog['total']} batch={prog['batch_done']}/{prog['batch_total']} "
        f"reused_total={prog['reused_total']} new_total={prog['new_total']} "
        f"cur={prog['current_sample_id']} elapsed={prog['elapsed_s']}s "
        f"rate={prog['throughput_samples_per_min']}/min eta={prog['eta_s']}s "
        f"model_calls={prog['model_calls']} expert_calls={prog['expert_calls']} "
        f"retries={prog['format_retries']} trunc={prog['truncations']} "
        f"val_fail={prog['validation_failures']} gpu={prog['gpu_util_pct']}% "
        f"peak_vram={prog['peak_vram_mb']}MB exc={prog['exception']}\n",
        encoding="utf-8")
    return prog


def write_current_md(prog, seq):
    lines = [
        "# §14.198 当前进度",
        "",
        f"- 更新时间：{prog['timestamp']}",
        f"- 分支：`codex/trufor-evidence-adoption`；正式基线 `baseline-14.196`=`e2ee3d4f`（main 未变）",
        f"- 当前阶段：Stage {prog['stage']} `{prog['stage_name']}`；状态：`{prog['status']}`",
        f"- 当前组/批次：`{prog['arm']}` / `{prog['batch']}`；当前样本：`{prog['current_sample_id']}`",
        f"- 新运行进度：{prog['done']}/{prog['total']}（当前批 {prog['batch_done']}/{prog['batch_total']}）；复用 224；新运行总数 336",
        f"- 本阶段复用：{prog.get('stage_reused', 0)}；已完成新会话（全局）：{prog.get('overall_new_done', 0)}/336",
        f"- 耗时：{prog['elapsed_s']}s；吞吐：{prog['throughput_samples_per_min']} 样本/分钟；ETA：{prog['eta_s']}s",
        f"- 新运行累计：model_calls={prog['model_calls']} expert_calls={prog['expert_calls']} "
        f"format_retries={prog['format_retries']} truncations={prog['truncations']} validation_failures={prog['validation_failures']}",
        f"- GPU 利用率：{prog['gpu_util_pct']}%；峰值显存：{prog['peak_vram_mb']} MB",
        f"- 当前异常：{prog['exception']}",
        "",
    ]
    if seq and seq.get("stages"):
        lines.append("| Stage | 名称 | 状态 | 新运行 | 复用 |")
        lines.append("|---|---|---|---|---|")
        for s in seq["stages"]:
            lines.append(f"| {s['stage']} | {s['name']} | {s.get('status')} | {s.get('new', 0)} | {s.get('reused', 0)} |")
        lines.append("")
    lines.append("详细事件见 `run.log`，时间序列见 `progress.jsonl`，状态机见 `sequence_status.json`。")
    CURRENT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


class Monitor(threading.Thread):
    def __init__(self, state, stop_evt, log_path, batch_out, batch_started_mono):
        super().__init__(daemon=True)
        self.state = state
        self.stop_evt = stop_evt
        self.log_path = log_path
        self.batch_out = batch_out
        self.batch_started_mono = batch_started_mono
        self.peak_vram = 0.0
        self.last_emit = 0.0

    def run(self):
        while not self.stop_evt.is_set():
            now = time.time()
            util, mem = gpu_sample()
            if mem is not None:
                self.peak_vram = max(self.peak_vram, mem)
                self.state["peak_vram_mb"] = round(self.peak_vram, 1)
            if util is not None:
                self.state["gpu_util"] = util
            t = tail_stats(self.batch_out / "records.jsonl")
            sid, match, oom = tail_log_progress(self.batch_out / "runner.log")
            if sid:
                self.state["current_sample_id"] = sid
            elif t.get("last_sample_id"):
                self.state["current_sample_id"] = t["last_sample_id"]
            if oom:
                self.state["exception"] = "OOM marker in runner log"
            state = self.state
            state["batch_done"] = t["n"]
            state["stage_new_done"] = state.get("base_stage_done", 0) + t["n"]
            # combine stats: previous batches + current batch records.jsonl
            prev = state.get("prev_stats", {})
            st = state.setdefault("stats", {})
            for k in ("model_calls", "expert_calls", "format_retries",
                      "truncations", "validation_failures"):
                st[k] = int(prev.get(k, 0)) + int(t.get(k, 0))
            elapsed = time.time() - state.get("stage_started_mono", now)
            state["elapsed_s"] = elapsed
            done = state["stage_new_done"]
            total = state["stage_new_total"]
            if done > 0 and elapsed > 0:
                rate_s = elapsed / done
                state["throughput"] = round(60.0 / rate_s, 3)
                state["eta_s"] = round(max(0, total - done) * rate_s, 1)
            else:
                state["throughput"] = None
                state["eta_s"] = None
            seq = jload(SEQ, {})
            prog = render_progress(state)
            if now - self.last_emit >= 30:
                write_current_md(prog, seq)
                self.last_emit = now
            time.sleep(5)


def update_batch_sequence(seq, arm, batch, status, extra=None):
    for s in seq.get("stages", []):
        for b in s.get("batches", []):
            if b.get("arm") == arm and b.get("batch") == batch:
                b["status"] = status
                if extra:
                    b.update(extra)
                return


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, required=True, choices=[1, 2, 3, 4])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    seq = jload(SEQ, {})
    stage_entry = next((s for s in seq.get("stages", []) if s["stage"] == args.stage), None)
    if stage_entry is None:
        raise SystemExit(f"stage {args.stage} not found in {SEQ}")
    batches = stage_entry.get("batches", [])
    if not batches:
        raise SystemExit(f"stage {args.stage} has no new batches (should be fully reused)")

    # base counts from completed stages
    base_new_done = 0
    for s in seq.get("stages", []):
        if s["stage"] == 0:
            continue
        if s.get("status") == "completed":
            base_new_done += int(s.get("new", 0))
    stage_new_total = int(stage_entry.get("new", 0))
    stage_reused = int(stage_entry.get("reused", 0))
    prev_completed_new = {}
    if args.dry_run:
        for b in batches:
            cmd, cwd, env = build_command(b["arm"], b["batch"], EXP / b["dir"])
            print(f"[{b['arm']} {b['batch']}] cwd={cwd} FORENSIC_ALLOW_GPU={env.get('FORENSIC_ALLOW_GPU')}")
            print(" ".join(cmd))
        return 0

    stage_started = ts()
    stage_started_mono = time.time()
    state = {
        "stage": args.stage, "stage_name": stage_entry["name"],
        "arm": None, "batch": None, "status": "running",
        "stage_new_total": stage_new_total, "stage_new_done": 0,
        "base_new_done": base_new_done, "base_stage_done": 0,
        "stage_reused": stage_reused, "batch_done": 0, "batch_total": 0,
        "stage_started_at": stage_started, "stage_started_mono": stage_started_mono,
        "batch_started_at": None, "elapsed_s": 0.0,
        "throughput": None, "eta_s": None,
        "stats": {"model_calls": 0, "expert_calls": 0, "format_retries": 0,
                  "truncations": 0, "validation_failures": 0},
        "prev_stats": {}, "current_sample_id": None,
        "gpu_util": None, "peak_vram_mb": None, "exception": None,
    }
    seq["current_stage"] = args.stage
    seq["current_stage_name"] = stage_entry["name"]
    seq["status"] = "running"
    seq["updated_at"] = stage_started
    stage_entry["status"] = "running"
    stage_entry["started_at"] = stage_started
    jwrite(SEQ, seq)
    log(f"Stage {args.stage} start: {stage_entry['name']} new={stage_new_total} reused={stage_reused}")
    render_progress(state)

    stage_done_batches = []
    try:
        for bi, b in enumerate(batches):
            arm, batch = b["arm"], b["batch"]
            man = manifest_for_batch(batch)
            payload = jload(man, {})
            rows = payload.get("samples", []) if isinstance(payload, dict) else payload
            manifest_ids = {str(x["sample_id"]) for x in rows}
            out_dir = EXP / b["dir"]
            assert Path(b["dir"]) == out_dir.relative_to(EXP)
            b_expected = int(b.get("n", len(manifest_ids)))
            assert len(manifest_ids) == b_expected, (batch, len(manifest_ids), b_expected)
            # resume skip / preserve partial
            if out_dir.exists():
                rec_file = out_dir / "records.json"
                if rec_file.exists():
                    complete, stats, failures = load_completed_batch_stats(out_dir, manifest_ids)
                    if complete:
                        log(f"Stage {args.stage} batch {arm}/{batch} already complete; skipping new inference")
                        b_stat = {**stats, "status": "completed", "resumed": True}
                        update_batch_sequence(seq, arm, batch, "completed", {
                            "records": len(manifest_ids), "resumed": True})
                        prev_completed_new[(arm, batch)] = stats
                        stage_done_batches.append((arm, batch, stats))
                        # add into previous stats & base stage done for next batches
                        for k in state["stats"]:
                            state["prev_stats"][k] = state["prev_stats"].get(k, 0) + stats.get(k, 0)
                        state["base_stage_done"] += len(manifest_ids)
                        seq["updated_at"] = ts()
                        jwrite(SEQ, seq)
                        continue
                # partial/incomplete existing output: preserve and rerun
                if any(out_dir.iterdir()):
                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    backup = out_dir.with_name(out_dir.name + f"_partial_{stamp}")
                    shutil.move(str(out_dir), str(backup))
                    log(f"Preserved incomplete output {out_dir} -> {backup}; rerunning batch")
            out_dir.mkdir(parents=True, exist_ok=True)
            cmd, cwd, env = build_command(arm, batch, out_dir)
            state.update({
                "arm": arm, "batch": batch, "status": "running",
                "batch_done": 0, "batch_total": len(manifest_ids),
                "batch_started_at": ts(), "current_sample_id": None,
                "peak_vram_mb": None, "gpu_util": None, "exception": None,
            })
            b["started_at"] = state["batch_started_at"]
            update_batch_sequence(seq, arm, batch, "running", {
                "started_at": state["batch_started_at"], "records": 0, "n": len(manifest_ids)})
            seq["updated_at"] = ts()
            jwrite(SEQ, seq)
            jwrite(out_dir / "batch_status.json", {
                "schema": "full_regression_14198_batch_status/1",
                "stage": args.stage, "arm": arm, "batch": batch,
                "out_dir": str(out_dir), "n": len(manifest_ids),
                "records": 0, "failures": 0, "status": "running",
                "started_at": state["batch_started_at"], "finished_at": None,
            })
            log(f"Batch start: arm={arm} batch={batch} n={len(manifest_ids)} out={out_dir}")
            log("CMD: " + " ".join(cmd))
            log_path = out_dir / "runner.log"
            stop_evt = threading.Event()
            mon = Monitor(state, stop_evt, log_path, out_dir, time.time())
            t0 = time.time()
            with log_path.open("a", encoding="utf-8") as lf:
                proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=lf,
                                        stderr=subprocess.STDOUT, text=True)
                mon.start()
                try:
                    proc.wait()
                except KeyboardInterrupt:
                    proc.terminate()
                    raise
            stop_evt.set()
            mon.join(timeout=10)
            wall = round(time.time() - t0, 3)
            rc = proc.returncode
            complete, stats, failures = load_completed_batch_stats(out_dir, manifest_ids)
            if rc != 0 or not complete:
                err = (f"batch failed rc={rc} complete={complete} "
                       f"records={stats.get('n')}/{len(manifest_ids)} failures={len(failures)}")
                state["status"] = "failed"
                state["exception"] = err
                render_progress(state)
                update_batch_sequence(seq, arm, batch, "failed", {
                    "wall_s": wall, "rc": rc, "error": err,
                    "records": stats.get("n")})
                jwrite(out_dir / "batch_status.json", {
                    "schema": "full_regression_14198_batch_status/1",
                    "stage": args.stage, "arm": arm, "batch": batch,
                    "out_dir": str(out_dir), "n": len(manifest_ids),
                    "records": stats.get("n"), "failures": len(failures),
                    "wall_s": wall, "rc": rc, "status": "failed",
                    "error": err, "finished_at": ts(),
                })
                seq["status"] = "failed"
                seq["updated_at"] = ts()
                jwrite(SEQ, seq)
                log(f"ERROR {err}; stopping stage per stop conditions")
                return 2
            # batch success
            stats_extra = {**stats, "wall_s": wall, "rc": rc}
            batch_status = {
                "schema": "full_regression_14198_batch_status/1",
                "stage": args.stage, "arm": arm, "batch": batch, "status": "completed",
                "out_dir": str(out_dir), "n": len(manifest_ids),
                "records": stats.get("n"), "failures": len(failures),
                "wall_s": wall, "rc": rc,
                "started_at": state["batch_started_at"], "finished_at": ts(),
                "stats": stats, "sample_ids": sorted(manifest_ids),
            }
            jwrite(out_dir / "batch_status.json", batch_status)
            update_batch_sequence(seq, arm, batch, "completed", {
                "finished_at": ts(), "wall_s": wall, "records": stats.get("n"),
                "failures": len(failures), "stats": stats})
            for k in state["stats"]:
                state["prev_stats"][k] = state["prev_stats"].get(k, 0) + stats.get(k, 0)
            state["base_stage_done"] += len(manifest_ids)
            state["stage_new_done"] = state["base_stage_done"]
            state["status"] = "running"
            seq["updated_at"] = ts()
            jwrite(SEQ, seq)
            log(f"Batch complete: arm={arm} batch={batch} records={stats.get('n')}/{len(manifest_ids)} "
                f"failures={len(failures)} wall={wall}s stats={json.dumps(stats, ensure_ascii=False)}")
            render_progress(state)
            stage_done_batches.append((arm, batch, stats))
        # stage complete
        stage_wall = round(time.time() - stage_started_mono, 1)
        stage_entry["status"] = "completed"
        stage_entry["finished_at"] = ts()
        stage_entry["wall_s"] = stage_wall
        stage_entry["new_done"] = state["base_stage_done"]
        stage_entry["batches_done"] = len(stage_done_batches)
        seq["status"] = "stage_completed"
        seq["updated_at"] = ts()
        jwrite(SEQ, seq)
        state["status"] = "stage_completed"
        state["batch"] = None
        state["arm"] = None
        state["current_sample_id"] = None
        state["eta_s"] = 0
        state["stage_new_done"] = state["base_stage_done"]
        state["elapsed_s"] = stage_wall
        prog = render_progress(state)
        write_current_md(prog, seq)
        log(f"Stage {args.stage} complete: {stage_entry['name']} new_done={state['base_stage_done']} "
            f"batches={len(stage_done_batches)} wall={stage_wall}s")
        print(json.dumps({
            "ok": True, "stage": args.stage, "name": stage_entry["name"],
            "new_done": state["base_stage_done"], "stage_wall_s": stage_wall,
            "batches": [{"arm": a, "batch": b, "n": s.get("n"), "wall_s": None}
                        for a, b, s in stage_done_batches],
            "stats": state["stats"],
        }, ensure_ascii=False, indent=1))
        return 0
    except Exception as e:
        state["status"] = "failed"
        state["exception"] = f"{type(e).__name__}: {e}"
        log(f"EXCEPTION stage {args.stage}: {state['exception']}")
        render_progress(state)
        seq["status"] = "failed"
        seq["updated_at"] = ts()
        jwrite(SEQ, seq)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
