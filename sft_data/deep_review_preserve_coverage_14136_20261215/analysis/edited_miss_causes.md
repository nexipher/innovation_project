# §14.136 18 张编辑图漏检归因（离线掩码核对）

分类：1 未调用局部专家；2 已调用但候选未命中真实编辑区（bbox/pixel IoU<0.1）；3 候选命中但响应/可靠性不足；4 候选命中且强但模型未采纳；5 原先 Tampered 经复核无新增证据降级；6 其他格式/预算/控制器；local_correct_tampered 为正确检出。主因优先级 5>1>4>3>2>6；multi_flags 记录多重原因；掩码只用于离线分析，不进入模型输入。

## A_14_130

```json
{
  "edited_total": 18,
  "local_correct": 9,
  "local_miss": 9,
  "primary_cause_counts_misses": {
    "4_strong_candidate_hit_not_adopted": 2,
    "2_expert_called_no_candidate_hit": 3,
    "3_candidate_hit_weak_response_or_reliability": 3,
    "5_review_downgrade_without_new_evidence": 1
  },
  "multi_flag_counts_misses": {
    "candidate_hit": 6,
    "strong_hit": 2,
    "strong_hit_not_adopted": 2,
    "called_no_hit": 3,
    "hit_weak_evidence": 4,
    "review_downgrade_without_new_evidence": 1,
    "format_or_validation_event": 1
  },
  "local_tools_called_misses": 9,
  "no_local_tools_called_misses": 0,
  "candidate_hit_misses": 6,
  "strong_hit_misses": 2,
  "downgrade_without_new_evidence_misses": 1
}
```

## B_14_135

```json
{
  "edited_total": 18,
  "local_correct": 3,
  "local_miss": 15,
  "primary_cause_counts_misses": {
    "1_no_local_expert_called": 11,
    "3_candidate_hit_weak_response_or_reliability": 2,
    "5_review_downgrade_without_new_evidence": 2
  },
  "multi_flag_counts_misses": {
    "no_local_expert_called": 12,
    "candidate_hit": 3,
    "hit_weak_evidence": 3,
    "review_downgrade_without_new_evidence": 2,
    "format_or_validation_event": 1
  },
  "local_tools_called_misses": 3,
  "no_local_tools_called_misses": 12,
  "candidate_hit_misses": 3,
  "strong_hit_misses": 0,
  "downgrade_without_new_evidence_misses": 2
}
```

## C_14_136

```json
{
  "edited_total": 18,
  "local_correct": 10,
  "local_miss": 8,
  "primary_cause_counts_misses": {
    "4_strong_candidate_hit_not_adopted": 2,
    "2_expert_called_no_candidate_hit": 3,
    "3_candidate_hit_weak_response_or_reliability": 3
  },
  "multi_flag_counts_misses": {
    "candidate_hit": 5,
    "strong_hit": 2,
    "strong_hit_not_adopted": 2,
    "called_no_hit": 3,
    "hit_weak_evidence": 3
  },
  "local_tools_called_misses": 8,
  "no_local_tools_called_misses": 0,
  "candidate_hit_misses": 5,
  "strong_hit_misses": 2,
  "downgrade_without_new_evidence_misses": 0
}
```

## C 逐样本（18 编辑图）

| sample | verdict/local | order | local_tools | cands | hits | strong_hit | best bbox/pixel IoU | downgrade_no_new | primary | flags |
|---|---|---|---|---:|---:|---|---|---|---|---|
| autosplice__44747__edited | Fake/Not tampered | probe>trufor | trufor | 1 | 1 | True | 0.8034/0.6073 | None | 4_strong_candidate_hit_not_adopted | candidate_hit,strong_hit,strong_hit_not_adopted |
| autosplice__41587__edited | Real/Not tampered | probe>trufor | trufor | 1 | 1 | True | 0.659/0.6164 | None | 4_strong_candidate_hit_not_adopted | candidate_hit,strong_hit,strong_hit_not_adopted |
| autosplice__67476__edited | Fake/Tampered | probe>trufor | trufor | 1 | 1 | False | 0.1675/0.2473 | None | local_correct_tampered | candidate_hit,hit_weak_evidence |
| autosplice__63067__edited | Fake/Uncertain | probe>trufor | trufor | 3 | 0 | False | 0.0483/0.0655 | None | 2_expert_called_no_candidate_hit | called_no_hit |
| autosplice__51724__edited | Fake/Not tampered | probe>trufor | trufor | 3 | 0 | False | 0.0015/0.0016 | None | 2_expert_called_no_candidate_hit | called_no_hit |
| autosplice__55762__edited | Fake/Not tampered | probe>trufor | trufor | 1 | 0 | False | 0.0407/0.0423 | None | 2_expert_called_no_candidate_hit | called_no_hit |
| columbia__canonxt_kodakdcs330_sub_19__edited | Fake/Tampered | trufor | trufor | 1 | 1 | True | 0.9894/0.7693 | None | local_correct_tampered | candidate_hit,strong_hit |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake/Tampered | probe>trufor | trufor | 1 | 1 | True | 0.9571/0.7083 | None | local_correct_tampered | candidate_hit,strong_hit |
| columbia__canong3_kodakdcs330_sub_18__edited | Fake/Tampered | trufor | trufor | 3 | 1 | True | 0.9814/0.9148 | None | local_correct_tampered | candidate_hit,strong_hit |
| columbia__canong3_kodakdcs330_sub_04__edited | Fake/Tampered | probe>trufor | trufor | 2 | 1 | True | 0.9813/0.877 | None | local_correct_tampered | candidate_hit,strong_hit |
| columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | probe>trufor | trufor | 3 | 1 | True | 0.984/0.8777 | None | local_correct_tampered | candidate_hit,strong_hit |
| columbia__canong3_canonxt_sub_15__edited | Real/Not tampered | probe>trufor | trufor | 3 | 1 | False | 0.3577/0.3622 | None | 3_candidate_hit_weak_response_or_reliability | candidate_hit,hit_weak_evidence |
| eb_gen_045_letter_style_outdoor__edited | Fake/Uncertain | probe>trufor>pim | trufor,pim | 3 | 2 | False | 0.5981/0.6849 | None | 3_candidate_hit_weak_response_or_reliability | candidate_hit,hit_weak_evidence |
| eb_gen_081_ostrich__edited | Fake/Tampered | probe>trufor>pim | trufor,pim | 3 | 1 | False | 0.6498/0.6446 | None | local_correct_tampered | candidate_hit,hit_weak_evidence |
| eb_gen_026_bird__edited | Fake/Tampered | probe>trufor | trufor | 3 | 1 | False | 0.5702/0.5095 | {'from_local': 'Tampered', 'to_local': 'Uncertain', 'received_review_round_id': 0, 'new_evidence_added': False} | local_correct_tampered | candidate_hit,hit_weak_evidence,review_downgrade_without_new_evidence,format_or_validation_event |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | probe>trufor>pim | trufor,pim | 3 | 2 | False | 0.1417/0.1493 | None | local_correct_tampered | candidate_hit,hit_weak_evidence,format_or_validation_event |
| eb_gen_024_cat__edited | Fake/Tampered | probe>trufor>pim | trufor,pim | 3 | 2 | False | 0.6443/0.5904 | None | local_correct_tampered | candidate_hit,hit_weak_evidence |
| eb_gen_110_gecko__edited | Fake/Uncertain | probe>trufor | trufor | 3 | 2 | False | 0.1829/0.194 | None | 3_candidate_hit_weak_response_or_reliability | candidate_hit,hit_weak_evidence |
