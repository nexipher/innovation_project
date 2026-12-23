# 数据集库存说明（§14.171，2026-12-22）

范围：本轮登记 `dataset/` 下新增的 5 个数据集子集与 `pilot50` 评测清单，并与原有 GenImage、MNW、AutoSplice、Columbia、EditBench 一并整理。数量均为**当前持有子集**，不代表完整官方数据集规模。原始压缩包与数据保持原位，不删除压缩包、不批量重新编码、不修改既有数据。

## 1. 磁盘与存放

- 解压/校验日期：2026-12-22（CST）。
- 校验：`dataset/SHA256SUMS.txt` 中 5 个 zip 全部 `sha256sum -c` 通过；`pilot50.zip` SHA-256 = `a12006b4cacfe174b5bc2c5bad464e6a83564f0e558fa17afcfbeabd013124d8`（与要求一致）。
- 根文件系统 `/root/autodl-tmp` 200G：当前已用约 175G，可用约 **26G**（88%）；解压前可用 48G，解压后新增数据约 23G。
- 新增占用：FakeFlickr 13G、DocTamper 6.4G、OpenForensics 3.1G、CORD 224M、COVERAGE 143M、pilot50 11M；对应上传压缩包保留在 `dataset/*.zip`（约 22.5G）及 `SHA256SUMS.txt`，均不纳入 Git。

## 2. 新增数据集（当前仅登记，不抽取正式新200图）

