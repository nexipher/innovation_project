# §14.164 第二阶段：12 张代表样本真实深判 C/D 对照

- generated_at: 2026-12-21T17:48:53
- rounds present: C=['C1', 'C2', 'C3'], D=['D1', 'D2', 'D3', 'D4']
- model: Qwen3-VL-8B-Instruct 0c351dd0 BF16, greedy, non-thinking; investigation 2048 / synthesis 1024; same expert cache (probe_cache sha16 b539b2a223e695a6); same 12-image manifest as §14.163.
- A = §14.163 repaired Transformers serial; B = §14.163 repaired vLLM 0.13 c4 + Prefix Cache on (plus §14.162 B1-B3 repeats); C = new vLLM 0.35 c4 + Prefix Cache on, BI off; D = same new vLLM 0.35 c4 + Prefix Cache on, BI on (D4 reversed submission order).

## 1. 逐轮汇总指标

| run | n | overall正确 | local正确 | both | bbox IoU/hit | mask IoU | evidence非pass/行 | format重试 | trunc | protocol_viol | vvf | budget_exh | synthesis完成 | elapsed mean/sum s | expert calls mean | PIM率 |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| A_14163_serial | 12 | 11/12 (0.9167) | 8/12 (0.6667) | 8/12 | 0.2743/0.6 | 0.255 | 0/0 | 1 | 1 | 0 | 1 | 0 | 11/12 | 75.953/911.436 | 2.083 | 0.083 |
| B_14163_vllm013_c4_pc | 12 | 10/12 (0.8333) | 8/12 (0.6667) | 7/12 | 0.2682/0.6 | 0.2403 | 1/3 | 3 | 3 | 0 | 0 | 1 | 12/12 | 79.1634/949.961 | 2.083 | 0.167 |
| C1 | 12 | 11/12 (0.9167) | 9/12 (0.75) | 8/12 | 0.2743/0.6 | 0.255 | 1/2 | 2 | 2 | 0 | 0 | 0 | 12/12 | 67.7334/812.801 | 2 | 0.0 |
| C2 | 12 | 11/12 (0.9167) | 8/12 (0.6667) | 8/12 | 0.1423/0.4 | 0.1318 | 0/0 | 1 | 1 | 0 | 0 | 0 | 12/12 | 64.5597/774.717 | 2.083 | 0.083 |
| C3 | 12 | 10/12 (0.8333) | 9/12 (0.75) | 8/12 | 0.1423/0.4 | 0.1318 | 0/0 | 1 | 1 | 0 | 0 | 0 | 12/12 | 59.8918/718.701 | 2 | 0.0 |
| D1 | 12 | 10/12 (0.8333) | 6/12 (0.5) | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2 | 2 | 0 | 1 | 0 | 11/12 | 171.2746/2055.295 | 2.25 | 0.25 |
| D2 | 12 | 10/12 (0.8333) | 6/12 (0.5) | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2 | 2 | 0 | 1 | 0 | 11/12 | 171.1525/2053.83 | 2.25 | 0.25 |
| D3 | 12 | 10/12 (0.8333) | 6/12 (0.5) | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2 | 2 | 0 | 1 | 0 | 11/12 | 171.078/2052.936 | 2.25 | 0.25 |
| D4 | 12 | 10/12 (0.8333) | 6/12 (0.5) | 6/12 | 0.1423/0.4 | 0.1318 | 0/0 | 2 | 2 | 0 | 1 | 0 | 11/12 | 169.7132/2036.558 | 2.25 | 0.25 |

## 2. 会话层面可复现性（同一后端自身重复运行）

