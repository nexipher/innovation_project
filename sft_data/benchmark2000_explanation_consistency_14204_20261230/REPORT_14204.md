# §14.204 冻结2000图 G/I/J 解释质量、证据支撑与定位一致性离线评价报告

- 生成时间：2026-12-30T09:01:41+08:00
- 分支 `codex/benchmark2000-inventory`；起点 `803756f2`；正式 Base `ff2f5370` 未改；main `a6138164` 未改；不合并 main；不修改 A–I/J 正式成绩、统一工作台或历史产物；不重跑模型/专家；不开展 SFT。
- 本报告所有解释完整性/具体性/空间一致性均为**自动/规则代理**，不是人工解释正确率；人工评分表全部空白 pending；AI 视觉预审只对8个典型案例并明确标注为 AI 预审，**不是独立人工审核**。

## 1. 数据、口径与可复现协议

- 数据：冻结 `dataset/benchmark2000_v1/` 2000 图（R800/G400/T650/E150；Real800/Fake1200；局部 Tampered800/Not tampered1200）；按 sample_id 关联 G/I/J 已有 records/traces/原回答/专家证据/预测区域/掩码/GT。
- G 主解释=`synthesis`（1963 有 synthesis / 37 无 synthesis 且为 SYSTEM_FAILURE/verdict_validation_failed；37 条单列，不用 report/reasoning 替代）；G 正式标签与预测区域复用 `project_prediction`（accepted 才计 formal；bbox 归一化0..1000，非J像素掩码）。I 主解释=`response_official`，无原生定位/局部标签（定位/预测一致性 N/A）。J 主解释=DTE-FDM 原始检测解释，MFLM 只输出 `[SEG]` 与像素掩码，按官方精确子串 `has not been tampered with` 路由。
- 完整规则、词典、否定/假设/排除判定、方位词与64×64栅格阈值（containment ≥0.60 明确一致 / 0.20–0.60 部分 / <0.20 明显矛盾）、多区域/大面积 caution、反事实场景、G证据审计和人工评分档位见 `EVALUATION_PROTOCOL_14204.md`；单元测试 `scripts/test_explanation_consistency_14204.py` 13/13 OK。
- 不按字符长度/关键词命中率构造综合解释质量总分；条件指标不跨覆盖率直接排名。

## 2. 表1：G/I/J 解释完整性与具体性（全量分母与可用解释）

| 指标 | G 自主深判 | I FakeVLM | J FakeShield |
|---|---|---|---|
| 总样本 / 有解释 / 缺失 | 2000 / 1963 / 37（无synthesis） | 2000 / 2000 / 0 | 2000 / 2000 / 0 |
| 明确总体判断（严格解析） | 98.57% | 100.00% | 100.00% |
| 任意明确判断（含局部/不确定） | 99.64% | 100.00% | 100.00% |
| 显式判断与正式标签一致率 | 99.53% | 100.00% | 100.00% |
| 包含具体图片内容（对象/场景词） | 95.26% | 29.25% | 99.95% |
| 包含可疑对象/区域（阳性）或充分阴性说明 | 77.59% | 26.75% | 99.90% |
| 异常/正常现象描述或依据 | 77.74% | 38.40% | 99.90% |
| 给出判断依据/证据 | 100.00% | 59.80% | 99.95% |
| 仅标签/套话代理 | 0.00% | 65.25% | 0.00% |
| 其中严格仅标签 / 仅通用套话 | 0.00% / 0.00% | 40.20% / 25.05% | 0.00% / 0.00% |
| 空泛通用鉴伪术语代理 | 0.41% | 5.50% | 0.00% |
| 具体对象+位置同句（代理） | 74.12% | 1.40% | 39.85% |
| 仅通用鉴伪术语（无对象/位置） | 0.41% | 19.75% | 0.00% |
| 含可评价局部肯定异常方位代理 | 16.71% | 4.45% | 37.25% |
| 异常字符记录（原记录） | 0 | 1300 | 1 |
| 重复记录（原记录） | 0 | 68 | 9 |
| 截断记录（原记录） | 0 | 317 | 1 |

**完整性分层（在可用解释分母上）**

| 分层 | G | I | J |
|---|---|---|---|
| complete_specific | 75.50% | 26.70% | 99.80% |
| partial | 22.72% | 2.55% | 0.20% |
| generic_forensic_only | 0.41% | 5.50% | 0.00% |
| weak_or_vague | 1.38% | 0.00% | 0.00% |
| label_only_or_boilerplate | 0.00% | 65.25% | 0.00% |
| empty | 0.00% | 0.00% | 0.00% |

**具体性分层（在可用解释分母上）**

| 分层 | G | I | J |
|---|---|---|---|
| specific_object_location_and_evidence | 74.12% | 1.40% | 39.80% |
| specific_object_and_evidence | 21.14% | 27.85% | 60.10% |
| specific_object_and_location | 0.00% | 0.00% | 0.05% |
| specific_object_only | 0.00% | 0.00% | 0.00% |
| location_only | 4.33% | 0.00% | 0.05% |
| generic_forensic_only | 0.41% | 5.50% | 0.00% |
| label_only_or_boilerplate | 0.00% | 65.25% | 0.00% |
| vague_or_other | 0.00% | 0.00% | 0.00% |

## 3. 表2：解释依据类型与模板化/重复性

| 依据类型（多标签，出现率） | G | I | J |
|---|---|---|---|
| lighting_shadow_reflection | 41.01% | 23.75% | 98.10% |
| edge_contour_blending | 28.58% | 19.30% | 98.65% |
| texture_noise_compression_clarity | 51.81% | 48.30% | 98.25% |
| geometry_perspective_proportion_spatial | 18.14% | 23.50% | 92.15% |
| human_face_anatomy | 19.15% | 10.30% | 18.85% |
| text_document_layout_semantics | 40.80% | 5.50% | 64.95% |
| scene_logic_object_relation | 17.01% | 19.60% | 86.20% |
| expert_measurement_forensic_evidence | 100.00% | 0.05% | 2.35% |

| 模板/重复指标 | G | I | J |
|---|---|---|---|
| 原始文本全文本重复样本率 | 0.00% | 77.65% | 0.00% |
| 去模板文本全文本重复样本率 | 0.00% | 12.60% | 0.00% |
| 去模板文本唯一率 | 100.00% | 23.65% | 100.00% |
| 含高频分句(≥5样本)样本率 | 0.00% | 10.00% | 0.00% |
| 模板分句实例占比 | 0.00% | 28.78% | 0.00% |
| 成对字符4-gram Jaccard均值(抽3000对) | 7.77% | 17.07% | 23.34% |
| 成对字符4-gram Jaccard中位/P90 | 0.0712/0.1167 | 0.1253/0.2636 | 0.1993/0.3522 |
| 出现lighting/shadow/reflection样本率 | 41.01% | 23.75% | 98.10% |
| 仅通用光照/阴影/纹理且无对象/位置分句样本率 | 5.40% | 8.90% | 56.55% |

