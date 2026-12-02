# 深判局部证据判读 SFT 候选（2026-12-02，修订版）

## 本轮修订

- A1、A2 明确归为**异常热图误响应**：热图亮，但同一区域没有内容变化，局部应为 Not tampered。
- B2 `autosplice__40745__1__q95` 补写轨迹：TruFor 只覆盖箭头，PIM 覆盖整块标志组；同区域证据足够，局部 Tampered。
- 新增 D1/D2/E1 三条 train-split 轨迹：
  - D1：TruFor 低分且可靠性低，PIM 补出同区域高响应，局部 Tampered；
  - D2：TruFor 低分且覆盖不足，PIM 仍只覆盖一部分，局部 Uncertain；
  - E1：肉眼痕迹弱，但 TruFor 高分、可靠性高、热图与船体/水线对齐，局部 Tampered。
- C1、C2 保留水印/边缘误响应对照；B1 保留“图级高分但热图不支持局部”的对照。
- 协议：deep，`probe+trufor+pim`，FIRST LOOK / LAST CHECK 关闭；assistant 是 scripted 候选写手，PROBE/TruFor/PIM 与证据 token 是真实运行；PIM 只有热图，没有分数/可靠性图；mask 只用于离线核对。

## 审核状态（2026-12-02）

| 状态 | 样本 |
|---|---|
| 已通过初审 | B2 `autosplice__40745__1__q95`、D1 `autosplice__56646__0__q95`、D2 `autosplice__45883__1__q95`、E1 `autosplice__48152__0__q95` |
| 已通过审核 | A1 `autosplice__45713__authentic__q95`、B1 `autosplice__41158__authentic__q95`、C1 `autosplice__40323__authentic__q95` |
| 仅供审核对照 | A2 `genimage__SD14__084_sdv4_00020__q95`：保留来源标签 `Not applicable`、候选 `Not tampered`、已有轨迹/热图；局部编辑真值未核实，**不进入本轮拟训练清单** |
| 仅对照 | C2 `autosplice__60480__authentic__q95`：水印/边缘对照，无轨迹 |

- 审核页：`review/index.html`；七条（A1/B1/C1/B2/D1/D2/E1）均含首轮候选答复（脚本拟写，分列画面描述、可见疑点、首调理由）。
- 正式训练清单：`training_list.csv`（七条）；训练批次：`train_7x2/training_list.csv`；A2 仅供审核对照，排除。

## 候选清单

| # | sample | 类别 | 模型看到什么 | 补测/结案 | 预期局部 |
|---|---|---|---|---|---|
| A1 | `autosplice__45713__authentic__q95` | 异常热图误响应 | 面部/颈部纹理连续；TruFor 0.536、高响应 12.8%，但整图低可靠 9.3% | 调 PIM；PIM 高响应仅 0.11%，无连贯区 → 结案 | Not tampered |
| A2 | `genimage__SD14__084_sdv4_00020__q95` | 异常热图误响应（自然纹理） | 孔雀眼斑是自然同心结构；TruFor 0.915、整图可靠性均值 0.972 | 不调 PIM；高响应已有内容解释 → 结案 | Not tampered |
| B1 | `autosplice__41158__authentic__q95` | 图级高分/热图不支持 | PROBE 0.976 假高；TruFor 0.123、高响应 0.24%，面部仅小块高光 | 不调 PIM；局部弱响应不解决整图不确定性 → 结案 | Not tampered |
| B2 | `autosplice__40745__1__q95` | 同区域证据足够 | 标志组边界硬；TruFor 0.865 只亮箭头，PIM 0.389 覆盖整块牌组 | 调 PIM 补覆盖 → 同区域证据足够，结案 | Tampered |
| C1 | `autosplice__40323__authentic__q95` | 边缘/牌面误响应 | TruFor 0.552，高响应沿警示牌边框/右缘 24.8%，整图低可靠 11.5% | 调 PIM；PIM 也亮在牌面文字/边框 → 结案 | Not tampered |
| C2 | `autosplice__60480__authentic__q95` | 边缘误响应对照 | TruFor 0.448 低于阈值，右侧边缘高响应 4.8% | 保留对照；本轮不写轨迹 | Not tampered（预期） |
| D1 | `autosplice__56646__0__q95` | 低分+低可靠，PIM 补证 | 黑白人像头部像剪贴；TruFor 0.347、整图低可靠 22.1% | 调 PIM；PIM 高响应 46.0% 覆盖面部/头发 → 结案 | Tampered |
| D2 | `autosplice__45883__1__q95` | 低分+覆盖不足 | 女子头部/上身有疑点；TruFor 0.442、高响应仅 7.0% | 调 PIM；PIM 高响应 24.4%，仍只覆盖面部/颈部 → 结案 | Uncertain |
| E1 | `autosplice__48152__0__q95` | 痕迹弱但证据对齐 | 小船肉眼无明显拼接边；TruFor 0.981、高响应 2.8%、整图可靠性均值 0.956 | 不调 PIM；TruFor 高可靠且与船体/水线对齐，证据足够 → 结案 | Tampered |

