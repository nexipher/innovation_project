# §14.203 J 组 FakeShield 外部可解释鉴伪与定位模型 2000 图正式对照报告

- 生成时间：2026-12-30T03:44:51+08:00
- 分支 `codex/benchmark2000-inventory`；起点/§14.202完成 `af124b4b`；正式 Base `ff2f5370` 未改；main `a6138164` 未改；不合并 main；不改 A–I 结果/工作台；不 SFT；不运行其他外部模型；未修改部署目录 FakeShield 源码/权重。
- 本报告统计均为自动/规则代理结果（除明确标注外），真值仅在推理后离线按 sample_id 关联；未人工改标签/提示词/参数/样本；人工视觉审核未伪造，见解释专项。

## 1. 部署环境、权重、官方代码与兼容实现核验（Stage 0）

- 运行环境：`/root/fakeshield_envs/runtime312/bin/python`（3.12.3）；torch 2.5.1+cu124 (CUDA 12.4)；DTE-FDM transformers 4.37.2；MFLM 独立 vendored transformers 4.28.0 / tokenizers 0.15.2；未使用 Python3.9 环境，未重装整套依赖。
- 权重/CLIP 哈希：23 weights + 3 CLIP = 26 文件全部通过=True（repo `zhipeixu/fakeshield-v1-22b` rev `db861d30d9dc842fde855d95170e24a7a86d5a8a`；CLIP `openai/clip-vit-large-patch14-336` rev `ce19dc912ca5cd21c8a653c79e251e808ccabcd1`）。
- 官方仓库：`https://github.com/zhipeixu/FakeShield` commit `b22717d7d524cbf617b8841d488d1edf56ceb7f3`；repo.tar.gz 与 FakeShield-main 对比 490 文件差异=0；官方 README/scripts/test.sh/model_vqa.py/eval_jsonl.py/MFLM test.py 已核对并哈希快照。
- 兼容副本 `smoke/loc`：相对官方 MFLM 仅修改/新增 ['model/llava/llava_with_region_arch.py', 'test.py'] 及 vendored transformers 版本约束；去 Gradio 导入、tokenizer 版本约束放宽到 <0.16（实际 tokenizers 0.15.2/use_fast=False）、PGN后缀无损掩码、NO_SEG提示、random.seed(0)、assert bboxes is None；`llava_with_region_arch.py` 将 `region_encoder=None` 且仅当传入非空外部 bbox 时抛错。
- **无框路径影响评估**：2000 张正式推理均传 `boxes=[]`/`bboxes=None`，在 `llava_with_region_arch.prepare_inputs_labels_for_multimodal` 中仅赋值 `mlvl_reg_features=[None for _ in range(len(input_ids))]`，**不调用 region_encoder**（其权重 43 keys 未加载属预期）；模型结构/视觉编码/投影/LLM/SAM 掩码解码路径与官方一致。DTE-FDM 官方文件未修改（fp16、llava_v1、官方 process_images）；MFLM BF16、image_size=1024、model_max_length=1536、max_tokens_new=512、num_beams=1。
- 如实披露与作者原 Docker 差异：官方建议 Python3.9/PyTorch1.13/CUDA11.6/MMCV；本轮为 Codex 已部署并 GPU 验证的 Python3.12.3/PyTorch2.5.1+cu124/transformers4.37.2(DTE)+vendored4.28.0(MFLM)，未安装完整 MMCV/MMDetection，跳过只服务外部 bbox 的 region_encoder；未证明与作者容器逐值等价，但无框正式计算路径保持官方模型权重与官方推理流程；随机种子方案额外固定/记录以保证断点可复现。

## 2. 数据冻结、匿名公平性与正式推理协议

- 冻结数据：`dataset/benchmark2000_v1/inputs.json`/`truth.json`/`manifest` 三 SHA256 全部通过（prepare_ok=True）；2000 图 SHA/100批×20/顺序/配额 R800 G400 T650 E150（Real800/Fake1200）与 A–I sample_id 2000 对齐；原始 JPEG 不重新压缩；模型只接收匿名图像路径 + 官方问题/DTG自动域提示。
- DTE-FDM 官方问题逐字（playground/eval_jsonl.py，sha256 `86b2e3b7c7c52611…`）：`Was this photo taken directly from the camera without any processing? Has it been tampered with by any artificial photo modification techniques such as ps? Please zoom in on any details in the image, paying special attention to the edges of the objects, capturing some unnatural edges and perspective relationships, some incorrect semantics, unnatural lighting and darkness etc.`；DTG 使用官方 resnet50 自动预测领域（0 AIGC inpainting / 1 DeepFake / 2 Photoshop）并自动前置对应 `This is a picture that is suspected to have been tampered with by ...`，**不按数据集/真值指定领域**。
- DTE-FDM 配置（官方 model_vqa.py）：`conv_mode=llava_v1`、fp16、`temperature=0.2`、`do_sample=True`、`top_p=None`（官方默认）、`num_beams=1`、`max_new_tokens=1024`、`use_cache=True`、官方 `process_images`（pad）；seed=`14203+global_index`，生成前 `torch.manual_seed/cuda.manual_seed_all`，记录 seed/问题/DTG分数/原始输出/token数/结束状态。
- MFLM 定位：仅当 DTE 原始输出**不含官方精确子串 `has not been tampered with`** 时进入；进入后使用**本轮 DTE 原始解释** + 官方前缀模板 + 官方 `EXPLANATORY_QUESTION_LIST` 随机选择（seed=`14203+global_index`）；BF16、image_size=1024、model_max_length=1536、max_tokens_new=512、num_beams=1、bboxes=None；保留官方 `prepare_mask` 后处理与 0/255 二值，原始尺寸无损 PNG；不提供任何 GT/人工 bbox。
- 执行阶段：Stage1 首批20张 DTE+DTG→释放检测模型→首批20张 MFLM→验收（保留计入正式成绩）；Stage2 常驻 DTE 完成 batch002–100；Stage3 释放检测模型、常驻 MFLM 处理剩余待定位样本；每批落盘、断点续跑/去重、每10批提交推送；磁盘保护线8GiB，全程未触发暂停/OOM。

## 3. Stage1 首批20张工程验收

- batch001 验收结论：**PASS**（errors=0，warnings=0）；报告 `stage_reports/batch001_validation_j.md`，JSON `analysis/batch001_validation_j.json`；轻量审核页 `review_j/batch001.html`（原图、GT、DTG、原始回答、预测掩码/叠加、定位回答、F/G/H/I并列，missing=0）。
- DTE batch001：20/20；DTG分布 {'AIGC_inpainting': 11, 'Photoshop': 9}；解析 {'Real': 8, 'Fake': 12}（rules {'neg_has_not_been_tampered': 6, 'pos_picture_has_been': 12, 'neg_appears_not_to_have_been': 1, 'neg_appears_real': 1}）；截断 0、异常字符 0、重复 1；valid_explanation_proxy 20、label_only_proxy 0；official skip 6/20；route mismatch {'consistent_skip_negative': 6, 'consistent_enter_positive': 12, 'entered_but_text_negative': 2}。
- MFLM batch001状态：{'skipped_official_not_tampered': 6, 'valid_nonempty_mask': 13, 'empty_mask': 1}；13张有效非空掩码+1张空掩码+6张正常跳过，已逐张验证掩码原尺寸/二值/面积/bbox、当前DTE描述输入、官方问题可复现seed、bboxes=None/region_encoder未用；DTE/LOC断点续跑records字节不变+explicit_skip；部署smoke另3张正例存在。
- 注：batch001准确率/定位指标仅工程诊断，不作验收门槛，也未据此调整提示词/参数/样本。

## 4. J 组 2000 图正式结果

### 4.1 统一任务迁移口径的总体分类（DTE-FDM 明确篡改判断；阳性→Fake，阴性→Real）