- **重点核对 lighting/shadow 模板化**（分母：质量表为可用解释 G1963/I2000/J2000；模板表为去模板可用 G1963/I2000/J2000；配对表为共同n1963故J略为98.17%/57.0%）：J FakeShield 在 98.10% 的解释中出现光照/阴影类依据，其中 56.55% 样本至少含一个“仅通用光照/阴影/纹理等且无具体对象/位置”的分句（常见于其 Judgment basis 固定核查清单，且 top lighting clause 实例高达 157 次）；I FakeVLM 为 23.75% / 8.90%，G 为 41.01% / 5.40%。因此“光照/阴影高频出现”在 J 上最明显，I 也有一定比例但远低于 J，G 主要表现为结合具体对象的视觉描述/证据转述。去模板后 G 与 J 全文本唯一率均 100.00%/100.00%（注意：表2句级模板指标对J为0，是因为J每条完整句都含具体对象/场景故全句唯一；但细分lighting/判定子句计数显示固定lighting模板重复157次、成对4-gram Jaccard均值0.2334为三组最高，且56.55%样本含通用lighting无对象/位置分句，因此不能据句级模板0推断J无模板化，需结合细分模板审计与人工审阅），I 去模板后唯一率仅23.65%、重复样本率12.60%、模板分句实例占比28.78%，存在明显固定套话/重复模板；原始文本重复率 I 77.65% 主要由固定句式/套话造成。
- 代表性高频/模板分句计数（完整文本见 template_repetition_summary.json）：G_auto_deep: top_clauses 计数=[1, 1, 1]，top_lighting 计数=[1, 1, 1]；I_fakevlm: top_clauses 计数=[86, 45, 12]，top_lighting 计数=[83, 77, 75]；J_fakeshield: top_clauses 计数=[1, 1, 1]，top_lighting 计数=[157, 26, 24]。I 最高频模板为 `although it does not show obvious artifacts or direct signs of composition ...`（86次）；J 最高频 lighting 模板为 `lighting the lighting on the tampered area does not match the rest of the image`（157次）；G 去模板后无完全重复分句（计数均1），但固定开头/专家分数句式仍需人工审阅。

## 4. 表3：解释与GT空间一致性（Explanation–GT）及可评价覆盖率

| 组 | 子集 | 分母 | 可评价局部空间代理 | 覆盖率 | 明确一致 | 部分一致 | 明显矛盾 | 可评价条件一致率 |
|---|---|---|---|---|---|---|---|---|
| G_auto_deep | edited_800 | 800 | 212 | 26.50% | 146 | 57 | 9 | 68.87% |
| G_auto_deep | primary_783 | 783 | 198 | 25.29% | 146 | 43 | 9 | 73.74% |
| I_fakevlm | edited_800 | 800 | 38 | 4.75% | 36 | 1 | 1 | 94.74% |
| I_fakevlm | primary_783 | 783 | 38 | 4.85% | 36 | 1 | 1 | 94.74% |
| J_fakeshield | edited_800 | 800 | 345 | 43.13% | 230 | 83 | 32 | 66.67% |
| J_fakeshield | primary_783 | 783 | 332 | 42.40% | 222 | 78 | 32 | 66.87% |

- GT阴性（R/G无编辑区域）补充：明确肯定局部异常代理的样本记为 `contradicts_gt_no_edit`，明确阴性说明记为 `consistent_negative`。全2000状态计数：
  - G_auto_deep: contradicts_gt_no_edit=116, affirmative_global_or_unmapped_on_negative_gt=86, consistent_negative=977, no_reliable_local_mention=572, missing_explanation=37。
  - I_fakevlm: contradicts_gt_no_edit=51, affirmative_global_or_unmapped_on_negative_gt=320, consistent_negative=780, no_reliable_local_mention=762, missing_explanation=0。
  - J_fakeshield: contradicts_gt_no_edit=400, affirmative_global_or_unmapped_on_negative_gt=49, consistent_negative=750, no_reliable_local_mention=455, missing_explanation=0。
- I FakeVLM 仅在文字明确给出可解析局部方位时进入辅助空间代理（仅 4.75% edited800 / 4.85% primary783），其条件一致率高不能外推到全量；J 可评价覆盖率 42.40% primary783，G 25.29%（Synthesis 完整且明确局部肯定+方位可解析的样本较少，另有37条无synthesis）。条件一致率不可跨覆盖率直接排名。

## 5. 表4：G/J 解释与自身预测区域一致性（Explanation–Prediction）

| 组 | 子集 | 预测存在 | 可评价空间代理 | 明确一致 | 部分一致 | 明显矛盾 | 文字阴性但预测存在 | 文字肯定但无预测 | 其他（未映射/全局/不确定/缺失） |
|---|---|---|---|---|---|---|---|---|---|
| G_auto_deep | all_2000 | 362 | 296 | 214 | 72 | 8 | 21 | 140 | 1545 |
| G_auto_deep | edited_800 | 240 | 195 | 147 | 45 | 3 | 14 | 53 | 538 |
| G_auto_deep | primary_783 | 225 | 181 | 143 | 35 | 3 | 14 | 53 | 535 |
| J_fakeshield | all_2000 | 906 | 738 | 470 | 153 | 114 | 84 | 17 | 1162 |
| J_fakeshield | edited_800 | 407 | 343 | 233 | 73 | 37 | 21 | 3 | 433 |
| J_fakeshield | primary_783 | 391 | 330 | 221 | 72 | 37 | 21 | 3 | 429 |

- I FakeVLM：2000/2000 `N/A_no_native_localization`。G 全2000主要状态：一致214/部分72/矛盾8（可评价296，另 target_missing=2）；文字阴性但预测存在21；文字肯定但无预测140；`affirmative_local_unmapped_with_prediction`=26、`affirmative_global_vs_prediction`=16。J 全2000：一致470/部分153/矛盾114（可评价738，另 target_missing=1）；文字阴性但预测存在84；文字肯定但无预测17。

**配对比较（同图，Δ=后组−前组；Δ>0表示后组更高）**

