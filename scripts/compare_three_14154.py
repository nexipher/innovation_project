#!/usr/bin/env python3
"""Compare the §14.154 three-image validation run against §14.152 (C)."""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.parser import Parser
EXP154 = ROOT / "sft_data" / "deep_dual_investigation_14154_20261219"
RUN154 = EXP154 / "runs" / "three"
OUT = EXP154 / "analysis"
OLD_RECORDS = ROOT / "sft_data/deep_dual_investigation_14152_20261219/combined_60/records_60.json"
TARGET_IDS = [
    "columbia__canong3_kodakdcs330_sub_13__edited",
    "columbia__canong3_kodakdcs330_sub_18__edited",
    "eb_gen_016_letter_style_real__edited",
]
KNOWN_TOOLS = ("probe", "trufor", "pim")


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _cmd(args):
    try:
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                              timeout=20).stdout.strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def _load_trace(rec: dict) -> dict:
    path = Path(rec.get("trace_path") or "")
    if not path.is_absolute():
        path = ROOT / path
    return load_json(path) if path.exists() else {}


def _clip(text, limit=260):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _classify_user_message(value: str) -> str:
    text = str(value or "")
    if text.lstrip().startswith("{"):
        try:
            obj = json.loads(text)
            if isinstance(obj, dict) and obj.get("evidence_id"):
                return f"evidence:{obj.get('expert')}"
        except Exception:  # noqa: BLE001
            pass
    if "最终裁决一致性校验" in text:
        return ("final_validation_extra_feedback"
                if "唯一一次额外的 final-only" in text
                else "final_validation_feedback")
    if "LAST CHECK（返回调查阶段）" in text:
        return "last_check_return"
    if "LAST CHECK（深判证据覆盖复核）" in text:
        return "last_check_coverage_feedback"
    if "LAST CHECK" in text and "证据覆盖复核" in text:
        return "last_check_coverage_feedback"
    if "LAST CHECK（深判局部结案复核）" in text:
        return "last_check_local_feedback"
    if "LAST CHECK（深判结案一致性复核）" in text:
        return "last_check_closing_consistency_feedback"
    if "LAST CHECK（深判 Not tampered 候选复核）" in text:
        return "last_check_candidate_exclusion_feedback"
    if "LAST CHECK（深判结案补测复核）" in text:
        return "last_check_closing_gap_feedback"
    if "LAST CHECK（正式裁决纯重写）" in text:
        return "last_check_rewrite_feedback"
    if "LAST CHECK" in text:
        return "last_check_other_feedback"
    if "调查阶段结束" in text:
        return "phase_switch_to_formal"
    if "调查状态（客观记录" in text:
        return "state_note"
    if "深判局部证据提示" in text:
        return "deep_local_evidence_hint"
    if "局部证据复核提示" in text:
        return "local_followup_hint"
    if "取证资源" in text or "信息增益收敛" in text:
        return "budget_forced_conclusion_note"
    if "结案前检查" in text:
        return "preclose_feedback"
    if "证据覆盖检查" in text:
        return "coverage_feedback"
    if "结论字段检查" in text:
        return "certainty_feedback"
    if "最终裁决" in text and "schema:" in text:
        return "formal_schema_message"
    return "user_message"


def _parse_assistant(raw: str) -> dict:
    verdict = Parser.parse_verdict(raw or "") or {}
    calls = Parser.executable_calls(raw or "", KNOWN_TOOLS)
    finish = re.search(
        r"<finish_investigation>(.*?)</finish_investigation>",
        raw or "", re.S)
    reasoning = Parser.parse_reasoning(raw or "") or ""
    planning = Parser.parse_planning(raw or "") or ""
    item = {
        "action": "no_action",
        "calls": [name for name, _bbox in calls],
        "verdict": verdict.get("verdict"),
        "local_manipulation": verdict.get("local_manipulation"),
        "suspicious_regions": verdict.get("suspicious_regions") or [],
        "certainty": verdict.get("certainty"),
        "report": _clip(verdict.get("report"), 320),
        "reasoning": _clip(reasoning, 420),
        "planning": _clip(planning, 220),
        "finish_text": _clip(finish.group(1), 260) if finish else None,
        "raw_output": raw or "",
    }
    if verdict.get("verdict"):
        item["action"] = "formal_verdict"
    elif calls:
        item["action"] = "expert_call"
    elif finish:
        item["action"] = "finish_investigation"
    elif raw and raw.strip():
        item["action"] = "text_or_protocol"
    return item


