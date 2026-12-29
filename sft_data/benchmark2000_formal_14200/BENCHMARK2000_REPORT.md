# benchmark2000（冻结2000图）七组正式横向评测报告

- 生成时间：2026-12-29T15:55:31+08:00
- 数据：`dataset/benchmark2000_v1/` 冻结正式2000（100批×20，R800/G400/T650/E150；M1 400/M2 600/M3 1000；候补200排除）；真值离线按sample_id关联；未按模型结果换样。
- 冻结哈希：inputs `99a5afcb32a52d4e3dd908217e57e18a5302a6c8488390a8e4ca6be8d291851a`；truth `d6dc25241065b216dc1978dd00e78bcb69f9faa812a5d06d4ab5a76f4ec5d770`；candidate_manifest `f87616e86fc4f7cde6fed3a29cd0d2743d464feab1e69eee95a40b8a77b14132`
- Base运行时 `ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e`（main `a6138164`），模型 Qwen3-VL-8B-Instruct `0c351dd0` BF16 greedy 非Thinking；A3 fast系统提示 `de043e128315ba4f`，B2 deep `21814714f746a70f`，synthesis `aad42ae1eeb5f3dd`，D工具子集提示 `d27816b5b249486c`；PROBE/TruFor/PIM权重与阈值未改。
- 七组：A PROBE单专家；B TruFor单专家；C PIM单专家；F 自主快判A3 `fast_batch_c6`；G 自主深判B2 vLLM0.35 c4+Prefix Cache+batch-invariant；D 固定双专家 PROBE→TruFor + B2深判；E 固定三专家 PROBE→TruFor→PIM + B2深判。
- ⚠ 定义：B/C无正式整体Real/Fake裁决（B为局部分数阈值；C仅响应图，不转换峰值）；F无正式局部裁决；A无局部裁决/弃权；D/E固定动作由FixedDualMLLM程序注入，和真实MLLM生成调用分开统计。

## 1. 真实总体性能（2000图跨域）

| 组 | n | 正式Acc | Raw Acc | 正式Macro-F1 | 正式BalancedAcc | Real P/R/F1 | Fake P/R/F1 | Uncertain | SYSTEM_FAILURE | coverage | valid-answer Acc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 2000 | 0.6620 | 0.6620 | 0.6573 | 0.7140 | 0.5432/0.9738/0.6974 | 0.9629/0.4542/0.6172 | 0 | 0 | 1.0000 | 0.6620 |
| B_trufor | 2000 | 不适用 | 不适用 | — | — | — | — | — | — | — | — |
| C_pim | 2000 | 不适用 | 不适用 | — | — | — | — | — | — | — | — |
| F_fast | 2000 | 0.7110 | 0.7115 | 0.7244 | 0.7459 | 0.6144/0.9200/0.7367 | 0.9436/0.5717/0.7120 | 73 | 2 | 0.9625 | 0.7387 |
| G_auto_deep | 2000 | 0.6980 | 0.7090 | 0.7185 | 0.7260 | 0.6176/0.8662/0.7211 | 0.9202/0.5858/0.7159 | 77 | 37 | 0.9430 | 0.7402 |
| D_fixed_dual | 2000 | 0.7090 | 0.7295 | 0.7289 | 0.7341 | 0.6335/0.8600/0.7296 | 0.9068/0.6083/0.7282 | 64 | 45 | 0.9455 | 0.7499 |
| E_fixed_triple | 2000 | 0.6750 | 0.7140 | 0.7011 | 0.6727 | 0.6571/0.6613/0.6592 | 0.8129/0.6842/0.7430 | 57 | 128 | 0.9075 | 0.7438 |

- 正式分母为全部2000（Uncertain与SYSTEM_FAILURE保留在分母与truth类召回中，不计入predicted Real/Fake的precision）；valid-answer accuracy单独列出，不与正式准确率混用。
- 原始判定（raw）与正式判定并排；对A/B单专家阈值判定raw=formal；对F/G/D/E为模型原始提交vs通过客观校验后的有效裁决。

**A_probe formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 779/21/0/0；truth Fake → Real/Fake/Uncertain/SF = 655/545/0/0。 raw confusion: Real→{'pred_real': 779, 'pred_fake': 21, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 800} ; Fake→{'pred_real': 655, 'pred_fake': 545, 'pred_uncertain': 0, 'pred_system_failure': 0, 'total': 1200}。

**F_fast formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 736/41/22/1；truth Fake → Real/Fake/Uncertain/SF = 462/686/51/1。 raw confusion: Real→{'pred_real': 737, 'pred_fake': 41, 'pred_uncertain': 22, 'pred_system_failure': 0, 'total': 800} ; Fake→{'pred_real': 463, 'pred_fake': 686, 'pred_uncertain': 51, 'pred_system_failure': 0, 'total': 1200}。

**G_auto_deep formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 693/61/37/9；truth Fake → Real/Fake/Uncertain/SF = 429/703/40/28。 raw confusion: Real→{'pred_real': 697, 'pred_fake': 64, 'pred_uncertain': 39, 'pred_system_failure': 0, 'total': 800} ; Fake→{'pred_real': 435, 'pred_fake': 721, 'pred_uncertain': 43, 'pred_system_failure': 1, 'total': 1200}。

**D_fixed_dual formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 688/75/31/6；truth Fake → Real/Fake/Uncertain/SF = 398/730/33/39。 raw confusion: Real→{'pred_real': 694, 'pred_fake': 75, 'pred_uncertain': 31, 'pred_system_failure': 0, 'total': 800} ; Fake→{'pred_real': 402, 'pred_fake': 765, 'pred_uncertain': 33, 'pred_system_failure': 0, 'total': 1200}。

**E_fixed_triple formal confusion**：truth Real → pred Real/Fake/Uncertain/SF = 529/189/29/53；truth Fake → Real/Fake/Uncertain/SF = 276/821/28/75。 raw confusion: Real→{'pred_real': 552, 'pred_fake': 208, 'pred_uncertain': 40, 'pred_system_failure': 0, 'total': 800} ; Fake→{'pred_real': 289, 'pred_fake': 876, 'pred_uncertain': 34, 'pred_system_failure': 1, 'total': 1200}。

## 2. 局部分类性能（Tampered800 / Not tampered1200）

| 组 | n | TP/FP/FN/TN | 正式P/R/F1 | Raw P/R/F1 | 局部弃权 | 局部SF | FN(显式/弃权/SF) | 两者全对率 | 总体对局部错 | 总体错局部对 |
|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 2000 | 不适用（无正式局部裁决） | — | — | — | — | — | — | — | — |
| B_trufor | 2000 | 286/124/514/1076 | 0.6976/0.3575/0.4727 | 0.6976/0.3575/0.4727 | 0 | 0 | 514/0/0 | 0.0000 | 0 | 0 |
| C_pim | 2000 | 不适用（无正式局部裁决） | — | — | — | — | — | — | — | — |
| F_fast | 2000 | 不适用（无正式局部裁决） | — | — | — | — | — | — | — | — |
| G_auto_deep | 2000 | 235/117/565/768 | 0.6676/0.2938/0.4080 | 0.6593/0.3000/0.4124 | 479 | 37 | 364/185/16 | 0.4810 | 122 | 36 |
| D_fixed_dual | 2000 | 259/105/541/976 | 0.7115/0.3237/0.4450 | 0.7139/0.3275/0.4490 | 146 | 45 | 469/53/19 | 0.5855 | 172 | 56 |
| E_fixed_triple | 2000 | 399/351/401/565 | 0.5320/0.4988/0.5148 | 0.5257/0.5500/0.5376 | 308 | 128 | 249/94/58 | 0.4690 | 213 | 25 |

