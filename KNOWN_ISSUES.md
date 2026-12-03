# 当前问题与新专家组建设清单

## 2026-12-03 Agent 当前问题清单

每项验收后更新本表，保留编号，并记录验证范围。B7 实验和错例见 [plan.md §14.55](plan.md)；candidate_exclusion A/B 见 [plan.md §14.56](plan.md)；复核后候选提示见 [plan.md §14.57](plan.md)；同区证据权衡与工具状态见 [plan.md §14.58](plan.md)；候选证据规则修正与三图重放见 [plan.md §14.59](plan.md)；PROBE/水印表述修正与正式深判见 [plan.md §14.60](plan.md)；工具状态修复与 12 图 main/实验分支对照见 [plan.md §14.61](plan.md)。下方早期清单保留作历史记录。

| 编号 | 问题 | 当前状态与验收 |
| --- | --- | --- |
| 1 | 模型凭肉眼看不出编辑或给出自然解释，就排除专家异常 | **待真实错例验证；§14.59 固定证据重放达到 AS 采纳目标。** 保留「模型给出未经证据支持的水印、边缘等解释后仍判 Not tampered」。§14.58：AS c1 与编辑 mask IoU 0.938，修改版由 Not 改为 Uncertain（未 Tampered）。§14.59（c7d6e880 对照，固定证据 3 图）：AS39436_1 修改版直接采纳 c1 强同区证据（TruFor mean 0.906/rel 0.827，PIM mean 0.947，overlap 8461 px/IoU 0.810，mask IoU 0.938），判 local Tampered、bbox [359,141,1000,430]、whole Real、overall Fake；EB004 edited 以 c1/c2/c3 低可靠性（0.423/0.336/0.412）保留 local Uncertain，whole AI-generated，overall Fake；EB006 original 以 c1/c2 的 Imagen 水印解释维持 local Not，whole AI-generated，overall Fake。三图均未再凭猜测判 Not；AS 达到本轮目标，仍保留真实错例验证（固定证据重放不是新专家调用）。结果：`sft_data/candidate_decision_replay_20261203_round2/{replay,comparison}/`。**2026-12-03 §14.60 正式深判（从原图自主调用，3 图）：** AS39436_1 实际调用 probe→trufor→pim，取得两位局部专家同区证据，判 Real/Tampered/Fake，bbox [359,141,1000,430]（mask IoU 0.938），早期 closing_consistency/coverage_review 复核（Real→called trufor）；EB004 edited 实际调用 probe→trufor→pim，local Uncertain（目标达到），但 whole/overall 均 Uncertain（未达 AI-generated/Fake）；模型把“视觉上符合相机拍摄、未见明显 AI 伪影”当作整图反证，违反“看起来自然本身不足以推翻 PROBE”；EB006 original 实际调用 probe→trufor→pim，PIM c1/c3/c4，c1 的 Imagen 水印按候选排除、c3/c4 独立判断，维持 AI-generated/Not/Fake。AS/EB6 目标达到；EB4 归入证据解读/结案，不是工具选择。**2026-12-03 §14.61 12 图对照：** main 编辑局部 Tampered 1/6、branch 3/6；新增 AS39406_0（bbox IoU 0.659）和 COL canonxt_sub_04（IoU 0.972）两张，均 branch 调 PIM；AS39446_1/EB007 Not→Uncertain，未新增 Tampered；未编辑 AS39406 authentic 被 branch 误报 Tampered（bbox [145,861,523,1000]），是唯一未编辑 local Tampered 误报；EB013 edited 与 EB007/EB013 original 不变。**2026-12-03 §14.63 unseen24：** EB eb_gen_065 edited 由 main 的 Uncertain 降为 branch 的 Not tampered，branch 以“书签字母 M 与书籍材质/阴影一致”解释 TruFor c1 的高响应（可靠性 0.4426），属未经证据支持的自然解释，编辑图局部检出退化；反向样本 EB eb_gen_039 edited 由 main Uncertain→branch Tampered（TruFor c1，bbox IoU 0.891），说明同一轮内既有改善也有退化。 |
| 2 | 多专家先后返回时，候选区域 ID 变动，导致同一 ID 引用错位 | **代码回归通过。** 候选首次展示分配会话内稳定 ID；后续专家返回按 bbox IoU>=0.20 一对一沿用，同一区域保留原 ID 并补充证据，新区域分配新 ID；排序可变。**全图候选与局部候选分开匹配**：全图框不沿用局部 ID。`scripts/regress_b7_followups.py` 保留 Columbia `canong3_canonxt_sub_05` 的 PIM → TruFor fixture（PIM bbox `[711,277,917,964]` 保持 c1，tiny 保持 c2，full-frame 新 c3），并新增局部框覆盖全图 36% 的回归（后到 full-frame 得到新 ID，不复用 c1）；`tests/test_candidate_followups.py` 覆盖两类分配。 |
| 3 | 全图范围响应被当作具体局部候选 | 待处理。记录图像级响应与可定位区域的区别，用全图热区和真实大面积编辑分别验证。 |
| 4 | 图像级分数掩盖有效局部响应，响应强度和可靠性易被混用 | 待处理。分别传递全图分数、区域响应与区域可靠性，用低全图分但区域命中的错例验收。 |
| 5 | 深判已知总体 Fake 后，仍可影响局部结论的疑点提前停止调查 | 待处理。按所请求的分项评价是否需要补测，用总体已定、局部仍可求证的样本检查调用与结案理由。 |
| 6 | 结案检查分散，可能连续退回。排除高响应候选时缺少对应检查 | **代码回归通过；小批 A/B 发现候选检查被上游 LAST CHECK 挤占。** 开启 LAST CHECK 时，统一收集同一结案命中的检查，每会话最多发一次合并反馈；快判关闭开关时保留原补测提醒，旧审计字段仍可读。新增 `candidate_exclusion`：局部 `Not tampered` 时，若存在未在**同一条区域说明**中同时给出候选 ID 或完整 bbox 与具体排除依据的非全图高响应候选，要求结合该区域原图、专家响应和可用可靠性说明；模型可补测、保留 Uncertain 或说明后结案。bbox 只按完整坐标组匹配，不把分数数字当坐标。测试覆盖「只提 c1」「数字碰巧相同」「同区域已有具体解释」三组；候选检查与 `closing_gap` 合并为一条 LAST CHECK 反馈。**2026-12-03 A/B（A off / B on，5 图：AS39436_1、COL sub_06、EB004 edited、EB004/EB006 original）：B `candidate_exclusion` 0/5 触发。** AS/EB004/EB004 orig/EB006 orig 的最终文本仍有未解释局部候选（离线 gap），但 `last_check_checks` 已先写入 `coverage_review`/`closing_gap`/`closing_consistency`，最终候选轮 `review_open=False`，候选块被跳过；COL sub_06 唯一候选为全图，按设计不适用。A/B 局部正确 2/2、编辑局部 0/0、未编辑误报 0/0；无挽回、无新增弃权/误报。结果：`sft_data/candidate_exclusion_ab_20261203/comparison/{per_image.csv,summary.json,report.md,manual_audit.md}`；分支 `exp/candidate-exclusion-ab`，结果提交 `c16d1c8`。**2026-12-03 §14.57 修复：** 保留独立 LAST CHECK 一次；复核后局部专家返回时，把新增/更新局部候选和核对提示随证据包投递（`candidate_followup_hint`，不写入 `last_check_checks`），开关同时控制。3 图 A/B（AS39436_1、EB004 edited、EB006 original）：提示送达 3/3，提示后补测 2/3，局部编辑挽回 0，改局部弃权 0，新增未编辑误报 0；EB004 总体 Uncertain→Fake，但局部仍 Not。提示后仍凭猜测排除：AS39436_1、EB004 edited（归第 1 项）。结果：`sft_data/candidate_followup_20261203/comparison/{per_image.csv,summary.json,report.md,manual_audit.md}`；修复/结果提交 `a1df3e7`。**2026-12-03 §14.58：** 候选合并后保留 `per_source.trufor`/`per_source.pim` 的 own bbox/mean/reliability 与实际 `overlap` 交集及交集 TruFor 可靠性；局部结案前逐候选标 `支持编辑/可解释/仍存疑`，高可靠同区证据优先，低可靠未解释→Uncertain；控制器核对候选 ID，并从记录生成工具状态。固定证据 3 图重放：AS Not→Uncertain（未 Tampered）；EB004 Not→Uncertain/Fake（整图 AI-generated，PIM 已测量，无“未调用 PIM”矛盾）；EB006 Not/Fake（水印 c1/c2 可解释，PIM 未调用状态正确，但解释段未单独说明跳过原因）。结果：`sft_data/candidate_decision_replay_20261203/comparison/{per_image.json,report.md,manual_audit.md}`；修复/结果提交 `a23a03b`。**2026-12-03 §14.59：** 新增共享 `state_machine/candidate_policy.py`（EN/CN）；`message_builder` 深判规则和 `controller` 候选提示/`candidate_exclusion` LAST CHECK 复用同一 policy；新增 `_candidate_policy_gap`（强同区证据，或低可靠性且无具体水印/接缝解释时触发一次复核）并记录 `policy_reasons`；重放按轮次注入候选（TruFor-only → joint+overlap），修改版重发当前候选提示并允许一次候选 LAST CHECK/结案一致性复核。3 图结果：AS 直接 Real/Tampered/Fake（未触发复核）；EB004 一致性 AI/Uncertain/Uncertain→AI/Uncertain/Fake（局部保持 Uncertain）；EB006 水印例外 AI/Not/Fake（未触发复核）。逐候选 `cX=支持编辑/可解释/仍存疑` 审计为 partial（模型引用 candidate_id/证据 ID，但未写固定术语）。结果：`sft_data/candidate_decision_replay_20261203_round2/{replay,comparison}/`；未合并 main。**2026-12-03 §14.60：** 只改两处含义：PROBE 只提供整图 AI 生成证据、高低分不判断局部；整图不直接照抄分数段，具体整图反证/适用性问题可保留 Uncertain，“看起来自然”本身不足；水印例外限定到对应候选，其他候选独立判断；强同区正向规则保留。`candidate_policy.py` EN/CN 与 `message_builder.py` 深判 guidance/规则 14 同步；控制器候选提示/LAST CHECK 自动复用 CN policy，未改检查归属/去重/重放。正式深判 3 图：AS 实际 probe→trufor→pim、Tampered/bbox；EB4 实际 probe→trufor→pim、local Uncertain 但 whole/overall Uncertain；EB6 实际 probe→trufor→pim、水印候选排除、Not/Fake。EB4 差异为证据解读/结案。结果：`sft_data/candidate_rule_fix_20261203/{deep,comparison}`（本地日志 `deep.log` 不提交）；分析脚本 `scripts/analyze_candidate_rule_fix.py`。未合并 main。**2026-12-03 §14.61：** `_normalize_measured_tool_status` 支持“未调用的 X 工具”并保留确实未调用；两个回归目标测试 16 passed。12 图 main/branch 均从原图自主调用；branch 报告无“已测量工具写成未调用”的残留矛盾（39436_1 的 synthesis 形式由 controller 修正）。对照：branch 编辑局部 Tampered 1/6→3/6，定位 IoU 0.259→0.438；未编辑 local Tampered 误报 0/6→1/6；总体 9/12→10/12；平均调用 2.08→2.58。报告：`sft_data/candidate_12_20261203/comparison/report.md`；工具修复提交 `da4c96d`。**2026-12-03 §14.62 同区引用核对（复用账本单次纠正，不新增 LAST CHECK）：** AS39406 authentic 原文把 PIM 的 `[23,874,473,941]` 说成与 TruFor c1 重叠并共同支持；核对指出 c1 只有 TruFor `E-941550c35a`，PIM 候选热区 c3 `[51,874,148,928]` `E-3428de1e01`、实际 overlap 空/0，纠正后 `pass_after_correction`，最终仍 Real/Tampered/Fake、bbox 不变但 Tampered 仅由 TruFor 支持；AS39406_0 实际交集 5109 px/IoU 0.692 未触发；COL sub02 未调 PIM 未触发。报告：`sft_data/same_region_check_20261203/comparison/report.md`；trace：`sft_data/same_region_check_20261203/deep_v2/traces/`；提交 `c412470`/`aeaec69`。**2026-12-03 §14.63 unseen24：** 同区核对 1/24 触发（AS72228，failed）：模型把 TruFor-only c1 与 PIM-only c4 说成重叠；纠正提示只提到 c4（c1 的“有重叠”落在隔一句窗口外，漏检），纠正后仍 failed，新增检出保留 Tampered。AS60527 实际交集 3400 px、IoU 0.844，但纠正后未引用 PIM 证据 ID，`after_correction` 仍 failed（检查过严/引用缺失）。样本：`sft_data/unseen24_20261203/{samples.json,selection.md}`；报告：`sft_data/unseen24_20261203/comparison/{report.md,per_image.json}`；trace：`sft_data/unseen24_20261203/{main,branch}/traces/`；措辞/样本提交 `e57af01`/`94e1fea`。 |
| 7 | 初看漏掉可见局部疑点，工具首调与预期不一致 | 待处理。用标注前可见的区域和线索评价首调，分别记录看见疑点、发出调用、执行成功。 |
| 8 | PIM 的净增益及适用场景未确认 | **待处理；§14.61 12 图自主调用对照。** 按同一输入对照单专家和双局部专家，逐图记录复核带来的挽回、退化与定位变化。§14.61：main PIM 2/12（编辑图 0/6），branch PIM 8/12（编辑图 4/6）；编辑局部 Tampered 1/6→3/6，定位 IoU 0.259→0.438，新增 AS39406_0/COL sub_04；同时未编辑 AS39406 authentic 因 PIM 误报 Tampered。该轮不是单/双局部专家配对，PIM 净增益仍待确认。§14.62 更正该图归因：c1 实为 TruFor-only，PIM 候选热区在 c3 且与 c1 无实际交集，原文是借用 PIM；纠正后 Tampered 仅由 TruFor 单独支持。**§14.63 unseen24：** PIM 调用 4/24→12/24；新增检出 AS72228 依赖 PIM 调用，但同区核对 failed（TruFor-only c1 与 PIM-only c4 被说成重叠）；新增误报 EB eb_gen_118 original 由 PIM-only c4 判 Tampered（同区 pass，但 c4 无可靠性、无 TruFor 同区来源）。PIM 净增益仍未确认，本轮代价明确。 |
| 9 | PROBE 跨数据集误报，并可能被错误用于解释局部标签 | **待处理；§14.59/§14.60 整图/局部分离验证。** 按来源分层报告整图误报，将整图来源和局部编辑的证据引用分别核对。§14.59 固定证据重放中，修改版不再用局部标签改写 whole：AS whole Real/local Tampered/overall Fake；EB004 whole AI-generated/overall Fake；EB006 whole AI-generated/local Not/overall Fake。V10/V11 曾出现 EB004 whole Real/overall Real 的 PROBE 覆盖错误，经共享 policy、候选提示和结案一致性复核后修正。**§14.60 正式深判：** PROBE 表述改为只提供整图 AI 生成证据、不直接照抄分数段；AS whole Real（0.0147）、EB6 whole AI（0.9971），但 EB004 PROBE 0.8016 被“视觉像相机拍摄/无明显 AI 伪影”降为 whole Uncertain、overall Uncertain。该差异归证据解读/结案，不是工具选择（三图均为 probe→trufor→pim）；“看起来自然”仍可被模型当作具体整图反证，第 9 项保留。**§14.61 12 图：** main/branch 整图均 9/12；AS39446_1 两臂均 AI-generated 误报；AS39446 authentic 两臂均 AI-generated 误报（PROBE 0.921），main 总体 Fake、branch Uncertain；branch 未调用 PIM，whole 未改由局部证据。PROBE 跨数据集误报仍待分层验证。§14.62：AS39406 authentic whole Real/local Tampered（同区修正后仍由单 TruFor 支持）；COL sub02 本轮未调 probe，whole 由 Real 变 Uncertain、local Tampered 不变，LAST CHECK 阻止了未测量的 AI-generated 分项；同区核对未改写整图/局部。**§14.63 unseen24：** 整图正确 14/24→18/24；branch 修正 AS60810、COL g3_canonxt_sub_10/11 等，但 EB eb_gen_090 仍把 AI-generated 判 Real，AS48789 authentic 仍 PROBE AI 误报。PROBE 跨数据集误报仍需按来源分层。 |
| 10 | 小样本 SFT 能拟合训练动作，泛化收益不稳定 | 待处理。等行为与证据协议稳定后补配对的停／补测轨迹，按源图隔离比较 Base 与 LoRA。 |
| 11 | 自主调用相对固定调用的效果与成本优势尚未稳定验证 | **待处理；§14.61 两臂均自主调用。** 对同一模型、工具池、数据和缓存条件下的自主、单专家与固定调用做配对比较，同时报告准确率、定位、弃权、调用和耗时。§14.61：main/branch 平均专家调用 2.08/2.58，branch PIM 8/12 vs main 2/12；未做固定/单专家配对，自主调用净收益仍待验证。§14.62：三图调用 3/3/1（平均 2.33），d09a466 为 3/3/2（2.67）；COL 本轮少调 probe 导致 whole Uncertain、local Tampered 不变。**§14.63 unseen24：** 平均专家调用 2.0→2.46，probe/trufor/pim 20/24/4→23/24/12；编辑局部 Tampered +2、总体弃权 4→1，但新增未编辑误报 +1、编辑 EB065 降为 Not。自主调用净收益仍未稳定。 |