- **完整2000：Acc 0.587，Macro-F1 0.587，BalancedAcc 0.6088；Real P/R/F1 0.4889/0.7175/0.5816；Fake P/R/F1 0.7264/0.5/0.5923；RealFP 226，FakeFN 600，FakeRecall 0.5，弃权 0，SF/UNPARSEABLE 0（其中UNPARSEABLE 0/推理失败 0），coverage 1，valid-answer Acc 0.587。**
- 解析状态：label分布 {'Real': 1174, 'Fake': 826}；tamper状态 {'not_tampered': 1174, 'tampered': 826}；parse_status {'ok': 2000}；规则 {'neg_has_not_been_tampered': 977, 'pos_picture_has_been': 822, 'neg_appears_not_to_have_been': 32, 'neg_appears_real': 140, 'neg_untampered': 2, 'neg_aux_not_been': 14, 'pos_has_been': 4, 'neg_camera_direct': 8, 'neg_no_tampering': 1}；矛盾标记 1；官方路由skip/enter分布 {'skip_localization': 1080, 'run_localization': 920}，route mismatch {'consistent_skip_negative': 1080, 'consistent_enter_positive': 826, 'entered_but_text_negative': 94}。
- **重要任务口径声明**：FakeShield 原生任务是图像篡改检测与定位（判断“是否被篡改”并定位）；统一评测要求将 G 整图生成也映射为 Fake，因此 DTE 对整图生成图给出“未篡改”时在统一总体口径下会被判为 Real（见分层）；该映射属于统一任务迁移评测，不能直接等同于 FakeShield 原论文任务。

### 4.2 局部检测：DTE文字判断 vs 最终非空预测掩码

| 口径 | Acc | Tampered P/R/F1 | TP/FP/FN/TN | Abstain | SF | 定义 |
|---|---|---|---|---|---|---|
| DTE文字判断(local_text) | 0.573 | 0.4673/0.4825/0.4748 | 386/440/414/760 | 0 | 0 | 明确篡改→Tampered，未篡改→Not tampered，UNPARSEABLE→SF |
| 预测掩码严格口径(mask_strict) | 0.548 | 0.4492/0.5088/0.4771 | 407/499/393/689 | 0 | 14 | 有效非空掩码→Tampered；官方正常跳过→Not tampered；进入但空掩码/无SEG/失败→SF |
| 掩码二值指示(mask_binary) | 0.554 | 0.4492/0.5088/0.4771 | 407/499/393/701 | 0 | 0 | 非空掩码→Tampered，其余一律Not tampered（仅指示，不掩盖失败） |

- 2000张定位状态分布：{'skipped_official_not_tampered': 1080, 'valid_nonempty_mask': 906, 'empty_mask': 14}；明确区分正常跳过 / 有效非空掩码 / 空掩码 / 无有效SEG / 推理失败 / 后处理失败，不混为 Not tampered。

### 4.3 指定子集报告

| 子集 | n | J总体Acc | J总体MacroF1 | 局部文字Acc/F1 | 掩码严格Acc/F1 | 掩码二值Acc/F1 | 跳过/进入/有效掩码 |
|---|---|---|---|---|---|---|---|
| full_2000 | 2000 | 0.587 | 0.587 | 0.573/0.4748 | 0.548/0.4771 | 0.554/0.4771 | 1080/920/906 |
| R_G_1200_whole_generation | 1200 | 0.6567 | 0.6227 | 0.6333/N/A | 0.5742/N/A | 0.5842/N/A | 689/511/499 |
| R_T_1450_real_vs_realbase_tamper | 1450 | 0.6193 | 0.6077 | 0.6193/0.54 | 0.5966/0.5379 | 0.6007/0.5379 | 839/611/603 |
| G_E_550_generated_base_local_edit_distinction | 550 | 0.5018 | 0.6683 | 0.4509/0.2911 | 0.42/0.3091 | 0.4309/0.3091 | 241/309/303 |
| T_E_800_edited_detection_localization | 800 | 0.4825 | 0.6509 | 0.4825/0.6509 | 0.5088/0.6744 | 0.5088/0.6744 | 391/409/407 |
| R_G_1200_no_local_edit_false_positive | 1200 | 0.6567 | 0.6227 | 0.6333/N/A | 0.5742/N/A | 0.5842/N/A | 689/511/499 |

- R/G1200：整图生成检测（R Real vs G Fake），J 在该子集总体与局部未篡改语义需结合原论文任务解读；R/T1450：真实图与真实底图篡改检测；G/E550：生成底图局部编辑区分（两者统一总体均Fake，主要看局部与定位）；T/E800：编辑检出与定位（800编辑样本）。
- **R/G1200 无局部编辑误报（n=1200，真值局部均 Not tampered）**：DTE文字局部误报 Tampered 440/1200（0.3667）；掩码严格口径非空掩码误报 499/1200（0.4158），另有空掩码/失败 12（1.00%）计入SF；掩码二值指示误报 499/1200（0.4158）；官方跳过 689，进入 511，有效非空掩码 499（详见 subset_metrics.csv/subset_summary.json）。

### 4.4 定位指标（冻结口径：edited 800 / primary 783 / Columbia14 / IMD2020歧义3 / mask_kind）

| 口径/子集 | 分母 | 进入定位 | 有效掩码 | 跳过 | bbox IoU | mask IoU | hit bbox | hit mask | pixel P/R/F1(宏平均) | 预测面积占比 |
|---|---|---|---|---|---|---|---|---|---|---|
| edited_800_end_to_end | 800 | 409 | 407 | 391 | 0.1938 | 0.1591 | 0.3475 | 0.28 | 0.2749/0.2073/0.1936 | 0.066 |
| primary_783_end_to_end | 783 | 393 | 391 | 390 | 0.1912 | 0.1583 | 0.3346 | 0.2682 | 0.2637/0.2066/0.1909 | 0.0619 |
| primary_783_entered_localization | 393 | 393 | 391 | 0 | 0.3809 | 0.3153 | 0.6667 | 0.5344 | 0.5254/0.4117/0.3803 | 0.1233 |
| primary_783_valid_nonempty_mask | 391 | 391 | 391 | 0 | 0.3829 | 0.3169 | 0.6701 | 0.5371 | 0.5281/0.4138/0.3823 | 0.124 |
| edited_800_entered_localization | 409 | 409 | 407 | 0 | 0.379 | 0.3113 | 0.6797 | 0.5477 | 0.5377/0.4055/0.3787 | 0.129 |
| edited_800_valid_nonempty_mask | 407 | 407 | 407 | 0 | 0.3809 | 0.3128 | 0.683 | 0.5504 | 0.5403/0.4075/0.3806 | 0.1297 |

