# §14.164 第一阶段：固定请求 Batch Invariance 验证

- generated_at: 2026-12-21T14:44:38
- fixed requests: 10 ({'original_only_first_turn': 2, 'trufor_multimage_evidence': 2, 'pim_multiexpert_evidence': 1, 'last_check_verdict': 3, 'independent_synthesis': 2})
- vLLM 0.35.0, Qwen3-VL-8B-Instruct 0c351dd0 BF16, greedy temperature=0, investigation 2048 / synthesis 1024, FLASH_ATTN + chunked prefill + Prefix Cache on, fresh server per BI mode.

## 1. 固定请求层面一致性

| BI | runs | pairs | token seq 一致(pair) | text 一致(pair) | action 一致(pair) | calls | verdict | bbox | 全部条件token一致(request) | 全部条件text一致 | 首次分歧token(min/median/max) | 请求prompt token匹配本地 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| off | 60 | 150 | 27/150 (0.18) | 27/150 (0.18) | 133/150 (0.8867) | 150/150 | 134/150 | 137/150 | 0/10 (0.0) | 0/10 | 1/85.0/313 | 0 mismatch |
| on | 60 | 150 | 150/150 (1.0) | 150/150 (1.0) | 150/150 (1.0) | 150/150 | 150/150 | 150/150 | 10/10 (1.0) | 10/10 | None/None/None | 0 mismatch |

## 2. 相对单请求冷缓存的逐条件一致性

| BI | condition | n | token一致 | text一致 | action一致 | calls/verdict/bbox一致 | 首次分歧token列表 |
|---|---|---:|---:|---:|---:|---|---|
| off | hot_cache | 10 | 3/10 | 3/10 | 9/10 | 10/9/9 | [4, 57, 60, 284, 183, 126, 208] |
| off | concurrent2 | 10 | 2/10 | 2/10 | 9/10 | 10/9/10 | [4, 57, 7, 60, 284, 183, 189, 166] |
| off | concurrent4 | 10 | 0/10 | 0/10 | 10/10 | 10/10/10 | [4, 57, 7, 15, 140, 60, 56, 183, 189, 208] |
| off | order_changed | 10 | 2/10 | 2/10 | 9/10 | 10/9/9 | [57, 7, 50, 60, 270, 151, 122, 112] |
| off | mixed_length | 10 | 3/10 | 3/10 | 9/10 | 10/9/9 | [57, 80, 92, 1, 5, 126, 208] |
| on | hot_cache | 10 | 10/10 | 10/10 | 10/10 | 10/10/10 | [] |
| on | concurrent2 | 10 | 10/10 | 10/10 | 10/10 | 10/10/10 | [] |
| on | concurrent4 | 10 | 10/10 | 10/10 | 10/10 | 10/10/10 | [] |
| on | order_changed | 10 | 10/10 | 10/10 | 10/10 | 10/10/10 | [] |
| on | mixed_length | 10 | 10/10 | 10/10 | 10/10 | 10/10/10 | [] |

## 3. 缓存冷/热与耗时/吞吐/GPU

### BI off
- server cold start: 38.064s; conditions wall: 433.934s; total wall: 472.063s
- cold single cached_tokens sum=0/190377 (ratio 0.0); hot_cache cached_tokens sum=190016/190377 (ratio 0.9981); cold-vs-hot equal 3/10

| condition | runs | wall mean/median/sum s | TTFT mean ms | gen time mean ms | tok/s reported mean | decode tok/s calc mean | prefill tok/s calc mean | cond elapsed s | agg completion tok/s | server prefix cache hit | gpu util mean/max | gpu mem max MB |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| single_cold | 10 | 10.6215/10.0296/106.2149 | 2819.1577 | 7576.1416 | 37.7563 | 100.0912 | 7264.087 | 106.2149 | None | None | None/None | None |
| hot_cache | 10 | 8.2135/8.2463/82.1349 | 43.2724 | 8041.8388 | 51.1951 | 51.7249 | 427664.808 | 82.1349 | None | None | None/None | None |
| concurrent2 | 10 | 12.6715/12.1986/126.7152 | 2007.8553 | 10382.8823 | 31.4164 | 53.236 | 15348.042 | 65.023 | 57.3028 | 0.397 | 100.0/100 | 38297.1 |
| concurrent4 | 10 | 19.244/17.7838/192.44 | 2715.8925 | 16187.0909 | 21.6648 | 33.2246 | 12346.868 | 49.985 | 80.124 | 0.397 | 98.53/100 | 38617.1 |
| order_changed | 10 | 18.6676/18.4163/186.6763 | 2639.5392 | 15184.2294 | 24.6708 | 45.1963 | 38615.623 | 48.658 | 80.6034 | 0.3964 | 97.95/100 | 38617.1 |
| mixed_length | 10 | 13.0396/13.0665/130.3961 | 2498.3985 | 10230.5704 | 31.1045 | 66.0668 | 31095.369 | 78.71 | 51.9629 | 0.397 | 98.91/100 | 38617.1 |

