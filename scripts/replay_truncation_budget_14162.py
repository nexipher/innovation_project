#!/usr/bin/env python3
"""§14.162 fixed-input truncation budget replay (diagnostic only).

Representative failed calls from §14.161 A/B/C are reconstructed exactly
(prompt_sha256 verified) and replayed alone on the originating backend at
max_new_tokens=2048 (original budget) and 4096.  Does NOT change defaults.

Usage (separate processes keep peak GPU memory to one backend):
  python scripts/replay_truncation_budget_14162.py --mode transformers
  python scripts/replay_truncation_budget_14162.py --mode vllm
  python scripts/replay_truncation_budget_14162.py --mode merge
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from replay_14162_common import (  # noqa: E402
    CALL_TAG_RE, ROOT as COMMON_ROOT, expected_prompt_sha, reconstruct_messages,
    render_prompt, sha16, to_openai_messages,
)
from utils.parser import Parser  # noqa: E402
from audit_truncation_14162 import _repeat_metrics  # noqa: E402

BASE_14161 = ROOT / "sft_data/inference_acceleration_14161_20261220"
EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
OUT = EXP / "analysis/replays/truncation"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14160/bin/vllm"

CASES = [
    {"case_id": "A_eb70_post_probe_turn2", "sample_prefix": "genimage__Real__eb70b946",
     "dirs": ["A_serial/batch1", "A_serial/batch2"], "turn": 2, "attempt": 0,
     "origin_backend": "transformers", "stage_note": "post_tool_analysis after PROBE; loop then retry verdict triggers LAST CHECK"},
    {"case_id": "A_eb016orig_post_trufor_turn3", "sample_prefix": "eb_gen_016_letter_style_real__original",
     "dirs": ["A_serial/batch1", "A_serial/batch2"], "turn": 3, "attempt": 0,
     "origin_backend": "transformers", "stage_note": "post_tool_analysis after TruFor; watermark loop"},
    {"case_id": "B_67476edited_LASTCHECK_turn3", "sample_prefix": "autosplice__67476__edited",
     "dirs": ["B_vllm_c4/batch1", "B_vllm_c4/batch2"], "turn": 3, "attempt": 0,
     "origin_backend": "vllm", "stage_note": "LAST_CHECK response; repetitive paragraph loop"},
    {"case_id": "B_51724edited_LASTCHECK_turn4", "sample_prefix": "autosplice__51724__edited",
     "dirs": ["B_vllm_c4/batch1", "B_vllm_c4/batch2"], "turn": 4, "attempt": 0,
     "origin_backend": "vllm", "stage_note": "LAST_CHECK response; repeated candidate explanation loop"},
    {"case_id": "C_eb016edited_post_probe_turn2", "sample_prefix": "eb_gen_016_letter_style_real__edited",
     "dirs": ["C_vllm_c6/batch1", "C_vllm_c6/batch2"], "turn": 2, "attempt": 0,
     "origin_backend": "vllm", "stage_note": "post_tool_analysis; same turn truncated twice before valid retry"},
]


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _load_case_input(case):
    rec = None
    for rel in case["dirs"]:
        for r in json.loads((ROOT / "sft_data/inference_acceleration_14161_20261220" / rel / "records.json").read_text()):
            if r["sample_id"].startswith(case["sample_prefix"]):
                rec = r
                break
        if rec:
            break
    assert rec is not None, case
    tp = Path(rec["trace_path"])
    if not tp.is_absolute():
        tp = ROOT / tp
    trace = json.loads(tp.read_text(encoding="utf-8"))
    mc = [x for x in trace["metadata"]["model_calls"]
          if x["turn"] == case["turn"] and x["attempt"] == case["attempt"]]
    assert mc, f"model call missing {case['case_id']}"
    orig_mc = mc[0]
    return rec, trace, str(tp), orig_mc


def _parse_result(raw: str, proto: str):
    valid = None
    err = None
    try:
        valid, err = Parser.validate_tag_structure(raw, protocol_mode=proto or "normal")
    except Exception as exc:  # noqa: BLE001
        err = f"validate_error:{type(exc).__name__}:{exc}"
    verdict = None
    try:
        verdict = Parser.parse_verdict(raw)
    except Exception:  # noqa: BLE001
        pass
    calls = CALL_TAG_RE.findall(raw)
    closed_calls = []
    for m in __import__("re").finditer(r"<call_([a-zA-Z0-9_]+)>\s*</call_\1>", raw):
        closed_calls.append(m.group(1))
    return {
        "valid_tag_structure": valid, "format_error": err,
        "verdict": verdict,
        "calls_tagged": calls, "calls_closed": sorted(set(closed_calls)),
        "has_closed_verdict_tag": "</verdict>" in raw,
        "repeat": _repeat_metrics(raw),
    }


def _compare_to_original(raw: str, orig: str):
    if raw == orig:
        return {"exact_equal": True, "common_prefix_chars": len(raw),
                "common_prefix_ratio": 1.0, "same_length": True}
    n = min(len(raw), len(orig))
    i = 0
    while i < n and raw[i] == orig[i]:
        i += 1
    return {
        "exact_equal": False, "common_prefix_chars": i,
        "common_prefix_ratio": round(i / max(1, max(len(raw), len(orig))), 4),
        "same_length": len(raw) == len(orig),
        "replay_len": len(raw), "original_len": len(orig),
        "first_diff_char": i,
    }


def run_transformers(outdir: Path):
    import torch
    from transformers import Qwen3VLForConditionalGeneration, Qwen3VLProcessor
    from mllm.message_builder import collect_images
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    results = {}
    raw_dir = outdir / "raw_outputs"
    raw_dir.mkdir(parents=True, exist_ok=True)
    print("[T] loading processor/model ...", flush=True)
    t0 = time.perf_counter()
    proc = Qwen3VLProcessor.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        MODEL_ID, revision=REVISION, dtype=torch.bfloat16,
        device_map="auto", local_files_only=True)
    model.eval()
    load_s = round(time.perf_counter() - t0, 3)
    print(f"[T] loaded in {load_s}s", flush=True)
    for case in CASES:
        if case["origin_backend"] != "transformers":
            continue
        rec, trace, tp, mc = _load_case_input(case)
        msgs = reconstruct_messages(trace, case["turn"], case["attempt"])
        text = render_prompt(proc, msgs)
        h = sha16(text)
        exp = expected_prompt_sha(trace, case["turn"], case["attempt"])
        assert h == exp, f"prompt hash mismatch {case['case_id']}: {h} != {exp}"
        images = collect_images(msgs)
        inputs = proc(text=[text], images=images if images else None,
                      return_tensors="pt").to("cuda")
        prompt_ids = int(inputs["input_ids"].shape[1])
        orig_raw = mc.get("raw_output") or ""
        orig_gs = mc.get("generation_stats") or {}
        c_res = {
            "case_id": case["case_id"], "sample_id": rec["sample_id"],
            "backend": "transformers", "stage_note": case["stage_note"],
            "turn": case["turn"], "attempt": case["attempt"],
            "trace_path": tp, "prompt_sha16": h, "prompt_matches_original": h == exp,
            "input_tokens": prompt_ids,
            "image_tokens": int((inputs["input_ids"] == getattr(model.config, "image_token_id", -1)).sum()),
            "images_attached": len(images),
            "original": {
                "raw_output": orig_raw, "generation_stats": orig_gs,
                "format_error": mc.get("format_error"),
                "parse": _parse_result(orig_raw, mc.get("protocol_mode")),
            },
            "replays": {},
        }
        for budget in (2048, 4096):
            torch.cuda.synchronize()
            started = time.perf_counter()
            with torch.no_grad():
                generated = model.generate(
                    **inputs, max_new_tokens=budget, do_sample=False,
                    pad_token_id=getattr(proc.tokenizer, "pad_token_id", None))
            torch.cuda.synchronize()
            elapsed = round(time.perf_counter() - started, 3)
            gen_ids = generated[0, prompt_ids:]
            gen_n = int(gen_ids.shape[0])
            eos = getattr(getattr(model, "generation_config", None), "eos_token_id", None)
            eos_ids = set(eos if isinstance(eos, (list, tuple)) else [eos])
            last_token = int(gen_ids[-1]) if gen_n else None
            truncated = bool(gen_n >= budget and last_token not in eos_ids)
            raw = proc.decode(gen_ids, skip_special_tokens=True).strip()
            (raw_dir / f"{case['case_id']}_{budget}.txt").write_text(raw, encoding="utf-8")
            c_res["replays"][str(budget)] = {
                "budget": budget, "generated_tokens": gen_n,
                "last_token": last_token, "eos_ids": sorted(int(x) for x in eos_ids if x is not None),
                "truncated": truncated, "finish_reason": "length" if truncated else "eos/stop",
                "elapsed_s": elapsed, "raw_chars": len(raw),
                "raw_output": raw,
                "parse": _parse_result(raw, mc.get("protocol_mode")),
                "vs_original": _compare_to_original(raw, orig_raw),
                "vs_2048": (None if budget == 2048 else
                            _compare_to_original(raw, c_res["replays"]["2048"]["raw_output"])),
            }
            print(f"[T] {case['case_id']} budget={budget} tokens={gen_n} trunc={truncated} "
                  f"valid={c_res['replays'][str(budget)]['parse']['valid_tag_structure']} "
                  f"exact_orig={c_res['replays'][str(budget)]['vs_original']['exact_equal']} "
                  f"elapsed={elapsed}s", flush=True)
        results[case["case_id"]] = c_res
    _write(outdir / "raw_transformers.json", {
        "schema": "inference_accel_162_trunc_replay_transformers/1",
        "generated_at": _now(), "model_load_s": load_s, "cases": results,
    })
    print("[T] wrote raw_transformers.json", flush=True)


def run_vllm(outdir: Path):
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    import requests
    from transformers import Qwen3VLProcessor
    from scripts.run_vllm_14160 import (  # noqa: E402
        DEFAULT_MODEL_ID, DEFAULT_REVISION, DEFAULT_VLLM_BIN,
        parse_server_log_info, start_vllm_server, stop_server,
    )
    results = {}
    raw_dir = outdir / "raw_outputs"
    raw_dir.mkdir(parents=True, exist_ok=True)
    proc = Qwen3VLProcessor.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
    ns = SimpleNamespace(
        vllm_bin=VLLM_BIN, model_id=DEFAULT_MODEL_ID, model_revision=DEFAULT_REVISION,
        served_model_name="qwen3-vl-8b", port=0, max_model_len=65536,
        gpu_memory_utilization=0.78, max_num_seqs=4,
        max_num_batched_tokens=8192, limit_images=16,
        mm_processor_cache_gb=4.0, enable_prefix_caching=True,
        enforce_eager=False, kv_cache_dtype="auto", server_extra_args=[],
        concurrency=1, cuda_visible_devices="0", startup_timeout_s=600.0, seed=0)
    server_dir = outdir / "server"
    server_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    base_url, proc_srv, log_path, server_cmd = start_vllm_server(ns, server_dir)
    cold_s = round(time.perf_counter() - t0, 3)
    print(f"[V] server ready {base_url} cold={cold_s}s", flush=True)
    try:
        for case in CASES:
            if case["origin_backend"] != "vllm":
                continue
            rec, trace, tp, mc = _load_case_input(case)
            msgs = reconstruct_messages(trace, case["turn"], case["attempt"])
            text = render_prompt(proc, msgs)
            h = sha16(text)
            exp = expected_prompt_sha(trace, case["turn"], case["attempt"])
            assert h == exp, f"prompt hash mismatch {case['case_id']}: {h} != {exp}"
            oai = to_openai_messages(msgs)
            orig_raw = mc.get("raw_output") or ""
            orig_gs = mc.get("generation_stats") or {}
            local_inputs = proc(text=[text], images=None, return_tensors="pt") if False else None
            c_res = {
                "case_id": case["case_id"], "sample_id": rec["sample_id"],
                "backend": "vllm", "stage_note": case["stage_note"],
                "turn": case["turn"], "attempt": case["attempt"],
                "trace_path": tp, "prompt_sha16": h,
                "prompt_matches_original": h == exp,
                "original": {
                    "raw_output": orig_raw, "generation_stats": orig_gs,
                    "format_error": mc.get("format_error"),
                    "parse": _parse_result(orig_raw, mc.get("protocol_mode")),
                },
                "replays": {},
            }
            for budget in (2048, 4096):
                payload = {
                    "model": "qwen3-vl-8b", "messages": oai,
                    "max_tokens": budget, "temperature": 0.0, "top_p": 1.0,
                    "n": 1, "stream": False,
                }
                started = time.perf_counter()
                resp = requests.post(base_url.rstrip("/") + "/v1/chat/completions",
                                     json=payload, timeout=1800)
                elapsed = round(time.perf_counter() - started, 3)
                if resp.status_code >= 400:
                    raise RuntimeError(f"vLLM HTTP {resp.status_code}: {resp.text[:2000]}")
                obj = resp.json()
                ch = (obj.get("choices") or [{}])[0]
                usage = obj.get("usage") or {}
                raw = (ch.get("message") or {}).get("content") or ""
                raw = raw.strip()
                gen_n = usage.get("completion_tokens")
                finish = ch.get("finish_reason")
                truncated = bool(finish == "length")
                (raw_dir / f"{case['case_id']}_{budget}.txt").write_text(raw, encoding="utf-8")
                c_res["replays"][str(budget)] = {
                    "budget": budget, "generated_tokens": gen_n,
                    "prompt_tokens_server": usage.get("prompt_tokens"),
                    "finish_reason": finish, "truncated": truncated,
                    "elapsed_s": elapsed, "raw_chars": len(raw),
                    "raw_output": raw,
                    "parse": _parse_result(raw, mc.get("protocol_mode")),
                    "vs_original": _compare_to_original(raw, orig_raw),
                    "vs_2048": (None if budget == 2048 else
                                _compare_to_original(raw, c_res["replays"]["2048"]["raw_output"])),
                }
                print(f"[V] {case['case_id']} budget={budget} tokens={gen_n} finish={finish} "
                      f"valid={c_res['replays'][str(budget)]['parse']['valid_tag_structure']} "
                      f"exact_orig={c_res['replays'][str(budget)]['vs_original']['exact_equal']} "
                      f"elapsed={elapsed}s", flush=True)
            results[case["case_id"]] = c_res
        _write(outdir / "raw_vllm.json", {
            "schema": "inference_accel_162_trunc_replay_vllm/1",
            "generated_at": _now(), "cold_start_s": cold_s,
            "server_url": base_url, "server_cmd": server_cmd,
            "server_log_info": parse_server_log_info(log_path),
            "cases": results,
        })
        print("[V] wrote raw_vllm.json", flush=True)
    finally:
        stop_server(proc_srv)


def _fmt_parse(p):
    v = p.get("verdict") or {}
    acts = []
    if v.get("verdict"):
        acts.append(f"verdict {v.get('verdict')}/{v.get('local_manipulation')}")
    if p.get("calls_closed"):
        acts.append("calls=" + "|".join(p.get("calls_closed")))
    if not acts and p.get("calls_tagged"):
        acts.append("unclosed/tagged calls=" + "|".join(p.get("calls_tagged")))
    return "; ".join(acts) or "no-action"


def merge(outdir: Path):
    raw_t = json.loads((outdir / "raw_transformers.json").read_text()) if (outdir / "raw_transformers.json").exists() else {"cases": {}}
    raw_v = json.loads((outdir / "raw_vllm.json").read_text()) if (outdir / "raw_vllm.json").exists() else {"cases": {}}
    cases = {**raw_t.get("cases", {}), **raw_v.get("cases", {})}
    summary = {
        "schema": "inference_accel_162_trunc_budget_replay/1",
        "generated_at": _now(),
        "note": "Fixed failed-call input reconstructed from trace (prompt_sha256 verified), replayed alone on originating backend at 2048 vs 4096; diagnostic only, default budgets unchanged.",
        "cases": cases,
    }
    _write(outdir / "budget_replay.json", summary)
    lines = [
        "# §14.162 截断样本固定输入 2048 vs 4096 预算回放", "",
        "诊断用途，未改变默认预算（调查调用 max_new_tokens=2048；synthesis=1024）。",
        "原始失败调用输入由 trace 对话+证据原图重建，prompt_sha256 均与原记录一致。", "",
        "| case | backend | stage | budget | tokens | finish/trunc | valid structure | action | raw chars | vs original | vs 2048 | elapsed |",
        "|---|---|---|---:|---:|---|---|---|---:|---|---|---:|",
    ]
    for cid, c in cases.items():
        for b in ("2048", "4096"):
            r = c["replays"][b]
            vo = r["vs_original"]
            v2048 = r.get("vs_2048")
            lines.append(
                f"| {cid} | {c['backend']} | {c['stage_note']} | {b} | {r.get('generated_tokens')} | "
                f"{r.get('finish_reason')}/{r.get('truncated')} | "
                f"{r['parse'].get('valid_tag_structure')} | {_fmt_parse(r['parse'])} | "
                f"{r.get('raw_chars')} | exact={vo.get('exact_equal')},prefix={vo.get('common_prefix_chars')} | "
                f"{('exact=' + str(v2048.get('exact_equal')) + ',prefix=' + str(v2048.get('common_prefix_chars'))) if v2048 else '-'} | "
                f"{r.get('elapsed_s')}s |")
    lines += ["", "## 每例结论摘要", ""]
    for cid, c in cases.items():
        r2048 = c["replays"]["2048"]
        r4096 = c["replays"]["4096"]
        lines.append(
            f"- **{cid}**（{c['backend']}，{c['stage_note']}）："
            f"原调用 {c['original']['generation_stats'].get('generated_tokens')} tokens/"
            f"truncated={c['original']['generation_stats'].get('truncated')}。"
            f"2048 回放 tokens={r2048.get('generated_tokens')}, trunc={r2048.get('truncated')}, "
            f"valid={r2048['parse'].get('valid_tag_structure')}, action={_fmt_parse(r2048['parse'])}, "
            f"与原输出 exact={r2048['vs_original'].get('exact_equal')}。"
            f"4096 回放 tokens={r4096.get('generated_tokens')}, trunc={r4096.get('truncated')}, "
            f"valid={r4096['parse'].get('valid_tag_structure')}, action={_fmt_parse(r4096['parse'])}, "
            f"退化循环={r4096['parse']['repeat'].get('degenerate_loop_evidence')}, "
            f"与2048 前缀一致={r4096['vs_2048'].get('common_prefix_chars')} chars。")
    (outdir / "budget_replay_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[merge] wrote {outdir / 'budget_replay.json'} and report")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("transformers", "vllm", "merge"), required=True)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    outdir = args.out.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    if args.mode == "transformers":
        run_transformers(outdir)
    elif args.mode == "vllm":
        run_vllm(outdir)
    else:
        merge(outdir)


if __name__ == "__main__":
    main()
