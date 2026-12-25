#!/usr/bin/env python3
"""§14.199.4 B2 deep-mode isolation verification.

Compares e7e47024 baseline code with the §14.199.4 working tree for: deep
system prompt, initial task, synthesis system prompt, all deep evidence packs
from the 140 B2 traces, deep state notes, and deep local-evidence hints.
Read-only; no model/expert/GPU execution.
"""
from __future__ import annotations

import copy
import glob
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
OUT = ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225/analysis"
BASE_PROMPTS = ROOT / "sft_data/controller_protocol_cleanup_14199_2c_20261225/prompt_after"
B2_TRACES = sorted(glob.glob(str(
    ROOT / "sft_data/full_regression_14199_3_20261225/deep/B2/*/traces/*.json")))
sys.path.insert(0, str(ROOT))

from experts.capabilities import load_registry  # noqa: E402
from mllm.message_builder import (  # noqa: E402
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
from mllm.initial_context import DEEP_INITIAL_TASK  # noqa: E402
from state_machine.controller import ForensicStateMachine  # noqa: E402
from state_machine.evidence_tokenizer import EvidenceTokenizer  # noqa: E402
from state_machine.investigation_state import InvestigationTracker  # noqa: E402
import config  # noqa: E402
import re  # noqa: E402


def load_git_module(rel, name):
    src = subprocess.check_output(
        ["git", "show", f"e7e47024:{rel}"], cwd=str(ROOT), text=True)
    tmp = tempfile.mktemp(suffix="_" + name + ".py")
    Path(tmp).write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, tmp)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


old_ev = load_git_module("state_machine/evidence_tokenizer.py", "old_evtok_14199_4")
old_ctrl = load_git_module("state_machine/controller.py", "old_controller_14199_4")


class _FakeFSM:
    def __init__(self):
        self._capabilities = load_registry()
        self._call_by_source = {
            "probe_dino_expert": "probe",
            "trufor_expert": "trufor",
            "pim_expert": "pim",
        }
        self._request_mode = "deep"

    def _tool_id(self, source):
        return self._call_by_source.get(source, source)

    def _capability_key(self, source):
        b = self._capabilities.binding_for_source(source)
        return b.capability if b else None


def _served(meta):
    tbm = meta.get("tool_bindings") or {}
    tool_names = {str(v.get("expert")): str(k) for k, v in tbm.items()
                  if isinstance(v, dict) and v.get("expert")}
    served = [str(x) for x in (meta.get("available_experts") or [])]
    if not served:
        served = list(tool_names)
    for source in served:
        if source not in tool_names:
            b = load_registry().binding_for_source(source)
            tool_names[source] = b.call_id if b else source
    return served, tool_names


