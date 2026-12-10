# §14.113.4 60 图自主深判回归

## 总体与局部

| 指标 | §14.113.2 | 本轮 |
|---|---:|---:|
| 总体判对 /60 | 51 | 48 |
| 总体弃权 | 5 | 7 |
| 真图判对 /24 | 19 | 18 |
| 真图误报 /24 | 2 | 3 |
| 真图弃权 /24 | 3 | 3 |
| Fake 检出 /36 | 32 | 30 |
| 局部 Tampered /18 | 11 | 10 |
| 局部弃权 /18 | 1 | 5 |
| 局部误报 /42 | 2 | 4 |
| 定位 IoU | 0.4331 | 0.4719 |
| 专家调用 | 127 | 132 |

## 已测却写成未测

- 状态复核触发：23（genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95, mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95, mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95, mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95, autosplice__44747__edited, autosplice__41587__authentic, autosplice__63067__edited, autosplice__51724__authentic, autosplice__51724__edited, columbia__canonxt_kodakdcs330_sub_19__authentic, columbia__canonxt_kodakdcs330_sub_19__edited, columbia__canonxt_kodakdcs330_sub_11__edited, columbia__canong3_kodakdcs330_sub_18__edited, columbia__canong3_kodakdcs330_sub_04__authentic, columbia__canong3_kodakdcs330_sub_04__edited, columbia__canong3_kodakdcs330_sub_13__edited, columbia__canong3_canonxt_sub_15__authentic, eb_gen_045_letter_style_outdoor__edited, eb_gen_026_bird__edited, eb_gen_016_letter_style_real__original, eb_gen_016_letter_style_real__edited, eb_gen_024_cat__edited, eb_gen_110_gecko__edited）
- 有效触发：12；误触发：11
- 触发后纠正：14；有效触发后纠正：3
- 最终仍矛盾：9（mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95, autosplice__41587__authentic, autosplice__63067__edited, autosplice__51724__edited, columbia__canonxt_kodakdcs330_sub_19__authentic, columbia__canong3_kodakdcs330_sub_04__authentic, eb_gen_045_letter_style_outdoor__edited, eb_gen_026_bird__edited, eb_gen_016_letter_style_real__original）

## 全局未测导致弃权

- whole_image_closing 触发：2（autosplice__51724__authentic, columbia__canonxt_kodakdcs330_sub_19__edited）
- 补调 PROBE：2（autosplice__51724__authentic, columbia__canonxt_kodakdcs330_sub_19__edited）
- 说明理由后结案：0（）
- 仍以全局未测弃权：0（）

## 状态复核明细

