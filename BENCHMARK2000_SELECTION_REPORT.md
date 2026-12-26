# BENCHMARK2000_SELECTION_REPORT — §14.200.2 2000图正式候选+200候补选样、隔离、质量与审核报告

- 生成时间：2026-12-26T17:48:52+08:00；分支 `codex/benchmark2000-inventory`（基于 main `a6138164`）；正式 Base 运行时 `ff2f5370` **未改**。
- **状态**：正式候选 2000 + 独立候补 200 已全部完成离线选样、标准化和审核工作台构建；**未冻结测试集、未运行任何鉴伪模型/专家/模型推理、未开展 SFT、未合并 main**。本报告与工作台等待用户审核。
- 固定种子：`20261226`。本轮仅做数据准备；所有真值来自原数据集定义/生成过程，不依据专家分数或检测结果筛选。
- 交付：`dataset/benchmark2000_v1_candidate/`（正式+候补+manifest+离线元数据+工作台）；轻量脚本/统计 `sft_data/benchmark2000_selection_14200_2_20261226/`；轻量统计与文档入 Git，原始图片/掩码/完整工作台/大型ZIP保留云端不入 Git。

## 1. Stage 0：CASIA v1.0 核对与环境

- 上传位置：`dataset/CASIA/CASIAv1.zip`（95,106,074 B，SHA-256 `5a08e3795eaf1be8…`）内含 `数据集文件夹/CASIAv1/{Au.zip, Modified Tp.zip, Original Tp.zip}`；独立 `dataset/CASIA/CASIA 1.0 groundtruth.zip`（941,027 B，SHA-256 `c552558f661be4b1…`）。
- **CRC/解码**：外层 ZIP、3 个嵌套 ZIP、GT ZIP 的 `testzip()` 均为 None（无坏成员）；全部图片解码 0 错误：Au 800 张（800 unique SHA）、Modified Tp 921 张（921 unique）、Original Tp 921 张（921 unique）。
- **Original Tp vs Modified Tp**：888 个同 basename 文件字节完全相同；`FileNameCorrection.xlsx` 的 33 条改名/移动映射全部核对：旧名存在、新名存在、字节一致；因此 Original Tp 与 Modified Tp 是同一批 921 张篡改图的重复拷贝（仅 33 个文件名/文件夹修正），**不重复计数**，最终唯一篡改内容 921 张。
- **配对与掩码**：GT 920 PNG + 2 个列表 + 1 xlsx；920/920 解码成功、0 空掩码、0 尺寸不匹配；1 张篡改图 `Tp/Sp/Sp_D_NRN_A_cha0011_sec0011_0542.jpg` 缺对应掩码，**排除**；其余 920 张可用（copy_move 459 + splicing 461）。掩码尺寸 384×256(819)/256×384(99)/384×246(1)/334×500(1)，均与对应 Modified Tp 图像尺寸一致；EXIF orientation 仅 None/1，无方向翻转风险。1 张掩码 `Sp_D_NNN_R_cha0084_sec0061_0369_gt.png` 有 3 个中间像素（0/52/64/76/255，33034 前景），按 >127 归一为二值并记录 minor flag，保留可用。
- **操作类型识别**：使用 Modified Tp 的 `Tp/CM`（copy-move，459）与 `Tp/Sp`（splicing，461）目录，结合 GT 同目录及 `CopyMove_groundtruth_list.txt`(459)/`Splicing_groundtruth_list.txt`(461) 核验一一对应；filename correction 的 9 张 Sp→CM 与 20 张 CM→Sp 映射全部生效。
- **空间对齐核验**：对每张 Tp 以其文件名主 base id 对应 `Au` 原图做差异富集（changed_region enrichment, threshold diff>18）验证：enrichment 最小值 1.381、1%分位 6.174、中位 300.749、最大 995536.714；显著高于1说明掩码前景与真实改动区域对齐；无 weak_changed_region/weak_edge 标记。Au 800 张与 Tp 921 张的 base 关系：226 个主 base 被多张篡改图复用、206 个 base 同时出现为主/供体；选样按 base 组与 donor 组双重唯一隔离（见 §4）。
- **CASIA 选样**：正式 80 = R30 + T50（copy-move 25 / splicing 25）；候补 8 = R3 + T5（CM3/Sp2）；所有 R/T 的 base/donor 组互斥（R 不使用任何 T 主/供体 base）；无重复计数 Original Tp。
- 环境：分支 `codex/benchmark2000-inventory`；磁盘当前 `/root/autodl-tmp` 250GB，可用 **62.11GB**；数据集根约52GB；未提取大型归档，按需 read zip/tar/LMDB/parquet；仅导出2200入选标准化图片与掩码。

## 2. 主配额、实际数据集贡献与替补

### 2.1 模块×真值（正式候选 2000）

| 模块 | R | G | T | E | 合计 | 目标 |
|---|---:|---:|---:|---:|---:|---:|
| 400 整图生成标准 | 200 | 200 | 0 | 0 | 400 |
| 600 局部篡改标准 | 250 | 0 | 350 | 0 | 600 |
| 1000 跨领域泛化 | 350 | 200 | 300 | 150 | 1000 |
| **合计** | **800** | **400** | **650** | **150** | **2000** | **2000** |

