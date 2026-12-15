#!/usr/bin/env python3
"""Render mechanical markdown reports for §14.138 analysis JSON."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'sft_data/deep_review_delivery_14138_20261215/analysis'
ARMS = ('A_14_130', 'B_14_136', 'C_14_138')


def load(name):
    return json.loads((OUT / name).read_text(encoding='utf-8'))


def main():
    s = load('summary.json')
    rp = load('review_permission_audit.json')
    ca = load('candidate_adoption_audit.json')
    miss = load('edited_miss_causes.json')
    un = load('unedited_fp_sources.json')
    per = load('per_image_3way.json')

    # report.md skeleton
    m = s['metrics']
    lines = [
        '# §14.138 深判局部证据投递与结案复核修复实验报告', '',
        '- 日期：2026-12-15',
        '- 分支：`codex/deep-review-preserve-coverage`（自 `origin/main` `0fe9de2d` 创建）',
        '- 对照：A=§14.130 正式深判；B=§14.136 权限修复版本；C=§14.138 当前版本',
        '- 配置：Qwen3-VL-8B-Instruct Base（无 LoRA）、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、原 60 JPEG-q95、同 baseline60 专家缓存。', '',
        '## 1. 三组总体对照（60 图）', '',
        '| 指标 | A §14.130 | B §14.136 | C §14.138 |',
        '|---|---:|---:|---:|']
    keys = [
        ('correct', '总体判对'), ('abstain', '总体弃权'),
        ('real_fp', '真图 FP'), ('fake_detected', 'Fake 检出'),
        ('local_tampered', '局部 T'), ('local_fp', '局部 FP'),
        ('local_abstain_edited', '编辑局部弃权'),
        ('unedited_local_correct', '未编辑局部对'),
        ('both_correct', 'both'), ('iou_bbox', 'bbox IoU'),
        ('iou_pixel', 'pixel IoU'), ('calls', '专家调用'),
        ('pim_calls', 'PIM 调用'), ('first_tool_counts', '首调分布'),
        ('order_len_counts', '调用长度分布'),
        ('local_expert_coverage', '局部专家覆盖样本'),
        ('edited_local_coverage', '编辑图局部覆盖'),
        ('dual_local_review_samples', '双局部专家样本数'),
        ('only_probe_samples', '仅 PROBE 结案'),
        ('turns', '轮次'), ('generated_tokens', '生成 tokens'),
        ('truncated_calls', '截断'), ('format_retries', '格式重试'),
        ('format_exhausted', 'format exhausted'),
        ('review_conflicts', '复核权限冲突轮'),
        ('protocol_violations', 'protocol violations'),
        ('coverage_failed', 'coverage failed'),
        ('joint_issues_any', '有 joint issues'),
        ('final_label_conflicts', '最终标签冲突'),
        ('unfinished_local_direct_close_audit', '审计未完成局部调查直接结案'),
        ('elapsed_s', '总耗时 s'),
    ]
    for key, label in keys:
        vals = []
        for arm in ARMS:
            v = m[arm].get(key)
            if key in ('only_probe_samples', 'dual_local_review_samples'):
                vals.append(str(len(v)) if isinstance(v, list) else str(v))
            elif key == 'unfinished_local_direct_close_audit' and arm == 'A_14_130':
                vals.append('—')
            else:
                vals.append(str(v))
        lines.append(f'| {label} | {vals[0]} | {vals[1]} | **{vals[2]}** |')
    lines += ['', '## 2. 五数据集分项', '']
    for arm in ARMS:
        lines += [f'### {arm}', '',
                  '| 数据集 | 总体对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | both | bbox IoU | pixel IoU | 调用 | 耗时s |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for ds in sorted(s['per_dataset'][arm]):
            d = s['per_dataset'][arm][ds]
            lines.append(
                f"| {ds} | {d['correct']}/{d['n']} | {d['abstain']} | "
                f"{d['real_fp']}/{d['real_n']} | {d['fake_detected']}/{d['fake_n']} | "
                f"{d['local_tampered']}/{d['edited_n']} | "
                f"{d['local_fp']}/{d['n']-d['edited_n']} | "
                f"{d['both_correct']}/{d['n']} | {d['iou_bbox']} | {d['iou_pixel']} | "
                f"{d['calls']} | {d['elapsed_s']} |")
        lines.append('')
    lines += ['## 3. 四类别分项', '',
              '| 类别 | A 对/弃权/T/FP | B 对/弃权/T/FP | C 对/弃权/T/FP |',
              '|---|---|---|---|']
    for cat in ('real_photo', 'pure_ai', 'real_base_edit', 'ai_base_edit'):
        vals = []
        for arm in ARMS:
            c = s['per_category'][arm].get(cat) or {}
            vals.append(
                f"{c.get('correct')}/{c.get('n')} / {c.get('abstain')} / "
                f"{c.get('local_tampered')} / {c.get('local_fp')}")
        lines.append(f'| {cat} | {vals[0]} | {vals[1]} | **{vals[2]}** |')
    lines += ['', '## 4. 复核权限与 wording', '',
              '见 `review_permission_audit.md`。', '',
              '## 5. 候选采纳、降级与未完成局部调查', '',
              '见 `candidate_adoption_audit.md`。', '',
              '## 6. 18 张编辑图漏检归因', '',
              '见 `edited_miss_causes.md`。', '',
              '## 7. 42 张未编辑图高响应/误报来源', '',
              '见 `unedited_fp_sources.md`。', '',
              '## 8. 相对 A/B 的变化', '',
              f"- C vs A：{s['changes_C_vs_A']}",
              f"- C vs B：{s['changes_C_vs_B']}",
              '- 逐图：`per_image_3way.csv`、`changes_C_vs_A.csv`、`changes_C_vs_B.csv`', '']
    # §14.138 new audit summaries
    lines += ['## 9. §14.138 新增审计摘要', '',
              '- 候选强度字段投递：' + json.dumps(s['candidate_strength_delivery'], ensure_ascii=False),
              '- local_closing：' + json.dumps({
                  arm: {k: s['local_closing_recheck'][arm].get(k)
                        for k in ('local_closing_checks_total',
                                  'samples_with_local_closing',
                                  'samples_rechecked_after_new_evidence',
                                  'recheck_after_new_evidence_count')}
                  for arm in ARMS}, ensure_ascii=False),
              '- 数值引用校验：' + json.dumps(s['numeric_validation'], ensure_ascii=False),
              '- PIM 请求区域投递：' + json.dumps(s['pim_region_check'], ensure_ascii=False),
              '- PIM 调用前后变化：' + json.dumps(s['pim_contribution'], ensure_ascii=False),
              '- 详细报告：`candidate_strength_delivery.md`、`local_closing_recheck_audit.md`、'
              '`numeric_validation_audit.md`、`pim_region_check_audit.md`、`pim_contribution_audit.md`。', '']
    try:
        v12 = load('valid12_comparison.json')
    except Exception:
        v12 = None
    if v12:
        lines += ['## 10. 12 样本专项验证（A/B/C）', '',
                  '| 指标 | A §14.130 | B §14.136 | C §14.138 |',
                  '|---|---:|---:|---:|']
        for key, label in (
                ('correct', '总体判对'), ('abstain', '总体弃权'),
                ('real_fp', '真图 FP'), ('fake_detected', 'Fake 检出'),
                ('local_tampered', '局部 T'), ('local_fp', '局部 FP'),
                ('local_abstain_edited', '编辑局部弃权'),
                ('unedited_local_correct', '未编辑局部对'),
                ('both_correct', 'both'), ('calls', '专家调用'),
                ('pim_calls', 'PIM 调用'), ('turns', '轮次'),
                ('generated_tokens', '生成 tokens'),
                ('truncated_calls', '截断'), ('format_retries', '格式重试'),
                ('protocol_violations', 'protocol violations'),
                ('elapsed_s', '耗时 s')):
            vals = [v12.get('metrics', {}).get(arm, {}).get(key) for arm in ARMS]
            lines.append(f'| {label} | {vals[0]} | {vals[1]} | **{vals[2]}** |')
        lines += ['',
                  '- 逐样本表：`valid12_comparison.md`；完整证据/输出/LAST CHECK：'
                  '`valid12_typical_evidence.json`、`valid12_typical_cases.md` 与 `valid12/traces/`。',
                  '- 健康度：' + json.dumps(v12.get('health', {}), ensure_ascii=False), '']
    lines += ['## 11. 结论与剩余问题', '',
              '见 `conclusion.md`。', '']
    (OUT / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    # review_permission_audit.md
    r = ['# §14.138 复核动作权限审计', '',
         'C=§14.138；B=§14.136 对照（B 审计字段）；A 无权限审计，使用 main trace 复核消息/下一轮 protocol 扫描。', '',
         '## 汇总', '']
    for arm in ARMS:
        r.append(f"### {arm}")
        summ = rp['summary_by_arm'][arm]
        for k, v in summ.items():
            if k in ('retest_rounds', 'candidate_strength_review_rounds'):
                continue
            r.append(f'- {k}: {v}')
        r.append('')
    r += ['## C 实际补测轮', '',
          '| sample_id | round | types | allowed_tools | called_tools | after | judgment | new_evidence | new_tools |',
          '|---|---:|---|---|---|---|---|---|---|']
    for x in rp['summary_by_arm']['C_14_138'].get('retest_rounds') or []:
        r.append(
            f"| {x['sample_id']} | {x['review_round_id']} | "
            f"{'+'.join(x['review_types'])} | {','.join(x['allowed_tools'] or [])} | "
            f"{','.join(x['called_tools'] or [])} | "
            f"{x['model_verdict']}/{x['model_local_manipulation']} | "
            f"{x['judgment_after_review']} | {x['new_evidence_added_after_review']} | "
            f"{','.join(x.get('new_tools_after_review') or [])} |")
    r += ['', '## C 复核轮原文（前 30 轮）', '']
    for rr in rp['rounds_C'][:30]:
        r += [f"### {rr['sample_id']} round {rr['review_round_id']}",
              f"- types={rr['review_types']} issues={rr['issues']} "
              f"permission={rr['permission']}",
              f"- model_action={rr['model_action']} model_protocol={rr['model_protocol_mode']} "
              f"called={rr['called_tools']} after={rr['model_verdict']}/{rr['model_local_manipulation']} "
              f"judgment={rr['judgment_after_review']} new_evidence={rr['new_evidence_added_after_review']}",
              f"- wording={rr['wording']}", '',
              '```text', (rr['feedback_text'] or '')[:2400], '```', '']
    (OUT / 'review_permission_audit.md').write_text('\n'.join(r) + '\n', encoding='utf-8')

    # candidate_adoption_audit.md
    c = ['# §14.138 候选采纳与降级审计', '',
         '独立只读审计字段（C/B trace）；A 由 §14.135 离线同规则重建。'
         '自然结构解释不作关键词真值判断，原文保留。', '',
         '## 三组候选汇总', '']
    ckeys = ['candidate_count', 'samples_with_any_candidate',
             'strong_candidate_count', 'samples_with_strong_candidate',
             'strong_candidates_adopted_as_tampered',
             'samples_with_strong_candidate_adopted_as_tampered',
             'strong_candidate_adoption_rate_candidate_level',
             'strong_candidate_adoption_rate_sample_level',
             'strong_candidates_not_adopted',
             'no_strong_candidate_but_final_tampered_samples',
             'tampered_downgraded_after_review',
             'tampered_downgraded_after_review_without_new_evidence',
             'tampered_downgraded_after_review_without_new_evidence_to_uncertain',
             'tampered_downgraded_after_review_without_new_evidence_to_not_tampered',
             'tampered_downgraded_after_final_validation',
             'review_rounds_total', 'review_rounds_allowing_retest',
             'review_rounds_rewrite_only', 'review_rounds_with_model_retest',
             'review_rounds_with_model_rewrite', 'candidate_strength_reviews',
             'unfinished_local_investigation_direct_close_samples']
    c += ['| 指标 | A §14.130 | B §14.136 | C §14.138 |', '|---|---:|---:|---:|']
    for k in ckeys:
        vals = [str(s['candidate_adoption'][arm].get(k)) for arm in ARMS]
        c.append(f'| {k} | {vals[0]} | {vals[1]} | {vals[2]} |')
    c += ['', '## C 强候选未采纳样本', '',
          ', '.join(s['candidate_adoption']['C_14_138'].get(
              'strong_not_adopted_samples') or []) or '（无）', '',
          '## C 强候选采纳样本', '',
          ', '.join(s['candidate_adoption']['C_14_138'].get(
              'strong_adopted_samples') or []) or '（无）', '',
          '## C 无强候选仍判 Tampered', '',
          ', '.join(s['candidate_adoption']['C_14_138'].get(
              'no_strong_candidate_but_final_tampered_samples') or []) or '（无）', '',
          '## C 未完成局部调查直接结案（审计标记）', '',
          ', '.join(s['candidate_adoption']['C_14_138'].get(
              'unfinished_local_investigation_direct_close_samples') or []) or '（无）', '',
          '## C 强候选明细', '']
    for x in ca['C_14_138']['candidates']:
        if not x.get('is_strong_candidate'):
            continue
        c.append(
            f"- {x['sample_id']} cid={x['candidate_id']} bbox={x['bbox_normalized_1000']} "
            f"truth={x['truth_local']} tf={x['trufor_region_response']}/"
            f"{x['trufor_region_reliability']} pim={x['pim_region_response']} "
            f"two={x['two_local_experts_same_region_support']} "
            f"outcome={x['outcome_class']} final={x['sample_final_overall']}/"
            f"{x['sample_final_local']}")
    c += ['', '## C 按样本降级/复核事件', '']
    for sid, a in ca['C_14_138']['aggregate'].items() if isinstance(ca['C_14_138'].get('aggregate'), dict) else []:
        pass
    c.append('详细 JSON 见 `candidate_adoption_audit.json`、CSV 见 `C_candidate_adoption_candidates.csv`。')
    (OUT / 'candidate_adoption_audit.md').write_text('\n'.join(c) + '\n', encoding='utf-8')

    # edited_miss_causes.md
    e = ['# §14.138 18 张编辑图漏检归因（离线掩码核对）', '',
         '分类：1 未调用局部专家；2 已调用但候选未命中真实编辑区（bbox/pixel IoU<0.1）；'
         '3 候选命中但响应/可靠性不足；4 候选命中且强但模型未采纳；'
         '5 原先 Tampered 经复核无新增证据降级；6 其他格式/预算/控制器；'
         'local_correct_tampered 为正确检出。主因优先级 5>1>4>3>2>6；'
         'multi_flags 记录多重原因；掩码只用于离线分析，不进入模型输入。', '']
    for arm in ARMS:
        msum = miss[arm]['summary']
        e += [f'## {arm}', '', '```json',
              json.dumps({k: msum[k] for k in (
                  'edited_total', 'local_correct', 'local_miss',
                  'primary_cause_counts_misses', 'multi_flag_counts_misses',
                  'local_tools_called_misses', 'no_local_tools_called_misses',
                  'candidate_hit_misses', 'strong_hit_misses',
                  'downgrade_without_new_evidence_misses')},
                  ensure_ascii=False, indent=2), '```', '']
    e += ['## C 逐样本（18 编辑图）', '',
          '| sample | verdict/local | order | local_tools | cands | hits | strong_hit | best bbox/pixel IoU | downgrade_no_new | primary | flags |',
          '|---|---|---|---|---:|---:|---|---|---|---|---|']
    for x in miss['C_14_138']['rows']:
        e.append(
            f"| {x['sample_id']} | {x['verdict']}/{x['local']} | "
            f"{'>'.join(x['executed_order'])} | {','.join(x['local_tools_called'])} | "
            f"{x['candidate_count']} | {x['hit_count']} | {x['any_strong_hit']} | "
            f"{x['best_bbox_iou_to_truth']}/{x['best_pixel_iou_to_truth']} | "
            f"{x['downgrade_without_new_evidence']} | {x['primary_cause']} | "
            f"{','.join(x['multi_flags'])} |")
    (OUT / 'edited_miss_causes.md').write_text('\n'.join(e) + '\n', encoding='utf-8')

    # unedited_fp_sources.md
    u = ['# §14.138 42 张未编辑图高响应/误报来源', '',
         '启发式标签仅用于离线分组；原始模型推理/报告节选保留，不据此判定解释对错。', '']
    for arm in ARMS:
        u += [f'## {arm}', '', '```json',
              json.dumps(un[arm]['summary'], ensure_ascii=False, indent=2),
              '```', '']
    u += ['## C 逐样本', '',
          '| sample | verdict/local | order | cands | strong | strong_not_adopted | pim_only | tags |',
          '|---|---|---|---:|---:|---:|---|---|']
    for x in un['C_14_138']['rows']:
        u.append(
            f"| {x['sample_id']} | {x['verdict']}/{x['local']} | "
            f"{'>'.join(x['executed_order'])} | {x['candidate_count']} | "
            f"{x['strong_candidate_count']} | {x['strong_not_adopted']} | "
            f"{x['pim_only_candidate']} | {','.join(x['heuristic_source_tags'])} |")
    (OUT / 'unedited_fp_sources.md').write_text(
        '\n'.join(u) + '\n', encoding='utf-8')

    # §14.138 new audit markdown reports
    try:
        nv = load('numeric_validation_audit.json')
        lines_n = ['# §14.138 数值引用校验审计', '',
                   '存储 evidence_check（C）与当前 ledger 对三组最终模型文本的离线复检。', '']
        lines_n += ['```json', json.dumps(nv, ensure_ascii=False, indent=2), '```']
        (OUT / 'numeric_validation_audit.md').write_text('\n'.join(lines_n) + '\n', encoding='utf-8')
    except Exception:
        pass
    try:
        lc = load('local_closing_recheck_audit.json')
        lines_l = ['# §14.138 local_closing 复核重检审计', '',
                   '会话级 local_closing_check_sent 已移除；同一证据状态由 evidence_key 去重，新专家证据后允许重新检查。', '',
                   '```json', json.dumps(lc, ensure_ascii=False, indent=2), '```']
        (OUT / 'local_closing_recheck_audit.md').write_text('\n'.join(lines_l) + '\n', encoding='utf-8')
    except Exception:
        pass
    try:
        deliv = load('candidate_strength_delivery.json')
        lines_d = ['# §14.138 候选强度字段投递审计', '',
                   '```json', json.dumps(deliv, ensure_ascii=False, indent=2), '```']
        (OUT / 'candidate_strength_delivery.md').write_text('\n'.join(lines_d) + '\n', encoding='utf-8')
    except Exception:
        pass
    try:
        pr = load('pim_region_check_audit.json')
        ps = pr.get('summary') or {}
        lines_p = ['# §14.138 PIM 请求区域响应投递审计', '',
                   '```json', json.dumps({k: v for k, v in ps.items()}, ensure_ascii=False, indent=2), '```',
                   '', '| sample | requested_region | prior candidates | independent | raw-map verified | post requests |',
                   '|---|---|---|---|---|---|']
        for r in pr.get('rows') or []:
            req = r.get('requested_region')
            lines_p.append(
                f"| {r.get('sample_id')} | {json.dumps(req, ensure_ascii=False) if req else 'None'} | "
                f"{len(r.get('prior_candidate_regions') or [])} | "
                f"{','.join(r.get('independent_candidates') or [])} | "
                f"{r.get('raw_map_verified')} | {r.get('post_pim_mentions_requested')} |")
        (OUT / 'pim_region_check_audit.md').write_text('\n'.join(lines_p) + '\n', encoding='utf-8')
    except Exception:
        pass
    try:
        pc = load('pim_contribution_audit.json')
        lines_c = ['# §14.138 PIM 调用前后判断变化与实际贡献', '',
                   '```json', json.dumps({k: v for k, v in pc.items() if k != 'rows'}, ensure_ascii=False, indent=2), '```',
                   '', '| sample | truth local | pre local | post local | final | change | requested high px | same-region merged | independent |',
                   '|---|---|---|---|---|---|---:|---|---|']
        for r in pc.get('rows') or []:
            req = r.get('pim_requested_region') or {}
            lines_c.append(
                f"| {r.get('sample_id')} | {r.get('truth_local')} | {r.get('pre_pim_local')} | "
                f"{r.get('post_pim_local')} | {r.get('final_verdict')}/{r.get('final_local')} | "
                f"{r.get('local_change_pre_to_post')} | {req.get('high_response_pixels') if isinstance(req, dict) else ''} | "
                f"{json.dumps(r.get('pim_same_region_merged'), ensure_ascii=False)} | "
                f"{','.join(r.get('pim_independent_candidates') or [])} |")
        (OUT / 'pim_contribution_audit.md').write_text('\n'.join(lines_c) + '\n', encoding='utf-8')
    except Exception:
        pass
    print('rendered')


if __name__ == '__main__':
    main()