def extract_session(rec: dict, trace: dict) -> dict:
    final = trace.get("final_verdict") or rec.get("final_verdict") or {}
    meta = trace.get("metadata") or {}
    phase = rec.get("phase_protocol") or meta.get("phase_protocol") or {}
    turn_counts = (phase.get("turn_counts") or rec.get("phase_turn_counts")
                   or {})
    evidence_chain = trace.get("evidence_chain") or []
    conv = trace.get("conversations") or []
    events = []
    assistant_turns = []
    feedback_examples = []
    assistant_no = 0
    for idx, turn in enumerate(conv):
        role = turn.get("from")
        value = turn.get("value") or ""
        if role == "gpt":
            assistant_no += 1
            parsed = _parse_assistant(value)
            parsed["assistant_turn"] = assistant_no
            parsed["conversation_index"] = idx
            assistant_turns.append(parsed)
            events.append({
                "conversation_index": idx,
                "assistant_turn": assistant_no,
                "role": role,
                "kind": parsed["action"],
                "tool": (parsed["calls"][0] if parsed["calls"] else None),
                "verdict": parsed["verdict"],
                "local_manipulation": parsed["local_manipulation"],
                "summary": (parsed["finish_text"] or parsed["reasoning"]
                            or parsed["report"] or ""),
            })
        else:
            kind = _classify_user_message(value)
            if kind.startswith("evidence:"):
                summary = value[:180]
            else:
                summary = _clip(value, 260)
            event = {
                "conversation_index": idx,
                "assistant_turn": assistant_no,
                "role": role,
                "kind": kind,
                "summary": summary,
            }
            events.append(event)
            if kind in (
                    "final_validation_feedback",
                    "final_validation_extra_feedback",
                    "last_check_coverage_feedback",
                    "last_check_local_feedback",
                    "last_check_closing_consistency_feedback",
                    "last_check_rewrite_feedback",
                    "last_check_return",
                    "phase_switch_to_formal"):
                feedback_examples.append({
                    "kind": kind,
                    "assistant_turn": assistant_no,
                    "text": value,
                })
    evidence = []
    for token in evidence_chain:
        evidence.append({
            "evidence_id": token.get("evidence_id"),
            "source": token.get("source"),
            "call_id": token.get("call_id"),
            "capability": token.get("capability"),
            "status": token.get("status", "measured"),
            "raw_metric": token.get("raw_metric"),
            "support": token.get("support"),
            "reliability": token.get("reliability"),
            "calibrated_likelihood": token.get("calibrated_likelihood"),
            "candidate_regions": [
                {
                    "candidate_id": c.get("candidate_id"),
                    "bbox_normalized_1000": c.get("bbox_normalized_1000"),
                    "sources": c.get("sources"),
                    "mean_response": c.get("mean_response"),
                    "reliability": c.get("reliability"),
                    "area_fraction": c.get("area_fraction"),
                }
                for c in (token.get("candidate_regions") or [])
                if isinstance(c, dict)
            ] if token.get("candidate_regions") else [],
        })
    validation = final.get("verdict_validation") or {}
    return {
        "sample_id": rec.get("sample_id"),
        "trace_path": rec.get("trace_path"),
        "verdict": final.get("verdict"),
        "local_manipulation": final.get("local_manipulation"),
        "verdict_status": final.get("verdict_status"),
        "whole_image_generation": final.get("whole_image_generation"),
        "certainty": final.get("certainty"),
        "suspicious_regions": final.get("suspicious_regions") or [],
        "report": final.get("report"),
        "verdict_validation_failed": final.get("verdict_validation_failed"),
        "verdict_validation": validation,
        "synthesis_status": (final.get("independent_synthesis") or {}).get(
            "status"),
        "synthesis_skipped_reason": (
            (final.get("independent_synthesis") or {}).get("skipped_reason")),
        "synthesis_failure_reason": (
            (final.get("independent_synthesis") or {}).get("failure_reason")),
        "synthesis_text": final.get("synthesis"),
        "model_turns": rec.get("model_turns", meta.get("model_turn_count")),
        "expert_calls": rec.get("expert_calls", meta.get("expert_call_count")),
        "elapsed_s": rec.get("elapsed_s"),
        "total_elapsed_s": rec.get("total_elapsed_s",
                                   rec.get("elapsed_s")),
        "generated_tokens": rec.get("generated_tokens"),
        "input_tokens": rec.get("input_tokens"),
        "first_tool": rec.get("first_tool"),
        "executed_order": rec.get("executed_order"),
        "halting_reason": rec.get("halting_reason",
                                  meta.get("halting_reason")),
        "phase_turn_counts": turn_counts,
        "phase_finish_count": rec.get("phase_finish_count",
                                      phase.get("finish_investigation_count")),
        "phase_formal_verdict_count": rec.get(
            "phase_formal_verdict_count", phase.get("formal_verdict_count")),
        "phase_pure_verdict_rewrites": rec.get(
            "phase_pure_verdict_rewrites", phase.get("pure_verdict_rewrites")),
        "phase_last_check_returns_to_investigation": rec.get(
            "phase_last_check_returns_to_investigation",
            phase.get("last_check_returns_to_investigation")),
        "phase_post_last_check_retests": rec.get(
            "phase_post_last_check_retests",
            phase.get("post_last_check_retests")),
        "turn_accounting": final.get("turn_accounting")
        or rec.get("turn_accounting")
        or validation.get("turn_accounting"),
        "last_check_checks": final.get("last_check_checks") or [],
        "last_check_unresolved": final.get("last_check_unresolved") or [],
        "coverage_check": final.get("coverage_check"),
        "evidence_chain": evidence,
        "assistant_turns": assistant_turns,
        "conversation_events": events,
        "feedback_examples": feedback_examples,
        "event_counts": dict(Counter(e["kind"] for e in events)),
        "assistant_action_counts": dict(Counter(
            a["action"] for a in assistant_turns)),
        "phase_turn_records": phase.get("turn_records") or [],
        "phase_model_stats": rec.get("phase_model_stats") or {},
    }