- 正式主口径 primary_783 端到端：分母 783；bbox IoU 0.1912，mask IoU 0.1583，hit_bbox 0.3346，hit_mask 0.2682；pixel Precision/Recall/F1(宏平均) 0.2637/0.2066/0.1909，micro F1 0.3695；预测面积占比均值 0.0619。
- 子集与标注来源细分：
| 子集 | 分母 | 有效掩码 | bbox IoU | mask IoU | hit bbox | hit mask | pixel P/R/F1(宏) | 预测面积 |
|---|---|---|---|---|---|---|---|---|
| direct_pixel_485 | 485 | 287 | 0.2365 | 0.2098 | 0.3959 | 0.3361 | 0.3059/0.276/0.247 | 0.0804 |
| request_edit_region_210 | 210 | 80 | 0.1315 | 0.077 | 0.2429 | 0.1571 | 0.2394/0.0869/0.1029 | 0.0386 |
| face_polygon_region_91 | 91 | 27 | 0.0882 | 0.0694 | 0.2418 | 0.1648 | 0.0906/0.1167/0.0938 | 0.0288 |
| columbia_weak_boundary_14 | 14 | 13 | 0.3355 | 0.2204 | 0.9286 | 0.9286 | 0.9286/0.2204/0.3533 | 0.2204 |
| imd2020_ambiguity_3 | 3 | 3 | 0.2062 | 0.1036 | 1 | 0.3333 | 0.1427/0.3183/0.1629 | 0.409 |
| primary_783_mask_kind_exact_pixel_3level | 92 | 24 | 0.0878 | 0.0831 | 0.163 | 0.1413 | 0.1375/0.0842/0.0992 | 0.0051 |
| primary_783_mask_kind_exact_pixel_binary | 390 | 260 | 0.2718 | 0.2405 | 0.4462 | 0.3821 | 0.3469/0.321/0.2826 | 0.0956 |
| primary_783_mask_kind_exact_pixel_request_region | 210 | 80 | 0.1315 | 0.077 | 0.2429 | 0.1571 | 0.2394/0.0869/0.1029 | 0.0386 |
| primary_783_mask_kind_polygon_rasterized | 91 | 27 | 0.0882 | 0.0694 | 0.2418 | 0.1648 | 0.0906/0.1167/0.0938 | 0.0288 |
| primary_783_dataset_AIForge-Doc-v2 | 60 | 11 | 0.0009 | 0.0005 | 0 | 0 | 0.0005/0.0666/0.0009 | 0.0559 |
| primary_783_dataset_CASIA | 52 | 46 | 0.4702 | 0.4691 | 0.5962 | 0.6154 | 0.5582/0.5225/0.5113 | 0.0602 |
| primary_783_dataset_COVERAGE | 39 | 20 | 0.1539 | 0.1465 | 0.2564 | 0.2051 | 0.1898/0.1732/0.1636 | 0.0572 |
| primary_783_dataset_CoCoGlide | 96 | 95 | 0.4636 | 0.4113 | 0.8021 | 0.7292 | 0.7101/0.4485/0.5036 | 0.1356 |
| primary_783_dataset_DocTamper | 30 | 30 | 0.2037 | 0.0217 | 0.5 | 0.0667 | 0.0509/0.4328/0.0401 | 0.3052 |
| primary_783_dataset_EditBench | 56 | 55 | 0.4299 | 0.2662 | 0.7143 | 0.5357 | 0.6989/0.303/0.3521 | 0.1382 |
| primary_783_dataset_FFHQ-FM-Diffusion | 20 | 5 | 0 | 0 | 0 | 0 | 0/0/0 | 0.0045 |
| primary_783_dataset_FFHQ-FM-GAN | 50 | 12 | 0.0677 | 0.0595 | 0.2 | 0.14 | 0.0833/0.1089/0.082 | 0.0569 |
| primary_783_dataset_FakeFlickr | 154 | 25 | 0.0229 | 0.0082 | 0.0714 | 0.0195 | 0.0723/0.0083/0.0122 | 0.0023 |
| primary_783_dataset_IMD2020 | 43 | 41 | 0.4996 | 0.4778 | 0.7209 | 0.6977 | 0.581/0.5993/0.5471 | 0.0802 |
| primary_783_dataset_Korus | 92 | 24 | 0.0878 | 0.0831 | 0.163 | 0.1413 | 0.1375/0.0842/0.0992 | 0.0051 |
| primary_783_dataset_OpenForensics | 91 | 27 | 0.0882 | 0.0694 | 0.2418 | 0.1648 | 0.0906/0.1167/0.0938 | 0.0288 |

- 与具备定位能力组（冻结 primary_783 口径）对照：

| 组 | 口径 | 分母 | 预测Any | bbox IoU | mask IoU | hit bbox | hit mask |
|---|---|---|---|---|---|---|---|
| J_fakeshield | end_to_end_primary783_frozen | 783 | 0.4994 | 0.1912 | 0.1583 | 0.3346 | 0.2682 |
| J_fakeshield | primary_783_entered_localization | 393 | 0.9949 | 0.3809 | 0.3153 | 0.6667 | 0.5344 |
| J_fakeshield | primary_783_valid_nonempty_mask | 391 | 1 | 0.3829 | 0.3169 | 0.6701 | 0.5371 |
| B_trufor | frozen_primary783_existing | 783 | 0.9617 | 0.3587 | 0.3192 | 0.6871 | 0.5504 |
| C_pim | frozen_primary783_existing | 783 | 0.9579 | 0.2724 | 0.2174 | 0.5722 | 0.4496 |
| G_auto_deep | frozen_primary783_existing | 783 | 0.2874 | 0.1642 | 0.1395 | 0.2388 | 0.2465 |
| D_fixed_dual | frozen_primary783_existing | 783 | 0.3116 | 0.1865 | 0.1605 | 0.2708 | 0.2784 |
| E_fixed_triple | frozen_primary783_existing | 783 | 0.4917 | 0.2274 | 0.1976 | 0.3729 | 0.3729 |

- 配对定位比较（J − 对照，primary_783端到端，逐图IoU/命中配对bootstrap+McNemar）：

| 对 | n | ΔbboxIoU(pp) CI95 | ΔmaskIoU(pp) CI95 | hit_bbox J/ctrl | McNemar p | hit_mask J/ctrl | McNemar p |
|---|---|---|---|---|---|---|---|
| J_vs_B_trufor | 783 | -16.7463 [-19.38, -14.11] | -16.0925 [-18.75, -13.38] | 0.3346/0.6871 | 0.0 | 0.2682/0.5504 | 0.0 |
| J_vs_C_pim | 783 | -8.1211 [-10.38, -5.83] | -5.9123 [-7.94, -3.71] | 0.3346/0.5722 | 0.0 | 0.2682/0.4496 | 0.0 |
| J_vs_D_fixed_dual | 783 | 0.4677 [-2.18, 3.09] | -0.2278 [-2.79, 2.32] | 0.3346/0.2708 | 0.00269406 | 0.2682/0.2784 | 0.65281678 |
| J_vs_E_fixed_triple | 783 | -3.6229 [-6.24, -0.87] | -3.9379 [-6.34, -1.42] | 0.3346/0.3729 | 0.08399927 | 0.2682/0.3729 | 5.1e-07 |
| J_vs_G_auto_deep | 783 | 2.6975 [0.19, 5.38] | 1.8716 [-0.55, 4.32] | 0.3346/0.2388 | 3.07e-06 | 0.2682/0.2465 | 0.28394633 |

- 说明：J定位掩码为像素级二值预测，pixel P/R/F1为J专有；对照B/C/D/E/G使用冻结 localization_analysis/per_image_long 的既有源（B/C raw_expert_map，D/E/G final_prediction），未重跑；B/C原始map未归档逐像素P/R/F1故对照表仅比较既有IoU/hit/预测Any。条件定位与有效掩码条件表均列于上，避免只统计成功掩码高估能力。

### 4.5 检测→官方路由→定位 误差传播拆解

| 子集 | 分母 | DTE文字阳性 | 官方子串跳过 | 进入MFLM | 有效非空掩码 | 端到端有效掩码率 | 进入后有效掩码率 | 阳性但空掩码 | 阳性但被跳过 | 文字阴性仍进入 | 文字阴性仍有效掩码 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| edited_800_end_to_end | 800 | 386 (0.4825) | 391 (0.4888) | 409 (0.5112) | 407 (0.5088) | 0.5088 | 0.9951 | 2 | 0 | 23 | 23 |
| primary_783_end_to_end | 783 | 370 (0.4725) | 390 (0.4981) | 393 (0.5019) | 391 (0.4994) | 0.4994 | 0.9949 | 2 | 0 | 23 | 23 |
- 解读：primary783 中 390/783（0.4981）因原始输出含官方跳过子串而未进入定位（端到端损失主项）；进入 393 后仅 2 张空掩码、无无SEG/推理失败/后处理失败，进入后有效掩码率 0.9949；同时有 23 张文字阴性因未含官方子串仍被路由进入并全部产生有效掩码，显示官方字符串路由与文字判断存在不一致（全量 94 张）。

## 5. 解释质量专项分析

- **口径声明**：以下分三层标记——(a) 自动统计（解析/长度/token/异常字符/重复/截断/规范化模板重复/矛盾/路由/掩码状态）；(b) 规则代理指标（对象词/空间词/具体依据词/有效解释/仅标签/解释-掩码不一致/空间方位与掩码质心代理）；(c) 实际视觉人工审核：未在自动流水线中伪造，`analysis/explanation_manual_review_sheet.csv` 明确标记 pending，自动/代理指标不等同真实解释正确率，未调用其他MLLM打分。

