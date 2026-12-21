# §14.163 离线回归验证（修改前后逐条结果）

- generated_at: 2026-12-21T12:46:45
- source runs: A0_14161_serial, B0_14161_vllm_c4_pc_on, C0_14161_vllm_c6_pc_on, B1, B2, B3, T1, T2, T3, V1P1, V1P2, V1P3, V4N1, V4N2, V4N3

## 1. 汇总统计

### 证据引用检查
- 原 §14.162 证据检查异常会话：16
- 修改前运行时 findings 行数：30
- 已消除误报行数：30
- 仍未解决误报行数：0
- 已消除会话数：16/16
- 同区引用误报（62b0, 026_bird）消除：2/2

### 格式/修复/截断
- 格式/修复回归条目：14
- 新诊断代码分布：{'repetition_degenerate': 8, 'missing_required_block': 4, 'unclosed_output': 2}
- 修复类型：{'insert_closing_reasoning_before_verdict': 2}
- 可直接恢复的完整裁决：2 (['B2:eb_gen_016_letter_style_real__edited', 'B3:eb_gen_016_letter_style_real__edited'])
- 修复内容保留但决策改变：0
- 仍需模型重试条目：12 （3 个样本）
- §14.162 截断/格式异常条目：66 (截断 56 / 仅格式 10)
- 截断条重复检出：56/56
- 截断条给出针对性纠正：56
- 全部66条中直接修复恢复：2（均为eb016 format-only完整裁决），仍需模型重试：64；其中56条真截断直接恢复0/56，仍需重试56/56
- 已成功模型调用误报重复检测：0/1682
- 生成预算分布(generated/max_new_tokens)：{'2048/2048': 56, '8/2048': 3, '89/2048': 1, '145/2048': 3, '515/2048': 2, '12/2048': 1}

### 反例检查（真实错误仍被识别）
- 通过：7/7
  - real_fabricated_expert_result: PASS expected=['fabricated_expert_result'] actual=['fabricated_expert_result']
  - wrong_value_fabricated_value: PASS expected=['fabricated_value'] actual=['fabricated_value']
  - wrong_expert_attribution_misattributed_value: PASS expected=['misattributed_value'] actual=['misattributed_value']
  - wrong_region_dual_expert_claim: PASS expected=['same_region_citation'] actual=['same_region_citation']
  - invalid_json: PASS expected=['invalid_json'] actual=['invalid_json']
  - multi_action_conflict: PASS expected=['multiple_actions'] actual=['multiple_actions']
  - incomplete_verdict_fields_must_not_repair: PASS expected=['no_repair'] actual=['no_repair']

## 2. 16 个证据引用异常会话逐条结果