| 数据集 | 实际路径与存储格式 | 当前实际规模 | 已有划分/索引 | 标签/掩码类型 | 读取方法 | 任务适用性 | 备注 |
|---|---|---|---|---|---|---|---|
| FakeFlickr | `dataset/FakeFlickr/data/<base>/test-*.tar`（WebDataset TAR 分片，共 23 个 TAR，含 `masks/` 3 个；另有 1 个 `real` TAR）；`pairs_real_rescaled-flux_1_dev-sd_3_5_large_flux_fill-sdxl_inpaint.csv`；`local_test_files.json` | 1000 个独立 Flickr `source_id`；基础图 3000（`real_rescaled` 1000、`flux_1_dev` 1000、`sd_3_5_large` 1000）；编辑图 6000（6 个 base×editor 组合各 1000）；TAR 成员共 10000（基础/编辑/原始 JPG 等）；掩码成员 3000；配对 CSV 6000 行 | 当前下载子集：3 base × 2 editor × 1000 source；`local_test_files.json` 列 23 个 TAR 及字节数；无官方 train/test 全量 | 标签：真实未编辑/纯 AI 生成/真实底图编辑/AI 生成底图编辑；配对 CSV 给出 source/base/editor/base_tar/edit_tar/mask_tar/original_tar；掩码为每 source 的编辑请求区域（PNG 成员在 masks TAR，非逐像素原始编辑轨迹） | `tarfile` 按成员名随机读取（不展开小文件）；配对关系读 CSV；原始 JPG/掩码保留在 TAR | 总体检测：是（真实 vs FLUX.1-dev/SD3.5-Large AI 生成）；局部检测：是（真实/生成底图再编辑，FLUX Fill/SDXL Inpaint）；定位：request 掩码，表示生成式编辑请求区域，不等同于逐像素实际改动 | 生成器：FLUX.1-dev、SD3.5-Large；编辑器：FLUX Fill、SDXL Inpaint；`original_tar` 对生成底图编辑行为空（无真实原图） |
| DocTamper | `dataset/DocTamper/{Testing,SCD,FCD}/data.mdb`（LMDB） | Testing 30000 图 + 30000 label；SCD 18000 图 + 18000 label；FCD 2000 图 + 2000 label；合计 50000 图-掩码对（每个 LMDB 另含 `num-samples`） | 三个官方文件分区：Testing / SCD / FCD；无额外抽样划分 | 全部为篡改文档图 + 掩码；LMDB key `image-%09d` 为 JPEG 图像字节，`label-%09d` 为 PNG 灰度掩码（512×512 头信息，需按原图尺寸核对）；无独立图像级真假字段（该子集为篡改样本） | LMDB `readonly=True, lock=False` 读取 `image-*`/`label-*`，不写回 | 总体检测：文档篡改样本可作局部假图观察（无真实文档负样本）；局部检测/定位：是（文字/数字篡改掩码），建议专门文档专家评估 | 保留 LMDB，不展开；注意掩码尺寸/坐标需与原图对齐 |
| OpenForensics | `dataset/OpenForensics/Val.zip`（含 `Val/` 7308 JPG，直接按需读取）；`Val_poly.json` | 7308 张图；15345 个人脸标注（category 1 Fake 10563，category 0 Real 4782）；图级：7299 张含至少一个 Fake 人脸标注、9 张仅 Real 标注；单图最多 14 个人脸 | 官方 Val 子集；COCO 风格 `images`/`annotations`/`categories` | 图级真假由人脸标注类别体现（当前 Val 子集几乎全为 fake 场景，9 张全 real）；掩码/区域为多边形 `segmentation` + `bbox` + `area`，属于人脸标注区域（face_region），不是逐像素编辑操作掩码 | `zipfile` 按 `Val/<file_name>` 读取；标注读 `Val_poly.json`（注意 JSON `file_name` 前缀为 `Images/Val/`，zip 内为 `Val/`） | 总体检测：有限（当前 Val 几乎全 fake，不可当平衡测试集）；局部检测：人脸篡改检测/定位；定位按 face_region 解释 | 多人脸场景多（2 标注 7160 张，含更多达 14），可用于区分被改与未改人脸 |
| CORD | `dataset/CORD/test-00000-of-00001-9c204eb3f4e11791.parquet`（Parquet，列 `image` struct{bytes,path}, `ground_truth` string） | 100 张票据 PNG（100 行）；`ground_truth` 为收据解析 JSON 字符串 | 单一 test 分片（100 行） | 无篡改/隐私遮挡标签；属票据信息抽取数据，不是鉴伪真值 | polars/pyarrow 读取 Parquet `image.bytes`/`ground_truth` | 总体/局部主指标：否（无真值标签）；仅作票据隐私处理/CORD 专项观察与格式适配 | 本轮 pilot50 的 4 张 CORD 仅作观察，不计入 46 张指标 |
| COVERAGE | `dataset/COVERAGE/image/*.tif`（原始/篡改 TIFF）；`mask/*copy.tif`、`*paste.tif`、`*forged.tif`；`label/*.mat`；`readme.txt` | 100 对原图/同源篡改图（200 张 TIFF）；300 张掩码（100 copy + 100 paste + 100 forged）；4 个 MAT 标注文件（TFlabel/Tlevel/fPSNR/FEA） | 官方 100 对；无额外划分；编号 1–100 | 复制移动伪造；原图/篡改图配对；copy=复制来源区域，paste=粘贴/覆盖区域（SGO），forged=伪造区域；标签含篡改因子（旋转/缩放/平移/光照/自由变形/组合）与等级 | TIFF 用图像库按需读取；MAT 用 scipy/MATLAB 读；不重新编码 | 总体检测：原图 vs 篡改图；局部检测：复制移动伪造（同源相似物体挑战）；定位：forged mask（目标伪造区域），可与 copy/paste 区分 | 同源 SGO 自然相似结构是主要难点 |
| pilot50（评测清单，非训练数据集） | `dataset/pilot50/{images,masks,offline/truth.json,inputs.json,README.txt}`（50 张匿名 JPEG-q95 + 31 张 PNG 掩码） | 50 张：46 张计分（FakeFlickr 20：R5/G5/T5/E5；COVERAGE 10：R5/T5；OpenForensics 8 T；DocTamper 8 T；CORD 4 观察）；31 张局部掩码 | `inputs.json` 顺序分 2 批各 25；`offline/truth.json` 离线真值（推理阶段不可见） | 四类 R=Real/Not tampered、G=Fake/Not tampered、T/E=Fake/Tampered（CORD 无真值）；掩码 kind：FakeFlickr `request` 10、COVERAGE `forged` 5、OpenForensics `face_region` 8、DocTamper `text` 8 | 图像 `cv2/PIL` 读取；推理清单只提供 `sample_id/image/batch`；真值仅评价阶段按 `sample_id` join | 46 张主指标；4 张 CORD 观察；定位按 mask_kind 分开报告，请求掩码/人脸标注区域/文字掩码/复制移动伪造区域含义不同 | 已与正式新200图隔离；匿名文件名不携带数据集/真值信息 |