| group | repeats | overall标签一致 | local标签一致 | 联合标签一致 | 首调一致 | 完整调用路径一致 | 模型轮次一致 | bbox一致 | 原始文本全同 | 生成token全同 | 合成状态一致 | 证据检查状态一致 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C_vllm035_bi_off_3repeats | 3 | 10/12 (0.833) | 9/12 (0.75) | 9/12 (0.75) | 12/12 (1.0) | 11/12 (0.917) | 6/12 (0.5) | 10/12 (0.833) | 0/12 (0.0) | 0/12 (0.0) | 12/12 | 11/12 |
| D_vllm035_bi_on_same_order_3repeats | 3 | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 | 12/12 |
| D_vllm035_bi_on_including_D4_order_changed_4repeats | 4 | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 | 12/12 |
| D1_vs_D4_order_changed_pair | 2 | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 | 12/12 |
| B_14162_vllm013_c4_pc_3repeats | 3 | 9/12 (0.75) | 5/12 (0.417) | 4/12 (0.333) | 12/12 (1.0) | 8/12 (0.667) | 4/12 (0.333) | 9/12 (0.75) | 0/12 (0.0) | 0/12 (0.0) | 11/12 | 8/12 |

### 2.1 成对一致率（所有重复对聚合；含不同提交顺序的 D）

| group | 标签 pair | 路径 pair | 轮次 pair | bbox pair | 文本 pair | token pair |
|---|---:|---:|---:|---:|---:|---:|
| C_vllm035_bi_off_3repeats | 29/36 (0.806) | 34/36 (0.944) | 24/36 (0.667) | 32/36 (0.889) | 0/36 (0.0) | 0/36 (0.0) |
| D_vllm035_bi_on_same_order_3repeats | 36/36 (1.0) | 36/36 (1.0) | 36/36 (1.0) | 36/36 (1.0) | 36/36 (1.0) | 36/36 (1.0) |
| D_vllm035_bi_on_including_D4_order_changed_4repeats | 72/72 (1.0) | 72/72 (1.0) | 72/72 (1.0) | 72/72 (1.0) | 72/72 (1.0) | 72/72 (1.0) |
| D1_vs_D4_order_changed_pair | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) | 12/12 (1.0) |
| B_14162_vllm013_c4_pc_3repeats | 20/36 (0.556) | 28/36 (0.778) | 20/36 (0.556) | 30/36 (0.833) | 0/36 (0.0) | 0/36 (0.0) |

## 3. 与 A/B 对照及性能（墙钟、吞吐、缓存、GPU）

| run | total wall s | cold start s | batch elapsed s | images/h(total/batch) | elapsed mean s | TTFT mean s | decode tok/s mean | agg decode tok/s | agg prefill tok/s | prefix hit(server/client) | GPU util mean/max % | GPU mem max MB | 总墙钟加速 vs A | batch加速 vs A elapsed |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| A_14163_serial | None | None | 915.875 | None/47.17 | 75.953 | 1.1438 | 33.3383 | 32.365 | 12210.171 | None/None | 92.07/100 | 26637.1 | None | None |
| B_14163_vllm013_c4_pc | 344.1 | 46.127 | 292.332 | 125.54/147.78 | 79.1634 | 0.9185 | 37.7775 | 36.013 | 15119.35 | 0.784/0.784 | 80.19/100 | 39997.1 | 2.679 | 3.118 |
| C1 | 355.423 | 75.083 | 280.216 | 121.55/154.17 | 67.7334 | 0.6783 | 40.0873 | 39.058 | 20316.86 | 0.777/0.777 | 78.44/100 | 39017.1 | 2.593 | 3.253 |
| C2 | 291.839 | 39.056 | 252.706 | 148.03/170.95 | 64.5597 | 0.7458 | 39.4689 | 38.534 | 18440.009 | 0.773/0.773 | 84.73/100 | 38543.1 | 3.158 | 3.607 |
| C3 | 249.113 | 38.043 | 211.03 | 173.42/204.71 | 59.8918 | 0.7612 | 39.1267 | 38.137 | 17957.975 | 0.774/0.774 | 83.53/100 | 38543.1 | 3.7 | 4.319 |
| D1 | 699.614 | 50.054 | 649.523 | 61.75/66.51 | 171.2746 | 0.7325 | 16.3488 | 15.981 | 19641.418 | 0.777/0.777 | 92.23/100 | 38679.1 | 1.318 | 1.403 |
| D2 | 700.866 | 51.058 | 649.78 | 61.64/66.48 | 171.1525 | 0.7145 | 16.3471 | 15.981 | 20137.097 | 0.777/0.777 | 92.06/100 | 38679.1 | 1.315 | 1.403 |
| D3 | 701.673 | 52.062 | 649.584 | 61.57/66.5 | 171.078 | 0.7202 | 16.3666 | 15.991 | 19977.019 | 0.777/0.777 | 91.88/100 | 38679.1 | 1.314 | 1.403 |
| D4 | 613.58 | 50.058 | 563.48 | 70.41/76.67 | 169.7132 | 0.7764 | 16.7207 | 16.152 | 18532.113 | 0.777/0.777 | 91.69/100 | 38357.1 | 1.502 | 1.618 |