完整字段（含离线 mask IoU）见 `candidate_list_all.csv`；8 条轨迹记录见 `records.json`。

## 关键轨迹

### A1 `autosplice__45713__authentic__q95` — 热图误响应，证据足以排除编辑

- 模型看到：男子近景，面部/颈部皮肤、胡须、衣领连续；没有可见拼接边。
- 证据：PROBE `0.1516`（Real）；TruFor `0.5359`，高响应 `12.8%`，可靠性均值 `0.850`、低可靠 `9.3%`；高响应没有对应内容变化。
- 补测：因可靠性并非整片高可靠，调用 PIM；PIM 高响应仅 `0.11%`，没有补出连贯区域。PIM 无分数/可靠性图。
- 结论：`Real / Real / Not tampered`。判读要点：热图命中但内容能解释时，足够排除编辑；PIM 的“亮”不能改写为 Tampered。

### A2 `genimage__SD14__084_sdv4_00020__q95` — 自然纹理误响应，整图生成与局部独立

- 模型看到：孔雀羽毛眼斑，同心圆结构规则、边缘自然。
- 证据：PROBE `0.9999`（AI-generated）；TruFor `0.9152`，高响应 `3.7%`；整图可靠性均值 `0.972`、整图低可靠 `0.17%`，眼斑区域高可靠；高响应恰好落在自然眼斑，没有编辑边界。
- 结案：不调 PIM；局部没有可定位的编辑内容，热图亮不等于局部编辑。
- 结论：`Fake / AI-generated / Not tampered`。原数据局部真值是 `Not applicable`；当前 schema 不接受该标签，候选按“无内容变化”写 Not tampered，审核时请确认这个映射。

### B2 `autosplice__40745__1__q95` — 同区域 TruFor+PIM 证据足够，判 Tampered

- 模型看到：黄色菱形牌、圆形箭头牌和空白横牌组成标志组；牌组与天空/立柱边界硬，空白横牌像后贴。
- 证据：PROBE `0.9988`；TruFor `0.8647`，高响应 `3.2%`，只落在圆形箭头牌；整图可靠性均值 `0.938`、整图低可靠 `1.1%`，箭头区域可靠但覆盖不到空白横牌/菱形牌。
- 补测：调用 PIM；PIM 高响应 `38.9%`，覆盖整块标志组，与 TruFor 的箭头响应、原图牌组边界在同一区域相互补充；`suspicious_regions[].evidence` 同时引用 TruFor 与 PIM 两个证据 ID。
- 离线核对：PIM 图与 mask 的 IoU `0.881`、precision `0.993`、recall `0.887`；TruFor high 与 mask 的 IoU 只有 `0.074`（precision `1.0`，recall `0.074`）。这正是“TruFor 覆盖不足、PIM 补齐”的案例。
- 结论：`Fake / Uncertain / Tampered`。整图只有 PROBE 高分，按 Uncertain；局部因同区域证据足够写 Tampered。

### D1 `autosplice__56646__0__q95` — 低分低可靠，PIM 补证后判 Tampered

- 模型看到：黑白人像，男子头部/面部像从另一张图剪贴到灰色背景，头发/脸颊边缘生硬。
- 证据：TruFor `0.3470` 低于阈值，高响应 `28.5%` 落在面部/头发；整图可靠性均值 `0.780`、整图低可靠 `22.1%`，面部/头发区域在可靠性图上偏蓝/黄、区域可靠性低；单看 TruFor 不能确认，也不能排除。
- 补测：调用 PIM；PIM 高响应 `46.0%` 覆盖面部和头发大部分区域；PIM 没有可靠性图，但与 TruFor 命中区域、原图剪贴边界三者对齐；`suspicious_regions[].evidence` 同时引用 TruFor 与 PIM 两个证据 ID。离线 PIM-mask IoU `0.772`。
- 结论：`Fake / Uncertain / Tampered`。判读要点：TruFor 低分且低可靠时，不能直接写 Not tampered；PIM 补出同区域证据后才足以确认 Tampered。

### D2 `autosplice__45883__1__q95` — 低分且覆盖不足，保持 Uncertain

