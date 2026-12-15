# §14.136 42 张未编辑图高响应/误报来源

启发式标签仅用于离线分组；原始模型推理/报告节选保留，不据此判定解释对错。

## A_14_130

```json
{
  "unedited_total": 42,
  "samples_with_candidates_or_fp": 40,
  "local_fp_samples": [
    "genimage__SD15__836_sdv5_00039__q95",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "columbia__canong3_kodakdcs330_sub_04__authentic",
    "eb_gen_026_bird__original"
  ],
  "strong_candidate_samples": [
    "genimage__SD15__836_sdv5_00039__q95",
    "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",
    "genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95",
    "eb_gen_081_ostrich__original",
    "eb_gen_026_bird__original",
    "eb_gen_016_letter_style_real__original",
    "eb_gen_024_cat__original"
  ],
  "pim_only_candidate_samples": [
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95",
    "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95",
    "mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "autosplice__67476__authentic",
    "eb_gen_026_bird__original"
  ],
  "heuristic_source_tag_counts": {
    "watermark_text_logo": 27,
    "natural_edge_texture": 34,
    "generation_texture_lighting": 6,
    "pim_only_candidate": 7,
    "reflection_highlight": 2
  }
}
```

## B_14_135

```json
{
  "unedited_total": 42,
  "samples_with_candidates_or_fp": 11,
  "local_fp_samples": [],
  "strong_candidate_samples": [
    "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",
    "eb_gen_016_letter_style_real__original"
  ],
  "pim_only_candidate_samples": [
    "mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95",
    "mnw__Real__DIV2K_valid_HR__0857__q95",
    "eb_gen_016_letter_style_real__original"
  ],
  "heuristic_source_tag_counts": {
    "natural_edge_texture": 9,
    "pim_only_candidate": 3,
    "watermark_text_logo": 7,
    "reflection_highlight": 1,
    "generation_texture_lighting": 1
  }
}
```

## C_14_136

```json
{
  "unedited_total": 42,
  "samples_with_candidates_or_fp": 40,
  "local_fp_samples": [
    "genimage__SD15__836_sdv5_00039__q95",
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "mnw__Real__DIV2K_valid_HR__0879__q95",
    "columbia__canong3_kodakdcs330_sub_04__authentic",
    "eb_gen_026_bird__original"
  ],
  "strong_candidate_samples": [
    "genimage__SD15__836_sdv5_00039__q95",
    "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95",
    "genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "eb_gen_081_ostrich__original",
    "eb_gen_026_bird__original",
    "eb_gen_016_letter_style_real__original",
    "eb_gen_024_cat__original"
  ],
  "pim_only_candidate_samples": [
    "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95",
    "genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95",
    "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95",
    "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95",
    "mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95",
    "mnw__Real__DIV2K_valid_HR__0879__q95",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "mnw__Real__DIV2K_valid_HR__0808__q95",
    "autosplice__67476__authentic",
    "columbia__canong3_kodakdcs330_sub_04__authentic",
    "eb_gen_026_bird__original",
    "eb_gen_016_letter_style_real__original"
  ],
  "heuristic_source_tag_counts": {
    "watermark_text_logo": 28,
    "natural_edge_texture": 35,
    "generation_texture_lighting": 6,
    "pim_only_candidate": 12,
    "reflection_highlight": 2
  }
}
```

## C 逐样本

