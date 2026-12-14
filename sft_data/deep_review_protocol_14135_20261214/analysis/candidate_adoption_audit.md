# §14.135 强候选采纳与降级审计

独立只读 audit 字段；自然结构解释/反证是否成立不作关键词真值判断，原文保留供离线分析。

## 新旧汇总

| 指标 | §14.130 baseline（离线同规则） | §14.135 新运行 |
|---|---:|---:|
| candidate_count | 147 | 52 |
| samples_with_any_candidate | 58 | 17 |
| strong_candidate_count | 17 | 5 |
| samples_with_strong_candidate | 16 | 5 |
| strong_candidates_adopted_as_tampered | 9 | 3 |
| samples_with_strong_candidate_adopted_as_tampered | 8 | 3 |
| strong_candidate_adoption_rate_candidate_level | 0.5294 | 0.6 |
| strong_candidate_adoption_rate_sample_level | 0.5 | 0.6 |
| strong_candidates_not_adopted_final_uncertain_or_not_tampered | 8 | 2 |
| samples_with_strong_candidate_not_adopted | 8 | 2 |
| no_strong_candidate_but_final_tampered_samples | ['autosplice__67476__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95'] | [] |
| final_tampered_without_cited_strong_candidate_samples | ['autosplice__67476__edited', 'columbia__canong3_kodakdcs330_sub_04__authentic', 'eb_gen_016_letter_style_real__edited', 'eb_gen_024_cat__edited', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95'] | [] |

## 强候选未采纳的 outcome 分类（新运行）

```json
{
  "strong_not_adopted_by_outcome_class": {
    "strong_not_adopted_exclusion_basis_only": 1,
    "strong_not_adopted_specific_rule_hit": 1
  },
  "strong_not_adopted_edited_vs_unedited": {
    "Tampered": {},
    "Not tampered": {
      "strong_not_adopted_exclusion_basis_only": 1,
      "strong_not_adopted_specific_rule_hit": 1
    }
  },
  "strong_adopted_edited_vs_unedited": {
    "Tampered": 3,
    "Not tampered": 0
  }
}
```

## 旧版 baseline 强候选未采纳 outcome 分类

```json
{
  "strong_not_adopted_by_outcome_class": {
    "strong_not_adopted_other_reference": 2,
    "strong_not_adopted_specific_rule_hit": 4,
    "strong_not_adopted_exclusion_basis_only": 1,
    "strong_not_adopted_not_discussed": 1
  },
  "strong_not_adopted_edited_vs_unedited": {
    "Tampered": {
      "strong_not_adopted_exclusion_basis_only": 1,
      "strong_not_adopted_specific_rule_hit": 1,
      "strong_not_adopted_not_discussed": 1
    },
    "Not tampered": {
      "strong_not_adopted_other_reference": 2,
      "strong_not_adopted_specific_rule_hit": 3
    }
  },
  "strong_adopted_edited_vs_unedited": {
    "Tampered": 6,
    "Not tampered": 3
  }
}
```

## 复核后降级（新运行）

- LAST CHECK 复核后 Tampered 降级事件：2
- 其中无新增证据降级：2
- 最终标签一致性校验导致降级：0
- 所有轮次降级总数：2

| sample_id | review_round | review_types | from | to | new_evidence |
|---|---:|---|---|---|---|
| eb_gen_026_bird__edited | 0 | coverage_review | Fake/Tampered | Fake/Uncertain | False |
| eb_gen_016_letter_style_real__edited | 0 | local_closing | Fake/Tampered | Uncertain/Uncertain | False |

## 无新增证据时复核后的判断

{
  "total": 77,
  "maintained": 56,
  "changed": 21
}

## 候选强度复核结果

- 候选强度复核轮数：1
- 模型动作：{'rewrite_verdict': 1}
- 判断结果：{'changed': 1}

## 强候选未采纳样本

eb_gen_016_letter_style_real__original, genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95

## 强候选采纳样本

columbia__canong3_kodakdcs330_sub_04__edited, columbia__canong3_kodakdcs330_sub_18__edited, columbia__canonxt_kodakdcs330_sub_19__edited

## 无强候选仍判 Tampered 的样本

（无）

## 最终 Tampered 但无引用强候选的样本

（无）

