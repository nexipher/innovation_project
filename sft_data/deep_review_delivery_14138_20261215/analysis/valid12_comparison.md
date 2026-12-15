# §14.138 12-sample validation

## 三组汇总

| 指标 | A §14.130 | B §14.136 | C §14.138 |
|---|---:|---:|---:|
| correct | 9 | 8 | **10** |
| abstain | 1 | 1 | **1** |
| real_fp | 1 | 2 | **0** |
| fake_detected | 7 | 7 | **7** |
| local_tampered | 2 | 3 | **2** |
| local_fp | 3 | 5 | **1** |
| local_abstain_edited | 1 | 0 | **1** |
| unedited_local_correct | 2 | 2 | **6** |
| both_correct | 3 | 4 | **7** |
| calls | 27 | 33 | **28** |
| pim_calls | 3 | 9 | **4** |
| turns | 66 | 70 | **66** |
| generated_tokens | 39811 | 40222 | **31014** |
| truncated_calls | 2 | 2 | **1** |
| format_retries | 5 | 5 | **1** |
| protocol_violations | 0 | 0 | **0** |
| elapsed_s | 1940.9 | 2062.1 | **1695.7** |

## 逐样本

| sample | truth | A | B | C | order | pim | local_closing# | evidence_check |
|---|---|---|---|---|---|---|---|---|
| mnw__Real__DIV2K_valid_HR__0879__q95 | Real/Not tampered | Real/Uncertain | Fake/Tampered | Real/Not tampered | probe>trufor | False | 0 | pass |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Not tampered | probe>trufor | False | 0 | pass |
| autosplice__44747__edited | Fake/Tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe>trufor>pim | True | 0 | pass |
| autosplice__41587__edited | Fake/Tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe>trufor | False | 0 | pass |
| eb_gen_026_bird__original | Fake/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Not tampered | probe>trufor>pim | True | 0 | pass |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Uncertain | Fake/Tampered | Fake/Tampered | probe>trufor | False | 1 | pass |
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | Fake/Tampered | probe>trufor>pim | True | 0 | pass |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe>trufor | False | 1 | pass |
| eb_gen_081_ostrich__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Not tampered | probe>trufor | False | 0 | pass |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | Fake/Not tampered | Fake/Tampered | Fake/Tampered | Uncertain/Not tampered | probe>trufor | False | 0 | pass |
| columbia__canong3_kodakdcs330_sub_04__authentic | Real/Not tampered | Fake/Tampered | Fake/Tampered | Real/Not tampered | probe>trufor | False | 0 | pass |
| mnw__Real__DIV2K_valid_HR__0808__q95 | Real/Not tampered | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe>trufor>pim | True | 0 | pass |

