# §14.201 benchmark2000 H 组裸 Qwen3-VL-8B-Instruct 单轮对照评测报告（八组统一分析）

- 生成时间：2026-12-29T17:35:10+08:00
- 数据：冻结 `dataset/benchmark2000_v1/` 正式2000张（100批×20；R800/G400/T650/E150；候补200排除）；H与A–G按sample_id对齐；A–G复用既有正式结果，未重跑。
- 起点/基线：分支 `codex/benchmark2000-inventory`，H评测起始提交 `aa168494`（运行时 `ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e` 未改，Base未改，main未合并）；外部 `external_eval/` 未触碰。
- H模型/配置：`Qwen/Qwen3-VL-8B-Instruct` revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，Base无LoRA，BF16 greedy、seed=0、Thinking关闭，vLLM 0.35.0 `/root/autodl-tmp/vllm_env_14164/bin/vllm`，concurrency=4、Prefix Cache、batch-invariant、max_model_len=65536、max_new_tokens=2048；原图处理/聊天模板与G一致（模板sha16 `3636d0f0bd6bef02`，具体见config快照）。
- H固定提示版本 `h_bare_qwen3vl_zh_v1_20261229`，sha256 `fb9d7ef8b033e3436bc336ad0dcd0d867353a45d2bd39bae6cfce09ad20f083a`（原文 `config/prompt.txt`），全程未改；单轮直接问答：仅1张原图+固定任务，无系统提示/历史/专家/工具/证据/LAST CHECK/纠正/synthesis；每图一次生成，不做纠错重试。
- H解析/formal协议（预先冻结于 `config/protocol_h.json`）：允许剥离外围空白和单层代码围栏；严格JSON对象、三字段类型/标签校验；不从report猜标签；不改写标签；标签冲突规则=`local==Tampered 且 verdict!=Fake`；formal SYSTEM_FAILURE=推理失败/截断/格式失败/缺字段或非法字段/标签冲突；raw保留可解析合法字段值；逐字段可解析率与有效覆盖率另报；定位指标N/A（不要求bbox/热图/坐标/mask）。

## 1. H 组总体结果（2000分母；raw与formal并排）

| 口径 | Acc | Macro-F1 | Balanced Acc | Real P/R/F1 | Fake P/R/F1 | Real TP/FP | Fake TP/FN | Uncertain | SYSTEM_FAILURE | Coverage | valid-answer Acc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| formal | 0.5460 | 0.5271 | 0.6141 | 0.4734/0.9550/0.6330 | 0.9162/0.2733/0.4211 | 764/30 | 328/850 | 28 | 0 | 0.9860 | 0.5538 |
| raw | 0.5460 | 0.5271 | 0.6141 | 0.4734/0.9550/0.6330 | 0.9162/0.2733/0.4211 | 764/30 | 328/850 | 28 | 0 | 0.9860 | 0.5538 |

H formal混淆矩阵：truth Real → pred Real/Fake/Uncertain/SF = 764/30/6/0；truth Fake → Real/Fake/Uncertain/SF = 850/328/22/0。
- H解析状态：{'ok': 2000}；失败类型：{'None': 2000}；字段可解析率 verdict/local/report={'verdict': 1.0, 'local': 1.0, 'report': 1.0}；有效覆盖率(accepted/2000)=1.0；标签冲突=0；截断=0；推理失败=0。
- 与A–G不同，H没有工具/证据ID/坐标要求，缺失bbox/坐标不计错；定位指标N/A。

## 2. H 组局部结果

| 口径 | TP/FP/FN/TN | Precision | Recall | F1 | 局部弃权 | 局部SF | 局部Accuracy | FN(显式/弃权/SF) |
|---|---|---|---|---|---|---|---|---|
| formal | 142/216/658/962 | 0.3966 | 0.1775 | 0.2453 | 28 | 0 | 0.5520 | 652/6/0 |
| raw | 142/216/658/962 | 0.3966 | 0.1775 | 0.2453 | — | — | 0.5520 | 652/6/0 |

- 总体与局部同时正确率：906/2000 = 0.4530；总体对局部错/弃权=186，总体错/弃权局部对=198，总体对局部错(显式错误)=186，总体错局部对=198。
- 标签冲突（local=Tampered且verdict!=Fake）共 0 条，原文见 `analysis/h_conflicts.json`；全部按formal协议记SYSTEM_FAILURE，原始字段保留。

## 3. 分层分析

### 模块 (H formal overall Acc / local F1)
| stratum | H overall Acc | H local F1 |
|---|---|---|
| M1_whole_400 | 0.6525 | — |
| M3_cross_1000 | 0.5260 | 0.2164 |
| M2_local_600 | 0.5083 | 0.3288 |

