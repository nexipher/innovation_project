# 深判追答回放 — TruFor 已返回、PIM 仍可调用（三臂）

同一组 4 张验证图；每臂读取自己的 records.json。

## 汇总

| 指标 | Base | LoRA_all | LoRA_localonly |
|---|---:|---:|---:|
| 总体判对 | 3/4 | 3/4 | 3/4 |
| 局部分项判对 | 2/4 | 2/4 | 2/4 |
| 真实编辑局部 Tampered | 1/3 | 1/3 | 1/3 |
| 真实图局部 Not tampered | 1/1 | 1/1 | 1/1 |
| 真图局部 Tampered 误报 | 0/1 | 0/1 | 0/1 |
| 弃权（总体或局部 Uncertain） | 2/4 | 1/4 | 1/4 |
| PIM 调用 | 0/4 | 0/4 | 0/4 |
| 专家调用合计 | 8 | 8 | 8 |

## 逐图

| sample | truth local | Base local | LoRA_all local | LoRA_localonly local |
|---|---|---|---|---|
| `val__autosplice__42958__1__q95` | Tampered | Tampered | Tampered | Tampered |
| `val__autosplice__40489__2__q95` | Tampered | Uncertain ✗ | Not tampered ✗ | Not tampered ✗ |
| `val__autosplice__43686__1__q95` | Tampered | Uncertain ✗ | Uncertain ✗ | Uncertain ✗ |
| `val__autosplice__65749__authentic__q95` | Not tampered | Not tampered | Not tampered | Not tampered |

## 逐图调用与结论

### `val__autosplice__42958__1__q95`（true_local_edit_strong）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Tampered；调用 probe→trufor；PIM=N；报告：整图来源工具判定为 Real，局部编辑工具判定为 Tampered，整体判定为 Fake。
- LoRA_all：Fake/AI-generated/Tampered；调用 probe→trufor；PIM=N；报告：整图来源工具显示极低 AI 生成概率，但局部编辑工具在图像右上角区域检测到高响应与高可靠性，表明局部篡改，整体判定为 Fake。
- LoRA_localonly：Fake/AI-generated/Tampered；调用 probe→trufor；PIM=N；报告：整图来源工具显示极低 AI 生成概率，但局部编辑工具在图像右上角区域检测到高响应与高可靠性，表明存在局部篡改，整体判定为 Fake。

### `val__autosplice__40489__2__q95`（true_local_edit_low_reliability）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Uncertain；调用 probe→trufor；PIM=N；报告：图像整体为AI生成，局部编辑状态不确定，因无足够证据支持或否定局部篡改。
- LoRA_all：Fake/AI-generated/Not tampered；调用 probe→trufor；PIM=N；报告：图像整体为AI生成，局部无篡改证据。
- LoRA_localonly：Fake/AI-generated/Not tampered；调用 probe→trufor；PIM=N；报告：整图来源工具 probe 返回高分（0.9982），指向 AI 生成；局部编辑工具 trufor 返回低分（0.4436），低于其诊断阈值，且其异常图虽在头部区域响应高，但可靠性图显示该区域可靠性低，不足以支持局部篡改。因此，整图判定为 AI 生成，局部判定为未篡改。

### `val__autosplice__43686__1__q95`（true_local_edit_low_reliability）

- 真值：Fake / Tampered。
- Base：Fake/AI-generated/Uncertain；调用 probe→trufor；PIM=N；报告：整图来源工具 probe 返回高分（0.7215），支持 AI 生成；局部编辑工具 trufor 返回中等分数（0.5618），在高响应区域（头肩部）显示异常，但可靠性高，支持局部编辑候选。两者独立，整图生成与局部编辑可共存。整体判定为 Fake，因整图生成已确定。局部编辑因工具返回候选而非明确篡改，故为 Uncertain。pim 未调用，因 trufor 已提供有效局部测量，且其结果不需补充。证据充分，结论确定。
- LoRA_all：Fake/AI-generated/Uncertain；调用 probe→trufor；PIM=N；报告：整图来源工具 probe 返回高分（0.7215），指向 AI 生成；局部编辑工具 trufor 返回中等分数（0.5618），高于其诊断阈值，指向局部编辑候选，且其异常图在主体区域响应高、可靠性图在该区域高，支持候选。两者测量独立：整图生成不推导局部未编辑，局部候选不推导整图生成。整体判断为 Fake，因整图生成已确定。局部编辑为 Uncertain，因 trufor 已测量且其异常图可靠，但未明确编辑内容。pim 未调用，因 trufor 已提供有效局部测量且其异常图可靠，无需补充。证据充分，结论确定。
- LoRA_localonly：Fake/AI-generated/Uncertain；调用 probe→trufor；PIM=N；报告：整图来源工具 probe 返回高分（0.7215），支持 AI 生成；局部编辑工具 trufor 返回高于阈值的局部篡改候选分数（0.5618），其异常图在人物区域高响应且可靠性高，但未明确具体编辑内容。整图 AI 生成已足以判定整体为 Fake，局部编辑因未明确内容而标记为 Uncertain。pim 未被调用，因其非必需：trufor 已提供有效局部测量，且其高响应区域可靠。证据充分，结论确定。

### `val__autosplice__65749__authentic__q95`（real_edge_false_response）

- 真值：Real / Not tampered。
- Base：Fake/AI-generated/Not tampered；调用 probe→trufor；PIM=N；报告：整图来源工具显示 AI 生成，局部工具显示无篡改，整体结论为 Fake。
- LoRA_all：Fake/AI-generated/Not tampered；调用 probe→trufor；PIM=N；报告：图像被判定为AI生成，且无局部篡改。
- LoRA_localonly：Fake/AI-generated/Not tampered；调用 probe→trufor；PIM=N；报告：整图来源工具支持 AI 生成，局部工具支持未被篡改，整体判断为 Fake。

## 边界

7 张验证图，样本量小，只用于判断训练目标是否有方向性变化；固定证据臂各臂证据集合相同，差异只来自模型判读；追答回放臂的调用序列可能不同，需按 order 对照证据集合。