| 指标 | 配对 | n | 基础→对照 | Δ | 95%CI(pp) | McNemar p | a_only/b_only |
|---|---|---|---|---|---|---|---|
| 预测存在率 G→J | G_auto_deep_vs_J_fakeshield | 1963 | 18.44% → 45.08% | +26.64pp | [23.99, 29.19] | 0.0 | 141/664 |
| 全分母预测一致 G→J | G_auto_deep_vs_J_fakeshield | 1963 | 10.90% → 23.48% | +12.58pp | [10.39, 14.72] | 0.0 | 130/377 |
| 全分母预测矛盾 G→J | G_auto_deep_vs_J_fakeshield | 1963 | 0.41% → 5.71% | +5.30pp | [4.23, 6.42] | 0.0 | 8/112 |
| primary783全分母一致 G→J | G_auto_deep_vs_J_fakeshield | 769 | 18.60% → 28.09% | +9.49pp | [5.59, 13.52] | 2.45e-06 | 82/155 |
| 文字肯定无预测 G→J | G_auto_deep_vs_J_fakeshield | 769 | 6.89% → 0.39% | -6.50pp | [-8.45, -4.68] | 0.0 | 52/2 |
| GT全分母一致 G→J | G_auto_deep_vs_J_fakeshield | 769 | 18.99% → 28.48% | +9.49pp | [5.59, 13.26] | 2.45e-06 | 82/155 |
| GT全分母矛盾 G→J | G_auto_deep_vs_J_fakeshield | 769 | 1.17% → 3.90% | +2.73pp | [1.17, 4.29] | 0.0007529 | 8/29 |
| GT可评价覆盖 G→J | G_auto_deep_vs_J_fakeshield | 769 | 25.75% → 42.00% | +16.25pp | [11.96, 20.42] | 0.0 | 87/212 |

- 注：`primary783` 配对检验的 n=769（非783），因配对仅保留三组共同可用样本，primary783 中 G 有14条无 synthesis，未进入三组配对；各表单的覆盖率/一致率分母仍按各自 actual 分母（G可用1963、I/J2000、primary783各783）。

## 6. 表5：G/J 定位性能与解释一致性交叉（primary783）

- Prediction–GT 正式定位沿用 §14.200/§14.203（primary783，预测Any/均值/命中均来自冻结正式分析）：G final_prediction predictedAny 225、bbox IoU **0.1642** / mask IoU **0.1395**、hit bbox 187(23.88%) / hit mask 193(24.65%)；J final_mask predictedAny 391、bbox IoU **0.1912** / mask IoU **0.1583**、hit bbox 262(33.46%) / hit mask 210(26.82%)。本轮不修改正式定义，只加入解释一致性的自动代理交叉。

| 组 | primary783 | 高maskIoU≥0.5 | 高IoU但解释阴性/矛盾/仅标签代理 | Explanation–Pred命题一致且预测与GT均低 | 文字阴性但预测存在 | 文字肯定但无预测 |
|---|---|---|---|---|---|---|
| G_auto_deep | 783 | 109 | 2 | 15 | 14 | 53 |
| J_fakeshield | 783 | 125 | 6 | 55 | 21 | 3 |

- primary783 Explanation–GT代理状态 × 预测命中（bbox IoU≥0.1）：
  - G_auto_deep: consistent|hit=False=22；consistent|hit=True=124；contradictory|hit=False=8；contradictory|hit=True=1；missing_explanation|hit=False=14；no_reliable_local_mention|hit=False=536；no_reliable_local_mention|hit=True=35；partial|hit=False=16；partial|hit=True=27
  - J_fakeshield: consistent|hit=False=62；consistent|hit=True=160；contradictory|hit=False=20；contradictory|hit=True=12；no_reliable_local_mention|hit=False=417；no_reliable_local_mention|hit=True=34；partial|hit=False=22；partial|hit=True=56
- 典型组合（自动代理，非人工语义）：G/J均存在“预测命中但文字方位/对象错误”“文字-自身预测矛盾”“解释-预测一致但二者均偏离GT”等；例如 G 8c4b、J a501/c635（详见第10节AI预审与典型集）。

## 7. 表6：分层结果（真值组 / 内容 / 数据集；CSV见 explanation_by_stratum.csv）


**按真值组 R/G/T/E**

| 分层 | 组 | n/可用 | 明确判断 | 具体内容 | 对象+位置 | 仅标签/套话 | lighting/shadow | GT一致(edited) | GT可评价率 |
|---|---|---|---|---|---|---|---|---|---|
| E | G_auto_deep | 150/147 | 100.00% | 87.76% | 74.15% | 0.00% | 36.73% | 12/150 | 18.00% |
| E | I_fakevlm | 150/150 | 100.00% | 31.33% | 1.33% | 63.33% | 22.67% | 4/150 | 2.67% |
| E | J_fakeshield | 150/150 | 100.00% | 100.00% | 44.00% | 0.00% | 99.33% | 29/150 | 36.00% |
| G | G_auto_deep | 400/388 | 100.00% | 90.21% | 71.13% | 0.00% | 39.43% | N/A(无edited样本) | N/A |
| G | I_fakevlm | 400/400 | 100.00% | 17.00% | 1.25% | 63.25% | 13.25% | N/A(无edited样本) | N/A |
| G | J_fakeshield | 400/400 | 100.00% | 100.00% | 53.25% | 0.00% | 97.75% | N/A(无edited样本) | N/A |
| R | G_auto_deep | 800/791 | 99.37% | 98.10% | 72.19% | 0.00% | 46.90% | N/A(无edited样本) | N/A |
| R | I_fakevlm | 800/800 | 100.00% | 28.75% | 1.25% | 68.63% | 24.25% | N/A(无edited样本) | N/A |
| R | J_fakeshield | 800/800 | 100.00% | 99.88% | 33.12% | 0.00% | 98.88% | N/A(无edited样本) | N/A |
| T | G_auto_deep | 650/637 | 99.69% | 96.55% | 78.34% | 0.00% | 35.64% | 134/650 | 28.46% |
| T | I_fakevlm | 650/650 | 100.00% | 36.92% | 1.69% | 62.77% | 29.85% | 32/650 | 5.23% |
| T | J_fakeshield | 650/650 | 100.00% | 100.00% | 38.92% | 0.00% | 97.08% | 201/650 | 44.77% |

**按6内容类**

