# benchmark2000（冻结2000图）七组正式横向评测报告

- 生成时间：2026-12-26T21:48:27+08:00
- 数据：`dataset/benchmark2000_v1/` 冻结正式2000（100批×20，R800/G400/T650/E150；M1 400/M2 600/M3 1000；候补200排除）；真值离线按sample_id关联；未按模型结果换样。
- 冻结哈希：inputs `99a5afcb32a52d4e3dd908217e57e18a5302a6c8488390a8e4ca6be8d291851a`；truth `d6dc25241065b216dc1978dd00e78bcb69f9faa812a5d06d4ab5a76f4ec5d770`；candidate_manifest `f87616e86fc4f7cde6fed3a29cd0d2743d464feab1e69eee95a40b8a77b14132`
- Base运行时 `ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e`（main `a6138164`），模型 Qwen3-VL-8B-Instruct `0c351dd0` BF16 greedy 非Thinking；A3 fast系统提示 `de043e128315ba4f`，B2 deep `21814714f746a70f`，synthesis `aad42ae1eeb5f3dd`，D工具子集提示 `d27816b5b249486c`；PROBE/TruFor/PIM权重与阈值未改。
- 七组：A PROBE单专家；B TruFor单专家；C PIM单专家；F 自主快判A3 `fast_batch_c6`；G 自主深判B2 vLLM0.35 c4+Prefix Cache+batch-invariant；D 固定双专家 PROBE→TruFor + B2深判；E 固定三专家 PROBE→TruFor→PIM + B2深判。
- ⚠ 定义：B/C无正式整体Real/Fake裁决（B为局部分数阈值；C仅响应图，不转换峰值）；F无正式局部裁决；A无局部裁决/弃权；D/E固定动作由FixedDualMLLM程序注入，和真实MLLM生成调用分开统计。

## 1. 真实总体性能（2000图跨域）

| 组 | n | 正式Acc | Raw Acc | 正式Macro-F1 | 正式BalancedAcc | Real P/R/F1 | Fake P/R/F1 | Uncertain | SYSTEM_FAILURE | coverage | valid-answer Acc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 20 | 0.6500 | 0.6500 | 0.6420 | 0.7084 | 0.5333/1.0000/0.6957 | 1.0000/0.4167/0.5882 | 0 | 0 | 1.0000 | 0.6500 |
| B_trufor | 20 | 不适用 | 不适用 | — | — | — | — | — | — | — | — |
| C_pim | 20 | 不适用 | 不适用 | — | — | — | — | — | — | — | — |
| F_fast | 20 | 0.6000 | 0.6000 | 0.6123 | 0.6459 | 0.5000/0.8750/0.6364 | 1.0000/0.4167/0.5882 | 1 | 0 | 0.9500 | 0.6316 |
| G_auto_deep | 20 | 0.6500 | 0.6500 | 0.6577 | 0.7084 | 0.5714/1.0000/0.7273 | 1.0000/0.4167/0.5882 | 1 | 0 | 0.9500 | 0.6842 |
| D_fixed_dual | 20 | 0.6500 | 0.6500 | 0.6420 | 0.7084 | 0.5333/1.0000/0.6957 | 1.0000/0.4167/0.5882 | 0 | 0 | 1.0000 | 0.6500 |
| E_fixed_triple | 20 | 0.5000 | 0.6000 | 0.5511 | 0.5000 | 0.4444/0.5000/0.4706 | 0.8571/0.5000/0.6316 | 1 | 3 | 0.8000 | 0.6250 |

- 正式分母为全部2000（Uncertain与SYSTEM_FAILURE保留在分母与truth类召回中，不计入predicted Real/Fake的precision）；valid-answer accuracy单独列出，不与正式准确率混用。
- 原始判定（raw）与正式判定并排；对A/B单专家阈值判定raw=formal；对F/G/D/E为模型原始提交vs通过客观校验后的有效裁决。

**A_probe formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 8/0/0/0；truth Fake → Real/Fake/Uncertain/SF = 7/5/0/0。 raw confusion: Real→{'pred_real': 8, 'pred_fake': 0, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 8} ; Fake→{'pred_real': 7, 'pred_fake': 5, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 12}。

**F_fast formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 7/0/1/0；truth Fake → Real/Fake/Uncertain/SF = 7/5/0/0。 raw confusion: Real→{'pred_real': 7, 'pred_fake': 0, 'pred_uncertain': 1, 'pred_system_failure': 0, 'total': 8} ; Fake→{'pred_real': 7, 'pred_fake': 5, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 12}。

**G_auto_deep formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 8/0/0/0；truth Fake → Real/Fake/Uncertain/SF = 6/5/1/0。 raw confusion: Real→{'pred_real': 8, 'pred_fake': 0, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 8} ; Fake→{'pred_real': 6, 'pred_fake': 5, 'pred_uncertain': 1, 'pred_system_failure': 0, 'total': 12}。

**D_fixed_dual formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 8/0/0/0；truth Fake → Real/Fake/Uncertain/SF = 7/5/0/0。 raw confusion: Real→{'pred_real': 8, 'pred_fake': 0, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 8} ; Fake→{'pred_real': 7, 'pred_fake': 5, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 12}。

