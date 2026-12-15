# §14.138 PIM 调用前后判断变化与实际贡献

```json
{
  "pim_samples": 9,
  "pre_to_post_changed": 5,
  "pre_to_post_unchanged": 4
}
```

| sample | truth local | pre local | post local | final | change | requested high px | same-region merged | independent |
|---|---|---|---|---|---|---:|---|---|
| mnw__Real__DIV2K_valid_HR__0814__q95 | Not tampered | Not tampered | Not tampered | Real/Not tampered | unchanged | None | [] | c4,c5 |
| mnw__Real__DIV2K_valid_HR__0808__q95 | Not tampered | Not tampered | Not tampered | Real/Not tampered | unchanged | None | [] | c4 |
| autosplice__44747__edited | Tampered | Uncertain | Uncertain | Fake/Uncertain | unchanged | 2225 | [{"candidate_id": "c1", "mask_iou": 0.897541, "sources": ["pim", "trufor"]}] |  |
| columbia__canong3_kodakdcs330_sub_13__edited | Tampered | None | Tampered | Fake/Tampered | changed | 201565 | [{"candidate_id": "c1", "mask_iou": 0.878017, "sources": ["pim", "trufor"]}] | c4 |
| eb_gen_045_letter_style_outdoor__edited | Tampered | Uncertain | Not tampered | Fake/Not tampered | changed | 6729 | [{"candidate_id": "c2", "mask_iou": 0.684489, "sources": ["pim", "trufor"]}] |  |
| eb_gen_026_bird__original | Not tampered | Tampered | Not tampered | Fake/Not tampered | changed | None | [{"candidate_id": "c2", "mask_iou": 0.851334, "sources": ["pim", "trufor"]}] | c4 |
| eb_gen_016_letter_style_real__original | Not tampered | None | Tampered | Fake/Tampered | changed | 3169 | [{"candidate_id": "c1", "mask_iou": 0.508882, "sources": ["pim", "trufor"]}] | c4,c5 |
| eb_gen_024_cat__original | Not tampered | Not tampered | Not tampered | Fake/Not tampered | unchanged | None | [{"candidate_id": "c2", "mask_iou": 0.52811, "sources": ["pim", "trufor"]}] |  |
| eb_gen_024_cat__edited | Tampered | Uncertain | Tampered | Fake/Tampered | changed | None | [] |  |
