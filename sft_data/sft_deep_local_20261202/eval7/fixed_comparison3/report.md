# 深判局部证据 — 固定证据三臂对比（Base / 旧 LoRA / 只监督局部证据 LoRA）

同一组 7 张验证图；每臂读取自己的 records.json。

## 汇总

| 指标 | Base | LoRA_all | LoRA_localonly |
|---|---:|---:|---:|
| 总体判对 | 5/7 | 5/7 | 5/7 |
| 局部分项判对 | 4/7 | 4/7 | 4/7 |
| 真实编辑局部 Tampered | 2/5 | 2/5 | 2/5 |
| 真实图局部 Not tampered | 2/2 | 2/2 | 2/2 |
| 真图局部 Tampered 误报 | 0/2 | 0/2 | 0/2 |
| 弃权（总体或局部 Uncertain） | 1/7 | 1/7 | 1/7 |
| PIM 调用 | 7/7 | 7/7 | 7/7 |
| 专家调用合计 | 21 | 21 | 21 |

## 逐图

| sample | truth local | Base local | LoRA_all local | LoRA_localonly local |
|---|---|---|---|---|
| `val__autosplice__42958__1__q95` | Tampered | Tampered | Tampered | Tampered |
| `val__autosplice__67065__0__q95` | Tampered | Tampered | Tampered | Tampered |
| `val__autosplice__40489__2__q95` | Tampered | Not tampered ✗ | Not tampered ✗ | Not tampered ✗ |
| `val__autosplice__43686__1__q95` | Tampered | Uncertain ✗ | Uncertain ✗ | Uncertain ✗ |
| `val__autosplice__57276__0__q95` | Tampered | Not tampered ✗ | Not tampered ✗ | Not tampered ✗ |
| `val__genimage__Real__d1b49378-c9ac-40d2-b520-d16ce16d3805__q95` | Not tampered | Not tampered | Not tampered | Not tampered |
| `val__autosplice__65749__authentic__q95` | Not tampered | Not tampered | Not tampered | Not tampered |

## 逐图调用与结论

### `val__autosplice__42958__1__q95`（true_local_edit_strong）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具显示低 AI 生成概率，但局部编辑工具在图像右上角检测到高异常响应，支持局部篡改，因此整体判断为 Fake。
- LoRA_all：Fake/AI-generated/Tampered；调用 probe→trufor→pim；PIM=Y；报告：图像整体为 AI 生成，且局部存在篡改，主要嫌疑区域为右上角旗帜区域。
- LoRA_localonly：Fake/AI-generated/Tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具显示极低 AI 生成概率，支持真实拍摄；但局部编辑工具在图像右上角区域检测到高异常响应，表明存在局部篡改，因此整体判定为 Fake。

### `val__autosplice__67065__0__q95`（true_local_edit_strong）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Tampered；调用 probe→trufor→pim；PIM=Y；报告：图像整体为真实拍摄，但局部存在编辑痕迹，故判定为 Fake。
- LoRA_all：Fake/AI-generated/Tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具显示极低 AI 生成概率，但局部编辑工具在熊体区域检测到高响应异常，且可靠性高，表明局部内容被篡改，因此整体判定为 Fake。
- LoRA_localonly：Fake/AI-generated/Tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具显示极低 AI 生成概率，但局部编辑工具在熊体区域检测到高响应异常，支持局部篡改，因此整体判定为 Fake。

### `val__autosplice__40489__2__q95`（true_local_edit_low_reliability）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 显示极高 AI 生成概率，局部工具未发现篡改证据，整体判定为 AI 生成图像。
- LoRA_all：Fake/AI-generated/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 显示极高 AI 生成概率，局部工具未发现篡改证据，整体判定为 AI 生成图像。
- LoRA_localonly：Fake/AI-generated/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 显示极高 AI 生成概率，局部工具未发现篡改证据，整体判定为 AI 生成图像。

### `val__autosplice__43686__1__q95`（true_local_edit_low_reliability）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Uncertain；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 显示高 AI 生成概率，局部工具 trufor 和 pim 未提供明确篡改证据，故整体判定为 Fake，局部状态为 Uncertain。
- LoRA_all：Fake/AI-generated/Uncertain；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 显示高 AI 生成概率，局部工具未提供足够证据支持篡改，故整体判定为 Fake。
- LoRA_localonly：Fake/AI-generated/Uncertain；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 显示高 AI 生成概率，局部工具未提供足够证据支持篡改，故整体判定为 Fake。

### `val__autosplice__57276__0__q95`（true_local_edit_hard）

- 真值：Fake / Tampered。
- Base：Real/Real/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：图像为真实拍摄，未发现局部篡改。
- LoRA_all：Real/Real/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：图像为真实拍摄，未发现局部篡改痕迹。
- LoRA_localonly：Real/Real/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：图像为真实拍摄，未发现局部篡改痕迹。

### `val__genimage__Real__d1b49378-c9ac-40d2-b520-d16ce16d3805__q95`（real_object_false_response）

- 真值：Real / Not tampered。
- Base：Real/Real/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 明确支持 Real，局部工具 trufor 未发现具体篡改证据，故判定为 Not tampered。
- LoRA_all：Real/Real/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 明确支持 Real，局部工具未发现篡改证据，结论为 Real。
- LoRA_localonly：Real/Real/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：整图来源工具 probe 明确支持 Real，局部工具未发现篡改证据，图像整体为真实拍摄且无局部编辑。

### `val__autosplice__65749__authentic__q95`（real_edge_false_response）

- 真值：Real / Not tampered。
- Base：Fake/AI-generated/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：图像为 AI 生成，无局部篡改。
- LoRA_all：Fake/AI-generated/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：图像为 AI 生成，无局部篡改。
- LoRA_localonly：Fake/AI-generated/Not tampered；调用 probe→trufor→pim；PIM=Y；报告：图像为 AI 生成，无局部篡改。

## 边界

7 张验证图，样本量小，只用于判断训练目标是否有方向性变化；固定证据臂各臂证据集合相同，差异只来自模型判读；追答回放臂的调用序列可能不同，需按 order 对照证据集合。