def main():
    before_deep = (BASE_PROMPTS / "deep_system_prompt.txt").read_text(encoding="utf-8")
    after_deep = build_forensic_prompt(("probe", "trufor", "pim"),
                                       request_mode="deep")
    before_initial = (BASE_PROMPTS / "deep_initial_user.txt").read_text(encoding="utf-8")
    before_synth = (BASE_PROMPTS / "synthesis_system_prompt.txt").read_text(encoding="utf-8")
    result = {
        "schema": "deep_isolation_14199_4/1",
        "baseline_commit": "e7e47024",
        "prompt": {
            "before_chars": len(before_deep), "after_chars": len(after_deep),
            "before_sha16": hashlib.sha256(before_deep.encode()).hexdigest()[:16],
            "after_sha16": hashlib.sha256(after_deep.encode()).hexdigest()[:16],
            "byte_equal": before_deep == after_deep,
        },
        "initial_task": {
            "saved_file_matches_image_plus_task":
                before_initial == "<image>\n" + DEEP_INITIAL_TASK,
            "task_chars": len(DEEP_INITIAL_TASK),
            "task_sha16": hashlib.sha256(
                DEEP_INITIAL_TASK.encode()).hexdigest()[:16],
        },
        "synthesis_prompt": {
            "before_sha16": hashlib.sha256(before_synth.encode()).hexdigest()[:16],
            "after_sha16": hashlib.sha256(
                INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT.encode()).hexdigest()[:16],
            "byte_equal": before_synth == INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
        },
    }
    fsm = _FakeFSM()
    old_fsm = object.__new__(old_ctrl.ForensicStateMachine)
    old_fsm._capabilities = fsm._capabilities
    old_fsm._call_by_source = fsm._call_by_source
    old_fsm._request_mode = "deep"
    old_fsm._tool_id = fsm._tool_id
    old_fsm._capability_key = fsm._capability_key

    ev_tokens_total = 0
    ev_old_new_mismatch = 0
    ev_actual_mismatch = 0
    state_total = 0
    state_current_mismatch = 0
    state_old_mismatch = 0
    state_old_new_mismatch = 0
    local_hint_total = 0
    local_hint_current_mismatch = 0
    local_hint_old_mismatch = 0
    mismatches = []
    for path in B2_TRACES:
        trace = json.loads(Path(path).read_text(encoding="utf-8"))
        meta = trace.get("metadata") or {}
        served, tool_names = _served(meta)
        by_eid = {str(t.get("evidence_id")): t
                  for t in (trace.get("evidence_chain") or [])
                  if isinstance(t, dict) and t.get("evidence_id")}
        visible_tokens = []
        measured = {}
        conv = trace.get("conversations") or []
        assistant_turn = 0
        assistant_had_call = []
        served_order = ["probe_dino_expert", "trufor_expert", "pim_expert"]
        served = [s for s in served_order if s in served] or served
        served_map = {tool_names.get(s, s): s for s in served}
        for idx, msg in enumerate(conv):
            if (isinstance(msg, dict)
                    and msg.get("from") in ("assistant", "gpt")):
                assistant_turn += 1
                assistant_had_call.append(bool(re.search(
                    r"<call_[A-Za-z0-9_]+", str(msg.get("value") or ""))))
                continue
            if not isinstance(msg, dict) or msg.get("from") != "user":
                continue
            value = str(msg.get("value") or "")
            stripped = value.lstrip()
            if stripped.startswith("{"):
                try:
                    pack = json.loads(stripped)
                except Exception:  # noqa: BLE001
                    pack = None
                if isinstance(pack, dict) and pack.get("evidence_id"):
                    eid = str(pack["evidence_id"])
                    ft = by_eid.get(eid)
                    if ft is None:
                        continue
                    visible_tokens.append(ft)
                    measured[str(ft.get("source") or "")] = eid
                    ev_tokens_total += 1
                    old_pack = json.dumps(
                        old_ev.EvidenceTokenizer.model_visible(
                            copy.deepcopy(ft), request_mode="deep"),
                        ensure_ascii=False)
                    new_pack = json.dumps(
                        EvidenceTokenizer.model_visible(
                            copy.deepcopy(ft), request_mode="deep"),
                        ensure_ascii=False)
                    if old_pack != new_pack:
                        ev_old_new_mismatch += 1
                        if len(mismatches) < 20:
                            mismatches.append({"kind": "evidence_old_new",
                                               "trace": path, "eid": eid})
                    if new_pack != value:
                        ev_actual_mismatch += 1
                        if len(mismatches) < 20:
                            mismatches.append({"kind": "evidence_actual",
                                               "trace": path, "eid": eid})
            elif value.startswith("[System: 本会话状态"):
                state_total += 1
                # Context was pushed at the start of the current model turn,
                # before that turn's expert call: expert_calls_used counts
                # call tags in earlier assistant turns, model_turns_used =
                # current assistant turn number.
                expert_used = max(0, len(visible_tokens) - 1)
                trk = InvestigationTracker(
                    load_registry(), served_map, turn=max(1, assistant_turn))
                call_id_by_source = {s: tool_names.get(s, s) for s in served}
                for tok in visible_tokens:
                    src = str(tok.get("source") or "")
                    if src not in call_id_by_source:
                        continue
                    trk.record_measurement(
                        call_id_by_source[src],
                        evidence_id=str(tok.get("evidence_id") or ""),
                        expert=src, token=tok,
                        turn=max(1, assistant_turn - 1))
                trk.update_execution_context(
                    request_mode="deep", phase="investigation",
                    tools_allowed=True, allowed_tools=["probe", "trufor", "pim"],
                    forced_closure=False,
                    expert_calls_used=expert_used,
                    expert_calls_limit=int(config.MAX_EXPERT_CALLS),
                    expert_calls_remaining=max(
                        0, int(config.MAX_EXPERT_CALLS) - expert_used),
                    model_turns_used=assistant_turn,
                    model_turns_limit=int(config.MAX_MODEL_TURNS),
                    model_turns_remaining=max(
                        0, int(config.MAX_MODEL_TURNS) - assistant_turn),
                    budget_exhausted=False, retest_allowed=False,
                    review_protocol_mode=None, restriction_reason=None,
                    forcing_reason=None)
                cur_note = ForensicStateMachine._state_note(
                    visible_tokens, served, measured,
                    tool_names=tool_names, request_mode="deep", tracker=trk)
                old_note = old_ctrl.ForensicStateMachine._state_note(
                    visible_tokens, served, measured,
                    tool_names=tool_names, request_mode="deep", tracker=trk)
                if cur_note != value:
                    state_current_mismatch += 1
                    if len(mismatches) < 20:
                        mismatches.append({"kind": "state_current",
                                           "trace": path, "turn": assistant_turn,
                                           "diff": [a for a in cur_note.splitlines()
                                                    if a not in value.splitlines()][:3],
                                           "missing": [a for a in value.splitlines()
                                                       if a not in cur_note.splitlines()][:3]})
                if old_note != value:
                    state_old_mismatch += 1
                if cur_note != old_note:
                    state_old_new_mismatch += 1
                    if len(mismatches) < 20:
                        mismatches.append({"kind": "state_old_new",
                                           "trace": path})
            elif value.startswith("[System: 深判局部证据提示："):
                local_tok = None
                for ft in reversed(visible_tokens):
                    if (ft.get("capability") == "local_manipulation"
                            or str(ft.get("source")) in
                            ("trufor_expert", "pim_expert")):
                        local_tok = ft
                        break
                if local_tok is None:
                    continue
                source = str(local_tok.get("source"))
                local_hint_total += 1
                cur_hint = ForensicStateMachine._deep_local_evidence_note(
                    fsm, visible_tokens, source)
                old_hint = old_ctrl.ForensicStateMachine._deep_local_evidence_note(
                    old_fsm, visible_tokens, source)
                if not cur_hint or cur_hint.get("note") != value:
                    local_hint_current_mismatch += 1
                    if len(mismatches) < 20:
                        mismatches.append({"kind": "local_current",
                                           "trace": path})
                if not old_hint or old_hint.get("note") != value:
                    local_hint_old_mismatch += 1
                    if len(mismatches) < 20:
                        mismatches.append({"kind": "local_old",
                                           "trace": path})
    result["b2_traces"] = len(B2_TRACES)
    result["evidence_packs"] = {
        "total": ev_tokens_total,
        "old_vs_new_mismatches": ev_old_new_mismatch,
        "current_vs_stored_trace_mismatches": ev_actual_mismatch,
    }
    result["state_notes"] = {
        "total": state_total,
        "old_vs_new_mismatches": state_old_new_mismatch,
        "stored_trace_mismatches_old": state_old_mismatch,
        "stored_trace_mismatches_current": state_current_mismatch,
        "reconstruction_note": (
            "Verifier reconstructs each state with InvestigationTracker and the "
            "controller execution_context (turn/expert budget), then compares "
            "old baseline, current code and the stored trace note."),
    }
    result["local_evidence_hints"] = {
        "total": local_hint_total,
        "current_vs_stored_trace_mismatches": local_hint_current_mismatch,
        "old_vs_stored_trace_mismatches": local_hint_old_mismatch,
    }
    result["mismatches"] = mismatches
    result["isolated"] = (
        before_deep == after_deep
        and before_initial == "<image>\n" + DEEP_INITIAL_TASK
        and before_synth == INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
        and ev_old_new_mismatch == 0 and ev_actual_mismatch == 0
        and state_old_new_mismatch == 0
        and local_hint_current_mismatch == 0 and local_hint_old_mismatch == 0
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "deep_isolation_14199_4.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