- 局部分类分母固定：Tampered800 / Not tampered1200；FN=edited−TP，并拆分显式Not tampered、Uncertain、SYSTEM_FAILURE。B仅局部分数阈值；C无正式局部分类，定位图诊断单列。

## 3. 定位能力（主分母783；直接像素482；request210；face polygon91；Columbia弱边界14；IMD歧义3观察）

定位分为：原始专家响应 map（map>=0.5像素mask/高响应bbox）、候选区域（top1/any）、模型最终预测（D/E/G final suspicious_regions；F fast仅无正式局部裁决下的参考输出）。mask IoU对原始map用阈值像素mask，对候选/最终区域用区域矩形mask；bbox IoU使用归一化0..1000区域转像素后IoU；命中主阈值 bbox IoU>=0.1（同时报告多阈值及mask IoU>=0.1）。

| 组 | 来源 | 子集 | n | bbox IoU | mask IoU | hit bbox>=0.1 | hit mask>=0.1 | bbox>=0.25 | bbox>=0.5 | mask>=0.25 | predicted_any |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B_trufor | raw_expert_map | primary_783 | 783 | 0.3587 | 0.3192 | 0.6871 | 0.5504 | 0.5134 | 0.3282 | 0.4432 | 0.9617 |
| B_trufor | raw_expert_map | direct_pixel_482 | 485 | 0.2967 | 0.3033 | 0.5814 | 0.5216 | 0.4082 | 0.2557 | 0.4309 | 0.9381 |
| B_trufor | raw_expert_map | request_edit_region_210 | 210 | 0.3831 | 0.1664 | 0.8333 | 0.4381 | 0.6429 | 0.3429 | 0.2524 | 1.0 |
| B_trufor | raw_expert_map | face_polygon_region_91 | 91 | 0.6275 | 0.7495 | 0.9011 | 0.967 | 0.7692 | 0.6703 | 0.9341 | 1.0 |
| B_trufor | raw_expert_map | columbia_weak_boundary_14 | 14 | 0.6698 | 0.3801 | 1.0 | 1.0 | 1.0 | 0.6429 | 0.7143 | 1.0 |
| B_trufor | raw_expert_map | imd2020_ambiguity_3 | 3 | 0.1995 | 0.0999 | 0.3333 | 0.6667 | 0.3333 | 0.0 | 0.0 | 1.0 |
| B_trufor | candidate_top1 | primary_783 | 783 | 0.303 | 0.276 | 0.5045 | 0.5275 | 0.4112 | 0.295 | 0.4444 | 0.9617 |
| B_trufor | candidate_top1 | direct_pixel_482 | 485 | 0.285 | 0.2495 | 0.4557 | 0.4845 | 0.3835 | 0.2887 | 0.4186 | 0.9381 |
| B_trufor | candidate_top1 | request_edit_region_210 | 210 | 0.2194 | 0.2105 | 0.4238 | 0.4381 | 0.281 | 0.1905 | 0.2952 | 1.0 |
| B_trufor | candidate_top1 | face_polygon_region_91 | 91 | 0.5882 | 0.5644 | 0.9451 | 0.956 | 0.8571 | 0.5604 | 0.9231 | 1.0 |
| B_trufor | candidate_top1 | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| B_trufor | candidate_top1 | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| B_trufor | candidate_any | primary_783 | 783 | 0.3212 | 0.2972 | 0.5453 | 0.5811 | 0.4419 | 0.3091 | 0.4815 | 0.9617 |
| B_trufor | candidate_any | direct_pixel_482 | 485 | 0.3085 | 0.2751 | 0.5031 | 0.5402 | 0.4227 | 0.3113 | 0.4639 | 0.9381 |
| B_trufor | candidate_any | request_edit_region_210 | 210 | 0.2331 | 0.2301 | 0.4667 | 0.5095 | 0.3048 | 0.1905 | 0.3286 | 1.0 |
| B_trufor | candidate_any | face_polygon_region_91 | 91 | 0.5883 | 0.5657 | 0.9451 | 0.956 | 0.8571 | 0.5604 | 0.9231 | 1.0 |
| B_trufor | candidate_any | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| B_trufor | candidate_any | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| C_pim | raw_expert_map | primary_783 | 783 | 0.2724 | 0.2174 | 0.5722 | 0.4496 | 0.4189 | 0.2414 | 0.3295 | 0.9579 |
| C_pim | raw_expert_map | direct_pixel_482 | 485 | 0.2802 | 0.25 | 0.5443 | 0.4639 | 0.4144 | 0.2577 | 0.3608 | 0.9505 |
| C_pim | raw_expert_map | request_edit_region_210 | 210 | 0.2749 | 0.1265 | 0.6286 | 0.3476 | 0.4619 | 0.2286 | 0.2 | 0.9762 |
| C_pim | raw_expert_map | face_polygon_region_91 | 91 | 0.229 | 0.2502 | 0.5934 | 0.6154 | 0.3407 | 0.1868 | 0.4505 | 0.956 |
| C_pim | raw_expert_map | columbia_weak_boundary_14 | 14 | 0.4225 | 0.2409 | 1.0 | 0.9286 | 0.9286 | 0.2143 | 0.5 | 1.0 |
| C_pim | raw_expert_map | imd2020_ambiguity_3 | 3 | 0.3915 | 0.1185 | 0.6667 | 0.6667 | 0.3333 | 0.3333 | 0.0 | 1.0 |
| C_pim | candidate_top1 | primary_783 | 783 | 0.2341 | 0.2031 | 0.4483 | 0.4406 | 0.3448 | 0.2171 | 0.3269 | 0.9579 |
| C_pim | candidate_top1 | direct_pixel_482 | 485 | 0.2617 | 0.2194 | 0.4598 | 0.4371 | 0.3753 | 0.2619 | 0.3588 | 0.9505 |
| C_pim | candidate_top1 | request_edit_region_210 | 210 | 0.1707 | 0.1676 | 0.3905 | 0.4095 | 0.2571 | 0.1333 | 0.2429 | 0.9762 |
| C_pim | candidate_top1 | face_polygon_region_91 | 91 | 0.2319 | 0.1959 | 0.5275 | 0.5385 | 0.3846 | 0.1648 | 0.3516 | 0.956 |
| C_pim | candidate_top1 | columbia_weak_boundary_14 | 14 | 0.3029 | 0.3029 | 0.9286 | 0.9286 | 0.7857 | 0.0714 | 0.7857 | 1.0 |
| C_pim | candidate_top1 | imd2020_ambiguity_3 | 3 | 0.1923 | 0.1492 | 0.6667 | 0.6667 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| C_pim | candidate_any | primary_783 | 783 | 0.2494 | 0.2221 | 0.4879 | 0.4917 | 0.3691 | 0.2261 | 0.364 | 0.9579 |
| C_pim | candidate_any | direct_pixel_482 | 485 | 0.2774 | 0.2394 | 0.499 | 0.4907 | 0.4 | 0.2722 | 0.3959 | 0.9505 |
| C_pim | candidate_any | request_edit_region_210 | 210 | 0.1784 | 0.1789 | 0.4095 | 0.4381 | 0.2667 | 0.1333 | 0.2571 | 0.9762 |
| C_pim | candidate_any | face_polygon_region_91 | 91 | 0.2623 | 0.2275 | 0.6154 | 0.6264 | 0.4396 | 0.1868 | 0.4396 | 0.956 |
| C_pim | candidate_any | columbia_weak_boundary_14 | 14 | 0.3029 | 0.3029 | 0.9286 | 0.9286 | 0.7857 | 0.0714 | 0.7857 | 1.0 |
| C_pim | candidate_any | imd2020_ambiguity_3 | 3 | 0.1923 | 0.1492 | 0.6667 | 0.6667 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| F_fast | final_prediction | primary_783 | 783 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | direct_pixel_482 | 485 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | request_edit_region_210 | 210 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | face_polygon_region_91 | 91 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | columbia_weak_boundary_14 | 14 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | final_prediction | imd2020_ambiguity_3 | 3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | candidate_top1 | primary_783 | 783 | 0.2137 | 0.198 | 0.3499 | 0.3678 | 0.2937 | 0.212 | 0.3218 | 0.6564 |
| F_fast | candidate_top1 | direct_pixel_482 | 485 | 0.208 | 0.1896 | 0.3423 | 0.3649 | 0.2825 | 0.2124 | 0.3155 | 0.7608 |
| F_fast | candidate_top1 | request_edit_region_210 | 210 | 0.0678 | 0.0621 | 0.119 | 0.1286 | 0.081 | 0.0619 | 0.081 | 0.2714 |
| F_fast | candidate_top1 | face_polygon_region_91 | 91 | 0.5736 | 0.5497 | 0.9121 | 0.9231 | 0.8352 | 0.5495 | 0.9011 | 0.967 |
| F_fast | candidate_top1 | columbia_weak_boundary_14 | 14 | 0.2455 | 0.2455 | 0.5714 | 0.5714 | 0.5 | 0.1429 | 0.5 | 0.5714 |
| F_fast | candidate_top1 | imd2020_ambiguity_3 | 3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| F_fast | candidate_any | primary_783 | 783 | 0.2252 | 0.2113 | 0.3793 | 0.3997 | 0.3142 | 0.2197 | 0.3461 | 0.6564 |
| F_fast | candidate_any | direct_pixel_482 | 485 | 0.2244 | 0.2076 | 0.3794 | 0.4062 | 0.3113 | 0.2247 | 0.3485 | 0.7608 |
| F_fast | candidate_any | request_edit_region_210 | 210 | 0.0726 | 0.0696 | 0.1429 | 0.1524 | 0.0905 | 0.0619 | 0.0952 | 0.2714 |
| F_fast | candidate_any | face_polygon_region_91 | 91 | 0.5738 | 0.5511 | 0.9121 | 0.9231 | 0.8352 | 0.5495 | 0.9011 | 0.967 |
| F_fast | candidate_any | columbia_weak_boundary_14 | 14 | 0.2455 | 0.2455 | 0.5714 | 0.5714 | 0.5 | 0.1429 | 0.5 | 0.5714 |
| F_fast | candidate_any | imd2020_ambiguity_3 | 3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| G_auto_deep | final_prediction | primary_783 | 783 | 0.1642 | 0.1395 | 0.2388 | 0.2465 | 0.2133 | 0.1686 | 0.2324 | 0.2874 |
| G_auto_deep | final_prediction | direct_pixel_482 | 485 | 0.1646 | 0.1283 | 0.2289 | 0.2392 | 0.2082 | 0.1732 | 0.2247 | 0.2825 |
| G_auto_deep | final_prediction | request_edit_region_210 | 210 | 0.0714 | 0.07 | 0.119 | 0.119 | 0.0857 | 0.0762 | 0.1 | 0.181 |
| G_auto_deep | final_prediction | face_polygon_region_91 | 91 | 0.3779 | 0.3612 | 0.5714 | 0.5824 | 0.5385 | 0.3516 | 0.5824 | 0.5824 |
| G_auto_deep | final_prediction | columbia_weak_boundary_14 | 14 | 0.4093 | 0.4093 | 0.8571 | 0.8571 | 0.7857 | 0.2857 | 0.7857 | 0.8571 |
| G_auto_deep | final_prediction | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| G_auto_deep | final_prediction_raw | primary_783 | 783 | 0.1666 | 0.1423 | 0.2414 | 0.2503 | 0.2158 | 0.1711 | 0.2363 | 0.2912 |
| G_auto_deep | final_prediction_raw | direct_pixel_482 | 485 | 0.1663 | 0.1309 | 0.2309 | 0.2433 | 0.2103 | 0.1753 | 0.2289 | 0.2866 |
| G_auto_deep | final_prediction_raw | request_edit_region_210 | 210 | 0.0761 | 0.0743 | 0.1238 | 0.1238 | 0.0905 | 0.081 | 0.1048 | 0.1857 |
| G_auto_deep | final_prediction_raw | face_polygon_region_91 | 91 | 0.3779 | 0.3612 | 0.5714 | 0.5824 | 0.5385 | 0.3516 | 0.5824 | 0.5824 |
| G_auto_deep | final_prediction_raw | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| G_auto_deep | final_prediction_raw | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| G_auto_deep | candidate_top1 | primary_783 | 783 | 0.3036 | 0.2766 | 0.5057 | 0.5287 | 0.4125 | 0.295 | 0.4457 | 0.9642 |
| G_auto_deep | candidate_top1 | direct_pixel_482 | 485 | 0.286 | 0.2505 | 0.4577 | 0.4866 | 0.3856 | 0.2887 | 0.4206 | 0.9423 |
| G_auto_deep | candidate_top1 | request_edit_region_210 | 210 | 0.2194 | 0.2105 | 0.4238 | 0.4381 | 0.281 | 0.1905 | 0.2952 | 1.0 |
| G_auto_deep | candidate_top1 | face_polygon_region_91 | 91 | 0.5882 | 0.5644 | 0.9451 | 0.956 | 0.8571 | 0.5604 | 0.9231 | 1.0 |
| G_auto_deep | candidate_top1 | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| G_auto_deep | candidate_top1 | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| G_auto_deep | candidate_any | primary_783 | 783 | 0.3386 | 0.3108 | 0.5747 | 0.6143 | 0.4662 | 0.3282 | 0.5019 | 0.9642 |
| G_auto_deep | candidate_any | direct_pixel_482 | 485 | 0.325 | 0.287 | 0.5278 | 0.567 | 0.4454 | 0.3299 | 0.4866 | 0.9423 |
| G_auto_deep | candidate_any | request_edit_region_210 | 210 | 0.2587 | 0.2527 | 0.5143 | 0.5667 | 0.3429 | 0.219 | 0.3524 | 1.0 |
| G_auto_deep | candidate_any | face_polygon_region_91 | 91 | 0.5909 | 0.5673 | 0.956 | 0.967 | 0.8571 | 0.5604 | 0.9231 | 1.0 |
| G_auto_deep | candidate_any | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| G_auto_deep | candidate_any | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| D_fixed_dual | final_prediction | primary_783 | 783 | 0.1865 | 0.1605 | 0.2708 | 0.2784 | 0.2452 | 0.1941 | 0.2618 | 0.3116 |
| D_fixed_dual | final_prediction | direct_pixel_482 | 485 | 0.1784 | 0.1424 | 0.2515 | 0.2598 | 0.2268 | 0.1918 | 0.2412 | 0.3093 |
| D_fixed_dual | final_prediction | request_edit_region_210 | 210 | 0.0703 | 0.0671 | 0.1 | 0.1048 | 0.0905 | 0.081 | 0.0905 | 0.1238 |
| D_fixed_dual | final_prediction | face_polygon_region_91 | 91 | 0.4936 | 0.4685 | 0.7582 | 0.7692 | 0.6923 | 0.4615 | 0.7582 | 0.7692 |
| D_fixed_dual | final_prediction | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| D_fixed_dual | final_prediction | imd2020_ambiguity_3 | 3 | 0.0426 | 0.0288 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.6667 |
| D_fixed_dual | final_prediction_raw | primary_783 | 783 | 0.1881 | 0.1621 | 0.2746 | 0.2822 | 0.2478 | 0.1954 | 0.2644 | 0.3155 |
| D_fixed_dual | final_prediction_raw | direct_pixel_482 | 485 | 0.1802 | 0.1445 | 0.2557 | 0.2639 | 0.2289 | 0.1938 | 0.2454 | 0.3134 |
| D_fixed_dual | final_prediction_raw | request_edit_region_210 | 210 | 0.0718 | 0.068 | 0.1048 | 0.1095 | 0.0952 | 0.081 | 0.0905 | 0.1286 |
| D_fixed_dual | final_prediction_raw | face_polygon_region_91 | 91 | 0.4936 | 0.4685 | 0.7582 | 0.7692 | 0.6923 | 0.4615 | 0.7582 | 0.7692 |
| D_fixed_dual | final_prediction_raw | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| D_fixed_dual | final_prediction_raw | imd2020_ambiguity_3 | 3 | 0.0426 | 0.0288 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.6667 |
| D_fixed_dual | candidate_top1 | primary_783 | 783 | 0.303 | 0.276 | 0.5045 | 0.5275 | 0.4112 | 0.295 | 0.4444 | 0.9617 |
| D_fixed_dual | candidate_top1 | direct_pixel_482 | 485 | 0.285 | 0.2495 | 0.4557 | 0.4845 | 0.3835 | 0.2887 | 0.4186 | 0.9381 |
| D_fixed_dual | candidate_top1 | request_edit_region_210 | 210 | 0.2194 | 0.2105 | 0.4238 | 0.4381 | 0.281 | 0.1905 | 0.2952 | 1.0 |
| D_fixed_dual | candidate_top1 | face_polygon_region_91 | 91 | 0.5882 | 0.5644 | 0.9451 | 0.956 | 0.8571 | 0.5604 | 0.9231 | 1.0 |
| D_fixed_dual | candidate_top1 | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| D_fixed_dual | candidate_top1 | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| D_fixed_dual | candidate_any | primary_783 | 783 | 0.3178 | 0.2936 | 0.539 | 0.5734 | 0.4355 | 0.3052 | 0.4751 | 0.9617 |
| D_fixed_dual | candidate_any | direct_pixel_482 | 485 | 0.3039 | 0.2704 | 0.4948 | 0.532 | 0.4144 | 0.3052 | 0.4557 | 0.9381 |
| D_fixed_dual | candidate_any | request_edit_region_210 | 210 | 0.2311 | 0.2273 | 0.4619 | 0.5 | 0.3 | 0.1905 | 0.3238 | 1.0 |
| D_fixed_dual | candidate_any | face_polygon_region_91 | 91 | 0.5883 | 0.5657 | 0.9451 | 0.956 | 0.8571 | 0.5604 | 0.9231 | 1.0 |
| D_fixed_dual | candidate_any | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| D_fixed_dual | candidate_any | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| E_fixed_triple | final_prediction | primary_783 | 783 | 0.2274 | 0.1976 | 0.3729 | 0.3729 | 0.318 | 0.2273 | 0.3231 | 0.4917 |
| E_fixed_triple | final_prediction | direct_pixel_482 | 485 | 0.2265 | 0.189 | 0.3567 | 0.3588 | 0.3072 | 0.2309 | 0.3216 | 0.4536 |
| E_fixed_triple | final_prediction | request_edit_region_210 | 210 | 0.1507 | 0.1425 | 0.2762 | 0.2667 | 0.2143 | 0.1524 | 0.2 | 0.4857 |
| E_fixed_triple | final_prediction | face_polygon_region_91 | 91 | 0.4055 | 0.3659 | 0.6813 | 0.6923 | 0.6044 | 0.3736 | 0.6044 | 0.7143 |
| E_fixed_triple | final_prediction | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| E_fixed_triple | final_prediction | imd2020_ambiguity_3 | 3 | 0.1019 | 0.0569 | 0.3333 | 0.3333 | 0.0 | 0.0 | 0.0 | 0.6667 |
| E_fixed_triple | final_prediction_raw | primary_783 | 783 | 0.2507 | 0.2185 | 0.41 | 0.41 | 0.3512 | 0.2503 | 0.3589 | 0.5441 |
| E_fixed_triple | final_prediction_raw | direct_pixel_482 | 485 | 0.2428 | 0.2026 | 0.3814 | 0.3835 | 0.3299 | 0.2474 | 0.3443 | 0.4969 |
| E_fixed_triple | final_prediction_raw | request_edit_region_210 | 210 | 0.1565 | 0.1486 | 0.2905 | 0.281 | 0.2238 | 0.1571 | 0.2143 | 0.5143 |
| E_fixed_triple | final_prediction_raw | face_polygon_region_91 | 91 | 0.5049 | 0.4594 | 0.8352 | 0.8462 | 0.7473 | 0.4725 | 0.7582 | 0.8681 |
| E_fixed_triple | final_prediction_raw | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| E_fixed_triple | final_prediction_raw | imd2020_ambiguity_3 | 3 | 0.1019 | 0.0569 | 0.3333 | 0.3333 | 0.0 | 0.0 | 0.0 | 0.6667 |
| E_fixed_triple | candidate_top1 | primary_783 | 783 | 0.3105 | 0.2829 | 0.5185 | 0.5415 | 0.4227 | 0.3001 | 0.4547 | 0.9974 |
| E_fixed_triple | candidate_top1 | direct_pixel_482 | 485 | 0.2971 | 0.2607 | 0.4784 | 0.5072 | 0.4021 | 0.2969 | 0.4351 | 0.9959 |
| E_fixed_triple | candidate_top1 | request_edit_region_210 | 210 | 0.2194 | 0.2105 | 0.4238 | 0.4381 | 0.281 | 0.1905 | 0.2952 | 1.0 |
| E_fixed_triple | candidate_top1 | face_polygon_region_91 | 91 | 0.5882 | 0.5644 | 0.9451 | 0.956 | 0.8571 | 0.5604 | 0.9231 | 1.0 |
| E_fixed_triple | candidate_top1 | columbia_weak_boundary_14 | 14 | 0.4638 | 0.4638 | 1.0 | 1.0 | 0.9286 | 0.2857 | 0.9286 | 1.0 |
| E_fixed_triple | candidate_top1 | imd2020_ambiguity_3 | 3 | 0.2028 | 0.168 | 0.3333 | 0.3333 | 0.3333 | 0.0 | 0.3333 | 1.0 |
| E_fixed_triple | candidate_any | primary_783 | 783 | 0.3979 | 0.3591 | 0.6858 | 0.7101 | 0.5619 | 0.3857 | 0.5849 | 0.9974 |
| E_fixed_triple | candidate_any | direct_pixel_482 | 485 | 0.3901 | 0.3382 | 0.6474 | 0.6742 | 0.5464 | 0.3897 | 0.5691 | 0.9959 |
| E_fixed_triple | candidate_any | request_edit_region_210 | 210 | 0.3195 | 0.3103 | 0.6524 | 0.6762 | 0.4524 | 0.281 | 0.4619 | 1.0 |
| E_fixed_triple | candidate_any | face_polygon_region_91 | 91 | 0.6161 | 0.5779 | 0.967 | 0.978 | 0.8901 | 0.5934 | 0.9451 | 1.0 |
| E_fixed_triple | candidate_any | columbia_weak_boundary_14 | 14 | 0.4782 | 0.4782 | 1.0 | 1.0 | 0.9286 | 0.3571 | 0.9286 | 1.0 |
| E_fixed_triple | candidate_any | imd2020_ambiguity_3 | 3 | 0.262 | 0.1962 | 0.6667 | 0.6667 | 0.3333 | 0.0 | 0.3333 | 1.0 |

