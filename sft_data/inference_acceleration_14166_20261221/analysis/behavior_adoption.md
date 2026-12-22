# §14.166 专家自主调用、证据采纳与裁决过程分析

## 1. 专家调用与路径

| 组 | PROBE | TruFor | PIM | 总调用 | 均调用 | 首调(P/T/P) | 单/双/三调用 | 平均轮次 | 完整路径Top5 |
|---|---|---|---|---|---|---|---|---|---|
| H1 | 198 | 200 | 134 | 532 | 2.6600 | 198/2/0 | 2/64/134 | 5.4400 | probe→trufor→pim:134; probe→trufor:64; trufor:2 |
| H2 | 193 | 200 | 24 | 417 | 2.0850 | 193/7/0 | 7/169/24 | 4.8950 | probe→trufor:169; probe→trufor→pim:24; trufor:7 |
| A | 189 | 200 | 22 | 411 | 2.0550 | 189/11/0 | 11/167/22 | 4.8550 | probe→trufor:167; probe→trufor→pim:22; trufor:11 |
| C | 193 | 200 | 17 | 410 | 2.0500 | 193/7/0 | 7/176/17 | 4.9000 | probe→trufor:176; probe→trufor→pim:17; trufor:7 |
| D | 194 | 200 | 18 | 412 | 2.0600 | 194/6/0 | 6/176/18 | 4.8800 | probe→trufor:176; probe→trufor→pim:18; trufor:6 |

## 2. LAST CHECK、格式/证据/结案

| 组 | LAST CHECK触发样本 | 次数 | 补测样本 | 反馈后调用/主动调用(占比) | 格式重试/截断/重复/结构修复 | 证据失败/非pass会话 | 最终标签冲突finding | 证据finding kinds | vvf | 预算耗尽 | 独立synthesis完成 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 | 193 | 348 | 190 | 240/292 (0.4511/0.5489) | 27/0/None/0 | 19/23 | 0 | {'fabricated_value': 8, 'same_region_citation': 25, 'misattributed_value': 24, 'undelivered_field_reference': 2} | 0 | 9 | N/A(H1无独立synthesis) |
| H2 | 194 | 440 | 191 | 261/156 (0.6259/0.3741) | 22/17/None/None | 3/6 | 0 | {'misattributed_value': 3, 'unsupported_rule_threshold': 3, 'misattributed_field': 2, 'structured_region_citation': 1} | 0 | 1 | 200/1.0 |
| A | 193 | 421 | 186 | 248/163 (0.6034/0.3966) | 22/22/22/0 | 4/6 | 0 | {'unsupported_rule_threshold': 4, 'fabricated_value': 3, 'misattributed_value': 2, 'structured_region_citation': 2} | 0 | 0 | 200/1.0 |
| C | 191 | 445 | 190 | 263/147 (0.6415/0.3585) | 22/22/22/0 | 4/6 | 0 | {'unsupported_rule_threshold': 6, 'fabricated_value': 2, 'fabricated_expert_result': 2} | 0 | 0 | 200/1.0 |
| D | 195 | 445 | 192 | 270/142 (0.6553/0.3447) | 18/18/18/0 | 3/4 | 0 | {'fabricated_value': 1, 'unsupported_rule_threshold': 2, 'misattributed_value': 4} | 0 | 0 | 200/1.0 |

## 3. 局部证据采纳审计（真值Tampered 60）

| 组 | 局部已测 | 采纳Tampered | 已测未采纳 | 强候选样本 | 强候选未采纳样本 | 强候选总数/采纳/未采纳(全200) | 双专家同区支持样本 | 强未采纳样本(前15) |
|---|---|---|---|---|---|---|---|---|
| H1 | 60 | 28 | 32 | N/A | N/A | None/None/None | 0 | N/A(历史导出无审计字段) |
| H2 | 60 | 33 | 27 | 31 | 7 | 49/30/19 | 7 | columbia__nikond70_canonxt_sub_06__edited, eb_gen_104_llama__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__53270__edited, columbia__canonxt_kodakdcs330_sub_01__edited, eb_gen_073_dog__edited |
| A | 60 | 35 | 25 | 30 | 6 | 51/30/21 | 8 | columbia__nikond70_canonxt_sub_07__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__71618__edited, eb_gen_043_letter_style_painting__edited, eb_gen_073_dog__edited |
| C | 60 | 29 | 31 | 32 | 9 | 50/32/18 | 5 | autosplice__64375__edited, autosplice__47470__edited, columbia__nikond70_canonxt_sub_07__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__71618__edited, autosplice__53270__edited, eb_gen_043_letter_style_painting__edited, eb_gen_073_dog__edited |
| D | 60 | 30 | 30 | 31 | 8 | 47/28/19 | 3 | columbia__canong3_canonxt_sub_25__edited, autosplice__63062__edited, autosplice__47470__edited, eb_gen_018_letter_style_real__edited, eb_gen_111_sawfish__edited, autosplice__71618__edited, columbia__canong3_nikond70_sub_14__edited, eb_gen_043_letter_style_painting__edited |

## 4. TruFor高响应高可靠性 / 同区双专家 / PIM高响应测量子集上的最终裁决（共享测量）

### trufor_high_response_high_reliability（n=57，真编辑/未编辑=31/26）