### 真值组 R/G/T/E (H formal overall Acc / local F1)
| stratum | H overall Acc | H local F1 |
|---|---|---|
| R | 0.9550 | — |
| G | 0.4650 | — |
| E | 0.3667 | 0.5366 |
| T | 0.1338 | 0.2361 |

### 18数据集（H vs F/G overall Acc；H vs B/D/E/G local F1）

| dataset | n | H Acc | F Acc | G Acc | D Acc | E Acc | H local F1 | B local F1 | G local F1 | D local F1 | E local F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | 120 | 0.5167 | 0.5250 | 0.4917 | 0.4917 | 0.3833 | 0.0938 | 0.2308 | 0.1867 | 0.2532 | 0.3261 |
| AIGI-Bench | 90 | 0.6556 | 0.8778 | 0.8889 | 0.8444 | 0.7889 | — | — | — | — | — |
| CASIA | 83 | 0.5301 | 0.5904 | 0.6988 | 0.7108 | 0.6747 | 0.4000 | 0.7640 | 0.6582 | 0.6905 | 0.6966 |
| COVERAGE | 66 | 0.4091 | 0.5606 | 0.4848 | 0.5606 | 0.5758 | — | 0.5357 | 0.3529 | 0.4528 | 0.5574 |
| Chameleon | 172 | 0.5349 | 0.8081 | 0.7733 | 0.7442 | 0.7151 | — | — | — | — | — |
| CoCoGlide | 178 | 0.4831 | 0.6348 | 0.5562 | 0.6180 | 0.5955 | 0.1154 | 0.4094 | 0.3103 | 0.3193 | 0.5488 |
| Columbia | 39 | 0.7692 | 0.8205 | 0.8462 | 0.9487 | 0.8974 | 0.6000 | 0.9655 | 0.8889 | 0.9655 | 0.9655 |
| DocTamper | 30 | 0.1000 | 0.1000 | 0.1000 | 0.2667 | 0.4000 | 0.1818 | 0.4211 | 0.1250 | 0.4211 | 0.5714 |
| EditBench | 56 | 0.5893 | 0.8929 | 0.8214 | 0.8750 | 0.8750 | 0.7416 | 0.5067 | 0.5263 | 0.4865 | 0.7957 |
| FFHQ-FM-Diffusion | 20 | 0.0000 | 0.1000 | 0.1500 | 0.2000 | 0.4000 | — | 0.2609 | 0.2609 | 0.2609 | 0.5714 |
| FFHQ-FM-GAN | 110 | 0.5273 | 0.5909 | 0.6182 | 0.6273 | 0.5636 | 0.0000 | 0.4412 | 0.3636 | 0.4179 | 0.5319 |
| FakeFlickr | 244 | 0.3525 | 0.7254 | 0.6926 | 0.6598 | 0.7131 | 0.3053 | 0.1371 | 0.1778 | 0.0947 | 0.5098 |
| GenImage | 47 | 0.5106 | 0.8511 | 0.8085 | 0.7660 | 0.7660 | — | — | — | — | — |
| IMD2020 | 132 | 0.8333 | 0.7424 | 0.8258 | 0.7879 | 0.6212 | 0.7843 | 0.7115 | 0.8400 | 0.7551 | 0.6481 |
| Korus | 142 | 0.4085 | 0.4366 | 0.4437 | 0.4718 | 0.5211 | 0.1600 | 0.3717 | 0.2804 | 0.3119 | 0.4800 |
| OpenForensics | 100 | 0.1000 | 0.6300 | 0.6100 | 0.7700 | 0.7000 | 0.0217 | 0.8848 | 0.7310 | 0.8642 | 0.8176 |
| Synthbuster/RAISE-1k | 120 | 0.7000 | 0.9667 | 0.9417 | 0.9167 | 0.8917 | — | — | — | — | — |
| WildRF | 251 | 0.9004 | 0.9323 | 0.9124 | 0.9044 | 0.8008 | — | — | — | — | — |

### 六种视觉内容（H vs F/G overall Acc；local F1）

| content | n | H Acc | F Acc | G Acc | H local F1 | G local F1 |
|---|---|---|---|---|---|---|
| activity_sports_news_complex | 335 | 0.5761 | 0.7194 | 0.7343 | 0.4143 | 0.5100 |
| architecture_city_transport | 336 | 0.5476 | 0.7173 | 0.6905 | 0.1497 | 0.2466 |
| document_text | 218 | 0.4862 | 0.5183 | 0.4908 | 0.2055 | 0.1905 |
| nature_animals_plants | 332 | 0.6506 | 0.7982 | 0.7741 | 0.3040 | 0.3607 |
| person_face | 468 | 0.4808 | 0.6944 | 0.7051 | 0.1141 | 0.5123 |
| products_food_indoor | 311 | 0.5402 | 0.7621 | 0.7203 | 0.2716 | 0.4198 |

