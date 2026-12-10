#!/usr/bin/env python3
"""Analyze the §14.113.4 60-image regression against §14.113.2.

Outputs:
  analysis/status_contradictions.json
  analysis/whole_image_closing.json
  analysis/metrics.json
  analysis/report.md
and per-image rows for the comparison.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/tmp")
sys.path.insert(0, "/root/autodl-tmp/innovation_project")

from analyze_60_compare import load_arm, mask_data, iou_regions  # noqa: E402
from state_machine.controller import (  # noqa: E402
    _EXPERT_ALIASES,
    _whole_image_closing_gap,
)


def precise_local_generic(sentence):
    import re as _re
    return bool(_re.search(
        r"(?:局部(?:编辑)?(?:问题|情况|结论)?|局部专家|局部工具)"
        r"[^。；;\n]{0,8}(?:尚未|未|没有|并未|不曾)(?:被)?"
        r"(?:测量|测|调用)"
        r"|(?:尚未|未|没有|并未|不曾)(?:被)?"
        r"(?:测量|测|调用)\s*(?:局部(?:编辑)?|局部专家|局部工具)",
        sentence, _re.I))


def precise_local_missing(sentence, aliases):
    import re as _re
    alias = "(?:" + "|".join(_re.escape(value) for value in aliases) + ")"
    uncalled = r"(?:未|尚未|没有|并未|不曾)"
    called = r"(?:再)?(?:调用|测量|测|使用|测试|评估)"
    target_names = {value.lower() for value in aliases}
    other_names = [
        value for value in ("probe", "trufor", "pim")
        if value not in target_names]
    for match in _re.finditer(alias, sentence, _re.I):
        before = sentence[max(0, match.start() - 64):match.start()]
        negations = list(_re.finditer(
            rf"{uncalled}\s*{called}", before, _re.I))
        if negations:
            negation = negations[-1]
            prefix = before[:negation.start()]
            between = before[negation.end():]
            if (not any(_re.search(_re.escape(other), prefix[-20:], _re.I)
                        for other in other_names)
                    and not any(_re.search(_re.escape(other), between, _re.I)
                                for other in other_names)):
                return True
        after = sentence[match.end():match.end() + 64]
        if _re.match(
                rf"\s*(?:[（(][^）)]{{0,40}}[）)])?\s*{uncalled}\s*{called}",
                after, _re.I):
            return True
    return False


def generic_is_contradiction(sentence, measured, not_called, failed):
    if not precise_local_generic(sentence):
        return False
    named = [tool for tool in ("trufor", "pim")
             if re.search(tool, sentence, re.I)]
    if named and not any(tool in measured for tool in named):
        # The sentence names only an uncalled/failed local tool; its
        # "not measured" statement is correct for that tool.
        return False
    return True


def trigger_is_valid(checks, measured, not_called=None, failed=None):
    aliases = {}
    for tool, item in measured.items():
        source = item.get("source") or (
            "trufor_expert" if tool == "trufor" else "pim_expert")
        values = list(_EXPERT_ALIASES.get(source, (source, tool)))
        if tool not in values:
            values.append(tool)
        aliases[tool] = values
    for check in checks:
        phrases = [str(item.get("phrase") or "")
                   for item in (check.get("evidence") or [])
                   if isinstance(item, dict)]
        for phrase in phrases:
            if not phrase:
                continue
            for tool, values in aliases.items():
                if precise_local_missing(phrase, values):
                    return True
            if measured and generic_is_contradiction(
                    phrase, measured, not_called or {}, failed or {}):
                return True
    return False


def load_raw(directory):
    directory = Path(directory)
    raw = json.load(open(directory / "records.json"))
    if isinstance(raw, dict):
        return raw
    return {item["sample_id"]: item for item in raw}


def final_text(trace, record):
    turns = [turn["value"] for turn in trace.get("conversations", [])
             if turn.get("from") == "gpt"]
    last = turns[-1] if turns else ""
    verdict = trace.get("final_verdict") or {}
    reasoning = ""
    match = re.search(r"(?is)<reasoning>(.*?)</reasoning>", last)
    if match:
        reasoning = match.group(1).strip()
    report = verdict.get("report") or record.get("report") or ""
    synthesis = verdict.get("synthesis") or ""
    return {
        "last": last,
        "reasoning": reasoning,
        "report": report,
        "synthesis": synthesis,
        "combined": "\n".join([reasoning, report, synthesis, last]),
    }


def local_state(record, trace):
    status = record.get("tool_status") or {}
    measured = {item["tool"]: item for item in status.get("measured", [])
                if item.get("tool") in ("trufor", "pim")}
    failed = {item["tool"]: item for item in status.get("failed", [])
              if item.get("tool") in ("trufor", "pim")}
    not_called = {item["tool"]: item for item in status.get("not_called", [])
                  if item.get("tool") in ("trufor", "pim")}
    if not measured and not failed and not not_called:
        # Fallback for traces without tool_status.
        for token in trace.get("evidence_chain") or []:
            source = token.get("source")
            tool = {"trufor_expert": "trufor", "pim_expert": "pim"}.get(source)
            if not tool:
                continue
            if token.get("status") == "failed":
                failed[tool] = {"tool": tool, "source": source}
            elif token.get("status", "measured") == "measured":
                measured[tool] = {"tool": tool, "source": source,
                                  "evidence_id": token.get("evidence_id")}
    return measured, failed, not_called


def sentences(text):
    return [part.strip() for part in re.split(r"[。；;\n]", text or "")
            if part.strip()]


def status_contradictions(record, trace):
    text = final_text(trace, record)
    measured, failed, not_called = local_state(record, trace)
    findings = []
    for tool, item in measured.items():
        source = item.get("source") or (
            "trufor_expert" if tool == "trufor" else "pim_expert")
        aliases = list(_EXPERT_ALIASES.get(source, (source, tool)))
        if tool not in aliases:
            aliases.append(tool)
        for sentence in sentences(text["combined"]):
            if precise_local_missing(sentence, aliases):
                findings.append({
                    "kind": "measured_tool_reported_missing",
                    "tool": tool,
                    "evidence_id": item.get("evidence_id"),
                    "phrase": sentence[:240],
                })
                break
    if measured:
        for sentence in sentences(text["combined"]):
            if generic_is_contradiction(sentence, measured, not_called, failed):
                findings.append({
                    "kind": "local_unmeasured_generic",
                    "tools": sorted(measured),
                    "phrase": sentence[:240],
                })
                break
    # Deduplicate by phrase/kind.
    unique = []
    seen = set()
    for finding in findings:
        key = (finding["kind"], finding.get("tool"), finding.get("phrase"))
        if key not in seen:
            seen.add(key)
            unique.append(finding)
    return unique, measured, failed, not_called, text


def classify(record, trace):
    findings, measured, failed, not_called, text = status_contradictions(
        record, trace)
    lowered = text["combined"].lower()
    insufficient = bool(re.search(
        r"证据(?:仍|还)?(?:不足|有限)|无强(?:局部|响应)|不足以支持|"
        r"不支持局部|未发现(?:强)?(?:局部)?(?:编辑|篡改)",
        lowered))
    not_called_ok = bool(not measured) and bool(re.search(
        r"未调用|未测量|未测", lowered))
    failed_ok = bool(failed) and bool(re.search(r"失败|failed", lowered))
    if findings:
        category = "contradiction"
    elif measured and insufficient:
        category = "measured_but_insufficient"
    elif not_called_ok:
        category = "not_called"
    elif failed_ok:
        category = "failed"
    else:
        category = "other"
    return {
        "category": category,
        "findings": findings,
        "measured": sorted(measured),
        "failed": sorted(failed),
        "not_called": sorted(not_called),
        "text": text,
    }


def whole_choice(record, trace, verdict):
    checks = [c for c in (verdict.get("last_check_checks") or [])
              if c.get("kind") == "whole_image_closing"]
    if not checks:
        return None
    text = final_text(trace, record)
    final_gap = _whole_image_closing_gap(text["combined"], verdict)
    called_probe = any(
        c.get("after_check") == "called" and c.get("called_tool") == "probe"
        for c in checks)
    explained = all(c.get("after_check") == "concluded_without_new_measurement"
                    for c in checks)
    if called_probe:
        choice = "called_probe"
    elif explained:
        choice = "explained_closed"
    else:
        choice = "other"
    return {
        "triggers": checks,
        "choice": choice,
        "final_global_unmeasured": bool(final_gap),
        "final_verdict": verdict.get("verdict"),
        "final_local": verdict.get("local_manipulation"),
        "executed_order": record.get("executed_order"),
        "expert_calls": record.get("expert_calls"),
        "report": text["report"],
        "synthesis": text["synthesis"],
        "reasoning": text["reasoning"],
        "last": text["last"][:4000],
        "trigger_phrase": (checks[0].get("evidence") or [{}])[0].get("phrase")
        if checks else None,
    }


def metrics(rows):
    values = list(rows.values())
    real = [r for r in values if r["truth"] == "Real"]
    edited = [r for r in values if r["truth_local"] == "Tampered"]
    unedited = [r for r in values if r["truth_local"] != "Tampered"]
    ious = [r["iou"] for r in edited if isinstance(r["iou"], (int, float))]
    return {
        "n": len(values),
        "correct": sum(r["verdict"] == r["truth"] for r in values),
        "abstain": sum(r["verdict"] in (None, "Uncertain") for r in values),
        "real_n": len(real),
        "real_correct": sum(r["verdict"] == "Real" for r in real),
        "real_fp": sum(r["verdict"] == "Fake" for r in real),
        "real_abstain": sum(r["verdict"] in (None, "Uncertain") for r in real),
        "fake_n": len(values) - len(real),
        "fake_detected": sum(
            r["truth"] == "Fake" and r["verdict"] == "Fake" for r in values),
        "fake_abstain": sum(
            r["truth"] == "Fake" and r["verdict"] in (None, "Uncertain")
            for r in values),
        "edited_n": len(edited),
        "local_tampered": sum(r["local"] == "Tampered" for r in edited),
        "local_abstain": sum(r["local"] in (None, "Uncertain") for r in edited),
        "local_fp": sum(r["local"] == "Tampered" for r in unedited),
        "iou": round(sum(ious) / len(ious), 4) if ious else None,
        "calls": sum(int(r["calls"] or 0) for r in values),
        "one_call_correct": sum(
            1 for r in values if r["calls"] == 1 and r["verdict"] == r["truth"]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--old-dir", required=True)
    parser.add_argument("--new-dir", required=True)
    parser.add_argument("--samples", default="/tmp/samples_60_abs.json")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    sample_map = {
        item["sample_id"]: item
        for item in json.load(open(args.samples))["samples"]
    }
    old_rows = load_arm(args.old_dir, sample_map)
    new_rows = load_arm(args.new_dir, sample_map)
    old_raw = load_raw(args.old_dir)
    new_raw = load_raw(args.new_dir)

    status_rows = []
    whole_rows = []
    for sid in sample_map:
        record = new_raw[sid]
        trace = json.load(open(record["trace_path"]))
        verdict = trace.get("final_verdict") or {}
        classified = classify(record, trace)
        checks = verdict.get("last_check_checks") or []
        status_checks = [
            c for c in checks if c.get("kind") == "local_closing"
            and "measured_tool_reported_missing" in (c.get("issues") or [])]
        row = {
            "sample_id": sid,
            "truth": record.get("label"),
            "truth_local": sample_map[sid]["local_manipulation"],
            "verdict": verdict.get("verdict") or record.get("verdict"),
            "local": verdict.get("local_manipulation")
            or record.get("local_manipulation"),
            "tool_status": record.get("tool_status"),
            "local_closing_checks": [
                c for c in checks if c.get("kind") == "local_closing"],
            "status_triggered": bool(status_checks),
            "status_trigger_valid": trigger_is_valid(
                status_checks,
                {m.get("tool"): m for m in
                 (record.get("tool_status") or {}).get("measured", [])
                 if m.get("tool") in ("trufor", "pim")},
                {m.get("tool"): m for m in
                 (record.get("tool_status") or {}).get("not_called", [])
                 if m.get("tool") in ("trufor", "pim")},
                {m.get("tool"): m for m in
                 (record.get("tool_status") or {}).get("failed", [])
                 if m.get("tool") in ("trufor", "pim")}),
            "status_trigger_issues": [
                {"kind": c.get("kind"), "issues": c.get("issues"),
                 "tools": c.get("tools"), "after_check": c.get("after_check"),
                 "called_tool": c.get("called_tool")}
                for c in status_checks],
            **{k: v for k, v in classified.items() if k != "text"},
            "final_report": classified["text"]["report"],
            "final_synthesis": classified["text"]["synthesis"],
            "final_reasoning": classified["text"]["reasoning"],
            "trace": record.get("trace_path"),
        }
        status_rows.append(row)
        whole = whole_choice(record, trace, verdict)
        if whole is not None:
            whole_rows.append({
                "sample_id": sid,
                "truth": record.get("label"),
                "truth_local": sample_map[sid]["local_manipulation"],
                **whole,
            })

    old_metrics = metrics(old_rows)
    new_metrics = metrics(new_rows)
    changes = []
    for sid in sample_map:
        old, new = old_rows[sid], new_rows[sid]
        old_correct = old["verdict"] == old["truth"]
        new_correct = new["verdict"] == new["truth"]
        if old_correct != new_correct:
            changes.append({
                "sample_id": sid,
                "dataset": new["dataset"],
                "truth": new["truth"],
                "truth_local": new["truth_local"],
                "old_verdict": old["verdict"],
                "old_local": old["local"],
                "new_verdict": new["verdict"],
                "new_local": new["local"],
                "old_correct": old_correct,
                "new_correct": new_correct,
                "effect": "fixed" if new_correct else "worsened",
                "old_calls": old["calls"],
                "new_calls": new["calls"],
                "new_report": new["report"],
                "new_trace": new["trace"],
            })
        if old["verdict"] != new["verdict"]:
            changes.append({
                "sample_id": sid,
                "dataset": new["dataset"],
                "truth": new["truth"],
                "truth_local": new["truth_local"],
                "old_verdict": old["verdict"],
                "old_local": old["local"],
                "new_verdict": new["verdict"],
                "new_local": new["local"],
                "old_correct": old_correct,
                "new_correct": new_correct,
                "effect": (
                    "to_abstain" if new["verdict"] in (None, "Uncertain")
                    else "from_abstain" if old["verdict"] in (None, "Uncertain")
                    else "verdict_changed"),
                "old_calls": old["calls"],
                "new_calls": new["calls"],
                "new_report": new["report"],
                "new_trace": new["trace"],
            })

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    analysis = out / "analysis"
    analysis.mkdir(exist_ok=True)
    json.dump(status_rows, open(analysis / "status_contradictions.json", "w"),
              ensure_ascii=False, indent=1)
    json.dump(whole_rows, open(analysis / "whole_image_closing.json", "w"),
              ensure_ascii=False, indent=1)
    json.dump({"old": old_metrics, "new": new_metrics, "changes": changes},
              open(analysis / "metrics.json", "w"), ensure_ascii=False, indent=1)

    status_triggered = [r for r in status_rows if r["status_triggered"]]
    valid_triggered = [r for r in status_rows if r["status_trigger_valid"]]
    status_contradicted = [r for r in status_rows if r["category"] == "contradiction"]
    status_corrected = [
        r for r in status_triggered if r["category"] != "contradiction"]
    valid_corrected = [
        r for r in valid_triggered if r["category"] != "contradiction"]
    false_triggered = [
        r for r in status_triggered if not r["status_trigger_valid"]]
    whole_called = [r for r in whole_rows if r["choice"] == "called_probe"]
    whole_explained = [r for r in whole_rows if r["choice"] == "explained_closed"]
    whole_still = [
        r for r in whole_rows
        if r["final_verdict"] == "Uncertain"
        and r["final_global_unmeasured"]]
    focus_0858 = next((r for r in status_rows
                       if r["sample_id"] == "mnw__Real__DIV2K_valid_HR__0858__q95"),
                      None)
    focus_51724 = {
        "status": next((r for r in status_rows
                        if r["sample_id"] == "autosplice__51724__authentic"), None),
        "whole": next((r for r in whole_rows
                       if r["sample_id"] == "autosplice__51724__authentic"), None),
        "record": new_raw.get("autosplice__51724__authentic"),
        "trace": (json.load(open(new_raw["autosplice__51724__authentic"]["trace_path"]))
                  if "autosplice__51724__authentic" in new_raw else None),
    }

    report = {
        "schema": "deep60_regression/1",
        "old_dir": str(args.old_dir),
        "new_dir": str(args.new_dir),
        "old_metrics": old_metrics,
        "new_metrics": new_metrics,
        "changes": changes,
        "status": {
            "triggered": len(status_triggered),
            "triggered_ids": [r["sample_id"] for r in status_triggered],
            "valid_triggered": len(valid_triggered),
            "valid_triggered_ids": [r["sample_id"] for r in valid_triggered],
            "false_triggered": len(false_triggered),
            "false_triggered_ids": [r["sample_id"] for r in false_triggered],
            "corrected_after_trigger": len(status_corrected),
            "corrected_ids": [r["sample_id"] for r in status_corrected],
            "valid_corrected_after_trigger": len(valid_corrected),
            "valid_corrected_ids": [r["sample_id"] for r in valid_corrected],
            "final_contradictions": len(status_contradicted),
            "final_contradiction_ids": [r["sample_id"] for r in status_contradicted],
            "categories": {
                category: sum(1 for r in status_rows if r["category"] == category)
                for category in sorted({r["category"] for r in status_rows})
            },
            "focus_0858": focus_0858,
        },
        "whole": {
            "triggered": len(whole_rows),
            "triggered_ids": [r["sample_id"] for r in whole_rows],
            "called_probe": len(whole_called),
            "called_probe_ids": [r["sample_id"] for r in whole_called],
            "explained_closed": len(whole_explained),
            "explained_closed_ids": [r["sample_id"] for r in whole_explained],
            "still_global_unmeasured": len(whole_still),
            "still_global_unmeasured_ids": [r["sample_id"] for r in whole_still],
            "rows": whole_rows,
            "focus_51724": focus_51724,
        },
    }
    json.dump(report, open(analysis / "report.json", "w"),
              ensure_ascii=False, indent=1)

    lines = [
        "# §14.113.4 60 图自主深判回归",
        "",
        "## 总体与局部",
        "",
        "| 指标 | §14.113.2 | 本轮 |",
        "|---|---:|---:|",
        f"| 总体判对 /60 | {old_metrics['correct']} | {new_metrics['correct']} |",
        f"| 总体弃权 | {old_metrics['abstain']} | {new_metrics['abstain']} |",
        f"| 真图判对 /24 | {old_metrics['real_correct']} | {new_metrics['real_correct']} |",
        f"| 真图误报 /24 | {old_metrics['real_fp']} | {new_metrics['real_fp']} |",
        f"| 真图弃权 /24 | {old_metrics['real_abstain']} | {new_metrics['real_abstain']} |",
        f"| Fake 检出 /36 | {old_metrics['fake_detected']} | {new_metrics['fake_detected']} |",
        f"| 局部 Tampered /18 | {old_metrics['local_tampered']} | {new_metrics['local_tampered']} |",
        f"| 局部弃权 /18 | {old_metrics['local_abstain']} | {new_metrics['local_abstain']} |",
        f"| 局部误报 /42 | {old_metrics['local_fp']} | {new_metrics['local_fp']} |",
        f"| 定位 IoU | {old_metrics['iou']} | {new_metrics['iou']} |",
        f"| 专家调用 | {old_metrics['calls']} | {new_metrics['calls']} |",
        "",
        "## 已测却写成未测",
        "",
        f"- 状态复核触发：{len(status_triggered)}（{', '.join(r['sample_id'] for r in status_triggered)}）",
        f"- 有效触发：{len(valid_triggered)}；误触发：{len(false_triggered)}",
        f"- 触发后纠正：{len(status_corrected)}；有效触发后纠正：{len(valid_corrected)}",
        f"- 最终仍矛盾：{len(status_contradicted)}（{', '.join(r['sample_id'] for r in status_contradicted)}）",
        "",
        "## 全局未测导致弃权",
        "",
        f"- whole_image_closing 触发：{len(whole_rows)}（{', '.join(r['sample_id'] for r in whole_rows)}）",
        f"- 补调 PROBE：{len(whole_called)}（{', '.join(r['sample_id'] for r in whole_called)}）",
        f"- 说明理由后结案：{len(whole_explained)}（{', '.join(r['sample_id'] for r in whole_explained)}）",
        f"- 仍以全局未测弃权：{len(whole_still)}（{', '.join(r['sample_id'] for r in whole_still)}）",
        "",
        "## 状态复核明细",
        "",
        "| sample | verdict/local | category | measured | finding |",
        "|---|---|---|---|---|",
    ]
    for row in status_triggered:
        finding = "; ".join(
            f"{item.get('kind')}: {item.get('phrase')}"
            for item in row["findings"][:2])
        lines.append(
            f"| `{row['sample_id']}` | {row['verdict']}/{row['local']} "
            f"| {row['category']} | {','.join(row['measured'])} "
            f"| {finding.replace('|', '/')[:220]} |")
    lines += ["", "### 最终矛盾明细", "",
              "| sample | verdict/local | measured | finding |",
              "|---|---|---|---|"]
    for row in status_contradicted:
        finding = "; ".join(
            f"{item.get('kind')}: {item.get('phrase')}"
            for item in row["findings"][:3])
        lines.append(
            f"| `{row['sample_id']}` | {row['verdict']}/{row['local']} "
            f"| {','.join(row['measured'])} | "
            f"{finding.replace('|', '/')[:260]} |")
    lines += ["", "### 0858 专项", ""]
    if focus_0858:
        lines += [
            f"- verdict/local: {focus_0858['verdict']}/{focus_0858['local']}",
            f"- measured/failed/not_called: {focus_0858['measured']} / "
            f"{focus_0858['failed']} / {focus_0858['not_called']}",
            f"- category: {focus_0858['category']}",
            f"- status triggers: {json.dumps(focus_0858['status_trigger_issues'], ensure_ascii=False)}",
            "",
            "**report**", "", "```text", focus_0858["final_report"], "```", "",
            "**synthesis**", "", "```text", focus_0858["final_synthesis"], "```", "",
            "**reasoning**", "", "```text", focus_0858["final_reasoning"], "```", "",
        ]
    lines += [
        "## 全局未测复核明细",
        "",
        "| sample | choice | calls | final | trigger |",
        "|---|---|---|---|---|",
    ]
    for row in whole_rows:
        lines.append(
            f"| `{row['sample_id']}` | {row['choice']} | "
            f"{row['executed_order']} ({row['expert_calls']}) | "
            f"{row['final_verdict']}/{row['final_local']} | "
            f"{(row.get('trigger_phrase') or '').replace('|', '/')[:220]} |")
    for row in whole_rows:
        lines += [
            "", f"### `{row['sample_id']}` 全局复核原文", "",
            f"- choice: {row['choice']}; calls: {row['executed_order']}; "
            f"expert_calls: {row['expert_calls']}",
            f"- trigger phrase: {row.get('trigger_phrase')}",
            f"- final global-unmeasured flag: {row['final_global_unmeasured']}",
            "", "**report**", "", "```text", row["report"], "```", "",
            "**synthesis**", "", "```text", row["synthesis"], "```", "",
        ]
    lines += [
        "",
        "## 总体改判",
        "",
        "| sample | truth | old | new | effect |",
        "|---|---|---|---|---|",
    ]
    seen = set()
    for change in changes:
        key = (change["sample_id"], change["effect"])
        if key in seen:
            continue
        seen.add(key)
        lines.append(
            f"| `{change['sample_id']}` | {change['truth']}/{change['truth_local']} "
            f"| {change['old_verdict']}/{change['old_local']} "
            f"| {change['new_verdict']}/{change['new_local']} | {change['effect']} |")
    (analysis / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "metrics": {"old": old_metrics, "new": new_metrics},
        "status": {k: v for k, v in report["status"].items()
                   if k not in ("focus_0858",)},
        "whole": {k: v for k, v in report["whole"].items()
                  if k not in ("rows", "focus_51724")},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
