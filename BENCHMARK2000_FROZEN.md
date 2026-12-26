# BENCHMARK2000_FROZEN — §14.200.3 正式冻结测试集（2000）与独立候补（200）

- **冻结状态**：`FROZEN`（2026-12-26，§14.200.3；验收通过后直接冻结）
- **正式冻结目录**：`dataset/benchmark2000_v1/`
- **原始候选目录（保留，不再修改）**：`dataset/benchmark2000_v1_candidate/`
- **正式 Base / 运行时**：保持 §14.199.11 不变（Base commit `ff2f5370`；main `a6138164`）
- **边界**：本轮仅完成数据冻结；未启动 MLLM、专家推理、七组评测或 SFT；未修改鉴伪策略；未合并 main。
- **样本量**：正式 2000 + 独立候补 200 = 2200；候补独立保存，**不计正式成绩**。正式冻结后所有后续评测必须使用同一 `inputs.json`、`truth.json`、`sample_id`、批次与掩码。

## 1. 固定评测接口与冻结文件

- `inputs.json`（正式，匿名）：2000 条，字段仅 `sample_id` / `image` / `batch` / `order`；`sample_id = sha256(standardized JPEG-q95)[:20]`；无 dataset/truth/content/mask/source 字段（标签泄露检查 0 违规）。
- `truth.json`（正式，离线真值）：2000 条，含 overall/local 真值、R/G/T/E、mask、visual pre-review、原自动分类、委托决策、替换映射、定位适用范围；`reserve/truth.json` 200 条，结构相同。
- `images/` 2000 张（JPEG-q95，EXIF 方向已应用，长边≤2048，总像素≤2,359,296，必要时 LANCZOS 缩放一次）；`masks/` 800 张（最近邻同步缩放）；`reserve/images/` 200；`reserve/masks/` 80。
- `manifests/batches.json`：100 批×20 张；原位保留 §14.200.2 的 batch/order 槽位，替换样本继承原槽位。每批固定 4 M1 + 6 M2 + 10 M3，真值固定 R8/G4，50 批 T7E1 + 50 批 T6E2；模块/真值平衡不变。
- `manifests/`：`candidate_manifest.csv/json`、`reserve_manifest.csv/json`、`preprocessing_manifest.csv`、`mask_validation_report.json`、`localization_scope_report.json`、`isolation_report.json`、`distribution_summary.csv/json`、`replacement_mapping.csv/json`、`decision_application.json`、`content_classification_report.json`、`review_status.json`、`workbench_summary.json`。
- `offline/source_provenance.json`：2200 条脱离网络的原始/掩码来源描述、元数据、视觉预审与替换记录。
- `analysis/`：决策包校验、冻结统计摘要、Columbia 组件底图映射、额外 SIFT 审计、掩码/定位报告、工作台逻辑与 DOM 验证等轻量报告。
- `review/`：冻结版离线审核工作台及独立 ZIP（见 §8）。
- `SHA256SUMS`：本目录内所有文件（除 `SHA256SUMS` 自身）的 SHA-256（相对路径）。
- 关键文件 SHA-256：
  - `manifests/candidate_manifest.csv`: `f87616e86fc4f7cde6fed3a29cd0d2743d464feab1e69eee95a40b8a77b14132`（1707239 B）
  - `manifests/reserve_manifest.csv`: `ed744fb1551fe8ca937a8f853775a0f51e383b050025c5ea01613487c38166b4`（176190 B）
  - `truth.json`: `d6dc25241065b216dc1978dd00e78bcb69f9faa812a5d06d4ab5a76f4ec5d770`（9173093 B）
  - `inputs.json`: `99a5afcb32a52d4e3dd908217e57e18a5302a6c8488390a8e4ca6be8d291851a`（240943 B）
  - `manifests/isolation_report.json`: `c1e635d1698c387c9fb173c0dba7d08d67000fbeea4f2ec8b6cd3a52eb83e8d6`（143886 B）
  - `review/benchmark2000_frozen_review_workbench_20261226.zip`: `a72f27a265500a4dffbcbbfe342508e64f158cafb16934a8ff92cfff432216d5`（388187797 B）

