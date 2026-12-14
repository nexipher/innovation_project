# 历史实验全面复盘（§14.131，当前深判候选基线：§14.130）

> **日期**：2026-12-14  
> **分支**：`codex/deep-base-integration`（HEAD `31a5901e`）  
> **范围**：只做历史代码、提示词、控制器、数据、实际测评结果和错例分析；不修改运行时代码，不开展新评测或训练，不合并 `main`。  
> **主要来源**：`plan.md` §14.1–§14.130、`/tmp/plan_review.md`（`codex/deep-evidence-review:plan.md` §14.113–§14.126）、各分支 tip 与提交、`sft_data/` 历史 records/traces/analysis、`KNOWN_ISSUES.md`、`claude_operation_log.md`。  
> **口径说明**：所有 60 图数字均为弃权计入分母；真图 FP 的分母为 24 张 Real，局部 T 的分母为 18 张 edited，局部 FP 的分母为 42 张未编辑图。IoU 若未额外注明，为 bbox→mask-bbox 的旧口径（漏检/无框记 0，n=18）；§14.129 起同时报 bbox/pixel 两种口径。不同规模（16/24/60/200）与不同配置不可直接混算。

> **§14.133 更新（2026-12-14，`codex/fast-anonymous-evidence`）**：fast 匿名路径已实现并完成原 60 图回归：**53/60、真图 FP 3/24、Fake 33/36、弃权 2、调用 92、1741.4 s**；实际 `prompt_text` 路径审计旧版 29/60 样本、85 次完整路径（14 样本显式类别词）→ 新版 29/60、85/85 匿名、0 泄漏；fast prompt 仍 27,754 chars/`7d4bfa117fab7a84`，§14.84 legacy 配置不变，deep 匿名化未受影响。当前仅在实验分支，待用户复核合入 main；历史章节中“fast 尚未匿名”为 §14.131 时点记录。详见 `plan.md` §14.133、`KNOWN_ISSUES.md` §M、`sft_data/fast_anonymous_14133_20261214/analysis/report.md`。

---

## 0. 执行摘要

### 0.1 结论先行

1. **§14.130 F60 是当前最强、最干净的深判候选基线**：60 图总体 **53/60**（与 main §14.100 持平）、弃权 3、真图 FP **2/24**、Fake 33/36、局部 T **9/18**、局部 FP **4/42**、同时判对（both）**36/60**、bbox IoU **0.3540**、pixel IoU **0.3169**、专家调用 **126**、PIM **9**、总耗时 **7509.5 s**；60/60 完成、0 runtime failure、**0 format exhausted**、最终标签冲突 0；F60 路径审计 126 个 evidence token / 129 条可见路径 **全部匿名、0 泄漏**。相对 main，它同时把 both 33→36、局部 FP 6→4、IoU 提高、调用 157→126，并修复了 1024 token 下的格式耗尽。  
2. **建议**：在用户复核后把 **§14.130 原样确立为正式深判基线并合并 main**；**不要把 B/C 类实验性改动混进这次合并**。当前分支尚未合并 main，符合 §14.131 边界。合并前不需要等待更多提示词/阈值实验；若必须做一项低风险工程收尾，优先只补文档/测试与路径审计，不改 fast 行为。  
3. **最值得保留的机制**：匿名逻辑路径 `evidence/{E-id}/{role}.png` 与实际/显示路径双映射；normal/final 协议分离与 final-only 重试；2048 深判预算；最终标签一致性硬门（local Tampered→Fake，不静默改标签）；候选锚定裁剪；稳定候选 ID、own/other 归属与分数/可靠性分档；candidate_exclusion、局部结案一致性与工具状态核对；PROBE 五档/总体真值 schema；§14.84 fast 恢复与模式隔离。  
4. **最值得在匿名路径下重测的机制**：§14.115 的 15.5k 紧凑提示与“两个独立调查目标/closure_review”语义；§14.124 的候选内容/整物体/三层空间读法；§14.125 的可靠性感知 PIM 复核触发；强档候选阈值与“软复核”是否应改为经校准的可选硬规则；§14.112 的 200 图规模泛化。上述旧实验分别受 full path/旧 session 路径、basename、25% 上下文、1536/1024 预算或不同覆盖策略影响，不能直接按旧数字下结论。  
5. **最值得留给 SFT 的行为**：同区强/中/弱证据下的采纳与不采纳边界；水印、镜面反射、遮挡、自然结构的反证；何时补调第二位局部专家；证据不足的 Uncertain 与结案措辞；事实/标签/工具状态一致。小规模 LoRA 多次证明“只监督动作 token 或结果标签”不足以改变决策，SFT 应训练完整决策轮（planning/reasoning + 动作 + 最终结案），并用同证据正反配对与严格 holdout 验收。  
6. **应停止或不再加码的方向**：b4 独立 TruFor 摘要、b5 局部结案措辞、b6 Not-tampered 强热区复核（小样本均为负或零净收益）；Thinking greedy/采样作为当前 Base（重复/超时严重，局部更差）；把 §14.124/§14.125 提示直接扩到 60/200；继续堆叠非强制的提示词软检查；把 LoRA 标量训练当作主线；固定三专家作为默认（召回高但 FP/调用代价大）。  
7. **§14.115 vs §14.130 的核心**：§14.115 （47/60、局部 FP 0/42、局部覆盖仅 46/60、局部 Uncertain 33 张）是“高精度、强弃权”的旧策略；§14.130（53/60、局部 FP 4/42、局部覆盖 60/60、局部 Uncertain 14 张）是“全覆盖、更多决断”的新策略。§14.115 的 FP=0 并非只靠准确排除：42 张未编辑中 11 张根本没做局部测量，31 张做过的里有 15 张仍写 Uncertain，只有 16 张明确 Not tampered。§14.130 新增的 4 张局部 FP 中，2 张来自 §14.115 已测但弃权的样本，2 张来自 §14.115 未测的样本；同时 §14.130 多出 3 张正确局部 T、多 3 张丢失局部 T，局部 FP 从 0 增至 4。收益主要来自覆盖、结局一致和 overall 判定变果断，不是“局部精度全面提升”。  
8. **第一个建议动作（本轮不执行）**：先以 §14.130 为冻结基线，完成一次**低风险工程收尾**（补充 fast 匿名路径设计与审计测试/文档，保持 fast 提示与行为不变；或在用户同意合并时直接合并 §14.130，fast 匿名化另起分支），随后按“候选级证据/反证与降级审计 → 紧凑提示 profile → 阈值/硬规则校准 → 200 图与 SFT”顺序推进。不要第一步就改提示或强推阈值。

### 0.2 一句话决策表

| 决策 | 代表项 |
|---|---|
| **A 当前有效/长期保留** | 匿名路径与显示映射；final 协议/2048；最终标签一致性门；候选锚定裁剪；稳定 ID/own-other/分档；PROBE 五档与总体真值 schema；候选不解释复核与工具状态核对；fast §14.84 模式隔离；解析器修复 |
| **B 明确有益/优先迁移** | fast 匿名路径（当前 fast 仍暴露完整路径）；“强候选被无证据降级”审计（不自动改标签）；合并重复的局部结案/覆盖检查事件为单入口（保留硬校验、减少重复提示）；路径/协议回归测试 |
| **C 有潜在价值/匿名路径下重测** | §14.115 紧凑提示+closure_review；§14.124 候选内容/空间读法；§14.125 可靠性感知 PIM 触发；强档阈值/软门校准；§14.112 200 图复验 |
| **D 适合 SFT** | §14.126 60 条教师轨迹（需用 §14.130 协议/匿名路径重生成与补反例）；候选采纳/拒绝配对；PIM 补测决策；反射/水印反证；结案措辞 |
| **E 收益不足/明确副作用/停止** | b4 独立摘要；b5 结案措辞；b6 Not-tampered 强热区复核；Thinking 作 Base；§14.124/14.125 直接扩量；小规模 LoRA 默认启用；固定三专家默认；继续叠加不可执行软检查 |

---

## 1. 实验索引

### 1.1 用户列出的分支

| 分支（tip） | 计划锚点/日期 | 目的与主要改动 | 规模/数据 | 关键结果 | 当前包含状态 |
|---|---|---|---|---|---:|
| `b4-trufor-summary` (`fe9b6cce`) | §14.52 / 12-02 | 旧 B + 仅 TruFor 无框高响应摘要 | 5 对 10 图 | 摘要 10/10 投递、8/10 引用，但局部正确 8→5，未新增正确、无 FP 改善；整图/总体不变 | **已放弃** |
| `b5-close-rule` (`90fed0ea`) | §14.53 / 12-02 | 仅改深判 `JOINT_RULE_10` 局部结案标准 | 同 10 图 | 整图/局部/总体 7/8/9→6/6/6，编辑未定位 1→4，IoU .545→.068；仅 1 张未编辑 FP 消失 | **已放弃** |
| `b6-not-tampered-review` (`c0780085`) | §14.54 / 12-02 | Not tampered + TruFor≥.90 + 热区可靠性≥.80 时退回复核 | 12 图 | 触发 2/12，两次均维持 Not tampered；无一张改对；1 次新增 PIM，另有非触发波动 | **已放弃** |
| `b7-old` (`bc236b09`) | §14.55 / 12-03 | 新 24 图旧 B 基线 | 24 图（12 编辑/12 未编辑） | 整图 20/24、局部 14/24、总体 17/24、局部 FP 0/12 | **已由其他实现替代**（历史基线） |
| `b7-multi-region` (`ab5b97dc`) | §14.55 / 12-03 | 多区域候选提取、top3 编号投递、stable candidate IDs、Not-tampered 排除复核 | 24 图 | 候选 top1/top2/top3 命中均 9/12，但局部 T 3→4、总体 17→18、整图 20→18；模型少按 ID 采用 | **已部分纳入**（候选/ID/排除机制保留；实验提示未原样保留） |
| `codex/b7-region-last-check` (`19337abd`) | §14.55 / 12-03 | 候选分类/stability 与 LAST CHECK 合并反馈；`candidate_exclusion` 代码回归 | 代码回归（24 图链） | 代码回归通过；真实模型收益需后续样本验收 | **已部分纳入**（stable IDs + 合并 LAST CHECK + exclusion 演进到当前） |
| `exp/candidate-exclusion-ab` (`d8d6fa14`) | §14.63 / 12-03 | 同区引用纠正措辞 + 24 图 main/分支对照 | 新 24 图 | main→branch：整图 14→18、总体 16→19、局部 T 5→7、IoU .280→.377、局部 FP 0→1、调用 2.0→2.46；后由 `d6fea6d` 合入代码与回归 | **已完整纳入** |
| `exp/fast-local-evidence` (`0234496a`) | §14.75–14.77 / 12-05 | 快判局部证据候选提示 + main/B 对照 | 20 图 AutoSplice | main→B：总体 13→17、编辑 Fake 6→9、真图 FP 1→2、实际局部调用 1→12，调用 21→34、均时 +67%；接受取舍并合入 | **已完整纳入**（快判代码机制；最终仍保留 main 快判配置） |
| `exp/deep-local-hint` (`4a2ca9c8`) | §14.80–14.82 / 12-06 | 深判局部候选提示去重版 + 20 图汇总对照 | 20 图 | 深判原版→最终版：局部 T 7→8/10、IoU .487→.637、局部 FP 0/10、总体 17/20、调用 45、总时 1482→1399.5 s；用户接受少检出一张并合入 main | **已完整纳入** |
| `exp/five-dataset-baseline60-20261206` (`5d8e739d`) | §14.84–14.85 / 12-06 | 五数据集 60 图 fast/deep 基线与固定三专家 | 60 图（24R/36F，18 编辑） | §14.84：fast 51/60、deep 45/60；§14.85：固定三专家 fast 44/60、deep 49/60（局部 T 13/18、IoU .478、局部 FP 15/42）；仅基线/对照 | **已由其他实现替代**（后续 main §14.100/deep §14.130 取代） |
| `exp/base-eval-20261208` (`cbb2524b`) | §14.93–§14.111 / 12-08 | 四臂对照 + fast 恢复 §14.84 + 快判默认开关 | 60 图 | §14.110 恢复前 fast 40/60（弃权18）；恢复后 fast 52/60、弃权2、真图FP4/24、调用93、1242.3 s；固定深判 52/60、局部T14/18、FP10/42；自主深判复用 §14.100 53/60 | **已完整纳入**（fast 恢复代码；评测数据留在分支） |
| `exp/base200-baseline-20261208` (`3d684271`) | §14.112 / 12-08 | 200 图 fast/deep/固定深判三组基线 | 200 图（80R/120F，60 edited/140 unedited） | fast 160/200、deep 156/200、固定 deep 166/200；局部 T deep 28/60 vs 固定 50/60；局部 FP deep 12/140 vs 固定 42/140；调用 329/532/600，耗时 4271/16046/11553 s | **待验证**（旧 full path 历史结果；新基线未复验） |
| `exp/sft-deep-evidence-20261206` (`e3ab68f6`) | §14.91–§14.108 / 12-06–12-08 | 深判 SFT 材料、审核平台、PROBE 五档、总体真值 schema、v2c 40-step LoRA、12 图对照 | 36→60 候选；12 图 LoRA | 工程修复（PROBE bands/overall truth/LAST CHECK dedup/coverage）合入 main；§14.107 12 图旧Base/当前Base/LoRA 总体 10/9/9，LoRA 局部 T 2→0、PIM 10→0、IoU .473→0；不采用 LoRA | **已部分纳入**（工程修复纳入；LoRA/旧 SFT 未纳入） |
| `fix/deep-verdict-parse-0808` (`8e8f1799`) | §14.87–§14.89 / 12-06 | 顶层 verdict 解析、重复 verdict/call 拒收、只关闭 JSON 字符串外的 `</verdict>` | 单元/回归 | 修复 JSON 内标签误截断、重复 verdict/顶层动作边界；当前 parser 仍保留 | **已完整纳入** |
| `codex/deep-evidence-review` (`b4b1a02e`) | §14.113–§14.126 / 12-10–12-12 | 新深判局部候选/采纳/补测/结案、Thinking、提示词实验、空间/可靠性、SFT 准备 | 16/60 图 + 4 图 | §14.113.2 51/60（局部 T11、FP2、IoU .4331）；§14.115/120 47/60（局部 FP0、覆盖46/60）；§14.124/125 16 图 14/16（局部 T3/1）；§14.126 60 条 SFT 未训练 | **已部分纳入**（§14.113.1/113.2 策略、候选/路径/门/裁剪已择入当前；§14.114/115/119/124/125/126 未迁入） |
| `codex/deep-base-integration` (`31a5901e`) | §14.127–§14.130 / 12-12–12-14 | 新 Base 整合、路径诊断/匿名、final 协议+2048、60 图回归 | 60 图 | §14.127 53/60；§14.128 路径归因；§14.129 E 51/60（2 format exhausted）；§14.130 F **53/60**、both 36、局部T9/FP4、IoU .354/.3169、126 调用、0 format exhausted、129/129 匿名路径 | **已完整纳入**（当前分支候选基线） |
| `main` (`c6a644dc`) | §14.100/§14.111 | 当前主线：§14.100 深判 Base + §14.84 fast 恢复 | 60/200 图 | main 深判 53/60、both 33、局部T9/FP6、IoU .3516/.3104、157 调用；fast §14.111 52/60 | **已部分纳入**（当前分支从 main 出发，领先 25 commits，尚未合并回 main） |