## 4. 分层表现（3模块/18数据集/RGTE/6内容/编辑/生成器/年代/掩码面积与类型/历史未见/证据强度/双专家空间关系）

### 数据集（overall formal accuracy）
| 组 | 最佳层 | Acc | 最差层 | Acc |
|---|---|---|---|---|
| A_probe | Synthbuster/RAISE-1k | 1.0 | DocTamper | 0.0333 |
| F_fast | Synthbuster/RAISE-1k | 0.9667 | FFHQ-FM-Diffusion | 0.1 |
| G_auto_deep | Synthbuster/RAISE-1k | 0.9417 | DocTamper | 0.1 |
| D_fixed_dual | Columbia | 0.9487 | FFHQ-FM-Diffusion | 0.2 |
| E_fixed_triple | Columbia | 0.8974 | AIForge-Doc-v2 | 0.3833 |

### 视觉内容域（overall formal accuracy）
| 组 | 最佳层 | Acc | 最差层 | Acc |
|---|---|---|---|---|
| A_probe | nature_animals_plants | 0.7982 | document_text | 0.4862 |
| F_fast | nature_animals_plants | 0.7982 | document_text | 0.5183 |
| G_auto_deep | nature_animals_plants | 0.7741 | document_text | 0.4908 |
| D_fixed_dual | nature_animals_plants | 0.75 | document_text | 0.5183 |
| E_fixed_triple | products_food_indoor | 0.746 | document_text | 0.4679 |