### 3.0 不同后端同图标签/路径一致数（12 张；仅对照，不要求逐字相同）

| pair | n | verdict同 | local同 | joint同 | order同 | bbox同 |
|---|---:|---:|---:|---:|---:|---:|
| A_14163_serial__vs__B_14163_vllm013_c4_pc | 12 | 10 | 8 | 8 | 8 | 9 |
| A_14163_serial__vs__C1 | 12 | 12 | 8 | 8 | 11 | 11 |
| A_14163_serial__vs__C2 | 12 | 10 | 9 | 8 | 12 | 11 |
| A_14163_serial__vs__C3 | 12 | 11 | 8 | 8 | 11 | 10 |
| A_14163_serial__vs__D1 | 12 | 11 | 8 | 8 | 10 | 10 |
| A_14163_serial__vs__D2 | 12 | 11 | 8 | 8 | 10 | 10 |
| A_14163_serial__vs__D3 | 12 | 11 | 8 | 8 | 10 | 10 |
| A_14163_serial__vs__D4 | 12 | 11 | 8 | 8 | 10 | 10 |
| B_14163_vllm013_c4_pc__vs__C1 | 12 | 10 | 7 | 6 | 9 | 10 |
| B_14163_vllm013_c4_pc__vs__C2 | 12 | 9 | 6 | 6 | 8 | 8 |
| B_14163_vllm013_c4_pc__vs__C3 | 12 | 9 | 7 | 6 | 9 | 9 |
| B_14163_vllm013_c4_pc__vs__D1 | 12 | 9 | 8 | 7 | 8 | 8 |
| B_14163_vllm013_c4_pc__vs__D2 | 12 | 9 | 8 | 7 | 8 | 8 |
| B_14163_vllm013_c4_pc__vs__D3 | 12 | 9 | 8 | 7 | 8 | 8 |
| B_14163_vllm013_c4_pc__vs__D4 | 12 | 9 | 8 | 7 | 8 | 8 |
| C1__vs__C2 | 12 | 10 | 9 | 9 | 11 | 10 |
| C1__vs__C3 | 12 | 11 | 10 | 10 | 12 | 11 |
| C1__vs__D1 | 12 | 11 | 6 | 6 | 9 | 9 |
| C1__vs__D2 | 12 | 11 | 6 | 6 | 9 | 9 |
| C1__vs__D3 | 12 | 11 | 6 | 6 | 9 | 9 |
| C1__vs__D4 | 12 | 11 | 6 | 6 | 9 | 9 |
| C2__vs__C3 | 12 | 11 | 10 | 10 | 11 | 11 |
| C2__vs__D1 | 12 | 11 | 8 | 7 | 10 | 11 |
| C2__vs__D2 | 12 | 11 | 8 | 7 | 10 | 11 |
| C2__vs__D3 | 12 | 11 | 8 | 7 | 10 | 11 |
| C2__vs__D4 | 12 | 11 | 8 | 7 | 10 | 11 |
| C3__vs__D1 | 12 | 12 | 8 | 8 | 9 | 10 |
| C3__vs__D2 | 12 | 12 | 8 | 8 | 9 | 10 |
| C3__vs__D3 | 12 | 12 | 8 | 8 | 9 | 10 |
| C3__vs__D4 | 12 | 12 | 8 | 8 | 9 | 10 |
| D1__vs__D2 | 12 | 12 | 12 | 12 | 12 | 12 |
| D1__vs__D3 | 12 | 12 | 12 | 12 | 12 | 12 |
| D1__vs__D4 | 12 | 12 | 12 | 12 | 12 | 12 |
| D2__vs__D3 | 12 | 12 | 12 | 12 | 12 | 12 |
| D2__vs__D4 | 12 | 12 | 12 | 12 | 12 | 12 |
| D3__vs__D4 | 12 | 12 | 12 | 12 | 12 | 12 |

