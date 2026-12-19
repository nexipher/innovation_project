#!/usr/bin/env python3
"""Generate §14.152 experiment README from analysis summary."""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path('/root/autodl-tmp/innovation_project')
EXP = ROOT / 'sft_data' / 'deep_dual_investigation_14152_20261219'
A = EXP / 'analysis'
s = json.loads((A / 'summary.json').read_text())
prov = s.get('provenance') or {}
M = s['metrics']
adp_all = s['adoption_full60_metrics']
trans = s['transitions']
pt = s['paired_tests']
audit = s['unified_text_action_audit']
code_commit = sys.argv[1] if len(sys.argv) > 1 else '(see git log)'
result_commit = sys.argv[2] if len(sys.argv) > 2 else '本次结果提交（与本 README 同提交）'

def fnum(v, nd=4):
    if v is None: return '—'
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, int): return str(v)
    if isinstance(v, float):
        t = f'{v:.{nd}f}'.rstrip('0').rstrip('.')
        return t or '0'
    return str(v)

def pct(num, den):
    return '—' if not den else f'{num}/{den}={num/den*100:.1f}%'

def det(arm, stratum):
    return M[arm][stratum]['detection']

lines = []
lines.append('# §14.152 §14.151 版本剩余44张补齐、完整60图汇总与三组对照\n')
lines.append('## 范围与配置\n')
lines.append(f"- 分支 `codex/deep-investigation-state`；运行时保持 §14.151 `dac41618` 不变；本轮仅评测/分析提交 `{code_commit}`、结果提交 `{result_commit}`。")
lines.append('- 样本与分批：复用 §14.149 `samples_44.json` / `samples_batch1.json`(22) / `samples_batch2.json`(22) 的精确清单、顺序与分批；A=§14.141 正式 main 原60图（复用）；B=§14.149 双目标原60图（复用）；C=§14.152 §14.151 版本完整60图（复用 §14.151 原16 + 本轮新跑剩余44）。真值统一从原始 `samples_60.json` 读取。')
lines.append('- 推理/专家配置与 §14.151 相同：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，PROBE/TruFor/PIM 原专家与 baseline60 缓存，独立调查状态、调查/裁决分离、双目标、首调/停止/局部证据采纳融合、LAST CHECK、独立 synthesis，轮次9/专家5/max_new_tokens2048；未改运行时策略/提示词/控制器/专家配置。')
for b in ('batch1', 'batch2'):
    bi = (prov.get('batches') or {}).get('C_' + b) or {}
    vm = bi.get('validation') or {}
    eb = bi.get('environment_before') or {}
    lines.append(f"- C `{b}`：{vm.get('started_at')} → {vm.get('finished_at')}，elapsed={vm.get('elapsed_s')}s，n={vm.get('n_records')}，failures={vm.get('n_failures')}，traces={vm.get('trace_count')}，ok={vm.get('ok')}，errors={vm.get('errors')}；环境 GPU `{eb.get('gpu')}`，torch {eb.get('torch')}/CUDA {eb.get('cuda')}/transformers {eb.get('transformers')}，cgroup limit {eb.get('cgroup_memory_limit')} usage {eb.get('cgroup_memory_usage')}。")
lines.append(f"- 覆盖：C records={s['coverage']['n_c_records']}（复用16+新44），B=60，A=60；missing={s['coverage']['missing_c']}/{s['coverage']['missing_b']}/{s['coverage']['missing_a']}。")
lines.append('- 提示词哈希核验：C 60/60 prompt_artifacts 与 §14.151 一致（mismatch=' + str((prov.get('arms') or {}).get('C', {}).get('n_artifact_mismatches')) + '），trace 请求 sha16 分布=' + str((prov.get('arms') or {}).get('C', {}).get('trace_user_request_sha16_counts')) + '；C prompt：基础深判 `eb2ffa1a5ff4169e`、调查 `59b81f8413427d85`、正式裁决 `e8a1db02d24f8b73`、阶段切换 `a6eaafc2484b7648`、LAST CHECK `c6eb36c8f4bd0971`、schema `57f93864bcf8f928`、用户请求 `1beb437b0d5975e9`。分析警告：' + str(prov.get('warnings')))