| sample | verdict/local | order | cands | strong | strong_not_adopted | pim_only | tags |
|---|---|---|---:|---:|---:|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | Fake/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| genimage__ADM__161_adm_85__q95 | Fake/Not tampered | probe>trufor | 1 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| genimage__SD14__977_sdv4_00143__q95 | Fake/Not tampered | probe>trufor | 3 | 0 | 0 | False | natural_edge_texture |
| genimage__SD15__836_sdv5_00039__q95 | Fake/Tampered | probe>trufor | 3 | 2 | 0 | False |  |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | Fake/Tampered | probe>trufor>pim | 1 | 0 | 0 | True | watermark_text_logo,natural_edge_texture,generation_texture_lighting,pim_only_candidate |
| genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | Real/Not tampered | probe>trufor | 1 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real/Not tampered | probe>trufor | 3 | 1 | 1 | False | natural_edge_texture |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | Real/Not tampered | probe>trufor>pim | 5 | 1 | 1 | True | watermark_text_logo,natural_edge_texture,pim_only_candidate |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | Real/Not tampered | probe>trufor | 1 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95 | Fake/Uncertain | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | Fake/Tampered | probe>trufor>pim | 4 | 1 | 0 | True | watermark_text_logo,natural_edge_texture,pim_only_candidate |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | Fake/Not tampered | probe>trufor | 3 | 0 | 0 | False | natural_edge_texture,generation_texture_lighting |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 | Fake/Uncertain | probe>trufor>pim | 4 | 0 | 0 | True | watermark_text_logo,natural_edge_texture,pim_only_candidate |
| mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | Fake/Uncertain | probe>trufor>pim | 4 | 0 | 0 | True | pim_only_candidate |
| mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | Fake/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo |
| mnw__Real__DIV2K_valid_HR__0879__q95 | Fake/Tampered | probe>trufor>pim | 4 | 0 | 0 | True | watermark_text_logo,natural_edge_texture,pim_only_candidate |
| mnw__Real__DIV2K_valid_HR__0858__q95 | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | natural_edge_texture,generation_texture_lighting |
| mnw__Real__DIV2K_valid_HR__0814__q95 | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | natural_edge_texture |
| mnw__Real__DIV2K_valid_HR__0824__q95 | Real/Uncertain | probe>trufor>pim | 4 | 0 | 0 | True | watermark_text_logo,natural_edge_texture,pim_only_candidate |
| mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | natural_edge_texture,generation_texture_lighting |
| mnw__Real__DIV2K_valid_HR__0808__q95 | Real/Not tampered | probe>trufor>pim | 4 | 0 | 0 | True | reflection_highlight,natural_edge_texture,pim_only_candidate |
| autosplice__44747__authentic | Uncertain/Uncertain | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| autosplice__67476__authentic | Fake/Uncertain | probe>trufor>pim | 5 | 0 | 0 | True | natural_edge_texture,pim_only_candidate |
| autosplice__63067__authentic | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | natural_edge_texture,generation_texture_lighting |
| autosplice__51724__authentic | Uncertain/Uncertain | trufor>pim | 2 | 0 | 0 | False | watermark_text_logo,reflection_highlight,natural_edge_texture |
| autosplice__55762__authentic | Real/Not tampered | probe>trufor | 1 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| columbia__canonxt_kodakdcs330_sub_19__authentic | Real/Uncertain | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| columbia__canonxt_kodakdcs330_sub_11__authentic | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| columbia__canong3_kodakdcs330_sub_18__authentic | Real/Not tampered | probe>trufor | 1 | 0 | 0 | False | natural_edge_texture |
| columbia__canong3_kodakdcs330_sub_04__authentic | Fake/Tampered | probe>trufor>pim | 5 | 0 | 0 | True | watermark_text_logo,natural_edge_texture,pim_only_candidate |
| columbia__canong3_kodakdcs330_sub_13__authentic | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| columbia__canong3_canonxt_sub_15__authentic | Real/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
| eb_gen_045_letter_style_outdoor__original | Fake/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo |
| eb_gen_081_ostrich__original | Fake/Not tampered | probe>trufor | 2 | 1 | 1 | False | watermark_text_logo |
| eb_gen_026_bird__original | Fake/Tampered | probe>trufor>pim | 4 | 1 | 0 | True | watermark_text_logo,natural_edge_texture,pim_only_candidate |
| eb_gen_016_letter_style_real__original | Uncertain/Not tampered | probe>trufor>pim | 5 | 1 | 1 | True | watermark_text_logo,natural_edge_texture,generation_texture_lighting,pim_only_candidate |
| eb_gen_024_cat__original | Fake/Not tampered | probe>trufor | 3 | 1 | 1 | False | watermark_text_logo,natural_edge_texture |
| eb_gen_110_gecko__original | Fake/Not tampered | probe>trufor | 3 | 0 | 0 | False | watermark_text_logo,natural_edge_texture |
