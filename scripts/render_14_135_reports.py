#!/usr/bin/env python3
"""Render mechanical markdown reports for §14.135 from analysis JSON."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'sft_data/deep_review_protocol_14135_20261214/analysis'


def load(name):
    return json.loads((OUT / name).read_text(encoding='utf-8'))


def fmt_num(v):
    if isinstance(v, float):
        return f'{v:.4f}'.rstrip('0').rstrip('.')
    return str(v)


def main():
    s = load('summary.json')
    rp = load('review_permission_audit.json')
    ca = load('candidate_adoption_audit.json')
    focus = load('focus_cases.json')
    changes = load('changes.json')
    per = load('per_image.json')
    new = s['metrics']['new_14_135']
    old = s['metrics']['baseline_14_130']
    rsum = s['review_permission_audit']
    csum = s['candidate_adoption_audit']
    cbase = s.get('baseline_14_130_candidate_adoption_audit') or {}
    # review_permission_audit.md
    lines = ['# §14.135 复核动作权限专项审计', '',
             '数据来自新运行 traces 的 `review_action_permission_audit`；'
             '旧版冲突扫描来自 §14.130 baseline conversations/model_calls。', '',
             '## 汇总', '',
             f"- 新版复核轮数：{rsum['review_rounds_total']}；允许补测："
             f"{rsum['review_rounds_allowing_retest']}；只能重写："
             f"{rsum['review_rounds_rewrite_only']}",
             f"- 模型实际补测：{rsum['review_rounds_with_model_retest']} 轮；"
             f"重写裁决：{rsum['review_rounds_with_model_rewrite']} 轮；"
             f"拒绝最终权限下工具调用：{rsum['review_rounds_with_refused_call']} 轮",
             f"- 复核问题文本仍出现允许调用措辞：{len(rsum['problem_call_allow_phrase_violations'])} "
             f"{rsum['problem_call_allow_phrase_violations']}",
             f"- 提示权限 vs 实际 protocol_mode 不一致：{len(rsum['protocol_permission_mismatches'])} "
             f"{rsum['protocol_permission_mismatches']}",
             f"- 统一结尾 vs 权限不一致：{len(rsum['footer_permission_mismatches'])} "
             f"{rsum['footer_permission_mismatches']}",
             f"- 旧版可检测的“提示允许调用但下一轮 final”冲突轮："
             f"{s['old_conflict_rounds']['count']}，样本："
             f"{s['old_conflict_rounds']['samples']}",
             f"- 新版同类冲突轮：{s['new_conflict_rounds']['count']}，样本："
             f"{s['new_conflict_rounds']['samples']}",
             f"- 复核类型计数（按轮内检查项）：{rsum['review_types_by_round']}",
             f"- 触发组合分布：{rsum['review_rounds_by_kind_combination']}", '',
             '## 允许补测的复核轮', '',
             '| sample_id | round | review_types | allowed_tools | model_action | protocol | called_tools | verdict/local after | judgment | new_evidence |',
             '|---|---:|---|---|---|---|---|---|---|---|']
    for row in rsum['retest_round_details']:
        lines.append(
            f"| {row['sample_id']} | {row['review_round_id']} | "
            f"{'+'.join(row['review_types'])} | {','.join(row['allowed_tools'])} | "
            f"{row['model_action']} | {row['model_protocol_mode']} | "
            f"{','.join(row['called_tools'] or [])} | "
            f"{row['model_verdict']}/{row['model_local_manipulation']} | "
            f"{row['judgment_after_review']} | "
            f"{row['new_evidence_added_after_review']} |")
    lines += ['', '## 候选强度复核轮', '',
              '| sample_id | round | model_action | protocol | called_tools | judgment | new_evidence |',
              '|---|---:|---|---|---|---|---|']
    for row in rsum['candidate_strength_review_rounds']:
        lines.append(
            f"| {row['sample_id']} | {row['review_round_id']} | {row['model_action']} | "
            f"{row['model_protocol_mode']} | {','.join(row['called_tools'] or [])} | "
            f"{row['judgment_after_review']} | {row['new_evidence_added_after_review']} |")
    lines += ['', '## 旧版冲突扫描明细', '']
    for sid, items in (rp.get('old_conflict_rounds') or {}).items():
        for item in items:
            lines += [f"### {sid}", '',
                      f"- 旧版复核消息 #{item['conversation_index']} → 下一轮 "
                      f"protocol_mode=`{item['next_protocol_mode']}`",
                      '```text', item['message_excerpt'][:1600], '```', '']
    (OUT / 'review_permission_audit.md').write_text(
        '\n'.join(lines) + '\n', encoding='utf-8')

    # candidate_adoption_audit.md
    cl = ['# §14.135 强候选采纳与降级审计', '',
          '独立只读 audit 字段；自然结构解释/反证是否成立不作关键词真值判断，'
          '原文保留供离线分析。', '', '## 新旧汇总', '',
          '| 指标 | §14.130 baseline（离线同规则） | §14.135 新运行 |',
          '|---|---:|---:|']
    keys = ['candidate_count', 'samples_with_any_candidate',
            'strong_candidate_count', 'samples_with_strong_candidate',
            'strong_candidates_adopted_as_tampered',
            'samples_with_strong_candidate_adopted_as_tampered',
            'strong_candidate_adoption_rate_candidate_level',
            'strong_candidate_adoption_rate_sample_level',
            'strong_candidates_not_adopted_final_uncertain_or_not_tampered',
            'samples_with_strong_candidate_not_adopted',
            'no_strong_candidate_but_final_tampered_samples',
            'final_tampered_without_cited_strong_candidate_samples']
    for k in keys:
        cl.append(f"| {k} | {cbase.get(k)} | {csum.get(k)} |")
    cl += ['', '## 强候选未采纳的 outcome 分类（新运行）', '']
    cl.append('```json')
    cl.append(json.dumps({
        'strong_not_adopted_by_outcome_class':
            csum.get('strong_not_adopted_by_outcome_class'),
        'strong_not_adopted_edited_vs_unedited':
            csum.get('strong_not_adopted_edited_vs_unedited'),
        'strong_adopted_edited_vs_unedited':
            csum.get('strong_adopted_edited_vs_unedited'),
    }, ensure_ascii=False, indent=2))
    cl += ['```', '', '## 旧版 baseline 强候选未采纳 outcome 分类', '']
    cl.append('```json')
    cl.append(json.dumps({
        'strong_not_adopted_by_outcome_class':
            cbase.get('strong_not_adopted_by_outcome_class'),
        'strong_not_adopted_edited_vs_unedited':
            cbase.get('strong_not_adopted_edited_vs_unedited'),
        'strong_adopted_edited_vs_unedited':
            cbase.get('strong_adopted_edited_vs_unedited'),
    }, ensure_ascii=False, indent=2))
    cl += ['```', '', '## 复核后降级（新运行）', '',
           f"- LAST CHECK 复核后 Tampered 降级事件：{len(csum.get('downgrade_events_after_review') or [])}",
           f"- 其中无新增证据降级：{csum.get('tampered_downgraded_after_review_without_new_evidence')}",
           f"- 最终标签一致性校验导致降级：{csum.get('tampered_downgraded_after_final_validation')}",
           f"- 所有轮次降级总数：{csum.get('tampered_downgraded_any_round')}", '',
           '| sample_id | review_round | review_types | from | to | new_evidence |',
           '|---|---:|---|---|---|---|']
    for ev in csum.get('downgrade_events_after_review') or []:
        cl.append(
            f"| {ev.get('sample_id')} | {ev.get('received_review_round_id')} | "
            f"{'+'.join(ev.get('received_review_types') or [])} | "
            f"{ev.get('from_verdict')}/{ev.get('from_local')} | "
            f"{ev.get('to_verdict')}/{ev.get('to_local')} | "
            f"{ev.get('new_evidence_added')} |")
    cl += ['', '## 无新增证据时复核后的判断', '',
           json.dumps(csum.get('review_rounds_no_new_evidence'),
                      ensure_ascii=False, indent=2), '',
           '## 候选强度复核结果', '',
           f"- 候选强度复核轮数：{csum.get('candidate_strength_review_round_count')}",
           f"- 模型动作：{csum.get('candidate_strength_review_model_actions')}",
           f"- 判断结果：{csum.get('candidate_strength_review_judgment_outcomes')}", '',
           '## 强候选未采纳样本', '',
           ', '.join(csum.get('strong_not_adopted_samples') or []) or '（无）', '',
           '## 强候选采纳样本', '',
           ', '.join(csum.get('strong_adopted_samples') or []) or '（无）', '',
           '## 无强候选仍判 Tampered 的样本', '',
           ', '.join(csum.get('no_strong_candidate_but_final_tampered_samples') or []) or '（无）', '',
           '## 最终 Tampered 但无引用强候选的样本', '',
           ', '.join(csum.get('final_tampered_without_cited_strong_candidate_samples') or []) or '（无）', '']
    (OUT / 'candidate_adoption_audit.md').write_text(
        '\n'.join(cl) + '\n', encoding='utf-8')

    # focus_cases.md
    fl = ['# §14.135 重点错例与关键样本对照', '',
          '每例保留模型原始报告/推理、复核原文、候选与专家证据；'
          '具体语义判断需结合原图与专家热图离线复核。', '']
    for sid, item in focus.items():
        n, o = item['new'], item['old']
        fl += [f"## {sid}", '',
               f"- 数据集/真值：{item['dataset']} / {item['label']} / "
               f"{item['truth_local']}",
               f"- 旧 §14.130：`{o['verdict']}/{o['local_manipulation']}`，"
               f"调用 `{o['executed_order']}`，{o['expert_calls']} 次，"
               f"{o['model_turns']} 轮，{o['elapsed_s']} s",
               f"- 新 §14.135：`{n['verdict']}/{n['local_manipulation']}`，"
               f"调用 `{n['executed_order']}`，{n['expert_calls']} 次，"
               f"{n['model_turns']} 轮，{n['elapsed_s']} s；"
               f"PROBE={n.get('probe_score')}，TruFor={n.get('trufor_score')}，"
               f"PIM={n.get('pim_called')}",
               f"- 新候选审计：{json.dumps(n.get('candidate_adoption_audit_summary'), ensure_ascii=False)}",
               '']
        if n.get('candidates'):
            fl += ['### 新运行候选', '',
                   '| cid | bbox | strong | trufor_resp/rel | pim_resp | same_region | outcome | adopted |',
                   '|---|---|---|---|---|---|---|---|']
            for c in n['candidates']:
                fl.append(
                    f"| {c.get('candidate_id')} | {c.get('bbox_normalized_1000')} | "
                    f"{c.get('is_strong_candidate')} | "
                    f"{c.get('trufor_region_response')}/{c.get('trufor_region_reliability')} | "
                    f"{c.get('pim_region_response')} | "
                    f"{c.get('two_local_experts_same_region_support')} | "
                    f"{c.get('outcome_class')} | {c.get('adopted_as_tampered')} |")
            fl.append('')
        fl += ['### 新运行复核轮', '']
        if not n.get('review_rounds'):
            fl.append('- 无 LAST CHECK 复核轮。')
        for rr in n.get('review_rounds') or []:
            fl += [
                f"- round {rr['review_round_id']}：types={rr['review_types']}，"
                f"permission={rr['permission']}，model_action=`{rr['model_action']}`，"
                f"protocol=`{rr['model_protocol_mode']}`，called={rr['called_tools']}，"
                f"judgment_after={rr['judgment_after_review']}，"
                f"new_evidence={rr['new_evidence_added_after_review']}",
                '```text', (rr.get('feedback_text') or '')[:1800], '```',
                f"- 模型响应（turn {rr.get('model_response_turn')}）：",
                '```text', (rr.get('model_output') or '')[:1200], '```']
        fl += ['### 新模型最终输出（节选）', '',
               '```text', (n.get('raw_final') or '')[:2600], '```',
               f"- 旧报告：{(o.get('final_report') or '')[:1000]}",
               f"- 新报告：{(n.get('final_report') or '')[:1000]}", '']
        for ev in n.get('downgrade_events_after_review') or []:
            fl += ['### 复核后降级事件', '',
                   '```json', json.dumps(ev, ensure_ascii=False, indent=2)[:2200],
                   '```', '']
    (OUT / 'focus_cases.md').write_text('\n'.join(fl) + '\n', encoding='utf-8')

    # changes.md
    ch = ['# §14.135 相对 §14.130 变化样本', '',
          f"- 变化计数：{changes['counts']}", '',
          '| sample_id | dataset | 真值 | 旧 verdict/local | 新 verdict/local | 旧调用 | 新调用 | 旧/新 IoU |',
          '|---|---|---|---|---|---|---|---|']
    for r in changes['rows']:
        ch.append(
            f"| {r['sample_id']} | {r['dataset']} | {r['truth']}/{r['truth_local']} | "
            f"{r['old'].get('verdict')}/{r['old'].get('local')} | "
            f"{r['new'].get('verdict')}/{r['new'].get('local')} | "
            f"{'>'.join(r['old'].get('order') or [])} | "
            f"{'>'.join(r['new'].get('order') or [])} | "
            f"{r['old'].get('iou_bbox')}/{r['new'].get('iou_bbox')} |")
    (OUT / 'changes.md').write_text('\n'.join(ch) + '\n', encoding='utf-8')
    print('rendered')


if __name__ == '__main__':
    main()