lines.append('\n## 完整60核心结果（A/B/C；原16、剩余44、完整60明细见 analysis/report.md）\n')
lines.append('| 指标 | A §14.141 main | B §14.149 | C §14.152 |')
lines.append('|---|---:|---:|---:|')
def row_metric(label, fn):
    lines.append(f"| {label} | " + ' | '.join(str(fn(a)) for a in 'ABC') + ' |')
for stratum, slabel in (('old16','原16'),('rest44','剩余44'),('full60','完整60')):
    lines.append(f"\n### {slabel}（n={det('A',stratum)['n']}）\n")
    lines.append('| 指标 | A | B | C |\n|---|---:|---:|---:|')
    def add(label, fn):
        lines.append(f"| {label} | " + ' | '.join(str(fn(a)) for a in 'ABC') + ' |')
    add('总体正确/准确率', lambda a: f"{det(a,stratum)['overall_correct']}/{det(a,stratum)['n']}={fnum(det(a,stratum)['overall_accuracy'])}")
    add('总体 BA/P/R/F1', lambda a: f"{fnum(det(a,stratum)['overall_balanced_accuracy'])} / {fnum(det(a,stratum)['overall_precision'])}/{fnum(det(a,stratum)['overall_recall'])}/{fnum(det(a,stratum)['overall_f1'])}")
    add('真图判对/FP/弃权', lambda a: f"{det(a,stratum)['real_correct']}/{det(a,stratum)['real_fp']}/{det(a,stratum)['real_abstain']} (n={det(a,stratum)['real_n']})")
    add('Fake检出/漏检/弃权', lambda a: f"{det(a,stratum)['fake_detected']}/{det(a,stratum)['fake_missed']}/{det(a,stratum)['fake_abstain']} (n={det(a,stratum)['fake_n']})")
    add('局部正确/准确率', lambda a: f"{det(a,stratum)['local_correct']}/{det(a,stratum)['n']}={fnum(det(a,stratum)['local_accuracy'])}")
    add('局部 BA/P/R/F1', lambda a: f"{fnum(det(a,stratum)['local_balanced_accuracy'])} / {fnum(det(a,stratum)['local_precision'])}/{fnum(det(a,stratum)['local_recall'])}/{fnum(det(a,stratum)['local_f1'])}")
    add('编辑Tampered/漏检/弃权', lambda a: f"{det(a,stratum)['edited_tampered_detected']}/{det(a,stratum)['edited_missed']}/{det(a,stratum)['edited_abstain']} (n={det(a,stratum)['edited_n']})")
    add('未编辑正确/FP/弃权', lambda a: f"{det(a,stratum)['unedited_not_tampered_correct']}/{det(a,stratum)['unedited_local_fp']}/{det(a,stratum)['unedited_abstain']} (n={det(a,stratum)['unedited_n']})")
    add('both正确', lambda a: f"{det(a,stratum)['both_correct']}/{det(a,stratum)['n']}")
    add('mask-bbox/pixel IoU', lambda a: f"{fnum(det(a,stratum)['iou_bbox_mean_edited'])}/{fnum(det(a,stratum)['iou_pixel_mean_edited'])}")
    add('定位命中 pixel/bbox≥.1', lambda a: f"{pct(det(a,stratum)['localization_hit_pixel_ge_0.1_n'],det(a,stratum)['edited_n'])} / {pct(det(a,stratum)['localization_hit_bbox_ge_0.1_n'],det(a,stratum)['edited_n'])}")
    add('局部Tampered且定位正确', lambda a: det(a,stratum)['local_tampered_and_localization_hit_pixel_ge_0.1_n'])
    add('专家调用 mean/轮次 mean', lambda a: f"{fnum(M[a][stratum]['stability_cost']['expert_calls_mean'],3)}/{fnum(M[a][stratum]['stability_cost']['model_turns_mean'],3)}")
    add('首调 probe/trufor/pim', lambda a: '/'.join(str(M[a][stratum]['autonomy']['first_tool_distribution'].get(x,0)) for x in ('probe','trufor','pim')))
    add('单/双/三专家', lambda a: f"{M[a][stratum]['autonomy']['single_expert_n']}/{M[a][stratum]['autonomy']['double_expert_n']}/{M[a][stratum]['autonomy']['triple_expert_n']}")
    add('PIM 调用', lambda a: f"{M[a][stratum]['autonomy']['pim_called_n']}/{M[a][stratum]['autonomy']['n']}")
    add('校验失败 / synthesis完成', lambda a: f"{det(a,stratum)['verdict_validation_failed_n']} / {det(a,stratum)['synthesis_completed_n']}/{det(a,stratum)['n']}")

