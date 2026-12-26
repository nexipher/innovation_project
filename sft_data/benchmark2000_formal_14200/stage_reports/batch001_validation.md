# §14.200.4 首批20张七组全流程工程验证报告

- 生成时间：2026-12-26T21:43:03+08:00
- 结论：**PASS**（errors=0, warnings=0）

## 1. 冻结配置/输入
- frozen hashes OK: True
- batch001 20 samples label null: True; 输入一致: {'A_probe': {'n': 20, 'same_sample_ids': True, 'order_matches': True, 'paths_match': True}, 'B_trufor': {'n': 20, 'same_sample_ids': True, 'order_matches': True, 'paths_match': True}, 'C_pim': {'n': 20, 'same_sample_ids': True, 'order_matches': True, 'paths_match': True}, 'F_fast': {'n': 20, 'same_sample_ids': True, 'order_matches': True, 'paths_match': True}, 'G_auto_deep': {'n': 20, 'same_sample_ids': True, 'order_matches': True, 'paths_match': True}, 'D_fixed_dual': {'n': 20, 'same_sample_ids': True, 'order_matches': True, 'paths_match': True}, 'E_fixed_triple': {'n': 20, 'same_sample_ids': True, 'order_matches': True, 'paths_match': True}}
- runtime diff vs Base `ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e`: ``
- prompt snapshot OK: True; weights OK: True

## 2. 七组工程摘要
### A_probe
- records=20/20 failures=0 run_meta=True
- expert fields: n_records=20, n_failures=0, has_run_meta=True, all_threshold_0_5=True, all_have_raw_score=True, all_no_local_verdict=True
### B_trufor
- records=20/20 failures=0 run_meta=True
- expert fields: n_records=20, n_failures=0, has_run_meta=True, score_threshold_0_5=True, all_have_map_paths=True, has_reliability_png=True, strong_candidate_n=1
### C_pim
- records=20/20 failures=0 run_meta=True
- expert fields: n_records=20, n_failures=0, has_run_meta=True, all_no_image_level_score=True, all_have_response_png=True, map_high_response_n=17
### F_fast
- records=20/20 failures=0 run_meta=True
- trace=20 prompt_sha16=`de043e128315ba4f` init_msg_sha16=`abeb321d96b5d2b9` tools=[('pim', 'probe', 'trufor')] last_check=['False']
- executed_orders={'probe': 6, 'probe>trufor': 14} verdicts={'Uncertain': 1, 'Real': 14, 'Fake': 5} local={'None': 20}
- synthesis_status={'None': 20} evidence_check={'pass': 20} spatial_audit=20/20 candidate_audit=20/20
- model_calls=68 turns=68 format_retries=0 input_tokens=566472 gen_tokens=10884
### G_auto_deep
- records=20/20 failures=0 run_meta=True
- trace=20 prompt_sha16=`21814714f746a70f` init_msg_sha16=`a5ea475da695c1f0` tools=[('pim', 'probe', 'trufor')] last_check=['True']
- executed_orders={'probe>trufor': 17, 'probe>trufor>pim': 2, 'trufor': 1} verdicts={'Real': 14, 'Fake': 5, 'Uncertain': 1} local={'Not tampered': 15, 'Tampered': 3, 'Uncertain': 2}
- synthesis_status={'completed': 20} evidence_check={'pass': 19, 'pass_after_correction': 1} spatial_audit=20/20 candidate_audit=20/20
- model_calls=85 turns=82 format_retries=3 input_tokens=1296575 gen_tokens=33943
### D_fixed_dual
- records=20/20 failures=0 run_meta=True
- trace=20 prompt_sha16=`d27816b5b249486c` init_msg_sha16=`a5ea475da695c1f0` tools=[('probe', 'trufor')] last_check=['True']
- executed_orders={'probe>trufor': 20} verdicts={'Real': 15, 'Fake': 5} local={'Not tampered': 17, 'Tampered': 2, 'Uncertain': 1}
- synthesis_status={'completed': 20} evidence_check={'pass': 20} spatial_audit=20/20 candidate_audit=20/20
- model_calls=35 turns=75 format_retries=0 input_tokens=642657 gen_tokens=16781
- fixed vs real MLLM calls: {'program_injected_fixed_actions': 40, 'model_turns_visible_total_including_forced': 75, 'recorded_real_mllm_calls_total': 35, 'real_mllm_turns_after_fixed': 35, 'note': 'FixedDualMLLM returns protocol-valid forced tool-call turns without neural generation; recorded model_calls contain only real MLLM generation turns. Program-injected fixed actions and real MLLM calls are counted separately.'}
### E_fixed_triple
- records=20/20 failures=0 run_meta=True
- trace=20 prompt_sha16=`21814714f746a70f` init_msg_sha16=`a5ea475da695c1f0` tools=[('pim', 'probe', 'trufor')] last_check=['True']
- executed_orders={'probe>trufor>pim': 20} verdicts={'Uncertain': 1, 'Real': 10, 'Fake': 9} local={'Uncertain': 4, 'Not tampered': 10, 'Tampered': 6}
- synthesis_status={'completed': 17, 'skipped_invalid_verdict': 3} evidence_check={'pass': 16, 'failed': 3, 'pass_after_correction': 1} spatial_audit=20/20 candidate_audit=20/20
- model_calls=40 turns=99 format_retries=1 input_tokens=1020311 gen_tokens=23525
- fixed vs real MLLM calls: {'program_injected_fixed_actions': 60, 'model_turns_visible_total_including_forced': 99, 'recorded_real_mllm_calls_total': 40, 'real_mllm_turns_after_fixed': 39, 'note': 'FixedDualMLLM returns protocol-valid forced tool-call turns without neural generation; recorded model_calls contain only real MLLM generation turns. Program-injected fixed actions and real MLLM calls are counted separately.'}