### 年代/编辑方式/生成器/掩码面积/历史未见（H关键指标，完整八组见 metrics_by_breakdown.csv）

| dim | stratum | n | H overall Acc | H MacroF1 | H local F1 | H overall abstain | H overall SF |
|---|---|---|---|---|---|---|---|
| era_bin | 2000-2009 | 122 | 0.6066 | 0.5716 | 0.4471 | 1 | 0 |
| era_bin | 2010-2016 | 208 | 0.4087 | 0.3356 | 0.1151 | 0 | 0 |
| era_bin | 2017-2021 | 232 | 0.5172 | 0.5040 | 0.4227 | 0 | 0 |
| era_bin | 2022-2023 | 561 | 0.5134 | 0.4752 | 0.2633 | 14 | 0 |
| era_bin | 2024-2026 | 877 | 0.5986 | 0.5938 | 0.1520 | 13 | 0 |
| edit_method | copy_move | 66 | 0.0303 | 0.0588 | 0.0588 | 0 | 0 |
| edit_method | diffusion_face_edit | 20 | 0.0000 | — | — | 0 | 0 |
| edit_method | document_text_tampering | 30 | 0.1000 | 0.1818 | 0.1818 | 5 | 0 |
| edit_method | face_manipulation | 91 | 0.0110 | 0.0217 | 0.0217 | 0 | 0 |
| edit_method | flux_1_dev+flux_fill | 24 | 0.1667 | 0.2857 | 0.2857 | 0 | 0 |
| edit_method | flux_1_dev+sdxl_inpaint | 24 | 0.2500 | 0.4000 | 0.4000 | 0 | 0 |
| edit_method | flux_fill | 30 | 0.0000 | — | — | 0 | 0 |
| edit_method | full_generation | 360 | 0.4972 | 0.6642 | — | 16 | 0 |
| edit_method | gan_face_attribute_edit | 50 | 0.0000 | — | — | 0 | 0 |
| edit_method | glide_inpainting | 96 | 0.0625 | 0.1176 | 0.1176 | 1 | 0 |
| edit_method | gpt_image_document_edit | 60 | 0.0500 | 0.0952 | 0.0952 | 0 | 0 |
| edit_method | imagen_editor_inpaint | 56 | 0.5893 | 0.7416 | 0.7416 | 0 | 0 |
| edit_method | none | 840 | 0.9179 | 0.5693 | — | 6 | 0 |
| edit_method | realistic_tampering | 92 | 0.0870 | 0.1600 | 0.1600 | 0 | 0 |
| edit_method | sd_3_5_large+flux_fill | 23 | 0.2609 | 0.4138 | 0.4138 | 0 | 0 |
| edit_method | sd_3_5_large+sdxl_inpaint | 23 | 0.2609 | 0.4138 | 0.4138 | 0 | 0 |
| edit_method | sdxl_inpaint | 30 | 0.2333 | 0.3784 | 0.3784 | 0 | 0 |
| edit_method | splicing | 39 | 0.4359 | 0.6071 | 0.6071 | 0 | 0 |
| edit_method | web_image_tampering | 46 | 0.8696 | 0.9302 | 0.9302 | 0 | 0 |
| generator | 4-camera real | 39 | 0.7692 | 0.7210 | 0.6000 | 1 | 0 |
| generator | ADM | 5 | 0.2000 | 0.3333 | — | 0 | 0 |
| generator | BigGAN | 6 | 0.0000 | — | — | 1 | 0 |
| generator | COCO val2017 real | 82 | 0.9756 | 0.9877 | — | 0 | 0 |
| generator | DALLE-3 | 14 | 0.9286 | 0.9630 | — | 1 | 0 |
| generator | Diffusion face edit | 20 | 0.0000 | — | — | 0 | 0 |
| generator | FFHQ real face | 60 | 0.9667 | 0.9831 | — | 0 | 0 |
| generator | FLUX1-dev | 9 | 0.5556 | 0.7143 | — | 0 | 0 |
| generator | Flickr real | 50 | 1.0000 | 1.0000 | — | 0 | 0 |
| generator | GAN face attribute manipulation | 50 | 0.0000 | — | — | 0 | 0 |
| generator | GLIDE | 110 | 0.0636 | 0.1197 | 0.1165 | 5 | 0 |
| generator | Glide | 1 | 0.0000 | — | — | 0 | 0 |
| generator | ImageNet/Real | 19 | 0.9474 | 0.9730 | — | 1 | 0 |
| generator | Imagen Editor (Google) | 56 | 0.5893 | 0.7416 | 0.7416 | 0 | 0 |
| generator | Midjourney | 16 | 0.1875 | 0.3158 | — | 0 | 0 |
| generator | RAISE camera | 70 | 0.9857 | 0.9928 | — | 1 | 0 |
| generator | SD14 | 2 | 0.5000 | 0.6667 | — | 0 | 0 |
| generator | SD15 | 2 | 0.0000 | — | — | 0 | 0 |
| generator | VQDM | 5 | 0.4000 | 0.5714 | — | 1 | 0 |
| generator | Wukong | 4 | 0.2500 | 0.4000 | — | 0 | 0 |
| generator | camera Canon_60D | 36 | 0.3889 | 0.3377 | 0.1538 | 0 | 0 |
| generator | camera Nikon_D7000 | 35 | 0.4000 | 0.3201 | 0.0870 | 0 | 0 |
| generator | camera Nikon_D90 | 35 | 0.4000 | 0.3467 | 0.1600 | 0 | 0 |
| generator | camera Sony_A57 | 36 | 0.4444 | 0.3980 | 0.2308 | 0 | 0 |
| generator | camera/real | 149 | 0.4765 | 0.4239 | 0.2500 | 0 | 0 |
| generator | dalle2 | 6 | 0.1667 | 0.2857 | — | 0 | 0 |
| generator | dalle3 | 6 | 0.8333 | 0.9091 | — | 0 | 0 |
| generator | firefly | 6 | 0.1667 | 0.2857 | — | 0 | 0 |
| generator | flux_1_dev | 68 | 0.1912 | 0.3210 | 0.3279 | 0 | 0 |
| generator | glide | 5 | 0.0000 | — | — | 3 | 0 |
| generator | midjourney-v5 | 6 | 0.1667 | 0.2857 | — | 0 | 0 |
| generator | openai-gpt-image-2 | 60 | 0.0500 | 0.0952 | 0.0952 | 0 | 0 |
| generator | real | 110 | 0.9364 | 0.9671 | — | 3 | 0 |
| generator | real/synthetic face (OpenForensics) | 100 | 0.1000 | 0.0942 | 0.0217 | 0 | 0 |
| generator | real_photo_base | 60 | 0.1167 | 0.2090 | 0.2090 | 0 | 0 |
| generator | sd_3_5_large | 66 | 0.2424 | 0.3902 | 0.3871 | 0 | 0 |
| generator | social_media_real | 121 | 0.9587 | 0.9789 | — | 0 | 0 |
| generator | source_document | 60 | 0.9833 | 0.9916 | — | 0 | 0 |
| generator | stable-diffusion-1-3 | 4 | 0.0000 | — | — | 0 | 0 |
| generator | stable-diffusion-1-4 | 4 | 0.0000 | — | — | 0 | 0 |
| generator | stable-diffusion-2 | 6 | 0.1667 | 0.2857 | — | 1 | 0 |
| generator | stable-diffusion-xl | 7 | 0.8571 | 0.9231 | — | 0 | 0 |
| generator | unknown | 232 | 0.5905 | 0.7425 | — | 5 | 0 |
| generator | unknown_document_tamper | 30 | 0.1000 | 0.1818 | 0.1818 | 5 | 0 |
| generator | web real image | 86 | 0.8140 | 0.8974 | — | 0 | 0 |
| generator | web tampered image | 46 | 0.8696 | 0.9302 | 0.9302 | 0 | 0 |
| mask_area_bin | large_gt_15pct | 238 | 0.2773 | 0.4342 | 0.4342 | 1 | 0 |
| mask_area_bin | medium_2_15pct | 403 | 0.1315 | 0.2325 | 0.2325 | 2 | 0 |
| mask_area_bin | small_lt_2pct | 145 | 0.1172 | 0.2099 | 0.2099 | 3 | 0 |
| mask_area_bin | weak_or_none | 1214 | 0.7875 | 0.7335 | 0.0508 | 22 | 0 |
| history_seen_unseen | seen | 832 | 0.4002 | 0.3802 | 0.2479 | 9 | 0 |
| history_seen_unseen | unseen | 1168 | 0.6498 | 0.6337 | 0.2423 | 19 | 0 |