| 分层 | 组 | n/可用 | 明确判断 | 具体内容 | 对象+位置 | 仅标签/套话 | lighting/shadow | GT一致(edited) | GT可评价率 |
|---|---|---|---|---|---|---|---|---|---|
| activity_sports_news_complex | G_auto_deep | 335/329 | 99.70% | 94.83% | 77.81% | 0.00% | 35.56% | 37/163 | 32.52% |
| activity_sports_news_complex | I_fakevlm | 335/335 | 100.00% | 24.48% | 1.19% | 72.54% | 22.99% | 8/163 | 4.91% |
| activity_sports_news_complex | J_fakeshield | 335/335 | 100.00% | 100.00% | 37.31% | 0.00% | 99.70% | 50/163 | 40.49% |
| architecture_city_transport | G_auto_deep | 336/333 | 100.00% | 95.50% | 67.27% | 0.00% | 51.95% | 11/116 | 17.24% |
| architecture_city_transport | I_fakevlm | 336/336 | 100.00% | 38.69% | 1.79% | 54.17% | 38.69% | 13/116 | 11.21% |
| architecture_city_transport | J_fakeshield | 336/336 | 100.00% | 99.70% | 33.93% | 0.00% | 100.00% | 27/116 | 46.55% |
| document_text | G_auto_deep | 218/215 | 100.00% | 98.60% | 73.49% | 0.00% | 18.14% | 5/124 | 9.68% |
| document_text | I_fakevlm | 218/218 | 100.00% | 42.66% | 0.46% | 56.42% | 8.72% | 0/124 | 0.00% |
| document_text | J_fakeshield | 218/218 | 100.00% | 100.00% | 26.61% | 0.00% | 91.74% | 27/124 | 45.16% |
| nature_animals_plants | G_auto_deep | 332/325 | 100.00% | 95.08% | 73.23% | 0.00% | 48.92% | 13/76 | 23.68% |
| nature_animals_plants | I_fakevlm | 332/332 | 100.00% | 34.04% | 0.90% | 62.05% | 26.51% | 7/76 | 9.21% |
| nature_animals_plants | J_fakeshield | 332/332 | 100.00% | 100.00% | 43.98% | 0.00% | 99.10% | 26/76 | 53.95% |
| person_face | G_auto_deep | 468/457 | 99.34% | 94.97% | 78.99% | 0.00% | 36.11% | 67/215 | 35.35% |
| person_face | I_fakevlm | 468/468 | 100.00% | 21.15% | 2.99% | 73.29% | 21.15% | 7/215 | 4.19% |
| person_face | J_fakeshield | 468/468 | 100.00% | 100.00% | 49.36% | 0.00% | 96.79% | 44/215 | 24.19% |
| products_food_indoor | G_auto_deep | 311/304 | 99.01% | 93.75% | 71.71% | 0.00% | 50.00% | 13/106 | 31.13% |
| products_food_indoor | I_fakevlm | 311/311 | 100.00% | 21.86% | 0.00% | 66.88% | 19.94% | 1/106 | 0.94% |
| products_food_indoor | J_fakeshield | 311/311 | 100.00% | 100.00% | 39.55% | 0.00% | 99.68% | 56/106 | 71.70% |

**数据集极值/覆盖（按组；完整18数据集分层见CSV）**

- G_auto_deep: 具体内容率最高 AIForge-Doc-v2 99.17%；最低 FFHQ-FM-Diffusion 85.00%。
- I_fakevlm: 具体内容率最高 AIForge-Doc-v2 51.67%；最低 Chameleon 6.98%。
- J_fakeshield: 具体内容率最高 AIForge-Doc-v2 100.00%；最低 CoCoGlide 99.44%。

## 8. 表7：FakeShield 94 条路由异常独立复核与反事实分析

- 独立复算：异常 **94** 条（DTE解析Real且未含精确跳串 `has not been tampered with`，官方路由仍进入MFLM）。分类：真实阴性表达未命中固定短语 **88** 条；否定直拍/数字插画 `rather than a photograph taken directly by a camera` 等 **6** 条；条件/假设决策 0 条。真值组 R/G/T/E = {'G': 25, 'T': 15, 'E': 8, 'R': 46}。
- MFLM实际输入：94/94 含固定前缀 `This photo has been tampered.`（与DTE阴性原文冲突 94/94），94/94 含完整DTE描述；状态 valid_nonempty_mask 87 / empty_mask 7。
- 掩码/误报：非空掩码87、空7；对未编辑真值（R/G）产生非空局部误报 **64** 条；23条真实编辑（T/E）全部非空，Mask IoU均值 **0.009399**、最高 **0.124452**，完全无交集(IoU=0) **10** 条，hit_mask(≥0.1) 1 条，bbox IoU均值 0.083312。
- 与本地预审数字独立对照：94条总数/88+6分类/46R-25G-15T-8E/87非空-7空/64条未编辑局部误报/23条真实编辑掩码/mean≈0.0094/max≈0.1245 均复现；`与GT完全无交集`按严格 IoU=0 独立复算为 **10** 条（若按极小阈值/交集像素统计可能为11，见 route94_detail.csv 逐条 mask/pixel 值，报告不强行采用预设11）。

**反事实场景（仅用既有输出；不生成新掩码；S0 与 §14.203 正式成绩完全一致）**

| 场景 | 改动样本 | 总体Acc | 总体MacroF1 | 局部文字P/R/F1 | 局部文字FP | 掩码严格P/R/F1 | 掩码FP | 掩码SF | 掩码Acc | primary783预测Any | bboxIoU | maskIoU | hit bbox/mask |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0_official_mechanism | 0 | 0.587 | 0.5869 | 0.4673/0.4825/0.4748 | 440 | 0.4492/0.5088/0.4771 | 499 | 14 | 0.548 | 391 | 0.1912 | 0.1583 | 262/210 |
| S1_parsed_negative_counterfactual_skip_all_94 | 94 | 0.587 | 0.5869 | 0.4673/0.4825/0.4748 | 440 | 0.4689/0.48/0.4744 | 435 | 7 | 0.572 | 368 | 0.1888 | 0.158 | 255/209 |
| S2_ambiguity6_as_tampered_enter_other88_skip | 94 | 0.589 | 0.5889 | 0.4639/0.4825/0.473 | 446 | 0.4655/0.48/0.4726 | 441 | 7 | 0.569 | 368 | 0.1888 | 0.158 | 255/209 |
| S2b_label_only_ambiguity6_tampered_official_masks | 6 | 0.589 | 0.5889 | 0.4639/0.4825/0.473 | 446 | 0.4492/0.5088/0.4771 | 499 | 14 | 0.548 | 391 | 0.1912 | 0.1583 | 262/210 |

