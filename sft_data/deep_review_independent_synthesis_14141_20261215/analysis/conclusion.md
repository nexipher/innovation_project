# §14.141 深判独立 synthesis 12 张代表样本对照报告

## 1. 配置与统计
- 新运行：`sft_data/deep_review_independent_synthesis_14141_20261215/run12`；12 张中有效记录 12/12，失败 0。
- 调查配置：Qwen3-VL-8B-Instruct Base（revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b），BF16、greedy、non-thinking，调查 max_new_tokens=2048，deep prompt 44,569 chars / sha16 `8270f418371e3fea`（移除 verdict 的 synthesis 字段与缺失改写）；FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true，PROBE/TruFor/PIM，匿名路径，baseline60 缓存。
- 独立 synthesis：冻结裁决后调用一次，max_new_tokens=1024，无 verdict/planning 解析协议、无格式重试，独立报告日志/统计与调查 `model_calls` 分开。
- 总体判对：旧 10/12 → 新 9/12；局部判对：旧 8/12 → 新 9/12。
- 总体标签变化 3 张，局部标签变化 5 张，调用路径变化 6 张；synthesis 状态：{'completed': 12}。
- 成本：旧全程 1712.65s / 调查生成 32082 tokens / 67 次调用；新调查阶段 1677.52s / 32322 tokens / 65 次调用；独立 synthesis 阶段 166.20s / 3518 tokens / 12 次调用；新全流程 1844.88s，synthesis 占总耗时 9.01%。
- 新 synthesis 平均长度 442.4 字符（中文字符 321.8）；自动检查：旧 synthesis defect/warning 20/8，新 synthesis defect/warning 2/7。

## 2. 逐样本总览

| # | sample | 真值(总体/局部) | 旧(总体/局部) | 新(总体/局部) | 旧路径 | 新路径 | 变化 | 新缺陷/警告 | 旧synthesis缺陷/警告 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe > trufor | probe > trufor | — | 0/0 | 1/1 |
| 2 | `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe > trufor | probe > trufor | — | 0/0 | 1/1 |
| 3 | `autosplice__44747__edited` | Fake/Tampered | Fake/Uncertain | Fake/Tampered | probe > trufor > pim | probe > trufor | 局部、路径 | 0/1 | 1/1 |
| 4 | `autosplice__41587__edited` | Fake/Tampered | Real/Not tampered | Fake/Tampered | probe > trufor | probe > trufor | 总体、局部 | 0/1 | 2/0 |
| 5 | `autosplice__51724__authentic` | Real/Not tampered | Real/Uncertain | Uncertain/Uncertain | trufor > probe | trufor > pim | 总体、路径 | 0/1 | 2/1 |
| 6 | `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe > trufor > pim | probe > trufor > pim | — | 1/0 | 3/0 |
| 7 | `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe > trufor | probe > trufor > pim | 局部、路径 | 1/1 | 2/1 |
| 8 | `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Fake/Tampered | Real/Not tampered | probe > trufor > pim | probe > trufor | 总体、局部、路径 | 0/2 | 2/0 |
| 9 | `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe > trufor | probe > trufor | — | 0/0 | 3/0 |
| 10 | `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe > trufor > pim | probe > trufor | 路径 | 0/0 | 1/1 |
| 11 | `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe > trufor > pim | probe > trufor | 路径 | 0/0 | 1/1 |
| 12 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | probe > trufor | probe > trufor | 局部 | 0/1 | 1/1 |