候补 200：M1 40（R20/G20）、M2 60（R25/T35）、M3 100（R35/G20/T30/E15），合计 R80/G40/T65/E15，与正式集 source/base/page_group 完全互斥。

### 2.2 数据集实际贡献（正式 / 候补 / 正式 R-G-T-E）

| 数据集 | 正式 | 候补 | 正式 R/G/T/E |
|---|---:|---:|---|
| AIForge-Doc-v2 | 120 | 12 | 60/0/60/0 |
| AIGI-Bench | 90 | 9 | 40/50/0/0 |
| CASIA | 80 | 8 | 30/0/50/0 |
| COVERAGE | 60 | 6 | 25/0/35/0 |
| Chameleon | 172 | 19 | 70/102/0/0 |
| CoCoGlide | 170 | 17 | 80/0/90/0 |
| Columbia | 60 | 6 | 31/0/29/0 |
| DocTamper | 30 | 4 | 0/0/30/0 |
| EditBench | 56 | 0 | 0/0/0/56 |
| FFHQ-FM-Diffusion | 20 | 2 | 0/0/20/0 |
| FFHQ-FM-GAN | 110 | 11 | 60/0/50/0 |
| FakeFlickr | 244 | 30 | 50/40/60/94 |
| GenImage | 47 | 0 | 19/28/0/0 |
| IMD2020 | 130 | 14 | 85/0/45/0 |
| Korus | 140 | 14 | 50/0/90/0 |
| OpenForensics | 100 | 9 | 9/0/91/0 |
| Synthbuster/RAISE-1k | 120 | 13 | 70/50/0/0 |
| WildRF | 251 | 26 | 121/130/0/0 |
| **合计** | **2000** | **200** | **800/400/650/150** |

实际使用 **18 个数据集组**（`Synthbuster/RAISE-1k` 按配额表合并计1组；若拆分 Synthbuster fake 与 RAISE-1k real 为19个底层来源）。AutoSplice=0（严格隔离后替换）；CORD/MNW 未用于正式计分；DSO-1/NIST16/TGIF/TGIF2/SynthWildX 按用户要求放弃/未下载。

### 2.3 与用户配额表的差异及替补（全部记录）

1. **AutoSplice 新闻编辑 50 → 实际 0**：按“所有已知SFT训练、验证、候选、教师轨迹及LoRA实验数据”严格口径，AutoSplice 直接历史229 + SFT候选池全部2173 base 的并集覆盖 2272/2273 base，**仅剩1个 base**（`['57011']`）；即使只算 direct+train 也仅193 base。无法满足 R20+T30=50；为保证隔离，整源排除，M3 同模块同真值替补为 **FakeFlickr R20/T30=50**（unseen source groups，真实/生成底图局部编辑，记录 `quota_row=AutoSplice`、`substitution=true`、`planned_dataset=AutoSplice`、`actual_dataset=FakeFlickr`）。FakeFlickr 实际正式贡献 244（原150综合+40E专项+50替补+4 EditBench替补）。
2. **EditBench E 60→56 + FakeFlickr E 40→44**：`editbench_verification_20261128` 对 5 个生成样本（`eb_gen_015_sawfish,025_dog,029_pig,064_triangle,114_three`）做过 TruFor/agent 核验；其中4个（除064已在历史direct外）落入剩余池并被选中，按严格历史隔离排除；EditBench 剩余可用恰为56，全部用于正式 E 专项；缺少的4张 E 由 FakeFlickr E 替补（E 专项仍100=EditBench56+FakeFlickr44；E总150不变）。
3. **GenImage 47**：严格排除直接历史使用+旧 SFT train 后恰剩47（19R+28G），全部使用；所有47张 audit `no_known_use=true, old_split=test, usage_flags=[]`，**未放宽旧 SFT split**。候补无法从 GenImage 取（47已全部在正式），候补 R3+G2 替补为 WildRF（同模块整图真值，记录 substitution）。
4. **OpenForensics R9**：Val 全库仅9张 Real-only，全部用于正式 M2 R9；候补 R1 替补为 IMD2020 R1（`quota_row=OpenForensics`，记录 substitution）；OpenForensics 正式合计100（M2 80 + 人脸专项T20），候补9（T）。
5. **其他配额保持**：Columbia 60（31R/29T）、CASIA 80、COVERAGE 60、Korus 90+hardR20+extT30=140、IMD 110+hardR20=130、CoCoGlide 120+hardR20+extT30=170、FakeFlickr（244含替补）、FFHQ-FM-GAN 110（R60/T50）、FFHQ-FM-Diffusion T20、AIForge 120、DocTamper 30、WildRF 251（M1 101 +未见G30 +网络100 +困难R10 +扩展R10）、Chameleon 172（M1 92+未见G50+扩展R20+困难R10）、AIGI 90（M1 80+未见G10）、Synthbuster/RAISE 120（M1 80+未见G10+困难RAISE R20+扩展RAISE R10）。
6. **候补构成（200）**：WildRF26、Chameleon19、FakeFlickr30、CoCoGlide17、Korus14、IMD2020 14、Synthbuster/RAISE-1k 13、AIForge12、FFHQ-FM-GAN11、OpenForensics9、AIGI-Bench9、CASIA8、COVERAGE6、Columbia6、DocTamper4、FFHQ-FM-Diffusion2；合计200，R80/G40/T65/E15。
7. **历史未见来源**：跨域 M3 中来自历史未使用数据集（Chameleon/WildRF/Synthbuster·RAISE/AIGI/CoCoGlide/Korus/IMD2020）的样本精确 **400/1000**；另外600为已见数据集中的未见样本（FakeFlickr 新 source groups、EditBench 新 source ids、FFHQ/AIForge/DocTamper/OpenForensics 新 base/page groups）；两类在 truth/工作台 `history_unseen_dataset` 与 `isolation_class` 分开记录。全正式集合计历史未见数据集源 1153。

