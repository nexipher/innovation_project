#!/usr/bin/env python3
"""Format retry and budget/turn audit (read-only)."""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ARMS, TRUTH = A.load_all()


def stage_of(mc):
    t = mc.get("turn") or 0
    if t <= 1:
        return "first_turn"
    if t == 2:
        return "after_first_tool_or_review"
    return "later"


def tok(mc):
    ins = (mc.get("input_stats") or {}).get("input_tokens") or 0
    gen = (mc.get("generation_stats") or {}).get("generated_tokens") or 0
    return int(ins), int(gen)


def build_format():
    rows = []
    for arm in A.ARMS:
        mode = A.MODE_BY_ARM[arm]
        bad = []
        total_attempts = 0
        total_ins = total_gen = 0
        bad_ins = bad_gen = 0
        sess_attempts = {}
        sess_turns = {}
        sess_bad = {}
        code_stage = defaultdict(Counter)
        code_counts = Counter()
        stage_counts = Counter()
        tag_counts = Counter()
        examples = {}
        valid136 = {"sessions": 0, "sess_with_retry": 0, "bad": 0, "attempts": 0, "turns": 0}
        for sid, ent in ARMS[arm].items():
            rec = ent["record"]
            mcs = rec.get("model_calls") or []
            s_bad = 0
            for mc in mcs:
                total_attempts += 1
                ins, gen = tok(mc)
                total_ins += ins
                total_gen += gen
                if mc.get("valid"):
                    continue
                s_bad += 1
                bad.append((sid, mc))
                bad_ins += ins
                bad_gen += gen
                code = mc.get("format_error_code") or "unknown"
                stg = stage_of(mc)
                code_counts[code] += 1
                stage_counts[stg] += 1
                code_stage[code][stg] += 1
                raw = mc.get("raw_output") or ""
                if "<planning" not in raw and "<reasoning" not in raw:
                    tag_counts["missing_planning_and_reasoning"] += 1
                if "<verdict" in raw and "<planning" not in raw and "<reasoning" not in raw:
                    tag_counts["bare_verdict"] += 1
                if "<call_" in raw and "<verdict" not in raw and "<planning" not in raw and "<reasoning" not in raw:
                    tag_counts["bare_tool_call"] += 1
                if (mc.get("generation_stats") or {}).get("truncated"):
                    tag_counts["truncated"] += 1
                if mc.get("repetition_detected"):
                    tag_counts["repetition"] += 1
                key = (code, stg)
                if key not in examples:
                    examples[key] = {"sample_id": sid, "turn": mc.get("turn"), "attempt": mc.get("attempt"),
                                     "raw_head": raw[:240], "format_error": (mc.get("format_error") or "")[:240],
                                     "prompt_mode": mc.get("protocol_mode")}
            sess_attempts[sid] = len(mcs)
            sess_turns[sid] = int(rec.get("model_turns") or 0)
            sess_bad[sid] = s_bad
            if int(TRUTH[sid].get("score_primary") or 0) == 1:
                valid136["sessions"] += 1
                valid136["sess_with_retry"] += int(s_bad > 0)
                valid136["bad"] += s_bad
                valid136["attempts"] += len(mcs)
                valid136["turns"] += int(rec.get("model_turns") or 0)
        n = len(ARMS[arm])
        sess_with_retry = sum(1 for v in sess_bad.values() if v > 0)
        rows.append({
            "row_type": "arm_summary", "arm": arm, "mode": mode, "stage": "all", "format_code": "all",
            "sessions": n, "sessions_with_retry": sess_with_retry,
            "retry_turns_or_bad_attempts": len(bad), "model_call_attempts": total_attempts,
            "valid_attempts": total_attempts - len(bad), "model_turns": sum(sess_turns.values()),
            "mean_attempts_per_turn": round(total_attempts / max(1, sum(sess_turns.values())), 3),
            "max_attempts_per_session": max(sess_attempts.values()),
            "mean_attempts_per_session": round(total_attempts / max(1, n), 3),
            "max_bad_attempts_per_session": max(sess_bad.values()),
            "format_error_codes": json.dumps(dict(code_counts), ensure_ascii=False),
            "stage_counts": json.dumps(dict(stage_counts), ensure_ascii=False),
            "raw_tag_counts": json.dumps(dict(tag_counts), ensure_ascii=False),
            "failed_attempt_input_tokens": bad_ins, "total_input_tokens": total_ins,
            "failed_input_token_pct": round(bad_ins / total_ins * 100, 2) if total_ins else None,
            "failed_attempt_generated_tokens": bad_gen, "total_generated_tokens": total_gen,
            "failed_generated_token_pct": round(bad_gen / total_gen * 100, 2) if total_gen else None,
            "valid136_retry_sessions": valid136["sess_with_retry"],
            "valid136_bad_attempts": valid136["bad"], "valid136_attempts": valid136["attempts"],
            "valid136_turns": valid136["turns"],
            "valid136_mean_attempts_per_turn": round(valid136["attempts"] / max(1, valid136["turns"]), 3),
            "notes": ("格式失败attempt = model_calls中valid=False；client内部attempt1/2成功不另计turn；"
                      "token为该失败attempt对应generate调用的input/generated tokens；stage按failed attempt的controller turn：turn1=first_turn, turn2=after_first_tool_or_review, turn>=3=later。"),
        })
        # arm x code x stage rows
        for code in code_counts:
            for stg in ["first_turn", "after_first_tool_or_review", "later"]:
                cnt = code_stage[code].get(stg, 0)
                if not cnt:
                    continue
                sub = [mc for sid, mc in bad if (mc.get("format_error_code") or "unknown") == code and stage_of(mc) == stg]
                ins = sum(tok(mc)[0] for mc in sub)
                gen = sum(tok(mc)[1] for mc in sub)
                rows.append({
                    "row_type": "arm_code_stage", "arm": arm, "mode": mode, "stage": stg, "format_code": code,
                    "sessions": len({sid for sid, mc in bad if (mc.get("format_error_code") or "unknown") == code and stage_of(mc) == stg}),
                    "sessions_with_retry": "", "retry_turns_or_bad_attempts": cnt, "model_call_attempts": "",
                    "valid_attempts": "", "model_turns": "", "mean_attempts_per_turn": "",
                    "max_attempts_per_session": "", "mean_attempts_per_session": "",
                    "max_bad_attempts_per_session": "", "format_error_codes": "{}", "stage_counts": "{}",
                    "raw_tag_counts": "{}", "failed_attempt_input_tokens": ins, "total_input_tokens": "",
                    "failed_input_token_pct": "", "failed_attempt_generated_tokens": gen,
                    "total_generated_tokens": "", "failed_generated_token_pct": "",
                    "valid136_retry_sessions": "", "valid136_bad_attempts": "",
                    "valid136_attempts": "", "valid136_turns": "", "valid136_mean_attempts_per_turn": "",
                    "notes": json.dumps(examples.get((code, stg), {}), ensure_ascii=False),
                })
    # Root-cause notes as summary rows
    notes = [
        ("ROOT-CAUSE-1", "fast normal-mode parser vs bare verdict",
         "A0 261/278 & A1 193/195 failed attempts are complete bare <verdict> (or bare <call_> 15/2) rejected as missing_required_block because normal mode requires <planning> or <reasoning>; final mode _final_output_contract explicitly accepts bare verdict. FAST_INITIAL_TASK says 只回答总体结论和一句依据; FAST MODE says output ONLY verdict; prompt Structure B still asks reasoning. This contradiction exists V0 and V1 (V1 unchanged on this point)."),
        ("ROOT-CAUSE-2", "fast client retry count",
         "A0 278 bad attempts across 140 sessions (every session at least one; 1.540 attempts/turn); A1 195 across 121 sessions (1.397); turn1 failures A0 140 / A1 107; turn2 A0 121 / A1 85; turn3+ A0 17 / A1 3. Each failure triggers up to 2 client retries that consume input tokens but do not increment controller model_turn_count."),
        ("ROOT-CAUSE-3", "deep truncation/repetition",
         "B0 14 bad attempts (14 sessions, all repetition_degenerate with truncated flag, all at turn2); B1 12 bad attempts (11 sessions; 1 session had 2 attempts; 9 at turn2, 1 turn3, 2 turn4). Deep failures are degenerate repetition/truncation, not bare verdict. All recovered by client retry; 0 deep format system failures."),
        ("ROOT-CAUSE-4", "token cost",
         "Failed attempts consume 29.51% input / 13.45% generated tokens A0; 23.81%/9.59% A1; B0 1.79%/12.34%; B1 1.63%/11.29%. Fast format retry is primarily caused by bare-verdict rejection, not by model degeneracy."),
    ]
    for rid, title, txt in notes:
        rows.append({
            "row_type": "root_cause_note", "arm": "all", "mode": "fast+deep", "stage": "", "format_code": rid,
            "sessions": "", "sessions_with_retry": "", "retry_turns_or_bad_attempts": "", "model_call_attempts": "",
            "valid_attempts": "", "model_turns": "", "mean_attempts_per_turn": "", "max_attempts_per_session": "",
            "mean_attempts_per_session": "", "max_bad_attempts_per_session": "", "format_error_codes": "",
            "stage_counts": "", "raw_tag_counts": "", "failed_attempt_input_tokens": "", "total_input_tokens": "",
            "failed_input_token_pct": "", "failed_attempt_generated_tokens": "", "total_generated_tokens": "",
            "failed_generated_token_pct": "", "valid136_retry_sessions": "", "valid136_bad_attempts": "",
            "valid136_attempts": "", "valid136_turns": "", "valid136_mean_attempts_per_turn": "",
            "notes": title + ": " + txt,
        })
    A.write_csv(A.AUDIT / "format_retry_analysis.csv", rows)
    return rows


