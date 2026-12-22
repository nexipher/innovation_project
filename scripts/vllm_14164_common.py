#!/usr/bin/env python3
"""Shared helpers for §14.164 vLLM 0.35 Batch Invariance experiments."""
from __future__ import annotations

import base64
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
EXP_ROOT = ROOT / "sft_data/inference_acceleration_14164_20261221"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
VLLM_PY = "/root/autodl-tmp/vllm_env_14164/bin/python"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
SERVED_MODEL_NAME = "qwen3-vl-8b"
LOCAL_MODEL_PATH = (
    "/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/"
    "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b")


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def write_json(path: Path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def http_text(url: str, timeout: float = 10.0) -> str:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def scrape_metrics(base_url: str, out_path: Path | None = None):
    url = base_url.rstrip("/") + "/metrics"
    try:
        text = http_text(url, timeout=15.0)
    except Exception as exc:  # noqa: BLE001
        if out_path:
            Path(out_path).parent.mkdir(parents=True, exist_ok=True)
            Path(out_path).write_text(f"# metrics unavailable: {exc}\n",
                                      encoding="utf-8")
        return {"available": False, "error": str(exc), "raw": {}}
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(text, encoding="utf-8")
    wanted = (
        "prefix_cache", "mm_cache", "kv_cache_usage", "num_requests_running",
        "num_requests_waiting", "request_success", "num_preemptions",
        "prompt_tokens_total", "generation_tokens_total", "time_to_first_token",
        "time_per_output_token", "e2e_request_latency", "request_queue_time",
        "request_prefill_time", "request_decode_time", "prefill_throughput",
        "decode_throughput", "prompt_tokens", "generation_tokens",
    )
    agg = {}
    raw = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{[^}]*\})?\s+([-+0-9.eE]+)', line)
        if not m:
            continue
        name = m.group(1)
        if name.endswith("_created") or name.endswith("_bucket"):
            continue
        try:
            val = float(m.group(3))
        except ValueError:
            continue
        raw[name] = raw.get(name, 0.0) + val
        if any(k in name for k in wanted):
            agg[name] = agg.get(name, 0.0) + val
    return {"available": True, "metrics": agg, "raw": raw}


def _proc_children(pid: int):
    out = []
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            stat = (d / "stat").read_text()
            # comm may contain spaces/parens; ppid is field 4 after last ')'
            rest = stat.rsplit(")", 1)[1].split()
            ppid = int(rest[1])
            if ppid == pid:
                out.append(int(d.name))
        except Exception:  # noqa: BLE001
            continue
    return out


def inspect_process_tree_env(root_pid: int):
    pids = []
    queue = [int(root_pid)]
    seen = set()
    while queue:
        pid = queue.pop(0)
        if pid in seen:
            continue
        seen.add(pid); pids.append(pid)
        queue.extend(_proc_children(pid))
    trees = []
    keys_keep = (
        "VLLM_BATCH_INVARIANT", "VLLM_USE_AOT_COMPILE",
        "VLLM_USE_BREAKABLE_CUDAGRAPH", "VLLM_ALLREDUCE_USE_SYMM_MEM",
        "VLLM_SERVER_DEV_MODE", "CUBLAS_WORKSPACE_CONFIG",
        "CUBLASLT_WORKSPACE_SIZE", "NCCL_LAUNCH_MODE", "NCCL_PROTO",
        "NCCL_ALGO", "NCCL_NTHREADS", "NCCL_SOCKET_NTHREADS",
        "CUDA_VISIBLE_DEVICES", "CUDA_HOME", "HF_HUB_OFFLINE",
        "TRANSFORMERS_OFFLINE",
    )
    for pid in pids:
        try:
            raw = Path(f"/proc/{pid}/environ").read_bytes()
            env = {}
            for item in raw.split(b"\0"):
                if b"=" in item:
                    k, v = item.split(b"=", 1)
                    ks = k.decode("utf-8", "replace")
                    if ks in keys_keep:
                        env[ks] = v.decode("utf-8", "replace")
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
            cmd = [x.decode("utf-8", "replace") for x in cmd if x]
            trees.append({"pid": pid, "cmd": cmd, "env_selected": env})
        except Exception as exc:  # noqa: BLE001
            trees.append({"pid": pid, "error": str(exc)})
    return trees


