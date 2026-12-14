#!/usr/bin/env python3
"""Render main report.md tables/body for §14.135."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
OUT = ROOT / 'sft_data/deep_review_protocol_14135_20261214/analysis'


def load(name):
    return json.loads((OUT / name).read_text(encoding='utf-8'))


def main():
    s = load('summary.json')
    c4 = load('conflict4_comparison.json')
    new = s['metrics']['new_14_135']
    old = s['metrics']['baseline_14_130']
    rsum = s['review_permission_audit']
    csum = s['candidate_adoption_audit']
    cbase = s.get('baseline_14_130_candidate_adoption_audit') or {}
    lines = [
        '# §14.135 深判复核动作权限修复与强候选采纳审计报告', '',
        '- 日期：2026-12-14',
        '- 分支：`codex/deep-review-protocol`（从 `origin/main` `0fe9de2d` 创建）',
        '- 对照：§14.130 正式深判 Base（`sft_data/deep_base_14130_20261214/F60/batch{1,2}`）',
        '- 配置：Qwen3-VL-8B-Instruct Base、BF16、greedy、non-thinking、'
        '`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、'
        'candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、原 60 JPEG-q95、'
        'baseline60 专家缓存。', '',
        '## 1. 总体对照（60 图）', '',
        '| 指标 | §14.130 baseline | §14.135 新运行 |',
        '|---|---:|---:|',
        f"| 总体判对 | {old['correct']}/60 | **{new['correct']}/60** |",
        f"| 总体弃权 | {old['abstain']} | **{new['abstain']}** |",
        f"| 真图误报 | {old['real_fp']}/24 | **{new['real_fp']}/24** |",
        f"| Fake 检出 | {old['fake_detected']}/36 | **{new['fake_detected']}/36** |",
        f"| 局部检出 | {old['local_tampered']}/18 | **{new['local_tampered']}/18** |",
        f"| 局部误报 | {old['local_fp']}/42 | **{new['local_fp']}/42** |",
        f"| 编辑局部弃权 | {old['local_abstain_edited']}/18 | **{new['local_abstain_edited']}/18** |",
        f"| 未编辑局部对 | {old['unedited_local_correct']}/42 | **{new['unedited_local_correct']}/42** |",
        f"| 同时判对 | {old['both_correct']}/60 | **{new['both_correct']}/60** |",
        f"| bbox IoU | {old['iou_bbox']} | **{new['iou_bbox']}** |",
        f"| pixel IoU | {old['iou_pixel']} | **{new['iou_pixel']}** |",
        f"| 专家调用 | {old['calls']} | **{new['calls']}** |",
        f"| 平均调用 | {old['mean_calls']} | **{new['mean_calls']}** |",
        f"| PIM 调用 | {old['pim_calls']} | **{new['pim_calls']}** |",
        f"| 轮次 | {old['turns']} | **{new['turns']}** |",
        f"| 生成 tokens | {old['generated_tokens']} | **{new['generated_tokens']}** |",
        f"| 截断 | {old['truncated_calls']} | **{new['truncated_calls']}** |",
        f"| 格式重试 | {old['format_retries']} | **{new['format_retries']}** |",
        f"| format exhausted | {old.get('format_exhausted',0)} | **{new.get('format_exhausted',0)}** |",
        f"| 总耗时 s | {old['elapsed_s']} | **{new['elapsed_s']}** |",
        f"| 平均耗时 s | {old['mean_elapsed_s']} | **{new['mean_elapsed_s']}** |",
        f"| runtime failures | {s['runtime_failures']} | **{s['runtime_failures']}** |", '',
        '## 2. 五数据集分项（新运行 vs 旧）', '',
        '| 数据集 | 总体对 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | both | bbox IoU | pixel IoU | 调用 | 耗时s |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for ds in sorted(s['per_dataset']['new_14_135']):
        n = s['per_dataset']['new_14_135'][ds]
        o = s['per_dataset']['baseline_14_130'][ds]
        lines.append(
            f"| {ds} | {n['correct']}/{n['n']} (旧 {o['correct']}) | {n['abstain']} (旧 {o['abstain']}) | "
            f"{n['real_fp']}/{n['real_n']} (旧 {o['real_fp']}) | "
            f"{n['fake_detected']}/{n['fake_n']} (旧 {o['fake_detected']}) | "
            f"{n['local_tampered']}/{n['edited_n']} (旧 {o['local_tampered']}) | "
            f"{n['local_fp']}/{n['n']-n['edited_n']} (旧 {o['local_fp']}) | "
            f"{n['both_correct']}/{n['n']} (旧 {o['both_correct']}) | "
            f"{n['iou_bbox']} (旧 {o['iou_bbox']}) | "
            f"{n['iou_pixel']} (旧 {o['iou_pixel']}) | "
            f"{n['calls']} (旧 {o['calls']}) | {n['elapsed_s']} (旧 {o['elapsed_s']}) |")
    lines += ['', '## 3. 四类别分项', '',
              '| 类别 | 新判对 | 新弃权 | 新 local T | 新 local FP | 新调用 | 旧判对 | 旧弃权 | 旧 local T | 旧 local FP |',
              '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for cat in ('real_photo', 'pure_ai', 'real_base_edit', 'ai_base_edit'):
        n = s['per_category']['new_14_135'][cat]
        o = s['per_category']['baseline_14_130'][cat]
        lines.append(
            f"| {cat} | {n['correct']}/{n['n']} | {n['abstain']} | {n['local_tampered']} | "
            f"{n['local_fp']} | {n['calls']} | {o['correct']}/{o['n']} | {o['abstain']} | "
            f"{o['local_tampered']} | {o['local_fp']} |")
    lines += ['', '## 4. 复核动作权限修复专项', '',
              f"- 复核轮总数：{rsum['review_rounds_total']}；允许补测："
              f"{rsum['review_rounds_allowing_retest']}；只能重写：{rsum['review_rounds_rewrite_only']}",
              f"- 模型实际补测：{rsum['review_rounds_with_model_retest']} 轮；"
              f"重写裁决：{rsum['review_rounds_with_model_rewrite']} 轮；"
              f"最终权限下调用被拒：{rsum['review_rounds_with_refused_call']} 轮",
              f"- 提示问题文本中残留允许调用措辞：{len(rsum['problem_call_allow_phrase_violations'])}；"
              f"protocol/权限不一致：{len(rsum['protocol_permission_mismatches'])}；"
              f"footer/权限不一致：{len(rsum['footer_permission_mismatches'])}",
              f"- 旧版可检测冲突轮：{s['old_conflict_rounds']['count']} 轮，"
              f"样本：{s['old_conflict_rounds']['samples']}",
              f"- 新版同类冲突轮：{s['new_conflict_rounds']['count']}，"
              f"样本：{s['new_conflict_rounds']['samples']}",
              f"- 技术审计：{s.get('technical_audit')}",
              f"- 复核类型计数：{rsum['review_types_by_round']}",
              f"- 触发组合：{rsum['review_rounds_by_kind_combination']}", '',
              '详细逐轮表见 `review_permission_audit.md`。', '',
              '## 5. 强候选采纳审计专项（新运行 vs baseline 离线同规则）', '',
              '| 指标 | §14.130 baseline | §14.135 新运行 |',
              '|---|---:|---:|']
    for k in ('candidate_count', 'samples_with_any_candidate',
              'strong_candidate_count', 'samples_with_strong_candidate',
              'strong_candidates_adopted_as_tampered',
              'samples_with_strong_candidate_adopted_as_tampered',
              'strong_candidate_adoption_rate_candidate_level',
              'strong_candidate_adoption_rate_sample_level',
              'strong_candidates_not_adopted_final_uncertain_or_not_tampered',
              'samples_with_strong_candidate_not_adopted',
              'no_strong_candidate_but_final_tampered_samples',
              'final_tampered_without_cited_strong_candidate_samples'):
        lines.append(f"| {k} | {cbase.get(k)} | {csum.get(k)} |")
    lines += [
        f"- 新运行强候选未采纳 outcome 分类："
        f"{csum.get('strong_not_adopted_by_outcome_class')}",
        f"- 新运行强候选未采纳（编辑/未编辑）："
        f"{csum.get('strong_not_adopted_edited_vs_unedited')}",
        f"- 新运行强候选采纳（编辑/未编辑）："
        f"{csum.get('strong_adopted_edited_vs_unedited')}",
        f"- 新运行 LAST CHECK 复核后降级：{len(csum.get('downgrade_events_after_review') or [])}"
        f"（其中无新增证据 {csum.get('tampered_downgraded_after_review_without_new_evidence')}）",
        f"- 新运行最终标签一致性校验导致降级：{csum.get('tampered_downgraded_after_final_validation')}",
        f"- 新运行候选强度复核：{csum.get('candidate_strength_review_round_count')} 轮，"
        f"动作 {csum.get('candidate_strength_review_model_actions')}，"
        f"结果 {csum.get('candidate_strength_review_judgment_outcomes')}",
        f"- 无新增证据时复核后判断：{csum.get('review_rounds_no_new_evidence')}",
        '',
        '详细候选与事件见 `candidate_adoption_audit.md` / `.json`。', '',
        '## 6. 相对 §14.130 变化', '',
        f"- 变化计数：{s['changes_vs_14_130']}", '',
        '逐图见 `per_image.csv`、`changes.json`、`changes.md`。', '',
        '## 7. 四张已知冲突样本专项验证', '',
        '完整原文见 `conflict4_comparison.md`。', '',
        '| sample_id | 旧 verdict/local | 旧调用 | 新 verdict/local | 新调用 | 新复核轮/权限/模型动作 |',
        '|---|---|---|---|---|---|']
    for item in c4['samples']:
        o, n = item['old'], item['new']
        rr = ((n.get('review_action_permission_audit') or {}).get('rounds') or [])
        desc = '; '.join(
            f"{'+'.join(r.get('review_types') or [])}/{r.get('permission',{}).get('protocol_mode')}/"
            f"{r.get('model_action')}" for r in rr) or '无复核'
        lines.append(
            f"| {item['sample_id']} | {o['verdict']}/{o['local_manipulation']} | "
            f"{'>'.join(o['executed_order'] or [])} | {n['verdict']}/{n['local_manipulation']} | "
            f"{'>'.join(n['executed_order'] or [])} | {desc} |")
    lines += ['', '## 8. 重点错例与局部检出归因', '',
              '案例原文、模型复核输入/输出与候选明细见 `focus_cases.md` / `.json`；'
              '编辑样本诊断见 `edited_sample_diagnostics.json`。', '',
              f"- 编辑样本诊断汇总：{s.get('edited_sample_diagnostics_summary')}", '',
              '## 9. 产物', '',
              '- `sft_data/deep_review_protocol_14135_20261214/`: run_config、samples、'
              'conflict4、batch1/2、analysis/*、README.md。',
              '- 代码：`state_machine/controller.py`、`utils/coverage.py`、'
              '`tests/test_deep_review_protocol_14135.py`、'
              '`scripts/run_deep_review_protocol_14135.py`、'
              '`scripts/analyze_14_135.py`、`scripts/analyze_conflict4_14135.py`、'
              '`scripts/render_14_135_reports.py`。', '']
    (OUT / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('report rendered')


if __name__ == '__main__':
    main()
