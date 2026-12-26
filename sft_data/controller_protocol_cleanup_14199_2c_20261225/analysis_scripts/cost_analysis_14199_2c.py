#!/usr/bin/env python3
"""§14.199.2c prompt/correction character and token cost comparison.

Token counts use the locally available Qwen3-VL tokenizer as an offline proxy
for Qwen2.5-VL prompt text; they are not a model rerun and exclude chat
template/image tokens.  Historical retry costs are read from stored
±14.198 generation_stats/input_stats for context only, not as measured speedup.
"""
from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path

from tokenizers import Tokenizer

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
OUT = FIX / "sft_data/controller_protocol_cleanup_14199_2c_20261225"
BASE = MAIN / "sft_data/trufor_full_regression_14198_20261224"
TOKENIZER = Path(
    "/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/"
    "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b/tokenizer.json")

tok = Tokenizer.from_file(str(TOKENIZER))


def ntok(text: str) -> int:
    try:
        return len(tok.encode(text or "", add_special_tokens=False).ids)
    except TypeError:
        return len(tok.encode(text or "").ids)


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def wcsv(path, rows, fields=None):
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def samples_for(arm, mode):
    idx = json.loads((BASE / mode / arm / "index.json").read_text())
    return idx.get("reused_samples", []) + idx.get("new_samples", [])