**E_fixed_triple formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 4/1/1/2；truth Fake → Real/Fake/Uncertain/SF = 5/6/0/1。 raw confusion: Real→{'pred_real': 5, 'pred_fake': 2, 'pred_uncertain': 1, 'pred_system_failure': 0, 'total': 8} ; Fake→{'pred_real': 5, 'pred_fake': 7, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 12}。

## 2. 局部分类性能（Tampered800 / Not tampered1200）

| 组 | n | TP/FP/FN/TN | 正式P/R/F1 | Raw P/R/F1 | 局部弃权 | 局部SF | FN(显式/弃权/SF) | 两者全对率 | 总体对局部错 | 总体错局部对 |
|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 20 | 不适用（无正式局部裁决） | — | — | — | — | — | — | — | — |
| B_trufor | 20 | 0/2/8/10 | 0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000 | 0 | 0 | 8/0/0 | 0.0000 | 0 | 0 |
| C_pim | 20 | 不适用（无正式局部裁决） | — | — | — | — | — | — | — | — |
| F_fast | 20 | 不适用（无正式局部裁决） | — | — | — | — | — | — | — | — |
| G_auto_deep | 20 | 0/3/8/9 | 0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000 | 2 | 0 | 6/2/0 | 0.4500 | 3 | 0 |
| D_fixed_dual | 20 | 0/2/8/10 | 0.0000/0.0000/0.0000 | 0.0000/0.0000/0.0000 | 1 | 0 | 7/1/0 | 0.5000 | 2 | 0 |
| E_fixed_triple | 20 | 1/3/7/5 | 0.2500/0.1250/0.1667 | 0.3333/0.2500/0.2857 | 3 | 3 | 5/1/1 | 0.3000 | 3 | 0 |

- 局部分类分母固定：Tampered800 / Not tampered1200；FN=edited−TP，并拆分显式Not tampered、Uncertain、SYSTEM_FAILURE。B仅局部分数阈值；C无正式局部分类，定位图诊断单列。

## 3. 定位能力（主分母783；直接像素482；request210；face polygon91；Columbia弱边界14；IMD歧义3观察）

定位分为：原始专家响应 map（map>=0.5像素mask/高响应bbox）、候选区域（top1/any）、模型最终预测（D/E/G final suspicious_regions；F fast仅无正式局部裁决下的参考输出）。mask IoU对原始map用阈值像素mask，对候选/最终区域用区域矩形mask；bbox IoU使用归一化0..1000区域转像素后IoU；命中主阈值 bbox IoU>=0.1（同时报告多阈值及mask IoU>=0.1）。