## 2. 本地视觉预审同步与内容分类

- 已核对决策包 `dataset/benchmark2000_local_decisions.zip`：ZIP CRC 通过；`resolved20.json` 的 `manifest_sha256` 与 candidate/reserve manifest CSV 完全一致（`candidate=8777445e0ebfcb1a03026bd8f832412e6118c8d563e19a5ae115456f11c5f1af`，`reserve=5564f65e21affb8e306a4025db2c0b026bb0225977a50c7b585e27bd071187ce`）；`resolved2200.csv` 2200 行 sample_id 与候选/真值完全匹配；20 条决策 sha256 与候选标准化图片文件 SHA-256 全部一致；按 `sample_id` 关联，不依赖文件顺序。
- 全部 2200 条已同步本地视觉预审分类：正式分布严格为 **人物/人脸 468、文档 218、风景动物植物 332、建筑城市交通 336、商品食物室内 311、活动体育新闻复杂 335**（与用户认可分布一致）；候补最终分布：人物 49、文档 20、自然 30、建筑 30、商品 29、活动 42。
- 字段分离保留来源：`content_class/content_label/content_source`（最终本地视觉预审，`local_visual_pre_review_14200_3`；33 张新增 raw 为 `assistant_visual_pre_review_14200_3`）、`auto_content_class/auto_content_label/auto_content_confidence/auto_content_source/auto_content_flags`（原自动分类/元数据分类）、`visual_pre_review`（changed/note/decision/mean_luma/std_luma 等）、`delegated_decision`（20 项委托决策完整记录）。候选 manifest 中原自动分类与 resolved2200 `original_class` 对比差异 0；auto→visual 类别变化共 **1184** 张。
- 内容分类调整**不改变** R/G/T/E、总体真值、局部真值、掩码、sample_id 或批次；正式 29 个替换槽位均按原槽位视觉内容类别匹配（最终正式视觉分布保持不变）。

## 3. 20 项委托决策执行结果

动作统计：`replace=16`、`keep_separate_localization=3`、`retire_reserve=1`；全部 `applied=true`。完整记录见 `manifests/decision_application.json`。

| workbench index | sample_id(10) | dataset | 模块 | 真值 | 动作 | 分组 | 执行结果 | preferred/备注 |
|---:|---|---|---|---|---|---|---|---|
| 554 | 3b62a462f0 | AIForge-Doc-v2 | M3 | T | replace | 同一表单的两次编辑 | 6e5513db AIForge-Doc-v2 | 保留#512→83d70e24 |
| 585 | 3f8ec19d14 | DocTamper | M3 | T | replace | DocTamper 同段文字与相近裁剪 | 3496dc83 DocTamper | 保留#582→083977dd |
| 586 | a2354591ed | DocTamper | M3 | T | replace | DocTamper 同段文字与相近裁剪 | 4a929431 DocTamper | 保留#584→7f599314 |
| 1149 | 099915fbce | IMD2020 | M2 | T | keep_separate_localization | IMD2020 定位范围 | 保留原图/掩码/分类；bbox/mask IoU 仅观察子集 | IMD2020定位歧义 |
| 1160 | e369cea0d3 | IMD2020 | M2 | T | keep_separate_localization | IMD2020 定位范围 | 保留原图/掩码/分类；bbox/mask IoU 仅观察子集 | IMD2020定位歧义 |
| 1177 | 722fdb68b2 | IMD2020 | M2 | T | keep_separate_localization | IMD2020 定位范围 | 保留原图/掩码/分类；bbox/mask IoU 仅观察子集 | IMD2020定位歧义 |
| 1942 | 5fb8333f7a | Columbia | M2 | R | replace | Columbia 原图与拼接图共享背景 | 33ac7345 COVERAGE | 保留#1971→e994dead |
| 1943 | f54da0af60 | Columbia | M2 | R | replace | Columbia 原图与拼接图共享背景 | e3c1a2fd Columbia | 保留#1981→03ac299f |
| 1949 | 4c2aa362cc | Columbia | M2 | R | replace | Columbia 原图与拼接图共享背景 | 3c8346fa CASIA | 保留#1982→80e64efd |
| 1952 | 6453bd2c5b | Columbia | M2 | R | replace | 低信息量真实对照 | 25ee3bc0 CoCoGlide | 无preferred |
| 1955 | 368be90d53 | Columbia | M2 | R | replace | Columbia 原图与拼接图共享背景 | a03a8d60 Columbia | 保留#1997→309b2634 |
| 1959 | 1f168783a9 | Columbia | M2 | R | replace | Columbia 原图与拼接图共享背景 | 241ed314 Columbia | 保留#1988→89ef2c04（被额外去重移除，见下） |
| 1960 | 163341214b | Columbia | M2 | R | replace | Columbia 原图与拼接图共享背景 | 1ca983c4 COVERAGE | 保留#1995→1a788d82（被额外去重移除，见下） |
| 1963 | bda04b83b9 | Columbia | M2 | R | replace | Columbia 原图与拼接图共享背景 | a5181f1a Columbia | 保留#1990→2d97f2de（被额外去重移除，见下） |
| 1968 | 7ea28c53e8 | Columbia | M2 | R | replace | 低信息量真实对照 | a3c2ff3b CoCoGlide | 保留#1958→24d4d6e7 |
| 1983 | 427f0b1417 | Columbia | M2 | T | replace | Columbia 多张拼接图共享背景 | fdb75499 COVERAGE | 保留#1974→807c45ab |
| 1984 | 0cc0147a45 | Columbia | M2 | T | replace | Columbia 多张拼接图共享背景 | 780bcd13 CoCoGlide | 保留#1973→fac5c319 |
| 1986 | a45bbfc051 | Columbia | M2 | T | replace | Columbia 多张拼接图共享背景 | 3ae5eba2 Columbia | 保留#1975→b549f92a |
| 1989 | 29220686ab | Columbia | M2 | T | replace | Columbia 多张拼接图共享背景 | 73859a65 CASIA | 保留#1985→26166274 |
| 2194 | 040d36830d | Columbia | M2 | R | retire_reserve | 低信息量真实对照 | 停用并补齐 | preferred #1958→24d4d6e7 |