### 1.2 已合并/已结束的历史实验（不再作为独立分支保留）

下列实验已通过 main 历史、`plan.md` 回填或分支记录归档，不再作为独立工作分支维护：

- **快判/SFT 早期**：§14.15 FIRST LOOK、§14.16–14.17 快判首调 SFT 9×2 LoRA（20 图总体 14→15，但首轮局部/bbox 均 0/10 未改善，增益来自第二次补测）、§14.19 原图 vs 2×2 局部视图、§14.22 Community Forensics 384（80 生成+20 真图：PROBE AUROC .994 vs CF .771，OR 融合无召回增益）、§14.23–24 PIM/TruFor 独立对照、§14.25–27 Real guard/FIRST LOOK/LAST CHECK、§14.29–14.32 PIM 深判接入与双局部专家、§14.37–14.44 深判局部 LoRA（7×2、仅监督局部证据轮、单样本 40 步、5 条覆盖对照、13 条/160 步，均未证明泛化）。
- **中段工程**：§14.47 默认工具池与结案一致性、§14.48–14.50 三专家固定/自主对照、§14.56–§14.62 candidate_exclusion/同区引用核对、§14.63 合并 24 图净收益（后合入 `d6fea6d`）、§14.64–14.77 快判局部证据与候选提示（§14.77 合入 main）、§14.80–14.83 深判候选提示（§14.83 合入 main）。
- **main 版本线**：§14.84–14.86 五数据集基线、§14.87–14.90 裁决解析修复、§14.91–§14.108 SFT 材料/PROBE 五档/总体真值/coverage/IoU 口径/v2c LoRA、§14.109–§14.111 合入 Base 与 fast 恢复、§14.112 200 图基线归档。
- **删除/未保留分支**：`integration/14.100-base-20261208`、`integration/14.110-fast-restore-20261208`、`integration/14.112-base200-20261209`、`test/14.100-base` 等均为集成/合并快照，运行结果已进入 main 历史或 §14.110–112 记录；未发现另有缺失的实验结论需要补录。所有未合并的 SFT/实验分支数据仍可从 `codex/deep-evidence-review`/`exp/*` 的 git 历史读取。

### 1.3 谱系与可比性提醒

- `main` 当前深判来自 §14.100（PROBE 五档、总体真值 schema、候选提示合入版），fast 来自 §14.111 恢复的 §14.84；`codex/deep-base-integration` 从 `c6a644dc` 出发，以 §14.113.2 运行时为深判主体（41,654 字符，hash `c5236351e347a021`），再吸收 §14.113.1 候选归属/分档、§14.117 路径稳定、§14.121 最终门、§14.124 候选锚定裁剪、§14.129 匿名路径、§14.130 final 协议与 2048。  
- §14.113.1/113.2/113.4/115/120 等历史 full60 使用 **full `visual_artifacts` 路径**（可能含 `edited`/`original`/`authentic`/`spliced`、生成器名、sample/session 名）；§14.127 使用裸 basename；§14.129/130 才使用匿名路径。历史结果保存，但**不能当作无路径信息的干净基线**；也不直接断言模型利用了标签。  
- §14.113.2 的 13 张 A/B/C/D 诊断证明：在当前 GPU 上可精确复现历史 §14.113.2（B 13/13），**路径文本本身是材料变量**：裸 basename 单独改变 12/13（10 退化、2 改善）；历史 full path 在 C 组仅 eb110 因裁剪差异改变。故任何“旧提示不如新提示/旧基线更高”的跨版本结论都必须标注路径与配置差异。

---

## 2. 功能模块复盘

### 2.1 专家工具与证据投递

#### 2.1.1 PROBE / TruFor / PIM 的独立能力与互补性

- **PROBE（整图真伪）**：在五数据集 60 图单专家对照中，纯整图生成 17/18≥0.5、真图 3/24≥0.5（§14.110）；200 图单专家为纯生成 50/60、真实底图编辑 14/40、整图生成 61/80、真图 FP 8/80（§14.112）。它对“整图生成”有强判别力，但不定位局部编辑，且对高 PROBE 真图/真实底图编辑会误报。  
- **TruFor（局部异常 + 同区可靠性）**：§14.110 的 60 图上 score≥0.5 为 12/18，map 候选框 IoU≥0.1 为 **16/18**、bbox IoU .574、mask IoU .513，未编辑 score 误报 3/42；§14.112 的 200 图 60 编辑图中 score 39/60、map 候选框 54/60、bbox IoU .504，未编辑 score FP 16/140。其强项是候选覆盖与定位，弱项是图级分数低/区域可靠性中等、自然边缘/水印/反射误导。  
- **PIM（仅局部热图，无图级分数、无独立可靠性）**：§14.110 60 图 map 候选框 IoU≥0.1 为 14/18、bbox IoU .515、未编辑高响应面积均值 .081；§14.112 200 图 49/60、bbox IoU .514。它能补充 TruFor 未覆盖或低可靠的区域（如 §14.115 Columbia 19 PIM-only 成功、§14.125 补充集 18/04 PIM-only），但仅靠 PIM 无可靠性、容易把生成主体/水印/背景纹理误判为局部编辑。  
- **互补结论**：三专家不是简单叠加。固定三专家深判在 §14.110 为 52/60、局部 T14/18、IoU .542，但真图 FP 3/24、局部 FP 10/42、180 调用；§14.85 固定 deep 49/60、局部 FP 15/42。自主调用在多数情况下更省调用、局部 FP 更低，但受“该调哪位/是否补测/是否采纳”的决策瓶颈限制。当前基线保留三专家自主工具池，不把固定调用设为默认。  

#### 2.1.2 总体与局部解耦、PROBE 分数带

- §14.94 统一深判输出为唯一总体 `verdict`（Real/Fake/Uncertain）与独立 `local_manipulation`，控制器把 `verdict` 同步到兼容字段 `whole_image_generation`，写入 `whole_image_generation_semantics=overall_truth`；模型不再输出独立整图生成字段。当前 `utils/joint_verdict.py` 与 `state_machine/controller.py:3495` 仍负责该同步。  
- §14.99/§14.100 把 PROBE 原始分数按 `[0,0.2)/[0.2,0.4)/[0.4,0.6)/[0.6,0.8)/[0.8,1]` 五档投递：低档减弱整图生成嫌疑但不单独建立 Real、不排除局部编辑；高档增强并可支持总体 Fake。该口径修复了 §14.97 中高档 PROBE 被自然外观压成 Uncertain（Wukong）等，但也带来高 PROBE 真图误报（67476 authentic）和“低 PROBE 当作 Real”的残余问题。  
- 当前 `state_machine/evidence_tokenizer.py:33` 的 `trufor_score_band`、`:49` 的 `local_response_band`、`:65` 的 `reliability_band` 将分数分档与响应/可靠性分档实现为读法辅助；`state_machine/controller.py:382` 的 `_candidate_is_strong` 仅把 TruFor 响应≥0.75 且可靠性≥0.60、或 PIM-only 响应≥0.90 视为“强档”。分档不是标签，§14.128/§14.130 证明模型会把“强自有候选应支持 Tampered”过度应用于自然结构、水印或镜面反射。  
- 低 PROBE 边界：§14.100 中 41587 edited（PROBE 0.002675、TruFor .856）被写成 Real/Not tampered；§14.130 的 41587 仍因自然内容解释失败，说明“低 PROBE 不建立 Real”规则必须与局部证据采纳一起训练/校准。  

#### 2.1.3 证据摘要、候选列表、稳定 ID、own/other 归属

- **b4 无框 TruFor 摘要（§14.52）**：摘要 10/10 投递，8/10 引用位置、6/10 引用可靠性，但局部正确 8→5、编辑未定位 1→4、IoU .545→.142（全部编辑图）；没有新增正确或减少 FP，说明“提供更多数值摘要”不能替代采纳规则。  
- **b7 多区域候选（§14.55）**：候选 top1/top2/top3 命中均 9/12，但模型明确引用候选编号仅 2/24（编辑图 1/12）；候选命中后仍局部漏检 5/9；仅 Columbia sub_05 因 PIM 补区由 U→T。结论：候选定位本身有效，但只给编号列表不足以改变模型决策。  
- **§14.113.1 起的候选归属与稳定 ID**：当前 `state_machine/candidate_regions.py:218` 的 `assign_stable_ids` 与 `:291` 的 `build_candidates` 实现候选提取、合并、按会话稳定编号；`state_machine/evidence_tokenizer.py:107` 的 `local_candidate_pack` 为每个候选加 `own_evidence`/`other_expert_only`、逐来源响应/可靠性分档；`state_machine/controller.py:3677` 的 `_deep_local_evidence_note` 只在当前专家自有候选与已测其他专家候选实际交叠时输出同区增强，避免把 PIM 返回的合并列表误归为当前专家。  
- **效果与残留**：own/other 归属与稳定 ID 接入 §14.113.2/§14.113.4/§14.130 的 trace 可见（§14.130 的 126 个 evidence token 均保留候选与归属）；但 §14.130 仍出现 `026 original` 把右下 Imagen 水印 c2（TruFor .889/.656 + PIM .818 重叠）当作强候选采纳、`Glide` 把 PIM-only .838 主体响应当成 Tampered。说明 ID/归属投递正确，决策仍需反证与阈值校准。  

#### 2.1.4 多区域、空间上下文、三层分析与候选锚定裁剪

- **§14.124 25% 外扩 + 整物体/三层空间提示**：16 图总体 14/16（低于 §14.115 的 15/16），真图 FP 1（51724 authentic 墨镜反射被误读为局部替换），局部 T3=3、局部 FP 1>0、both 5<7、IoU .2193 略高于 .2085、PIM 0 次、24 图补充集 4/4 强证据全部 Fake/Tampered（IoU .7653）。它证明“强证据补充集”有效，但在 16 图新增反射真图 FP、PIM 复核未触发、024/026 配对不稳定，不能整体迁入。  
- **§14.125 可靠性四档 + PIM 复核提示**：16 图总体 14/16、局部 T 仅 1/8（B §14.115 为 3/8）、IoU .1291<.2085、both 3<7、Fake 检出 11/12；PIM 调用增至 2 次但无正向改判（19 已有 TruFor 支持，024 edited PIM 无同区响应且总体被误写 U），51724 反射 FP 未除，67476 仍不调 PIM 且出现 1 截断/1 重试；补充集 4/4（IoU .7285，18/04 PIM-only 成功）。  
- **§14.128 裁剪归因**：13 图 B/C/D 诊断中，候选裁剪差异只在 eb110 触发（历史 307×233 → 当前 1229×1107，Not→Uncertain），其余 12 张图片哈希/尺寸相同；9/13 退化主要来自路径文本，不能把 §14.127 的退化归因于裁剪。  
- **当前采用**：§14.127/§14.130 只迁入“候选锚定裁剪”（深判视觉 crop 锚定专家自己的高响应候选，忽略模型预调用 bbox；fast 保留历史 requested bbox 行为），未迁入 25% 外扩/空间提示/可靠性四档（当前 `state_machine/controller.py:1862-1930`；`experts/trufor.py`、`experts/pim.py` 的裁剪参数无默认 0.25 外扩）。当前候选统计/bbox 仍按实际候选区域，不把 crop 边界当 bbox，避免 §14.124 的“视觉编造/内容错位”复发。  

#### 2.1.5 full path / basename / anonymous path

- **§14.128 四组诊断**（13 张变化样本）：A 历史 §14.113.2 11/13、both 11、IoU .5365、28 调用；B 当前 GPU + 历史代码/路径 **13/13 精确复现 A**；C 当前代码 + 历史路径 11/13、both 10（仅 eb110 因裁剪不同）；D §14.127 basename 12/13、both 2/13、局部 T0、IoU 0（路径文本单独改变 12/13，10 退化/2 改善，首次分歧集中在 call 3/turn 4，raw output 从首字符附近改写）。  
- **§14.129 匿名路径**：`state_machine/evidence_tokenizer.py:422-466` 实现 `visible_artifact_path/visible_artifact_names`，deep 只输出 `evidence/{E-id}/{role}.png`（role 白名单 `original_crop/anomaly_map/reliability_map/region/artifact`，未知归 `artifact`，重复加 `_2`）；内部 `artifact_rels` 继续用于读图，`controller.py` 在 token 记录 `artifact_display_map=[{actual,visible}]`；E13 28/28 匿名、E60 131 evidence tokens/133 路径全部匿名、0 泄漏。E60 51/60（低于 main/§14.127 53），both 36、局部 T10/FP4、IoU .3863/.3466、2 张 format exhausted（51724 authentic、045 edited）。  
- **§14.130** 修复 final 协议与 2048 后，F60 53/60、129/129 匿名且 0 泄漏、0 format exhausted。注意：F 与 E 之间只改变协议/预算，与 §14.115 之间还同时改变提示词、覆盖策略、路径、预算和门，不能把 F 相对 R 的所有差异归因于路径或单一模块。  
- **fast 仍未匿名（§14.131 时点）**：按 §14.129/§14.130 边界，fast 的 `visual_artifacts` 原保留完整路径（fast 路径裁剪也保留模型 bbox），是当时已知的输入侧标签泄露面。  
- **§14.133 fast 匿名路径（已实现，待合入 main）**：`evidence_tokenizer.py` 两个 artifact 投递分支统一调用 `_visible_artifacts_with_map` 输出匿名角色路径并保留 `artifact_display_map`；`controller.py` 去掉 `artifact_display_map` 仅 deep 的限制；evidence_id/顺序/`artifact_layout`/实际 `artifact_rels` 读取、证据内容、裁剪、fast prompt（27,754/`7d4bfa117fab7a84`）和 §14.84 legacy 开关全部不变。60 图回归 53/60、真图 FP 3/24、Fake 33/36、弃权 2、调用 92；路径审计旧 29/60 样本 85 次完整路径（含 session、14 显式类别词、14 生成器/数据集词）→ 新 85/85 匿名 0 泄漏；deep 匿名与测试隔离通过。新旧 10 张变化样本首次输出分歧均在 call0/1、当时 prompt 逐字相同且无路径 token，不能归因匿名路径本身；历史成绩也不直接归因标签泄漏。  

