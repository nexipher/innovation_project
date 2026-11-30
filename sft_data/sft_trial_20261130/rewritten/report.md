# 24 条 SFT 小试：closing turn 改写

- 改写 7 条生成图的旧 `Not applicable` 局部标签；其余 17 条原样保留。
- 每条只替换最后一个 assistant turn（`<reasoning>` + `<verdict>`）；此前的规划/调用 turn、工具返回、附件图片和 `evidence_chain` 逐项哈希校验未变。
- 原始 `sft_data/sft_candidates_20261127/` 未被修改。

| sample | 旧局部 | 新局部 | certainty |
|---|---|---|---|
| `genimage__SD15__459_sdv5_00195__q95` | Not applicable | Uncertain | Medium |
| `single_probe__genimage__Glide__GLIDE_1000_200_01_185_glide_00020__q95` | Not applicable | Uncertain | Medium |
| `genimage__ADM__921_adm_7__q95` | Not applicable | Not tampered | High |
| `genimage__BigGAN__545_biggan_00074__q95` | Not applicable | Not tampered | High |
| `genimage__Glide__GLIDE_1000_200_01_185_glide_00020__q95` | Not applicable | Not tampered | High |
| `genimage__Midjourney__229_midjourney_197__q95` | Not applicable | Uncertain | Medium |
| `genimage__Wukong__217_wukong_image88__q95` | Not applicable | Uncertain | Medium |

产物：`records.json`、`traces/`、`training_list.csv`、`rewrite_report.json`。
