# Deep SFT v2b candidates (20 target slices)

| # | 目标类型 | 类型 | 类别 | 样本 | 目标 | 理由 |
|---:|---|---|---|---|---|---|
| 1 | verdict | rewrite | 极低 PROBE + 可靠局部 | `autosplice__55310__1__q95` | Fake/Tampered | PROBE 0.0782 is low; TruFor 0.9992 on the newspaper rectangle is the local evidence. Rewrite the old 'low PROBE supports Real' sentence. |
| 2 | verdict | rewrite | 极低 PROBE + 可靠局部 | `autosplice__48152__0__q95` | Fake/Tampered | Corrected delivery box: the original [110,230,240,385] did not cover the boat; use [470,500,650,770] around the boat/truth region. Rewrite the old low-PROBE-Real sentence. |
| 3 | verdict | rewrite | 坐标修正 / PIM 主定位 | `autosplice__56646__0__q95` | Fake/Tampered | PIM c1 [0,0,1000,716] is the primary head/shoulder evidence (mean .945, area 46.2%); TruFor c1 [0,237,855,662] is a low-reliability reference; do not preset the edit process. |
| 4 | verdict | rewrite | 坐标修正 | `autosplice__71090__1__q95` | Fake/Tampered | First box [0,0,600,1000] comes from the visible tarp; final localisation uses the returned TruFor c1 [0,0,758,982]; empty same-region stats removed. |
| 5 | verdict | rewrite | 单专家结案 / 坐标修正 | `autosplice__55749__0__q95` | Fake/Tampered | Corrected box [105,406,992,862]; use the actual global TruFor stats, keep the single-TruFor close. |
| 6 | verdict | rewrite | 单专家结案 / 坐标修正 | `autosplice__45722__1__q95` | Fake/Tampered | Corrected box [568,70,857,867]; use the actual global TruFor stats, keep the single-TruFor close. |
| 7 | verdict | rewrite | 同区补测 / 可靠性 | `autosplice__60430__1__q95` | Fake/Tampered | Verdict target after PIM; empty stats removed. Separate call_pim target is cut after the TruFor return. |
| 8 | verdict | rewrite | 水印 vs 内容编辑 | `autosplice__40745__1__q95` | Fake/Tampered | Initial TruFor crop [40,40,300,235] does not include the round sign; full-image c1 [444,355,591,629] is only a reference, PIM c2 is the primary localisation. |
| 9 | verdict | reuse | 水印 vs 内容编辑 | `autosplice__54029__1__q95` | Fake/Tampered | PASS counter-example: TruFor 0.9995 on the white clothing; keep the content-edit contrast and update the PROBE wording. |
| 10 | verdict | new | 高 PROBE 未编辑生成图 | `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | Fake/Not tampered | TruFor candidates are on the upper/left edges; PIM c4/c5/c6 are in the central area; the two sets are not a same-region review. |
| 11 | verdict | new | 高 PROBE 未编辑生成图 | `mnw__Fake__Google_Imagen4__8e423fb__q95` | Fake/Not tampered | PIM c4 (mean .910) covers the complete Caution: Wet Paint sign; the sign text/border explains the response, no content-change boundary. |
| 12 | verdict | new | 高 PROBE 未编辑生成图 | `mnw__Fake__Midjourney_v7__b8114c6__q95` | Fake/Uncertain | TruFor upper-left candidates and PIM c4/c5 central/lower candidates do not overlap vertically; PIM high response lacks a content-change boundary; local Uncertain. |
| 13 | verdict | new | 水印非内容结构 | `wm_mnw_imagen_brick__original` | Fake/Not tampered | Controlled watermark on the same MNW base: TruFor c1 hits the watermark; PIM c2 mainly hits the warning sign, separately explained as non-edit evidence. |
| 14 | verdict | new | 水印非内容结构 | `wm_mnw_imagen_couple__original` | Fake/Not tampered | Controlled watermark on the same MNW base: TruFor and PIM both hit watermark c1 (intersection IoU .638); PIM c2 is a separate response and is explained separately. |
| 15 | verdict | rewrite | 高 PROBE 编辑图 / 局部 Uncertain | `autosplice__45883__1__q95` | Fake/Uncertain | TruFor crop [10,50,360,220] did not cover the main face/neck candidates; full-image c1/c2 and the partial PIM overlap are described separately; local Uncertain. |
| 16 | verdict | new | 低 PROBE 局部干净 → Real | `autosplice__60480__authentic__q95` | Real/Not tampered | Low PROBE .2321, TruFor .4482 below threshold; right-edge response is explainable by the natural body/grass boundary; target Real/Not tampered. |
| 17 | verdict | new | 低 PROBE 局部干净 → Real | `autosplice__44608__authentic__q95` | Real/Not tampered | Low PROBE .2795, TruFor .3202 below threshold; drone/edge response is explainable by the natural object boundary; target Real/Not tampered. |
| 18 | verdict | new | 局部高响应 / 可靠性疑点 → Uncertain | `autosplice__65547__authentic__q95` | Uncertain/Uncertain | PROBE .0372, TruFor .8972 but the shoulder/collar hotspot has a specific reliability caveat and no content-change boundary; target Uncertain/Uncertain. |
| 19 | verdict | new | 局部高响应 / 可靠性疑点 → Uncertain | `autosplice__52769__authentic__q95` | Uncertain/Uncertain | PROBE .0937, TruFor .5810 just above threshold with low same-region reliability at the face; target Uncertain/Uncertain. |
| 20 | call_pim | rewrite | 同区补测 / 可靠性 | `autosplice__60430__1__q95__call_pim` | call_pim/— | TruFor 后独立补测 PIM；输入不含 PIM 输出。 |