## 3. 内容、编辑类型、年代、生成器、篡改面积分布

### 3.1 内容类别 × 真值（正式实际 / 目标；差值）

| 真值 | 内容类别 | 实际 | 目标 | 差 |
|---|---|---|---:|---:|
| R | person_face | 196 | 160 | +36 |
| R | document_text | 166 | 160 | +6 |
| R | nature_animals_plants | 158 | 130 | +28 |
| R | architecture_city_transport | 120 | 110 | +10 |
| R | products_food_indoor | 138 | 120 | +18 |
| R | activity_sports_news_complex | 22 | 120 | -98 |
| G | person_face | 110 | 80 | +30 |
| G | document_text | 23 | 40 | -17 |
| G | nature_animals_plants | 120 | 80 | +40 |
| G | architecture_city_transport | 36 | 70 | -34 |
| G | products_food_indoor | 110 | 70 | +40 |
| G | activity_sports_news_complex | 1 | 60 | -59 |
| T | person_face | 231 | 130 | +101 |
| T | document_text | 154 | 140 | +14 |
| T | nature_animals_plants | 118 | 110 | +8 |
| T | architecture_city_transport | 64 | 95 | -31 |
| T | products_food_indoor | 83 | 85 | -2 |
| T | activity_sports_news_complex | 0 | 90 | -90 |
| E | person_face | 43 | 30 | +13 |
| E | document_text | 27 | 10 | +17 |
| E | nature_animals_plants | 40 | 30 | +10 |
| E | architecture_city_transport | 3 | 25 | -22 |
| E | products_food_indoor | 37 | 25 | +12 |
| E | activity_sports_news_complex | 0 | 30 | -30 |

- 总计：人物、人脸 580/400（+180）；文档、票据、海报、场景文字 370/350（+20）；风景、动物、植物 436/350（+86）；建筑、城市、交通 223/300（-77）；商品、食物、室内物品 368/300（+68）；活动、体育、新闻、复杂合成 23/300（-277）。
- **精确元数据 vs 自动估计**：仅 **686/2000** 的内容标签来自可靠元数据（CoCoGlide 73类170、EditBench prompt/object 56、AIForge+DocTamper 文档域150、OpenForensics+FFHQ 人脸域230、CASIA 文件名类别80）；其余 **1314/2000** 为离线经典特征自动预分类（ExtraTrees，5折OOF=66.74%，activity召回0、architecture召回0.2）并多数标记低置信度/待人工确认，**不是鉴伪证据、也不能当作精确人工标注**。
- **结构性偏差与解释**：T 人物231 vs 目标130 超额主要来自配额强制的精确人脸源（OpenForensics T91 + FFHQ-FM-GAN T50 + Diffusion T20 = 161 已超过 T 人物目标130），另加自动人脸预测；R/T 人物与文档精确来源充足，但 G 文档23/40、G 建筑36/70、G 活动1/60、E 建筑3/25、E 活动0/30 明显不足；活动类因自动分类器训练样本仅17且无专用元数据，自动识别不足，不能强行改标签凑配额。
- **纯AI人脸/纯AI文档与E人脸/E文档核对（按现有内容标签，自动类需人工确认）**：G 人物110（目标80，含 GenImage G 人脸检测/Chameleon/WildRF/AIGI等自动类；无专用纯AI人脸生成源，不能保证全部为纯人脸）、G 文档23（目标40，缺17；无专用纯AI文档生成器，Chameleon/WildRF/AIGI 的自动文档类需人工确认）；E 人物43（目标30）、E 文档27（目标10）均为自动/元数据组合（EditBench writing 类部分 + FakeFlickr 自动类），须人工在工作台确认数量与质量。CORD 未纳入正式计分。
- 以上按任务要求优先保持模块/RGTE/隔离约束，记录偏差，不擅自改配额。

### 3.2 年代分布（按数据集首次公开/版本年份；二级目标）

| 年代 | 正式实际 | 目标 | 差 |
|---|---:|---:|---:|
| 2000-2009 | 140 | 100 | +40 |
| 2010-2016 | 200 | 300 | -100 |
| 2017-2021 | 230 | 350 | -120 |
| 2022-2023 | 553 | 500 | +53 |
| 2024-2026 | 877 | 750 | +127 |

