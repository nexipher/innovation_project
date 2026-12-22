# §14.162 截断与格式失败审计

范围：§14.161 A/B/C 全部 60 图 + §14.162 B1–B3 重复（若已完成）及因子实验轮次（若存在）。

## 1. 分轮汇总

| run | group | samples | rejected attempts | truncated attempts | format-only | truncated samples | retry samples | multi-retry turns | rejected tokens | recovered verdict | LAST CHECK rejected recovered |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A_14161_serial | A | 60 | 6 | 5 | 1 | 4 | 5 | 1 | 10248 | 5 | 4 |
| B0_14161_vllm_c4_pc_on | B0 | 60 | 9 | 8 | 1 | 8 | 8 | 0 | 16392 | 6 | 4 |
| C0_14161_vllm_c6_pc_on | C0 | 60 | 13 | 12 | 1 | 10 | 11 | 2 | 24584 | 11 | 11 |
| B1 | B_vllm_c4_pc_on | 40 | 6 | 6 | 0 | 4 | 4 | 1 | 12288 | 5 | 5 |
| B2 | B_vllm_c4_pc_on | 40 | 18 | 13 | 5 | 8 | 8 | 3 | 27663 | 7 | 7 |
| B3 | B_vllm_c4_pc_on | 40 | 3 | 1 | 2 | 1 | 2 | 0 | 2575 | 1 | 1 |
| T1 | T1 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2 | T2 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T3 | T3 | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| V1P1 | V1P1 | 5 | 2 | 2 | 0 | 1 | 1 | 1 | 4096 | 2 | 2 |
| V1P2 | V1P2 | 5 | 2 | 2 | 0 | 1 | 1 | 1 | 4096 | 2 | 2 |
| V1P3 | V1P3 | 5 | 2 | 2 | 0 | 1 | 1 | 1 | 4096 | 2 | 2 |
| V4N1 | V4N1 | 5 | 1 | 1 | 0 | 1 | 1 | 0 | 2048 | 1 | 1 |
| V4N2 | V4N2 | 5 | 3 | 3 | 0 | 3 | 3 | 0 | 6144 | 2 | 2 |
| V4N3 | V4N3 | 5 | 1 | 1 | 0 | 1 | 1 | 0 | 2048 | 1 | 0 |

## 2. 阶段、finish_reason、预算与 synthesis

| run | stages | issue kinds | finish_reason | max_new_tokens | periodic-loop attempts | synthesis bad/checked | synthesis finish_reason |
|---|---|---|---|---|---:|---|---|
| A_14161_serial | {'post_tool_analysis': 5, 'LAST_CHECK_response': 1} | {'truncated_limit': 5, 'format_only_no_truncation': 1} | {'None': 6} | {'2048': 6} | 5 | 1/60 | {'None': 60} |
| B0_14161_vllm_c4_pc_on | {'post_tool_analysis': 5, 'LAST_CHECK_response': 4} | {'truncated_limit': 8, 'format_only_no_truncation': 1} | {'length': 8, 'stop': 1} | {'2048': 9} | 8 | 0/60 | {'stop': 60} |
| C0_14161_vllm_c6_pc_on | {'post_tool_analysis': 11, 'LAST_CHECK_response': 2} | {'truncated_limit': 12, 'format_only_no_truncation': 1} | {'length': 12, 'stop': 1} | {'2048': 13} | 12 | 1/60 | {'stop': 59, 'None': 1} |
| B1 | {'post_tool_analysis': 5, 'LAST_CHECK_response': 1} | {'truncated_limit': 6} | {'length': 6} | {'2048': 6} | 6 | 0/40 | {'stop': 40} |
| B2 | {'post_tool_analysis': 18} | {'truncated_limit': 13, 'format_only_no_truncation': 5} | {'length': 13, 'stop': 5} | {'2048': 18} | 13 | 1/40 | {'stop': 39, 'None': 1} |
| B3 | {'LAST_CHECK_response': 1, 'post_tool_analysis': 2} | {'format_only_no_truncation': 2, 'truncated_limit': 1} | {'stop': 2, 'length': 1} | {'2048': 3} | 1 | 1/40 | {'stop': 39, 'None': 1} |
| T1 | {} | {} | {} | {} | 0 | 0/5 | {'None': 5} |
| T2 | {} | {} | {} | {} | 0 | 0/5 | {'None': 5} |
| T3 | {} | {} | {} | {} | 0 | 0/5 | {'None': 5} |
| V1P1 | {'post_tool_analysis': 2} | {'truncated_limit': 2} | {'length': 2} | {'2048': 2} | 2 | 0/5 | {'stop': 5} |
| V1P2 | {'post_tool_analysis': 2} | {'truncated_limit': 2} | {'length': 2} | {'2048': 2} | 2 | 0/5 | {'stop': 5} |
| V1P3 | {'post_tool_analysis': 2} | {'truncated_limit': 2} | {'length': 2} | {'2048': 2} | 2 | 0/5 | {'stop': 5} |
| V4N1 | {'post_tool_analysis': 1} | {'truncated_limit': 1} | {'length': 1} | {'2048': 1} | 1 | 0/5 | {'stop': 5} |
| V4N2 | {'post_tool_analysis': 2, 'LAST_CHECK_response': 1} | {'truncated_limit': 3} | {'length': 3} | {'2048': 3} | 3 | 0/5 | {'stop': 5} |
| V4N3 | {'LAST_CHECK_response': 1} | {'truncated_limit': 1} | {'length': 1} | {'2048': 1} | 1 | 0/5 | {'stop': 5} |