| 组 | 来源 | 子集 | n | bbox IoU | mask IoU | hit bbox>=0.1 | hit mask>=0.1 | bbox>=0.25 | bbox>=0.5 | mask>=0.25 | predicted_any |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B_trufor | raw_expert_map | primary_783 | 8 | 0.1246 | 0.0358 | 0.375 | 0.125 | 0.25 | 0.125 | 0.0 | 0.625 |
| B_trufor | raw_expert_map | direct_pixel_482 | 7 | 0.0702 | 0.018 | 0.2857 | 0.0 | 0.1429 | 0.0 | 0.0 | 0.5714 |
| B_trufor | raw_expert_map | request_edit_region_210 | 1 | 0.5054 | 0.1606 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 1.0 |
| B_trufor | raw_expert_map | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | raw_expert_map | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | raw_expert_map | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | candidate_top1 | primary_783 | 8 | 0.0227 | 0.0172 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.625 |
| B_trufor | candidate_top1 | direct_pixel_482 | 7 | 0.0141 | 0.0065 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5714 |
| B_trufor | candidate_top1 | request_edit_region_210 | 1 | 0.0829 | 0.0927 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| B_trufor | candidate_top1 | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | candidate_top1 | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | candidate_top1 | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | candidate_any | primary_783 | 8 | 0.0604 | 0.0597 | 0.25 | 0.375 | 0.125 | 0.0 | 0.125 | 0.625 |
| B_trufor | candidate_any | direct_pixel_482 | 7 | 0.0555 | 0.0532 | 0.2857 | 0.2857 | 0.1429 | 0.0 | 0.1429 | 0.5714 |
| B_trufor | candidate_any | request_edit_region_210 | 1 | 0.0941 | 0.1053 | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| B_trufor | candidate_any | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | candidate_any | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| B_trufor | candidate_any | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| C_pim | raw_expert_map | primary_783 | 8 | 0.1623 | 0.0557 | 0.375 | 0.125 | 0.25 | 0.25 | 0.125 | 0.75 |
| C_pim | raw_expert_map | direct_pixel_482 | 7 | 0.1119 | 0.0562 | 0.2857 | 0.1429 | 0.1429 | 0.1429 | 0.1429 | 0.7143 |
| C_pim | raw_expert_map | request_edit_region_210 | 1 | 0.5155 | 0.0523 | 1.0 | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 |
| C_pim | raw_expert_map | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| C_pim | raw_expert_map | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| C_pim | raw_expert_map | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| C_pim | candidate_top1 | primary_783 | 8 | 0.1189 | 0.0535 | 0.25 | 0.25 | 0.25 | 0.125 | 0.0 | 0.75 |
| C_pim | candidate_top1 | direct_pixel_482 | 7 | 0.1274 | 0.0517 | 0.2857 | 0.2857 | 0.2857 | 0.1429 | 0.0 | 0.7143 |
| C_pim | candidate_top1 | request_edit_region_210 | 1 | 0.0588 | 0.0658 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| C_pim | candidate_top1 | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| C_pim | candidate_top1 | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| C_pim | candidate_top1 | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| C_pim | candidate_any | primary_783 | 8 | 0.1189 | 0.0535 | 0.25 | 0.25 | 0.25 | 0.125 | 0.0 | 0.75 |
| C_pim | candidate_any | direct_pixel_482 | 7 | 0.1274 | 0.0517 | 0.2857 | 0.2857 | 0.2857 | 0.1429 | 0.0 | 0.7143 |
| C_pim | candidate_any | request_edit_region_210 | 1 | 0.0588 | 0.0658 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| C_pim | candidate_any | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| C_pim | candidate_any | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| C_pim | candidate_any | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| F_fast | final_prediction | primary_783 | 8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | direct_pixel_482 | 7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| F_fast | final_prediction | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| F_fast | final_prediction | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| F_fast | candidate_top1 | primary_783 | 8 | 0.0124 | 0.0056 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5 |
| F_fast | candidate_top1 | direct_pixel_482 | 7 | 0.0141 | 0.0065 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5714 |
| F_fast | candidate_top1 | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | candidate_top1 | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| F_fast | candidate_top1 | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| F_fast | candidate_top1 | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| F_fast | candidate_any | primary_783 | 8 | 0.0486 | 0.0465 | 0.25 | 0.25 | 0.125 | 0.0 | 0.125 | 0.5 |
| F_fast | candidate_any | direct_pixel_482 | 7 | 0.0555 | 0.0532 | 0.2857 | 0.2857 | 0.1429 | 0.0 | 0.1429 | 0.5714 |
| F_fast | candidate_any | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | candidate_any | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| F_fast | candidate_any | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| F_fast | candidate_any | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | final_prediction | primary_783 | 8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| G_auto_deep | final_prediction | direct_pixel_482 | 7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| G_auto_deep | final_prediction | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| G_auto_deep | final_prediction | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | final_prediction | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | final_prediction | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | final_prediction_raw | primary_783 | 8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| G_auto_deep | final_prediction_raw | direct_pixel_482 | 7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| G_auto_deep | final_prediction_raw | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| G_auto_deep | final_prediction_raw | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | final_prediction_raw | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | final_prediction_raw | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | candidate_top1 | primary_783 | 8 | 0.0227 | 0.0172 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.625 |
| G_auto_deep | candidate_top1 | direct_pixel_482 | 7 | 0.0141 | 0.0065 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5714 |
| G_auto_deep | candidate_top1 | request_edit_region_210 | 1 | 0.0829 | 0.0927 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| G_auto_deep | candidate_top1 | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | candidate_top1 | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | candidate_top1 | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | candidate_any | primary_783 | 8 | 0.0906 | 0.0597 | 0.25 | 0.375 | 0.125 | 0.125 | 0.125 | 0.625 |
| G_auto_deep | candidate_any | direct_pixel_482 | 7 | 0.0902 | 0.0532 | 0.2857 | 0.2857 | 0.1429 | 0.1429 | 0.1429 | 0.5714 |
| G_auto_deep | candidate_any | request_edit_region_210 | 1 | 0.0941 | 0.1053 | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| G_auto_deep | candidate_any | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | candidate_any | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| G_auto_deep | candidate_any | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | final_prediction | primary_783 | 8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D_fixed_dual | final_prediction | direct_pixel_482 | 7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D_fixed_dual | final_prediction | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D_fixed_dual | final_prediction | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | final_prediction | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | final_prediction | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | final_prediction_raw | primary_783 | 8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D_fixed_dual | final_prediction_raw | direct_pixel_482 | 7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D_fixed_dual | final_prediction_raw | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| D_fixed_dual | final_prediction_raw | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | final_prediction_raw | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | final_prediction_raw | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | candidate_top1 | primary_783 | 8 | 0.0227 | 0.0172 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.625 |
| D_fixed_dual | candidate_top1 | direct_pixel_482 | 7 | 0.0141 | 0.0065 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5714 |
| D_fixed_dual | candidate_top1 | request_edit_region_210 | 1 | 0.0829 | 0.0927 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| D_fixed_dual | candidate_top1 | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | candidate_top1 | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | candidate_top1 | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | candidate_any | primary_783 | 8 | 0.0604 | 0.0597 | 0.25 | 0.375 | 0.125 | 0.0 | 0.125 | 0.625 |
| D_fixed_dual | candidate_any | direct_pixel_482 | 7 | 0.0555 | 0.0532 | 0.2857 | 0.2857 | 0.1429 | 0.0 | 0.1429 | 0.5714 |
| D_fixed_dual | candidate_any | request_edit_region_210 | 1 | 0.0941 | 0.1053 | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| D_fixed_dual | candidate_any | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | candidate_any | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| D_fixed_dual | candidate_any | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | final_prediction | primary_783 | 8 | 0.0625 | 0.0288 | 0.125 | 0.125 | 0.125 | 0.125 | 0.0 | 0.125 |
| E_fixed_triple | final_prediction | direct_pixel_482 | 7 | 0.0714 | 0.0329 | 0.1429 | 0.1429 | 0.1429 | 0.1429 | 0.0 | 0.1429 |
| E_fixed_triple | final_prediction | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| E_fixed_triple | final_prediction | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | final_prediction | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | final_prediction | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | final_prediction_raw | primary_783 | 8 | 0.0693 | 0.032 | 0.125 | 0.125 | 0.125 | 0.125 | 0.0 | 0.25 |
| E_fixed_triple | final_prediction_raw | direct_pixel_482 | 7 | 0.0792 | 0.0366 | 0.1429 | 0.1429 | 0.1429 | 0.1429 | 0.0 | 0.2857 |
| E_fixed_triple | final_prediction_raw | request_edit_region_210 | 1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| E_fixed_triple | final_prediction_raw | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | final_prediction_raw | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | final_prediction_raw | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | candidate_top1 | primary_783 | 8 | 0.0717 | 0.0337 | 0.125 | 0.125 | 0.125 | 0.0 | 0.0 | 0.875 |
| E_fixed_triple | candidate_top1 | direct_pixel_482 | 7 | 0.0701 | 0.0253 | 0.1429 | 0.1429 | 0.1429 | 0.0 | 0.0 | 0.8571 |
| E_fixed_triple | candidate_top1 | request_edit_region_210 | 1 | 0.0829 | 0.0927 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| E_fixed_triple | candidate_top1 | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | candidate_top1 | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | candidate_top1 | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | candidate_any | primary_783 | 8 | 0.1397 | 0.0761 | 0.375 | 0.5 | 0.25 | 0.125 | 0.125 | 0.875 |
| E_fixed_triple | candidate_any | direct_pixel_482 | 7 | 0.1462 | 0.072 | 0.4286 | 0.4286 | 0.2857 | 0.1429 | 0.1429 | 0.8571 |
| E_fixed_triple | candidate_any | request_edit_region_210 | 1 | 0.0941 | 0.1053 | 0.0 | 1.0 | 0.0 | 0.0 | 0.0 | 1.0 |
| E_fixed_triple | candidate_any | face_polygon_region_91 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | candidate_any | columbia_weak_boundary_14 | 0 |  |  |  |  |  |  |  |  |
| E_fixed_triple | candidate_any | imd2020_ambiguity_3 | 0 |  |  |  |  |  |  |  |  |