- B_trufor 数据集局部F1最佳 Columbia=0.9655；最差 FakeFlickr=0.1371。
- G_auto_deep 数据集局部F1最佳 Columbia=0.8889；最差 DocTamper=0.125。
- D_fixed_dual 数据集局部F1最佳 Columbia=0.9655；最差 FakeFlickr=0.0947。
- E_fixed_triple 数据集局部F1最佳 Columbia=0.9655；最差 AIForge-Doc-v2=0.3261。

关键分层表（metrics_by_breakdown.csv）包含各维度全部分层；模块/历史/证据强度/空间关系摘要：

**module**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / M1_whole_400:0.945 / M2_local_600:0.4633 / M3_cross_1000:0.668；B_trufor / M1_whole_400: / M2_local_600:0.656 / M3_cross_1000:0.3317；C_pim / M1_whole_400: / M2_local_600: / M3_cross_1000:；F_fast / M1_whole_400:0.9075 / M2_local_600:0.6167 / M3_cross_1000:0.689；G_auto_deep / M1_whole_400:0.89 / M2_local_600:0.6217 / M3_cross_1000:0.667；D_fixed_dual / M1_whole_400:0.87 / M2_local_600:0.665 / M3_cross_1000:0.671；E_fixed_triple / M1_whole_400:0.785 / M2_local_600:0.63 / M3_cross_1000:0.658

