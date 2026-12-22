# §14.166 配对差异与统计检验

> 每对按sample_id配对；正确率差异使用McNemar精确检验（双侧，精确二项）与配对样本级bootstrap 10,000次（seed 20261221）。H1/H2/A/C/D共用同一200图/sample_id/真值。H1与H2配置版本/GPU/提示不同；C为单次BI off运行，其运行波动参考§14.162–§14.165重复性数据，不直接归因固定退化。

## H1_vs_H2

| 维度 | old正确/新正确 | oldAcc | newAcc | delta | both正确 | both未对 | old对→new错 | old错→new对 | McNemar p | bootstrap 95%CI |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 156/150 | 0.7800 | 0.7500 | -0.0300 | 139 | 33 | 17 | 11 | 0.3449 | [-0.08, 0.02] |
| local | 125/125 | 0.6250 | 0.6250 | 0.0000 | 91 | 41 | 34 | 34 | 1.0000 | [-0.08, 0.08] |
| joint | 111/109 | 0.5550 | 0.5450 | -0.0100 | 77 | 57 | 34 | 32 | 0.9022 | [-0.09, 0.07] |

- 标签变化: {"overall_label_changed_n": 36, "local_label_changed_n": 82, "bbox_changed_n": 32, "overall_correct_to_error": 5, "overall_correct_to_abstain": 12, "overall_error_to_correct": 5, "overall_error_to_abstain": 5, "overall_abstain_to_correct": 6, "overall_abstain_to_error": 3, "local_correct_to_error": 6, "local_correct_to_abstain": 28, "local_error_to_correct": 12, "local_error_to_abstain": 6, "local_abstain_to_correct": 22, "local_abstain_to_error": 8}; 总体转换: {"abstain->abstain": 8, "abstain->correct": 6, "abstain->error": 3, "correct->abstain": 12, "correct->correct": 139, "correct->error": 5, "error->abstain": 5, "error->correct": 5, "error->error": 17}; 局部转换: {"abstain->abstain": 17, "abstain->correct": 22, "abstain->error": 8, "correct->abstain": 28, "correct->correct": 91, "correct->error": 6, "error->abstain": 6, "error->correct": 12, "error->error": 10}
- 编辑60定位: old/new bbox IoU 0.3196→0.3833 (Δ=0.0637, CI -0.0126..0.1485); hit 0.4167→0.5167, McNemar p=0.179565
- 变化归类: {"overall": {"unchanged_correct": 66, "unchanged_error": 17, "correct_to_abstain": 12, "unchanged_abstain": 8, "abstain_to_correct": 6, "correct_to_error": 5, "error_to_correct": 5, "error_to_abstain": 5, "abstain_to_error": 3}, "local": {"correct_to_abstain": 28, "abstain_to_correct": 22, "unchanged_correct": 18, "unchanged_abstain": 17, "error_to_correct": 12, "unchanged_error": 10, "abstain_to_error": 8, "correct_to_error": 6, "error_to_abstain": 6}}

## H2_vs_A

| 维度 | old正确/新正确 | oldAcc | newAcc | delta | both正确 | both未对 | old对→new错 | old错→new对 | McNemar p | bootstrap 95%CI |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 150/162 | 0.7500 | 0.8100 | 0.0600 | 143 | 31 | 7 | 19 | 0.0290 | [0.01, 0.11] |
| local | 125/130 | 0.6250 | 0.6500 | 0.0250 | 97 | 42 | 28 | 33 | 0.6089 | [-0.05, 0.1] |
| joint | 109/115 | 0.5450 | 0.5750 | 0.0300 | 85 | 61 | 24 | 30 | 0.4966 | [-0.045, 0.1] |

