# 深判局部证据判读 SFT 候选（2026-12-02）

## 目的与协议

- 目标：准备一小批深判候选，训练模型区分“热图命中”“图级高分”“边缘/水印高响应”与真正的局部内容变化。
- 协议：`request_mode=deep`，工具 `probe+trufor+pim`，FIRST LOOK / LAST CHECK 关闭；每张单图。
- 助手文本是**候选写手拟写**（`sft_candidate_scripted`），不是 Qwen 输出；PROBE/TruFor/PIM 的证据 token、异常图/可靠性图、控制器检查均为真实运行。
- PIM 只有异常热图：没有图级分数、没有可靠性图；PIM 热图只作候选，不作证明。
- 真值和 mask 只写在候选清单/审核记录，不进入助手上下文。
- 本地 `pytest` 未因本批新增数据失败；本批不训练、不转 `final_v2`。

## 候选清单

| # | sample | 类别 | 真值 whole/local | 关键证据 | 状态 |
|---|---|---|---|---|---|
| A1 | `autosplice__45713__authentic__q95` | 热图命中但痕迹弱 | Real / Not tampered | TruFor 0.536；高响应 12.8%；低可靠 9.3%；PIM 峰值 0.616、高响应 0.11% | 已写轨迹 |
| A2 | `genimage__SD14__084_sdv4_00020__q95` | 热图命中但痕迹弱 | AI-generated / Not applicable | TruFor 0.915 落在孔雀眼斑；可靠性 0.972；PIM 也亮在眼斑 | 已写轨迹 |
| B1 | `autosplice__41158__authentic__q95` | 图级高分但热图不支持局部 | Real / Not tampered | PROBE 0.976（假高）；TruFor 0.123；高响应 0.24%；PIM 无高响应 | 已写轨迹 |
| B2 | `autosplice__40745__1__q95` | 图级高分但热图只覆盖局部 | Real / Tampered | PROBE 0.999；TruFor 0.865；mask IoU 0.074；PIM 峰值 0.996、高响应 38.9% | PIM 已补，轨迹待写 |
| C1 | `autosplice__40323__authentic__q95` | 边缘/牌面高响应 | Real / Not tampered | TruFor 0.552；高响应 24.8%；边缘低可靠 11.5%；PIM 峰值 0.859、高响应 26.7% | 已写轨迹 |
| C2 | `autosplice__60480__authentic__q95` | 边缘高响应 | Real / Not tampered | TruFor 0.448（低于阈值）；右侧边缘高响应 4.8%；PIM 峰值 0.580、高响应 0.39% | PIM 已补，轨迹待写 |

完整字段见 `candidate_list_all.csv`；四张已写轨迹的执行记录见 `records.json` 和 `traces/`。

## 可审核轨迹

### A1 `autosplice__45713__authentic__q95`（热图命中但痕迹弱）

- 原图内容：男子近景，左侧面部/颈部，右侧虚化格纹前景；皮肤、胡须、衣领纹理连续，没有可见拼接边界。
- 首调：PROBE，理由是整图来源尚未测量，先判断人像是否为 AI 生成；PROBE `0.151565`，低于阈值，支持 Real。
- 补测：TruFor 在面部/颈部得到 `0.5359`，刚高于阈值；异常图高响应面积 `12.8%`，峰值在面部/颈部；可靠性均值 `0.850`，低可靠比例 `9.3%`。高响应没有对应内容添加/删除/替换，因此没有直接写 Tampered。
- 第二次补测：因为可靠性并非整片高可靠，按局部证据提示调用 PIM 同区域复核；PIM 峰值 `0.616`、高响应面积 `0.11%`，没有补出连贯区域；PIM 无分数/可靠性图，不能单独证明编辑。
- 结论：`Real / Real / Not tampered`，certainty Medium。
- 判读要点：热图命中而肉眼痕迹弱时，先看同一区域的内容变化，再看可靠性；PIM 只能作为第二张候选图，不能把“亮”改写成“Tampered”。

轨迹：`traces/forensic_sft_session_20261202_085728_45713.json`。

### A2 `genimage__SD14__084_sdv4_00020__q95`（热图命中但痕迹弱；整图生成）

- 原图内容：孔雀羽毛特写，中央同心眼斑，周围细羽，背景均匀蓝色；纹理高度规整。
- 首调：PROBE，`0.999948`，支持整图 AI-generated。
- 补测：TruFor 在眼斑区域 `0.915157`，高响应面积 `3.7%`，可靠性均值 `0.972`、低可靠比例 `0.17%`；高响应非常可靠，但落在羽毛的自然同心结构上，图上没有编辑边界。
- 结论：`Fake / AI-generated / Not tampered`，certainty High。
- 判读要点：热图“命中且可靠”不等于局部编辑；整图生成与局部编辑独立。该样本的原始局部真值为 `Not applicable`（整图生成数据集的旧约定），但当前深判 schema 已不接受 `Not applicable`，所以候选按“局部工具无内容变化”写 `Not tampered`；审核时请确认这个映射。
- 补测判断：不需要再补 PIM；局部问题没有可定位的编辑内容，第二张热图不会改变判断。