## 3. 逐条问题尝试

| run | sample_id | turn/att | stage | kind | tokens | finish_reason | format_error | recovered action | LAST CHECK after |
|---|---|---|---|---|---:|---|---|---|---|
| A_14161_serial | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | None | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Real/Not tampered | ['local_manipulation_without_trufor']→called/trufor |
| A_14161_serial | `autosplice__51724__authentic` | 3/0 | LAST_CHECK_response | format_only_no_truncation | 8/2048 | None | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | call calls=pim|pim | - |
| A_14161_serial | `autosplice__51724__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | None | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| A_14161_serial | `columbia__canong3_kodakdcs330_sub_13__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | None | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| A_14161_serial | `columbia__canong3_kodakdcs330_sub_13__edited` | 2/1 | post_tool_analysis | truncated_limit | 2048/2048 | None | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| A_14161_serial | `eb_gen_016_letter_style_real__original` | 3/0 | post_tool_analysis | truncated_limit | 2048/2048 | None | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Real/Not tampered | []→concluded_without_new_measurement/None |
| B0_14161_vllm_c4_pc_on | `autosplice__67476__authentic` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| B0_14161_vllm_c4_pc_on | `autosplice__67476__edited` | 3/0 | LAST_CHECK_response | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | call calls=trufor|trufor | - |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__authentic` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__authentic` | 3/0 | LAST_CHECK_response | format_only_no_truncation | 8/2048 | stop | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | call calls=pim|pim | - |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__edited` | 4/0 | LAST_CHECK_response | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Not tampered | - |
| B0_14161_vllm_c4_pc_on | `columbia__canong3_kodakdcs330_sub_13__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| B0_14161_vllm_c4_pc_on | `eb_gen_045_letter_style_outdoor__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| B0_14161_vllm_c4_pc_on | `genimage__SD14__977_sdv4_00143__q95` | 4/0 | LAST_CHECK_response | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | call calls=pim|pim | - |
| B0_14161_vllm_c4_pc_on | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Real/Uncertain | []→called/trufor; ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `genimage__Wukong__425_wukong_image188__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `mnw__Real__DIV2K_valid_HR__0857__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Not tampered | []→called/None; ['local_manipulation_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `autosplice__67476__edited` | 3/0 | LAST_CHECK_response | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | call calls=trufor|trufor | - |
| C0_14161_vllm_c6_pc_on | `autosplice__51724__authentic` | 3/0 | LAST_CHECK_response | format_only_no_truncation | 8/2048 | stop | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | call calls=probe|probe | - |
| C0_14161_vllm_c6_pc_on | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `autosplice__55762__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | []→called/trufor; ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `columbia__canong3_canonxt_sub_15__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `columbia__canong3_canonxt_sub_15__edited` | 2/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `eb_gen_081_ostrich__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | []→called/trufor; ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `eb_gen_016_letter_style_real__original` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| C0_14161_vllm_c6_pc_on | `eb_gen_110_gecko__original` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| B1 | `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | []→called/trufor; ['local_uncertain_without_trufor']→called/trufor |
| B1 | `autosplice__44747__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Tampered | ['local_manipulation_without_trufor']→called/trufor |
| B1 | `autosplice__51724__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| B1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| B1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| B1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 4/0 | LAST_CHECK_response | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | call calls=pim|pim | - |
| B2 | `columbia__canong3_kodakdcs330_sub_18__authentic` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Real/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| B2 | `eb_gen_045_letter_style_outdoor__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| B2 | `genimage__SD14__977_sdv4_00143__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 3/2 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 4/0 | post_tool_analysis | format_only_no_truncation | 89/2048 | stop | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | call calls=pim|pim | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 5/2 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/0 | post_tool_analysis | format_only_no_truncation | 145/2048 | stop | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/1 | post_tool_analysis | format_only_no_truncation | 145/2048 | stop | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | None | - |
| B2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 6/2 | post_tool_analysis | format_only_no_truncation | 145/2048 | stop | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | None | - |
| B2 | `columbia__canong3_canonxt_sub_15__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| B2 | `eb_gen_081_ostrich__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Uncertain | []→called/trufor; ['local_uncertain_without_trufor']→called/trufor |
| B2 | `eb_gen_016_letter_style_real__original` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| B2 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | call calls=trufor | - |
| B2 | `eb_gen_016_letter_style_real__edited` | 4/0 | post_tool_analysis | format_only_no_truncation | 515/2048 | stop | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Tampered | ['tampered_without_strong_candidate']→concluded_without_new_measurement/None; ['overall_not_fake_with_local_tampered']→concluded_without_new_measurement/None |
| B3 | `columbia__canong3_kodakdcs330_sub_13__edited` | 3/0 | LAST_CHECK_response | format_only_no_truncation | 12/2048 | stop | 缺少 <planning> 或 <reasoning> 标签，请按 SOP 格式输出 | call calls=trufor|trufor | - |
| B3 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | call calls=trufor | - |
| B3 | `eb_gen_016_letter_style_real__edited` | 4/0 | post_tool_analysis | format_only_no_truncation | 515/2048 | stop | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Tampered | ['tampered_without_strong_candidate']→concluded_without_new_measurement/None; ['overall_not_fake_with_local_tampered']→concluded_without_new_measurement/None |
| V1P1 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| V1P1 | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| V1P2 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| V1P2 | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| V1P3 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| V1P3 | `eb_gen_016_letter_style_real__edited` | 2/1 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| V4N1 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Real/Uncertain | ['local_uncertain_without_trufor']→called/trufor |
| V4N2 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Real/Not tampered | ['local_manipulation_without_trufor']→called/trufor |
| V4N2 | `autosplice__41587__edited` | 4/0 | LAST_CHECK_response | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | call calls=pim|pim | - |
| V4N2 | `eb_gen_016_letter_style_real__edited` | 2/0 | post_tool_analysis | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Uncertain/Uncertain | []→called/None; ['local_uncertain_without_trufor']→called/trufor |
| V4N3 | `autosplice__41587__edited` | 4/0 | LAST_CHECK_response | truncated_limit | 2048/2048 | length | 存在未闭合的 <planning>/<reasoning>/<verdict>，请补 | verdict Fake/Tampered | - |

## 4. 复试行恢复动作分布

- A_14161_serial: {'verdict': 5, 'call': 1}; periodic loops: 4 samples `autosplice__51724__edited`, `columbia__canong3_kodakdcs330_sub_13__edited`, `eb_gen_016_letter_style_real__original`, `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`
- B0_14161_vllm_c4_pc_on: {'verdict': 6, 'call': 3}; periodic loops: 8 samples `autosplice__51724__authentic`, `autosplice__51724__edited`, `autosplice__67476__authentic`, `autosplice__67476__edited`, `columbia__canong3_kodakdcs330_sub_13__edited`, `eb_gen_045_letter_style_outdoor__edited`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `genimage__SD14__977_sdv4_00143__q95`
- C0_14161_vllm_c6_pc_on: {'verdict': 11, 'call': 2}; periodic loops: 10 samples `autosplice__55762__edited`, `autosplice__67476__edited`, `columbia__canong3_canonxt_sub_15__edited`, `eb_gen_016_letter_style_real__edited`, `eb_gen_016_letter_style_real__original`, `eb_gen_081_ostrich__edited`, `eb_gen_110_gecko__original`, `genimage__Wukong__425_wukong_image188__q95`
- B1: {'verdict': 5, 'call': 1}; periodic loops: 4 samples `autosplice__44747__edited`, `autosplice__51724__edited`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95`
- B2: {'verdict': 7, 'none': 9, 'call': 2}; periodic loops: 8 samples `columbia__canong3_canonxt_sub_15__edited`, `columbia__canong3_kodakdcs330_sub_18__authentic`, `eb_gen_016_letter_style_real__edited`, `eb_gen_016_letter_style_real__original`, `eb_gen_045_letter_style_outdoor__edited`, `eb_gen_081_ostrich__edited`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `genimage__SD14__977_sdv4_00143__q95`
- B3: {'call': 2, 'verdict': 1}; periodic loops: 1 samples `eb_gen_016_letter_style_real__edited`
- T1: {}; periodic loops: 0 samples 
- T2: {}; periodic loops: 0 samples 
- T3: {}; periodic loops: 0 samples 
- V1P1: {'verdict': 2}; periodic loops: 1 samples `eb_gen_016_letter_style_real__edited`
- V1P2: {'verdict': 2}; periodic loops: 1 samples `eb_gen_016_letter_style_real__edited`
- V1P3: {'verdict': 2}; periodic loops: 1 samples `eb_gen_016_letter_style_real__edited`
- V4N1: {'verdict': 1}; periodic loops: 1 samples `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- V4N2: {'verdict': 2, 'call': 1}; periodic loops: 3 samples `autosplice__41587__edited`, `eb_gen_016_letter_style_real__edited`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- V4N3: {'verdict': 1}; periodic loops: 1 samples `autosplice__41587__edited`