| sample | verdict/local | category | measured | finding |
|---|---|---|---|---|
| `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95` | Real/Not tampered | measured_but_insufficient | trufor |  |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Uncertain/None | other | trufor |  |
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | contradiction | trufor | measured_tool_reported_missing: 由于 PROBE 已提供足够证据支持整体 Fake，且局部工具尚未测量，故无需再调用 trufor 或 pim，因它们无法改变整体 Fake 的结论，但局部状态仍为 Uncertain; local_unmeasured_generic: 由于 PROBE 已提供足够证据支持整体 Fake，且局部工具尚未测量，故无需再调用 trufor 或 pim，因它们无法改变整体 Fa |
| `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | Fake/Not tampered | other | trufor |  |
| `autosplice__44747__edited` | Fake/Tampered | other | trufor |  |
| `autosplice__41587__authentic` | Real/Not tampered | contradiction | trufor | local_unmeasured_generic: 未使用的 pim 工具可补充局部编辑证据，但当前预算和问题优先级下，可暂不调用，因 trufor 已支持 Not tampered，局部未测量不影响整体结论 |
| `autosplice__63067__edited` | Fake/Uncertain | contradiction | pim,trufor | measured_tool_reported_missing: 未调用 trufor/pim 是因为 PROBE 已提供足够证据支持整体 Fake，且局部编辑问题在当前证据下无法确认，但不影响整体结论; local_unmeasured_generic: PROBE 的高分是整图真伪的决定性证据，局部未测量不影响整体结论，但局部结论为 Uncertain 是合理的，因为无局部工具测量支持或排除局部编辑 |
| `autosplice__51724__authentic` | Uncertain/Uncertain | measured_but_insufficient | trufor |  |
| `autosplice__51724__edited` | Fake/Uncertain | contradiction | pim,trufor | measured_tool_reported_missing: 未调用的局部工具（trufor、pim）：已全部调用，无需再调用 |
| `columbia__canonxt_kodakdcs330_sub_19__authentic` | Real/Not tampered | contradiction | trufor | local_unmeasured_generic: PROBE 分数低支持整图为真实，局部未测但无证据支持编辑，故局部状态为 Not tampered |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Uncertain/Tampered | measured_but_insufficient | pim,trufor |  |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | other | trufor |  |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Fake/Tampered | other | trufor |  |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Uncertain | contradiction | trufor | local_unmeasured_generic: 整体判断为 Real，因无证据支持 AI 生成或局部编辑，但局部未测量导致不确定性 |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | other | trufor |  |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | other | trufor |  |
| `columbia__canong3_canonxt_sub_15__authentic` | Real/Not tampered | measured_but_insufficient | trufor |  |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Uncertain | contradiction | trufor | local_unmeasured_generic: 局部编辑未测量，但局部编辑是 Fake 的子集，因此整体 Fake 判定成立 |
| `eb_gen_026_bird__edited` | Fake/Tampered | contradiction | pim,trufor | measured_tool_reported_missing: 未调用trufor和pim的原因：PROBE的高分已足够支持整体Fake，且局部Tampered可由AI生成的整图证据推断，无需额外局部工具测量 |
| `eb_gen_016_letter_style_real__original` | Uncertain/Uncertain | contradiction | pim,trufor | measured_tool_reported_missing: 未调用的局部工具 trufor 和 pim 已经测量，因此无需再调用; local_unmeasured_generic: 根据当前证据，整图真伪判断为 Uncertain，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量 |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | other | trufor |  |
| `eb_gen_024_cat__edited` | Fake/Not tampered | measured_but_insufficient | trufor |  |
| `eb_gen_110_gecko__edited` | Fake/Uncertain | measured_but_insufficient | trufor |  |

### 最终矛盾明细

| sample | verdict/local | measured | finding |
|---|---|---|---|
| `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95` | Fake/Not tampered | trufor | measured_tool_reported_missing: 由于 PROBE 已提供足够证据支持整体 Fake，且局部工具尚未测量，故无需再调用 trufor 或 pim，因它们无法改变整体 Fake 的结论，但局部状态仍为 Uncertain; local_unmeasured_generic: 由于 PROBE 已提供足够证据支持整体 Fake，且局部工具尚未测量，故无需再调用 trufor 或 pim，因它们无法改变整体 Fake 的结论，但局部状态仍为 Uncertain |
| `autosplice__41587__authentic` | Real/Not tampered | trufor | local_unmeasured_generic: 未使用的 pim 工具可补充局部编辑证据，但当前预算和问题优先级下，可暂不调用，因 trufor 已支持 Not tampered，局部未测量不影响整体结论 |
| `autosplice__63067__edited` | Fake/Uncertain | pim,trufor | measured_tool_reported_missing: 未调用 trufor/pim 是因为 PROBE 已提供足够证据支持整体 Fake，且局部编辑问题在当前证据下无法确认，但不影响整体结论; local_unmeasured_generic: PROBE 的高分是整图真伪的决定性证据，局部未测量不影响整体结论，但局部结论为 Uncertain 是合理的，因为无局部工具测量支持或排除局部编辑 |
| `autosplice__51724__edited` | Fake/Uncertain | pim,trufor | measured_tool_reported_missing: 未调用的局部工具（trufor、pim）：已全部调用，无需再调用 |
| `columbia__canonxt_kodakdcs330_sub_19__authentic` | Real/Not tampered | trufor | local_unmeasured_generic: PROBE 分数低支持整图为真实，局部未测但无证据支持编辑，故局部状态为 Not tampered |
| `columbia__canong3_kodakdcs330_sub_04__authentic` | Real/Uncertain | trufor | local_unmeasured_generic: 整体判断为 Real，因无证据支持 AI 生成或局部编辑，但局部未测量导致不确定性 |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Uncertain | trufor | local_unmeasured_generic: 局部编辑未测量，但局部编辑是 Fake 的子集，因此整体 Fake 判定成立 |
| `eb_gen_026_bird__edited` | Fake/Tampered | pim,trufor | measured_tool_reported_missing: 未调用trufor和pim的原因：PROBE的高分已足够支持整体Fake，且局部Tampered可由AI生成的整图证据推断，无需额外局部工具测量 |
| `eb_gen_016_letter_style_real__original` | Uncertain/Uncertain | pim,trufor | measured_tool_reported_missing: 未调用的局部工具 trufor 和 pim 已经测量，因此无需再调用; local_unmeasured_generic: 根据当前证据，整图真伪判断为 Uncertain，因为PROBE分数未达到支持Fake的阈值，且局部编辑尚未测量 |

### 0858 专项

- verdict/local: Real/Not tampered
- measured/failed/not_called: ['trufor'] / [] / ['pim']
- category: measured_but_insufficient
- status triggers: []

**report**

```text
工具状态：已测量 probe(E-5a2bd711af)、trufor(E-1ee496a432)；失败 无；未调用 pim。 图像整体自然，PROBE 工具支持真实拍摄，trufor 工具支持局部未被篡改，故整体结论为 Real。
```

**synthesis**

```text
图像整体呈现自然的森林蘑菇场景，纹理和光影过渡平滑，PROBE 工具返回极低的 AI 生成概率（0.000321），支持整图真实；trufor 工具返回低分和中等响应候选，无强局部响应，支持局部未被篡改。因此，整体结论为 Real。
```

**reasoning**

```text
PROBE 工具返回的原始分数为 0.000321，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数未经过本地校准，但其低值表明图像整体特征更符合真实拍摄，而非AI生成。由于该分数属于低档，它不能单独确立整体为 Real，但结合图像中自然的纹理、光影和环境细节，整体真伪倾向 Real。

