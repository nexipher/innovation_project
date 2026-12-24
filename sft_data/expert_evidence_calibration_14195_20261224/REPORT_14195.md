# REPORT_14195 — 局部专家证据有效性、阈值合理性、双专家融合及 MLLM 实际贡献离线分析

- **日期**：2026-12-24；**分支**：`codex/deep-a1-validation-fix`；**起点 HEAD**：`02a87e7a`（§14.194 最终提交；远端 branch HEAD 同为 `02a87e7a`；`origin/main=fbe1c65b`）。
- **约束**：只做 CPU 离线研究、统计、可视化与文档；**未修改运行时鉴伪管线/专家/阈值/提示词/控制器/候选生成/裁决策略，未重跑 MLLM/PROBE/TruFor/PIM/CAT-Net，未做 SFT，未启用 CAT-Net，未读取新260/正式2000留出集，未合并 main**。所有 GT/mask 仅离线评分，不进入运行时输入。数据缺失/不可兼容则记录，不重新推理。
- **交付目录**：`sft_data/expert_evidence_calibration_14195_20261224/`：`REPORT_14195.md`、`evidence_definitions.md`、`CASE_REVIEW_14195.md`、`data_manifest.csv/json`、`data_overlap_and_cache_audit.json`、`trufor_*`、`pim_*`、`dual_expert_*`、`mllm_*`、`domain_summary.csv`、`threshold_generalization.json`、`statistical_ci_summary.json`、`simple_algorithm_baselines.csv`、`pim_routing_analysis.csv`、`cases_14195.json`、`figures/`（13图）、`workbench_14195.html`+`workbench_14195_assets/`+`workbench_14195.zip`（SHA-256 见 §9 与 `workbench_14195.zip.sha256`）。脚本在 `scripts/`，测试在 `tests/test_expert_evidence_14195.py`。

---

## 一、数据池、去重、缓存与输入一致性（问题1）

### 1.1 数据来源与版本

- **原60图**：`sft_data/deep_a1_validation_fix_14191_20261224/view60/manifests/samples_60_original.json`；A1-Fix60 records/traces（runtime `9b9f8227`，pre-hotfix，无受影响样本）；A0 paired reference（§14.186 A1 merged main，产物 `original_image_context_14185_20261223/A1_16` + `A1_remaining44`）。TruFor/PIM 独立缓存来自 baseline60 cache（`/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`，60/60 TruFor+PIM，meta image_sha 匹配；原始缓存未提交）。
- **历史200图**：`sft_data/five_dataset_200_20261208/samples_200.json`（§14.112/§14.142 锁定清单；与 §14.166 评估共用）；独立缓存 `sft_data/five_dataset_200_20261208/cache/{trufor_raw,pim_raw}`（200/200，输入为清单 JPEG-q95 路径，key 由实际图像字节重新计算全部命中）。历史 Agent 结果仅作补充单列（§14.166 A/C/D records，见 §四.6），不与 A1-Fix/B1 混合。
- **跨域80图**：§14.171 Pilot50（`pilot50_cross_domain_14171_20261222`，50：FakeFlickr 20/COVERAGE 10/OpenForensics 8/DocTamper 8/CORD 4观察）与 §14.173 eval30_standardized（`eval30_standardized_14173_20261222`，30：AIForge-Doc-v2 12/FFHQ-FM-GAN 10/FFHQ-FM-Diffusion 8；14张缩放为标准输入、16张字节不变）；缓存 `cache/{trufor_raw,pim_raw}` 80/80；Agent 主行为用 A1-Fix60 与 B1_A1Fix（§14.193，B1=pre-hotfix + hotfix2 rerun1002，80 accepted；主指标76排除CORD4）。
- **输入/缓存核验**：对全部340张用 `cv2.imread` 的实际输入 BGR 字节 + 权重 sha + recipe 重新计算 TruFor/PIM cache key（TruFor sha `ac1d90e3…`/`trufor-v1`/`trufor_ph3`；PIM sha `ee57e86d…`/`pim-v1`），全部与缓存目录匹配；TruFor meta `image_sha256` 与实际 BGR sha 340/340 一致；无缺失缓存；无不同编码/尺寸误配（80的 eval30 使用标准化后 JPEG-q95 输入；60/200 使用清单路径实际 JPEG-q95；离线分析将响应图线性插值回实际输入尺寸，坐标均以实际图像像素/归一化1000核对，未出现 XY/YX 交换）。
- **未读取**：新260、正式2000留出评测集。

### 1.2 去重/交集/可监督范围（`data_overlap_and_cache_audit.json`）

| 集合 | 原始n | sample_id唯一 | 文件SHA唯一 | BGR/SHA唯一 | edited | unedited | labeled | 有效mask | TruFor缓存 | PIM缓存 | meta SHA匹配 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| orig60 | 60 | 60 | 60 | 60 | 18 | 42 | 60 | 18/18 | 60/60 | 60/60 | 60/60 |
| hist200 | 200 | 200 | 200 | 200 | 60 | 140 | 200 | 60/60 | 200/200 | 200/200 | 200/200 |
| cross80 | 80 | 80 | 80 | 80 | 46 | 30 | 76（CORD4无真值） | 46/46 | 80/80 | 80/80 | 80/80 |
| **合计** | **340** | **340** | **340** | **340** | **124** | **212** | **336** | **124/124** | **340/340** | **340/340** | **340/340** |

- **精确重复**：`file_sha256` 重复0；`bgr_sha256` 重复0；三个集合两两 sample_id/文件sha/BGR sha/source_group 交集均0。总 source_group 去重278组（edited/authentic 同源配对/多图同组58组，组大小最多4，同源组用于分组统计/配对分析；original 与 edited 是不同评测样本，不重复计入340但保留 source_group）。
- **CORD4**：`ba073060…/fdd6f06b…/b045ba65…/de90d02a…` 无 overall/local真值、无mask，仅作观察记录（`eligible_labeled=false`），所有监督指标排除；80 主指标 labeled=76（46 edited/30 unedited）。因此**不是340张互相独立的可监督真值样本**：可监督336（124编辑/212未编辑），有效mask 124；4 CORD无真值仅观察。
- **有效mask核验**：124/124 edited 的 mask 存在且非空、与图像尺寸核对；60 mask 18/18，200 mask 60/60（含 Columbia edgemask 等），80 mask 46/46。mask语义差异见 `evidence_definitions.md §4`（FakeFlickr request/OpenForensics face_region/DocTamper text/COVERAGE forged 等，不是统一逐像素实际编辑轨迹），报告中“GT命中”均指给定GT掩码/包围盒口径。
- **eval30缩放**：`resized=true` 14张（全部来自 AIForge/FFHQ-GAN/Diffusion 标准化输入），16张 unchanged；所有分析按标准化实际输入缓存；分层结果见 `domain_summary.csv` 的 `standardized_or_resized` 维度和 §五。
- **结论（问题1）**：去重后340张（340唯一图片），可监督336张（真实局部编辑图124、未编辑212），有效掩码124；候选区域数量 raw components：TruFor 8878、PIM 1483（含大量低响应/小连通域；模型实际只看到 top3/会话合并候选）；340/340 独立专家缓存完整，足以支持本轮所有图像级/像素级/候选级/Agent级分析（CORD仅观察、无监督定位统计；raw cache不在仓库提交）。

---

## 二、当前代码真正采用的证据定义（问题2–5的前置；详见 `evidence_definitions.md`）

| 项目 | TruFor | PIM |
|---|---|---|
| 官方输出 | 像素 anomaly map（softmax二类 forged 概率）；图级 `score=sigmoid(det)`；像素 reliability/conf map（`conf=sigmoid(conf_head)`，训练目标为边界带 TCP 的 MSE；官方README称 localization predictions error-prone 区域；高conf=较可靠而非P(tampered)） | 仅像素 manipulation probability map；**无官方图级分数、无可靠性/置信图** |
| 本项目输入/缓存 | 原图直接送入 TruFor（自行缩放），缓存key=实际BGR字节+权重sha+`trufor-v1`+`trufor_ph3`+0.5；hash/reliability离线线性插值回原图尺寸 | BGR→RGB→resize512→ImageNet标准化→模型→cv2.resize回原图；缓存key=实际BGR字节+权重sha+`pim-v1`+0.5 |
| 高响应/候选 | `map>=0.5`（项目选定工作阈值，非校准概率）；8连通域作为候选；`mean_response`=连通域mask均值；`peak_response`=mask峰值；`reliability_mean`=conf在mask内均值；`area_fraction`=mask面积/全图；`rank_score=mean*sqrt(area_fraction)`（项目离线经验排序） | 同左（0.5连通域/mean/peak/area/rank_score）；无可靠性字段；项目离线派生 `max_component_mean/area/high_fraction/rank_score` 等，不冒充官方图级分数 |
| 排序/合并/强候选 | 按rank_score降序；默认 top3（`max_candidates=3`）；双专家同会话时 TruFor/PIM 组件按实际mask IoU≥0.20 贪心配对合并（union mask，mean/rank取max，reliability=trufor conf在union的均值），未配对保留，排序后取top3；稳定ID按bbox IoU≥0.20。**强候选：自有区域 mean_response≥0.75 且 reliability_mean≥0.60**（§14.113.1/§14.136/§14.138 经验阈值，`candidate_policy.py:123-137`；不是官方阈值，非概率校准） | 同合并/排序规则；**强候选：自有区域 mean_response≥0.90**（项目经验阈值，`candidate_policy.py:125,170`；无可靠性，非官方/非校准） |
| 定位/评测 | 历史 bbox IoU(GT)≥0.1 为 loc_hit（`eval_metrics.py:265-267`；`eval200_common.py:160`）；本报告增加 mask IoU≥0.1/0.3/0.5、bbox/mask IoU、GT覆盖率、候选纯度敏感性 | 同 |
| 空间关系（§14.175–177 复用） | 实际 mask：IoU≥0.20 overlap；coverage≥0.80 containment；max coverage≥0.20 partial_overlap；<0.20 weak_overlap；intersection=0 disjoint；bbox 重叠但 mask 无交集单列（`spatial_relations.py:18-24`）。描述性事实，不是独立统计证据 | 同 |