### 2.2 自主调用与结案

#### 2.2.1 FIRST LOOK、工具选择与首调

- §14.15–14.19 的快判 FIRST LOOK/首轮 SFT 探索显示：可见区域提示只在 Columbia 等部分域带来局部首调（§14.27 Columbia 3/4 拼接图局部首调），AutoSplice 仍 0/4；§14.17 9×2 首调 LoRA 20 图总体 14→15，但首轮 bbox 0/10、首轮直接局部 0/10、一次调用判对 0/10 均未提高，增益来自第二次补测。当前 fast 和 deep 默认 FIRST LOOK 均关闭；§14.130 F 首调 probe 57、trufor 3、pim 0，首调仍以全局工具为主。  
- §14.115 §14.120 的首调较多样（R: probe 57、pim 2、trufor 1；PIM 首调 2 次，如 Columbia 19 PIM-only 成功），但整体仍以 probe 为主。没有证据支持强制局部首调或恢复 FIRST LOOK 作为默认；首调选择可留给 SFT 的可选能力，而不是硬编码。  

#### 2.2.2 LAST CHECK、coverage_review、candidate_exclusion 与局部结案

- §14.27 首次验证 FIRST LOOK+LAST CHECK：deep 32/40、LAST CHECK 触发 40/40（42 条复核），补测 37、改判 6（全部 Fake 方向），调用 42→77、耗时 693.6→2438.6 s；说明复核能抓漏测，但成本高。§14.28 修复 LAST CHECK 关闭时误伤快判基础补测。  
- §14.95 把 LAST CHECK 从“每会话一次”改为“每次合法裁决检查 + 同 evidence state 实质问题去重”；当前 `state_machine/controller.py` 仍保留该 evidence-key 去重逻辑。  
- §14.114 精简控制器时把分散检查合并为单一 `closure_review`，减少反馈与调用，但局部 T 从 4/8→1/8、IoU .4015→.1229，说明“减少干预”会直接导致局部覆盖/召回塌缩；§14.115 把 `missing_evidence` 改回按工具状态触发，局部覆盖从 5→11/16、局部 T 1→3、FP 0，总体保持 15/16，但代价 calls 20→26、耗时 791.6→992.4 s。  
- 当前 F60 的检查事件计数（records）：`coverage_review` 57 次、`candidate_exclusion` 29 次、`closing_consistency` 17 次、`local_closing` 17 次、`closing_gap` 9 次；`local_closing` 具体问题为 `tampered_without_strong_candidate` 9 次、`measured_tool_reported_missing` 8 次。与 §14.115/§14.129 相比，当前机制显著增加了局部覆盖与标签/状态一致性，但也增加了轮次与提示纠缠（303 轮、154,264 tokens、7 次重试、4 次截断）。  
- **candidate_exclusion 与同一区域**：§14.56–§14.63 的 `candidate_exclusion` 要求局部 Not tampered 时逐项解释高响应候选；§14.63 的 same-region citation 纠正只改措辞、不改标签；§14.82/83 去重为单条提示并在 20 图上接受 8/10（少一张）换成本下降。当前 `controller.py:765` `_candidate_exclusion_gap`、`:944` `_same_region_citation_findings`、`:2832` 起引用纠正仍存在。F60 中 `024 cat original` 经候选排除复核正确保留 Not tampered（识别右下 Imagen 水印）；但 `026 original` 同样带 Imagen 水印却把右下 c2 .889/.656 与 PIM .818 交叠判 Tampered，说明该检查只减少部分漏解释，无法保证水印语义正确。  
- **强档软复核的局限**：当前 `_local_closing_gap` 在 Tampered 候选未达强档时给一次反馈，但模型可无视。F60 最终 13 张局部 T 中，6 张（Glide、67476 edited、Columbia 04 authentic、081 edited、016 edited、024 edited）收到过 `tampered_without_strong_candidate` 仍保留 Tampered；而 `026 edited` 同一类反馈后从 Tampered 退回 Uncertain。反馈是同一套阈值，却产生不一致行为，说明软语言复核不是可靠门；把它当安全护栏或继续加提示都不合适，应改为可观测审计，再在明确校准后讨论是否设可开关硬规则。  
- **局部/总体一致**：§14.115 R 有 3 例最终 local T + overall 非 Fake（Columbia 11 edited U/T、canong3 18 edited Real/T、016 edited U/T）；§14.121 最终门在 4 图上 3/4 通过，canonxt 11 通过“先写局部 U/直接 Real/Not”绕过了门的检测；§14.129 E 有 2 例 format exhausted；§14.130 F 最终冲突 0、`verdict_validation_failed` 0。结论：最终门是必要的工程硬约束（避免标签自相矛盾），但它无法阻止模型在进入门前把强候选降级成 U/Not；后者需要审计/提示/SFT，而不是只靠门。  
- **状态文本一致性**：§14.111–§14.115 曾大量出现“已测局部工具却写未测量”；§14.113.3 修 `_local_closing_gap` 泛化正则/按 evidence state 重复复核；§14.113.4 仍报告 23 次触发中 11 误触发、9 张最终矛盾；§14.113.3/14.130 最终将 `_local_tool_reported_missing` 与 `_LOCAL_MISSING_GENERIC` 收紧（当前 `controller.py:322/427`，测试见 `tests/test_final_protocol_14_130.py`）。F60 最终审计显示已测工具被写成未测量 0 次。该修复是应长期保留的工程项，但要记住正则只是文本审计，不是语义理解。  

#### 2.2.3 自然/水印/反射误响应与 single-expert adoption

- **水印**：§14.100 EditBench 生成底图局部 FP 3（045/024/016 水印）；§14.113.2 024 original 正确处理水印，但 026 original 新成 FP；§14.115 R 的 026 original 保持 Uncertain（未误报）、024 original Not tampered；§14.130 F 的 024 original 正确排除水印（c2 .762/.922 被识别为 Imagen），而 026 original 误把右下 Imagen 水印 c2 .889/.656 + PIM .818 当强同区采纳成 Tampered（FP）。同一模型、同一提示，水印语义处理仍不稳定。  
- **镜面/反射/遮挡**：§14.124/§14.125 的 51724 authentic（墨镜中反射游戏画面）成为新真图 FP：TruFor .715/.475，模型在 §14.125 已写出“反射”与“编辑”两种解释，却仍选择编辑；说明仅增加可靠性分档或“比较自然解释”措辞不能解决反证采纳。§14.130 F 的 51724 authentic 为 Uncertain/Uncertain（未误报 Real/Fake，但弃权），较 §14.124/125 改善，仍未给出 Real。  
- **强证据采纳的正反两面**：§14.113.2/§14.130 的强候选规则确实使 67476 edited、024 edited 等从局部 Uncertain 变 Tampered（本轮 F 局部 T 9 中 67476/024 为新增）；但 F 也把 SD15 836（TruFor c1 .776/.650，太阳镜镜腿连接处自然反光）、026 original（右下 Imagen 水印 c2 .889/.656）、Columbia 04 authentic（TruFor c1 .666/.607 自然景深）等判成局部 Tampered FP。F 的 41587/55762 则反向：TruFor 强响应 .877/.777 与 .854/.546 被模型以“自然内容/无具体结构”排除成 Not tampered（41587 总体还从 Fake 变 Real）。关键问题不是“强档阈值太高/太低”单一调整，而是“同一证据下，什么时候自然结构/水印是有效反证、什么时候不是”的决策边界未稳定；这是 SFT/受控校准问题，不应继续靠无限补提示或正则硬门解决。  

### 2.3 控制器与提示词

- **§14.114 深判控制器与提示词精简**：提示词 41,654→14,410 chars（hash `01b7324d5cc803bd`），局部证据提示均值 1,367→425 chars、状态提示 950→435 chars；删除多路强制反馈、把候选强度/排除仅记为 audit；16 图总体 15/16（+2）、真图 FP 0、调用 20、耗时 791.6 s，但局部 T 4/8→1/8、IoU .4015→.1229、局部弃权 2→7；结论是“总体/成本好、局部召回塌缩”。  
- **§14.115 深判调查目标修正**：恢复总体/局部两个独立调查目标，新增状态概览“总体/局部/尚可调用”、`missing_evidence` 按工具状态触发、`closure_review` 允许“调用一位局部专家或具体解释”；提示 15,545 chars/hash `b261f28f526fad42`；16 图总体 15/16、局部 T3/8、局部 FP0、覆盖 11/16、both 7/16、calls 26、PIM1、耗时 992.4 s；完整 60 图 §14.120 47/60、局部 T9、FP0、覆盖 46/60、both 20、3 个 local T/non-Fake 冲突、calls 106、耗时 3788.3 s。§14.115 证明了“紧凑提示+两个目标”可保住总体与效率，但没有恢复强证据采纳（44747/67476/026e 未测或弱测），且局部大面积 Uncertain。  
- **§14.119 Instruct 提示改写**：在 §14.115 基础上强化候选覆盖内容、排除对应热区、PIM 复核条件；16 图总体 14/16（-1）、局部 T2/8、IoU .1291、calls 29、PIM0、耗时 1127.0 s；Columbia 19 出现 local T + overall U 硬冲突（closure_review 3 次未纠正）；44747/024e/026e 未局部测量。代码随后恢复 §14.115 C；说明单改提示词不足以处理测量触发与硬一致性。  
- **§14.121 字段语义与最终门**：集中 FIELD SEMANTICS，删除重复 PROBE/局部语义；新增独立于 LAST CHECK 的最终标签一致性校验（有预算只让模型重写、拒绝工具调用；预算耗尽记录 `verdict_validation_failed` 并保留原标签；未引用局部证据的降级记 `ungrounded_local_downgrade`）。4 图 3/4 通过，canonxt 11 因直接输出 U/U 或 Real/Not 绕过门，暴露“门前降级”缺口。当前 §14.130 保留最终门（`controller.py:2990-3060`）并已接入 final 协议；F60 无冲突，但门未拦到 41587/55762 这类“测到强证据却在门内写成 Not tampered”的问题。  
- **§14.124/§14.125 提示实验**：见 2.1.4；共性问题是“增加解释/可靠性规则”没有稳定转化为工具调用、同区裁决和总体一致性，反而在 16 图上局部召回下降或新增反射 FP。  
- **§14.130 协议与预算**：normal 模式要求 planning/reasoning + 恰好一个 call/verdict；final 模式只接受 verdict（短 reasoning+完整 verdict 或结构完整裸 verdict），拒绝 call；`mllm/qwen_client.py:165-225` 重试继承 final-only 契约；`utils/parser.py:445`、`controller.py:4293`、`main.py:221`（deep 2048、fast 1024）。修复了 §14.129 的 51724 authentic/045 edited 两个 format exhausted，并把 F60 截断 28→4、重试 29→7、耗时 8869.4→7509.5 s；同时没有改变采纳策略、工具选择或 fast。  
- **重复与可简化处**：当前深判提示 41,654 chars（`c5236351e347a021`）远长于 §14.115 的 15,545 与 §14.94/114 的紧凑版，`message_builder.py` 的 `DEEP_ROLE_GUIDANCE:209`、`DEEP_LOCAL_EXPLANATION_GUIDANCE:480`、`DEEP_LOCAL_EXPLANATION_RULE:504`、`DEEP_CANDIDATE_DECISION_GUIDANCE:515` 与 `_state_note:4082`、`_deep_local_evidence_note:3677` 中存在多轮复述的 PROBE/局部/水印/强档语义；同时 controller 的 `coverage_review`、`closing_gap`、`closing_consistency`、`local_closing`、`candidate_exclusion`、same-region 纠正各自产生反馈，事件重复且可能相互抵消（如先要求补测、再要求重写、最后标签门再要求 final 重写）。**必须保留**：协议/解析硬校验、最终标签一致门、工具状态与 evidence ID/候选归属校验、路径映射、预算与失败记录。**可简化**：把多个语义提示合并为一个按最新证据状态生成的检查摘要（定位问题时仍可单独触发），保留检查审计字段而不重复发系统消息；用状态机输出明确“待测/已测/缺测/冲突”，减少模型在矛盾段落间摇摆。  
- **独立 synthesis 现状**：当前 verdict 内有 `synthesis` 文本字段（用于总结），但没有历史独立 synthesis 轮次/模型训练；§14.124–130 均未启动独立 synthesis 报告轮。按用户问题，synthesis 应作为后续可选模块：在 §14.130 基线稳定后，先做“证据摘要输入 + 独立裁决/报告改写”的离线对照，不进入工具调用闭环，也不与当前 `verdict` 混改。  

### 2.4 模型与训练

#### 2.4.1 Instruct vs Thinking、greedy vs sampling、预算/截断

- **Instruct（当前基线）**：`Qwen/Qwen3-VL-8B-Instruct@0c351dd0`、BF16、non-thinking、greedy、deep `max_new_tokens=2048`（§14.130）、fast 1024。§14.113.4/115 的 16 图和 §14.113.2/115/130 的 60 图均基于它；F60 154,264 tokens、4 次截断、7 次重试、0 format exhausted，说明 2048+greedy 在当前数据上已够用（剩余截断发生在普通轮且重试后合法）。  
- **Thinking（§14.116–14.118）**：Thinking-8B 在 8192 预算下 16 图只 14/16 完成（13 trunc/10 样本，32768 只完成 2/16 且 72 分钟卡住）；16384 greedy 16 图总体 11/16、局部 T2/8、IoU .1932、calls 34、PIM10、9 trunc、3 timeout、1 inference fail、235,380 tokens、9793 s；官方采样（temperature .6、top_p .95、top_k 20、seed 1234）16 图为 14/16、局部 T1/8、IoU .1289、calls 34、timeout1、trunc5、6769.2 s。采样缓解长尾但仍低于 Instruct 15/16，局部更差且成本高。当前保持 Instruct；Thinking 只留作历史诊断，不建议作为 Base。  
- **解码/预算规律**：贪心在 Instruct 上可复现（§14.128 B 组 13/13 精确复现历史 A），2048 解决 final 截断；Thinking 长链重复是模型/解码问题，不能靠简单加预算解决。若未来引入更长输出，必须保留超时/截断/推理失败分栏与 final-only 重试契约。  