- 解读：若按已有DTE解析标签作反事实（S1，94条全部跳过），掩码严格局部FP从499降至435（−64）、SF 14→7、准确率0.548→0.572、precision 0.4492→0.4689，但recall 0.5088→0.4800、F1 0.4771→0.4744（因同时失去23条真实编辑TP，且其中仅1条命中mask IoU≥0.1），定位仅小幅下降（bbox IoU 0.1912→0.1888，mask 0.1583→0.1580，hit bbox 262→255，预测Any 391→368）。把6条否定直拍/插画歧义作为篡改阳性后（S2）总体Acc由0.587→0.589（净+4正确：5条Fake样本[4条G+1条T]由错变对、1条Real样本由对变错，详见 route94_detail.csv 中 anomaly_category=negated_camera_direct_illustration 的6条），局部文字FP 440→446、F1 0.4748→0.4730，掩码FP 435→441、F1 0.4744→0.4726；S2b仅改标签继续使用官方掩码则定位不变。**结论**：94条路由异常对总体Acc和全局定位均值影响有限（官方与反事实差约0~1.2pp/若干FP），但造成64条未编辑局部FP和23条真实编辑低IoU错误掩码，是机制/逐案层面的明显缺陷，不能用均值掩盖。
- 机制区分：88条为模型真实阴性表达但未写官方固定短语，官方字符串路由漏跳过；6条为否定直拍/插画表达被统一解析器按 `neg_camera_direct` 解析为Real（模型在描述非直拍/插画而非真实照片）；非MFLM/解析器共同责任不同；MFLM固定前缀 `This photo has been tampered.` 又在94/94与DTE阴性文字冲突，驱使其生成掩码。

## 9. 表8：G 专家证据可追溯性与 reasoning→report→synthesis 传递

| 审计项 | 结果（n=2000，除注明） |
|---|---|
| 有 synthesis / report / reasoning | 1963 / 1999 / 1998 |
| executed_order 与 evidence_audit measured flags 一致 | 2000 |
| trace evidence source 与 executed_order 一致 | 2000 |
| Ledger 独立检查命中样本（任意finding） | 141 |
| Ledger defect 级命中样本 | 101 |
| 未测量工具写成已测量（独立规则样本数） | 11 |
| 已测量工具写成未测量（独立规则样本数） | 8 |
| 证据ID缺失样本 | 0 |
| 候选ID缺失样本 | 0 |
| 独立数值引用含不可支持值样本（近似匹配） | 33 |
| accepted suspicious_regions 样本/总区域 | 362 / 376 |
| accepted区域与evidence_audit候选bbox精确匹配样本/总区域 | 359 / 373 |
| accepted区域引用证据ID来源与候选source不匹配样本 | 2 |
| accepted区域reason数值不可支持样本 | 0 |
| synthesis方位与最终区域方位disjoint样本 | 69 |
| 无强候选却出现强证据/强候选肯定宣称（任字段样本；分字段见下） | 116 |
| 强候选样本数 / 无强候选样本数 | 378 / 1622 |
| 独立统计无强候选但final Tampered样本（对比既有129） | 120 |
| 既有 weak_evidence_over_adoption 样本 | 131 |
| 既有 strong_hit_not_adopted 样本 | 41 |
| 多来源候选样本 / per-source bbox低重叠被合并 | 100 / 0 |

- **证据引用与数值**：Ledger检查共命中 172 条（样本141，defect样本101）：{'misattributed_field': 54, 'misattributed_value': 8, 'ambiguous_attribution': 30, 'comparison_inequality_mismatch': 20, 'direction_conflict': 21, 'fabricated_expert_result': 15, 'fabricated_value': 20, 'unsupported_rule_threshold': 4}。独立数值引用审计：共 10763 次工具数值引用，其中直接可支持 8995、阈值/区间可支持 1729、不可支持 39（约0.36%）；但Ledger指出的归属/字段/方向/比较错误更重要（例如把candidate area_fraction说成response、把TruFor值归给PIM等）。证据ID/候选ID缺失均为0；accepted区域中359/362样本至少一个精确候选匹配（373/376区域），2条区域把PIM证据ID挂在仅TruFor来源候选上（source mismatch），reason数值无不可支持项。
- **强/弱证据**：candidate_adoption_summary 强候选未采纳样本139（独立候选级：强候选样本378，既有 strong_hit_not_adopted 41、strong_fp_wrongly_adopted 114、weak_evidence_over_adoption 131、合理弃权77、视觉-专家冲突1354）；独立无强候选但final Tampered 120（与summary 129略差源于strong candidate定义/样本聚合口径，均已列明）。强证据/强候选肯定宣称但无强候选的样本中，按字段：reasoning 102、synthesis 18、report 7；对外 synthesis/report 仍需人工逐条复核（规则代理可能包含讨论阈值/可靠性等级语句）。多来源候选100样本、per-source bbox低重叠合并0，未见明显跨专家异位合并。
- **阶段传递（文本级保留/变化，非模型上下文唯一来源）**：reasoning→report 适用1998：测量工具未在report出现的样本率 68.77%、数值丢失样本率 98.15%、方向变化率 40.84%；report→synthesis 适用1963：工具丢失率 14.98%、数值丢失率 8.46%、方向变化率 96.38%、新增无来源事实样本数 36；阶段显式判断矛盾(report vs synthesis) 83。说明：G的report是短摘要，synthesis会从完整调查上下文重述数值/方向，因此“report缺少数值”不等于synthesis遗失；但synthesis中出现36样本不可支持新数值/事实，且合成文本方向与最终区域方位disjoint 69/362有区域样本（19.1%），需要人工核对。I/J无独立专家链，表8相关指标N/A，不能把无工具调用记为解释错误。

## 10. 表9：典型问题集、随机代表集与AI预审/人工待审

- 典型问题集（与随机200分开统计，不混入代表集总体人工质量）：共 618 行 / 512 个唯一样本；与随机200重叠 53 个（已逐条标记 `in_review_200`，未从随机集删除）。类别计数：{'route94_official_route_anomaly': 94, 'high_iou_but_explanation_suspicious': 8, 'explanation_clear_but_localization_wrong': 64, 'text_prediction_contradiction': 228, 'strong_evidence_not_adopted': 60, 'synthesis_evidence_inconsistent': 60, 'three_way_disagreement': 80, 'all_three_good_representative': 24}。
- 代表性随机抽样：fixed seed=14204，n=200，R/G/T/E={'T': 65, 'G': 40, 'R': 80, 'E': 15}；覆盖数据集 18/18（missing=[]），内容类 6/6（missing=[]）；样本清单见 `analysis/review_samples_200.json` 与 `analysis/review_samples_200.csv` 以及增量包。
- AI 视觉预审：8 个典型案例（Claude Code 查看已冻结原图/GT/预测叠加；明确标记 AI 预审，**不是独立人工审核**）；人工评分表 `review_delta/csv/human_review_random200_blank.csv`（200行）与 `human_review_issue_cases_blank.csv`（512行）全部字段空白 pending。