第 6 项代码回归现在覆盖合并反馈、开关关闭时的快判兼容、工具调用后的记录、现有结案分支、`candidate_exclusion` 逐区域否定检查、`candidate_followup_hint`、per-source/overlap 候选包、候选引用审计和控制器工具状态。前一轮候选检查因其他 LAST CHECK 先占用 `review_open` 而 0/5 触发；§14.58 的固定证据重放达到 EB004/EB006 目标，AS 保留 Uncertain 未 Tampered；真实调用收益仍需继续验收。

> 当前分类更新：2026-10-14。以下第1–4节为当前执行清单；后面的旧编号明细仅作历史快照，不再作为并列待办。
> **归档不等于修复，已实现不等于真实效果已验证。**noise/jpeg/frequency_v2 已退出运行时工具箱
> （2026-11-05），但代码仍保留旧 trace 的 replay 映射，尚未删除。
>
> **2026-11-05 状态更正**：默认运行时只注册 `probe` / `npr` / `univfd`；全局线保留 PROBE、SPAI
> 不接入；定位线 TruFor 为初步候选、未接入 Agent，IML-ViT 已核实但未选中。以 `plan.md` §11
> 与 `docs/development/{GENIMAGE_GLOBAL_COMPARISON_20261105,LOCALIZATION_COMPARISON_20261105}.md` 为准。
>
> **2026-11-07 状态更新**：可选联合任务 `--tools probe,trufor` 已接入真实调用流程，
> 整图生成与局部篡改分别输出；TruFor 的 map/conf 进入模型图片输入，联合字段与
> `primary_evidence` 原样保留。24 会话人工验收材料已生成于
> `sft_data/g8_acceptance/dual_20261107/`，**待人工审阅**；不把自动检查当验收。
> 默认工具箱仍为 `probe/npr/univfd`；SFT 未启动。
>
> **2026-11-08 修订**：取消联合字段的机械总体推导（A9）；证据检查器补充中文称谓与
> TruFor 阈值，5 条真实误纠正已回归（A8）；证据包增加五分档、PROBE 分类语义、
> 标题/色条/content_box 和预测框 overlay；原 24 条作为对照保留，未重生成。
> 同一 24 输入的复验批次在 `sft_data/g8_acceptance/dual_20261108/`，**暂不扩新源图**；
> 自动统计与人工复核见其 `comparison/comparison.md` 与 `plan.md` §12.8。新批次暴露的
> 单专家停结、AI 生成图被判局部 Tampered、全图 bbox、planning 内重复 call 标签等
> 行为问题记为 A10；单专家停结已按 plan §12.9 改提示词/状态提示并加一次结案前
> 补测检查。复验批次 `dual_20261108_closing` 显示精确的“未调用专家所以 Uncertain”
> 模式消失，但 confidence、局部误报、单专家定论和跨任务措辞仍有问题（A11、plan §12.10）。
> 2026-11-08 后续已完成三图同位置布局、归一化坐标命名、框核验标记和分项证据覆盖
> 检查（A12、plan §12.11）。复验批次 `dual_20261108_peakcrop` 已完成：全图 bbox 0、
> 局部误报 2、覆盖纠正 4/0 失败；confidence、局部假阳性和框文剩余问题见 A13（plan §12.12）。
> 2026-11-08 后续已统一总体 verdict 语义并用 certainty 替代数值 confidence（A14、plan §12.13）；
> 旧批次保留原字段，需真实模型复验新提示词效果。