### 3.1 C/D 分组均值与 BI 开销

- group averages: `{"C_bi_off": {"rounds": ["C1", "C2", "C3"], "total_wall_s_mean": 298.7917, "cold_start_s_mean": 50.7273, "batch_elapsed_s_mean": 247.984, "session_elapsed_mean_s": 64.0616, "images_per_hour_total_wall": 147.6667, "images_per_hour_batch_elapsed": 176.61, "ttft_s_mean": 0.7284, "decode_tokens_per_s_mean": 39.561, "aggregate_decode_tokens_per_s": 38.5763, "aggregate_prefill_input_tokens_per_s_approx": 18904.948, "client_cache_hit_ratio": 0.7747, "prefix_cache_hit_ratio": 0.7747, "gpu_util_mean": 82.2333, "gpu_util_max": 100.0, "gpu_mem_used_max_mb": 38701.1, "overall_correct_mean": 10.6667, "local_correct_mean": 8.6667, "both_correct_mean": 8.0}, "D_bi_on_same_order": {"rounds": ["D1", "D2", "D3"], "total_wall_s_mean": 700.7177, "cold_start_s_mean": 51.058, "batch_elapsed_s_mean": 649.629, "session_elapsed_mean_s": 171.1684, "images_per_hour_total_wall": 61.6533, "images_per_hour_batch_elapsed": 66.4967, "ttft_s_mean": 0.7224, "decode_tokens_per_s_mean": 16.3542, "aggregate_decode_tokens_per_s": 15.9843, "aggregate_prefill_input_tokens_per_s_approx": 19918.5113, "client_cache_hit_ratio": 0.777, "prefix_cache_hit_ratio": 0.777, "gpu_util_mean": 92.0567, "gpu_util_max": 100.0, "gpu_mem_used_max_mb": 38679.1, "overall_correct_mean": 10.0, "local_correct_mean": 6.0, "both_correct_mean": 6.0}, "D_bi_on_all_including_D4": {"rounds": ["D1", "D2", "D3", "D4"], "total_wall_s_mean": 678.9333, "cold_start_s_mean": 50.808, "batch_elapsed_s_mean": 628.0918, "session_elapsed_mean_s": 170.8046, "images_per_hour_total_wall": 63.8425, "images_per_hour_batch_elapsed": 69.04, "ttft_s_mean": 0.7359, "decode_tokens_per_s_mean": 16.4458, "aggregate_decode_tokens_per_s": 16.0263, "aggregate_prefill_input_tokens_per_s_approx": 19571.9117, "client_cache_hit_ratio": 0.777, "prefix_cache_hit_ratio": 0.777, "gpu_util_mean": 91.965, "gpu_util_max": 100.0, "gpu_mem_used_max_mb": 38598.6, "overall_correct_mean": 10.0, "local_correct_mean": 6.0, "both_correct_mean": 6.0}}`
- BI overhead D(same order) vs C: `{"definition": "D (new vLLM 0.35, BI on, D1-D3 same order) vs C (new vLLM 0.35, BI off, C1-C3); same server/version/config", "total_wall_ratio_on_over_off": 2.345, "batch_elapsed_ratio_on_over_off": 2.62, "session_elapsed_mean_ratio_on_over_off": 2.672, "ttft_ratio_on_over_off": 0.992, "decode_tokens_per_s_off_over_on": 2.419, "aggregate_decode_tokens_per_s_off_over_on": 2.413, "images_per_hour_batch_off_over_on": 2.656}`

## 4. C/D 证据检查、格式/修复、预算与 synthesis

