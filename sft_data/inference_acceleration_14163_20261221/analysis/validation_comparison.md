# §14.163 真实推理验证对照报告（12 张代表样本）

- generated_at: 2026-12-21T13:43:05
- runs_present: {'A0_14161': 12, 'B0_14161': 12, 'B1_14162': 12, 'B2_14162': 12, 'B3_14162': 12, 'A_14163': 12, 'B_14163': 12}

## 1. 分轮汇总指标

| run | n | overall正确 | local正确 | both | bbox IoU(mean/hit) | evidence非pass/行数 | format_retries | truncated | protocol_viol | verdict_val_fail | budget_exhausted | synthesis完成 | elapsed mean/sum | expert calls mean |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| A0_14161 | 12 | 11/12 | 8/12 | 8/12 | 0.2743/0.6 | 0/0 | 1 | 1 | 0 | 1 | 0 | 11/12 | 76.521/918.255 | 2.083 |
| B0_14161 | 12 | 10/12 | 5/12 | 5/12 | 0.0283/0.2 | 3/7 | 3 | 3 | 0 | 0 | 0 | 12/12 | 95.19/1142.275 | 2.167 |
| B1_14162 | 12 | 9/12 | 8/12 | 7/12 | 0.1423/0.4 | 2/4 | 4 | 4 | 0 | 0 | 0 | 12/12 | 92.341/1108.092 | 2.167 |
| B2_14162 | 12 | 10/12 | 8/12 | 7/12 | 0.1506/0.2 | 1/1 | 9 | 7 | 2 | 1 | 0 | 11/12 | 104.843/1258.118 | 2.25 |
| B3_14162 | 12 | 10/12 | 8/12 | 7/12 | 0.2646/0.4 | 1/2 | 2 | 1 | 0 | 1 | 0 | 11/12 | 74.202/890.42 | 2.083 |
| A_14163 | 12 | 11/12 | 8/12 | 8/12 | 0.2743/0.6 | 0/0 | 1 | 1 | 0 | 1 | 0 | 11/12 | 75.953/911.436 | 2.083 |
| B_14163 | 12 | 10/12 | 8/12 | 7/12 | 0.2682/0.6 | 1/3 | 3 | 3 | 0 | 0 | 1 | 12/12 | 79.163/949.961 | 2.083 |

## 2. 新 A/B 格式诊断/修复与预算

- A_14163: controller_diag={'valid': 60}, client_diag={'valid': 60, 'repetition_degenerate': 1}, repairs=0, content_changed=0, inv_budget={2048: 61}, syn_budget={1024: 12}
- B_14163: controller_diag={'valid': 58}, client_diag={'valid': 60, 'repetition_degenerate': 3}, repairs=0, content_changed=0, inv_budget={2048: 63}, syn_budget={1024: 12}

## 3. 新旧一致性

- 新 A vs 新 B: {'both_present': 12, 'verdict_equal': 10, 'local_equal': 8, 'joint_equal': 8, 'order_equal': 8, 'bbox_equal': 9}
- A_14163 vs A0_14161: {'n': 12, 'verdict_equal': 12, 'local_equal': 11, 'joint_equal': 11, 'order_equal': 12, 'bbox_equal': 12, 'elapsed_mean_old_s': 76.521, 'elapsed_mean_new_s': 75.953}
- B_14163 vs B0_14161: {'n': 12, 'verdict_equal': 9, 'local_equal': 5, 'joint_equal': 5, 'order_equal': 9, 'bbox_equal': 8, 'elapsed_mean_old_s': 95.19, 'elapsed_mean_new_s': 79.163}
- B_14163 vs B1_14162: {'n': 12, 'verdict_equal': 8, 'local_equal': 8, 'joint_equal': 7, 'order_equal': 9, 'bbox_equal': 9, 'elapsed_mean_old_s': 92.341, 'elapsed_mean_new_s': 79.163}
- B_14163 vs B2_14162: {'n': 12, 'verdict_equal': 9, 'local_equal': 7, 'joint_equal': 6, 'order_equal': 6, 'bbox_equal': 9, 'elapsed_mean_old_s': 104.843, 'elapsed_mean_new_s': 79.163}
- B_14163 vs B3_14162: {'n': 12, 'verdict_equal': 9, 'local_equal': 7, 'joint_equal': 6, 'order_equal': 8, 'bbox_equal': 9, 'elapsed_mean_old_s': 74.202, 'elapsed_mean_new_s': 79.163}

