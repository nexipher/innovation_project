# §14.166 AD-1修复后原200图 A/C/D 深判三组完整对照实验报告

- 生成时间：2026-12-22T05:31:31
- 分支：`codex/deep-inference-acceleration`（基线 `4a0d211f`；AD-1修复提交 `bb01f818`；本轮最终文档提交见 claude_operation_log.md）；未合并 main。
- 固定清单：`sft_data/base200_full_comparison_14142_20261216/samples_200.json` 字节一致副本（sha256 `1801031b…`），原200图原顺序，4批×50（A1–A4→C1–C4→D1–D4），共600次完整深判会话。
- 环境/模型：A=正式 Transformers Python3.12.3/torch2.5.1+cu124/transformers5.14.0；C/D=独立 `/root/autodl-tmp/vllm_env_14164` vLLM0.35.0/torch2.14.0+cu130/transformers5.25.1；Qwen3-VL-8B-Instruct `0c351dd0` 原权重 BF16 greedy temperature0 non-thinking，调查2048/synthesis1024，提示词/工具协议/阈值/专家/FIRST LOOK/LAST CHECK/§14.163修复/AD-1修复/JPEG-q95/匿名路径不变；未迁入§14.145–§14.155策略，未做新200图/SFT。

## 1. AD-1修复与验证

- `utils/evidence_ledger.py` 修复：①显式点名专家子句（即使该子句不是结果断言，如“局部编辑证据明确（TruFor 响应0.765…）”“局部工具 trufor 已测量，其返回…”）正确更新后续逗号子句专家主语；②候选ID列表 `c1、c2、c3` 不再被顿号/逗号拆散，候选范围完整绑定；③括号内解释性候选（如“同区可靠性均低于0.3（c1为0.111…”）不把比较子句候选范围错误缩窄为c1；④合法强候选阈值比较（“响应未达0.75或可靠性未达0.60”、“响应高于0.75的候选”，含未达/未及/不满足等否定比较）识别为规则阈值而非测量值/错误候选字段。
- 新增 `tests/test_engineering_fixes_14166.py`：覆盖§14.164 C1 eb016报告/区域原因原句、§14.165 C1 SD15括号主语句、C1 MNW0814候选列表+强候选阈值句，并保留真实虚构数值、错误专家归属、错误候选、非法阈值反例。
- 回归结果：`scripts/validate_14163_offline.py` §14.163离线回归 **30/30 FP消除、16/16会话、0 unresolved、ledger candidates 0**；`tests/test_engineering_fixes_14166.py` + §14.163相关 + evidence ledger + deep review相关 **105 passed**；全量 `pytest -q` **1998 passed, 6 skipped, 2 warnings in 72.61s**。

## 2. 历史200图与对照基线核对

- **H1 §14.112**：`sft_data/base200_full_comparison_14142_20261216/reference_14112/{per_image.json,summary.json}`。实际为原锁定200图（同 `samples_200.json` 200/200 sample_id/顺序/真值一致，非另一套200图）；旧 Base `176b0368`、RTX4090、deep prompt 40,758 chars/1024、无§14.141独立 natural_report_v3 synthesis；原始统计156/200、弃权17、真图误报9/80、局部Tampered28/60、局部弃权16/60、局部FP12/140、bbox IoU .3196、调用532、均调用2.66、轮次5.44、elapsed总16,045.8s；原始结果保留（`reference_14112/summary.json`、`per_image.json`）。本轮按与H2/A/C/D统一口径重算H1局部correct=125/200、overall156/200、局部Uncertain总47（1条local=None按Uncertain弃权计入，已在表注说明），与历史报告总体/局部关键数一致。
- **H2 §14.142**：`sft_data/base200_full_comparison_14142_20261216/{per_image.json,summary.json}` 的 `G_auto_deep`（正式main Base `5d8e603a`、RTX4080 SUPER 32GB、3工具deep prompt 44,569 chars/2048 + 独立 synthesis natural_report_v3 1024、v2.1修正统计）：overall150/200、局部125/200、联合109/200、bbox IoU .3833/hit .5167、原summary本地Tampered33/60、FP11/140、局部弃权edited14；历史summary/per_image保留不重跑。
- H1/H2/A/C/D均同200 sample_id/真值；H1/H2配对可逐图比较（但配置/版本/GPU差异需注明）。H1/H2原始traces仅从历史git分支只读提取（不重跑模型）；摘取行为数据见 `history/H1_behavior.json`、`history/H2_behavior.json`。
- 专家缓存：main缺失的40 MNW+40 Columbia输入图及20 Columbia masks已从历史commit `fc30a6d8`原样恢复（100文件、39MB）；PROBE缓存合并§14.142 batch1–4 probes 200/200且与H2 per_image probe_score 200/200精确一致（sha `9ad7f029…`）；TruFor/PIM复用 `sft_data/five_dataset_200_20261208/cache`（详见 `expert_cache/verification.json`）200/200缓存key命中、TruFor权重sha `ac1d90e3…`/recipe `trufor-v1/trufor_ph3/0.5`、PIM权重sha `ee57e86d…`/`pim-v1`；A/C/D共享完全相同测量（TruFor npz持久值与H2 per_image最大差异3.2e-4、PIM高响应面积最大差异3.1e-5，属于数值/uint8量化差；同缓存内A/C/D完全一致）。模型只在主动调用专家时读取对应证据。

## 3. 五组深判横向对照（H1、H2、A、C、D）

### 3.1 总体真假判断

| 组 | n | 正确 | Accuracy | BalAcc | Precision | Recall | F1 | 真图FP/80 | 假→真/120 | 真图弃权 | 假图弃权 | 总体弃权率 | 非弃权准确率 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 200 | 156 | 0.7800 | 0.7812 | 0.9118 | 0.7750 | 0.8378 | 9/80 (0.1125) | 18/120 (0.15) | 8 | 9 | 0.0850 | 0.8525 |
| H2 | 200 | 150 | 0.7500 | 0.7417 | 0.9126 | 0.7833 | 0.8430 | 9/80 (0.1125) | 16/120 (0.1333) | 15 | 10 | 0.1250 | 0.8571 |
| A | 200 | 162 | 0.8100 | 0.8125 | 0.9231 | 0.8000 | 0.8571 | 8/80 (0.1) | 14/120 (0.1167) | 6 | 10 | 0.0800 | 0.8804 |
| C | 200 | 156 | 0.7800 | 0.7771 | 0.9048 | 0.7917 | 0.8444 | 10/80 (0.125) | 17/120 (0.1417) | 9 | 8 | 0.0850 | 0.8525 |
| D | 200 | 160 | 0.8000 | 0.8021 | 0.9314 | 0.7917 | 0.8559 | 7/80 (0.0875) | 18/120 (0.15) | 8 | 7 | 0.0750 | 0.8649 |

### 3.2 局部编辑判断

| 组 | 局部正确 | localAcc | Precision | Recall | F1 | 编辑Tampered/60 | 未编辑FP/140 | 编辑局部弃权率 | 未编辑局部弃权率 | 局部测量覆盖 | 已测局部正确率 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 125 | 0.6250 | 0.7000 | 0.4667 | 0.5600 | 28/60 (0.4667) | 12/140 (0.0857) | 0.2667 | 0.2214 | 1.0 (200/200) | 0.625 (125/200) |
| H2 | 125 | 0.6250 | 0.7500 | 0.5500 | 0.6346 | 33/60 (0.55) | 11/140 (0.0786) | 0.2333 | 0.2643 | 1.0 (200/200) | 0.625 (125/200) |
| A | 130 | 0.6500 | 0.7778 | 0.5833 | 0.6667 | 35/60 (0.5833) | 10/140 (0.0714) | 0.1000 | 0.2500 | 1.0 (200/200) | 0.65 (130/200) |
| C | 128 | 0.6400 | 0.6905 | 0.4833 | 0.5686 | 29/60 (0.4833) | 13/140 (0.0929) | 0.2500 | 0.2000 | 1.0 (200/200) | 0.64 (128/200) |
| D | 127 | 0.6350 | 0.7895 | 0.5000 | 0.6122 | 30/60 (0.5) | 8/140 (0.0571) | 0.2000 | 0.2500 | 1.0 (200/200) | 0.635 (127/200) |

