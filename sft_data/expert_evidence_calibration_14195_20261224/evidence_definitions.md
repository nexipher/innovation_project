# §14.195 证据定义、来源与校准状态核对（只读）

本文件基于当前代码与本地官方实现核对，**未修改任何运行时定义**。所有数值都是专家输出或本项目离线统计，除特别说明外**不是经过校准的篡改概率**。

## 1. TruFor

### 1.1 官方输出（本地官方仓库与适配器核对）

- 官方仓库：`/root/autodl-tmp/third_party/TruFor/`（README/docs + `TruFor_train_test/test.py`、`lib/core/criterion_conf.py`）。
- **像素级 anomaly map**：`test.py` 中 `pred = softmax(logits, dim=0)[1]`；每像素是二分类（pristine vs forged）的模型响应。适配器字段 `map`（`experts/trufor.py:62,471-475,502-517`）。项目把它称为“异常响应/异常热图”。
- **图级 manipulation anomaly/integrity score**：`test.py` 中 `det_sig = sigmoid(det)[0]`（`det_head`），适配器字段 `score`、`raw_metric`；本项目记录阈值 `HIGH_RESPONSE_THRESHOLD=0.5` 作为适配器 `threshold`（`experts/trufor.py:62,502-517`）。**不是本地校准过的概率**（token `interpretation_text_raw` 明确提示未校准；本项目另有 `calibrated_likelihood` 缺省不建立方向/概率）。
- **像素级 reliability/confidence map**：`test.py` 中 `conf = sigmoid(conf_head)[0]`；官方训练目标（`lib/core/criterion_conf.py`）是对预测正确类概率 TCP 的 MSE：先对 GT mask 做腐蚀得到 `target1`（可靠前景）、膨胀得到 `target0`（可靠背景），只在边界带 `valid` 区域回归。官方 README/docs 描述为 reliability map，highlights areas where localization predictions may be error-prone；高 conf = 模型对其局部预测更可信/较可靠，低 conf = 容易定位出错。**它不是局部被篡改的概率，也不是独立于 anomaly 的第二检测器**；本项目称为“同区可靠性”并取候选 mask 内均值（`state_machine/candidate_regions.py:88-90`）。官方 `confpool` 将其用于整图检测头；本项目未让 conf 直接改 candidate 响应/排序（仅 rank_score 用 mean response；`candidate_regions.py:95,190`），strong flag 使用 mean response 与 mean reliability 双阈值（`candidate_policy.py:123-137`）。
- 官方 `score`/`map`/`conf` 的**校准到概率**、跨数据集校准曲线：**待核实/未做**；本项目未建立“TruFor score=真实篡改概率”的结论。

### 1.2 本项目自设的统计与流程（非官方）

- **输入/缓存**：原图直接送入 TruFor（TruFor 自行缩放），缓存 key 由实际输入 BGR 像素字节 + 权重 sha256 + recipe `trufor-v1` + experiment `trufor_ph3` + 高响应阈值 0.5 生成（`experts/trufor.py:180-197`）；离线评分统一将 map/conf 线性插值到实际输入图尺寸（`candidate_regions._resize`、§14.195 common `load_maps`）。
- **高响应像素**：`map >= 0.5`；`HIGH_RESPONSE_THRESHOLD=0.5` 的注释称 TruFor camera-ready 的局部定位指标用 0.5（`experts/trufor.py:55-62`）；该阈值是项目选定的高响应工作阈值，不是“已校准概率 0.5”。
- **候选生成**：对 `map >= 0.5` 做 8 连通域，每个连通域为一个候选（`candidate_regions.py:63-108`）。每个 raw component：
  - `mean_response` = 连通域 mask 内 map 均值（≥0.5 由构造决定）；
  - `peak_response` = 连通域内 map 最大值；
  - `reliability_mean` = 连通域 mask 内 conf 均值；
  - `area_fraction` = 连通域面积 / 全图像素；
  - `rank_score` = `mean_response * sqrt(area_fraction)`（`candidate_regions.py:88-95`）——**项目离线经验排序公式，非官方分数**；
  - 候选按 rank_score 降序（并列按面积）排序；默认 `max_candidates=3`（`candidate_regions.py:354,418-420`）；单专家候选 id 依次 c1..；双专家同会话时对 TruFor/PIM 组件 pair 按实际 mask IoU≥0.20 贪心配对合并（`MERGE_IOU=0.20`，`candidate_regions.py:31,441-466`），合并 mask=并集，mean=max 两组件，rank=max 两 rank，reliability=trufor conf 在并集 mask 的均值，未配对组件各自保留，最终排序取 top3；稳定 ID 按 bbox IoU≥0.20（`candidate_regions.py:216-269`）。**没有证据表明该候选生成阈值/排序已使用独立留出集完成概率校准**；本轮分析显示其行为是经验规则。