## 1. 当前必须解决（与具体专家无关）

这些问题不能随旧专家退出删除。真实模型验收可随新版小批一起进行，不必反复生成旧专家批次。

| 原编号 | 项目 | 当前状态与验收 |
|---|---|---|
| A1、A3 | 证据归属、字段/数值/概率方向、弱证据及幻觉 | 检查已实现，真实误报漏报待验证；复核命中项并抽查未命中项，报告分母；泛称「其他专家支持」也须有实际证据，通过不等于已证明忠实 |
| A2 | 一次纠正及failed拒收 | 已实现、部分验证；新版失败样本须在准入与转换拒收，人工核实纠正过程；不以必须低于旧批次2/56作为单独验收标准 |
| A4 | 客观描述与疑似异常分离 | 提示词已改、效果待验证；抽查20条（不足全查），目标至少15条有具体可见描述；不得强迫编造噪声、压缩块等异常 |
| A5 | 忠实转换及逐轮证据时间约束 | 时间顺序已修、真实效果待验证；核对最终实际监督文本与模型原文，所有插入/替换可追溯，不能用后来证据给早期输出背书 |
| A5补充（2026-10-14；2026-11-07 修复） | 转换器重建最终verdict，遗漏原始report与primary_evidence | **已修复（2026-11-07）**：`utils/final_v2.py::render_answer` 现在从 adopted closing turn 读取模型原始 JSON，原样保留合法的 `report`、`primary_evidence`、`whole_image_generation`、`local_manipulation`、`suspicious_regions`；缺失字段不补写，非法字段由 `utils/joint_verdict.py` 标记后进入审计/拒收路径。已在真实双专家 trace（`dual_check3_20261107` 及最终 24 会话批次 `dual_20261107`）上对照原始 trace 与最终监督文本，确认 report 与 primary_evidence 逐字保留；新增回归 `tests/test_final_v2.py::test_joint_fields_and_primary_evidence_are_preserved_verbatim`。历史 g7_b2 案例与冻结批次仅留证，不重生成。 |
| A8 | 证据检查器对专家称谓与阈值的误判 | **已修复（2026-11-08）**：`utils/evidence_ledger.py` 补充“局部篡改检测器/局部篡改检测/局部编辑检测”等中文称谓；TruFor token 记录 `threshold=0.5`，旧控制批次由 ledger 的固定阈值回退兼容。原 `dual_20261107` 的 5 条真实误纠正（0.655/0.382+阈值0.5/0.1989/0.904188/0.94143）已加入回归，5/5 不再触发缺陷；原 trace 不改。 |
| A9 | 联合字段机械推导 | **已取消（2026-11-08）**：不再从 `whole_image_generation`/`local_manipulation` 推 `overall_from_dimensions`，不再记 `joint_overall_mismatch`；总体 `verdict` 采用 MLLM 综合输出，分项结论与证据保留供审核。原 24 条作为旧规则对照，不重生成。 |
| A10 | 新批次暴露的调用/结案行为 | **部分修复（2026-11-08 后续；见 plan §12.9）**：①单专家停结：已改提示词规则 1/5 和 `JOINT_GUIDANCE`，状态提示对称显示整图/局部测量状态、把“尚未尝试”与“已尝试失败”分开；失败/重复/不可用提示不再给“直接结案”出口。②新增一次结案前补测检查：仅当模型以“某个仍可调用、未尝试专家未调用”作为 Uncertain 理由且预算允许时触发；只提醒补测或说明，不强制调用、不修改标签；每会话一次。③新增审计计数 `untried_experts`/`failed_experts`/`preclose_checks`/`abstention_cited_untried_expert`，工作台和比较脚本展示。④真实报告回归覆盖 `BigGAN`/`VQDM`/`58610`/`41187_0`/`Midjourney`，并测正当单专家结案不触发、反馈后补测、反馈后仍结案留痕、失败与未尝试分离。**复验批次 `dual_20261108_closing`（2026-11-08）**：call2 9→18、总体 Uncertain 10→1、结案前检查 3/3 后补测、`abstention_cited_untried_expert=0`，精确的“未调用专家所以 Uncertain”模式消失；但仍有 5 条单专家定论，且 confidence/局部误报/跨任务措辞出现新问题（见 A11）。不据此扩新源图、不训练。 |
| A11 | 结案前检查复验暴露的新问题 | **部分处理（2026-11-08 后续；plan §12.10/§12.11）**：①confidence 机械回升：0.95 从 10→18，其中 13 条至少一维错误；②局部误报 3→5：`51136`/`53059`/`58610` 把真实图高 TruFor 响应当篡改，`ADM`/`SD14` 仍把 AI 生成图判局部 Tampered；③5 条仍有未尝试专家但给出确定结论（`339e8fae`/`35b3b70e`/`42165`/`BigGAN`/`39890_0`），其中 `35b3b70e` 无 TruFor 测量却写 local `Not tampered`（`joint_verdict_issues=1`）；④`58610`/`SD14`/`57501` 仍写“相互支持”，`39890_0` 用 TruFor 局部证据推出整图 AI-generated；⑤全图 bbox 3 条，`ADM` bbox 在左上而文字说“下方”。下一轮先人工审阅，再处理单专家定论、confidence 校准、TruFor 假阳性与跨任务措辞。 |
| A12 | 三图同位置/坐标/证据覆盖 | **已实现并完成 24 输入复验（2026-11-08 后续；plan §12.11/§12.12）**：①TruFor 三图改为同一原图裁剪、同内容尺寸，标题/图例/色条在内容外；map/conf 先 resize 到源图再裁剪，`model_image_layout` 记录 `region_pixels`/`region_normalized_1000`/`source_size`/`map_size`/`crop_size`/`scale_map_to_source`，不重复运行 TruFor。②模型可见坐标只保留 normalized [0,1000] 名称，删除 pixel `image_size` 和图片 footer 像素数，避免 `[0,0,341,256]` 式照抄。③完整 map 仍供审核叠加；新增 `utils/bbox_review.py` 标记 `pixel_dimension_bbox`/`anomaly_peak_outside_bbox`/`location_text_mismatch`/`global_range`，不改写模型框。④新增 `utils/coverage.py`：无 PROBE 不得定 `whole_image_generation`，无 TruFor 不得定 `local_manipulation`；各维 Uncertain 合法，单专家总体结论可保留；一次覆盖纠正保留原文/反馈/重答，失败写入 `joint_verdict_issues`，`final_v2` 拒收。跨任务“相互支持”和具体编辑过程另行标记/纠正。⑤真实 `35b3b70e`/`39890_0` 已作为覆盖回归；`dual_20261108_peakcrop` 复验结果：全图 bbox 11→0、框标记 11→1、局部误报 5→2、joint issues 2→0、覆盖纠正 4/0 失败，`35b3b70e` 不再无 TruFor 写 Not tampered，`39890_0/1` 改为 whole Uncertain + local Tampered。⑥仍剩 confidence 17 条 0.95、`51136`/`ADM` 局部假阳性、`51136` local Tampered 无局部框、`ADM` 一条强相互验证措辞（本批早于否定句作用域修复）。 |
| A13 | 复验后的剩余问题 | **未修复（2026-11-08 记录；plan §12.12）**：①confidence 仍 17/24 为 0.95，报告依据不足以支撑；②局部假阳性 `51136`（真实图 PROBE/TruFor 双高）和 `ADM`（AI 生成图 local N/A→Tampered）；③`51136` local Tampered 但无局部框；④`ADM` 框文位置标记 1 条；⑤本批仍有一条强相互验证（ADM），因为生成早于“否定句按短句作用域”修复；⑥总体 Uncertain 从 closing 的 1 增至 3，需人工判断。先人工审阅；不扩样、不训练。 |
| A14 | 总体标签语义与 certainty_v1 | **已实现并完成第一轮真实复验（见 A15；2026-11-08 后续；plan §12.13/§12.14）**：统一 Real/Fake/Uncertain 定义；新版 v3 用定性 certainty（High/Medium/Low；Uncertain null）替代数值 confidence，旧批次保留原 confidence 不转换。新增 `utils/certainty.py`、controller/final_v2/工作台/比较统计、overall-dimension 一致性检查；admission/audit 用 High 判自信错误，G5/Qwen 历史排序对 certainty 记录明确报错而非按 0.0。提示词哈希默认 `0716b8c6595f32f6`、联合 `29a02f274f9189da`；core 811 passed（以上为实现时记录）。第一轮真实复验、暴露问题和修订见 A15。 |
| A15 | certainty_v1 第一轮复验与一致性修订 | **部分处理（2026-11-08 后续；plan §12.14）**：`dual_20261108_certainty` 24/24 完成，0 条 confidence，certainty High 14/Medium 3/Low 0/null 7；暴露 7 条 Uncertain 非 null、5 条总体 Uncertain + 确定 Fake 分项、1 条总体 Real 但整图未测、4 条局部误报、1 条覆盖失败；另有 5 条 TruFor 子进程未产出 npz（测量噪声）。已加一次 certainty 字段纠正（`certainty_check` 原文/反馈/重答，不静默改值）、把总体一致性问题改为可纠正、新增局部 Tampered 仅候选措辞检查、Not applicable 仅限整图 AI-generated 的检查、提示词硬性禁止 Uncertain 与确定 Fake 分项并存、禁止 reasoning/report 写“交叉验证/相互验证/共同支持/相互支持”、PROBE/TruFor 逻辑独立、未校准不等于无信息、High 不得与主要限制冲突；final_v2 对 failed certainty 拒收。`dual_20261108_consistency` 最终复验：24/24，总体正确 **20/24**、joint issues **0**、coverage/certainty 失败 **0**、局部误报 **1**、总体 Uncertain **1**；certainty High 21/Medium 2/Low 0/null 1；仍有 3 条真实图被 PROBE 高分带成 Fake（`339e8fae`/`51136`/`53059`）、`57501_0` 真实局部篡改但整体 Uncertain、局部召回 7/24，需人工审阅。历史兼容：旧 confidence 批次不重写、不转换。 |
| A16 | 200 张新源图开发评测的 TruFor 显存失败 | **已发现；修复与验证见 A17（2026-11-27）**：`g8_dev_eval_20261110` 200/200 完成，但 TruFor 发生 **131 次 CUDA OOM**（129 条会话，2 条重复失败）；17 条有效全部在 22:08 前且只覆盖 GenImage Real/ADM/BigGAN，AutoSplice **0/90** 有效。60 条真实篡改 0 条 Tampered（58 Uncertain、2 Not applicable），局部召回/定位不可评价；总体 125/200（62.5%），但局部篡改类的 37 个总体 Fake 全部由 PROBE 误报整图 AI 驱动。Qwen 常驻约 17.53 GB，TruFor 每次启动子进程，session 推进后显存不足；TruFor `test.py` 裸 `except` 吞异常并退出 0，外层只看到“未产出 npz”。原始记录/trace/页面保留。同时暴露：8 条无任何有效测量的弃权（只试 TruFor 失败后未试 PROBE）、泛称“整图未测量”不触发 preclose、2 条总体 Uncertain + whole AI 纠正失败、PROBE 在 AutoSplice 46/90 误报 AI、High 占已结案 75.5%。下一步先验证 `empty_cache`/常驻 worker/CPU 或第二 GPU，10–20 条连续 AutoSplice 100% 成功后再重跑；不训练、不碰 test。 |
| A17 | TruFor 同卡 OOM 的修复与验证 | **已实现并验证（2026-11-27）**：复现确认单图/单会话（仅 Qwen、生成后、PROBE 后、生成+PROBE）都不 OOM，历史成功/失败图的 TruFor 分数分别为 0.116657/0.400073，与记录一致；旧代码 12 条 AutoSplice 会话 reserved 从 19.292 涨到 22.070 GB、free 从 5.460 降到 2.681 GB，但小图仍成功。根因是 Qwen+PROBE 占用约 18.76 GB 后，会话多样性使父进程 reserved 缓存涨到 22–23 GB，TruFor 子进程 CUDA context 在 free 不足时 OOM，上游 `test.py` 裸 `except` 退出 0。修复：`experts/trufor.py` 在子进程前 `gc.collect()+torch.cuda.empty_cache()`，新增 `TruForCUDAOutOfMemory`/`_is_cuda_oom`；controller failed token 增加 `failure_kind`。验证：18 条连续 AutoSplice 会话，14 条实际调用 TruFor 且 **14/14 产出 score/map/conf，0 失败**；释放前最高 reserved 22.941 GB、free 1.811 GB，释放后 18.925 GB / 5.827 GB。core 831 passed, 1 skipped。未重跑 200 条，未迁移 CPU/GPU、未改精度/输入尺寸；原批次保留。 |
| B2、B3 | 状态摘要、重复请求及防循环 | 已实现、效果待验证；新专家组内做同源对照，分别统计请求/执行/重复；重复轮须明确排除或掩码，不能仅有徽章就声称不训练 |
| B4 | 单动作协议和格式纠错 | 已实现、真实效果待验证；调用与结案二选一，论述块内标签不执行，纠错指出正确位置；人工核查格式失败与协议违规 |
| D1 | 审核工作台批次隔离 | 已实现、浏览器验收待完成；用新版或临时批次查进度/导入/导出及指纹，不需要继续审核冻结b2 |
| D4 | 新版训练准入与冻结分析产物隔离 | 准入/转换已有门禁；**训练侧门禁已补（2026-10-15）**：`train_lora_g4.py` 拒绝读取已归档的 v1 数据（`--allow-archived` 才放行并打印横幅）、`finalize_sft_data.py` 拒绝在归档路径上重建；恢复训练前仍须核查 `frozen_batch_used=true` 材料，分析放行不等于训练许可 |