**truth_group**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / E:0.7933 / G:0.865 / R:0.9738 / T:0.1231；B_trufor / E:0.2857 / G: / R: / T:0.573；C_pim / E: / G: / R: / T:；F_fast / E:0.84 / G:0.855 / R:0.92 / T:0.3354；G_auto_deep / E:0.8 / G:0.845 / R:0.8662 / T:0.3769；D_fixed_dual / E:0.8 / G:0.8075 / R:0.86 / T:0.4415；E_fixed_triple / E:0.84 / G:0.8725 / R:0.6613 / T:0.5323

**history_seen_unseen**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / seen:0.5361 / unseen:0.7517；B_trufor / seen:0.4719 / unseen:0.4739；C_pim / seen: / unseen:；F_fast / seen:0.6394 / unseen:0.762；G_auto_deep / seen:0.6154 / unseen:0.7568；D_fixed_dual / seen:0.6454 / unseen:0.7543；E_fixed_triple / seen:0.637 / unseen:0.7021

**evidence_strength_bin**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / not_measured_or_other:0.662；B_trufor / high_response_no_strong_candidate:0.2529 / low_response:0.0194 / strong_candidate:0.8353；C_pim / high_response_no_strong_candidate: / low_response: / strong_candidate:；F_fast / dual_same_region:0.0 / high_response_low_reliability:0.5669 / local_measured_no_strong:0.6673 / low_response:0.6667 / not_measured_or_other:0.8481 / strong_candidate:0.75；G_auto_deep / dual_same_region:0.6232 / high_response_low_reliability:0.6806 / local_measured_no_strong:0.7046 / low_response:0.7 / strong_candidate:0.7328；D_fixed_dual / high_response_low_reliability:0.6711 / local_measured_no_strong:0.706 / low_response:0.6857 / strong_candidate:0.8199；E_fixed_triple / dual_same_region:0.6636 / high_response_low_reliability:0.6386 / local_measured_no_strong:0.6709 / low_response:0.8571 / strong_candidate:0.7127

**dual_expert_spatial_relation**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / none:0.662；B_trufor / none:0.4727；C_pim / none:；F_fast / dual_same_region:0.0 / none:0.7139 / spatial_relation:containment;disjoint:0.0 / spatial_relation:disjoint:0.0 / spatial_relation:disjoint;partial_overlap:0.0；G_auto_deep / dual_same_region:0.55 / none:0.7086 / spatial_relation:containment:0.4286 / spatial_relation:containment;disjoint:0.6078 / spatial_relation:containment;disjoint;partial_overlap:0.5 / spatial_relation:containment;disjoint;weak_overlap:0.2857 / spatial_relation:containment;partial_overlap:0.875 / spatial_relation:containment;weak_overlap:1.0 / spatial_relation:disjoint:0.7023 / spatial_relation:disjoint;partial_overlap:0.8667 / spatial_relation:disjoint;partial_overlap;weak_overlap:1.0 / spatial_relation:disjoint;weak_overlap:0.9091；D_fixed_dual / none:0.709；E_fixed_triple / dual_same_region:0.7228 / none:0.7293 / spatial_relation:containment:0.6667 / spatial_relation:containment;disjoint:0.6103 / spatial_relation:containment;disjoint;partial_overlap:0.4857 / spatial_relation:containment;disjoint;partial_overlap;weak_overlap:0.0 / spatial_relation:containment;disjoint;weak_overlap:0.6667 / spatial_relation:containment;partial_overlap:0.5833 / spatial_relation:containment;partial_overlap;weak_overlap:0.75 / spatial_relation:containment;weak_overlap:0.5 / spatial_relation:disjoint:0.6599 / spatial_relation:disjoint;partial_overlap:0.6049 / spatial_relation:disjoint;partial_overlap;weak_overlap:0.5833 / spatial_relation:disjoint;weak_overlap:0.5686 / spatial_relation:partial_overlap:1.0 / spatial_relation:partial_overlap;weak_overlap:0.0 / spatial_relation:weak_overlap:1.0

