#!/usr/bin/env python3
"""§14.200.4–7 vLLM continuous-batching runner for deep mode (G/D/E).

Evaluation-layer copy adapted from run_vllm_14160.py. It keeps the frozen
controller/evidence/verdict/synthesis logic unchanged; optional --tools and
--fixed-calls enable the fixed D/E baselines via the existing FixedDualMLLM
wrapper and record forced calls separately from real model calls. Supports
--server-url for a persistent vLLM server shared across batches.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mllm.perf_profile import GpuSampler, PerfCollector, perf_env_info  # noqa: E402
from scripts.run_perf_14156 import (  # noqa: E402
    BASELINE_CACHE, _record_from_run, _sample_path, _setup_env, _write_json,
)

DEFAULT_VLLM_BIN = "/root/autodl-tmp/vllm_env_14160/bin/vllm"
DEFAULT_MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
DEFAULT_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"


def _now_iso():
    return datetime.now().isoformat(timespec="seconds")


def _free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _http_get(url: str, timeout: float = 5.0) -> str:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def scrape_vllm_metrics(base_url: str, out_path: Path):
    url = base_url.rstrip("/") + "/metrics"
    try:
        text = _http_get(url, timeout=10.0)
    except Exception as exc:  # noqa: BLE001
        out_path.write_text(f"# metrics unavailable: {exc}\n", encoding="utf-8")
        return {"available": False, "error": str(exc)}
    out_path.write_text(text, encoding="utf-8")
    wanted = (
        "prefix_cache_queries", "prefix_cache_hits", "mm_cache", "kv_cache_usage",
        "num_requests_running", "num_requests_waiting", "request_success",
        "num_preemptions", "prompt_tokens_total", "generation_tokens_total",
        "time_to_first_token", "time_per_output_token", "e2e_request_latency",
        "request_queue_time", "request_prefill_time", "request_decode_time",
    )
    agg = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{[^}]*\})?\s+([-+0-9.eE]+)', line)
        if not m:
            continue
        name = m.group(1)
        if not any(k in name for k in wanted):
            continue
        if name.endswith("_created") or name.endswith("_bucket"):
            continue
        try:
            val = float(m.group(3))
        except ValueError:
            continue
        agg[name] = agg.get(name, 0.0) + val
    return {"available": True, "metrics": agg}



class MetricsSampler:
    """Background /metrics sampler for vLLM concurrency/KV/prefix counters."""

    def __init__(self, base_url: str, interval_s: float = 0.5):
        self.base_url = base_url.rstrip("/")
        self.interval_s = interval_s
        self.samples = []
        self._stop = threading.Event()
        self._thread = None

    def _sample(self):
        try:
            text = _http_get(self.base_url + "/metrics", timeout=2.0)
        except Exception:  # noqa: BLE001
            return
        wanted = ("kv_cache_usage_perc", "num_requests_running",
                  "num_requests_waiting", "prefix_cache_queries",
                  "prefix_cache_hits", "mm_cache", "num_preemptions", "kv_cache_usage_perc")
        vals = {}
        for line in text.splitlines():
            if not line or line.startswith("#"):
                continue
            m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{[^}]*\})?\s+([-+0-9.eE]+)', line)
            if not m:
                continue
            name = m.group(1)
            if not any(k in name for k in wanted):
                continue
            if name.endswith("_created"):
                continue
            try:
                vals[name] = vals.get(name, 0.0) + float(m.group(3))
            except ValueError:
                pass
        if vals:
            vals["t"] = time.time()
            self.samples.append(vals)

    def _run(self):
        while not self._stop.wait(self.interval_s):
            self._sample()

    def start(self):
        self._thread = threading.Thread(target=self._run, name="vllm-metrics-sampler", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=3)
        return self.summary()

    def summary(self):
        if not self.samples:
            return {"n": 0}
        keys = set()
        for s in self.samples:
            keys.update(k for k in s if k != "t")
        out = {"n": len(self.samples)}
        for k in sorted(keys):
            xs = [s.get(k) for s in self.samples if s.get(k) is not None]
            if not xs:
                continue
            out[k] = {
                "min": min(xs), "max": max(xs),
                "mean": round(sum(xs) / len(xs), 4), "last": xs[-1],
            }
        return out

def parse_server_log_info(log_path: Path | None):
    """Extract KV-cache capacity / backend lines from the vLLM startup log."""
    if log_path is None or not log_path.exists():
        return {}
    text = log_path.read_text(encoding="utf-8", errors="replace")
    out = {}
    m = re.search(r"Available KV cache memory:\s*([0-9.]+)\s*GiB", text)
    if m:
        out["kv_cache_memory_gib"] = float(m.group(1))
    m = re.search(r"GPU KV cache size:\s*([0-9,]+)\s*tokens", text)
    if m:
        out["kv_cache_tokens"] = int(m.group(1).replace(",", ""))
    m = re.search(r"Maximum concurrency for\s*([0-9,]+)\s*tokens per request:\s*([0-9.]+)x", text)
    if m:
        out["max_concurrency_reported_tokens"] = int(m.group(1).replace(",", ""))
        out["max_concurrency_reported_x"] = float(m.group(2))
    m = re.search(r"Using ([A-Z_]+) attention backend", text)
    if m:
        out["attention_backend"] = m.group(1)
    m = re.search(r"Resolved architecture:\s*(\S+)", text)
    if m:
        out["resolved_architecture"] = m.group(1)
    m = re.search(r"Model loading took ([0-9.]+) GiB memory and ([0-9.]+) seconds", text)
    if m:
        out["model_loading_gib"] = float(m.group(1))
        out["model_loading_s"] = float(m.group(2))
    return out


def wait_for_server(base_url: str, timeout_s: float, proc=None, log_path: Path | None = None):
    deadline = time.time() + timeout_s
    last_err = None
    while time.time() < deadline:
        if proc is not None and proc.poll() is not None:
            tail = ""
            if log_path and log_path.exists():
                tail = "\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-30:])
            raise RuntimeError(f"vLLM server exited early rc={proc.returncode}\n{tail}")
        try:
            _http_get(base_url.rstrip("/") + "/health", timeout=3.0)
            return
        except Exception as exc:  # noqa: BLE001
            last_err = exc
        time.sleep(1.0)
    raise TimeoutError(f"vLLM server not ready in {timeout_s}s: {last_err}")


def resolve_local_model_path(model_id: str, revision: str) -> str:
    """Use the already-downloaded HF snapshot path when available.

    Serving a local directory avoids any repo-id metadata lookup in the
    transformers 4.57 environment bundled inside the vLLM venv (which can try
    huggingface.co even with local_files_only=True).
    """
    direct = Path(model_id)
    if direct.exists():
        return str(direct.resolve())
    cache = (Path.home() / ".cache/huggingface/hub" /
             ("models--" + model_id.replace("/", "--")))
    if revision:
        cand = cache / "snapshots" / revision
        if cand.exists():
            return str(cand.resolve())
    snaps = sorted((cache / "snapshots").glob("*")) if (cache / "snapshots").exists() else []
    if snaps:
        return str(snaps[0].resolve())
    return model_id


def _vllm_version(vllm_bin: str):
    py = str(Path(vllm_bin).resolve().parent / "python")
    if not Path(py).exists():
        py = sys.executable
    try:
        out = subprocess.check_output(
            [py, "-c", "import importlib.metadata as m; print(m.version('vllm'))"],
            text=True, timeout=30, stderr=subprocess.DEVNULL)
        return out.strip()
    except Exception:  # noqa: BLE001
        return None


def start_vllm_server(args, out: Path):
    port = args.port or _free_port()
    args.port = port
    base_url = f"http://127.0.0.1:{port}"
    log_path = out / "vllm_server.log"
    model_path = resolve_local_model_path(args.model_id, args.model_revision)
    args.resolved_model_path = model_path
    cmd = [
        str(args.vllm_bin), "serve", model_path,
        "--served-model-name", args.served_model_name,
        "--host", "127.0.0.1", "--port", str(port),
        "--dtype", "bfloat16",
        "--max-model-len", str(args.max_model_len),
        "--gpu-memory-utilization", str(args.gpu_memory_utilization),
        "--max-num-seqs", str(args.max_num_seqs or args.concurrency),
        "--max-num-batched-tokens", str(args.max_num_batched_tokens),
        "--limit-mm-per-prompt", json.dumps({"image": int(args.limit_images)}),
        "--mm-processor-cache-gb", str(args.mm_processor_cache_gb),
        "--enable-prompt-tokens-details",
        "--generation-config", "vllm",
        "--seed", str(int(getattr(args, "seed", 0) or 0)),
        "--enable-prefix-caching" if args.enable_prefix_caching else "--no-enable-prefix-caching",
        "--disable-log-requests",
    ]
    if args.enforce_eager:
        cmd.append("--enforce-eager")
    if args.kv_cache_dtype and args.kv_cache_dtype != "auto":
        cmd += ["--kv-cache-dtype", args.kv_cache_dtype]
    if getattr(args, "attention_backend", None):
        cmd += ["--attention-backend", str(args.attention_backend)]
    if args.server_extra_args:
        cmd += list(args.server_extra_args)
    env = os.environ.copy()
    env.setdefault("HF_HUB_OFFLINE", "1")
    env.setdefault("TRANSFORMERS_OFFLINE", "1")
    env.setdefault("VLLM_NO_USAGE_STATS", "1")
    env.setdefault("PYTHONUNBUFFERED", "1")
    env["CUDA_VISIBLE_DEVICES"] = str(args.cuda_visible_devices)
    if getattr(args, "batch_invariant", None) is not None:
        env["VLLM_BATCH_INVARIANT"] = "1" if args.batch_invariant else "0"
        env.pop("VLLM_USE_AOT_COMPILE", None)
    log_f = log_path.open("w", encoding="utf-8")
    log_f.write(f"# VLLM_BATCH_INVARIANT={env.get('VLLM_BATCH_INVARIANT', '<inherited>')}\n")
    log_f.flush()
    proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env,
                            stdout=log_f, stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid)
    try:
        wait_for_server(base_url, args.startup_timeout_s, proc, log_path)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass
        raise
    return base_url, proc, log_path, cmd


def stop_server(proc, log_f=None):
    if proc is None:
        return
    if proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=30)
        except Exception:  # noqa: BLE001
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                pass


def plan_resume(samples, existing_records, tools_tuple, fixed_calls, has_fixed_flags=False):
    """Return (records, pending_indices, skipped_ids); validate config on fixed/tools subsets."""
    records = [None] * len(samples)
    pending_indices = []
    skipped_ids = []
    for index, sample in enumerate(samples):
        sid = sample["sample_id"]
        prior = existing_records.get(sid)
        if prior is not None:
            expected_cfg = prior.get("group_config")
            if has_fixed_flags or tools_tuple != ("probe", "trufor", "pim"):
                if (not expected_cfg or expected_cfg.get("tools") != list(tools_tuple)
                        or expected_cfg.get("fixed_calls") != list(fixed_calls)):
                    raise SystemExit(f"resume config mismatch for existing sample {sid}")
            records[index] = prior
            skipped_ids.append(sid)
        else:
            pending_indices.append(index)
    return records, pending_indices, skipped_ids


def load_existing_records(out: Path):
    existing = {}
    try:
        if (out / "records.json").exists():
            for r in json.loads((out / "records.json").read_text(encoding="utf-8")):
                if isinstance(r, dict) and r.get("sample_id"):
                    existing[r["sample_id"]] = r
        if (out / "records.jsonl").exists():
            for line in (out / "records.jsonl").read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if isinstance(r, dict) and r.get("sample_id") and r["sample_id"] not in existing:
                    existing[r["sample_id"]] = r
    except Exception as exc:  # noqa: BLE001
        print(f"[resume] ignore unreadable existing records: {exc}", flush=True)
    return existing


def run_sessions(args, samples, out: Path, collector: PerfCollector, server_url: str):
    from main import build_pipeline
    from experts.capabilities import load_registry
    from mllm.inference_runtime import wrap_raw_experts
    from mllm.vllm_client import VLLMHttpQwen3VLClient
    from state_machine.controller import ForensicStateMachine
    from transformers import Qwen3VLProcessor
    from utils.logger import SessionLogger

    from mllm.fixed_dual import FixedDualMLLM
    import hashlib
    tools_tuple = tuple(x.strip() for x in str(getattr(args, "tools", "probe,trufor,pim")).split(",") if x.strip())
    fixed_calls = tuple(x.strip() for x in str(getattr(args, "fixed_calls", "") or "").split(",") if x.strip())
    if fixed_calls and not set(fixed_calls) <= set(tools_tuple):
        raise SystemExit(f"fixed_calls {fixed_calls} not subset of tools {tools_tuple}")
    last_check_flag = bool(getattr(args, "last_check", True))
    candidate_excl_flag = bool(getattr(args, "candidate_exclusion", True))
    t_build = time.perf_counter()
    seed_fsm = build_pipeline(
        "qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=tools_tuple,
        request_mode="deep", first_look=False, fast_first_look=False,
        fast_real_guard=False, last_check=last_check_flag,
        candidate_exclusion=candidate_excl_flag)
    build_pipeline_s = round(time.perf_counter() - t_build, 3)
    raw_experts = seed_fsm._experts
    system_prompt = seed_fsm._mllm._system_prompt
    from mllm.message_builder import INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    from mllm.initial_context import initial_user_task, build_initial_user_message
    system_prompt_sha16 = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()[:16]
    synthesis_sha16 = hashlib.sha256(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT.encode("utf-8")).hexdigest()[:16]
    initial_msg_text = build_initial_user_message("deep")["value"]
    group_config = {
        "request_mode": "deep", "tools": list(tools_tuple),
        "fixed_calls": list(fixed_calls),
        "fixed_wrapper": "FixedDualMLLM" if fixed_calls else None,
        "last_check": last_check_flag,
        "candidate_exclusion": candidate_excl_flag,
        "system_prompt_sha16": system_prompt_sha16,
        "system_prompt_chars": len(system_prompt),
        "synthesis_prompt_sha16": synthesis_sha16,
        "initial_task_sha16": hashlib.sha256(initial_user_task("deep").encode("utf-8")).hexdigest()[:16],
        "initial_message_sha16": hashlib.sha256(initial_msg_text.encode("utf-8")).hexdigest()[:16],
    }
    if getattr(args, "real_experts", False):
        probe_cache = {}
    else:
        probe_cache = json.loads(args.probe_cache.resolve().read_text(encoding="utf-8"))
        missing = [s["sample_id"] for s in samples if s["sample_id"] not in probe_cache]
        if missing:
            raise SystemExit(f"probe cache missing: {missing[:3]}")
    locks = {name: threading.RLock() for name in raw_experts}
    t_proc0 = time.perf_counter()
    processor = Qwen3VLProcessor.from_pretrained(
        args.model_id, revision=args.model_revision, local_files_only=True)
    processor_load_s = round(time.perf_counter() - t_proc0, 3)
    processor_lock = threading.Lock()
    failures = []
    records = [None] * len(samples)
    existing_records = load_existing_records(out) if getattr(args, "resume", True) else {}
    records, pending_indices, skipped_ids = plan_resume(
        samples, existing_records, tools_tuple, fixed_calls,
        has_fixed_flags=bool(fixed_calls))
    if skipped_ids:
        print(f"[resume] reusing {len(skipped_ids)} completed records; pending={len(pending_indices)}", flush=True)
    (out / "records.jsonl").write_text("", encoding="utf-8")
    if records:
        with (out / "records.jsonl").open("w", encoding="utf-8") as fh:
            for r in records:
                if r is not None:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    def run_one(index: int, sample: dict):
        sid = sample["sample_id"]
        try:
            logger = SessionLogger(sft_dir=str(out / "traces"))
            session_timings = []
            experts = wrap_raw_experts(
                raw_experts, locks, sid, session_timings,
                probe_cache=probe_cache, locks_map=locks)
            client = VLLMHttpQwen3VLClient(
                server_url=server_url,
                model_name=args.served_model_name,
                system_prompt=system_prompt,
                max_new_tokens=2048,
                max_retries=2,
                temperature=0.0,
                do_sample=False,
                timeout_s=args.request_timeout_s,
                processor=processor,
                processor_lock=processor_lock,
                perf_collector=collector,
                perf_session_id=sid,
                request_extra={"top_k": -1} if getattr(args, "vllm_top_k_minus1", False) else None,
                log_submit_events=bool(getattr(args, "log_submit_events", False)),
                request_mode="deep")
            fixed_wrapper = None
            session_client = client
            if fixed_calls:
                fixed_wrapper = FixedDualMLLM(client, calls=fixed_calls)
                session_client = fixed_wrapper
            fsm = ForensicStateMachine(
                session_client, experts, logger, request_mode="deep",
                capability_registry=load_registry(),
                fast_real_guard=False, last_check=last_check_flag,
                candidate_exclusion=candidate_excl_flag)
            collector.log({"schema": "perf_session_14156/1", "event": "session_start",
                           "session_id": sid, "t": time.perf_counter(),
                           "mode": args.mode, "runtime": args.runtime,
                           "concurrency": int(args.concurrency)})
            t0 = time.perf_counter()
            try:
                result = fsm.run(str(_sample_path(sample)), ground_truth=sample["label"])
                elapsed = round(time.perf_counter() - t0, 3)
                trace_path = Path(result["sft_data_path"]).resolve()
                trace = json.loads(trace_path.read_text(encoding="utf-8"))
                rec = _record_from_run(
                    sample, args, result, trace_path, trace, elapsed,
                    [dict(x) for x in session_timings],
                    runtime_meta={
                        "backend": "vllm_http",
                        "model_load_s": 0.0,
                        "build_pipeline_s": build_pipeline_s,
                        "processor_load_s": processor_load_s,
                        "vllm_server_url": server_url,
                    })
                forced = fixed_wrapper.forced_calls if fixed_wrapper is not None else []
                rec["forced_calls"] = forced
                rec["forced_call_sequence"] = [e.get("call") for e in forced]
                rec["forced_call_count"] = len(forced)
                rec["fixed_calls_requested"] = list(fixed_calls)
                rec["fixed_wrapper"] = "FixedDualMLLM" if fixed_calls else None
                rec["fixed_calls_verified"] = ([e.get("call") for e in forced] == list(fixed_calls)) if fixed_calls else None
                rec["group_config"] = dict(group_config)
                rec["request_mode"] = "deep"
                collector.log({"schema": "perf_session_14156/1", "event": "session_end",
                               "session_id": sid, "t": time.perf_counter(),
                               "elapsed_s": elapsed, "status": "done",
                               "verdict": rec.get("verdict"),
                               "local": rec.get("local_manipulation"),
                               "order": rec.get("executed_order"),
                               "expert_calls": rec.get("expert_calls"),
                               "model_turns": rec.get("model_turns"),
                               "synthesis_status": rec.get("synthesis_status")})
                return index, rec, None
            except Exception as exc:  # noqa: BLE001
                failure = {"sample_id": sid, "error": f"{type(exc).__name__}: {exc}",
                           "elapsed_s": round(time.perf_counter() - t0, 3),
                           "timestamp": _now_iso()}
                collector.log({"schema": "perf_session_14156/1", "event": "session_end",
                               "session_id": sid, "t": time.perf_counter(),
                               "elapsed_s": failure["elapsed_s"], "status": "failed",
                               "error": failure["error"]})
                return index, None, failure
        except Exception as exc:  # noqa: BLE001
            failure = {"sample_id": sid, "error": f"{type(exc).__name__}: {exc}",
                       "elapsed_s": 0.0, "timestamp": _now_iso()}
            return index, None, failure

    (out / "failures.jsonl").write_text("", encoding="utf-8")
    if pending_indices:
        with ThreadPoolExecutor(max_workers=int(args.concurrency)) as pool:
            futures = [pool.submit(run_one, i, samples[i]) for i in pending_indices]
            for fut in as_completed(futures):
                index, rec, failure = fut.result()
                if rec is not None:
                    records[index] = rec
                    with (out / "records.jsonl").open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    print(f"[{index+1}/{len(samples)}] {rec['sample_id']} "
                          f"{rec['verdict']}/{rec['local_manipulation']} "
                          f"calls={rec['executed_order']} turns={rec['model_turns']} "
                          f"elapsed={rec['elapsed_s']}s", flush=True)
                else:
                    failures.append(failure)
                    with (out / "failures.jsonl").open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(failure, ensure_ascii=False) + "\n")
                    print(f"[{index+1}/{len(samples)}] {failure['sample_id']} FAILED: {failure['error']}",
                          flush=True)
    records = [r for r in records if r is not None]
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (out / "records.jsonl").open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    _write_json(out / "failures.json", failures)
    return records, failures, {
        "build_pipeline_s": build_pipeline_s,
        "processor_load_s": processor_load_s,
        "group_config": group_config,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("deep",), default="deep")
    parser.add_argument("--runtime", default="vllm_http")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--arm", default="")
    parser.add_argument("--max-samples", type=int, default=0)
    parser.add_argument("--server-url", default=None,
                        help="use an existing vLLM server instead of starting one")
    parser.add_argument("--vllm-bin", default=DEFAULT_VLLM_BIN)
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--model-revision", default=DEFAULT_REVISION)
    parser.add_argument("--served-model-name", default="qwen3-vl-8b")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--max-model-len", type=int, default=65536)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.78)
    parser.add_argument("--max-num-seqs", type=int, default=0)
    parser.add_argument("--max-num-batched-tokens", type=int, default=8192)
    parser.add_argument("--limit-images", type=int, default=16)
    parser.add_argument("--mm-processor-cache-gb", type=float, default=4.0)
    parser.add_argument("--enable-prefix-caching", action=argparse.BooleanOptionalAction,
                        default=True)
    parser.add_argument("--enforce-eager", action="store_true")
    parser.add_argument("--kv-cache-dtype", default="auto")
    parser.add_argument("--batch-invariant", action=argparse.BooleanOptionalAction,
                        default=None,
                        help="set VLLM_BATCH_INVARIANT=1 (--batch-invariant) or 0 (--no-batch-invariant) for a server started by this runner; default None inherits environment")
    parser.add_argument("--attention-backend", default=None,
                        help="optional vLLM attention backend (formal profiles use FLASH_ATTN)")
    parser.add_argument("--startup-timeout-s", type=float, default=600.0)
    parser.add_argument("--request-timeout-s", type=float, default=1200.0)
    parser.add_argument("--cuda-visible-devices", default="0")
    parser.add_argument("--server-extra-args", nargs=argparse.REMAINDER, default=[])
    parser.add_argument("--vllm-top-k-minus1", action="store_true")
    parser.add_argument("--seed", type=int, default=0,
                        help="§14.162 server random seed (also recorded in run_meta)")
    parser.add_argument("--log-submit-events", action="store_true",
                        help="§14.162 log client request submission events/order")
    parser.add_argument("--cache-dir", type=Path, default=BASELINE_CACHE)
    parser.add_argument("--probe-cache", type=Path,
                        default=ROOT / "sft_data/inference_acceleration_14156_20261220/expert_measurements/probe_cache.json")
    parser.add_argument("--real-experts", action="store_true")
    parser.add_argument("--tools", default="probe,trufor,pim",
                        help="comma-separated tool pool (default frozen G/E: probe,trufor,pim; D: probe,trufor)")
    parser.add_argument("--fixed-calls", default="",
                        help="comma-separated fixed expert call sequence (D: probe,trufor; E: probe,trufor,pim)")
    parser.add_argument("--last-check", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--candidate-exclusion", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--resume", action=argparse.BooleanOptionalAction, default=True,
                        help="reuse completed per-sample records in --out and run only pending samples")
    args = parser.parse_args(argv)
    if args.real_experts:
        os.environ.setdefault("PROBE_WEIGHTS", "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
        os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
        os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
        os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
        os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
        os.environ.setdefault("PIM_WEIGHTS", "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
        os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
        os.environ.setdefault("PIM_VENV_SITE", "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
        os.environ["TRUFOR_RESULTS"] = str(args.cache_dir.resolve() / "trufor_raw")
        os.environ["PIM_RESULTS"] = str(args.cache_dir.resolve() / "pim_raw")
    else:
        _setup_env(args.cache_dir.resolve())
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "traces").mkdir(exist_ok=True)
    payload = json.loads(args.samples.read_text(encoding="utf-8"))
    samples = payload["samples"]
    if args.max_samples:
        samples = samples[:args.max_samples]
    if not args.arm:
        args.arm = f"vllm_{args.mode}_c{args.concurrency}"
    started_at = _now_iso()
    collector = PerfCollector(out / "perf_calls.jsonl")
    sampler = GpuSampler(0.25)
    sampler.start()
    env_before = perf_env_info()
    vllm_version = _vllm_version(args.vllm_bin)
    server_proc = None
    server_log = None
    server_cmd = None
    try:
        server_startup_s = 0.0
        if args.server_url:
            base_url = args.server_url.rstrip("/")
            args.resolved_model_path = args.model_id
        else:
            t_srv0 = time.perf_counter()
            base_url, server_proc, server_log, server_cmd = start_vllm_server(args, out)
            server_startup_s = round(time.perf_counter() - t_srv0, 3)
        metrics_before = scrape_vllm_metrics(base_url, out / "server_metrics_before.txt")
        _write_json(out / "run_meta.json", {
            "schema": "inference_accel_vllm_run_14160/1",
            "runtime": args.runtime, "backend": "vllm_http",
            "mode": args.mode, "concurrency": int(args.concurrency),
            "arm": args.arm, "started_at": started_at,
            "samples": [s["sample_id"] for s in samples],
            "server_url": base_url,
            "server_cmd": server_cmd,
            "seed": int(getattr(args, "seed", 0) or 0),
            "log_submit_events": bool(getattr(args, "log_submit_events", False)),
            "server_startup_s": server_startup_s,
            "server_log_info": parse_server_log_info(server_log),
            "vllm_version": vllm_version,
            "served_model_name": args.served_model_name,
            "model_id": args.model_id,
            "model_revision": args.model_revision,
            "resolved_model_path": getattr(args, "resolved_model_path", None),
            "enable_prefix_caching": bool(args.enable_prefix_caching),
            "batch_invariant": getattr(args, "batch_invariant", None),
            "attention_backend": getattr(args, "attention_backend", None),
            "max_model_len": args.max_model_len,
            "gpu_memory_utilization": args.gpu_memory_utilization,
            "max_num_seqs": args.max_num_seqs or args.concurrency,
            "max_num_batched_tokens": args.max_num_batched_tokens,
            "limit_images": args.limit_images,
            "mm_processor_cache_gb": args.mm_processor_cache_gb,
            "kv_cache_dtype": args.kv_cache_dtype,
            "enforce_eager": bool(args.enforce_eager),
            "cache_dir": str(args.cache_dir.resolve()),
            "probe_cache": None if args.real_experts else str(args.probe_cache.resolve()),
            "real_experts": bool(args.real_experts),
            "tools": str(args.tools),
            "fixed_calls": [x.strip() for x in str(args.fixed_calls or "").split(",") if x.strip()],
            "last_check": bool(args.last_check),
            "candidate_exclusion": bool(args.candidate_exclusion),
            "env_before": env_before,
            "server_metrics_before": metrics_before,
        })
        sampler.start()
        m_sampler = MetricsSampler(base_url, interval_s=0.5)
        m_sampler.start()
        t_wall0 = time.perf_counter()
        records, failures, rt_info = run_sessions(args, samples, out, collector, base_url)
        metrics_wall = m_sampler.stop()
        with (out / "server_metrics_samples.jsonl").open("w", encoding="utf-8") as fh:
            for x in m_sampler.samples:
                fh.write(json.dumps(x) + "\n")
        metrics_after = scrape_vllm_metrics(base_url, out / "server_metrics_after.txt")
    finally:
        gpu_summary = sampler.stop()
        wall_elapsed = round(time.perf_counter() - t_wall0, 3) if 't_wall0' in locals() else 0.0
        collector.close()
        stop_server(server_proc, server_log)
    meta_path = out / "run_meta.json"
    meta = (json.loads(meta_path.read_text(encoding="utf-8"))
            if meta_path.exists() else {"schema": "inference_accel_vllm_run_14160/1",
                                        "arm": args.arm, "started_at": started_at})
    meta.update({
        "finished_at": _now_iso(),
        "wall_elapsed_s": wall_elapsed,
        "gpu_summary": gpu_summary,
        "n_records": len(records),
        "n_failures": len(failures),
        "server_startup_s": server_startup_s if 'server_startup_s' in locals() else None,
        "wall_total_including_server_startup_s": round(wall_elapsed + (server_startup_s if 'server_startup_s' in locals() else 0.0), 3),
        "server_metrics_after": metrics_after if 'metrics_after' in locals() else None,
        "server_metrics_wall": metrics_wall if 'metrics_wall' in locals() else None,
        "runtime_meta": rt_info if 'rt_info' in locals() else {},
        "env_after": perf_env_info(),
        "gpu_samples_file": str(out / "gpu_samples.jsonl"),
    })
    with (out / "gpu_samples.jsonl").open("w", encoding="utf-8") as fh:
        for s in getattr(sampler, "samples", []):
            fh.write(json.dumps(s) + "\n")
    _write_json(out / "run_meta.json", meta)
    _write_json(out / "gpu_summary.json", gpu_summary)
    print(f"done: {out} records={len(records)} failures={len(failures)} "
          f"wall={wall_elapsed}s", flush=True)
    return 0 if not failures and len(records) == len(samples) else 1


if __name__ == "__main__":
    raise SystemExit(main())
