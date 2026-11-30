# EditBench generated 子集：120 对、JPEG-q95、开发/留出划分

- annotations：120 行；实际可用 **120 对**；缺失/无法配对 **0**。
- 开发集 **20 对**：已有核验 5 对 + 新增 15 对（real/indoor/outdoor，较小 mask）。
- 留出集 **100 对**：其余可用对。两组均不进入 SFT 训练集。
- 局部编辑核验通过：117/120。

## 路径

- 原始 PNG：`sft_data/editbench_generated_20261130/raw/{reference_generated,mask_generated,im_generated_mask-rich_1}/`
- JPEG-q95：`sft_data/editbench_generated_20261130/inputs_jpeg_q95/<sample_id>__{original,edited}.jpg`
- mask：`sft_data/editbench_generated_20261130/masks/<sample_id>__mask.png`
- 开发集预览：`sft_data/editbench_generated_20261130/previews/`、`sft_data/editbench_generated_20261130/review/index.html`
- 清单：`manifest.json`、`sources.csv`、`dev_ids.txt`、`holdout_ids.txt`。

## 转换口径

- 已有 5 对直接复制 `editbench_verification_20261128/analysis/trufor/inputs/` 的 q95 输入，保证与既有评测逐字节一致。
- 其余 115 对从原始 PNG 转 JPEG：quality=95, subsampling=2, optimize=False, progressive=False。
- 原始 PNG 和 mask 保留；mask 不改写，另复制为按 sample_id 命名的文件。

## 开发集选择

- 已有 5 对固定保留。新增优先 `scene_type=real`，其次 indoor/outdoor；painting 不再新增（已有 2 对）。
- 同一 scene 内优先 mask 占比小的样本；writing/letter 类最多 3 条，避免文本编辑主导。
- 开发集 scene 分布：real 9、indoor 5、outdoor 4、painting 2（含已有 5 对）。

## 严格核验边缘样本（配对有效，但未过上一轮阈值）

| sample | split | mask | inside >10 | IoU | 说明 |
|---|---|---:|---:|---:|---|
| `eb_gen_091_letter_style_painting` | holdout | 0.147 | 0.442 | 0.439 | 编辑区域小/文本类，inside >10 与 IoU 低于 0.5 阈值 |
| `eb_gen_109_sloth` | holdout | 0.865 | 0.947 | 0.946 | mask 很大，mask 外 >5 级像素略高于 1% |
| `eb_gen_112_letter_style_real` | dev | 0.127 | 0.354 | 0.352 | 编辑区域小/文本类，inside >10 与 IoU 低于 0.5 阈值 |

## 磁盘

- raw PNG：346.7 MB
- JPEG-q95：71.2 MB
- masks：0.4 MB
- dev previews：2.2 MB
- 合计约 420.5 MB

## 用途与边界

- 开发集用于第三位局部专家对照、fast/deep 深判原型和小样本评测；留出集用于跨数据集泛化，不参与调参。
- 两组都不进入 SFT 训练集；后续若制作 SFT 轨迹，需与 dev/holdout 的 sample_id/源文件隔离。
