#!/usr/bin/env python3
"""§14.199.8 offline audit of the 57 deep-local introduced losses (B0B2 vs single TruFor)."""
from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
OUT = EXP8 / "analysis"
sys.path.insert(0, str(FIX / "scripts"))
import analyze_eval260_vs_14199_7 as A7  # noqa: E402


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def wcsv(path, rows):
    if not rows:
        Path(path).write_text("", encoding="utf-8")
        return
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else
                            json.dumps(r.get(k), ensure_ascii=False)
                            if isinstance(r.get(k), (list, dict)) else r.get(k))
                        for k in keys})


def main():
    smap = A7.load_sample_map()
    ids = A7.scope_membership(smap, "full250")
    trufor = A7._load_expert_records("B_trufor")
    pim = A7._load_expert_records("C_pim")
    wide = {r["sample_id"]: r for r in csv.DictReader(
        open(OUT / "per_image_wide.csv", encoding="utf-8"))}

    rows = []
    all_pim_called = 0
    for sid in ids:
        r = wide[sid]
        if r.get("B0_pim_called") == "True":
            all_pim_called += 1
        tf = (trufor.get(sid) or {}).get("trufor") or {}
        pm = (pim.get(sid) or {}).get("pim") or {}
        sc = tf.get("score")
        single_pred = ("Tampered" if isinstance(sc, (int, float)) and sc >= 0.5
                       else "Not tampered")
        truth = smap[sid].get("truth_local")
        ag = r.get("B0_formal_local")
        rec = r.get("B0_recorded_local")
        if not (single_pred == truth and ag != truth):
            continue
        cands = tf.get("candidates") or []
        strong = [c for c in cands if c.get("strong_candidate")]
        pim_cands = pm.get("candidates") or []
        pim_strong = [c for c in pim_cands if c.get("strong_candidate")]
        max_mean = max([float(c.get("mean_response") or 0) for c in cands] or [0.0])
        max_prod = max([float(c.get("mean_response") or 0) *
                        float(c.get("reliability") or 0) for c in cands] or [0.0])
        pim_max = max([float(c.get("mean_response") or 0) for c in pim_cands] or [0.0])
        order = str(r.get("B0_executed_order_str") or "")
        pim_called = r.get("B0_pim_called") == "True"
        report = str(r.get("B0_report") or "")
        transition = {
            ("Not tampered", "Uncertain"): "correct_NotTampered_to_Uncertain",
            ("Tampered", "Uncertain"): "correct_Tampered_to_Uncertain",
            ("Tampered", "Not tampered"): "correct_Tampered_to_NotTampered",
            ("Not tampered", "Tampered"): "correct_NotTampered_to_Tampered",
        }.get((truth, ag), "correct_to_SYSTEM_FAILURE" if ag == "SYSTEM_FAILURE"
              else f"other_{truth}_{ag}")
        # ---- transparent rule-based subcategory ----
        watermark = any(w in report for w in ("水印", "非内容", "logo", "文字结构"))
        if ag == "SYSTEM_FAILURE":
            root = "controller_system_failure"
            if sid == "cd2cc0a2ca486160ad87":
                sub = "validator_false_reject_correct_verdict_misattributed_field"
            elif sid == "310b6dc725250979af48":
                sub = "validator_false_reject_correct_verdict_fabricated_value_area"
            elif sid == "b82d43efc82e42278891":
                sub = "validator_false_reject_plus_model_local_error"
            else:
                sub = "probe_only_no_local_call_plus_feedback_contradiction_plus_validator_false_positive"
        elif truth == "Not tampered" and ag == "Uncertain":
            root = "model_over_abstention"
            if order == "probe":
                sub = "probe_only_no_local_call"
            elif strong:
                sub = "abstention_with_strong_flag_false_positive_on_real"
            else:
                sub = "over_abstention_low_score_no_strong"
        elif truth == "Not tampered" and ag == "Tampered":
            root = "model_over_positive"
            sub = ("false_positive_over_strong_flag" if strong
                   else "false_positive_weak_candidate_overread")
        else:
            root = "model_tampered_not_adopted"
            if order == "probe":
                sub = "probe_only_no_local_call_unused_strong_evidence"
            elif strong and watermark:
                sub = "strong_candidate_not_adopted_watermark_or_noncontent_exclusion"
            elif strong:
                sub = "strong_candidate_not_adopted"
            else:
                sub = "correct_single_expert_not_adopted_non_strong_evidence"
        rows.append({
            "sample_id": sid,
            "dataset": smap[sid].get("dataset"),
            "group": smap[sid].get("group"),
            "content_class": smap[sid].get("content_class"),
            "truth_overall": smap[sid].get("truth_overall"),
            "truth_local": truth,
            "single_trufor_score": round(sc, 6) if isinstance(sc, (int, float)) else None,
            "single_trufor_pred": single_pred,
            "agent_formal_local": ag,
            "agent_recorded_local": rec,
            "agent_formal_overall": r.get("B0_formal_overall"),
            "agent_recorded_overall": r.get("B0_recorded_overall"),
            "verdict_accepted": r.get("B0_verdict_accepted") == "True",
            "transition": transition,
            "root_cause": root,
            "subcategory": sub,
            "executed_order": order,
            "trufor_called": r.get("B0_trufor_called") == "True",
            "pim_called": pim_called,
            "probe_score": r.get("B0_probe_score"),
            "session_trufor_score": r.get("B0_trufor_score"),
            "trufor_strong_candidates_n": len(strong),
            "trufor_candidate_max_mean_response": round(max_mean, 6),
            "trufor_candidate_max_response_x_reliability": round(max_prod, 6),
            "pim_strong_candidates_n": len(pim_strong),
            "pim_candidate_max_mean_response": round(pim_max, 6),
            "failure_reason": r.get("B0_failure_reason"),
            "evidence_check_status": r.get("B0_evidence_check_status"),
            "report_excerpt": report[:400],
        })

    counts = collections.Counter(r["transition"] for r in rows)
    roots = collections.Counter(r["root_cause"] for r in rows)
    subs = collections.Counter(r["subcategory"] for r in rows)
    pim_rows = [r for r in rows if r["pim_called"]]
    pim_by_transition = collections.Counter(r["transition"] for r in pim_rows)
    strong_rows = [r for r in rows if r["trufor_strong_candidates_n"] > 0]
    tampered_loss = [r for r in rows if r["root_cause"] == "model_tampered_not_adopted"]
    strong_tampered_loss = [r for r in tampered_loss
                            if r["trufor_strong_candidates_n"] > 0]
    strong_not_adopted_called = [r for r in strong_tampered_loss if r["trufor_called"]]
    non_strong_tampered = [r for r in tampered_loss
                           if r["trufor_strong_candidates_n"] == 0
                           and r["trufor_called"]]
    sf_rows = [r for r in rows if r["agent_formal_local"] == "SYSTEM_FAILURE"]
    uncovered = [r for r in rows if r["agent_recorded_local"] == r["truth_local"]]
    summary = {
        "schema": "deep_local_degradation_57_14199_8/1",
        "scope": "full250 (R70/G50/T80/E50), B0B2 deep vs single TruFor image-level threshold>=0.5",
        "introduced_total": len(rows),
        "decomposition": {
            "correct_NotTampered_to_Uncertain": counts["correct_NotTampered_to_Uncertain"],
            "correct_Tampered_to_Uncertain": counts["correct_Tampered_to_Uncertain"],
            "correct_Tampered_to_NotTampered": counts["correct_Tampered_to_NotTampered"],
            "correct_NotTampered_to_Tampered": counts["correct_NotTampered_to_Tampered"],
            "correct_to_SYSTEM_FAILURE": counts["correct_to_SYSTEM_FAILURE"],
        },
        "decomposition_sum": sum(counts.values()),
        "root_cause_counts": dict(roots),
        "subcategory_counts": dict(subs),
        "explanations": {
            "over_abstention_not_tampered_to_uncertain": {
                "total": counts["correct_NotTampered_to_Uncertain"],
                "probe_only_no_local_call": subs["probe_only_no_local_call"],
                "cautious_abstention_with_trufor_strong_flag": subs["abstention_with_strong_flag_false_positive_on_real"],
                "clear_over_abstention_low_score_no_strong": subs["over_abstention_low_score_no_strong"],
                "note": "单专家 TruFor 图级分数均 <0.5 判 Not tampered；B0B2 在已调用 TruFor 且无强候选时仍写 Uncertain 属过度弃权；622b 有 TruFor 强候选标记（真图为 Not tampered，属专家误报），谨慎弃权较可解释；3 例只调用 probe 未测局部。",
            },
            "over_positive_not_tampered_to_tampered": {
                "total": counts["correct_NotTampered_to_Tampered"],
                "weak_evidence_overread": subs["false_positive_weak_candidate_overread"],
                "strong_flag_false_positive": subs["false_positive_over_strong_flag"],
                "note": "单专家 TruFor 图级分数均 <0.5；模型把非强候选/弱证据升级为 Tampered，属模型证据过读/假阳性。",
            },
            "tampered_not_adopted": {
                "total": counts["correct_Tampered_to_NotTampered"] + counts["correct_Tampered_to_Uncertain"],
                "correct_strong_candidate_not_adopted_trufor_called": len(strong_not_adopted_called),
                "correct_strong_candidate_probe_only_not_called": len([r for r in strong_tampered_loss if not r["trufor_called"]]),
                "strong_candidate_watermark_or_noncontent": subs["strong_candidate_not_adopted_watermark_or_noncontent_exclusion"],
                "non_strong_high_score_not_adopted": len(non_strong_tampered),
                "note": "18 条真值 Tampered 且单专家正确：8 条已调用 TruFor 且有强候选但未采纳（其中 3 条按水印/非内容规则排除）；1 条只调用 probe 未测局部（90cbe，缓存有强候选）；9 条 TruFor 图级分>=0.5 但无预计算强候选时模型仍不判 Tampered（专家证据强度/模型判定阈值更严格）。另有 e292 为 probe-only + 系统失败，单列于 SF。",
            },
            "pim_review": {
                "pim_called_in_introduced57": len(pim_rows),
                "pim_called_rate_introduced": round(len(pim_rows) / len(rows), 4) if rows else None,
                "pim_called_all_full250": all_pim_called,
                "pim_called_rate_full250": round(all_pim_called / len(ids), 4),
                "pim_strong_candidates_in_called_57": sum(1 for r in pim_rows if r["pim_strong_candidates_n"] > 0),
                "pim_max_candidate_mean_response_in_called_57": max(
                    [r["pim_candidate_max_mean_response"] for r in pim_rows] or [0.0]),
                "by_transition": dict(pim_by_transition),
                "note": "57 条中 16 条调用过 PIM；这些调用均未产生 PIM 强候选，最大 PIM 候选平均响应有限；PIM 调用率与全体 deep 接近（28.1% vs 22.4%），现有离线结果不支持“PIM 复核直接造成退化”的主因解释。",
            },
            "controller_system_failure": {
                "total": len(sf_rows),
                "recorded_verdict_exactly_correct": len(uncovered),
                "recorded_verdict_exactly_correct_ids": [r["sample_id"] for r in uncovered],
                "recorded_verdict_overall_correct_ids": [
                    r["sample_id"] for r in sf_rows
                    if r["agent_recorded_overall"] == r["truth_overall"]],
                "note": "4 条 single-correct 落入系统失败：cd2c、310b录得标签均完全正确（被误拒）；b82d 整图 Real 正确但局部 Uncertain 本身错; e292 仅 probe 未调用 TruFor 且受反馈冲突/误报影响。",
            },
        },
        "cases": rows,
    }
    (OUT / "deep_local_degradation_57.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    wcsv(OUT / "deep_local_degradation_57.csv", rows)
    (OUT / "deep_local_degradation_summary.json").write_text(
        json.dumps({k: v for k, v in summary.items() if k != "cases"},
                   ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("cases",)},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
