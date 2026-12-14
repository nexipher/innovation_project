# §14.128 analysis

- `summary.json`：四组指标、逐图 A/B/C/D 标签、首次分歧、局部输入差异、环境、重复稳定性。
- `per_sample.csv`：四组逐图宽表，含首次分歧 call、分歧类型、路径/布局/图片哈希是否一致。
- `first_divergence.json`：B/C/D 相对 A 的首次分歧明细（call index、prompt/raw 字符差、原始片段）。
- `input_diff.json`：首次局部证据的 visual_artifacts 文本、artifact_layout、三张图片的 sha256/尺寸对比。
- `report.md`：机械汇总与逐图表。
- `conclusion.md`：变量归因、关键结论、正式管线建议。
- `input_examples/`：44747（纯路径差异）和 eb110（路径+裁剪差异）的 A/B/C/D 首次局部证据面板与 manifest；可直接查看 307×233 与 1229×1107 的裁剪差异。

IoU 为诊断集 3 张编辑图的 mask-bbox IoU（缺失预测记 0）；A/B/C 为 0.5365，D 为 0。13 图仅用于诊断，不是整体性能评价。