### 3.3 联合判断与Uncertain组合

| 组 | 同时正确 | 同时正确率 | 总体正确局部未对 | 总体未对局部正确 | 两者均未对 | 均Uncertain | 总体Uncertain(总) | 局部Uncertain(总) | 总体正确局部弃权 | 总体弃权局部正确 |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 111 | 0.5550 | 45 | 14 | 30 | 13 | 17 | 47 | 28 | 3 |
| H2 | 109 | 0.5450 | 41 | 16 | 34 | 15 | 25 | 51 | 28 | 10 |
| A | 115 | 0.5750 | 47 | 15 | 23 | 7 | 16 | 41 | 31 | 6 |
| C | 114 | 0.5700 | 42 | 14 | 30 | 11 | 17 | 43 | 25 | 5 |
| D | 113 | 0.5650 | 47 | 14 | 26 | 9 | 15 | 47 | 34 | 5 |

3×3组合矩阵（overall状态×local状态，含error与abstain细分）见 `five_group_comparison.md` §3及 `five_group_comparison.json`。

### 3.4 空间定位

| 组 | 全部编辑bbox/mask/hit | 判Tampered n/bbox/mask/hit | Uncertain保留框 n/有框n/bbox/mask | 未编辑Uncertain保留框样本数 |
|---|---|---|---|---|
| H1 | 0.3196/0.2732/0.4167 | 28/0.6848/0.5855/0.8929 | 16/0/0.0/0.0 | 0 |
| H2 | 0.3833/0.3446/0.5167 | 33/0.6717/0.6039/0.9091 | 14/1/0.0/0.0 | 0 |
| A | 0.36/0.3233/0.5 | 35/0.6035/0.5425/0.8286 | 6/1/0.0799/0.0686 | 3 |
| C | 0.3355/0.2996/0.4333 | 29/0.6941/0.6198/0.8966 | 15/0/0.0/0.0 | 0 |
| D | 0.332/0.2908/0.45 | 30/0.664/0.5816/0.9 | 12/0/0.0/0.0 | 0 |

口径：本200图含60张真编辑图（40真实底图编辑+20 AI生成底图编辑），全部编辑图zero-imputed分母60；无有效区域/未输出框记0；命中=best bbox IoU≥0.1；mask-pixel IoU=预测bbox栅格化mask与真值mask的IoU；Uncertain保留候选框按模型最终Uncertain时仍输出的suspicious_regions统计。

### 3.5 分数据集与四类图片类型

完整分项表见 `five_group_comparison.md` §5（每组的GenImage/MNW/AutoSplice/Columbia/EditBench与真实未编辑/纯AI生成/真实底图篡改/AI生成底图篡改）。

## 4. 逐图配对差异与统计检验

| pair | 总体旧→新/Δ/p | 局部旧→新/Δ/p | 联合旧→新/Δ/p | 总体变化大类 | 局部变化大类 | 标签变化/bbox变化 |
|---|---|---|---|---|---|---|
| H1_vs_H2 | 156→150 Δ-0.03 p=0.344928 CI[-0.08,0.02] | 125→125 Δ0.0 p=1.0 CI[-0.08,0.08] | 111→109 Δ-0.01 p=0.902159 CI[-0.09,0.07] | {"unchanged_correct": 66, "unchanged_error": 17, "correct_to_abstain": 12, "unchanged_abstain": 8, "abstain_to_correct": 6, "correct_to_error": 5, "error_to_correct": 5, "error_to_abstain": 5, "abstain_to_error": 3} | {"correct_to_abstain": 28, "abstain_to_correct": 22, "unchanged_correct": 18, "unchanged_abstain": 17, "error_to_correct": 12, "unchanged_error": 10, "abstain_to_error": 8, "correct_to_error": 6, "error_to_abstain": 6} | 36/32 |
| H2_vs_A | 150→162 Δ0.06 p=0.028959 CI[0.01,0.11] | 125→130 Δ0.025 p=0.608921 CI[-0.05,0.1] | 109→115 Δ0.03 p=0.496617 CI[-0.045,0.1] | {"unchanged_correct": 58, "unchanged_error": 15, "abstain_to_correct": 13, "unchanged_abstain": 9, "error_to_correct": 6, "error_to_abstain": 4, "correct_to_error": 4, "correct_to_abstain": 3, "abstain_to_error": 3} | {"abstain_to_correct": 27, "correct_to_abstain": 22, "unchanged_abstain": 16, "unchanged_error": 15, "unchanged_correct": 12, "abstain_to_error": 8, "correct_to_error": 6, "error_to_correct": 6, "error_to_abstain": 3} | 33/28 |
| A_vs_C | 162→156 Δ-0.03 p=0.210114 CI[-0.07,0.01] | 130→128 Δ-0.01 p=0.882996 CI[-0.075,0.055] | 115→114 Δ-0.005 p=1.0 CI[-0.065,0.055] | {"unchanged_correct": 57, "unchanged_error": 19, "unchanged_abstain": 7, "correct_to_abstain": 7, "abstain_to_correct": 5, "abstain_to_error": 4, "correct_to_error": 4, "error_to_abstain": 3} | {"abstain_to_correct": 21, "correct_to_abstain": 21, "unchanged_error": 19, "unchanged_abstain": 13, "unchanged_correct": 12, "error_to_abstain": 9, "abstain_to_error": 7, "correct_to_error": 3, "error_to_correct": 1} | 23/22 |
| A_vs_D | 162→160 Δ-0.01 p=0.823803 CI[-0.055,0.035] | 130→127 Δ-0.015 p=0.804317 CI[-0.095,0.065] | 115→113 Δ-0.01 p=0.893853 CI[-0.085,0.065] | {"unchanged_correct": 65, "unchanged_error": 15, "unchanged_abstain": 7, "correct_to_error": 6, "abstain_to_correct": 5, "correct_to_abstain": 5, "abstain_to_error": 4, "error_to_correct": 4, "error_to_abstain": 3} | {"correct_to_abstain": 29, "abstain_to_correct": 24, "unchanged_error": 17, "unchanged_abstain": 13, "unchanged_correct": 10, "error_to_correct": 7, "error_to_abstain": 5, "correct_to_error": 5, "abstain_to_error": 4} | 27/26 |
| C_vs_D | 156→160 Δ0.02 p=0.541256 CI[-0.03,0.07] | 128→127 Δ-0.005 p=1.0 CI[-0.08,0.07] | 114→113 Δ-0.005 p=1.0 CI[-0.075,0.065] | {"unchanged_correct": 59, "unchanged_error": 18, "abstain_to_correct": 8, "unchanged_abstain": 7, "error_to_correct": 6, "correct_to_abstain": 5, "correct_to_error": 5, "error_to_abstain": 3, "abstain_to_error": 2} | {"correct_to_abstain": 26, "abstain_to_correct": 25, "unchanged_error": 15, "unchanged_abstain": 11, "unchanged_correct": 11, "error_to_abstain": 10, "abstain_to_error": 7, "correct_to_error": 4, "error_to_correct": 4} | 29/21 |
| H1_vs_A | 156→162 Δ0.03 p=0.286279 CI[-0.015,0.08] | 125→130 Δ0.025 p=0.625407 CI[-0.055,0.105] | 111→115 Δ0.02 p=0.698883 CI[-0.055,0.095] | {"unchanged_correct": 68, "unchanged_error": 16, "abstain_to_correct": 9, "unchanged_abstain": 6, "error_to_abstain": 6, "error_to_correct": 5, "correct_to_abstain": 4, "correct_to_error": 4, "abstain_to_error": 2} | {"correct_to_abstain": 26, "abstain_to_correct": 24, "unchanged_correct": 14, "unchanged_error": 13, "unchanged_abstain": 12, "error_to_correct": 12, "abstain_to_error": 11, "correct_to_error": 5, "error_to_abstain": 3} | 30/32 |
| H2_vs_D | 150→160 Δ0.05 p=0.110184 CI[-0.005,0.105] | 125→127 Δ0.01 p=0.908777 CI[-0.075,0.095] | 109→113 Δ0.02 p=0.712231 CI[-0.06,0.1] | {"unchanged_correct": 62, "unchanged_error": 15, "abstain_to_correct": 14, "error_to_correct": 7, "unchanged_abstain": 7, "correct_to_error": 6, "correct_to_abstain": 5, "abstain_to_error": 4, "error_to_abstain": 3} | {"abstain_to_correct": 32, "correct_to_abstain": 28, "unchanged_abstain": 13, "unchanged_correct": 11, "unchanged_error": 11, "correct_to_error": 9, "error_to_correct": 7, "abstain_to_error": 6, "error_to_abstain": 6} | 39/31 |