- **16 张正式替换**已全部执行并替换为新样本（AIForge-Doc-v2 1、DocTamper 2、Columbia 9 R + 4 T）；正式替换优先使用原候补（22/29），候补/同内容不足时从原始剩余池抽取（7/29）。
- **IMD2020 3 张定位歧义观察样本**全部保留原图、原始 GT 掩码、总体/局部分类真值，`bbox_iou_applicable=false`、`mask_iou_applicable=false`（主定位指标），另列观察子集：
- `e369cea0d3f1fda8ec3d` · batch 40 / order 12 · mask_kind=exact_pixel_binary · mask_area_ratio=0.031427 · bbox/mask IoU main=False/False · observation=True/True · classification overall/local=True/True
- `099915fbce2c3bb7f845` · batch 65 / order 9 · mask_kind=exact_pixel_binary · mask_area_ratio=0.286945 · bbox/mask IoU main=False/False · observation=True/True · classification overall/local=True/True
- `722fdb68b230a4b93d75` · batch 70 / order 18 · mask_kind=exact_pixel_binary · mask_area_ratio=0.882603 · bbox/mask IoU main=False/False · observation=True/True · classification overall/local=True/True
- **候补停用1张**（#2194 `040d36830d`，木纹重复背景）已停用并由 26 张候补补齐中的新样本按原 `reserve_order` 槽位补齐。
- **3 个 decision preferred 样本被额外同源去重覆盖**（原因均为该 preferred 样本本身是 Columbia 额外 exact auth-tile 重复，严格去重保留另一组 preferred；不是未执行原决策，替换仍按原决策执行）：
  - #1959 决策 preferred #1988（`89ef2c04`）camera2 donor `kodakdcs330_02_sub_01` 与保留的 #1973（`fac5c319`，为 #1984 决策 preferred）冲突 → 保留 #1973，移除 #1988。
  - #1960 决策 preferred #1995（`1a788d82`）同时与保留的 #1981（`03ac299f`，为 #1943 决策 preferred）donor `kodakdcs330_03_sub_01` 及 #1993（`24333933`）背景 `canonxt_14_sub_04` 冲突 → 保留 #1981/#1993，移除 #1995。
  - #1963 决策 preferred #1990（`2d97f2de`）donor `canonxt_05_sub_04` 与保留的 #1974（`807c45ab`，为 #1983 决策 preferred）冲突 → 保留 #1974，移除 #1990。