- 偏差由固定数据集配额的结构性年份分布导致：2000–2009（Columbia60+CASIA80=140）超出40；2010–2016（COVERAGE60+Korus140=200）缺100；2017–2021（IMD2020 130+OpenForensics100=230）缺120；2022–2023 553（+53）；2024–2026 877（+127）。候补年代：2000–2009 14、2010–2016 20、2017–2021 23、2022–2023 47、2024–2026 96。年代为二级目标，不破坏主配额；若后续需严格年代，需要调整数据集配额或获取 CASIA v1(2009)/DSO/NIST 等。

### 3.3 编辑方式与生成器分布（正式 2000）

| 编辑方式 edit_method | 数量 |
|---|---:|
| none | 840 |
| full_generation | 360 |
| face_manipulation | 91 |
| glide_inpainting | 90 |
| realistic_tampering | 90 |
| copy_move | 60 |
| gpt_image_document_edit | 60 |
| imagen_editor_inpaint | 56 |
| splicing | 54 |
| gan_face_attribute_edit | 50 |
| web_image_tampering | 45 |
| document_text_tampering | 30 |
| flux_fill | 30 |
| sdxl_inpaint | 30 |
| flux_1_dev+flux_fill | 24 |
| flux_1_dev+sdxl_inpaint | 24 |
| sd_3_5_large+flux_fill | 23 |
| sd_3_5_large+sdxl_inpaint | 23 |
| diffusion_face_edit | 20 |

关键生成器/变体细分：
- **GenImage G 28**：BigGAN6、VQDM5、ADM5、Wukong4、Midjourney3、SD14 2、SD15 2、Glide1（严格隔离47池中全部28张G，容量受严格隔离限制）。
- **Synthbuster G（含未见G+reserve）**：9生成器全部覆盖：stable-diffusion-xl 7、dalle2 6、dalle3 6、firefly 6、midjourney-v5 6、stable-diffusion-2 6、glide 5、stable-diffusion-1-3 4、stable-diffusion-1-4 4（正式50；候补5另覆盖SD1-3/SD1-4/SD2）。RAISE-1k 真实70（正式）+8（候补）。
- **WildRF 平台**：正式 reddit 107、twitter 76、facebook 68（含网络传播 row 明确覆盖 facebook R8/G10、twitter R10/G16、reddit R22/G34）；共251正式+26候补。
- **FakeFlickr 变体**：正式 R50（Flickr real original）、G40（flux_1_dev20 / sd_3_5_large20）、T60（real_rescaled × flux_fill30 / sdxl_inpaint30）、E94（flux_1_dev×flux_fill24, flux_1_dev×sdxl_inpaint24, sd_3_5_large×flux_fill23, sd_3_5_large×sdxl_inpaint23）；同一 source group 全局唯一。
- **FFHQ-FM-GAN 编辑属性**（T50）：not_smile7、female7、young6、not_surprised6、smile6、old6、male6、surprised6；Diffusion T20；FFHQ GAN pristine R60。
- **Korus 相机**：Nikon_D7000 35、Sony_A57 35、Nikon_D90 35、Canon_60D 35（正式140）。
- **AIForge 文档**（120正式=60R+60T）：xfund94、cord13、wildreceipt9、sroie4；语言 zh14、de14、ja14、fr13、it13、pt13、en13、es13、id13；doc_type receipt/form；生成器 openai-gpt-image-2。
- **DocTamper**：Testing15、SCD10、FCD5（按 mask 面积三分位轮换）；**CASIA T50**：copy-move25 / splicing25。
- **其余完整生成器分布**（正式）：
| unknown | 232 |
| camera/real | 140 |
| social_media_real | 121 |
| real | 110 |
| GLIDE | 104 |
| real/synthetic face (OpenForensics) | 100 |
| web real image | 85 |
| COCO val2017 real | 80 |
| RAISE camera | 70 |
| flux_1_dev | 68 |
| sd_3_5_large | 66 |
| 4-camera real | 60 |
| FFHQ real face | 60 |
| openai-gpt-image-2 | 60 |
| real_photo_base | 60 |
| source_document | 60 |
| Imagen Editor (Google) | 56 |
| Flickr real | 50 |
| GAN face attribute manipulation | 50 |
| web tampered image | 45 |
| camera Canon_60D | 35 |
| camera Nikon_D7000 | 35 |
| camera Nikon_D90 | 35 |
| camera Sony_A57 | 35 |
| unknown_document_tamper | 30 |
| Diffusion face edit | 20 |
| ImageNet/Real | 19 |
| Midjourney | 16 |
| DALLE-3 | 14 |
| FLUX1-dev | 9 |
| stable-diffusion-xl | 7 |
| BigGAN | 6 |
| dalle2 | 6 |
| dalle3 | 6 |
| firefly | 6 |
| midjourney-v5 | 6 |
| stable-diffusion-2 | 6 |
| ADM | 5 |
| VQDM | 5 |
| glide | 5 |
| Wukong | 4 |
| stable-diffusion-1-3 | 4 |
| stable-diffusion-1-4 | 4 |
| SD14 | 2 |
| SD15 | 2 |
| Glide | 1 |