def _compact_evidence(evidence):
    return [{
        "evidence_id": e.get("evidence_id"),
        "source": e.get("source"),
        "status": e.get("status"),
        "raw_metric": e.get("raw_metric"),
        "support": e.get("support"),
        "reliability": e.get("reliability"),
        "candidate_bboxes": [
            c.get("bbox_normalized_1000") for c in e.get("candidate_regions") or []],
        "candidate_responses": [
            c.get("mean_response") for c in e.get("candidate_regions") or []],
        "candidate_sources": [
            c.get("sources") for c in e.get("candidate_regions") or []],
    } for e in evidence]


def _compare_evidence(old_ev, new_ev):
    def sig(items):
        return [(e.get("source"), e.get("status"), e.get("raw_metric"))
                for e in items]
    old_by_source = {e.get("source"): e for e in old_ev}
    new_by_source = {e.get("source"): e for e in new_ev}
    shared = sorted(set(old_by_source) & set(new_by_source))
    shared_same = all(
        (old_by_source[src].get("status"), old_by_source[src].get("raw_metric"))
        == (new_by_source[src].get("status"),
            new_by_source[src].get("raw_metric"))
        for src in shared)
    return {
        "same_order_and_metrics": sig(old_ev) == sig(new_ev),
        "shared_sources": shared,
        "shared_evidence_same_metrics": shared_same,
        "old_only_sources": sorted(set(old_by_source) - set(new_by_source)),
        "new_only_sources": sorted(set(new_by_source) - set(old_by_source)),
        "old_order": [e.get("source") for e in old_ev],
        "new_order": [e.get("source") for e in new_ev],
        "old_metrics": {e.get("source"): e.get("raw_metric") for e in old_ev},
        "new_metrics": {e.get("source"): e.get("raw_metric") for e in new_ev},
        "old": _compact_evidence(old_ev),
        "new": _compact_evidence(new_ev),
    }