## 3. 专家缓存/复用/PIM KI-14199-7-01
- 完整性：{'probe': 20, 'trufor': 20, 'pim': 20, 'leakage': None, 'reuse_in_fgde': None}
- 泄露扫描 hits=0
- F/G/D/E 缓存复用：{"F_fast": {"tool_cached_counts": {"probe": {"True": 20}, "trufor": {"True": 14}}, "pim_timing_s": {"n": 0, "max": null, "mean": null}, "files_preexist": {"trufor_raw_dirs": 20, "pim_raw_dirs": 20, "probe_entries": 20}}, "G_auto_deep": {"tool_cached_counts": {"probe": {"True": 19}, "trufor": {"True": 20}, "pim": {"False": 2}}, "pim_timing_s": {"n": 2, "max": 0.0112, "mean": 0.00985}, "files_preexist": {"trufor_raw_dirs": 20, "pim_raw_dirs": 20, "probe_entries": 20}, "pim_cache_hits_verified": 2, "pim_telemetry_true": 0, "pim_telemetry_false_despite_cache": 2, "pim_cold_mean_s": 0.3714, "pim_cache_hit_timing_threshold_s": 0.1857}, "D_fixed_dual": {"tool_cached_counts": {"probe": {"True": 20}, "trufor": {"True": 20}}, "pim_timing_s": {"n": 0, "max": null, "mean": null}, "files_preexist": {"trufor_raw_dirs": 20, "pim_raw_dirs": 20, "probe_entries": 20}}, "E_fixed_triple": {"tool_cached_counts": {"probe": {"True": 20}, "trufor": {"True": 20}, "pim": {"False": 20}}, "pim_timing_s": {"n": 20, "max": 0.0719, "mean": 0.010275}, "files_preexist": {"trufor_raw_dirs": 20, "pim_raw_dirs": 20, "probe_entries": 20}, "pim_cache_hits_verified": 20, "pim_telemetry_true": 0, "pim_telemetry_false_despite_cache": 20, "pim_cold_mean_s": 0.3714, "pim_cache_hit_timing_threshold_s": 0.1857}}
- PIM KI-14199-7-01：通过实际共享缓存文件存在 + expert_timings 极小耗时（低于实测冷启动均值0.3714s的一半0.1857s）验证命中；遥测 cached=False 但实际缓存命中，记为已知遥测 bug，不修改运行时。

## 4. 同专家缓存证据一致性
- checked=60, mismatches=0, ok=True