## 2. 新专家组建设（不是修补旧专家）

| 原编号 | 新版任务 | 验收条件 |
|---|---|---|
| C2 | 统一接口、候选专家独立评测 | 明确权重、许可、输入预处理、分数方向和任务边界；先离线评测后接Agent；保留PROBE对照，检查跨格式/生成器表现与错误互补，不预设必须凑三个替代品 |
| C3 | 退出jpeg/frequency_v2（**noise不预设退役**） | 已决定退出的是 jpeg 与 frequency_v2；**noise 是候选保留**，与 NPR/UnivFD 同标准评测，缺乏增益与互补性才退出（提案 §1）。新工具箱就绪后同步移除注册、导入、提示词、配置及旧专属测试；默认工具箱完整会话跑通；效果和成本如实比较，不预先保证准确率不降 |
| C4 | 各新专家重新校准及版本绑定 | 同源及全部变体不跨集合；拟合/选择/最终测试隔离；记录权重、预处理、划分、方法和校准摘要，不能套用旧专家映射 |
| C5 | 比较校准方法 | **池化分箱不是天然缺陷**；先比较统一映射与分格式候选，在验证集检查Brier/可靠性和样本量，再决定是否分档；保留PNG/q70/q85/q95分层评测，未知压缩历史须有回退 |
| 新增 | 统一新专家证据语义和参考融合 | raw score、校准概率、可靠性、参考后验和模型confidence分开；分类分数不是物理伪影或训练分布距离；旧融合权重/相关性不直接沿用，Qwen保有主要调用与结案权 |

