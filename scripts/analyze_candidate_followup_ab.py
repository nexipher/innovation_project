#!/usr/bin/env python3
"""A/B audit for the evidence-return candidate hint after a LAST CHECK retest."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_candidate_exclusion_ab import (  # noqa: E402
    _candidate_audit,
    _candidate_mask_iou,
    _final_text,
    _load,
    _mask_iou,
    _records,
    _trace,
)
from state_machine.controller import (  # noqa: E402
    _candidate_explained,
    _candidate_is_local,
)

BASE = ROOT / "sft_data/candidate_followup_20261203"
BASELINE = ROOT / "sft_data/candidate_exclusion_ab_20261203/A_off/records.json"


def _hints(trace: dict) -> list[dict]:
    found = []
    for index, token in enumerate(trace.get("evidence_chain") or []):
        hint = token.get("candidate_followup_hint")
        if isinstance(hint, dict):
            found.append({
                "index": index,
                "source": token.get("source"),
                "evidence_id": token.get("evidence_id"),
                "candidate_ids": hint.get("candidate_ids") or [],
                "candidates": hint.get("candidates") or [],
                "last_check_kinds": hint.get("last_check_kinds") or [],
            })
    return found


def _case(sample: dict, record: dict) -> dict:
    trace = _trace(record)
    verdict = trace.get("final_verdict") or {}
    chain = trace.get("evidence_chain") or []
    hints = _hints(trace)
    hint = hints[0] if hints else None
    hint_index = hint["index"] if hint else None
    after = chain[hint_index + 1:] if hint_index is not None else []
    calls_after = [token.get("call_id") or token.get("source")
                   for token in after]
    text = _final_text(trace, record)
    candidates = _candidate_audit(trace, record)
    for candidate in candidates:
        candidate["mask_iou"] = _candidate_mask_iou(sample, candidate)
    latest_by_id = {}
    for found in hints:
        for item in found.get("candidates") or []:
            latest_by_id[item.get("candidate_id")] = item
    hint_candidates = [
        {**item, "explained": _candidate_explained(text, item)}
        for item in latest_by_id.values()
    ]
    hint_ids = [item.get("candidate_id") for item in hint_candidates]
    regions = verdict.get("suspicious_regions") or []
    iou, ious = _mask_iou(sample, regions)
    return {
        "sample_id": sample["sample_id"],
        "dataset": sample["dataset"],
        "edited": bool(sample.get("edited")),
        "truth_overall": sample["label"],
        "truth_local": sample["local_manipulation"],
        "overall": verdict.get("verdict"),
        "whole": verdict.get("whole_image_generation"),
        "local": verdict.get("local_manipulation"),
        "report": record.get("report"),
        "synthesis": record.get("synthesis"),
        "order": record.get("executed_order") or [],
        "calls": len(record.get("executed_order") or []),
        "checks": [(c.get("turn"), c.get("kind"), c.get("after_check"))
                   for c in (record.get("last_check_checks") or [])],
        "hints": hints,
        "hint": hint,
        "hint_ids": hint_ids,
        "hint_delivered": bool(hints),
        "hint_candidates": hint_candidates,
        "calls_after_hint": calls_after,
        "local_after_hint": [
            call for call in calls_after
            if call in ("trufor", "trufor_expert", "pim", "pim_expert")],
        "candidate_ids": [c.get("candidate_id") for c in candidates],
        "candidates": candidates,
        "posthoc_gap": [
            c.get("candidate_id") for c in candidates
            if _candidate_is_local(c)
            and not _candidate_explained(text, c)],
        "has_region": bool(regions),
        "best_iou": iou,
        "trace_path": record.get("trace_path"),
    }


def _short(sid: str) -> str:
    if sid.startswith("autosplice__"):
        return "AS 39436_1"
    if sid.startswith("editbench__eb_gen_004_cat__edited"):
        return "EB 004 edited"
    if sid.startswith("editbench__eb_gen_006_cat__original"):
        return "EB 006 original"
    return sid


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    args = parser.parse_args()
    base = args.base.resolve()
    out = (args.out or base / "comparison").resolve()
    out.mkdir(parents=True, exist_ok=True)
    samples = {row["sample_id"]: row for row in
               _load(base / "samples.json")["samples"]}
    arms = {
        "A": _records(base / "A_off" / "records.json"),
        "B": _records(base / "B_on" / "records.json"),
    }
    baseline = _records(args.baseline)
    cases = {arm: {sid: _case(samples[sid], recs[sid])
                   for sid in samples if sid in recs}
             for arm, recs in arms.items()}
    rows = []
    for sid, sample in samples.items():
        a = cases["A"].get(sid) or {}
        b = cases["B"].get(sid) or {}
        old = baseline.get(sid) or {}
        rows.append({
            "sample_id": sid,
            "edited": sample.get("edited"),
            "truth_local": sample["local_manipulation"],
            "baseline_local": old.get("local_manipulation"),
            "baseline_overall": old.get("verdict"),
            "A_local": a.get("local"),
            "B_local": b.get("local"),
            "A_overall": a.get("overall"),
            "B_overall": b.get("overall"),
            "B_hint": b.get("hint_delivered"),
            "B_hint_ids": ",".join(b.get("hint_ids") or []),
            "B_calls_after_hint": "→".join(b.get("calls_after_hint") or []),
            "B_local_after_hint": "→".join(b.get("local_after_hint") or []),
            "A_checks": ",".join(
                f"{x[1]}:{x[2]}" for x in (a.get("checks") or [])),
            "B_checks": ",".join(
                f"{x[1]}:{x[2]}" for x in (b.get("checks") or [])),
            "A_order": "→".join(a.get("order") or []),
            "B_order": "→".join(b.get("order") or []),
            "A_posthoc_gap": ",".join(a.get("posthoc_gap") or []),
            "B_posthoc_gap": ",".join(b.get("posthoc_gap") or []),
            "A_best_iou": a.get("best_iou"),
            "B_best_iou": b.get("best_iou"),
            "A_trace": a.get("trace_path"),
            "B_trace": b.get("trace_path"),
        })
    fields = list(rows[0]) if rows else []
    with (out / "per_image.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    delivered = [sid for sid in samples
                 if (cases["B"].get(sid) or {}).get("hint_delivered")]
    after_local = [sid for sid in delivered
                   if (cases["B"].get(sid) or {}).get("local_after_hint")]
    rescued = [sid for sid in samples
               if samples[sid].get("edited")
               and (cases["A"].get(sid) or {}).get("local") != "Tampered"
               and (cases["B"].get(sid) or {}).get("local") == "Tampered"]
    abstained = [sid for sid in samples
                 if (cases["A"].get(sid) or {}).get("local") != "Uncertain"
                 and (cases["B"].get(sid) or {}).get("local") == "Uncertain"]
    new_fp = [sid for sid in samples
              if not samples[sid].get("edited")
              and (cases["B"].get(sid) or {}).get("local") == "Tampered"
              and (cases["A"].get(sid) or {}).get("local") != "Tampered"]
    overall_changed = [sid for sid in samples
                       if (cases["A"].get(sid) or {}).get("overall")
                       != (cases["B"].get(sid) or {}).get("overall")]
    overall_rescued = [
        sid for sid in samples
        if samples[sid].get("edited")
        and (cases["A"].get(sid) or {}).get("overall") != "Fake"
        and (cases["B"].get(sid) or {}).get("overall") == "Fake"]
    overall_new_abstain = [
        sid for sid in samples
        if (cases["A"].get(sid) or {}).get("overall") != "Uncertain"
        and (cases["B"].get(sid) or {}).get("overall") == "Uncertain"]
    changed = [sid for sid in samples
               if (cases["A"].get(sid) or {}).get("local")
               != (cases["B"].get(sid) or {}).get("local")]
    hint_none_explained = [
        sid for sid in delivered
        if (cases["B"].get(sid) or {}).get("local") == "Not tampered"
        and all(not c.get("explained")
                for c in (cases["B"].get(sid) or {}).get("hint_candidates") or [])]
    hint_partial = [
        sid for sid in delivered
        if (cases["B"].get(sid) or {}).get("local") == "Not tampered"
        and any(c.get("explained")
                for c in (cases["B"].get(sid) or {}).get("hint_candidates") or [])
        and any(not c.get("explained")
                for c in (cases["B"].get(sid) or {}).get("hint_candidates") or [])]
    summary = {
        "schema": "candidate_followup_ab/1",
        "n": len(samples),
        "hint_delivered": delivered,
        "hint_delivered_count": len(delivered),
        "local_after_hint": after_local,
        "local_changed_A_to_B": changed,
        "rescued_edited_miss": rescued,
        "new_local_abstain": abstained,
        "new_unedited_false_positive": new_fp,
        "overall_changed_A_to_B": overall_changed,
        "overall_rescued_edited": overall_rescued,
        "new_overall_abstain": overall_new_abstain,
        "hint_delivered_none_explained": hint_none_explained,
        "hint_delivered_partial_explained": hint_partial,
        "missing": {arm: sorted(set(samples) - set(by_sid))
                    for arm, by_sid in cases.items()},
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (out / "per_image.json").write_text(
        json.dumps({"samples": samples, "A": cases["A"], "B": cases["B"]},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# 复核后候选提示 A/B：3 图",
        "",
        "## 配置",
        "",
        "- 修复前对照：1d64fa24 的 `A_off`（同图、同 cache）。",
        "- A：当前分支 `candidate_exclusion=off`；B：`on`（新证据返回提示）。",
        "- 同 Base Qwen、probe/trufor/pim、FIRST LOOK=false、LAST CHECK=true、aligned_pim、同 cache。",
        "",
        "## 汇总",
        "",
        f"- B 提示送达：{len(delivered)}/{len(samples)}（{', '.join(_short(x) for x in delivered) or '无'}）。",
        f"- 提示后又有局部补测：{len(after_local)}（{', '.join(_short(x) for x in after_local) or '无'}）。",
        f"- A→B 局部改变：{', '.join(_short(x) for x in changed) or '无'}。",
        f"- 局部挽回编辑检出：{', '.join(_short(x) for x in rescued) or '无'}。",
        f"- 改为局部弃权：{', '.join(_short(x) for x in abstained) or '无'}。",
        f"- 新增未编辑局部误报：{', '.join(_short(x) for x in new_fp) or '无'}。",
        f"- 总体改变：{', '.join(_short(x) for x in overall_changed) or '无'}；"
        f"总体编辑挽回：{', '.join(_short(x) for x in overall_rescued) or '无'}；"
        f"新增总体弃权：{', '.join(_short(x) for x in overall_new_abstain) or '无'}。",
        f"- 提示送达但所有候选都未解释：{', '.join(_short(x) for x in hint_none_explained) or '无'}；"
        f"部分候选未解释：{', '.join(_short(x) for x in hint_partial) or '无'}。",
        "",
        "## 逐图",
        "",
        "| 样本 | 真值局部 | 1d64fa24 局部/总体 | A 局部/总体 | B 局部/总体 | B 提示 | B 提示后调用 | B 检查 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {_short(row['sample_id'])} | {row['truth_local']} | "
            f"{row['baseline_local']}/{row['baseline_overall']} | "
            f"{row['A_local']}/{row['A_overall']} | "
            f"{row['B_local']}/{row['B_overall']} | "
            f"{'是' if row['B_hint'] else '否'} "
            f"{row['B_hint_ids']} | "
            f"{row['B_calls_after_hint'] or '—'} | "
            f"{row['B_checks'] or '—'} |")
    lines += ["", "## B 提示与解释", ""]
    for sid in samples:
        case = cases["B"].get(sid) or {}
        if not case.get("hint_delivered"):
            continue
        lines.append(f"### {_short(sid)}")
        lines.append(f"- 提示候选：{', '.join(case.get('hint_ids') or [])}")
        lines.append(f"- 提示后调用：{_join(case.get('calls_after_hint')) or '—'}")
        lines.append(f"- 最终局部：{case.get('local')}；总体：{case.get('overall')}")
        for candidate in case.get("hint_candidates") or []:
            lines.append(
                f"- {candidate.get('candidate_id')} bbox={candidate.get('bbox_normalized_1000')} "
                f"mean={candidate.get('mean_response')} "
                f"rel={candidate.get('reliability')} "
                f"explained={candidate.get('explained')}")
        lines.append(f"- 报告：{case.get('report')}")
        lines.append("")
    lines += [
        "",
        "## 说明",
        "",
        "- `explained` 只检查最终文本是否在同一句/同一行写出候选 ID 或完整 bbox",
        "  与排除依据；是否为真实可见证据仍需人工核对。",
        "- 提示属于局部证据返回的一部分，不写入 `last_check_checks`；",
        "  每会话独立 LAST CHECK 仍最多一次。",
        "",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def _join(values):
    return "→".join(values or [])


if __name__ == "__main__":
    raise SystemExit(main())