- **强候选**：`TruFor own-region mean_response >= 0.75 AND same-region reliability_mean >= 0.60`（`state_machine/candidate_policy.py:123-137`；`controller._candidate_is_strong` 复用）。历史来源：§14.113.1/§14.136/§14.138 的经验策略阈值（plan/CONTROLLER_AUDIT/EXPERIMENT_REVIEW 记录），不是 TruFor 官方阈值，也非本轮前经过严格留出概率校准的阈值。top-level `strong_candidate` 是任意来源 per-source strong 的 OR；双专家合并候选的 per-source 各自计算（不会把 PIM 响应或可靠性借给 TruFor）。
- **定位命中**：项目历史口径 `bbox IoU(GT bbox) >= 0.1`（`scripts/eval200_14142_common.py:123,160`；`utils/eval_metrics.py:265-267,373`）；本报告同时给 `mask IoU>=0.1/0.3/0.5` 敏感性（原始 component mask 与 GT mask；GT bbox 来自 mask 像素包围盒）。注意 bbox 命中与 mask 命中并不等价（例：d721a0f0 的 bbox IoU 0.036 但 mask IoU 0.134）。
- **图级分数与候选关系**：TruFor `score` 是整图 det 头输出，候选来自 `map` 连通域 + conf；两者并非同一头/同一证据。本轮不假设 `score` 可直接替代局部候选，也不假设 `score` 高低必然对应候选准确。

## 2. PIM（ChenqiKONG/PIM）

- 官方/适配器（`experts/pim.py:1-28,35-68,188-230`）：
  - 仅输出 **像素级 manipulation probability map**（模型 softmax 了两类，适配器取 `softmax(logits,1)[:,1]`，将 512×512 结果以 `cv2.resize` 映回原图，存储 8-bit `map_uint8`；加载时 /255）。
  - **没有官方图级检测分数**（`has_image_level_score=false`；`raw_metric=None`；`threshold_diagnostics` 仅是项目对 0.5/0.75/0.9 的离线统计）。
  - **没有独立可靠性/置信度图**（`experts/pim.py:4,319,344`）；本项目**不虚构 PIM 可靠性分数**。`strong_candidate` 仅按自有区域 mean_response >= 0.90（`candidate_policy.py:125,170`），是项目经验强响应阈值，**不是官方阈值，也不是概率校准**。
  - 官方输入：BGR→RGB→resize 512×512→ImageNet mean/std→模型；高响应区域 bbox 由 `prob >= 0.5` 像素包围盒 + 5% padding，若无高响应则 peak-context fallback（`experts/pim.py:35-68`）；`HIGH=0.5` 是提取/摘要阈值。
- 项目自设离线统计：`anomaly_peak`（max map）、`anomaly_mean`、`high_response_fraction`、peak 位置；候选提取同 TruFor（map>=0.5 的 8 连通域），mean_response/peak_response/area_fraction/rank_score 同公式；`max_component_mean_response`、`max_component_area_fraction`、`high_response_fraction`、`max_component_rank_score` 等**均为本项目离线构造的派生图像级指标**，不是 PIM 官方图级分数。
- 待核实：PIM 输出是否校准为真实编辑概率、不同数据集/压缩下的阈值稳定性；官方实现未见 0.90 强阈值；本轮仅评估其经验效果。

