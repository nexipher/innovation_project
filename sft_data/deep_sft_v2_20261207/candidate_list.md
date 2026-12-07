# Deep SFT v2 candidates (15)

| # | 类型 | 类别 | 样本 | 目标 | 理由 |
|---:|---|---|---|---|---|
| 1 | rewrite | 极低 PROBE + 可靠局部 | `autosplice__55310__1__q95` | Fake/Tampered | PROBE 0.0782 is low; TruFor 0.9992 on the newspaper rectangle is the local evidence. Rewrite the old 'low PROBE supports Real' sentence. |
| 2 | rewrite | 极低 PROBE + 可靠局部 | `autosplice__48152__0__q95` | Fake/Tampered | Corrected delivery box: the original [110,230,240,385] did not cover the boat; use [470,500,650,770] around the boat/truth region. Rewrite the old low-PROBE-Real sentence. |
| 3 | rewrite | 坐标修正 / PIM 主定位 | `autosplice__56646__0__q95` | Fake/Tampered | Corrected box [0,0,745,1000] covers the PIM head/shoulder response; PIM is the primary local evidence, TruFor is reference. |
| 4 | rewrite | 坐标修正 | `autosplice__71090__1__q95` | Fake/Tampered | The old [0,0,992,742] was yxyx-swapped; corrected [0,0,746,995] matches the upper tarp/truth region. |
| 5 | rewrite | 单专家结案 / 坐标修正 | `autosplice__55749__0__q95` | Fake/Tampered | The old [406,105,859,988] was swapped; corrected [105,406,992,862] contains the full-image peak. Keep the single-TruFor close. |
| 6 | rewrite | 单专家结案 / 坐标修正 | `autosplice__45722__1__q95` | Fake/Tampered | The old [70,568,863,853] only covered the right band; corrected [568,70,857,867] follows the lower boat body. |
| 7 | rewrite | 同区补测 / 可靠性 | `autosplice__60430__1__q95` | Fake/Tampered | Keep the PIM call, but the reason is the low reliability at the wrist hotspot, not missing palm/newspaper coverage. Corrected box [0,466,988,1000]. |
| 8 | rewrite | 水印 vs 内容编辑 | `autosplice__40745__1__q95` | Fake/Tampered | Keep the whole sign group; PIM is the primary localisation, TruFor only the round-arrow reference. Final box [91,141,821,961]. |
| 9 | reuse | 水印 vs 内容编辑 | `autosplice__54029__1__q95` | Fake/Tampered | PASS counter-example: TruFor 0.9995 on the white clothing; keep the content-edit contrast and update the PROBE wording. |
| 10 | new | 高 PROBE 未编辑生成图 | `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | Fake/Not tampered | Four men in front of a brick wall; generated whole image, no local edit. PROBE 0.999982. |
| 11 | new | 高 PROBE 未编辑生成图 | `mnw__Fake__Google_Imagen4__8e423fb__q95` | Fake/Not tampered | Brick wall with a Caution: Wet Paint sign; generated whole image, no local edit. PROBE 0.999791. |
| 12 | new | 高 PROBE 未编辑生成图 | `mnw__Fake__Midjourney_v7__b8114c6__q95` | Fake/Not tampered | People walking up outdoor stairs; generated whole image, no local edit. PROBE 0.999773. |
| 13 | new | 水印非内容结构 | `wm_mnw_imagen_brick__original` | Fake/Not tampered | Controlled visible Imagen watermark on a generated brick-wall image; watermark is non-content. |
| 14 | new | 水印非内容结构 | `wm_mnw_imagen_couple__original` | Fake/Not tampered | Controlled visible Imagen watermark on a generated couple-on-steps image; watermark is non-content. |
| 15 | rewrite | 高 PROBE 编辑图 / 局部 Uncertain | `autosplice__45883__1__q95` | Fake/Uncertain | Edited image, high PROBE 0.9802: overall Fake while local stays Uncertain; do not use natural lighting to lower the global score. |