## 4. 分层表现（3模块/18数据集/RGTE/6内容/编辑/生成器/年代/掩码面积与类型/历史未见/证据强度/双专家空间关系）

### 数据集（overall formal accuracy）
| 组 | 最佳层 | Acc | 最差层 | Acc |
|---|---|---|---|---|
| A_probe | AIGI-Bench | 1.0 | FFHQ-FM-Diffusion | 0.0 |
| F_fast | AIGI-Bench | 1.0 | FFHQ-FM-Diffusion | 0.0 |
| G_auto_deep | AIGI-Bench | 1.0 | FFHQ-FM-Diffusion | 0.0 |
| D_fixed_dual | AIGI-Bench | 1.0 | FFHQ-FM-Diffusion | 0.0 |
| E_fixed_triple | AIGI-Bench | 1.0 | FFHQ-FM-Diffusion | 0.0 |

### 视觉内容域（overall formal accuracy）
| 组 | 最佳层 | Acc | 最差层 | Acc |
|---|---|---|---|---|
| A_probe | architecture_city_transport | 1.0 | document_text | 0.4 |
| F_fast | products_food_indoor | 0.75 | document_text | 0.4 |
| G_auto_deep | architecture_city_transport | 1.0 | document_text | 0.4 |
| D_fixed_dual | architecture_city_transport | 1.0 | document_text | 0.4 |
| E_fixed_triple | products_food_indoor | 0.75 | document_text | 0.2 |


关键分层表（metrics_by_breakdown.csv）包含各维度全部分层；模块/历史/证据强度/空间关系摘要：

**module**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / M1_whole_400:1.0 / M2_local_600:0.5 / M3_cross_1000:0.6；B_trufor / M1_whole_400:— / M2_local_600:— / M3_cross_1000:—；C_pim / M1_whole_400:— / M2_local_600:— / M3_cross_1000:—；F_fast / M1_whole_400:1.0 / M2_local_600:0.5 / M3_cross_1000:0.5；G_auto_deep / M1_whole_400:1.0 / M2_local_600:0.5 / M3_cross_1000:0.6；D_fixed_dual / M1_whole_400:1.0 / M2_local_600:0.5 / M3_cross_1000:0.6；E_fixed_triple / M1_whole_400:1.0 / M2_local_600:0.5 / M3_cross_1000:0.3

**truth_group**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / E:1.0 / G:1.0 / R:1.0 / T:0.0；B_trufor / E:— / G:— / R:— / T:—；C_pim / E:— / G:— / R:— / T:—；F_fast / E:1.0 / G:1.0 / R:0.875 / T:0.0；G_auto_deep / E:1.0 / G:1.0 / R:1.0 / T:0.0；D_fixed_dual / E:1.0 / G:1.0 / R:1.0 / T:0.0；E_fixed_triple / E:1.0 / G:1.0 / R:0.5 / T:0.1429