**mask_area_bin**（各层 overall formal Acc 或 local formal F1，详见CSV）: A_probe / large_gt_15pct:0.5084 / medium_2_15pct:0.1712 / small_lt_2pct:0.0621 / weak_or_none:0.9267；B_trufor / large_gt_15pct:0.4595 / medium_2_15pct:0.5709 / small_lt_2pct:0.4324 / weak_or_none:0.1842；C_pim / large_gt_15pct: / medium_2_15pct: / small_lt_2pct: / weak_or_none:；F_fast / large_gt_15pct:0.6429 / medium_2_15pct:0.3772 / small_lt_2pct:0.2138 / weak_or_none:0.8946；G_auto_deep / large_gt_15pct:0.6303 / medium_2_15pct:0.4218 / small_lt_2pct:0.2276 / weak_or_none:0.8591；D_fixed_dual / large_gt_15pct:0.6807 / medium_2_15pct:0.4839 / small_lt_2pct:0.2483 / weak_or_none:0.8443；E_fixed_triple / large_gt_15pct:0.7101 / medium_2_15pct:0.5707 / small_lt_2pct:0.4069 / weak_or_none:0.7348

## 5. 七组配对比较（McNemar精确检验 + 95%CI；F1/IoU配对bootstrap）

| pair | dimension | n | A acc/F1/IoU | B acc/F1/IoU | delta | rescued/improved | introduced/worsened | McNemar p | 95% CI |
|---|---|---|---|---|---|---|---|---|---|
| F_fast_vs_A_probe | overall | 2000 | 0.711/0.7244 | 0.662/0.6573 | -4.9pp (F1 -0.0671) | 68 | 166 | 0.0 | [-6.3, -3.4] |
| D_fixed_dual_vs_E_fixed_triple | overall | 2000 | 0.709/0.7289 | 0.675/0.7011 | -3.4pp (F1 -0.0278) | 184 | 252 | 0.001307 | [-5.45, -1.3] |
| G_auto_deep_vs_D_fixed_dual | overall | 2000 | 0.698/0.7185 | 0.709/0.7289 | 1.1pp (F1 0.0104) | 136 | 114 | 0.184015 | [-0.45, 2.65] |
| G_auto_deep_vs_E_fixed_triple | overall | 2000 | 0.698/0.7185 | 0.675/0.7011 | -2.3pp (F1 -0.0174) | 218 | 264 | 0.040283 | [-4.45, -0.1] |
| F_fast_vs_G_auto_deep | overall | 2000 | 0.711/0.7244 | 0.698/0.7185 | -1.3pp (F1 -0.0059) | 110 | 136 | 0.110763 | [-2.85, 0.25] |
| G_auto_deep_vs_A_probe | overall | 2000 | 0.698/0.7185 | 0.662/0.6573 | -3.6pp (F1 -0.0612) | 133 | 205 | 0.000106 | [-5.4, -1.9] |
| D_fixed_dual_vs_A_probe | overall | 2000 | 0.709/0.7289 | 0.662/0.6573 | -4.7pp (F1 -0.0716) | 143 | 237 | 2e-06 | [-6.45, -2.8] |
| E_fixed_triple_vs_A_probe | overall | 2000 | 0.675/0.7011 | 0.662/0.6573 | -1.3pp (F1 -0.0438) | 290 | 316 | 0.309839 | [-3.6, 1.15] |
| G_auto_deep_vs_B_trufor | local | 2000 | 0.5015/0.408 | 0.681/0.4727 | 17.95pp (F1 0.0647) | 417 | 58 | 0.0 | [16.05, 19.95] |
| D_fixed_dual_vs_E_fixed_triple | local | 2000 | 0.6175/0.445 | 0.482/0.5148 | -13.55pp (F1 0.0698) | 229 | 500 | 0.0 | [-16.1, -10.95] |
| G_auto_deep_vs_D_fixed_dual | local | 2000 | 0.5015/0.408 | 0.6175/0.445 | 11.6pp (F1 0.037) | 358 | 126 | 0.0 | [9.45, 13.7] |
| G_auto_deep_vs_E_fixed_triple | local | 2000 | 0.5015/0.408 | 0.482/0.5148 | -1.95pp (F1 0.1069) | 343 | 382 | 0.158113 | [-4.55, 0.75] |
| D_fixed_dual_vs_B_trufor | local | 2000 | 0.6175/0.445 | 0.681/0.4727 | 6.35pp (F1 0.0277) | 156 | 29 | 0.0 | [5.05, 7.65] |
| E_fixed_triple_vs_B_trufor | local | 2000 | 0.482/0.5148 | 0.681/0.4727 | 19.9pp (F1 -0.0421) | 566 | 168 | 0.0 | [17.35, 22.35] |
| D_fixed_dual_vs_E_fixed_triple | localization_iou_bbox | 783 | 0.1865 | 0.2274 | 0.0409 | 154 | 48 | — | [0.022, 0.0583] |
| D_fixed_dual_vs_E_fixed_triple | localization_iou_mask | 783 | 0.1605 | 0.1976 | 0.0371 | 142 | 58 | — | [0.0205, 0.0528] |
| G_auto_deep_vs_D_fixed_dual | localization_iou_bbox | 783 | 0.1642 | 0.1865 | 0.0223 | 58 | 32 | — | [0.008, 0.0364] |
| G_auto_deep_vs_D_fixed_dual | localization_iou_mask | 783 | 0.1395 | 0.1605 | 0.021 | 56 | 32 | — | [0.0091, 0.0335] |
| G_auto_deep_vs_E_fixed_triple | localization_iou_bbox | 783 | 0.1642 | 0.2274 | 0.0632 | 186 | 50 | — | [0.0428, 0.0827] |
| G_auto_deep_vs_E_fixed_triple | localization_iou_mask | 783 | 0.1395 | 0.1976 | 0.0581 | 174 | 57 | — | [0.0395, 0.0757] |
| G_auto_deep_vs_B_trufor | localization_iou_bbox | 783 | 0.1642 | 0.3587 | 0.1944 | 551 | 71 | — | [0.1722, 0.2169] |
| G_auto_deep_vs_B_trufor | localization_iou_mask | 783 | 0.1395 | 0.3192 | 0.1796 | 565 | 48 | — | [0.162, 0.1972] |
| G_auto_deep_vs_C_pim | localization_iou_bbox | 783 | 0.1642 | 0.2724 | 0.1082 | 504 | 139 | — | [0.0828, 0.1347] |
| G_auto_deep_vs_C_pim | localization_iou_mask | 783 | 0.1395 | 0.2174 | 0.0778 | 454 | 132 | — | [0.0554, 0.1001] |
| D_fixed_dual_vs_B_trufor | localization_iou_bbox | 783 | 0.1865 | 0.3587 | 0.1721 | 532 | 76 | — | [0.1505, 0.1936] |
| D_fixed_dual_vs_B_trufor | localization_iou_mask | 783 | 0.1605 | 0.3192 | 0.1586 | 566 | 47 | — | [0.1428, 0.1745] |
| D_fixed_dual_vs_C_pim | localization_iou_bbox | 783 | 0.1865 | 0.2724 | 0.0859 | 488 | 161 | — | [0.0599, 0.1133] |
| D_fixed_dual_vs_C_pim | localization_iou_mask | 783 | 0.1605 | 0.2174 | 0.0568 | 436 | 157 | — | [0.0341, 0.081] |
| E_fixed_triple_vs_B_trufor | localization_iou_bbox | 783 | 0.2274 | 0.3587 | 0.1312 | 486 | 144 | — | [0.109, 0.155] |
| E_fixed_triple_vs_B_trufor | localization_iou_mask | 783 | 0.1976 | 0.3192 | 0.1215 | 511 | 117 | — | [0.1032, 0.1399] |
| E_fixed_triple_vs_C_pim | localization_iou_bbox | 783 | 0.2274 | 0.2724 | 0.045 | 435 | 190 | — | [0.021, 0.0693] |
| E_fixed_triple_vs_C_pim | localization_iou_mask | 783 | 0.1976 | 0.2174 | 0.0197 | 390 | 200 | — | [-0.0007, 0.0398] |
| F_fast_vs_G_auto_deep | localization_iou_bbox | 783 | 0.0 | 0.1642 | 0.1642 | 204 | 0 | — | [0.1414, 0.1873] |
| F_fast_vs_G_auto_deep | localization_iou_mask | 783 | 0.0 | 0.1395 | 0.1395 | 204 | 0 | — | [0.1208, 0.1586] |