### 3.4 掩码类型、面积、单/多区域、分辨率与格式

| 项目 | 正式 | 候补 | 目标/备注 |
|---|---:|---:|---|
| 总图像 | 2000 | 200 | R/G 1200/120 无掩码；T/E 800/80 有掩码 |
| exact_pixel_binary | 380 | 40 | CASIA/COVERAGE/FFHQ/AIForge/DocTamper/IMD/CoCo |
| exact_pixel_3level | 90 | 8 | Korus 0/128/255 原样保留，未二值化 |
| exact_pixel_request_region | 210 | 20 | FakeFlickr/EditBench 请求编辑区域 |
| polygon_rasterized | 91 | 9 | OpenForensics 人脸多边形栅格化（face-region，非精确edit mask） |
| weak_boundary_edgemask_rgb | 29 | 3 | Columbia 4色边界/区域图（弱标注，不声称精确mask/bbox IoU） |
| 小目标 <2% | 142 | 16 | 含 AIForge/DocTamper 小文字字段 |
| 中目标 2–15% | 395 | 41 | |
| 大范围 >15% | 234 | 20 | 含7张≥80%已标记待人工；无≥95% full/near-full |
| 弱标注/无面积 | 29 | 3 | Columbia 29/3 |
| 多区域掩码 | 203 | 22 | 显著连通域>1 |
| 单区域掩码 | 597 | 58 | 显著连通域≤1 |
| bbox IoU / mask IoU适用 | 771 / 771 | 77 / 77 | 排除 Columbia weak 29/3；均含 polygon rasterized91/9 |
| 原始格式 JPEG/PNG/TIFF/WEBP | 928/769/260/43 | — | 长边>2048 273张；resized正式321张/候补29张 |
| 标准化尺寸 | 长边≤2048, pixels≤2,359,296 | 同 | EXIF方向已处理（selected EXIF orientation 仅 None/1，方向变换0例；pixel consistency max MAE 3.9147） |

- 正式掩码面积分位：min0.0075%、5%=0.0977%、25%=2.975%、中位7.976%、75%=17.738%、95%=53.74%、max94.456%；reserve max60.4%。
- 正式大区域≥80%共7张（EditBench 1、FakeFlickr 2、IMD1、CoCoGlide3，最大94.46%），已列入待人工决策；无≥95% full-image mask（FakeFlickr 52 + CoCoGlide 5 全库近满掩码候选均已黑名单排除）。
- **定位真值计数回答**：T/E共800有掩码。直接像素级掩码 470 = exact_pixel_binary 380 + exact_pixel_3level 90；另有 request-region pixel mask 210（像素级请求区域）；polygon rasterized 91（OpenForensics face-region，向量转栅格）；weak boundary edgemask 29（Columbia，不可作精确像素真值）。若按“可用于 mask/bbox IoU 的定位真值”计为 **771/800**（含 polygon rasterized，不含弱边界）；严格直接像素掩码470（+请求区域210）。

## 4. 严格隔离、去重与近重复

### 4.1 选样前黑名单排除（348个候选，原因分类）

| 原因 | 排除候选数 |
|---|---:|
| Chameleon real 与 GenImage Real 1000 UUID 完全相同（跨数据集底图复用） | 95 |
| FakeFlickr 掩码面积≥95%（全图/近满掩码，非局部） | 52 |
| IMD2020 重复 original 文件夹合并/重复原始图簇 | 51（50 folder merge + 1 原始图簇） |
| WildRF raw-byte 重复簇（reddit/twitter 相邻重复文件） | 75 |
| Columbia 历史衍生开发集（columbia_uncompressed_20261201 / columbia_b7_20261202） | 25 |
| Columbia 正式内部疑似同源对（canonxt T 替换） | 1 |
| FFHQ-FM GAN/Diffusion 历史使用 ID 并集（跨变体底图复用） | 22 |
| OpenForensics Val 与历史 eval/pilot50 视觉重复（不同文件名） | 15 |
| EditBench verification-5 已 TruFor/agent 处理 | 4 |
| Synthbuster/RAISE-1k raw-byte 重复簇 | 3 |
| CoCoGlide 掩码面积≥95%（全图/近满） | 5 |

- 另：CASIA 1张缺 mask 篡改图排除；Original Tp 921张重复拷贝不计数；AutoSplice 2272 base 历史/SFT候选覆盖后整源排除；§14.200.1 历史直接重叠源（GenImage 1198、MNW155、AutoSplice229、Columbia70、EditBench60、FakeFlickr85、COVERAGE30、OpenForensics18、DocTamper18、CORD14、FFHQ-Diffusion24、FFHQ-GAN30、AIForge18）均已排除/隔离。
- **§14.200.1 遗漏的新发现**：① Chameleon real 14864 含 GenImage Real 1000 全部 UUID（精确同图）；②Columbia 两个开发目录33个 stem（其中25个不在原direct70）；③ EditBench verification-5 中4张原被划为剩余池；④ FFHQ GAN/Diffusion 历史使用ID并集54，跨变体1张被选中；⑤ OpenForensics Val 存在15张与历史 eval/pilot50 近似重复（不同文件名，dHash0-2/phash0-6）；⑥ FakeFlickr/CoCoGlide 有全图掩码。以上全部已加入黑名单并重新选样，已写入 KNOW_ISSUES。