- 标签变化: {"overall_label_changed_n": 33, "local_label_changed_n": 72, "bbox_changed_n": 28, "overall_correct_to_error": 4, "overall_correct_to_abstain": 3, "overall_error_to_correct": 6, "overall_error_to_abstain": 4, "overall_abstain_to_correct": 13, "overall_abstain_to_error": 3, "local_correct_to_error": 6, "local_correct_to_abstain": 22, "local_error_to_correct": 6, "local_error_to_abstain": 3, "local_abstain_to_correct": 27, "local_abstain_to_error": 8}; 总体转换: {"abstain->abstain": 9, "abstain->correct": 13, "abstain->error": 3, "correct->abstain": 3, "correct->correct": 143, "correct->error": 4, "error->abstain": 4, "error->correct": 6, "error->error": 15}; 局部转换: {"abstain->abstain": 16, "abstain->correct": 27, "abstain->error": 8, "correct->abstain": 22, "correct->correct": 97, "correct->error": 6, "error->abstain": 3, "error->correct": 6, "error->error": 15}
- 编辑60定位: old/new bbox IoU 0.3833→0.36 (Δ=-0.0233, CI -0.0915..0.0405); hit 0.5167→0.5, McNemar p=1.0
- 变化归类: {"overall": {"unchanged_correct": 58, "unchanged_error": 15, "abstain_to_correct": 13, "unchanged_abstain": 9, "error_to_correct": 6, "error_to_abstain": 4, "correct_to_error": 4, "correct_to_abstain": 3, "abstain_to_error": 3}, "local": {"abstain_to_correct": 27, "correct_to_abstain": 22, "unchanged_abstain": 16, "unchanged_error": 15, "unchanged_correct": 12, "abstain_to_error": 8, "correct_to_error": 6, "error_to_correct": 6, "error_to_abstain": 3}}

## A_vs_C

| 维度 | old正确/新正确 | oldAcc | newAcc | delta | both正确 | both未对 | old对→new错 | old错→new对 | McNemar p | bootstrap 95%CI |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 162/156 | 0.8100 | 0.7800 | -0.0300 | 151 | 33 | 11 | 5 | 0.2101 | [-0.07, 0.01] |
| local | 130/128 | 0.6500 | 0.6400 | -0.0100 | 106 | 48 | 24 | 22 | 0.8830 | [-0.075, 0.055] |
| joint | 115/114 | 0.5750 | 0.5700 | -0.0050 | 95 | 66 | 20 | 19 | 1.0000 | [-0.065, 0.055] |

- 标签变化: {"overall_label_changed_n": 23, "local_label_changed_n": 62, "bbox_changed_n": 22, "overall_correct_to_error": 4, "overall_correct_to_abstain": 7, "overall_error_to_correct": 0, "overall_error_to_abstain": 3, "overall_abstain_to_correct": 5, "overall_abstain_to_error": 4, "local_correct_to_error": 3, "local_correct_to_abstain": 21, "local_error_to_correct": 1, "local_error_to_abstain": 9, "local_abstain_to_correct": 21, "local_abstain_to_error": 7}; 总体转换: {"abstain->abstain": 7, "abstain->correct": 5, "abstain->error": 4, "correct->abstain": 7, "correct->correct": 151, "correct->error": 4, "error->abstain": 3, "error->error": 19}; 局部转换: {"abstain->abstain": 13, "abstain->correct": 21, "abstain->error": 7, "correct->abstain": 21, "correct->correct": 106, "correct->error": 3, "error->abstain": 9, "error->correct": 1, "error->error": 19}
- 编辑60定位: old/new bbox IoU 0.36→0.3355 (Δ=-0.0245, CI -0.0667..0.0149); hit 0.5→0.4333, McNemar p=0.21875
- 变化归类: {"overall": {"unchanged_correct": 57, "unchanged_error": 19, "unchanged_abstain": 7, "correct_to_abstain": 7, "abstain_to_correct": 5, "abstain_to_error": 4, "correct_to_error": 4, "error_to_abstain": 3}, "local": {"abstain_to_correct": 21, "correct_to_abstain": 21, "unchanged_error": 19, "unchanged_abstain": 13, "unchanged_correct": 12, "error_to_abstain": 9, "abstain_to_error": 7, "correct_to_error": 3, "error_to_correct": 1}}

## A_vs_D

| 维度 | old正确/新正确 | oldAcc | newAcc | delta | both正确 | both未对 | old对→new错 | old错→new对 | McNemar p | bootstrap 95%CI |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 162/160 | 0.8100 | 0.8000 | -0.0100 | 151 | 29 | 11 | 9 | 0.8238 | [-0.055, 0.035] |
| local | 130/127 | 0.6500 | 0.6350 | -0.0150 | 96 | 39 | 34 | 31 | 0.8043 | [-0.095, 0.065] |
| joint | 115/113 | 0.5750 | 0.5650 | -0.0100 | 86 | 58 | 29 | 27 | 0.8939 | [-0.085, 0.065] |