## summary
```json
{
  "schema": "deep_review_14138_valid12/1",
  "n": 12,
  "metrics": {
    "A_14_130": {
      "elapsed_s": 1940.9,
      "n": 12,
      "correct": 9,
      "abstain": 1,
      "real_n": 3,
      "real_fp": 1,
      "local_fp": 3,
      "unedited_local_correct": 2,
      "both_correct": 3,
      "calls": 27,
      "pim_calls": 3,
      "turns": 66,
      "generated_tokens": 39811,
      "truncated_calls": 2,
      "format_retries": 5,
      "protocol_violations": 0,
      "fake_n": 9,
      "fake_detected": 7,
      "edited_n": 5,
      "local_tampered": 2,
      "local_abstain_edited": 1
    },
    "B_14_136": {
      "elapsed_s": 2062.1,
      "n": 12,
      "correct": 8,
      "abstain": 1,
      "real_n": 3,
      "real_fp": 2,
      "local_fp": 5,
      "unedited_local_correct": 2,
      "both_correct": 4,
      "calls": 33,
      "pim_calls": 9,
      "turns": 70,
      "generated_tokens": 40222,
      "truncated_calls": 2,
      "format_retries": 5,
      "protocol_violations": 0,
      "fake_n": 9,
      "fake_detected": 7,
      "edited_n": 5,
      "local_tampered": 3,
      "local_abstain_edited": 0
    },
    "C_14_138": {
      "elapsed_s": 1695.7,
      "n": 12,
      "correct": 10,
      "abstain": 1,
      "real_n": 3,
      "real_fp": 0,
      "local_fp": 1,
      "unedited_local_correct": 6,
      "both_correct": 7,
      "calls": 28,
      "pim_calls": 4,
      "turns": 66,
      "generated_tokens": 31014,
      "truncated_calls": 1,
      "format_retries": 1,
      "protocol_violations": 0,
      "fake_n": 9,
      "fake_detected": 7,
      "edited_n": 5,
      "local_tampered": 2,
      "local_abstain_edited": 1
    }
  },
  "health": {
    "failures": 0,
    "coverage_status_counts": {
      "pass_after_correction": 10,
      "failed": 2
    },
    "halting_reason_counts": {
      "model_concluded": 11,
      "loop_protection": 1
    },
    "evidence_check_status_counts": {
      "pass": 12
    },
    "protocol_violations": 0,
    "final_label_conflicts": 0,
    "protocol_permission_mismatches": 0,
    "review_conflicts_old_style": 0
  },
  "delivery": {
    "samples_with_delivered_local_pack": 11,
    "candidate_entries_delivered": 39,
    "candidate_entries_with_all_top_fields": 39,
    "per_source_entries_delivered": 42,
    "per_source_entries_with_fields": 42,
    "missing_field_counts": {},
    "strong_flag_mismatches": []
  },
  "local_closing": {
    "arm": "C_14_138_valid12",
    "local_closing_checks_total": 2,
    "samples_with_local_closing": 2,
    "samples_with_local_closing_checks": {
      "eb_gen_016_letter_style_real__edited": 1,
      "eb_gen_026_bird__edited": 1
    },
    "samples_rechecked_after_new_evidence": [],
    "recheck_after_new_evidence_count": 0
  },
  "numeric": {
    "arm": "C_14_138_valid12",
    "stored_evidence_checks": 12,
    "stored_status_counts": {
      "pass": 12
    },
    "stored_failed": 0,
    "correction_incomplete_counts": {},
    "finding_kind_counts": {},
    "samples_with_offline_findings": 0,
    "offline_ledger_errors": 0,
    "final_text_has_legal_interval_0.6_0.8": 0,
    "false_interval_fabricated_value_samples": [],
    "final_text_has_invented_0.3_threshold": 0,
    "invented_threshold_missed_samples": []
  },
  "pim_region": {
    "pim_tokens": 4,
    "missing_pim_region_check": 0,
    "with_requested_region": 2,
    "with_prior_candidate_regions": 2,
    "with_independent_candidates": 3,
    "requested_zero_high_response": 0,
    "requested_same_region_support_true": 2,
    "requested_matched_candidate": 2,
    "visible_pack_has_pim_region_check": 4,
    "raw_map_verified": 2,
    "raw_map_mismatches": [],
    "samples_missing_check": []
  },
  "C_vs_A_changed": [
    "mnw__Real__DIV2K_valid_HR__0879__q95",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "autosplice__44747__edited",
    "eb_gen_026_bird__original",
    "eb_gen_026_bird__edited",
    "eb_gen_016_letter_style_real__original",
    "eb_gen_081_ostrich__edited",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "columbia__canong3_kodakdcs330_sub_04__authentic"
  ],
  "C_vs_B_changed": [
    "mnw__Real__DIV2K_valid_HR__0879__q95",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "autosplice__44747__edited",
    "eb_gen_026_bird__original",
    "eb_gen_016_letter_style_real__original",
    "eb_gen_081_ostrich__edited",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "columbia__canong3_kodakdcs330_sub_04__authentic"
  ]
}
```