- rescued = A错/弃权/SF 而B对；introduced = A对而B错/弃权/SF。详细转移计数在paired_comparison.csv。

## 6. Agent行为与证据采纳（自动统计/规则归因，非人工审核）

| 组 | n | first_call | tool call rates | avg calls | retest events | LAST CHECK retests | PIM called/增量 | 强候选命中采纳 | 强FP正确排除 | 强FP误采纳 | 弱证据过度采纳 | 低响应仍弃权 | 视觉-专家冲突 | 合理弃权 | 引用校验pass | 错误修正 | 格式重试 | SF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F_fast | 2000 | {'probe': 1.0} | {'probe': 1.0, 'trufor': 0.6675, 'pim': 0.004} | 1.671 | 1334 | 17 | 8/8 | 119/138 | 59/99 | 40 | 21 | 63 | 1352 | 73 | 1974/2000 | 183 | 1 | 2 |
| G_auto_deep | 2000 | {'probe': 0.992, 'trufor': 0.008} | {'probe': 0.992, 'trufor': 0.9985, 'pim': 0.1945} | 2.185 | 1242 | 1242 | 389/346 | 157/198 | 74/195 | 114 | 131 | 5 | 1354 | 77 | 1877/2000 | 375 | 120 | 37 |
| D_fixed_dual | 2000 | {'probe': 1.0} | {'probe': 1.0, 'trufor': 1.0, 'pim': 0.0} | 2.0 | 0 | 0 | 0/0 | 181/184 | 41/151 | 109 | 116 | 7 | 1360 | 64 | 1937/2000 | 14 | 30 | 45 |
| E_fixed_triple | 2000 | {'probe': 1.0} | {'probe': 1.0, 'trufor': 1.0, 'pim': 1.0} | 3.0 | 0 | 0 | 2000/1734 | 227/245 | 61/320 | 240 | 352 | 0 | 949 | 57 | 1785/2000 | 98 | 134 | 128 |

- PIM互补：仅当PIM调用带来新增候选/双专家同区空间关系/强局部证据时记增量；G的增量率≈0.8895，E固定调用PIM后增量率≈0.8670。
- 所有采纳/冲突/合理弃权/失败类别均为客观规则或运行时semantic_audit自动归因，没有人工逐案审核；不得把自动分析称为人工审核。

## 7. 成本、缓存与真实评测/在线估算成本

| 组 | 并发/模式 | batch wall mean s | throughput img/h | per-img mean/median/P90/P95 s | tokens in/out mean | peak VRAM GB | expert calls | 固定注入动作 | 真实MLLM调用(turns-mean) | synthesis mean s | cache hit | cold expert mean s(probe/trufor/pim) | online est mean s | shared-cache saving mean s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_probe | 1/single_expert_A | 3.49 | 20648.06 | 0.16/0.15/0.31/0.32 | —/— | 2.59 | 2000 | 0 | 0.0000 (tot 0) | — | — | — | — | — |
| B_trufor | 1/single_expert_B | 16.33 | 4409.19 | 0.82/0.82/0.95/0.98 | —/— | 7.25 | 2000 | 0 | 0.0000 (tot 0) | — | — | — | — | — |
| C_pim | 1/single_expert_C | 4.32 | 16655.06 | 0.17/0.14/0.28/0.31 | —/— | 1.64 | 2000 | 0 | 0.0000 (tot 0) | — | — | — | — | — |
| F_fast | 6/fast_autonomous_A3 | 297.82 | 241.76 | 79.32/82.61/117.55/126.92 | 31865.0/551.6 | 41.41 | 3343 | 0 | 3.3720 (tot 6744) | — | 0.9985 | 0.156/0.816/0.169 | 79.93 | 0.611 |
| G_auto_deep | 4/deep_autonomous_B2 | 775.03 | 92.90 | 139.24/124.55/213.79/247.56 | 80097.6/1648.5 | 47.94 | 4370 | 0 | 4.4795 (tot 8959) | 16.531 | 0.9735 | 0.156/0.816/0.169 | 140.16 | 0.921 |
| D_fixed_dual | 4/fixed_dual_deep_B2 | 476.86 | 150.99 | 87.42/87.29/117.69/134.94 | 38204.5/946.5 | 38.49 | 4000 | 4000 | 1.8455 (tot 3691) | 15.586 | 1.0000 | 0.156/0.816/0.169 | 88.35 | 0.929 |
| E_fixed_triple | 4/fixed_triple_deep_B2 | 694.30 | 103.70 | 124.29/110.54/203.70/252.18 | 54761.0/1194.5 | 38.49 | 6000 | 6000 | 1.8665 (tot 3733) | 18.991 | 0.9938 | 0.156/0.816/0.169 | 125.38 | 1.089 |

- 备注：wall/throughput为实测共享前缀缓存+预热专家缓存下的批量评测成本；online est 用A/B/C实测冷启动专家均值替换缓存命中调用耗时估算在线成本；并发6（fast）或4（deep）是后端并发设置，不是模型策略/自主性；程序注入固定动作与真实MLLM调用/Token已分开统计；目标验证/LAST CHECK成本包含在调查耗时内，运行时未单列计时。

## 8. 失败/系统失败与归因

- 自动归因计数 per group：`{"A_probe": {"overall_wrong": 676}, "B_trufor": {"local_wrong": 638}, "F_fast": {"abstain": 73, "overall_wrong": 503, "format_retry_or_invalid_model_turn": 1, "truncated_call": 1, "evidence_check_issue": 26, "system_failure": 2}, "G_auto_deep": {"overall_wrong": 490, "local_wrong": 481, "format_retry_or_invalid_model_turn": 120, "truncated_call": 118, "evidence_check_issue": 123, "abstain": 485, "system_failure": 37}, "D_fixed_dual": {"overall_wrong": 473, "local_wrong": 574, "abstain": 155, "evidence_check_issue": 63, "system_failure": 45, "format_retry_or_invalid_model_turn": 30, "truncated_call": 30}, "E_fixed_triple": {"abstain": 309, "overall_wrong": 465, "local_wrong": 600, "system_failure": 128, "evidence_check_issue": 215, "format_retry_or_invalid_model_turn": 134, "truncated_call": 134}}`
- `failure_analysis.csv` 共 5060 条异常/弃权/错误/校验失败记录；原始记录、轨迹、失败原因均保留，未为改善分数重跑。
- E固定三专家在batch001中即出现模型正式裁决后客观证据引用校验失败（SYSTEM_FAILURE），后续全量按同一口径保留；PIM缓存命中遥测bug（KI-14199-7-01/KI-14200.4-01）通过实际缓存文件+耗时验证，未改运行时。

## 9. 代表性案例

