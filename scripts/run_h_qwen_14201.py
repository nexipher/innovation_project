#!/usr/bin/env python3
"""§14.201 H group bare Qwen3-VL-8B-Instruct single-turn batch runner.

One frozen JPEG + one fixed Chinese prompt per image, exactly one model
generation, no Agent/expert/evidence/tool cache/LAST CHECK/correction/synthesis.
Persistent vLLM server; concurrency=4; per-image atomic landing; per-batch
progress; every-10-batch light snapshots/commits; resumable by completed sample;
only infrastructure failures retry with logs; pause on OOM/disk<8GiB/input drift/
persistent service failure; releases server and finalizes after batch100."""
from __future__ import annotations
import argparse, base64, collections, hashlib, io, json, os, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
import numpy as np
import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H

H_LIGHT_PATHS = [
    "plan.md", "KNOWN_ISSUES.md", "claude_operation_log.md",
    "scripts/h_qwen_14201_common.py", "scripts/prepare_benchmark2000_h_14201.py",
    "scripts/serve_h_vllm_14201.py", "scripts/run_h_qwen_14201.py",
    "scripts/show_h_progress_14201.py", "scripts/validate_benchmark2000_h_batch001.py",
    "scripts/analyze_benchmark2000_h_14201.py", "scripts/render_benchmark2000_h_reports.py",
    "scripts/build_h_workbench_14201.py",
    "sft_data/benchmark2000_h_qwen_14201/config",
    "sft_data/benchmark2000_h_qwen_14201/manifests",
    "sft_data/benchmark2000_h_qwen_14201/analysis",
    "sft_data/benchmark2000_h_qwen_14201/stage_reports",
    "sft_data/benchmark2000_h_qwen_14201/progress.json",
    "sft_data/benchmark2000_h_qwen_14201/progress.txt",
    "sft_data/benchmark2000_h_qwen_14201/progress.html",
    "sft_data/benchmark2000_h_qwen_14201/progress.jsonl",
    "sft_data/benchmark2000_h_qwen_14201/state.json",
    "sft_data/benchmark2000_h_qwen_14201/REPORT_14201.md",
    "sft_data/benchmark2000_h_qwen_14201/EXECUTIVE_SUMMARY_14201.md",
    "sft_data/benchmark2000_h_qwen_14201/summary.json",
]


def log(msg: str):
    H.LOGS.mkdir(parents=True, exist_ok=True)
    line = f"[{H.ts()}] {msg}"
    print(line, flush=True)
    with (H.LOGS / "h_runner.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _light_files(paths):
    out = []
    for rel in paths:
        p = H.ROOT / rel
        if not p.exists():
            continue
        if p.is_file():
            if p.stat().st_size <= 25 * (1024 ** 2) and not p.name.startswith("per_image_long"):
                out.append(rel)
        else:
            for q in p.rglob("*"):
                if not q.is_file():
                    continue
                r = str(q.relative_to(H.ROOT))
                if q.stat().st_size > 25 * (1024 ** 2) or q.name.startswith("per_image_long"):
                    continue
                if any(part in ("batches", "logs", "service", "review_h") for part in q.parts):
                    continue
                if q.name.startswith("progress.lock") or q.name.endswith((".zip", ".npz", ".png")):
                    continue
                out.append(r)
    return sorted(set(out))


def git_commit_push(message: str, allow_push=True):
    existing = _light_files(H_LIGHT_PATHS)
    if not existing:
        return True
    try:
        subprocess.check_call(["git", "add", "--"] + existing, cwd=str(H.ROOT))
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(H.ROOT)).returncode == 0:
            log("git: nothing to commit"); return True
        subprocess.check_call(["git", "commit", "-m", message], cwd=str(H.ROOT))
        hd = H.git_cmd("rev-parse", "--short", "HEAD")
        log(f"git: committed {hd}")
    except Exception as exc:  # noqa: BLE001
        log(f"git commit failed: {exc}"); return False
    if allow_push:
        ok = False
        for i in range(2):
            try:
                subprocess.check_call(["git", "push", "origin", "HEAD"], cwd=str(H.ROOT), timeout=25)
                ok = True; break
            except Exception as exc:  # noqa: BLE001
                log(f"git push attempt {i+1} failed: {exc}")
                time.sleep(2)
        log("git: pushed" if ok else "git: push temporarily failed; local commit preserved")
    return True