| run | sample | 修改前状态 | 修改前 kinds | 修改后 original defects | 修改后 last defects | 结果 |
|---|---|---|---|---:|---:|---|
| A0_14161_serial | `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | pass_after_correction | ['misattributed_field'] | 0 | 0 | eliminated_false_positive |
| A0_14161_serial | `eb_gen_024_cat__original` | pass_after_correction | ['misattributed_field'] | 0 | 0 | eliminated_false_positive |
| B0_14161_vllm_c4_pc_on | `genimage__Wukong__425_wukong_image188__q95` | failed | ['misattributed_field'] | 0 | 0 | eliminated_false_positive |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__edited` | failed | ['fabricated_expert_result'] | 0 | 0 | eliminated_false_positive |
| B0_14161_vllm_c4_pc_on | `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | pass_after_correction | ['same_region_citation'] | 0 | 0 | eliminated_false_positive |
| C0_14161_vllm_c6_pc_on | `columbia__canonxt_kodakdcs330_sub_19__authentic` | failed | ['unsupported_rule_threshold'] | 0 | 0 | eliminated_false_positive |
| C0_14161_vllm_c6_pc_on | `genimage__ADM__161_adm_85__q95` | failed | ['misattributed_field'] | 0 | 0 | eliminated_false_positive |
| C0_14161_vllm_c6_pc_on | `mnw__Real__DIV2K_valid_HR__0858__q95` | failed | ['misattributed_field'] | 0 | 0 | eliminated_false_positive |
| B1 | `mnw__Real__DIV2K_valid_HR__0857__q95` | pass_after_correction | ['fabricated_value', 'misattributed_value'] | 0 | 0 | eliminated_false_positive |
| B1 | `columbia__canonxt_kodakdcs330_sub_19__authentic` | failed | ['unsupported_rule_threshold'] | 0 | 0 | eliminated_false_positive |
| B1 | `eb_gen_026_bird__edited` | failed | ['same_region_citation'] | 0 | 0 | eliminated_false_positive |
| B1 | `mnw__Real__DIV2K_valid_HR__0824__q95` | failed | ['fabricated_value'] | 0 | 0 | eliminated_false_positive |
| B2 | `genimage__Midjourney__303_midjourney_198__q95` | pass_after_correction | ['unsupported_rule_threshold'] | 0 | 0 | eliminated_false_positive |
| B3 | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | failed | ['misattributed_field'] | 0 | 0 | eliminated_false_positive |
| B3 | `autosplice__44747__edited` | failed | ['fabricated_value'] | 0 | 0 | eliminated_false_positive |
| B3 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | failed | ['misattributed_field'] | 0 | 0 | eliminated_false_positive |

## 3. 同区引用专项

- B0_14161_vllm_c4_pc_on `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`: 修改前 ['same_region_citation'] → 修改后 original=0 / last=0 (eliminated_false_positive)
- B1 `eb_gen_026_bird__edited`: 修改前 ['same_region_citation', 'same_region_citation'] → 修改后 original=0 / last=0 (eliminated_false_positive)
- 真实错误同区反例：TruFor 的候选 c1 与 PIM 的热区在左上区域重叠，二者同区支持局部编辑。 → ['same_region_citation']

## 4. 格式解析/结构修复逐条（B2 3aac 与 B2/B3 EditBench016 edited）

| run | sample | turn/att | mode | 修改前错误/旧问题 | 修改后 code | repair | direct_verify | retry | content_equal |
|---|---|---|---|---|---|---|---|---|---|
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/0 | normal | unclosed_repetition_misclassified_as_multi_action_old | repetition_degenerate | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/1 | normal | unclosed_repetition_misclassified_as_multi_action_old | repetition_degenerate | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/2 | normal | unclosed_repetition_misclassified_as_multi_action_old | repetition_degenerate | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 4/0 | normal | bare_verdict_client_rejected_controller_adopted_old | missing_required_block | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/0 | normal | unclosed_repetition_misclassified_as_multi_action_old | repetition_degenerate | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/1 | normal | unclosed_repetition_misclassified_as_multi_action_old | repetition_degenerate | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/2 | normal | unclosed_repetition_misclassified_as_multi_action_old | repetition_degenerate | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/0 | normal | bare_verdict_client_rejected_controller_adopted_old | missing_required_block | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/1 | normal | bare_verdict_client_rejected_controller_adopted_old | missing_required_block | - | False | True | None |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/2 | normal | bare_verdict_client_rejected_controller_adopted_old | missing_required_block | - | False | True | None |
| B2 | `eb_gen_016_letter_style_real__edited` | 2/0 | normal | rejected_format_or_truncation | repetition_degenerate | - | False | True | None |
| B2 | `eb_gen_016_letter_style_real__edited` | 4/0 | normal | complete_verdict_missing_closing_reasoning | unclosed_output | insert_closing_reasoning_before_verdict | True | False | True |
| B3 | `eb_gen_016_letter_style_real__edited` | 2/0 | normal | rejected_format_or_truncation | repetition_degenerate | - | False | True | None |
| B3 | `eb_gen_016_letter_style_real__edited` | 4/0 | normal | complete_verdict_missing_closing_reasoning | unclosed_output | insert_closing_reasoning_before_verdict | True | False | True |

## 5. §14.162 截断/格式异常条目逐条摘要

| run | sample | turn/att | stage | mode | 修改前 issue | generated/max | 修改后 code | 重复检测 | 针对性纠正 | 直接恢复 | 需重试 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_14161_serial | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| A_14161_serial | `autosplice__51724__authentic` | 3/0 | LAST_CHECK_response | normal | format_only_no_truncation | 8/2048 | missing_required_block | False | False | False | True |
| A_14161_serial | `autosplice__51724__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| A_14161_serial | `columbia__canong3_kodakdcs330_sub_13__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| A_14161_serial | `columbia__canong3_kodakdcs330_sub_13__edited` | 2/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| A_14161_serial | `eb_gen_016_letter_style_real__original` | 3/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `autosplice__67476__authentic` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `autosplice__67476__edited` | 3/0 | LAST_CHECK_response | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__authentic` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__authentic` | 3/0 | LAST_CHECK_response | normal | format_only_no_truncation | 8/2048 | missing_required_block | False | False | False | True |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__edited` | 4/0 | LAST_CHECK_response | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `columbia__canong3_kodakdcs330_sub_13__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `eb_gen_045_letter_style_outdoor__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `genimage__SD14__977_sdv4_00143__q95` | 4/0 | LAST_CHECK_response | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B0_14161_vllm_c4_pc_on | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `genimage__Wukong__425_wukong_image188__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `mnw__Real__DIV2K_valid_HR__0857__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `autosplice__67476__edited` | 3/0 | LAST_CHECK_response | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `autosplice__51724__authentic` | 3/0 | LAST_CHECK_response | normal | format_only_no_truncation | 8/2048 | missing_required_block | False | False | False | True |
| C0_14161_vllm_c6_pc_on | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `autosplice__55762__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `columbia__canong3_canonxt_sub_15__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `columbia__canong3_canonxt_sub_15__edited` | 2/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `eb_gen_081_ostrich__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `eb_gen_016_letter_style_real__original` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| C0_14161_vllm_c6_pc_on | `eb_gen_110_gecko__original` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B1 | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B1 | `autosplice__44747__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B1 | `autosplice__51724__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 4/0 | LAST_CHECK_response | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `columbia__canong3_kodakdcs330_sub_18__authentic` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `eb_gen_045_letter_style_outdoor__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__SD14__977_sdv4_00143__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/2 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 4/0 | post_tool_analysis | normal | format_only_no_truncation | 89/2048 | missing_required_block | False | False | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/2 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/0 | post_tool_analysis | normal | format_only_no_truncation | 145/2048 | missing_required_block | False | False | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/1 | post_tool_analysis | normal | format_only_no_truncation | 145/2048 | missing_required_block | False | False | False | True |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/2 | post_tool_analysis | normal | format_only_no_truncation | 145/2048 | missing_required_block | False | False | False | True |
| B2 | `columbia__canong3_canonxt_sub_15__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `eb_gen_081_ostrich__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `eb_gen_016_letter_style_real__original` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B2 | `eb_gen_016_letter_style_real__edited` | 4/0 | post_tool_analysis | normal | format_only_no_truncation | 515/2048 | unclosed_output | False | False | True | False |
| B3 | `columbia__canong3_kodakdcs330_sub_13__edited` | 3/0 | LAST_CHECK_response | normal | format_only_no_truncation | 12/2048 | missing_required_block | False | False | False | True |
| B3 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| B3 | `eb_gen_016_letter_style_real__edited` | 4/0 | post_tool_analysis | normal | format_only_no_truncation | 515/2048 | unclosed_output | False | False | True | False |
| V1P1 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V1P1 | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V1P2 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V1P2 | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V1P3 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V1P3 | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V4N1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V4N2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V4N2 | `autosplice__41587__edited` | 4/0 | LAST_CHECK_response | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V4N2 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
| V4N3 | `autosplice__41587__edited` | 4/0 | LAST_CHECK_response | normal | truncated_limit | 2048/2048 | repetition_degenerate | True | True | False | True |