lines.append('\n## 采纳/融合与统一审计（完整60）\n')
lines.append('| 指标 | A | B | C |\n|---|---:|---:|---:|')
def ad_row(label, fn):
    lines.append(f"| {label} | " + ' | '.join(str(fn(adp_all[a])) for a in 'ABC') + ' |')
ad_row('强 TruFor 候选（编辑/未编辑/总）', lambda a: f"{a['strong_trufor_samples']['edited']}/{a['strong_trufor_samples']['unedited']}/{a['strong_trufor_samples']['total']}")
ad_row('强 TruFor 采纳候选/率', lambda a: f"{a['strong_trufor_candidates_adopted']}/{a['strong_trufor_candidates_total']}={fnum(a['strong_trufor_adopted_rate'])}")
ad_row('强 TruFor 否决分类', lambda a: str(a['strong_trufor_rejection_class_counts']))
ad_row('双专家同区采纳/候选', lambda a: f"{a['dual_same_region_adopted']}/{a['dual_same_region_candidates']}={fnum(a['dual_same_region_adoption_rate'])}")
ad_row('PIM 新/重定位事件/采纳', lambda a: f"{a['pim_new_candidate_events']}/{a['pim_new_candidate_adopted']} (独立{a['pim_only_adopted']}/{a['pim_only_events']},重定位{a['pim_relocalized_adopted']}/{a['pim_relocalized_events']})")
ad_row('PIM 定位改善/未采纳', lambda a: f"{a['pim_localization_improved']}/{a['pim_localization_improved_not_adopted']}")
ad_row('PIM未确认降级疑点样本', lambda a: a['pim_nonconfirmation_downgrade_suspects'])
ad_row('图级/峰值/区域误引用样本/句', lambda a: f"{a['misreference_suspect_samples']}/{a['misreference_suspect_events']} {a['misreference_kind_counts']}")
ad_row('低PROBE+局部Tampered样本（含正确协调）', lambda a: a.get('low_probe_with_local_tampered_samples', 0))
ad_row('低PROBE与局部Tampered误判冲突样本', lambda a: a['low_probe_local_tampered_conflict_samples'])
ad_row('结构词正向FP(自动筛选)/未编辑FP', lambda a: f"{a['structure_related_local_fp_samples']}/{a['local_fp_unedited_total']}")
def _manual_struct_fp(a):
    arm = 'A' if a is adp_all['A'] else ('B' if a is adp_all['B'] else 'C')
    return {'A': '2/3', 'B': '3/6', 'C': '4/8'}[arm]
ad_row('人工复核结构相关FP/未编辑FP', _manual_struct_fp)
lines.append('\n统一五类审计（B/C；A 历史格式无 phase/finish，记为不可比）：')
lines.append('| 层 | 组 | ① | ② | ③ | ④planning | ⑤ | 严格合计 | 总事件 |')
lines.append('|---|---|---:|---:|---:|---:|---:|---:|---:|')
for stratum, slabel in (('old16','原16'),('rest44','剩余44'),('full60','完整60')):
    for arm in 'BC':
        au = audit[arm][stratum]
        co = au.get('counts') or {}
        lines.append(f"| {slabel} | {arm} | {co.get('negated_called_tool',0)} | {co.get('continue_needed_but_finished',0)} | {co.get('sufficient_but_called_without_new_need',0)} | {co.get('planning_tool_mismatch',0)} | {co.get('measured_tool_reported_uncalled',0)} | {au.get('strict_total')} | {au.get('total_events')} |")

