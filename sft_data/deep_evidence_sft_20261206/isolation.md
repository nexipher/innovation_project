# Deep evidence SFT source isolation

- candidates: 36
- 60-image source overlap: 0
- replacement: `SD14/084_sdv4_00020` → `67006`
- replacement train split: train
- replacement isolated: True

| checked set | replacement overlap |
|---|---|
| sixty_image_regression | none |
| lora_validation | none |
| coverage_contrast_holdout | none |
| deep_eval24_locked | none |
| multiregion24_locked | none |
| five_dataset_screen40 | none |
| base200_prior_eval | none |

候选源来自 sft_candidates_20261127 的 train 侧；60 图回归集按源键无交集。替换图 67006 另与已落盘的 validation/holdout 和锁定评测集逐一比对；替换图本身为 AutoSplice Authentic 真值、train split。
