# 60-image autonomous deep Base: §14.84 vs current

- current run: `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_current_20261207`
- current pipeline: `d936ea96f1b71d0952356a4580160c3bf1b980b4`; old reference: `/root/autodl-tmp/innovation_project_baseline60`
- n=60; abstentions stay in the overall denominator
- main localization: §14.84 bbox-to-mask-bbox IoU; every edited image with a valid mask is in the denominator and a miss/unlocalized prediction is 0. The mask-pixel variant is shown as a sensitivity check.

## Overall

| metric | old §14.84 | current |
|---|---:|---:|
| overall correct | 45/60 | 51/60 |
| abstain | 8 | 4 |
| authentic false positive | 5/24 | 2/24 |
| edited local Tampered | 9/18 | 8/18 |
| unedited local false positive | 9/42 | 3/42 |
| IoU mask-bbox | 0.367 (n=18) | 0.344 (n=18) |
| IoU mask-pixel | 0.323 (n=18) | 0.302 (n=18) |
| expert calls | 146 (2.43) | 146 (2.43) |
| elapsed s | 5542.6 (92.38) | 5609.4 (93.49) |
| whole field == verdict | — | 60/60 |

## Per dataset

| dataset | overall old→new | abstain old→new | authentic FP old→new | local TP old→new | local FP old→new | IoU mask-bbox old→new | calls old→new | elapsed s old→new |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GenImage | 9/12 → 11/12 | 1 → 1 | 2/6 → 0/6 | — → — | 3/12 → 1/12 | — → — | 30 → 30 | 945.6 → 1046.9 |
| MNW | 10/12 → 11/12 | 1 → 0 | 1/6 → 1/6 | — → — | 2/12 → 1/12 | — → — | 33 → 32 | 1761.7 → 1413.5 |
| AutoSplice | 7/12 → 7/12 | 3 → 3 | 1/6 → 1/6 | 0/6 → 0/6 | 1/6 → 1/6 | 0.000 → 0.000 | 27 → 28 | 926.2 → 1091.5 |
| Columbia | 9/12 → 11/12 | 1 → 0 | 1/6 → 0/6 | 5/6 → 5/6 | 1/6 → 0/6 | 0.816 → 0.816 | 24 → 25 | 789.4 → 899.4 |
| EditBench | 10/12 → 11/12 | 2 → 0 | — → — | 4/6 → 3/6 | 2/6 → 0/6 | 0.285 → 0.215 | 32 → 31 | 1119.7 → 1158.1 |

## Files

- `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_current_20261207/comparison/summary.json`
- `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_current_20261207/comparison/per_image.json` (full current/old reports)
- `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_current_20261207/comparison/per_image.csv`
- current records/traces: `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_current_20261207/batch1`, `/root/autodl-tmp/innovation_project_sft_deep_evidence/sft_data/deep60_current_20261207/batch2`