## 4. Columbia 组件级同源复核（额外处理清单与理由）

- 已建立 180 张 `4cam_splc` 的 auth-tile 组件级映射（`analysis/columbia_splc_source_map_full_14200_3.json`）：
  - 背景（camera1）：以 spliced edgemask 红区对 183 张 auth tiles 做直接像素差匹配，**180/180** 背景来源精确匹配（median abs diff ≤2，绝大多数为 0）。
  - 贴入区域（camera2）：SIFT+RANSAC 对预期相机 auth tiles 匹配，**175/180** 有高置信映射；5 张低纹理原图未唯一映射（均为未入选池样本；最终入选的全部 Columbia T 均有完整 camera1/camera2 映射）。
- 最终入选 Columbia **42 张**（正式 39 = 25 R + 14 T；候补 3 = 3 R）。所有入选样本使用的 **56 个 auth tile 全部全局唯一**（R 自身 tile；T 的 background tile + patch donor tile；正式+候补合并不重复），`columbia_component_isolation.auth_tile_duplicate_groups_n=0`；最终 14 张 T 两两 SIFT 无≥40 inliers 对（`extra_quality_audit.columbia_final_source_and_sift_audit.pairs_n=0`），无同底图/同局部补丁复用残留。
- 在 20 项决策之外，额外发现并处理的同底图/同源冲突（共额外移除 **13 张正式**（12 T + 1 R）、停用 **3 张候补**；均已替换/补齐并记录映射）：
  - 地砖两组背景复用（决策遗留）：canong3_02_sub_07 组保留决策 preferred #1982（`80e64efd`），移除 #1978（`8db97818`）；canong3_02_sub_09 组保留最早 #1979（`84dfb66b`），移除 #1980（`5cc74ae8`）、#1991（`0ece463c`），候补 #2197（`47e1f773`）停用。
  - camera2 donor 复用组（同贴入底图裁片，局部像素重合）：donor `kodakdcs330_02_sub_01` 组保留 #1973，移除 #1976/#1977/#1988；donor `kodakdcs330_03_sub_01` 组保留 #1981，移除 #1987/#1992/#1994/#1995 及候补 #2198 停用；donor `canonxt_05_sub_04` 组保留 #1974，移除 #1990；donor `kodakdcs330_01_sub_01` 组保留 #1985，移除 #1999。
  - R 原图与 T patch donor 完全同源：正式 R #1964（`7ff080db1c7a271e4c61`，`canonxt_08_sub_04`）与正式 T #1996 的 camera2 donor 相同 → 保留 T #1996，移除 R #1964；候补 R #2195（`b4cb930a`，`canonxt_08_sub_05`）与正式 T #1972 的 camera2 donor 相同 → 停用候补 #2195。
  - 其余保留的 Columbia 同物理场景/不同相机/不同 tile 关系未被一律排除（没有 exact auth-tile 复用，符合“相同建筑不同机位不必一律排除”）。