def parse_server_log_info(log_path: Path):
    p = Path(log_path)
    if not p.exists():
        return {}
    text = p.read_text(encoding="utf-8", errors="replace")
    info = {}
    patterns = {
        "attention_backend": r"Using ([A-Z_]+) attention backend",
        "attention_backend_auto": r"Using ([A-Z_]+) attention backend out of potential backends",
        "resolved_architecture": r"Resolved architecture:\s*(\S+)",
        "kv_cache_memory_gib": r"Available KV cache memory:\s*([0-9.]+)\s*GiB",
        "kv_cache_tokens": r"GPU KV cache size:\s*([0-9,]+)\s*tokens",
        "flash_attn_version": r"Using FlashAttention version\s*([0-9]+)",
        "model_loading_s": r"Model loading took\s*([0-9.]+)\s*GiB memory and\s*([0-9.]+)\s*seconds",
        "vllm_version": r"vLLM version[:=]?\s*([0-9][^\s,;]*)",
        "config_hash": r"config[^\n]*hash[^\n]*",
        "breakable_cudagraph": r"breakable[^\n]*",
        "chunked_prefill": r"chunked prefill[^\n]*",
        "prefix_caching": r"prefix caching[^\n]*",
    }
    lines = text.splitlines()
    m_att = re.search(r"attention\s*\|\s*\d+\s*\|\s*([A-Z_]+)\s*\|\s*([^\n]+)", text)
    if m_att:
        info["attention_backend"] = m_att.group(1)
        info["attention_backend_layers"] = m_att.group(2).strip()
    m_cli = re.search(r"'attention_backend'\s*:\s*'([A-Z_]+)'", text)
    if m_cli:
        info["attention_backend_cli"] = m_cli.group(1)
    for key, pat in patterns.items():
        m = re.search(pat, text, re.I)
        if not m:
            continue
        if key == "model_loading_s":
            info["model_loading_gib"] = float(m.group(1))
            info["model_loading_s"] = float(m.group(2))
        elif key == "kv_cache_tokens":
            info[key] = int(m.group(1).replace(",", ""))
        elif key in ("config_hash", "breakable_cudagraph", "chunked_prefill",
                     "prefix_caching"):
            info[key] = m.group(0)[:400]
        elif key == "flash_attn_version":
            info[key] = int(m.group(1))
        elif key == "kv_cache_memory_gib":
            info[key] = float(m.group(1))
        else:
            info[key] = m.group(1) if m.groups() else m.group(0)
    info["mentions_batch_invariant_env"] = "VLLM_BATCH_INVARIANT" in text
    bi_lines = [ln for ln in lines if "BATCH_INVARIANT" in ln or "batch invariant" in ln.lower()]
    info["batch_invariant_log_lines"] = bi_lines[:20]
    info["attention_lines"] = [ln for ln in lines if "attention backend" in ln.lower()
                               or "FlashAttention version" in ln][:20]
    info["startup_complete"] = ("Application startup complete" in text)
    return info


def build_serve_cmd(port: int, *, max_model_len=65536,
                    gpu_memory_utilization=0.78, max_num_seqs=4,
                    max_num_batched_tokens=8192, limit_images=16,
                    mm_processor_cache_gb=4.0, enable_prefix_caching=True,
                    seed=0, attention_backend="FLASH_ATTN",
                    enable_per_request_metrics=False,
                    enforce_eager=False,
                    extra_args=None):
    cmd = [
        VLLM_BIN, "serve", LOCAL_MODEL_PATH,
        "--served-model-name", SERVED_MODEL_NAME,
        "--host", "127.0.0.1", "--port", str(port),
        "--dtype", "bfloat16",
        "--max-model-len", str(max_model_len),
        "--gpu-memory-utilization", str(gpu_memory_utilization),
        "--max-num-seqs", str(max_num_seqs),
        "--max-num-batched-tokens", str(max_num_batched_tokens),
        "--limit-mm-per-prompt", json.dumps({"image": int(limit_images)}),
        "--mm-processor-cache-gb", str(mm_processor_cache_gb),
        "--enable-prompt-tokens-details",
        "--generation-config", "vllm",
        "--seed", str(int(seed)),
        "--disable-log-requests",
        "--enable-prefix-caching" if enable_prefix_caching else "--no-enable-prefix-caching",
    ]
    if attention_backend:
        cmd += ["--attention-backend", str(attention_backend)]
    if enable_per_request_metrics:
        cmd.append("--enable-per-request-metrics")
    if enforce_eager:
        cmd.append("--enforce-eager")
    if extra_args:
        cmd += list(extra_args)
    return cmd