def _transcript_lines(session):
    lines = []
    for ev in session["conversation_events"]:
        role = ev["role"]
        kind = ev["kind"]
        if role == "gpt":
            detail = []
            if ev.get("tool"):
                detail.append(f"call={ev['tool']}")
            if ev.get("verdict"):
                detail.append(f"verdict={ev['verdict']}/{ev.get('local_manipulation')}")
            summary = _clip(ev.get("summary"), 180)
            lines.append(
                f"- T{ev['assistant_turn']} gpt [{kind}] "
                f"{' '.join(detail)} :: {summary}")
        else:
            lines.append(
                f"  - (after T{ev['assistant_turn']}) {role} [{kind}] :: "
                f"{_clip(ev.get('summary'), 180)}")
    return lines


def build_comparison():
    old_records = {r["sample_id"]: r for r in load_json(OLD_RECORDS)}
    new_records = {r["sample_id"]: r for r in load_json(RUN154 / "records.json")}
    OUT.mkdir(parents=True, exist_ok=True)
    out = {
        "schema": "three_image_comparison_14154/1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "git_commit": _cmd(["git", "rev-parse", "HEAD"]),
        "old_source": str(OLD_RECORDS.relative_to(ROOT)),
        "new_source": str((RUN154 / "records.json").relative_to(ROOT)),
        "images": {},
        "turn_rows": [],
    }
    for sid in TARGET_IDS:
        old_rec = old_records[sid]
        new_rec = new_records[sid]
        old_trace = _load_trace(old_rec)
        new_trace = _load_trace(new_rec)
        old_s = extract_session(old_rec, old_trace)
        new_s = extract_session(new_rec, new_trace)
        ev_cmp = _compare_evidence(
            old_s["evidence_chain"], new_s["evidence_chain"])
        image_cmp = {
            "sample_id": sid,
            "dataset": new_rec.get("dataset"),
            "label": new_rec.get("label"),
            "local_truth": new_rec.get("local_manipulation"),
            "image_path": new_rec.get("path"),
            "old": old_s,
            "new": new_s,
            "evidence_comparison": ev_cmp,
            "label_change": {
                "old_verdict": old_s["verdict"],
                "new_verdict": new_s["verdict"],
                "old_local": old_s["local_manipulation"],
                "new_local": new_s["local_manipulation"],
                "changed": (
                    old_s["verdict"] != new_s["verdict"]
                    or old_s["local_manipulation"] != new_s["local_manipulation"]),
            },
            "turn_delta": (
                (new_s["model_turns"] or 0) - (old_s["model_turns"] or 0)),
            "expert_call_delta": (
                (new_s["expert_calls"] or 0) - (old_s["expert_calls"] or 0)),
            "synthesis_change": {
                "old": old_s["synthesis_status"],
                "new": new_s["synthesis_status"],
                "changed": old_s["synthesis_status"] != new_s["synthesis_status"],
            },
        }
        out["images"][sid] = image_cmp
        # flat turn comparison rows
        max_len = max(len(old_s["conversation_events"]),
                      len(new_s["conversation_events"]))
        for i in range(max_len):
            old_ev = (old_s["conversation_events"][i]
                      if i < len(old_s["conversation_events"]) else {})
            new_ev = (new_s["conversation_events"][i]
                      if i < len(new_s["conversation_events"]) else {})
            out["turn_rows"].append({
                "sample_id": sid,
                "event_index": i,
                "old_role": old_ev.get("role"),
                "old_kind": old_ev.get("kind"),
                "old_assistant_turn": old_ev.get("assistant_turn"),
                "old_tool": old_ev.get("tool"),
                "old_verdict": old_ev.get("verdict"),
                "old_local": old_ev.get("local_manipulation"),
                "old_summary": _clip(old_ev.get("summary"), 300),
                "new_role": new_ev.get("role"),
                "new_kind": new_ev.get("kind"),
                "new_assistant_turn": new_ev.get("assistant_turn"),
                "new_tool": new_ev.get("tool"),
                "new_verdict": new_ev.get("verdict"),
                "new_local": new_ev.get("local_manipulation"),
                "new_summary": _clip(new_ev.get("summary"), 300),
            })
    (OUT / "comparison.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    # CSV turn table
    if out["turn_rows"]:
        fields = list(out["turn_rows"][0].keys())
        with (OUT / "turn_comparison.csv").open(
                "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(out["turn_rows"])
    # Markdown report
    lines = [
        "# §14.154 三图验证对照报告（对照 §14.152 C / §14.151 运行时）",
        "",
        f"- 生成时间：{out['generated_at']}",
        f"- 代码提交：`{out['git_commit']}`",
        f"- 旧结果：`{out['old_source']}`",
        f"- 新结果：`{out['new_source']}`",
        "- 配置：与 §14.152 相同（Qwen3-VL-8B-Instruct Base `0c351dd0`，"
        "BF16/greedy/non-thinking，JPEG-q95，turn budget 9，expert limit 5，"
        "max_new_tokens 2048，LAST CHECK/candidate exclusion/分离阶段/独立 "
        "synthesis 开启）；仅 §14.154 控制器一致性检查与预算分配变更。",
        "",
        "## 汇总",
        "",
        "| sample_id | 旧 verdict/local | 新 verdict/local | 旧/新 turns | "
        "旧/新 expert calls | 旧/新 validation | 旧/新 synthesis | 标签变化 | "
        "证据顺序与分数一致 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for sid in TARGET_IDS:
        c = out["images"][sid]
        o, n = c["old"], c["new"]
        ov = o.get("verdict_validation") or {}
        nv = n.get("verdict_validation") or {}
        lines.append(
            f"| `{sid}` | {o['verdict']}/{o['local_manipulation']} | "
            f"{n['verdict']}/{n['local_manipulation']} | "
            f"{o['model_turns']} / {n['model_turns']} | "
            f"{o['expert_calls']} / {n['expert_calls']} | "
            f"{ov.get('status')} / {nv.get('status')} | "
            f"{o['synthesis_status']} / {n['synthesis_status']} | "
            f"{c['label_change']['changed']} | "
            f"{c['evidence_comparison']['same_order_and_metrics']} |")
    lines += ["", "## 逐图对照", ""]
    for sid in TARGET_IDS:
        c = out["images"][sid]
        o, n = c["old"], c["new"]
        nv = n.get("verdict_validation") or {}
        extra = nv.get("extra_final_only") or {}
        lines += [
            f"### `{sid}`",
            "",
            f"- 真值：overall={c['label']}，local={c['local_truth']}；"
            f"图像：`{c['image_path']}`",
            f"- 旧 §14.152 C：`{o['verdict']}/{o['local_manipulation']}`，"
            f"validation=`{(o.get('verdict_validation') or {}).get('status')}`，"
            f"synthesis=`{o['synthesis_status']}`，turns={o['model_turns']}，"
            f"experts={o['expert_calls']}，order={o['executed_order']}，"
            f"finish={o['phase_finish_count']}，formal_verdict="
            f"{o['phase_formal_verdict_count']}，pure_rewrites="
            f"{o['phase_pure_verdict_rewrites']}，last_check_return="
            f"{o['phase_last_check_returns_to_investigation']}，"
            f"post_retests={o['phase_post_last_check_retests']}，"
            f"elapsed={o.get('total_elapsed_s', o.get('elapsed_s'))}s，"
            f"tokens={o.get('input_tokens')}/{o.get('generated_tokens')}",
            f"- 新 §14.154：`{n['verdict']}/{n['local_manipulation']}`，"
            f"validation=`{nv.get('status')}` failed="
            f"`{n['verdict_validation_failed']}`，"
            f"synthesis=`{n['synthesis_status']}`，turns={n['model_turns']}，"
            f"experts={n['expert_calls']}，order={n['executed_order']}，"
            f"finish={n['phase_finish_count']}，formal_verdict="
            f"{n['phase_formal_verdict_count']}，pure_rewrites="
            f"{n['phase_pure_verdict_rewrites']}，last_check_return="
            f"{n['phase_last_check_returns_to_investigation']}，"
            f"post_retests={n['phase_post_last_check_retests']}，"
            f"elapsed={n.get('total_elapsed_s', n.get('elapsed_s'))}s，"
            f"tokens={n.get('input_tokens')}/{n.get('generated_tokens')}",
            f"- 新轮次核算：`{json.dumps(n.get('turn_accounting'), ensure_ascii=False)}`",
            f"- 新 extra final-only：`{json.dumps({k: extra.get(k) for k in ('used','turn_count','trigger_reason','status','failure_reason')}, ensure_ascii=False)}`",
            f"- 证据链对照：整链顺序/指标一致="
            f"`{c['evidence_comparison']['same_order_and_metrics']}`，"
            f"共享专家={c['evidence_comparison']['shared_sources']}，"
            f"共享指标一致="
            f"`{c['evidence_comparison']['shared_evidence_same_metrics']}`，"
            f"旧独有={c['evidence_comparison']['old_only_sources']}，"
            f"新独有={c['evidence_comparison']['new_only_sources']}",
            f"- 旧/新标签变化：`{c['label_change']['changed']}`，"
            f"模型轮次差 `{c['turn_delta']}`，专家调用差 "
            f"`{c['expert_call_delta']}`，synthesis 变化 "
            f"`{c['synthesis_change']['changed']}`",
            "",
            "**旧 §14.152 对话摘要**",
            "",
            *_transcript_lines(o)[:80],
            "",
            "**新 §14.154 对话摘要**",
            "",
            *_transcript_lines(n)[:100],
            "",
        ]
        # Include key feedback texts difference
        new_validation_fb = [x["text"] for x in n["feedback_examples"]
                             if x["kind"].startswith("final_validation")]
        if new_validation_fb:
            lines += ["**新一致性反馈（全文/截断）**", ""]
            for i, txt in enumerate(new_validation_fb, 1):
                lines += [f"- 第 {i} 条（{len(txt)} chars）：", "", "```text",
                          txt, "```", ""]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "written": str(OUT),
        "images": {
            sid: {
                "old": (
                    out["images"][sid]["old"]["verdict"],
                    out["images"][sid]["old"]["local_manipulation"],
                    out["images"][sid]["old"]["model_turns"],
                    out["images"][sid]["old"]["synthesis_status"],
                ),
                "new": (
                    out["images"][sid]["new"]["verdict"],
                    out["images"][sid]["new"]["local_manipulation"],
                    out["images"][sid]["new"]["model_turns"],
                    out["images"][sid]["new"]["synthesis_status"],
                ),
                "evidence_same": out["images"][sid][
                    "evidence_comparison"]["same_order_and_metrics"],
            } for sid in TARGET_IDS},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    build_comparison()
