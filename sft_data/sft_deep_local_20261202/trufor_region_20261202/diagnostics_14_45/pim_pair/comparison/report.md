# 强制补测 PIM 配对（3 图）

同一图、同一 bbox、同一 `probe→trufor` 前缀；处理组额外执行一次真实 PIM，随后同一 Base 结案。掩码与区域统计仅离线核对。

| 图 | 真值局部 | close | forced PIM | TruFor 区域高响应 | PIM 区域高响应 | PIM 峰值 | PIM 全局热区 | PIM 掩码 IoU / recall | 模型 bbox IoU close / PIM |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `40489` | Tampered | Not tampered | Uncertain | 18.1% | 52.9% | 0.996 | 37.4% | 0.639 / 0.651 | 0.000 / 0.000 |
| `43686` | Tampered | Uncertain | Uncertain | 55.1% | 51.4% | 0.996 | 31.1% | 0.559 / 0.562 | 0.000 / 0.000 |
| `57276` | Tampered | Not tampered | Not tampered | 0.0% | 13.0% | 0.925 | 18.1% | 0.333 / 0.352 | 0.000 / 0.000 |

## 逐图 PIM 补到的证据与结论

### `40489`
- close：局部 `Not tampered`；整图来源工具判定为 AI 生成，局部工具未发现篡改，整体结论为 Fake。
- forced PIM：局部 `Uncertain`；图像整体为 AI 生成，局部编辑证据不足，结论为 Fake。
- PIM 原疑点区域：高响应 52.9%，峰值 0.996，均值 0.495；全局高响应 37.4%。
- PIM 热图相对掩码：IoU 0.639，recall 0.651，precision 0.971。
- 模型最终 suspicious_regions：close 无 bbox，PIM 无 bbox。

### `43686`
- close：局部 `Uncertain`；整图来源工具判定为 AI 生成，局部工具提示编辑候选但未达确凿证据，整体结论为 Fake。
- forced PIM：局部 `Uncertain`；整图来源工具 probe 显示高 AI 生成概率，局部工具未提供明确篡改证据，整体判定为 Fake。
- PIM 原疑点区域：高响应 51.4%，峰值 0.996，均值 0.505；全局高响应 31.1%。
- PIM 热图相对掩码：IoU 0.559，recall 0.562，precision 0.988。
- 模型最终 suspicious_regions：close 无 bbox，PIM 无 bbox。

### `57276`
- close：局部 `Not tampered`；整图来源为 Real，局部未发现篡改，证据充分支持真实拍摄。
- forced PIM：局部 `Not tampered`；整图来源为真实拍摄，局部无篡改。
- PIM 原疑点区域：高响应 13.0%，峰值 0.925，均值 0.139；全局高响应 18.1%。
- PIM 热图相对掩码：IoU 0.333，recall 0.352，precision 0.856。
- 模型最终 suspicious_regions：close 无 bbox，PIM 无 bbox。