def pause(reason: str, batch: int | None = None):
    log(f"PAUSE: {reason}")
    try:
        (H.EXP / "PAUSED_REASON.txt").write_text(f"[{H.ts()}] {reason}\n", encoding="utf-8")
    except Exception:
        pass
    try:
        st = H.jload(H.EXP / "state.json", {}) or {}
        st.update({"status": "paused", "paused_reason": reason, "current_batch": batch, "updated_at": H.ts()})
        H.jwrite(H.EXP / "state.json", st)
        H.update_progress(current_batch=batch, status="paused", event="paused",
                          extra={"reason": reason})
    except Exception:
        pass
    return 2


def check_env(min_disk_gb=8.0):
    issues = []
    try:
        st = os.statvfs("/root/autodl-tmp")
        free = st.f_bavail * st.f_frsize / (1024 ** 3)
        if free < min_disk_gb:
            issues.append(f"disk free {free:.2f}GB < {min_disk_gb}GiB")
    except Exception as exc:
        issues.append(f"disk check failed: {exc}")
    try:
        ev = Path("/sys/fs/cgroup/memory.events").read_text()
        if "oom_kill 0" not in ev:
            issues.append(f"cgroup oom_kill present: {ev.strip()}")
    except Exception:
        pass
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.total,memory.used",
                                       "--format=csv,noheader,nounits"], text=True, timeout=15).strip()
        if not out:
            issues.append("no GPU")
    except Exception as exc:
        issues.append(f"gpu check failed: {exc}")
    return issues


def server_healthy(url):
    try:
        with __import__("urllib.request").request.urlopen(url.rstrip("/") + "/health", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_server():
    info = H.jload(H.SERVICE / "server_info.json", {}) or {}
    if info.get("status") == "running" and info.get("server_url") and server_healthy(info["server_url"]):
        log(f"using existing H vLLM server {info['server_url']} pid={info.get('pid')}")
        return info["server_url"], info
    H.SERVICE.mkdir(parents=True, exist_ok=True)
    lp = H.LOGS / "h_vllm_launcher.log"
    lf = lp.open("a", encoding="utf-8")
    env = os.environ.copy(); env["FORENSIC_ALLOW_GPU"] = "1"; env["PYTHONUNBUFFERED"] = "1"
    proc = subprocess.Popen([sys.executable, str(H.ROOT / "scripts/serve_h_vllm_14201.py"),
                             "--out-dir", str(H.SERVICE)], cwd=str(H.ROOT), env=env,
                            stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
    H.jwrite(H.SERVICE / "launcher.pid.json", {"pid": proc.pid, "started_at": H.ts()})
    deadline = time.time() + 960
    while time.time() < deadline:
        info = H.jload(H.SERVICE / "server_info.json", {}) or {}
        if info.get("status") == "running" and info.get("server_url") and server_healthy(info["server_url"]):
            log(f"started H vLLM server {info['server_url']} pid={info.get('pid')} startup={info.get('startup_s')}s")
            return info["server_url"], info
        if proc.poll() is not None:
            break
        time.sleep(2)
    raise RuntimeError(f"H vLLM server failed to become healthy; see {lp}")


def stop_server():
    info = H.jload(H.SERVICE / "server_info.json", {}) or {}
    try:
        if info.get("status") == "running" and info.get("pgid"):
            os.killpg(int(info["pgid"]), __import__("signal").SIGTERM)
            log(f"stopped H vLLM server pgid={info['pgid']}")
    except Exception as exc:  # noqa: BLE001
        log(f"stop H server warning: {exc}")
    lp = H.jload(H.SERVICE / "launcher.pid.json", {}) or {}
    if lp.get("pid"):
        try: os.kill(int(lp["pid"]), __import__("signal").SIGTERM)
        except Exception: pass
    for _ in range(30):
        try:
            u = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                                        text=True, timeout=10).strip().splitlines()[0]
            if float(u) < 5000: break
        except Exception:
            break
        time.sleep(1)


class GpuMon:
    def __init__(self):
        self.samples = []; self.stop_evt = threading.Event(); self.t = threading.Thread(target=self._run, daemon=True)
        self.t.start()
    def _run(self):
        while not self.stop_evt.is_set():
            try:
                out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                                               "--format=csv,noheader,nounits"], text=True, timeout=5).strip().splitlines()[0]
                a = [float(x.strip()) for x in out.split(",")]
                self.samples.append({"t": time.time(), "used_mb": a[0], "total_mb": a[1], "util": a[2]})
            except Exception:
                pass
            self.stop_evt.wait(0.5)
    def stop(self):
        self.stop_evt.set(); self.t.join(timeout=3)
    def summary(self, since_t=None):
        xs = [s for s in self.samples if since_t is None or s["t"] >= since_t]
        if not xs:
            return {"n": 0}
        return {"n": len(xs), "mem_used_mb_mean": round(sum(s["used_mb"] for s in xs) / len(xs), 1),
                "mem_used_mb_max": max(s["used_mb"] for s in xs),
                "mem_total_mb": xs[-1]["total_mb"],
                "gpu_util_mean": round(sum(s["util"] for s in xs) / len(xs), 2),
                "gpu_util_max": max(s["util"] for s in xs)}