### 4.2 全量检查结果（2200正式+候补）

- **标准化一致性**：2200/2200 通过；raw source SHA 重读全部一致；standardized SHA 全部一致；尺寸限制全部通过；方向全部一致；解码像素一致性 MAE_128 mean **0.3303**、max **3.9147**（阈值8.0），0失败。
- **掩码文件校验**：0失败（文件存在、SHA、尺寸、binary mask 非空/面积漂移≤0.01）。
- **精确哈希重复**：正式+候补内 raw SHA 重复组 **0**，standardized SHA 重复组 **0**；对历史 18,405 张参考图精确重叠：意外 **0**；同源参考 **47条**（GenImage 47 张严格隔离样本与旧 split_v2 参考同源；全部 audit no_known_use=true/old_split=test/usage_flags=[]，属于配额明确保留的严格隔离集合，非历史模型使用）。历史库包括 orig60/history200/pilot50/eval30/eval260 raw+std、SFT split_v2 全部、GenImage audit known_use 967、AutoSplice q95 5842、Columbia dev50、EditBench verification10、SFT trial/LoRA/候选清单扫描630等。
- **正式 vs 候补**：source/base/page_group 全互斥；near-dup formal-reserve 对 **0**；exact hash 重复0。
- **候补内部**：near-dup 对0。
- **正式内部疑似近重复**：1对（AIForge-Doc-v2 `000003975:T` vs `000003968:T`，xfund_01075 vs xfund_01059；dHash2/aHash0/pHash2，幅面一致，不同 XFUND 表单源，像素MAE 7.23/差异>10像素6.68%）；已标记待人工，**未自动认定为重复/未自动替换**。
- **正式 vs 历史疑似近重复**：6条记录=1张样本（AIForge `000004039:T`/xfund_01273 vs 历史 xfund_00662，pHash14、dHash4、aHash3；不同 XFUND 模板/字段页，模板相似），已标记待人工，非精确重复。
- **跨模块/跨数据集**：选样时强制同一 source/base/page_group 仅一样本；Korus/RAISE 12个共享 RAISE stem 通过 Korus 先排除；FFHQ 354共享ID经 union 黑名单与统一 source_key；FakeFlickr 同源多版本跨 R/G/T/E 唯一；AutoSplice 0；AIForge page_group 唯一；IMD 同 folder 唯一；CoCoGlide 同 ID 唯一；GenImage Real 与 Chameleon 重叠已排除。
- **残留风险**：① 未对全部数十万原始池做全局 pHash，仅对入选2200做了完整两两筛查与历史18405参考筛查；② AIForge xfund 模板文档视觉相似，哈希近似可能误报（已留人工）；③ Columbia 无官方 auth/spliced 同源映射，除已发现近重复对外，仍可能存在底图组件级弱关联；④ Chameleon/WildRF 无内容标签和源ID，内容分类为自动；⑤ GenImage 47 在旧 test split 参考中（audit无使用）；⑥ 未运行鉴伪模型，不评估“检测难易”筛选。

## 5. 自动检查、待人工决策与工作台

- 自动检查（与人工审核分开记录）：正式 pass **746**、pass_with_notes **722**、needs_human **532**；候补 pass 68、pass_with_notes 75、needs_human 57。
- **自动待人工决策**：正式 **532** 张 + 候补 **57** 张 = **589** 张（工作台“待人工决策”页集中浏览，全部2200仍可浏览）。原因（可多重）：
  - 正式：`content_class_auto_very_low_confidence` 520、`mask_large_or_full_region_ge80pct` 7、`near_duplicate_suspected` 3、`image_very_dark` 2、`image_very_bright_non_document` 1（532唯一）。
  - 候补：`content_class_auto_very_low_confidence` 57。
  - 提示但非待人工：mask_multi_region（正式203/候补22）、mask_very_small（信息性小目标，主要AIForge/DocTamper文字字段）、AIForge白底文档 very_bright 18+2（正常票据/表单）、Columbia弱边界29/3。