- 说明：TruFor区域响应真值(high_response=true)且同区可靠性>=0.60（来自共享专家测量/H2 expert字段）
| 组 | 最终Tampered/率 | 最终Not tampered | 最终Uncertain | 真编辑检出Tampered/率 | 未编辑FP/率 |
|---|---|---|---|---|---|
| H1 | 24/0.4211 | 23 | 10 | 20/0.6452 | 4/0.1538 |
| H2 | 26/0.4561 | 21 | 10 | 22/0.7097 | 4/0.1538 |
| A | 28/0.4912 | 20 | 9 | 24/0.7742 | 4/0.1538 |
| C | 25/0.4386 | 20 | 12 | 21/0.6774 | 4/0.1538 |
| D | 26/0.4561 | 22 | 9 | 23/0.7419 | 3/0.1154 |

### trufor_pim_high_same_region（n=109，真编辑/未编辑=50/59）

- 说明：TruFor与PIM高响应区域同区（共享专家测量/H2 expert trufor_pim_high_same_region=true）
| 组 | 最终Tampered/率 | 最终Not tampered | 最终Uncertain | 真编辑检出Tampered/率 | 未编辑FP/率 |
|---|---|---|---|---|---|
| H1 | 34/0.3119 | 49 | 26 | 27/0.54 | 7/0.1186 |
| H2 | 39/0.3578 | 43 | 27 | 31/0.62 | 8/0.1356 |
| A | 38/0.3486 | 51 | 20 | 33/0.66 | 5/0.0847 |
| C | 35/0.3211 | 52 | 22 | 28/0.56 | 7/0.1186 |
| D | 32/0.2936 | 53 | 24 | 28/0.56 | 4/0.0678 |

### pim_high_response（n=180，真编辑/未编辑=59/121）

- 说明：PIM高响应（共享专家测量/H2 expert pim_high_response=true）
| 组 | 最终Tampered/率 | 最终Not tampered | 最终Uncertain | 真编辑检出Tampered/率 | 未编辑FP/率 |
|---|---|---|---|---|---|
| H1 | 40/0.2222 | 99 | 41 | 28/0.4746 | 12/0.0992 |
| H2 | 42/0.2333 | 94 | 44 | 33/0.5593 | 9/0.0744 |
| A | 42/0.2333 | 99 | 39 | 35/0.5932 | 7/0.0579 |
| C | 40/0.2222 | 102 | 38 | 29/0.4915 | 11/0.0909 |
| D | 36/0.2 | 99 | 45 | 30/0.5085 | 6/0.0496 |

## 5. PIM复核与额外调用收益

| 组 | 调用PIM样本n | PIM样本：编辑检出率/未编辑FP率 | 未调用PIM样本n | 未调用：编辑检出率/未编辑FP率 | H2字段：PIM复核样本/verdict改变/局部改变 |
|---|---|---|---|---|---|
| H1 | 134 | 0.4062/0.0882 | 66 | 0.5357/0.0789 | N/A(当前组未导出pre/post字段) |
| H2 | 24 | 0.0/0.0 | 176 | 0.569/0.0932 | 24/0/2 |
| A | 22 | 0.3333/0.0 | 178 | 0.6111/0.0806 | N/A(当前组未导出pre/post字段) |
| C | 17 | 0.6667/0.1429 | 183 | 0.4737/0.0873 | N/A(当前组未导出pre/post字段) |
| D | 18 | 0.0/0.0625 | 182 | 0.5172/0.0565 | N/A(当前组未导出pre/post字段) |

按实际调用专家数分层的正确率与成本:

| 组 | 调用数 | n | 总体正确/率 | 局部正确/率 | 联合正确 | 真编辑检出/编辑 | 未编辑FP/未编辑 | 均值耗时s |
|---|---|---|---|---|---|---|---|---|
| H1 | 1 | 2 | 2/1.0 | 2/1.0 | 2 | 2/2 | 0/0 | 28.1500 |
| H1 | 2 | 64 | 53/0.8281 | 45/0.7031 | 43 | 13/26 | 3/38 | 61.9538 |
| H1 | 3 | 134 | 101/0.7537 | 78/0.5821 | 66 | 13/32 | 9/102 | 89.7346 |
| H2 | 1 | 7 | 7/1.0 | 7/1.0 | 7 | 7/7 | 0/0 | 58.3371 |
| H2 | 2 | 169 | 134/0.7929 | 112/0.6627 | 99 | 26/51 | 11/118 | 105.8926 |
| H2 | 3 | 24 | 9/0.375 | 6/0.25 | 3 | 0/2 | 0/22 | 157.1542 |
| A | 1 | 11 | 11/1.0 | 11/1.0 | 11 | 11/11 | 0/0 | 37.4192 |
| A | 2 | 167 | 139/0.8323 | 112/0.6707 | 99 | 22/43 | 10/124 | 77.8067 |
| A | 3 | 22 | 12/0.5455 | 7/0.3182 | 5 | 2/6 | 0/16 | 106.3777 |
| C | 1 | 7 | 7/1.0 | 7/1.0 | 7 | 7/7 | 0/0 | 29.3500 |
| C | 2 | 176 | 141/0.8011 | 117/0.6648 | 104 | 20/50 | 11/126 | 71.5230 |
| C | 3 | 17 | 8/0.4706 | 4/0.2353 | 3 | 2/3 | 2/14 | 89.4918 |
| D | 1 | 6 | 6/1.0 | 6/1.0 | 6 | 6/6 | 0/0 | 66.4073 |
| D | 2 | 176 | 141/0.8011 | 117/0.6648 | 105 | 24/52 | 7/124 | 147.2289 |
| D | 3 | 18 | 13/0.7222 | 4/0.2222 | 2 | 0/2 | 1/16 | 174.6232 |