def start_server(out: Path, *, bi_enabled: bool, log_name="vllm_server.log",
                 dev_mode=False, enable_per_request_metrics=False,
                 extra_args=None, attention_backend="FLASH_ATTN",
                 port=0, startup_timeout_s=600.0, **kwargs):
    """Start a fresh vLLM 0.35 server. Returns (base_url, proc, meta)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    port = port or free_port()
    base_url = f"http://127.0.0.1:{port}"
    log_path = out / log_name
    cmd = build_serve_cmd(port, enable_per_request_metrics=enable_per_request_metrics,
                          attention_backend=attention_backend,
                          extra_args=extra_args, **kwargs)
    env = os.environ.copy()
    env["VLLM_BATCH_INVARIANT"] = "1" if bi_enabled else "0"
    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_OFFLINE"] = "1"
    env["VLLM_NO_USAGE_STATS"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    env["CUDA_VISIBLE_DEVICES"] = "0"
    if dev_mode:
        env["VLLM_SERVER_DEV_MODE"] = "1"
    # keep deterministic/feature env explicit so server inherits nothing unexpected
    env.pop("VLLM_USE_AOT_COMPILE", None)
    started_at = now_iso()
    t0 = time.perf_counter()
    log_f = log_path.open("w", encoding="utf-8")
    log_f.write(f"# started_at={started_at}\n$ {' '.join(cmd)}\n")
    log_f.write(f"# VLLM_BATCH_INVARIANT={env['VLLM_BATCH_INVARIANT']} "
                f"VLLM_SERVER_DEV_MODE={env.get('VLLM_SERVER_DEV_MODE','0')}\n")
    log_f.flush()
    proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env,
                            stdout=log_f, stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid)
    last_err = None
    try:
        deadline = time.time() + startup_timeout_s
        while time.time() < deadline:
            if proc.poll() is not None:
                log_f.close()
                tail = "\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-40:])
                raise RuntimeError(f"vLLM server exited early rc={proc.returncode}\n{tail}")
            try:
                http_text(base_url + "/health", timeout=3.0)
                break
            except Exception as exc:  # noqa: BLE001
                last_err = exc
            time.sleep(1.0)
        else:
            raise TimeoutError(f"vLLM server not ready in {startup_timeout_s}s: {last_err}")
        cold_start_s = round(time.perf_counter() - t0, 3)
        log_f.write(f"\n# health_ready_at={now_iso()} cold_start_s={cold_start_s}\n")
        log_f.flush()
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=20)
        except Exception:  # noqa: BLE001
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:  # noqa: BLE001
                pass
        raise
    env_snapshot = inspect_process_tree_env(proc.pid)
    log_info = parse_server_log_info(log_path)
    meta = {
        "schema": "inference_accel_164_server_meta/1",
        "started_at": started_at,
        "ready_at": now_iso(),
        "cold_start_s": cold_start_s,
        "port": port, "base_url": base_url,
        "bi_enabled_requested": bi_enabled,
        "dev_mode": dev_mode,
        "attention_backend_requested": attention_backend,
        "cmd": cmd,
        "log_path": str(log_path),
        "env_selected": {k: env.get(k) for k in (
            "VLLM_BATCH_INVARIANT", "VLLM_SERVER_DEV_MODE", "CUDA_VISIBLE_DEVICES",
            "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE")},
        "process_tree": env_snapshot,
        "log_info": log_info,
    }
    write_json(out / (log_name.replace(".log", "_meta.json")), meta)
    return base_url, proc, meta, log_f


def stop_server(proc, log_f=None):
    if proc is None:
        return
    try:
        if proc.poll() is None:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=30)
    except Exception:  # noqa: BLE001
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:  # noqa: BLE001
            pass
    if log_f is not None:
        try:
            log_f.close()
        except Exception:  # noqa: BLE001
            pass


def reset_caches(base_url: str):
    out = {}
    for ep in ("reset_prefix_cache", "reset_mm_cache", "reset_encoder_cache"):
        try:
            r = requests.post(base_url.rstrip("/") + "/" + ep, timeout=30)
            try:
                body = r.json()
            except Exception:  # noqa: BLE001
                body = r.text[:200]
            out[ep] = {"status_code": r.status_code, "body": body}
        except Exception as exc:  # noqa: BLE001
            out[ep] = {"error": str(exc)}
    return out


def chat_completion(base_url: str, payload: dict, timeout: float = 1200.0):
    t0 = time.perf_counter()
    r = requests.post(base_url.rstrip("/") + "/v1/chat/completions",
                      json=payload, timeout=(15.0, timeout))
    t1 = time.perf_counter()
    if r.status_code >= 400:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:2000]}")
    obj = r.json()
    return obj, {"client_wall_s": round(t1 - t0, 6),
                 "t_submit": t0, "t_response": t1}


def load_fixed_request(exp: Path, row: dict):
    """Load saved request JSON, verify saved PNG pixel hashes, build payload."""
    exp = Path(exp)
    req = json.loads((exp / row["request_file"]).read_text(encoding="utf-8"))
    # verify images + build data URLs
    image_urls = {}
    for im in req["images"]:
        p = exp / im["path"]
        from PIL import Image
        img = Image.open(p).convert("RGB")
        raw = img.tobytes()
        import hashlib
        h = hashlib.sha256(f"{img.width}x{img.height}|".encode() + raw).hexdigest()
        if h != im["pixel_sha256"]:
            raise RuntimeError(f"image pixel hash mismatch {row['request_id']} {p}")
        buf = __import__("io").BytesIO()
        img.save(buf, format="PNG")
        url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        image_urls[(im["message_index"], im["block_index"])] = url
    oai_messages = []
    for mi, m in enumerate(req["messages"]):
        role = m.get("role")
        content = m.get("content")
        if isinstance(content, list):
            blocks = []
            for bi, b in enumerate(content):
                if b.get("type") == "image_ref":
                    blocks.append({
                        "type": "image_url",
                        "image_url": {"url": image_urls[(mi, bi)]},
                    })
                elif b.get("type") == "text":
                    blocks.append({"type": "text", "text": b.get("text", "")})
                else:
                    blocks.append({"type": b.get("type"),
                                   "text": b.get("text", "")})
            oai_messages.append({"role": role, "content": blocks})
        else:
            oai_messages.append({"role": role,
                                 "content": "" if content is None else str(content)})
    payload = {
        "model": SERVED_MODEL_NAME,
        "messages": oai_messages,
        "max_tokens": int(req["max_new_tokens"]),
        "temperature": 0.0,
        "top_p": 1.0,
        "n": 1,
        "stream": False,
        "return_token_ids": True,
    }
    return req, payload


def summarize_output(raw_text: str):
    """Parse tool action / verdict / bbox using the production Parser."""
    sys.path.insert(0, str(ROOT))
    from utils.parser import Parser
    info = {"raw_len": len(raw_text or "")}
    try:
        action = Parser.protocol_action(raw_text or "")
        calls = []
        for c in action.get("calls") or []:
            if isinstance(c, (list, tuple)):
                calls.append([c[0] if len(c) > 0 else None,
                              c[1] if len(c) > 1 else None,
                              list(c[2:]) if len(c) > 2 else []])
            elif isinstance(c, dict):
                calls.append({k: c.get(k) for k in ("tool", "name", "call_id", "bbox", "raw", "tag")})
            else:
                calls.append({"repr": str(c)[:300]})
        info["action_violation"] = action.get("violation")
        info["calls"] = calls
        info["has_verdict"] = bool(action.get("verdict"))
        verdict = Parser.parse_verdict(raw_text or "")
        if isinstance(verdict, dict):
            info["verdict"] = verdict.get("verdict")
            info["local_manipulation"] = verdict.get("local_manipulation")
            info["certainty"] = verdict.get("certainty")
            regs = verdict.get("suspicious_regions") or []
            info["bboxes"] = sorted(
                [list(x.get("bbox")) for x in regs
                 if isinstance(x, dict) and isinstance(x.get("bbox"), list)])
            info["report_sha16"] = __import__("hashlib").sha256(
                str(verdict.get("report") or "").encode("utf-8")).hexdigest()[:16]
    except Exception as exc:  # noqa: BLE001
        info["parse_error"] = f"{type(exc).__name__}: {exc}"
    return info