- 工作台功能：静态离线 HTML+JS（file://双击可用，无外网/CDN）；首页总览（数量、数据集、模块R/G/T/E、内容、年代、配额差、隔离、掩码质量、待人工与审核进度）；高密度卡片（desktop默认缩略图200px一行6-8张，可160–420px调节，分页40/60/100/200，支持虚拟滚动不依赖）；点击查看1024px大图、GT掩码、半透明叠加、编辑区域裁剪；有参考图时并排（参考图标注“不进入模型输入”，仅T/E可用530+52张）；筛选/搜索：角色/模块/数据集/RGTE/内容/年代/编辑方式/掩码类型/面积分档与min-max百分比/历史未见/风险异常/人工状态/sample_id·source_id·dataset·编辑方式·备注；审核操作：通过/需替换/真值存疑/掩码存疑/内容分类调整/待进一步确认/备注；localStorage保存、JSON/CSV导入导出；正式样本可选同类候补并记录建议替换关系，不自动改正式清单。
- 工作台验证：`PASS`（Node纯逻辑：筛选/搜索/分页/存储/导入导出/替换建议）、`PASS`（DOM stub：初始化/总览/切页/60卡/打开详情/状态保存），ZIP CRC无坏成员、7594文件与目录一致、asset refs 7590全部存在。人工审核初始全未审（human_reviewed=0），等待用户审核。
- 工作台位置/大小/SHA-256：
  - 目录：`/root/autodl-tmp/innovation_project/dataset/benchmark2000_v1_candidate/review/workbench`（394.65MB，assets 7590个文件，389.98MB）
  - 独立ZIP：`/root/autodl-tmp/innovation_project/dataset/benchmark2000_v1_candidate/review/benchmark2000_review_workbench_20261226.zip`
  - ZIP大小：**385904007 B（385.9 MB）**；SHA-256：**021c5aef67a88ada1f15044d831e10e56fa0c6b0abb0ad2ccfba9f98794b5787**（校验文件 `/root/autodl-tmp/innovation_project/dataset/benchmark2000_v1_candidate/review/benchmark2000_review_workbench_20261226.zip.sha256`）
  - 目录含 `index.html`(8,460B)、`app.js`(40,395B)、`data.js`(4,622,366B)、`README.txt`、`assets/`（thumb2200、large2200、mask880、overlay880、crop848、ref582）。

## 6. 数据目录、可复现性与磁盘