## 4. 逐样本新 A/B 与旧结果

| sample | 类别 | 真值 | A0 | B0 | B1 | B2 | B3 | 新A | 新B | 新A evidence/格式/耗时 | 新B evidence/格式/耗时 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `genimage__Midjourney__303_midjourney_198__q95` | normal_control_evidence_fp_threshold_reference | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | pass/rt0/tr0/76.187s | pass/rt0/tr0/76.334s |
| `genimage__Wukong__425_wukong_image188__q95` | evidence_fp_field_binding | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | pass/rt0/tr0/50.716s | failed/rt0/tr0/96.768s |
| `autosplice__67476__edited` | local_evidence_conflict_truncation_retry | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | pass/rt0/tr0/51.131s | pass/rt0/tr0/91.686s |
| `autosplice__51724__edited` | evidence_fp_conditional_hypothesis_truncation_retry | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | pass/rt1/tr1/108.484s | pass/rt1/tr1/140.697s |
| `columbia__canonxt_kodakdcs330_sub_19__authentic` | evidence_fp_threshold_normal_real | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | pass/rt0/tr0/74.589s | pass/rt0/tr0/60.233s |
| `eb_gen_026_bird__edited` | evidence_fp_same_region_local_conflict | Fake/Tampered | Fake/Tampered | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | pass/rt0/tr0/77.384s | pass/rt0/tr0/38.956s |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | evidence_fp_field_binding_local_conflict | Fake/Not tampered | Uncertain/Tampered | Uncertain/Uncertain | Uncertain/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Tampered | Real/Not tampered | pass/rt0/tr0/113.808s | pass/rt0/tr0/44.552s |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | format_truncation_unclosed_bare_verdict | Real/Not tampered | Real/Not tampered | Real/Uncertain | Uncertain/Uncertain | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | pass/rt0/tr0/79.496s | pass/rt1/tr1/110.263s |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | evidence_fp_same_region | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | pass/rt0/tr0/65.785s | pass/rt0/tr0/52.894s |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | evidence_fp_field_binding_normal_real | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | pass/rt0/tr0/91.48s | pass/rt0/tr0/72.867s |
| `autosplice__41587__edited` | local_evidence_conflict_strong_candidate | Fake/Tampered | Fake/Tampered | Real/Uncertain | Real/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | pass/rt0/tr0/48.204s | pass/rt0/tr0/62.611s |
| `eb_gen_016_letter_style_real__edited` | format_unclosed_complete_verdict_local_conflict | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | Uncertain/Tampered | Fake/Tampered | Fake/Tampered | pass/rt0/tr0/74.172s | pass/rt1/tr1/102.1s |

## 5. 新验证异常明细与判定

### B_repaired_vllm_c4_pc_on · `genimage__Wukong__425_wukong_image188__q95`
- evidence_check: failed (initial 2 / after 1)
  - initial structured_region_citation: 金属牛头装饰物边缘与背景融合度低，纹理略显不自然，疑似后期添加或AI生成，trufor 未检测到强局部响应但可靠性低，视觉异常与AI生成特征一致 — region bbox [200, 300, 400, 500] 引用了非局部专家 token E-b996380041 （probe_dino_expert/probe）；整图/其他来源不能作为局部 suspicious_region 的支持证据
  - initial structured_region_citation: 金属牛头装饰物边缘与背景融合度低，纹理略显不自然，疑似后期添加或AI生成，trufor 未检测到强局部响应但可靠性低，视觉异常与AI生成特征一致 — region bbox [200, 300, 400, 500] 未匹配任何已投递候选（bbox IoU<0.5），却引用 TruFor E-757158e34c；TruFor token E-757158e34c 未在候选列表中产生该专家的 per_source 区域；实际候选位置：无
  - after_correction structured_region_citation: 金属牛头装饰物边缘与背景融合度低，纹理略显不自然，疑似后期添加或AI生成，trufor 未检测到强局部响应但可靠性低，视觉异常与AI生成特征一致 — region bbox [200, 300, 400, 500] 未匹配任何已投递候选（bbox IoU<0.5），却引用 TruFor E-757158e34c；TruFor token E-757158e34c 未在候选列表中产生该专家的 per_source 区域；实际候选位置：无