def build_budget():
    rows = []
    # static config rows
    cfg = [
        ("MAX_MODEL_TURNS", "config.py:38", "6", "model_turn_count hard cap; loop condition while model_turn_count < MAX_MODEL_TURNS + 1 (controller.py:4025); normal turns + forced/correction/extra increments share model_turn_count"),
        ("MAX_EXPERT_CALLS", "config.py:37", "5", "hard cap on executed expert calls; duplicate/unavailable requests do not increment; controller.py expert_call_count += 1 at line ~4614"),
        ("TURN_COST_WEIGHT", "config.py:39", "0.5", "weighted cost model (legacy diagnostics/halting_v1); v3 uses count budgets"),
        ("client_max_retries", "mllm/qwen_client.py:70,225", "2", "client generate up to 3 attempts per controller generate on format errors; attempts do not increment model_turn_count"),
        ("fast_max_new_tokens", "main.py:221", "1024", "Qwen3VLClient max_new_tokens fast"),
        ("deep_max_new_tokens", "main.py:221", "2048", "Qwen3VLClient max_new_tokens deep"),
        ("synthesis_max_new_tokens", "state_machine/controller.py:8832/9584/9690", "1024", "independent synthesis generate; single call, no format retry"),
        ("vllm_max_model_len", "mllm/runtime_profiles.py:86", "65536", "server context limit"),
        ("vllm_gpu_memory_utilization", "mllm/runtime_profiles.py:87", "0.78", "server profile"),
        ("vllm_max_num_seqs", "mllm/runtime_profiles.py:88", "4", "server concurrency"),
        ("vllm_max_num_batched_tokens", "mllm/runtime_profiles.py:89", "8192", "server batching"),
        ("vllm_enable_prefix_caching", "mllm/runtime_profiles.py:84", "True", "server prefix cache"),
        ("vllm_timeout_s", "mllm/vllm_client.py:51; state_machine/controller.py:9690?", "1200", "HTTP client timeout; startup timeout 600s in scripts run_14163_validation.py:113"),
    ]
    for name, loc, val, note in cfg:
        rows.append({"row_type": "config", "arm": "all", "mode": "all", "name": name, "value": val,
                     "location": loc, "model_turns": "", "expert_calls": "", "attempts": "", "tokens": "", "notes": note})
    for arm in A.ARMS:
        mode = A.MODE_BY_ARM[arm]
        attempts = turns = forced = extra_sess = extra_turns = corr_att = corr_adopt = 0
        max_attempts = max_turns = 0
        sess = len(ARMS[arm])
        ins = gen = max_ins = 0
        budget_exh = 0
        delay = 0
        for sid, ent in ARMS[arm].items():
            rec = ent["record"]
            mcs = rec.get("model_calls") or []
            attempts += len(mcs)
            max_attempts = max(max_attempts, len(mcs))
            t = int(rec.get("model_turns") or 0)
            turns += t
            max_turns = max(max_turns, t)
            fv = A.C.trace_of(rec).get("final_verdict") or {}
            ta = fv.get("turn_accounting") or (fv.get("verdict_validation") or {}).get("turn_accounting") or {}
            forced += int(ta.get("forced_conclusion_turns") or 0)
            et = int(ta.get("extra_final_validation_turns") or 0)
            extra_turns += et
            extra_sess += int(et > 0)
            fs = fv.get("final_status") or {}
            corr_att += int(bool(fs.get("correction_attempted")))
            corr_adopt += int(bool(fs.get("correction_adopted")))
            budget_exh += int(bool(fs.get("budget_exhausted")))
            delay += int(rec.get("delayed_duplicate_count") or 0)
            for mc in mcs:
                i, g = tok(mc)
                ins += i; gen += g; max_ins = max(max_ins, i)
        rows.append({
            "row_type": "observed_arm", "arm": arm, "mode": mode, "name": "observed_14_198_all140",
            "value": f"sessions={sess}", "location": "§14.198 records",
            "model_turns": turns, "expert_calls": sum(int(ARMS[arm][s]["record"].get("expert_calls") or 0) for s in ARMS[arm]),
            "attempts": attempts,
            "tokens": f"input={ins};generated={gen};max_input_per_attempt={max_ins}",
            "notes": (f"mean_turns={round(turns/sess,3)};max_turns={max_turns};max_attempts_per_session={max_attempts};"
                      f"forced_conclusion_turns={forced};extra_final_sessions={extra_sess};extra_final_turns={extra_turns};"
                      f"correction_attempted={corr_att};correction_adopted={corr_adopt};budget_exhausted_sessions={budget_exh}"),
        })
    # worst case scenarios
    rows.append({
        "row_type": "worst_case", "arm": "fast-theoretical", "mode": "fast", "name": "max_controller_generate_calls",
        "value": "8", "location": "controller.py:4025,6535,6801,7578,7631,10337",
        "model_turns": 7, "expert_calls": 5, "attempts": "up to 24", "tokens": "max_new_tokens=1024/investigation generate",
        "notes": "7 top-level/forced investigation generate calls (while<7 + forced closing) + 1 extra? fast has no extra final-only; count 7 top-level +1 forced/correction boundary = up to 8 controller generations; each up to 3 client attempts = 24 underlying attempts; plus search tool calls up to 5 experts. This is a theoretical upper bound, not observed (max controller turns/attempts shown observed rows).",
    })
    rows.append({
        "row_type": "worst_case", "arm": "deep-theoretical", "mode": "deep", "name": "max_controller_generate_calls",
        "value": "9 + 1 synthesis", "location": "controller.py:4025,6535,6801,7578,7631,8058,10337; _run_independent_synthesis",
        "model_turns": 8, "expert_calls": 5, "attempts": "up to 27 investigation + 1 synthesis = 28",
        "tokens": "max_new_tokens=2048 investigation; 1024 synthesis",
        "notes": "fast worst-case 8 controller generations + deep extra final-only 1 = 9; each up to 3 client attempts => 27 underlying investigation attempts, plus one independent synthesis call (single inference, no format retry) = 28 model-level generations. This upper bound requires overlapping correction/extra/forced boundaries and is not observed in §14.198 (deep max attempts/session below).",
    })
    rows.append({
        "row_type": "hidden_retry_note", "arm": "all", "mode": "all", "name": "client_internal_retry_vs_controller_turn",
        "value": "max_retries=2", "location": "mllm/qwen_client.py:225-306",
        "model_turns": "", "expert_calls": "", "attempts": "", "tokens": "",
        "notes": "Client format retries consume full prompt+image input tokens and generation tokens but do not increment controller model_turn_count; controller sees only the final effective_output of each generate. Failed attempt tokens are counted in format_retry_analysis. Prompt/audit cannot see intermediate failed attempts as turns. Synthesis generate_independent_report calls _inference directly with one attempt (no format retry).",
    })
    A.write_csv(A.AUDIT / "budget_analysis.csv", rows)
    return rows


if __name__ == "__main__":
    f = build_format()
    b = build_budget()
    print("format rows", len(f), "budget rows", len(b))