- 标签变化: {"overall_label_changed_n": 27, "local_label_changed_n": 74, "bbox_changed_n": 26, "overall_correct_to_error": 6, "overall_correct_to_abstain": 5, "overall_error_to_correct": 4, "overall_error_to_abstain": 3, "overall_abstain_to_correct": 5, "overall_abstain_to_error": 4, "local_correct_to_error": 5, "local_correct_to_abstain": 29, "local_error_to_correct": 7, "local_error_to_abstain": 5, "local_abstain_to_correct": 24, "local_abstain_to_error": 4}; 总体转换: {"abstain->abstain": 7, "abstain->correct": 5, "abstain->error": 4, "correct->abstain": 5, "correct->correct": 151, "correct->error": 6, "error->abstain": 3, "error->correct": 4, "error->error": 15}; 局部转换: {"abstain->abstain": 13, "abstain->correct": 24, "abstain->error": 4, "correct->abstain": 29, "correct->correct": 96, "correct->error": 5, "error->abstain": 5, "error->correct": 7, "error->error": 17}
- 编辑60定位: old/new bbox IoU 0.36→0.332 (Δ=-0.028, CI -0.0966..0.0359); hit 0.5→0.45, McNemar p=0.548828
- 变化归类: {"overall": {"unchanged_correct": 65, "unchanged_error": 15, "unchanged_abstain": 7, "correct_to_error": 6, "abstain_to_correct": 5, "correct_to_abstain": 5, "abstain_to_error": 4, "error_to_correct": 4, "error_to_abstain": 3}, "local": {"correct_to_abstain": 29, "abstain_to_correct": 24, "unchanged_error": 17, "unchanged_abstain": 13, "unchanged_correct": 10, "error_to_correct": 7, "error_to_abstain": 5, "correct_to_error": 5, "abstain_to_error": 4}}

## C_vs_D

| 维度 | old正确/新正确 | oldAcc | newAcc | delta | both正确 | both未对 | old对→new错 | old错→new对 | McNemar p | bootstrap 95%CI |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 156/160 | 0.7800 | 0.8000 | 0.0200 | 146 | 30 | 10 | 14 | 0.5413 | [-0.03, 0.07] |
| local | 128/127 | 0.6400 | 0.6350 | -0.0050 | 98 | 43 | 30 | 29 | 1.0000 | [-0.08, 0.07] |
| joint | 114/113 | 0.5700 | 0.5650 | -0.0050 | 87 | 60 | 27 | 26 | 1.0000 | [-0.075, 0.065] |

- 标签变化: {"overall_label_changed_n": 29, "local_label_changed_n": 76, "bbox_changed_n": 21, "overall_correct_to_error": 5, "overall_correct_to_abstain": 5, "overall_error_to_correct": 6, "overall_error_to_abstain": 3, "overall_abstain_to_correct": 8, "overall_abstain_to_error": 2, "local_correct_to_error": 4, "local_correct_to_abstain": 26, "local_error_to_correct": 4, "local_error_to_abstain": 10, "local_abstain_to_correct": 25, "local_abstain_to_error": 7}; 总体转换: {"abstain->abstain": 7, "abstain->correct": 8, "abstain->error": 2, "correct->abstain": 5, "correct->correct": 146, "correct->error": 5, "error->abstain": 3, "error->correct": 6, "error->error": 18}; 局部转换: {"abstain->abstain": 11, "abstain->correct": 25, "abstain->error": 7, "correct->abstain": 26, "correct->correct": 98, "correct->error": 4, "error->abstain": 10, "error->correct": 4, "error->error": 15}
- 编辑60定位: old/new bbox IoU 0.3355→0.332 (Δ=-0.0035, CI -0.0687..0.0555); hit 0.4333→0.45, McNemar p=1.0
- 变化归类: {"overall": {"unchanged_correct": 59, "unchanged_error": 18, "abstain_to_correct": 8, "unchanged_abstain": 7, "error_to_correct": 6, "correct_to_abstain": 5, "correct_to_error": 5, "error_to_abstain": 3, "abstain_to_error": 2}, "local": {"correct_to_abstain": 26, "abstain_to_correct": 25, "unchanged_error": 15, "unchanged_abstain": 11, "unchanged_correct": 11, "error_to_abstain": 10, "abstain_to_error": 7, "correct_to_error": 4, "error_to_correct": 4}}

## H1_vs_A

| 维度 | old正确/新正确 | oldAcc | newAcc | delta | both正确 | both未对 | old对→new错 | old错→new对 | McNemar p | bootstrap 95%CI |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 156/162 | 0.7800 | 0.8100 | 0.0300 | 148 | 30 | 8 | 14 | 0.2863 | [-0.015, 0.08] |
| local | 125/130 | 0.6250 | 0.6500 | 0.0250 | 94 | 39 | 31 | 36 | 0.6254 | [-0.055, 0.105] |
| joint | 111/115 | 0.5550 | 0.5750 | 0.0200 | 83 | 57 | 28 | 32 | 0.6989 | [-0.055, 0.095] |

