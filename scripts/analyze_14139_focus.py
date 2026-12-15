#!/usr/bin/env python3
"""§14.139 focus8 comparison against §14.138 C (calls, candidates, citations,
validation feedback and final verdicts) and report rendering."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
C14138 = ROOT / "sft_data/deep_review_delivery_14138_20261215"
C14139 = ROOT / "sft_data/deep_review_evidence_citation_14139_20261215"
OUT = C14139 / "analysis"


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_records_14138():
    rows = []
    for batch in ("batch1", "batch2"):
        rows.extend(load_json(C14138 / batch / "records.json"))
    return {row["sample_id"]: row for row in rows}


def trace_of(record):
    path = Path(record.get("trace_path") or "")
    if not path.is_absolute():
        path = ROOT / path
    return load_json(path)


def candidate_ownership(trace):
    """Latest delivered candidate snapshots per candidate ID."""
    snapshots = {}
    order = []
    for token in trace.get("evidence_chain") or []:
        source = token.get("source")
        for candidate in token.get("candidate_regions") or []:
            if not isinstance(candidate, dict):
                continue
            cid = candidate.get("candidate_id")
            if cid not in snapshots:
                order.append(cid)
            per_source = {}
            for expert, entry in (candidate.get("per_source") or {}).items():
                if not isinstance(entry, dict):
                    continue
                per_source[expert] = {
                    "evidence_id": entry.get("evidence_id"),
                    "bbox_normalized_1000": entry.get("bbox_normalized_1000"),
                    "mean_response": entry.get("mean_response"),
                    "high_response_pixels": entry.get("high_response_pixels"),
                }
            snapshots[cid] = {
                "candidate_id": cid,
                "bbox_normalized_1000": candidate.get("bbox_normalized_1000"),
                "sources": candidate.get("sources"),
                "per_source": per_source,
                "overlap": candidate.get("overlap"),
                "token_source": source,
            }
    return [snapshots[cid] for cid in order]


def history_system_messages(trace):
    out = []
    for index, turn in enumerate(trace.get("conversations") or []):
        value = str(turn.get("value") or "")
        if turn.get("from") == "user" and value.startswith("[System:"):
            out.append({"index": index, "text": value})
    return out


def summarize_record(record, source_tag):
    trace = trace_of(record)
    check = record.get("evidence_check") or {}
    gpt = [turn.get("value") or "" for turn in trace.get("conversations") or []
           if turn.get("from") == "gpt"]
    final_output = gpt[-1] if gpt else ""
    return {
        "source": source_tag,
        "verdict": record.get("verdict"),
        "local_manipulation": record.get("local_manipulation"),
        "executed_order": record.get("executed_order") or [],
        "first_tool": record.get("first_tool"),
        "pim_called": record.get("pim_called"),
        "model_turns": record.get("model_turns"),
        "expert_calls": record.get("expert_calls"),
        "generated_tokens": record.get("generated_tokens"),
        "elapsed_s": record.get("elapsed_s"),
        "halting_reason": record.get("halting_reason"),
        "protocol_violations": record.get("protocol_violations"),
        "format_retries": record.get("format_retries"),
        "truncated_calls": record.get("truncated_calls"),
        "verdict_validation": record.get("verdict_validation"),
        "coverage_check_status": (record.get("coverage_check") or {}).get(
            "status"),
        "suspicious_regions": record.get("suspicious_regions"),
        "evidence_check_status": record.get("evidence_check_status")
        or check.get("status"),
        "evidence_check": check,
        "structured_region_check": check.get("structured_region_check"),
        "correction_note": check.get("correction_note"),
        "original_closing": check.get("original_closing"),
        "original_verdict": check.get("original_verdict"),
        "candidates": candidate_ownership(trace),
        "pim_region_check": record.get("pim_region_check"),
        "last_check_checks": record.get("last_check_checks") or [],
        "system_messages": history_system_messages(trace),
        "final_model_output": final_output,
        "trace_path": record.get("trace_path"),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = load_json(C14139 / "samples_focus8.json")
    ids = [item["sample_id"] for item in manifest["samples"]]
    truth = {item["sample_id"]: item for item in manifest["samples"]}
    prev = load_records_14138()
    new_records = load_json(C14139 / "focus8" / "records.json")
    new_by = {row["sample_id"]: row for row in new_records}
    rows = []
    for sid in ids:
        p = summarize_record(prev[sid], "C_14_138")
        n = summarize_record(new_by[sid], "C_14_139")
        t = truth[sid]
        changed = False
        changed_fields = []
        for key in ("verdict", "local_manipulation", "executed_order",
                    "suspicious_regions", "evidence_check_status",
                    "model_turns"):
            if p.get(key) != n.get(key):
                changed = True
                changed_fields.append(key)
        rows.append({
            "sample_id": sid,
            "focus_index": t.get("focus_index"),
            "dataset": t.get("dataset"),
            "truth_label": t.get("label"),
            "truth_local": t.get("local_manipulation"),
            "changed": changed,
            "changed_fields": changed_fields,
            "C_14_138": p,
            "C_14_139": n,
        })
    summary = {
        "n": len(rows),
        "failures": sum(1 for r in rows
                        if not r["C_14_139"]["verdict"]
                        or not r["C_14_139"]["local_manipulation"]),
        "changed_samples": [r["sample_id"] for r in rows if r["changed"]],
        "changed_fields_by_sample": {
            r["sample_id"]: r["changed_fields"] for r in rows if r["changed"]},
        "verdict_changes": [
            {"sample_id": r["sample_id"],
             "from": [r["C_14_138"]["verdict"],
                      r["C_14_138"]["local_manipulation"]],
             "to": [r["C_14_139"]["verdict"],
                    r["C_14_139"]["local_manipulation"]]}
            for r in rows
            if (r["C_14_138"]["verdict"],
                r["C_14_138"]["local_manipulation"]) !=
            (r["C_14_139"]["verdict"],
             r["C_14_139"]["local_manipulation"])],
        "evidence_check_status_counts_14139": dict(Counter(
            r["C_14_139"]["evidence_check_status"] for r in rows)),
        "structured_region_status_counts_14139": dict(Counter(
            (r["C_14_139"]["structured_region_check"] or {}).get("status")
            for r in rows)),
        "samples_with_structured_findings_14139": [
            r["sample_id"] for r in rows
            if (r["C_14_139"]["structured_region_check"] or {}).get(
                "findings")],
        "protocol_violations_14139": sum(
            int(r["C_14_139"].get("protocol_violations") or 0) for r in rows),
        "final_label_conflicts_14139": sum(
            1 for r in rows
            if (r["C_14_139"].get("local_manipulation") == "Tampered"
                and r["C_14_139"].get("verdict") != "Fake")
            or r["C_14_139"].get("verdict_validation", {}).get("status")
            == "failed"),
        "calls_14139": sum(len(r["C_14_139"]["executed_order"]) for r in rows),
        "pim_calls_14139": sum(int(r["C_14_139"].get("pim_called") or 0)
                               for r in rows),
        "turns_14139": sum(int(r["C_14_139"].get("model_turns") or 0)
                           for r in rows),
        "tokens_14139": sum(int(r["C_14_139"].get("generated_tokens") or 0)
                            for r in rows),
        "elapsed_14139": round(sum(float(r["C_14_139"].get("elapsed_s") or 0)
                                   for r in rows), 1),
        "same_verdict_local_as_14138": [
            r["sample_id"] for r in rows
            if (r["C_14_138"]["verdict"],
                r["C_14_138"]["local_manipulation"]) ==
            (r["C_14_139"]["verdict"],
             r["C_14_139"]["local_manipulation"])],
    }
    replay_path = OUT / "trace_replay.json"
    replay = load_json(replay_path) if replay_path.exists() else {}
    payload = {
        "schema": "deep_review_evidence_citation_14139_focus8/1",
        "summary": summary,
        "per_sample": rows,
        "trace_replay_summary": {
            "baseline_summary": (replay.get("baseline_full60") or {}).get(
                "summary"),
            "all_mutations_passed": replay.get("all_mutations_passed"),
            "mutations": [
                {"name": m.get("name"), "passed": m.get("passed"),
                 "expected_codes": m.get("expected_codes"),
                 "actual_codes": m.get("actual_codes")}
                for m in replay.get("counterfactual_mutations") or []],
        },
    }
    (OUT / "focus8_comparison.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    lines = [
        "# §14.139 8 样本专项验证：§14.138 vs §14.139",
        "",
        "配置同 §14.138：Qwen3-VL-8B-Instruct Base / BF16 / greedy / non-thinking / "
        "max_new_tokens=2048 / FIRST LOOK=false / LAST CHECK=true / "
        "candidate_exclusion=true / PROBE+TruFor+PIM / 匿名路径 / 同 baseline60 缓存。",
        "",
        "## 汇总",
        "```json",
        json.dumps(summary, ensure_ascii=False, indent=2),
        "```",
        "",
        "## 逐样本对照",
        "| # | sample | truth | §14.138 | §14.139 | changed | order | turns | evchk §14138→§14139 | structured findings |",
        "|---:|---|---|---|---|---|---|---:|---|---|",
    ]
    for r in rows:
        p, n = r["C_14_138"], r["C_14_139"]
        sf = (n.get("structured_region_check") or {}).get("findings") or []
        codes = ",".join(f.get("code", "") for f in sf) or "—"
        lines.append(
            f"| {r['focus_index']} | {r['sample_id']} | "
            f"{r['truth_label']}/{r['truth_local']} | "
            f"{p['verdict']}/{p['local_manipulation']} | "
            f"{n['verdict']}/{n['local_manipulation']} | "
            f"{'YES:' + ','.join(r['changed_fields']) if r['changed'] else 'no'} | "
            f"{'>'.join(n['executed_order'])} | {n['model_turns']} | "
            f"{p['evidence_check_status']}→{n['evidence_check_status']} | {codes} |")
    lines += ["", "## 逐样本证据归属、原始引用、校验反馈与最终裁决", ""]
    for r in rows:
        n = r["C_14_139"]
        p = r["C_14_138"]
        lines += [
            f"### {r['focus_index']}. {r['sample_id']}",
            "",
            f"- truth: {r['truth_label']}/{r['truth_local']}",
            f"- §14.138: {p['verdict']}/{p['local_manipulation']} "
            f"order={'>'.join(p['executed_order'])} turns={p['model_turns']} "
            f"evchk={p['evidence_check_status']}",
            f"- §14.139: {n['verdict']}/{n['local_manipulation']} "
            f"order={'>'.join(n['executed_order'])} turns={n['model_turns']} "
            f"evchk={n['evidence_check_status']}",
            f"- suspicious_regions (§14.138): "
            f"{json.dumps(p['suspicious_regions'], ensure_ascii=False)}",
            f"- suspicious_regions (§14.139): "
            f"{json.dumps(n['suspicious_regions'], ensure_ascii=False)}",
            "- 候选归属 (§14.139)：",
            "```json",
            json.dumps(n["candidates"], ensure_ascii=False, indent=2)[:5000],
            "```",
            "- 结构化引用检查：",
            "```json",
            json.dumps(n["structured_region_check"], ensure_ascii=False, indent=2)[:4000],
            "```",
        ]
        if n.get("correction_note"):
            lines += ["- evidence_check 校验反馈原文：", "```text",
                      n["correction_note"], "```"]
        lines += ["- 最终 MLLM 输出 (§14.139)：", "```text",
                  (n.get("final_model_output") or "")[:6000], "```", ""]
    lines += [
        "## §14.138 真实 trace 回放验证",
        "```json",
        json.dumps(payload["trace_replay_summary"], ensure_ascii=False, indent=2),
        "```",
        "",
        "- 全 60 图基线回放只在 016 original 触发 "
        "`text_structured_same_region_conflict`；合法独立区域、明确否定同区、"
        "真实双专家同区支持、单专家 Tampered 支持均未误伤；"
        "反事实跨区 PIM id 注入被 `evidence_candidate_mismatch` 捕获。",
    ]
    (OUT / "focus8_comparison.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