**未校准/禁止解释**：TruFor `score`/`mean_response` 不是真实篡改概率；`reliability_mean` 不是局部被篡改概率（且本轮实测其与 maskIoU 全局呈弱负相关/受响应和面积混杂）；PIM 响应不是可靠性，不虚构可靠性；rank_score/0.5提取/0.75/0.60/0.90/IoU阈值均为项目历史工程参数，结论只在本数据池内描述。

---

## 三、TruFor 专项结果（问题2–5）

### 3.1 四层评测口径与基本规模

- 图像级：edited=124、unedited=212（combined336），TruFor 图级 score 为官方 det 头原始分数（未校准）；PIM 无官方图级分数，派生指标单列（§四）。
- 像素级/候选级：TruFor 8878 个 raw components（124 edited 中的3111个 + 212 unedited 中的5767个），其中编辑图像上 bbox hit 仅100个（3.2%）；候选/像素分布极度不均衡——大量低响应小连通域来自 unedited/自然结构，报告同时给出候选级与图像级，不以候选数加权冒充图像数。
- 图像级定位：124 edited 中 top1 rank候选命中88张、任意候选命中91张（73.4%）；top1 rank 与 highest mean_response **并不总是同一个候选**：329个有TruFor候选的样本中 **101/329（30.7%）** top1 rank ≠ 最高mean响应候选（因 rank 含 sqrt(area) 惩罚/奖励），因此报告分别给出 c1、highest response、strong-only、all raw、delivered 等视图。

### 3.2 TruFor 图级 score 分档（`trufor_image_band_summary.csv`，combined336）

| score band | n | edited/unedited | edited比例 | top1候选命中(编辑) | 任意候选命中(编辑) | 平均best mask IoU | unedited strong响应率 | Agent可用n | Agent Tampered率 | Agent正确采纳率 |
|---|---:|---|---:|---|---|---:|---:|---:|---:|---:|
| [0,0.2) | 141 | 22/119 | 15.6% | 6/22=27.3% | 6/22=27.3% | 0.103 | 5/119=5.9% | 57 | 5.3% | 0.0% |
| [0.2,0.4) | 83 | 24/59 | 28.9% | 15/24=62.5% | 15/24=62.5% | 0.197 | 6/59=10.2% | 30 | 6.7% | 0.0% |
| [0.4,0.5) | 16 | 6/10 | 37.5% | 2/6=33.3% | 4/6=66.7% | 0.208 | 2/10=20.0% | 8 | 12.5% | 12.5% |
| [0.5,0.6) | 21 | 11/10 | 52.4% | 10/11=90.9% | 11/11=100% | 0.314 | 1/10=10.0% | 9 | 22.2% | 22.2% |
| [0.6,0.75) | 10 | 4/6 | 40.0% | 2/4=50.0% | 2/4=50.0% | 0.173 | 3/6=50.0% | 6 | 33.3% | 16.7% |
| [0.75,0.9) | 18 | 12/6 | 66.7% | 11/12=91.7% | 11/12=91.7% | 0.500 | 4/6=66.7% | 7 | 85.7% | 57.1% |
| [0.9,1) | 47 | 45/2 | 95.7% | 42/45=93.3% | 42/45=93.3% | 0.719 | 2/2=100% | 19 | 63.2% | 63.2% |

- 图级高分整体更富编辑信息（[0.9,1) edited 95.7%、平均 mask IoU .719），但 **图级分数并非等价局部准确**：一个图可整图 AI 生成/高分但局部未编辑（[0.9,1) 2张 unedited且 strong 2/2）；也可图级低分但局部候选准确（[0.2,0.4) 15/24 hit、平均 maskIoU .197）。[0.5,0.6) 的11张编辑图全部有候选命中（100%），说明图级阈值0.5附近仍有丰富局部信息，不能只看图级分数丢弃局部候选。
- 图级低分不排除局部：e.g. 0824/51724/081 original 等 FP 与局部证据相关，不等于专家无误；也不能用图级 score 单独替代候选定位。

### 3.3 区域响应×可靠性二维矩阵（`trufor_response_reliability_matrix.csv`；combined336全部 raw components）

注：候选由 map≥0.5 连通域构成，所以 **response<0.5 档结构性为空（0候选）**，下表仅列实际有数据的4×5（行[0.5,0.6)、[0.6,0.75)、[0.75,0.9)、[0.9,1)）；括号为 edited candidates hit k/n（bbox IoU≥0.1）；每格另含 `n_candidates / n_images / unedited_false_response rate / mean maskIoU / MLLM adoption/correct adoption`（见 CSV）。

| response\reliability | [0,0.3) | [0.3,0.5) | [0.5,0.6) | [0.6,0.8) | [0.8,1) |
|---|---|---|---|---|---|
| [0.5,0.6) | n=77；hit 0/7 | n=921；0/305 | n=1595；0/602 | n=3591；2/1168 | n=1833；1/790 |
| [0.6,0.75) | n=42；0/6 | n=265；17/61 (27.9%) | n=91；3/26 (11.5%) | n=69；0/13 | n=39；0/14 |
| [0.75,0.9) | n=55；0/7 | n=127；21/38 (55.3%) | n=24；8/10 (80.0%) | n=37；11/20 (55.0%) | n=12；3/6 (50.0%) |
| [0.9,1) | n=4；n/a(0/0) | n=3；0/1 | n=5；1/2 (50%) | n=11；5/7 (71.4%) | n=29；27/28 (96.4%) |

关键事实：
- **响应是定位命中的主导变量**：edited TruFor候选响应0.5–0.75 命中24/2992=0.80%；响应≥0.75 命中76/119=63.9%；[0.9,1)&rel[0.8,1) 命中27/28=96.4%、平均 maskIoU 0.769；但高响应并非保证：[0.75,0.9)&rel[0.3,0.5) 仍有21/38命中（55.3%），[0.75,0.9)&rel[0.5,0.6) 8/10命中（80.0%），说明低可靠性区仍有大量正确编辑信号。
- **可靠性单独并不单调地提升定位准确**：全部edited TruFor components 中 rel<0.60 命中51/1065=4.79%，rel≥0.60 命中49/2046=2.39%（rel高组命中率反而更低，因低响应大候选主要集中在高rel/背景区，属于响应-面积混杂）；在固定高响应≥0.75下，rel各档命中率无单调上升（0.3–0.5:55.3%，0.5–0.6:80%，0.6–0.8:55%，0.8–1:50%；仅0.9+高响应高rel达96.4%）。global Spearman：reliability_mean vs maskIoU = **−0.200**（n=3111），mean_response vs maskIoU=+0.142，peak_response=+0.166，area_fraction=+0.322（面积是最强但非语义的量，见下）；这说明“区域平均响应×可靠性”或 reliability 单独并非可靠定位概率，不能直接把高rel解释为正确、低rel解释为无参考价值。
- **强候选过滤的代价**：编辑候选 response≥0.75&rel≥0.60 只有76/119全部≥0.75命中中的?（注：强阈值同时要求rel≥.60）；图像级 formal rule TP57/FP25/FN67/TN187（P .695/R .460/F1 .553/FPR .118/loc hit among predicted .524）。大量正确非强/低rel候选被硬门挡掉（如016/024/46335/26d2/779d/67476等，见 §四）。
- **MLLM采纳矩阵稀疏**（`fig03`，仅 A1Fix60+B1 primary76实际交付）：所有 raw components 中只有少数进入 delivered top3；矩阵多数 cell `no delivered`；在可采纳的已交付候选里，strong/high response cells 的采纳率较高，但样本量小（见 CSV `mllm_available_candidates` 分母），不能过度解读每格概率。矩阵`delivered_primary`视图可见 strong 且高rel格被采纳/正确采纳约占主要正确采纳，但非强格也存在少数采纳（如67476/016/024等）。

### 3.4 当前强候选阈值（0.75/0.60）合理性与阈值扫描（`trufor_threshold_sweep.csv`）

图像级二分类协议（预先固定，未用GT调规则）：任何原始TruFor组件满足规则→预测局部Tampered；否则Not tampered（无弃权）；触发候选为按rank_score最高的满足规则候选；loc hit=触发候选bbox IoU GT≥0.1；GT仅离线评分；扫描只在已有≥0.5候选上进行（不外推<0.5提取阈值）。

| 规则（combined336, n=336; 编辑124/未编辑212） | TP/FP/FN/TN | P | R | F1 | FPR | loc hit(预测正例) |
|---|---|---:|---:|---:|---:|---:|
| TruFor image score≥0.40（探索） | 78/34/46/178 | .696 | .629 | .661 | .160 | .598 |
| TruFor image score≥0.50（适配器记录阈值） | 72/24/52/188 | .750 | .581 | .655 | .113 | .677 |
| TruFor image score≥0.80（保守） | 54/5/70/207 | .915 | .435 | .590 | .0236 | .847 |
| TruFor image score≥0.90（高精度） | 45/2/79/210 | .957 | .363 | .526 | .0094 | .894 |
| TruFor response≥0.75（仅响应） | 94/108/30/104 | .465 | .758 | .577 | .509 | .347 |
| TruFor reliability≥0.60（仅可靠性） | 115/176/9/36 | .395 | .927 | .554 | .830 | .155 |
| **TruFor joint≥0.75 & ≥0.60（当前正式）** | **57/25/67/187** | **.695** | **.460** | **.553** | **.118** | **.524** |
| TruFor joint≥0.75 & ≥0.40（探索均衡偏高召回） | 83/59/41/153 | .585 | .669 | .624 | .278 | .458 |
| TruFor joint≥0.80 & ≥0.40（探索均衡） | 69/33/55/179 | .676 | .556 | .611 | .156 | .549 |
| TruFor joint≥0.90 & ≥0.80（探索保守） | 26/1/98/211 | .963 | .210 | .344 | .0047 | .926 |
| TruFor product mean×rel≥0.50（简单对照） | 74/62/50/150 | .544 | .597 | .569 | .292 | .331 |
| TruFor product≥0.60 | 44/19/80/193 | .698 | .355 | .471 | .0896 | .571 |

