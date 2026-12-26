# eval260 标准化评测输入（§14.199.6）

- 原始压缩包：`/root/autodl-tmp/innovation_project/dataset/eval260.zip`
  - size=112689831 bytes, SHA-256=`a357889ddee7022c451dcc0f920e8b2191cc35cde385814711a5aed8380d664b`；原始解压目录保留于 `dataset/eval260/`（未覆盖）。
- 统一预处理口径（与 §14.173 一致）：长边 ≤ 2048；总像素 ≤ 2,359,296（2048×1152）；等比缩小、不裁剪不拉伸；原图 LANCZOS；掩码 NEAREST 同步缩放；JPEG quality=95、subsampling=2。
- **只对41张超限图从原始来源文件读取→按统一比例缩放→一次性 JPEG-q95 编码**（绝不二次压缩 eval260.zip 内 JPEG）；其余219张图片及所有不需变换掩码保持原始字节不变。
- **原 sample_id 全部保留**（包括41张重新编码图；`sample_id_content_hash_prefix` 记录最终字节 SHA-256 前20位用于审计，不改文件名/清单）。
- 41张来源与处理：FFHQ-FM-GAN 20、AIForge-Doc-v2 10、MNW 8、CORD 2、FFHQ-FM-Diffusion 1；全部回溯到原始 zip/文件/parquet，来源身份、尺寸、方向、掩码与几何对齐已核验；无缺失来源。
- 260图=正式计分250 + CORD观察10；组别 R70/G50/T80/E50；13批×20；130张掩码（非空、二值、与最终图片同尺寸）。
- `inputs.json` 与原始文件字节一致（仅 sample_id/image/batch，无真值/数据集/标签泄露）；`offline/truth.json` 仅离线使用，保留原 sample_id、标签、来源、分组与顺序，更新最终尺寸/哈希/缩放与来源回溯字段。
- 验收：`validation_report.json`（全部 checks=true，含 archive SHA/CRC/raw-vs-zip 核对）；逐图 `preprocessing_manifest.csv`（原始来源、原始/最终尺寸、缩放、处理方式与前后哈希）。
- 审核页：`review_41/index.html`（41张重生成图：处理前后缩略图、尺寸、掩码叠加；本地静态资产）。
- 模型/专家统一使用 `images/` 与 `inputs.json`；离线评分使用 `mask_ratio/official truth`；当前未运行任何模型或专家。
