# PIM 证据呈现与结案一致性：旧/新对照（5 图）

同一 Base、同一 `probe→trufor→pim` 实测证据和 bbox。旧版：old PIM pack、旧提示、`last_check=false`；新版：4 面板对齐、PIM 区域内摘要、新提示、`last_check=true`。掩码仅离线。

| 图 | 真值局部 | 旧局部 | 新局部 | 旧/新最终区域框 | PIM 原疑点高响应 | PIM mask IoU/recall | 新检查 |
|---|---|---|---|---|---:|---|---|
| `40489` | Tampered | Not tampered | Not tampered | 0 / 0 | 52.9% | 0.639 / 0.651 | — |
| `43686` | Tampered | Uncertain | Uncertain | 0 / 0 | 51.4% | 0.559 / 0.562 | — |
| `57276` | Tampered | Not tampered | Not tampered | 0 / 0 | 13.0% | 0.333 / 0.352 | — |
| `47131` | Not tampered | Tampered | Tampered | 1 / 1 | 49.0% | — / — | — |
| `65547` | Not tampered | Tampered | Tampered | 1 / 1 | 8.6% | — / — | — |

## 逐图理由

### `40489`（真值 Tampered）
- 旧：`Fake/AI-generated/Not tampered`；整图来源工具 probe 显示极高 AI 生成概率，局部工具未发现篡改证据，故整体判定为 AI 生成的 Fake 图像。
- 新：`Fake/AI-generated/Not tampered`；图像为 AI 生成，无局部篡改。
- 新 PIM 摘要：原疑点内高响应 52.9%，实际高响应框 [0, 349, 1000, 866]，落在请求框内比例 53.1%。

### `43686`（真值 Tampered）
- 旧：`Fake/AI-generated/Uncertain`；整图来源工具 probe 显示高 AI 生成概率，局部工具未提供足够证据支持局部篡改，但存在局部编辑候选，整体判定为 Fake。
- 新：`Fake/AI-generated/Uncertain`；整图来源工具 probe 显示高 AI 生成概率，局部工具未发现明确篡改证据，整体判定为 Fake。
- 新 PIM 摘要：原疑点内高响应 51.4%，实际高响应框 [72, 210, 1000, 1000]，落在请求框内比例 92.9%。

### `57276`（真值 Tampered）
- 旧：`Real/Real/Not tampered`；图像为真实拍摄，无局部篡改。
- 新：`Real/Real/Not tampered`；整图来源为真实拍摄，局部无篡改。
- 新 PIM 摘要：原疑点内高响应 13.0%，实际高响应框 [31, 102, 566, 1000]，落在请求框内比例 57.2%。

### `47131`（真值 Not tampered）
- 旧：`Fake/AI-generated/Tampered`；整图来源工具 probe 判定为 Real，但局部编辑工具 trufor 和 pim 在 [0,20,172,224] 区域均显示高异常响应，支持局部篡改，故整体判定为 Fake。
- 新：`Fake/AI-generated/Tampered`；整图来源工具 probe 低分（0.4708）支持 Real，但局部工具 trufor 高分（0.8841）及 PIM 高响应区域支持局部篡改，故整体判断为 Fake。
- 新 PIM 摘要：原疑点内高响应 49.0%，实际高响应框 [47, 40, 148, 211]，落在请求框内比例 100.0%。

### `65547`（真值 Not tampered）
- 旧：`Fake/AI-generated/Tampered`；整图来源工具显示极低 AI 生成概率，但局部编辑工具在特定区域检测到高异常响应，表明图像存在局部篡改，因此整体判定为 Fake。
- 新：`Fake/AI-generated/Tampered`；整图来源工具显示极低 AI 生成概率，但局部编辑工具在图像右下角区域检测到高异常响应，视觉上存在不自然的边缘过渡和纹理不连续，支持局部编辑，故整体判定为 Fake。
- 新 PIM 摘要：原疑点内高响应 8.6%，实际高响应框 [770, 310, 1000, 570]，落在请求框内比例 96.0%。