- 标签变化: {"overall_label_changed_n": 30, "local_label_changed_n": 81, "bbox_changed_n": 32, "overall_correct_to_error": 4, "overall_correct_to_abstain": 4, "overall_error_to_correct": 5, "overall_error_to_abstain": 6, "overall_abstain_to_correct": 9, "overall_abstain_to_error": 2, "local_correct_to_error": 5, "local_correct_to_abstain": 26, "local_error_to_correct": 12, "local_error_to_abstain": 3, "local_abstain_to_correct": 24, "local_abstain_to_error": 11}; 总体转换: {"abstain->abstain": 6, "abstain->correct": 9, "abstain->error": 2, "correct->abstain": 4, "correct->correct": 148, "correct->error": 4, "error->abstain": 6, "error->correct": 5, "error->error": 16}; 局部转换: {"abstain->abstain": 12, "abstain->correct": 24, "abstain->error": 11, "correct->abstain": 26, "correct->correct": 94, "correct->error": 5, "error->abstain": 3, "error->correct": 12, "error->error": 13}
- 编辑60定位: old/new bbox IoU 0.3196→0.36 (Δ=0.0404, CI -0.0232..0.107); hit 0.4167→0.5, McNemar p=0.266846
- 变化归类: {"overall": {"unchanged_correct": 68, "unchanged_error": 16, "abstain_to_correct": 9, "unchanged_abstain": 6, "error_to_abstain": 6, "error_to_correct": 5, "correct_to_abstain": 4, "correct_to_error": 4, "abstain_to_error": 2}, "local": {"correct_to_abstain": 26, "abstain_to_correct": 24, "unchanged_correct": 14, "unchanged_error": 13, "unchanged_abstain": 12, "error_to_correct": 12, "abstain_to_error": 11, "correct_to_error": 5, "error_to_abstain": 3}}

## H2_vs_D

| 维度 | old正确/新正确 | oldAcc | newAcc | delta | both正确 | both未对 | old对→new错 | old错→new对 | McNemar p | bootstrap 95%CI |
|---|---|---|---|---|---|---|---|---|---|---|
| overall | 150/160 | 0.7500 | 0.8000 | 0.0500 | 139 | 29 | 11 | 21 | 0.1102 | [-0.005, 0.105] |
| local | 125/127 | 0.6250 | 0.6350 | 0.0100 | 88 | 36 | 37 | 39 | 0.9088 | [-0.075, 0.095] |
| joint | 109/113 | 0.5450 | 0.5650 | 0.0200 | 78 | 56 | 31 | 35 | 0.7122 | [-0.06, 0.1] |

- 标签变化: {"overall_label_changed_n": 39, "local_label_changed_n": 88, "bbox_changed_n": 31, "overall_correct_to_error": 6, "overall_correct_to_abstain": 5, "overall_error_to_correct": 7, "overall_error_to_abstain": 3, "overall_abstain_to_correct": 14, "overall_abstain_to_error": 4, "local_correct_to_error": 9, "local_correct_to_abstain": 28, "local_error_to_correct": 7, "local_error_to_abstain": 6, "local_abstain_to_correct": 32, "local_abstain_to_error": 6}; 总体转换: {"abstain->abstain": 7, "abstain->correct": 14, "abstain->error": 4, "correct->abstain": 5, "correct->correct": 139, "correct->error": 6, "error->abstain": 3, "error->correct": 7, "error->error": 15}; 局部转换: {"abstain->abstain": 13, "abstain->correct": 32, "abstain->error": 6, "correct->abstain": 28, "correct->correct": 88, "correct->error": 9, "error->abstain": 6, "error->correct": 7, "error->error": 11}
- 编辑60定位: old/new bbox IoU 0.3833→0.332 (Δ=-0.0513, CI -0.1338..0.0278); hit 0.5167→0.45, McNemar p=0.454498
- 变化归类: {"overall": {"unchanged_correct": 62, "unchanged_error": 15, "abstain_to_correct": 14, "error_to_correct": 7, "unchanged_abstain": 7, "correct_to_error": 6, "correct_to_abstain": 5, "abstain_to_error": 4, "error_to_abstain": 3}, "local": {"abstain_to_correct": 32, "correct_to_abstain": 28, "unchanged_abstain": 13, "unchanged_correct": 11, "unchanged_error": 11, "correct_to_error": 9, "error_to_correct": 7, "abstain_to_error": 6, "error_to_abstain": 6}}