## 3. 双专家空间关系（§14.175–177 既有实现，本轮复用不改）

- `state_machine/spatial_relations.py:18-24`：`overlap_mask_iou=0.20`、`containment_coverage=0.80`、`partial_overlap_coverage=0.20`，高响应阈值 `0.5`。
- 对每对 TruFor/PIM 原始候选实际响应 mask 计算：交集像素、union、mask IoU、TruFor 被 PIM 覆盖比例、PIM 被 TruFor 覆盖比例；分类：
  - intersection=0 → `disjoint`；
  - mask IoU ≥0.20 → `overlap`；
  - 否则若 TruFor 被 PIM 覆盖 ≥0.80 → `containment: pim_contains_trufor`；若 PIM 被 TruFor 覆盖 ≥0.80 → `containment: trufor_contains_pim`；
  - 否则 max(coverage) ≥0.20 → `partial_overlap`；否则 `weak_overlap`。
- `bbox_overlap_but_mask_disjoint` 单独统计（bbox 相交但实际 mask 无交集）；
- 候选合并规则是独立的一对一贪心 IoU≥0.20 合并（只在 runtime 有 top3 合并候选时）；**空间关系是描述性事实，不是统计独立的双证据概率，也不直接决定标签**（`spatial_relations.py:1-10`）。`same_region_actual_mask` 本轮定义为 relation ∈ {overlap, containment, partial_overlap}；`weak_overlap` 不算同区支持。

## 4. 离线统计阈值与评测口径

- **候选响应/可靠性分档**（§14.195 common）：响应 [0,.5),[.5,.6),[.6,.75),[.75,.9),[.9,1]；可靠性 [0,.3),[.3,.5),[.5,.6),[.6,.8),[.8,1]；PIM 响应 [0,.5)...[.95,1]；TruFor 图级 score [0,.2)...[.9,1]。注意：由于候选由 map≥0.5 连通域构成，**候选 mean_response<0.5 的档位结构性为空**（PIM 与 TruFor raw components 均值≥0.5）；不得把提取阈值 0.5 以下的行为外推为“已测量”。
- **强候选阈值扫描**：响应候选 [0.55..0.90] × 可靠性 [0.30..0.80]；规则包含仅响应、仅可靠性、联合、当前正式规则（0.75/0.60）、简单乘积 mean×rel（仅对照，不推荐/不假设合理）；PIM 扫描 [0.50..0.95]；所有扫描仅对现有 raw components（≥0.5 提取）有效。
- **定位命中/评测**：主定位命中沿用项目 bbox IoU≥0.1；均报告 bbox/mask IoU 指标；Agent 评估区分 local label、suspicious_regions 定位、证据引用、实际采纳、both label+localization；未将整图 overall 判对计作局部成功。
- **GT mask 语义限制**：不同数据集 mask 语义不同（FakeFlickr `request` 是生成式编辑请求区域而非逐像素编辑轨迹；OpenForensics `face_region` 是人脸标注区域；DocTamper `text` 是文字篡改掩码；COVERAGE `forged` 是伪造目标区；Columbia edgemask 边框语义等；见 `pilot50_cross_domain_14171_20261222/DATASET_INVENTORY.md`）。本轮严格沿用项目提供 GT mask 做离线评测，所有“命中/准确”均按该 GT 口径解释，不代表严格像素级真实改动轨迹。

## 5. 未校准/不可声称清单

1. 不把 TruFor `score` 或 `mean_response` 解释为“真实篡改概率”；不把 `reliability_mean` 解释为“局部被篡改概率”。
2. 不把 PIM 响应当作可靠性；不为 PIM 生成置信/可靠性字段。
3. 0.75/0.60/0.90、0.5 提取阈值、IoU≥0.1/0.2/0.8、rank_score 等均为历史/项目经验工程参数；本轮分析给出数据支持/风险，但未证明其可作校准概率。
4. 历史数据（60/200/80）已多次用于项目迭代，阈值扫描/逻辑回归仅作探索性关联与泛化 sanity check，不能包装成正式独立泛化成绩；未在新260/正式2000留出集验证。