- J 解释自动/代理总览（n=2000）：有效解释(代理) 2000 (1)；仅标签(代理) 0 (0)；明确对象(代理) 0.9595；明确空间位置(代理) 0.9975；具体依据(代理) 0.9995；异常字符 1 (0.0005)；重复 9 (0.0045)；截断 1 (0.0005)；文本规范化重复模板 0 (0)，unique归一化文本 2000。
- 检测结论与解释矛盾：解析矛盾标记 1 (0.0005)；原文同时出现正负极性 1 (0.0005)。
- 解释与预测掩码不一致代理：DTE阳性 826 中无有效掩码 7 (0.0085)；阳性含空间词但无有效掩码 7；阳性却被官方子串跳过 0；阳性但空掩码/无SEG/定位失败 7/0/0；DTE阴性但产生非空掩码 87；有效掩码面积>50% 48；方位词-掩码质心代理不一致 141/469。
- 顶层规范化模板示例（前5）：
  - count=1：`# whether the picture has been tampered with description of the tampered area the picture has not been tampered with it appears to be a genuine photograph captured directly by a camera # judgment basis the image shows a `
  - count=1：`# whether the picture has been tampered with description of the tampered area the picture has been tampered with the tampered area is located in the central portion of the image extending from the middle to the right sid`
  - count=1：`# whether the picture has been tampered with description of the tampered area the picture has been tampered with the tampered area is located in the central portion of the image covering a significant part of the text th`
  - count=1：`# whether the picture has been tampered with description of the tampered area the picture has been tampered with specifically in the central region encompassing the entire face from the hairline to the chin and extending`
  - count=1：`# whether the picture has been tampered with description of the tampered area the picture has been tampered with the tampering is located in the central region of the image spanning across the middle section of the docum`

- I FakeVLM vs J FakeShield 解释对照（自动/代理，非同口径人工）：

| 指标 | I FakeVLM | J FakeShield | 说明 |
|---|---|---|---|
| valid_explanation_rate | 0.598 | 1 | I=normal_classification_and_explanation/total; J=rule proxy valid_explanation |
| label_only_rate | 0.402 | 0 | proxy/rule label only |
| abnormal_char_rate | 0.65 | 0.0005 | non-ASCII/control char diagnostic |
| repetition_rate | 0.034 | 0.0045 | rule diagnostic |
| truncation_256_rate | 0.1585 | 0.0005 | I max256; J max1024 |
| normalized_template_duplicate_rate | 0.7765 | 0 | normalized text appears >=2 times |
| object_mention_proxy_rate |  | 0.9595 | J rule proxy only |
| spatial_location_proxy_rate |  | 0.9975 | J rule proxy only |
| specific_evidence_proxy_rate |  | 0.9995 | J rule proxy only |
| unparseable_n | 0 | 0 | formal denominator retained |
| explanations_include_localization | N/A (no localization) | mask+raw loc output | J localization separate module using DTE raw description |

- 解释质量分层（按真值组/模块/内容/编辑方法/数据集）见 `analysis/explanation_quality_by_breakdown.csv`。

### 5.1 代表案例（自动选取，非人工审核）

| 类别 | sample_id | 真值 | J总体 | 定位状态 | 说明 |
|---|---|---|---|---|---|
| 01_correct_label_explanation_proxy_loc | 494cf6528748d7571c12 | Fake/Tampered | Fake | valid_nonempty_mask | 判断正确+规则代理解释含空间/证据+定位IoU>=0.5（自动候选） |
| 02_correct_label_weak_generic_explanation | 175a63b790523b759869 | Fake/Tampered | Fake | valid_nonempty_mask | 判断正确但解释规则代理泛化/缺对象/缺位置/缺具体依据 |
| 03_correct_label_wrong_location | 11b61aef91e509995319 | Fake/Tampered | Fake | empty_mask | 判断正确但定位错误/空掩码/未生成有效掩码 |
| 04_detection_miss_skipped_or_entered_negative | ca7ff77fd7b70731444f | Fake/Tampered | Real | skipped_official_not_tampered | 检测漏判为未篡改导致按官方路由跳过定位 |
| 05_real_photo_false_positive | 50ec119608fbf8a7a4fc | Real/Not tampered | Fake | valid_nonempty_mask | 真实照片误报为篡改/Fake |
| 06_document_local_text_edit | 3a341694a6e7279be860 | Fake/Tampered | Fake | valid_nonempty_mask | 文档局部文字编辑案例 |
| 07_face_tampering | 60c23ef47ac6a10d4e33 | Fake/Tampered | Real | skipped_official_not_tampered | 人脸篡改案例 |
| 08_traditional_splicing_copy_move | ca338ed8b068ec9f1cbc | Fake/Tampered | Real | skipped_official_not_tampered | 传统拼接/复制移动案例 |
| 09_ai_generated_whole_image_G | bc0df3d7bf47aae00485 | Fake/Not tampered | Real | valid_nonempty_mask | AI整图生成底图案例（DTE原生篡改检测语义与统一Fake映射需区分） |
| 10_generative_local_edit_E | dbd0018d5b74031c2617 | Fake/Tampered | Real | valid_nonempty_mask | AI生成底图局部编辑案例 |
| 11_J_vs_G_disagreement | 9030fbed957e84e3f5f2 | Real/Not tampered | Fake | valid_nonempty_mask | FakeShield与G自主深判结论明显分歧案例 |
| 12_route_mismatch_natural_language | 25757411a00e029ac6ab | Fake/Tampered | Real | valid_nonempty_mask | 自然语言未篡改表达与官方has not been tampered with字符串路由不一致案例 |
| 13_detection_positive_empty_or_noseg_mask | c602f10442c7acd5060b | Fake/Tampered | Fake | empty_mask | 检测阳性但定位空掩码/无有效SEG/失败案例 |

- 代表案例完整原文与F/G/H/I并排见 `analysis/representative_cases.md/json`；类别覆盖14.203.md要求：正确/泛化/定位错/漏判未定位/真实误报/文档/人脸/传统拼接复制移动/AI整图/生成局部编辑/J-G分歧/路由不一致/阳性空掩码等。

## 6. A–J 横向对照

### 6.1 A–J 总体分类指标（A–I复用既有结果未重跑）

| 组 | Acc | Macro-F1 | BalAcc | Real P/R/F1 | Fake P/R/F1 | RealFP | FakeRecall | 弃权 | SF | Coverage | 有效率Acc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 0.662 | 0.6573 | 0.714 | 0.5432/0.9738/0.6974 | 0.9629/0.4542/0.6172 | 21 | 0.4542 | 0 | 0 | 1 | 0.662 |
| B_trufor | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| C_pim | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| F_fast | 0.711 | 0.7244 | 0.7459 | 0.6144/0.92/0.7367 | 0.9436/0.5717/0.712 | 41 | 0.5717 | 73 | 2 | 0.9625 | 0.7387 |
| G_auto_deep | 0.698 | 0.7185 | 0.726 | 0.6176/0.8662/0.7211 | 0.9202/0.5858/0.7159 | 61 | 0.5858 | 77 | 37 | 0.943 | 0.7402 |
| D_fixed_dual | 0.709 | 0.7289 | 0.7341 | 0.6335/0.86/0.7296 | 0.9068/0.6083/0.7282 | 75 | 0.6083 | 64 | 45 | 0.9455 | 0.7499 |
| E_fixed_triple | 0.675 | 0.7011 | 0.6727 | 0.6571/0.6613/0.6592 | 0.8129/0.6842/0.743 | 189 | 0.6842 | 57 | 128 | 0.9075 | 0.7438 |
| H_qwen | 0.546 | 0.5271 | 0.6141 | 0.4734/0.955/0.633 | 0.9162/0.2733/0.4211 | 30 | 0.2733 | 28 | 0 | 0.986 | 0.5538 |
| I_fakevlm | 0.6035 | 0.602 | 0.6159 | 0.5032/0.6775/0.5775 | 0.7205/0.5542/0.6265 | 258 | 0.5542 | 0 | 0 | 1 | 0.6035 |
| J_fakeshield | 0.587 | 0.587 | 0.6088 | 0.4889/0.7175/0.5816 | 0.7264/0.5/0.5923 | 226 | 0.5 | 0 | 0 | 1 | 0.587 |