数据纪律：旧A/B/C可供开发对照，但已经查看并用于选择方案的C组不再是新的未见最终测试集。记录开发使用历史，保留真正未参与选择的最终测试源。

## 3. 已完成或退役归档（退出活跃修复清单）

### 已完成，保留回归保障

| 原编号 | 事项 | 后续处理 |
|---|---|---|
| A6 | 观察尺寸与来源 | 保持未知如实记录，不补写观察 |
| B1 | 请求/执行/重复统计 | 保留回归，缺失不能当0 |
| B5 | v3按动作判停滞 | 保持不静默覆盖标签；v2仅历史复算 |
| C1、D3 | 版本和历史批次冻结 | 保留台账、版本、审核资料，历史数据不进入新版SFT；**v1 全部产物已于 2026-10-15 归档**到 `archive/legacy_v1_20261015/`（34 项、逐文件核对），冻结身份升级为 (代次, 批次) |
| D6 | 冻结批次CLI拒收 | 保留门禁测试；训练侧补查归入D4 |
| F1、F2 | 默认v3、文档同步、测试分层 | 已完成；专家实际退出时再退役专属测试 |

### 停止投入的历史任务

| 原编号/范围 | 归档决定 |
|---|---|
| D2 | b2的56条不再为训练补审，保留错误案例作回归 |
| D5 | b1的145条审核导出保留；写回旧处置不是新版前置，仅历史分析需要时再做 |
| 旧三专家专属缺陷 | 极性、阈值、旧校准分箱、格式适用性、解释文案和旧融合参数不再优化；**实际退出后按退役关闭，不标为已修复**；退出前仅作带已知局限的基线 |
| 旧批次补生成/转换修补 | 不继续投入，不为提高通过率改写原始对话；历史分析保留事实 |

