#!/usr/bin/env python3
"""Render markdown tables from §14.199.3 analysis outputs."""
from __future__ import annotations

import json
import sys
from pathlib import Path

EXP = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a/sft_data/full_regression_14199_3_20261225")
OUT = EXP / "analysis"
ARMS = ("A0", "A1", "A2", "B0", "B1", "B2")


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def pct(v):
    return f"{v*100:.2f}%" if isinstance(v, (int, float)) else "—"


def num(v, d=4):
    return f"{v:.{d}f}" if isinstance(v, (int, float)) else "—"


def main():
    s = jload(OUT / "summary.json", {})
    lines = []

    def add(x=""):
        lines.append(x)

    # overall subset metrics
    for sub, title in (("orig60", "原60图"), ("cross80_valid76", "跨域80图有效76"),
                       ("merged_valid136", "合并有效136"), ("all140", "all140（含CORD观察，指标仅136 labeled）")):
        add(f"### {title} ({sub})")
        add("")
        add("| 组 | 模式 | n | formal总体正确/准确率 | raw总体正确/准确率 | 错误 | 弃权 | 系统失败 | Real FP | Fake检出 | 精确率/召回/F1 | 局部正确/准确率 | 局部P/R/F1 | 局部FP | 局部弃权 | 局部系统失败 | 双项同时正确 | loc_hit | bbox/mask IoU |")
        add("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for arm in ARMS:
            dm = ((s.get("subsets", {}).get(sub, {}).get("arms", {}) or {}).get(arm))
            if not dm:
                continue
            v = dm["system_formally_valid"]; r = dm["raw_model_verdict"]
            fake_n = v["n"] - v["real_n"]
            fake_detect = v["overall_correct"] - v["real_correct"]
            is_fast = s['arms'][arm]['mode'] == 'fast'
            local_prf = '—/—/—' if is_fast else f"{num(v['local_precision'])}/{num(v['local_recall'])}/{num(v['local_f1'])}"
            local_corr = '—' if is_fast else f"{v['local_correct']}/{pct(v['local_accuracy'])}"
            local_fp = '—' if is_fast else v['local_fp']
            local_unc = '—' if is_fast else v['local_uncertain']
            local_sf = '—' if is_fast else v['local_system_failure']
            both = '—' if is_fast else v['both_correct']
            loc_hit = '—' if is_fast else f"{v['loc_hit_n']}/{v['edited_n']} ({pct(v['loc_hit_rate'])})"
            loc_iou = '—' if is_fast else f"{num(v['loc_bbox_iou_mean'],3)}/{num(v['loc_mask_iou_mean'],3)}"
            add(f"| {arm} | {s['arms'][arm]['mode']} | {v['n']} | {v['overall_correct']}/{pct(v['overall_accuracy'])} | "
                f"{r['overall_correct']}/{pct(r['overall_accuracy'])} | {v['overall_error']} | {v['overall_abstain']} | "
                f"{v['overall_system_failure']} | {v['real_fp']} | {fake_detect}/{fake_n} | "
                f"{local_prf} | {local_corr} | {local_prf} | {local_fp} | {local_unc} | {local_sf} | {both} | "
                f"{loc_hit} | {loc_iou} |")
        add("")

    # fast protocol/efficiency table from fast blocks
    for sub, title in (("orig60", "原60图"), ("cross80_valid76", "跨域80有效76"), ("merged_valid136", "合并有效136")):
        add(f"### 快判协议/调用/成本 — {title} ({sub})")
        add("")
        add("| 组 | n | formal正确 | raw正确 | 首attempt无效会话 | 首attempt格式通过率 | 有格式重试会话 | 格式重试总数 | 截断 | 强制结案 | extra-final | 平均专家调用 | 单专家结案(正确/总) | 专家调用(Probe/TruFor/PIM) | 首调Probe/TruFor/PIM | 平均轮次 | 平均输入/输出tokens | 平均耗时(s) |")
        add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|")
        for arm in ("A0", "A1", "A2"):
            block = (s.get("fast", {}).get(arm, {}) or {}).get(sub)
            if not block:
                continue
            fm = block.get("fast_metrics") or {}; pc = block.get("protocol") or {}; c = block.get("cost") or {}
            add(f"| {arm} | {fm.get('n','—')} | {fm.get('overall_correct','—')}/{pct(fm.get('overall_accuracy'))} | "
                f"{fm.get('raw_overall_correct','—')}/{pct(fm.get('raw_overall_accuracy'))} | "
                f"{pc.get('sessions_first_attempt_invalid','—')} | {pct(pc.get('first_attempt_format_pass_rate'))} | "
                f"{pc.get('sessions_with_format_retry','—')} | {pc.get('format_retries_total','—')} | "
                f"{pc.get('truncated_calls','—') if 'truncated_calls' in pc else c.get('truncated_calls_total','—')} | "
                f"{pc.get('forced_closing_sessions','—')} | {pc.get('extra_final_only_used_sessions','—')} | "
                f"{num(fm.get('calls_mean'),3)} | {fm.get('single_expert_correct','—')}/{fm.get('single_expert','—')} | "
                f"{fm.get('calls_probe','—')}/{fm.get('calls_trufor','—')}/{fm.get('calls_pim','—')} | "
                f"{fm.get('first_probe','—')}/{fm.get('first_trufor','—')}/{fm.get('first_pim','—')} | "
                f"{num(c.get('model_turns_mean'),2)} | {num(pc.get('input_tokens_mean'),1)}/{num(pc.get('generated_tokens_mean'),1)} | "
                f"{num(c.get('elapsed_s_mean'),1)} |")
        add("")

    # deep protocol/efficiency table
    for sub, title in (("orig60", "原60图"), ("cross80_valid76", "跨域80有效76"), ("merged_valid136", "合并有效136")):
        add(f"### 深判协议/调查/synthesis — {title} ({sub})")
        add("")
        add("| 组 | n | formal总体/局部正确 | raw总体/局部正确 | 局部P/R/F1 | 局部FP | 局部system failure | loc_hit | bbox/mask IoU | 局部先测/首裁前补测 | LAST CHECK反馈/检查/退回补测 | TruFor/PIM调用 | PIM首调/复核/同区 | 双专家同区 | 强GT证据采纳 | synthesis完成 | fact/report问题 | 平均输入/输出tokens | 平均耗时(s) |")
        add("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|")
        for arm in ("B0", "B1", "B2"):
            block = (s.get("deep", {}).get(arm, {}) or {}).get(sub)
            if not block:
                continue
            dm = block.get("deep_metrics") or {}; inv = dm.get("investigation") or {}; v = dm.get("valid") or {}; r = dm.get("raw") or {}
            c = block.get("cost") or {}; ad = block.get("adoption") or {}; sr = block.get("same_region_fusion") or {}
            rep = dm.get("report_quality") or {}
            pim = dm.get("pim_arm") or {}
            add(f"| {arm} | {v.get('n','—')} | {v.get('overall_correct','—')}/{v.get('local_correct','—')} | "
                f"{r.get('overall_correct','—')}/{r.get('local_correct','—')} | "
                f"{num(v.get('local_precision'))}/{num(v.get('local_recall'))}/{num(v.get('local_f1'))} | {v.get('local_fp','—')} | "
                f"{v.get('local_system_failure','—')} | {v.get('loc_hit_n','—')}/{v.get('edited_n','—')} | "
                f"{num(v.get('loc_bbox_iou_mean'),3)}/{num(v.get('loc_mask_iou_mean'),3)} | "
                f"{inv.get('local_before_first_verdict_n','—')}/{inv.get('pre_verdict_proactive_samples_n','—')} | "
                f"{inv.get('last_check_feedback_samples_n','—')}/{inv.get('last_check_checks_total','—')}/{inv.get('last_check_retest_calls_n','—')} | "
                f"{inv.get('trufor_called_n','—')}/{inv.get('pim_called_n','—')} | "
                f"{pim.get('pim_first_calls_n', inv.get('pim_first_calls_n','—'))}/{pim.get('pim_review_calls_n', inv.get('pim_review_calls_n','—'))}/{pim.get('same_region_n','—')} | "
                f"{sr.get('same_region_candidate_n','—')} | "
                f"{ad.get('strong_on_gt_adopted_n','—')}/{ad.get('strong_on_gt_n','—')} | "
                f"{rep.get('synthesis_completed_n','—')}/{rep.get('synthesis_completed_rate') and pct(rep.get('synthesis_completed_rate')) or '—'} | "
                f"{rep.get('fact_reference_error_samples_n','—')}/{rep.get('report_issue_samples_n','—')} | "
                f"{num(block.get('protocol',{}).get('input_tokens_mean'),1)}/{num(block.get('protocol',{}).get('generated_tokens_mean'),1)} | "
                f"{num(c.get('elapsed_s_mean'),1)} |")
        add("")

    # group/dataset/domain compact table for merged_valid136
    for gname, target in (("group", s.get("group_stats", {})),
                          ("content domain", s.get("domain_stats", {})),
                          ("dataset", s.get("dataset_stats", {}))):
        add(f"### {gname} — merged_valid136")
        add("")
        keys = sorted(target)
        arms = list(ARMS)
        add("| 分组 | " + " | ".join(arms) + " |")
        add("|---|" + "---|" * len(arms))
        for k in keys:
            row = [f"| {k} "]
            for arm in arms:
                dm = ((target.get(k, {}).get("merged_valid136", {}) or {}).get(arm))
                if not dm:
                    row.append(" | — ")
                    continue
                v = dm["system_formally_valid"]
                row.append(f" | overall {v['overall_correct']}/{v['n']} ({pct(v['overall_accuracy'])}); "
                           f"local {v['local_correct']}/{v['n']} F1 {num(v['local_f1'],3)}; "
                           f"abst {v['overall_abstain']}; sf {v['overall_system_failure']} ")
            add("".join(row) + " |")
        add("")

    # paired statistics
    add("### 配对变化（merged_valid136，formal）")
    add("")
    add("| 对比 | 维度 | A正确/B正确 | Δpp | 95%CI(pp) | McNemar p | 转移 |")
    add("|---|---|---|---:|---|---:|---|")
    for pair, st in sorted((s.get("paired_statistics", {}).get("merged_valid136", {}) or {}).items()):
        for dim in ("overall", "local"):
            if dim not in st:
                continue
            x = st[dim]
            trans = "; ".join(f"{k}:{v}" for k, v in (x.get("transitions") or {}).items())
            add(f"| {pair} | {dim} | {x.get('correct_a')}/{x.get('correct_b')} | {x.get('delta_pp')} | "
                f"{x.get('bootstrap_ci95_pp')} | {x.get('mcnemar_exact_p')} | {trans} |")
    add("")

    # cost comparison overall
    add("### 成本/协议总览（merged_valid136 与 all140）")
    add("")
    csv_path = OUT / "cost_comparison.csv"
    if csv_path.exists():
        import csv as _csv
        rows = list(_csv.DictReader(open(csv_path, encoding="utf-8")))
        add("| 子集 | 组 | 模式 | n | formal准确率 | raw准确率 | 格式重试总数 | 首attempt格式通过率 | 强制结案 | 平均输入tokens | 平均输出tokens | retry输入/输出tokens | 平均专家调用 | 平均轮次 | 平均耗时s |")
        add("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for r in rows:
            if r["subset"] not in ("merged_valid136", "all140"):
                continue
            add(f"| {r['subset']} | {r['arm']} | {r['mode']} | {r['n']} | {pct(float(r['formal_accuracy'])) if r['formal_accuracy'] else '—'} | "
                f"{pct(float(r['raw_accuracy'])) if r['raw_accuracy'] else '—'} | {r.get('format_retries_total','')} | "
                f"{pct(float(r['first_attempt_format_pass_rate'])) if r.get('first_attempt_format_pass_rate') else '—'} | "
                f"{r.get('forced_closing_sessions','')} | {num(float(r['input_tokens_mean']),1) if r.get('input_tokens_mean') else '—'} | "
                f"{num(float(r['generated_tokens_mean']),1) if r.get('generated_tokens_mean') else '—'} | "
                f"{r.get('retry_input_tokens_total','')}/{r.get('retry_generated_tokens_total','')} | "
                f"{num(float(r['expert_calls_mean']),3) if r.get('expert_calls_mean') else '—'} | "
                f"{num(float(r['model_turns_mean']),2) if r.get('model_turns_mean') else '—'} | "
                f"{num(float(r['elapsed_s_mean']),1) if r.get('elapsed_s_mean') else '—'} |")
        add("")

    print("\n".join(lines))


if __name__ == "__main__":
    main()
