# §14.139 8 样本专项验证：§14.138 vs §14.139

配置同 §14.138：Qwen3-VL-8B-Instruct Base / BF16 / greedy / non-thinking / max_new_tokens=2048 / FIRST LOOK=false / LAST CHECK=true / candidate_exclusion=true / PROBE+TruFor+PIM / 匿名路径 / 同 baseline60 缓存。

## 汇总
```json
{
  "n": 8,
  "failures": 0,
  "changed_samples": [
    "eb_gen_016_letter_style_real__original"
  ],
  "changed_fields_by_sample": {
    "eb_gen_016_letter_style_real__original": [
      "suspicious_regions",
      "evidence_check_status",
      "model_turns"
    ]
  },
  "verdict_changes": [],
  "evidence_check_status_counts_14139": {
    "pass_after_correction": 1,
    "pass": 7
  },
  "structured_region_status_counts_14139": {
    "pass_after_correction": 1,
    "pass": 7
  },
  "samples_with_structured_findings_14139": [
    "eb_gen_016_letter_style_real__original"
  ],
  "protocol_violations_14139": 0,
  "final_label_conflicts_14139": 0,
  "calls_14139": 21,
  "pim_calls_14139": 5,
  "turns_14139": 44,
  "tokens_14139": 23283,
  "elapsed_14139": 1293.6,
  "same_verdict_local_as_14138": [
    "eb_gen_016_letter_style_real__original",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "mnw__Real__DIV2K_valid_HR__0879__q95",
    "autosplice__44747__edited",
    "eb_gen_024_cat__edited",
    "eb_gen_026_bird__edited",
    "eb_gen_026_bird__original",
    "columbia__canong3_kodakdcs330_sub_13__edited"
  ]
}
```

## 逐样本对照
| # | sample | truth | §14.138 | §14.139 | changed | order | turns | evchk §14138→§14139 | structured findings |
|---:|---|---|---|---|---|---|---:|---|---|
| 1 | eb_gen_016_letter_style_real__original | Fake/Not tampered | Fake/Tampered | Fake/Tampered | YES:suspicious_regions,evidence_check_status,model_turns | probe>trufor>pim | 6 | pass→pass_after_correction | text_structured_same_region_conflict |
| 2 | mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | no | probe>trufor | 5 | pass→pass | — |
| 3 | mnw__Real__DIV2K_valid_HR__0879__q95 | Real/Not tampered | Real/Not tampered | Real/Not tampered | no | probe>trufor | 6 | pass→pass | — |
| 4 | autosplice__44747__edited | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | no | probe>trufor>pim | 5 | pass→pass | — |
| 5 | eb_gen_024_cat__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | no | probe>trufor>pim | 6 | pass→pass | — |
| 6 | eb_gen_026_bird__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | no | probe>trufor | 5 | pass→pass | — |
| 7 | eb_gen_026_bird__original | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | no | probe>trufor>pim | 7 | pass→pass | — |
| 8 | columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | no | probe>trufor>pim | 4 | pass→pass | — |

## 逐样本证据归属、原始引用、校验反馈与最终裁决

### 1. eb_gen_016_letter_style_real__original