## 4. 配对比较（统一方向：baseline=H，control∈对照；Δ=control−H，正=对照更好）

### 总体（H vs A/F/G/D/E）

| 对照 | n | H Acc | 对照 Acc | Δpp | H错对照对 | H对对照错 | 净挽回 | 弃权H→对照 | SF H→对照 | McNemar p | paired bootstrap 95%CI(Δpp) | F1 H→对照 (ΔF1, CI) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 2000 | 0.5460 | 0.6620 | 11.6 | 342 | 110 | 232 | 28→0 | 0→0 | 0.0 | [9.65, 13.55] | 0.4211→0.6172 (0.1962, [16.37, 23.2]) |
| F_fast | 2000 | 0.5460 | 0.7110 | 16.5 | 441 | 111 | 330 | 28→73 | 0→2 | 0.0 | [14.35, 18.75] | 0.4211→0.7120 (0.2909, [25.99, 32.52]) |
| G_auto_deep | 2000 | 0.5460 | 0.6980 | 15.2 | 430 | 126 | 304 | 28→77 | 0→37 | 0.0 | [13.0, 17.4] | 0.4211→0.7159 (0.2948, [26.26, 32.6]) |
| D_fixed_dual | 2000 | 0.5460 | 0.7090 | 16.3 | 477 | 151 | 326 | 28→64 | 0→45 | 0.0 | [13.95, 18.7] | 0.4211→0.7282 (0.3071, [27.48, 34.12]) |
| E_fixed_triple | 2000 | 0.5460 | 0.6750 | 12.9 | 547 | 289 | 258 | 28→57 | 0→128 | 0.0 | [10.25, 15.75] | 0.4211→0.7430 (0.3219, [29.18, 35.58]) |