**判断（问题3）**：
- **响应≥0.75 有数据支撑**：response 是主要判别量（0.5–0.75段命中0.8% vs ≥0.75段63.9%）；仅响应0.75召回.758但FP108/FPR.509过高，必须配合另一维或候选/内容复核。
- **可靠性≥0.60 是精度门而非准确率单调保证**：在响应≥0.75时加入 rel≥0.60 将 FP从108降到25、FPR .509→.118、P .465→.695，代价是R .758→.460、F1 .577→.553；它显著降低误报但牺牲大量真候选（尤其低rel的真实编辑，如016/024/67476/46335/26d2/779d）。数据**不支持**“reliability≥0.6就定位更准”的单调假设（Overall rel<0.6 hit 4.79% vs ≥0.6 2.39%；条件高响应也无单调），也不支持“低rel无参考价值”。
- 更稳健工作点不是单一硬阈值：保守高精度可用 response≥0.90 & rel≥0.80（P .963, FPR .0047, loc .926，但R .210低）；均衡候选 response≥0.80 & rel≥0.40（F1 .611, FPR .156, R .556）或 0.75/0.40（F1 .624,FPR .278,R .669）；当前正式0.75/0.60仍是有较高精度的保守工作点，但不应作唯一硬性证据门槛，且不应仅凭F1最大（0.75/0.40）改阈值（FPR/未编辑误报明显上升）。product简单对照不优于joint（F1 .569 vs .611-.624），不支持直接采用乘积分。
- 阈值泛化的探索模型（见 §五）提示 area/peak 等特征可强拟合候选命中，但这是“粗bbox命中”定义+面积偏差+数据集重复使用的结果，不可作概率或运行时模型；formal阈值未在独立留出最终校准。

---

## 四、PIM 专项与双专家空间/融合（问题4、6、7）

### 4.1 PIM 候选与图像级派生特征

- PIM 无官方图级分数/无可靠性；离线构造图像级指标：`map_peak`（raw map max）、`map_mean`、`high_response_fraction`、`max_component_mean_response`、`max_component_area_fraction`、`component_count`等。combined336 图像级 edited vs unedited AUROC：map_peak **0.719**、max_component_mean_response 0.684、high_response_fraction 0.679、map_mean 0.661、max_component_rank_score 0.658、max_component_area_fraction 0.637（n=336/312；无官方图级校准，均标为项目派生）。
- PIM 候选级特征对“编辑候选bbox命中”的AUROC（n=624 edited components, 90 hits；探索性）：`area_fraction` 0.977、`bbox_area_fraction` 0.978、`share_of_total_high_pixels` 0.958、`peak_response` 0.950、`mean_response` 0.944、`inside_minus_outside_mean_response` 0.935；`max_component_rank_score` 候选级未列?（有）；`compactness_area_over_bbox` 0.451、`response_dispersion` 0.351（反向：越分散越不命中）、`n_components` 0.304（越少组件越可能命中）。**面积/峰值最强与GT mask尺寸分布及bbox命中的粗口径高度相关，不能解读为校准概率**；大范围PIM候选在盲测/未编辑也可出现（见上PIM unedited误响应）。
- PIM 响应分档（combined336，`pim_response_band_summary.csv`；候选提取≥0.5，所以<0.5档结构性空）：

| PIM response band | 候选n | 编辑候选hit k/n | 平均maskIoU | 平均GT覆盖 | 平均纯度 | 未编辑图误响应图率 | 已交付n | MLLM采纳/正确采纳 |
|---|---:|---|---:|---:|---:|---:|---:|---|
| <0.5 | 0 | — | — | — | — | — | 0 | — |
| [0.5,0.6) | 1026 | 5/428=1.2% | 0.004 | 0.007 | 0.451 | 0.726 (154/212) | 4 | 0 / 0 |
| [0.6,0.7) | 184 | 9/72=12.5% | 0.028 | 0.057 | 0.484 | 0.392 | 3 | 0 / 0 |
| [0.7,0.8) | 84 | 17/38=44.7% | 0.155 | 0.179 | 0.561 | 0.212 | 1 | 0 / 0 |
| [0.8,0.9) | 89 | 24/40=60.0% | 0.294 | 0.337 | 0.593 | 0.217 | 4 | 0.75 / 0.50 |
| [0.9,0.95) | 54 | 19/30=63.3% | 0.359 | 0.482 | 0.535 | 0.104 | 0 | — |
| [0.95,1) | 20 | 16/16=100% | 0.813 | 0.822 | 0.928 | 0.019 | 0 | — |

（未编辑图误响应图率分母为212 unedited labeled样本；单元格也有 k/n 与总数在 CSV；低响应[0.5,0.6)有大量候选但命中很低、未编辑响应面广，属于diffuse低信号；≥0.95 的20候选极高质量但稀少。）

### 4.2 PIM 阈值0.90与扫描（`pim_threshold_sweep.csv`，combined336）

| PIM阈值 | TP/FP/FN/TN | P | R | F1 | FPR | loc hit(预测正) | 角色 |
|---|---|---:|---:|---:|---:|---:|---|
| 0.50 | 123/189/1/23 | .394 | .992 | .564 | .892 | .250 | 提取下限，几乎全图 |
| 0.70 | 97/105/27/107 | .480 | .782 | .595 | .495 | .347 | 探索最大F1附近 |
| 0.75 | 90/89/34/123 | .503 | .726 | .594 | .420 | .363 | 探索均衡但FP高 |
| 0.85 | 61/41/63/171 | .598 | .492 | .540 | .193 | .461 | 中间点 |
| **0.90（正式强响应）** | **45/26/79/186** | **.634** | **.363** | **.462** | **.123** | **.493** | **高精度/保守** |
| 0.95 | 16/4/108/208 | .800 | .129 | .222 | .0189 | .800 | 保守高精度但R极低 |

- **0.90 合理性（问题4）**：0.90作为“强响应”是偏保守的高精度门槛（P .634, FPR .123；≥.95 P .80/FPR .019），选择合理；但数据也表明 **0.70–0.90 区间绝不是无价值**：0.7–0.8 命中17/38=44.7%，0.8–0.9 命中24/40=60%，0.9–0.95命中19/30=63.3%，远高于0.5–0.6的1.2%；该区间应作为“中等/需上下文复核的局部异常证据”，而非简单丢弃；若将PIM强阈值降到0.7/0.75，召回.78/.73但FPR升到.495/.420、未编辑误报显著增加，不能仅凭F1最大改阈值。PIM无可靠性图，0.90不能理解为置信度；unused 0.9–1候选的局部定位质量存在但样本少（50候选）。
- 现有PIM强（0.90）在combined336：45/124 edited样本有PIM强响应（其中35张有强命中；未编辑26张出现PIM强假响应），图像级规则 TP45/FP26/FN79/TN186，F1 .462；PIM独立命中83/124 edited（66.9%），但强命中少；PIM新增定位（TruFor未命中而PIM命中）13/124（10.5%）；TruFor-only hit 21/124；both miss20/124；PIM在自然/文档/人脸上的增量见 §五。

### 4.3 双专家空间关系与融合（`dual_expert_spatial_analysis.csv` / `dual_expert_fusion_comparison.csv`）

**全部原始TruFor×PIM组件对**（44,543对，labeled336；同一样本可多对，不能当独立样本数）：

| 空间关系（实际mask） | 对数 | 涉及样本 | edited/un | TruFor pair hit率 | PIM pair hit率 | both hit pair率 | 平均pair maskIoU |
|---|---:|---:|---|---:|---:|---:|---:|
| disjoint | 42,499 | 288 | 112/176 | 0.66% | 3.06% | 0.01% | 0.0 |
| containment（含双向覆盖≥0.80） | 1,424 | 177 | 79/98 | 8.2% | 40.6% | 0.56% | 0.006 |
| overlap（IoU≥0.20） | 152 | 130 | 77/53 | 40.8% | 40.1% | 38.8% | 0.575 |
| partial_overlap | 128 | 74 | 27/47 | 13.3% | 22.7% | 7.0% | 0.044 |
| weak_overlap | 70 | 50 | 21/29 | 14.3% | 20.0% | 2.9% | 0.006 |
| bbox_overlap_but_mask_disjoint | 480 | 111 | 48/63 | 8.3% | 20.0% | 0.2% | 0.0 |

（pair hit率是在该关系对集合内对应组件bbox命中GT的比例；disjoint对极多因每样本多组件两两配对，图像级结论需看场景表。）

**样本级场景汇总**（`dual_expert_fusion_comparison.csv section=dual_expert_scenarios`）：

| 场景 | n样本（ed/un） | edited任意专家hit率 | edited双专家均hit率 | 未编辑强响应率 | 平均best maskIoU(ed) |
|---|---|---:|---:|---:|---:|
| T强+P强+同区(actual mask) | 28 (27/1) | 0.963 | 0.852 | 1.0 (1/1，小样本) | 0.782 |
| T强+P非强+同区 | 44 (35/9) | 0.971 | 0.800 | 1.0 (9/9) | 0.688 |
| T非强+P强+同区 | 43 (23/20) | 0.957 | 0.826 | 1.0 (20/20) | 0.620 |
| T非强+P非强+同区 | 163 (60/103) | 0.900 | 0.533 | 0.126 | 0.407 |
| T高响应低可靠+P同区 | 72 (28/44) | 0.964 | 0.750 | 0.205 | 0.472 |
| containment | 177 (79/98) | 0.937 | 0.595 | 0.214 | 0.517 |
| different_regions | 76 (17/59) | 0.353 | 0.0 | 0.237 | 0.193 |
| one_expert_only | 31 (1/30) | 1.000 (1/1) | 0 | 0.100 | 0.733 (1样本) |
| both_no_candidates | 2 (0/2) | — | — | 0.0 | — |
| unedited_both_high_response_off_gt | 9 (0/9) | — | — | 1.0 | — |

未编辑双专家均高响应非编辑结构样例（9）：`eb_gen_016_letter_style_real__original, eb_gen_019_letter_style_painting__original, eb_gen_026_bird__original, eb_gen_059_wombat__original, eb_gen_081_ostrich__original, eb_gen_083_wombat__original, genimage__ADM__474_adm_91__q95, genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95, genimage__Wukong__345_wukong_image128__q95`——双专家同区/同热可共同落在水印/生成纹理/自然结构，不能当独立双证据。

**融合规则对照（combined336，图像级二分类；G=定位命中按触发候选bbox IoU≥0.1）**：