历史出处：claude_operation_log.md、plan.md历史档案、sft_data/BATCH_INVENTORY.md及人工审核JSON。

### 阶段 1 准备件（2026-10-15，均已就绪）

| 件 | 位置 | 说明 |
|---|---|---|
| 归档预检清单 | `docs/archive/ARCHIVE_INVENTORY.md` + `docs/archive/archive_inventory.json`（`scripts/archive_inventory.py` 生成，只读） | 46 项：路径/大小/文件数/摘要/git 跟踪/角色（runtime 不可盲搬）；移动后 `--verify` 复核 |
| 代次命名与冻结升级方案 | `docs/archive/NEW_GENERATION_NAMING.md` | (代次, 批次) 身份、`FROZEN.json` 升级、`GENERATIONS.json`、`PATH_MAP.json` 与 `resolve_path`、阶段 1 动作清单 |

## 4. 推进顺序与运行条件

新专家评测方案 → 独立评测与选择 → 旧专家退出及新校准 → 小批Agent验收（第1节一起验证）→ 人工审核 → 新版SFT。

- 本次分类不自动解除plan中新增专家/大批生成/SFT暂停，实施另行确认。
- 局部篡改/分割、更多策略集、大批生成和训练暂缓。
- F3改为运行条件：GPU任务获授权并确认设备可用后执行；历史No devices不代表此刻状态。本次未探测GPU。
- 不要求修好所有旧专家问题，也不以测试数量替代真实验收。

