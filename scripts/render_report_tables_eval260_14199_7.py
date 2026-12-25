#!/usr/bin/env python3
"""Render compact markdown tables from analysis/summary_14199_7.json."""
from __future__ import annotations

import json
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
OUT = EXP / "analysis"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def pct(v):
    return "—" if v is None else f"{v*100:.2f}%"


def num(v, n=3):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.{n}f}"
    return str(v)


def scope_table(summary):
    lines = ["### 250/237/CORD 三口径总表（formal 有效，弃权/系统失败计入分母）", "",
             "| 口径 | 组 | N | 正确 | formal Acc | wrong | 弃权 | SF | valid Ans Acc | raw正确 | raw Acc | RealFP | FakeMiss | Real P/R/F1 | Fake P/R/F1 |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for scope in ("full250", "isolated237", "cord10"):
        for g in ("A1", "A3", "B0", "B2"):
            b = summary["groups"][g]["scopes"][scope]
            f = b.get("formal") or {}
            r = b.get("raw") or {}
            if f:
                lines.append(
                    f"| {scope} | {g} | {b.get('n')} | {f.get('correct')} | {pct(f.get('accuracy'))} | "
                    f"{f.get('wrong')} | {f.get('abstain')} | {f.get('system_failure')} | "
                    f"{pct(f.get('valid_answer_accuracy'))} | {r.get('correct')} | {pct(r.get('accuracy'))} | "
                    f"{f.get('real_fp')} | {f.get('fake_miss')} | "
                    f"{num(f.get('real_precision'))}/{num(f.get('real_recall'))}/{num(f.get('real_f1'))} | "
                    f"{num(f.get('fake_precision'))}/{num(f.get('fake_recall'))}/{num(f.get('fake_f1'))} |")
            else:
                lines.append(
                    f"| {scope} | {g} | {b.get('n')} | 观察集无真值 | raw={b.get('raw_verdict_counts')} | "
                    f"formal={b.get('formal_verdict_counts')} | accepted={b.get('accepted_n')} | "
                    f"SF={b.get('system_failure_n')} | abstain={b.get('active_abstain_n')} | — | — | — | — | — | — |")
    lines.append("")
    return "\n".join(lines)


def breakdown_table(summary, dim, title):
    lines = [f"### {title}", "",
             "| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|"]
    d = summary["breakdowns"].get(dim) or {}
    strata = sorted({s for g in d.values() for s in g.keys()})
    for stratum in strata:
        for g in ("A1", "A3", "B0", "B2"):
            canon = "B0B2" if g in ("B0", "B2") else g
            b = (d.get(canon) or {}).get(stratum)
            if not b:
                continue
            f = b.get("formal") or {}
            lf = b.get("local_formal") or {}
            loc = b.get("localization_formal") or {}
            lines.append(
                f"| {stratum} | {g} | {b.get('n')} | {f.get('correct')} | {pct(f.get('accuracy'))} | "
                f"{f.get('abstain')} | {f.get('system_failure')} | {f.get('real_fp')} | {f.get('fake_miss')} | "
                f"{lf.get('tp')}/{lf.get('fp')}/{lf.get('fn')} | "
                f"{num(lf.get('precision'))}/{num(lf.get('recall'))}/{num(lf.get('f1'))} | "
                f"{num(loc.get('hit_rate'))} | {num(loc.get('iou_bbox_mean'))}/{num(loc.get('iou_mask_mean'))} |")
    lines.append("")
    return "\n".join(lines)


def local_table(summary):
    lines = ["### 深判 B0B2 局部能力与定位（按深判显著口径与掩码类别分开）", "",
             "| 口径 | N | edited | unedited | TP | FP | FN | TN | 局部P | 局部R | 局部F1 | 局部Acc | 局部弃权 | 局部SF | 双项同时正确 | loc分母 | loc命中 | bbox IoU | mask IoU |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for scope in ("full250", "isolated237"):
        b = summary["groups"]["B0"]["scopes"][scope]
        lf = b.get("local_formal") or {}
        loc = b.get("localization_formal") or {}
        lines.append(
            f"| {scope} | {lf.get('n')} | {lf.get('edited_n')} | {lf.get('unedited_n')} | "
            f"{lf.get('tp')} | {lf.get('fp')} | {lf.get('fn')} | {lf.get('tn')} | "
            f"{num(lf.get('precision'))} | {num(lf.get('recall'))} | {num(lf.get('f1'))} | "
            f"{pct(lf.get('accuracy'))} | {lf.get('abstain')} | {lf.get('system_failure')} | "
            f"{lf.get('both_correct')} | {loc.get('denominator_n')} | {loc.get('hit_n')} ({pct(loc.get('hit_rate'))}) | "
            f"{num(loc.get('iou_bbox_mean'))} | {num(loc.get('iou_mask_mean'))} |")
    # mask category rows from breakdowns
    d = summary["breakdowns"].get("mask_category") or {}
    for stratum in sorted({s for g in d.values() for s in g}):
        if stratum == "none":
            continue
        b = (d.get("B0B2") or {}).get(stratum)
        if not b:
            continue
        lf = b.get("local_formal") or {}
        loc = b.get("localization_formal") or {}
        lines.append(
            f"| mask:{stratum} | {lf.get('n')} | {lf.get('edited_n')} | {lf.get('unedited_n')} | "
            f"{lf.get('tp')} | {lf.get('fp')} | {lf.get('fn')} | {lf.get('tn')} | "
            f"{num(lf.get('precision'))} | {num(lf.get('recall'))} | {num(lf.get('f1'))} | "
            f"{pct(lf.get('accuracy'))} | {lf.get('abstain')} | {lf.get('system_failure')} | "
            f"{lf.get('both_correct')} | {loc.get('denominator_n')} | {loc.get('hit_n')} ({pct(loc.get('hit_rate'))}) | "
            f"{num(loc.get('iou_bbox_mean'))} | {num(loc.get('iou_mask_mean'))} |")
    lines.append("")
    return "\n".join(lines)


def agent_table(summary):
    lines = ["### Agent 自主调查（full250）", "",
             "| 组 | first PROBE | first TruFor | first PIM | calls | Probe/TruFor/PIM | 单/双/三专家 | 主动前补测样本 | LAST CHECK触发样本 | LAST CHECK退回调用 | fast复核调用 | PIM调用样本/次数/复核 | 强证据采纳/否决/弃权/SF | 强证据onGT采纳/未采纳 |",
             "|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---|"]
    for g in ("A1", "A3", "B0", "B2"):
        a = summary["agent_autonomy"][("B0B2" if g in ("B0", "B2") else g)]["full250"]
        ct = a.get("calls_by_tool") or {}
        lines.append(
            f"| {g} | {a.get('first_probe_n')} | {a.get('first_trufor_n')} | {a.get('first_pim_n')} | "
            f"{a.get('expert_calls_total')} | {ct.get('probe',0)}/{ct.get('trufor',0)}/{ct.get('pim',0)} | "
            f"{a.get('single_expert_sessions')}/{a.get('dual_expert_sessions')}/{a.get('triple_expert_sessions')} | "
            f"{a.get('proactive_pre_verdict_samples_n')} | {a.get('last_check_triggered_n')} | "
            f"{a.get('last_check_retest_calls_n')} | {a.get('fast_real_review_calls_n')} | "
            f"{a.get('pim_called_sessions_n')}/{a.get('pim_calls_total')}/{a.get('pim_review_calls_n')} | "
            f"{a.get('strong_adopted_sessions_n')}/{a.get('strong_rejected_sessions_n')}/{a.get('strong_abstained_sessions_n')}/{a.get('strong_system_failure_sessions_n')} | "
            f"{a.get('strong_on_gt_adopted_sessions_n')}/{a.get('strong_on_gt_not_adopted_sessions_n')} |")
    lines.append("")
    return "\n".join(lines)


def cost_table(summary):
    lines = ["### 工程与成本（full250）", "",
             "| 组 | turns均值 | attempts均值 | input tokens | generated tokens | retries/会话 | trunc/SF校验失败 | 纠正尝试/采纳 | extra-final/强制/预算耗尽 | synth完成率 | 单图耗时mean/P50/P95 | 批墙钟和 | 启动和 | 缓存命中率 | 峰值显存GB |",
             "|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|"]
    for g in ("A1", "A3", "B0", "B2"):
        e = summary["engineering_cost"][("B0B2" if g in ("B0", "B2") else g)]["full250"]
        lines.append(
            f"| {g} | {num(e.get('model_turns_mean'),2)} | {num(e.get('model_call_attempts_mean'),2)} | "
            f"{e.get('input_tokens_total')} | {e.get('generated_tokens_total')} | "
            f"{e.get('format_retries_total')}/{e.get('format_retry_sessions_n')} | "
            f"{e.get('truncated_calls_total')}/{e.get('validation_failed_sessions_n')} | "
            f"{e.get('correction_attempted_sessions_n')}/{e.get('correction_adopted_sessions_n')} | "
            f"{e.get('extra_final_only_sessions_n')}/{e.get('forced_conclusion_sessions_n')}/{e.get('budget_exhausted_sessions_n')} | "
            f"{pct(e.get('synthesis_completed_rate'))} | "
            f"{num(e.get('elapsed_s_mean'),1)}/{num(e.get('elapsed_s_p50'),1)}/{num(e.get('elapsed_s_p95'),1)} | "
            f"{num(e.get('batch_wall_s_sum'),1)} | {num(e.get('server_startup_s_sum'),1)} | "
            f"{pct(e.get('expert_cache_hit_rate'))} | {num(e.get('batch_peak_vram_gb_max'),2)} |")
    lines.append("")
    return "\n".join(lines)


def single_tables(summary):
    lines = ["### 单专家基线（full250 / isolated237；沿用现有阈值）", "",
             "| 专家/口径 | scope | N | 正确/TN | FP | FN | Precision | Recall | F1 | Acc | RealFP/FakeMiss |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for scope in ("full250", "isolated237"):
        st = summary["single_expert"][scope]
        pr = st.get("probe") or {}
        pf = pr.get("formal") or {}
        lines.append(
            f"| PROBE score>=0.5 总体 | {scope} | {pf.get('n')} | {pf.get('correct')} | {pf.get('real_fp')} | {pf.get('fake_miss')} | "
            f"{num(pf.get('fake_precision'))} | {num(pf.get('fake_recall'))} | {num(pf.get('fake_f1'))} | {pct(pf.get('accuracy'))} | "
            f"RealFP={pct(pf.get('real_fp_rate'))}/FakeMiss={pct(pf.get('fake_miss_rate'))} |")
        tf = st.get("trufor_local") or {}
        lines.append(
            f"| TruFor score>=0.5 局部 | {scope} | {tf.get('n')} | {tf.get('tp')}/{tf.get('tn')} | {tf.get('fp')} | {tf.get('fn')} | "
            f"{num(tf.get('precision'))} | {num(tf.get('recall'))} | {num(tf.get('f1'))} | {pct(tf.get('accuracy'))} | — |")
        pd = st.get("pim_diagnostic") or {}
        for nm, label in (("map>=0.5_high_response", "PIM map>=0.5 诊断"),
                          ("strong_candidate(mean>=0.90)", "PIM strong>=0.90 诊断")):
            m = pd.get(nm) or {}
            lines.append(
                f"| {label}（非正式裁决） | {scope} | {m.get('n')} | {m.get('tp')}/{m.get('tn')} | {m.get('fp')} | {m.get('fn')} | "
                f"{num(m.get('precision'))} | {num(m.get('recall'))} | {num(m.get('f1'))} | — | "
                f"Tampered检出={pct(m.get('tampered_detection_rate'))} / UneditedFP={pct(m.get('untampered_fp_rate'))} |")
    # localization
    lines += ["", "| 专家定位 | scope | 分母(edited有mask) | map命中 | map bbox IoU | map mask IoU | top1候选命中 | top1 bbox/mask IoU |",
              "|---|---|---:|---:|---:|---:|---:|---|"]
    loc = summary.get("single_expert_localization") or {}
    for scope in ("full250", "isolated237"):
        for exp in ("trufor", "pim"):
            m = (loc.get(scope) or {}).get(exp) or {}
            lines.append(
                f"| {exp} | {scope} | {m.get('denominator_n')} | {m.get('hit_n')} ({pct(m.get('hit_rate'))}) | "
                f"{num(m.get('iou_bbox_mean'))} | {num(m.get('iou_mask_mean'))} | "
                f"{m.get('candidate_top1_hit_n')} ({pct(m.get('candidate_top1_hit_rate'))}) | "
                f"{num(m.get('candidate_top1_iou_bbox_mean'))}/{num(m.get('candidate_top1_iou_mask_mean'))} |")
    # agent vs single
    lines += ["", "### Agent vs 单专家（挽回/引入）", "",
              "| 组 | scope | 对比 | N | 都对 | Agent挽回 | Agent引入 | 都错 |",
              "|---|---|---|---:|---:|---:|---:|---:|"]
    av = summary.get("agent_vs_single_expert") or {}
    for g in ("A1", "A3", "B0B2"):
        for scope in ("full250", "isolated237"):
            cmp = (av.get(scope) if False else (av.get(g) or {}).get(scope) or {})
            for key, label in (("probe_overall", "vs PROBE总体"), ("trufor_local", "vs TruFor局部")):
                if key not in cmp:
                    continue
                m = cmp[key]
                lines.append(
                    f"| {g} | {scope} | {label} | {m.get('n')} | {m.get('both_correct')} | "
                    f"{m.get('agent_correct_probe_wrong_rescued')} | {m.get('agent_wrong_single_correct_introduced')} | "
                    f"{m.get('both_wrong')} |")
    lines.append("")
    return "\n".join(lines)


def paired_table(summary):
    lines = ["### 逐图配对统计", "",
             "| 配对 | scope | 维度 | N | A正确 | B正确 | Δpp | fixed | broke | McNemar p | bootstrap 95%CI(pp) | transitions |",
             "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    p = summary.get("paired") or {}
    for pair in ("A1_vs_A3", "B0_vs_B2", "A1_vs_B0B2", "A3_vs_B0B2"):
        for scope in ("full250", "isolated237"):
            for dim in ("overall", "local"):
                b = ((p.get(pair) or {}).get(scope) or {}).get(dim)
                if not b:
                    continue
                lines.append(
                    f"| {pair} | {scope} | {dim} | {b.get('n')} | {b.get('correct_a')} | {b.get('correct_b')} | "
                    f"{num(b.get('delta_pp'),2)} | {b.get('fixed_n')} | {b.get('broke_n')} | "
                    f"{num(b.get('mcnemar_exact_p'),4)} | {b.get('bootstrap_ci95_pp')} | {b.get('transitions')} |")
    lines.append("")
    return "\n".join(lines)


def main():
    s = jload(OUT / "summary_14199_7.json")
    parts = ["# §14.199.7 自动生成表格", "", scope_table(s),
             local_table(s), agent_table(s), cost_table(s), single_tables(s),
             paired_table(s)]
    for dim, title in (("dataset", "按数据集"),
                       ("domain", "按内容领域（natural/face/document）"),
                       ("group_RGTE", "按真值组别 R/G/T/E"),
                       ("mask_category", "按掩码类别（定位分母）"),
                       ("mask_kind", "按原始 mask_kind"),
                       ("generation_method", "按生成方式"),
                       ("edit_method", "按编辑方式")):
        parts.append(breakdown_table(s, dim, title))
    bg = s.get("bg01_real_run_check") or {}
    parts.append("### BG-01 真实运行核对\n\n"
                 f"- state notes checked: {bg.get('state_notes_checked')}, stale: {bg.get('stale_notes')}, "
                 f"expert remaining stale: {bg.get('expert_budget_stale')}, model stale: {bg.get('model_budget_stale')}, "
                 f"budget label stale: {bg.get('budget_label_stale')}, exhausted action stale: {bg.get('exhausted_action_stale')}\n"
                 f"- by group: {bg.get('by_group')}\n")
    prior = s.get("prior_140_reference") or {}
    parts.append("### 历史140参考\n\n| 项 | data |\n|---|---|\n" + "\n".join(
        f"| {k} | {v} |" for k, v in sorted(prior.items())))
    txt = "\n\n".join(parts)
    (OUT / "report_tables_14199_7.md").write_text(txt + "\n", encoding="utf-8")
    print("wrote", OUT / "report_tables_14199_7.md", len(txt), "chars")


if __name__ == "__main__":
    main()