| 规则 | TP/FP/FN/TN | P | R | F1 | FPR | loc hit(预测正) |
|---|---|---:|---:|---:|---:|---:|
| TruFor strong | 57/25/67/187 | .695 | .460 | .553 | .118 | .524 |
| PIM strong | 45/26/79/186 | .634 | .363 | .462 | .123 | .493 |
| TruFor OR PIM strong | 73/48/51/164 | .603 | .589 | .596 | .226 | .455 |
| TruFor AND PIM strong（任意位置） | 29/3/95/209 | .906 | .234 | .372 | .014 | .844 |
| 双专家同区任意mask对 | 106/121/18/91 | .467 | .855 | .604 | .571 | .366 |
| 双专家同区且至少一强 | 67/28/57/184 | .705 | .540 | .612 | .132 | .558 |
| 双专家同区且均非强 | 45/77/79/135 | .368 | .484 | .418 | .486 | .245 |

**结论（问题6）**：
- 双专家实际mask **overlap**（高IoU）确实比 containment/partial 更特异：overlap对pair库both hit 38.8% vs containment 0.56%、partial 7.0%；containment常为大PIM包小TruFor，pair-hit率低（40.6% PIM但仅8.2% TruFor），说明“包含”不是等价同区互证。但overlap样本在未编辑中也占53/130（40.8%），双专家同区仍可共触非编辑结构。
- **同区支持对TruFor低可靠有补充价值**：T高响应低可靠+P同区72样本（28编辑/44未编辑），编辑中任意专家hit 96.4%、双hit 75%、平均best maskIoU .472；但未编辑强响应率20.5%、且未编辑44样本占多数，因此PIM同区可“提高候选定位可信度”但不能单独当Tampered确认。
- **双非强同区（163样本，60编辑/103未编辑）**：在编辑中any hit 90.0%（54/60）、双hit 53.3%、平均IoU .407，可支持如67476的正确融合；但在未编辑中也常见（103），作为二分类规则FPR .486/F1 .418太差，不能推广为“双非强同区→Tampered”，只能作为需上下文+强视觉/空间核验的软证据。
- **融合规则比较**：双专家同区+至少一强（F1 .612,FPR .132,P .705）略优于TruFor strong（F1 .553,FPR .118），优于OR（F1 .596但FPR .226），显著优于both nonstrong（F1 .418）；但提升有限且未编辑FP仍高、计算/调用成本增加；且双专家同区证据**不是统计独立**（同一图/同一热区/同一压缩伪影可共同触发，如上面9个unedited双高响应样例）。因此“同区/包含/部分交叠”只能作为描述性融合特征，不能当篡改已确认；空间阈值0.2/0.8也未在本轮证明优于其他组合（未做全阈值扫描空间阈值）。

### 4.4 PIM 补测价值与路由（`pim_incremental_value.csv`、`pim_routing_analysis.csv`）

**编辑样本增量分类（124 edited labeled）**：both_hit_same_region_support 67（54.0%）；both_hit_different_region_or_unsupported 3；TruFor_only_hit 21（16.9%）；PIM_adds_true_localization 13（10.5%）；**both_miss 20（16.1%）**。PIM hit总数83/124，TruFor hit91/124，两者共同70/124，union104/124；TruFor相对PIM独立新增21，PIM相对TruFor独立新增13；**20/124编辑图双专家均未命中（PIM补测也无法解决）**。未编辑212：PIM非强响应163（76.9%）、PIM false strong响应26（12.3%）、无PIM候选23（10.8%）；PIM强假响应在未编辑同样存在，不能把无响应直接等同未编辑（无候选23仍为Not tampered，但PIM有响应163+26也非编辑）。

**PIM候选在哪些情况更有能力/风险**：编辑类别×数据集见 `domain_summary.csv`；PIM在DocTamper命中4/8、OpenForensics7/8、FakeFlickr6/10、COVERAGE3/5、FFHQ-GAN4/5、FFHQ-Diffusion3/4等有新增，同时在GenImage/MNW等整图/真图未编辑也有非强/强响应（见 domain）；大面积弥散响应低阈值[0.5,0.6)未编辑误响应图率72.6%，提示大面积/低集中响应应谨慎；小区域/文字编辑仅靠PIM仍有限（DocTamper TruFor hit仅1/8）。**PIM高响应但错位例子** 9680（PIM .517 miss）、1002 PIM .841 offGT、21781 PIM .826 hit但B1未调用且模型未采纳；PIM高响应准确代表：118750历史 .957 strong同区、67476 .850命中、41587同区等；PIM有效阴性/不支持：44747 authentic PIM无同区高响应 vs TruFor强？需要具体见case；PIM误导：Glide .838 area16.4%无可靠性被采纳、836/0824/51724等FP非强/自然结构。不得把PIM无响应当未编辑。

**路由离线比较（combined336 labeled；理论证据覆盖，不是MLLM改判）**：

| 路由 | called n/336 | call率 | 编辑新PIM命中(called且无T hit) | 未调用编辑新PIM漏掉 | 双专家编辑覆盖(T hit或called P hit) | 未编辑PIM强假(called) | called但无PIM命中 |
|---|---:|---:|---:|---:|---:|---:|---:|
| all_pim | 336 | 100% | 13 | 0 | 104/124=83.9% | 26 | 253 |
| only_no_strong_trufor | 254 | 75.6% | 8 | 5 | 99/124=79.8% | 23 | 219 |
| TruFor高响应低可靠 | 131 | 39.0% | 4 | 9 | 95/124=76.6% | 12 | 105 |
| TruFor无清晰候选(top1 mean<0.70) | 122 | 36.3% | 6 | 7 | 97/124=78.2% | 10 | 110 |
| no strong & top1 mean≥0.60 | 211 | 62.8% | 6 | 7 | 97/124=78.2% | 20 | 179 |
| no strong OR high-response-low-rel | 265 | 78.9% | 9 | 4 | 100/124=80.6% | 24 | 226 |
| no strong & PIM候选存在 | 233 | 69.3% | 8 | 5 | 99/124=79.8% | 23 | 198 |
| 当前真实Agent自主（A1Fix60+B1 primary76 n=136） | 9/136 | 6.6% | 0 | **10**（未调用且无T hit但PIM hit） | 41/64=64.1% | 0 | 7 |

- **最值得调用PIM的情况（问题7）**：当前Agent仅调用9/136（6.6%），历史独立PIM在未调用样本中有10个“无T hit但PIM hit”的潜在新增定位（另39个未调用编辑样本PIM有hit但许多已有T hit）；理论`only_no_strong_trufor`以75.6%调用率保留13个新增中的8个、覆盖79.8%，是成本/覆盖折中；`TruFor高响应低可靠性`只调用39%但漏掉9个新hit，更适合作高价值触发补测，而非全覆盖；`all_edited_or_no_strong`几乎不省成本（92.6%）但保留全部新增。没有单一规则既保留全部新增又显著降调用成本；PIM调用应结合TruFor强/非强、响应/可靠性、候选/空间/原图；当前Agent调用过少是潜在覆盖缺口，但“PIM调用数量增加”不等于“必改判”（实际当前Agent的9次PIM调用中0次new hit；历史缓存命中≠MLLM会改判，例如7f161 B0实际调用仍Uncertain、21781 PIM命中但模型拒绝、9680实际调用仍Not tampered）。PIM理论价值最高时为TruFor未命中/非强/低可靠且有明确局部异常或高响应；PIM已具备强TruFor证据时继续调用边际收益低且可能引入Glide式误导。

---

## 五、MLLM 实际贡献与简单基线（问题8、9）

### 5.1 数据与口径

主行为统计 = **A1-Fix60（60） + B1 跨域80 primary76 = 136 labeled（edited 64 / unedited 72）**；A0/B0 为 paired main baseline 单列；历史200图 legacy A/C/D 单列补充，不与当前版本混为同一模型行为。所有 MLLM 结果来自既有 records/traces，实际投递/调用/引用从 `evidence_chain`/`suspicious_regions` 解析；GT仅用于离线评分；PIM图/专家缓存来自独立缓存，实际是否调用看 `pim_called/called_experts`。CORD4无真值，不参与分类。

**逐样本证据采纳矩阵定义（A–K，multi-label flags；同时给 primary type）**：
A 专家正确+MLLM正确采纳；B 专家正确+MLLM错误否决/未正确采纳；C 专家非编辑响应+MLLM正确否决（unedited有交付候选且local Not tampered）；D 专家假响应+MLLM错误采纳（unedited local Tampered）；E 单专家非强证据、MLLM综合判对；F 双专家均非强同区、MLLM融合后正确；G 已有正确专家证据仍不必要弃权（edited Uncertain）；H 错误/不足专家证据下合理弃权（Uncertain且无正确专家hit/unedited Uncertain）；I 专家定位正确但正确区域未投递（called expert raw hit未进交付候选）；J 模型标签正确但证据/引用/定位错误；K 实际未调用具有潜在补救价值的专家（未调用专家独立缓存有hit且模型未正确采纳）；补充 N = 专家无候选且模型正确拒绝，unclassified_missed_edit = 编辑图无专家命中、模型也未判Tampered（漏检）；所有flags可重叠，primary按优先级取主要类型（见 `mllm_evidence_adoption.csv` 列定义与JSON统计）。

### 5.2 主结果（`mllm_contribution_summary.json`）

**主统计 primary136**：local label correct 72/136=52.9%（Wilson 95% CI 44.6–61.1%）；overall correct 94/136=69.1%；local Uncertain 26/136；PIM called 9/136、TruFor called 133/136；correct_tampered_adoption (local Tampered且引用命中GT且citation匹配交付) 20/136=14.7%（CI 9.7–21.6%）；unedited local Tampered FP 5/72=6.9%（CI 3.0–15.2%）；group-bootstrap F1（edited=positive，Uncertain按非Tampered）0.499（95% CI 0.368–0.622，118 source groups）。

**分臂对照（`arm_counts`）**：

| 臂 | n(ed/un) | local正确 n | overall正确 n | local Uncertain | PIM called | primary type counts |
|---|---|---:|---:|---:|---:|---|
| orig60_A1Fix（主） | 60 (18/42) | 36 (60.0%) | 51 (85.0%) | 15 | 6 | A8 C21 D5 H14 B3 E2 F1 G1 J1 K1 N2 unclassified1 |
| orig60_A0_mainref（对照） | 60 (18/42) | 38 (63.3%) | 50 (83.3%) | 18 | 8 | C26 H13 A7 G4 D2 N3 B2 E2 K1 |
| cross80_B1_A1Fix（主，primary76） | 76 (46/30) | 36 (47.4%) | 43 (56.6%) | 11 | 3 | C26 B11 unclassified10 H5 A6 K8 G5 J1 I1 E3 |
| cross80_B0_main（对照，primary76） | 76 (46/30) | 37 (48.7%) | 40 (52.6%) | 12 | 2 | C26 B11 unclassified10 H5 A8 K8 G5 J1 I1 E1 |
| **primary合计（A1Fix60+B1 primary76）** | **136 (64/72)** | **72 (52.9%)** | **94 (69.1%)** | **26** | **9** | **A14 B14 C47 D5 E5 F1 G6 H19 I1 J2 K9 N2 unclassified11** |

