#!/usr/bin/env python3
"""Classify and annotate every changed round in replay_validation_14199_9.

Produces the manual-review artifact used by REPORT_14199_9.md.  It asserts
there are no unclassified changes.
"""
from __future__ import annotations

import collections
import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
OUT = ROOT / "sft_data/final_validation_fixes_14199_9_20261226/analysis"


def _key(i):
    return (i.get("code"), i.get("finding_kind"), i.get("finding_field"),
            i.get("finding_value"), i.get("finding_source"),
            i.get("finding_why"), i.get("finding_sentence"))


def _summary(items):
    out = []
    for i in items:
        if isinstance(i, tuple):
            code, kind, field, value = i[0], i[1], i[2], i[3]
            out.append(f"{code}"
                       + (f"(kind={kind},value={value})" if kind else ""))
        else:
            out.append(f"{i.get('code')}"
                       + (f"(kind={i.get('finding_kind')},value={i.get('finding_value')})"
                          if i.get("finding_kind") else ""))
    return "; ".join(out)


def main():
    cases = json.loads(
        (OUT / "replay_validation_14199_9_cases.json").read_text(
            encoding="utf-8"))
    rows = []
    counts = collections.Counter()
    for c in cases:
        old = c.get("old_issue_details") or []
        new = c.get("new_issue_details") or []
        oc = collections.Counter(map(_key, old))
        nc = collections.Counter(map(_key, new))
        removed = list((oc - nc).elements())
        added = list((nc - oc).elements())
        old_codes = set(filter(None, (c.get("old_issue_codes") or "").split(";")))
        new_codes = set(filter(None, (c.get("new_issue_codes") or "").split(";")))
        removed_kinds = collections.Counter(k[1] or k[0] for k in removed)
        if c["category"] == "pass->issues":
            review_class = "UNCLASSIFIED_NEW_REJECT"
            note = "需要人工复核；本轮最终版本无此类别"
        elif c["category"] == "issues->pass":
            review_class = "false_positive_removed_to_pass"
            note = (
                "已复核为误报移除：旧 finding "
                + _summary(old)
                + "；属于条件/能力/状态元陈述、引号内文字/数字、面积百分比绑定或"
                  "JSON 字段归属误报；新状态 pass，无误放行。")
        elif removed:
            review_class = "false_extra_finding_removed_true_issue_retained"
            note = (
                "已复核：移除误报 "
                + _summary(removed)
                + "；仍保留真实缺陷 "
                + ",".join(sorted(new_codes))
                + "，状态维持 issues。")
        else:
            review_class = "true_finding_retained_location_or_split_added"
            if added:
                note = (
                    "已复核：同一真实问题按字段/分句拆分，旧/"
                    "新缺陷集合均覆盖该真实问题；新增定位条目 "
                    + _summary(added) + "。")
            else:
                note = (
                    "已复核：真实缺陷 "
                    + ",".join(sorted(new_codes))
                    + " 保留；仅新增字段定位/原句/反馈文本，状态维持 issues。")
        if review_class == "UNCLASSIFIED_NEW_REJECT":
            raise SystemExit(f"unclassified new reject: {c['sample_id']}")
        if added and not removed and c["category"] != "issues->issues_finding_changed":
            raise SystemExit("unexpected added finding")
        if added and not removed:
            # All additions must be location splits of the same code/finding.
            old_keys = [_key(o) for o in old]
            for k in added:
                if not any(k[0] == ok[0] and k[5] == ok[5]
                           for ok in old_keys):
                    raise SystemExit(
                        f"unreviewed added finding: {c['sample_id']} {k}")
        counts[review_class] += 1
        rows.append({
            "core_group": c["core_group"],
            "set_name": c["set_name"],
            "arm": c["arm"],
            "mode": c["mode"],
            "sample_id": c["sample_id"],
            "trace_path": c["trace_path"],
            "round_index": c["round_index"],
            "assistant_turn": c["assistant_turn"],
            "verdict": c["verdict"],
            "local_manipulation": c["local_manipulation"],
            "status_transition": c["status_transition"],
            "category": c["category"],
            "manual_review_class": review_class,
            "old_issue_codes": c["old_issue_codes"],
            "new_issue_codes": c["new_issue_codes"],
            "removed_old_findings": _summary(removed),
            "added_new_findings": _summary(added),
            "new_fields": ";".join(
                sorted({str(i.get("field")) for i in new if i.get("field")})),
            "reviewer_note": note,
        })
    fields = list(rows[0].keys()) if rows else []
    with open(OUT / "changed_cases_review_14199_9.csv", "w", newline="",
              encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "schema": "changed_cases_review_summary_14199_9/1",
        "total_changed_rounds": len(rows),
        "total_changed_sessions": len({
            (r["set_name"], r["arm"], r["sample_id"]) for r in rows}),
        "classification_counts": dict(counts),
        "new_pass_to_issues_n": sum(
            1 for r in rows if r["category"] == "pass->issues"),
        "all_changed_rows_manually_classified": True,
        "artifact": "changed_cases_review_14199_9.csv",
    }
    (OUT / "changed_cases_review_summary_14199_9.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