| 正式槽位 batch/order | 旧 sample_id(10) | 旧 source_id | 真值 | 内容 | 新数据集 | 新 sample_id | 新 sample_id(8) |
|---|---|---|---|---|---|---|---:|---|
| 50/17 | 8db978186f | canong3_kodakdcs330_sub_26 | T | products_food_indoor | CoCoGlide | a1814d445d | a1814d44 |
| 53/19 | 5cc74ae88a | canong3_canonxt_sub_22 | T | products_food_indoor | CoCoGlide | 6a91afab74 | 6a91afab |
| 8/19 | 0ece463c63 | canong3_nikond70_sub_08 | T | architecture_city_transport | Korus | ead64359d0 | ead64359 |
| 57/12 | 5ffab74657 | canong3_kodakdcs330_sub_19 | T | products_food_indoor | CoCoGlide | fbce288b1f | fbce288b |
| 16/2 | e10ae70bf5 | canong3_kodakdcs330_sub_11 | T | products_food_indoor | COVERAGE | e977bf6010 | e977bf60 |
| 38/15 | 89ef2c0417 | nikond70_kodakdcs330_sub_17 | T | document_text | CoCoGlide | 27a038dfb8 | 27a038df |
| 11/9 | 2f705026e8 | canonxt_kodakdcs330_sub_29 | T | products_food_indoor | CoCoGlide | 9f7be2c1d0 | 9f7be2c1 |
| 24/20 | e73043a6c9 | canonxt_kodakdcs330_sub_30 | T | architecture_city_transport | CASIA | 8066b3f621 | 8066b3f6 |
| 10/11 | 139d1f12d6 | canonxt_kodakdcs330_sub_25 | T | architecture_city_transport | Korus | 1038a375de | 1038a375 |
| 46/12 | 1a788d8264 | canonxt_kodakdcs330_sub_23 | T | products_food_indoor | COVERAGE | e3cc3b1d90 | e3cc3b1d |
| 51/17 | 2d97f2ded9 | nikond70_canonxt_sub_10 | T | document_text | IMD2020 | 0b8d67c844 | 0b8d67c8 |
| 18/13 | 78e0aa708f | canong3_kodakdcs330_sub_07 | T | products_food_indoor | COVERAGE | e695817089 | e6958170 |
| 71/10 | 7ff080db1c | canonxt_08_sub_04 | R | nature_animals_plants | IMD2020 | c131d55c15 | c131d55c |

- AIForge/DocTamper 额外复核（最终集合）：AIForge-Doc-v2 131 张（正式 120 + 候补 11）SIFT≥60 inliers 共 6 对，全部为 XFUND/wildreceipt 相同模板/logo/栏目区域（不同 page_group 或 R-T 模板重合，pHash 距离高/填充内容不同；按用户规则“相同模板但填写内容不同不必一律排除”保留并记录）；DocTamper 35 张（正式 30 + 候补 5）SIFT≥60 inliers 共 **0** 对。原候选 DocTamper 候补补齐曾筛出 `FCD_000000002` 与正式 `FCD_000000539`（206 inliers / 0.703 面积/同段文字不同裁剪）同版面重复，已在冻结前替换为 `SCD_000016841`（对全部正式/候补最大 inliers=4，mask area=0.0134），最终 DocTamper 近重对数 0。

## 5. 替换、候补补齐与最终分布

- 正式替换 **29 张** = 16 项委托决策正式替换 + 13 张额外 Columbia 精确 auth-tile 同源去重；其中 **22 张来自原候补升正式**（保持其原视觉预审/掩码/真值，更新为正式槽位），**7 张来自原始剩余池新增 raw**（Columbia R 文档/公告栏 4 + CoCoGlide T 食物 3；均完成视觉预审、标准化与掩码对齐检查）。
- 候补停用 **4 张**（1 项决策停用 + 3 张额外 Columbia 去重）；原候补升正式消耗 **22 张**；**26 张原始剩余池新 raw** 按空出的 `reserve_order` 槽位补齐（M2 R 8、M2 T 15、M3 T 3）；候补最终仍为 200 张，模块/真值配额精确不变。
- 新增 raw 总计 **33 张**（正式 7 + 候补 26）；T 类新增 21 张均有精确/二值掩码并通过叠加/bbox 对齐目视检查；R 类 12 张无掩码。视觉预审来源均为 `assistant_visual_pre_review_14200_3`。完整逐项映射见 `manifests/replacement_mapping.csv`（59 条：正式替换 29、候补升正式 22 已并入正式替换行、候补补齐 26、候补停用 4）。

### 5.1 最终配额

- 正式：R 800 / G 400 / T 650 / E 150；模块 M1 400（R200/G200）、M2 600（R250/T350）、M3 1000（R350/G200/T300/E150）；100 批×20，批次槽位/模块/真值模式保持。
- 候补：R 80 / G 40 / T 65 / E 15；M1 40（R20/G20）、M2 60（R25/T35）、M3 100（R35/G20/T30/E15）。
- 跨域历史未见数据集：正式 **1168**（≥400 要求满足）；候补 **129**。

