# Deep Evidence SFT 审核平台

这是一个纯静态、无需服务器的审核入口。克隆仓库后直接打开：

```text
sft_data/deep_evidence_sft_20261206/review_platform/index.html
```

也可以双击 `index.html`；页面通过相对路径读取同目录下的 `review_data.js`、
`app.js`、`styles.css`、`assets/` 和 `traces/`，不依赖网络。

## 能做什么

- 浏览 36 条候选，按候选类型、数据集和审核状态筛选。
- 查看目标轮之前模型实际收到的对话和专家证据；TruFor/PIM 热图、可靠性图、
  证据 ID、bbox 和分数跟对应工具轮放在一起。
- 6 条 `call_pim` 轨迹的目标轮前区域只显示已返回的 TruFor；PIM 补测结果在
  单独的“离线审核区”。
- 查看待检原图、目标答复、总体/局部真值、掩码和源轨迹。
- 每条标记“通过 / 需修改 / 排除”，填写备注；状态和备注保存在浏览器
  localStorage。
- 导出审核 JSON，按 sample_id 对应训练候选并保留 `target_text` 与 target
  verdict；导入 JSON 可恢复状态和备注。
- 页面底部有 3 条 60 图评测侧参照（Wukong、44747 edited、51724 authentic），
  只读且不进入训练候选/导出训练清单。

## 缺图与复跑图

原图已复制到 `assets/<sample_id>/`；掩码、TruFor 异常/可靠性图或 PIM 热图
在源材料中不存在时，条目会显示“缺图”标签和对应占位，不会静默省略。

16 条候选的原轨迹没有 TruFor 图；这些条目使用同输入、同权重、同预处理
复跑的异常/可靠性图，只放在“离线审核区”，标注“复跑图，仅供离线审核”，
不回填到原工具轮前证据。复跑清单与分数差见 `recovered_trufor/manifest.json`。

## 文件

- `review_data.js`：36 条候选、目标轮切片、离线证据和 3 条参照。
- `assets/`：原图、掩码、工具热图/可靠性图。
- `traces/`：每条候选的完整源轨迹副本。
- `data_manifest.json`：构建时间和 data 文件哈希。