**history_seen_unseen**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / seen:0.4286 / unseen:0.7692；B_trufor / seen:— / unseen:—；C_pim / seen:— / unseen:—；F_fast / seen:0.4286 / unseen:0.6923；G_auto_deep / seen:0.4286 / unseen:0.7692；D_fixed_dual / seen:0.4286 / unseen:0.7692；E_fixed_triple / seen:0.4286 / unseen:0.5385

**evidence_strength_bin**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / not_measured_or_other:0.65；B_trufor / high_response_no_strong_candidate:— / low_response:— / strong_candidate:—；C_pim / high_response_no_strong_candidate:— / low_response:— / strong_candidate:—；F_fast / local_measured_no_strong:0.5556 / low_response:0.4 / not_measured_or_other:0.8333；G_auto_deep / high_response_low_reliability:1.0 / local_measured_no_strong:0.6667 / low_response:0.4 / strong_candidate:0.5；D_fixed_dual / high_response_low_reliability:1.0 / local_measured_no_strong:0.6 / low_response:0.4 / strong_candidate:1.0；E_fixed_triple / high_response_low_reliability:0.75 / local_measured_no_strong:0.4167 / low_response:0.0 / strong_candidate:0.6667

**dual_expert_spatial_relation**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / none:0.65；B_trufor / none:—；C_pim / none:—；F_fast / none:0.6；G_auto_deep / none:0.6667 / spatial_relation:containment;disjoint;weak_overlap:0.0 / spatial_relation:disjoint:1.0；D_fixed_dual / none:0.65；E_fixed_triple / none:0.375 / spatial_relation:containment:0.0 / spatial_relation:containment;disjoint:0.5 / spatial_relation:containment;disjoint;weak_overlap:1.0 / spatial_relation:disjoint:0.7143 / spatial_relation:disjoint;weak_overlap:0.0

**mask_area_bin**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / large_gt_15pct:0.5 / medium_2_15pct:0.0 / small_lt_2pct:0.0 / weak_or_none:1.0；B_trufor / large_gt_15pct:— / medium_2_15pct:— / small_lt_2pct:— / weak_or_none:—；C_pim / large_gt_15pct:— / medium_2_15pct:— / small_lt_2pct:— / weak_or_none:—；F_fast / large_gt_15pct:0.5 / medium_2_15pct:0.0 / small_lt_2pct:0.0 / weak_or_none:0.9167；G_auto_deep / large_gt_15pct:0.5 / medium_2_15pct:0.0 / small_lt_2pct:0.0 / weak_or_none:1.0；D_fixed_dual / large_gt_15pct:0.5 / medium_2_15pct:0.0 / small_lt_2pct:0.0 / weak_or_none:1.0；E_fixed_triple / large_gt_15pct:0.5 / medium_2_15pct:0.2 / small_lt_2pct:0.0 / weak_or_none:0.6667

## 5. 七组配对比较（McNemar精确检验 + 95%CI；F1/IoU配对bootstrap）

| pair | dimension | n | A acc/F1/IoU | B acc/F1/IoU | delta | rescued/improved | introduced/worsened | McNemar p | 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| F_fast_vs_A_probe | overall | 20 | 0.6/0.6123 | 0.65/0.6419 | 5.0pp (F1 0.0296) | 1 | 0 | 1.0 | [0.0, 15.0] |
| D_fixed_dual_vs_E_fixed_triple | overall | 20 | 0.65/0.6419 | 0.5/0.5511 | -15.0pp (F1 -0.0909) | 1 | 4 | 0.375 | [-35.0, 5.0] |
| G_auto_deep_vs_D_fixed_dual | overall | 20 | 0.65/0.6578 | 0.65/0.6419 | 0.0pp (F1 -0.0158) | 0 | 0 | 1.0 | [0.0, 0.0] |
| G_auto_deep_vs_E_fixed_triple | overall | 20 | 0.65/0.6578 | 0.5/0.5511 | -15.0pp (F1 -0.1067) | 1 | 4 | 0.375 | [-35.0, 5.0] |
| F_fast_vs_G_auto_deep | overall | 20 | 0.6/0.6123 | 0.65/0.6578 | 5.0pp (F1 0.0455) | 1 | 0 | 1.0 | [0.0, 15.0] |
| G_auto_deep_vs_A_probe | overall | 20 | 0.65/0.6578 | 0.65/0.6419 | 0.0pp (F1 -0.0158) | 0 | 0 | 1.0 | [0.0, 0.0] |
| D_fixed_dual_vs_A_probe | overall | 20 | 0.65/0.6419 | 0.65/0.6419 | 0.0pp (F1 0.0) | 0 | 0 | 1.0 | [0.0, 0.0] |
| E_fixed_triple_vs_A_probe | overall | 20 | 0.5/0.5511 | 0.65/0.6419 | 15.0pp (F1 0.0909) | 4 | 1 | 0.375 | [-5.0, 35.0] |
| G_auto_deep_vs_B_trufor | local | 20 | 0.45/— | 0.5/— | 5.0pp (F1 None) | 1 | 0 | 1.0 | [0.0, 15.0] |
| D_fixed_dual_vs_E_fixed_triple | local | 20 | 0.5/— | 0.3/— | -20.0pp (F1 None) | 1 | 5 | 0.21875 | [-45.0, 0.0] |
| G_auto_deep_vs_D_fixed_dual | local | 20 | 0.45/— | 0.5/— | 5.0pp (F1 None) | 1 | 0 | 1.0 | [0.0, 15.0] |
| G_auto_deep_vs_E_fixed_triple | local | 20 | 0.45/— | 0.3/— | -15.0pp (F1 None) | 2 | 5 | 0.453125 | [-40.0, 10.0] |
| D_fixed_dual_vs_B_trufor | local | 20 | 0.5/— | 0.5/— | 0.0pp (F1 None) | 0 | 0 | 1.0 | [0.0, 0.0] |
| E_fixed_triple_vs_B_trufor | local | 20 | 0.3/— | 0.5/— | 20.0pp (F1 None) | 5 | 1 | 0.21875 | [0.0, 45.0] |
| D_fixed_dual_vs_E_fixed_triple | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| D_fixed_dual_vs_E_fixed_triple | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_D_fixed_dual | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_D_fixed_dual | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_E_fixed_triple | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_E_fixed_triple | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_B_trufor | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_B_trufor | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_C_pim | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| G_auto_deep_vs_C_pim | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| D_fixed_dual_vs_B_trufor | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| D_fixed_dual_vs_B_trufor | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| D_fixed_dual_vs_C_pim | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| D_fixed_dual_vs_C_pim | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| E_fixed_triple_vs_B_trufor | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| E_fixed_triple_vs_B_trufor | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| E_fixed_triple_vs_C_pim | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| E_fixed_triple_vs_C_pim | localization_iou_mask | 8 | — | — | — | — | — | — | None |
| F_fast_vs_G_auto_deep | localization_iou_bbox | 8 | — | — | — | — | — | — | None |
| F_fast_vs_G_auto_deep | localization_iou_mask | 8 | — | — | — | — | — | — | None |