### 局部（H vs B/G/D/E）

| 对照 | n | H Acc | 对照 Acc | Δpp | H错对照对 | H对对照错 | 净挽回 | 弃权H→对照 | SF H→对照 | McNemar p | paired bootstrap 95%CI(Δpp) | F1 H→对照 (ΔF1, CI) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B_trufor | 2000 | 0.5520 | 0.6810 | 12.9 | 420 | 162 | 258 | 28→0 | 0→0 | 0.0 | [10.65, 15.25] | 0.2453→0.4727 (0.2275, [18.43, 26.8]) |
| G_auto_deep | 2000 | 0.5520 | 0.5015 | -5.05 | 243 | 344 | -101 | 28→479 | 0→37 | 3.5e-05 | [-7.4, -2.8] | 0.2453→0.4080 (0.1627, [12.18, 20.12]) |
| D_fixed_dual | 2000 | 0.5520 | 0.6175 | 6.55 | 357 | 226 | 131 | 28→146 | 0→45 | 0.0 | [4.2, 8.85] | 0.2453→0.4450 (0.1998, [15.23, 24.14]) |
| E_fixed_triple | 2000 | 0.5520 | 0.4820 | -7.0 | 368 | 508 | -140 | 28→308 | 0→128 | 3e-06 | [-9.85, -4.15] | 0.2453→0.5148 (0.2696, [23.21, 31.1]) |

- 统计方向与定义：`H_wrong_control_correct_n` = H错/弃权/SF而对照正确（对照挽回），`H_correct_control_wrong_n` = H正确而对照错/弃权/SF（对照引入错误）；净挽回=对照正确数−H正确数；McNemar为配对准确率精确双侧检验；bootstrap为配对1000/2000次重采样95%CI；raw对照值见paired_comparison.csv。}

## 5. 成本与协议差异

| 组 | 后端/模式 | 单图均值s | 单图中位/P90/P95 s | batch wall均值s | 吞吐图/h | token in/out均值 | 峰值显存GB | 专家调用均值 | 真实LLM轮次均值 | synthesis均值s |
|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 1/single_expert_A | 0.156 | 0.147/0.314/0.321 | 3.49 | 20648.06 | —/— | 2.59 | 1.00 | 0.00 | — |
| B_trufor | 1/single_expert_B | 0.816 | 0.815/0.947/0.975 | 16.33 | 4409.19 | —/— | 7.25 | 1.00 | 0.00 | — |
| C_pim | 1/single_expert_C | 0.169 | 0.142/0.283/0.307 | 4.32 | 16655.06 | —/— | 1.64 | 1.00 | 0.00 | — |
| F_fast | 6/fast_autonomous_A3 | 79.323 | 82.608/117.549/126.922 | 297.82 | 241.76 | 31865.0/551.6 | 41.41 | 1.67 | 3.37 | — |
| G_auto_deep | 4/deep_autonomous_B2 | 139.236 | 124.547/213.787/247.556 | 775.03 | 92.90 | 80097.6/1648.5 | 47.94 | 2.19 | 4.48 | 16.531 |
| D_fixed_dual | 4/fixed_dual_deep_B2 | 87.422 | 87.293/117.695/134.942 | 476.86 | 150.99 | 38204.5/946.5 | 38.49 | 2.00 | 1.85 | 15.586 |
| E_fixed_triple | 4/fixed_triple_deep_B2 | 124.287 | 110.536/203.703/252.184 | 694.30 | 103.70 | 54761.0/1194.5 | 38.49 | 3.00 | 1.87 | 18.991 |
| H_qwen | 4/bare_qwen_single_turn_no_tools | 3.449 | 3.358/4.353/4.608 | 18.36 | 3920.47 | 1223.1/60.7 | 37.37 | 0.00 | 1.00 | 0.000 |