- B/C 不产生正式总体裁决（N/A）；I 无局部标签/定位（N/A）；J 原生为篡改检测+定位，统一总体映射见§4声明。

### 6.2 A–J 局部检测对照（B/G/D/E/H 既有 vs J 两种口径）

| 组/口径 | Acc | Tampered Precision | Recall | F1 | TP/FP/FN/TN | Abstain | SF |
|---|---|---|---|---|---|---|---|
| B_trufor | N/A | 0.6976 | 0.3575 | 0.4727 | 286/124/514/1076 | 0 | 0 |
| G_auto_deep | N/A | 0.6676 | 0.2938 | 0.408 | 235/117/565/768 | 479 | 37 |
| D_fixed_dual | N/A | 0.7115 | 0.3237 | 0.445 | 259/105/541/976 | 146 | 45 |
| E_fixed_triple | N/A | 0.532 | 0.4988 | 0.5148 | 399/351/401/565 | 308 | 128 |
| H_qwen | N/A | 0.3966 | 0.1775 | 0.2453 | 142/216/658/962 | 28 | 0 |
| J_fakeshield text | 0.573 | 0.4673 | 0.4825 | 0.4748 | 386/440/414/760 | 0 | 0 |
| J_fakeshield mask_strict | 0.548 | 0.4492 | 0.5088 | 0.4771 | 407/499/393/689 | 0 | 14 |
| J_fakeshield mask_binary | 0.554 | 0.4492 | 0.5088 | 0.4771 | 407/499/393/701 | 0 | 0 |

### 6.3 配对总体比较（Δ=J−对照，正=J更好）

| 对照 | n | J Acc | 对照 Acc | ΔAcc(pp) | J对对照错(挽回) | J错对照对(恶化) | 净挽回 | McNemar p | CI95 ΔAcc(pp) | J MacroF1 | 对照 MacroF1 | ΔF1 | CI95 ΔF1(pp) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I_fakevlm | 2000 | 0.587 | 0.6035 | -1.65pp | 520 | 553 | -33 | 0.32862041 | [-4.85, 1.65] | 0.5869 | 0.602 | -0.0151 | [-4.75, 1.84] |
| H_qwen | 2000 | 0.587 | 0.546 | +4.10pp | 392 | 310 | 82 | 0.00221196 | [1.55, 6.75] | 0.5869 | 0.527 | 0.0599 | [3.28, 8.86] |
| F_fast | 2000 | 0.587 | 0.711 | -12.40pp | 270 | 518 | -248 | 0.0 | [-15.1, -9.65] | 0.5869 | 0.7244 | -0.1374 | [-16.45, -10.92] |
| G_auto_deep | 2000 | 0.587 | 0.698 | -11.10pp | 279 | 501 | -222 | 0.0 | [-13.8, -8.4] | 0.5869 | 0.7185 | -0.1316 | [-15.75, -10.41] |
| D_fixed_dual | 2000 | 0.587 | 0.709 | -12.20pp | 269 | 513 | -244 | 0.0 | [-14.95, -9.5] | 0.5869 | 0.7289 | -0.142 | [-16.94, -11.53] |
| E_fixed_triple | 2000 | 0.587 | 0.675 | -8.80pp | 342 | 518 | -176 | 0.0 | [-11.75, -5.85] | 0.5869 | 0.7011 | -0.1142 | [-14.18, -8.57] |

### 6.4 配对局部检测比较（J text / mask_strict / mask_binary vs B/D/E/G/H）

| 对 | n | J Acc | 对照 Acc | ΔAcc(pp) | J挽回 | J恶化 | McNemar p | CI95 ΔAcc(pp) | ΔF1 |
|---|---|---|---|---|---|---|---|---|---|
| J_text_vs_B_trufor | 2000 | 0.573 | 0.681 | -10.80pp | 277 | 493 | 0.0 | [-13.5, -8.1] | 0.0021 |
| J_text_vs_G_auto_deep | 2000 | 0.573 | 0.5015 | +7.15pp | 482 | 339 | 6.8e-07 | [4.35, 9.95] | 0.0668 |
| J_text_vs_E_fixed_triple | 2000 | 0.573 | 0.482 | +9.10pp | 549 | 367 | 0.0 | [6.2, 12.05] | -0.0401 |
| J_text_vs_D_fixed_dual | 2000 | 0.573 | 0.6175 | -4.45pp | 344 | 433 | 0.00157752 | [-7.2, -1.75] | 0.0298 |
| J_text_vs_H_qwen | 2000 | 0.573 | 0.552 | +2.10pp | 369 | 327 | 0.12009753 | [-0.55, 4.75] | 0.2295 |
| J_mask_strict_vs_B_trufor | 2000 | 0.548 | 0.681 | -13.30pp | 286 | 552 | 0.0 | [-16.05, -10.4] | 0.0044 |
| J_mask_strict_vs_G_auto_deep | 2000 | 0.548 | 0.5015 | +4.65pp | 476 | 383 | 0.00167966 | [1.65, 7.6] | 0.0692 |
| J_mask_strict_vs_E_fixed_triple | 2000 | 0.548 | 0.482 | +6.60pp | 523 | 391 | 1.424e-05 | [3.65, 9.55] | -0.0377 |
| J_mask_strict_vs_D_fixed_dual | 2000 | 0.548 | 0.6175 | -6.95pp | 350 | 489 | 1.8e-06 | [-9.85, -4.1] | 0.0321 |
| J_mask_strict_vs_H_qwen | 2000 | 0.548 | 0.552 | -0.40pp | 374 | 382 | 0.799062 | [-3.1, 2.5] | 0.2319 |
| J_mask_binary_vs_B_trufor | 2000 | 0.554 | 0.681 | -12.70pp | 287 | 541 | 0.0 | [-15.5, -9.9] | 0.0044 |
| J_mask_binary_vs_G_auto_deep | 2000 | 0.554 | 0.5015 | +5.25pp | 479 | 374 | 0.00036389 | [2.25, 8.2] | 0.0692 |
| J_mask_binary_vs_E_fixed_triple | 2000 | 0.554 | 0.482 | +7.20pp | 528 | 384 | 2.09e-06 | [4.25, 10.2] | -0.0377 |
| J_mask_binary_vs_D_fixed_dual | 2000 | 0.554 | 0.6175 | -6.35pp | 352 | 479 | 1.193e-05 | [-9.2, -3.45] | 0.0321 |
| J_mask_binary_vs_H_qwen | 2000 | 0.554 | 0.552 | +0.20pp | 377 | 373 | 0.91278018 | [-2.5, 3.05] | 0.2319 |

### 6.5 A–J 全部总体可比较组两两配对