---

# 历史清单快照（2026-10-13，以下不再作为当前指令）

> 每一项只有三种状态：**已实现待验证**（代码在、测试在，真实模型下未验证）、
> **尚未修复**（已知缺陷，未动手）、**暂缓**（明确不做，等前一阶段结束）。
> 每项都写清**验收条件**——什么算完成。最后核对：2026-10-13。

## 近期只聚焦三件事

1. **证据忠实性**（账本 / 方向 / 观察）
2. **重复调用与停止记录**（状态行、口径、防循环）
3. **专家更换与重新校准**（新神经网络专家；jpeg/noise/frequency 退出）

局部篡改、更多策略集、SFT 生成**暂缓**，不与此并列推进。

---

## A. 证据忠实性

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| A1 | 账本（专家→字段→数值绑定、跨专家借用、字段错位、P(Real)/P(Fake) 互换、按类别容差、分句否定） | 已实现待验证 | 在**真实模型**下跑一批：虚构类缺陷能被打上且纠正后比例下降；A1 审计的 45 句在此口径下可复现 |
| A2 | 一次纠正 + `failed` 硬门禁（准入与转换双处拒收） | 已实现，**部分验证**：g7_b2 56 条中 2 条 failed 被门禁拒收 | 新批次 `failed` 率显著低于 2/56；被判 failed 的样本逐条人工确认确属缺陷 |
| A3 | 方向一致性（`direction_conflict` defect / `direction_overread` candidate） | 已实现待验证 | 真实数据上人工复核命中项：**误报 ≤ 1/10**；若有系统性漏报，记录并给出规则增量 |
| A4 | 观察描述（`Visual Observation:` / `Suspected Anomalies:`；不得编造看不见的痕迹） | **尚未修复**（协议已改，未跑真实模型） | 新批次的观察段含**具体可见特征**（人工抽查 20 条，≥15 条有实质描述）；不再出现 56/56 同一个模板句 |
| A5 | 转换器的模型原文保留（`model_reasoning_verbatim`）与整对话审计 | 已实现待验证；**时间顺序漏洞已修**（2026-10-13）：每轮只用**当轮可见**的证据判定，不再用最终证据为早期输出背书 | 新批次样本 100% 带原文标记；早期轮"引用尚未返回的测量"能被抓出（g7_b2 上实测抓到 2 例真缺陷：把 probe 的 0.9985 写成"0.0015 得分非常低"、把 P(Fake)=0 读成"AI 生成可能性 0.939"）；人工确认无系统性误报 |
| A6 | 观察段尺寸/来源（`resolution: None` 已修） | 已实现，**已验证**（56/56 显示真实尺寸与来源） | 保持：任何样本不得出现 `None`，未知写“未记录” |