**multi-label flag counts primary136**：A20、B21、C47、D5、E5、F1、G6、H20、I1、J3、K24、N2。解释：A-Flag 20包括 primary A14 + E5/ F1等（非强但正确采纳）；B 21包括 primary B14 + J/G/I等未正确采纳；K 24为编辑图未正确采纳且存在未调用专家独立命中（含10? B/K等重叠），不是24个都因PIM缺失而失败。primary type合计136。

**关键案例（分类验证）**：
- A 专家正确且正确采纳：44747 edited（TruFor strong .903/.814 onGT）、41587 edited（双专家同区强）、081 ostrich edited（TruFor .746/.474非强 onGT，另有水印 c2 .871/.768 offGT，模型采纳正确 c1）、columbia/8756等。
- B 专家正确但模型错误否决：d079f9cf（TruFor .943/.936 strong onGT，B1判Real/Not tampered）、11875088（.972/.816 strong onGT，B1 Not tampered）、b2ca7（.848/.355非强 onGT，B1 Not tampered）、7f161（.630/.468非强 onGT，B1 Not tampered）、41624（.736/.353 onGT，Not tampered）、3ff4b93e/163d58d9文档等；G（不必要弃权）：columbia15、3ec3、4cbee、70706、035e、d63c（B1 Uncertain）。
- E 单专家非强但综合判对：eb_gen_024_cat__edited（TruFor .798/.435 onGT，A1 Tampered）、eb_gen_016_letter_style_real__edited（.765/.507 onGT）、46335ce8/26d2a7d1（FFHQ-GAN B1改善）、779d011a（AIForge B1改善）。
- F 双专家均非强融合正确：autosplice__67476__edited（TruFor .750/.414 + PIM .850同区，A1 Tampered正确，maskIoU .592）。
- C 专家非编辑响应但模型正确否决：47例（unedited local Not tampered且交付候选存在，如bb29 Real/Not tampered中TruFor .741/.310/PIM .802均off-target被否决；0824/51724类则失败为D）；D 5例FP：A1Fix60：51724 authentic、0824、836、Glide、081 original（与§14.194一致）。
- I（专家定位正确但正确区域未投递）：b1 `81500121`（四只狗FakeFlickr）——TruFor raw有正确命中但B1交付候选未包含命中区域（仅交付非命中候选），模型Not tampered；这是候选 top-N/交付排序边界，不是模型完全没证据。
- J（标签对但证据/定位错）：`autosplice__55762__edited`（A1 Tampered正确但引用bbox IoU .041/mask .042未命中）、`eb_gen_026_bird__edited`（最终Tampered正确但引用offGT水印c2，遗漏onGT c1）、`d721a0f0`（bbox IoU .036但mask IoU .134，项目bbox loc_hit判错/掩码部分命中，口径敏感性）；见 §六。
- K（未调用潜在补救）：24 flags primary136（例如7f161 B1未调PIM但独立PIM命中；b2ca B0/B1未调PIM；d65c/21781未调PIM；3ff4/163d文档；932c/b95等）；注意历史PIM命中并非模型已收到证据，更不代表补测必改判。

### 5.3 MLLM 是否机械依赖阈值（`threshold_dependence`，primary136）

- **强候选存在时**：30/136样本有已交付 strong candidate，模型 local Tampered 17/30=56.7%（Not tampered 9、Uncertain 4）；**无强候选时**仍有106样本，模型 local Tampered 11/106=10.4%（说明并非只看 strong flag，会做非强/视觉综合）。
- **强候选命中GT（delivered_strong_hit）**：18样本中正确采纳13/18=72.2%，**错误拒绝（Not/Uncertain）5/18=27.8%**（Not tampered 22.2%、Uncertain 5.6%）；说明不是看到强命中就机械采纳（d079/118750/41624等被拒）。
- **强候选错位（有strong但无strong hit GT，含未编辑）**：12样本中正确拒绝为Not tampered 5/12=41.7%，Not或Uncertain合计8/12=66.7%，仍有 **4/12=33.3% 错误接受为Tampered**（836/081 original等强自然结构/水印；Glide/0824/51724非强但错位另计入无strong组）。
- **非强但交付命中GT**：21样本中正确采纳6/21=28.6%（67476、024 cat、016 letter、46335、779d、26d2）；说明模型能从非强证据正确综合，但多数非强命中（如a723? no hit; 多张文/自然）仍被漏/拒。
- **非强且未命中GT**：85样本中错误接受Tampered 5/85=5.9%（51724/0824/Glide等非强/自然结构误升级），多数保持Not/Uncertain。
- **明确提到“未达强候选”文本**：73/136样本报告/推理中出现未达强/非强相关措辞；其中65/73=89.0%最终Uncertain或Not tampered（并非全部机械，但显示强阈值语言与弃权高度相关）；同时有6个非强却正确Tampered样本（67476/024/016/46335/779d/26d2）说明视觉/空间/融合可打破阈值机械性。
- **临界上下变化（delivered candidate adoption）**：TruFor mean [0.70,0.75) delivered 42个 adopted 2 (4.8%), correct 1；[0.75,0.80) delivered 35个 adopted 6 (17.1%), correct 4 (11.4%)；rel [0.55,0.60)&mean≥.75 delivered5 adopted2 (40%, 均correct)；rel[0.60,0.65)&mean≥.75 delivered3 adopted2 (66.7%, correct0) — 临界附近更依赖模型/上下文而不只是阈值；PIM delivered [0.80,0.90) 4个 adopted3 (75%, correct2)，>=0.90 delivered0（主样本中未出现实际交付PIM强）；样本少，不能据此重设阈值。
- **表面判对但引用/证据错**：3 flags J（55762、026 bird、d721），说明标签正确不等于证据采纳正确。
- **视觉观察的两面性**：正确排除专家非编辑响应案例（bb29、C组47等）多依赖具体非编辑结构/位置反证；但失败案例（d079/118750/41624/815/7f16等）所谓“自然纹理/无可见痕迹/压缩/光照”缺少同区具体结构证据，且模型有时忽略强命中（41624/118750）。需在提示/SFT明确“具体对象/边界/文字/水印 + 位置形状吻合”反证标准与强证据例外规则（本轮不改提示）。
- **MLLM关键能力净贡献**：在primary136，相对静态专家规则：
  * 能将被强阈值漏掉的非强真编辑判对（6例E/F：67476/024/016/46335/779d/26d2；同时081 ostrich edited用非强c1避开强水印c2）；
  * 能正确否决大量专家非编辑响应（C=47，如bb29及大量Not tampered）；
  * 但错误否决正确专家证据B=14+G=6、错误接受D=5、J=2、漏检unclassified11同样显著；因此不是单边“MLLM净提升”。

### 5.4 简单算法基线 vs Agent（`simple_algorithm_baselines.csv`；combined336与current136/分臂）

**同一组样本（current_primary136，A1Fix60+B1 primary76）对照**（fixed rules均用两专家全量独立缓存，Agent按实际收到证据）：

| 方法/规则（current136） | P | R | F1 | FPR | loc hit(预测正) | 说明 |
|---|---:|---:|---:|---:|---:|---|
| Agent实际（A1Fix60+B1 primary76） | .821 | .359 | .500 | .069 | .714 | Uncertain计非Tampered |
| fixed TruFor image score≥0.5 | .805 | .516 | .629 | .111 | .683 | 非局部候选规则，仅对照 |
| fixed TruFor strong | .758 | .391 | .515 | .111 | .545 | |
| fixed PIM strong | .667 | .250 | .364 | .111 | .542 | |
| fixed TruFor OR PIM strong | .696 | .500 | .582 | .194 | .478 | |
| fixed TruFor AND PIM strong | .818 | .141 | .240 | .028 | .818 | 极保守 |
| fixed dual same-region any | .526 | .797 | .634 | .639 | .412 | 高召回高FP |
| fixed dual same-region with strong | .737 | .438 | .549 | .139 | .553 | |

**分臂实际获得证据对照（same-evidence rules vs full evidence）**：

| arm | Agent P/R/F1 | Agent local正确率 | 同交付证据 strong规则 F1 | 说明 |
|---|---|---:|---:|---|
| orig60_A1Fix | .722/.722/.722 | 36/60=60.0% | called_delivered_any_strong P.563 R.500 F1.529 | A1远超同证据强规则（靠非强/视觉正确采纳E等），也低于image-score F1 .727？固定全量strong F1 .556 |
| orig60_A0_mainref | .818/.500/.621 | 38/60=63.3% | called_delivered_any_strong F1 .529 | A0高精度低召回 |
| cross80_B1_A1Fix | 1.000/.217/.357 | 36/76=47.4% | called_delivered_any_strong P1.0 R.304 F1.467；delivered_strong_hit oracle F1 .386 | B1高精度极低召回，过弃权/拒强；同证据strong规则recall更高 |
| cross80_B0_main | 1.000/.239/.386 | 37/76=48.7% | called_delivered_any_strong F1 .467 | B0类似 |

**MLLM vs fixed rules 的 sample-level 新增/损失/净收益（primary136；Label only = local label correct；Both = label correct且Tampered时定位hit）**：

| 对照fixed规则 | label 新增/损失/净 | both(label+loc) 新增/损失/净 |
|---|---|---|
| TruFor image score≥0.5 | 7 / 32 / **−25** | 6 / 29 / **−23** |
| TruFor strong | 9 / 26 / **−17** | 9 / 22 / **−13** |
| PIM strong | 19 / 27 / **−8** | 17 / 25 / **−8** |
| TruFor OR PIM strong | 12 / 30 / **−18** | 13 / 24 / **−11** |
| TruFor AND PIM strong（anywhere） | 16 / 23 / **−7** | 13 / 23 / **−10** |
| 双专家同区 any | 34 / 39 / **−5** | **35 / 32 / +3** |
| 双专家同区 with strong | 12 / 30 / **−18** | 13 / 27 / **−14** |