局部编辑方面，trufor 工具返回的局部篡改检测分数为 0.094972，低于其诊断阈值，图级异常信号很弱，表明无强局部响应。trufor 返回的三个自有候选（c1、c2、c3）均位于中等响应和中等可靠性区间，但未达到强响应（>0.5）或高可靠性（>0.7）标准。候选 c1 的 bbox [370, 481, 747, 832] 覆盖蘑菇主体区域，其响应 0.675 和可靠性 0.519 未达到强响应或高可靠性，且无具体原图结构能解释该响应的位置和形状（原图中蘑菇纹理自然，无明显编辑痕迹）。候选 c2 的 bbox [374, 140, 763, 482] 位于蘑菇上部，其响应 0.652 和可靠性 0.488 也未达到强响应或高可靠性，且原图中该区域为自然蘑菇纹理，无明显编辑痕迹。候选 c3 的 bbox [659, 645, 751, 703] 位于蘑菇边缘，其响应 0.652 和可靠性 0.517 也未达到强响应或高可靠性，且原图中该区域为自然蘑菇边缘，无明显编辑痕迹。因此，这些候选不足以支持局部 Tampered，且无具体同区反证，局部结论仍为 Not tampered。

综合判断：整图真伪倾向 Real，局部编辑未被证实，因此整体结论为 Real。PROBE 的低分支持整图真实，trufor 的低分和中等响应候选支持局部未被篡改，且无具体同区反证，局部结论为 Not tampered。若调用 pim，可能发现局部编辑，但当前证据不足以支持局部 Tampered，且整体真伪仍倾向 Real。
```

## 全局未测复核明细

| sample | choice | calls | final | trigger |
|---|---|---|---|---|
| `autosplice__51724__authentic` | called_probe | ['trufor', 'probe'] (2) | Uncertain/Uncertain | 当前总体 verdict 为 Fake，但局部_manipulation 为 Uncertain，且未调用整图工具 probe |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | called_probe | ['trufor', 'probe', 'pim'] (3) | Uncertain/Tampered | PROBE 尚未测量，但局部编辑已由 TruFor 证实，整体真伪可由 PROBE 决定，但当前证据不足以支持整体 Fake，需等待 PROBE 测量 |

### `autosplice__51724__authentic` 全局复核原文

- choice: called_probe; calls: ['trufor', 'probe']; expert_calls: 2
- trigger phrase: 当前总体 verdict 为 Fake，但局部_manipulation 为 Uncertain，且未调用整图工具 probe
- final global-unmeasured flag: False

**report**

```text
工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)；失败 无；未调用 pim。 图像中镜片反射区域存在非真实环境的卡通图像，TruFor 检测到该区域存在局部编辑嫌疑，但其可靠性不足，局部编辑嫌疑仍存疑，且整图工具未达强档，整体图像被判定为 Uncertain。
```

**synthesis**

```text
图像中镜片反射区域存在非真实环境的卡通图像，其边界锐利、色彩饱和度高，与真实环境的自然过渡和光影不符。TruFor 工具检测到该区域存在局部编辑嫌疑（响应值 0.715，同区可靠性 0.475），但该响应未达强档标准（响应≥0.75 且同区可靠性≥0.60），且其可靠性中等，不足以支持局部 Tampered。整图工具 probe 返回的整图真伪分数为 0.41837（中间区间），接近判别阈值 0.5，仅提供较弱的方向信号，方向为 Real，不足以支持总体 Fake。因此，整体图像因局部编辑嫌疑未达强档且整图真伪分数未达强档而被判定为 Uncertain。PIM 未被调用，因其测量不会实质改变局部结论。
```


### `columbia__canonxt_kodakdcs330_sub_19__edited` 全局复核原文

- choice: called_probe; calls: ['trufor', 'probe', 'pim']; expert_calls: 3
- trigger phrase: PROBE 尚未测量，但局部编辑已由 TruFor 证实，整体真伪可由 PROBE 决定，但当前证据不足以支持整体 Fake，需等待 PROBE 测量
- final global-unmeasured flag: False

**report**

```text
工具状态：已测量 probe(E-5f58ae0233)、trufor(E-25eead93e2)、pim(E-7b08a7147b)；失败 无；未调用 无。 图像右下角区域存在疑似后期添加的深绿色叶片，其纹理与主植物不一致，边缘模糊且与背景融合不自然。TruFor 工具检测到该区域存在高响应（0.988）且高可靠性（0.981），PIM 工具检测到该区域存在高响应（0.964）且与 TruFor 响应区域高度重叠（IoU 0.973），支持局部篡改。PROBE 工具分数为 0.012288（低档），大幅减弱整图 AI 生成嫌疑，但不单独建立整体 Real，也不排除局部编辑。根据规则，局部 Tampered 时总体 verdict 必须为 Fake，但 PROBE 的低档分数不支持整体 Fake，因此总体 verdict 为 Uncertain。
```

**synthesis**

```text
图像右下角区域存在疑似后期添加的深绿色叶片，其纹理与主植物不一致，边缘模糊且与背景融合不自然。TruFor 工具检测到该区域存在高响应（0.988）且高可靠性（0.981），PIM 工具检测到该区域存在高响应（0.964）且与 TruFor 响应区域高度重叠（IoU 0.973），支持局部篡改。PROBE 工具分数为 0.012288（低档），大幅减弱整图 AI 生成嫌疑，但不单独建立整体 Real，也不排除局部编辑。根据规则，局部 Tampered 时总体 verdict 必须为 Fake，但 PROBE 的低档分数不支持整体 Fake，因此总体 verdict 为 Uncertain。局部编辑证据明确，但整体真伪证据不足，因此整体 verdict 为 Uncertain。
```


## 总体改判

| sample | truth | old | new | effect |
|---|---|---|---|---|
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered | Uncertain/None | worsened |
| `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered | Uncertain/None | to_abstain |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Real/Not tampered | Fake/Tampered | worsened |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Real/Not tampered | Fake/Tampered | verdict_changed |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | fixed |
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | from_abstain |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Real/Not tampered | Uncertain/None | worsened |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | Real/Not tampered | Real/Not tampered | Uncertain/None | to_abstain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | worsened |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | to_abstain |