## B. 重复调用与停止记录

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| B1 | 口径统一（`requests`/`executions`/`repeat_requests`，缺失字段显示"未记录"） | 已实现，**已验证**（103/62/41 与人工计数一致） | 任何报告不得再把缺失字段当 0；`skipped_duplicate_calls` 恒等于重复请求数 |
| B2 | 每轮状态行（已执行 + 关键字段 + 尚可调用） | 已实现，**待验证效果** | **对照实验**：同批次同变体，加状态行前后的"会话含重复请求比例"下降（目标 < 41/56 的一半） |
| B3 | 重复轮 = 无进展动作（防循环 + 徽章 + 筛查标记 + 不作示范） | 已实现待验证 | 审核时重复轮徽章与事实一一对应；新批次 `repeat_request_no_progress` 比例下降 |
| B4 | 单动作协议（一次调用或一次结案；论述块内标签不算请求；纠正说出真正错在哪） | 已实现待验证 | 新批次 `protocol_violations` 与 `format_failure` 比率；BigGAN q95 那类"标签写错位置"三次的会话不再出现 |
| B5 | 停滞语义（v3 按动作；v2 措辞如实） | 已实现，**已验证**（v2 措辞测试 + v3 动作签名测试） | 保持；若改回"无新证据"口径需写明理由 |

## C. 专家更换与重新校准

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| C1 | 冻结旧版本（v2 策略、旧校准表、b1/b2 批次、提示词哈希链） | **已完成**（2026-10-13）：`VERSIONS.json` + 台账 + 归档批次 + `reliability_table_v1.json`；全部历史批次标记「冻结 · 历史实验」 | 台账可读、旧批次复算命令可用 —— 已满足 |
| C2 | 新神经网络专家接入评测 | **离线评测已完成（2026-11-05）**：全局 PROBE 保留、SPAI 不接入；定位 TruFor 初步候选、IML 未选中。**2026-11-07**：TruFor 已接入可选双专家闭环 `probe+trufor`，人工验收 pending | 在 A 组拟合、B/C 组评估：分离度、跨生成器、跨格式；与 PROBE 单独对照；**替换后的默认工具箱能跑通一次完整会话** |
| C3 | jpeg/noise/frequency 退出工具箱 | **运行时已完成（2026-11-05）**：默认 `probe/npr/univfd`；旧三专家仅 replay；代码与旧测试未删除 | 退出前后同源配对对照：准确率不下降且成本下降；退出有书面理由；旧专家的测试组按 `docs/development/TESTING.md` 退役 |
| C4 | 每次专家/权重更换后的**重新校准** | 尚未修复（流程缺失） | 校准表身份（`schema`/`fitting_group`/`digest`）随新表更新；`VERSIONS.json` 记录；旧表归档 |
| C5 | **概率映射仍是池化分位分箱**（只有权重按格式） | **尚未修复**（如实标注为 `mapping_scope=pooled_quantile_bins`） | 逐格式概率映射在 A 组拟合、B 组评估，Brier/可靠性不劣于池化；否则明确不做并写原因 |

## D. 审核与数据卫生

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| D1 | 工作台浏览器存储按批次隔离（键 = 批次+指纹；进度/导出/导入各自归属） | 已实现，**待人工确认** | 打开 g7_b2 页面进度为 0/56；导出文件只含本批；跨批导入被拒 |
| D2 | g7_b2 的 56 条人工审核 | **暂缓 · 已被冻结取代**：该批与所有历史批次一样冻结为历史实验，**不再与 SFT 流程挂钩** | 若日后要复用：逐条写回处置，重点 3 条"probe=1.0 却判 Real/Uncertain"、2 条 failed、9 条弃权理由 |
| D3 | 历史批次能否用于训练 | **已解决（冻结）**：2026-10-13 用户决定，**过去的所有批次全部冻结为历史实验**；更换专家后生成新版的再进入训练准备 | 冻结件齐备（`VERSIONS.json` + 台账 + 归档批次）；任何历史批次不得进入 SFT，除非另立口径并写明 |
| D6 | **冻结只写在文档里**，训练入口不拒收 | **已实现**（2026-10-13）：`sft_data/FROZEN.json` 登记 g4_trial / g7_b1 / g7_b2；`apply_review`、`build_final_v2`、`generate_trajectories_g4` 三个写入入口读取并**直接退出**；分析用途需显式 `--allow-frozen`，产物标注 `frozen_batch_used=true` | 三个入口在冻结批次上均拒绝（含 CLI 子进程测试）；新批次 id 正常通过；台账的"冻结"与代码行为一致 |
| D5 | g7_b1 的 145 条审核导出存在但**未写回仓库**（`record_review --import` 未执行过该文件） | 已记录，暂不处理（该批已冻结） | 若需要写回：`python scripts/record_review.py --import sft_data/review/g7_b1/review_decisions_g7_b1.json --reviewer hj`，之后台账"写回 145" |
| D4 | "自动检查通过 ≠ 允许训练"的执行 | 已实现（门禁 + 台账声明）；**但当前没有可训练的批次**（全部冻结） | 门禁保持有效；下一个**新版专家生成**的批次才是第一份候选材料，其审核与准入按新口径写进台账 |

## E. 暂缓（明确不展开）

- 局部篡改定位、伪造区域分割；
- 更多策略集/更多臂的批量生成；
- SFT 生成与训练 —— **前置已变**：不再等历史批次审核（D2/D3 已冻结），而是等
  **C2 新专家 + C4 重新校准 + 新版批次的人工审核**；
- 逐格式**概率**校准（C5）在 C2/C4 之前不动。

## F. 运行与验证条件（与环境相关）

| # | 项 | 状态 | 验收条件 |
|---|----|------|----------|
| F1 | 默认策略 = 当前版本（v3） | **已完成**：`config.HALTING_POLICY` 默认 v3；历史复算显式 `FORENSIC_HALTING_POLICY=v2` | 文档与代码一致；任何会话记录 `policy_version` |
| F2 | 测试分层（core / module / full） | **已完成**：`scripts/run_tests.sh`、`pytest.ini` 标记、`docs/development/TESTING.md` | core ≤ 1 分钟且覆盖全部不变量；换专家后的退役清单已写明 |
| F3 | GPU 依赖项（A4 观察协议、B2 状态行效果、C2 新专家评测） | **被环境阻塞**：`nvidia-smi` 当前报 No devices | GPU 可见后按各项验收条件补跑；在此之前不得把这些标为已验证 |

---

## 收口后的推进顺序（用户给定）

冻结旧版本 → 理清入口与数据 → 收口关键缺陷 → 评测替代专家 → 重新校准 →
小批 Agent 验收 → SFT。

每一步的完成以本清单的**验收条件**为准，不以"测试通过"为准。