- 协议/成本不可完全归因说明：H为单轮纯问答（无system/history/tools/evidence/LAST CHECK/correction/synthesis）；G为vLLM c4多轮自主深判（system prompt+工具+证据+校验+synthesis）；F为shared_batch c6（非vLLM后端）自主快判；D/E为固定专家注入深判。H vs F/G/D/E 的差异包含任务、提示、轮次、工具/证据策略与后端差异，不能将全部差值直接归因给专家证据。H与G均使用vLLM 0.35.0 c4 Prefix Cache+batch-invariant，但任务/提示/轮次不同。

## 6. 重点研究问题回答（基于本次2000自动统计，非人工审核）

1. **裸Qwen是否具备真假识别能力**：具备有限能力但明显不均衡。H formal总体Acc=0.5460、Macro-F1=0.5271、BalancedAcc=0.6141；Real P/R/F1=0.4734/0.9550/0.6330，Fake P/R/F1=0.9162/0.2733/0.4211；Uncertain=28、SF=0、valid-answer Acc=0.5538。局部TP/FP/FN/TN=142/216/658/962，局部F1=0.2453、Recall=0.1775，局部弃权=28。可见裸模型对真实类偏保守，对局部篡改识别较弱；定位N/A。
2. **F/G相对裸模型提升多少**：总体——F_fast: H=0.5460 → 对照=0.7110 Δ(对照−H)=16.5pp；H错对照对=441，H对对照错=111，净挽回=330；弃权28→73，SF 0→2；McNemar p=0.0，95%CI=[14.35, 18.75]；F1 H=0.4211→对照=0.7120 ΔF1=0.2909 CI=[25.99, 32.52]；G_auto_deep: H=0.5460 → 对照=0.6980 Δ(对照−H)=15.2pp；H错对照对=430，H对对照错=126，净挽回=304；弃权28→77，SF 0→37；McNemar p=0.0，95%CI=[13.0, 17.4]；F1 H=0.4211→对照=0.7159 ΔF1=0.2948 CI=[26.26, 32.6]；D_fixed_dual: H=0.5460 → 对照=0.7090 Δ(对照−H)=16.3pp；H错对照对=477，H对对照错=151，净挽回=326；弃权28→64，SF 0→45；McNemar p=0.0，95%CI=[13.95, 18.7]；F1 H=0.4211→对照=0.7282 ΔF1=0.3071 CI=[27.48, 34.12]；E_fixed_triple: H=0.5460 → 对照=0.6750 Δ(对照−H)=12.9pp；H错对照对=547，H对对照错=289，净挽回=258；弃权28→57，SF 0→128；McNemar p=0.0，95%CI=[10.25, 15.75]；F1 H=0.4211→对照=0.7430 ΔF1=0.3219 CI=[29.18, 35.58]。局部——B_trufor: H=0.5520 → 对照=0.6810 Δ(对照−H)=12.9pp；H错对照对=420，H对对照错=162，净挽回=258；弃权28→0，SF 0→0；McNemar p=0.0，95%CI=[10.65, 15.25]；F1 H=0.2453→对照=0.4727 ΔF1=0.2275 CI=[18.43, 26.8]；G_auto_deep: H=0.5520 → 对照=0.5015 Δ(对照−H)=-5.05pp；H错对照对=243，H对对照错=344，净挽回=-101；弃权28→479，SF 0→37；McNemar p=3.5e-05，95%CI=[-7.4, -2.8]；F1 H=0.2453→对照=0.4080 ΔF1=0.1627 CI=[12.18, 20.12]；D_fixed_dual: H=0.5520 → 对照=0.6175 Δ(对照−H)=6.55pp；H错对照对=357，H对对照错=226，净挽回=131；弃权28→146，SF 0→45；McNemar p=0.0，95%CI=[4.2, 8.85]；F1 H=0.2453→对照=0.4450 ΔF1=0.1998 CI=[15.23, 24.14]；E_fixed_triple: H=0.5520 → 对照=0.4820 Δ(对照−H)=-7.0pp；H错对照对=368，H对对照错=508，净挽回=-140；弃权28→308，SF 0→128；McNemar p=3e-06，95%CI=[-9.85, -4.15]；F1 H=0.2453→对照=0.5148 ΔF1=0.2696 CI=[23.21, 31.1]。总体与局部方向、显著性及弃权/SF变化均已列出，净收益并非单一数字可概括。
3. **总体与局部检测在哪些领域获益/受损**：F−H总体Top增益数据集：OpenForensics: H=0.1000→对照=0.6300 (Δ=+53.0pp)；FakeFlickr: H=0.3525→对照=0.7254 (Δ=+37.3pp)；GenImage: H=0.5106→对照=0.8511 (Δ=+34.0pp)；Top退化：IMD2020: H=0.8333→对照=0.7424 (Δ=-9.1pp)；DocTamper: H=0.1000→对照=0.1000 (Δ=+0.0pp)；AIForge-Doc-v2: H=0.5167→对照=0.5250 (Δ=+0.8pp)。G−H总体Top增益：OpenForensics: H=0.1000→对照=0.6100 (Δ=+51.0pp)；FakeFlickr: H=0.3525→对照=0.6926 (Δ=+34.0pp)；GenImage: H=0.5106→对照=0.8085 (Δ=+29.8pp)；Top退化：AIForge-Doc-v2: H=0.5167→对照=0.4917 (Δ=-2.5pp)；IMD2020: H=0.8333→对照=0.8258 (Δ=-0.8pp)；DocTamper: H=0.1000→对照=0.1000 (Δ=+0.0pp)。局部F1按数据集——B−H Top增益：OpenForensics: H=0.0217→对照=0.8848 (ΔF1=+86.3pp)；FFHQ-FM-GAN: H=0.0000→对照=0.4412 (ΔF1=+44.1pp)；Columbia: H=0.6000→对照=0.9655 (ΔF1=+36.6pp)；Top退化：IMD2020: H=0.7843→对照=0.7115 (ΔF1=-7.3pp)；FakeFlickr: H=0.3053→对照=0.1371 (ΔF1=-16.8pp)；EditBench: H=0.7416→对照=0.5067 (ΔF1=-23.5pp)。G−H Top增益：OpenForensics: H=0.0217→对照=0.7310 (ΔF1=+70.9pp)；FFHQ-FM-GAN: H=0.0000→对照=0.3636 (ΔF1=+36.4pp)；Columbia: H=0.6000→对照=0.8889 (ΔF1=+28.9pp)；Top退化：DocTamper: H=0.1818→对照=0.1250 (ΔF1=-5.7pp)；FakeFlickr: H=0.3053→对照=0.1778 (ΔF1=-12.8pp)；EditBench: H=0.7416→对照=0.5263 (ΔF1=-21.5pp)。D−H Top增益：OpenForensics: H=0.0217→对照=0.8642 (ΔF1=+84.2pp)；FFHQ-FM-GAN: H=0.0000→对照=0.4179 (ΔF1=+41.8pp)；Columbia: H=0.6000→对照=0.9655 (ΔF1=+36.6pp)；Top退化：IMD2020: H=0.7843→对照=0.7551 (ΔF1=-2.9pp)；FakeFlickr: H=0.3053→对照=0.0947 (ΔF1=-21.1pp)；EditBench: H=0.7416→对照=0.4865 (ΔF1=-25.5pp)。E−H Top增益：OpenForensics: H=0.0217→对照=0.8176 (ΔF1=+79.6pp)；FFHQ-FM-GAN: H=0.0000→对照=0.5319 (ΔF1=+53.2pp)；CoCoGlide: H=0.1154→对照=0.5488 (ΔF1=+43.3pp)；Top退化：FakeFlickr: H=0.3053→对照=0.5098 (ΔF1=+20.5pp)；EditBench: H=0.7416→对照=0.7957 (ΔF1=+5.4pp)；IMD2020: H=0.7843→对照=0.6481 (ΔF1=-13.6pp)。H最佳/最差数据集=('WildRF', 0.9004) / ('FFHQ-FM-Diffusion', 0.0)；内容域最佳/最差=('nature_animals_plants', 0.6506) / ('person_face', 0.4808)；模块=('M1_whole_400', 0.6525) / ('M2_local_600', 0.5083)。完整数据集/内容/模块/真值组八组表见第3节CSV。
4. **高质量生成 vs 隐性局部编辑**：按真值组H/F/G formal overall Acc：R H=0.9550 vs F=0.9200 vs G=0.8662；G(整图生成) H=0.4650 vs F=0.8550 vs G=0.8450；T(局部篡改) H=0.1338 vs F=0.3354 vs G=0.3769；E H=0.3667 vs F=0.8400 vs G=0.8000。局部F1（真值组T/E表中local_formal_f1）：H/T=0.2361 vs G/T=0.4778；H/E=0.5366 vs G/E=0.3425。需注意H与F/G任务/协议不同；高生成/隐性编辑的分层差异应结合第3节全表与案例。
5. **哪些情况下裸模型正确而Agent错误**：Overall H正确而对照错误/弃权/SF：F=111、G=126、D=151；局部H正确而对照错误：B=162、G=344、D=226、E=508。代表案例自动选取（`representative_cases.json/md`）含H_correct_F/G_wrong_overall、H_correct_G/E_wrong_local等；模式来自数据集/真值组/案例文本，自动统计不等同人工审核。
6. **专家加入是否减少视觉幻觉**：不能简单断言。H单轮纯视觉输出虽无工具/证据，但存在Uncertain=28、格式/SF=0及Fake漏检；F/G/D/E通过专家/校验降低部分总体与局部错误（见配对表挽回数），同时G/D/E仍存在强证据未采纳、弱证据过度采纳及合法SYSTEM_FAILURE（既有七组结果：G SF37/D SF45/E SF128；H SF=0），且出现H正确Agent错误案例。自动指标表明专家提升存在领域/任务异质性，不能称全面消除视觉幻觉；无人工标注幻觉率。
7. **深判成本增加是否有对应检测价值**：成本上H单图均值=3.449s、batch吞吐=3920.5图/h、tokens in/out均值=1223.1/60.7；G单图均值=139.236s、吞吐=92.9图/h、tokens=80097.6/1648.5；D/E/F见成本表。检测价值：G−H总体Δ=15.2pp(p=0.0)、局部Δ=-5.05pp(p=3.5e-05)；D−H总体Δ=16.3pp、E−H=12.9pp。深判成本高，收益依总体且尤其局部配对显著性与F1差判断，不是全局必然提升。
8. **哪些能力仍受专家或MLLM本身限制**：H局部F1=0.2453、Recall=0.1775、总体Uncertain/SF=28/0；专家单BASELINE：B局部F1=0.4727、G局部F1=0.4080、D=0.4450、E=0.5148；B/G/D/E局部精度/召回与合法SF见统一表，定位能力A–G已有表而H为N/A。结论：裸MLLM局部检测与定位能力明显受限；专家系统在部分域挽回总体/局部错误，但MLLM证据采纳/校验失败（E SF128、G/D SF等）与专家本身能力仍共同限制上限。