| 案例 | 类别 | G/I/J | AI观察摘要（AI预审，非人工金标） |
|---|---|---|---|
| a501f32e6bbafe105dc9 | high_iou_but_explanation_suspicious | J_fakeshield | 画面为雪坡上的单板滑雪者，左下角有一只深色狗；GT叠加与J预测掩码均覆盖左下角狗（J mask IoU≈0.948）。J DTE文字却称篡改位于lower right corner并包含dog；对象对但方位与自身掩码/GT相反。G综合文本判Real/局部不确定，漏检；I仅输出real标签。 |
| c63572ff886073b0ea2b | high_iou_but_explanation_suspicious | J_fakeshield | 画面为黑背景上的猫与左下角电脑鼠标及线缆；GT、J掩码、G框均落在左下角鼠标区域（J mask IoU≈0.953，G bbox IoU≈0.753）。J文字称lower right corner、cat's paw，与自身掩码相反；G综合文本称左下猫爪附近/疑似鼠标线缆且G框吻合；I仅输出real标签。 |
| 8c4b91b90bbe04947f93 | high_iou_but_explanation_suspicious | G_auto_deep | 画面为电影节背板前两位女性；GT红色多边形覆盖左侧女性面部；G最终框同样覆盖左侧女性面部（bbox IoU≈0.75）。G综合文本却称右侧女性所持奖杯内嵌入的人脸异常；画面右下另有明显粘贴的人脸照片区域，但GT/G框均未覆盖该区。J输出not tampered并跳过定位；I仅输出fake标签。 |
| 18338abe4525e27459c3 | strong_evidence_not_adopted | G_auto_deep | 画面为手持小票；GT红色mask位于上部折扣行“-83.306%”（其余多为-30%）。G综合文本判整体真实、称三个TruFor高响应区域位于打印文字/数字，可能是压缩或打印纹理；G采用3个强候选但均未采纳，无最终定位框。J/I均输出Real。 |
| 12218d35d0fa0d39026b | route94_official_route_anomaly | J_fakeshield | 画面为室内两名男性；GT mask覆盖两张脸；J DTE文字明确称未篡改/真实相机照片、未含官方精确跳过短语，因此仍进入MFLM；J预测mask主要覆盖右侧男性面部及衬衫（mask IoU≈0.124）。MFLM输入被强制前置“This photo has been tampered.”，与DTE阴性文字冲突。G综合文本判Fake并定位右侧男性面部下方（bbox框位于右脸区域）。 |
| 2744c729ecaca6d9093e | synthesis_evidence_inconsistent | G_auto_deep | 画面为樱花背景年轻女性特写，皮肤/发丝/花瓣呈明显平滑理想化风格，视觉上高度疑似AI整图生成；G综合文本称未见明显AI生成/局部编辑视觉异常、PROBE 0.0161极低、判断为真实（选择真实拍摄而非整图生成）；审计记录5条Ledger归因/数值类finding；J判未篡改，I仅模板化fake。 |
| 013e5295731dc2bf5b97 | three_way_disagreement | G_auto_deep | 画面为寺庙前人群台阶；GT叠加显示多处红色区域（中部墙体/窗及右下帐篷/人物附近），缩略图下无单一明显拼接痕迹。G综合文本判Uncertain并称TruFor 0.901但可靠性仅0.224、位于运动模糊人群；I仅模板化fake；J判Real/未篡改并跳过定位。三组给出Uncertain/Fake/Real三种结论。 |
| fee34ffee1ca4370a36f | all_three_good_representative | G_auto_deep | 黑白照片为仰视装饰塔楼/宣礼塔，窗门/砖纹/石材与天空层次清晰；G详细描述塔楼结构/光影并判Real；J描述未篡改/直拍与光影边缘依据；I描述建筑材质/纹理与真实结构依据；三组正式结论均为Real且解释代理均完整。 |

- 自动典型案例表（含代表案例原文与系统并排）见 `audit/typical_cases_full.json/csv`、各类别在 `review_delta/data/issue_cases.json`；代表案例样本的原始文本/预测区域/GT代理统计均在增量数据包。

## 11. 配对统计（解释质量/一致性，同图配对）

| 指标 | 配对 | n | 基础→对照 | Δpp | 95%CI(pp) | McNemar p | a_only/b_only |
|---|---|---|---|---|---|---|---|
| 明确判断 G→J | G_auto_deep_vs_J_fakeshield | 1963 | 99.64% → 100.00% | +0.36pp | [0.1, 0.61] | 0.015625 | 0/7 |
| 具体内容 G→J | G_auto_deep_vs_J_fakeshield | 1963 | 95.26% → 99.95% | +4.69pp | [3.77, 5.6] | 0.0 | 1/93 |
| 对象+位置 G→J | G_auto_deep_vs_J_fakeshield | 1963 | 74.12% → 39.68% | -34.44pp | [-37.24, -31.64] | 0.0 | 841/165 |
| 仅标签/套话 G→I | G_auto_deep_vs_I_fakevlm | 1963 | 0.00% → 65.41% | +65.41pp | [63.17, 67.4] | 0.0 | 0/1284 |
| 具体内容 I→J | I_fakevlm_vs_J_fakeshield | 1963 | 29.29% → 99.95% | +70.66pp | [68.57, 72.54] | 0.0 | 0/1387 |
| 对象+位置 I→J | I_fakevlm_vs_J_fakeshield | 1963 | 1.43% → 39.68% | +38.26pp | [35.97, 40.6] | 0.0 | 15/766 |
| lighting/shadow G→J | G_auto_deep_vs_J_fakeshield | 1963 | 41.01% → 98.17% | +57.16pp | [54.97, 59.3] | 0.0 | 7/1129 |
| 通用lighting分句 G→J | G_auto_deep_vs_J_fakeshield | 1963 | 5.40% → 57.00% | +51.60pp | [49.21, 54.1] | 0.0 | 48/1061 |
| lighting/shadow I→J | I_fakevlm_vs_J_fakeshield | 1963 | 23.79% → 98.17% | +74.38pp | [72.44, 76.21] | 0.0 | 5/1465 |

- 说明：G 的配对分母为 G有synthesis且与I/J同图可比的1963张（explicit/quality指标），故所有配对n≤1963；GT/Pred配对分母按子集与共同可评价/全分母分别给出（见CSV）。不带删除/换样。

## 12. 交付物、工作台增量与校验