| 对 | n | baseline Acc | control Acc | Δ(pp) | baseline错control对 | baseline对control错 | McNemar p | CI95 Δ(pp) | ΔF1 |
|---|---|---|---|---|---|---|---|---|---|
| F_fast_vs_A_probe | 2000 | 0.662 | 0.711 | +4.90pp | 166 | 68 | 0.0 | [3.5, 6.35] | 0.0671 |
| G_auto_deep_vs_A_probe | 2000 | 0.662 | 0.698 | +3.60pp | 205 | 133 | 0.00010647 | [1.8, 5.4] | 0.0612 |
| D_fixed_dual_vs_A_probe | 2000 | 0.662 | 0.709 | +4.70pp | 237 | 143 | 1.63e-06 | [2.85, 6.55] | 0.0716 |
| E_fixed_triple_vs_A_probe | 2000 | 0.662 | 0.675 | +1.30pp | 316 | 290 | 0.30983912 | [-1.1, 3.85] | 0.0438 |
| H_qwen_vs_A_probe | 2000 | 0.662 | 0.546 | -11.60pp | 110 | 342 | 0.0 | [-13.6, -9.6] | -0.1303 |
| I_fakevlm_vs_A_probe | 2000 | 0.662 | 0.6035 | -5.85pp | 226 | 343 | 1.06e-06 | [-8.1, -3.5] | -0.0553 |
| J_fakeshield_vs_A_probe | 2000 | 0.662 | 0.587 | -7.50pp | 327 | 477 | 1.4e-07 | [-10.25, -4.6] | -0.0704 |
| G_auto_deep_vs_F_fast | 2000 | 0.711 | 0.698 | -1.30pp | 110 | 136 | 0.11076272 | [-2.85, 0.25] | -0.0059 |
| D_fixed_dual_vs_F_fast | 2000 | 0.711 | 0.709 | -0.20pp | 111 | 115 | 0.84188266 | [-1.65, 1.25] | 0.0045 |
| E_fixed_triple_vs_F_fast | 2000 | 0.711 | 0.675 | -3.60pp | 203 | 275 | 0.00114229 | [-5.65, -1.4] | -0.0233 |
| H_qwen_vs_F_fast | 2000 | 0.711 | 0.546 | -16.50pp | 111 | 441 | 0.0 | [-18.55, -14.35] | -0.1973 |
| I_fakevlm_vs_F_fast | 2000 | 0.711 | 0.6035 | -10.75pp | 223 | 438 | 0.0 | [-13.05, -8.4] | -0.1224 |
| J_fakeshield_vs_F_fast | 2000 | 0.711 | 0.587 | -12.40pp | 270 | 518 | 0.0 | [-15.1, -9.65] | -0.1374 |
| D_fixed_dual_vs_G_auto_deep | 2000 | 0.698 | 0.709 | +1.10pp | 136 | 114 | 0.18401511 | [-0.45, 2.65] | 0.0104 |
| E_fixed_triple_vs_G_auto_deep | 2000 | 0.698 | 0.675 | -2.30pp | 218 | 264 | 0.04028339 | [-4.35, -0.1] | -0.0174 |
| H_qwen_vs_G_auto_deep | 2000 | 0.698 | 0.546 | -15.20pp | 126 | 430 | 0.0 | [-17.4, -12.95] | -0.1915 |
| I_fakevlm_vs_G_auto_deep | 2000 | 0.698 | 0.6035 | -9.45pp | 260 | 449 | 0.0 | [-12.05, -6.9] | -0.1165 |
| J_fakeshield_vs_G_auto_deep | 2000 | 0.698 | 0.587 | -11.10pp | 279 | 501 | 0.0 | [-13.8, -8.4] | -0.1316 |
| E_fixed_triple_vs_D_fixed_dual | 2000 | 0.709 | 0.675 | -3.40pp | 184 | 252 | 0.00130687 | [-5.4, -1.35] | -0.0278 |
| H_qwen_vs_D_fixed_dual | 2000 | 0.709 | 0.546 | -16.30pp | 151 | 477 | 0.0 | [-18.6, -14.0] | -0.2019 |
| I_fakevlm_vs_D_fixed_dual | 2000 | 0.709 | 0.6035 | -10.55pp | 260 | 471 | 0.0 | [-13.15, -8.05] | -0.1269 |
| J_fakeshield_vs_D_fixed_dual | 2000 | 0.709 | 0.587 | -12.20pp | 269 | 513 | 0.0 | [-14.95, -9.5] | -0.142 |
| H_qwen_vs_E_fixed_triple | 2000 | 0.675 | 0.546 | -12.90pp | 289 | 547 | 0.0 | [-15.55, -10.25] | -0.1741 |
| I_fakevlm_vs_E_fixed_triple | 2000 | 0.675 | 0.6035 | -7.15pp | 330 | 473 | 5.1e-07 | [-10.0, -4.55] | -0.0991 |
| J_fakeshield_vs_E_fixed_triple | 2000 | 0.675 | 0.587 | -8.80pp | 342 | 518 | 0.0 | [-11.75, -5.85] | -0.1142 |
| I_fakevlm_vs_H_qwen | 2000 | 0.546 | 0.6035 | +5.75pp | 442 | 327 | 3.82e-05 | [3.05, 8.4] | 0.075 |
| J_fakeshield_vs_H_qwen | 2000 | 0.546 | 0.587 | +4.10pp | 392 | 310 | 0.00221196 | [1.55, 6.75] | 0.0599 |
| J_fakeshield_vs_I_fakevlm | 2000 | 0.6035 | 0.587 | -1.65pp | 520 | 553 | 0.32862041 | [-4.85, 1.65] | -0.0151 |

### 6.6 J 分层结果（真值组/模块/内容/数据集/年代/生成方式/编辑方式/面积/历史未见）

**按真值组 R/G/T/E（统一总体口径）：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF | Coverage | 文字局部F1 | 掩码局部F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| E | 150 | 0.4133 | 0.5849 | N/A | 0.4133 | 0 | 0 | 1 | 0.5849 | 0.6364 |
| G | 400 | 0.535 | 0.6971 | N/A | 0.535 | 0 | 0 | 1 | N/A | N/A |
| R | 800 | 0.7175 | 0.8355 | 0.7175 | N/A | 226 | 0 | 1 | N/A | N/A |
| T | 650 | 0.4985 | 0.6653 | N/A | 0.4985 | 0 | 0 | 1 | 0.6653 | 0.6829 |

**按模块 M1/M2/M3：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF | Coverage | 文字局部F1 | 掩码局部F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| M1_whole_400 | 400 | 0.7175 | 0.715 | 0.81 | 0.625 | 38 | 0 | 1 | N/A | N/A |
| M2_local_600 | 600 | 0.585 | 0.5729 | 0.5 | 0.6457 | 125 | 0 | 1 | 0.6448 | 0.641 |
| M3_cross_1000 | 1000 | 0.536 | 0.5353 | 0.82 | 0.3831 | 63 | 0 | 1 | 0.4199 | 0.4472 |

**按内容类别：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF | Coverage | 文字局部F1 | 掩码局部F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| activity_sports_news_complex | 335 | 0.5194 | 0.5065 | 0.6522 | 0.4691 | 32 | 0 | 1 | 0.466 | 0.4658 |
| architecture_city_transport | 336 | 0.625 | 0.6245 | 0.6937 | 0.5625 | 49 | 0 | 1 | 0.5076 | 0.491 |
| document_text | 218 | 0.6239 | 0.6237 | 0.7778 | 0.5156 | 20 | 0 | 1 | 0.5905 | 0.6364 |
| nature_animals_plants | 332 | 0.741 | 0.7368 | 0.8136 | 0.6581 | 33 | 0 | 1 | 0.4455 | 0.4393 |
| person_face | 468 | 0.453 | 0.4518 | 0.7267 | 0.3094 | 44 | 0 | 1 | 0.3164 | 0.3403 |
| products_food_indoor | 311 | 0.6302 | 0.6196 | 0.6 | 0.6492 | 48 | 0 | 1 | 0.5899 | 0.5636 |

**按18数据集：**