### 5.2 正式/候补内容视觉分类分布（最终）

| 内容类别 | 正式 | 候补 | 用户认可正式分布 |
|---|---:|---:|---:|
| 人物、人脸 | 468 | 49 | 468 |
| 文档、票据、海报、场景文字 | 218 | 20 | 218 |
| 风景、动物、植物 | 332 | 30 | 332 |
| 建筑、城市、交通 | 336 | 30 | 336 |
| 商品、食物、室内物品 | 311 | 29 | 311 |
| 活动、体育、新闻、复杂合成 | 335 | 42 | 335 |

正式分布与用户认可分布 **完全一致**（True）。

### 5.3 数据集来源分布（最终）

| 数据集 | 正式 | 候补 |
|---|---:|---:|
| WildRF | 251 | 26 |
| FakeFlickr | 244 | 30 |
| CoCoGlide | 178 | 25 |
| Chameleon | 172 | 19 |
| Korus | 142 | 12 |
| IMD2020 | 132 | 12 |
| AIForge-Doc-v2 | 120 | 11 |
| Synthbuster/RAISE-1k | 120 | 13 |
| FFHQ-FM-GAN | 110 | 11 |
| OpenForensics | 100 | 9 |
| AIGI-Bench | 90 | 9 |
| CASIA | 83 | 13 |
| COVERAGE | 66 | 0 |
| EditBench | 56 | 0 |
| GenImage | 47 | 0 |
| Columbia | 39 | 3 |
| DocTamper | 30 | 5 |
| FFHQ-FM-Diffusion | 20 | 2 |
| **TOTAL** | **2000** | **200** |

## 6. 隔离与质量验收结果（全 2200 重跑）

- **标准化一致性**：2200/2200 通过；raw source SHA 重读全部一致；standardized SHA 全部一致；尺寸/方向全部通过；解码像素一致性 MAE_128 mean **0.3367**、max **3.9147**（阈值8.0），失败 **0**。
- **文件完整性**：正式2000+候补200 图片、800+80 掩码全部存在且 SHA/尺寸匹配；mask_file_checks failures **0**。
- **精确哈希去重**：正式+候补内 raw SHA 重复组 **0**、标准化 SHA 重复组 **0**；对历史 18,405 张参考图精确重叠：意外 **0**，同源参考 **47** 条（全部为 GenImage 47 张严格隔离旧 test split 样本，audit no_known_use=true / old_split=test / usage_flags=[]；延续 §14.200.2 已披露且用户确认的隔离口径，非历史模型使用）。
- **近重复与局部特征**：正式+候补内部近重复对 **0**（原 AIForge #554/#512 决策对已解决）；正式-候补近重复 **0**；候补内部近重复 **0**；历史疑似近重复 unexpected **6 条 = 1 张** AIForge 样本 `36a46eaa56aab417cd3a`（XFUND 模板/栏目相似、pHash高、不同 form source；已标 near_duplicate 待人工，不自动判重）；Columbia 最终 T 两两 SIFT≥40 inliers **0 对**；AIForge/DocTamper 额外 SIFT 结果见 §4。
- **同源隔离**：source_id / source_key / base_group / donor_group 重复组均 **0**，正式-候补跨角色重复 **0**；Columbia 56 个 auth-tile 全部唯一（42 张入选）；新增 raw 与既有 2200 的 source/base/donor group 互斥。
- **匿名输入标签泄露**：`inputs.json` 2000 + `reserve/inputs.json` 200 仅含允许字段（sample_id/image/batch/order 或 reserve_order），违规 **0**；image 路径不含 dataset/truth/content 信息；sample_id 均为标准化 JPEG SHA 前20位。
- **新增样本 QA**：33/33 新 raw 视觉预审完成；21/21 新 T 掩码文件校验+叠加对齐检查完成；新 figure 均通过 mask_qa/尺寸/面积阈值（formal 3 binary; reserve 18 binary）。完整清单 `analysis/new_raw_images_visual_review.json`。
- **GenImage 47**：正式 47 张 sample_id 与 §14.200.2 完全一致、final SHA 全部未变；old_split=test/no_known_use 严格隔离口径保持并继续披露。
- **自动审核状态（与冻结人工决策分开）**：正式 `needs_human` 11（mask≥80% 7、very_dark 2、very_bright非文档 1、near_duplicate_suspected 1）、`pass_with_notes` 735、`pass` 1254；候补 `pass_with_notes` 81、`pass` 119、`needs_human` 0。原自动内容低置信提示已因本地视觉预审覆盖而转为 informational（原自动分类仍保留在字段中）。

