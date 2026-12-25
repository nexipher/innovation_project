#!/usr/bin/env python3
"""§14.199.6 BG-01 offline verification on the six §14.199.5 A3 Uncertain traces.

Reads existing traces only; no model/expert/GPU rerun.  For each state note
actually shown to the model, compare its visible budget line with the live
controller counters at that point (model/assistant turns already generated and
expert calls already executed), and compute the corrected note budget under
the BG-01 fix.  The trace trajectory/decisions are not altered.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
AUDIT5 = (ROOT / "sft_data/final_validation_fixes_14199_5_20261225/"
          "analysis/abstention_audit_14199_5.json")
OUT = ROOT / "sft_data/final_validation_fixes_14199_6_20261225/analysis"
MAX_TURNS = 6
MAX_EXPERTS = 5

BUDGET_RE = re.compile(
    r"剩余预算：专家调用 (\d+)/(\d+)，模型轮次 (\d+)/(\d+)（预算(未耗尽|已耗尽)）；"
    r"动作权限：([^。]+)。")
LIMIT_LINE_RE = re.compile(
    r"剩余预算：专家调用 (\d+)/(\d+)，模型轮次 (\d+)/(\d+)（预算(未耗尽|已耗尽)）；")


def _json_write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def _visible_from_note(note: str):
    m = BUDGET_RE.search(note)
    if not m:
        return None
    return {
        "expert_calls_remaining": int(m.group(1)),
        "expert_calls_limit": int(m.group(2)),
        "model_turns_remaining": int(m.group(3)),
        "model_turns_limit": int(m.group(4)),
        "budget_label": m.group(5),
        "action": m.group(6),
    }


def _corrected_note(note: str, actual: dict):
    m = BUDGET_RE.search(note)
    if not m:
        return note, None
    remaining = actual["expert_calls_remaining"]
    limit = actual["expert_calls_limit"]
    turn_rem = actual["model_turns_remaining"]
    turn_lim = actual["model_turns_limit"]
    budget_label = "已耗尽" if actual["budget_exhausted"] else "未耗尽"
    action = m.group(6)
    if actual["budget_exhausted"] or not actual["tools_allowed"]:
        action = "只能重写/输出裁决，当前不可调用工具"
    fixed_line = (
        f"剩余预算：专家调用 {remaining}/{limit}，模型轮次 {turn_rem}/{turn_lim}"
        f"（预算{budget_label}）；动作权限：{action}。")
    fixed = (note[:m.start()] + fixed_line + note[m.end():])
    corrected = {
        "expert_calls_remaining": remaining,
        "expert_calls_limit": limit,
        "model_turns_remaining": turn_rem,
        "model_turns_limit": turn_lim,
        "budget_label": budget_label,
        "action": action,
    }
    return fixed, corrected


def main():
    audit = json.loads(AUDIT5.read_text(encoding="utf-8"))
    rows = []
    session_rows = []
    for case in audit["cases"]:
        sid = case["sample_id"]
        trace_path = case["trace_path"]
        trace = json.loads(Path(trace_path).read_text(encoding="utf-8"))
        meta = trace["metadata"]
        final_ctx = ((meta.get("investigation_state") or {})
                     .get("execution_context") or {})
        model_turns = 0
        expert_calls = 0
        notes = []
        # Traverse the actual delivered conversation in order.  An assistant
        # message consumes one model turn; a delivered evidence token (measured
        # or failed) follows one executed expert call.  These six traces have
        # no pre-execution duplicate skip or refused call.
        for conv_index, turn in enumerate(trace.get("conversations") or []):
            if turn.get("from") == "gpt":
                model_turns += 1
                continue
            if turn.get("from") != "user":
                continue
            value = str(turn.get("value") or "")
            parsed = None
            if value.lstrip().startswith("{"):
                try:
                    parsed = json.loads(value)
                except Exception:
                    parsed = None
            if (isinstance(parsed, dict)
                    and parsed.get("evidence_id")
                    and parsed.get("expert")):
                expert_calls += 1
                continue
            if "当前阶段/权限" not in value or "剩余预算：" not in value:
                continue
            visible = _visible_from_note(value)
            if not visible:
                continue
            actual_expert_rem = max(0, MAX_EXPERTS - expert_calls)
            actual_model_rem = max(0, MAX_TURNS - model_turns)
            tools_allowed = bool(
                (case.get("actual_remaining_at_finish") or {}).get(
                    "budget_exhausted") is not True)
            actual = {
                "model_turns_used": model_turns,
                "model_turns_remaining": actual_model_rem,
                "model_turns_limit": MAX_TURNS,
                "expert_calls_used": expert_calls,
                "expert_calls_remaining": actual_expert_rem,
                "expert_calls_limit": MAX_EXPERTS,
                "budget_exhausted": bool(
                    actual_expert_rem <= 0 or actual_model_rem <= 0),
                "tools_allowed": tools_allowed,
            }
            _, corrected = _corrected_note(value, actual)
            stale_fields = []
            if visible["expert_calls_remaining"] != actual_expert_rem:
                stale_fields.append("expert_calls_remaining")
            if visible["model_turns_remaining"] != actual_model_rem:
                stale_fields.append("model_turns_remaining")
            if visible["budget_label"] != corrected["budget_label"]:
                stale_fields.append("budget_label")
            if visible["action"] != corrected["action"]:
                stale_fields.append("action")
            note_row = {
                "sample_id": sid,
                "trace_path": trace_path,
                "conversation_index": conv_index,
                "model_turns_used": model_turns,
                "expert_calls_used": expert_calls,
                "visible_expert_remaining": visible["expert_calls_remaining"],
                "visible_expert_limit": visible["expert_calls_limit"],
                "visible_model_remaining": visible["model_turns_remaining"],
                "visible_model_limit": visible["model_turns_limit"],
                "visible_budget_label": visible["budget_label"],
                "visible_action": visible["action"],
                "actual_expert_remaining": actual_expert_rem,
                "actual_expert_limit": MAX_EXPERTS,
                "actual_model_remaining": actual_model_rem,
                "actual_model_limit": MAX_TURNS,
                "actual_budget_label": corrected["budget_label"],
                "actual_action": corrected["action"],
                "stale_fields": ";".join(stale_fields),
                "stale": bool(stale_fields),
                "visible_raw_line": (
                    (LIMIT_LINE_RE.search(value) or [None])[0]
                    if hasattr(LIMIT_LINE_RE.search(value), "__getitem__")
                    else None),
            }
            # Raw visible line extraction (regex.Match is not subscriptable).
            mm = LIMIT_LINE_RE.search(value)
            note_row["visible_raw_line"] = mm.group(0) if mm else None
            note_row["corrected_raw_line"] = (
                f"剩余预算：专家调用 {actual_expert_rem}/{MAX_EXPERTS}，"
                f"模型轮次 {actual_model_rem}/{MAX_TURNS}"
                f"（预算{corrected['budget_label']}）；动作权限："
                f"{corrected['action']}。")
            notes.append(note_row)
            rows.append(note_row)
        session_rows.append({
            "sample_id": sid,
            "trace_path": trace_path,
            "executed_order": case.get("A3_executed_order"),
            "model_turn_count_final": meta.get("model_turn_count"),
            "expert_call_count_final": meta.get("expert_call_count"),
            "state_notes_n": len(notes),
            "stale_notes_n": sum(1 for n in notes if n["stale"]),
            "expert_budget_stale_n": sum(
                1 for n in notes
                if "expert_calls_remaining" in n["stale_fields"]),
            "model_budget_stale_n": sum(
                1 for n in notes
                if "model_turns_remaining" in n["stale_fields"]),
            "final_snapshot_expert_remaining": final_ctx.get(
                "expert_calls_remaining"),
            "final_snapshot_model_remaining": final_ctx.get(
                "model_turns_remaining"),
            "final_snapshot_budget_exhausted": final_ctx.get(
                "budget_exhausted"),
            "notes": notes,
        })
    summary = {
        "schema": "bg01_offline_replay_14199_6/1",
        "scope": ("§14.199.5 six active A3 Uncertain traces; read-only, "
                  "no model/expert rerun; before=recorded visible state note, "
                  "after=BG-01 corrected counters/action for the same turn"),
        "limits": {"max_model_turns": MAX_TURNS,
                    "max_expert_calls": MAX_EXPERTS},
        "sessions_n": len(session_rows),
        "state_notes_n": len(rows),
        "stale_notes_n": sum(1 for r in rows if r["stale"]),
        "expert_budget_stale_notes_n": sum(
            1 for r in rows if "expert_calls_remaining" in r["stale_fields"]),
        "model_budget_stale_notes_n": sum(
            1 for r in rows if "model_turns_remaining" in r["stale_fields"]),
        "sessions": session_rows,
    }
    _json_write(OUT / "bg01_offline_replay_14199_6.json", summary)
    with open(OUT / "bg01_offline_replay_14199_6.csv", "w", newline="",
              encoding="utf-8") as fh:
        fields = list(rows[0].keys()) if rows else []
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(json.dumps({
        k: summary[k] for k in (
            "sessions_n", "state_notes_n", "stale_notes_n",
            "expert_budget_stale_notes_n", "model_budget_stale_notes_n")},
        ensure_ascii=False, indent=1))
    for s in session_rows:
        print(s["sample_id"], s["executed_order"],
              "notes", s["state_notes_n"], "stale", s["stale_notes_n"])
        for n in s["notes"]:
            print("  ", n["visible_raw_line"], "=>", n["corrected_raw_line"])


if __name__ == "__main__":
    main()