| 分层 | n | Acc | Macro-F1 | RealRecall | FakeRecall | RealFP | SF | Coverage | 文字局部F1 | 掩码局部F1 |
|---|---|---|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | 120 | 0.4667 | 0.3748 | 0.85 | 0.0833 | 9 | 0 | 1 | 0.1351 | 0.2683 |
| AIGI-Bench | 90 | 0.6889 | 0.65 | 0.4 | 0.92 | 24 | 0 | 1 | N/A | N/A |
| CASIA | 83 | 0.9157 | 0.9104 | 0.9032 | 0.9231 | 3 | 0 | 1 | 0.932 | 0.9109 |
| COVERAGE | 66 | 0.4697 | 0.4597 | 0.4074 | 0.5128 | 16 | 0 | 1 | 0.5333 | 0.5333 |
| Chameleon | 172 | 0.4651 | 0.4376 | 0.8429 | 0.2059 | 11 | 0 | 1 | N/A | N/A |
| CoCoGlide | 178 | 0.5674 | 0.4232 | 0.0732 | 0.9896 | 76 | 0 | 1 | 0.7116 | 0.7116 |
| Columbia | 39 | 0.9744 | 0.9717 | 1 | 0.9286 | 0 | 0 | 1 | 0.963 | 0.9286 |
| DocTamper | 30 | 1 | 1 | N/A | 1 | 0 | 0 | 1 | 1 | 1 |
| EditBench | 56 | 0.9821 | 0.991 | N/A | 0.9821 | 0 | 0 | 1 | 0.991 | 0.991 |
| FFHQ-FM-Diffusion | 20 | 0.25 | 0.4 | N/A | 0.25 | 0 | 0 | 1 | 0.4 | 0.4 |
| FFHQ-FM-GAN | 110 | 0.5909 | 0.4896 | 0.95 | 0.16 | 3 | 0 | 1 | 0.2623 | 0.3333 |
| FakeFlickr | 244 | 0.2664 | 0.2544 | 0.96 | 0.0876 | 2 | 0 | 1 | 0.1618 | 0.2604 |
| GenImage | 47 | 0.8723 | 0.8695 | 0.8947 | 0.8571 | 2 | 0 | 1 | N/A | N/A |
| IMD2020 | 132 | 0.5833 | 0.5804 | 0.3837 | 0.9565 | 53 | 0 | 1 | 0.6154 | 0.6154 |
| Korus | 142 | 0.4296 | 0.4247 | 0.74 | 0.2609 | 13 | 0 | 1 | 0.3721 | 0.3721 |
| OpenForensics | 100 | 0.32 | 0.2972 | 0.7778 | 0.2747 | 2 | 0 | 1 | 0.4237 | 0.4463 |
| Synthbuster/RAISE-1k | 120 | 0.8 | 0.775 | 0.9714 | 0.56 | 2 | 0 | 1 | N/A | N/A |
| WildRF | 251 | 0.8088 | 0.8076 | 0.9174 | 0.7077 | 10 | 0 | 1 | N/A | N/A |

**按编辑方法 edit_method（J）：**

| 编辑方法 | n | Acc | MacroF1 | RealRecall | FakeRecall | RealFP | 文字局部F1 | 掩码局部F1 |
|---|---|---|---|---|---|---|---|---|
| copy_move | 66 | 0.6515 | 0.789 | N/A | 0.6515 | 0 | 0.789 | 0.7778 |
| diffusion_face_edit | 20 | 0.25 | 0.4 | N/A | 0.25 | 0 | 0.4 | 0.4 |
| document_text_tampering | 30 | 1 | 1 | N/A | 1 | 0 | 1 | 1 |
| face_manipulation | 91 | 0.2747 | 0.431 | N/A | 0.2747 | 0 | 0.431 | 0.4576 |
| flux_1_dev+flux_fill | 24 | 0.0417 | 0.08 | N/A | 0.0417 | 0 | 0.08 | 0.2222 |
| flux_1_dev+sdxl_inpaint | 24 | 0.0833 | 0.1538 | N/A | 0.0833 | 0 | 0.1538 | 0.3448 |
| flux_fill | 30 | 0.1 | 0.1818 | N/A | 0.1 | 0 | 0.1818 | 0.2857 |
| full_generation | 360 | 0.5861 | 0.7391 | N/A | 0.5861 | 0 | N/A | N/A |
| gan_face_attribute_edit | 50 | 0.16 | 0.2759 | N/A | 0.16 | 0 | 0.2759 | 0.3871 |
| glide_inpainting | 96 | 0.9896 | 0.9948 | N/A | 0.9896 | 0 | 0.9948 | 0.9948 |
| gpt_image_document_edit | 60 | 0.0833 | 0.1538 | N/A | 0.0833 | 0 | 0.1538 | 0.3099 |
| imagen_editor_inpaint | 56 | 0.9821 | 0.991 | N/A | 0.9821 | 0 | 0.991 | 0.991 |
| none | 840 | 0.6869 | 0.4179 | 0.7175 | 0.075 | 226 | N/A | N/A |
| realistic_tampering | 92 | 0.2609 | 0.4138 | N/A | 0.2609 | 0 | 0.4138 | 0.4138 |
| sd_3_5_large+flux_fill | 23 | 0.0435 | 0.0833 | N/A | 0.0435 | 0 | 0.0833 | 0.2308 |
| sd_3_5_large+sdxl_inpaint | 23 | 0.1304 | 0.2308 | N/A | 0.1304 | 0 | 0.2308 | 0.2963 |
| sdxl_inpaint | 30 | 0.1333 | 0.2353 | N/A | 0.1333 | 0 | 0.2353 | 0.2857 |
| splicing | 39 | 0.9744 | 0.987 | N/A | 0.9744 | 0 | 0.987 | 0.9737 |
| web_image_tampering | 46 | 0.9565 | 0.9778 | N/A | 0.9565 | 0 | 0.9778 | 0.9778 |

- 完整分层（含 era_bin/generator/mask_kind/mask_area_bin/history_seen_unseen 及 A–J 全组）见 `metrics_by_breakdown.csv`、`metrics_by_dataset.csv`、`metrics_by_content.csv`、`metrics_by_truth.csv`。

## 7. 推理成本、资源与协议差异

| 组 | 策略/后端 | 单图耗时(s) | 吞吐(图/h) | 输入tokens均值 | 输出tokens均值 | 峰值显存(GB) |
|---|---|---|---|---|---|---|
| A_probe | 1/single_expert_A | 0.1561 | 20648.06 | N/A | N/A | 2.59 |
| B_trufor | 1/single_expert_B | 0.8159 | 4409.19 | N/A | N/A | 7.25 |
| C_pim | 1/single_expert_C | 0.1686 | 16655.06 | N/A | N/A | 1.64 |
| F_fast | 6/fast_autonomous_A3 | 79.3227 | 241.76 | 31865 | 551.65 | 41.41 |
| G_auto_deep | 4/deep_autonomous_B2 | 139.2361 | 92.9 | 80097.6 | 1648.45 | 47.94 |
| D_fixed_dual | 4/fixed_dual_deep_B2 | 87.4225 | 150.99 | 38204.48 | 946.52 | 38.49 |
| E_fixed_triple | 4/fixed_triple_deep_B2 | 124.2868 | 103.7 | 54761.03 | 1194.51 | 38.49 |
| H_qwen | 4/bare_qwen_single_turn_no_tools | 3.4488 | 3920.47 | 1223.12 | 60.7 | 37.37 |
| I_fakevlm | 1/external_fakevlm_official_hf_llava_16plus4 | 1.5132 | 2309.17 | 586 | 79.96 | 23.54 |
| J_fakeshield | 1/external_fakeshield_dte_dtg_plus_mflm_official_compat | 9.8773 | 364.39 | 137.16 | 297.33 | 31.82 |

- J FakeShield：DTE阶段 batch wall合计 19759.09s（均值 197.59s/批），吞吐 364.39 图/h；单图DTE耗时均值/P50/P90/P95 9.8773/9.9678/11.7605/12.3737s；DTE输入/输出token均值 137.16/297.33；DTE峰值显存(reserved)均值/最大 30.25/31.82GB。
- MFLM阶段：FakeShield official-compatible runtime312: DTG resnet50 per image + DTE-FDM fp16 generate (temp0.2/do_sample/top_p=None/beams1/max1024) ~10.2s/img; MFLM bf16 no-box path only entered samples ~1.0s/img; batch_wall_s_sum/throughput are DTE stage (100 batches); MFLM stage: loc_batches_wall_s_sum=931.581, loc_batches_wall_mean=9.316, loc_infer_n=920, loc_infer_mean_elapsed_s=1.0111, loc_peak_reserved_max=16.789, loc_input_tokens_mean=396.662, loc_output_tokens_mean=401.4; protocol/backend differs from A-I.
- 差异披露：J 为官方FakeShield兼容环境（DTG小模型+DTE-FDM 13B fp16单图生成+按官方路由条件MFLM bf16），模型加载成本分阶段摊薄；I 为单模型 Llava FakeVLM batch16+4 FA2；H/G 为 vLLM c4；F 非vLLM c6；D/E 含固定专家注入；A–E为冻结专家/系统。各模型提示词/任务/轮次/工具/后端差异大，横向差值不能全部归因于模型能力。