## 7. 掩码语义与定位计分适用范围（最终分母）

### 7.1 掩码数量

| 掩码类型 | 正式 | 候补 | 语义 |
|---|---:|---:|---|
| exact_pixel_binary | 393 | 45 | 像素级二值 GT 掩码（含 3 张 IMD2020 定位歧义观察样本；主定位 IoU 见下） |
| exact_pixel_3level (Korus) | 92 | 6 | 0/128/255 三级像素 GT 掩码 |
| exact_pixel_request_region | 210 | 20 | FakeFlickr/EditBench 请求编辑区域像素掩码（非精确篡改边界） |
| polygon_rasterized (OpenForensics) | 91 | 9 | 人脸 polygon 栅格化区域（非精确编辑掩码） |
| weak_boundary_edgemask_rgb (Columbia) | 14 | 0 | 4色边界/区域弱标注（不可作精确 mask/bbox IoU GT） |
| **合计** | **800** | **80** | 掩码均来自原数据集（未重绘真值） |

按真值：正式 T 掩码 650（binary393 + 3level92 + polygon91 + request60 + weak14，合计650）；正式 E 掩码 150（全部 request region, FakeFlickr/EditBench E）；候补 T 掩码 65（binary45 + 3level6 + polygon9 + request5）；候补 E 掩码 15（request region）。面积分档正式：小 <2% 145、中 2–15% 403、大 >15% 238、弱边界无精确面积 14；多区域 204、单区域 596；≥95% 近满 **0**；≥80% 大区域 7 张（自动待人工）。

### 7.2 七类评测/定位口径（边界严格区分）

| 口径/子集 | 正式数量 | 候补数量 | 说明 |
|---|---:|---:|---|
| 2000 总体分类评测 | 2000 | 200 | 全样本 R/G/T/E overall 真值；含 IMD2020 3 张歧义样本 |
| 2000 局部分类评测 | 2000 | 200 | 全样本 local 真值（T/E 阳性，R/G 阴性）；含 IMD2020 3 张 |
| 直接像素级掩码子集 | 485 | 51 | exact_pixel_binary + exact_pixel_3level；含 IMD2020 3 张原掩码 |
| 请求编辑区域掩码子集 | 210 | 20 | request-region 像素掩码（FakeFlickr/EditBench），非精确像素篡改边界 |
| 人脸 polygon 区域子集 | 91 | 9 | OpenForensics 人脸区域栅格化（非精确编辑掩码） |
| Columbia 弱边界子集 | 14 | 0 | 4色 edgemask 弱边界；bbox/mask IoU 不进入主要指标 |
| IMD2020 定位标注歧义观察子集 | 3 | 0 | 原图/原GT掩码/分类真值保留；bbox/mask IoU 仅作观察子集（099915fbce2c3bb7f845, 722fdb68b230a4b93d75, e369cea0d3f1fda8ec3d） |

- **主要 bbox IoU 实际分母**：正式 **783** = 800 masks − Columbia弱边界 14 − IMD2020定位歧义 3（观察子集单列）；候补 **80**。
- **主要 mask IoU 实际分母**：正式 **783**；候补 **80**。
- **观察子集**：IMD2020 3 张 bbox/mask IoU 可另算（observation_bbox_iou_applicable=True, observation_mask_iou_applicable=True），不混入主要指标；分类指标仍计入 2000/200。
- 冻结后所有后续评测使用同一输入、真值、sample_id、批次与上述口径；不得将 weak/request/polygon/observation 子集混同为“精确像素篡改掩码”。

## 8. 冻结版审核工作台与独立 ZIP

