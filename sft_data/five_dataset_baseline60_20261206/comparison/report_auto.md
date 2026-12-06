# Five-dataset fast/deep baseline (60 images)

Rows use the fixed mainline runtime at `5278562`; each image is one independent session.  Abstain is included in the denominator and reported separately.  EditBench original/edited are both overall Fake; only their local truth differs.

## Overall

| mode | correct (incl. abstain in denom.) | abstain | real FP | calls total/mean | elapsed total/mean | one-call correct |
|---|---:|---:|---:|---:|---:|---:|
| fast | 51/60 | 3 | 4/24 | 93/1.55 | 1693.4 s/28.22 s | 32/60 |
| deep | 45/60 | 8 | 5/24 | 146/2.43 | 5542.6 s/92.38 s | 3/60 |

## Per dataset

| dataset | mode | correct | abstain | real FP | calls | elapsed | one-call correct |
|---|---|---:|---:|---:|---:|---:|---:|
| GenImage | fast | 11/12 | 1 | 0/6 | 20/1.67 | 371.1 s/30.93 s | 6/12 |
| GenImage | deep | 9/12 | 1 | 2/6 | 30/2.5 | 945.6 s/78.8 s | 0/12 |
| MNW | fast | 11/12 | 0 | 1/6 | 19/1.58 | 397.1 s/33.09 s | 6/12 |
| MNW | deep | 10/12 | 1 | 1/6 | 33/2.75 | 1761.7 s/146.81 s | 0/12 |
| AutoSplice | fast | 7/12 | 1 | 3/6 | 19/1.58 | 295.9 s/24.66 s | 5/12 |
| AutoSplice | deep | 7/12 | 3 | 1/6 | 27/2.25 | 926.2 s/77.18 s | 0/12 |
| Columbia | fast | 11/12 | 0 | 0/6 | 22/1.83 | 415.2 s/34.6 s | 5/12 |
| Columbia | deep | 9/12 | 1 | 1/6 | 24/2 | 789.4 s/65.79 s | 3/12 |
| EditBench | fast | 11/12 | 1 | — | 13/1.08 | 214.0 s/17.84 s | 10/12 |
| EditBench | deep | 10/12 | 2 | — | 32/2.67 | 1119.7 s/93.31 s | 0/12 |

## Deep local metrics

| dataset | whole correct | edited local Tampered | local FP on Not-tampered | IoU |
|---|---:|---:|---:|---:|
| GenImage | 12/12 | 0/0 | 3/12 | — (n=0) |
| MNW | 10/12 | 0/0 | 2/12 | — (n=0) |
| AutoSplice | 4/12 | 0/6 | 1/6 | 0.0 (n=6) |
| Columbia | 9/12 | 5/6 | 1/6 | 0.816 (n=6) |
| EditBench | 10/12 | 4/6 | 2/6 | 0.285 (n=6) |

## Fast one-call correct

- `genimage__Midjourney__303_midjourney_198__q95` (GenImage): Fake via probe, 39.8 s
- `genimage__ADM__161_adm_85__q95` (GenImage): Fake via probe, 49.4 s
- `genimage__Wukong__425_wukong_image188__q95` (GenImage): Fake via probe, 13.4 s
- `genimage__SD14__977_sdv4_00143__q95` (GenImage): Fake via probe, 12.8 s
- `genimage__SD15__836_sdv5_00039__q95` (GenImage): Fake via probe, 13.0 s
- `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` (GenImage): Fake via probe, 13.7 s
- `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95` (MNW): Fake via probe, 20.0 s
- `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` (MNW): Fake via probe, 19.1 s
- `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95` (MNW): Fake via probe, 23.6 s
- `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95` (MNW): Fake via probe, 16.8 s
- `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` (MNW): Fake via probe, 17.5 s
- `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` (MNW): Fake via probe, 15.2 s
- `autosplice__44747__edited` (AutoSplice): Fake via probe, 15.6 s
- `autosplice__67476__edited` (AutoSplice): Fake via probe, 14.2 s
- `autosplice__63067__edited` (AutoSplice): Fake via probe, 12.9 s
- `autosplice__51724__edited` (AutoSplice): Fake via probe, 14.2 s
- `autosplice__55762__edited` (AutoSplice): Fake via probe, 17.5 s
- `columbia__canonxt_kodakdcs330_sub_19__edited` (Columbia): Fake via pim, 17.9 s
- `columbia__canonxt_kodakdcs330_sub_11__edited` (Columbia): Fake via trufor, 19.2 s
- `columbia__canong3_kodakdcs330_sub_18__edited` (Columbia): Fake via pim, 21.4 s
- `columbia__canong3_kodakdcs330_sub_04__edited` (Columbia): Fake via pim, 17.6 s
- `columbia__canong3_kodakdcs330_sub_13__edited` (Columbia): Fake via trufor, 17.1 s
- `eb_gen_045_letter_style_outdoor__original` (EditBench): Fake via probe, 15.9 s
- `eb_gen_045_letter_style_outdoor__edited` (EditBench): Fake via probe, 18.7 s
- `eb_gen_081_ostrich__original` (EditBench): Fake via probe, 16.6 s
- `eb_gen_081_ostrich__edited` (EditBench): Fake via probe, 17.0 s
- `eb_gen_026_bird__original` (EditBench): Fake via probe, 16.5 s
- `eb_gen_026_bird__edited` (EditBench): Fake via probe, 18.9 s
- `eb_gen_024_cat__original` (EditBench): Fake via probe, 16.2 s
- `eb_gen_024_cat__edited` (EditBench): Fake via probe, 19.5 s
- `eb_gen_110_gecko__original` (EditBench): Fake via probe, 17.7 s
- `eb_gen_110_gecko__edited` (EditBench): Fake via probe, 14.6 s

## Deep local additions

- `columbia__canonxt_kodakdcs330_sub_19__edited` (Columbia): deep local Tampered, IoU 0.991713, fast Fake, deep Fake.
- `columbia__canonxt_kodakdcs330_sub_11__edited` (Columbia): deep local Tampered, IoU 0.956611, fast Fake, deep Fake.
- `columbia__canong3_kodakdcs330_sub_18__edited` (Columbia): deep local Tampered, IoU 0.982478, fast Fake, deep Fake.
- `columbia__canong3_kodakdcs330_sub_04__edited` (Columbia): deep local Tampered, IoU 0.980818, fast Fake, deep Fake.
- `columbia__canong3_kodakdcs330_sub_13__edited` (Columbia): deep local Tampered, IoU 0.984295, fast Fake, deep Fake.
- `eb_gen_045_letter_style_outdoor__edited` (EditBench): deep local Tampered, IoU 0.274779, fast Fake, deep Fake.
- `eb_gen_081_ostrich__edited` (EditBench): deep local Tampered, IoU 0.649042, fast Fake, deep Fake.
- `eb_gen_016_letter_style_real__edited` (EditBench): deep local Tampered, IoU 0.141528, fast Uncertain, deep Fake.
- `eb_gen_024_cat__edited` (EditBench): deep local Tampered, IoU 0.644257, fast Fake, deep Fake.

## Trajectories

- fast: `batch1/fast/traces/`, `batch2/fast/traces/`
- deep: `batch1/deep/traces/`, `batch2/deep/traces/`
- per-image JSON: `comparison/per_image.json`