- 模型看到：女子对麦克风唱歌，头发/肩部与背景轻微不连续，头部/上身像被放到另一张照片里。
- 证据：TruFor `0.4421` 低于阈值，高响应仅 `7.0%`，集中在面部/颈部；整图可靠性均值 `0.831`、整图低可靠 `5.8%`；PIM 补测后高响应 `24.4%`，仍只覆盖面部/颈部，没有覆盖头发和肩部的大部分疑点。离线 PIM-mask IoU 仅 `0.356`。
- 结论：`Uncertain / Uncertain / Uncertain`。判读要点：现有证据只能说明“值得怀疑”，既不足以确认整块编辑，也不能凭低分排除编辑；这是“证据不足”的正例。

### E1 `autosplice__48152__0__q95` — 肉眼痕迹弱，但异常+可靠性+内容对齐，判 Tampered

- 模型看到：水面小船、岸线和“Strong Tides”告示牌；船体、水面、倒影基本连续，肉眼没有明显拼接直线。
- 证据：PROBE `0.0126`（Real）；TruFor `0.9811`，高响应 `2.8%`，峰值正好在船体；整图可靠性均值 `0.956`、整图低可靠 `0.3%`，船体区域高可靠；热图与船体轮廓、船内杂物、水线关系对得上。
- 结案：不调 PIM；TruFor 已给出高可靠、与内容对齐的局部证据，PIM 只提供热图、没有可靠性图，不会补出更强判据。
- 结论：`Fake / Real / Tampered`。判读要点：肉眼痕迹弱不等于没有编辑；异常响应、区域可靠性和原图内容三者一致时，证据足以确认局部 Tampered。

## 对照案例

- B1 `autosplice__41158__authentic__q95`：PROBE `0.976` 假高，TruFor `0.123`、高响应 `0.24%`；局部 Not tampered，整图 Uncertain。教模型不要把图级高分改写成整图生成，也不要凭局部弱响应确认编辑。
- C1 `autosplice__40323__authentic__q95`：TruFor `0.552`、边缘高响应 `24.8%`、低可靠 `11.5%`；PIM 高响应 `26.7%` 也亮在牌面/边缘；局部 Not tampered。教模型把水印、牌面文字、画面边缘的高响应和内容变化分开。
- C2 `autosplice__60480__authentic__q95`：TruFor `0.448` 低于阈值，右侧边缘高响应 `4.8%`，PIM 高响应 `0.39%`；保留为边缘误响应对照，本轮不写轨迹。

## 判读规则小结

- **足以排除编辑（Not tampered）**：热图亮但同一区域有可见的自然/结构解释，且没有内容变化；或热图很弱且无内容变化。A1、A2、B1、C1 属此类。
- **证据不足（Uncertain）**：有具体局部疑点，但 TruFor 低分/低可靠、覆盖不足，PIM 补测后仍覆盖不足；既不能确认也不能排除。D2 属此类。
- **足以确认编辑（Tampered）**：TruFor 低分但 PIM 补出同区域高响应并与原图内容对齐（D1）；或 TruFor 高分、可靠性高、热图与内容对齐（E1、B2 的箭头部分 + PIM 的牌组覆盖）。B2、D1、E1 属此类。
- 深判中，整图来源和局部编辑分开：A2 整图 AI-generated 但局部 Not tampered；E1 整图 Real 但局部 Tampered；B2/D1 整图 Uncertain 但局部 Tampered。

## 隔离与来源

- 九条均来自 `sft_candidates_20261127` screening 的 `split=train`（AutoSplice Authentic/Forged、GenImage SD14）。
- 均不在 prior 24/9 条 SFT 训练清单；与 200 图 dev、30 图验证、五数据集 40 图、EditBench 开发/留出集无重叠；EditBench 100 对留出集未使用。
- 审计见 `isolation_audit.json`；mask 只用于 B2/D1/D2/E1 的离线覆盖面核对，不进入助手上下文。

## 产物

- `manifest.json`：九条候选、类别、真值、screening/PIM 证据；
- `candidate_scripts.json`：八条 scripted 轨迹（C2 仅对照）；
- `records.json`、`traces/`：真实 PROBE/TruFor/PIM 运行与证据 token；
- `candidate_list_all.csv`：九条候选清单；
- `pim_measure_all/{pim_measurements.json,maps/}`：九条候选的真实 PIM 热图与统计；
- `isolation_audit.json`；
- 运行器：`scripts/run_deep_local_candidates.py`；PIM 测量：`scripts/measure_pim_train_candidates.py`。

## 边界

本轮只做候选、轨迹和真实工具测量；**未训练、未转 final_v2、未使用 EditBench 留出集、未改阈值/专家/控制器规则**。候选文本仍需人工审核；A2 的 `Not applicable → Not tampered` 映射、D2 的 `Uncertain` 结论、B2/D1 的 PIM 同区域判断是审核重点。