- 候选目录结构：`dataset/benchmark2000_v1_candidate/{README.md,inputs.json,truth.json,images/,masks/,reserve/{images,masks,inputs.json,truth.json},manifests/{candidate_manifest.csv/json,reserve_manifest.csv/json,preprocessing_manifest.csv,isolation_report.json,distribution_summary.csv/json,mask_validation_report.json,review_status.json,batches.json,workbench_summary.json},offline/source_provenance.json,review/,analysis/}`。
- 模型可见 `inputs.json` 仅含 `sample_id,image,batch,order`（正式2000，100批×20；`reserve/inputs.json` 仅 sample_id,image,reserve_order）；数据集/真值/来源/掩码/编辑类型全部仅存放在离线 `truth.json`/manifest/offline，不得作为模型输入。
- 分批次优：100批每批精确4 M1+6 M2+10 M3；每批R8/G4固定，50批T7E1+50批T6E2；A/B×P1/P2四组合各25批；各(模块,真值)样本按数据集round-robin再批内shuffle。每批20张且各模块/真值精确匹配。
- 复现脚本（固定seed 20261226）在 `sft_data/benchmark2000_selection_14200_2_20261226/scripts/`：stage0_casia…、source_providers…、stage2_select…、build_blacklist…、stage3_standardize…、stage4a_collect_history…、stage4b_isolation…、stage5a_manifests…、stage5b_workbench…、validate_workbench*.js；运行日志在 analysis/*.log；工作缓存 `work/` 不入 Git。
- 数据大小：正式images 2000=587.5MB、masks800=4.0MB；reserve images200=59.0MB、masks80=0.4MB；整个candidate目录约1382.4MB（1.4GB级，含工作台assets/zip）。**当前 `/root/autodl-tmp` 可用 62.11GB**（250GB盘，已用约188GB）。
- **七组评测容量结论**：此前按260图实测推算的2000图七组（A–G）+三专家缓存+工作台/分析：现实约 **31.7GB**、保守约 **50.0GB**（标准化输入约0.73GB已在候选images中；专家缓存+测量约17.6GB；七组现实12.4GB/保守30.4GB；审核分析1.7GB）。当前可用 **62.11GB** 可覆盖现实与保守估计（保守余量约12.1GB），但低于此前建议的65GB安全余量；若同时保留其他大型缓存/结果，仍建议清理或扩容后再启动七组评测。本轮未运行任何模型/专家，未实际生成专家缓存或七组轨迹。

## 7. 停止点与待用户审核事项

1. 本轮完成 §14.200.2 数据准备并停止；**不冻结测试集、不启动鉴伪模型/专家推理、不根据检测结果筛选、不做SFT、不合并main**。
2. 请用户审核：① 是否接受 AutoSplice 整源排除及 FakeFlickr R20/T30 替补（或改为允许使用候选池剩余193/1 base）；② 是否接受 EditBench 60→56 与 FakeFlickr E+4、GenImage/OpenForensics 候补跨数据集替补；③ 工作台内需人工决策的正式532+候补57张（重点是内容低置信度、7张≥80%大区域掩码、3张AIForge疑似模板近重复）；④ 内容二级目标的偏差（人物/文档/人脸与活动/建筑等自动分类）；⑤ 年代偏差及是否调整配额/补获取；⑥ 审核完成并导出审核结果后，另立步骤冻结正式测试集与进入七组评测。
3. 所有标注（含自动内容分类、掩码精度、polygon/weak边界差异、历史未见类别、替补记录）已在每张样本的 `truth.json`、manifest、review_status.json 与工作台中可追溯。



## §14.200.3 本地视觉预审同步、替换/候补补齐与正式冻结更新（2026-12-26T19:03:15+08:00）

- **冻结状态**：`FROZEN`，`dataset/benchmark2000_v1/`；正式2000 + 独立候补200；原候选目录 `dataset/benchmark2000_v1_candidate/` 保留；Base/运行时/鉴伪策略未改，未启动任何模型/专家/SFT/七组评测/合并main。完整契约、逐项映射、哈希与口径见根目录/冻结目录 `BENCHMARK2000_FROZEN.md`。
- **视觉预审**：决策包验证通过（ZIP CRC OK；manifest SHA candidate `8777445e…f1af` / reserve `5564f65e…87ce` 匹配；2200行 sample_id/role/truth 匹配；20决策图片SHA匹配）；全部2200同步本地视觉预审分类并保留原自动分类与决策记录；正式视觉分布严格保持人物468/文档218/自然332/建筑336/商品311/活动335；auto→visual变化1184。
- **决策与替换**：20项决策全部落地（16 replace/3 keep_separate_localization/1 retire_reserve）；正式替换29=16决策+13额外Columbia精确auth-tile同源去重；其中22来自原候补升正式、7原始池新增raw；候补停用4、升正式22、补齐26 raw，候补仍200；3个decision preferred因额外donor去重被覆盖并记录理由。
- **Columbia组件复核**：180 splc背景180/180直接像素精确对应auth-tile；patch175/180 SIFT映射（未映射5张均未入选）；最终入选Columbia42张（正式39/候补3）使用56个auth-tile全部唯一，最终T两两SIFT≥40为0；额外处理地砖背景两组、donor `kodakdcs330_02/03_sub_01`、`canonxt_05_sub_04`、`kodakdcs330_01_sub_01`、R #1964与T #1996 donor同源、候补R #2195与T #1972 donor同源；14+?保留不同相机/不同tile关系不强行排除。
- **AIForge/DocTamper**：AIForge最终131张6对SIFT≥60全为同模板/logo/栏目（不同填写内容，保留披露）；DocTamper最终35张0对；候补补齐筛选中发现并排除FCD_000000002同版面（与正式FCD_000000539 206 inliers/0.703）后改用SCD_000016841（最大4 inliers）。
- **最终配额/分布**：正式R800/G400/T650/E150，候补R80/G40/T65/E15；模块/批次/槽位保持；正式数据集来源18组（WildRF251、FakeFlickr244、CoCoGlide178、Chameleon172、Korus142、IMD2020132、AIForge120、SynthRAISE120、FFHQ-GAN110、OpenForensics100、AIGI90、CASIA83、COVERAGE66、EditBench56、GenImage47、Columbia39、DocTamper30、FFHQ-Diff20）；候补来源见FROZEN表；历史未见来源正式1168/候补129。
- **验收**：2200一致性0失败（MAE mean0.3367/max3.9147）、mask文件0失败、raw/std重复0、内部/formal-reserve近重复0、历史18405精确意外0（同源47 GenImage严格隔离test旧口径）、历史疑似近重复6行=1张AIForge模板（`36a46eaa56aab417cd3a`）待人工、source/base/donor重复组0、匿名标签泄露0、GenImage47 SHA不变；33新raw全部视觉预审、21新T掩码对齐检查；工作台逻辑+DOM验证PASS。
- **掩码/定位**：正式 masks800=binary393+3level92+request210+polygon91+weak14；候补80=binary45+3level6+request20+polygon9；七类口径：总体/局部分类2000（候补200）、直接像素485、请求区域210、人脸polygon91、Columbia弱边界14、IMD观察3；主bbox/mask IoU分母正式783/候补80；IMD3（099915fb、e369cea0、722fdb68）保留原图/原掩码/分类，仅观察子集。
- **冻结工作台**：`dataset/benchmark2000_v1/review/benchmark2000_frozen_review_workbench_20261226.zip` 388,187,797 B，SHA-256 `a72f27a265500a4dffbcbbfe342508e64f158cafb16934a8ff92cfff432216d5`；新增替换前后对照59条、§14.200.3变更筛选、定位口径筛选、冻结状态/最终分布/来源/定位口径面板；原视觉预审/决策依据保留；验证报告在 `dataset/benchmark2000_v1/analysis/`。
- **产物**：`sft_data/benchmark2000_freeze_14200_3_20261226/`（scripts/work/analysis）；冻结目录含 images/masks/reserve/manifests/offline/analysis/review/inputs.json/truth.json/`BENCHMARK2000_FROZEN.md`/SHA256SUMS；大型资产留云端不入 Git；根文档 `BENCHMARK2000_FROZEN.md` 新增，PLAN/INVENTORY/SELECTION_REPORT/KNOWN_ISSUES/plan/operation_log 已更新。
