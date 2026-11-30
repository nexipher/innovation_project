# EditBench generated 子集（120 对）

- 官方来源：`https://storage.googleapis.com/editbench`，按
  `annotations_generated.csv` 的 120 行配对。
- 每对三件套：`reference_generated`（编辑前生成底图）、
  `im_generated_mask-rich_1`（Imagen Editor 实际输出）、`mask_generated`（mask）。
- 开发集 20 对：已有核验 5 对 + 新增 15 对（照片风格优先、mask 较小）。
- 留出集 100 对；两组均不进入 SFT 训练集。
- JPEG-q95：已有 5 对逐字节复用原评测输入；其余 115 对
  quality=95、subsampling=2。

## 目录

- `raw/{reference_generated,mask_generated,im_generated_mask-rich_1}/`：
  原始 PNG。**本地保留，未入 git**；可用
  `python scripts/fetch_editbench_generated.py` 重新下载。
- `inputs_jpeg_q95/<sample_id>__{original,edited}.jpg`：JPEG-q95 评测输入。
- `masks/<sample_id>__mask.png`：按 sample_id 命名的 mask。
- `previews/`：开发集 20 张三联预览（编辑前 / 编辑后 / mask）。
- `review/index.html`：开发集预览入口。
- `manifest.json`：逐对路径、mask 占比、配对状态、dev/holdout。
- `sources.csv`、`dev_ids.txt`、`holdout_ids.txt`、`availability.csv/json`、
  `report.md`。

## 严格核验

按上一轮阈值，117/120 对通过；3 对为阈值边缘但配对有效，逐条见
`report.md`。`eb_gen_112_letter_style_real` 属开发集的小/文本编辑。