## 5. 统一统计脚本预览（batch001 20张）
- A_probe: overall_n=20 acc=0.65 abstain=0 sf=0; local_f1=None loc={}
- B_trufor: overall_n=None acc=None abstain=None sf=None; local_f1=0.0 loc={'map_iou_bbox_mean': 0.1246, 'hit_n': 3, 'denominator_n': 8}
- C_pim: overall_n=None acc=None abstain=None sf=None; local_f1=None loc={'map_iou_bbox_mean': 0.1623, 'hit_n': 3, 'denominator_n': 8}
- F_fast: overall_n=20 acc=0.6 abstain=1 sf=0; local_f1=None loc={}
- G_auto_deep: overall_n=20 acc=0.65 abstain=1 sf=0; local_f1=0.0 loc={'final_regions_iou_bbox_mean': 0.0, 'hit_n': 0, 'denominator_n': 8}
- D_fixed_dual: overall_n=20 acc=0.65 abstain=0 sf=0; local_f1=0.0 loc={'final_regions_iou_bbox_mean': 0.0, 'hit_n': 0, 'denominator_n': 8}
- E_fixed_triple: overall_n=20 acc=0.5 abstain=1 sf=3; local_f1=0.1667 loc={'final_regions_iou_bbox_mean': 0.0625, 'hit_n': 1, 'denominator_n': 8}

## 6. 资源/磁盘/速度/ETA
- batch001 wall_s: {'A_probe': 30.719, 'B_trufor': 13.473, 'C_pim': 8.007, 'F_fast': 254.596, 'G_auto_deep': 711.335, 'D_fixed_dual': 412.863, 'E_fixed_triple': 590.916}
- estimated batch wall s: {'F_fast': 254.596, 'D_fixed_dual': 412.863, 'E_fixed_triple': 590.916, 'G_auto_deep': 711.335, 'A_probe': 30.719, 'B_trufor': 13.473, 'C_pim': 8.007}
- ETA remaining (99 batches x 7 groups): 55.6 h
- disk: free=60.28GB est_full=21.49GB headroom=38.79GB sufficient=True
- VRAM: {'F_gpu_summary': {'n': 1015, 'interval_s': 0.25, 'gpu_util_mean': 90.39, 'gpu_util_p50': 98, 'gpu_util_p95': 100, 'gpu_util_max': 100, 'mem_used_mb_mean': 34605.6, 'mem_used_mb_max': 37384.1, 'mem_total_mb': 49140.0}, 'G_gpu_summary': {'n': 5869, 'interval_s': 0.25, 'gpu_util_mean': 96.65, 'gpu_util_p50': 100, 'gpu_util_p95': 100, 'gpu_util_max': 100, 'mem_used_mb_mean': 37478.4, 'mem_used_mb_max': 49092.1, 'mem_total_mb': 49140.0}, 'D_gpu_summary': {'n': 3295, 'interval_s': 0.25, 'gpu_util_mean': 99.01, 'gpu_util_p50': 100, 'gpu_util_p95': 100, 'gpu_util_max': 100, 'mem_used_mb_mean': 38325.6, 'mem_used_mb_max': 38422.1, 'mem_total_mb': 49140.0}, 'E_gpu_summary': {'n': 4715, 'interval_s': 0.25, 'gpu_util_mean': 98.44, 'gpu_util_p50': 100, 'gpu_util_p95': 100, 'gpu_util_max': 100, 'mem_used_mb_mean': 38422.1, 'mem_used_mb_max': 38422.1, 'mem_total_mb': 49140.0}, 'G_peak_vram_gb_max': 0.0, 'D_peak_vram_gb_max': 0.0, 'E_peak_vram_gb_max': 0.0}

## 7. 断点续跑
- 已完成批次跳过：{'F_fast': True, 'A_probe': True, 'B_trufor': True, 'C_pim': True, 'G_auto_deep': True, 'D_fixed_dual': True, 'E_fixed_triple': True}
- 记录文件保持字节不变：{'n_checked': 14, 'changed': []}
- 19/20样本部分续跑单元测试：{'pending_indices': [19], 'skipped_n': 19, 'ok': True, 'config_mismatch_raises': True}