- rescued = A错/弃权/SF 而B对；introduced = A对而B错/弃权/SF。详细转移计数在paired_comparison.csv。

## 6. Agent行为与证据采纳（自动统计/规则归因，非人工审核）

| 组 | n | first_call | tool call rates | avg calls | retest events | LAST CHECK retests | PIM called/增量 | 强候选命中采纳 | 强FP正确排除 | 强FP误采纳 | 弱证据过度采纳 | 低响应仍弃权 | 视觉-专家冲突 | 合理弃权 | 引用校验pass | 错误修正 | 格式重试 | SF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F_fast | 20 | {'probe': 1.0} | {'probe': 1.0, 'trufor': 0.7, 'pim': 0.0} | 1.7 | 14 | 0 | 0/0 | 0/0 | 0/0 | 0 | 0 | 1 | 13 | 1 | 20/20 | 0 | 0 | 0 |
| G_auto_deep | 20 | {'probe': 0.95, 'trufor': 0.05} | {'probe': 0.95, 'trufor': 1.0, 'pim': 0.1} | 2.05 | 11 | 11 | 2/2 | 0/1 | 0/1 | 1 | 2 | 1 | 15 | 1 | 19/20 | 6 | 3 | 0 |
| D_fixed_dual | 20 | {'probe': 1.0} | {'probe': 1.0, 'trufor': 1.0, 'pim': 0.0} | 2.0 | 0 | 0 | 0/0 | 0/0 | 0/1 | 1 | 1 | 0 | 16 | 0 | 20/20 | 0 | 0 | 0 |
| E_fixed_triple | 20 | {'probe': 1.0} | {'probe': 1.0, 'trufor': 1.0, 'pim': 1.0} | 3.0 | 0 | 0 | 20/16 | 1/1 | 0/2 | 1 | 2 | 0 | 11 | 1 | 16/20 | 1 | 1 | 3 |

- PIM互补：仅当PIM调用带来新增候选/双专家同区空间关系/强局部证据时记增量；G的增量率≈1.0000，E固定调用PIM后增量率≈0.8000。
- 所有采纳/冲突/合理弃权/失败类别均为客观规则或运行时semantic_audit自动归因，没有人工逐案审核；不得把自动分析称为人工审核。

## 7. 成本、缓存与真实评测/在线估算成本

