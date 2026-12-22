#!/usr/bin/env python3
"""§14.162 fixed-prefix divergence replay with next-token logprobs.

For representative call0 divergences between A (Transformers) and B (vLLM c4),
reconstruct the exact prompt, locate the first differing token, then evaluate:
  * prompt-only next-token distribution (top-20 logprobs) in Transformers and vLLM;
  * fixed-prefix continuation after the shared token prefix up to divergence;
  * candidate-token logprob gap / top1-top2 gap (near decision boundary);
  * short greedy continuation branch match to the original A/B output.

Usage:
  python scripts/replay_divergence_14162.py --mode plan
  python scripts/replay_divergence_14162.py --mode transformers
  python scripts/replay_divergence_14162.py --mode vllm
  python scripts/replay_divergence_14162.py --mode merge
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from replay_14162_common import (  # noqa: E402
    expected_prompt_sha, parse_vllm_logprob_response, reconstruct_messages,
    render_prompt, sha16, to_openai_messages,
)

EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
OUT = EXP / "analysis/replays/divergence"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14160/bin/vllm"

CASES = [
    {"case_id": "autosplice41587_edited", "sample_prefix": "autosplice__41587__edited",
     "note": "user focus; A correct Fake/Tampered vs B Real/Uncertain; strong c1 ignored"},
    {"case_id": "eb026_bird_edited", "sample_prefix": "eb_gen_026_bird__edited",
     "note": "user focus; A/C Tampered vs B Not tampered; same evidence"},
    {"case_id": "eb081_ostrich_edited", "sample_prefix": "eb_gen_081_ostrich__edited",
     "note": "user focus; A Tampered vs B/C Uncertain"},
    {"case_id": "autosplice55762_edited", "sample_prefix": "autosplice__55762__edited",
     "note": "long shared prefix (166 tokens); B local Tampered but bbox IoU 0.0409"},
    {"case_id": "autosplice67476_edited", "sample_prefix": "autosplice__67476__edited",
     "note": "user focus; A/C Fake/Not tampered vs B PIM Fake/Uncertain"},
]


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _load_pair(case):
    base = ROOT / "sft_data/inference_acceleration_14161_20261220"
    a = None
    for rel in ("A_serial/batch1", "A_serial/batch2"):
        for r in json.loads((base / rel / "records.json").read_text()):
            if r["sample_id"] == case["sample_prefix"] or r["sample_id"].startswith(case["sample_prefix"]):
                a = r
                break
        if a:
            break
    b = None
    for rel in ("B_vllm_c4/batch1", "B_vllm_c4/batch2"):
        for r in json.loads((base / rel / "records.json").read_text()):
            if r["sample_id"] == case["sample_prefix"] or r["sample_id"].startswith(case["sample_prefix"]):
                b = r
                break
        if b:
            break
    assert a is not None and b is not None, case
    ta_path = Path(a["trace_path"]) if Path(a["trace_path"]).is_absolute() else ROOT / a["trace_path"]
    tb_path = Path(b["trace_path"]) if Path(b["trace_path"]).is_absolute() else ROOT / b["trace_path"]
    return a, b, json.loads(ta_path.read_text()), json.loads(tb_path.read_text()), str(ta_path), str(tb_path)


def _load_plan_cases(plan_path: Path):
    return json.loads(plan_path.read_text())["cases"]


def mode_plan(outdir: Path):
    from transformers import Qwen3VLProcessor
    proc = Qwen3VLProcessor.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
    tok = proc.tokenizer
    cases_out = []
    for case in CASES:
        a, b, ta, tb, ta_path, tb_path = _load_pair(case)
        ma = ta["metadata"]["model_calls"][0]
        mb = tb["metadata"]["model_calls"][0]
        msgs_a = reconstruct_messages(ta, 1, 0)
        msgs_b = reconstruct_messages(tb, 1, 0)
        pa = render_prompt(proc, msgs_a)
        pb = render_prompt(proc, msgs_b)
        assert sha16(pa) == ma["prompt_sha256"], (case["case_id"], "A prompt mismatch")
        assert sha16(pb) == mb["prompt_sha256"], (case["case_id"], "B prompt mismatch")
        assert pa == pb, (case["case_id"], "A/B prompts differ")
        ra = ma.get("raw_output") or ""
        rb = mb.get("raw_output") or ""
        assert ra != rb, case["case_id"]
        ids_a = tok(ra, add_special_tokens=False).input_ids
        ids_b = tok(rb, add_special_tokens=False).input_ids
        k = 0
        while k < min(len(ids_a), len(ids_b)) and ids_a[k] == ids_b[k]:
            k += 1
        pref_ids = ids_a[:k]
        prefix_text = tok.decode(pref_ids, skip_special_tokens=True)
        re_ids = tok(prefix_text, add_special_tokens=False).input_ids
        if re_ids != pref_ids:
            # fall back to common character prefix if detokenize/re-encode differs
            pos = next((i for i, (x, y) in enumerate(zip(ra, rb)) if x != y),
                       min(len(ra), len(rb)))
            prefix_text = ra[:pos]
            pref_ids = tok(prefix_text, add_special_tokens=False).input_ids
            k = len(pref_ids)
        tok_a = ids_a[k] if k < len(ids_a) else None
        tok_b = ids_b[k] if k < len(ids_b) else None
        cases_out.append({
            "case_id": case["case_id"], "sample_id": a["sample_id"], "note": case["note"],
            "a_trace": ta_path, "b_trace": tb_path,
            "a_dir": str(Path(ta_path).parent.parent),
            "b_dir": str(Path(tb_path).parent.parent),
            "prompt_sha16": ma["prompt_sha256"],
            "prompt_tokens_local": None,
            "raw_a": ra, "raw_b": rb,
            "tokens_a_prefix_ids": pref_ids,
            "common_prefix_tokens": k,
            "common_prefix_chars": len(prefix_text),
            "prefix_text": prefix_text,
            "prefix_sha16": sha16(prefix_text),
            "token_a": {"id": tok_a, "text": tok.decode([tok_a], skip_special_tokens=True) if tok_a is not None else None},
            "token_b": {"id": tok_b, "text": tok.decode([tok_b], skip_special_tokens=True) if tok_b is not None else None},
            "raw_a_token_count": len(ids_a), "raw_b_token_count": len(ids_b),
        })
        print(f"[plan] {case['case_id']} prefix_tokens={k} tokA={cases_out[-1]['token_a']} tokB={cases_out[-1]['token_b']}", flush=True)
    _write(outdir / "cases_plan.json", {
        "schema": "inference_accel_162_divergence_plan/1",
        "generated_at": _now(), "cases": cases_out,
    })


def _top_metrics_from_logprobs(top_items, token_a_id, token_b_id):
    """top_items: [{token_id, logprob, text?}] sorted or unsorted."""
    items = [x for x in top_items if x.get("logprob") is not None]
    items.sort(key=lambda x: -float(x["logprob"]))
    def find(tid):
        for rank, x in enumerate(items, 1):
            if x.get("token_id") == tid:
                lp = float(x["logprob"])
                return {"present": True, "rank": rank, "logprob": lp,
                        "prob": math.exp(lp)}
        return {"present": False, "rank": None, "logprob": None, "prob": None}
    top1 = items[0] if items else None
    top2 = items[1] if len(items) > 1 else None
    gap = None
    prob_gap = None
    if top1 and top2:
        gap = round(float(top1["logprob"]) - float(top2["logprob"]), 6)
        prob_gap = round(math.exp(float(top1["logprob"])) - math.exp(float(top2["logprob"])), 6)
    fa, fb = find(token_a_id), find(token_b_id)
    margin = None
    if fa["logprob"] is not None and fb["logprob"] is not None:
        margin = round(fa["logprob"] - fb["logprob"], 6)
    return {
        "top": items[:20],
        "top1": top1, "top2": top2,
        "top1_top2_logprob_gap": gap,
        "top1_top2_prob_gap": prob_gap,
        "top1_prob": round(math.exp(float(top1["logprob"])), 6) if top1 else None,
        "near_boundary_gap_lt_0.5nat": (gap is not None and gap < 0.5),
        "token_a": fa, "token_b": fb,
        "token_a_minus_b_logprob_margin": margin,
        "top1_is_token_a": bool(top1 and top1.get("token_id") == token_a_id),
        "top1_is_token_b": bool(top1 and top1.get("token_id") == token_b_id),
    }


def _branch_match(continuation: str, raw: str, prefix_text: str):
    suffix = raw[len(prefix_text):]
    c = (continuation or "").strip()
    s = suffix
    if not c or not s:
        return {"match_prefix_chars": 0, "startswith_suffix": False}
    n = min(len(c), len(s))
    i = 0
    while i < n and c[i] == s[i]:
        i += 1
    return {"match_prefix_chars": i, "startswith_suffix": c.startswith(s),
            "suffix_prefix": s[:80], "generated_prefix": c[:80]}


def mode_transformers(outdir: Path):
    import torch
    from transformers import Qwen3VLForConditionalGeneration, Qwen3VLProcessor
    from mllm.message_builder import collect_images
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    plan = _load_plan_cases(outdir / "cases_plan.json")
    proc = Qwen3VLProcessor.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
    t0 = time.perf_counter()
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        MODEL_ID, revision=REVISION, dtype=torch.bfloat16, device_map="auto",
        local_files_only=True)
    model.eval()
    load_s = round(time.perf_counter() - t0, 3)
    tok = proc.tokenizer
    results = {}
    for pc in plan:
        ta = json.loads(Path(pc["a_trace"]).read_text())
        msgs = reconstruct_messages(ta, 1, 0)
        prompt = render_prompt(proc, msgs)
        assert sha16(prompt) == pc["prompt_sha16"]
        images = collect_images(msgs)
        prefix_text = pc["prefix_text"]
        tok_a = pc["token_a"]["id"]
        tok_b = pc["token_b"]["id"]
        # prompt only
        inputs = proc(text=[prompt], images=images if images else None,
                      return_tensors="pt").to("cuda")
        prompt_len = int(inputs["input_ids"].shape[1])
        with torch.no_grad():
            logits = model(**inputs).logits[0, -1, :].float()
            logp = torch.log_softmax(logits, dim=-1)
            vals, idx = torch.topk(logp, 20)
        top_prompt = [{"token_id": int(i), "logprob": float(v),
                       "text": tok.decode([int(i)], skip_special_tokens=True)}
                      for v, i in zip(vals.tolist(), idx.tolist())]
        met_prompt = _top_metrics_from_logprobs(top_prompt, tok_a, tok_b)
        # greedy 32 continuation from prompt
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=32, do_sample=False,
                                 pad_token_id=getattr(tok, "pad_token_id", None))
        cont_prompt = proc.decode(gen[0, prompt_len:], skip_special_tokens=True).strip()
        # fixed-prefix continuation
        full_prompt = prompt + prefix_text
        f_inputs = proc(text=[full_prompt], images=images if images else None,
                        return_tensors="pt").to("cuda")
        full_len = int(f_inputs["input_ids"].shape[1])
        prefix_len_expected = prompt_len + int(len(pc["tokens_a_prefix_ids"]))
        with torch.no_grad():
            f_logits = model(**f_inputs).logits[0, -1, :].float()
            f_logp = torch.log_softmax(f_logits, dim=-1)
            f_vals, f_idx = torch.topk(f_logp, 20)
        top_fixed = [{"token_id": int(i), "logprob": float(v),
                      "text": tok.decode([int(i)], skip_special_tokens=True)}
                     for v, i in zip(f_vals.tolist(), f_idx.tolist())]
        met_fixed = _top_metrics_from_logprobs(top_fixed, tok_a, tok_b)
        with torch.no_grad():
            f_gen = model.generate(**f_inputs, max_new_tokens=32, do_sample=False,
                                   pad_token_id=getattr(tok, "pad_token_id", None))
        cont_fixed = proc.decode(f_gen[0, full_len:], skip_special_tokens=True).strip()
        res = {
            "backend": "transformers", "model_load_s": load_s,
            "prompt_tokens_local": prompt_len,
            "fixed_prefix_tokens_local": full_len,
            "prefix_tokens_expected": prefix_len_expected,
            "fixed_prefix_token_count_matches": full_len == prefix_len_expected,
            "image_tokens": int((inputs["input_ids"] == int(getattr(model.config, "image_token_id", -1))).sum()),
            "images_attached": len(images),
            "prompt_only": {**met_prompt, "greedy32": cont_prompt,
                            "greedy32_vs_raw_a": _branch_match(cont_prompt, pc["raw_a"], ""),
                            "greedy32_vs_raw_b": _branch_match(cont_prompt, pc["raw_b"], "")},
            "fixed_prefix": {**met_fixed, "greedy32": cont_fixed,
                             "greedy32_vs_raw_a": _branch_match(cont_fixed, pc["raw_a"], prefix_text),
                             "greedy32_vs_raw_b": _branch_match(cont_fixed, pc["raw_b"], prefix_text)},
        }
        results[pc["case_id"]] = res
        print(f"[T] {pc['case_id']} prompt_top1={met_prompt['top1']['token_id']} "
              f"fixed_top1={met_fixed['top1']['token_id']} tokA={tok_a} tokB={tok_b} "
              f"fixed_gap={met_fixed['top1_top2_logprob_gap']} "
              f"T_margin={met_fixed['token_a_minus_b_logprob_margin']} "
              f"branchA={res['fixed_prefix']['greedy32_vs_raw_a']['match_prefix_chars']} "
              f"branchB={res['fixed_prefix']['greedy32_vs_raw_b']['match_prefix_chars']}", flush=True)
    _write(outdir / "raw_transformers.json", {
        "schema": "inference_accel_162_divergence_transformers/1",
        "generated_at": _now(), "cases": results,
    })


def _vllm_request(base_url, payload, timeout=600):
    import requests
    resp = requests.post(base_url.rstrip("/") + "/v1/chat/completions",
                         json=payload, timeout=timeout)
    if resp.status_code >= 400:
        raise RuntimeError(f"vLLM HTTP {resp.status_code}: {resp.text[:2000]}")
    return resp.json()


def mode_vllm(outdir: Path):
    os.environ["FORENSIC_ALLOW_GPU"] = "1"
    from transformers import Qwen3VLProcessor
    from scripts.run_vllm_14160 import (  # noqa: E402
        DEFAULT_MODEL_ID, DEFAULT_REVISION, parse_server_log_info,
        start_vllm_server, stop_server,
    )
    from replay_14162_common import to_openai_messages
    plan = _load_plan_cases(outdir / "cases_plan.json")
    proc = Qwen3VLProcessor.from_pretrained(MODEL_ID, revision=REVISION, local_files_only=True)
    ns = SimpleNamespace(
        vllm_bin=VLLM_BIN, model_id=DEFAULT_MODEL_ID, model_revision=DEFAULT_REVISION,
        served_model_name="qwen3-vl-8b", port=0, max_model_len=65536,
        gpu_memory_utilization=0.78, max_num_seqs=4,
        max_num_batched_tokens=8192, limit_images=16,
        mm_processor_cache_gb=4.0, enable_prefix_caching=True,
        enforce_eager=False, kv_cache_dtype="auto", server_extra_args=[],
        concurrency=1, cuda_visible_devices="0", startup_timeout_s=600.0, seed=0)
    sdir = outdir / "server"
    sdir.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    base_url, proc_srv, log_path, server_cmd = start_vllm_server(ns, sdir)
    cold_s = round(time.perf_counter() - t0, 3)
    print(f"[V] server ready {base_url} cold={cold_s}s", flush=True)
    results = {}
    try:
        for pc in plan:
            ta = json.loads(Path(pc["a_trace"]).read_text())
            msgs = reconstruct_messages(ta, 1, 0)
            prompt = render_prompt(proc, msgs)
            assert sha16(prompt) == pc["prompt_sha16"]
            prefix_text = pc["prefix_text"]
            tok_a = pc["token_a"]["id"]
            tok_b = pc["token_b"]["id"]
            oai = to_openai_messages(msgs)
            # prompt-only logprobs
            base_payload = {"model": "qwen3-vl-8b", "messages": oai,
                            "temperature": 0.0, "top_p": 1.0, "n": 1, "stream": False}
            p1 = dict(base_payload)
            p1.update({"max_tokens": 1, "logprobs": True, "top_logprobs": 20,
                       "return_tokens_as_token_ids": True})
            r1 = parse_vllm_logprob_response(_vllm_request(base_url, p1))
            top_prompt = r1.get("top") or []
            for item in top_prompt:
                tid = item.get("token_id")
                item["text"] = proc.tokenizer.decode([tid], skip_special_tokens=True) if tid is not None else None
            met_prompt = _top_metrics_from_logprobs(top_prompt, tok_a, tok_b)
            if r1.get("chosen"):
                tid = r1["chosen"].get("token_id")
                r1["chosen"]["text"] = proc.tokenizer.decode([tid], skip_special_tokens=True) if tid is not None else None
            # greedy32 prompt-only
            p32 = dict(base_payload); p32["max_tokens"] = 32
            r32 = parse_vllm_logprob_response(_vllm_request(base_url, p32))
            cont_prompt = (r32.get("raw_text") or "").strip()
            # fixed-prefix request: append assistant prefix and continue final message
            oai_pref = list(oai) + [{"role": "assistant", "content": prefix_text}]
            fp = {"model": "qwen3-vl-8b", "messages": oai_pref,
                  "temperature": 0.0, "top_p": 1.0, "n": 1, "stream": False,
                  "continue_final_message": True, "add_generation_prompt": False}
            fp1 = dict(fp)
            fp1.update({"max_tokens": 1, "logprobs": True, "top_logprobs": 20,
                        "return_tokens_as_token_ids": True})
            rf1 = parse_vllm_logprob_response(_vllm_request(base_url, fp1))
            top_fixed = rf1.get("top") or []
            for item in top_fixed:
                tid = item.get("token_id")
                item["text"] = proc.tokenizer.decode([tid], skip_special_tokens=True) if tid is not None else None
            met_fixed = _top_metrics_from_logprobs(top_fixed, tok_a, tok_b)
            if rf1.get("chosen"):
                tid = rf1["chosen"].get("token_id")
                rf1["chosen"]["text"] = proc.tokenizer.decode([tid], skip_special_tokens=True) if tid is not None else None
            fp32 = dict(fp); fp32["max_tokens"] = 32
            rf32 = parse_vllm_logprob_response(_vllm_request(base_url, fp32))
            cont_fixed = (rf32.get("raw_text") or "").strip()
            # local processor token counts for prompt verification
            from mllm.message_builder import collect_images
            imgs = collect_images(msgs)
            local_p = proc(text=[prompt], images=imgs if imgs else None, return_tensors="pt")
            local_prompt_tokens = int(local_p["input_ids"].shape[1])
            local_pp = proc(text=[prompt + prefix_text], images=imgs if imgs else None, return_tensors="pt")
            local_fixed_tokens = int(local_pp["input_ids"].shape[1])
            res = {
                "backend": "vllm", "cold_start_s": cold_s,
                "prompt_tokens_local": local_prompt_tokens,
                "fixed_prefix_tokens_local": local_fixed_tokens,
                "prompt_only": {
                    **met_prompt,
                    "server_prompt_tokens": r1.get("prompt_tokens"),
                    "chosen": r1.get("chosen"),
                    "greedy32": cont_prompt,
                    "greedy32_vs_raw_a": _branch_match(cont_prompt, pc["raw_a"], ""),
                    "greedy32_vs_raw_b": _branch_match(cont_prompt, pc["raw_b"], ""),
                },
                "fixed_prefix": {
                    **met_fixed,
                    "server_prompt_tokens": rf1.get("prompt_tokens"),
                    "chosen": rf1.get("chosen"),
                    "expected_prompt_tokens_plus_prefix": local_fixed_tokens,
                    "greedy32": cont_fixed,
                    "greedy32_vs_raw_a": _branch_match(cont_fixed, pc["raw_a"], prefix_text),
                    "greedy32_vs_raw_b": _branch_match(cont_fixed, pc["raw_b"], prefix_text),
                },
            }
            results[pc["case_id"]] = res
            print(f"[V] {pc['case_id']} prompt_top1={met_prompt['top1'] and met_prompt['top1']['token_id']} "
                  f"fixed_top1={met_fixed['top1'] and met_fixed['top1']['token_id']} tokA={tok_a} tokB={tok_b} "
                  f"fixed_gap={met_fixed['top1_top2_logprob_gap']} "
                  f"V_margin={met_fixed['token_a_minus_b_logprob_margin']} "
                  f"branchA={res['fixed_prefix']['greedy32_vs_raw_a']['match_prefix_chars']} "
                  f"branchB={res['fixed_prefix']['greedy32_vs_raw_b']['match_prefix_chars']}", flush=True)
        _write(outdir / "raw_vllm.json", {
            "schema": "inference_accel_162_divergence_vllm/1",
            "generated_at": _now(), "cold_start_s": cold_s,
            "server_url": base_url, "server_cmd": server_cmd,
            "server_log_info": parse_server_log_info(log_path),
            "cases": results,
        })
    finally:
        stop_server(proc_srv)


def _tok_label(tokinfo):
    if not tokinfo:
        return "?"
    tid = tokinfo.get("token_id", tokinfo.get("id"))
    return f"{tokinfo.get('text')!r}(id={tid})"


def mode_merge(outdir: Path):
    plan = json.loads((outdir / "cases_plan.json").read_text())
    rt = json.loads((outdir / "raw_transformers.json").read_text())
    rv = json.loads((outdir / "raw_vllm.json").read_text())
    summary = {
        "schema": "inference_accel_162_divergence_replay/1",
        "generated_at": _now(),
        "threshold_note": "near_boundary uses top1-top2 logprob gap < 0.5 nat (~prob ratio < 1.65) as a descriptive diagnostic; candidate margin is logp(token_A)-logp(token_B).",
        "cases": [],
    }
    lines = [
        "# §14.162 代表性分歧调用固定前缀回放与候选 token logprob", "",
        "输入由 §14.161 A/B 首调 trace 重建（prompt_sha256 与轨迹一致）；固定前缀为 A/B 原始输出首个不同 token 之前的共同 token 序列。",
        "诊断用途，不改变模型或策略。Transformers=原始串行后端；vLLM=c4+Prefix Cache 兼容配置的单请求回放服务。", "",
        "| case | 共同前缀tok | token_A | token_B | prompt-only top1 T/V | 固定前缀 top1 T/V | T logp(A/B)/gap/margin | V logp(A/B)/gap/margin | near-boundary T/V | 贪心续写分支匹配 T(A/B) V(A/B) |",
        "|---|---:|---|---|---|---|---|---|---|---|---|",
    ]
    for pc in plan["cases"]:
        cid = pc["case_id"]
        t = rt["cases"][cid]
        v = rv["cases"][cid]
        tf = t["fixed_prefix"]
        vf = v["fixed_prefix"]
        tp = t["prompt_only"]
        vp = v["prompt_only"]
        def lp_pair(m):
            a = m["token_a"].get("logprob")
            b = m["token_b"].get("logprob")
            return f"{a:.4f}/{b:.4f}/{m['top1_top2_logprob_gap']:.4f}/{m['token_a_minus_b_logprob_margin']:.4f}" if (a is not None and b is not None and m['top1_top2_logprob_gap'] is not None and m['token_a_minus_b_logprob_margin'] is not None) else "NA"
        rec = {
            "case_id": cid, "sample_id": pc["sample_id"], "note": pc["note"],
            "common_prefix_tokens": pc["common_prefix_tokens"],
            "common_prefix_chars": pc["common_prefix_chars"],
            "token_a": pc["token_a"], "token_b": pc["token_b"],
            "prompt_sha16": pc["prompt_sha16"],
            "transformers": t, "vllm": v,
            "comparison": {
                "prompt_only_top1_same": (tp["top1"] or {}).get("token_id") == (vp["top1"] or {}).get("token_id"),
                "fixed_prefix_top1_same": (tf["top1"] or {}).get("token_id") == (vf["top1"] or {}).get("token_id"),
                "T_top1_is_A": tf["top1_is_token_a"], "T_top1_is_B": tf["top1_is_token_b"],
                "V_top1_is_A": vf["top1_is_token_a"], "V_top1_is_B": vf["top1_is_token_b"],
                "T_gap": tf["top1_top2_logprob_gap"], "V_gap": vf["top1_top2_logprob_gap"],
                "T_margin_A_minus_B": tf["token_a_minus_b_logprob_margin"],
                "V_margin_A_minus_B": vf["token_a_minus_b_logprob_margin"],
                "T_near_boundary": tf["near_boundary_gap_lt_0.5nat"],
                "V_near_boundary": vf["near_boundary_gap_lt_0.5nat"],
            },
        }
        summary["cases"].append(rec)
        lines.append(
            f"| {cid} | {pc['common_prefix_tokens']} | {_tok_label(pc['token_a'])} | {_tok_label(pc['token_b'])} | "
            f"{_tok_label((tp['top1'] or {}) | {'token_id': (tp['top1'] or {}).get('token_id')})} / "
            f"{_tok_label((vp['top1'] or {}) | {'token_id': (vp['top1'] or {}).get('token_id')})} | "
            f"{_tok_label((tf['top1'] or {}) | {'token_id': (tf['top1'] or {}).get('token_id')})} / "
            f"{_tok_label((vf['top1'] or {}) | {'token_id': (vf['top1'] or {}).get('token_id')})} | "
            f"{lp_pair(tf)} | {lp_pair(vf)} | "
            f"{tf['near_boundary_gap_lt_0.5nat']}/{vf['near_boundary_gap_lt_0.5nat']} | "
            f"T {tf['greedy32_vs_raw_a']['match_prefix_chars']}/{tf['greedy32_vs_raw_b']['match_prefix_chars']} "
            f"V {vf['greedy32_vs_raw_a']['match_prefix_chars']}/{vf['greedy32_vs_raw_b']['match_prefix_chars']} |")
    lines += ["", "## 逐例解读", ""]
    for rec in summary["cases"]:
        tf = rec["transformers"]["fixed_prefix"]
        vf = rec["vllm"]["fixed_prefix"]
        c = rec["comparison"]
        lines.append(
            f"- **{rec['case_id']}**（共同前缀 {rec['common_prefix_tokens']} tokens / {rec['common_prefix_chars']} chars；"
            f"A 下一 token={_tok_label(rec['token_a'])}，B 下一 token={_tok_label(rec['token_b'])}）："
            f"固定前缀后 T top1={_tok_label((tf['top1'] or {}) | {'token_id': (tf['top1'] or {}).get('token_id')})}、"
            f"V top1={_tok_label((vf['top1'] or {}) | {'token_id': (vf['top1'] or {}).get('token_id')})}；"
            f"T top1-top2 logprob gap={c['T_gap']}，V gap={c['V_gap']}，"
            f"T margin(A-B)={c['T_margin_A_minus_B']}，V margin(A-B)={c['V_margin_A_minus_B']}；"
            f"top1是否A/B：T {c['T_top1_is_A']}/{c['T_top1_is_B']}，V {c['V_top1_is_A']}/{c['V_top1_is_B']}；"
            f"32-token贪心续写与A/B原始分支匹配字符数：T {tf['greedy32_vs_raw_a']['match_prefix_chars']}/{tf['greedy32_vs_raw_b']['match_prefix_chars']}，"
            f"V {vf['greedy32_vs_raw_a']['match_prefix_chars']}/{vf['greedy32_vs_raw_b']['match_prefix_chars']}。")
    _write(outdir / "divergence_replay.json", summary)
    (outdir / "divergence_replay_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[merge] wrote {outdir / 'divergence_replay.json'} and report")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("plan", "transformers", "vllm", "merge"), required=True)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    outdir = args.out.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    {"plan": mode_plan, "transformers": mode_transformers,
     "vllm": mode_vllm, "merge": mode_merge}[args.mode](outdir)


if __name__ == "__main__":
    main()