- McNemar为双侧精确二项检验；bootstrap为配对样本级10,000次(seed 20261221)，置信区间为Δ(new−old)的2.5%–95%分位；H1 vs H2不能完全归因模型（版本/提示/GPU/配置不同）；C组只跑一次，其运行波动性参考§14.162–§14.165历史重复性数据，不能将C单次与A差异直接归因为固定退化。
- 关键退化/改善样本、first divergence（实际trace model_calls原始输出首次不同调用/轮次/字符位置）、报告片段与强证据未采纳案例见 `cases.md` 与 `paired_stats.json`。

### 4.1 首次分歧与变化归因统计

| pair | 变化/状态变化样本 | 总体标签变 | 局部标签变 | bbox变 | 首调同prompt且call0分歧 | 首调prompt不同或call>0分歧 | 同工具路径局部标签变 | 任一证据非pass | format_retry不同 | order不同 |
|---|---|---|---|---|---|---|---|---|---|---|
| H1_vs_H2 | 127 | 36 | 82 | 32 | 0 | 127 | 30 | 21 | 19 | 82 |
| H2_vs_A | 115 | 33 | 72 | 28 | 106 | 9 | 49 | 8 | 19 | 32 |
| A_vs_C | 106 | 23 | 62 | 22 | 105 | 1 | 45 | 7 | 21 | 29 |
| A_vs_D | 114 | 27 | 74 | 26 | 113 | 1 | 51 | 8 | 21 | 30 |
| C_vs_D | 113 | 29 | 76 | 21 | 110 | 3 | 58 | 6 | 14 | 25 |
| H1_vs_A | 120 | 30 | 81 | 32 | 0 | 120 | 30 | 19 | 25 | 76 |
| H2_vs_D | 123 | 39 | 88 | 31 | 119 | 4 | 59 | 10 | 19 | 34 |

- 归因口径：first diff取自实际trace `metadata.model_calls[].raw_output`。A vs D：113/115个变化样本首调prompt一致且call0原始输出即分歧，结合§14.164/§14.165 BI on固定请求/Agent 12/12确定性，属于**后端固定输出偏移**而非随机波动。A vs C：105/106同样首调prompt一致、call0即分歧，但C为单次BI off运行，结合§14.165 C1/C2重复（总体标签一致49/60、raw/token 0/60）及§14.164固定请求BI off token一致27/150=18%，差异是**vLLM共享运行时偏移+BI off运行非确定性**的混合（且C与D在21个样本上输出相同而与A不同），不能直接归因为固定退化。C vs D：同环境同prompt仅BI开关，110/113变化样本首调prompt一致、call0即分歧，属于BI off/on数值路径差异。H2 vs A：106/115变化样本首调prompt一致即输出分歧，反映工程版本/运行环境（RTX4080→4090/后端/基础提交）差异；H1 vs H2、H1 vs A首调prompt本身不同（0个same），主要来自旧Base/prompt/无独立synthesis。
- 同工具路径（order相同）仍发生局部标签改变：A vs D 51例、A vs C 45例、C vs D 58例、H2 vs A 49例、H1 vs H2 30例，说明大量差异不是工具调用顺序/专家测量不同，而是**模型证据采纳/裁决融合**对同一测量在不同token轨迹下的不同解读；含controller修正/格式重试不同者A-D 21例、A-C 21例、C-D 14例。

### 4.2 代表性个案与归因（对话/工具证据/最终报告对照，完整列表见 `cases.md`）

- **后端固定输出偏移（A vs D/C，同证据不同裁决）**：`mnw__DIV2K_valid_HR__0896__q95`（真值Real/Not tampered）— H1/H2/A均Real/Not tampered正确；C与D均Fake/Tampered并输出bbox `[192,799,933,1000]`，A→D首次分歧在turn1/call0字符106（prompt SHA相同）；相同PROBE低分0.0269、TruFor 0.5019与相同c1证据下，A报告称响应区域“与原图内容吻合”判Not tampered，C/D将c1视为强响应判Tampered，导致未编辑真图FP。`columbia__canong3_canonxt_sub_25__edited`（真值Fake/Tampered）— H1/H2/A/C均Fake/Tampered且bbox `[0,0,1000,490]`与真值高IoU(~0.997)；D为Real/Uncertain、bbox空，报告称“无具体结构可解释其位置和形状”并触发强候选未采纳（strong_candidates_not_adopted=1）。`autosplice__60340__authentic`（真值Real/Not tampered）— H1/H2/A/C正确Real/Not tampered；D为Uncertain/Not tampered，报告称“未建立真实确证”，属D固定偏移导致的correct→abstain（同prompt call0字符95分歧），无tool差异或证据检查失败。
- **证据采纳/融合差异（强证据被肉眼/原图自然外观否决）**：`autosplice__71618__edited`（真值Fake/Tampered）— H1/H2正确Fake/Tampered且bbox `[289,0,703,296]`；A为Real/Uncertain（保留同bbox）、C/D为Real/Uncertain或Real/Not tampered，三组均strong_candidates_not_adopted=1；A调用probe+trufor+pim，报告承认TruFor/PIM在鱼头部高响应但称“原图内容自然，无具体结构能解释热区，无法确认”，属**模型证据融合/否决强证据**而非专家未测。`eb_gen_111_sawfish__edited`（真值Fake/Tampered）— H1 Uncertain/Not tampered、H2 Uncertain/Uncertain、A Uncertain/Uncertain（均未采纳强候选；A报告称TruFor/PIM右下角水印区域强响应“可被水印结构解释”），C/D为Real/Not tampered（直接否决），展示同一共享强测量下不同后端的采纳/弃权差异。`eb_gen_043_letter_style_painting__edited`（真值Fake/Tampered）— H2正确Fake/Tampered bbox `[915,864,1000,993]`；A/C/D均Fake/Not tampered且强候选未采纳（A strong=2且strong_not_adopted_not_discussed=2，C/D strong=1），报告把右下角水印视为非内容结构；属强证据/排除规则与融合策略问题。`columbia__nikond70_canonxt_sub_07__edited`（真值Fake/Tampered）— H1/A/C错判Real/Not tampered（A/C报告称书脊模糊可解释，strong未采纳=1），H2/D正确Fake/Tampered bbox `[778,0,1000,682]`；A→D call0字符78分歧、相同prompt/证据，说明采纳差异可跨后端摆动。
- **专家误判/定位偏差与工具限制**：`genimage__Real__83014981-96c4-4799-a074-22552aff84e3__q95`（真值Real/Not tampered）A误判Fake/Tampered bbox `[534,926,833,1000]`（TruFor异常图高响应高可靠性被采纳），D正确Real/Not tampered（称原图可解释）；`columbia__nikond70_canonxt_sub_07__edited`的bbox `[778,0,1000,682]`与真值高IoU说明部分失败是采纳/否决而非定位错误；`autosplice__71618__edited` A保留相同bbox `[289,0,703,296]`但结论为Real/Uncertain，属结论/采纳而非定位。
- **运行非确定性 vs 固定偏移（C组）**：C单次运行相对A/D出现26个A==D但C不同的样本（如`autosplice__64375__edited` A/D正确Fake/Tampered而C Fake/Uncertain；`columbia__canonxt_kodakdcs330_sub_18__authentic` A/D正确Real/Not tampered而C Uncertain/Not tampered；`mnw__Google_Imagen4__Google_Imagen4_71976a05222e4b96a8961153e__q95` A/D Fake/Uncertain而C误判Fake/Tampered），与§14.165 C1/C2逐样本标签/原文变化一致，支持BI off不确定性；同时C与D在21个样本上相同而A不同，说明vLLM后端共享偏移也贡献C-A差异，不能把C单次所有差异归为随机。D单次本实验不直接证明自身重复，但§14.165 D1/D2逆序12/12一致、§14.164 BI on 12图4轮固定一致提供跨会话重复性证据；本轮未再重复D全200图。
- **格式/证据检查/控制器干预**：600次会话0推理失败；A/C/D证据非pass分别6/6/4次（failed 4/4/3，pass_after_correction 2/2/1），finding kinds以`unsupported_rule_threshold`、`fabricated_value`（合法强档阈值措辞）、`misattributed_value`（四舍五入/字段口径）为主，另有`structured_region_citation`/`fabricated_expert_result`；大部分为检查器启发式残留误报（如“接近阈值（0.580）”“未达到强档（0.75）”“低于阈值（0.4109）”），未改变最终标签但触发控制器纠错回合；详见§5及KNOWN_ISSUES。真正由工具/专家误差或证据采纳导致的差异需与这些控制器修正区分。