- **解读（问题9）**：MLLM相对固定规则在combined current136 label-only多为**负净收益**，主要因为MLLM主动Uncertain/拒强/漏检（B/G/unclassified），fixed规则无弃权且用全量专家缓存；相对最宽松双同区any规则在label+loc上仅**+3净收益（+35新增/−32损失）**。MLLM的明确正贡献是：正确采用非强证据6例（67476/024/016/46335/779d/26d2）、正确排除专家非编辑假响应（C=47 vs D=5）与部分正确的视觉反证；明确负贡献是：强命中被拒（d079/118750/41624/815等）、非强/自然结构误升级（51724/0824/Glide/836/081original）、过多Uncertain（G=6等）与引用错位置（J=3/55762/026）。因此**不能用MLLM当前实际输出替代简单基线作为唯一策略，也不应把MLLM当作只机械阈值**；需要改进证据理解/校准而非仅加规则。

### 5.5 历史200图 Agent 补充（单列，不混入当前版本）

- §14.166 inference acceleration A/C/D（各200 records，旧runtime/prompt，非A1/B1）local label正确130/200(65.0%)/128/200(64.0%)/127/200(63.5%)（详见 `historical200_agent_supplement`；A local正确130、TP35/FP10/FN25/TN130、F1 .667、overall162/200=.81；C F1 .569、overall156/200=.78；D F1 .612、overall160/200=.80）。用作旁证显示历史200图Agent结果也明显依赖于旧阈值/提示与调用策略；不参与primary136统计或阈值推荐。

---

## 六、重点案例复盘（详见 `CASE_REVIEW_14195.md`、`cases_14195.json`、工作台）

| 类别 | 案例 | 核心事实与类型 |
|---|---|---|
| 高响应高可靠被否决 | d079f9cf、11875088 | TruFor strong(.943/.936,.972/.816)且精确onGT；B1以自然纹理/光照/压缩/无可见编辑否决，LAST CHECK后维持；B/K 类（模型能力/提示） |
| 非强正确采纳 | 55762（J，标签对定位错）、67476（F）、024 cat edited（E）、016 letter edited（E）、081 ostrich edited（A 采用非强onGT c1，避开强水印c2） | 非强≠无价值；需区分标签正确与证据/定位正确 |
| 低可靠但定位好 | b2ca7（.848/.355 onGT；B0/B1未调PIM；B0虚构预算/工具限制）、7f161（.630/.468 onGT；B1未实际调用PIM，历史缓存同区命中不可当已收证据） | B/K；历史独立缓存≠实际投递；b2ca B0冻结进KNOWN_ISSUES |
| 高响应/可靠但错位 | a723（TruFor .911 top边缘 offGT）、9680（TruFor全miss；B1实际PIM仍miss） | A/J；专家/ PIM无法定位旋转/自由变形 |
| 非编辑FP | 836（强TruFor镜框/镜下缘）、0824（非强金属反光升级）、51724 authentic（非强镜片反光升级+负向PIM虚构）、Glide（PIM无可靠性.838采纳）、081 original（强水印+称无水印） | D/K；提示/SFT+负向声明校验缺陷 |
| 双专家空间 | 21781 d65c（PIM .826 hit，B1未调用，TruFor候选仅.669/.638；K）、41624 1a4（TruFor .736/.353 hit，B1错误否决；B）、bb29（TruFor/PIM非编辑候选被正确否决；C）、1002（B1 Real/Not tampered正式错判；专家未定位） | 空间包含/同区价值与局限；未调用≠已收证据 |
| 额外代表 | 44747/41587 edited强正例；81500121 B1正确候选未投递（I）；026 edited、d721（J/定位口径）；46335/26d2/779d（E/人脸文档改善）；3ff4/163d/1002（文档弱项）；4cbee/36afe（自然编辑专家/模型受限） | 全部35例含资产与完整报告见工作台 |

---

## 七、分数据集/领域/编辑方式/分辨率（`domain_summary.csv`、`fig12`）

- **按集合**（combined labeled）：orig60 T strong18/P strong11/Thit15/Phit12/Ponly1/Agent local正确36/60=60%；hist200 T strong49/P strong47/Thit50/Phit42/Ponly3（无当前Agent，仅专家）；cross80 primary76 T strong15/P strong13/Thit26/Phit29/Ponly9/Agent local正确36/76=47.4%。
- **按内容类**（combined336）：natural 290（ed93）T strong69/P strong61/Thit73/Phit63/Ponly6；face 26（ed17）T strong11/P strong7/Thit13/Phit14/Ponly4，Agent当前26样本local正确15/26=57.7%；document 20（ed14）T strong2/P strong3/Thit5/Phit6/Ponly3，Agent当前20样本local正确8/20=40.0%。
- **按数据集**（仅列有编辑图的）：TruFor hit/edited：Columbia26/26、OpenForensics7/8、AutoSplice20/26、EditBench19/26、FFHQ-GAN4/5、AIForge4/6、FakeFlickr5/10、COVERAGE3/5、FFHQ-Diffusion2/4、DocTamper1/8；PIM hit/edited：Columbia21/26、OpenForensics7/8、AutoSplice20/26、FFHQ-GAN4/5、EditBench13/26、FakeFlickr6/10、FFHQ-Diffusion3/4、COVERAGE3/5、DocTamper4/8、AIForge2/6；PIM-only新增：DocTamper3、FFHQ-Diffusion2、FakeFlickr2、AIForge1、OpenForensics1、GenImage/MNW等未编辑集无编辑图。GenImage/MNW 52+52 全为未编辑（whole-gen/real），T/P strong false分别10/7与5/4，表明strong假响应在无局部编辑生成/真图上常见（不能因整图Fake/real直接给局部强标签）。
- **编辑类型**：AutoSplice拼接/Columbia传统拼接/EditBench生成式编辑/FakeFlickr生成式重绘/COVERAGE复制移动几何变换/DocTamper文字/AIForge文档区域/FFHQ人脸属性；不同领域专家命中与模型采纳差异大（见domain_summary long rows：manipulation_type/base_type/content_class/mask_area_bin/resolution_bin/standardized_or_resized）。例如mask面积<1%小编辑专家命中低；>15%大区域命中高但候选面积大、bbox命中偏宽；resized14（eval30标准化）T hit/Phit分布与unchanged16不同且数据集构成confound（主要来自FFHQ-GAN+AIForge），不能单独归因缩放。
- **禁止运行时读取数据集名调阈值的证据**：数据支持不同领域证据质量差异（文档弱、脸/自然部分差异），但各数据集样本量小（DocTamper8、COVERAGE10等）、mask语义/分辨率/编辑类型混杂；本轮不支持把数据集标签写入运行时规则或据此硬调阈值；应作为离线分层评估/提示语料/后续新数据验证依据。

---

## 八、统计严谨性、阈值泛化与模型探索（`statistical_ci_summary.json`、`threshold_generalization.json`、`fig13`）

- 所有报告百分比给分子/分母；主要比例的 Wilson 95%CI 已写入 `statistical_ci_summary.json`（如 agent primary local correct 72/136=52.9% [44.6,61.1]；A1 36/60=60.0% [47.4,71.4]；B1 36/76=47.4% [36.5,58.4]；correct adoption 20/136=14.7% [9.7,21.6]；unedited FP 5/72=6.9% [3.0,15.2]）；按 source_group 分组 bootstrap（1000次，seed20261224）的 F1 CI：Agent current136 .499 [.368,.622]；TruFor strong combined336 .557 [.477,.637]；PIM strong .463 [.373,.544]；dual same-region with strong .614 [.540,.686]。
- **阈值泛化探索**（只作关联/sanity，不作正式独立成绩）：
  * 候选级 TruFor hit logistic：仅运行时可见特征(mean_response,reliability_mean,peak_response,area_fraction,bbox_area_fraction,compactness,aspect_ratio,inside_minus_outside,n_components)，排除GT/数据集/路径/编辑方式；n=3111 edited raw components，hit=100；StratifiedGroupKFold(source_group) OOF AUROC .998 / AUPRC .920；leave-one-dataset-out 各数据集 AUROC .980–1.0（部分单类/少数类另注）；train orig60→hist200 AUROC .999/AUPRC .981，orig60→cross80 AUROC .995/AUPRC .753；但由于训练/测试同池反复使用、按bbox IoU≥0.1粗命中与area_fraction强偏置（系数最大 area_fraction 2.886/bbox_area 1.456），**不能解读为泛化概率/真实定位模型**；不导出、不接入运行时。
  * 图像级 dual logistic（max TruFor response/rel、max PIM response、dual_same_region_any、strong flags、max PIM area）336样本，edited124；grouped-CV OOF AUROC .776/AUPRC .726，显示简单特征有信号但远非完美，弱于图像级 score/多专家+上下文，且特征含当前强阈值flag（非纯raw）；仅探索。
  * 明确局限：历史数据多次使用，阈值选择与效果验证未真正独立；60作探索、200/80作为外部-ish验证但均非未见测试；正式结论需未来独立留出（本轮不读新260/2000）。样本过少格（如PIM≥0.95仅16编辑候选、强PIM主Agent delivered0）不据此强结论。

---

## 九、最终十二问直答（要求§15）