### BI on
- server cold start: 50.062s; conditions wall: 1029.647s; total wall: 1079.737s
- cold single cached_tokens sum=0/190377 (ratio 0.0); hot_cache cached_tokens sum=190016/190377 (ratio 0.9981); cold-vs-hot equal 10/10

| condition | runs | wall mean/median/sum s | TTFT mean ms | gen time mean ms | tok/s reported mean | decode tok/s calc mean | prefill tok/s calc mean | cond elapsed s | agg completion tok/s | server prefix cache hit | gpu util mean/max | gpu mem max MB |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| single_cold | 10 | 26.7176/26.0913/267.1765 | 2738.7023 | 23748.2908 | 16.0074 | 20.6248 | 7444.299 | 267.1765 | None | None | None/None | None |
| hot_cache | 10 | 23.9071/23.8547/239.0714 | 59.1421 | 23712.0868 | 17.9416 | 18.0023 | 310920.298 | 239.0714 | None | None | None/None | None |
| concurrent2 | 10 | 29.2777/28.6069/292.777 | 2232.0413 | 26644.7651 | 14.4783 | 18.1036 | 13824.22 | 149.408 | 26.8526 | 0.3964 | 99.73/100 | 38261.1 |
| concurrent4 | 10 | 34.4166/32.6301/344.1657 | 2956.4866 | 30976.051 | 11.8429 | 15.1987 | 11018.403 | 94.464 | 42.4712 | 0.3964 | 99.31/100 | 38581.1 |
| order_changed | 10 | 34.0714/33.593/340.7137 | 2670.2134 | 30562.2159 | 12.2897 | 15.065 | 26012.759 | 89.483 | 44.8353 | 0.3964 | 99.15/100 | 38581.1 |
| mixed_length | 10 | 29.2266/30.0068/292.2656 | 2122.7394 | 26746.9045 | 13.8501 | 16.5295 | 29869.621 | 186.362 | 21.528 | 0.3964 | 99.41/100 | 38581.1 |

## 4. BI on 相对 off 的性能代价

| condition | TTFT 倍率 | generation time 倍率 | client wall 倍率 | 吞吐倍率(off/on) | 条件墙钟倍率 |
|---|---:|---:|---:|---:|---:|
| single_cold | 0.971 | 3.135 | 2.515 | 2.359 | 2.515 |
| hot_cache | 1.367 | 2.949 | 2.911 | 2.853 | 2.911 |
| concurrent2 | 1.112 | 2.566 | 2.311 | 2.17 | 2.298 |
| concurrent4 | 1.089 | 1.914 | 1.788 | 1.829 | 1.89 |
| order_changed | 1.012 | 2.013 | 1.825 | 2.007 | 1.839 |
| mixed_length | 0.85 | 2.614 | 2.241 | 2.246 | 2.368 |

## 5. BI 实际生效证据

