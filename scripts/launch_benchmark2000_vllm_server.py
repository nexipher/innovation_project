#!/usr/bin/env python3
"""Launch one persistent frozen deep-vLLM server (vLLM 0.35.0, c4, prefix cache,
batch-invariant, BF16, max_model_len 65536) for G/D/E benchmark2000 batches.

Writes server_info.json (URL, pid, command, config fingerprint) and keeps the
server alive until terminated. Evaluation wrapper scripts connect via
--server-url, so the server is loaded once instead of once per 20-image batch.
"""
from __future__ import annotations
import argparse, json, os, signal, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
from run_vllm_14160 import start_vllm_server, wait_for_server, _free_port


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--out-dir", type=Path, default=C.DEEP_DIR / "vllm_server")
    ap.add_argument("--startup-timeout-s", type=float, default=900.0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    out = args.out_dir.resolve(); out.mkdir(parents=True, exist_ok=True)
    info_path = out / "server_info.json"
    old = C.jload(info_path, None)
    if old and not args.force:
        url = old.get("server_url")
        if url:
            try:
                from run_vllm_14160 import _http_get
                st = _http_get(url.rstrip("/") + "/health", timeout=3.0)
                if "200" in str(st) or "ok" in str(st).lower() or str(st).strip().lower() in ("", "{}"):
                    print(f"server already healthy: {url}", flush=True)
                    return 0
            except Exception:
                pass
    ns = argparse.Namespace(
        vllm_bin=C.VLLM_BIN, model_id=C.MODEL_ID, model_revision=C.MODEL_REVISION,
        served_model_name="qwen3-vl-8b", cuda_visible_devices="0",
        max_model_len=65536, gpu_memory_utilization=0.78, concurrency=4,
        max_num_seqs=4, max_num_batched_tokens=8192, limit_images=16,
        mm_processor_cache_gb=4.0, enable_prefix_caching=True,
        enforce_eager=False, kv_cache_dtype="auto", attention_backend="FLASH_ATTN",
        server_extra_args=[], seed=0, batch_invariant=True,
        startup_timeout_s=args.startup_timeout_s,
        port=args.port or _free_port(),
    )
    started = time.time()
    C.jwrite(info_path, {
        "schema": "benchmark2000_vllm_server_14200/1", "status": "starting",
        "started_at": C.ts(), "port": ns.port, "model_id": ns.model_id,
        "model_revision": ns.model_revision, "concurrency": 4,
        "vllm_version": "0.35.0", "max_model_len": 65536,
        "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
        "max_num_batched_tokens": 8192, "limit_images": 16,
        "mm_processor_cache_gb": 4.0, "enable_prefix_caching": True,
        "batch_invariant": True, "attention_backend": "FLASH_ATTN", "seed": 0,
        "out_dir": str(out)})
    url, proc, log_path, cmd = start_vllm_server(ns, out)
    info = C.jload(info_path, {}) or {}
    info.update({
        "status": "running", "server_url": url, "pid": proc.pid,
        "pgid": os.getpgid(proc.pid), "log_path": str(log_path), "cmd": cmd,
        "ready_at": C.ts(), "startup_s": round(time.time() - started, 3),
        "resolved_model_path": getattr(ns, "resolved_model_path", None),
    })
    C.jwrite(info_path, info)
    print(json.dumps({k: info[k] for k in ("status", "server_url", "pid", "startup_s")}), flush=True)

    def _term(signum, frame):
        info["status"] = "stopping"; info["stopped_at"] = C.ts()
        C.jwrite(info_path, info)
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except Exception:
            pass
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGINT, _term)
    rc = proc.wait()
    info["status"] = "exited"; info["returncode"] = rc; info["exited_at"] = C.ts()
    C.jwrite(info_path, info)
    return int(rc or 0)


if __name__ == "__main__":
    raise SystemExit(main())