1. **去重后图片/编辑图/候选/缓存？** 340张唯一图片，无文件/BGR/source_group跨集合重复；可监督336（edited124/unedited212），CORD4无真值仅观察；有效GT mask 124/124；独立缓存 TruFor 340/340、PIM 340/340、meta image_sha匹配340/340；raw components 8878 TruFor/1483 PIM（候选级数量受多连通域影响，不是独立样本数）。缓存足以支持本轮所有分析，CORD无监督定位；raw cache不提交。
2. **TruFor 图级score/区域响应/可靠性哪一个对真实定位最有参考价值？** 按本轮统计，**区域响应（mean_response/peak）与候选面积/空间位置对定位命中最有判别力**；图级score富含编辑/生成信息（[0.9,1) edited 95.7%、maskIoU .719；[0.2,0.4)仍62.5%编辑候选命中）但不能替代局部定位（[0.9,1)2张未编辑强响应，低分也有命中）；**可靠性单独不是单调定位准确指标**（edited components rel<0.6 hit 4.79% vs ≥0.6 2.39%；Spearman rel vs maskIoU −0.20；条件高响应下各档无单调，仅response≥0.9&rel≥0.8达27/28=96.4%）。准确性最佳的是“高响应 + 高可靠性 + 空间/内容支持”组合；不应把任何單一数值当概率。
3. **TruFor 0.75/0.60 是否合理？更稳健工作点？** 有数据支撑部分：response≥0.75主导命中（≥0.75 hit63.9% vs 0.5–0.75 0.8%），rel≥0.60把仅response0.75的FP108/FPR.509降到25/.118、P .465→.695，但R .758→.460、F1 .577→.553，且低rel真命中被拒（016/024/67476/46335/26d2/779d等）。因此0.75/0.60合理作为保守高精度门，不是定位准确率的必要充分条件，也不应作为唯一硬门；更均衡探索点 response≥0.80&rel≥0.40（F1 .611/FPR .156）或≥0.75&rel≥0.40（F1 .624/FPR .278）提高召回但FP上升，保守≥0.90&rel≥0.80（P .963/FPR .0047/R .210）。建议保留正式档作高精度档，同时将0.75–0.90/低rel等作为分级/复核证据而非丢弃（或提示/SFT软校准）；不直接按最大F1调阈值。
4. **PIM 0.90是否合理？0.70–0.90价值？** 0.90为保守高精度强阈值合理（P .634/FPR .123；0.95 P .80/FPR .019），但代价召回仅.363；**0.70–0.90有明显参考价值**：0.7–0.8 hit17/38=44.7%，0.8–0.9 hit24/40=60%，0.9–0.95 19/30=63.3%，远高于0.5–0.6的1.2%；但0.7/0.75做二值规则FPR .495/.420，不能简单降低阈值；应作为中等/需上下文复核的PIM证据，PIM无可靠性，不能把高响应当置信度。≥0.95近乎纯（16/16 hit,maskIoU .813）但极少。
5. **为何高响应低可靠定位正确，高响应高可靠定位错误？** 低rel但定位正确例b2ca7/7f161/016/024/67476：conf 是边界带TCP的定位可靠性/误差倾向，不是P(tampered)且受响应/区域/边界、GT mask尺度影响；真实编辑区若边界/纹理模糊或位于自然复杂区可低conf，但高响应+位置/结构真实内容支持仍正确。高响应高可靠仍错位/误报例836/081 original水印、21781 c4强候选offGT等：高异常/conf 只表示模型对该局部异常响应“自洽/自信”，不代表语义上确有内容编辑；水印/生成伪影/高频边缘同样可产生高响应高conf；另domain-shift/GT mask语义与bbox粗定位也会造成“高可靠但bbox/GT不匹配”。不能把conf当篡改概率或与语义正确性等同。
6. **TruFor/PIM互补多大？同区/包含/部分是否提高可信度？** 编辑124：T hit91(73.4%)、P hit83(66.9%)、共同70、union104(83.9%)、both miss20(16.1%)；P相对T独立新增13(10.5%)，T相对P新增21(16.9%)；PIM补测价值有但有限，20/124双专家都无信号。双专家同区（overlap高IoU）比containment/partial 更特异（overlap pair both hit 38.8% vs containment .56%/partial 7%）；同区+至少一强规则F1 .612 vs T strong .553，对低可靠高响应T的同区P支持在编辑中hit 96.4%；但同区并非统计独立（未编辑overlap53/130、双专家强同区28中1 unedited、双高响应9个unedited非编辑结构），双非强同区作为二值规则FPR .486/F1 .418不可靠。结论：同区/包含/partial是**有价值的弱到中等融合特征**（overlap>containment/partial），不能当已确认篡改或独立双证据；需与原图具体结构/空间/可靠性联合。
7. **哪些情况最值得调用PIM/合理停止？** 最值得：TruFor结果不确定/非强命中/低可靠性且高响应/仅弱候选（如b2ca7/7f161/21781/41624等；actual primary136中未调用但无T命中PIM新hit有10个）；文档/小区域/低响应TruFor但PIM中高响应（DocTamper P-hit4/8 vs T1/8）等。可合理停止：TruFor强且高可靠、已精确onGT且无冲突（如44747/41587/118750强证据已足；但118750模型仍拒，说明停止补PIM不等于模型会采纳）；双专家均无信号/both miss（PIM也难解决，20/124）；PIM历史无同区/低信号情况。PIM不应仅因“多一个专家”或历史缓存命中而默认调用；也不应在TruFor强证据时期待PIM大幅增益，且需防Glide式PIM无可靠性误导。当前Agent仅6.6%调用PIM，存在潜在覆盖缺口（10个未调用new hit），但实际9次调用0 new hit，说明路由需按证据质量而非日志计数优化。
8. **MLLM无强候选正确检出多少？靠什么？** primary136中无strong delivered但模型local Tampered共11例（10.4%无强组），其中被离线证实correct_tampered_adoption（引用命中+编辑真值）6例：67476（双非强同区融合F）、024 cat、016 letter、46335/26d2人脸、779d文档（单专家非强+视觉/内容综合E）；另有081 ostrich edited采纳非强onGT c1避开强水印c2（虽有strong交付故不属“无强组”，但属非强采纳能力）。这些案例依靠具体原图内容/位置/真实编辑区一致性与同区PIM支持，而非只看strong阈值。
9. **排除多少专家误报/错误否决多少正确证据？相对简单规则净收益？** primary136：正确否决专家非编辑响应C=47（local Not tampered且有交付候选） vs 错误采纳专家假响应D=5（FP：51724/0824/Glide/836/081 original）；专家正确但模型未正确采纳 Bflag21（primary B14+G6+I1等） vs 正确采纳 Aflag20（primary A14+E5+F1）；标签对但证据/定位错 J3；未调用潜在补救K24。相对固定规则label-only净收益为负（vs TruFor strong −17，vs PIM strong −8，vs OR −18，vs dual with strong −18，vs dual any −5）；label+loc相对dual any +3，其余 −10~−23。结论：MLLM确有“正确否决C、非强综合E/F”的正贡献，但当前“拒强/误升/过度Uncertain/引用错”损失更大；不能宣称MLLM相对简单规则有稳定正净收益（且fixed规则无弃权、使用全量缓存，比较更利fixed）。改进方向是提升MLLM证据理解/校准而非仅加控制器硬规则。
10. **当前局部检出不足的主要瓶颈（量化排序，不重叠相加）？** ① **MLLM证据采纳/视觉解释/弃权校准**：primary136中strong命中错误拒绝5/18=27.8%，非强命中正确采纳仅6/21=28.6%，Bflag21、G6、J3、D5；编辑错误/漏检主要来自模型拒正确证据(d079/118750/41624/815等)和错误升级(51724/0824/Glide/836/081orig)。② **专家定位能力（尤其自然/文档/几何）**：edited124中TruFor miss33、PIM miss41、双专家均miss20（16.1%）；DocTamper T1/8/P4/8，FFHQ-Diffusion T2/4，FakeFlickr T5/10；a723/9680几何变换即使PIM也难。③ **候选/空间证据阈值与投递**：强候选规则漏掉非强真命中（016/024/67476等）、top1≠highest（101/329）、815正确候选未投递（I）、双专家同区/false strong（20 unedited P strong in T非强P强同区场景）；PIM 0.7–0.9被丢弃价值。④ **验证/工程语义（次要但可修正）**：未测PIM负向/预算限制虚构（51724、b2ca B0）漏检；PIM候选/无可靠性语义混淆；这些不是检测性能唯一原因但可导致错误证据/FP。排序：MLLM采纳/校准 ≈ 专家域定位 > 阈值/融合/投递 > 验证语义；三者有交互但不可简单相加为“总损失”。
11. **下一阶段保留分档/调阈值/连续证据/简单融合/SFT？** 数据支持：**保留现有分档作为高精度档，不直接改0.90/0.60/0.75硬阈值**（改0.75/0.40等FPR大增；PIM降到0.7 FPR .495）；探索**连续/分级证据**（多档响应+可靠性+面积/峰值/spatial支持，避免单硬阈值丢弃非强真命中；但需独立留出校准，不把product当概率）；**简单融合/空间规则**有中等增益（dual same-region with strong F1 .612 vs TruFor strong .553）但有限/FPR仍高/未编辑误报，可作辅助特征不宜单独作标签规则；**SFT/提示校准**优先级最高，因为MLLM B/G/J/D类损失大于专家增量且很多是视觉解释/证据采纳/弃权问题（需针对强证据采纳、自然结构具体反证、非强综合、PIM语义/置信度做偏好/监督数据）；**不**在运行时读数据集名调阈值。风险：历史池重复使用/小样本/领域偏移，所有改法需新独立验证。
12. **若只做三项改动，最推荐？** ① **MLLM证据采纳与反证校准（提示/SFT优先）**：针对强/高响应正确证据不得被“无可见痕迹/泛纹理/光照/压缩”否决（d079/118750/41624/815等），非编辑结构（水印/金属反光/整图生成伪影/自然边缘）不得靠“无具体结构解释”升级（51724/0824/Glide/836/081orig），区分合理弃权vs不必要弃权（G/H），并要求引用/定位一致（J/I）；修改位置：提示词/候选证据表述与后续SFT偏好数据（不改控制器硬标签规则）；验证：A1Fix60+B1 76配对双口径+FPR/弃权/引用正确率+人工工作台；副作用：可能提高非强采纳/FP，需同时保留具体反证标准与边界案例。② **专家证据分级/软融合+候选投递修正（工程+提示，不直接改死阈值）**：保留strong档，同时把非强高响应/中可靠/PIM≥0.7-0.9作为分级证据与空间关系/证据摘要投递，修正815类正确候选未投递/top1与highest差异/同区候选合并语义；PIM无可靠性显式标注，考虑简单空间支持特征而非乘积概率；修改位置：`candidate_regions/evidence_tokenizer`展示字段、PIM/双专家候选投递与路由（不是改strong阈值）；验证：离线重算阈值/路由表+当前136关键案例+新独立留出；副作用：调用成本增加/PIM无可靠性误导/未编辑误报（需门控）。③ **验证与审计补洞（工程安全）**：扩展未调用/不可用工具负向/预算/能力声明校验（51724“PIM未复现异常”、b2ca B0虚构预算/工具限制），区分实际调用vs离线历史缓存，修复/补强LAST CHECK允许retest却结案（7f161 B1）与负向未测声明漏检；修改位置：`state_machine/validation_pipeline.py`（claims/负向语义）、controller review/state 反馈、trace audit；验证：离线回放+真实fast/deep小跑+现有60/80评测；副作用：过严可能误伤“工具不测局部/尚未测量/计划”能力句，需保守语义/测试。三项优先顺序：①/②决定检测上限，③防止错误证据/审计失真；阈值不先动。

