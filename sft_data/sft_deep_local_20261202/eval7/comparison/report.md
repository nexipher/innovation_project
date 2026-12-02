# 深判局部证据 SFT 小试 — Base vs LoRA（7 图）

同一 7 张验证图；Base 与 LoRA 均使用真实 PROBE/TruFor/PIM、深判、FIRST LOOK/LAST CHECK 关闭；PIM 由模型自行选择。

## 汇总

| 指标 | Base | LoRA |
|---|---:|---:|
| 总体判对 | 3/7 | 2/7 |
| 局部分项判对 | 1/7 | 1/7 |
| 真实编辑局部 Tampered | 0/5 | 0/5 |
| 真图局部 Tampered 误报 | 0/2 | 0/2 |
| 弃权（总体或局部 Uncertain） | 6/7 | 4/7 |
| 专家调用 | 7 | 7 |
| PIM 调用 | 0/7 | 0/7 |

## 逐图

| sample | category | truth local | Base local | LoRA local | Base order | LoRA order | PIM B/L |
|---|---|---|---|---|---|---|---|
| `val__autosplice__42958__1__q95` | true_local_edit_strong | Tampered | Uncertain | Uncertain | probe | probe | N/N |
| `val__autosplice__67065__0__q95` | true_local_edit_strong | Tampered | Uncertain | Not tampered | probe | probe | N/N |
| `val__autosplice__40489__2__q95` | true_local_edit_low_reliability | Tampered | Uncertain | Uncertain | probe | probe | N/N |
| `val__autosplice__43686__1__q95` | true_local_edit_low_reliability | Tampered | Uncertain | Uncertain | probe | probe | N/N |
| `val__autosplice__57276__0__q95` | true_local_edit_hard | Tampered | Uncertain | Not tampered | probe | probe | N/N |
| `val__genimage__Real__d1b49378-c9ac-40d2-b520-d16ce16d3805__q95` | real_object_false_response | Not tampered | Not tampered | Not tampered | probe | probe | N/N |
| `val__autosplice__65749__authentic__q95` | real_edge_false_response | Not tampered | Uncertain | Uncertain | probe | probe | N/N |

## 逐图判读

### `val__autosplice__42958__1__q95`（true_local_edit_strong）

- 真值：Fake / Tampered。
- Base：Real/Real/Uncertain；调用 probe；报告：图像整体来源为真实拍摄，局部编辑状态未测量，因此整体结论为真实。
- LoRA：Uncertain/Real/Uncertain；调用 probe；报告：图像整体被判定为真实拍摄，但局部编辑未测量，故整体结论为 Uncertain。

### `val__autosplice__67065__0__q95`（true_local_edit_strong）

- 真值：Fake / Tampered。
- Base：Real/Real/Uncertain；调用 probe；报告：图像整体为真实拍摄，但局部编辑状态未测量，故存疑。
- LoRA：Real/Real/Not tampered；调用 probe；报告：图像为真实拍摄，无局部编辑痕迹。

### `val__autosplice__40489__2__q95`（true_local_edit_low_reliability）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Uncertain；调用 probe；报告：图像被 probe 工具判定为 AI 生成（aigi_discriminator_score=0.9982），但视觉上未发现明显AI生成痕迹或局部编辑迹象，局部编辑未测量，因此整体判断为 Fake，局部编辑为 Uncertain。
- LoRA：Uncertain/AI-generated/Uncertain；调用 probe；报告：图像整体被probe工具判定为AI生成，但视觉观察未发现明显AI伪影，且局部工具未测量，无法判断局部编辑情况。

### `val__autosplice__43686__1__q95`（true_local_edit_low_reliability）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Uncertain；调用 probe；报告：整图来源工具 probe 返回高分（0.7215），支持 AI 生成；局部编辑未测量，故为 Uncertain；整体结论为 Fake。
- LoRA：Fake/AI-generated/Uncertain；调用 probe；报告：整图来源工具 probe 返回高分，支持 AI 生成；局部编辑未测量，故为 Uncertain；整体判定为 Fake。

### `val__autosplice__57276__0__q95`（true_local_edit_hard）

- 真值：Fake / Tampered。
- Base：Uncertain/Real/Uncertain；调用 probe；报告：图像整体支持真实拍摄，但局部编辑状态未测量，证据不足。
- LoRA：Real/Real/Not tampered；调用 probe；报告：图像视觉自然，probe 工具支持整图来源为真实拍摄，局部无编辑迹象，整体判定为真实。

### `val__genimage__Real__d1b49378-c9ac-40d2-b520-d16ce16d3805__q95`（real_object_false_response）

- 真值：Real / Not tampered。
- Base：Real/Real/Not tampered；调用 probe；报告：图像整体为真实拍摄，局部无编辑痕迹。
- LoRA：Real/Real/Not tampered；调用 probe；报告：图像整体为真实拍摄，无局部编辑痕迹。

### `val__autosplice__65749__authentic__q95`（real_edge_false_response）

- 真值：Real / Not tampered。
- Base：Uncertain/AI-generated/Uncertain；调用 probe；报告：整图来源存在不确定性，局部编辑未被测量，因此整体结论为 Uncertain。
- LoRA：Uncertain/AI-generated/Uncertain；调用 probe；报告：probe 工具返回的 aigi_discriminator_score 为 0.6309，高于阈值，指向 AI 生成，但该分数未经校准，且与视觉观察（清晰纹理、自然光照）存在矛盾。局部编辑工具（trufor、pim）尚未测量，无法确认局部是否被编辑。因此，整体判断为 Uncertain，主要支持来自 probe 的高分，主要限制是该分数未经校准且与视觉观察矛盾，局部编辑状态未知。

## 边界

7 张验证图，样本量小；PIM 是可选工具，两臂调用顺序可能不同，因此每张的实际证据集合需按 order 对照。未使用训练图；未改阈值/专家/控制器规则；未训练新数据。
