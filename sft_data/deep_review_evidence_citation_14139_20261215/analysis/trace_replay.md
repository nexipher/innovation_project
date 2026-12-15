# §14.139 §14.138 真实 trace 引用校验回放

- 真值来源：`sft_data/deep_review_delivery_14138_20261215/samples_60.json`（60 张，按 sample_id 关联；标签分布 {'Fake': 36, 'Real': 24}，局部真值分布 {'Not tampered': 42, 'Tampered': 18}）
- 60 图回放：结构化发现样本 ['eb_gen_016_letter_style_real__original']
- 60 图文本同区检查发现样本：[]
- 有 suspicious_regions 样本：10
- 反事实回放全部通过：True

## 8 焦点样本回放
| sample | truth | final | order | structured codes | text codes | suspicious_regions |
|---|---|---|---|---|---|---|
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Fake/Tampered | probe>trufor>pim | text_structured_same_region_conflict | — | [{"bbox": [946, 854, 1000, 991], "reason": "TruFor 和 PIM 的局部编辑检测结果表明该区域可能存在局部编辑", "evidence": ["E-fd5c372ea4", "E-7730d40adf"]}] |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | Fake/Not tampered | Fake/Not tampered | probe>trufor | — | — | [] |
| mnw__Real__DIV2K_valid_HR__0879__q95 | Real/Not tampered | Real/Not tampered | probe>trufor | — | — | [] |
| autosplice__44747__edited | Fake/Tampered | Fake/Uncertain | probe>trufor>pim | — | — | [] |
| eb_gen_024_cat__edited | Fake/Tampered | Fake/Tampered | probe>trufor>pim | — | — | [{"bbox": [17, 0, 973, 670], "reason": "TruFor 响应 0.798（区域响应明显），同区可靠性 0.435（中等），虽未达强候选（strong_candidate=false），但结合原图猫毛发边缘不自然、背景图案均匀、整体画面AI痕迹，支持局部编辑。PIM 已测但无同区支持，不影响结论。", "evidence": ["E-1193a6a5c6"]}] |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Tampered | probe>trufor | — | — | [{"bbox": [63, 0, 1000, 823], "reason": "TruFor c1候选响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis=\"区域响应未达到强档要求，同区可靠性未达到强档要求\"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。", "evidence": ["E-faf20b8e0c"]}] |
| eb_gen_026_bird__original | Fake/Not tampered | Fake/Not tampered | probe>trufor>pim | — | — | [] |
| columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | Fake/Tampered | probe>trufor>pim | — | — | [{"bbox": [0, 321, 873, 996], "reason": "图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}] |

## 反事实/合法边界回放
| mutation | base sample | expected | actual | passed | description |
|---|---|---|---|---|---|
| 016_original_baseline | eb_gen_016_letter_style_real__original | text_structured_same_region_conflict | text_structured_same_region_conflict | True | real §14.138 trace: text says PIM c4 non-overlap, region c1 registers PIM id |
| 016_remove_pim_id_legal_single | eb_gen_016_letter_style_real__original | [] | [] | True | same trace with PIM id removed from c1 region evidence; TruFor single support legal |
| 016_separate_regions_legal | eb_gen_016_letter_style_real__original | [] | [] | True | same trace with c1/TruFor and c4/PIM listed as two separate regions |
| 016_corrected_positive_dual_legal | eb_gen_016_letter_style_real__original | [] | [] | True | same trace, text corrected to state actual c1 PIM overlap; dual ids kept |
| 024_edited_baseline_legal | eb_gen_024_cat__edited | [] | [] | True | real trace: c1 evidence only TruFor, text says PIM no同区支持 |
| 024_edited_add_wrong_pim_id | eb_gen_024_cat__edited | evidence_candidate_mismatch | evidence_candidate_mismatch | True | real trace mutation: add PIM E-8aad6de6aa to TruFor-only c1 region |
| 44747_edited_legal_true_dual | autosplice__44747__edited | [] | [] | True | real trace mutation: add true dual same-region region using merged c1 IDs |
| 026_edited_baseline_single_expert_legal | eb_gen_026_bird__edited | [] | [] | True | real trace: single TruFor region supports Tampered, PIM not cited |
| columbia13_baseline_true_dual_legal | columbia__canong3_kodakdcs330_sub_13__edited | [] | [] | True | real trace: merged c1 per_source both, overlap 196200, dual evidence |
| baseline_no_region_mnw_9 | mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | [] | [] | True | real trace with empty suspicious_regions: checker must not fire |
| baseline_no_region_mnw_10 | mnw__Real__DIV2K_valid_HR__0879__q95 | [] | [] | True | real trace with empty suspicious_regions: checker must not fire |
| baseline_no_region_eb_gen_026_bird_11 | eb_gen_026_bird__original | [] | [] | True | real trace with empty suspicious_regions: checker must not fire |