---

## 十、新发现/遗留登记与环境限制

- **本轮新增待登记 KNOWN_ISSUES（BB 节，区分类型）**：
  1. **工程缺陷（已证实）**：`b2ca746917ec74921c37` B0 report/reasoning 在 `executed_order=['probe','trufor']`、PIM可调用、预算未耗尽时声称“当前预算和工具限制下，无法调用PIM进行补充测量”（虚构限制；与P-02/BA-1同族，但属于能力/预算限制虚构而非未测阴性；当前objective/evidence pass未拦截）。
  2. **工程/审计边界**：`7f1614ff5ac79928a721` B1未实际调用PIM（order probe,trufor），独立历史PIM命中不能当B1已收到双专家证据；B1 LAST CHECK `candidate_exclusion` 记录 `applicable_tools=['pim']`、允许retest，但 `after_check=concluded_without_new_measurement`，模型未补测/未采纳；需在报告/工作台显式区分实际调用与离线缓存（已做），并研究是否应更明确提示（不自动改判）。
  3. **工程/验证边界（已有BA-1）**：51724 authentic A1未调用PIM却负向称“PIM未在请求区域复现异常”，objective/evidence pass——再次确认需结构化claims/未测专家否定声明校验。
  4. **评测口径边界**：d721a0f0 bbox IoU GT .036（<.1）但 mask IoU .134（≥.1）；项目现有 loc_hit 用 bbox≥.1 会把该文档局部命中判负；建议报告/后续评测同时列 bbox/mask/IoU敏感性，不仅以bbox粗命中或任意像素交集当准确定位。
  5. **模型能力/校准（P-22/23类）**：强命中错误拒绝（d079/118750/41624/815等）、非编辑自然结构误升级（51724/0824/Glide/836/081orig）、不必要弃权G、引用错位置J、阈值依赖/视觉解释不一致；更适合提示/SFT校准，控制器硬规则无法解决。
  6. **专家/数据能力限制**：双专家均miss20/124（16.1%），旋转/缩放/平移/自由变形/小区域/文档编辑等TruFor/PIM能力边界；PIM 0.7–0.9有参考价值但误报高；历史数据多次使用/小样本/缩放confound/掩码语义不统一；需新独立hold-out验证，不能把本轮探索当正式泛化。
  7. **假设待验证（不放运行时）**：双专家同区支持/证据分级/简单融合能改善模型采纳与检出，但当前证据显示净收益有限且非独立；须先做提示/SFT小规模配对实验与新留出验证；不先把阈值/融合公式写死。
- **限制**：PIM无可靠性/无官方图级分数，派生指标非校准概率；TruFor conf语义虽经官方代码核实（TCP+MSE边界带），但跨数据集可靠性解释未校准；mask语义异质；edited图多为对象/区域级，bbox命中不等于像素精确；历史200图用于策略研究后不能再当未来未见泛化证据；未读取新260/2000；脚本仅离线CPU，已保留全部数据/缓存只读，不重新调用专家/MLLM。

---

## 十一、可复现与交付清单

- **脚本**：`scripts/expert_evidence_14195_common.py`（数据/缓存/候选/空间/统计）、`scripts/analyze_expert_evidence_14195.py`（manifest/audit、TruFor/PIM候选/矩阵/扫阈/PIM增量，支持 `--resume` 复用已有基础CSV）、`scripts/analyze_mllm_contribution_14195.py`（A1/B1/A0/B0证据采纳/基线路由/领域/泛化）、`scripts/finalize_expert_analysis_14195.py`（补充双专家/路由/置信区间/图级分档）、`scripts/build_cases_14195.py`、`scripts/build_figures_14195.py`、`scripts/build_workbench_14195.py`；测试 `tests/test_expert_evidence_14195.py`。
- **复现命令**（在 repo 根，CPU 离线；已运行产物也在仓库/实验目录）：
  `python scripts/analyze_expert_evidence_14195.py`（或 `--resume`）→ `python scripts/analyze_mllm_contribution_14195.py` → `python scripts/finalize_expert_analysis_14195.py` → `python scripts/build_cases_14195.py` → `python scripts/build_figures_14195.py` → `python scripts/build_workbench_14195.py`；测试 `python -m pytest tests/test_expert_evidence_14195.py -q`。
- **核心文件**：`data_manifest.csv/json`、`data_overlap_and_cache_audit.json`、`evidence_definitions.md`、`trufor_image_metrics.csv`、`trufor_candidate_metrics.csv`、`trufor_response_reliability_matrix.csv`、`trufor_threshold_sweep.csv`、`trufor_image_band_summary.csv`、`pim_candidate_metrics.csv`、`pim_image_metrics.csv`、`pim_threshold_sweep.csv`、`pim_response_band_summary.csv`、`pim_feature_analysis.json`、`pim_incremental_value.csv`、`pim_routing_analysis.csv`、`dual_expert_spatial_analysis.csv`、`dual_expert_fusion_comparison.csv`、`mllm_evidence_adoption.csv`、`mllm_contribution_summary.json`、`simple_algorithm_baselines.csv`、`domain_summary.csv`、`threshold_generalization.json`、`statistical_ci_summary.json`、`merged_candidate_metrics.csv`、`cases_14195.json`、`CASE_REVIEW_14195.md`、`figures/fig01–13.png`、`workbench_14195.html`+`workbench_14195_assets/`+`workbench_14195.zip`+`workbench_14195.zip.sha256`（当前 SHA-256：`1ccffa66d853cfbf06fe2136b7c119ca25307665f95897925b1dabb97eeb68c1`，若重建以文件为准）。
- **工作台**：`workbench_14195.html` + `workbench_14195_assets/`（含 `data/wb_data.js`、`cases/` 280张缩略图）+ `figures/`；zip 独立包包含 HTML/assets/figures，全部相对路径；总览/热力表格子点击筛选/候选 explorer/案例筛选/35案例完整图与报告/`PIM actual called vs offline` 标记；已验证静态/案例资源0 missing（`workbench_14195_build.json`）。
- **同步文档**：`plan.md §14.195`、`KNOWN_ISSUES.md`（新增 BB 节，保留历史编号）、`claude_operation_log.md`。

## 十二、§14.196 补充口径核对

本节为 §14.196 正式合并前的轻量 CPU 复算补充，仅核对/说明既有统计口径，不重跑模型或专家、不改运行时代码、不修改历史 records/traces/GT/专家测量值。

### 12.1 样本范围

- 原 60 图、历史 200 图及跨域 80 图合计 340 张唯一图像；按 §14.195 原始口径排除 4 张缺少适用标签的 CORD 观察样本，有效监督样本 **336 张**：局部编辑 124 张、局部未编辑 212 张；未编辑中 **129 张真实图**、**83 张纯生成图**。
- 专家缓存覆盖 340/340 张，与具备当前版本主要 Agent 裁决的样本范围不同：当前主要 Agent 检测成绩仅对应本文登记的 136 条主轨迹（A1-Fix 60 条 + B1 primary 76 条）；不能把 336 张都称作当前版本 Agent 的新评测结果。

### 12.2 TruFor 图级规则与强候选规则（已复算一致）

| 规则 | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 图级 `image_score >= 0.5` | 72 | 24 | 52 | 188 | 0.7500 | 0.5806 | 0.6545 |
| 强候选（存在 `mean_response >= 0.75` 且 `mean_reliability >= 0.60`） | 57 | 25 | 67 | 187 | 0.6951 | 0.4597 | 0.5534 |

- 图级规则在 129 张真实图产生 **16** 次误报，强候选规则 **10** 次；图级规则在 83 张纯生成未编辑图产生 **8** 次局部误报，强候选规则 **15** 次。
- `image_score >= 0.8` 共 **59** 张，其中 **54** 张确实存在局部编辑（91.5%）。
- 图级规则召回较高，但应分别评价真实图误报、纯生成图局部误报与总体真假判定；**不得**直接固化为运行时 Fake/Tampered 判定规则。

### 12.3 可靠性—实际定位相关性分口径复算

对 `trufor_candidate_metrics.csv` 按候选选择口径复算 Spearman（区域平均可靠性 vs 实际 mask IoU）：

| 候选口径 | n | Spearman |
|---|---:|---:|
| 编辑图全部原始候选 | 3111 | −0.200 |
| 每图 Top3 候选 | 317 | −0.020 |
| 每图 Top1 候选 | 124 | +0.483 |
| 平均响应 `>= 0.75` 的候选 | 119 | +0.551 |
| 面积超过全图 1% 的候选 | 149 | +0.437 |

- 编辑图全部原始候选面积中位数约 **13 px**，其中 **2424** 个面积不超过全图 **0.01%**（面积比例 `<= 0.0001`）。全样本（含未编辑图）候选的中位数/极小候选计数会因口径不同而变化，引用时务必注明“编辑图全部原始候选 3111 个”。
- 谨慎解释：原始候选数量、面积及样本贡献高度不均衡，整体负相关可能受大量极小候选驱动；在主要候选（Top1、强响应、较大面积）上可靠性仍具参考价值。但可靠性不能直接解释为“区域存在篡改的概率”，不建议直接用“区域平均响应 × 区域平均可靠性”作为统一分数，当前分析也不能证明可靠性的独立因果贡献。

### 12.4 MLLM 证据采纳问题（保留，后续 §14.197 研究，不在本轮改提示/运行时）

- d079、11875088 等强证据已准确定位，却被 MLLM 以自然视觉解释排除。
- 中低可靠性候选仍可能准确命中真实编辑区域。
- 部分中等响应或孤立高响应被过度升级为 Tampered。
- 图级证据、区域响应、可靠性与视觉证据之间的职责尚未充分区分。
- 两位局部专家在同一区域响应，不必然代表同一编辑事实已获确认。
- PIM 对 TruFor 有一定增量定位价值，但自主复核净收益仍需分析；历史缓存命中不等于模型实际调用后的改判收益。
- 工具实际可用时，模型可能错误声称受预算或工具限制无法调用。