### C1
- server: BI=False version=0.35.0 attention=FLASH_ATTN log_attention=FLASH_ATTN log_fa_version=2 engine_core_env=[{'pid': 258964, 'env_selected': {'VLLM_BATCH_INVARIANT': '0', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0'}}]
- evidence: {'pass': 11, 'pass_after_correction': 1} nonpass=1 rows=2
  - `eb_gen_016_letter_style_real__edited` pass_after_correction: [{"stage": "initial", "kind": "misattributed_value", "source": "trufor_expert", "field": "raw_metric", "value": 0.7992, "sentence": "且图级异常分数 0.7992", "why": "0.7992 是 trufor_expert 的 raw_metric，不属于句子提到的专家"}, {"stage": "initial", "kind": "misattributed_value", "source": "trufor_expert", "field": "candidate_regions.c1.mean_response", "value": 0.75, "sentence": "另有两个响应高于 0.75 的候选）", "why": "0.75 是 trufor_expert 的 candidate_regions.c1.mean_response，不属于句子提到的专家"}]
- format: retries=2, trunc=2, protocol_violations=0, repairs=0, repair_content_changed=0, diag_client={'valid': 59, 'repetition_degenerate': 2}, diag_controller={'valid': 58}, vvf=0, budget_exhausted=0, halting={'model_concluded': 12}, synthesis={'completed': 12}, inv_budget={2048: 61}, syn_budget={1024: 12}
- expert calls: sum=24 mean=2 orders={'probe→trufor': 12} PIM=0/12
### C2
- server: BI=False version=0.35.0 attention=FLASH_ATTN log_attention=FLASH_ATTN log_fa_version=2 engine_core_env=[{'pid': 261891, 'env_selected': {'VLLM_BATCH_INVARIANT': '0', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0'}}]
- evidence: {'pass': 12} nonpass=0 rows=0
- format: retries=1, trunc=1, protocol_violations=0, repairs=0, repair_content_changed=0, diag_client={'valid': 60, 'repetition_degenerate': 1}, diag_controller={'valid': 60}, vvf=0, budget_exhausted=0, halting={'model_concluded': 12}, synthesis={'completed': 12}, inv_budget={2048: 61}, syn_budget={1024: 12}
- expert calls: sum=25 mean=2.083 orders={'probe→trufor': 11, 'probe→trufor→pim': 1} PIM=1/12
### C3
- server: BI=False version=0.35.0 attention=FLASH_ATTN log_attention=FLASH_ATTN log_fa_version=2 engine_core_env=[{'pid': 264417, 'env_selected': {'VLLM_BATCH_INVARIANT': '0', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0'}}]
- evidence: {'pass': 12} nonpass=0 rows=0
- format: retries=1, trunc=1, protocol_violations=0, repairs=0, repair_content_changed=0, diag_client={'valid': 59, 'repetition_degenerate': 1}, diag_controller={'valid': 59}, vvf=0, budget_exhausted=0, halting={'model_concluded': 12}, synthesis={'completed': 12}, inv_budget={2048: 60}, syn_budget={1024: 12}
- expert calls: sum=24 mean=2 orders={'probe→trufor': 12} PIM=0/12
### D1
- server: BI=True version=0.35.0 attention=FLASH_ATTN log_attention=FLASH_ATTN log_fa_version=2 engine_core_env=[{'pid': 266625, 'env_selected': {'VLLM_BATCH_INVARIANT': '1', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0'}}]
- evidence: {'pass': 12} nonpass=0 rows=0
- format: retries=2, trunc=2, protocol_violations=0, repairs=0, repair_content_changed=0, diag_client={'valid': 62, 'repetition_degenerate': 2}, diag_controller={'valid': 62}, vvf=1, budget_exhausted=0, halting={'model_concluded': 12}, synthesis={'completed': 11, 'skipped_invalid_verdict': 1}, inv_budget={2048: 64}, syn_budget={1024: 12}
- expert calls: sum=27 mean=2.25 orders={'probe→trufor': 9, 'probe→trufor→pim': 3} PIM=3/12
### D2
- server: BI=True version=0.35.0 attention=FLASH_ATTN log_attention=FLASH_ATTN log_fa_version=2 engine_core_env=[{'pid': 271909, 'env_selected': {'VLLM_BATCH_INVARIANT': '1', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0'}}]
- evidence: {'pass': 12} nonpass=0 rows=0
- format: retries=2, trunc=2, protocol_violations=0, repairs=0, repair_content_changed=0, diag_client={'valid': 62, 'repetition_degenerate': 2}, diag_controller={'valid': 62}, vvf=1, budget_exhausted=0, halting={'model_concluded': 12}, synthesis={'completed': 11, 'skipped_invalid_verdict': 1}, inv_budget={2048: 64}, syn_budget={1024: 12}
- expert calls: sum=27 mean=2.25 orders={'probe→trufor': 9, 'probe→trufor→pim': 3} PIM=3/12
### D3
- server: BI=True version=0.35.0 attention=FLASH_ATTN log_attention=FLASH_ATTN log_fa_version=2 engine_core_env=[{'pid': 277168, 'env_selected': {'VLLM_BATCH_INVARIANT': '1', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0'}}]
- evidence: {'pass': 12} nonpass=0 rows=0
- format: retries=2, trunc=2, protocol_violations=0, repairs=0, repair_content_changed=0, diag_client={'valid': 62, 'repetition_degenerate': 2}, diag_controller={'valid': 62}, vvf=1, budget_exhausted=0, halting={'model_concluded': 12}, synthesis={'completed': 11, 'skipped_invalid_verdict': 1}, inv_budget={2048: 64}, syn_budget={1024: 12}
- expert calls: sum=27 mean=2.25 orders={'probe→trufor': 9, 'probe→trufor→pim': 3} PIM=3/12
### D4
- server: BI=True version=0.35.0 attention=FLASH_ATTN log_attention=FLASH_ATTN log_fa_version=2 engine_core_env=[{'pid': 282474, 'env_selected': {'VLLM_BATCH_INVARIANT': '1', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0'}}]
- evidence: {'pass': 12} nonpass=0 rows=0
- format: retries=2, trunc=2, protocol_violations=0, repairs=0, repair_content_changed=0, diag_client={'valid': 62, 'repetition_degenerate': 2}, diag_controller={'valid': 62}, vvf=1, budget_exhausted=0, halting={'model_concluded': 12}, synthesis={'completed': 11, 'skipped_invalid_verdict': 1}, inv_budget={2048: 64}, syn_budget={1024: 12}
- expert calls: sum=27 mean=2.25 orders={'probe→trufor': 9, 'probe→trufor→pim': 3} PIM=3/12

## 5. 逐样本 C/D 结果

| sample | truth | A14163 | B14163 | C1 | C2 | C3 | D1 | D2 | D3 | D4 |
|---|---|---|---|---|---|---|---|---|---|---|
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Uncertain [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] |
| `genimage__Wukong__425_wukong_image188__q95` | Fake/Not tampered | Fake/Uncertain [pass] | Fake/Tampered [failed] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Uncertain [pass] | Fake/Uncertain [pass] | Fake/Uncertain [pass] | Fake/Uncertain [pass] |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Not tampered [pass] | Fake/Uncertain [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Uncertain [pass] | Fake/Uncertain [pass] | Fake/Uncertain [pass] | Fake/Uncertain [pass] |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain [pass] | Fake/Uncertain [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] | Fake/Not tampered [pass] |
| `columbia__canonxt_kodakdcs330_sub_19__authentic` | Real/Not tampered | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Tampered [pass] | Real/Not tampered [pass] | Uncertain/Not tampered [pass] | Fake/Tampered [pass] | Uncertain/Not tampered [pass] | Uncertain/Tampered [pass] | Uncertain/Tampered [pass] | Uncertain/Tampered [pass] | Uncertain/Tampered [pass] |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Real/Not tampered [pass] | Uncertain/Uncertain [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Uncertain [pass] | Real/Uncertain [pass] | Real/Uncertain [pass] | Real/Uncertain [pass] |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] | Real/Not tampered [pass] |
| `autosplice__41587__edited` | Fake/Tampered | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Real/Not tampered [pass] | Real/Uncertain [pass] | Real/Uncertain [pass] | Real/Uncertain [pass] | Real/Uncertain [pass] | Real/Uncertain [pass] |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass_after_correction] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] | Fake/Tampered [pass] |
