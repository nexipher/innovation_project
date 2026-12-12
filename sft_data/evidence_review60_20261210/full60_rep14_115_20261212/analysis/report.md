# §14.115 C full-60 evaluation

## Aggregate (A §14.113.4 vs C §14.115)

| metric | A | C |
|---|---:|---:|
| overall correct /60 | 48 | 47 |
| abstain | 7 | 10 |
| model abstain | 7 | 10 |
| timeout | 0 | 0 |
| inference failed | 0 | 0 |
| format failure | 0 | 0 |
| real correct /24 | 18 | 18 |
| real FP | 3 | 1 |
| fake detected /36 | 30 | 29 |
| local Tampered /18 | 10 | 9 |
| local Not /18 | 3 | 2 |
| local abstain /18 | 5 | 7 |
| local FP /42 | 4 | 0 |
| IoU | 0.4719 | 0.3912 |
| calls | 132 | 106 |
| turns | 309 | 245 |
| local coverage /60 | 60 | 46 |
| coverage edited /18 | 18 | 15 |
| coverage unedited /42 | 42 | 31 |
| PIM calls | 13 | 2 |
| PIM first | 0 | 2 |
| PIM review | 13 | 0 |
| local T / overall non-Fake | 1 | 3 |
| elapsed s | 8037.9 | 3788.3 |

## 16 representative vs other 44

| metric | A 16 | C 16 | A 44 | C 44 |
|---|---:|---:|---:|---:|
| overall correct | 13 | 15 | 35 | 32 |
| abstain | 2 | 1 | 5 | 9 |
| real correct | 2 | 3 | 16 | 15 |
| real FP | 1 | 0 | 2 | 1 |
| fake detected | 11 | 12 | 19 | 17 |
| local Tampered | 4 | 3 | 6 | 6 |
| local abstain | 2 | 5 | 3 | 2 |
| local FP | 3 | 0 | 1 | 0 |
| IoU | 0.4015 | 0.2202 | 0.5282 | 0.528 |
| calls | 38 | 26 | 94 | 80 |
| elapsed s | 2418.4 | 931.3 | 5619.5 | 2857.0 |
| local coverage | 16 | 11 | 44 | 35 |
| PIM calls | 6 | 1 | 7 | 1 |

## Old §14.115 C 16 vs new full-60 16 subset

| metric | old C16 | new C16 |
|---|---:|---:|
| overall correct | 15 | 15 |
| abstain | 1 | 1 |
| real correct | 3 | 3 |
| real FP | 0 | 0 |
| fake detected | 12 | 12 |
| local Tampered | 3 | 3 |
| local abstain | 4 | 5 |
| local FP | 0 | 0 |
| IoU | 0.2085 | 0.2202 |
| calls | 26 | 26 |
| turns | 61 | 61 |
| elapsed s | 992.4 | 931.3 |
| local coverage | 11 | 11 |
| PIM calls | 1 | 1 |

| new-vs-old sample | truth | old | new |
|---|---|---|---|
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain |

## Changed images

| sample | truth | A | C | C path | C calls | C miss |
|---|---|---|---|---|---:|---|
| `genimage__SD14__977_sdv4_00143__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe | 1 | — |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | probe→trufor | 2 | — |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | probe | 1 | — |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe | 1 | — |
| `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | probe→trufor | 2 | — |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Uncertain/Uncertain | Fake/Uncertain | probe | 1 | — |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe | 1 | — |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe→trufor | 2 | — |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Fake/Tampered | Real/Uncertain | probe→trufor | 2 | — |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | probe→trufor | 2 | — |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe | 1 | — |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Fake/Tampered | Real/Not tampered | probe→trufor | 2 | — |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe | 1 | not_called |
| `autosplice__41587__edited` | Fake/Tampered | Real/Uncertain | Fake/Tampered | probe→trufor | 2 | adopted |
| `autosplice__67476__authentic` | Real/Not tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | 2 | — |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe→trufor | 2 | localized_but_weak |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | 2 | expert_not_localized |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain | Real/Uncertain | probe→trufor | 2 | — |
| `autosplice__55762__authentic` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered | probe→trufor | 2 | adopted |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | pim | 1 | adopted |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Real/Not tampered | Uncertain/Not tampered | probe→trufor | 2 | — |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | trufor→probe | 2 | adopted |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Fake/Tampered | Fake/Tampered | Real/Tampered | probe→trufor | 2 | adopted |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | pim→probe→trufor | 3 | localized_strong_not_adopted |
| `columbia__canong3_kodakdcs330_sub_13__authentic` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe | 1 | — |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | localized_but_weak |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | 2 | localized_but_weak |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | probe→trufor | 2 | — |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | probe→trufor | 2 | adopted |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | probe→trufor | 2 | localized_but_weak |