#### 2.4.2 LoRA/SFT 小实验与 §14.126 的适用性

- **历史 LoRA/SFT 结论**（全部为小样本，不作为默认）：  
  - §14.17 快判首调 9×2：20 图总体 14→15，但首轮局部/bbox 0/10 未变，LoRA 更慢。  
  - §14.37 深判 7×2（全轮）/§14.38（仅局部证据轮）：固定证据下 Base/LoRA 标签 7/7 相同，仅措辞变化；追答回放 PIM 0/4；§14.38 还在 40489 让 Uncertain→Not tampered。  
  - §14.39/14.40/14.41 单样本 40/80/160 步与 B2 整轮诊断：loss 主要落在 planning/reasoning 与 verdict JSON，只监督 `<call_pim>`/`Tampered` 值 token 已饱和，权重变化极小；需监督完整决策轮。  
  - §14.43/14.44 160 步 13 条：holdout 动作/局部无增益（old/new Base 4/10、5/10；LoRA 4/10、4/10），loss 降到 .0033 但泛化无提升；PIM 0/10。  
  - §14.107 v2c 40 步 LoRA 12 图：旧Base/当前Base/LoRA 总体 10/9/9，LoRA 局部 T 2→0、IoU .473→0、PIM 10→0、真图 FP 0→1；只是学会收缩/模仿风格，未学会取证行为。  
- **§14.126 60 条教师轨迹（未训练）**：基于 §14.115 15,545 提示与真实专家调用构建；115 张 dev 池筛选 60 个独立源（AutoSplice 43、GenImage 17、MNW 0），A/B/C 各 20 条，首调 PROBE 22/TruFor 25/PIM 13，单/双/三调用 11/41/8，双局部 25（TruFor→PIM 20、PIM→TruFor5），专家共 117 次；标签 Fake37/Real19/U4，局部 T28/Not19/U13；dry-run 60/60，输入 token P50 9,318/P90 12,627/max 19,465，监督 token 56,859，call_probe 7.3%、call_trufor 10.6%、call_pim 11.0%、最终 71.1%；人工/脚本教师文本，raw model output=null；工作台 `sft_data/sft_evidence60_20261212/review/index.html`，pytest 1890 passed。**适用性**：方向正确（真实证据、能力分层、人工审核、全轮监督），但不能直接用于当前 §14.130：①基线还是 §14.115（full session 路径、15.5k 提示、无 final 协议/2048、旧覆盖策略）；②缺 §14.130 的匿名路径、candidate-anchored crop、最终门、candidate_exclusion/工具状态新契约；③只有 60 条且 MNW=0，需要 source-disjoint holdout；④应补齐“同证据正反配对”：026 original/edited、024 pair、41587/55762、51724 reflection、SD15 hinge、04 auth、Glide PIM-only 等。SFT 应在 §14.130 策略冻结后，用其匿名协议重新生成/审核轨迹，再训练；不应在提示/门仍频繁变动时锁定旧轨迹。  

### 2.5 快判历史与 §14.84 恢复

- §14.84 五数据集 60 图基线：fast 51/60、弃权 3、真图 FP 4/24、调用 93、1693.4 s、一次调用判对 32；deep 45/60、弃权 8、真图 FP 5/24、调用 146、5542.6 s。fast 的主要优势是单调用覆盖高、成本低，主要弱点是真图 FP 4/24、局部能力在 fast 协议下不输出。  
- §14.100/§14.110 的历史教训：把 shared 的深判总体真值/PROBE bands/证据协议改动一起作用到 fast 构建路径后，恢复前 fast 在 §14.110 退化为 **40/60、弃权 18、真图 FP 1/24**；§14.111 新建 `mllm/legacy_fast_policy.py`，恢复 §14.84 的 4 个提示片段、PROBE 方向措辞和部分状态提示，fast 回到 **52/60、弃权 2、真图 FP 4/24、93 调用、1242.3 s**（恢复后评测）。深判继续用 §14.100（后由当前分支升级到 §14.130）。  
- **为何恢复 §14.84**：§14.84 的 fast 是已被 60 图验证的低成本高覆盖基线；§14.100 的 deep 语义（五档 PROBE、总体真值、局部调查）不适合 fast 的单动作/轻量结案；把模式策略混在共享 builder 中导致 fast 大面积弃权。当前 `mllm/message_builder.py:841` 只对 `request_mode == "fast"` 调 `restore_fast_prompt`；`main.py`/`state_machine/controller.py` 对 fast 默认 `candidate_exclusion=False`、LAST CHECK off、FIRST LOOK off、1024；deep 默认 `candidate_exclusion=True`、LAST CHECK on、2048。  
- **哪些机制应共享**：三专家测量/缓存、工具执行与超时/失败记录、`utils/parser.py` 解析与安全门、证据 token 核心字段与 ledger、总体真值/PROBE bands（fast 用 legacy 文案覆盖）、候选区域提取与稳定 ID、路径匿名映射（**应扩展到 fast**）、格式/预算/错误统计、最终标签一致性的最简规则。  
- **哪些应保持模式独立**：fast legacy prompt/Real guard/轻量局部提示；deep 局部调查、LAST CHECK、candidate_exclusion、强档/反证、空间/可靠性提示、synthesis；任何实验性 prompt profile 都必须显式按模式开关，不能经共享常量泄漏到 fast。  
- **未闭环（§14.131 时点）→ §14.133 更新**：原 fast 完整路径在 `visual_artifacts` 暴露标签/元数据，测试与审计原只覆盖 deep。§14.133 已在从 main `4c6fb46b` 新建的 `codex/fast-anonymous-evidence` 分支完成 fast 匿名路径复用与回归：代码提交 `27a5afff`，60/60 完成、0 failure；53/60（旧 52/60）、真图 FP 3/24（旧 4/24）、Fake 33/36（持平）、弃权 2（持平）、调用 92（旧 93）、1741.4 s（旧 1242.3 s，RTX4080 SUPER vs 历史 RTX4090，环境/耗时不可归因路径）；路径审计 29/60 样本、85/85 匿名、0 泄漏；新增 `tests/test_fast_anonymous_evidence.py` 3 项与双模式隔离回归。10 张变化样本首次输出分歧均出现在无路径 token 的相同 call0/1 prompt，不能归因匿名路径；不把历史正确率直接归因标签泄漏。**建议：用户复核后将该分支（仅 fast 匿名路径+测试/文档/数据）合入 main；本轮未合并 main。**  

---

## 3. 测评对照表

### 3.1 60 图（五数据集，24 Real / 36 Fake，18 edited / 42 unedited；弃权计分母）

| 实验/版本 | 模式/模型配置 | 总体 | 弃权 | 真图FP/24 | Fake/36 | 局部T/18 | 局部FP/42 | both/60 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| §14.84 | fast, Instruct, greedy 1024 | 51 | 3 | 4 | — | — | — | — | — | — | 93 | 1693.4 |
| §14.85 fixed | deep 固定3专家 | 49 | 0 | 10 | — | 13 | 15 | — | .478 | — | 180 | 2274.3 |
| §14.100 main | deep §14.100 | **53** | 3 | 2 | 33 | 9 | 6 | 33 | .3516 | .3104 | 157 | 6262.3 |
| §14.110 恢复前 fast | fast 退化配置 | 40 | 18 | 1 | 20底图Fake | — | — | — | — | — | 93 | 1423.7 |
| §14.110 固定深判 | deep 固定3专家 | 52 | 3 | 3 | — | 14 | 10 | — | .542 | — | 180 | 3720.2 |
| §14.111 恢复后 fast | fast §14.84 legacy | 52 | 2 | 4 | 23底图Fake | — | — | — | — | — | 93 | 1242.3 |
| **§14.133 fast 匿名** | **fast §14.84 legacy + 匿名路径** | **53** | **2** | **3** | **33** | — | — | — | — | — | **92** | **1741.4** |
| §14.113.1 | deep 41,654 | 53 | 4 | 1 | 32 | 8 | 2 | 36 | .3244 | — | 138 | 6025.6 |
| §14.113.2 | deep 41,654 + 强采纳/补测 | 51 | 5 | 2 | 32 | **11** | **2** | **41** | **.4331** | .3817 | 127 | 8030.6 |
| §14.113.4 | deep §14.113.3 修后回归 | 48 | 7 | 3 | 30 | 10 | 4 | 35 | .4719 | — | 132 | 8037.9 |
| §14.115/§14.120 | deep 紧凑15,545 | 47 | 10 | 1 | 29 | 9 | **0** | 20 | .3912 | — | 106 | 3788.3 |
| §14.127 | 新Base basename | 53 | 4 | 1 | 33 | 8 | 3 | 32 | .3432 | .3015 | 133 | 8190.7 |
| §14.129 E | 匿名路径 1024 | 51 | 5 | 2 | 32 | 10 | 4 | 36 | .3863 | .3466 | 131 | 8869.4 |
| **§14.130 F** | **匿名路径 final+2048** | **53** | **3** | **2** | **33** | **9** | **4** | **36** | **.3540** | **.3169** | **126** | **7509.5** |

> 注：§14.113.1/113.2/113.4/115/120/127/129 为历史路径（full/basename）；§14.113.4 的 IoU .4719 含 Uncertain 仍带框的贡献（见 §4.5）；§14.110 恢复前 fast 的 Fake 底图统计与 §14.111 恢复后不完全同口径，仅作历史参考。§14.85 fixed 与 §14.110 fixed 使用不同提示/基线与硬件，不能当作同一配置复现。§14.133 fast 与 §14.111 同为 fast §14.84 legacy 配置、同 60 manifests/缓存，但旧版为历史 full path（`cbb2524b`，RTX4090/旧环境），新版为匿名逻辑路径（RTX4080 SUPER/当前环境）；版本对比的耗时/环境差异不能归因路径。

### 3.2 60 图行为/成本补充

