#!/usr/bin/env python3
"""§14.201 H-group persistent frozen vLLM 0.35.0 server (Qwen3-VL-8B-Instruct,
BF16, c4, prefix cache, batch-invariant, max_model_len=65536, seed=0).
Explicit independent service directory under benchmark2000_h_qwen_14201/service."""
from __future__ import annotations
import argparse, json, os, signal, socket, subprocess, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def healthy(url):
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=H.SERVICE)
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--startup-timeout-s", type=float, default=900.0)
    args = ap.parse_args()
    out = args.out_dir.resolve(); out.mkdir(parents=True, exist_ok=True)
    info_path = out / "server_info.json"
    old = H.jload(info_path, None) or {}
    if old.get("status") == "running" and old.get("server_url") and not args.force and healthy(old["server_url"]):
        print(json.dumps({"status": "running", "server_url": old["server_url"],
                          "pid": old.get("pid"), "reused": True}, ensure_ascii=False))
        return 0
    port = args.port or free_port()
    url = f"http://127.0.0.1:{port}"
    cmd = [H.VLLM_BIN, "serve", H.MODEL_PATH,
           "--served-model-name", "qwen3-vl-8b",
           "--host", "127.0.0.1", "--port", str(port),
           "--dtype", "bfloat16",
           "--max-model-len", "65536",
           "--gpu-memory-utilization", "0.78",
           "--max-num-seqs", "4",
           "--max-num-batched-tokens", "8192",
           "--limit-mm-per-prompt", json.dumps({"image": 16}),
           "--mm-processor-cache-gb", "4.0",
           "--enable-prompt-tokens-details",
           "--generation-config", "vllm",
           "--seed", "0",
           "--enable-prefix-caching",
           "--disable-log-requests",
           "--attention-backend", "FLASH_ATTN"]
    env = os.environ.copy()
    env.setdefault("HF_HUB_OFFLINE", "1"); env.setdefault("TRANSFORMERS_OFFLINE", "1")
    env.setdefault("VLLM_NO_USAGE_STATS", "1"); env.setdefault("PYTHONUNBUFFERED", "1")
    env["CUDA_VISIBLE_DEVICES"] = "0"
    env["VLLM_BATCH_INVARIANT"] = "1"
    env.pop("VLLM_USE_AOT_COMPILE", None)
    log_path = out / "vllm_server.log"
    log_f = open(log_path, "w", encoding="utf-8")
    log_f.write(f"# VLLM_BATCH_INVARIANT={env.get('VLLM_BATCH_INVARIANT')}\n# CMD={' '.join(cmd)}\n")
    log_f.flush()
    started = time.time()
    H.jwrite(info_path, {
        "schema": "benchmark2000_h_vllm_server_14201/1", "status": "starting",
        "started_at": H.ts(), "port": port, "server_url": url,
        "model_id": H.MODEL_ID, "model_revision": H.MODEL_REVISION,
        "model_path": H.MODEL_PATH, "served_model_name": "qwen3-vl-8b",
        "vllm_bin": H.VLLM_BIN, "vllm_version": "0.35.0",
        "concurrency": 4, "max_num_seqs": 4, "max_model_len": 65536,
        "max_num_batched_tokens": 8192, "gpu_memory_utilization": 0.78,
        "limit_images": 16, "mm_processor_cache_gb": 4.0,
        "enable_prefix_caching": True, "batch_invariant": True,
        "attention_backend": "FLASH_ATTN", "seed": 0, "max_new_tokens": 2048,
        "cmd": cmd, "log_path": str(log_path), "out_dir": str(out)})
    proc = subprocess.Popen(cmd, cwd=str(H.ROOT), env=env, stdout=log_f, stderr=subprocess.STDOUT,
                            preexec_fn=os.setsid)
    deadline = time.time() + args.startup_timeout_s
    while time.time() < deadline:
        if proc.poll() is not None:
            tail = "\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-40:])
            info = H.jload(info_path, {}) or {}
            info.update({"status": "exited", "returncode": proc.returncode, "exited_at": H.ts()})
            H.jwrite(info_path, info)
            print(f"server exited rc={proc.returncode}\n{tail}", file=sys.stderr)
            return 1
        if healthy(url):
            break
        time.sleep(2)
    else:
        print("server startup timeout", file=sys.stderr)
        try: os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception: pass
        return 2
    info = H.jload(info_path, {}) or {}
    info.update({"status": "running", "ready_at": H.ts(), "startup_s": round(time.time() - started, 3),
                 "pid": proc.pid, "pgid": os.getpgid(proc.pid)})
    H.jwrite(info_path, info)
    print(json.dumps({"status": "running", "server_url": url, "pid": proc.pid,
                      "startup_s": info["startup_s"]}, ensure_ascii=False), flush=True)

    def _term(signum, frame):
        cur = H.jload(info_path, {}) or {}
        cur["status"] = "stopping"; cur["stopped_at"] = H.ts(); H.jwrite(info_path, cur)
        try: os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception: pass
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGINT, _term)
    rc = proc.wait()
    cur = H.jload(info_path, {}) or {}
    cur.update({"status": "exited", "returncode": rc, "exited_at": H.ts()})
    H.jwrite(info_path, cur)
    return int(rc or 0)


if __name__ == "__main__":
    raise SystemExit(main())