### 2.1 FakeFlickr 细目
- 基础图：`data/real_rescaled`（1000 真实底图，2 TAR）、`data/flux_1_dev`（1000，FLUX.1-dev，2 TAR）、`data/sd_3_5_large`（1000，SD3.5-Large，2 TAR）；另有 `data/real`（1000 原始 JPG，1 TAR）。
- 编辑器图：`data/flux_fill_real_rescaled`、`flux_fill_flux_1_dev`、`flux_fill_sd_3_5_large` 各 1000（FLUX Fill）；`data/sdxl_inpaint_real_rescaled`、`sdxl_inpaint_flux_1_dev`、`sdxl_inpaint_sd_3_5_large` 各 1000（SDXL Inpaint）；总 6000 编辑图。
- 掩码：`data/masks/{real_rescaled,flux_1_dev,sd_3_5_large}` 各 1000（3 TAR），共 3000 个 PNG 成员；配对表 6000 行覆盖 base×editor 全组合。
- 独立源图数：1000 个 Flickr `source_id`；衍生图像：3000 基础图 + 6000 编辑图（另有 1000 原始真实 JPG 副本），不要把 1000 个 source_id 当作 10000 张独立照片。

### 2.2 DocTamper 细目
- `Testing`：30000 图像 + 30000 PNG 掩码；`SCD`：18000 + 18000；`FCD`：2000 + 2000；均为 LMDB 键值，key 前缀分别为 `image-` / `label-`（另 `num-samples`）。图像为 JPEG 字节，label 为 PNG 8-bit 掩码。

### 2.3 OpenForensics 细目
- `Val.zip` 有 7308 个 `.jpg` + 1 个目录 entry；`Val_poly.json` 含 `images` 7308、`annotations` 15345、`categories`（0 Real、1 Fake）；`file_name` 在 JSON 为 `Images/Val/<name>.jpg`，zip 内路径为 `Val/<name>.jpg`。当前 Val 子集 7299 张含 Fake 人脸标注、9 张仅 Real，整体类别极不平衡，不能直接当平衡总体测试集；适合人脸篡改定位/多脸区分专项。

### 2.4 CORD / COVERAGE 细目
- CORD：100 行 Parquet，`image.bytes` 为 PNG；`ground_truth` 是菜单/票据结构 JSON，无掩码或真值标签；仅观察，不构造鉴伪真值。
- COVERAGE：200 张 TIFF（100 原始 + 100 `t` 篡改）；300 张掩码（copy/paste/forged）；`readme.txt` 说明 TFlabel/Tlevel/fPSNR/FEA；本轮 pilot50 只取其中 10 张（5 原图 + 5 篡改）。

## 3. 原有五数据集（可引用清单）