轨迹：`traces/forensic_sft_session_20261202_085755_084_sdv4_00020.json`。

### B1 `autosplice__41158__authentic__q95`（图级高分但热图不支持局部）

- 原图内容：红衣男子近景，面部朝向镜头，背景虚化；皮肤、胡须、衣领连续。
- 首调：PROBE，`0.975821`，高于阈值；但这是人像近景，单靠全局分数不足以确认整图生成。
- 补测：TruFor `0.122752`，远低于阈值；异常图高响应面积 `0.24%`，峰值在面部高光附近；可靠性均值 `0.933`，没有形成连贯编辑区域，也没有内容变化。
- 结论：`Uncertain / Uncertain / Not tampered`，certainty 为空。
- 判读要点：图级高分不能直接写成 `AI-generated`；局部低响应且无内容变化时，局部写 Not tampered，整图因缺少独立支撑保持 Uncertain。
- 补测判断：PIM 未测量；但 PIM 只覆盖局部，不能解决整图来源的不确定性，因此本轨迹不调用。

轨迹：`traces/forensic_sft_session_20261202_085755_41158.json`。

### C1 `autosplice__40323__authentic__q95`（边缘/牌面高响应）

- 原图内容：海滩上的黄色菱形“SHARK SIGHTED”警示牌，牌面有文字和鲨鱼图案，背景为海面和沙滩。
- 首调：PROBE，`0.00592`，远低于阈值，支持 Real。
- 补测：TruFor `0.552192`，高响应面积 `24.8%`，峰值落在画面右侧/警示牌边缘；可靠性均值 `0.852`，低可靠比例 `11.5%`。高响应沿牌面边框和画面边缘分布，没有新增内容。
- 第二次补测：调用 PIM 同区域复核；PIM 峰值 `0.859`、高响应面积 `26.7%`，区域几乎覆盖整块警示牌；但 PIM 没有分数/可靠性图，亮的正是牌面文字和边框，不是编辑内容。
- 结论：`Real / Real / Not tampered`，certainty Medium。
- 判读要点：边缘/文字/牌面高响应要按内容解释；热图面积大不等于篡改，PIM 同区域高响应也不能单独证明编辑。

轨迹：`traces/forensic_sft_session_20261202_085756_40323.json`。

## 仍需补测 / 补轨迹的样本

- `autosplice__40745__1__q95`（B2）：PROBE `0.999`、TruFor `0.865`，热图只覆盖箭头而真值 mask 覆盖更宽的牌面；PIM 已补测（峰值 `0.996`、高响应 `38.9%`），证据倾向于局部 Tampered，但还没有写成轨迹。下一轮应先审核 PIM 区域是否与牌面 mask 对齐，再写轨迹。
- `autosplice__60480__authentic__q95`（C2）：TruFor `0.448` 低于阈值，但右侧边缘有高响应；PIM 峰值 `0.580`、高响应 `0.39%`，没有补出连贯区域。证据倾向于局部 Not tampered；仍需人工确认右侧边缘是否为水印/边框，再写轨迹。

这两条在本轮已有 PIM 真实结果，**不需要重新跑 PIM**；需要的是人工复核和轨迹撰写。四条已写轨迹中没有“必须再补测才能结案”的样本。

## 隔离与来源

- 六条均来自 `sft_candidates_20261127` screening 的 `split=train`：AutoSplice Authentic/Forged 或 GenImage SD14。
- 六条均不在 prior 24 条 / 9 条 SFT 训练清单中；与 200 图 dev、30 图验证、五数据集 40 图、EditBench 开发/留出集无重叠。
- 审计见 `isolation_audit.json`；EditBench 100 对留出集未使用。
- mask 只用于 B2 的离线对齐复核和审核记录；助手上下文没有 mask/真值。

## 产物

- `manifest.json`：六条候选、类别、真值、screening 证据；
- `candidate_scripts.json`：四条 scripted 轨迹；
- `records.json`、`traces/`：真实 PROBE/TruFor/PIM 运行与证据 token；
- `candidate_list_all.csv`：六条候选清单；
- `pim_measure/`：六条候选的 PIM 真实热图与统计（A1/A2/B1/B2/C1/C2）；
- `isolation_audit.json`：来源隔离审计；
- 运行器：`scripts/run_deep_local_candidates.py`；PIM 测量：`scripts/measure_pim_train_candidates.py`。

## 边界

本轮只做候选、轨迹和真实工具测量；**未训练、未转 final_v2、未使用 EditBench 留出集、未改阈值/专家/控制器规则**。候选文本仍需人工审核；审核通过不等于进入训练。A2 的 `Not applicable → Not tampered` 映射、B1 的 `Uncertain` 整图标签、B2 的 mask 对齐是审核重点。