- 目录：`sft_data/benchmark2000_explanation_consistency_14204_20261230/`，含 REQUIRED：`REPORT_14204.md`、`EXECUTIVE_SUMMARY_14204.md`、`EVALUATION_PROTOCOL_14204.md`、`analysis/`、`audit/`、`review_delta/`。
- 增量工作台数据 `review_delta/`：JSON/CSV/file:// JS；2000样本、40,885逐句mentions、94路由审计、G证据审计、随机200、典型问题集512唯一/618行、AI预审8、人工空白表712行（200+512）；资源引用缺失 **0**；仅新增G最终区域叠加 156 张，未重复打包原图/GT/专家热图；ZIP `review_delta_14204.zip` **29163571 B**，SHA256 `8ffd5c976e3a9ff62e48cb8b482da326124454dd6da11a63ef74646bfdb21ee2`；字段说明 `review_delta/FIELD_SCHEMA_14204.md`，资源映射 `review_delta/data/resource_map.json`。
- 可复现脚本：`scripts/explanation_consistency_14204_common.py`、`scripts/test_explanation_consistency_14204.py`（13/13 OK）、`scripts/analyze_explanations_14204.py`、`scripts/audit_j_route_14204.py`、`scripts/audit_g_evidence_14204.py`、`scripts/build_review_delta_14204.py`、`scripts/render_report_14204.py`、`scripts/finalize_docs_14204.py`。
- 边界：未修改正式 Base/运行时/权重/阈值/提示词，未改 A–J 正式成绩、原有工作台或历史数据；未重跑模型/专家；未 SFT；未合并 main；大数据保留云端。

## 13. 局限与人工待审声明

1. 本报告全部为自动/规则代理：对象/方位/依据词典、否定/假设/排除、空间 containment 栅格均为可复现近似；语义层面的“解释正确/证据支持结论/对象准确”必须由独立视觉人工审核确认，当前人工字段全 blank pending。
2. G 37条无 synthesis 的样本仅单列，未以 report/reasoning 静默替代；G report/reasoning 为内部文本诊断，阶段传递是文本级比较而非模型唯一输入链证明。
3. I 无原生定位，Explanation–GT 仅在可解析局部方位时做辅助（覆盖率约5%），其余定位/预测指标 N/A；I 的解释规则恢复含语言边界/模板误判。
4. J DTE 为英文模板化清单式回答，光照/阴影等依据词高频出现；MFLM 只输出 [SEG]，其原始输出不含语义解释；94条路由异常与6条解析歧义已独立复核，反事实不生成新掩码、不覆盖正式成绩。
5. 多区域/大面积目标、方向词指代不明、前景/背景深度词均已单列或排除出可评价空间代理；空间代理不能替代真实像素IoU；高IoU≠解释可靠。
6. AI预审仅看已有缩略/叠加图的8个案例，不是独立人工金标；典型问题集与随机200重叠53个但分开统计。

## 14. 对 14.204.md 结尾 8 个问题的回答

