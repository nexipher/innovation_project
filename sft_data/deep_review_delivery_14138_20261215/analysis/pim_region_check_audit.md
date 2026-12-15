# §14.138 PIM 请求区域响应投递审计

```json
{
  "pim_tokens": 9,
  "missing_pim_region_check": 0,
  "with_requested_region": 4,
  "with_prior_candidate_regions": 5,
  "with_independent_candidates": 5,
  "requested_zero_high_response": 0,
  "requested_same_region_support_true": 4,
  "requested_matched_candidate": 4,
  "visible_pack_has_pim_region_check": 9,
  "raw_map_verified": 4,
  "raw_map_mismatches": [],
  "samples_missing_check": []
}
```

| sample | requested_region | prior candidates | independent | raw-map verified | post requests |
|---|---|---|---|---|---|
| mnw__Real__DIV2K_valid_HR__0814__q95 | None | 3 | c4,c5 | None | False |
| mnw__Real__DIV2K_valid_HR__0808__q95 | None | 3 | c4 | None | False |
| autosplice__44747__edited | {"candidate_id": "c1", "bbox": [641, 370, 887, 544], "source": "model_bbox", "mean_response": 0.513774, "peak_response": 0.996078, "high_response_fraction": 0.527126, "high_response_pixels": 2225, "same_region_support": true, "same_region_support_basis": "same-region merged candidate (mask IoU=0.8975)"} | 0 |  | True | False |
| columbia__canong3_kodakdcs330_sub_13__edited | {"candidate_id": "c1", "bbox": [0, 321, 873, 996], "source": "model_bbox", "mean_response": 0.757078, "peak_response": 0.996078, "high_response_fraction": 0.795266, "high_response_pixels": 201565, "same_region_support": true, "same_region_support_basis": "same-region merged candidate (mask IoU=0.878)"} | 0 | c4 | True | True |
| eb_gen_045_letter_style_outdoor__edited | {"candidate_id": "c2", "bbox": [915, 865, 1000, 987], "source": "model_bbox", "mean_response": 0.578947, "peak_response": 0.992157, "high_response_fraction": 0.618759, "high_response_pixels": 6729, "same_region_support": true, "same_region_support_basis": "same-region merged candidate (mask IoU=0.6845)"} | 0 |  | True | True |
| eb_gen_026_bird__original | None | 3 | c4 | None | False |
| eb_gen_016_letter_style_real__original | {"candidate_id": "c1", "bbox": [946, 854, 1000, 991], "source": "model_bbox", "mean_response": 0.399674, "peak_response": 0.854902, "high_response_fraction": 0.40864, "high_response_pixels": 3169, "same_region_support": true, "same_region_support_basis": "same-region merged candidate (mask IoU=0.5089)"} | 0 | c4,c5 | True | True |
| eb_gen_024_cat__original | None | 3 |  | None | False |
| eb_gen_024_cat__edited | None | 3 |  | None | False |
