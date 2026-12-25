#!/usr/bin/env python3
"""Stage-0 runtime fingerprint for §14.199.7 version comparison.

Runs inside one code root (current A3/B2 or the restored A1 runtime) and
regenerates model-visible prompt / initial-message / evidence-token / state-note
fingerprints from selected historical traces.  Read-only; no model/expert/GPU.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path


def sha16(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--mode", choices=("fast", "deep"), required=True)
    ap.add_argument("--traces", type=Path, nargs="+", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root))
    # Make sure imports resolve to this runtime, never a neighboring checkout.
    from experts.capabilities import load_registry  # noqa: E402
    from mllm.initial_context import initial_user_task, build_initial_user_message  # noqa: E402
    from mllm.message_builder import (  # noqa: E402
        INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT, build_forensic_prompt)
    from state_machine.controller import ForensicStateMachine  # noqa: E402
    from state_machine.evidence_tokenizer import EvidenceTokenizer  # noqa: E402
    from state_machine.investigation_state import InvestigationTracker  # noqa: E402
    import config  # noqa: E402
    import mllm.message_builder as mb  # noqa: E402
    import state_machine.controller as ctrl_mod  # noqa: E402
    import state_machine.evidence_tokenizer as ev_mod  # noqa: E402

    assert Path(mb.__file__).resolve().is_relative_to(root), mb.__file__
    assert Path(ctrl_mod.__file__).resolve().is_relative_to(root), ctrl_mod.__file__
    assert Path(ev_mod.__file__).resolve().is_relative_to(root), ev_mod.__file__

    sys_prompt = build_forensic_prompt(("probe", "trufor", "pim"),
                                       request_mode=args.mode)
    initial_msg = build_initial_user_message(args.mode)
    initial_task = initial_user_task(args.mode)
    synth = INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT

    registry = load_registry()

    class _FakeFSM:
        def __init__(self):
            self._capabilities = registry
            self._call_by_source = {
                "probe_dino_expert": "probe",
                "trufor_expert": "trufor",
                "pim_expert": "pim",
            }
            self._request_mode = args.mode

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
                b = registry.binding_for_source(source)
                tool_names[source] = b.call_id if b else source
        return served, tool_names

    fsm = _FakeFSM()
    out = {
        "schema": "eval260_runtime_fingerprint_14199_7/1",
        "root": str(root),
        "mode": args.mode,
        "module_file": str(Path(mb.__file__).resolve()),
        "prompt": {
            "chars": len(sys_prompt), "sha16": sha16(sys_prompt),
            "sha256": hashlib.sha256(sys_prompt.encode("utf-8")).hexdigest(),
        },
        "initial_task": {
            "chars": len(initial_task), "sha16": sha16(initial_task),
            "sha256": hashlib.sha256(initial_task.encode("utf-8")).hexdigest(),
        },
        "initial_message": {
            "chars": len(initial_msg.get("value") or ""),
            "sha16": sha16(initial_msg.get("value") or ""),
            "value": initial_msg.get("value"),
        },
        "synthesis": {
            "chars": len(synth), "sha16": sha16(synth),
            "sha256": hashlib.sha256(synth.encode("utf-8")).hexdigest(),
        },
        "traces": [],
    }

    for trace_arg in args.traces:
        path = trace_arg.resolve()
        trace = json.loads(path.read_text(encoding="utf-8"))
        meta = trace.get("metadata") or {}
        served, tool_names = _served(meta)
        by_eid = {str(t.get("evidence_id")): t
                  for t in (trace.get("evidence_chain") or [])
                  if isinstance(t, dict) and t.get("evidence_id")}
        conv = trace.get("conversations") or []
        visible_tokens = []
        measured = {}
        assistant_turn = 0
        token_fps = []
        state_fps = []
        state_mismatches = []
        state_notes_replayed = 0
        served_order = ["probe_dino_expert", "trufor_expert", "pim_expert"]
        served = [s for s in served_order if s in served] or served
        served_map = {tool_names.get(s, s): s for s in served}
        for msg in conv:
            if not isinstance(msg, dict):
                continue
            if msg.get("from") in ("assistant", "gpt"):
                assistant_turn += 1
                continue
            if msg.get("from") != "user":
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
                    try:
                        regen = EvidenceTokenizer.model_visible(
                            copy.deepcopy(ft), request_mode=args.mode)
                        ok = True
                        err = None
                    except Exception as exc:  # noqa: BLE001
                        regen = None
                        ok = False
                        err = f"{type(exc).__name__}: {exc}"
                    token_fps.append({
                        "evidence_id": eid,
                        "source": ft.get("source"),
                        "stored_sha16": sha16(json.dumps(pack, ensure_ascii=False,
                                                         sort_keys=True)),
                        "regen_ok": ok,
                        "regen_sha16": sha16(json.dumps(regen, ensure_ascii=False,
                                                       sort_keys=True)) if ok else None,
                        "regen_model_delivered": (regen or {}).get("model_delivered")
                        if isinstance(regen, dict) else None,
                        "error": err,
                    })
            elif value.startswith("[System: 本会话状态"):
                expert_used = max(0, len(visible_tokens) - 1)
                trk = InvestigationTracker(
                    registry, served_map, turn=max(1, assistant_turn))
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
                    request_mode=args.mode, phase="investigation",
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
                try:
                    regen_note = ForensicStateMachine._state_note(
                        visible_tokens, served, measured,
                        tool_names=tool_names, request_mode=args.mode,
                        tracker=trk)
                    ok = True
                    err = None
                except Exception as exc:  # noqa: BLE001
                    regen_note = None
                    ok = False
                    err = f"{type(exc).__name__}: {exc}"
                state_notes_replayed += 1
                match = ok and regen_note == value
                if not match and len(state_mismatches) < 5:
                    state_mismatches.append({
                        "turn": assistant_turn,
                        "stored_sha16": sha16(value),
                        "regen_sha16": sha16(regen_note) if ok else None,
                        "regen_error": err,
                    })
                state_fps.append({
                    "turn": assistant_turn,
                    "stored_sha16": sha16(value),
                    "regen_ok": ok,
                    "regen_sha16": sha16(regen_note) if ok else None,
                    "exact_match": match,
                })
        out["traces"].append({
            "trace_file": path.name,
            "trace_path": str(path),
            "sample_id": trace.get("sample_id"),
            "n_evidence_tokens": len(token_fps),
            "all_regen_ok": all(t["regen_ok"] for t in token_fps),
            "token_fingerprints": token_fps,
            "n_state_notes": len(state_fps),
            "state_exact_matches": sum(1 for s in state_fps if s["exact_match"]),
            "state_regen_ok": sum(1 for s in state_fps if s["regen_ok"]),
            "state_mismatches": state_mismatches,
            "state_fingerprints": state_fps,
        })
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8")
    print(f"fingerprint {args.mode} {len(out['traces'])} traces -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
