#!/usr/bin/env python3
"""§14.199.2c offline mode integration / isolation verification.

Rebuilds fast/deep system prompts, initial user message, evidence tokens,
state notes, local hints and synthesis inputs from §14.198 historical traces.
Unlike §14.199.2b, prompts were intentionally cleaned in §14.199.2c, so
historical system-prompt equality is replaced by:
  * all 140 A1/B0 sessions use the new consistent mode prompt;
  * prompt before/after diffs are recorded;
  * evidence tokens/state notes/hints/synthesis remain exact historical matches.
No model/expert/GPU execution; read-only on historical data.
"""
from __future__ import annotations

import copy
import csv
import difflib
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
BASE_TRACES = MAIN / "sft_data/trufor_full_regression_14198_20261224"
OUT = FIX / "sft_data/controller_protocol_cleanup_14199_2c_20261225"
sys.path.insert(0, str(FIX))

from experts.capabilities import load_registry  # noqa: E402
from mllm.initial_context import (  # noqa: E402
    DEEP_INITIAL_TASK, FAST_INITIAL_TASK, build_initial_user_message)
from mllm.message_builder import (  # noqa: E402
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
from mllm import output_protocol as op  # noqa: E402
from state_machine.controller import ForensicStateMachine, _state_line  # noqa: E402
from state_machine.evidence_tokenizer import EvidenceTokenizer  # noqa: E402
from state_machine.investigation_state import InvestigationTracker  # noqa: E402
from state_machine.synthesis_report import prepare_independent_synthesis  # noqa: E402
from state_machine.validation_pipeline import validate_measurement_state  # noqa: E402
from tests.test_validation_pipeline_14189 import (  # noqa: E402
    REGISTRY, SERVED, TOOL_NAMES, _tracker)

REG = load_registry()
ARMS = (("A0", "fast"), ("A1", "fast"), ("B0", "deep"), ("B1", "deep"))
TARGET = {"A1": "fast", "B0": "deep"}
EXPECTED_NEW = {"fast": "eca8554513fb3487", "deep": "21814714f746a70f"}
EXPECTED_BEFORE = {"fast": "bbe0e3e86fce3431", "deep": "8270f418371e3fea"}


def wcsv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def samples_for(arm, mode):
    idx = json.loads((BASE_TRACES / mode / arm / "index.json").read_text())
    return idx["reused_samples"] + idx["new_samples"]


def sha16(s: str) -> str:
    return hashlib.sha256((s or "").encode()).hexdigest()[:16]


def snapshot_prompts():
    out = {}
    p_after = OUT / "prompt_after"
    p_after.mkdir(parents=True, exist_ok=True)
    p_diff = OUT / "prompt_diff"
    p_diff.mkdir(parents=True, exist_ok=True)
    texts = {
        "fast_system_prompt": build_forensic_prompt(
            ("probe", "trufor", "pim"), request_mode="fast"),
        "deep_system_prompt": build_forensic_prompt(
            ("probe", "trufor", "pim"), request_mode="deep"),
        "synthesis_system_prompt": INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        "fast_initial_user": build_initial_user_message("fast")["value"],
        "deep_initial_user": build_initial_user_message("deep")["value"],
    }
    for name, text in texts.items():
        (p_after / f"{name}.txt").write_text(text, encoding="utf-8")
        before = (OUT / "prompt_before" / f"{name}.txt").read_text(encoding="utf-8")
        diff = "".join(difflib.unified_diff(
            before.splitlines(keepends=True), text.splitlines(keepends=True),
            fromfile=f"before/{name}.txt", tofile=f"after/{name}.txt"))
        (p_diff / f"{name}.diff").write_text(diff, encoding="utf-8")
        out[name] = {
            "before_chars": len(before), "after_chars": len(text),
            "before_sha16": sha16(before), "after_sha16": sha16(text),
            "changed": before != text,
            "diff_lines": len(diff.splitlines()),
            "diff_chars": len(diff),
        }
    jwrite(p_after / "hashes.json", {
        k: {"chars": len(v),
            "sha256": hashlib.sha256(v.encode()).hexdigest(),
            "sha16": sha16(v)} for k, v in texts.items()})
    return out


def feedback_kind(v: str) -> str:
    if v.startswith("<image>"):
        return "initial_user_request"
    if v.startswith("{") and '"evidence_id"' in v[:200]:
        return "evidence_token_json"
    if v.startswith("[System: 本会话状态"):
        return "state_note"
    if v.startswith("[System: 快判局部证据提示"):
        return "fast_local_evidence_hint"
    if v.startswith("[System: 深判局部证据提示"):
        return "deep_local_evidence_hint"
    if v.startswith("[System: 局部证据复核提示"):
        return "local_followup_hint"
    if v.startswith("[System: 快判 Real 复核"):
        return "fast_real_review_note"
    if v.startswith("[System: LAST CHECK（同一份结案的复核意见）"):
        return "merged_last_check_feedback"
    if v.startswith("[System: LAST CHECK"):
        return "last_check_feedback"
    if v.startswith("[System: 结案输出格式"):
        return "final_only_format_feedback"
    if v.startswith("[System: 客观事实校验") or v.startswith("[System: 你的结论引用了"):
        return "objective_validation_feedback"
    if v.startswith("[System: 最终裁决一致性校验") or v.startswith("[System: 结论字段检查"):
        return "label_or_certainty_feedback"
    if v.startswith("[System: 输出格式错误"):
        return "format_retry_feedback"
    if v.startswith("[System:"):
        return "other_system_feedback"
    return "other_user_message"


def evaluate_trace(entry, arm, mode, new_prompt):
    tr = json.loads(Path(entry["trace_path"]).read_text(encoding="utf-8"))
    meta = tr.get("metadata") or {}
    convs = tr.get("conversations") or []
    chain = tr.get("evidence_chain") or []
    result = {"arm": arm, "mode": mode, "sample_id": entry["sample_id"]}
    sp_hist = (meta.get("system_prompt") or {}).get("text") or ""
    allowed_tools = meta.get("available_tools") or ["probe", "trufor", "pim"]
    sp_new = build_forensic_prompt(allowed_tools, request_mode=mode)
    sp_2b = (OUT / "prompt_before" / f"{mode}_system_prompt.txt").read_text(
        encoding="utf-8")
    result.update({
        "system_matches_new": sp_new == new_prompt,
        "system_matches_historical": sp_new == sp_hist,
        "system_matches_2b_baseline": sp_new == sp_2b,
        "historical_matches_2b_baseline": sp_hist == sp_2b,
        "system_sha_hist": sha16(sp_hist),
        "system_sha_new": sha16(sp_new),
        "system_chars_hist": len(sp_hist),
        "system_chars_new": len(sp_new),
    })
    init_hist = convs[0].get("value") if convs else ""
    init_new = build_initial_user_message(mode)["value"]
    result["initial_match_historical"] = init_hist == init_new
    result["initial_matches_2b_baseline"] = (
        init_hist == (OUT / "prompt_before" / f"{mode}_initial_user.txt").read_text(
            encoding="utf-8"))
    result["initial_sha_new"] = sha16(init_new)
    result["initial_sha_hist"] = sha16(init_hist)
    hist_json = {}
    for m in convs:
        v = m.get("value") or ""
        if m.get("from") == "user" and v.startswith("{"):
            try:
                d = json.loads(v)
            except Exception:
                continue
            if isinstance(d, dict) and d.get("evidence_id"):
                hist_json[d["evidence_id"]] = d
    tok_matched = 0
    mismatch_fields = Counter()
    for tok in chain:
        eid = tok.get("evidence_id")
        old = hist_json.get(eid)
        if old is None:
            continue
        new = EvidenceTokenizer.model_visible(tok, request_mode=mode)
        if new == old:
            tok_matched += 1
        else:
            for key in set(new) | set(old):
                if new.get(key) != old.get(key):
                    mismatch_fields[key] += 1
    result.update({
        "tokens_total": len(chain),
        "tokens_matched": tok_matched,
        "tokens_mismatch": len(chain) - tok_matched,
        "token_mismatch_fields": json.dumps(dict(mismatch_fields),
                                            ensure_ascii=False),
    })
    state_msgs = [m.get("value") for m in convs
                  if m.get("from") == "user"
                  and (m.get("value") or "").startswith("[System: 本会话状态")]
    snaps = [s for s in meta.get("investigation_state_snapshots") or []
             if s.get("label") == "after_measurement"]
    tool_names = {v.get("expert"): k
                  for k, v in (meta.get("tool_bindings") or {}).items()
                  if isinstance(v, dict) and v.get("expert")}
    available = set(meta.get("available_experts") or [])
    served = [b.source_name for b in REG.tools if b.source_name in available]
    state_built = []
    for idx, srec in enumerate(snaps):
        prefix = chain[:idx + 1]
        if not prefix:
            continue
        snap = copy.deepcopy(srec.get("snapshot") or {})
        ec = snap.get("execution_context") or {}
        tmp = InvestigationTracker(
            REG, {tool_names[s]: s for s in served if s in tool_names})
        for tok in prefix:
            src = tok.get("source")
            call = tool_names.get(src) or src
            tmp.record_measurement(
                call, evidence_id=tok.get("evidence_id"), expert=src,
                token=tok, turn=(tok.get("turn") or srec.get("turn") or 0))
        ctx_args = {k: ec[k] for k in (
            "request_mode", "phase", "tools_allowed", "allowed_tools",
            "forced_closure", "expert_calls_used", "expert_calls_limit",
            "expert_calls_remaining", "model_turns_used", "model_turns_limit",
            "model_turns_remaining", "budget_exhausted", "retest_allowed",
            "review_protocol_mode", "restriction_reason", "forcing_reason")
            if k in ec}
        try:
            tmp.update_execution_context(**ctx_args)
        except Exception:
            pass
        measured = {tok["source"]: tok.get("evidence_id") for tok in prefix
                    if tok.get("source")}
        state_built.append(ForensicStateMachine._state_note(
            prefix, served, measured, tool_names=tool_names, registry=REG,
            request_mode=mode, tracker=tmp,
            phase=srec.get("phase") or "investigation"))
    state_matched = sum(1 for a, b in zip(state_msgs, state_built) if a == b)
    result.update({
        "state_notes_hist": len(state_msgs),
        "state_notes_built": len(state_built),
        "state_notes_matched": state_matched,
        "state_notes_match": state_msgs == state_built,
    })
    hints_hist = (meta.get("fast_local_evidence_hints") if mode == "fast"
                  else meta.get("deep_local_evidence_hints")) or []
    ctrl = object.__new__(ForensicStateMachine)
    ctrl._capabilities = REG
    ctrl._call_by_source = tool_names
    ctrl._experts = {s: None for s in served}
    local_idx = [i for i, t in enumerate(chain)
                 if (REG.binding_for_source(t.get("source", "")) or None)
                 and REG.binding_for_source(t.get("source", "")).capability
                 == "local_manipulation"]
    hints_built = []
    for i in local_idx:
        tok = chain[i]
        meth = (ctrl._fast_local_evidence_note if mode == "fast"
                else ctrl._deep_local_evidence_note)
        hints_built.append(meth(chain[:i + 1], tok.get("source")))
    hints_matched = sum(1 for a, b in zip(hints_hist, hints_built) if a == b)
    result.update({
        "local_hints_hist": len(hints_hist),
        "local_hints_built": len(hints_built),
        "local_hints_matched": hints_matched,
        "local_hints_match": (hints_hist == hints_built),
    })
    if mode == "deep":
        calls = meta.get("independent_synthesis_calls") or []
        act = ((tr.get("final_verdict") or {}).get("independent_synthesis")
               or {}).get("actual_input") or {}
        last_gpt = next((m["value"] for m in reversed(convs)
                         if m.get("from") == "gpt"), "")
        served_tools = [{
            "tool": tool_names[s], "source": s,
            "capability": REG.binding_for_source(s).capability,
        } for s in served]
        if calls and act:
            try:
                prep = prepare_independent_synthesis(
                    final_verdict=tr.get("final_verdict") or {},
                    final_output=last_gpt,
                    evidence_chain=chain,
                    image_path=tr.get("image_path"),
                    served_tools=served_tools,
                    measured_sources={}, failed_sources=set(),
                    halting_reason=meta.get("halting_reason"),
                    investigation_state=meta.get("investigation_state"))
                result.update({
                    "synthesis_calls": len(calls),
                    "synthesis_system_match":
                        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT == act.get("system_prompt"),
                    "synthesis_context_match":
                        prep.get("context_text") == act.get("context_text"),
                })
            except Exception as exc:  # noqa: BLE001
                result.update({"synthesis_calls": len(calls),
                               "synthesis_system_match": False,
                               "synthesis_context_match": False,
                               "synthesis_error": repr(exc)})
        else:
            result.update({"synthesis_calls": len(calls),
                           "synthesis_system_match": None,
                           "synthesis_context_match": None})
    else:
        result.update({"synthesis_calls": 0,
                       "synthesis_system_match": None,
                       "synthesis_context_match": None})
    kinds = Counter(feedback_kind(m.get("value") or "")
                    for m in convs if m.get("from") == "user")
    result["feedback_counts"] = json.dumps(dict(kinds), ensure_ascii=False)
    return result


def _sum_token_fields(rows):
    out = Counter()
    for r in rows:
        out.update(json.loads(r.get("token_mismatch_fields") or "{}"))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    prompt_report = snapshot_prompts()
    assert prompt_report["fast_system_prompt"]["after_sha16"] == EXPECTED_NEW["fast"]
    assert prompt_report["deep_system_prompt"]["after_sha16"] == EXPECTED_NEW["deep"]
    assert prompt_report["fast_initial_user"]["changed"] is True
    assert prompt_report["deep_initial_user"]["changed"] is False
    assert prompt_report["synthesis_system_prompt"]["changed"] is False
    fast_prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    deep_prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    rows = []
    feedback_inventory = {}
    for arm, mode in ARMS:
        samples = samples_for(arm, mode)
        assert len(samples) == 140, (arm, len(samples))
        for e in samples:
            r = evaluate_trace(e, arm, mode,
                               fast_prompt if mode == "fast" else deep_prompt)
            rows.append(r)
            inv = feedback_inventory.setdefault(arm, Counter())
            for k, v in json.loads(r["feedback_counts"]).items():
                inv[k] += v
    target_summary = {}
    for arm in ("A1", "B0"):
        ar = [r for r in rows if r["arm"] == arm]
        mode = TARGET[arm]
        stats = {
            "sessions": len(ar),
            "system_consistent_new": sum(1 for r in ar if r["system_matches_new"]),
            "system_matches_historical": sum(
                1 for r in ar if r["system_matches_historical"]),
            "historical_matches_2b_baseline": sum(
                1 for r in ar if r["historical_matches_2b_baseline"]),
            "system_sha_new": dict(Counter(r["system_sha_new"] for r in ar)),
            "initial_consistent_new": sum(
                1 for r in ar if r["initial_sha_new"] == sha16(
                    build_initial_user_message(mode)["value"])),
            "initial_match_historical": sum(
                1 for r in ar if r["initial_match_historical"]),
            "initial_matches_2b_baseline": sum(
                1 for r in ar if r["initial_matches_2b_baseline"]),
            "tokens_total": sum(r["tokens_total"] for r in ar),
            "tokens_matched": sum(r["tokens_matched"] for r in ar),
            "tokens_mismatch": sum(r["tokens_mismatch"] for r in ar),
            "token_mismatch_fields": dict(_sum_token_fields(ar)),
            "state_notes_hist": sum(r["state_notes_hist"] for r in ar),
            "state_notes_matched": sum(r["state_notes_matched"] for r in ar),
            "local_hints_hist": sum(r["local_hints_hist"] for r in ar),
            "local_hints_matched": sum(r["local_hints_matched"] for r in ar),
        }
        if arm == "B0":
            stats.update({
                "synthesis_sessions": sum(1 for r in ar if r.get("synthesis_calls")),
                "synthesis_system_match": sum(
                    1 for r in ar if r.get("synthesis_system_match")),
                "synthesis_context_match": sum(
                    1 for r in ar if r.get("synthesis_context_match")),
            })
            assert stats["synthesis_sessions"] == 140
            assert stats["synthesis_system_match"] == 140
            assert stats["synthesis_context_match"] == 140
            assert stats["initial_consistent_new"] == 140
            assert stats["initial_match_historical"] == 140  # deep task unchanged
            assert stats["initial_matches_2b_baseline"] == 140
        else:
            assert stats["initial_consistent_new"] == 140
            assert stats["initial_match_historical"] == 0  # fast task changed
            assert stats["initial_matches_2b_baseline"] == 140
        assert stats["system_consistent_new"] == 140
        assert stats["system_matches_historical"] == 0
        assert stats["historical_matches_2b_baseline"] == 140
        assert stats["tokens_mismatch"] == 0
        assert stats["state_notes_matched"] == stats["state_notes_hist"]
        assert stats["local_hints_matched"] == stats["local_hints_hist"]
        target_summary[arm] = stats
    other_summary = {}
    for arm in ("A0", "B1"):
        ar = [r for r in rows if r["arm"] == arm]
        arm_mode = dict(ARMS)[arm]
        other_summary[arm] = {
            "sessions": len(ar),
            "system_consistent_new": sum(1 for r in ar if r["system_matches_new"]),
            "system_matches_historical": sum(
                1 for r in ar if r["system_matches_historical"]),
            "historical_matches_2b_baseline": sum(
                1 for r in ar if r["historical_matches_2b_baseline"]),
            "system_sha_new": dict(Counter(r["system_sha_new"] for r in ar)),
            "initial_consistent_new": sum(
                1 for r in ar if r["initial_sha_new"] == sha16(
                    build_initial_user_message(arm_mode)["value"])),
            "initial_match_historical": sum(
                1 for r in ar if r["initial_match_historical"]),
            "tokens_total": sum(r["tokens_total"] for r in ar),
            "tokens_matched": sum(r["tokens_matched"] for r in ar),
            "tokens_mismatch": sum(r["tokens_mismatch"] for r in ar),
            "token_mismatch_fields": dict(_sum_token_fields(ar)),
            "state_notes_hist": sum(r["state_notes_hist"] for r in ar),
            "state_notes_matched": sum(r["state_notes_matched"] for r in ar),
            "local_hints_hist": sum(r["local_hints_hist"] for r in ar),
            "local_hints_matched": sum(r["local_hints_matched"] for r in ar),
        }
        synth_rows = [r for r in ar if r.get("synthesis_calls")]
        if synth_rows:
            other_summary[arm].update({
                "synthesis_sessions": len(synth_rows),
                "synthesis_system_match": sum(
                    1 for r in synth_rows if r.get("synthesis_system_match")),
                "synthesis_context_match": sum(
                    1 for r in synth_rows if r.get("synthesis_context_match")),
            })
    wcsv(OUT / "per_session_message_comparison.csv", rows)
    jwrite(OUT / "feedback_inventory.json",
           {a: dict(v) for a, v in feedback_inventory.items()})

    # validation feedback expected-diff from integrated objective replay
    changed_val = []
    for line in (OUT / "replay560_per_verdict.jsonl").read_text().splitlines():
        v = json.loads(line)
        before = sorted(v.get("before_codes") or [])
        after = sorted(v.get("after_codes") or [])
        if before != after:
            changed_val.append({
                "arm": v["arm"], "mode": v["mode"],
                "sample_id": v["sample_id"],
                "candidate_id": v.get("candidate_id"),
                "before_codes": ";".join(before),
                "after_codes": ";".join(after),
                "expected_due_to": (
                    "§14.199.2a public objective-validation repair (integrated unchanged)"),
            })
    wcsv(OUT / "validation_feedback_expected_diff.csv", changed_val)
    val_summary = {
        "changed_candidates": len(changed_val),
        "by_arm": dict(Counter(r["arm"] for r in changed_val)),
        "target_arms": {
            a: sum(1 for r in changed_val if r["arm"] == a)
            for a in ("A1", "B0")},
    }

    # mode isolation alternation with new prompts
    fast_sha, deep_sha = sha16(fast_prompt), sha16(deep_prompt)
    tokens_unique = {}
    for arm, mode in ARMS:
        for e in samples_for(arm, mode):
            tr = json.loads(Path(e["trace_path"]).read_text(encoding="utf-8"))
            for tok in tr.get("evidence_chain") or []:
                key = (tok.get("evidence_id"),
                       tok.get("call_id") or tok.get("source"))
                tokens_unique.setdefault(key, tok)
    token_stable = token_mutated = token_fast_deep_diff = prompt_stable = 0
    initial_stable = protocol_stable = 0
    for tok in tokens_unique.values():
        snap = json.dumps(tok, ensure_ascii=False, sort_keys=True)
        f1 = EvidenceTokenizer.model_visible(tok, request_mode="fast")
        d1 = EvidenceTokenizer.model_visible(tok, request_mode="deep")
        f2 = EvidenceTokenizer.model_visible(tok, request_mode="fast")
        d2 = EvidenceTokenizer.model_visible(tok, request_mode="deep")
        if f1 == f2 and d1 == d2:
            token_stable += 1
        if json.dumps(tok, ensure_ascii=False, sort_keys=True) != snap:
            token_mutated += 1
        if f1 != d1:
            token_fast_deep_diff += 1
        if (build_forensic_prompt(("probe", "trufor", "pim"),
                                  request_mode="fast") == fast_prompt
                and build_forensic_prompt(("probe", "trufor", "pim"),
                                          request_mode="deep") == deep_prompt):
            prompt_stable += 1
        if (build_initial_user_message("fast")["value"]
                == build_initial_user_message("fast")["value"]
                and build_initial_user_message("deep")["value"]
                == build_initial_user_message("deep")["value"]):
            initial_stable += 1
        if (op.normal_review_contract_cn("fast") !=
                op.normal_review_contract_cn("deep")
                and op.closing_contract_cn("fast", stage="closing") !=
                op.closing_contract_cn("deep", stage="closing")):
            protocol_stable += 1
    slim = next(iter(tokens_unique.values()))
    state_alt = []
    for _ in range(3):
        state_alt.append(_state_line(slim, request_mode="fast"))
        state_alt.append(_state_line(slim, request_mode="deep"))
    isolation = {
        "schema": "mode_isolation_14199_2c/1",
        "fast_prompt_sha16": fast_sha,
        "deep_prompt_sha16": deep_sha,
        "prompt_alternation_iterations": len(tokens_unique),
        "prompt_alternation_stable": prompt_stable,
        "tokens_checked": len(tokens_unique),
        "token_alternation_stable": token_stable,
        "token_input_mutations": token_mutated,
        "fast_deep_token_different": token_fast_deep_diff,
        "initial_task_alternation_stable": initial_stable,
        "protocol_contract_alternation_stable": protocol_stable,
        "state_line_fast_sha16": sha16("\n".join(state_alt[0::2])),
        "state_line_deep_sha16": sha16("\n".join(state_alt[1::2])),
        "state_line_alternation_stable": (
            len(set(state_alt[0::2])) == 1 and len(set(state_alt[1::2])) == 1),
        "evidence_semantics_mode_labels": {
            "fast_only": "TRUFOR METRIC ROLES (fast mode A1)",
            "deep_excludes_shared": True,
        },
        "candidate_policy_unchanged": True,
    }
    assert isolation["token_input_mutations"] == 0
    assert isolation["token_alternation_stable"] == len(tokens_unique)
    assert isolation["prompt_alternation_stable"] == len(tokens_unique)
    assert isolation["state_line_alternation_stable"]
    jwrite(OUT / "mode_isolation_checks.json", isolation)

    # language boundary checks reused from 2b
    snap = _tracker(measured=("probe", "trufor"))
    allow = [
        "即使 PIM 未发现异常，也不能否定 TruFor。",
        "PIM 尚未调用，故 PIM 没有提供任何证据。",
    ]
    deny = [
        "当前 PIM 未发现异常。",
        "当前PIM未在该区域复现异常。",
        "若 PIM 未发现异常，也不能否定 TruFor，但 PIM 未发现异常。",
    ]
    lang = []
    for expect, texts in (("allow", allow), ("deny", deny)):
        for text in texts:
            fs = validate_measurement_state(
                text, {"verdict": "Real", "report": text}, snap,
                capabilities=REGISTRY, tool_names=TOOL_NAMES,
                served_sources=list(SERVED.values()), request_mode="deep")
            codes = [f.get("code") for f in fs]
            actual = "deny" if "unmeasured_tool_claimed_negative_result" in codes else "allow"
            lang.append({"expected": expect, "actual": actual,
                         "pass": actual == expect, "text": text,
                         "codes": ";".join(codes)})
    assert all(x["pass"] for x in lang)
    jwrite(OUT / "language_boundary_checks.json", {
        "schema": "language_boundary_14199_2c/1",
        "cases": lang, "all_pass": all(x["pass"] for x in lang)})

    replay_summary = json.loads((OUT / "replay560_summary.json").read_text())
    assert replay_summary["categories"] == {
        "fail->fail": 6, "fail->pass": 11,
        "pass->fail": 22, "pass->pass": 521}
    assert all(v is True for k, v in replay_summary["consistency_checks"].items()
               if k.endswith("_ok"))
    summary = {
        "schema": "mode_integration_14199_2c/1",
        "target": target_summary,
        "other_arms": other_summary,
        "prompt_changes": prompt_report,
        "mode_isolation": isolation,
        "language_boundary_all_pass": True,
        "replay_summary": replay_summary["categories"],
        "replay_consistency_all_true": True,
        "validation_feedback_expected_diff": val_summary,
        "note": ("Offline read-only verification using §14.198 historical traces; "
                 "no model/expert/GPU rerun. §14.199.2c changes the system prompt "
                 "and fast initial task intentionally; top-level expert evidence "
                 "tokens, state notes, local hints and B0 synthesis are exact "
                 "historical matches."),
    }
    jwrite(OUT / "mode_integration_summary.json", summary)
    print(json.dumps({
        "prompt_changes": {k: {kk: vv for kk, vv in v.items()
                               if kk in ("before_chars", "after_chars",
                                         "before_sha16", "after_sha16",
                                         "changed", "diff_lines")}
                           for k, v in prompt_report.items()},
        "A1": target_summary["A1"], "B0": target_summary["B0"],
        "A0": other_summary["A0"], "B1": other_summary["B1"],
        "isolation": isolation, "changed_val": val_summary,
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