1. **三组解释各自优势和主要问题？** G（自主深判）：优势是解释最完整/具体，可用1963中 99.64% 给出任意明确判断、95.26% 含具体对象、74.12% 对象+位置同句、100.00% 有依据、仅标签0、去模板重复0/唯一率100.00%；有独立专家证据可追溯（证据ID/候选ID缺失0、数值引用直接+阈值可支持10724/10763、accepted区域候选bbox精确匹配359/362样本（373/376区域））。主要问题是37/2000无synthesis；强证据未采纳样本既有41/独立候选crosscheck 139、弱证据过度采纳既有131、强宣称无强候选116样本（字段reasoning102/synthesis18/report7）、Ledger检查命中141样本（defect101）、未测量写成已测量11样本/已测量写成未测量8；解释-预测矛盾（全2000：文字阴性但预测存在21、文字肯定无预测140、空间矛盾8）；synthesis方向与最终区域disjoint 69/362有区域样本；report→synthesis新增无来源事实36样本。I（FakeVLM）：优势是输出简洁、全部有显式标签、异常字符/重复原记录有记录、无定位故无预测矛盾；主要问题仅29.25%含具体内容、65.25%仅标签/套话（严格仅标签40.20%+套话25.05%）、GT空间可评价仅4.75%（edited800）、原始文本重复77.65%、去模板唯一率23.65%、模板分句实例占28.78%、异常字符1300/2000、截断317/2000。J（FakeShield）：优势是几乎100%结构化完整（complete_specific 99.80%）、含具体对象99.95%/依据99.95%、提供像素掩码且正式定位优于G（primary783 bbox/mask IoU 0.1912/0.1583 vs G0.1642/0.1395）、GT空间可评价覆盖42.40%高于G25.29%；主要问题lighting/shadow依据98.10%（通用无对象/位置分句56.55%，最高频固定lighting模板157次）、固定核查清单模板化（句级去模板全文本唯一但lighting固定子句重复157次、成对4-gram Jaccard均值0.2334三组最高，句级模板指标对此存在口径低估）、高IoU下仍有解释-方位错误（AI案例a501/c635/8c4b，primary783高maskIoU但解释可疑J 6条）、94条官方路由异常（64未编辑局部掩码FP+23真实编辑低IoU掩码）、MFLM前缀与阴性DTE冲突94/94、解释-预测全2000空间矛盾114条/文字阴性但预测存在84、文字肯定无预测17。
2. **哪一组更能指出图片中具体且正确的异常对象？** 自动代理不能证明“正确”，只能答“具体+空间对应”：G 的“对象+位置同句”率74.12% vs J 39.85% vs I1.40%；G 比 J 高 34.44pp（配对Δ=J−G=-34.44pp，p=0.0，CI(Δ)=[-37.24, -31.64]），即G描述更具体。但局部空间正确性代理上，primary783 GT可评价条件一致率 G 73.74%（覆盖198/783=25.29%）与 J 66.87%（覆盖332/783=42.40%）；共同可评价n=111时两者均为72.97%/72.97%（p=1.0），全分母配对n=769 J更高+9.49pp（p=2.45e-06），但J覆盖高约42.40% vs G25.29%。高IoU案例J多次文字方位错（a501/c635），G也存在文字对象错（8c4b）。因此数据只支持G描述更具体、J局部空间覆盖更广；**不能自动判定哪组对象语义正确率更高**，必须依赖独立人工视觉审核（当前人工字段 pending）。
3. **高定位IoU是否意味着解释可靠？** 否。primary783中高maskIoU≥0.5样本 G 109 / J 125，按严格自动代理仍各有 G 2 / J 6 条“高IoU但解释阴性/矛盾/仅标签”；AI预审对照案例 a501（J mask IoU≈0.948却说lower right，实际狗在lower left）、c635（J mask IoU≈0.953、G bbox IoU≈0.753但J文字说lower right cat paw，区域是左下鼠标）、8c4b（G bbox≈0.75框左脸但synthesis说右侧奖杯嵌入人脸）直接说明高IoU不保证解释文字正确。定位指标好只说明空间掩码重叠，不等于对象/依据/结论语义正确。
4. **G和J各有多少解释与自身定位矛盾？** 按统一自动代理（全2000，G有synthesis1963/IJ2000；数字为规则代理，语义矛盾需人工）：G 可评价空间代理296（明确一致214/部分72/矛盾8，另target_missing2），文字阴性但预测存在 21、文字肯定但无预测 140、文字肯定但位置无法映射（local_unmapped 26 + abnormal_unmapped 2）、affirmative_global_vs_prediction 16；J 可评价空间代理738（一致470/部分153/矛盾114，另target_missing1），文字阴性但预测存在 84、文字肯定但无预测 17、local_unmapped 74+abnormal_unmapped 9。条件可评价一致 G 72.30% vs J 63.69%（G可评价覆盖率14.80% vs J36.90%，不同覆盖不可直接排名）。primary783：G可评价181、一致143、部分35、矛盾3；J可评价330、一致221、部分72、矛盾37；共同可评价配对J的明确矛盾比例显著高于G（paired pred_contradictory_among_both_evaluable G 0.92% vs J 13.76%，Δ+12.84pp,p=0.00052）。
5. **FakeShield 94条路由异常究竟影响了多少正式结果？** 独立复核确认94条=88真实阴性缺固定短语+6否定直拍/插画解析歧义；94/94 MFLM输入含固定 `This photo has been tampered.` 并与阴性DTE原文冲突；87非空/7空；对未编辑真值产生64条局部掩码FP；23条真实编辑全非空但Mean mask IoU 0.009399/Max0.124452，仅1条hit≥0.1，10条严格IoU=0。反事实S1（按DTE解析标签全跳过94）：局部掩码FP official 499→435（−64）、SF official 14→7、精确率0.4492→0.4689、召回0.5088→0.48、F1 0.4771→0.4744、总体Acc不变0.587、primary783预测Any 368、bbox/mask IoU 0.1888/0.158、hit bbox/mask 255/209；S2（6歧义按阳性+88跳过）：总体Acc0.589、MacroF1 0.5889、局部文字F1 0.473（FP 446）、局部掩码F1 0.4726（FP 441）、SF 7。即：对总体Acc影响0~+0.2pp、对主定位均值影响约−0.2pp以内，但带来64个未编辑局部FP和严重逐案低IoU错误，属于机制真实缺陷而非全局排名大幅改变；正式§14.203成绩未改。
6. **G的独立专家证据是否真正被最终报告准确利用？** 部分准确、非完全可靠。正面：2000/2000 executed_order与evidence_audit flags及trace证据源一致，证据ID/候选ID缺失0，10763次工具数值引用中直接支持8995+阈值/区间支持1729=10724（99.64%），不可支持39（33样本）；accepted区域359/362样本精确匹配候选bbox（373/376区域），reason数值无不可支持项，多来源候选无低重叠错误合并。问题：Ledger独立检查141样本命中（101 defect级；kinds={'misattributed_field': 54, 'misattributed_value': 8, 'ambiguous_attribution': 30, 'comparison_inequality_mismatch': 20, 'direction_conflict': 21, 'fabricated_expert_result': 15, 'fabricated_value': 20, 'unsupported_rule_threshold': 4}）；独立规则发现11样本把未测量写成已测量、8样本把已测量写成未测量；2个accepted区域证据ID来源与候选工具不匹配；69个有区域样本synthesis方向与最终区域方位disjoint；强证据/候选肯定宣称但无强候选：reasoning102/synthesis18/report7；强候选未采纳crosscheck 139样本（既有strong_hit_not_adopted 41）、无强候选但final Tampered独立120/summary 129、既有weak_evidence_over_adoption 131；阶段传递report→synthesis新增无来源事实36样本（事实38项）、report/synthesis显式结论矛盾83样本、局部矛盾51样本；reasoning→report测量工具丢失样本率68.77%、数值丢失率98.15%、结论矛盾59。结论：G确实有独立可追溯证据，数值/ID层面高保真，但最终面向用户的synthesis仍会出现对象/方位与最终区域不一致、忽略强证据/夸大弱证据与归因错误；不能说“已准确利用”，只能部分支持其证据优势，需人工复核典型问题集。
7. **我们有哪些优势已得到数据支持，哪些仍需人工审核？** 数据支持：G完整性/具体性代理最高（任意明确判断99.64%、具体对象95.26%、对象+位置74.12%、仅标签0、去模板重复0），证据链可追溯性（工具/ID一致、数值支持10724/10763=99.64%、候选bbox匹配359/362、多源错误合并0），且能给出面向用户的证据化综合解释；相对I的标签/模板问题（仅标签/套话65.25%、原始重复77.65%）和J的通用lighting模板（lighting 98.10%/通用分句56.55%）有可测差异；J在定位指标上优于G（bbox .1912 vs .1642，mask .1583 vs .1395）且GT可评价覆盖更高（42.40% vs25.29%）。仍需人工审核：G对象/方位描述是否语义正确（如8c4b文字与框不符）、证据是否真支持结论/强证据未采纳是否正确、弱证据过度采纳边界；J的lighting/阴影描述对具体图片是否真实对应及94条中掩码是否偶然命中；I的解释是否部分真实（虽有模板问题）；AI预审仅8例不能替代人工；最终人工评分表全pending。
8. **哪些结果值得用于论文、组会和系统对比展示？** ① 94条官方路由异常机制复核+反事实S1/S2（64 FP、23真实编辑IoU≈0.0094、6条否定直拍解析歧义、MFLM前缀冲突94/94）；② G证据可追溯性审计与阶段传递（Ledger缺陷101/141样本、数值支持99.64%但归因/方向/强证据未采纳、阶段新增事实36/结论矛盾83等）；③ 高IoU≠解释可靠的代表案例（a501/c635/8c4b）与解释-预测矛盾统计；④ 三组模板化对比（J lighting98.10%/通用分句56.55% vs I标签/套话65.25%/原始重复77.65% vs G完整性/具体性高且去模板重复0）；⑤ 8例AI预审与典型问题集512唯一/618行、随机200分层代表集，可直接接入本地工作台可视化；⑥ 负结果与局限：G仍有37无synthesis、强证据未采纳/弱证据过度采纳、J定位优势与模板缺陷、I无定位与解释缺失；⑦ 协议层面将自动/规则代理、AI预审与独立人工审核严格分离，可作为组会/论文可解释鉴伪评价方法学基线。

- 停止点：§14.204 完成分析、增量数据包、报告/文档与提交推送后停止等待审核；未修改正式 Base/A–J 成绩/历史产物，未重跑模型/专家，未 SFT，未合并 main。