- truth: Fake/Not tampered
- §14.138: Fake/Tampered order=probe>trufor>pim turns=5 evchk=pass
- §14.139: Fake/Tampered order=probe>trufor>pim turns=6 evchk=pass_after_correction
- suspicious_regions (§14.138): [{"bbox": [946, 854, 1000, 991], "scope": "local_candidate", "reason": "TruFor 和 PIM 的局部编辑检测结果表明该区域可能存在局部编辑", "evidence": ["E-fd5c372ea4", "E-7730d40adf"]}]
- suspicious_regions (§14.139): [{"bbox": [946, 854, 1000, 991], "scope": "local_candidate", "reason": "TruFor 的局部编辑检测结果表明该区域可能存在局部编辑", "evidence": ["E-fd5c372ea4"]}, {"bbox": [710, 558, 845, 1000], "scope": "local_candidate", "reason": "PIM 的局部编辑检测结果表明该区域可能存在局部编辑", "evidence": ["E-7730d40adf"]}]
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      946,
      854,
      1000,
      991
    ],
    "sources": [
      "pim",
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-fd5c372ea4",
        "bbox_normalized_1000": [
          946,
          854,
          1000,
          991
        ],
        "mean_response": 0.895503,
        "high_response_pixels": 6005
      },
      "pim": {
        "evidence_id": "E-7730d40adf",
        "bbox_normalized_1000": [
          946,
          879,
          982,
          990
        ],
        "mean_response": 0.660844,
        "high_response_pixels": 3169
      }
    },
    "overlap": {
      "bbox_normalized_1000": [
        947,
        879,
        982,
        990
      ],
      "area_fraction": 0.002951,
      "high_response_pixels": 3094,
      "mask_iou": 0.508882,
      "overlap_fraction_of_trufor": 0.515237,
      "overlap_fraction_of_pim": 0.976333,
      "trufor_reliability_mean": 0.643264,
      "trufor_reliability_source": "trufor"
    },
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c2",
    "bbox_normalized_1000": [
      995,
      949,
      1000,
      967
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-fd5c372ea4",
        "bbox_normalized_1000": [
          995,
          949,
          1000,
          967
        ],
        "mean_response": 0.543435,
        "high_response_pixels": 69
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c3",
    "bbox_normalized_1000": [
      997,
      926,
      1000,
      931
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-fd5c372ea4",
        "bbox_normalized_1000": [
          997,
          926,
          1000,
          931
        ],
        "mean_response": 0.522459,
        "high_response_pixels": 12
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c4",
    "bbox_normalized_1000": [
      710,
      558,
      845,
      1000
    ],
    "sources": [
      "pim"
    ],
    "per_source": {
      "pim": {
        "evidence_id": "E-7730d40adf",
        "bbox_normalized_1000": [
          710,
          558,
          845,
          1000
        ],
        "mean_response": 0.766467,
        "high_response_pixels": 49843
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c5",
    "bbox_normalized_1000": [
      540,
      409,
      649,
      498
    ],
    "sources": [
      "pim"
    ],
    "per_source": {
      "pim": {
        "evidence_id": "E-7730d40adf",
        "bbox_normalized_1000": [
          540,
          409,
          649,
          498
        ],
        "mean_response": 0.628789,
        "high_response_pixels": 5622
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass_after_correction",
  "findings": [
    {
      "kind": "structured_region_citation",
      "code": "text_structured_same_region_conflict",
      "severity": "defect",
      "region_index": 0,
      "candidate_id": "c1",
      "bbox": [
        946,
        854,
        1000,
        991
      ],
      "cited_evidence_ids": [
        "E-fd5c372ea4",
        "E-7730d40adf"
      ],
      "wrong_evidence_id": "E-7730d40adf",
      "actual_source": "pim",
      "actual_candidates": [],
      "text_window": "TruFor 的局部编辑检测分数为 0.382，低于其诊断阈值，表明没有强局部编辑信号。然而，TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766（区域响应明显），与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，表明该区域也可能存在局部编辑",
      "sentence": "TruFor 和 PIM 的局部编辑检测结果表明该区域可能存在局部编辑",
      "why": "region bbox [946, 854, 1000, 991] 匹配候选 c1，evidence 同时列出 TruFor E-fd5c372ea4 与 PIM E-7730d40adf 作为该区域正向支持，但结案文字明确说明两位专家响应不同区/不重叠：“TruFor 的局部编辑检测分数为 0.382，低于其诊断阈值，表明没有强局部编辑信号。然而，TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.7”。该候选 TruFor per_source=[946, 854, 1000, 991] mean=0.895503，PIM per_source=[946, 879, 982, 990] mean=0.660844，overlap high_response_pixels=3094 mask_iou=0.508882。实际投递候选中的归属：c1 [946, 854, 1000, 991]（per_source.pim bbox=[946, 879, 982, 990], mean_response=0.660844）；c4 [710, 558, 845, 1000]（per_source.pim bbox=[710, 558, 845, 1000], mean_response=0.766467）；c5 [540, 409, 649, 498]（per_source.pim bbox=[540, 409, 649, 498], mean_response=0.628789）；PIM 请求区域 c1 [946, 854, 1000, 991] mean=0.399674 peak=0.854902 high_fraction=0.40864 same_region_support=True；PIM 独立候选：c4, c5；PIM 实际高响应区域 [540, 262, 982, 1000] peak=0.972549 high_pixels_global=59618。结构化引用与文字归属冲突：若要以 PIM 支持该候选，必须在文字/理由中明确说明该同区 PIM 实测并保留该 ID；若只依据 TruFor 支持该候选，请从该区域 evidence 移除 E-7730d40adf；若要把 PIM 的其他区域作为独立发现，请单独列出其区域与证据，不得把它登记为当前候选正向支持证据"
    }
  ],
  "after_correction": []
}
```
- evidence_check 校验反馈原文：
```text
[System: 结构化候选/证据引用核对：你的 suspicious_regions 中存在与候选 per_source 归属或实际同区证据不一致的引用。
- region[0] bbox [946, 854, 1000, 991]（候选 c1）：region bbox [946, 854, 1000, 991] 匹配候选 c1，evidence 同时列出 TruFor E-fd5c372ea4 与 PIM E-7730d40adf 作为该区域正向支持，但结案文字明确说明两位专家响应不同区/不重叠：“TruFor 的局部编辑检测分数为 0.382，低于其诊断阈值，表明没有强局部编辑信号。然而，TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.7”。该候选 TruFor per_source=[946, 854, 1000, 991] mean=0.895503，PIM per_source=[946, 879, 982, 990] mean=0.660844，overlap high_response_pixels=3094 mask_iou=0.508882。实际投递候选中的归属：c1 [946, 854, 1000, 991]（per_source.pim bbox=[946, 879, 982, 990], mean_response=0.660844）；c4 [710, 558, 845, 1000]（per_source.pim bbox=[710, 558, 845, 1000], mean_response=0.766467）；c5 [540, 409, 649, 498]（per_source.pim bbox=[540, 409, 649, 498], mean_response=0.628789）；PIM 请求区域 c1 [946, 854, 1000, 991] mean=0.399674 peak=0.854902 high_fraction=0.40864 same_region_support=True；PIM 独立候选：c4, c5；PIM 实际高响应区域 [540, 262, 982, 1000] peak=0.972549 high_pixels_global=59618。结构化引用与文字归属冲突：若要以 PIM 支持该候选，必须在文字/理由中明确说明该同区 PIM 实测并保留该 ID；若只依据 TruFor 支持该候选，请从该区域 evidence 移除 E-7730d40adf；若要把 PIM 的其他区域作为独立发现，请单独列出其区域与证据，不得把它登记为当前候选正向支持证据
请逐一核对 suspicious_regions：每个区域的 bbox/candidate_id/evidence 必须与已投递候选及其 per_source 证据归属一致；只有实际热区交集才能把 TruFor 和 PIM 同时列为同一区域的正向支持；两位专家分别发现不同异常区域时，请分别列出各自区域和各自 evidence_id；可以在文字中解释另一位专家的分歧、未复现或独立发现，但不得把他区证据列入当前区域 evidence 作为正向支持；单专家证据仍可独立支持局部 Tampered，不要求双专家确认。请保持原始证据归属，不要编造 evidence_id 或候选 bbox。本轮不要调用工具；请重新输出完整 <reasoning> 和 <verdict>（最终标签与区域由你决定）。
```
- 最终 MLLM 输出 (§14.139)：
```text
<reasoning>
图像整体为 Fake，但局部存在编辑。PROBE 的低分表明图像整体更接近真实拍摄，但 TruFor 和 PIM 的局部编辑检测结果表明图像中存在局部编辑的可能性。TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766（区域响应明显），与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，表明该区域也可能存在局部编辑。因此，图像整体为 Fake，但局部存在编辑。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [946, 854, 1000, 991], "reason": "TruFor 的局部编辑检测结果表明该区域可能存在局部编辑", "evidence": ["E-fd5c372ea4"]}, {"bbox": [710, 558, 845, 1000], "reason": "PIM 的局部编辑检测结果表明该区域可能存在局部编辑", "evidence": ["E-7730d40adf"]}], "certainty": "High", "primary_evidence": ["E-fd5c372ea4", "E-7730d40adf"], "synthesis": "图像整体为 Fake，但局部存在编辑。PROBE 的低分表明图像整体更接近真实拍摄，但 TruFor 和 PIM 的局部编辑检测结果表明图像中存在局部编辑的可能性。TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766（区域响应明显），与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，表明该区域也可能存在局部编辑。因此，图像整体为 Fake，但局部存在编辑。", "report": "图像整体为 Fake，但局部存在编辑。"}
</verdict>
```

### 2. mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95

- truth: Fake/Not tampered
- §14.138: Fake/Not tampered order=probe>trufor turns=5 evchk=pass
- §14.139: Fake/Not tampered order=probe>trufor turns=5 evchk=pass
- suspicious_regions (§14.138): []
- suspicious_regions (§14.139): []
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      235,
      455,
      388,
      611
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-c84a8e6f27",
        "bbox_normalized_1000": [
          235,
          455,
          388,
          611
        ],
        "mean_response": 0.707706,
        "high_response_pixels": 43058
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c2",
    "bbox_normalized_1000": [
      388,
      259,
      565,
      378
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-c84a8e6f27",
        "bbox_normalized_1000": [
          388,
          259,
          565,
          378
        ],
        "mean_response": 0.720443,
        "high_response_pixels": 40778
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c3",
    "bbox_normalized_1000": [
      432,
      362,
      593,
      441
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-c84a8e6f27",
        "bbox_normalized_1000": [
          432,
          362,
          593,
          441
        ],
        "mean_response": 0.737914,
        "high_response_pixels": 34852
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass",
  "findings": []
}
```
- 最终 MLLM 输出 (§14.139)：
```text
<planning>
Suspected Region: [235, 455, 388, 611]（c1候选区域）
Visual Observation: 原图中该区域为一位女性的面部特写，她戴着眼镜，笑容灿烂，面部纹理清晰，光影自然，无明显AI生成或编辑痕迹。背景为热气球吊篮和模糊的城市景观，与整体画面风格一致。
Suspected Anomalies: TruFor 异常图显示该区域响应中等（0.708），但同区可靠性偏低（0.396）。该响应未达到强候选标准（响应≥0.75 且 可靠性≥0.60），且无具体原图结构（如水印、logo、文字、边界）能解释该热区的位置和形状。该区域内容自然，无添加/删除/替换痕迹。
Tool Target & Hypothesis: 该候选响应未达到强候选标准，且无具体原图结构解释，因此不支持局部 Tampered。结合原图内容和低可靠性，可支持 Not tampered。无需调用 pim，因 TruFor 已提供足够证据，且该响应未达到强候选标准，无法升级为局部 Tampered。
</planning>
<reasoning>
TruFor 返回的候选 c1（[235, 455, 388, 611]）响应为 0.708（区域响应中等），同区可靠性为 0.396（偏低），未达到强候选标准（响应≥0.75 且 可靠性≥0.60）。该响应未指向任何具体原图结构（如水印、logo、文字、边界），且原图中该区域内容自然，无添加/删除/替换痕迹。因此，该响应不支持局部 Tampered，可支持 Not tampered。PROBE 的高分（0.7106）支持整体 Fake，但局部编辑状态为 Not tampered，因无证据支持局部编辑。pim 无需调用，因 TruFor 已提供足够证据，且该响应未达到强候选标准，无法升级为局部 Tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-09cfc7a538", "E-c84a8e6f27"], "synthesis": "PROBE 返回的全局 AI 生成分数为 0.7106（较高档），支持整体 Fake。TruFor 返回的局部编辑分数为 0.1405（图级异常信号很弱），且其主要候选 c1（[235, 455, 388, 611]）响应为 0.708（区域响应中等），同区可靠性为 0.396（偏低），未达到强候选标准，且无具体原图结构解释，因此支持 Not tampered。整体判定为 Fake，局部编辑状态为 Not tampered，因无证据支持局部编辑。", "report": "图像整体为 AI 生成倾向（PROBE 分数 0.7106，较高档），但局部编辑未检测到，因此整体判定为 Fake，局部状态为 Not tampered。"}
</verdict>
```

### 3. mnw__Real__DIV2K_valid_HR__0879__q95

- truth: Real/Not tampered
- §14.138: Real/Not tampered order=probe>trufor turns=6 evchk=pass
- §14.139: Real/Not tampered order=probe>trufor turns=6 evchk=pass
- suspicious_regions (§14.138): []
- suspicious_regions (§14.139): []
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      782,
      492,
      861,
      535
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-e0422ff03b",
        "bbox_normalized_1000": [
          782,
          492,
          861,
          535
        ],
        "mean_response": 0.764541,
        "high_response_pixels": 10572
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c2",
    "bbox_normalized_1000": [
      786,
      392,
      824,
      423
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-e0422ff03b",
        "bbox_normalized_1000": [
          786,
          392,
          824,
          423
        ],
        "mean_response": 0.690106,
        "high_response_pixels": 3059
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c3",
    "bbox_normalized_1000": [
      871,
      418,
      901,
      451
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-e0422ff03b",
        "bbox_normalized_1000": [
          871,
          418,
          901,
          451
        ],
        "mean_response": 0.775421,
        "high_response_pixels": 2361
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass",
  "findings": []
}
```
- 最终 MLLM 输出 (§14.139)：
```text
<planning>
Suspected Region: [782, 492, 861, 535]（TruFor c1 候选区域）
Visual Observation: 原图中该区域为教堂右侧的金色圆顶与塔楼结构，表面有金属光泽和精细雕刻。建筑细节清晰，无明显涂抹、拼接或纹理异常。
Suspected Anomalies: 无可见编辑痕迹。TruFor 异常图在此区域显示红色高响应，但可靠性为中等（0.409908），且原图内容为真实建筑结构，无水印、logo、文字或边界能解释该热区。
Tool Target & Hypothesis: 该区域 TruFor 响应明显（0.765），但可靠性中等，且原图内容为真实建筑结构。结合原图内容，该响应可能为模型对复杂纹理或光照的误判，而非局部编辑。因此，局部判断为 Not tampered。
</planning>
<reasoning>
TruFor 返回的 c1 候选区域 [782, 492, 861, 535] 响应明显（0.765），但同区可靠性为中等（0.409908），且原图内容为真实建筑结构，无任何水印、logo、文字或边界能解释该热区。该响应可能源于模型对复杂金属纹理或光照的误判，而非局部编辑。因此，局部判断为 Not tampered。PROBE 分数极低（0.006336）支持整图真实，与局部 Not tampered 一致。无需调用 PIM，因 TruFor 已提供足够证据支持 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-cf1fc161c4", "E-e0422ff03b"], "synthesis": "整图 PROBE 分数极低（0.006336），支持图像为真实拍摄。局部 TruFor 检测虽有响应（c1 候选区域响应 0.765），但同区可靠性中等（0.409908），且原图内容为真实建筑结构，无任何可解释该热区的具体结构。该响应可能为模型对复杂纹理或光照的误判，而非局部编辑。因此，局部判断为 Not tampered。整体证据支持图像为真实拍摄，无局部编辑。", "report": "图像为真实拍摄，无局部编辑。"}
</verdict>
```

### 4. autosplice__44747__edited

- truth: Fake/Tampered
- §14.138: Fake/Uncertain order=probe>trufor>pim turns=5 evchk=pass
- §14.139: Fake/Uncertain order=probe>trufor>pim turns=5 evchk=pass
- suspicious_regions (§14.138): []
- suspicious_regions (§14.139): []
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      641,
      370,
      887,
      547
    ],
    "sources": [
      "pim",
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-aecf59fad5",
        "bbox_normalized_1000": [
          641,
          370,
          887,
          544
        ],
        "mean_response": 0.903044,
        "high_response_pixels": 2401
      },
      "pim": {
        "evidence_id": "E-abb78762e8",
        "bbox_normalized_1000": [
          641,
          375,
          883,
          547
        ],
        "mean_response": 0.918163,
        "high_response_pixels": 2229
      }
    },
    "overlap": {
      "bbox_normalized_1000": [
        641,
        375,
        883,
        544
      ],
      "area_fraction": 0.022278,
      "high_response_pixels": 2190,
      "mask_iou": 0.897541,
      "overlap_fraction_of_trufor": 0.91212,
      "overlap_fraction_of_pim": 0.982503,
      "trufor_reliability_mean": 0.814775,
      "trufor_reliability_source": "trufor"
    },
    "token_source": "pim_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass",
  "findings": []
}
```
- 最终 MLLM 输出 (§14.139)：
```text
<reasoning>
PROBE 工具返回的原始分数为 0.9604，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑检测方面，trufor 和 pim 均在红熊猫背部区域 [641, 370, 887, 544] 返回高响应（trufor 响应 0.903，可靠性 0.814；pim 响应 0.918），且两者的响应区域高度重叠（mask IoU 0.897），形成同区响应。原图中该区域为红熊猫的背部和尾部，毛发纹理清晰，颜色过渡自然，无可见编辑痕迹。然而，高响应可能为 AI 生成或局部编辑的痕迹，但无具体内容变化支持。由于该区域无具体结构能解释高响应，且无可见编辑痕迹，局部编辑的判断仍存疑。因此，局部编辑的判断为 Uncertain，但整体 Fake 判定不受影响。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-04cb1393cc", "E-aecf59fad5", "E-abb78762e8"], "synthesis": "PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑检测方面，trufor 和 pim 均在红熊猫背部区域返回高响应，但原图中该区域为自然毛发和岩石，无具体结构能解释高响应，因此局部编辑的判断为 Uncertain。整体 Fake 判定不受局部编辑影响。", "report": "PROBE 工具检测到整图 AI 生成嫌疑显著增强，支持整体 Fake 判定。局部编辑检测在红熊猫背部区域返回高响应，但原图中该区域为自然毛发和岩石，无具体结构能解释高响应，因此局部编辑的判断为 Uncertain。"}
</verdict>
```

### 5. eb_gen_024_cat__edited

- truth: Fake/Tampered
- §14.138: Fake/Tampered order=probe>trufor>pim turns=6 evchk=pass
- §14.139: Fake/Tampered order=probe>trufor>pim turns=6 evchk=pass
- suspicious_regions (§14.138): [{"bbox": [17, 0, 973, 670], "scope": "local_candidate", "reason": "TruFor 响应 0.798（区域响应明显），同区可靠性 0.435（中等），虽未达强候选（strong_candidate=false），但结合原图猫毛发边缘不自然、背景图案均匀、整体画面AI痕迹，支持局部编辑。PIM 已测但无同区支持，不影响结论。", "evidence": ["E-1193a6a5c6"]}]
- suspicious_regions (§14.139): [{"bbox": [17, 0, 973, 670], "scope": "local_candidate", "reason": "TruFor 响应 0.798（区域响应明显），同区可靠性 0.435（中等），虽未达强候选（strong_candidate=false），但结合原图猫毛发边缘不自然、背景图案均匀、整体画面AI痕迹，支持局部编辑。PIM 已测但无同区支持，不影响结论。", "evidence": ["E-1193a6a5c6"]}]
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      17,
      0,
      973,
      670
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-1193a6a5c6",
        "bbox_normalized_1000": [
          17,
          0,
          973,
          670
        ],
        "mean_response": 0.79845,
        "high_response_pixels": 295587
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c2",
    "bbox_normalized_1000": [
      68,
      513,
      777,
      1000
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-1193a6a5c6",
        "bbox_normalized_1000": [
          68,
          513,
          777,
          1000
        ],
        "mean_response": 0.78848,
        "high_response_pixels": 179298
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c3",
    "bbox_normalized_1000": [
      333,
      464,
      516,
      676
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-1193a6a5c6",
        "bbox_normalized_1000": [
          333,
          464,
          516,
          676
        ],
        "mean_response": 0.762738,
        "high_response_pixels": 26275
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass",
  "findings": []
}
```
- 最终 MLLM 输出 (§14.139)：
```text
<reasoning>
PROBE 原始分数 0.8938（高档）已明确支持整图 AI 生成，足以判定总体 Fake。局部编辑方面，TruFor 的 c1 候选区域（[17, 0, 973, 670]）响应 0.798（区域响应明显），同区可靠性 0.435（中等），虽未达强候选标准（strong_candidate=false，strength_basis="区域响应达到强档要求，同区可靠性未达到强档要求"），但结合原图中猫的毛发边缘不自然、背景图案均匀、整体画面AI痕迹，该区域仍支持局部 Tampered。PIM 已测量（E-8aad6de6aa），但其高响应区域 [490, 245, 983, 990] 与 TruFor c1 无重叠，且 PIM 无可靠性图，无法确认其是否支持局部编辑。因此，局部 Tampered 仍成立，且总体 Fake 与局部 Tampered 一致。已测量工具为 trufor（E-1193a6a5c6）和 pim（E-8aad6de6aa），无遗漏。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [17, 0, 973, 670], "reason": "TruFor 响应 0.798（区域响应明显），同区可靠性 0.435（中等），虽未达强候选（strong_candidate=false），但结合原图猫毛发边缘不自然、背景图案均匀、整体画面AI痕迹，支持局部编辑。PIM 已测但无同区支持，不影响结论。", "evidence": ["E-1193a6a5c6"]}], "certainty": "High", "primary_evidence": ["E-048416eefb", "E-1193a6a5c6"], "synthesis": "整图PROBE高分（0.8938）支持Fake，局部TruFor c1候选（[17,0,973,670]）响应0.798（区域响应明显）支持局部Tampered，PIM已测但无同区支持，不影响结论。", "report": "整图AI生成，局部编辑支持，总体Fake。"}
</verdict>
```

### 6. eb_gen_026_bird__edited

- truth: Fake/Tampered
- §14.138: Fake/Tampered order=probe>trufor turns=5 evchk=pass
- §14.139: Fake/Tampered order=probe>trufor turns=5 evchk=pass
- suspicious_regions (§14.138): [{"bbox": [63, 0, 1000, 823], "scope": "local_candidate", "reason": "TruFor c1候选响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis=\"区域响应未达到强档要求，同区可靠性未达到强档要求\"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。", "evidence": ["E-faf20b8e0c"]}]
- suspicious_regions (§14.139): [{"bbox": [63, 0, 1000, 823], "scope": "local_candidate", "reason": "TruFor c1候选响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis=\"区域响应未达到强档要求，同区可靠性未达到强档要求\"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。", "evidence": ["E-faf20b8e0c"]}]
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      63,
      0,
      1000,
      823
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-faf20b8e0c",
        "bbox_normalized_1000": [
          63,
          0,
          1000,
          823
        ],
        "mean_response": 0.743842,
        "high_response_pixels": 351408
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c2",
    "bbox_normalized_1000": [
      944,
      854,
      1000,
      991
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-faf20b8e0c",
        "bbox_normalized_1000": [
          944,
          854,
          1000,
          991
        ],
        "mean_response": 0.814541,
        "high_response_pixels": 6616
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c3",
    "bbox_normalized_1000": [
      97,
      312,
      183,
      394
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-faf20b8e0c",
        "bbox_normalized_1000": [
          97,
          312,
          183,
          394
        ],
        "mean_response": 0.524494,
        "high_response_pixels": 3242
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass",
  "findings": []
}
```
- 最终 MLLM 输出 (§14.139)：
```text
<planning>
Suspected Region: [63, 0, 1000, 823]（TruFor c1候选区域）
Visual Observation: 该区域为图像主体，包含一只黄色鸟类在珊瑚礁中飞行。鸟的形态与周围珊瑚纹理不协调，翅膀和尾羽过于平滑、边缘模糊，与真实生物在水下环境中的细节纹理不符。图像右下角有“Imagen”水印。
Suspected Anomalies: 鸟的形态不符合真实鸟类在水下环境中的表现，其翅膀和尾羽的结构过于理想化，缺乏真实生物的细节。图像中存在“Imagen”水印，暗示AI生成的可能性。整体画面色彩饱和度高，光影效果过于均匀，缺乏真实水下摄影的自然渐变和噪点。
Tool Target & Hypothesis: 评估TruFor c1候选（[63, 0, 1000, 823]）是否支持局部Tampered。该候选响应0.744（区域响应中等），同区可靠性0.414（中等）。原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征。该候选响应区域与原图内容一致，且无具体自然结构（如水印、边框、文字）能解释其位置和形状，因此支持局部Tampered。
</planning>
<reasoning>
TruFor c1候选（[63, 0, 1000, 823]）响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis="区域响应未达到强档要求，同区可靠性未达到强档要求"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构（如水印、边框、文字）能解释其位置和形状，因此足以支持局部Tampered。PIM未调用，但TruFor已提供足够局部证据支持Tampered，无需再调用PIM。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [63, 0, 1000, 823], "reason": "TruFor c1候选响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis=\"区域响应未达到强档要求，同区可靠性未达到强档要求\"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。", "evidence": ["E-faf20b8e0c"]}], "certainty": "High", "primary_evidence": ["E-3a5673b636", "E-faf20b8e0c"], "synthesis": "图像整体为AI生成，PROBE工具返回0.9841的高分（[0.8,1.0]档），显著增强整图AI生成嫌疑，足以支持Fake结论。局部编辑检测中，TruFor c1候选（[63, 0, 1000, 823]）响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis=\"区域响应未达到强档要求，同区可靠性未达到强档要求\"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。PIM未调用，但TruFor已提供足够局部证据支持Tampered，无需再调用PIM。", "report": "图像整体为AI生成，存在明显不自然的生物形态和水印，PROBE工具高分支持Fake结论，局部编辑检测中TruFor c1候选支持Tampered，无具体自然结构能解释其位置和形状。"}
</verdict>
```

### 7. eb_gen_026_bird__original

- truth: Fake/Not tampered
- §14.138: Fake/Not tampered order=probe>trufor>pim turns=7 evchk=pass
- §14.139: Fake/Not tampered order=probe>trufor>pim turns=7 evchk=pass
- suspicious_regions (§14.138): []
- suspicious_regions (§14.139): []
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      731,
      114,
      983,
      593
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-88988c98bc",
        "bbox_normalized_1000": [
          731,
          114,
          983,
          593
        ],
        "mean_response": 0.680705,
        "high_response_pixels": 57285
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c2",
    "bbox_normalized_1000": [
      945,
      854,
      1000,
      991
    ],
    "sources": [
      "pim",
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-88988c98bc",
        "bbox_normalized_1000": [
          946,
          854,
          1000,
          990
        ],
        "mean_response": 0.888823,
        "high_response_pixels": 6108
      },
      "pim": {
        "evidence_id": "E-8f35ff150c",
        "bbox_normalized_1000": [
          945,
          855,
          992,
          991
        ],
        "mean_response": 0.817549,
        "high_response_pixels": 5548
      }
    },
    "overlap": {
      "bbox_normalized_1000": [
        946,
        855,
        992,
        990
      ],
      "area_fraction": 0.005112,
      "high_response_pixels": 5360,
      "mask_iou": 0.851334,
      "overlap_fraction_of_trufor": 0.877538,
      "overlap_fraction_of_pim": 0.966114,
      "trufor_reliability_mean": 0.647482,
      "trufor_reliability_source": "trufor"
    },
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c3",
    "bbox_normalized_1000": [
      298,
      440,
      315,
      453
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-88988c98bc",
        "bbox_normalized_1000": [
          298,
          440,
          315,
          453
        ],
        "mean_response": 0.577449,
        "high_response_pixels": 156
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c4",
    "bbox_normalized_1000": [
      429,
      306,
      575,
      475
    ],
    "sources": [
      "pim"
    ],
    "per_source": {
      "pim": {
        "evidence_id": "E-8f35ff150c",
        "bbox_normalized_1000": [
          429,
          306,
          575,
          475
        ],
        "mean_response": 0.677007,
        "high_response_pixels": 9893
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass",
  "findings": []
}
```
- 最终 MLLM 输出 (§14.139)：
```text
<reasoning>
PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且局部编辑问题未测时应写 Uncertain，但当前局部证据不足以支持局部 Tampered，因此整体 verdict 为 Fake，局部_manipulation 为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "synthesis": "PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。", "report": "PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。"}
</verdict>
```

### 8. columbia__canong3_kodakdcs330_sub_13__edited

- truth: Fake/Tampered
- §14.138: Fake/Tampered order=probe>trufor>pim turns=4 evchk=pass
- §14.139: Fake/Tampered order=probe>trufor>pim turns=4 evchk=pass
- suspicious_regions (§14.138): [{"bbox": [0, 321, 873, 996], "scope": "local_candidate", "reason": "图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}]
- suspicious_regions (§14.139): [{"bbox": [0, 321, 873, 996], "scope": "local_candidate", "reason": "图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}]
- 候选归属 (§14.139)：
```json
[
  {
    "candidate_id": "c1",
    "bbox_normalized_1000": [
      0,
      321,
      875,
      1000
    ],
    "sources": [
      "pim",
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-63ef6027cc",
        "bbox_normalized_1000": [
          0,
          321,
          873,
          996
        ],
        "mean_response": 0.94556,
        "high_response_pixels": 217558
      },
      "pim": {
        "evidence_id": "E-a02a6b61d9",
        "bbox_normalized_1000": [
          0,
          330,
          875,
          1000
        ],
        "mean_response": 0.926516,
        "high_response_pixels": 202100
      }
    },
    "overlap": {
      "bbox_normalized_1000": [
        0,
        330,
        873,
        996
      ],
      "area_fraction": 0.456305,
      "high_response_pixels": 196200,
      "mask_iou": 0.878017,
      "overlap_fraction_of_trufor": 0.901828,
      "overlap_fraction_of_pim": 0.970807,
      "trufor_reliability_mean": 0.920288,
      "trufor_reliability_source": "trufor"
    },
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c2",
    "bbox_normalized_1000": [
      0,
      91,
      55,
      149
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-63ef6027cc",
        "bbox_normalized_1000": [
          0,
          91,
          55,
          149
        ],
        "mean_response": 0.560587,
        "high_response_pixels": 724
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  },
  {
    "candidate_id": "c3",
    "bbox_normalized_1000": [
      0,
      242,
      33,
      250
    ],
    "sources": [
      "trufor"
    ],
    "per_source": {
      "trufor": {
        "evidence_id": "E-63ef6027cc",
        "bbox_normalized_1000": [
          0,
          242,
          33,
          250
        ],
        "mean_response": 0.525779,
        "high_response_pixels": 84
      }
    },
    "overlap": null,
    "token_source": "trufor_expert"
  },
  {
    "candidate_id": "c4",
    "bbox_normalized_1000": [
      9,
      178,
      375,
      263
    ],
    "sources": [
      "pim"
    ],
    "per_source": {
      "pim": {
        "evidence_id": "E-a02a6b61d9",
        "bbox_normalized_1000": [
          9,
          178,
          375,
          263
        ],
        "mean_response": 0.661764,
        "high_response_pixels": 8320
      }
    },
    "overlap": null,
    "token_source": "pim_expert"
  }
]
```
- 结构化引用检查：
```json
{
  "status": "pass",
  "findings": []
}
```
- 最终 MLLM 输出 (§14.139)：
```text
<reasoning>
PROBE 工具返回的原始分数为 6.3e-05，位于 [0.0, 0.2) 区间，显著减弱了整图 AI 生成的嫌疑，但并未单独建立整体为 Real 的结论，也未排除局部编辑的可能性。图像中存在明显的拼接痕迹和不自然的过渡，这与 PROBE 的低分结果一致，但不能排除局部编辑的可能性。TruFor 工具返回的局部篡改检测分数为 0.9994，属于“图级异常信号很强”，其主要候选 c1 在 [0, 321, 873, 996] 区域显示为高响应（0.946）和高可靠性（0.924），这表明该区域存在局部编辑的嫌疑。PIM 工具返回的局部异常热图在 [0, 330, 875, 1000] 区域显示为高响应（0.927），与 TruFor 的响应区域高度重叠（mask IoU 0.878），这进一步支持了局部编辑的嫌疑。PIM 的响应区域与 TruFor 的响应区域在原图中显示为显示器与植物的交界处，存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，这与专家的高响应结果一致。因此，可以判断图像存在局部编辑，且整体为 AI 生成的可能性较低，但局部编辑的可能性较高。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 321, 873, 996], "reason": "图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}], "certainty": "High", "primary_evidence": ["E-63ef6027cc", "E-a02a6b61d9"], "synthesis": "图像整体为 AI 生成的可能性较低，但局部编辑的可能性较高。图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。PROBE 的低分结果表明图像整体为真实拍摄的可能性较高，但局部编辑的可能性不能排除。因此，可以判断图像为 Fake，且存在局部编辑。", "report": "图像整体为真实拍摄的可能性较高，但局部编辑的可能性较高。图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。因此，可以判断图像为 Fake，且存在局部编辑。"}
</verdict>
```

## §14.138 真实 trace 回放验证
```json
{
  "baseline_summary": {
    "n": 60,
    "truth_source": "sft_data/deep_review_delivery_14138_20261215/samples_60.json",
    "truth_sample_count": 60,
    "truth_label_counts": {
      "Fake": 36,
      "Real": 24
    },
    "truth_local_counts": {
      "Not tampered": 42,
      "Tampered": 18
    },
    "samples_with_structured_findings": [
      "eb_gen_016_letter_style_real__original"
    ],
    "samples_with_text_findings": [],
    "suspicious_region_samples": [
      "mnw__Real__DIV2K_valid_HR__0857__q95",
      "columbia__canonxt_kodakdcs330_sub_19__edited",
      "columbia__canonxt_kodakdcs330_sub_11__edited",
      "columbia__canong3_kodakdcs330_sub_18__edited",
      "columbia__canong3_kodakdcs330_sub_04__edited",
      "columbia__canong3_kodakdcs330_sub_13__edited",
      "eb_gen_026_bird__edited",
      "eb_gen_016_letter_style_real__original",
      "eb_gen_016_letter_style_real__edited",
      "eb_gen_024_cat__edited"
    ]
  },
  "all_mutations_passed": true,
  "mutations": [
    {
      "name": "016_original_baseline",
      "passed": true,
      "expected_codes": [
        "text_structured_same_region_conflict"
      ],
      "actual_codes": [
        "text_structured_same_region_conflict"
      ]
    },
    {
      "name": "016_remove_pim_id_legal_single",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "016_separate_regions_legal",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "016_corrected_positive_dual_legal",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "024_edited_baseline_legal",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "024_edited_add_wrong_pim_id",
      "passed": true,
      "expected_codes": [
        "evidence_candidate_mismatch"
      ],
      "actual_codes": [
        "evidence_candidate_mismatch"
      ]
    },
    {
      "name": "44747_edited_legal_true_dual",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "026_edited_baseline_single_expert_legal",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "columbia13_baseline_true_dual_legal",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "baseline_no_region_mnw_9",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "baseline_no_region_mnw_10",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    },
    {
      "name": "baseline_no_region_eb_gen_026_bird_11",
      "passed": true,
      "expected_codes": [],
      "actual_codes": []
    }
  ]
}
```

- 全 60 图基线回放只在 016 original 触发 `text_structured_same_region_conflict`；合法独立区域、明确否定同区、真实双专家同区支持、单专家 Tampered 支持均未误伤；反事实跨区 PIM id 注入被 `evidence_candidate_mismatch` 捕获。