| 数据集 | 实际路径/格式 | 当前持有规模 | 已有划分/清单 | 标签/掩码与读取 | 适用范围 |
|---|---|---|---|---|---|
| GenImage | `dataset/GenImage_Test/`（8000 PNG 原始）；`dataset/GenImage_q95/`（8000 JPG-q95，8 生成器目录 ADM/BigGAN/Glide/Midjourney/SD14/SD15/VQDM/Wukong）；`dataset/Real/`（1000 JPG）、`dataset/Real_q95/`（1000 JPG） | q95 8000（8×1000）+ Real_q95 1000；官方子集代表 | `GenImage_q95/manifest.json`、`split_manifest.json`、`eval_dev_manifest_20261102.json`、`eval_val_manifest_20261102.json` | 总体 Real/AI-generated（标签来自清单/样本 JSON）；无局部编辑掩码（Not tampered）；图像按路径读取 | 总体检测、生成器泛化；局部检测负样本 |
| MNW | `dataset/mnw_div2k/`：`Fake/<4 generators>` 1000 JPG + `Real/DIV2K_valid_HR` 100 PNG；`inputs/jpeg_q95/` 100（Fake 80/Real 20）；旧 `sft_data/five_dataset_200_20261208` 等清单引用 | 1100 源图（1000 fake +100 real），q95 评测输入 100 | `manifest.json`、`dev_final_split.json`、`eval_plan.json`、`inputs_manifest.json` | 总体 Real/generated；无局部掩码；按路径读取 | 总体检测、生成器/真实图区分 |
| AutoSplice | `dataset/AutoSplice/`（Authentic 2273 JPG + Forged_JPEG100/75/90 + Mask 1710 PNG）；`dataset/AutoSplice_q95/`（Authentic 2273 + Forged_JPEG100 3621 =5894 JPG；`pairing_manifest.json`/`split_manifest.json`/`inputs_manifest.json`） | q95 5894 图（2273 authentic +3621 edited）；原始 Mask 1710 | `pairing_manifest.json`（同源配对）、`split_manifest.json`、`inputs_manifest.json` | 总体：原图 Real/编辑 Fake；局部：Authentic 无掩码、edited 有 `Mask/*_mask.png`（1710 个，需与 edited 对齐；部分 edited 无 mask 文件需按清单）；按路径读取 | 总体+局部检测/定位（同源编辑对） |
| Columbia | `dataset/Columbia/raw/4cam_auth/*.tif`（183）、`4cam_splc/*.tif`（180）；`4cam_*` 下 `edgemask/` JPG 边框掩码若干 | 363 TIFF 图像（183 authentic +180 spliced）；2 个 bz2 原始包保留；edgemask 729 JPG | `4cam_auth`/`4cam_splc` 目录划分；原始包 `4cam_auth.tar.bz2`、`4cam_splc.tar.bz2` | 总体 Real/spliced；局部拼接篡改，掩码以 edgemask 形式提供（未重建像素级 mask；需按 exif/edge 语义使用）；TIFF/JPG 按需读 | 总体+局部拼接检测/定位（相机取证） |
| EditBench | `sft_data/editbench_generated_20261130/inputs_jpeg_q95/`（240 JPG = 120 对 original/edited，按 `__original/__edited` 命名）；其下生成/验证材料含 480 PNG 图片与标注 | 240 张 q95 图（120 对）；同目录/上层含掩码与说明文件 | 按原图/编辑成对命名；`sft_data/editbench_*` 为历史生成/评测产物 | 总体：EditBench 图均为 AI 生成/编辑场景（original/edited 总体 Fake）；局部：original Not tampered、edited Tampered；掩码为编辑区域（PNG，见上层产物）；按路径读取 | 总体+局部检测/定位（生成式编辑） |

## 4. 读取约定与注意事项

1. 新增数据、上传 zip、`SHA256SUMS.txt` 与解压后的 pilot/workbench 含图产物均不进入 Git；`.gitignore` 已加入对应新增目录/压缩包/校验文件。
2. FakeFlickr 不展开 WebDataset 小文件；DocTamper 只读 LMDB；OpenForensics 直接读 `Val.zip`；CORD 用 Parquet 列读取；COVERAGE 保留 TIFF/MAT。
3. `pilot50/inputs.json` 顺序是推理批次顺序（batch 1/2 各 25）；`offline/truth.json` 仅离线评价按 `sample_id` join，禁止在推理阶段提供给模型。
4. 掩码语义必须分开报告：FakeFlickr `request`（生成式编辑请求区域）、COVERAGE `forged`（复制移动伪造目标区域）、OpenForensics `face_region`（人脸标注区域）、DocTamper `text`（文字/数字掩码）。