- format: retries=0, truncated=0, diagnoses_client={'valid': 5}, repairs=0+0, verdict_validation_failed=False, halting_reason=model_concluded, synthesis=completed
### B_repaired_vllm_c4_pc_on · `autosplice__67476__edited`
- evidence_check: pass (initial 0 / after 0)
- format: retries=0, truncated=0, diagnoses_client={'valid': 7}, repairs=0+0, verdict_validation_failed=False, halting_reason=budget_exhausted, synthesis=completed
### A_repaired_serial · `autosplice__51724__edited`
- evidence_check: pass (initial 0 / after 0)
- format: retries=1, truncated=1, diagnoses_client={'valid': 4, 'repetition_degenerate': 1}, repairs=0+0, verdict_validation_failed=False, halting_reason=model_concluded, synthesis=completed
### B_repaired_vllm_c4_pc_on · `autosplice__51724__edited`
- evidence_check: pass (initial 0 / after 0)
- format: retries=1, truncated=1, diagnoses_client={'valid': 5, 'repetition_degenerate': 1}, repairs=0+0, verdict_validation_failed=False, halting_reason=model_concluded, synthesis=completed
### B_repaired_vllm_c4_pc_on · `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- evidence_check: pass (initial 0 / after 0)
- format: retries=1, truncated=1, diagnoses_client={'valid': 5, 'repetition_degenerate': 1}, repairs=0+0, verdict_validation_failed=False, halting_reason=model_concluded, synthesis=completed
### B_repaired_vllm_c4_pc_on · `eb_gen_016_letter_style_real__edited`
- evidence_check: pass (initial 0 / after 0)
- format: retries=1, truncated=1, diagnoses_client={'valid': 5, 'repetition_degenerate': 1}, repairs=0+0, verdict_validation_failed=False, halting_reason=model_concluded, synthesis=completed

## 6. 墙钟与缓存指标

- progress: {'A_serial': {'stage': 'A_serial', 'started_at': '2026-12-21T12:23:21', 'status': 'completed', 'manifest': '/root/autodl-tmp/innovation_project/sft_data/inference_acceleration_14163_20261221/validation_manifest.json', 'samples_n': 12, 'returncode': 0, 'wall_s': 921.75, 'batch_elapsed_s': 915.875, 'finished_at': '2026-12-21T12:38:42', 'n_records': 12, 'n_failures': 0, 'ok': True}, 'B_vllm_c4_pc_on': {'stage': 'B_vllm_c4_pc_on', 'started_at': '2026-12-21T12:39:33', 'status': 'completed', 'manifest': '/root/autodl-tmp/innovation_project/sft_data/inference_acceleration_14163_20261221/validation_manifest.json', 'samples_n': 12, 'returncode': 0, 'wall_s': 297.876, 'batch_elapsed_s': 297.876, 'cold_start_s': 46.127, 'service_wall_s': 344.003, 'total_wall_s': 344.1, 'finished_at': '2026-12-21T12:45:18', 'n_records': 12, 'n_failures': 0, 'ok': True}}
- B group_meta: {'started_at': '2026-12-21T12:39:33', 'finished_at': '2026-12-21T12:45:18', 'cold_start_s': 46.127, 'service_wall_s': 344.003, 'total_wall_s': 344.1, 'seed': 0, 'concurrency': 4, 'enable_prefix_caching': True, 'max_new_tokens_investigation': 2048, 'max_new_tokens_synthesis': 1024}
- Prefix Cache hit ratio (server counters): 0.7837 (816224/1041519)