def _sha16_tensor(t):
    arr = np.ascontiguousarray(t.detach().cpu().numpy())
    if str(t.dtype) in ("torch.bfloat16", "torch.float16") or arr.dtype in (np.uint16,):
        arr = arr.view(np.uint16)
    return hashlib.sha256(arr.tobytes()).hexdigest()[:16]


def data_url_for(img: Image.Image):
    rgb = img.convert("RGB")
    buf = io.BytesIO(); rgb.save(buf, format="PNG")
    raw = buf.getvalue()
    url = "data:image/png;base64," + base64.b64encode(raw).decode("ascii")
    return url, hashlib.sha256(raw).hexdigest(), len(raw)


def process_one(sample: dict, batch: int, server_url: str, processor, proc_lock, thread_local,
                templates: dict):
    sid = sample["sample_id"]; path = Path(sample["path"])
    t0 = time.perf_counter(); start_iso = H.ts()
    img_file_sha = H.sha256_file(path)
    img = Image.open(path).convert("RGB")
    w, h = img.size
    pixel_sha = hashlib.sha256(img.tobytes()).hexdigest()
    data_url, data_url_sha, data_url_bytes = data_url_for(img)
    messages_hf = [{"role": "user", "content": [
        {"type": "image", "image": img},
        {"type": "text", "text": H.H_PROMPT}]}]
    # local template/processor under lock (same as G vllm client verification path)
    with proc_lock:
        template_kwargs = ({"enable_thinking": False}
                           if templates.get("supports_thinking") else {})
        rendered = processor.apply_chat_template(messages_hf, tokenize=False,
                                                 add_generation_prompt=True, **template_kwargs)
        local_inputs = processor(text=[rendered], images=[img], return_tensors="pt")
        input_ids = local_inputs["input_ids"]
        tok = processor.tokenizer
        image_token_id = int(tok.convert_tokens_to_ids("<|image_pad|>"))
        input_token_count = int(input_ids.shape[1])
        image_tokens = int((input_ids == image_token_id).sum())
        hashes = {
            "prompt_sha16": hashlib.sha256(rendered.encode("utf-8")).hexdigest()[:16],
            "prompt_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
            "input_ids_sha16": _sha16_tensor(input_ids),
            "pixel_values_sha16": (_sha16_tensor(local_inputs["pixel_values"])
                                   if local_inputs.get("pixel_values") is not None else None),
            "image_grid_thw_sha16": (_sha16_tensor(local_inputs["image_grid_thw"])
                                     if local_inputs.get("image_grid_thw") is not None else None),
            "mm_token_type_ids_sha16": (_sha16_tensor(local_inputs["mm_token_type_ids"])
                                        if local_inputs.get("mm_token_type_ids") is not None else None),
        }
    oai_messages = [{"role": "user", "content": [
        {"type": "image_url", "image_url": {"url": data_url}},
        {"type": "text", "text": H.H_PROMPT}]}]
    payload = {"model": "qwen3-vl-8b", "messages": oai_messages,
               "max_tokens": 2048, "temperature": 0.0, "top_p": 1.0, "n": 1,
               "stream": True, "stream_options": {"include_usage": True}}
    sess = thread_local()
    t_req0 = time.perf_counter(); first_token_t = None; chunks = []
    usage = {}; finish_reason = None; request_id = None; infra_retries = 0
    last_err = None
    for attempt in range(2):
        chunks = []; usage = {}; finish_reason = None; request_id = None; first_token_t = None
        t_req0 = time.perf_counter()
        try:
            url = server_url.rstrip("/") + "/v1/chat/completions"
            with sess.post(url, json=payload, stream=True, timeout=(15.0, 1200.0)) as resp:
                if resp.status_code >= 400:
                    detail = resp.text[:2000]
                    raise RuntimeError(f"vLLM HTTP {resp.status_code}: {detail}")
                for line in resp.iter_lines(decode_unicode=False):
                    if not line:
                        continue
                    s = line.decode("utf-8", errors="replace").strip()
                    if not s.startswith("data:"):
                        continue
                    d = s[5:].strip()
                    if d == "[DONE]":
                        break
                    try:
                        obj = json.loads(d)
                    except Exception:
                        continue
                    if obj.get("id") and request_id is None:
                        request_id = obj.get("id")
                    if obj.get("usage"):
                        usage = obj.get("usage") or usage
                    for ch in obj.get("choices") or []:
                        delta = ch.get("delta") or {}
                        piece = delta.get("content")
                        if piece:
                            if first_token_t is None:
                                first_token_t = time.perf_counter()
                            chunks.append(piece)
                        fr = ch.get("finish_reason")
                        if fr:
                            finish_reason = fr
            break
        except Exception as exc:  # infra failure only: retry once with log
            last_err = f"{type(exc).__name__}: {exc}"
            if attempt == 0:
                infra_retries += 1
                log(f"[INFRA RETRY] sid={sid} attempt=1 err={last_err}")
                time.sleep(2.0)
                continue
            raise RuntimeError(f"infra_failure sid={sid}: {last_err}")
    t_req1 = time.perf_counter()
    if first_token_t is None:
        first_token_t = t_req1
    raw_exact = "".join(chunks)
    stripped = raw_exact.strip()
    server_prompt = usage.get("prompt_tokens")
    server_comp = usage.get("completion_tokens")
    generated_tokens = int(server_comp if server_comp is not None else len(chunks))
    truncated = bool(finish_reason == "length" or (finish_reason is None and generated_tokens >= 2048))
    parsed = H.parse_h_output(raw_exact, truncated=truncated)
    elapsed = round(time.perf_counter() - t0, 4)
    req_wall = round(t_req1 - t_req0, 4)
    ttft = round(first_token_t - t_req0, 4)
    decode_s = round(max(0.0, t_req1 - first_token_t), 4)
    rec = {
        "schema": "benchmark2000_h_qwen_record_14201/1",
        "group": "H_qwen", "sample_id": sid, "batch": batch, "order": sample["order"],
        "image_rel": sample.get("image_rel"), "image_sha256": img_file_sha,
        "decoded_pixel_sha256": pixel_sha, "image_size": [int(w), int(h)],
        "prompt_version": H.PROMPT_VERSION, "prompt_sha256": H.PROMPT_SHA256,
        "prompt_sha16": H.PROMPT_SHA16, "prompt_chars": len(H.H_PROMPT),
        "chat_template_sha256": templates.get("template_sha256"),
        "chat_template_chars": templates.get("template_chars"),
        "template_supports_thinking": templates.get("supports_thinking"),
        "enable_thinking": False,
        "model_messages_audit": [{
            "role": "user", "content": [
                {"type": "image", "image_sha256": img_file_sha, "decoded_pixel_sha256": pixel_sha,
                 "width": int(w), "height": int(h), "data_url_sha256": data_url_sha,
                 "png_bytes": data_url_bytes, "images_attached": 1},
                {"type": "text", "text": H.H_PROMPT, "text_sha256": H.PROMPT_SHA256}]}],
        "system_prompt_sent": None, "history_messages": 0, "tools_available": None,
        "rendered_prompt_text": rendered,
        "input_hashes": hashes,
        "input_stats": {"input_tokens": input_token_count, "image_tokens": image_tokens,
                        "pil_images_attached": 1, "messages_count": 1,
                        "system_messages": 0, "user_messages": 1, "assistant_messages": 0},
        "request": {
            "model": "qwen3-vl-8b", "max_tokens": 2048, "temperature": 0.0,
            "top_p": 1.0, "n": 1, "stream": True,
            "server_url": server_url, "request_id": request_id,
            "usage": usage, "prompt_tokens_local": input_token_count,
            "prompt_tokens_server": server_prompt,
            "prompt_tokens_match_local": (server_prompt == input_token_count
                                           if server_prompt is not None else None),
            "finish_reason": finish_reason, "truncated": truncated,
            "generated_tokens": generated_tokens,
            "ttft_s": ttft, "decode_s": decode_s, "request_wall_s": req_wall,
            "elapsed_s": elapsed, "images_attached": 1,
            "started_at": start_iso, "finished_at": H.ts(),
            "attempts": 1, "infra_retries": infra_retries,
        },
        "output_raw": raw_exact, "output_text_stripped": stripped,
        "raw_chars": len(raw_exact), "generated_tokens": generated_tokens,
        "input_tokens": input_token_count,
        "parsed": parsed,
        "formal_overall": parsed.get("formal_overall"),
        "formal_local": parsed.get("formal_local"),
        "raw_overall": parsed.get("raw_overall"),
        "raw_local": parsed.get("raw_local"),
        "formal_accepted": parsed.get("formal_accepted"),
        "formal_status": parsed.get("formal_status"),
        "system_failure": not parsed.get("formal_accepted"),
        "failure_type": parsed.get("failure_type"),
        "parse_status": parsed.get("parse_status"),
        "label_conflict": parsed.get("label_conflict"),
        "report": parsed.get("report"),
        "elapsed_s": elapsed,
        "trace_path": str((H.batch_dir(batch) / "traces" / f"{sid}.json").relative_to(H.ROOT)),
        "attempt": 1, "infra_retries": infra_retries,
    }
    td = H.batch_dir(batch) / "traces"; td.mkdir(parents=True, exist_ok=True)
    H.jwrite(td / f"{sid}.json", rec)
    return rec