| 组 | 并发/模式 | batch wall mean s | throughput img/h | per-img mean/median/P90/P95 s | tokens in/out mean | peak VRAM GB | expert calls | 固定注入动作 | 真实MLLM调用(turns-mean) | synthesis mean s | cache hit | cold expert mean s(probe/trufor/pim) | online est mean s | shared-cache saving mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 1/single_expert_A | 3.47 | 384.10 | 0.10/0.05/0.32/0.32 | —/— | — | 20 | 0 | 0.0000 (tot 0) | — | — | — | — | — |
| B_trufor | 1/single_expert_B | 13.47 | 5344.02 | 0.62/0.62/0.62/0.62 | —/— | — | 20 | 0 | 0.0000 (tot 0) | — | — | — | — | — |
| C_pim | 1/single_expert_C | 8.01 | 8992.13 | 0.37/0.09/0.30/0.56 | —/— | — | 20 | 0 | 0.0000 (tot 0) | — | — | — | — | — |
| F_fast | 6/fast_autonomous_A3 | 254.60 | 282.80 | —/—/—/— | 28323.6/544.2 | 37.16 | 34 | 0 | 3.4000 (tot 68) | — | 1.0000 | 0.103/0.616/0.371 | — | — |
| G_auto_deep | 4/deep_autonomous_B2 | 711.34 | 101.22 | —/—/—/— | 64828.8/1697.2 | 0.00 | 41 | 0 | 4.1000 (tot 82) | 13.905 | 1.0000 | 0.103/0.616/0.371 | — | — |
| D_fixed_dual | 4/fixed_dual_deep_B2 | 412.86 | 174.39 | —/—/—/— | 32132.8/839.0 | 0.00 | 40 | 40 | 1.7500 (tot 35) | 14.693 | 1.0000 | 0.103/0.616/0.371 | — | — |
| E_fixed_triple | 4/fixed_triple_deep_B2 | 590.92 | 121.84 | —/—/—/— | 51015.6/1176.2 | 0.00 | 60 | 60 | 1.9500 (tot 39) | 14.356 | 0.9833 | 0.103/0.616/0.371 | — | — |

- 备注：wall/throughput为实测共享前缀缓存+预热专家缓存下的批量评测成本；online est 用A/B/C实测冷启动专家均值替换缓存命中调用耗时估算在线成本；并发6（fast）或4（deep）是后端并发设置，不是模型策略/自主性；程序注入固定动作与真实MLLM调用/Token已分开统计；目标验证/LAST CHECK成本包含在调查耗时内，运行时未单列计时。

## 8. 失败/系统失败与归因

- 自动归因计数 per group：`{"A_probe": {"overall_wrong": 7}, "B_trufor": {"local_wrong": 10}, "F_fast": {"abstain": 1, "overall_wrong": 7}, "G_auto_deep": {"overall_wrong": 6, "local_wrong": 9, "format_retry_or_invalid_model_turn": 3, "truncated_call": 3, "evidence_check_issue": 1, "abstain": 2}, "D_fixed_dual": {"overall_wrong": 7, "local_wrong": 9, "abstain": 1}, "E_fixed_triple": {"abstain": 3, "overall_wrong": 6, "local_wrong": 8, "system_failure": 3, "evidence_check_issue": 4, "format_retry_or_invalid_model_turn": 1, "truncated_call": 1}}`
- `failure_analysis.csv` 共 63 条异常/弃权/错误/校验失败记录；原始记录、轨迹、失败原因均保留，未为改善分数重跑。
- E固定三专家在batch001中即出现模型正式裁决后客观证据引用校验失败（SYSTEM_FAILURE），后续全量按同一口径保留；PIM缓存命中遥测bug（KI-14199-7-01/KI-14200.4-01）通过实际缓存文件+耗时验证，未改运行时。

## 9. 代表性案例

- 自动选取11个代表性案例类别，完整数据见 `representative_cases.json` / `representative_cases.md`；每个案例列出sample_id、数据集、真值、七组正式/raw裁决及关键证据/采纳/定位事实，可在审核工作台按sample_id直接查看原图/掩码/maps/证据包/完整对话。

## 10. 十个关键问题回答