## 8. 交付物、校验与边界

- 环境/模型/官方代码/兼容快照：`config/`（含 environment_j.json、model_weight_verification.json、official_code_hashes.json、official_repo_verification.json、compat_summary.json、compat diffs、snapshots、protocol_j.json、dte/mflm_model_load_info.json）。
- 记录与数据：`detection/batches/`（2000检测解释原始记录/traces）、`localization/batches/`与`localization/masks/`（定位记录/原始尺寸PNG掩码）；`analysis/` 下逐图CSV/JSON、A–J综合表、定位专项、解释专项、成本、分层、配对、原始输出、mask manifest、失败与代表案例；Stage1验收报告与轻量审核页 `stage_reports/batch001_validation_j.md`、`review_j/batch001.html`。
- J 完整审核工作台：`review_j/index.html`（原图/GT/预测掩码/叠加/DTG/原始检测解释/定位回答/G深判/I FakeVLM/其他组并排；按数据集/真值/误报/漏检/定位失败/IoU/解释异常/J-G分歧等筛选）；完整性 `workbench_j_integrity.json` missing=0；Node校验PASS checks=48；HTTP加载校验PASS；独立ZIP `benchmark2000_j_review_14203.zip` 60392890B SHA256 `6b947106bbcefd05e34600d014716ad1c3b59544235818a1f513b27b02fc785f`。
- 云端/Git边界：batches/logs/masks/overlays/review_j/ZIP留云端不入Git；轻量config/manifests/analysis/报告/摘要/原始文本与校验入库；未删除历史数据/模型；磁盘保持>8GiB。
- 边界：未改正式Base `ff2f5370`/A–I结果/工作台；未合并main；未SFT；未运行其他外部模型；未触碰/修改FakeShield部署源码权重（只读复用）；自动统计/规则代理不等同人工解释正确率；人工视觉审核留待人工。

## 9. 对 14.203.md 第十节 8 个问题的回答

1. **当前兼容部署能否稳定完成2000图完整推理？** 能。Stage1/2/3完成100/100批、2000/2000检测，定位记录2000/2000（跳过1080，进入定位920，有效掩码906）；失败/推理失败=0，断点续跑通过，峰值显存(reserved)DTE约31.82GB/MFLM约16.79GB，未OOM；兼容修改不影响无框路径计算。
2. **FakeShield 的总体与局部检测表现如何？** 统一总体Acc 0.587/Macro-F1 0.587（Real recall 0.7175，Fake recall 0.5，RealFP 226）；原生局部DTE文字判断 Acc 0.573/F1 0.4748，最终非空掩码严格口径 Acc 0.548/F1 0.4771（空掩码/失败计入SF）；总体受“整图生成G映射Fake但模型原生未篡改判断为Real”口径影响明显，局部T/传统编辑漏检与真实/G误报并存。
3. **在其原生篡改检测任务上的表现如何？** R/T1450：统一总体 Acc 0.6193/Macro-F1 0.6077；局部文字 P/R/F1 0.5891/0.4985/0.54（Acc 0.6193），掩码严格 P/R/F1 0.5589/0.5185/0.5379（Acc 0.5966，SF 8）；T/E800 编辑局部：文字TP 386/800（Recall 0.4825, P 1, F1 0.6509），掩码严格TP 407/800（Recall 0.5088, F1 0.6744）；R/G1200无局部编辑误报：文字FP 440/1200（0.3667），非空掩码FP 499/1200（0.4158）。原生篡改任务上真实底图篡改召回约一半、真实/整图生成局部误报约三至四成；G整图生成多数被判未篡改（局部Not tampered真值下可能正确，但统一总体映射为Fake后记错）。
4. **定位能力相对 TruFor、PIM 和自主深判如何？** 冻结primary783端到端：J bbox IoU 0.1912/mask IoU 0.1583/hit_bbox 0.3346/hit_mask 0.2682；vs B 0.3587/0.3192、C 0.2724/0.2174、D 0.1865/0.1605、E 0.2274/0.1976、G 0.1642/0.1395；条件定位（进入393）IoU 0.3809/0.3153，有效掩码条件（391）IoU 0.3829/0.3169；像素P/R/F1(主口径) 0.2637/0.2066/0.1909。相对关系：显著低于B/C（bbox/mask p≈0），低于E（mask Δ -3.9379pp, p=5.1e-07），与D两端点接近（Δbbox 0.4677pp CI含0，Δmask -0.2278pp p=0.65281678），显著高于G（Δbbox 2.6975pp, p=3.07e-06）。
5. **解释能否有效描述真实编辑对象及位置？** 自动/规则代理：有效解释 1，明确对象词 0.9595，空间位置词 0.9975，具体依据词 0.9995；规则代理不等同人工正确性：阳性无有效掩码 7/826，方位词-掩码质心不一致代理 141/469（0.3006），有效掩码面积>50% 48，文字阴性仍生成非空掩码 87。因此只能确认J产出结构化且含对象/位置/依据词的解释，是否准确描述真实编辑对象与位置需人工视觉审核（sheet pending，未伪造人工结论）。相对I FakeVLM：模板重复率0 vs 0.7765、仅标签0 vs 0.402、异常字符0.0005 vs 0.65，J解释信息量和多样性更好，但仍是规则代理。
6. **检测与定位串联造成了多少误差传播？** 见§4.5：edited800 DTE文字阳性 386/800（0.4825），官方子串跳过 391/800（0.4888）未进入MFLM，进入 409 后空掩码仅 2（进入后有效掩码率 0.9951），端到端有效掩码 407/800（0.5088）；primary783跳过 390/783（0.4981）、进入 393、有效 391（端到端 0.4994）。主损失是检测漏判→官方路由跳过（约49pp），其次空掩码2张；另有 23 张edited文字阴性但因不含官方子串仍进入并全部生成有效掩码。全量：DTE阳性无有效掩码 7/826，空掩码/无SEG/失败 14/0/0，路由不一致 {'consistent_skip_negative': 1080, 'consistent_enter_positive': 826, 'entered_but_text_negative': 94}。
7. **与 FakeVLM、裸 Qwen 和我们的系统相比各有什么优势？** 统一总体（任务迁移口径）J vs I -1.65pp(p=0.32862041, 不显著)、vs H +4.10pp(p=0.00221196, 显著)、vs F -12.40pp、vs G -11.10pp、vs D -12.20pp、vs E -8.80pp；局部掩码严格 J vs H 见§6.4（-0.40pp不显著），vs G +4.65pp（p=0.0017）。J相对I/H的优势是原生检测+结构化解释+像素掩码定位三合一同协议输出（I/H无掩码，I解释仅标签/模板多），且对H统一总体显著更高；J解释更长、模板重复0 vs I 0.7765、仅标签0 vs 0.402。J弱点：统一整图生成口径下总体低于F/G/D/E（比I低1.65pp不显著），局部/定位精度低于B/C/E部分指标，原生篡改漏检/误报高，有空掩码与官方字符串路由不一致，解释仅规则代理尚无人工验证。I优势是单模型图像级、更快（1.51s/图）但无定位；H最轻量但总体弱；F/G/D/E总体更强，其中D/E含固定专家注入、G/F为多轮工具链路，成本/轮次差异大，不能直接等同J单模型外部基线；详见§6。
8. **哪些结果值得用于后续论文和组会展示？** ① J异常/空掩码/路由不一致/解释-掩码矛盾案例（人工复核后）；② J vs G/I/H 的逐图挽回与恶化分层、定位vs TruFor/PIM/自主深判对照与误差传播量化；③ 统一迁移口径 vs 原任务口径差异（G整图生成）；④ 兼容无框部署与严格官方协议（FP16/采样/双模型阶段化）可作为可复现基线；⑤ 分层最差数据集 FFHQ-FM-Diffusion Acc 0.25/最好 DocTamper 1、内容/编辑方式差异及成本显存数据。

- 停止点：§14.203完成并提交推送后停止等待审核；未修改正式Base/A–I，未SFT，未合并main，未运行其他外部模型。

