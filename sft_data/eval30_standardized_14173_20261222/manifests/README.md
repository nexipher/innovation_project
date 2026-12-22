# eval30 标准评测输入（§14.173）

- 原数据目录：`dataset/eval30/`（保留不改）；标准目录：`dataset/eval30_standardized/`。
- 统一限制：最大长边 2048，最大像素 2359296（2048×1152）；仅缩小不放大；LANCZOS；JPEG quality=95 subsampling=2。
- 缩放样本：14 张（从原始 AIForge/FFHQ ZIP 重新读取、缩放后一次编码 q95）；未缩放样本：16 张（字节一致复用）。
- 超限图 GT 掩码：最近邻同步缩放，保持二值 0/255 与 mask_kind；其余掩码字节一致。
- sample_id：新 JPEG 字节 SHA-256 前20位；映射见 `standardization_map.json` 与 `standardization_manifest.csv`。
- 推理请使用 `inputs.json` 生成的匿名 manifest（仅 sample_id/image/batch/order；逐图真值仅离线使用）。