- 工作台目录：`review/workbench/`（离线静态 HTML+JS，`file://` 直接打开；无外网/CDN；localStorage key 更新为 `benchmark2000_review_v1_frozen`）。
- **独立 ZIP**：`review/benchmark2000_frozen_review_workbench_20261226.zip`，388187797 B（388.19 MB），SHA-256 **`a72f27a265500a4dffbcbbfe342508e64f158cafb16934a8ff92cfff432216d5`**；同目录 `.sha256` 同步；原候选工作台/旧 ZIP 保持不动。
- 更新内容：
  - 保留全部 2200 张本地视觉预审分类、原自动分类与20项委托决策依据；详情页显示 `visual_pre_review`、`auto_content_*`、`delegated_decision`。
  - 新增 **替换/候补变更前后对照**（59 条：29正式替换+26候补补齐+4候补停用；旧样本仅作对照不在冻结集）及“替换/候补变更”标签页；详情页并排显示旧/新图像及原因。
  - 新增 **§14.200.3变更筛选**（全部变更/正式替换/候补补齐/新增raw/未变更）、**定位计分口径筛选**（直接像素/请求区域/polygon/Columbia弱边界/IMD观察/仅分类）及风险/历史未见等原筛选。
  - 新增 **正式冻结状态横幅**（路径、manifest/truth/inputs SHA、冻结口径声明）、**最终分类与来源分布**（内容/数据集/模块/真值/年代）、**定位计分适用范围**（7类子集和主指标分母、IMD 3张详情）。
  - 掩码/叠加/裁剪/参考图、人工审核 localStorage、JSON/CSV 导入导出现有功能保留。
- 验证：Node 逻辑测试 PASS（`analysis/workbench_validation.json`）与 DOM 冒烟测试 PASS（`analysis/workbench_dom_validation.json`，6 tabs / 59 replacement pairs / modal new sections / localStorage save）；工作台资产缺失 0（资产数 7717，含 59 张旧样本 before 对照图）。

## 9. 残留风险、披露与后续边界

1. **AIForge 模板近重复提示 1 张**：历史参考 xfund 模板相似（pHash14，6条同源条目=1样本 `36a46eaa56aab417cd3a`），已保留并标 near_duplicate_suspected 待人工；不自动判重。
2. **Columbia 5/180 低纹理 patch 来源未唯一映射**：均在未入选池；入选全部 T 已有完整 camera1/camera2 映射且 auth-tile 全局唯一；最终 Columbia 内部 SIFT≥40 对=0。
3. **掩码语义限制**：Columbia weak edgemask、OpenForensics polygon、FakeFlickr/EditBench request-region 与 exact pixel binary/3level 严格区分；IMD2020 3 张仅观察子集；不将这些子集混为同一精确真值。
4. **GenImage 47 口径**：按用户确认沿用旧 test split/no_known_use 严格隔离；历史参考同源文档 47 条不等同于模型使用。
5. **内容分类**：全量 2200 已本地视觉预审；原自动分类保留于 `auto_content_*` 和 truth，便于审计；内容标签不参与鉴伪真值。
6. **人工审核状态**：`review_status.json` 中自动待人工 11（正式）等为自动初判/提示，不是冻结阻碍；20项决策和视觉预审已落实；工作台 localStorage 供后续人工记录，不自动改冻结清单。
7. **不启动评测**：本轮仅冻结；正式 Base `ff2f5370`、main `a6138164` 未变；MLLM、专家推理、七组评测、SFT、鉴伪策略调整均未执行；未合并 main。
8. **大型资产**：images/masks/ZIP/工作台 assets 留云端（`dataset/benchmark2000_v1`）；Git 只提交构建脚本、轻量清单/统计/报告与文档；原候选目录 `dataset/benchmark2000_v1_candidate/` 保留。

## 10. 冻结文件校验

- `SHA256SUMS` 覆盖本目录全部文件（含 images/masks/reserve、manifest/truth/inputs/offline/analysis/review 工作台及 ZIP；排除 SHA256SUMS 自身）。校验方式：`cd dataset/benchmark2000_v1 && sha256sum -c SHA256SUMS`。
- 冻结后不得修改 `dataset/benchmark2000_v1/` 内任何输入、真值、掩码、sample_id、批次或映射文件；如需变更必须新版本化并重新冻结。