### BI off
- server command env VLLM_BATCH_INVARIANT=0
- EngineCore env: [{'pid': 248382, 'env_selected': {'VLLM_BATCH_INVARIANT': '0', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0', 'VLLM_SERVER_DEV_MODE': '1'}}]
- log info: attention=FLASH_ATTN, flash_attn_version=2, architecture=Qwen3VLForConditionalGeneration, batch_invariant_log_lines=['# VLLM_BATCH_INVARIANT=0 VLLM_SERVER_DEV_MODE=1']
- runtime probe: {"enabled": false, "mode": false, "device_capability": [8, 9], "arch_family": "ada", "linear_M1_vs_batch37_equal": false, "linear_max_abs_diff_batch37": 0.00390625, "torch_flags": {"allow_bf16_reduced_precision_reduction": true, "allow_fp16_reduced_precision_reduction": true, "matmul_fp32_precision": "none", "cudnn_conv_fp32_precision": "tf32"}, "env_after": {"VLLM_BATCH_INVARIANT": "0", "VLLM_ALLREDUCE_USE_SYMM_MEM": null, "CUBLAS_WORKSPACE_CONFIG": null, "VLLM_USE_AOT_COMPILE": null, "NCCL_LAUNCH_MODE": null, "NCCL_PROTO": null, "NCCL_ALGO": null, "NCCL_NTHREADS": null, "NCCL_SOCKET_NTHREADS": null}}
- prompt token IDs match local processor all runs? True, mismatches=0, unique prompt hashes per request={'lastcheck_3aac': 1, 'lastcheck_autosplice41587': 1, 'lastcheck_eb016': 1, 'orig_autosplice41587': 1, 'orig_mnw0857': 1, 'pim_columbia_sub15': 1, 'synthesis_columbia_sub15': 1, 'synthesis_mnw0857': 1, 'trufor_autosplice41587': 1, 'trufor_mnw0857': 1}

### BI on
- server command env VLLM_BATCH_INVARIANT=1
- EngineCore env: [{'pid': 251354, 'env_selected': {'VLLM_BATCH_INVARIANT': '1', 'HF_HUB_OFFLINE': '1', 'TRANSFORMERS_OFFLINE': '1', 'CUDA_VISIBLE_DEVICES': '0', 'VLLM_SERVER_DEV_MODE': '1'}}]
- log info: attention=FLASH_ATTN, flash_attn_version=2, architecture=Qwen3VLForConditionalGeneration, batch_invariant_log_lines=['# VLLM_BATCH_INVARIANT=1 VLLM_SERVER_DEV_MODE=1', '(EngineCore pid=251354) WARNING 12-21 14:26:45 [sampling_params.py:644] Random sampling without an explicit seed may not be batch invariant. Set seed in SamplingParams or use temperature=0.']
- runtime probe: {"enabled": true, "mode": true, "device_capability": [8, 9], "arch_family": "ada", "linear_M1_vs_batch37_equal": true, "linear_max_abs_diff_batch37": 0.0, "torch_flags": {"allow_bf16_reduced_precision_reduction": false, "allow_fp16_reduced_precision_reduction": false, "matmul_fp32_precision": "ieee", "cudnn_conv_fp32_precision": "ieee"}, "env_after": {"VLLM_BATCH_INVARIANT": "1", "VLLM_ALLREDUCE_USE_SYMM_MEM": "0", "CUBLAS_WORKSPACE_CONFIG": ":4096:8", "VLLM_USE_AOT_COMPILE": "0", "NCCL_LAUNCH_MODE": "GROUP", "NCCL_PROTO": "Simple", "NCCL_ALGO": "ring,tree;allreduce:tree", "NCCL_NTHREADS": "1", "NCCL_SOCKET_NTHREADS": "1"}}
- prompt token IDs match local processor all runs? True, mismatches=0, unique prompt hashes per request={'lastcheck_3aac': 1, 'lastcheck_autosplice41587': 1, 'lastcheck_eb016': 1, 'orig_autosplice41587': 1, 'orig_mnw0857': 1, 'pim_columbia_sub15': 1, 'synthesis_columbia_sub15': 1, 'synthesis_mnw0857': 1, 'trufor_autosplice41587': 1, 'trufor_mnw0857': 1}

## 6. 逐请求一致性

| BI | request | category | distinct token seq/text/action | token all equal | text all equal | action all equal | cold/hot cached tokens | token lengths |
|---|---|---|---|---|---|---|---|---|
| off | `lastcheck_3aac` | last_check_verdict | 3/3/1 | False | False | True | 0/20864 | {'single_cold': 520, 'hot_cache': 670, 'concurrent2': 411, 'concurrent4': 670, 'order_changed': 520, 'mixed_length': 520} |
| off | `lastcheck_autosplice41587` | last_check_verdict | 3/3/1 | False | False | True | 0/18752 | {'single_cold': 379, 'hot_cache': 359, 'concurrent2': 359, 'concurrent4': 392, 'order_changed': 359, 'mixed_length': 359} |
| off | `lastcheck_eb016` | last_check_verdict | 4/4/1 | False | False | True | 0/23040 | {'single_cold': 457, 'hot_cache': 457, 'concurrent2': 458, 'concurrent4': 458, 'order_changed': 447, 'mixed_length': 457} |
| off | `orig_autosplice41587` | original_only_first_turn | 2/2/1 | False | False | True | 0/9664 | {'single_cold': 174, 'hot_cache': 174, 'concurrent2': 174, 'concurrent4': 161, 'order_changed': 174, 'mixed_length': 174} |
| off | `orig_mnw0857` | original_only_first_turn | 4/4/1 | False | False | True | 0/12352 | {'single_cold': 208, 'hot_cache': 208, 'concurrent2': 208, 'concurrent4': 208, 'order_changed': 233, 'mixed_length': 202} |
| off | `pim_columbia_sub15` | pim_multiexpert_evidence | 6/6/1 | False | False | True | 0/29056 | {'single_cold': 532, 'hot_cache': 493, 'concurrent2': 543, 'concurrent4': 546, 'order_changed': 689, 'mixed_length': 606} |
| off | `synthesis_columbia_sub15` | independent_synthesis | 6/6/1 | False | False | True | 0/8320 | {'single_cold': 336, 'hot_cache': 341, 'concurrent2': 336, 'concurrent4': 285, 'order_changed': 384, 'mixed_length': 278} |
| off | `synthesis_mnw0857` | independent_synthesis | 5/5/1 | False | False | True | 0/19840 | {'single_cold': 224, 'hot_cache': 206, 'concurrent2': 206, 'concurrent4': 206, 'order_changed': 242, 'mixed_length': 226} |
| off | `trufor_autosplice41587` | trufor_multimage_evidence | 6/6/2 | False | False | False | 0/17152 | {'single_cold': 412, 'hot_cache': 545, 'concurrent2': 442, 'concurrent4': 417, 'order_changed': 414, 'mixed_length': 619} |
| off | `trufor_mnw0857` | trufor_multimage_evidence | 6/6/3 | False | False | False | 0/30976 | {'single_cold': 581, 'hot_cache': 610, 'concurrent2': 589, 'concurrent4': 662, 'order_changed': 460, 'mixed_length': 649} |
| on | `lastcheck_3aac` | last_check_verdict | 1/1/1 | True | True | True | 0/20864 | {'single_cold': 520, 'hot_cache': 520, 'concurrent2': 520, 'concurrent4': 520, 'order_changed': 520, 'mixed_length': 520} |
| on | `lastcheck_autosplice41587` | last_check_verdict | 1/1/1 | True | True | True | 0/18752 | {'single_cold': 392, 'hot_cache': 392, 'concurrent2': 392, 'concurrent4': 392, 'order_changed': 392, 'mixed_length': 392} |
| on | `lastcheck_eb016` | last_check_verdict | 1/1/1 | True | True | True | 0/23040 | {'single_cold': 453, 'hot_cache': 453, 'concurrent2': 453, 'concurrent4': 453, 'order_changed': 453, 'mixed_length': 453} |
| on | `orig_autosplice41587` | original_only_first_turn | 1/1/1 | True | True | True | 0/9664 | {'single_cold': 173, 'hot_cache': 173, 'concurrent2': 173, 'concurrent4': 173, 'order_changed': 173, 'mixed_length': 173} |
| on | `orig_mnw0857` | original_only_first_turn | 1/1/1 | True | True | True | 0/12352 | {'single_cold': 213, 'hot_cache': 213, 'concurrent2': 213, 'concurrent4': 213, 'order_changed': 213, 'mixed_length': 213} |
| on | `pim_columbia_sub15` | pim_multiexpert_evidence | 1/1/1 | True | True | True | 0/29056 | {'single_cold': 650, 'hot_cache': 650, 'concurrent2': 650, 'concurrent4': 650, 'order_changed': 650, 'mixed_length': 650} |
| on | `synthesis_columbia_sub15` | independent_synthesis | 1/1/1 | True | True | True | 0/8320 | {'single_cold': 336, 'hot_cache': 336, 'concurrent2': 336, 'concurrent4': 336, 'order_changed': 336, 'mixed_length': 336} |
| on | `synthesis_mnw0857` | independent_synthesis | 1/1/1 | True | True | True | 0/19840 | {'single_cold': 206, 'hot_cache': 206, 'concurrent2': 206, 'concurrent4': 206, 'order_changed': 206, 'mixed_length': 206} |
| on | `trufor_autosplice41587` | trufor_multimage_evidence | 1/1/1 | True | True | True | 0/17152 | {'single_cold': 463, 'hot_cache': 463, 'concurrent2': 463, 'concurrent4': 463, 'order_changed': 463, 'mixed_length': 463} |
| on | `trufor_mnw0857` | trufor_multimage_evidence | 1/1/1 | True | True | True | 0/30976 | {'single_cold': 606, 'hot_cache': 606, 'concurrent2': 606, 'concurrent4': 606, 'order_changed': 606, 'mixed_length': 606} |

## 7. 分歧样本明细（前 80 条）

| BI | request | condition A | condition B | first diff token | len A/B |
|---|---|---|---|---:|---|
| off | `lastcheck_3aac` | single_cold | hot_cache | 4 | 520/670 |
| off | `lastcheck_3aac` | single_cold | concurrent2 | 4 | 520/411 |
| off | `lastcheck_3aac` | single_cold | concurrent4 | 4 | 520/670 |
| off | `lastcheck_3aac` | hot_cache | concurrent2 | 147 | 670/411 |
| off | `lastcheck_3aac` | hot_cache | order_changed | 4 | 670/520 |
| off | `lastcheck_3aac` | hot_cache | mixed_length | 4 | 670/520 |
| off | `lastcheck_3aac` | concurrent2 | concurrent4 | 147 | 411/670 |
| off | `lastcheck_3aac` | concurrent2 | order_changed | 4 | 411/520 |
| off | `lastcheck_3aac` | concurrent2 | mixed_length | 4 | 411/520 |
| off | `lastcheck_3aac` | concurrent4 | order_changed | 4 | 670/520 |
| off | `lastcheck_3aac` | concurrent4 | mixed_length | 4 | 670/520 |
| off | `lastcheck_autosplice41587` | single_cold | hot_cache | 57 | 379/359 |
| off | `lastcheck_autosplice41587` | single_cold | concurrent2 | 57 | 379/359 |
| off | `lastcheck_autosplice41587` | single_cold | concurrent4 | 57 | 379/392 |
| off | `lastcheck_autosplice41587` | single_cold | order_changed | 57 | 379/359 |
| off | `lastcheck_autosplice41587` | single_cold | mixed_length | 57 | 379/359 |
| off | `lastcheck_autosplice41587` | hot_cache | concurrent4 | 85 | 359/392 |
| off | `lastcheck_autosplice41587` | concurrent2 | concurrent4 | 85 | 359/392 |
| off | `lastcheck_autosplice41587` | concurrent4 | order_changed | 85 | 392/359 |
| off | `lastcheck_autosplice41587` | concurrent4 | mixed_length | 85 | 392/359 |
| off | `lastcheck_eb016` | single_cold | concurrent2 | 7 | 457/458 |
| off | `lastcheck_eb016` | single_cold | concurrent4 | 7 | 457/458 |
| off | `lastcheck_eb016` | single_cold | order_changed | 7 | 457/447 |
| off | `lastcheck_eb016` | hot_cache | concurrent2 | 7 | 457/458 |
| off | `lastcheck_eb016` | hot_cache | concurrent4 | 7 | 457/458 |
| off | `lastcheck_eb016` | hot_cache | order_changed | 7 | 457/447 |
| off | `lastcheck_eb016` | concurrent2 | concurrent4 | 91 | 458/458 |
| off | `lastcheck_eb016` | concurrent2 | order_changed | 93 | 458/447 |
| off | `lastcheck_eb016` | concurrent2 | mixed_length | 7 | 458/457 |
| off | `lastcheck_eb016` | concurrent4 | order_changed | 91 | 458/447 |
| off | `lastcheck_eb016` | concurrent4 | mixed_length | 7 | 458/457 |
| off | `lastcheck_eb016` | order_changed | mixed_length | 7 | 447/457 |
| off | `orig_autosplice41587` | single_cold | concurrent4 | 15 | 174/161 |
| off | `orig_autosplice41587` | hot_cache | concurrent4 | 15 | 174/161 |
| off | `orig_autosplice41587` | concurrent2 | concurrent4 | 15 | 174/161 |
| off | `orig_autosplice41587` | concurrent4 | order_changed | 15 | 161/174 |
| off | `orig_autosplice41587` | concurrent4 | mixed_length | 15 | 161/174 |
| off | `orig_mnw0857` | single_cold | concurrent4 | 140 | 208/208 |
| off | `orig_mnw0857` | single_cold | order_changed | 50 | 208/233 |
| off | `orig_mnw0857` | single_cold | mixed_length | 80 | 208/202 |
| off | `orig_mnw0857` | hot_cache | concurrent4 | 140 | 208/208 |
| off | `orig_mnw0857` | hot_cache | order_changed | 50 | 208/233 |
| off | `orig_mnw0857` | hot_cache | mixed_length | 80 | 208/202 |
| off | `orig_mnw0857` | concurrent2 | concurrent4 | 140 | 208/208 |
| off | `orig_mnw0857` | concurrent2 | order_changed | 50 | 208/233 |
| off | `orig_mnw0857` | concurrent2 | mixed_length | 80 | 208/202 |
| off | `orig_mnw0857` | concurrent4 | order_changed | 50 | 208/233 |
| off | `orig_mnw0857` | concurrent4 | mixed_length | 80 | 208/202 |
| off | `orig_mnw0857` | order_changed | mixed_length | 50 | 233/202 |
| off | `pim_columbia_sub15` | single_cold | hot_cache | 60 | 532/493 |
| off | `pim_columbia_sub15` | single_cold | concurrent2 | 60 | 532/543 |
| off | `pim_columbia_sub15` | single_cold | concurrent4 | 60 | 532/546 |
| off | `pim_columbia_sub15` | single_cold | order_changed | 60 | 532/689 |
| off | `pim_columbia_sub15` | single_cold | mixed_length | 92 | 532/606 |
| off | `pim_columbia_sub15` | hot_cache | concurrent2 | 101 | 493/543 |
| off | `pim_columbia_sub15` | hot_cache | concurrent4 | 128 | 493/546 |
| off | `pim_columbia_sub15` | hot_cache | order_changed | 101 | 493/689 |
| off | `pim_columbia_sub15` | hot_cache | mixed_length | 60 | 493/606 |
| off | `pim_columbia_sub15` | concurrent2 | concurrent4 | 101 | 543/546 |
| off | `pim_columbia_sub15` | concurrent2 | order_changed | 107 | 543/689 |
| off | `pim_columbia_sub15` | concurrent2 | mixed_length | 60 | 543/606 |
| off | `pim_columbia_sub15` | concurrent4 | order_changed | 101 | 546/689 |
| off | `pim_columbia_sub15` | concurrent4 | mixed_length | 60 | 546/606 |
| off | `pim_columbia_sub15` | order_changed | mixed_length | 60 | 689/606 |
| off | `synthesis_columbia_sub15` | single_cold | hot_cache | 284 | 336/341 |
| off | `synthesis_columbia_sub15` | single_cold | concurrent2 | 284 | 336/336 |
| off | `synthesis_columbia_sub15` | single_cold | concurrent4 | 56 | 336/285 |
| off | `synthesis_columbia_sub15` | single_cold | order_changed | 270 | 336/384 |
| off | `synthesis_columbia_sub15` | single_cold | mixed_length | 1 | 336/278 |
| off | `synthesis_columbia_sub15` | hot_cache | concurrent2 | 285 | 341/336 |
| off | `synthesis_columbia_sub15` | hot_cache | concurrent4 | 56 | 341/285 |
| off | `synthesis_columbia_sub15` | hot_cache | order_changed | 270 | 341/384 |
| off | `synthesis_columbia_sub15` | hot_cache | mixed_length | 1 | 341/278 |
| off | `synthesis_columbia_sub15` | concurrent2 | concurrent4 | 56 | 336/285 |
| off | `synthesis_columbia_sub15` | concurrent2 | order_changed | 270 | 336/384 |
| off | `synthesis_columbia_sub15` | concurrent2 | mixed_length | 1 | 336/278 |
| off | `synthesis_columbia_sub15` | concurrent4 | order_changed | 56 | 285/384 |
| off | `synthesis_columbia_sub15` | concurrent4 | mixed_length | 1 | 285/278 |
| off | `synthesis_columbia_sub15` | order_changed | mixed_length | 1 | 384/278 |
| off | `synthesis_mnw0857` | single_cold | hot_cache | 183 | 224/206 |