## 7. 代表性案例与原始输出

- 自动选取 11 个代表案例（类别：Counter({'H_correct_F_wrong_overall': 1, 'H_wrong_F_correct_overall': 1, 'H_correct_G_wrong_overall': 1, 'H_wrong_G_correct_overall': 1, 'H_wrong_D_correct_local': 1, 'H_correct_G_wrong_local': 1, 'H_correct_E_wrong_local': 1, 'H_abstain_but_F_correct': 1, 'hidden_local_edit_B_correct_H_wrong': 1, 'hidden_local_edit_G_correct_H_wrong': 1, 'whole_generated_H_correct': 1})），详细内容见 `analysis/representative_cases.md/json`；每条包含真值、H原报告/原输出、七组结论、专家分数/调用/报告；原图/掩码/专家maps可经H审核对照页复用原七组工作台资产查看。
- 原始模型输出全量保存：`analysis/h_raw_outputs.jsonl` 与 `h_raw_outputs.csv`（2000条）；每条记录原始文本、解析值、formal/raw标签、失败类型、tokens/耗时，逐图trace在 `batches/batchNNN/traces/<sample_id>.json`，配置/提示/协议在 `config/`。

## 8. 复现约定、边界与已知事项

- 指标定义沿用 §14.199.8修正口径：正式分母2000；Uncertain与SYSTEM_FAILURE留在分母和truth类召回；F1由未舍入P/R计算；valid-answer Acc另报；局部FN=edited−TP拆显式/弃权/SF。
- H raw口径：解析JSON对象中的合法verdict/local字段即使存在标签冲突或截断也保留于raw_overall/raw_local（否则None计入raw SF），详见 `config/protocol_h.json` 与 `H_parse_summary`。
- H定位指标N/A；不因无bbox/热图/坐标/证据ID扣分或判错。
- H与F/G/D/E差异含任务/提示/轮次/后端差异；F使用shared_batch c6非vLLM，H/G均vLLM c4但H单轮无工具无synthesis；不可将全部差异归因给专家证据。
- 自动分析/规则归因与人工审核分开标明；本轮无人工逐案标注。
- 数据披露保留：GenImage47历史旧test严格隔离来源；AIForge模板风险；候补200未计入；未按模型结果换样；未改Base、未合并main、未SFT、未运行外部模型、未触碰external_eval。
- 已知遗留：PIM缓存命中遥测KI-14199-7-01（H无专家调用不涉及）；E固定三专家合法SYSTEM_FAILURE128；G/D强证据未采纳/弱证据过度采纳/视觉冲突等既有七组局限见KNOWN_ISSUES.md/SECTION§14.200.8。