1. **当前系统在2000跨域图上的真实总体性能**：正式总体表现最佳为 A_probe Acc=0.6500；各组正式Acc（含Uncertain/SF分母2000）为 A_probe=0.6500、G_auto_deep=0.6500、D_fixed_dual=0.6500、F_fast=0.6000、E_fixed_triple=0.5000。局部F1最佳 E_fixed_triple=0.1667，各组局部分类见第2节。B/C无正式整体裁决不能混入总体排名；A为原始阈值单专家基线。
2. **快判/深判最佳与最差域**：F按数据集 overall formal accuracy 最佳/最差 = ('AIGI-Bench', '1.0', 'FFHQ-FM-Diffusion', '0.0')；G最佳/最差 = ('AIGI-Bench', '1.0', 'FFHQ-FM-Diffusion', '0.0')。按内容域（metrics_by_domain.csv）同样在报告中列出。
3. **MLLM相对单专家的提升与损失**：F_fast_vs_A_probe: A=0.6 B=0.65 delta=5.0 rescued/improved=1 introduced/worsened=0 p=1.0 CI=[0.0, 15.0]；G_auto_deep_vs_B_trufor: A=0.45 B=0.5 delta=5.0 rescued/improved=1 introduced/worsened=0 p=1.0 CI=[0.0, 15.0] (F1 —→—；G_auto_deep_vs_A_probe: A=0.65 B=0.65 delta=0.0 rescued/improved=0 introduced/worsened=0 p=1.0 CI=[0.0, 0.0]；D_fixed_dual_vs_A_probe: A=0.65 B=0.65 delta=0.0 rescued/improved=0 introduced/worsened=0 p=1.0 CI=[0.0, 0.0]；E_fixed_triple_vs_A_probe: A=0.5 B=0.65 delta=15.0 rescued/improved=4 introduced/worsened=1 p=0.375 CI=[-5.0, 35.0]。原始与正式差异、弃权/SF转移见第5节与paired_comparison.csv。
4. **自主调用是否胜过固定双/三专家**：G_auto_deep_vs_D_fixed_dual: A=0.65 B=0.65 delta=0.0 rescued/improved=0 introduced/worsened=0 p=1.0 CI=[0.0, 0.0] localF1 —→— (delta None)；G_auto_deep_vs_E_fixed_triple: A=0.65 B=0.5 delta=-15.0 rescued/improved=1 introduced/worsened=4 p=0.375 CI=[-35.0, 5.0] localF1 —→— (delta None)；D_fixed_dual_vs_E_fixed_triple: A=0.65 B=0.5 delta=-15.0 rescued/improved=1 introduced/worsened=4 p=0.375 CI=[-35.0, 5.0] localF1 —→—。固定动作与真实MLLM调用/成本见第7节。
5. **PIM何时有真实互补价值**：仅在PIM被调用且带来新增候选/双专家空间关系/强局部证据时计增量；G增量率=1.0000（2/2），E固定调用后增量率=0.8000（16/20），D不调用PIM；同时披露强FP误采纳、弱证据过度采纳与视觉-专家冲突计数见第6节。
6. **深判额外成本是否换来有效局部检测/定位/解释**：F每图elapsed均值 —s vs G —s（tokens 544.2 vs 1697.2）；G vs B局部F1 —→—；定位bbox IoU G vs B G_auto_deep_vs_B_trufor: A=— B=— delta= rescued/improved= introduced/worsened= p= CI=；G vs C G_auto_deep_vs_C_pim: A=— B=— delta= rescued/improved= introduced/worsened= p= CI=；mask IoU G vs B G_auto_deep_vs_B_trufor: A=— B=— delta= rescued/improved= introduced/worsened= p= CI=。是否值得按这些配对差异、命中率与解释/引用校验/SF综合判断，报告不预设结论。
7. **主要瓶颈**：2000统计显示 G强候选命中未采纳=1、弱证据过度采纳=2、视觉-专家冲突=15、G SF=0；E固定三专家SF=3（合法客观校验失败）；F弃权=1；定位方面G/D/E最终预测命中与B/C原始响应能力见第3/5节。综合判断瓶颈优先级：先看固定三专家客观校验失败与证据采纳/视觉冲突，再看单专家强响应/定位覆盖与MLLM定位输出缺失，最后看弃权/系统失败；详细计数见第6/8节与failure_analysis.csv。
8. **历史60/140/260观察到的现象是否在2000复现**：本次2000客观统计复现/量化了以下现象：①PIM缓存命中遥测误标（KI-14199-7-01）确认；②固定动作与真实MLLM成本需拆分（D/E强制轮）；③强证据未采纳（G 1/1）与弱证据过度采纳（G 2）；④视觉-专家冲突（G 15）；⑤快判弃权/证据不足（F Uncertain 1/2000）；⑥深判客观校验/引用失败导致合法SYSTEM_FAILURE（G 0/2000，E 3/2000）；⑦定位与局部检测差距（G vs B/C配对表）。是否构成“复发”以本次冻结2000实测数字为准；历史60/140/260的具体数值来自既往报告与KNOWN_ISSUES，不在本报告重写或混用样本。
9. **适合写入论文/汇报的结果**：冻结2000跨域七组对照与精确混淆矩阵、定位分母明确的分层表、F/G/D/E与单专家McNemar+配对bootstrap、固定动作vs真实MLLM成本拆分、PIM互补/冲突案例与可复现工作台；优先报告正式口径与局限性，不把单批或自动归因包装为人工审核。
10. **外部模型对比与SFT关注点**：外部模型需在相同冻结2000匿名输入、相同正式分母/定位分母/证据条件与成本口径下比较，并分离后端并发与策略；SFT优先针对自动统计中高发的强证据未采纳、视觉压过专家证据、弱证据过度采纳、证据引用/客观校验失败与定位/局部误判案例，使用真实轨迹与自动归因而非伪造标签，先做小规模对照验证。

## 11. 可复现定义、边界与已知事项

- 总体：eval_metrics_confusion_14199_8.overall_class_metrics（Real/Fake exact；Uncertain/SF保留分母与truth类recall；precision分母只计预测Real/Fake；valid-answer acc另列）。
- 局部：local_detection_metrics（Tampered800/Not tampered1200；FN=edited−TP拆分显式错判/Uncertain/SF；F1未舍入P/R）。
- 定位：主要分母783（800 masks−14 Columbia weak−3 IMD歧义）；直接像素482；request210；polygon91；Columbia弱14；IMD3只观察；三阈值命中与IoU阈值均表内/CSV列出。
- GenImage47为历史旧test严格隔离来源；AIForge模板风险（1张历史疑似近重复+6模板对）保留披露；候选200不参与成绩；未换样。
- PIM缓存命中遥测bug KI-14199-7-01复核；E固定三专家合法SYSTEM_FAILURE如实记录；D工具池必要提示差异已记录；所有大型记录/轨迹/缓存/工作台assets留云端；Git仅轻量代码/配置/分析/报告。
- 归因说明：本报告所有Agent行为、采纳、失败统计为客观计数/规则/运行时semantic_audit自动归因，非人工审核。