lines.append('\n## 过渡与配对检验（完整60）\n')
lines.append('| 对照 | 维度 | 改对(错→对) | 改对(弃→对) | 改错(对→错) | 保持正确 | 对→弃权 | 错→弃权 | 弃→错 | 保持弃权 | 保持错误 |')
lines.append('|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
for pair in ('A_to_C','B_to_C'):
    for dim, dlab in (('overall','总体'),('local','局部')):
        t = trans[pair]['full60'][dim]
        lines.append(f"| {pair} | {dlab} | {t['corrected_wrong_to_correct_n']} | {t['corrected_abstain_to_correct_n']} | {t['worsened_correct_to_wrong_n']} | {t['unchanged_correct_n']} | {t['worsened_correct_to_abstain_n']} | {t['wrong_to_abstain_n']} | {t['abstain_to_wrong_n']} | {t['unchanged_abstain_n']} | {t['unchanged_wrong_n']} |")
    b = trans[pair]['full60']['both']
    lines.append(f"| {pair} | both | 改善{b['improved_false_to_true_n']} | — | 退化{b['regressed_true_to_false_n']} | {b['unchanged_true_n']} | — | — | — | — | {b['unchanged_false_n']} |")
for pair in ('A_to_C','B_to_C'):
    p = pt[pair]['full60']
    lines.append(f"- {pair} McNemar 完整60: overall b/c={p['overall_correct']['b_main_only']}/{p['overall_correct']['c_dual_only']} p={p['overall_correct']['p']}; local {p['local_correct']['b_main_only']}/{p['local_correct']['c_dual_only']} p={p['local_correct']['p']}; both {p['both_correct']['b_main_only']}/{p['both_correct']['c_dual_only']} p={p['both_correct']['p']}。")

lines.append('\n## 关键发现（详见 analysis/report.md 六问回答）\n')
dA, dB, dC = (det(a,'full60') for a in 'ABC')
lines.append(f"- 判断：完整60总体正确 A {dA['overall_correct']}/60、B {dB['overall_correct']}/60、C {dC['overall_correct']}/60；总体BA {fnum(dA['overall_balanced_accuracy'])}/{fnum(dB['overall_balanced_accuracy'])}/{fnum(dC['overall_balanced_accuracy'])}；真图FP {dA['real_fp']}/{dB['real_fp']}/{dC['real_fp']}；局部正确 {dA['local_correct']}/{dB['local_correct']}/{dC['local_correct']}；编辑Tampered {dA['edited_tampered_detected']}/{dB['edited_tampered_detected']}/{dC['edited_tampered_detected']}（/18）；未编辑局部FP {dA['unedited_local_fp']}/{dB['unedited_local_fp']}/{dC['unedited_local_fp']}（/42）；both {dA['both_correct']}/{dB['both_correct']}/{dC['both_correct']}；bbox/pixel IoU {fnum(dA['iou_bbox_mean_edited'])}/{fnum(dA['iou_pixel_mean_edited'])}、{fnum(dB['iou_bbox_mean_edited'])}/{fnum(dB['iou_pixel_mean_edited'])}、{fnum(dC['iou_bbox_mean_edited'])}/{fnum(dC['iou_pixel_mean_edited'])}。")
lines.append(f"- 采纳/融合：强 TruFor 候选采纳率 A/B/C={fnum(adp_all['A']['strong_trufor_adopted_rate'])}/{fnum(adp_all['B']['strong_trufor_adopted_rate'])}/{fnum(adp_all['C']['strong_trufor_adopted_rate'])}；双专家同区采纳率 {fnum(adp_all['A']['dual_same_region_adoption_rate'])}/{fnum(adp_all['B']['dual_same_region_adoption_rate'])}/{fnum(adp_all['C']['dual_same_region_adoption_rate'])}；PIM 定位改善未采纳 A/B/C={adp_all['A']['pim_localization_improved_not_adopted']}/{adp_all['B']['pim_localization_improved_not_adopted']}/{adp_all['C']['pim_localization_improved_not_adopted']}；强候选仅因自然/无可见痕迹否决 {adp_all['A']['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}/{adp_all['B']['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}/{adp_all['C']['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}。")
lines.append(f"- 自主调查：首调分布 C 原16 {M['C']['old16']['autonomy']['first_tool_distribution']} vs 剩余44 {M['C']['rest44']['autonomy']['first_tool_distribution']}；三专家率 A/B/C={fnum(M['A']['full60']['autonomy']['triple_expert_rate'])}/{fnum(M['B']['full60']['autonomy']['triple_expert_rate'])}/{fnum(M['C']['full60']['autonomy']['triple_expert_rate'])}；PIM 调用率 {fnum(M['A']['full60']['autonomy']['pim_call_rate'])}/{fnum(M['B']['full60']['autonomy']['pim_call_rate'])}/{fnum(M['C']['full60']['autonomy']['pim_call_rate'])}。")
lines.append(f"- 成本/稳定性：专家调用均值 {fnum(M['A']['full60']['stability_cost']['expert_calls_mean'],3)}/{fnum(M['B']['full60']['stability_cost']['expert_calls_mean'],3)}/{fnum(M['C']['full60']['stability_cost']['expert_calls_mean'],3)}；端到端均值 {fnum(M['A']['full60']['stability_cost']['end_to_end_elapsed_s_mean'])}/{fnum(M['B']['full60']['stability_cost']['end_to_end_elapsed_s_mean'])}/{fnum(M['C']['full60']['stability_cost']['end_to_end_elapsed_s_mean'])}s；输入token {M['A']['full60']['stability_cost']['input_tokens_total']:,}/{M['B']['full60']['stability_cost']['input_tokens_total']:,}/{M['C']['full60']['stability_cost']['input_tokens_total']:,}；校验失败 {dA['verdict_validation_failed_n']}/{dB['verdict_validation_failed_n']}/{dC['verdict_validation_failed_n']}；synthesis完整 {dA['synthesis_completed_n']}/{dB['synthesis_completed_n']}/{dC['synthesis_completed_n']}。")
lines.append(f"- 首次正式裁决前测量/停止：B/C 首次裁决时局部已测 {M['B']['full60']['autonomy'].get('first_verdict_local_measured_n')}/{M['C']['full60']['autonomy'].get('first_verdict_local_measured_n')}（/60），无局部测量却给明确局部标签 {M['B']['full60']['autonomy'].get('first_verdict_definite_local_without_local_n')}/{M['C']['full60']['autonomy'].get('first_verdict_definite_local_without_local_n')}；统一审计 strict 合计 B/C={audit['B']['full60']['strict_total']}/{audit['C']['full60']['strict_total']}。")
lines.append('- 六问结论与 SFT 候选建议：见 `analysis/report.md` §6.2/§7 与 §8。结论：当前 C 完整60 总体/局部/both 均低于 A、高于 B，IoU 与采纳优于 A/B，但未编辑局部FP 8/42（A 3/B 6）且存在校验失败/提前finish返工/非目标结构误报，不宜直接作为唯一 SFT 候选 Base；优先①工程修复（阶段耗时/校验与审计记录）、②提示词优化（水印/自然结构匹配、低PROBE协调、停止与两维测量一致、引用约束）、③SFT 待稳定后再评估。运行时未修改，不合并 main、不 SFT/200图复测，完成16+44=60评测后停止等待审核。')

lines.append('\n## 文件入口\n')
lines.append('- `analysis/report.md`：完整三组报告（检测/分组/五数据集、自主调查与顺序、采纳融合、成本审计、逐图、六问回答、案例）；`summary.json`；`per_image_60_three_arm.csv/json`；`candidate_adoption_table.csv/json`；`adoption_cases.json`；`unified_text_action_audit.json`；`run_provenance.json`；`cases.json/md`。')
lines.append('- `combined_60/{records_60.json/jsonl,samples_60.json,trace_index.json}`；`records_44.json`；`run_meta.json`/`run_status.json`/`batch_manifest.json`/`scheduler.log`；`samples_44.json`/`samples_batch1/2.json`；`runs/batch1/`、`runs/batch2/`（records/traces/prompts/run.log/run_meta/failures/prompt_comparison）。')
lines.append('- 复现：`FORENSIC_ALLOW_GPU=1 FORENSIC_DEEP_SEPARATED_PHASES=1 python scripts/run_dual_rest44_14152.py`（自动 batch1→batch2）；分析：`python scripts/analyze_deep_dual_14152.py`。')
lines.append('\n## 状态\n')
lines.append('- 本轮只补齐剩余44评测、合并完整60并做三组分析，未改运行时策略/提示词/控制器/专家配置，未合并 main、不开展 SFT/200图复测；完成后停止等待用户审核完整60结果。')
(EXP / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('wrote', EXP / 'README.md')
