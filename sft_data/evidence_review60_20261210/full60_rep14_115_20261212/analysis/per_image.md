# Per-image comparison (60)

| sample | truth | A | C | C path | C calls | A IoU | C IoU | best cand IoU | miss |
|---|---|---|---|---|---:|---:|---:|---:|---|
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | probe | 1 | — | — | — | — |
| `genimage__ADM__161_adm_85__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `genimage__Wukong__425_wukong_image188__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe→trufor | 2 | — | — | — | — |
| `genimage__SD14__977_sdv4_00143__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe | 1 | — | — | — | — |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | probe | 1 | — | — | — | — |
| `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real/Not tampered | Real/Uncertain | Real/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe | 1 | — | — | — | — |
| `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | probe | 1 | — | — | — | — |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Uncertain/Uncertain | Fake/Uncertain | probe | 1 | — | — | — | — |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe | 1 | — | — | — | — |
| `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Fake/Tampered | Real/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `mnw__Real__DIV2K_valid_HR__0814__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe | 1 | — | — | — | — |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Fake/Tampered | Real/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe | 1 | — | — | — | — |
| `mnw__Real__DIV2K_valid_HR__0808__q95` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `autosplice__44747__authentic` | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe | 1 | 0.8053 | 0.0 | — | not_called |
| `autosplice__41587__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe→trufor | 2 | — | — | — | — |
| `autosplice__41587__edited` | Fake/Tampered | Real/Uncertain | Fake/Tampered | probe→trufor | 2 | 0.6601 | 0.6601 | 0.6601 | adopted |
| `autosplice__67476__authentic` | Real/Not tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe→trufor | 2 | 0.8449 | 0.1678 | 0.1678 | localized_but_weak |
| `autosplice__63067__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | 2 | 0.0 | 0.0 | 0.0484 | expert_not_localized |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain | Real/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | probe | 1 | 0.0 | 0.0 | — | not_called |
| `autosplice__55762__authentic` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered | probe→trufor | 2 | 0.0 | 0.0409 | 0.0409 | adopted |
| `columbia__canonxt_kodakdcs330_sub_19__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | pim | 1 | 0.9917 | 0.9829 | 0.9829 | adopted |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real/Not tampered | Real/Not tampered | Uncertain/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | trufor→probe | 2 | 0.9566 | 0.9566 | 0.9566 | adopted |
| `columbia__canong3_kodakdcs330_sub_18__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Fake/Tampered | Fake/Tampered | Real/Tampered | probe→trufor | 2 | 0.9825 | 0.9825 | 0.9825 | adopted |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Not tampered | Real/Uncertain | Real/Uncertain | probe | 1 | — | — | — | — |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | pim→probe→trufor | 3 | 0.9808 | 0.9785 | 0.9785 | localized_strong_not_adopted |
| `columbia__canong3_kodakdcs330_sub_13__authentic` | Real/Not tampered | Real/Not tampered | Real/Uncertain | probe | 1 | — | — | — | — |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe→trufor | 2 | 0.9843 | 0.9843 | 0.9843 | adopted |
| `columbia__canong3_canonxt_sub_15__authentic` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Not tampered | Real/Uncertain | probe→trufor | 2 | 0.0 | 0.0 | 0.358 | localized_but_weak |
| `eb_gen_045_letter_style_outdoor__original` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | 2 | 0.0 | 0.0 | 0.2748 | localized_but_weak |
| `eb_gen_081_ostrich__original` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe→trufor | 2 | 0.5764 | 0.5764 | 0.5764 | adopted |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe→trufor | 2 | 0.57 | 0.57 | 0.57 | adopted |
| `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | probe→trufor | 2 | 0.1415 | 0.1415 | 0.1415 | adopted |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe→trufor | 2 | — | — | 0.0 | — |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | probe→trufor | 2 | 0.0 | 0.0 | 0.6443 | localized_but_weak |
| `eb_gen_110_gecko__original` | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | probe→trufor | 2 | — | — | 0.0 | — |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | probe | 1 | 0.0 | 0.0 | — | not_called |