- 自动选取17个代表性案例类别，完整数据见 `representative_cases.json` / `representative_cases.md`；每个案例列出sample_id、数据集、真值、七组正式/raw裁决及关键证据/采纳/定位事实，可在审核工作台按sample_id直接查看原图/掩码/maps/证据包/完整对话。

## 10. 十个关键问题回答

1. **当前系统在2000跨域图上的真实总体性能**：正式总体表现最佳为 F_fast Acc=0.7110；各组正式Acc（含Uncertain/SF分母2000）为 F_fast=0.7110、D_fixed_dual=0.7090、G_auto_deep=0.6980、E_fixed_triple=0.6750、A_probe=0.6620。局部F1最佳 E_fixed_triple=0.5148，各组局部分类见第2节。B/C无正式整体裁决不能混入总体排名；A为原始阈值单专家基线。
2. **快判/深判最佳与最差域**：F按数据集 overall formal accuracy 最佳/最差 = ('Synthbuster/RAISE-1k', '0.9667', 'FFHQ-FM-Diffusion', '0.1')；G最佳/最差 = ('Synthbuster/RAISE-1k', '0.9417', 'DocTamper', '0.1')。按内容域（metrics_by_domain.csv）同样在报告中列出。
3. **MLLM相对单专家的提升与损失**：F_fast_vs_A_probe: A=0.711 B=0.662 delta=-4.9 rescued/improved=68 introduced/worsened=166 p=0.0 CI=[-6.3, -3.4]；G_auto_deep_vs_B_trufor: A=0.5015 B=0.681 delta=17.95 rescued/improved=417 introduced/worsened=58 p=0.0 CI=[16.05, 19.95] (F1 0.408→0.4727；G_auto_deep_vs_A_probe: A=0.698 B=0.662 delta=-3.6 rescued/improved=133 introduced/worsened=205 p=0.000106 CI=[-5.4, -1.9]；D_fixed_dual_vs_A_probe: A=0.709 B=0.662 delta=-4.7 rescued/improved=143 introduced/worsened=237 p=2e-06 CI=[-6.45, -2.8]；E_fixed_triple_vs_A_probe: A=0.675 B=0.662 delta=-1.3 rescued/improved=290 introduced/worsened=316 p=0.309839 CI=[-3.6, 1.15]。原始与正式差异、弃权/SF转移见第5节与paired_comparison.csv。
4. **自主调用是否胜过固定双/三专家**：G_auto_deep_vs_D_fixed_dual: A=0.698 B=0.709 delta=1.1 rescued/improved=136 introduced/worsened=114 p=0.184015 CI=[-0.45, 2.65] localF1 0.408→0.445 (delta 0.037)；G_auto_deep_vs_E_fixed_triple: A=0.698 B=0.675 delta=-2.3 rescued/improved=218 introduced/worsened=264 p=0.040283 CI=[-4.45, -0.1] localF1 0.408→0.5148 (delta 0.1069)；D_fixed_dual_vs_E_fixed_triple: A=0.709 B=0.675 delta=-3.4 rescued/improved=184 introduced/worsened=252 p=0.001307 CI=[-5.45, -1.3] localF1 0.445→0.5148。固定动作与真实MLLM调用/成本见第7节。
5. **PIM何时有真实互补价值**：仅在PIM被调用且带来新增候选/双专家空间关系/强局部证据时计增量；G增量率=0.8895（346/389），E固定调用后增量率=0.8670（1734/2000），D不调用PIM；同时披露强FP误采纳、弱证据过度采纳与视觉-专家冲突计数见第6节。
6. **深判额外成本是否换来有效局部检测/定位/解释**：F每图elapsed均值 79.32s vs G 139.24s（tokens 551.6 vs 1648.5）；G vs B局部F1 0.408→0.4727；定位bbox IoU G vs B G_auto_deep_vs_B_trufor: A=0.1642 B=0.3587 delta= rescued/improved= introduced/worsened= p= CI=；G vs C G_auto_deep_vs_C_pim: A=0.1642 B=0.2724 delta= rescued/improved= introduced/worsened= p= CI=；mask IoU G vs B G_auto_deep_vs_B_trufor: A=0.1395 B=0.3192 delta= rescued/improved= introduced/worsened= p= CI=。是否值得按这些配对差异、命中率与解释/引用校验/SF综合判断，报告不预设结论。
7. **主要瓶颈**：2000统计显示 G强候选命中未采纳=41、弱证据过度采纳=131、视觉-专家冲突=1354、G SF=37；E固定三专家SF=128（合法客观校验失败）；F弃权=73；定位方面G/D/E最终预测命中与B/C原始响应能力见第3/5节。综合判断瓶颈优先级：先看固定三专家客观校验失败与证据采纳/视觉冲突，再看单专家强响应/定位覆盖与MLLM定位输出缺失，最后看弃权/系统失败；详细计数见第6/8节与failure_analysis.csv。
8. **历史60/140/260观察到的现象是否在2000复现**：本次2000客观统计复现/量化了以下现象：①PIM缓存命中遥测误标（KI-14199-7-01）确认；②固定动作与真实MLLM成本需拆分（D/E强制轮）；③强证据未采纳（G 41/198）与弱证据过度采纳（G 131）；④视觉-专家冲突（G 1354）；⑤快判弃权/证据不足（F Uncertain 73/2000）；⑥深判客观校验/引用失败导致合法SYSTEM_FAILURE（G 37/2000，E 128/2000）；⑦定位与局部检测差距（G vs B/C配对表）。是否构成“复发”以本次冻结2000实测数字为准；历史60/140/260的具体数值来自既往报告与KNOWN_ISSUES，不在本报告重写或混用样本。
9. **适合写入论文/汇报的结果**：冻结2000跨域七组对照与精确混淆矩阵、定位分母明确的分层表、F/G/D/E与单专家McNemar+配对bootstrap、固定动作vs真实MLLM成本拆分、PIM互补/冲突案例与可复现工作台；优先报告正式口径与局限性，不把单批或自动归因包装为人工审核。
10. **外部模型对比与SFT关注点**：外部模型需在相同冻结2000匿名输入、相同正式分母/定位分母/证据条件与成本口径下比较，并分离后端并发与策略；SFT优先针对自动统计中高发的强证据未采纳、视觉压过专家证据、弱证据过度采纳、证据引用/客观校验失败与定位/局部误判案例，使用真实轨迹与自动归因而非伪造标签，先做小规模对照验证。

## 11. 可复现定义、边界与已知事项

- 总体：eval_metrics_confusion_14199_8.overall_class_metrics（Real/Fake exact；Uncertain/SF保留分母与truth类recall；precision分母只计预测Real/Fake；valid-answer acc另列）。
- 局部：local_detection_metrics（Tampered800/Not tampered1200；FN=edited−TP拆分显式错判/Uncertain/SF；F1未舍入P/R）。
- 定位：主要分母783（800 masks−14 Columbia weak−3 IMD歧义）；直接像素482；request210；polygon91；Columbia弱14；IMD3只观察；三阈值命中与IoU阈值均表内/CSV列出。
- GenImage47为历史旧test严格隔离来源；AIForge模板风险（1张历史疑似近重复+6模板对）保留披露；候选200不参与成绩；未换样。
- PIM缓存命中遥测bug KI-14199-7-01复核；E固定三专家合法SYSTEM_FAILURE如实记录；D工具池必要提示差异已记录；所有大型记录/轨迹/缓存/工作台assets留云端；Git仅轻量代码/配置/分析/报告。
- 归因说明：本报告所有Agent行为、采纳、失败统计为客观计数/规则/运行时semantic_audit自动归因，非人工审核。
