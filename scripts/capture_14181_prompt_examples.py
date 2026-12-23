#!/usr/bin/env python3
"""Capture actual A0/A1/A2 prompts, first planning and post-PROBE state notes."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_deep_state_visual_order_14181 as an  # noqa: E402
from utils.parser import Parser  # noqa: E402

SAMPLES = [
    "autosplice__44747__edited",
    "autosplice__67476__edited",
    "autosplice__55762__edited",
    "autosplice__51724__authentic",
    "eb_gen_026_bird__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95",
    "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",
    "autosplice__41587__edited",
    "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95",
    "columbia__canonxt_kodakdcs330_sub_11__edited",  # yellow rubber duck
    "columbia__canonxt_kodakdcs330_sub_19__edited",
]


def _state_notes_with_context(trace: dict):
    meta = trace.get("metadata") or {}
    bindings = meta.get("tool_bindings") or {}
    expert_to_tool = {
        str(b.get("expert")): str(t)
        for t, b in bindings.items() if isinstance(b, dict) and b.get("expert")}
    for tool in ("probe", "trufor", "pim"):
        expert_to_tool.setdefault(tool, tool)
        expert_to_tool.setdefault(f"{tool}_expert", tool)
    measured = []
    failed = []
    notes = []
    for idx, turn in enumerate(trace.get("conversations") or []):
        if turn.get("from") != "user":
            continue
        val = str(turn.get("value") or "")
        if val.startswith('{"evidence_id"'):
            try:
                tok = json.loads(val)
            except Exception:  # noqa: BLE001
                tok = {}
            tool = expert_to_tool.get(str(tok.get("expert") or ""))
            status = str(tok.get("status") or "measured")
            if tool and status == "measured" and tool not in measured:
                measured.append(tool)
            elif tool and status == "failed" and tool not in failed:
                failed.append(tool)
            continue
        if not val.startswith("[System: 本会话状态"):
            continue
        notes.append({
            "turn_index": idx,
            "measured_before": list(measured),
            "failed_before": list(failed),
            "text": val,
        })
    return notes


def _pick_note(notes, predicate):
    for item in notes:
        if predicate(item):
            return item
    return None


def build_examples(exp: Path, ref: Path) -> dict:
    out = {"schema": "deep_state_visual_order_14181_examples/1", "arms": {}}
    for arm in an.ARMS:
        base = ref if arm in ("A0", "A1") else exp
        records = an._collect_records(arm, "60", base)
        arm_out = {}
        for sid in SAMPLES:
            rec = records.get(sid)
            if rec is None:
                # 16-only run or missing; still record absent
                arm_out[sid] = {"present": False}
                continue
            trace = an._load_trace_for_record(rec)
            meta = trace.get("metadata") or {}
            sp = meta.get("system_prompt")
            if isinstance(sp, dict):
                sp = sp.get("text")
            conv = trace.get("conversations") or []
            first_gpt = next(
                (str(t.get("value") or "") for t in conv
                 if t.get("from") in ("gpt", "assistant")), "")
            planning = Parser.parse_planning(first_gpt) or ""
            fields = Parser.parse_planning_fields(first_gpt)
            calls = Parser.executable_calls(
                first_gpt, known_tools={"probe", "trufor", "pim"})
            notes = _state_notes_with_context(trace)
            after_probe = _pick_note(
                notes, lambda n: n["measured_before"] == ["probe"])
            after_trufor = _pick_note(
                notes, lambda n: "trufor" in n["measured_before"]
                and "pim" not in n["measured_before"])
            after_pim = _pick_note(
                notes, lambda n: "pim" in n["measured_before"]
                and "trufor" not in n["measured_before"])
            after_both = _pick_note(
                notes, lambda n: "trufor" in n["measured_before"]
                and "pim" in n["measured_before"])
            fv = rec.get("first_verdict_attempt")
            evidence_summary = []
            for tok in trace.get("evidence_chain") or []:
                cands = []
                for cand in tok.get("candidate_regions") or []:
                    per = {}
                    for expert, data in (cand.get("per_source") or {}).items():
                        if isinstance(data, dict):
                            per[expert] = {
                                "mean_response": data.get("mean_response"),
                                "reliability": data.get("reliability"),
                                "bbox": data.get("bbox_normalized_1000")
                                or cand.get("bbox_normalized_1000"),
                            }
                    cands.append({
                        "candidate_id": cand.get("candidate_id"),
                        "bbox": cand.get("bbox_normalized_1000"),
                        "sources": cand.get("sources"),
                        "per_source": per,
                    })
                relations = []
                for rel in tok.get("candidate_spatial_relations") or []:
                    if isinstance(rel, dict):
                        relations.append({
                            "spatial_relation": rel.get("spatial_relation"),
                            "relation_type": rel.get("relation_type"),
                            "containment": rel.get("containment"),
                            "mask_iou": rel.get("mask_iou"),
                            "trufor_candidate_id": rel.get("trufor_candidate_id"),
                            "pim_candidate_id": rel.get("pim_candidate_id"),
                        })
                evidence_summary.append({
                    "source": tok.get("source"),
                    "status": tok.get("status", "measured"),
                    "raw_metric": tok.get("raw_metric"),
                    "region_normalized_1000": tok.get("region_normalized_1000"),
                    "measurement_scope": tok.get("measurement_scope"),
                    "candidates": cands,
                    "candidate_spatial_relations": relations,
                })
            arm_out[sid] = {
                "present": True,
                "trace_path": rec.get("trace_path"),
                "system_prompt": sp,
                "system_prompt_chars": len(sp or ""),
                "system_prompt_sha16": (
                    hashlib.sha256(sp.encode()).hexdigest()[:16] if sp else None),
                "first_assistant_raw": first_gpt,
                "first_planning": planning,
                "first_planning_fields": fields,
                "first_calls": [
                    {"tool": t, "bbox": b} for t, b in calls],
                "probe_state_note": after_probe,
                "trufor_state_note": after_trufor,
                "pim_state_note": after_pim,
                "both_local_state_note": after_both,
                "first_verdict_attempt": fv if isinstance(fv, dict) else None,
                "evidence_summary": evidence_summary,
                "report": rec.get("report"),
                "reasoning": rec.get("reasoning"),
                "final_verdict": {
                    "verdict": rec.get("verdict"),
                    "local_manipulation": rec.get("local_manipulation"),
                    "suspicious_regions": rec.get("suspicious_regions"),
                },
            }
        out["arms"][arm] = arm_out
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", type=Path, default=an.EXP_DEFAULT)
    ap.add_argument("--reference-dir", type=Path,
                    default=an.REF_14180_DEFAULT)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    exp = args.exp_dir.resolve()
    ref = args.reference_dir.resolve()
    out_path = args.out or (exp / "analysis" / "examples_14181.json")
    data = build_examples(exp, ref)
    out_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