def load_existing(batch: int):
    d = H.batch_dir(batch)
    rows = []
    if (d / "records.json").exists():
        x = H.jload(d / "records.json", None)
        if isinstance(x, list):
            rows = x
    if not rows:
        rows = H._read_jsonl(d / "records.jsonl")
    out = {}
    for r in rows:
        if isinstance(r, dict) and r.get("sample_id"):
            out[r["sample_id"]] = r
    return out


def run_batch(batch: int, server_url: str, processor, proc_lock, thread_local, templates, gpu_mon):
    payload = H.jload(H.batch_manifest_path(batch))
    samples = payload["samples"]
    d = H.batch_dir(batch); d.mkdir(parents=True, exist_ok=True)
    (d / "traces").mkdir(exist_ok=True)
    existing = load_existing(batch)
    pending = [s for s in samples if s["sample_id"] not in existing]
    if not pending:
        recs = [existing[s["sample_id"]] for s in samples if s["sample_id"] in existing]
        if not (d / "batch_done.json").exists():
            H.jwrite(d / "batch_done.json", {"group": "H_qwen", "batch": batch,
                     "n_records": len(recs), "n_requested": len(samples),
                     "done": len(recs) == 20, "n_new_inferred": 0, "n_reused": len(recs),
                     "finished_at": H.ts(), "resumed_complete": True})
        return {"batch": batch, "n_records": len(recs), "n_new": 0, "n_reused": len(recs),
                "skipped": True, "wall_s": 0.0, "complete": len(recs) == 20}
    batch_start_t = time.time(); t0 = time.perf_counter()
    new_records = []; failures = []
    write_lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {pool.submit(process_one, s, batch, server_url, processor, proc_lock,
                            thread_local, templates): s for s in pending}
        for fut in as_completed(futs):
            s = futs[fut]; sid = s["sample_id"]
            try:
                rec = fut.result()
            except Exception as exc:  # infrastructure failure
                failures.append({"sample_id": sid, "error": str(exc), "timestamp": H.ts()})
                log(f"[H b{batch:03d}] INFRA_FAIL {sid}: {exc}")
                with write_lock:
                    with (d / "failures.jsonl").open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps(failures[-1], ensure_ascii=False) + "\n")
                continue
            with write_lock:
                new_records.append(rec); existing[sid] = rec
                with (d / "records.jsonl").open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            p = rec["parsed"]
            print(f"[H b{batch:03d}] {sid} formal={rec['formal_overall']}/{rec['formal_local']} "
                  f"raw={rec['raw_overall']}/{rec['raw_local']} status={p.get('parse_status')} "
                  f"tok_in/out={rec['input_tokens']}/{rec['generated_tokens']} elapsed={rec['elapsed_s']}s",
                  flush=True)
    recs = [existing[s["sample_id"]] for s in samples if s["sample_id"] in existing]
    H.jwrite(d / "records.json", recs)
    with (d / "records.jsonl").open("w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    H.jwrite(d / "failures.json", failures)
    wall = round(time.perf_counter() - t0, 3)
    gs = gpu_mon.summary(batch_start_t)
    H.jwrite(d / "gpu_summary.json", gs)
    H.jwrite(d / "run_meta.json", {
        "schema": "benchmark2000_h_run_meta_14201/1", "group": "H_qwen", "batch": batch,
        "batch_wall_s": wall, "n_requested": 20, "n_records": len(recs),
        "n_new_inferred": len(new_records), "n_reused": len(recs) - len(new_records),
        "n_failed": len(failures), "prompt_version": H.PROMPT_VERSION,
        "prompt_sha256": H.PROMPT_SHA256, "server_url": server_url,
        "chat_template_sha256": templates.get("template_sha256"),
        "model_id": H.MODEL_ID, "model_revision": H.MODEL_REVISION,
        "vllm_version": "0.35.0", "concurrency": 4, "max_new_tokens": 2048,
        "max_model_len": 65536, "prefix_caching": True, "batch_invariant": True,
        "gpu_summary": gs, "started_at": H.ts(), "finished_at": H.ts()})
    complete = len(recs) == 20 and not failures
    if complete:
        H.jwrite(d / "batch_done.json", {"group": "H_qwen", "batch": batch,
                 "n_records": len(recs), "n_requested": 20, "done": True,
                 "n_new_inferred": len(new_records), "n_reused": len(recs) - len(new_records),
                 "finished_at": H.ts()})
    return {"batch": batch, "n_records": len(recs), "n_new": len(new_records),
            "n_reused": len(recs) - len(new_records), "skipped": False,
            "wall_s": wall, "failures": len(failures), "complete": complete}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--batches", default="")
    ap.add_argument("--checkpoint-every", type=int, default=10)
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-commit", action="store_true")
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--keep-server", action="store_true")
    args = ap.parse_args()
    H.ensure_dirs()
    batches = ([int(x) for x in args.batches.split(",") if x.strip()]
               if args.batches else list(range(args.batch_start, args.batch_end + 1)))
    state = H.jload(H.EXP / "state.json", {}) or {}
    state.update({"status": "running", "started_at": state.get("started_at") or H.ts(),
                  "current_batch": batches[0], "paused_reason": None, "updated_at": H.ts()})
    H.jwrite(H.EXP / "state.json", state)
    (H.EXP / "PAUSED_REASON.txt").unlink(missing_ok=True)
    update_every = args.checkpoint_every
    # verify protocol/inputs unchanged before run
    proto = H.jload(H.CONFIG / "protocol_h.json", {}) or {}
    if proto.get("prompt_sha256") != H.PROMPT_SHA256:
        return pause("prompt_sha_drift", batches[0])
    prep = H.jload(H.CONFIG / "prepare_audit.json", {}) or {}
    if not prep.get("ok"):
        return pause("prepare_audit_not_ok", batches[0])
    issues = check_env(8.0)
    if issues:
        return pause("; ".join(issues), batches[0])
    server_url, sinfo = ensure_server()
    # load processor once (same class/settings as G deep runner)
    from transformers import Qwen3VLProcessor
    t0 = time.perf_counter()
    processor = Qwen3VLProcessor.from_pretrained(H.MODEL_ID, revision=H.MODEL_REVISION,
                                                 local_files_only=True)
    template = (getattr(processor, "chat_template", None)
                or getattr(getattr(processor, "tokenizer", None), "chat_template", "") or "")
    templates = {"template_sha256": hashlib.sha256(template.encode("utf-8")).hexdigest(),
                 "template_chars": len(template),
                 "supports_thinking": "enable_thinking" in template}
    log(f"processor loaded in {round(time.perf_counter()-t0,2)}s; template_sha16={templates['template_sha256'][:16]} supports_thinking={templates['supports_thinking']}")
    proc_lock = threading.Lock()
    tls = threading.local()
    def thread_local():
        if not hasattr(tls, "sess"):
            tls.sess = requests.Session()
        return tls.sess
    gpu_mon = GpuMon()
    try:
        H.update_progress(current_batch=batches[0], status="running", event="run_start",
                          extra={"batches": batches, "server_url": server_url})
        for i, batch in enumerate(batches):
            issues = check_env(8.0)
            if issues:
                return pause("; ".join(issues), batch)
            if not server_healthy(server_url):
                return pause(f"vLLM server unhealthy before batch{batch}", batch)
            H.update_progress(current_batch=batch, status="running", event="batch_start",
                              extra={"batch": batch})
            meta = run_batch(batch, server_url, processor, proc_lock, thread_local, templates, gpu_mon)
            H.update_progress(current_batch=batch, status="running",
                              event="batch_done" if meta["complete"] else "batch_incomplete",
                              extra=meta)
            log(f"H batch{batch:03d} " + json.dumps(meta, ensure_ascii=False))
            if not meta["complete"]:
                # infra failure(s): preserve scene, stop and report; resume will retry pending only
                return pause(f"H batch{batch:03d} incomplete failures={meta.get('failures')}", batch)
            if batch % update_every == 0:
                snap_dir = H.ANALYSIS / "progress_snapshots"; snap_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(H.EXP / "progress.json", snap_dir / f"H_qwen_batch{batch:03d}.json")
                if not args.no_commit:
                    git_commit_push(f"chore(plan-14.201): H_qwen checkpoint batch{batch:03d}",
                                    allow_push=not args.no_push)
        complete_all = all(
            (H.jload(H.batch_dir(b).__str__() + "/batch_done.json", {}) or {}).get("done")
            for b in range(1, 101))
    finally:
        gpu_mon.stop()
    if complete_all:
        H.update_progress(current_batch=100, status="running", event="all_batches_complete")
        log("all 100 H batches complete")
        if not args.keep_server:
            stop_server()
        if args.finalize:
            for script in ("analyze_benchmark2000_h_14201.py", "render_benchmark2000_h_reports.py",
                           "build_h_workbench_14201.py"):
                sp = H.ROOT / "scripts" / script
                if sp.exists():
                    log(f"final step start {script}")
                    rc = subprocess.call([sys.executable, str(sp)], cwd=str(H.ROOT))
                    log(f"final step {script} rc={rc}")
                else:
                    log(f"final step {script} missing")
            H.update_progress(current_batch=100, status="completed", event="all_complete_finalized")
            if not args.no_commit:
                git_commit_push("feat(plan-14.201): H bare-Qwen 2000 complete + eight-group analysis/report",
                                allow_push=not args.no_push)
        else:
            H.update_progress(current_batch=100, status="completed", event="all_batches_complete")
    else:
        H.update_progress(current_batch=batches[-1], status="running", event="requested_batches_complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