## 5. 专家自主调用与裁决过程

| 组 | PROBE/TruFor/PIM | 总调用/均 | 首调(P/T/P) | 单/双/三调用 | 均轮次 | PIM首调/复核/总(after_trufor) | LAST CHECK触发样本/次数/补测 | 格式重试/截断/重复/结构修复 | 证据失败/非pass | 最终标签冲突finding | 证据finding kinds | vvf | 预算耗尽 | 独立synthesis完成 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 198/200/134 | 532/2.66 | 198/2/0 | 2/64/134 | 5.4400 | 0/134/134 (after_trufor=134) | 193/348/190 | 27/0/None/0 | 19/23 | 0 | {'fabricated_value': 8, 'same_region_citation': 25, 'misattributed_value': 24, ' | 0 | 9 | N/A |
| H2 | 193/200/24 | 417/2.085 | 193/7/0 | 7/169/24 | 4.8950 | 0/24/24 (after_trufor=24) | 194/440/191 | 22/17/None/None | 3/6 | 0 | {'misattributed_value': 3, 'unsupported_rule_threshold': 3, 'misattributed_field | 0 | 1 | 200/1.0 |
| A | 189/200/22 | 411/2.055 | 189/11/0 | 11/167/22 | 4.8550 | 0/22/22 (after_trufor=22) | 193/421/186 | 22/22/22/0 | 4/6 | 0 | {'unsupported_rule_threshold': 4, 'fabricated_value': 3, 'misattributed_value':  | 0 | 0 | 200/1.0 |
| C | 193/200/17 | 410/2.05 | 193/7/0 | 7/176/17 | 4.9000 | 0/17/17 (after_trufor=17) | 191/445/190 | 22/22/22/0 | 4/6 | 0 | {'unsupported_rule_threshold': 6, 'fabricated_value': 2, 'fabricated_expert_resu | 0 | 0 | 200/1.0 |
| D | 194/200/18 | 412/2.06 | 194/6/0 | 6/176/18 | 4.8800 | 0/18/18 (after_trufor=18) | 195/445/192 | 18/18/18/0 | 3/4 | 0 | {'fabricated_value': 1, 'unsupported_rule_threshold': 2, 'misattributed_value':  | 0 | 0 | 200/1.0 |

局部证据采纳审计（真值Tampered 60张；强候选按审计字段）：

| 组 | 局部已测 | 采纳Tampered | 已测未采纳 | 强候选样本 | 强候选未采纳样本 | 强未采纳样本列表(前12) |
|---|---|---|---|---|---|---|
| H1 | 60 | 28 | 32 | N/A | N/A | N/A |
| H2 | 60 | 33 | 27 | 31 | 7 | columbia__nikond70_canonxt_sub_06__edited, eb_gen_104_llama__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__53270__edited, columbia__canonxt_kodakdcs330_sub_01__edited, eb_gen_073_dog__edited |
| A | 60 | 35 | 25 | 30 | 6 | columbia__nikond70_canonxt_sub_07__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__71618__edited, eb_gen_043_letter_style_painting__edited, eb_gen_073_dog__edited |
| C | 60 | 29 | 31 | 32 | 9 | autosplice__64375__edited, autosplice__47470__edited, columbia__nikond70_canonxt_sub_07__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__71618__edited, autosplice__53270__edited, eb_gen_043_letter_style_painting__edited, eb_gen_073_dog__edited |
| D | 60 | 30 | 30 | 31 | 8 | columbia__canong3_canonxt_sub_25__edited, autosplice__63062__edited, autosplice__47470__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__71618__edited, columbia__canong3_nikond70_sub_14__edited, eb_gen_043_letter_style_painting__edited |

共享专家测量子集上的最终裁决（TruFor响应高且同区可靠性≥0.60 n=57；TruFor&PIM同区双专家高响应n=109；PIM高响应）：

**TruFor高响应+高可靠性(>=0.60)（n=57，真编辑/未编辑=31/26）**

| 组 | 最终Tampered/率 | Not tampered | Uncertain | 真编辑检出/率 | 未编辑FP/率 |
|---|---|---|---|---|---|
| H1 | 24/0.4211 | 23 | 10 | 20/0.6452 | 4/0.1538 |
| H2 | 26/0.4561 | 21 | 10 | 22/0.7097 | 4/0.1538 |
| A | 28/0.4912 | 20 | 9 | 24/0.7742 | 4/0.1538 |
| C | 25/0.4386 | 20 | 12 | 21/0.6774 | 4/0.1538 |
| D | 26/0.4561 | 22 | 9 | 23/0.7419 | 3/0.1154 |

**TruFor&PIM同区双专家高响应（n=109，真编辑/未编辑=50/59）**

| 组 | 最终Tampered/率 | Not tampered | Uncertain | 真编辑检出/率 | 未编辑FP/率 |
|---|---|---|---|---|---|
| H1 | 34/0.3119 | 49 | 26 | 27/0.54 | 7/0.1186 |
| H2 | 39/0.3578 | 43 | 27 | 31/0.62 | 8/0.1356 |
| A | 38/0.3486 | 51 | 20 | 33/0.66 | 5/0.0847 |
| C | 35/0.3211 | 52 | 22 | 28/0.56 | 7/0.1186 |
| D | 32/0.2936 | 53 | 24 | 28/0.56 | 4/0.0678 |

**PIM高响应（n=180，真编辑/未编辑=59/121）**

| 组 | 最终Tampered/率 | Not tampered | Uncertain | 真编辑检出/率 | 未编辑FP/率 |
|---|---|---|---|---|---|
| H1 | 40/0.2222 | 99 | 41 | 28/0.4746 | 12/0.0992 |
| H2 | 42/0.2333 | 94 | 44 | 33/0.5593 | 9/0.0744 |
| A | 42/0.2333 | 99 | 39 | 35/0.5932 | 7/0.0579 |
| C | 40/0.2222 | 102 | 38 | 29/0.4915 | 11/0.0909 |
| D | 36/0.2 | 99 | 45 | 30/0.5085 | 6/0.0496 |

重点问题回答（基于上表及 `behavior_adoption.md`，数值为200图实测）：

1. **不同推理后端是否影响模型自主选择专家**：会轻微影响但总体路径高度一致。总调用A/C/D=411/410/412（均值2.055/2.050/2.060），H2=417(2.085)、H1=532(2.660)；首调PROBE/TruFor/PIM：A 189/11/0、C 193/7/0、D 194/6/0（H2 193/7/0、H1 198/2/0）；单/双/三专家样本：A 11/167/22、C 7/176/17、D 6/176/18；PIM全部为第三位、100%在TruFor之后（A/C/D 22/17/18样本，H2 24，H1 134），无PIM首调。A/C/D与D/H2差异主要体现在少数样本是否调用PIM或跳过PROBE先调TruFor；配对order变化A→D 30例、A→C 29例、C→D 25例、H2→A 32例，说明后端token轨迹影响少量补测/复核路径。
2. **TruFor高响应、高可靠性证据采纳**：共享子集TruFor high_response且同区reliability>=0.60共n=57（真编辑31/未编辑26）。最终判Tampered/真编辑检出/未编辑FP：A 28 (49.1%) / 24/31 (77.4%) / 4/26 (15.4%)；D 26 (45.6%) / 23/31 (74.2%) / 3/26 (11.5%)；C 25 (43.9%) / 21/31 (67.7%) / 4/26；H2 26 (45.6%) / 22/31 (71.0%) / 4/26；H1 24 (42.1%) / 20/31 (64.5%) / 4/26。即使该高响应高可靠子集仍有约9-12例Uncertain及20-22例Not tampered（A为20 Not tampered+9 Uncertain=29/57未判Tampered），真编辑中7-11例未采纳为Tampered，说明瓶颈在模型采纳/融合而非专家未测；A在该子集真编辑检出最高(77.4%)但仍不充分，强候选未采纳审计见§5采纳表与§4.2。
3. **两位局部专家同区响应如何裁决**：共享测量TruFor&PIM高响应同区n=109（真编辑50/未编辑59）。最终Tampered/真编辑检出/未编辑FP：A 38 (34.9%) / 33/50 (66.0%) / 5/59 (8.5%)；C 35 (32.1%) / 28/50 (56.0%) / 7/59 (11.9%)；D 32 (29.4%) / 28/50 (56.0%) / 4/59 (6.8%)；H2 39 (35.8%) / 31/50 (62.0%) / 8/59 (13.6%)；H1 34 (31.2%) / 27/50 (54.0%) / 7/59 (11.9%)。candidate_adoption_audit中two_local_same_region_support样本数H2/A/C/D=7/8/5/3，但并非全部被采纳（如`autosplice__71618__edited` A/C/D均未采纳，`eb_gen_111_sawfish__edited` A/C/D不同）；双专家同区强响应仍有17-22/50真编辑未判Tampered，且部分未编辑被判Tampered，说明同区双证据并未稳定转化为Tampered裁决。
4. **PIM复核是否挽回漏检或减少误报**：PIM在所有组均为TruFor/Probe之后的第三位复核，调用样本A22/C17/D18/H2 24/H1 134。PIM调用子集整体正确率明显偏低（A 12/22=54.5%、C 8/17=47.1%、D 13/18=72.2%、H2 9/24=37.5%），主要为困难/模糊样本；PIM调用子集真编辑检出A 2/6(33.3%)、C 2/3(66.7%)、D 0/2(0%)、H2 0/2(0%)，未调用子集真编辑检出A 33/54(61.1%)、C 27/57(47.4%)、D 30/58(51.7%)、H2 33/58(56.9%)；A PIM调用子集未编辑FP 0/16、D 1/16(6.25%)，C 2/14(14.3%)。H2历史pre/post字段仅24次复核中0例verdict改变、2例局部改变（`columbia__canonxt_kodakdcs330_sub_05__authentic`与`columbia__canong3_nikond70_sub_07__authentic`，均为Real/Not tampered真实未编辑最终），未观察到新增Tampered挽回或总体改变；A/C/D无pre/post字段。结论：PIM复核收益有限，主要用于困难/矛盾复核，不能依赖其系统性挽回漏检或降FP。
5. **模型是否因肉眼观察不到编辑而否决强证据**：是，且是核心瓶颈。真编辑60中强候选存在样本A30/C32/D31/H2 31，强候选未采纳样本A6/C9/D8/H2 7（H1无审计字段）；未采纳归因含specific_rule_hit/exclusion_basis_only/other_reference/not_discussed。报告原文反复以“原图内容自然”“无具体结构能解释热区”“水印结构可解释/非内容结构”“无明显可见编辑痕迹”为由保留Not tampered或Uncertain（如`autosplice__71618__edited`：TruFor+PIM在鱼头部高响应，A仍Real/Uncertain、C Real/Uncertain、D Real/Not tampered；`eb_gen_111_sawfish__edited`、`eb_gen_018_letter_style_real__edited`、`eb_gen_043_letter_style_painting__edited`等），其中部分水印/自然结构理由可能符合既有排除规则，但当真实Tampered被肉眼/自然外观否决即造成漏检；需区分合理排除规则与过度肉眼否决，策略优化应聚焦强证据采纳与融合（§4.2）。
6. **额外调用专家的收益与成本**：按最终调用数分层：1专家样本（A11、C7、D6、H2 7）总体正确率均100%（多为容易真/生成样本）；2专家样本总体正确率A 139/167=83.2%、C 141/176=80.1%、D 141/176=80.1%、H2 134/169=79.3%；3专家（含PIM）样本总体正确率A 12/22=54.5%、C 8/17=47.1%、D 13/18=72.2%、H2 9/24=37.5%（H1 101/134=75.4%），且耗时显著更高（A均值77.8→106.4s，C71.5→89.5s，D147.2→174.6s）。3专家子集正确率低主要是选择偏差（模型只在困难/不确定处补测PIM），不能据此做因果推断；额外PIM调用在当前并未证明平均增益，而对已高响应强候选样本继续调用PIM也未改善采纳（强未采纳分别6/9/8）。成本上相对固定三专家E（600调用/均3）自主A/C/D均约410-412调用（节省约31%调用）且FP 10/13/8远低于E 38/140；但相对固定双专家D_fixed_dual（400调用/均2）无调用节省（A/C/D均约2.05，PIM仅覆盖9-11%样本），且A局部正确130低于固定双150（因未编辑局部弃权35 vs 12）；固定三TP43/60高于A35但FP38且总体153低于A162。故额外调用收益取决于是否把有限补测用于带来采纳改变的样本，单纯增加调用不等于增益。

## 6. 历史七组扩展横向对照

| 组 | 总体正确/率 | 总体弃权 | 总体P/R/F1 | BalAcc | 局部正确/率 | 局部TP/FP | 局部编辑弃权 | 局部P/R/F1 | 调用总数/均 | 均轮次 | 耗时总/均s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| §14.142_A_probe | 147/0.735 | 0 | 0.9036/0.625/0.7389 | 0.7625 | N/A | N/A | N/A | N/A | N/A | N/A | 157.838/0.7892 |
| §14.142_B_trufor | N/A | N/A | N/A | N/A | 163/0.815 | 39/16 | 0 | 0.7091/0.65/0.6783 | N/A | N/A | 1525.688/7.6284 |
| §14.142_C_pim | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | 66.583/0.3329 |
| §14.142_D_fixed_dual | 161/0.805 | 9 | 0.8818/0.8083/0.8435 | 0.8042 | 150/0.75 | 34/12 | 4 | 0.7391/0.5667/0.6415 | 400/2 | 3.9100 | 11557.1/57.7855 |
| §14.142_E_fixed_triple | 153/0.765 | 2 | 0.7846/0.85/0.816 | 0.7437 | 132/0.66 | 43/38 | 5 | 0.5309/0.7167/0.6099 | 600/3 | 4.9600 | 18357.89/91.7895 |
| §14.142_F_fast | 160/0.8 | 16 | 0.9048/0.7917/0.8444 | 0.8021 | N/A | N/A | N/A | N/A | 323/1.615 | 3.2000 | 6135.56/30.6778 |
| §14.142_G_auto_deep (H2) | 150/0.75 | 25 | 0.9126/0.7833/0.843 | 0.7417 | 125/0.625 | 33/11 | 14 | 0.75/0.55/0.6346 | 417/2.085 | 4.8950 | 22075.91/110.3795 |
| §14.112_auto_deep (H1) | 156/0.78 | 17 | 0.9118/0.775/0.8378 | 0.7812 | 125/0.625 | 28/12 | 16 | 0.7/0.4667/0.56 | 532/2.66 | 5.4400 | 16045.8/80.23 |
| §14.166_A | 162/0.81 | 16 | 0.9231/0.8/0.8571 | 0.8125 | 130/0.65 | 35/10 | 6 | 0.7778/0.5833/0.6667 | 411/2.055 | 4.8550 | 15836.123/78.684 |
| §14.166_C | 156/0.78 | 17 | 0.9048/0.7917/0.8444 | 0.7771 | 128/0.64 | 29/13 | 15 | 0.6905/0.4833/0.5686 | 410/2.05 | 4.9000 | 3772.975/71.574 |
| §14.166_D | 160/0.8 | 15 | 0.9314/0.7917/0.8559 | 0.8021 | 127/0.635 | 30/8 | 12 | 0.7895/0.5/0.6122 | 412/2.06 | 4.8800 | 7695.762/147.27 |

- 单专家按实际任务能力：A_probe只有总体真假（147/200，Acc .735，BalAcc .7625），局部N/A；B_trufor只有图级异常分数>=0.5的局部检测口径（local correct163/200，Acc .815，TP39/60=Recall .65，FP16/140=.114，P/R/F1 .709/.650/.678；总体N/A）；C_pim无图级分数/无正式local裁决，局部/总体N/A；F_fast无局部分项/bbox/独立synthesis（overall160/200，Acc .80，BalAcc .802；历史快判summary口径）；历史与当前耗时因GPU/缓存/后端/提示/版本不同分开报告，不可直接相减。
- **当前深判 vs 单专家**：总体A162/200高于A_probe147/200 +15例(+7.5pp)，H1 156、H2 150、C156、D160也均高于单PROBE，但H2仅+3例；局部上B_trufor阈值规则163/200高于所有深判（A130、H1/H2 125、C128、D127），且Recall .65高于A .583（A TP35 vs B39）但B FP16/140高于A10/140；深判局部F1 A .6667略低于B .6783，D .6122/C .5686/H2 .6346更低。深判加入TRUFOR+PIM权威融合、局部/总体联合裁决、bbox定位、证据链/独立synthesis和拒答能力，但**并非在所有单一指标上强于单专家**；相对PROBE总体提升，相对TruFor局部检出不如阈值规则。
- **vs 固定双/三专家与调用成本**：D_fixed_dual（probe+trufor固定，调用400/均2）总体161/200、局部正确150/200（TP34/FP12；未编辑局部弃权12/140）——与A总体162相近(+1)，局部正确比A130高20例（主要来自未编辑样本弃权35 vs 12），但固定双无PIM自动补测/自主性（固定工具池probe+trufor），且其局部正确优势主要来自未编辑样本更少弃权。E_fixed_triple（三工具固定，调用600/均3）总体153、局部TP43/60但FP38/140，召回高而误报大。自主深判A/C/D总体162/156/160、局部130/128/127、调用均2.05（相对固定三节省约31%，相对固定双无节省），未编辑FP10/13/8低于固定三38、D_fixed_dual12（A与D与固定双接近）。结论：自主深判不支配固定双专家（总体持平、局部正确较低、调用相同），相对固定三专家以更低FP/更少调用换较低编辑召回；其实际价值在自主选择补测(仅9-11%样本PIM)、总体/局部联合裁决、bbox/解释/独立synthesis，但受强证据未采纳、未编辑局部高弃权与定位瓶颈限制。
- **深判 vs 快判F_fast**：F_fast总体160/200、无局部分项/bbox/解释；深判A162仅+2例、D160持平、C/H1 156、H2 150低于快判，说明深判当前总体真假增益有限；主要增益是局部编辑判断、bbox/mask定位、工具证据链、调查/结案流程、可拒答/解释与独立synthesis。代价是调用/轮次/耗时增加（本轮A/C/D总墙钟相对快判历史仅背景参照，GPU/后端不同不可直接比较）。
- **当前工程修复是否改善历史正式深判**：H2→A总体150→162 (+12/+6pp, McNemar p=.029, CI[+1,+11]pp) 是唯一达到统计显著的主要配对增益；局部125→130(p=.609)、联合109→115(p=.497)未显著，bbox IoU .383→.360、hit .517→.500略低；A总体/局部/联合点估计均高于H2，且总体弃权25→16、局部编辑弃权14→6。该改善混合了§14.163/AD-1工程修复、运行环境（RTX4090 vs RTX4080 SUPER 32GB）与base/配置差异，不能全部归因工程修复。

## 7. 推理速度、资源与1000图估算

| 组 | 总墙钟s | 冷启动s | 模型加载s | 批墙钟s | 图/h总/批 | 单图摊销总s | 会话均值/P50/P95/max(调整)s | 输入/输出tokens | TTFT均值s | Prefix命中server | GPU util均值/max% | 峰值显存MB | KV max% | synthesis总s | 相对A总/批加速 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 15836.1230 | N/A | 8.8100 | 15832.6310 | 45.47/45.48 | 79.1810 | 78.684/76.775/130.243/162.577 | 17422522/438748 | 1.2265 | N/A | 93.11/100 | 29317.1000 | N/A | 1434.4300 | 1.0/1.0 |
| C | 3772.9750 | 37.0600 | N/A | 3733.7810 | 190.83/192.83 | 18.8650 | 71.574/67.531/123.543/155.142 | 17562394/445258 | 0.8324 | 0.7645 | 97.89/100 | 40277.1000 | 0.6356 | 1568.8630 | 4.1973/4.2404 |
| D | 7695.7620 | 50.0770 | N/A | 7642.6290 | 93.56/94.21 | 38.4790 | 147.27/136.351/251.341/361.744 | 17366752/434523 | 0.8349 | 0.7620 | 98.78/100 | 40187.1000 | 0.6788 | 3158.1930 | 2.0578/2.0716 |

资源/调度/长尾/Prefix/KV/server聚合见 `performance_resources.md` 与 `performance_resources.json`。

1000图估算（缓存测量口径；真实在线专家另加专家冷测量成本）:

| 组 | 200图实测总墙钟s | 1000图稳态外推h(缓存测量) | 1000图总墙钟线性外推h |
|---|---|---|---|
| A | 15836.1230 | 21.9800 | 21.9950 |
| C | 3772.9750 | 5.1960 | 5.2400 |
| D | 7695.7620 | 10.6290 | 10.6890 |

- 真实在线专家口径：§14.142记录200图全三专家冷测量总耗时1750.109s（PROBE 157.838s/TruFor 1525.688s/PIM 66.583s，均8.751s/图），1000图线性约2.431h；本轮A/C/D共享已有200图缓存，agent内expert_inference仅为缓存读取（约毫秒级）。若部署到新图，必须把新图专家测量（或仅实际调用子集）与agent推理成本相加。

按各组实际调用专家子集估算在线专家冷测量附加成本（粗估，单工具均值取自§14.142冷测量）：

| 组 | 实际测过样本P/T/P | 额外200图s | 额外单图s | 1000图缓存+在线专家h |
|---|---|---|---|---|
| A | 189/200/22 | 1682.0000 | 8.4100 | 24.3160 |
| C | 193/200/17 | 1683.5000 | 8.4180 | 7.5340 |
| D | 194/200/18 | 1684.7000 | 8.4230 | 12.9690 |

历史耗时（H1 §14.112 RTX4090旧Base；H2 §14.142 RTX4080 SUPER 32GB fresh cache；与当前RTX4090/缓存/后端/提示不同，仅背景参照）：

```json
{
 "F_fast": {
  "agent_full_cached_s_total": 6135.56,
  "agent_full_cached_s_mean": 30.6778,
  "synthesis_s_total": null,
  "single_expert_inference_s_total": null,
  "expert_inference_s_total": 3.811,
  "estimated_no_cache_end_to_end_s_total": 7085.464,
  "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run."
 },
 "G_auto_deep": {
  "agent_full_cached_s_total": 22075.91,
  "agent_full_cached_s_mean": 110.3795,
  "synthesis_s_total": 2106.533,
  "single_expert_inference_s_total": null,
  "expert_inference_s_total": 7.46,
  "estimated_no_cache_end_to_end_s_total": 23761.698,
  "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run."
 },
 "D_fixed_dual": {
  "agent_full_cached_s_total": 11557.1,
  "agent_full_cached_s_mean": 57.7855,
  "synthesis_s_total": 1964.168,
  "single_expert_inference_s_total": null,
  "expert_inference_s_total": 6.761,
  "estimated_no_cache_end_to_end_s_total": 13233.865,
  "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run."
 },
 "E_fixed_triple": {
  "agent_full_cached_s_total": 18357.89,
  "agent_full_cached_s_mean": 91.7895,
  "synthesis_s_total": 2235.864,
  "single_expert_inference_s_total": null,
  "expert_inference_s_total": 8.425,
  "estimated_no_cache_end_to_end_s_total": 20101.782,
  "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run."
 },
 "A_probe": {
  "agent_full_cached_s_total": null,
  "agent_full_cached_s_mean": null,
  "synthesis_s_total": null,
  "single_expert_inference_s_total": 157.838,
  "expert_inference_s_total": 157.838,
  "estimated_no_cache_end_to_end_s_total": 157.838,
  "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run."
 },
 "B_trufor": {
  "agent_full_cached_s_total": null,
  "agent_full_cached_s_mean": null,
  "synthesis_s_total": null,
  "single_expert_inference_s_total": 1525.688,
  "expert_inference_s_total": 1525.688,
  "estimated_no_cache_end_to_end_s_total": 1525.688,
  "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run."
 },
 "C_pim": {
  "agent_full_cached_s_total": null,
  "agent_full_cached_s_mean": null,
  "synthesis_s_total": null,
  "single_expert_inference_s_total": 66.583,
  "expert_inference_s_total": 66.583,
  "estimated_no_cache_end_to_end_s_total": 66.583,
  "note": "§14.142 historical on RTX4080 SUPER 32GB with fresh cache; not directly comparable to current RTX4090 run."
 },
 "H1_auto_deep_14112": {
  "elapsed_s_total": 16045.8,
  "elapsed_s_mean": 80.23,
  "calls_total": 532,
  "expert_inference_s_total": 7.3,
  "note": "§14.112 historical RTX4090, old Base 176b0368/prompt/1024, final_verdict synthesis, no independent synthesis."
 }
}
```

## 8. 九个问题回答

1. **当前工程修复后的A组相比两次历史深判结果有何变化？** A相对H1(§14.112)：总体156→162（+6，Δ=+0.030，McNemar p=0.286，bootstrap 95%CI[-0.015,+0.080]），局部125→130（Δ=+0.025，p=0.625，CI[-0.055,+0.105]），联合111→115（Δ=+0.020，p=0.699）；方向改善但均未达显著（n=200）。A相对H2(§14.142 G_auto_deep)：总体150→162（+12，Δ=+0.060，p=0.029，CI[+0.010,+0.110]，统计显著），局部125→130（Δ=+0.025，p=0.609，CI[-0.05,+0.10]），联合109→115（Δ=+0.030，p=0.497）；全部编辑bbox IoU .3833→.3600（Δ-.0233，CI[-.0915,+.0405]），hit .5167→.5000（p=1.0），空间定位未显著改善/略低；但总体弃权25→16、编辑局部弃权14→6。即当前A相对H2在总体真假上有6pp统计显著提升，局部/联合/定位无显著变化；变化包含§14.163+AD-1工程修复、RTX4090 vs RTX4080 SUPER硬件/运行时及base/配置差异（H1还差旧Base/prompt/无独立synthesis），不能全部归因工程修复。逐图见§4、`cases.md`。
2. **§14.165中A组的准确率优势能否在200图上保持？** 方向在点估计上保持但统计上不显著。§14.165 60图：A53/60 vs C1 50/C2 48/D1 48。本轮200图：总体A162(0.810) > D160(0.800) > C156(0.780)；局部A130(0.650) > C128(0.640) > D127(0.635)；联合A115 > C114 > D113；全部编辑bbox IoU A .360 > C .3355/D .332，hit A .500 > D .450/C .433。配对检验：A→C总体Δ-3pp(p=.210,CI[-7,+1]pp)、局部Δ-1pp(p=.883)、联合p=1.0；A→D总体Δ-1pp(p=.824,CI[-5.5,+3.5]pp)、局部Δ-1.5pp(p=.804)、联合p=.894；均不显著。D的总体/局部点估计已逼近A，C单次且不可复现。结论：200图上A仍是总体/局部/联合/定位的点估计最高组，但相较C/D的优势幅度缩小且未通过统计显著检验；不能宣称A显著优于C/D，只能作为正式权威基线首选（详见Q3-Q5）。
3. **D组固定输出偏移是否造成具有统计及实际意义的性能下降？** 200图上未观察到统计显著下降。A→D：总体162→160（Δ-1pp，McNemar p=.824，CI[-5.5,+3.5]pp）；局部130→127（Δ-1.5pp，p=.804，CI[-9.5,+6.5]pp）；联合115→113（Δ-1pp，p=.894）；全部编辑bbox IoU .360→.332（Δ-2.8pp，CI[-9.7,+3.6]pp），mask .323→.291，hit .50→.45（p=.549）；D真实图FP7 vs A8，假→真18 vs14，编辑检出30 vs35，未编辑FP8 vs10。逐图有27个总体标签、74个局部标签、26个bbox改变（同prompt call0固定偏移确定性差异），个案双方向存在（D改善如`columbia__nikond70_canonxt_sub_07__edited`由A错判Real/Not tampered变正确Fake/Tampered；D退化如`columbia__canong3_canonxt_sub_25__edited`由A正确Fake/Tampered变Real/Uncertain、`autosplice__60340__authentic`由A正确Real变Uncertain），净效应接近零/点估计略负。实际意义：固定偏移真实且可复现（§14.164 12图4轮与§14.165 D1/D2 12/12一致；本轮D单次不能自身重复证明），聚合定位略低；但CI上限仍可容纳约5.5pp总体/9.5pp局部的真实下降，200图不足以证明等价，正式科研若要求与A逐样本可比或保守不能把差异视为零。
4. **C组的速度优势是否值得承担不可复现性？** 本轮C总墙钟3772.975s vs A15836.123s（4.197×总墙钟，4.240×批墙钟；C 190.8图/h vs A 45.5图/h）；D 7695.762s（相对A 2.058×总/2.072×批）。1000图缓存测量外推C 5.20h、D 10.63h、A 21.98h；按实际测过专家子集加在线专家冷测量粗估C 7.53h、D 12.97h、A 24.32h。C的代价/收益：C总体156 vs A162（A−C +6pp, p=.210）、局部128 vs130，点估计略低但非显著；但其不可复现性已在多次历史实验反复观察：§14.165 C1/C2 60图总体标签一致仅49/60、局部43/60、联合38/60、原始文本/生成token 0/60；§14.162旧vLLM0.13三轮40图标签全一致15/40=37.5%；§14.164固定请求BI off两两token一致27/150=18%、全条件token一致0/10；本轮C单次相对A/D有26个A=D≠C样本且与D共享21个C=D≠A样本，说明vLLM共享偏移+BI off数值非确定性混合。故C的速度优势只值得用于日常开发批量探索/筛选，不值得作为正式科研评测权威后端；若需加速且要求可复现必须用D（BI on）并接受其相对A固定偏移。
5. **三组中哪一种最适合正式科研评测，哪一种适合日常开发？** 正式科研评测：首选A（Transformers原始串行，最贴近现有正式基线、完全自洽可审计，本轮总体162/局部130/联合115均为最高点估计，且无固定后端偏移）；如果后续确认需要vLLM 2×加速且团队接受“D与A不是逐样本等价、仅作为声明的加速后端变体”，可选择D（BI on，历史重复性100%，本轮相对A总墙钟2.06×，200图总体-1pp/局部-1.5pp不显著）作为唯一可复现vLLM正式候选；不建议C作为正式权威（不可复现）。日常开发：C最快（4.20×A）适合探索性筛选/原型；需要确定性回归/对照/可复现实验时用A或D；本轮不合main、不切正式默认配置。
6. **当前Agent相对单专家及固定调用是否体现实际价值？** 部分体现但非全面支配。相对单PROBE，自主深判总体A162/H1156/H2150/C156/D160均高于A_probe147；相对单TruFor局部阈值口径，深判局部准确率/召回并不更高（A130/200 TP35/60 Recall .583 vs B_trufor163/200 TP39/60 Recall .65；A local F1 .6667略低于B .6783），但深判未编辑FP更低(A10 vs B16)、有总体/joint/bbox/解释。相对固定双D_fixed_dual（overall161，local150，调用2固定，无自主PIM补测），A总体+1、局部130低于150（主要因未编辑局部弃权35 vs12），平均调用2.055 vs2无成本优势；相对固定三E（overall153，TP43/60但FP38/140，调用3），自主A/C/D节省约31%调用且FP8-13远低于38，但编辑召回35/29/30低于43。相对快判F_fast（overall160，无local/bbox/解释），A overall+2、D持平、C/H1/H2更低，深判主要带来局部/定位/证据链/独立synthesis与拒答能力。因此Agent实用价值在灵活证据选择(仅9-11%样本触发PIM)、联合总体/局部裁决、定位与解释/拒答；但当前强证据未采纳、未编辑高弃权、定位有限使其在局部检测/准确率上未超过固定双/单TruFor，需要配合§14.145–155策略优化。
7. **目前最主要的鉴伪能力瓶颈是什么？** ①**局部强证据采纳/否决**：真实Tampered 60中强候选未采纳H2/A/C/D=7/6/9/8；TruFor高响应高可靠子集(n57)真编辑31仅检出A24/D23/C21/H222；同区双专家子集(n109)真编辑50仅检出A33/D28/C28/H231；报告常以“原图内容自然/无具体结构解释/水印非内容/无明显可见编辑”否决强证据。②**局部正确率与弃权校准**：A/C/D局部准确率仅.650/.640/.635，编辑召回.583/.483/.500，未编辑局部弃权率.250/.200/.250（28-35/140），而历史固定双仅12/140且local acc .75；局部已测正确率同值，覆盖100%。③**空间定位**：全部编辑bbox IoU .332-.360、mask .291-.323、hit .433-.500；未编辑/不确定保留框几乎不保留（0-1/14-17）；generated_base_edited local acc仅.25-.35、bbox .114-.170、hit .15-.25，EditBench/AutoSplice也弱。④**总体与难例**：Real FP 7-10/80，Fake→Real 14-18/120，总体弃权15-17/200；EditBench overall .575-.65、AutoSplice .65-.75、generated_base_edited .55-.70。⑤**PIM复核增益有限**（调用困难样本，H2仅2例局部改变、0 verdict改变；A/C/D调用子集未证明挽回）；**检查器残余误报**16/600证据非pass（阈值/字段措辞类为主，触发纠错回合）及独立synthesis语义未自动核查。
8. **§14.163工程修复和vLLM加速后端分别是否值得合并main？** (a) §14.163工程修复+本轮AD-1修复：**值得合并main（建议带已知问题说明合并）**——正式代码改动仅`utils/evidence_ledger.py`（不改提示/策略/权重/控制器规则），AD-1离线回归30/30、新增5项及全量1998 tests通过；本轮600会话0推理失败/0服务异常，格式/重试/证据检查路径稳定；H2→A总体显著+6pp（p=.029，但混有环境/硬件差异），AD-1历史eb016/MNW0814/SD15误报消除。但本轮A/C/D仍出现16/600证据非pass，主要是新的阈值措辞/字段口径启发式误报（如“接近阈值（0.580）”“未达到强档（0.75）”“低于阈值（0.4109）”“0.0001 PROBE”），虽多数未改最终标签，说明检查器仍未零FP；合并前应把该残留与回归测试记录清楚，或按main零FP要求先补一轮边界豁免修复。其余工程稳定性修复（格式解析/重复退化/CSV映射等）建议纳入。(b) vLLM加速后端：**不建议把C合并为正式默认**（BI off不可复现，仅可作开发实验选项）；D（BI on）历史可复现且本轮2.06×加速，相对A 200图总体-1pp(p=.824)/局部-1.5pp(p=.804)不显著，但存在确定性固定输出偏移（27/74/26样本标签/局部/bbox改变）及定位略低，CI仍含潜在下降；如要合并，建议仅作为**可选、默认关闭的实验后端**（强制BI on，保留A为正式默认），不要直接替换正式默认；C最多保留为开发脚本选项。本轮已按指示不合并main、不切换正式默认。
9. **后续结合§14.145–§14.155，哪些深判策略值得优先优化？** 按本轮瓶颈优先级：①**局部强证据采纳/融合**（TruFor高响应+可靠性≥.60、TruFor&PIM同区高响应的裁决规则；避免用肉眼自然外观/水印解释轻率否决真实Tampered；目标提升编辑召回35→43+/60并降低强候选未采纳6-9例，同时控制未编辑FP）；②**未编辑局部弃权校准**（A/C/D未编辑局部Uncertain 28-35/140 vs 固定双12/140；区分证据不足与真实未编辑，降低过度Uncertain以改善局部准确率/联合正确率）；③**定位/区域质量**（bbox/mask IoU .33-.36、generated_base_edited .11-.17与hit .15-.25；改善候选区域引用、bbox/掩码定位及Uncertain保留框）；④**PIM复核触发与价值**（当前仅9-11%样本调用但多为困难样本且未证明挽回；研究高强度证据冲突时的复核门控/成本阈值，减少无收益调用或提升采纳率）；⑤**难例数据集校准**（generated_base_edited、EditBench、AutoSplice的局部/总体混淆；Real FP/Fake漏判/弃权平衡）；⑥**独立synthesis与报告证据一致性/语义核查**（防证据引用不一致与模板化错误）、并继续监控证据检查器残余阈值措辞FP与格式边界；⑦保留工程回归测试/稳定修复。

## 9. 产物与可复现

- 实验目录：`sft_data/inference_acceleration_14166_20261221/`；本报告 `analysis/EXPERIMENT_REPORT.md`；横向表 `five_group_comparison.{md,json,csv}`、`seven_group_extended.{md,json,csv}`；逐图 `per_image.{csv,json}`；配对 `paired_stats.{md,json}`；行为 `behavior_adoption.{md,json}`；性能 `performance_resources.{md,json}`；案例 `cases.md`/`case_attribution_stats.json`；摘要 `analysis_summary.json`。
- 历史资产：`history/H1_behavior.json`、`history/H2_behavior.json`、`expert_cache/verification.json`；原始200图/4批清单、A/C/D records/traces/perf/logs、progress.md/stage_stats、run_config.json。
- 未做：合并main、切换正式默认、新200图评测、§14.145–§14.155策略迁移、SFT；等待用户复核。

