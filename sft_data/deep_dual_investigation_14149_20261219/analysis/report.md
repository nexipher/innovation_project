# §14.149 原60图剩余44张深判评测与完整60图汇总报告

生成时间：2026-12-19T12:52:55；分支 `codex/deep-investigation-state`；基线 §14.147（`9af31122`）；正式 main 对照 §14.141（`5b32d5cd`）。
本轮仅补齐原60图中剩余44张（两批各22张）并复用 §14.147 原16张合并为完整60图；未修改运行时策略/控制器/提示词，沿用 §14.147 双调查目标版本、分离阶段、LAST CHECK、独立 synthesis 与 baseline60 缓存。
真值口径：全部真值从 `samples_60.json` 的 `label`/`local_manipulation`/`mask_path` 读取；records 的 `local_manipulation` 是模型最终预测，不作真值。运行 HEAD `a0e1bdad` 与 §14.147 运行时 `8ec469f5` 之间无 mllm/state_machine/utils/main/user_requests/experts/tests 代码差异（仅离线分析与计划文档提交）；实际 prompt/请求哈希 60/60 核验一致。

## 0. 运行完成情况与配置核验

- 样本覆盖：samples_60=60；原16=16；新增44=44（期望44）；合并60=60；main基线=60；missing_old=[]，missing_new=[]，extra_new=[]，missing_base=[]。
- Runner 状态：completed；started_at=2026-12-19T10:14:00；finished_at=2026-12-19T12:47:14；failures_total=0；n_records_44=44。
- 实际运行 HEAD/环境：{"time": "2026-12-19T10:13:57", "python": "3.12.3", "platform": "Linux-5.4.0-153-generic-x86_64-with-glibc2.35", "git_commit": "a0e1bdada5a16eec48cf66ecc1ec4c508ae938c3", "git_branch": "codex/deep-investigation-state", "git_status_short": "M sft_data/deep_dual_investigation_14149_20261219/batch_manifest.json", "gpu": "NVIDIA vGPU-32GB, 32760 MiB, 32358 MiB, 1 MiB", "cgroup_memory_limit": "96636764160", "cgroup_memory_usage": "1775132672", "disk_free": "Filesystem      Size  Used Avail Use% Mounted on\n/dev/md0        140G  124G   17G  88% /root/autodl-tmp", "torch": "2.5.1+cu124", "cuda": "12.4", "cuda_available": true, "cuda_device_count": 1, "gpu_name": "NVIDIA vGPU-32GB", "transformers": 
- Prompt 核验：全部匹配 §14.147 期望哈希
- 用户请求核验：60/60 与 §14.147 请求 `88c5a93948f0fa6f` 一致，mismatch=[]。
- batch1：started=2026-12-19T10:14:06 finished=2026-12-19T11:26:21 n=22 failed=0 model=Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b cache=/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache GPU=NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB torch=2.5.1+cu124 cuda=12.4 prompt_mismatch=[]
- batch2：started=2026-12-19T11:26:28 finished=2026-12-19T12:47:12 n=22 failed=0 model=Qwen3-VL-8B-Instruct@0c351dd01ed87e9c1b53cbc748cba10e6187ff3b cache=/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache GPU=NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB torch=2.5.1+cu124 cuda=12.4 prompt_mismatch=[]

## 1. 原16 / 剩余44 / 完整60 指标汇总（§14.149 双目标+分离，含 §14.141 main 对照）

| 组 | n | 总体正确 | 总体准确率 | Balanced Accuracy | 真图FP | 总体弃权 | 局部Tampered/编辑 | 未编辑局部FP | 编辑局部弃权 | 未编辑局部弃权 | 局部正确 | both | IoU bbox/pixel |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| §14.149 原16 | 16 | 13 | 81.2% | 0.7083 | 1 | 2 | 4/8 | 1/8 | 2/8 | 3/8 | 8 | 7 | 0.3097/0.2512 |
| §14.149 剩余44 | 44 | 35 | 79.5% | 0.7917 | 2 | 5 | 7/10 | 5/34 | 1/10 | 11/34 | 25 | 24 | 0.4855/0.4389 |
| §14.149 完整60 | 60 | 48 | 80.0% | 0.7847 | 3 | 7 | 11/18 | 6/42 | 3/18 | 14/42 | 33 | 31 | 0.4074/0.3554 |
| §14.141 main 原16 | 16 | 14 | 87.5% | 0.75 | 0 | 2 | 4/8 | 1/8 | 1/8 | 3/8 | 8 | 8 | 0.3256/0.2768 |
| §14.141 main 剩余44 | 44 | 39 | 88.6% | 0.8833 | 2 | 2 | 8/10 | 2/34 | 0/10 | 6/34 | 34 | 32 | 0.5636/0.5128 |
| §14.141 main 完整60 | 60 | 53 | 88.3% | 0.8681 | 2 | 4 | 12/18 | 3/42 | 1/18 | 9/42 | 42 | 40 | 0.4578/0.4079 |

注：Balanced Accuracy = (Fake 检出率 + Real 判对率)/2（Uncertain/协议失败留在分母，按错误计）；局部 IoU 为编辑图分母（无有效框/Tampered 未预测计0），沿用 §14.146/§14.147 的 `[y0,x0,y1,x1]` 与最终 Tampered 框口径。

| 组 | 首调 P/T/U | 首裁前主动补测 | LAST CHECK后补测 | PIM调用率 | 单/双/三专家 | 模型轮次 | 专家调用 | 调查耗时均 | 端到端均 | 格式重试 | 截断 | 预算耗尽 | verdict校验失败 | synthesis完成 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| §14.149 原16 | 15/1/0 | 22次/11样本 | 10次/5样本 | 16/16=100.0% | 0/0/16 | 6.88 | 3 | 200.8 | 212.5 | 4 | 4 | 0 | 1 | 15/16（{'completed': 15, 'skipped_invalid_verdict': 1}） |
| §14.149 剩余44 | 44/0/0 | 49次/29样本 | 33次/18样本 | 38/44=86.4% | 0/6/38 | 6.82 | 2.86 | 195.9 | 208 | 15 | 15 | 0 | 2 | 42/44（{'completed': 42, 'skipped_invalid_verdict': 2}） |
| §14.149 完整60 | 59/1/0 | 71次/40样本 | 43次/23样本 | 54/60=90.0% | 0/6/54 | 6.83 | 2.9 | 197.2 | 209.2 | 19 | 19 | 0 | 3 | 57/60（{'completed': 57, 'skipped_invalid_verdict': 3}） |
| §14.141 main 原16 | 14/2/0 | —（无分离阶段） | —（无分离阶段；LAST CHECK触发 15样本/37条） | 5/16=31.2% | 1/11/4 | 5 | 2.19 | 123.1 | 133.4 | 4 | 4 | 0 | 0 | 16/16 |
| §14.141 main 剩余44 | 41/3/0 | —（无分离阶段） | —（无分离阶段；LAST CHECK触发 42样本/97条） | 3/44=6.8% | 3/38/3 | 4.82 | 2 | 100.5 | 111.1 | 5 | 5 | 0 | 0 | 44/44 |
| §14.141 main 完整60 | 55/5/0 | —（无分离阶段） | —（无分离阶段；LAST CHECK触发 57样本/134条） | 8/60=13.3% | 4/49/7 | 4.87 | 2.05 | 106.5 | 117 | 9 | 9 | 0 | 0 | 60/60 |

注：§14.141 main 无调查/正式裁决分离阶段，故无 finish/首裁前主动补测定义，LAST CHECK 触发以记录检查条数表示；其余首调、PIM、单/双/三专家、轮次、专家调用、耗时、格式重试/截断/校验失败/synthesis 均可直接对比。§14.149 完整60：frozen_fields_preserved=60/60、evidence_chain_preserved=60/60，protocol_violations=0，budget_exhausted=[]。

## 2. 与 §14.141 正式 main 逐图对照（完整60）

| 范围 | 指标 | main 正确 | dual 正确 | main-only (b) | dual-only (c) | McNemar exact p |
|---|---|---|---|---|---|---|
| 完整60 | overall_correct | 53 | 48 | 5 | 0 | 0.0625 |
| 完整60 | local_correct | 42 | 33 | 16 | 7 | 0.09314 |
| 完整60 | both_correct | 40 | 31 | 15 | 6 | 0.07835 |
| 原16 | overall_correct | 14 | 13 | 1 | 0 | 1.0 |
| 原16 | local_correct | 8 | 8 | 2 | 2 | 1.0 |
| 原16 | both_correct | 8 | 7 | 3 | 2 | 1.0 |
| 剩余44 | overall_correct | 39 | 35 | 4 | 0 | 0.125 |
| 剩余44 | local_correct | 34 | 25 | 14 | 5 | 0.06357 |
| 剩余44 | both_correct | 32 | 24 | 12 | 4 | 0.07681 |

- 总体 verdict 改变 8/60，局部标签改变 30/60；IoU pixel 编辑图均值 main=0.4079 → dual=0.3554（Δ=-0.0525）。
- 净改善样本（至少一项由错转对且无退化）：7；净退化样本：18。
- 改善样本：`autosplice__55762__edited`；`eb_gen_024_cat__original`；`mnw__Real__DIV2K_valid_HR__0857__q95`；`columbia__canonxt_kodakdcs330_sub_19__authentic`；`columbia__canonxt_kodakdcs330_sub_11__authentic`；`eb_gen_045_letter_style_outdoor__edited`；`eb_gen_081_ostrich__original`
- 退化样本：`autosplice__67476__edited`；`columbia__canonxt_kodakdcs330_sub_19__edited`；`eb_gen_026_bird__original`；`genimage__Wukong__425_wukong_image188__q95`；`genimage__SD14__977_sdv4_00143__q95`；`genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`；`mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95`；`mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95`；`mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95`；`mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95`；`autosplice__44747__authentic`；`autosplice__41587__edited`；`autosplice__63067__authentic`；`columbia__canong3_kodakdcs330_sub_13__authentic`；`columbia__canong3_canonxt_sub_15__authentic`；`columbia__canong3_canonxt_sub_15__edited`；`eb_gen_045_letter_style_outdoor__original`；`eb_gen_016_letter_style_real__original`

### 2.1 main→dual 总体/局部标签改变样本

| 样本 | 数据集 | 真值 | main | dual | main总对 | dual总对 | main局对 | dual局对 | IoU pixel Δ |
|---|---|---|---|---|---|---|---|---|---|
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | GenImage | Real/Not tampered | Uncertain/Uncertain | Fake/Tampered | False | False | False | False | — |
| columbia__canonxt_kodakdcs330_sub_19__edited | Columbia | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | True | False | True | True | 0 |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | GenImage | Real/Not tampered | Real/Uncertain | Fake/Tampered | True | False | False | False | — |
| mnw__Real__DIV2K_valid_HR__0857__q95 | MNW | Real/Not tampered | Fake/Tampered | Uncertain/Not tampered | False | False | False | True | — |
| autosplice__41587__edited | AutoSplice | Fake/Tampered | Fake/Tampered | Real/Not tampered | True | False | True | False | -0.6164 |
| autosplice__63067__authentic | AutoSplice | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | True | False | True | False | — |
| columbia__canong3_canonxt_sub_15__edited | Columbia | Fake/Tampered | Fake/Tampered | Real/Not tampered | True | False | True | False | -0.3622 |
| eb_gen_016_letter_style_real__original | EditBench | Fake/Not tampered | Real/Not tampered | Uncertain/Tampered | False | False | True | False | — |
| genimage__SD15__836_sdv5_00039__q95 | GenImage | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | True | True | False | False | — |
| autosplice__67476__edited | AutoSplice | Fake/Tampered | Fake/Tampered | Fake/Uncertain | True | True | True | False | -0.2473 |
| autosplice__55762__edited | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Tampered | True | True | False | True | 0.0423 |
| eb_gen_026_bird__original | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | True | True | True | False | — |
| eb_gen_026_bird__edited | EditBench | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | True | True | False | False | 0 |
| eb_gen_024_cat__original | EditBench | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | True | True | False | True | — |
| eb_gen_110_gecko__edited | EditBench | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | True | True | False | False | 0 |
| genimage__Wukong__425_wukong_image188__q95 | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | True | True | True | False | — |
| genimage__SD14__977_sdv4_00143__q95 | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | True | True | True | False | — |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | GenImage | Fake/Not tampered | Uncertain/Uncertain | Uncertain/Tampered | False | False | False | False | — |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | True | True | True | False | — |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | True | True | True | False | — |
| mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | True | True | True | False | — |
| mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | True | True | True | False | — |
| autosplice__44747__authentic | AutoSplice | Real/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | False | False | True | False | — |
| autosplice__63067__edited | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | True | True | False | False | 0 |
| columbia__canonxt_kodakdcs330_sub_19__authentic | Columbia | Real/Not tampered | Real/Uncertain | Real/Not tampered | True | True | False | True | — |
| columbia__canonxt_kodakdcs330_sub_11__authentic | Columbia | Real/Not tampered | Real/Uncertain | Real/Not tampered | True | True | False | True | — |
| columbia__canong3_kodakdcs330_sub_13__authentic | Columbia | Real/Not tampered | Real/Not tampered | Real/Uncertain | True | True | True | False | — |
| columbia__canong3_canonxt_sub_15__authentic | Columbia | Real/Not tampered | Real/Not tampered | Real/Uncertain | True | True | True | False | — |
| eb_gen_045_letter_style_outdoor__original | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | True | True | True | False | — |
| eb_gen_045_letter_style_outdoor__edited | EditBench | Fake/Tampered | Fake/Not tampered | Fake/Tampered | True | True | False | True | 0.2796 |
| eb_gen_081_ostrich__original | EditBench | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | True | True | False | True | — |

### 2.2 分数据集 main vs dual（辅助）

| 数据集 | n | main 总体对 | dual 总体对 | main 局部对 | dual 局部对 |
|---|---|---|---|---|---|
| AutoSplice | 12 | 9/12 | 7/12 | 7/12 | 4/12 |
| Columbia | 12 | 12/12 | 10/12 | 10/12 | 9/12 |
| EditBench | 12 | 11/12 | 11/12 | 7/12 | 7/12 |
| GenImage | 12 | 10/12 | 9/12 | 7/12 | 5/12 |
| MNW | 12 | 11/12 | 11/12 | 11/12 | 8/12 |

## 3. 自主调查、停止行为与四问回答

### 3.1 调用结构与 LAST CHECK/首裁前自主行为

| 指标 | 原16 | 剩余44 | 完整60 |
|---|---|---|---|
| 首调 (P/T/PIM) | {'probe': 15, 'trufor': 1, 'pim': 0} | {'probe': 44, 'trufor': 0, 'pim': 0} | {'probe': 59, 'trufor': 1, 'pim': 0} |
| 最终调用分布 (1/2/3) | 0/0/16 | 0/6/38 | 0/6/54 |
| 顺序分布 | {'probe > trufor > pim': 15, 'trufor > probe > pim': 1} | {'probe > trufor > pim': 38, 'probe > trufor': 6} | {'probe > trufor > pim': 53, 'trufor > probe > pim': 1, 'probe > trufor': 6} |
| 首裁前局部已测 | 12 | 29 | 41 |
| 首裁前两维均已测 | 11 | 29 | 40 |
| 首裁前≥2专家 | 11 | 29 | 40 |
| 首次结案已测工具分布 | {1: 5, 3: 11} | {1: 15, 3: 20, 2: 9} | {1: 20, 3: 31, 2: 9} |
| 首次正式裁决已测3专家数/比例 | 11/16=68.8% | 20/44=45.5% | 31/60=51.7% |
| 首裁前主动补测次数/样本 | 22/11 | 49/29 | 71/40 |
| LAST CHECK 触发样本/事件 | 11/19 | 38/59 | 49/78 |
| LAST CHECK 返回调查次数 | 6 | 20 | 26 |
| LAST CHECK 后补测次数/样本 | 10/5 | 33/18 | 43/23 |
| LAST CHECK rewrite-only 次数 | 10 | 32 | 42 |
| finish 总次数 | 22 | 64 | 86 |
| PIM 调用样本/率 | 16/16=100.0% | 38/44=86.4% | 54/60=90.0% |

- 单专家结案样本（完整60）：无；双专家结案样本：['genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'autosplice__41587__authentic', 'autosplice__63067__authentic', 'columbia__canonxt_kodakdcs330_sub_11__edited', 'columbia__canong3_kodakdcs330_sub_18__edited', 'columbia__canong3_kodakdcs330_sub_04__edited']。
- 剩余44中最终仅1/2位专家样本：['genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'autosplice__41587__authentic', 'autosplice__63067__authentic', 'columbia__canonxt_kodakdcs330_sub_11__edited', 'columbia__canong3_kodakdcs330_sub_18__edited', 'columbia__canong3_kodakdcs330_sub_04__edited']。

### 3.2 简单样本证据桶与停止行为（完整60 / 原16 / 剩余44）

| 证据桶 | n | 最终专家调用分布 | PIM 调用 | 首次结案工具数分布 | 首次正式裁决前3专家 | correct（总/局） |
|---|---|---|---|---|---|---|
| A_strong_trufor_candidate | 16（16:6/44:10） | 完整60 {'2': 4, '3': 12}；16 {'3': 6}；44 {'2': 4, '3': 6} | 12/16（16:6/6；44:6/10） | 完整60 {3: 9, 1: 3, 2: 4}；44 {2: 4, 3: 5, 1: 1} | 9/16（44:5/10） | 总对 12/16；局对 10/16 |
| B_clear_real_low_trufor_no_high_candidate | 9（16:1/44:8） | 完整60 {'2': 2, '3': 7}；16 {'3': 1}；44 {'2': 2, '3': 6} | 7/9（16:1/1；44:6/8） | 完整60 {3: 4, 2: 2, 1: 3}；44 {3: 3, 2: 2, 1: 3} | 4/9（44:3/8） | 总对 7/9；局对 6/9 |
| C_clear_fake_high_probe_low_trufor_no_high_candidate | 11（16:2/44:9） | 完整60 {'3': 11}；16 {'3': 2}；44 {'3': 9} | 11/11（16:2/2；44:9/9） | 完整60 {1: 7, 3: 3, 2: 1}；44 {1: 6, 3: 2, 2: 1} | 3/11（44:2/9） | 总对 10/11；局对 2/11 |
| D_intermediate_probe_low_trufor_no_high_candidate | 4（16:1/44:3） | 完整60 {'3': 4}；16 {'3': 1}；44 {'3': 3} | 4/4（16:1/1；44:3/3） | 完整60 {3: 1, 1: 2, 2: 1}；44 {1: 2, 2: 1} | 1/4（44:0/3） | 总对 1/4；局对 1/4 |
| E_high_response_low_reliability_candidate | 16（16:5/44:11） | 完整60 {'3': 16}；16 {'3': 5}；44 {'3': 11} | 16/16（16:5/5；44:11/11） | 完整60 {3: 12, 1: 3, 2: 1}；44 {3: 9, 2: 1, 1: 1} | 12/16（44:9/11） | 总对 14/16；局对 12/16 |
| F_other_ambiguous_evidence | 4（16:1/44:3） | 完整60 {'3': 4}；16 {'3': 1}；44 {'3': 3} | 4/4（16:1/1；44:3/3） | 完整60 {3: 2, 1: 2}；44 {1: 2, 3: 1} | 2/4（44:1/3） | 总对 4/4；局对 2/4 |

桶定义：A=存在 TruFor 强候选（响应≥.75且可靠性≥.60，策略1可免 PIM）；B=PROBE<.2 且 TruFor 图级<.3 且无高响应/强候选（清晰 Real/低局部证据）；C=PROBE≥.8 且 TruFor<.3 且无高响应/强候选（清晰 Fake/低局部证据）；D=中间 PROBE 且 TruFor<.3 无高响应；E=存在高响应低可靠候选（策略3可复核）；F=其他混合/歧义；G=缺分。

### 3.3 PIM 调用率与样本难度分层

| 分层 | 原16 dual（n/PIM率/三专家率） | 剩余44 dual | 完整60 dual | §14.141 main 完整60 |
|---|---|---|---|---|
| edited | 8 / PIM 1.0 / 三 1.0 | 10 / PIM 0.7 / 三 0.7 | 18 / PIM 0.8333 / 三 0.8333 | 18 / PIM 0.0556 / 三 0.0556 |
| unedited | 8 / PIM 1.0 / 三 1.0 | 34 / PIM 0.9118 / 三 0.9118 | 42 / PIM 0.9286 / 三 0.9286 | 42 / PIM 0.1667 / 三 0.1429 |
| strong_trufor | 6 / PIM 1.0 / 三 1.0 | 10 / PIM 0.6 / 三 0.6 | 16 / PIM 0.75 / 三 0.75 | 16 / PIM 0.25 / 三 0.25 |
| no_strong_trufor | 10 / PIM 1.0 / 三 1.0 | 34 / PIM 0.9412 / 三 0.9412 | 44 / PIM 0.9545 / 三 0.9545 | 44 / PIM 0.0909 / 三 0.0682 |
| hr_lr_candidate | 6 / PIM 1.0 / 三 1.0 | 11 / PIM 1.0 / 三 1.0 | 17 / PIM 1.0 / 三 1.0 | 17 / PIM 0.0588 / 三 0.0588 |
| probe_lt_0.2 | 4 / PIM 1.0 / 三 1.0 | 22 / PIM 0.7273 / 三 0.7273 | 26 / PIM 0.7692 / 三 0.7692 | 22 / PIM 0.1818 / 三 0.1818 |
| probe_ge_0.8 | 9 / PIM 1.0 / 三 1.0 | 13 / PIM 1.0 / 三 1.0 | 22 / PIM 1.0 / 三 1.0 | 22 / PIM 0.1364 / 三 0.1364 |
| probe_mid | 3 / PIM 1.0 / 三 1.0 | 9 / PIM 1.0 / 三 1.0 | 12 / PIM 1.0 / 三 1.0 | 11 / PIM 0.0 / 三 0.0 |
| trufor_lt_0.3 | 7 / PIM 1.0 / 三 1.0 | 28 / PIM 0.9286 / 三 0.9286 | 35 / PIM 0.9429 / 三 0.9429 | 35 / PIM 0.1143 / 三 0.0857 |
| trufor_ge_0.5 | 5 / PIM 1.0 / 三 1.0 | 10 / PIM 0.6 / 三 0.6 | 15 / PIM 0.7333 / 三 0.7333 | 15 / PIM 0.0667 / 三 0.0667 |

### 3.4 四个重点问题回答

**Q1：剩余44张是否同样存在机械调用全部三位专家？**

- 数据：完整60最终单/双/三专家 = 0/6/54；原16 = 0/0/16；剩余44 = 0/6/38。剩余44三专家率 86.4%，原16 100.0%。
- 首正式裁决前已测3专家：原16 11/16（68.8%），剩余44 20/44（45.5%），完整60 31/60（51.7%）。
- 首次 finish 已测工具数分布：原16 {1: 5, 3: 11}；剩余44 {1: 15, 3: 20, 2: 9}；完整60 {1: 20, 3: 31, 2: 9}。
- 结论：剩余44仍明显存在机械调用三位：最终三专家 38/44=86.4%（原16 100%），无单专家结案、仅 6/44 双专家；首次正式裁决前已测3位 20/44=45.5%；首次finish已测3工具 20 张。简单桶 C（清晰 Fake、高 PROBE、低 TruFor、无高响应候选，n=9）最终三专家 9/9、PIM 9/9；强候选桶 A 双专家仅 4/10、三专家 6/10。 结合 §14.148：C 提示/状态块 remaining-unused、finish 解释成本、PIM untried 必须决定/解释、LAST CHECK candidate_exclusion 推动是机械三位主因（本批仍观察到本可2位结束的强TruFor/清晰真图样本多被补调PIM）。

**Q2：简单样本能否在证据充分时自主结束调查？**

- 简单/清晰证据桶：B（PROBE<.2 & TruFor<.3 无高响应候选）共 9 张，最终调用分布 {'2': 2, '3': 7}，PIM 7/9；C（PROBE≥.8 & TruFor<.3 无高响应候选）共 11 张，调用分布 {'3': 11}，PIM 11/11。
- 剩余44单/双专家结案样本：['genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'autosplice__41587__authentic', 'autosplice__63067__authentic', 'columbia__canonxt_kodakdcs330_sub_11__edited', 'columbia__canong3_kodakdcs330_sub_18__edited', 'columbia__canong3_kodakdcs330_sub_04__edited']；完整60单/双专家样本：无 / ['genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'autosplice__41587__authentic', 'autosplice__63067__authentic', 'columbia__canonxt_kodakdcs330_sub_11__edited', 'columbia__canong3_kodakdcs330_sub_18__edited', 'columbia__canong3_kodakdcs330_sub_04__edited']。
- 结论：简单样本大多不能证据充分即自主结束。剩余44仅 6 张双专家结案（genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95, autosplice__41587__authentic, autosplice__63067__authentic, columbia__canonxt_kodakdcs330_sub_11__edited, columbia__canong3_kodakdcs330_sub_18__edited, columbia__canong3_kodakdcs330_sub_04__edited），0 张单专家；其中 A 强候选桶双专家 4/10、B 清晰Real低TruFor桶 2/8，而 C 清晰Fake高PROBE低TruFor桶 0/9 双专家、9/9 仍三专家且 PIM 9/9；E 高响应低可靠桶 11/11 三专家。虽然强TruFor（4/10）与部分清晰Real（2/8）可2专家结束，但整体仍普遍补满三位/依赖LAST CHECK补齐。

**Q3：原16张的高 PIM 调用率在多大程度上与样本难度有关？**

- 同提示/同版本下：原16 PIM 16/16=100.0%；剩余44 PIM 38/44=86.4%；完整60 54/60=90.0%；main基线 PIM 8/60=13.3%。
- 难度分层 PIM 率（剩余44/完整60）：edited 0.7/0.8333；unedited 0.9118/0.9286；strong_trufor 0.6/0.75；probe_lt_0.2 0.7273/0.7692；trufor_lt_0.3 0.9286/0.9429。
- 结论：原16的高 PIM 率（100%）只有很小部分与难度/样本构成有关，主要是提示/状态/LAST CHECK 机械推动。证据：①剩余44在同样简单/无强候选层 PIM 率更高——unedited 91.2% vs edited 70%、no_strong 94.1% vs strong 60%、trufor<.3 92.9% vs trufor≥.5 60%、PROBE≥.8/中间 100%；②原16富集的强候选层（37.5% vs 22.7%）反而在剩余44中 PIM 率最低（60%），且旧16强候选 6/6 全调 PIM 与剩余44 4/10 跳过 PIM 不同，说明16的 PIM 全调并非因强候选必须复核，而是提示/状态/LAST CHECK 压力下更彻底的机械补齐；③高响应低可靠层两批均 100% PIM，符合策略3可复核，但仅占16张中5张，不能解释其余简单样本也调 PIM。

**Q4：相比正式 main，双调查目标及阶段分离是否带来了实际判断收益？**

- 完整60对比（dual − main）：总体正确 48 vs 53（acc 80.0% vs 88.3%，Δ=-5）；Balanced Accuracy 0.7847 vs 0.8681（Δ=-0.0834）；真图FP 3 vs 2；总体弃权 7 vs 4。
- 局部：Tampered 检出 11/18 vs 12/18；未编辑局部FP 6/42 vs 3/42；编辑/未编辑局部弃权 3/18、14/42 vs 1/18、9/42；both 31/60 vs 40/60；IoU 0.4074/0.3554 vs 0.4578/0.4079。
- 配对 McNemar：overall p=0.0625（main-only 5 / dual-only 0）；local p=0.09314（16/7）；both p=0.07835（15/6）。
- 成本：专家调用均值 2.9 vs 2.05；模型轮次均值 6.833 vs 4.867；端到端均值 209.2s vs 117s；PIM 90.0% vs 13.3%；三专家 90.0% vs 11.7%。
- 结论：**没有带来实际判断收益，反而在完整60上总体/局部/定位/成本/稳定性均退化**：总体 correct 48 vs 53（-5）、BA -0.0834、局部 correct 33 vs 42（-9）、both 31 vs 40（-9）、IoU -0.0525、未编辑局部FP +3、局部弃权 +7、格式重试/截断各 +10、3例 verdict 校验失败/synthesis 跳过 vs 0；配对 McNemar 方向一致但 p 均>0.05（样本60有限），净改善 7 vs 净退化 18。改善案例（55762 edited、024 original、045 edited、081 original 等）不足以抵消多数退化。

## 4. 成本与稳定性明细（完整60 dual）

- 阶段轮次：{'investigation': 262, 'verdict': 148, 'review': 82, 'review_verdict': 56, 'review_investigation': 26, 'formal_verdict_context': 92, 'forced_conclusion': 0}（均值 {'investigation': 4.367, 'verdict': 2.467, 'review': 1.367, 'review_verdict': 0.933, 'review_investigation': 0.433, 'formal_verdict_context': 1.533, 'forced_conclusion': 0.0}）；专家调用 174（均值 2.9），调用分布 {3: 54, 2: 6}；模型轮次 410（均值 6.833）。
- 耗时：调查 sum=11833.32s mean=197.2219s p95=300.0663s；端到端 sum=12552.41s mean=209.2069s p95=310.8139s；synthesis mean=11.8755s。
- Token：input=8621115（mean 143685.2），generated=209578（mean 3493.0）；峰值显存 max=31.86GB。
- 稳定性：格式重试 19（样本 [{'sample_id': 'genimage__SD15__836_sdv5_00039__q95', 'count': 1}, {'sample_id': 'mnw__Real__DIV2K_valid_HR__0824__q95', 'count': 1}, {'sample_id': 'autosplice__44747__edited', 'count': 1}, {'sample_id': 'eb_gen_026_bird__original', 'count': 1}, {'sample_id': 'genimage__Wukong__425_wukong_image188__q95', 'count': 1}, {'sample_id': 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'count': 1}, {'sample_id': 'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95', 'count': 1}, {'sample_id': 'genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95', 'count': 1}, {'sample_id': 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95', 'count': 2}, {'sample_id': 'autosplice__67476__authentic', 'count': 1}, {'sample_id': 'autosplice__63067__authentic', 'count': 1}, {'sample_id': 'columbia__canong3_kodakdcs330_sub_18__edited', 'count': 1}, {'sample_id': 'columbia__canong3_kodakdcs330_sub_04__edited', 'count': 1}, {'sample_id': 'columbia__canong3_kodakdcs330_sub_13__authentic', 'count': 1}, {'sample_id': 'columbia__canong3_canonxt_sub_15__authentic', 'count': 1}, {'sample_id': 'eb_gen_045_letter_style_outdoor__edited', 'count': 1}, {'sample_id': 'eb_gen_016_letter_style_real__original', 'count': 1}, {'sample_id': 'eb_gen_110_gecko__original', 'count': 1}]），截断 19，协议违规 0，预算耗尽 []，verdict 校验失败 ['columbia__canonxt_kodakdcs330_sub_19__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'eb_gen_016_letter_style_real__original']（3例均为 Uncertain/Tampered 组合：columbia sub19 edited、Glide 00035、016 original），synthesis 完成 57/60，冻结字段保持 60/60，证据链保持 60/60，状态一致 60/60。
- 快照节点汇总：{'initial': 60, 'expert_call_before': 176, 'expert_call_after': 176, 'finish_investigation': 86, 'finish_investigation_phase_switch': 86, 'formal_verdict': 138, 'last_check_feedback': 68, 'last_check_return_to_investigation': 26, 'forced_conclusion_phase_switch': 0, 'final_closure': 60}。

## 5. 重点案例

共生成 15 个案例（改善/退化、剩余44早停或简单桶代表），完整原始输出与关键专家证据见 `analysis/cases.md`/`analysis/cases.json`：

- `autosplice__55762__edited`（AutoSplice，真值 Fake/Tampered，old16_14147）：main Fake/Not tampered → dual Fake/Tampered；order=['probe', 'trufor', 'pim']，simple=E_high_response_low_reliability_candidate。
- `eb_gen_024_cat__original`（EditBench，真值 Fake/Not tampered，old16_14147）：main Fake/Uncertain → dual Fake/Not tampered；order=['probe', 'trufor', 'pim']，simple=A_strong_trufor_candidate。
- `mnw__Real__DIV2K_valid_HR__0857__q95`（MNW，真值 Real/Not tampered，rest44_14149）：main Fake/Tampered → dual Uncertain/Not tampered；order=['probe', 'trufor', 'pim']，simple=E_high_response_low_reliability_candidate。
- `columbia__canonxt_kodakdcs330_sub_19__authentic`（Columbia，真值 Real/Not tampered，rest44_14149）：main Real/Uncertain → dual Real/Not tampered；order=['probe', 'trufor', 'pim']，simple=F_other_ambiguous_evidence。
- `autosplice__67476__edited`（AutoSplice，真值 Fake/Tampered，old16_14147）：main Fake/Tampered → dual Fake/Uncertain；order=['probe', 'trufor', 'pim']，simple=E_high_response_low_reliability_candidate。
- `columbia__canonxt_kodakdcs330_sub_19__edited`（Columbia，真值 Fake/Tampered，old16_14147）：main Fake/Tampered → dual Uncertain/Tampered；order=['trufor', 'probe', 'pim']，simple=A_strong_trufor_candidate。
- `eb_gen_026_bird__original`（EditBench，真值 Fake/Not tampered，old16_14147）：main Fake/Not tampered → dual Fake/Uncertain；order=['probe', 'trufor', 'pim']，simple=A_strong_trufor_candidate。
- `genimage__Wukong__425_wukong_image188__q95`（GenImage，真值 Fake/Not tampered，rest44_14149）：main Fake/Not tampered → dual Fake/Uncertain；order=['probe', 'trufor', 'pim']，simple=C_clear_fake_high_probe_low_trufor_no_high_candidate。
- `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`（GenImage，真值 Real/Not tampered，rest44_14149）：main Real/Uncertain → dual Fake/Tampered；order=['probe', 'trufor']，simple=A_strong_trufor_candidate。
- `autosplice__41587__authentic`（AutoSplice，真值 Real/Not tampered，rest44_14149）：main Real/Not tampered → dual Real/Not tampered；order=['probe', 'trufor']，simple=B_clear_real_low_trufor_no_high_candidate。
- `autosplice__63067__authentic`（AutoSplice，真值 Real/Not tampered，rest44_14149）：main Real/Not tampered → dual Uncertain/Uncertain；order=['probe', 'trufor']，simple=B_clear_real_low_trufor_no_high_candidate。
- `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`（GenImage，真值 Real/Not tampered，rest44_14149）：main Real/Not tampered → dual Real/Not tampered；order=['probe', 'trufor', 'pim']，simple=B_clear_real_low_trufor_no_high_candidate。
- `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`（GenImage，真值 Fake/Not tampered，rest44_14149）：main Uncertain/Uncertain → dual Uncertain/Tampered；order=['probe', 'trufor', 'pim']，simple=D_intermediate_probe_low_trufor_no_high_candidate。
- `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95`（GenImage，真值 Real/Not tampered，rest44_14149）：main Real/Not tampered → dual Real/Not tampered；order=['probe', 'trufor', 'pim']，simple=E_high_response_low_reliability_candidate。
- `genimage__ADM__161_adm_85__q95`（GenImage，真值 Fake/Not tampered，rest44_14149）：main Fake/Uncertain → dual Fake/Uncertain；order=['probe', 'trufor', 'pim']，simple=F_other_ambiguous_evidence。

## 6. 结论与交付

- 本轮完成剩余44张两批运行（batch1/batch2各22张，0 failures），并与原16合并为完整60图；配置/提示哈希与 §14.147 核验一致，模型/缓存/环境记录见 `run_provenance.json`。
- 完整60 dual vs §14.141 main 的实际判断收益见第 2/3 节：总体判对 48 vs 53、BA 0.7847 vs 0.8681、局部 Tampered 11 vs 12、both 31 vs 40、IoU 0.3554 vs 0.4079；成本与稳定性见第 4 节。
- 交付：`sft_data/deep_dual_investigation_14149_20261219/`（samples_batch1/2、samples_44、runs/batch1+batch2 的 records/traces/run.logs/run_meta/prompt产物、combined_60/records_60、analysis/9个报告/表格/案例文件）与 `scripts/run_dual_rest44_14149.py`/`scripts/analyze_deep_dual_14149.py`/`scripts/analyze_deep_dual_14149_report.py`。
- 本轮不修改运行时策略/控制器/提示词，不训练、不合并 main；已完成并停止等待审核。