## Edited-image miss types

| type | count | samples |
|---|---:|---|
| adopted | 9 | autosplice__41587__edited, autosplice__55762__edited, columbia__canonxt_kodakdcs330_sub_19__edited, columbia__canonxt_kodakdcs330_sub_11__edited, columbia__canong3_kodakdcs330_sub_18__edited, columbia__canong3_kodakdcs330_sub_13__edited, eb_gen_081_ostrich__edited, eb_gen_026_bird__edited, eb_gen_016_letter_style_real__edited |
| expert_not_localized | 1 | autosplice__63067__edited |
| localized_but_weak | 4 | autosplice__67476__edited, columbia__canong3_canonxt_sub_15__edited, eb_gen_045_letter_style_outdoor__edited, eb_gen_024_cat__edited |
| localized_strong_not_adopted | 1 | columbia__canong3_kodakdcs330_sub_04__edited |
| not_called | 3 | autosplice__44747__edited, autosplice__51724__edited, eb_gen_110_gecko__edited |

## PIM review cases

| sample | order | before | after | PIM candidate | PIM peak/frac | final IoU |
|---|---|---|---|---|---|---:|

## PIM first cases

| sample | order | final | PIM candidate | TruFor candidate | final IoU |
|---|---|---|---|---|---:|
| `columbia__canonxt_kodakdcs330_sub_19__edited` | pim | Fake/Tampered | {"iou": 0.9829, "bbox": [454, 711, 766, 1000], "mean_response": 0.963823, "reliability": null, "candidate_id": "c1"} | null | 0.9829 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | pim→probe→trufor | Uncertain/Uncertain | {"iou": 0.9785, "bbox": [0, 0, 620, 539], "mean_response": 0.952931, "reliability": null, "candidate_id": "c1"} | {"iou": 0.9785, "bbox": [0, 0, 620, 539], "mean_response": 0.989166, "reliability": 0.922708, "candidate_id": "c1"} | 0.9785 |

## Local-T / overall-non-Fake checks

| sample | final | conflict | check turns |
|---|---|---|---|
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Uncertain/Tampered | True | turn=2 after=called tool=probe; turn=4 after=concluded_without_new_measurement tool=None |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Real/Tampered | True | turn=3 after=concluded_without_new_measurement tool=None |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Uncertain/Uncertain | False | turn=2 after=called tool=probe |
| `eb_gen_016_letter_style_real__edited` | Uncertain/Tampered | True | turn=4 after=concluded_without_new_measurement tool=None |

## Errors / abstention

| sample | verdict/local | timeout | failed | format | model abstain |
|---|---|---|---|---|---|
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Uncertain/Uncertain | False | False | False | True |
| `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | Uncertain/Uncertain | False | False | False | True |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Uncertain/Uncertain | False | False | False | True |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Uncertain/Uncertain | False | False | False | True |
| `autosplice__44747__authentic` | Uncertain/Uncertain | False | False | False | True |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Uncertain/Not tampered | False | False | False | True |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Uncertain/Tampered | False | False | False | True |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Uncertain/Uncertain | False | False | False | True |
| `eb_gen_016_letter_style_real__original` | Uncertain/Uncertain | False | False | False | True |
| `eb_gen_016_letter_style_real__edited` | Uncertain/Tampered | False | False | False | True |

## Full per-image comparison

See `per_image.md` / `per_image.csv`; edited-image details are in `edited_cases.md`, PIM reviews in `pim_review.md`, and conflicts in `conflicts.md`.