| 版本 | 首调 probe/trufor/pim | 单/双/三专家 | PIM | 轮次 | tokens | 截断/重试/format exhausted | 备注 |
|---|---:|---|---:|---:|---:|---|---|
| main §14.100 | 58/2/0 | 2/19/39 | 39 | 316 | — | — | 历史 full path；局部T9/FP6 |
| §14.113.1 | — | — | — | — | — | — | 调用138 |
| §14.113.2 | 57/3/0 | — | 10 | 302 | — | — | 局部T11/FP2 |
| §14.113.4 | — | — | 13 | 309 | — | — | 132调用；状态复核误触发多 |
| §14.115 R | 57(P)/1(T)/2(PIM) | 15/44/1 | 2 | 245 | 92,824 | 3/3/0（无 format exhausted 记录） | 局部覆盖46；3 个 local T 冲突 |
| §14.127 | 57/3/0 | 2/43/15 | 15 | 304 | 157,694 | 18/20/0 | 局部T8/FP3 |
| §14.129 E | 57/3/0 | 2/45/13 | 13 | 308 | 172,021 | 28/29/**2** | 2 张 format exhausted 被计 Uncertain |
| **§14.130 F** | **57/3/0** | **2/50/8** | **9** | **303** | **154,264** | **4/7/0** | **局部FP4；0 冲突；129/129 匿名路径** |

### 3.3 16 图代表集（深度策略对照；不是 60 图子集的无偏估计）

| 实验 | 配置/提示 | 总体/16 | 弃权 | 真图FP/4 | Fake/12 | 局部T/8 | 局部FP/8 | IoU/8 | both/16 | 调用 | PIM | 耗时s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| §14.113.4 A | 41,654 旧深判 | 13 | 2 | 1 | 11 | 4 | 3 | .4015 | 6 | 38 | 6 | 2418.4 |
| §14.114 B | 精简 14,410 | 15 | 1 | 0 | 12 | 1 | 0 | .1229 | 3 | 20 | 1 | 791.6 |
| §14.115 C | 紧凑 15,545 | **15** | 1 | **0** | 12 | 3 | **0** | .2085 | **7** | 26 | 1 | 992.4 |
| §14.117 D | Thinking greedy 16384 | 11 | 5 | 0 | 7 | 2 | 1 | .1932 | 4 | 34 | 10 | 9793.0 |
| §14.118 E | Thinking sampling | 14 | 2 | 0 | 10 | 1 | 1 | .1289 | 5 | 34 | 9 | 6769.2 |
| §14.119 R | Instruct 提示改写 | 14 | 2 | 0 | 11 | 2 | 0 | .1291 | — | 29 | 0 | 1127.0 |
| §14.124 C | 空间/25%上下文/1536 | 14 | 1 | 1 | 12 | 3 | 1 | .2193 | 5 | 27 | 0 | 953.0 |
| §14.125 C | 可靠性四档/1536 | 14 | 1 | 1 | 11 | 1 | 1 | .1291 | 3 | 29 | 2 | 1216.3 |
| §14.124/125 supp4 | 强证据补充集（不混入16） | 4/4 | 0 | 0 | 4/4 | — | 0 | .7653/.7285 | — | 5/5 | 0/2 | 212.0/262.2 |

> 注：H=14.119 R 的 both/耗时按 plan 表为 14/16、2 弃权、局部T2、FP0、IoU .1291、29 调用、1127.0 s；§14.124/125 的 16 图与老 §14.113.4/115 同时还差在路径、裁剪、1536 与提示，不能把差异全部归因于空间/可靠性单一变量。

### 3.4 200 图（§14.112，80 Real / 120 Fake，60 edited / 140 unedited）

| 臂 | 总体/200 | 弃权 | 真图FP/80 | Fake/120 | 纯生成/60 | 真实底图编辑/40 | 生成底图+编辑/20 | 局部T/60 | 局部FP/140 | 局部IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 自主快判 | 160 | 19 | 10 | 94 | 50 | 33 | 11 | — | — | — | 329 | 4271.2 |
| 自主深判 | 156 | 17 | 9 | 93 | 50 | 32 | 11 | 28 | 12 | .320 | 532 | 16045.8 |
| 固定三专家深判 | **166** | 2 | 15 | 101 | 50 | 39 | 12 | **50** | 42 | **.490** | 600 | 11553.3 |

- 单专家（§14.112）：PROBE 纯生成 50/60、真实底图编辑 14/40、整图生成 61/80、真图 FP 8/80；TruFor score 39/60、map 候选框 54/60（IoU .504/.445）、未编辑 score FP 16/140；PIM map 候选框 49/60、IoU .514/.448、未编辑高响应面积均值 .064（中位 .027）。  
- 200 图基线是旧路径/旧版本的 formal baseline，当前没有用 §14.130 重跑；不能把 200 图上的 28/60 与 60 图上的 9/18 直接比较（样本/分母/配置不同）。  

### 3.5 24 图/其他专项对照（不与 16/60 混算）

- §14.55 b7 24 图：oldB 整图 20/24、局部 14/24、总体 17/24、局部 FP 0/12；candidateB 整图 18/24、局部 14/24、总体 18/24、局部 T 3→4、局部 FP 0/12、平均调用 2.0→1.958、耗时 71.24→58.71 s。  
- §14.63 24 图：main→branch 整图 14→18、总体 16→19、编辑局部 T 5→7、IoU .280→.377、未编辑局部 FP 0→1、总体弃权 4→1、调用 2.0→2.46、PIM 4→12。  
- §14.105–14.107 LoRA 预检/小试：48 GB vGPU 4 步预检通过（rank32 可训练参数 87,293,952，峰值 38.878 GB）；12 图 LoRA 失局部。  

### 3.6 历史路径/配置污染登记

| 版本/实验 | 路径形态 | 风险/审计 |
|---|---|---|
| §14.100 main（`41cb7b67`/`86972a32`） | full `visual_artifacts` | 可能含 `edited/original/authentic/spliced`、生成器、样本/会话名；历史 60/200 图不能当无路径干净基线 |
| §14.113.1/113.2/113.4/115/120/124/125等（`fd6ed26b`/`9787587f`/`e3131957`/`b4b1a02e`） | full 或 session 相对/历史布局 | 同上；§14.128 证明路径文本本身可改变决策 |
| §14.127 | basename | 无 sample 名，但裸 basename/形态仍是材料变量；13 图 D 组 10 退化/2 改善 |
| §14.129/§14.130 E/F | `evidence/E-<hex>/{role}.png` | E/F 路径审计 133/133、129/129 匿名、0 泄漏；这是当前应保留的干净投递 |
| fast §14.111（历史 `cbb2524b`，仍在 main） | 完整路径（未匿名） | 60 图实测：29/60 样本、85 次完整路径，14 样本显式类别词、14 生成器/数据集词、2 样本 prompt 提及 sample/dataset，0 匿名；历史 200 图 106 张完整路径/46 类别信息 |
| fast §14.133（实验分支，待合入 main） | `evidence/E-<hex>/{role}.png` | 60 图实测：29/60 样本、85/85 匿名、0 泄漏命中；fast prompt/配置不变；53/60、FP3/24、Fake33/36、弃权2、调用92；**main 尚未包含**，合入前 main fast 仍为完整路径 |

> 历史指标保留但不证明模型利用标签；§14.128 的 A/B/C/D 证明路径作用是双向且可复现的（B 13/13 复现），因此跨版本因果要谨慎，优先用匿名路径重跑关键假设。

### 3.7 SFT/LoRA 小试汇总

| 实验 | 数据/步数 | 验证 | 结果与结论 |
|---|---|---|---|
| §14.17 fast 首调 LoRA | 9 条 ×2 epoch（14 步） | 10 对 20 图 | 总体 14→15/20，但首轮局部/bbox/一次调用判对均 0/10 未提高；增益来自二次补测；不采用显式首调 LoRA |
| §14.37/38 deep 局部 LoRA | 7 条 ×2（14 步）/仅局部轮 | 7 图固定证据+4 图追答 | 固定证据 Base/LoRA 7/7 标签相同；追答 PIM 0/4；无采纳改善 |
| §14.39–14.41 单样本/整轮诊断 | 1 条 40/80/160 步 | 同一前缀/损失审计 | 窄 token 监督已饱和，planning/JSON 才有信号；不应只监督值 token |
| §14.43/44 160 步 13 条 | AdamW 160 步 | 10 图 holdout | 动作正确 old/new Base/LoRA 4/4/4/10；局部正确 5/5/4；PIM 0/10；loss .0033 但无泛化 |
| §14.107 v2c LoRA | 20 切片，40 步，48GB | 12 图三臂 | 旧/当前Base/LoRA 总体 10/9/9；LoRA 局部 T 2→0、IoU .473→0、PIM 10→0；不默认启用 |
| §14.126 SFT 候选 | 60 条真实轨迹，未训练 | dry-run 60/60 + 工作台 | 方向正确但基于 §14.115；需按 §14.130 匿名/协议重做并补反例，再训练 |

---

## 4. §14.115 vs §14.130 专项深挖

### 4.1 核心指标对照（均为 60 图）

| 指标 | §14.115 R（`full60_rep14_115_20261212`） | §14.130 F（`deep_base_14130_20261214/F60`） | 变化/解释 |
|---|---:|---:|---|
| 总体判对/60 | 47 | **53** | +6；F 弃权 10→3，Real/Fake 更果断 |
| 总体弃权 | 10 | **3** | -7 |
| 真图FP/24 | 1 | 2 | +1（F: 67476 authentic、Columbia 04 authentic；R: 67476 authentic? R 真图FP1 为 51724? 以 records R 为 67476? 见下注） |
| Fake检出/36 | 29 | **33** | +4 |
| 局部T/18 | 9 | 9 | 总数相同，成员不同（见 4.2） |
| 局部FP/42 | **0** | 4 | +4（F: SD15 836、026 orig、Glide、Columbia 04 auth） |
| 局部弃权（编辑）/18 | 7 | 4 | -3；F 更少弃权 |
| 局部弃权（未编辑）/42 | 26 | 10 | -16；R 大量 Uncertain |
| 局部覆盖（有局部专家测量）/60 | 46 | **60** | +14（编辑 15→18，未编辑 31→42） |
| both/60 | 20 | **36** | +16 |
| bbox IoU（n=18） | .3912 | .3540 | F 较低；pixel .3466 vs .3169（F 均较低） |
| 专家调用 | 106 | 126 | +20 |
| PIM 调用 | 2 | 9 | +7 |
| 模型轮次 | 245 | 303 | +58 |
| generated tokens | 92,824 | 154,264 | +61,440 |
| 截断/重试 | 3/3 | 4/7 | F 略高但有 final 协议/2048，无 format exhausted |
| 总耗时 | 3788.3 s | 7509.5 s | 约 +98% |
| 最终 local T + overall 非 Fake | 3 | **0** | 最终门/结案改变 |
| 路径 | full/session 相对 | **匿名逻辑路径 129/129** | 不可直接当作单变量对照 |

> **R 真图 FP 注**：R records 本地核对 `verdict=Fake & label=Real` 共 1 张，为 `autosplice__67476__authentic`（probe 0.948519 被当 Fake，局部 Not tampered）；F 真图 FP 2 张为 `67476 authentic`（probe 0.843676 高分，F 为 Fake/Uncertain）与 `columbia canong3 04 authentic`（Fake/Tampered）；两版都保留 67476 authentic 的 Fake 误报，F 新增 04 authentic。R 与 F 的指标来自各自 records 统计（F 也有 `analysis/summary.json`）。

### 4.2 覆盖 vs 弃权：局部 FP 0/42 的真实来源

**§14.115 R**（无局部测量=只有 probe 或无 local tool call）：

- 42 张未编辑：**31 张有局部测量**，其中 Not tampered 16、Uncertain 15、Tampered 0；**11 张未做任何局部测量**，全部 Uncertain。即 R 的局部 FP 0/42 中，**11/42（26.2%）是“未测而无机会误报”**；在真正测过的 31 张中，R 用高比例 Uncertain（15/31）换取 0 FP。  
- 18 张编辑：15 张有局部测量（T9、Not2、U4），3 张未测（44747、51724 edited、110 edited；均 Uncertain）。R 的局部 T 9/18 全部有局部测量；但局部覆盖 15/18，且最终 3 个 local T/overall 非 Fake 冲突（Columbia 11 edited U/T、canong3 18 edited Real/T、016 edited U/T）。  
- 按数据集 R：AutoSplice 总体10/12、Columbia 7/12、EditBench 10/12、GenImage 10/12、MNW 10/12；局部 T 分别为 2/4/3/0/0（总 9），局部 FP 0，覆盖 10/10/11/8/7（总46）。  

**§14.130 F**：

- 42 张未编辑：全部 42 张有局部测量；Not tampered 28、Uncertain 10、**Tampered 4（FP）**。  
- 4 张 FP 分层：  
  1. `SD15 836`：§14.115 R 已测（probe→trufor），R 写 Uncertain；F 同候选 TruFor c1 .776/.650、bbox [219,486,301,713]，F 直接采纳 Tampered（太阳镜镜腿连接处自然结构被当热区）。  
  2. `eb_gen_026_bird__original`：R 已测 TruFor（probe→trufor）但写 Uncertain；F 在 TruFor 后调 PIM，PIM c2 与 TruFor c2 [946,854,1000,990] 重叠 IoU .851，TruFor c2 .889/.656，F 采纳 Tampered（右下 Imagen 水印 FP）。  
  3. `Glide 00035`：R **未测局部**（只 probe，Uncertain）；F 被 coverage/closing 推动 probe→trufor（TruFor 0.141 低，无高响应候选）→pim；PIM-only c1 .838 bbox [203,59,820,1000]（主体 16.4%）被抓成 Tampered（PIM-only 软警告未阻止）。  
  4. `columbia canong3 04 authentic`：R **未测局部**（只 probe，Real/Uncertain）；F 测 probe→trufor，c1 [0,703,1000,1000] 响应 .666/可靠性 .607，被采纳 Tampered（自然景深/边缘），并因 local T→overall Fake 真图 FP。  
- 18 张编辑：全部有局部测量；T9、Not5、U4。与 R 的 T 集合交集 6 张（Columbia 19/11/18/13、EB 081/016），R-only T 3 张（41587、55762、026 edited），F-only T 3 张 edited（67476、Columbia 04 edited、024 edited）加 4 张未编辑 FP。  
- 结论：F 的局部召回没有增加（9=9），但把“未编辑明确 Not”从 16→28、局部覆盖 46→60；代价是 FP 0→4 和 both 20→36 的总体覆盖换来更多决断。R 的 FP0 不能简单称为“精度更高”：其中 11 张未测、15 张已测但 Uncertain，真正的明确 Not 只有 16 张；F 的 FP4 中 2 张落在 R 已测并弃权的样本上（SD15、026 orig），2 张落在 R 未测的样本上（Glide、04 authentic）。若只看 R 已测的 31 张未编辑，F 也新增 2 FP 并把 Not 从 16 提高到 21、Uncertain 从 15 降到 8；F 的覆盖率提升同时扩大了暴露面。  

### 4.3 相似证据/不同决策样本与首次分歧（实际 trace）

以下均为实际 trace（不是只看最终指标）。R 路径 `/tmp/r115/.../full60_rep14_115_20261212/traces/`，F 路径 `sft_data/deep_base_14130_20261214/F60/batch{1,2}/traces/`。

| 样本 | 真值 | R 决策/轨迹 | F 决策/轨迹 | 证据与首次分歧 | 机制解释 |
|---|---|---|---|---|---|
| `eb_gen_026_bird__edited` | Fake/T | Fake/**Tampered**；probe→trufor；turn4 直接采纳 | Fake/**Uncertain**；probe→turn2 verdict→coverage review→call trufor→turn4 verdict Tampered→local_closing 强档反馈→turn5/6 改 Uncertain | 同一 TruFor 证据：图级 .3771，c1 [63,0,1000,823] 响应 .744 / 可靠性 .414（中等，非强档）。首次分歧在 F 第 4 轮 verdict 之后（local_closing 反馈在系统轮，第 5 轮重写）：R 无强档软复核，直接保留 Tampered；F 触发 `tampered_without_strong_candidate`，模型服从改成 Uncertain。 | 同一中档证据，R 采纳、F 因软复核放弃；F 的强档规则在这里制造漏检。 |
| `eb_gen_026_bird__original` | Fake/Not | Fake/**Uncertain**；probe→trufor；turn4 不调 PIM，结束 | Fake/**Tampered**（FP）；probe→turn2 verdict→coverage→call trufor→turn4 call PIM→turn5 采纳右下 c2 | 同一 TruFor 证据：图级 .2112，c1 .681/.415，右下 c2 [946,854,1000,990] .889/.656；F 调 PIM 后 PIM 与 c2 重叠 IoU .851；R 看到 c2 但未将其当强证据，未调 PIM。分歧点 R turn4 vs F turn4 选择 PIM + turn5 采纳；R 还有 turn4 `closure_review` 后解释结案。 | 同一组候选，R 保守弃权，F 的强档规则+双专家重叠把 Imagen 水印当局部 T。注意初始 planning 已提到右下 Imagen 水印，模型后在 PIM 后仍写“无可见水印”。 |
| `SD15 836`（未编辑生成图） | Fake/Not | Fake/**Uncertain**；probe→trufor；turn4 拒采纳 c1 | Fake/**Tampered**（FP）；probe→turn1 verdict→coverage→trufor→turn4 重复 trufor（被跳过）→turn5 采纳 c1 | 同一 TruFor c1 [219,486,301,713] 响应 .776/可靠性 .650；两版在同一次证据轮看到相同数值。R 认为高响应但不足以支持 Tampered（低图级 .1116、镜腿连接处自然）；F 的候选提示强调“响应明显+可靠性较高、强自有候选应支持 Tampered”，模型把镜腿结构写成“无具体结构解释”而采纳。 | 不是证据不同，而是提示词/强档语义使采纳阈值下移；水印/自然结构反证未被执行。 |
| `autosplice__41587__edited` | Fake/T | Fake/**Tampered**；probe→trufor；turn4 采纳强 c1 | **Real/Not tampered**；probe→turn2 verdict→coverage→trufor→turn4 排除强 c1 | 同一 TruFor 图级 .8564，c1 [742,0,1000,193] 响应 .877 / 可靠性 .777（两版都标强档）。R turn4 以“道路边缘和建筑结构与该区域吻合、无具体反证”支持 Tampered；F turn4 写“强响应但无具体结构解释、为自然内容”而排除，且因 local Not 不触发反证门/最终门，最终总体 Real。 | 相同强证据走向相反；F 把“无结构解释”误作“自然内容可排除”，说明强档提示的自相矛盾。 |
| `autosplice__55762__edited` | Fake/T | Fake/**Tampered**；probe→trufor；turn4 采纳 c1 | Fake/**Not tampered**；probe→coverage→trufor→turn4 排除 c1 | 同一 TruFor c1 [406,365,652,529] 响应 .854 / 可靠性 .546（中等可靠性；R 仍采纳，F 强档门虽对 Tampered 不生效但模型在 turn4 以“可能是生成纹理/边缘而非局部编辑”判 Not）。 | 与 41587 同类：真正编辑被自然/生成纹理解释；强档阈值本身并不差于 R，问题在解释自由度过大。 |
| `eb_gen_024_cat__edited` | Fake/T | Fake/**Uncertain**；probe→trufor；turn4 c1 .798/.435 中等，拒采纳 | Fake/**Tampered**；probe→coverage→trufor→turn4 Tampered→local_closing strong gate→turn5 仍 Tampered（忽略警告） | 同一 TruFor 图级 .5006，c1 [17,0,973,670] 响应 .798 / 可靠性 .435（不符合强档≥.60）。F 收到 `tampered_without_strong_candidate` 后仍保留 Tampered；R 保持 Uncertain。 | 同一“中响应+中可靠”证据：R 不采纳、F 采纳且无视强档警告；与 026 edited 服从警告相反，证明软门不一致。 |
| `eb_gen_024_cat__original` | Fake/Not | Fake/**Not tampered**（正确）；probe→trufor；turn4 排除 c1/c2 | Fake/**Not tampered**（正确）；coverage→trufor→turn4/5 Not→candidate_exclusion 复核→turn6 Not | 两版都正确处理右下 Imagen 水印（F TruFor c2 [946,856,996,990] .762/.922 被明确识别 Imagen 并排除；c1 全图 .830/.406 也排除）。 | 对比 026 original：F 对同一类水印有时正确排除、有时采纳，水印语义完全不稳定；候选排除复核触发了但依赖模型读图。 |
| `columbia canong3 04 authentic`（未编辑真图） | Real/Not | Real/**Uncertain**；probe only；turn2 closure_review 后解释结案 | Fake/**Tampered**（FP）；probe→turn2 verdict→coverage→trufor→turn4 Tampered（c1 .666/.607）→local_closing 强档警告→turn5 仍 Tampered | R 未做局部；F 被 coverage 强制补测后，TruFor c1 [0,703,1000,1000] 中响应/较高可靠性被当 Tampered，导致 overall Fake。 | 覆盖提升带来的新风险：原先因未测而 Uncertain 的图被迫测量后，若模型不会用“自然景深/背景”排除，就新增 FP。 |
| `genimage Glide 00035`（未编辑生成图） | Fake/Not | **Uncertain/Uncertain**；probe only；turn2 verdict→closure_review 后重复同 verdict（不补测） | **Fake/Tampered**（局部 FP）；probe→verdict→coverage/closing_gap→trufor→closing_gap→PIM→turn6 Tampered→local_closing 警告被忽略 | R 在 closure_review 选择结案；F 的 coverage/补测链推动 trufor（.141 低、0 候选）→pim-only c1 .838 bbox [203,59,820,1000] 占全图 16.4%；强档门说 PIM-only 需≥.90，但模型仍采纳。 | F 覆盖/补测更强，但 PIM-only 中响应主体未受约束，造成 FP；与 R 的“少调用但漏判”形成对照。 |
| `Columbia canong3 04 edited` | Fake/T | **Uncertain/Uncertain**；pim→probe→trufor（3 调用）；局部强证据因总体冲突退回 U | **Fake/Tampered**（正确）；probe→trufor（2 调用）；直接采纳强 c1，无冲突 | R 先 PIM（强）但 probe 低分 .00021 导致 local T/overall 冲突，最后局部也 U；F 顺序不同（probe→trufor），最终门保证 local T→Fake，直接采纳。 | 协议/最终门使 F 在强证据样本上更果断、正确；但是 R 的 PIM 首调能力在 F 中不再是主路径。 |

补充：R 的 3 个 local T/总体非 Fake 冲突样本 `Columbia 11 edited (U/T)`、`canong3 18 edited (Real/T)`、`016 edited (U/T)` 在 F 中全部为 Fake/Tampered（F 最终门保证不出现此类冲突）；但 F 的 `41587/55762/026 edited` 又出现强证据被降级/漏检，说明“门保证一致”≠“判断质量提升”。

### 4.4 §14.115 可提取的提示词/closure_review/策略片段

1. **紧凑提示骨架（15,545 chars / hash `b261f28f526fad42`）**：与当前 41,654 字符提示相比，去掉大段重复的协议/证据读法/水印条款，保留三专家工具协议、统一 JSON schema、证据 token 读法、局部输出约束与两条核心语义：  
   - 总体真伪与局部编辑是**两个独立调查目标**；总体已判 Real/Fake 不等于局部调查完成；局部 Tampered→总体 Fake；局部 Uncertain 是在实际考虑/完成可用局部测量之后，不能当作跳过局部调查的默认。  
   - “没有局部测量时，局部问题是未调查，不是自动 Not tampered 或 Uncertain”；单一专家结论只回答其测量目标，整体证据不完成局部目标。  
2. **状态提示**：在每次工具返回后给“总体/局部/尚可调用”的简短概览；PROBE 已测而局部未测时明确“局部未测不要求总体改为 Uncertain”；已有局部测量时提示“是否复核由证据矛盾/定位可靠性决定”。当前 F 的状态提示很长且重复（`controller.py:4082`），可把 §14.115 的概览结构作为紧凑 profile 的基础。  
3. **closure_review 语义（§14.115）**：当前局部无有效测量而局部工具可用时，要求模型“要么调用一位局部专家，要么具体说明现有证据如何回答局部问题、工具为何无法解决”，且复核只针对局部字段、不强制改总体 verdict；同 evidence state 去重。当前 F 对应 `coverage_review`/`closing_gap`/`candidate_exclusion` 已实现类似意图，但多条并存且强制程度不同。可提取的是“每次只有一条合并复核、按证据状态触发”，不是 §14.115 的具体 17 次/8 次解释绕过实现。  
4. **应保留的差异**：§14.115 R 的 full-session 路径/1024/旧门不是应迁移部分；它没有匿名路径、没有 final 协议/2048、没有硬 final gate，且局部覆盖只有 46/60，局部 FP0 部分来自弃权。迁移时只提取“紧凑语义/独立目标/单条 closure_review”到当前匿名/2048/门框架下，保持当前强工程门不变。  
5. **预期与风险**：预期减少提示 token/重复段落和规则冲突，降低多轮补测/重写，提高结案稳定性；风险是过度压缩重新导致局部覆盖下降（§14.114 的教训）或丢掉水印/反证细节（§14.125/130 的 FP）。最小验证应在匿名路径下：13 张 §14.128 诊断集（先验证不再受路径干扰）+ 原 16 代表集 + 60 图；比较总体/both/local T/FP/coverage/PIM/calls/time，不以旧 full-path 数字直接判优。

### 4.5 §14.113.3–§14.113.4 的局部定位增益来自哪里

- **§14.113.2 vs §14.113.1**：局部 T 8→11、IoU .3246→.4331、局部 FP 仍 2、调用 138→127。新增正确局部 T：`autosplice__67476__edited`（bbox IoU .162）、`eb_gen_026_bird__edited`（.570）、`eb_gen_024_cat__edited`（.644）；消除了 081/024 original 旧 FP；新增 FP 026 original 和 0824。机制是 §14.113.1 的候选自有/归属+分档加 §14.113.2 的“强自有候选应采纳/需给具体原图结构解释”与同区核对；67476/026/024 的采纳正是该提示的直接产物，但 026 original/0824 也因同样规则被误报。  
- **§14.113.4（`95ad99e`，§14.113.3 修后）**：局部 T 11→10（EB 024 edited 掉出 T），局部 FP 2→4（新增 SD15 836、DIV2K 0879），IoU .4331→**.4719**，调用 132，总体 48（下降 3）。局部定位均值上升不是召回增加，而是：  
  - `67476 edited` bbox 从 [51,322,566,573]（IoU .1618）变为 [43,127,930,889]（IoU .8449），+0.683；  
  - `41587 edited` 虽从 Tampered 变 Uncertain/Real，仍保留 `suspicious_regions` bbox [742,0,1000,193]（IoU .6601），按旧口径被计入 IoU；  
  - `024 edited` 从 T 变 Not tampered 失去 .6443；其余高 IoU Columbia 样本与 026/081/016 保持；净 (+.683+.660-.644)/18≈+.039，正好对应 .433→.472。  
  因此 §14.113.3/4 的“定位提升”部分是**候选项框变大/换框 + Uncertain 仍保留框**带来的口径效应，局部 T 反而减少；§14.113.3 修复了已测写成未测/全局未测复核，但没有保住 §14.113.2 的局部召回。报告后续比较应继续同时报 bbox/pixel IoU 与局部 T/FP，不可只看 IoU 均值。  

### 4.6 为什么 §14.124/§14.125 没有提升总体，及仍值得保留的局部设计

- **§14.124（空间/25%上下文/1536）**：16 图 14/16<§14.115 15/16；新增 51724 authentic 真图 FP（镜片反射被当局部替换，TruFor .715/.475），PIM 0 次，44747 仅 probe，024 edited 只有 probe 且错误称“预算只允许一次”，55762 IoU .041 无改善，024/026 配对不稳定；补充集 4/4 强证据成功（IoU .7653）只说明强样本有效，不能抵消 16 图负结果。  
- **§14.125（可靠性四档/PIM 复核）**：16 图 14/16，局部 T 1/8、IoU .1291、Fake 检出 11/12、both 3；可靠性提示让模型过度保守/降低局部判 T；PIM 增至 2 但无正向改判（024 edited PIM 后整体 U，51724 仍 FP，67476 未 PIM 且截断/重试）；补充集 4/4（18/04 PIM-only 成功）说明 PIM 在强样本上能力存在，但 16 图触发与采纳未解决。  
- **总体未提升原因归纳**：①在 16 图上提示/裁剪/路径/预算/覆盖同时改变，未隔离变量（且当时路径为 basename/旧布局，§14.128 已证明路径能单独改变 10/13）；②空间/可靠性文字没有减少最大失败源——反射/水印/自然结构的反证采纳不稳定；③PIM-only/中可靠候选的触发与采纳没有形成稳定策略（要么不调 PIM，要么调了也不改判/改错）；④16 图样本量小，补充集 4/4 不代表泛化。  
- **仍值得保留/重测的局部设计**：候选锚定裁剪（已迁入当前，§14.128 证明不迁 25% 外扩时裁剪本身除 eb110 外不伤结果）；“先读实际候选区域内容，再判断该区域是内容/水印/反射/自然结构”的明确步骤（可作为紧凑提示或 SFT 目标）；可靠性感知的 PIM 触发作为 switchable 策略（仅在匿名路径、2048 和当前覆盖策略下重测）；整物体/三层分析只作为可开关 profile 或 SFT 训练信号，不默认加入提示。  

### 4.7 如何保留 §14.130 的局部调查同时改善效率/FP

- 保留 §14.130 的匿名路径、final/2048、候选锚定、稳定 ID/own-other、最终门、candidate_exclusion；不要回到 §14.115 的 46/60 局部覆盖。  
- 效率上：当前 F 的主要成本是 126 calls/303 turns/7509 s、PIM 9 次和大量覆盖/局部结案复核（coverage 57、candidate_exclusion 29、local_closing 17）。可先把多条系统复核合并为按 evidence state 的一次反馈、删减 41k 提示中的重复段；目标不是减少必要局部调用，而是减少“重复复述/重复退回”。  
- FP 上：优先做“候选级反证检查/记录”（水印、镜面反射、自然边缘、生成纹理）与“强候选无证据降级审计”，先观测再决定是否硬校验/改阈值；重点验证 026 original/edited、024 original/edited、SD15、Glide、Columbia 04 authentic/edited、41587/55762、51724 authentic/edited、67476 等配对，避免用整体阈值一刀切（会误伤 67476/081/016/024 等中档真 T）。  
- 结论：§14.130 的局部调查框架（覆盖 60/60、both 36）应作为主框架；§14.115 的紧凑语义只适合作为提示/检查 profile 在匿名路径下重测，不应整体回退旧控制器。  

---

## 5. 当前纳入状态（按机制，不以“分支是否合并”代替实际代码）

| 机制/历史来源 | 当前代码/配置证据 | 状态 | 说明与历史数据 |
|---|---|---|---:|
| b4 无框 TruFor 摘要 | `experts/trufor.py` 旧 region_summary 路径仍存在但默认 presentation 不启用 | **已放弃** | 10 图负结果；高响应裁剪思想由 §14.124/127 候选锚定裁剪替代 |
| b5 局部结案措辞 | 当前 deep 提示未保留该 JOINT_RULE_10 版本 | **已放弃** | 10 图 6/6/6；后续由其他提示替代 |
| b6 Not-tampered 强热区复核 | 当前无 `not_tampered_high_response_review` | **已放弃** | 12 图触发 2 次均无改对；candidate_exclusion 处理部分相似目标 |
| b7 多区域候选/稳定 ID/candidate exclusion | `state_machine/candidate_regions.py:218,291`；`controller.py:631,765,944,2029`；`evidence_tokenizer.py:107` | **已部分纳入** | 候选提取/稳定 ID/exclusion 保留；原实验提示/阈值后续改动 |
| §14.63 same-region 措辞/排除 | `controller.py:2832` 起 `_same_region_citation_findings`；`_candidate_exclusion_gap` | **已完整纳入** | 24 图净收益；当前仍对同区引用做纠正 |
| §14.77/§14.80–83 候选提示 | `controller.py:2121,2231`（deep hint）、`:2215`（fast hint）；`message_builder`/controller candidate followup | **已完整纳入** | 最终去重版；F 中 deep 候选提示仍输出 but 模型采纳仍有失败 |
| §14.84/§14.111 fast 恢复 | `mllm/legacy_fast_policy.py`；`mllm/message_builder.py:841` | **已完整纳入** | fast 当前 prompt hash 仍 `7d4bfa117fab7a84`；§14.110 前 fast 40/60→恢复后 52/60 |
| §14.89 verdict 解析修复 | `utils/parser.py:257-351,394-416`（JSON 字符串内标签处理/重复拒收） | **已完整纳入** | 当前 parser 保留；§14.130 又加 final mode |
| §14.94/95 总体真值/LAST CHECK 去重/IoU | `utils/joint_verdict.py`；`controller.py` joint fields/去重；评测口径 | **已完整纳入** | 当前 F records 使用 `deep_overall_truth_v1` |
| §14.99/100 PROBE 五档/整体 Base | `evidence_tokenizer.py` 分数带；`experts/score_semantics.json`；当前 deep 提示 | **已完整纳入** | main 基线；后续被当前分支作为起点 |
| §14.113.1 候选归属/分档/稳定 ID | `candidate_regions.py`；`evidence_tokenizer.py:49,65,107`；`controller.py:3677` | **已完整纳入** | 当前 F 中 own/other/分档提示存在；存在过度采纳副作用 |
| §14.113.2 局部采纳/补测/结案+强档复核 | 当前 deep prompt（41,654）与 `controller.py:427-524,2434-2500` | **已完整纳入** | F 中 local_closing 17 次；强档软复核不一致（6 张保持 T，026e 改 U） |
| §14.113.3 已测工具/全局未测复核 | `controller.py:322,427` + 泛化正则/证据状态 | **已部分纳入** | 已测写成未测检测/收紧在 F 中运行；`whole_image_closing` 未保留 |
| §14.114 精简控制器/提示 | 当前 41,654 仍是长提示；无统一 closure_review-only 策略 | **尚未纳入** | 16 图负于局部召回；仅作为 C profile 候选 |
| §14.115 紧凑提示/双调查目标/closure_review | 当前提示 41,654（非 15,545）；`_state_note`/coverage 有类似但不完全相同语义 | **尚未纳入**（作为 C 候选） | 60 图 47/60、FP0 但覆盖仅 46；旧 full-path/1024 |
| §14.117 路径稳定/TruFor 修复 | 当前 deep 匿名路径；fast 仍 full path；Thinking 未迁入 | **部分纳入** | 路径工程已升级到 §14.129 匿名；Thinking 仅诊断 |
| §14.119 Instruct 提示改写 | 当前未保留该版提示 | **尚未纳入** | 16 图 14/16 低于 §14.115；出现 hard conflict；恢复 C |
| §14.121 最终标签一致门 | 当前 `controller.py:2990-3060`（final gate，tool call refused，budget failed记录） | **已完整纳入** | 与后续 final 协议兼容；F60 冲突 0，但门前降级仍需审计 |
| §14.124 25%上下文/三层空间提示 | 当前只保留候选锚定裁剪，无 25% margin/空间提示 | **已部分纳入** | 裁剪裁剪对齐保留；提示不迁入；补充集强但 16 图负 |
| §14.125 可靠性四档/PIM 提示 | 当前仅分档读法，无四档采纳/PIM 触发提示 | **尚未纳入** | 16 图局部 T 1/8；PIM 触发无正向改判 |
| §14.126 60 条 SFT 轨迹 | 数据保存在 `codex/deep-evidence-review` 历史（当前工作树目录存在但非当前分支运行时）；未训练、无 adapter | **尚未纳入**（D 候选） | 需按 §14.130 匿名路径/协议重生成；工作台/夹具可复用 |
| §14.127 新 Base 整合 | 当前分支主体（§14.127 整合 commit 及后续） | **已完整纳入** | 路径/裁剪/门整合；60 图 53/60 为基线前身 |
| §14.128 路径诊断 | 仅诊断文档/数据；结论作为 §14.129 设计依据 | **已完整纳入**（结论/约束） | 不是运行时模块；禁止 basename/full path |
| §14.129 匿名路径/display map | `evidence_tokenizer.py` `visible_artifact_path/Names`、`_visible_artifacts_with_map`；`controller.py` artifact_display_map；`scripts/audit_14_129_paths.py` | **已完整纳入**（deep；fast 由 §14.133 补全） | F60 129/129；fast 旧版未匿名，§14.133 分支已改为 85/85 匿名（待合入 main） |
| §14.133 fast 匿名路径 | `evidence_tokenizer.py` 两处 artifact 投递 + `_visible_artifacts_with_map`；`controller.py` artifact_display_map 去 deep 限制；`tests/test_fast_anonymous_evidence.py` | **已完整纳入（当前分支 `27a5afff`，待合入 main）** | 60 图路径审计 29/60、85/85 匿名 0 泄漏；53/60、FP3、Fake33、弃权2、调用92、1741.4 s；fast prompt `7d4bfa117fab7a84` 不变；10 张变化第一分歧均在无路径相同 call0/1，不归因匿名化 |
| §14.130 final协议/2048 | `parser.py:445`; `qwen_client.py:165-225`; `controller.py:4267-4312`; `main.py:221` | **已完整纳入** | F60 53/60、0 format exhausted；`tests/test_final_protocol_14_130.py` |
| §14.112 200 图基线 | 仅评测数据/记录，无运行时改动 | **待验证** | full-path 历史；需新基线在 200 图复验 |

**关于 inclusion 标签的判定原则**：`已完整纳入` 指实际运行时代码/配置仍在当前分支且执行路径生效；`已部分纳入` 指机制或工程修复保留、但实验提示/阈值/完整策略未原样保留，或仅实现其中一部分；`已由其他实现替代` 指历史方案被后续机制取代（如 baseline/旧摘要）；`尚未纳入` 指只在历史分支/文档或未执行；`已放弃` 指已有实验证据不支持保留；`待验证` 指依赖新基线/新路径重跑后才能判定。  

---

## 6. 最终决策表 A–E

### 6.1 A：当前有效、长期保留

| 项 | 代码/位置 | 保留理由 | 风险/注意事项 |
|---|---|---|---|
| A1 匿名证据路径/显示映射 | `state_machine/evidence_tokenizer.py`（deep/fast 共用匿名 helper）；`controller.py` artifact_display_map/读取实际 `artifact_rels` | §14.128/129 证明 full/basename 均改变决策且可能暴露标签；F60 129/129 匿名 0 泄漏；§14.133 fast 60 图 85/85 匿名 0 泄漏（分支待合入） | §14.133 已修复 fast（实验分支待合入 main）；新增 artifact role 需审计；不允许回退 basename/full path |
| A2 final 协议/重试契约 | `utils/parser.py:445-485`；`mllm/qwen_client.py:165-225`；`controller.py:4267-4312` | 修复 §14.129 两个 format exhausted；F60 截断 28→4、重试 29→7、exhausted 2→0 | 保留 normal vs final 语义；不得让 final 轮再邀请工具；测试 `test_final_protocol_14_130.py` 必须随合并保留 |
| A3 深判 2048（fast 1024） | `main.py:221` | 与 A2 一起消除末轮强截断；F 仅 4 次普通轮截断且重试合法 | 不要顺手改 fast；长期可按模型/数据调整但需评测 |
| A4 最终标签一致性门 | `controller.py:2990-3060`；`_final_validation_feedback:411` | 强制 local T→Fake，不静默改模型标签；R 3 冲突→F 0；预算失败保留原标签 | 只能拦门前冲突；不能防止强证据降级成 U/Not；补“门前降级审计”见 B2 |
| A5 候选锚定裁剪/实际候选统计 | `controller.py:1862-1930`；`experts/trufor.py/pim.py` 渲染；无默认 25% 外扩 | §14.128 裁剪切枝证明裁剪差异除 eb110 外无影响；§14.127/F 保留定位能力 | 不迁入 25% margin/空间提示为默认；裁剪边界不得当 bbox |
| A6 稳定候选 ID/own-other/分数可靠性分档 | `candidate_regions.py:218,291`；`evidence_tokenizer.py:49,65,107`；`controller.py:3677` | 候选归属防止跨专家误引用；F 候选/ID/trace 可审计 | 分档是读法，不是标签；强档阈值仍待校准（C3）；避免提示把“明显”当“强必须采纳” |
| A7 PROBE 五档/总体真值 schema | `utils/joint_verdict.py`；`evidence_tokenizer.py:33`；当前 deep prompt/controller joint fields | §14.94/99/100 修复口径；当前 F 60/60 同步 overall truth | 高 PROBE 真图误报仍是已知问题（67476 authentic 等），不要用“自然外观”硬抵消；后续靠校准/SFT |
| A8 工具状态/已测写成未测/同区引用检查 | `controller.py:322,427,944,2438`；`utils/coverage.py` | §14.130 F 最终审计已测写成未测 0；同区引用不制造虚假重叠 | 正则只作文本审计，容易误触发/漏检；合并入口减少噪声（B3） |
| A9 parser/重复动作/JSON 内标签修复 | `utils/parser.py` 当前扫描逻辑 | §14.87–89 验证；保证协议可执行 | 不要回退到 regex-first `</verdict>`；保持单顶层动作 |
| A10 fast §14.84 legacy 策略隔离 | `mllm/legacy_fast_policy.py`；`message_builder.py:841`；fast defaults | §14.111 从 40/60 恢复到 52/60；§14.133 匿名化后仍 fast prompt `7d4bfa117fab7a84`、53/60、FP3/24、调用92 | 任何 shared 改动需跑 fast 回归；fast 匿名路径与 deep 共用 helper 但候选合同/提示保持隔离（§14.133 测试覆盖） |

### 6.2 B：明确有益、优先迁移（历史未纳入或有明确工程缺口）

| 编号 | 位置与设计 | 为什么有用/预期收益 | 成本/风险 | 最小验证 |
|---|---|---|---|---|
| **B1 fast 路径匿名化 — §14.133 已完成（实验分支 `27a5afff`，待合入 main）** | `state_machine/evidence_tokenizer.py` `_visible_artifacts_with_map`（两处 artifact 投递无条件匿名）；`controller.py` artifact_display_map 去 deep 限制；`_fast_local_evidence_note`/`main.py` fast 配置不变 | 原 fast `visual_artifacts` 仍 full path，存在标签/生成器/session 泄漏面；§14.133 已统一匿名 schema 并验证未破坏 fast legacy/deep 隔离 | 低到中：理论上可能改变 fast 局部调用行为；实测未改 fast prompt `7d4bfa117fab7a84`、1024/LAST CHECK off/candidate_exclusion off；变更样本第一分歧早于路径，不归因路径 | **已验证**：路径审计 29/60 样本 85/85 匿名 0 泄漏（旧 85 完整路径/14 类别词）；60 图 fast 53/60、FP3/24、Fake33/36、弃权2、调用92、1741.4 s；`tests/test_fast_anonymous_evidence.py` 等路径/隔离回归通过；确认 `legacy_fast_policy` 哈希不变；合入 main 待用户确认 |
| **B2 强候选无证据降级审计**（不自动改标签） | `controller.py:427-524` `_local_closing_gap`、`:2990-3060` 最终门之前；新增 audit `ungrounded_local_downgrade`/`strong_candidate_downgraded`（参考 §14.121 分支语义），记录模型从强候选 T 或强候选存在时改为 U/Not 且未引用局部 evidence/bbox 的情况 | §14.121 4 图已暴露 canonxt11 绕过门；F 的 41587/55762 在门前把强候选排除成 Not；当前缺审计看不到此类“静默降级”；可观测+可按开关退回一次（不改标签） | 中：新增反馈会增加轮次/可能被模型忽略；必须先把规则限制在“候选本身强档+最终无局部证据引用”，避免误伤 51724 反射等合理排除 | 4 图 §14.121 用例 + 16 图 + §14.130 60 匿名路径；审计命中样例人工复核；确认不改变 F60 主指标除非有意开关 |
| **B3 合并复核/检查事件与路径补测** | `controller.py:190-230`（closing/consistency）、`:427-540`、`:765`、`:944`、`:2434-2703`、`:4082` 状态文本；设计：保留硬校验和审计记录，但同一 evidence state 的 coverage/closing/candidate 反馈合并为一条去重消息；状态提示引用单一“待测/已测/缺测/冲突”结构 | 当前 F 有 coverage_review 57、candidate_exclusion 29、closing_consistency 17、local_closing 17、closing_gap 9；多轮重复解释/重写拉高轮次/tokens 与截断重试；合并可降延迟并减少冲突指示 | 中：合并可能削弱某类提醒；需保留各检查 code 与可回退开关；不能恢复 §14.114 的“取消局部覆盖” | 先做仅日志/审计合并（不改行为）确认 60 图事件分布；再开合并消息开关跑 13 图/16 图/60 图，比较 calls/turns/time 与局部覆盖/T/FP |
| **B4（工程）路径/协议回归与配置清单** | 新增/复用 `tests/test_fast_anonymous_evidence.py`（§14.133）、`tests/test_final_protocol_14_130.py`、`scripts/audit_14_129_paths.py`、`scripts/analyze_14_133.py`、`tests/test_deepbase_integration.py`；文档/run_config 记录 fast/deep 提示 hash | 防止后续 B/C 改动绕过匿名路径/final 契约/fast 隔离；§14.130 已验证 1876 passed；§14.133 新增双模式隔离/裁剪/映射/候选合同回归 | 低；纯测试/文档 | `pytest -q` 全量 + 路径审计脚本在 smoke 输出上 0 泄漏（§14.133 审计结果 `ok=true`） |

> 这些 B 项不与 §14.130 合并捆绑：先合并 §14.130 基线，再分别以小 commit/开关验证；fast 匿名化可单独分支，不改变当前基线。

### 6.3 C：潜在价值、应在匿名路径/稳定基线下重测

| 编号 | 位置/设计 | 历史依据 | 预期/待验证问题 | 最小验证 |
|---|---|---|---|---|
| **C1 §14.115 紧凑提示+单条 closure_review profile** | `mllm/message_builder.py:209,480,504,515,730`（提示组装）；`controller.py:3677`（局部证据 note）、`:4082`（状态 note）、`:190-230,2434-2500`（closure/coverage） | §14.115 15,545 chars/15-16 图 15/16、60 图 47/60、局部 FP0；但 full path/1024/覆盖 46；§14.114 证明精简过度会使局部塌缩 | 能否在匿名路径+2048+当前硬门下降低 41k 提示冗余/重复轮次而不降低覆盖/FP；需保留候选归属、水印反证、当前 final/门 | 13 图 §14.128 A/B/C/D 经验 + 16 图 + 60 匿名；目标：总体≥53、both≥36、local T≥9（最好≥11）、local FP≤4、calls/time 下降 |
| **C2 §14.124 候选内容/三层空间读法 profile** | `message_builder.py` 的 local explanation/candidate decision；`controller._deep_local_evidence_note:3677`；不启用 25% margin 直到单独验证 | §14.124 16 图 14/16、51724 反射 FP；补充集 4/4 IoU .7653；旧 basename/1536/旧路径 | 明确“候选 bbox 实际内容/内部-边界-周边/反证位置形状”是否能在匿名路径+2048+当前覆盖下提升 16 图且不增 FP；不要把反射当编辑 | 16 图原集（匿名）+4 图补充集；重点 51724 authentic、41587/55762、026/024 pair；开关关闭/开启对照 |
| **C3 §14.125 可靠性感知 PIM 复核 profile** | `message_builder.py` 对应 guidance；`controller._deep_local_evidence_note`；PIM followup 提示（controller ~2029/2121）；`experts/pim.py` 投递 | §14.125 16 图局部 T1/8、PIM 2 次无正向；补充集 PIM-only 成功；旧路径/1536 | 在匿名路径/final/2048 下，PIM 触发是否能在 67476/110/51724 等真正补证且不增 FP；先固定 TruFor/PIM 候选归属与反证，不强制调用 | 16 图+补充 4 图；统计 PIM calls、同区重叠、T 变化、FP 变化、截断/重试；目标 PIM 正向改判>0 且 FP 不增 |
| **C4 强档阈值/软门校准（可开关校准包）** | `_candidate_is_strong:382`、`_local_closing_gap:427`、`:2434-2500`；不直接改默认 | F 强档门 9 事件：6 张仍保持 T、026e 改 U；阈值/反馈不一致；67476/081/016/024 真 T 低于 .60 可靠性 | 是否存在数据驱动阈值/分层（区分 PIM-only、TruFor 可靠性、候选面积/位置、水印/反射）能降 FP 不误伤中档真 T；或证明软门应仅作审计 | 用现有 60+历史 records 离线建表/交叉留一校准（不改模型）；再在匿名 60 验证；同时报告 T/FP 权衡，勿只看准确率 |
| **C5 200 图复验** | `exp/base200-baseline-20261208` 清单/scripts（data）；当前 §14.130 运行时 | §14.112 旧 full-path 结果：deep 156/200、局部T28/60、FP12/140；fast160/fixed166 | 60 图上的 both/局部改善是否能泛化到 200 图独立样本；不能以 60 图结论代替 formal eval | 冻结 §14.130 后按 200 manifest 做三组（fast/deep/fixed）或至少 deep+fast；需 GPU 时间，放在 B/C 之后；路径审计 0 泄漏 |

### 6.4 D：适合 SFT

| 编号 | 数据/目标 | 为什么适合 SFT 而非硬规则 | 验收与边界 |
|---|---|---|---|
| **D1 §14.126 证据采纳/主动复核/正确结案** | 60 条真实多轮轨迹，覆盖 A/B/C 各 20；按 §14.130 匿名路径+final/2048+当前工具状态重新生成/审核；监督完整 planning/reasoning + 工具动作 + verdict JSON，不只监督值 token | 强/中/弱证据采纳、反射/水印/自然结构反证、是否补 PIM、Uncertain/结案措辞是语义决策，硬正则会把 67476 等真正例误杀/无法泛化；历史 LoRA 失败在于目标轮选择/样本少，不是方向本身 | 先源图隔离（排除 16/60/200/已有测试）；至少 60→100+ 条，含同证据正反配对（026 original/edited、024 pair、41587/55762、51724 authentic/edited、SD15、04 auth/edited、Glide、67476）；LoRA rank/步数按 §14.104–107 经验分阶段；在匿名路径 60 图与独立 16 图 holdout 对照 Base；验收 both/local T/FP/PIM 行为，不只看总体 |
| **D2 候选级反证/拒绝与工具选择 SFT** | 从现有 traces 补造/人工审核“水印/反射/自然结构应排除 vs 应采纳”的候选级监督；重点训练每个候选的 `支持编辑/可解释/仍存疑` 理由与是否调用第二位专家的决策 | §14.119/124/125/130 的证据是模型能写出规则却执行不稳定；这类边界适合对配对样本训练，不适合继续加提示段落 | 与 D1 同源隔离；先做 10–20 条配对 walkthrough + dry-run；训练后不影响最终门/工具执行；验收 false FP 与 true T 同时不退化 |
| **D3 独立 synthesis/报告 SFT（后续）** | 在裁决字段和工具策略稳定后，针对 `synthesis`/`report` 训练证据引用与不确定性表述 | 当前 F 中 report 仍有自相矛盾（026 original 初始认知水印后说无可见水印、41587 强证据却称自然排除）；纯生成总结可由独立模型/轮次做，不应反过来改标签 | 作为可选独立轮，输入固定证据+裁决，输出仅供报告/审核，不改变 verdict；离线对照原文；不纳入本轮基线 |

### 6.5 E：收益不足/明确副作用/应先停止

| 项 | 证据 | 结论/替代 |
|---|---|---|
| b4 TruFor 无框摘要 | 10 图局部正确 8→5、编辑未定位 1→4、IoU 降到 .142；摘要投递无误但无采纳 | **停止**；保留候选锚定裁剪/直接候选信息 |
| b5 局部结案措辞 | 10 图整体/局部/总体 7/8/9→6/6/6；未定位 1→4 | **停止**；不要把新的自然结构措辞塞进提示 |
| b6 Not-tampered 强热区复核 | 12 图触发 2/12 均未改对；1 次新增 PIM；阈值误伤 canonxt | **停止**；候选排除已由 candidate_exclusion 等机制覆盖，先审计再阈值校准 |
| Thinking 作为 Base | §14.116–118：16 图 11→14/16，局部 T 2→1，长链重复/超时、10k-16k tokens，9793/6769 s | **停止**（Instruct 15/16 更优更稳）；只留诊断数据 |
| §14.124/125 提示直接扩到 60/200 | 16 图 14/16<15/16，51724 反射 FP，PIM 0/2 无正向；补充集不抵消 | **先停止扩量**；只把具体设计放 C profile 重测 |
| 继续叠加软提示/强档软复核 | F 强档门 6/7 被无视，026e 改 U；coverage/candidate/local_closing 反复触发，F 303 轮/7509 s | **停止把软检查当安全门**；保留审计，改小模块/条件开关，等校准后再硬规则 |
| 小规模 LoRA/旧 SFT 默认启用 | §14.17/37/38/43/44/107 无泛化，PIM 0、局部 T 0；只学风格/收缩 | **停止默认启用**；按 D1 重建数据与训练目标后再评估 |
| 固定三专家默认 | §14.85/§14.110/§14.112：局部召回高但局部 FP 15/42、10/42、42/140，调用 180/600 | **停止作为默认**；保留为参考/可开关高召回模式 |
| 回退 §14.115/full path/basename | §14.115 full path 46 覆盖/FP0 假象；basename §14.128 13 图 10 退化；§14.129 E 51/60+2 format exhausted | **停止回退**；匿名路径+final/2048/当前门作为基线 |

### 6.6 依赖、冲突、重复与实施顺序

- **依赖**：B1（fast 匿名化）依赖 A1 的匿名路径 API 与 artifact 读取隔离；B2/B3 依赖当前 `controller.py` 的证据状态/trace 字段，不应早于 A4/A8；C1/C2/C3 依赖 A1+A2+A3 的干净输入/协议；D1 依赖 C1/C3 稳定后冻结策略；C5/D1 需要独立 60/200 清单与源图隔离。  
- **冲突/重复**：`coverage_review`/`missing_evidence`/`closing_gap`/`closing_consistency`/`local_closing`/`candidate_exclusion`/same-region 纠正/最终门在 F 中共存；同一问题可能多轮退回（如 026e：coverage→local_closing；Glide：closing_gap/coverage→local_closing）。C1 紧凑提示不能削弱 A4 硬门；B3 合并必须以“保留全部硬校验/审计 code”为前提。强档阈值改动（C4）与 current prompt 的强采纳语句互相耦合，必须先做提示/阈值解耦再改，不要在 §14.130 合并前动。  
- **实施顺序（建议）**：  
  1. **冻结/合并 §14.130**（用户复核后；运行时代码不改；保留测试/文档/匿名路径/门/final/2048）。  
  2. **B1 fast 匿名化 + B4 路径/协议回归**（§14.133 已在新分支 `codex/fast-anonymous-evidence` 完成，待用户确认合入 main；不碰 deep 策略；fast 53/60、0 泄漏、prompt 不变）。  
  3. **B2 强候选降级审计 + B3 复核事件合并（先日志/开关）**（只观测不改默认；13/16/60 数据审计）。  
  4. **C1 紧凑提示 profile**（匿名路径 13/16 先验，再 60；保持硬门/候选归属；目标不降覆盖）。  
  5. **C2/C3 候选反证/可靠性/PIM 触发 profile**（需要先有 4.3 的配对集；16+4 图验证；只在匿名路径下报告）。  
  6. **C4 阈值/硬规则校准**（离线阈值/分层分析→开关实验→匿名 60 验证；明确报告 T/FP 权衡）。  
  7. **C5 200 图表单复验**（基线稳定后正式评测；fast/deep/fixed 分组）。  
  8. **D1/D2 SFT 重生成与训练**（用 §14.130 匿名协议与配对反例；源图隔离；独立 holdout/60 图对照；最后才考虑接入默认 adapter）。  
  9. **独立 synthesis 模块**（在裁决策略稳定后做可选报告轮，不回流改 verdict）。  

### 6.7 对用户关键问题的直接回答

- **§14.130 是否适合现在合并 main？** **适合作为正式深判基线的候选**，建议合并；它在 60 图上总体与 main 持平 53/60，同时 both 33→36、局部 FP 6→4、bbox/pixel IoU 上升、调用 157→126，且匿名路径 129/129、0 format exhausted、0 最终冲突；比历史旧 Base 更干净。合并应作为“基线冻结”，不是宣称局部召回/FP 已解决。**本轮不执行合并**，等待用户确认。  
- **合并前应吸收什么？** 不建议把 C/D/B 策略塞进合并。合并前只需保留/验证 §14.130 现有工程件（匿名路径+display map、final 协议+重试、2048、最终门、候选锚定、候选归属/ID、candidate_exclusion/状态检查、fast legacy 恢复）与测试；可立即补低风险文档/路径审计（B4）。**【§14.133 更新】** B1 fast 匿名化已在独立分支 `codex/fast-anonymous-evidence` 完成（60 图 53/60、FP3/24、调用92、路径 85/85 匿名 0 泄漏、fast prompt 不变），建议仅将该分支路径/测试/文档/数据合入 main，不带入其他实验策略。  
- **工程 vs SFT 分工**：工程（确定性/可审计）：A1–A10、B1–B4、协议/路径/门/裁剪/状态/预算/测试。语义决策（需数据/校准或 SFT）：强/中/弱候选采纳与排除、反射/水印/自然结构反证、PIM 补测时机、局部 Uncertain/Not 的边界、结案措辞、独立 synthesis（D1–D3）。不要把语义判断继续编码成更多关键词正则或软提示硬门。  
- **应保持可开关的模块**：fast 匿名化/legacy fast；compact prompt profile；spatial/context/可靠性 profile；PIM 触发/复核；强档阈值/软硬门；独立 synthesis；LoRA/SFT adapter；25% context margin；200 图 eval runner。**不应可开关的核心**：匿名路径与真实路径映射（至少 deep；fast 尽快）、final/normal 协议与解析、最终标签一致性门、证据/工具状态真实性、预算/重试/失败记录、总体真值/PROBE 五档语义。  
- **独立 synthesis、fast 匿名化、SFT、formal eval 如何衔接**：以 §14.130 冻结为单一基线；先做 fast 匿名化（共享路径/映射但保留 fast prompt/行为）；再做可观测 B2/B3 与 C1–C4 profile，所有评测用匿名路径并同时报 T/FP/both/cost；在策略稳定后用 §14.126 工作流按新协议重生成并训练 SFT（D1/D2），以独立源图 holdout 和 60 图对照验收；最后跑 200 图 formal eval（C5）检验泛化。独立 synthesis 只在裁决/证据稳定后接为可选报告轮，不参与工具/标签闭环。  

### 6.8 第一个建议动作

**本轮文档提交并推送后**，第一个实际动作应是把 **§14.130 作为冻结候选基线交付用户确认/合并**；若用户要求先做工程准备，则只做 **B1+B4（fast 匿名路径 + 路径/协议回归，不改 fast 行为与深判策略）**。**【§14.133 更新】** B1+B4 已在 `codex/fast-anonymous-evidence` 完成并推送到实验分支（60 图 53/60、FP3/24、Fake33/36、调用92、路径 85/85 匿名 0 泄漏）；下一步建议用户复核并决定是否将该分支合入 main，随后再做 B2/B3 审计和 C1 的匿名路径 13/16 图最小对照。不要第一步改提示词、阈值或跑 200/SFT。

---

## 7. 附：验证与边界

- 本复盘仅读取现有 git/数据/日志，未运行模型、未重跑评测、未训练、未修改运行时、未合并 main。  
- 历史 records/traces 与 plan 的数字可能存在口径差异（如 LFS/旧口径完整路径/IoU 旧口径/硬件差异）；文中已标注分母与来源；引用时以对应运行目录 records 和 plan 原始表为准。  
- 关键新核对（本轮从实际 records/traces 计算）：§14.115 R 局部覆盖 46/60（编辑 15/18、未编辑 31/42），局部 Uncertain 33/60，局部 FP0/42 中 11/42 未测；§14.130 F 局部覆盖 60/60，局部 FP4 中 2 张落在 R 已测未编辑样本（SD15、026 orig）、2 张落在 R 未测样本（Glide、04 auth）；R/F 总体改判 12 张、局部改判列表与 §4.3 一致；F 强档 local_closing 事件 17 次（9 `tampered_without_strong_candidate`、8 `measured_tool_reported_missing`），6 张最终局部 T 在强档警告后仍保留，1 张 026 edited 服从降为 Uncertain。上述数字来自 `full60_rep14_115_20261212/records.json`、`deep_base_14130_20261214/F60/batch{1,2}/records.json` 与对应 traces。  