def main():
    before = json.load(open("/tmp/before_texts_14199_2c.json", encoding="utf-8"))["texts"]
    after = json.load(open("/tmp/after_texts_14199_2c.json", encoding="utf-8"))["texts"]
    # 1. Text-level before/after comparison
    rows = []
    for key in sorted(before):
        b, a = before[key], after.get(key, "")
        rows.append({
            "key": key, "before_chars": len(b), "after_chars": len(a),
            "char_delta": len(a) - len(b),
            "before_tokens": ntok(b), "after_tokens": ntok(a),
            "token_delta": ntok(a) - ntok(b),
            "changed": b != a,
        })
    wcsv(OUT / "cost_comparison.csv", rows)

    # 2. Historical evidence/state prompt aggregate chars/tokens (unchanged by 2c)
    agg = collections.Counter()
    examples = {"evidence_pack": [], "state_note": []}
    for arm, mode in (("A0", "fast"), ("A1", "fast"), ("B0", "deep"), ("B1", "deep")):
        for entry in samples_for(arm, mode):
            tr = json.loads(Path(entry["trace_path"]).read_text(encoding="utf-8"))
            for m in tr.get("conversations") or []:
                if m.get("from") != "user":
                    continue
                v = m.get("value") or ""
                if v.startswith("{") and '"evidence_id"' in v[:200]:
                    agg["evidence_messages"] += 1
                    agg["evidence_chars"] += len(v)
                    agg["evidence_tokens"] += ntok(v)
                    if len(examples["evidence_pack"]) < 2:
                        examples["evidence_pack"].append({
                            "chars": len(v), "tokens": ntok(v)})
                elif v.startswith("[System: 本会话状态"):
                    agg["state_messages"] += 1
                    agg["state_chars"] += len(v)
                    agg["state_tokens"] += ntok(v)
                    if len(examples["state_note"]) < 2:
                        examples["state_note"].append({
                            "chars": len(v), "tokens": ntok(v)})
    evidence_state = {
        "evidence_prompt": {
            "messages": agg["evidence_messages"],
            "total_chars": agg["evidence_chars"],
            "total_tokens_proxy": agg["evidence_tokens"],
            "avg_chars": round(agg["evidence_chars"] / max(1, agg["evidence_messages"]), 1),
            "avg_tokens_proxy": round(agg["evidence_tokens"] / max(1, agg["evidence_messages"]), 1),
            "before_after_changed": False,
        },
        "state_prompt": {
            "messages": agg["state_messages"],
            "total_chars": agg["state_chars"],
            "total_tokens_proxy": agg["state_tokens"],
            "avg_chars": round(agg["state_chars"] / max(1, agg["state_messages"]), 1),
            "avg_tokens_proxy": round(agg["state_tokens"] / max(1, agg["state_messages"]), 1),
            "before_after_changed": False,
        },
        "note": ("Evidence packs and state notes are untouched by §14.199.2c; "
                 "exact-match verification is in mode_integration_summary.json."),
    }

    # 3. Historical retry cost baseline (actual stored Qwen generation stats)
    retry = {}
    for arm, mode in (("A0", "fast"), ("A1", "fast"), ("B0", "deep"), ("B1", "deep")):
        c = collections.Counter()
        for entry in samples_for(arm, mode):
            tr = json.loads(Path(entry["trace_path"]).read_text(encoding="utf-8"))
            for mc in (tr.get("metadata") or {}).get("model_calls") or []:
                if bool(mc.get("valid")):
                    continue
                c["failed_attempts"] += 1
                stats = mc.get("generation_stats") or {}
                c["failed_generated_tokens"] += int(stats.get("generated_tokens") or 0)
                # This failed attempt is followed by one retry inference for the
                # same turn (all historical invalid attempts were first attempts).
            for mc in (tr.get("metadata") or {}).get("model_calls") or []:
                if int(mc.get("attempt") or 0) > 0:
                    c["retry_attempts"] += 1
                    inp = mc.get("input_stats") or {}
                    gen = mc.get("generation_stats") or {}
                    c["retry_prompt_input_tokens"] += int(inp.get("input_tokens") or 0)
                    c["retry_generated_tokens"] += int(gen.get("generated_tokens") or 0)
                    c["retry_images_attached"] += int(mc.get("images_attached") or 0)
        retry[arm] = dict(c)
    a1_hist = retry.get("A1", {})
    hypothetical = {
        "note": ("Offline illustration only: if the cleaned prompt had prevented "
                 "historical A1 format retries, at most these historical retry "
                 "turns would not have occurred. This is NOT a measured speedup, "
                 "accuracy gain or future compliance rate; the model was not rerun."),
        "historical_A1_failed_attempts": a1_hist.get("failed_attempts", 0),
        "historical_A1_retry_attempts": a1_hist.get("retry_attempts", 0),
        "historical_A1_failed_generated_tokens": a1_hist.get("failed_generated_tokens", 0),
        "historical_A1_retry_prompt_input_tokens": a1_hist.get("retry_prompt_input_tokens", 0),
        "historical_A1_retry_generated_tokens": a1_hist.get("retry_generated_tokens", 0),
        "upper_bound_saved_retry_attempts_if_first_attempt_valid": 195,
    }
    prompt_overhead = {
        "fast_system_char_delta": len(after["fast_system_prompt"]) - len(before["fast_system_prompt"]),
        "fast_system_token_delta_proxy": ntok(after["fast_system_prompt"]) - ntok(before["fast_system_prompt"]),
        "deep_system_char_delta": len(after["deep_system_prompt"]) - len(before["deep_system_prompt"]),
        "deep_system_token_delta_proxy": ntok(after["deep_system_prompt"]) - ntok(before["deep_system_prompt"]),
        "fast_initial_char_delta": len(after["fast_initial_task"]) - len(before["fast_initial_task"]),
        "fast_initial_token_delta_proxy": ntok(after["fast_initial_task"]) - ntok(before["fast_initial_task"]),
        "deep_initial_char_delta": len(after["deep_initial_task"]) - len(before["deep_initial_task"]),
        "deep_initial_token_delta_proxy": ntok(after["deep_initial_task"]) - ntok(before["deep_initial_task"]),
        "evidence_and_state_prompt_delta": 0,
    }
    summary = {
        "schema": "cost_analysis_14199_2c/1",
        "tokenizer_proxy": str(TOKENIZER),
        "tokenizer_caveat": (
            "Char counts are exact strings. Token counts use the available "
            "Qwen3-VL tokenizer as a proxy for Qwen2.5-VL prompt text and "
            "exclude chat-template wrappers, special tokens and image tokens; "
            "no model was loaded or run."),
        "prompt_overhead": prompt_overhead,
        "evidence_state_prompt": evidence_state,
        "historical_retry_cost_actual": retry,
        "hypothetical_retry_savings": hypothetical,
        "text_comparison_rows": len(rows),
        "changed_texts": sum(1 for r in rows if r["changed"]),
    }
    jwrite(OUT / "cost_analysis.json", summary)
    print(json.dumps({
        "prompt_overhead": prompt_overhead,
        "evidence_state": evidence_state,
        "historical_retry_cost_actual": retry,
        "changed_texts": summary["changed_texts"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
